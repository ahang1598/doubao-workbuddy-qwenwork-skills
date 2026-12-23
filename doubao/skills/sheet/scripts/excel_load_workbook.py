"""Editable xlsx reader preserving rich runs and literal x005F_ text.

openpyxl 3.1.5 removes x005F_ unconditionally in its rich-text reader.
Read shared strings without that replacement, and restore affected inline
strings from the same open source file before returning the workbook. This
does not extend openpyxl's support for other workbook features.
"""
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import MethodType
import re
import warnings
from zipfile import ZIP_DEFLATED

from openpyxl import LXML, Workbook
from openpyxl.cell.cell import Cell
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import Text
from openpyxl.reader.excel import ExcelReader
from openpyxl.utils.cell import coordinate_to_tuple
from openpyxl.worksheet._reader import WorkSheetParser
from openpyxl.writer.excel import ExcelWriter
from openpyxl.xml.constants import SHARED_STRINGS, SHEET_MAIN_NS
from openpyxl.xml.functions import iterparse

try:
    from ._excel_text_writer import WorksheetArchive as _WorksheetArchive
    from ._xlsx_compat import CompatibilityLimitError, normalize_inline_rich_text_to_shared_strings
except ImportError:
    from _excel_text_writer import WorksheetArchive as _WorksheetArchive
    from _xlsx_compat import CompatibilityLimitError, normalize_inline_rich_text_to_shared_strings

NS = "{" + SHEET_MAIN_NS + "}"
XSTRING_ESCAPE = re.compile(r"_[xX][0-9A-Fa-f]{4}_")


def _check_text(node):
    # Decoding escaped text requires a matching writer. Do not expose XML escape
    # spellings as business values, or silently change their meaning on save.
    texts = [t.text or "" for t in node.iter(NS + "t")]
    if any(XSTRING_ESCAPE.search(t) for t in texts + ["".join(texts)]):
        raise RuntimeError("源文本含 OOXML 特殊转义，此加载器不能保证无损编辑；"
                           "尚未保存，请保留源文件并说明未完成部分，不要改用有损加载方式")


def _read_text(node):
    """Retain the source XML text and run properties; do not strip substrings."""
    _check_text(node)
    plain = node.find(NS + "t")
    if plain is not None:
        return plain.text or ""
    text = Text.from_tree(node)
    if text.t is not None:
        return text.t
    runs = [TextBlock(run.rPr, run.t or "") if run.rPr else (run.t or "")
            for run in text.r]
    if not runs:
        return ""
    if len(runs) == 1 and isinstance(runs[0], str):
        return runs[0]
    return CellRichText(runs)


class _InlineTextParser(WorkSheetParser):
    def parse(self):
        for _, element in iterparse(self.source):
            if element.tag == NS + "row":
                if any(cell.get("t") == "inlineStr" and cell.find(NS + "is") is not None
                       for cell in element):
                    row = self.parse_row(element)
                    self.row_dimensions.clear()
                    yield row
                else:
                    self.row_counter = int(float(element.get("r", self.row_counter + 1)))
                element.clear()

    def parse_cell(self, element):
        """Locate affected inline text without interpreting formulas or numbers."""
        # Reuse parse_row's row/cell counter semantics, including omitted r.
        coordinate = element.get("r")
        if coordinate:
            row, column = coordinate_to_tuple(coordinate)
            self.col_counter = column
        else:
            self.col_counter += 1
            row, column = self.row_counter, self.col_counter
        if element.get("t") != "inlineStr" or element.find(NS + "f") is not None:
            return None
        node = element.find(NS + "is")
        if node is not None:
            _check_text(node)
            if any("x005F_" in (t.text or "") for t in node.iter(NS + "t")):
                return row, column, _read_text(node)
        return None


