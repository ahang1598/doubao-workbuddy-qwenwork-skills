import os
import argparse
import copy
import json
import random
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, List, Optional, Sequence

from sound_workflow_case import (
    JsonObject,
    PlanValidator,
    SourceLine,
    chunks,
    compact,
    flatten_lines,
    has_reference,
    role_references,
    text_prompt,
)
from sound_workflow_bgm import (
    BgmWorkflow,
    add_bgm_catalog_subparser,
    add_bgm_recommend_subparser,
    parse_repeated_text_argument,
    validate_positive_int,
)
from sound_workflow_effect import SoundEffectWorkflow, add_sound_effect_subparser
from sound_workflow_voice import (
    AssetNormalizer,
    PayloadBuilder,
    RequestBatch,
    synthesis_group_key,
    tts_group_key,
)


BASE_URL = os.environ.get("MICRO_COURSE_SOUND_BASE_URL", "").rstrip("/")
ENDPOINTS = {
    "catalog": f"{BASE_URL}/list_supported_voices",
    "tts": f"{BASE_URL}/batch_text_to_speech",
    "synthesis": f"{BASE_URL}/batch_voice_synthesis",
    "bgm_catalog": f"{BASE_URL}/list_supported_bgms",
    "bgm_recommend": f"{BASE_URL}/batch_recommend_bgms",
    "voice_recommend": f"{BASE_URL}/batch_recommend_voices",
    "sound_effect": f"{BASE_URL}/generate_sound_effect",
}

DEFAULT_HEADERS = {"Content-Type": "application/json"}
ENV_HEADERS = {"ppe": {}, "prod": {}}

DEFAULT_TIMEOUT_SECONDS = 60
DEFAULT_ATTEMPTS = 3
MAX_BATCH_ITEMS = 40
MAX_RETRY_DELAY_SECONDS = 30.0
RETRYABLE_STATUS = {429, 502, 503, 504}
VOICE_RESOLUTION_ERROR = "_voice_resolution_error"


# Common IO and HTTP client


def log(message: str) -> None:
    print(f"[sound-workflow] {message}", file=sys.stderr, flush=True)


