#!/usr/bin/env python3
"""
score_mean.py — 销售辅导多维评分的算术复核脚本

用途：只做评分均值/权重/舍入的确定性算术复核，防止“分项分与正文总分不一致”。
本脚本不判断每个分项分是否合理，也不替代证据审查；分数是否有据仍由人工按证据层判定。

精确性：
- 全程用 fractions.Fraction 精确有理数计算，不在舍入前做有限 Decimal 乘除；
- 等权均值 = sum(分项分)/有效维度数；
- 加权均值 = sum(分项分*原始权重)/sum(原始权重)，归一权重仅用于展示；
- 最后按 ROUND_HALF_UP（四舍五入、tie 向上）用整数除法实现，避免有限小数表示误差
  （如 0.05/0.35/2.15/2.45 等 tie 不会被舍成相邻方向）。

输入（命令行，不读取本地业务文件，不联网，不写文件）：
  --scores   逗号分隔分项分；缺证据维度写 NA，自动剔除（例：1.5,1,2,NA,1,1）
  --weights  可选，逗号分隔显式原始权重，数量须与“剔除 NA 后的有效维度”一致，
             并按有效维度原顺序对应；脚本内部归一，不自行发明加权方案
  --names    可选；若显式提供，逗号分隔的维度名均须非空，数量与 --scores 全部条目一致（含 NA 占位）
  --decimals 舍入小数位 0~10，默认 1（常规四舍五入）
  --reported 可选，正文已写总分；给出后与实算舍入值比对，不一致退出码 3

输入资源限制（仅计算资源约束；接受有限非负分数，但不校验具体业务量表上限）：
  单 token 长度 ≤64 字符；科学计数指数绝对值 ≤100；有效数字 ≤100 位；
  维度数 ≤256；相关文本参数总长度 ≤32768 字符；维度名 ≤128 字符且不含控制字符；
  超出或无法解析（含 NaN/Infinity/空 token）受控报错退出码 2，无 traceback。

限制：
  - 仅算术；不校验分数是否有原话证据，不做盲评或模型评测。
  - 权重须由用户或评分标准显式提供；脚本不自行发明加权方案。
  - NA 维度被剔除，均值只基于有效维度，不得用其他维度替补。
"""

import argparse
import re
import sys
import unicodedata
from fractions import Fraction
from decimal import Decimal, InvalidOperation

NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
MAX_TOKEN_LEN = 64
MAX_EXPONENT = 100
MAX_SIG_DIGITS = 100
MAX_DIMENSIONS = 256
MAX_ARGUMENT_CHARS = 32768
MAX_NAME_LEN = 128


def parse_rational(token: str, what: str) -> Fraction:
    """有限数字的 Fraction；空 token 报错，NA 由调用方处理。"""
    token = token.strip()
    if token == "":
        raise argparse.ArgumentTypeError(f"{what}出现空 token（缺证据请显式写 NA）。")
    if len(token) > MAX_TOKEN_LEN:
        raise argparse.ArgumentTypeError(f"{what}过长（≤{MAX_TOKEN_LEN}字符）。")
    if not NUM_RE.fullmatch(token):
        raise argparse.ArgumentTypeError(f"无法解析{what}（有限数字，支持小数/科学计数；缺证据写 NA）。")

    # 指数与有效数字资源限制
    body = token
    if "e" in token.lower():
        body, es = token.lower().split("e", 1)
        exp = int(es)
        if abs(exp) > MAX_EXPONENT:
            raise argparse.ArgumentTypeError(f"{what}指数超出资源限制（|e|≤{MAX_EXPONENT}）: {token!r}。")
    sig = body.replace("-", "").replace("+", "").replace(".", "").lstrip("0")
    if len(sig) > MAX_SIG_DIGITS:
        raise argparse.ArgumentTypeError(f"{what}有效数字超出资源限制（≤{MAX_SIG_DIGITS}位）: {token!r}。")

    try:
        dec = Decimal(token)
    except (InvalidOperation, ValueError, ArithmeticError) as exc:
        raise argparse.ArgumentTypeError(f"无法解析{what}: {token!r}。") from exc
    if not dec.is_finite():
        raise argparse.ArgumentTypeError(f"{what}不接受 NaN/Infinity: {token!r}。")
    return Fraction(dec)


def parse_score(token: str):
    """NA/N/A → None（剔除）；其余走有限非负校验。"""
    token = token.strip()
    if token.upper() in ("NA", "N/A"):
        return None
    f = parse_rational(token, "分数")
    if f < 0:
        raise argparse.ArgumentTypeError(f"分数不能为负数: {token!r}。")
    return f


def half_up(frac: Fraction, decimals: int) -> Fraction:
    """非负 Fraction 按 HALF_UP 舍入到 decimals 位，整数除法实现，tie 向上。"""
    scale = 10 ** decimals
    num, den = frac.numerator, frac.denominator
    # floor(x*scale + 1/2) = (2*num*scale + den)//(2*den)
    qint = (2 * num * scale + den) // (2 * den)
    return Fraction(qint, scale)


def fmt_decimal(frac: Fraction, decimals: int) -> str:
    """half_up 输出（值为 qint/scale）按 decimals 位格式化；Fraction 已约分，先乘 scale 取整。"""
    scale = 10 ** decimals
    scaled = frac * scale
    qint = scaled.numerator // scaled.denominator
    whole, rem = divmod(qint, scale)
    if decimals == 0:
        return str(whole)
    return f"{whole}.{rem:0{decimals}d}"


