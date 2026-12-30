"""Check scope and bind private artifacts to their approved request."""
from hashlib import sha256
from pathlib import Path
import snapshot
from upsert import writer_lock, _atomic


def authorize(request_path, work_path):
    request, work = Path(request_path), Path(work_path)
    if work.is_symlink() or not work.is_dir() or request.parent.resolve() != work.resolve():
        raise ValueError('请使用本轮确认文件所在的私有目录')
    try:
        plan = snapshot.approved_plan(request)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        raise ValueError(snapshot.BLOCKED) from exc
    if plan['action'] != 'approved' or not plan['consentGranted']:
        raise ValueError(snapshot.BLOCKED)
    plan['runId'] = sha256(('v154-directory/' + plan['consentId']).encode()).hexdigest()[:32]
    return plan
