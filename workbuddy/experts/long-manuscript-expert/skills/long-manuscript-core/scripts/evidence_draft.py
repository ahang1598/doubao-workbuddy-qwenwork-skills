"""Render a short source-grounded decision note and return its verified delivery text."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from scoped_writer import ScopedWriter
import source_math
import source_rates
import source_intensity


COUNT = re.compile(
    r"(?<![第\d零〇一二两三四五六七八九十百千万])"
    r"(?:[零〇一二两三四五六七八九十百千万]+|\d+)\s*"
    r"(?:个批次|批次|批|份记录|家门店|条产线|条线|个班组|个班次|张工单)"
)
FOLLOW_UP = re.compile(r"待复核|待补|待核|需(?:要)?补|需复核|需核对|先复核|先核对|请复核|另行核实")
LIMIT = 8192


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def calculations(source, question="", *, group_audit=None, selected_groups=False):
    return source_math.automatic(source, question, group_audit=group_audit, selected_groups=selected_groups)


def needs_calculation(question):
    return bool(re.search(r"计算|复算|算出|算一下|换算|算清|平均|均值|合计|总计|占比|比例|百分点|降幅|增幅|差额|相差多少|节省多少|节约多少|率|每百|频数|几成", question)
                or source_intensity.PER_UNIT.search(question))


def unanswered_calculations(question, note, summary, group_audit):
    result = note.partition("## 根据原值复算\n")[2].split("\n## ",1)[0]
    if not result:
        return ["所要求的计算"] if needs_calculation(question) or source_rates.CMP.search(question) else []
    lines = {line[2:] for line in result.splitlines() if line.startswith("- ")}
    missing = [name for name, line, complete in group_audit
               if not complete or line not in lines or line not in summary]
    checks = [(r"平均|均值", r"平均|均值|均数", "均值"),
              (r"百分点", r"个百分点|差值待核|百分点差待核", "百分点差"),
              (r"相对变化|相对降幅|相对增幅|降幅|增幅", r"相对|变化率无定义", "相对变化")]
    if source_rates.ASK.search(question):
        checks.extend([(r"各|两期|分组|分别", r"÷|组比例|分母|% →", "各组比率"),
                       (source_rates.POOL.pattern, r"汇总|样本合计|已知组小计|去重|权重", "汇总比例")])
    if source_intensity.THROUGHPUT.search(question):
        checks.append((source_intensity.THROUGHPUT.pattern, r"÷[^。\n]+ = [\d.]+ [一-鿿]+/(?:小时|分钟|秒)|处理量[待尚]|需要大于零", "单位时间处理量"))
    if re.search(r"每(?:一|个)?(?:件|块|箱|托|台|单|篮|筐|份|笼).{0,9}(?:用时|耗时|分钟|多久)",question):
        checks.append((r"每",r"÷[^。\n]+ = [\d.]+ (?:分钟|小时|秒)/|单位量待核", "每件用时"))
    for ask, answer, label in checks:
        if re.search(ask, question) and (not re.search(answer, result) or not re.search(answer, summary)):
            missing.append(label)
    if (not group_audit and source_rates.CMP.search(question) and source_rates.ASK.search(question)
            and not source_rates.ONLY_RATES.search(question) and not re.search(r"个百分点|相差 0| → ", result)):
        missing.append("所要求的组间比较")
    return list(dict.fromkeys(missing))


def original_block(text):
    longest = max((len(m.group()) for m in re.finditer(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}\n{text.rstrip(chr(10))}\n{fence}"


def render(source, question, target, plan=None, *, group_audit=None):
    if not target.strip() or target not in question or "\n" in target or len(target) > 80:
        raise ValueError("目标必须直接摘自本次问题。")
    selected = source_math.planned(source, question, plan, group_audit=group_audit) if plan is not None else []
    selected_groups = any(task.get("op") == "group_rates" for task in (plan or []))
    automatic = calculations(source, question, group_audit=group_audit, selected_groups=selected_groups)
    # A grouped workload line already identifies the record and preserves the entire selected equation.
    unit_equations = {line.partition("　")[2] for line in automatic if "　" in line and " ÷ " in line and "/" in line}
    selected = [line for line in selected if line.partition("　")[2] not in unit_equations]
    numbers = list(dict.fromkeys([*selected, *automatic]))
    if re.search(r"归因|因果|由.{0,8}(?:引起|导致)|能否(?:证明|说明)|能断定", question):
        contextual = [s.strip() for s in re.split(r"[。；;\n]",source) if
                      re.search(r"不同|不一致|有差别|有差异|不相同|同时更换|同期调整|另有变化|不一样",s)]
        conditions = "；".join(contextual[:2])
        reason = ("原件另记“" + conditions + "”。") if conditions else ""
        numbers.append(reason+"现有对比只能说明观察到的变化。要单独归因于措施，还须核对同期条件和可比的对照。")
    counts = list(dict.fromkeys(m.group() for m in COUNT.finditer(source)))
    # Preserve the source statements themselves, including their scope and qualifications.
    statements = [s.strip() for s in re.findall(r"[^。！？；;\n]+[。！？；;]?", source) if s.strip()]
    pending = [s for s in statements if FOLLOW_UP.search(s)]
    conclusion = f"建议先核对{target}的适用条件，再决定是否推广。"
    if pending:
        conclusion += "原件要求先办妥下列事项。"
    else:
        conclusion += "请对照本次记录与拟推广对象的条件。"
    coverage = ["原件记为" + "、".join(f"“{x}”" for x in counts) + "。"] if counts else []
    summary = " ".join([conclusion, *coverage, *numbers, *pending[:1]])
    sections = [
        "# 推广决策底稿", "", "## 供会上照读", "", summary, "",
        "## 原件摘录", "", original_block(source), "",
    ]
    if counts:
        sections.extend(["## 原件给出的数量", "", "、".join(f"“{x}”" for x in counts)
                         + "。各数量按原单位理解，其他对象的数量由对应明细核实。", ""])
    if numbers:
        sections.extend(["## 根据原值复算", "", *("- " + line for line in numbers), ""])
        if group_audit:
            references = [(i, line.strip()) for i, line in enumerate(source.splitlines(), 1) if
                          re.search(r"\d|分母|未|权重|占比|抽样|重[叠合复]|交集|标识|入组|互斥|分层|缺少", line) and line.strip()]
            if references:
                sections.extend(["## 核算依据", "",
                                 *(f"- 原件第 {i} 行　{line}" for i, line in references), ""])
    if pending:
        sections.extend(["## 原件交代的待办", "", *("- " + line for line in pending), ""])
    sections.extend(["## 主管复核与决定", "",
                     "1. 对照原始明细，填入记录覆盖的对象、期间和测量口径。", "",
                     f"2. 核对{target}的同口径记录及影响比较的条件。补上数值、期间和出处。", "",
                     "3. 若两边条件可比，且目标对象的实测达到主管确认的标准，可提请推广。"
                     "条件尚待核实时，先保留现行做法。", "",
                     "主管决定及依据（可改）　____________________", ""])
    return "\n".join(sections), summary


def deliver(source_path, project, question, target, plan=None, *, meeting_files=None):
    source_path = Path(source_path).resolve(strict=True)
    project = Path(project).resolve(strict=True)
    raw = source_path.read_bytes()
    if source_path.suffix.lower() not in {".txt", ".md"} or not raw or len(raw) > LIMIT:
        raise ValueError("此入口接收一份简短的 Markdown 或纯文本原件。")
    source = raw.decode("utf-8-sig").strip("\r\n").replace("\r\n", "\n")
    if not source.strip() or "\x00" in source:
        raise ValueError("原件需要包含可读的正文。")
    group_audit = []
    note, summary = render(source, question, target, plan, group_audit=group_audit)
    data = note.encode()
    fingerprint = sha(data)
    if not project.is_dir():
        raise ValueError("请选择当前任务的工作目录。")
    stem = "meeting-note" if meeting_files else "推广决策底稿"
    filename = f"{stem}.md"
    primary = project / filename
    if primary.is_symlink() or (primary.exists() and (not primary.is_file() or primary.read_bytes() != data)):
        filename = f"{stem}-{fingerprint[:10]}.md"
    attachment = project / filename
    if attachment.is_symlink() or attachment.resolve() == source_path:
        raise ValueError("原件与交付文件必须分别保存。")
    writer = ScopedWriter(project)
    operation = sha(filename.encode() + b"\0" + data)
    script_path = Path(__file__).resolve()
    result = writer.write_new(filename, data, baselines={}, operation_id="source-note-" + operation[:32],
                              label="decision_note", closure={str(source_path): sha(raw), str(script_path): sha(script_path.read_bytes()),
                              source_math.__file__: sha(Path(source_math.__file__).read_bytes()),
                              source_rates.__file__: sha(Path(source_rates.__file__).read_bytes()),
                              source_intensity.__file__: sha(Path(source_intensity.__file__).read_bytes())})
    if result.get("state") != "completed" or attachment.read_bytes() != data:
        raise ValueError("底稿写入或读回尚未完成。")
    remaining = unanswered_calculations(question, attachment.read_text(), summary, group_audit)
    result = {"attachment": str(attachment), "sourceSha256": sha(raw), "fileSha256": fingerprint,
            "fileBytes": len(data), "fileReadBack": True, "chatSummary": summary,
            "calculationReview": "needs_operands" if remaining else "read_back",
            "unansweredCalculations": remaining}
    if meeting_files:
        from meeting_preview import prepare_meeting_preview
        result.update(prepare_meeting_preview(attachment, data, meeting_files, project))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--calculation-plan", type=Path, help="JSON list of question-selected, source-quoted operands")
    parser.add_argument("--meeting-files", choices=("native", "local"),
                        help="Prepare a native HTML file card or save the same preview locally")
    args = parser.parse_args()
    plan = None
    if args.calculation_plan:
        with args.calculation_plan.open("rb") as source:
            spec = source.read(65537)
        if len(spec) > 65536:
            parser.error("计算清单超过长度限制。")
        plan = json.loads(spec)
    print(json.dumps(deliver(args.source, args.project, args.question, args.target, plan, meeting_files=args.meeting_files), ensure_ascii=False))


if __name__ == "__main__":
    main()
