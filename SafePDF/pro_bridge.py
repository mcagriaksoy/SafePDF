"""Bridge between the open-source SafePDF core and the optional compiled `safepdf_pro` package."""

from __future__ import annotations

import importlib
from typing import Any, Optional

PRO_UNAVAILABLE_MSG = (
    "This Pro feature requires the official SafePDF Pro extension module (safepdf_pro)."
)


def is_pro_package_installed() -> bool:
    """Return True when the compiled/installed `safepdf_pro` extension package is importable."""
    try:
        mod = importlib.import_module("safepdf_pro")
        return bool(getattr(mod, "PRO_AVAILABLE", False))
    except ImportError:
        return False


def load_pro_module(submodule: str) -> Optional[Any]:
    """Import `safepdf_pro.<submodule>` when available, otherwise return None."""
    try:
        return importlib.import_module(f"safepdf_pro.{submodule}")
    except ImportError:
        return None
