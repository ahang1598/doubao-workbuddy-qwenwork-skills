# -*- coding: utf-8 -*-
"""视觉常量：麦肯锡系配色与线宽。

所有图型只从这里取色，避免每张图各调一套蓝。
"""

NAVY = "#002960"
BLUE3 = "#00478E"
BLUE4 = "#0056A5"
CYAN = "#00A9F4"
SLATE = "#6B7A89"
MUTE = "#AFC1D6"
LINE = "#DDE1E6"
GRID = "#EDF1F4"
DARK = "#15324F"
WHITE = "#FFFFFF"

# A 股语义色：红涨绿跌，只用于方向，不做装饰。
UP = "#B3272D"
DOWN = "#1E7A5A"
UP_BG = "rgba(179,39,45,.10)"
DOWN_BG = "rgba(30,122,90,.10)"

# 并列类别（分组柱、气泡分组）用类别色：深浅与色相都拉开，相邻两条不会看混。
CATEGORICAL = [NAVY, CYAN, SLATE, BLUE4, MUTE, BLUE3]

# 构成型图（饼图、堆叠柱）用蓝阶，从深到浅递进，相邻段靠明度区分。
RAMP = ["#002960", "#00478E", "#0056A5", "#3D7FAE", "#7FA6C8", "#AFC1D6", "#D9E4EF"]

# 网格线宽（SVG viewBox 单位）。
SW_GRID = 1
