import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from webbrowser import open as webbrowser_open

from .common_elements import CommonElements
from .language_elements import LanguageElements


class HelpUI:
    """
    Help UI helper: encapsulates help tab construction and show_help dialog.
    Designed to be independent to avoid circular imports.
    """

    def __init__(self, root, controller, font=CommonElements.FONT, lang_manager=None):
        self.root = root
        self.controller = controller
        self.font = font
        self.lang_manager = lang_manager

    def _get_lang_text(self, key, default):
        """Get localized text from language manager if available"""
        try:
            if self.lang_manager:
                return self.lang_manager.get(key, default)
            elif hasattr(self.controller, "lang_manager") and self.controller.lang_manager:
                return self.controller.lang_manager.get(key, default)
        except Exception:
            pass
        return default

    def _open_how_to_use_guide(self):
        """Open a local, 100% offline 4-step walkthrough dialog."""
        dlg = tk.Toplevel(self.root)
        dlg.title(self._get_lang_text("guide_title", "How to Use SafePDF"))
        dlg.transient(self.root)
        CommonElements.safe_grab_set(dlg)
        CommonElements.apply_window_icon(dlg)
        dlg.geometry("540x360")
        dlg.resizable(False, False)
        dlg.configure(bg="#ffffff")

        x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - 270)
        y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - 180)
        dlg.geometry(f"+{x}+{y}")

        steps = [
            (
                "1 / 4",
                self._get_lang_text("guide_step1_title", "1. Select an Operation"),
                self._get_lang_text(
                    "guide_step1_desc",
                    "Choose a tool from the Operation tab (Compress, Split, Merge, Convert, OCR, AES-256 Encrypt, Watermark, or Watch Folder).\n\nAll processing happens 100% locally on your device.",
                ),
            ),
            (
                "2 / 4",
                self._get_lang_text("guide_step2_title", "2. Load Your PDF / JPG"),
                self._get_lang_text(
                    "guide_step2_desc",
                    "Drag & drop your file(s) onto the drop zone or click 'Load File from Disk'.\n\nUse the Preview panel and the 🔍 magnifier to verify the selected file and inspect pages before processing.",
                ),
            ),
            (
                "3 / 4",
                self._get_lang_text("guide_step3_title", "3. Adjust Settings"),
                self._get_lang_text(
                    "guide_step3_desc",
                    "Configure quality, rotation angle, page range, encryption password, or watermark text.\n\nYou can keep the default output path or choose a custom destination.",
                ),
            ),
            (
                "4 / 4",
                self._get_lang_text("guide_step4_title", "4. Execute & View Results"),
                self._get_lang_text(
                    "guide_step4_desc",
                    "Click 'Execute' to run the operation. Once complete, click 'Open' to view your output file, or check the top-right bell 🔔 for recent task notifications.",
                ),
            ),
        ]

        state = {"idx": 0}

        badge_lbl = tk.Label(
            dlg, text="", font=(self.font, 9, "bold"), bg="#b62020", fg="#ffffff", padx=10, pady=3
        )
        badge_lbl.pack(pady=(22, 8))

        title_lbl = tk.Label(
            dlg, text="", font=(self.font, 14, "bold"), bg="#ffffff", fg="#0f172a"
        )
        title_lbl.pack(pady=(0, 12))

        desc_lbl = tk.Label(
            dlg,
            text="",
            font=(self.font, 10),
            bg="#ffffff",
            fg="#334155",
            wraplength=460,
            justify="left",
        )
        desc_lbl.pack(fill="both", expand=True, padx=36)

        nav_frame = tk.Frame(dlg, bg="#f4f6fb", padx=20, pady=12)
        nav_frame.pack(fill="x", side="bottom")

        prev_btn = ttk.Button(nav_frame, text="← Back", width=10)
        next_btn = ttk.Button(nav_frame, text="Next →", width=10, style="Accent.TButton")

        def render_step():
            step_num, step_title, step_desc = steps[state["idx"]]
            badge_lbl.config(text=f"Step {step_num}")
            title_lbl.config(text=step_title)
            desc_lbl.config(text=step_desc)
            prev_btn.config(state="normal" if state["idx"] > 0 else "disabled")
            if state["idx"] == len(steps) - 1:
                next_btn.config(text=self._get_lang_text("btn_done", "Done"), command=dlg.destroy)
            else:
                next_btn.config(text=self._get_lang_text("nav_next", "Next →"), command=go_next)

        def go_prev():
            if state["idx"] > 0:
                state["idx"] -= 1
                render_step()

        def go_next():
            if state["idx"] < len(steps) - 1:
                state["idx"] += 1
                render_step()

        prev_btn.config(command=go_prev)
        prev_btn.pack(side="left")
        next_btn.pack(side="right")

        render_step()

    def _open_contact_email(self):
        """Open email client to contact SafePDF support"""
        email = "info@safepdf.de"
        subject = "SafePDF Support Request"
        mailto_url = f"mailto:{email}?subject={subject}"
        try:
            webbrowser_open(mailto_url)
        except Exception:
            try:
                messagebox.showinfo(
                    self._get_lang_text("contact_title", "Contact Us"),
                    self._get_lang_text("contact_email_info", f"Please send your inquiries to:\n\n{email}"),
                )
            except Exception:
                pass

    def _open_github_issues(self):
        """Open GitHub issues page to report bugs or request features"""
        github_issues_url = "https://github.com/mcagriaksoy/SafePDF/issues"
        try:
            webbrowser_open(github_issues_url)
        except Exception:
            try:
                messagebox.showinfo(
                    self._get_lang_text("github_issues_title", "Report Issue"),
                    self._get_lang_text("github_issues_info", f"Please visit:\n\n{github_issues_url}"),
                )
            except Exception:
                pass

    def _load_help_text(self):
        """Load help text from text/ folder with localization fallback"""
        # Prefer the selected language from common elements; allow controller override
        lang_code = CommonElements.SELECTED_LANGUAGE or "en"
        try:
            lang = getattr(self.controller, "language_var", None)
            # If controller exposes language_var (tk.StringVar), try to read its value
            if lang and hasattr(lang, "get"):
                val = lang.get()
                if val:
                    lang_code = val
        except Exception:
            lang_code = CommonElements.SELECTED_LANGUAGE or "en"

        # Get base directory - handle both Python and PyInstaller
        if getattr(sys, "frozen", False):
            base_dir = Path(sys._MEIPASS)  # type: ignore
        else:
            base_dir = Path(__file__).parent.parent

        candidates = [
            base_dir / "text" / lang_code / "help_content.txt",
            base_dir / "text" / "en" / "help_content.txt",  # Fallback to English
        ]
        help_text = None
        for p in candidates:
            try:
                if p.exists():
                    with open(str(p), "r", encoding="utf-8") as f:
                        help_text = f.read()
                        break
            except Exception:
                continue

        return help_text

    def build_help_tab(self, parent_frame):
        """Populate the provided notebook frame with help content"""
        try:
            # Clear parent frame (defensive)
            for w in parent_frame.winfo_children():
                try:
                    w.destroy()
                except Exception:
                    pass

            main_frame = ttk.Frame(parent_frame, style="TFrame")
            main_frame.pack(fill="both", expand=True, padx=24, pady=24)

            # Add "How to Use", "Contact", and "GitHub Issues" buttons at the top
            button_frame = tk.Frame(main_frame, bg=CommonElements.BG_FRAME)
            button_frame.pack(fill="x", pady=(0, 10))

            how_to_btn = ttk.Button(
                button_frame,
                text=self._get_lang_text("btn_how_to_use", "📹 How to Use"),
                command=self._open_how_to_use_guide,
                style="Accent.TButton",
            )
            how_to_btn.pack(side="left", padx=5, pady=5)

            contact_btn = ttk.Button(
                button_frame,
                text=self._get_lang_text("btn_contact_email", "📧 Contact: info@safepdf.de"),
                command=self._open_contact_email,
                style="TButton",
            )
            contact_btn.pack(side="left", padx=5, pady=5)

            github_btn = ttk.Button(
                button_frame,
                text=self._get_lang_text("btn_github_issues", "🐛 Report Issue"),
                command=self._open_github_issues,
                style="TButton",
            )
            github_btn.pack(side="left", padx=5, pady=5)

            help_text = self._load_help_text()

            help_text_widget = tk.Text(
                main_frame,
                wrap=tk.WORD,
                font=(self.font, 10),
                bg=CommonElements.BG_FRAME,
                fg="#222",
                borderwidth=1,
                relief=tk.FLAT,
            )
            help_text_widget.insert("1.0", help_text or "Help content unavailable.")
            help_text_widget.config(state=tk.DISABLED)

            sb = ttk.Scrollbar(main_frame, orient="vertical", command=help_text_widget.yview)
            help_text_widget["yscrollcommand"] = sb.set

            help_text_widget.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
        except Exception:
            # If we cannot build the tab, show minimal content
            try:
                lbl = ttk.Label(
                    parent_frame,
                    text=LanguageElements.HELP_UNAVAILABLE,
                    font=(self.font, 12),
                )
                lbl.pack(fill="both", expand=True, padx=24, pady=24)
            except Exception:
                pass

    def show_help(self):
        """Show a modal help dialog (same content as the tab but in a focused dialog)"""
        help_text = self._load_help_text()
        try:
            dlg = tk.Toplevel(self.root)
            dlg.title("SafePDF Help")
            dlg.transient(self.root)
            CommonElements.safe_grab_set(dlg)
            CommonElements.apply_window_icon(dlg)
            dlg.geometry("640x480")
            dlg.resizable(False, False)

            # Center the dialog relative to root, if possible
            try:
                x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (640 // 2)
                y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (480 // 2)
                dlg.geometry(f"+{x}+{y}")
            except Exception:
                pass

            txt = tk.Text(dlg, wrap=tk.WORD, font=(self.font, 10), bg="#f8f9fa")
            txt.insert("1.0", help_text or "Help content unavailable.")
            txt.config(state=tk.DISABLED)

            sb = ttk.Scrollbar(dlg, orient="vertical", command=txt.yview)
            txt["yscrollcommand"] = sb.set

            txt.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
            sb.pack(side="right", fill="y")

            dlg.wait_window()
        except Exception:
            # Fallback: show a messagebox with the help text
            try:
                messagebox.showinfo(
                    LanguageElements.HELP_TITLE,
                    help_text or LanguageElements.HELP_UNAVAILABLE,
                )
            except Exception:
                pass
