#!/usr/bin/env python3
"""Offline template regression tests; fixtures are synthetic, not market evidence."""
import copy
import json
from pathlib import Path
import re
import tempfile
import unittest
from render_html import ASSETS, ROOT, Renderer, choose_columns, select_theme
from test_validate_report import svg_fixture, render_svg_fixture
from validate_report import ReportParser, validate_data, validate_html

class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.data,self.svg=svg_fixture(self.base)
        self.data['report'].update(schema_version=4,html_navigation_position='before_cover',response_depth='analysis_only')
        self.layout={'brief_section_id':'SEC01','blocks':{'B01':{'role':'finding'}}}

    def render(self,data=None,layout=None,query='科技数码竞品'):
        d=self.data if data is None else data
        obj=Renderer(d,self.layout if layout is None else layout,self.base,query)
        text=obj.render()
        path=self.base/'rendered.html';path.write_text(text,encoding='utf-8',newline='\n')
        r,ctx=validate_data(d,self.base);validate_html(path,ctx,r)
        self.assertFalse(r.errors,r.errors)
        return text,obj

    def test_v4_contract_and_exact_svg(self):
        text,obj=self.render()
        self.assertIn(self.svg,text)
        parser=ReportParser();parser.feed(text)
        self.assertLess(parser.tocs[0]['start'],parser.covers[0]['start'])
        self.assertEqual([b['id'] for b in parser.blocks],['B01','B02'])
        self.assertIn('class="report-main"',text)
        self.assertIn('report-template-version',text)
        self.assertNotIn('class="opp"',text)

    def test_theme_keyword_routing_no_permanent_wine(self):
        for query,theme in [('抗老护肤','wine'),('敏感肌护肤','forest'),('科技数码','navy'),('咖啡餐饮','amber'),('无品类研究','slate')]:
            with self.subTest(theme=theme):
                text,obj=self.render(query=query)
                self.assertEqual(obj.theme,theme)
                if theme!='wine':self.assertNotIn('#7C1D2E',text)
                self.assertIn('--primary:'+obj.tokens['primary'],text)
                self.assertIn('--accent:'+obj.tokens['accent'],text)

    def test_all_palette_contrasts_pass(self):
        for theme in ('wine','forest','navy','amber','slate'):
            self.assertEqual(select_theme('',{'theme':theme})[0],theme)

    def test_custom_theme_malicious_css_or_bad_contrast_rejected(self):
        for token in ('#ffffff','red;}</style><script>alert(1)</script>'):
            with self.subTest(token=token),self.assertRaises(ValueError):
                select_theme('',{'theme':'navy','theme_reason':'test','custom_tokens':{'primary':token}})

    def test_unknown_theme_and_tokens_fail(self):
        for config in ({'theme':'unknown'},{'theme':'navy','custom_tokens':{'x':'#ffffff'}}):
            with self.assertRaises(ValueError):select_theme('',config)

    def test_numeric_highlight_keeps_link_attributes_and_text(self):
        self.data['output']['blocks'][0]['text']='数字 300至800元、-19.52%、50.44亿元、28天，引用[1]。'
        text,_=self.render()
        parser=ReportParser();parser.feed(text)
        self.assertEqual(''.join(parser.blocks[0]['text']).strip(),self.data['output']['blocks'][0]['text'])
        self.assertIn('<span class="num">300至800元</span>',text)
        self.assertIn('href="https://example.com/evidence"',text)
        self.assertNotIn('href="https://example.com/<span',text)

    def test_sentence_split_retains_unterminated_tail_and_semicolons(self):
        self.data['output']['blocks'][0]['text']='证据：一句。第二句；尾句不补标点[1]'
        self.layout['blocks']['B01']={'split':'sentence'}
        self.render()
        self.layout['blocks']['B01']={'split':'semicolon'}
        self.render()

    def test_manual_segments_text_guard(self):
        text=self.data['output']['blocks'][0]['text']
        self.layout['blocks']['B01']={'segments':[text[:10],text[10:]]}
        self.render()
        self.layout['blocks']['B01']['segments']=['changed']
        with self.assertRaises(ValueError):Renderer(self.data,self.layout,self.base).render()

    def test_table_and_list_structure(self):
        self.data['visuals']=[]
        self.data['output']['blocks']=[
            {'id':'B01','section_id':'SEC01','kind':'table','source_ids':['S01'],'text':'合成表 列一 列二 值一 40元[1]'},
            {'id':'B02','section_id':'SEC01','kind':'list','source_ids':['S01'],'text':'品牌甲：合成事实[1]。 品牌乙：合成边界。'}]
        self.layout['blocks']={'B01':{'caption':'合成表','rows':[['列一','列二'],['值一','40元[1]']]},
                               'B02':{'items':['品牌甲：合成事实[1]。','品牌乙：合成边界。']}}
        text,_=self.render()
        self.assertIn('<colgroup>',text);self.assertIn('class="card mini-grid"',text)
        del self.layout['blocks']['B01']['rows']
        with self.assertRaises(ValueError):Renderer(self.data,self.layout,self.base).render()

    def test_fact_text_and_attributes_are_escaped(self):
        self.data['report']['title']='测试" <script>不可执行</script>'
        self.data['output']['blocks'][0]['text']='<script>这是引用原文</script> 40%[1]'
        text,_=self.render()
        self.assertNotIn('<script>这是引用原文</script>',text)
        self.assertIn('&lt;script&gt;',text)

    def test_references_preserve_canonical_text_and_default_fold(self):
        self.data['output']['sections'].append({'id':'SEC_REF','title':'来源与方法','query_ids':[],'insight_ids':[]})
        self.data['output']['blocks'].append({'id':'B03','section_id':'SEC_REF','kind':'references','text':'[1] Synthetic source（Fixture）。synthetic；已打开原文。','source_ids':['S01']})
        text,_=self.render()
        self.assertIn('<details class="report-details" data-print-expand>',text)
        self.assertNotIn('data-print-expand open',text)

    def test_hero_only_allows_leading_meta_and_finding_outside(self):
        self.data['output']['blocks'].insert(0,{'id':'BMETA','section_id':'SEC01','kind':'paragraph','text':'合成研究范围','source_ids':[]})
        self.layout['hero_block_ids']=['BMETA']
        text,_=self.render()
        self.assertLess(text.index('data-block-id="BMETA"'),text.index('</header>'))
        self.assertGreater(text.index('data-block-id="B01"'),text.index('</header>'))
        self.layout['hero_block_ids']=['B01']
        with self.assertRaises(ValueError):Renderer(self.data,self.layout,self.base)

    def test_variable_finding_counts_and_objects(self):
        self.data['visuals']=[]
        self.data['objects'].append(dict(self.data['objects'][0],id='O3',name='第三合成对象'))
        self.data['coverage'].append(dict(self.data['coverage'][0],id='C3',object_id='O3'))
        for n in (1,2,3,4,5,7,8):
            with self.subTest(n=n):
                self.data['output']['blocks']=[{'id':f'F{i}','section_id':'SEC01','kind':'paragraph','text':f'合成发现{i}，40%[1]。','source_ids':['S01']} for i in range(n)]
                self.layout['blocks']={f'F{i}':{'role':'finding'} for i in range(n)}
                text,_=self.render()
                self.assertEqual(text.count('class="vcard"'),n)
                cols=choose_columns(n)
                self.assertTrue(cols==1 or n%cols!=1)

    def test_opportunity_and_hypothesis_decoration_not_in_block(self):
        self.layout['blocks']['B01']={'role':'hypothesis'}
        self.data['output']['blocks'][0]['text']='机会（待验证）：合成条件40%[1]。'
        text,_=self.render()
        self.assertIn('class="opp hyp"',text)
        self.assertIn('class="opp-no" aria-hidden="true">01',text)

    def test_navigation_position_and_legacy_are_both_strict(self):
        legacy=copy.deepcopy(self.data);legacy['report'].pop('html_navigation_position')
        path=self.base/'legacy.html';path.write_text(render_svg_fixture(legacy,self.svg),encoding='utf-8')
        r,ctx=validate_data(legacy,self.base);validate_html(path,ctx,r);self.assertFalse(r.errors,r.errors)
        new=copy.deepcopy(self.data)
        r,ctx=validate_data(new,self.base);validate_html(path,ctx,r)
        self.assertTrue(any('precede the cover' in e for e in r.errors))
        new['report']['html_navigation_position']='unknown'
        self.assertTrue(validate_data(new,self.base)[0].errors)

    def test_missing_nav_target_duplicate_nav_still_fail(self):
        text,_=self.render()
        for altered in (text.replace('href="#section-SEC01"','href="#missing"'),text.replace('</nav>','</nav><nav data-report-toc="top-sticky"></nav>')):
            path=self.base/'wrong.html';path.write_text(altered,encoding='utf-8')
            r,ctx=validate_data(self.data,self.base);validate_html(path,ctx,r);self.assertTrue(r.errors)

    def test_material_limits_cannot_be_collapsed(self):
        self.layout['collapsed_section_ids']=['SEC01']
        with self.assertRaises(ValueError):Renderer(self.data,self.layout,self.base)

    def test_feishu_rules_are_dynamic_and_do_not_publish(self):
        skill=(ROOT/'SKILL.md').read_text(encoding='utf-8')
        rules=(ROOT/'references'/'html-template.md').read_text(encoding='utf-8')
        self.assertIn('不生成独立“研究范围、对象与证据口径”章',skill)
        self.assertIn('加粗“口径说明：”',skill)
        self.assertIn('日期与编号按每次 query 生成',skill)
        self.assertIn('价格不可跨币种/规格/渠道/促销条件横比',rules)
        self.assertNotIn('2026 年 8 月',skill)
        self.assertIn('双格式先改共同内容基线',(ROOT/'references'/'delivery.md').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main(verbosity=2)
