"""Prepare a WorkBuddy-readable HTML view of the exact editable meeting note."""
from hashlib import sha256
from html import escape
from itertools import count

from urllib.parse import quote

from scoped_writer import ScopedWriter
from task_files import task_href, confirmed_files


STYLE = """body{max-width:760px;margin:36px auto;padding:0 24px 40px;color:#202830;
font:17px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}
h1{font-size:28px;line-height:1.25}h2{font-size:20px;margin:1.5em 0 .4em}
p{margin:.5em 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:12px 16px;
background:#f4f6f8;border-left:3px solid #8197a8;font:inherit}a{color:#185887}
@media print{body{max-width:none;margin:0;padding:0;font-size:11pt}nav{display:none}}"""


def render_preview(markdown, original_name):
    lines = []
    fence = None
    for raw in markdown.splitlines():
        if fence is not None and raw == fence:
            lines.append("</pre>")
            fence = None
        elif fence is not None:
            lines.append(escape(raw) + "\n")
        elif len(raw) >= 3 and not raw.strip("`"):
            lines.append("<pre>")
            fence = raw
        elif raw.startswith("# "):
            lines.append("<h1>" + escape(raw[2:]) + "</h1>")
        elif raw.startswith("## "):
            lines.append("<h2>" + escape(raw[3:]) + "</h2>")
        elif raw:
            lines.append("<p>" + escape(raw) + "</p>")
    if fence is not None:
        lines.append("</pre>")
    return ("<!doctype html>\n<html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>推广决策底稿</title><style>" + STYLE + "</style></head><body><main>"
            + "".join(lines) + "</main><nav><a href=\"./" + escape(quote(original_name, safe=""), quote=True)
            + "\">打开可编辑原稿</a></nav></body></html>\n")


def preview_destination(original, contents):
    # Keep a hand-edited preview, including edits saved under a prior revision name.
    digest = sha256(contents).hexdigest()[:12]
    for index in count():
        if index == 0:
            name = original.stem + ".html"
        elif index == 1:
            name = f"{original.stem}-{digest}.html"
        else:
            name = f"{original.stem}-{digest}-{index}.html"
        path = original.with_name(name)
        if path.is_symlink():
            continue
        if not path.exists():
            return path, False
        if path.is_file() and path.read_bytes() == contents:
            return path, True


def prepare_meeting_preview(original, original_bytes, mode, project=None):
    root = original.parent if project is None else project
    source_href = task_href(original, root)
    if mode not in ("native", "local") or original.read_bytes() != original_bytes:
        raise ValueError("请重新读回本次可编辑原稿。")
    markup = render_preview(original_bytes.decode("utf-8"), original.name)
    contents = markup.encode("utf-8")
    path, ready = preview_destination(original, contents)
    digest = sha256(contents).hexdigest()
    if mode == "local" and not ready:
        operation = sha256(path.name.encode() + b"\0" + contents).hexdigest()
        receipt = ScopedWriter(original.parent).write_new(
            path.name, contents, baselines={}, operation_id="meeting-view-" + operation[:32],
            label="meeting_preview", closure={str(original): sha256(original_bytes).hexdigest()},
        )
        if receipt.get("state") != "completed" or path.read_bytes() != contents:
            raise ValueError("阅读版尚未完整保存，可先打开可编辑原稿。")
        ready = True
    href = task_href(path, root)
    return {
        "meetingPreview": {"path": str(path), "href": href, "alreadySaved": ready,
                           "sha256": digest, "html": markup},
        "editableHref": source_href,
        "present_files": confirmed_files(root, [original, path] if ready else [original])["present_files"],
        "deliveryLinks": f"[打开主管底稿]({href}) · [可编辑原稿]({source_href})",
    }
