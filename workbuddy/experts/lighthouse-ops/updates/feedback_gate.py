#!/usr/bin/env python3
"""问卷邀请的本机用户级频控：只读写本机状态文件，不联网、不读授权或对话内容。

claim：判断本次是否可以主动邀请；允许时先落盘本次邀请时间再返回 invite=true。
mark：用户主动索要后已提供链接，只记录提供时间。
任何状态不可读写、加锁超时或系统时间早于已记录时间时都不邀请。
"""

import argparse
import contextlib
import json
import os
import time
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows 无 fcntl，改用 msvcrt 字节锁
    fcntl = None
    import msvcrt


DAY_SECONDS = 24 * 3600
# 邀请时间规则，调整时只改这两项，并同步两个入口和 README 中的描述。
# 首次邀请：从未提供过问卷时，距首次使用（first_seen_at）至少满该时长。
FIRST_INVITE_DELAY_SECONDS = 7 * DAY_SECONDS
# 后续邀请：已提供过问卷时，距最近一次提供（last_invited_at）至少满该时长。
REPEAT_INTERVAL_SECONDS = 30 * DAY_SECONDS
LOCK_TIMEOUT_SECONDS = 2
MAX_STATE_BYTES = 4096
STATE_NAME = 'state.json'
LOCK_NAME = '.state.lock'
NOFOLLOW = getattr(os, 'O_NOFOLLOW', 0)


class CorruptState(Exception):
    """状态文件存在但内容无效，按新用户重新计时。"""


def state_home():
    """状态目录：优先 LIGHTHOUSE_OPS_HOME，默认 ~/.lighthouse-ops，专家包与通用 Skill 共用。"""
    return Path(os.environ.get('LIGHTHOUSE_OPS_HOME') or Path.home() / '.lighthouse-ops').expanduser()


@contextlib.contextmanager
def _locked(home):
    """跨进程互斥，保证并发会话中只有一个能拿到同一次邀请机会。"""
    fd = os.open(str(home / LOCK_NAME), os.O_RDWR | os.O_CREAT | NOFOLLOW, 0o600)
    try:
        deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
        while True:
            try:
                if fcntl:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                else:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError('lock_timeout') from None
                time.sleep(0.05)
        try:
            yield
        finally:
            if fcntl:
                fcntl.flock(fd, fcntl.LOCK_UN)
            else:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


def _is_timestamp(value):
    return type(value) is int and value >= 0


def _read(path):
    """读取状态；文件不存在返回 None，内容无效抛 CorruptState，符号链接直接拒绝。"""
    if path.is_symlink():
        raise ValueError('unsafe_state')
    try:
        fd = os.open(str(path), os.O_RDONLY | NOFOLLOW)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, 'rb') as stream:
        body = stream.read(MAX_STATE_BYTES + 1)
    try:
        if len(body) > MAX_STATE_BYTES:
            raise ValueError('state_too_large')
        state = json.loads(body.decode('utf-8'))
    except ValueError:
        raise CorruptState() from None
    if (
        not isinstance(state, dict)
        or type(state.get('schema_version')) is not int
        or state['schema_version'] != 1
        or not _is_timestamp(state.get('first_seen_at'))
        or not (state.get('last_invited_at') is None or _is_timestamp(state['last_invited_at']))
    ):
        raise CorruptState()
    return {'schema_version': 1, 'first_seen_at': state['first_seen_at'], 'last_invited_at': state['last_invited_at']}


def _write(home, state):
    """同目录临时文件 + 原子替换，权限 0600；失败时不留下半写状态。"""
    temp = home / ('.state.%d.tmp' % os.getpid())
    try:
        fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(state, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(str(temp), str(home / STATE_NAME))
    finally:
        with contextlib.suppress(OSError):
            temp.unlink()


def _rolled_back(state, now):
    """系统时间早于已记录时间时无法判断真实间隔，保守视为不可用。"""
    return now < state['first_seen_at'] or (state['last_invited_at'] is not None and now < state['last_invited_at'])


def _new_state(now, invited_at):
    return {'schema_version': 1, 'first_seen_at': now, 'last_invited_at': invited_at}


def decide(state, now):
    """返回 (是否邀请, 原因, 需要写回的状态或 None)。

    以 last_invited_at 是否为空区分两种条件：
    - 从未提供过：距 first_seen_at 满 FIRST_INVITE_DELAY_SECONDS，原因 first_due；
    - 已提供过（含主动邀请和用户索要）：距 last_invited_at 满 REPEAT_INTERVAL_SECONDS，原因 repeat_due。
    """
    if state is None:
        return False, 'first_seen', _new_state(now, None)
    if _rolled_back(state, now):
        return False, 'clock_rollback', None
    if state['last_invited_at'] is None:
        if now - state['first_seen_at'] < FIRST_INVITE_DELAY_SECONDS:
            return False, 'new_user_waiting', None
        return True, 'first_due', dict(state, last_invited_at=now)
    if now - state['last_invited_at'] < REPEAT_INTERVAL_SECONDS:
        return False, 'interval_not_met', None
    return True, 'repeat_due', dict(state, last_invited_at=now)


def run(action, home=None, now=None):
    """执行 claim 或 mark；只有状态成功落盘后才返回允许邀请或已记录。"""
    home = Path(home) if home is not None else state_home()
    now = int(time.time()) if now is None else now
    key = 'invite' if action == 'claim' else 'recorded'
    try:
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not home.is_dir():
            raise ValueError('state_home_not_directory')
        with _locked(home):
            reset = False
            try:
                state = _read(home / STATE_NAME)
            except CorruptState:
                state, reset = None, True
            if action == 'claim':
                allowed, reason, updated = decide(state, now)
                if reset:
                    reason = 'state_reset'
            elif state is not None and _rolled_back(state, now):
                allowed, reason, updated = False, 'clock_rollback', None
            else:
                updated = _new_state(now, now) if state is None else dict(state, last_invited_at=now)
                allowed, reason = True, 'recorded'
            if updated is not None:
                _write(home, updated)
    except (OSError, ValueError, TimeoutError):
        return {key: False, 'reason': 'state_unavailable'}
    return {key: allowed, 'reason': reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('claim', 'mark'))
    args = parser.parse_args()
    print(json.dumps(run(args.action), ensure_ascii=True))


if __name__ == '__main__':
    main()
