"""把已排好的完整图文稿及其实际引用的本地素材交成一份可携带的文件。"""
import argparse
import base64
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from io import BytesIO
import json
import mimetypes
from pathlib import Path
import re
from urllib.parse import unquote, unquote_to_bytes, urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from article_handoff import check_file, check_text, contains_access_link
from article_review import inspect_report
from task_files import confirmed_files, save_new_file


def plain(text):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", unescape(text))
    text = re.sub(r"""https?://[^\s<>"'）]+""", "", text)
    return "".join(ch.casefold() for ch in text if ch.isalnum())


def urls(text):
    for match in re.finditer(r"""https?://[^\s<>"'\[\]，。；、（）]+""", unescape(text), re.I):
        value = match[0]
        depth = 0
        for index, char in enumerate(value):
            if char == "(":
                depth += 1
            elif char == ")":
                if not depth:
                    value = value[:index]
                    break
                depth -= 1
        yield value.rstrip(".,;!?")


def manuscript_blocks(markdown):
    """提取排版前可逐段核对的正文文字，列表序号、表格线和链接写法可随排版改变。"""
    for line in markdown.splitlines():
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"^(?:>\s*)+", "", line)
        line = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line)
        for cell in line.strip("|").split("|"):
            value = plain(cell)
            if value:
                yield value


MEDIA_ATTRS = {
    "img": ("src",), "video": ("src", "poster"), "source": ("src",),
    "audio": ("src",), "track": ("src",),
}
MEDIA_TYPES = {".mp4":"video/mp4", ".webm":"video/webm", ".vtt":"text/vtt",
               ".jpg":"image/jpeg", ".png":"image/png", ".webp":"image/webp", ".md":"text/markdown"}
CSS_DEPENDENCY = re.compile(r"@import\b|url\s*\(\s*['\"]?\s*(?![#\s'\"])", re.I)
DEMO_SCRIPT = Path(__file__).with_name("article_demo.js")
DEMO_CONTROLS = {"data-demo-play", "data-demo-reset", "data-demo-status"}


