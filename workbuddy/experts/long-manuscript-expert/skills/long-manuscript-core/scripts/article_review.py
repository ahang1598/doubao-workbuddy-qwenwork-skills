"""从交付字节读正文与标题，并把作者选定的修订项逐项对到独立原件。"""
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import PurePosixPath
import re
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile


HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
INLINE = {"span", "a", "em", "strong", "b", "i", "u", "small", "sup", "sub", "mark", "abbr", "code"}
BLOCKS = HEADINGS | {"body", "section", "article", "div", "p", "li", "blockquote", "figcaption", "caption", "dt", "dd"}
SKIP = {"head", "script", "style", "template"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
DECIDED = {"已定", "已拍板", "已批准", "已确认", "已决定", "已通过", "已立项", "决议通过"}


def compact(value):
    return "".join(value.split()).casefold()


def read_text(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gb18030")


class ReportText(HTMLParser):
    def __init__(self, check_headings=True):
        super().__init__()
        self.check_headings = check_headings
        self.blocks = []
        self.words = []
        self.row = None
        self.cell = None
        self.hidden = []
        self.heading = None
        self.inline = []
        self.heading_count = 0

    def flush_text(self):
        value = compact("".join(self.words))
        if value:
            self.blocks.append((value, ()))
        self.words = []

    def flush_cell(self):
        if self.cell is not None:
            self.row.append(compact("".join(self.cell)))
            self.cell = None

    def flush_row(self):
        self.flush_cell()
        if self.row:
            self.blocks.append((" ".join(self.row), tuple(self.row)))
        self.row = None

    def heading_error(self):
        if self.check_headings:
            line, _ = self.getpos()
            raise ValueError(f"请核对 HTML 第 {line} 行前后的标题、编号及内联文字的结束标签，再读一遍目录和手机章名。")

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if self.hidden or tag in SKIP or "hidden" in attributes or attributes.get("aria-hidden") == "true":
            if tag not in VOID:
                self.hidden.append(tag)
            return
        if tag in HEADINGS:
            if self.heading:
                self.heading_error()
            self.heading = tag
            self.heading_count += 1
        elif self.heading and tag in INLINE:
            self.inline.append(tag)
        if tag == "tr":
            self.flush_text()
            self.flush_row()
            self.row = []
        elif self.row is not None and tag in {"td", "th"}:
            self.flush_cell()
            self.cell = []
        elif self.row is None and tag in BLOCKS:
            self.flush_text()

    def handle_endtag(self, tag):
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
            return
        if tag in HEADINGS:
            if self.heading != tag or self.inline:
                self.heading_error()
            self.heading = None
        elif self.heading and tag in INLINE:
            if not self.inline or self.inline.pop() != tag:
                self.heading_error()
        if tag in {"tr", "table"}:
            self.flush_row()
        elif self.row is not None and tag in {"td", "th"}:
            self.flush_cell()
        elif self.row is None and tag in BLOCKS:
            self.flush_text()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.hidden:
            return
        if self.cell is not None:
            self.cell.append(data)
        elif self.row is None:
            self.words.append(data)

    def close(self):
        super().close()
        if self.heading:
            self.heading_error()
        self.flush_row()
        self.flush_text()


def read_page(raw, check_headings=True):
    page = ReportText(check_headings)
    page.feed(read_text(raw))
    page.close()
    return page


def source_passages(path, raw):
    suffix = path.suffix.lower()
    if suffix in {".html", ".htm"}:
        return [text for text, _ in read_page(raw, check_headings=False).blocks]
    if suffix == ".docx":
        try:
            with ZipFile(BytesIO(raw)) as archive:
                doc = ET.fromstring(archive.read("word/document.xml"))
        except (BadZipFile, KeyError, ET.ParseError) as error:
            raise ValueError("请重新取得能正常打开和读取正文的 Word 原件。") from error
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        return ["".join(run.text or "" for run in para.findall(".//w:t", ns))
                for para in doc.findall(".//w:p", ns)]
    if suffix not in {".md", ".txt", ".srt", ".vtt", ".csv", ".tsv"}:
        raise ValueError("请从原件取回可定位的逐字稿、核对过的摘录或原始文档，并按原页码或时间码保存。")
    text = read_text(raw).replace("\r\n", "\n").replace("\r", "\n")
    if suffix in {".csv", ".tsv"}:
        import csv
        from io import StringIO
        return [" ".join(row) for row in csv.reader(StringIO(text), delimiter="," if suffix == ".csv" else "\t")]
    if suffix in {".srt", ".vtt"}:
        return re.split(r"\n[ \t]*\n", text)
    # Keep soft wraps within a paragraph, but never invent a quotation across two excerpts.
    return re.split(r"\n[ \t]*\n|\n(?=[ \t]*(?:\[?\d{1,3}:\d{2}|[-*] |#{1,6} ))", text)


def text_list(values, label):
    if not isinstance(values, list) or not values or any(not isinstance(s, str) or not s.strip() for s in values):
        raise ValueError(f"请填写{label}的非空文字列表。")
    return [compact(s) for s in values]


def audit_claims(root, page, notes, report_hashes, excluded):
    notes = (root / notes).resolve(strict=True)
    notes.relative_to(root)
    raw_notes = notes.read_bytes()
    claims = json.loads(raw_notes.decode("utf-8-sig"))
    if not isinstance(claims, list) or not claims:
        raise ValueError("请按本轮实际关注的判断列出核对项。")
    rejected_hashes = set(report_hashes) | {sha256(raw_notes).digest()}
    sources = {}
    receipt = []
    for item in claims:
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip()
                                               for k in ("topic", "source", "quote")):
            raise ValueError("每项需有主题、当前任务中的原件及可定位的原句。")
        label = item["topic"]
        source = (root / item["source"]).resolve(strict=True)
        source.relative_to(root)
        if source not in sources:
            raw = source.read_bytes()
            digest = sha256(raw)
            if source in excluded or digest.digest() in rejected_hashes:
                raise ValueError(f"《{label}》请与独立原始材料核对，排版稿、交件和核对表不能作自身的依据。")
            sources[source] = (digest.hexdigest(), [compact(p) for p in source_passages(source, raw)])
        source_hash, passages = sources[source]
        quote = compact(item["quote"])
        places = [i for i, passage in enumerate(passages, 1) if quote in passage]
        if not places:
            raise ValueError(f"《{label}》在所选原件中找不到指定原句，请回到原始材料核对。")
        subjects = text_list(item.get("mentions"), "主题及同义称呼")
        found = [(i, text, cells) for i, (text, cells) in enumerate(page.blocks, 1)
                 if any(subject in text for subject in subjects)]
        if not found:
            raise ValueError(f"《{label}》在交件的段落和表格中找不到，请打开实际阅读稿。")
        pending = item.get("awaitingDecision", False)
        if not isinstance(pending, bool):
            raise ValueError("awaitingDecision 需明确为 true 或 false。")
        if pending and any(cells and DECIDED.intersection(cells) and
                           any(subject in cells[0] or subject in cells for subject in subjects) for _, _, cells in found):
            raise ValueError(f"《{label}》仍待决定，交件内有同一事项的表格行标成已定或已批准。")
        conflicts = item.get("rejectTogether", [])
        if not isinstance(conflicts, list):
            raise ValueError(f"《{label}》请按组列出已与原件核实、不能并列成立的表述。")
        for group in conflicts:
            terms = text_list(group, "同一处会改变判断的冲突措辞")
            for index, text, _ in found:
                clauses = re.split(r"[。！？；!?;\n]", text)
                if any(all(term in clause for term in terms) and any(subject in clause for subject in subjects)
                       for clause in clauses):
                    raise ValueError(f"《{label}》在交件第 {index} 个正文块留有与本轮来源冲突的表述，请核对这一处。")
        requirements = item.get("expectTogether")
        if not isinstance(requirements, list) or not requirements:
            raise ValueError(f"《{label}》需给出读者应在同一段或同一表格行找到的内容。")
        for group in requirements:
            terms = text_list(group, "同一段内核对")
            if not any(all(term in text for term in terms) for _, text, _ in found):
                raise ValueError(f"《{label}》有一组应当同段出现的说明未在交件找到。")
        withdrawn = item.get("remove", [])
        if withdrawn != []:
            phrases = text_list(withdrawn, "本轮要求从全文撤回")
            if any(phrase in text for phrase in phrases for text, _ in page.blocks):
                raise ValueError(f"《{label}》在交件中仍留有本轮明确撤回的原句，请连同正文、图注和表格复查。")
        receipt.append({"topic": label, "sourceSha256": source_hash, "sourcePassages": places,
                        "matchingBlocks": [index for index, _, _ in found]})
    return receipt


def inspect_report(root, path, raw, notes=None, excluded=()):
    root = root.resolve(strict=True)
    report_hashes = {sha256(raw).digest()}
    if path.suffix.lower() == ".zip":
        with ZipFile(BytesIO(raw)) as archive:
            entries = [info for info in archive.infolist() if not info.is_dir() and
                       PurePosixPath(info.filename).suffix.lower() in {".html", ".htm"}]
            index = [info for info in entries if info.filename == "index.html"] or entries
            if len(index) != 1:
                raise ValueError("请选择具有唯一 HTML 阅读入口的交付包。")
            raw = archive.read(index[0])
        report_hashes.add(sha256(raw).digest())
    elif path.suffix.lower() not in {".html", ".htm"}:
        raise ValueError("请选择本次实际挂出的 HTML 或含 HTML 阅读入口的 ZIP。")
    page = read_page(raw)
    result = {"checkedHeadingPairs": page.heading_count, "textBlocks": len(page.blocks)}
    if notes is not None:
        reject = {p.resolve() for p in (*excluded, path)}
        report_hashes.update(sha256(p.read_bytes()).digest() for p in excluded if p.is_file())
        result["literalSourceChecks"] = audit_claims(root, page, notes, report_hashes, reject)
    return result
