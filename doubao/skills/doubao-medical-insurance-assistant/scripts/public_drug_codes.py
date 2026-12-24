#!/usr/bin/env python3
"""One bounded, unauthenticated query of NHSA's public drug-code web page.

This is the page's observed web-query protocol, not an official open-API
contract. No login, CAPTCHA handling, retries, or automatic pagination.
Read a single JSON inputs object from stdin when run as a standalone script.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import queue
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

PUBLIC_URL = "https://code.nhsa.gov.cn/yp/toPublicList3.html"
ENDPOINT = "https://code.nhsa.gov.cn/yp/stdGoodsPublic/getStdGoodsPublicData.html"
MAX_INPUT_BYTES = 16384
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
SOCKET_TIMEOUT_SECONDS = 8
TOTAL_TIMEOUT_SECONDS = 20
MAX_PAGE = 100
MAX_ROWS = 15
FILTERS = {"registeredProductName", "goodsCode", "companyNameSc", "approvalCode"}
PUBLIC_FIELDS = (
    "goodsCode", "goodsCodeHistory", "approvalCode", "oldApprovalCode",
    "goodsStandardCode", "registeredProductName", "goodsName",
    "registeredMedicinemodel", "registeredOutlook", "realityMedicinemodel",
    "realityOutlook", "companyNameSc", "listingHolder", "materialName",
    "factor", "minUnit", "unit", "productInsuranceType", "productCode",
    "productName", "productMedicinemodel", "productRemark", "version",
    "dataSouce", "marketState",
)
_request_lock = threading.Lock()
FIELD_LABELS = {
    "goodsCode": "医保药品分类与代码（具体品规）",
    "goodsStandardCode": "药品本位码",
    "approvalCode": "药品批准文号",
    "productCode": "医保目录编号（不是药品本位码）",
    "productInsuranceType": "目录映射类别（不等于该商品可报销）",
    "productRemark": "目录支付限定（仍需核对适用目录及产品）",
    "factor": "包装换算数量",
    "minUnit": "最小制剂单位",
    "unit": "包装单位",
}


def _outcome(status, error_code=None):
    """Describe only the observed query result, never its unverified cause."""
    completed = status in {"ok", "ambiguous", "no_match", "page_out_of_range"}
    messages = {
        "ok": "本次查询返回一条候选记录，仍需核对产品身份。",
        "ambiguous": "本次查询有多个匹配候选；本页不能代表全部产品或全部规格。",
        "no_match": "本次查询正常完成，但未找到符合本次条件的记录。",
        "page_out_of_range": "存在匹配记录，但所请求的页码超出结果范围。",
    }
    message = messages.get(status, "本次未取得可用查询结果，是否有匹配记录尚未确认。")
    if error_code == "timeout":
        message = "本次查询超时，未取得结果；不能判断是否有匹配记录。"
    elif status == "access_required":
        message = "本次查询遇到访问验证，未取得结果；不能判断是否有匹配记录。"
    return {
        "query_completed": completed,
        "matching_records": ("none_for_these_filters" if status == "no_match" else
                             "present" if completed else "unknown"),
        "failure_cause": "not_applicable" if completed else "not_established",
        "summary": message,
        "interpretation_limit": "各次查询分别判断；名称差异或其他来源找到记录，均不能证明先前超时的原因或数据同步状态。",
    }


class QueryError(ValueError):
    def __init__(self, code, message, status="error"):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _source():
    return {"url": PUBLIC_URL, "endpoint": ENDPOINT,
            "access_method": "public_web_query_protocol",
            "official_open_api_verified": False}


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _integer(value, name, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise QueryError("invalid_integer", f"{name} must be an integer from {minimum} to {maximum}.")
    return value


def _validate_inputs(inputs):
    if not isinstance(inputs, dict):
        raise QueryError("invalid_input", "Expected a JSON inputs object.")
    if inputs.keys() - FILTERS - {"page", "rows"}:
        raise QueryError("invalid_fields", "Only public product filters, page and rows are accepted; personal fields are not accepted.")
    filters = {}
    for key in sorted(FILTERS & inputs.keys()):
        value = inputs[key]
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 200 or len(value) > 200:
            raise QueryError("invalid_text", f"{key} must be nonempty text of at most 200 characters.")
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise QueryError("invalid_text", "Product filters cannot contain control characters.")
        filters[key] = value.strip()
    if not filters:
        raise QueryError("missing_identity_filter", "Provide a drug name, product code, manufacturer or approval number; unfiltered collection is not supported.")
    return {**filters, "page": _integer(inputs.get("page", 1), "page", 1, MAX_PAGE),
            "rows": _integer(inputs.get("rows", 15), "rows", 1, MAX_ROWS)}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise QueryError("interactive_access_required", "The public service redirected the request; open its public page manually.", "access_required")


def _fetch(request, opener=None):
    """Bound caller wall time even if DNS or a slow response stalls urllib.

    A daemon worker owns and closes the response. On deadline it is told to
    stop; each socket operation also has an 8-second timeout. A process-local
    lock prevents abandoned workers from accumulating on repeated calls.
    """
    if not _request_lock.acquire(blocking=False):
        raise QueryError("query_in_progress", "One public query is already active; no additional request was sent.")
    result = queue.Queue(maxsize=1)
    stop = threading.Event()
    deadline = time.monotonic() + TOTAL_TIMEOUT_SECONDS

    def worker():
        try:
            open_request = opener or urllib.request.build_opener(_NoRedirect()).open
            with open_request(request, timeout=SOCKET_TIMEOUT_SECONDS) as response:
                content_type = response.headers.get("Content-Type", "").lower()
                if "text/html" in content_type:
                    raise QueryError("interactive_access_required", "The service returned an HTML page; use the public page manually.", "access_required")
                encoding = response.headers.get("Content-Encoding", "identity").lower()
                if encoding not in {"", "identity"}:
                    raise QueryError("invalid_response", "Unexpected response encoding; no result was interpreted.")
                length = response.headers.get("Content-Length")
                if length and length.isdigit() and int(length) > MAX_RESPONSE_BYTES:
                    raise QueryError("response_too_large", "The public response exceeded its size limit.")
                chunks, length_read = [], 0
                reader = getattr(response, "read1", response.read)
                while True:
                    if stop.is_set() or time.monotonic() >= deadline:
                        raise QueryError("timeout", "The public query exceeded its total time budget.")
                    chunk = reader(min(65536, MAX_RESPONSE_BYTES + 1 - length_read))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    length_read += len(chunk)
                    if length_read > MAX_RESPONSE_BYTES:
                        raise QueryError("response_too_large", "The public response exceeded its size limit.")
                result.put((b"".join(chunks), None))
        except urllib.error.HTTPError as exc:
            code = "interactive_access_required" if exc.code in {401, 403, 429} or 300 <= exc.code < 400 else "http_error"
            status = "access_required" if code == "interactive_access_required" else "error"
            result.put((None, QueryError(code, f"Public service returned HTTP {exc.code}; no retry or bypass attempted.", status)))
            if exc.fp is not None:
                try:
                    exc.close()
                except OSError:
                    pass
        except TimeoutError:
            result.put((None, QueryError("timeout", "The public query timed out; no search conclusion is available.")))
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                result.put((None, QueryError("timeout", "The public query timed out; no search conclusion is available.")))
            else:
                result.put((None, QueryError("network_error", "Public request failed; no search conclusion is available.")))
        except OSError:
            result.put((None, QueryError("network_error", "Public request failed; no search conclusion is available.")))
        except QueryError as exc:
            result.put((None, exc))
        except Exception:
            result.put((None, QueryError("invalid_response", "Unexpected transport response; no search conclusion is available.")))
        finally:
            _request_lock.release()

    thread = threading.Thread(target=worker, name="nhsa-public-query", daemon=True)
    try:
        thread.start()
    except RuntimeError:
        _request_lock.release()
        raise QueryError("network_error", "Could not start the bounded public request.") from None
    try:
        body, error = result.get(timeout=max(0.001, deadline - time.monotonic()))
    except queue.Empty:
        stop.set()
        raise QueryError("timeout", "The public query exceeded its total time budget; no retry was sent.") from None
    if error:
        raise error
    return body


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise QueryError("duplicate_field", "Duplicate JSON fields are ambiguous.")
        value[key] = item
    return value


def _challenge(value):
    pending, visited = [value], 0
    while pending:
        item = pending.pop()
        visited += 1
        if visited > 10000:
            raise QueryError("invalid_response", "Public response structure exceeded its inspection budget.")
        if isinstance(item, dict):
            if str(item.get("code", "")) in {"9001", "401", "403", "429"} or str(item.get("operationType", "")).lower() == "nextconfirm":
                return True
            if any(item.get(key) is True for key in ("requiresCaptcha", "captchaRequired", "loginRequired", "needLogin")):
                return True
            messages = " ".join(str(item.get(key, "")) for key in ("msg", "message", "errorMessage")).lower()
            if any(marker in messages for marker in ("captcha", "验证码", "请先登录", "login required", "验证后")):
                return True
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return False


def _reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


def _source_integer(data, name):
    value = data.get(name)
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,9}", value):
        value = int(value)
    return _integer(value, f"response.{name}", 0, 100000000)


def _parse(body, params):
    try:
        raw = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise QueryError("invalid_response", "Public response is not UTF-8 JSON.") from None
    if raw.lstrip().startswith("<"):
        raise QueryError("interactive_access_required", "The public service returned HTML; open its public page manually.", "access_required")
    try:
        data = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise QueryError("invalid_response", "Public response is not an unambiguous JSON result.") from None
    if not isinstance(data, dict):
        raise QueryError("invalid_response", "Expected a public table result object.")
    if _challenge(data):
        raise QueryError("interactive_access_required", "The public service requested verification; no bypass attempted.", "access_required")
    # The observed web protocol uses code=0 with success=false for valid tables.
    if type(data.get("code")) not in {int, str} or str(data["code"]) != "0" or any(data.get(key) not in (None, "", False, 0) for key in ("error", "errorCode")):
        raise QueryError("service_error", "The service did not return the observed successful table code.")
    try:
        records, pages, returned_page = (_source_integer(data, key) for key in ("records", "total", "page"))
    except QueryError:
        raise QueryError("invalid_response", "The public table pagination schema changed.") from None
    rows = data.get("rows")
    if not isinstance(rows, list) or len(rows) > params["rows"] or any(not isinstance(row, dict) for row in rows):
        raise QueryError("invalid_response", "Public rows are missing, malformed or exceed the requested limit.")
    if any(not all(isinstance(row.get(key), str) and row[key].strip() for key in ("goodsCode", "registeredProductName")) for row in rows):
        raise QueryError("invalid_response", "A product candidate lacks recognizable code and name fields.")
    if any(isinstance(row.get(key), (dict, list)) for row in rows for key in PUBLIC_FIELDS):
        raise QueryError("invalid_response", "A public product field changed to an unsupported nested structure.")
    if pages != math.ceil(records / params["rows"]):
        raise QueryError("invalid_response", "Record count and total pages are inconsistent.")
    if (records and returned_page != params["page"]) or (not records and returned_page not in {0, params["page"]}):
        raise QueryError("invalid_response", "The returned page does not match the requested page.")
    expected = max(0, min(params["rows"], records - (params["page"] - 1) * params["rows"]))
    if len(rows) != expected:
        raise QueryError("incomplete_response", "Returned candidates do not match pagination; no absence conclusion is available.")
    return records, pages, returned_page, rows


def _display_row(row):
    """Project source identity fields without merging products or inferring packaging."""
    return {
        "药品名称": row.get("registeredProductName"),
        "医保品规码": row.get("goodsCode"),
        "代码字符数": len(row["goodsCode"]),
        "批准文号": row.get("approvalCode"),
        "生产企业": row.get("companyNameSc"),
        "上市许可持有人": row.get("listingHolder"),
        "注册剂型": row.get("registeredMedicinemodel"),
        "注册规格": row.get("registeredOutlook"),
        "包装换算数量": row.get("factor"),
        "最小制剂单位": row.get("minUnit"),
        "包装单位": row.get("unit"),
    }


def drug_codes(inputs: dict, *, opener=None) -> dict:
    params = _validate_inputs(inputs)
    queried_at = _now()
    url = ENDPOINT + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Accept-Encoding": "identity"}, method="GET")
    records, pages, returned_page, rows = _parse(_fetch(request, opener), params)
    return {
        "status": "no_match" if not records else ("page_out_of_range" if not rows else ("ambiguous" if records > 1 else "ok")),
        "title": "国家医保药品分类与代码公开查询：品规码候选",
        "source": {**_source(), "query_url": url}, "queried_at": queried_at, "query": params,
        "display_rows": [_display_row(row) for row in rows],
        "pagination": {"page": returned_page, "requested_page": params["page"], "rows_per_page": params["rows"],
                       "records": records, "total_pages": pages, "returned_rows": len(rows), "paginated": pages > 1,
                       "has_next_page": params["page"] < pages,
                       "next_page_within_query_budget": params["page"] < min(pages, MAX_PAGE), "automatic_pagination": False},
        "identity_status": "candidate_only" if rows else "unresolved",
        "items": [{key: row.get(key) for key in PUBLIC_FIELDS} for row in rows],
        "field_labels": dict(FIELD_LABELS),
        "absence_conclusion_supported": False, "reimbursement_decision": "not_assessed",
        "warnings": ["display_rows 逐条保留代码和包装身份；字符数只是实际值计数，不代表代码规则或有效性校验。代码不可按前缀合成，同一批准文号下的不同包装不能合并。",
                     "完整保留本页产品候选；需核对药名、厂家、剂型、规格、包装和批准信息，单条命中也不是身份终审。",
                     "公开编码和目录映射不等于个人可报销；未命中不能证明目录外或产品不存在。",
                     "仅查询指定的一页；网页查询协议可能变化，未经核实为官方开放 API。",
                     "返回字段是公开产品身份和目录映射信息，不作为用法用量、适应症或诊疗依据。"],
    }


def execute(inputs: dict, *, opener=None) -> dict:
    result = {"schema_version": "1.0", "operation": "drug_codes", "queried_at": _now(), "source": _source()}
    try:
        result.update(drug_codes(inputs, opener=opener))
    except QueryError as exc:
        result.update(status=exc.status, error={"code": exc.code, "message": exc.message},
                      absence_conclusion_supported=False, reimbursement_decision="not_assessed")
    result["query_outcome"] = _outcome(result["status"], result.get("error", {}).get("code"))
    return result


def main():
    try:
        body = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(body) > MAX_INPUT_BYTES:
            raise QueryError("input_too_large", "Input exceeded the bounded input size.")
        inputs = json.loads(body, object_pairs_hook=_unique_object)
        result = execute(inputs)
    except (QueryError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        result = {"schema_version": "1.0", "operation": "drug_codes", "queried_at": _now(), "source": _source(),
                  "status": "error", "error": {"code": getattr(exc, "code", "invalid_json"),
                  "message": getattr(exc, "message", "Provide one valid JSON inputs object.")},
                  "absence_conclusion_supported": False, "reimbursement_decision": "not_assessed"}
    from insurance_response import compact_response
    print(json.dumps(compact_response(result), ensure_ascii=False, allow_nan=False, separators=(",", ":")))
    return 1 if result["status"] in {"error", "access_required"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
