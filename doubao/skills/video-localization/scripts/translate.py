#!/usr/bin/env python3
"""翻译内容控制与状态机脚本（零 Proxy 依赖）。"""
import argparse
import fcntl
from fractions import Fraction
import json
from pathlib import Path
import sys

from build_translation_request import (
    build_review_pack,
    build_translation_pack,
    validate_source,
)
from prepare_media import save_json
from resolve_translation import resolve_translation, term_index
from state_io import StateError, read_json

"""
视频译制翻译控制模块

负责在完全不调用外部模型 Proxy 的前提下，通过三段式确定性契约管理翻译流程：
1. prepare：校验 translation-input.json 并合入已通过校验的擦除 screen_texts，生成审读任务包。
2. commit-review：校验预检结果与原文/术语复核回执，拦截越权篡改，执行语义合句并生成带口播预算的翻译任务包。
3. commit：校验全部译文条目、顺序、术语展开与不可变源字段，原子落盘正式 translation-record.json。
关键状态与异常日志统一写入 stderr，stdout 仅输出机器可解析的 JSON 回执。
"""

# 单批最大原始条目数，与原分批控制保持一致
MAX_BATCH_ITEMS = 40


def _log(icon, stage, message, **fields):
    # 输出结构化排障日志到 stderr，避免污染 stdout JSON 回执
    suffix = " ".join(f"{k}={v}" for k, v in fields.items() if v is not None)
    line = f"{icon} [TranslationControl-{stage}] {message}"
    if suffix:
        line = f"{line} {suffix}"
    print(line, file=sys.stderr, flush=True)


def missing_terms(result, source):
    """校验待查证专名数组格式与条目 ID 归属。"""
    rows = result["missing_terms"]
    if not isinstance(rows, list):
        raise ValueError("待查证专名清单须为数组")
    identities = {row["id"] for section in ("segments", "screen_texts")
                  for row in source.get(section, [])}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"term", "ids", "reason"}:
            raise ValueError("待查证条目须包含原名、位置和原因")
        term, ids, reason = row["term"], row["ids"], row["reason"]
        if (not isinstance(term, str) or not term.strip() or term in seen
                or not isinstance(reason, str) or not reason.strip()):
            raise ValueError("待查证专名无效或重复")
        if (not isinstance(ids, list) or not ids
                or any(not isinstance(identity, str) for identity in ids)
                or len(ids) != len(set(ids))
                or any(identity not in identities for identity in ids)):
            raise ValueError("待查证专名须引用本批有效条目 ID")
        seen.add(term)
    return rows


def checked_review(payload, source):
    """
    校验前置审读结果 JSON 契约
    :param payload: 预检输出对象
    :param source: 当前翻译输入源对象
    :returns: 校验通过的预检对象
    """
    fields = {"status", "missing_terms", "source_issues", "sentence_end_ids"}
    if source.get("mode") == "dubbing":
        fields.add("dubbing_join_after_ids")
    if not isinstance(payload, dict) or set(payload) != fields:
        raise ValueError("预检须返回状态、待查专名、原文疑点和对白句末 ID")
    missing_terms(payload, source)
    issues = payload["source_issues"]
    identities = {row["id"] for section in ("segments", "screen_texts")
                  for row in source.get(section, [])}
    if not isinstance(issues, list):
        raise ValueError("原文疑点须为数组")
    seen = set()
    for issue in issues:
        if (not isinstance(issue, dict) or set(issue) != {"id", "text", "reason"}
                or not all(isinstance(issue[key], str) and issue[key].strip()
                           for key in ("id", "text", "reason"))
                or issue["id"] not in identities
                or (issue["id"], issue["text"]) in seen):
            raise ValueError("原文疑点格式无效、ID 不存在或条目重复")
        seen.add((issue["id"], issue["text"]))
    ends = payload["sentence_end_ids"]
    dialogue_ids = [row["id"] for row in source.get("segments", [])]
    if (not isinstance(ends, list) or any(not isinstance(identity, str) for identity in ends)
            or len(ends) != len(set(ends))
            or ends != [identity for identity in dialogue_ids if identity in ends]):
        raise ValueError("对白句末须按顺序引用本批 segments ID，不能重复")
    joins = payload.get("dubbing_join_after_ids", [])
    if (not isinstance(joins, list) or any(not isinstance(identity, str) for identity in joins)
            or joins != [identity for identity in dialogue_ids if identity in joins and identity not in ends]):
        raise ValueError("配音合并点须按顺序引用本批非句末的对白 ID，不能重复")
    expected = "needs_review" if issues or payload["missing_terms"] else "ready"
    if payload["status"] != expected:
        raise ValueError("预检状态与待查项不一致")
    return payload


