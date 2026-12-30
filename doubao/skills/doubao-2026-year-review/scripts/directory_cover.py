"""Bind the opening pages to the verified count and the applicable editorial case."""
import re
import unicodedata

from special_days import calendar_caption
from themes import select_animal

COVER = "这一年，你和豆包聊了些什么？"
LIGHT = "这一年，我们都聊了些什么？"
INVITATION = "明年，想和豆包一起试试什么？"
ANONYMOUS = ("这一年，我们在哪几天见过面？", "今年的见面，你还记得吗？")


def _calendar_text(s, text, evidence, limit):
    """Keep a personal story anchored in the chart month. Bind numerical patterns locally."""
    observed=calendar_caption(s)
    month=s['calendarFact'].get('最常开聊月份')
    if not month or len(text)>limit:
        return observed
    # Only a month/date can be editorial. Do not let a second weekday, count,
    # frequency or interval, even if true elsewhere, reinterpret the dots.
    line=re.sub(r"\s+", "", unicodedata.normalize("NFKC",text))
    if not re.search(r"(?<!\d)"+str(month)+r"月",line):
        return observed
    dates=re.findall(r"(?<!\d)(\d{1,2})月(\d{1,2})[日号]",line)
    if any((int(m),int(d)) not in evidence['dates'] for m,d in dates):
        return observed
    rest=re.sub(r"(?<!\d)"+str(month)+r"月(?:\d{1,2}[日号])?", "", line)
    if re.search(r"\d|星期|礼拜|周[一二三四五六日天末]|每[周月天日]|连续|连着|没缺席|"
                 r"[零〇一二两三四五六七八九十百几]+个?[天日号次周月]|[上下]个?月", rest):
        return observed
    return text


def _light_title(count, proposed, evidence):
    """The model signals multiple usable examples by choosing the practice title."""
    if count <= 4:
        return "尝鲜玩家"
    # The placeholder count is an upper bound only. It never chooses a title by itself.
    if proposed != "AI实践派" or evidence.get("usableCount", 0) <= 1:
        return "AI探索家"
    if "rows" in evidence:
        # Identical titles do not establish multiple distinct examples. Semantic
        # duplicates and suitability are assessed at writing time, before selection.
        from work_topics import PLACEHOLDER
        candidates = set()
        for _, raw, _ in evidence["rows"]:
            text = unicodedata.normalize("NFKC", raw).strip().casefold()
            if not PLACEHOLDER.fullmatch(text):
                candidates.add(re.sub(r"\s+", "", text))
        if len(candidates) < 2:
            return "AI探索家"
    return "AI实践派"


def opening(s, light, rows, copy, check, evidence):
    """Use verified data for fixed text. Validate every authored line that is displayed."""
    count = s['valid']
    proposed = rows["称号"][0]
    anonymous_cover = rows["封面"][0] in ANONYMOUS
    # The paired no-material draft also covers calendar rewrites. A stray reserved
    # title in a normal light draft must not replace the personal bio and animal.
    anonymous = (evidence.get('onlyPlaceholders') or
                 (anonymous_cover and proposed == "神秘嘉宾") or
                 (not light and (anonymous_cover or proposed == "神秘嘉宾")))
    if not count:
        cover,title = INVITATION,"未来搭档"
        bio = "有件想试试的事，明年我们一起动手吧。"
        days = calendar_caption(s)
    elif anonymous:
        cover = ANONYMOUS[int(s['dayCount']>4 and rows["封面"][0]==ANONYMOUS[1])]
        title = "神秘嘉宾"
        bio = f"今年见了{count}次，明年想和你一起试试新鲜事。"
    else:
        cover = LIGHT if light else COVER
        if light:
            title = copy("称号",3,5,_light_title(count, proposed, evidence))
        else:
            title = copy("称号",3,5)
            check(bool(re.fullmatch(r"[\u3400-\u9fffA-Za-z0-9·]+", title)), "称号请使用中文、字母或数字")
            check(title!="未来搭档","未来搭档仅供零条时使用")
            check(not re.search(r"搭档|搭子|拍档|伙伴|同伴|队友|朋友|知己|好友",title),
                  "称号请概括对方的用法，不用双方的关系命名")
        bio = copy("说明",1,24)
    if count:
        limit=24 if light else 35
        days=copy("天数",1,limit,_calendar_text(s,rows["天数"][-1],evidence,limit))
    animal=select_animal(rows.get('animalId'),evidence,neutral=not count or anonymous)
    return dict(cover=cover, title=title, share={'animalId':animal}, bio=bio, days=days,
                dayCount=s['dayCount'], weekday=s['weekday'] or '', weeks=s['weeks'])
