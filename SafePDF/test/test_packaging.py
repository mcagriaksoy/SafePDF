#!/usr/bin/env python3
"""Tests for SafePDF Windows, macOS, and Linux release packaging scripts."""

import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent.parent
scripts_dir = repo_root / "scripts"
for p in (str(repo_root), str(scripts_dir)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_common  # noqa: E402
import build_linux  # noqa: E402
import build_macos  # noqa: E402
import build_windows  # noqa: E402


class TestReleasePackaging(unittest.TestCase):
    def test_version_and_pyinstaller_commands(self):
        version = build_common.get_version()
        self.assertRegex(version, r"^\d+\.\d+\.\d+")

        win_cmd = build_windows.build_command("SafePDF", Path("/tmp/dist"), Path("/tmp/build"), version)
        self.assertIn("PyInstaller", win_cmd)
        self.assertIn(str(build_common.SAFE_PDF_DIR / "safe_pdf_app.py"), win_cmd)

        mac_cmd = build_common.build_pyinstaller_command(
            "SafePDF",
            Path("/tmp/dist"),
            Path("/tmp/build"),
            mode="onedir",
            extra_args=["--osx-bundle-identifier", build_macos.BUNDLE_IDENTIFIER],
        )
        self.assertIn("--onedir", mac_cmd)
        self.assertIn(build_macos.BUNDLE_IDENTIFIER, mac_cmd)

    def test_linux_deb_and_tarball_packaging(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            bundle = tmp / "SafePDF"
            bundle.mkdir()
            exe = bundle / "SafePDF"
            exe.write_text("#!/bin/sh\necho SafePDF\n", encoding="utf-8")
            os.chmod(exe, 0o755)

            tar_path = tmp / "SafePdf_v1.2.5_linux_x86_64.tar.gz"
            build_linux.package_tarball(bundle, tar_path)
            self.assertTrue(tar_path.is_file())
            with tarfile.open(tar_path, "r:gz") as tar:
                names = tar.getnames()
                self.assertIn("SafePDF/SafePDF", names)

            if shutil.which("dpkg-deb"):
                deb_path = tmp / "SafePdf_v1.2.5_linux_amd64.deb"
                build_linux.package_deb(bundle, deb_path, "1.2.5", "amd64")
                self.assertTrue(deb_path.is_file())
                info = subprocess.run(
                    ["dpkg-deb", "--info", str(deb_path)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.assertIn("Package: safepdf", info.stdout)
                self.assertIn("Version: 1.2.5", info.stdout)
                contents = subprocess.run(
                    ["dpkg-deb", "--contents", str(deb_path)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.assertIn("./usr/bin/safepdf", contents.stdout)
                self.assertIn("./usr/share/applications/safepdf.desktop", contents.stdout)
                self.assertIn("./opt/safepdf/SafePDF", contents.stdout)


if __name__ == "__main__":
    unittest.main()