def source_changes_allowed(previous, source, issues):
    """核对原文修订仅发生在预检指出的疑点条目内，防止越权篡改。"""
    editable = {issue["id"] for issue in issues}
    excluded = {"terms", "segments", "screen_texts"}
    if ({key: value for key, value in previous.items() if key not in excluded}
            != {key: value for key, value in source.items() if key not in excluded}):
        return False
    old_terms = previous.get("terms", [])
    if source.get("terms", [])[:len(old_terms)] != old_terms:
        return False
    for section in ("segments", "screen_texts"):
        old, new = previous.get(section, []), source.get(section, [])
        if len(old) != len(new):
            return False
        for before, after in zip(old, new):
            allowed = {"source_corrected", "corrections"} if before["id"] in editable else set()
            if ({key: value for key, value in before.items() if key not in allowed}
                    != {key: value for key, value in after.items() if key not in allowed}):
                return False
            if (before["source_corrected"] != after["source_corrected"]
                    and (not isinstance(after.get("corrections"), list) or not after["corrections"]
                         or before.get("corrections") == after.get("corrections"))):
                return False
    return True


def reviewed_terms(work, state, source):
    """核对原文疑点复核回执并汇总仍待处理的专名列表。"""
    issue_ids = {issue["id"] for issue in state.get("source_issues", [])}
    reviewed_missing = []
    if issue_ids:
        path = work / "translation-source-review.json"
        if not path.exists():
            return None
        review = read_json(path, object_only=True)
        if set(review) != {"reviews", "missing_terms"} or not isinstance(review["reviews"], list):
            raise ValueError("原文核对须包含 reviews 和 missing_terms 数组")
        reviewed = set()
        for row in review["reviews"]:
            if (not isinstance(row, dict) or set(row) != {"id", "reason"}
                    or not all(isinstance(row[key], str) and row[key].strip() for key in row)
                    or row["id"] not in issue_ids or row["id"] in reviewed):
                raise ValueError("核对记录须引用待核对条目并说明证据结论")
            reviewed.add(row["id"])
        reviewed_missing = missing_terms(review, source)
        if any(identity not in issue_ids for row in reviewed_missing for identity in row["ids"]):
            raise ValueError("核定后的待查专名须引用核对过的原文条目")
        if reviewed != issue_ids:
            return None
    supplied = {row["term"] for row in source.get("terms", [])}
    retained = [{**row, "ids": [identity for identity in row["ids"] if identity not in issue_ids]}
                for row in state.get("missing_terms", [])]
    merged = {}
    for row in retained + reviewed_missing:
        ids = row["ids"]
        if not ids or row["term"] in supplied:
            continue
        if row["term"] not in merged:
            merged[row["term"]] = {**row, "ids": []}
        merged[row["term"]]["ids"].extend(identity for identity in ids
                                          if identity not in merged[row["term"]]["ids"])
    return list(merged.values())


def pending_term_reviews(path, missing, supplied):
    """核对未命中官方译名的术语查证回执，返回尚未处理的专名。"""
    if not path.exists():
        return missing
    review = read_json(path, object_only=True)
    if set(review) != {"reviews"} or not isinstance(review["reviews"], list):
        raise ValueError("术语查证须包含 reviews 数组")
    expected = {row["term"] for row in missing} | supplied
    reviewed = set()
    for row in review["reviews"]:
        if (not isinstance(row, dict) or set(row) != {"term", "query", "outcome", "reason"}
                or not all(isinstance(value, str) and value.strip() for value in row.values())
                or row["term"] not in expected or row["term"] in reviewed
                or row["outcome"] not in {"not_found", "timeout"}):
            raise ValueError("术语查证条目无效、重复或不属于本次清单")
        reviewed.add(row["term"])
    return [row for row in missing if row["term"] not in reviewed]


