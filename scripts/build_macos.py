#!/usr/bin/env python3
"""Build the SafePDF macOS .app bundle and .dmg disk image."""

from __future__ import annotations

import argparse
import os
import platform
import plistlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from build_common import SAFE_PDF_DIR, build_pyinstaller_command, get_version, write_github_outputs

BUNDLE_IDENTIFIER = "de.safepdf.SafePDF"


def _create_icns(png_path: Path, work_dir: Path) -> Path:
    """Convert assets/icon.png into a macOS .icns bundle icon via sips + iconutil."""
    icns_path = work_dir / "SafePDF.icns"
    if not png_path.exists() or not shutil.which("iconutil") or not shutil.which("sips"):
        return png_path

    iconset = work_dir / "SafePDF.iconset"
    iconset.mkdir(parents=True, exist_ok=True)
    sizes = [16, 32, 64, 128, 256, 512]
    for sz in sizes:
        out_1x = iconset / f"icon_{sz}x{sz}.png"
        subprocess.run(
            ["sips", "-z", str(sz), str(sz), str(png_path), "--out", str(out_1x)],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        if sz <= 256:
            sz2 = sz * 2
            out_2x = iconset / f"icon_{sz}x{sz}@2x.png"
            subprocess.run(
                ["sips", "-z", str(sz2), str(sz2), str(png_path), "--out", str(out_2x)],
                check=True,
                stdout=subprocess.DEVNULL,
            )

    subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(icns_path)], check=True)
    return icns_path if icns_path.exists() else png_path


def _update_info_plist(app_bundle: Path, version: str) -> None:
    """Populate clean macOS version and Retina metadata inside Info.plist."""
    plist_path = app_bundle / "Contents" / "Info.plist"
    if not plist_path.exists():
        return
    with open(plist_path, "rb") as handle:
        data = plistlib.load(handle)
    data["CFBundleDisplayName"] = "SafePDF"
    data["CFBundleName"] = "SafePDF"
    data["CFBundleIdentifier"] = BUNDLE_IDENTIFIER
    data["CFBundleShortVersionString"] = version
    data["CFBundleVersion"] = version
    data["NSHighResolutionCapable"] = True
    with open(plist_path, "wb") as handle:
        plistlib.dump(data, handle)


def create_dmg(app_bundle: Path, dmg_path: Path) -> Path:
    """Package SafePDF.app into a compressed .dmg with an /Applications shortcut."""
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "dmg_root"
        stage.mkdir(parents=True, exist_ok=True)
        shutil.copytree(app_bundle, stage / app_bundle.name, symlinks=True)
        os.symlink("/Applications", stage / "Applications")

        if dmg_path.exists():
            dmg_path.unlink()

        subprocess.run(
            [
                "hdiutil",
                "create",
                "-volname",
                "SafePDF",
                "-srcfolder",
                str(stage),
                "-ov",
                "-format",
                "UDZO",
                str(dmg_path),
            ],
            check=True,
        )
    return dmg_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Override version (default: SafePDF/__init__.py).")
    parser.add_argument(
        "--dist-dir",
        default=str(SAFE_PDF_DIR / "dist"),
        help="Directory for built macOS artifacts (default: SafePDF/dist).",
    )
    args = parser.parse_args(argv)

    version = args.version or get_version()
    arch = platform.machine().lower() or "arm64"
    dist_dir = Path(args.dist_dir).resolve()
    build_dir = SAFE_PDF_DIR / "build" / "macos"

    for folder in (dist_dir, build_dir):
        shutil.rmtree(folder, ignore_errors=True)
    dist_dir.mkdir(parents=True, exist_ok=True)
    build_dir.mkdir(parents=True, exist_ok=True)

    icon_path = _create_icns(SAFE_PDF_DIR / "assets" / "icon.png", build_dir)
    cmd = build_pyinstaller_command(
        "SafePDF",
        dist_dir,
        build_dir,
        mode="onedir",
        icon_path=icon_path,
        extra_args=["--osx-bundle-identifier", BUNDLE_IDENTIFIER],
    )
    print("Running (macOS):", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(SAFE_PDF_DIR), check=True)

    app_bundle = dist_dir / "SafePDF.app"
    if not app_bundle.exists():
        raise SystemExit(f"Expected macOS app bundle not found at {app_bundle}")

    _update_info_plist(app_bundle, version)
    dmg_path = dist_dir / f"SafePdf_v{version}_macos_{arch}.dmg"
    create_dmg(app_bundle, dmg_path)
    print(f"Built macOS DMG: {dmg_path}")

    write_github_outputs({"dmg": dmg_path, "app": app_bundle})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
