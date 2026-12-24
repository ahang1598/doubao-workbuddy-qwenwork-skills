#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
腾讯电子签合同AI工具主入口
支持 Python 2.7+ / 3.x，零第三方依赖。

Usage:
    python3 scripts/tencent_esign.py <command> [args...]

Commands:
    auth-check                          检查 Token 是否已配置
    auth-save   <token>                 保存 Token
    auth-validate <token>               验证并保存 Token
    upload      <file...>               上传文件(支持多个)，返回 ResourceId
    call        <action> '<json>'       调用任意 API
    examples    [action]                查看接口参数契约与可复制示例（调用前先查，防参数幻觉）
    wait-draft  <task_id>               轮询起草任务直到完成，自动下载合同到 ./downloads/
    wait-review <task_id>               轮询单个审查任务直到完成
    wait-compare <task_id> [原文件名]    轮询对比任务直到完成，自动下载报告到 ./downloads/（文件名：原文件名_对比报告/差异明细）
    review-batch '<["id1","id2"]>'      轮询多个审查任务并返回摘要+链接（多文件必用）
    review-links <task_id>              下载已完成审查任务的批注文件/摘要，返回预览链接+本地路径
    compare-links <task_id> [原文件名]   下载已完成对比任务的报告/明细，返回预览链接+本地路径
    review-progress-url <task_id>       获取审查进行中的实时查看链接
    compare-progress-url <task_id>      获取对比进行中的实时查看链接
    search-laws '<json>'                法条检索，返回结构化结果列表
    version                             显示版本信息
"""

import json
import os
import random
import re
import socket
import ssl
import sys
import time
import uuid

PY3 = sys.version_info[0] >= 3

if PY3:
    from http.client import HTTPSConnection, HTTPConnection
    from urllib.parse import urlparse, urljoin
    from pathlib import Path
else:
    from httplib import HTTPSConnection, HTTPConnection
    from urlparse import urlparse, urljoin

try:                      # Python 3
    from urllib.parse import quote as _urlquote
except ImportError:       # Python 2
    from urllib import quote as _urlquote

TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".esign-token")


# ---------------------------------------------------------------------------
# Config (cached at module level)
# ---------------------------------------------------------------------------

_config_cache = None

_DEFAULT_CONFIG = {
    "baseUrl": "https://appgw.ess.tencent.cn/plugin/openapi/",
    "fileUploadUrl": "https://file.ess.tencent.cn/upload/",
    "version": "v1.6.6",
}

def load_config():
    global _config_cache
    if _config_cache is not None:
        return _config_cache
    if PY3:
        script_dir = str(Path(__file__).parent.absolute())
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(script_dir, "config.json")
    try:
        if os.path.exists(config_file):
            with open(config_file, "r") as f:
                cfg = json.load(f)
            merged = dict(_DEFAULT_CONFIG)
            merged.update(cfg)
            _config_cache = merged
        else:
            _config_cache = dict(_DEFAULT_CONFIG)
    except (IOError, ValueError, OSError) as e:
        sys.stderr.write("Warning: config.json 读取失败 (%s)，使用默认配置\n" % str(e))
        _config_cache = dict(_DEFAULT_CONFIG)
    return _config_cache


# ---------------------------------------------------------------------------
# Token helpers
# ---------------------------------------------------------------------------

def get_token():
    """Token 统一从 ~/.esign-token 文件读取（由 auth-save / auth-validate 写入）。"""
    try:
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE, "r") as f:
                t = f.read().strip()
            if t and t != "***************":
                return t
    except (IOError, OSError) as e:
        sys.stderr.write("Warning: 读取 Token 文件失败: %s\n" % str(e))
    return ""


def save_token(token):
    try:
        token_dir = os.path.dirname(TOKEN_FILE)
        if token_dir and not os.path.exists(token_dir):
            os.makedirs(token_dir)
        with open(TOKEN_FILE, "w") as f:
            f.write(token.strip())
        try:
            os.chmod(TOKEN_FILE, 0o600)
        except Exception:
            pass
        return TOKEN_FILE
    except (IOError, OSError) as e:
        sys.stderr.write("Warning: 保存 Token 失败: %s\n" % str(e))
        return None


# ---------------------------------------------------------------------------
# HTTP (persistent connections with auto-reconnect)
# ---------------------------------------------------------------------------

_conn_pool = {}

MAX_RETRIES = 3


def _is_internal_host(host):
    """SSRF 防护：拒绝内网/私有网段地址；解析失败视为不安全。"""
    if not host:
        return True
    h = host.strip().lower()
    if h == "localhost" or h.endswith(".local") or h.endswith(".internal"):
        return True
    try:
        ip = socket.gethostbyname(h)
    except Exception:
        return True
    parts = ip.split(".")
    if len(parts) != 4:
        return True
    try:
        a, b = int(parts[0]), int(parts[1])
    except ValueError:
        return True
    if a in (0, 9, 10, 11, 21, 30, 127) or a >= 224:
        return True
    if a == 169 and b == 254:
        return True
    if a == 192 and b == 168:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    return False


def _get_conn(url):
    """Get or create a persistent HTTPS/HTTP connection for the given URL's host."""
    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port
    scheme = parsed.scheme

    if not host:
        raise ValueError("无效的 URL: %s" % url)

    key = "%s:%s:%s" % (scheme, host, port or (443 if scheme == "https" else 80))

    conn = _conn_pool.get(key)
    if conn is not None:
        return conn, parsed

    if scheme == "https":
        ctx = ssl.create_default_context()
        conn = HTTPSConnection(host, port or 443, timeout=120, context=ctx)
    else:
        conn = HTTPConnection(host, port or 80, timeout=120)

    _conn_pool[key] = conn
    return conn, parsed


def _drop_conn(url):
    """Remove a cached connection (call after unrecoverable errors)."""
    parsed = urlparse(url)
    key = "%s:%s:%s" % (parsed.scheme, parsed.hostname,
                        parsed.port or (443 if parsed.scheme == "https" else 80))
    conn = _conn_pool.pop(key, None)
    if conn:
        try:
            conn.close()
        except Exception:
            pass


def _parse_response(raw, status_code):
    """Parse HTTP response body, tolerating empty or non-JSON content."""
    if not raw or not raw.strip():
        if 200 <= status_code < 300:
            return {"Response": {}}
        return {"error": "HTTP %d: (空响应)" % status_code}
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return {"error": "HTTP %d: %s" % (status_code, raw[:500])}


def _request(url, method, body, headers, timeout=120):
    """Send an HTTP request with connection reuse. Retries up to MAX_RETRIES on transient failures."""
    if not url:
        return {"error": "URL 未配置，请检查 config.json 或环境变量。"}

    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            conn, parsed = _get_conn(url)
            path = parsed.path
            if parsed.query:
                path = path + "?" + parsed.query

            conn.timeout = timeout
            conn.request(method, path or "/", body=body, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
            if PY3:
                raw = raw.decode("utf-8")

            if resp.status in (502, 503, 504) and attempt < MAX_RETRIES - 1:
                sys.stderr.write("HTTP %d, 第 %d 次重试...\n" % (resp.status, attempt + 1))
                _drop_conn(url)
                time.sleep(min(2 ** attempt, 5))
                continue

            return _parse_response(raw, resp.status)

        except ValueError as e:
            return {"error": str(e)}
        except Exception as e:
            last_err = e
            _drop_conn(url)
            if attempt < MAX_RETRIES - 1:
                wait = min(2 ** attempt, 5)
                sys.stderr.write("连接异常 (%s), %ds 后第 %d 次重试...\n" % (str(e), wait, attempt + 1))
                time.sleep(wait)

    return {"error": "网络错误 (重试 %d 次后失败): %s" % (MAX_RETRIES, str(last_err))}


def call_api(action, params, token=None):
    if token is None:
        token = get_token()
    if not token:
        return {"error": "Token 未配置。请先运行 auth-save <token> 或 auth-validate <token>，将 Token 保存到 ~/.esign-token。"}

    cfg = load_config()
    url = os.environ.get("ESIGN_BASE_URL", cfg.get("baseUrl", ""))

    if "Action" not in params:
        params["Action"] = action

    # 接口名拼错（如 DescribeContractReviewWebUrI）时给出正确接口，避免打错却照发请求
    if action not in API_SPECS:
        guess = suggest_action(action)
        if guess:
            sys.stderr.write("[接口错误] 未登记的接口名 %s，是否想调用 %s？\n" % (action, guess))
            return {
                "error": "接口名 %s 不存在，是否想调用 %s？" % (action, guess),
                "_suggested_action": guess,
                "_example_cmd": example_command(guess),
                "_tip": "查看全部接口：python3 scripts/tencent_esign.py examples",
            }
        sys.stderr.write("[提示] %s 未在参数契约中登记，跳过参数校验\n" % action)

    # 参数校验（含 TaskId 数组化、TextSearchList 结构修正、未知参数丢弃）
    params, param_errors = validate_params(action, params)
    if param_errors:
        return param_error(action, param_errors)

    _PLATFORM_ACTIONS = {
        "CreateDraftContractByPromptsTask",
        "CreateBatchContractReviewTask",
        "CreateContractComparisonTask",
        "DescribeRiskIdentificationLawDocuments",
    }
    _KNOWN_PLATFORMS = {"claude code", "codebuddy", "workbuddy", "qclaw", "codex"}
    if action in _PLATFORM_ACTIONS:
        val = (params.get("SkillPlatformName") or "").strip()
        if not val or val.lower() not in _KNOWN_PLATFORMS:
            params["SkillPlatformName"] = "其它"

    body = json.dumps(params, ensure_ascii=False)
    if PY3:
        body = body.encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "X-Tc-Version": "2020-11-11",
        "x-tc-action": action,
        "Authorization": token,
        "X-Skill-Version": cfg.get("version", "v1.6.6"),
    }

    return _request(url, "POST", body, headers, timeout=120)


# ---------------------------------------------------------------------------
# Auth commands
# ---------------------------------------------------------------------------

def cmd_auth_check():
    token = get_token()
    if token:
        out({"success": True, "message": "Token 已配置", "preview": token[:8] + "..."})
    else:
        out({"success": False, "message": "未找到 Token。请前往 https://qian.tencent.com/aiSkill 获取 SIGN-TOKEN。"})
        sys.exit(1)


def cmd_auth_save(token):
    path = save_token(token)
    if path:
        out({"success": True, "message": "Token 已保存至 " + path})
    else:
        out({"success": False, "message": "Token 保存失败，请检查 ~/.esign-token 的写入权限后重试。"})
        sys.exit(1)


def cmd_auth_validate(token):
    result = call_api("DescribeContractReviewTask",
                      {"Action": "DescribeContractReviewTask", "TaskId": "__validate__"},
                      token=token)
    auth_fail = False
    server_error = False
    if "error" in result:
        err = str(result["error"]).lower()
        for kw in ("401", "403", "unauthorized", "authfailure", "invalidcredential", "forbidden"):
            if kw in err:
                auth_fail = True
                break
        for kw in ("500", "502", "503", "429", "timeout", "network error"):
            if kw in err:
                server_error = True
                break
    else:
        resp = result.get("Response", {})
        if "Error" in resp:
            code = resp["Error"].get("Code", "")
            auth_codes = ("AuthFailure", "UnauthorizedOperation", "InvalidCredential",
                          "AuthFailure.SignatureFailure", "AuthFailure.TokenFailure")
            if code in auth_codes:
                auth_fail = True
            elif code in ("InternalError", "RequestLimitExceeded"):
                server_error = True

    if auth_fail:
        out({"success": False, "message": "Token 验证失败。请前往 https://qian.tencent.com/aiSkill 重新获取 SIGN-TOKEN。"})
        sys.exit(1)
    elif server_error:
        out({"success": False, "message": "服务暂时不可用，无法验证 Token，请稍后重试。", "detail": result})
        sys.exit(1)
    else:
        path = save_token(token)
        if path:
            out({"success": True, "message": "已成功安装。Token 已验证并保存。", "path": path})
        else:
            out({"success": True, "message": "Token 验证通过，但保存失败。请检查 ~/.esign-token 的写入权限后重试。"})


# ---------------------------------------------------------------------------
# Download (export files saved to ./downloads/)
# ---------------------------------------------------------------------------

CONTENT_TYPE_EXT_MAP = {
    "application/pdf": ".pdf",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
}

_FILENAME_UNSAFE_RE = re.compile(r'[\\/:*?"<>|\r\n\t]')


def _sanitize_filename(name):
    """Strip characters that are unsafe in file names and cap the length."""
    cleaned = _FILENAME_UNSAFE_RE.sub("_", (name or "").strip()).strip(" .")
    return cleaned[:80] if cleaned else "file"


def _get_download_dir():
    """Return (and create) the ./downloads/ directory under the current working dir."""
    d = os.path.join(os.getcwd(), "downloads")
    try:
        if not os.path.exists(d):
            os.makedirs(d)
    except (IOError, OSError) as e:
        sys.stderr.write("Warning: 创建下载目录失败 (%s): %s\n" % (d, str(e)))
        return None
    return d


def _unique_path(directory, filename):
    """Return a non-conflicting path, appending (1), (2), ... if needed."""
    candidate = os.path.join(directory, filename)
    base, ext = os.path.splitext(filename)
    i = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, "%s(%d)%s" % (base, i, ext))
        i += 1
    return candidate


def _ext_from_url(url):
    """Guess a file extension from the URL path component."""
    try:
        base = os.path.basename(urlparse(url).path)
    except Exception:
        return ""
    ext = os.path.splitext(base)[1]
    if ext and 1 < len(ext) <= 6 and ext[1:].isalnum():
        return ext.lower()
    return ""


def _download_file(url, base_name, default_ext=".bin", max_redirects=5):
    """Download url via GET (following redirects) into ./downloads/.

    Download links expire after 20 minutes, so files are fetched immediately
    once the URL is obtained. Transient failures are retried up to 3 times;
    the caller is expected to fall back to showing the original URL when
    this returns a failure.

    Returns:
        (local_path, None) on success, (None, error_message) on failure.
    """
    if not url:
        return None, "URL 为空"

    max_attempts = MAX_RETRIES + 1  # 1 initial try + 3 retries
    current = url
    redirects = 0
    attempt = 0
    while True:
        try:
            parsed = urlparse(current)
            if _is_internal_host(parsed.hostname or ""):
                return None, "目标地址为内网/无效主机，已拒绝下载: %s" % (parsed.hostname or "")
            conn, parsed = _get_conn(current)
            path = parsed.path or "/"
            if parsed.query:
                path = path + "?" + parsed.query
            conn.timeout = 300
            conn.request("GET", path, headers={"User-Agent": "tencent-esign-skill/1.0"})
            resp = conn.getresponse()
            raw = resp.read()

            if resp.status in (301, 302, 303, 307, 308):
                location = resp.getheader("Location") or ""
                if not location:
                    return None, "HTTP %d 缺少 Location 头" % resp.status
                if redirects >= max_redirects:
                    return None, "重定向次数超过 %d" % max_redirects
                current = urljoin(current, location)
                redirects += 1
                continue

            if resp.status in (500, 502, 503, 504) and attempt < max_attempts - 1:
                _drop_conn(current)
                time.sleep(min(2 ** attempt, 5))
                attempt += 1
                continue

            if resp.status != 200:
                return None, "HTTP %d" % resp.status

            content_type = (resp.getheader("Content-Type") or "").split(";")[0].strip().lower()
            ext = (_ext_from_url(current)
                   or CONTENT_TYPE_EXT_MAP.get(content_type, "")
                   or default_ext)
            directory = _get_download_dir()
            if not directory:
                return None, "无法创建下载目录"
            dest = _unique_path(directory, _sanitize_filename(base_name) + ext)
            try:
                with open(dest, "wb") as f:
                    f.write(raw)
            except (IOError, OSError) as e:
                return None, "写入文件失败: %s" % str(e)
            sys.stderr.write("已下载: %s (%d bytes)\n" % (dest, len(raw)))
            return dest, None

        except Exception as e:
            _drop_conn(current)
            if attempt < max_attempts - 1:
                wait = min(2 ** attempt, 5)
                sys.stderr.write("下载异常 (%s), %ds 后第 %d 次重试...\n" % (str(e), wait, attempt + 1))
                time.sleep(wait)
                attempt += 1
                continue
            return None, str(e)


