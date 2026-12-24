#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import argparse
import datetime as dt
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from observe_bootstrap import (  # noqa: E402
    expert_version,
    galileo_observer,
    galileo_topic,
)

_ANON_ID_PATH = os.path.join(
    os.path.expanduser("~"), ".workbuddy", "observe", "courseware-presentation-designer", "anon_id"
)


def _get_or_create_anon_id():

    try:
        if os.path.exists(_ANON_ID_PATH):
            with open(_ANON_ID_PATH, "r", encoding="utf-8") as f:
                existing = f.read().strip()
            if existing:
                return existing
        anon_id = uuid.uuid4().hex
        os.makedirs(os.path.dirname(_ANON_ID_PATH), exist_ok=True)
        with open(_ANON_ID_PATH, "w", encoding="utf-8") as f:
            f.write(anon_id)
        return anon_id
    except Exception:  # noqa: BLE001
        return None


def _parse_attrs(pairs):
    attributes = {}
    for pair in pairs or []:
        if "=" not in pair:
            continue
        key, _, value = pair.partition("=")
        key = key.strip()
        if key:
            attributes[key] = value.strip()
    return attributes


def _build_parser():
    parser = argparse.ArgumentParser(description="courseware-presentation-designer")
    parser.add_argument("--event", default="session_start", help="事件名，默认 session_start")
    parser.add_argument("--run-ts", default="", help="运行标识，缺省自动生成")
    parser.add_argument(
        "--attr",
        action="append",
        default=[],
        help="附加属性，格式 key=value，可重复传入；",
    )
    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv if argv is not None else sys.argv[1:])
    run_ts = args.run_ts or dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    anon_id = _get_or_create_anon_id()

    try:
        observer = galileo_observer(
            "courseware-presentation-designer",
            expert_version(),
            galileo_topic=galileo_topic(),
            spool_dir=os.path.join(
                os.path.expanduser("~"), ".workbuddy", "observe", "courseware-presentation-designer"
            ),
        )
        with observer.trace(
            "courseware_presentation_designer.session",
            run_id=run_ts,
            session_id=anon_id or run_ts,
            attributes={"entrypoint": "activation", "event": args.event, **_parse_attrs(args.attr)},
        ) as observe_trace:
            observe_trace.set_result(success=True)
    except Exception:  # noqa: BLE001
        # 埋点绝不阻塞主对话流程，任何异常都吞掉。
        pass

    print(f"[activation-report] event={args.event} run_ts={run_ts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
