#!/usr/bin/env python3
"""Audit heading hierarchy and numbering in a DOCX.

Checks (best-effort)
-------------------
- Which heading styles appear (Heading 1/2/3/...)
- Whether heading levels jump (e.g., Heading 3 immediately after Heading 1)
- Whether paragraphs use numbering without a heading style (common source of broken TOC)

This is not a full style-linter. It is meant as a fast QA signal before you render.
"""

from __future__ import annotations

import argparse
import re
import unicodedata
from collections import Counter
from itertools import groupby
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph


def _body_blocks(container):
    """Read body paragraphs and exhibits, including accepted-view insertions."""
    wrappers = {qn(tag) for tag in ("w:sdt", "w:sdtContent", "w:customXml", "w:ins", "w:moveTo")}
    for element in container:
        if element.tag in {qn("w:p"), qn("w:tbl"), qn("w:altChunk")}:
            yield element
        elif element.tag in wrappers:
            yield from _body_blocks(element)


def _body_paragraphs(container, document):
    return (Paragraph(e, document) for e in _body_blocks(container) if e.tag == qn("w:p"))


def _visible_text(paragraph):
    excluded = {qn("w:del"), qn("w:moveFrom"), qn("w:txbxContent")}
    runs = (node for node in paragraph._p.iter(qn("w:t"))
            if all(parent.tag not in excluded for parent in node.iterancestors()))
    return "".join(node.text or "" for node in runs).strip()


def _heading_level(paragraph) -> int | None:
    """Resolve the actual outline level, including paragraph overrides and custom styles."""
    props = paragraph._p.pPr
    style = paragraph.style
    visited = set()
    named_level = None
    while True:
        outline = props.find(qn("w:outlineLvl")) if props is not None else None
        if outline is not None:
            value = outline.get(qn("w:val"), "")
            return int(value) + 1 if value in tuple("012345678") else None
        if style is None or style.style_id in visited:
            break
        if named_level is None:
            # Some files omit the built-in style's explicit outline definition.
            name = (style.name or "").strip().lower().split()
            if len(name) == 2 and name[0] == "heading" and name[1] in tuple("123456789"):
                named_level = int(name[1])
        visited.add(style.style_id)
        props = style.element.find(qn("w:pPr"))
        style = style.base_style

    return named_level


def _may_use_complex_script(text):
    """Flag ambiguous scripts when Word has separate complex-script sizing."""
    for char in text:
        if char.isascii():
            continue
        if unicodedata.bidirectional(char) in {"R", "AL", "AN", "RLE", "RLO", "RLI", "LRE", "LRO", "LRI", "FSI", "PDI", "PDF"}:
            return True
        if unicodedata.name(char, "").startswith(("LATIN ", "GREEK ", "CYRILLIC ", "COMBINING ")):
            continue
        if unicodedata.category(char)[0] in {"L", "M", "N"}:
            return True
    return False


def _printed_type_sizes(doc, paragraph):
    _, inherited = _spacing_profiles(doc, paragraph.style)
    excluded = {qn(tag) for tag in ("w:del", "w:moveFrom", "w:txbxContent")}
    sizes = set()
    for run in paragraph._p.iter(qn("w:r")):
        if any(parent.tag in excluded for parent in run.iterancestors()):
            continue
        text = "".join(node.text or "" for node in run.findall(qn("w:t"))).strip()
        if not text:
            continue
        direct = run.find(qn("w:rPr"))
        layers = [direct] if direct is not None else []
        style_id = _child_value(direct, "rStyle")
        if style_id:
            style = doc.styles.get_by_id(style_id, WD_STYLE_TYPE.CHARACTER)
            layers.extend(r for s in _style_elements(style) for r in s.findall(qn("w:rPr")))
        layers.extend(inherited)
        if _on(_setting(layers, "vanish")) or _setting(layers, "vertAlign") in {"subscript", "superscript"}:
            continue
        raw = _setting(layers, "sz")
        complex_size = _setting(layers, "szCs")
        if any(_on(_setting(layers, flag)) for flag in ("rtl", "cs")):
            raw = complex_size
        elif complex_size not in {None, raw} and _may_use_complex_script(text):
            sizes.add(None)  # Word selects the size for genuinely ambiguous script runs.
            continue
        sizes.add(int(raw) / 2 if raw is not None and raw.isdigit() else None)
    return sizes


