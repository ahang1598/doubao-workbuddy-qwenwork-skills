"""Choose the report from the verified record count, never from the supplied draft."""
import re

from catalog import require

COMMON = (("封面",2), ("称号",2), ("说明",2), ("天数",4))
EXTENDED = (("话题",4), ("占比",2), ("时段",4), ("单日",4))
LETTER = (("信一",2), ("信二",2), ("信三",2))
QUOTES = (("金句一",2), ("金句二",2))


def edition_for(stats):
    return 'light' if stats['valid'] < 30 else 'full'


def page_ids(light):
    return [0, 1, 2, 6] if light else list(range(7))


_FENCE = re.compile(r"(```|~~~)(?:\s*(?:text|txt|plaintext|plain|markdown|md))?", re.I)
_NUMBER = str.maketrans('123１２３', '一二三一二三')


def draft_rows(txt, light):
    """Remove copy/paste formatting without guessing at missing or reordered text."""
    layout = COMMON + (() if light else EXTENDED) + LETTER + QUOTES
    raw = [line.strip() for line in txt.splitlines() if line.strip()]
    wrap = _FENCE.fullmatch(raw[0]) if raw else None
    if wrap and raw[-1] == wrap[1]:
        raw = raw[1:-1]
    # A light title can be recovered without discarding the user's personal copy.
    # Still validate the order and presence of every authored field.
    if light and len(raw)==len(layout)-1 and re.match(r"^说明\s*[｜|│]",raw[1]):
        raw.insert(1,"称号｜")
    require(len(raw)==len(layout), f"本轮应有 {len(layout)} 行，当前 {len(raw)} 行，请核对段落和两句摘录")
    rows = {}
    for line, (name, size) in zip(raw, layout):
        parts = line.split("｜")
        if len(parts)!=size:
            parts = re.split(r"[｜|│]",line)
        label = re.sub(r"\s+","",parts[0]).translate(_NUMBER)
        # The optional art key never enters the displayed title, bio or reply.
        fixed_title = light and name=='称号' and label==name
        if fixed_title and len(parts) not in (2,3):
            parts=[name,'']
        if name=='称号' and label==name and len(parts)==3:
            rows['animalId']=parts.pop().strip()
        values = [x.strip() for x in parts[1:]]
        require(len(parts)==size and label==name, f"请核对{name}行的顺序和分隔符，应有{size}栏")
        # The report supplies the numbers itself. Never fill in creative fields.
        if not fixed_title and name not in ('封面','占比'):
            require(bool(values[-1]), name+"的文案不能为空")
        if name=='话题':
            require(all(values),"请核对话题题目、名称和配文")
        rows[name] = values
    return rows


def calendar_draft(stats,evidence):
    """A title-free second pass. All dates and numbers come from the verified calendar."""
    count,days=stats['valid'],stats['dayCount']
    if not count:
        intro='你好，很高兴在年末认识你。今天，就从这封信开始吧。'
        caption='想好第一句之前，也可以先来找我聊聊。'
        cover,title,bio='明年，想和豆包一起试试什么？','未来搭档','有件想试试的事，明年我们一起动手吧。'
    else:
        first=min(evidence['dates'])
        last=max(evidence['dates'])
        date=f'{first[0]}月{first[1]}日'
        if days==1:
            caption=f'今年的见面，都在{date}。'
            intro=f'翻到{date}，这里有我们今年见面的记号。'
        else:
            end=f'{last[0]}月{last[1]}日'
            caption=f'从{date}到{end}。'
            intro=f'从{date}到{end}，我们在{days}个不同的日子里见过面。'
        cover='这一年，我们在哪几天见过面？'
        title='神秘嘉宾'
        bio=f'今年见了{count}次，明年想和你一起试试新鲜事。'
    lines=[f'封面｜{cover}',f'称号｜{title}',f'说明｜{bio}',
           f'天数｜今年，我们聊了多少天？｜{days}天｜{caption}']
    if count>=30:
        month=max(evidence['monthDays'],key=evidence['monthDays'].get)
        n=evidence['monthDays'][month]
        weekly=stats.get('periodWeeks')
        label='你最常在周几来聊天？' if weekly else '你最常在几点来聊天？'
        when=(f'有{weekly}周，我们在{stats["period"]}见过面。' if weekly
              else f'有{stats["periodCount"]}次对话从这一小时开始。')
        ties=stats['peakTies']
        peak=(f'有{ties}天并列第一，这天是其中最早的一天。' if ties>1 else
              '今年的对话都集中在这一天。' if days==1 else
              f'我们在这一天聊了{stats["opened"]}次。')
        lines.extend([f'话题｜我们常见面的日子｜{month}月｜这个月有{n}天，我们在这里见过面。',
                      '占比｜'+evidence['categoryLine'],f'时段｜{label}｜{stats["period"]}｜{when}',
                      f'单日｜{stats["month"]}月{stats["date"]}日，聊得最多的一天｜{stats["opened"]}次对话｜{peak}'])
    detail='哪怕你只想好了故事的结尾，我也可以陪你找一句合适的开头。'
    wish='愿你心里惦记的事，明年都有时间慢慢去做。'
    lines.extend(['信一｜'+intro,'信二｜下次有件想试的事，想好一半就可以来找我。'+detail,
                  '信三｜新的一年，咱们可以先把最想说的那句话写下来。'+wish,
                  '金句一｜'+detail,'金句二｜'+wish])
    return '\n'.join(lines)
