"""S378 离线回归测试。题名、年份、DOI 与题录均为测试数据。"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import unicodedata

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_draft as c
import check_lark as lark


def binding(body, ref, author, style="apa7", **fields):
    heading = "Works Cited" if style == "mla9" else "References"
    source = dict(title="Sample title", first_author=author, year=2015, **fields)
    errors = []
    c.check_reference_traceability(f"{body}\n## {heading}\n{ref}",
                                   {"core_literature": [source]}, errors, style)
    return errors


class TestCitationNames(unittest.TestCase):
    def test_case_parenthetical(self):
        self.assertEqual(c.extract_author_year_citations("(Gössling, 2015)", "apa7"),
                         [("Gössling", "2015", "(Gössling, 2015)")])

    def test_case_joint(self):
        self.assertEqual(c.extract_author_year_citations("(Deyà Tortella & Tirado, 2011)", "apa7")[0][:2],
                         ("Deyà Tortella & Tirado", "2011"))

    def test_case_narrative(self):
        self.assertEqual(c.extract_author_year_citations("Gössling et al. (2012)", "apa7")[0][:2],
                         ("Gössling", "2012"))

    def test_case_paskova(self):
        self.assertFalse(binding("(Pašková, 2015)", "Pašková, M. (2015). Sample title.", "M. Pašková"))

    def test_case_cole(self):
        self.assertFalse(binding("(Cole, 2015)", "Cole, S. (2015). Sample title.", "S. Cole"))

    def test_case_hyphen(self):
        self.assertEqual(c.author_family_name("Maria Torres-Bagur"), "torres-bagur")
        self.assertTrue(c.citation_author_matches("Torres-Bagur", "Maria Torres-Bagur"))

    def test_wrong_surname(self):
        for short in ["Bagur", "Torres", "Torres Bagur"]:
            self.assertFalse(c.citation_author_matches(short, "Maria Torres-Bagur"))
            self.assertTrue(binding(f"({short}, 2015)", "Torres-Bagur, M. (2015). Sample title.", "Maria Torres-Bagur"))

    def test_bad_reference(self):
        self.assertTrue(binding("(Bagur, 2015)", "Bagur, M. (2015). Sample title.", "Maria Torres-Bagur"))

    def test_multiword(self):
        self.assertFalse(binding("(Deyà Tortella & Tirado, 2015)", "Deyà Tortella, B., & Tirado, D. (2015). Sample title.", "Bartomeu Deyà Tortella"))

    def test_multiword_wrong(self):
        self.assertTrue(binding("(Tortella, 2015)", "Deyà Tortella, B. (2015). Sample title.", "Bartomeu Deyà Tortella"))

    def test_explicit_family(self):
        self.assertTrue(binding("(Tortella, 2015)", "Tortella, B. (2015). Sample title.", "B. Deyà Tortella", first_author_family="Deyà Tortella"))

    def test_inverted(self):
        self.assertFalse(binding("Deyà Tortella and Tirado (2015)", "Deyà Tortella, B., & Tirado, D. (2015). Sample title.", "Deyà Tortella, B."))

    def test_particles(self):
        self.assertFalse(binding("van der Meer (2015)", "van der Meer, T. (2015). Sample title.", "Tom van der Meer"))

    def test_particles_wrong(self):
        self.assertTrue(binding("(Meer, 2015)", "van der Meer, T. (2015). Sample title.", "Tom van der Meer"))

    def test_apostrophe(self):
        self.assertFalse(binding("O’Connor (2015)", "O'Connor, P. (2015). Sample title.", "Patrick O'Connor"))

    def test_unicode_hyphen(self):
        self.assertFalse(binding("(Torres‑Bagur, 2015)", "Torres-Bagur, M. (2015). Sample title.", "Maria Torres-Bagur"))

    def test_accents_nfd(self):
        body = unicodedata.normalize("NFD", "According to Gössling (2015)")
        self.assertFalse(binding(body, "Gössling, S. (2015). Sample title.", "S. Gössling"))

    def test_no_loss_of_accents(self):
        self.assertTrue(binding("(Gossling, 2015)", "Gössling, S. (2015). Sample title.", "S. Gössling"))

    def test_combined(self):
        group = c.extract_author_year_citations("(Cole, 2014; Gössling, 2015; Pašková, 2016)", "apa7")
        self.assertEqual([author for author, _, _ in group], ["Cole", "Gössling", "Pašková"])

    def test_adjacent(self):
        group = c.extract_author_year_citations("Gössling (2015) and Deyà Tortella (2011)", "apa7")
        self.assertEqual([author for author, _, _ in group], ["Gössling", "Deyà Tortella"])

    def test_same_year(self):
        self.assertTrue(binding("(Cole, 2015a)", "Cole, S. (2015b). Sample title.", "S. Cole"))
        self.assertFalse(binding("(Cole, 2015b)", "Cole, S. (2015b). Sample title.", "S. Cole"))

    def test_year_mismatch(self):
        self.assertTrue(binding("(Cole, 2014)", "Cole, S. (2015). Sample title.", "S. Cole"))

    def test_doi_mismatch(self):
        self.assertTrue(binding("(Cole, 2015)", "Cole, S. (2015). Sample title. https://doi.org/10.9999/wrong", "S. Cole", doi="10.9999/right"))

    def test_missing(self):
        self.assertTrue(binding("There are no citations.", "Cole, S. (2015). Sample title.", "S. Cole"))

    def test_unmatched(self):
        self.assertTrue(binding("(Cole, 2015; Gössling, 2015)", "Cole, S. (2015). Sample title.", "S. Cole"))

    def test_institution(self):
        self.assertFalse(binding("(World Health Organization [WHO], 2015). Later (WHO, 2015).",
                                 "World Health Organization. (2015). Sample title.", "World Health Organization"))

    def test_chicago(self):
        self.assertFalse(binding("(Gössling 2015, 12)", "Gössling, Stefan. 2015. Sample title.", "Stefan Gössling", "chicago18_author_date"))

    def test_mla(self):
        self.assertFalse(binding("(Torres-Bagur 24)", "Torres-Bagur, M. Sample title. 2015.", "Maria Torres-Bagur", "mla9"))

    def test_mla_unicode(self):
        self.assertIn(("Gössling", "(Gössling)"), c.extract_mla_citations("(Gössling)"))

    def test_lark_keys(self):
        self.assertEqual(lark.citation_keys("(Gössling, 2015)", "apa7"), {"gössling|2015"})

    def test_not_a_citation(self):
        self.assertFalse(c.extract_author_year_citations("The study period (2015) was short.", "apa7"))

    def test_mla_quoted(self):
        self.assertFalse(binding("(Gössling 24)", 'Gössling, Stefan. “Sample title.” Test Journal, 2015.', "Stefan Gössling", "mla9"))

    def test_revision_module(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            original = base/"original.md"
            original.write_text("Cole (2014)", encoding="utf8")
            contract = base/"contract.json"
            contract.write_text('{"preserve":["Cole"],"approved_changes":[]}', encoding="utf8")
            self.assertFalse(c.validate_revision("Cole (2014)", original, contract)[0])
            self.assertTrue(c.validate_revision("Cole (2015)", original, contract)[0])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            shutil.copy(SCRIPTS / "check_draft.py", d)
            names = ["Gössling", "Deyà Tortella", "Pašková", "Cole", "Torres-Bagur"]
            core = [dict(first_author="M. "+name, year=2015, title="Sample title") for name in names]
            (d/"refs.json").write_text(json.dumps({"core_literature": core}), encoding="utf8")
            body = "Gössling et al. (2015) agree (Deyà Tortella & Tirado, 2015; Pašková, 2015; Cole, 2015; Torres-Bagur, 2015)."
            refs = "\n".join(f"{n}, M. (2015). Sample title." for n in names)
            (d/"original.md").write_text(body, encoding="utf8")
            (d/"contract.json").write_text('{"preserve":["Cole"],"approved_changes":[]}', encoding="utf8")

            def run(text, scope):
                (d/"input.md").write_text(text+"\n## References\n"+refs, encoding="utf8")
                (d/"meta.json").write_text(json.dumps(dict(task_scope=scope, needs_citation="yes", min_words=1)), encoding="utf8")
                r = subprocess.run([sys.executable, "check_draft.py", "--input", "input.md", "--meta", "meta.json",
                                    "--verified-refs", "refs.json", "--write-report", "report.json",
                                    "--original", "original.md", "--revision-contract", "contract.json"], cwd=d, capture_output=True)
                report = json.loads((d/"report.json").read_text(encoding="utf8"))
                self.assertEqual(report, json.loads(r.stdout))
                return r.returncode, report
            code, report = run(body, "section")
            self.assertEqual(code, 0, report)
            code, report = run(body.replace("Torres-Bagur", "Bagur"), "section")
            self.assertEqual(code, 1, report)
            self.assertIn("不要反复换文献", report["fix"])
            code, report = run(body, "revise")
            self.assertEqual(code, 1, report)
            self.assertIn("revision_guard", str(report["failures"]))


if __name__ == "__main__":
    unittest.main()
