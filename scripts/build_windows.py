#!/usr/bin/env python3
"""Build the SafePDF Windows portable executable with PyInstaller.

This is the CI/release counterpart of the local ``SafePDF/build_installer.py``
InstallForge flow. It builds a single-file windowed executable named
``SafePdf_v<version>_portable_win64.exe`` into ``SafePDF/dist`` (or ``--dist-dir``).

The resulting executable is what the Inno Setup script
(``SafePDF/installer/safepdf.iss``) packages into the installer.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from build_common import (  # noqa: E402
    EXCLUDED_MODULES,
    REPO_ROOT,
    SAFE_PDF_DIR,
    build_pyinstaller_command,
    get_version,
    write_github_outputs,
)


def build_command(
    name: str, dist_dir: Path, build_dir: Path, version: str, mode: str = "onefile"
) -> list[str]:
    """Assemble the PyInstaller command line."""
    extra_args: list[str] = []
    # The Windows version resource is only understood on Windows.
    version_file = SAFE_PDF_DIR / "version.txt"
    if os.name == "nt" and version_file.exists():
        extra_args += ["--version-file", str(version_file)]
    return build_pyinstaller_command(
        name,
        dist_dir,
        build_dir,
        mode=mode,
        icon_path=SAFE_PDF_DIR / "assets" / "icon.ico",
        extra_args=extra_args,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Override version (default: SafePDF/__init__.py).")
    parser.add_argument(
        "--dist-dir",
        default=str(SAFE_PDF_DIR / "dist"),
        help="Directory for the built executable (default: SafePDF/dist).",
    )
    parser.add_argument(
        "--name",
        help="Output base name without extension (default: SafePdf_v<version>_portable_win64).",
    )
    parser.add_argument(
        "--mode",
        choices=("onefile", "onedir", "both"),
        default="onefile",
        help="PyInstaller packaging mode: onefile (portable), onedir (installer bundle), or both.",
    )
    args = parser.parse_args(argv)

    version = args.version or get_version()
    portable_name = args.name or f"SafePdf_v{version}_portable_win64"
    dist_dir = Path(args.dist_dir).resolve()
    build_dir = SAFE_PDF_DIR / "build"

    for folder in (dist_dir, build_dir):
        shutil.rmtree(folder, ignore_errors=True)
    dist_dir.mkdir(parents=True, exist_ok=True)

    exe = dist_dir / f"{portable_name}.exe"
    if args.mode in ("onefile", "both"):
        cmd = build_command(portable_name, dist_dir, build_dir, version, mode="onefile")
        print("Running (onefile):", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=str(SAFE_PDF_DIR), check=True)
        if not exe.exists():
            fallback = dist_dir / portable_name
            exe = fallback if fallback.exists() else exe
        print(f"Built portable: {exe}")

    if args.mode in ("onedir", "both"):
        onedir_build = build_dir / "onedir"
        shutil.rmtree(onedir_build, ignore_errors=True)
        cmd_dir = build_command("SafePDF", dist_dir, onedir_build, version, mode="onedir")
        print("Running (onedir):", " ".join(cmd_dir), flush=True)
        subprocess.run(cmd_dir, cwd=str(SAFE_PDF_DIR), check=True)
        print(f"Built installer bundle: {dist_dir / 'SafePDF'}")

    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as handle:
            handle.write(f"exe={exe}\n")
            handle.write(f"name={exe.name}\n")
            handle.write(f"onedir={dist_dir / 'SafePDF'}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
