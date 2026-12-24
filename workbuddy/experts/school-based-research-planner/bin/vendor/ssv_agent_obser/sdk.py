"""Dependency-free, fail-open observability SDK for WorkBuddy expert scripts.

The model never decides whether telemetry runs. Application code creates a trace,
and this module batches the completed trace to the gateway. Any telemetry failure
is swallowed and written to a local JSONL spool when configured.
"""

from __future__ import annotations

import base64
import contextvars
import hashlib
import json
import os
import platform
import ssl
import threading
import time
import traceback
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

SCHEMA_VERSION = "1.0"
SDK_VERSION = "0.3.0"
DEFAULT_CONFIG_PATH = "~/.workbuddy/ssv-agent-obser.json"
ALLOWED_KINDS = {
    "agent",
    "span",
    "tool",
    "chain",
    "retriever",
    "generation",
    "evaluator",
    "embedding",
    "guardrail",
    "event",
}
SENSITIVE_FRAGMENTS = {
    "authorization",
    "cookie",
    "password",
    "secret",
    "credential",
    "access_token",
    "auth_token",
    "id_token",
    "refresh_token",
    "bearer",
    "api_key",
    "apikey",
    "prompt",
    "raw",
    "content",
    "message",
    "text",
}
# Usage counters read like credentials to a substring filter, so they are matched first.
USAGE_ATTRIBUTE_ALLOWLIST = {
    "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens",
    "gen_ai.usage.total_tokens",
    "input_token_count",
    "output_token_count",
    "total_token_count",
}
GALILEO_COLLECT_URL = "https://lingtai.ssv.qq.com/api/ssv-lingtai/v1/report/galileo/collect"
KIND_TO_GEN_AI_OPERATION = {
    "agent": "invoke_agent",
    "generation": "chat",
    "tool": "execute_tool",
    "retriever": "retrieval",
    "chain": "workflow",
    "embedding": "embeddings",
}

_current_trace: contextvars.ContextVar[Optional["Trace"]] = contextvars.ContextVar(
    "ssv_observe_trace", default=None
)
_current_span_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "ssv_observe_span_id", default=None
)


def _now_ns() -> int:
    return time.time_ns()


def _hex_id(size_bytes: int) -> str:
    return os.urandom(size_bytes).hex()


def hash_identifier(value: Optional[str]) -> Optional[str]:
    """Return a stable, non-reversible identifier suitable for telemetry."""
    if not value:
        return None
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:32]


def _json_safe(value: Any, depth: int = 0) -> Any:
    if depth > 4:
        return "<max-depth>"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:500]
    if isinstance(value, Mapping):
        return {str(k)[:100]: _json_safe(v, depth + 1) for k, v in list(value.items())[:100]}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v, depth + 1) for v in list(value)[:100]]
    return str(value)[:500]


