"""Shared PyInstaller configuration helpers for SafePDF release scripts."""

from __future__ import annotations

import importlib.util
import os
import re
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
SAFE_PDF_DIR = REPO_ROOT / "SafePDF"

EXCLUDED_MODULES = (
    "scipy",
    "networkx",
    "matplotlib",
    "pandas",
    "numpy",
    "pytest",
    "IPython",
    "jupyter",
    "notebook",
    "tkinter.test",
    "test",
)

DATA_DIRS = ("assets", "ui", "ops", "ctrl", "logger", "text", "keys")


def get_version() -> str:
    """Read ``__version__`` from ``SafePDF/__init__.py``."""
    content = (SAFE_PDF_DIR / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
    if not match:
        raise SystemExit("Could not determine version from SafePDF/__init__.py")
    return match.group(1)


def build_pyinstaller_command(
    name: str,
    dist_dir: Path,
    build_dir: Path,
    *,
    mode: str = "onefile",
    icon_path: Path | None = None,
    extra_args: list[str] | None = None,
) -> list[str]:
    """Assemble a cross-platform PyInstaller command for SafePDF."""
    sep = ";" if os.name == "nt" else ":"
    mode_flag = "--onedir" if mode == "onedir" else "--onefile"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--noupx",
        mode_flag,
        "--name",
        name,
    ]
    if icon_path is not None and icon_path.exists():
        cmd += ["--icon", str(icon_path)]

    for sub in DATA_DIRS:
        cmd += ["--add-data", f"{SAFE_PDF_DIR / sub}{sep}{sub}"]

    for mod in EXCLUDED_MODULES:
        cmd += ["--exclude-module", mod]

    if importlib.util.find_spec("safepdf_pro") is not None:
        cmd += [
            "--collect-all",
            "safepdf_pro",
            "--hidden-import",
            "safepdf_pro",
            "--hidden-import",
            "safepdf_pro.ocr",
            "--hidden-import",
            "safepdf_pro.watch_folder",
            "--hidden-import",
            "safepdf_pro.security",
            "--hidden-import",
            "safepdf_pro.compress_pro",
            "--hidden-import",
            "safepdf_pro.batch_pro",
        ]

    if extra_args:
        cmd.extend(extra_args)

    cmd += [
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(build_dir),
        "--specpath",
        str(build_dir),
        str(SAFE_PDF_DIR / "safe_pdf_app.py"),
    ]
    return cmd


def write_github_outputs(pairs: dict[str, str | Path]) -> None:
    """Append key=value outputs to GITHUB_OUTPUT when running under GitHub Actions."""
    github_output = os.environ.get("GITHUB_OUTPUT")
    if not github_output:
        return
    with open(github_output, "a", encoding="utf-8") as handle:
        for key, value in pairs.items():
            handle.write(f"{key}={value}\n")
