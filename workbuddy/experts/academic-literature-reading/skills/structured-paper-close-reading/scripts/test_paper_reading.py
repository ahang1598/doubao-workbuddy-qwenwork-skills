import json
import tempfile
import unittest
from pathlib import Path

import paper_reading as pr


class PaperReadingTests(unittest.TestCase):
    def test_reference_classification(self):
        self.assertEqual(pr.guess_input_kind("10.1234/example"), "doi")
        self.assertEqual(pr.guess_input_kind("2401.00001"), "arxiv")
        self.assertEqual(pr.guess_input_kind("https://example.org/paper.pdf"), "url")

    def test_resolve_arxiv_and_doi(self):
        arxiv_url, arxiv_kind = pr.resolve_reference("arxiv:2401.00001v2")
        doi_url, doi_kind = pr.resolve_reference("doi:10.1234/example")
        self.assertEqual(arxiv_kind, "arxiv")
        self.assertEqual(arxiv_url, "https://arxiv.org/pdf/2401.00001v2.pdf")
        self.assertEqual(doi_kind, "doi")
        self.assertEqual(doi_url, "https://doi.org/10.1234/example")

    def test_local_text_material_has_sections_and_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "paper.txt"
            path.write_text(
                "A Study of Methods\n\nAbstract\nWe propose a method.\n\nMethods\n"
                "The sample contains 20 observations.\n\nResults\nThe method improves accuracy.\n",
                encoding="utf-8",
            )
            material = pr.extract_material(str(path), 5, 10000, 10000)
        self.assertTrue(material["fulltext_available"])
        self.assertEqual(material["analysis_scope"], "full_text")
        self.assertIn("Methods", material["sections"])
        self.assertTrue(material["evidence_candidates"])

    def test_title_only_input_is_not_claimed_as_fulltext(self):
        material = pr.extract_material("A paper about scientific discovery", 5, 10000, 10000)
        self.assertFalse(material["fulltext_available"])
        self.assertEqual(material["analysis_scope"], "metadata_only")

    def test_pdf_uses_library_extraction_when_available(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF is not installed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "paper.pdf"
            document = fitz.open()
            page = document.new_page()
            page.insert_text((72, 72), "Methods\nA library extraction check.")
            document.save(path)
            document.close()
            material = pr.extract_material(str(path), 5, 0, 0)
        self.assertEqual(material["extraction_method"], "pymupdf")
        self.assertEqual(material["pages"], 1)
        self.assertIn("library extraction check", material["text"])

    def test_cli_json_is_serializable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "paper.md"
            path.write_text("# Title\n\nConclusion\nThe result is uncertain.\n", encoding="utf-8")
            material = pr.extract_material(str(path), 5, 10000, 10000)
            json.dumps(material, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
