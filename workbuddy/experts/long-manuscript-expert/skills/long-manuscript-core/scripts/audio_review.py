"""把整理句与本次转写的确切片段配对，供读者在本机选原录音回听。"""
from collections import defaultdict
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from string import Template

from audio_transcript import CLOCK, milliseconds, speaker_label
from task_files import chat_base, confirmed_files, save_new_file


def required_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"请填写{label}。")
    return value.strip()


def moment(value):
    if not isinstance(value, str) or not re.fullmatch(CLOCK, value):
        raise ValueError("所选时间码须取自这次转写，含毫秒。")
    return milliseconds(value)


def unbold(text):
    return re.sub(r"\*\*([^*\n]+)\*\*", r"\1", text)


def selected_rows(segments, draft, notes):
    indexed = defaultdict(list)
    for start, end, speaker, words in segments:
        indexed[milliseconds(start), milliseconds(end), speaker].append((start, end, speaker, words))
    if not isinstance(notes, list) or not notes:
        raise ValueError("请选择要核对的整理句及原始片段。")
    rows = []
    draft = unbold(draft)
    for note in notes:
        if not isinstance(note, dict):
            raise ValueError("请逐项填写整理句、时间码与原话。")
        title = required_text(note.get("title"), "核对事项")
        statement = unbold(required_text(note.get("statement"), "实际整理稿中的原句"))
        if draft.count(statement) != 1:
            raise ValueError(f"《{title}》中的整理句无法在所选稿件唯一定位，请引用足够上下文。")
        sources = note.get("sources")
        if not isinstance(sources, list) or not sources:
            raise ValueError(f"《{title}》还缺转写原句。")
        excerpts = []
        for source in sources:
            if not isinstance(source, dict):
                raise ValueError(f"《{title}》的来源需要起止时间、说话人和原句。")
            key = moment(source.get("start")), moment(source.get("end")), str(source.get("speaker"))
            quote = required_text(source.get("quote"), "对应片段中的逐字引文")
            found = [row for row in indexed.get(key, ()) if quote in row[3]]
            if len(found) != 1:
                raise ValueError(f"《{title}》的引文与所选时间、说话人不能在原转写中唯一对应。")
            if found[0] not in excerpts:
                excerpts.append(found[0])
        explanation = note.get("note", "")
        if not isinstance(explanation, str):
            raise ValueError(f"《{title}》的整理说明须为文字。")
        rows.append((title, statement, explanation.strip(), excerpts))
    return rows


