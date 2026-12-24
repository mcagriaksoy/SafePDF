#!/usr/bin/env python3
"""Build SafePDF Linux packages (.deb and portable .tar.gz)."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import tarfile
import tempfile
from pathlib import Path

from build_common import SAFE_PDF_DIR, build_pyinstaller_command, get_version, write_github_outputs


def _debian_arch(machine: str) -> str:
    """Map platform.machine() to Debian architecture identifiers."""
    m = (machine or "").lower()
    if m in ("x86_64", "amd64"):
        return "amd64"
    if m in ("aarch64", "arm64"):
        return "arm64"
    return m or "amd64"


def package_deb(bundle_dir: Path, output_deb: Path, version: str, arch: str = "amd64") -> Path:
    """Package an existing onedir SafePDF Linux bundle into a .deb installer."""
    if not shutil.which("dpkg-deb"):
        raise RuntimeError("dpkg-deb is required to build .deb packages.")

    with tempfile.TemporaryDirectory() as tmp:
        pkg_root = Path(tmp) / "pkg"
        opt_app = pkg_root / "opt" / "safepdf"
        usr_bin = pkg_root / "usr" / "bin"
        apps_dir = pkg_root / "usr" / "share" / "applications"
        icon_dir = pkg_root / "usr" / "share" / "icons" / "hicolor" / "256x256" / "apps"
        debian_dir = pkg_root / "DEBIAN"

        for d in (opt_app.parent, usr_bin, apps_dir, icon_dir, debian_dir):
            d.mkdir(parents=True, exist_ok=True)

        shutil.copytree(bundle_dir, opt_app, symlinks=True)

        launcher = usr_bin / "safepdf"
        launcher.write_text("#!/bin/sh\nexec /opt/safepdf/SafePDF \"$@\"\n", encoding="utf-8")
        launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        desktop = apps_dir / "safepdf.desktop"
        desktop.write_text(
            "\n".join(
                [
                    "[Desktop Entry]",
                    "Type=Application",
                    "Name=SafePDF",
                    "Comment=Privacy-first offline PDF toolkit",
                    "Exec=/usr/bin/safepdf %F",
                    "Icon=safepdf",
                    "Terminal=false",
                    "Categories=Office;Utility;",
                    "MimeType=application/pdf;",
                    "StartupWMClass=SafePDF",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        icon_src = SAFE_PDF_DIR / "assets" / "icon.png"
        if icon_src.exists():
            shutil.copy2(icon_src, icon_dir / "safepdf.png")

        deb_version = version.lstrip("v").replace("_", "-")
        control = debian_dir / "control"
        control.write_text(
            "\n".join(
                [
                    "Package: safepdf",
                    f"Version: {deb_version}",
                    "Section: utils",
                    "Priority: optional",
                    f"Architecture: {arch}",
                    "Maintainer: Mehmet Cagri Aksoy <info@safepdf.de>",
                    "Homepage: https://safepdf.de",
                    "Recommends: tesseract-ocr",
                    "Description: Privacy-first offline PDF toolkit",
                    " SafePDF processes PDF files 100% locally with zero uploads or telemetry.",
                    " Includes compress, split, merge, rotate, organize, sign, OCR, and PDF/A tools.",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        output_deb.parent.mkdir(parents=True, exist_ok=True)
        if output_deb.exists():
            output_deb.unlink()
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "--build", str(pkg_root), str(output_deb)],
            check=True,
        )
    return output_deb


def package_tarball(bundle_dir: Path, output_tar: Path) -> Path:
    """Create a portable .tar.gz archive from the PyInstaller Linux bundle."""
    output_tar.parent.mkdir(parents=True, exist_ok=True)
    if output_tar.exists():
        output_tar.unlink()
    with tarfile.open(output_tar, "w:gz") as tar:
        tar.add(bundle_dir, arcname="SafePDF")
    return output_tar


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Override version (default: SafePDF/__init__.py).")
    parser.add_argument(
        "--dist-dir",
        default=str(SAFE_PDF_DIR / "dist"),
        help="Directory for built Linux artifacts (default: SafePDF/dist).",
    )
    parser.add_argument(
        "--bundle-dir",
        help="Skip PyInstaller and package an existing onedir SafePDF directory.",
    )
    args = parser.parse_args(argv)

    version = args.version or get_version()
    machine = platform.machine().lower() or "x86_64"
    deb_arch = _debian_arch(machine)
    dist_dir = Path(args.dist_dir).resolve()
    build_dir = SAFE_PDF_DIR / "build" / "linux"

    if args.bundle_dir:
        bundle_dir = Path(args.bundle_dir).resolve()
        dist_dir.mkdir(parents=True, exist_ok=True)
    else:
        for folder in (dist_dir, build_dir):
            shutil.rmtree(folder, ignore_errors=True)
        dist_dir.mkdir(parents=True, exist_ok=True)
        build_dir.mkdir(parents=True, exist_ok=True)

        cmd = build_pyinstaller_command(
            "SafePDF",
            dist_dir,
            build_dir,
            mode="onedir",
            icon_path=SAFE_PDF_DIR / "assets" / "icon.png",
        )
        print("Running (Linux):", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=str(SAFE_PDF_DIR), check=True)
        bundle_dir = dist_dir / "SafePDF"

    if not bundle_dir.exists():
        raise SystemExit(f"Expected Linux bundle directory not found at {bundle_dir}")

    deb_path = package_deb(bundle_dir, dist_dir / f"SafePdf_v{version}_linux_{deb_arch}.deb", version, deb_arch)
    tar_path = package_tarball(bundle_dir, dist_dir / f"SafePdf_v{version}_linux_{machine}.tar.gz")
    print(f"Built Linux DEB: {deb_path}")
    print(f"Built Linux tarball: {tar_path}")

    write_github_outputs({"deb": deb_path, "tarball": tar_path})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
