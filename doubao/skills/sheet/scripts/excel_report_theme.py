"""Adapt the designer color engine to the workbook component color roles."""
import colorsys
import json
from openpyxl.packaging.custom import StringProperty
from functools import lru_cache

try:
    from .excel_theme_engine import theme
    from .excel_theme_engine.studio import SERIES_PRESETS, StudioTheme, make_theme
except ImportError:
    from excel_theme_engine import theme
    from excel_theme_engine.studio import SERIES_PRESETS, StudioTheme, make_theme

LEGACY_PRESETS = {
    '深青': {'primary': '0F766E'},
    '稳妥蓝': {'primary': '2563EB'},
    '陶土暖': {'primary': 'C2512B'},
    '墨黑': {'primary': '1C1917', 'secondary': 'C2410C'},
    '深色': {'primary': '0E7490', 'secondary': 'F97316', 'mode': 'dark'},
}

DEFAULT_REPORT_THEME = "晴空明蓝"
THEME_PROPERTY = "websheet-theme"
_PRESET_KEYS = {
    "晴空明蓝": ("vivid", "blue"), "深海藏青": ("vivid", "navy"), "青松柠绿": ("vivid", "teal"),
    "湖蓝珊瑚": ("vivid", "lagoon"), "森氧鲜绿": ("vivid", "green"), "薰衣草紫": ("vivid", "lilac"),
    "焦糖暖棕": ("vivid", "caramel"), "石墨灰": ("vivid", "graphite"),
    "简约暖橙": ("soft", "simple"), "苔原橄榄": ("soft", "moss"), "豆沙玫瑰": ("soft", "rose"), "墨蓝灰": ("soft", "ink"),
}
# 旧预设名映射到气质最近的新预设，旧调用照常能跑。
PRESET_ALIASES = {"清透翠青": "湖蓝珊瑚", "暖阳明黄": "焦糖暖棕", "活力暖橙": "简约暖橙", "朱砂正红": "豆沙玫瑰",
                  "星云靛紫": "薰衣草紫", "珊瑚粉": "豆沙玫瑰", "雾蓝": "晴空明蓝"}
PRESETS = {
    name: dict(zip(("primary", "secondary", "tertiary"), SERIES_PRESETS[style][key][:3]), style=style)
    for name, (style, key) in _PRESET_KEYS.items()
}
PRESETS["石墨灰"].update(secondary=None, tertiary=None)  # 灰色只给主色，数据色走石板灰，其余系列由邻近色算法生成


def resolve_name(name):
    return PRESET_ALIASES.get(name, name) if isinstance(name, str) else name


def _soft(value, light, saturation):
    rgb = [int(value[i:i+2], 16)/255 for i in (0, 2, 4)]
    h, l, s = colorsys.rgb_to_hls(*rgb)
    return ''.join('{:02X}'.format(round(c*255)) for c in colorsys.hls_to_rgb(h, max(l, light), min(s, saturation)))


class ReportColors(dict):
    def __init__(self, colors, designer, config):
        super().__init__(colors)
        self.designer = designer
        self.config = config


def report_colors(designer, label, config=None):
    t = designer
    r = t.roles
    if t.mode == 'dark':
        a, b = r['accent-subtle'], r['surface']
        input_bg = ''.join('{:02X}'.format(round(int(a[i:i+2],16)*.38+int(b[i:i+2],16)*.62)) for i in (0,2,4))
        tint = a
    else:
        input_bg, tint = _soft(r['accent-subtle'], .955, .6), _soft(r['accent-subtle'], .905, .55)
    if isinstance(t, StudioTheme):
        tint = r['accent-subtle']
    mapping = {'ink':'text','muted':'text-3','paper':'surface','stripe':'canvas',
               'title_fill':'surface-sunken','title_text':'text','accent':'accent-text',
               'header':'accent-subtle','header_text':'on-accent-subtle','line':'border-strong',
               'table_line':'border','secondary_header':'accent-subtle','secondary_header_text':'on-accent-subtle',
               'positive':'success-text','negative':'danger-text','warning':'warning-subtle','warning_text':'warning-text'}
    item = {key:'#'+r[role] for key,role in mapping.items()}
    item.update({role:'#'+value for role,value in r.items() if role not in item})
    div3 = t.diverging(3)
    item.update(label=label, input='#'+r['accent-text'], input_fill='#'+input_bg,
                tint='#'+tint, group='#'+tint, subtotal='#'+tint, result='#'+tint,
                subtotal_text='#'+r['text'], result_text='#'+r['text'],
                data_fill='#'+r['surface'], data_accent_fill='#'+input_bg,
                series=['#'+x for x in t.categorical(14 if isinstance(t, StudioTheme) else 8)],
                heat_low='#'+div3[0]['bg'], heat_mid='#'+div3[1]['bg'],
                heat_high='#'+div3[2]['bg'], sequential_high='#'+t.sequential(3)[-1]['bg'])
    if isinstance(t, StudioTheme):
        item["series_mode"] = t.series
    return ReportColors(item, designer, config if config is not None else {"theme": label})


