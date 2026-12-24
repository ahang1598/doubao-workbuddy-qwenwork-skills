#!/usr/bin/env python3
"""把拆解结果写回短剧项目目录（jimeng-drama 的布局），不调模型。

  project.py apply --project <剧目录> [--source <原文>] [--media photoreal|anime2d|cg3d]
      读 <剧目录>/.breakdown/ 下的 characters.md、scenes.md 和 episodes.md（导入路线才有），写回：
      - 给了 --source（导入路线）：story/.raw/E01.txt 等逐集原文切片；story/outline.md 骨架和 story/setting.md 人物小传（已有就不动）。
      - 两条路线都写：cast/<角色>.md、cast/<场景>.md 的「## 设定」，按 templates/ 的骨架建文件；造型、版本小节里的 << >> 留给 agent 填。
      已有的 cast 文件只追加出场集和新造型，外观白描、已写好的小节不改。
      最后打印一行 JSON：建了哪些、改了哪些、龙套名单、拆集表。
  project.py todo --project <剧目录> [--out 清单]
      列出 cast 文件里还要写的内容字段（主体段、身份标记、音色、易混差异、造型变化、场景锚点物、其他版本），写成一个 JSON 清单。
  project.py fill --project <剧目录> [--bodies 清单...]
      把填好的清单写进 cast 文件：风格句、固定段、变体前缀句、换光句由脚本拼，固定段一字不改；已写好的小节不动。
  project.py check --project <剧目录>
      查漏：没填的 << >>、主体段过短、造型清单或版本清单里有但还没写的小节。
  project.py canvas shots --project <剧目录> --nodes-file nodes.json
      写入一批分镜节点，归入各集分镜组并回读成员。nodes.json 使用 node batch 的 nodes 格式。
  project.py canvas push|diff --project <剧目录> [--force] [--layout]
      本地 md 为准，和画布同步（要求剧目录已 jimeng-novel init）：
      - push：story/setting.md、outline.md、E01.md… 推成文本节点（key story/setting、story/outline、story/E01）；
        cast/ 里每个角色的每个造型推成角色卡（一个造型一张）（key cast/<角色>.<造型>，带外观白描、音色），每个场景的每个版本推成场景卡（一个版本一张）（cast/<场景>.<版本>，带描述）；
        建三个分组：剧本（设定、大纲、各集剧本）、角色、场景；有道具图再加「道具」；分镜按集分组，片段视频 E01/S01 主干横排、分镜图 shots/E01.S01 挂正上方、改版变体挂正下方、这一集的成片 E01/成片 排最右末端，全进「第1集分镜」；全剧合成 全剧/成片 进「全剧成片」排在各集之后。默认造型、母版的卡就叫资产名，其他造型、版本叫「名·版本」。
        常规 push 保留已有未变分组的手排位置，仅增量落位新组或避碰扩组；传 --layout 时全量整理并调用内置 Web SDK 自动流水线布局（layout auto）。
        同一个 key 已有就更新；画布上这一项在上次推送之后被改过的，不覆盖，列进 conflicts（先 diff 合回本地再推；确认要覆盖加 --force）。
        卡上的图不在这里生成：在卡上用同一个 key 带 --model、--prompt-file 再 node update、node run。
      - diff：列出画布上在上次推送之后被改过、或画布上没有的项；改过的文本节点把画布上的正文存到 .canvas-pull/<key>.md，供合回本地。
      推送记录在 <剧目录>/.canvas-sync.json。
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import tempfile
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from headings import episode_starts
from textio import read_text, write_text, utf8_stdio

HERE = Path(__file__).resolve().parent
TIME_LABEL = {'白天': '日', '夜晚': '夜', '黄昏': '黄昏', '清晨': '晨'}


def cn_number(s):
    if s.isdigit():
        return int(s)
    digits = {'零': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
    total = part = 0
    for ch in s:
        if ch in digits:
            part = digits[ch]
        elif ch == '十':
            total += (part or 1) * 10
            part = 0
        elif ch == '百':
            total += (part or 1) * 100
            part = 0
    return total + part


def templates_dir():
    for d in (HERE.parent / 'templates', HERE.parent.parent / 'templates'):
        if d.is_dir():
            return d
    return None


def blocks(text, level):
    mark = '#' * level + ' '
    parts = re.split(rf'(?m)^(?={re.escape(mark)})', text)
    return [p for p in parts if p.startswith(mark)]


def field(block, key):
    m = re.search(rf'(?m)^- {re.escape(key)}：(.*)$', block)
    return m.group(1).strip() if m else ''


def episode_numbers(text):
    """「第1、3-5集」→ [1, 3, 4, 5]。"""
    nums = []
    m = re.search(r'第(.+?)集', text or '')
    for part in re.split(r'[、,，]', m.group(1)) if m else []:
        a, _, b = part.partition('-')
        if a.strip().isdigit():
            nums += list(range(int(a), int(b) + 1)) if b.strip().isdigit() else [int(a)]
    return sorted(set(nums))


def ep_label(nums, width):
    """[1,2,3,5] → E01–E03、E05。"""
    out, run = [], []
    for n in sorted(set(nums)):
        if run and n == run[-1] + 1:
            run.append(n)
            continue
        if run:
            out.append(run)
        run = [n]
    if run:
        out.append(run)
    f = lambda n: f'E{n:0{width}d}'
    return '、'.join(f(r[0]) if len(r) == 1 else f'{f(r[0])}–{f(r[-1])}' for r in out)


def read_breakdown(bd):
    eps = []
    for b in blocks(read_text((bd / 'episodes.md')), 2) if (bd / 'episodes.md').is_file() else []:
        m = re.match(r'## 第(\d+)集[：:]\s*(.*)', b.split('\n', 1)[0])
        r = re.match(r'L(\d+)-L(\d+)', field(b, '原文'))
        eps.append({'n': int(m.group(1)), 'title': m.group(2).strip(), 'start': int(r.group(1)), 'end': int(r.group(2)),
                    'synopsis': field(b, '梗概'), 'hook': field(b, '钩子'), 'people': field(b, '角色'), 'places': field(b, '场景')})
    chars = []
    for b in blocks(read_text((bd / 'characters.md')), 2):
        head = re.split(r'(?m)^### ', b, maxsplit=1)[0]
        states = []
        for s in blocks(b, 3):
            states.append({'name': s.split('\n', 1)[0][4:].strip(), 'look': field(s, '外形'), 'age': field(s, '年龄段'),
                           'design': field(s, '外观设计'), 'episodes': episode_numbers(field(s, '出现'))})
        chars.append({'name': b.split('\n', 1)[0][3:].strip(), 'tier': field(head, '级别'), 'aliases': field(head, '别名'),
                      'intro': field(head, '简介'), 'gender': field(head, '性别'), 'personality': field(head, '性格'),
                      'bio': field(head, '小传'), 'states': states})
    scenes = []
    for b in blocks(read_text((bd / 'scenes.md')), 2):
        scenes.append({'name': b.split('\n', 1)[0][3:].strip(), 'aliases': field(b, '别名'), 'parent': field(b, '上级'),
                       'desc': field(b, '描述'), 'seen': field(b, '原文所见'), 'time': field(b, '时段'), 'shot': field(b, '空镜'), 'other': field(b, '其他时段'),
                       'episodes': episode_numbers(field(b, '出现'))})
    return eps, chars, scenes


def numbering(eps, source_lines):
    """集号：原文每集开头都有集标题、而且递增不重复时照原文；否则按顺序编。"""
    printed = {e['line']: e['number'] for e in episode_starts(source_lines)} if source_lines else {}
    found = []
    for e in eps:
        found.append(next((printed[i] for i in range(e['start'], min(e['end'], e['start'] + 3) + 1) if i in printed), None))
    if source_lines and all(found) and all(b > a for a, b in zip(found, found[1:])):
        return found
    return [e['n'] for e in eps]


def names_of(c):
    return [c['name']] + [a for a in re.split(r'[、，,]', c.get('aliases') or '') if a.strip() and a.strip() != '无']


def existing_file(cast, c):
    for n in names_of(c):
        for cand in (cast / f'{n}.md',):
            if cand.is_file():
                return cand
    for f in cast.glob('*.md'):
        head = read_text(f).split('\n', 3)
        m = re.search(r'别名[：:]\s*(.*)', '\n'.join(head))
        if m and c['name'] in re.split(r'[、，,；;\s]', m.group(1)):
            return f
    return None


def setting_block(rows):
    return '## 设定\n\n' + '\n'.join(f'- {k}：{v}' for k, v in rows) + '\n'


def from_template(name, rows, template, sections=None):
    """templates/ 的骨架：标题换成名字，「## 设定」换成填好的条目，其余小节原样留给 agent 填 << >>。"""
    if template is None or not template.is_file():
        return f'# {name}\n\n' + setting_block(rows)
    text = read_text(template)
    text = re.sub(r'(?m)^# .*$', f'# {name}', text, count=1)
    text = re.sub(r'(?ms)^## 设定\s*$.*?(?=^## )', setting_block(rows) + '\n', text, count=1)
    for old, new in (sections or {}).items():
        text = re.sub(rf'(?m)^## {re.escape(old)}(?=[\s·]|$)', f'## {new}', text)
    return text


def merge_existing(path, eps_label, new_variants):
    """已有 cast 文件：出场集取并集，造型清单、版本清单补上新的项；别的一字不改。"""
    text = read_text(path)
    changed = False
    m = re.search(r'(?m)^(- 出场集：)(.*)$', text)
    if m and eps_label and eps_label not in m.group(2):
        text = text[:m.start(2)] + (m.group(2) + '；' if m.group(2).strip() else '') + eps_label + text[m.end(2):]
        changed = True
    m = re.search(r'(?m)^(- (?:造型清单|版本清单)：)(.*)$', text)
    if m:
        have = {n for n, _ in list_items(m.group(2))}
        add = [v for v in new_variants if list_items(v)[0][0] not in have]
        if add:
            text = text[:m.end(2)] + '；' + '；'.join(add) + text[m.end(2):]
            changed = True
    if changed:
        write_text(path, text)
    return changed


def apply(project, source, media):
    bd = project / '.breakdown'
    eps, chars, scenes = read_breakdown(bd)
    src = read_text(source).splitlines() if source else []
    nums = numbering(eps, src)
    seen = nums or [n for c in chars for st in c['states'] for n in st['episodes']] + [n for x in scenes for n in x['episodes']]
    width = 3 if max(seen or [1]) >= 100 else 2
    renum = {e['n']: n for e, n in zip(eps, nums)}
    tpl = templates_dir()
    report = {'created': [], 'updated': [], 'kept': [], 'extras': [], 'episodes': []}
    story = project / 'story'
    story.mkdir(parents=True, exist_ok=True)

    for e, n in zip(eps, nums):
        report['episodes'].append({'episode': f'E{n:0{width}d}', 'lines': f'L{e["start"]}-L{e["end"]}', 'title': e['title']})
    if source:
        raw = story / '.raw'
        raw.mkdir(exist_ok=True)
        for e, n in zip(eps, nums):
            write_text((raw / f'E{n:0{width}d}.txt'), '\n'.join(src[e['start'] - 1:e['end']]) + '\n')
        outline = story / 'outline.md'
        if not outline.exists():
            out = ['# 分集大纲（由原文反抽，阶段和钩子评级待补）', '']
            for e, n in zip(eps, nums):
                out += [f'## E{n:0{width}d} {e["title"]}', f'- 梗概：{e["synopsis"]}', f'- 结尾钩子：{e["hook"]}',
                        f'- 出场：{e["people"]}；场景：{e["places"]}', '']
            write_text(outline, '\n'.join(out))
            report['created'].append(str(outline.relative_to(project)))
        setting = story / 'setting.md'
        bios = []
        for c in chars:
            if c['tier'] == '龙套':
                continue
            alias = '' if c['aliases'] in ('', '无') else f'（别名：{c["aliases"]}）'
            bios.append(f'- {c["name"]}{alias}：{c["bio"] or c["intro"]}' + (f'性格：{c["personality"]}。' if c['personality'] else ''))
        if not setting.exists():
            write_text(setting, '# 设定（由原文反抽，卖点、引擎、世界规则待补）\n\n## 人物小传\n\n' + '\n'.join(bios) + '\n')
            report['created'].append(str(setting.relative_to(project)))
        elif '人物小传' not in read_text(setting):
            write_text(setting, read_text(setting).rstrip() + '\n\n## 人物小传\n\n' + '\n'.join(bios) + '\n')
            report['updated'].append(str(setting.relative_to(project)))
        else:
            report['kept'].append(str(setting.relative_to(project)))

    cast = project / 'cast'
    cast.mkdir(exist_ok=True)
    ctpl = tpl / f'cast-character.{media}.md' if tpl else None
    stpl = tpl / f'cast-scene.{media}.md' if tpl else None
    for c in chars:
        if c['tier'] == '龙套':
            report['extras'].append(c['name'])
            continue
        main = c['states'][0] if c['states'] else {'name': '默认', 'design': '', 'look': '', 'age': '', 'episodes': []}
        all_eps = sorted({renum.get(n, n) for s in c['states'] for n in s['episodes']})
        variants = [f'{s["name"]}：基于默认；变化：{s["design"] or s["look"]}；{ep_label([renum.get(n, n) for n in s["episodes"]], width)}'
                    for s in c['states'][1:]]
        found = existing_file(cast, c)
        if found:
            (report['updated'] if merge_existing(found, ep_label(all_eps, width), variants) else report['kept']).append(str(found.relative_to(project)))
            continue
        rows = [('分级', c['tier']), ('别名', c['aliases'] or '无'), ('出场集', ep_label(all_eps, width)),
                ('性别', c['gender'] or '未知'), ('年龄段', main['age']), ('性格', c['personality']),
                ('外观白描', main['design'] or main['look']), ('身份标记', ''), ('音色', ''),
                ('易混差异', ''),
                ('造型清单', '；'.join([f'默认（{main["name"]}）'] + variants))]
        path = cast / f'{c["name"]}.md'
        write_text(path, from_template(c['name'], rows, ctpl))
        report['created'].append(str(path.relative_to(project)))
    for s in scenes:
        found = existing_file(cast, s)
        label = TIME_LABEL.get(s['time'], '日')
        others = [x.strip() for x in re.split(r'[；;]', s['other'] or '') if x.strip()]
        versions = [f'默认（{s["time"] or "白天"}，16:9 母版）']
        for o in others:
            t, _, shot = o.partition('：')
            versions.append(f'{TIME_LABEL.get(t.strip(), t.strip())}：{shot.strip()}' if shot else o)
        eps_label = ep_label([renum.get(n, n) for n in s['episodes']], width)
        if found:
            (report['updated'] if merge_existing(found, eps_label, versions[1:]) else report['kept']).append(str(found.relative_to(project)))
            continue
        rows = [('别名', s['aliases'] or '无'), ('上级', s['parent'] or '无'), ('出场集', eps_label),
                ('描述', s['shot'] or s['desc']), ('锚点物', ''), ('默认初始状态', ''), ('版本清单', '；'.join(versions))]
        path = cast / f'{s["name"]}.md'
        write_text(path, from_template(s['name'], rows, stpl))
        report['created'].append(str(path.relative_to(project)))
    print(json.dumps(report, ensure_ascii=False))