def sanitize_attributes(attributes: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Allow operational metadata while dropping likely user content and credentials."""
    clean: Dict[str, Any] = {}
    for key, value in (attributes or {}).items():
        normalized = str(key).strip().lower()
        if normalized in USAGE_ATTRIBUTE_ALLOWLIST:
            clean[str(key)[:100]] = _json_safe(value)
            continue
        if not normalized or any(part in normalized for part in SENSITIVE_FRAGMENTS):
            continue
        clean[str(key)[:100]] = _json_safe(value)
    return clean


def _machine_fingerprint() -> str:
    """Return a stable, non-reversible device id for Galileo's unique-device counting."""
    try:
        raw = "|".join([platform.node(), platform.system(), platform.machine()])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
    except Exception:  # noqa: BLE001 - telemetry must never break the host process
        return "unknown-device"


def _galileo_env(environment: Optional[str]) -> str:
    """Galileo routes to its production store only for the literal value 'production'."""
    return "production" if str(environment or "").strip() == "production" else "test"


def _load_local_config(path: Optional[str] = None) -> Dict[str, Any]:
    """Load non-packaged WorkBuddy telemetry config; malformed files fail open."""
    configured = path or os.environ.get("SSV_OBSERVE_CONFIG") or DEFAULT_CONFIG_PATH
    try:
        payload = json.loads(Path(configured).expanduser().read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return {}


def _otlp_value(value: Any) -> Dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    if isinstance(value, (list, tuple)):
        return {"arrayValue": {"values": [_otlp_value(item) for item in value]}}
    if isinstance(value, Mapping):
        return {"stringValue": json.dumps(value, ensure_ascii=False, separators=(",", ":"))}
    return {"stringValue": str(value)}


def _otlp_attributes(values: Mapping[str, Any]) -> List[Dict[str, Any]]:
    return [
        {"key": str(key), "value": _otlp_value(value)}
        for key, value in values.items()
        if value is not None
    ]


def build_otlp_json(trace: Mapping[str, Any]) -> Dict[str, Any]:
    """Build a dependency-free OTLP/HTTP JSON ExportTraceServiceRequest."""
    common: Dict[str, Any] = {
        "langfuse.trace.name": trace["operation"],
        "session.id": trace.get("session_id_hash"),
        "langfuse.trace.tags": [trace["expert_id"], trace["environment"]],
        "langfuse.environment": trace["environment"],
        "langfuse.release": trace["expert_version"],
        "langfuse.version": trace["expert_version"],
        "ssv.run.id": trace["run_id"],
        "ssv.expert.id": trace["expert_id"],
        "ssv.expert.version": trace["expert_version"],
        "ssv.schema.version": trace["schema_version"],
        "ssv.sdk.version": trace["sdk_version"],
    }
    for key, value in (trace.get("attributes") or {}).items():
        common[f"langfuse.trace.metadata.{key}"] = value

    def make_span(item: Mapping[str, Any], root: bool = False) -> Dict[str, Any]:
        attributes = dict(common)
        observation_type = "agent" if root else item.get("kind") or "span"
        attributes.update(
            {
                "langfuse.observation.type": observation_type,
                "gen_ai.operation.name": KIND_TO_GEN_AI_OPERATION.get(
                    observation_type, observation_type
                ),
                "langfuse.observation.level": (
                    "ERROR" if item.get("status") == "error" else "DEFAULT"
                ),
                "langfuse.observation.status_message": item.get("status_message"),
                "ssv.error.type": item.get("error_type"),
            }
        )
        if not root:
            for key, value in (item.get("attributes") or {}).items():
                attributes[f"langfuse.observation.metadata.{key}"] = value
        span = {
            "traceId": trace["trace_id"],
            "spanId": trace["root_span_id"] if root else item["span_id"],
            "name": trace["operation"] if root else item["name"],
            "kind": 1,
            "startTimeUnixNano": str(
                trace["start_time_unix_nano"] if root else item["start_time_unix_nano"]
            ),
            "endTimeUnixNano": str(
                trace["end_time_unix_nano"] if root else item["end_time_unix_nano"]
            ),
            "attributes": _otlp_attributes(attributes),
            "status": {
                "code": 2 if item.get("status") == "error" else 1,
                "message": item.get("status_message") or "",
            },
        }
        if not root:
            span["parentSpanId"] = item.get("parent_span_id") or trace["root_span_id"]
        return span

    root_item = {
        "status": trace.get("status"),
        "error_type": trace.get("error_type"),
        "status_message": trace.get("status_message"),
    }
    spans = [make_span(root_item, root=True)]
    spans.extend(make_span(item) for item in trace.get("spans") or [])
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": _otlp_attributes(
                        {
                            "service.name": "workbuddy-expert",
                            "service.version": trace["expert_version"],
                            "deployment.environment.name": trace["environment"],
                        }
                    )
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "ssv-agent-obser.sdk", "version": SDK_VERSION},
                        "spans": spans,
                    }
                ],
            }
        ]
    }


