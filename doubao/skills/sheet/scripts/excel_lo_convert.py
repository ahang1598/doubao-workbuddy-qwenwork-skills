#!/usr/bin/env python3
"""用独立 LibreOffice profile 转换文件格式（xlsx → pdf / png / xlsx / csv 等）。

直接写 `soffice --convert-to` 会落到共享的默认 profile：一次被杀或初始化中断留下的
锁与半成品目录，会让之后每次启动都失败。本脚本每次新建临时 profile，转换结束即删，
超时回收整棵进程树，调用方无需 pkill。

目标格式须由当前 LibreOffice 支持；缺少导出过滤器时返回不可用，不反复尝试。
png 只渲染一个子表的第一页，csv 只导出一个子表：默认第一个可见子表。`--sheet` 指定别的子表
（仅 .xlsx / .xlsm 输入），脚本在临时副本里隐藏其余子表再转换，原文件不动，产物名带上子表名
（<原名>__<子表名>.<格式>；子表名含文件名非法字符时替换为 _ 并追加原名哈希前 6 位），逐个
子表转换不会互相覆盖，同一子表重导出名字不变。要看全貌用 pdf。
png --sheet 在临时副本中清除非目标子表的打印定义，再由 LibreOffice 直接导出 PNG。

用法：
  python3 excel_lo_convert.py <输入文件> <目标格式> [--outdir 目录] [--timeout 秒] [--sheet 子表名]
  python3 excel_lo_convert.py report.xlsx pdf --outdir ./preview
  python3 excel_lo_convert.py report.xlsx png --sheet 图表 --outdir ./preview
  python3 excel_lo_convert.py report.xlsx csv --sheet 明细 --outdir ./out

stdout 输出一行 JSON。退出码：
  0 = 成功，output 为产物路径；
  3 = 转换失败（invalid_input / lo_start_failed / timeout / convert_failed），stderr 给处置；
  4 = 引擎或目标格式不可用（skipped_no_libreoffice / skipped_unsupported_format）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from pathlib import Path
from typing import List, Optional
from xml.parsers import expat
from _xml_bytes import PatchXml
from _lo_reuse import (OutputReuse, digest_file, dumps_stdout_json, output_file,
                       publish_new_output, publish_output, reuse_result)

# 只依赖 LibreOffice 运行时模块，不依赖 openpyxl：转换本身用不到它。
from excel_lo_runtime import (
    LO_START_FAILURE_MARKERS,
    get_soffice_env,
    profile_arg,
    run_managed_process,
    soffice_detail,
    sweep_stale_profiles,
)

PROFILE_PREFIX = "excel-lo-convert-"
SHEET_COPY_PREFIX = "excel-lo-sheet-"

SHEET_FORMATS = ("png", "csv")
WORKBOOK_PART = "xl/workbook.xml"
UNAVAILABLE_STATUSES = ("skipped_no_libreoffice", "skipped_unsupported_format")
MISSING_EXPORT_FILTER = re.compile(r"^Error: no export filter(?:\s*$| for [^\r\n]+ found, aborting\.)",
                                   re.MULTILINE | re.IGNORECASE)
MARKUP_COMPATIBILITY_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006}"

# XML parser 定位真实元素，按原始字节补丁；属性值里的 '>' 不结束标签。
_ATTRS = r"""(?:"[^"]*"|'[^']*'|[^>"'])*"""
_OPEN_TAG_RE = re.compile((r"<" + _ATTRS + r">").encode("ascii"))
_CLOSE_TAG_RE = re.compile(rb"</[^>]+>")
_XML_ATTR_RE = re.compile(r"""\s+([^\s=/>]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
# 产物文件名里不能出现的字符
_UNSAFE_NAME_RE = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def _workbook_elements(workbook_xml: str):
    """按命名空间和层级识别元素，支持任意合法 XML 前缀并保留原始字节。"""
    raw = workbook_xml.encode("utf-8")
    parser = expat.ParserCreate(namespace_separator="}")
    elements = {name: [] for name in ("workbook", "sheets", "sheet", "bookViews", "workbookView", "definedName")}
    stack = []
    ns = ""
    defined_name = None

    def start(name, attrs):
        nonlocal ns, defined_name
        if not stack:
            uri, _, local = name.rpartition("}")
            if local != "workbook" or uri not in (
                    "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
                    "http://purl.oclc.org/ooxml/spreadsheetml/main"):
                raise ValueError("workbook.xml has an unsupported root namespace")
            ns = uri + "}"
        local = name[len(ns):] if name.startswith(ns) else ""
        parents = {"workbook": [], "sheets": [ns + "workbook"], "bookViews": [ns + "workbook"],
                   "sheet": [ns + "workbook", ns + "sheets"],
                   "workbookView": [ns + "workbook", ns + "bookViews"],
                   "definedName": [ns + "workbook", ns + "definedNames"]}
        element_parents = stack
        if local == "definedName":
            element_parents = []
            index = 0
            while index < len(stack):
                if (stack[index] == MARKUP_COMPATIBILITY_NS + "AlternateContent"
                        and index + 1 < len(stack)
                        and stack[index + 1] in (MARKUP_COMPATIBILITY_NS + "Choice",
                                                 MARKUP_COMPATIBILITY_NS + "Fallback")):
                    index += 2
                else:
                    element_parents.append(stack[index])
                    index += 1
        if local in parents and element_parents == parents[local]:
            begin = parser.CurrentByteIndex
            match = _OPEN_TAG_RE.match(raw, begin)
            if match is None:
                raise ValueError("cannot locate workbook element opening tag")
            element = {"start": begin, "end": match.end(),
                       "tag": match.group().decode("utf-8"), "attrs": attrs}
            elements[local].append(element)
            if local == "definedName":
                defined_name = (element, len(stack))
        stack.append(name)

    def end(name):
        nonlocal defined_name
        stack.pop()
        if defined_name is not None and name == ns + "definedName" and len(stack) == defined_name[1]:
            element = defined_name[0]
            if not element["tag"].endswith("/>"):
                match = _CLOSE_TAG_RE.match(raw, parser.CurrentByteIndex)
                if match is None:
                    raise ValueError("cannot locate definedName closing tag")
                element["end"] = match.end()
            defined_name = None

    def reject_doctype(*_args):
        raise ValueError("workbook.xml must not contain a DTD")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject_doctype
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as exc:
        raise ValueError("invalid workbook.xml: {}".format(exc)) from exc
    return raw, elements


def _without_attrs(tag: str, names) -> str:
    return _XML_ATTR_RE.sub(lambda m: "" if m.group(1) in names else m.group(0), tag)


def _sheet_names(workbook_xml: str) -> List[str]:
    _raw, elements = _workbook_elements(workbook_xml)
    return [element["attrs"].get("name", "") for element in elements["sheet"]]


def _sheet_index(workbook_xml: str, sheet: str) -> int:
    """子表在工作簿里的位置（0 起，含隐藏子表）；找不到时抛 ValueError。"""
    names = _sheet_names(workbook_xml)
    if sheet not in names:
        raise ValueError(f"sheet not found: {sheet}; available: {', '.join(names)}")
    return names.index(sheet)


def _show_only_sheet(workbook_xml: str, sheet: str) -> str:
    """只显示目标子表，并清除会让 Calc 优先渲染隐藏表的打印定义。"""
    raw, elements = _workbook_elements(workbook_xml)
    names = [element["attrs"].get("name", "") for element in elements["sheet"]]
    if sheet not in names:
        raise ValueError(f"sheet not found: {sheet}; available: {', '.join(names)}")
    target = names.index(sheet)

    def set_state(tag: str, state: str) -> str:
        tag = _without_attrs(tag, {"state"})
        if state == "visible":
            return tag
        end = -2 if tag.endswith("/>") else -1
        return f'{tag[:end].rstrip()} state="{state}"{tag[end:]}'

    replacements = []
    for i, element in enumerate(elements["sheet"]):
        tag = element["tag"]
        if i == target:
            updated = set_state(tag, "visible")
        elif element["attrs"].get("state") == "veryHidden":
            updated = tag
        else:
            updated = set_state(tag, "hidden")
        replacements.append((element["start"], element["end"], updated))

    if elements["workbookView"]:
        view = elements["workbookView"][0]
        tag = _without_attrs(view["tag"], {"activeTab", "firstSheet"})
        end = -2 if tag.endswith("/>") else -1
        updated = f'{tag[:end].rstrip()} activeTab="{target}" firstSheet="{target}"{tag[end:]}'
        replacements.append((view["start"], view["end"], updated))
    else:
        # 补建视图使用其父节点的前缀，不能依赖只在 sheets 上声明的命名空间。
        parent = (elements["bookViews"] or elements["workbook"])[0]
        qualified = re.match(r"<([^\s/>]+)", parent["tag"]).group(1)
        prefix = qualified.rsplit(":", 1)[0] + ":" if ":" in qualified else ""
        view = f'<{prefix}workbookView activeTab="{target}" firstSheet="{target}"/>'
        if elements["bookViews"]:
            if parent["tag"].endswith("/>"):
                updated = parent["tag"][:-2] + ">" + view + f"</{qualified}>"
                replacements.append((parent["start"], parent["end"], updated))
            else:
                replacements.append((parent["end"], parent["end"], view))
        else:
            at = elements["sheets"][0]["start"]
            replacements.append((at, at, f'<{prefix}bookViews>{view}</{prefix}bookViews>'))
    for element in elements["definedName"]:
        attrs = element["attrs"]
        if attrs.get("name", "").lower() in ("_xlnm.print_area", "_xlnm.print_titles"):
            sheet_id = attrs.get("localSheetId", "").strip()
            if re.fullmatch(r"[+-]?[0-9]+", sheet_id) is None or int(sheet_id) != target:
                replacements.append((element["start"], element["end"], ""))
    for begin, end, text in sorted(replacements, reverse=True):
        raw = raw[:begin] + text.encode("utf-8") + raw[end:]
    return raw.decode("utf-8")


def _first_visible_index(workbook_xml: str) -> int:
    _raw, elements = _workbook_elements(workbook_xml)
    for i, element in enumerate(elements["sheet"]):
        if element["attrs"].get("state", "visible") in ("", "visible"):
            return i
    return 0


def _read_workbook_xml(src: Path) -> str:
    with zipfile.ZipFile(src) as zin:
        if WORKBOOK_PART not in zin.namelist():
            raise ValueError(f"{WORKBOOK_PART} not found in the package")
        return PatchXml(zin.read(WORKBOOK_PART)).utf8.decode("utf-8")


def _single_sheet_copy(src: Path, sheet: str, workdir: Path) -> Path:
    """在 workdir 里写一份只打印目标子表的副本，保留跨表引用。"""
    copy = workdir / src.name
    rewritten = False
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(copy, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == WORKBOOK_PART:
                xml = PatchXml(data)
                patched = _show_only_sheet(xml.utf8.decode("utf-8"), sheet).encode("utf-8")
                data = xml.restore(patched)
                rewritten = True
            zout.writestr(info, data)
    if not rewritten:
        raise ValueError(f"{WORKBOOK_PART} not found in the package")
    return copy


# 与 `--convert-to csv` 默认输出一致（逗号分隔、双引号、UTF-8、存原始值），末位是子表序号（1 起）。
# csv 导出不看子表是否隐藏、哪张活动，只认这个序号。
_CSV_SHEET_FILTER = "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,false,false,false,{index}"

_PREPARE_ERRORS = (ValueError, KeyError, OSError, RuntimeError, UnicodeDecodeError,
                   EOFError, zlib.error, zipfile.BadZipFile, NotImplementedError)


def _sheet_file_part(sheet: str) -> str:
    """子表名在产物文件名里的写法：能直接当文件名的原样用；清洗过的追加原名哈希前 6 位。

    只由子表名本身决定——重导出、调子表顺序、增删其他子表，名字都不变。
    """
    safe = _UNSAFE_NAME_RE.sub("_", sheet).strip() or "sheet"
    if safe == sheet:
        return safe
    return f"{safe}_{hashlib.md5(sheet.encode('utf-8')).hexdigest()[:6]}"


def _file_part_clash(sheet: str, names: List[str]) -> Optional[str]:
    """与本子表产物名相同的其他子表（文件系统按不分大小写计）；没有返回 None。"""
    part = _sheet_file_part(sheet).casefold()
    return next((n for n in names if n != sheet and _sheet_file_part(n).casefold() == part), None)


def _convert_sheet(src: Path, fmt: str, outdir: Path, timeout: int, sheet: str,
                   final_name: Optional[str] = None) -> dict:
    """只转一个子表；产物名为 <原名>__<子表名>.<格式>（见 _sheet_file_part），
    与其他子表的产物名撞上时报 invalid_input，不静默覆盖。"""
    ext = fmt.split(":", 1)[0].lower()
    if ext not in SHEET_FORMATS:
        return {"status": "invalid_input", "error": "--sheet only applies to png / csv"}
    if ":" in fmt:
        return {"status": "invalid_input", "error": "--sheet cannot be combined with a custom filter in the format"}
    if src.suffix.lower() not in (".xlsx", ".xlsm"):
        return {"status": "invalid_input", "error": "--sheet only supports .xlsx / .xlsm input"}
    try:
        workdir = Path(tempfile.mkdtemp(prefix=SHEET_COPY_PREFIX))
    except OSError as exc:
        return {"status": "lo_start_failed", "error": f"cannot create working directory: {exc}"}
    try:
        try:
            workbook_xml = _read_workbook_xml(src)
            index = _sheet_index(workbook_xml, sheet)
            if final_name is None:
                clash = _file_part_clash(sheet, _sheet_names(workbook_xml))
                if clash is not None:
                    return {"status": "invalid_input",
                            "error": f"sheets {sheet!r} and {clash!r} map to the same output name "
                                     f"{_sheet_file_part(sheet)!r}; rename one of them before exporting"}
                final_name = f"{src.stem}__{_sheet_file_part(sheet)}.{ext}"
            final = outdir / final_name
            # 目标是目录（含指向目录的符号链接）时 shutil.move 会把产物移进去，output 就指错了
            if final.is_dir():
                return {"status": "invalid_input",
                        "error": f"output path {final} is a directory; choose another --outdir"}
            if ext == "csv":
                source, run_fmt = src, _CSV_SHEET_FILTER.format(index=index + 1)
            else:
                source, run_fmt = _single_sheet_copy(src, sheet, workdir), fmt
        except _PREPARE_ERRORS as exc:
            return {"status": "invalid_input", "error": f"cannot select sheet: {exc}"}
        staging = workdir / "out"
        result = _run_convert(source, run_fmt, staging, timeout, locate=lambda: _single_output(staging, ext))
        if result.get("status") != "success":
            return result
        try:
            outdir.mkdir(parents=True, exist_ok=True)
            if final.resolve() == src.resolve() or (final.exists() and final.samefile(src)):
                return {"status": "invalid_input", "error": "output would overwrite the input; choose another --outdir"}
            _publish_conversion_output(Path(result['output']), final)
        except OSError as exc:
            return {"status": "convert_failed", "error": f"cannot write output: {exc}"}
        result["output"] = str(final)
        result["sheet"] = sheet
        return result
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _single_output(staging: Path, ext: str) -> Optional[Path]:
    found = [p for p in staging.glob(f"*.{ext}") if p.is_file()] if staging.is_dir() else []
    return found[0] if len(found) == 1 else None


def _publish_conversion_output(source, destination):
    with output_file(destination) as (stream, directory):
        with source.open('rb') as data:
            shutil.copyfileobj(data, stream)
        publish_output(stream, directory, destination, overwrite=True)


def convert(src: Path, fmt: str, outdir: Path, timeout: int, sheet: Optional[str] = None,
            reuse: bool = False) -> dict:
    started = time.monotonic()
    result = _convert_with_reuse(src, fmt, outdir, timeout, sheet, reuse)
    result['elapsed_ms'] = round((time.monotonic() - started) * 1000, 3)
    return _conversion_receipt(result, src, fmt, sheet)


_REUSE_OUTPUT_ERROR = ('output must be new unless an unchanged output receipt matches; '
                       'choose another --outdir, do not delete or overwrite the existing file')


def _convert_with_reuse(src, fmt, outdir, timeout, sheet, reuse):
    """Optionally reuse the exact prior output; ordinary conversion keeps its contract."""
    engine = shutil.which("soffice")
    cache = None
    reason = 'disabled' if not reuse else 'engine_unavailable' if engine is None else 'unsupported_request'
    if timeout <= 0:
        return reuse_result({"status": "invalid_input", "error": "timeout must be positive"}, reason='invalid_request')
    if reuse and engine and fmt in ("pdf", "png"):
        reason = 'render_dependencies_untracked'
    if reuse and engine and fmt in ("csv", "xlsx") and (sheet is None or fmt in SHEET_FORMATS):
        name = src.stem + ("__" + _sheet_file_part(sheet) if sheet is not None else "") + "." + fmt
        destination = outdir / name
        try:
            destination = destination.parent.resolve() / destination.name
            if destination.resolve() != src.resolve() and not (destination.exists() and destination.samefile(src)):
                cache = OutputReuse(src, destination, {"operation": "convert", "format": fmt, "sheet": sheet}, engine)
                cached = cache.lookup()
                if cached is not None:
                    return cached
                if destination.exists() or destination.is_symlink():
                    return reuse_result({'status': 'invalid_input', 'error': _REUSE_OUTPUT_ERROR}, cache)
        except OSError as exc:
            return reuse_result({'status': 'invalid_input', 'error': 'cannot access output: {}'.format(exc)}, cache, reason)
    if cache is not None:
        try:
            with tempfile.TemporaryDirectory(prefix=PROFILE_PREFIX + "output-") as directory:
                engine_started = time.monotonic()
                result = reuse_result(_convert(src, fmt, Path(directory), timeout, sheet), cache)
                result['engine_elapsed_ms'] = round((time.monotonic() - engine_started) * 1000, 3)
                if result.get('status') == 'success':
                    produced = Path(result['output'])
                    produced_hash = digest_file(produced) if cache.key is not None else None
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        publish_new_output(produced, destination)
                    except FileExistsError:
                        return reuse_result({'status': 'invalid_input', 'error': _REUSE_OUTPUT_ERROR}, cache)
                    result['output'] = str(destination)
                    cache.remember(result, produced_hash)
                return result
        except (OSError, ValueError) as exc:
            return reuse_result({'status':'convert_failed', 'error':'cannot publish conversion output: {}'.format(exc)}, cache)
    engine_started = time.monotonic()
    result = _convert(src, fmt, outdir, timeout, sheet)
    result['engine_elapsed_ms'] = round((time.monotonic() - engine_started) * 1000, 3)
    return reuse_result(result, cache, reason)


def _convert(src: Path, fmt: str, outdir: Path, timeout: int, sheet: Optional[str] = None) -> dict:
    """使用隔离 profile 转换文件，并返回结构化执行结果。"""
    if shutil.which("soffice") is None:
        return {"status": "skipped_no_libreoffice", "error": "soffice not found"}
    try:
        if not src.is_file():
            return {"status": "invalid_input", "error": f"input not found: {src}"}
    except OSError as exc:
        return {"status": "invalid_input", "error": f"cannot access input {src}: {exc}"}
    if sheet is not None:
        return _convert_sheet(src, fmt, outdir, timeout, sheet)
    if fmt.lower() == "csv" and src.suffix.lower() in (".xlsx", ".xlsm"):
        # LO 默认导出第 1 个子表，即使它是隐藏的；改成导出第一个可见子表，与 png 一致
        try:
            xml = _read_workbook_xml(src)
            index = _first_visible_index(xml)
        except _PREPARE_ERRORS:
            index = 0   # 读不了结构就交给 soffice 按默认处理，失败由它报
        if index > 0:
            result = _convert_sheet(src, "csv", outdir, timeout, _sheet_names(xml)[index],
                                    final_name=f"{src.stem}.csv")
            result.pop("sheet", None)
            return result
    try:
        outdir.mkdir(parents=True, exist_ok=True)
        expected = outdir / f"{src.stem}.{fmt.split(':', 1)[0]}"
        # 路径文本不同也可能指向同一文件（大小写不敏感文件系统或硬链接）。
        if expected.resolve() == src.resolve() or (expected.exists() and expected.samefile(src)):
            return {"status": "invalid_input", "error": "output would overwrite the input; choose another --outdir"}
        if expected.is_dir():
            return {"status": "invalid_input", "error": f"output path {expected} is a directory; choose another --outdir"}
    except (FileExistsError, NotADirectoryError) as exc:
        return {"status": "invalid_input", "error": f"invalid output directory {outdir}: {exc}"}
    except OSError as exc:
        return {"status": "convert_failed", "error": f"cannot prepare output directory {outdir}: {exc}"}
    if fmt.split(':', 1)[0].lower() not in ('pdf', 'png', 'csv', 'xlsx'):
        try:
            expected.unlink()
        except FileNotFoundError:
            pass
        except OSError as exc:
            return {"status": "convert_failed", "error": f"cannot remove previous output {expected}: {exc}"}
        return _run_convert(src, fmt, outdir, timeout, locate=lambda: expected if expected.is_file() else None)
    try:
        with tempfile.TemporaryDirectory(prefix=PROFILE_PREFIX + 'output-', dir=str(outdir)) as directory:
            staging = Path(directory)
            produced = staging / expected.name
            result = _run_convert(src, fmt, staging, timeout,
                                  locate=lambda: produced if produced.is_file() else None)
            if result.get('status') != 'success':
                return result
            _publish_conversion_output(produced, expected)
            result['output'] = str(expected)
            return result
    except OSError as exc:
        return {"status": "convert_failed", "error": f"cannot publish conversion output {expected}: {exc}"}


def _run_convert(src: Path, fmt: str, outdir: Path, timeout: int, locate) -> dict:
    """跑 soffice --convert-to；locate() 返回产物路径或 None。启动失败换新 profile 重试一次。"""
    try:
        outdir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {"status": "convert_failed", "error": f"cannot prepare output directory {outdir}: {exc}"}
    sweep_stale_profiles(PROFILE_PREFIX)
    sweep_stale_profiles(SHEET_COPY_PREFIX)
    last = {}
    for attempt in (1, 2):
        try:
            profile = Path(tempfile.mkdtemp(prefix=PROFILE_PREFIX))
        except OSError as exc:
            return {"status": "lo_start_failed", "error": f"cannot create LibreOffice profile: {exc}"}
        try:
            cmd = ["soffice", profile_arg(profile), "--headless", "--norestore",
                   "--convert-to", fmt, "--outdir", str(outdir), str(src)]
            try:
                proc = run_managed_process(cmd, timeout, get_soffice_env())
            except subprocess.TimeoutExpired:
                return {"status": "timeout", "error": f"conversion timed out after {timeout}s", "attempts": attempt}
            except (FileNotFoundError, OSError) as exc:
                return {"status": "lo_start_failed", "error": str(exc), "attempts": attempt}
            except (RuntimeError, subprocess.SubprocessError, ValueError) as exc:
                # shim 准备失败等环境问题，换 profile 修不好
                return {"status": "convert_failed", "error": f"LibreOffice environment setup failed: {exc}"}
            detail = soffice_detail(proc.stderr, proc.stdout)
            output = locate()
            if proc.returncode == 0 and output is not None:
                return {"status": "success", "output": str(output), "attempts": attempt}
            start_failed = any(m in detail for m in LO_START_FAILURE_MARKERS)
            if not start_failed and output is None and MISSING_EXPORT_FILTER.search(detail):
                return {"status": "skipped_unsupported_format", "format": fmt.split(":", 1)[0].lower(),
                        "reason": "missing_export_filter", "error": detail[-800:],
                        "output": None, "attempts": attempt}
            last = {"status": "lo_start_failed" if start_failed else "convert_failed",
                    "error": detail[-800:] or f"soffice exited {proc.returncode} without output",
                    "attempts": attempt}
            if not start_failed:
                return last
        finally:
            shutil.rmtree(profile, ignore_errors=True)
    return last


HINTS = {
    "lo_start_failed": ("LibreOffice 启动未完成；脚本已按报错处理启动重试，调用方不再循环启动。"
                        "按 error 修复具体环境问题后再恢复当前操作；保留源文件与已完成成果，"
                        "不要 pkill soffice 或删 ~/.config/libreoffice。"),
    "timeout": ("本次转换已超时并结束，停止当前转换分支；可选预览直接跳过，"
                "用户要求的格式或预览说明未完成，其余保存、导入和交付继续。"
                "仅改变目录、文件名、profile或加长超时不构成恢复依据；"
                "输入或相关运行条件有实际变化时才恢复，不删源文件、已有成果或全局清进程。"),
    "convert_failed": ("本次转换失败，按 error 处理具体原因；未修正输入、参数或相关环境时不重跑。"
                       "可选预览跳过，保留源文件及已完成成果；用户要求的格式未生成时如实说明。"),
    "invalid_input": "检查输入路径、--outdir 与 --sheet（子表名要与工作簿里的完全一致）。",
    "skipped_unsupported_format": ("当前 LibreOffice 不支持本次转换所需的导出格式，未生成产物，不反复重跑。"
                                   "可选预览跳过，不下载或安装引擎，不另建 HTML 镜像或浏览器截图链路；"
                                   "用户明确要求的格式或预览未完成时，使用已有可用能力，否则说明该项未完成。"
                                   "保存、导入和交付仍按原契约执行。"),
    "skipped_no_libreoffice": ("本机缺少 LibreOffice，本次格式转换未执行，不反复重跑。\n"
                               "不下载或安装引擎；若只是自行增加的可选预览，跳过该分支，"
                               "不另建 HTML 镜像或浏览器截图链路；已知具体异常仍按受影响范围处理。\n"
                               "缺少 LibreOffice 只限制本地重算与格式转换，保存、导入和交付仍按原契约执行。\n"
                               "若因缺少 LibreOffice 未能生成用户要求的目标格式文件或预览，说明该项未完成，禁止使用其他工具补做该项转换或预览。后续步骤依赖转换或重算结果时，不得把未执行当成功。"
                               "依赖本地重算的部分直接说明未完成。禁止使用其他引擎进行计算校验。"
                               "不因缺少引擎改用 HTML / 图片替代表格交付。禁止使用其他引擎进行视觉校验。"
                               "严禁改用 Excel App、Excel COM / win32com / pywin32 / xlwings / "
                               "New-Object -ComObject Excel.Application、WPS、Numbers / AppleScript、"
                               "Python 公式计算库（formulas/xlcalculator/pycel）等替代转换或校验。"),
}


def _conversion_receipt(result, source, output_format, sheet):
    receipt = dict(result, source=str(source), requested_format=output_format, requested_sheet=sheet)
    if receipt['status'] == 'success':
        receipt.update(exit_code=0, action='转换已完成，直接使用output路径；不为读取同一产物再次转换。')
    else:
        receipt.update(output=None, exit_code=4 if receipt['status'] in UNAVAILABLE_STATUSES else 3,
                       retry_without_change=False, action=HINTS.get(receipt['status'], '保留源文件并处理返回错误，不原样重跑。'))
    return receipt


def main() -> None:
    """解析命令行参数，执行转换并映射退出码。"""
    ap = argparse.ArgumentParser(description="用独立 LibreOffice profile 转换文件格式")
    ap.add_argument("input")
    ap.add_argument("format", help="soffice --convert-to 的目标格式，如 pdf / png / xlsx / csv；须由当前引擎支持")
    ap.add_argument("--outdir", default=".", help="输出目录，默认当前目录")
    ap.add_argument("--timeout", type=int, default=120, help="单次转换超时秒数，默认 120")
    ap.add_argument("--sheet", help="仅 png / csv：要转换的子表名，默认第一个可见子表")
    ap.add_argument("--reuse", action="store_true", help="仅复用未变化的 xlsx 输入转 CSV/XLSX 的结果，已有输出不匹配回执时换新 --outdir；PDF/PNG 始终重新渲染")
    args = ap.parse_args()

    result = convert(Path(args.input).absolute(), args.format, Path(args.outdir).absolute(), args.timeout,
                     sheet=args.sheet, reuse=args.reuse)
    result = _conversion_receipt(result, Path(args.input).absolute(), args.format, args.sheet)
    if result['exit_code']:
        print(f"[convert] {result.get('error')}\n{result['action']}", file=sys.stderr, flush=True)
    print(dumps_stdout_json(result), flush=True)
    sys.exit(result['exit_code'])


if __name__ == "__main__":
    main()
