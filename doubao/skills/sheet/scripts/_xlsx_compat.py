"""Standard-library OOXML helpers for rich-text normalization and online risk checks.

Pure stdlib (Python 3.7+ compatible, zero openpyxl dependency) so both
excel_load_workbook.py and excel_publish.py can share it safely.
"""
from __future__ import annotations

import os
import posixpath
import re
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.parsers import expat
from xml.sax.saxutils import quoteattr
from zlib import error as ZlibError
from zipfile import ZIP64_LIMIT, ZIP_DEFLATED, BadZipFile, ZipFile

SHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
DOC_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_NS = "http://www.w3.org/XML/1998/namespace"

SHARED_STRINGS_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"
)
SHARED_STRINGS_REL = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings"
)
STYLES_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"
)
STYLES_REL = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"
)
WORKSHEET_REL = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
)
OFFICE_DOC_REL = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
)

Q = "{" + SHEET_NS + "}"
Q_REL = "{" + REL_NS + "}"
Q_CT = "{" + CT_NS + "}"
XML_SPACE = "{" + XML_NS + "}space"
X14 = '{http://schemas.microsoft.com/office/spreadsheetml/2009/9/main}'
XM = '{http://schemas.microsoft.com/office/excel/2006/main}'
MAX_ARCHIVE_MEMBERS = 4096
MAX_MEMBER_BYTES = 128 * 1024 * 1024
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_READ_BYTES = 1024 * 1024 * 1024
MAX_TREE_BYTES = 8 * 1024 * 1024
MAX_REPLACEMENT_BYTES = 32 * 1024 * 1024
CHUNK_BYTES = 64 * 1024


class CompatibilityError(ValueError):
    pass


class CompatibilityLimitError(CompatibilityError):
    pass


class _LimitedReader:
    def __init__(self, stream, archive, limit):
        self.stream = stream
        self.archive = archive
        self.limit = min(limit, MAX_MEMBER_BYTES)
        self.count = 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stream.close()

    def read(self, size=CHUNK_BYTES):
        block = self.stream.read(min(size if size >= 0 else CHUNK_BYTES, CHUNK_BYTES))
        self.count += len(block)
        self.archive.bytes_read += len(block)
        if self.count > self.limit or self.archive.bytes_read > MAX_READ_BYTES:
            raise CompatibilityLimitError('XLSX decompression limit exceeded')
        return block


class _CheckedZipFile(ZipFile):
    def __init__(self, source):
        super().__init__(str(source), 'r')
        self.bytes_read = 0
        try:
            members = self.infolist()
            if len(members) > MAX_ARCHIVE_MEMBERS:
                raise CompatibilityLimitError('XLSX member count limit exceeded')
            if len({member.filename for member in members}) != len(members):
                raise CompatibilityError('XLSX contains duplicate member names')
            if any(member.file_size > MAX_MEMBER_BYTES for member in members):
                raise CompatibilityLimitError('XLSX member size limit exceeded')
            if sum(member.file_size for member in members) > MAX_ARCHIVE_BYTES:
                raise CompatibilityLimitError('XLSX total uncompressed size limit exceeded')
        except BaseException:
            self.close()
            raise

    def open(self, name, mode='r', pwd=None, *, force_zip64=False):
        member = name if hasattr(name, 'file_size') else self.getinfo(name)
        return _LimitedReader(super().open(member, mode, pwd, force_zip64=force_zip64),
                              self, member.file_size)

    def read(self, name, pwd=None):
        member = self.getinfo(name)
        if member.file_size > MAX_TREE_BYTES:
            raise CompatibilityLimitError('XLSX XML rewrite size limit exceeded: ' + name)
        with self.open(name, pwd=pwd) as stream:
            content = b''.join(iter(stream.read, b''))
        if len(content) > MAX_TREE_BYTES:
            raise CompatibilityLimitError('XLSX XML rewrite size limit exceeded: ' + name)
        return content


def _stream_xml(archive, part, start, end, text):
    parser = expat.ParserCreate(namespace_separator='}')
    depth = 0

    def begin(name, attributes):
        nonlocal depth
        depth += 1
        if depth > 128:
            raise CompatibilityLimitError('XLSX XML depth limit exceeded')
        start('{' + name if '}' in name else name, attributes)

    def finish(name):
        nonlocal depth
        end('{' + name if '}' in name else name)
        depth -= 1

    def reject_doctype(*args):
        raise CompatibilityError('XLSX XML must not contain a DTD or entities')

    parser.StartElementHandler = begin
    parser.EndElementHandler = finish
    parser.CharacterDataHandler = text
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.EntityDeclHandler = reject_doctype
    parsed_bytes = 0
    with archive.open(part) as stream:
        for block in iter(stream.read, b''):
            parsed_bytes += len(block)
            parser.Parse(block, False)
            if parsed_bytes - parser.CurrentByteIndex > MAX_TREE_BYTES:
                raise CompatibilityLimitError('XLSX XML token size limit exceeded')
        parser.Parse(b'', True)


class _SafeTreeBuilder(ET.TreeBuilder):
    def __init__(self):
        super().__init__()
        self.depth = 0

    def start(self, tag, attrs):
        self.depth += 1
        if self.depth > 128:
            raise CompatibilityLimitError('XLSX XML depth limit exceeded')
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)

    def doctype(self, name, pubid, system):
        raise CompatibilityError('XLSX XML must not contain a DTD')


def _parse_xml(raw):
    return ET.fromstring(raw, parser=ET.XMLParser(target=_SafeTreeBuilder()))


_EXTERNAL_LINK_FORMULA_RE = re.compile(r"\[[0-9]+\][^!\]]+!")
_BORDER_EDGE_TAGS = (
    Q + "left",
    Q + "right",
    Q + "top",
    Q + "bottom",
    Q + "diagonal",
    Q + "vertical",
    Q + "horizontal",
)


