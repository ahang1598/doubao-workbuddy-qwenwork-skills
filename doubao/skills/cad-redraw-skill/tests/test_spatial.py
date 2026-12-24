"""Synthetic transfer tests: never encode evaluation drawing numbers or answers."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from test_cad import fixture
from geometry import evaluate_dimension_chain, validate, bounds
from dxf_io import write_dxf, read_dxf, verify_native, values
from deliver import preview_svg, preview_png
from native_review import inventory, compare
import ezdxf


class SpatialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def chain(self):
        c = copy.deepcopy(fixture()['dimension_chains'][0])
        c.update(parts=['170', '390'], total='560')
        c['total_scope'].update(end_station='560')
        c['part_scopes'][0].update(end_station='170')
        c['part_scopes'][1].update(start_station='170', end_station='560')
        return c

    def test_valid_contiguous_chain(self):
        r = evaluate_dimension_chain(self.chain())
        self.assertEqual(r['status'], 'MATCH')
        self.assertTrue(r['relationship_verified'])

    def test_legacy_numeric_mismatch_not_source_conflict(self):
        c = self.chain(); del c['part_scopes']; c['total'] = '590'
        r = evaluate_dimension_chain(c)
        self.assertEqual(r['difference'], '-30')
        self.assertEqual(r['status'], 'UNKNOWN')

    def test_same_sum_but_local_slot_not_chain(self):
        c = self.chain(); c['part_scopes'][1]['object_id'] = 'IndependentSlot'
        self.assertEqual(evaluate_dimension_chain(c)['status'], 'UNKNOWN')

    def test_gap_not_conflict(self):
        c = self.chain(); c['part_scopes'][1]['start_station'] = '210'
        self.assertEqual(evaluate_dimension_chain(c)['reason'], 'GAP_OVERLAP_OR_DIFFERENT_TOTAL_RANGE')

    def test_overlap_not_match(self):
        c = self.chain(); c['part_scopes'][1]['start_station'] = '150'
        self.assertEqual(evaluate_dimension_chain(c)['status'], 'UNKNOWN')

    def test_unconfirmed_endpoint_not_match(self):
        c = self.chain(); c['part_scopes'][1]['confirmed'] = False
        self.assertEqual(evaluate_dimension_chain(c)['status'], 'UNKNOWN')

    def test_reversed_and_unsorted_spans_supported(self):
        c = self.chain(); c['part_scopes'].reverse(); c['parts'].reverse()
        for p in c['part_scopes']:
            p['start_station'], p['end_station'] = p['end_station'], p['start_station']
        self.assertEqual(evaluate_dimension_chain(c)['status'], 'MATCH')

    def test_different_axis_or_unit_keeps_unknown(self):
        for k,v in [('axis','y'),('unit','m'),('view_id','Section')]:
            c = self.chain(); c['part_scopes'][1][k] = v
            self.assertEqual(evaluate_dimension_chain(c)['status'], 'UNKNOWN')

    def test_verified_chain_can_conflict(self):
        c = self.chain(); c['parts'][1] = '391'
        self.assertEqual(evaluate_dimension_chain(c)['status'], 'CONFLICT')

    def arc_ledger(self, start='0', end='90'):
        d = fixture()
        d['entities'].append({'id':'DoorSwing','type':'ARC','at':'B0','radius':'55','start_angle':start,'end_angle':end,
            'layer':'COMPONENT','page':'Sheet_A','basis':'written','source_quote':'synthetic quarter swing',
            'source_location':'synthetic door hinge','feature_ids':['Ffree']})
        return d

    def test_arc_roundtrip_and_tamper(self):
        d=self.arc_ledger(); p=self.root/'arc.dxf'; write_dxf(d,p)
        r=read_dxf(p); a=next(e for e in r['entities'] if e['type']=='ARC')
        self.assertEqual(values(a,50),['0.0']); self.assertEqual(values(a,51),['90.0'])
        a['pairs']=[(c,'120' if c==51 else v) for c,v in a['pairs']]
        self.assertRaises(ValueError,verify_native,d,r)

    def test_arc_cross_zero_and_bounds(self):
        d=self.arc_ledger('270','90'); d['entities']=d['entities'][-1:]
        self.assertEqual(bounds(d),['0','-55','55','55'])

    def test_arc_not_full_circle(self):
        self.assertRaises(ValueError,validate,self.arc_ledger('0','0'))

    def test_arc_preview_outputs(self):
        d=self.arc_ledger(); s=self.root/'arc.svg'; p=self.root/'arc.png'
        preview_svg(d,'Sheet_A',s); preview_png(d,'Sheet_A',p)
        self.assertIn('<path',s.read_text()); self.assertGreater(p.stat().st_size,0)

    def test_view_center_changed_paper_center_unchanged(self):
        d=ezdxf.new('R2010'); lay=d.layouts.new('SheetX')
        v=lay.add_viewport(center=(30,40),size=(50,60),view_center_point=(2,3),view_height=500)
        a=self.root/'a.dxf'; b=self.root/'b.dxf'; d.saveas(a)
        v.dxf.view_center_point=(8,9); d.saveas(b)
        x=compare(a,b)['focused_changes']['viewports']
        self.assertTrue(any('model_view_center' in r.get('changed_fields',[]) for r in x))
        self.assertFalse(any('paper_center' in r.get('changed_fields',[]) for r in x))

    def test_view_target_and_twist_retained(self):
        d=ezdxf.new('R2010'); lay=d.layouts.new('TargetSheet')
        v=lay.add_viewport(center=(30,40),size=(50,60),view_center_point=(2,3),view_height=500)
        v.dxf.view_target_point=(7,8,9); v.dxf.view_twist_angle=13
        p=self.root/'v.dxf'; d.saveas(p)
        r=next(x for x in inventory(p)['review_summary']['viewports'] if x['viewport_id']==str(v.dxf.id))
        self.assertEqual(r['model_view_target'],['7.0','8.0','9.0']); self.assertEqual(r['twist_angle'],'13.0')

    def test_layout_plot_field_subclass_not_confused(self):
        d=ezdxf.new('R2010'); lay=d.layouts.new('WideSheet')
        lay.page_setup(size=(420,297),margins=(5,6,7,8),units='mm')
        p=self.root/'l.dxf'; d.saveas(p)
        r=next(x for x in inventory(p)['review_summary']['layouts'] if x['name']=='WideSheet')
        self.assertEqual(r['paper_size'],['420.0','297.0'])
        self.assertIn('AcDbPlotSettings',r['raw_subclasses_present'])

    def test_entitites_section_paper_insert_not_model(self):
        # Paper-space entities can occur in ENTITIES, not only *Paper_Space blocks.
        raw='0\nSECTION\n2\nENTITIES\n0\nINSERT\n5\nA2\n100\nAcDbEntity\n67\n1\n410\nPaperSheet\n100\nAcDbBlockReference\n2\nFRAME\n10\n0\n20\n0\n0\nENDSEC\n0\nEOF\n'
        p=self.root/'s.dxf';p.write_text(raw)
        r=inventory(p)['review_summary']['block_references'][0]
        self.assertEqual(r['source_section'],'ENTITIES'); self.assertEqual(r['space']['plane'],'PAPER_SPACE')

    def test_block_member_paper_space(self):
        d=ezdxf.new('R2010');d.blocks.new('FRAME');d.layouts.new('AnotherSheet').add_blockref('FRAME',(0,0))
        p=self.root/'p.dxf';d.saveas(p)
        r=next(x for x in inventory(p)['review_summary']['block_references'] if x['name']=='FRAME')
        self.assertEqual(r['space']['plane'],'PAPER_SPACE')

    def test_application_page_settings_dictionary_paths(self):
        d=ezdxf.new('R2010'); app=d.rootdict.add_new_dict('CUSTOM_APP')
        x=app.add_xrecord('PageSettings'); x.reset([(1000,'PaperWidth'),(1040,420.0)])
        p=self.root/'x.dxf'; d.saveas(p)
        r=next(x for x in inventory(p)['review_summary']['application_records'] if ['CUSTOM_APP','PageSettings'] in x['dictionary_paths'])
        self.assertIn((1000,'PaperWidth'),r['payload_pairs'])

    def test_application_xdata_settings_detected_separately(self):
        d=ezdxf.new('R2010');d.appids.new('SYN_APP')
        br=d.modelspace().block_record;br.set_xdata('SYN_APP',[(1000,'Print/PaperWidth:315'),(1000,'Print/Scale:2:1')])
        a=self.root/'xa.dxf';b=self.root/'xb.dxf';d.saveas(a)
        br.set_xdata('SYN_APP',[(1000,'Print/PaperWidth:297'),(1000,'Print/Scale:1:1')]);d.saveas(b)
        r=compare(a,b)
        self.assertTrue(any('payload_pairs' in x.get('changed_fields',[]) for x in r['focused_changes']['xdata']))
        self.assertEqual(r['review_summaries']['before']['xdata'][-1]['application'],'SYN_APP')

    def test_numeric_summary_padding_not_text_trimming(self):
        raw='0\nSECTION\n2\nENTITIES\n0\nINSERT\n5\nAA\n100\nAcDbEntity\n67\n     1\n410\nSheet P\n100\nAcDbBlockReference\n2\n Frame text \n0\nENDSEC\n0\nEOF\n'
        p=self.root/'pad.dxf';p.write_text(raw);d=inventory(p);r=d['review_summary']['block_references'][0]
        self.assertEqual(r['space']['plane'],'PAPER_SPACE');self.assertEqual(r['name'],' Frame text ')
        self.assertIn((67,'     1'),d['records'][0]['pairs'])

    def test_viewports_layout_mapping_survives_block_rename(self):
        d=ezdxf.new('R2010');lay=d.layouts.new('MapSheet')
        lay.add_viewport(center=(30,40),size=(50,60),view_center_point=(2,3),view_height=500)
        p=self.root/'map.dxf';d.saveas(p)
        rs=inventory(p)['review_summary']['viewports']
        self.assertTrue(rs);self.assertTrue(all(x['space']['layout_name']=='MapSheet' for x in rs))

    def test_nonfinite_measurement_cache_not_valid(self):
        for cache in ('nan','inf','-1'):
            p=self.root/('cache_'+cache+'.dxf')
            p.write_text('0\nSECTION\n2\nENTITIES\n0\nDIMENSION\n5\nBB\n42\n'+cache+'\n0\nENDSEC\n0\nEOF\n')
            self.assertFalse(inventory(p)['review_summary']['dimensions'][0]['measurement_cache_valid'])

    def test_missing_dimension_cache_not_zero(self):
        raw='0\nSECTION\n2\nENTITIES\n0\nDIMENSION\n5\nA1\n70\n0\n13\n0\n23\n0\n14\n17\n24\n0\n0\nENDSEC\n0\nEOF\n'
        p=self.root/'d.dxf';p.write_text(raw)
        r=inventory(p)['review_summary']['dimensions'][0]
        self.assertIsNone(r['measurement_cache']);self.assertFalse(r['measurement_cache_valid'])
        self.assertFalse(r['render_block_present'])


if __name__ == '__main__':
    unittest.main()
