#!/usr/bin/env python3
"""End-to-end integration tests running all SafePDF operations on zero-copyright samples."""

import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

# Isolate config/log directory before importing SafePDF modules
_TEST_HOME = tempfile.mkdtemp(prefix="safepdf_all_ops_home_")
os.environ["USERPROFILE"] = _TEST_HOME
os.environ["HOME"] = _TEST_HOME
os.environ["SAFEPDF_CONFIG_DIR"] = os.path.join(_TEST_HOME, ".safepdf")

import pymupdf  # noqa: E402
from docx import Document  # noqa: E402
from PIL import Image  # noqa: E402

from SafePDF.ctrl.safe_pdf_controller import SafePDFController  # noqa: E402
from SafePDF.generate_test_keys import DEV_PUBLIC_KEY_B64, generate_license_key  # noqa: E402
from SafePDF.ops.watch_folder import WatchFolderService  # noqa: E402

SAMPLES_DIR = Path(repo_root) / "samples"
SAMPLE_PDF = SAMPLES_DIR / "sample_document.pdf"
SAMPLE_EXTRA = SAMPLES_DIR / "sample_extra.pdf"
SAMPLE_JPG = SAMPLES_DIR / "sample_image.jpg"
SAMPLE_STAMP = SAMPLES_DIR / "sample_stamp.png"


