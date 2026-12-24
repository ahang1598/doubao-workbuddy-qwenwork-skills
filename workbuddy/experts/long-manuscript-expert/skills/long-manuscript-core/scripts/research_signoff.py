"""Keep the disposition of an identified work item tied to an explicit receipt line."""
from collections import defaultdict
import csv
from io import StringIO
from pathlib import Path
import re


RECEIPT = re.compile(r"签收|验收|sign[-_ ]?off|acceptance", re.I)
ITEM = re.compile(r"^\s*(?:[-*•]\s+|\d+[.)、]\s*)?([A-Za-z][A-Za-z0-9_]{0,14}-\d{1,9})\b[\s:：|]+(.+)$")
CONDITIONAL = re.compile(r"^(?:如果|假如|假设|若|待.+后|预计)|(?:若|如果|拟于|计划|未|没|不能|不予|不会|尚待).{0,8}(?:收下|接受|撤回|签收)")
ACCEPTED = re.compile(r"直接接受|(?:已经|已)(?:签收|验收通过|接受)|收下了|才收下|确认收下|已经收下")
REVISED = re.compile(r"(?:手工|人工|手动).{0,36}(?:改|修|订|调).{0,36}(?:才收下|收下了|确认收下|已经收下|已签收|直接接受)")
PENDING = re.compile(r"还没空核对|(?:未|没有|尚无|暂无).{0,5}(?:回复|答复)|(?:仍|尚|暂|还)未签收|待(?:回[复音]?|签收)")
WITHDRAWN = re.compile(r"(?:已|予以|正式|决定)撤回|撤回(?:了|该项|此项|本项)")
LIMITED = re.compile(r"仅验|只验|仅用|只用|尚未验证|不能回答|未覆盖|长标题.{0,6}(?:待验|尚未签收|未验)")
LIMIT = 65536


def classify(body):
    pending = bool(PENDING.search(body))
    withdrawn = bool(WITHDRAWN.search(body))
    accepted = bool(ACCEPTED.search(body))
    # A receipt can approve a short-title case and explicitly defer a long one.
    # Keep the whole quoted line, including its limit, with that approval.
    if accepted and not withdrawn:
        clauses = [c.strip() for c in re.split(r"[，,；;。]", body) if c.strip()]
        short_accepted = any("短标题" in c and "长标题" not in c and ACCEPTED.search(c)
                             and not CONDITIONAL.search(c) for c in clauses)
        long_pending = any(re.search(r"长标题.{0,6}(?:待验|尚未签收|未验)", c) for c in clauses)
        if len(clauses) == 2 and short_accepted and long_pending and not re.search(r"^\s*(?:如果|假如|若|假设)", body):
            return "人工修订后签收" if REVISED.search(body) else "已签收"
    if CONDITIONAL.search(body):
        return "待回" if pending and not accepted and not withdrawn else "原文待核"
    if sum((pending, withdrawn, accepted)) != 1:
        return "原文待核"
    if accepted:
        return "人工修订后签收" if REVISED.search(body) else "已签收"
    return "已撤回" if withdrawn else "待回"


def collect(lines):
    items = defaultdict(list)
    for name, number, text in lines:
        if not RECEIPT.search(Path(name).stem):
            continue
        match = ITEM.match(text)
        if match:
            code, body = match.groups()
            row = (classify(body), body.strip(), name, number)
            if row not in items[code]:
                items[code].append(row)
    records = []
    for code, evidence in items.items():
        kinds = {e[0] for e in evidence}
        records.append({"item": code, "status": evidence[0][0] if len(kinds) == 1 else "原文待核",
                        "evidence": [{"quote": text, "file": name, "at": f"L{number}"} for _, text, name, number in evidence]})
    return records


def from_excerpts(excerpts):
    return collect((entry["file"], line["at"][1:], line["text"])
                   for entry in excerpts if not entry.get("partial") and Path(entry["file"]).suffix.lower() in {".md", ".txt"}
                   for line in entry.get("excerpts", []) if re.fullmatch(r"L\d+", line["at"]))


