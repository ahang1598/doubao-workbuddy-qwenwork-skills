#!/usr/bin/env python3
"""批量校验：对全部案由模板生成空白 docx，与官方模板逐单元格比对，输出 PASS/FAIL 总表。

用法： python verify_all.py [--official-dir <官方模板目录>]
官方模板目录：--official-dir 参数 > 环境变量 COMPLAINT_OFFICIAL_DIR > 默认 ../要素式起诉状
      （目录内放官方 docx/doc，文件名见下方 MAP 的值；目录不存在时退出码 2 并给出提示）
依赖：同目录 generate_complaint.py（复用其引擎与版式后处理）、verify_against_template.py。
"""
import os
import re
import sys
import glob
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TPL_DIR = os.path.join(ROOT, 'templates')
DEFAULT_OFF_DIR = os.path.normpath(os.path.join(ROOT, '..', '要素式起诉状'))


def resolve_official_dir(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if '--official-dir' in argv:
        i = argv.index('--official-dir')
        if i + 1 < len(argv):
            return os.path.abspath(argv[i + 1])
    env = os.environ.get('COMPLAINT_OFFICIAL_DIR')
    return os.path.abspath(env) if env else DEFAULT_OFF_DIR


OFF_DIR = resolve_official_dir()


def official_docx_path(off_name):
    return os.path.join(OFF_DIR, f'{off_name}.docx')


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(m)
    except SystemExit:
        pass
    return m


G = _load('gen', os.path.join(HERE, 'generate_complaint.py'))
V = _load('ver', os.path.join(HERE, 'verify_against_template.py'))

# 模板 stem → 官方 docx 文件名（不含扩展名）
MAP = {
    'admin_agreement': '行政协议行政起诉状',
    'admin_compensation': '行政补偿行政起诉状',
    'admin_compensation_claim': '行政赔偿行政起诉状',
    'admin_permit': '行政许可行政起诉状',
    'administrative_enforcement': '行政强制执行行政起诉状',
    'administrative_non_performance': '不履行法定职责行政起诉状',
    'administrative_penalty': '行政处罚行政起诉状',
    'administrative_reconsideration': '行政复议行政起诉状',
    'construction_contract': '建设工程施工合同纠纷起诉状',
    'credit_card': '信用卡纠纷起诉状',
    'crew_labor_contract': '船员劳务合同纠纷民事起诉状',
    'divorce': '离婚纠纷起诉状',
    'ecological_damage': '生态环境损害赔偿诉讼民事起诉状',
    'ecological_destruction': '生态破坏民事公益诉讼民事起诉状',
    'environmental_pollution': '环境污染民事公益诉讼民事起诉状',
    'finance_lease': '融资租赁合同纠纷起诉状',
    'financial_loan': '金融借款合同纠纷起诉状',
    'gov_info_disclosure_admin': '政府信息公开行政起诉状',
    'guarantee_insurance': '保证保险合同纠纷起诉状',
    'house_sale_contract': '房屋买卖合同纠纷起诉状',
    'infringe_copyright': '侵害著作权及邻接权纠纷民事起诉状',
    'infringe_design_patent': '侵害外观设计专利权纠纷民事起诉状',
    'infringe_plant_variety': '侵害植物新品种权纠纷民事起诉状',
    'insurance': '人身保险合同纠纷起诉状',
    'labor_contract': '劳动合同纠纷起诉状',
    'labor_dispute': '劳动争议纠纷起诉状',
    'land_expropriation_admin': '国有土地上房屋征收决定行政起诉状',
    'lending': '民间借贷纠纷起诉状',
    'liability_insurance': '责任保险合同纠纷起诉状',
    'maritime_freight_agency': '海上、通海水域货运代理合同纠纷民事起诉状',
    'maritime_personal_injury': '海上、通海水域人身损害责任纠纷民事起诉状',
    'monopoly_admin': '垄断纠纷行政起诉状',
    'monopoly_civil': '垄断纠纷民事起诉状',
    'patent_infringement': '侵害发明专利权纠纷民事起诉状',
    'patent_invalidity_admin': '专利无效行政纠纷行政起诉状',
    'property_loss_insurance': '财产损失保险合同纠纷起诉状',
    'property_service': '物业服务合同纠纷起诉状',
    'rental': '房屋租赁合同纠纷起诉状',
    'sales': '买卖合同纠纷起诉状',
    'securities_fraud': '证券虚假陈述责任纠纷起诉状',
    'ship_collision': '船舶碰撞损害责任纠纷民事起诉状',
    'tech_contract': '技术合同纠纷民事起诉状',
    'trade_secret': '侵害商业秘密纠纷民事起诉状',
    'trademark_infringement': '侵害商标权纠纷民事起诉状',
    'trademark_review_admin': '商标申请驳回复审纠纷行政起诉状',
    'traffic_accident': '机动车交通事故责任纠纷起诉状',
    'unfair_competition': '不正当竞争纠纷民事起诉状',
    'work_injury_admin': '工伤保险资格或者待遇认定行政起诉状',
}


def build_blank_docx(tpl_path, name, out_docx):
    """复用引擎对单个模板生成空白 docx（结构校验用）。"""
    template = open(tpl_path, encoding='utf-8').read()
    template = G._expand_parties(template, {})
    template = G._normalize_table_cells(template)
    try:
        fragment = G.fill_template(template, {})
    except Exception:
        fragment = template
    fragment = G._format_notice_cell(fragment)
    fragment = G._curly_quotes(fragment)
    fragment = G._break_party_labels(fragment)
    fragment = G._mark_section_heads(fragment)
    fragment = re.sub(r'\$\{[^}]*\}', '', fragment)  # 去残留占位符
    return G.export_docx(fragment, name, out_docx)


def _batch_convert_officials(workdir):
    """把全部官方 legacy .doc（伪 .docx）经 *一次* soffice 调用批量转 docx。
    逐文件调用会因 soffice/wpsoffice 用户配置串行锁而挂起，必须合并为单次转换。"""
    import shutil
    import subprocess
    srcs = [os.path.join(OFF_DIR, f'{n}.docx') for n in set(MAP.values())]
    srcs = [s for s in srcs if os.path.exists(s)]
    soffice = (shutil.which('soffice') or shutil.which('libreoffice')
               or '/Applications/LibreOffice.app/Contents/MacOS/soffice')
    out = os.path.join(workdir, 'off')
    os.makedirs(out, exist_ok=True)
    try:
        subprocess.run([soffice, '--headless', '--convert-to',
                        'docx:MS Word 2007 XML', '--outdir', out, *srcs],
                       check=True, capture_output=True, timeout=600)
    except Exception:  # noqa: BLE001
        return None
    return out


def main():
    import tempfile
    if not os.path.isdir(OFF_DIR):
        print(f'找不到官方模板目录：{OFF_DIR}\n'
              '本脚本需要法院官方要素式起诉状 docx（不随技能包分发）才能逐单元格比对。\n'
              '请用 --official-dir <目录> 或环境变量 COMPLAINT_OFFICIAL_DIR 指定后重试；'
              '文件名见脚本内 MAP。')
        return 2
    workdir = tempfile.mkdtemp(prefix='verify_all_')
    off_dir = _batch_convert_officials(workdir) or OFF_DIR
    results = []
    stems = sorted(os.path.splitext(os.path.basename(p))[0].replace('-complaint', '')
                   for p in glob.glob(os.path.join(TPL_DIR, '*-complaint.html')))
    for stem in stems:
        tpl = os.path.join(TPL_DIR, f'{stem}-complaint.html')
        off_name = MAP.get(stem)
        off = os.path.join(off_dir, f'{off_name}.docx') if off_name else None
        if not off or not os.path.exists(off):
            # 回退到原始目录（未预转时由 verify 内部 _ensure_docx 处理）
            off = os.path.join(OFF_DIR, f'{off_name}.docx') if off_name else None
        if not off or not os.path.exists(off):
            results.append((stem, 'NO-OFFICIAL', off_name or '?', ''))
            continue
        out = os.path.join(workdir, f'{stem}.docx')
        try:
            if not build_blank_docx(tpl, off_name, out):
                results.append((stem, 'GEN-ERROR', off_name, '')); continue
        except Exception as e:  # noqa: BLE001
            results.append((stem, f'GEN-ERROR:{type(e).__name__}', off_name, '')); continue
        # 要素定义（schema）状态：与模板比对相互独立，单独列出
        case_type = G.case_type_for_template(stem)
        schema_status = G._load_schema(case_type)[1] if case_type else G.SCHEMA_MISSING
        schema_mark = {'ok': 'ok', 'missing': '缺失', 'invalid': '损坏',
                       'unsupported': '格式不符'}.get(schema_status, schema_status)
        # 静默跑 verify，捕获 PASS/FAIL
        import io
        import contextlib
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = V.verify(out, off)
            txt = buf.getvalue()
            mrow = re.search(r'行数：官方 (\d+) \| 生成 (\d+)', txt)
            ndiff = re.search(r'真实差异 (\d+) 处', txt)
            tag = 'PASS' if rc == 0 else 'FAIL'
            detail = (f'行{mrow.group(1)}/{mrow.group(2)}' if mrow else '') + \
                     (f' diff{ndiff.group(1)}' if ndiff else '')
            results.append((stem, tag, detail, schema_mark))
        except Exception as e:  # noqa: BLE001
            results.append((stem, f'VERIFY-ERR:{type(e).__name__}', off_name, schema_mark))

    print(f'{"模板":<32} {"结果":<10} {"要素定义":<10} 详情')
    print('-' * 74)
    npass = nfail = nerr = nschema = 0
    for stem, tag, detail, schema_mark in results:
        print(f'{stem:<32} {tag:<10} {schema_mark:<10} {detail}')
        if tag == 'PASS':
            npass += 1
        elif tag.startswith('FAIL'):
            nfail += 1
        else:
            nerr += 1
        if schema_mark != 'ok':
            nschema += 1
    print('-' * 74)
    print(f'PASS {npass} | FAIL {nfail} | 其他 {nerr} | 共 {len(results)}')
    print(f'要素定义可用 {len(results) - nschema} | 缺失/损坏/格式不符 {nschema}（不阻断模板比对，'
          '但对应案由生成时不做必填项校验）')
    return 0 if nerr == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
