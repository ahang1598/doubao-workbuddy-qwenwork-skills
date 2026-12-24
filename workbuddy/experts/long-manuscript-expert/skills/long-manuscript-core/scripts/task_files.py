"""Describe saved files in the current WorkBuddy task, without searching other tasks."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote


def task_href(path, root):
    relative = path.resolve().relative_to(root.resolve(strict=True))
    return "./" + quote(relative.as_posix(), safe="/")


def chat_href(relative):
    # Keep human-readable letters in the link. Encode Markdown delimiters, spaces and URL syntax.
    return "./" + "".join(c if c.isalnum() else quote(c, safe="/") for c in relative.as_posix())


def save_new_file(root, output, data):
    """Install complete bytes under the task root, accepting a retry of identical content."""
    root = Path(root).resolve(strict=True)
    dest = root / output
    dest.parent.resolve(strict=True).relative_to(root)
    if dest.is_symlink():
        raise ValueError("请选择任务目录里的普通文件名。")
    with TemporaryDirectory(dir=dest.parent) as directory:
        staged = Path(directory) / "draft"
        with staged.open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        try:
            (os.rename if os.name == "nt" else os.link)(staged, dest)
        except FileExistsError:
            if dest.is_symlink() or not dest.is_file() or dest.read_bytes() != data:
                raise ValueError("已有同名文件，请保留它，为新稿另取文件名。")
    if dest.read_bytes() != data:
        raise ValueError("文件读回内容发生变化，请核对已保存的稿件。")
    return dest


def chat_base(scope, workspace=None):
    """Keep file access scoped while making links relative to the bound conversation."""
    scope = Path(scope).resolve(strict=True)
    workspace = Path(workspace).resolve(strict=True) if workspace is not None else None
    if workspace is not None and scope.is_relative_to(workspace):
        return workspace
    # A reopened nested project may have only the task marker, without its original source folder.
    for parent in (scope, *scope.parents):
        if parent == Path.home() or parent.parent == parent:
            break
        if (parent / ".workbuddy" / "memory").is_dir():
            return parent
    return scope


def confirmed_files(root, paths, *, chat_root=None):
    root = Path(root).resolve(strict=True)
    base = Path(chat_root).resolve(strict=True) if chat_root is not None else root
    root.relative_to(base)
    files = []
    links = []
    for item in paths:
        path = (root / item).resolve(strict=True)
        path.relative_to(root)
        href = task_href(path, base)
        if not path.is_file():
            raise ValueError("请选择本次任务已保存的文件")
        digest = sha256(path.read_bytes()).hexdigest()
        files.append({"path": str(path), "href": href, "sha256": digest})
        label = " ".join(path.name.splitlines()).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
        links.append(f"[{label}]({chat_href(path.relative_to(base))})")
    message = "\n".join(links)
    return {"items": files, "delivery_message": message,
            "present_files": {"files": [Path(item["path"]).as_posix() for item in files], "cwd": str(base),
            "explanation": message or "打开本次任务已保存的交付稿。"}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        print(json.dumps(confirmed_files(args.root, args.files), ensure_ascii=False))
    except (OSError, ValueError):
        parser.exit(2, "请检查已选文件位于本次任务目录并可打开。\n")