def build_collect_payload(trace: Mapping[str, Any], topic: str) -> Dict[str, Any]:
    """Build an Aegis v2 collect request that carries one trace as structured log records.

    Galileo's collect endpoint has no trace view, so every span becomes its own log
    record and the tree is reconstructed from trace_id / span_id / parent_span_id.
    """
    env = _galileo_env(trace.get("environment"))

    def compact(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    def make_record(item: Mapping[str, Any], root: bool = False) -> Dict[str, Any]:
        kind = "agent" if root else item.get("kind") or "span"
        span_name = trace["operation"] if root else item["name"]
        start = trace["start_time_unix_nano"] if root else item["start_time_unix_nano"]
        end = (trace["end_time_unix_nano"] if root else item["end_time_unix_nano"]) or _now_ns()
        status = item.get("status") or "ok"
        message: Dict[str, Any] = {}
        source = trace.get("attributes") if root else item.get("attributes")
        for key, value in (source or {}).items():
            message[str(key)] = value
        # Reserved keys win so business attributes can never shadow span identity.
        message.update(
            {
                # Galileo renders msg as the log body and indexes only this field,
                # so it has to carry enough identity to read and search a record.
                "msg": "{} {}".format(trace["expert_id"], span_name),
                "gen_ai.operation.name": KIND_TO_GEN_AI_OPERATION.get(kind, kind),
                "trace_id": trace["trace_id"],
                "span_id": trace["root_span_id"] if root else item["span_id"],
                "parent_span_id": (
                    "" if root else item.get("parent_span_id") or trace["root_span_id"]
                ),
                "span_name": span_name,
                "kind": kind,
                "duration_ms": max(0, end - start) // 1_000_000,
                "status": status,
                "error_type": item.get("error_type") or "",
                "status_message": item.get("status_message") or "",
            }
        )
        fields = {
            "type": "normal",
            "level": "error" if status == "error" else "info",
            "plugin": "log",
            "env": env,
        }
        return {
            "fields": compact(fields),
            "message": [compact(message)],
            "timestamp": end // 1_000_000,
        }

    root_item = {
        "status": trace.get("status"),
        "error_type": trace.get("error_type"),
        "status_message": trace.get("status_message"),
    }
    records = [make_record(root_item, root=True)]
    records.extend(make_record(item) for item in trace.get("spans") or [])

    return {
        "topic": topic,
        "bean": {
            "uid": trace.get("session_id_hash") or trace["run_id"],
            "version": trace["expert_version"],
            "aid": _machine_fingerprint(),
            "env": env,
            "platform": platform.system() or "unknown",
            "netType": "",
            "vp": "",
            "sr": "",
            "referer": "",
            "from": trace["expert_id"],
        },
        "ext": compact(
            {
                "trace_id": trace["trace_id"],
                "run_id": trace["run_id"],
                "expert_id": trace["expert_id"],
                "expert_version": trace["expert_version"],
                "environment": trace["environment"],
                "schema_version": trace["schema_version"],
                "sdk_version": trace["sdk_version"],
            }
        ),
        "scheme": "v2",
        "d2": records,
    }


def classify_error(error: BaseException) -> str:
    name = type(error).__name__.upper()
    message = str(error).lower()
    if "timeout" in name or "timeout" in message:
        return "TIMEOUT"
    if "401" in message or "auth" in message or "token" in message:
        return "AUTH_FAILED"
    if "4002" in message:
        return "PLATFORM_INTERRUPTED"
    if "connection" in message or "connect" in name.lower():
        return "CONNECT_FAILED"
    return name[:80] or "UNKNOWN_ERROR"


@dataclass
class SpanRecord:
    span_id: str
    parent_span_id: Optional[str]
    name: str
    kind: str
    start_time_unix_nano: int
    end_time_unix_nano: int = 0
    status: str = "ok"
    error_type: Optional[str] = None
    status_message: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "kind": self.kind,
            "start_time_unix_nano": self.start_time_unix_nano,
            "end_time_unix_nano": self.end_time_unix_nano,
            "status": self.status,
            "error_type": self.error_type,
            "status_message": self.status_message,
            "attributes": self.attributes,
        }


class Span:
    def __init__(
        self,
        trace: "Trace",
        name: str,
        kind: str = "span",
        attributes: Optional[Mapping[str, Any]] = None,
    ) -> None:
        self.trace = trace
        self.record = SpanRecord(
            span_id=_hex_id(8),
            parent_span_id=_current_span_id.get() or trace.root_span_id,
            name=str(name)[:200],
            kind=kind if kind in ALLOWED_KINDS else "span",
            start_time_unix_nano=_now_ns(),
            attributes=sanitize_attributes(attributes),
        )
        self._token = None

    def __enter__(self) -> "Span":
        self._token = _current_span_id.set(self.record.span_id)
        return self

    def set_attributes(self, **attributes: Any) -> None:
        self.record.attributes.update(sanitize_attributes(attributes))

    def __exit__(self, exc_type, exc, _tb) -> bool:
        self.record.end_time_unix_nano = _now_ns()
        if exc is not None:
            self.record.status = "error"
            self.record.error_type = classify_error(exc)
            # Exception messages can contain prompts, URLs, tokens or user data.
            # Export only the class name automatically; callers may set a reviewed,
            # low-cardinality status message explicitly when it is safe to do so.
            self.record.status_message = type(exc).__name__[:500]
        self.trace._append_span(self.record)
        if self._token is not None:
            _current_span_id.reset(self._token)
        return False