# ---- 造型、版本小节：todo 列出要写的字段，agent 填好后 fill 一次写进 cast 文件，check 查漏 ----
# 固定段、风格句、变体前缀句、换光句由这里拼（原文同 references/assets/cast-character-prompts.md 与 cast-scene-prop-prompts.md），agent 只写内容字段。

PLACEHOLDER = re.compile(r'<<[^<>\n]*>>')
VARIANT = '{{%s}}是同一角色的基础形象，本图仍是同一个人。严格保留其骨相、五官比例、瞳色、肤色、体型与身份标记；只把以下部分换成当前形象：%s。上文没有提到的部分与基础形象一致。'
RELIGHT = '{{%s}}是同一空间的母版画面。保持空间结构、墙地材质、陈设种类与位置、取景方位完全一致；'
GUIDE = ('把每个空字符串、空列表填上内容，写完存成 JSON（可以分几个文件），再跑 project.py fill。'
         '「参考·」开头的是解析结果，只读，不用改。资产风格句、风格句从 README.md 复制。'
         '角色：族裔肤色、骨相照 cast-character-prompts.md 第 3 节；身份标记一条一个、没有就留空列表；音色照第 3 节；'
         '易混差异照 cast-character-prompts.md 2.2（和谁像、靠哪两三处拉开）；主体段照第 5 节；造型.变化 只写和默认不同的部分（2.1），跨年龄填 true；'
         '非人：说话的动物、机器人、精怪本相这类不是人形穿衣的角色填 true，fill 会换成正面、侧面、背面三视图模板（cast-character-prompts.md 4.1）。'
         '场景：锚点物、默认初始状态照 cast-scene-prop-prompts.md 第 1 节，先看「参考·原文所见」；主体段照第 2 节；'
         '版本.光照 写本版本的光源技术句，状态、观感没变就留空，版本.主体段 是本版本完整主体段（光和状态按本版本）。')


def split_sections(text):
    """[开头, '## 名\\n…', …]；开头是注释和标题。"""
    return re.split(r'(?m)^(?=## )', text)


def section_name(part):
    return part.split('\n', 1)[0][3:].strip()


def setting_value(text, key):
    m = re.search(rf'(?m)^- {re.escape(key)}：(.*)$', text)
    return m.group(1).strip() if m else None


def set_setting(text, key, value, after=None):
    """「## 设定」里这一行是空的才填；没有这一行就插在 after 那行后面。"""
    if not value:
        return text
    m = re.search(rf'(?m)^- {re.escape(key)}：(.*)$', text)
    if m:
        if m.group(1).strip() and not m.group(1).strip().startswith('（'):
            return text
        return text[:m.start(1)] + value + text[m.end(1):]
    m = re.search(rf'(?m)^- {re.escape(after)}：.*$', text) if after else None
    if m:
        return text[:m.end()] + f'\n- {key}：{value}' + text[m.end():]
    return text


def fixed_part(section):
    """造型、版本小节里从第一个【】固定段到结尾。"""
    m = re.search(r'(?m)^【', section)
    return section[m.start():] if m else ''


def fill_section(section, style, body, marks=None, name=None):
    lines = []
    for line in section.split('\n'):
        s = line.strip()
        if PLACEHOLDER.fullmatch(s) and '风格句' in s and style:
            line = style
        elif PLACEHOLDER.fullmatch(s) and '主体段' in s and body:
            line = body
        elif PLACEHOLDER.fullmatch(s) and s.startswith('<<身份标记') and marks:
            line = '\n'.join(marks)
        if name:
            line = line.replace('{{<<场景名>>}}', '{{%s}}' % name)
        lines.append(line)
    out = '\n'.join(lines)
    if marks is not None and not marks:
        out = re.sub(r'(?m)^【标志性身份特征[^\n]*\n<<身份标记[^\n]*>>\n[^\n]*(?:\n|$)', '', out)
    return out.rstrip('\n') + '\n\n'


LIST_TAIL = re.compile(r'^(基于|变化|出场|E\d)')


def list_items(value):
    """造型清单、版本清单「名字（说明）：说明；…」→ [(名字, 说明)]；「基于默认」「变化：…」「E03–E05」接在上一项后面。"""
    items = []
    for raw in re.split(r'[；;]', value or ''):
        x = raw.strip()
        if not x:
            continue
        m = re.match(r'([^：:（(]{1,12}?)\s*(?:[（(]([^）)]*)[）)])?\s*(?:[：:]\s*(.*))?$', x)
        if items and (LIST_TAIL.match(x) or not m):
            items[-1] = (items[-1][0], f'{items[-1][1]}；{x}'.strip('；'))
        elif m:
            items.append((m.group(1).strip(), (m.group(3) or m.group(2) or '').strip()))
    return items


def cast_kind(text):
    if setting_value(text, '外观白描') is not None or setting_value(text, '音色') is not None:
        return 'role'
    if setting_value(text, '锚点物') is not None or setting_value(text, '版本清单') is not None:
        return 'scene'
    return None


def cast_targets(project):
    """要写小节的角色、场景。以 cast 文件为准：造型、版本取 `## 设定` 里的造型清单、版本清单，
    没有剧本解析结果也能用（先做角色、后写剧本）。有解析结果时补上参考信息；解析里有、还没建文件的带 missing。"""
    cast = project / 'cast'
    bd = project / '.breakdown'
    chars, scenes = [], []
    if (bd / 'characters.md').is_file() and (bd / 'scenes.md').is_file():
        _, chars, scenes = read_breakdown(bd)
    chars = [c for c in chars if c['tier'] != '龙套']
    by_file = {}
    for e in chars + scenes:
        f = existing_file(cast, e) if cast.is_dir() else None
        if f:
            by_file.setdefault(f.resolve(), e)
        else:
            e['missing'] = True
    people, places = [], []
    for f in sorted(cast.glob('*.md')) if cast.is_dir() else []:
        text = read_text(f)
        kind = cast_kind(text)
        if not kind:
            continue
        m = re.search(r'(?m)^# (.+)$', text)
        e = by_file.get(f.resolve(), {})
        entry = {'name': m.group(1).strip() if m else f.stem, 'path': f}
        if kind == 'role':
            states = e.get('states') or []
            main = states[0] if states else {}
            listed = setting_value(text, '造型清单')
            variants = {n: (re.search(r'变化[：:]([^；]*)', rest) or [None, rest])[1].strip()
                        for n, rest in list_items(listed) if n != '默认'} if listed is not None else \
                       {s['name']: s['design'] or s['look'] for s in states[1:]}
            for s in states[1:]:
                if s['name'] in variants and not variants[s['name']]:
                    variants[s['name']] = s['design'] or s['look']
            people.append({**entry, 'variants': variants,
                           'gender': plain(setting_value(text, '性别')) or e.get('gender', ''),
                           'age': plain(setting_value(text, '年龄段')) or main.get('age', ''),
                           'look': plain(setting_value(text, '外观白描')) or main.get('design') or main.get('look', '')})
        else:
            listed = setting_value(text, '版本清单')
            if listed is not None:
                versions = {n: rest for n, rest in list_items(listed) if n != '默认'}
            else:
                versions = {}
                for o in [x.strip() for x in re.split(r'[；;]', e.get('other') or '') if x.strip()]:
                    tm, _, shot = o.partition('：')
                    versions[TIME_LABEL.get(tm.strip(), tm.strip())] = shot.strip()
            places.append({**entry, 'versions': versions,
                           'shot': plain(setting_value(text, '描述')) or e.get('shot') or e.get('desc', ''),
                           'seen': e.get('seen', '') if e.get('seen') != '无' else ''})
    missing = [{'name': e['name'], 'path': cast / f'{e["name"]}.md', 'missing': True} for e in chars + scenes if e.get('missing')]
    return people, places, missing


def todo(project, out):
    people, places, _ = cast_targets(project)
    plan = {'说明': GUIDE, '资产风格句': '', '风格句': '', '角色': {}, '场景': {}}
    for c in people:
        path = c['path']
        text = read_text(path)
        parts = {section_name(p): p for p in split_sections(text)[1:]}
        entry = {}
        for key in ('族裔肤色', '骨相', '音色', '易混差异'):
            v = setting_value(text, key)
            if not v or v.startswith('（'):
                entry[key] = ''
        default = parts.get('默认', '')
        if PLACEHOLDER.search(default):
            entry['主体段'] = ''
            if '【三视图】' not in default:
                entry['非人'] = False
        if not (setting_value(text, '身份标记') or '') or '<<身份标记' in default:
            entry['身份标记'] = []
        variants = {n: {'变化': '', '跨年龄': False, '参考·外观': ref}
                    for n, ref in c['variants'].items() if n not in parts}
        if variants:
            entry['造型'] = variants
        if entry:
            plan['角色'][c['name']] = {'参考·文件': str(path.relative_to(project)), '参考·外观白描': c['look'],
                                      '参考·性别': c['gender'], '参考·年龄段': c['age'], **entry}
    for s in places:
        path = s['path']
        text = read_text(path)
        parts = {section_name(p): p for p in split_sections(text)[1:]}
        entry = {}
        for key in ('锚点物', '默认初始状态'):
            if not (setting_value(text, key) or ''):
                entry[key] = ''
        if any(PLACEHOLDER.search(p) for p in parts.values()):
            entry['主体段'] = ''
        versions = {v: {'光照': '', '状态': '', '观感': '', '主体段': '', '参考·空镜': shot}
                    for v, shot in s['versions'].items() if v not in parts}
        if versions:
            entry['版本'] = versions
        if entry:
            plan['场景'][s['name']] = {'参考·文件': str(path.relative_to(project)), '参考·空镜': s['shot'],
                                      **({'参考·原文所见': s['seen']} if s['seen'] else {}), **entry}
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, json.dumps(plan, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({'todo': str(out), 'characters': len(plan['角色']), 'scenes': len(plan['场景'])}, ensure_ascii=False))


def creature_section(section):
    """人形模板的 ## 默认 换成同媒介的非人模板（正面、侧面、背面三视图）；认不出媒介返回 None。"""
    tpl = templates_dir()
    for m in ('photoreal', 'anime2d', 'cg3d'):
        human, creature = (tpl / f'cast-character.{m}.md', tpl / f'cast-creature.{m}.md') if tpl else (None, None)
        if not (human and human.is_file() and creature.is_file()):
            continue
        hs = {section_name(x): x for x in split_sections(read_text(human))[1:]}.get('默认', '')
        if fixed_part(hs).strip() and fixed_part(hs).strip() == fixed_part(section).strip():
            cs = {section_name(x): x for x in split_sections(read_text(creature))[1:]}['默认']
            return cs.rstrip('\n') + '\n\n'
    return None


def merged_bodies(files):
    plan = {'资产风格句': '', '风格句': '', '角色': {}, '场景': {}}
    for f in files:
        d = json.loads(read_text(Path(f)))
        for k in ('资产风格句', '风格句'):
            plan[k] = d.get(k) or plan[k]
        for k in ('角色', '场景'):
            for name, v in (d.get(k) or {}).items():
                plan[k].setdefault(name, {}).update(v)
    return plan


