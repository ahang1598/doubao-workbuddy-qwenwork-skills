#!/usr/bin/env python3
"""Recalculate a workbook copy with LibreOffice and save it for reading values.

Uses calculateAll(), including workbooks with manual calculation and stale caches.
The source is read-only; the output copy may have LibreOffice formatting changes.
"""
from __future__ import annotations

import argparse
import contextlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Tuple
from _lo_reuse import OutputReuse, digest_file, dumps_stdout_json, publish_new_output, reuse_result

from excel_lo_runtime import (LO_START_FAILURE_MARKERS, get_soffice_env, profile_arg,
                              run_managed_process, soffice_detail, sweep_stale_profiles)

PROFILE_MACRO_DIR = Path("user/basic/Standard")
MACRO_FILENAME = "Module1.xba"

# 未完成重算时写进 failure_kind，调用方据此选处置：启动失败已自动换新 profile 重试过一次，
# 超时说明 soffice 挂在等待上——两者都不该再重跑或加长超时。
FAILURE_START = "lo_start_failed"
FAILURE_TIMEOUT = "timeout"
FAILURE_MACRO = "macro_setup_failed"
FAILURE_UNKNOWN = "recalc_failed"
PROFILE_PREFIX = "excel-recalculate-profile-"
MISSING_LIBREOFFICE_GUIDANCE = (
    "后续步骤依赖计算值时，若本地工作簿因缺少 LibreOffice 无法重算，直接说明该部分未完成。禁止使用其他引擎进行计算校验。"
    "严禁改用 Excel App、Excel COM / win32com / pywin32 / xlwings / "
    "New-Object -ComObject Excel.Application、WPS、Numbers / AppleScript、"
    "Python 公式计算库（formulas/xlcalculator/pycel）等替代计算或校验。"
)

MAX_FORMULA_SAMPLE_CHARS = 200
MAX_DIAGNOSTIC_ENTRIES = 8
FORMULA_REF_AND_QUOTE_RE = re.compile(r'"(?:""|[^"])*"|\'(?:\'\'|[^\'])*\'|\[[^\]]*\]')
FORMULA_FUNC_RE = re.compile(r'(?<![A-Za-z0-9_.])([A-Za-z_][A-Za-z0-9_.]*)\s*\(')
FULLWIDTH_FORMULA_CHARS = frozenset(('“', '”', '‘', '’', '（', '）', '，'))
MODERN_EXCEL_FUNCTIONS = frozenset((
    'XLOOKUP', 'XMATCH', 'LET', 'LAMBDA', 'FILTER', 'SORT', 'SORTBY', 'UNIQUE', 'SEQUENCE',
    'TEXTJOIN', 'TEXTSPLIT', 'TEXTBEFORE', 'TEXTAFTER', 'VSTACK', 'HSTACK', 'TOCOL', 'TOROW',
    'IFS', 'SWITCH', 'MAXIFS', 'MINIFS', 'CONCAT', 'IFNA',
    'STDEV.S', 'STDEV.P', 'VAR.S', 'VAR.P', 'COVARIANCE.S', 'COVARIANCE.P',
    'NORM.S.DIST', 'NORM.DIST', 'NORM.S.INV', 'NORM.INV',
    'CHISQ.DIST', 'CHISQ.DIST.RT', 'CHISQ.INV', 'CHISQ.INV.RT', 'CHISQ.TEST',
    'T.DIST', 'T.DIST.2T', 'T.DIST.RT', 'T.INV', 'T.INV.2T', 'T.TEST',
    'F.DIST', 'F.DIST.RT', 'F.INV', 'F.INV.RT', 'F.TEST',
    'RANK.EQ', 'RANK.AVG', 'PERCENTILE.INC', 'PERCENTILE.EXC',
    'QUARTILE.INC', 'QUARTILE.EXC', 'WORKDAY.INTL', 'NETWORKDAYS.INTL',
    'CEILING.MATH', 'FLOOR.MATH', 'FORECAST.LINEAR', 'AGGREGATE',
    'CONFIDENCE.NORM', 'CONFIDENCE.T', 'BETA.DIST', 'BETA.INV', 'GAMMA.DIST', 'GAMMA.INV',
))

RECALCULATE_MACRO = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE script:module PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "module.dtd">
<script:module xmlns:script="http://openoffice.org/2000/script" script:name="Module1" script:language="StarBasic">
    Sub RecalculateAndSave()
      ThisComponent.calculateAll()
      ThisComponent.store()
      ThisComponent.close(True)
    End Sub
