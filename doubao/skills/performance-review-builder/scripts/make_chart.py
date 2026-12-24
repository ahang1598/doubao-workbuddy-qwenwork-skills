#!/usr/bin/env python3
"""按统一视觉规范生成述职图表（PNG + 一句话图注）。

用法:
    python3 scripts/make_chart.py --check                      # 检查绘图环境（字体/依赖）
    python3 scripts/make_chart.py --spec spec.json --outdir 述职材料/图表/

规格文件（JSON）:
{
  "chart_id": "c1",
  "type": "line | bar | hbar | funnel | gantt",
  "title": "结论式标题，如「P99 延迟半年下降 40%」",
  "subtitle": "数据口径（时间范围 / 样本 / 单位）",
  "x": ["1月", "2月"],                      // line/bar/hbar/funnel/gantt 均需要
  "series": [{"name": "P99(ms)", "values": [820, 760, 600, 490]}],
  "tasks": [{"name": "需求评审", "start": 0, "end": 2}],   // 仅 gantt
  "unit": "ms",
  "caption": "一句话图注",
  "colors": ["#1F6FEB", "#E8833A", "#8C8C8C"]
}

退出码: 0 成功 / 2 环境或规格不可用（按提示降级为表格，不要反复重试）
"""
import argparse
import json
import sys
from pathlib import Path

FONT_CANDIDATES = [
    "PingFang SC", "Hiragino Sans GB", "Heiti SC", "Songti SC",
    "Source Han Sans SC", "Source Han Sans CN", "Noto Sans CJK SC",
    "Noto Sans SC", "Microsoft YaHei", "SimHei", "Arial Unicode MS",
]
DEFAULT_COLORS = ["#1F6FEB", "#E8833A", "#8C8C8C", "#3FA07A", "#C0504D"]
TYPES = {"line", "bar", "hbar", "funnel", "gantt"}


def check_env():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        print("[不可用] 未安装 matplotlib。")
        print("降级建议：改用飞书文档原生表格承载数据，表格上方写一句结论式小标题；")
        print("          或经用户同意后执行 pip install matplotlib 再重试。")
        return False

    import matplotlib
    from matplotlib import font_manager

    print(f"[可用] matplotlib {matplotlib.__version__} / python {sys.version.split()[0]}")
    installed = {f.name for f in font_manager.fontManager.ttflist}
    hit = next((name for name in FONT_CANDIDATES if name in installed), None)
    if hit:
        print(f"[可用] 中文字体：{hit}")
    else:
        print("[警告] 未找到常见中文字体，图表中文可能显示为方块。")
        print("        处理建议：降级为表格，或改用系统中已有的中文字体名（见 font_manager）。")
    return True


def setup_style(colors):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.sans-serif": FONT_CANDIDATES,
        "axes.unicode_minus": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#D9D9D9",
        "axes.labelcolor": "#333333",
        "text.color": "#1A1A1A",
        "xtick.color": "#595959",
        "ytick.color": "#595959",
        "axes.grid": False,
    })
    return plt