def _collect_xml_prefixes(raw_bytes):
    """Collect declared named xmlns:prefix bindings (ignoring default xmlns rebindings)."""
    bindings = {}
    parser = expat.ParserCreate(namespace_separator='}')

    def namespace(prefix, uri):
        if not prefix or prefix == 'xml':
            return
        if prefix in bindings and bindings[prefix] != uri:
            raise CompatibilityError('XML namespace rebinding cannot be normalized safely')
        if uri:
            bindings[prefix] = uri

    parser.StartNamespaceDeclHandler = namespace
    parser.Parse(raw_bytes, True)
    return bindings


def _split_qname(name):
    if name.startswith('{'):
        uri, local = name[1:].split('}', 1)
        return uri, local
    return None, name


def _escape_xml_text(value):
    return (
        value.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
        .replace('\r', '&#13;')
    )


def _escape_xml_attr(value):
    return (
        value.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
        .replace('"', '&quot;')
        .replace('\r', '&#13;')
        .replace('\n', '&#10;')
        .replace('\t', '&#9;')
    )


def _serialize_xml(root, default_ns, raw_bytes=None):
    """Deterministically serialize an ElementTree without mutating global ET state.

    Preserves all original named xmlns:prefix bindings (including ns0/ns1/ns2 so
    attribute values like mc:Ignorable remain valid) and allocates non-conflicting
    prefixes for namespaces introduced via child default xmlns declarations.
    """
    bindings = _collect_xml_prefixes(raw_bytes) if raw_bytes is not None else {}
    used_prefixes = set(bindings.keys()) | {'xml'}
    uri_to_prefix = {XML_NS: 'xml'}
    for prefix, uri in bindings.items():
        if uri not in uri_to_prefix:
            uri_to_prefix[uri] = prefix

    extra_decls = {}
    auto_idx = 0

    def ensure_prefix(uri):
        nonlocal auto_idx
        existing = uri_to_prefix.get(uri)
        if existing is not None:
            return existing
        if default_ns == SHEET_NS and uri == DOC_REL_NS and 'r' not in used_prefixes:
            prefix = 'r'
        else:
            while True:
                candidate = 'p{}'.format(auto_idx)
                auto_idx += 1
                if candidate not in used_prefixes:
                    prefix = candidate
                    break
        used_prefixes.add(prefix)
        uri_to_prefix[uri] = prefix
        extra_decls[prefix] = uri
        return prefix

    # Pre-scan all tags and attributes so every needed prefix declaration lives on root.
    for elem in root.iter():
        tag_uri, _ = _split_qname(elem.tag)
        if tag_uri and tag_uri != default_ns and tag_uri != XML_NS:
            ensure_prefix(tag_uri)
        for attr_name in elem.attrib:
            attr_uri, _ = _split_qname(attr_name)
            if attr_uri and attr_uri != XML_NS:
                ensure_prefix(attr_uri)

    root_decls = [('xmlns', default_ns)]
    for prefix, uri in bindings.items():
        root_decls.append(('xmlns:' + prefix, uri))
    for prefix, uri in extra_decls.items():
        root_decls.append(('xmlns:' + prefix, uri))

    chunks = ['<?xml version="1.0" encoding="utf-8"?>\n']

    def format_tag(qname):
        uri, local = _split_qname(qname)
        if not uri or uri == default_ns:
            return local
        return '{}:{}'.format(uri_to_prefix[uri], local)

    def format_attr(qname):
        uri, local = _split_qname(qname)
        if not uri:
            return local
        return '{}:{}'.format(uri_to_prefix[uri], local)

    def write_elem(elem, is_root=False):
        tag_uri, _ = _split_qname(elem.tag)
        tag = format_tag(elem.tag)
        chunks.append('<')
        chunks.append(tag)
        if is_root:
            for decl_name, decl_uri in root_decls:
                chunks.append(' {}="{}"'.format(decl_name, _escape_xml_attr(decl_uri)))
        elif default_ns and not tag_uri:
            chunks.append(' xmlns=""')
        for attr_name, attr_val in elem.attrib.items():
            chunks.append(' {}="{}"'.format(format_attr(attr_name), _escape_xml_attr(attr_val)))
        children = list(elem)
        if elem.text is None and not children:
            chunks.append('/>')
        else:
            chunks.append('>')
            if elem.text:
                chunks.append(_escape_xml_text(elem.text))
            for child in children:
                write_elem(child, is_root=False)
            chunks.append('</')
            chunks.append(tag)
            chunks.append('>')
        if not is_root and elem.tail:
            chunks.append(_escape_xml_text(elem.tail))

    write_elem(root, is_root=True)
    return ''.join(chunks).encode('utf-8')


def _find_part_in_content_types(archive, names, content_type):
    if "[Content_Types].xml" not in names:
        return None
    ct_root = _parse_xml(archive.read("[Content_Types].xml"))
    for elem in ct_root.findall(Q_CT + "Override"):
        if elem.get("ContentType") != content_type:
            continue
        part = (elem.get("PartName") or "").lstrip("/")
        if part in names:
            return part
    return None


def _rels_part_for(part_name):
    directory = posixpath.dirname(part_name)
    base = posixpath.basename(part_name) + ".rels"
    return posixpath.join(directory, "_rels", base) if directory else posixpath.join("_rels", base)


def _resolve_target_path(base_dir, target):
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(base_dir, target)) if base_dir else posixpath.normpath(target)