</script:module>"""


# 进程管理与 profile 参数放在 excel_lo_runtime，供本脚本与 excel_lo_convert 共用；
# 共用进程启动与清理实现。
_profile_arg = profile_arg
_run_managed_process = run_managed_process


def _profile_is_initialized(profile_dir: Path) -> bool:
    """LibreOffice 自己完成初始化后，宏库登记文件里会列出 Module1。

    只有 Module1.xba、没有这份登记的目录是半成品：宏不会被加载，soffice 会在
    无界面状态下一直等到超时。只看返回码判不出来，所以单独核对。
    """
    script_xlb = profile_dir / PROFILE_MACRO_DIR / "script.xlb"
    try:
        return 'library:name="Module1"' in script_xlb.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):  # 写到一半被杀的截断文件同样算半成品
        return False


def setup_libreoffice_macro(profile_dir: Path, timeout: int) -> Tuple[bool, str]:
    """初始化独立 profile 并安装重算宏；失败时返回可展示原因，不抛裸异常。"""
    ok, reason, _kind = _setup_profile(profile_dir, timeout)
    return ok, reason


def _setup_profile(profile_dir: Path, timeout: int) -> Tuple[bool, str, str]:
    """同 setup_libreoffice_macro，另返回 failure_kind：在出错分支直接定类，不靠事后匹配原因字符串。"""
    init_timeout = max(30, timeout)
    try:
        result = _run_managed_process(
            [
                "soffice",
                _profile_arg(profile_dir),
                "--headless",
                "--norestore",
                "--terminate_after_init",
            ],
            timeout=init_timeout,
            env=get_soffice_env(),
        )
    except subprocess.TimeoutExpired:
        return False, f"LibreOffice profile initialization timed out after {init_timeout}s", FAILURE_TIMEOUT
    except (FileNotFoundError, OSError) as exc:
        return False, f"LibreOffice profile initialization failed: {exc}", FAILURE_START
    except Exception as exc:
        # get_soffice_env() 可能因 shim 准备失败抛 RuntimeError/CalledProcessError；
        # 这里同样要报告执行失败，不能让 traceback 穿出。换 profile 也修不好环境，不重试。
        return False, f"LibreOffice environment setup failed: {exc}", FAILURE_UNKNOWN

    if result.returncode != 0:
        detail = soffice_detail(result.stderr, result.stdout) or f"soffice exited {result.returncode}"
        return False, f"LibreOffice profile initialization failed: {detail}", FAILURE_START
    if not _profile_is_initialized(profile_dir):
        # 不替 LibreOffice 补建目录：补出来的半成品会让后面的重算挂到超时。
        return (False, "LibreOffice profile initialization incomplete: macro library was not registered",
                FAILURE_START)

    macro_file = profile_dir / PROFILE_MACRO_DIR / MACRO_FILENAME
    try:
        macro_file.write_text(RECALCULATE_MACRO, encoding="utf-8")
    except OSError as exc:
        return False, f"LibreOffice macro installation failed: {exc}", FAILURE_MACRO
    return True, "", ""


def _quiet_unlink(path: Path):
    """删除文件，不存在就算了。Python 3.7 的 unlink() 没有 missing_ok 形参。"""
    try:
        path.unlink()
    except OSError:
        pass


class _WorkspaceError(Exception):
    """副本创建失败。独立异常类型，避免把重算阶段的 OSError 误报成「创建副本失败」。"""


@contextlib.contextmanager
def _recalc_workspace(filename: str):
    """把源文件复制成临时副本；重算只作用于副本，原文件全程只读。

    LibreOffice 的 store() 会重写整个工作簿——工作簿默认字体被换成它自己的默认
    字体，列宽账面值随之按新字体的字符宽度基准重算，图案填充与会计式括号负数
    格式也会被改写。取值不该以改动交付物为代价，所以重算跑在副本上。
    副本优先落在原文件同目录：LibreOffice 解析跨工作簿的相对路径外部引用要靠它。
    """
    src = Path(filename).absolute()
    last_error = None
    for parent in (src.parent, Path(tempfile.gettempdir())):
        try:
            fd, name = tempfile.mkstemp(
                dir=str(parent), prefix=f".{src.stem}.recalc-", suffix=src.suffix
            )
        except OSError as exc:  # 原目录只读时退到系统临时目录
            last_error = exc
            continue
        tmp = Path(name)
        os.close(fd)
        try:
            shutil.copyfile(src, tmp)
        except OSError as exc:  # 磁盘满 / 写入受限：同样换下一个候选目录
            last_error = exc
            _quiet_unlink(tmp)
            continue
        try:
            yield tmp
            return
        finally:
            _quiet_unlink(tmp)
            # soffice 被超时杀掉时锁文件不会自己消失
            _quiet_unlink(tmp.parent / f".~lock.{tmp.name}#")
    raise _WorkspaceError(f"cannot create recalculation copy for {src}: {last_error}")


def _run_recalculation(target: Path, timeout: int) -> dict:
    sweep_stale_profiles(PROFILE_PREFIX)
    for attempt in (1, 2):
        with tempfile.TemporaryDirectory(prefix=PROFILE_PREFIX) as directory:
            profile = Path(directory)
            ready, reason, kind = _setup_profile(profile, timeout)
            if ready:
                try:
                    result = _run_managed_process([
                        "soffice", _profile_arg(profile), "--headless", "--norestore",
                        "vnd.sun.star.script:Standard.Module1.RecalculateAndSave?language=Basic&location=application",
                        str(target),
                    ], timeout + 30, get_soffice_env())
                    if result.returncode == 0:
                        return {"status": "recalculated", "attempts": attempt}
                    reason = soffice_detail(result.stderr, result.stdout) or "LibreOffice exited {}".format(result.returncode)
                    kind = (FAILURE_TIMEOUT if result.returncode == 124 else
                            FAILURE_START if any(m in reason for m in LO_START_FAILURE_MARKERS)
                            else FAILURE_UNKNOWN)
                except subprocess.TimeoutExpired:
                    reason, kind = "LibreOffice recalculation timed out", FAILURE_TIMEOUT
                except (FileNotFoundError, OSError) as exc:
                    reason, kind = str(exc), FAILURE_START
                except (RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                    reason, kind = str(exc), FAILURE_UNKNOWN
            if kind != FAILURE_START or attempt == 2:
                return {"status": "failed", "failure_kind": kind, "error": reason, "attempts": attempt}


def _parse_read_ranges(items):
    if items is None:
        return []
    from _excel_ranges import parse_read_ranges
    return parse_read_ranges(items)


def _load_calculated_workbook(output):
    from _excel_ranges import load_range_workbook
    return load_range_workbook(output, data_only=True)


def _read_calculated_ranges(output, selections):
    from _excel_ranges import read_workbook_ranges
    workbook = _load_calculated_workbook(output)
    try:
        return read_workbook_ranges(workbook, selections)
    finally:
        workbook.close()


def _sparse_sheet_errors(workbook, sheet):
    from openpyxl.utils.cell import get_column_letter
    from _excel_ranges import _RangeWorkSheetParser, is_typed_error

    with sheet._get_source() as source:
        parser = _RangeWorkSheetParser(source, getattr(sheet, '_shared_strings', ()),
                                       data_only=getattr(workbook, 'data_only', True), epoch=workbook.epoch,
                                       date_formats=getattr(sheet, '_date_formats', set()),
                                       timedelta_formats=getattr(sheet, '_timedelta_formats', set()))
        for _, cells in parser.parse():
            for cell in cells:
                if is_typed_error(cell['data_type'], cell['value']):
                    yield get_column_letter(cell['column']) + str(cell['row']), cell['value']


def _iter_sheet_errors(workbook, sheet):
    from _excel_ranges import is_typed_error

    read_only = getattr(workbook, 'read_only', False)
    if read_only and hasattr(sheet, '_get_source'):
        yield from _sparse_sheet_errors(workbook, sheet)
        return
    if read_only:
        sheet.reset_dimensions()
    for row in sheet.iter_rows():
        for cell in row:
            if is_typed_error(cell.data_type, cell.value):
                yield cell.coordinate, cell.value


def scan_formula_errors(wb, *, max_errors=50):
    """Count typed Excel error cells, retaining at most max_errors samples."""
    if max_errors < 0:
        raise ValueError('max_errors must be non-negative')
    total, by_sheet, by_error_type = 0, {}, {}
    samples = []
    for sheet in wb.worksheets:
        for coord, error in _iter_sheet_errors(wb, sheet):
            by_error_type[error] = by_error_type.get(error, 0) + 1
            total += 1
            # Prefer one sample per error, then a second and third for diagnostics.
            # Within each priority preserve the earliest cells in scan order.
            rank = min(by_error_type[error], 4)
            if len(samples) < max_errors:
                samples.append((rank, sheet.title, coord, error))
            elif rank < 4 and samples:
                worst = max(item[0] for item in samples)
                if rank < worst:
                    idx = next(i for i in reversed(range(len(samples))) if samples[i][0] == worst)
                    samples.pop(idx)
                    samples.append((rank, sheet.title, coord, error))
    for _, title, coord, error in samples:
        by_sheet.setdefault(title, []).append({'cell': coord, 'error': error})
    out = {'total_error_cells': total, 'by_sheet': by_sheet, 'truncated': total > max_errors}
    if total > 0:
        out['by_error_type'] = dict(sorted(by_error_type.items(), key=lambda kv: (-kv[1], kv[0])))
    return out


def _format_formula_text(text):
    text = text.replace('\r', '\\r').replace('\n', '\\n')
    if len(text) > MAX_FORMULA_SAMPLE_CHARS:
        text = text[:MAX_FORMULA_SAMPLE_CHARS - 1] + '…'
    return text


def _parse_xml_formula_element(f_el, coord, shared_anchors):
    """Parse an OOXML <f> element -> (formula_str, formula_type, formula_ref)."""
    f_type_attr = (f_el.get('t') or '').lower()
    f_ref = f_el.get('ref')
    f_si = f_el.get('si')
    inner = (f_el.text or '').strip()

    if f_type_attr == 'datatable':
        parts = []
        if f_ref:
            parts.append(str(f_ref))
        parts.extend('{}={}'.format(key, f_el.get(key)) for key in ('r1', 'r2') if f_el.get(key))
        return _format_formula_text('DataTable({})'.format(', '.join(parts))), 'data_table', f_ref

    if f_type_attr == 'array':
        if inner:
            raw_f = inner if inner.startswith('=') else '=' + inner
        else:
            raw_f = 'ArrayFormula({})'.format(f_ref) if f_ref else 'ArrayFormula()'
        return _format_formula_text(raw_f), 'array', f_ref

    if f_type_attr == 'shared':
        if f_si is not None and inner:
            shared_anchors[f_si] = (coord, inner)
        if inner:
            raw_f = inner if inner.startswith('=') else '=' + inner
            return _format_formula_text(raw_f), 'normal', None
        if f_si is not None and f_si in shared_anchors and coord:
            anchor_coord, base_text = shared_anchors[f_si]
            base_eq = base_text if base_text.startswith('=') else '=' + base_text
            try:
                from openpyxl.formula.translate import Translator
                translated = Translator(base_eq, origin=anchor_coord).translate_formula(coord)
            except Exception:
                translated = base_eq
            return _format_formula_text(translated), 'normal', None
        return _format_formula_text('SharedFormula(si={})'.format(f_si or '?')), 'shared', None

    raw_f = (inner if inner.startswith('=') else '=' + inner) if inner else '='
    return _format_formula_text(raw_f), 'normal', None


def _split_address(coord):
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string

    column, row = coordinate_from_string(coord)
    return row, column_index_from_string(column)


def _address_column(address):
    from openpyxl.utils.exceptions import CellCoordinatesException

    try:
        return _split_address(address)[1]
    except (CellCoordinatesException, ValueError):
        return 0


def _worksheet_cells(stream, last_needed_row):
    """Yield sparse OOXML cells, including implicitly addressed cells, through the last needed row."""
    from openpyxl.utils.cell import get_column_letter
    from openpyxl.xml.functions import iterparse
    from _excel_ranges import infer_worksheet_row

    events = iterparse(stream, events=('start', 'end'))
    _, root = next(events)
    namespace = root.tag.rpartition('}')[0] + '}' if '}' in root.tag else ''
    row_tag, cell_tag = namespace + 'row', namespace + 'c'
    sheet_data = None
    row = 0
    for event, element in events:
        if element.tag == namespace + 'sheetData':
            if event == 'end':
                break
            sheet_data = element
        elif element.tag == row_tag and sheet_data is not None:
            row_attr = element.get('r', '')
            if event == 'start':
                if row_attr.isdecimal() and int(row_attr) > last_needed_row:
                    break
                continue
            row = int(row_attr) if row_attr.isdecimal() else infer_worksheet_row(element, cell_tag, row + 1)
            if row > last_needed_row:
                break
            column = 0
            last_address = None
            for cell in element.iterfind(cell_tag):
                address = cell.get('r')
                if address:
                    last_address = address.upper()
                    yield last_address, cell, namespace
                else:
                    if last_address:
                        column = _address_column(last_address)
                        last_address = None
                    column += 1
                    yield get_column_letter(column) + str(max(1, row)), cell, namespace
            sheet_data.remove(element)
            if row == last_needed_row:
                break


def _formula_coverage(formula_type, reference):
    from openpyxl.utils.cell import range_boundaries

    if not reference or formula_type not in ('array', 'data_table'):
        return None
    try:
        left, top, right, bottom = range_boundaries(reference)
    except ValueError:
        return None
    if None not in (left, top, right, bottom) and (left < right or top < bottom):
        return top, bottom, left, right
    return None


def _is_formula_anchor(formula):
    kind = formula.get('t', '').lower()
    if kind == 'shared':
        return bool((formula.text or '').strip())
    return kind in ('array', 'datatable') and bool(formula.get('ref'))


def _attribute_sheet_errors(stream, pending, allow_static):
    from _excel_ranges import is_typed_error

    anchors, direct, covered, literals = {}, {}, [], set()
    last_needed_row = max(target[0] for target in pending.values())
    for address, cell, namespace in _worksheet_cells(stream, last_needed_row):
        formula = cell.find(namespace + 'f')
        if formula is None:
            if address in pending and is_typed_error(cell.get('t'), cell.findtext(namespace + 'v')):
                literals.add(address)
            continue
        if address not in pending and not _is_formula_anchor(formula):
            continue
        text, kind, reference = _parse_xml_formula_element(formula, address, anchors)
        if address in pending:
            direct[address] = (address, text, kind)
        bounds = _formula_coverage(kind, reference)
        if bounds:
            covered.append((bounds, (address, text, kind)))

    for address, (row, column, item) in pending.items():
        match = direct.get(address)
        if not match:
            match = next((origin for (top, bottom, left, right), origin in covered
                          if top <= row <= bottom and left <= column <= right), None)
        if match:
            anchor, item['formula'], kind = match
            if kind and kind != 'normal':
                item['formula_type'] = kind
            if anchor != address:
                item['formula_anchor'] = anchor
        elif allow_static and address in literals:
            item['is_static_error'] = True


def _attribute_archive_errors(archive, parts, needed_by_sheet, inspected_sheets):
    for name, targets in needed_by_sheet.items():
        pending = {coord: target for coord, target in targets.items()
                   if 'formula' not in target[2] and not target[2].get('is_static_error')}
        if name not in parts or not pending:
            continue
        with archive.open(parts[name]) as stream:
            _attribute_sheet_errors(stream, pending, name not in inspected_sheets)
        inspected_sheets.add(name)


def _lookup_error_formulas(by_sheet, candidate_paths):
    """Read formula text for sampled error cells in one sparse XML pass per error sheet."""
    from _xlsx_compat import open_checked_xlsx_zip, resolve_ooxml_sheet_parts

    needed_by_sheet = {}
    for sheet_name, items in by_sheet.items():
        targets = {}
        for item in items:
            coord = item['cell'].upper()
            row_num, col_num = _split_address(coord)
            targets[coord] = (row_num, col_num, item)
        if targets:
            needed_by_sheet[sheet_name] = targets
    if not needed_by_sheet:
        return True, None

    last_err = None
    any_candidate_opened = False
    inspected_sheets = set()
    for cand in candidate_paths:
        if not cand:
            continue
        p = Path(cand)
        if not p.is_file() or p.suffix.lower() not in ('.xlsx', '.xlsm'):
            continue
        try:
            with open_checked_xlsx_zip(str(p)) as zf:
                sheet_parts = resolve_ooxml_sheet_parts(zf)
                if not sheet_parts:
                    raise ValueError('workbook has no readable worksheet parts')
                any_candidate_opened = True
                _attribute_archive_errors(zf, sheet_parts, needed_by_sheet, inspected_sheets)

            has_unresolved = any(
                'formula' not in it and not it.get('is_static_error')
                for targets in needed_by_sheet.values()
                for _, _, it in targets.values()
            )
            if not has_unresolved:
                return True, None
        except Exception as exc:
            last_err = str(exc)
    if any_candidate_opened:
        unresolved = [
            '{}!{}'.format(sn, coord)
            for sn, targets in needed_by_sheet.items()
            for coord, (_, _, it) in targets.items()
            if 'formula' not in it and not it.get('is_static_error')
        ]
        if not unresolved:
            return True, None
        return False, 'Could not attribute formula or static value for {} error cell(s): {}'.format(
            len(unresolved), ', '.join(unresolved[:5])
        )
    return False, last_err


def _analyze_name_formula(formula_str):
    """Detect unprefixed modern Excel functions via FUNC tokens and outside-quote full-width punctuation."""
    modern_hits = []
    has_fullwidth = False
    try:
        from openpyxl.formula import Tokenizer
        tok = Tokenizer(formula_str)
        for item in tok.items:
            if item.type == 'FUNC' and item.subtype == 'OPEN':
                name = item.value[:-1].upper() if item.value.endswith('(') else item.value.upper()
                if name in MODERN_EXCEL_FUNCTIONS and name not in modern_hits:
                    modern_hits.append(name)
            elif item.type != 'OPERAND' or item.subtype != 'TEXT':
                val = item.value or ''
                if item.type == 'OPERAND' and item.subtype == 'RANGE':
                    val = re.sub(r"'(?:''|[^'])*'|\[[^\]]*\]", '', val)
                if any(ch in val for ch in FULLWIDTH_FORMULA_CHARS):
                    has_fullwidth = True
        return modern_hits, has_fullwidth
    except Exception:
        stripped = FORMULA_REF_AND_QUOTE_RE.sub(' ', formula_str)
        for m in FORMULA_FUNC_RE.finditer(stripped):
            tok_name = m.group(1).upper()
            if tok_name in MODERN_EXCEL_FUNCTIONS and tok_name not in modern_hits:
                modern_hits.append(tok_name)
        if any(ch in stripped for ch in FULLWIDTH_FORMULA_CHARS):
            has_fullwidth = True
        return modern_hits, has_fullwidth


def _build_error_diagnostics(by_sheet, by_error_type):
    """Build compact, actionable diagnostic entries grouped by error code."""
    samples_by_err = {}
    for sheet_name, items in by_sheet.items():
        for item in items:
            err = item['error']
            samples_by_err.setdefault(err, []).append((sheet_name, item))

    diagnostics = []
    ordered_errors = sorted(by_error_type.items(), key=lambda kv: (-kv[1], kv[0]))
    for err_code, count in ordered_errors[:MAX_DIAGNOSTIC_ENTRIES]:
        entries = samples_by_err.get(err_code) or []
        sample_cells = ['{}!{}'.format(sn, it['cell']) for sn, it in entries[:3]]
        formulas = [it['formula'] for _, it in entries if it.get('formula')]
        all_static = bool(entries) and all(it.get('is_static_error') for _, it in entries)
        diag = {
            'error': err_code,
            'count': count,
            'sample_cells': sample_cells,
        }
        if all_static:
            diag['hint'] = 'Sampled cell(s) hold literal error values (no formula); check if inherited from source data.'
            diagnostics.append(diag)
            continue

        if err_code == '#NAME?':
            modern_hits = []
            has_fullwidth = False
            for f in formulas:
                f_hits, f_fw = _analyze_name_formula(f)
                for tok in f_hits:
                    if tok not in modern_hits:
                        modern_hits.append(tok)
                if f_fw:
                    has_fullwidth = True
            if modern_hits:
                diag['detected_tokens'] = modern_hits[:8]
                diag['hint'] = (
                    'Unprefixed Excel 2010+/365 function(s) {} may evaluate to #NAME? in openpyxl/LibreOffice; '
                    'replace with classic compatible functions (e.g. STDEV/COVAR/NORMSDIST/INDEX+MATCH) '
                    'or use required _xlfn. prefix.'
                ).format(', '.join(modern_hits[:6]))
            elif has_fullwidth:
                diag['hint'] = 'Full-width/Chinese quotes or punctuation detected in formula; replace with ASCII quotes/commas/parentheses.'
            else:
                diag['hint'] = 'Unrecognized function name, misspelled defined name, or unquoted text/sheet name.'
        elif err_code == '#DIV/0!':
            diag['hint'] = 'Zero or blank denominator; fix upstream range/divisor or handle zero-denominator per business rule (do not hide real bugs with IFERROR).'
        elif err_code == '#REF!':
            diag['hint'] = 'Invalid sheet/cell reference; verify sheet name spelling/quoting and referenced row/column bounds.'
        elif err_code == '#VALUE!':
            diag['hint'] = 'Operand type or array mismatch; check text-vs-number inputs, range shapes, or plain-string array formulas needing ArrayFormula.'
        elif err_code == '#N/A':
            diag['hint'] = 'Lookup key not found or array/LINEST output shape mismatch (if prompt or source requires NA()/#N/A, preserve and document instead of masking).'
        elif err_code == '#NUM!':
            diag['hint'] = 'Numeric domain error (e.g. IRR/XIRR non-convergence, negative SQRT/LOG, or overflow); verify input signs and bounds.'
        elif err_code in ('#SPILL!', '#CALC!'):
            diag['hint'] = 'Dynamic array spill blocked or unsupported array calculation; clear obstructing cells or use classic non-spill formulas.'
        elif err_code in ('Err:522', 'Err:523'):
            diag['hint'] = 'Circular reference or iterative calculation failed to converge; break circular dependency (e.g. use beginning balance for interest).'
        elif err_code.startswith('Err:'):
            diag['hint'] = 'LibreOffice formula syntax/operator error ({}); check balanced parentheses, argument separators, and cell references.'.format(err_code)
        else:
            diag['hint'] = 'Inspect formula and referenced inputs at the sampled cells.'
        diagnostics.append(diag)
    return diagnostics


def _add_workbook_errors(result, output, source=None):
    try:
        with contextlib.closing(_load_calculated_workbook(output)) as workbook:
            errors = scan_formula_errors(workbook)
        if errors['total_error_cells'] > 0:
            ok, warn = _lookup_error_formulas(errors['by_sheet'], (source, output))
            if not ok and warn:
                errors['formula_lookup_warning'] = warn
            errors['diagnostics'] = _build_error_diagnostics(
                errors['by_sheet'], errors.get('by_error_type') or {}
            )
        result['workbook_errors'] = errors
    except Exception as exc:
        result['workbook_error_scan_warning'] = str(exc)


def recalculate(filename, output=None, timeout=30, reuse=True, read_ranges=None):
    started = time.monotonic()
    try:
        selections = _parse_read_ranges(read_ranges)
    except (ValueError, ImportError) as exc:
        return _recalculation_receipt(reuse_result(dict(status='invalid_input', error=str(exc), output=None), reason='invalid_request'))
    result = _recalculate(filename, output, timeout, reuse)
    if result.get('status') == 'recalculated':
        result.update(source=str(Path(filename).resolve()), output_role='values_only')
        if 'workbook_errors' not in result and 'workbook_error_scan_warning' not in result:
            _add_workbook_errors(result, result['output'], source=filename)
        if selections:
            read_started = time.monotonic()
            try:
                result['ranges'] = _read_calculated_ranges(result['output'], selections)
                result['read_status'] = 'read'
            except Exception as exc:
                result.update(read_status='failed', read_error=str(exc))
            result['values_read_ms'] = round((time.monotonic() - read_started) * 1000, 3)
    result['elapsed_ms'] = round((time.monotonic() - started) * 1000, 3)
    return _recalculation_receipt(result)


def _recalculation_receipt(result):
    receipt = dict(result)
    if receipt['status'] == 'recalculated':
        if receipt.get('read_status') == 'failed':
            receipt.update(exit_code=5, retry_without_change=False,
                           action='重算已完成，但指定范围读取失败。保留并读取回执output副本，不重复重算；只恢复需要的读取，源文件未修改。')
        else:
            receipt.update(
                exit_code=0,
                action=(
                    '直接复用ranges中的计算值；缺少其他必需值时只读output副本，不重复重算。'
                    'output仅供取值，后续编辑仍使用source；交付载体由调用方按任务类型和用户授权决定。'
                    '重算不新增上传授权或导入步骤，已完成导入时继续操作现有在线对象；纯版式微调无需重跑重算。'
                ),
            )
    elif receipt['status'] == 'skipped_no_libreoffice':
        receipt.update(exit_code=4, output=None, retry_without_change=False,
                       action='本机缺少LibreOffice，本次重算未执行；不下载或安装引擎。'
                              '可选预览跳过，不另建HTML镜像或浏览器截图链路。'
                              + MISSING_LIBREOFFICE_GUIDANCE +
                              '保存、导入和交付仍按原契约执行，不反复重跑、不用缓存冒充新结果。')
    elif receipt.get('failure_kind') == FAILURE_TIMEOUT:
        receipt.update(exit_code=3, output=None, retry_without_change=False,
                       action='本次重算超时，源文件未修改；停止依赖该计算值的步骤并说明未完成。'
                              '不因换输出路径、删缓存或加长超时重复重算；输入或相关运行条件实际变化后才恢复。'
                              '保留本轮文件，未依赖这些值的操作按原契约继续。')
    else:
        receipt.update(exit_code=3, output=None, retry_without_change=False,
                       action='重算未完成，源文件未修改。按返回原因处理；输入、参数或相关环境未修正时不重跑，保留本轮已完成文件。')
    return receipt


def _recalculate(filename, output, timeout, reuse):
    managed = output is None
    if managed:
        source = Path(filename).resolve()
        directory = source.parent / '.sheet-calculated'
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            return reuse_result({'status': 'invalid_input', 'error': 'managed output directory must be a real directory; use a new --output path'}, reason='unsafe_output')
        output = directory / source.name
    source, destination = Path(filename).resolve(), Path(output).resolve()
    if timeout <= 0 or not source.is_file():
        return reuse_result({"status": "invalid_input", "error": "input must exist and timeout must be positive"}, reason="invalid_request")
    engine = shutil.which("soffice")
    reason = 'disabled' if not reuse else 'engine_unavailable' if engine is None else 'invalid_request'
    cache = (OutputReuse(source, destination, {"operation": "recalculate"}, engine, managed=managed)
             if reuse and engine and source != destination else None)
    if managed:
        destination = cache.output if cache and cache.key else destination.with_name(uuid.uuid4().hex + source.suffix)
        if cache is not None:
            cache.retarget(destination)
    replacement_prefix = ''
    if cache is not None:
        cached = cache.lookup()
        if cached is not None:
            return cached
        if managed and cache.key is not None:
            replacement_prefix = destination.stem + '-'
            initial_miss_reason = cache.reason
            try:
                for candidate in destination.parent.glob(replacement_prefix + '*' + source.suffix):
                    cache.retarget(candidate)
                    cached = cache.lookup()
                    if cached is not None:
                        return cached
            except OSError:
                pass  # Reuse is optional even when the directory cannot be listed.
            cache.retarget(destination)
            cache.reason = initial_miss_reason
    if managed and (destination.exists() or destination.is_symlink()):
        destination = destination.with_name(replacement_prefix + uuid.uuid4().hex + source.suffix)
        if cache is not None:
            cache.retarget(destination)
    if source == destination or destination.exists():
        return reuse_result({"status": "invalid_input", "error": "output must be new and distinct from source unless an unchanged output receipt matches; choose a new --output path, do not delete or overwrite the existing file"}, cache, reason)
    if destination.suffix.lower() != source.suffix.lower():
        return reuse_result({"status": "invalid_input", "error": "output must have the same extension as source"}, reason="invalid_request")
    if engine is None:
        return reuse_result({"status": "skipped_no_libreoffice", "output": None}, reason=reason)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with _recalc_workspace(str(source)) as target:
            engine_started = time.monotonic()
            result = reuse_result(_run_recalculation(target, timeout), cache, reason)
            result['engine_elapsed_ms'] = round((time.monotonic() - engine_started) * 1000, 3)
            if result["status"] != "recalculated":
                result["output"] = None
                return result
            produced_hash = digest_file(target) if cache is not None and cache.key is not None else None
            try:
                publish_new_output(target, destination)
            except OSError as exc:
                return reuse_result({"status": "failed", "error": str(exc), "output": None}, cache, reason)
            result["output"] = str(destination)
            if target.parent != source.parent:
                result["warning"] = "Temporary copy is outside source directory; relative workbook links may not resolve."
            if cache is not None:
                _add_workbook_errors(result, target, source=source)
                # A failed scan can be retried on the next call.
                receipt_result = {k: v for k, v in result.items() if k != 'workbook_error_scan_warning'}
                cache.remember(receipt_result, produced_hash)
            return result
    except (OSError, RuntimeError, _WorkspaceError) as exc:
        return reuse_result({"status": "failed", "error": str(exc), "output": None}, cache, reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--output", help="Explicit new values-only copy; omit to manage reusable copies beside the source")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--read-range", action="append", dest="read_ranges",
                        help=("Return needed values from the calculated copy in this response: 'Sheet!A1:B2'; "
                              "repeat up to 16 ranges / 1000 cells"))
    reuse_options = parser.add_mutually_exclusive_group()
    reuse_options.add_argument("--reuse", dest="reuse", action="store_true",
                               help=("Default: reuse only a matching unchanged receipt; "
                                     "first calls and changed inputs recalculate automatically."))
    reuse_options.add_argument("--fresh", dest="reuse", action="store_false",
                               help=("Explicitly bypass reuse, e.g. to diagnose a prior receipt; "
                                     "not needed for first calls or changed inputs. --output is optional; "
                                     "if supplied, it must be new and distinct from source."))
    parser.set_defaults(reuse=True)
    args = parser.parse_args()
    result = recalculate(args.file, args.output, args.timeout, reuse=args.reuse, read_ranges=args.read_ranges)
    result = _recalculation_receipt(result)
    if result["status"] == "skipped_no_libreoffice":
        print("本机缺少 LibreOffice，本次公式重算未执行，源文件未修改。\n"
              "不下载或安装引擎；可选预览直接跳过，不另建 HTML 镜像或浏览器截图链路。\n"
              "缺少 LibreOffice 只限制本地重算与格式转换，保存、导入和交付仍按原契约执行。\n"
              f"{MISSING_LIBREOFFICE_GUIDANCE}"
              "不把未重算的缓存值当作新结果，也不得声称已完成重算。\n"
              "不反复重跑，不因缺少引擎改用 HTML / 图片替代表格交付。禁止使用其他引擎进行视觉校验。", file=sys.stderr, flush=True)
    elif result['exit_code']:
        print(result['action'], file=sys.stderr, flush=True)
    print(dumps_stdout_json(result), flush=True)
    return result['exit_code']


if __name__ == "__main__":
    raise SystemExit(main())
