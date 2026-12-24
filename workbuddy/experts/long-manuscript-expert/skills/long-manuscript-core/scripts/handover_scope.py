"""Share choices and portable original-method records."""
import json
import math
from pathlib import Path
import re


PRIVATE_MEDIA = {".wav", ".aif", ".aiff", ".mp3", ".aac", ".m4a", ".ogg", ".opus", ".flac",
                 ".wma", ".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
SHARE_MANIFEST = "随包清单.json"
BLANK_SHEET = "接班空白记录表.csv"
HANDOFF_SHEET_USE = "接班记录表按表头登记交接事项。方法原件自带逐笔核对表时，逐笔结果填在方法原件的表里。"
SHARE_SCOPES = ("full", "receipt-only")


def share_scope_args(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--share-scope", choices=SHARE_SCOPES, default="full",
                       help="full 携带底稿和引用材料。receipt-only 只携带可查回的原单和空白续填表。")
    group.add_argument("--exclude-summary", dest="share_scope", action="store_const", const="receipt-only",
                       help="分享时剔除摘要、引文、历史稿和已填内容。")


def portable_records(records):
    """Export protocol fields. A local annotation or a custom contract path stays private."""
    cleaned = {}
    for rel, raw in records.items():
        name = Path(rel).name
        if name.startswith("pending-"):
            saved = json.loads(raw)
            wire = json.loads(bytes.fromhex(saved["canonical_hex"]))
            payload = {k: saved[k] for k in ("schema", "version", "operation_id", "request_id",
                       "canonical_bytes_len", "canonical_hex", "request_digest", "intent_revision", "evidence_revision")}
            payload.update(consumer=wire["consumer"], contract_source="SERVICE-CLIENT-CONTRACT.json#local-01-r1",
                           send_started=False, state="prepared_no_send")
        elif re.fullmatch(r"event-[0-9a-f-]{36}-00[0-3]-(prepared|send_started|completed|unknown|recovered)\.json", name):
            saved = json.loads(raw)
            state = name.rsplit("-", 1)[-1][:-5]
            op = name[6:42]
            if (saved.get("schema") != "paper.strategy-action-event.v1" or saved.get("operation_id") != op
                    or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", str(saved.get("version")))
                    or saved.get("state") != state):
                raise ValueError("所选单的办理记录无法核对。")
            payload = {"schema": saved["schema"], "version": saved["version"], "operation_id": op,
                       "state": state, "budget_spent": 0 if state == "prepared" else 1}
            if state == "unknown":
                status = saved.get("http_status")
                reason = saved.get("reason")
                if status is None and "http_status" in saved or type(status) is int and 100 <= status <= 599:
                    payload["http_status"] = status
                known = {"http_error", "invalid_response_shape", "TimeoutError", "ConnectionError", "URLError",
                         "OSError", "ValueError", "UnicodeError", "SendRefused", "ContractError"}
                if isinstance(reason, str) and (reason in known or re.fullmatch(r"http_[1-5][0-9]{2}_(?:redirect_refused|client_error|server_error|http_error)", reason)):
                    payload["reason"] = reason
        elif re.fullmatch(r"decision-[0-9a-f-]{36}-verified\.json", name):
            saved = json.loads(raw)
            op = name[9:45]
            wire = json.loads(records["strategy/pending-" + op + ".json"])
            decision = json.loads(records["strategy/method-" + op + ".json"])
            fields = ("schema", "version", "operation_id", "request_id", "request_digest", "canonical_hex", "decision")
            if (saved.get("operation_id") != op or saved.get("request_id") != op or saved.get("version") != wire["version"]
                    or saved.get("request_digest") != wire["request_digest"] or saved.get("canonical_hex") != wire["canonical_hex"]
                    or saved.get("decision") != decision):
                raise ValueError("所选原号的决定凭据未能与同包记录核对。")
            payload = {key: saved[key] for key in fields}
        elif name.endswith("-expired-rejected.json"):
            saved = json.loads(raw)
            op = name[6:42]
            if (saved.get("operation_id") != op or saved.get("state") != "expired_rejected"
                    or any(type(saved.get(key)) not in (int, float) or not math.isfinite(saved[key]) for key in ("expires_at", "observed_now"))):
                raise ValueError("所选原号的过期凭据无法核对。")
            fields = ("schema", "version", "operation_id", "state", "expires_at", "observed_now", "budget_spent")
            payload = {key: saved[key] for key in fields}
        else:
            # Method decisions are closed protocol objects checked by Client0200.
            # Additional data such as feedback authorizations are never needed to read an original.
            if name.startswith("method-") or name == "selected-method.json":
                cleaned[rel] = raw
            continue
        cleaned[rel] = raw if payload == json.loads(raw) else (json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n").encode()
    return cleaned


