#!/usr/bin/env python3
"""Unit tests for SafePDF offline Ed25519 licensing, silent activation, CLI, and feature gating."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

# Isolate SafePDF home/config directory BEFORE importing logger/controller
_TEST_TMP = tempfile.mkdtemp(prefix="safepdf_test_home_")
os.environ["USERPROFILE"] = _TEST_TMP
os.environ["HOME"] = _TEST_TMP
os.environ["SAFEPDF_CONFIG_DIR"] = os.path.join(_TEST_TMP, ".safepdf")

from SafePDF.ctrl.safe_pdf_controller import SafePDFController  # noqa: E402
from SafePDF.generate_test_keys import DEV_PUBLIC_KEY_B64, generate_license_key  # noqa: E402
from SafePDF.licensing.license_manager import EMBEDDED_PUBLIC_KEY_B64, LicenseManager  # noqa: E402
from SafePDF.pro_bridge import is_pro_package_installed  # noqa: E402
from SafePDF.safe_pdf_app import handle_cli_activation, parse_args  # noqa: E402


class TestProductionKeySecurity(unittest.TestCase):
    def test_dev_key_rejected_by_production_public_key(self):
        """Production builds must never accept keys signed with the public repo dev key."""
        self.assertNotEqual(EMBEDDED_PUBLIC_KEY_B64, DEV_PUBLIC_KEY_B64)
        prod_lm = LicenseManager()
        for tier in ("pro_annual", "pro_lifetime", "b2b_team", "b2b_enterprise"):
            dev_key = generate_license_key(tier=tier, seats=10, org_name="Forged Corp")
            ok, msg, data = prod_lm.verify_license(dev_key)
            self.assertFalse(ok, f"Dev key for tier={tier} must be rejected by production public key")
            self.assertIn("signature", msg.lower())
            self.assertIsNone(data)


class TestOfflineLicensing(unittest.TestCase):
    def setUp(self):
        self._pub_patcher = patch(
            "SafePDF.licensing.license_manager.EMBEDDED_PUBLIC_KEY_B64",
            DEV_PUBLIC_KEY_B64,
        )
        self._pub_patcher.start()
        self.addCleanup(self._pub_patcher.stop)

        self.config_dir = Path(os.environ["SAFEPDF_CONFIG_DIR"])
        self.config_dir.mkdir(parents=True, exist_ok=True)
        for item in self.config_dir.glob("*.key"):
            item.unlink()
        for item in self.config_dir.glob("*.lic"):
            item.unlink()
        self.lm = LicenseManager()

    def test_pro_lifetime_key_verification(self):
        key = generate_license_key(tier="pro_lifetime", seats=1)
        ok, msg, data = self.lm.verify_license(key)
        self.assertTrue(ok, msg)
        self.assertEqual(data["tier"], "pro_lifetime")
        self.assertTrue(data["is_lifetime"])
        self.assertFalse(data["is_b2b"])
        self.assertIsNone(data["expires_at"])

    def test_b2b_team_key_verification(self):
        key = generate_license_key(tier="b2b_team", seats=15, org_name="Kaya Hukuk Bürosu", days_valid=365)
        ok, msg, data = self.lm.verify_license(key)
        self.assertTrue(ok, msg)
        self.assertEqual(data["tier"], "b2b_team")
        self.assertEqual(data["seats"], 15)
        self.assertEqual(data["org_name"], "Kaya Hukuk Bürosu")
        self.assertTrue(data["is_b2b"])
        self.assertFalse(data["is_lifetime"])

    def test_b2b_enterprise_never_expires(self):
        key = generate_license_key(tier="b2b_enterprise", seats=250, org_name="Global Corp")
        ok, msg, data = self.lm.verify_license(key)
        self.assertTrue(ok, msg)
        self.assertEqual(data["tier"], "b2b_enterprise")
        self.assertTrue(data["is_b2b"])
        self.assertTrue(data["is_lifetime"])

    def test_expired_annual_key_rejected(self):
        key = generate_license_key(tier="pro_annual", seats=1, days_valid=-5)
        ok, msg, data = self.lm.verify_license(key)
        self.assertFalse(ok)
        self.assertIn("expired", msg.lower())
        self.assertIsNotNone(data)

    def test_tampered_key_rejected(self):
        key = generate_license_key(tier="pro_lifetime")
        tampered = key[:-4] + ("AAAA" if not key.endswith("AAAA") else "BBBB")
        ok, _, _ = self.lm.verify_license(tampered)
        self.assertFalse(ok)

    def test_silent_activation_on_startup(self):
        key = generate_license_key(tier="b2b_team", seats=5, org_name="Silent Corp")
        (self.config_dir / "license.key").write_text(key, encoding="utf-8")

        ctrl = SafePDFController()
        self.assertTrue(ctrl.is_pro_activated)
        self.assertTrue(ctrl.is_b2b_license)
        self.assertEqual(ctrl.license_org_name, "Silent Corp")
        self.assertEqual(ctrl.license_seats, 5)

    def test_cli_activate_key(self):
        key = generate_license_key(tier="pro_lifetime")
        args = parse_args(["--activate-key", key])
        self.assertEqual(args.activate_key, key)
        exit_code = handle_cli_activation(key)
        self.assertEqual(exit_code, 0)

        ctrl = SafePDFController()
        self.assertTrue(ctrl.is_pro_activated)
        self.assertTrue(ctrl.is_lifetime_license)
        self.assertIsNone(ctrl.get_pro_remaining_days())

    def test_free_vs_pro_batch_gating(self):
        ctrl = SafePDFController()
        self.assertFalse(ctrl.is_pro_activated)

        # Single file compress is Free
        ctrl.select_operation("compress")
        ctrl.selected_files = ["a.pdf"]
        self.assertFalse(ctrl.is_batch_restricted())

        # 2 files compress is Batch (Pro required)
        ctrl.selected_files = ["a.pdf", "b.pdf"]
        self.assertTrue(ctrl.is_batch_restricted())

        # 2 files merge is Free; 3+ files merge is Batch (Pro required)
        ctrl.select_operation("merge")
        ctrl.selected_files = ["a.pdf", "b.pdf"]
        self.assertFalse(ctrl.is_batch_restricted())
        ctrl.selected_files = ["a.pdf", "b.pdf", "c.pdf"]
        self.assertTrue(ctrl.is_batch_restricted())

        # Activate Pro -> batch unlocked
        key = generate_license_key(tier="pro_lifetime")
        ok, _ = ctrl.activate_pro_features(key)
        self.assertTrue(ok)
        self.assertFalse(ctrl.is_batch_restricted())

    @unittest.skipUnless(is_pro_package_installed(), "Requires compiled safepdf_pro package")
    def test_encrypt_watermark_and_watch_folder(self):
        import pymupdf

        with tempfile.TemporaryDirectory() as tmpdir:
            sample_pdf = os.path.join(tmpdir, "sample.pdf")
            doc = pymupdf.open()
            page = doc.new_page()
            page.insert_text((72, 72), "SafePDF Test")
            doc.save(sample_pdf)
            doc.close()

            ctrl = SafePDFController()
            enc_pdf = os.path.join(tmpdir, "enc.pdf")
            wm_pdf = os.path.join(tmpdir, "wm.pdf")

            ok_enc, _ = ctrl.pdf_ops.encrypt_pdf(sample_pdf, enc_pdf, "secret123")
            self.assertTrue(ok_enc)
            self.assertTrue(os.path.exists(enc_pdf))

            ok_wm, _ = ctrl.pdf_ops.watermark_pdf(sample_pdf, wm_pdf, "CONFIDENTIAL")
            self.assertTrue(ok_wm)
            self.assertTrue(os.path.exists(wm_pdf))

            # Watch folder requires Pro
            ok_watch, _ = ctrl.start_watch_folder(tmpdir)
            self.assertFalse(ok_watch)

            key = generate_license_key(tier="b2b_team", seats=5, org_name="Watch Corp")
            ctrl.activate_pro_features(key)
            ok_watch, _ = ctrl.start_watch_folder(tmpdir)
            self.assertTrue(ok_watch)
            ctrl.stop_watch_folder()

    def test_sanitize_decrypt_and_redact(self):
        import fitz

        with tempfile.TemporaryDirectory() as tmpdir:
            src_pdf = os.path.join(tmpdir, "secret.pdf")
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((72, 72), "Client: John Doe SECRET_IBAN_12345")
            page.add_text_annot((100, 100), "Internal note")
            doc.set_metadata({"author": "Alice", "creator": "Word"})
            doc.save(src_pdf)
            doc.close()

            ctrl = SafePDFController()

            # 1. Metadata Wipe / Sanitizer
            san_pdf = os.path.join(tmpdir, "sanitized.pdf")
            ok_san, _ = ctrl.pdf_ops.sanitize_metadata(src_pdf, san_pdf, strip_annotations=True)
            self.assertTrue(ok_san)
            d_san = fitz.open(san_pdf)
            self.assertEqual(d_san.metadata.get("author", ""), "")
            self.assertEqual(list(d_san[0].annots() or []), [])
            d_san.close()

            # 2. Encrypt then Decrypt (Unlock) & Permanent Redaction (requires safepdf_pro)
            if is_pro_package_installed():
                enc_pdf = os.path.join(tmpdir, "locked.pdf")
                dec_pdf = os.path.join(tmpdir, "unlocked.pdf")
                ok_enc, _ = ctrl.pdf_ops.encrypt_pdf(src_pdf, enc_pdf, "pass123")
                self.assertTrue(ok_enc)
                ok_bad, _ = ctrl.pdf_ops.decrypt_pdf(enc_pdf, dec_pdf, "wrong")
                self.assertFalse(ok_bad)
                ok_dec, _ = ctrl.pdf_ops.decrypt_pdf(enc_pdf, dec_pdf, "pass123")
                self.assertTrue(ok_dec)
                d_dec = fitz.open(dec_pdf)
                self.assertFalse(d_dec.needs_pass)
                d_dec.close()

                # 3. Permanent Redaction
                red_pdf = os.path.join(tmpdir, "redacted.pdf")
                ok_red, _ = ctrl.pdf_ops.redact_pdf(src_pdf, red_pdf, "SECRET_IBAN_12345")
                self.assertTrue(ok_red)
                d_red = fitz.open(red_pdf)
                self.assertEqual(d_red[0].search_for("SECRET_IBAN_12345"), [])
                d_red.close()

    def test_strict_offline_blocks_update_check(self):
        """Strict Offline Mode prevents controller.check_for_updates() from making network calls."""
        from SafePDF.ctrl.safe_pdf_controller import SafePDFController

        ctrl = SafePDFController()
        ctrl.apply_settings({"language": "tr"})
        ctrl.apply_settings({"strict_offline": True})
        self.assertEqual(ctrl.app_settings.get("language"), "tr")
        self.assertTrue(ctrl.app_settings.get("strict_offline"))

        result = ctrl.check_for_updates()
        self.assertEqual(result, {"available": False, "error": "strict_offline"})

    def test_default_output_dir_preference(self):
        """Global default_output_dir preference redirects default outputs to that folder."""
        from SafePDF.ctrl.safe_pdf_controller import SafePDFController

        ctrl = SafePDFController()
        with tempfile.TemporaryDirectory() as src_dir, tempfile.TemporaryDirectory() as out_dir:
            src_pdf = os.path.join(src_dir, "sample.pdf")
            with open(src_pdf, "wb") as f:
                f.write(b"%PDF-1.4\n%%EOF\n")

            ctrl.selected_file = src_pdf
            ctrl.selected_operation = "compress"

            # Without default_output_dir -> uses source folder
            out_path_default, _ = ctrl.prepare_output_paths(use_default=True)
            self.assertEqual(os.path.dirname(out_path_default), src_dir)

            # With default_output_dir -> uses configured output folder
            ctrl.apply_settings({"default_output_dir": out_dir})
            out_path_custom, _ = ctrl.prepare_output_paths(use_default=True)
            self.assertEqual(os.path.dirname(out_path_custom), out_dir)
            self.assertEqual(os.path.basename(out_path_custom), "sample_compress.pdf")

    def test_organize_pages_and_png_sign(self):
        """Organize Pages (reorder/rotate/delete) and PNG Signature stamp work 100% locally."""
        import fitz
        from PIL import Image

        from SafePDF.ctrl.safe_pdf_controller import SafePDFController

        ctrl = SafePDFController()
        with tempfile.TemporaryDirectory() as tmpdir:
            src_pdf = os.path.join(tmpdir, "multi.pdf")
            doc = fitz.open()
            for label in ("PAGE_ONE", "PAGE_TWO", "PAGE_THREE"):
                p = doc.new_page()
                p.insert_text((72, 72), label)
            doc.save(src_pdf)
            doc.close()

            # 1. Organize Pages: keep page 3 (rotated 90) then page 1, drop page 2
            org_pdf = os.path.join(tmpdir, "organized.pdf")
            ok_org, _ = ctrl.pdf_ops.organize_pages(src_pdf, org_pdf, [(2, 90), (0, 0)])
            self.assertTrue(ok_org)
            d_org = fitz.open(org_pdf)
            self.assertEqual(len(d_org), 2)
            self.assertEqual(d_org[0].rotation, 90)
            self.assertIn("PAGE_THREE", d_org[0].get_text())
            self.assertIn("PAGE_ONE", d_org[1].get_text())
            d_org.close()

            # 2. Visual PNG Signature / Stamp on last page
            sig_png = os.path.join(tmpdir, "sig.png")
            img = Image.new("RGBA", (200, 80), (180, 20, 40, 200))
            img.save(sig_png)

            signed_pdf = os.path.join(tmpdir, "signed.pdf")
            ok_sign, _ = ctrl.pdf_ops.sign_pdf(
                src_pdf,
                signed_pdf,
                sig_png,
                page_spec="last",
                position="bottom_right",
                width_pct=25,
                opacity=0.85,
            )
            self.assertTrue(ok_sign)
            d_sign = fitz.open(signed_pdf)
            self.assertEqual(len(d_sign), 3)
            self.assertEqual(len(d_sign[0].get_images()), 0)
            self.assertGreaterEqual(len(d_sign[2].get_images()), 1)
            d_sign.close()

    def test_cli_parse_file_and_operation(self):
        """CLI parser accepts --file, positional paths, and --operation."""
        from SafePDF.safe_pdf_app import parse_args

        args = parse_args(["--file", "a.pdf", "--operation", "organize", "b.pdf"])
        self.assertEqual(args.cli_files, ["a.pdf"])
        self.assertEqual(args.positional_files, ["b.pdf"])
        self.assertEqual(args.operation, "organize")

    def test_single_use_pro_trial_unlocks_once_then_re_locks(self):
        from SafePDF.ctrl.safe_pdf_controller import SafePDFController

        ctrl = SafePDFController()
        self.assertFalse(ctrl.is_pro_feature_enabled("watermark"))
        ctrl.select_operation("compress")
        ctrl.selected_files = ["a.pdf", "b.pdf"]
        self.assertTrue(ctrl.is_batch_restricted())

        self.assertTrue(ctrl.grant_pro_trial())
        self.assertTrue(ctrl.is_pro_feature_enabled("watermark"))
        self.assertFalse(ctrl.is_pro_feature_enabled("b2b_deployment"))
        self.assertFalse(ctrl.is_batch_restricted())

        ctrl.consume_pro_trial()
        self.assertFalse(ctrl.is_pro_feature_enabled("watermark"))
        self.assertTrue(ctrl.is_batch_restricted())
        self.assertFalse(ctrl.grant_pro_trial())

    def test_pasted_wrapped_key_from_email_prose(self):
        raw_token = generate_license_key(tier="pro_annual", seats=1)
        mid = len(raw_token) // 2
        pasted = (
            "Hallo Franz,\nhier ist dein persönlicher Lizenzschlüssel:\n"
            f"{raw_token[:mid]}\n{raw_token[mid:]}.\n\n"
            "Viele Grüße,\nMehmet"
        )
        ctrl = SafePDFController()
        ok, msg = ctrl.activate_pro_features(pasted)
        self.assertTrue(ok, msg)
        self.assertTrue(ctrl.is_pro_activated)
        self.assertEqual(ctrl.license_tier, "pro_annual")


if __name__ == "__main__":
    unittest.main()