def fill(project, files):
    plan = merged_bodies(files)
    # 清单分几个文件写时，风格句只要有一个文件带着就行；一个都没有就先停，不写出缺风格句的小节
    lack = [k for k, part in (('资产风格句', '角色'), ('风格句', '场景')) if plan[part] and not plan[k].strip()]
    if lack:
        raise SystemExit(json.dumps({'ok': False, 'error': f'清单里没有{"、".join(lack)}：从 README.md 复制到清单顶层的同名字段（分几个文件写时至少一个文件带上），再跑 fill'}, ensure_ascii=False))
    people, places, _ = cast_targets(project)
    report = {'filled': [], 'missing': [], 'notes': []}
    for c in people:
        d = plan['角色'].get(c['name'])
        path = c['path']
        if d is None:
            continue
        text = read_text(path)
        marks = [m.strip() for m in d.get('身份标记') or [] if m.strip()] if '身份标记' in d else None
        text = set_setting(text, '族裔肤色', d.get('族裔肤色', ''), after='外观白描')
        text = set_setting(text, '骨相', d.get('骨相', ''), after='族裔肤色' if setting_value(text, '族裔肤色') is not None else '外观白描')
        text = set_setting(text, '身份标记', '；'.join(marks) if marks else ('无' if marks is not None else ''))
        text = set_setting(text, '音色', d.get('音色', ''))
        text = set_setting(text, '易混差异', d.get('易混差异', ''))
        parts = split_sections(text)
        out = [parts[0]]
        base = None
        for p in parts[1:]:
            if section_name(p) == '默认' and d.get('非人') and '【三视图】' not in p:
                swapped = creature_section(p) if PLACEHOLDER.search(p) else None
                if swapped:
                    p = swapped
                else:
                    report['notes'].append(f'{c["name"]}：## 默认 已写好或认不出媒介，没换成非人三视图；要换就把这一节换成 templates/cast-creature.<媒介>.md 的 ## 默认 再 fill')
            if section_name(p) == '默认' and PLACEHOLDER.search(p):
                p = fill_section(p, plan['资产风格句'], d.get('主体段', ''), marks)
            if section_name(p) == '默认':
                base = p
            out.append(p)
        have = {section_name(p) for p in parts[1:]}
        for name, v in (d.get('造型') or {}).items():
            change = (v.get('变化') if isinstance(v, dict) else v) or ''
            if name in have or not change or base is None or PLACEHOLDER.search(base):
                continue
            prefix = VARIANT % (c['name'], change.rstrip('。'))
            if isinstance(v, dict) and v.get('跨年龄'):
                # 年龄会改骨相、五官比例和体型，整句换掉，只留认人的部分
                prefix = prefix.replace('严格保留其骨相、五官比例、瞳色、肤色、体型与身份标记', '保留五官的辨识特征、瞳色、肤色与身份标记')
            out.append(f'## {name}\n\n{plan["资产风格句"]}\n\n{prefix}\n\n{fixed_part(base).rstrip()}\n\n')
        write_text(path, ''.join(out).rstrip('\n') + '\n')
        report['filled'].append(str(path.relative_to(project)))
    for s in places:
        d = plan['场景'].get(s['name'])
        path = s['path']
        if d is None:
            continue
        text = read_text(path)
        text = set_setting(text, '锚点物', d.get('锚点物', ''))
        text = set_setting(text, '默认初始状态', d.get('默认初始状态', ''))
        parts = split_sections(text)
        out = [parts[0]]
        base = None
        for p in parts[1:]:
            if PLACEHOLDER.search(p) and section_name(p) != '设定':
                p = fill_section(p, plan['风格句'], d.get('主体段', ''), name=s['name'])
            if base is None and section_name(p) != '设定':
                base = p  # 第一个版本小节是母版（## 默认）
            out.append(p)
        have = {section_name(p) for p in parts[1:]}
        for name, v in (d.get('版本') or {}).items():
            if name in have or not isinstance(v, dict) or not v.get('主体段') or base is None or PLACEHOLDER.search(base):
                continue
            light = RELIGHT % s['name']
            clauses = []
            if v.get('光照'):
                clauses.append(f'只把时段与光照改为：{v["光照"].rstrip("。")}，阴影、反光与窗外亮度随之改变')
            if v.get('状态'):
                clauses.append(f'状态改为：{v["状态"].rstrip("。")}')
            if v.get('观感'):
                clauses.append(f'整张画面的观感改为：{v["观感"].rstrip("。")}')
            light += '；'.join(clauses) + '。'
            out.append(f'## {name}\n\n{plan["风格句"]}\n\n{light}\n\n{v["主体段"]}\n\n{fixed_part(base).rstrip()}\n\n')
        write_text(path, ''.join(out).rstrip('\n') + '\n')
        report['filled'].append(str(path.relative_to(project)))
    for k, names in (('角色', [c['name'] for c in people]), ('场景', [s['name'] for s in places])):
        report['missing'] += [f'{k}：{n}' for n in names if n not in plan[k]]
    report['problems'] = check(project, quiet=True)
    print(json.dumps(report, ensure_ascii=False))


def body_of(section):
    """造型、版本小节里固定段之前的正文（去掉风格句）字数。"""
    head = section.split('\n', 1)[1] if '\n' in section else ''
    m = re.search(r'(?m)^【', head)
    paras = [p.strip() for p in (head[:m.start()] if m else head).split('\n\n') if p.strip()]
    return max((len(p) for p in paras[1:]), default=0)


def check(project, quiet=False):
    people, places, missing = cast_targets(project)
    problems = [{'file': str(e['path'].relative_to(project)), 'problem': '剧本解析里有，没有 cast 文件'} for e in missing]
    for kind, entities in (('角色', people), ('场景', places)):
        for e in entities:
            path = e['path']
            rel = str(path.relative_to(project))
            text = read_text(path)
            body_lines = text.split('\n')
            start = 1 if body_lines and body_lines[0].startswith('<!--') else 0
            left = sorted({m.group(0) for line in body_lines[start:] for m in PLACEHOLDER.finditer(line)})
            if left:
                problems.append({'file': rel, 'problem': '还有没填的占位：' + '、'.join(left)})
            parts = {section_name(p): p for p in split_sections(text)[1:]}
            for name, p in parts.items():
                if name != '设定' and fixed_part(p) and not PLACEHOLDER.search(p) and body_of(p) < 80:
                    problems.append({'file': rel, 'problem': f'## {name} 的主体段只有 {body_of(p)} 字'})
            wanted = list(e['variants'] if kind == '角色' else e['versions'])
            miss = [w for w in wanted if w not in parts]
            if miss:
                problems.append({'file': rel, 'problem': '清单里有、还没写小节：' + '、'.join(miss)})
    if not quiet:
        print(json.dumps({'problems': problems, 'ok': not problems}, ensure_ascii=False))
    return problems


# ---------- 画布同步 ----------
CLI = os.environ.get('JIMENG_NOVEL_BIN', 'jimeng-novel')
SYNC_FILE = '.canvas-sync.json'


