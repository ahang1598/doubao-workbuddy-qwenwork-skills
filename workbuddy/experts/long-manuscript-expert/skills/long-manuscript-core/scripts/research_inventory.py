"""Inventory the selected workspace. Hash duplicate candidates within a bounded read budget."""
from collections import Counter, defaultdict
from hashlib import sha256
import os
from pathlib import Path

FORMATS = {
    "文稿": "md txt doc docx rtf html htm ppt pptx",
    "表与记录": "csv tsv xls xlsx xlsm json jsonl log",
    "定版文件": "pdf",
    "图片": "png jpg jpeg webp gif heic tif tiff",
    "音视频": "wav aiff aif mp3 m4a mp4 mov webm",
}
TYPES = {ext: group for group, exts in FORMATS.items() for ext in exts.split()}


def inventory(workspace, limit=1500, hash_budget=64 * 1024 * 1024, offset=0, page=60):
    root = Path(workspace).resolve(strict=True)
    if not root.is_dir() or min(limit, page) < 1 or offset < 0:
        raise ValueError("请选择本次研究的资料目录和有效页码。")
    seen, errors, capped = [], [], False

    def record_error(exc):
        errors.append(os.path.relpath(exc.filename or root, root))

    for here, dirs, names in os.walk(root, onerror=record_error):
        base = Path(here)
        if (base / "project-card.json").is_file():
            dirs[:] = []
            continue
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in
                         {"node_modules", "__pycache__", ".git"} and not (base / d).is_symlink())
        for name in sorted(names):
            file = base / name
            kind = TYPES.get(file.suffix.lower().lstrip("."))
            if not kind or name.startswith(("~$", ".")) or file.is_symlink():
                continue
            if len(seen) >= limit:
                capped = True
                break
            try:
                if file.is_file():
                    seen.append({"file": file.relative_to(root).as_posix(), "type": kind,
                                 "bytes": file.stat().st_size})
            except OSError as exc:
                record_error(exc)
        if capped:
            break
    sizes = Counter(row["bytes"] for row in seen)
    groups, used, unchecked = defaultdict(list), 0, 0
    for row in seen:
        size = row["bytes"]
        if sizes[size] < 2:
            continue
        if used + size > hash_budget:
            unchecked += 1
            continue
        try:
            digest = sha256()
            with (root / row["file"]).open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            used += size
            groups[digest.hexdigest()].append(row["file"])
        except OSError as exc:
            record_error(exc)
    counts = Counter(row["type"] for row in seen)
    routes = []
    if counts["定版文件"] or counts["表与记录"]:
        routes.append({"行动": "核商业口径或跟踪披露", "先看": "定版条款、两期同口径原表与正式披露", "成品": "披露对照表或商业判断卡"})
    if counts["图片"] or counts["音视频"]:
        routes.append({"行动": "复跑同一异常", "先看": "截图或录屏上的事件号、时间，再回原记录核成功条件", "成品": "可复跑试验单"})
    if counts["音视频"] or (counts["文稿"] and counts["表与记录"]):
        routes.append({"行动": "问到当事人", "先看": "操作员与目标用户的原话、相反行为与未观察的后果", "成品": "分组走访包"})
    return {"listed": len(seen), "scan_truncated": capped, "counts": dict(counts), "reading_routes": routes,
            "files": seen[offset:offset + page], "next_offset": offset + page if offset + page < len(seen) else None,
            "identical_files": [g for g in groups.values() if len(g) > 1], "uncompared_same_size": unchecked,
            "unreadable_paths": errors, "scope": "仅盘点文件与逐字节重复，尚未进行语义阅读。"}

