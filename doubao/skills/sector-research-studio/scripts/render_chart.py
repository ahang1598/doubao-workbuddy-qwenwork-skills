#!/usr/bin/env python3
"""Generate compact, semantic-color SVGs from a task's actual chart input."""
import argparse
import hashlib
from decimal import Decimal, ROUND_HALF_UP, localcontext
from html import escape
import json
import math
from pathlib import Path
import re
import unicodedata

W = 720
INK, MUTED, GRID = "#24343d", "#62737b", "#dfe8eb"
PALETTES = {
    "editorial": ("#4267a7", "#278b85", "#cc9140", "#9369a6", "#c26c67", "#8296a3"),
    "cool": ("#286b9a", "#3b8b89", "#7563a4", "#b26378", "#8a7946", "#78858d"),
    "warm": ("#b56932", "#9f516c", "#367c83", "#666da1", "#78874a", "#78858d"),
}


def canvas_width(data):
    value = data.get("width", W)
    if type(value) is not int or not 480 <= value <= 1200:
        raise ValueError("width must be an integer from 480 to 1200")
    return value


def text(x, y, value, size=14, fill=INK, anchor="start", weight="400"):
    return (f'<text x="{x:.4f}" y="{y:.4f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')


def number(value, signed=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("values must be JSON numbers")
    value = float(value)
    if not math.isfinite(value) or abs(value) > 1e15 or (not signed and value < 0):
        raise ValueError("finite values required; negative values only in bar or matrix")
    return value


def label(value, maximum=24):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"nonempty text required; at most {maximum} characters")
    return value


def wrap_text(value, width, size, maximum=96):
    """Preserve complete labels; wrap by approximate rendered character width."""
    value = label(value, maximum)
    lines, line, used = [], "", 0
    for char in value:
        advance = size * (1 if unicodedata.east_asian_width(char) in "WF" else .58)
        if char == "\n" or (line and used + advance > width):
            lines.append(line)
            line, used = "", 0
            if char == "\n":
                continue
        line += char
        used += advance
    if line:
        lines.append(line)
    return lines or [""]


def fmt(value, digits=None):
    places = 2 if digits is None else digits
    if type(places) is not int or not 0 <= places <= 8:
        raise ValueError("digits must be an integer from 0 to 8")
    with localcontext() as ctx:
        ctx.prec = 40
        rounded = Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    if rounded == 0 and value != 0:
        result = f"{value:.2g}"
    else:
        result = format(abs(rounded) if rounded == 0 else rounded, f",.{places}f")
        if digits is None and "." in result:
            result = result.rstrip("0").rstrip(".")
    if len(result) > 10:
        raise ValueError("number label too wide; use a clearly disclosed larger unit")
    return result


def color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("colors must use #RRGGBB")
    return value


def mix(a, b, proportion):
    a, b = color(a), color(b)
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-proportion)+int(b[i:i+2],16)*proportion):02x}"
                         for i in (1, 3, 5))


def palette(data):
    name = data.get("palette", "editorial")
    if name not in PALETTES:
        raise ValueError("palette must be editorial, cool or warm")
    mapping = data.get("color_map", {})
    if not isinstance(mapping, dict):
        raise ValueError("color_map must map group names to colors")
    for key, value in mapping.items():
        label(key, 32)
        color(value)
    return PALETTES[name]


def item_color(data, item, index):
    colors = palette(data)
    if "color" in item:
        return color(item["color"])
    if "group" in item:
        group = label(item["group"], 32)
        mapping = data.get("color_map", {})
        if group not in mapping:
            raise ValueError(f"provide color_map entry for group {group}")
        return color(mapping[group])
    return colors[index % len(colors)]


def color_mode(data, values):
    mode = data.get('color_mode','auto')
    if mode == 'auto':
        if min(values) < 0:
            return 'diverging'
        if all(re.fullmatch(r'\d{4}(?:年)?[FfEe]?', item['label']) for item in data['items']):
            return 'single'
        return 'category'
    return mode