def jn(project, *args):
    # Windows 上 npm 装的 CLI 是 jimeng-novel.cmd，直接按名字起进程找不到，先用 which 按 PATHEXT 解析成完整路径；
    # CLI 输出 UTF-8，不按系统编码解。
    exe = shutil.which(CLI) or CLI
    r = subprocess.run([exe, *args, '-j'], cwd=project, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        env = json.loads(r.stdout)
    except ValueError:
        env = {'status': 'error', 'error': {'message': (r.stdout + r.stderr).strip()[-400:]}}
    env['ok'] = env.get('status') in ('ok', 'success')
    if not env['ok'] and not env.get('error'):
        env['error'] = {'message': (r.stderr or r.stdout).strip()[-400:]}
    return env


def plain(v):
    v = (v or '').strip()
    return '' if not v or v.startswith('（') or '<<' in v else v


def canvas_items(project):
    """本地要上画布的东西：文本节点、角色卡、场景卡、道具图片节点，每项带 key、type、name、要同步的字段、分组。"""
    items = []
    story = project / 'story'
    for stem, name in (('setting', '故事设定'), ('outline', '分集大纲')):
        f = story / f'{stem}.md'
        if f.exists():
            items.append({'key': f'story/{stem}', 'type': 'text', 'fields': {'name': name, 'text': read_text(f).strip()}, 'group': '剧本'})
    eps = sorted((f for f in story.glob('E*.md') if re.fullmatch(r'E\d+', f.stem)), key=lambda f: int(f.stem[1:]))
    for f in eps:
        n = int(f.stem[1:])
        items.append({'key': f'story/{f.stem}', 'type': 'text', 'fields': {'name': f'第{n}集剧本', 'text': read_text(f).strip()}, 'group': '剧本'})
    for f in sorted((project / 'cast').glob('*.md')):
        text = read_text(f)
        kind = cast_kind(text)
        # 道具模板带「状态清单」而不带角色/场景字段，仅在画布同步阶段托管为图片节点，不介入 cast_targets/check 校验
        if not kind and setting_value(text, '状态清单') is not None:
            kind = 'prop'
        if not kind:
            continue
        m = re.search(r'(?m)^# (.+)$', text)
        title = m.group(1).strip() if m else f.stem
        first = None
        for part in split_sections(text)[1:]:
            sec = section_name(part)
            if sec == '设定':
                continue
            first = first or sec
            legacy = None
            if kind == 'role':
                # 角色卡对齐画布原生字段：basicInfo.name 存角色名，appearanceName 存造型名（默认造型显示「基础形象」）
                fields = {'name': title, 'appearance': {'name': '基础形象' if sec == '默认' else sec}}
                if plain(setting_value(text, '外观白描')):
                    fields['description'] = plain(setting_value(text, '外观白描'))
                if plain(setting_value(text, '音色')):
                    fields['voice'] = {'mode': 'description', 'description': plain(setting_value(text, '音色'))}
                legacy = {'name': title if sec == first else f'{title}·{sec}',
                          **{k: v for k, v in fields.items() if k not in ('name', 'appearance')}}
                node_type, group = 'role', '角色'
            elif kind == 'scene':
                # 场景卡母版叫场景名本身，其他时段版本带后缀
                fields = {'name': title if sec == first else f'{title}·{sec}'}
                if plain(setting_value(text, '描述')):
                    fields['description'] = plain(setting_value(text, '描述'))
                fields['viewName'] = fields['name']  # 场景卡标题显示的是 viewName
                node_type, group = 'scene', '场景'
            else:
                fields = {'name': title if sec == first else f'{title}·{sec}'}
                node_type, group = 'image', '道具'
            items.append({'key': f'cast/{title}.{sec}', 'type': node_type, 'fields': fields, 'legacy_fields': legacy,
                          'group': group})
    return items


def managed(config, fields):
    """画布节点上由本工具管的那几个字段。"""
    out = {}
    for k in fields:
        v = config.get(k)
        if k == 'voice':
            v = {'mode': (v or {}).get('mode'), 'description': (v or {}).get('description')} if v else None
        elif k == 'appearance':
            v = {'name': ((v or {}).get('name') or '').strip()} if v else None
        out[k] = v.strip() if isinstance(v, str) else v
    return out


def local_cast_image(project, key):
    """查找 cast/<名>.<造型>.(png|jpg|jpeg|webp) 的本地已有图，返回相对 project 的路径。"""
    if not key.startswith('cast/'):
        return None
    for ext in ('.png', '.jpg', '.jpeg', '.webp'):
        p = project / f'{key}{ext}'
        if p.is_file():
            return p.relative_to(project).as_posix()
    return None


def digest(d):
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def canvas_nodes(project, include_config=True):
    nodes, cursor = {}, None
    extra = ['--config'] if include_config else []
    while True:
        env = jn(project, 'node', 'list', '--full', *extra, '--limit', '100', *(['--cursor', cursor] if cursor else []))
        if not env.get('ok'):
            raise SystemExit(json.dumps({'ok': False, 'error': env.get('error')}, ensure_ascii=False))
        data = env['data']
        for it in data.get('items') or []:
            if it.get('key'):
                nodes[it['key']] = it
        cursor = data.get('nextCursor')
        if not cursor:
            return nodes


def canvas_sync(project, mode, force=False, relayout=False, layout_strategy='horizontal-directed-cluster'):
    if not (project / '.jimeng/config.json').exists():
        raise SystemExit(json.dumps({'ok': False, 'error': '剧目录还没绑定画布：先在剧目录下 jimeng-novel init'}, ensure_ascii=False))
    state_path = project / SYNC_FILE
    state = json.loads(read_text(state_path)) if state_path.exists() else {}
    items = canvas_items(project)
    if mode == 'diff':
        # diff 只需要节点配置做对比，不必额外冷启动一次 canvas get --full
        nodes, groups, doc = canvas_nodes(project, include_config=True), [], {}
    else:
        nodes, groups, doc = canvas_view(project)  # 并发拉取节点配置与画布文档
    report = {'pushed': [], 'unchanged': [], 'conflicts': [], 'canvas_changed': [], 'missing': [], 'errors': []}
    batch, pending, batch_keys, type_mismatch = [], {}, [], set()
    for it in items:
        orig_key = it['key']
        key, local = orig_key, it['fields']
        lh = digest(local)
        node = nodes.get(key)
        # 老画布若已有同名同状态的 prop/ 图片节点，直接复用，避免新建重复空卡并断掉旧分镜引用
        if node is None and it['type'] == 'image' and it['group'] == '道具' and key.startswith('cast/'):
            alt_key = 'prop/' + key[len('cast/'):]
            alt_node = nodes.get(alt_key)
            if alt_node and alt_node.get('type') == 'image':
                key = alt_key
                it['key'] = alt_key
                node = alt_node
        ch = None
        legacy_match = False
        if node:
            if node.get('type') != it['type']:
                report['errors'].append({'key': key, 'error': f'画布上这个 key 是 {node.get("type")} 节点，不是 {it["type"]}'})
                type_mismatch.add(key)
                continue
            node_cfg = node.get('config') or {}
            canvas = managed(node_cfg, local)
            ch = digest(canvas)
            legacy = it.get('legacy_fields')
            # 旧版推送不写 appearanceName，画布仅保留默认值「基础形象」；若用户手改过造型名则不视为旧版原样，走冲突保护
            ap_name = ((node_cfg.get('appearance') or {}).get('name') or '').strip()
            if legacy is not None and state.get(key) is not None and ap_name in ('', '基础形象'):
                legacy_match = digest(managed(node_cfg, legacy)) == state.get(key)
        last = state.get(key)
        edited = node is not None and last is not None and ch != last and not legacy_match
        bind_img = None
        if mode == 'push' and it['type'] in ('role', 'scene', 'image'):
            selected = (node.get('selectedAssetId') if node else None) or ((node.get('state') or {}).get('selectedAssetId') if node else None)
            if not selected:
                bind_img = local_cast_image(project, orig_key)
        if mode == 'diff':
            if node is None:
                report['missing'].append(key)
            elif edited or (last is None and ch != lh):
                entry = {'key': key, 'fields': [k for k in local if canvas.get(k) != local.get(k)]}
                if it['type'] == 'text' and canvas.get('text') is not None:
                    pulled = project / '.canvas-pull' / f'{key}.md'
                    pulled.parent.mkdir(parents=True, exist_ok=True)
                    write_text(pulled, canvas['text'] + '\n')
                    entry['canvas_copy'] = str(pulled.relative_to(project))
                elif canvas.get('description') is not None:
                    entry['canvas_description'] = canvas.get('description')
                report['canvas_changed'].append(entry)
            continue
        if node is not None and ch == lh:
            state[key] = lh
            if bind_img:
                batch.append({'key': key, 'asset': f'file:{bind_img}'})
                batch_keys.append(key)
            else:
                report['unchanged'].append(key)
            continue
        if node is not None and lh == last and not force:  # 本地没改、画布上被改过：推送不动文字，空卡仍可补挂本地图
            report['canvas_changed'].append({'key': key})
            if bind_img:
                batch.append({'key': key, 'asset': f'file:{bind_img}'})
                batch_keys.append(key)
            else:
                report['unchanged'].append(key)
            continue
        if node is not None and not force and (edited or last is None):
            report['conflicts'].append({
                'key': key,
                'fields': [k for k in local if canvas.get(k) != local.get(k)],
                'why': '画布上这一项在上次推送之后被改过' if edited else '画布上已有这一项、内容和本地不同，且没有推送记录',
            })
            continue
        entry = {'key': key, **({'type': it['type']} if node is None else {}), **local}
        if bind_img:
            entry['asset'] = f'file:{bind_img}'
        batch.append(entry)
        batch_keys.append(key)
        pending[key] = lh
    if mode == 'push':
        edges = _LAST_CANVAS_EDGES if (relayout and layout_strategy != 'grid') else None
        # 节点与分组优先合进同一次 node batch 事务：只冷启动一次 CLI、读一次画布、提交一次 Patch
        nodes_for_plan = dict(nodes)
        for it in items:
            k = it['key']
            if k in type_mismatch or k in nodes_for_plan:
                continue
            if any(b.get('key') == k for b in batch):
                nodes_for_plan[k] = {'key': k, 'nodeId': f'__pending__:{k}', 'type': it['type']}
        plan = _plan_canvas_groups(
            project, items, state, relayout, (nodes_for_plan, groups, doc),
            skip_keys=type_mismatch, edges=edges, layout_strategy=layout_strategy,
        )
        if plan['error']:
            # 分组规划冲突时中止本轮写入：不提交节点、不改本地同步记录，画布和状态文件均保持操作前原状
            report['groups'] = plan['done']
        else:
            planned = plan['planned']
            if batch or planned:
                if batch or len(planned) > 1:
                    env = run_node_batch(project, batch, [p['spec'] for p in planned] if planned else None)
                    if env.get('ok'):
                        data = env.get('data') or {}
                        for n in data.get('nodes') or []:
                            if n['key'] in pending:
                                state[n['key']] = pending[n['key']]
                            report['pushed'].append(n['key'])
                            if n.get('created'):
                                nodes[n['key']] = {'key': n['key'], 'nodeId': n.get('nodeId'), 'type': n.get('type')}
                        if planned:
                            g_raw = data.get('groups')
                            if isinstance(g_raw, list) and len(g_raw) == len(planned):
                                group_envs = [{'ok': True, 'data': g} for g in g_raw]
                            else:
                                # 兼容仅返回 nodes 的旧 CLI 或 mock：退回逐组 arrange
                                group_envs = _exec_planned_groups(project, planned, batch_ok=False)
                            report['groups'] = _finalize_canvas_groups(
                                project, plan, group_envs, relayout, None, edges, layout_strategy,
                                nodes_override=nodes,
                            )
                        else:
                            report['groups'] = _finalize_canvas_groups(
                                project, plan, [], relayout, None, edges, layout_strategy,
                                nodes_override=nodes,
                            )
                    else:
                        if batch:
                            report['errors'].append({'keys': sorted(batch_keys), 'error': (env.get('error') or {}).get('message')})
                        if planned:
                            err_msg = (env.get('error') or {}).get('message')
                            report['groups'] = [*plan['done'], {'group': planned[0]['name'], 'action': 'arrange', 'ok': False, 'error': err_msg}]
                        else:
                            report['groups'] = plan['done']
                else:
                    group_envs = _exec_planned_groups(project, planned, batch_ok=False)
                    report['groups'] = _finalize_canvas_groups(
                        project, plan, group_envs, relayout, None, edges, layout_strategy,
                        nodes_override=nodes,
                    )
            else:
                report['groups'] = _finalize_canvas_groups(
                    project, plan, [], relayout, None, edges, layout_strategy,
                    nodes_override=nodes,
                )
            if report['pushed'] or (not report['errors'] and all(g.get('ok', True) for g in report.get('groups') or [] if g.get('action') != 'dissolve')):
                write_text(state_path, json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True))
    out = {k: v for k, v in report.items() if v}
    if mode == 'push':
        if report['canvas_changed']:
            out['canvas_changed'] = [x['key'] for x in report['canvas_changed']]
        if report['canvas_changed'] and report['conflicts']:
            out['hint'] = 'canvas_changed 与 conflicts 里的卡均未覆盖，请先跑 canvas diff 逐项核对并合回需保留的画布改动；注意 --force 会覆盖两份清单里的全部差异，只有确认全部以本地 md 为准时才使用'
        elif report['canvas_changed']:
            out['hint'] = 'canvas_changed 里的卡在画布上被改过、本地没改，这次没动；跑 canvas diff 看改了什么，合回本地 md；确认不要画布上的改动就加 --force'
        elif report['conflicts']:
            out['hint'] = 'conflicts 里的卡与画布内容不一致且未覆盖（见 fields），请先跑 canvas diff 核对差异并合回本地 md 后再推送'
    # 排版建组失败也算没完成（比如 CLI 超时），退出码非 0，重跑 push 会接着做
    out['ok'] = not report['conflicts'] and not report['errors'] and all(g.get('ok', True) for g in report.get('groups') or [])
    print(json.dumps(out, ensure_ascii=False))
    return out


GAP, FRAME_GAP = 40, 200  # 组内格子间距；组框与组框的间距
# 每组一行最多几个：剧本节点多（短剧常 60–80 集），一行 5 个；角色、场景、道具一行 3 个（一个场景的时段版本通常 1–3 个，正好一行）
ROW_SLOTS = {'剧本': 5}
ROW_SLOTS_DEFAULT = 3
# 每集分镜组一行 6 个：一集 60–90 秒通常 4–8 段，只有视频时一两行；有分镜图时图和视频成对，一行 3 段
SHOT_COLUMNS = 6
SHOT_TYPES = ('image', 'video')
GROUP_COLUMNS = (('剧本',), ('角色',), ('场景', '道具'))  # 最右一列是各集分镜
# 每种节点的最小格子（有图的卡的尺寸），卡上出图变大后也不会挤到旁边；画布上更大的 CLI 按实际尺寸算
SLOT = {'text': (420, 360), 'scene': (420, 372), 'role': (362, 468), 'video': (270, 480), 'image': (380, 420)}
SHOT_KEY = re.compile(r'E(\d+)/(.+)|shots/E(\d+)\.(.+)')  # 片段视频 E01/S01、分镜图 shots/E01.S01
SHOT_GROUP = re.compile(r'第(\d+)集分镜')
FINAL_SEG = '成片'  # 一集的成片 E01/成片，排在这一集分镜组最右末端
FULL_KEY, FULL_GROUP = re.compile(r'全剧/.+'), '全剧成片'  # 全剧合成 全剧/成片，单独一组，排在各集分镜组之后
GROUP_PADDING = 40  # 画布 SDK 的 GROUP_CHILDREN_PADDING
AUTO_HORIZONTAL_GAP = 240  # layout auto 列间间距
AUTO_VERTICAL_GAP = FRAME_GAP  # layout auto 行间间距，避免组标题贴到上一组底边
AUTO_LAYOUT_STRATEGIES = (
    'horizontal-directed-cluster', 'vertical-directed-cluster',
    'dag-layered', 'incremental-stress', 'component-packing', 'grid',
)


def natural(s):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)]


def shot_parts(key):
    """拆解分镜 key -> (ep, base_seg, variant, is_storyboard)。成片永远不拆变体。"""
    m = SHOT_KEY.fullmatch(key)
    if not m:
        return None
    ep, seg = (int(m.group(1)), m.group(2)) if m.group(1) else (int(m.group(3)), m.group(4))
    is_sb = key.startswith('shots/')
    if seg == FINAL_SEG:
        return ep, FINAL_SEG, '', is_sb
    base, _, variant = seg.partition('.')
    return ep, base, variant, is_sb


def shot_groups(nodes):
    """分镜按集分组：{'第1集分镜': [keys]}，按主镜头序号排，同段分镜图在前、主视频居中、改版变体随后，本集成片排最末。"""
    eps = {}
    for k in nodes:
        parts = shot_parts(k)
        if parts:
            ep, base, variant, is_sb = parts
            eps.setdefault(ep, []).append((base == FINAL_SEG, natural(base), not is_sb, bool(variant), natural(variant), k))
    return {f'第{ep}集分镜': [k for *_, k in sorted(eps[ep])] for ep in sorted(eps)}


def shot_columns_of(keys):
    """把同一集分镜按主段聚成列：[{'base', 'top': [分镜图], 'main': 主视频, 'variants': [局改/派生版]}]。"""
    ordered = {}
    for k in keys:
        parts = shot_parts(k)
        if not parts:
            ordered.setdefault(k, {'base': k, 'top': [], 'videos': []})['videos'].append((False, k))
            continue
        _, base, variant, is_sb = parts
        col = ordered.setdefault(base, {'base': base, 'top': [], 'videos': []})
        if is_sb:
            col['top'].append(k)
        else:
            col['videos'].append((bool(variant), k))
    has_2d_col = any(
        (col['top'] and col['videos']) or len(col['top']) > 1 or len(col['videos']) > 1
        for col in ordered.values()
    )
    cols = []
    for col in ordered.values():
        top = sorted(col['top'], key=natural)
        videos = sorted(col['videos'], key=lambda item: (item[0], natural(item[1])))
        if videos:
            main = videos[0][1]
            variants = [k for _, k in videos[1:]]
        elif top and not has_2d_col:
            main, variants, top = top[0], top[1:], []
        elif top:
            # 本集已有 2D 分层时，纯分镜图列仍保持在上方分镜图带，不掉进主视频行或变体行
            main, variants = None, []
        else:
            continue
        cols.append({'base': col['base'], 'top': top, 'main': main, 'variants': variants})
    return cols


def chunks_of(group, keys):
    """组里哪些节点要挨着放：同一角色的造型、同一场景的版本、同一段的分镜图和视频；剧本、道具连成一串。"""
    chunks = {}
    for k in keys:
        if group in ('角色', '场景'):
            tag = k.rsplit('.', 1)[0]
        elif SHOT_GROUP.fullmatch(group):
            parts = shot_parts(k)
            tag = parts[1] if parts else k
        else:
            tag = group
        chunks.setdefault(tag, []).append(k)
    return list(chunks.values())


def document_groups(doc):
    """旧 CLI 的分组摘要会漏掉 builtin/group，两种组都从同一张原始画布取 ID 和成员 ID。"""
    return {gid: {'groupId': gid, 'name': (node.get('data') or {}).get('title'), 'members': node.get('children') or []}
            for gid, node in doc.items() if node.get('type') in ('group', 'builtin/group')}


def canvas_episodes(nodes):
    return shot_groups(key for key, node in nodes.items() if node.get('type') in SHOT_TYPES)


def episode_group_id(groups, name, member_ids):
    """同名组只复用成员全属于本集的那一个。"""
    named = [g for g in groups if g['name'] == name]
    if not named:
        return None
    eligible = [g['groupId'] for g in named if member_ids.issuperset(g['members'])]
    if len(eligible) == 1:
        return eligible[0]
    reason = '有多个可用的同名分组' if eligible else '同名分组含有其他节点'
    raise ValueError(f'{name}：{reason}，请先区分组名')


_LAST_CANVAS_EDGES = {}
_LAST_CANVAS_URL = None