def plan_batches(source, *, item_weights=None):
    """按 40 条原始容量在句末或停顿边界切分批次。"""
    rows = [(section, row) for section in ("segments", "screen_texts")
            for row in source.get(section, [])]
    batches = []
    while rows:
        end, used = 0, 0
        for _, row in rows:
            weight = item_weights.get(row["id"], 1) if item_weights is not None else 1
            if end and used + weight > MAX_BATCH_ITEMS:
                break
            used += weight
            end += 1
        if end < len(rows) and item_weights is None:
            for index in range(end, max(0, end - 8), -1):
                row = rows[index - 1][1]
                next_row = rows[index][1]
                if (str(row["source_corrected"]).rstrip().endswith(tuple("。！？.!?"))
                        or next_row["start"] - row["end"] >= 0.6):
                    end = index
                    break
        batch = {**source, "segments": [], "screen_texts": []}
        for section, row in rows[:end]:
            batch[section].append(row)
        batches.append(batch)
        rows = rows[end:]
    return batches


def group_segments(source, sentence_end_ids, *, join_after_ids=None):
    """按语义句末或配音合段点合并原始片段，同时保存原始 ID 映射供字幕排版使用。"""
    ends, groups, current = set(sentence_end_ids), [], []
    if join_after_ids is not None:
        joins = set(join_after_ids)
        ends.update(row["id"] for row in source.get("segments", []) if row["id"] not in joins)
    for row in source.get("segments", []):
        if current and (any(row.get(key) != current[-1].get(key)
                            for key in ("speaker", "style", "delivery", "speech_rate_hint"))
                        or row["start"] < current[-1]["end"]
                        or (join_after_ids is not None
                            and Fraction(str(row["start"])) - Fraction(str(current[-1]["end"])) >= Fraction(3, 10))
                        or Fraction(str(row["end"])) - Fraction(str(current[0]["start"])) > 25):
            groups.append(current)
            current = []
        current.append(row)
        if row["id"] in ends:
            groups.append(current)
            current = []
    if current:
        groups.append(current)

    rows, mapping = [], []
    for group in groups:
        row = dict(group[0])
        if len(group) > 1:
            row["end"] = group[-1]["end"]
            for field in ("source_raw", "source_corrected"):
                row[field] = "\n".join(part[field] for part in group)
            for field in ("corrections", "ocr", "router_observations"):
                if any(field in part for part in group):
                    row[field] = [item for part in group for item in part.get(field, [])]
        rows.append(row)
        mapping.append({"id": row["id"], "source_ids": [part["id"] for part in group],
                        "start": row["start"], "end": row["end"]})
    return {**source, "segments": rows}, mapping


def checked_records(records, source):
    """
    校验正式翻译结果的协议完整性和不可变源字段
    :param records: 待提交的翻译结果对象
    :param source: 分组后的基准源对象
    :returns: 经 resolve_translation 展开校验后的标准记录
    """
    if not isinstance(records, dict) or records.get("status", "completed") != "completed":
        raise ValueError("翻译结果须为 status=completed 的 JSON 对象")
    supplied = source.get("terms", [])
    term_index(supplied)
    normalized_records = {
        "status": "completed",
        "target_language": source["target_language"],
        "context": source.get("context", []),
        "terms": supplied,
    }
    immutable_keys = ("id", "start", "end", "speaker", "source_raw", "source_corrected", "corrections")
    for section in ("segments", "screen_texts"):
        expected_rows = source.get(section, [])
        actual_rows = records.get(section, [])
        if not isinstance(actual_rows, list) or any(not isinstance(row, dict) for row in actual_rows):
            raise ValueError(f"{section} 翻译结果格式错误")
        if [row.get("id") for row in actual_rows] != [row["id"] for row in expected_rows]:
            raise ValueError(f"{section} 翻译结果条目不完整或顺序发生变化")
        required_field = "spoken_text" if section == "segments" else "subtitle_text"
        merged_rows = []
        for original, candidate in zip(expected_rows, actual_rows):
            text_value = candidate.get(required_field)
            if not isinstance(text_value, str) or not text_value.strip():
                raise ValueError(f"{section} 条目 {original['id']} 缺少有效 {required_field}")
            # 防止译文阶段篡改源文本、时间戳、说话人或样式
            for key in immutable_keys:
                if key in original and key in candidate and candidate[key] != original[key]:
                    raise ValueError(f"{section} 条目 {original['id']} 的只读字段 {key} 被篡改")
            row = {k: v for k, v in original.items() if k not in {"ocr", "router_observations"}}
            if section == "segments":
                for field in ("key_facts", "meaning_text", "spoken_text", "delivery", "open_questions"):
                    if field in candidate:
                        row[field] = candidate[field]
            else:
                row["subtitle_text"] = candidate["subtitle_text"]
                if "open_questions" in candidate:
                    row["open_questions"] = candidate["open_questions"]
            merged_rows.append(row)
        normalized_records[section] = merged_rows
    return resolve_translation(normalized_records)


