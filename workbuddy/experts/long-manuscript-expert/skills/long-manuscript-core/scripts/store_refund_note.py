"""Write an order-based refund note using only store names and counted orders."""
from argparse import ArgumentParser
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import json
import os
import tempfile
import unicodedata


def percentage(refunds, orders):
    if orders == 0:
        return "无订单"
    value = Decimal(refunds) * 100 / Decimal(orders)
    return f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%"


def render(stores, settled=False):
    if not stores:
        raise ValueError("至少提供一个门店的订单数和退款单数")
    clean = []
    seen = set()
    for name, orders, refunds in stores:
        name = name.strip()
        if not name or len(name) > 48 or any(unicodedata.category(c).startswith("C") for c in name):
            raise ValueError("请使用简短、单行的门店名称")
        if name in seen:
            raise ValueError("同名门店请先按同一期间和口径核对去重")
        seen.add(name)
        if not orders.isascii() or not orders.isdecimal() or not refunds.isascii() or not refunds.isdecimal():
            raise ValueError("订单数和退款单数须为非负整数")
        orders, refunds = int(orders), int(refunds)
        if refunds > orders:
            raise ValueError("退款单数超过订单数，请核对期间和去重口径")
        # Escape Markdown and inline HTML so a store name stays a single table cell.
        name = name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        name = name.replace("\\", "\\\\").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")
        clean.append((name, orders, refunds))
    total = sum(orders for _, orders, _ in clean)
    refunded = sum(refunds for _, _, refunds in clean)
    receipt = "，退款均已到账" if settled and refunded else ""
    statement = f"所列门店合计 {total} 单，其中 {refunded} 单退款{receipt}。"
    computation = (
        f"按订单数计算，合并退款率为 {refunded} ÷ {total} = {percentage(refunded, total)}。"
        if total else "本次订单数为零，合并退款率无法计算。"
    )
    lines = ["# 门店退款底稿", "", statement + computation, "",
             "| 门店 | 订单数 | 退款单数 | 退款率 |", "| --- | ---: | ---: | ---: |"]
    lines.extend(f"| {name} | {orders} | {refunds} | {percentage(refunds, orders)} |"
                 for name, orders, refunds in clean)
    lines.extend([f"| 合计 | {total} | {refunded} | {percentage(refunded, total)} |", "",
                  "计算范围为本次所列门店和订单。", ""])
    return "\n".join(lines).encode("utf-8"), statement + computation


def deliver(folder, content):
    folder.mkdir(parents=True, exist_ok=True)
    # Link the completed file atomically, keep earlier versions and reuse identical bytes.
    with tempfile.NamedTemporaryFile(dir=folder, prefix=".refund-", delete=False) as temp:
        path = Path(temp.name)
        try:
            temp.write(content)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
    try:
        number = 1
        while True:
            suffix = "" if number == 1 else f"-{number}"
            target = folder / f"门店退款底稿{suffix}.md"
            try:
                os.link(path, target)
                return target
            except FileExistsError:
                if target.is_file() and not target.is_symlink() and target.read_bytes() == content:
                    return target
                number += 1
    finally:
        path.unlink(missing_ok=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, type=Path)
    parser.add_argument("--store", nargs=3, action="append", required=True, metavar=("门店", "订单数", "退款单数"))
    parser.add_argument("--settled", action="store_true", help="原材料明确退款均已到账")
    args = parser.parse_args()
    try:
        content, summary = render(args.store, args.settled)
    except ValueError as error:
        parser.error(str(error))
    file = deliver(args.task.resolve(), content)
    print(json.dumps({"answer": summary, "link": f"[{file.name}](./{file.name})",
                      "file": str(file)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
