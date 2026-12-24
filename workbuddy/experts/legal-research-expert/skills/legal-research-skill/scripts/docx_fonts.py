from __future__ import annotations

import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"

REQUIRED_STYLE_IDS = (
    "Normal", "BodyText", "FirstParagraph", "Compact", "Date",
    "Heading1", "Heading2", "Heading3", "Heading4",
    "BlockText", "CaseQuoteBody", "FootnoteText",
)

FCLIST_TIMEOUT_SECONDS = 5

_ALIAS_TABLE: dict[str, str] = {
    "stkaiti": "STKaiti",
    "华文楷体": "STKaiti",
    "華文楷體": "STKaiti",
    "simsun": "SimSun",
    "宋体": "SimSun",
    "nsimsun": "SimSun",
    "新宋体": "SimSun",
    "songti sc": "Songti SC",
    "宋体-简": "Songti SC",
    "宋體-簡": "Songti SC",
    "simhei": "SimHei",
    "黑体": "SimHei",
}

@dataclass(frozen=True)
class FontInventory:

    families: frozenset[str]
    source: str
    warnings: tuple[str, ...] = ()

@dataclass(frozen=True)
class QuoteFontDecision:

    east_asia_font: str | None
    italic_fallback: bool
    capability: Literal["full", "fallback"]
    message: str

@dataclass(frozen=True)
class QuotePatchResult:

    paragraphs_by_style: Mapping[str, int]
    runs_rewritten: int

QUOTE_STYLE_SIZES = {"CaseQuoteBody": 21, "BlockText": 24}

_RPR_ORDER = (
    "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps",
    "strike", "dstrike", "outline", "shadow", "emboss", "imprint",
    "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing",
    "w", "kern", "position", "sz", "szCs", "highlight", "u", "effect",
    "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang",
    "eastAsianLayout", "specVanish", "oMath",
)
_RPR_ORDER_INDEX = {tag: idx for idx, tag in enumerate(_RPR_ORDER)}

def _normalize_family(raw: str) -> str:
    text = raw.strip().strip("'\"")
    if not text:
        return ""
    lowered = text.casefold()
    for alias, canonical in _ALIAS_TABLE.items():
        if lowered == alias or text == alias:
            return canonical
    return lowered

def _family_tokens(raw: str) -> set[str]:
    text = raw.strip().strip("'\"")
    if not text:
        return set()
    tokens = {text.casefold()}
    canonical = _normalize_family(text)
    if canonical and canonical != text.casefold():
        tokens.add(canonical)
    return tokens

def _families_from_fclist_output(output: str) -> frozenset[str]:
    families: set[str] = set()
    for line in output.splitlines():
        for token in line.split(","):
            families.update(_family_tokens(token))
    return frozenset(families)

def _families_from_registry_entries(entries: Mapping[str, str]) -> frozenset[str]:
    families: set[str] = set()
    for name, filename in entries.items():
        display = re.sub(r"\s*\((?:TrueType|OpenType)\)\s*$", "", name).strip()
        families.update(_family_tokens(display))
        if isinstance(filename, str):
            stem = re.sub(r"\.(?:ttf|ttc|otf)$", "", filename.strip(), flags=re.IGNORECASE)
            families.update(_family_tokens(stem))
    return frozenset(families)

def _detect_with_fclist() -> FontInventory:
    try:
        result = subprocess.run(
            ["fc-list", ":", "family"],
            capture_output=True,
            text=True,
            timeout=FCLIST_TIMEOUT_SECONDS,
        )
    except FileNotFoundError:
        return FontInventory(
            families=frozenset(),
            source="unavailable",
            warnings=("fc-list 不在 PATH，未使用 fontconfig 探测",),
        )
    except subprocess.TimeoutExpired:
        return FontInventory(
            families=frozenset(),
            source="timeout",
            warnings=(f"fc-list 探测超时（>{FCLIST_TIMEOUT_SECONDS}s）",),
        )
    except OSError as error:
        return FontInventory(
            families=frozenset(),
            source="error",
            warnings=(f"fc-list 无法执行: {error}",),
        )
    if result.returncode != 0:
        return FontInventory(
            families=frozenset(),
            source="error",
            warnings=(f"fc-list 返回非零退出码 {result.returncode}",),
        )
    return FontInventory(families=_families_from_fclist_output(result.stdout), source="fc-list")