def run_counts(records, tables):
    codes = {row["item"] for row in records}
    runs = set()
    for name, raw in tables:
        suffix = Path(name).suffix.lower()
        if suffix not in {".csv", ".tsv"} or len(raw) > LIMIT:
            continue
        try:
            rows = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""),
                                  delimiter="\t" if suffix == ".tsv" else ",", strict=True)
            fields = rows.fieldnames or []
            items = [s for s in fields if s in ("任务号", "任务编号", "task_id")]
            ids = [s for s in fields if s in ("运行号", "运行编号", "run_id")]
            if len(items) != 1 or len(ids) != 1:
                continue
            pairs = set()
            for row in rows:
                if None in row or None in row.values():
                    break
                code, run = row[items[0]].strip(), row[ids[0]].strip()
                if code in codes and run:
                    pairs.add((code, run))
            else:
                runs.update(pairs)
        except (UnicodeDecodeError, csv.Error):
            continue
    return len(runs), len({code for code, _ in runs})


def preview_summary(workspace, excerpts):
    records = from_excerpts(excerpts)
    if not records:
        return ""
    root = Path(workspace).resolve(strict=True)

    def complete_tables():
        for entry in excerpts:
            rel = entry["file"]
            path = root / rel
            if path.suffix.lower() not in {".csv", ".tsv"} or not entry.get("excerpts"):
                continue
            try:
                if path.resolve(strict=True) != path or not path.is_relative_to(root) or not path.is_file():
                    continue
                with path.open("rb") as stream:
                    yield rel, stream.read(LIMIT + 1)
            except (OSError, RuntimeError):
                continue

    return summary(records, *run_counts(records, complete_tables()))


def from_sources(spec, binaries):
    if spec["track"] != "feasibility" or spec["audience"] != "internal":
        return {}
    lines = ((name, number, line) for name, raw in binaries.items()
             if Path(name).suffix.lower() in {".md", ".txt"} and len(raw) <= LIMIT and RECEIPT.search(Path(name).stem)
             for number, line in enumerate(raw.decode("utf-8-sig", errors="replace").splitlines(), 1))
    records = collect(lines)
    if not records:
        return {}
    runs, tasks = run_counts(records, binaries.items())
    return {"records": records, "runs": runs, "tasksWithRuns": tasks}



ITEM_ID = r"[A-Za-z][A-Za-z0-9_]*-\d+(?![A-Za-z0-9_-])"
ITEM_GROUP = re.compile(rf"(?<![A-Za-z0-9_-]){ITEM_ID}(?:\s*(?:[、/／，,]|和|与|及)\s*{ITEM_ID})*")
PENDING_VERDICT = re.compile(
    r"^\s*[:：·]?\s*(?:(?:本项|签收状态|签收结果)?\s*(?:仍为|列为|记为|归为|暂列|标为)?"
    r"(?:待回(?:复)?|待签收|尚未签收|仍未签收|未签收|不记签收)"
    r"|(?:都|均|全部|一律|(?:这|上述)?[两三四五六七八九十\d]+项)"
    r"[^；;。！？\n]{0,55}?(?:待回(?:复)?|待签收|尚未签收|仍未签收|未签收|不记签收))"
    r"(?=$|[\s、，,。；;：:（）()\]\[。！？!?\"\u2018\u2019\u201c\u201d])"
)
BLANKET_REVIEW = re.compile(
    r"^\s*(?:都|均|全部|一律|整体|统统)\s*(?:(?:得|要|需|需要|须)(?:你|我|人工|本人)?(?:再|自己|亲自)?\s*)?"
    r"(?:复看|复核|过一眼|看一遍)(?=[\s，,。；;！？!?]|$)"
)
SIGNED_VERDICT = re.compile(
    r"^\s*[:：·]?\s*(?:(?:都|均|全部|一律)\s*)?(?:已经|已)(?:直接)?(?:签收|验收通过)"
    r"(?=$|[\s，,；;。！？!?）)])"
)
GROUP_REFERENCE = re.compile(
    r"(?P<start>^|[。！？\n])(?P<space>\s*)(?:这|上述|以上|前述)"
    r"(?:些|几|两|三|四|五|六|七|八|九|十|\d+)(?:个|项|件)?"
    r"(?:都是|均为|全是|全部属于|均已)\s*[「“\"]?"
    r"(?P<status>已签收|已撤回|待回|人工修订后签收)"
    r"(?P<limited>但只覆盖部分条件|但仅限已测工况)?[」”\"]?"
)


