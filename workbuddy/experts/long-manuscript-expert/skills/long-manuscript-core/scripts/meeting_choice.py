"""从本题材料选出行动权限，生成会议短稿，可交给既有一页排版入口。"""
import argparse
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from meeting_evidence import check_action_scope, check_granted_action, check_organization_decision


TRIAL = re.compile(r'试点|小试|试行|试验|试用|试做|打样|试制|验证|内部核对|内部复核')
AFFIRMATIVE = re.compile(r'已(?:经)?批准|已(?:经)?准许|我准许|我批准|已获准|已经授权|已同意|同意(?:在|开展|启动)|授权(?:在|开展|启动)|(?:只|仅)批准(?:用|在|按|开展|进行)')
PENDING = re.compile(r'未(?:曾|获|有)?(?:批准|同意|授权)|尚待|待批|另批|须.*(?:确认|同意|批准)|不得|不能')
PROPOSAL = re.compile(r'提议|提请|提出|建议|提交.{0,8}方案')
CONDITION = re.compile(r'方可|才能|才可|须|需先|前应|先.{1,22}再|只有|必须|以.{1,20}为前提')


def selected(source, value):
    if not isinstance(value,str) or not value.strip() or value not in source:
        raise ValueError('请选取本题原材料中逐字存在的权限或条件。')
    return value


def clauses(value):
    if not isinstance(value,list) or any(not isinstance(v,str) or not v.strip() for v in value):
        raise ValueError('条目应为非空文本组成的数组。')
    return value


def compare_options(selection, required):
    choices = selection.get('选择对照')
    if choices is None and not required:
        return []
    if not isinstance(choices,dict) or set(choices) != {'暂缓','小试'}:
        raise ValueError('请分别写出暂缓和小试的理由及反方考虑。')
    result = []
    seen = set()
    for name in ('暂缓','小试'):
        choice = choices[name]
        if not isinstance(choice,dict):
            raise ValueError('两种选择各要有理由和反方考虑。')
        for field,label in (('理由','可取之处'),('反方','顾虑')):
            value = choice.get(field)
            if not isinstance(value,str) or not value.strip() or value.strip() in seen:
                raise ValueError('请将各方不同的理由写在对应选择下。')
            value = value.strip()
            seen.add(value)
            result.append(f'{name}的{label}：{value}')
    return result


