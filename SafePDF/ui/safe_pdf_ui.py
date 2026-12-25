"""
SafePDF UI - Optimized User Interface Components
This module contains the SafePDFUI class which manages the user interface.

@author: Mehmet Cagri Aksoy
"""

import os
import sys
import time
import tkinter as tk
from datetime import datetime, timedelta
from pathlib import Path
from platform import system as platform_system
from subprocess import run as subprocess_run
from threading import Thread
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlparse
from webbrowser import open as webbrowser_open

from SafePDF import __version__ as SAFEPDF_VERSION
from SafePDF.ctrl.language_manager import LanguageManager
from SafePDF.logger.logging_config import get_logger, setup_logging

from .common_elements import CommonElements  # Common UI elements
from .help_ui import HelpUI  # Delegated Help UI module
from .settings_ui import SettingsUI  # Delegated Settings UI module
from .theme import apply_ttk_styles, resolve_font_family  # Design tokens
from .theme import palette as theme_palette
from .update_ui import UpdateUI  # Import the new UpdateUI class

SIZE_STR = CommonElements.SIZE_STR
SIZE_LIST = CommonElements.SIZE_LIST


def resource_path(relative_path: str) -> Path:
    """
    Resolve a resource path that works both during development and when
    packaged with PyInstaller. When frozen (PyInstaller), files are extracted
    to `sys._MEIPASS`.

    Args:
        relative_path: relative path inside the project (e.g., "assets/icon.ico")

    Returns:
        Path: absolute Path to the resource
    """
    try:
        if getattr(sys, "frozen", False):
            base = Path(sys._MEIPASS)
        else:
            base = Path(__file__).parent.parent
    except Exception:
        base = Path(__file__).parent.parent

    return base / Path(relative_path)


# Initialize logging and get log file path
LOG_FILE_PATH = setup_logging()
logger = get_logger("SafePDF.UI")


