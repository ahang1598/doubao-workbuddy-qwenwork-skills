"""Runnable example: service operations dashboard with a linked daily ticket log.

python3 scripts/excel_designer_example.py --output ./designer.xlsx
Synthetic data is explicitly marked; replace it with task inputs.
"""
import argparse
from datetime import date
try:
    from .excel_book import Book, Col
except ImportError:
    from excel_book import Book, Col


def build(theme="晴空明蓝"):
    book = Book(theme)
    categories = ['账户问题', '使用咨询', '故障反馈']
    teams = ['一线组', '技术组']
    channels = ['在线会话', '邮件', '电话']
    options = book.options('选项字典', {
        '问题类型': categories, '责任组': teams, '渠道': channels,
        '进展': ['待处理', '处理中', '已处理'],
    })
    days = [date(2026, 11, day) for day in range(14, 21)]
    weekly = [
        [(12, 10, 0), (9, 8, 0), (7, 5, 1)],
        [(15, 13, 0), (10, 9, 0), (8, 6, 1)],
        [(14, 12, 1), (11, 9, 0), (11, 8, 2)],
        [(16, 14, 0), (12, 10, 1), (10, 8, 1)],
        [(13, 10, 1), (13, 12, 0), (12, 8, 2)],
        [(17, 14, 0), (14, 12, 1), (15, 10, 2)],
        [(20, 17, 1), (15, 13, 0), (12, 9, 1)],
    ]
    tickets = book.table('工单明细', [
        Col('日期', 'date', key=True),
        Col('新增', 'int', total='sum', lo=0),
        Col('已解决', 'int', total='sum', lo=0),
        Col('未解决', 'int', formula='=[新增]-[已解决]', total='sum'),
        Col('超时', 'int', total='sum', lo=0),
        Col('问题类型', 'list', source=options['问题类型']),
    ], rows=[[day, incoming, solved, overdue, category]
             for day, counts in zip(days, weekly)
             for category, (incoming, solved, overdue) in zip(categories, counts)], capacity=28)
    book.table('跟进记录', [
        Col('工单编号', key=True), Col('责任组', 'list', source=options['责任组']),
        Col('渠道', 'list', source=options['渠道']), Col('进展', 'list', source=options['进展']),
        Col('备注', 'note'),
    ], rows=[
        ['TK-014', '一线组', '在线会话', '待处理', '补充账户验证信息'],
        ['TK-026', '技术组', '邮件', '处理中', '排查登录异常'],
        ['TK-031', '技术组', '电话', '待处理', '确认故障复现步骤'],
    ], capacity=10)

    incoming, solved, overdue = map(sum, zip(*(values for group in weekly for values in group)))
    home = book.page('总览', '客服工单运营看板', '模拟数据 · 11月14–20日新增工单 · 按受理日统计',
                     pill='服务周报')
    headline = home.row()
    for label, icon, formula, example in [
        ('新增工单', 'clipboard-list', '=SUM({工单明细.新增})', incoming),
        ('已解决', 'circle-check', '=SUM({工单明细.已解决})', solved),
        ('未解决', 'hourglass', '=SUM({工单明细.未解决})', incoming - solved),
    ]:
        headline.card(4, label, icon=icon).metric(
            {'formula': formula, 'display_value': f'{example} 件'}, '0" 件"')
    headline2 = home.row(align_to=headline)
    headline2.card(4, '超时工单', icon='clock').metric(
        {'formula': '=SUM({工单明细.超时})', 'display_value': f'{overdue} 件'}, '0" 件"')
    headline2.card(4, '解决率', icon='gauge').metric({
        'formula': '=IFERROR(SUM({工单明细.已解决})/SUM({工单明细.新增}),0)',
        'display_value': f'{solved / incoming:.1%}',
    }, '0.0%')
    headline2.card(4, '待跟进', icon='list-checks').metric({
        'formula': '=COUNTIF({跟进记录.进展},"待处理")', 'display_value': '2 件',
    }, '0" 件"')

    def daily_sum(day, column):
        return f'=SUMIF({tickets.col("日期")},DATE({day.year},{day.month},{day.day}),{tickets.col(column)})'

    def category_sum(category, column):
        return f'=SUMIF({tickets.col("问题类型")},"{category}",{tickets.col(column)})'

    row = home.row(align_to=headline)
    row.card(8, '每日新增与解决', icon='chart-column').chart(
        'col', cats=[f'{day.month}/{day.day}' for day in days],
        series={column: [daily_sum(day, column) for day in days] for column in ('新增', '已解决')},
        number_format='0', labels=True)
    breakdown = []
    for i, category in enumerate(categories):
        opened, closed, late = map(sum, zip(*(group[i] for group in weekly)))
        breakdown.append([
            category,
            {'formula': category_sum(category, '未解决'), 'display_value': str(opened - closed)},
            {'formula': category_sum(category, '超时'), 'display_value': str(late)},
        ])
    row.card(4, '未解决工单分布', icon='chart-pie').chart(
        'doughnut', cats=categories, series={'未解决': [entry[1]['formula'] for entry in breakdown]},
        height_px=170).table(
            ['问题类型', '未解决', '超时'], breakdown, dots=True, number_formats=[None, '0', '0'])

    row = home.row()
    row.card(6, '子表导航', icon='link').navigation([
        {'sheet': '工单明细', 'description': '按日期和问题类型录入新增、已解决和超时量，供首页汇总。'},
        {'sheet': '跟进记录', 'description': '记录重点工单的责任组和处理进度，供值班交接。'},
        {'sheet': '选项字典', 'description': '集中维护问题类型、责任组、渠道和进展选项。'},
    ])
    row.card(6, '使用说明', icon='notebook-pen').text(
        '按日更新本周工单明细，新增与已解决使用同一批工单口径。超时是未解决工单中的一部分。'
        '待跟进统计跟进记录中标为待处理的工单。')
    rules = home.row().card(12, '跟进设置', icon='settings')
    settings = rules.row()
    settings.form([
        {'label': '值班组', 'kind': 'list', 'source': options['责任组'], 'value': teams[0]},
        {'label': '首选渠道', 'kind': 'list', 'source': options['渠道'], 'value': channels[0]},
    ], span=4)
    settings.form([
        {'label': '响应时限（小时）', 'kind': 'int', 'value': 4, 'lo': 1, 'hi': 48},
        {'label': '复核窗口（天）', 'kind': 'int', 'value': 2, 'lo': 1, 'hi': 30},
    ], span=4)
    settings.form([
        {'label': '超时提醒阈值', 'kind': 'int', 'value': 10, 'lo': 1},
        {'label': '解决率目标', 'kind': 'pct', 'value': .9, 'lo': 0, 'hi': 1},
    ], span=4)
    rules.text('用于值班交接与人工复核。报表按明细中的已解决和超时记录统计。')
    book.order(['总览', '工单明细', '跟进记录', '选项字典'])
    return book


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    build().save(args.output)