def handoff_action(row):
    if row["status"] == "已签收":
        if any(LIMITED.search(note["quote"]) for note in row["evidence"]):
            return "仅沿用原文已验的样本范围；换样本后另做验证。"
        return "在已签收的改动和原条件内继续。"
    return {
        "人工修订后签收": "保留本次人工修订和复核步骤。",
        "已撤回": "维持撤回，先用原故障样本复跑，等接收方重新确认。",
        "待回": "等接收方实际回复，再更新这一项。",
        "原文待核": "对照原件补核后，再决定这项能否交接。",
    }[row["status"]]


def handoff_lines(records):
    return [f'{row["item"]}（{row["status"]}）{handoff_action(row)}' for row in records]


def receipt_checked_judgment(text, records):
    """Reconcile present-tense blanket verdicts with the selected receipts."""
    status = {row["item"]: row["status"] for row in records}
    limited = {row["item"] for row in records if row["status"] == "已签收"
               and any(LIMITED.search(note["quote"]) for note in row["evidence"])}
    edits = []
    for clause in re.finditer(r"[^；;。！？\n]+", text):
        groups = list(ITEM_GROUP.finditer(clause.group()))
        for index, group in enumerate(groups):
            prefix = clause.group()[:group.start()]
            if re.search(r"(?:如果|假如|假设|一旦|即使|直到|等到|若|此前|当时|原先|曾经)[^，,]{0,26}$", prefix):
                continue
            codes = re.findall(ITEM_ID, group.group())
            if any(code not in status for code in codes):
                continue
            following = groups[index + 1].start() if index + 1 < len(groups) else len(clause.group())
            tail = clause.group()[group.end():following]
            verdict = None
            if any(status[code] in {"已签收", "人工修订后签收", "已撤回"} for code in codes):
                verdict = PENDING_VERDICT.match(tail)
            if not verdict and any(status[code] != "已签收" for code in codes):
                verdict = SIGNED_VERDICT.match(tail)
            if not verdict and len(codes) > 1 and limited.intersection(codes):
                # An explicit retest or future human review can coexist with an earlier acceptance.
                if not re.search(r"下轮|下次|明天|下周|扩测|复验|复跑|重测|若|如果|一旦|即使|遇到|针对", prefix + tail):
                    verdict = BLANKET_REVIEW.match(tail)
            if not verdict or re.search(r"下轮|下次|新条件|扩测|复验|复跑|重测", verdict.group()):
                continue
            by_status = defaultdict(list)
            for code in codes:
                by_status[status[code]].append(code)
            replacement = "，".join(f"{'、'.join(ids)} {result}" for result, ids in by_status.items())
            edits.append((clause.start() + group.start(), clause.start() + group.end() + verdict.end(), replacement))
    for start, end, replacement in reversed(edits):
        text = text[:start] + replacement + text[end:]

    def reconcile_reference(match):
        previous = text[:match.start()].rstrip()
        sentence = re.split(r"[。！？\n]", previous)[-1]
        codes = list(dict.fromkeys(re.findall(ITEM_ID, sentence)))
        if len(codes) < 2 or any(code not in status for code in codes):
            return match.group()
        if all(status[code] == match["status"] for code in codes) and (
                not match["limited"] or all(code in limited for code in codes)):
            return match.group()
        return match["start"] + match["space"] + "逐项签收结果为" + "，".join(
            f"{code} {status[code]}" for code in codes)

    return GROUP_REFERENCE.sub(reconcile_reference, text)


def summary(records, runs=0, tasks=0):
    groups = defaultdict(list)
    for row in records:
        groups[row["status"]].append(row["item"])
    phrases = [f"{status} {len(ids)} 项（{'、'.join(ids[:12])}{'等' if len(ids) > 12 else ''}）"
               for status, ids in groups.items()]
    lines = []
    evidence_lines = []
    for row in records:
        for note in row["evidence"]:
            limited = LIMITED.search(note["quote"])
            if limited or row["status"] in {"已撤回", "原文待核"}:
                line = f'{row["item"]} · {row["status"]}。{note["quote"]}（{note["file"]} {note["at"]}）'
                if not lines and limited and row["status"] == "已签收":
                    lines.append(line)
                else:
                    evidence_lines.append(line)
    lines.append("本次签收明细中，" + "，".join(phrases) + "。")
    if runs:
        lines.append(f"已读运行表中，{runs} 次运行对应上述 {tasks} 个任务。")
    lines.extend(evidence_lines[:5])
    if len(evidence_lines) > 5:
        lines.append("其余逐项原文见签收明细。")
    return "\n".join(lines)