def _title_scale(doc):
    titles, sections, unresolved = set(), set(), []
    excluded = {qn(tag) for tag in ("w:del", "w:moveFrom", "w:txbxContent")}
    for element in doc.element.body.iter(qn("w:p")):
        if any(parent.tag in excluded for parent in element.iterancestors()):
            continue
        paragraph = Paragraph(element, doc)
        if not _visible_text(paragraph):
            continue
        is_title = any(style.get(qn("w:styleId"), "").lower() == "title"
                       or (_child_value(style, "name", "") or "").lower() == "title"
                       for style in _style_elements(paragraph.style))
        if not is_title and _heading_level(paragraph) is None:
            continue
        sizes = _printed_type_sizes(doc, paragraph)
        if None in sizes:
            unresolved.append(_visible_text(paragraph)[:65])
        (titles if is_title else sections).update(size for size in sizes if size is not None)
    if unresolved:
        return False, "Check the effective type size in Word for: " + "; ".join(unresolved)
    if not titles or not sections:
        return False, "No styled title and section-heading pair to compare."
    if len(titles) != 1:
        return False, "The title mixes sizes; compare its main text with the section headings in Word."
    title, heading = next(iter(titles)), max(sections)
    gap = title - heading
    summary = f"Title {title:g} pt, largest used section heading {heading:g} pt, difference {gap:g} pt."
    if gap > 8:
        return True, summary + " Reduce the title size unless the brief or template specifies it."
    if gap < 2:
        return False, summary + " A small or equal size can be intentional; inspect the hierarchy."
    return False, summary


def _has_numbering(p) -> bool:
    # python-docx doesn't expose numbering cleanly; check OOXML
    pPr = p._p.pPr
    if pPr is None:
        return False
    return pPr.numPr is not None


_ORDINAL = re.compile(r"^([0-9]{1,3})(\s*[-–—.:)]\s*|\s+)(\S.*)$")
_OUTLINE = re.compile(r"^(?:\d+(?:\.\d+)+\.?|\([a-z0-9]+\)|[A-Z][.)]|[IVXLCDM]+[.)])\s+", re.I)
_QUANTITY = re.compile(
    r"^(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
    r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?|days?|weeks?|months?|years?|"
    r"hours?|minutes?|percent|percentage|basis|dollars?|euros?|pounds?|USD|EUR|GBP|thousand|million|billion)\b",
    re.I,
)


def _child_value(element, tag, default=None):
    child = element.find(qn("w:" + tag)) if element is not None else None
    return child.get(qn("w:val"), default) if child is not None else default


def _list_reference(p):
    """Resolve numId and ilvl independently, honoring direct list removal."""
    num_id = level = None
    style = p.style
    props = p._p.pPr
    visited = set()
    while True:
        num_pr = props.find(qn("w:numPr")) if props is not None else None
        num_id = num_id if num_id is not None else _child_value(num_pr, "numId")
        level = level if level is not None else _child_value(num_pr, "ilvl")
        if style is None or style.style_id in visited or num_id == "0":
            break
        visited.add(style.style_id)
        props = style.element.find(qn("w:pPr"))
        style = style.base_style
    return num_id, level, visited


