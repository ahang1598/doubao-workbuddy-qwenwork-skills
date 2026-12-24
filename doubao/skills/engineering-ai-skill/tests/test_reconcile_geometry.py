import importlib.util
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from equipment_reconcile import reconcile
from cad_measure import measure, same_ring, signed_area


def seeded():
    return {'schedule':[{'id':'A','group':'pump','label_state':'readable','model':'Q1','quantity':2,'locator':'p1 r1'},{'id':'B','group':'pump','label_state':'obscured','model':None,'quantity':1,'locator':'p1 r2'}],
            'observations':[{'id':k,'group':'pump','kind':'instance','floor':'F1','locator':'p2 '+k,'label_state':'readable' if m else 'missing','model':m,'identity_evidence':'depicted pump'} for k,m in [('a','Q1'),('b',None),('c','Q9')]],
            'comparable_groups':['pump'],'candidate_links':[{'schedule_id':'A','observation_id':'b','basis':'same family only'}]}


class EquipmentTests(unittest.TestCase):
    def test_equal_totals_do_not_close_model_gap(self):
        r=reconcile(seeded()); self.assertEqual(r['rows'][0]['state'],'LabelGap'); self.assertEqual(r['rows'][0]['label_gap'],-1)
        self.assertEqual(r['totals']['pump']['drawing_instances'],3); self.assertFalse(r['totals']['pump']['all_rows_match'])
    def test_obscured_label_has_no_delta(self):
        r=reconcile(seeded()); self.assertEqual(r['rows'][1]['state'],'NotComparable'); self.assertIsNone(r['rows'][1]['label_gap'])
    def test_missing_label_cannot_be_guessed(self):
        d=seeded();d['observations'][1]['model']='Q1'
        with self.assertRaises(ValueError):reconcile(d)
    def test_projection_keeps_physical_floor(self):
        d=seeded();r=dict(d['observations'][0],id='ref',kind='projection',instance_id='a',floor='F2');d['observations'].append(r)
        self.assertEqual(reconcile(d)['totals']['pump']['by_drawing_floor'],{'F1':3})
    def test_unknown_scope_keeps_gap_empty(self):
        d=seeded();d['comparable_groups']=[]; self.assertIsNone(reconcile(d)['rows'][0]['label_gap'])
    def test_duplicate_declared_model_preserves_ambiguity(self):
        d=seeded();d['schedule'].append(dict(d['schedule'][0],id='duplicate')); self.assertIsNone(reconcile(d)['rows'][0]['label_gap'])
    def test_candidate_does_not_count_as_instance(self):
        d=seeded();d['observations'].append(dict(d['observations'][0],id='weak',kind='candidate'))
        s=reconcile(d);self.assertEqual(s['totals']['pump']['drawing_instances'],3);self.assertEqual(len(s['candidate_symbols']),1)


@unittest.skipUnless(importlib.util.find_spec('ezdxf'), 'optional CAD reader not installed')
class GeometryTests(unittest.TestCase):
    def test_large_coordinate_area(self):
        x,y=38000000,3300000;self.assertEqual(signed_area([(x,y),(x+30,y),(x+30,y+20),(x,y+20)]),600)
    def test_reversal_matches_but_translation_does_not(self):
        a=[(0,0),(2,0),(2,1),(0,1)]; self.assertTrue(same_ring(a,a[::-1],.001));self.assertFalse(same_ring(a,[(x+30,y) for x,y in a],.001))
    def fixture(self,p):
        import ezdxf
        d=ezdxf.new();d.units=6;m=d.modelspace();box=[(0,0),(20,0),(20,20),(0,20)]
        h=m.add_lwpolyline(box,close=True,dxfattribs={'layer':'scope'}).dxf.handle
        m.add_lwpolyline(box[::-1],close=True,dxfattribs={'layer':'scope'});m.add_lwpolyline([(x+60,y) for x,y in box],close=True,dxfattribs={'layer':'scope'})
        b=d.blocks.new('module');edge=b.add_lwpolyline([(-1,-2),(1,-2),(1,2),(-1,2)],close=True).dxf.handle
        for at,rot in [((5,5),0),((5,5),180),((15,15),0),((20,5),0)]:m.add_blockref('module',at,dxfattribs={'rotation':rot,'layer':'slots'})
        t=d.blocks.new('marker');t.add_circle((0,0),.2);m.add_blockref('marker',(5,5),dxfattribs={'layer':'sign'})
        b=d.blocks.new('rings');out=b.add_lwpolyline([(0,2,1),(4,2,0),(4,10,1),(0,10,0)],format='xyb',close=False);inn=b.add_lwpolyline([(1,2,1),(3,2,0),(3,10,1),(1,10,0)],format='xyb',close=True)
        close=b.add_line((0,2),(0,10)); ri=m.add_blockref('rings',(5,5));d.saveas(p)
        return {'tolerance_units':.001,'boundary':{'handle':h,'layer':'scope','basis':'test scope'},'slots':{'layer':'slots','block_edges':{'module':edge},'marker_layer':'sign','marker_blocks':['marker']},'stadium_rings':[{'insert':ri.dxf.handle,'outer':out.dxf.handle,'inner':inn.dxf.handle,'outer_closing_line':close.dxf.handle,'basis':'test ring'}]}
    def test_duplicate_rotations_and_markers_do_not_add_count(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'a.dxf';r=measure(p,self.fixture(p));self.assertEqual(r['site_area_m2'],400)
            self.assertEqual(r['slots']['distinct_in_scope'],2);self.assertEqual(r['slots']['tagged_slot_count'],1)
            self.assertEqual(len(r['slots']['outside_or_crossing_slot_handles']),1)
            self.assertAlmostEqual(r['stadium_rings'][0]['area_m2'],16+3*math.pi)
    def test_open_curve_without_original_closing_edge_refused(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'a.dxf';s=self.fixture(p);s['stadium_rings'][0].pop('outer_closing_line');
            with self.assertRaises(ValueError):measure(p,s)
    def test_no_verified_unit_no_metric_area(self):
        import ezdxf
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'a.dxf';s=self.fixture(p);d=ezdxf.readfile(p);d.units=0;d.saveas(p);self.assertIsNone(measure(p,s)['site_area_m2'])
