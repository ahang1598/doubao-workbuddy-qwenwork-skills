import importlib.util
from pathlib import Path
import unittest
SCRIPT=Path(__file__).resolve().parents[1]/'scripts'/'audit_conditions.py'
SPEC=importlib.util.spec_from_file_location('condition_audit',SCRIPT)
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)
class ConditionAuditTests(unittest.TestCase):
    def occ(self,cid='C1',artifact='report',section='body',requirement='required'):
        return {'condition_id':cid,'artifact':artifact,'section':section,'requirement':requirement}
    def test_consistent_required(self):
        r=M.audit({'occurrences':[self.occ(),self.occ(artifact='actions',section='table')]});self.assertTrue(r['passed'])
    def test_required_optional_conflict(self):
        r=M.audit({'occurrences':[self.occ(),self.occ(artifact='summary',requirement='optional')]});self.assertFalse(r['passed'])
    def test_multiple_conditions(self):
        r=M.audit({'occurrences':[self.occ(),self.occ(cid='C2',requirement='optional')]});self.assertTrue(r['passed'])
    def test_blank_id(self):
        r=M.audit({'occurrences':[self.occ(cid='')]});self.assertFalse(r['passed'])
    def test_invalid_requirement(self):
        r=M.audit({'occurrences':[self.occ(requirement='maybe')]});self.assertFalse(r['passed'])
    def test_extra_field(self):
        x=self.occ();x['extra']=1;r=M.audit({'occurrences':[x]});self.assertFalse(r['passed'])
    def test_invalid_requirement_type(self):
        r=M.audit({'occurrences':[self.occ(requirement=[])]});self.assertFalse(r['passed'])
    def test_empty(self):
        with self.assertRaises(ValueError):M.audit({'occurrences':[]})
if __name__=='__main__':unittest.main()
