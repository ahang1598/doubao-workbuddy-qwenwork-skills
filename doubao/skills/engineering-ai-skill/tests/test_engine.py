#!/usr/bin/env python3
"""Independent synthetic regression suite; all drawing cases are newly authored."""
import copy
import xml.etree.ElementTree as ET
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import openpyxl

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scripts'))
from ledger_engine import evaluate, public_result, LedgerError, parse_expression, canonical_tree, render_expression
from quantity_workbook import build, verify
from inventory_inputs import inventory

def fixture(n):return json.loads(next((HERE/'fixtures').glob(n+'-*.json')).read_text())
def calc(result,i):return next(x for x in result['calculations'] if x['id']==i)
def value(result,i):return result['_results'][i].value

class EngineTests(unittest.TestCase):
    def setUp(self):
        base=os.environ.get('ENGINEERING_TEST_OUTPUT_ROOT')
        if base:Path(base).mkdir(parents=True,exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(prefix='synthetic-',dir=base);self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        p=patch.object(socket,'create_connection',side_effect=AssertionError('network forbidden'));p.start();self.addCleanup(p.stop)
    def test_s01_correct_typed_outer_and_inner(self):
        r=evaluate(fixture('01'));self.assertEqual(value(r,'perimeter'),Decimal('8.4'));self.assertEqual(value(r,'opening'),Decimal('2.8'))
    def test_s01_mixed_frame_blocks_confirmed_quantity(self):
        d=fixture('01');d['calculations'][0]['expression']='2*(inner_x+outer_y)'
        old=d['calculations'][0]['requires'].pop('outer_x');d['calculations'][0]['requires']['inner_x']=old
        r=evaluate(d);self.assertEqual(calc(r,'perimeter')['state'],'Conflict');self.assertIsNone(value(r,'perimeter'))
    def test_source_value_conflict_keeps_unrelated_count(self):
        d=fixture('02');other=copy.deepcopy(d['parameters'][0]);other['id']='exposed_second';other['value']='0.70';d['parameters'].append(other)
        r=evaluate(d);self.assertIsNone(value(r,'total_height'));self.assertEqual(value(r,'count_total'),6)
        self.assertEqual(r['_results']['exposed'].state,'Conflict')
    def test_s02_correct_height_chain(self):
        r=evaluate(fixture('02'));self.assertEqual(value(r,'total_height'),Decimal('0.80'))
    def test_s02_wrong_total_conflict(self):
        d=fixture('02');d['parameters'][2]['value']='0.77';r=evaluate(d)
        self.assertEqual(calc(r,'total_height')['state'],'Conflict');self.assertEqual(value(r,'count_total'),6)
    def test_s02_unknown_embedded_not_borrowed_or_zero(self):
        d=fixture('02');d['parameters'][1].update(value=None,state='Unknown',reason='missing embedded dimension')
        r=evaluate(d);self.assertEqual(calc(r,'total_height')['state'],'Unknown');self.assertIsNone(value(r,'total_height'))
    def test_s03_count_expression(self):
        r=evaluate(fixture('03'));self.assertEqual(value(r,'count_total'),24)
        self.assertEqual(calc(r,'count_total')['expression'],'endpoints * rows')
    def test_s03_wrong_display_multiplier_rejected(self):
        d=fixture('03');d['calculations'][1]['stated_expression']='endpoints*rows*bays'
        r=evaluate(d);self.assertEqual(calc(r,'count_total')['state'],'Conflict');self.assertIn('DISPLAY_EXPRESSION_MISMATCH',calc(r,'count_total')['issues'])
    def test_s03_wrong_handwritten_result_rejected(self):
        d=fixture('03');d['calculations'][1]['stated_value']='22'
        r=evaluate(d);self.assertIn('STATED_RESULT_MISMATCH',calc(r,'count_total')['issues'])
    def test_s04_volume_dimensions(self):
        self.assertEqual(value(evaluate(fixture('04')),'volume'),Decimal('0.39375'))
    def test_s04_unsafe_or_text_expression_refused(self):
        for expression in ["__import__('os').system('id')",'thickness ** 9','87.625 m² ×0.065','thickness[0]','sum([thickness])']:
            with self.assertRaises(LedgerError):parse_expression(expression)
    def test_missing_dimension_requirements_refused(self):
        d=fixture('04');d['calculations'][0]['requires']={}
        with self.assertRaises(LedgerError):evaluate(d)
    def test_wrong_output_unit_conflict(self):
        d=fixture('04');d['calculations'][0]['unit']='m2'
        with self.assertRaisesRegex(LedgerError,'PHYSICAL_TYPE_UNIT_MISMATCH'):evaluate(d)
    def test_s05_same_removal_scope_cross_category_conflict(self):
        r=evaluate(fixture('05'));self.assertTrue(all(x['state']=='Conflict' for x in r['items']))
        self.assertTrue(all(x['total'] is None for x in r['scope_summaries']))
    def test_s05_alias_shown_but_only_one_in_total(self):
        d=fixture('05');d['items'][1].update(alias_of='D1',relationship_reason='same removal work; second display only')
        r=evaluate(d);self.assertEqual(sum(x['included_in_total'] for x in r['items']),1)
        self.assertEqual(r['scope_summaries'][0]['total'],'18.75')
    def test_alias_different_action_is_rejected(self):
        d=fixture('06');d['items'][1].update(alias_of='A1',relationship_reason='incorrect attempted alias')
        with self.assertRaises(LedgerError):evaluate(d)
    def test_s06_remove_and_transport_both_retained(self):
        r=evaluate(fixture('06'));self.assertEqual(len(r['scope_summaries']),2)
        self.assertTrue(all(i['included_in_total'] for i in r['items']));self.assertTrue(all(i['state']=='Confirmed' for i in r['items']))
    def test_exclusive_needs_one_selection(self):
        d=fixture('06')
        for i in d['items']:i['exclusive_group']='choice';i['selected']=False
        r=evaluate(d);self.assertTrue(all(i['state']=='Conflict' for i in r['items']))
    def test_exclusive_selected_only_once(self):
        d=fixture('06')
        for i in d['items']:i['exclusive_group']='choice';i['selected']=False
        d['items'][0].update(selected=True,relationship_reason='synthetic alternative selected by supplied rule')
        r=evaluate(d);self.assertEqual(sum(i['included_in_total'] for i in r['items']),1)
    def test_s07_all_rows_filterable(self):
        r=evaluate(fixture('07'));self.assertEqual(len(r['items']),5)
        self.assertTrue(all(i['category'] for i in r['items']));self.assertTrue(all(c['status']=='covered' for c in r['coverage']))
    def test_s07_missing_category_refused(self):
        d=fixture('07');d['items'][0]['category']=''
        with self.assertRaises(LedgerError):evaluate(d)
    def test_s07_required_scope_missing_refused(self):
        d=fixture('07');d['items']=[i for i in d['items'] if i['category']!='lighting']
        with self.assertRaises(LedgerError):evaluate(d)
    def test_s07_missing_scope_can_be_explicit_insufficient_input(self):
        d=fixture('07');d['items']=[i for i in d['items'] if i['category']!='lighting'];d['coverage_exceptions']=[{'category':'lighting','status':'insufficient_input','reason':'synthetic electrical detail absent'}]
        r=evaluate(d);self.assertEqual(next(x['status'] for x in r['coverage'] if x['category']=='lighting'),'insufficient_input')
    def test_s08_parameter_change_all_downstream_not_independent(self):
        d=fixture('08');a=evaluate(d);self.assertEqual(value(a,'layer_volume'),Decimal('0.3624'))
        d['parameters'][0]['value']='4.7';b=evaluate(d)
        self.assertEqual(value(b,'gross_area'),Decimal('10.81'));self.assertEqual(value(b,'net_area'),Decimal('10.21'));self.assertEqual(value(b,'layer_volume'),Decimal('0.4084'))
        self.assertEqual(value(a,'independent_count'),value(b,'independent_count'))
    def test_cycle_dag_refused(self):
        d=fixture('08');d['calculations'][0]['expression']='net_area+opening';d['calculations'][0]['requires']=copy.deepcopy(d['calculations'][1]['requires']);d['calculations'][0]['requires']['net_area']=d['calculations'][0]['requires'].pop('gross_area')
        with self.assertRaisesRegex(LedgerError,'CYCLIC_DAG'):evaluate(d)
    def test_s09_estimate_propagation_not_confirmed(self):
        r=evaluate(fixture('09'));self.assertEqual(value(r,'volume'),Decimal('0.266'));self.assertEqual(calc(r,'volume')['state'],'Estimate')
        self.assertTrue(calc(r,'volume')['assumptions']);self.assertEqual(r['scope_summaries'][0]['confirmed_subtotal'],'0')
    def test_s09_unknown_volume_not_zero(self):
        d=fixture('09');d['parameters'][1].update(value=None,state='Unknown',reason='dimension absent')
        r=evaluate(d);self.assertIsNone(value(r,'volume'));self.assertIsNone(r['scope_summaries'][0]['total']);self.assertEqual(calc(r,'volume')['state'],'Unknown')
    def test_unknown_cannot_have_numeric_zero(self):
        d=fixture('09');d['parameters'][1].update(value='0',state='Unknown',reason='absent')
        with self.assertRaises(LedgerError):evaluate(d)
    def test_confirmed_unread_source_refused(self):
        d=fixture('10');d['sources'][0]['read_status']='unreadable'
        with self.assertRaises(LedgerError):evaluate(d)
    def test_s10_real_excel_formula_and_independent_decimal(self):
        d=fixture('10');r,v=build(d,self.root/'book');self.assertEqual(calc(r,'area')['value'],'6.84')
        w=openpyxl.load_workbook(self.root/'book/quantities.xlsx',data_only=False)
        self.assertEqual(w['Calculations']['B2'].data_type,'f');self.assertIn('Parameters!$B$2',w['Calculations']['B2'].value)
        self.assertTrue(all(w['Items'].cell(i,2).value for i in range(2,w['Items'].max_row+1)))
        self.assertFalse(list(w['Items'].merged_cells.ranges));w.close();self.assertGreater(v['formula_cells'],0)
    def test_s10_replacing_formula_with_plausible_constant_fails(self):
        d=fixture('10');build(d,self.root/'book');p=self.root/'book/quantities.xlsx'
        w=openpyxl.load_workbook(p);w['Calculations']['B2']=6.84;w.save(p);w.close()
        with self.assertRaisesRegex(LedgerError,'WORKBOOK_MISMATCH'):verify(d,p)
    def test_text_formula_not_accepted_as_real(self):
        d=fixture('10');build(d,self.root/'book');p=self.root/'book/quantities.xlsx';w=openpyxl.load_workbook(p)
        w['Calculations']['B2']='3.6*1.9=6.84';w.save(p);w.close()
        with self.assertRaises(LedgerError):verify(d,p)
    def test_formula_blank_parameter_guard_present(self):
        d=fixture('10');build(d,self.root/'book');w=openpyxl.load_workbook(self.root/'book/quantities.xlsx')
        self.assertIn('COUNT(B2)<1',w['Parameters']['D2'].value)
        self.assertNotIn('IFERROR',w['Calculations']['B2'].value);w.close()
    def test_s11_absent_cache_not_fake_failure_or_pass(self):
        _,v=build(fixture('11'),self.root/'book')
        self.assertEqual(v['structure_and_formulas'],'PASS');self.assertEqual(v['excel_engine_execution'],'NOT_EXECUTED_BY_THIS_SCRIPT')
        self.assertGreater(v['all_formula_caches_missing'],0);self.assertEqual(v['status'],'STRUCTURE_PASS_CACHE_NOT_AVAILABLE')
    def test_s12_compatibility_names_not_geometry_proof(self):
        f=fixture('12');p=self.root/'bundle.zip'
        with zipfile.ZipFile(p,'w') as z:
            for name,body in zip(f['names'],f['payloads']):z.writestr(name,body)
        r=inventory(p);self.assertEqual(r['geometry_read'],'NOT_VERIFIED');self.assertEqual(len(r['members']),2)
        self.assertNotEqual(r['members'][0]['sha256'],r['members'][1]['sha256'])
        self.assertTrue(all(x['semantic_read']=='NOT_VERIFIED' for x in r['members']))
    def test_unsafe_archive_member_refused(self):
        p=self.root/'unsafe.zip'
        with zipfile.ZipFile(p,'w') as z:z.writestr('../escape.dwg','synthetic')
        with self.assertRaises(ValueError):inventory(p)
    def test_source_text_formula_injection_remains_literal(self):
        d=fixture('10');d['sources'][0]['locator']='=HYPERLINK("invalid://no-network")';build(d,self.root/'book')
        w=openpyxl.load_workbook(self.root/'book/quantities.xlsx');self.assertEqual(w['Sources']['C2'].data_type,'s');w.close()
    def test_output_revision_not_overwritten(self):
        d=fixture('10');build(d,self.root/'book')
        with self.assertRaises(LedgerError):build(d,self.root/'book')

    def test_units_mm_and_m_computed_in_same_SI_system(self):
        d=fixture('10');d['parameters'][0]['value']='3600';d['parameters'][0]['unit']='mm'
        r=evaluate(d);self.assertEqual(value(r,'area'),Decimal('6.84'))
        _,v=build(d,self.root/'mm_book');self.assertEqual(v['structure_and_formulas'],'PASS')
    def test_changed_parameter_rebuilds_real_workbook_audit(self):
        d=fixture('08');build(d,self.root/'before')
        d['parameters'][0]['value']='4.7';result,_=build(d,self.root/'after')
        self.assertEqual(calc(result,'layer_volume')['value'],'0.4084')
        w=openpyxl.load_workbook(self.root/'after/quantities.xlsx',data_only=False)
        row=2+result['calculation_order'].index('layer_volume')
        self.assertEqual(Decimal(str(w['Calculations'].cell(row,5).value)),Decimal('0.4084'))
        self.assertEqual(w['Calculations'].cell(row,2).data_type,'f');w.close()
    def test_zero_times_unknown_does_not_hide_unknown(self):
        d=fixture('09');d['parameters'][0].update(value=None,state='Unknown',reason='no area',assumptions=[])
        d['calculations'][0]['expression']='area*thickness*0'
        r=evaluate(d);self.assertIsNone(value(r,'volume'));self.assertEqual(calc(r,'volume')['state'],'Unknown')
    def test_no_unconfirmed_model_numbers_are_added(self):
        d=fixture('10');d['parameters'][0]['state']='Estimate';d['parameters'][0]['assumptions']=[]
        with self.assertRaises(LedgerError):evaluate(d)

    def test_dimensionally_invalid_addition_fails_closed(self):
        d=fixture('04');d['calculations'][0]['expression']='area+thickness'
        self.assertEqual(calc(evaluate(d),'volume')['state'],'Conflict')
    def test_nonfinite_parameter_refused(self):
        d=fixture('10');d['parameters'][0]['value']='NaN'
        with self.assertRaises(LedgerError):evaluate(d)
    def test_unknown_dependencies_do_not_become_finite_by_zero(self):
        d=fixture('09');d['parameters'][1].update(state='Unknown',value=None,reason='missing dimension')
        d['calculations'][0]['expression']='area*thickness+area*thickness*0'
        self.assertIsNone(value(evaluate(d),'volume'))

    def test_high_precision_compute_does_not_silently_export_excel(self):
        d=fixture('10');d['parameters'][0]['value']='0.12345678901234567890123456789';d['parameters'][1]['value']='1'
        r=evaluate(d);self.assertEqual(value(r,'area'),Decimal('0.12345678901234567890123456789'))
        with self.assertRaisesRegex(LedgerError,'EXCEL_PRECISION_LIMIT'):build(d,self.root/'unsafe_precision')
        self.assertFalse((self.root/'unsafe_precision').exists())

    def test_long_decimal_display_retains_exact_literal(self):
        d=fixture('10');n=d['calculations'][0]
        literal='0.1234567890123456789012345'
        n['expression']='length*'+literal;n['unit']='m';n['semantics']['quantity_kind']='length'
        n['requires']={'length':n['requires']['length']}
        r=evaluate(d);display=calc(r,'area')['expression']
        self.assertIn(literal,display)
        a,_=parse_expression(n['expression']);b,_=parse_expression(display)
        self.assertEqual(canonical_tree(a,n['expression']),canonical_tree(b,display))
        self.assertEqual(value(r,'area'),Decimal('0.4444444404444444440444442'))
    def test_stated_decimal_last_digit_difference_not_hidden_by_float(self):
        d=fixture('10');n=d['calculations'][0]
        n['expression']='length*0.1234567890123456789012345';n['stated_expression']='length*0.1234567890123456789012346'
        n['unit']='m';n['semantics']['quantity_kind']='length';n['requires']={'length':n['requires']['length']}
        self.assertIn('DISPLAY_EXPRESSION_MISMATCH',calc(evaluate(d),'area')['issues'])
    def test_excel_long_literal_export_rejected_without_rounding(self):
        d=fixture('10');n=d['calculations'][0]
        n['expression']='length*0.1234567890123456789012345';n['unit']='m';n['semantics']['quantity_kind']='length';n['requires']={'length':n['requires']['length']}
        with self.assertRaisesRegex(LedgerError,'EXCEL_PRECISION_LIMIT'):build(d,self.root/'long_literal')
        self.assertFalse((self.root/'long_literal').exists())
    def test_fractional_calculated_count_conflict(self):
        d=fixture('03');d['calculations'][1]['expression']='endpoints*rows/7'
        r=evaluate(d);self.assertIsNone(value(r,'count_total'));self.assertEqual(calc(r,'count_total')['state'],'Conflict')
        self.assertTrue(any('CALCULATED_COUNT_INVALID' in e for e in calc(r,'count_total')['issues']))
    def test_negative_calculated_count_conflict(self):
        d=fixture('03');d['calculations'][1]['expression']='endpoints*rows-25'
        self.assertEqual(calc(evaluate(d),'count_total')['state'],'Conflict')
    def test_ratio_fraction_and_scalar_negative_allowed(self):
        for kind,expression,expected in [('ratio','endpoints*rows/7',Decimal(24)/Decimal(7)),('scalar','endpoints*rows-25',Decimal('-1'))]:
            d=fixture('03');d['calculations'][1]['expression']=expression;d['calculations'][1]['unit']='1';d['calculations'][1]['semantics']['quantity_kind']=kind
            r=evaluate(d);self.assertEqual(calc(r,'count_total')['state'],'Confirmed')
            self.assertTrue(abs(value(r,'count_total')-expected)<Decimal('1e-25'))
    def inject_caches(self,path,caches):
        ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        rid='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        with zipfile.ZipFile(path) as z:content={n:z.read(n) for n in z.namelist()}
        book=ET.fromstring(content['xl/workbook.xml']);rels=ET.fromstring(content['xl/_rels/workbook.xml.rels'])
        targets={r.attrib['Id']:r.attrib['Target'] for r in rels}
        for sheet in book.findall('{'+ns+'}sheets/{'+ns+'}sheet'):
            name=sheet.attrib['name'];target=targets[sheet.attrib['{'+rid+'}id']]
            member=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            xml=ET.fromstring(content[member])
            for cell in xml.iter('{'+ns+'}c'):
                key=(name,cell.attrib['r'])
                if key not in caches:continue
                self.assertIsNotNone(cell.find('{'+ns+'}f'))
                for v in list(cell):
                    if v.tag in ('{'+ns+'}v','{'+ns+'}is'):cell.remove(v)
                value=caches[key];cell.attrib['t']='str' if value is None or isinstance(value,str) else 'n'
                v=ET.SubElement(cell,'{'+ns+'}v');v.text='' if value is None else str(value)
            content[member]=ET.tostring(xml,encoding='utf-8',xml_declaration=True)
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for n,b in content.items():z.writestr(n,b)
    def all_known_caches(self):
        return {('Parameters','D2'):'Confirmed',('Parameters','D3'):'Confirmed',
          ('Calculations','B2'):6.84,('Calculations','D2'):'Confirmed',
          ('Items','I2'):6.84,('Items','K2'):'Confirmed',
          ('ScopeSummary','D2'):6.84,('ScopeSummary','E2'):0,('ScopeSummary','F2'):6.84,
          ('ScopeSummary','G2'):0,('ScopeSummary','H2'):'Confirmed',('ScopeSummary','I2'):6.84}
    def test_all_xml_caches_match_without_claiming_office_execution(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,self.all_known_caches())
        r=verify(d,p);self.assertEqual(r['status'],'STRUCTURE_AND_ALL_FORMULA_CACHES_MATCH')
        self.assertEqual(r['excel_cache_values_checked'],12);self.assertEqual(r['all_formula_caches_missing'],0)
        self.assertEqual(r['excel_engine_execution'],'NOT_EXECUTED_BY_THIS_SCRIPT')
    def test_partial_cache_result_explicitly_partial(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,{('Calculations','B2'):6.84})
        r=verify(d,p);self.assertEqual(r['status'],'STRUCTURE_PASS_CACHES_PARTIAL')
        self.assertEqual(r['excel_cache_values_checked'],1);self.assertGreater(r['all_formula_caches_missing'],0)
    def test_wrong_parameter_state_cache_refused(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,{('Parameters','D2'):'Estimate'})
        with self.assertRaisesRegex(LedgerError,'Parameters!D2'):verify(d,p)
    def test_wrong_calculation_state_cache_refused(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,{('Calculations','D2'):'Unknown'})
        with self.assertRaisesRegex(LedgerError,'Calculations!D2'):verify(d,p)
    def test_wrong_item_quantity_cache_refused(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,{('Items','I2'):8.84})
        with self.assertRaisesRegex(LedgerError,'Items!I2'):verify(d,p)
    def test_wrong_item_state_cache_refused(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,{('Items','K2'):'Conflict'})
        with self.assertRaisesRegex(LedgerError,'Items!K2'):verify(d,p)
    def test_wrong_summary_total_cache_refused(self):
        d=fixture('10');build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx';self.inject_caches(p,{('ScopeSummary','I2'):999})
        with self.assertRaisesRegex(LedgerError,'ScopeSummary!I2'):verify(d,p)
    def test_wrong_summary_subtotal_or_state_cache_refused(self):
        for coord,bad in [('D2',99),('E2',1),('F2',11),('G2',1),('H2','Estimate')]:
            d=fixture('10');out=self.root/coord;build(d,out);p=out/'quantities.xlsx';self.inject_caches(p,{('ScopeSummary',coord):bad})
            with self.assertRaisesRegex(LedgerError,'ScopeSummary!'+coord):verify(d,p)
    def test_unknown_explicit_blank_caches_match_not_zero(self):
        d=fixture('09');d['parameters'][1].update(state='Unknown',value=None,reason='synthetic missing thickness')
        build(d,self.root/'cache');p=self.root/'cache/quantities.xlsx'
        self.inject_caches(p,{('Calculations','B2'):None,('Calculations','D2'):'Unknown',('Items','I2'):None,('Items','K2'):'Unknown',('ScopeSummary','I2'):None})
        r=verify(d,p);self.assertEqual(r['excel_cache_values_checked'],5)
        self.inject_caches(p,{('Items','I2'):0})
        with self.assertRaisesRegex(LedgerError,'Items!I2'):verify(d,p)

    def test_expression_canonicalization_does_not_use_caller_decimal_precision(self):
        expr='length * 0.123456789012345678901234567890123456789'
        tree,_=parse_expression(expr)
        with localcontext() as ctx:
            ctx.prec=6
            shown=render_expression(tree,expr)
            self.assertIn('0.123456789012345678901234567890123456789',shown)
    def test_equivalent_decimal_lexemes_have_same_canonical_tree(self):
        a='length*0.5000';b='length * 0.5'
        ta,_=parse_expression(a);tb,_=parse_expression(b)
        self.assertEqual(canonical_tree(ta,a),canonical_tree(tb,b))
        self.assertEqual(render_expression(ta,a),render_expression(tb,b))
    def test_root_minimal_long_literal_reproduction_is_fixed(self):
        d=fixture('08');n=copy.deepcopy(d['calculations'][2]);n['expression']='length*0.1234567890123456789012345'
        n['unit']='m';n['semantics']['quantity_kind']='length';n['requires']={'length':d['calculations'][0]['requires']['length']};d['calculations']=[n]
        r=evaluate(d);self.assertEqual(value(r,'layer_volume'),Decimal('0.5185185138518518513851849'))
        self.assertIn('0.1234567890123456789012345',calc(r,'layer_volume')['expression'])

if __name__=='__main__':unittest.main(verbosity=2)