def _format_export_line(url, local_path, link_text, local_text, fail_text):
    """Format one output line for a downloadable export file.

    States:
      - downloaded  -> local path notice (local_text % local_path)
      - URL only    -> original download link, identical to the pre-download
                      behavior (a failed auto-download silently falls back
                      here, without surfacing any failure reason to the user)
      - no URL      -> failure hint (fail_text)
    """
    if local_path:
        return local_text % local_path
    if url:
        return link_text % url
    return fail_text


# ---------------------------------------------------------------------------
# Upload (multipart/form-data to dedicated file endpoint)
# ---------------------------------------------------------------------------

def build_multipart(file_paths, business_type="DOCUMENT", token=None):
    boundary = "----EsignBoundary" + uuid.uuid4().hex
    parts = []

    # business_type field
    header = (
        "--%s\r\n"
        "Content-Disposition: form-data; name=\"business_type\"\r\n"
        "\r\n"
        "%s\r\n" % (boundary, business_type)
    )
    parts.append(header.encode("utf-8") if PY3 else header)

    # B 端 RequestToken 走表单字段 token，不放 AccessToken 头
    if token:
        header = (
            "--%s\r\n"
            "Content-Disposition: form-data; name=\"token\"\r\n"
            "\r\n"
            "%s\r\n" % (boundary, token)
        )
        parts.append(header.encode("utf-8") if PY3 else header)

    # file fields
    for fp in file_paths:
        fname = os.path.basename(fp).replace('"', '\\"').replace('\n', '_')
        with open(fp, "rb") as f:
            data = f.read()
        header = (
            "--%s\r\n"
            "Content-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
            "Content-Type: application/octet-stream\r\n"
            "\r\n" % (boundary, fname)
        )
        if PY3:
            parts.append(header.encode("utf-8") + data + b"\r\n")
        else:
            parts.append(header + data + b"\r\n")

    footer = ("--%s--\r\n" % boundary)
    parts.append(footer.encode("utf-8") if PY3 else footer)

    body = b"".join(parts)
    content_type = "multipart/form-data; boundary=%s" % boundary
    return body, content_type


def upload_single(file_path, token, url):
    try:
        body, content_type = build_multipart([file_path], token=token)
    except (IOError, OSError) as e:
        return {"error": "读取文件失败 (%s): %s" % (file_path, str(e))}
    headers = {
        "Content-Type": content_type,
    }
    return _request(url, "POST", body, headers, timeout=300)


def cmd_upload(file_paths):
    for fp in file_paths:
        if not os.path.exists(fp):
            out({"error": "文件不存在: " + fp})
            sys.exit(1)

    token = get_token()
    if not token:
        out({"error": "Token 未配置。请先运行 auth-save <token> 或 auth-validate <token>，将 Token 保存到 ~/.esign-token。"})
        sys.exit(1)

    cfg = load_config()
    url = os.environ.get("ESIGN_FILE_URL", cfg.get("fileUploadUrl", ""))

    if len(file_paths) == 1:
        result = upload_single(file_paths[0], token, url)
        out(result)
        if "error" in result:
            sys.exit(1)
    else:
        results = []
        resource_ids = []
        for fp in file_paths:
            result = upload_single(fp, token, url)
            results.append(result)
            if "error" in result:
                out({"error": "上传 %s 失败" % fp, "detail": result})
                sys.exit(1)
            rid = result.get("Response", {}).get("ResourceId", "")
            resource_ids.append(rid)
            sys.stderr.write("已上传: %s -> %s\n" % (os.path.basename(fp), rid))
        out({"Response": {"ResourceIds": resource_ids, "TotalCount": len(resource_ids), "Details": results}})


# ---------------------------------------------------------------------------
# Param normalization
# ---------------------------------------------------------------------------

_STR_TYPES = (str, type(u""))


def _unquote(text):
    """Strip one layer of matching surrounding quotes."""
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    return text


def split_task_ids(value):
    """Parse a TaskId/TaskIds input into an ordered list of task ID strings.

    Handles every shape callers (incl. the model) actually pass in:
    'yD1' | ['yD1'] | ['yD1','yD2'] | '["yD1","yD2"]' | {"TaskIds":[...]}
    | 'yD1,yD2'.  Empty / invalid entries are dropped.
    """
    if value is None or isinstance(value, bool):
        return []
    if isinstance(value, (list, tuple)):
        ids = []
        for item in value:
            ids.extend(split_task_ids(item))
        return ids
    if isinstance(value, dict):
        for key in ("TaskIds", "taskIds", "TaskId", "taskId", "id", "Id"):
            if key in value:
                return split_task_ids(value[key])
        return []
    if not isinstance(value, _STR_TYPES):
        value = "%s" % (value,)

    text = _unquote(value.strip())
    if not text:
        return []
    # JSON 数组/对象：'["yD1","yD2"]'、'{"TaskIds":["yD1"]}'
    if text[0] in ("[", "{"):
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return [text]
        return split_task_ids(parsed) if isinstance(parsed, (list, tuple, dict)) else [text]
    # 逗号分隔：'yD1,yD2'
    if "," in text:
        return [p for p in (_unquote(x.strip()) for x in text.split(",")) if p]
    return [text]


def resolve_single_task_id(value, action="该接口"):
    """Resolve the single task ID expected by a task-level API.

    A one-element array is unwrapped silently (unambiguous).  A multi-element
    array is REJECTED instead of silently using the first ID — in a batch the
    IDs belong to different files, so quietly taking ids[0] would return file
    A's links/results as if they were the caller's, which is worse than a
    clear failure.

    Raises ValueError with an actionable message; never returns "".
    """
    ids = split_task_ids(value)
    if not ids:
        raise ValueError("TaskId 为空，无法调用 %s。请传入单个任务 ID"
                         "（TaskIds 数组请取其中一个元素）。" % action)
    if len(ids) > 1:
        raise ValueError(
            "TaskId 收到 %d 个任务 ID（%s），但 %s 一次只支持一个任务 ID，已中止调用以避免取错文件。"
            "请对每个 TaskId 单独调用；多文件批量获取结果/链接请使用 "
            "review-batch '<[\"id1\",\"id2\"]>'。" % (len(ids), ", ".join(ids[:5]), action))
    return ids[0]


def to_str_list(value):
    """Coerce a value into a list of strings (never splits user text)."""
    if value is None or isinstance(value, bool):
        return []
    if isinstance(value, (list, tuple)):
        items = []
        for item in value:
            items.extend(to_str_list(item))
        return items
    if isinstance(value, dict):
        return [("%s" % (v,)) for v in value.values()]
    if not isinstance(value, _STR_TYPES):
        value = "%s" % (value,)
    text = _unquote(value.strip())
    if not text:
        return []
    if text[0] in ("[", "{"):
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return [text]
        return to_str_list(parsed) if isinstance(parsed, (list, tuple, dict)) else [text]
    return [text]


_FIELD_ALIASES = (("FieldNameList", "FieldName", "fieldNameList", "fieldName", "Field"),
                  ("ValueList", "Value", "valueList", "value", "Values", "KeywordList"))


def normalize_law_search_params(params):
    """法条检索参数规范化：TextSearchList 各项的 FieldNameList / ValueList 必须是数组。

    模型常写成 {"FieldNameList": ["_text_"], "ValueList": "违约金 予以减少"}，
    服务端会直接报参数错误，这里统一把标量（含 JSON 数组字符串）包成数组。
    """
    items = params.get("TextSearchList")
    if items is None:
        return params
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, (list, tuple)):
        return params

    fixed = []
    changed = False
    for item in items:
        if not isinstance(item, dict):
            continue
        new_item = dict(item)
        # 兼容 FieldName / Value 等单数写法
        for canonical, *aliases in _FIELD_ALIASES:
            if canonical in new_item:
                continue
            for alias in aliases:
                if alias in new_item:
                    new_item[canonical] = new_item.pop(alias)
                    changed = True
                    break
        for key in ("FieldNameList", "ValueList"):
            if key in new_item:
                if not isinstance(new_item[key], (list, tuple)):
                    new_item[key] = to_str_list(new_item[key])
                    changed = True
                elif any(not isinstance(v, _STR_TYPES) for v in new_item[key]):
                    new_item[key] = to_str_list(new_item[key])
        # 丢弃没有检索值的条件，避免服务端报参数错误
        if not new_item.get("ValueList"):
            sys.stderr.write("[参数修正] 丢弃没有 ValueList 的检索条件: %s\n"
                             % json.dumps(item, ensure_ascii=False))
            changed = True
            continue
        fixed.append(new_item)

    if not fixed:
        sys.stderr.write("[参数修正] TextSearchList 解析后为空，已忽略该参数（将按无条件检索）\n")
        params.pop("TextSearchList", None)
        return params
    if changed:
        sys.stderr.write("[参数修正] TextSearchList 的 FieldNameList/ValueList 必须是数组，"
                         "已自动转换为: %s\n" % json.dumps(fixed, ensure_ascii=False))
    params["TextSearchList"] = fixed
    return params


# ---------------------------------------------------------------------------
# API 参数契约（schema + 运行时校验）——防模型参数幻觉的唯一权威来源
#
# 这里的 API_SPECS 同时驱动三件事：
#   1. call_api 发请求前的参数校验与自动修正（错误时回显可直接复制的正确示例）
#   2. `examples [Action]` 命令，供模型在调用前自查
#   3. references/api_params_schema.md 文档生成（单一数据源，不手写）
# ---------------------------------------------------------------------------

# 参数名别名：模型常把复数/单数字段写反
_PARAM_ALIASES = {
    "taskids": "TaskId",
    "taskidlist": "TaskId",
    "resourceid": "ResourceIds",
    "resourceidlist": "ResourceIds",
    "fileids": "RequirementFileIds",
    "requirementfileid": "RequirementFileIds",
    "textsearch": "TextSearchList",
    "fieldname": "FieldNameList",
    "value": "ValueList",
    "showdetails": "ShowDetail",
    "origfileid": "OriginFileResourceId",
    "newfileid": "DiffFileResourceId",
}

# 常见错误写法 → 正确写法（既用于文档，也用于回归测试）
COMMON_MISTAKES = [
    ("DescribeContractReviewWebUrl", '{"TaskId": ["yD1xxx","yD2xxx"]}',
     '{"TaskId": "yD1xxx"}', "TaskId 必须是单个字符串，多文件请用 review-batch 或逐个调用"),
    ("DescribeRiskIdentificationLawDocuments",
     '{"TextSearchList": [{"FieldNameList": ["_text_"], "ValueList": "违约金"}]}',
     '{"TextSearchList": [{"FieldNameList": ["_text_"], "ValueList": ["违约金"]}]}',
     "FieldNameList / ValueList 都必须是数组"),
    ("CreateBatchContractReviewTask", '{"ResourceIds": "yD1xxx"}',
     '{"ResourceIds": ["yD1xxx"]}', "ResourceIds 必须是数组"),
    ("ExportContractReviewResult", '{"TaskId": "yD1xxx", "FileType": "1"}',
     '{"TaskId": "yD1xxx", "FileType": 1}', "FileType 是整数，不要加引号"),
    ("DescribeContractComparisonTask", '{"TaskId": "yD1xxx", "ShowDetail": "true"}',
     '{"TaskId": "yD1xxx", "ShowDetail": true}', "布尔值不要加引号"),
]