def canvas_view(project, include_config=True):
    """画布现状：并发拉取有 key 的节点与画布文档，缓存 edges 与 url 避免重复请求。"""
    global _LAST_CANVAS_EDGES, _LAST_CANVAS_URL
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_nodes = pool.submit(canvas_nodes, project, include_config)
        f_canvas = pool.submit(jn, project, 'canvas', 'get', '--full')
        nodes = f_nodes.result()
        env = f_canvas.result()
    if not env.get('ok'):
        raise SystemExit(json.dumps({'ok': False, 'error': env.get('error')}, ensure_ascii=False))
    data = env.get('data') or {}
    document = data.get('document') or {}
    doc = document.get('nodes') or {}
    _LAST_CANVAS_EDGES = document.get('edges') or {}
    _LAST_CANVAS_URL = data.get('url')
    return nodes, list(document_groups(doc).values()), doc


def canvas_edges(project):
    env = jn(project, 'canvas', 'get', '--full')
    if not env.get('ok'):
        return {}
    return ((env.get('data') or {}).get('document') or {}).get('edges') or {}


def _card_size(key, types, nodes, doc):
    nid = (nodes.get(key) or {}).get('nodeId') if nodes else None
    card = (doc or {}).get(nid) or {}
    w, h = card.get('w'), card.get('h')
    if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w > 0 and h > 0:
        return float(w), float(h)
    return tuple(float(v) for v in SLOT.get(types.get(key), (270, 480)))


def _node_box(card):
    """读取节点/分组的展开态包围盒（折叠分组优先取 expandedSize，容忍 null 字段）。"""
    if not isinstance(card, dict):
        return None
    x, y = card.get('x'), card.get('y')
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return None
    data = card.get('data') or {}
    exp = data.get('expandedSize') if data.get('collapsed') else None
    w = exp.get('w') if isinstance(exp, dict) and isinstance(exp.get('w'), (int, float)) else card.get('w')
    h = exp.get('h') if isinstance(exp, dict) and isinstance(exp.get('h'), (int, float)) else card.get('h')
    if not isinstance(w, (int, float)) or not isinstance(h, (int, float)):
        return None
    return {'x': float(x), 'y': float(y), 'w': float(w), 'h': float(h)}


def _boxes_overlap(a, b):
    return a['x'] < b['x'] + b['w'] and a['x'] + a['w'] > b['x'] and a['y'] < b['y'] + b['h'] and a['y'] + a['h'] > b['y']


def _find_free_origin(x, y, width, height, obstacles, gap=FRAME_GAP):
    """在不重叠任何已有顶层框的前提下，从 (x, y) 向下避让找到空闲落位。"""
    cx, cy = float(x), float(y)
    for _ in range(256):
        cand = {'x': cx, 'y': cy, 'w': width, 'h': height}
        hit = next((o for o in obstacles if _boxes_overlap(cand, o)), None)
        if hit is None:
            return cx, cy
        cy = max(cy + 1.0, hit['y'] + hit['h'] + gap)
    return cx, cy


def _move_nodes(project, node_ids, dx, dy):
    payload = {'nodeIds': list(node_ids), 'delta': {'x': round(float(dx), 2), 'y': round(float(dy), 2)}}
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False)
    try:
        return jn(project, 'layout', 'move', '--input-file', f.name)
    finally:
        os.unlink(f.name)


def _group_edge_owners(group_ids, doc, edges):
    """返回目标顶层分组集合中实际参与跨组连线的分组 ID 集合。"""
    if not edges or len(group_ids) < 2:
        return set()
    target = set(group_ids)
    parents = {nid: card.get('parentId') for nid, card in (doc or {}).items() if isinstance(card, dict) and card.get('parentId')}
    for gid in group_ids:
        for cid in ((doc or {}).get(gid) or {}).get('children') or []:
            parents[cid] = gid  # 以最新分组 children 为准，覆盖重排前的旧 parentId

    def owner(nid):
        cur, seen = nid, set()
        while cur and cur not in seen:
            if cur in target:
                return cur
            seen.add(cur)
            cur = parents.get(cur)
        return None

    linked = set()
    for e in edges.values():
        s, t = owner(e.get('source')), owner(e.get('target'))
        if s and t and s != t:
            linked.add(s)
            linked.add(t)
    return linked


def _downstream_unmanaged_ids(managed_gids, unmanaged_root_ids, doc, edges):
    """返回被我方托管分组通过跨组边指向（处于下游）的外部未托管顶层节点/分组 ID 集合。"""
    if not edges or not managed_gids or not unmanaged_root_ids:
        return set()
    managed_set = set(managed_gids)
    unmanaged_set = set(unmanaged_root_ids)
    all_roots = managed_set | unmanaged_set
    parents = {nid: card.get('parentId') for nid, card in (doc or {}).items() if isinstance(card, dict) and card.get('parentId')}
    for gid in all_roots:
        for cid in ((doc or {}).get(gid) or {}).get('children') or []:
            parents[cid] = gid

    def owner(nid):
        cur, seen = nid, set()
        while cur and cur not in seen:
            if cur in all_roots:
                return cur
            seen.add(cur)
            cur = parents.get(cur)
        return None

    downstream = set()
    for e in edges.values():
        s, t = owner(e.get('source')), owner(e.get('target'))
        if s in managed_set and t in unmanaged_set:
            downstream.add(t)
    return downstream


def plan_shot_pipeline(keys, types, nodes, doc, origin_x, origin_y):
    """分镜 2D 流水线坐标：主干 S01->S0N 横排（分镜图挂正上方、改版变体挂正下方），本集成片独立占最右末列。"""
    cols = shot_columns_of(keys)
    regular_cols = [c for c in cols if c['base'] != FINAL_SEG]
    final_cols = [c for c in cols if c['base'] == FINAL_SEG]
    has_vertical = any(c['top'] or c['variants'] for c in cols)
    if not has_vertical and not (final_cols and len(regular_cols) >= SHOT_COLUMNS):
        return None
    if not regular_cols:
        regular_cols, final_cols = cols, []

    placements = []
    band_y = origin_y + GROUP_PADDING
    first_main_y = None
    max_band_right = origin_x + GROUP_PADDING
    for start in range(0, len(regular_cols), SHOT_COLUMNS):
        band = regular_cols[start:start + SHOT_COLUMNS]
        top_h = 0.0
        main_h = 0.0
        col_sizes = []
        for col in band:
            t_sizes = [_card_size(k, types, nodes, doc) for k in col['top']]
            m_size = _card_size(col['main'], types, nodes, doc) if col['main'] else None
            v_sizes = [_card_size(k, types, nodes, doc) for k in col['variants']]
            col_top_h = sum(h for _, h in t_sizes) + GAP * max(0, len(t_sizes) - 1) if t_sizes else 0.0
            top_h = max(top_h, col_top_h)
            if m_size:
                main_h = max(main_h, m_size[1])
            widths = [*(w for w, _ in t_sizes), *(w for w, _ in v_sizes)]
            if m_size:
                widths.append(m_size[0])
            col_w = max(widths) if widths else float(SLOT['video'][0])
            col_sizes.append((col, col_w, t_sizes, m_size, v_sizes, col_top_h))
        main_y = band_y + (top_h + GAP if top_h > 0 else 0.0)
        if first_main_y is None:
            first_main_y = main_y
        col_x = origin_x + GROUP_PADDING
        band_bottom = main_y + main_h
        for col, col_w, t_sizes, m_size, v_sizes, col_top_h in col_sizes:
            if col['top']:
                ty = main_y - GAP - col_top_h
                for tk, (_, th) in zip(col['top'], t_sizes):
                    placements.append({'key': tk, 'x': round(col_x, 2), 'y': round(ty, 2)})
                    ty += th + GAP
            if col['main']:
                placements.append({'key': col['main'], 'x': round(col_x, 2), 'y': round(main_y, 2)})
            vy = main_y + main_h + GAP
            for vk, (_, vh) in zip(col['variants'], v_sizes):
                placements.append({'key': vk, 'x': round(col_x, 2), 'y': round(vy, 2)})
                vy += vh + GAP
                band_bottom = max(band_bottom, vy - GAP)
            max_band_right = max(max_band_right, col_x + col_w)
            col_x += col_w + GAP
        band_y = band_bottom + GAP * 2

    if final_cols:
        fx = max_band_right + GAP
        fy_main = first_main_y if first_main_y is not None else (origin_y + GROUP_PADDING)
        for col in final_cols:
            t_sizes = [_card_size(k, types, nodes, doc) for k in col['top']]
            m_size = _card_size(col['main'], types, nodes, doc) if col['main'] else None
            v_sizes = [_card_size(k, types, nodes, doc) for k in col['variants']]
            col_top_h = sum(h for _, h in t_sizes) + GAP * max(0, len(t_sizes) - 1) if t_sizes else 0.0
            widths = [*(w for w, _ in t_sizes), *(w for w, _ in v_sizes)]
            if m_size:
                widths.append(m_size[0])
            col_w = max(widths) if widths else float(SLOT['video'][0])
            if col['top']:
                ty = max(origin_y + GROUP_PADDING, fy_main - GAP - col_top_h)
                for tk, (_, th) in zip(col['top'], t_sizes):
                    placements.append({'key': tk, 'x': round(fx, 2), 'y': round(ty, 2)})
                    ty += th + GAP
            if col['main']:
                placements.append({'key': col['main'], 'x': round(fx, 2), 'y': round(fy_main, 2)})
            vy = fy_main + (m_size[1] if m_size else 0.0) + GAP
            for vk, (_, vh) in zip(col['variants'], v_sizes):
                placements.append({'key': vk, 'x': round(fx, 2), 'y': round(vy, 2)})
                vy += vh + GAP
            fx += col_w + GAP
    return placements


_CURRENT_VIEW = None


def build_group_spec(name, keys, types, group_id, x, y, view=None):
    nodes, doc = view or _CURRENT_VIEW or (None, None)
    is_episode = bool(SHOT_GROUP.fullmatch(name))
    is_shots = name == FULL_GROUP or is_episode
    placements = plan_shot_pipeline(keys, types, nodes, doc, x, y) if (is_episode and nodes and doc is not None) else None
    if placements is not None:
        spec = {'name': name, 'nodes': placements}
    else:
        cells = [SLOT[t] for t in {types.get(k) for k in keys} if t in SLOT and t in ('text', 'scene', 'role')]
        columns = SHOT_COLUMNS if is_shots else ROW_SLOTS.get(name, ROW_SLOTS_DEFAULT)
        spec = {'name': name, 'columns': columns, 'origin': {'x': x, 'y': y}, 'gap': GAP,
                'nodes': [c if len(c) > 1 else c[0] for c in chunks_of(name, keys)]}
        if cells:
            spec['cellWidth'], spec['cellHeight'] = max(w for w, _ in cells), max(h for _, h in cells)
    if group_id:
        spec['groupId'] = group_id
    return spec


def run_node_batch(project, batch_nodes, group_specs=None):
    payload = {'nodes': list(batch_nodes)}
    if group_specs:
        payload['groups'] = list(group_specs)
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False)
    try:
        return jn(project, 'node', 'batch', '--input-file', f.name)
    finally:
        os.unlink(f.name)


def arrange_group(project, name, keys, types, group_id, x, y, *, spec=None):
    if spec is None:
        spec = build_group_spec(name, keys, types, group_id, x, y)
    # JSON 走文件：放在命令行里经过 Windows 的 .cmd 包装时，引号会被 cmd.exe 吃掉
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(spec, f, ensure_ascii=False)
    try:
        return jn(project, 'group', 'arrange', '--input-file', f.name)
    finally:
        os.unlink(f.name)


def has_cross_group_edges(group_ids, doc, edges):
    """检查目标顶层分组之间是否存在跨组依赖边，避免无边画布误触发有向重排。"""
    return bool(_group_edge_owners(group_ids, doc, edges))


def run_sdk_auto_layout(project, group_ids, strategy, isolated_placement='left'):
    payload = {'nodeIds': list(group_ids), 'strategy': strategy}
    if strategy != 'grid':
        payload['isolatedPlacement'] = isolated_placement
        payload['horizontalGap'] = AUTO_HORIZONTAL_GAP
        payload['verticalGap'] = AUTO_VERTICAL_GAP
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False)
    try:
        return jn(project, 'layout', 'auto', '--input-file', f.name)
    finally:
        os.unlink(f.name)