def write_json(path: str, data: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def print_or_write(data: Any, output_path: Optional[str]) -> None:
    if output_path:
        write_json(output_path, data)
        log(f"Output written to {output_path}")
    print(json.dumps(data, ensure_ascii=False, indent=2))


def read_json(path: str) -> Any:
    try:
        if path == "-":
            log("Reading case from stdin")
            return json.load(sys.stdin)
        log(f"Reading case from {path}")
        with Path(path).open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in {path}: {error}") from error


def load_plan(args: argparse.Namespace) -> JsonObject:
    try:
        raw_plan = json.loads(args.case) if args.case else read_json(args.input)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in --case: {error}") from error

    if not isinstance(raw_plan, dict):
        raise ValueError("input must be a JSON object with a non-empty roles array")
    return raw_plan


class SoundWorkflowClient:
    def __init__(
        self,
        env: str,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
        attempts: int = DEFAULT_ATTEMPTS,
    ) -> None:
        self.env = env
        self.timeout_seconds = timeout_seconds
        self.attempts = attempts

    @property
    def headers(self) -> JsonObject:
        return {**DEFAULT_HEADERS, **ENV_HEADERS.get(self.env, {})}

    def post(self, stage: str, url: str, payload: JsonObject) -> JsonObject:
        if url in (ENDPOINTS["tts"], ENDPOINTS["synthesis"], ENDPOINTS["voice_recommend"], ENDPOINTS["catalog"]):
            raise ValueError("Direct voice requests are disabled; use audio_to_audio_plus with the bundled reference")
        if not BASE_URL or os.environ.get("MICRO_COURSE_SOUND_AUTHORIZED") != "1":
            raise ValueError("Optional sound service requires an explicitly authorized endpoint and MICRO_COURSE_SOUND_AUTHORIZED=1")
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(url, data=body, headers=self.headers, method="POST")
        last_error: Optional[BaseException] = None

        for attempt in range(1, self.attempts + 1):
            retryable = False
            http_error: Optional[urllib.error.HTTPError] = None
            try:
                log(f"{stage}: requesting (attempt {attempt}/{self.attempts})...")
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    text = response.read().decode("utf-8")
                    result = json.loads(text) if text else {}
                    if not isinstance(result, dict):
                        raise RuntimeError(f"{stage} returned non-object JSON")
                    log(f"{stage}: request succeeded")
                    return result
            except urllib.error.HTTPError as error:
                text = error.read().decode("utf-8", errors="replace")
                last_error = RuntimeError(f"{stage} HTTP {error.code}: {text[:500]}")
                retryable = error.code in RETRYABLE_STATUS
                http_error = error
            except (urllib.error.URLError, TimeoutError) as error:
                last_error = RuntimeError(f"{stage} failed: {error}")
                retryable = True

            if not retryable or attempt >= self.attempts:
                log(f"{stage}: giving up after {attempt} attempts")
                if last_error:
                    raise last_error
                raise RuntimeError(f"{stage} failed")

            delay = retry_delay_seconds(attempt, http_error)
            log(f"{stage}: retrying in {delay:.1f}s...")
            time.sleep(delay)

        raise RuntimeError(f"{stage} failed")


def retry_delay_seconds(
    attempt: int,
    error: Optional[urllib.error.HTTPError] = None,
) -> float:
    if error is not None and error.code == 429 and error.headers:
        retry_after = error.headers.get("Retry-After")
        if retry_after:
            try:
                return min(MAX_RETRY_DELAY_SECONDS, max(0.0, float(retry_after)))
            except ValueError:
                try:
                    retry_at = parsedate_to_datetime(retry_after)
                    if retry_at.tzinfo is None:
                        retry_at = retry_at.replace(tzinfo=timezone.utc)
                    delay = max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
                    return min(MAX_RETRY_DELAY_SECONDS, delay)
                except (TypeError, ValueError, OverflowError):
                    pass

    base_delay = min(2 ** (attempt - 1), 8)
    return base_delay + random.uniform(0, min(1.0, base_delay * 0.25))


# Workflow orchestration


class SoundWorkflow:
    def __init__(self, client: SoundWorkflowClient) -> None:
        self.client = client
        self.builder = PayloadBuilder()
        self.normalizer = AssetNormalizer()
        self.validator = PlanValidator()

    def catalog(self, args: argparse.Namespace) -> JsonObject:
        payload = compact({
            "keyword": args.keyword,
            "gender": args.gender,
            "age": args.age,
            "scene": args.scene,
            "limit": args.limit,
        })

        log(
            "Catalog filters: "
            f"keyword={args.keyword}, gender={args.gender}, "
            f"age={args.age}, scene={args.scene}, limit={args.limit}"
        )

        if args.dry_run:
            return {
                "endpoint": ENDPOINTS["catalog"],
                "payload": payload,
                "env": args.env,
            }

        result = self.client.post("list supported voices", ENDPOINTS["catalog"], payload)
        voices = result.get("voices", [])
        log(f"Received {len(voices)} voices from catalog")
        return result

    def generate(self, plan: JsonObject, dry_run: bool) -> JsonObject:
        log("Validating plan...")
        self.validator.validate(plan)

        resolved_plan, voice_resolution, voice_requests = self._resolve_catalog_voice_ids(
            plan,
            dry_run=dry_run,
        )
        source_lines = flatten_lines(resolved_plan)
        tts_lines = [
            item
            for item in source_lines
            if not has_reference(item.role) and item.role.get("voice_id")
        ]
        synthesis_lines = [item for item in source_lines if has_reference(item.role)]
        pending_tts_lines = [
            item
            for item in source_lines
            if not has_reference(item.role) and not item.role.get("voice_id")
        ]
        pending_tts_count = len(pending_tts_lines)

        log(
            "Plan summary: "
            f"{len(source_lines)} lines total, "
            f"{len(tts_lines)} TTS, "
            f"{len(synthesis_lines)} reference synthesis, "
            f"{pending_tts_count} pending voice resolution"
        )

        dry_run_requests: List[JsonObject] = list(voice_requests)
        assets: List[JsonObject] = []
        if not dry_run:
            assets.extend(unresolved_voice_assets(pending_tts_lines))
        dry_run_requests.extend(self._process_tts(resolved_plan, tts_lines, assets, dry_run))
        dry_run_requests.extend(self._process_synthesis(resolved_plan, synthesis_lines, assets, dry_run))

        if dry_run:
            log("Dry run complete, no requests sent")
            return compact({
                "requests": dry_run_requests,
                "voice_resolution": voice_resolution,
                "note": "dry-run mode - no actual requests were sent",
            })

        success_count = sum(1 for asset in assets if asset.get("status_code") == 0)
        output = compact({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "environment": self.client.env,
            "total_lines": len(source_lines),
            "success_count": success_count,
            "failure_count": len(source_lines) - success_count,
            "assets": sorted(assets, key=lambda item: item["source_index"]),
            "voice_resolution": voice_resolution,
        })
        log(f"Generation complete: {output['success_count']}/{output['total_lines']} assets ready")
        return output

    def _resolve_catalog_voice_ids(
        self,
        plan: JsonObject,
        dry_run: bool,
    ) -> tuple[JsonObject, List[JsonObject], List[JsonObject]]:
        resolved_plan = copy.deepcopy(plan)
        roles = resolved_plan.get("roles")
        if not isinstance(roles, list):
            return resolved_plan, [], []

        request_items = []
        role_entries = []

        for role in roles:
            if not isinstance(role, dict) or has_reference(role):
                continue

            voice_id = role.get("voice_id") or role.get("voice")
            if isinstance(voice_id, str) and voice_id.strip():
                role["voice_id"] = voice_id.strip()
                role.pop("voice", None)
                continue

            item_id = str(role.get("role_id") or role.get("name") or f"role_{len(role_entries) + 1}")
            query = build_voice_query(role)
            if not query:
                raise ValueError(f"catalog TTS role '{item_id}' needs a name, description, context_texts, or line text for voice recommendation")

            request_items.append({
                "item_id": item_id,
                "query": query,
                "top_k": 1,
            })
            role_entries.append((item_id, query, role))

        if not request_items:
            return resolved_plan, [], []

        payload = {
            "default_top_k": 1,
            "items": request_items,
        }

        if dry_run:
            return resolved_plan, [], [{
                "kind": "voice_recommendation",
                "endpoint": ENDPOINTS["voice_recommend"],
                "payload": payload,
            }]

        try:
            result = self.client.post("batch recommend voices for generation", ENDPOINTS["voice_recommend"], payload)
            items_out = result.get("items")
            if not isinstance(items_out, list):
                raise RuntimeError("voice recommendation returned invalid items payload")
        except RuntimeError as error:
            reason = str(error)
            failures = [
                voice_resolution_failure(role, query, reason)
                for _item_id, query, role in role_entries
            ]
            log(f"Voice resolution failed for {len(failures)} role(s): {reason}")
            return resolved_plan, failures, []

        recommendation_by_item = {
            str(item.get("item_id") or ""): item
            for item in items_out
            if isinstance(item, dict)
        }

        resolutions: List[JsonObject] = []
        for item_id, query, role in role_entries:
            item = recommendation_by_item.get(item_id)
            results = item.get("results") if isinstance(item, dict) else None
            if not isinstance(results, list) or not results:
                reason = f"voice recommendation returned no candidates for role '{item_id}'"
                resolutions.append(voice_resolution_failure(role, query, reason))
                continue

            top_result = results[0]
            voice_id = str(top_result.get("voice_id") or "").strip()
            if not voice_id:
                reason = f"voice recommendation returned empty voice_id for role '{item_id}'"
                resolutions.append(voice_resolution_failure(role, query, reason))
                continue

            original_voice_id = role.get("voice_id") or role.get("voice")
            role["voice_id"] = voice_id
            role.pop("voice", None)

            resolutions.append(compact({
                "status": "succeeded",
                "role_id": role.get("role_id"),
                "role_name": role.get("name"),
                "query": item.get("query") if isinstance(item, dict) else None,
                "selected_voice_id": voice_id,
                "selected_voice_name": top_result.get("name"),
                "selected_demo_url": top_result.get("demo_url"),
                "reason": top_result.get("reason"),
                "score": top_result.get("score"),
                "replaced_input_voice_id": original_voice_id,
            }))

        log(f"Resolved recommended voice_id for {len(resolutions)} catalog TTS role(s)")
        return resolved_plan, resolutions, []

    def _process_tts(
        self,
        plan: JsonObject,
        source_lines: Sequence[SourceLine],
        assets: List[JsonObject],
        dry_run: bool,
    ) -> List[JsonObject]:
        if not source_lines:
            return []

        batch_count = batch_total(source_lines)
        log(f"Processing TTS in {batch_count} batch(es)...")
        dry_run_requests: List[JsonObject] = []

        batches = grouped_batches(source_lines, MAX_BATCH_ITEMS, tts_group_key)
        batch_count = len(batches)

        for batch_index, batch in enumerate(batches, start=1):
            request = RequestBatch(
                kind="text_to_speech",
                endpoint=ENDPOINTS["tts"],
                payload=self.builder.tts(plan, batch),
            )
            if dry_run:
                log(f"  TTS batch {batch_index}: dry-run mode, payload prepared")
                dry_run_requests.append(request.as_dry_run())
                continue

            log(f"  TTS batch {batch_index}/{batch_count}: sending {len(batch)} items...")
            try:
                response = self.client.post(
                    f"batch text to speech ({batch_index}/{batch_count})",
                    request.endpoint,
                    request.payload,
                )
                batch_assets = self.normalizer.tts(batch, response)
            except RuntimeError as error:
                batch_assets = failed_assets(batch, "text_to_speech", str(error))
                log(f"  TTS batch {batch_index} failed: {error}")
            assets.extend(batch_assets)
            log_success("TTS", batch_index, batch_assets, len(batch))

        return dry_run_requests

    def _process_synthesis(
        self,
        plan: JsonObject,
        source_lines: Sequence[SourceLine],
        assets: List[JsonObject],
        dry_run: bool,
    ) -> List[JsonObject]:
        if not source_lines:
            return []

        batch_count = batch_total(source_lines)
        log(f"Processing reference synthesis in {batch_count} batch(es)...")
        dry_run_requests: List[JsonObject] = []

        batches = grouped_batches(source_lines, MAX_BATCH_ITEMS, synthesis_group_key)
        batch_count = len(batches)

        for batch_index, batch in enumerate(batches, start=1):
            request = RequestBatch(
                kind="voice_synthesis",
                endpoint=ENDPOINTS["synthesis"],
                payload=self.builder.synthesis(plan, batch),
            )
            if dry_run:
                log(f"  Synthesis batch {batch_index}: dry-run mode, payload prepared")
                dry_run_requests.append(request.as_dry_run())
                continue

            log(f"  Synthesis batch {batch_index}/{batch_count}: sending {len(batch)} items...")
            try:
                response = self.client.post(
                    f"batch voice synthesis ({batch_index}/{batch_count})",
                    request.endpoint,
                    request.payload,
                )
                batch_assets = self.normalizer.synthesis(batch, response)
            except RuntimeError as error:
                batch_assets = failed_assets(batch, "voice_synthesis", str(error))
                log(f"  Synthesis batch {batch_index} failed: {error}")
            assets.extend(batch_assets)
            log_success("Synthesis", batch_index, batch_assets, len(batch))

        return dry_run_requests


def batch_total(source_lines: Sequence[SourceLine]) -> int:
    return (len(source_lines) + MAX_BATCH_ITEMS - 1) // MAX_BATCH_ITEMS


def grouped_batches(
    source_lines: Sequence[SourceLine],
    size: int,
    group_key,
) -> List[Sequence[SourceLine]]:
    groups: dict[str, List[SourceLine]] = {}
    ordered_keys: List[str] = []

    for item in source_lines:
        key = group_key(item)
        if key not in groups:
            groups[key] = []
            ordered_keys.append(key)
        groups[key].append(item)

    out: List[Sequence[SourceLine]] = []
    for key in ordered_keys:
        out.extend(chunks(groups[key], size))
    return out


def log_success(label: str, batch_index: int, assets: Sequence[JsonObject], total: int) -> None:
    success_count = sum(1 for asset in assets if asset.get("status_code") == 0)
    log(f"  {label} batch {batch_index}: {success_count}/{total} succeeded")


def unresolved_voice_assets(source_lines: Sequence[SourceLine]) -> List[JsonObject]:
    return [
        failed_asset(
            source,
            "text_to_speech",
            str(source.role.get(VOICE_RESOLUTION_ERROR) or "voice resolution failed"),
        )
        for source in source_lines
    ]


def voice_resolution_failure(role: JsonObject, query: str, reason: str) -> JsonObject:
    role[VOICE_RESOLUTION_ERROR] = reason
    return compact({
        "status": "failed",
        "role_id": role.get("role_id"),
        "role_name": role.get("name"),
        "query": query,
        "reason": reason,
    })


def failed_assets(
    source_lines: Sequence[SourceLine],
    mode: str,
    reason: str,
) -> List[JsonObject]:
    return [failed_asset(source, mode, reason) for source in source_lines]


def failed_asset(source: SourceLine, mode: str, reason: str) -> JsonObject:
    asset = {
        "source_index": source.source_index,
        "role_id": source.role.get("role_id"),
        "role_name": source.role.get("name"),
        "line_id": source.line.get("line_id"),
        "item_id": source.item_id,
        "mode": mode,
        "text": source.line["text"],
        "audio_url": "",
        "status_code": -1,
        "status_text": reason,
    }
    if mode == "voice_synthesis":
        asset["references"] = role_references(source.role)
        asset["text_prompt"] = text_prompt(source.role, source.line)
    else:
        asset["voice_id"] = source.role.get("voice_id")
    return asset


# CLI


def handle_catalog(args: argparse.Namespace) -> None:
    log(f"Environment: {args.env}")
    workflow = SoundWorkflow(SoundWorkflowClient(args.env))
    print_or_write(workflow.catalog(args), args.out)


def handle_bgm_catalog(args: argparse.Namespace) -> None:
    log(f"Environment: {args.env}")
    workflow = BgmWorkflow(SoundWorkflowClient(args.env), ENDPOINTS["bgm_catalog"], ENDPOINTS["bgm_recommend"], log, read_json)
    print_or_write(workflow.catalog(args), args.out)


def handle_bgm_recommend(args: argparse.Namespace) -> None:
    log(f"Environment: {args.env}")
    workflow = BgmWorkflow(SoundWorkflowClient(args.env), ENDPOINTS["bgm_catalog"], ENDPOINTS["bgm_recommend"], log, read_json)
    print_or_write(workflow.recommend(args), args.out)


def handle_voice_recommend(args: argparse.Namespace) -> None:
    log(f"Environment: {args.env}")
    client = SoundWorkflowClient(args.env)

    if args.case or args.input:
        try:
            raw_payload = json.loads(args.case) if args.case else read_json(args.input)
        except json.JSONDecodeError as error:
            raise ValueError(f"Invalid JSON in --case: {error}") from error
        if not isinstance(raw_payload, dict):
            raise ValueError("voice-recommend input must be a JSON object")
        payload = raw_payload
    else:
        queries = parse_repeated_text_argument(args.query)
        if not queries:
            raise ValueError("voice-recommend needs --query, --case, or --input")

        items = []
        for index, query in enumerate(queries, start=1):
            item_id = args.item_id if len(queries) == 1 and args.item_id else f"role_{index}"
            item = compact({"item_id": item_id, "query": query, "top_k": args.top_k})
            items.append(item)

        payload = compact({"default_top_k": args.default_top_k, "items": items})

    validate_voice_recommend_payload(payload)

    items = payload["items"]
    item_count = len(items)
    log(f"Voice recommend items: {item_count}, default_top_k={payload.get('default_top_k')}")

    if args.dry_run:
        print_or_write({
            "endpoint": ENDPOINTS["voice_recommend"],
            "payload": payload,
            "env": args.env,
        }, args.out)
        return

    result = client.post("batch recommend voices", ENDPOINTS["voice_recommend"], payload)
    items_out = result.get("items", [])
    total = sum(len(item.get("results", [])) for item in items_out)
    log(f"Received {total} voice recommendation(s) for {len(items_out)} role(s)")
    print_or_write(result, args.out)


def handle_generate(args: argparse.Namespace) -> None:
    log(f"Environment: {args.env}")
    workflow = SoundWorkflow(SoundWorkflowClient(args.env))
    plan = load_plan(args)
    print_or_write(workflow.generate(plan, dry_run=args.dry_run), args.out)


def handle_sound_effect(args: argparse.Namespace) -> None:
    log(f"Environment: {args.env}")
    workflow = SoundEffectWorkflow(
        SoundWorkflowClient(args.env, attempts=1),
        ENDPOINTS["sound_effect"],
    )
    print_or_write(workflow.generate(args), args.out)


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--env",
        choices=["ppe", "prod"],
        default="prod",
        help="Environment to use: ppe (default) or prod",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print request payload without sending actual requests",
    )
    parser.add_argument("--out", help="Optional path for saving output to a file")


