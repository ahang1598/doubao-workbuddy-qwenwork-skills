import copy
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from test_cad import fixture
from geometry import validate
from dxf_io import write_dxf
from native_review import inventory,compare,assert_safe_removal
import ezdxf

class NativeTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_native_library_opens_without_repair(self):
  p=self.root/'a.dxf';write_dxf(fixture(),p);doc=ezdxf.readfile(p);a=doc.audit();self.assertFalse(a.has_errors);self.assertFalse(a.has_fixes);self.assertEqual(len(doc.modelspace()),8)
 def test_projected_dimension_not_euclidean(self):
  d=fixture();d['points']['P1']=['640','180'];d['anchors'][0]['measurement_axis']='x';self.assertEqual(validate(d)['anchors'][0]['status'],'MATCH')
 def test_opt_in_paper_layout_does_not_scale_model(self):
  d=fixture();d['pages'][0]['paper_layout']={'paper_size_mm':['210','297'],'view_center':['320','180']};p=self.root/'a.dxf';write_dxf(d,p);doc=ezdxf.readfile(p);vp=list(doc.layouts.get('Sheet_A').query('VIEWPORT'))[-1];self.assertEqual(vp.dxf.view_height,297*40);self.assertEqual(len(doc.modelspace()),8)
 def test_xdata_incoming_handle_blocks_deletion(self):
  doc=ezdxf.new('R2010');doc.appids.new('SYNTHETIC');point=doc.modelspace().add_point((0,0));line=doc.modelspace().add_line((0,0),(1,1));line.set_xdata('SYNTHETIC',[(1005,point.dxf.handle)]);p=self.root/'source.dxf';doc.saveas(p)
  self.assertRaises(ValueError,assert_safe_removal,p,[point.dxf.handle]);self.assertEqual(inventory(p)['sha256'],inventory(p)['sha256'])
 def test_raw_record_diff_includes_viewport_fields(self):
  doc=ezdxf.new('R2010');layout=doc.layouts.new('SYN');vp=layout.add_viewport(center=(30,40),size=(40,60),view_center_point=(0,0),view_height=100);a=self.root/'a.dxf';b=self.root/'b.dxf';doc.saveas(a);vp.dxf.view_center_point=(3,5);doc.saveas(b);r=compare(a,b);self.assertTrue(any((x['before'] or {}).get('type')=='VIEWPORT' for x in r['changes']))
 def test_header_and_unhandled_record_insertion_detected(self):
  a=self.root/'a.dxf';b=self.root/'b.dxf';a.write_text('0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n');b.write_text(a.read_text().replace('70\n4\n','70\n6\n').replace('2\nENTITIES\n','2\nENTITIES\n0\nPOINT\n10\n0\n20\n0\n'))
  r=compare(a,b);self.assertTrue(r['header_changed']);self.assertEqual(len(r['unhandled_records_comparison']),1);self.assertIsNone(r['unhandled_records_comparison'][0]['before'])
 def test_unknown_handle_not_inferred_safe(self):
  doc=ezdxf.new();a=self.root/'a.dxf';doc.saveas(a);self.assertRaises(ValueError,assert_safe_removal,a,['DEADBEEF'])
if __name__=='__main__':unittest.main()