class _LiteralTextReader(ExcelReader):
    def read_strings(self):
        """Read shared strings in index order without removing literal text."""
        part = self.package.find(SHARED_STRINGS)
        if part is not None:
            with self.archive.open(part.PartName.lstrip("/")) as source:
                for _, node in iterparse(source):
                    if node.tag == NS + "si":
                        self.shared_strings.append(_read_text(node))
                        node.clear()

    def read_worksheets(self):
        """Bind worksheets, then restore affected inline text before returning."""
        super().read_worksheets()
        for sheet, rel in self.parser.find_sheets():
            if not rel.Type.endswith("/worksheet"):
                continue
            ws = self.wb[sheet.name]
            for cell in ws._cells.values():
                if isinstance(cell.value, CellRichText):
                    cell._value = deepcopy(cell.value)
            with self.archive.open(rel.target) as source:
                parser = _InlineTextParser(source, self.shared_strings)
                for _, cells in parser.parse():
                    for item in cells:
                        if item is None:
                            continue
                        row, column, value = item
                        cell = ws._cells.get((row, column))
                        if not isinstance(cell, Cell) or cell.data_type != "s":
                            raise RuntimeError("无法无损恢复源单元格文本：{}!{}:{}".format(sheet.name, row, column))
                        # Avoid Cell.value's formula/error inference and truncation.
                        cell._value = value


def _save_preserving_text(workbook, filename):
    """Keep explicit empty strings and carriage returns through serialization."""
    empty_cells = []
    try:
        for ws in workbook.worksheets:
            for cell in ws._cells.values():
                value = cell._value
                if cell.data_type == "s" and isinstance(value, str) and value == "":
                    empty_cells.append((cell, value))
                    # openpyxl otherwise writes a bare cell that reloads as None.
                    cell._value = CellRichText()
        if LXML:
            Workbook.save(workbook, filename)
        else:
            with _WorksheetArchive(filename, "w", ZIP_DEFLATED) as archive:
                workbook.properties.modified = datetime.now(timezone.utc).replace(tzinfo=None)
                ExcelWriter(workbook, archive).save()
        if isinstance(filename, (str, os.PathLike)):
            try:
                normalize_inline_rich_text_to_shared_strings(filename)
            except CompatibilityLimitError:
                pass
    finally:
        for cell, value in empty_cells:
            cell._value = value


_BENIGN_OPENPYXL_WARNINGS = frozenset({
    "Workbook contains no default style, apply openpyxl's default",
    "Workbook contains no stylesheet, using openpyxl's defaults",
})


def load_workbook(filename, *, read_only=False, keep_vba=False, data_only=False,
                  keep_links=True, rich_text=True):
    """Load an editable .xlsx with formulas, links, rich text and literal text.

    OOXML _xHHHH_ escape sequences are rejected before returning any workbook;
    they require a compatible decoder/writer pair beyond this narrow fix.
    The returned workbook's save method retains explicit empty strings and carriage returns.

    Usage from the skill directory:
        from scripts.excel_load_workbook import load_workbook
        wb = load_workbook('./source.xlsx')
        wb['明细'].column_dimensions['A'].width = 20
        wb.save('./edited.xlsx')
    """
    if read_only:
        raise ValueError("此加载器仅用于可编辑保存，不支持 read_only=True；"
                         "只读流式扫描请用 openpyxl.load_workbook(path, read_only=True, data_only=False)")
    if data_only:
        raise ValueError("此加载器仅用于可编辑保存，不支持 data_only=True；"
                         "仅读公式缓存请用 openpyxl.load_workbook(path, read_only=True, data_only=True) 且不要保存")
    if keep_vba:
        raise ValueError("此加载器不支持 keep_vba=True；含宏工作簿请保留源文件并说明限制")
    if not rich_text:
        raise ValueError("此加载器固定保留富文本，不支持 rich_text=False 降级加载")
    path = Path(filename)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("此加载器只支持 .xlsx；.xls 请先完整转换为 .xlsx")
    with path.open("rb") as source_file:
        before = os.fstat(source_file.fileno())
        reader = _LiteralTextReader(source_file, read_only=False, keep_vba=False,
                                    data_only=False, keep_links=bool(keep_links), rich_text=True)
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always', UserWarning)
                reader.read()
            after = os.fstat(source_file.fileno())
            fields = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
            if any(getattr(before, field) != getattr(after, field) for field in fields):
                reader.wb.close()
                raise RuntimeError('读取期间源文件发生变化，未返回可编辑对象；等待写入完成后再读取。')
            compat_warnings = [
                w for w in caught
                if str(w.message).strip() not in _BENIGN_OPENPYXL_WARNINGS
            ]
            if compat_warnings:
                reader.wb.close()
                raise RuntimeError('读取源文件产生兼容性警告，未返回可编辑对象：' + str(compat_warnings[0].message)
                                   + '；保留源文件，选择可保真路径，不忽略警告或重建原表。')
            reader.wb.save = MethodType(_save_preserving_text, reader.wb)
            return reader.wb
        finally:
            reader.archive.close()
