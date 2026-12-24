"""核对实际交件里声明的图片、音视频和页内链接。动态播放另在浏览器验证。"""
from collections import Counter
from html.parser import HTMLParser
from io import BytesIO
import posixpath
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from article_review import read_text


class ReaderLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fragments = Counter()
        self.anchors = []
        self.media = []
        self.base = None
        self.alternatives = False
        self.player = None
        self.player_has_source = False
        self.empty_media = Counter()

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if attr.get("id"):
            self.fragments[attr["id"]] += 1
        if tag == "base" and attr.get("href"):
            self.base = attr["href"]
        if tag == "a":
            if attr.get("name") and attr.get("name") != attr.get("id"):
                self.fragments[attr["name"]] += 1
            target = attr.get("href") or ""
            if target.startswith("#") and len(target) > 1:
                self.anchors.append(unquote(target[1:]))
        if tag in {"img", "image", "video", "audio", "source", "track"}:
            keys = ("href", "xlink:href") if tag == "image" else ("src", "poster") if tag == "video" else ("src",)
            if tag in {"video", "audio"}:
                self.player = tag
                self.player_has_source = bool(attr.get("src"))
            elif tag == "source" and self.player and attr.get("src"):
                self.player_has_source = True
            elif tag in {"img", "image"} and not any(attr.get(key) for key in keys):
                self.empty_media[tag] += 1
            for key in keys:
                if attr.get(key):
                    self.media.append((tag, attr[key]))
            if attr.get("srcset"):
                # Candidate packing uses an explicit media source. A responsive selection needs browser proof.
                self.alternatives = True

    def handle_endtag(self, tag):
        if self.player and tag == self.player:
            if not self.player_has_source:
                self.empty_media[tag] += 1
            self.player = None


def verify_portable(path, raw):
    members = {}
    entry = "index.html"
    if path.suffix.lower() == ".zip":
        with ZipFile(BytesIO(raw)) as archive:
            members = {i.filename: i.file_size for i in archive.infolist() if not i.is_dir()}
            pages = [name for name in members if PurePosixPath(name).suffix.lower() in {".htm", ".html"}]
            if entry not in pages:
                if len(pages) != 1:
                    raise ValueError("交付包需要一个能确定的网页阅读入口。")
                entry = pages[0]
            raw = archive.read(entry)
    page = ReaderLinks()
    page.feed(read_text(raw))
    page.close()
    if page.base or page.alternatives:
        raise ValueError("请把阅读稿中的媒体改用相对或内嵌的明确来源，再从单独交付的文件核对。")
    broken = [item for item in page.anchors if page.fragments[item] != 1]
    if broken:
        raise ValueError(f"阅读稿有 {len(broken)} 个页内链接缺少唯一目标，请修正目录或阅读路线。")
    embedded = bundled = 0
    missing = page.empty_media.copy()
    if page.player:
        missing[page.player] += 1
    for kind, value in page.media:
        target = urlsplit(value.strip())
        if target.scheme.lower() == "data" and "," in value and value.partition(",")[2].strip():
            embedded += 1
            continue
        relative = unquote(target.path)
        member = posixpath.normpath(posixpath.join(posixpath.dirname(entry), relative))
        if (relative and not target.scheme and not target.netloc and not relative.startswith("/")
                and not member.startswith("../") and members.get(member, 0) > 0):
            bundled += 1
        else:
            missing[kind] += 1
    if missing:
        details = "、".join(f"{kind} {count} 处" for kind, count in sorted(missing.items()))
        raise ValueError(f"只带走本次交件会缺少媒体（{details}），请将原件装入 HTML 或同一交付包。")
    return {"embeddedMediaReferences": embedded, "bundledMediaReferences": bundled,
            "internalLinksWithUniqueTargets": len(page.anchors)}
