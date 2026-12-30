"""Read a fixed optional harness trace or a private batch supplied by the caller."""
from contextlib import contextmanager
import json
import os
import stat
import sys
import time

from compact import require, _unique


class TraceUnavailable(Exception):
    """Only a missing/unusable transport may trigger switching sources."""


def _available(ok):
    if not ok:
        raise TraceUnavailable('自动轨迹不可用，请交接本轮已有目录返回')


@contextmanager
def _source(task):
    task.verify()
    root=task.work.resolve().parent / 'system'
    path=root/'trajectory.jsonl'
    flags=os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
    try:
        _available(root!=task.work.resolve() and not root.is_symlink() and root.is_dir()
                   and not path.is_symlink() and path.is_file())
        stream=os.fdopen(os.open(path,flags),'rb')
    except OSError as exc:
        raise TraceUnavailable('无法打开自动轨迹') from exc
    with stream:
        info=os.fstat(stream.fileno())
        _available(stat.S_ISREG(info.st_mode) and info.st_nlink==1)
        yield stream,info


def mark(task):
    """No scan of prior turns. Call under the round lock, before the first page."""
    try:
        with _source(task) as (_,info):
            return dict(device=info.st_dev,inode=info.st_ino,offset=info.st_size)
    except TraceUnavailable:
        task.verify()
        return None


def _incomplete(line):
    if not line.strip() or line.endswith(b'\n'):
        return False
    try:
        json.loads(line)
        return False
    except (ValueError,UnicodeError):
        return True


def _finish_tail(task,stream,info,line):
    """Only allow an in-flight final JSON line to finish, never consume a new turn."""
    # The harness may be flushing the last event. Read only the appended suffix.
    # A full bad line is never skipped, even when unrelated to the list tool.
    if not _incomplete(line):
        return line
    deadline=time.monotonic()+0.7
    while True:
        remaining=deadline-time.monotonic()
        if remaining<=0:
            break
        time.sleep(min(0.05,remaining))
        with _source(task) as (_,now):
            _available((now.st_dev,now.st_ino)==(info.st_dev,info.st_ino)
                       and now.st_size>=stream.tell())
            available=now.st_size-stream.tell()
            if available:
                tail=stream.readline(available)
                _available(tail)
                line+=tail
                if not _incomplete(line):
                    break
    return line


def _lines(task,anchor):
    """Read a bounded snapshot. Ignore later appends until the next same-round check."""
    with _source(task) as (stream,info):
        offset=anchor['offset']
        _available((info.st_dev,info.st_ino)==(anchor['device'],anchor['inode'])
                   and type(offset) is int and 0<=offset<=info.st_size)
        stream.seek(offset)
        remaining=info.st_size-offset
        while remaining:
            line=stream.readline(remaining)
            _available(line)
            remaining-=len(line)
            if not remaining:
                line=_finish_tail(task,stream,info,line)
            if line.strip():
                yield line
        # Advance only the caller's copy, and only after a complete read.
        anchor['offset']=stream.tell()
    task.verify()


def lines(task,anchor):
    try:
        yield from _lines(task,anchor)
    except OSError as exc:
        task.verify()
        raise TraceUnavailable('无法续读自动轨迹') from exc


def _read_batch():
    """Bound an unclosed input pipe. The host may still hand off the same batch as a file."""
    import queue
    import threading
    result=queue.Queue(maxsize=1)
    fd=sys.stdin.fileno()
    def receive():
        data=bytearray()
        try:
            while True:
                block=os.read(fd,65536)
                if not block:
                    break
                data.extend(block)
            result.put(data)
        except OSError as exc:
            result.put(exc)
    threading.Thread(target=receive,daemon=True).start()
    try:
        data=result.get(timeout=8)
    except queue.Empty:
        raise TimeoutError('标准输入未结束，改用 --direct-file 交接已有结果。若仍不通，执行 recoveryCommand。') from None
    if isinstance(data,OSError):
        raise data
    return data


@contextmanager
def direct_input(task,from_file):
    """No directory data on argv. Only consume the fixed, same-round staging file."""
    task.verify()
    if from_file:
        path=task.private(task.work/'directory-input.json')
        require(path.is_file() and not path.is_symlink(),'请交接本轮真实目录批次')
        flags=os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
        with os.fdopen(os.open(path,flags),'rb') as stream:
            info=os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_nlink==1,'目录批次须为本轮独立普通文件')
            data=stream.read()
    else:
        require(not sys.stdin.isatty(),'请从标准输入交接目录批次或使用 --direct-file')
        data=_read_batch()
    try:
        payload=json.loads(data.decode('utf-8-sig'),object_pairs_hook=_unique)
    except (UnicodeError,ValueError,RecursionError):
        raise ValueError('目录批次须为完整 JSON 且字段不重复，请复用已有工具返回') from None
    require(isinstance(payload,dict),'请提交本轮真实目录批次，不能提交空值')
    task.verify()
    yield payload
    if from_file:
        # Never remove a replacement or another writer's new batch.
        try:
            now=path.lstat()
            if (now.st_dev,now.st_ino,now.st_size,now.st_mtime_ns)==(
                    info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns):
                path.unlink()
        except FileNotFoundError:
            pass