def _resolve_workbook_parts(archive):
    """Resolve (wb_part, wb_rels_part, wb_dir) from package-level _rels/.rels.

    Returns (None, None, "xl") only for minimal synthetic test archives lacking
    both _rels/.rels and xl/workbook.xml. Raises CompatibilityError when
    _rels/.rels declares an officeDocument target that is missing.
    """
    names = set(archive.namelist())
    if "_rels/.rels" in names:
        rels_root = _parse_xml(archive.read("_rels/.rels"))
        for rel in rels_root.findall(Q_REL + "Relationship"):
            rel_type = rel.get("Type") or ""
            if rel_type != OFFICE_DOC_REL and not rel_type.endswith("/officeDocument"):
                continue
            target = (rel.get("Target") or "").strip()
            if not target:
                raise CompatibilityError("XLSX package officeDocument target is empty")
            wb_part = _resolve_target_path("", target)
            if wb_part not in names:
                raise CompatibilityError("XLSX workbook part missing: " + wb_part)
            return wb_part, _rels_part_for(wb_part), posixpath.dirname(wb_part)
        raise CompatibilityError("XLSX package missing officeDocument relationship in _rels/.rels")
    if "xl/workbook.xml" in names:
        return "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl"
    return None, None, "xl"


def _find_part_in_rels(archive, names, rel_type):
    _wb_part, wb_rels_part, wb_dir = _resolve_workbook_parts(archive)
    if not wb_rels_part or wb_rels_part not in names:
        return None
    rels_root = _parse_xml(archive.read(wb_rels_part))
    for rel in rels_root.findall(Q_REL + "Relationship"):
        if rel.get("Type") != rel_type:
            continue
        target = (rel.get("Target") or "").strip()
        if not target:
            continue
        part = _resolve_target_path(wb_dir, target)
        if part in names:
            return part
    return None


def _resolve_shared_strings_part(archive):
    """Locate existing sharedStrings part via [Content_Types].xml or workbook rels."""
    names = set(archive.namelist())
    found = _find_part_in_content_types(archive, names, SHARED_STRINGS_TYPE)
    if found:
        return found
    found = _find_part_in_rels(archive, names, SHARED_STRINGS_REL)
    if found:
        return found
    if "xl/sharedStrings.xml" in names:
        return "xl/sharedStrings.xml"
    return None


def _resolve_styles_part(archive):
    """Locate existing styles part via [Content_Types].xml or workbook rels."""
    names = set(archive.namelist())
    found = _find_part_in_content_types(archive, names, STYLES_TYPE)
    if found:
        return found
    found = _find_part_in_rels(archive, names, STYLES_REL)
    if found:
        return found
    if "xl/styles.xml" in names:
        return "xl/styles.xml"
    return None


def _worksheet_part_names(names):
    return sorted(
        name
        for name in names
        if name.startswith("xl/worksheets/") and name.endswith(".xml")
    )


def _parse_workbook_rels(archive, wb_rels_part, wb_dir):
    rels_root = _parse_xml(archive.read(wb_rels_part))
    rels = {}
    for rel in rels_root.findall(Q_REL + "Relationship"):
        rid = rel.get("Id")
        target = (rel.get("Target") or "").strip()
        if not rid or not target:
            continue
        rels[rid] = (
            rel.get("Type") or "",
            (rel.get("TargetMode") or "").strip().lower(),
            _resolve_target_path(wb_dir, target),
        )
    return rels


def _is_worksheet_rel_type(rel_type):
    if not rel_type:
        return True
    return rel_type == WORKSHEET_REL or rel_type.endswith("/worksheet")


def _resolve_worksheet_parts(archive):
    """Resolve internal worksheet parts and sheet titles via the workbook part and rels.

    Falls back to xl/worksheets/*.xml only for synthetic test archives without
    _rels/.rels or xl/workbook.xml. Raises CompatibilityError if a declared
    worksheet cannot be located so callers never silently skip it.
    """
    namelist = archive.namelist()
    names = set(namelist)
    wb_part, wb_rels_part, wb_dir = _resolve_workbook_parts(archive)
    if wb_part is None:
        return [(part, posixpath.basename(part)) for part in _worksheet_part_names(namelist)]
    wb_root = _parse_xml(archive.read(wb_part))
    sheets = list(wb_root.iter(Q + "sheet"))
    if not sheets:
        return []
    if not wb_rels_part or wb_rels_part not in names:
        raise CompatibilityError("XLSX workbook relationships missing: " + str(wb_rels_part))
    rels = _parse_workbook_rels(archive, wb_rels_part, wb_dir)
    r_id_attr = "{" + DOC_REL_NS + "}id"
    resolved = []
    seen = set()
    for sheet in sheets:
        title = sheet.get("name") or ""
        rid = sheet.get(r_id_attr)
        if not rid or rid not in rels:
            raise CompatibilityError("XLSX worksheet relationship missing for sheet: " + (title or str(rid)))
        rel_type, target_mode, part = rels[rid]
        if target_mode == "external" or not _is_worksheet_rel_type(rel_type):
            continue
        if part not in names:
            raise CompatibilityError("XLSX worksheet part missing: " + part)
        if part not in seen:
            seen.add(part)
            resolved.append((part, title or posixpath.basename(part)))
    return resolved


def _ensure_content_type_override(ct_bytes, part_name):
    ct_root = _parse_xml(ct_bytes)
    want_part = "/" + part_name.lstrip("/")
    for elem in ct_root.findall(Q_CT + "Override"):
        if elem.get("ContentType") == SHARED_STRINGS_TYPE:
            return ct_bytes
        if elem.get("PartName") == want_part:
            elem.set("ContentType", SHARED_STRINGS_TYPE)
            return _serialize_xml(ct_root, CT_NS, raw_bytes=ct_bytes)
    override = ET.SubElement(ct_root, Q_CT + "Override")
    override.set("PartName", want_part)
    override.set("ContentType", SHARED_STRINGS_TYPE)
    return _serialize_xml(ct_root, CT_NS, raw_bytes=ct_bytes)


