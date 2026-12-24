"""核对当前研报实际要挂出的整批文件。仅输出文件回执和检查范围。"""
import argparse
import base64
from hashlib import sha256
from html import unescape
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import parse_qsl, unquote_to_bytes, urlsplit
from zipfile import ZipFile, BadZipFile

from article_review import inspect_report, read_text
from task_files import confirmed_files, save_new_file


TEXT_TYPES = {".md", ".markdown", ".txt", ".html", ".htm", ".csv", ".tsv", ".json",
              ".svg", ".xml", ".rels", ".vtt", ".srt", ".xhtml", ".yaml", ".yml"}
ARCHIVES = {".zip", ".docx", ".pptx", ".xlsx"}
ACCESS_KEYS = {"share_token", "access_token"}
EMBEDDED_TEXT = re.compile(
    r"""data:(?:text/[\w.+-]+|image/svg\+xml|application/(?:json|xml|xhtml\+xml))"""
    r"""((?:;[\w.+-]+(?:=[\w.+-]+)?)*),([^"'\s<>]+)""", re.I)


def contains_access_link(text):
    # Markdown source may escape the colon in an otherwise transferable link.
    text = unescape(text).replace(r"\:", ":")
    for match in re.finditer(r"""https?://[^\s<>"'）]+""", text, re.I):
        url = urlsplit(match[0])
        for part in (url.query, url.fragment.rsplit("?", 1)[-1]):
            if any(key.casefold() in ACCESS_KEYS and value for key,value in parse_qsl(part)):
                return True
    return False


def check_text(raw, name):
    pending = [raw]
    while pending:
        text = read_text(pending.pop())
        if contains_access_link(text):
            raise ValueError(f"《{name}》中含带访问参数的资料地址。请保留本人原件，另交以题名和日期标注出处的副本。")
        for match in EMBEDDED_TEXT.finditer(text):
            value = unquote_to_bytes(match[2])
            if ";base64" in match[1].lower():
                value = base64.b64decode(value, validate=True)
            pending.append(value)


def check_archive(bundle):
    for member in bundle.infolist():
        name = PurePosixPath(member.filename)
        if member.is_dir():
            continue
        if name.suffix.lower() in TEXT_TYPES:
            check_text(bundle.read(member), name.name)
        elif name.suffix.lower() in ARCHIVES:
            with ZipFile(BytesIO(bundle.read(member))) as nested:
                check_archive(nested)


def check_file(path, raw):
    kind = path.suffix.lower()
    if kind in TEXT_TYPES:
        check_text(raw, path.name)
        return "已核对文本"
    if kind in ARCHIVES:
        with ZipFile(BytesIO(raw)) as bundle:
            check_archive(bundle)
        return "已核对包内可读文本"
    return "已核对文件与摘要，未提取二进制正文"


def main_reading_file(path, raw):
    if path.suffix.lower() in {".html", ".htm"}:
        return True
    if path.suffix.lower() == ".zip":
        with ZipFile(BytesIO(raw)) as archive:
            pages = [name for name in archive.namelist() if PurePosixPath(name).suffix.lower() in {".html", ".htm"}]
            return "index.html" in pages or len(pages) == 1
    return False


def fixed_edition(root, path, raw, digest):
    stem = re.sub(r"（交件-[0-9a-f]{12}）$", "", path.stem)
    suffix = f"（交件-{digest[:12]}）{path.suffix}"
    while len((stem + suffix).encode("utf-8")) > 250:
        stem = stem[:-1]
    destination = path.with_name(stem + suffix)
    return save_new_file(root, destination.relative_to(root), raw)


def delivery(root, files, include_access_link=False, report=None, notes=None, keep_versions=(), portable=False):
    root = root.resolve(strict=True)
    primary = (root / report).resolve(strict=True) if report else None
    retained = {(root / item).resolve(strict=True) for item in keep_versions}
    paths = [(root / name).resolve(strict=True) for name in files]
    if (primary and primary not in paths) or not retained.issubset(paths):
        raise ValueError("需要核对或留版的稿件须列入本批实际交件。")
    if (notes or portable) and not primary:
        if len(paths) != 1:
            raise ValueError("请用 --report 指出本批要核对的主要阅读稿。")
        primary = paths[0]
    reviews = {}
    selected = []
    checked = {}
    hashes = []
    editions = {}
    for path in paths:
        path.relative_to(root)
        if not path.is_file():
            raise ValueError("请逐项选择本次实际交给收件人的文件。")
        raw = path.read_bytes()
        hashes.append(sha256(raw).hexdigest())
        if path == primary or main_reading_file(path, raw):
            review = inspect_report(root, path, raw, notes if path == primary else None)
            if portable and path == primary:
                from article_media import verify_portable
                review["portableReferences"] = verify_portable(path, raw)
            reviews[path] = review
        checked[str(path.relative_to(root))] = ("本人已明确选择同时转交资料访问地址"
                                               if include_access_link else check_file(path, raw))
        if path in retained:
            editions[path] = raw
    for path, digest in zip(paths, hashes):
        selected.append(fixed_edition(root, path, editions[path], digest) if path in retained else path)
    result = confirmed_files(root, selected)
    if [item["sha256"] for item in result["items"]] != hashes:
        raise ValueError("随件在核对期间被修改，请从当前版重新交件。")
    result["checkedFiles"] = {str(saved.relative_to(root)): checked[str(path.relative_to(root))]
                              for path, saved in zip(paths, selected)}
    if reviews:
        result["reportReviews"] = {str(saved.relative_to(root)): reviews[path]
                                   for path, saved in zip(paths, selected) if path in reviews}
        if primary or len(reviews) == 1:
            result["reportReview"] = reviews[primary] if primary else next(iter(reviews.values()))
    if retained:
        result["editions"] = {str(path.relative_to(root)): str(saved.relative_to(root))
                              for path, saved in zip(paths, selected) if path in retained}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--include-access-link", action="store_true", help="本人已明确选择将可访问的地址交给这些收件人。")
    parser.add_argument("--report", type=Path, help="本批交付中的主要 HTML 或 ZIP 阅读稿。")
    parser.add_argument("--audit-notes", type=Path, help="作者在本任务内记录的来源和本轮修订重点。")
    parser.add_argument("--keep-version", type=Path, action="append", default=[], help="将所选稿件按本次完整内容留版，再挂出该版本。可重复。")
    parser.add_argument("--portable", action="store_true", help="核对主要阅读稿的媒体在单一交件中可取得、页内链接有对应目标。")
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        result = delivery(args.root, args.files, args.include_access_link, args.report, args.audit_notes,
                          args.keep_version, args.portable)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(2, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False))
