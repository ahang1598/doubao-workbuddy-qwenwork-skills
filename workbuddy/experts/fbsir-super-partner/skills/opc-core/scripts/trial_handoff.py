"""Produce a local, versioned trial-order draft and an editable evidence register."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile


SCHEMA = 'fbs.startup.trial-handoff/v1'
DRAFT = '客户回复.md'
SHEET = '内部核对表.xlsx'
BASIS = '核对依据.json'
INDEX = '版本清单.json'
BUNDLE = '内部试单交接.zip'
MEMBERS = (DRAFT, SHEET, BASIS)
STATES = {'已确认', '待核', '客户期望', '建议', '实测'}
MAX_BYTES = 4 * 1024 * 1024


def encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True).encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def text(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or re.search(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', value):
        raise ValueError('请检查文字空值、控制字符和长度。')
    return value.strip()


def read_small(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('所选文件不存在或超过本次交接大小。')
    with path.open('rb') as file:
        raw = file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('文件发生变化，请重新选择。')
    return raw


def validate(spec):
    if not isinstance(spec, dict) or set(spec) != {'project', 'edition', 'draft', 'sources', 'facts'}:
        raise ValueError('需要项目、版名、客户草稿、来源和核对项。')
    for key, limit in [('project', 100), ('edition', 100), ('draft', 24000)]:
        text(spec[key], limit)
    sources, facts = spec['sources'], spec['facts']
    if not isinstance(sources, list) or not 1 <= len(sources) <= 50 or not isinstance(facts, list) or not 1 <= len(facts) <= 120:
        raise ValueError('请在本次范围内选择来源和核对项。')
    ids = set()
    for source in sources:
        if not isinstance(source, dict) or set(source) != {'id', 'label', 'locator', 'statement'}:
            raise ValueError('来源需要编号、名称、出处位置和所选陈述。')
        ref = text(source['id'], 32)
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}', ref) or ref in ids:
            raise ValueError('来源编号应唯一。')
        ids.add(ref)
        for key, limit in [('label', 160), ('locator', 240), ('statement', 1600)]:
            text(source[key], limit)
    items = set()
    for fact in facts:
        if not isinstance(fact, dict) or set(fact) != {'item', 'value', 'state', 'owner', 'source'}:
            raise ValueError('每项需要事项、原值、状态、核对人和来源编号。')
        if fact['state'] not in STATES or fact['source'] not in ids:
            raise ValueError('请关联本版已选来源和原始状态。')
        for key in ('item', 'value', 'owner'):
            text(fact[key], 600)
        if fact['item'] in items:
            raise ValueError('请给不同核对项使用不同名称。')
        items.add(fact['item'])
    return spec


def workbook(path, spec):
    from workbook_support import excel
    xl = excel()
    book = xl.Workbook()
    facts = book.active
    facts.title = '试单核对'
    sources = book.create_sheet('来源索引')
    def table(sheet, header, rows, widths):
        for row in [header, *rows]:
            sheet.append(row)
            for cell in sheet[sheet.max_row]:
                cell.data_type = 's'
                cell.alignment = xl.styles.Alignment(vertical='top', wrap_text=True)
        for cell in sheet[1]:
            cell.font = xl.styles.Font(bold=True, color='FFFFFF')
            cell.fill = xl.styles.PatternFill('solid', fgColor='20534A')
        for col, width in enumerate(widths, 1):
            sheet.column_dimensions[xl.utils.get_column_letter(col)].width = width
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
    table(facts, ['事项', '原值与单位', '状态', '谁来核对', '来源编号'],
          [[f[k] for k in ('item', 'value', 'state', 'owner', 'source')] for f in spec['facts']], [22, 40, 15, 22, 15])
    table(sources, ['编号', '来源名称', '出处位置', '本次选用的陈述'],
          [[s[k] for k in ('id', 'label', 'locator', 'statement')] for s in spec['sources']], [14, 32, 30, 70])
    book.save(path)
    book.close()


def inspect_bundle(path):
    from io import BytesIO
    raw = read_small(path)
    with ZipFile(BytesIO(raw)) as archive:
        members = archive.infolist()
        if sorted(f.filename for f in members) != sorted((*MEMBERS, INDEX)) or sum(f.file_size for f in members) > MAX_BYTES:
            raise ValueError('交接包的文件清单不符。')
        content = {name: archive.read(name) for name in (*MEMBERS, INDEX)}
    index = json.loads(content[INDEX])
    spec = validate(json.loads(content[BASIS]))
    parent = index.get('parentSha256')
    if parent is not None and (not isinstance(parent,str) or not re.fullmatch(r'[0-9a-f]{64}',parent)):
        raise ValueError('上一版摘要不完整。')
    if (index.get('schema') != SCHEMA or index.get('files') != {name: digest(content[name]) for name in MEMBERS}
            or index.get('project') != spec['project'] or index.get('edition') != spec['edition']
            or index.get('revision') != digest(content[BASIS] + (parent or '').encode())
            or (parent is None and index.get('lineage') != digest(content[BASIS]))
            or content[DRAFT] != (spec['draft'].strip()+'\n').encode('utf-8')
            or not re.fullmatch(r'[0-9a-f]{64}', index.get('lineage', ''))):
        raise ValueError('版本、来源或文件摘要不符，请取回完整原包。')
    return digest(raw), index, content


def receipt(path):
    fingerprint, index, content = inspect_bundle(path)
    available = [str(path)]
    modified = []
    for name in (DRAFT, SHEET):
        candidate = path.parent / name
        if candidate.is_file() and candidate.stat().st_size <= MAX_BYTES and digest(read_small(candidate)) == digest(content[name]):
            available.append(str(candidate))
        else:
            modified.append(name)
    return {'project': index['project'], 'edition': index['edition'], 'sha256': fingerprint,
            'parentSha256': index['parentSha256'], 'files': available, 'localCopyChangedOrMissing': modified}


def _compact(s):
    import unicodedata
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', s)).casefold()


def _mentions(draft, value):
    """Literal evidence only. Avoid matching 30 inside 130 or 30.5."""
    term = _compact(value)
    if not term:
        return False
    before = r'(?<!\d)(?<!\d\.)' if term[0].isdigit() else ''
    after = r'(?!\d|\.\d)' if term[-1].isdigit() else ''
    return re.search(before + re.escape(term) + after, draft) is not None


_CHARS = '〇零一二两三四五六七八九十百千万壹贰叁肆伍陆柒捌玖拾佰仟萬'
_NUMBER = r'(?<![0-9.'+_CHARS+r'])(?:[0-9]+(?:\.[0-9]+)?|['+_CHARS+r']+)'
_UNIT = r'(?:件|套|个|台|份|只|箱|包|批|组|支|张|盒|本|对|双|片|条|枚|瓶|袋|米|公斤|千克|吨|克)'
_QTY = re.compile(r'(' + _NUMBER + r')(' + _UNIT + r')')
_TRIAL = re.compile(r'试制|试做|试产|试单|打样|样品|样件|生产数量|订购数量|订单数量|下单数量|订货数量|交付数量')
_OTHER = re.compile(r'包装|包材|备品|配件|外箱|纸箱|赠品|备用件|附件|标签')


def _digits(s):
    if s.isascii():
        return s.lstrip('0') or '0'
    s=s.translate(str.maketrans('〇两壹贰叁肆伍陆柒捌玖拾佰仟萬','零二一二三四五六七八九十百千万'))
    cn='零一二三四五六七八九'
    if all(c in cn for c in s):
        return ''.join(str(cn.index(c)) for c in s).lstrip('0') or '0'
    if len(s)>16:
        return None
    total=block=0
    digit=None
    last=10000
    for c in s:
        if c in cn:
            if digit not in (None,0):
                return None
            digit=cn.index(c)
        elif c=='万':
            if total or not (block or digit):
                return None
            total=(block+(digit or 0))*10000
            block,digit,last=0,None,10000
        else:
            unit={'十':10,'百':100,'千':1000}[c]
            if unit>=last or (not digit and (unit!=10 or block)):
                return None
            block+=(digit or 1)*unit
            last,digit=unit,None
    return str(total+block+(digit or 0))


def _check_quantity(fact, draft, old):
    label=_compact(fact['item'])
    expected=_QTY.fullmatch(_compact(fact['value']))
    if not expected or _OTHER.search(label) or not (_TRIAL.search(label) or '数量' in label or label in ('件数','订量')):
        return False
    value=(_digits(expected[1]),expected[2])
    prior=_QTY.fullmatch(_compact(old['value'])) if old else None
    historical=(_digits(prior[1]),prior[2]) if prior else None
    def unclear():
        raise ValueError('请核对客户正文中“'+fact['item']+'”的数量与单位。明确本次用量，包装等另写一句，旧数可写成“从原数量改为新数量”。原件已保留。')
    # Only an explicit transition may contain the previous quantity.
    def history(m):
        before=(_digits(m[1]),m[2] or m[4])
        after=(_digits(m[3]),m[4])
        if (historical!=value and before!=historical) or after!=value:
            unclear()
        return m[3]+m[4]
    for clause in re.split(r'[,。;!?！？\n]',draft):
        if not _QTY.search(clause):
            continue
        if _OTHER.search(clause) and not _TRIAL.search(clause) and label not in clause:
            # Ignore a separately labelled accessory only when its label
            # comes before the first number.
            if _OTHER.search(clause).start()<_QTY.search(clause).start():
                continue
        clause=re.sub(r'(?:从|由)('+_NUMBER+r')('+_UNIT+r')?(?:调整为|变更为|改为|改成|增至|减至|调整至)('+_NUMBER+r')('+_UNIT+r')',history,clause)
        if re.search(_NUMBER+r'(?:至|到|或|、|~|-|—|/|和)'+_NUMBER+_UNIT,clause):
            unclear()
        for m in _QTY.finditer(clause):
            if not value[0] or (_digits(m[1]),m[2])!=value:
                unclear()
    return True


def check_reply(parent, updated, draft_supplied):
    prior = {f['item']:f for f in parent['facts']}
    old_text = _compact(parent['draft'])
    new_text = _compact(updated['draft'])
    for fact in updated['facts']:
        old = prior.get(fact['item'])
        is_quantity = _check_quantity(fact, _compact(updated['draft'].replace('\n','。')), old)
        if old is None:
            continue
        value_changed = _compact(fact['value']) != _compact(old['value'])
        state_changed = fact['state'] != old['state']
        if not (value_changed or state_changed):
            continue
        # No automatic replacement of client wording. The caller must supply
        # reviewed text, even for an internal correction that needs no disclosure.
        if not draft_supplied:
            raise ValueError('核对项的值或状态有变动。先对照本轮材料复核客户回复，再一并传入 draft。原件已保留。')
        old_quoted = _mentions(old_text,old['value'])
        if old_quoted and new_text == old_text and (value_changed or old['state']=='已确认'):
            raise ValueError('客户回复还保留了变动前的内容，请更新对应表述后再另存。原件已保留。')
        if not is_quantity and value_changed and _mentions(new_text,old['value']) and not _mentions(new_text,fact['value']):
            raise ValueError('客户回复仍含旧值，未说明本次变更。请核对本轮材料后再另存。原件已保留。')


def save(specfile, directory, prior):
    spec = json.loads(read_small(specfile).decode('utf-8-sig'))
    previous, lineage = None, None
    if prior:
        previous, index, content = inspect_bundle(prior)
        if not isinstance(spec, dict) or index['project'] != spec.get('project') or not spec.get('edition') or index['edition'] == spec['edition']:
            raise ValueError('续改须沿用原项目并另给修订版名。')
        if not set(spec) <= {'project','edition','draft','sources','facts'}:
            raise ValueError('修订工作单包含无法识别的字段。')
        parent = json.loads(content[BASIS])
        for field, key in [('sources','id'), ('facts','item')]:
            keep = {row[key]: row for row in parent[field]}
            updates = spec.get(field, [])
            if not isinstance(updates, list) or len({row[key] for row in updates}) != len(updates):
                raise ValueError('修订项必须逐一具名。')
            for row in updates:
                if field == 'sources' and row[key] in keep and row != keep[row[key]]:
                    raise ValueError('新凭据需使用新的来源编号，保留旧来源。')
                keep[row[key]] = row
            spec[field] = list(keep.values())
        draft_supplied = 'draft' in spec
        spec.setdefault('draft', parent['draft'])
        lineage = index['lineage']
    spec = validate(spec)
    if prior:
        check_reply(parent,spec,draft_supplied)
    else:
        for fact in spec["facts"]:
            _check_quantity(fact, _compact(spec["draft"].replace("\n","。")), None)
    basis = encoded(spec)
    lineage = lineage or digest(basis)
    revision = digest(basis + (previous or '').encode())
    directory = directory.resolve(strict=True)
    target = directory / ('试单交接-' + revision[:16])
    bundle = target / BUNDLE
    if not target.exists():
        stage = Path(tempfile.mkdtemp(prefix='.试单交接-',dir=directory))
        try:
            (stage/DRAFT).write_bytes((spec['draft'].strip() + '\n').encode('utf-8'))
            (stage/BASIS).write_bytes(basis)
            workbook(stage/SHEET, spec)
            manifest = dict(schema=SCHEMA, project=spec['project'], edition=spec['edition'], parentSha256=previous,
                            lineage=lineage, revision=revision, files={n: digest(read_small(stage/n)) for n in MEMBERS})
            (stage/INDEX).write_bytes(encoded(manifest))
            with ZipFile(stage/BUNDLE, 'w', compression=ZIP_DEFLATED) as archive:
                for name in (*MEMBERS, INDEX):
                    archive.write(stage/name, name)
            inspect_bundle(stage/BUNDLE)
            try:
                os.rename(stage, target)
            except OSError:
                if not target.is_dir():
                    raise
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    _, index, _ = inspect_bundle(bundle)
    if index['revision'] != revision:
        raise ValueError('目标版本与本次材料不一致。')
    return receipt(bundle)


def compare(first, second):
    editions = [inspect_bundle(p)[1] for p in (first, second)]
    if editions[0]['lineage'] != editions[1]['lineage'] or editions[0]['revision'] == editions[1]['revision']:
        raise ValueError('请选择同一试单的两个不同版次。')
    return {'editions': [receipt(first), receipt(second)],
            'changedFiles': [name for name in MEMBERS if editions[0]['files'][name] != editions[1]['files'][name]]}


def main():
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest='action', required=True)
    writer = commands.add_parser('save')
    writer.add_argument('--spec', type=Path, required=True)
    writer.add_argument('--output', type=Path, required=True)
    writer.add_argument('--prior', type=Path)
    commands.add_parser('open').add_argument('package', type=Path)
    diff = commands.add_parser('compare')
    diff.add_argument('first', type=Path)
    diff.add_argument('second', type=Path)
    args = cli.parse_args()
    if args.action == 'save':
        answer = save(args.spec, args.output, args.prior)
    elif args.action == 'open':
        answer = receipt(args.package.resolve(strict=True))
    else:
        answer = compare(args.first.resolve(strict=True), args.second.resolve(strict=True))
    print(json.dumps(answer, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as error:
        raise SystemExit(str(error))
