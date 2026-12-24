"""Bind research claims to the actual selected source lines and repeat their calculations."""
from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import re

import source_rates
from source_math import display


class EvidenceError(ValueError):
    pass


LINE_REF = re.compile(r"#L(\d+)(?:[-–—](?:L)?(\d+))?$", re.I)
CN_LINE = re.compile(r"第\s*(\d+(?:\s*[-–—至、,，]\s*\d+)*)\s*行")
NUMBER = r"(?<![\d.])\d+(?:\.\d+)?"
FRACTION = re.compile(rf"({NUMBER})\s*(?:[/÷／])\s*({NUMBER})")
PERCENT = re.compile(rf"({NUMBER})\s*[%％]")
TEXT_TYPES = {".md", ".txt", ".tsv", ".csv", ".markdown"}


def compact(text):
    return re.sub(r"\s+", "", str(text))


def citation(path, line):
    return {"locator": path, "line": line}


def import_numbers(value):
    """Expand line references only after the bounds have been checked by the caller."""
    for span in re.split(r"[、,，]", value):
        ends = re.split(r"[-–—至]", span.strip())
        if len(ends) > 2:
            raise EvidenceError("原文行号范围不明确。")
        yield int(ends[0]), int(ends[-1])


@dataclass(frozen=True)
class Fact:
    text: str
    subject: tuple
    support: tuple
    formula: str = ""
    part: Decimal | None = None
    total: Decimal | None = None

    def claim(self):
        return {"text": self.text, "support": [citation(p, n) for p, n in self.support],
                "section": "数字依据"}