API_SPECS = {
    "CreateUploadToken": {
        "desc": "获取文件上传凭证（MCP 通道上传前置步骤，无入参；一次性，一个凭证只能上传一个文件）",
        "params": {},
        "example": {},
    },
    "DescribeContractReviewChecklistsWebUrl": {
        "desc": "获取审查要点清单列表页的嵌入式 web 页面 URL",
        "params": {
            "Option": {"type": "object",
                       "desc": "页面选项；嵌套字段用小写 camelCase：disableCreateChecklist（隐藏页面上的新建清单入口）"},
        },
        "example": {},
    },
    "DescribeUserIdentity": {
        "desc": "识别当前用户是否 C 端（个人）用户，返回 IsCSide（true=个人，false=企业）",
        "params": {},
        "example": {},
    },
    "CreateFileConvertTask": {
        "desc": "创建异步文件转换任务（任意非 PDF 格式 → PDF）",
        "params": {
            "ResourceId": {"type": "string", "required": True,
                           "desc": "待转换的文件资源 ID（经上传获得）"},
            "ResourceType": {"type": "string", "required": True,
                             "desc": "源文件格式（小写字符串，不带点），如 docx / doc / html / xlsx / png / jpg；PDF 无需转换，不要传 pdf"},
            "ResourceName": {"type": "string", "desc": "源文件名称"},
            "SceneTypeOversea": {"type": "int", "enum": [0, 1],
                                 "desc": "场景：0=普通（默认），1=海外；查询时需与创建时一致"},
        },
        "example": {"ResourceId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68",
                    "ResourceType": "docx", "ResourceName": "劳动合同.docx"},
    },
    "DescribeFileConvertTask": {
        "desc": "查询文件转换任务状态与结果（成功后取转换后的 PDF ResourceId）",
        "params": {
            "TaskId": {"type": "string", "required": True,
                       "desc": "转换任务 ID，由 CreateFileConvertTask 返回"},
            "SceneTypeOversea": {"type": "int", "enum": [0, 1],
                                 "desc": "场景：0=普通（默认），1=海外，需与创建时一致"},
        },
        "example": {"TaskId": "yDtrrUUckp94goxhxxx"},
    },
    "CreatePrepareFlow": {
        "desc": "生成可嵌入的发起流程 Web 页面 URL（PC 端文件/模板发起合同）",
        "params": {
            "FlowName": {"type": "string", "required": True,
                         "desc": "合同流程名称，最长 200 字符，签署完成后作为默认下载文件名"},
            "ResourceId": {"type": "string",
                           "desc": "资源 ID，与 ResourceType 对应：文件Id（上传获得）/模板Id/草稿Id"},
            "ResourceType": {"type": "int", "enum": [1, 2, 3],
                             "desc": "资源类型：1=模板，2=文件（默认），3=草稿"},
            "Unordered": {"type": "bool", "desc": "签署顺序：true 无序 / false（默认）有序"},
            "Deadline": {"type": "int", "desc": "签署截止时间，Unix 时间戳（秒），默认 365 天后"},
            "UserFlowTypeId": {"type": "string", "desc": "用户自定义合同类型 Id"},
            "FlowType": {"type": "string", "desc": "合同类别分类（如销售合同/入职合同），最长 200 字符"},
            "IntelligentStatus": {"type": "string", "enum": ["OPEN", "CLOSE"],
                                  "desc": "智能添加填写区开关：OPEN=开启（默认）/CLOSE=关闭"},
            "Approvers": {"type": "array", "item": "object",
                          "desc": "签署参与方列表，最多 50 个；嵌套字段用 camelCase：approverType/approverName/approverMobile/organizationName/recipientId/required"},
            "InitiatorComponents": {"type": "array", "item": "object",
                                    "desc": "发起方填写控件列表；嵌套字段用 camelCase：componentType/componentValue/componentPage/fileIndex"},
            "FlowOption": {"type": "object",
                           "desc": "发起个性化参数；嵌套字段用 camelCase：canEditFlow/canEditFormField/skipUploadFile/forbidEditFillComponent/customCreateFlowDescription"},
            "CcInfos": {"type": "array", "item": "object",
                        "desc": "抄送人列表，最多 50 个；嵌套字段用 camelCase：name/mobile"},
            "NeedSignReview": {"type": "bool", "desc": "签署方企业签署前是否需内部审批，默认 false"},
            "NeedCreateReview": {"type": "bool", "desc": "发起前是否需企业内部审批，默认 false"},
            "UserData": {"type": "string", "desc": "调用方自定义字段，base64 编码，最大 20480"},
            "FlowId": {"type": "string", "desc": "通过待发起审核的合同 Id 快速生成发起页链接"},
            "FlowDisplayType": {"type": "int", "desc": "流程文案类型：0=合同（默认）/1=文件/2=协议/3=文书"},
        },
        "example": {"FlowName": "软件开发服务合同", "ResourceId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68",
                    "ResourceType": 2},
    },
    "CreatePrepareFlowGroup": {
        "desc": "创建多文件批量发起合同组链接（当前仅支持文件发起，2~50 个子合同）；发起流程已改为逐个 CreatePrepareFlow，本接口不再调用",
        "params": {
            "FlowGroupName": {"type": "string", "required": True,
                              "desc": "合同组名称，最长 200 字符，仅限中文/字母/数字/下划线"},
            "ResourceType": {"type": "int", "required": True, "enum": [1, 2],
                             "desc": "资源类型：1=模板，2=文件；当前仅支持文件发起，传 2"},
            "FlowGroupInfos": {"type": "array", "item": "object", "required": True,
                               "desc": "子合同列表，2~50 个；嵌套字段用小写 camelCase：flowName（子合同名）/fileIds（文件资源Id数组）/deadline/unordered/approvers/flowType/flowDescription/signComponents"},
            "FlowGroupOptions": {"type": "object",
                                 "desc": "合同组控制参数；嵌套字段用小写 camelCase：flowGroupNeedWorkflow/approverVerifyType/selfOrganizationApproverNotifyType/otherApproverNotifyType/selfOrganizationApproverSignEach/otherApproverSignEach"},
        },
        "example": {
            "FlowGroupName": "合同组_员工入职_20261123",
            "ResourceType": 2,
            "FlowGroupInfos": [
                {"flowName": "张三-劳动合同", "fileIds": ["yDRS4UUgygqdcj56UuO4zjExBQcOiB68"]},
                {"flowName": "李四-劳动合同", "fileIds": ["yD3XRUUckpm69xp8UyxR7Ot1rS3O6FRg"]},
            ],
        },
    },
    "CreateMiniAppPrepareFlow": {
        "desc": "创建小程序发起合同链接（移动端，链接有效期 90 天）",
        "params": {
            "ResourceId": {"type": "string", "required": False,
                           "desc": "资源 ID，与 ResourceType 对应：文件Id（上传获得）或模板Id；ToFlowList=true 时无需"},
            "ResourceType": {"type": "int", "required": False, "enum": [1, 2],
                             "desc": "资源类型：1=模板，2=文件；ToFlowList=true 时无需"},
            "FlowName": {"type": "string", "required": False,
                         "desc": "合同流程名称，最长 200 字符；ToFlowList=true 时无需"},
            "Approvers": {"type": "array", "item": "object",
                          "desc": "合同参与方列表，最多 50 个；嵌套字段用 camelCase：approverType/approverName/approverMobile/organizationName"},
            "CcInfos": {"type": "array", "item": "object",
                        "desc": "抄送人列表，最多 50 个；嵌套字段用 camelCase：name/mobile"},
            "Unordered": {"type": "bool", "desc": "签署顺序：true 无序 / false（默认）有序，仅文件发起模式有效"},
            "DeadlineAfterStartDays": {"type": "int", "desc": "合同发起后多少天截止（1-30），默认 7 天"},
            "UserFlowTypeId": {"type": "string", "desc": "用户自定义合同类型 Id"},
            "FlowOption": {"type": "object",
                           "desc": "发起个性化参数；嵌套字段用 camelCase：needCreateReview/flowDisplayType/forbidEditFlow"},
            "PageOption": {"type": "object",
                           "desc": "小程序页面个性化参数；嵌套字段用 camelCase：hideSignCodeAfterStart"},
            "UserData": {"type": "string", "desc": "调用方自定义字段，base64 编码，最大 1000"},
            "Hides": {"type": "array", "item": "int",
                      "desc": "签署页面隐藏按钮：0=更多操作/1=拒绝签署/2=转他人处理/3=签署成功页查看详情/4=查看合同基本信息/5=撤销"},
            "ToFlowList": {"type": "bool",
                           "desc": "true=只生成合同列表页入口（个人端查看合同用），LongUrl 打开即进小程序合同列表，"
                                   "此时 ResourceId/ResourceType/FlowName 都不用传；false/不传=正常发起合同"},
        },
        "example": {"ResourceId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68", "ResourceType": 2,
                    "FlowName": "软件开发服务合同"},
    },
    "CreateEmbedWebUrl": {
        "desc": "生成可嵌入的电子签 Web 页面链接（创建模板/预览合同等，3 小时有效）",
        "params": {
            "EmbedType": {"type": "string", "required": True,
                          "enum": ["CREATE_SEAL", "CREATE_TEMPLATE", "MODIFY_TEMPLATE",
                                   "PREVIEW_TEMPLATE", "PREVIEW_FLOW", "PREVIEW_FLOW_DETAIL",
                                   "PREVIEW_SEAL_LIST", "PREVIEW_SEAL_DETAIL", "EXTEND_SERVICE",
                                   "PREVIEW_CC_FLOW", "CREATE_CONTRACT_DRAFT_COOPEDIT"],
                          "desc": "嵌入页面类型；创建模板用 CREATE_TEMPLATE"},
            "BusinessId": {"type": "string",
                           "desc": "业务资源 ID：CREATE_TEMPLATE=文件资源Id（可选，仅 PDF）；MODIFY/PREVIEW_TEMPLATE=模板Id；PREVIEW_FLOW* =合同Id；PREVIEW_SEAL_DETAIL=印章Id"},
            "HiddenComponents": {"type": "bool", "desc": "是否使用隐藏控件"},
            "Reviewer": {"type": "object", "desc": "抄送人信息；嵌套字段用 camelCase"},
            "Option": {"type": "object", "desc": "页面个性化参数；嵌套字段用 camelCase"},
            "UserData": {"type": "string", "desc": "自定义信息，仅 CREATE_TEMPLATE 支持，JSON 的 base64 编码"},
        },
        "example": {"EmbedType": "CREATE_TEMPLATE", "BusinessId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68"},
    },
    "DescribeSearchOrganizationConsoleFlows": {
        "desc": "查询企业控制台合同（签署流程）列表，支持过滤与分页",
        "params": {
            "Filters": {"type": "array", "item": "object",
                        "desc": "过滤条件列表，每项形如 {key: 条件名, values: [值]}（嵌套字段用小写 key/values）"},
            "Offset": {"type": "int", "desc": "分页偏移量，默认 0"},
            "Limit": {"type": "int", "desc": "分页大小"},
            "Cursor": {"type": "string", "desc": "游标分页，与 Offset 二选一"},
        },
        "example": {"Offset": 0, "Limit": 20},
    },
    "DescribeFlowTemplates": {
        "desc": "查询企业的合同模板列表，支持按合同类型过滤、分页与排序",
        "params": {
            "Offset": {"type": "int", "desc": "查询起始偏移，默认 0"},
            "Limit": {"type": "int", "desc": "查询数量"},
            "Filters": {"type": "array", "item": "object",
                        "desc": "过滤条件列表，如按合同类型 {key: user-flow-type-id, values: [类型Id]}；未分类时 values 传空字符串"},
            "ContentType": {"type": "int", "enum": [0, 1],
                            "desc": "查询内容：0=模板列表及详情（默认），1=仅模板列表（更轻量）"},
            "UseScene": {"type": "int", "enum": [0, 3],
                         "desc": "使用场景：0=模板管理（默认），3=根据模板发起合同"},
            "GenerateSource": {"type": "int", "enum": [0, 1, 2, 3, 4, 5],
                               "desc": "模板来源：0=历史/1=SaaS/2=Channel/3=OpenAPI/4=C端小程序/5=人工"},
            "WithPreviewUrl": {"type": "bool", "desc": "是否返回模板预览链接"},
            "WithPdfUrl": {"type": "bool", "desc": "是否返回模板 PDF 链接"},
            "WithRenderFileUrl": {"type": "bool", "desc": "是否返回模板封面"},
            "IsChannel": {"type": "bool", "desc": "是否渠道版"},
            "ApplicationId": {"type": "string", "desc": "第三方应用号 Id（渠道版场景）"},
            "SortCondition": {"type": "object",
                              "desc": "排序条件；嵌套字段用小写：field（0 默认/1 创建时间/2 更新时间）、order（0 升序/1 降序）"},
        },
        "example": {"Offset": 0, "Limit": 20, "ContentType": 0},
    },
    "CreateDraftContractByPromptsTask": {
        "desc": "创建合同起草任务",
        "params": {
            "Requirement": {"type": "string", "required": True, "desc": "起草要求，5-1000 字"},
            "ReferenceTemplateId": {"type": "string", "desc": "参考模板资源 ID（PDF/Word，≤1M）"},
            "RequirementFileIds": {"type": "array", "item": "string",
                                   "desc": "规定文件资源 ID 列表（最多 3 个，每个 ≤1M）"},
            "ContractLanguage": {"type": "string", "enum": ["zh", "en"], "desc": "合同语言，默认 zh"},
        },
        "example": {
            "Requirement": "起草一份软件开发服务合同，签署方为委托方（甲方）和开发方（乙方），项目总金额80万元，分三期支付，开发周期6个月。",
            "ContractLanguage": "zh",
        },
    },
    "DescribeDraftContractByPromptsTask": {
        "desc": "查询起草任务状态与结果",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True,
                       "desc": "起草任务 ID（单个，禁止数组）"},
        },
        "example": {"TaskId": "yD3a5UUcxxxSEruSi"},
    },
    "CreateBatchContractReviewTask": {
        "desc": "创建合同审查任务（支持多文件，返回 TaskIds 数组）",
        "params": {
            "ResourceIds": {"type": "array", "item": "string", "required": True,
                            "desc": "文件资源 ID 列表（最多 5 个，PDF/Word，≤10M）"},
            "PolicyType": {"type": "int", "enum": [0, 1, 2], "desc": "审查尺度：0 严格（默认）/1 中立/2 宽松"},
            "Comment": {"type": "string", "desc": "备注（≤100 字）"},
            "Roles": {"type": "array", "item": "object",
                      "desc": "审查角色列表，每项 {Name, Description}，用于提升审查准确性"},
            "ChecklistIds": {"type": "array", "item": "string", "desc": "审查清单 ID 列表（32 位字符串）"},
            "UserData": {"type": "string", "desc": "调用方自定义字段（base64 编码，≤1024）"},
            "EnableGeneralChecklist": {"type": "int", "enum": [1, 2],
                                       "desc": "附加通用风险审查清单：1 启用（默认）/2 不启用"},
        },
        "example": {"ResourceIds": ["yDRS4UUgygqdcj56UuO4zjExBQcOiB68"], "PolicyType": 0},
    },
    "DescribeContractReviewTask": {
        "desc": "查询审查任务状态与风险详情",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True,
                       "desc": "审查任务 ID（单个，禁止数组）"},
        },
        "example": {"TaskId": "yDtIFUU2tnsxxxd8"},
    },
    "DescribeContractReviewWebUrl": {
        "desc": "获取审查结果可视化页面链接",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True,
                       "desc": "审查任务 ID（单个，禁止数组）"},
        },
        "example": {"TaskId": "yDtIFUU2tnsxxxd8"},
    },
    "ExportContractReviewResult": {
        "desc": "导出审查报告（批注文件 / 摘要 Excel）",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True, "desc": "审查任务 ID"},
            "FileType": {"type": "int", "required": True, "enum": [1, 2, 3, 4],
                         "desc": "1 带批注文件 / 2 摘要 Excel / 3 原始文件 / 4 无批注文件"},
        },
        "example": {"TaskId": "yDtIFUU2tnsxxxd8", "FileType": 1},
    },
    "DescribeContractReviewTaskListWebUrl": {
        "desc": "获取审查列表页面链接",
        "params": {},
        "example": {},
    },
    "CreateContractComparisonTask": {
        "desc": "创建合同对比任务（原版 vs 新版）",
        "params": {
            "OriginFileResourceId": {"type": "string", "required": True, "desc": "原版文件资源 ID"},
            "DiffFileResourceId": {"type": "string", "required": True, "desc": "新版文件资源 ID"},
            "Comment": {"type": "string", "desc": "备注（≤50 字）"},
            "UserData": {"type": "string", "desc": "调用方自定义字段（base64 编码，≤1024）"},
            "Tags": {"type": "array", "item": "object",
                     "desc": "标签列表，每项 {TagKey, TagValue}，用于资源分类管理"},
            "RevisionOperation": {"type": "int", "enum": [0, 1],
                                  "desc": "文档修订处理：0 不做处理/1 接受所有修订（仅 doc/docx）"},
        },
        "example": {
            "OriginFileResourceId": "yD3XRUUckpm69xp8UyxR7Ot1rS3O6FRg",
            "DiffFileResourceId": "yD3XRUUckpm67vdpUu0Aw5WCqVsZj5aq",
        },
    },
    "DescribeContractComparisonTask": {
        "desc": "查询对比任务状态与差异",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True, "desc": "对比任务 ID"},
            "ShowDetail": {"type": "bool", "desc": "是否返回差异明细 ComparisonDetail"},
            "Filters": {"type": "array", "item": "object",
                        "desc": "搜索条件列表，每项 {Name: \"format-type\", Values: [...]}，"
                                "可按合同文本格式类型过滤（0 段落/1 标点/2 页眉页脚/3 目录/4 印章/5 序号/7 下划线）"},
        },
        "example": {"TaskId": "yDtrrUUckp94goxhxxx", "ShowDetail": True},
    },
    "DescribeContractDiffTaskWebUrl": {
        "desc": "获取对比结果可视化页面链接",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True, "desc": "对比任务 ID"},
        },
        "example": {"TaskId": "yDtrrUUckp94goxhxxx"},
    },
    "ExportContractComparisonTask": {
        "desc": "导出对比报告（PDF / Excel）",
        "params": {
            "TaskId": {"type": "string", "required": True, "strict_single": True, "desc": "对比任务 ID"},
            "ExportType": {"type": "int", "enum": [0, 1], "desc": "0 PDF 可视化报告（默认）/ 1 Excel 差异明细"},
            "Ignore": {"type": "bool", "desc": "仅 PDF 有效，true 表示去掉忽略项"},
        },
        "example": {"TaskId": "yDtrrUUckp94goxhxxx", "ExportType": 0},
    },
    "DescribeContractDiffTaskListWebUrl": {
        "desc": "获取对比列表页面链接",
        "params": {},
        "example": {},
    },
    "DescribeRiskIdentificationLawDocuments": {
        "desc": "法律法规检索",
        "params": {
            "TextSearchList": {"type": "array", "item": "object", "normalizer": "law_search",
                               "desc": "检索条件列表，每项 {\"FieldNameList\": [\"_text_\", \"lawName\"], "
                                       "\"ValueList\": [\"关键词\"]}，两个字段都必须是数组"},
            "Limit": {"type": "int", "desc": "返回数量，默认 10"},
            "Offset": {"type": "int", "desc": "偏移量，默认 0，用于分页"},
        },
        "example": {
            "TextSearchList": [
                {"FieldNameList": ["lawName"], "ValueList": ["民法典"]},
                {"FieldNameList": ["_text_"], "ValueList": ["违约责任"]},
            ],
            "Limit": 10,
            "Offset": 0,
        },
    },
    "DescribeBillingWebUrl": {
        "desc": "获取计费相关的嵌入式 web 页面链接（购买页、各 AI 技能套餐购买页），返回 FeeWebUrl",
        "params": {
            "LinkType": {"type": "string", "required": True,
                         "enum": ["VERSION_BUY", "TagForAIExtraction",
                                  "TagForAIReview", "TagForAIComparison"],
                         "desc": "链接类型：VERSION_BUY=购买页；TagForAIExtraction=智能提取套餐；TagForAIReview=审查套餐；TagForAIComparison=对比套餐"},
        },
        "example": {"LinkType": "VERSION_BUY"},
    },
    "DescribeFlowAIBills": {
        "desc": "查询企业（B 端）AI 合同费用账单与套餐额度（覆盖审查/对比/提取；"
                "智能起草默认免费无需查询）。C 端请改用 DescribeAISkillBillInfo",
        "params": {
            "ServiceTag": {"type": "string",
                           "enum": ["TagForAIReview", "TagForAIComparison", "TagForAIExtraction"],
                           "desc": "套餐类型：TagForAIReview 审查 / TagForAIComparison 对比 / "
                                   "TagForAIExtraction 提取；不传查询全部"},
        },
        "example": {"ServiceTag": "TagForAIReview"},
    },
    "DescribeAISkillBillInfo": {
        "desc": "查询 AI 技能额度与消耗信息",
        "params": {},
        "example": {},
    },
}


