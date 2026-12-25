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

if not os.environ.get("SAFEPDF_CONFIG_DIR"):
    _BRIDGE_HOME = tempfile.mkdtemp(prefix="safepdf_bridge_home_")
    os.environ["USERPROFILE"] = _BRIDGE_HOME
    os.environ["HOME"] = _BRIDGE_HOME
    os.environ["SAFEPDF_CONFIG_DIR"] = os.path.join(_BRIDGE_HOME, ".safepdf")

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

                ok_scan, msg_scan, scan_items = ctrl.pdf_ops.scan_sensitive_data(src_pdf)
                self.assertFalse(ok_scan)
                self.assertEqual(msg_scan, PRO_UNAVAILABLE_MSG)
                self.assertEqual(scan_items, [])

                ok_wf, msg_wf = ctrl.start_watch_folder(tmpdir)
                self.assertFalse(ok_wf)
                self.assertEqual(msg_wf, PRO_UNAVAILABLE_MSG)

    def test_diffanydoc_executable_lookup(self):
        from SafePDF.ui.safe_pdf_ui import SafePDFUI

        with patch("shutil.which", return_value="/usr/local/bin/diffanydoc"):
            self.assertEqual(SafePDFUI._find_diffanydoc_executable(), "/usr/local/bin/diffanydoc")

    def test_operation_favorites_toggle_and_filter(self):
        import tkinter as tk
        from SafePDF.ui.safe_pdf_ui import SafePDFUI

        if not os.environ.get("DISPLAY"):
            self.skipTest("DISPLAY not available for Tk UI check")

        root = tk.Tk()
        root.geometry("900x650")
        try:
            ctrl = SafePDFController()
            ui = SafePDFUI(root, ctrl)
            ui._ensure_operation_tab_loaded(sync=True)
            ui.notebook.select(2)
            root.update()
            # Real click on star widget toggles favorite without selecting operation
            compress_meta = [m for m in ui.operation_card_meta if m["op_id"] == "compress"][0]
            compress_meta["star_btn"].event_generate("<Button-1>", x=3, y=3)
            root.update()
            self.assertIn("compress", ui.favorite_operations)
            self.assertIsNone(ctrl.selected_operation)

            ui._toggle_favorite_operation("jpg_to_pdf")
            self.assertEqual(ui.favorite_operations, {"compress", "jpg_to_pdf"})
            cfg = ui._load_app_config()
            self.assertEqual(sorted(cfg.get("favorite_operations", [])), ["compress", "jpg_to_pdf"])

            ui._toggle_favorites_only_filter()
            self.assertTrue(ui.op_favorites_only_var.get())
            self.assertEqual(ui._op_search_status_label.cget("text"), "2/28")

            # Reset clean config state
            ui._toggle_favorites_only_filter()
            ui._toggle_favorite_operation("compress")
            ui._toggle_favorite_operation("jpg_to_pdf")
            self.assertEqual(ui._op_search_status_label.cget("text"), "")

            # Verify redact settings UI exposes custom styles & visual region collection
            from SafePDF.ui.operation_settings import OperationSettingsUI

            with tempfile.TemporaryDirectory() as tmpdir:
                sample_pdf = os.path.join(tmpdir, "ui_redact.pdf")
                doc = pymupdf.open()
                p = doc.new_page()
                p.insert_text((50, 50), "Visual Redact UI Sample DE89370400440532013000")
                doc.save(sample_pdf)
                doc.close()

                ctrl.selected_file = sample_pdf
                ctrl.selected_operation = "redact"
                ui.redact_terms_var.set("Visual")
                ui.redact_style_var.set("blur")
                ui.redact_color_var.set("#1e293b")
                ui.redact_regions_holder["pdf_path"] = sample_pdf
                ui.redact_regions_holder["regions"] = [{"page": 0, "rect": [40.0, 40.0, 180.0, 70.0], "label": "Area"}]

                ops_panel = OperationSettingsUI(ui.settings_container, ui.lang_manager, ctrl)
                ops_panel.create_redact_settings(
                    ui.redact_terms_var,
                    sanitize_var=ui.redact_sanitize_var,
                    regions_holder=ui.redact_regions_holder,
                    style_var=ui.redact_style_var,
                    color_var=ui.redact_color_var,
                    label_var=ui.redact_label_var,
                )
                root.update()
                def _walk_widgets(node):
                    out = []
                    for child in node.winfo_children():
                        out.append(child)
                        out.extend(_walk_widgets(child))
                    return out

                # Trigger the PII Scan button directly to exercise checklist rendering too
                scan_btns = [
                    w
                    for w in _walk_widgets(ui.settings_container)
                    if w.winfo_class() == "TButton" and "Scan" in str(w.cget("text"))
                ]
                self.assertTrue(scan_btns, "Expected Scan button in redact settings")
                scan_btns[0].invoke()
                root.update()
                self.assertIn("DE89370400440532013000", ui.redact_terms_var.get())

                ui.collect_operation_settings()
                self.assertEqual(ctrl.operation_settings["redact_style"], "blur")
                self.assertEqual(len(ctrl.operation_settings["redact_regions"]), 1)
                self.assertEqual(ctrl.operation_settings["redact_color"], "#1e293b")

                # Exercise live Visual Redact Editor modal canvas drag + overlay creation
                vis_holder = {"pdf_path": sample_pdf, "regions": []}
                ops_panel._open_visual_redact_editor(
                    sample_pdf,
                    vis_holder,
                    terms_var=ui.redact_terms_var,
                    style_var=ui.redact_style_var,
                    color_var=ui.redact_color_var,
                    label_var=ui.redact_label_var,
                )
                root.update()
                tl = [w for w in _walk_widgets(root) if isinstance(w, tk.Toplevel)][-1]
                tl.update()
                canv = [c for c in _walk_widgets(tl) if isinstance(c, tk.Canvas)][0]
                canv.event_generate("<ButtonPress-1>", x=40, y=40)
                canv.event_generate("<B1-Motion>", x=190, y=90)
                canv.event_generate("<ButtonRelease-1>", x=190, y=90)
                root.update()
                self.assertEqual(len(vis_holder["regions"]), 1)
                tl.destroy()
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
