#!/usr/bin/env python3
"""从 JSONL 分块新建普通明细工作簿，不读取或改写已有模板。

python3 scripts/excel_build_workbook.py --spec ./book.json --output ./report.xlsx
仅重建本次生成的文件时可加 --overwrite。数据路径相对 spec 文件所在目录。
默认仅构建；允许上传且本地加工完成时加 --publish-state 与 --name 保存后导入。
退出码 0 为所选步骤完成，2 为输入或保存失败，4 为已保存但导入未完成；不重算或渲染。
"""
import argparse
import codecs
from datetime import date
import json
import math
import os
from pathlib import Path
import re
import sys

try:
    from openpyxl import LXML, Workbook
    from openpyxl.compat import safe_string
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError as exc:
    OPENPYXL_IMPORT_ERROR = exc
else:
    OPENPYXL_IMPORT_ERROR = None

try:
    from openpyxl.cell.rich_text import CellRichText
except ImportError:
    CellRichText = None


class BuildError(ValueError):
    """配置、数据或输出不满足无损构建要求时报告的错误。"""


class InputNotFoundError(BuildError):
    """标明缺失的是构建输入，供调用方局部恢复。"""

    def __init__(self, path):
        self.path = str(path.resolve())
        super().__init__("构建输入不存在：{}".format(self.path))


def open_input(path):
    """打开输入；其它读取错误仍保留原来的错误语义。"""
    try:
        return path.open(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise InputNotFoundError(path) from exc


CELL_TYPES = ("text", "number", "boolean", "date", "formula")
# Match the editable reader's unsupported Xstring spellings, including escaped underscores.
XSTRING_ESCAPE = re.compile(r"_[xX][0-9A-Fa-f]{4}_")


def unique_object(pairs):
    """解析 JSON 对象键值对，拒绝重复字段而不静默覆盖。"""
    result = {}
    for key, value in pairs:
        if key in result:
            raise BuildError("JSON 包含重复字段：{}".format(key))
        result[key] = value
    return result


def reject_constant(value):
    """拒绝 JSON 中非标准的 NaN 和 Infinity 常量。"""
    raise BuildError("JSON 不接受非有限数值：{}".format(value))


def parse_json(text, location):
    """严格解析 JSON，并在错误中附上输入位置与局部恢复提示。"""
    try:
        return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, TypeError) as exc:
        raise BuildError("{}：{}；只修复该文件，不重写其它已完成文件".format(location, exc)) from exc


def fields(obj, allowed, required, where):
    """检查配置对象的必需字段及允许字段集合。"""
    if not isinstance(obj, dict):
        raise BuildError("{} 必须是 JSON object".format(where))
    unknown, missing = set(obj) - set(allowed), set(required) - set(obj)
    if unknown or missing:
        raise BuildError("{} 字段不匹配：缺少 {}；不支持 {}".format(where, sorted(missing), sorted(unknown)))


def text(value, where):
    """验证并返回非空、未超出单格长度限制的文本。"""
    if not isinstance(value, str) or not value.strip():
        raise BuildError("{} 必须是非空文本且不超过 32767 字符".format(where))
    if len(value.encode('utf-16-le')) // 2 > 32767:
        raise BuildError('{} 文本超过 32767 个 UTF-16 单元'.format(where))
    return value