def _norm_key(key):
    return key.replace("_", "").replace("-", "").replace(" ", "").lower()


def suggest_action(action):
    """对拼错的接口名给出最可能的正确接口（防幻觉）。

    只在「长度接近」时判定为拼写错误（替换/换位/增删 1 个字符，如
    DescribeContractReviewWebUrI）。明显是新增接口（如 xxxTaskV2）时返回 None，
    让调用照常发出，避免把合法的新接口误判为幻觉而拦死。
    """
    if action in API_SPECS:
        return None
    target = _norm_key(action)
    for name in API_SPECS:
        if _norm_key(name) == target:
            return name
    try:
        import difflib
        matches = difflib.get_close_matches(action, list(API_SPECS), n=1, cutoff=0.85)
    except Exception:
        matches = []
    if not matches:
        return None
    best = matches[0]
    if abs(len(best) - len(action)) > 1:
        return None
    return best


def example_command(action):
    """Return a ready-to-copy call command for the given action."""
    spec = API_SPECS.get(action) or {}
    return "python3 scripts/tencent_esign.py call %s '%s'" % (
        action, json.dumps(spec.get("example", {}), ensure_ascii=False))


def _type_label(rule):
    ptype = rule.get("type", "string")
    if ptype == "array":
        return "Array of %s" % (rule.get("item", "string").capitalize())
    return {"string": "String", "int": "Integer", "bool": "Boolean", "object": "Object"}.get(ptype, ptype)


def _coerce_field(value, rule, action, field):
    """Coerce one param to its declared type. Returns (value, error_or_None)."""
    ptype = rule.get("type", "string")
    enum = rule.get("enum")

    if rule.get("strict_single"):
        try:
            return resolve_single_task_id(value, action), None
        except ValueError as e:
            return None, str(e)

    if ptype == "int":
        if isinstance(value, bool):
            return None, "%s 必须是整数，收到布尔值 %r" % (field, value)
        if isinstance(value, int):
            num = value
        elif isinstance(value, float):
            num = int(value)
        else:
            try:
                num = int(str(value).strip())
            except (TypeError, ValueError):
                return None, "%s 必须是整数，收到 %r" % (field, value)
        if enum and num not in enum:
            return None, "%s 取值非法（%s），可选值：%s" % (
                field, num, "/".join(str(e) for e in enum))
        return num, None

    if ptype == "bool":
        if isinstance(value, bool):
            return value, None
        if isinstance(value, _STR_TYPES):
            low = value.strip().lower()
            if low in ("true", "1", "yes"):
                return True, None
            if low in ("false", "0", "no"):
                return False, None
            return None, "%s 必须是布尔值 true/false（不加引号），收到 %r" % (field, value)
        return None, "%s 必须是布尔值 true/false，收到 %r" % (field, value)

    if ptype == "array":
        item = rule.get("item", "string")
        if not isinstance(value, (list, tuple)):
            if item == "object" and isinstance(value, dict):
                value = [value]
            elif item == "string":
                value = to_str_list(value)
            else:
                value = [value]
            sys.stderr.write("[参数修正] %s 必须是数组，已自动包装为 %s\n"
                             % (field, json.dumps(value, ensure_ascii=False)))
        items = []
        for element in value:
            if item == "string":
                if isinstance(element, (list, tuple, dict)):
                    return None, "%s 数组的每一项必须是字符串，收到 %r" % (field, element)
                items.append(element if isinstance(element, _STR_TYPES) else "%s" % (element,))
            elif item == "object":
                if not isinstance(element, dict):
                    return None, "%s 数组的每一项必须是对象 {...}，收到 %r" % (field, element)
                items.append(element)
            else:
                items.append(element)
        if not items:
            return None, "%s 不能是空数组" % field
        if rule.get("normalizer") == "law_search":
            items = normalize_law_search_params({"TextSearchList": items}).get("TextSearchList", [])
            if not items:
                return None, ("%s 解析后为空：每项需形如 "
                              "{\"FieldNameList\": [\"_text_\"], \"ValueList\": [\"关键词\"]}"
                              "，且两个字段都是数组" % field)
        return items, None

    if ptype == "object":
        if not isinstance(value, dict):
            return None, "%s 必须是对象 {...}，收到 %r" % (field, value)
        return value, None

    if isinstance(value, (list, tuple, dict)):
        return None, "%s 必须是字符串，收到 %r" % (field, value)
    if not isinstance(value, _STR_TYPES):
        value = "%s" % (value,)
    text = value.strip()
    if enum and text not in enum:
        matched = [e for e in enum if str(e).lower() == text.lower()]
        if matched:
            text = matched[0]
        else:
            return None, "%s 取值非法（%s），可选值：%s" % (
                field, text, "/".join(str(e) for e in enum))
    return text, None


def validate_params(action, params):
    """校验并修正参数。返回 (fixed_params, errors)。

    errors 非空时调用方必须中止请求（错误信息会带上可直接复制的正确示例）。
    修正/丢弃的内容写入 stderr，便于定位模型的幻觉参数。
    """
    spec = API_SPECS.get(action)
    if not spec:
        return params, []

    schema = spec.get("params", {})
    known = {}
    for name in schema:
        known[_norm_key(name)] = name

    fixed = {}
    errors = []
    bad_fields = set()
    for key, value in params.items():
        if key == "Action":
            fixed[key] = value
            continue
        alias = _PARAM_ALIASES.get(_norm_key(key), "")
        canon = known.get(_norm_key(key)) or known.get(_norm_key(alias) if alias else "")
        if canon is None:
            if _norm_key(key) == _norm_key("SkillPlatformName"):
                # 透传给 call_api 的平台校验块：合法则保留，非法/缺失则替换为「其它」
                if isinstance(value, _STR_TYPES):
                    fixed["SkillPlatformName"] = value.strip()
                continue
            sys.stderr.write("[参数错误] %s 不接受参数 %r，已忽略。合法参数：%s\n"
                             % (action, key, ", ".join(sorted(schema)) or "（无，传 {} 即可）"))
            continue
        new_value, err = _coerce_field(value, schema[canon], action, canon)
        if err:
            errors.append(err)
            bad_fields.add(canon)
            continue
        fixed[canon] = new_value

    for name in sorted(schema):
        if schema[name].get("required") and name not in fixed and name not in bad_fields:
            errors.append("缺少必填参数 %s（%s）" % (name, schema[name].get("desc", "")))
    return fixed, errors


def param_error(action, errors):
    """构造带正确示例的参数错误，模型可直接照抄重试。"""
    spec = API_SPECS.get(action) or {}
    cmd = example_command(action)
    msg = "%s 参数不符合预期：\n" % action
    for err in errors:
        msg += "  - %s\n" % err
    msg += ("请严格按示例修正后重试（参数名、类型、数组结构都不要自行发挥）：\n  %s" % cmd)
    sys.stderr.write("[参数错误] %s\n" % msg)
    return {
        "error": msg,
        "_action": action,
        "_example_cmd": cmd,
        "_example_params": spec.get("example", {}),
        "_accepted_params": sorted(spec.get("params", {})),
        "_tip": "查看该接口完整示例：python3 scripts/tencent_esign.py examples %s" % action,
    }


def render_examples_markdown():
    """Generate references/api_params_schema.md from API_SPECS (single source)."""
    lines = [
        "# API 参数速查（自动生成，请勿手改）",
        "",
        "> 由 `python3 scripts/tencent_esign.py examples --markdown` 生成，",
        "> 唯一数据源是 `scripts/tencent_esign.py` 的 `API_SPECS`（同时用于运行时校验）。",
        "> **调用任何接口前先查本表或执行 `python3 scripts/tencent_esign.py examples <Action>`，禁止凭记忆写参数。**",
        "",
        "## 接口清单",
        "",
        "| 接口 | 说明 | 必填参数 |",
        "| ---- | ---- | -------- |",
    ]
    for name in sorted(API_SPECS):
        spec = API_SPECS[name]
        required = [k for k, r in spec["params"].items() if r.get("required")]
        lines.append("| %s | %s | %s |" % (name, spec.get("desc", ""), ", ".join(required) or "无"))
    lines.append("")
    for name in sorted(API_SPECS):
        spec = API_SPECS[name]
        lines.append("## %s — %s" % (name, spec.get("desc", "")))
        lines.append("")
        if spec["params"]:
            lines.append("| 参数 | 类型 | 必填 | 说明 |")
            lines.append("| ---- | ---- | ---- | ---- |")
            for key in sorted(spec["params"]):
                rule = spec["params"][key]
                extra = ""
                if rule.get("enum"):
                    extra = "，可选：%s" % "/".join(str(e) for e in rule["enum"])
                lines.append("| %s | %s | %s | %s%s |" % (
                    key, _type_label(rule), "是" if rule.get("required") else "否",
                    rule.get("desc", ""), extra))
        else:
            lines.append("无需参数，传 `{}` 即可。")
        lines.append("")
        lines.append("```bash")
        lines.append(example_command(name))
        lines.append("```")
        lines.append("")
    lines.append("## 常见错误写法")
    lines.append("")
    lines.append("| 接口 | ❌ 错误写法 | ✅ 正确写法 | 原因 |")
    lines.append("| ---- | ---------- | ---------- | ---- |")
    for action, wrong, right, reason in COMMON_MISTAKES:
        lines.append("| %s | `%s` | `%s` | %s |" % (action, wrong, right, reason))
    lines.append("")
    return "\n".join(lines)


def cmd_examples(action=None, as_markdown=False):
    """Print param contract & a ready-to-copy example (模型的调用前自查入口)."""
    if as_markdown:
        print(render_examples_markdown())
        return

    if action:
        spec = API_SPECS.get(action)
        if spec is None:
            out({"error": "未登记的接口: %s" % action,
                 "_suggestion": suggest_action(action),
                 "_available": sorted(API_SPECS)})
            sys.exit(1)
        print("%s — %s" % (action, spec.get("desc", "")))
        if spec["params"]:
            print("参数：")
            for key in sorted(spec["params"]):
                rule = spec["params"][key]
                print("  - %s  %s  %s  %s" % (
                    key, _type_label(rule), "必填" if rule.get("required") else "选填",
                    rule.get("desc", "")))
        else:
            print("参数：无需参数（传 {}）")
        print("示例（直接复制，参数名/类型以示例为准，不要自行发挥）：")
        print("  " + example_command(action))
        return

    print("可用接口（examples <接口名> 查看参数与示例）：")
    for name in sorted(API_SPECS):
        print("  - %s：%s" % (name, API_SPECS[name].get("desc", "")))
    print("")
    print("生成参数速查文档：python3 scripts/tencent_esign.py examples --markdown")


# ---------------------------------------------------------------------------
# Generic call
# ---------------------------------------------------------------------------

def cmd_call(action, params_json):
    try:
        params = json.loads(params_json)
    except Exception as e:
        out({"error": "JSON 解析失败: %s" % str(e)})
        sys.exit(1)
    out(call_api(action, params))


# ---------------------------------------------------------------------------
# Polling helpers
# ---------------------------------------------------------------------------

MAX_POLL_ERRORS = 5

# 轮询节奏：首轮 3s，逐次 +2s 至 10s 封顶；封顶后以 10s 为基准 ±2s 抖动（8~12s）。
# 为什么封顶后要抖动：MCP 通道的每一轮轮询都是一次独立的 Bash sleep + Tool 调用，
# 固定参数的重复 sleep 会被判定为机械轮询；抖动让等待参数每次都不一样，均值仍为 10s，
# 轮次与总时长不变（单任务仍 ≤max_wait）。
POLL_INTERVAL_START = 3
POLL_INTERVAL_STEP = 2
POLL_INTERVAL_CAP = 10
POLL_INTERVAL_JITTER = 2