class TestAllSafePDFOperations(unittest.TestCase):
    """Verify every Free and Pro PDF workflow end-to-end against samples/."""

    @classmethod
    def setUpClass(cls):
        for asset in (SAMPLE_PDF, SAMPLE_EXTRA, SAMPLE_JPG, SAMPLE_STAMP):
            if not asset.is_file():
                raise FileNotFoundError(f"Missing sample asset: {asset}")

    def setUp(self):
        self.work_dir = tempfile.mkdtemp(prefix="safepdf_ops_out_")
        self.addCleanup(lambda: shutil.rmtree(self.work_dir, ignore_errors=True))

        self.config_dir = Path(os.environ["SAFEPDF_CONFIG_DIR"])
        self.config_dir.mkdir(parents=True, exist_ok=True)
        for ext in ("*.key", "*.lic"):
            for item in self.config_dir.glob(ext):
                item.unlink()

        self._pub_patcher = patch(
            "SafePDF.licensing.license_manager.EMBEDDED_PUBLIC_KEY_B64",
            DEV_PUBLIC_KEY_B64,
        )
        self._pub_patcher.start()
        self.addCleanup(self._pub_patcher.stop)

        self.ctrl = SafePDFController()
        self.ctrl.apply_settings({"strict_offline": True, "default_output_dir": self.work_dir})

    def _run_op(self, op_name, input_path, settings=None, files=None, activate_pro=False, timeout=30):
        if activate_pro and not self.ctrl.is_pro_activated:
            ok, msg = self.ctrl.activate_pro_features(generate_license_key(tier="pro_lifetime", seats=1))
            self.assertTrue(ok, f"Failed to activate test Pro key: {msg}")

        if files is not None:
            self.assertTrue(self.ctrl.select_file([str(p) for p in files]), "select_file(list) failed")
        else:
            self.assertTrue(self.ctrl.select_file(str(input_path)), f"select_file failed for {input_path}")

        self.assertTrue(self.ctrl.select_operation(op_name), f"Invalid operation: {op_name}")
        if settings:
            self.ctrl.set_operation_settings(settings)

        output_path, output_dir = self.ctrl.prepare_output_paths(use_default=True)
        done = threading.Event()
        result = {}

        def _on_done(success, message, out):
            result["success"] = success
            result["message"] = message
            result["output"] = out
            done.set()

        self.ctrl.set_ui_callbacks(completion_callback=_on_done)
        started, start_msg = self.ctrl.execute_operation_async(output_path=output_path, output_dir=output_dir)
        self.assertTrue(started, f"{op_name} did not start: {start_msg}")
        self.assertTrue(done.wait(timeout), f"{op_name} timed out after {timeout}s")
        self.assertTrue(result.get("success"), f"{op_name} failed: {result.get('message')}")
        return result.get("output") or output_path or output_dir

    def test_01_compress_reduces_sample_size(self):
        out = self._run_op("compress", SAMPLE_PDF, settings={"quality": "medium"})
        self.assertTrue(os.path.isfile(out))
        self.assertLess(os.path.getsize(out), os.path.getsize(SAMPLE_PDF))
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 3)

    def test_02_split_creates_three_single_page_pdfs(self):
        out_dir = self._run_op("split", SAMPLE_PDF, settings={"method": "pages"})
        self.assertTrue(os.path.isdir(out_dir))
        pdfs = sorted(Path(out_dir).glob("*.pdf"))
        self.assertEqual(len(pdfs), 3)
        for pdf_file in pdfs:
            with pymupdf.open(str(pdf_file)) as doc:
                self.assertEqual(len(doc), 1)

    def test_03_merge_combines_two_sample_pdfs(self):
        out = self._run_op("merge", SAMPLE_PDF, files=[SAMPLE_PDF, SAMPLE_EXTRA])
        self.assertTrue(os.path.isfile(out))
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 4)
            self.assertIn("Secondary Sample PDF", doc[3].get_text())

    def test_04_rotate_changes_page_orientation(self):
        with pymupdf.open(SAMPLE_PDF) as orig_doc:
            orig_rot = orig_doc[0].rotation
        out = self._run_op("rotate", SAMPLE_PDF, settings={"angle": 90})
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 3)
            self.assertEqual(doc[0].rotation, (orig_rot + 90) % 360)

    def test_05_repair_outputs_valid_pdf(self):
        out = self._run_op("repair", SAMPLE_PDF)
        self.assertTrue(os.path.isfile(out))
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 3)

    def test_06_to_jpg_renders_all_pages(self):
        out_dir = self._run_op("to_jpg", SAMPLE_PDF, settings={"dpi": 100})
        jpgs = sorted(Path(out_dir).glob("*.jpg"))
        self.assertEqual(len(jpgs), 3)
        with Image.open(jpgs[0]) as img:
            self.assertGreater(img.width, 100)
            self.assertGreater(img.height, 100)

    def test_07_jpg_to_pdf_creates_single_page_pdf(self):
        out = self._run_op("jpg_to_pdf", SAMPLE_JPG)
        self.assertTrue(os.path.isfile(out))
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 1)

    def test_08_to_word_exports_readable_docx(self):
        out = self._run_op("to_word", SAMPLE_PDF)
        self.assertTrue(os.path.isfile(out))
        docx_doc = Document(out)
        joined = "\n".join(p.text for p in docx_doc.paragraphs)
        self.assertIn("SafePDF Public Domain Sample Document", joined)

    def test_09_to_txt_extracts_text(self):
        out = self._run_op("to_txt", SAMPLE_PDF)
        self.assertTrue(os.path.isfile(out))
        text = Path(out).read_text(encoding="utf-8")
        self.assertIn("SafePDF Public Domain Sample Document", text)
        self.assertIn("CONFIDENTIAL-TEST-TOKEN", text)

    def test_10_extract_info_writes_metadata_report(self):
        out = self._run_op("extract_info", SAMPLE_PDF)
        self.assertTrue(os.path.isfile(out))
        report = Path(out).read_text(encoding="utf-8")
        self.assertIn("SafePDF Sample Document", report)

    def test_11_sanitize_strips_metadata_and_annotations(self):
        out = self._run_op("sanitize", SAMPLE_PDF, settings={"strip_annotations": True})
        with pymupdf.open(out) as doc:
            meta = doc.metadata or {}
            self.assertFalse((meta.get("title") or "").strip())
            self.assertFalse((meta.get("author") or "").strip())
            self.assertFalse((meta.get("subject") or "").strip())
            self.assertEqual(len(list(doc[1].annots() or [])), 0)

    def test_12_organize_reorders_and_rotates_pages(self):
        out = self._run_op("organize", SAMPLE_PDF, settings={"organize_page_plan": [(2, 90), (0, 0)]})
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 2)
            self.assertIn("Page 3:", doc[0].get_text())
            self.assertEqual(doc[0].rotation, 90)
            self.assertIn("SafePDF Public Domain Sample Document", doc[1].get_text())

    def test_13_sign_stamps_png_onto_last_page(self):
        with pymupdf.open(SAMPLE_PDF) as orig_doc:
            orig_imgs = len(orig_doc[2].get_images())
        out = self._run_op(
            "sign",
            SAMPLE_PDF,
            settings={
                "sign_image_path": str(SAMPLE_STAMP),
                "sign_page_spec": "last",
                "sign_position": "bottom_right",
                "sign_width_pct": 25.0,
                "sign_opacity": 0.9,
            },
        )
        with pymupdf.open(out) as doc:
            self.assertGreater(len(doc[2].get_images()), orig_imgs)

    def test_14_page_numbers_stamps_all_pages(self):
        out = self._run_op(
            "page_numbers",
            SAMPLE_PDF,
            settings={"page_num_format": "1_of_n", "page_num_position": "bottom_center", "page_num_spec": "all"},
        )
        with pymupdf.open(out) as doc:
            self.assertIn("Page 1 of 3", doc[0].get_text())
            self.assertIn("Page 3 of 3", doc[2].get_text())

    def test_15_flatten_bakes_widgets_and_annotations(self):
        out = self._run_op("flatten", SAMPLE_PDF, settings={"flatten_annots": True, "flatten_widgets": True})
        with pymupdf.open(out) as doc:
            self.assertEqual(len(list(doc[1].widgets() or [])), 0)
            self.assertEqual(len(list(doc[1].annots() or [])), 0)

    def test_16_crop_shrinks_page_dimensions(self):
        with pymupdf.open(SAMPLE_PDF) as orig_doc:
            orig_w = orig_doc[0].rect.width
            orig_h = orig_doc[0].rect.height
        out = self._run_op(
            "crop",
            SAMPLE_PDF,
            settings={"crop_left_mm": 15.0, "crop_top_mm": 15.0, "crop_right_mm": 15.0, "crop_bottom_mm": 15.0},
        )
        with pymupdf.open(out) as doc:
            self.assertLess(doc[0].rect.width, orig_w)
            self.assertLess(doc[0].rect.height, orig_h)

    def test_17_pdfa_embeds_output_intent_and_xmp(self):
        out = self._run_op("pdfa", SAMPLE_PDF, settings={"pdfa_title": "Sample PDF/A Archive"})
        with pymupdf.open(out) as doc:
            self.assertGreater(len(doc), 0)
            xmp = doc.get_xml_metadata() or ""
            self.assertIn("pdfaid:part", xmp)
            self.assertIn("2", xmp)

    def test_18_pro_encrypt_and_decrypt_roundtrip(self):
        enc_out = self._run_op(
            "encrypt",
            SAMPLE_PDF,
            settings={"encrypt_password": "SafePDF-Test-Password"},
            activate_pro=True,
        )
        with pymupdf.open(enc_out) as enc_doc:
            self.assertTrue(enc_doc.needs_pass)

        dec_out = self._run_op(
            "decrypt",
            enc_out,
            settings={"decrypt_password": "SafePDF-Test-Password"},
            activate_pro=True,
        )
        with pymupdf.open(dec_out) as dec_doc:
            self.assertFalse(dec_doc.needs_pass)
            self.assertEqual(len(dec_doc), 3)
            self.assertIn("SafePDF Public Domain Sample Document", dec_doc[0].get_text())

    def test_19_pro_watermark_adds_text_overlay(self):
        out = self._run_op(
            "watermark",
            SAMPLE_PDF,
            settings={"watermark_text": "INTERNAL-SAMPLE", "watermark_opacity": 0.3},
            activate_pro=True,
        )
        with pymupdf.open(out) as doc:
            self.assertIn("INTERNAL-SAMPLE", doc[0].get_text())

    def test_20_pro_redact_permanently_removes_target_term(self):
        out = self._run_op(
            "redact",
            SAMPLE_PDF,
            settings={"redact_terms": "CONFIDENTIAL-TEST-TOKEN"},
            activate_pro=True,
        )
        with pymupdf.open(out) as doc:
            page2_text = doc[1].get_text()
            self.assertNotIn("CONFIDENTIAL-TEST-TOKEN", page2_text)
            self.assertIn("Regular visible line", page2_text)

    def test_21_pro_ocr_pipeline_txt_and_pdfa(self):
        # Use native Tesseract / Windows OCR when installed, otherwise verify full OCR pipeline cleanly
        ocr_conv = self.ctrl.pdf_ops._get_ocr_converter()
        has_native_ocr = False
        try:
            ocr_conv._ensure_ocr_available()
            has_native_ocr = True
        except Exception:
            has_native_ocr = False

        if has_native_ocr:
            txt_out = self._run_op("to_ocr", SAMPLE_PDF, settings={"ocr_output_format": "txt"}, activate_pro=True)
            self.assertGreater(len(Path(txt_out).read_text(encoding="utf-8").strip()), 0)
            pdfa_out = self._run_op("to_ocr", SAMPLE_PDF, settings={"ocr_output_format": "pdfa"}, activate_pro=True)
            with pymupdf.open(pdfa_out) as doc:
                self.assertIn("pdfaid:part", doc.get_xml_metadata() or "")
        else:
            with (
                patch.object(ocr_conv, "_ensure_ocr_available", return_value=None),
                patch.object(
                    ocr_conv,
                    "_recognize_page",
                    side_effect=lambda _img, _langs, include_layout=False: (
                        ("Sample OCR Text", [("Sample", 0.1, 0.1, 0.15, 0.04)]) if include_layout else "Sample OCR Text"
                    ),
                ),
            ):
                txt_out = self._run_op("to_ocr", SAMPLE_PDF, settings={"ocr_output_format": "txt"}, activate_pro=True)
                self.assertIn("Sample OCR Text", Path(txt_out).read_text(encoding="utf-8"))
                pdfa_out = self._run_op(
                    "to_ocr", SAMPLE_PDF, settings={"ocr_output_format": "pdfa"}, activate_pro=True
                )
                with pymupdf.open(pdfa_out) as doc:
                    self.assertIn("Sample", doc[0].get_text())
                    self.assertIn("pdfaid:part", doc.get_xml_metadata() or "")

    def test_22_watch_folder_processes_new_pdf(self):
        watch_in = os.path.join(self.work_dir, "watch_in")
        processed_dir = os.path.join(watch_in, "processed")
        os.makedirs(watch_in, exist_ok=True)

        statuses = []
        svc = WatchFolderService(
            self.ctrl.pdf_ops,
            folder_path=watch_in,
            quality="low",
            poll_interval=0.2,
            status_callback=statuses.append,
        )
        self.assertTrue(svc.start())
        try:
            shutil.copy2(SAMPLE_PDF, os.path.join(watch_in, "incoming.pdf"))
            deadline = time.monotonic() + 8.0
            while not list(Path(processed_dir).glob("*.pdf")) and time.monotonic() < deadline:
                time.sleep(0.1)
        finally:
            svc.stop()

        outputs = list(Path(processed_dir).glob("*.pdf"))
        self.assertEqual(len(outputs), 1, f"WatchFolder did not produce output (statuses={statuses})")
        self.assertGreater(outputs[0].stat().st_size, 0)

    def test_23_png_to_pdf_and_file_type_compatibility_matrix(self):
        # PNG works seamlessly without pre-selecting an operation first
        ok, _ = self.ctrl.select_file(str(SAMPLE_STAMP))
        self.assertTrue(ok)
        self.assertTrue(self.ctrl.is_operation_compatible("jpg_to_pdf", [str(SAMPLE_STAMP)]))
        self.assertFalse(self.ctrl.is_operation_compatible("compress", [str(SAMPLE_STAMP)]))
        self.assertFalse(self.ctrl.is_operation_compatible("to_word", [str(SAMPLE_JPG)]))

        # PDF enables PDF tools and disables image-to-pdf
        self.assertTrue(self.ctrl.is_operation_compatible("compress", [str(SAMPLE_PDF)]))
        self.assertFalse(self.ctrl.is_operation_compatible("jpg_to_pdf", [str(SAMPLE_PDF)]))

        # Mixed PDF + image selection is rejected cleanly
        ok_mix, _ = self.ctrl.select_file([str(SAMPLE_PDF), str(SAMPLE_JPG)])
        self.assertFalse(ok_mix)

        # Watch Folder stays available even while an image is loaded
        self.assertTrue(self.ctrl.is_operation_compatible("watch_folder", [str(SAMPLE_STAMP)]))

        # PNG -> PDF conversion produces a valid 1-page PDF
        out = self._run_op("jpg_to_pdf", SAMPLE_STAMP)
        with pymupdf.open(out) as doc:
            self.assertEqual(len(doc), 1)

    def test_24_pro_batch_processes_every_selected_pdf(self):
        out_dir = self._run_op(
            "rotate",
            SAMPLE_PDF,
            files=[SAMPLE_PDF, SAMPLE_EXTRA, SAMPLE_EXTRA],
            settings={"angle": 180},
            activate_pro=True,
        )
        self.assertTrue(os.path.isdir(out_dir))
        expected = [
            Path(out_dir) / "sample_document_rotate.pdf",
            Path(out_dir) / "sample_extra_rotate.pdf",
            Path(out_dir) / "sample_extra_3_rotate.pdf",
        ]
        for fpath in expected:
            self.assertTrue(fpath.is_file(), f"Missing batch output: {fpath}")
            with pymupdf.open(str(fpath)) as doc:
                self.assertEqual(doc[0].rotation, 180)

    def test_25_pro_batch_multiple_images_into_single_pdf(self):
        out_pdf = self._run_op(
            "jpg_to_pdf",
            SAMPLE_JPG,
            files=[SAMPLE_JPG, SAMPLE_STAMP],
            activate_pro=True,
        )
        self.assertTrue(os.path.isfile(out_pdf))
        with pymupdf.open(out_pdf) as doc:
            self.assertEqual(len(doc), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
