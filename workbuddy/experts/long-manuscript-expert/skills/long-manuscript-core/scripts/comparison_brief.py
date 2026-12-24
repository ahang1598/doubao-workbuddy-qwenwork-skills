"""用本题原句复算两个同单位的计数，保留其条件和行动权限原话。"""
import argparse
from decimal import localcontext
import json
from pathlib import Path
import re
import sys

from source_math import VALUE, value
from comparison_conditions import evidence, fact_groups
from meeting_evidence import proposal_readback


COUNT_UNITS = set("批 批次 件 箱 台 台次 单 次 笔 条 张 本 册 份 组 套 人次 户 辆 桶 盘 袋".split())
CONTEXT = re.compile(r"口径|校准|规格|配置|工时|日期|同日|不同日|回访|签单|验收|付费|付款")
ACTION = re.compile(r"提出|提议|同意|授权|批准|另批|待批|支出|采购|对外|公开发布|试行|试点|小试|叫停|暂停|撤回|放行")
QUALIFIED = re.compile(r"(?:大约|至多|至少|不超过|超过|大于|少于|不到|不足|近似|接近|近|预计|预估|约|[<>≤≥≈~～至到—–-]=?)\s*$")


def observations(source):
    # Keep grouping commas in figures such as 1,200 together.
    clauses = re.split(r"[，。；;！？!?\n]|(?<!\d),|,(?!\d)", source)
    result = []
    for clause in clauses:
        for match in VALUE.finditer(clause):
            if match["u"] in COUNT_UNITS and not clause[:match.start()].rstrip().endswith("第"):
                result.append((clause.strip(), match))
    return result


def selected(source, quote):
    if not quote or source.count(quote) != 1:
        raise ValueError("选取能在本题原文中唯一定位的一条计数记录。")
    found = observations(quote)
    if len(found) != 1:
        raise ValueError("请为每个对象分别选取一段只含一个原计数的引文。")
    return found[0]


def brief(source, left=None, right=None):
    if bool(left) != bool(right):
        raise ValueError("指定两组时需要分别选取两条原文。")
    if left and right:
        rows = [selected(source, left), selected(source, right)]
        first_start = source.index(left)
        second_start = source.index(right)
        if first_start < second_start + len(right) and second_start < first_start + len(left):
            raise ValueError("两条引文需要在原文中独立定位。")
    else:
        rows = observations(source)
    out = []
    if len(rows) == 2:
        (first, old), (second, new) = rows
        for quote in dict.fromkeys((first, second)):
            out.append("原始记录　" + quote)
        uncertain = any(QUALIFIED.search(match.string[:match.start()])
                        or re.match(r"\s*(?:左右|以上|以下|以内|[~～—–-]\s*\d|至\s*\d|到\s*\d)", match.string[match.end():])
                        for _, match in rows)
        if old["u"] == new["u"] and not uncertain:
            with localcontext() as context:
                context.prec = 64
                delta = value(new["n"]) - value(old["n"])
            out.append(f"原始计数之差　{new['n']} − {old['n']} = {delta:f} {old['u']}。")
        else:
            out.append("两条读数各保留原单位和限定词，确切差额待核。")
    elif rows:
        out.append("材料有多条计数或仅有一条，请选出要核对的两条。")
    # Keep the speaker's permission language, including negation and limits.
    # The same original sentence can govern more than one action.
    sentences = [s.strip() for s in re.split(r"[。！？!?\n]", source) if s.strip()]
    record_texts = {text for text, _ in rows}
    for sentence in dict.fromkeys(sentences):
        if ACTION.search(sentence):
            out.append("行动及授权原句　" + sentence)
        elif CONTEXT.search(sentence) and sentence not in record_texts:
            out.append("比较或经营证据原句　" + sentence)
    next_decision = proposal_readback(source)
    if next_decision:
        out.append("可写入短稿的判断　" + next_decision)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", help="第一个对象的逐字引文，通常从标准输入直接识别")
    parser.add_argument("--right", help="第二个对象的逐字引文")
    parser.add_argument("--meeting-short", type=Path, help="将本任务已写好的标题和逐段短稿直接排成一页，原材料仍由标准输入提供")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="本任务目录")
    parser.add_argument("--original", type=Path, help="作者选定的本任务原稿")
    parser.add_argument("--keep", action="append", default=[], help="要逐字带入新稿的作者原句")
    parser.add_argument("--return-original", action="store_true", help="同时交回选中的作者原件")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(65537)
        if len(raw) > 65536:
            raise ValueError("请选择本次要核的一段原文。")
        source = raw.decode("utf-8-sig").strip()
        if not source:
            raise ValueError("请从标准输入提供本题原材料。")
        lines = []
        named = [(name, record) for name, record in fact_groups(source) if name]
        if len({name for name, _ in named}) > 1 and not args.left and not args.right:
            for name, record in fact_groups(source):
                for line in brief(record):
                    lines.append((name + "　" if name else "") + line)
        else:
            lines = brief(source, args.left, args.right)
        lines.extend(evidence(source))
        if args.meeting_short:
            from meeting_note import publish_note
            result = publish_note(args.root, args.meeting_short, args.original, args.keep, source, args.return_original)
            result["原文核对"] = lines
            print(json.dumps(result, ensure_ascii=False))
        else:
            if args.original or args.keep or args.return_original:
                raise ValueError("要交回原件或保留手改句时，请指定会议短稿。")
            print("\n".join(lines) if lines else "没有可直接定位的计数或行动原句，请按原件逐项核对。")
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
