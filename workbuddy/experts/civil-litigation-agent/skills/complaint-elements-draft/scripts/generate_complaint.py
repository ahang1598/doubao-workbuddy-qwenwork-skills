#!/usr/bin/env python3
"""
要素式民事起诉状生成器

功能：
1. 支持多种案件类型（房屋租赁、民间借贷、买卖合同等）
2. 从用户输入提取要素
3. 填充对应的HTML模板
4. 生成完整的起诉状文档

用法：
    python generate_complaint.py --type rental_contract --input input.json --output output.html
    python generate_complaint.py --type rental_contract --text "案件描述文本" --output output.html
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ============================================
# 配置：案件类型与模板映射
# ============================================

CASE_TYPES = {
    "rental_contract": {
        "name": "房屋租赁合同纠纷",
        "template": "rental-complaint.html",
        "schema": "schemas/rental_contract.json",
        "title": "民事起诉状（房屋租赁合同纠纷）"
    },
    "private_lending": {
        "name": "民间借贷纠纷",
        "template": "lending-complaint.html",
        "schema": "schemas/private_lending.json",
        "title": "民事起诉状（民间借贷纠纷）"
    },
    "sales_contract": {
        "name": "买卖合同纠纷",
        "template": "sales-complaint.html",
        "schema": "schemas/sales_contract.json",
        "title": "民事起诉状（买卖合同纠纷）"
    },
    "property_service": {
        "name": "物业服务合同纠纷",
        "template": "property_service-complaint.html",
        "schema": "schemas/property_service.json",
        "title": "民事起诉状（物业服务合同纠纷）"
    },
    "labor_dispute": {
        "name": "劳动争议",
        "template": "labor_dispute-complaint.html",
        "schema": "schemas/labor_dispute.json",
        "title": "民事起诉状（劳动争议）"
    },
    "labor_contract": {
        "name": "劳动合同纠纷",
        "template": "labor_contract-complaint.html",
        "schema": "schemas/labor_contract.json",
        "title": "民事起诉状（劳动合同纠纷）"
    },
    "insurance": {
        "name": "人身保险合同纠纷",
        "template": "insurance-complaint.html",
        "schema": "schemas/insurance_contract.json",
        "title": "民事起诉状（人身保险合同纠纷）"
    }
}

# 要素定义（schema）加载状态
SCHEMA_OK = "ok"
SCHEMA_MISSING = "missing"      # 未登记或文件不存在
SCHEMA_INVALID = "invalid"      # 文件存在但不是合法 JSON
SCHEMA_UNSUPPORTED = "unsupported"  # 合法 JSON 但不是脚本使用的要素清单格式

SCHEMA_STATUS_TEXT = {
    SCHEMA_MISSING: "要素定义文件缺失",
    SCHEMA_INVALID: "要素定义文件不是合法 JSON（需重新生成）",
    SCHEMA_UNSUPPORTED: "要素定义文件格式与脚本不兼容（须为含 element_id/element_name/element_type 的清单）",
}


def _template_index_names() -> Dict[str, str]:
    """从 references/template-index.md 读取「模板文件名 → 案由名」。"""
    index = Path(__file__).parent.parent / "references" / "template-index.md"
    names: Dict[str, str] = {}
    try:
        text = index.read_text(encoding="utf-8")
    except OSError:
        return names
    for name, tpl in re.findall(r"^\|\s*([^|]+?)\s*\|\s*`([^`]+\.html)`\s*\|",
                                text, flags=re.M):
        names[tpl] = name
    return names


def _register_all_templates() -> None:
    """把 templates/ 下全部 *-complaint.html 登记为可生成案由。

    上方显式登记的 6 个历史类型键保持不变；其余模板以「文件名去掉
    -complaint.html」为类型键。schema 文件不存在时登记为 None，由
    _load_schema 给出明确状态，不影响模板渲染。
    """
    templates = Path(__file__).parent.parent / "templates"
    names = _template_index_names()
    registered = {cfg["template"] for cfg in CASE_TYPES.values()}
    for path in sorted(templates.glob("*-complaint.html")):
        if path.name in registered:
            continue
        stem = path.name[:-len("-complaint.html")]
        schema = f"schemas/{stem}.json"
        CASE_TYPES[stem] = {
            "name": names.get(path.name, stem),
            "template": path.name,
            "schema": schema if (templates / schema).is_file() else None,
            "title": names.get(path.name, stem),
        }


_register_all_templates()


def case_type_for_template(stem: str) -> Optional[str]:
    """按模板 stem（不含 -complaint.html）反查类型键。"""
    target = f"{stem}-complaint.html"
    for key, cfg in CASE_TYPES.items():
        if cfg["template"] == target:
            return key
    return None


def _load_schema(case_type: str) -> Tuple[List[Dict], str]:
    """加载案由的要素定义，返回 (要素清单, 状态)。任何情况下不抛异常。"""
    rel = CASE_TYPES[case_type].get("schema")
    if not rel:
        return [], SCHEMA_MISSING
    path = Path(__file__).parent.parent / "templates" / rel
    if not path.is_file():
        return [], SCHEMA_MISSING
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError):
        return [], SCHEMA_INVALID
    if not isinstance(data, list):
        return [], SCHEMA_UNSUPPORTED
    items = [x for x in data if isinstance(x, dict) and "element_id" in x]
    if not items:
        return [], SCHEMA_UNSUPPORTED
    return items, SCHEMA_OK if len(items) == len(data) else SCHEMA_UNSUPPORTED


def _schema_warning(case_type: str, status: str) -> str:
    rel = CASE_TYPES[case_type].get("schema") or "（未登记）"
    return (f"{rel}：{SCHEMA_STATUS_TEXT[status]}。必填项校验与默认值填充未执行，"
            "输出前须逐项对照官方模板人工核对。")


def _template_placeholder_fields(case_type: str) -> List[str]:
    """列出模板（含展开后的当事人块）中的全部 ${...} 占位符，去重保序。"""
    template = _expand_parties(load_template(case_type), {})
    fields: List[str] = []
    for name in re.findall(r"\$\{([^}]+)\}", template):
        if name not in fields:
            fields.append(name)
    return fields

# 中文数字映射
CHINESE_NUMBERS = ['〇', '一', '二', '三', '四', '五', '六', '七', '八', '九']
CHINESE_AMOUNT_NUMBERS = ['零', '壹', '贰', '叁', '肆', '伍', '陆', '柒', '捌', '玖']


# ============================================
# 日期与金额格式化
# ============================================

def format_date(date_str: str) -> str:
    """格式化日期为 YYYY-MM-DD 格式"""
    if not date_str:
        return ""

    # 已经是标准格式
    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return date_str

    # 处理中文日期
    chinese_match = re.match(r'(\d{4})年(\d{1,2})月(\d{1,2})日?', date_str)
    if chinese_match:
        year, month, day = chinese_match.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"

    return date_str


def format_chinese_date(date_str: str) -> str:
    """格式化为中文日期（二〇二六年四月七日）"""
    if not date_str:
        return ""

    date_str = format_date(date_str)
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return date_str

    year = ''.join(CHINESE_NUMBERS[int(d)] for d in str(date.year))
    month = _format_chinese_number(date.month)
    day = _format_chinese_number(date.day)

    return f"{year}年{month}月{day}日"


def _format_chinese_number(n: int) -> str:
    """格式化中文数字"""
    if n <= 10:
        return CHINESE_NUMBERS[n] if n < 10 else '十'
    elif n < 20:
        return '十' + (CHINESE_NUMBERS[n - 10] if n > 10 else '')
    elif n < 30:
        return '二十' + (CHINESE_NUMBERS[n - 20] if n > 20 else '')
    elif n < 40:
        return '三十' + (CHINESE_NUMBERS[n - 30] if n > 30 else '')
    return str(n)


def format_chinese_amount(amount: Any) -> str:
    """格式化金额为中文大写"""
    if amount is None:
        return ""

    try:
        num = int(float(amount))
    except (ValueError, TypeError):
        return ""

    if num == 0:
        return "零元"

    units = ['', '拾', '佰', '仟']
    big_units = ['', '万', '亿']

    num_str = str(num)
    length = len(num_str)
    result = []

    for i, digit in enumerate(num_str):
        d = int(digit)
        pos = length - 1 - i
        unit_pos = pos // 4
        small_unit_pos = pos % 4

        if d != 0:
            result.append(CHINESE_AMOUNT_NUMBERS[d] + units[small_unit_pos])
            if small_unit_pos == 0 and unit_pos > 0:
                result.append(big_units[unit_pos])
        elif result and result[-1] != '零':
            result.append('零')

    return ''.join(result).rstrip('零') + '元'


def extract_date_part(date_str: str, part: str) -> str:
    """提取日期的年/月/日部分"""
    if not date_str:
        return ""

    date_str = format_date(date_str)
    match = re.match(r'^(\d{4})-(\d{1,2})-(\d{1,2})$', date_str)
    if not match:
        return ""

    year, month, day = match.groups()

    if part == 'year':
        return year
    elif part == 'month':
        return month
    elif part == 'day':
        return day
    return ""


# ============================================
# 要素提取器
# ============================================

def get_extraction_prompt(case_type: str, case_description: str) -> str:
    """根据案件类型生成要素提取提示"""
    if case_type not in CASE_TYPES:
        raise ValueError(f"不支持的案件类型: {case_type}")

    case_config = CASE_TYPES[case_type]

    # 加载要素Schema
    element_schema, schema_status = _load_schema(case_type)

    if schema_status == SCHEMA_OK:
        schema_description = _build_schema_description(element_schema)
    else:
        schema_description = (
            f"（{SCHEMA_STATUS_TEXT[schema_status]}。以下为该案由官方模板的全部占位符，"
            "输出 JSON 的顶层键必须与占位符同名；要素含义以 references/element-catalog.md 和官方模板为准）\n"
            + "".join(f"- {name}\n" for name in _template_placeholder_fields(case_type))
        )

    return f"""请从以下{case_config['name']}案件描述中提取关键要素，以JSON格式返回。