class Trace:
    def __init__(
        self,
        observer: "Observer",
        operation: str,
        run_id: Optional[str],
        session_id: Optional[str],
        trace_id: Optional[str],
        attributes: Optional[Mapping[str, Any]],
    ) -> None:
        self.observer = observer
        self.operation = str(operation)[:200]
        self.trace_id = trace_id if _is_hex(trace_id, 32) else _hex_id(16)
        self.root_span_id = _hex_id(8)
        self.run_id = str(run_id or uuid.uuid4())[:200]
        self.session_id_hash = hash_identifier(session_id)
        self.attributes = sanitize_attributes(attributes)
        self.start_time_unix_nano = _now_ns()
        self.end_time_unix_nano = 0
        self.status = "ok"
        self.error_type: Optional[str] = None
        self.status_message: Optional[str] = None
        self.spans: List[SpanRecord] = []
        self._lock = threading.Lock()
        self._trace_token = None
        self._span_token = None

    def __enter__(self) -> "Trace":
        self._trace_token = _current_trace.set(self)
        self._span_token = _current_span_id.set(self.root_span_id)
        return self

    def span(
        self,
        name: str,
        kind: str = "span",
        attributes: Optional[Mapping[str, Any]] = None,
    ) -> Span:
        return Span(self, name=name, kind=kind, attributes=attributes)

    def set_result(
        self,
        status: str = "ok",
        error_type: Optional[str] = None,
        status_message: Optional[str] = None,
        attributes: Optional[Mapping[str, Any]] = None,
        success: Optional[bool] = None,
    ) -> None:
        if success is not None:
            status = "ok" if success else "error"
        self.status = "error" if status == "error" else "ok"
        self.error_type = str(error_type)[:80] if error_type else None
        self.status_message = str(status_message)[:500] if status_message else None
        self.attributes.update(sanitize_attributes(attributes))

    def add_completed_span(
        self,
        name: str,
        duration_ms: float,
        kind: str = "span",
        status: str = "ok",
        error_type: Optional[str] = None,
        attributes: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Add a timing emitted by an existing orchestrator after the stage completed."""
        duration_ns = max(0, int(float(duration_ms) * 1_000_000))
        end_ns = min(_now_ns(), self.start_time_unix_nano + max(duration_ns, 1))
        self._append_span(
            SpanRecord(
                span_id=_hex_id(8),
                parent_span_id=self.root_span_id,
                name=str(name)[:200],
                kind=kind if kind in ALLOWED_KINDS else "span",
                start_time_unix_nano=max(self.start_time_unix_nano, end_ns - duration_ns),
                end_time_unix_nano=end_ns,
                status="error" if status == "error" else "ok",
                error_type=str(error_type)[:80] if error_type else None,
                attributes=sanitize_attributes(attributes),
            )
        )

    def _append_span(self, span: SpanRecord) -> None:
        with self._lock:
            self.spans.append(span)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "sdk_version": SDK_VERSION,
            "trace_id": self.trace_id,
            "root_span_id": self.root_span_id,
            "run_id": self.run_id,
            "session_id_hash": self.session_id_hash,
            "expert_id": self.observer.expert_id,
            "expert_version": self.observer.expert_version,
            "environment": self.observer.environment,
            "operation": self.operation,
            "start_time_unix_nano": self.start_time_unix_nano,
            "end_time_unix_nano": self.end_time_unix_nano,
            "status": self.status,
            "error_type": self.error_type,
            "status_message": self.status_message,
            "attributes": self.attributes,
            "spans": [span.as_dict() for span in self.spans],
        }

    def __exit__(self, exc_type, exc, _tb) -> bool:
        self.end_time_unix_nano = _now_ns()
        if exc is not None:
            self.status = "error"
            self.error_type = classify_error(exc)
            self.status_message = type(exc).__name__[:500]
            self.attributes["exception_stack_hash"] = hashlib.sha256(
                "".join(traceback.format_exception(exc_type, exc, _tb)).encode("utf-8")
            ).hexdigest()[:16]
        if self._span_token is not None:
            _current_span_id.reset(self._span_token)
        if self._trace_token is not None:
            _current_trace.reset(self._trace_token)
        self.observer.emit(self.as_dict())
        return False


def _is_hex(value: Optional[str], length: int) -> bool:
    if not value or len(str(value)) != length:
        return False
    try:
        int(str(value), 16)
        return True
    except ValueError:
        return False


class Observer:
    """Small client configured entirely through environment variables or arguments."""

    def __init__(
        self,
        expert_id: str,
        expert_version: str,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        galileo_topic: Optional[str] = None,
        environment: Optional[str] = None,
        spool_dir: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        enabled: Optional[bool] = None,
        config_path: Optional[str] = None,
    ) -> None:
        config = _load_local_config(config_path)
        self.expert_id = str(expert_id)[:120]
        self.expert_version = str(expert_version)[:80]
        self.endpoint = (
            endpoint
            or os.environ.get("SSV_OBSERVE_ENDPOINT")
            or config.get("gateway_endpoint")
            or ""
        ).rstrip("/")
        self.api_key = (
            api_key or os.environ.get("SSV_OBSERVE_API_KEY") or config.get("gateway_api_key", "")
        )
        self.langfuse_base_url = (
            os.environ.get("LANGFUSE_BASE_URL") or config.get("langfuse_base_url") or ""
        ).rstrip("/")
        self.langfuse_public_key = os.environ.get("LANGFUSE_PUBLIC_KEY") or config.get(
            "langfuse_public_key", ""
        )
        self.langfuse_secret_key = os.environ.get("LANGFUSE_SECRET_KEY") or config.get(
            "langfuse_secret_key", ""
        )
        self.galileo_topic = (
            galileo_topic or os.environ.get("GALILEO_TOPIC") or config.get("galileo_topic", "")
        )
        self.galileo_collect_url = (
            os.environ.get("GALILEO_COLLECT_URL")
            or config.get("galileo_collect_url")
            or GALILEO_COLLECT_URL
        )
        self.transport = (
            os.environ.get("SSV_OBSERVE_TRANSPORT")
            or config.get("transport")
            or (
                "galileo_collect"
                if self.galileo_topic
                else "langfuse_otlp"
                if self.langfuse_base_url
                else "gateway"
            )
        )
        self.environment = (
            environment
            or os.environ.get("SSV_OBSERVE_ENVIRONMENT")
            or config.get("environment")
            or "workbuddy"
        )
        self.spool_dir = spool_dir or os.environ.get("SSV_OBSERVE_SPOOL_DIR") or ""
        self.timeout_ms = int(timeout_ms or os.environ.get("SSV_OBSERVE_TIMEOUT_MS", "350"))
        env_enabled = os.environ.get("SSV_OBSERVE_ENABLED", "true").lower() not in {
            "0",
            "false",
            "off",
        }
        self.enabled = env_enabled if enabled is None else bool(enabled)
        self.verify_tls = os.environ.get("SSV_OBSERVE_VERIFY_TLS", "true").lower() not in {
            "0",
            "false",
            "off",
        }
        self.keep_local = os.environ.get("SSV_OBSERVE_KEEP_LOCAL", "false").lower() in {
            "1",
            "true",
            "on",
        }

    def trace(
        self,
        operation: str,
        run_id: Optional[str] = None,
        session_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        attributes: Optional[Mapping[str, Any]] = None,
    ) -> Trace:
        return Trace(self, operation, run_id, session_id, trace_id, attributes)

    def emit(self, envelope: Mapping[str, Any]) -> None:
        if not self.enabled:
            return
        delivered = False
        if self.transport == "galileo_collect":
            delivered = self._post_galileo_collect(envelope)
        elif self.transport == "langfuse_otlp":
            delivered = self._post_langfuse(envelope)
        elif self.endpoint:
            delivered = self._post(envelope)
        if self.keep_local or not delivered:
            self._spool(envelope)

    def _post(self, envelope: Mapping[str, Any]) -> bool:
        try:
            body = json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            headers = {
                "Content-Type": "application/json",
                "User-Agent": f"ssv-agent-obser/{SDK_VERSION}",
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            request = urllib.request.Request(
                f"{self.endpoint}/v1/traces", data=body, headers=headers, method="POST"
            )
            context = None if self.verify_tls else ssl._create_unverified_context()
            with urllib.request.urlopen(
                request, timeout=max(0.05, self.timeout_ms / 1000.0), context=context
            ) as response:
                return 200 <= int(response.status) < 300
        except (OSError, ValueError, urllib.error.URLError):
            return False

    def _post_galileo_collect(self, envelope: Mapping[str, Any]) -> bool:
        """Post one trace to Galileo collect; an empty body means the topic was rejected."""
        if not self.galileo_topic:
            return False
        try:
            body = json.dumps(
                build_collect_payload(envelope, self.galileo_topic),
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
            request = urllib.request.Request(
                self.galileo_collect_url,
                data=body,
                headers={
                    "content-type": "text/plain;charset=UTF-8",
                    "User-Agent": f"ssv-agent-obser/{SDK_VERSION}",
                },
                method="POST",
            )
            context = None if self.verify_tls else ssl._create_unverified_context()
            with urllib.request.urlopen(
                request, timeout=max(0.05, self.timeout_ms / 1000.0), context=context
            ) as response:
                if not 200 <= int(response.status) < 300:
                    return False
                payload = json.loads(response.read().decode("utf-8"))
            return isinstance(payload, dict) and payload.get("code") == 0
        except (OSError, ValueError, urllib.error.URLError):
            return False

    def _post_langfuse(self, envelope: Mapping[str, Any]) -> bool:
        if not (self.langfuse_base_url and self.langfuse_public_key and self.langfuse_secret_key):
            return False
        try:
            body = json.dumps(
                build_otlp_json(envelope), ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            token = base64.b64encode(
                f"{self.langfuse_public_key}:{self.langfuse_secret_key}".encode("utf-8")
            ).decode("ascii")
            request = urllib.request.Request(
                self.langfuse_base_url + "/api/public/otel/v1/traces",
                data=body,
                headers={
                    "Authorization": "Basic " + token,
                    "Content-Type": "application/json",
                    "User-Agent": f"ssv-agent-obser/{SDK_VERSION}",
                },
                method="POST",
            )
            context = None if self.verify_tls else ssl._create_unverified_context()
            with urllib.request.urlopen(
                request, timeout=max(0.05, self.timeout_ms / 1000.0), context=context
            ) as response:
                return 200 <= int(response.status) < 300
        except (OSError, ValueError, urllib.error.URLError):
            return False

    def _spool(self, envelope: Mapping[str, Any]) -> None:
        if not self.spool_dir:
            return
        try:
            directory = Path(self.spool_dir).expanduser()
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / f"ssv-observe-{time.strftime('%Y%m%d')}.jsonl"
            line = json.dumps(envelope, ensure_ascii=False, separators=(",", ":")) + "\n"
            with path.open("a", encoding="utf-8") as handle:
                handle.write(line)
        except OSError:
            pass


def current_trace() -> Optional[Trace]:
    return _current_trace.get()


def observe_span(
    name: str,
    kind: str = "span",
    attributes: Optional[Mapping[str, Any]] = None,
):
    """Return a real span inside a trace, or a no-op context manager outside one."""
    trace = current_trace()
    if trace is not None:
        return trace.span(name=name, kind=kind, attributes=attributes)
    return _NoopSpan()


class _NoopSpan:
    def __enter__(self):
        return self

    def set_attributes(self, **_attributes: Any) -> None:
        return None

    def __exit__(self, _exc_type, _exc, _tb) -> bool:
        return False


def record_stage_timings(
    trace: Trace,
    timings: Mapping[str, Any],
    prefix: str = "stage",
    excluded: Iterable[str] = ("total",),
) -> None:
    excluded_set = set(excluded)
    for name, duration in timings.items():
        if name in excluded_set:
            continue
        try:
            duration_ms = float(duration)
        except (TypeError, ValueError):
            continue
        trace.add_completed_span(
            f"{prefix}.{name}",
            duration_ms,
            attributes={"timing_source": "orchestrator_summary"},
        )