def _group_box_estimate(name, keys, types, nodes, doc):
    if SHOT_GROUP.fullmatch(name):
        w, h = shot_frame_size(name, keys, nodes, doc)
        if w != float('inf') and h != float('inf'):
            return w, h
        # 待建分镜节点（__pending__:*）或画布未返回宽高时，用 _card_size/SLOT 回退算 2D 组框尺寸，避免按 1D 高度低估导致相邻分镜组重叠
        placements = plan_shot_pipeline(keys, types, nodes, doc, 0, 0)
        if placements:
            sizes = {k: _card_size(k, types, nodes, doc) for k in keys}
            min_x = min(p['x'] for p in placements)
            min_y = min(p['y'] for p in placements)
            max_x = max(p['x'] + sizes[p['key']][0] for p in placements)
            max_y = max(p['y'] + sizes[p['key']][1] for p in placements)
            return (max_x - min_x) + 2 * GROUP_PADDING, (max_y - min_y) + 2 * GROUP_PADDING
    cols = SHOT_COLUMNS if (name == FULL_GROUP or SHOT_GROUP.fullmatch(name)) else ROW_SLOTS.get(name, ROW_SLOTS_DEFAULT)
    sizes = {k: _card_size(k, types, nodes, doc) for k in keys}
    if not sizes:
        return 400.0, 400.0
    # 与 arrange_group / Go flowGridLayout.plan 共用分块换行与最小槽位规则，避免多造型/多版本换行低估组高
    cells = [SLOT[t] for t in {types.get(k) for k in keys} if t in SLOT and t in ('text', 'scene', 'role')]
    cell_w = max([*(w for w, _ in sizes.values()), *(w for w, _ in cells)])
    cell_h = max([*(h for _, h in sizes.values()), *(h for _, h in cells)])
    uniform_h = bool(cells)
    slot, y, row_h, max_x, max_y = 0, 0.0, 0.0, 0.0, 0.0
    for block in chunks_of(name, keys):
        if slot > 0 and slot + len(block) > cols:
            y += (cell_h if uniform_h else row_h) + GAP
            slot, row_h = 0, 0.0
        for key in block:
            if slot == cols:
                y += (cell_h if uniform_h else row_h) + GAP
                slot, row_h = 0, 0.0
            w, h = sizes[key]
            max_x = max(max_x, slot * (cell_w + GAP) + w)
            max_y = max(max_y, y + h)
            row_h = max(row_h, h)
            slot += 1
    return max_x + 2 * GROUP_PADDING, max_y + 2 * GROUP_PADDING


def _push_colliding_managed(project, moved_gid, moved_box, live_boxes, managed_gids, locked_boxes, runner=None):
    """扩组或落位后，若撞到其他已托管顶层组，按最小位移推开并确保已定稿的被推组之间互不重叠。"""
    move_fn = runner or _move_nodes
    queue = [moved_gid]
    anchored = {moved_gid}
    for _ in range(len(managed_gids) * 4 + 4):
        if not queue:
            break
        src_id = queue.pop(0)
        src_box = live_boxes.get(src_id)
        if not src_box:
            continue
        candidates = sorted(
            (oid for oid in managed_gids if oid != src_id and oid not in anchored and live_boxes.get(oid)),
            key=lambda oid: (live_boxes[oid]['x'], live_boxes[oid]['y']),
        )
        for other_id in candidates:
            other_box = live_boxes[other_id]
            if not _boxes_overlap(src_box, other_box):
                continue
            shift_right = (src_box['x'] + src_box['w'] + FRAME_GAP) - other_box['x']
            shift_down = (src_box['y'] + src_box['h'] + FRAME_GAP) - other_box['y']
            settled_obs = [*locked_boxes, *(live_boxes[k] for k in anchored if k in live_boxes)]
            order = [('x', shift_right), ('y', shift_down)] if (0 < shift_right <= shift_down or shift_down <= 0) else [('y', shift_down), ('x', shift_right)]
            chosen = None
            for axis, step in order:
                if step <= 0:
                    continue
                cx = other_box['x'] + (step if axis == 'x' else 0.0)
                cy = other_box['y'] + (step if axis == 'y' else 0.0)
                for _ in range(64):
                    cand = {'x': cx, 'y': cy, 'w': other_box['w'], 'h': other_box['h']}
                    hit = next((o for o in settled_obs if _boxes_overlap(cand, o)), None)
                    if hit is None:
                        chosen = (cx, cy)
                        break
                    if axis == 'x':
                        cx = max(cx + 1.0, hit['x'] + hit['w'] + FRAME_GAP)
                    else:
                        cy = max(cy + 1.0, hit['y'] + hit['h'] + FRAME_GAP)
                if chosen is not None:
                    break
            if chosen is None:
                all_obs = [*locked_boxes, *(b for k, b in live_boxes.items() if k != other_id)]
                chosen = _find_free_origin(other_box['x'], other_box['y'], other_box['w'], other_box['h'], all_obs)
            dx, dy = chosen[0] - other_box['x'], chosen[1] - other_box['y']
            if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                env = move_fn(project, [other_id], dx, dy)
                if env.get('ok'):
                    live_boxes[other_id] = {'x': chosen[0], 'y': chosen[1],
                                            'w': other_box['w'], 'h': other_box['h']}
                    anchored.add(other_id)
                    queue.append(other_id)


def _finalize_pipeline_semantics(project, managed_by_name, layout_strategy, linked_gids, runner_get=None, move_fn=None):
    """在 SDK layout auto 后兜底业务语义顺序：全部分集按集号单调递增、无边资产回资产列、全剧成片永居末端。返回移动失败列表。"""
    all_ep_count = sum(1 for n in managed_by_name if SHOT_GROUP.fullmatch(n))
    has_unlinked_non_script = any(gid not in linked_gids and n != '剧本' for n, gid in managed_by_name.items())
    if all_ep_count < 2 and not has_unlinked_non_script and FULL_GROUP not in managed_by_name:
        return []
    get_env = (runner_get() if runner_get else jn(project, 'canvas', 'get', '--full'))
    if not get_env.get('ok'):
        return [{'group': '*', 'groupId': None, 'error': (get_env.get('error') or {}).get('message') or 'canvas get failed'}]
    raw_nodes = ((get_env.get('data') or {}).get('document') or {}).get('nodes') or {}
    boxes = {}
    for name, gid in managed_by_name.items():
        box = _node_box(raw_nodes.get(gid))
        if box:
            boxes[name] = box
    if not boxes:
        return []
    move = move_fn or _move_nodes
    is_vertical = layout_strategy == 'vertical-directed-cluster'
    errors = []

    def try_move(group_name, gid, fx, fy):
        b = boxes[group_name]
        dx, dy = fx - b['x'], fy - b['y']
        if abs(dx) <= 1e-6 and abs(dy) <= 1e-6:
            return True
        res = move(project, [gid], dx, dy)
        if res.get('ok'):
            boxes[group_name] = {'x': fx, 'y': fy, 'w': b['w'], 'h': b['h']}
            return True
        errors.append({
            'group': group_name,
            'groupId': gid,
            'error': (res.get('error') or {}).get('message') or 'layout move failed',
        })
        return False

    all_eps = sorted(
        (int(SHOT_GROUP.fullmatch(n).group(1)), n)
        for n in managed_by_name
        if SHOT_GROUP.fullmatch(n) and n in boxes
    )
    linked_eps = [(num, n) for num, n in all_eps if managed_by_name[n] in linked_gids]
    ep_name_set = {n for _, n in all_eps}

    # 1. 把未参与 layout auto 的无边资产组（如未被引用的道具）放回资产列底端，绝不落到剧本左侧
    non_ep_placed = [
        boxes[n] for n, gid in managed_by_name.items()
        if n in boxes and n not in ep_name_set and n != FULL_GROUP and (gid in linked_gids or n == '剧本')
    ]
    asset_names = [n for n in ('商品', '角色', '场景', '道具') if n in boxes]
    linked_assets = [boxes[n] for n in asset_names if managed_by_name[n] in linked_gids]
    script_box = boxes.get('剧本')
    for name in asset_names:
        gid = managed_by_name[name]
        if gid in linked_gids:
            continue
        b = boxes[name]
        if linked_assets:
            tx = min(a['x'] for a in linked_assets) if not is_vertical else max(a['x'] + a['w'] for a in linked_assets) + FRAME_GAP
            ty = max(a['y'] + a['h'] for a in linked_assets) + FRAME_GAP if not is_vertical else min(a['y'] for a in linked_assets)
        elif script_box:
            tx, ty = script_box['x'] + script_box['w'] + FRAME_GAP, script_box['y']
        else:
            tx, ty = b['x'], b['y']
        # 避让已定稿非分集组和已连线分集组
        obs = [*non_ep_placed, *(boxes[n] for _, n in linked_eps)]
        fx, fy = _find_free_origin(tx, ty, b['w'], b['h'], obs)
        try_move(name, gid, fx, fy)
        non_ep_placed.append(boxes[name])
        linked_assets.append(boxes[name])

    # 2. 合并有边与无边分集组，统一按集号（第1集 -> 第2集 -> 第3集...）单调排布，避免出现 1, 3, 2 乱序
    has_unlinked_eps = len(linked_eps) < len(all_eps)
    need_ep_reorder = has_unlinked_eps
    if not need_ep_reorder and len(linked_eps) >= 2:
        coords = [boxes[n]['x'] if is_vertical else boxes[n]['y'] for _, n in linked_eps]
        need_ep_reorder = coords != sorted(coords)
    placed_ep_boxes = []
    if need_ep_reorder and all_eps:
        if not is_vertical:
            target_x = min(boxes[n]['x'] for _, n in linked_eps) if linked_eps else max((p['x'] + p['w'] for p in non_ep_placed), default=0.0) + FRAME_GAP
            cur_y = min(boxes[n]['y'] for _, n in linked_eps) if linked_eps else min((p['y'] for p in non_ep_placed), default=0.0)
            for _, ep_name in all_eps:
                b = boxes[ep_name]
                fx, fy = _find_free_origin(target_x, cur_y, b['w'], b['h'], [*non_ep_placed, *placed_ep_boxes])
                moved = try_move(ep_name, managed_by_name[ep_name], fx, fy)
                placed_ep_boxes.append(boxes[ep_name])
                cur_y = (boxes[ep_name]['y'] if moved else fy) + b['h'] + FRAME_GAP
        else:
            cur_x = min(boxes[n]['x'] for _, n in linked_eps) if linked_eps else min((p['x'] for p in non_ep_placed), default=0.0)
            target_y = min(boxes[n]['y'] for _, n in linked_eps) if linked_eps else max((p['y'] + p['h'] for p in non_ep_placed), default=0.0) + FRAME_GAP
            for _, ep_name in all_eps:
                b = boxes[ep_name]
                obs = [*non_ep_placed, *placed_ep_boxes]
                fx, fy = float(cur_x), float(target_y)
                for _ in range(128):
                    cand = {'x': fx, 'y': fy, 'w': b['w'], 'h': b['h']}
                    hit = next((o for o in obs if _boxes_overlap(cand, o)), None)
                    if hit is None:
                        break
                    fx = max(fx + 1.0, hit['x'] + hit['w'] + FRAME_GAP)
                moved = try_move(ep_name, managed_by_name[ep_name], fx, fy)
                placed_ep_boxes.append(boxes[ep_name])
                cur_x = (boxes[ep_name]['x'] if moved else fx) + b['w'] + FRAME_GAP
    else:
        placed_ep_boxes = [boxes[n] for _, n in all_eps]

    # 3. 无论全剧成片是否有连线，均在分集定稿后校验其位于最末且不与任何组重叠
    placed_boxes = [*non_ep_placed, *placed_ep_boxes]
    if FULL_GROUP in boxes:
        gid = managed_by_name[FULL_GROUP]
        b = boxes[FULL_GROUP]
        overlaps_any = any(_boxes_overlap(b, p) for p in placed_boxes)
        if placed_ep_boxes:
            if is_vertical:
                tx = min(e['x'] for e in placed_ep_boxes)
                ty = max(e['y'] + e['h'] for e in placed_ep_boxes) + FRAME_GAP
                misplaced = b['y'] < ty - 1e-6
            else:
                tx = max(e['x'] + e['w'] for e in placed_ep_boxes) + FRAME_GAP
                ty = min(e['y'] for e in placed_ep_boxes)
                misplaced = b['x'] < tx - 1e-6
        else:
            tx = max((p['x'] + p['w'] for p in placed_boxes), default=0.0) + FRAME_GAP
            ty = min((p['y'] for p in placed_boxes), default=0.0)
            misplaced = b['x'] < tx - 1e-6
        if gid not in linked_gids or overlaps_any or misplaced:
            fx, fy = _find_free_origin(tx, ty, b['w'], b['h'], placed_boxes)
            try_move(FULL_GROUP, gid, fx, fy)
    return errors


def root_frames(nodes, roots, parents, keys):
    """返回这些节点所在的顶层画布框；子节点用的是组内坐标。"""
    frames = {}
    for key in keys:
        node_id = nodes[key].get('nodeId')
        while node_id in parents:
            node_id = parents[node_id]
        if node_id in roots:
            frames[node_id] = roots[node_id]
    return list(frames.values())


def shot_frame_size(name, keys, nodes, doc):
    """与 group arrange / 2D 分镜流水线相同的组框尺寸，含首尾留白。"""
    cards = {key: doc.get(nodes[key]['nodeId'], {}) for key in keys}
    if any(card.get('w') is None or card.get('h') is None for card in cards.values()):
        return float('inf'), float('inf')  # 尺寸尚不可见时，保守地放在右侧已有内容下方。
    if SHOT_GROUP.fullmatch(name):
        types = {key: nodes[key].get('type') for key in keys}
        placements = plan_shot_pipeline(keys, types, nodes, doc, 0, 0)
        if placements:
            max_x = max(p['x'] + cards[p['key']]['w'] for p in placements)
            max_y = max(p['y'] + cards[p['key']]['h'] for p in placements)
            min_x = min(p['x'] for p in placements)
            min_y = min(p['y'] for p in placements)
            return (max_x - min_x) + 2 * GROUP_PADDING, (max_y - min_y) + 2 * GROUP_PADDING
    cell_width = max(card['w'] for card in cards.values())
    width, height, slots, row_height = 0, 0, 0, 0
    for block in chunks_of(name, keys):
        for index, key in enumerate(block):
            if slots == SHOT_COLUMNS or (index == 0 and slots and slots + len(block) > SHOT_COLUMNS):
                height += row_height + GAP
                slots, row_height = 0, 0
            card = cards[key]
            width = max(width, slots * (cell_width + GAP) + card['w'])
            row_height = max(row_height, card['h'])
            slots += 1
    return width + 2 * GROUP_PADDING, height + row_height + 2 * GROUP_PADDING


