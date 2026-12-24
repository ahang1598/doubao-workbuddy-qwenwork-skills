"""Recognize an explicit request to consult a research method service."""
import re


def requests_method_lookup(user_request):
    """Distinguish a request to consult a method service from an online interview or search for people."""
    text = (user_request or "").strip()
    directory = r"(?:方法库|方法目录|方法服务|策略服务|研究方法库)"
    remote_method = (r"(?:线上|在线|联网|远程|配套)(?:的|适用的?|可用的?|现有的?|配套的?|研究|取样|抽样|采样|行业|可研){0,5}"
                     r"(?:方法|取样办法|抽样办法|采样办法|选法)")
    lookup = r"(?:请用|请查|查|查询|找|检索|调取|使用|选用|调用|用一下|用|匹配|试试|看看|是否有|有没有)"
    target = "(?:" + directory + "|" + remote_method + ")"
    for clause in re.split(r"[。；;！？!?\n]", text):
        if re.search(r"(?:不要|不用|不许|禁止|别|不必|无需|不想|先不|不允许).{0,18}" + target, clause):
            return False
    if re.search(lookup + r"[^。；;！？!?\n]{0,38}" + target, text):
        return True
    if re.search(target + r"[^。；;！？!?\n]{0,24}(?:查一下|查查|帮我查|替我查|找一下|帮我找|选一个|有没有)", text):
        return True
    if re.search(r"\b(?:do not|don't|avoid|without)\b.{0,40}\b(?:method|strateg)", text, re.I):
        return False
    return bool(re.search(r"\b(?:use|check|consult|query|search|look up)\b.{0,40}\b(?:online|remote|library|catalog)\b.{0,30}\bmethod|"
                          r"\b(?:use|check|consult|query|search)\b.{0,35}\bmethod (?:library|catalog|service)\b", text, re.I))
