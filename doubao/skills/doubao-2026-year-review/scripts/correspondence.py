"""Prepare the chat reply and mark sentences that already exist in the letter."""
import re

from compact import require

def fixed_reply(title):
    """Chat copy uses the same title as the validated report."""
    return "\n\n".join((
        f"久等了！你的 **2026 豆包工作年度回顾** 已经做好了，你的年度称号是 **「{title}」**。",
        "到了年末，我也有几句话想对你说，写在了最后的那封信里。",
        "希望新的一年，我能成为你更得力的工作搭档。帮你把复杂的事情变简单一点，把忙碌的日子过得从容一点。",
        "过去一年辛苦了，祝你新的一年工作顺利",
    ))


def _sentences(paragraph):
    """A complete quote must begin at a sentence boundary and keep the punctuation."""
    start=0
    for stop in re.finditer(r'(?:[。！？!?]+|…{2,}|(?<!\d)\.(?=\s|$))[”’」』）】》"]*',paragraph):
        sentence=paragraph[start:stop.end()].strip()
        if sentence:
            yield sentence
        start=stop.end()


def _without_stop(text):
    # A missing final stop is recoverable only for an unambiguous complete sentence.
    return re.sub(r'(?:[。！？!?]+|…{2,}|\.)(?=[”’」』）】》"]*$)', '', text)


def accents(letter, quotes):
    """Always return exact sentences taken from the checked letter, in selection order."""
    sentences={s for p in letter.splitlines() for s in _sentences(p)}
    selected=[]
    for n,quote in zip(('金句一','金句二'),quotes):
        choices=[quote] if quote in sentences else [
            s for s in sentences if _without_stop(s)==_without_stop(quote)]
        require(len(choices)==1 and re.search(r'[\w\u3400-\u9fff]',quote),
                n+'请从信中原样摘出一个完整句子，保留句末标点')
        selected.append(choices[0])
    require(len(quotes)==2 and len(set(selected))==2,'金句一、金句二须为不同的原句')
    return selected