def prepare(source, selection, compare=False):
    if not isinstance(selection,dict) or not isinstance(selection.get('行动',''),str):
        raise ValueError('所选事项应为含行动及逐字依据的对象。')
    mode=selection['试行权']
    action=selection.get('行动','小试').strip()
    if not action or len(action)>65:
        raise ValueError('请用原材料对应的简短行动名。')
    quote=selected(source,selection['依据']) if selection.get('依据') else ''
    if mode=='仅可提议':
        if not TRIAL.search(quote) or not PROPOSAL.search(quote) or re.search(r'无权(?:提出|提请|提议)|不得(?:提出|提议)|不能(?:提出|提议)',quote):
            raise ValueError('请选含试行及提议权的原话。')
        opening=f'可选择暂缓，或将{action}方案交有权人决定。提出人可提交方案，获准后方可启动。'
        decision_quote = selection.get('另有组织决定原句')
        if decision_quote:
            opening += '另有一条与执行范围有关的原文：“' + selected(source, decision_quote) + '”。'
        else:
            opening += '只凭提出人的提议权，组织是否已作出决定仍待核。'
    elif mode=='已明确准许':
        if (not TRIAL.search(quote) or not AFFIRMATIVE.search(quote) or PENDING.search(quote)
                or re.search(r'如果|假如|倘若|若.{0,24}批准|是否|并非|并不|无权|(?:拟|建议|提议|打算|可能|可以|有权|将).{0,18}(?:只|仅)批准', quote)):
            raise ValueError('请选明确准许该试行的独立原句。')
        opening=f'可选择暂缓，或按已给出的授权范围开展{action}。授权原句为“{quote}”。'
    elif mode=='待确认':
        opening=f'可选择暂缓，或准备{action}方案。启动的权限和决定人仍须确认。'
    else:
        raise ValueError('试行权可选仅可提议、已明确准许或待确认。')
    conditions=[]
    for item in clauses(selection.get('试行明示前提',[])):
        clause=selected(source,item)
        if not TRIAL.search(clause) or not CONDITION.search(clause):
            raise ValueError('试行的前提要引用把该条件直接加在试行上的原句。涉及其他动作的条件请放回对应事项。')
        conditions.append(clause)
    business=[opening]
    proposals=clauses(selection.get('提议明示前提',[]))
    for item in proposals:
        clause=selected(source,item)
        if not PROPOSAL.search(clause) or not CONDITION.search(clause):
            raise ValueError('请选明确加在提出方案这一步的条件。')
        business.append('提议前依原文办理。'+f'“{clause}”')
    if conditions:
        business.append('试行还要满足原材料的明示条件。'+' '.join(f'“{c}”' for c in conditions))
    if selection.get('试行范围原句'):
        scope = selected(source,selection['试行范围原句'])
        if (not TRIAL.search(scope) or not re.search(r'只|仅|限于|范围|不得超',scope)
                or re.search(r'[。！？；\n].+|(?:材料|稿件|报告|附件|文件|披露|公布)(?:本身|的范围)?\s*(?:只|仅|限|不得)',scope)):
            raise ValueError('请引用直接限定小试本身的范围。')
        business.append('试行按原文约定的范围办理。“' + scope + '”')
    if mode == '已明确准许' and re.search(r'可(?:随时)?撤回', quote):
        withdrawal = selection.get('撤回授权原句')
        if withdrawal:
            clause = selected(source, withdrawal)
            if not re.search(r'撤回|叫停|中止', clause):
                raise ValueError('请选取有关撤回权限的原话。')
            business.append('撤回依原文办理。“' + clause + '”')
        else:
            business.append('谁有权撤回、什么情况触发撤回，依相应原件核实。未约定的由会上明确。')
    for key,label,rule in (
            ('支出依据','支出','费用只按该条的范围办理，需另批的支出先获准再发生。'),
            ('公布依据','对外公布','如需对外使用，按该条核实披露权限及批准范围。')):
        if selection.get(key):
            business.append(label+'的原话是“'+selected(source,selection[key])+'”。'+rule)
    paragraphs=[selection['标题'],*business]
    comparisons = compare_options(selection, compare)
    for group in (clauses(selection.get('已知',[])), comparisons, clauses(selection.get('反对意见',[])), clauses(selection.get('待核与责任人',[]))):
        for statement in group:
            check_action_scope(statement,source)
            check_organization_decision(statement,source)
            if mode == '已明确准许':
                check_granted_action(statement, source)
            paragraphs.append(statement)
    for quote in clauses(selection.get('作者手改',[])):
        paragraphs.append(selected(source,quote))
    if any(not isinstance(line,str) or not line.strip() or '\n' in line or '\r' in line for line in paragraphs):
        raise ValueError('短稿各段请分别填写为单行。')
    return paragraphs


def within(root,path):
    result=(root/path).resolve()
    result.relative_to(root)
    return result


def save_short(target, text):
    with TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / "draft"
        with staged.open("xb") as draft:
            draft.write(text.encode())
            draft.flush()
            os.fsync(draft.fileno())
        try:
            (os.rename if os.name == "nt" else os.link)(staged, target)
        except FileExistsError:
            if target.read_bytes()!=text.encode():
                raise ValueError('已存在不同短稿，请保留它并换用新的修订名。')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('source',type=Path)
    parser.add_argument('selected',type=Path)
    parser.add_argument('--short',type=Path)
    parser.add_argument('--compare-options',action='store_true')
    args=parser.parse_args()
    try:
        root=args.root.resolve(strict=True)
        source=within(root,args.source).read_text(encoding='utf-8')
        settings=json.loads(within(root,args.selected).read_bytes())
        lines=prepare(source,settings,args.compare_options)
        text='\n'.join(lines)+'\n'
        if args.short:
            target=within(root,args.short)
            save_short(target,text)
        print(text,end='')
    except (ValueError,TypeError,KeyError,OSError) as exc:
        parser.exit(2,str(exc)+'\n')


if __name__=='__main__':
    main()