class ArticlePage(HTMLParser):
    def __init__(self, root, layout, archive, attached, include_access_link, required_paths):
        super().__init__(convert_charrefs=False)
        self.root, self.layout, self.archive = root, layout, archive
        self.attached = attached
        self.include_access_link = include_access_link
        self.reference_labels = 0
        self.html = []
        self.text = []
        self.files = {}
        self.embedded = set()
        self.required_paths = required_paths
        self.required_by_hash = None
        self.links = set()
        self.in_body = False
        self.in_style = False
        self.heading = None
        self.heading_parts = []
        self.sections = {}
        self.media_sections = {}
        self.media = {"img": 0, "video": 0, "audio": 0}
        self.svg_depth = 0
        self.svg_has_content = False
        self.diagrams = 0
        self.player = None
        self.player_has_source = False
        self.demo_count = 0
        self.demo_controls = None
        self.runtime_parts = None

    def demo_attributes(self, tag, attributes):
        if "data-article-demo" in attributes:
            if tag != "figure" or self.demo_controls is not None:
                raise ValueError("每段交互演示需要一幅独立的 figure。")
            phases = json.loads(attributes["data-article-demo"] or "null")
            if not isinstance(phases, list) or not phases:
                raise ValueError("请为交互示意填入播放时点和每一步的可见文字。")
            last = -1
            for step in phases:
                if (not isinstance(step, list) or len(step) != 2 or type(step[0]) is not int
                        or not last < step[0] <= 2147483647 or not isinstance(step[1], str) or not step[1].strip()):
                    raise ValueError("各步使用递增的毫秒时点和非空文字。")
                last = step[0]
            if phases[0][0] != 0:
                raise ValueError("演示的第一步应在点击时立即可见。")
            self.demo_controls = set()
            self.demo_count += 1
            attributes["data-demo-phase"] = "0"
        elif tag == "figure" and self.demo_controls is not None:
            raise ValueError("请把每幅示意图放在独立的 figure 中。")
        controls = DEMO_CONTROLS.intersection(attributes)
        if not controls:
            return
        if len(controls) != 1 or self.demo_controls is None or controls & self.demo_controls:
            raise ValueError("每幅演示各需要一个开始按钮、一个重置按钮和一处状态文字。")
        key, = controls
        if key == "data-demo-status":
            attributes["role"] = "status"
            attributes["aria-live"] = "polite"
        else:
            if tag != "button":
                raise ValueError("开始和重置各需使用可由键盘操作的 button 按钮。")
            attributes["type"] = "button"
            if key == "data-demo-reset":
                attributes["disabled"] = None
            else:
                attributes.pop("disabled", None)
        self.demo_controls.add(key)

    def asset(self, value, embedded=False):
        url = urlsplit(value)
        if url.scheme == "data":
            if not re.match(r"^data:(?:image|video|audio|text/vtt)[/;,]", value, re.I):
                raise ValueError("请给图像、音视频及字幕使用相应的媒体格式。")
            if embedded and self.required_paths - self.embedded:
                if self.required_by_hash is None:
                    self.required_by_hash = {}
                    for file in self.required_paths:
                        self.required_by_hash.setdefault(sha256(file.read_bytes()).digest(), set()).add(file)
                header, _, encoded = value.partition(",")
                payload = unquote_to_bytes(encoded.partition("#")[0])
                if ";base64" in header.lower():
                    payload = base64.b64decode(payload, validate=True)
                self.embedded.update(self.required_by_hash.get(sha256(payload).digest(), ()))
            return value
        if url.scheme or url.netloc or not url.path or Path(unquote(url.path)).is_absolute():
            raise ValueError("请把已选媒体存入本任务，并在排版稿使用它的相对路径。")
        path = (self.layout.parent / unquote(url.path)).resolve(strict=True)
        path.relative_to(self.root)
        if not path.is_file():
            raise ValueError("请核对排版稿里引用的本地文件。")
        if embedded:
            self.embedded.add(path)
        if path not in self.files:
            raw = path.read_bytes()
            if not self.include_access_link:
                check_file(path, raw)
            kind = MEDIA_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            if self.archive:
                name = "media/" + str(len(self.files) + 1) + path.suffix.lower()
                self.archive.writestr(ZipInfo(name), raw)
                self.files[path] = name
            else:
                self.files[path] = "data:" + kind + ";base64," + base64.b64encode(raw).decode("ascii")
        return self.files[path] + ("#" + url.fragment if url.fragment else "")

    def tag(self, tag, attrs, ending):
        attributes = dict(attrs)
        if tag == "script":
            if set(attributes) == {"data-article-demo-runtime"} and ending == ">":
                self.runtime_parts = []
                return
            raise ValueError("交互图可用 figure 的 data-article-demo 定义演示步骤。请将来源页面的脚本留在原稿。")
        if (tag in {"iframe", "object", "embed", "base", "link"} or "srcset" in attributes
                or (tag == "meta" and (attributes.get("http-equiv") or "").lower() == "refresh")):
            raise ValueError("请用内联样式及 img、video 或 audio 排成静态完整正文。外部页面可保留为出处链接。")
        if any(key.startswith("on") for key in attributes) or CSS_DEPENDENCY.search(attributes.get("style") or ""):
            raise ValueError("请将外部样式或脚本依赖改成内联静态版式，图片通过 img 引用。")
        if tag == "body":
            self.in_body = True
        if self.in_body:
            self.demo_attributes(tag, attributes)
            if tag == "svg" or "data-article-demo" in attributes:
                for section in self.sections.values():
                    self.media_sections.setdefault(section, set()).add("diagram")
        if tag == "svg" and self.in_body:
            if not self.svg_depth:
                self.svg_has_content = attributes.get("role") == "img" or bool(attributes.get("aria-label"))
            self.svg_depth += 1
        if tag in {"text", "title", "desc"} and self.svg_depth:
            self.svg_has_content = True
        if tag == "style":
            self.in_style = True
        if self.in_body and re.fullmatch("h[1-6]", tag):
            self.heading = int(tag[1])
            self.heading_parts = []
        if tag == "img" and not attributes.get("src"):
            raise ValueError("正文中的图片还缺少可以带走的图像文件。")
        if tag == "img" and self.in_body and attributes.get("alt"):
            self.text.append(" " + attributes["alt"] + " ")
        if tag in self.media and self.in_body:
            self.media[tag] += 1
            for section in self.sections.values():
                self.media_sections.setdefault(section, set()).add(tag)
        if tag in {"video", "audio"}:
            if self.player:
                raise ValueError("请逐个排好音视频播放器，并为每个播放器提供本地来源。")
            self.player = tag
            self.player_has_source = bool(attributes.get("src"))
        if tag == "source" and self.player and attributes.get("src"):
            self.player_has_source = True
        for attr in MEDIA_ATTRS.get(tag, ()):
            if attributes.get(attr):
                attributes[attr] = self.asset(attributes[attr], embedded=self.in_body)
        for key in ("src", "href", "xlink:href", "background"):
            if attributes.get(key) and key not in MEDIA_ATTRS.get(tag, ()) and tag != "a" and not attributes[key].startswith("#"):
                raise ValueError("页面还有未打包的外部资源，请用正文图片、音视频或出处链接呈现。")
        if tag == "a" and attributes.get("href"):
            href = attributes["href"]
            parsed = urlsplit(href)
            if self.in_body and parsed.scheme.lower() in {"http", "https"}:
                self.links.add(href)
            if parsed.scheme == "data":
                if not re.match(r"^data:(?:image|audio|video)/", href, re.I):
                    attributes.pop("href")
                    attributes.pop("download", None)
                    self.reference_labels += 1
            elif not href.startswith("#") and parsed.scheme.lower() not in {"http", "https", "mailto", "tel"}:
                if parsed.scheme or parsed.netloc or not parsed.path:
                    raise ValueError("请核对正文的资料链接。")
                linked = (self.layout.parent / unquote(parsed.path)).resolve()
                kind = MEDIA_TYPES.get(linked.suffix.lower()) or mimetypes.guess_type(linked.name)[0] or ""
                if kind.startswith(("image/", "video/", "audio/")) or linked in self.attached:
                    attributes["href"] = self.asset(href)
                    attributes.setdefault("download", linked.name)
                else:
                    # The reader gets the source title. Include source documents only when selected.
                    attributes.pop("href")
                    attributes.pop("download", None)
                    self.reference_labels += 1
        rendered = "".join(" " + k + ('="' + escape(v, quote=True) + '"' if v is not None else "") for k,v in attributes.items())
        self.html.append("<" + tag + rendered + ending)

    def handle_starttag(self, tag, attrs):
        self.tag(tag, attrs, ">")

    def handle_startendtag(self, tag, attrs):
        self.tag(tag, attrs, "/>")
        if tag == self.player:
            self.finish_player()
        if tag == "svg" and self.svg_depth:
            self.finish_svg()

    def finish_svg(self):
        self.svg_depth -= 1
        if not self.svg_depth and self.svg_has_content:
            self.diagrams += 1

    def finish_player(self):
        if not self.player_has_source:
            raise ValueError("正文中有音视频缺少实际可播放的媒体来源。")
        self.player = None

    def handle_endtag(self, tag):
        if tag == "script" and self.runtime_parts is not None:
            if "".join(self.runtime_parts) != DEMO_SCRIPT.read_text(encoding="utf-8"):
                raise ValueError("已有交件中的播放代码与随包组件不一致。请从演示步骤重新出件。")
            self.runtime_parts = None
            return
        if tag == "figure" and self.demo_controls is not None:
            if self.demo_controls != DEMO_CONTROLS:
                raise ValueError("交互图需要同时提供开始、重置和状态文字。")
            self.demo_controls = None
        if tag == "svg" and self.svg_depth:
            self.finish_svg()
        if tag == self.player:
            self.finish_player()
        if self.heading and tag == "h" + str(self.heading):
            self.sections = {level:title for level,title in self.sections.items() if level < self.heading}
            self.sections[self.heading] = plain("".join(self.heading_parts))
            self.heading = None
        if tag == "style":
            self.in_style = False
        if tag == "body":
            if self.demo_count:
                self.html.append("<script data-article-demo-runtime>" + DEMO_SCRIPT.read_text(encoding="utf-8") + "</script>")
            self.in_body = False
        self.html.append("</" + tag + ">")

    def handle_data(self, data):
        if self.runtime_parts is not None:
            self.runtime_parts.append(data)
            return
        if self.in_style and CSS_DEPENDENCY.search(data):
            raise ValueError("请把图文稿所用样式直接排在页面中，背景图片可改用正文配图。")
        if self.in_body and not self.in_style:
            self.text.append(data)
            if self.heading:
                self.heading_parts.append(data)
        self.html.append(data)

    def handle_entityref(self, name):
        self.handle_data("&" + name + ";")

    def handle_charref(self, name):
        self.handle_data("&#" + name + ";")

    def handle_decl(self, decl):
        self.html.append("<!" + decl + ">")


