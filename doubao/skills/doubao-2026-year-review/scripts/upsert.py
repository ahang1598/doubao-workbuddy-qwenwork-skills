"""Private atomic writes and short-lived file locks for one authorized run."""
from contextlib import contextmanager
from itertools import count
from pathlib import Path
import os
import tempfile
import time
from compact import require


def _atomic(file, data):
    fd, tmp = tempfile.mkstemp(dir=file.parent, prefix='.writing-')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, file)
    finally:
        Path(tmp).unlink(missing_ok=True)


@contextmanager
def writer_lock(target):
    # The ledger is replaced atomically. Lock a stable sibling file.
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(target.with_name("." + target.name + ".lock"), flags, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            deadline=time.monotonic()+4
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic()>=deadline:
                        raise TimeoutError('本轮文件仍在写入，不重复取页。') from None
                    time.sleep(0.05)
        yield
    finally:
        os.close(fd)


def write(file, content, replace=False):
    path = Path(file)
    require(not path.is_symlink(), "输出位置不能是符号链接")
    require(replace or not path.exists(), "已有同名文件，请另选输出路径或本轮工作目录")
    path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", newline="", encoding="utf-8", dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(content)
        os.replace(tmp, path)
    finally:
        if tmp and tmp.exists():
            tmp.unlink()


def write_report(file, html):
    """Publish a complete HTML file without clobbering a prior report."""
    path = Path(file)
    require(path.suffix.lower()=='.html' and path.stem.strip(), '请选择 HTML 输出路径')
    require(not path.is_symlink(), '报告不能写入符号链接')
    skill = Path(__file__).resolve().parents[1]
    folder = path.parent.resolve()
    require(folder != skill and skill not in folder.parents, '请把报告保存到技能目录之外')
    # macOS uses system aliases for /tmp and /var. Reject links within the
    # requested directory tree and publish only under its resolved parent.
    for p in path.absolute().parents:
        if p.is_symlink():
            require(p in (Path('/tmp'), Path('/var')) and p.resolve()==Path('/private')/p.name,
                    '报告目录不能经过符号链接')
    folder.mkdir(mode=0o700, exist_ok=True, parents=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile('wb', dir=folder, prefix='.report-', delete=False) as f:
            tmp = Path(f.name)
            f.write(html.encode('utf-8'))
            f.flush()
            os.fsync(f.fileno())
        for index in count(1):
            name = path.name if index==1 else f'{path.stem} ({index}){path.suffix}'
            target = folder/name
            try:
                # Both operations create the final name only if it is free.
                if os.name=='nt':
                    os.rename(tmp,target)
                else:
                    os.link(tmp,target)
                return path.with_name(name)
            except FileExistsError:
                require(not target.is_symlink() and target.is_file(),
                        '同名位置不是普通文件，请另选报告路径')
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
