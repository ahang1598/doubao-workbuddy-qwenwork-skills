import argparse
import json
from typing import Any, Callable, List, Optional, Protocol, Sequence

from sound_workflow_case import JsonObject, compact


class SoundWorkflowClientLike(Protocol):
    def post(self, stage: str, url: str, payload: JsonObject) -> JsonObject:
        ...


class BgmWorkflow:
    def __init__(
        self,
        client: SoundWorkflowClientLike,
        catalog_endpoint: str,
        recommend_endpoint: str,
        logger: Callable[[str], None],
        read_json_file: Callable[[str], Any],
    ) -> None:
        self.client = client
        self.catalog_endpoint = catalog_endpoint
        self.recommend_endpoint = recommend_endpoint
        self.log = logger
        self.read_json_file = read_json_file

    def catalog(self, args: argparse.Namespace) -> JsonObject:
        keyword = " ".join(parse_list_argument(args.keyword))
        payload = build_bgm_catalog_payload(args, limit=args.limit, include_keyword=True)

        self.log(
            "BGM catalog filters: "
            f"keyword={keyword or None}, ip_focus={args.ip_focus}, "
            f"scene_type={args.scene_type}, mood_tags={payload.get('mood_tags')}, "
            f"style_tags={payload.get('style_tags')}, "
            f"instrument_tags={payload.get('instrument_tags')}, "
            f"status={args.status}, limit={args.limit}"
        )

        if args.dry_run:
            return {
                "endpoint": self.catalog_endpoint,
                "payload": payload,
                "env": args.env,
            }

        result = self.client.post("list supported BGMs", self.catalog_endpoint, payload)
        bgms = result.get("bgms", [])
        self.log(f"Received {len(bgms)} BGMs from catalog")
        return result

    def recommend(self, args: argparse.Namespace) -> JsonObject:
        request_payload = load_bgm_recommend_payload(args, self.read_json_file)
        item_count = len(request_payload.get("items", []))
        self.log(
            f"BGM recommend items: {item_count}, "
            f"default_top_k={request_payload.get('default_top_k')}"
        )

        if args.dry_run:
            return {
                "endpoint": self.recommend_endpoint,
                "payload": request_payload,
                "engine": "rag",
                "env": args.env,
            }

        result = self.client.post("batch recommend BGMs", self.recommend_endpoint, request_payload)
        items_out = result.get("items", [])
        total = sum(len(item.get("results", [])) for item in items_out)
        self.log(f"BGM recommendation: {total} result(s) for {len(items_out)} scene(s)")
        result["engine"] = "rag"
        return result


def parse_list_argument(values: Optional[Sequence[str]]) -> List[str]:
    if not values:
        return []

    terms: List[str] = []
    for value in values:
        for term in value.replace("，", ",").split(","):
            term = term.strip()
            if term:
                terms.append(term)
    return terms


def parse_repeated_text_argument(values: Optional[Sequence[str]]) -> List[str]:
    if not values:
        return []
    return [value.strip() for value in values if value and value.strip()]


def format_query_part(label: str, values: Sequence[str]) -> Optional[str]:
    if not values:
        return None
    return f"{label}: {', '.join(values)}"


def build_bgm_catalog_payload(
    args: argparse.Namespace,
    limit: int,
    include_keyword: bool,
) -> JsonObject:
    keyword = " ".join(parse_list_argument(args.keyword)) if include_keyword else None
    return compact({
        "keyword": keyword,
        "ip_focus": args.ip_focus,
        "scene_type": args.scene_type,
        "mood_tags": parse_list_argument(args.mood_tags),
        "style_tags": parse_list_argument(args.style_tags),
        "instrument_tags": parse_list_argument(args.instrument_tags),
        "status": getattr(args, "status", None),
        "limit": limit,
    })


def build_bgm_query(args: argparse.Namespace) -> str:
    keywords = parse_list_argument(args.keyword)
    mood_tags = parse_list_argument(args.mood_tags)
    style_tags = parse_list_argument(args.style_tags)
    instrument_tags = parse_list_argument(args.instrument_tags)

    parts = [
        args.description,
        format_query_part("IP", [args.ip_focus] if args.ip_focus else []),
        format_query_part("场景", [args.scene_type] if args.scene_type else []),
        format_query_part("关键词", keywords),
        format_query_part("情绪", mood_tags),
        format_query_part("风格", style_tags),
        format_query_part("乐器", instrument_tags),
    ]
    query = "，".join(part.strip() for part in parts if part and part.strip())
    if not query:
        raise ValueError("bgm-recommend needs --query, --description, or BGM filter keywords")
    return query