def _ensure_workbook_rel(rels_bytes, part_name, wb_dir="xl"):
    rels_root = _parse_xml(rels_bytes)
    existing_ids = set()
    max_num = 0
    uses_leading_slash = False
    for rel in rels_root.findall(Q_REL + "Relationship"):
        rid = rel.get("Id") or ""
        existing_ids.add(rid)
        match = re.fullmatch(r"rId(\d+)", rid)
        if match:
            num = int(match.group(1))
            if num > max_num:
                max_num = num
        target = rel.get("Target") or ""
        if target.startswith("/"):
            uses_leading_slash = True
        if rel.get("Type") == SHARED_STRINGS_REL:
            return rels_bytes
    next_id = max_num + 1
    while "rId" + str(next_id) in existing_ids:
        next_id += 1
    rel_elem = ET.SubElement(rels_root, Q_REL + "Relationship")
    rel_elem.set("Id", "rId" + str(next_id))
    rel_elem.set("Type", SHARED_STRINGS_REL)
    if uses_leading_slash:
        rel_elem.set("Target", "/" + part_name.lstrip("/"))
    elif wb_dir:
        rel_elem.set("Target", posixpath.relpath(part_name.lstrip("/"), wb_dir))
    else:
        rel_elem.set("Target", part_name.lstrip("/"))
    return _serialize_xml(rels_root, REL_NS, raw_bytes=rels_bytes)


class _PatchedMember:
    """Streaming byte-range replacement plan for a large XML member."""

    def __init__(self, patches, out_size):
        self.patches = patches
        self.out_size = out_size


def _stream_patched_member(source, target, patches):
    """Copy bytes from source to target while applying sorted non-overlapping patches."""
    pos = 0
    patch_idx = 0
    patch_count = len(patches)
    for block in iter(source.read, b''):
        block_end = pos + len(block)
        cursor = pos
        while patch_idx < patch_count:
            p_start, p_end, p_bytes = patches[patch_idx]
            if p_start >= block_end:
                break
            if p_start > cursor:
                target.write(block[cursor - pos:p_start - pos])
            if p_end <= block_end:
                target.write(p_bytes)
                cursor = p_end
                patch_idx += 1
            else:
                cursor = block_end
                break
        if cursor < block_end:
            target.write(block[cursor - pos:])
        pos = block_end


def _write_replaced_zip(archive, replacements, dest):
    memory_bytes = sum(len(value) for value in replacements.values() if isinstance(value, bytes))
    if memory_bytes > MAX_REPLACEMENT_BYTES:
        raise CompatibilityLimitError('XLSX replacement size limit exceeded')
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix="." + dest.stem + ".", suffix=".xlsx.tmp", dir=str(dest.parent)
    )
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with ZipFile(str(tmp_path), "w", compression=ZIP_DEFLATED) as out_zip:
            written = set()
            for info in archive.infolist():
                arcname = info.filename
                data = replacements.get(arcname)
                if isinstance(data, _PatchedMember):
                    out_size = data.out_size
                elif data is not None:
                    out_size = len(data)
                else:
                    out_size = info.file_size
                force_zip64 = out_size > ZIP64_LIMIT
                with out_zip.open(arcname, "w", force_zip64=force_zip64) as handle:
                    if isinstance(data, _PatchedMember):
                        with archive.open(info) as source:
                            _stream_patched_member(source, handle, data.patches)
                    elif data is not None:
                        handle.write(data)
                    else:
                        with archive.open(info) as source:
                            for block in iter(source.read, b''):
                                handle.write(block)
                written.add(arcname)
            for arcname, data in replacements.items():
                if arcname not in written:
                    force_zip64 = len(data) > ZIP64_LIMIT
                    with out_zip.open(arcname, "w", force_zip64=force_zip64) as handle:
                        handle.write(data)
        # Close the reader handle before os.replace so Windows in-place updates never hit sharing errors.
        archive.close()
        os.replace(str(tmp_path), str(dest))
    except BaseException:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def _xml_tag_end(buf, offset):
    quote = 0
    for idx in range(offset, len(buf)):
        ch = buf[idx]
        if quote:
            if ch == quote:
                quote = 0
        elif ch in (34, 39):
            quote = ch
        elif ch == 62:
            return idx + 1
    raise CompatibilityError('Unterminated XML tag during streaming normalization')


def _extract_tag_prefix(open_tag_bytes):
    """Return tag prefix including ':' (e.g. b'ws:') or b'' for unprefixed tags."""
    end = 1
    limit = len(open_tag_bytes)
    while end < limit and open_tag_bytes[end] not in (32, 9, 10, 13, 47, 62):
        end += 1
    name = open_tag_bytes[1:end]
    colon = name.find(b':')
    return name[:colon + 1] if colon != -1 else b''


def _replace_cell_type_attr(open_tag_bytes):
    """Replace the unprefixed t="inlineStr" attribute in a <c ...> opening tag with t="s"."""
    text = open_tag_bytes.decode('utf-8')
    # Skip opening '<tagName'
    idx = 1
    length = len(text)
    while idx < length and text[idx] not in ' \t\r\n/>':
        idx += 1
    while idx < length:
        while idx < length and text[idx] in ' \t\r\n':
            idx += 1
        if idx >= length or text[idx] in '/>':
            break
        name_start = idx
        while idx < length and text[idx] not in ' \t\r\n=/>':
            idx += 1
        attr_name = text[name_start:idx]
        while idx < length and text[idx] in ' \t\r\n':
            idx += 1
        if idx >= length or text[idx] != '=':
            continue
        idx += 1
        while idx < length and text[idx] in ' \t\r\n':
            idx += 1
        if idx >= length or text[idx] not in ('"', "'"):
            break
        quote = text[idx]
        val_start = idx + 1
        val_end = text.find(quote, val_start)
        if val_end == -1:
            break
        if attr_name == 't':
            updated = text[:val_start] + 's' + text[val_end:]
            return updated.encode('utf-8')
        idx = val_end + 1
    raise CompatibilityError('Expected t="inlineStr" attribute on worksheet cell')


