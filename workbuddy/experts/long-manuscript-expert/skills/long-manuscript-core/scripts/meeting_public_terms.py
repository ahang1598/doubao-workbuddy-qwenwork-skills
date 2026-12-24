"""Match reviewed public pricing statements and their stated conditions to saved source excerpts."""
import json
import re

URL = re.compile(r"https?://[^\s\[\]()（）<>，。；、\u4e00-\u9fff]+", re.I)
PRICING = re.compile(r"计费|收费|收费口径|价格|按价|退款|扣回|退还|pricing|billable|refund|charge", re.I)


def addresses(text):
    return {url.rstrip(".,;:/") for url in URL.findall(text)}


def verify_public_terms(root, paragraphs, selected):
    body = "\n".join(paragraphs)
    urls = addresses(body)
    if selected is None:
        if any(addresses(paragraph) and PRICING.search(paragraph) for paragraph in paragraphs):
            raise ValueError("公开计费说法需附已核的出处与适用条件。请用 --public-sources 选择本地证据表，或暂缓引用该说法。")
        return
    from research_desk import verified_sources
    path = (root / selected).resolve(strict=True)
    path.relative_to(root)
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("请选择至少一条公开出处。")
    verified_sources({"audience": "client", "sources": rows}, root, {})
    covered = set()
    for row in rows:
        claim = row.get("claim")
        conditions = row.get("conditions")
        url = row.get("url", "").rstrip("/")
        if row.get("share") != "public" or not url or url not in urls:
            raise ValueError("公开出处的网址须与交给读者的原文入口相符。")
        if not isinstance(claim, str) or not claim.strip() or claim not in body:
            raise ValueError("本次短稿缺少证据表核过的完整说法。")
        if not isinstance(conditions, list) or any(not isinstance(c, str) or not c.strip() or c not in claim for c in conditions):
            raise ValueError("外部报价说法缺少已核的适用条件。")
        covered.add(url)
    if urls - covered:
        raise ValueError("短稿里有未核对的外部原文网址。")
