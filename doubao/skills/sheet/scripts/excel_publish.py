#!/usr/bin/env python3
"""Read requested calculated values and import the original workbook once."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import tempfile
from pathlib import Path
import subprocess
import sys

from _lo_reuse import dumps_stdout_json, output_file, publish_output
from _xlsx_compat import (
    CompatibilityError,
    CompatibilityLimitError,
    normalize_for_online_import,
    scan_online_compatibility_risks,
)
from excel_recalculate import MISSING_LIBREOFFICE_GUIDANCE, recalculate
from excel_lo_runtime import ProcessStartError, run_managed_process


LOCK_MARKER = b'sheet-publish-lock-v1\n'


class PublishArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        result = dict(status='invalid_arguments', exit_code=2, import_started=False, error=message,
                      action='参数解析失败，本次未启动导入。修正参数后重跑：'
                             'python3 scripts/excel_publish.py ./output.xlsx --state ./publish.json。'
                             '将示例路径替换为本轮文件和状态路径；已有导入时沿用原 --state，不新建回执重导。')
        self.print_usage(sys.stderr)
        print(result['action'], file=sys.stderr, flush=True)
        print(dumps_stdout_json(result), flush=True)
        raise SystemExit(2)


def _digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _save(path, result):
    with output_file(path, mode=0o600) as (stream, directory):
        stream.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
        publish_output(stream, directory, path, overwrite=True)


def _scan_compatibility_target(source, request, scan_source, staging_parent=None):
    if source.suffix.lower() != '.xlsx':
        return dict(status='not_applicable'), []
    expected_sha = request.get('sha256') if isinstance(request, dict) else None
    if scan_source is not None:
        try:
            return dict(status='complete'), scan_online_compatibility_risks(Path(scan_source))
        except CompatibilityError as exc:
            return dict(status='incomplete', error=str(exc)), []
    if expected_sha and staging_parent is not None:
        staged_dir = None
        try:
            staged_dir, verified_copy = _stage_verified_copy(source, expected_sha, staging_parent)
            if staged_dir is None:
                return dict(
                    status='incomplete',
                    error='source file changed or unavailable after import; cannot scan uploaded version',
                ), []
            return dict(status='complete'), scan_online_compatibility_risks(verified_copy)
        except (OSError, CompatibilityError) as exc:
            return dict(status='incomplete', error=str(exc)), []
        finally:
            if staged_dir is not None and staged_dir.exists():
                shutil.rmtree(staged_dir, ignore_errors=True)
    if expected_sha:
        try:
            matches = source.is_file() and _digest(source) == expected_sha
        except OSError:
            matches = False
        if not matches:
            return dict(
                status='incomplete',
                error='source file changed or unavailable after import; cannot scan uploaded version',
            ), []
    try:
        return dict(status='complete'), scan_online_compatibility_risks(source)
    except CompatibilityError as exc:
        return dict(status='incomplete', error=str(exc)), []


def _handoff(result, *, scan_source=None, staging_parent=None, prepared_scan=None):
    request = result.get('request', {})
    source = Path(result['source'])
    name = request.get('name') or source.stem
    artifact = dict(source=result['url'], name=name.replace('/', '-'))
    compatibility = []
    for stage in ['import_submission', 'import']:
        envelope = result.get(stage)
        data = envelope.get('data') if isinstance(envelope, dict) else None
        if isinstance(data, dict) and data.get('extra'):
            compatibility.append(dict(stage=stage, extra=data['extra']))
    cleaned = {key: value for key, value in result.items() if key != 'local_snapshot'}
    if prepared_scan:
        local_scan, local_risks = prepared_scan['local_scan'], prepared_scan['local_risks']
    else:
        local_scan, local_risks = _scan_compatibility_target(
            source, request, scan_source, staging_parent=staging_parent
        )
    compat_payload = dict(reports=compatibility, local_scan=local_scan)
    if local_risks:
        compat_payload['local_risks'] = local_risks
    if compatibility or local_risks or local_scan['status'] == 'incomplete':
        action = (
            '已导入但尚未交付；存在导入兼容提示或本地检查未完成'
            '（见 compatibility.reports、compatibility.local_risks 和 compatibility.local_scan）。'
            '本地风险只是可能受影响的功能，不表示已发生损失；检查未完成也不表示无风险。'
            '先判断提示项是否影响核心需求或可用在线CLI补齐；若不影响或已在线补齐，'
            '仍只将 host_delivery.artifacts 交给宿主产物工具（如 present_files，参数以宿主为准），'
            'URL只填工具参数，回复正文只用产物名指代、不输出URL，不附带本地源文件。'
            '仅当存在无法在线替代的实质性功能/保真损失（或用户明确要求下载/本地文件）时，'
            '才追加本轮完整本地文件（见 source，不含后续在线修改）双交并说明限制；'
            '已知原生敏感性Data Table无法保留时，以本轮保留原生对象的完整Excel承载联动模型，'
            '在线版仍可用且允许交付时保留在线条目并说明限制，不把固定结果或=常数当作模型仍可联动。'
            '用户明确只要在线时不附本地，如实说明限制；仅本地、上传/分享受限或在线不可用时按原交付契约处理。'
            '不重复导入、不为双交额外导出或校验；仅当宿主未提供交付工具时才在正文返回真实URL/路径。'
        )
    elif local_scan['status'] == 'complete':
        action = (
            '已导入但尚未交付；本次导入没有兼容提示（reports 与 local_risks 均为空），默认仅交付在线表格，不做额外在线回查。'
            '若用户明确要求在线核验、已有具体异常或存在未在本地构建的对象，按涉及范围处理后再交付；'
            '否则直接将 host_delivery.artifacts 交给宿主产物工具（如 present_files，参数以宿主为准）交付，'
            'URL只填工具参数，回复正文只用产物名指代、不输出URL；'
            '不要附带本地源文件或默认双交（source 仅为导入中间文件，不含后续在线修改）。'
            '用户口语要求“生成/输出/构建 Excel”不等于要求本地文件，也不得以“含飞书支持的常规图表/活公式/方便离线查看”为由自行附带本地副本。'
            '仅当用户明确要求下载/离线/打印文件，或确认存在飞书无法在线替代的实质性原生特性损失'
            '（如原生敏感性Data Table、飞书无法在线重建的特殊图表）时，才追加本轮完整本地文件并说明差异，'
            '不把固定结果或=常数当作模型仍可联动。'
            '用户明确只要在线时不附本地，如实说明限制；仅本地、上传/分享受限或在线不可用时按原交付契约处理。'
            '不重复导入、不为双交额外导出或校验；仅当宿主未提供交付工具时才在正文返回真实URL。'
        )
    else:
        action = (
            '已导入但尚未交付；当前非 .xlsx 源未执行本地归一化与兼容扫描（local_scan.status=not_applicable），'
            '服务端导入无兼容告警，默认仅交付在线表格；若用户明确要求核验、已有具体异常或源表含复杂公式/格式，按涉及范围抽查处理后再将 '
            'host_delivery.artifacts 交给宿主产物工具（如 present_files，参数以宿主为准）交付，'
            'URL只填工具参数，回复正文只用产物名指代、不输出URL；'
            '不要附带本地源文件或默认双交（source 仅为导入中间文件，不含后续在线修改）。'
            '用户口语要求“生成/输出/构建 Excel”不等于要求本地文件，也不得以“含飞书支持的常规图表/活公式/方便离线查看”为由自行附带本地副本。'
            '仅当用户明确要求下载/离线/打印文件，或确认存在飞书无法在线替代的实质性原生特性损失'
            '（如原生敏感性Data Table、飞书无法在线重建的特殊图表）时，才追加本轮完整本地文件并说明差异，'
            '不把固定结果或=常数当作模型仍可联动。'
            '用户明确只要在线时不附本地，如实说明限制；仅本地、上传/分享受限或在线不可用时按原交付契约处理。'
            '不重复导入、不为双交额外导出或校验；仅当宿主未提供交付工具时才在正文返回真实URL。'
        )
    return dict(cleaned, host_delivery=dict(performed=False, source=result['url'], artifacts=[artifact]),
                compatibility=compat_payload, action=action)


def _is_complete_imported_receipt(result):
    if result.get('status') != 'imported':
        return False
    url = result.get('url')
    if not isinstance(url, str) or not url.strip():
        return False
    delivery = result.get('host_delivery')
    if not isinstance(delivery, dict):
        return False
    artifacts = delivery.get('artifacts')
    if not isinstance(artifacts, list) or not artifacts:
        return False
    compat = result.get('compatibility')
    local_scan = compat.get('local_scan') if isinstance(compat, dict) else None
    return isinstance(local_scan, dict) and local_scan.get('status') in ('complete', 'not_applicable')


def _stage_verified_copy(source, expected_sha256, staging_parent):
    """Copy source into a private staging directory under staging_parent while verifying SHA-256."""
    staged_dir = Path(tempfile.mkdtemp(prefix='.sheet-import-', dir=str(staging_parent)))
    staged_file = staged_dir / source.name
    try:
        digest = hashlib.sha256()
        fd = os.open(str(staged_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            target = os.fdopen(fd, 'wb')
        except BaseException:
            os.close(fd)
            raise
        with target, source.open('rb') as reader:
            for block in iter(lambda: reader.read(1024 * 1024), b''):
                digest.update(block)
                target.write(block)
        if digest.hexdigest() != expected_sha256:
            shutil.rmtree(staged_dir, ignore_errors=True)
            return None, None
        return staged_dir, staged_file
    except BaseException:
        shutil.rmtree(staged_dir, ignore_errors=True)
        raise


def _finish_import(result, receipt, lock, descriptor, *, already_persisted=False, scan_source=None, prepared_scan=None):
    result['action'] = '导入已完成；保留现有在线URL和原始回执，完成剩余操作后交付，不重复导入。'
    calculation = result.get('calculation')
    if isinstance(calculation, dict) and 'action' in calculation:
        result['calculation'] = dict(
            calculation, action='直接复用ranges中的计算值；output仅供取值，不用于编辑或交付。'
                                '已完成导入，剩余修改继续操作现有在线对象，不重算或重新导入。')
    if not already_persisted:
        result['compatibility'] = dict(local_scan=dict(status='incomplete'))
        _lock_identity(lock, descriptor)
        _save(receipt, result)
    completed = _handoff(result, scan_source=scan_source, staging_parent=receipt.parent, prepared_scan=prepared_scan)
    _lock_identity(lock, descriptor)
    try:
        _save(receipt, completed)
    except OSError as exc:
        # The imported receipt is already safely persisted on disk; keep the confirmed
        # online import successful instead of failing on a post-scan receipt write error.
        completed['receipt_update_warning'] = str(exc)
    return completed


def _import_status(envelope, returncode):
    if returncode != 0 or not isinstance(envelope, dict) or envelope.get('ok') is not True:
        return 'import_unknown'
    data = envelope.get('data')
    if not isinstance(data, dict) or data.get('type', 'sheet') != 'sheet':
        return 'import_unknown'
    status = data.get('job_status')
    if data.get('failed') is True or (type(status) is int and status not in (0, 1, 2)):
        return 'import_failed'
    if (data.get('ready') is True and type(status) is int and status == 0
            and isinstance(data.get('url'), str) and data['url'].strip()):
        return 'imported'
    return 'import_pending'


def _resume_command(envelope):
    if not isinstance(envelope, dict) or envelope.get('ok') is not True:
        raise ValueError('缺少完整成功信封，保留原任务输出，不自动续查')
    data = envelope.get('data')
    if not isinstance(data, dict) or data.get('type', 'sheet') != 'sheet':
        raise ValueError('缺少电子表格导入任务回执')
    ticket = data.get('ticket')
    if not isinstance(ticket, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,255}', ticket):
        raise ValueError('缺少可用的原始导入ticket')
    if envelope.get('identity') not in (None, 'user'):
        raise ValueError('非user身份续查可能附带权限变更，按原身份及授权范围手动处理')
    next_command = data.get('next_command')
    if not isinstance(next_command, str) or not next_command.strip():
        raise ValueError('缺少原next_command的身份/profile信息，不猜默认身份或profile')
    command = shlex.split(next_command)
    if not command or command.pop(0) != 'lark-cli':
        raise ValueError('next_command不是受支持的lark-cli续查命令')
    prefix = ['lark-cli']
    if len(command) >= 2 and command[0] == '--profile':
        profile = command[1]
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', profile):
            raise ValueError('原profile格式不支持自动续查')
        prefix.extend(command[:2])
        command = command[2:]
    if command[:2] != ['drive', '+task_result']:
        raise ValueError('只允许原导入任务的drive +task_result续查')
    options = command[2:]
    if len(options) != 6:
        raise ValueError('续查命令只能包含scenario、ticket和as参数')
    values = {}
    for offset in range(0, len(options), 2):
        flag, value = options[offset:offset + 2]
        if flag not in ('--scenario', '--ticket', '--as') or flag in values:
            raise ValueError('续查命令包含重复或不支持的参数')
        values[flag] = value
    if values != {'--scenario': 'import', '--ticket': ticket, '--as': 'user'}:
        raise ValueError('续查必须使用原ticket、import场景和user身份，不切换身份或任务')
    return prefix + ['drive', '+task_result', '--scenario', 'import', '--ticket', ticket, '--as', 'user']


def _resume_import(result, source, receipt, lock, descriptor, timeout):
    submission = result.get('import_submission', result.get('import'))
    if submission is None:
        try:
            submission = json.loads(result.get('stdout', ''))
        except (TypeError, ValueError):
            submission = None
    try:
        command = _resume_command(submission)
    except ValueError as exc:
        result.update(resume=dict(status='manual_required', error=str(exc)),
                      action='保留原回执和本地文件，按 resume.error 恢复原任务，不重新导入。')
        return result
    result['import_submission'] = submission
    result['resume'] = dict(status='querying', command=command)
    result['action'] = '仅续查原导入任务；保留同一state，不上传或创建新表。'
    _lock_identity(lock, descriptor)
    _save(receipt, result)
    try:
        _lock_identity(lock, descriptor)
        completed = run_managed_process(command, timeout, os.environ.copy(), cwd=source.parent, encoding='utf-8')
    except (OSError, subprocess.TimeoutExpired) as exc:
        result['resume'].update(status='query_failed', error=str(exc))
        result['action'] = '续查失败，保留原ticket；按错误修复环境或鉴权后再续查，不轮换接口、重算或重新导入。'
        for key in ('stdout', 'stderr'):
            output = getattr(exc, key, None)
            if output:
                result['resume'][key] = output.decode('utf-8', errors='replace') if isinstance(output, bytes) else output
    else:
        attempt = result['resume']
        attempt.update(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
        try:
            envelope = json.loads(completed.stdout)
        except ValueError:
            envelope = None
        attempt['response'] = envelope
        data = envelope.get('data') if isinstance(envelope, dict) else None
        state = _import_status(envelope, completed.returncode)
        if (state == 'import_unknown' or not isinstance(data, dict)
                or data.get('ticket') != submission['data']['ticket']
                or data.get('scenario') != 'import' or envelope.get('identity') != 'user'):
            attempt['status'] = 'response_rejected'
            result['action'] = '续查未取得匹配原ticket和user身份的有效回执；按 resume.response 处理错误，不原样循环、不重导。'
        else:
            attempt['status'] = 'queried'
            result['status'] = state
            result['import'] = envelope
            if state == 'imported':
                result['url'] = data['url']
                return _finish_import(result, receipt, lock, descriptor)
            elif state == 'import_failed':
                result['action'] = '原导入任务已失败，保留回执与本地文件，按错误处理；不自动新建导入。'
            else:
                result['action'] = '原导入任务仍在处理；下次同一命令只续查一次，不重算或重新导入。'
    _lock_identity(lock, descriptor)
    _save(receipt, result)
    return result


def _lock_identity(path, descriptor):
    current, held = path.lstat(), os.fstat(descriptor)
    if (current.st_dev, current.st_ino) != (held.st_dev, held.st_ino):
        raise OSError('publish lock path was replaced; preserve the existing state')


def _acquire_lock(path):
    path = Path(path)
    if sys.platform == 'win32':
        import msvcrt
    else:
        import fcntl
    created = False
    flags = os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
    if path.is_symlink():
        raise OSError('publish lock must not be a symbolic link')
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | flags, 0o600)
        created = True
    except FileExistsError:
        descriptor = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError('lock must be a regular file')
        if sys.platform == 'win32':
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if created:
            os.write(descriptor, LOCK_MARKER)
            os.fsync(descriptor)
        elif os.read(descriptor, len(LOCK_MARKER) + 1) != LOCK_MARKER:
            raise OSError('legacy or unknown publish lock; recover the existing import first')
        _lock_identity(path, descriptor)
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def publish(file, state, *, name=None, folder_token=None, read_ranges=None, timeout=180):
    source = Path(file).resolve()
    receipt = Path(state).absolute()
    if receipt.is_symlink() or receipt.resolve() == source:
        return dict(status='invalid_input', error='state must be a separate non-symlink file')
    if not source.is_file() or timeout <= 0 or source.suffix.lower() not in ('.xlsx', '.xls', '.csv'):
        return dict(status='invalid_input', error='input must be an existing workbook and timeout must be positive')
    if read_ranges and source.suffix.lower() != '.xlsx':
        return dict(status='invalid_input', error='calculated range reading requires .xlsx')
    lock = receipt.with_name(receipt.name + '.lock')
    try:
        descriptor = _acquire_lock(lock)
    except (OSError, ImportError) as exc:
        return dict(status='state_unavailable', error=str(exc), state=str(receipt),
                    action='保留现有回执；若上次进程中断，先恢复其输出和导入任务，不另建状态文件重导。')
    result = dict(state=str(receipt))
    try:
        request = dict(source=str(source), sha256=_digest(source), name=name,
                       folder_token=folder_token, read_ranges=read_ranges)
        if receipt.exists():
            previous = json.loads(receipt.read_text(encoding='utf-8'))
            if not isinstance(previous, dict):
                raise ValueError('state must contain a JSON object')
            if previous.get('request') != request:
                if previous.get('status') == 'import_not_started' or previous.get('import_started') is False:
                    return dict(
                        status='request_changed',
                        import_started=False,
                        previous=previous,
                        state=str(receipt),
                        action='原回执已确认尚未启动导入（无已创建在线对象），当前输入与原回执不同；'
                               '为避免误用旧计算值，请保留旧回执并改用新的 --state 路径按新输入重新发起导入。',
                    )
                return dict(status='request_changed', previous=previous, state=str(receipt),
                            action='已有导入回执对应其他输入；保留在线修改，在原在线对象上继续，不自动重导。')
            result = dict(previous, reused=True)
            if result.get('status') == 'imported' and result.get('url'):
                if _is_complete_imported_receipt(result):
                    return result
                return _finish_import(result, receipt, lock, descriptor, already_persisted=True)
            if result.get('status') in ('import_pending', 'import_unknown'):
                return _resume_import(result, source, receipt, lock, descriptor, timeout)
            if result.get('status') != 'import_not_started':
                return result
            calculation = result.get('calculation')
            result = dict(status='preparing', request=request, source=str(source), state=str(receipt), reused=True)
            if calculation is not None:
                result['calculation'] = calculation
        else:
            result = dict(status='preparing', request=request, source=str(source), state=str(receipt))
        if read_ranges and 'calculation' not in result:
            calculated = recalculate(str(source), read_ranges=read_ranges)
            result['calculation'] = calculated
            if calculated.get('status') != 'recalculated' or calculated.get('read_status') != 'read':
                action = '尚未导入；按 calculation 处理取值失败，源文件仍可按原交付契约导入。'
                if calculated.get('action'):
                    action = '尚未导入；{} 源文件仍可按原交付契约导入。'.format(calculated['action'])
                if calculated.get('status') == 'skipped_no_libreoffice':
                    action = (f'尚未导入。{MISSING_LIBREOFFICE_GUIDANCE}'
                              '仅当用户已允许在线交付，且导入不依赖这些计算值时，'
                              '对已保存的文件再次运行 excel_publish.py，沿用同一 --state 路径和其余导入参数，'
                              '去掉所有 --read-range 及其范围后继续导入。否则暂停导入。')
                return dict(result, status='values_unavailable', action=action)
            if any(selection.get('error_cells') for selection in calculated.get('ranges', [])):
                return dict(result, status='calculation_errors',
                            action='所需范围含公式错误，尚未导入；处理 calculation 中已报告的错误。')
        if read_ranges and _digest(source) != request['sha256']:
            return dict(result, status='source_changed', action='取值期间源文件变化，尚未导入；使用完成写入的源文件。')
        staged_dir = None
        import_filename = source.name
        import_name = name
        try:
            try:
                staged_dir, raw_staged_file = _stage_verified_copy(source, request['sha256'], receipt.parent)
            except FileNotFoundError:
                return dict(result, status='source_changed',
                            action='准备导入期间源文件变化或不存在，尚未导入；使用完成写入的源文件。')
            except OSError as exc:
                result.update(
                    status='import_not_started',
                    import_started=False,
                    error=str(exc),
                    action='无法准备导入临时副本，尚未启动导入；保留源文件，修复目录权限或运行环境后'
                           '沿同一 --state 恢复；若修改了文件内容，请改用新的 --state 路径重新发起。',
                )
                _lock_identity(lock, descriptor)
                _save(receipt, result)
                return result
            if staged_dir is None:
                return dict(result, status='source_changed',
                            action='准备导入期间源文件变化，尚未导入；使用完成写入的源文件。')
            upload_cwd = staged_dir
            prepared_scan = {}
            if source.suffix.lower() == '.xlsx':
                normalized_dir = staged_dir / 'normalized'
                normalized_target = normalized_dir / source.name
                try:
                    normalized = normalize_for_online_import(raw_staged_file, target_path=normalized_target,
                                                             compatibility=prepared_scan)
                except CompatibilityError as exc:
                    if isinstance(exc, CompatibilityLimitError):
                        compat_action = (
                            '兼容预处理超出安全大小上限，尚未启动导入（与目录权限无关）；'
                            '保留源文件，拆分或精简后请改用新的 --state 路径重新发起导入，'
                            '或在无法在线替代时按交付契约保留本地文件说明限制。'
                        )
                    else:
                        compat_action = (
                            '兼容副本未完成，尚未启动导入；保留源文件，修复具体原因后恢复：'
                            '仅修复目录权限或运行环境（未改动源文件）时可沿同一 --state 恢复；'
                            '若修改了文件内容或参数，请改用新的 --state 路径按新输入重新发起，不将原件当作兼容副本导入。'
                        )
                    result.update(status='import_not_started', import_started=False, error=str(exc),
                                  action=compat_action)
                    _lock_identity(lock, descriptor)
                    _save(receipt, result)
                    return result
                if normalized > 0:
                    upload_cwd = normalized_dir
                    if import_name is None:
                        import_name = source.stem
            try:
                source_unchanged = _digest(source) == request['sha256']
            except FileNotFoundError:
                source_unchanged = False
            if not source_unchanged:
                return dict(result, status='source_changed',
                            action='准备导入期间源文件变化，尚未导入；使用完成写入的源文件。')
            command = ['lark-cli', 'sheets', '+workbook-import', '--file', './' + import_filename]
            if import_name is not None:
                command.extend(['--name', import_name])
            if folder_token is not None:
                command.extend(['--folder-token', folder_token])
            result.update(status='import_unknown',
                          action='不重导；从本次回执、宿主输出恢复 ticket/next_command 或查找本次产物。')
            _lock_identity(lock, descriptor)
            _save(receipt, result)
            try:
                _lock_identity(lock, descriptor)
                completed = run_managed_process(command, timeout, os.environ.copy(), cwd=upload_cwd, encoding='utf-8')
            except (OSError, subprocess.TimeoutExpired) as exc:
                result['error'] = str(exc)
                if isinstance(exc, ProcessStartError):
                    result.update(
                        status='import_not_started',
                        import_started=False,
                        action='CLI进程未启动，未发起导入；保留已保存文件与原state，修复执行环境后使用 '
                               'excel_publish.py 沿用该文件、同一 --state 及原发布参数恢复，不重做构建或编辑。',
                    )
                for key in ('stdout', 'stderr'):
                    output = getattr(exc, key, None)
                    if output:
                        result[key] = output.decode('utf-8', errors='replace') if isinstance(output, bytes) else output
                _lock_identity(lock, descriptor)
                _save(receipt, result)
                return result
            result.update(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
            try:
                envelope = json.loads(completed.stdout)
            except ValueError:
                envelope = None
            result['import'] = envelope
            if isinstance(envelope, dict):
                result.pop('stdout')
            data = envelope.get('data') if isinstance(envelope, dict) else None
            result['status'] = _import_status(envelope, completed.returncode)
            if result['status'] == 'imported':
                result['url'] = data['url']
                return _finish_import(result, receipt, lock, descriptor, scan_source=raw_staged_file,
                                      prepared_scan=prepared_scan)
            elif result['status'] == 'import_pending':
                result['action'] = '导入尚未完成；同一命令按原ticket和安全next_command续查一次，不重算或重导。'
            elif result['status'] == 'import_failed':
                result['action'] = '导入任务已失败，保留回执与本地文件，按错误处理；不自动新建导入。'
            _lock_identity(lock, descriptor)
            _save(receipt, result)
            return result
        finally:
            if staged_dir is not None and staged_dir.exists():
                shutil.rmtree(staged_dir, ignore_errors=True)
    except (OSError, ValueError, TypeError) as exc:
        return dict(result, status='state_error', error=str(exc),
                    action='保留回执和本次宿主输出；不能据此认定未导入，不另建状态文件重导。')
    finally:
        os.close(descriptor)


def main():
    parser = PublishArgumentParser(description=__doc__)
    parser.add_argument('file')
    parser.add_argument('--state', required=True, help='Persistent receipt; repeat to resume an unstarted import or query its existing ticket without reimporting')
    parser.add_argument('--name')
    parser.add_argument('--folder-token')
    parser.add_argument('--read-range', action='append', dest='read_ranges')
    parser.add_argument('--timeout', type=int, default=180)
    args = parser.parse_args()
    result = publish(args.file, args.state, name=args.name, folder_token=args.folder_token,
                     read_ranges=args.read_ranges, timeout=args.timeout)
    result['exit_code'] = 0 if result['status'] == 'imported' else 3
    if result['exit_code']:
        print(result.get('action') or result.get('error') or result['status'], file=sys.stderr, flush=True)
    print(dumps_stdout_json(result), flush=True)
    return result['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