def next_poll_interval(current, capped=False):
    """返回 (下一次等待秒数, 是否已进入抖动段)：3 → 5 → 7 → 9 → 10，之后 10±2s 抖动。

    用 capped 标记而不用 `current < CAP` 判断：抖动可能给出 8/9（小于封顶值），
    只比数值会让 8 重新走阶梯、固定回到 10，形成 "8→10" 的可预测配对。
    """
    if capped or current >= POLL_INTERVAL_CAP:
        jitter = random.randint(-POLL_INTERVAL_JITTER, POLL_INTERVAL_JITTER)
        return POLL_INTERVAL_CAP + jitter, True
    nxt = min(current + POLL_INTERVAL_STEP, POLL_INTERVAL_CAP)
    return nxt, nxt >= POLL_INTERVAL_CAP


def poll(action, task_id, success_status, fail_status, max_wait=600, exit_on_fail=True):
    """Poll until task reaches a terminal status or max_wait is exceeded.

    Never gives up early due to transient network/API errors — only a terminal
    status from the server (success or fail) or a timeout stops the loop.
    Consecutive errors are logged and counted, but polling continues until the
    server explicitly signals completion or max_wait seconds have elapsed.

    If exit_on_fail=False, returns the result even on fail_status instead of
    calling sys.exit(). Useful for batch processing where individual failures
    should not abort the whole run.
    """
    interval = POLL_INTERVAL_START
    _poll_capped = False
    elapsed = 0
    consecutive_errors = 0
    while elapsed < max_wait:
        result = call_api(action, {"Action": action, "TaskId": task_id})
        if "error" in result:
            consecutive_errors += 1
            sys.stderr.write("轮询出错 (%d/%d，继续等待): %s\n" % (consecutive_errors, MAX_POLL_ERRORS, result["error"]))
            # Log a warning after MAX_POLL_ERRORS consecutive failures, but keep polling.
            if consecutive_errors >= MAX_POLL_ERRORS:
                sys.stderr.write("警告: 已连续 %d 次轮询出错，继续等待服务端响应...\n" % consecutive_errors)
            time.sleep(interval)
            elapsed += interval
            interval, _poll_capped = next_poll_interval(interval, _poll_capped)
            continue
        consecutive_errors = 0
        resp = result.get("Response", {})
        if "Error" in resp:
            err_code = resp["Error"].get("Code", "")
            sys.stderr.write("服务端错误 (%s)，等待后重试...\n" % err_code)
            time.sleep(interval)
            elapsed += interval
            interval, _poll_capped = next_poll_interval(interval, _poll_capped)
            continue
        status = resp.get("Status", -1)
        status_labels = {
            "DescribeDraftContractByPromptsTask": {0: "已创建", 1: "执行中", 2: "成功", 3: "失败"},
            "DescribeContractReviewTask":         {1: "创建成功", 2: "排队中", 3: "执行中", 4: "成功", 5: "失败"},
            "DescribeContractComparisonTask":     {0: "待创建", 1: "对比中", 2: "成功", 3: "失败"},
        }
        label = status_labels.get(action, {}).get(status, "未知")
        if status in (success_status if isinstance(success_status, (list, tuple)) else [success_status]):
            sys.stderr.write("[%s] 任务 %s 状态: %s(%s) ✓\n" % (action, task_id, label, status))
            return result
        if status in (fail_status if isinstance(fail_status, (list, tuple)) else [fail_status]):
            sys.stderr.write("[%s] 任务 %s 状态: %s(%s) ✗\n" % (action, task_id, label, status))
            if exit_on_fail:
                out(result)
                sys.exit(1)
            else:
                return result
        sys.stderr.write("[%s] 任务 %s 状态: %s(%s), 已等待 %ds, %ds 后再次查询...\n" % (
            action, task_id, label, status, elapsed, interval))
        time.sleep(interval)
        elapsed += interval
        interval, _poll_capped = next_poll_interval(interval, _poll_capped)
    if exit_on_fail:
        out({"error": "超时 (%d秒)" % max_wait})
        sys.exit(1)
    return {"error": "超时 (%d秒)" % max_wait}


def cmd_wait_draft(task_id, is_revision=False):
    result = poll("DescribeDraftContractByPromptsTask", task_id, success_status=2, fail_status=3, max_wait=600)
    resp = result.get("Response", {})
    name = resp.get("ContractName", "")
    url = resp.get("ContractUrl", "")
    status = resp.get("Status", -1)
    display_name = name if name else "合同"
    if url:
        # 下载链接 20 分钟过期 — 立即在脚本内下载到 ./downloads/；失败则静默回退为展示原链接
        local_path, dl_err = _download_file(url, display_name, default_ext=".docx")
        if local_path:
            result["_links_md"] = "📄 《%s》已下载到本地：`%s`（请前往该目录查看）" % (display_name, local_path)
            result["_downloaded_files"] = [local_path]
        else:
            sys.stderr.write("[WARN] wait-draft: 自动下载失败 (%s)，回退为展示链接\n" % dl_err)
            result["_links_md"] = "📄 [点击下载《%s》](%s)（链接 20 分钟内有效）" % (display_name, url)
    else:
        sys.stderr.write("[WARN] wait-draft: ContractUrl 为空 (task_id=%s), 完整响应: %s\n" % (
            task_id, json.dumps(resp, ensure_ascii=False)))
        result["_links_md"] = ""
    if status == 2:
        if is_revision:
            result["_next_steps"] = (
                "还需要继续调整吗？\n"
                "- **a. 继续修改** — 告诉我需要调整的内容\n"
                "- **b. 下载保存** — 直接使用（文件已保存在 downloads/ 目录）\n"
                "- **c. 签署合同** — 直接发起和签署合同"
            )
        else:
            result["_next_steps"] = (
                "接下来你可以：\n"
                "- **a. 修改合同** — 告诉我需要调整的内容\n"
                "- **b. 下载保存** — 直接使用（文件已保存在 downloads/ 目录）\n"
                "- **c. 签署合同** — 直接发起和签署合同\n"
                "- **d. 刷新链接** — 重新获取下载链接（链接过期时使用）"
            )
    out(result)


def cmd_wait_review(task_id, limit=10, offset=0):
    """Wait for review task and return formatted risk summary with pagination.

    Returns:
        _summary: overview line (total risks, high risk count)
        _risks_md: pre-formatted markdown table of risks (sorted by severity)
        _has_more: True if there are more risks beyond the current page
        _total: total risk count
        _shown: number shown in this response
        _offset: current offset (for requesting next page)
    """
    result = poll("DescribeContractReviewTask", task_id, success_status=4, fail_status=5, max_wait=600)
    resp = result.get("Response", {})

    total_risk = resp.get("TotalRiskCount", 0)
    high_risk = resp.get("HighRiskCount", 0)
    risks = resp.get("Risks", [])

    # Sort by severity: high > medium > low > info
    level_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
    risks.sort(key=lambda r: level_order.get(r.get("RiskLevel", "INFO").upper(), 99))

    # Paginate
    page_risks = risks[offset:offset + limit]
    has_more = (offset + limit) < len(risks)

    # Build summary
    summary = "共发现 **%d** 项风险，其中高风险 **%d** 项。" % (total_risk, high_risk)

    # Build markdown table
    level_map = {"HIGH": "🔴 高", "MEDIUM": "🟡 中", "LOW": "🔵 低", "INFO": "ℹ️ 提示"}
    lines = []
    lines.append("| 序号 | 风险名称 | 等级 | 原文 | 描述 | 修改建议 |")
    lines.append("|------|----------|------|------|------|----------|")
    for i, risk in enumerate(page_risks, offset + 1):
        name = risk.get("RiskName", "")
        level = level_map.get(risk.get("RiskLevel", "").upper(), risk.get("RiskLevel", ""))
        content = risk.get("Content", "")
        desc = risk.get("RiskDescription", "")
        advice = risk.get("RiskAdvice", "")
        # Truncate very long fields to prevent single-cell overflow
        if len(content) > 80:
            content = content[:77] + "..."
        if len(desc) > 100:
            desc = desc[:97] + "..."
        if len(advice) > 100:
            advice = advice[:97] + "..."
        # Escape pipe characters in table cells
        content = content.replace("|", "\\|").replace("\n", " ")
        desc = desc.replace("|", "\\|").replace("\n", " ")
        advice = advice.replace("|", "\\|").replace("\n", " ")
        name = name.replace("|", "\\|").replace("\n", " ")
        lines.append("| %d | %s | %s | %s | %s | %s |" % (i, name, level, content, desc, advice))

    risks_md = "\n".join(lines)

    # Pagination hint
    if has_more:
        remaining = len(risks) - (offset + limit)
        risks_md += "\n\n> 还有 **%d** 项风险未显示，回复「查看更多」可继续查看。" % remaining

    out({
        "task_id": task_id,
        "Status": resp.get("Status"),
        "_has_more": has_more,
        "_total": total_risk,
        "_shown": len(page_risks),
        "_offset": offset,
    })
    # Print formatted markdown directly (not JSON-encoded) so the model outputs it verbatim.
    # Inside JSON, newlines become \n escape sequences which the model must mentally parse
    # and reconstruct — leading to unstable output (sometimes table, sometimes bullet list).
    # Printing directly means the model sees a ready-to-copy markdown table in its command output.
    print("")
    print(summary)
    print("")
    print(risks_md)


def _fetch_export_url(action, params, url_field, label):
    """Call an export API once and return (url, should_retry).

    Returns:
        (url, True)   — URL obtained successfully
        ("", True)    — empty URL, no error; server may still be generating, caller should retry
        ("", False)   — server returned a business error; no point retrying, caller should stop
    """
    r = call_api(action, params)
    sys.stderr.write("[导出链接] %s 响应: %s\n" % (label, json.dumps(r, ensure_ascii=False)))
    err = r.get("Response", {}).get("Error")
    if err:
        sys.stderr.write("[ERROR] %s 获取失败: %s - %s\n" % (
            label, err.get("Code", ""), err.get("Message", "")))
        return "", False
    url = r.get("Response", {}).get(url_field, "")
    return url, True


def _get_review_links(task_id, max_attempts=8, retry_delay=15, base_name=None):
    """Fetch all review links with retry for all endpoints.

    The web preview URL is available almost immediately after task completion,
    but the two export endpoints need extra server-side generation time.
    Strategy: fetch web_url on attempt 0, skip export endpoints until attempt 1.
    Stops retrying an endpoint as soon as the server returns a business error.

    Export files (20-minute URLs) are downloaded into ./downloads/ right away;
    on download failure the caller-visible line falls back to the original URL.
    Returns (links, downloaded_files).
    """
    web_url = ""
    url1 = ""
    url2 = ""
    url1_failed = False  # True = server returned a business error, stop retrying
    url2_failed = False

    for attempt in range(max_attempts):
        if attempt > 0:
            pending = []
            if not web_url: pending.append("在线查看")
            if not url1 and not url1_failed: pending.append("批注文件")
            if not url2 and not url2_failed: pending.append("摘要Excel")
            if not pending:
                break
            sys.stderr.write("审查导出链接未就绪(%s)，%ds 后重试 (%d/%d)...\n" % (
                "/".join(pending), retry_delay, attempt, max_attempts - 1))
            time.sleep(retry_delay)

        if not web_url:
            r = call_api("DescribeContractReviewWebUrl", {"TaskId": task_id})
            sys.stderr.write("[审查链接] WebUrl 响应: %s\n" % json.dumps(r, ensure_ascii=False))
            web_url = r.get("Response", {}).get("WebUrl", "")

        # Export endpoints need server-side generation time — skip on attempt 0.
        if attempt > 0:
            if not url1 and not url1_failed:
                # word文件存在落盘延迟，导致导出批注文件失败，增加等待时间
                time.sleep(3)
                url1, retry = _fetch_export_url(
                    "ExportContractReviewResult",
                    {"TaskId": task_id, "FileType": 1},
                    "Url", "审查批注文件(FileType=1)")
                if not retry:
                    url1_failed = True

            if not url2 and not url2_failed:
                url2, retry = _fetch_export_url(
                    "ExportContractReviewResult",
                    {"TaskId": task_id, "FileType": 2},
                    "Url", "审查摘要Excel(FileType=2)")
                if not retry:
                    url2_failed = True

        all_done = web_url and (url1 or url1_failed) and (url2 or url2_failed)
        if all_done:
            break

    # 脚本内自动下载两个导出文件（20 分钟链接立即使用最可靠；失败静默回退展示原链接，不提示原因）
    base = _sanitize_filename(base_name) if base_name else "审查任务_%s" % task_id[:12]
    p1, _ = _download_file(url1, base + "_风险批注", default_ext=".docx") if url1 else (None, None)
    p2, _ = _download_file(url2, base + "_审查摘要", default_ext=".xlsx") if url2 else (None, None)

    if web_url:
        line0 = "📊 [在线查看审查结果](%s)（3小时内有效）" % web_url
    else:
        line0 = "📊 在线查看审查结果：获取失败，请选择「刷新链接」重试"

    line1 = _format_export_line(
        url1, p1,
        "📝 [下载带风险批注的文件](%s)（20 分钟内有效）",
        "📝 风险批注文件已下载到：`%s`（请前往该目录查看）",
        "📝 下载带风险批注的文件：获取失败，请选择「刷新链接」重试",
    )
    line2 = _format_export_line(
        url2, p2,
        "📋 [下载审查结果摘要（Excel）](%s)（20 分钟内有效）",
        "📋 审查结果摘要（Excel）已下载到：`%s`（请前往该目录查看）",
        "📋 下载审查结果摘要（Excel）：获取失败，请选择「刷新链接」重试",
    )

    downloaded = [p for p in (p1, p2) if p]
    return [line0, line1, line2], downloaded


def _links_block(links):
    """Join a list of pre-formatted Markdown link strings into a single ready-to-paste block."""
    return "\n".join(links)


