"""Offline fixtures for citation matching, resumable verification and file checks."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_draft as draft
import check_prepare as prep
import verify_literature as verify
import check_docx

ZH = ROOT / "paper-write-zh/scripts/check_prepare.py"


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.wf = Path(temp.name)
        self.registry = SCRIPTS / "quality-registry.sample.json"
        self.ref = dict(title="Water security. A review", first_author="Cole", year=2020,
                        doi="10.1234/mock", url="https://example.invalid/mock")
        self.item = dict(self.ref, author_count=3)
        self.entry = "Cole, S., Li, X., & Fox, J. (2020). Water security. A review. Test. https://doi.org/10.1234/mock"

    def test_whole_title(self):
        self.assertTrue(draft.reference_matches_verified(self.entry, self.item))
        for text in ("A survey", "Another review"):
            self.assertFalse(draft.reference_matches_verified(self.entry.replace("A review", text), self.item))

    def test_doi_markdown(self):
        self.assertTrue(draft.reference_matches_verified(self.entry.replace("https://doi.org/10.1234/mock",
                                  "[DOI](https://doi.org/10.1234/mock)"), self.item))
        self.assertEqual(draft.normalize_doi("10.1234/test(2)"), "10.1234/test(2)")

    def test_publisher_family(self):
        self.assertTrue(verify.first_author_matches("Deyà Tortella, B.", ["B. Deyà Tortella"], "Deyà Tortella")[0])
        self.assertFalse(verify.first_author_matches("Tortella", ["B. Deyà Tortella"], "Deyà Tortella")[0])

    def test_wrong_doi(self):
        self.assertFalse(draft.reference_matches_verified(self.entry + "x", self.item))

    def test_author_count(self):
        for body, fail in [("Cole (2020)", True), ("Cole et al. (2020)", False),
                           ("(Cole et al., 2020)", False)]:
            errors = []
            draft.check_reference_traceability(body+"\n## References\n"+self.entry,
                                               {"core_literature": [self.item]}, errors, "apa7")
            self.assertEqual(bool(errors), fail, errors)

    def test_heading_before_author(self):
        for header in ["# Water Security\n\n", "## Water Security\n", "Water Security\r\n\r\n"]:
            result = draft.extract_author_year_citations(header + "Cole et al. (2020)", "apa7")
            self.assertEqual(result[0][0], "Cole")

    def test_words(self):
        text = "# My Title\n## Abstract\nExtra words.\n## Introduction\nGössling co-authored it.\n| ignored |\n## References\nBook."
        self.assertEqual(draft.count_words(text), 3)

    def test_year_conflict(self):
        best = dict(self.ref, authors=["S. Cole"], year=2019)
        self.assertIn("YEAR_MISMATCH", verify.verify_authenticity(self.ref, best)["flags"])

    def test_venue(self):
        registry = verify.load_quality_registry(str(self.registry))
        for venue in ("", "Teaching and Society"):
            self.assertFalse(verify.match_venue(venue, set(), registry["venues"]))

    def run_refs(self, refs):
        path = self.wf / "candidates.json"
        prep.write_json(path, dict(references=refs))
        return prep.run_online_verification(path, self.wf, 1, self.registry, 3)

    def completed(self, group, *_):
        results = []
        for ref in group:
            best = dict(ref, authors=["S. Cole", "X. Li", "J. Fox"], container_title="Nature")
            with patch.object(verify, "collect_metadata", return_value={"best_raw": best}):
                results.append(verify.verify_reference(ref, 0, None, verify.load_quality_registry(str(self.registry)),
                                                       "", 2026, verify.Trace("test", "", "")))
        return results, {}, ""

    def test_batches_and_incremental(self):
        refs = [dict(self.ref, doi="10.1234/test"+str(i), title="Title "+str(i)) for i in range(6)]
        with patch.object(prep, "verify_batch", side_effect=self.completed) as batch:
            errors, info = self.run_refs(refs)
            self.assertFalse(errors, errors)
            self.assertEqual([len(c.args[0]) for c in batch.call_args_list], [5,1])
            self.assertEqual(self.run_refs(refs)[1]["cache_hits"], 6)
            refs[0]["title"] = "A new title"
            self.assertEqual(self.run_refs(refs)[1]["cache_hits"], 5)
            self.assertEqual(batch.call_count, 3)

    def test_interrupted(self):
        refs = [self.ref, dict(self.ref, title="More", doi="10.1234/two")]
        first = self.completed(refs[:1])[0]
        with patch.object(prep, "verify_batch", return_value=(first, {}, "timeout")):
            self.assertTrue(self.run_refs(refs)[0])
        with patch.object(prep, "verify_batch", side_effect=self.completed) as batch:
            self.assertFalse(self.run_refs(refs)[0])
            self.assertEqual(batch.call_args.args[0], refs[1:])

    def test_limit_retry(self):
        with patch.object(prep, "verify_batch", return_value=([], {}, "timeout")) as batch:
            for _ in range(3):
                self.assertTrue(self.run_refs([self.ref])[0])
            self.assertEqual(batch.call_count, 2)

    @unittest.skipUnless(ZH.is_file(), "Chinese source check requires the Chinese module")
    def test_duplicate_sources(self):
        spec = importlib.util.spec_from_file_location("zh_prepare", ZH)
        zh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(zh)
        path = self.wf / "sources.md"
        header = "| ID | 来源 | 证据层级 | 可支持 | URL | 核验状态 | 核验依据 |\n"
        row = "| A | 张三，测试，2024 | 期刊 | 观点 | https://doi.org/10.1234/abc | 已核验 | 期刊原文第七页 |\n"
        path.write_text(header+row, encoding="utf8")
        self.assertFalse(zh.check_source_pool(path, 1, True))
        path.write_text(header+row+row.replace(" A ", " B "), encoding="utf8")
        self.assertTrue(zh.check_source_pool(path, 1, True))

    def test_standalone(self):
        import shutil
        import subprocess
        import os
        for lang in ("en", "zh"):
            source = SCRIPTS.parent if lang == "en" else ZH.parents[1]
            if lang == "zh" and not ZH.is_file():
                continue
            d = self.wf / ("isolated " + lang) / "draft"
            shutil.copytree(source, d, ignore=shutil.ignore_patterns(".workflow", "__pycache__"))
            w = d / ".workflow"
            w.mkdir()
            meta = dict(mode="draft", task_scope="revise", needs_citation="no",
                        output_target="markdown_only", paper_type="other")
            if lang == "en":
                meta.update(citation_style="apa7", min_words=1)
                body = "The water supply changes seasonally. Towns monitor 12 wells."
            else:
                meta.update(citation_style="gbt7714_numeric", discipline_branch="hss_empirical", min_chars=1)
                body = "水资源供给随季节变化。当地持续监测12口水井。"
            source_text = "# Test\n\n" + body + "\n"
            (w/"meta.json").write_text(json.dumps(meta), encoding="utf8")
            (w/"revision_contract.json").write_text(json.dumps({"preserve":["Test"], "approved_changes":[]}), encoding="utf8")
            (w/"original_draft.md").write_text(source_text, encoding="utf8")
            (w/"paper_draft.md").write_text(source_text, encoding="utf8")
            def run(target):
                return subprocess.run(["make", target], cwd=d, capture_output=True, text=True,
                                      env=dict(os.environ, PYTHONPATH="", PYTHONDONTWRITEBYTECODE="1"))
            result = run("deliver")
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertEqual((w/"paper_final.md").read_text(encoding="utf8"), source_text)
            (w/"paper_draft.md").write_text(source_text.replace("12", "13"), encoding="utf8")
            self.assertNotEqual(run("write").returncode, 0)
            self.assertEqual(json.loads((w/"draft_check.json").read_text(encoding="utf8"))["status"], "fail")

    def test_toc(self):
        path = self.wf / "mock.docx"
        for content, status in [("", "fail"), ("Introduction 1", "pass")]:
            xml = ('<w:document xmlns:w="'+check_docx.W[1:-1]+'"><w:p><w:t>Title</w:t>'
                   '<w:fldSimple w:instr="TOC"><w:t>'+content+'</w:t></w:fldSimple></w:p></w:document>')
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", xml)
            self.assertEqual(check_docx.inspect(path)["status"], status)


if __name__ == "__main__":
    unittest.main()