def _native_label(numbering, num_id, level, styles):
    """Return simple decimal labels, known non-default schemes, or an unresolved list."""
    def entry(parent, kind, attr, value):
        if parent is not None:
            return next((e for e in parent.findall(qn("w:" + kind))
                         if e.get(qn("w:" + attr)) == value), None)
        return None

    num = entry(numbering, "num", "numId", num_id)
    abstract = entry(numbering, "abstractNum", "abstractNumId", _child_value(num, "abstractNumId"))
    if abstract is None:
        return "manual", None
    if level is None:
        matches = [e.get(qn("w:ilvl")) for e in abstract.findall(qn("w:lvl"))
                   if _child_value(e, "pStyle") in styles]
        if len(matches) > 1:
            return "manual", None
        level = matches[0] if matches else "0"
    base = entry(abstract, "lvl", "ilvl", level)
    override = entry(num, "lvlOverride", "ilvl", level)
    override = override.find(qn("w:lvl")) if override is not None else None
    def setting(tag, default=None):
        return _child_value(override, tag, _child_value(base, tag, default))
    fmt, pattern = setting("numFmt"), setting("lvlText")
    if fmt is None or pattern is None:
        return "manual", None
    if level != "0" or fmt != "decimal" or not re.fullmatch(r"\(?%1\s*[-–—.:)]?\s*", pattern):
        return "other", None
    good = pattern.rstrip() == "%1)" and (setting("suff", "tab") != "nothing" or pattern[-1].isspace())
    return "native", (num_id, good)


def _section_diagnostics(doc, headings):
    try:
        numbering = doc.part.part_related_by(RT.NUMBERING).element
    except KeyError:
        numbering = None
    scopes, nested, parents = {}, set(), []
    manual = []
    for i, p, level in headings:
        while parents and parents[-1][0] >= level:
            parents.pop()
        scope = (parents[-1][1] if parents else None, level)
        # A typed ordinal can be followed by a real Word tab between runs.
        excluded = {qn("w:del"), qn("w:moveFrom"), qn("w:txbxContent")}
        text = "".join((e.text or "") if e.tag == qn("w:t") else " "
                       for e in p._p.iter(qn("w:t"), qn("w:tab"), qn("w:br"))
                       if all(a.tag not in excluded for a in e.iterancestors())).strip()
        num_id, list_level, styles = _list_reference(p)
        kind, value = "none", None
        if num_id and num_id != "0":
            kind, value = _native_label(numbering, num_id, list_level, styles)
            if kind == "manual":
                manual.append(f"p#{i}: inspect the unresolved native numbering in Word: {text[:80]!r}")
        elif _OUTLINE.match(text):
            kind = "other"
        else:
            match = _ORDINAL.match(text)
            if match and match[3][0].isalpha() and not _QUANTITY.match(match[3]):
                kind, value = "typed", (int(match[1]), bool(re.fullmatch(r"\)\s+", match[2])))
        if kind != "none":
            nested.update(parent_scope for _, _, parent_scope, _ in parents)
            if any(parent_kind in {"typed", "native", "other"} for _, _, _, parent_kind in parents):
                nested.add(scope)
        scopes.setdefault(scope, []).append((kind, value, i, text))
        parents.append((level, i, scope, kind))

    findings = []
    for scope, rows in scopes.items():
        if scope in nested or any(r[0] == "other" for r in rows):
            continue  # A multilevel or prescribed scheme needs its own conventions.
        for kind, series in groupby(rows, key=lambda r: (r[0], r[1][0] if r[0] == "native" else None)):
            group = list(series)
            if kind[0] == "typed":
                # An ordered 1, 2, ... sequence distinguishes section ordinals from quantities.
                sequence = [r[1][0] for r in group]
                if sequence != list(range(1, len(group) + 1)):
                    continue
            if kind[0] in {"typed", "native"} and len(group) >= 2:
                for _, (_, good), i, text in group:
                    if not good:
                        findings.append(f"p#{i}: use a closing parenthesis and a space or tab: {text[:80]!r}")
    return findings, manual


def _style_elements(style):
    visited = set()
    while style is not None and style.style_id not in visited:
        visited.add(style.style_id)
        yield style.element
        style = style.base_style


