"""Keep the editable response sheet separate from the verified delivered template."""
import csv
from io import BytesIO, StringIO
from pathlib import Path

import project_card as pc
from research_forms import safe_csv


def sheet_values(raw, suffix):
    if suffix == ".csv":
        return list(csv.reader(StringIO(raw.decode("utf-8-sig"))))
    from workbook_support import excel
    load_workbook = excel().load_workbook
    book = load_workbook(BytesIO(raw), read_only=True, data_only=False)
    try:
        return list(book.worksheets[0].values)
    finally:
        book.close()


def checked_copy(root, state):
    path = pc._confined(root, state["working"])
    original = pc._confined(root, state["template"])
    if path.is_symlink() or not path.is_file():
        raise ValueError("找不到本次可填写的工作表，请核对项目目录。")
    raw = path.read_bytes()
    if raw != original.read_bytes():
        rows = sheet_values(raw, path.suffix.lower())
        expected = sheet_values(original.read_bytes(), original.suffix.lower())
        if not rows or list(rows[0][:7]) != list(expected[0]):
            raise ValueError("工作表的栏目已改变，请保留手改件，选择要承接的栏目。")
    return raw


def trial_carry_plan(root, old, spec):
    """Keep an unmatched hand-filled legacy row traceable after a trial form changes."""
    if not old or not old.get("working"):
        return {}, False
    path = pc._confined(root, old["working"])
    prior = path.read_bytes()
    if prior == pc._confined(root, old["template"]).read_bytes():
        return {}, False
    mapping = {}
    names = {row["cells"][0] for row in spec["rows"]}
    spec["trial_record"]["previous_working"] = old["working"]
    spec["limit"] += " 旧版手填原件随完整包保留，按其原始项目名核对。"
    try:
        checked_copy(root, old)
        rows = sheet_values(prior, path.suffix.lower())[1:]
        filled = [(n, r[0]) for n, r in enumerate(rows, 2) if len(r) >= 7 and r[0] and r[6] not in (None, "")]
        if len(filled) != len({key for n, key in filled}):
            raise ValueError("旧表有重名的已填项目")
    except Exception:
        spec["limit"] += " 旧表栏目或重名项目无法逐项确定，本版另给可填表，原手填由持有人按原件核对。"
        return {}, True
    for number, key in filled:
        if key in names:
            continue
        label = f"旧稿手填（原表 A{number}）"
        mapping[key] = label
        spec["rows"].append({"cells": [label, "旧版原件中的手填内容见末栏，原表保留。",
                                     "按原工作表核对这条记录。", "手填只承接观察；决定另引实际许可。",
                                     "有歧义时先注明原表位置。"], "refs": spec["summary"]["refs"]})
    return mapping, False


def carry_answers(root, old, companion_raw, suffix, *, preserve_source_order=False, row_aliases=None):
    if not old or not old.get("working"):
        return companion_raw
    prior = checked_copy(root, old)
    if prior == pc._confined(root, old["template"]).read_bytes():
        return companion_raw
    answers = {}
    for row in sheet_values(prior, Path(old["working"]).suffix.lower())[1:]:
        if len(row) >= 7 and row[0] and row[6] not in (None, ""):
            if row[0] in answers:
                raise ValueError("已填写记录里有重名对象，请先区分要接续的两行。")
            answers[(row_aliases or {}).get(row[0], row[0])] = row[6]
    if not answers:
        return companion_raw
    def combine(current, prior):
        if not current:
            return prior
        if preserve_source_order:
            # Keep manual notes, then the verified quote/source pairs, including repeated quotes.
            generated = set(str(current).splitlines())
            manual = [line for line in str(prior).splitlines() if line not in generated]
            return "\n".join([*manual, str(current)])
        parts = [*str(prior).splitlines(), *str(current).splitlines()]
        return "\n".join(dict.fromkeys(parts))
    if suffix == ".csv":
        rows = sheet_values(companion_raw, suffix)
        for row in rows[1:]:
            if row[0] in answers:
                row[6] = str(combine(row[6], answers[row[0]]))
        return safe_csv(rows)
    from workbook_support import excel
    load_workbook = excel().load_workbook
    book = load_workbook(BytesIO(companion_raw))
    sheet = book.worksheets[0]
    for row in list(sheet.rows)[1:]:
        if row[0].value in answers:
            cell = row[6]
            cell.value = combine(cell.value, answers[row[0].value])
            if isinstance(cell.value, str):
                cell.data_type = "s"
    buf = BytesIO()
    book.save(buf)
    book.close()
    return buf.getvalue()