def _is_utf8_compatible_xml(head_bytes):
    if head_bytes.startswith((b'\xff\xfe', b'\xfe\xff')):
        return False
    probe = head_bytes[3:] if head_bytes.startswith(b'\xef\xbb\xbf') else head_bytes
    match = re.match(br'^\s*<\?xml[^>]*encoding\s*=\s*["\']([^"\']+)["\']', probe, re.IGNORECASE)
    if match:
        enc = match.group(1).decode('ascii', errors='ignore').strip().lower()
        return enc in ('utf-8', 'utf8', 'us-ascii', 'ascii')
    return True


def _add_shared_string(is_elem, ss_state):
    si_elem = ET.Element(Q + "si")
    for child in list(is_elem):
        si_elem.append(child)
    key = ET.tostring(si_elem, encoding="utf-8")
    si_index = ss_state['si_index']
    if key in si_index:
        return si_index[key]
    ss_state['index_bytes'] += len(key)
    if ss_state['index_bytes'] > MAX_TREE_BYTES:
        raise CompatibilityLimitError('XLSX shared strings normalization limit exceeded')
    idx = len(ss_state['si_list'])
    ss_state['si_list'].append(si_elem)
    ss_state['ss_root'].append(si_elem)
    si_index[key] = idx
    return idx


def _convert_sheet_inline_rich_text(raw, ss_state):
    root = _parse_xml(raw)
    converted = 0
    for cell in root.iter(Q + "c"):
        if cell.get("t") != "inlineStr":
            continue
        is_elem = cell.find(Q + "is")
        if is_elem is None or is_elem.find(Q + "r") is None:
            continue
        idx = _add_shared_string(is_elem, ss_state)
        cell.set("t", "s")
        position = list(cell).index(is_elem)
        cell.remove(is_elem)
        v_elem = ET.Element(Q + "v")
        v_elem.text = str(idx)
        cell.insert(position, v_elem)
        converted += 1
    if converted == 0:
        return None, 0
    return _serialize_xml(root, SHEET_NS, raw_bytes=raw), converted


def _finalize_inline_cell(cur, ensure_ss_state, patch_bytes_total):
    """Build byte patches for a single <c t="inlineStr"> cell containing <is><r>."""
    if not cur['has_r'] or cur['is_bytes'] is None:
        return None
    wrapped = b'<__w' + cur['is_ns_decls'] + b'>' + cur['is_bytes'] + b'</__w>'
    wrap_root = _parse_xml(wrapped)
    is_elem = wrap_root.find(Q + 'is')
    if is_elem is None or is_elem.find(Q + 'r') is None:
        return None
    ss_state = ensure_ss_state()
    idx = _add_shared_string(is_elem, ss_state)
    new_open = _replace_cell_type_attr(cur['c_open_bytes'])
    prefix = _extract_tag_prefix(cur['c_open_bytes'])
    new_v = b'<' + prefix + b'v>' + str(idx).encode('ascii') + b'</' + prefix + b'v>'
    next_total = patch_bytes_total + len(new_open) + len(new_v)
    if next_total > MAX_REPLACEMENT_BYTES:
        raise CompatibilityLimitError('XLSX replacement size limit exceeded')
    cell_patches = (
        (cur['c_start'], cur['c_open_end'], new_open),
        (cur['is_start'], cur['is_end'], new_v),
    )
    delta = (len(new_open) - (cur['c_open_end'] - cur['c_start'])) + (
        len(new_v) - (cur['is_end'] - cur['is_start'])
    )
    return cell_patches, next_total, delta


