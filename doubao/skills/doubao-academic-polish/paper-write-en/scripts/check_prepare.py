#!/usr/bin/env python3
"""准备阶段门卫（英文侧）：校验任务元数据与候选文献验真。

本脚本不判断学术质量，只做确定性检查与文献真实性核验的编排：
1. 校验 meta.json 字段在枚举内。
2. 需要引用时，校验候选文献 JSON（references 数组）存在且每条字段完整。
3. 联网模式（默认）调用 verify_literature.py 做真实性核验，只有 A/B 级、
   通过 title/author/doi 校验的文献进 core_literature；产出 verified_refs.json。
4. 需要引用时禁止离线通过。仅复用本任务中输入和核验规则完全一致的有效结果。

exit code: 0 通过 / 1 阻断（可修复）/ 2 环境或参数错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
import uuid
import sys
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent

# meta.json 各字段合法取值。英文侧无中文学科分支，用论文类型与引用体例。
ALLOWED = {
    "mode": {"draft", "final"},
    "task_scope": {"full_paper", "section", "revise", "abstract"},
    "paper_type": {"research_article", "review_article", "term_paper", "journal_article", "conference_paper", "thesis", "proposal", "other"},
    "citation_style": {"apa7", "mla9", "chicago18_author_date"},
    "needs_citation": {"yes", "no"},
    "output_target": {"lark", "markdown_only"},
}

REQUIRED_META = (
    "mode",
    "task_scope",
    "paper_type",
    "citation_style",
    "needs_citation",
    "output_target",
)

# 候选文献每条必备字段（进验真前的最低结构要求）。
CANDIDATE_REQUIRED = ("title", "first_author", "url")

DEFAULT_MIN_CORE = 1


def emit(payload: dict[str, Any], exit_code: int = 0) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(exit_code)


def norm(value: Any) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).strip().lower()


def text_sha256(path: Path) -> str:
    text = path.read_text(encoding="utf-8-sig")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        emit(
            {
                "status": "fail",
                "stage": "prepare",
                "failures": [f"缺少 {label}：{path.name}"],
                "fix": f"创建 {path}。",
            },
            1,
        )
    except json.JSONDecodeError as exc:
        emit({"status": "error", "stage": "prepare", "failures": [f"{path.name} 不是合法 JSON：{exc}"]}, 2)


def check_meta(meta: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    if not isinstance(meta, dict):
        return ["meta.json 顶层必须是对象"]
    for key in REQUIRED_META:
        if key not in meta:
            failures.append(f"meta.json 缺少字段 {key}")
            continue
        if norm(meta[key]) not in ALLOWED[key]:
            failures.append(f"meta.json 的 {key} 取值 {meta[key]!r} 不合法，应为 {sorted(ALLOWED[key])} 之一")
    limits: dict[str, int] = {}
    for field in ("min_words", "max_words"):
        if meta.get(field) in (None, ""):
            continue
        if type(meta[field]) is not int:
            failures.append(f"meta.json 的 {field} 必须是非负整数")
            continue
        value = meta[field]
        if value < 0:
            failures.append(f"meta.json 的 {field} 必须是非负整数")
            continue
        limits[field] = value
    if (
        "min_words" in limits
        and "max_words" in limits
        and limits["min_words"] > limits["max_words"]
    ):
        failures.append("meta.json 的 min_words 不能大于 max_words")
    return failures


def check_candidates_structure(candidates_path: Path) -> tuple[list[str], int]:
    """离线结构校验：references 数组存在、每条含标题/作者/URL。"""
    failures: list[str] = []
    data = load_json(candidates_path, "候选文献 JSON")
    refs = data.get("references") if isinstance(data, dict) else None
    if not isinstance(refs, list) or not refs:
        return ([f"{candidates_path.name} 需含非空的 references 数组"], 0)
    ids = set()
    for i, ref in enumerate(refs):
        if not isinstance(ref, dict):
            failures.append(f"references[{i}] 必须是对象")
            continue
        label = str(ref.get("id") or "").strip()
        if label and label in ids:
            failures.append(f"references[{i}] 重复 ID {label}，请合并或区分题录")
        ids.add(label)
        for field in CANDIDATE_REQUIRED:
            if not isinstance(ref.get(field), str) or not ref[field].strip():
                failures.append(f"references[{i}] 缺少 {field}（真实文献必须有标题、第一作者、可访问 URL）")
    return (failures, len(refs))


def write_json(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    temp.replace(path)


def fingerprint(ref, rules):
    data = json.dumps([rules, ref], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def verify_batch(batch, wf, timeout, registry):
    # The timeout is per five entries. Completed entries survive a subprocess timeout.
    with tempfile.TemporaryDirectory(dir=wf) as tmp:
        folder = Path(tmp)
        src, saved = folder/"input.json", folder/"done.jsonl"
        write_json(src, {"references": batch})
        cmd = [sys.executable, str(HERE/"verify_literature.py"), str(src),
               "--out", str(folder/"report.json"), "--checkpoint", str(saved)]
        if registry:
            cmd += ["--quality-registry", str(registry)]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            error = "" if result.returncode == 0 else "验真进程异常：" + result.stderr[-300:]
        except (OSError, subprocess.TimeoutExpired) as exc:
            error = "验真超时或无法启动：" + str(exc)[:180]
        records = []
        if saved.exists():
            for line in saved.read_bytes().splitlines():
                try:
                    records.append(json.loads(line))
                except (UnicodeError, ValueError):
                    break
        report = folder/"report.json"
        trace = json.loads(report.read_text(encoding="utf-8")).get("code_trace", {}) if not error and report.is_file() else {}
        return records, trace, error


def run_online_verification(candidates_path, wf, min_core, registry, timeout):
    import verify_literature as v
    refs = load_json(candidates_path, "候选文献")["references"]
    rules = [text_sha256(Path(__file__)), text_sha256(HERE/"verify_literature.py"),
             text_sha256(registry) if registry else "", time.gmtime().tm_year]
    cache_file = wf/"verification_cache.json"
    try:
        cache = json.loads(cache_file.read_text(encoding="utf-8"))
        if not isinstance(cache, dict):
            cache = {}
    except (OSError, ValueError):
        cache = {}
    pending, hits, resolved, seen = [], 0, {}, {}
    now = time.time()
    for ref in refs:
        key = fingerprint(ref, rules)
        doi = v.normalize_doi(ref.get("doi") or "")
        identity = doi or (v.normalize_text(ref["title"]), v.normalize_text(ref["first_author"]), str(ref.get("year")))
        if identity in seen:
            # Do not let conflicting metadata or new quotes silently disappear.
            if {k:x for k,x in ref.items() if k!="id"} != {k:x for k,x in seen[identity].items() if k!="id"}:
                return (["同一来源有冲突或不同引文，请合并候选并保留全部引文：" + str(identity)], {})
            continue
        seen[identity] = ref
        entry = cache.get(key, {})
        if (isinstance(entry, dict) and isinstance(entry.get("time"), (float, int))
                and 0 <= now - entry["time"] < 7*86400 and isinstance(entry.get("result"), dict)
                and entry.get("hash") == fingerprint(entry["result"], key)):
            resolved[key] = entry["result"]
            hits += 1
        else:
            pending.append((key, ref))
    traces, issues = [], []
    for pos in range(0, len(pending), 5):
        group = pending[pos:pos+5]
        # Guard the first retryable lookup, not unrelated papers in the same batch.
        retry = cache.get("retry:" + group[0][0], {})
        if retry.get("count", 0) >= 2 and 0 <= time.time() - retry["time"] < 60:
            issues.append("该条目连续两次验真中断，暂停 60 秒。请先排查服务或网络，保留已核验来源。")
            break
        results, trace, error = verify_batch([ref for _,ref in group], wf, timeout, registry)
        traces.append(trace)
        for (key, ref), result in zip(group, results):
            resolved[key] = result
            cache.pop("retry:" + key, None)
            # Do not cache service outages as evidence. Only a completed lookup is reusable.
            auth = result.get("authenticity", {})
            if auth.get("status") == "verified" and result.get("quote_accuracy", {}).get("status") in ("not_requested", "verified"):
                cache[key] = {"time": time.time(), "result": result, "hash": fingerprint(result, key)}
        if len(results) < len(group):
            stopped = "retry:" + group[len(results)][0]
            last = cache.get(stopped, {})
            cache[stopped] = {"time": time.time(), "count": last.get("count", 0) + 1}
        write_json(cache_file, cache)
        if error or len(results) != len(group):
            issues.append(error or "批次结果不完整")
            break
    if issues:
        return (issues, {"degraded": True, "reason": issues[0]+"；已保存完成条目，先排查环境再续验。"})
    results = [resolved[fingerprint(ref, rules)] for ref in seen.values()]
    report = {"summary": v.summarize(results), "results": results,
              "code_trace": {"run_id": str(uuid.uuid4()), "cache_hits": hits,
                             "batches": traces, "input_sha256": text_sha256(candidates_path)}}
    report_path = wf/"verification_report.json"
    handoff = v.build_scout_handoff({}, report, str(report_path), max(1,min_core), "literature-scout")
    count = len(handoff["core_literature"])
    report["summary"].update(core_literature_ready=count, ready_for_synthesis=handoff["ready_for_synthesis"])
    write_json(report_path, report)
    write_json(wf/"verified_refs.json", handoff)
    errors = [] if count >= max(1, min_core) else [
        f"合格来源 {count} 条，检查 rejected_literature 的 verification_flags，区分质评缺口、网络错误和题录冲突。"]
    return errors, {"core_count": count, "cache_hits": hits, "batches": len(traces)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--meta", required=True, help="meta.json 路径")
    parser.add_argument("--candidates", required=True, help="候选文献 JSON 路径（references 数组）")
    parser.add_argument("--workflow", default=".workflow", help=".workflow 目录")
    parser.add_argument("--min-core", type=int, default=DEFAULT_MIN_CORE)
    parser.add_argument("--quality-registry", default="", help="可选质量凭据登记表 JSON")
    parser.add_argument("--timeout", type=int, default=180, help="联网每批验真超时秒数")
    parser.add_argument("--offline", action="store_true", help="强制离线：只做结构校验，不联网验真")
    parser.add_argument("--write-report", default=None)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    wf = Path(args.workflow)
    wf.mkdir(parents=True, exist_ok=True)
    # Never reuse a stale acceptance after a failed/offline attempt.
    report_path = Path(args.write_report) if args.write_report else wf/"prepare_check.json"
    report_path.unlink(missing_ok=True)
    for old in ("verified_refs.json", "verification_report.json"):
        (wf/old).unlink(missing_ok=True)

    meta = load_json(Path(args.meta), "meta.json")
    failures = check_meta(meta)

    needs_citation = norm(meta.get("needs_citation", "yes")) == "yes" if isinstance(meta, dict) else True
    verification_mode = "skipped"
    verification_note = ""

    if needs_citation:
        candidates_path = Path(args.candidates)
        struct_failures, count = check_candidates_structure(candidates_path)
        failures.extend(struct_failures)
        # 结构无误才进入验真；结构错先让模型修结构。
        if not failures:
            if args.offline:
                verification_mode = "offline"
                verification_note = "需要引用的任务不能在离线模式完成真实性验真"
                failures.append("needs_citation=yes 时禁止 OFFLINE=1；恢复联网验真或改为不含引用的任务")
            else:
                registry = Path(args.quality_registry) if args.quality_registry else None
                verify_failures, info = run_online_verification(
                    candidates_path, wf, args.min_core, registry, args.timeout
                )
                if info.get("degraded"):
                    # 不允许用不完整的批次交付。
                    verification_mode = "degraded"
                    verification_note = f"真实性联网核验失败：{info.get('reason', '')}"
                    failures.append(verification_note)
                else:
                    verification_mode = "online"
                    verification_note = (f"核心文献 {info.get('core_count', 0)} 条，复用 {info.get('cache_hits',0)} 条，"
                                         f"新核验 {info.get('batches',0)} 批")
                    failures.extend(verify_failures)

    status = "pass" if not failures else "fail"
    payload: dict[str, Any] = {
        "status": status,
        "stage": "prepare",
        "needs_citation": "yes" if needs_citation else "no",
        "verification_mode": verification_mode,
        "verification_note": verification_note,
        "failures": failures,
        "result": {
            "meta_sha256": text_sha256(Path(args.meta)),
            "verified_refs_sha256": text_sha256(wf/"verified_refs.json") if (wf/"verified_refs.json").exists() else "",
            "candidates_sha256": text_sha256(Path(args.candidates))
            if needs_citation and Path(args.candidates).exists()
            else "",
        },
    }
    if failures:
        payload["fix"] = "核对失败原因。题录正确时保留原文，服务异常时先排查环境，不为过检换文献。"

    report_path = Path(args.write_report) if args.write_report else (wf / "prepare_check.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    emit(payload, 0 if status == "pass" else 1)


if __name__ == "__main__":
    main()