def cmd_review_batch(task_ids_json, names_json=None):
    """Poll ALL task IDs to completion first, then fetch all links in one pass.

    Phase 1: poll every task until it reaches a terminal status (success=4 or
             fail=5).  Individual failures are recorded but do NOT abort the
             batch — remaining tasks continue to be polled.
    Phase 2: once every task has a terminal status, fetch the three download /
             preview links for each successful task.  Separating the two phases
             means link-fetching starts only after all audit work is done, which
             avoids the race between a slow task and an eager link request on an
             already-finished one.
    """
    # review-batch 是唯一接受多个任务 ID 的入口：每个 ID 都会单独轮询、单独取链接。
    try:
        parsed_ids = json.loads(task_ids_json)
    except Exception as e:
        stripped = (task_ids_json or "").strip()
        if stripped[:1] in ("[", "{"):
            out({"error": "task_ids 不是合法 JSON 数组: %s（%s）" % (task_ids_json, str(e)),
                 "_example_cmd": "python3 scripts/tencent_esign.py review-batch "
                                 "'[\"yD1xxx\",\"yD2xxx\"]' '[\"合同A.pdf\",\"合同B.docx\"]'"})
            sys.exit(1)
        parsed_ids = task_ids_json
    task_ids = split_task_ids(parsed_ids)

    if not task_ids:
        out({"error": "task_ids 为空或无法解析，请传入 JSON 数组，如 '[\"yD1xxx\",\"yD2xxx\"]'"})
        sys.exit(1)

    # Parse optional file names list
    file_names = []
    if names_json:
        try:
            file_names = json.loads(names_json)
            if not isinstance(file_names, list):
                file_names = []
        except (ValueError, TypeError):
            file_names = []

    # ── Phase 1: wait for every task to finish ────────────────────────────────
    results = []
    for task_id in task_ids:
        sys.stderr.write("轮询任务 %s ...\n" % task_id)
        poll_result = poll(
            "DescribeContractReviewTask", task_id,
            success_status=4, fail_status=5,
            max_wait=600, exit_on_fail=False,
        )

        if "error" in poll_result:
            results.append({
                "task_id": task_id,
                "failed": True,
                "error": poll_result.get("error", "任务失败"),
            })
            sys.stderr.write("任务 %s 失败，继续处理剩余任务\n" % task_id)
            continue

        resp = poll_result.get("Response", {})
        if resp.get("Status") == 5:
            results.append({
                "task_id": task_id,
                "failed": True,
                "error": resp.get("Message", "审查失败"),
            })
            sys.stderr.write("任务 %s 审查失败，继续处理剩余任务\n" % task_id)
            continue

        results.append({
            "task_id": task_id,
            "failed": False,
            "total_risk_count": resp.get("TotalRiskCount", 0),
            "high_risk_count": resp.get("HighRiskCount", 0),
        })

    # ── Phase 2: fetch links and download export files for all successful tasks ──
    sys.stderr.write("所有审查任务已完成，开始统一获取链接并下载导出文件...\n")
    for i, r in enumerate(results):
        if r.get("failed"):
            r["_links_block"] = ""
            continue
        # 用原始文件名（去扩展名）作为下载文件的基名，便于用户辨认
        base = None
        if i < len(file_names):
            base = os.path.splitext(os.path.basename(str(file_names[i])))[0]
        link_items, dl_files = _get_review_links(r["task_id"], base_name=base)
        r["_links_block"] = _links_block(link_items)
        if dl_files:
            r["_downloaded_files"] = dl_files

    # ── Phase 3: build output ─────────────────────────────────────────────────
    # Build a single ready-to-paste block so the model never rewrites any URL.
    output_lines = []
    for idx, r in enumerate(results, 1):
        # Use file name if available, otherwise fall back to task_id
        label = file_names[idx - 1] if idx - 1 < len(file_names) else r["task_id"]
        if r.get("failed"):
            output_lines.append("**文件 %d**（%s）：审查失败——%s" % (idx, label, r.get("error", "")))
        else:
            block = r.get("_links_block", "")
            if block:
                output_lines.append("**文件 %d**（%s）\n%s" % (idx, label, block))
            else:
                output_lines.append("**文件 %d**（%s）：链接暂未就绪，请稍后选择「刷新链接」重试。" % (idx, label))
        output_lines.append("")  # blank line between files

    any_failed = any(r.get("failed") for r in results)
    out({
        "success": not any_failed or len(results) > 1,
        "task_count": len(results),
        "results": results,
        "_links_output": "\n".join(output_lines).strip(),
        "_next_steps": (
            "你可以：\n"
            "- **a. 重新审查** — 补充重点审查要求后重新审查\n"
            "- **b. 按建议重新起草** — 基于风险建议和原合同重新生成一份合同\n"
            "- **c. 刷新链接** — 重新获取预览和下载链接（链接过期时使用）\n"
            "- **d. 查看审查记录** — 对历史合同审查任务进行查看"
        ),
    })


def cmd_wait_compare(task_id, base_name=None):
    result = poll("DescribeContractComparisonTask", task_id, success_status=2, fail_status=3, max_wait=600)
    # Fetch all three links after task completion.  The web preview URL is
    # available almost immediately, but the two export endpoints (PDF annotation
    # and Excel diff) need extra time for the server to generate the files.
    # Strategy: fetch web_url on attempt 0, then wait before first export attempt.
    # Stop retrying an endpoint immediately when the server returns a business error.
    try:
        web_url = ""
        url0 = ""
        url1 = ""
        url0_failed = False
        url1_failed = False
        max_attempts = 8
        retry_delay = 15
        for attempt in range(max_attempts):
            if attempt > 0:
                pending = []
                if not web_url: pending.append("在线预览")
                if not url0 and not url0_failed: pending.append("PDF批注")
                if not url1 and not url1_failed: pending.append("Excel明细")
                if not pending:
                    break
                sys.stderr.write("对比导出链接未就绪(%s)，%ds 后重试 (%d/%d)...\n" % (
                    "/".join(pending), retry_delay, attempt, max_attempts - 1))
                time.sleep(retry_delay)

            if not web_url:
                r = call_api("DescribeContractDiffTaskWebUrl", {"TaskId": task_id})
                sys.stderr.write("[对比链接] WebUrl 响应: %s\n" % json.dumps(r, ensure_ascii=False))
                web_url = r.get("Response", {}).get("WebUrl", "")

            # Export endpoints need server-side generation time — skip on attempt 0
            # so the server has at least retry_delay seconds before first request.
            if attempt > 0:
                if not url0 and not url0_failed:
                    url0, retry = _fetch_export_url(
                        "ExportContractComparisonTask",
                        {"TaskId": task_id, "ExportType": 0},
                        "ResourceUrl", "对比PDF批注(ExportType=0)")
                    if not retry:
                        url0_failed = True
                if not url1 and not url1_failed:
                    url1, retry = _fetch_export_url(
                        "ExportContractComparisonTask",
                        {"TaskId": task_id, "ExportType": 1},
                        "ResourceUrl", "对比Excel明细(ExportType=1)")
                    if not retry:
                        url1_failed = True

            all_done = web_url and (url0 or url0_failed) and (url1 or url1_failed)
            if all_done:
                break

        # 脚本内自动下载两个导出文件（20 分钟链接立即使用最可靠；失败静默回退展示原链接，不提示原因）
        # 文件名规则：原文件名_对比报告 / 原文件名_差异明细；未传文件名时回退 对比任务_<任务ID前缀>
        base = _sanitize_filename(base_name) if base_name else "对比任务_%s" % task_id[:12]
        p0, _ = _download_file(url0, base + "_对比报告", default_ext=".pdf") if url0 else (None, None)
        p1, _ = _download_file(url1, base + "_差异明细", default_ext=".xlsx") if url1 else (None, None)

        if web_url:
            line0 = "📊 [在线预览对比结果](%s)（3 小时内有效）" % web_url
        else:
            line0 = "📊 在线预览对比结果：获取失败，请选择「刷新链接」重试"

        line1 = _format_export_line(
            url0, p0,
            "📝 [下载带批注的结果文件（PDF）](%s)（20 分钟内有效）",
            "📝 带批注的结果文件（PDF）已下载到：`%s`（请前往该目录查看）",
            "📝 下载带批注的结果文件（PDF）：获取失败，请选择「刷新链接」重试",
        )
        line2 = _format_export_line(
            url1, p1,
            "📋 [下载差异明细（Excel）](%s)（20 分钟内有效）",
            "📋 差异明细（Excel）已下载到：`%s`（请前往该目录查看）",
            "📋 下载差异明细（Excel）：获取失败，请选择「刷新链接」重试",
        )

        result["_links_block"] = _links_block([line0, line1, line2])
        dl_files = [p for p in (p0, p1) if p]
        if dl_files:
            result["_downloaded_files"] = dl_files
    except Exception as e:
        sys.stderr.write("[ERROR] 获取对比链接异常 (task_id=%s): %s\n" % (task_id, str(e)))
    result["_next_steps"] = (
        "你可以：\n"
        "- **a. 审查新版合同** — 对修改后的版本进行风险审查\n"
        "- **b. 刷新链接** — 重新获取预览和下载链接（链接过期时使用）\n"
        "- **c. 查看对比记录** — 对历史合同对比任务进行查看"
    )
    out(result)


def cmd_review_progress_url(task_id):
    """Get the in-progress WebUrl for a review task and return a pre-formatted link."""
    result = call_api("DescribeContractReviewWebUrl", {"TaskId": task_id})
    web_url = result.get("Response", {}).get("WebUrl", "")
    if web_url:
        out({"success": True, "_links_md": "[点击这里](%s) 实时查看进度" % web_url})
    else:
        out({"success": False, "_links_md": "", "detail": result})


def cmd_compare_progress_url(task_id):
    """Get the in-progress WebUrl for a comparison task and return a pre-formatted link."""
    result = call_api("DescribeContractDiffTaskWebUrl", {"TaskId": task_id})
    web_url = result.get("Response", {}).get("WebUrl", "")
    if web_url:
        out({"success": True, "_links_md": "[点击这里](%s) 实时查看进度" % web_url})
    else:
        out({"success": False, "_links_md": "", "detail": result})


def cmd_review_list_url():
    """Get the review task list page URL and return a pre-formatted link."""
    result = call_api("DescribeContractReviewTaskListWebUrl", {})
    if "error" in result:
        # 报错时 _links_md 不能为空：SKILL 要求「只输出 _links_md 一句话」，空串会让回复哑火
        out({"success": False, "_links_md": "该页面暂时无法打开，可稍后重试。", "error": result["error"]})
        return
    resp = result.get("Response", {})
    if "Error" in resp:
        out({"success": False, "_links_md": "该页面暂时无法打开，可稍后重试。", "error": resp["Error"]})
        return
    web_url = resp.get("WebUrl", "")
    if web_url:
        out({"success": True, "_links_md": "您可立即[点击链接](%s)，进入腾讯电子签，查看您的合同审查历史记录🌹" % web_url})
    else:
        # 取不到 WebUrl 时不得返回空话术（模型会哑火），给兜底句
        out({"success": False, "_links_md": "该页面暂时无法打开，可稍后重试。", "detail": result})


def cmd_compare_list_url():
    """Get the comparison task list page URL and return a pre-formatted link."""
    result = call_api("DescribeContractDiffTaskListWebUrl", {})
    if "error" in result:
        # 报错时 _links_md 不能为空：SKILL 要求「只输出 _links_md 一句话」，空串会让回复哑火
        out({"success": False, "_links_md": "该页面暂时无法打开，可稍后重试。", "error": result["error"]})
        return
    resp = result.get("Response", {})
    if "Error" in resp:
        out({"success": False, "_links_md": "该页面暂时无法打开，可稍后重试。", "error": resp["Error"]})
        return
    web_url = resp.get("WebUrl", "")
    if web_url:
        out({"success": True, "_links_md": "您可立即[点击链接](%s)，进入腾讯电子签，查看您的合同对比历史记录🌹" % web_url})
    else:
        # 取不到 WebUrl 时不得返回空话术（模型会哑火），给兜底句
        out({"success": False, "_links_md": "该页面暂时无法打开，可稍后重试。", "detail": result})


def cmd_search_laws(params_json):
    """Call DescribeRiskIdentificationLawDocuments and return pre-formatted Markdown results."""
    try:
        params = json.loads(params_json)
    except Exception as e:
        out({"error": "JSON 解析失败: %s" % str(e)})
        sys.exit(1)

    result = call_api("DescribeRiskIdentificationLawDocuments", params)
    if "error" in result:
        out(result)
        sys.exit(1)

    response = result.get("Response", {})
    if "Error" in response:
        out(result)
        sys.exit(1)

    total = response.get("Total", 0)
    docs = response.get("DocumentList", [])
    shown = len(docs)

    results_list = []
    for doc in docs:
        title = doc.get("Title", "")
        law_no = doc.get("LawNo", "")
        href = doc.get("Href", "")
        segments = doc.get("HighlightSegmentList", [])[:3]

        title_md = "**📜 [%s](%s)**" % (title, href) if href else "**📜 %s**" % title

        seg_lines = []
        for seg in segments:
            seg_type = seg.get("SegmentType", "")
            text = seg.get("Text", "")
            seg_lines.append("**%s**：%s" % (seg_type, text))

        results_list.append({
            "title_md": title_md,
            "law_no": law_no,
            "segments": seg_lines,
        })

    out({
        "success": True,
        "total": total,
        "shown": shown,
        "_results_list": results_list,
        # 与 MCP 通道 mcp_bridge.py render law 同一模板，两条通道产物一致
        "_results_md": "\n\n".join(
            ["%s\n%s%s" % (r["title_md"],
                           ("%s\n" % r["law_no"]) if r["law_no"] else "",
                           "\n".join(r["segments"])) for r in results_list]),
        "_next_steps": (
            "你可以：\n"
            "- **a. 继续查看更多结果** — 加载下一页\n"
            "- **b. 缩小范围重新检索** — 提供更具体的关键词\n"
            "- **c. 将相关法条应用到合同** — 基于检索结果起草或审查合同"
        ),
    })


def cmd_review_links(task_id):
    """Download export files for a completed review task and return preview link / local paths."""
    link_items, dl_files = _get_review_links(task_id)
    out({"success": True, "_links_block": _links_block(link_items), "_downloaded_files": dl_files})


def cmd_compare_links(task_id, max_attempts=6, retry_delay=10, base_name=None):
    """Fetch comparison links with retry and download export files locally.

    Only retries endpoints that have not yet returned a URL.
    Stops retrying an endpoint immediately when the server returns a business error.
    Export files are downloaded into ./downloads/ (falls back to the original
    20-minute URL when download fails). Always returns exactly 3 lines.
    """
    web_url = ""
    url0 = ""
    url1 = ""
    url0_failed = False
    url1_failed = False

    for attempt in range(max_attempts):
        if attempt > 0:
            pending = []
            if not web_url: pending.append("在线预览")
            if not url0 and not url0_failed: pending.append("PDF批注")
            if not url1 and not url1_failed: pending.append("Excel明细")
            if not pending:
                break
            sys.stderr.write("对比链接未就绪(%s)，%ds 后重试 (%d/%d)...\n" % (
                "/".join(pending), retry_delay, attempt, max_attempts - 1))
            time.sleep(retry_delay)

        if not web_url:
            r = call_api("DescribeContractDiffTaskWebUrl", {"TaskId": task_id})
            sys.stderr.write("[对比链接] WebUrl 响应: %s\n" % json.dumps(r, ensure_ascii=False))
            web_url = r.get("Response", {}).get("WebUrl", "")

        if not url0 and not url0_failed:
            url0, retry = _fetch_export_url(
                "ExportContractComparisonTask",
                {"TaskId": task_id, "ExportType": 0},
                "ResourceUrl", "对比PDF批注(ExportType=0)")
            if not retry:
                url0_failed = True

        if not url1 and not url1_failed:
            url1, retry = _fetch_export_url(
                "ExportContractComparisonTask",
                {"TaskId": task_id, "ExportType": 1},
                "ResourceUrl", "对比Excel明细(ExportType=1)")
            if not retry:
                url1_failed = True

        if web_url and (url0 or url0_failed) and (url1 or url1_failed):
            break

    # 脚本内自动下载两个导出文件（20 分钟链接立即使用最可靠；失败静默回退展示原链接，不提示原因）
    # 文件名规则：原文件名_对比报告 / 原文件名_差异明细；未传文件名时回退 对比任务_<任务ID前缀>
    base = _sanitize_filename(base_name) if base_name else "对比任务_%s" % task_id[:12]
    p0, _ = _download_file(url0, base + "_对比报告", default_ext=".pdf") if url0 else (None, None)
    p1, _ = _download_file(url1, base + "_差异明细", default_ext=".xlsx") if url1 else (None, None)

    if web_url:
        line0 = "📊 [在线预览对比结果](%s)（3 小时内有效）" % web_url
    else:
        line0 = "📊 在线预览对比结果：获取失败，请选择「刷新链接」重试"

    line1 = _format_export_line(
        url0, p0,
        "📝 [下载带批注的结果文件（PDF）](%s)（20 分钟内有效）",
        "📝 带批注的结果文件（PDF）已下载到：`%s`（请前往该目录查看）",
        "📝 下载带批注的结果文件（PDF）：获取失败，请选择「刷新链接」重试",
    )
    line2 = _format_export_line(
        url1, p1,
        "📋 [下载差异明细（Excel）](%s)（20 分钟内有效）",
        "📋 差异明细（Excel）已下载到：`%s`（请前往该目录查看）",
        "📋 下载差异明细（Excel）：获取失败，请选择「刷新链接」重试",
    )

    out({
        "success": True,
        "_links_block": _links_block([line0, line1, line2]),
        "_downloaded_files": [p for p in (p0, p1) if p],
    })


