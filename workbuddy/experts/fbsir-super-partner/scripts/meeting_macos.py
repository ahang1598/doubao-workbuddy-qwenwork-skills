"""A4 one-page typesetting with macOS Core Text and Core Graphics."""
import ctypes as ct
from contextlib import ExitStack
from os import fsencode


class TextRange(ct.Structure):
    _fields_ = [("location", ct.c_long), ("length", ct.c_long)]


class Rect(ct.Structure):
    _fields_ = [(name, ct.c_double) for name in ("x", "y", "width", "height")]


def framework(name):
    return ct.CDLL("/System/Library/Frameworks/" + name + ".framework/" + name)


def function(lib, name, result, *arguments):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, arguments
    return fn


pointer, index, number = ct.c_void_p, ct.c_long, ct.c_double
cf, cg, text = (framework(name) for name in ("CoreFoundation", "CoreGraphics", "CoreText"))
release = function(cf, "CFRelease", None, pointer)
string_create = function(cf, "CFStringCreateWithBytes", pointer, pointer, ct.c_char_p, index, ct.c_uint32, ct.c_bool)
string_length = function(cf, "CFStringGetLength", index, pointer)
url_create = function(cf, "CFURLCreateFromFileSystemRepresentation", pointer, pointer, ct.c_char_p, index, ct.c_bool)
dictionary_create = function(cf, "CFDictionaryCreate", pointer, pointer, ct.POINTER(pointer), ct.POINTER(pointer), index, pointer, pointer)
attributed_create = function(cf, "CFAttributedStringCreate", pointer, pointer, pointer, pointer)
font_create = function(text, "CTFontCreateWithName", pointer, pointer, number, pointer)
typesetter_create = function(text, "CTTypesetterCreateWithAttributedString", pointer, pointer)
line_break = function(text, "CTTypesetterSuggestLineBreak", index, pointer, index, number)
line_create = function(text, "CTTypesetterCreateLine", pointer, pointer, TextRange)
line_draw = function(text, "CTLineDraw", None, pointer, pointer)
create_pdf = function(cg, "CGPDFContextCreateWithURL", pointer, pointer, ct.POINTER(Rect), pointer)
begin_page = function(cg, "CGPDFContextBeginPage", None, pointer, pointer)
end_page = function(cg, "CGPDFContextEndPage", None, pointer)
close_pdf = function(cg, "CGPDFContextClose", None, pointer)
release_context = function(cg, "CGContextRelease", None, pointer)
set_position = function(cg, "CGContextSetTextPosition", None, pointer, number, number)
read_pdf = function(cg, "CGPDFDocumentCreateWithURL", pointer, pointer)
number_of_pages = function(cg, "CGPDFDocumentGetNumberOfPages", ct.c_size_t, pointer)
release_pdf = function(cg, "CGPDFDocumentRelease", None, pointer)


def own(stack, value, destructor=release):
    if not value:
        raise ValueError("本机未能排版这份文稿。")
    stack.callback(destructor, value)
    return value


def string(value):
    data = value.encode("utf-8")
    return string_create(None, data, len(data), 0x08000100, False)


def file_url(path):
    data = fsencode(path)
    return url_create(None, data, len(data), False)


def printed_pages(path):
    with ExitStack() as resources:
        url = own(resources, file_url(path))
        document = own(resources, read_pdf(url), release_pdf)
        return number_of_pages(document)


def draw(paragraphs, path):
    width,height=210*72/25.4,297*72/25.4
    margin=72.0
    box=Rect(0,0,width,height)
    with ExitStack() as resources:
        url=own(resources,file_url(path))
        canvas=own(resources,create_pdf(url,ct.byref(box),None),release_context)
        key=pointer.in_dll(text,"kCTFontAttributeName")
        begin_page(canvas,None)
        y=height-margin
        for i,paragraph in enumerate(paragraphs):
            size,leading,after=(18,23,13) if i==0 else (12,17,7.5)
            if not paragraph:
                if y-leading<margin:
                    end_page(canvas)
                    begin_page(canvas,None)
                    y=height-margin
                y-=leading+after
                continue
            with ExitStack() as paragraph_resources:
                def keep(value):
                    return own(paragraph_resources,value)
                family=keep(string("PingFangSC-Semibold" if i==0 else "PingFangSC-Regular"))
                font=keep(font_create(family,size,None))
                attrs=keep(dictionary_create(None,(pointer*1)(key),(pointer*1)(font),1,None,None))
                content=keep(string(paragraph))
                styled=keep(attributed_create(None,content,attrs))
                setter=keep(typesetter_create(styled))
                offset,total=0,string_length(content)
                while offset<total:
                    take=line_break(setter,offset,width-2*margin)
                    if take<=0:raise ValueError("有文字无法在当前页宽内排版。")
                    if y-leading<margin:
                        end_page(canvas)
                        begin_page(canvas,None)
                        y=height-margin
                    with ExitStack() as line_resources:
                        line=own(line_resources,line_create(setter,TextRange(offset,take)))
                        set_position(canvas,margin,y-size)
                        line_draw(line,canvas)
                    y-=leading
                    offset+=take
            y-=after
        end_page(canvas)
        close_pdf(canvas)
