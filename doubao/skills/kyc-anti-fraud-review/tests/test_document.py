import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('kyc_document', ROOT / 'scripts' / 'check_document.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def docx(path, body='处置建议'):
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>' + body + '</w:t></w:r></w:p></w:body></w:document>')
        # Deliberately stale Word cache: it must never be accepted as rendered pages.
        z.writestr('docProps/app.xml', '<Properties><Pages>1</Pages></Properties>')


class DocumentTests(unittest.TestCase):
    def test_real_container_text_and_missing_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'review.docx'
            docx(p)
            self.assertTrue(mod.inspect_docx(p, ['处置建议'])['ok'])
            out = mod.inspect_docx(p, ['处置建议'], page_limit=6)
            self.assertFalse(out['ok'])
            self.assertIn('page_count_unverified', out['issues'])
            self.assertIsNone(out['pdf_pages'])

    def test_missing_text_empty_and_fake_pdf_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'review.docx'
            docx(p, '')
            out = mod.inspect_docx(p, ['结论'])
            self.assertIn('empty_document', out['issues'])
            self.assertIn('required_text_missing:0', out['issues'])
            p.write_bytes(b'%PDF-fake')
            with self.assertRaises(zipfile.BadZipFile): mod.inspect_docx(p)

    def test_xml_entity_and_illegal_limit_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'review.docx'
            docx(p)
            with self.assertRaises(ValueError): mod.inspect_docx(p, page_limit=0)
            docx(p, '<!DOCTYPE d [<!ENTITY x "x">]><d/>')
            with self.assertRaises(ValueError): mod.inspect_docx(p)

    def test_minimal_zip_is_not_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'fake.docx'
            with zipfile.ZipFile(p, 'w') as z:
                z.writestr('[Content_Types].xml', '<Types/>')
                z.writestr('word/document.xml', '<d>fake</d>')
            with self.assertRaises(ValueError): mod.inspect_docx(p)

    def test_actual_pdf_pages_checked_if_dependency_available(self):
        try:
            from pypdf import PdfWriter
        except ImportError:
            try:
                import pymupdf
            except ImportError:
                self.skipTest('optional PDF libraries unavailable: no rendered-page PASS claimed')
            PdfWriter = None
        with tempfile.TemporaryDirectory() as tmp:
            p, pdf = Path(tmp) / 'review.docx', Path(tmp) / 'review.pdf'
            docx(p)
            if PdfWriter is not None:
                writer = PdfWriter()
                for _ in range(7): writer.add_blank_page(width=595, height=842)
                with pdf.open('wb') as out: writer.write(out)
            else:
                import pymupdf
                with pymupdf.open() as writer:
                    for _ in range(7): writer.new_page(width=595, height=842)
                    writer.save(str(pdf))
            result = mod.inspect_docx(p, page_limit=6, rendered_pdf=pdf)
            self.assertEqual(result['pdf_pages'], 7)
            self.assertIn('page_limit_exceeded', result['issues'])
            self.assertEqual(result['render_pair'], 'caller_must_verify_same_version')
            # This synthetic PDF tests counting, not a real DOCX conversion or layout.


if __name__ == '__main__': unittest.main()