def _scan_and_patch_sheet_streaming(archive, part, ensure_ss_state):
    """Stream-scan a worksheet XML and produce byte-level patches for inline rich text."""
    with archive.open(part) as peek_stream:
        head = peek_stream.read(256)
    if not _is_utf8_compatible_xml(head):
        raw = archive.read(part)
        ss_state = ensure_ss_state()
        sheet_bytes, converted = _convert_sheet_inline_rich_text(raw, ss_state)
        return sheet_bytes, converted

    parser = expat.ParserCreate(namespace_separator='}')
    buf = bytearray()
    buf_base = 0
    depth = 0
    ns_scopes = []
    pending_ns = []
    cur = None
    patches = []
    patch_bytes_total = 0
    size_delta = 0
    converted = 0

    def active_ns_decls():
        merged = {}
        for scope in ns_scopes:
            for prefix, uri in scope:
                if uri is None:
                    merged.pop(prefix, None)
                else:
                    merged[prefix] = uri
        parts = []
        for prefix, uri in merged.items():
            if prefix:
                parts.append(' xmlns:{}={}'.format(prefix, quoteattr(uri)))
            else:
                parts.append(' xmlns={}'.format(quoteattr(uri)))
        return ''.join(parts).encode('utf-8')

    def start_ns(prefix, uri):
        pending_ns.append((prefix or '', uri))

    def begin(name, attributes):
        nonlocal depth, cur
        depth += 1
        if depth > 128:
            raise CompatibilityLimitError('XLSX XML depth limit exceeded')
        ns_scopes.append(pending_ns[:])
        pending_ns.clear()
        qname = '{' + name if '}' in name else name
        if cur is None and qname == Q + 'c' and attributes.get('t') == 'inlineStr':
            c_start = parser.CurrentByteIndex
            c_open_end = buf_base + _xml_tag_end(buf, c_start - buf_base)
            cur = dict(
                depth=depth,
                c_start=c_start,
                c_open_end=c_open_end,
                c_open_bytes=bytes(buf[c_start - buf_base:c_open_end - buf_base]),
                is_depth=None,
                is_start=None,
                is_end=None,
                is_bytes=None,
                is_ns_decls=None,
                has_r=False,
            )
        elif cur is not None and cur['is_depth'] is None and depth == cur['depth'] + 1 and qname == Q + 'is':
            cur['is_depth'] = depth
            cur['is_start'] = parser.CurrentByteIndex
            cur['is_ns_decls'] = active_ns_decls()
        elif cur is not None and cur['is_depth'] is not None and depth == cur['is_depth'] + 1 and qname == Q + 'r':
            cur['has_r'] = True

    def finish(name):
        nonlocal depth, cur, patch_bytes_total, size_delta, converted
        qname = '{' + name if '}' in name else name
        if cur is not None and cur['is_depth'] == depth and qname == Q + 'is':
            if cur['has_r']:
                is_close_start = parser.CurrentByteIndex
                is_end = buf_base + _xml_tag_end(buf, is_close_start - buf_base)
                cur['is_end'] = is_end
                if is_end - cur['is_start'] > MAX_TREE_BYTES:
                    raise CompatibilityLimitError('XLSX XML rewrite size limit exceeded: ' + part)
                cur['is_bytes'] = bytes(buf[cur['is_start'] - buf_base:is_end - buf_base])
            cur['is_depth'] = None
        elif cur is not None and cur['depth'] == depth and qname == Q + 'c':
            built = _finalize_inline_cell(cur, ensure_ss_state, patch_bytes_total)
            if built is not None:
                cell_patches, patch_bytes_total, delta = built
                patches.extend(cell_patches)
                size_delta += delta
                converted += 1
            cur = None
        ns_scopes.pop()
        depth -= 1

    def reject_doctype(*args):
        raise CompatibilityError('XLSX XML must not contain a DTD or entities')

    parser.StartNamespaceDeclHandler = start_ns
    parser.StartElementHandler = begin
    parser.EndElementHandler = finish
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.EntityDeclHandler = reject_doctype

    parsed_bytes = 0
    with archive.open(part) as stream:
        for block in iter(stream.read, b''):
            buf.extend(block)
            parsed_bytes += len(block)
            parser.Parse(block, False)
            if parsed_bytes - parser.CurrentByteIndex > MAX_TREE_BYTES:
                raise CompatibilityLimitError('XLSX XML token size limit exceeded')
            keep_from = parser.CurrentByteIndex
            if cur is not None:
                if cur['is_start'] is not None and cur['is_end'] is None:
                    keep_from = min(keep_from, cur['is_start'])
                else:
                    keep_from = min(keep_from, cur['c_start'])
            drop = keep_from - buf_base
            if drop > 0:
                del buf[:drop]
                buf_base = keep_from
            if len(buf) > MAX_TREE_BYTES:
                raise CompatibilityLimitError('XLSX XML rewrite size limit exceeded: ' + part)
        parser.Parse(b'', True)

    if converted == 0:
        return None, 0
    out_size = max(0, parsed_bytes + size_delta)
    return _PatchedMember(patches, out_size), converted


def _build_rich_text_replacements(archive):
    names = archive.namelist()
    ss_holder = {}

    def ensure_ss_state():
        if 'state' in ss_holder:
            return ss_holder['state']
        existing_ss_part = _resolve_shared_strings_part(archive)
        ss_part = existing_ss_part or "xl/sharedStrings.xml"
        ss_raw = archive.read(existing_ss_part) if existing_ss_part else None
        ss_root = _parse_xml(ss_raw) if ss_raw is not None else ET.Element(Q + "sst")
        si_list = ss_root.findall(Q + "si")
        si_index = {}
        index_bytes = 0
        for idx, si in enumerate(si_list):
            key = ET.tostring(si, encoding="utf-8")
            if key not in si_index:
                index_bytes += len(key)
                if index_bytes > MAX_TREE_BYTES:
                    raise CompatibilityLimitError('XLSX shared strings normalization limit exceeded')
                si_index[key] = idx
        state = dict(
            ss_part=ss_part,
            ss_raw=ss_raw,
            ss_root=ss_root,
            si_list=si_list,
            si_index=si_index,
            index_bytes=index_bytes,
            total_count=int(ss_root.get("count") or len(si_list)),
        )
        ss_holder['state'] = state
        return state

    updated_sheets = {}
    converted = 0
    for part, _title in _resolve_worksheet_parts(archive):
        sheet_replacement, sheet_converted = _scan_and_patch_sheet_streaming(
            archive, part, ensure_ss_state
        )
        if sheet_converted > 0:
            updated_sheets[part] = sheet_replacement
            converted += sheet_converted

    if converted == 0:
        return {}, 0

    ss_state = ss_holder['state']
    ss_state['total_count'] += converted
    ss_state['ss_root'].set("count", str(ss_state['total_count']))
    ss_state['ss_root'].set("uniqueCount", str(len(ss_state['si_list'])))
    replacements = dict(updated_sheets)
    replacements[ss_state['ss_part']] = _serialize_xml(
        ss_state['ss_root'], SHEET_NS, raw_bytes=ss_state['ss_raw']
    )
    if "[Content_Types].xml" in names:
        replacements["[Content_Types].xml"] = _ensure_content_type_override(
            archive.read("[Content_Types].xml"), ss_state['ss_part']
        )
    _wb_part, wb_rels_part, wb_dir = _resolve_workbook_parts(archive)
    if wb_rels_part and wb_rels_part in names:
        replacements[wb_rels_part] = _ensure_workbook_rel(
            archive.read(wb_rels_part), ss_state['ss_part'], wb_dir=wb_dir
        )
    return replacements, converted


def _has_effective_color(color_elem):
    if color_elem is None:
        return False
    if color_elem.get("theme") is not None:
        return True
    if color_elem.get("indexed") is not None:
        return True
    if color_elem.get("auto") is not None:
        return True
    rgb = (color_elem.get("rgb") or "").strip().upper()
    return bool(rgb) and rgb != "00000000"