class Sources:
    def __init__(self, project):
        self.project = Path(project).resolve()
        folder = self.project / "inputs"
        self.blobs = {}
        self.lines = {}
        self.groups = {}
        if not folder.is_dir():
            return
        if folder.is_symlink():
            raise EvidenceError("请将选定原件保存在项目的资料目录内。")
        for path in sorted(folder.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(self.project).as_posix()
            raw = path.read_bytes()
            self.blobs[rel] = raw
            if path.suffix.lower() not in TEXT_TYPES:
                continue
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                continue
            self.lines[rel] = text.splitlines()

    def inventory(self):
        return [{"locator": p, "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                 "readback_verified": True} for p, raw in self.blobs.items()]

    def anchor(self, item, claim=""):
        item = {"locator": item} if isinstance(item, str) else item
        if not isinstance(item, dict):
            raise EvidenceError("请指明原件及对应行。")
        loc = str(item.get("locator", "")).replace("\\", "/")
        suffix = LINE_REF.search(loc)
        path = loc[:suffix.start()] if suffix else loc
        if path not in self.lines and "inputs/" + path in self.lines:
            path = "inputs/" + path
        if path not in self.lines:
            raise EvidenceError(f"找不到可逐行核对的原件 {path}。")
        lines = self.lines[path]
        title_ref = CN_LINE.search(str(item.get("title", "")))
        given = []
        if suffix:
            given.append([(int(suffix[1]), int(suffix[2] or suffix[1]))])
        if "line" in item:
            try:
                given.append([(int(item["line"]), int(item.get("end_line", item["line"])))])
            except (TypeError, ValueError) as exc:
                raise EvidenceError("原文行号应为正整数。") from exc
        if title_ref:
            given.append(list(import_numbers(title_ref[1])))
        quote = str(item.get("quote") or "")
        if not given:
            needle = compact(quote or claim)
            matches = [i for i, line in enumerate(lines, 1) if needle and needle in compact(line)]
            if len(matches) != 1:
                raise EvidenceError(f"{Path(path).name} 需要明确行号或唯一的原句。")
            given = [[(matches[0], matches[0])]]
        resolved = []
        for ranges in given:
            numbers = []
            for lo, hi in ranges:
                if not 1 <= lo <= hi <= len(lines):
                    raise EvidenceError(f"{Path(path).name} 的第{lo}至{hi}行超出原文。")
                numbers.extend(range(lo, hi + 1))
            resolved.append(tuple(dict.fromkeys(numbers)))
        if any(x != resolved[0] for x in resolved[1:]):
            raise EvidenceError("所写行号与实际定位不一致。")
        positions = resolved[0]
        excerpt = "\n".join(lines[n-1] for n in positions)
        if not excerpt.strip() or (quote and compact(quote) not in compact(excerpt)):
            raise EvidenceError(f"{Path(path).name} 指定行与所引原句不符。")
        return {"locator": path, "line_numbers": list(positions), "title": (
                f"{Path(path).name} 第" + "、".join(map(str, positions)) + "行"),
                "quote": excerpt, "source_sha256": sha256(self.blobs[path]).hexdigest()}

    def table(self, path, question=""):
        return source_rates.table_rows("\n".join(self.lines[path]), question)

    def facts(self, table_path, question="", supplements=()):
        lines = self.lines[table_path]
        groups = self.table(table_path, question)
        if not groups or len({g.label for g in groups}) != len(groups):
            return []
        extra = {}
        for item in supplements:
            label, ref = item["group"], self.anchor(item["source"])
            original = next((g for g in groups if g.label == label), None)
            if original is None or original.total is not None or label in extra:
                raise EvidenceError("补录的组必须对应原件中一项待补的分母。")
            metric = clean_header(original.total_header).removesuffix("总数").removesuffix("数量")
            unit = original.unit
            # A number elsewhere on the same line cannot supply this group's denominator.
            pattern = (re.escape(label) + r"[^。，；;\n]{0,24}?" + re.escape(metric)
                       + r"(?:总数|数量)?\s*(?:为|是|共|计)?\s*(" + NUMBER + r")\s*" + re.escape(unit))
            hit = re.findall(pattern, ref["quote"])
            if len(hit) != 1 or len(ref["line_numbers"]) != 1:
                raise EvidenceError("补录原句须能唯一对应组名、分母指标、数量和单位。")
            excerpt = ref["quote"]
            if re.search(r"另一周|另一月|不同期|不同周|上个统计期|下个统计期", excerpt):
                raise EvidenceError("补录与原台账的统计期不一致，请核对同一期间的分母。")
            # If the same statement also gives the numerator, it must agree with the retained row.
            part_name = clean_header(original.part_header).removeprefix("实际")
            part_pattern = (re.escape(part_name) + r"(?:数量|总数)?\s*(?:仍[是为]?|还是|为|是|共|计)?\s*("
                            + NUMBER + r")\s*" + re.escape(original.part_unit or unit))
            stated = re.findall(part_pattern, excerpt)
            if stated and (original.part is None or any(Decimal(v) != original.part for v in stated)):
                raise EvidenceError("补充原句的分子与原台账不同，请同时核对两处记录后再更新比例。")
            extra[label] = (Decimal(hit[0]), (ref["locator"], ref["line_numbers"][0]))
        records = []
        facts = []
        for g in groups:
            refs = [(table_path, n) for n in dict.fromkeys([g.table_line, g.part_line, g.total_line]) if n]
            if g.label in extra:
                val, origin = extra[g.label]
                refs.append(origin)
                g = replace(g, total=val)
            refs = tuple(refs)
            records.append((g, refs))
            part, total = g.part, g.total
            line = f"{g.label}，{clean_header(g.part_header)}{measure(part, g.part_unit or g.unit)}，{clean_header(g.total_header)}{measure(total, g.unit)}。"
            denominator_ok = comparable(g)
            formula = rate_formula(part, total) if denominator_ok else ""
            if formula:
                line += f"按该组原值计算，{formula}。"
            else:
                line += "该组比例待核。" if total != 0 else "分母为零，该组比例无定义。"
            if g.label in extra:
                line += "分母按本轮补充暂计，待核回单原件。"
            facts.append(Fact(line, (g.label,), refs, formula, part, total))
        usable = [(g, refs) for g, refs in records if comparable(g)]
        for (a, ar), (b, br) in combinations(usable, 2):
            if (a.unit, a.part_unit) != (b.unit, b.part_unit):
                continue
            delta = (b.part / b.total - a.part / a.total) * 100
            direction = "高" if delta >= 0 else "低"
            eq = f"({display(b.part)}/{display(b.total)} − {display(a.part)}/{display(a.total)}) × 100"
            text = f"{b.label}比{a.label}{direction}{display(abs(delta))}个百分点。"
            text += f"计算为 {eq} = {display(delta)} 个百分点。"
            facts.append(Fact(text, (a.label, b.label), distinct(ar + br), eq + " = " + display(delta)))
        if len(records) > 1 and not source_rates.overlap_status("\n".join(lines), "合计 " + question):
            overlap_lines = [(table_path, n) for n, line in enumerate(lines, 1)
                             if source_rates.disjoint_statement(line)]
            if overlap_lines and len({(g.unit, g.part_unit) for g, _ in records}) == 1:
                labels = tuple(g.label for g, _ in usable)
                if len(labels) > 1:
                    part = sum(g.part for g, _ in usable)
                    total = sum(g.total for g, _ in usable)
                    refs = distinct(tuple(overlap_lines) + tuple(r for _, vals in usable for r in vals))
                    eq = rate_formula(part, total)
                    parts = " + ".join(display(g.part) for g, _ in usable)
                    totals = " + ".join(display(g.total) for g, _ in usable)
                    text = "、".join(labels) + f"合计，分子 {parts} = {display(part)}，分母 {totals} = {display(total)}，{eq}。"
                    if extra:
                        text += "含本轮补入的分母，待核回单原件。"
                    facts.append(Fact(text, labels, refs, eq, part, total))
                if len(usable) < len(records) and all(g.part is not None for g, _ in records):
                    groups_all = tuple(g.label for g, _ in records)
                    total_part = sum(g.part for g, _ in records)
                    eq = " + ".join(display(g.part) for g, _ in records) + " = " + display(total_part)
                    text = "、".join(groups_all) + f"合计{clean_header(records[0][0].part_header)}{display(total_part)}{records[0][0].unit}（{eq}）。总体比例需补齐有效分母。"
                    refs = distinct(tuple(overlap_lines) + tuple(r for _, vals in records for r in vals))
                    facts.append(Fact(text, groups_all, refs, eq))
        return facts


def distinct(items):
    return tuple(dict.fromkeys(items))


def clean_header(header):
    return re.sub(r"\s*[（(][^（）()]*[)）]\s*$", "", header).strip()


def measure(number, unit):
    return "待补" if number is None else display(number) + unit


def comparable(group):
    return (group.part is not None and group.total is not None
            and 0 <= group.part <= group.total and group.total > 0 and not group.different_units)


def rate_formula(part, total):
    return f"{display(part)} ÷ {display(total)} = {display(part * 100 / total)}%"


def review_claims(sources, claims, question="", supplements=()):
    all_facts = [fact for path in sources.lines
                 for fact in sources.facts(path, question, [s for s in supplements if s.get("table") == path])]
    checked, computations, errors = [], [], []
    for claim in claims:
        if not claim.get("text"):
            continue
        text = str(claim["text"])
        stage = "source"
        try:
            anchors = [sources.anchor(a, text) for a in claim.get("support", [])]
            if not anchors:
                raise EvidenceError("这条判断缺少可回读的原文位置。")
            stage = "calculation"
            points = {(a["locator"], n) for a in anchors for n in a["line_numbers"]}
            fact = next((f for f in all_facts if text == f.text and set(f.support) <= points), None)
            if fact is None and re.search(r"\d", text):
                quoted = any(compact(text).strip('“”。') in compact(a["quote"]) for a in anchors)
                if quoted and not claim.get("attributed_quote"):
                    text = "原件记载：“" + text + "”"
                if not quoted:
                    fact = match_fraction(text, points, all_facts)
                    if fact is None:
                        raise EvidenceError("表述中的数字、指标或覆盖范围无法从所引原行重新得到。")
            if fact:
                # Publish the recomputed scope and equation, never unverified free text.
                text = fact.text
                anchors = [sources.anchor(citation(p, n)) for p, n in fact.support]
                if fact.formula:
                    computations.append({"text": text, "formula": fact.formula, "anchors": anchors})
            checked.append({**claim, "text": text, "support": anchors})
        except (EvidenceError, InvalidOperation) as exc:
            errors.append({"text": text, "stage": stage, "reason": str(exc)})
    return checked, computations, errors


def match_fraction(text, points, facts):
    fractions = FRACTION.findall(text)
    rates = PERCENT.findall(text)
    if len(fractions) != 1 or len(rates) != 1:
        return None
    part, total = map(Decimal, fractions[0])
    stated = Decimal(rates[0])
    if total <= 0 or (part * 100 / total).quantize(Decimal(1).scaleb(stated.as_tuple().exponent),
                                                  rounding=ROUND_HALF_UP) != stated:
        return None
    for fact in facts:
        if (fact.part, fact.total) != (part, total) or not all(g in text for g in fact.subject):
            continue
        # The source data lines for every group must actually have been selected.
        # Header and uniqueness lines are attached to the verified statement on output.
        selected = [row for row in facts if len(row.subject) == 1 and row.subject[0] in fact.subject
                    and set(row.support) <= set(fact.support)]
        if len(selected) == len(fact.subject) and all(set(row.support[1:]) <= points for row in selected):
            return fact
    return None

def review_rows(sources, rows, question):
    """Keep observations and denominators attached to their own cited source cells."""
    approved, issues = [], []
    for row in rows:
        if row.get("raw_value") is None:
            approved.append(row)
            continue
        try:
            ref = row.get("source_ref")
            if isinstance(ref, str):
                marker = CN_LINE.search(ref)
                ref = {"locator": ref[:marker.start()].strip() if marker else ref, "title": ref}
            anchor = sources.anchor(ref)
            numbers = set(anchor["line_numbers"])
            path = anchor["locator"]
            numeric = Decimal(str(row["raw_value"]))
            name = str(row.get("object") or "")
            source_groups = sources.table(path, question)
            matches = [g for g in source_groups if g.label in name and g.part_line in numbers
                       and g.part == numeric and (not g.part_unit or row.get("unit") == g.part_unit)
                       and (clean_header(g.part_header) in name or name == g.label)]
            if matches:
                den = row.get("denominator")
                if den is not None:
                    supplied = re.findall(NUMBER, str(den))
                    if len(supplied) != 1 or not any(g.total == Decimal(supplied[0]) for g in matches):
                        raise EvidenceError("分母与所引行的原值不符。")
            else:
                # Direct prose/statistical records must locate the metric and value together.
                literal = compact(name) + r"(?:为|是|共|计|达到|达)?" + re.escape(display(numeric)) + re.escape(str(row.get("unit") or ""))
                if not name or not re.search(literal + r"(?![\d.])", compact(anchor["quote"])):
                    raise EvidenceError("原值、单位或指标与所引行不符。")
            approved.append({**row, "source_ref": anchor["title"]})
        except (EvidenceError, InvalidOperation, TypeError, ValueError) as exc:
            issues.append({"object": row.get("object"), "reason": str(exc)})
    return approved, issues

