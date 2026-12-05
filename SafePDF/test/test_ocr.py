#!/usr/bin/env python3
"""Unit tests for SafePDF OCR backend selection (Windows.Media.Ocr + Tesseract fallback)."""

import os
import sys
from pathlib import Path  # noqa: E402
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import pymupdf  # noqa: E402
from PIL import Image  # noqa: E402

import SafePDF.ops.pdf_ocr as pdf_ocr_mod  # noqa: E402
from SafePDF.ops.pdf_ocr import PDFOCRConverter  # noqa: E402


def _make_sample_pdf(path: str) -> None:
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=600)
    page.insert_text((40, 80), "SafePDF OCR Test")
    doc.save(path)
    doc.close()


class TestPDFOCR(unittest.TestCase):
    def test_prepare_winrt_image_scales_down_above_max_dimension(self):
        large = Image.new("RGB", (3000, 4000), "white")
        prepared = PDFOCRConverter._prepare_winrt_image(large, max_dim=2600)
        self.assertEqual(prepared.mode, "RGBA")
        self.assertLessEqual(max(prepared.width, prepared.height), 2600)
        self.assertEqual(prepared.height, 2600)
        self.assertEqual(prepared.width, 1950)

    def test_winrt_ocr_backend_used_without_tesseract(self):
        fake_engine = MagicMock()

        async def _fake_recognize(_bitmap):
            line1 = types.SimpleNamespace(text="Invoice #2026")
            line2 = types.SimpleNamespace(text="Total: EUR 14.00")
            return types.SimpleNamespace(lines=[line1, line2], text="")

        fake_engine.recognize_async = _fake_recognize

        class FakeOcrEngineCls:
            max_image_dimension = 2600
            available_recognizer_languages = []

            @staticmethod
            def is_language_supported(_lang):
                return True

            @staticmethod
            def try_create_from_language(_lang):
                return fake_engine

            @staticmethod
            def try_create_from_user_profile_languages():
                return fake_engine

        fake_writer = MagicMock()
        fake_writer.detach_buffer.return_value = b"buf"

        with (
            patch.object(pdf_ocr_mod, "WinRTOcrEngine", FakeOcrEngineCls),
            patch.object(pdf_ocr_mod, "WinRTGlobalizationLanguage", side_effect=lambda t: t),
            patch.object(pdf_ocr_mod, "WinRTDataWriter", return_value=fake_writer),
            patch.object(pdf_ocr_mod, "SoftwareBitmap", return_value=MagicMock()),
            patch.object(pdf_ocr_mod, "BitmapPixelFormat", types.SimpleNamespace(RGBA8="rgba8")),
            patch.object(pdf_ocr_mod, "pytesseract", None),
        ):
            with tempfile.TemporaryDirectory() as tmpdir:
                pdf_path = os.path.join(tmpdir, "scan.pdf")
                txt_path = os.path.join(tmpdir, "out.txt")
                docx_path = os.path.join(tmpdir, "out.docx")
                _make_sample_pdf(pdf_path)

                conv = PDFOCRConverter()
                ok_txt, msg_txt = conv.pdf_ocr_to_txt(pdf_path, txt_path, dpi=150)
                self.assertTrue(ok_txt, msg_txt)
                content = Path(txt_path).read_text(encoding="utf-8")
                self.assertIn("Invoice #2026", content)
                self.assertIn("Total: EUR 14.00", content)

                ok_docx, msg_docx = conv.pdf_ocr_to_docx(pdf_path, docx_path, dpi=150)
                self.assertTrue(ok_docx, msg_docx)
                self.assertTrue(os.path.exists(docx_path))

    def test_tesseract_fallback_when_winrt_unavailable(self):
        fake_pytess = MagicMock()
        fake_pytess.pytesseract = types.SimpleNamespace(tesseract_cmd="tesseract")
        fake_pytess.get_tesseract_version.return_value = "5.4.0"
        fake_pytess.image_to_string.return_value = "Fallback Tesseract Text"

        with (
            patch.object(pdf_ocr_mod, "WinRTOcrEngine", None),
            patch.object(pdf_ocr_mod, "pytesseract", fake_pytess),
        ):
            with tempfile.TemporaryDirectory() as tmpdir:
                pdf_path = os.path.join(tmpdir, "scan.pdf")
                txt_path = os.path.join(tmpdir, "out.txt")
                _make_sample_pdf(pdf_path)

                conv = PDFOCRConverter()
                ok, msg = conv.pdf_ocr_to_txt(pdf_path, txt_path, dpi=150)
                self.assertTrue(ok, msg)
                self.assertEqual(conv._active_backend, "tesseract")
                self.assertIn("Fallback Tesseract Text", Path(txt_path).read_text(encoding="utf-8"))

    def test_missing_both_engines_returns_clear_error(self):
        with (
            patch.object(pdf_ocr_mod, "WinRTOcrEngine", None),
            patch.object(pdf_ocr_mod, "pytesseract", None),
        ):
            with tempfile.TemporaryDirectory() as tmpdir:
                pdf_path = os.path.join(tmpdir, "scan.pdf")
                txt_path = os.path.join(tmpdir, "out.txt")
                _make_sample_pdf(pdf_path)

                conv = PDFOCRConverter()
                ok, msg = conv.pdf_ocr_to_txt(pdf_path, txt_path, dpi=150)
                self.assertFalse(ok)
                self.assertIn("OCR", msg)


if __name__ == "__main__":
    unittest.main()
