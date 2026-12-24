"""Shared validation for the public-data insurance index; standard library only."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = PACKAGE_ROOT / "assets" / "insurance_corpus.json"
INDEX_PATH = PACKAGE_ROOT / "assets" / "insurance_index.sqlite"
INDEX_VERSION = "1.0"
KINDS = {"catalog", "policy", "rule", "procurement"}
REGION_ALIASES = {
    "全国": "CN", "中国": "CN", "国家": "CN",
    "北京": "110000", "北京市": "110000", "天津": "120000", "天津市": "120000",
    "上海": "310000", "上海市": "310000", "重庆": "500000", "重庆市": "500000",
    "广东": "440000", "广东省": "440000", "深圳": "440300", "深圳市": "440300",
    "广州": "440100", "广州市": "440100", "浙江": "330000", "浙江省": "330000",
    "杭州": "330100", "杭州市": "330100", "湖北": "420000", "湖北省": "420000",
    "湖南": "430000", "湖南省": "430000",
    "河北": "130000", "河北省": "130000", "山西": "140000", "山西省": "140000",
    "内蒙古": "150000", "内蒙古自治区": "150000", "内蒙": "150000",
    "辽宁": "210000", "辽宁省": "210000", "吉林": "220000", "吉林省": "220000",
    "黑龙江": "230000", "黑龙江省": "230000", "江苏": "320000", "江苏省": "320000",
    "安徽": "340000", "安徽省": "340000", "福建": "350000", "福建省": "350000",
    "江西": "360000", "江西省": "360000", "山东": "370000", "山东省": "370000",
    "河南": "410000", "河南省": "410000", "广西": "450000", "广西壮族自治区": "450000",
    "海南": "460000", "海南省": "460000", "四川": "510000", "四川省": "510000",
    "贵州": "520000", "贵州省": "520000", "云南": "530000", "云南省": "530000",
    "西藏": "540000", "西藏自治区": "540000", "陕西": "610000", "陕西省": "610000",
    "甘肃": "620000", "甘肃省": "620000", "青海": "630000", "青海省": "630000",
    "宁夏": "640000", "宁夏回族自治区": "640000",
    "新疆": "650000", "新疆维吾尔自治区": "650000",
}
INSURANCE_ALIASES = {
    "职工": "employee", "职工医保": "employee", "城镇职工": "employee", "城镇职工基本医疗保险": "employee",
    "职工基本医疗保险": "employee", "职工基本医保": "employee",
    "居民": "resident", "居民医保": "resident", "城乡居民": "resident", "城乡居民基本医疗保险": "resident",
    "城乡居民基本医保": "resident", "工伤": "work_injury", "工伤保险": "work_injury",
    "生育": "maternity", "生育保险": "maternity",
    "基本医保": "basic", "基本医疗保险": "basic", "商业健康保险": "commercial", "商保": "commercial",
    "长期护理保险": "long_term_care", "长护险": "long_term_care", "长期护理": "long_term_care",
    "all": "all", "通用": "all", "全部": "all",
}
# Query recall terms only. Original evidence and exact query are retained unchanged.
QUERY_FILLERS = ("能不能报销", "是否可以报销", "可以报销吗", "能报销吗", "怎么报销", "是否报销", "医保目录", "是否", "请问", "查询", "帮我查", "查一下", "这个药", "医保", "报销", "可以", "能否")


class QueryError(ValueError):
    def __init__(self, message: str, code: str = "invalid_input", status: str = "invalid_input"):
        super().__init__(message)
        self.message, self.code, self.status = message, code, status


def date_value(value, field: str):
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise QueryError(f"{field} must be YYYY-MM-DD or null")
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise QueryError(f"{field} is not a valid date") from exc
    return value


def region_value(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise QueryError("region must be CN, an administrative region code, or a supported explicit name")
    value = REGION_ALIASES.get(value.strip(), value.strip().upper())
    if value == "CN":
        return value
    if value.startswith("CN-"):
        value = value[3:]
    if re.fullmatch(r"[1-9]\d", value):
        value += "0000"
    if not re.fullmatch(r"[1-9]\d{5}", value):
        raise QueryError("Unknown region name/code; provide a six-digit administrative code")
    return value


def region_scope(value: str) -> set[str]:
    region = region_value(value)
    if region == "CN":
        return {"CN"}
    scope = {"CN", region[:2] + "0000", region}
    if region[2:4] != "00":
        scope.add(region[:4] + "00")
    return scope


def insurance_value(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise QueryError("insurance_type must be a nonempty string")
    value = value.strip()
    canonical = INSURANCE_ALIASES.get(value, value.lower())
    if canonical not in {"basic", "employee", "resident", "work_injury", "maternity", "commercial", "long_term_care", "all"}:
        raise QueryError("Unknown insurance_type; use basic, employee, resident, work_injury, maternity, commercial, long_term_care, or all")
    return canonical


def terms(text: str, query: bool = False) -> list[str]:
    if query:
        for filler in QUERY_FILLERS:
            text = text.replace(filler, " ")
    out = []
    for part in re.findall(r"[a-zA-Z0-9]+|[\u3400-\u9fff]+", text.lower()):
        if re.fullmatch(r"[\u3400-\u9fff]+", part):
            out.extend(part[i:i + 2] for i in range(len(part) - 1))
            if len(part) == 1:
                out.append(part)
        else:
            out.append(part)
    return list(dict.fromkeys(out))


def inherited(record: dict, source: dict, field: str, default=None):
    return record[field] if field in record else source.get(field, default)


def temporal_state(start, end, target):
    if not target:
        return "not_evaluated"
    if start and target < start:
        return "outside_effective_range"
    if end and target > end:
        return "outside_effective_range"
    return "effective_range_match" if start else "effective_start_unknown"