def load_translation_input(work):
    """读取 translation-input.json 并强制合入已校验擦除决策中的 screen_texts。"""
    source = read_json(work / "translation-input.json", object_only=True)
    saved = read_json(work / "translation-source.json", missing_ok=True, object_only=True)
    erasure = read_json(work / "erasure-router.json", missing_ok=True, object_only=True)
    if not erasure and (work / "erasure-agent-decisions.json").exists():
        raise ValueError("请先运行 prepare_erasure.py validate 校验擦除决策")
    if "screen_texts" in erasure:
        planned = erasure["screen_texts"]
        if "screen_texts" not in source:
            source["screen_texts"] = saved.get("screen_texts", planned)
        elif source["screen_texts"] != planned and not (work / "translation-state.json").is_file():
            raise ValueError("screen_texts 由已校验的擦除决策提供，请从翻译输入删除手填条目")
    validate_source(source)
    return source


def prepare_command(work):
    """阶段 1：校验输入并生成前置审读任务包。"""
    _log("🚧", "prepare", "开始校验翻译输入并生成审读任务包", work_dir=work.name)
    # 1. 校验原始输入并合并擦除阶段产出的 screen_texts
    source = load_translation_input(work)
    save_json(work / "translation-source.json", source)
    # 2. 按 40 条容量切分批次并写入本地审读任务包
    batches = plan_batches(source)
    pack_dir = work / "translation"
    pack_dir.mkdir(parents=True, exist_ok=True)
    review_pack = {
        "version": 3,
        "target_language": source["target_language"],
        "mode": source.get("mode", "default"),
        "batches": [
            {
                "batch_index": index + 1,
                "pack": build_review_pack(batch, full_source=source if len(batches) > 1 else None),
            }
            for index, batch in enumerate(batches)
        ],
    }
    pack_path = pack_dir / "review-pack.json"
    save_json(pack_path, review_pack)
    state = {
        "version": 3,
        "status": "needs_review_execution",
        "phase": "precheck_review",
        "review_pack": str(pack_path),
        "batches": len(batches),
    }
    save_json(work / "translation-state.json", state)
    _log("✅", "prepare", "审读任务包已生成", batches=len(batches), segments=len(source.get("segments", [])))
    return {
        "status": "needs_review_execution",
        "review_pack": str(pack_path),
        "batches": len(batches),
        "segments": len(source.get("segments", [])),
        "screen_texts": len(source.get("screen_texts", [])),
        "next_action": "依据 review-pack.json 完成预检并写入预检结果 JSON，随后执行 translate.py commit-review。",
    }


