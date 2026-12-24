#!/usr/bin/env python3
"""Unit tests for Page Numbers, Flatten PDF, Crop Margins, and PDF/A-2b Archive operations."""

import os
import sys
import tempfile
import unittest

repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import pymupdf  # noqa: E402

from SafePDF.ctrl.safe_pdf_controller import SafePDFController  # noqa: E402
from SafePDF.ops.pdf_operations import PDFOperations  # noqa: E402


def _make_multipage_pdf(path: str, pages: int = 3) -> None:
    doc = pymupdf.open()
    for idx in range(pages):
        page = doc.new_page(width=400, height=600)
        page.insert_text((50, 80), f"Sample Content Page {idx + 1}")
    doc.save(path)
    doc.close()


def _make_annotated_pdf(path: str) -> None:
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=600)
    page.insert_text((50, 80), "Document With Markup")
    page.add_text_annot(pymupdf.Point(100, 140), "Reviewer comment")
    widget = pymupdf.Widget()
    widget.field_name = "signer_name"
    widget.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
    widget.rect = pymupdf.Rect(50, 200, 220, 230)
    widget.field_value = "Alice Example"
    page.add_widget(widget)
    doc.save(path)
    doc.close()


class TestNewPDFOperations(unittest.TestCase):
    def setUp(self):
        self.ops = PDFOperations()

    def test_add_page_numbers_styles_and_start_offset(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "input.pdf")
            out = os.path.join(tmpdir, "numbered.pdf")
            _make_multipage_pdf(src, pages=3)

            ok, msg = self.ops.add_page_numbers(
                src,
                out,
                position="bottom_center",
                format_style="1_of_n",
                start_num=5,
                font_size=10,
                page_spec="all",
            )
            self.assertTrue(ok, msg)

            doc = pymupdf.open(out)
            try:
                self.assertEqual(len(doc), 3)
                # start=5 across 3 pages -> total display = 7
                self.assertIn("Page 5 of 7", doc[0].get_text())
                self.assertIn("Page 6 of 7", doc[1].get_text())
                self.assertIn("Page 7 of 7", doc[2].get_text())
            finally:
                doc.close()

    def test_flatten_pdf_bakes_annotations_and_widgets(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "form.pdf")
            out = os.path.join(tmpdir, "flattened.pdf")
            _make_annotated_pdf(src)

            src_doc = pymupdf.open(src)
            self.assertGreater(len(list(src_doc[0].annots())), 0)
            self.assertGreater(len(list(src_doc[0].widgets())), 0)
            src_doc.close()

            ok, msg = self.ops.flatten_pdf(src, out, flatten_annots=True, flatten_widgets=True)
            self.assertTrue(ok, msg)

            flat_doc = pymupdf.open(out)
            try:
                self.assertEqual(len(list(flat_doc[0].annots())), 0)
                self.assertEqual(len(list(flat_doc[0].widgets())), 0)
                self.assertIn("Alice Example", flat_doc[0].get_text())
            finally:
                flat_doc.close()

    def test_crop_pdf_handles_rotated_and_normal_pages(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "rotated.pdf")
            out = os.path.join(tmpdir, "cropped.pdf")
            doc = pymupdf.open()
            p0 = doc.new_page(width=400, height=600)
            p0.set_rotation(90)  # Visual rect becomes 600x400
            doc.save(src)
            doc.close()

            # 10 mm == ~28.346 pt
            ok, msg = self.ops.crop_pdf(src, out, left_mm=10, top_mm=10, right_mm=10, bottom_mm=10)
            self.assertTrue(ok, msg)

            cropped = pymupdf.open(out)
            try:
                rect = cropped[0].rect
                expected_delta = 20.0 * 72.0 / 25.4
                self.assertAlmostEqual(rect.width, 600.0 - expected_delta, places=1)
                self.assertAlmostEqual(rect.height, 400.0 - expected_delta, places=1)
            finally:
                cropped.close()

    def test_convert_to_pdfa_writes_output_intent_xmp_and_flattens(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "form.pdf")
            out = os.path.join(tmpdir, "archival_pdfa.pdf")
            _make_annotated_pdf(src)

            ok, msg = self.ops.convert_to_pdfa(src, out, title="SafePDF Contract Archive")
            self.assertTrue(ok, msg)

            doc = pymupdf.open(out)
            try:
                self.assertEqual(len(list(doc[0].widgets())), 0)
                self.assertEqual(doc.metadata.get("title"), "SafePDF Contract Archive")
                xmp = doc.get_xml_metadata()
                self.assertIn("<pdfaid:part>2</pdfaid:part>", xmp)
                self.assertIn("<pdfaid:conformance>B</pdfaid:conformance>", xmp)
                catalog = doc.xref_object(doc.pdf_catalog())
                self.assertIn("/OutputIntents", catalog)
            finally:
                doc.close()

    def test_controller_routing_and_default_filenames_for_new_operations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "sample.pdf")
            _make_multipage_pdf(src, pages=2)

            ctrl = SafePDFController()
            ctrl.select_file(src)

            expected = {
                "page_numbers": "sample_numbered.pdf",
                "flatten": "sample_flattened.pdf",
                "crop": "sample_cropped.pdf",
                "pdfa": "sample_pdfa.pdf",
            }
            for op, fname in expected.items():
                self.assertTrue(ctrl.select_operation(op), op)
                out_path, out_dir = ctrl.prepare_output_paths(use_default=True)
                self.assertIsNone(out_dir)
                self.assertEqual(os.path.basename(out_path), fname)

            ctrl.select_operation("to_ocr")
            ctrl.set_operation_settings({"ocr_output_format": "pdf"})
            p_pdf, _ = ctrl.prepare_output_paths(use_default=True)
            self.assertEqual(os.path.basename(p_pdf), "sample_ocr.pdf")

            ctrl.set_operation_settings({"ocr_output_format": "pdfa"})
            p_pdfa, _ = ctrl.prepare_output_paths(use_default=True)
            self.assertEqual(os.path.basename(p_pdfa), "sample_ocr_pdfa.pdf")


if __name__ == "__main__":
    unittest.main()