def load_bgm_recommend_payload(
    args: argparse.Namespace,
    read_json_file: Callable[[str], Any],
) -> JsonObject:
    if args.case or args.input:
        try:
            raw_payload = json.loads(args.case) if args.case else read_json_file(args.input)
        except json.JSONDecodeError as error:
            raise ValueError(f"Invalid JSON in --case: {error}") from error
        if not isinstance(raw_payload, dict):
            raise ValueError("BGM recommend input must be a JSON object")
        validate_bgm_recommend_payload(raw_payload)
        return raw_payload

    queries = parse_repeated_text_argument(args.query)
    if not queries:
        queries = [build_bgm_query(args)]

    items = []
    for index, query in enumerate(queries, start=1):
        item_id = args.item_id if len(queries) == 1 and args.item_id else f"scene_{index}"
        items.append(compact({
            "item_id": item_id,
            "query": query,
            "top_k": args.top_k,
        }))

    payload = compact({
        "default_top_k": args.default_top_k,
        "items": items,
    })
    validate_bgm_recommend_payload(payload)
    return payload


def validate_bgm_recommend_payload(payload: JsonObject) -> None:
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("BGM recommend payload must contain a non-empty items array")

    if payload.get("default_top_k") is not None:
        validate_positive_int(payload["default_top_k"], "default_top_k")

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"BGM recommend item #{index} must be an object")
        if not str(item.get("query") or "").strip():
            raise ValueError(f"BGM recommend item #{index} needs a non-empty query")
        if item.get("top_k") is not None:
            validate_positive_int(item["top_k"], f"BGM recommend item #{index} top_k")


def validate_positive_int(value: Any, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer")


def add_bgm_catalog_subparser(
    subparsers: Any,
    add_common_args: Callable[[argparse.ArgumentParser], None],
    handler: Callable[[argparse.Namespace], None],
) -> None:
    parser = subparsers.add_parser(
        "bgm-catalog",
        help="Fetch the supported BGM catalog",
        description="Fetch and display supported BGMs by keyword, IP, scene, tags, or status",
    )
    parser.add_argument(
        "--keyword",
        action="append",
        help="Filter BGMs by keyword. Repeat or use commas for multiple keywords.",
    )
    parser.add_argument("--ip-focus", help="Filter by IP focus, e.g. 灵笼")
    parser.add_argument("--scene-type", help="Filter by scene type, e.g. 剧情对话")
    parser.add_argument(
        "--mood-tags",
        action="append",
        help="Filter by mood tags. Repeat or use commas, e.g. 悲伤,希望.",
    )
    parser.add_argument(
        "--style-tags",
        action="append",
        help="Filter by style tags. Repeat or use commas, e.g. Ambient,科幻氛围.",
    )
    parser.add_argument(
        "--instrument-tags",
        action="append",
        help="Filter by instrument tags. Repeat or use commas, e.g. 合成器,低音弦乐.",
    )
    parser.add_argument("--status", help="Filter by BGM status")
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum number of BGMs to return (default: 20)",
    )
    add_common_args(parser)
    parser.set_defaults(func=handler)


def add_bgm_recommend_subparser(
    subparsers: Any,
    add_common_args: Callable[[argparse.ArgumentParser], None],
    handler: Callable[[argparse.Namespace], None],
) -> None:
    parser = subparsers.add_parser(
        "bgm-recommend",
        help="Recommend BGMs from scene text or keywords via RAG",
        description="Recommend BGMs by scene description, mood, IP, or keywords via server-side RAG",
    )
    parser.add_argument(
        "--query",
        action="append",
        help="Raw recommendation query. Repeat for multiple scenes.",
    )
    parser.add_argument("--description", help="Scene or story description")
    parser.add_argument(
        "--keyword",
        action="append",
        help="Scene keyword. Repeat or use commas, e.g. 科幻,危机.",
    )
    parser.add_argument("--ip-focus", help="IP focus, e.g. 灵笼")
    parser.add_argument("--scene-type", help="Scene type, e.g. 剧情对话")
    parser.add_argument(
        "--mood-tags",
        action="append",
        help="Mood tags. Repeat or use commas, e.g. 悲伤,希望.",
    )
    parser.add_argument(
        "--style-tags",
        action="append",
        help="Style tags. Repeat or use commas, e.g. Ambient,科幻氛围.",
    )
    parser.add_argument(
        "--instrument-tags",
        action="append",
        help="Instrument tags. Repeat or use commas, e.g. 合成器,低音弦乐.",
    )
    parser.add_argument("--item-id", help="Business item ID for a single query")
    parser.add_argument(
        "--top-k",
        type=int,
        help="Number of recommendations for each item",
    )
    parser.add_argument(
        "--default-top-k",
        type=int,
        default=5,
        help="Default recommendation count when item top_k is omitted (default: 5)",
    )
    parser.add_argument(
        "--input",
        help="Path to compatible BGM recommendation JSON request. Use '-' for stdin.",
    )
    parser.add_argument(
        "--case",
        help="Inline compatible BGM recommendation JSON request. Overrides --input when present.",
    )
    add_common_args(parser)
    parser.set_defaults(func=handler)
