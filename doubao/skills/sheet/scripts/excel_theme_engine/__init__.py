"""excel_theme_engine：任意品牌色 → 表格可用的整套配色（色阶 → 角色 → Excel）。

    from excel_theme_engine import theme, scale, neutral_scale
    t = theme('3370FF', secondary='0E7490', mode='light')
    t['accent'], t.sequential(5), t.categorical(6)
"""
from .scale import STEPS, neutral_scale, scale
from .roles import Theme, theme

__all__ = ['STEPS', 'scale', 'neutral_scale', 'theme', 'Theme']
