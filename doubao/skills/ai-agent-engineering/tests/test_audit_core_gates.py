import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/'scripts'/'audit_core_gates.py'
SPEC=importlib.util.spec_from_file_location('core_gate_audit',SCRIPT)
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)

class CoreGateAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'impl.py').write_text('print("ok")')
    def gate(self,**kw):
        item={'requirement':'r1','implementation_path':'impl.py','entrypoint':'python impl.py',
              'negative_assertion':'bad input is rejected','status':'PASS'};item.update(kw);return item
    def test_valid_pass(self):
        r=M.audit(self.root,{'gates':[self.gate()]});self.assertTrue(r['manifest_valid']);self.assertTrue(r['core_all_pass'])
    def test_nonpass_is_valid_but_not_complete(self):
        r=M.audit(self.root,{'gates':[self.gate(status='NOT_RUN')]});self.assertTrue(r['manifest_valid']);self.assertFalse(r['core_all_pass'])
    def test_missing_file(self):
        r=M.audit(self.root,{'gates':[self.gate(implementation_path='missing.py')]});self.assertFalse(r['manifest_valid'])
    def test_unsafe_path(self):
        r=M.audit(self.root,{'gates':[self.gate(implementation_path='../x')]});self.assertFalse(r['manifest_valid'])
    def test_duplicate_requirement(self):
        g=self.gate();r=M.audit(self.root,{'gates':[g,g]});self.assertFalse(r['manifest_valid'])
    def test_missing_evidence(self):
        r=M.audit(self.root,{'gates':[self.gate(negative_assertion='')]});self.assertFalse(r['manifest_valid'])
    def test_extra_field(self):
        r=M.audit(self.root,{'gates':[self.gate(extra='x')]});self.assertFalse(r['manifest_valid'])
    def test_invalid_status_type(self):
        r=M.audit(self.root,{'gates':[self.gate(status=[])]});self.assertFalse(r['manifest_valid'])
    def test_empty_manifest(self):
        with self.assertRaises(ValueError):M.audit(self.root,{'gates':[]})
if __name__=='__main__':unittest.main()