def free_shot_y(x, y, width, height, obstacles):
    for frame in obstacles:  # 顶层框已按 y 排序，碰到横向相交的框才向下让位。
        if y + height + FRAME_GAP <= frame['y']:
            break
        if x < frame['x'] + frame['w'] and frame['x'] < x + width:
            y = max(y, frame['y'] + frame['h'] + FRAME_GAP)
    return y


def push_shots(project, nodes_file):
    """建分镜和排版共用一个入口；重试时用同一份清单按 key 续做。"""
    try:
        payload = json.loads(read_text(nodes_file))
    except (OSError, ValueError) as error:
        return {'ok': False, 'error': f'无法读取分镜清单：{error}'}
    entries = payload.get('nodes') if isinstance(payload, dict) else None
    if not isinstance(entries, list) or not entries or set(payload) != {'nodes'}:
        return {'ok': False, 'error': '分镜清单应为含非空 nodes 数组的对象，分组由脚本填写'}
    keys = []
    for entry in entries:
        key = entry.get('key') if isinstance(entry, dict) else None
        if not isinstance(key, str) or not SHOT_KEY.fullmatch(key):
            return {'ok': False, 'error': '分镜 key 应为 E01/S01 或 shots/E01.S01 等分集格式'}
        keys.append(key)
    if not (project / '.jimeng/config.json').is_file():
        return {'ok': False, 'error': '先在剧目录用 jimeng-novel init 绑定画布'}
    expected = shot_groups(keys)
    view = canvas_view(project, include_config=False)
    nodes, groups, doc = view
    for entry in entries:
        key = entry['key']
        kind = nodes[key].get('type') if key in nodes else entry.get('type')
        if kind not in SHOT_TYPES:
            source = '画布已有类型' if key in nodes else '清单类型'
            value = '未填写' if kind is None else repr(kind)
            return {'ok': False, 'error': f'{key} 只能使用 image 或 video，{source}为 {value}'}
        if 'type' in entry and entry['type'] != kind:
            return {'ok': False, 'error': f'{key} 已是 {kind} 节点，更新时请省略 type 或填写 {kind}'}
    existing = canvas_episodes(nodes)
    try:
        for name in expected:
            episode_group_id(groups, name, {nodes[key]['nodeId'] for key in existing.get(name, [])})
    except ValueError as error:
        return {'ok': False, 'error': str(error)}

    # 预先按本轮节点与现有画布规划分组，将 nodes + groups 合进一次 node batch 事务提交
    nodes_for_plan = dict(nodes)
    for entry in entries:
        k = entry['key']
        if k not in nodes_for_plan:
            nodes_for_plan[k] = {'key': k, 'nodeId': f'__pending__:{k}', 'type': entry.get('type')}
    plan = _plan_canvas_groups(project, [], {}, view=(nodes_for_plan, groups, doc), shot_updates=expected)
    if plan['error']:
        return {'ok': False, 'groups': plan['done'], 'hint': '分镜分组规划冲突，处理后重试 canvas shots'}
    planned = plan['planned']
    group_specs = [p['spec'] for p in planned] if planned else None
    batch = run_node_batch(project, entries, group_specs)
    if not batch['ok']:
        return batch
    batch_data = batch.get('data') or {}
    for item in batch_data.get('nodes') or []:
        k, nid = item.get('key'), item.get('nodeId')
        if k and nid:
            prev = nodes.get(k) or {}
            nodes[k] = {**prev, 'key': k, 'nodeId': nid, 'type': item.get('type') or prev.get('type')}
            doc.setdefault(nid, {'id': nid})

    # 单事务 node batch 已同步完成排组并带回 groups 结果时，直接本地校验成员，省掉 N 次 group arrange 与末次 canvas get
    returned_groups = batch_data.get('groups')
    if planned and isinstance(returned_groups, list) and len(returned_groups) == len(planned):
        by_name = {g.get('name'): g for g in returned_groups if isinstance(g, dict)}
        missing = []
        for name, exp_keys in expected.items():
            g = by_name.get(name)
            if not g or not g.get('groupId'):
                missing.extend(exp_keys)
                continue
            member_keys = {m.get('key') for m in (g.get('nodes') or []) if isinstance(m, dict) and m.get('key')}
            member_ids = {m.get('nodeId') for m in (g.get('nodes') or []) if isinstance(m, dict) and m.get('nodeId')}
            for k in exp_keys:
                nid = (nodes.get(k) or {}).get('nodeId')
                if k not in member_keys and (not nid or nid not in member_ids):
                    missing.append(k)
        if missing:
            return {'ok': False, 'missing': missing, 'hint': '分镜尚未出现在对应集分组，用原清单重试 canvas shots'}
        return {'ok': True, 'groups': expected, 'url': _LAST_CANVAS_URL, 'batch': batch_data}

    # 兼容不回传 groups 的旧版 CLI 或 mock：沿用原有排组与 canvas get 核对路径
    if not all(k in nodes and nodes[k].get('nodeId') for k in keys):
        view = canvas_view(project, include_config=False)
        nodes, _, _ = view
        if not set(keys) <= nodes.keys():
            return {'ok': False, 'error': '分镜已写入，画布尚未读到全部节点；用原清单重试 canvas shots'}
    report = canvas_groups(project, [], {}, view=view, shot_updates=expected)
    if not all(item['ok'] for item in report):
        return {'ok': False, 'groups': report, 'hint': '分镜已写入，处理分组错误后用原清单重试 canvas shots'}
    checked = jn(project, 'canvas', 'get', '--full')
    if not checked['ok']:
        return {'ok': False, 'error': checked['error'], 'hint': '节点已写入，使用 canvas get 复查分组'}
    visible = document_groups(checked['data']['document']['nodes'])
    written = {item['group']: item['groupId'] for item in report if item['group'] in expected}
    missing = []
    for name, keys in expected.items():
        group = visible.get(written.get(name))
        member_ids = set(group['members']) if group else set()
        missing.extend(key for key in keys if nodes[key]['nodeId'] not in member_ids)
    if missing:
        return {'ok': False, 'missing': missing, 'hint': '分镜尚未出现在对应集分组，用原清单重试 canvas shots'}
    return {'ok': True, 'groups': expected, 'url': checked['data'].get('url'), 'batch': batch_data}


def _plan_canvas_groups(project, items, state, relayout=False, view=None, shot_updates=None, skip_keys=(),
                        edges=None, layout_strategy='horizontal-directed-cluster'):
    """纯规划阶段：计算各组目标成员、坐标、避碰和 spec，供单事务 node batch 或 group arrange 执行。"""
    nodes, groups, doc = view or canvas_view(project)
    skip = set(skip_keys)
    managed_keys = {it['key'] for it in items}
    types = {key: node.get('type') for key, node in nodes.items()}
    types.update({it['key']: it['type'] for it in items if it['key'] not in skip})
    group_names = {g['groupId']: g.get('name') for g in groups}
    parents = {member: g['groupId'] for g in groups for member in g['members']}
    parents.update({nid: card['parentId'] for nid, card in doc.items() if card.get('parentId')})
    wanted = {}
    for it in items:
        node = nodes.get(it['key'])
        if not (it['key'] not in skip and node and node.get('type') == it['type']):
            continue
        parent_id = parents.get(node.get('nodeId'))
        if not parent_id or group_names.get(parent_id) == it['group']:
            wanted.setdefault(it['group'], []).append(it['key'])
    card_groups = {'role': '角色', 'scene': '场景'}
    for key, node in sorted(nodes.items()):
        group = card_groups.get(node.get('type'))
        if not group or key in managed_keys or key in skip or not re.fullmatch(r'cast/[^/]+\.[^/]+', key):
            continue
        card = doc.get(node.get('nodeId'))
        if card and (not card.get('parentId') or group_names.get(card['parentId']) == group):
            wanted.setdefault(group, []).append(key)
    props = []
    for k, n in sorted(nodes.items()):
        if not (k.startswith(('cast/', 'prop/')) and k not in managed_keys and k not in skip and n.get('type') == 'image'):
            continue
        parent_id = parents.get(n.get('nodeId'))
        if not parent_id or group_names.get(parent_id) == '道具':
            props.append(k)
    if props:
        wanted.setdefault('道具', []).extend(props)
    full = []
    for k, n in sorted(nodes.items()):
        if not (FULL_KEY.fullmatch(k) and k not in skip and n.get('type') in SHOT_TYPES):
            continue
        parent_id = parents.get(n.get('nodeId'))
        if not parent_id or group_names.get(parent_id) == FULL_GROUP:
            full.append(k)
    episodes = canvas_episodes(nodes)
    shot_wanted = episodes | ({FULL_GROUP: full} if full else {})
    wanted.update(shot_wanted)
    ours = {k for keys in wanted.values() for k in keys}
    ours_ids = {nodes[k].get('nodeId') for k in ours if k in nodes}
    mine = [g for g in groups if (g.get('name') in wanted or SHOT_GROUP.fullmatch(g.get('name') or ''))
            and set(g.get('members') or []) <= ours_ids]
    targets = {}
    for name, keys in episodes.items():
        if shot_updates is not None and name not in shot_updates:
            continue
        try:
            group_id = episode_group_id(groups, name, {nodes[key]['nodeId'] for key in keys})
        except ValueError as error:
            return {'error': True, 'done': [{'group': name, 'action': 'arrange', 'ok': False, 'error': str(error)}], 'planned': []}
        submitted = set((shot_updates or {}).get(name, ()))
        members = [key for key in keys if key in submitted or parents.get(nodes[key]['nodeId']) in (None, group_id)]
        targets[name] = (group_id, members)
    done, keep, empty_to_dissolve = [], {}, []
    for g in mine:
        name = g.get('name')
        if name in wanted and name not in keep:
            keep[name] = g['groupId']
        elif shot_updates is None and name not in episodes and not g.get('members'):
            empty_to_dissolve.append((name, g['groupId']))
    # 先校验全部目标分组是否存在同名外部组冲突，再执行任何画布清理或状态更新
    precheck_columns = (tuple(shot_wanted),) if shot_updates is not None else (*GROUP_COLUMNS, tuple(shot_wanted))
    for group_names_in_column in precheck_columns:
        for name in group_names_in_column:
            if name not in wanted:
                continue
            if shot_updates is not None and name not in shot_updates:
                continue
            if name not in targets and keep.get(name) is None and name in group_names.values():
                return {
                    'error': True,
                    'done': [{'group': name, 'action': 'arrange', 'ok': False, 'error': '同名分组含有其他节点，请先区分组名'}],
                    'planned': [],
                }
    mine_ids = {g['groupId'] for g in mine}
    unmanaged_root_map = {}
    for gid, v in doc.items():
        if not v.get('parentId') and gid not in ours_ids | mine_ids:
            b = _node_box(v)
            if b:
                unmanaged_root_map[gid] = b
    unmanaged_root_boxes = list(unmanaged_root_map.values())
    has_unmanaged_roots = any(not v.get('parentId') and gid not in ours_ids | mine_ids for gid, v in doc.items())
    downstream_unmanaged = _downstream_unmanaged_ids(mine_ids | ours_ids, unmanaged_root_map.keys(), doc, edges) if relayout else set()
    fixed = {}
    obstacles = []
    if shot_updates is not None:
        moving = {gid for gid, _ in targets.values() if gid is not None}
        moving.update(nodes[key]['nodeId'] for _, members in targets.values() for key in members)
        roots = {nid: box for nid, frame in doc.items() if nid not in parents and (box := _node_box(frame)) is not None}
        fixed = {name: root_frames(nodes, roots, parents, keys) for name, keys in shot_wanted.items()
                 if name not in shot_updates}
        upstream = [key for key, node in nodes.items()
                    if key.startswith(('cast/', 'prop/', 'story/')) or node.get('type') in ('role', 'scene')]
        frames = root_frames(nodes, roots, parents, upstream)
        if not frames:
            frames = [v for gid, v in roots.items() if gid not in ours_ids and gid not in moving
                      and group_names.get(gid) not in fixed]
        x = max((f['x'] + f['w'] for f in frames), default=-FRAME_GAP) + FRAME_GAP
        top = min((f['y'] for f in frames), default=0)
        columns = (tuple(shot_wanted),)
        obstacles = sorted((f for nid, f in roots.items() if nid not in moving and f['x'] + f['w'] > x),
                           key=lambda f: f['y'])
    else:
        if relayout or 'layout_origin' not in state:
            if downstream_unmanaged:
                existing_boxes = [b for gid in mine_ids if (b := _node_box(doc.get(gid)))]
                state['layout_origin'] = [
                    min((b['x'] for b in existing_boxes), default=0.0),
                    min((b['y'] for b in existing_boxes), default=0.0),
                ]
            else:
                right_edge = max(((b['x'] + b['w']) for b in unmanaged_root_boxes), default=-FRAME_GAP)
                state['layout_origin'] = [right_edge + FRAME_GAP, 0]
        x, top = state['layout_origin']
        columns = (*GROUP_COLUMNS, tuple(shot_wanted))
    live_managed_boxes = {}
    for gid in mine_ids:
        b = _node_box(doc.get(gid))
        if b:
            live_managed_boxes[gid] = b
    managed_by_name = {}
    managed_group_ids = []
    doc_after = dict(doc)
    planned = []
    planned_boxes = dict(live_managed_boxes)
    for group_names_in_column in columns:
        column = [name for name in group_names_in_column if name in wanted]
        if not column:
            continue
        right, y = x, top
        for name in column:
            keys = wanted[name]
            if name in fixed:
                y = max([y] + [f['y'] + f['h'] + FRAME_GAP for f in fixed[name]])
                continue
            group_id = keep.get(name)
            if name in targets:
                group_id, keys = targets[name]
                if not keys:
                    continue
            elif group_id is None and name in group_names.values():
                done.append({'group': name, 'action': 'arrange', 'ok': False, 'error': '同名分组含有其他节点，请先区分组名'})
                return {'error': True, 'done': done, 'planned': []}
            group_doc = doc.get(group_id) if group_id else None
            group_box = planned_boxes.get(group_id) or (_node_box(group_doc) if group_doc is not None else None)
            target_member_ids = {nodes[k]['nodeId'] for k in keys if k in nodes}
            existing_member_ids = set(group_doc.get('children') or []) if isinstance(group_doc, dict) else None
            if not relayout and shot_updates is None and group_box is not None and existing_member_ids == target_member_ids:
                managed_group_ids.append(group_id)
                managed_by_name[name] = group_id
                live_managed_boxes[group_id] = group_box
                planned_boxes[group_id] = group_box
                right = max(right, group_box['x'] + group_box['w'])
                y = max(y, group_box['y'] + group_box['h'] + FRAME_GAP)
                continue
            est_w, est_h = _group_box_estimate(name, keys, types, nodes, doc)
            if shot_updates is not None:
                width, height = shot_frame_size(name, keys, nodes, doc)
                if group_box is not None and width != float('inf'):
                    cand = {'x': group_box['x'], 'y': group_box['y'], 'w': width, 'h': height}
                    other_roots = [b for nid, f in doc.items() if nid not in parents and nid not in moving and (b := _node_box(f))]
                    other_roots.extend(b for k, b in planned_boxes.items() if k != group_id and k in managed_group_ids)
                    if not any(_boxes_overlap(cand, o) for o in other_roots):
                        gx, gy = group_box['x'], group_box['y']
                    else:
                        if obstacles:
                            y = free_shot_y(x, y, width, height, obstacles)
                        gx, gy = x, y
                else:
                    if obstacles:
                        y = free_shot_y(x, y, width, height, obstacles)
                    gx, gy = x, y
            elif not relayout and group_box is not None:
                cand = {'x': group_box['x'], 'y': group_box['y'], 'w': est_w, 'h': est_h}
                if any(_boxes_overlap(cand, lock) for lock in unmanaged_root_boxes):
                    other_obs = [*unmanaged_root_boxes, *(b for k, b in planned_boxes.items() if k != group_id)]
                    gx, gy = _find_free_origin(x, y, est_w, est_h, other_obs)
                else:
                    gx, gy = group_box['x'], group_box['y']
            elif not relayout:
                other_obs = [*unmanaged_root_boxes, *(b for k, b in planned_boxes.items() if k != group_id)]
                gx, gy = _find_free_origin(x, y, est_w, est_h, other_obs)
            elif downstream_unmanaged:
                placed_obs = [*unmanaged_root_boxes, *(planned_boxes[k] for k in managed_group_ids if k in planned_boxes)]
                cand = {'x': float(x), 'y': float(y), 'w': est_w, 'h': est_h}
                if any(_boxes_overlap(cand, o) for o in placed_obs):
                    cand_right = {'x': float(right + FRAME_GAP), 'y': float(top), 'w': est_w, 'h': est_h}
                    if not any(_boxes_overlap(cand_right, o) for o in placed_obs):
                        gx, gy = cand_right['x'], cand_right['y']
                    else:
                        gx, gy = _find_free_origin(x, y, est_w, est_h, placed_obs)
                else:
                    gx, gy = x, y
            else:
                gx, gy = x, y
            spec = build_group_spec(name, keys, types, group_id, gx, gy, view=(nodes, doc))
            planned.append({
                'name': name, 'keys': keys, 'types': types, 'group_id': group_id,
                'gx': gx, 'gy': gy, 'spec': spec,
                'target_member_keys': list(keys),
            })
            v_gid = group_id or f'__planned__:{name}'
            v_box = {'x': float(gx), 'y': float(gy), 'w': float(est_w), 'h': float(est_h)}
            managed_group_ids.append(v_gid)
            planned_boxes[v_gid] = v_box
            right = max(right, v_box['x'] + v_box['w'])
            y = max(y, v_box['y'] + v_box['h'] + FRAME_GAP)
        x = max(x, right + FRAME_GAP)
    return {
        'error': False,
        'done': done,
        'planned': planned,
        'empty_to_dissolve': empty_to_dissolve,
        'nodes': nodes,
        'doc': doc,
        'doc_after': doc_after,
        'live_managed_boxes': live_managed_boxes,
        'managed_by_name': managed_by_name,
        'managed_group_ids': [gid for gid in managed_group_ids if not str(gid).startswith('__planned__:')],
        'unmanaged_root_boxes': unmanaged_root_boxes,
        'has_unmanaged_roots': has_unmanaged_roots,
    }


