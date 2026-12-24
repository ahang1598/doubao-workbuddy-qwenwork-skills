"""Resolve scenario operands from the selected original table or a located original quotation."""
import csv
from decimal import Decimal, InvalidOperation
from io import BytesIO, StringIO
from pathlib import Path
import re


def records(source, raw, rule):
    ext = Path(source["file"]).suffix.lower()
    if ext in {".csv", ".tsv"}:
        rows = csv.reader(StringIO(raw.decode("utf-8-sig")), delimiter="\t" if ext == ".tsv" else ",")
        header = next(rows, None)
        body = list(rows)
    elif ext == ".xlsx":
        from workbook_support import excel
        load_workbook = excel().load_workbook
        book = load_workbook(BytesIO(raw), read_only=True, data_only=True)
        try:
            sheet = book[rule["sheet"]]
            rows = iter(sheet.values)
            header = next(rows, None)
            body = list(rows)
        finally:
            book.close()
    else:
        raise ValueError("计数和求和需要选定 CSV、TSV 或 XLSX 原表。")
    if not header or len(set(header)) != len(header):
        raise ValueError("请确认原表有唯一列名。")
    return header, [dict(zip(header, row)) for row in body if any(v not in (None, "") for v in row)]


def calculate(rule, sources, binaries):
    index = rule["source"]
    if type(index) is not int or not 1 <= index <= len(sources):
        raise ValueError("试算操作数的出处不存在。")
    src = sources[index - 1]
    op = rule["op"]
    if op == "quoted_number":
        text = rule["phrase"]
        if not text or text not in src["quote"]:
            raise ValueError("单价等原文数值需要唯一明示的摘录。")
        ext = Path(src["file"]).suffix.lower()
        if ext == ".pdf":
            from pypdf import PdfReader
            page = re.search(r"(?:第?\s*(\d+)\s*页|[pP]\.?(?:age)?\s*(\d+)|页\s*(\d+))", src["at"])
            if not page:
                raise ValueError("请选定单价条款所在的 PDF 页。")
            index = int(next(group for group in page.groups() if group)) - 1
            pdf = PdfReader(BytesIO(binaries[src["file"]]))
            if not 0 <= index < len(pdf.pages) or "".join(text.split()) not in "".join(
                    (pdf.pages[index].extract_text() or "").split()):
                raise ValueError("指定的 PDF 页未读到该价格短语。")
        elif ext not in {".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".log"}:
            raise ValueError("原文数值请选可逐字复核的文本行或 PDF 页。")
        matches = re.findall(r"(?<![\d.])[+-]?\d+(?:\.\d+)?(?![\d.])", text)
        if len(matches) != 1:
            raise ValueError("请选择只含一个原始数值的短语。")
        return Decimal(matches[0])
    if op not in {"count_unique", "sum"}:
        raise ValueError("请选择逐条去重计数、求和或原文数值。")
    header, rows = records(src, binaries[src["file"]], rule)
    col = rule["column"]
    where = rule.get("where", {})
    if not isinstance(where, dict) or col not in header or not set(where).issubset(header):
        raise ValueError("请核对工作表名、筛选项及原列名。")
    selected = [row for row in rows if all(str(row.get(k)) == str(v) for k, v in where.items())]
    if op == "sum":
        try:
            return sum((Decimal(str(row[col])) for row in selected), Decimal(0))
        except InvalidOperation:
            raise ValueError("原表求和列含空值或非数值，请先核清原件。")
    # Repeated IDs whose filter columns disagree cannot be silently counted in either group.
    seen = {}
    for row in rows:
        key = row[col]
        signature = tuple(row.get(k) for k in where)
        if key in (None, "") or (key in seen and seen[key] != signature):
            raise ValueError("计数键缺失或同一编号的筛选口径冲突。")
        seen[key] = signature
    return Decimal(len({row[col] for row in selected}))


def price_boundary(model):
    """The lowest quoted price on the specified grid that covers the entire batch."""
    units, cost = (Decimal(str(model[key])) for key in ("units", "cost"))
    try:
        step = Decimal(str(model.get("price_step", "0.01")))
    except InvalidOperation as exc:
        raise ValueError("请给出有效的单价报价步长。") from exc
    if not step.is_finite() or step < Decimal("0.000001") or step > 1000:
        raise ValueError("请给出有效的单价报价步长。")
    if units == 0 and cost > 0:
        return {"text": "计量数量为零，单靠本批单价无法覆盖正成本。", "minimum": None, "step": str(step)}
    # Use integer arithmetic for the ceiling at the quote grid, including exact boundaries.
    numerator, denominator = cost.as_integer_ratio()
    per_tick = units * step
    base, divisor = per_tick.as_integer_ratio()
    ticks = -(-(numerator * divisor) // (denominator * base)) if units else 0
    minimum = step * ticks
    prior = minimum - step if ticks else None
    current_balance = units * minimum - cost
    text = f"按 {step:f} {model['currency']}步长报价，覆盖本批成本的最低单价为 {minimum:f} {model['currency']}，余额 {current_balance:f}。"
    if prior is not None:
        prior_balance = units * prior - cost
        text += f"低一档 {prior:f} 时余额 {prior_balance:f}。"
    return {"minimum": format(minimum, "f"), "step": format(step, "f"), "text": text}


def verify_price_language(data):
    model = data["scenario"]
    boundary = price_boundary(model)
    if boundary["minimum"] is None:
        return
    minimum, step = (Decimal(boundary[key]) for key in ("minimum", "step"))
    if minimum < step:
        return
    low = format((minimum-step).normalize(), "f")
    value = r"(?<![\d.])" + re.escape(low) + r"(?![\d.])"
    language = [data["summary"]["text"], data["limit"], data["next"],
                *(v for row in data["rows"] for v in row["cells"])]
    # A theoretical quotient or a loss at the lower price is valid; a quote promised to cover cost is not.
    for sentence in language:
        for clause in re.split(r"[。；;\n]", sentence):
            if not re.search(value, clause):
                continue
            if re.search(value + r".{0,8}(?:亏|不足|未覆盖|不能覆盖|不够|缺口)", clause):
                continue
            if re.search(value + r"\s*(?:元|美元|港元)?\s*(?:即可|便可|才|可以|能|就)?(?:保本|覆盖(?:本批|整批)?成本|打平)", clause) or re.search(
                    r"(?:最低(?:覆盖|保本)?价|保本单价|保本价|单价需不低于|按分至少|报价至少)[^，,。；]{0,24}" + value, clause):
                raise ValueError("报价下限与原件复算不符。"+boundary["text"])


def validate(model, sources, binaries):
    boundary = price_boundary(model)
    if Decimal(boundary["step"]) != Decimal("0.01"):
        declared = model.get("step_basis", {})
        sid = declared.get("source")
        if type(sid) is not int or sid not in model["refs"] or not declared.get("phrase") or declared["phrase"] not in sources[sid-1]["quote"]:
            raise ValueError("两个示例单价不能推出报价步长。按 0.01 做比较；其他步长请绑定用户明说的报价规则或选定假设。")
    for key in ("units", "price", "cost"):
        rule = model.get("basis", {}).get(key)
        if not isinstance(rule, dict) or rule.get("source") not in model["refs"]:
            raise ValueError("每个试算值须绑定原件及可重复的计算规则：" + key)
        if calculate(rule, sources, binaries) != Decimal(str(model[key])):
            raise ValueError("原件复算与所填数值不符：" + key)