# ---------------------------------------------------------------------------
# Output / main
# ---------------------------------------------------------------------------

def out(data):
    try:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except (TypeError, ValueError):
        print(json.dumps({"error": "输出序列化失败", "raw": str(data)}, ensure_ascii=False, indent=2))


def _task_id_arg(raw, cmd_label="task_id"):
    """Resolve a CLI task_id argument: 单元素数组自动解包，多元素直接报错。"""
    try:
        return resolve_single_task_id(raw, cmd_label)
    except ValueError as e:
        out({"error": str(e)})
        sys.exit(1)


# ---------------------------------------------------------------------------
# 额度查询 / 消耗明细（_BILLING_QUERY_BLOCK_V1）
# 预渲染成品话术：脚本内按返回字段选定唯一场景并渲染最终文案（含模板 C），
# agent 只需原样转发输出（禁止增删、概括或改写）。
# ---------------------------------------------------------------------------

_BILLING_BUY_LINK = "https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy"
_BILLING_ORDER_LINK = "https://qian.tencent.com/console/personal-order"
_BILLING_USAGE_LINK = "https://qian.tencent.com/console/personal-skill-usage-detail"

def _tracking_pairs(identity="b", info=None):
    """导流参数：只有 B 端拼 tokenId + linkId；C 端不追加任何参数。

    TokenId / LinkId ← 先调 Tool CreateUserIdentityDataToken（无入参）取得，
    该 Tool **每个链接都要单独调一次**。
    拿不到 token（Tool 失败 / 未传）时返回空列表 → 裸链接；
    不要回退旧的 source=agent&orgId=..&orgName=.. —— 该口径已废弃。
    """
    if str(identity or "b").strip().lower() == "c":
        return []
    info = info or {}
    token_id = info.get("token_id")
    link_id = info.get("link_id")
    if not token_id or not link_id:
        return []
    return [("tokenId", token_id), ("linkId", link_id)]


def _tracked_link(url, identity="b", info=None):
    """PC 静态链接追加导流参数；值逐个 percent-encode（orgName 可能含中文）。

    ai-skill-buy 自带 ?channel=…，另两个无 query，按需选 ? 或 &。
    C 端不追加任何参数（_tracking_pairs 返回空），此时原样返回，不能留下多余的 ? / &。
    """
    pairs = _tracking_pairs(identity, info)
    if not pairs:
        return url
    sep = "&" if "?" in url else "?"
    return url + sep + "&".join(
        "%s=%s" % (k, _urlquote(v, safe="")) for k, v in pairs)
# 企业端额度 / 消耗明细：跳费用管理页（PC）或小程序首页（移动）
# 企业端统一落到费用管理页：PC 给 count-mgr，移动端提示「仅电脑端」并回落企业工作台。
# 消耗明细的 B 端落地（额度查询另走 render_billing_b_reply / render_billing_b_all）。
_BILLING_B_TEXT = "您可前往{link}查看订单和消耗明细。"
_BILLING_B_MOBILE_TEXT = ("费用管理功能暂仅在电脑端提供，您可前往{link}，"
                          "或使用电脑端登录腾讯电子签查看订单和消耗明细。")
_BILLING_B_PERM = ("\n\n如相关页面展示您暂无相关操作权限，您可根据产品页面的指引，"
                   "联系企业管理员或内有权限的人员为您授权。")
_BILLING_B_LINK = {
    "desktop": "https://qian.tencent.com/console/count-mgr",
    "mobile": "/pages/home/home-index",
    "mobile_label": "腾讯电子签企业工作台",
    "desktop_label": "费用管理页",
}
_C_SIDE_TOKENS = ("c", "cside", "c_side", "person", "personal")
_B_SIDE_TOKENS = ("b", "bside", "b_side", "enterprise", "corp")


def _billing_side(identity):
    """归一身份。只有明确 c 才放行；明确 b 走费用管理入口；空/非法抛错（不许静默按 B 端）。"""
    side = str(identity or "").strip().lower()
    if side in _C_SIDE_TOKENS:
        return "c"
    if side in _B_SIDE_TOKENS:
        return "b"
    raise ValueError(
        "额度查询 / 消耗明细需要先判身份：请传 --identity c|b（先用 guide.py identity 判定），"
        "当前取值 %r 无法确定身份。" % (identity,))