def dimension(value, where, maximum):
    """验证行高或列宽是允许范围内的有限正数。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise BuildError("{} 必须是有限数值".format(where))
    if not 0 < value <= maximum:
        raise BuildError("{} 必须在 (0, {}] 内".format(where, maximum))
    return value


def read_spec(path):
    """读取建表配置，校验子表与列定义并解析数据块路径。"""
    with open_input(path) as source:
        spec = parse_json(source.read(), str(path))
    fields(spec, {"sheets"}, {"sheets"}, "spec")
    if not isinstance(spec["sheets"], list) or not spec["sheets"]:
        raise BuildError("sheets 必须是非空数组")
    names, inputs = set(), {path.resolve()}
    for sheet in spec["sheets"]:
        fields(sheet, {"name", "columns", "data_files", "data_keys", "defaults", "omit_keys",
                       "row_height", "freeze_header", "expected_rows", "header_row"},
               {"name", "columns", "data_files"}, "sheet")
        name = text(sheet["name"], "sheet.name")
        if len(name) > 31 or re.search(r"[\\/*?:\[\]]", name) or name.startswith("'") or name.endswith("'"):
            raise BuildError("子表名不符合 Excel 命名限制：{}".format(name))
        if name.casefold() in names:
            raise BuildError("子表名重复（不区分大小写）：{}".format(name))
        names.add(name.casefold())
        columns = sheet["columns"]
        if not isinstance(columns, list) or not 1 <= len(columns) <= 16384:
            raise BuildError("{}.columns 必须含 1~16384 列".format(name))
        keys = set()
        for column in columns:
            fields(column, {"key", "title", "width", "number_format", "align", "type"},
                   {"key"}, name + ".column")
            key = text(column["key"], name + ".column.key")
            if key in keys:
                raise BuildError("{} 列字段重复：{}".format(name, key))
            keys.add(key)
            column["title"] = text(column.get("title", key), name + ".column.title")
            column["width"] = dimension(column.get("width", 15), name + ".column.width", 255)
            if "number_format" in column:
                text(column["number_format"], name + ".column.number_format")
            if "align" in column and column["align"] not in ("left", "center", "right"):
                raise BuildError("{}.column.align 只支持 left / center / right".format(name))
            if "type" in column and column["type"] not in CELL_TYPES:
                raise BuildError("{}.column.type 只支持 {}".format(name, " / ".join(CELL_TYPES)))
        omitted = sheet.get("omit_keys", [])
        if not isinstance(omitted, list):
            raise BuildError("{}.omit_keys 必须是明确不输出的字段名数组".format(name))
        for key in omitted:
            text(key, name + ".omit_keys[]")
        if len(set(omitted)) != len(omitted) or set(omitted) & keys:
            raise BuildError("{}.omit_keys 不能重复或包含输出字段".format(name))
        fields(sheet.get("defaults", {}), keys, (), name + ".defaults")
        if "data_keys" in sheet:
            data_keys = sheet["data_keys"]
            if not isinstance(data_keys, list) or not data_keys:
                raise BuildError("{}.data_keys 必须是非空字段名数组".format(name))
            for key in data_keys:
                text(key, name + ".data_keys[]")
            if len(set(data_keys)) != len(data_keys):
                raise BuildError("{}.data_keys 包含重复字段".format(name))
            unmapped = set(data_keys) - keys - set(omitted)
            if unmapped:
                raise BuildError("{} 输入字段未映射到输出列：{}；补齐 columns，"
                                 "仅任务明确裁列时用 omit_keys 声明，不静默丢字段".format(name, sorted(unmapped)))
            missing = keys - set(data_keys) - set(sheet.get("defaults", {}))
            if missing:
                raise BuildError("{} 的 data_keys / defaults 缺少输出字段 {}".format(name, sorted(missing)))
            untyped = [c["key"] for c in columns if "type" not in c]
            if untyped:
                raise BuildError("{} 紧凑数组的输出列须声明 type：{}；混合类型或字段不稳定时用具名对象".format(
                    name, untyped))
        sheet["row_height"] = dimension(sheet.get("row_height", 30), name + ".row_height", 409)
        sheet['header_row'] = sheet.get('header_row', 1)
        if type(sheet['header_row']) is not int or not 1 <= sheet['header_row'] < 1048576:
            raise BuildError('header_row 必须为 1~1048575 的整数')
        if not isinstance(sheet.get("freeze_header", False), bool):
            raise BuildError("freeze_header 必须是 boolean")
        expected = sheet.get("expected_rows")
        if expected is not None and (type(expected) is not int or not 0 <= expected <= 1048575):
            raise BuildError("expected_rows 必须是 0~1048575 的整数")
        files = sheet["data_files"]
        if not isinstance(files, list) or (not files and expected != 0):
            raise BuildError("{}.data_files 必须是 JSONL 文件列表；仅 expected_rows=0 时允许空列表".format(name))
        resolved = [(path.parent / text(f, "data_files[]")).resolve() for f in files]
        if len(set(resolved)) != len(resolved):
            raise BuildError("{} 重复引用数据块".format(name))
        sheet["data_files"] = resolved
        inputs.update(resolved)
    return spec, inputs


def validate_integer(value, where):
    """拒绝无法在写入序列化及浮点表示中精确保留的整数。"""
    try:
        # Use the writer's numeric serializer, then the spreadsheet's floating-point
        # representation. A binary-exact int can still lose precision during serialization.
        retained = float(safe_string(value)) == value
    except (OverflowError, ValueError):
        retained = False
    if not retained:
        raise BuildError("{} 整数无法经数值序列化和浮点表示精确保留；"
                         "请按业务语义选择文本或其它精确表示，不自动舍入".format(where))


def assign(cell, value, where):
    """按显式类型写入单格，保留字面文本并拒绝不支持的值。"""
    if isinstance(value, dict):
        if set(value) == {"formula"}:
            formula = text(value["formula"], where + ".formula")
            if not formula.startswith("=") or not formula[1:].strip():
                raise BuildError("{} 的公式必须以 = 开头且有表达式".format(where))
            if len(formula.encode('utf-16-le')) // 2 > 8192:
                raise BuildError('{} 公式超过 8192 个 UTF-16 单元'.format(where))
            cell.value = formula
            return 1
        if set(value) == {"date"}:
            cell.value = date.fromisoformat(text(value["date"], where + ".date"))
            cell.number_format = "yyyy-mm-dd"
            return 0
        raise BuildError("{} 仅支持 JSON 标量或单字段 formula/date 对象".format(where))
    if isinstance(value, str):
        if len(value.encode('utf-16-le')) // 2 > 32767:
            raise BuildError("{} 文本超出 Excel 单格长度，未截断保存".format(where))
        if re.search(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", value):
            raise BuildError("{} 含 Excel 不支持的控制字符，未自动删除内容".format(where))
        if XSTRING_ESCAPE.search(value):
            raise BuildError("{} 含 OOXML 特殊转义形态文本，当前编辑加载器不支持；"
                             "请保留原文并选择可保真处理该文本的路径，不自动转义或删改".format(where))
        if value == "":
            if CellRichText is None:
                raise BuildError(
                    "{} 含显式空字符串，需要 openpyxl >= 3.1（提供 openpyxl.cell.rich_text.CellRichText）"
                    "以无损区分空字符串与空单元格；请升级 openpyxl 或改用 null 表示空单元格".format(where)
                )
            cell.value = CellRichText()
        else:
            cell.value = value
            cell.data_type = "s"  # = 开头的外部文本不能隐式变成公式；编号保持文本。
    elif value is None or isinstance(value, (bool, int, float)):
        if type(value) is int:
            validate_integer(value, where)
        elif isinstance(value, float) and not math.isfinite(value):
            raise BuildError("{} 不接受非有限数值".format(where))
        cell.value = value
    else:
        raise BuildError("{} 不接受数组或嵌套数据".format(where))
    return 0


def bind_record(record, sheet, where):
    """先按声明的字段顺序绑定，再按输出 columns 选择；不在业务代码里手写位置索引。"""
    if "data_keys" in sheet:
        keys = sheet["data_keys"]
        if not isinstance(record, list) or len(record) != len(keys):
            raise BuildError("{} 必须是与 data_keys 对应的 {} 项数组，不自动补齐或截短".format(where, len(keys)))
        record = dict(zip(keys, record))
    elif not isinstance(record, dict):
        raise BuildError("{} 必须是具名字段 object；紧凑数组须先声明 data_keys".format(where))
    unmapped = set(record) - {c["key"] for c in sheet["columns"]} - set(sheet.get("omit_keys", []))
    if unmapped:
        raise BuildError("{} 输入字段未映射到输出列：{}；补齐 columns，"
                         "仅任务明确裁列时用 omit_keys 声明，不静默丢字段".format(where, sorted(unmapped)))
    result = dict(sheet.get("defaults", {}))
    result.update(record)  # 只补缺省字段；显式 null / 0 / false / 空字符串均覆盖默认值。
    missing = [c["key"] for c in sheet["columns"] if c["key"] not in result]
    if missing:
        raise BuildError("{} 缺少字段 {}；未知值显式写 null，不移动其它字段补位".format(where, missing))
    return result


def validate_type(value, column, where):
    """验证声明类型，不推断字段语义、不自动转换编号或数字文本。"""
    expected = column.get("type")
    if expected is None or value is None:
        return
    matches = {
        "text": isinstance(value, str),
        "number": type(value) in (int, float),
        "boolean": type(value) is bool,
        "date": isinstance(value, dict) and set(value) == {"date"},
        "formula": isinstance(value, dict) and set(value) == {"formula"},
    }
    if not matches[expected]:
        raise BuildError("{} 字段 {} 要求 {}，实际为 {}；检查字段顺序，不自动转换".format(
            where, column["key"], expected, type(value).__name__))


def horizontal_alignment(cell):
    """根据已写入的单元格类型选择基础水平对齐方式。"""
    if cell.data_type == "f":
        return "general"  # 公式可能返回文本，交给表格引擎按结果类型展示。
    if isinstance(cell.value, (bool, date)):
        return "center"
    if isinstance(cell.value, (int, float)):
        return "right"
    return "left"


def publish_workbook(temp_path, destination, overwrite):
    """从持有的文件描述符发布完整文件；默认不覆盖。"""
    from _lo_reuse import publish_output
    stream, directory = temp_path
    publish_output(stream, directory, destination, overwrite=overwrite)


def append_data_file(ws, sheet, data_path, count, body_font):
    """校验并追加一个 JSONL 数据块，返回累计行数与新增公式数。"""
    formulas, nonempty = 0, False
    with open_input(data_path) as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            nonempty = True
            where = "{}:{}".format(data_path, line_no)
            record = bind_record(parse_json(line, where), sheet, where)
            count += 1
            if count + sheet['header_row'] > 1048576:
                raise BuildError("{} 超过 Excel 行数限制".format(ws.title))
            for j, column in enumerate(sheet["columns"], 1):
                cell = ws.cell(count + sheet['header_row'], j)
                try:
                    validate_type(record[column["key"]], column, where)
                    formulas += assign(cell, record[column["key"]], where + "." + column["key"])
                except (ValueError, TypeError, OverflowError) as exc:
                    raise BuildError("{} 字段 {}：{}".format(where, column["key"], exc)) from exc
                cell.font = body_font
                cell.alignment = Alignment(horizontal=column.get("align", horizontal_alignment(cell)),
                                           vertical="center", wrap_text=True)
                if "number_format" in column:
                    cell.number_format = column["number_format"]
            ws.row_dimensions[count + sheet['header_row']].height = sheet["row_height"]
    if not nonempty and sheet.get("expected_rows") != 0:
        raise BuildError("数据块意外为空：{}；补齐该块；仅确认业务结果为零条时声明 expected_rows=0".format(data_path))
    return count, formulas


def build(spec_path, output, overwrite=False):
    """按配置创建工作簿，完整保存后原子发布并返回构建摘要。"""
    if OPENPYXL_IMPORT_ERROR is not None:
        raise OPENPYXL_IMPORT_ERROR
    from _lo_reuse import output_file
    spec, inputs = read_spec(spec_path)
    destination = output.resolve()
    if destination.suffix.lower() != ".xlsx":
        raise BuildError("output 必须是 .xlsx 文件")
    if destination in inputs or (destination.exists() and any(
            p.exists() and destination.samefile(p) for p in inputs)):
        raise BuildError("output 不能覆盖 spec 或数据块")
    if output.is_symlink() or (output.exists() and not overwrite):
        raise BuildError("输出已存在或是符号链接；换新路径，仅重建本次生成的文件时使用 --overwrite")
    wb = Workbook()
    wb.remove(wb.active)
    summaries, formulas = [], 0
    try:
        for sheet in spec["sheets"]:
            ws = wb.create_sheet(sheet["name"])
            columns = sheet["columns"]
            header_font = Font(name="微软雅黑", size=10, bold=True, color="245076")
            body_font = Font(name="微软雅黑", size=10, color="191B1D")
            for j, column in enumerate(columns, 1):
                cell = ws.cell(sheet['header_row'], j)
                assign(cell, column["title"], "{} 子表 {} 表头字段 {}".format(
                    spec_path, sheet["name"], column["key"]))
                cell.font = header_font
                cell.fill = PatternFill("solid", fgColor="D7E9F8")
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = Border(bottom=Side(style="thin", color="CCD3D8"))
                ws.column_dimensions[get_column_letter(j)].width = column["width"]
            ws.row_dimensions[sheet['header_row']].height = 30
            count = 0
            for data_path in sheet["data_files"]:
                count, added_formulas = append_data_file(ws, sheet, data_path, count, body_font)
                formulas += added_formulas
            if sheet.get("expected_rows") is not None and count != sheet["expected_rows"]:
                raise BuildError("{} 记录数为 {}，要求 {}；按需求修正数据，不凑数或静默裁剪".format(
                    ws.title, count, sheet["expected_rows"]))
            ws.auto_filter.ref = "A{}:{}{}".format(sheet['header_row'], get_column_letter(len(columns)), count + sheet['header_row'])
            if sheet.get("freeze_header", False):
                ws.freeze_panes = "A{}".format(sheet['header_row'] + 1)
            summaries.append({"sheet_name": ws.title, "rows": count, "columns": len(columns),
                              "output_keys": [c["key"] for c in columns],
                              "omitted_keys": sheet.get("omit_keys", [])})
        destination.parent.mkdir(parents=True, exist_ok=True)
        with output_file(destination, mode=0o600) as output:
            if LXML:
                wb.save(output[0])
            else:
                from zipfile import ZIP_DEFLATED
                from openpyxl.writer.excel import ExcelWriter
                from _excel_text_writer import WorksheetArchive
                with WorksheetArchive(output[0], 'w', ZIP_DEFLATED) as archive:
                    ExcelWriter(wb, archive).save()
            publish_workbook(output, destination, overwrite)
        return {"status": "built", "output": str(destination), "sheets": summaries,
                "formula_cells": formulas, "formula_results_calculated": False}
    finally:
        wb.close()


def _dumps_stdout_json(payload, stream=None):
    """UTF-8 stdout 输出可读中文 JSON，非 UTF-8 编码自动回退 ASCII-safe JSON。"""
    target = sys.stdout if stream is None else stream
    encoding = getattr(target, 'encoding', None)
    use_utf8 = encoding is None
    if not use_utf8:
        try:
            use_utf8 = codecs.lookup(encoding).name in ('utf-8', 'utf-8-sig')
        except LookupError:
            use_utf8 = False
    if use_utf8:
        text = json.dumps(payload, ensure_ascii=False)
        try:
            text.encode('utf-8')
            return text
        except UnicodeEncodeError:
            pass
    return json.dumps(payload, ensure_ascii=True)


def main():
    """处理命令行参数，输出 JSON 回执并返回构建结果退出码。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true", help="仅重建本次生成的工作簿，不用于编辑用户原件")
    parser.add_argument("--publish-state", type=Path, help="显式选择保存后导入，使用新的持久回执JSON；省略时不上传")
    parser.add_argument("--name", help="在线表格标题，与--publish-state一起使用")
    args = parser.parse_args()
    try:
        if args.publish_state is not None:
            if args.overwrite or not args.name or not args.name.strip():
                parser.error("--publish-state requires a non-empty --name and cannot be combined with --overwrite")
            state = args.publish_state
            lock = state.with_name(state.name + '.lock')
            _, inputs = read_spec(args.spec)
            if (state.exists() or state.is_symlink() or lock.exists() or lock.is_symlink()
                    or not state.parent.is_dir()
                    or {state.resolve(), lock.resolve()} & (inputs | {args.output.resolve()})):
                parser.error("--publish-state and its lock must be new separate files in an existing directory; "
                             "resume an existing import with excel_publish.py instead")
        elif args.name is not None:
            parser.error("--name requires explicit --publish-state; local-only builds do not upload")
        result = build(args.spec, args.output, args.overwrite)
    except InputNotFoundError as exc:
        print(_dumps_stdout_json({"status": "error", "error_code": "input_not_found",
                                  "error": str(exc), "missing_path": exc.path}))
        print("先核对工作目录与 missing_path，只恢复缺失的配置或数据块；"
              "保留其余输入与已有输出，不整份重写或连续换目录试写。"
              "恢复后同一输入仍不可用时，不重复同一恢复过程并说明限制。", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, OverflowError, ImportError) as exc:
        print(_dumps_stdout_json({"status": "error", "error": str(exc)}))
        print("构建未完成。修复指定数据块或配置后重跑，已有输出不因输入错误被覆盖。"
              "缺少 openpyxl 时在同一 Python 环境安装；用户原件或模板请走原有编辑流程。", file=sys.stderr)
        return 2
    if args.publish_state is not None:
        try:
            from excel_publish import publish
            delivery = publish(result['output'], args.publish_state, name=args.name)
        except Exception as exc:
            delivery = dict(status='publish_unknown', error=str(exc), state=str(args.publish_state.absolute()))
        result = dict(status='built_and_imported' if delivery.get('status') == 'imported' else 'saved_publish_incomplete',
                      saved=result, delivery=delivery)
        print(_dumps_stdout_json(result))
        if result['status'] == 'saved_publish_incomplete':
            if delivery.get('status') == 'import_not_started' and delivery.get('import_started') is False:
                action_text = delivery.get('action') or '本次尚未启动导入，请按 delivery 处理。'
                print('文件已保存，不重建或覆盖；保留 saved.output 与 delivery 回执。{}'.format(action_text),
                      file=sys.stderr)
                return 4
            print('文件已保存，不重建或覆盖；保留 saved.output 与 delivery 回执，'
                  '按导入状态恢复原任务，不换状态文件重导。', file=sys.stderr)
            return 4
        return 0
    print(_dumps_stdout_json(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
