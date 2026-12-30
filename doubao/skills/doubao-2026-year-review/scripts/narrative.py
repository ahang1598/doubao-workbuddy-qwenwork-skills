"""Parse the editorial draft and bind only its intended public fields."""
import re

from catalog import require
from correspondence import accents
from directory_cover import opening
from editions import LETTER, QUOTES, draft_rows, edition_for, page_ids
from insights import add_discoveries
from preflight import check_line, plain


def parse(s, txt, evidence):
    try:
        return _parse(s, txt, evidence)
    except ValueError as exc:
        raise ValueError(str(exc)+"\n仅修正 draft.txt 对应行后重做 --check，复用本轮核算，不重取目录。") from None


def _parse(s, txt, evidence):
    light = edition_for(s) == 'light'
    rows = draft_rows(txt, light)
    errors, lengths = [], {}
    def check(ok, hint):
        if not ok:
            errors.append(hint)

    def copy(name, low, high, value=None):
        value = value if value is not None else rows[name][-1]
        n = lengths[name] = len(plain(value))
        if n>high:
            check(False, f"{name}当前{n}字，上限{high}字，请精简{n-high}字以上并保留事实")
        else:
            check(n>=low, f"{name}当前{n}字，需{low}–{high}字")
        check(len(value) <= 500, name+"过长，请清理空格")
        for i,line in enumerate(value.split('\n')):
            check_line(line, LETTER[i][0] if name=="来信" else name, check)
        return value

    d = opening(s, light, rows, copy, check, evidence)
    letter = copy("来信",0,200,"\n".join(rows[label][0] for label,_ in LETTER))
    check(re.search(r"明年|来年|新的一年|新一年|下一年|新年|新岁|2027|明春|明夏|明秋|明冬",plain(letter)),
          "来信请结合前文写到明年想分担的事和给对方的祝福")
    d.update(letter=letter, pages=page_ids(light))
    if not light:
        add_discoveries(d, s, rows, copy, check, evidence)
    require(not errors, "\n".join(dict.fromkeys(errors)))
    d['letterHighlights'] = accents(letter,[rows[name][0] for name,_ in QUOTES])
    return d, lengths