@lru_cache(maxsize=64)
def _build_workbook_theme(label, config_items, params_items, use_legacy):
    params = dict(params_items)
    designer = theme(**params) if use_legacy else make_theme(**params)
    return report_colors(designer, label, dict(config_items))


def workbook_theme(name=DEFAULT_REPORT_THEME, *, primary=None, secondary=None, tertiary=None,
                   mode=None, style=None, series=None):
    name = resolve_name(name)
    options = {k: v for k, v in dict(primary=primary, secondary=secondary, tertiary=tertiary,
                                     mode=mode, style=style, series=series).items() if v is not None}
    if not options or (options == {"mode": "light"} and LEGACY_PRESETS.get(name, {}).get("mode") != "dark"):
        return name
    if name == "financial" or isinstance(name, ReportColors):
        raise ValueError("use the supplied theme as-is, or select a designer preset or a brand color")
    if primary is None and name not in PRESETS and name not in LEGACY_PRESETS:
        raise ValueError("theme options require a designer preset or a primary brand color")
    config = dict(options) if primary is not None else dict(options, theme=name)
    use_legacy = primary is None and name in LEGACY_PRESETS and style is None and series is None
    base = {} if primary is not None else dict(PRESETS[name] if name in PRESETS else LEGACY_PRESETS[name])
    base.update(options)
    label = "品牌主题" if primary is not None else name
    built = _build_workbook_theme(label, tuple(sorted(config.items())), tuple(sorted(base.items())), use_legacy)
    return ReportColors(built, built.designer, dict(built.config))


def brand_theme(primary, secondary=None, mode="light", *, tertiary=None, style=None, series=None):
    return workbook_theme(primary=primary, secondary=secondary, tertiary=tertiary,
                          mode=mode, style=style, series=series)


def record_theme(wb, selected):
    config = selected.config if isinstance(selected, ReportColors) else {"theme": selected}
    value = json.dumps(config, ensure_ascii=False, sort_keys=True)
    props = wb.custom_doc_props
    if THEME_PROPERTY in props.names:
        prop = props[THEME_PROPERTY]
        if isinstance(prop, StringProperty):
            prop.value = value
            return
        del props[THEME_PROPERTY]
    props.append(StringProperty(name=THEME_PROPERTY, value=value))


def stored_theme(wb):
    if THEME_PROPERTY not in wb.custom_doc_props.names:
        return None
    try:
        config = json.loads(wb.custom_doc_props[THEME_PROPERTY].value)
        if not isinstance(config, dict):
            return None
        name = resolve_name(config.pop("theme", DEFAULT_REPORT_THEME))
        if name not in PRESETS and name not in LEGACY_PRESETS and name not in ("financial", "business"):
            return None
        if not all(isinstance(v, str) for v in config.values()):
            return None
        return workbook_theme(name, **config)
    except (TypeError, ValueError, KeyError):
        return None


@lru_cache(maxsize=32)
def _designer_theme(label, fallback):
    label = resolve_name(label)
    if label in PRESETS:
        return make_theme(**PRESETS[label])
    return theme(**LEGACY_PRESETS[label]) if label in LEGACY_PRESETS else theme(fallback)


def _color_engine(colors):
    if isinstance(colors, ReportColors):
        return colors.designer
    return _designer_theme(colors["label"], colors["accent"])


def level_palette(colors, count, diverging):
    if "series_mode" in colors:
        designer = _color_engine(colors)
        if diverging and 3 <= count <= 9:
            return designer.diverging(count)
        if not diverging and 2 <= count <= 7:
            return designer.sequential(count)
    return None


@lru_cache(maxsize=32)
def _override_engine(primary, secondary, tertiary, mode, studio):
    if studio:
        return make_theme(primary, secondary=secondary, tertiary=tertiary, mode=mode)
    return theme(primary, secondary=secondary, tertiary=tertiary, mode=mode)


def report_palette(colors, count, mode="auto", *, slices=False):
    if "cross_sheet_font" in colors and mode == "auto":
        return colors["series"]
    designer = _color_engine(colors)
    if mode == "auto":
        if isinstance(designer, StudioTheme):
            mode = designer.series
        else:
            mode = "ladder" if count > 8 or (count > 5 and not slices) else "analogous"
    if mode in ("analogous", "contrast") and isinstance(designer, StudioTheme):
        designer = _override_engine(designer.primary, designer.secondary, designer.tertiary, designer.mode, False)
    if mode == "multi" and not isinstance(designer, StudioTheme):
        designer = _override_engine(designer.primary, designer.secondary, designer.tertiary, designer.mode, True)
    use_ladder = (
        mode == "ladder"
        or (mode == "mono" and isinstance(designer, StudioTheme) and count > 5)
        or (count > 8 and not (isinstance(designer, StudioTheme) and mode == "multi"))
    )
    if use_ladder:
        if isinstance(designer, StudioTheme) or designer.mode == "dark":
            swatches = designer.ladder(count)
        else:
            swatches = designer.ladder(count, .30, .93, 1.15)
    else:
        swatches = designer.categorical(count, mode)
    return ["#" + color for color in swatches]
