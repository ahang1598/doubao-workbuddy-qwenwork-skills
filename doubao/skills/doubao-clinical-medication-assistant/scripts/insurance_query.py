#!/usr/bin/env python3
"""Bounded NHSA product-code lookup and source-page catalogue text search.

Read one JSON object from stdin. No login, credentials, challenge bypass,
automatic pagination, prescribing evidence or reimbursement adjudication.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request


PUBLIC_URL = "https://code.nhsa.gov.cn/yp/toPublicList3.html"
ENDPOINT = "https://code.nhsa.gov.cn/yp/stdGoodsPublic/getStdGoodsPublicData.html"
INDEX_PATH = Path(__file__).resolve().parents[1] / "assets" / "nhsa_2025_catalog_index.json"
MAX_INPUT_BYTES = 65536
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_INDEX_BYTES = 50 * 1024 * 1024
TIMEOUT_SECONDS = 20
FILTERS = {"registeredProductName", "goodsCode", "companyNameSc", "approvalCode"}
DOCUMENTS = {"basic_2025", "commercial_2025"}
# Keep source fields distinct; never infer a code system from code length.
PUBLIC_FIELDS = (
    "goodsCode", "goodsCodeHistory", "approvalCode", "oldApprovalCode",
    "goodsStandardCode", "registeredProductName", "goodsName",
    "registeredMedicinemodel", "registeredOutlook", "realityMedicinemodel",
    "realityOutlook", "companyNameSc", "listingHolder", "materialName",
    "factor", "minUnit", "unit", "productInsuranceType", "productCode",
    "productName", "productMedicinemodel", "productRemark", "version",
    "dataSouce", "marketState",
)


class QueryError(ValueError):
    def __init__(self, code, message, status="error"):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def fields(value, required=(), optional=()):
    if not isinstance(value, dict):
        raise QueryError("invalid_input", "Expected a JSON object.")
    if set(required) - value.keys() or value.keys() - set(required) - set(optional):
        raise QueryError("invalid_fields", "Check required fields and remove unsupported fields.")


def text(value, field, limit=200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise QueryError("invalid_text", f"{field} must be nonempty text of at most {limit} characters.")
    return value.strip()


def integer(value, field, minimum=0, maximum=None):
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        raise QueryError("invalid_integer", f"Invalid integer for {field}.")
    return value


def normalize(value):
    return "".join(unicodedata.normalize("NFKC", value).casefold().split())


def iso_date(value, field):
    try:
        if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
            raise ValueError
        return dt.date.fromisoformat(value)
    except ValueError:
        raise QueryError("invalid_date", f"{field} must be a valid YYYY-MM-DD date.") from None


def challenge(value):
    if isinstance(value, dict):
        if str(value.get("code", "")) == "9001" or str(value.get("operationType", "")).lower() == "nextconfirm":
            return True
        return any(challenge(item) for item in value.values())
    return isinstance(value, list) and any(challenge(item) for item in value)


def source_integer(data, name):
    value = data.get(name)
    if isinstance(value, str) and re.fullmatch(r"\d+", value):
        value = int(value)
    if type(value) is not int or value < 0:
        raise QueryError("invalid_response", f"Official response lacks a valid {name}.")
    return value


def drug_codes(inputs, opener=None):
    fields(inputs, optional=FILTERS | {"page", "rows"})
    filters = {key: text(inputs[key], key) for key in sorted(FILTERS & inputs.keys())}
    if not filters:
        raise QueryError("missing_identity_filter", "Provide a drug name, explicit drug code, manufacturer or approval number.")
    page = integer(inputs.get("page", 1), "page", 1)
    size = integer(inputs.get("rows", 15), "rows", 1, 15)
    params = {**filters, "page": page, "rows": size}
    url = ENDPOINT + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}, method="GET")
    try:
        with (opener or urllib.request.urlopen)(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code in {401, 403}:
            raise QueryError("interactive_access_required", "Use the official page to complete access requirements; no bypass attempted.", "access_required") from None
        raise QueryError("http_error", f"Official service returned HTTP {exc.code}; search did not complete.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise QueryError("network_error", "Official request failed or timed out; no search conclusion is available.") from None
    if len(body) > MAX_RESPONSE_BYTES:
        raise QueryError("response_too_large", "Official response exceeded the bounded response size.")
    try:
        raw = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise QueryError("invalid_response", "Official response is not UTF-8 JSON.") from None
    if raw.lstrip().startswith("<"):
        raise QueryError("interactive_access_required", "Official endpoint returned an HTML access page; open the public page manually.", "access_required")
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, RecursionError):
        raise QueryError("invalid_response", "Official response was not a readable JSON result.") from None
    if not isinstance(data, dict):
        raise QueryError("invalid_response", "Expected an official result object.")
    if challenge(data):
        raise QueryError("interactive_access_required", "Official service requested verification; no bypass attempted.", "access_required")
    # The observed public endpoint returns success=false even for valid code=0 tables.
    if str(data.get("code", "0")) != "0":
        raise QueryError("service_error", "Official service returned an unsuccessful response code.")
    records, pages, returned_page = (source_integer(data, key) for key in ("records", "total", "page"))
    rows = data.get("rows")
    if not isinstance(rows, list) or len(rows) > size or any(not isinstance(row, dict) for row in rows):
        raise QueryError("invalid_response", "Official response has invalid rows or exceeded the requested row limit.")
    if any(not any(isinstance(row.get(key), str) and row[key].strip() for key in ("goodsCode", "registeredProductName")) for row in rows):
        raise QueryError("invalid_response", "Official result rows lack recognizable drug identity fields.")
    if records < len(rows) or (rows and returned_page != page):
        raise QueryError("invalid_response", "Official row count or page does not match the requested result.")
    if records and not rows and page <= pages:
        raise QueryError("incomplete_response", "Expected result rows are missing; do not interpret this as no match.")
    if records == 0:
        status = "no_match"
    elif not rows:
        status = "page_out_of_range"
    else:
        status = "ambiguous" if records > 1 else "ok"
    return {
        "status": status,
        "title": "国家医保药品分类与代码公开查询：品规码候选",
        "source": {"url": PUBLIC_URL, "endpoint": ENDPOINT, "query_url": url},
        "query": params,
        "pagination": {"page": returned_page, "requested_page": page, "rows_per_page": size,
                       "records": records, "total_pages": pages, "returned_rows": len(rows),
                       "paginated": pages > 1, "has_next_page": page < pages},
        "identity_status": "candidate_only" if rows else "unresolved",
        "items": [{key: row.get(key) for key in PUBLIC_FIELDS} for row in rows],
        "absence_conclusion_supported": False,
        "reimbursement_decision": "not_assessed",
        "warnings": ["保留全部返回候选；单条命中仍需核对实际剂型、规格、包装及批准身份。",
                     "公开编码及目录映射不等于患者可报销；未命中不证明目录外或药品不存在。",
                     "本次只查询指定一页；接口用法用量和适应症字段未作为药学依据输出。"],
    }


def catalog(inputs, index_path=None):
    fields(inputs, {"q"}, {"document", "max_pages", "service_date"})
    query = text(inputs["q"], "q")
    needle = normalize(query)
    if len(needle) < 2:
        raise QueryError("query_too_short", "Catalogue query needs at least two normalized non-whitespace characters.")
    document = inputs.get("document")
    if document is not None and (not isinstance(document, str) or document not in DOCUMENTS):
        raise QueryError("invalid_document", "document must be basic_2025 or commercial_2025.")
    maximum = integer(inputs.get("max_pages", 3), "max_pages", 1, 10)
    service_date = iso_date(inputs["service_date"], "service_date") if "service_date" in inputs else None
    try:
        with Path(index_path or INDEX_PATH).open("rb") as handle:
            body = handle.read(MAX_INDEX_BYTES + 1)
        if len(body) > MAX_INDEX_BYTES:
            raise QueryError("invalid_index", "Bundled catalogue index exceeds its size limit.")
        index = json.loads(body)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise QueryError("index_unavailable", "Bundled catalogue index is missing or unreadable; no catalogue conclusion is available.") from None
    if not isinstance(index, dict) or not isinstance(index.get("metadata"), dict) or not isinstance(index.get("documents"), list):
        raise QueryError("invalid_index", "Bundled catalogue index has an unsupported structure.")
    docs = index["documents"]
    if any(not isinstance(doc, dict) or not isinstance(doc.get("id"), str) or doc["id"] not in DOCUMENTS for doc in docs):
        raise QueryError("invalid_index", "Bundled catalogue index contains invalid document entries.")
    selected = [doc for doc in docs if document is None or doc["id"] == document]
    if not selected or len({doc["id"] for doc in selected}) != len(selected):
        raise QueryError("invalid_index", "Requested catalogue document is absent or duplicated.")
    matches, sources, mismatches = [], [], []
    for doc in selected:
        if not all(isinstance(doc.get(key), str) and doc[key] for key in ("title", "source_url", "effective_from", "sha256")) or not isinstance(doc.get("pages"), list):
            raise QueryError("invalid_index", "Catalogue source identity or page text is incomplete.")
        effective = iso_date(doc["effective_from"], "effective_from")
        if service_date and service_date < effective:
            mismatches.append(doc["id"])
        sources.append({key: doc[key] for key in ("id", "title", "source_url", "effective_from", "sha256")})
        for page in doc["pages"]:
            if not isinstance(page, dict) or type(page.get("pdf_page")) is not int or page["pdf_page"] < 1 or not isinstance(page.get("text"), str):
                raise QueryError("invalid_index", "Catalogue page text or PDF page number is invalid.")
            if needle in normalize(page["text"]):
                parsed_url = urllib.parse.urlsplit(doc["source_url"])
                page_url = urllib.parse.urlunsplit(parsed_url._replace(fragment=f"page={page['pdf_page']}"))
                matches.append({"document_id": doc["id"], "document_title": doc["title"],
                                "effective_from": doc["effective_from"], "pdf_page": page["pdf_page"],
                                "printed_page": page.get("printed_page"), "text": page["text"], "source_url": page_url})
    return {
        "status": "date_mismatch" if mismatches else ("ok" if matches else "no_match"),
        "title": "2025年医保目录正文检索：非品规码查询",
        "scope": "catalogue_page_text_not_product_codes",
        "query": {"q": query, "document": document, "max_pages": maximum, "service_date": inputs.get("service_date")},
        "snapshot_metadata": index["metadata"], "documents": sources,
        "date_check": {"status": "date_mismatch" if mismatches else ("not_before_effective_from" if service_date else "service_date_not_supplied"),
                       "mismatched_document_ids": mismatches, "historical_or_future_amendments_checked": False},
        "matched_pages": len(matches), "returned_pages": min(len(matches), maximum),
        "truncated": len(matches) > maximum, "pages": matches[:maximum],
        "absence_conclusion_supported": False, "reimbursement_decision": "not_assessed",
        "warnings": ["这是固定版本目录全文的规范化文字检索，不是品规码查询或逐条支付裁定。",
                     "未命中不证明目录外；需结合目录凡例、剂型范围、限制条件和实际服务日期核对。",
                     "service_date早于生效日时仅展示文本，不将该版本作为当日适用政策。"],
    }


def execute(payload, *, opener=None, index_path=None):
    result = {"schema_version": "1.0", "queried_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        fields(payload, {"operation", "inputs"})
        operation = payload["operation"]
        if not isinstance(operation, str) or operation not in {"drug_codes", "catalog"}:
            raise QueryError("invalid_operation", "Use drug_codes or catalog.")
        result["operation"] = operation
        fields(payload["inputs"], optional=FILTERS | {"page", "rows"} if operation == "drug_codes" else {"q", "document", "max_pages", "service_date"})
        result.update(drug_codes(payload["inputs"], opener) if operation == "drug_codes" else catalog(payload["inputs"], index_path))
    except QueryError as exc:
        result.update(status=exc.status, error={"code": exc.code, "message": exc.message},
                      absence_conclusion_supported=False, reimbursement_decision="not_assessed")
        if result.get("operation") == "drug_codes":
            result["source"] = {"url": PUBLIC_URL, "endpoint": ENDPOINT}
    return result


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise QueryError("duplicate_field", "Duplicate JSON fields are ambiguous.")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='Examples (stdin): {"operation":"drug_codes","inputs":{"registeredProductName":"氨氯地平","rows":15}} or {"operation":"catalog","inputs":{"q":"氨氯地平","document":"basic_2025","service_date":"2026-08-31"}}')
    parser.parse_args()
    try:
        body = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(body) > MAX_INPUT_BYTES:
            raise QueryError("input_too_large", "Input exceeds 64 KiB.")
        payload = json.loads(body, object_pairs_hook=unique_object)
        result = execute(payload)
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
        result = {"schema_version": "1.0", "status": "error", "error": {"code": "invalid_json", "message": "Provide one UTF-8 JSON object."}, "absence_conclusion_supported": False}
    except QueryError as exc:
        result = {"schema_version": "1.0", "status": exc.status, "error": {"code": exc.code, "message": exc.message}, "absence_conclusion_supported": False}
    json.dump(result, sys.stdout, ensure_ascii=False, allow_nan=False)
    sys.stdout.write("\n")
    return 2 if result["status"] in {"error", "access_required"} else 0


if __name__ == "__main__":
    sys.exit(main())
