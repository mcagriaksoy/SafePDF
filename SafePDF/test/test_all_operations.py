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
from SafePDF.pro_bridge import is_pro_package_installed  # noqa: E402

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

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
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

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
    def test_19_pro_watermark_adds_text_overlay(self):
        out = self._run_op(
            "watermark",
            SAMPLE_PDF,
            settings={"watermark_text": "INTERNAL-SAMPLE", "watermark_opacity": 0.3},
            activate_pro=True,
        )
        with pymupdf.open(out) as doc:
            self.assertIn("INTERNAL-SAMPLE", doc[0].get_text())

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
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

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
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

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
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

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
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

    def test_26_headless_cli_compress_and_error_handling(self):
        import subprocess

        out_pdf = str(Path(self.work_dir) / "cli_compressed.pdf")
        env = os.environ.copy()
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "SafePDF.safe_pdf_app",
                "--cli",
                "--file",
                str(SAMPLE_PDF),
                "--operation",
                "compress",
                "--quality",
                "low",
                "--output",
                out_pdf,
            ],
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr} stdout={proc.stdout}")
        self.assertIn("[OK]", proc.stdout)
        self.assertTrue(os.path.isfile(out_pdf))
        with pymupdf.open(out_pdf) as doc:
            self.assertEqual(len(doc), 3)

        bad_proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "SafePDF.safe_pdf_app",
                "--cli",
                "--file",
                str(SAMPLE_PDF),
            ],
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(bad_proc.returncode, 0)
        self.assertIn("[ERROR]", bad_proc.stderr)

    def test_27_pdf_operations_lazy_loads_heavy_dependencies(self):
        import subprocess

        check_code = (
            "import sys; "
            "from SafePDF.ops.pdf_operations import PDFOperations; "
            "ops = PDFOperations(); "
            "heavy = [m for m in ('PyPDF2', 'PIL', 'fitz', 'docx', 'openpyxl', 'pptx', 'pypdfium2', 'tkinter') if m in sys.modules]; "
            "assert not heavy, f'Eagerly loaded heavy modules: {heavy}'; "
            "assert ops._compressor is None and ops._word_converter is None "
            "and ops._excel_converter is None and ops._pptx_converter is None and ops._word2pdf_converter is None"
        )
        proc = subprocess.run(
            [sys.executable, "-c", check_code],
            cwd=repo_root,
            env=os.environ.copy(),
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr} stdout={proc.stdout}")

    def test_28_pdf_to_excel_extracts_tables_and_text(self):
        import openpyxl

        # Create a small PDF with an explicit bordered grid table to verify table extraction
        table_pdf = str(Path(self.work_dir) / "table_sample.pdf")
        doc = pymupdf.open()
        page = doc.new_page(width=500, height=400)
        shape = page.new_shape()
        cols = [50, 180, 310, 440]
        rows = [50, 80, 110, 140]
        for x in cols:
            shape.draw_line((x, rows[0]), (x, rows[-1]))
        for y in rows:
            shape.draw_line((cols[0], y), (cols[-1], y))
        shape.finish(width=1)
        shape.commit()
        grid = [
            ["Item", "Qty", "Status"],
            ["Alpha", "10", "OK"],
            ["Beta", "25", "Done"],
        ]
        for r_idx, row in enumerate(grid):
            for c_idx, val in enumerate(row):
                page.insert_text((cols[c_idx] + 8, rows[r_idx] + 20), val)
        doc.save(table_pdf)
        doc.close()

        out_xlsx = self._run_op("to_excel", table_pdf)
        self.assertTrue(out_xlsx.endswith(".xlsx"))
        self.assertTrue(os.path.isfile(out_xlsx))

        wb = openpyxl.load_workbook(out_xlsx)
        self.assertGreaterEqual(len(wb.sheetnames), 1)
        ws = wb[wb.sheetnames[0]]
        values = [[ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)] for r in range(1, ws.max_row + 1)]
        flat_text = " ".join(str(cell) for row in values for cell in row if cell)
        self.assertIn("Alpha", flat_text)
        self.assertIn("Beta", flat_text)

    def test_29_pdf_to_powerpoint_creates_slides_with_notes(self):
        from pptx import Presentation

        out_pptx = self._run_op("to_powerpoint", SAMPLE_PDF, settings={"dpi": 120})
        self.assertTrue(out_pptx.endswith(".pptx"))
        self.assertTrue(os.path.isfile(out_pptx))

        prs = Presentation(out_pptx)
        self.assertEqual(len(prs.slides), 3)
        notes = "\n".join(slide.notes_slide.notes_text_frame.text for slide in prs.slides)
        self.assertIn("SafePDF", notes)

    def test_30_word_to_pdf_and_docx_compatibility(self):
        src_docx = str(Path(self.work_dir) / "sample_brief.docx")
        docx_file = Document()
        docx_file.add_heading("SafePDF Offline Report", level=1)
        p = docx_file.add_paragraph("Generated locally with ")
        r = p.add_run("zero cloud uploads")
        r.bold = True
        tbl = docx_file.add_table(rows=2, cols=2)
        tbl.cell(0, 0).text = "Metric"
        tbl.cell(0, 1).text = "Value"
        tbl.cell(1, 0).text = "Privacy"
        tbl.cell(1, 1).text = "100% Local"
        docx_file.save(src_docx)

        # Compatibility matrix for .docx files
        self.assertTrue(self.ctrl.is_operation_compatible("word_to_pdf", [src_docx]))
        self.assertTrue(self.ctrl.is_operation_compatible("watch_folder", [src_docx]))
        self.assertFalse(self.ctrl.is_operation_compatible("compress", [src_docx]))
        self.assertFalse(self.ctrl.is_operation_compatible("word_to_pdf", [str(SAMPLE_PDF)]))

        out_pdf = self._run_op("word_to_pdf", src_docx)
        self.assertTrue(out_pdf.endswith(".pdf"))
        self.assertTrue(os.path.isfile(out_pdf))

        with pymupdf.open(out_pdf) as doc:
            self.assertGreaterEqual(len(doc), 1)
            import unicodedata

            extracted = unicodedata.normalize("NFKC", "\n".join(page.get_text() for page in doc))
            self.assertIn("SafePDF Offline Report", extracted)
            self.assertIn("zero cloud uploads", extracted)
            self.assertIn("100% Local", extracted)

    def test_31_file_type_switch_and_legacy_doc_error(self):
        # Start with PDF + PDF-only operation
        ok, _ = self.ctrl.select_file(str(SAMPLE_PDF))
        self.assertTrue(ok)
        self.assertTrue(self.ctrl.select_operation("compress"))

        # Unknown extension still rejected cleanly while preserving prior valid selection
        bad_file = Path(self.work_dir) / "notes.xyz"
        bad_file.write_text("unsupported", encoding="utf-8")
        ok_bad, bad_msg = self.ctrl.select_file(str(bad_file), allow_type_switch=True)
        self.assertFalse(ok_bad)
        self.assertIn("notes.xyz", bad_msg)
        self.assertEqual(self.ctrl.selected_file, str(SAMPLE_PDF))

        # Switching to an image with allow_type_switch clears stale PDF operation
        ok_img, _ = self.ctrl.select_file(str(SAMPLE_JPG), allow_type_switch=True)
        self.assertTrue(ok_img)
        self.assertIsNone(self.ctrl.selected_operation)
        self.assertEqual(self.ctrl.selected_file, str(SAMPLE_JPG))

    def test_32_legacy_doc_conversion_pure_python_and_type_switch(self):
        import shutil
        import subprocess

        # Part A: RTF-formatted .doc works offline everywhere with zero external binaries
        rtf_doc = Path(self.work_dir) / "legacy_rtf.doc"
        rtf_doc.write_text(r"{\rtf1\ansi SafePDF Legacy RTF DOC\par Zero cloud uploads.\par}", encoding="cp1252")

        ok_pdf, _ = self.ctrl.select_file(str(SAMPLE_PDF))
        self.assertTrue(ok_pdf)
        self.assertTrue(self.ctrl.select_operation("compress"))

        ok_rtf, rtf_msg = self.ctrl.select_file(str(rtf_doc), allow_type_switch=True)
        self.assertTrue(ok_rtf, rtf_msg)
        self.assertIsNone(self.ctrl.selected_operation)
        self.assertTrue(self.ctrl.is_operation_compatible("word_to_pdf", [str(rtf_doc)]))

        out_rtf_pdf = self._run_op("word_to_pdf", rtf_doc)
        self.assertTrue(os.path.isfile(out_rtf_pdf))
        with pymupdf.open(out_rtf_pdf) as pdf_doc:
            self.assertIn("SafePDF Legacy RTF DOC", "\n".join(p.get_text() for p in pdf_doc))

        # Part B: Genuine Word 97-2003 OLE2 binary .doc via pure-Python piece-table extractor
        libreoffice_bin = shutil.which("libreoffice") or shutil.which("soffice")
        if not libreoffice_bin:
            return

        src_docx = Path(self.work_dir) / "fixture.docx"
        d = Document()
        d.add_heading("Legacy Binary DOC Title", level=1)
        d.add_paragraph("Offline binary DOC conversion with SafePDF.")
        tbl = d.add_table(rows=2, cols=2)
        tbl.cell(0, 0).text = "Key"
        tbl.cell(0, 1).text = "Value"
        tbl.cell(1, 0).text = "Engine"
        tbl.cell(1, 1).text = "LocalOLE2"
        d.save(str(src_docx))

        subprocess.run(
            [libreoffice_bin, "--headless", "--convert-to", "doc", str(src_docx), "--outdir", self.work_dir],
            check=True,
            capture_output=True,
        )
        legacy_doc = Path(self.work_dir) / "fixture.doc"
        self.assertTrue(legacy_doc.is_file())

        ok_doc, doc_msg = self.ctrl.select_file(str(legacy_doc), allow_type_switch=True)
        self.assertTrue(ok_doc, doc_msg)

        # Force pure-Python OLE2 CFBF fallback path (even when LibreOffice is absent)
        with patch.object(self.ctrl.pdf_ops.word2pdf_converter, "_find_soffice", return_value=None):
            out_pdf = self._run_op("word_to_pdf", legacy_doc)
        self.assertTrue(os.path.isfile(out_pdf))
        with pymupdf.open(out_pdf) as pdf_doc:
            extracted = "\n".join(page.get_text() for page in pdf_doc)
            self.assertIn("Legacy Binary DOC Title", extracted)
            self.assertIn("LocalOLE2", extracted)

    def test_33_image_heavy_pdf_compression_reduces_size_dramatically(self):
        import io

        # Create a PDF containing a large noisy high-res uncompressed PNG image + crisp vector text
        big_pdf = Path(self.work_dir) / "heavy_scan.pdf"
        raw_img = Image.effect_noise((1600, 1600), 64).convert("RGB")
        png_buf = io.BytesIO()
        raw_img.save(png_buf, format="PNG")
        raw_img.close()

        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 60), "Vector Header Kept Crisp")
        page.insert_image(pymupdf.Rect(50, 90, 545, 780), stream=png_buf.getvalue())
        doc.save(str(big_pdf))
        doc.close()

        out_pdf = self._run_op("compress", big_pdf, settings={"quality": "medium"})
        self.assertTrue(os.path.isfile(out_pdf))
        orig_sz = big_pdf.stat().st_size
        comp_sz = Path(out_pdf).stat().st_size
        self.assertLess(comp_sz, orig_sz * 0.5, f"Expected >50% shrink, got {orig_sz} -> {comp_sz}")

        # Verify updates.check_for_updates always includes release_url even when no asset matches
        from SafePDF.ops.updates import SafePDFUpdates
        from types import SimpleNamespace

        upd = SafePDFUpdates()
        upd.current_version = "1.0.0"
        fake_release = SimpleNamespace(
            tag_name="v1.2.6",
            body="Bug fixes",
            html_url="https://github.com/mcagriaksoy/SafePDF/releases/tag/v1.2.6",
            assets=[],
        )
        upd.repo = SimpleNamespace(get_latest_release=lambda: fake_release)
        info = upd.check_for_updates()
        self.assertTrue(info["available"])
        self.assertEqual(info["release_url"], "https://github.com/mcagriaksoy/SafePDF/releases/tag/v1.2.6")

    def test_34_compress_grayscale_and_preserve_text(self):
        import io

        color_pdf = Path(self.work_dir) / "color_with_text.pdf"
        color_img = Image.effect_noise((600, 600), 50).convert("RGB")
        # Tint strongly red so RGB vs L channels are clearly distinguishable
        r, g, b = color_img.split()
        tinted = Image.merge("RGB", (r.point(lambda p: min(255, p + 120)), g.point(lambda p: p // 4), b.point(lambda p: p // 4)))
        buf = io.BytesIO()
        tinted.save(buf, format="PNG")
        tinted.close()

        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 60), "Selectable Text Must Stay")
        page.insert_image(pymupdf.Rect(50, 100, 500, 550), stream=buf.getvalue())
        doc.save(str(color_pdf))
        doc.close()

        out_pdf = self._run_op(
            "compress",
            color_pdf,
            settings={"quality": "low", "grayscale": True, "preserve_text": True},
        )
        self.assertTrue(os.path.isfile(out_pdf))
        with pymupdf.open(out_pdf) as out_doc:
            extracted = out_doc[0].get_text()
            self.assertIn("Selectable Text Must Stay", extracted)
            imgs = out_doc[0].get_images(full=True)
            self.assertGreaterEqual(len(imgs), 1)
            xref = imgs[0][0]
            pix = pymupdf.Pixmap(out_doc, xref)
            self.assertLessEqual(pix.n - (1 if pix.alpha else 0), 1, f"Expected grayscale image, got n={pix.n}")
            pix = None

    def test_35_jpg_to_pdf_exif_a4_margins_and_quality(self):
        # Build a 400x200 landscape JPEG tagged with EXIF Orientation=6 (Rotate 90 CW -> 200x400 portrait)
        exif_jpg = Path(self.work_dir) / "rotated_photo.jpg"
        raw = Image.effect_noise((400, 200), 40).convert("RGB")
        exif = raw.getexif()
        exif[0x0112] = 6
        raw.save(str(exif_jpg), format="JPEG", exif=exif, quality=95)
        raw.close()

        # Auto A4 + standard margins + medium quality -> upright portrait A4 (595x842 pt)
        out_a4 = self._run_op(
            "jpg_to_pdf",
            exif_jpg,
            settings={"jpg_page_size": "auto_a4", "jpg_margin": "standard", "jpg_quality": "medium"},
        )
        self.assertTrue(os.path.isfile(out_a4))
        with pymupdf.open(out_a4) as pdf_a4:
            rect = pdf_a4[0].rect
            self.assertAlmostEqual(rect.width, 595.0, delta=1.0)
            self.assertAlmostEqual(rect.height, 842.0, delta=1.0)

        # Original size with EXIF transpose -> portrait ~200x400, and low quality smaller than high quality
        out_low = self._run_op(
            "jpg_to_pdf",
            exif_jpg,
            settings={"jpg_page_size": "original", "jpg_margin": "none", "jpg_quality": "low"},
        )
        out_orig = self._run_op(
            "jpg_to_pdf",
            exif_jpg,
            settings={"jpg_page_size": "original", "jpg_margin": "none", "jpg_quality": "original"},
        )
        with pymupdf.open(out_orig) as pdf_orig:
            rect = pdf_orig[0].rect
            self.assertGreater(rect.height, rect.width, f"Expected EXIF-transposed portrait page, got {rect}")
        self.assertLessEqual(Path(out_low).stat().st_size, Path(out_orig).stat().st_size)

    def test_36_remove_blank_pages_removes_empty_and_preserves_content(self):
        import io

        mixed_pdf = Path(self.work_dir) / "mixed_blanks.pdf"
        # Build a 4-page PDF:
        # page 0: real text
        # page 1: purely blank digital page
        # page 2: white scanned image page (near-blank duplex back sheet)
        # page 3: real text
        doc = pymupdf.open()
        p0 = doc.new_page(width=595, height=842)
        p0.insert_text((60, 80), "KEEP_PAGE_ONE")
        doc.new_page(width=595, height=842)  # pure blank
        white_img = Image.new("RGB", (400, 560), (253, 253, 253))
        img_buf = io.BytesIO()
        white_img.save(img_buf, format="PNG")
        white_img.close()
        p2 = doc.new_page(width=595, height=842)
        p2.insert_image(pymupdf.Rect(0, 0, 595, 842), stream=img_buf.getvalue())
        p3 = doc.new_page(width=595, height=842)
        p3.insert_text((60, 80), "KEEP_PAGE_FOUR")
        doc.save(str(mixed_pdf))
        doc.close()

        out_pdf = self._run_op(
            "remove_blank_pages",
            mixed_pdf,
            settings={"blank_sensitivity": "standard"},
        )
        self.assertTrue(os.path.isfile(out_pdf))
        with pymupdf.open(out_pdf) as cleaned:
            self.assertEqual(len(cleaned), 2)
            self.assertIn("KEEP_PAGE_ONE", cleaned[0].get_text())
            self.assertIn("KEEP_PAGE_FOUR", cleaned[1].get_text())

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
    def test_37_pro_smart_redact_scanner_and_metadata_wipe(self):
        pii_pdf = Path(self.work_dir) / "invoice_pii.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 60), "Public Invoice Header")
        page.insert_text((50, 90), "IBAN: DE89370400440532013000")
        page.insert_text((50, 115), "Invalid IBAN: DE00000000000000000000")
        page.insert_text((50, 140), "Email: billing@example-client.de")
        page.insert_text((50, 165), "Phone: +49 170 1234567")
        page.insert_text((50, 190), "VAT: DE123456789")
        page.add_text_annot((100, 220), "Secret comment")
        doc.set_metadata({"author": "Internal Finance", "title": "Confidential Invoice"})
        doc.save(str(pii_pdf))
        doc.close()

        ok, msg, items = self.ctrl.pdf_ops.scan_sensitive_data(str(pii_pdf))
        self.assertTrue(ok, msg)
        found_pairs = {(it["category"], it["value"]) for it in items}
        self.assertIn(("IBAN", "DE89370400440532013000"), found_pairs)
        self.assertIn(("Email", "billing@example-client.de"), found_pairs)
        self.assertIn(("Phone", "+49 170 1234567"), found_pairs)
        self.assertIn(("VAT ID", "DE123456789"), found_pairs)
        # Checksum-invalid IBAN must not be flagged
        self.assertNotIn(("IBAN", "DE00000000000000000000"), found_pairs)

        terms_csv = ", ".join(it["value"] for it in items)
        out_pdf = self._run_op(
            "redact",
            pii_pdf,
            settings={"redact_terms": terms_csv, "redact_sanitize": True},
            activate_pro=True,
        )
        self.assertTrue(os.path.isfile(out_pdf))
        with pymupdf.open(out_pdf) as red_doc:
            body = red_doc[0].get_text()
            self.assertIn("Public Invoice Header", body)
            self.assertNotIn("DE89370400440532013000", body)
            self.assertNotIn("billing@example-client.de", body)
            self.assertNotIn("DE123456789", body)
            self.assertEqual(red_doc.metadata.get("author", ""), "")
            self.assertEqual(list(red_doc[0].annots() or []), [])

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
    def test_38_pro_visual_redact_regions_blur_pixelate_and_white_styles(self):
        vis_pdf = Path(self.work_dir) / "visual_redact.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 80), "KEEP_TOP_LINE")
        page.insert_text((50, 140), "SENSITIVE_AREA_SECRET")
        page.insert_text((50, 200), "MOSAIC_SECRET_BLOCK")
        doc.save(str(vis_pdf))
        doc.close()

        # Locate exact rect of SENSITIVE_AREA_SECRET and verify coordinate-based BLUR redaction
        with pymupdf.open(str(vis_pdf)) as src_doc:
            rects_blur = src_doc[0].search_for("SENSITIVE_AREA_SECRET")
            rects_mosaic = src_doc[0].search_for("MOSAIC_SECRET_BLOCK")
        self.assertTrue(rects_blur)
        self.assertTrue(rects_mosaic)
        r_blur = rects_blur[0]
        r_mosaic = rects_mosaic[0]

        out_blur = self._run_op(
            "redact",
            vis_pdf,
            settings={
                "redact_terms": "",
                "redact_regions": [{"page": 0, "rect": [r_blur.x0, r_blur.y0, r_blur.x1, r_blur.y1]}],
                "redact_style": "blur",
                "redact_sanitize": True,
            },
            activate_pro=True,
        )
        with pymupdf.open(out_blur) as bdoc:
            txt_blur = bdoc[0].get_text()
            self.assertIn("KEEP_TOP_LINE", txt_blur)
            self.assertNotIn("SENSITIVE_AREA_SECRET", txt_blur)
            self.assertIn("MOSAIC_SECRET_BLOCK", txt_blur)
            self.assertGreaterEqual(len(bdoc[0].get_images()), 1)

        out_pixel = self._run_op(
            "redact",
            vis_pdf,
            settings={
                "redact_terms": "",
                "redact_regions": [{"page": 0, "rect": [r_mosaic.x0, r_mosaic.y0, r_mosaic.x1, r_mosaic.y1]}],
                "redact_style": "pixelate",
                "redact_sanitize": False,
            },
            activate_pro=True,
        )
        with pymupdf.open(out_pixel) as pdoc:
            txt_pix = pdoc[0].get_text()
            self.assertIn("SENSITIVE_AREA_SECRET", txt_pix)
            self.assertNotIn("MOSAIC_SECRET_BLOCK", txt_pix)
            self.assertGreaterEqual(len(pdoc[0].get_images()), 1)

        out_white = self._run_op(
            "redact",
            vis_pdf,
            settings={
                "redact_terms": "KEEP_TOP_LINE",
                "redact_regions": [],
                "redact_style": "white",
                "redact_label": "HIDDEN",
                "redact_sanitize": False,
            },
            activate_pro=True,
        )
        with pymupdf.open(out_white) as wdoc:
            txt_white = wdoc[0].get_text()
            self.assertNotIn("KEEP_TOP_LINE", txt_white)
            self.assertIn("HIDDEN", txt_white)


if __name__ == "__main__":
    unittest.main(verbosity=2)