案件描述：
{case_description}

要素定义：
{schema_description}

请严格按照上述要素定义提取信息，以JSON格式返回。注意事项：
1. 日期格式统一为 YYYY-MM-DD
2. 金额统一为数字，不带单位
3. 布尔值使用 true/false
4. 无法提取的字段设为 null
5. 如果有多个原告或被告，请使用数组表示

返回格式示例：
{{
  "plaintiff": {{ ... }},
  "defendant": {{ ... }},
  "contract": {{ ... }},
  "claims": {{ ... }},
  "evidence": [ ... ]
}}"""


def _build_schema_description(schema: List[Dict]) -> str:
    """构建Schema描述文本"""
    if not schema:
        return "（未找到要素定义，请根据案件描述自行提取）"

    sections = {}

    for item in schema:
        section = _get_element_section(item['element_id'])
        if section not in sections:
            sections[section] = []

        values_str = f"，可选值：{'/'.join(item['values'])}" if item.get('values') else ""
        req_mark = "（必填）" if item.get('required') else "（选填）"

        sections[section].append({
            'id': item['element_id'],
            'name': item['element_name'],
            'type': item['element_type'],
            'req': req_mark,
            'values': values_str,
            'desc': item.get('description', '')
        })

    description_parts = []
    for section, elements in sections.items():
        section_text = f"\n【{section}】\n"
        for el in elements:
            section_text += f"- {el['id']}: {el['name']}{el['req']}，类型：{el['type']}{el['values']}\n"
            if el['desc']:
                section_text += f"  说明：{el['desc']}\n"
        description_parts.append(section_text)

    return ''.join(description_parts)


def _get_element_section(element_id: str) -> str:
    """根据元素ID获取所属分类"""
    if element_id.startswith('plaintiff_'):
        return '原告信息'
    if element_id.startswith('defendant_'):
        return '被告信息'
    if element_id.startswith('contract_') or element_id in ('lessor_name', 'lessee_name'):
        return '合同信息'
    if element_id.startswith('property_') or element_id.startswith('lease_'):
        return '租赁物信息'
    if element_id.startswith('deposit_'):
        return '押金信息'
    if element_id.startswith('rent_') or element_id.startswith('default_') or element_id.startswith('unpaid_'):
        return '租金信息'
    if element_id.startswith('claim_'):
        return '诉讼请求'
    if element_id.startswith('agent_'):
        return '委托代理人'
    if element_id.startswith('jurisdiction_') or element_id.startswith('preservation_'):
        return '管辖与保全'
    if element_id == 'evidence_list':
        return '证据清单'
    return '其他'


def parse_extracted_elements(case_type: str, raw_elements: Dict) -> Tuple[Dict, List[str], List[Dict]]:
    """解析和验证提取的要素"""
    if case_type not in CASE_TYPES:
        raise ValueError(f"不支持的案件类型: {case_type}")

    case_config = CASE_TYPES[case_type]
    schema, schema_status = _load_schema(case_type)

    elements = dict(raw_elements)
    warnings = []
    missing_fields = []

    if schema_status != SCHEMA_OK:
        warnings.append(_schema_warning(case_type, schema_status))

    # 检查必填字段
    for item in schema:
        if item.get('required'):
            value = _get_nested_value(elements, item['element_id'])
            if value is None or value == '':
                missing_fields.append({
                    'id': item['element_id'],
                    'name': item['element_name']
                })

    # 设置默认值
    for item in schema:
        if item.get('default') is not None:
            current_value = _get_nested_value(elements, item['element_id'])
            if current_value is None:
                _set_nested_value(elements, item['element_id'], item['default'])

    return elements, warnings, missing_fields


def _get_nested_value(obj: Dict, path: str) -> Any:
    """获取嵌套对象值"""
    # 直接匹配
    if path in obj:
        return obj[path]

    # 尝试嵌套匹配
    keys = path.split('_')
    for i in range(1, len(keys)):
        prefix = '_'.join(keys[:i])
        suffix = '_'.join(keys[i:])

        if prefix in obj and isinstance(obj[prefix], dict):
            if suffix in obj[prefix]:
                return obj[prefix][suffix]
            # 尝试单键匹配
            single_key = keys[i]
            if single_key in obj[prefix]:
                return obj[prefix][single_key]

    return None


def _set_nested_value(obj: Dict, path: str, value: Any) -> None:
    """设置嵌套对象值"""
    keys = path.split('_')

    for i in range(1, len(keys)):
        prefix = '_'.join(keys[:i])

        if prefix in obj and isinstance(obj[prefix], dict):
            remaining = keys[i:]
            if len(remaining) == 1:
                obj[prefix][remaining[0]] = value
                return

    obj[path] = value


# ============================================
# HTML模板处理
# ============================================

def load_template(case_type: str) -> str:
    """加载HTML模板"""
    if case_type not in CASE_TYPES:
        raise ValueError(f"不支持的案件类型: {case_type}")

    case_config = CASE_TYPES[case_type]
    script_dir = Path(__file__).parent
    template_path = script_dir.parent / "templates" / case_config["template"]

    if not template_path.exists():
        raise FileNotFoundError(f"模板文件不存在: {template_path}")

    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()


def fill_template(template: str, elements: Dict) -> str:
    """填充HTML模板"""
    filled = template

    # 原告信息（自然人）；多当事人模板用 plaintiffs 数组时，落款等单数占位符回退取第一个
    p = elements.get('plaintiff') or (elements.get('plaintiffs') or [{}])[0]
    filled = _fill_field(filled, 'plaintiff_name', p.get('name'))
    filled = _fill_field(filled, 'plaintiff_gender', p.get('gender'))
    filled = _fill_field(filled, 'plaintiff_birth_year', extract_date_part(p.get('birth_date', ''), 'year'))
    filled = _fill_field(filled, 'plaintiff_birth_month', extract_date_part(p.get('birth_date', ''), 'month'))
    filled = _fill_field(filled, 'plaintiff_birth_day', extract_date_part(p.get('birth_date', ''), 'day'))
    filled = _fill_field(filled, 'plaintiff_nationality', p.get('nationality'))
    filled = _fill_field(filled, 'plaintiff_id_type', p.get('id_type', '身份证'))
    filled = _fill_field(filled, 'plaintiff_id_number', p.get('id_number'))
    filled = _fill_field(filled, 'plaintiff_work_unit', p.get('work_unit'))
    filled = _fill_field(filled, 'plaintiff_duty', p.get('duty'))
    filled = _fill_field(filled, 'plaintiff_phone', p.get('phone'))
    filled = _fill_field(filled, 'plaintiff_address', p.get('address'))
    filled = _fill_field(filled, 'plaintiff_residence', p.get('residence'))

    # 原告法人信息
    filled = _fill_field(filled, 'plaintiff_entity_name', p.get('name'))
    filled = _fill_field(filled, 'plaintiff_entity_address', p.get('address'))
    filled = _fill_field(filled, 'plaintiff_reg_address', p.get('reg_address') or p.get('address'))
    filled = _fill_field(filled, 'plaintiff_legal_rep', p.get('legal_rep'))
    filled = _fill_field(filled, 'plaintiff_legal_rep_duty', p.get('legal_rep_duty'))
    filled = _fill_field(filled, 'plaintiff_legal_rep_phone', p.get('legal_rep_phone') or p.get('phone'))
    filled = _fill_field(filled, 'plaintiff_uscc', p.get('uscc'))

    # 被告信息（自然人）；多当事人模板回退取 defendants 第一个
    d = elements.get('defendant') or (elements.get('defendants') or [{}])[0]
    filled = _fill_field(filled, 'defendant_name', d.get('name'))
    filled = _fill_field(filled, 'defendant_gender', d.get('gender'))
    filled = _fill_field(filled, 'defendant_birth_year', extract_date_part(d.get('birth_date', ''), 'year'))
    filled = _fill_field(filled, 'defendant_birth_month', extract_date_part(d.get('birth_date', ''), 'month'))
    filled = _fill_field(filled, 'defendant_birth_day', extract_date_part(d.get('birth_date', ''), 'day'))
    filled = _fill_field(filled, 'defendant_nationality', d.get('nationality'))
    filled = _fill_field(filled, 'defendant_id_type', d.get('id_type', '身份证'))
    filled = _fill_field(filled, 'defendant_id_number', d.get('id_number'))
    filled = _fill_field(filled, 'defendant_work_unit', d.get('work_unit'))
    filled = _fill_field(filled, 'defendant_duty', d.get('duty'))
    filled = _fill_field(filled, 'defendant_phone', d.get('phone'))
    filled = _fill_field(filled, 'defendant_address', d.get('address'))
    filled = _fill_field(filled, 'defendant_residence', d.get('residence'))

    # 被告法人信息
    filled = _fill_field(filled, 'defendant_entity_name', d.get('name'))
    filled = _fill_field(filled, 'defendant_entity_address', d.get('address'))
    filled = _fill_field(filled, 'defendant_reg_address', d.get('reg_address') or d.get('address'))
    filled = _fill_field(filled, 'defendant_legal_rep', d.get('legal_rep'))
    filled = _fill_field(filled, 'defendant_legal_rep_duty', d.get('legal_rep_duty'))
    filled = _fill_field(filled, 'defendant_legal_rep_phone', d.get('legal_rep_phone') or d.get('phone'))
    filled = _fill_field(filled, 'defendant_uscc', d.get('uscc'))

    # 合同信息
    c = elements.get('contract', {})
    filled = _fill_field(filled, 'contract_name', c.get('name'))
    filled = _fill_field(filled, 'contract_number', c.get('number'))
    filled = _fill_field(filled, 'contract_sign_date', format_chinese_date(c.get('sign_date', '')))
    filled = _fill_field(filled, 'contract_sign_place', c.get('sign_place'))
    filled = _fill_field(filled, 'lessor_name', p.get('name') or c.get('lessor_name'))
    filled = _fill_field(filled, 'lessee_name', d.get('name') or c.get('lessee_name'))

    # 租赁物信息
    prop = elements.get('property', {})
    filled = _fill_field(filled, 'property_address', prop.get('address') or c.get('property_address'))
    filled = _fill_field(filled, 'property_area', prop.get('area') or c.get('property_area'))
    filled = _fill_field(filled, 'property_ownership', prop.get('ownership') or c.get('property_ownership'))

    # 租赁期限
    lease = elements.get('lease', {})
    lease_start = lease.get('start_date') or c.get('lease_start_date', '')
    lease_end = lease.get('end_date') or c.get('lease_end_date', '')
    filled = _fill_field(filled, 'lease_start_year', extract_date_part(lease_start, 'year'))
    filled = _fill_field(filled, 'lease_start_month', extract_date_part(lease_start, 'month'))
    filled = _fill_field(filled, 'lease_start_day', extract_date_part(lease_start, 'day'))
    filled = _fill_field(filled, 'lease_end_year', extract_date_part(lease_end, 'year'))
    filled = _fill_field(filled, 'lease_end_month', extract_date_part(lease_end, 'month'))
    filled = _fill_field(filled, 'lease_end_day', extract_date_part(lease_end, 'day'))

    # 租金信息
    filled = _fill_field(filled, 'monthly_rent', c.get('monthly_rent'))
    filled = _fill_field(filled, 'total_rent', c.get('total_rent'))
    filled = _fill_field(filled, 'rent_payment_cycle', c.get('payment_cycle'))
    filled = _fill_field(filled, 'other_fees_lessor', c.get('other_fees_lessor'))
    filled = _fill_field(filled, 'other_fees_lessee', c.get('other_fees_lessee'))
    filled = _fill_field(filled, 'contract_breach_clause', c.get('breach_clause'))
    filled = _fill_field(filled, 'termination_clause', c.get('termination_clause'))

    # 押金信息
    deposit = elements.get('deposit', {})
    filled = _fill_field(filled, 'deposit_amount', deposit.get('amount') or c.get('deposit_amount'))
    filled = _fill_field(filled, 'deposit_year', extract_date_part(deposit.get('date', ''), 'year'))
    filled = _fill_field(filled, 'deposit_month', extract_date_part(deposit.get('date', ''), 'month'))
    filled = _fill_field(filled, 'deposit_day', extract_date_part(deposit.get('date', ''), 'day'))

    # 租金支付情况
    rent_paid = elements.get('rent_paid', {})
    filled = _fill_field(filled, 'rent_paid_period_start', format_date(rent_paid.get('period_start', '')))
    filled = _fill_field(filled, 'rent_paid_period_end', format_date(rent_paid.get('period_end', '')))
    filled = _fill_field(filled, 'rent_paid_amount', rent_paid.get('amount'))
    filled = _fill_field(filled, 'rent_overdue_paid_amount', rent_paid.get('overdue_amount'))

    # 欠租信息
    default_info = elements.get('default_info', {})
    filled = _fill_field(filled, 'default_start_year', extract_date_part(default_info.get('start_date', ''), 'year'))
    filled = _fill_field(filled, 'default_start_month', extract_date_part(default_info.get('start_date', ''), 'month'))
    filled = _fill_field(filled, 'default_start_day', extract_date_part(default_info.get('start_date', ''), 'day'))
    filled = _fill_field(filled, 'default_end_year', extract_date_part(default_info.get('end_date', ''), 'year'))
    filled = _fill_field(filled, 'default_end_month', extract_date_part(default_info.get('end_date', ''), 'month'))
    filled = _fill_field(filled, 'default_end_day', extract_date_part(default_info.get('end_date', ''), 'day'))
    filled = _fill_field(filled, 'unpaid_rent_amount', default_info.get('unpaid_amount'))

    # 诉讼请求
    claims = elements.get('claims', {})
    filled = _fill_field(filled, 'claim_rent_amount', claims.get('rent_amount') or default_info.get('unpaid_amount'))
    filled = _fill_field(filled, 'claim_rent_detail', claims.get('rent_detail'))
    filled = _fill_field(filled, 'claim_interest_amount', claims.get('interest_amount'))
    filled = _fill_field(filled, 'claim_interest_end_year', extract_date_part(claims.get('interest_end_date', ''), 'year'))
    filled = _fill_field(filled, 'claim_interest_end_month', extract_date_part(claims.get('interest_end_date', ''), 'month'))
    filled = _fill_field(filled, 'claim_interest_end_day', extract_date_part(claims.get('interest_end_date', ''), 'day'))
    filled = _fill_field(filled, 'claim_interest_rate', claims.get('interest_rate'))
    filled = _fill_field(filled, 'claim_terminate_year', extract_date_part(claims.get('terminate_date', ''), 'year'))
    filled = _fill_field(filled, 'claim_terminate_month', extract_date_part(claims.get('terminate_date', ''), 'month'))
    filled = _fill_field(filled, 'claim_terminate_day', extract_date_part(claims.get('terminate_date', ''), 'day'))
    filled = _fill_field(filled, 'claim_return_content', claims.get('return_content'))
    filled = _fill_field(filled, 'claim_usage_fee_content', claims.get('usage_fee_content'))
    filled = _fill_field(filled, 'claim_utilities_content', claims.get('utilities_content'))
    filled = _fill_field(filled, 'claim_deposit_amount', claims.get('deposit_amount') or c.get('deposit_amount'))
    filled = _fill_field(filled, 'claim_debt_cost_content', claims.get('debt_cost_content'))
    filled = _fill_field(filled, 'claim_other', claims.get('other'))
    filled = _fill_field(filled, 'claim_total', claims.get('total'))

    # 处理复选框
    filled = _process_checkboxes(filled, elements)

    # 委托代理人
    agent = elements.get('agent', {})
    filled = _fill_field(filled, 'agent_name', agent.get('name'))
    filled = _fill_field(filled, 'agent_unit', agent.get('unit'))
    filled = _fill_field(filled, 'agent_duty', agent.get('duty'))
    filled = _fill_field(filled, 'agent_phone', agent.get('phone'))

    # 管辖与保全
    jurisdiction = elements.get('jurisdiction', {})
    filled = _fill_field(filled, 'jurisdiction_clause_content', jurisdiction.get('clause_content'))
    preservation = elements.get('preservation', {})
    filled = _fill_field(filled, 'preservation_court', preservation.get('court'))
    filled = _fill_field(filled, 'preservation_date', format_date(preservation.get('date', '')))
    filled = _fill_field(filled, 'preservation_case_number', preservation.get('case_number'))

    # 起诉日期
    today = datetime.now().strftime('%Y-%m-%d')
    filing_date = elements.get('filing_date', today)
    filled = _fill_field(filled, 'filing_date', format_chinese_date(filing_date))

    # 通用扁平键填充：对没有专属映射的案由（如民间借贷），直接用顶层标量键
    # 填同名 ${key}。勾选标记（值为 ☑/√/✓）会连同其后的 □ 一并替换为 ☑。
    for k, v in list(elements.items()):
        if v is None or isinstance(v, bool) or isinstance(v, (dict, list)):
            continue
        sval = str(v)
        # 注意：不可用 r'\$\{' — Python 3.12+ raw 串中 \$→$（去反斜杠），导致 $ 在正则中未转义
        pat = '\\$\\{' + k + '\\}'
        if sval in ('☑', '√', '✓'):
            filled = re.sub(pat + r'\s*□', '☑', filled)
            filled = re.sub(pat, '☑', filled)
        else:
            filled = re.sub(pat, sval, filled)

    # 未勾选的复选框占位符（其后无字面 □）默认渲染为空框 □，与官方空白表一致
    filled = re.sub(r'\$\{(?!entity_type_checked\}|ownership_checked\})[^}]*_checked\}(?!\s*□)',
                    '□', filled)
    # 清理其余未填充的占位符
    filled = re.sub(r'\$\{[^}]+\}', '', filled)

    # 复选框间距规范化：组合之间用 &nbsp;（HTML+DOCX 双格式不换行），与官方模板一致
    _NB4 = '&nbsp;&nbsp;&nbsp;&nbsp;'
    filled = re.sub(r'([男])([☑□])\s{1,3}(女[☑□])', r'\1\2' + _NB4 + r'\3', filled)
    filled = re.sub(r'([是])([☑□])\s{1,3}(否[☑□])', r'\1\2' + _NB4 + r'\3', filled)
    filled = re.sub(r'([有])([☑□])\s{1,3}(无[☑□])', r'\1\2' + _NB4 + r'\3', filled)
    filled = re.sub(r'(一般授权[☑□])\s{1,3}(特别授权[☑□])', r'\1' + _NB4 + r'\2', filled)
    filled = re.sub(r'(了解[☑□])\s{1,3}(不了解[☑□])', r'\1' + _NB4 + r'\2', filled)
    filled = re.sub(r'([☑□])\s{1,3}([☑□])', r'\1' + _NB4 + r'\2', filled)
    # 修复填充后残留的 ☑□ 序列（占位符已填 ☑，模板 □ 多余）
    filled = re.sub(r'☑□', '☑', filled)
    # 复选框标签不换行：标签+勾选符用 nowrap span 包裹
    filled = _wrap_checkbox_groups(filled)

    return filled


def _fill_field(template: str, field: str, value: Any) -> str:
    """填充单个字段"""
    pattern = re.compile('\\$\\{' + field + '\\}')
    return pattern.sub(str(value) if value is not None else '', template)


def _process_checkboxes(template: str, elements: Dict) -> str:
    """处理复选框勾选"""
    result = template
    p = elements.get('plaintiff', {})
    d = elements.get('defendant', {})
    c = elements.get('contract', {})
    claims = elements.get('claims', {})
    deposit = elements.get('deposit', {})
    agent = elements.get('agent', {})

    # 性别勾选 - 简单替换
    if p.get('gender') == '男':
        result = re.sub(r'男□([^女])', r'男☑\1', result)
    elif p.get('gender') == '女':
        result = result.replace('女□', '女☑')

    if d.get('gender') == '男':
        result = re.sub(r'男□([^女])', r'男☑\1', result)
    elif d.get('gender') == '女':
        result = result.replace('女□', '女☑')

    # 支付方式勾选
    payment_method = c.get('payment_method', '')
    if payment_method == 'cash':
        result = result.replace('现金□', '现金☑')
    elif payment_method == 'transfer':
        result = result.replace('转账□', '转账☑')
    elif payment_method == 'check':
        result = result.replace('票据□', '票据☑')

    return result


# ============================================
# 要素式版式包装 + Word 导出（与官方模板一致）
# ============================================

# 章节标题行（整行合并单元格，居中加粗）——覆盖常见要素式段落
# 注意：与 _SECTION_HEADS 保持同步（后者用于 IR 解析）
SECTION_HEADS = (
    '当事人信息', '诉讼请求', '事实和理由', '事实与理由', '事实及理由',
    '证据', '证据和证据来源', '证据及来源', '管辖', '案件基本信息',
    '送达地址确认', '其他需要说明的情况', '附项', '此致',
    '约定管辖和诉前保全', '对纠纷解决方式的意愿', '诉前保全',
)


def _load_form_css() -> str:
    """读取要素式法院表单样式（HTML 预览内联，导出 Word 同版式）。"""
    css_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'templates', '_elements-form.css')
    try:
        with open(css_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception:
        return ''


def _normalize_table_cells(html: str) -> str:
    """把表头单元格 <th>（部分模板用于「说明」行）统一为 <td>，
    使 CSS 边框、版式后处理与 Word 导出对所有模板一致生效。"""
    html = re.sub(r'<th(\s[^>]*)?>', lambda m: '<td' + (m.group(1) or '') + '>', html, flags=re.I)
    html = re.sub(r'</th>', '</td>', html, flags=re.I)
    return html


def _format_notice_cell(html: str) -> str:
    """把「说明/特别提示」整段 run-on 文本按官方模板分行（每条编号项/提示各占一行）。"""
    def repl(m):
        attrs, body = m.group(1), m.group(2)
        if '说明' not in body or '特别提示' not in body:
            return m.group(0)
        text = re.sub(r'<[^>]+>', '', body)        # 去已有标签
        text = re.sub(r'[\s　]+', '', text)    # 去空白
        # 在每个分行标记前插入换行 + 首行缩进（全角空格）
        markers = ['为了方便', '1.', '2.', '3.', '4.',
                   '★特别提示', '诉讼参加人应', '如果诉讼参加人']
        for mk in markers:
            text = text.replace(mk, '<br>　' + mk, 1)
        # 编号项保留"N. "后的空格（与官方一致）
        text = re.sub(r'(<br>　[0-9]+\.)(?=\S)', r'\1 ', text)
        return f'<td colspan="2"{attrs}>{text}</td>'
    return re.sub(r'<td colspan="2"([^>]*)>(.*?)</td>', repl, html, flags=re.S)


def _curly_quotes(html: str) -> str:
    """正文成对直引号 "X" → 中文弯引号 “X”（与官方一致）；仅转标签外文本，不动属性。"""
    parts = re.split(r'(<[^>]+>)', html)
    for i in range(0, len(parts), 2):  # 偶数下标=文本，奇数=标签
        parts[i] = re.sub(r'"([^"]*)"', r'“\1”', parts[i])
    return ''.join(parts)


def _break_party_labels(html: str) -> str:
    """当事人要素名分两行：原告/被告 + （自然人/法人…），与官方模板一致。
    官方模板中 第三人（自然人）为同行（5 空格），第三人（法人、非法人组织）才换行。"""
    # 原告/被告：始终分两行
    html = re.sub(r'(原告|被告)\s*（\s*(自然人|法人)', r'\1<br>（\2', html)
    # 第三人：仅法人分两行，自然人保持同行（5 空格与官方一致）
    html = re.sub(r'第三人\s*（\s*法人', r'第三人<br>（法人', html)
    return html


def _mark_section_heads(html: str) -> str:
    """给整行合并的章节标题单元格加 class=section-head（居中加粗 15pt）。
    识别两类：① 去标签后文本命中 SECTION_HEADS 白名单（手写模板用纯文本）；
    ② 转写模板用 `font-size:15px/18px` span 标记的短标题行（如「对纠纷解决方式的意愿」
    「约定管辖和诉前保全」「责任承担」「商标信息」等未在白名单内的章节）。"""
    def repl(m):
        attrs = m.group(1); raw = m.group(2) or ''
        inner = re.sub(r'<[^>]+>', '', raw).strip()
        is_head = any(inner.startswith(h) for h in SECTION_HEADS) or (
            re.search(r'font-size:\s*1[58]px', raw) is not None
            and 0 < len(inner) <= 20 and '${' not in raw and '□' not in inner
            and '：' not in inner and '（可' not in inner)
        if is_head:
            return f'<td {attrs} class="section-head">{raw}</td>'
        return m.group(0)
    # 整行合并标题列宽可能是 colspan=2（二列模板）或 colspan=3（当事人三列模板）
    return re.sub(r'<td (colspan="[2-9]"[^>]*)>(.*?)</td>', repl, html, flags=re.S)


# ============================================
# 统一渲染架构：HTML fragment → Row[] (共享 IR) → HTML / DOCX / MD
# ============================================

# 列宽比常量（官方模板：左列 1/4，右列 3/4）
_COL_LEFT_PCT = 25   # 左列百分比
_COL_RIGHT_PCT = 75  # 右列百分比

_SECTION_HEADS = (
    '当事人信息', '诉讼请求', '事实和理由', '事实与理由', '事实及理由',
    '证据', '证据和证据来源', '证据及来源', '管辖', '案件基本信息',
    '约定管辖和诉前保全', '对纠纷解决方式的意愿', '诉前保全',
)


def _parse_to_rows(fragment: str) -> List[Dict]:
    """将 HTML fragment 解析为统一的行数据结构（共享 IR）。
    返回: [{"type":"notice"|"section"|"hint"|"data", "cells":[str,...], "colspan":int}, ...]
    """
    rows_data = []
    # 提取标题
    m_title = re.search(r'<h1[^>]*>(.*?)</h1>', fragment, re.S)
    title = _cell_text(m_title.group(1)) if m_title else ''
    m_sub = re.search(r'</h1>\s*<p[^>]*>(.*?)</p>', fragment, re.S)
    subtitle = _cell_text(m_sub.group(1)) if m_sub else ''

    # 解析表格行
    trs = re.findall(r'<tr[^>]*>(.*?)</tr>', fragment, re.S)
    for tr in trs:
        tds = re.findall(r'<td([^>]*)>(.*?)</td>', tr, re.S)
        if not tds:
            continue
        cells = []
        is_section = False
        colspan = 1
        for attrs, inner in tds:
            txt = re.sub(r'<br\s*/?>', '\n', inner, flags=re.I)
            txt = re.sub(r'<[^>]+>', '', txt)
            txt = txt.strip()
            cells.append(txt)
            # 检测 colspan
            cm = re.search(r'colspan\s*=\s*["\']?(\d+)', attrs)
            if cm:
                colspan = int(cm.group(1))
            if 'section-head' in attrs:
                is_section = True

        if not cells or all(c == '' for c in cells):
            continue

        # 判定行类型
        if colspan >= 2 and cells:
            text = cells[0]
            # 章节标题
            if is_section or any(text.startswith(h) for h in _SECTION_HEADS):
                rows_data.append({'type': 'section', 'text': text, 'colspan': colspan})
            elif '特别提示' in text or '★' in text:
                rows_data.append({'type': 'section', 'text': text, 'colspan': colspan})
            elif '说明' in text[:4]:
                rows_data.append({'type': 'notice', 'text': text, 'colspan': colspan})
            elif any(text.startswith(p) for p in ('（可完整表述', '（原告为', '（主张人身损害')):
                rows_data.append({'type': 'hint', 'text': text, 'colspan': colspan})
            else:
                rows_data.append({'type': 'section', 'text': text, 'colspan': colspan})
        else:
            left = cells[0] if len(cells) > 0 else ''
            right = cells[1] if len(cells) > 1 else ''
            rows_data.append({'type': 'data', 'cells': [left, right], 'colspan': 1})

    # 提取表后落款
    tail = re.split(r'</table\s*>', fragment, flags=re.I)[-1]
    footer_lines = []
    for fm in re.finditer(r'<p[^>]*>(.*?)</p>', tail, re.S):
        ftxt = _cell_text(fm.group(1))
        if ftxt:
            footer_lines.append(ftxt)
    # 提取 AI 免责声明
    disc_m = re.search(r'<div class="ai-disclaimer"[^>]*>(.*?)</div>', fragment, re.S)
    disclaimer_lines = []
    if disc_m:
        for dline in _cell_text(disc_m.group(1)).split('\n'):
            if dline.strip():
                disclaimer_lines.append(dline.strip())

    return {
        'title': title,
        'subtitle': subtitle,
        'rows': rows_data,
        'footer': footer_lines,
        'disclaimer': disclaimer_lines,
    }


def _verify_three_outputs(ir: Dict, docx_path: str, md_path: str) -> List[str]:
    """校验 DOCX/MD 与 IR 的行数一致性。返回差异列表，空列表 = 通过。"""
    issues = []
    expected = len(ir['rows'])

    # DOCX 行数校验
    try:
        import docx as _dx
        d = _dx.Document(docx_path)
        docx_rows = 0
        for t in d.tables:
            docx_rows += len(t.rows)
        if docx_rows != expected:
            issues.append(f'DOCX 行数: {docx_rows}, 期望: {expected} (差异 {docx_rows - expected})')
    except Exception as e:
        issues.append(f'DOCX 校验失败: {e}')

    # MD 行数校验（数据行数，排除表头和分隔线）
    try:
        with open(md_path, 'r', encoding='utf-8') as f:
            md = f.read()
        # 统计所有以 | 开头、以 | 结尾的表行，排除表头和分隔线
        table_lines = [l for l in md.split('\n') if l.startswith('|') and l.rstrip().endswith('|')]
        headers = [l for l in table_lines if '要素' in l and '内容' in l]
        seps = [l for l in table_lines if re.match(r'^\|[-:]+\|[-:]+\|$', l)]
        md_data_rows = len(table_lines) - len(headers) - len(seps)
        ir_data_rows = sum(1 for r in ir['rows'] if r['type'] == 'data')
        if md_data_rows != ir_data_rows:
            issues.append(f'MD 数据行: {md_data_rows}, IR 数据行: {ir_data_rows}')
    except Exception as e:
        issues.append(f'MD 校验失败: {e}')

    if issues:
        print(f'[VERIFY] ⚠️ 三格式一致性校验发现问题:')
        for i in issues:
            print(f'  - {i}')
    else:
        print(f'[VERIFY] ✅ 三格式一致性校验通过 (IR={expected}行, DOCX={expected}行, MD数据={ir_data_rows}行)')

    return issues


def _wrap_document(body: str, case_name: str) -> str:
    """把填充后的要素表片段包成带版式的完整 HTML 文档。"""
    css = _load_form_css()
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>民事起诉状（{case_name}）</title>\n<style>\n{css}\n</style></head>\n'
        f'<body>\n<div class="doc">\n{body}\n</div>\n</body></html>'
    )


def _to_markdown(fragment: str, case_name: str) -> str:
    """将填充后的要素表 HTML fragment 转换为 Markdown（可渲染为 HTML）。
    产出：标题 + 案由 + 要素表（二列 Markdown 表格）+ 落款 + AI 免责声明。"""
    import html as _html

    # 提取标题
    m_title = re.search(r'<h1[^>]*>(.*?)</h1>', fragment, re.S)
    title = _cell_text(m_title.group(1)) if m_title else '民事起诉状'
    m_sub = re.search(r'</h1>\s*<p[^>]*>(.*?)</p>', fragment, re.S)
    subtitle = _cell_text(m_sub.group(1)) if m_sub else f'（{case_name}）'

    lines = []
    lines.append(f'# {title}')
    lines.append(f'*{subtitle}*')
    lines.append('')

    # 遍历所有表格行，构建 Markdown 表格
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', fragment, re.S)
    in_table = False
    for row_html in rows:
        cells = re.findall(r'<td([^>]*)>(.*?)</td>', row_html, re.S)
        if not cells:
            continue

        # 提取每列的纯文本（保留换行用于后续处理）
        cell_texts = []
        for attrs, inner in cells:
            txt = re.sub(r'<br\s*/?>', '\n', inner, flags=re.I)
            txt = re.sub(r'<[^>]+>', '', txt)
            txt = _html.unescape(txt).strip()
            cell_texts.append(txt)

        if len(cell_texts) == 1:
            # 整行合并（章节标题 / 说明）
            if in_table:
                lines.append('')
                in_table = False
            ct = cell_texts[0]
            # 章节标题加粗（与 _SECTION_HEADS 保持一致）
            _MD_HEADS = _SECTION_HEADS + ('是否了解', '是否考虑')
            if 'section-head' in cells[0][0] or any(ct.startswith(h) for h in _MD_HEADS):
                lines.append(f'### {ct}')
            else:
                lines.append(f'> {ct}')
        else:
            # 二列行：要素名 | 内容
            if not in_table:
                lines.append('')
                lines.append('| 要素 | 内容 |')
                lines.append('|------|------|')
                in_table = True
            left = cell_texts[0].replace('\n', '<br>')
            right = cell_texts[1].replace('\n', '<br>').replace('|', '\\|')
            lines.append(f'| {left} | {right} |')

    if in_table:
        lines.append('')

    # 表格之后的内容（落款）
    tail = re.split(r'</table\s*>', fragment, flags=re.I)[-1]
    for fm in re.finditer(r'<p[^>]*>(.*?)</p>', tail, re.S):
        ftxt = _cell_text(fm.group(1))
        if not ftxt:
            continue
        if 'AI 辅助生成' in ftxt:
            continue  # 由下方 div 提取统一处理，避免重复
        if '具状人' in ftxt:
            lines.append(f'<div align="right">{ftxt}</div>')
            lines.append('')
        elif '日期：' in ftxt:
            lines.append(f'<div align="right">{ftxt}</div>')
            lines.append('')
        elif '提交人' in ftxt:
            lines.append(f'<div align="right">{ftxt}</div>')
            lines.append('')

    # AI 免责声明块（从 div.ai-disclaimer 提取，居中显示）
    disc_m = re.search(r'<div class="ai-disclaimer"[^>]*>(.*?)</div>', fragment, re.S)
    if disc_m:
        disc_text = _cell_text(disc_m.group(1))
        if disc_text:
            lines.append('')
            lines.append('<div align="center">')
            lines.append('')
            # 逐行输出，去除 HTML 中已有的 ⚠️ 前缀
            for dline in disc_text.split('\n'):
                stripped = dline.strip()
                if not stripped:
                    continue
                clean = re.sub(r'^⚠️\s*', '', stripped)
                lines.append(f'> {clean}')
            lines.append('')
            lines.append('</div>')

    return '\n'.join(lines)


def export_docx(fragment: str, case_name: str, docx_path: str) -> bool:
    """用 python-docx 按官方要素式版式直建 Word：大标宋居中标题 + 二列边框要素表。"""
    try:
        import docx
        from docx.shared import Pt, Cm
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_ALIGN_VERTICAL
    except Exception as e:
        print(f'[WARN] 需要 python-docx 才能导出 Word：{e}', file=sys.stderr)
        return False

    d = docx.Document()
    for sec in d.sections:  # A4 纸张 + 页边距与官方模板一致（默认是 Letter，会偏宽）
        sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.4); sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.5)

    # 标题 + 案由
    m_title = re.search(r'<h1[^>]*>(.*?)</h1>', fragment, re.S)
    title = _cell_text(m_title.group(1)) if m_title else '民事起诉状'
    m_sub = re.search(r'</h1>\s*<p[^>]*>(.*?)</p>', fragment, re.S)
    subtitle = _cell_text(m_sub.group(1)) if m_sub else f'（{case_name}）'

    pt = d.add_paragraph(); pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _docx_set_font(pt.add_run(title), '宋体', 22, bold=True)
    ps = d.add_paragraph(); ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _docx_set_font(ps.add_run(subtitle), '宋体', 16, bold=True)
    d.add_paragraph()

    # 要素表
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', fragment, re.S)
    table = d.add_table(rows=0, cols=2)
    table.autofit = False
    for row_html in rows:
        cells = re.findall(r'<td([^>]*)>(.*?)</td>', row_html, re.S)
        if not cells:
            continue
        tr = table.add_row().cells
        if len(cells) == 1:  # 整行合并
            attrs, inner = cells[0]
            cell = tr[0].merge(tr[1])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            is_head = 'section-head' in attrs
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if is_head else WD_ALIGN_PARAGRAPH.LEFT
            _docx_set_font(p.add_run(_cell_text(inner)), '宋体', 15 if is_head else 10.5, bold=is_head)
        else:  # 要素名 + 内容（左列无底色、不加粗，与官方一致）
            label = tr[0]; content = tr[1]
            label.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            lp = label.paragraphs[0]; lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _docx_set_font(lp.add_run(_cell_text(cells[0][1])), '宋体', 10.5, bold=False)
            cp = content.paragraphs[0]
            _docx_set_font(cp.add_run(_cell_text(cells[1][1])), '宋体', 10.5)
    
    # 列宽：通过表格级网格列 + 逐单元格宽度确保 1:3（4.125 : 12.375 cm）
    try:
        from docx.shared import Cm as _Cm
        from lxml import etree
        tbl = table._tbl
        NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
        tblPr = tbl.find(f'{{{NS}}}tblPr')
        tblGrid = etree.Element(f'{{{NS}}}tblGrid')
        for dxa in (2339, 7015):
            gc = etree.SubElement(tblGrid, f'{{{NS}}}gridCol')
            gc.set(f'{{{NS}}}w', str(dxa))
        if tblPr is not None:
            tbl.insert(list(tbl).index(tblPr) + 1, tblGrid)
        else:
            tbl.insert(0, tblGrid)
        if tblPr is not None:
            tblW = etree.SubElement(tblPr, f'{{{NS}}}tblW')
            tblW.set(f'{{{NS}}}w', '5000')
            tblW.set(f'{{{NS}}}type', 'pct')
        for r in table.rows:
            if len(r.cells) >= 2 and r.cells[0]._tc is not r.cells[1]._tc:
                r.cells[0].width = _Cm(4.125); r.cells[1].width = _Cm(12.375)
    except Exception:
        pass
    _docx_table_borders(table)

    # 表格之后的落款（具状人（签字、盖章）：xxx / 日期：xxx / 提交人：等）
    tail = re.split(r'</table\s*>', fragment, flags=re.I)[-1]
    first_footer = True
    for fm in re.finditer(r'<p[^>]*>(.*?)</p>', tail, re.S):
        ftxt = _cell_text(fm.group(1))
        if not ftxt:
            continue
        if first_footer:
            d.add_paragraph()  # 与表格留一空行
            first_footer = False
        fp = d.add_paragraph(); fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        _docx_set_font(fp.add_run(ftxt), '宋体', 12)

    try:
        d.save(docx_path)
        return os.path.exists(docx_path)
    except Exception as e:
        print(f'[WARN] Word 保存失败：{e}', file=sys.stderr)
        return False



_CHECKBOX_LABELS = [
    '男', '女', '是', '否',
    '了解', '不了解', '一般授权', '特别授权',
]


def _wrap_checkbox_groups(html: str) -> str:
    """将标签+复选框组合用 <span class="nowrap"> 包裹，防止换行。
    '有'/'无' 单独处理以避免误匹配「国有」「所有」「有无」等复合词。"""
    for label in _CHECKBOX_LABELS:
        html = re.sub(
            r'(?<!<span class="nowrap">)(' + re.escape(label) + r')([☑□])',
            r'<span class="nowrap">\1\2</span>', html)
    # '有'/'无' 仅作为独立标签时包裹（排除「国有/所有/拥有/具有/有无」等）
    html = re.sub(r'(?<![国所拥具有])(有)([☑□])', r'<span class="nowrap">\1\2</span>', html)
    html = re.sub(r'(?<![有若])(无)([☑□])', r'<span class="nowrap">\1\2</span>', html)
    return html


def _prepare_for_docx(fragment: str) -> str:
    """将 HTML fragment 中 nowrap span 内的空格转为 &nbsp;，
    确保 DOCX 导出去标签后仍保留不换行约束。"""
    def _repl(m):
        inner = m.group(1)
        # 将 span 内所有空格转为 &nbsp;
        return '<span class="nowrap">' + inner.replace(' ', '&nbsp;') + '</span>'
    return re.sub(r'<span class="nowrap">(.*?)</span>', _repl, fragment)


def _cell_text(cell_html: str) -> str:
    """要素表单元格 HTML → 纯文本（<br> 转换行，去标签，反转义）。"""
    import html as _html
    s = re.sub(r'<br\s*/?>', '\n', cell_html, flags=re.I)
    s = re.sub(r'<[^>]+>', '', s)
    s = _html.unescape(s)
    lines = [re.sub(r'[ \t]+', ' ', ln).strip() for ln in s.split('\n')]
    while lines and lines[0] == '':
        lines.pop(0)
    while lines and lines[-1] == '':
        lines.pop()
    return '\n'.join(lines)


def _docx_set_font(run, name='宋体', size=None, bold=False):
    from docx.oxml.ns import qn
    run.font.name = name
    run.font.bold = bold
    if run._element.rPr is None:
        run._element.get_or_add_rPr()
    rfonts = run._element.rPr.get_or_add_rFonts()
    rfonts.set(qn('w:eastAsia'), name)
    rfonts.set(qn('w:ascii'), name)
    rfonts.set(qn('w:hAnsi'), name)
    if size is not None:
        from docx.shared import Pt
        run.font.size = Pt(size)


def _docx_shade(cell, fill):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def _docx_table_borders(table):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    tblPr = table._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '6')
        e.set(qn('w:space'), '0'); e.set(qn('w:color'), '000000')
        borders.append(e)
    tblPr.append(borders)


# ============================================
# 多当事人 handlebars 展开引擎（{{#each}} + {{#if (eq party_type)}} + ${each上下文}）
# ============================================

_ENTITY_TYPES = [
    '有限责任公司', '股份有限公司', '上市公司', '其他企业法人', '事业单位',
    '社会团体', '基金会', '社会服务机构', '机关法人', '农村集体经济组织法人',
    '城镇农村的合作经济组织法人', '基层群众性自治组织法人', '个人独资企业',
    '合伙企业', '不具有法人资格的专业服务机构',
]


def _entity_type_list(selected: str) -> str:
    """企业类型复选框列表：每个选项 <span class="nowrap">名称☑</span>，选项间 &nbsp;×4 分隔。"""
    opts = [f'<span class="nowrap">{t}{"☑" if t == selected else "□"}</span>'
            for t in _ENTITY_TYPES]
    return '&nbsp;&nbsp;&nbsp;&nbsp;'.join(opts) + ' '


def _ownership_list(selected: str) -> str:
    """所有制复选框：每个选项 <span class="nowrap">名称☑</span>，选项间 &nbsp;×4 分隔。"""
    def cb(v):
        return '☑' if selected == v else '□'
    parts = [
        f'<span class="nowrap">国有{cb("国有")}</span>',
        '（', f'<span class="nowrap">控股□</span>', ' ',
        f'<span class="nowrap">参股□</span>', ') ',
        f'<span class="nowrap">民营{cb("民营")}</span>',
        ' ', f'<span class="nowrap">其他□</span>',
    ]
    return ''.join(parts)


def _party_context(party: Dict) -> Dict:
    """当事人 dict → 模板 each 上下文变量（含日期拆分、勾选项、法人字段回退）。"""
    ctx = dict(party or {})
    ptype = party.get('party_type')
    if not ptype:
        ptype = 'legal_entity' if (party.get('uscc') or party.get('legal_rep')
                                   or party.get('entity_type')) else 'natural_person'
    ctx['party_type'] = ptype
    bd = party.get('birth_date', '')
    ctx.setdefault('birth_year', extract_date_part(bd, 'year'))
    ctx.setdefault('birth_month', extract_date_part(bd, 'month'))
    ctx.setdefault('birth_day', extract_date_part(bd, 'day'))
    ctx.setdefault('id_type', party.get('id_type') or ('身份证' if ptype == 'natural_person' else ''))
    ctx.setdefault('entity_address', party.get('entity_address') or party.get('address', ''))
    ctx.setdefault('reg_address', party.get('reg_address') or party.get('address', ''))
    ctx.setdefault('legal_rep_phone', party.get('legal_rep_phone') or party.get('phone', ''))
    ctx['gender_male'] = ''
    ctx['gender_female'] = ''
    ctx['entity_type_checked'] = _entity_type_list(party.get('entity_type', '')) + ' '
    ctx['ownership_checked'] = _ownership_list(party.get('ownership', '')) + ' '
    return ctx


def _render_party_block(block: str, ctx: Dict) -> str:
    """渲染单个当事人块：选 if 分支 + 填 ${var} + 性别勾选。"""
    def if_repl(m):
        val, a, b = m.group(1), m.group(2), (m.group(3) or '')
        return a if ctx.get('party_type') == val else b
    block = re.sub(
        r"<!--\s*\{\{#if \(eq party_type '([^']+)'\)\}\}\s*-->(.*?)"
        r"(?:<!--\s*\{\{else\}\}\s*-->(.*?))?<!--\s*\{\{/if\}\}\s*-->",
        if_repl, block, flags=re.S)
    block = re.sub(r'\$\{(\w+)\}', lambda m: str(ctx.get(m.group(1), '') or ''), block)
    if ctx.get('gender') == '男':
        block = block.replace('男□', '男☑')
    elif ctx.get('gender') == '女':
        block = block.replace('女□', '女☑')
    # 官方逐字段同行规则：相邻字段并入同一行（去掉这些字段名前的换行）
    # 自然人：出生日期+民族 / 工作单位+职务+联系电话 / 住所地+经常居住地 / 证件类型+证件号码
    # 法人/代理人：法定代表人(单位)+职务+联系电话
    for label in ('民族：', '职务：', '联系电话：', '经常居住地：', '证件号码：'):
        block = re.sub(r'\s*<br\s*/?>\s*' + re.escape(label), '　　' + label, block)
    # 复选框间距规范化：组合之间用 &nbsp;（HTML+DOCX 双格式不换行），与官方模板一致
    _NB4 = '&nbsp;&nbsp;&nbsp;&nbsp;'
    block = re.sub(r'([男])([☑□])\s{1,3}(女[☑□])', r'\1\2' + _NB4 + r'\3', block)
    block = re.sub(r'([是])([☑□])\s{1,3}(否[☑□])', r'\1\2' + _NB4 + r'\3', block)
    block = re.sub(r'([有])([☑□])\s{1,3}(无[☑□])', r'\1\2' + _NB4 + r'\3', block)
    block = re.sub(r'(一般授权[☑□])\s{1,3}(特别授权[☑□])', r'\1' + _NB4 + r'\2', block)
    block = re.sub(r'(了解[☑□])\s{1,3}(不了解[☑□])', r'\1' + _NB4 + r'\2', block)
    # 通用兜底：字面相邻 □/☑ 之间至少 4 空格
    block = re.sub(r'([☑□])\s{1,3}([☑□])', r'\1' + _NB4 + r'\2', block)
    # 修复 each-context 填充后残留的 ☑□ 序列
    block = re.sub(r'☑□', '☑', block)
    # 复选框标签不换行：标签+勾选符用 nowrap span 包裹
    block = _wrap_checkbox_groups(block)
    # 二次清理：nowrap 包裹后可能新产生的 ☑□ 边界情况
    block = re.sub(r'☑□', '☑', block)
    return block


def _expand_each(template: str, key: str, items: List[Dict]) -> str:
    pat = re.compile(
        r"<!--\s*\{\{#each " + key + r"\}\}\s*-->(.*?)<!--\s*\{\{/each\}\}\s*-->", re.S)

    def repl(m):
        inner = m.group(1)
        if not items:  # 无数据 → 渲染一次空白块（保留法院表单空栏）
            return _render_party_block(inner, {'party_type': 'natural_person'})
        return ''.join(_render_party_block(inner, _party_context(p))
                       for p in items if isinstance(p, dict))
    return pat.sub(repl, template)


def _expand_parties(template: str, parsed: Dict) -> str:
    """展开 plaintiffs/defendants/agents 三组 {{#each}}（兼容单数 plaintiff/defendant）。"""
    def lst(plural, singular):
        v = parsed.get(plural)
        if isinstance(v, list) and v:
            return v
        s = parsed.get(singular)
        return [s] if isinstance(s, dict) and s else []
    template = _expand_each(template, 'plaintiffs', lst('plaintiffs', 'plaintiff'))
    template = _expand_each(template, 'defendants', lst('defendants', 'defendant'))
    template = _expand_each(template, 'third_parties', lst('third_parties', 'third_party'))
    template = _expand_each(template, 'agents', lst('agents', 'agent'))
    return template


# ============================================
# 主入口
# ============================================

def generate_complaint(case_type: str, elements: Dict) -> Dict:
    """生成起诉状"""
    if case_type not in CASE_TYPES:
        raise ValueError(f"不支持的案件类型: {case_type}")

    # 解析和验证要素
    parsed_elements, warnings, missing_fields = parse_extracted_elements(case_type, elements)

    # 加载模板
    template = load_template(case_type)

    # 先展开多当事人 {{#each}}/{{#if}}（解析 ${name} 等 each 上下文变量），再填顶层占位符
    template = _expand_parties(template, parsed_elements)
    # 统一表头单元格 <th> → <td>（部分模板「说明」行用 <th>，否则 Word 导出会丢整行）
    template = _normalize_table_cells(template)

    # 填充模板
    fragment = fill_template(template, parsed_elements)
    # 说明/特别提示按官方模板分行
    fragment = _format_notice_cell(fragment)
    # 正文直引号 → 中文弯引号（与官方一致）
    fragment = _curly_quotes(fragment)
    # 当事人要素名分两行（原告/被告/第三人 + （自然人/法人））
    fragment = _break_party_labels(fragment)
    # 章节标题行居中加粗
    fragment = _mark_section_heads(fragment)

    # AI 免责声明（统一追加，确保所有模板/格式均包含，满足 D2 GATE 要求）
    _AI_DISCLAIMER = (
        '<div class="ai-disclaimer" style="border: 1px solid #e2e5ea; background: #fffaeb; '
        'padding: 10px 14px; margin-top: 20px; font-size: 9pt; color: #6b7280; line-height: 1.6;">'
        '<p style="margin:0 0 4px 0; font-weight: bold; color: #b54708;">⚠️ AI 辅助生成声明（不属于文书正文，提交前由律师删除）：</p>'
        '<p style="margin:0;">本法律文书由人工智能辅助生成，仅供法律专业人士参考。'
        '提交法院前必须由持证执业律师逐项审核确认，确保内容真实、完整、合法。'
        '使用者应自行承担因未经审核直接使用而产生的法律风险。</p>'
        '</div>'
    )
    # 仅在模板未自带时追加（避免重复）
    if 'ai-disclaimer' not in fragment:
        fragment += _AI_DISCLAIMER

    case_name = CASE_TYPES[case_type]['name']

    # IR（仅用于校验，不参与渲染）
    ir = _parse_to_rows(fragment)

    # HTML — 原版渲染
    html_content = _wrap_document(fragment, case_name)

    # Markdown — 原版渲染
    md_content = _to_markdown(fragment, case_name)

    return {
        'success': True,
        'html_content': html_content,
        'html_fragment': fragment,
        'md_content': md_content,
        'ir': ir,
        'case_type': case_name,
        'extracted_elements': parsed_elements,
        'warnings': warnings,
        'missing_fields': missing_fields
    }


def generate_and_save(case_type: str, elements: Dict, output_path: str,
                      docx: bool = True) -> Dict:
    """生成起诉状并保存到文件。
    始终输出：Word(.docx) + Markdown(.md) + HTML(.html) 三格式。
    output_path 为不含扩展名的基础路径，实际生成 .docx / .md / .html 三个文件。"""
    result = generate_complaint(case_type, elements)

    # 确保输出目录存在
    base = os.path.splitext(output_path)[0]  # 去掉可能存在的扩展名
    output_dir = os.path.dirname(base)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    case_name = result.get('case_type', '')
    ir = result.get('ir')
    fragment = result.get('html_fragment', '')

    # 1. Word(.docx) — 原版渲染，nowrap → nbsp 后导出
    docx_path = base + '.docx'
    docx_fragment = _prepare_for_docx(fragment)
    if export_docx(docx_fragment, case_name, docx_path):
        result['docx_file'] = docx_path
        result['message'] = f"Word 已生成: {docx_path}"
    else:
        result['message'] = "Word 生成失败"

    # 2. Markdown(.md) — 原版渲染
    md_path = base + '.md'
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(result['md_content'])
    result['md_file'] = md_path
    result['message'] += f"；Markdown 已生成: {md_path}"

    # 3. HTML(.html)
    html_path = base + '.html'
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(result['html_content'])
    result['output_file'] = html_path
    result['message'] += f"；HTML 预览已生成: {html_path}"

    # 4. 自动校验：IR 与三格式一致性
    if ir and os.path.exists(docx_path):
        verify_issues = _verify_three_outputs(ir, docx_path, md_path)
        if verify_issues:
            result['verify_warnings'] = verify_issues

    return result


def main():
    """CLI入口"""
    status_mark = {
        SCHEMA_OK: "",
        SCHEMA_MISSING: "  [无要素定义]",
        SCHEMA_INVALID: "  [要素定义损坏]",
        SCHEMA_UNSUPPORTED: "  [要素定义格式不符]",
    }
    type_lines = "\n".join(
        f"  {key:<30} - {cfg['name']}{status_mark[_load_schema(key)[1]]}"
        for key, cfg in CASE_TYPES.items())
    parser = argparse.ArgumentParser(
        description='要素式起诉状生成器（登记 templates/ 下全部案由模板）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f'''
支持的案件类型（共 {len(CASE_TYPES)} 个；带 [ ] 标注的案由缺少可用要素定义，
生成时会给出警告，输出前须逐项人工核对）:
{type_lines}

输出格式（始终生成三格式）:
  .docx  — Word 文档（主要输出，与官方模板同版式）
  .md    — Markdown 文档（可渲染为 HTML）
  .html  — HTML 预览

示例:
  python generate_complaint.py --type rental_contract --input case.json --output complaint
  python generate_complaint.py --type rental_contract --text "案件描述..." --output complaint
        '''
    )

    parser.add_argument('--type', '-t', default='rental_contract',
                        choices=list(CASE_TYPES.keys()), metavar='TYPE',
                        help='案件类型（默认: rental_contract；全部可选值见下方清单）')
    parser.add_argument('--input', '-i', help='输入JSON文件路径')
    parser.add_argument('--output', '-o', required=True, help='输出文件基础路径（不含扩展名）')
    parser.add_argument('--text', help='案件描述文本（将输出提取提示）')

    args = parser.parse_args()

    try:
        if args.text:
            # 输出提取提示
            print('=== 要素提取提示 ===')
            print(get_extraction_prompt(args.type, args.text))
            print('\n请使用上述提示让LLM提取要素，然后将结果保存为JSON文件再运行。')
            return 0

        if args.input:
            # 从文件读取
            with open(args.input, 'r', encoding='utf-8') as f:
                input_data = json.load(f)

            elements = input_data.get('extracted_elements') or input_data.get('elements') or input_data

            result = generate_and_save(args.type, elements, args.output)
            print(f"✓ {result['message']}")

            if result.get('warnings'):
                print('\n警告:')
                for w in result['warnings']:
                    print(f"  - {w}")

            if result.get('missing_fields'):
                print('\n缺失字段:')
                for f in result['missing_fields']:
                    print(f"  - {f['name']} ({f['id']})")

            return 0
        else:
            parser.error('请提供输入文件 (--input) 或案件描述 (--text)')

    except Exception as e:
        print(f'错误: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())