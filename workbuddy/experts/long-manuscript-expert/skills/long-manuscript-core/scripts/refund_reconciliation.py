"""Local working instructions for reconciling store refunds against bank records."""
import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from uuid import UUID

from inline_source import read_proof
from project_card import _confined


TITLE = "退款到账核对方法"
METHOD = "file-feasibility-trial"
APPLIES = "可取得同一期间的门店退款台账和能证明款项入账的银行流水或支付清算凭据。"
STEPS = [
    "圈定门店、期间和退款范围。每笔登记订单号或退款参考号、台账退款金额和发起时间，保留原表行号。",
    "在对应的银行流水或支付清算记录中优先按退款参考号匹配，再核金额、币种和收付方向。记录银行流水号、实际入账时间和凭据位置。",
    "将逐笔结果标为已核到账、待匹配或有差异。一笔分次到账、多笔合并、冲正和跨日结算单列。只有付款方扣款记录时，收款方到账时间继续待核。",
    "按门店汇总已核笔数与金额，逐项勾稽回台账。差异留给经办人复查，并登记依据与复核日期。"
]


def applies(text):
    text = text or ""
    return ("退款" in text
            and any(word in text for word in ("到账", "入账"))
            and any(word in text for word in ("流水", "银行回单", "清算记录")))


def adapt(method, text):
    if method.get("id") == METHOD and method.get("state") == "active" and applies(text):
        return {**method, "applies": APPLIES, "steps": list(STEPS), "worksheet": "refund_settlement"}
    return method


def original_context(root, op):
    """Read only the local input already bound to this verified original."""
    try:
        if str(UUID(op)) != op:
            return ""
        record = json.loads(_confined(root, f"strategy/pending-{op}.json").read_bytes())
        wire = json.loads(bytes.fromhex(record["canonical_hex"]))
        digest = wire["brief_digest"]
        if wire["request_id"] != op or not re.fullmatch(r"[0-9a-f]{64}", digest):
            return ""
        for name in ("现场摘要.md", "查询整理说明.md"):
            source = _confined(root, f"method-inputs/{digest[:16]}/{name}")
            if source.is_file() and read_proof(root, source, op):
                return source.read_text(encoding="utf-8")
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return ""


def worksheet(root, op, *, create=False):
    root = Path(root).resolve()
    if str(UUID(op)) != op:
        raise ValueError("请核对研究原号。")
    path = _confined(root, f"研究方法/{op}/{TITLE}.md")
    if not path.is_file():
        if not create:
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        text = [
            f"# {TITLE}", "", f"研究原号：{op}", "",
            "用门店退款台账和银行流水逐笔核对到账时间。台账中的退款发起时间、付款方扣款时间和收款方入账时间分别登记。",
            "", "## 核对步骤", "",
            *(f"{index}. {step}" for index, step in enumerate(STEPS, 1)),
            "", "## 逐笔核对表", "",
            "| 门店 | 订单或退款参考号 | 台账金额及币种 | 退款发起时间 | 流水号及原件位置 | 实际入账金额与时间 | 匹配结果及待查原因 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
            "| | | | | | | |", "",
            "复核人 __________　复核日期 __________", ""
        ]
        with NamedTemporaryFile(dir=path.parent, prefix=".refund-method-", delete=False) as tmp:
            staged = Path(tmp.name)
            try:
                tmp.write("\n".join(text).encode("utf-8"))
                tmp.flush()
                os.fsync(tmp.fileno())
            except BaseException:
                staged.unlink(missing_ok=True)
                raise
        try:
            os.link(staged, path)
        except FileExistsError:
            pass
        finally:
            staged.unlink(missing_ok=True)
    if path.is_symlink() or not path.is_file():
        raise ValueError("原方法文件的位置已改变，请核对本项目的原号和文件。")
    relative = quote(path.relative_to(root.parent).as_posix(), safe="/")
    return {"file": str(path), "link": f"[{path.name}](./{relative})", "name": path.name}