def commit_review_command(work, review_path):
    """阶段 2：校验预检与复核回执，执行语义合句并生成带口播预算的翻译任务包。"""
    _log("🚧", "commit-review", "开始校验预检结果与复核状态", work_dir=work.name)
    previous = read_json(work / "translation-source.json", object_only=True)
    source = load_translation_input(work)
    state = read_json(work / "translation-state.json", missing_ok=True, object_only=True)

    # 1. 加载或复用已通过校验的预检载荷
    if review_path is not None:
        raw_review = read_json(review_path, object_only=True)
        review_payload = checked_review(raw_review, previous)
    elif state.get("review_payload"):
        review_payload = checked_review(state["review_payload"], previous)
    else:
        raise ValueError("首次提交预检必须提供 --input 指向预检结果 JSON")

    # 2. 若预检发现原文疑点或待查术语，校验复核回执且拦截越权修改原文
    if source != previous and not source_changes_allowed(previous, source, review_payload["source_issues"]):
        _log("❌", "commit-review", "检测到越权修改非疑点原文或字段")
        raise ValueError("仅允许修改预检 source_issues 指定的原文并补充 corrections，禁止改动其他条目")

    unresolved_terms = reviewed_terms(work, review_payload, source)
    if unresolved_terms is None:
        save_json(work / "translation-state.json", {
            "version": 3,
            "status": "needs_review",
            "phase": "source_review",
            "review_payload": review_payload,
            "source_issues": review_payload["source_issues"],
            "missing_terms": review_payload["missing_terms"],
        })
        _log("⚠️", "commit-review", "等待原文疑点核对完成", issues=len(review_payload["source_issues"]))
        return {
            "status": "needs_review",
            "phase": "source_review",
            "source_issues": review_payload["source_issues"],
            "missing_terms": review_payload["missing_terms"],
            "next_action": "完成原文核对并写入 translation-source-review.json 后，再次执行 translate.py commit-review。",
        }

    supplied_terms = {row["term"] for row in source.get("terms", [])}
    remaining_terms = pending_term_reviews(work / "translation-term-review.json", unresolved_terms, supplied_terms)
    if remaining_terms:
        save_json(work / "translation-state.json", {
            "version": 3,
            "status": "needs_review",
            "phase": "term_review",
            "review_payload": review_payload,
            "source_issues": review_payload["source_issues"],
            "missing_terms": remaining_terms,
        })
        _log("⚠️", "commit-review", "等待缺失专名查证或补全术语表", pending_terms=len(remaining_terms))
        return {
            "status": "needs_review",
            "phase": "term_review",
            "missing_terms": remaining_terms,
            "next_action": "将查证译名补入 translation-input.json 的 terms（或写入 translation-term-review.json）后，再次执行 translate.py commit-review。",
        }

    # 3. 核对全部通过，冻结术语表并按语义边界/配音合段点分组
    save_json(work / "translation-source.json", source)
    save_json(work / "translation-glossary.json", {"terms": source.get("terms", [])})
    sentence_ends = review_payload["sentence_end_ids"]
    if source.get("mode") == "dubbing":
        grouped_context, _ = group_segments(source, sentence_ends)
        grouped_source, groups = group_segments(
            source, [], join_after_ids=review_payload.get("dubbing_join_after_ids", [])
        )
    else:
        grouped_source, groups = group_segments(source, sentence_ends)
        grouped_context = grouped_source

    save_json(work / "translation-groups.json", {"segments": groups})
    save_json(work / "translation-source-grouped.json", grouped_source)

    # 4. 生成带逐段口播长度预算的正文翻译任务包
    batches = plan_batches(
        grouped_source,
        item_weights={row["id"]: len(row["source_ids"]) for row in groups},
    )
    pack_dir = work / "translation"
    pack_dir.mkdir(parents=True, exist_ok=True)
    translate_pack = {
        "version": 3,
        "target_language": grouped_source["target_language"],
        "mode": grouped_source.get("mode", "default"),
        "batches": [
            {
                "batch_index": index + 1,
                "pack": build_translation_pack(
                    batch,
                    full_source=grouped_context if (len(batches) > 1 or grouped_context != grouped_source) else None,
                ),
            }
            for index, batch in enumerate(batches)
        ],
    }
    pack_path = pack_dir / "translate-pack.json"
    save_json(pack_path, translate_pack)
    save_json(work / "translation-plan.json", {
        "max_items": MAX_BATCH_ITEMS,
        "batches": [
            {section: [row["id"] for row in batch.get(section, [])] for section in ("segments", "screen_texts")}
            for batch in batches
        ],
    })
    save_json(work / "translation-state.json", {
        "version": 3,
        "status": "ready_for_translation",
        "phase": "translation",
        "translate_pack": str(pack_path),
        "batches": len(batches),
        "groups": len(groups),
    })
    _log("✅", "commit-review", "预检通过并已生成翻译任务包", groups=len(groups), batches=len(batches))
    return {
        "status": "ready_for_translation",
        "translate_pack": str(pack_path),
        "groups": len(groups),
        "batches": len(batches),
        "next_action": "依据 translate-pack.json（含口播预算与术语表）完成翻译，随后执行 translate.py commit。",
    }