def display_decimal(frac: Fraction, digits: int = 30) -> str:
    """未舍入均值仅用于展示：长除法展开到 digits 位，非终止则加省略号。"""
    if frac < 0:
        return '-' + display_decimal(-frac, digits)
    num, den = frac.numerator, frac.denominator
    whole, rem = divmod(num, den)
    out = str(whole)
    if digits == 0:
        return out
    frac_digits = []
    seen = {}
    i = 0
    while rem != 0 and i < digits:
        if rem in seen:
            break
        seen[rem] = i
        rem *= 10
        frac_digits.append(str(rem // den))
        rem %= den
        i += 1
    if frac_digits:
        out += "." + "".join(frac_digits)
    if rem != 0:
        out += "…"
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="多维评分均值算术复核（仅算术，不判断分数合理性）")
    parser.add_argument("--scores", required=True, help="逗号分隔分项分，缺证据写 NA")
    parser.add_argument("--weights", default=None, help="可选逗号分隔显式原始权重，须与剔除 NA 后的有效维度数一致")
    parser.add_argument("--names", default=None, help="可选逗号分隔维度名；若提供，每项非空且数量须与 scores 一致（含 NA）")
    parser.add_argument("--decimals", type=int, default=1, help="舍入小数位 0~10，默认 1")
    parser.add_argument("--reported", default=None, help="正文已写总分，用于比对")
    args = parser.parse_args()

    if not (0 <= args.decimals <= 10):
        print("错误：--decimals 须为 0~10 的非负整数。")
        return 2

    text_args = [args.scores, args.weights, args.names, args.reported]
    if sum(len(value) for value in text_args if value is not None) > MAX_ARGUMENT_CHARS:
        print(f"输入错误：文本参数总长度超过 {MAX_ARGUMENT_CHARS} 字符。")
        return 2

    try:
        raw = args.scores.split(",")
        if len(raw) > MAX_DIMENSIONS:
            print(f"输入错误：分项数量超过 {MAX_DIMENSIONS}。")
            return 2
        scores = [parse_score(t) for t in raw]
        if args.names is not None and any(unicodedata.category(c) == 'Cc' for c in args.names):
            print("错误：维度名不得含控制字符。")
            return 2
        names = [n.strip() for n in args.names.split(",")] if args.names is not None else []
        if args.names is not None:
            if len(names) != len(raw) or any(not name for name in names):
                print("错误：--names 须提供与 --scores 数量一致的非空维度名（含 NA 占位）。")
                return 2
            if any(len(name) > MAX_NAME_LEN or any(unicodedata.category(c) == 'Cc' for c in name) for name in names):
                print(f"错误：维度名不得超过 {MAX_NAME_LEN} 字符或含控制字符。")
                return 2

        valid = [(i, s) for i, s in enumerate(scores) if s is not None]
        if not valid:
            print("错误：没有任何有效分项分（全部为 NA 或为空），无法计算均值。")
            return 2
        if args.weights is not None:
            w_raw = [parse_rational(t, "权重") for t in args.weights.split(",")]
            if len(w_raw) != len(valid):
                print(f"错误：显式权重数量 {len(w_raw)} 与剔除 NA 后的有效维度数 {len(valid)} 不一致。")
                return 2
            if any(w < 0 for w in w_raw) or sum(w_raw) <= 0:
                print("错误：权重须非负且至少一个为正。")
                return 2
            den_w = sum(w_raw)
            weights = [w / den_w for w in w_raw]
            mode = "显式加权（原始权重，已归一用于展示）"
        else:
            weights = [Fraction(1) / Fraction(len(valid)) for _ in valid]
            mode = "等权"

        reported = parse_rational(args.reported, "reported") if args.reported is not None else None
    except argparse.ArgumentTypeError as exc:
        print(f"输入错误：{exc}")
        return 2
    except (InvalidOperation, ValueError, ArithmeticError) as exc:
        print(f"输入错误：{exc}")
        return 2

    try:
        n = len(valid)
        if args.weights is not None:
            raw_mean = sum(s * w for (_, s), w in zip(valid, w_raw)) / sum(w_raw)
        else:
            raw_mean = sum(s for _, s in valid) / Fraction(n)
        equal_mean = sum(s for _, s in valid) / Fraction(n)
        rounded = half_up(raw_mean, args.decimals)
    except (InvalidOperation, ValueError, ArithmeticError, ZeroDivisionError) as exc:
        print(f"计算错误：{exc}")
        return 2

    print(f"算法：{mode}；有效维度 n={n}；舍入位={args.decimals}（四舍五入）")
    print("-" * 48)
    for (idx, s), w in zip(valid, weights):
        label = names[idx] if names else f"维度{idx + 1}"
        w_pct = half_up(w * 100, 1)
        print(f"{label}: 分={display_decimal(s)}  展示权重={fmt_decimal(w_pct, 1)}%")
    na_count = len(raw) - n
    if na_count:
        print(f"剔除 NA 维度 {na_count} 个（缺证据未评分，不计入均值，权重按剩余有效维度顺序对齐）")
    print("-" * 48)
    total = sum(s for _, s in valid)
    print(f"分项合计={display_decimal(total)}  等权均值={display_decimal(equal_mean)}")
    print(f"精确均值={raw_mean.numerator}/{raw_mean.denominator}")
    print(f"未舍入均值={display_decimal(raw_mean)}  实算舍入均值={fmt_decimal(rounded, args.decimals)}")

    if reported is not None:
        if reported == rounded:
            print(f"比对通过：正文总分 {display_decimal(reported)} 与实算 {fmt_decimal(rounded, args.decimals)} 一致。")
            return 0
        print(f"比对不一致：正文总分 {display_decimal(reported)} ≠ 实算 {fmt_decimal(rounded, args.decimals)}（未舍入 {display_decimal(raw_mean)}），请重算或核对算法。")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
