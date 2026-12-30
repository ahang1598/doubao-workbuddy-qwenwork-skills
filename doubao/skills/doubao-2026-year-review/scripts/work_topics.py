"""Classify by title alone. Unrecognized titles remain in the annual totals."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import re
import unicodedata

from compact import require

FOLDER = Path(__file__).resolve().parents[1]
LABELS = ('办公学习','写作创作','生活出行','工具技术','知识兴趣','奇思妙想')
PLACEHOLDER = re.compile(
    r'[\W_]*?(?:新对话|新会话|新的?聊天|未命名(?:会话|对话)?|无标题|匿名|空白(?:文档|文件)?|'
    r'(?:功能|能力|模型|对话|工具|简单)?测试(?:一下)?|test(?:ing)?|new\s*chat|untitled|'
    r'你好|嗨|在吗|hello|hi|谢谢|好的?|继续|再来一次|再改一版|[a-f\d]{20,})?[\d\W_]*',re.I)


@lru_cache(maxsize=1)
def rules():
    """Specific intents first. Category labels and subtotals are independent."""
    text=(FOLDER/'references/work-review/02-analysis/work.md').read_text(encoding='utf-8')
    group=[]
    for line in text.splitlines():
        key,sep,pattern=line.partition('=')
        label,bar,topic=key.partition('|')
        if sep and bar and label in LABELS and topic and pattern:
            group.append((label,topic,re.compile(pattern,re.I)))
    require({label for label,_,_ in group}==set(LABELS),'请核对话题规则文件')
    return tuple(group)


def _match(title):
    text=unicodedata.normalize('NFKC',title).casefold().strip()
    text=re.sub(r'[\u200b-\u200d\ufeff]','',text)
    text=re.sub(r'(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])','',text)
    if PLACEHOLDER.fullmatch(text):
        return None
    for label,topic,rx in rules():
        if rx.search(text):
            return label,topic
    return None


def category(title):
    match=_match(title)
    return match[0] if match else None


def distribution(titles):
    """Use integer tenths and largest remainders, without changing any counts."""
    counts=Counter()
    detail=Counter()
    total=0
    for title in titles:
        total+=1
        match=_match(title)
        if match:
            label,topic=match
            counts[label]+=1
            detail[topic]+=1
    n=sum(counts.values())
    order=sorted(LABELS,key=lambda label:-counts[label])
    categories=[]
    if n:
        units={label:divmod(1000*counts[label],n) for label in order}
        left=1000-sum(q for q,_ in units.values())
        priority=sorted(order,key=lambda label:-units[label][1])
        bonus=set(priority[:left])
        categories=[[k,(units[k][0]+int(k in bonus))/10] for k in order]
    return dict(topicSample=n,topicTotal=total,topicUnclassified=total-n,
                topicBreakdown=dict(detail),counts={k:counts[k] for k in order},categories=categories)