def _detect_with_windows_registry() -> FontInventory:
    if sys.platform != "win32":
        return FontInventory(
            families=frozenset(),
            source="unsupported",
            warnings=("当前平台不是 Windows，注册表探测不可用",),
        )
    try:
        import winreg
    except ImportError:
        return FontInventory(
            families=frozenset(),
            source="unavailable",
            warnings=("winreg 不可用，注册表探测失败",),
        )

    families: set[str] = set()
    warnings: list[str] = []
    for root, label in (
        (winreg.HKEY_LOCAL_MACHINE, "HKLM"),
        (winreg.HKEY_CURRENT_USER, "HKCU"),
    ):
        try:
            with winreg.OpenKey(
                root, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
            ) as key:
                index = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, index)
                    except OSError:
                        break
                    if isinstance(value, str):
                        families.update(_families_from_registry_entries({name: value}))
                    index += 1
        except OSError as error:
            warnings.append(f"{label} 字体注册表读取失败: {error}")
    return FontInventory(families=frozenset(families), source="registry", warnings=tuple(warnings))

def detect_installed_fonts() -> FontInventory:
    inventory = _detect_with_fclist()
    if inventory.families:
        return inventory
    if sys.platform == "win32":
        registry = _detect_with_windows_registry()
        if registry.families:
            return registry
        return FontInventory(
            families=frozenset(),
            source="empty",
            warnings=inventory.warnings + registry.warnings,
        )
    return inventory

def choose_quote_font(inventory: FontInventory) -> QuoteFontDecision:
    normalized = {_normalize_family(family) for family in inventory.families}
    normalized.discard("")
    if "STKaiti" in normalized:
        return QuoteFontDecision(
            east_asia_font="STKaiti",
            italic_fallback=False,
            capability="full",
            message="完整可用（引文推荐字体：STKaiti）",
        )
    if "SimSun" in normalized:
        return QuoteFontDecision(
            east_asia_font="SimSun",
            italic_fallback=True,
            capability="fallback",
            message="结构级可用（引文字体回退：SimSun + 斜体）",
        )
    if "Songti SC" in normalized:
        return QuoteFontDecision(
            east_asia_font="Songti SC",
            italic_fallback=True,
            capability="fallback",
            message="结构级可用（引文字体回退：Songti SC + 斜体）",
        )
    return QuoteFontDecision(
        east_asia_font=None,
        italic_fallback=True,
        capability="fallback",
        message="结构级可用（引文字体回退：默认字体 + 斜体）",
    )

def validate_reference_docx(path: Path) -> None:
    if not path.is_file():
        raise ValueError(f"版式模板缺失: {path}")
    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                raise ValueError(f"版式模板 ZIP 损坏（CRC 失败）: {bad_member}")
            if "word/styles.xml" not in archive.namelist():
                raise ValueError("版式模板缺少 word/styles.xml")
            styles = archive.read("word/styles.xml").decode("utf-8")
    except zipfile.BadZipFile as error:
        raise ValueError(f"版式模板不是有效 DOCX（ZIP 解析失败）: {error}") from error

    missing = [style_id for style_id in REQUIRED_STYLE_IDS if f'w:styleId="{style_id}"' not in styles]
    if missing:
        raise ValueError(f"版式模板缺少必需样式: {missing}")

def _collect_namespaces(xml_bytes: bytes) -> dict[str, str]:
    namespaces: dict[str, str] = {}
    try:
        import io

        for _event, (prefix, uri) in ET.iterparse(io.BytesIO(xml_bytes), events=("start-ns",)):
            namespaces[prefix] = uri
    except ET.ParseError:
        pass
    return namespaces

def _sort_rpr_children(rpr: ET.Element) -> None:
    children = list(rpr)

    def sort_key(item: ET.Element) -> tuple[int, int]:
        tag = item.tag[len(W):] if item.tag.startswith(W) else ""
        index = _RPR_ORDER_INDEX.get(tag)
        if index is not None:
            return (0, index)
        return (1, children.index(item))

    children.sort(key=sort_key)
    for child in children:
        rpr.remove(child)
    for child in children:
        rpr.append(child)

