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

from SafePDF.ctrl.safe_pdf_controller import SafePDFController  # noqa: E402
from SafePDF.logger.logging_config import get_logger  # noqa: E402


class SafePDFApp:
    """Main application coordinator that manages the UI and controller"""

    def __init__(self, root, initial_files=None, initial_operation=None):
        from SafePDF.ui.safe_pdf_ui import SafePDFUI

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
        from pathlib import Path

        # Only on Windows: set DPI awareness and AppUserModelID for proper scaling and taskbar grouping
        if sys.platform == "win32":
            try:
                from ctypes import windll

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
                    import tkinter as tk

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
        "--cli",
        action="store_true",
        help="Run the specified operation headlessly without opening the GUI window.",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output",
        metavar="PATH",
        help="Custom output file or folder path for --cli mode.",
    )
    parser.add_argument(
        "--quality",
        choices=["low", "medium", "high", "very_high", "ultra"],
        default="medium",
        help="Compression preset for 'compress' in --cli mode (default: medium).",
    )
    parser.add_argument(
        "--grayscale",
        action="store_true",
        help="Convert images to grayscale during 'compress' in --cli mode.",
    )
    parser.add_argument(
        "--preserve-text",
        dest="preserve_text",
        action="store_true",
        help="Skip full-page rasterization to keep selectable text crisp during 'compress' in --cli mode.",
    )
    parser.add_argument(
        "--page-size",
        dest="jpg_page_size",
        choices=["auto_a4", "a4_portrait", "a4_landscape", "original"],
        default="original",
        help="Page size for 'jpg_to_pdf' in --cli mode (default: original).",
    )
    parser.add_argument(
        "--margin",
        dest="jpg_margin",
        choices=["none", "small", "standard"],
        default="none",
        help="Page margin for 'jpg_to_pdf' in --cli mode (default: none).",
    )
    parser.add_argument(
        "--jpg-quality",
        dest="jpg_quality",
        choices=["low", "medium", "high", "original"],
        default="original",
        help="Image quality preset for 'jpg_to_pdf' in --cli mode (default: original).",
    )
    parser.add_argument(
        "--angle",
        type=int,
        choices=[90, 180, 270],
        default=90,
        help="Clockwise rotation angle for 'rotate' in --cli mode (default: 90).",
    )
    parser.add_argument(
        "--method",
        choices=["pages", "range"],
        default="pages",
        help="Split method for 'split' in --cli mode (default: pages).",
    )
    parser.add_argument(
        "--page-range",
        dest="page_range",
        metavar="RANGE",
        help="Page range for 'split --method range' in --cli mode (e.g. 1-3).",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=200,
        help="Render DPI for 'to_jpg' in --cli mode (default: 200).",
    )
    parser.add_argument(
        "--password",
        metavar="PASSWORD",
        help="Password for 'encrypt' or 'decrypt' in --cli mode.",
    )
    parser.add_argument(
        "--watermark-text",
        dest="watermark_text",
        default="CONFIDENTIAL",
        metavar="TEXT",
        help="Watermark text for 'watermark' in --cli mode.",
    )
    parser.add_argument(
        "--redact-terms",
        dest="redact_terms",
        default="",
        metavar="TERMS",
        help="Comma- or newline-separated redaction terms for 'redact' in --cli mode.",
    )
    parser.add_argument(
        "--ocr-format",
        dest="ocr_format",
        choices=["txt", "pdf", "docx", "pdfa"],
        default="txt",
        help="Output format for 'to_ocr' in --cli mode (default: txt).",
    )
    parser.add_argument(
        "--pdfa-title",
        dest="pdfa_title",
        default="",
        metavar="TITLE",
        help="Optional title metadata for 'pdfa' in --cli mode.",
    )
    parser.add_argument(
        "--blank-sensitivity",
        dest="blank_sensitivity",
        choices=["strict", "standard", "aggressive"],
        default="standard",
        help="Blank page detection sensitivity for 'remove_blank_pages' in --cli mode (default: standard).",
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


def run_headless_cli(args) -> int:
    """Execute a SafePDF operation headlessly from CLI arguments."""
    from threading import Event

    raw_files = (args.cli_files or []) + (args.positional_files or [])
    if not raw_files:
        print("[ERROR] At least one input file (--file or positional path) is required with --cli.", file=sys.stderr)
        return 1

    if not args.operation:
        print("[ERROR] --operation is required with --cli.", file=sys.stderr)
        return 1

    files = []
    for candidate in raw_files:
        abs_path = os.path.abspath(candidate)
        if not os.path.isfile(abs_path):
            print(f"[ERROR] Input file not found: {candidate}", file=sys.stderr)
            return 1
        files.append(abs_path)

    controller = SafePDFController()
    ok, select_msg = controller.select_file(files if len(files) > 1 else files[0])
    if not ok:
        print(f"[ERROR] {select_msg}", file=sys.stderr)
        return 1

    if not controller.select_operation(args.operation):
        print(f"[ERROR] Unsupported or incompatible operation: {args.operation}", file=sys.stderr)
        return 1

    settings = {
        "quality": args.quality,
        "grayscale": bool(args.grayscale),
        "preserve_text": bool(args.preserve_text),
        "jpg_page_size": args.jpg_page_size,
        "jpg_margin": args.jpg_margin,
        "jpg_quality": args.jpg_quality,
        "angle": args.angle,
        "method": args.method,
        "page_range": args.page_range,
        "dpi": args.dpi,
        "watermark_text": args.watermark_text,
        "redact_terms": args.redact_terms,
        "ocr_output_format": args.ocr_format,
        "pdfa_title": args.pdfa_title,
        "blank_sensitivity": args.blank_sensitivity,
    }
    if args.password is not None:
        settings["encrypt_password"] = args.password
        settings["decrypt_password"] = args.password
    controller.set_operation_settings(settings)

    custom_out = os.path.abspath(args.output) if args.output else None
    if (
        len(files) > 1
        and args.operation not in ("merge", "jpg_to_pdf")
        and custom_out
        and (os.path.isdir(custom_out) or not os.path.splitext(custom_out)[1])
    ):
        os.makedirs(custom_out, exist_ok=True)
        out_path, out_dir = None, custom_out
    else:
        out_path, out_dir = controller.prepare_output_paths(
            custom_output_path=custom_out,
            use_default=not bool(custom_out),
        )

    done = Event()
    result = {"success": False, "message": "Operation did not complete", "output": None}

    def on_complete(success, message, final_output):
        result["success"] = bool(success)
        result["message"] = message
        result["output"] = final_output
        done.set()

    controller.set_ui_callbacks(completion_callback=on_complete)
    started, start_msg = controller.execute_operation_async(output_path=out_path, output_dir=out_dir)
    if not started:
        print(f"[ERROR] {start_msg}", file=sys.stderr)
        return 1

    done.wait()
    if result["success"]:
        out_note = f" -> {result['output']}" if result["output"] else ""
        print(f"[OK] {result['message']}{out_note}")
        return 0

    print(f"[ERROR] {result['message']}", file=sys.stderr)
    return 1


def main(argv=None):
    """Main application entry point"""
    args = parse_args(argv)
    if args.activate_key:
        sys.exit(handle_cli_activation(args.activate_key))
    if args.cli:
        sys.exit(run_headless_cli(args))

    import tkinter as tk

    try:
        from tkinterdnd2 import TkinterDnD
    except ImportError:
        TkinterDnD = None

    # Enable DPI awareness BEFORE creating the Tk root so Windows renders
    # crisp ClearType fonts and native 1:1 edges on high-DPI displays.
    if sys.platform == "win32":
        try:
            from ctypes import windll

            windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
        except Exception:
            try:
                from ctypes import windll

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