def _normalize_colorless_border(border_elem):
    patched = 0
    for tag in _BORDER_EDGE_TAGS:
        edge = border_elem.find(tag)
        if edge is None:
            continue
        style = (edge.get("style") or "").strip().lower()
        if not style or style == "none":
            continue
        if edge.find(Q + "color") is not None:
            continue
        color_elem = ET.SubElement(edge, Q + "color")
        color_elem.set("rgb", "FF000000")
        patched += 1
    return patched


def _normalize_colorless_borders(styles_root):
    """Add explicit black color to styled border edges missing a <color> child.

    Confirmed via Lark Sheets round-trip testing: <left style="thin"/> without a
    <color> element is silently dropped on import, while adding <color rgb="FF000000"/>
    preserves all edges without modifying edges that already specify auto/theme/indexed/rgb.
    """
    borders_elem = styles_root.find(Q + "borders")
    if borders_elem is None:
        return 0
    patched = 0
    for border_elem in borders_elem.findall(Q + "border"):
        patched += _normalize_colorless_border(border_elem)
    return patched


def _normalize_dxf_pattern_fill(pattern_fill):
    pattern_type = (pattern_fill.get("patternType") or "").strip().lower()
    if pattern_type not in ("", "solid"):
        return 0
    fg_elem = pattern_fill.find(Q + "fgColor")
    if not _has_effective_color(fg_elem):
        return 0
    bg_elem = pattern_fill.find(Q + "bgColor")
    if _has_effective_color(bg_elem):
        return 0
    if bg_elem is not None:
        pattern_fill.remove(bg_elem)
    new_bg = ET.SubElement(pattern_fill, Q + "bgColor")
    for attr_name, attr_val in fg_elem.attrib.items():
        new_bg.set(attr_name, attr_val)
    return 1


def _normalize_dxf_solid_fills(styles_root):
    """Mirror solid dxf <fgColor> into missing <bgColor> for conditional formatting.

    openpyxl serializes PatternFill('solid', fgColor=...) inside <dxf> with only
    <fgColor>, whereas Lark Sheets reads <bgColor> for solid dxf fills and drops
    the fill when <bgColor> is absent. Keeps existing <fgColor>, patternType, and
    any already-valid <bgColor> untouched.
    """
    dxfs_elem = styles_root.find(Q + "dxfs")
    if dxfs_elem is None:
        return 0
    patched = 0
    for dxf_elem in dxfs_elem.findall(Q + "dxf"):
        fill_elem = dxf_elem.find(Q + "fill")
        if fill_elem is None:
            continue
        pattern_fill = fill_elem.find(Q + "patternFill")
        if pattern_fill is None:
            continue
        patched += _normalize_dxf_pattern_fill(pattern_fill)
    return patched


def _build_styles_import_replacements(archive):
    styles_part = _resolve_styles_part(archive)
    if not styles_part:
        return {}, 0
    styles_raw = archive.read(styles_part)
    if b"borders" not in styles_raw and b"dxfs" not in styles_raw:
        return {}, 0
    styles_root = _parse_xml(styles_raw)
    patched = _normalize_colorless_borders(styles_root)
    patched += _normalize_dxf_solid_fills(styles_root)
    if patched == 0:
        return {}, 0
    return {styles_part: _serialize_xml(styles_root, SHEET_NS, raw_bytes=styles_raw)}, patched


def normalize_inline_rich_text_to_shared_strings(source_path, target_path=None):
    """Move <c t="inlineStr"><is><r>...</r></is></c> cells into xl/sharedStrings.xml.

    Plain-text inlineStr cells (<is><t>...</t></is>) and explicit empty inlineStr
    cells (<is/>) are left untouched so existing text/empty-string semantics stay
    identical.

    Returns the number of converted rich-text cells (0 means no rewrite needed).
    If target_path is None and conversions > 0, replaces source_path atomically.
    """
    src = Path(source_path)
    if src.suffix.lower() != ".xlsx":
        return 0
    if not src.is_file():
        raise CompatibilityError('XLSX source is not an existing file')
    try:
        with _CheckedZipFile(src) as archive:
            replacements, converted = _build_rich_text_replacements(archive)
            if converted == 0:
                return 0
            dest = Path(target_path) if target_path is not None else src
            _write_replaced_zip(archive, replacements, dest)
            return converted
    except CompatibilityError:
        raise
    except (BadZipFile, ET.ParseError, expat.ExpatError, OSError, RuntimeError, ValueError, ZlibError) as exc:
        raise CompatibilityError('XLSX rich-text normalization failed: {}'.format(exc)) from exc


def normalize_for_online_import(source_path, target_path=None):
    """Apply lossless OOXML normalizations on a staged copy before Lark Sheets import.

    Combines in a single ZIP rewrite:
      1. Inline rich text (<c t="inlineStr"><is><r>) -> xl/sharedStrings.xml (t="s")
      2. Styled border edges lacking <color> -> explicit <color rgb="FF000000"/>
      3. Solid <dxf> patternFill with <fgColor> but no valid <bgColor> -> mirror to <bgColor>

    Returns total number of normalized items (0 means no staged rewrite is needed).
    """
    src = Path(source_path)
    if src.suffix.lower() != ".xlsx":
        return 0
    if not src.is_file():
        raise CompatibilityError('XLSX source is not an existing file')
    try:
        with _CheckedZipFile(src) as archive:
            replacements, total = _build_rich_text_replacements(archive)
            style_replacements, style_patched = _build_styles_import_replacements(archive)
            replacements.update(style_replacements)
            total += style_patched
            if total == 0:
                return 0
            dest = Path(target_path) if target_path is not None else src
            _write_replaced_zip(archive, replacements, dest)
            return total
    except CompatibilityError:
        raise
    except (BadZipFile, ET.ParseError, expat.ExpatError, OSError, RuntimeError, ValueError, ZlibError) as exc:
        raise CompatibilityError('XLSX import normalization failed: {}'.format(exc)) from exc