def style_axes(ax, grid_axis="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(0.8)
        ax.spines[side].set_color("#D9D9D9")
    ax.tick_params(length=0, labelsize=10)
    if grid_axis:
        ax.grid(axis=grid_axis, color="#EFEFEF", linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)


def finalize(fig, spec):
    """统一留白并在顶部左对齐写标题与口径副标题，避免与绘图区重叠。"""
    has_sub = bool(spec.get("subtitle"))
    fig.tight_layout(pad=1.2, rect=(0, 0, 1, 0.845 if has_sub else 0.90))
    title_size = 15 if len(spec["title"]) <= 34 else 13
    fig.text(0.012, 0.97, spec["title"], fontsize=title_size, fontweight="bold", va="top", ha="left")
    if has_sub:
        fig.text(0.012, 0.905, spec["subtitle"], fontsize=9, color="#767676", va="top", ha="left")


def label_values(ax, bars, unit="", horizontal=False):
    for bar in bars:
        value = bar.get_width() if horizontal else bar.get_height()
        if horizontal:
            ax.annotate(f"{value:g}{unit}", (value, bar.get_y() + bar.get_height() / 2),
                        xytext=(6, 0), textcoords="offset points",
                        va="center", fontsize=9, color="#333333")
        else:
            ax.annotate(f"{value:g}{unit}", (bar.get_x() + bar.get_width() / 2, value),
                        xytext=(0, 4), textcoords="offset points",
                        ha="center", fontsize=9, color="#333333")


def draw_line(plt, spec, colors):
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    x = spec["x"]
    for i, s in enumerate(spec.get("series", [])):
        color = s.get("color") or colors[i % len(colors)]
        ax.plot(x, s["values"], marker="o", markersize=5, linewidth=2,
                color=color, label=s.get("name", f"系列{i + 1}"), zorder=3)
        for xi, yi in zip(x, s["values"]):
            ax.annotate(f"{yi:g}{spec.get('unit', '')}", (xi, yi), xytext=(0, 8),
                        textcoords="offset points", ha="center", fontsize=9, color="#333333")
    style_axes(ax)
    if len(spec.get("series", [])) > 1:
        ax.legend(frameon=False, fontsize=9, loc="best")
    return fig, ax


def draw_bar(plt, spec, colors, horizontal=False):
    n = len(spec["x"])
    fig, ax = plt.subplots(figsize=(8, 4.5 if not horizontal else min(0.5 * n + 1.4, 9)), dpi=200)
    series = spec.get("series", [])
    width = 0.8 / max(len(series), 1)
    for i, s in enumerate(series):
        color = s.get("color") or colors[i % len(colors)]
        shift = (i - (len(series) - 1) / 2) * width
        positions = [j + shift for j in range(len(s["values"]))]
        if horizontal:
            ax.barh(positions, s["values"], height=width, color=color,
                    edgecolor="none", label=s.get("name", ""), zorder=2)
        else:
            ax.bar(positions, s["values"], width=width, color=color,
                   edgecolor="none", label=s.get("name", ""), zorder=2)
    if horizontal:
        ax.set_yticks(range(n))
        ax.set_yticklabels(spec["x"])
        ax.invert_yaxis()
    else:
        ax.set_xticks(range(n))
        ax.set_xticklabels(spec["x"])
    if len(series) > 1:
        ax.legend(frameon=False, fontsize=9, loc="upper right", ncols=min(len(series), 3))
    style_axes(ax, grid_axis="x" if horizontal else "y")
    return fig, ax


def draw_funnel(plt, spec, colors):
    values = spec["series"][0]["values"]
    labels = spec["x"]
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
    top = max(values)
    for i, (label, value) in enumerate(zip(labels, values)):
        left = (top - value) / 2
        ax.barh(-i, value, left=left, height=0.62,
                color=colors[0], alpha=max(0.45, 0.95 - i * 0.12),
                edgecolor="none", zorder=2)
        ax.annotate(f"{label}  {value:g}{spec.get('unit', '')}", (top / 2, -i),
                    ha="center", va="center", fontsize=10, color="white", fontweight="bold")
        if i:
            rate = value / values[0] * 100 if values[0] else 0
            ax.annotate(f"{rate:.0f}%", (top * 1.01, -i), va="center", fontsize=9, color="#767676")
    ax.set_xlim(0, top * 1.12)
    ax.set_ylim(-len(values) + 0.3, 0.7)
    ax.axis("off")
    return fig, ax


def draw_gantt(plt, spec, colors):
    tasks = spec.get("tasks", [])
    last = len(spec["x"]) - 1
    fig, ax = plt.subplots(figsize=(8, min(0.5 * len(tasks) + 1.5, 9)), dpi=200)
    for i, task in enumerate(tasks):
        start = max(0, min(int(task["start"]), last))
        end = max(start + 0.2, min(int(task["end"]), last))
        ax.barh(i, end - start, left=start, height=0.5,
                color=colors[0], edgecolor="none", zorder=2)
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([t["name"] for t in tasks])
    ax.set_xticks(range(len(spec["x"])))
    ax.set_xticklabels(spec["x"])
    ax.set_xlim(-0.4, last + 0.4)
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    return fig, ax


def build(spec):
    colors = spec.get("colors") or DEFAULT_COLORS
    plt = setup_style(colors)
    kind = spec["type"]
    unit = spec.get("unit", "")

    if kind == "line":
        fig, ax = draw_line(plt, spec, colors)
    elif kind == "bar":
        fig, ax = draw_bar(plt, spec, colors, horizontal=False)
        label_values(ax, ax.patches, unit)
    elif kind == "hbar":
        fig, ax = draw_bar(plt, spec, colors, horizontal=True)
        label_values(ax, ax.patches, unit, horizontal=True)
    elif kind == "funnel":
        fig, ax = draw_funnel(plt, spec, colors)
    else:
        fig, ax = draw_gantt(plt, spec, colors)

    finalize(fig, spec)
    return fig


def main():
    parser = argparse.ArgumentParser(description="生成述职图表")
    parser.add_argument("--check", action="store_true", help="只检查绘图环境")
    parser.add_argument("--spec", help="图表规格 JSON 路径")
    parser.add_argument("--outdir", default=".", help="输出目录")
    args = parser.parse_args()

    if args.check:
        return 0 if check_env() else 2
    if not args.spec:
        parser.print_help()
        return 2

    try:
        import matplotlib  # noqa: F401
    except ImportError:
        check_env()
        return 2

    spec_path = Path(args.spec)
    if not spec_path.is_file():
        print(f"[错误] 找不到规格文件: {spec_path}")
        return 2
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[错误] 规格文件不是合法 JSON: {exc}")
        return 2

    missing = [k for k in ("chart_id", "type", "title") if not spec.get(k)]
    if missing:
        print(f"[错误] 规格缺少必填字段: {', '.join(missing)}")
        return 2
    if spec["type"] not in TYPES:
        print(f"[错误] 不支持的图表类型: {spec['type']}，可选 {sorted(TYPES)}")
        return 2
    if spec["type"] == "gantt":
        if not spec.get("tasks") or not spec.get("x"):
            print("[错误] gantt 类型需要 tasks 与 x")
            return 2
    elif not spec.get("x") or not spec.get("series"):
        print("[错误] 该类型需要 x 与 series")
        return 2

    from matplotlib import font_manager

    installed = {f.name for f in font_manager.fontManager.ttflist}
    if not any(name in installed for name in FONT_CANDIDATES):
        print("[警告] 未找到中文字体，生成后请检查中文是否显示为方块。")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    chart_id = spec["chart_id"]
    png_path = outdir / f"{chart_id}.png"

    fig = build(spec)
    fig.savefig(png_path, dpi=200, facecolor="white")
    print(f"[完成] {png_path}")

    caption = spec.get("caption")
    if caption:
        (outdir / f"{chart_id}.txt").write_text(caption + "\n", encoding="utf-8")
        print(f"[完成] {outdir / f'{chart_id}.txt'}")
    else:
        print("[提醒] 规格未提供 caption，交付前请补一句图注。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
