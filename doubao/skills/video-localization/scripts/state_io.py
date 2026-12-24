"""Read state without hiding corruption, and retain evidence for recovery."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


class StateError(ValueError):
    def __init__(self, code, path, message, **details):
        self.issue = {'code': code, 'file': str(path), 'message': message, **details}
        position = f"（第 {details['line']} 行，第 {details['column']} 列）" if 'line' in details else ''
        super().__init__(f'{path}: {message}{position}')


def read_json(path, *, missing_ok=False, object_only=False):
    path = Path(path)
    try:
        raw = path.read_bytes()
    except FileNotFoundError as error:
        if missing_ok:
            return {}
        raise StateError('json_missing', path, 'JSON 文件不存在') from error
    except OSError as error:
        raise StateError('json_read_failed', path, 'JSON 文件读取失败', errno=error.errno) from error
    try:
        data = json.loads(raw.decode('utf-8'))
        if object_only and not isinstance(data, dict):
            raise StateError('json_wrong_type', path, 'JSON 须为对象')
        return data
    except (UnicodeDecodeError, json.JSONDecodeError, StateError) as error:
        digest = hashlib.sha256(raw).hexdigest()
        directory = path.parent / 'json-diagnostics'
        details = {'sha256': digest, 'bytes': len(raw)}
        try:
            directory.mkdir(exist_ok=True)
            archived = directory / f'{path.name}.{digest[:16]}.raw'
            if not archived.exists():
                fd = os.open(archived, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, 'wb') as output:
                    output.write(raw)
            details['evidence_file'] = str(archived)
        except OSError as archive_error:
            details['evidence_errno'] = archive_error.errno
        if isinstance(error, json.JSONDecodeError):
            details.update(line=error.lineno, column=error.colno, position=error.pos)
        code = error.issue['code'] if isinstance(error, StateError) else 'json_invalid'
        raise StateError(code, path, 'JSON 内容无效，原文件保留', **details) from error


def event(work, stage, **fields):
    data = {'timestamp': datetime.now(timezone.utc).isoformat(), 'pid': os.getpid(),
            'stage': stage, **fields}
    path = Path(work) / 'preparation-events.jsonl'
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, 'a', encoding='utf-8') as stream:
        stream.write(json.dumps(data, ensure_ascii=False) + '\n')
        stream.flush()