def build(root, manuscript, layout, output, sections=(), include_access_link=False, required_media=(), required_files=(), attached=(), audit_notes=None):
    root = root.resolve(strict=True)
    manuscript, layout = [(root / f).resolve(strict=True) for f in (manuscript, layout)]
    for source in (manuscript, layout):
        source.relative_to(root)
    existing = manuscript == layout and layout.suffix.lower() in {".html", ".htm"}
    if (not existing and manuscript.suffix.lower() != ".md") or layout.suffix.lower() not in {".html", ".htm"}:
        raise ValueError("请选择本次 Markdown 定稿与对应排版稿，或选择已交付的完整 HTML 阅读稿。")
    if output.suffix.lower() not in {".html", ".zip"} or (root / output).resolve() in {manuscript, layout}:
        raise ValueError("请为交付件另取一个 .html 或 .zip 文件名。")
    draft = layout.read_text(encoding="utf-8-sig")
    selected = {(root / f).resolve(strict=True) for f in attached}
    expected = {(root / f).resolve(strict=True) for f in required_files}
    for file in selected | expected:
        file.relative_to(root)
    buffer = BytesIO()
    bundle = ZipFile(buffer, "w") if output.suffix.lower() == ".zip" else None
    try:
        page = ArticlePage(root, layout, bundle, selected, include_access_link, expected)
        page.feed(draft)
        page.close()
        if page.demo_controls is not None or page.runtime_parts is not None or (page.demo_count and page.in_body):
            raise ValueError("请检查演示图、播放组件和正文是否已经完整闭合。")
        if page.player:
            raise ValueError("请核对正文中音视频播放器的结束位置。")
        text = plain(" ".join(page.text))
        if existing:
            blocks = [chunk for chunk in page.text if chunk.strip()]
            public = {url for url in page.links if not contains_access_link(url)}
        else:
            source = manuscript.read_text(encoding="utf-8-sig")
            blocks = list(manuscript_blocks(source))
            if any(block not in text for block in blocks):
                raise ValueError("排版稿缺少定稿中的正文。请按本次完整稿核对段落和表格后交件。")
            public = {url for url in urls(source) if not contains_access_link(url)}
        if not blocks:
            raise ValueError("请提供含正文的完整研究稿。")
        if public - page.links:
            raise ValueError("完整正文中的公开出处尚未全部排成可点开的链接。")
        chapter_media = [page.media_sections.get(plain(section), set()) for section in sections]
        if not (any(page.media.values()) or page.diagrams or page.demo_count) or any(not media for media in chapter_media):
            raise ValueError("请把图片或视频放入指定正文小节中，与对应判断及出处一起排版。")
        included = set.union(*chapter_media) if chapter_media else {k for k,count in page.media.items() if count}
        if set(required_media) - included:
            raise ValueError("正文中还缺少本轮点名的媒体类型。")
        if expected - page.embedded:
            raise ValueError("本轮点名的原件尚未排进正文，请核对所选照片或音视频的落点。")
        if selected - page.files.keys():
            raise ValueError("本轮明确随附的资料尚无取件入口，请核对文末来源。")
        counts = {"images":page.media["img"], "diagrams":page.diagrams, "videos":page.media["video"],
                  "audio":page.media["audio"], "public_sources":len(public)}
        markup = "".join(page.html)
        for name, value in counts.items():
            markup = markup.replace("{{article_" + name + "}}", str(value))
        data = markup.encode("utf-8")
        if not include_access_link:
            check_text(data, output.name)
        if bundle:
            bundle.writestr(ZipInfo("index.html"), data, compress_type=ZIP_DEFLATED)
    finally:
        if bundle:
            bundle.close()
    payload = buffer.getvalue() if bundle else data
    review = inspect_report(root, root / output, payload, audit_notes, (manuscript, layout))
    saved = save_new_file(root, output, payload)
    result = confirmed_files(root, [saved])
    result["reportReview"] = review
    result["article"] = {"inputMode":"existingHtml" if existing else "markdownAndLayout",
                         "checkedBlocks":len(blocks), "publicSources":len(public), "media":page.media,
                         "inlineDiagrams":page.diagrams, "interactiveDemos":page.demo_count,
                         "sourceLabelsOnly":page.reference_labels, "localFiles":len(page.files)}
    quantities = [(page.media["img"], "张图片"), (page.diagrams, "幅示意图"), (page.media["video"], "段视频"), (page.media["audio"], "段音频")]
    summary = "正文包含" + "、".join(str(n) + " " + label for n,label in quantities if n) + "。"
    result["delivery_message"] = summary + "\n" + result["delivery_message"]
    result["present_files"]["explanation"] = result["delivery_message"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--manuscript", type=Path)
    inputs.add_argument("--existing-html", type=Path, help="把已交的完整 HTML 原样排入一个可携带的新文件。")
    parser.add_argument("--layout", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--section", action="append", default=[], help="应有图像或视频的原文章节标题，可重复。")
    parser.add_argument("--require-media", choices=("img","video","audio"), action="append", default=[], help="本人明确要求的媒体类型，可重复。")
    parser.add_argument("--require-file", type=Path, action="append", default=[], help="本轮指定放入正文的具体素材，使用任务内路径，可重复。")
    parser.add_argument("--attach-source", type=Path, action="append", default=[], help="用户明确要随件的来源文档，使用任务内路径。默认保留出处题名。")
    parser.add_argument("--include-access-link", action="store_true", help="本人明确选择将资料访问地址交给指定收件人。")
    parser.add_argument("--audit-notes", type=Path, help="本任务的来源原句、需一同出现的说明和已撤回的旧句。")
    args = parser.parse_args()
    if bool(args.manuscript) != bool(args.layout):
        parser.error("新排版需同时提供 --manuscript 和 --layout；已交的完整稿可单独提供 --existing-html。")
    try:
        result = build(args.root, args.manuscript or args.existing_html, args.layout or args.existing_html, args.out, args.section, args.include_access_link,
                       args.require_media, args.require_file, args.attach_source, args.audit_notes)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False))