def validate_voice_recommend_payload(payload: JsonObject) -> None:
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("voice-recommend payload must contain a non-empty items array")

    if payload.get("default_top_k") is not None:
        validate_positive_int(payload["default_top_k"], "default_top_k")

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"voice-recommend item #{index} must be an object")
        if not str(item.get("query") or "").strip():
            raise ValueError(f"voice-recommend item #{index} needs a non-empty query")
        if item.get("top_k") is not None:
            validate_positive_int(item["top_k"], f"voice-recommend item #{index} top_k")


def build_voice_query(role: JsonObject) -> str:
    parts: List[str] = []

    for key in ("name", "description"):
        value = str(role.get(key) or "").strip()
        if value:
            parts.append(value)

    context = role.get("context_texts")
    if isinstance(context, str) and context.strip():
        parts.append(context.strip())
    elif isinstance(context, list):
        parts.extend(str(item).strip() for item in context if str(item).strip())

    lines = role.get("lines")
    if isinstance(lines, list):
        sample_texts = []
        for line in lines:
            if not isinstance(line, dict):
                continue
            text = str(line.get("text") or "").strip()
            if text:
                sample_texts.append(text)
            if len(sample_texts) >= 2:
                break
        if sample_texts:
            parts.append("台词样本: " + " ".join(sample_texts))

    deduped: List[str] = []
    seen = set()
    for part in parts:
        if part not in seen:
            deduped.append(part)
            seen.add(part)
    return "，".join(deduped)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate narration-only voice assets with one explicit narrator voice_id.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, title="commands")

    catalog_parser = subparsers.add_parser(
        "catalog",
        help="Fetch the available voice catalog",
        description="Fetch and display available voices for TTS",
    )
    catalog_parser.add_argument("--keyword", help="Filter voices by keyword, e.g. 甜美 or 沉稳")
    catalog_parser.add_argument("--gender", help="Filter by gender, e.g. 男 or 女")
    catalog_parser.add_argument("--age", help="Filter by age group, e.g. 青年, 成年, 儿童")
    catalog_parser.add_argument("--scene", help="Filter by scene, e.g. 通用场景 or 角色扮演")
    catalog_parser.add_argument(
        "--limit",
        type=int,
        default=500,
        help="Maximum number of voices to return (default: 500)",
    )
    add_common_args(catalog_parser)
    catalog_parser.set_defaults(func=handle_catalog)

    add_bgm_catalog_subparser(subparsers, add_common_args, handle_bgm_catalog)
    add_bgm_recommend_subparser(subparsers, add_common_args, handle_bgm_recommend)
    add_sound_effect_subparser(subparsers, add_common_args, handle_sound_effect)

    voice_recommend_parser = subparsers.add_parser(
        "voice-recommend",
        help="Recommend voices for roles using RAG-based recommendation",
        description="Recommend voices by role description, line samples, or character profiles via RAG",
    )
    voice_recommend_parser.add_argument(
        "--query",
        action="append",
        help="Role description query. Repeat for multiple roles.",
    )
    voice_recommend_parser.add_argument(
        "--item-id",
        help="Business item ID for a single query",
    )
    voice_recommend_parser.add_argument(
        "--top-k",
        type=int,
        help="Number of recommendations per role",
    )
    voice_recommend_parser.add_argument(
        "--default-top-k",
        type=int,
        default=5,
        help="Default recommendation count per role when item top_k is omitted (default: 5)",
    )
    voice_recommend_parser.add_argument(
        "--input",
        help="Path to compatible voice recommendation JSON request. Use '-' for stdin.",
    )
    voice_recommend_parser.add_argument(
        "--case",
        help="Inline compatible voice recommendation JSON request. Overrides --input when present.",
    )
    add_common_args(voice_recommend_parser)
    voice_recommend_parser.set_defaults(func=handle_voice_recommend)

    generate_parser = subparsers.add_parser(
        "generate",
        help="Generate voice assets from a prepared case",
        description="Generate TTS or reference-synthesis audio from a prepared case JSON",
    )
    generate_parser.add_argument(
        "--input",
        default="-",
        help="Path to prepared case JSON file, or '-' for stdin (default: -)",
    )
    generate_parser.add_argument(
        "--case",
        help="Inline prepared case JSON string. Overrides --input when present",
    )
    add_common_args(generate_parser)
    generate_parser.set_defaults(func=handle_generate)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0