def safe_open_file_or_folder(path):
    """
    Safely open a file or folder using the system's default application.
    Validates the path to prevent execution of untrusted input.

    Args:
        path: The file or folder path to open

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Validate that path exists and is absolute
        path = Path(path).resolve()
        if not path.exists():
            logger.warning(f"Attempted to open non-existent path: {path}")
            return False

        # Convert to string for subprocess
        path_str = str(path)

        # Use platform-specific safe methods
        if platform_system() == "Windows":
            os.startfile(path_str)
        elif platform_system() == "Darwin":  # macOS
            # Use hardcoded command path and validate file path
            subprocess_run(["/usr/bin/open", path_str], check=False)  # nosec B603
        else:  # Linux
            # Use hardcoded command path and validate file path
            subprocess_run(["/usr/bin/xdg-open", path_str], check=False)  # nosec B603

        logger.info(f"Opened path: {path_str}")
        return True
    except Exception as e:
        logger.error(f"Error opening path {path}: {e}", exc_info=True)
        return False


def open_url(url: str) -> bool:
    """
    Safely open a URL in the default browser.
    Only allows HTTP and HTTPS schemes to prevent security issues.

    Args:
        url: The URL to open

    Returns:
        True if URL was opened, False otherwise
    """
    try:
        parsed = urlparse(url)
        # Only allow http and https schemes
        if parsed.scheme.lower() not in ("http", "https"):
            logger.warning(f"Security: Blocked attempt to open non-HTTP(S) URL: {url}")
            return False
        webbrowser_open(url)
        logger.info(f"Opened URL: {url}")
        return True
    except Exception as e:
        logger.error(f"Error opening URL {url}: {e}", exc_info=True)
        return False


# Lazy imports for optional components
def _get_tkinterdnd():
    """Lazy load tkinterdnd2 only when needed"""
    try:
        from tkinterdnd2 import DND_FILES

        return DND_FILES
    except ImportError:
        return None


def _get_pil():
    """Lazy load PIL only when needed"""
    try:
        from PIL import Image, ImageTk

        return Image, ImageTk
    except ImportError:
        return None, None


class SafePDFUI:
    """Optimized UI class with minimal memory footprint"""

    def __init__(self, root, controller):
        self.root = root
        self.controller = controller

        # Resolve the best available UI font for this system now that a Tk root
        # exists (falls back to a sensible platform default).
        try:
            CommonElements.FONT = resolve_font_family(root)
        except Exception:
            pass

        # Lazy loaded components
        self._pil_loaded = False
        self._dnd_loaded = False

        # Essential UI components only
        self.notebook = None
        self.progress = None
        self.results_text = None
        self.file_label = None
        self.drop_label = None

        # Tab frames
        self.welcome_frame = None
        self.file_frame = None
        self.operation_frame = None
        self.settings_frame = None
        self.results_frame = None

        # Navigation buttons
        self.back_btn = None
        self.next_btn = None
        self.cancel_btn = None

        # Operation selection (built lazily when Operations tab is opened)
        self.operation_buttons = []
        self.operation_cards = []
        self.operation_card_meta = []
        self.operation_images = []
        self._op_index_map = {}
        self._op_icon_cache = {}
        self._operation_tab_built = False
        self._operation_tab_building = False
        self._op_spinner_after_id = None
        self._op_spinner_angle = 0
        self._op_loading_frame = None
        self._help_tab_built = False

        # Settings variables
        self.quality_var = tk.StringVar(value="medium")
        self.compress_grayscale_var = tk.BooleanVar(value=False)
        self.compress_preserve_text_var = tk.BooleanVar(value=False)
        self.jpg_to_pdf_page_size_var = tk.StringVar(value="auto_a4")
        self.jpg_to_pdf_margin_var = tk.StringVar(value="small")
        self.jpg_to_pdf_quality_var = tk.StringVar(value="medium")
        self.rotation_var = tk.StringVar(value="90")
        self.img_quality_var = tk.StringVar(value="medium")
        self.split_var = tk.StringVar(value="pages")
        self.page_range_var = tk.StringVar()
        self.repair_var = tk.BooleanVar(value=True)
        self.merge_var = tk.BooleanVar(value=True)
        self.ocr_output_format_var = tk.StringVar(value="txt")
        self.encrypt_password_var = tk.StringVar()
        self.watermark_text_var = tk.StringVar(value="CONFIDENTIAL")
        self.watermark_opacity_var = tk.DoubleVar(value=0.25)
        self.sanitize_annots_var = tk.BooleanVar(value=True)
        self.decrypt_password_var = tk.StringVar()
        self.redact_terms_var = tk.StringVar()
        self.redact_sanitize_var = tk.BooleanVar(value=True)
        self.redact_style_var = tk.StringVar(value="black")
        self.redact_color_var = tk.StringVar(value="#111827")
        self.redact_label_var = tk.StringVar()
        self.redact_regions_holder = {"pdf_path": None, "regions": []}
        self.organize_page_plan_holder = {"plan": []}
        self.sign_image_path_var = tk.StringVar()
        self.sign_page_spec_var = tk.StringVar(value="last")
        self.sign_position_var = tk.StringVar(value="bottom_right")
        self.sign_width_pct_var = tk.DoubleVar(value=25.0)
        self.sign_opacity_var = tk.DoubleVar(value=1.0)
        self.page_num_position_var = tk.StringVar(value="bottom_center")
        self.page_num_format_var = tk.StringVar(value="1_of_n")
        self.page_num_start_var = tk.IntVar(value=1)
        self.page_num_size_var = tk.IntVar(value=10)
        self.page_num_spec_var = tk.StringVar(value="all")
        self.flatten_annots_var = tk.BooleanVar(value=True)
        self.flatten_widgets_var = tk.BooleanVar(value=True)
        self.crop_left_mm_var = tk.DoubleVar(value=10.0)
        self.crop_top_mm_var = tk.DoubleVar(value=10.0)
        self.crop_right_mm_var = tk.DoubleVar(value=10.0)
        self.crop_bottom_mm_var = tk.DoubleVar(value=10.0)
        self.crop_page_spec_var = tk.StringVar(value="all")
        self.pdfa_title_var = tk.StringVar()
        self.blank_sensitivity_var = tk.StringVar(value="standard")
        self.op_search_var = tk.StringVar()
        # Merge-specific UI state: second file path and order (end/beginning)
        self.merge_second_file_var = tk.StringVar(value="")
        self.merge_order_var = tk.StringVar(value="end")  # 'end' or 'beginning'
        self.use_default_output = tk.BooleanVar(value=True)
        self.output_path_var = tk.StringVar()
        # Single shared output selection UI guard
        self.output_selection_created = False
        self.output_selection_is_directory = False
        self.output_frame = None
        # Application-level settings
        self.language_var = tk.StringVar(value=self._load_language_preference())
        self.theme_var = tk.StringVar(value=self._load_theme_preference())  # options: system, light, dark
        self.update_frequency_var = tk.StringVar(value=self._load_update_frequency_preference())
        _initial_cfg = self._load_app_config()
        self.strict_offline_var = tk.BooleanVar(value=bool(_initial_cfg.get("strict_offline", False)))
        self.auto_open_output_var = tk.BooleanVar(value=bool(_initial_cfg.get("auto_open_output", False)))
        self.zero_trace_exit_var = tk.BooleanVar(value=bool(_initial_cfg.get("zero_trace_exit", False)))
        self.reduce_motion_var = tk.BooleanVar(value=bool(_initial_cfg.get("reduce_motion", False)))
        self.default_output_dir_var = tk.StringVar(value=str(_initial_cfg.get("default_output_dir", "") or ""))
        self.favorite_operations = set(_initial_cfg.get("favorite_operations", []) or [])
        self.op_favorites_only_var = tk.BooleanVar(value=bool(_initial_cfg.get("favorites_only_filter", False)))
        if hasattr(self.controller, "apply_settings"):
            self.controller.apply_settings(
                {
                    "strict_offline": self.strict_offline_var.get(),
                    "auto_open_output": self.auto_open_output_var.get(),
                    "zero_trace_exit": self.zero_trace_exit_var.get(),
                    "reduce_motion": self.reduce_motion_var.get(),
                    "default_output_dir": self.default_output_dir_var.get().strip(),
                    "pro_trial_used": bool(_initial_cfg.get("pro_trial_used", False)),
                }
            )
        # Update the global language setting with loaded preference
        CommonElements.SELECTED_LANGUAGE = str(self.language_var.get())
        # Language manager to provide localized UI strings and content
        self.lang_manager = LanguageManager(str(self.language_var.get()))

        # Window dragging variables
        self.drag_data = {"x": 0, "y": 0}

        # Window state management
        self.is_minimized = False
        self.is_fullscreen = False
        self.restore_geometry = None

        # Previous tab for reverting disabled tab selection
        self._previous_tab = 0
        self._tab_transition_overlay = None
        self._tab_transition_after_id = None

        # Current tooltip index to prevent flickering
        self.current_tooltip_index = None
        self.selected_operation_index = None

        # Store icon for taskbar window
        self.icon_path = None
        self._find_icon()

        # Set up callbacks
        self.controller.set_ui_callbacks(
            update_ui_callback=self.update_ui,
            completion_callback=self.operation_completed,
            status_callback=self.operation_status_updated,
        )

        # Instantiate UpdateUI with root and controller
        self.update_manager = UpdateUI(root, controller, CommonElements.FONT, language_manager=self.lang_manager)

        # Instantiate delegated UI helpers
        self.help_ui = HelpUI(root, controller, CommonElements.FONT, lang_manager=self.lang_manager)
        self.settings_ui = SettingsUI(
            root,
            controller,
            self.theme_var,
            self.language_var,
            LOG_FILE_PATH,
            language_manager=self.lang_manager,
            update_frequency_var=self.update_frequency_var,
            update_frequency_callback=self._on_update_frequency_change,
            theme_callback=self._on_theme_change,
            strict_offline_var=self.strict_offline_var,
            auto_open_output_var=self.auto_open_output_var,
            zero_trace_exit_var=self.zero_trace_exit_var,
            reduce_motion_var=self.reduce_motion_var,
            default_output_dir_var=self.default_output_dir_var,
            privacy_pref_callback=self._on_privacy_pref_change,
        )

        # Ensure language changes update UI (language_var stores language code, e.g. 'en')
        try:
            self.language_var.trace("w", lambda *args: self._on_language_change())
        except Exception:
            pass
        try:
            self.theme_var.trace_add("write", lambda *args: self._on_theme_change())
        except Exception:
            try:
                self.theme_var.trace("w", lambda *args: self._on_theme_change())
            except Exception:
                pass

        # Initialize UI
        self.setup_main_window()
        self.create_ui_components()
        self.apply_theme(initial=True)
        # Run non-blocking auto update check according to user cadence.
        self.root.after(1500, self._auto_check_updates_if_due)

    def setup_main_window(self):
        """Configure the main application window (uses the native window frame)."""
        self.root.title("SafePDF™ - An Offline PDF Toolkit")

        # Set window size based on screen resolution
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # Use default size but ensure it fits on screen (80% max)
        window_width = min(SIZE_LIST[0], int(screen_width * 0.8))
        window_height = min(SIZE_LIST[1], int(screen_height * 0.8))

        self.root.geometry(f"{window_width}x{window_height}")
        self.root.minsize(900, 650)  # Set absolute minimum size
        self.root.configure(bg=CommonElements.BG_MAIN)

        # IMPORTANT: First update the window to ensure it's created properly
        self.root.update_idletasks()

        # Native window frame: the OS now provides the title bar, taskbar
        # entry, minimise/maximise/snap and close, so no custom chrome is
        # needed here anymore.
        try:
            apply_ttk_styles(
                ttk.Style(),
                self._resolve_theme_palette(),
                CommonElements.FONT,
                CommonElements.FONT_SIZE,
            )
        except Exception as e:
            logger.debug(f"Theme application failed: {e}, continuing with defaults")

        # Center the window
        self.center_window()

    def _find_icon(self):
        """Find and store the application icon path"""
        try:
            candidates = [
                resource_path("assets/icon.ico"),
                resource_path("assets/icon.png"),
            ]
            for c in candidates:
                if c and c.exists():
                    self.icon_path = str(c)
                    break
        except Exception:
            logger.debug("Icon not found or error occurred while finding icon")
            pass

    def center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # Ensure window fits on screen with some padding
        if width > screen_width - 100:
            width = screen_width - 100
        if height > screen_height - 100:
            height = screen_height - 100

        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)

        # Ensure window is not positioned off-screen
        x = max(0, min(x, screen_width - width))
        y = max(0, min(y, screen_height - height))

        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def create_ui_components(self):
        """Create all UI components"""
        # Create main card area
        self.create_main_card()

        # Create tabbed interface
        self.create_notebook()

        # Create all tabs
        self.create_tabs()

        # Create bottom controls
        self.create_bottom_controls()

        # Bind events
        self.bind_events()

        # Make the native window-close button shut down gracefully.
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.close_window)
        except Exception:
            pass

        # Update UI to reflect loaded pro status
        self.update_pro_features()

    def bind_drag_events(self, widget):
        """Bind drag events to a widget for window dragging"""
        widget.bind("<Button-1>", self.start_drag)
        widget.bind("<B1-Motion>", self.on_drag)
        widget.bind("<ButtonRelease-1>", self.stop_drag)

    def start_drag(self, event):
        """Start window dragging"""
        self.drag_data["x"] = event.x_root
        self.drag_data["y"] = event.y_root

    def on_drag(self, event):
        """Handle window dragging"""
        delta_x = event.x_root - self.drag_data["x"]
        delta_y = event.y_root - self.drag_data["y"]
        x = self.root.winfo_x() + delta_x
        y = self.root.winfo_y() + delta_y
        self.root.geometry(f"+{x}+{y}")
        self.drag_data["x"] = event.x_root
        self.drag_data["y"] = event.y_root

    def stop_drag(self, event):
        """Stop window dragging"""
        self.drag_data["x"] = 0
        self.drag_data["y"] = 0

    def minimize_window(self):
        """Minimize the window by hiding it and creating a taskbar entry"""
        if not self.is_minimized:
            try:
                # Store current geometry
                self.restore_geometry = self.root.geometry()

                # Mark as minimized first
                self.is_minimized = True

                # Create taskbar window BEFORE hiding main window
                self.create_taskbar_window()

                # Now hide the main window
                self.root.withdraw()

            except Exception as e:
                print(f"Error minimizing window: {e}")
                self.is_minimized = False

    def create_taskbar_window(self):
        """Create a minimal window to maintain taskbar presence"""
        try:
            self.taskbar_window = tk.Toplevel(self.root)
            self.taskbar_window.title("SafePDF")
            self.taskbar_window.withdraw()  # Hide initially

            # Apply icon to taskbar window BEFORE iconifying
            if self.icon_path:
                try:
                    icon_path = Path(self.icon_path)
                    if icon_path.suffix.lower() == ".ico":
                        self.taskbar_window.iconbitmap(str(icon_path))
                    else:
                        img = tk.PhotoImage(file=str(icon_path))
                        self.taskbar_window.iconphoto(False, img)
                except Exception:
                    logger.debug("Icon could not be set for taskbar window")
                    pass  # Icon setting failed, not critical

            # Set window size and position offscreen
            self.taskbar_window.geometry("200x50+-32000+-32000")

            # Bind close event
            self.taskbar_window.protocol("WM_DELETE_WINDOW", self.close_window)

            # Update to ensure window is ready
            self.taskbar_window.update_idletasks()

            # Make it appear minimized in taskbar
            self.taskbar_window.iconify()

            # NOW bind the restore event AFTER iconifying to avoid immediate trigger
            # Use after() to delay binding slightly
            self.taskbar_window.after(100, lambda: self.taskbar_window.bind("<Map>", self.on_taskbar_restore))

        except Exception as e:
            print(f"Error creating taskbar window: {e}")
            import traceback

            traceback.print_exc()
            self.is_minimized = False

    def on_taskbar_restore(self, event):
        """Handle when user clicks on minimized taskbar icon"""
        # Check if the window is being deiconified (restored from minimized state)
        if self.is_minimized and hasattr(self, "taskbar_window"):
            try:
                state = self.taskbar_window.state()
                if state == "normal":  # Window is being restored
                    self.restore_window()
            except Exception:
                logger.debug("Error in on_taskbar_restore event handler", exc_info=True)
                pass

    def restore_window(self, event=None):
        """Restore the minimized window"""
        if self.is_minimized:
            # Prevent multiple triggers
            self.is_minimized = False

            # Destroy taskbar window first
            if hasattr(self, "taskbar_window") and self.taskbar_window.winfo_exists():
                try:
                    self.taskbar_window.destroy()
                except Exception:
                    logger.debug("Error destroying taskbar window", exc_info=True)
                    pass

            # Restore main window
            self.root.deiconify()
            if self.restore_geometry:
                self.root.geometry(self.restore_geometry)

            # Bring to front
            self.root.lift()
            self.root.focus_force()
            self.root.update_idletasks()

    def close_window(self):
        """Close the window cleanly, applying Zero-Trace log cleanup if enabled."""
        self.controller.cancel_operation()
        try:
            if getattr(self, "zero_trace_exit_var", None) and self.zero_trace_exit_var.get():
                log_path = Path(LOG_FILE_PATH)
                if log_path.exists():
                    with open(log_path, "w", encoding="utf-8"):
                        pass
        except Exception:
            pass
        self.root.quit()

    def create_main_card(self):
        """Create the main card-like container with rounded appearance"""
        # Create outer frame for shadow effect
        shadow_frame = tk.Frame(self.root, bg="#F4F6FB")
        shadow_frame.pack(fill="both", expand=True, padx=6, pady=(4, 6))

        # Create inner card frame with offset for shadow
        self.card_frame = tk.Frame(
            shadow_frame, bg=CommonElements.BG_CARD, bd=0, highlightthickness=1, highlightbackground="#F4F6FB"
        )
        self.card_frame.place(x=2, y=2, relwidth=1, relheight=1, width=-4, height=-4)
        self.card_frame.grid_propagate(False)
        self.card_frame.update_idletasks()

    def _load_svg_icon(self, filename: str, size: int = 18):
        """Render an SVG icon from assets/ into a Tkinter PhotoImage using PyMuPDF."""
        try:
            svg_path = resource_path(f"assets/{filename}")
            if not svg_path.exists():
                return None
            import pymupdf

            Image, ImageTk = _get_pil()
            if not Image or not ImageTk:
                return None

            doc = pymupdf.open(str(svg_path))
            try:
                page = doc[0]
                scale = size / max(1.0, page.rect.width)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
                img = Image.frombytes("RGBA", [pix.width, pix.height], pix.samples)
            finally:
                doc.close()

            photo = ImageTk.PhotoImage(img)
            if not hasattr(self, "_top_svg_icons"):
                self._top_svg_icons = []
            self._top_svg_icons.append(photo)
            return photo
        except Exception:
            return None

    def create_notebook(self):
        """Create the tabbed notebook interface"""
        self.notebook = ttk.Notebook(self.card_frame)
        self.notebook.pack(fill="both", expand=True, padx=0, pady=0)

        # GitKraken-style top-right utility & profile bar
        self.notifications = []
        self._top_svg_icons = []
        self._bell_icon = self._load_svg_icon("notifications.svg", size=18)
        self._gear_icon = self._load_svg_icon("settings.svg", size=18)
        self._account_icon = self._load_svg_icon("account_circle.svg", size=18)

        self.top_right_bar = tk.Frame(self.card_frame, bg=CommonElements.BG_CARD, bd=0)
        self.top_right_bar.place(relx=1.0, x=-10, y=3, anchor="ne")

        # Notification bell container + unread badge
        bell_container = tk.Frame(self.top_right_bar, bg=CommonElements.BG_CARD, bd=0)
        bell_container.pack(side="left", padx=(0, 2))

        self.top_bell_btn = tk.Button(
            bell_container,
            image=self._bell_icon if self._bell_icon else None,
            text="" if self._bell_icon else "🔔",
            command=self._show_notifications_menu,
            font=(CommonElements.FONT, 10),
            bg=CommonElements.BG_CARD,
            fg="#475569",
            bd=0,
            padx=4,
            pady=2,
            cursor="hand2",
            relief=tk.FLAT,
            highlightthickness=0,
        )
        self.top_bell_btn.pack()

        self.top_bell_badge = tk.Label(
            bell_container,
            text="",
            font=(CommonElements.FONT, 7, "bold"),
            bg="#2563eb",
            fg="#ffffff",
            padx=3,
            pady=0,
            bd=0,
        )

        # Settings gear button
        self.top_gear_btn = tk.Button(
            self.top_right_bar,
            image=self._gear_icon if self._gear_icon else None,
            text="" if self._gear_icon else "⚙",
            command=self._open_settings_tab,
            font=(CommonElements.FONT, 11),
            bg=CommonElements.BG_CARD,
            fg="#475569",
            bd=0,
            padx=4,
            pady=2,
            cursor="hand2",
            relief=tk.FLAT,
            highlightthickness=0,
        )
        self.top_gear_btn.pack(side="left", padx=(0, 6))

        # Profile / License pill (avatar icon/monogram + name/tier + dropdown arrow)
        self.top_profile_frame = tk.Frame(
            self.top_right_bar,
            bg="#f1f5f9",
            highlightbackground="#cbd5e1",
            highlightthickness=1,
            cursor="hand2",
        )
        self.top_profile_frame.pack(side="left")

        self.top_avatar_lbl = tk.Label(
            self.top_profile_frame,
            image=self._account_icon if self._account_icon else None,
            text="" if self._account_icon else "SP",
            font=(CommonElements.FONT, 8, "bold"),
            bg="#f1f5f9" if self._account_icon else "#b62020",
            fg="#ffffff",
            pady=1,
        )
        self.top_avatar_lbl.pack(side="left", padx=(4, 4), pady=1)

        self.top_profile_lbl = tk.Label(
            self.top_profile_frame,
            text=f"{self.lang_manager.get('top_plan_free', 'Free Plan')} ▾",
            font=(CommonElements.FONT, 8, "bold"),
            bg="#f1f5f9",
            fg="#0f172a",
            padx=4,
            pady=2,
        )
        self.top_profile_lbl.pack(side="left", padx=(0, 4))

        for widget in (self.top_profile_frame, self.top_avatar_lbl, self.top_profile_lbl):
            widget.bind("<Button-1>", self._show_profile_menu)

        self.refresh_b2b_badge()

    def add_notification(self, title: str, message: str, level: str = "info"):
        """Add an in-app notification and update the bell unread badge."""
        if not hasattr(self, "notifications"):
            self.notifications = []
        entry = {
            "level": level,
            "title": title,
            "message": (message or "").strip().replace("\n", " "),
            "time": datetime.now().strftime("%H:%M"),
            "read": False,
        }
        self.notifications.insert(0, entry)
        self.notifications = self.notifications[:20]
        self._refresh_bell_badge()

    def _refresh_bell_badge(self):
        """Show or hide the unread count badge on the notification bell."""
        if not hasattr(self, "top_bell_badge") or self.top_bell_badge is None:
            return
        unread_items = [n for n in self.notifications if not n["read"]]
        count = len(unread_items)
        if count > 0:
            has_error = any(n["level"] == "error" for n in unread_items)
            badge_text = "9+" if count > 9 else str(count)
            self.top_bell_badge.config(
                text=badge_text,
                bg="#dc2626" if has_error else "#2563eb",
            )
            self.top_bell_badge.place(relx=1.0, y=0, x=0, anchor="ne")
            self.top_bell_badge.lift()
        else:
            self.top_bell_badge.place_forget()

    def _clear_notifications(self):
        """Clear all notifications."""
        self.notifications.clear()
        self._refresh_bell_badge()

    def _show_notifications_menu(self):
        """Show recent notifications dropdown under the bell icon and mark as read."""
        menu = tk.Menu(self.root, tearoff=0)
        if not self.notifications:
            menu.add_command(
                label=self.lang_manager.get("notif_empty", "No notifications yet"),
                state="disabled",
            )
        else:
            icon_map = {"success": "✓", "error": "✕", "info": "ℹ"}
            for item in self.notifications[:8]:
                icon = icon_map.get(item["level"], "ℹ")
                msg_preview = item["message"]
                if len(msg_preview) > 48:
                    msg_preview = msg_preview[:45] + "..."
                label = f"{icon} [{item['time']}] {item['title']}: {msg_preview}" if msg_preview else f"{icon} [{item['time']}] {item['title']}"
                menu.add_command(label=label, state="disabled")
                item["read"] = True
            self._refresh_bell_badge()
            menu.add_separator()
            menu.add_command(
                label=self.lang_manager.get("notif_clear_all", "Clear All Notifications"),
                command=self._clear_notifications,
            )

        try:
            x = self.top_bell_btn.winfo_rootx()
            y = self.top_bell_btn.winfo_rooty() + self.top_bell_btn.winfo_height() + 2
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def _open_settings_tab(self):
        """Switch directly to the application Settings tab."""
        if self.notebook is not None and getattr(self, "app_settings_frame", None) is not None:
            self.notebook.select(self.app_settings_frame)

    def _show_profile_menu(self, event=None):
        """Show GitKraken-style account/license dropdown menu."""
        menu = tk.Menu(self.root, tearoff=0)
        if self.controller.is_pro_activated:
            tier = (getattr(self.controller, "license_tier", None) or "pro").replace("_", " ").upper()
            seats = getattr(self.controller, "license_seats", 1)
            if getattr(self.controller, "is_b2b_license", False):
                org = getattr(self.controller, "license_org_name", None) or "Enterprise"
                status_line = f"B2B: {org} ({seats} seats)"
            else:
                status_line = f"Active: {tier}"
            menu.add_command(label=status_line, state="disabled")
            menu.add_separator()
            menu.add_command(
                label=self.lang_manager.get("menu_manage_license", "Manage License..."),
                command=lambda: self.update_manager.show_pro_dialog(self),
            )
            menu.add_command(
                label=self.lang_manager.get("menu_deactivate_license", "Deactivate License"),
                command=self._confirm_deactivate_license,
            )
        else:
            menu.add_command(
                label=self.lang_manager.get("menu_free_status", "Free Plan (Local Offline)"),
                state="disabled",
            )
            menu.add_separator()
            menu.add_command(
                label=self.lang_manager.get("menu_upgrade_pro", "Upgrade to Pro / B2B..."),
                command=lambda: self.update_manager.show_pro_dialog(self),
            )

        menu.add_separator()
        menu.add_command(
            label=self.lang_manager.get("menu_check_updates", "Check for Updates"),
            command=lambda: self.update_manager.check_for_updates(),
        )
        menu.add_command(
            label=self.lang_manager.get("tab_app_settings", "Settings"),
            command=self._open_settings_tab,
        )

        try:
            x = self.top_profile_frame.winfo_rootx()
            y = self.top_profile_frame.winfo_rooty() + self.top_profile_frame.winfo_height() + 2
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def _confirm_deactivate_license(self):
        """Confirm and deactivate the active Pro/B2B license."""
        if messagebox.askyesno(
            self.lang_manager.get("menu_deactivate_license", "Deactivate License"),
            self.lang_manager.get(
                "confirm_deactivate_license",
                "Are you sure you want to deactivate your license on this device?",
            ),
        ):
            self.controller.deactivate_pro_features()
            self.update_manager.update_pro_ui(self)
            self.add_notification("License", "License deactivated on this device.", level="info")

    def refresh_b2b_badge(self):
        """Update the GitKraken-style top-right profile/license pill."""
        if not hasattr(self, "top_right_bar") or self.top_right_bar is None:
            return
        has_acct_icon = getattr(self, "_account_icon", None) is not None
        if self.controller.is_pro_activated:
            if getattr(self.controller, "is_b2b_license", False):
                org = getattr(self.controller, "license_org_name", None) or "Enterprise"
                initials = "".join(w[0].upper() for w in org.split()[:2]) or "B2"
                if has_acct_icon:
                    self.top_avatar_lbl.config(image=self._account_icon, text="", bg="#f1f5f9")
                else:
                    self.top_avatar_lbl.config(text=initials, bg="#1e293b")
                self.top_profile_lbl.config(text=f"{org} ▾")
            elif getattr(self.controller, "is_lifetime_license", False):
                if has_acct_icon:
                    self.top_avatar_lbl.config(image=self._account_icon, text="", bg="#f1f5f9")
                else:
                    self.top_avatar_lbl.config(text="★", bg="#00b386")
                self.top_profile_lbl.config(
                    text=f"{self.lang_manager.get('plan_lifetime_title', 'Pro Lifetime')} ▾"
                )
            else:
                if has_acct_icon:
                    self.top_avatar_lbl.config(image=self._account_icon, text="", bg="#f1f5f9")
                else:
                    self.top_avatar_lbl.config(text="P", bg="#00b386")
                self.top_profile_lbl.config(
                    text=f"{self.lang_manager.get('plan_annual_title', 'Pro Annual')} ▾"
                )
        else:
            if has_acct_icon:
                self.top_avatar_lbl.config(image=self._account_icon, text="", bg="#f1f5f9")
            else:
                self.top_avatar_lbl.config(text="F", bg="#b62020")
            self.top_profile_lbl.config(
                text=f"{self.lang_manager.get('top_plan_free', 'Free Plan')} ▾"
            )
        self.top_right_bar.lift()

    def create_tabs(self):
        """Create all application tabs with content"""
        # Create tab frames
        self.welcome_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.welcome_frame, text=self.lang_manager.get("tab_welcome", "1. Welcome"))
        self.create_welcome_tab()

        # Tab 2: Select File
        self.file_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.file_frame, text=self.lang_manager.get("tab_file", "2. Select File"))
        self.create_file_tab()

        # Tab 3: Select Operation (defer heavy 26-card grid until first visit)
        self.operation_frame = ttk.Frame(self.notebook)
        self.notebook.add(
            self.operation_frame,
            text=self.lang_manager.get("tab_operation", "3. Select Operation"),
        )
        self._show_operation_loading_placeholder()

        # Tab 4: Adjust Settings
        self.settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(
            self.settings_frame,
            text=self.lang_manager.get("tab_settings", "4. Adjust Settings"),
        )
        self.create_settings_tab()

        # Tab 5: Results
        self.results_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.results_frame, text=self.lang_manager.get("tab_results", "5. Results"))
        self.create_results_tab()

        # Settings
        self.app_settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(
            self.app_settings_frame,
            text=self.lang_manager.get("tab_app_settings", "Settings"),
        )
        self.create_app_settings_tab()

        # Help (built lazily on first visit)
        self.help_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.help_frame, text=self.lang_manager.get("tab_help", "Help"))
        self._help_tab_built = False

        # Operation tab stays accessible from the start so users can choose Operation -> File OR File -> Operation.
        self.notebook.tab(2, state="normal")  # Select Operation
        self.notebook.tab(3, state="disabled")  # Adjust Settings
        self.notebook.tab(4, state="disabled")  # Results

        # Add tooltips to tabs
        self.setup_tab_tooltips()

    def setup_tab_tooltips(self):
        """Setup tooltips for notebook tabs"""
        # Define tooltips for each tab
        tooltips = {
            0: self.lang_manager.get("tooltip_welcome", "Start here - Welcome and introduction to SafePDF") or "",
            1: self.lang_manager.get("tooltip_file", "Select the PDF/JPG file(s) you want to process") or "",
            2: self.lang_manager.get("tooltip_operation", "Choose the PDF operation you want to perform") or "",
            3: self.lang_manager.get("tooltip_settings", "Configure operation-specific settings") or "",
            4: self.lang_manager.get("tooltip_results", "View the results of your PDF operation") or "",
            5: self.lang_manager.get("tooltip_app_settings", "Application settings and preferences") or "",
            6: self.lang_manager.get("tooltip_help", "Help and documentation") or "",
        }

        # Create tooltip window
        self.tooltip_window = None

        def show_tooltip(event, text):
            """Show tooltip on hover"""
            if text is None:
                text = ""

            if not self.tooltip_window:
                self.tooltip_window = tk.Toplevel(self.root)
                self.tooltip_window.wm_overrideredirect(True)
                self.tooltip_window.wm_attributes("-topmost", True)

                self.tooltip_label = tk.Label(
                    self.tooltip_window,
                    text=text,
                    background=CommonElements.BG_COLOR,
                    foreground=CommonElements.FG_COLOR,
                    relief=tk.FLAT,
                    bd=0,
                    font=(CommonElements.FONT, 9),
                    padx=10,
                    pady=5,
                )
                self.tooltip_label.pack()
            else:
                self.tooltip_label.config(text=text)

            x = event.x_root + 15
            y = event.y_root + 10
            self.tooltip_window.wm_geometry(f"+{x}+{y}")

        def hide_tooltip(event):
            """Hide tooltip"""
            if self.tooltip_window:
                self.tooltip_window.destroy()
                self.tooltip_window = None
            self.current_tooltip_index = None

        def move_tooltip(event):
            """Move tooltip to follow cursor"""
            if self.tooltip_window:
                x = event.x_root + 15
                y = event.y_root + 10
                self.tooltip_window.wm_geometry(f"+{x}+{y}")

        # Bind mouse events to notebook tabs
        try:
            self.notebook.bind(
                "<Motion>",
                lambda e: self.check_tab_hover(e, tooltips, show_tooltip, hide_tooltip, move_tooltip),
            )
            self.notebook.bind("<Leave>", hide_tooltip)
        except Exception as e:
            logger.debug(f"Could not setup tab tooltips: {e}")

    def check_tab_hover(self, event, tooltips, show_func, hide_func, move_func):
        """Check which tab is being hovered"""
        try:
            tab_id = self.notebook.identify(event.x, event.y)
            if tab_id:
                tab_index = self.notebook.index("@%d,%d" % (event.x, event.y))
                if tab_index in tooltips:
                    if tab_index != self.current_tooltip_index:
                        self.current_tooltip_index = tab_index
                        show_func(event, tooltips[tab_index])
                    else:
                        move_func(event)
                    return
            hide_func(event)
        except Exception:
            hide_func(event)

    def create_welcome_tab(self):
        """Create the welcome tab content"""
        # Create a frame for the HTML content
        html_frame = tk.Frame(self.welcome_frame, bg="#ffffff")
        html_frame.pack(fill="both", expand=True, padx=10, pady=10)

        try:
            # Try to load HTML content using tkhtml or webview
            from tkinter import html

            html_widget = html.HTMLWidget(html_frame)
            html_widget.pack(fill="both", expand=True)

            html_widget.config(state="disabled")

            # Load the HTML file from the moved `text/` folder, prefer localized version
            lang_code = CommonElements.SELECTED_LANGUAGE or "en"
            try:
                # Allow controller override if it exposes a language_var with a code-like value
                lang_var = getattr(self.controller, "language_var", None)
                if lang_var and hasattr(lang_var, "get"):
                    v = lang_var.get()
                    if v and isinstance(v, str) and len(v) <= 5:
                        lang_code = v
            except Exception:
                lang_code = CommonElements.SELECTED_LANGUAGE or "en"

            candidates = [
                resource_path(f"text/{lang_code}/welcome_content.html"),
                resource_path("text/welcome_content.html"),
            ]
            html_content = None
            for p in candidates:
                try:
                    if p.exists():
                        with open(str(p), "r", encoding="utf-8") as f:
                            html_content = f.read()
                            break
                except Exception:
                    html_content = None

            if html_content:
                html_widget.set_html(html_content)
            else:
                raise FileNotFoundError("No welcome HTML content available")

        except ImportError:
            # Fallback to text-based content if HTML widget is not available
            self.create_fallback_welcome_content(html_frame)

    def create_fallback_welcome_content(self, parent_frame):
        """Create fallback text-based welcome content with formatting"""
        # Use tk.Text instead of ScrolledText to avoid scrollbar
        welcome_text = tk.Text(
            parent_frame,
            wrap=tk.WORD,
            width=60,
            height=15,
            state=tk.DISABLED,
            font=(CommonElements.FONT, CommonElements.FONT_SIZE),
            bg=CommonElements.TEXT_BG,
            fg=CommonElements.TEXT_FG,
            borderwidth=0,
            highlightthickness=0,
        )
        welcome_text.pack(fill="both", expand=True)

        # Enable text insertion
        welcome_text.config(state=tk.NORMAL)

        # Load and format welcome content
        welcome_content = self.load_welcome_content()
        welcome_text.insert("1.0", welcome_content)

        # Add text formatting
        self.format_welcome_text(welcome_text)

        # Make text read-only
        welcome_text.config(state=tk.DISABLED)

    def load_welcome_content(self):
        """Load welcome content from text file or use fallback"""
        try:
            # Prefer localized welcome text under text/<lang>/welcome_content.txt
            lang_code = CommonElements.SELECTED_LANGUAGE or "en"
            try:
                lang_var = getattr(self.controller, "language_var", None)
                if lang_var and hasattr(lang_var, "get"):
                    v = lang_var.get()
                    if v and isinstance(v, str) and len(v) <= 5:
                        lang_code = v
            except Exception:
                lang_code = CommonElements.SELECTED_LANGUAGE or "en"

            candidates = [
                resource_path(f"text/{lang_code}/welcome_content.txt"),
                resource_path("text/welcome_content.txt"),
            ]
            for welcome_txt_path in candidates:
                try:
                    if welcome_txt_path.exists():
                        with open(str(welcome_txt_path), "r", encoding="utf-8") as f:
                            content = f.read()
                            # Replace {VERSION} placeholder with actual version
                            content = content.replace("{VERSION}", f"v{SAFEPDF_VERSION}")
                            return content
                except Exception:
                    logger.debug(f"Error reading welcome file {welcome_txt_path}", exc_info=True)
                    continue
        except Exception:
            logger.debug("Error loading welcome content from file", exc_info=True)
            pass  # File not found, use fallback

        # Fallback content if file doesn't exist
        return "Welcome to SafePDF!\n\nThis application helps you perform various PDF operations."

    def format_welcome_text(self, text_widget):
        """Apply lightweight, modern formatting to the welcome text."""
        text_widget.tag_configure(
            "title",
            foreground=CommonElements.RED_COLOR,
            font=(CommonElements.FONT, 15, "bold"),
            justify="center",
            spacing3=12,
        )
        for tag in ("update_link", "web_link"):
            text_widget.tag_configure(
                tag,
                foreground=CommonElements.URL_COLOR,
                underline=True,
                font=(CommonElements.FONT, 10, "bold"),
            )

        content = text_widget.get("1.0", "end-1c")

        def tag_line(marker, tag, handler=None):
            if not marker:
                return
            idx = content.find(marker)
            if idx == -1:
                return
            line_end = content.find("\n", idx)
            if line_end == -1:
                line_end = len(content)
            text_widget.tag_add(tag, f"1.0+{idx}c", f"1.0+{line_end}c")
            if handler:
                text_widget.tag_bind(tag, "<Button-1>", handler)
                text_widget.tag_bind(tag, "<Enter>", lambda e: text_widget.config(cursor="hand2"))
                text_widget.tag_bind(tag, "<Leave>", lambda e: text_widget.config(cursor=""))

        # Title = first line.
        try:
            first_line = content.splitlines()[0] if content else ""
            if first_line:
                text_widget.tag_add("title", "1.0", f"1.0+{len(first_line)}c")
        except Exception:
            pass

        # Links.
        tag_line(
            self.lang_manager.get("check_for_updates", "Check for Updates"),
            "update_link",
            self.update_manager.check_for_updates,
        )
        tag_line("safepdf.de", "web_link", lambda e: open_url("https://safepdf.de"))

    def create_file_tab(self):
        """Create the file selection tab with a compact drop zone and a large preview."""
        main_frame = ttk.Frame(self.file_frame, style="TFrame")
        main_frame.pack(fill="both", expand=True, padx=20, pady=12)

        # Pack bottom action bar FIRST so "Load File from Disk" is never pushed off-screen
        action_frame = ttk.Frame(main_frame, style="TFrame")
        action_frame.pack(side="bottom", fill="x", pady=(4, 0))

        self.or_label = ttk.Label(action_frame, text=self.lang_manager.get("or_label", "or"), style="TLabel")
        self.or_label.pack(pady=(0, 4))
        self.browse_btn = ttk.Button(
            action_frame,
            text=self.lang_manager.get("btn_load_file", "Load File from Disk"),
            command=self.browse_file,
            style="Accent.TButton",
        )
        self.browse_btn.pack(pady=(0, 2))
        self.file_local_note_label = ttk.Label(
            action_frame,
            text=self.lang_manager.get(
                "file_local_privacy_note",
                "Files stay on this device — processed 100% locally.",
            ),
            font=(CommonElements.FONT, 8),
            foreground="#64748b",
        )
        self.file_local_note_label.pack(pady=(2, 0))

        # Horizontal layout for drop zone and preview
        self.file_tab_container = tk.Frame(main_frame, bg=CommonElements.TEXT_BG)
        self.file_tab_container.pack(fill="both", expand=True, pady=(0, 6))
        self._preview_current_width = 320
        self._preview_anim_id = None

        # Right: PDF preview (expands smoothly when a file is selected)
        preview_frame = tk.Frame(self.file_tab_container, bg=CommonElements.TEXT_BG, relief=tk.FLAT, bd=0)
        preview_frame.pack(side="right", fill="y", padx=(16, 0), pady=(0, 4))

        preview_header = tk.Frame(preview_frame, bg=CommonElements.TEXT_BG, bd=0)
        preview_header.pack(fill="x", pady=(0, 6))

        self.preview_label = tk.Label(
            preview_header,
            text=self.lang_manager.get("preview", "Preview:"),
            font=(CommonElements.FONT, 10, "bold"),
            bg=CommonElements.TEXT_BG,
            fg=CommonElements.FG_TEXT,
            anchor="w",
        )
        self.preview_label.pack(side="left", fill="x", expand=True)

        self.preview_zoom_btn = tk.Button(
            preview_header,
            text="🔍",
            command=self._open_preview_zoom,
            font=(CommonElements.FONT, 10),
            bg="#e2e8f0",
            fg="#0f172a",
            bd=0,
            padx=7,
            pady=1,
            cursor="hand2",
            relief=tk.FLAT,
            state="disabled",
        )
        self.preview_zoom_btn.pack(side="right")

        self.pdf_preview_canvas = tk.Canvas(
            preview_frame,
            width=320,
            height=320,
            bg=CommonElements.BG_FRAME,
            bd=0,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#cbd5e1",
            cursor="hand2",
        )
        self.pdf_preview_canvas.pack(anchor="n", fill="both", expand=True)
        self.pdf_preview_canvas.bind("<Button-1>", self._open_preview_zoom)
        self.pdf_preview_canvas.bind("<Motion>", self._on_preview_motion)
        self.pdf_preview_canvas.bind("<Leave>", self._hide_preview_loupe)
        self.pdf_preview_image = None
        self._preview_hires_pil = None
        self._preview_disp_box = None
        self._preview_loupe = None
        self._preview_loupe_label = None

        # Left: compact drop zone
        drop_frame = tk.Frame(self.file_tab_container, bg=CommonElements.TEXT_BG, relief=tk.FLAT, bd=0)
        drop_frame.pack(side="left", fill="both", expand=True, pady=(0, 4))

        self.drop_canvas = tk.Canvas(drop_frame, bg=CommonElements.TEXT_BG, highlightthickness=0, relief=tk.FLAT)
        self.drop_canvas.pack(fill="both", expand=True)

        self.drop_label = tk.Label(
            self.drop_canvas,
            text=self.lang_manager.get("drop_pdf_file", "📄 Drop PDF or Image (JPG/PNG) Here\n\nClick to browse") or "",
            relief=tk.FLAT,
            bd=0,
            bg=CommonElements.TEXT_BG,
            font=(CommonElements.FONT, 11, "bold"),
            height=5,
            wraplength=260,
            justify="center",
            cursor="hand2",
            fg=CommonElements.RED_COLOR,
        )
        self.drop_label.bind("<Button-1>", self.browse_file)
        self._draw_dashed_border()
        drop_frame.bind("<Configure>", lambda e: self._draw_dashed_border())
        self.drop_canvas.bind("<Configure>", lambda e: self._draw_dashed_border())
        self.setup_drag_drop()

        self.update_file_tab_ui()

    def _animate_file_tab_layout(self, file_selected: bool, pdf_path=None):
        """Smoothly animate preview expansion and drop-zone shrinking when a file is selected."""
        if not hasattr(self, "pdf_preview_canvas") or not self.pdf_preview_canvas:
            return
        if getattr(self, "_preview_anim_id", None) is not None:
            try:
                self.root.after_cancel(self._preview_anim_id)
            except Exception:
                pass
            self._preview_anim_id = None

        container_w = 0
        if getattr(self, "file_tab_container", None):
            container_w = self.file_tab_container.winfo_width()
        if container_w <= 100:
            container_w = 1040

        target_w = max(540, int(container_w * 0.64)) if file_selected else 320
        start_w = getattr(self, "_preview_current_width", 320)
        if (
            (getattr(self, "reduce_motion_var", None) and self.reduce_motion_var.get())
            or abs(target_w - start_w) < 6
        ):
            self._preview_current_width = target_w
            self.pdf_preview_canvas.config(width=target_w)
            self._draw_dashed_border()
            return

        total_steps = 12
        state = {"step": 0}

        def tick():
            state["step"] += 1
            t = state["step"] / total_steps
            # Ease-out cubic for smooth deceleration
            eased = 1.0 - ((1.0 - t) ** 3)
            cur_w = int(start_w + (target_w - start_w) * eased)
            self._preview_current_width = cur_w
            try:
                self.pdf_preview_canvas.config(width=cur_w)
                self._draw_dashed_border()
            except Exception:
                self._preview_anim_id = None
                return

            if state["step"] < total_steps:
                self._preview_anim_id = self.root.after(15, tick)
            else:
                self._preview_anim_id = None
                if file_selected and pdf_path:
                    self.show_pdf_preview(pdf_path, animate=False)

        self._preview_anim_id = self.root.after(10, tick)

    def show_pdf_preview(self, pdf_path, animate: bool = True):
        """Render a preview for the selected PDF/JPG on the file and settings tabs.

        The image is scaled to fit whatever size each preview canvas currently
        has, so it stays fully visible when the window is resized.
        """
        if animate:
            self._animate_file_tab_layout(bool(pdf_path), pdf_path)
        # (canvas, image attribute name, default width, default height)
        targets = [
            (getattr(self, "pdf_preview_canvas", None), "pdf_preview_image", 340, 430),
            (getattr(self, "settings_preview_canvas", None), "settings_preview_image", 240, 320),
        ]
        targets = [t for t in targets if t[0] is not None]

        for canvas, _, _, _ in targets:
            canvas.delete("all")

        def canvas_size(canvas, dw, dh):
            w = canvas.winfo_width()
            h = canvas.winfo_height()
            if w <= 1 or h <= 1:
                return dw, dh
            return w, h

        def draw_placeholder(text):
            for canvas, _, dw, dh in targets:
                w, h = canvas_size(canvas, dw, dh)
                canvas.create_text(
                    w // 2,
                    h // 2,
                    text=text,
                    fill="#888",
                    font=(CommonElements.FONT, 10),
                    width=max(40, w - 24),
                    justify="center",
                )

        def _release_hires_preview():
            old_hires = getattr(self, "_preview_hires_pil", None)
            self._preview_hires_pil = None
            if old_hires is not None:
                try:
                    old_hires.close()
                except Exception:
                    pass

        if not pdf_path:
            _release_hires_preview()
            self._preview_disp_box = None
            self.pdf_preview_image = None
            self.settings_preview_image = None
            self._hide_preview_loupe()
            if hasattr(self, "preview_label") and self.preview_label:
                self.preview_label.config(text=self.lang_manager.get("preview", "Preview:"))
            if hasattr(self, "preview_zoom_btn") and self.preview_zoom_btn:
                self.preview_zoom_btn.config(state="disabled")
            draw_placeholder(self.lang_manager.get("preview_no_file_selected", "No file\nselected"))
            return

        # Show selected filename in the preview header
        if hasattr(self, "preview_label") and self.preview_label:
            fname = os.path.basename(str(pdf_path))
            if len(fname) > 24:
                fname = fname[:21] + "..."
            extra = len(getattr(self.controller, "selected_files", [])) - 1
            suffix = f" (+{extra})" if extra > 0 else ""
            base_lbl = self.lang_manager.get("preview", "Preview:")
            self.preview_label.config(text=f"{base_lbl} {fname}{suffix}")
        if hasattr(self, "preview_zoom_btn") and self.preview_zoom_btn:
            self.preview_zoom_btn.config(state="normal")

        base_img = None
        try:
            pdf_path = str(Path(pdf_path))
            if not Path(pdf_path).exists():
                raise FileNotFoundError(pdf_path)

            Image, ImageTk = _get_pil()
            if not Image or not ImageTk:
                raise ImportError("Pillow is not available")
            if not targets:
                return

            sized_targets = [(canvas, attr, *canvas_size(canvas, dw, dh)) for canvas, attr, dw, dh in targets]
            has_main_preview = any(canvas is getattr(self, "pdf_preview_canvas", None) for canvas, _, _, _ in sized_targets)
            max_w = max(w for _, _, w, _ in sized_targets)
            max_h = max(h for _, _, _, h in sized_targets)

            is_image = Path(pdf_path).suffix.lower() in getattr(
                self.controller, "IMAGE_EXTENSIONS", (".jpg", ".jpeg", ".png", ".webp", ".bmp")
            )
            is_word = Path(pdf_path).suffix.lower() in getattr(
                self.controller, "WORD_EXTENSIONS", (".docx", ".doc")
            )
            if is_word:
                if hasattr(self, "preview_zoom_btn") and self.preview_zoom_btn:
                    self.preview_zoom_btn.config(state="disabled")
                self._preview_disp_box = None
                self.pdf_preview_image = None
                self.settings_preview_image = None
                draw_placeholder(
                    self.lang_manager.get(
                        "preview_docx_ready",
                        "Word Document (.docx / .doc)\n\nReady to convert to PDF offline",
                    )
                )
                return

            rotate = getattr(self.controller, "selected_operation", None) == "rotate"

            if is_image:
                with Image.open(pdf_path) as raw_img:
                    base_img = raw_img.copy()
            else:
                # Render page ONCE and reuse across both preview canvases
                import pypdfium2 as pdfium

                pdf = pdfium.PdfDocument(pdf_path)
                page = None
                try:
                    if len(pdf) < 1:
                        raise ValueError("Empty PDF")
                    page = pdf[0]
                    base_scale = min(max_w / max(1.0, page.get_width()), max_h / max(1.0, page.get_height())) * 0.95
                    render_scale = min(4.0, base_scale * 2.2) if has_main_preview else max(0.2, base_scale)
                    base_img = page.render(scale=render_scale).to_pil()
                finally:
                    if page is not None:
                        try:
                            page.close()
                        except Exception:
                            pass
                    try:
                        pdf.close()
                    except Exception:
                        pass

            if rotate:
                try:
                    angle_str = self.rotation_var.get()
                    if angle_str:
                        rotated = base_img.rotate(-int(angle_str), expand=True)
                        base_img.close()
                        base_img = rotated
                except Exception:
                    pass

            _release_hires_preview()
            if has_main_preview:
                self._preview_hires_pil = base_img

            for canvas, attr, w, h in sized_targets:
                is_main_preview = canvas is getattr(self, "pdf_preview_canvas", None)
                thumb_img = base_img.copy()
                try:
                    thumb_img.thumbnail((max(1, w - 10), max(1, h - 10)), Image.LANCZOS)
                    if is_main_preview:
                        self._preview_disp_box = (
                            (w - thumb_img.width) // 2,
                            (h - thumb_img.height) // 2,
                            max(1, thumb_img.width),
                            max(1, thumb_img.height),
                        )
                    preview_img = ImageTk.PhotoImage(thumb_img)
                finally:
                    try:
                        thumb_img.close()
                    except Exception:
                        pass
                setattr(self, attr, preview_img)
                canvas.create_image(w // 2, h // 2, image=preview_img)

            if not has_main_preview and base_img is not None:
                try:
                    base_img.close()
                except Exception:
                    pass

        except Exception:
            if base_img is not None and base_img is not getattr(self, "_preview_hires_pil", None):
                try:
                    base_img.close()
                except Exception:
                    pass
            _release_hires_preview()
            self._preview_disp_box = None
            self._hide_preview_loupe()
            draw_placeholder(self.lang_manager.get("preview_unavailable", "Preview\nUnavailable"))

    def _hide_preview_loupe(self, event=None):
        """Hide the floating hover magnifier lens and release its last frame."""
        lbl = getattr(self, "_preview_loupe_label", None)
        if lbl is not None:
            try:
                lbl.config(image="")
                lbl._loupe_img = None
            except Exception:
                pass
        loupe = getattr(self, "_preview_loupe", None)
        if loupe is not None:
            try:
                loupe.withdraw()
            except Exception:
                pass

    def _on_preview_motion(self, event):
        """Show an e-commerce style interactive magnifier lens following the mouse over the preview."""
        hires = getattr(self, "_preview_hires_pil", None)
        box = getattr(self, "_preview_disp_box", None)
        if hires is None or box is None:
            self._hide_preview_loupe()
            return

        x0, y0, dw, dh = box
        if not (x0 <= event.x <= x0 + dw and y0 <= event.y <= y0 + dh):
            self._hide_preview_loupe()
            return

        now = time.monotonic()
        if now - getattr(self, "_last_loupe_ts", 0.0) < 0.025:
            return
        self._last_loupe_ts = now

        Image, ImageTk = _get_pil()
        if not Image or not ImageTk:
            return

        rx = (event.x - x0) / dw
        ry = (event.y - y0) / dh
        hx = int(rx * hires.width)
        hy = int(ry * hires.height)

        lens_size = 210
        half = lens_size // 2
        left = max(0, min(hires.width - lens_size, hx - half))
        top = max(0, min(hires.height - lens_size, hy - half))
        right = min(hires.width, left + lens_size)
        bottom = min(hires.height, top + lens_size)
        crop = hires.crop((left, top, right, bottom))
        try:
            if crop.size != (lens_size, lens_size):
                resized = crop.resize((lens_size, lens_size), Image.BILINEAR)
                crop.close()
                crop = resized
            photo = ImageTk.PhotoImage(crop)
        finally:
            try:
                crop.close()
            except Exception:
                pass
        loupe = getattr(self, "_preview_loupe", None)
        if loupe is None or not loupe.winfo_exists():
            loupe = tk.Toplevel(self.root)
            loupe.wm_overrideredirect(True)
            loupe.attributes("-topmost", True)
            frame = tk.Frame(loupe, bg="#0f172a", padx=2, pady=2)
            frame.pack()
            lbl = tk.Label(frame, bd=0, bg="#ffffff")
            lbl.pack()
            self._preview_loupe = loupe
            self._preview_loupe_label = lbl

        self._preview_loupe_label.config(image=photo)
        self._preview_loupe_label._loupe_img = photo

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        lx = event.x_root + 22
        if lx + lens_size + 10 > screen_w:
            lx = event.x_root - lens_size - 22
        ly = max(10, min(screen_h - lens_size - 20, event.y_root - half))
        loupe.geometry(f"+{lx}+{ly}")
        loupe.deiconify()

    def _open_preview_zoom(self, event=None):
        """Open a magnified preview modal with page navigation and zoom controls."""
        pdf_path = getattr(self.controller, "selected_file", None)
        if not pdf_path or not Path(pdf_path).exists():
            return

        Image, ImageTk = _get_pil()
        if not Image or not ImageTk:
            return

        pal = self._resolve_theme_palette()
        zoom_bg = pal["bg_main"]
        zoom_bar_bg = pal["bg_card"]
        zoom_fg = pal["fg_text"]
        zoom_muted = pal["muted_text"]
        zoom_border = pal["border"]
        btn_bg = pal["secondary_button_bg"]
        btn_active = pal["secondary_button_active"]
        btn_fg = pal["button_fg"]

        zoom_dlg = tk.Toplevel(self.root)
        zoom_dlg.title(f"Preview — {os.path.basename(pdf_path)}")
        zoom_dlg.transient(self.root)
        zoom_dlg.geometry("760x820")
        zoom_dlg.configure(bg=zoom_bg)
        if hasattr(self, "update_manager") and hasattr(self.update_manager, "_apply_window_icon"):
            self.update_manager._apply_window_icon(zoom_dlg)

        # Top info & controls bar
        top_bar = tk.Frame(
            zoom_dlg,
            bg=zoom_bar_bg,
            highlightbackground=zoom_border,
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text=str(pdf_path),
            font=(CommonElements.FONT, 9),
            bg=zoom_bar_bg,
            fg=zoom_fg,
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        state = {"page": 0, "total": 1, "zoom": 1.4, "pdf_doc": None}
        is_image = Path(pdf_path).suffix.lower() in getattr(
            self.controller, "IMAGE_EXTENSIONS", (".jpg", ".jpeg", ".png", ".webp", ".bmp")
        )

        if not is_image:
            import pypdfium2 as pdfium

            state["pdf_doc"] = pdfium.PdfDocument(str(pdf_path))
            state["total"] = max(1, len(state["pdf_doc"]))

        ctrl_bar = tk.Frame(zoom_dlg, bg=zoom_bg, padx=12, pady=8)
        ctrl_bar.pack(fill="x")

        page_lbl = tk.Label(ctrl_bar, text="", font=(CommonElements.FONT, 9, "bold"), bg=zoom_bg, fg=zoom_fg)
        zoom_lbl = tk.Label(ctrl_bar, text="", font=(CommonElements.FONT, 9), bg=zoom_bg, fg=zoom_muted)

        # Scrollable canvas
        canvas_frame = tk.Frame(zoom_dlg, bg=zoom_bg)
        canvas_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        vbar = ttk.Scrollbar(canvas_frame, orient="vertical")
        hbar = ttk.Scrollbar(canvas_frame, orient="horizontal")
        z_canvas = tk.Canvas(
            canvas_frame,
            bg=pal["bg_frame"],
            yscrollcommand=vbar.set,
            xscrollcommand=hbar.set,
            highlightthickness=1,
            highlightbackground=zoom_border,
        )
        vbar.config(command=z_canvas.yview)
        hbar.config(command=z_canvas.xview)
        vbar.pack(side="right", fill="y")
        hbar.pack(side="bottom", fill="x")
        z_canvas.pack(side="left", fill="both", expand=True)

        def _cleanup_zoom():
            pdf_doc = state.get("pdf_doc")
            state["pdf_doc"] = None
            if pdf_doc is not None:
                try:
                    pdf_doc.close()
                except Exception:
                    pass
            try:
                z_canvas._zoom_img = None
            except Exception:
                pass

        zoom_dlg.protocol("WM_DELETE_WINDOW", lambda: (_cleanup_zoom(), zoom_dlg.destroy()))
        zoom_dlg.bind("<Destroy>", lambda e: _cleanup_zoom() if e.widget is zoom_dlg else None)

        def render_zoom():
            z_canvas.delete("all")
            img = None
            try:
                if is_image:
                    with Image.open(str(pdf_path)) as raw_img:
                        w, h = raw_img.size
                        img = raw_img.resize(
                            (max(1, int(w * state["zoom"])), max(1, int(h * state["zoom"]))), Image.BILINEAR
                        )
                else:
                    pdf_doc = state.get("pdf_doc")
                    if pdf_doc is None:
                        return
                    page = None
                    try:
                        page = pdf_doc[state["page"]]
                        img = page.render(scale=state["zoom"]).to_pil()
                    finally:
                        if page is not None:
                            try:
                                page.close()
                            except Exception:
                                pass

                img_w, img_h = img.width, img.height
                tk_img = ImageTk.PhotoImage(img)
                z_canvas._zoom_img = tk_img
                z_canvas.create_image(12, 12, anchor="nw", image=tk_img)
                z_canvas.config(scrollregion=(0, 0, img_w + 24, img_h + 24))
                page_lbl.config(text=f"Page {state['page'] + 1} / {state['total']}")
                zoom_lbl.config(text=f"{int(state['zoom'] * 100)}%")
            finally:
                if img is not None:
                    try:
                        img.close()
                    except Exception:
                        pass

        def prev_page():
            if state["page"] > 0:
                state["page"] -= 1
                render_zoom()

        def next_page():
            if state["page"] < state["total"] - 1:
                state["page"] += 1
                render_zoom()

        def zoom_in():
            state["zoom"] = min(4.0, round(state["zoom"] + 0.25, 2))
            render_zoom()

        def zoom_out():
            state["zoom"] = max(0.5, round(state["zoom"] - 0.25, 2))
            render_zoom()

        btn_opts = {
            "font": (CommonElements.FONT, 9, "bold"),
            "bg": btn_bg,
            "fg": btn_fg,
            "activebackground": btn_active,
            "activeforeground": btn_fg,
            "bd": 0,
            "padx": 10,
            "pady": 4,
            "cursor": "hand2",
            "relief": tk.FLAT,
        }
        tk.Button(ctrl_bar, text="◀", command=prev_page, **btn_opts).pack(side="left")
        page_lbl.pack(side="left", padx=8)
        tk.Button(ctrl_bar, text="▶", command=next_page, **btn_opts).pack(side="left")

        tk.Button(ctrl_bar, text="+", command=zoom_in, **btn_opts).pack(side="right")
        zoom_lbl.pack(side="right", padx=8)
        tk.Button(ctrl_bar, text="−", command=zoom_out, **btn_opts).pack(side="right")

        render_zoom()

    def update_file_tab_ui(self):
        """Update file tab UI based on selected operation while preserving compatible loaded files."""
        if not hasattr(self, "drop_label") or not self.drop_label:
            return

        existing_files = list(getattr(self.controller, "selected_files", []) or [])
        op = self.controller.selected_operation
        img_exts = getattr(self.controller, "IMAGE_EXTENSIONS", (".jpg", ".jpeg", ".png", ".webp", ".bmp"))
        word_exts = getattr(self.controller, "WORD_EXTENSIONS", (".docx", ".doc"))
        if existing_files:
            if op == "jpg_to_pdf":
                compatible = [f for f in existing_files if f.lower().endswith(img_exts) and os.path.exists(f)]
            elif op == "word_to_pdf":
                compatible = [f for f in existing_files if f.lower().endswith(word_exts) and os.path.exists(f)]
            else:
                compatible = [f for f in existing_files if f.lower().endswith(".pdf") and os.path.exists(f)]

            if compatible:
                self.controller.selected_files = compatible
                self.controller.selected_file = compatible[0]
                self.update_file_display()
                self._sync_operation_availability()
                if self.notebook is not None:
                    can_settings = len(compatible) >= 2 if op == "merge" else True
                    self.notebook.tab(3, state="normal" if can_settings else "disabled")
                self.update_navigation_buttons()
                return
            else:
                self.controller.selected_files = []
                self.controller.selected_file = None
                self._sync_operation_availability()

        if op == "merge":
            self.drop_label.config(text=self.lang_manager.get("drop_pdf_files", "📄 Drop PDF Files Here!"))
        elif op == "jpg_to_pdf":
            self.drop_label.config(
                text=self.lang_manager.get("drop_jpg_file", "🖼️ Drop Image (JPG / PNG) Here\n\nClick to browse")
            )
        elif op == "word_to_pdf":
            self.drop_label.config(
                text=self.lang_manager.get("drop_docx_file", "📝 Drop Word Document (.docx / .doc) Here\n\nClick to browse")
            )
        else:
            self.drop_label.config(
                text=self.lang_manager.get("drop_pdf_file", "📄 Drop PDF, Image, or Word File Here\n\nClick to browse")
            )
        self.update_navigation_buttons()

    def setup_drag_drop(self):
        """Setup drag and drop with lazy loading"""
        if self._dnd_loaded:
            return

        DND_FILES = _get_tkinterdnd()
        if DND_FILES and hasattr(self, "drop_canvas") and self.drop_canvas:
            try:
                self.drop_canvas.drop_target_register(DND_FILES)
                self.drop_canvas.dnd_bind("<<Drop>>", self.handle_drop)
                self.drop_canvas.dnd_bind("<<DragEnter>>", self.on_drag_enter)
                self.drop_canvas.dnd_bind("<<DragLeave>>", self.on_drag_leave)
                self._dnd_loaded = True
            except Exception:
                logger.debug("Error setting up drag and drop", exc_info=True)
                pass

    def _load_operation_image(self, img_path: str, grayscale: bool = False, bg_hex: str = None):
        """Load operation images with lazy PIL loading, in-memory cache, and optional soft-blurred grayscale variant."""
        cache = getattr(self, "_op_icon_cache", None)
        cache_key = (img_path, bool(grayscale), bg_hex or "")
        if cache is not None and cache_key in cache:
            return cache[cache_key]

        if not self._pil_loaded:
            Image, ImageTk = _get_pil()
            if not Image or not ImageTk:
                return None
            self._pil_loaded = True
        else:
            Image, ImageTk = _get_pil()

        abs_img_path = resource_path(img_path)
        try:
            if abs_img_path.exists():
                with Image.open(str(abs_img_path)) as raw:
                    img = raw.convert("RGBA")
                max_size = 34
                img.thumbnail((max_size, max_size), Image.LANCZOS)
                if grayscale:
                    from PIL import ImageFilter, ImageOps

                    r, g, b, a = img.split()
                    gray = ImageOps.grayscale(Image.merge("RGB", (r, g, b)))
                    dim_a = a.point(lambda p: int(p * 0.35))
                    soft = Image.merge("RGBA", (gray, gray, gray, dim_a)).filter(ImageFilter.GaussianBlur(radius=0.8))
                    if bg_hex and bg_hex.startswith("#") and len(bg_hex) == 7:
                        bg_rgb = tuple(int(bg_hex[k : k + 2], 16) for k in (1, 3, 5))
                        backdrop = Image.new("RGBA", soft.size, bg_rgb + (255,))
                        soft = Image.alpha_composite(backdrop, soft)
                        backdrop.close()
                    img.close()
                    img = soft
                photo = ImageTk.PhotoImage(img)
                img.close()
                if cache is not None:
                    cache[cache_key] = photo
                return photo
        except Exception:
            logger.debug(f"Error loading operation image: {img_path}", exc_info=True)
            pass
        return None

    def _draw_dashed_border(self):
        """Draw a refined 1px dashed rectangle inset inside drop_canvas so all 4 edges stay crisp."""
        try:
            if not hasattr(self, "drop_canvas") or not self.drop_canvas:
                return

            self.drop_canvas.delete("border")
            self.drop_canvas.delete("label")

            width = self.drop_canvas.winfo_width()
            height = self.drop_canvas.winfo_height()

            if width <= 8 or height <= 8:
                self.drop_canvas.after(15, self._draw_dashed_border)
                return

            pal = self._resolve_theme_palette()
            border_color = "#3b4656" if pal.get("theme") == "dark" else "#cbd5e1"
            inset = 4

            self.drop_canvas.create_rectangle(
                inset,
                inset,
                width - inset,
                height - inset,
                outline=border_color,
                width=1,
                dash=(5, 4),
                tags="border",
            )

            # Position the label in the center
            if hasattr(self, "drop_label") and self.drop_label:
                self.drop_canvas.create_window(width // 2, height // 2, window=self.drop_label, tags="label")

        except Exception as e:
            logger.debug(f"Error drawing dashed border: {e}", exc_info=True)

    def _update_canvas_border_color(self, color):
        """Update the color of the dashed border on the canvas"""
        try:
            if hasattr(self, "drop_canvas") and self.drop_canvas:
                self.drop_canvas.itemconfig("border", outline=color)
        except Exception as e:
            logger.debug(f"Error updating canvas border color: {e}", exc_info=True)

    def _stop_operation_spinner(self):
        """Stop any running Operations tab loading spinner animation."""
        after_id = getattr(self, "_op_spinner_after_id", None)
        self._op_spinner_after_id = None
        if after_id and getattr(self, "root", None):
            try:
                self.root.after_cancel(after_id)
            except Exception:
                pass

    def _tick_operation_spinner(self):
        """Advance the Operations tab dynamic loading ring arc."""
        canvas = getattr(self, "_op_spinner_canvas", None)
        if canvas is None or not getattr(self, "_operation_tab_building", False):
            self._op_spinner_after_id = None
            return
        try:
            if not canvas.winfo_exists():
                self._op_spinner_after_id = None
                return
            self._op_spinner_angle = (getattr(self, "_op_spinner_angle", 0) - 28) % 360
            canvas.itemconfig("spinner_arc", start=self._op_spinner_angle)
            self._op_spinner_after_id = self.root.after(35, self._tick_operation_spinner)
        except Exception:
            self._op_spinner_after_id = None

    def _show_operation_loading_placeholder(self):
        """Show a lightweight dynamic spinner view until the Operations cards finish building."""
        self._stop_operation_spinner()
        if getattr(self, "operation_frame", None) is None:
            return
        for child in self.operation_frame.winfo_children():
            try:
                child.destroy()
            except Exception:
                pass

        pal = self._resolve_theme_palette()
        wrapper = tk.Frame(self.operation_frame, bg=pal["bg_main"])
        wrapper.pack(fill="both", expand=True)

        center = tk.Frame(wrapper, bg=pal["bg_main"])
        center.place(relx=0.5, rely=0.46, anchor="center")

        track_color = "#334155" if pal.get("theme") == "dark" else "#e2e8f0"
        accent_color = pal.get("accent") or CommonElements.RED_COLOR
        spinner = tk.Canvas(center, width=48, height=48, bg=pal["bg_main"], highlightthickness=0, bd=0)
        spinner.pack(pady=(0, 12))
        spinner.create_oval(6, 6, 42, 42, outline=track_color, width=4)
        spinner.create_arc(
            6,
            6,
            42,
            42,
            start=0,
            extent=105,
            style=tk.ARC,
            outline=accent_color,
            width=4,
            tags="spinner_arc",
        )

        title_lbl = tk.Label(
            center,
            text=self.lang_manager.get("ops_loading", "Loading PDF tools..."),
            font=(CommonElements.FONT, 11, "bold"),
            bg=pal["bg_main"],
            fg=pal["fg_text"],
        )
        title_lbl.pack()

        hint_lbl = tk.Label(
            center,
            text=self.lang_manager.get("ops_loading_hint", "Preparing offline converters & options"),
            font=(CommonElements.FONT, 9),
            bg=pal["bg_main"],
            fg=pal["muted_text"],
        )
        hint_lbl.pack(pady=(4, 0))

        self._op_loading_frame = wrapper
        self._op_spinner_canvas = spinner
        self._operation_tab_built = False

    def _ensure_operation_tab_loaded(self, sync: bool = False):
        """Ensure Operations cards are constructed (smooth async chunked build or synchronous)."""
        if getattr(self, "_operation_tab_built", False):
            return
        if sync:
            self._stop_operation_spinner()
            self._operation_tab_building = False
            if getattr(self, "operation_frame", None) is not None:
                for child in self.operation_frame.winfo_children():
                    try:
                        child.destroy()
                    except Exception:
                        pass
            self._op_loading_frame = None
            self.create_operation_tab(async_build=False)
            return

        if getattr(self, "_operation_tab_building", False):
            return
        if getattr(self, "_op_loading_frame", None) is None or not self._op_loading_frame.winfo_exists():
            self._show_operation_loading_placeholder()
        self.create_operation_tab(async_build=True)

    def create_operation_tab(self, async_build: bool = False):
        """Create the operation selection grid with clean, uniform cards and quick search."""
        pal = self._resolve_theme_palette()

        self.op_search_var = tk.StringVar()
        search_bar = tk.Frame(self.operation_frame, bg=pal["bg_main"])
        if not async_build:
            search_bar.pack(side="top", fill="x", padx=16, pady=(10, 0))

        search_inner = tk.Frame(
            search_bar,
            bg=pal["bg_card"],
            highlightbackground=pal["border"],
            highlightthickness=1,
        )
        search_inner.pack(fill="x")

        tk.Label(
            search_inner,
            text="🔍 " + self.lang_manager.get("op_search_label", "Find tool:"),
            font=(CommonElements.FONT, 9, "bold"),
            bg=pal["bg_card"],
            fg=pal["fg_text"],
        ).pack(side="left", padx=(10, 6), pady=5)

        search_entry = ttk.Entry(search_inner, textvariable=self.op_search_var, width=36)
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=4)
        search_entry.bind("<Escape>", lambda _e: self.op_search_var.set(""))

        clear_btn = tk.Button(
            search_inner,
            text="✕",
            command=lambda: self.op_search_var.set(""),
            bg=pal["bg_card"],
            fg=pal["muted_text"],
            activebackground=pal["highlight"],
            activeforeground=pal["fg_text"],
            bd=0,
            padx=8,
            cursor="hand2",
            font=(CommonElements.FONT, 9, "bold"),
        )
        clear_btn.pack(side="left", padx=(0, 4))

        self._op_fav_filter_btn = tk.Button(
            search_inner,
            text=self.lang_manager.get("op_fav_filter", "★ Favorites"),
            command=self._toggle_favorites_only_filter,
            bg=pal["accent"] if self.op_favorites_only_var.get() else pal["bg_card"],
            fg="#ffffff" if self.op_favorites_only_var.get() else pal["fg_text"],
            activebackground=pal["accent"],
            activeforeground="#ffffff",
            relief=tk.FLAT,
            bd=0,
            highlightbackground=pal["border"],
            highlightthickness=1,
            padx=10,
            pady=3,
            cursor="hand2",
            font=(CommonElements.FONT, 8, "bold"),
        )
        self._op_fav_filter_btn.pack(side="right", padx=(6, 8), pady=4)

        self._op_search_status_label = tk.Label(
            search_inner,
            text="",
            font=(CommonElements.FONT, 8),
            bg=pal["bg_card"],
            fg=pal["muted_text"],
        )
        self._op_search_status_label.pack(side="right", padx=(4, 2))
        self._op_search_bar = search_bar
        self._op_search_entry = search_entry

        group_frame = tk.Frame(self.operation_frame, bg=pal["bg_main"], relief=tk.FLAT)
        if not async_build:
            group_frame.pack(fill="both", expand=True, padx=16, pady=(6, 10))
        self._op_group_frame = group_frame

        operations = [
            (
                "compress",
                self.lang_manager.get("op_compress", "PDF Compress"),
                self.lang_manager.get("op_compress_desc", "Reduce file size"),
                self.select_compress,
                "assets/compress.png",
                True,
            ),
            (
                "split",
                self.lang_manager.get("op_split", "PDF Split"),
                self.lang_manager.get("op_split_desc", "Separate pages"),
                self.select_split,
                "assets/split.png",
                True,
            ),
            (
                "merge",
                self.lang_manager.get("op_merge", "PDF Merge"),
                self.lang_manager.get("op_merge_desc", "Combine files"),
                self.select_merge,
                "assets/merge.png",
                True,
            ),
            (
                "jpg_to_pdf",
                self.lang_manager.get("op_jpg_to_pdf", "Image to PDF"),
                self.lang_manager.get("op_jpg_to_pdf_desc", "Convert JPG/PNG to PDF"),
                self.select_jpg_to_pdf,
                "assets/jpg2pdf.png",
                True,
            ),
            (
                "to_jpg",
                self.lang_manager.get("op_to_jpg", "PDF to JPG"),
                self.lang_manager.get("op_to_jpg_desc", "Convert to images"),
                self.select_to_jpg,
                "assets/pdf2jpg.png",
                True,
            ),
            (
                "rotate",
                self.lang_manager.get("op_rotate", "PDF Rotate"),
                self.lang_manager.get("op_rotate_desc", "Rotate pages"),
                self.select_rotate,
                "assets/rotate.png",
                True,
            ),
            (
                "repair",
                self.lang_manager.get("op_repair", "PDF Repair"),
                self.lang_manager.get("op_repair_desc", "Fix corrupted files"),
                self.select_repair,
                "assets/repair.png",
                True,
            ),
            (
                "to_word",
                self.lang_manager.get("op_to_word", "Convert to DOCX"),
                self.lang_manager.get("op_to_word_desc", "Editable document"),
                self.select_to_word,
                "assets/pdf2word.png",
                True,
            ),
            (
                "to_excel",
                self.lang_manager.get("op_to_excel", "PDF to Excel"),
                self.lang_manager.get("op_to_excel_desc", "Tables to XLSX"),
                self.select_to_excel,
                "assets/pdf2txt.png",
                True,
            ),
            (
                "to_powerpoint",
                self.lang_manager.get("op_to_pptx", "PDF to PowerPoint"),
                self.lang_manager.get("op_to_pptx_desc", "Slides to PPTX"),
                self.select_to_powerpoint,
                "assets/pdf2jpg.png",
                True,
            ),
            (
                "word_to_pdf",
                self.lang_manager.get("op_word_to_pdf", "Word to PDF"),
                self.lang_manager.get("op_word_to_pdf_desc", "Convert DOCX to PDF"),
                self.select_word_to_pdf,
                "assets/pdf2word.png",
                True,
            ),
            (
                "to_txt",
                self.lang_manager.get("op_to_txt", "Extract Text"),
                self.lang_manager.get("op_to_txt_desc", "For selectable text"),
                self.select_to_txt,
                "assets/pdf2txt.png",
                True,
            ),
            (
                "extract_info",
                self.lang_manager.get("op_extract", "Extract Info"),
                self.lang_manager.get("op_extract_desc", "Hidden PDF data"),
                self.select_extract_info,
                "assets/extract.png",
                True,
            ),
            (
                "sanitize",
                self.lang_manager.get("op_sanitize", "Metadata Wipe"),
                self.lang_manager.get("op_sanitize_desc", "Strip hidden metadata"),
                self.select_sanitize,
                "assets/extract.png",
                True,
            ),
            (
                "decrypt",
                self.lang_manager.get("op_decrypt", "Unlock PDF"),
                self.lang_manager.get("op_decrypt_desc", "Remove PDF password"),
                self.select_decrypt,
                "assets/repair.png",
                True,
            ),
            (
                "organize",
                self.lang_manager.get("op_organize", "Organize Pages"),
                self.lang_manager.get("op_organize_desc", "Reorder, rotate, delete"),
                self.select_organize,
                "assets/split.png",
                True,
            ),
            (
                "sign",
                self.lang_manager.get("op_sign", "PNG Signature"),
                self.lang_manager.get("op_sign_desc", "Stamp signature image"),
                self.select_sign,
                "assets/extract.png",
                True,
            ),
            (
                "page_numbers",
                self.lang_manager.get("op_page_numbers", "Page Numbers"),
                self.lang_manager.get("op_page_numbers_desc", "Add page numbers"),
                self.select_page_numbers,
                "assets/extract.png",
                True,
            ),
            (
                "flatten",
                self.lang_manager.get("op_flatten", "Flatten PDF"),
                self.lang_manager.get("op_flatten_desc", "Lock forms & notes"),
                self.select_flatten,
                "assets/repair.png",
                True,
            ),
            (
                "crop",
                self.lang_manager.get("op_crop", "Crop Margins"),
                self.lang_manager.get("op_crop_desc", "Trim whitespace"),
                self.select_crop,
                "assets/split.png",
                True,
            ),
            (
                "pdfa",
                self.lang_manager.get("op_pdfa", "PDF/A Archive"),
                self.lang_manager.get("op_pdfa_desc", "Archival PDF/A-2b"),
                self.select_pdfa,
                "assets/compress.png",
                True,
            ),
            (
                "remove_blank_pages",
                self.lang_manager.get("op_remove_blank_pages", "Remove Blank Pages"),
                self.lang_manager.get("op_remove_blank_pages_desc", "Strip empty pages"),
                self.select_remove_blank_pages,
                "assets/split.png",
                True,
            ),
            (
                "compare_pdf",
                self.lang_manager.get("op_compare_pdf", "Compare PDFs"),
                self.lang_manager.get("op_compare_pdf_desc", "With DiffAnyDoc ↗"),
                self.select_compare_pdf,
                "assets/pdf2txt.png",
                True,
            ),
        ]

        pro_enabled = bool(
            self.controller.is_pro_activated or getattr(self.controller, "pro_trial_active", False)
        )
        pro_operations = [
            (
                "to_ocr",
                self.lang_manager.get("op_to_ocr", "OCR Scan"),
                self.lang_manager.get("op_to_ocr_desc", "Unlimited OCR scan"),
                self.select_to_ocr,
                "assets/pdf2ocr.png",
                pro_enabled,
            ),
            (
                "encrypt",
                self.lang_manager.get("op_encrypt", "AES-256 Encrypt"),
                self.lang_manager.get("op_encrypt_desc", "Password protect PDF"),
                self.select_encrypt,
                "assets/repair.png",
                pro_enabled,
            ),
            (
                "watermark",
                self.lang_manager.get("op_watermark", "Watermark"),
                self.lang_manager.get("op_watermark_desc", "Stamp text on pages"),
                self.select_watermark,
                "assets/extract.png",
                pro_enabled,
            ),
            (
                "watch_folder",
                self.lang_manager.get("op_watch_folder", "Watch Folder"),
                self.lang_manager.get("op_watch_folder_desc", "Auto-process folders"),
                self.select_watch_folder,
                "assets/compress.png",
                bool(self.controller.is_pro_activated),
            ),
            (
                "redact",
                self.lang_manager.get("op_redact", "Redact PDF"),
                self.lang_manager.get("op_redact_desc", "Erase sensitive text"),
                self.select_redact,
                "assets/split.png",
                pro_enabled,
            ),
        ]

        self.operation_buttons = []
        self.operation_cards = []
        self.operation_card_meta = []
        self.operation_images = []
        self._op_index_map = {}
        columns = 6

        for col in range(columns):
            group_frame.grid_columnconfigure(col, weight=1, uniform="ops")

        def _place_op_card(idx, row_idx, col_idx, op_id, text, description, command, img_path, pro_unlocked):
            self._op_index_map[op_id] = idx
            group_frame.grid_rowconfigure(row_idx, weight=0, minsize=92)

            tk_img = self._load_operation_image(img_path)
            if tk_img is not None:
                self.operation_images.append(tk_img)

            file_ok = True if op_id == "compare_pdf" else self.controller.is_operation_compatible(
                op_id, getattr(self.controller, "selected_files", None)
            )
            tk_img_gray = None
            if not file_ok:
                tk_img_gray = self._load_operation_image(img_path, grayscale=True, bg_hex=pal["highlight"])
                if tk_img_gray is not None:
                    self.operation_images.append(tk_img_gray)
            is_active_click = file_ok and pro_unlocked

            card = tk.Frame(
                group_frame,
                bg=pal["bg_card"],
                bd=0,
                highlightbackground=pal["border"],
                highlightthickness=1,
                cursor="hand2" if file_ok else "arrow",
            )
            card.grid(row=row_idx, column=col_idx, padx=4, pady=4, sticky="nsew")

            inner = tk.Frame(card, bg=pal["bg_card"])
            inner.pack(expand=True, fill="both", padx=6, pady=4)

            widgets = [card, inner]
            img_label = None

            if tk_img:
                img_label = tk.Label(
                    inner,
                    image=tk_img if file_ok else (tk_img_gray or tk_img),
                    bg=pal["bg_card"],
                    bd=0,
                )
                img_label.is_icon = True
                img_label.pack(pady=(0, 3))
                widgets.append(img_label)

            title_label = tk.Label(
                inner,
                text=text,
                font=(CommonElements.FONT, 10, "bold"),
                bg=pal["bg_card"],
                fg=pal["fg_text"],
                wraplength=130,
                justify="center",
            )
            title_label.pack()
            widgets.append(title_label)

            desc_label = tk.Label(
                inner,
                text=description,
                font=(CommonElements.FONT, 8),
                bg=pal["bg_card"],
                fg=pal["muted_text"],
                wraplength=130,
                justify="center",
            )
            desc_label.is_desc = True
            desc_label.pack(pady=(1, 0))
            widgets.append(desc_label)

            is_fav = op_id in getattr(self, "favorite_operations", set())
            star_btn = tk.Label(
                card,
                text="★" if is_fav else "☆",
                font=(CommonElements.FONT, 11),
                bg=pal["bg_card"],
                fg="#f59e0b" if is_fav else pal["muted_text"],
                cursor="hand2",
                padx=2,
                pady=0,
                bd=0,
            )
            star_btn.is_star = True
            star_btn.place(relx=1.0, y=3, x=-5, anchor="ne")
            star_btn.bind("<Button-1>", lambda _e, oid=op_id: (self._toggle_favorite_operation(oid), "break")[1])
            widgets.append(star_btn)

            badge = None
            if not pro_unlocked:
                badge = tk.Label(
                    card,
                    text=self.lang_manager.get("pro_badge_pro", "PRO"),
                    font=(CommonElements.FONT, 7, "bold"),
                    bg=pal["accent"],
                    fg="#ffffff",
                    padx=5,
                    pady=1,
                    bd=0,
                )
                badge.is_badge = True
                badge.place(relx=1.0, y=5, x=-26, anchor="ne")
                widgets.append(badge)
            elif op_id == "compare_pdf":
                badge = tk.Label(
                    card,
                    text=self.lang_manager.get("badge_companion", "APP ↗"),
                    font=(CommonElements.FONT, 7, "bold"),
                    bg=pal["muted_text"],
                    fg="#ffffff",
                    padx=5,
                    pady=1,
                    bd=0,
                )
                badge.is_badge = True
                badge.place(relx=1.0, y=5, x=-26, anchor="ne")
                widgets.append(badge)

            meta = {
                "index": idx,
                "op_id": op_id,
                "img_path": img_path,
                "card": card,
                "widgets": widgets,
                "img_label": img_label,
                "tk_img_color": tk_img,
                "tk_img_gray": tk_img_gray,
                "badge": badge,
                "star_btn": star_btn,
                "pro_unlocked": pro_unlocked,
                "file_compatible": file_ok,
                "command": command,
                "orig_row": row_idx,
                "orig_col": col_idx,
                "search_text": (
                    f"{op_id} {text} {description}"
                    + (
                        " censor blackout hide pii iban email sansur sansürle karart gizle schwärzen"
                        if op_id == "redact"
                        else ""
                    )
                ).casefold(),
            }
            self._bind_operation_card_events(meta)
            self.operation_cards.append((card, widgets))
            self.operation_card_meta.append(meta)
            self.operation_buttons.append(card)
            self._set_operation_card_state(
                card,
                widgets,
                is_selected=(self.selected_operation_index == idx and file_ok and is_active_click),
                is_disabled=not pro_unlocked,
                is_incompatible=not file_ok,
            )

        free_rows = (len(operations) + columns - 1) // columns
        divider_row = free_rows
        self._op_columns = columns
        self._op_pro_start_idx = len(operations)
        self._op_divider_row = divider_row
        self._op_pro_divider = None
        self._op_no_matches_label = None

        def _place_pro_divider():
            group_frame.grid_rowconfigure(divider_row, weight=0, minsize=22)
            pro_divider = ttk.Frame(group_frame, style="TFrame")
            pro_divider.grid(row=divider_row, column=0, columnspan=columns, sticky="ew", padx=4, pady=(4, 2))
            self._op_pro_divider = pro_divider
            ttk.Label(
                pro_divider,
                text=self.lang_manager.get("ops_pro_section", "PRO / B2B Tools"),
                font=(CommonElements.FONT, 8, "bold"),
                style="Muted.TLabel",
            ).pack(side="left", padx=(0, 8))
            ttk.Separator(pro_divider, orient="horizontal").pack(side="left", fill="x", expand=True)

        pro_start_idx = len(operations)
        card_specs = [
            (i, i // columns, i % columns, *spec) for i, spec in enumerate(operations)
        ] + [
            (pro_start_idx + j, divider_row + 1 + (j // columns), j % columns, *spec)
            for j, spec in enumerate(pro_operations)
        ]

        def _finalize_grid():
            self._stop_operation_spinner()
            loading_frame = getattr(self, "_op_loading_frame", None)
            self._op_loading_frame = None
            if loading_frame is not None:
                try:
                    loading_frame.destroy()
                except Exception:
                    pass
            try:
                if search_bar.winfo_exists() and not search_bar.winfo_ismapped():
                    search_bar.pack(side="top", fill="x", padx=16, pady=(10, 0))
                if group_frame.winfo_exists() and not group_frame.winfo_ismapped():
                    group_frame.pack(fill="both", expand=True, padx=16, pady=(6, 10))
            except Exception:
                pass
            self._operation_tab_built = True
            self._operation_tab_building = False
            self.op_search_var.trace_add("write", lambda *_: self._filter_operation_cards())
            self._filter_operation_cards()
            self._sync_operation_availability()
            active_op = getattr(self.controller, "selected_operation", None)
            if active_op and active_op in self._op_index_map:
                self.highlight_selected_operation(self._op_index_map[active_op])

        if not async_build:
            for item in card_specs[: len(operations)]:
                _place_op_card(*item)
            _place_pro_divider()
            for item in card_specs[len(operations) :]:
                _place_op_card(*item)
            _finalize_grid()
            return

        self._operation_tab_building = True
        self._tick_operation_spinner()
        state = {"pos": 0, "divider_done": False}
        chunk_size = columns  # Build 1 visual row per UI tick so the spinner stays fluid

        def _build_next_chunk():
            try:
                if not getattr(self, "operation_frame", None) or not self.operation_frame.winfo_exists():
                    self._stop_operation_spinner()
                    self._operation_tab_building = False
                    return
                end = min(len(card_specs), state["pos"] + chunk_size)
                for idx_pos in range(state["pos"], end):
                    if not state["divider_done"] and idx_pos >= len(operations):
                        _place_pro_divider()
                        state["divider_done"] = True
                    _place_op_card(*card_specs[idx_pos])
                state["pos"] = end
                if state["pos"] >= len(card_specs):
                    if not state["divider_done"]:
                        _place_pro_divider()
                    _finalize_grid()
                else:
                    self.root.after(12, _build_next_chunk)
            except Exception:
                logger.debug("Async operations grid build fallback", exc_info=True)
                _finalize_grid()

        self.root.after(20, _build_next_chunk)

    def _toggle_favorite_operation(self, op_id: str):
        """Toggle favorite status for an operation card and persist in user config."""
        favs = getattr(self, "favorite_operations", set())
        if op_id in favs:
            favs.remove(op_id)
        else:
            favs.add(op_id)
        is_fav = op_id in favs
        pal = self._resolve_theme_palette()
        for meta in getattr(self, "operation_card_meta", []):
            if meta.get("op_id") == op_id:
                star_btn = meta.get("star_btn")
                if star_btn is not None and star_btn.winfo_exists():
                    star_btn.config(
                        text="★" if is_fav else "☆",
                        fg="#f59e0b" if is_fav else pal["muted_text"],
                    )
                break
        try:
            cfg = self._load_app_config()
            cfg["favorite_operations"] = sorted(favs)
            self._save_app_config(cfg)
        except Exception:
            logger.debug("Could not persist favorite operations", exc_info=True)
        if self.op_favorites_only_var.get():
            self._filter_operation_cards()

    def _toggle_favorites_only_filter(self):
        """Toggle filtering the operation grid to starred favorite tools only."""
        new_val = not bool(self.op_favorites_only_var.get())
        self.op_favorites_only_var.set(new_val)
        pal = self._resolve_theme_palette()
        btn = getattr(self, "_op_fav_filter_btn", None)
        if btn is not None and btn.winfo_exists():
            btn.config(
                bg=pal["accent"] if new_val else pal["bg_card"],
                fg="#ffffff" if new_val else pal["fg_text"],
            )
        try:
            cfg = self._load_app_config()
            cfg["favorites_only_filter"] = new_val
            self._save_app_config(cfg)
        except Exception:
            logger.debug("Could not persist favorites filter state", exc_info=True)
        self._filter_operation_cards()

    def _filter_operation_cards(self):
        """Filter and reflow visible operation cards based on search query and favorites filter."""
        if not getattr(self, "_operation_tab_built", False):
            return
        group_frame = getattr(self, "_op_group_frame", None)
        if group_frame is None or not group_frame.winfo_exists():
            return

        query = (self.op_search_var.get() or "").strip().casefold()
        fav_only = bool(self.op_favorites_only_var.get())
        favs = getattr(self, "favorite_operations", set())
        columns = getattr(self, "_op_columns", 6)
        pro_start_idx = getattr(self, "_op_pro_start_idx", len(self.operation_card_meta))
        pro_divider = getattr(self, "_op_pro_divider", None)

        no_match = getattr(self, "_op_no_matches_label", None)
        if no_match is not None and no_match.winfo_exists():
            no_match.grid_remove()

        free_matches = []
        pro_matches = []
        for meta in getattr(self, "operation_card_meta", []):
            card = meta["card"]
            if not card.winfo_exists():
                continue
            matched_query = not query or query in meta.get("search_text", "")
            matched_fav = not fav_only or meta.get("op_id") in favs
            if not (matched_query and matched_fav):
                card.grid_remove()
                continue
            if meta["index"] < pro_start_idx:
                free_matches.append(meta)
            else:
                pro_matches.append(meta)

        total_cards = len(getattr(self, "operation_card_meta", []))
        max_possible_rows = (total_cards // max(1, columns)) + 4
        for r_idx in range(max_possible_rows):
            group_frame.grid_rowconfigure(r_idx, weight=0, minsize=0, uniform="")

        next_row = 0
        for pos, meta in enumerate(free_matches):
            r = pos // columns
            c = pos % columns
            group_frame.grid_rowconfigure(r, weight=0, minsize=92)
            meta["card"].grid(row=r, column=c, padx=4, pady=4, sticky="nsew")
            next_row = max(next_row, r + 1)

        if pro_divider is not None and pro_divider.winfo_exists():
            if pro_matches:
                group_frame.grid_rowconfigure(next_row, weight=0, minsize=22, uniform="")
                pro_divider.grid(row=next_row, column=0, columnspan=columns, sticky="ew", padx=4, pady=(4, 2))
                next_row += 1
            else:
                pro_divider.grid_remove()

        for pos, meta in enumerate(pro_matches):
            r = next_row + (pos // columns)
            c = pos % columns
            group_frame.grid_rowconfigure(r, weight=0, minsize=92)
            meta["card"].grid(row=r, column=c, padx=4, pady=4, sticky="nsew")

        total_matches = len(free_matches) + len(pro_matches)
        status_lbl = getattr(self, "_op_search_status_label", None)
        if status_lbl is not None and status_lbl.winfo_exists():
            status_lbl.config(
                text=f"{total_matches}/{len(self.operation_card_meta)}" if (query or fav_only) else ""
            )

        if total_matches == 0:
            pal = self._resolve_theme_palette()
            empty_msg = (
                self.lang_manager.get(
                    "op_fav_empty",
                    "No favorite tools yet. Click ☆ on any card to pin your favorites.",
                )
                if (fav_only and not favs)
                else self.lang_manager.get("op_search_no_matches", "No matching tools found.")
            )
            if no_match is None or not no_match.winfo_exists():
                no_match = tk.Label(
                    group_frame,
                    text=empty_msg,
                    font=(CommonElements.FONT, 10),
                    bg=pal["bg_main"],
                    fg=pal["muted_text"],
                    pady=24,
                )
                self._op_no_matches_label = no_match
            else:
                no_match.config(text=empty_msg, bg=pal["bg_main"], fg=pal["muted_text"])
            no_match.grid(row=0, column=0, columnspan=columns, sticky="ew")

    def _bind_operation_card_events(self, meta):
        """Attach click/hover behavior respecting both file-type compatibility and Pro status."""
        card_frame = meta["card"]
        widgets = meta["widgets"]
        index = meta["index"]
        command = meta["command"]

        def on_click(_event=None):
            if not meta.get("file_compatible", True):
                return
            if not meta.get("pro_unlocked", True):
                self.update_manager.show_pro_dialog(self, retry_command=command)
                return
            command()
            self.highlight_selected_operation(index)

        def on_enter(_event=None):
            if not meta.get("file_compatible", True) or not meta.get("pro_unlocked", True):
                return
            selected = index == getattr(self, "selected_operation_index", None)
            if selected:
                self._set_operation_card_state(card_frame, widgets, is_selected=True, is_hover=False)
            else:
                self._set_operation_card_state(card_frame, widgets, is_selected=False, is_hover=True)

        def on_leave(_event=None):
            file_ok = meta.get("file_compatible", True)
            pro_ok = meta.get("pro_unlocked", True)
            if not file_ok or not pro_ok:
                self._set_operation_card_state(
                    card_frame,
                    widgets,
                    is_selected=False,
                    is_hover=False,
                    is_disabled=not pro_ok,
                    is_incompatible=not file_ok,
                )
                return
            selected = index == getattr(self, "selected_operation_index", None)
            self._set_operation_card_state(card_frame, widgets, is_selected=selected)

        for target in [card_frame] + widgets:
            if getattr(target, "is_star", False):
                continue
            target.bind("<Button-1>", on_click)
            target.bind("<Enter>", on_enter)
            target.bind("<Leave>", on_leave)

    def _set_operation_card_state(
        self, card_frame, widgets, is_selected=False, is_hover=False, is_disabled=False, is_incompatible=False
    ):
        """Update operation card visuals for default/hover/selected/disabled/incompatible states."""
        pal = self._resolve_theme_palette()
        is_dark = pal.get("theme") == "dark"
        badge_bg = pal["accent"]
        if is_incompatible:
            card_bg = "#161920" if is_dark else pal["highlight"]
            border = pal["border"]
            border_width = 1
            text_color = "#4b5563" if is_dark else "#9ca3af"
            desc_color = "#374151" if is_dark else "#b0b7c3"
            badge_bg = "#374151" if is_dark else "#cbd5e1"
        elif is_disabled:
            card_bg = pal["highlight"]
            border = pal["border"]
            border_width = 1
            text_color = pal["fg_text"]
            desc_color = pal["muted_text"]
        elif is_selected:
            card_bg = pal["notebook_active"]
            border = pal["accent"]
            border_width = 2
            text_color = pal["fg_text"]
            desc_color = pal["muted_text"]
        elif is_hover:
            card_bg = pal["highlight"]
            border = pal["accent"]
            border_width = 1
            text_color = pal["fg_text"]
            desc_color = pal["muted_text"]
        else:
            card_bg = pal["bg_card"]
            border = pal["border"]
            border_width = 1
            text_color = pal["fg_text"]
            desc_color = pal["muted_text"]

        try:
            card_frame.config(
                bg=card_bg,
                highlightbackground=border,
                highlightthickness=border_width,
                cursor="arrow" if is_incompatible else "hand2",
            )
        except Exception:
            pass

        for widget in widgets:
            if getattr(widget, "is_badge", False):
                try:
                    widget.config(bg=badge_bg)
                except Exception:
                    pass
                continue
            try:
                widget.config(bg=card_bg)
            except Exception:
                pass
            if getattr(widget, "is_icon", False) or getattr(widget, "is_star", False):
                continue
            try:
                widget.config(fg=desc_color if getattr(widget, "is_desc", False) else text_color)
            except Exception:
                pass

    def _sync_operation_availability(self):
        """Dim and disable operations incompatible with the currently loaded file type."""
        files = getattr(self.controller, "selected_files", None) or []
        cur_op = getattr(self.controller, "selected_operation", None)
        if files and cur_op and not self.controller.is_operation_compatible(cur_op, files):
            self.controller.selected_operation = None
            self.selected_operation_index = None
            if self.notebook is not None:
                try:
                    self.notebook.tab(3, state="disabled")
                except Exception:
                    pass

        pal = self._resolve_theme_palette()
        for meta in getattr(self, "operation_card_meta", []):
            file_ok = True if meta["op_id"] == "compare_pdf" else self.controller.is_operation_compatible(meta["op_id"], files)
            meta["file_compatible"] = file_ok
            img_label = meta.get("img_label")
            if img_label is not None:
                if file_ok:
                    target_img = meta["tk_img_color"]
                else:
                    if meta.get("tk_img_gray") is None and meta.get("img_path"):
                        gray_img = self._load_operation_image(
                            meta["img_path"], grayscale=True, bg_hex=pal["highlight"]
                        )
                        if gray_img is not None:
                            meta["tk_img_gray"] = gray_img
                            self.operation_images.append(gray_img)
                    target_img = meta["tk_img_gray"] or meta["tk_img_color"]
                if target_img is not None:
                    try:
                        img_label.config(image=target_img)
                    except Exception:
                        pass
            pro_ok = meta.get("pro_unlocked", True)
            is_sel = (meta["index"] == getattr(self, "selected_operation_index", None)) and file_ok and pro_ok
            self._set_operation_card_state(
                meta["card"],
                meta["widgets"],
                is_selected=is_sel,
                is_disabled=not pro_ok,
                is_incompatible=not file_ok,
            )

    def create_settings_tab(self):
        """Create the settings adjustment tab with modern design and PDF preview"""
        main_frame = ttk.Frame(self.settings_frame, style="TFrame")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Settings will be populated based on selected operation
        self.settings_label = ttk.Label(
            main_frame,
            text=self.lang_manager.get("select_settings", "Select an operation first to see available settings"),
            style="TLabel",
            font=(CommonElements.FONT, 12, "bold"),
            foreground=CommonElements.RED_COLOR,
        )
        self.settings_label.pack(expand=True, pady=(0, 8))

        # Horizontal layout container for settings and preview
        settings_layout_container = tk.Frame(main_frame, bg=CommonElements.BG_CARD)
        settings_layout_container.pack(fill="both", expand=True)

        # Left: Settings container
        self.settings_container = ttk.Frame(settings_layout_container, style="TFrame")
        self.settings_container.pack(side="left", fill="both", expand=True)

        # Right: PDF preview area on settings tab
        self.settings_preview_frame = tk.Frame(settings_layout_container, bg=CommonElements.BG_CARD, relief=tk.FLAT, bd=0)
        self.settings_preview_frame.pack(side="right", fill="y", padx=(16, 0), pady=(0, 12))

        self.settings_preview_label = tk.Label(
            self.settings_preview_frame,
            text=self.lang_manager.get("preview", "Preview:"),
            font=(CommonElements.FONT, 11, "bold"),
            bg=CommonElements.BG_CARD,
            fg=CommonElements.FG_TEXT,
        )
        self.settings_preview_label.pack(anchor="nw", pady=(0, 4))

        self.settings_preview_canvas = tk.Canvas(
            self.settings_preview_frame,
            width=260,
            height=360,
            bg=CommonElements.BG_FRAME,
            bd=0,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#cbd5e1",
        )
        self.settings_preview_canvas.pack(anchor="n", fill="both", expand=True)
        self.settings_preview_image = None

    def create_results_tab(self):
        """Create the results display tab with modern design"""
        main_frame = ttk.Frame(self.results_frame, style="TFrame")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Use tk.Text instead of ScrolledText to avoid scrollbar
        self.results_text = tk.Text(
            main_frame,
            wrap=tk.WORD,
            height=15,
            font=(CommonElements.FONT, CommonElements.FONT_SIZE),
            background=CommonElements.TEXT_BG,
            foreground=CommonElements.TEXT_FG,
            borderwidth=1,
            relief=tk.FLAT,
        )
        self.results_text.config(state=tk.DISABLED)

        # Insert informational message
        self.results_text.config(state=tk.NORMAL)
        self.results_text.insert(
            "1.0",
            self.lang_manager.get(
                "results_placeholder",
                "When selected operation finishes, the results will be displayed here.\nPlease go back and select the operation.",
            ),
        )
        self.results_text.config(state=tk.DISABLED)

        # Progress bar - initialize to 0
        self.progress = ttk.Progressbar(main_frame, mode="determinate", style="TProgressbar", value=0)

        self.progress.pack(fill="x", pady=(0, 10))
        self.results_text.pack(fill="both", expand=True, pady=(0, 10))

        # Start new operation button
        self.start_new_btn = ttk.Button(
            main_frame,
            text=self.lang_manager.get("btn_start_new", "Start New Operation"),
            command=self.start_new_operation,
        )
        self.start_new_btn.pack(pady=(10, 0))

    def create_help_tab(self):
        """Delegate the help tab construction to HelpUI"""
        try:
            self.help_ui.build_help_tab(self.help_frame)
            self._help_tab_built = True
        except Exception:
            # Fallback: create very small placeholder content
            main_frame = ttk.Frame(self.help_frame, style="TFrame")
            main_frame.pack(fill="both", expand=True, padx=24, pady=24)
            ttk.Label(
                main_frame,
                text=self.lang_manager.get("help_unavailable", "Help content is unavailable."),
                font=(CommonElements.FONT, CommonElements.FONT_SIZE),
            ).pack(fill="both", expand=True)

    def create_app_settings_tab(self):
        """Delegate the app settings tab to SettingsUI"""
        try:
            # Replace the app settings tab content with the delegated implementation
            self.settings_ui.create_settings_tab_content(self.app_settings_frame)
        except Exception:
            main_frame = ttk.Frame(self.app_settings_frame, style="TFrame")
            main_frame.pack(fill="both", expand=True, padx=24, pady=24)
            ttk.Label(
                main_frame,
                text=self.lang_manager.get("settings_unavailable", "Settings are unavailable."),
                font=(CommonElements.FONT, CommonElements.FONT_SIZE),
            ).pack(fill="both", expand=True)

    def _on_language_change(self):
        """Internal trace callback when `language_var` changes."""
        try:
            code = str(self.language_var.get())
            CommonElements.SELECTED_LANGUAGE = code
            # Save the language preference
            self._save_language_preference(code)
            try:
                if hasattr(self, "lang_manager") and self.lang_manager:
                    self.lang_manager.load(code)
            except Exception:
                pass
            self.apply_language()
        except Exception:
            logger.debug("Error handling language change", exc_info=True)

    def _on_theme_change(self):
        """Internal trace callback when `theme_var` changes."""
        try:
            theme_name = str(self.theme_var.get() or "system").strip().lower()
            if theme_name not in {"system", "light", "dark"}:
                theme_name = "system"
            if str(self.theme_var.get()).strip().lower() != theme_name:
                self.theme_var.set(theme_name)
                return
            self._save_theme_preference(theme_name)
            self.apply_theme()
        except Exception:
            logger.debug("Error handling theme change", exc_info=True)

    def _resolve_theme_palette(self):
        """Return the active palette for the selected theme."""
        theme_name = str(self.theme_var.get() or "system").strip().lower()
        if theme_name == "system":
            theme_name = "light"

        return theme_palette(theme_name)

    def apply_theme(self, initial=False):
        """Apply the selected theme palette to ttk styles and live widgets."""
        palette = self._resolve_theme_palette()

        CommonElements.BG_MAIN = palette["bg_main"]
        CommonElements.BG_CARD = palette["bg_card"]
        CommonElements.BG_FRAME = palette["bg_frame"]
        CommonElements.FG_TEXT = palette["fg_text"]
        CommonElements.FG_SECONDARY = palette["fg_secondary"]
        CommonElements.TAB_BG = palette["tab_bg"]
        CommonElements.TAB_SELECTED = palette["tab_selected"]
        CommonElements.HIGHLIGHT_COLOR = palette["highlight"]
        CommonElements.TEXT_BG = palette["text_bg"]
        CommonElements.TEXT_FG = palette["text_fg"]
        CommonElements.BUTTON_BG = palette["button_bg"]
        CommonElements.BUTTON_FG = palette["button_fg"]
        CommonElements.ENTRY_BG = palette["entry_bg"]
        CommonElements.ENTRY_FG = palette["entry_fg"]

        try:
            self.root.configure(bg=palette["bg_main"])
        except Exception:
            pass

        try:
            apply_ttk_styles(
                ttk.Style(),
                palette,
                CommonElements.FONT,
                CommonElements.FONT_SIZE,
            )
        except Exception:
            logger.debug("Error reconfiguring ttk styles for theme", exc_info=True)
        except Exception:
            logger.debug("Error reconfiguring ttk styles for theme", exc_info=True)

        shadow_color = palette["shadow_bg"]

        try:
            if getattr(self, "card_frame", None):
                self.card_frame.configure(bg=palette["bg_card"], highlightbackground=shadow_color)
        except Exception:
            pass

        try:
            parent = self.card_frame.master if getattr(self, "card_frame", None) else None
            if parent is not None:
                parent.configure(bg=shadow_color)
        except Exception:
            pass

        try:
            if getattr(self, "results_text", None):
                self.results_text.configure(
                    background=palette["text_bg"],
                    foreground=palette["text_fg"],
                    insertbackground=palette["text_fg"],
                )
        except Exception:
            pass

        try:
            if getattr(self, "pro_status_btn", None):
                status_color = "#b62020" if self.controller.is_pro_activated else "#8b5f5f"
                self.pro_status_btn.configure(bg=status_color, fg=CommonElements.BUTTON_TEXT_DARK)
        except Exception:
            pass

        try:
            if getattr(self, "tooltip_label", None):
                self.tooltip_label.configure(background=palette["tooltip_bg"], foreground=palette["tooltip_fg"])
        except Exception:
            pass

        for canvas_attr in ("pdf_preview_canvas", "settings_preview_canvas"):
            try:
                canvas = getattr(self, canvas_attr, None)
                if canvas is not None:
                    canvas.configure(
                        bg=palette["bg_frame"],
                        highlightbackground=palette["border"],
                        highlightcolor=palette["border"],
                    )
            except Exception:
                pass
        try:
            self._draw_dashed_border()
        except Exception:
            pass

        for widget in (
            getattr(self, "root", None),
            getattr(self, "card_frame", None),
            getattr(self, "welcome_frame", None),
            getattr(self, "operation_frame", None),
            getattr(self, "file_frame", None),
            getattr(self, "settings_frame", None),
            getattr(self, "results_frame", None),
            getattr(self, "app_settings_frame", None),
            getattr(self, "help_frame", None),
        ):
            if widget is not None:
                self._update_widget_colors(
                    widget, palette["bg_card"], palette["fg_text"], palette["text_bg"], palette["text_fg"]
                )

        # Rebuild Help tab AFTER theme colors are applied when Help has already been created
        try:
            if getattr(self, "_help_tab_built", False) and getattr(self, "help_ui", None) and getattr(self, "help_frame", None):
                self.help_ui.build_help_tab(self.help_frame)
        except Exception:
            pass

        try:
            if getattr(self, "operation_cards", None):
                for index, (card_frame, widgets) in enumerate(self.operation_cards):
                    is_selected = index == getattr(self, "selected_operation_index", None)
                    self._set_operation_card_state(card_frame, widgets, is_selected=is_selected)
        except Exception:
            logger.debug("Error refreshing operation card colors", exc_info=True)

        try:
            if getattr(self, "notebook", None):
                self.notebook.update_idletasks()
        except Exception:
            pass

    def _on_update_frequency_change(self, frequency):
        """Persist update-check frequency when changed from settings UI."""
        try:
            freq = str(frequency or "daily").strip().lower()
            if freq not in {"daily", "weekly", "manual"}:
                freq = "daily"
            self.update_frequency_var.set(freq)
            self._save_update_frequency_preference(freq)
            logger.info(f"Update check frequency set to: {freq}")
        except Exception:
            logger.debug("Error handling update frequency change", exc_info=True)

    def _on_privacy_pref_change(self):
        """Persist privacy & workflow preferences to config.json and sync controller."""
        try:
            prefs = {
                "strict_offline": bool(self.strict_offline_var.get()),
                "auto_open_output": bool(self.auto_open_output_var.get()),
                "zero_trace_exit": bool(self.zero_trace_exit_var.get()),
                "reduce_motion": bool(self.reduce_motion_var.get()),
                "default_output_dir": str(self.default_output_dir_var.get() or "").strip(),
            }
            cfg = self._load_app_config()
            cfg.update(prefs)
            self._save_app_config(cfg)
            if hasattr(self.controller, "apply_settings"):
                self.controller.apply_settings(prefs)
            logger.info(f"Updated privacy/workflow preferences: {prefs}")
        except Exception:
            logger.debug("Error saving privacy/workflow preferences", exc_info=True)

    def _auto_check_updates_if_due(self):
        """Perform a silent, non-blocking update check if cadence requires it."""
        try:
            if getattr(self, "strict_offline_var", None) and self.strict_offline_var.get():
                return
            frequency = str(self.update_frequency_var.get() or "daily").lower()
            if frequency == "manual":
                return

            if not self._should_check_updates_now(frequency):
                return

            # Mark attempt immediately to avoid repeated retries on startup loops.
            self._mark_update_check_attempt()

            def _worker():
                try:
                    update_info = self.controller.check_for_updates()
                    if update_info and update_info.get("available"):
                        self.root.after(0, lambda: self.update_manager.show_update_dialog(update_info))
                except Exception:
                    logger.debug("Silent auto update check failed", exc_info=True)

            Thread(target=_worker, daemon=True).start()
        except Exception:
            logger.debug("Error during silent auto update check", exc_info=True)

    def _should_check_updates_now(self, frequency):
        """Return True when an automatic update check is due."""
        try:
            cfg = self._load_app_config()
            last_raw = cfg.get("last_update_check")
            if not last_raw:
                return True

            try:
                last_dt = datetime.fromisoformat(str(last_raw))
            except Exception:
                return True

            delta = timedelta(days=1 if frequency == "daily" else 7)
            return datetime.utcnow() - last_dt >= delta
        except Exception:
            return True

    def _mark_update_check_attempt(self):
        """Persist current UTC timestamp for last automatic update check attempt."""
        try:
            cfg = self._load_app_config()
            cfg["last_update_check"] = datetime.utcnow().isoformat()
            self._save_app_config(cfg)
        except Exception:
            logger.debug("Error saving last update check timestamp", exc_info=True)

    def apply_language(self):
        """Refresh UI parts that depend on language selection.

        This will recreate localized content in welcome/help/settings tabs.
        """
        try:
            # Unbind existing tooltip events to prevent multiple bindings
            try:
                self.notebook.unbind("<Motion>")
                self.notebook.unbind("<Leave>")
            except Exception:
                pass
            # Recreate welcome content
            if getattr(self, "welcome_frame", None):
                for w in self.welcome_frame.winfo_children():
                    try:
                        w.destroy()
                    except Exception:
                        pass
                try:
                    self.create_welcome_tab()
                except Exception:
                    pass

            # Recreate help content
            if getattr(self, "help_frame", None):
                for w in self.help_frame.winfo_children():
                    try:
                        w.destroy()
                    except Exception:
                        pass
                try:
                    self.create_help_tab()
                except Exception:
                    pass

            # Recreate app settings tab content
            if getattr(self, "app_settings_frame", None):
                for w in self.app_settings_frame.winfo_children():
                    try:
                        w.destroy()
                    except Exception:
                        pass
                try:
                    self.create_app_settings_tab()
                except Exception:
                    pass

            # Let UpdateUI refresh any localized strings it manages
            try:
                self.update_manager.update_pro_ui(self)
            except Exception:
                pass

            # Update header and top-level UI elements
            try:
                if hasattr(self, "header_label") and self.header_label:
                    self.header_label.config(text=self.lang_manager.get("app_title", "SafePDF™"))
            except Exception:
                pass

            # Update tab labels
            try:
                self.notebook.tab(
                    self.welcome_frame,
                    text=self.lang_manager.get("tab_welcome", "1. Welcome"),
                )
                self.notebook.tab(
                    self.operation_frame,
                    text=self.lang_manager.get("tab_operation", "2. Select Operation"),
                )
                self.notebook.tab(
                    self.file_frame,
                    text=self.lang_manager.get("tab_file", "3. Select File"),
                )
                self.notebook.tab(
                    self.settings_frame,
                    text=self.lang_manager.get("tab_settings", "4. Adjust Settings"),
                )
                self.notebook.tab(
                    self.results_frame,
                    text=self.lang_manager.get("tab_results", "5. Results"),
                )
                self.notebook.tab(
                    self.app_settings_frame,
                    text=self.lang_manager.get("tab_app_settings", "Settings"),
                )
                self.notebook.tab(self.help_frame, text=self.lang_manager.get("tab_help", "Help"))
            except Exception:
                pass

            # Update pro badge and status button
            try:
                if hasattr(self, "pro_badge_label") and self.pro_badge_label:
                    badge_text = (
                        self.lang_manager.get("pro_badge_pro", "PRO")
                        if self.controller.is_pro_activated
                        else self.lang_manager.get("pro_badge_free", "FREE")
                    )
                    self.pro_badge_label.config(text=badge_text)
                self.refresh_b2b_badge()
                if hasattr(self, "pro_status_btn") and self.pro_status_btn:
                    status_text = (
                        self.lang_manager.get("status_pro", "✓ PRO Version")
                        if self.controller.is_pro_activated
                        else self.lang_manager.get("status_free", "FREE Version - Upgrade now!")
                    )
                    self.pro_status_btn.config(text=status_text)
            except Exception:
                pass

            # Refresh operation tab content so operation labels localize
            try:
                if getattr(self, "operation_frame", None):
                    if getattr(self, "_operation_tab_built", False):
                        for w in self.operation_frame.winfo_children():
                            try:
                                w.destroy()
                            except Exception:
                                pass
                        self.create_operation_tab(async_build=False)

                        # Restore highlight if an operation is already selected
                        op_to_index = getattr(self, "_op_index_map", {}) or {}
                        idx = op_to_index.get(getattr(self.controller, "selected_operation", None))
                        if idx is not None:
                            try:
                                self.highlight_selected_operation(idx)
                            except Exception:
                                pass
                    else:
                        self._show_operation_loading_placeholder()
            except Exception:
                pass

            # Refresh settings tab content (labels, radio texts, etc.)
            try:
                if getattr(self, "settings_frame", None):
                    for w in self.settings_frame.winfo_children():
                        try:
                            w.destroy()
                        except Exception:
                            pass
                    self.create_settings_tab()
                    try:
                        self.update_settings_for_operation()
                    except Exception:
                        pass
            except Exception:
                pass

            # Update file tab labels/buttons without recreating the tab (keeps DnD bindings intact)
            try:
                if hasattr(self, "preview_label") and self.preview_label:
                    self.preview_label.config(text=self.lang_manager.get("preview", "Preview:"))
                if hasattr(self, "or_label") and self.or_label:
                    self.or_label.config(text=self.lang_manager.get("or_label", "or"))
                if hasattr(self, "browse_btn") and self.browse_btn:
                    self.browse_btn.config(text=self.lang_manager.get("btn_load_file", "Load File from Disk"))
                if hasattr(self, "file_local_note_label") and self.file_local_note_label:
                    self.file_local_note_label.config(
                        text=self.lang_manager.get(
                            "file_local_privacy_note",
                            "Files stay on this device — processed 100% locally.",
                        )
                    )
                self.update_file_tab_ui()
                self.update_file_display()
            except Exception:
                pass

            # Update results tab static strings (avoid clobbering existing results)
            try:
                if hasattr(self, "start_new_btn") and self.start_new_btn:
                    self.start_new_btn.config(text=self.lang_manager.get("btn_start_new", "Start New Operation"))
            except Exception:
                pass

            # Update navigation buttons
            try:
                if hasattr(self, "back_btn") and self.back_btn:
                    self.back_btn.config(text=self.lang_manager.get("nav_back", "← Back"))
                if hasattr(self, "next_btn") and self.next_btn:
                    self.next_btn.config(text=self.lang_manager.get("nav_next", "Next →"))
                if hasattr(self, "cancel_btn") and self.cancel_btn:
                    self.cancel_btn.config(text=self.lang_manager.get("nav_cancel", "Cancel"))
            except Exception:
                pass

            # Re-setup tooltips with new language
            try:
                self.setup_tab_tooltips()
            except Exception:
                pass
        except Exception:
            logger.debug("Error applying language to UI", exc_info=True)

    def _update_widget_colors(self, widget, bg_color, fg_color, text_bg, text_fg):
        """Recursively update colors for all widgets"""
        try:
            widget_class = widget.winfo_class()

            # Update based on widget type
            if widget_class == "Text":
                try:
                    widget.configure(background=text_bg, foreground=text_fg, insertbackground=text_fg)
                except Exception:
                    pass
            elif widget_class in {"Entry", "Listbox"}:
                try:
                    widget.configure(background=text_bg, foreground=text_fg, insertbackground=text_fg)
                except Exception:
                    pass
            elif widget_class == "Canvas":
                try:
                    widget.configure(background=bg_color)
                except Exception:
                    pass
            elif widget_class == "Button" and not isinstance(widget, ttk.Button):
                if widget is getattr(self, "pro_status_btn", None):
                    return
                try:
                    current_bg = widget.cget("bg")
                    if current_bg not in {"#c40e2f", CommonElements.RED_COLOR}:
                        widget.configure(
                            background=bg_color,
                            foreground=fg_color,
                            activebackground=CommonElements.HIGHLIGHT_COLOR,
                            activeforeground=fg_color,
                        )
                except Exception:
                    pass
            elif widget_class == "Label" and not isinstance(widget, ttk.Label):
                if widget is getattr(self, "pro_badge_label", None):
                    return
                try:
                    # Don't update header labels (with RED_COLOR bg)
                    current_bg = widget.cget("bg")
                    if current_bg != CommonElements.RED_COLOR and current_bg not in [CommonElements.RED_COLOR]:
                        widget.configure(background=bg_color, foreground=fg_color)
                except Exception:
                    pass
            elif widget_class == "Frame" and not isinstance(widget, ttk.Frame):
                try:
                    # Don't update header frame
                    current_bg = widget.cget("bg")
                    if current_bg != CommonElements.RED_COLOR and current_bg not in [
                        CommonElements.RED_COLOR,
                        "#e2e8f0",
                    ]:
                        widget.configure(background=bg_color)
                except Exception:
                    pass

            # Recursively update children
            for child in widget.winfo_children():
                self._update_widget_colors(child, bg_color, fg_color, text_bg, text_fg)

        except Exception:
            pass

    def create_bottom_controls(self):
        """Create bottom navigation and control buttons"""
        control_frame = ttk.Frame(self.root, style="TFrame")
        control_frame.pack(fill="x", padx=8, pady=(0, 8))

        # Center spacer
        center_frame = ttk.Frame(control_frame)
        center_frame.pack(side="left", expand=True, fill="x")

        # Pro version status - more prominent design
        pro_frame = ttk.Frame(center_frame, style="TFrame")
        pro_frame.pack(side="left")

        # Pro status indicator with modern styling
        status_color = "#b62020" if self.controller.is_pro_activated else "#8b5f5f"
        status_text = (
            self.lang_manager.get("status_pro", "✓ PRO Version")
            if self.controller.is_pro_activated
            else self.lang_manager.get("status_free", "FREE Version - Upgrade now!")
        )

        self.pro_status_btn = tk.Button(
            pro_frame,
            text=status_text,
            command=lambda: self.update_manager.show_pro_dialog(self),
            font=(CommonElements.FONT, 9, "bold"),
            fg=CommonElements.BUTTON_TEXT_DARK,
            bg=status_color,
            bd=0,
            padx=14,
            pady=7,
            cursor="hand2",
            relief=tk.FLAT,
            highlightthickness=0,
        )
        self.pro_status_btn.pack()

        # Add a subtle border/shadow effect
        self.pro_status_btn.config(highlightbackground=status_color, highlightcolor=status_color)

        # Hover effect for pro status button
        def on_pro_enter(event):
            try:
                if self.controller.is_pro_activated:
                    self.pro_status_btn.config(bg="#8f1a1a")
                else:
                    self.pro_status_btn.config(bg="#734c4c")
            except Exception:
                pass

        def on_pro_leave(event):
            try:
                status_color = "#b62020" if self.controller.is_pro_activated else "#8b5f5f"
                self.pro_status_btn.config(bg=status_color)
            except Exception:
                pass

        self.pro_status_btn.bind("<Enter>", on_pro_enter)
        self.pro_status_btn.bind("<Leave>", on_pro_leave)

        # Right side buttons - Navigation and Cancel
        right_frame = ttk.Frame(control_frame)
        right_frame.pack(side="right")

        # Subtle inline guidance hint when Next is waiting on user input
        self.nav_hint_label = ttk.Label(
            right_frame,
            text="",
            style="Muted.TLabel",
        )
        self.nav_hint_label.pack(side="left", padx=(0, 12))

        # Navigation buttons frame
        nav_frame = ttk.Frame(right_frame)
        nav_frame.pack(side="left")

        self.back_btn = ttk.Button(
            nav_frame,
            text=self.lang_manager.get("nav_back", "← Back"),
            command=self.previous_tab,
            width=10,
            state="disabled",
            style="Secondary.TButton",
        )
        self.back_btn.pack(side="left", padx=(0, 6))

        self.next_btn = ttk.Button(
            nav_frame,
            text=self.lang_manager.get("nav_next", "Next →"),
            command=self.next_tab,
            width=10,
            style="Accent.TButton",
        )
        self.next_btn.pack(side="left", padx=(0, 6))
        self.next_btn.bind("<Button-1>", self._on_next_btn_click)

        self.cancel_btn = ttk.Button(
            right_frame,
            text=self.lang_manager.get("nav_cancel", "Cancel"),
            command=self.cancel_operation,
            width=10,
            style="Danger.TButton",
        )
        self.cancel_btn.pack(side="left", padx=0)

        # Initialize previous tab tracker and update button states
        self._previous_tab = 0
        self.update_navigation_buttons()

    def bind_events(self):
        """Bind UI events"""
        # Bind tab change event
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def _clear_tab_transition_overlay(self):
        """Remove any active tab-transition overlay."""
        try:
            if self._tab_transition_after_id:
                self.root.after_cancel(self._tab_transition_after_id)
        except Exception:
            pass
        finally:
            self._tab_transition_after_id = None

        try:
            if self._tab_transition_overlay and self._tab_transition_overlay.winfo_exists():
                self._tab_transition_overlay.destroy()
        except Exception:
            logger.debug("Could not destroy tab transition overlay", exc_info=True)
        finally:
            self._tab_transition_overlay = None

    def _restore_tab_slide_widget(self):
        """Restore original pack padding on any previously sliding tab child."""
        info = getattr(self, "_tab_slide_restore", None)
        if info is not None:
            widget, orig_padx = info
            try:
                if widget.winfo_exists():
                    widget.pack_configure(padx=orig_padx)
            except Exception:
                pass
            self._tab_slide_restore = None

    def animate_tab_change(self, old_tab, new_tab):
        """Fast (~105ms) directional micro-slide (±24px -> 0px) when switching tabs."""
        self._clear_tab_transition_overlay()
        self._restore_tab_slide_widget()

        if self.notebook is None or old_tab is None or old_tab == new_tab:
            return
        if getattr(self, "reduce_motion_var", None) and self.reduce_motion_var.get():
            return
        if new_tab == 2 and getattr(self, "_operation_tab_building", False):
            return

        tab_frames = [
            getattr(self, "welcome_frame", None),
            getattr(self, "file_frame", None),
            getattr(self, "operation_frame", None),
            getattr(self, "settings_frame", None),
            getattr(self, "results_frame", None),
            getattr(self, "app_settings_frame", None),
            getattr(self, "help_frame", None),
        ]
        if not (0 <= new_tab < len(tab_frames)):
            return
        tab_frame = tab_frames[new_tab]
        if tab_frame is None:
            return

        children = tab_frame.winfo_children()
        if not children:
            return
        target = children[0]
        try:
            pinfo = target.pack_info()
        except Exception:
            return

        raw_padx = pinfo.get("padx", 0)
        if isinstance(raw_padx, (tuple, list)) and len(raw_padx) == 2:
            base_left, base_right = int(raw_padx[0]), int(raw_padx[1])
        else:
            val = int(str(raw_padx).split()[0]) if str(raw_padx).strip() else 0
            base_left = base_right = val

        orig_padx = (base_left, base_right)
        self._tab_slide_restore = (target, orig_padx)

        direction = 1 if new_tab > old_tab else -1  # +1: slide in from right, -1: from left
        offset_px = 24
        total_steps = 7
        state = {"step": 0}

        def tick():
            state["step"] += 1
            t = state["step"] / total_steps
            eased = 1.0 - ((1.0 - t) ** 3)
            rem = int(round(offset_px * (1.0 - eased)))
            try:
                if not target.winfo_exists():
                    self._tab_slide_restore = None
                    self._tab_transition_after_id = None
                    return
                if rem == 0 or state["step"] >= total_steps:
                    target.pack_configure(padx=orig_padx)
                    self._tab_slide_restore = None
                    self._tab_transition_after_id = None
                    return
                if direction > 0:
                    target.pack_configure(padx=(base_left + rem, max(0, base_right - rem)))
                else:
                    target.pack_configure(padx=(max(0, base_left - rem), base_right + rem))
                self._tab_transition_after_id = self.root.after(15, tick)
            except Exception:
                self._restore_tab_slide_widget()
                self._tab_transition_after_id = None

        if direction > 0:
            target.pack_configure(padx=(base_left + offset_px, max(0, base_right - offset_px)))
        else:
            target.pack_configure(padx=(max(0, base_left - offset_px), base_right + offset_px))
        self._tab_transition_after_id = self.root.after(15, tick)

    # Event handlers
    def on_tab_changed(self, event):
        """Handle tab change event"""
        if self.notebook is None:
            return
        new_tab = self.notebook.index(self.notebook.select())
        if self.notebook.tab(new_tab, "state") == "disabled":
            messagebox.showinfo(
                self.lang_manager.get("tab_locked", "Tab Locked"),
                self.lang_manager.get("tab_locked_msg", "Please select an operation and file first."),
            )
            # fall back to the last valid tab index
            try:
                self.notebook.select(self._previous_tab)
            except Exception:
                self.notebook.select(0)
        else:
            # store last selected tab index (avoid name collision with method)
            previous_tab = self._previous_tab
            self._previous_tab = new_tab
            self.controller.current_tab = new_tab
            if new_tab == 2:
                if getattr(self, "_operation_tab_built", False):
                    self._sync_operation_availability()
                else:
                    self._ensure_operation_tab_loaded(sync=False)
            elif new_tab == 3:
                self.update_settings_for_operation()
                self.show_pdf_preview(self.controller.selected_file)
            elif new_tab == 6 and not getattr(self, "_help_tab_built", False):
                self.create_help_tab()
            self.update_navigation_buttons()
            self.animate_tab_change(previous_tab, new_tab)

    def on_drag_enter(self, event):
        """Handle drag enter event - provide visual feedback"""
        pal = self._resolve_theme_palette()
        is_dark = pal.get("theme") == "dark"
        self.drop_label.config(
            bg="#052e16" if is_dark else "#f0fdf4",
            fg="#86efac" if is_dark else "#15803d",
            relief=tk.FLAT,
            bd=0,
            padx=14,
            pady=8,
            highlightbackground="#22c55e",
            highlightthickness=1,
        )
        self._update_canvas_border_color("#22c55e")

    def on_drag_leave(self, event):
        """Handle drag leave event - restore original appearance"""
        if not self.controller.selected_file:  # Only restore if no file is selected
            pal = self._resolve_theme_palette()
            self.drop_label.config(
                bg=pal["bg_card"],
                fg=pal["muted_text"],
                relief=tk.FLAT,
                bd=0,
                padx=0,
                pady=0,
                highlightthickness=0,
            )
            self._update_canvas_border_color("#3b4656" if pal.get("theme") == "dark" else "#cbd5e1")

    def handle_drop(self, event):
        """Handle file drop event"""
        try:
            files = self.root.tk.splitlist(event.data)
            if files:
                file_paths = [f.strip('"{}') for f in files]
                if (
                    self.controller.selected_operation == "merge"
                    and len(file_paths) < 2
                    and all(str(p).lower().endswith(".pdf") for p in file_paths)
                ):
                    messagebox.showwarning(
                        self.lang_manager.get("not_enough_files", "Not enough files"),
                        self.lang_manager.get(
                            "not_enough_merge",
                            "Please drop at least 2 PDF files to merge.",
                        ),
                    )
                    if hasattr(self, "drop_label") and self.drop_label:
                        self.on_drag_leave(None)
                    return

                success, message = self.controller.select_file(file_paths, allow_type_switch=True)

                if success:
                    if self.controller.selected_operation is None:
                        self.selected_operation_index = None
                        self.highlight_selected_operation(None)
                    self.update_file_display()
                    self._sync_operation_availability()
                    # Enable Operation tab (and Settings tab only if a compatible operation remains chosen)
                    self.notebook.tab(2, state="normal")
                    self.notebook.tab(3, state="normal" if self.controller.selected_operation else "disabled")
                    self.update_navigation_buttons()
                else:
                    messagebox.showwarning(self.lang_manager.get("invalid_file", "Invalid File"), message)
                    if self.controller.selected_file:
                        self.update_file_display()
                    elif hasattr(self, "drop_label") and self.drop_label:
                        self.on_drag_leave(None)  # Restore original appearance
            else:
                messagebox.showwarning(
                    self.lang_manager.get("no_file", "No File"),
                    self.lang_manager.get("no_file_msg", "No file was dropped."),
                )
                if hasattr(self, "drop_label") and self.drop_label:
                    self.on_drag_leave(None)  # Restore original appearance
        except Exception as e:
            messagebox.showerror(
                self.lang_manager.get("drop_error", "Drop Error"),
                f"{self.lang_manager.get('drop_error_msg', 'An error occurred while processing the dropped file:')} {str(e)}",
            )
            if hasattr(self, "drop_label") and self.drop_label:
                self.on_drag_leave(None)  # Restore original appearance

    def browse_file(self, event=None):
        """Browse for PDF or JPG file(s) — works before or after choosing an operation."""
        if self.controller.selected_operation == "jpg_to_pdf":
            file_paths = filedialog.askopenfilenames(
                title=self.lang_manager.get("select_jpg", "Select Image File (JPG / PNG)"),
                filetypes=[("Image files (JPG / PNG)", "*.jpg;*.jpeg;*.png;*.webp;*.bmp"), ("All files", "*.*")],
            )
        elif self.controller.selected_operation == "word_to_pdf":
            file_paths = filedialog.askopenfilenames(
                title=self.lang_manager.get("select_docx", "Select Word Document (.docx / .doc)"),
                filetypes=[("Word documents (*.docx, *.doc)", "*.docx;*.doc"), ("All files", "*.*")],
            )
        elif self.controller.selected_operation == "merge":
            file_paths = filedialog.askopenfilenames(
                title=self.lang_manager.get(
                    "select_merge_files",
                    "Select PDF Files to Merge (Select multiple files)",
                ),
                filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            )
        else:
            file_paths = filedialog.askopenfilenames(
                title=self.lang_manager.get("select_pdf", "Select PDF, Image, or Word File(s)"),
                filetypes=[
                    ("Supported Files (PDF, Image, Word)", "*.pdf;*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.docx;*.doc"),
                    ("PDF files", "*.pdf"),
                    ("Image files (JPG / PNG)", "*.jpg;*.jpeg;*.png;*.webp;*.bmp"),
                    ("Word documents (*.docx, *.doc)", "*.docx;*.doc"),
                    ("All files", "*.*"),
                ],
            )

        if not file_paths:
            return

        if (
            self.controller.selected_operation == "merge"
            and len(file_paths) < 2
            and all(str(p).lower().endswith(".pdf") for p in file_paths)
        ):
            messagebox.showwarning(
                self.lang_manager.get("not_enough_files", "Not enough files"),
                self.lang_manager.get(
                    "not_enough_merge_select",
                    "Please select at least 2 PDF files to merge.",
                ),
            )
            return

        success, message = self.controller.select_file(list(file_paths), allow_type_switch=True)
        if success:
            if self.controller.selected_operation is None:
                self.selected_operation_index = None
                self.highlight_selected_operation(None)
            self.update_file_display()
            self._sync_operation_availability()
            if self.notebook is not None:
                self.notebook.tab(2, state="normal")
                self.notebook.tab(3, state="normal" if self.controller.selected_operation else "disabled")
            self.update_navigation_buttons()
        else:
            messagebox.showerror(self.lang_manager.get("error", "Error"), message)

    def browse_merge_second_file(self):
        """Browse for the second PDF to merge"""
        file_path = filedialog.askopenfilename(
            title=self.lang_manager.get("select_second_merge_pdf", "Select Second PDF File to Merge"),
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            defaultextension=".pdf",
        )

        if file_path:
            # Basic validation: ensure it's a PDF
            if not file_path.lower().endswith(".pdf"):
                messagebox.showwarning(
                    self.lang_manager.get("invalid_file", "Invalid File"),
                    self.lang_manager.get("invalid_pdf", "Please select a .pdf file for merging."),
                )
                return

            # Update UI and internal variable
            self.merge_second_file_var.set(file_path)
            self.merge_second_label.config(text=os.path.basename(file_path), foreground="green")

    def show_pdf_info(self):
        """Show information about the selected PDF"""
        info = self.controller.get_pdf_info()
        if info and "error" not in info:
            info_text = self.lang_manager.get("pdf_info_pages", "Pages: {pages}").format(
                pages=info.get("pages", "Unknown")
            )
            info_text += "\n" + self.lang_manager.get("pdf_info_size", "Size: {size} KB").format(
                size=f"{info.get('file_size', 0) / 1024:.1f}"
            )
            if hasattr(self, "file_label") and self.file_label:
                current_text = self.file_label.cget("text")
                self.file_label.config(
                    text=self.lang_manager.get("file_info_format", "{current}\n{info}").format(
                        current=current_text, info=info_text
                    )
                )
        elif info and "error" in info:
            messagebox.showerror(
                self.lang_manager.get("error", "Error"),
                f"{self.lang_manager.get('could_not_read_pdf', 'Could not read PDF:')} {info['error']}",
            )

    def _activate_selected_operation(self, op_name: str, card_index: int, requires_pro: bool = False):
        """Select an operation and navigate to Settings (Tab 3) if compatible files are loaded, else File (Tab 1)."""
        has_pro_access = bool(
            self.controller.is_pro_activated or getattr(self.controller, "pro_trial_active", False)
        )
        if requires_pro and not has_pro_access:
            self.update_manager.show_pro_dialog(self)
            return

        resolved_idx = getattr(self, "_op_index_map", {}).get(op_name, card_index)
        self.controller.select_operation(op_name)
        self.highlight_selected_operation(resolved_idx)
        self.update_file_tab_ui()
        self.update_settings_for_operation()

        if self.notebook is None:
            return

        files = getattr(self.controller, "selected_files", []) or []
        if not files:
            self.notebook.tab(3, state="disabled")
            self.notebook.select(1)  # Go to File tab to pick a compatible file
            self.update_navigation_buttons()
            return

        if op_name == "merge" and len(files) < 2:
            messagebox.showwarning(
                self.lang_manager.get("not_enough_files", "Not enough files"),
                self.lang_manager.get("not_enough_merge_select", "Please select at least 2 PDF files to merge."),
            )
            self.notebook.tab(3, state="disabled")
            self.notebook.select(1)
            self.update_navigation_buttons()
            return

        if self.controller.is_batch_restricted():
            self.update_manager.show_pro_dialog(self)
            self.update_navigation_buttons()
            return

        self.notebook.tab(3, state="normal")
        self.notebook.select(3)  # Go directly to Settings tab
        self.update_navigation_buttons()

    # Operation selection methods
    def select_compress(self):
        self._activate_selected_operation("compress", 0)

    def select_split(self):
        self._activate_selected_operation("split", 1)

    def select_merge(self):
        self._activate_selected_operation("merge", 2)

    def select_jpg_to_pdf(self):
        self._activate_selected_operation("jpg_to_pdf", 3)

    def select_to_jpg(self):
        self._activate_selected_operation("to_jpg", 4)

    def select_rotate(self):
        self._activate_selected_operation("rotate", 5)

    def select_repair(self):
        self._activate_selected_operation("repair", 6)

    def highlight_selected_operation(self, selected_index):
        """Highlight the selected operation button while preserving file/Pro disabled states."""
        self.selected_operation_index = selected_index
        if getattr(self, "operation_card_meta", None):
            for meta in self.operation_card_meta:
                file_ok = meta.get("file_compatible", True)
                pro_ok = meta.get("pro_unlocked", True)
                self._set_operation_card_state(
                    meta["card"],
                    meta["widgets"],
                    is_selected=(meta["index"] == selected_index and file_ok and pro_ok),
                    is_hover=False,
                    is_disabled=not pro_ok,
                    is_incompatible=not file_ok,
                )
            return
        for i, card in enumerate(self.operation_cards):
            frame, widgets = card
            self._set_operation_card_state(
                frame,
                widgets,
                is_selected=(i == selected_index),
                is_hover=False,
            )

    def update_settings_for_operation(self):
        """Update settings tab based on selected operation - delegated to OperationSettingsUI"""
        from .operation_settings import OperationSettingsUI

        # Clear existing settings
        for widget in self.settings_container.winfo_children():
            widget.destroy()

        # Create operation settings manager
        ops_ui = OperationSettingsUI(self.settings_container, self.lang_manager, self.controller)

        # Assign variables to the manager
        ops_ui.quality_var = self.quality_var
        ops_ui.rotation_var = self.rotation_var
        ops_ui.img_quality_var = self.img_quality_var
        ops_ui.split_var = self.split_var
        ops_ui.page_range_var = self.page_range_var
        ops_ui.repair_var = self.repair_var
        ops_ui.merge_var = self.merge_var
        ops_ui.ocr_output_format_var = self.ocr_output_format_var
        ops_ui.use_default_output = self.use_default_output
        ops_ui.output_path_var = self.output_path_var

        # Create appropriate settings based on operation
        if self.controller.selected_operation == "compress":
            ops_ui.create_compress_settings(
                self.quality_var,
                lambda: ops_ui.update_compression_visual(self.quality_var),
                grayscale_var=self.compress_grayscale_var,
                preserve_text_var=self.compress_preserve_text_var,
                on_upgrade_callback=lambda: self.update_manager.show_pro_dialog(self),
            )
            self.ultra_radio = ops_ui.ultra_radio
            self.ultra_pro_badge = ops_ui.ultra_pro_badge
            self._ultra_base_label = ops_ui._ultra_base_label
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "rotate":
            ops_ui.create_rotate_settings(
                self.rotation_var,
                on_change_callback=lambda: self.show_pdf_preview(self.controller.selected_file)
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "split":
            ops_ui.create_split_settings(self.split_var, self.page_range_var)
            ops_ui.create_output_path_selection(
                True, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "jpg_to_pdf":
            ops_ui.create_jpg_to_pdf_settings(
                page_size_var=self.jpg_to_pdf_page_size_var,
                margin_var=self.jpg_to_pdf_margin_var,
                quality_var=self.jpg_to_pdf_quality_var,
                on_files_changed=self._on_merge_files_changed,
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "to_jpg":
            ops_ui.create_to_jpg_settings(self.img_quality_var)
            ops_ui.create_output_path_selection(
                True, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "repair":
            ops_ui.create_repair_settings(self.repair_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "merge":
            ops_ui.create_merge_settings(
                self.merge_var,
                self.controller.selected_files,
                on_files_changed=self._on_merge_files_changed,
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "to_word":
            ops_ui.create_to_word_settings()
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "to_excel":
            ops_ui.create_to_excel_settings()
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "to_powerpoint":
            ops_ui.create_to_powerpoint_settings(self.img_quality_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "word_to_pdf":
            ops_ui.create_word_to_pdf_settings()
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "to_txt":
            ops_ui.create_to_txt_settings()
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "to_ocr":
            ops_ui.create_to_ocr_settings(self.ocr_output_format_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "extract_info":
            ops_ui.create_extract_info_settings()
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "encrypt":
            ops_ui.create_encrypt_settings(self.encrypt_password_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "watermark":
            ops_ui.create_watermark_settings(self.watermark_text_var, self.watermark_opacity_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "sanitize":
            ops_ui.create_sanitize_settings(self.sanitize_annots_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "decrypt":
            ops_ui.create_decrypt_settings(self.decrypt_password_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "redact":
            ops_ui.create_redact_settings(
                self.redact_terms_var,
                sanitize_var=self.redact_sanitize_var,
                regions_holder=self.redact_regions_holder,
                style_var=self.redact_style_var,
                color_var=self.redact_color_var,
                label_var=self.redact_label_var,
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "organize":
            ops_ui.create_organize_settings(self.organize_page_plan_holder)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "sign":
            ops_ui.create_sign_settings(
                self.sign_image_path_var,
                self.sign_page_spec_var,
                self.sign_position_var,
                self.sign_width_pct_var,
                self.sign_opacity_var,
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "page_numbers":
            ops_ui.create_page_numbers_settings(
                self.page_num_position_var,
                self.page_num_format_var,
                self.page_num_start_var,
                self.page_num_size_var,
                self.page_num_spec_var,
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "flatten":
            ops_ui.create_flatten_settings(self.flatten_annots_var, self.flatten_widgets_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "crop":
            ops_ui.create_crop_settings(
                self.crop_left_mm_var,
                self.crop_top_mm_var,
                self.crop_right_mm_var,
                self.crop_bottom_mm_var,
                self.crop_page_spec_var,
            )
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "pdfa":
            ops_ui.create_pdfa_settings(self.pdfa_title_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )
        elif self.controller.selected_operation == "remove_blank_pages":
            ops_ui.create_remove_blank_pages_settings(self.blank_sensitivity_var)
            ops_ui.create_output_path_selection(
                False, self.use_default_output, self.output_path_var, self._on_browse_output
            )

        op_display_names = {
            "compress": self.lang_manager.get("op_compress", "PDF Compress"),
            "split": self.lang_manager.get("op_split", "PDF Split"),
            "merge": self.lang_manager.get("op_merge", "PDF Merge"),
            "jpg_to_pdf": self.lang_manager.get("op_jpg_to_pdf", "Image to PDF"),
            "to_jpg": self.lang_manager.get("op_to_jpg", "PDF to JPG"),
            "rotate": self.lang_manager.get("op_rotate", "PDF Rotate"),
            "repair": self.lang_manager.get("op_repair", "PDF Repair"),
            "to_word": self.lang_manager.get("op_to_word", "Convert to DOCX"),
            "to_excel": self.lang_manager.get("op_to_excel", "PDF to Excel"),
            "to_powerpoint": self.lang_manager.get("op_to_pptx", "PDF to PowerPoint"),
            "word_to_pdf": self.lang_manager.get("op_word_to_pdf", "Word to PDF"),
            "to_txt": self.lang_manager.get("op_to_txt", "Extract Text"),
            "extract_info": self.lang_manager.get("op_extract", "Extract Info"),
            "sanitize": self.lang_manager.get("op_sanitize", "Metadata Wipe"),
            "decrypt": self.lang_manager.get("op_decrypt", "Unlock PDF"),
            "organize": self.lang_manager.get("op_organize", "Organize Pages"),
            "sign": self.lang_manager.get("op_sign", "PNG Signature"),
            "page_numbers": self.lang_manager.get("op_page_numbers", "Page Numbers"),
            "flatten": self.lang_manager.get("op_flatten", "Flatten PDF"),
            "crop": self.lang_manager.get("op_crop", "Crop Margins"),
            "pdfa": self.lang_manager.get("op_pdfa", "PDF/A Archive"),
            "remove_blank_pages": self.lang_manager.get("op_remove_blank_pages", "Remove Blank Pages"),
            "to_ocr": self.lang_manager.get("op_to_ocr", "OCR Scan"),
            "encrypt": self.lang_manager.get("op_encrypt", "AES-256 Encrypt"),
            "watermark": self.lang_manager.get("op_watermark", "Watermark"),
            "redact": self.lang_manager.get("op_redact", "Redact PDF"),
        }
        operation_name = op_display_names.get(
            self.controller.selected_operation,
            self.controller.selected_operation.replace("_", " ").title(),
        )
        self.settings_label.config(text=f"Settings for {operation_name}")
        # Update Execute/Next button state based on current operation settings
        self._update_execute_button_state()

        # If merge operation, ensure we react to second-file selection changes
        try:
            # Remove any existing trace to avoid duplicate traces. Only attempt
            # removal when we actually have a stored trace id.
            trace_id = getattr(self, "_merge_trace_id", None)
            if trace_id:
                try:
                    # Prefer the modern API if available, otherwise fall back
                    # to older trace_vdelete semantics. We avoid calling
                    # trace_vdelete with a None id which raises TclError.
                    if hasattr(self.merge_second_file_var, "trace_remove"):
                        # trace_remove expects the ops name like 'write'
                        self.merge_second_file_var.trace_remove("write", trace_id)
                    else:
                        # Older tkinter uses trace_vdelete(mode, callbackname)
                        self.merge_second_file_var.trace_vdelete("w", trace_id)
                except Exception:
                    logger.debug(
                        "Error removing existing trace for merge second file variable",
                        exc_info=True,
                    )

            # Add trace to update the execute button when second file is chosen.
            # Prefer trace_add if available (modern tkinter), otherwise use trace.
            try:
                if hasattr(self.merge_second_file_var, "trace_add"):
                    self._merge_trace_id = self.merge_second_file_var.trace_add(
                        "write", lambda *args: self._update_execute_button_state()
                    )
                else:
                    self._merge_trace_id = self.merge_second_file_var.trace(
                        "w", lambda *args: self._update_execute_button_state()
                    )
            except Exception:
                logger.debug("Error setting trace for merge second file variable", exc_info=True)
        except Exception:
            logger.debug("Unexpected error handling merge second file trace", exc_info=True)

    def _on_browse_output(self):
        """Unified browse handler that picks file or directory depending on operation."""
        try:
            # If split or PDF->JPG operations, prefer directory
            op = getattr(self.controller, "selected_operation", None)
            if op in ("split", "to_jpg"):
                self.browse_output_directory()
            else:
                self.browse_output_file()
        except Exception:
            # Fallback to file browser if controller state is unavailable
            self.browse_output_file()

    def browse_output_file(self):
        """Browse for output file location"""
        if self.controller.selected_file:
            initial_dir = os.path.dirname(self.controller.selected_file)
            base_name = os.path.splitext(os.path.basename(self.controller.selected_file))[0]
        else:
            initial_dir = os.path.expanduser("~")
            base_name = "output"

        file_path = filedialog.asksaveasfilename(
            title="Select Output File",
            initialdir=initial_dir,
            initialfile=self._get_default_output_filename(base_name),
            filetypes=self._get_output_filetypes(),
        )
        if file_path:
            self.output_path_var.set(file_path)

    def _get_default_output_filename(self, base_name):
        """Return a sensible default output name for the selected operation."""
        operation = self.controller.selected_operation
        if operation == "to_word":
            return f"{base_name}.docx"
        if operation == "to_excel":
            return f"{base_name}.xlsx"
        if operation == "to_powerpoint":
            return f"{base_name}.pptx"
        if operation == "word_to_pdf":
            return f"{base_name}.pdf"
        if operation == "to_txt":
            return f"{base_name}.txt"
        if operation == "jpg_to_pdf":
            return f"{base_name}.pdf"
        if operation == "to_ocr":
            fmt = self.ocr_output_format_var.get()
            if fmt == "pdfa":
                return f"{base_name}_ocr_pdfa.pdf"
            ext_map = {"docx": ".docx", "pdf": ".pdf"}
            extension = ext_map.get(fmt, ".txt")
            return f"{base_name}_ocr{extension}"
        if operation == "extract_info":
            return f"{base_name}_info.txt"
        if operation == "encrypt":
            return f"{base_name}_encrypted.pdf"
        if operation == "watermark":
            return f"{base_name}_watermarked.pdf"
        if operation == "sanitize":
            return f"{base_name}_sanitized.pdf"
        if operation == "decrypt":
            return f"{base_name}_unlocked.pdf"
        if operation == "redact":
            return f"{base_name}_redacted.pdf"
        if operation == "organize":
            return f"{base_name}_organized.pdf"
        if operation == "sign":
            return f"{base_name}_signed.pdf"
        if operation == "page_numbers":
            return f"{base_name}_numbered.pdf"
        if operation == "flatten":
            return f"{base_name}_flattened.pdf"
        if operation == "crop":
            return f"{base_name}_cropped.pdf"
        if operation == "pdfa":
            return f"{base_name}_pdfa.pdf"
        return f"{base_name}_{operation}.pdf"

    def _get_output_filetypes(self):
        """Return save dialog file types for the selected operation."""
        operation = self.controller.selected_operation
        if operation == "to_word":
            return [("DOCX files", "*.docx"), ("All files", "*.*")]
        if operation == "to_excel":
            return [("Excel workbooks", "*.xlsx"), ("All files", "*.*")]
        if operation == "to_powerpoint":
            return [("PowerPoint presentations", "*.pptx"), ("All files", "*.*")]
        if operation == "to_txt":
            return [("Text files", "*.txt"), ("All files", "*.*")]
        if operation == "to_ocr":
            fmt = self.ocr_output_format_var.get()
            if fmt == "docx":
                return [("DOCX files", "*.docx"), ("All files", "*.*")]
            if fmt in ("pdf", "pdfa"):
                return [("PDF files", "*.pdf"), ("All files", "*.*")]
            return [("Text files", "*.txt"), ("All files", "*.*")]
        if operation == "extract_info":
            return [("Text files", "*.txt"), ("All files", "*.*")]
        return [("PDF files", "*.pdf"), ("All files", "*.*")]

    def browse_output_directory(self):
        """Browse for output directory location"""
        if self.controller.selected_file:
            initial_dir = os.path.dirname(self.controller.selected_file)
        else:
            initial_dir = os.path.expanduser("~")

        dir_path = filedialog.askdirectory(
            title=self.lang_manager.get("select_output_dir", "Select Output Directory"),
            initialdir=initial_dir,
        )

        if dir_path:
            self.output_path_var.set(dir_path)

    # Navigation methods
    def next_tab(self):
        """Move to next tab, execute operation, or open output file"""
        current_tab = self.controller.current_tab

        # If on settings tab (tab 3, index 3), execute operation
        if current_tab == 3:
            if self.can_proceed_to_next():
                self.execute_operation()
        # If on results tab (tab 4, index 4), open output file/folder
        elif current_tab == 4 and self.controller.current_output:
            self.open_output_file()
        elif current_tab == 2 and self.controller.selected_operation and not self.controller.selected_file:
            self.notebook.select(1)
        elif current_tab < 4:
            if self.can_proceed_to_next():
                self.notebook.select(current_tab + 1)

    def previous_tab(self):
        """Move to previous tab"""
        current_tab = getattr(self.controller, "current_tab", None)
        if current_tab is None:
            # fallback to notebook current index
            try:
                current_tab = self.notebook.index(self.notebook.select())
            except Exception:
                current_tab = 0

        if current_tab > 0:
            target = current_tab - 1
            try:
                self.notebook.tab(target, state="normal")
                self.notebook.select(target)
            except Exception:
                # fallback to first tab
                self.notebook.select(0)

    def can_proceed_to_next(self):
        """Check if user can proceed to next tab"""
        current_tab = self.controller.current_tab
        can_proceed, message = self.controller.can_proceed_to_tab(current_tab + 1)

        if not can_proceed:
            messagebox.showwarning(self.lang_manager.get("warning", "Warning"), message)
            if self.controller.is_batch_restricted():
                self.update_manager.show_pro_dialog(self)

        return can_proceed

    def open_output_file(self):
        """Open the output file or folder"""
        if self.controller.current_output:
            try:
                output_path = self.controller.current_output

                if os.path.isfile(output_path) or os.path.isdir(output_path):
                    if not safe_open_file_or_folder(output_path):
                        messagebox.showerror(
                            self.lang_manager.get("error", "Error"),
                            self.lang_manager.get("could_not_open", "Could not open output file/folder."),
                        )
                else:
                    messagebox.showwarning(
                        self.lang_manager.get("file_not_found", "File Not Found"),
                        f"{self.lang_manager.get('output_not_found', 'Output file/folder not found:')} {output_path}",
                    )
            except Exception as e:
                logger.error(f"Error opening output: {e}", exc_info=True)
                messagebox.showerror(
                    self.lang_manager.get("error", "Error"),
                    f"{self.lang_manager.get('could_not_open_output', 'Could not open output:')} {str(e)}",
                )
        else:
            messagebox.showwarning(
                self.lang_manager.get("no_output", "No Output"),
                self.lang_manager.get("no_output_msg", "No output file available to open."),
            )

    def update_navigation_buttons(self):
        """Update navigation button states and label"""
        if self.back_btn is None or self.next_btn is None:
            return
        current_tab = self.controller.current_tab

        # Hide/show back button based on current tab
        if current_tab == 0:
            self.back_btn.pack_forget()
        else:
            # Show back button if it's not already visible
            if not self.back_btn.winfo_ismapped():
                self.back_btn.pack(side="left", padx=(0, 6), before=self.next_btn)
            self.back_btn.config(state="normal")

        hint_text = ""

        # If on options tab, change Next to Execute
        if current_tab == 3:
            self.next_btn.config(
                text=self.lang_manager.get("nav_execute", "Execute"), state="normal", style="Accent.TButton"
            )
        # If on results tab with successful output, change to "Open Output"
        elif current_tab == 4 and self.controller.current_output:
            self.next_btn.config(
                text=self.lang_manager.get("nav_open_output", "📂 Open"), state="normal", style="Accent.TButton"
            )
        elif current_tab == 0:
            self.next_btn.config(
                text=self.lang_manager.get("nav_next", "Next →"), state="normal", style="Accent.TButton"
            )
        elif current_tab == 1:
            if self.controller.selected_file:
                self.next_btn.config(
                    text=self.lang_manager.get("nav_next", "Next →"), state="normal", style="Accent.TButton"
                )
            else:
                self.next_btn.config(
                    text=self.lang_manager.get("nav_next", "Next →"), state="disabled", style="DisabledAccent.TButton"
                )
                hint_text = self.lang_manager.get("nav_hint_select_file", "Select a file to continue")
        elif current_tab == 2:
            has_op = bool(self.controller.selected_operation)
            has_file = bool(self.controller.selected_file)
            if self.controller.selected_operation == "merge" and len(getattr(self.controller, "selected_files", [])) < 2:
                has_op = False
            if has_op and has_file:
                self.next_btn.config(
                    text=self.lang_manager.get("nav_next", "Next →"), state="normal", style="Accent.TButton"
                )
            elif has_op and not has_file:
                self.next_btn.config(
                    text=self.lang_manager.get("nav_next", "Next →"), state="normal", style="Accent.TButton"
                )
                hint_text = self.lang_manager.get("nav_hint_select_file", "Select a file to continue")
            else:
                self.next_btn.config(
                    text=self.lang_manager.get("nav_next", "Next →"), state="disabled", style="DisabledAccent.TButton"
                )
                if self.controller.selected_operation == "merge" and len(getattr(self.controller, "selected_files", [])) < 2:
                    hint_text = self.lang_manager.get("nav_hint_select_merge", "Select at least 2 PDFs to merge")
                else:
                    hint_text = self.lang_manager.get("nav_hint_select_op", "Choose an operation to continue")
        else:
            self.next_btn.config(state="disabled", style="DisabledAccent.TButton")

        if getattr(self, "nav_hint_label", None) is not None:
            self.nav_hint_label.config(text=hint_text)

    def _on_next_btn_click(self, event=None):
        """Show an explanatory balloon if the user clicks Next while it is disabled."""
        try:
            if "disabled" not in self.next_btn.state():
                return
        except Exception:
            return

        current_tab = self.controller.current_tab
        if current_tab == 1 and not self.controller.selected_file:
            msg = self.lang_manager.get("balloon_select_file", "Please select a file first.")
        elif current_tab == 2:
            if self.controller.selected_operation == "merge" and len(getattr(self.controller, "selected_files", [])) < 2:
                msg = self.lang_manager.get("balloon_select_merge", "Please select at least 2 PDF files to merge.")
            else:
                msg = self.lang_manager.get("balloon_select_op", "Please select a PDF operation first.")
        else:
            msg = self.lang_manager.get("balloon_cannot_proceed", "Cannot proceed from this step.")

        self._show_next_disabled_balloon(msg)

    def _show_next_disabled_balloon(self, message: str):
        """Display a temporary speech-balloon tooltip above the Next button."""
        existing = getattr(self, "_next_balloon", None)
        if existing is not None:
            try:
                existing.destroy()
            except Exception:
                pass

        balloon = tk.Toplevel(self.root)
        balloon.wm_overrideredirect(True)
        balloon.attributes("-topmost", True)
        self._next_balloon = balloon

        frame = tk.Frame(
            balloon,
            bg="#1e293b",
            highlightbackground="#475569",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        frame.pack()
        tk.Label(
            frame,
            text=f"ℹ  {message}",
            font=(CommonElements.FONT, 9),
            bg="#1e293b",
            fg="#f8fafc",
        ).pack()

        balloon.update_idletasks()
        bx = self.next_btn.winfo_rootx() + (self.next_btn.winfo_width() // 2) - (balloon.winfo_width() // 2)
        by = self.next_btn.winfo_rooty() - balloon.winfo_height() - 8
        balloon.geometry(f"+{max(0, bx)}+{max(0, by)}")

        def _close():
            try:
                if self._next_balloon is balloon:
                    balloon.destroy()
                    self._next_balloon = None
            except Exception:
                pass

        self.root.after(2600, _close)

    def start_new_operation(self):
        """Reset for a new operation"""
        # Reset controller state
        self.controller.selected_operation = None
        self.selected_operation_index = None
        self.controller.selected_file = None
        self.controller.current_output = None
        self.redact_regions_holder["pdf_path"] = None
        self.redact_regions_holder["regions"] = []

        # Reset UI state
        self.update_file_display()
        self.update_navigation_buttons()

        # Clear PDF preview
        if hasattr(self, "pdf_preview_canvas") and self.pdf_preview_canvas:
            self.show_pdf_preview(None)
        if hasattr(self, "pdf_preview_image"):
            self.pdf_preview_image = None

        # Clear results
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete("1.0", tk.END)
        self.results_text.insert(
            "1.0",
            self.lang_manager.get(
                "results_placeholder",
                "When selected operation finishes, the results will be displayed here.\nPlease go back and select the operation.",
            ),
        )
        self.results_text.config(state=tk.DISABLED)

        # Keep Operation tab accessible; lock Settings/Results until ready
        self.notebook.tab(2, state="normal")
        self.notebook.tab(3, state="disabled")
        self.notebook.tab(4, state="disabled")
        self.selected_operation_index = None
        self._sync_operation_availability()

        for frame, widgets in getattr(self, "operation_cards", []):
            self._set_operation_card_state(frame, widgets, is_selected=False, is_hover=False)

        # Go to operation selection tab
        self.notebook.select(1)

    def execute_operation(self):
        """Execute the selected PDF operation"""
        if not self.controller.selected_file or not self.controller.selected_operation:
            messagebox.showwarning(
                self.lang_manager.get("warning", "Warning"),
                self.lang_manager.get("select_first", "Please select a file and operation first!"),
            )
            return

        if self.controller.operation_running:
            messagebox.showinfo(
                self.lang_manager.get("info", "Info"),
                self.lang_manager.get("already_running", "Operation is already running!"),
            )
            return

        # Move to results tab
        self.notebook.tab(4, state="normal")
        self.notebook.select(4)  # Results tab

        # Clear previous results and reset progress
        self.progress.config(mode="determinate", value=0)
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete("1.0", tk.END)
        self.results_text.insert("1.0", self.lang_manager.get("results_starting", "Starting operation...\n"))
        self.results_text.config(state=tk.DISABLED)

        # Start progress animation
        self.progress.config(mode="indeterminate")
        self.progress.start()

        # Collect settings from UI
        self.collect_operation_settings()

        # Prepare output paths
        use_default = self.use_default_output.get()
        custom_path = self.output_path_var.get().strip() if not use_default else None
        output_path, output_dir = self.controller.prepare_output_paths(custom_path, use_default)

        # Start operation
        success, message = self.controller.execute_operation_async(output_path, output_dir)

        if not success:
            messagebox.showerror(self.lang_manager.get("error", "Error"), message)
            self.progress.stop()

    def collect_operation_settings(self):
        """Collect operation settings from UI and pass to controller"""
        settings = {}

        if self.controller.selected_operation == "compress":
            settings["quality"] = self.quality_var.get()
            settings["grayscale"] = bool(self.compress_grayscale_var.get())
            settings["preserve_text"] = bool(self.compress_preserve_text_var.get())
        elif self.controller.selected_operation == "jpg_to_pdf":
            settings["jpg_page_size"] = self.jpg_to_pdf_page_size_var.get()
            settings["jpg_margin"] = self.jpg_to_pdf_margin_var.get()
            settings["jpg_quality"] = self.jpg_to_pdf_quality_var.get()
        elif self.controller.selected_operation == "rotate":
            settings["angle"] = self.rotation_var.get()
        elif self.controller.selected_operation == "split":
            settings["method"] = self.split_var.get()
            settings["page_range"] = self.page_range_var.get()
        elif self.controller.selected_operation == "to_jpg":
            settings["quality"] = self.img_quality_var.get()
            # Map quality to DPI
            dpi_map = {"low": 150, "medium": 200, "high": 300}
            settings["dpi"] = dpi_map.get(settings["quality"], 200)
        elif self.controller.selected_operation == "to_powerpoint":
            settings["quality"] = self.img_quality_var.get()
            dpi_map = {"low": 100, "medium": 150, "high": 220}
            settings["dpi"] = dpi_map.get(settings["quality"], 150)
        elif self.controller.selected_operation == "repair":
            settings["recover_structure"] = self.repair_var.get()
        elif self.controller.selected_operation == "merge":
            settings["add_page_numbers"] = self.merge_var.get()
            # Include second file and order for merge operation
            second = self.merge_second_file_var.get().strip()
            settings["second_file"] = second if second else None
            settings["merge_order"] = self.merge_order_var.get()  # 'end' or 'beginning'
        elif self.controller.selected_operation == "to_ocr":
            settings["ocr_output_format"] = self.ocr_output_format_var.get()
        elif self.controller.selected_operation == "encrypt":
            settings["encrypt_password"] = self.encrypt_password_var.get()
        elif self.controller.selected_operation == "watermark":
            settings["watermark_text"] = self.watermark_text_var.get()
            settings["watermark_opacity"] = self.watermark_opacity_var.get()
        elif self.controller.selected_operation == "sanitize":
            settings["strip_annotations"] = self.sanitize_annots_var.get()
        elif self.controller.selected_operation == "decrypt":
            settings["decrypt_password"] = self.decrypt_password_var.get()
        elif self.controller.selected_operation == "redact":
            cur_pdf = getattr(self.controller, "selected_file", None)
            if self.redact_regions_holder.get("pdf_path") != cur_pdf:
                self.redact_regions_holder["pdf_path"] = cur_pdf
                self.redact_regions_holder["regions"] = []
            settings["redact_terms"] = self.redact_terms_var.get()
            settings["redact_regions"] = list(self.redact_regions_holder.get("regions") or [])
            settings["redact_style"] = self.redact_style_var.get() or "black"
            settings["redact_color"] = self.redact_color_var.get() or "#111827"
            settings["redact_label"] = self.redact_label_var.get()
            settings["redact_sanitize"] = bool(self.redact_sanitize_var.get())
        elif self.controller.selected_operation == "organize":
            settings["organize_page_plan"] = list(self.organize_page_plan_holder.get("plan") or [])
        elif self.controller.selected_operation == "sign":
            settings["sign_image_path"] = self.sign_image_path_var.get().strip()
            settings["sign_page_spec"] = self.sign_page_spec_var.get().strip() or "last"
            settings["sign_position"] = self.sign_position_var.get().strip() or "bottom_right"
            settings["sign_width_pct"] = float(self.sign_width_pct_var.get() or 25.0)
            settings["sign_opacity"] = float(self.sign_opacity_var.get() or 1.0)
        elif self.controller.selected_operation == "page_numbers":
            settings["page_num_position"] = self.page_num_position_var.get().strip() or "bottom_center"
            settings["page_num_format"] = self.page_num_format_var.get().strip() or "1_of_n"
            settings["page_num_start"] = int(self.page_num_start_var.get() or 1)
            settings["page_num_size"] = float(self.page_num_size_var.get() or 10.0)
            settings["page_num_spec"] = self.page_num_spec_var.get().strip() or "all"
        elif self.controller.selected_operation == "flatten":
            settings["flatten_annots"] = bool(self.flatten_annots_var.get())
            settings["flatten_widgets"] = bool(self.flatten_widgets_var.get())
        elif self.controller.selected_operation == "crop":
            settings["crop_left_mm"] = float(self.crop_left_mm_var.get() or 0.0)
            settings["crop_top_mm"] = float(self.crop_top_mm_var.get() or 0.0)
            settings["crop_right_mm"] = float(self.crop_right_mm_var.get() or 0.0)
            settings["crop_bottom_mm"] = float(self.crop_bottom_mm_var.get() or 0.0)
            settings["crop_page_spec"] = self.crop_page_spec_var.get().strip() or "all"
        elif self.controller.selected_operation == "pdfa":
            settings["pdfa_title"] = self.pdfa_title_var.get().strip()
        elif self.controller.selected_operation == "remove_blank_pages":
            settings["blank_sensitivity"] = self.blank_sensitivity_var.get() or "standard"

        self.controller.set_operation_settings(settings)

    def update_progress(self, value):
        """Update progress bar (callback from controller)"""
        if hasattr(self, "progress"):
            self.root.after(0, lambda: self._apply_progress_update(value))

    def _apply_progress_update(self, value):
        """Apply a progress update on the Tk main thread."""
        if hasattr(self, "progress"):
            self.progress.stop()
            self.progress.config(mode="determinate", value=value)
            self.root.update_idletasks()

    def _append_results_line(self, message):
        """Append a line to the results box on the Tk main thread."""
        if not message or not getattr(self, "results_text", None):
            return
        self.results_text.config(state=tk.NORMAL)
        self.results_text.insert(tk.END, f"{message}\n")
        self.results_text.see(tk.END)
        self.results_text.config(state=tk.DISABLED)

    def operation_status_updated(self, message):
        """Handle live status updates from long-running operations."""
        self.root.after(0, lambda: self._append_results_line(message))

    def operation_completed(self, success, message, output_location):
        """Handle operation completion (callback from controller)"""
        self.root.after(0, lambda: self._apply_operation_completed(success, message, output_location))

    def _apply_operation_completed(self, success, message, output_location):
        """Apply operation completion updates on the Tk main thread."""
        self.progress.stop()
        self.progress.config(mode="determinate", value=100 if success else 0)

        self.results_text.config(state=tk.NORMAL)
        self.results_text.insert(
            tk.END,
            "\n" + self.lang_manager.get("results_operation_completed", "Operation completed!") + "\n",
        )
        status_value = (
            self.lang_manager.get("results_success", "Success")
            if success
            else self.lang_manager.get("results_failed", "Failed")
        )
        self.results_text.insert(
            tk.END,
            f"{self.lang_manager.get('results_status', 'Status:')} {status_value}\n",
        )
        self.results_text.insert(
            tk.END,
            f"{self.lang_manager.get('results_details', 'Details:')} {message}\n",
        )
        self.results_text.see(tk.END)
        self.results_text.config(state=tk.DISABLED)

        self.update_navigation_buttons()

        if success:
            if getattr(self.controller, "pro_trial_just_consumed", False):
                self.controller.pro_trial_just_consumed = False
                try:
                    cfg = self._load_app_config()
                    cfg["pro_trial_used"] = True
                    self._save_app_config(cfg)
                except Exception:
                    pass
                try:
                    self.update_manager.update_pro_ui(self)
                except Exception:
                    pass
            op_name = (self.controller.selected_operation or "operation").replace("_", " ").title()
            self.add_notification(f"{op_name} Completed", message, level="success")
            messagebox.showinfo(
                self.lang_manager.get("success", "Success"),
                f"{self.lang_manager.get('operation_completed', 'Operation completed successfully!')}\n{message}",
            )
            if output_location and getattr(self, "auto_open_output_var", None) and self.auto_open_output_var.get():
                self.open_output_file()
        else:
            op_name = (self.controller.selected_operation or "operation").replace("_", " ").title()
            self.add_notification(f"{op_name} Failed", message, level="error")
            messagebox.showerror(
                self.lang_manager.get("error", "Error"),
                f"{self.lang_manager.get('operation_failed', 'Operation failed!')}\n{message}",
            )

    def update_ui(self):
        """Generic UI update callback"""
        # This can be used for any general UI updates
        self.root.update_idletasks()
        try:
            if hasattr(self, "update_manager") and self.update_manager:
                self.update_manager.update_pro_ui(self)
        except Exception:
            pass

    def update_pro_features(self):
        """Backward-compatible delegate to UpdateUI for pro UI updates"""
        try:
            if hasattr(self, "update_manager") and self.update_manager:
                self.update_manager.update_pro_ui(self)
        except Exception:
            logger.debug("Error delegating pro UI update", exc_info=True)
            pass

    def _update_execute_button_state(self):
        """Enable or disable the Execute/Next button based on current operation and required inputs."""
        try:
            # Default: enable
            enabled = True
            if self.controller.selected_operation == "merge":
                # Require at least 2 files to be selected
                if len(self.controller.selected_files) < 2:
                    enabled = False

            # If results tab and output exists, Next becomes Open - leave it enabled
            if self.controller.current_tab == 4 and self.controller.current_output:
                enabled = True

            # Update button state
            if getattr(self, "next_btn", None):
                self.next_btn.config(state="normal" if enabled else "disabled")
        except Exception:
            logger.debug("Error updating execute button state", exc_info=True)
            pass  # Button may not exist during initialization, ignore

    def _on_merge_files_changed(self):
        """Callback triggered when files in the merge settings list are modified"""
        self._update_execute_button_state()
        self.update_file_display()

    # Utility methods
    def open_github(self, event):
        """Open GitHub repository"""
        open_url("https://github.com/mcagriaksoy/SafePDF")

    def open_contact_us(self):
        """Open contact us page"""
        open_url("https://safepdf.de/")

    def _read_current_version(self) -> str:
        """Read current packaged version from SafePDF.__version__"""
        return f"v{SAFEPDF_VERSION}"

    def _load_pro_features(self):
        """Delegate loading pro features to UpdateUI"""
        try:
            return self.update_manager.load_pro_features()
        except Exception:
            logger.debug("Error delegating pro features load", exc_info=True)
            return []

    def _normalize_tag(self, tag: str) -> str:
        """Normalize GitHub tag to dotted version string, e.g. v1_0_2 -> v1.0.2"""
        if not tag:
            return "v0.0.0"
        tag = tag.strip()
        # Accept tags like v1.0.2 or v1_0_2 or 1.0.2
        if tag[0].lower() == "v":
            core = tag[1:]
            prefix = "v"
        else:
            core = tag
            prefix = ""
        core = core.replace("_", ".")
        return prefix + core

    def _compare_versions(self, current: str, latest: str) -> int:
        """Compare two version strings like v1.0.2. Return -1 if latest>current, 0 if equal, 1 if current>latest"""

        def to_tuple(v: str):
            v = v.lstrip("vV")
            parts = [int(p) if p.isdigit() else 0 for p in v.split(".")]
            # pad to 3 components
            while len(parts) < 3:
                parts.append(0)
            return tuple(parts[:3])

        try:
            curr = to_tuple(current)
            last = to_tuple(latest)
            if last > curr:
                return -1
            if last == curr:
                return 0
            return 1
        except Exception:
            return 0  # Invalid version format, treat as equal

    def show_help(self):
        """Delegate showing help dialog to HelpUI"""
        try:
            self.help_ui.show_help()
        except Exception as e:
            logger.error(f"Error showing help dialog: {e}", exc_info=True)
            try:
                messagebox.showinfo(
                    "Help",
                    "Help content is unavailable. Please check your installation.",
                )
            except Exception:
                pass

    def show_settings(self):
        """Delegate to SettingsUI.show_settings_dialog"""
        try:
            return self.settings_ui.show_settings_dialog()
        except Exception:
            messagebox.showerror("Settings Error", "Settings dialog not available.")

    def view_log_file(self):
        """Delegate to SettingsUI.view_log_file"""
        try:
            return self.settings_ui.view_log_file()
        except Exception:
            messagebox.showinfo("Log File", "Log viewer is unavailable.")

    def refresh_log_view(self, text_widget):
        """Refresh the log viewer content"""
        try:
            text_widget.config(state=tk.NORMAL)
            text_widget.delete("1.0", tk.END)
            with open(LOG_FILE_PATH, "r", encoding="utf-8") as f:
                content = f.read()
                text_widget.insert("1.0", content)
                text_widget.see(tk.END)
            text_widget.config(state=tk.DISABLED)
        except Exception as e:
            logger.error(f"Error refreshing log view: {e}", exc_info=True)
            text_widget.insert("1.0", f"Error reading log file: {e}")

    def show_pro_dialog(self):
        """Delegate to UpdateUI to show Pro dialog"""
        try:
            return self.update_manager.show_pro_dialog(self)
        except Exception:
            logger.debug("Error delegating show_pro_dialog", exc_info=True)
            try:
                messagebox.showerror("Error", "Pro dialog is unavailable.")
            except Exception:
                pass

    def clear_log_file(self):
        """Delegate to SettingsUI.clear_log_file"""
        try:
            return self.settings_ui.clear_log_file()
        except Exception:
            messagebox.showerror("Error", "Could not clear the log file.")

    def open_log_folder(self):
        """Delegate to SettingsUI.open_log_folder"""
        try:
            return self.settings_ui.open_log_folder()
        except Exception:
            messagebox.showerror("Error", "Could not open log folder.")

    def cancel_operation(self):
        """Cancel current operation with confirmation"""
        if not self.controller.operation_running:
            resp = messagebox.askyesno(
                self.lang_manager.get("info", "Info"),
                self.lang_manager.get(
                    "cancel_no_operation",
                    "No operation is currently running. \r\nDo you want to close the application?",
                ),
            )
            if resp:
                self.root.quit()
            return

        # Ask the user to confirm cancellation
        resp = messagebox.askyesno(
            self.lang_manager.get("cancel_operation_title", "Cancel Operation"),
            self.lang_manager.get(
                "cancel_confirm",
                "Are you sure you want to cancel the current operation?",
            ),
        )
        if not resp:
            return

        # Ask one more time to avoid accidental cancellation
        resp2 = messagebox.askyesno(
            self.lang_manager.get("cancel_confirm_title", "Confirm Cancel"),
            self.lang_manager.get(
                "cancel_final",
                "This will stop the operation. Do you really want to cancel?",
            ),
        )
        if not resp2:
            return

        # Request controller to cancel
        self.controller.cancel_operation()

        # Update UI to reflect cancellation
        try:
            self.progress.stop()
            self.progress.config(mode="determinate", value=0)
            self.results_text.config(state=tk.NORMAL)
            self.results_text.insert(
                tk.END,
                "\n" + self.lang_manager.get("operation_cancelled", "Operation cancelled by user.") + "\n",
            )
            self.results_text.config(state=tk.DISABLED)
        except Exception:
            logger.debug("Error updating UI after operation cancellation", exc_info=True)
            pass

    def save_results(self):
        """Save operation results"""
        if self.controller.current_output:
            output_path = self.controller.current_output
            if os.path.isfile(output_path):
                # Single file output
                save_path = filedialog.asksaveasfilename(
                    title="Save PDF",
                    defaultextension=".pdf",
                    filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
                    initialname=os.path.basename(output_path),
                )
                if save_path:
                    import shutil

                    shutil.copy2(output_path, save_path)
                    messagebox.showinfo("Saved", f"File saved to {save_path}")
            else:
                # Directory output
                save_dir = filedialog.askdirectory(title="Select folder to copy results")
                if save_dir:
                    import shutil

                    dest_dir = os.path.join(save_dir, os.path.basename(output_path))
                    shutil.copytree(output_path, dest_dir, dirs_exist_ok=True)
                    messagebox.showinfo("Saved", f"Results saved to {dest_dir}")
        else:
            messagebox.showwarning("Warning", "No results to save!")

    def toggle_fullscreen(self):
        """Toggle maximize mode (keeps taskbar visible like normal Windows apps)"""
        if not self.is_fullscreen:
            # Store current geometry
            self.restore_geometry = self.root.geometry()

            # Get screen dimensions (excluding taskbar)
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()

            # On Windows, adjust for taskbar (typically 40-48 pixels at bottom)
            if platform_system() == "Windows":
                try:
                    import ctypes

                    # Get work area (screen minus taskbar)
                    class RECT(ctypes.Structure):
                        _fields_ = [
                            ("left", ctypes.c_long),
                            ("top", ctypes.c_long),
                            ("right", ctypes.c_long),
                            ("bottom", ctypes.c_long),
                        ]

                    rect = RECT()
                    SPI_GETWORKAREA = 0x0030
                    if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
                        screen_width = rect.right - rect.left
                        screen_height = rect.bottom - rect.top
                        x_pos = rect.left
                        y_pos = rect.top
                    else:
                        x_pos = 0
                        y_pos = 0
                except Exception:
                    x_pos = 0
                    y_pos = 0
            else:
                x_pos = 0
                y_pos = 0

            # Maximize window to fill work area (excludes taskbar)
            self.root.geometry(f"{screen_width}x{screen_height}+{x_pos}+{y_pos}")
            if getattr(self, "maximize_btn", None):
                self.maximize_btn.config(text="❐")  # Change to restore icon
            self.is_fullscreen = True
        else:
            # Restore to previous geometry
            if self.restore_geometry:
                self.root.geometry(self.restore_geometry)
            else:
                self.root.geometry("780x600")
                self.center_window()

            if getattr(self, "maximize_btn", None):
                self.maximize_btn.config(text="□")  # Change back to maximize icon
            self.is_fullscreen = False

    def open_donation_link(self):
        """Open the Buy Me a Coffee donation link"""
        open_url("https://www.buymeacoffee.com/mcagriaksoy")

    def open_paypal_link(self):
        """Open the PayPal donation link"""
        open_url("https://www.paypal.com/donate/?hosted_button_id=QD5J7HPVUXW5G")

    def select_to_word(self):
        self._activate_selected_operation("to_word", 7)

    def select_to_excel(self):
        self._activate_selected_operation("to_excel", 8)

    def select_to_powerpoint(self):
        self._activate_selected_operation("to_powerpoint", 9)

    def select_word_to_pdf(self):
        self._activate_selected_operation("word_to_pdf", 10)

    def select_to_txt(self):
        self._activate_selected_operation("to_txt", 8)

    def select_to_ocr(self):
        self._activate_selected_operation("to_ocr", 18, requires_pro=True)

    def select_encrypt(self):
        self._activate_selected_operation("encrypt", 19, requires_pro=True)

    def select_watermark(self):
        self._activate_selected_operation("watermark", 20, requires_pro=True)

    def select_watch_folder(self):
        if not self.controller.is_pro_activated:
            self.update_manager.show_pro_dialog(self)
            return
        if self.controller.watch_service and self.controller.watch_service.is_running():
            if messagebox.askyesno(
                self.lang_manager.get("op_watch_folder", "Watch Folder"),
                self.lang_manager.get("watch_folder_stop_prompt", "Watch Folder is active. Stop monitoring?"),
            ):
                self.controller.stop_watch_folder()
                messagebox.showinfo(
                    self.lang_manager.get("op_watch_folder", "Watch Folder"),
                    self.lang_manager.get("watch_folder_stopped", "Watch Folder stopped."),
                )
            return

        folder_path = filedialog.askdirectory(
            title=self.lang_manager.get("watch_folder_select", "Select Folder to Monitor")
        )
        if not folder_path:
            return
        ok, msg = self.controller.start_watch_folder(folder_path)
        if ok:
            messagebox.showinfo(self.lang_manager.get("op_watch_folder", "Watch Folder"), msg)
        else:
            messagebox.showerror(self.lang_manager.get("error_generic", "Error"), msg)

    def select_sanitize(self):
        self._activate_selected_operation("sanitize", 10)

    def select_decrypt(self):
        self._activate_selected_operation("decrypt", 11)

    def select_redact(self):
        self._activate_selected_operation("redact", 22, requires_pro=True)

    def select_organize(self):
        self._activate_selected_operation("organize", 12)

    def select_sign(self):
        self._activate_selected_operation("sign", 13)

    def select_page_numbers(self):
        self._activate_selected_operation("page_numbers", 14)

    def select_flatten(self):
        self._activate_selected_operation("flatten", 15)

    def select_crop(self):
        self._activate_selected_operation("crop", 16)

    def select_pdfa(self):
        self._activate_selected_operation("pdfa", 17)

    def select_remove_blank_pages(self):
        self._activate_selected_operation("remove_blank_pages", 18)

    @staticmethod
    def _find_diffanydoc_executable():
        """Return executable path if DiffAnyDoc desktop/CLI is locally installed, else None."""
        import shutil
        import sys
        from pathlib import Path

        found = shutil.which("diffanydoc")
        if found:
            return found

        candidates = []
        if sys.platform == "win32":
            local_app = os.environ.get("LOCALAPPDATA", "")
            prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
            if local_app:
                candidates.extend([
                    Path(local_app) / "Programs" / "DiffAnyDoc" / "DiffAnyDoc.exe",
                    Path(local_app) / "DiffAnyDoc" / "DiffAnyDoc.exe",
                ])
            candidates.append(Path(prog_files) / "DiffAnyDoc" / "DiffAnyDoc.exe")
        elif sys.platform == "darwin":
            candidates.extend([
                Path("/Applications/DiffAnyDoc.app/Contents/MacOS/DiffAnyDoc"),
                Path("/usr/local/bin/diffanydoc"),
                Path.home() / ".local" / "bin" / "diffanydoc",
            ])
        else:
            candidates.extend([
                Path("/usr/local/bin/diffanydoc"),
                Path("/usr/bin/diffanydoc"),
                Path("/opt/diffanydoc/diffanydoc"),
                Path.home() / ".local" / "bin" / "diffanydoc",
            ])

        for candidate in candidates:
            try:
                if candidate.is_file():
                    return str(candidate)
            except OSError:
                continue
        return None

    def select_compare_pdf(self):
        """Launch locally installed DiffAnyDoc with loaded files or show an honest companion-app prompt."""
        import subprocess
        from webbrowser import open as webbrowser_open

        files = [f for f in (getattr(self.controller, "selected_files", []) or []) if f]
        exe = self._find_diffanydoc_executable()
        if exe:
            try:
                cmd = [exe, "desktop", *files[:2]]
                subprocess.Popen(cmd, start_new_session=True)
                messagebox.showinfo(
                    self.lang_manager.get("op_compare_pdf", "Compare PDFs"),
                    self.lang_manager.get(
                        "diffanydoc_launched",
                        "Launched DiffAnyDoc locally with your selected file(s).",
                    ),
                )
                return
            except Exception as e:
                logger.debug("Failed to launch local DiffAnyDoc: %s", e)

        strict_offline = bool(getattr(self.controller, "app_settings", {}).get("strict_offline", False))
        pal = self._resolve_theme_palette()
        dlg = tk.Toplevel(self.root)
        dlg.title(self.lang_manager.get("diffanydoc_dialog_title", "Compare PDFs with DiffAnyDoc"))
        dlg.transient(self.root)
        CommonElements.safe_grab_set(dlg)
        CommonElements.apply_window_icon(dlg)
        dlg.geometry("480x270")
        dlg.resizable(False, False)
        dlg.configure(bg=pal["bg_card"])

        x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - 240)
        y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - 135)
        dlg.geometry(f"+{x}+{y}")

        tk.Label(
            dlg,
            text=self.lang_manager.get("diffanydoc_dialog_title", "Compare PDFs with DiffAnyDoc"),
            font=(CommonElements.FONT, 13, "bold"),
            bg=pal["bg_card"],
            fg=pal["fg_text"],
        ).pack(anchor="w", padx=20, pady=(18, 8))

        tk.Label(
            dlg,
            text=self.lang_manager.get(
                "diffanydoc_dialog_body",
                "Side-by-side PDF, Word & Excel comparison is handled by SafePDF's sister 100% offline desktop app DiffAnyDoc (by the same developer).\n\nYour files always stay local on your device.\n\nWebsite: https://diffanydoc.com\nGitHub: https://github.com/mcagriaksoy/DiffAnyDoc",
            ),
            font=(CommonElements.FONT, 9),
            bg=pal["bg_card"],
            fg=pal["muted_text"],
            wraplength=440,
            justify="left",
        ).pack(anchor="w", padx=20, pady=(0, 14))

        btn_row = tk.Frame(dlg, bg=pal["bg_card"])
        btn_row.pack(fill="x", side="bottom", padx=20, pady=16)

        if not strict_offline:
            ttk.Button(
                btn_row,
                text=self.lang_manager.get("diffanydoc_open_site", "Open diffanydoc.com ↗"),
                style="Accent.TButton",
                command=lambda: (webbrowser_open("https://diffanydoc.com/"), dlg.destroy()),
            ).pack(side="left", padx=(0, 8))
            ttk.Button(
                btn_row,
                text=self.lang_manager.get("diffanydoc_open_github", "GitHub ↗"),
                command=lambda: (webbrowser_open("https://github.com/mcagriaksoy/DiffAnyDoc"), dlg.destroy()),
            ).pack(side="left")

        ttk.Button(
            btn_row,
            text=self.lang_manager.get("btn_close", "Close"),
            command=dlg.destroy,
        ).pack(side="right")

    def load_initial_files(self, file_paths, initial_operation=None):
        """Pre-load file(s) passed via CLI / Windows Explorer right-click menu."""
        if not file_paths:
            return
        try:
            payload = file_paths if len(file_paths) > 1 else file_paths[0]
            ok, _ = self.controller.select_file(payload)
            if not ok:
                return
            self.update_file_display()
            if self.controller.selected_file:
                self.show_pdf_preview(self.controller.selected_file, animate=False)
            if self.notebook is not None:
                self.notebook.tab(2, state="normal")
            self.update_navigation_buttons()

            # Jump directly to Operation tab (or Options tab if --operation was supplied)
            if initial_operation:
                self._ensure_operation_tab_loaded(sync=True)
                op_key = str(initial_operation).strip().lower()
                op_handlers = {
                    "compress": self.select_compress,
                    "split": self.select_split,
                    "merge": self.select_merge,
                    "jpg_to_pdf": self.select_jpg_to_pdf,
                    "to_jpg": self.select_to_jpg,
                    "rotate": self.select_rotate,
                    "repair": self.select_repair,
                    "to_word": self.select_to_word,
                    "to_excel": self.select_to_excel,
                    "to_powerpoint": self.select_to_powerpoint,
                    "word_to_pdf": self.select_word_to_pdf,
                    "to_txt": self.select_to_txt,
                    "to_ocr": self.select_to_ocr,
                    "extract_info": self.select_extract_info,
                    "encrypt": self.select_encrypt,
                    "watermark": self.select_watermark,
                    "sanitize": self.select_sanitize,
                    "decrypt": self.select_decrypt,
                    "redact": self.select_redact,
                    "organize": self.select_organize,
                    "sign": self.select_sign,
                    "page_numbers": self.select_page_numbers,
                    "flatten": self.select_flatten,
                    "crop": self.select_crop,
                    "pdfa": self.select_pdfa,
                    "remove_blank_pages": self.select_remove_blank_pages,
                }
                handler = op_handlers.get(op_key)
                if callable(handler):
                    handler()
                    self.controller.current_tab = 3
                    self.notebook.select(3)
                    self.update_settings_for_operation()
                    self.update_navigation_buttons()
                    return

            self.controller.current_tab = 2
            self.notebook.select(2)
            self.update_navigation_buttons()
        except Exception:
            logger.debug("Error pre-loading CLI initial files", exc_info=True)

    def select_extract_info(self):
        self._activate_selected_operation("extract_info", 9)

    def _style_drop_label(self, selected_text: str | None = None):
        """Apply crisp theme-aware styling to the File tab drop label without harsh black borders."""
        if not hasattr(self, "drop_label") or not self.drop_label:
            return
        pal = self._resolve_theme_palette()
        is_dark = pal.get("theme") == "dark"
        if selected_text is not None:
            border_green = "#166534" if is_dark else "#86efac"
            self.drop_label.config(
                text=selected_text,
                bg="#052e16" if is_dark else "#f0fdf4",
                fg="#86efac" if is_dark else "#15803d",
                relief=tk.FLAT,
                bd=0,
                padx=14,
                pady=8,
                highlightbackground=border_green,
                highlightcolor=border_green,
                highlightthickness=1,
            )
            self._update_canvas_border_color("#22c55e" if not is_dark else "#16a34a")
        else:
            self.drop_label.config(
                text=self.lang_manager.get("drop_pdf_file", "📄 Drop PDF, Image, or DOCX Here\n\nClick to browse"),
                bg=pal["bg_card"],
                fg=pal["muted_text"],
                relief=tk.FLAT,
                bd=0,
                padx=0,
                pady=0,
                highlightthickness=0,
            )
            self._update_canvas_border_color("#3b4656" if is_dark else "#cbd5e1")

    def update_file_display(self):
        """Update the file display UI after file selection"""
        try:
            if self.controller.selected_files:
                if len(self.controller.selected_files) == 1:
                    # Single file
                    filename = os.path.basename(self.controller.selected_files[0])
                    label_text = self.lang_manager.get("selected_file", "✅ Selected: {filename}").format(
                        filename=filename
                    )
                    if hasattr(self, "file_label") and self.file_label:
                        self.file_label.config(text=label_text, foreground="green")
                    self._style_drop_label(label_text)
                else:
                    # Multiple files
                    filenames = [os.path.basename(f) for f in self.controller.selected_files]
                    if hasattr(self, "file_label") and self.file_label:
                        self.file_label.config(
                            text=f"{self.lang_manager.get('selected_files', 'Selected files: ')}{', '.join(filenames)}",
                            foreground="green",
                        )
                    self._style_drop_label(
                        self.lang_manager.get(
                            "selected_for_merge",
                            "✅ Selected {count} files for merge",
                        ).format(count=len(filenames))
                    )

                # Show PDF metadata info only for PDF files
                first_file = str(self.controller.selected_files[0]).lower()
                if first_file.endswith(".pdf"):
                    self.show_pdf_info()

                # Update preview for the first file
                try:
                    self.show_pdf_preview(self.controller.selected_files[0])
                except Exception:
                    pass
            else:
                # No files selected
                if hasattr(self, "file_label") and self.file_label:
                    self.file_label.config(
                        text=self.lang_manager.get("preview_no_file_selected", "No file\nselected").replace("\n", " "),
                        foreground="#888",
                    )
                self._style_drop_label(None)

                # Clear preview
                try:
                    self.show_pdf_preview(None)
                except Exception:
                    pass
        except Exception as e:
            logger.debug(f"Error updating file display: {e}", exc_info=True)
            pass

    def _load_language_preference(self):
        """Load saved language preference from config file"""
        try:
            config = self._load_app_config()
            return config.get("language", "en")
        except Exception as e:
            logger.debug(f"Error loading language preference: {e}", exc_info=True)
        return "en"

    def _save_language_preference(self, language_code):
        """Save language preference to config file"""
        try:
            config = self._load_app_config()
            config["language"] = language_code
            self._save_app_config(config)
        except Exception as e:
            logger.debug(f"Error saving language preference: {e}", exc_info=True)

    def _load_theme_preference(self):
        """Load saved theme preference from config file."""
        try:
            config = self._load_app_config()
            value = str(config.get("theme", "system")).lower()
            return value if value in {"system", "light", "dark"} else "system"
        except Exception:
            logger.debug("Error loading theme preference", exc_info=True)
            return "system"

    def _save_theme_preference(self, theme_name):
        """Save theme preference to config file."""
        try:
            value = str(theme_name or "system").lower()
            if value not in {"system", "light", "dark"}:
                value = "system"
            config = self._load_app_config()
            config["theme"] = value
            self._save_app_config(config)
        except Exception as e:
            logger.debug(f"Error saving theme preference: {e}", exc_info=True)

    def _load_update_frequency_preference(self):
        """Load saved update-check cadence from config file."""
        try:
            config = self._load_app_config()
            value = str(config.get("update_frequency", "daily")).lower()
            return value if value in {"daily", "weekly", "manual"} else "daily"
        except Exception:
            logger.debug("Error loading update frequency preference", exc_info=True)
            return "daily"

    def _save_update_frequency_preference(self, frequency):
        """Save update-check cadence to config file."""
        try:
            value = str(frequency or "daily").lower()
            if value not in {"daily", "weekly", "manual"}:
                value = "daily"
            config = self._load_app_config()
            config["update_frequency"] = value
            self._save_app_config(config)
        except Exception as e:
            logger.debug(f"Error saving update frequency preference: {e}", exc_info=True)

    def _load_app_config(self):
        """Load app config JSON from ~/.safepdf/config.json."""
        import json

        config_dir = Path.home() / ".safepdf"
        config_dir.mkdir(exist_ok=True)
        config_file = config_dir / "config.json"
        if not config_file.exists():
            return {}

        with open(config_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}

    def _save_app_config(self, config):
        """Persist app config JSON to ~/.safepdf/config.json."""
        import json

        config_dir = Path.home() / ".safepdf"
        config_dir.mkdir(exist_ok=True)
        config_file = config_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