def _exec_planned_groups(project, planned, batch_ok=True):
    """执行规划好的分组列表：多组优先走单事务 node batch（nodes=[]），单组直接走 group arrange。"""
    if not planned:
        return []
    if batch_ok and len(planned) > 1:
        env = run_node_batch(project, [], [p['spec'] for p in planned])
        if not env.get('ok'):
            return [env]
        g_raw = (env.get('data') or {}).get('groups')
        if isinstance(g_raw, list) and len(g_raw) == len(planned):
            return [{'ok': True, 'data': g} for g in g_raw]
    out = []
    for p in planned:
        env = arrange_group(project, p['name'], p['keys'], p['types'], p['group_id'], p['gx'], p['gy'], spec=p.get('spec'))
        out.append(env)
        if not env.get('ok'):
            break
    return out


def _finalize_canvas_groups(project, plan, group_envs, relayout=False, shot_updates=None,
                            edges=None, layout_strategy='horizontal-directed-cluster', nodes_override=None):
    done = list(plan['done'])
    if plan['error']:
        return done
    nodes = nodes_override if nodes_override is not None else plan['nodes']
    doc_after = dict(plan['doc_after'])
    live_managed_boxes = dict(plan['live_managed_boxes'])
    managed_by_name = dict(plan['managed_by_name'])
    managed_group_ids = list(plan['managed_group_ids'])
    unmanaged_root_boxes = plan['unmanaged_root_boxes']
    has_unmanaged_roots = plan['has_unmanaged_roots']
    arranged_gids = []
    for p, env in zip(plan['planned'], group_envs):
        name = p['name']
        if not env.get('ok'):
            done.append({'group': name, 'action': 'arrange', 'ok': False, 'error': (env.get('error') or {}).get('message')})
            return done
        d = env.get('data') or {}
        gid = d.get('groupId') or p['group_id']
        f = d['frame']
        new_box = {'x': float(f['x']), 'y': float(f['y']), 'w': float(f['width']), 'h': float(f['height'])}
        if gid:
            if gid not in managed_group_ids:
                managed_group_ids.append(gid)
            managed_by_name[name] = gid
            live_managed_boxes[gid] = new_box
            member_ids = [nodes[k]['nodeId'] for k in p['target_member_keys'] if k in nodes and nodes[k].get('nodeId')]
            doc_after[gid] = {**(doc_after.get(gid) or {}), 'children': member_ids}
            arranged_gids.append(gid)
        if d.get('changed') or (shot_updates and name in shot_updates):
            action = 'create' if d.get('created') else 'arrange'
            done.append({'group': name, 'groupId': gid, 'action': action, 'keys': len(p['keys']), 'ok': True})
    if len(group_envs) < len(plan['planned']):
        return done
    # 主批次节点与分组全部确认成功后再清理空分组，避免 batch 失败时提前破坏画布状态
    for name, gid in plan.get('empty_to_dissolve') or []:
        env = jn(project, 'group', 'dissolve', '--group-id', gid)
        entry = {'group': name, 'groupId': gid, 'action': 'dissolve', 'ok': bool(env.get('ok'))}
        if not env.get('ok'):
            err = (env.get('error') or {}).get('message')
            if err:
                entry['error'] = err
        else:
            live_managed_boxes.pop(gid, None)
        done.append(entry)
    if not relayout and shot_updates is None:
        for gid in arranged_gids:
            if gid in live_managed_boxes:
                _push_colliding_managed(project, gid, live_managed_boxes[gid], live_managed_boxes,
                                        list(live_managed_boxes.keys()), unmanaged_root_boxes)
    if relayout and shot_updates is None and layout_strategy != 'grid' and not has_unmanaged_roots:
        linked_gids = _group_edge_owners(managed_group_ids, doc_after, edges)
        if linked_gids:
            auto_ids = [
                gid for name, gid in managed_by_name.items()
                if gid in linked_gids or name == '剧本'
            ]
            if len(auto_ids) >= 2:
                auto_env = run_sdk_auto_layout(project, auto_ids, layout_strategy, isolated_placement='left')
                if auto_env.get('ok'):
                    finalize_errors = _finalize_pipeline_semantics(project, managed_by_name, layout_strategy, linked_gids)
                    entry = {'group': '*', 'action': 'layout_auto', 'strategy': layout_strategy,
                             'groups': len(auto_ids), 'ok': not finalize_errors}
                    if finalize_errors:
                        entry['errors'] = finalize_errors
                    done.append(entry)
                else:
                    done.append({'group': '*', 'action': 'layout_auto_skipped', 'strategy': layout_strategy,
                                 'warning': (auto_env.get('error') or {}).get('message'), 'ok': True})
    return done


def canvas_groups(project, items, state, relayout=False, view=None, shot_updates=None, skip_keys=(),
                  edges=None, layout_strategy='horizontal-directed-cluster'):
    """分组：剧本（设定、大纲、各集剧本）、角色、场景；有道具图再加「道具」；分镜按集一组（「第1集分镜」：主干片段 S01→S0N 横排，分镜图挂正上方、局改版挂正下方，本集成片 E01/成片 排最末）；全剧合成 全剧/成片 进「全剧成片」排在各集之后。
    常规 push 保留已有未变分组的手排位置，仅增量落位新组或原地扩组；多组排布优先合并为单次 node batch 事务；传 --layout 时全量整理并在存在跨组连线时调用 CLI 内置 Web SDK 自动流水线布局（layout auto）。"""
    global _CURRENT_VIEW
    resolved_view = view or canvas_view(project)
    prev_view = _CURRENT_VIEW
    _CURRENT_VIEW = (resolved_view[0], resolved_view[2])
    try:
        plan = _plan_canvas_groups(
            project, items, state, relayout, resolved_view, shot_updates, skip_keys, edges, layout_strategy,
        )
        if plan['error']:
            return plan['done']
        group_envs = _exec_planned_groups(project, plan['planned'], batch_ok=True)
        return _finalize_canvas_groups(project, plan, group_envs, relayout, shot_updates, edges, layout_strategy)
    finally:
        _CURRENT_VIEW = prev_view


def main():
    utf8_stdio()
    p = argparse.ArgumentParser()
    p.add_argument('command', choices=('apply', 'todo', 'fill', 'check', 'canvas'))
    p.add_argument('action', nargs='?', choices=('push', 'diff', 'shots'), help='canvas：push、diff 或 shots')
    p.add_argument('--nodes-file', type=Path, help='canvas shots：要建的分镜节点清单（node batch JSON）')
    p.add_argument('--force', action='store_true', help='canvas push：画布上改过的也覆盖')
    p.add_argument('--layout', action='store_true', help='canvas push：按流水线重新整理全剧分组（会覆盖手动挪过的位置）')
    p.add_argument('--layout-strategy', choices=AUTO_LAYOUT_STRATEGIES, default='horizontal-directed-cluster',
                   help='canvas push --layout：跨组自动布局策略（默认 horizontal-directed-cluster）')
    p.add_argument('--project', type=Path, required=True)
    p.add_argument('--source', type=Path)
    p.add_argument('--media', choices=('photoreal', 'anime2d', 'cg3d'), default='photoreal')
    p.add_argument('--out', type=Path, help='todo：清单写到哪，默认 <剧目录>/.breakdown/cast-todo.json')
    p.add_argument('--bodies', type=Path, nargs='+', help='fill：填好的清单，可以几个文件，默认 <剧目录>/.breakdown/cast-todo.json')
    a = p.parse_args()
    if a.command == 'canvas' and a.action == 'shots':
        if not a.nodes_file:
            p.error('canvas shots 需要 --nodes-file')
        result = push_shots(a.project, a.nodes_file)
        print(json.dumps(result, ensure_ascii=False))
        raise SystemExit(0 if result['ok'] else 1)
    if a.nodes_file:
        p.error('--nodes-file 用于 canvas shots')
    if a.command == 'apply':
        apply(a.project, a.source, a.media)
    elif a.command == 'todo':
        todo(a.project, a.out or a.project / '.breakdown/cast-todo.json')
    elif a.command == 'fill':
        fill(a.project, a.bodies or [a.project / '.breakdown/cast-todo.json'])
    elif a.command == 'canvas':
        if not a.action:
            p.error('canvas 要跟 push、diff 或 shots')
        raise SystemExit(0 if canvas_sync(a.project, a.action, a.force, a.layout, a.layout_strategy)['ok'] else 1)
    else:
        check(a.project)


if __name__ == '__main__':
    main()