def header(data):
    if not data.get("show_header", True):
        return [], 12
    width = W if data["type"] == "flow" else canvas_width(data)
    titles = wrap_text(data["title"], width-40, 19, 28)
    parts = [text(20, 28+i*24, line, 19, weight="600") for i,line in enumerate(titles)]
    y = 28+len(titles)*24
    scopes = wrap_text(data["scope"], width-40, 12, 96)
    for line in scopes:
        parts.append(text(20, y, line, 12, MUTED))
        y += 17
    if data["type"] != "flow":
        parts.append(text(width-20, y, label(data["unit"], 18), 12, MUTED, "end"))
        y += 18
    return parts, y+8


def nice_max(value):
    if value <= 0:
        return 1
    exponent = 10 ** math.floor(math.log10(value))
    for factor in (1, 2, 2.5, 4, 5, 8, 10):
        if factor*exponent >= value:
            return factor*exponent
    return 10*exponent


def horizontal_axis(parts, left, right, top, bottom, minimum, maximum, digits=None):
    for i in range(5):
        value = minimum+(maximum-minimum)*i/4
        x = left+(right-left)*i/4
        parts.append(f'<path d="M{x:.5f},{top-6}V{bottom}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(text(x, bottom+19, fmt(value, digits), 11.5, MUTED, "middle"))


def bar(data):
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 14:
        raise ValueError("bar requires 1–14 items")
    values = [number(item["value"], signed=True) for item in items]
    minimum = number(data.get("scale_min", -nice_max(-min(values)) if min(values)<0 else 0), True)
    maximum = number(data.get("scale_max", nice_max(max(values))), True)
    if minimum > min(min(values), 0) or maximum < max(max(values), 0) or maximum <= minimum:
        raise ValueError("scale must cover all values and zero")
    parts, top = header(data)
    width = canvas_width(data)
    left, right = (140 if width < W else 170), width-105
    labels = [wrap_text(item["label"], left-25, 14) for item in items]
    steps = [max(31, len(lines)*17+8) for lines in labels]
    bottom = top+sum(steps)
    horizontal_axis(parts, left, right, top, bottom, minimum, maximum, data.get("axis_digits"))
    zero = left-minimum/(maximum-minimum)*(right-left)
    parts.append(f'<path d="M{zero:.6f},{top-6}V{bottom}" stroke="{MUTED}" stroke-width="1"/>')
    mode = color_mode(data, values)
    if mode not in {"category", "sequential", "diverging", "highlight", "single"}:
        raise ValueError("invalid color_mode")
    suffix = str(data.get("value_suffix", ""))
    if len(suffix)>8:
        raise ValueError("value_suffix too long")
    extent = max(abs(v) for v in values) or 1
    for i, item in enumerate(items):
        value, y = values[i], top+sum(steps[:i])+(steps[i]-21)/2
        c = item_color(data, item, i)
        if mode == "sequential" and "color" not in item and "group" not in item:
            c = mix("#eff4f5", palette(data)[0], abs(value)/extent)
        elif mode == "diverging" and "color" not in item and "group" not in item:
            c = palette(data)[0] if value>=0 else palette(data)[1]
        elif mode == "highlight" and "color" not in item and "group" not in item:
            c = palette(data)[0] if item.get("highlight") else "#9aa5af"
        elif mode == "single":
            c = item_color(data, item, 0)
        end = left+(value-minimum)/(maximum-minimum)*(right-left)
        label_top = y+15-(len(labels[i])-1)*8.5
        for j, line in enumerate(labels[i]):
            parts.append(text(left-12, label_top+j*17, line, 14, anchor="end"))
        parts.append(f'<rect x="{min(zero,end):.6f}" y="{y+1}" width="{abs(end-zero):.6f}" height="21" rx="2" fill="{c}"/>')
        # Put all numeric labels in a stable column, including negative values.
        value_label = fmt(value, data.get("value_digits"))+suffix
        if len(value_label)>12:
            raise ValueError("bar value label too wide; disclose a larger unit or shorter suffix")
        parts.append(text(right+12, y+16, value_label, 13, weight="600"))
    return parts, bottom+34


def render_bar_html(data):
    """Responsive bars or intervals with native text and a common linear scale."""
    label(data["title"], 28)
    label(data["scope"], 96)
    label(data["unit"], 18)
    items = data["items"]
    interval = data["type"] == "range"
    limit = 12 if interval else 14
    if not isinstance(items, list) or not 1 <= len(items) <= limit:
        raise ValueError(f"{data['type']} requires 1–{limit} items")
    lows = [number(item['low']) for item in items] if interval else []
    values = [number(item['high']) if interval else number(item["value"], signed=True) for item in items]
    if interval and any(a > b for a,b in zip(lows,values)):
        raise ValueError("range low exceeds high")
    minimum = number(data.get("scale_min", -nice_max(-min(values)) if min(values) < 0 else 0), True)
    maximum = number(data.get("scale_max", nice_max(max(values))), True)
    if minimum > min(min(values), 0) or maximum < max(max(values), 0) or maximum <= minimum:
        raise ValueError("scale must cover all values and zero")
    mode = color_mode(data, values)
    if mode not in {"category", "sequential", "diverging", "highlight", "single"}:
        raise ValueError("invalid color_mode")
    suffix = str(data.get("value_suffix", "%" if data["unit"] == "%" else ""))
    if len(suffix) > 8:
        raise ValueError("value_suffix too long")
    zero = -minimum / (maximum-minimum) * 100
    extent = max(abs(v) for v in values) or 1
    axis = ('<div class="bar-axis" aria-hidden="true"><span></span><span class="bar-scale">'
            f'<span>{fmt(minimum,data.get("axis_digits"))}</span><span>{fmt(maximum,data.get("axis_digits"))}</span>'
            '</span><span></span></div>')
    split_at = (len(items)+1)//2 if len(items) >= 6 else None
    parts = ['<div class="bar-columns"><div class="bar-column"><ul class="bar-rows" role="list">']
    for i, item in enumerate(items):
        if i == split_at:
            parts.append('</ul>'+axis+'</div><div class="bar-column"><ul class="bar-rows" role="list">')
        v = values[i]
        c = item_color(data, item, i if mode == "category" else 0)
        if mode == "diverging" and "color" not in item and "group" not in item:
            c = palette(data)[0 if v >= 0 else 1]
        elif mode == "sequential" and "color" not in item and "group" not in item:
            c = mix("#cedde2", palette(data)[0], abs(v)/extent)
        elif mode == "highlight" and "color" not in item and "group" not in item:
            c = palette(data)[0] if item.get("highlight") else "#94a9b2"
        end = (v-minimum)/(maximum-minimum)*100
        start = (lows[i]-minimum)/(maximum-minimum)*100 if interval else zero
        if data['type'] == 'dot':
            start = end
        value_label = (fmt(lows[i],data.get('value_digits'))+'–' if interval else '') + fmt(v, data.get("value_digits")) + suffix
        shape = 'bar-fill interval-fill' if interval else 'bar-fill dot-fill' if data['type'] == 'dot' else 'bar-fill'
        parts.append(f'<li class="bar-row"><span class="bar-label">{escape(label(item["label"],96))}</span>'
                     f'<span class="bar-track" aria-hidden="true"><span class="{shape}" '
                     f'style="--bar-start:{min(start,end):.8f}%;--bar-width:{abs(end-start):.8f}%;--bar-color:{c}"></span>')
        if minimum < 0:
            parts.append(f'<span class="bar-zero" style="--bar-zero:{zero:.8f}%"></span>')
        parts.append(f'</span><span class="bar-value">{escape(value_label)}</span></li>')
    parts.append('</ul>'+axis+'</div></div>')
    return ''.join(parts)


def render_composition_html(data):
    """Show explicitly supplied parts of a common total as a ring or stack."""
    items = data['items']
    if not isinstance(items,list) or not 2 <= len(items) <= 12:
        raise ValueError('composition requires 2–12 mutually exclusive parts')
    values = [number(item['value']) for item in items]
    total = number(data.get('total',sum(values)))
    if total <= 0 or sum(values) > total+max(total,1)*1e-9:
        raise ValueError('composition needs a positive total covering all parts')
    layout = data.get('layout','ring' if len(items)<=5 else 'stack')
    if layout not in {'ring','stack'}:
        raise ValueError('composition layout must be ring or stack')
    pieces = [(label(item['label'],96),v,item_color(data,item,i)) for i,(item,v) in enumerate(zip(items,values))]
    remainder = total-sum(values)
    if remainder > max(total,1)*1e-9:
        pieces.append(('未列示差额',remainder,'#dce5e8'))
    percentages = [v/total*100 for _,v,_ in pieces]
    suffix = '%' if data['unit']=='%' else ''
    segments, stops, cursor = [], [], 0
    for (name,v,c),proportion in zip(pieces,percentages):
        stops.append(f'{c} {cursor:.8f}% {cursor+proportion:.8f}%')
        segments.append(f'<span style="width:{proportion:.8f}%;background:{c}" title="{escape(name,quote=True)}"></span>')
        cursor += proportion
    parts = [f'<div class="composition composition-layout-{layout}">']
    if layout == 'ring':
        parts.append('<div class="composition-wheel" aria-hidden="true" style="background:conic-gradient('+','.join(stops)+')">'
                     f'<span><small>总量</small><strong>{fmt(total,data.get("value_digits"))}{suffix}</strong></span></div>')
    else:
        parts.append('<div class="composition-stack" aria-hidden="true">'+''.join(segments)+'</div>')
    parts.append('<ul class="composition-legend" role="list">')
    for name,v,c in pieces:
        parts.append(f'<li><span class="color-key" style="background:{c}" aria-hidden="true"></span>'
                     f'<span>{escape(name)}</span><strong>{fmt(v,data.get("value_digits"))}{suffix}</strong></li>')
    parts.append('</ul></div>')
    return ''.join(parts)


def render_matrix_html(data):
    """A labelled numeric matrix with native text, colors and optional baseline."""
    rows, columns, values = data['row_labels'], data['column_labels'], data['values']
    if not 1 <= len(rows) <= 8 or not 1 <= len(columns) <= 6:
        raise ValueError("matrix requires 1–8 rows and 1–6 columns")
    rows = [label(v,10) for v in rows]
    columns = [label(v,8) for v in columns]
    if len(values) != len(rows) or any(len(v) != len(columns) for v in values):
        raise ValueError("matrix dimensions differ")
    values = [[number(v,True) for v in row] for row in values]
    known = [v for row in values for v in row]
    lo,hi = min(known),max(known)
    center = number(data['center'],True) if 'center' in data else None
    baseline = data.get('baseline')
    if baseline is not None and (not isinstance(baseline,list) or len(baseline)!=2
        or any(type(x) is not int for x in baseline)
        or not 0<=baseline[0]<len(rows) or not 0<=baseline[1]<len(columns)):
        raise ValueError("baseline must be a valid [row,column] index")
    parts = [f'<div class="table-scroll matrix-scroll" tabindex="0" role="region" aria-label="{escape(data["title"],quote=True)}">'
             f'<table class="matrix-table" style="min-width:{120+len(columns)*78}px"><thead><tr><td></td>']
    for v in columns:
        parts.append(f'<th scope="col">{escape(v)}</th>')
    parts.append('</tr></thead><tbody>')
    for i,row in enumerate(rows):
        parts.append(f'<tr><th scope="row">{escape(row)}</th>')
        for j,v in enumerate(values[i]):
            if center is None:
                c = mix('#edf3f5',palette(data)[0],(v-lo)/(hi-lo) if hi!=lo else .35)
            else:
                extent = max(abs(hi-center),abs(lo-center)) or 1
                c = mix('#f5f4ef',palette(data)[0 if v>=center else 1],abs(v-center)/extent)
            foreground = '#fff' if sum(int(c[k:k+2],16) for k in (1,3,5))/3<145 else INK
            selected = ' class="matrix-baseline"' if baseline == [i,j] else ''
            parts.append(f'<td{selected} style="background:{c};color:{foreground}">{fmt(v,data.get("value_digits"))}</td>')
        parts.append('</tr>')
    parts.append('</tbody></table></div><p class="matrix-key">色阶：'+fmt(lo,data.get('value_digits'))+' 至 '+fmt(hi,data.get('value_digits')))
    if center is not None:
        parts.append('；中心 '+fmt(center,data.get('value_digits')))
    if baseline is not None:
        parts.append('；边框为基准')
    parts.append('</p>')
    return ''.join(parts)


def time_positions(data, labels):
    """Use explicit coordinates, or preserve spacing between numeric years."""
    positions = data.get("x_values")
    if positions is None and all(re.fullmatch(r'\d{4}[FfEe]?', v) for v in labels):
        positions = [int(v[:4]) for v in labels]
    if positions is None:
        return list(range(len(labels)))
    if not isinstance(positions, list) or len(positions) != len(labels):
        raise ValueError("x_values must match labels")
    positions = [number(v, True) for v in positions]
    if any(b <= a for a, b in zip(positions, positions[1:])):
        raise ValueError("x_values must increase")
    return positions


def line(data):
    labels, series = data["labels"], data["series"]
    if not isinstance(labels, list) or not 2 <= len(labels) <= 9:
        raise ValueError("line requires 2–9 same-frequency time labels")
    labels = [label(x, 7) for x in labels]
    if not isinstance(series, list) or not 1 <= len(series) <= 4:
        raise ValueError("line requires 1–4 series")
    rows = []
    for item in series:
        label(item["name"], 16)
        if len(item["values"]) != len(labels):
            raise ValueError("labels and values lengths differ")
        rows.append([None if v is None else number(v) for v in item["values"]])
    known = [v for row in rows for v in row if v is not None]
    if not known:
        raise ValueError("line has no values")
    maximum = number(data.get("y_max", nice_max(max(known))))
    if maximum<=0 or maximum<max(known):
        raise ValueError("y_max must cover values")
    forecast = data.get("forecast_from")
    if forecast is not None and (type(forecast) is not int or not 1<=forecast<len(labels)):
        raise ValueError("forecast_from must be an index from 1 to the last point")
    parts, top = header(data)
    width = canvas_width(data)
    if len(series) > 1:
        legend_rows = []
        for index, item in enumerate(series):
            legend_rows.append(wrap_text(item['name'], (width-32)/2-36, 12, 16))
        row_y = top + 12
        for row in range((len(series)+1)//2):
            for index in range(row*2, min(row*2+2, len(series))):
                x = 10+(index%2)*(width-20)/2
                c = item_color(data,series[index],index)
                parts.append(f'<path d="M{x},{row_y-4}h18" stroke="{c}" stroke-width="3"/>')
                for j, name in enumerate(legend_rows[index]):
                    parts.append(text(x+26,row_y+j*15,name,12,MUTED))
            row_y += max(len(lines) for lines in legend_rows[row*2:row*2+2])*15+8
        top = row_y+6
    else:
        top += 10
    left, right, bottom = 48, width-60, top+(150 if width < 560 else 172 if width < 800 else 205)
    positions = time_positions(data, labels)
    xs = [left+(right-left)*(v-positions[0])/(positions[-1]-positions[0]) for v in positions]
    if forecast is not None:
        x = xs[forecast]
        parts.append(f'<rect x="{x}" y="{top}" width="{right-x}" height="{bottom-top}" fill="#f0f3ed"/>')
        parts.append(text(x+5, top+13, "预测", 11, MUTED))
    target = maximum/4
    base = 10**math.floor(math.log10(target))
    step = min((base*v for v in (1,2,2.5,5,10)), key=lambda v:abs(v-target))
    ticks = [i*step for i in range(math.floor(maximum/step)+1)]
    if maximum-ticks[-1] > step*.4:
        ticks.append(maximum)
    for v in ticks:
        y = bottom-(bottom-top)*v/maximum
        parts.append(f'<path d="M{left},{y}H{right}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(text(left-9,y+4,fmt(v,data.get("axis_digits")),12,MUTED,"end"))
    gaps = [b-a for a,b in zip(xs,xs[1:])]
    label_lines = [wrap_text(name,max(25,min(gaps[max(0,i-1):min(len(gaps),i+1)])-5),12,7) for i,name in enumerate(labels)]
    for i, lines in enumerate(label_lines):
        for j,name in enumerate(lines):
            parts.append(text(xs[i], bottom+22+j*15, name, 12, MUTED, "middle"))
    label_extra = (max(map(len,label_lines))-1)*14
    endpoints = []
    for index, item in enumerate(series):
        c = item_color(data, item, index)
        points = [None if v is None else (xs[i], bottom-v/maximum*(bottom-top)) for i,v in enumerate(rows[index])]
        for i in range(1,len(points)):
            if points[i-1] is None or points[i] is None:
                continue
            a,b = points[i-1],points[i]
            dash = ' stroke-dasharray="5 4"' if forecast is not None and i>=forecast else ""
            parts.append(f'<path d="M{a[0]:.6f},{a[1]:.6f}L{b[0]:.6f},{b[1]:.6f}" fill="none" stroke="{c}" stroke-width="2.8" stroke-linecap="round"{dash}/>')
        for point in points:
            if point:
                parts.append(f'<circle cx="{point[0]:.6f}" cy="{point[1]:.6f}" r="3.4" fill="#ffffff" stroke="{c}" stroke-width="2"/>')
        if points[-1] is not None:
            endpoints.append((points[-1][1],c,fmt(rows[index][-1],data.get('value_digits'))))
    endpoints.sort()
    ys = [min(bottom-3,max(top+10,y)) for y,_,_ in endpoints]
    for i in range(1,len(ys)):
        ys[i] = max(ys[i],ys[i-1]+17)
    if ys and ys[-1] > bottom:
        shift = ys[-1]-bottom
        ys = [y-shift for y in ys]
    for (original,c,value),y in zip(endpoints,ys):
        if abs(y-original)>5:
            parts.append(f'<path d="M{right+4},{original}L{right+11},{y-4}" stroke="{c}" fill="none"/>')
        parts.append(text(right+14,y,value,13,c,weight='650'))
    return parts,bottom+34+label_extra


def ranges(data):
    items = data["items"]
    if not isinstance(items,list) or not 1<=len(items)<=12:
        raise ValueError("range requires 1–12 items")
    values = [(number(i["low"]),number(i["high"])) for i in items]
    if any(a>b for a,b in values):
        raise ValueError("range low exceeds high")
    maximum = number(data.get("scale_max", nice_max(max(b for _,b in values))))
    if maximum<=0 or maximum<max(b for _,b in values):
        raise ValueError("scale_max must cover interval endpoints")
    parts,top = header(data)
    width = canvas_width(data)
    left,right = (140 if width < W else 170),width-115
    labels = [wrap_text(item["label"], left-25, 14) for item in items]
    steps = [max(35, len(lines)*17+8) for lines in labels]
    bottom = top+sum(steps)
    horizontal_axis(parts,left,right,top,bottom,0,maximum,data.get("axis_digits"))
    for index,item in enumerate(items):
        low,high = values[index]
        x1,x2 = left+low/maximum*(right-left),left+high/maximum*(right-left)
        y = top+sum(steps[:index])+steps[index]/2
        c = item_color(data,item,index)
        for j, line in enumerate(labels[index]):
            parts.append(text(left-12,y+4-(len(labels[index])-1)*8.5+j*17,line,14,anchor="end"))
        parts.append(f'<path d="M{x1:.6f},{y}H{x2:.6f}" stroke="{c}" stroke-width="12" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{x1}" cy="{y}" r="3" fill="#ffffff" stroke="{c}"/>')
        parts.append(f'<circle cx="{x2}" cy="{y}" r="3" fill="#ffffff" stroke="{c}"/>')
        value_label = fmt(low, data.get("value_digits"))+"–"+fmt(high, data.get("value_digits"))
        if len(value_label)>14:
            raise ValueError("interval label too wide; disclose a larger unit")
        parts.append(text(right+13,y+4,value_label,12,weight="600"))
    return parts,bottom+34


def matrix(data):
    rows,columns,values = data["row_labels"],data["column_labels"],data["values"]
    if not 1<=len(rows)<=8 or not 1<=len(columns)<=6:
        raise ValueError("matrix requires 1–8 rows and 1–6 columns")
    rows,columns = [label(x,10) for x in rows],[label(x,8) for x in columns]
    if len(values)!=len(rows) or any(len(row)!=len(columns) for row in values):
        raise ValueError("matrix dimensions differ")
    values = [[number(v,True) for v in row] for row in values]
    known = [v for row in values for v in row]
    lo,hi = min(known),max(known)
    center = number(data["center"],True) if "center" in data else None
    baseline = data.get("baseline")
    if baseline is not None and (not isinstance(baseline,list) or len(baseline)!=2
        or any(type(x) is not int for x in baseline)
        or not 0<=baseline[0]<len(rows) or not 0<=baseline[1]<len(columns)):
        raise ValueError("baseline must be a valid [row,column] index")
    parts,top = header(data)
    left,span,step = 145,canvas_width(data)-165,39
    cell = span/len(columns)
    for i,column in enumerate(columns):
        parts.append(text(left+cell*(i+.5),top+4,column,12,MUTED,"middle"))
    for i,row in enumerate(rows):
        y = top+15+i*step
        parts.append(text(left-12,y+24,row,13,anchor="end"))
        for j,value in enumerate(values[i]):
            if center is None:
                c = mix("#f1f5f6",palette(data)[0],(value-lo)/(hi-lo) if hi!=lo else .35)
            else:
                extent = max(abs(hi-center),abs(lo-center)) or 1
                c = mix("#f5f5f2",palette(data)[0 if value>=center else 1],abs(value-center)/extent)
            rgb = [int(c[k:k+2],16) for k in (1,3,5)]
            fill = "#ffffff" if sum(rgb)/3<145 else INK
            x = left+j*cell
            selected = baseline==[i,j]
            parts.append(f'<rect x="{x+1:.5f}" y="{y+1}" width="{cell-2:.5f}" height="{step-2}" fill="{c}" stroke="{INK if selected else "#ffffff"}" stroke-width="{2 if selected else 1}"/>')
            parts.append(text(x+cell/2,y+24,fmt(value, data.get("value_digits")),13,fill,"middle","600" if selected else "400"))
    bottom = top+15+len(rows)*step
    description = f"结果色阶：{fmt(lo, data.get('value_digits'))} 至 {fmt(hi, data.get('value_digits'))}"
    if center is not None:
        description += f"；中心 {fmt(center, data.get('value_digits'))}"
    if baseline is not None:
        description += "；边框为基准"
    parts.append(text(20,bottom+23,description,11.5,MUTED))
    return parts,bottom+39


def flow(data,marker):
    nodes,edges = data["nodes"],data["edges"]
    if not isinstance(nodes,list) or not 2<=len(nodes)<=5 or len(edges)!=len(nodes)-1:
        raise ValueError("flow requires 2–5 nodes with adjacent relationship labels")
    parts,top = header(data)
    parts.append(f'<defs><marker id="{marker}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0L7,3.5L0,7Z" fill="{MUTED}"/></marker></defs>')
    y = top
    for index,item in enumerate(nodes):
        title_lines = wrap_text(item["label"], 154, 14)
        details = wrap_text(item["detail"], 476, 13, 160) if item.get("detail") else []
        box_height = 18 + max(len(title_lines)*18, len(details)*17)
        c = item_color(data,item,index)
        parts.append(f'<rect x="12" y="{y}" width="696" height="{box_height}" rx="3" fill="{mix(c,"#ffffff",.93)}" stroke="{c}"/>')
        for j,line in enumerate(title_lines):
            parts.append(text(26,y+22+j*18,line,14,weight="600"))
        for j,line in enumerate(details):
            parts.append(text(210,y+22+j*17,line,13,MUTED))
        if index<len(edges):
            edge_lines = wrap_text(edges[index], 620, 11.5)
            gap = max(28,len(edge_lines)*15+8)
            parts.append(f'<path d="M32,{y+box_height+3}v{gap-6}" stroke="{MUTED}" stroke-width="1.5" marker-end="url(#{marker})"/>')
            for j,line in enumerate(edge_lines):
                parts.append(text(48,y+box_height+18+j*15,line,11.5,MUTED))
            y += box_height+gap
        else:
            y += box_height
    return parts,y+12


def render_flow_html(data):
    """Build a responsive qualitative chain with normal-size selectable text."""
    nodes, edges = data["nodes"], data["edges"]
    if not 2 <= len(nodes) <= 5 or len(edges) != len(nodes)-1:
        raise ValueError("flow requires 2–5 nodes with adjacent relationship labels")
    layout = data.get('layout','chain')
    if layout not in {'chain','timeline'}:
        raise ValueError('flow layout must be chain or timeline')
    parts = [f'<ol class="flow-chain flow-{layout}" style="--flow-count:{len(nodes)}" role="list">']
    for index, item in enumerate(nodes):
        title = label(item["label"], 96)
        detail = label(item["detail"], 160) if item.get("detail") else ""
        c = item_color(data, item, index)
        parts.append(f'<li class="flow-step" style="--flow-step:{index+1};--node-color:{c};--node-bg:{mix(c,"#ffffff",.94)}">'
                     f'<div class="flow-node" data-step="{index+1:02d}"><strong>{escape(title)}</strong>')
        if detail:
            parts.append(f'<p>{escape(detail)}</p>')
        parts.append('</div>')
        if index < len(edges):
            parts.append('<div class="flow-edge"><span class="flow-arrow" aria-hidden="true"></span>'
                         f'<span>{escape(label(edges[index],96))}</span></div>')
        parts.append('</li>')
    return ''.join(parts) + '</ol>'


def render(data):
    for key in ("title","scope"):
        label(data[key],96 if key=="scope" else 18 if key=="unit" else 28)
    if data["type"] != "flow":
        label(data["unit"],18)
    if "show_header" in data and type(data["show_header"]) is not bool:
        raise ValueError("show_header must be boolean")
    palette(data)
    width = W if data["type"] == "flow" else canvas_width(data)
    digest = hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]
    prefix = "chart-"+digest
    kind = data["type"]
    if kind=="bar":
        parts,height = bar(data)
    elif kind=="line":
        parts,height = line(data)
    elif kind=="range":
        parts,height = ranges(data)
    elif kind=="matrix":
        parts,height = matrix(data)
    elif kind=="flow":
        parts,height = flow(data,prefix+"-arrow")
    else:
        raise ValueError("type must be bar, line, range, matrix or flow")
    desc = f"{data['title']}；{data['scope']}"
    if kind != "flow":
        desc += f"；单位：{data['unit']}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{prefix}-title {prefix}-desc" '
            f'viewBox="0 0 {width} {height}" width="100%" '
            'font-family="system-ui,Segoe UI,Microsoft YaHei,sans-serif">'
            f'<title id="{prefix}-title">{escape(data["title"])}</title>'
            f'<desc id="{prefix}-desc">{escape(desc)}</desc>'
            f'<rect width="{width}" height="{height}" fill="{"#ffffff" if data.get("show_header",True) else "none"}"/>'
            +"".join(parts)+"</svg>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("output must not overwrite input")
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        svg = render(data)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(svg, encoding="utf-8")
        print(str(args.output))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