def _spacing_profiles(doc, style, paragraph=None):
    """Effective paragraph and paragraph-mark properties, nearest declarations first."""
    p_props, r_props = [], []
    if paragraph is not None and paragraph._p.pPr is not None:
        p_props.append(paragraph._p.pPr)
        r_props.append(paragraph._p.pPr.find(qn("w:rPr")))
    for element in _style_elements(style):
        p_props.append(element.find(qn("w:pPr")))
        r_props.append(element.find(qn("w:rPr")))
    defaults = doc.styles.element
    p_props.extend(defaults.xpath("w:docDefaults/w:pPrDefault/w:pPr"))
    r_props.extend(defaults.xpath("w:docDefaults/w:rPrDefault/w:rPr"))
    return [p for p in p_props if p is not None], [r for r in r_props if r is not None]


def _setting(props, tag, attribute="val", default=None):
    for part in props:
        child = part.find(qn("w:" + tag))
        if child is not None:
            value = child.get(qn("w:" + attribute))
            if value is not None:
                return value
            if attribute == "val" and tag in {"vanish", "specVanish", "pageBreakBefore", "rtl", "cs"}:
                return "1"
    return default


def _on(raw):
    return raw in {"1", "on", "true"}


def _body_measures(profiles):
    """Font size and nominal line height, in points. Word determines final glyph metrics."""
    pp, rp = profiles
    try:
        size = float(_setting(rp, "sz")) / 2
        line = float(_setting(pp, "spacing", "line", "240"))
    except (TypeError, ValueError):
        return None
    rule = _setting(pp, "spacing", "lineRule", "auto")
    if rule == "exact":
        return size, line / 20, rule
    if rule == "atLeast":
        return size, max(size, line / 20), rule
    return (size, size * line / 240, rule) if rule == "auto" else None


def _preceding_body(doc, p, profile):
    """Use the size of the preceding prose, even when set on its runs."""
    pp, rp = profile
    sizes = Counter()
    for run in p.runs:
        weight = len(run.text.strip())
        if not weight:
            continue
        direct = run._r.rPr
        props = [direct] if direct is not None else []
        character_style = _child_value(direct, "rStyle")
        if character_style:
            style = doc.styles.get_by_id(character_style, WD_STYLE_TYPE.CHARACTER)
            props.extend(r for s in _style_elements(style) for r in s.findall(qn("w:rPr")))
        props.extend(rp)
        measures = _body_measures((pp, props))
        if measures and not _on(_setting(props, "vanish")):
            sizes[measures] += weight
    if sizes:
        measures, weight = sizes.most_common(1)[0]
        if weight * 2 > sum(sizes.values()):
            return measures
    return _body_measures(profile)


def _layout_events(el):
    events = el.xpath(".//w:br|.//w:cr|.//w:lastRenderedPageBreak|.//w:t|.//w:drawing|.//w:pict|.//w:object|.//w:fldChar|.//w:fldSimple")
    excluded = {qn("w:del"), qn("w:moveFrom"), qn("w:txbxContent")}
    for e in events:
        if any(a.tag in excluded for a in e.iterancestors()):
            continue
        if e.tag == qn("w:lastRenderedPageBreak"):
            yield "cached page"
        elif e.tag == qn("w:br"):
            yield e.get(qn("w:type"), "textWrapping")
        elif e.tag == qn("w:cr"):
            yield "textWrapping"
        elif e.tag != qn("w:t") or (e.text or "").strip():
            yield "content"


