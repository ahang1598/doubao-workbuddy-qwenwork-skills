
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CASE_RESEARCH_FILENAME = "case-research.jsonl"
PLAN_RANGES = {
    "basic": (5, 9),
    "standard": (7, 12),
    "enhanced": (10, 15),
}
SATURATIONS = {"yes", "limited"}

def _question_intensities(working_dir: Path) -> dict[str, str]:
    data = json.loads(
        (working_dir / "question-analysis.json").read_text(encoding="utf-8")
    )
    return {
        item["question_id"]: item.get("case_research_intensity", "")
        for item in data.get("research_questions", [])
        if isinstance(item, dict) and item.get("question_id")
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--working-dir", type=Path, required=True)
    parser.add_argument("--question", required=True, help="question_id，如 Q1")
    parser.add_argument("--saturation", required=True, choices=sorted(SATURATIONS))
    parser.add_argument(
        "--limitations",
        default="",
        help="覆盖限制；正式评分低于确认强度下限时必须填写",
    )
    args = parser.parse_args()

    from case_research_contract import case_research_stats, load_case_research

    working_dir = args.working_dir
    try:
        intensities = _question_intensities(working_dir)
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"ERROR: 无法读取 question-analysis.json：{exc}", file=sys.stderr)
        return 1
    if args.question not in intensities:
        print(
            f"ERROR: 未知 question_id：{args.question}；"
            f"已定义：{', '.join(sorted(intensities))}",
            file=sys.stderr,
        )
        return 1
    intensity = intensities[args.question]
    if intensity not in PLAN_RANGES:
        print(
            f"ERROR: {args.question} 的 case_research_intensity 无效：{intensity}",
            file=sys.stderr,
        )
        return 1

    records, case_issues = load_case_research(
        working_dir / CASE_RESEARCH_FILENAME,
        target_question_id=args.question,
    )
    if case_issues:
        for issue in case_issues:
            print(
                f"ERROR: {issue.path.name}:{issue.line_number}: "
                f"{issue.code} {issue.message}",
                file=sys.stderr,
            )
        return 1
    stat = case_research_stats(records, {args.question})[args.question]
    scored = len(stat["scored"])
    lower, upper = PLAN_RANGES[intensity]
    limitations = args.limitations.strip()
    if scored < lower and not limitations:
        print(
            f"ERROR: {args.question} scored={scored} 低于 {intensity} 下限 {lower}，"
            "必须提供非空 --limitations",
            file=sys.stderr,
        )
        return 1

    log_path = working_dir / "retrieval-log.jsonl"
    if log_path.exists():
        for line_number, line in enumerate(
            log_path.read_text(encoding="utf-8").splitlines(), 1
        ):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                print(
                    f"ERROR: {log_path.name} 第 {line_number} 行不是有效 JSON：{exc}",
                    file=sys.stderr,
                )
                return 1
            if isinstance(record, dict) and record.get("question_id") == args.question:
                print(
                    f"ERROR: {log_path.name} 第 {line_number} 行已存在 {args.question} 的"
                    "覆盖记录；R010 要求每个 Q 唯一，请先删除旧行再生成",
                    file=sys.stderr,
                )
                return 1

    record = {
        "question_id": args.question,
        "saturation": args.saturation,
        "limitations": limitations,
    }
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(
        f"OK: 已追加 {args.question} 覆盖记录到 {log_path}；"
        f"intensity={intensity}；scored={scored}/{lower}-{upper}；"
        f"qualified={len(stat['qualified'])}；supporting={len(stat['supporting'])}；"
        f"adverse={len(stat['adverse'])}"
    )
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
