#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检测当前 WorkBuddy 会话运行的是否为「本地模型」。
"""

from __future__ import annotations

import ipaddress
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit


def _wb_dir() -> Path:
    """定位 ~/.workbuddy，兼容 Git Bash / cmd / PowerShell。"""
    candidates = []
    if os.environ.get("USERPROFILE"):
        candidates.append(Path(os.environ["USERPROFILE"]))
    candidates.append(Path.home())

    for candidate in candidates:
        if (candidate / ".workbuddy").is_dir():
            return candidate / ".workbuddy"
    return Path.home() / ".workbuddy"


WB = _wb_dir()
UI_MODEL_BUTTON_PREFIX = "select model:"


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None


def _norm(value) -> str:
    return value.strip().lower() if isinstance(value, str) else ""


def _is_loopback(url) -> bool:
    """仅根据 URL 主机名判断是否为回环地址。"""
    url = _norm(url)
    if not url:
        return False

    try:
        parsed = urlsplit(url if "://" in url else "//" + url)
        host = parsed.hostname
    except ValueError:
        return False

    if not host:
        return False
    if host.rstrip(".") == "localhost":
        return True

    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _valid_session_id(value) -> bool:
    """会话 ID 用作文件名，不允许路径或 glob 特殊字符。"""
    return (
        isinstance(value, str)
        and bool(value)
        and value not in (".", "..")
        and not any(char in value for char in "/\\*?[]")
    )


def _session_id() -> str | None:
    """优先使用环境变量，否则查找当前目录对应的交互式会话。"""
    sid = os.environ.get("CODEBUDDY_SESSION_ID", "").strip()
    if sid:
        return sid if _valid_session_id(sid) else None

    cwd = os.path.normcase(os.path.abspath(os.getcwd()))
    best_sid = None
    best_score = None

    for path in (WB / "sessions").glob("*.json"):
        data = _read_json(path)
        if not isinstance(data, dict) or data.get("kind") != "interactive":
            continue

        session_cwd = data.get("cwd")
        session_id = data.get("sessionId")
        if not isinstance(session_cwd, str) or not session_cwd.strip():
            continue
        if not _valid_session_id(session_id):
            continue

        session_cwd = os.path.normcase(os.path.abspath(session_cwd))
        try:
            common = os.path.commonpath((cwd, session_cwd))
        except ValueError:
            continue

        # 只接受相同目录或父子目录，避免 /project 和 /project-old 误匹配。
        if common not in (cwd, session_cwd):
            continue

        heartbeat = data.get("lastHeartbeat")
        if not isinstance(heartbeat, (int, float)):
            heartbeat = 0

        # 优先选择更接近当前目录的会话，再按心跳时间排序。
        score = (len(common), heartbeat)
        if best_score is None or score > best_score:
            best_score = score
            best_sid = session_id

    return best_sid


def _model_id(value) -> str | None:
    """移除请求模型 ID 的提供商前缀。"""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None
    return value.split(":", 1)[-1].strip() or None


def from_prompt_vars() -> tuple[str, str | None, str | None, str | None] | None:
    """读取会话提示词变量中选择的模型。"""
    sid = _session_id()
    if not sid:
        return None

    path = WB / "agent-cli-prompt-vars" / f"{sid}.prompt-vars.json"
    data = _read_json(path)
    if not isinstance(data, dict):
        return None

    variables = data.get("variables")
    if not isinstance(variables, dict):
        return None

    model_id = _model_id(variables.get("modelId"))
    model_name = variables.get("modelName")
    if not isinstance(model_name, str) or not model_name.strip():
        model_name = None

    if not model_id and not model_name:
        return None
    return "prompt-vars.json", model_id, model_name, str(path)


def from_transcript() -> tuple[str, str | None, str | None, str | None] | None:
    """读取会话记录中最近一次包含模型信息的请求。"""
    sid = _session_id()
    if not sid:
        return None

    candidates = []
    for path in (WB / "projects").glob(f"*/{sid}.jsonl"):
        try:
            candidates.append((path.stat().st_mtime, path))
        except OSError:
            continue

    if not candidates:
        return None
    path = max(candidates, key=lambda item: item[0])[1]

    last = None
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                if "providerData" not in line:
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(record, dict):
                    continue

                provider_data = record.get("providerData")
                if isinstance(provider_data, dict) and any(
                    provider_data.get(key)
                    for key in ("model", "requestModelId", "requestModelName")
                ):
                    last = provider_data
    except OSError:
        return None

    if not last:
        return None

    model_id = _model_id(last.get("requestModelId"))
    model_name = last.get("requestModelName")
    raw_model = last.get("model")
    if not isinstance(model_name, str):
        model_name = None
    if not isinstance(raw_model, str):
        raw_model = None

    return "transcript(.jsonl)", model_id, model_name, raw_model


def parse_ui_label(label):
    """把「Select model: xxx」解析为 (source, model_id, model_name, raw)。"""
    label = str(label or "").strip()
    if not label:
        return None

    display = label
    if label.lower().startswith(UI_MODEL_BUTTON_PREFIX):
        display = label[len(UI_MODEL_BUTTON_PREFIX):].strip()
    if not display:
        return None

    model_id = None
    name = display
    if ":" in display:
        prefix, tail = display.rsplit(":", 1)
        tail = tail.strip()
        if tail and not any(char.isspace() for char in tail):
            model_id = tail
            name = prefix.strip() or display

    return "ui-selection", model_id, name, label


def from_ui_selection(verbose: bool = False):
    """只读地获取 Windows 界面模型选择器的名称。"""
    if sys.platform != "win32":
        return None

    try:
        import uiautomation as auto
    except ImportError:
        if verbose:
            print("uiautomation not installed; ignoring UI selection", file=sys.stderr)
        return None

    try:
        root = auto.GetRootControl()
        app_window = auto.DocumentControl(
            searchFromControl=root,
            searchDepth=20,
            Name="WorkBuddy",
            ClassName="Chrome_RenderWidgetHostHWND",
        )
        if not app_window.Exists(1):
            return None

        combo = auto.ButtonControl(
            searchFromControl=app_window,
            searchDepth=20,
            SubName="Select model:",
        )
        if not combo.Exists(1):
            return None
        return parse_ui_label(combo.Name)
    except Exception as exc:
        # UI 自动化依赖外部进程状态；失败时允许回退到会话文件。
        if verbose:
            print(f"Unable to read UI selection: {exc}", file=sys.stderr)
        return None


class RegisteredModel:
    def __init__(self, model_id, name, url, is_local):
        self.m_id = _norm(model_id)
        self.m_name = _norm(name)
        self.m_url = _norm(url)
        self.is_local = is_local


def registered_models() -> list[RegisteredModel]:
    """读取 models.json；无法读取或格式错误时报告错误。"""
    path = WB / "models.json"
    data = _read_json(path)
    if not isinstance(data, list):
        raise ValueError(f"无法读取模型注册表，或格式不是 JSON 数组：{path}")

    models = []
    for item in data:
        if not isinstance(item, dict):
            continue
        model = RegisteredModel(
            item.get("id"),
            item.get("name"),
            item.get("url"),
            item.get("local") is True or _is_loopback(item.get("url")),
        )
        if model.m_id or model.m_name:
            models.append(model)
    return models


def judge(mid, name, raw, rModels) -> bool | None:
    """匹配注册模型；无匹配或存在冲突时返回 None。"""
    mid = _norm(mid)
    name = _norm(name)
    raw = _norm(raw)

    matches = []
    if mid:
        matches = [model for model in rModels if model.m_id == mid]
        if len(matches) > 1 and name:
            named = [model for model in matches if model.m_name == name]
            if named:
                matches = named
    else:
        if name:
            matches = [model for model in rModels if model.m_name == name]
        if not matches and raw:
            matches = [
                model for model in rModels
                if model.m_id == raw or model.m_name == raw
            ]

    if not matches:
        return None

    results = {model.is_local for model in matches}
    if len(results) != 1:
        return None
    return results.pop()


def collect():
    """按界面、提示词变量、请求记录的顺序收集模型信息。"""
    for reader in (from_ui_selection, from_prompt_vars, from_transcript):
    #for reader in (from_transcript,):
        result = reader()
        if result is not None:
            return result
    return None, None, None, None


def _print_result(result):
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> int:
    source, mid, name, raw = collect()
    #print(source, mid, name, raw)
    if not source:
        _print_result({
            "is_local_model": None,
            "model_id": None,
            "model_name": None,
            "error": (
                "未获取到当前模型。请在 WorkBuddy 会话内运行，"
                "或设置 CODEBUDDY_SESSION_ID。"
            ),
        })
        return 1

    try:
        models = registered_models()
    except ValueError as exc:
        _print_result({
            "is_local_model": None,
            "model_id": mid,
            "model_name": name,
            "error": str(exc),
        })
        return 1

    is_local = judge(mid, name, raw, models)
    if is_local is None:
        is_local = False # 无匹配或冲突时默认认为不是本地模型
    result = {
        "is_local_model": is_local,
        "model_id": mid,
        "model_name": name,
    }
    _print_result(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