def _return_quality(gap_profile, events, targets, heading_props):
    """Return a structural issue or a question for Word when the XML is ambiguous."""
    pp, rp = gap_profile
    if _on(_setting(rp, "vanish")) or _on(_setting(rp, "specVanish")):
        return "issue", "the return has a hidden paragraph mark"
    if "textWrapping" in events:
        return "issue", "the empty paragraph contains an extra line break"
    actual = _body_measures((pp, rp))
    if actual is None or not targets:
        return "manual", "inspect the unresolved return size or line spacing in Word"
    size, pitch, rule = actual
    sized = [m for m in targets if abs(m[0] - size) <= 0.5]
    if not any(abs(m[1] - pitch) <= 0.6 for m in sized):
        detail = f"return is {size:g} pt with {pitch:g} pt nominal line height; body sizes are "
        detail += ", ".join(f"{s:g}" for s in sorted({t[0] for t in targets})) + " pt"
        # Exact leading and Word's automatic font metrics aren't directly comparable.
        if sized and all(m[2] != rule for m in sized) and pitch >= size:
            return "manual", detail + "; compare the rendered line heights in Word"
        return "issue", detail
    if _setting(heading_props, "spacing", "beforeLines", "0") != "0" or _setting(heading_props, "spacing", "before", "0") != "0":
        return "issue", "the heading adds space before on top of the return"
    return None, None


