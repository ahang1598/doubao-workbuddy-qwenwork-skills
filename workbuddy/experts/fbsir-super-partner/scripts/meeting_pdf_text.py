"""Verify and repair same-glyph CJK Unicode maps in an internally generated Mac PDF."""
from contextlib import ExitStack
import ctypes as ct
import importlib
from io import BytesIO
import re
from pypdf import PdfReader, PdfWriter

RANGES=re.compile(rb"(?m)^\d+ beginbfrange[ \t]*\r?\n(.*?)^endbfrange",re.S)
TRIPLE=re.compile(rb"<([0-9a-fA-F]{4})>\s*<([0-9a-fA-F]{4})>\s*<([0-9a-fA-F]{4})>")


def compact(s):
    return "".join(s.split())


def aligned_characters(extracted,source):
    actual,wanted=compact(extracted),compact(source)
    if len(actual)!=len(wanted):
        raise ValueError("核对文本与 PDF 的可见字数不同，请检查原件。")
    changes={}
    for a,b in zip(actual,wanted):
        if a==b:continue
        if (not (0x2E80<=ord(a)<=0x2FDF or 0xF900<=ord(a)<=0xFAFF)
                or not 0x3400<=ord(b)<=0x9FFF or a in wanted or changes.get(a,b)!=b):
            raise ValueError("发现无法确认为同一汉字的差异，请检查原件。")
        changes[a]=b
    return changes


def equal_glyphs(family,changes):
    native=importlib.import_module("meeting_macos")
    get=native.function(native.text,"CTFontGetGlyphsForCharacters",ct.c_bool,native.pointer,
                        ct.POINTER(ct.c_uint16),ct.POINTER(ct.c_uint16),native.index)
    allowed={}
    with ExitStack() as res:
        name=native.own(res,native.string(family))
        font=native.own(res,native.font_create(name,12,None))
        for a,b in changes.items():
            pair=(ct.c_uint16*2)(ord(a),ord(b))
            glyphs=(ct.c_uint16*2)()
            if get(font,pair,glyphs,2) and glyphs[0] and glyphs[0]==glyphs[1]:
                allowed[a]=b
    return allowed


def adjust(mapping,source,aligned):
    def rewrite(block):
        lines=block[1].splitlines()
        new=[]
        for line in lines:
            match=TRIPLE.fullmatch(line.strip())
            if not match:
                new.append(line)
                continue
            a,b,dest=(int(x,16) for x in match.groups())
            changed={}
            for glyph in range(a,b+1):
                char=chr(dest+glyph-a)
                if not (0x2E80<=ord(char)<=0x2FDF or 0xF900<=ord(char)<=0xFAFF):
                    continue
                normalized=aligned.get(char)
                if normalized is not None and char not in source and normalized in source:
                    changed[glyph]=ord(normalized)
            if not changed:
                new.append(line)
                continue
            for glyph in range(a,b+1):
                mapped=changed.get(glyph,dest+glyph-a)
                new.append(f"<{glyph:04x}><{glyph:04x}><{mapped:04x}>".encode())
        chunks=[new[i:i+100] for i in range(0,len(new),100)]
        return b"\n".join(str(len(g)).encode()+b" beginbfrange\n"+b"\n".join(g)+b"\nendbfrange" for g in chunks)
    return RANGES.sub(rewrite,mapping)


def restore(literal,pdf,destination):
    reader=PdfReader(pdf)
    if len(reader.pages)!=1:raise ValueError("请提供本机生成的一页稿及其正文。")
    changes=aligned_characters(reader.pages[0].extract_text(),literal)
    writer=PdfWriter(clone_from=reader)
    fonts=writer.pages[0]["/Resources"]["/Font"].values()
    fixed=0
    for ref in fonts:
        font=ref.get_object()
        if "PingFangSC-" not in str(font.get("/BaseFont")) or not font.get("/ToUnicode"):
            continue
        stream=font["/ToUnicode"]
        original=stream.get_data()
        family=str(font["/BaseFont"]).split("+")[-1].lstrip("/")
        corrected=adjust(original,literal,equal_glyphs(family,changes))
        if corrected!=original:
            stream.set_data(corrected)
            fixed+=1
    result=BytesIO()
    writer.write(result)
    result.seek(0)
    recovered=compact(PdfReader(result).pages[0].extract_text())
    if recovered!=compact(literal):
        raise ValueError("逐字回读仍有差异。请以可编辑稿引用原句，并保留原始 PDF。")
    with destination.open("xb") as f:
        f.write(result.getvalue())
    return fixed

