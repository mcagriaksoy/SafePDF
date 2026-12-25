#!/usr/bin/env python3
"""Tests verifying clean separation between Free open-core SafePDF and optional compiled safepdf_pro."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import pymupdf  # noqa: E402

from SafePDF.ctrl.safe_pdf_controller import SafePDFController  # noqa: E402
from SafePDF.generate_test_keys import DEV_PUBLIC_KEY_B64, generate_license_key  # noqa: E402
from SafePDF.pro_bridge import PRO_UNAVAILABLE_MSG  # noqa: E402


class TestProBridgeSeparation(unittest.TestCase):
    """Ensure Free core runs cleanly without safepdf_pro and delegates cleanly when present."""

    def test_pro_operations_return_clean_message_when_safepdf_pro_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src_pdf = os.path.join(tmpdir, "sample.pdf")
            out_pdf = os.path.join(tmpdir, "out.pdf")
            doc = pymupdf.open()
            p = doc.new_page()
            p.insert_text((50, 50), "Free Core Test")
            doc.save(src_pdf)
            doc.close()

            with (
                patch("SafePDF.pro_bridge.is_pro_package_installed", return_value=False),
                patch("SafePDF.pro_bridge.load_pro_module", return_value=None),
                patch("SafePDF.ops.pdf_operations.load_pro_module", return_value=None),
                patch("SafePDF.ops.pdf_compress.load_pro_module", return_value=None),
                patch("SafePDF.ctrl.safe_pdf_controller.is_pro_package_installed", return_value=False),
                patch("SafePDF.ctrl.safe_pdf_controller.load_pro_module", return_value=None),
                patch("SafePDF.licensing.license_manager.EMBEDDED_PUBLIC_KEY_B64", DEV_PUBLIC_KEY_B64),
            ):
                ctrl = SafePDFController()
                key = generate_license_key(tier="pro_lifetime")
                ok_act, _ = ctrl.activate_pro_features(key)
                self.assertTrue(ok_act)

                # Free medium compression still works even without safepdf_pro
                ok_free, _ = ctrl.pdf_ops.compress_pdf(src_pdf, out_pdf, quality="medium")
                self.assertTrue(ok_free)
                self.assertTrue(Path(out_pdf).is_file())

                # Pro-only operations fail gracefully with PRO_UNAVAILABLE_MSG
                ok_ultra, msg_ultra = ctrl.pdf_ops.compress_pdf(src_pdf, out_pdf, quality="ultra")
                self.assertFalse(ok_ultra)
                self.assertEqual(msg_ultra, PRO_UNAVAILABLE_MSG)

                ok_enc, msg_enc = ctrl.pdf_ops.encrypt_pdf(src_pdf, out_pdf, "secret")
                self.assertFalse(ok_enc)
                self.assertEqual(msg_enc, PRO_UNAVAILABLE_MSG)

                ok_wm, msg_wm = ctrl.pdf_ops.watermark_pdf(src_pdf, out_pdf, "CONFIDENTIAL")
                self.assertFalse(ok_wm)
                self.assertEqual(msg_wm, PRO_UNAVAILABLE_MSG)

                ok_red, msg_red = ctrl.pdf_ops.redact_pdf(src_pdf, out_pdf, "Free")
                self.assertFalse(ok_red)
                self.assertEqual(msg_red, PRO_UNAVAILABLE_MSG)

                ok_wf, msg_wf = ctrl.start_watch_folder(tmpdir)
                self.assertFalse(ok_wf)
                self.assertEqual(msg_wf, PRO_UNAVAILABLE_MSG)

    def test_diffanydoc_executable_lookup(self):
        from SafePDF.ui.safe_pdf_ui import SafePDFUI

        with patch("shutil.which", return_value="/usr/local/bin/diffanydoc"):
            self.assertEqual(SafePDFUI._find_diffanydoc_executable(), "/usr/local/bin/diffanydoc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