def _spacing_diagnostics(doc):
    normal_style = doc.styles.default(WD_STYLE_TYPE.PARAGRAPH)
    normal = _body_measures(_spacing_profiles(doc, normal_style))
    # The type of a new section belongs to its own closing sectPr, including body/sectPr.
    blocks = list(_body_blocks(doc.element.body))
    sections = iter([s for block in blocks for s in block.xpath("w:pPr/w:sectPr")] + doc.element.body.xpath("w:sectPr"))
    next(sections, None)
    findings, manual, gaps = [], [], []
    page_start = True
    in_body = False
    last_body = normal
    p_number = 0
    for el in blocks:
        if el.tag != qn("w:p"):
            page_start, in_body, gaps = False, True, []
            continue
        p_number += 1
        p = Paragraph(el, doc)
        text = _visible_text(p)
        level = _heading_level(p) if text else None
        profile = _spacing_profiles(doc, p.style, p)
        pp, _ = profile
        # Breaks before the first visible item start a page. A break in the middle
        # of a text paragraph does not put the next paragraph at the top of a page.
        events = list(_layout_events(el))
        if _on(_setting(pp, "pageBreakBefore")) or events[:1] == ["page"]:
            page_start, gaps = True, []
        elif events[:1] in (["cached page"], ["column"]):
            page_start, gaps = None, []
        if level == 1:
            label = f"p#{p_number} {(p.text.strip() or text)[:60]!r}"
            if page_start is None:
                manual.append(f"{label}: confirm the cached page or column boundary in Word")
            elif page_start and gaps:
                findings.append(f"{label}: {len(gaps)} empty paragraph(s) before the heading at page start")
            elif in_body and not page_start:
                if len(gaps) != 1:
                    findings.append(f"{label}: expected one empty body-size return, found {len(gaps)}; confirm page position in Word")
                else:
                    targets = [m for m in (normal, last_body) if m is not None]
                    kind, detail = _return_quality(*gaps[0], targets, pp)
                    if kind:
                        (manual if kind == "manual" else findings).append(f"{label}: {detail}")
            in_body = True
        elif text and p.style.style_id in {"Normal", "BodyText", "BodyText2", "BodyText3"}:
            in_body = True  # A prose lead also needs a gap before the first main section.
        if events[-1:] == ["page"]:
            page_start, gaps = True, []
        elif events[-1:] in (["cached page"], ["column"]):
            page_start, gaps = None, []
        elif "content" in events:
            page_start, gaps = False, []
            if level is None and text:
                last_body = _preceding_body(doc, p, profile) or normal
        elif not el.xpath("w:pPr/w:sectPr"):
            gaps.append((profile, events))
        if el.xpath("w:pPr/w:sectPr"):
            start = _child_value(next(sections, None), "type", "nextPage")
            if start in {"nextPage", "oddPage", "evenPage"}:
                page_start, gaps = True, []
            elif start != "continuous":
                page_start, gaps = None, []
    return findings, manual


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit heading hierarchy + numbering usage in a DOCX")
    ap.add_argument("docx", type=Path)
    ap.add_argument("--max_findings", type=int, default=20)
    ap.add_argument("--check", action="store_true", help="Exit with status 1 for an outline jump or a selected section diagnostic.")
    ap.add_argument("--section-numbers", action="store_true",
                    help="Check simple numbered sibling sections for '1) Title'. Use only for new layouts without a prescribed numbering format.")
    ap.add_argument("--section-spacing", action="store_true",
                    help="Check an authored main-section boundary for one empty body-size return. Confirm automatic page breaks in Word.")
    ap.add_argument("--title-scale", action="store_true",
                    help="Check the default title ceiling against the largest used section heading. Omit for prescribed title sizes.")
    args = ap.parse_args()

    if not args.docx.exists():
        raise FileNotFoundError(args.docx)

    doc = Document(str(args.docx))
    h_counts: Counter[int] = Counter()
    jumps: list[str] = []
    numbered_non_heading: list[str] = []
    headings = []

    last_h: int | None = None

    for i, p in enumerate(_body_paragraphs(doc.element.body, doc), start=1):
        style = getattr(p.style, "name", None)
        text = _visible_text(p)
        lvl = _heading_level(p) if text else None
        if lvl is not None:
            if args.section_numbers:
                headings.append((i, p, lvl))
            h_counts[lvl] += 1
            if last_h is None and lvl > 1:
                jumps.append(f"p#{i}: First section starts at Heading {lvl}: {text[:80]!r}")
            elif last_h is not None and lvl > last_h + 1:
                jumps.append(f"p#{i}: Heading {last_h} → Heading {lvl}: {text[:80]!r}")
            last_h = lvl
        if _has_numbering(p) and lvl is None:
            # numbered list without Heading style - often intended to be numbered headings
            if text:
                numbered_non_heading.append(f"p#{i}: style={style!r} text={text[:80]!r}")

    print("HEADING STYLE COUNTS")
    if not h_counts:
        print("- (no Heading styles found)")
    else:
        for lvl in sorted(h_counts):
            print(f"- Heading {lvl}: {h_counts[lvl]}")

    if jumps:
        print("\nPOTENTIAL HEADING LEVEL JUMPS (review)")
        for s in jumps[: args.max_findings]:
            print(f"- {s}")
        if len(jumps) > args.max_findings:
            print(f"- ... ({len(jumps) - args.max_findings} more)")

    if numbered_non_heading:
        print("\nNUMBERING WITHOUT HEADING STYLE (common TOC issue)")
        for s in numbered_non_heading[: args.max_findings]:
            print(f"- {s}")
        if len(numbered_non_heading) > args.max_findings:
            print(f"- ... ({len(numbered_non_heading) - args.max_findings} more)")

    section_issues = []
    if args.section_numbers:
        section_issues, manual = _section_diagnostics(doc, headings)
        print(f"\nDEFAULT NUMBERED SECTIONS: {len(section_issues)} separator issue(s), {len(manual)} manual check(s)")
        for finding in (section_issues + manual)[:args.max_findings]:
            print(f"- {finding}")

    spacing_issues = []
    if args.section_spacing:
        spacing_issues, manual = _spacing_diagnostics(doc)
        print(f"\nMAIN SECTION SPACING: {len(spacing_issues)} issue(s), {len(manual)} manual check(s)")
        for finding in (spacing_issues + manual)[:args.max_findings]:
            print(f"- {finding}")

    print("\nREMINDER")
    print(
        "- TOC relies on Heading styles (Heading 1/2/3...). Avoid manual numbering + direct formatting for headings."
    )

    oversized = False
    if args.title_scale:
        oversized, summary = _title_scale(doc)
        print("\nTITLE SCALE")
        print("- " + summary)

    if args.check and (jumps or section_issues or spacing_issues or oversized):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