class PriorSelections(HTMLParser):
    """Read source citations from our offline pages, including pages predating shared playback links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sources = False
        self.row = None
        self.field = None
        self.items = []
        self.audio = None
        self.buttons = 0
        self.bound_buttons = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "button" and "clip" in classes:
            self.buttons += 1
        if tag == "main" and "data-sha" in a:
            self.audio = a["data-sha"]
        if tag == "ul" and "sources" in classes:
            self.sources = True
        if not self.sources:
            return
        if tag == "li":
            self.row = {}
        if self.row is None:
            return
        if tag in ("button", "a") and "data-start" in a and "data-end" in a:
            self.row["interval"] = (int(a["data-start"]), int(a["data-end"]))
            self.row["button"] = tag == "button"
        if tag == "time" or tag == "blockquote" or (tag == "span" and "speaker" in classes):
            self.field = tag
            self.row[tag] = ""

    def handle_data(self, data):
        if self.row is not None and self.field:
            self.row[self.field] += data

    def handle_endtag(self, tag):
        if tag == self.field:
            self.field = None
        if tag == "li" and self.row is not None:
            row = self.row
            if "time" in row and "interval" not in row:
                start, end = row["time"].split("–")
                row["interval"] = (moment(start.strip()), moment(end.strip()))
            if "interval" in row:
                if not row.get("span") or not row.get("blockquote"):
                    raise ValueError("旧核稿页的源片段缺少说话人或逐字原句。")
                self.items.append((*row["interval"], row["span"].strip(), row["blockquote"].strip()))
                self.bound_buttons += int(row.get("button", False))
            self.row = None
        if tag == "ul":
            self.sources = False


def keep_previous(root, prior, target, digest, segments, rows):
    if isinstance(prior, str):
        prior = [prior]
    if not isinstance(prior, list) or not all(isinstance(name, str) and name.strip() for name in prior):
        raise ValueError("请逐个列出这次要保留选段的旧核稿页。")
    selected = {row for _, _, _, group in rows for row in group}
    index = {(milliseconds(a), milliseconds(b), speaker_label(s), text.strip()): (a, b, s, text)
             for a, b, s, text in segments}
    retained = []
    prior_sources = set()
    for name in dict.fromkeys(prior):
        page = (root / name).resolve(strict=True)
        if page == target or page.suffix.lower() != ".html":
            raise ValueError("请指定已有的 HTML 核稿页，并给此次修订另取文件名。")
        parser = PriorSelections()
        parser.feed(page.read_text(encoding="utf-8-sig"))
        parser.close()
        if (not parser.items or parser.row is not None or parser.sources or parser.buttons != parser.bound_buttons
                or (digest and parser.audio and parser.audio != digest)):
            raise ValueError("请核对旧页是否来自本次录音，且含有可以对应的原段。")
        for source in parser.items:
            if source not in index:
                raise ValueError("旧页的说话人、起止时间或逐字引文与本次转写不符，请核对源文件。")
            row = index[source]
            prior_sources.add(row)
            if row not in selected:
                selected.add(row)
                retained.append(row)
    if retained:
        rows.append(("沿用上一版的原段", "本次修订保留以下此前选过的片段。", "", retained))
    return len(prior_sources), len(retained)


def recording_signature(path):
    checksum = sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            checksum.update(chunk)
            size += len(chunk)
    if not size:
        raise ValueError("所选录音为空。")
    return checksum.hexdigest(), size


PRICE_MEASURE = r"(?:个坐席|个席位|个账号|坐席|席位|账号|季度|小时|分钟|项目|篇|年|月|季|天|次|席|套|台|人|件|份|单)"
PRICE_BASIS = rf"(?:(?:每(?:一|位|个)?|按){PRICE_MEASURE})(?:(?:每(?:一|位|个)?|按){PRICE_MEASURE})?"
PRICE_PREFIX = re.compile(rf"(?P<basis>{PRICE_BASIS}|(?:坐席|席位|单套|单台)单价)\s*(?:(?:计价|计费|收费|收取|报价|价格|只收|价格为|费用|收|为|是|约)\s*){{0,2}}[：:]?\s*$")
PRICE_SUFFIX = re.compile(rf"^\s*(?:元|块钱|块|人民币)?\s*(?P<basis>{PRICE_BASIS}|(?:/|／|一)\s*(?:个)?{PRICE_MEASURE})")
UNIT_QUESTION = re.compile(r"是否|是不是|不一定|不确定|不是|并非|不能|无法|不代表|不等于|尚未|未说明|未明确|未证实|没说清|未说清|没有明确|仅为假设|假如|如果|待核|待确认|待定|[？?]")
NAMED_PRICE = re.compile(r"^\s*(?:元|块钱)?\s*(?:这里|在此|本身)?\s*(?:是|就是|为|代表|指的是|作为)\s*"
                         r"(?:一个|单个|每个)?(?P<unit>坐席|席位|单套|单台)(?:的)?(?:单价|价格|费用|计价)")


def unit_evidence(words, match):
    before, after = words[:match.start()], words[match.end():]
    found = PRICE_PREFIX.search(before)
    if found:
        prior = before[:found.start()]
        following = after
    else:
        found = PRICE_SUFFIX.match(after)
        if not found:
            return None
        prior = before
        following = after[found.end():]
    if re.search(r"(?:不是|并非|不代表|不等于|能否|是否|未确认|没定|尚未确定|不)\s*$", prior):
        return None
    if re.match(r"\s*(?:元|块钱)?\s*(?:尚待确认|待定|待确认|未明确|吗|还是|[？?])", following):
        return None
    return found.group("basis").strip()


def same_measure(value):
    value = re.sub(r"每一|每位|每个|每|按|一个|个|/|／|\s", "", value)
    return value.replace("坐席", "席").replace("席位", "席").replace("单价", "").replace("单套", "套").replace("单台", "台")


def check_editorial_units(pattern, amount, rows):
    def price_kind(sentence, found):
        kind = (re.search(r"(单价|总价)\s*(?:是|为|约)?\s*$", sentence[:found.start()])
                or re.match(r"\s*(?:元|块钱)?\s*(?:是|就是|为|代表|属于)?\s*(?:整单|整个项目的|套餐的)?(单价|总价)",
                            sentence[found.end():]))
        return kind.group(1) if kind else None

    for title, statement, explanation, excerpts in rows:
        units = {same_measure(unit) for _, _, _, words in excerpts for found in pattern.finditer(words)
                 if (unit := unit_evidence(words, found))}
        kinds = {price_kind(words, found) for _, _, _, words in excerpts if not UNIT_QUESTION.search(words)
                 for found in pattern.finditer(words)}
        if units:
            kinds.add("单价")
        for label, text in (("title", title), ("statement", statement), ("explanation", explanation)):
            for sentence in re.split(r"[。！；\n]", text):
                if UNIT_QUESTION.search(sentence) or (label == "statement" and UNIT_QUESTION.search(explanation)):
                    continue
                for found in pattern.finditer(sentence):
                    claimed = unit_evidence(sentence, found)
                    if not claimed:
                        named = NAMED_PRICE.match(sentence[found.end():])
                        claimed = named.group("unit") if named else None
                    kind = price_kind(sentence, found)
                    if (claimed and same_measure(claimed) not in units) or (kind and kind not in kinds):
                        raise ValueError(f"《{title}》引用的原段没有把 {amount} 与这个计价单位对应。请写明单位待核，或选入明确说明单位的原句。")


def price_context(segments, amounts, rows):
    """Index all literal mentions. Express an example only when its own context supports one."""
    results = []
    for amount in dict.fromkeys(amounts):
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", amount):
            raise ValueError("请给出转写里的原始金额数字。")
        pattern = re.compile(r"(?<![\d.])" + re.escape(amount) + r"(?!\d|\.\d)")
        mentions = []
        for index, (start, end, speaker, words) in enumerate(segments):
            occurrences = list(pattern.finditer(words))
            if not occurrences:
                continue
            preceding = [text for prev, _, who, text in segments[max(0, index-3):index+1]
                         if who == speaker and 0 <= milliseconds(start)-milliseconds(prev) <= 25000]
            context = " ".join(preceding)
            example = bool(re.search(r"为例|举例|比如|举个例", context))
            approved = bool(re.search(r"正式报价为|最终定价|已批准|已签批|成交价为", context))
            units = [unit_evidence(words, item) for item in occurrences]
            mentions.append({"start": start, "end": end, "speaker": speaker, "example": example and not approved,
                             "units": list(dict.fromkeys(u for u in units if u)),
                             "unitUnclear": None in units, "sourceQuote": words})
        if not mentions:
            raise ValueError(f"本次原转写没有找到金额 {amount}。")
        if len(mentions) > 1:
            for title, _, _, _ in rows:
                if pattern.search(title) and re.search(r"只出现|仅出现|唯一一次|只提到一次", title):
                    stamps = "、".join(item["start"] for item in mentions)
                    raise ValueError(f"金额 {amount} 出现在 {stamps}。请把标题写清楚到所指的这一次。")
        unit_seen = any(m["units"] for m in mentions)
        check_editorial_units(pattern, amount, rows)
        times = "、".join(item["start"] for item in mentions)
        line = (f"{amount} 在 {times} 用于举例。这些片段只能支持举例，正式报价还需确认。" if all(m["example"] for m in mentions)
                else f"{amount} 在 {times} 出现。请分别核对这些片段里的报价口径。")
        for mention in mentions:
            if mention["units"]:
                units = "、".join(mention["units"])
                line += f" {mention['start']}，{speaker_label(mention['speaker'])}将 {amount} 与“{units}”对应，原话是“{mention['sourceQuote']}”。"
        unclear = [m["start"] for m in mentions if m["unitUnclear"]]
        if unclear:
            line += f" {'、'.join(unclear)} 的原话未明确 {amount} 的计价单位。"
        results.append({"amount": amount, "mentions": mentions, "explicitUnit": unit_seen, "text": line})
    return results


def section(number, title, statement, explanation, excerpts, playable, positions=None):
    if positions is None:
        positions = {}
    items = []
    for start, end, speaker, words in excerpts:
        interval = escape(start + "–" + end)
        key = (milliseconds(start), milliseconds(end))
        if key in positions:
            anchor, seen = positions[key]
            if (speaker, words) in seen:
                items.append(f'<li><a href="#{anchor}">见已列原段 {interval}</a></li>')
                continue
            seen.add((speaker, words))
            control = f'<a href="#{anchor}" data-start="{key[0]}" data-end="{key[1]}">同一位置 {interval}</a>'
        else:
            anchor = f"source-{len(positions) + 1}"
            positions[key] = (anchor, {(speaker, words)})
            control = (f'<button type="button" class="clip" id="{anchor}" data-start="{key[0]}" data-end="{key[1]}" '
                       f'aria-label="回听 {interval}" disabled>{interval}</button>' if playable else f'<time id="{anchor}">{interval}</time>')
        items.append(f'<li>{control} <span class="speaker">{escape(speaker_label(speaker))}</span>'
                     f'<blockquote>{escape(words)}</blockquote></li>')
    note = f'<p class="note"><strong>整理说明</strong> {escape(explanation)}</p>' if explanation else ""
    return (f'<section id="note-{number}"><h2>{escape(title)}</h2><h3>整理稿</h3><p>{escape(statement)}</p>'
            f'<h3>转写原句</h3><ul class="sources">{"".join(items)}</ul>{note}</section>')


def review(segments, root, output, draft, notes, recording=None, *, task=None, amounts=()):
    root = root.resolve(strict=True)
    base = Path(task).resolve(strict=True) if task is not None else chat_base(root, Path.cwd())
    root.relative_to(base)
    if output.suffix.lower() != ".html":
        raise ValueError("请给核稿页另取一个 .html 文件名。")
    draft = (root / draft).resolve(strict=True)
    notes = (root / notes).resolve(strict=True)
    recording = (root / recording).resolve(strict=True) if recording else None
    target = (root / output).resolve()
    if target in (draft, notes, recording):
        raise ValueError("请保留本次原件，另选核稿页文件名。")
    selected = json.loads(notes.read_text(encoding="utf-8-sig"))
    previous = []
    if isinstance(selected, dict):
        if set(selected) - {"items", "keepFrom"}:
            raise ValueError("核稿选单可填写 items 和 keepFrom。")
        previous = selected.get("keepFrom", [])
        selected = selected.get("items")
    rows = [] if previous and selected == [] else selected_rows(segments, draft.read_text(encoding="utf-8-sig"), selected)
    digest, size = recording_signature(recording) if recording else ("", 0)
    prior_count, carried = keep_previous(root, previous, target, digest, segments, rows) if previous != [] else (0, 0)
    prices = price_context(segments, amounts, rows)
    unique = {row for _, _, _, excerpts in rows for row in excerpts}
    controls = ('<div class="listening"><label for="recording">选择原录音</label>'
                '<input id="recording" type="file" accept="audio/*,video/*,.m4a">'
                '<p id="status" role="status">选好本机的原录音后，点时间码即可回听。</p>'
                '<audio id="player" controls preload="metadata" aria-label="所选原录音"></audio></div>' if recording else "")
    positions = {}
    sections = [section(i, *row, bool(recording), positions) for i, row in enumerate(rows, 1)]
    links = [f'<a href="#note-{i}">{escape(row[0])}</a>' for i, row in enumerate(rows, 1)]
    template = Path(__file__).resolve().parents[1] / "templates/transcript-review.html"
    page = Template(template.read_text(encoding="utf-8")).substitute(
        title=escape(draft.stem), count=len(rows), parts=len(unique),
        prices="".join("<p>" + escape(item["text"]) + "</p>" for item in prices), controls=controls,
        digest=digest, size=size, navigation="".join(links), sections="".join(sections))
    saved = save_new_file(root, output, page.encode("utf-8"))
    result = confirmed_files(root, [saved], chat_root=base)
    result["review"] = {"items": len(rows), "originalSegments": len(unique), "playbackPositions": len(positions),
                        "verifiedPriorSegments": prior_count, "additionalPriorSegments": carried,
                        "recordingSha256": digest or None,
                        "recordingBytes": size if recording else None}
    if prices:
        result["review"]["priceMentions"] = prices
    proposals = []
    if prices:
        for start, _, _, words in sorted(unique, key=lambda item: milliseconds(item[0])):
            if re.search(r"(?:可能|提议|设想|建议|考虑).{0,35}(?:收费|计价)", words):
                proposals.append(f"收费方式仍是提议。{start} 的原话是“{words.strip()}”")
                break
    summary = f"本页整理了 {len(rows)} 项核对内容，涉及 {len(positions)} 个不同的录音位置。"
    result["present_files"]["explanation"] = summary + "\n" + result["delivery_message"]
    result["final_reply"] = "\n\n".join([*proposals, *(p["text"] for p in prices), summary, result["delivery_message"]])
    if recording:
        result["final_reply"] += f"\n\n打开页面后选择《{recording.name}》，点时间码就能回听对应原话。"
    return result
