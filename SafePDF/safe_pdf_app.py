"""
SafePDF - A Tkinter-based PDF Manipulation Tool

This application provides various PDF operations including:
- PDF Compression
- PDF Split/Separate
- PDF Merge
- PDF to JPG conversion
- PDF Rotate
- PDF Repair
"""

import os
import sys

# Add parent directory to sys.path so SafePDF package imports work
# when running this script directly
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import tkinter as tk  # noqa: E402
from pathlib import Path  # noqa: E402

try:  # noqa: E402
    from ctypes import windll
except ImportError:  # Non-Windows platforms
    windll = None

try:  # noqa: E402
    from tkinterdnd2 import TkinterDnD
except ImportError:
    TkinterDnD = None

from SafePDF.ctrl.safe_pdf_controller import SafePDFController  # noqa: E402
from SafePDF.logger.logging_config import get_logger  # noqa: E402
from SafePDF.ui.safe_pdf_ui import SafePDFUI  # noqa: E402


class SafePDFApp:
    """Main application coordinator that manages the UI and controller"""

    def __init__(self, root, initial_files=None, initial_operation=None):
        self.root = root

        # Keep a reference to icon image to avoid GC
        self._icon_image = None

        # Initialize controller with progress callback (language_manager will be set later)
        self.controller = SafePDFController(progress_callback=self.update_progress)

        # Initialize UI with controller reference
        self.ui = SafePDFUI(root, self.controller)

        # Now that UI is created, update controller with language_manager from UI
        if hasattr(self.ui, "lang_manager"):
            self.controller.language_manager = self.ui.lang_manager
            # Also update the pdf_ops with the language_manager
            if hasattr(self.controller, "pdf_ops") and self.controller.pdf_ops:
                self.controller.pdf_ops.language_manager = self.ui.lang_manager

        # Module logger
        self.logger = get_logger("SafePDF.App")

        # Set application icon and taskbar properties
        self.set_app_icon_and_taskbar()

        # Pre-load file(s) passed via CLI / Windows "Open with SafePDF"
        if initial_files and hasattr(self.ui, "load_initial_files"):
            self.root.after(80, lambda: self.ui.load_initial_files(initial_files, initial_operation))

    def update_progress(self, value):
        """Progress callback for PDF operations"""
        if hasattr(self.ui, "update_progress"):
            self.ui.update_progress(value)

    def set_app_icon_and_taskbar(self):
        """Set Windows AppUserModelID, DPI awareness, and application icon so the app looks crisp and shows on taskbar."""
        # Only on Windows: set DPI awareness and AppUserModelID for proper scaling and taskbar grouping
        if sys.platform == "win32":
            try:
                if windll is not None:
                    # Set DPI awareness for a crisp UI on high-resolution screens
                    try:
                        windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
                    except Exception:
                        try:
                            windll.user32.SetProcessDPIAware()
                        except Exception:
                            pass
                    windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.mca.safepdf")
            except Exception:
                self.logger.debug("Error setting AppUserModelID/DPI awareness", exc_info=True)
                pass

        # Find an icon file (check assets folder next to this file)
        base = Path(__file__).parent
        candidates = [
            base / "assets" / "icon.ico",
            base / "assets" / "icon.png",
            Path(sys.argv[0]).with_suffix(".ico"),
        ]
        icon_path = None
        for c in candidates:
            if c and c.exists():
                icon_path = c
                break

        # Apply icon: prefer .ico with iconbitmap on Windows, also set wm_iconphoto for other types
        try:
            if icon_path:
                # .ico on Windows
                if icon_path.suffix.lower() == ".ico" and sys.platform == "win32":
                    self.root.iconbitmap(str(icon_path))
                else:
                    img = tk.PhotoImage(file=str(icon_path))
                    # keep reference to avoid garbage collection
                    try:
                        self.root._icon_image = img
                    except Exception:
                        self.logger.error("Error keeping icon image reference", exc_info=True)
                        pass
                    self.root.wm_iconphoto(False, img)
        except Exception:
            self.logger.error("Error setting application icon", exc_info=True)
            pass


def parse_args(argv=None):
    """Parse SafePDF command-line arguments."""
    import argparse

    parser = argparse.ArgumentParser(description="SafePDF - Privacy-first Offline PDF Toolkit")
    parser.add_argument(
        "--activate-key",
        metavar="KEY_OR_FILE",
        help="Silently activate a Pro/B2B license key or license file path and exit.",
    )
    parser.add_argument(
        "--file",
        dest="cli_files",
        action="append",
        metavar="PATH",
        help="Open SafePDF with one or more PDF/JPG files pre-loaded.",
    )
    parser.add_argument(
        "--operation",
        dest="operation",
        metavar="OP",
        help="Optional initial operation to pre-select (e.g. compress, encrypt, organize, sign, page_numbers, flatten, crop, pdfa).",
    )
    parser.add_argument(
        "positional_files",
        nargs="*",
        help="Optional file path(s) dropped onto the executable or opened via Explorer.",
    )
    args, _ = parser.parse_known_args(argv)
    return args


def handle_cli_activation(key_or_file: str) -> int:
    """Activate a license key or file from CLI without launching the GUI."""
    controller = SafePDFController()
    success, message = controller.activate_pro_features(key_or_file)
    if success:
        tier = controller.license_tier or "pro"
        org = f" | Org: {controller.license_org_name}" if controller.license_org_name else ""
        print(f"[OK] {message} (Tier: {tier}{org})")
        return 0
    print(f"[ERROR] {message}", file=sys.stderr)
    return 1


def main(argv=None):
    """Main application entry point"""
    args = parse_args(argv)
    if args.activate_key:
        sys.exit(handle_cli_activation(args.activate_key))

    # Enable DPI awareness BEFORE creating the Tk root so Windows renders
    # crisp ClearType fonts and native 1:1 edges on high-DPI displays.
    if sys.platform == "win32" and windll is not None:
        try:
            windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
        except Exception:
            try:
                windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    try:
        if TkinterDnD is None:
            raise ImportError
        root = TkinterDnD.Tk()  # Use TkinterDnD root for drag-and-drop support
    except Exception:
        root = tk.Tk()  # Fallback if tkinterdnd2 is not available

    initial_files = []
    for candidate in (args.cli_files or []) + (args.positional_files or []):
        if candidate and os.path.isfile(candidate):
            initial_files.append(os.path.abspath(candidate))

    SafePDFApp(root, initial_files=initial_files or None, initial_operation=args.operation)
    root.mainloop()


if __name__ == "__main__":
    main()