def commit_command(work, translated_path):
    """阶段 3：刚性校验全部译文并原子落盘正式 translation-record.json。"""
    _log("🚧", "commit", "开始校验并提交正式译稿", work_dir=work.name)
    grouped_source = read_json(work / "translation-source-grouped.json", object_only=True)
    raw_translated = read_json(translated_path, object_only=True)

    # 兼容传入单对象或按批次合并的对象列表
    if isinstance(raw_translated, dict) and "batches" in raw_translated and isinstance(raw_translated["batches"], list):
        merged = {
            "status": "completed",
            "segments": [],
            "screen_texts": [],
        }
        for batch in raw_translated["batches"]:
            if not isinstance(batch, dict):
                raise ValueError("批次翻译结果须为对象")
            merged["segments"].extend(batch.get("segments", []))
            merged["screen_texts"].extend(batch.get("screen_texts", []))
        raw_translated = merged

    record = checked_records(raw_translated, grouped_source)
    output_path = work / "translation-record.json"
    save_json(output_path, record)
    question_ids = [
        row["id"]
        for section in ("segments", "screen_texts")
        for row in record.get(section, [])
        if row.get("open_questions")
    ]
    save_json(work / "translation-state.json", {
        "version": 3,
        "status": "completed",
        "phase": "completed",
        "translation": str(output_path),
        "segments": len(record.get("segments", [])),
        "screen_texts": len(record.get("screen_texts", [])),
        "question_ids": question_ids,
    })
    _log("✅", "commit", "正式译稿校验通过并落盘",
         segments=len(record.get("segments", [])),
         screen_texts=len(record.get("screen_texts", [])),
         questions=len(question_ids))
    return {
        "status": "completed",
        "translation": str(output_path),
        "segments": len(record.get("segments", [])),
        "screen_texts": len(record.get("screen_texts", [])),
        "question_ids": question_ids,
    }


def status_command(work):
    """只读返回当前翻译状态回执。"""
    state = read_json(work / "translation-state.json", missing_ok=True, object_only=True)
    if not state:
        return {"status": "not_started", "next_action": "请先执行 translate.py prepare 生成审读任务包。"}
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_prepare = subparsers.add_parser("prepare", help="校验输入并生成审读任务包")
    p_prepare.add_argument("--work-dir", type=Path, required=True)

    p_review = subparsers.add_parser("commit-review", help="校验预检与复核回执并生成翻译任务包")
    p_review.add_argument("--work-dir", type=Path, required=True)
    p_review.add_argument("--input", type=Path, help="预检结果 JSON 路径（复核续跑时可省略）")

    p_commit = subparsers.add_parser("commit", help="校验翻译结果并落盘正式 translation-record.json")
    p_commit.add_argument("--work-dir", type=Path, required=True)
    p_commit.add_argument("--input", type=Path, required=True, help="翻译结果 JSON 路径")

    p_status = subparsers.add_parser("status", help="查看当前翻译状态")
    p_status.add_argument("--work-dir", type=Path, required=True)

    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.command)
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    try:
        with (work / ".translation.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.command == "prepare":
                receipt = prepare_command(work)
            elif args.command == "commit-review":
                receipt = commit_review_command(work, args.input)
            elif args.command == "commit":
                receipt = commit_command(work, args.input)
            else:
                receipt = status_command(work)
    except BlockingIOError:
        receipt = {"status": "waiting", "code": "in_progress", "message": "已有翻译控制进程正在运行"}
    except (OSError, ValueError, KeyError, TypeError, StateError) as error:
        _log("❌", args.command, "翻译控制步骤失败", error=str(error))
        receipt = {"status": "error", "code": "translation_control_failed", "message": str(error)}
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if receipt.get("status") != "error" else 2


if __name__ == "__main__":
    raise SystemExit(main())