def _collect_defined_names(archive):
    names = set()
    wb_part, _wb_rels_part, _wb_dir = _resolve_workbook_parts(archive)
    if not wb_part:
        return names
    wb_root = _parse_xml(archive.read(wb_part))
    for dn in wb_root.iter(Q + "definedName"):
        name = (dn.get("name") or "").strip()
        if name and not name.startswith("_xlnm."):
            names.add(name.casefold())
    return names


def _without_formula_strings(formula):
    return re.sub(r'''"(?:[^"]|"")*"|'(?:[^']|'')*' ''',
                  lambda match: '' if match.group().startswith('"') else match.group(),
                  formula, flags=re.VERBOSE)


def _complex_list_reference(formula, sheet_name, defined_names):
    reference = formula.lstrip('=').strip()
    if reference.startswith('"') and reference.endswith('"'):
        return False
    if reference.casefold() in defined_names:
        return True
    if '!' not in reference:
        return False
    target = reference.rsplit('!', 1)[0].strip()
    if target.startswith("'") and target.endswith("'"):
        target = target[1:-1].replace("''", "'")
    return target.casefold() != sheet_name.casefold()


def _worksheet_features(archive, part, sheet_name, defined_names):
    result = dict(inline_rich_text=False, external_formula=False, validations=[])
    stack = []
    cell_type = None
    validation = None
    capture = None
    captured = []
    captured_size = 0

    def start(name, attributes):
        nonlocal cell_type, validation, capture, captured, captured_size
        stack.append(name)
        if name == Q + 'c':
            cell_type = attributes.get('t')
        elif name == Q + 'r' and cell_type == 'inlineStr' and Q + 'is' in stack:
            result['inline_rich_text'] = True
        elif name in (Q + 'dataValidation', X14 + 'dataValidation'):
            validation = dict(attributes)
        is_validation_text = validation is not None and (
            name in (Q + 'formula1', XM + 'sqref') or (name == XM + 'f' and X14 + 'formula1' in stack))
        if name == Q + 'f' or is_validation_text:
            capture, captured, captured_size = name, [], 0

    def text(value):
        nonlocal captured_size
        if capture is not None:
            captured_size += len(value)
            if captured_size > CHUNK_BYTES:
                raise CompatibilityLimitError('XLSX formula size limit exceeded')
            captured.append(value)

    def record_formula(name, formula):
        if name == Q + 'f':
            result['external_formula'] = result['external_formula'] or bool(
                _EXTERNAL_LINK_FORMULA_RE.search(_without_formula_strings(formula)))
            return
        if validation is None:
            return
        if name == XM + 'sqref':
            validation['sqref'] = formula
        else:
            validation['formula'] = formula

    def record_validation():
        if validation is None or validation.get('type') != 'list' or len(result['validations']) >= 8:
            return
        formula = validation.get('formula', '')
        if _complex_list_reference(formula, sheet_name, defined_names):
            result['validations'].append('{}({})'.format(sheet_name, validation.get('sqref') or formula))

    def end(name):
        nonlocal cell_type, validation, capture, captured
        if name == capture:
            record_formula(name, ''.join(captured).strip())
            capture, captured = None, []
        if name == Q + 'c':
            cell_type = None
        elif name in (Q + 'dataValidation', X14 + 'dataValidation'):
            record_validation()
            validation = None
        stack.pop()

    _stream_xml(archive, part, start, end, text)
    return result


def scan_online_compatibility_risks(source_path):
    """Detect high-confidence silent-loss OOXML features before/after online import.

    Only flags narrow, high-precision features confirmed to degrade silently
    during Lark Sheets import/export (zero data.extra warning from server) and
    not already mitigated by normalize_for_online_import:
      1. external_links: workbook external link parts or [N]Sheet! formulas
      2. complex_list_data_validation: list DataValidation referencing another
         sheet (contains '!') or a workbook definedName
    """
    src = Path(source_path)
    if src.suffix.lower() != ".xlsx":
        return []
    if not src.is_file():
        raise CompatibilityError('XLSX source is not an existing file')
    risks = []
    try:
        with _CheckedZipFile(src) as archive:
            names = archive.namelist()
            external_parts = [
                part_name
                for part_name in names
                if part_name.startswith("xl/externalLinks/") and part_name.endswith(".xml")
            ]
            defined_names = _collect_defined_names(archive)
            worksheet_parts = _resolve_worksheet_parts(archive)

            ext_formula_sheets = set()
            complex_dv_hits = []

            for part, sheet_name in worksheet_parts:
                features = _worksheet_features(archive, part, sheet_name, defined_names)
                if not external_parts and features['external_formula']:
                    ext_formula_sheets.add(sheet_name)
                complex_dv_hits.extend(features['validations'][:8 - len(complex_dv_hits)])

            if external_parts or ext_formula_sheets:
                risks.append(
                    dict(
                        code="external_links",
                        summary="工作簿含外部工作簿链接公式，在线导入导出可能改写原引用公式（如自动包裹 IFERROR）",
                        details=sorted(external_parts) if external_parts else sorted(ext_formula_sheets),
                    )
                )
            if complex_dv_hits:
                risks.append(
                    dict(
                        code="complex_list_data_validation",
                        summary="工作簿含跨表或命名区域列表型数据验证（下拉规则），在线导入导出后可能丢失",
                        details=complex_dv_hits[:8],
                    )
                )
    except (BadZipFile, ET.ParseError, expat.ExpatError, OSError, RuntimeError, ZlibError) as exc:
        raise CompatibilityError('XLSX compatibility scan incomplete: {}'.format(exc)) from exc
    return risks