def _set_rpr_fonts_and_size(rpr: ET.Element, east_asia_font: str | None, size_half_points: int) -> None:
    if east_asia_font is not None:
        existing = rpr.find(W + "rFonts")
        if existing is not None:
            rpr.remove(existing)
        fonts = ET.Element(W + "rFonts")
        fonts.set(W + "ascii", "Times New Roman")
        fonts.set(W + "hAnsi", "Times New Roman")
        fonts.set(W + "eastAsia", east_asia_font)
        fonts.set(W + "cs", east_asia_font)
        fonts.set(W + "hint", "eastAsia")
        rpr.append(fonts)
    for tag in ("sz", "szCs"):
        existing = rpr.find(W + tag)
        if existing is not None:
            rpr.remove(existing)
    sz = ET.Element(W + "sz")
    sz.set(W + "val", str(size_half_points))
    szcs = ET.Element(W + "szCs")
    szcs.set(W + "val", str(size_half_points))
    rpr.append(sz)
    rpr.append(szcs)
    _sort_rpr_children(rpr)

def _set_rpr_italic_fallback(rpr: ET.Element) -> None:
    for tag in ("i", "iCs"):
        if rpr.find(W + tag) is None:
            rpr.append(ET.Element(W + tag))
    _sort_rpr_children(rpr)

def patch_quote_runs(docx_path: Path, decision: QuoteFontDecision) -> QuotePatchResult:
    try:
        with zipfile.ZipFile(docx_path) as archive:
            entries = [(item, archive.read(item.filename)) for item in archive.infolist()]
    except zipfile.BadZipFile as error:
        raise ValueError(f"DOCX 不是有效 ZIP: {error}") from error

    document_bytes = None
    for item, data in entries:
        if item.filename == "word/document.xml":
            document_bytes = data
            break
    if document_bytes is None:
        raise ValueError("DOCX 缺少 word/document.xml")

    for prefix, uri in _collect_namespaces(document_bytes).items():
        ET.register_namespace(prefix, uri)

    try:
        root = ET.fromstring(document_bytes)
    except ET.ParseError as error:
        raise ValueError(f"word/document.xml 解析失败: {error}") from error

    paragraphs_by_style: dict[str, int] = {}
    runs_rewritten = 0

    for paragraph in root.iter(W + "p"):
        ppr = paragraph.find(W + "pPr")
        if ppr is None:
            continue
        pstyle = ppr.find(W + "pStyle")
        if pstyle is None:
            continue
        style_id = pstyle.get(W + "val")
        if style_id not in QUOTE_STYLE_SIZES:
            continue
        paragraphs_by_style[style_id] = paragraphs_by_style.get(style_id, 0) + 1

        for run in paragraph.iter(W + "r"):
            rpr = run.find(W + "rPr")
            if rpr is None:
                rpr = ET.Element(W + "rPr")
                run.insert(0, rpr)
            _set_rpr_fonts_and_size(rpr, decision.east_asia_font, QUOTE_STYLE_SIZES[style_id])
            if decision.italic_fallback:
                _set_rpr_italic_fallback(rpr)
            runs_rewritten += 1

    if runs_rewritten == 0:
        raise ValueError("字体补丁未修改任何 run（重写计数为零）")

    new_document = ET.tostring(root, encoding="UTF-8", xml_declaration=True)

    staging = docx_path.with_name(docx_path.name + ".patch-tmp")
    try:
        with zipfile.ZipFile(staging, "w", zipfile.ZIP_DEFLATED) as dst:
            for item, data in entries:
                if item.filename == "word/document.xml":
                    dst.writestr(item, new_document)
                else:
                    dst.writestr(item, data)
        with zipfile.ZipFile(staging) as check:
            if check.testzip() is not None:
                raise ValueError("字体补丁产物 ZIP 校验失败")
        staging.replace(docx_path)
    finally:
        staging.unlink(missing_ok=True)

    return QuotePatchResult(paragraphs_by_style=paragraphs_by_style, runs_rewritten=runs_rewritten)