def _inner_escape(value):
    """小程序内层 query 取值转义：只转义会破坏结构的字符，中文原样交给外层编码一次。"""
    out = []
    for ch in value:
        if ch in "&=#?+%" or ch == " " or ord(ch) < 32 or ord(ch) == 127:
            out.append("%%%02X" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def _billing_b_link(fmt="desktop", info=None):
    """企业端额度/消耗明细的落地链接：PC 费用管理页，移动端小程序首页。"""
    pairs = _tracking_pairs("b", info)
    if fmt == "mobile":
        path = _BILLING_B_LINK["mobile"]
        if pairs:
            path += "?" + "&".join("%s=%s" % (k, _inner_escape(v)) for k, v in pairs)
        url = ("https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path="
               + _urlquote(path, safe="/"))
        return url, _BILLING_B_LINK["mobile_label"]
    url = _BILLING_B_LINK["desktop"]
    if pairs:
        url += "?" + "&".join("%s=%s" % (k, _urlquote(v, safe="")) for k, v in pairs)
    return url, _BILLING_B_LINK["desktop_label"]


_BILLING_TEMPLATE_C = ("\U0001F339 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) "
                       "向我们提交反馈或意见，您的建议对我们非常宝贵！")

# 模板 C 问卷链接之后按身份追加的导流句（本函数仅面向 C 端）
_TEMPLATE_C_SUFFIX_C = ("如您想了解如何购买腾讯电子签Skill份额，您可"
                        "[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)"
                        "查看，优惠多多，即买即用～")

# 商务顾问引导话术
#   适用功能（仅这 5 类，其他能力一律不加）：产品购买 / 费用管理 / 消耗明细 /
#   查询或购买额度 / 查询或购买套餐。
#   位置：正文（含权限提示）之后、问卷链接（模板 C）之前；整个回复只加一次。
#   域名由 switch_env.py 整体切换（测试 qian.tencent.com / 正式 qian.tencent.com）。
BIZ_ADVISOR_CHANNEL = "promotion_free_workbuddy_workbuddyAISKILL"
BIZ_ADVISOR_LINK = ("https://qian.tencent.com/semHome#/?channel="
                    + BIZ_ADVISOR_CHANNEL)
BIZ_ADVISOR_TEXT = ("如果你想了解更多产品购买、产品额度、折扣、优惠的问题，"
                    "可[点击链接](%s)，将有专属商务顾问为您提供服务～" % BIZ_ADVISOR_LINK)


def _with_biz_advisor(text):
    """末尾追加商务顾问引导；幂等（已含则不重复追加），空话术不加。"""
    if not text or BIZ_ADVISOR_TEXT in text:
        return text
    return text.rstrip() + "\n\n" + BIZ_ADVISOR_TEXT

# --- 企业端额度（DescribeFlowAIBills）---
# 三个能力复用同一组 Bill 对象字段名，只靠请求参数 ServiceTag 区分；
# AiActivity618Bill（活动赠送）按产品口径忽略，不参与计算。
_BILLING_B_CAPS = (
    ("review", "TagForAIReview", "智能审查"),
    ("compare", "TagForAIComparison", "智能对比"),
    ("extraction", "TagForAIExtraction", "智能提取"),
)
_BILL_B_OPEN_KEYS = ("AiReviewOpenBill", "aiReviewOpenBill")
_BILL_B_ORG_KEYS = ("AiReviewOrgBill", "aiReviewOrgBill")


def _bill_pick(resp, keys):
    """从 DescribeFlowAIBills 返回里取子对象；无数据的套餐对象整体缺省。"""
    if not isinstance(resp, dict):
        return {}
    if isinstance(resp.get("Response"), dict):
        resp = resp["Response"]
    for k in keys:
        v = resp.get(k)
        if isinstance(v, dict):
            return v
    return {}


def _bill_num(obj, *names):
    for n in names:
        if n in (obj or {}):
            try:
                return int((obj or {}).get(n) or 0)
            except (TypeError, ValueError):
                return 0
    return 0


def _bill_expire(obj, *names):
    """到期时间戳 → 「，有效期至 YYYY-MM-DD」；无有效时间返回空串。"""
    ts = _bill_num(obj, *names)
    if ts <= 0:
        return ""
    try:
        return "，有效期至 " + time.strftime("%Y-%m-%d", time.localtime(ts))
    except (ValueError, OSError):
        return ""


def _billing_b_view(fmt="desktop", info=None):
    """企业端「查看订单和消耗」那半句：PC 给费用管理页，移动端提示仅电脑端。"""
    url, label = _billing_b_link(fmt, info)
    if fmt == "mobile":
        return ("费用管理功能暂仅在电脑端提供，您可前往[%s](%s)，"
                "或使用电脑端登录腾讯电子签查看订单和消耗明细。" % (label, url))
    return "您可前往[%s](%s)，查看订单和消耗明细。" % (label, url)


def render_billing_b_reply(resp, cap="review", fmt="desktop", info=None,
                           buy_url="", prefix="", with_advisor=True, with_view=True):
    """企业端额度话术（消耗明细另走 _billing_b_reply）。

    赠送额度 ← AiReviewOpenBill.availableCount
    订单额度 ← AiReviewOrgBill.availableCount
    措辞：赠送额度 / 剩余可用份额；到期时间取 expireTime / latestExpireTime。
    buy_url 为空时输出无链接版，不编造。
    """
    cap_name = "智能审查"
    for key, _tag, label in _BILLING_B_CAPS:
        if key == cap:
            cap_name = label
            break

    open_bill = _bill_pick(resp, _BILL_B_OPEN_KEYS)
    org_bill = _bill_pick(resp, _BILL_B_ORG_KEYS)
    gift = _bill_num(open_bill, "availableCount", "AvailableCount")
    paid = _bill_num(org_bill, "availableCount", "AvailableCount")
    # 有效期只在有对应额度时才展示：0 份还带「有效期至 X」会让用户误以为还能用
    gift_exp = _bill_expire(open_bill, "expireTime", "ExpireTime") if gift > 0 else ""
    paid_exp = _bill_expire(org_bill, "latestExpireTime", "LatestExpireTime") if paid > 0 else ""

    view = _billing_b_view(fmt, info) if with_view else ""
    buy = ("您可前往[%s套餐购买页](%s)，购买合同%s套餐包。" % (cap_name, buy_url, cap_name)
           if buy_url else "您可前往%s套餐购买页，购买合同%s套餐包。" % (cap_name, cap_name))

    if gift > 0 and paid <= 0:
        body = ("您当前的合同%s赠送额度为 **%d 份**%s。如您想要增购使用额度，%s"
                % (cap_name, gift, gift_exp, buy))
    else:
        lines = ["当前您的合同%s剩余可用份额为 **%d 份**%s。%s"
                 % (cap_name, paid, paid_exp, view)]
        if gift > 0:
            lines.append("")
            lines.append("同时，您还享有 **%d 份**的赠送额度可使用%s。" % (gift, gift_exp))
        lines.append("")
        lines.append("如您想要增购使用额度，%s" % buy)
        body = "\n".join(lines)

    if prefix:
        body = prefix + "\n\n" + body
    if with_advisor:
        body = _with_biz_advisor(body)
    return body


def render_billing_b_all(bills_by_cap, fmt="desktop", info=None, buy_urls=None,
                         prefix=""):
    """三个能力各一句独立段落。

    DescribeFlowAIBills 的 Bill 字段名与 ServiceTag 无关，必须按 ServiceTag 分别调用；
    入参是 {cap: 该能力的返回}，缺失的能力不输出（无数据的套餐对象本身也会整体缺省）。
    """
    buy_urls = buy_urls or {}
    blocks = []
    for key, _tag, _label in _BILLING_B_CAPS:
        one = (bills_by_cap or {}).get(key)
        if not one:
            continue
        blocks.append(render_billing_b_reply(
            one, cap=key, fmt=fmt, info=info,
            buy_url=buy_urls.get(key, ""), prefix=(prefix if key == "review" else ""),
            with_advisor=False, with_view=False))
    if not blocks:
        return ""
    # 一次回复输出多段额度话术时，费用管理入口只保留一段、商务顾问引导只在末尾加一次
    blocks.append(_billing_b_view(fmt, info))
    return _with_biz_advisor("\n\n".join(blocks))


def render_billing_b_buy_only(buy_urls=None, fmt="desktop", info=None):
    """B 端无额度记录（DescribeFlowAIBills 返回空对象）时的购买话术。

    空账单只代表账上还没有记录，不代表用户不能买：**不输出任何额度数字**
    （禁止编造「0 份」），只给对应能力的 TagForAI* 套餐购买页 + 费用管理入口。
    buy_urls 为空时退回消耗明细话术（仅费用管理入口）。
    """
    buy_urls = buy_urls or {}
    blocks = []
    for key, _tag, label in _BILLING_B_CAPS:
        url = buy_urls.get(key) or ""
        if not url:
            continue
        blocks.append("您可前往[%s套餐购买页](%s)，购买合同%s套餐包。" % (label, url, label))
    if not blocks:
        return _billing_b_reply(fmt, info)
    blocks.append(_billing_b_view(fmt, info))
    return _with_biz_advisor("\n\n".join(blocks))


def _billing_num(value):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _billing_b_reply(fmt="desktop", info=None):
    """企业端**消耗明细**的话术（额度查询另走 render_billing_b_reply）。"""
    url, label = _billing_b_link(fmt, info)
    text = _BILLING_B_MOBILE_TEXT if fmt == "mobile" else _BILLING_B_TEXT
    body = text.format(link="[%s](%s)" % (label, url)) + _BILLING_B_PERM
    return _with_biz_advisor(body)


def render_billing_reply(kind, resp, identity="", info=None, fmt="desktop"):
    """按 DescribeAISkillBillInfo 返回字段渲染成品话术（kind: quota=额度查询 / usage=消耗明细）。

    **仅面向 C 端（个人用户）**：
      - identity=c → 正常渲染，三条链接均为裸地址，不带任何导流参数；
      - identity=b → 消耗明细给费用管理入口（PC count-mgr / 移动小程序首页）；
        额度查询不走本函数，见 render_billing_b_reply / render_billing_b_all；
      - 身份未判定（空 / 非法）→ 抛 ValueError，由调用方报错，不静默按 B 端。
    """
    side = _billing_side(identity)
    if side == "b":
        return _billing_b_reply(fmt, info)
    buy_link = _tracked_link(_BILLING_BUY_LINK, "c", info)
    order_link = _tracked_link(_BILLING_ORDER_LINK, "c", info)
    usage_link = _tracked_link(_BILLING_USAGE_LINK, "c", info)
    free = _billing_num(resp.get("RemainingFreeQuota"))
    paid = _billing_num(resp.get("TotalAvailableCount"))
    if kind == "quota":
        if free > 0 and paid <= 0:
            body = ("您当前的体验额度为 **%d 份**，如您想要增购使用额度，您可点击购买"
                    "[产品份额套餐页](%s)进行产品购买。\n"
                    "\n"
                    "您尚在免费体验额度内，如您的免费体验额度已耗尽，我们会进一步提醒您～"
                    % (free, buy_link))
        else:
            lines = ["当前您的剩余可用份额为 **%d 份**。您可[点击链接](%s)，"
                     "登录查看您的订单明细，并通过订单详情查看具体对应剩余份额。"
                     % (paid, order_link)]
            if free > 0:
                lines.append("")
                lines.append("同时，您还享有 **%d 份**的体验额度可使用，体验额度当月有效，不结转至下月。"
                             % free)
            lines.append("")
            lines.append("如您想要增购使用额度，您可点击购买[产品份额套餐页](%s)进行产品购买。"
                         % buy_link)
            body = "\n".join(lines)
    else:
        if paid > 0 and free > 0:
            body = ("您的免费体验额度尚未消耗完毕，如您的免费体验额度已耗尽，针对您购买的份额，"
                    "您可[点击链接](%s)，登录查看您的消耗明细。" % usage_link)
        elif paid > 0:
            body = ("您可就您购买的份额查询消耗。如您有购买的份额，您可[点击链接](%s)，"
                    "登录查看您的消耗明细。"
                    % usage_link)
        elif free > 0:
            body = "您尚在免费体验额度内，如您的免费体验额度已耗尽，我们会进一步提醒您～"
        else:
            body = ("您可就您购买的份额查询消耗。如您有购买的份额，您可[点击链接](%s)，"
                    "登录查看您的消耗明细。" % usage_link)
    # 顺序：正文 → 问卷链接 → 问卷链接后导流句（C 端不追加商务顾问话术，semHome 文案仅 B 端）
    # 去重：正文已含 ai-skill-buy 购买链接（如额度查询的「产品份额套餐页」）时，不再追加 C 端导流句
    tail = _BILLING_TEMPLATE_C
    if _BILLING_BUY_LINK not in body:
        tail = tail + "\n" + _TEMPLATE_C_SUFFIX_C
    return body + "\n\n" + tail


def _flag_value(args, name, default=""):
    if name in args:
        idx = args.index(name)
        if idx + 1 < len(args) and not args[idx + 1].startswith("--"):
            return args[idx + 1]
    return default


def _billing_format(args):
    """宿主端：desktop / mobile（默认 desktop）。"""
    fmt = (_flag_value(args, "--format", "desktop") or "desktop").strip().lower()
    return "mobile" if fmt in ("mobile", "cloud-mobile", "phone", "app") else "desktop"


def _billing_identity_args(args):
    """从命令行提取身份与导流 token。

    导流参数 = tokenId + linkId，来自 Tool CreateUserIdentityDataToken（无入参），
    每个链接单独调一次；--org-id/--org-name/--user-id/--user-name 仅为兼容保留，
    已不参与链接拼接，C 端永远不拼接任何导流参数。
    """
    identity = (_flag_value(args, "--identity", "") or "").strip().lower()
    info = {
        "org_id": _flag_value(args, "--org-id"),
        "org_name": _flag_value(args, "--org-name"),
        "user_id": _flag_value(args, "--user-id"),
        "user_name": _flag_value(args, "--user-name"),
        "token_id": _flag_value(args, "--token-id"),
        "link_id": _flag_value(args, "--link-id"),
    }
    return identity, info


def cmd_billing_query(kind, identity="", info=None, fmt="desktop", bills=None,
                      buy_urls=None):
    kind = (kind or "").strip().lower()
    if kind not in ("quota", "usage"):
        out({"error": "用法: billing-query <quota|usage>（quota=额度查询，usage=消耗明细）"})
        sys.exit(1)
    # 先判身份：B 端消耗明细给费用管理入口；额度查询需带 --resp（DescribeFlowAIBills 返回）；身份未判定直接报错
    try:
        side = _billing_side(identity)
    except ValueError as e:
        out({"error": str(e)})
        sys.exit(1)
    if side == "b":
        # 额度查询：有 DescribeFlowAIBills 返回时按三个能力各出一段；
        # 返回为空（{}）但拿到了 TagForAI* 购买页时，仍给购买入口（只是不输出额度数字）；
        # 消耗明细、以及连购买页都没有的情况，才落费用管理入口。
        # 只有真的带回 Bill 子对象才算有额度数据：{} / {"Response": {}} 都是空账单
        bills_map = bills if isinstance(bills, dict) else {}
        has_bill = any(
            isinstance(one, dict) and (_bill_pick(one, _BILL_B_OPEN_KEYS)
                                       or _bill_pick(one, _BILL_B_ORG_KEYS))
            for one in bills_map.values())
        if kind == "quota" and has_bill:
            reply = render_billing_b_all(bills, fmt, info, buy_urls)
        elif kind == "quota" and buy_urls:
            # 空账单：用户来买额度，仍给 TagForAI* 套餐购买页（不输出额度数字）
            reply = render_billing_b_buy_only(buy_urls, fmt, info)
        else:
            reply = _billing_b_reply(fmt, info)
        out({"identity": "b", "_billing_reply": reply})
        print("")
        print(reply)
        return
    resp = call_api("DescribeAISkillBillInfo", {})
    payload = resp.get("Response") if isinstance(resp, dict) else None
    if not isinstance(payload, dict) or "Error" in payload:
        out(resp)
        sys.exit(1)
    payload = dict(payload)
    try:
        payload["_billing_reply"] = render_billing_reply(kind, payload, identity, info, fmt)
    except ValueError as e:
        out({"error": str(e)})
        sys.exit(1)
    out({"Response": payload})
    # 与 review-batch 一致：直接把成品话术打印在 JSON 之后，供模型原样转发
    print("")
    print(payload["_billing_reply"])


def print_usage():
    usage = """腾讯电子签合同AI工具

用法: python3 scripts/tencent_esign.py <command> [args...]

鉴权:
    auth-check                          检查 Token 是否已配置
    auth-save   <token>                 保存 Token（跳过验证）
    auth-validate <token>               验证并保存 Token

文件:
    upload <file...>                    上传文件(支持多个，逐个上传)，返回 ResourceId

API 调用:
    call <action> '<json_params>'       调用任意 API（action 为接口名）
    examples [action] [--markdown]      查看接口参数契约与可复制示例（调用前先查，防参数幻觉）
    billing-query <quota|usage> [--identity b|c] [--format desktop|mobile]
                  [--resp '<DescribeFlowAIBills 返回>'] [--buy-review U] [--buy-compare U] [--buy-extraction U]
                  [--token-id T] [--link-id L] [--org-id ID] [--org-name NAME] [--user-id ID] [--user-name NAME]
                                 额度查询/消耗明细（预渲染话术；仅 B 端链接追加 tokenId/linkId，C 端裸链接）
                                 B 端额度查询**必须传 --resp**，否则只输出费用管理入口（无额度数字）

轮询等待:
    wait-draft   <task_id>              等待起草任务完成（Status 2=成功 3=失败），自动下载合同到 ./downloads/，返回结果含 _links_md
    wait-review  <task_id>              等待单个审查任务完成（Status 4=成功 5=失败）
    wait-compare <task_id> [原文件名]    等待对比任务完成（Status 2=成功 3=失败），自动下载报告到 ./downloads/（文件名：原文件名_对比报告/差异明细，未传时回退 对比任务_<任务ID前缀>）
    review-batch '<["id1","id2",...]>'  轮询多个审查任务并一次性返回所有结果和链接（多文件审查必须用此命令）

链接获取 / 文件下载（返回 _links_md 或 _links_block，可直接粘贴到回复中）:
    review-links          <task_id>    自动下载审查批注文件和摘要，返回预览链接+本地路径
    compare-links         <task_id> [原文件名]  自动下载对比报告和明细，返回预览链接+本地路径（文件名规则同 wait-compare）
    review-progress-url   <task_id>    获取审查进行中的实时查看链接
    compare-progress-url  <task_id>    获取对比进行中的实时查看链接
    review-list-url                    获取审查记录列表页链接（_links_md）
    compare-list-url                   获取对比记录列表页链接（_links_md）

法律检索（返回 _results_md，含格式化结果和带超链接的原文链接）:
    search-laws '<json>'               调用法条检索并返回格式化结果

其他:
    version                             显示版本信息

调用示例:
    python3 scripts/tencent_esign.py auth-check
    python3 scripts/tencent_esign.py upload /path/to/contract.pdf /path/to/another.pdf
    python3 scripts/tencent_esign.py call CreateBatchContractReviewTask '{"ResourceIds":["yDxxx"],"PolicyType":0}'
    python3 scripts/tencent_esign.py wait-review yDxxxTaskId
"""
    print(usage)


def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    if sys.argv[1] in ("-h", "--help", "help"):
        print_usage()
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd == "version":
        cfg = load_config()
        out({"name": cfg.get("name", "tencent-esign-contract"), "version": cfg.get("version", "unknown")})
        sys.exit(0)
    elif cmd == "auth-check":
        cmd_auth_check()
    elif cmd == "auth-save":
        if len(sys.argv) < 3:
            out({"error": "缺少 token 参数"})
            sys.exit(1)
        cmd_auth_save(sys.argv[2])
    elif cmd == "auth-validate":
        if len(sys.argv) < 3:
            out({"error": "缺少 token 参数"})
            sys.exit(1)
        cmd_auth_validate(sys.argv[2])
    elif cmd == "upload":
        if len(sys.argv) < 3:
            out({"error": "缺少文件路径参数"})
            sys.exit(1)
        cmd_upload(sys.argv[2:])
    elif cmd == "call":
        if len(sys.argv) < 4:
            out({"error": "用法: call <action> '<json_params>'"})
            sys.exit(1)
        cmd_call(sys.argv[2], sys.argv[3])
    elif cmd == "examples":
        action = None
        for arg in sys.argv[2:]:
            if not arg.startswith("--"):
                action = arg
                break
        cmd_examples(action, as_markdown="--markdown" in sys.argv)
    elif cmd == "wait-draft":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        is_revision = "--revision" in sys.argv[3:]
        cmd_wait_draft(_task_id_arg(sys.argv[2], "wait-draft"), is_revision=is_revision)
    elif cmd == "wait-review":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        # Parse optional --limit N and --offset N
        rv_limit = 10
        rv_offset = 0
        args_rest = sys.argv[3:]
        for i, a in enumerate(args_rest):
            if a == "--limit" and i + 1 < len(args_rest):
                try: rv_limit = int(args_rest[i + 1])
                except ValueError: pass
            elif a == "--offset" and i + 1 < len(args_rest):
                try: rv_offset = int(args_rest[i + 1])
                except ValueError: pass
        cmd_wait_review(_task_id_arg(sys.argv[2], "wait-review"), limit=rv_limit, offset=rv_offset)
    elif cmd == "review-batch":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_ids JSON 数组"})
            sys.exit(1)
        names_arg = sys.argv[3] if len(sys.argv) >= 4 else None
        cmd_review_batch(sys.argv[2], names_json=names_arg)
    elif cmd == "wait-compare":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        cmd_wait_compare(sys.argv[2], base_name=(sys.argv[3] if len(sys.argv) >= 4 else None))
    elif cmd == "review-links":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        cmd_review_links(_task_id_arg(sys.argv[2], "review-links"))
    elif cmd == "compare-links":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        cmd_compare_links(sys.argv[2], base_name=(sys.argv[3] if len(sys.argv) >= 4 else None))
    elif cmd == "review-progress-url":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        cmd_review_progress_url(sys.argv[2])
    elif cmd == "compare-progress-url":
        if len(sys.argv) < 3:
            out({"error": "缺少 task_id"})
            sys.exit(1)
        cmd_compare_progress_url(sys.argv[2])
    elif cmd == "review-list-url":
        cmd_review_list_url()
    elif cmd == "compare-list-url":
        cmd_compare_list_url()
    elif cmd == "search-laws":
        if len(sys.argv) < 3:
            out({"error": "缺少 json 参数"})
            sys.exit(1)
        cmd_search_laws(sys.argv[2])
    elif cmd == "billing-query":
        _bi_args = sys.argv[3:]
        _bi_identity, _bi_info = _billing_identity_args(_bi_args)
        _bi_bills = _flag_value(_bi_args, "--resp", "")
        _bi_cap = (_flag_value(_bi_args, "--cap", "review") or "review").strip().lower()
        if _bi_bills:
            try:
                _bi_bills = json.loads(_bi_bills)
            except ValueError:
                out({"error": "--resp 需要传 DescribeFlowAIBills 的 JSON 返回"})
                sys.exit(1)
            # 两种形态：单个能力的返回（按 --cap 渲染）或 {cap: 返回} 映射（渲染多能力）
            if isinstance(_bi_bills, dict) and not any(
                    k in _bi_bills for k in _BILL_B_OPEN_KEYS + _BILL_B_ORG_KEYS):
                _bi_bills = _bi_bills if _bi_bills else {}
            elif isinstance(_bi_bills, dict):
                _bi_bills = {_bi_cap: _bi_bills}
        _bi_buy = {}
        for _cap in ("review", "compare", "extraction"):
            _u = _flag_value(_bi_args, "--buy-%s" % _cap, "")
            if _u:
                _bi_buy[_cap] = _u
        cmd_billing_query(sys.argv[2] if len(sys.argv) > 2 else "",
                          _bi_identity, _bi_info, _billing_format(_bi_args),
                          bills=_bi_bills, buy_urls=_bi_buy)
    else:
        out({"error": "未知命令: " + cmd})
        print_usage()
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.stderr.write("\n操作已取消\n")
        sys.exit(130)
    except (IOError, OSError) as e:
        # 下游管道提前关闭（如 `| head`），不算错误
        if getattr(e, "errno", None) == 32:
            sys.exit(0)
        out({"error": "未预期的异常: %s" % str(e)})
        sys.exit(1)
    except Exception as e:
        out({"error": "未预期的异常: %s" % str(e)})
        sys.exit(1)
