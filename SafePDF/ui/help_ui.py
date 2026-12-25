import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from webbrowser import open as webbrowser_open

from SafePDF import __version__ as SAFEPDF_VERSION

from .common_elements import CommonElements
from .language_elements import LanguageElements


class HelpUI:
    """
    Help UI helper: encapsulates the 2-column Help tab, theme-aware 4-step
    offline walkthrough, and modal help dialog.
    """

    def __init__(self, root, controller, font=None, lang_manager=None):
        self.root = root
        self.controller = controller
        self.font = font or CommonElements.FONT
        self.lang_manager = lang_manager

    def _get_lang_text(self, key, default):
        """Get localized text from language manager if available."""
        try:
            if self.lang_manager:
                return self.lang_manager.get(key, default)
            elif hasattr(self.controller, "lang_manager") and self.controller.lang_manager:
                return self.controller.lang_manager.get(key, default)
        except Exception:
            pass
        return default

    def _license_summary(self) -> str:
        """Return a concise, truthful license status label for the About panel."""
        if getattr(self.controller, "is_pro_activated", False):
            if getattr(self.controller, "is_b2b_license", False):
                org = getattr(self.controller, "license_org_name", None) or "Team"
                return f"B2B ({org})"
            if getattr(self.controller, "is_lifetime_license", False):
                return "PRO Lifetime"
            return "PRO"
        return self._get_lang_text("help_plan_free", "Free Edition")

    def _render_formatted_help(self, text_widget: tk.Text, content: str):
        """Insert help text with clean typographic hierarchy (headings, bullets, steps)."""
        text_widget.tag_configure(
            "heading",
            font=(self.font, 11, "bold"),
            foreground=CommonElements.FG_TEXT,
            spacing1=12,
            spacing3=4,
        )
        text_widget.tag_configure(
            "title",
            font=(self.font, 13, "bold"),
            foreground=CommonElements.FG_TEXT,
            spacing1=2,
            spacing3=6,
        )
        text_widget.tag_configure(
            "lead",
            font=(self.font, 10, "bold"),
            foreground=CommonElements.FG_TEXT,
        )
        text_widget.tag_configure(
            "body",
            font=(self.font, 10),
            foreground=CommonElements.TEXT_FG,
            spacing2=2,
            spacing3=3,
        )
        text_widget.tag_configure(
            "bullet",
            font=(self.font, 10),
            foreground=CommonElements.TEXT_FG,
            lmargin1=10,
            lmargin2=22,
            spacing2=2,
            spacing3=3,
        )

        lines = (content or "Help content unavailable.").splitlines()
        for idx, raw_line in enumerate(lines):
            line = raw_line.rstrip()
            if not line:
                text_widget.insert(tk.END, "\n")
                continue

            if line.startswith("# "):
                text_widget.insert(tk.END, line[2:].strip() + "\n", "title")
            elif line.startswith("## "):
                text_widget.insert(tk.END, line[3:].strip() + "\n", "heading")
            elif line.startswith("- ") or line.startswith("• "):
                body = line[2:].strip()
                if ":" in body:
                    prefix, rest = body.split(":", 1)
                    text_widget.insert(tk.END, "• ", "bullet")
                    text_widget.insert(tk.END, prefix.strip() + ":", ("bullet", "lead"))
                    text_widget.insert(tk.END, rest + "\n", "bullet")
                else:
                    text_widget.insert(tk.END, "• " + body + "\n", "bullet")
            elif len(line) > 3 and line[0].isdigit() and line[1] in (".", ")"):
                rest = line[2:].strip()
                if ":" in rest:
                    prefix, tail = rest.split(":", 1)
                    text_widget.insert(tk.END, f"{line[0]}. {prefix.strip()}:", ("bullet", "lead"))
                    text_widget.insert(tk.END, tail + "\n", "bullet")
                else:
                    text_widget.insert(tk.END, f"{line[0]}. {rest}\n", "bullet")
            else:
                tag = "title" if idx == 0 else "body"
                text_widget.insert(tk.END, line + "\n", tag)

    def _open_how_to_use_guide(self):
        """Open a local, 100% offline 4-step walkthrough dialog (theme-aware)."""
        bg_card = CommonElements.BG_CARD
        bg_footer = CommonElements.TAB_BG
        fg_text = CommonElements.FG_TEXT
        fg_secondary = CommonElements.FG_SECONDARY
        accent = CommonElements.RED_COLOR

        dlg = tk.Toplevel(self.root)
        dlg.title(self._get_lang_text("guide_title", "How to Use SafePDF"))
        dlg.transient(self.root)
        CommonElements.safe_grab_set(dlg)
        CommonElements.apply_window_icon(dlg)
        dlg.geometry("540x360")
        dlg.resizable(False, False)
        dlg.configure(bg=bg_card)

        x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - 270)
        y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - 180)
        dlg.geometry(f"+{x}+{y}")

        steps = [
            (
                "1 / 4",
                self._get_lang_text("guide_step1_title", "1. Load Your PDF or Image"),
                self._get_lang_text(
                    "guide_step1_desc",
                    "Drag & drop file(s) onto the File tab or click 'Load File from Disk'.\n\nHover over the preview to inspect details with the magnifier, or click it to open full-page zoom.",
                ),
            ),
            (
                "2 / 4",
                self._get_lang_text("guide_step2_title", "2. Choose an Operation"),
                self._get_lang_text(
                    "guide_step2_desc",
                    "Pick any tool from the Operation tab — Compress, Split, Merge, Convert, OCR, AES-256 Encrypt, Unlock, Watermark, Metadata Wipe, Redact, or Watch Folder.\n\nEvery operation runs 100% locally on your device.",
                ),
            ),
            (
                "3 / 4",
                self._get_lang_text("guide_step3_title", "3. Adjust Settings"),
                self._get_lang_text(
                    "guide_step3_desc",
                    "Configure quality, DPI, page range, encryption password, watermark text, or redaction terms.\n\nKeep the default output path or pick a custom destination.",
                ),
            ),
            (
                "4 / 4",
                self._get_lang_text("guide_step4_title", "4. Execute & View Results"),
                self._get_lang_text(
                    "guide_step4_desc",
                    "Click 'Execute' to run locally. When complete, open the result directly, enable Auto-Open in Preferences, or check the top-right bell for task history.",
                ),
            ),
        ]

        state = {"idx": 0}

        badge_lbl = tk.Label(
            dlg, text="", font=(self.font, 9, "bold"), bg=accent, fg="#ffffff", padx=10, pady=3
        )
        badge_lbl.pack(pady=(22, 8))

        title_lbl = tk.Label(
            dlg, text="", font=(self.font, 14, "bold"), bg=bg_card, fg=fg_text
        )
        title_lbl.pack(pady=(0, 12))

        desc_lbl = tk.Label(
            dlg,
            text="",
            font=(self.font, 10),
            bg=bg_card,
            fg=fg_secondary,
            wraplength=460,
            justify="left",
        )
        desc_lbl.pack(fill="both", expand=True, padx=36)

        nav_frame = tk.Frame(dlg, bg=bg_footer, padx=20, pady=12)
        nav_frame.pack(fill="x", side="bottom")

        prev_btn = ttk.Button(nav_frame, text=self._get_lang_text("nav_back", "← Back"), width=10)
        next_btn = ttk.Button(nav_frame, text=self._get_lang_text("nav_next", "Next →"), width=10, style="Accent.TButton")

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
        """Open email client to contact SafePDF support."""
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
        """Open GitHub issues page to report bugs or request features."""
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

    def _open_website(self):
        """Open the official SafePDF website."""
        url = "https://safepdf.de"
        try:
            webbrowser_open(url)
        except Exception:
            try:
                messagebox.showinfo("SafePDF", f"Website:\n\n{url}")
            except Exception:
                pass

    def _open_diffanydoc(self):
        """Open DiffAnyDoc website or info respecting Strict Offline Mode."""
        url = "https://diffanydoc.com/"
        if getattr(self.controller, "app_settings", {}).get("strict_offline", False):
            messagebox.showinfo(
                "DiffAnyDoc",
                self._get_lang_text(
                    "diffanydoc_dialog_body",
                    "Compare PDF, Word & Excel files 100% locally with DiffAnyDoc:\n\nWebsite: https://diffanydoc.com\nGitHub: https://github.com/mcagriaksoy/DiffAnyDoc",
                ),
            )
            return
        try:
            webbrowser_open(url)
        except Exception:
            try:
                messagebox.showinfo("DiffAnyDoc", f"Website:\n\n{url}")
            except Exception:
                pass

    def _load_help_text(self):
        """Load help text from text/ folder with localization fallback."""
        lang_code = CommonElements.SELECTED_LANGUAGE or "en"
        try:
            lang = getattr(self.controller, "language_var", None)
            if lang and hasattr(lang, "get"):
                val = lang.get()
                if val:
                    lang_code = val
        except Exception:
            lang_code = CommonElements.SELECTED_LANGUAGE or "en"

        if getattr(sys, "frozen", False):
            base_dir = Path(sys._MEIPASS)  # type: ignore
        else:
            base_dir = Path(__file__).parent.parent

        candidates = [
            base_dir / "text" / lang_code / "help_content.txt",
            base_dir / "text" / "en" / "help_content.txt",
        ]
        for p in candidates:
            try:
                if p.exists():
                    with open(str(p), "r", encoding="utf-8") as f:
                        return f.read()
            except Exception:
                continue
        return None

    def build_help_tab(self, parent_frame):
        """Populate the Help tab with a calm, theme-aware 2-column workstation layout."""
        try:
            for w in parent_frame.winfo_children():
                try:
                    w.destroy()
                except Exception:
                    pass

            self.font = CommonElements.FONT
            main_frame = ttk.Frame(parent_frame, style="TFrame")
            main_frame.pack(fill="both", expand=True, padx=20, pady=16)

            # Right sidebar: About, Privacy Facts, and Quick Actions
            sidebar = ttk.Frame(main_frame, style="TFrame", width=275)
            sidebar.pack(side="right", fill="y", padx=(18, 0))
            sidebar.pack_propagate(False)

            header_row = ttk.Frame(sidebar, style="TFrame")
            header_row.pack(fill="x", pady=(0, 2))
            ttk.Label(
                header_row,
                text="SafePDF",
                font=(self.font, 14, "bold"),
            ).pack(side="left")
            ttk.Label(
                header_row,
                text=f"v{SAFEPDF_VERSION}",
                style="Muted.TLabel",
            ).pack(side="left", padx=(8, 0), pady=(3, 0))

            ttk.Label(
                sidebar,
                text=self._get_lang_text("help_tagline", "An Offline PDF Toolkit"),
                style="Muted.TLabel",
            ).pack(anchor="w", pady=(0, 10))

            ttk.Separator(sidebar, orient="horizontal").pack(fill="x", pady=(0, 10))

            # Compact factual metadata rows
            facts = [
                (self._get_lang_text("help_meta_license", "Edition"), self._license_summary()),
                (
                    self._get_lang_text("help_meta_processing", "Processing"),
                    self._get_lang_text("help_meta_processing_val", "100% Local"),
                ),
                (
                    self._get_lang_text("help_meta_telemetry", "Telemetry"),
                    self._get_lang_text("help_meta_telemetry_val", "None"),
                ),
                (self._get_lang_text("help_meta_oss", "Source"), "GPL-3.0"),
            ]
            for label_txt, value_txt in facts:
                row = ttk.Frame(sidebar, style="TFrame")
                row.pack(fill="x", pady=2)
                ttk.Label(row, text=f"{label_txt}:", style="Muted.TLabel").pack(side="left")
                ttk.Label(row, text=value_txt, font=(self.font, 9, "bold")).pack(side="right")

            ttk.Separator(sidebar, orient="horizontal").pack(fill="x", pady=(12, 12))

            ttk.Button(
                sidebar,
                text=self._get_lang_text("btn_how_to_use", "4-Step Quick Guide"),
                command=self._open_how_to_use_guide,
                style="Accent.TButton",
            ).pack(fill="x", pady=(0, 8))

            ttk.Button(
                sidebar,
                text=self._get_lang_text("btn_contact_email", "Contact: info@safepdf.de"),
                command=self._open_contact_email,
                style="TButton",
            ).pack(fill="x", pady=(0, 6))

            ttk.Button(
                sidebar,
                text=self._get_lang_text("btn_github_issues", "Report Issue (GitHub)"),
                command=self._open_github_issues,
                style="TButton",
            ).pack(fill="x", pady=(0, 6))

            ttk.Button(
                sidebar,
                text=self._get_lang_text("btn_website", "Website (safepdf.de)"),
                command=self._open_website,
                style="TButton",
            ).pack(fill="x", pady=(0, 6))

            ttk.Button(
                sidebar,
                text=self._get_lang_text("btn_diffanydoc", "Compare PDFs: DiffAnyDoc ↗"),
                command=self._open_diffanydoc,
                style="TButton",
            ).pack(fill="x", pady=(0, 6))

            # Left main area: formatted scrollable documentation
            doc_container = ttk.Frame(main_frame, style="TFrame")
            doc_container.pack(side="left", fill="both", expand=True)

            help_text = self._load_help_text()
            help_text_widget = tk.Text(
                doc_container,
                wrap=tk.WORD,
                font=(self.font, 10),
                bg=CommonElements.TEXT_BG,
                fg=CommonElements.TEXT_FG,
                insertbackground=CommonElements.TEXT_FG,
                borderwidth=0,
                highlightthickness=1,
                highlightbackground=CommonElements.TAB_BG,
                highlightcolor=CommonElements.TAB_BG,
                padx=16,
                pady=14,
                relief=tk.FLAT,
                cursor="arrow",
            )
            self._render_formatted_help(help_text_widget, help_text)
            help_text_widget.config(state=tk.DISABLED)

            sb = ttk.Scrollbar(doc_container, orient="vertical", command=help_text_widget.yview)
            help_text_widget["yscrollcommand"] = sb.set

            help_text_widget.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
        except Exception:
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
        """Show a modal help dialog with the same formatted, theme-aware content."""
        help_text = self._load_help_text()
        try:
            self.font = CommonElements.FONT
            dlg = tk.Toplevel(self.root)
            dlg.title(self._get_lang_text("help_dialog_title", "SafePDF Help"))
            dlg.transient(self.root)
            CommonElements.safe_grab_set(dlg)
            CommonElements.apply_window_icon(dlg)
            dlg.geometry("680x500")
            dlg.configure(bg=CommonElements.BG_CARD)

            try:
                x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - 340)
                y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - 250)
                dlg.geometry(f"+{x}+{y}")
            except Exception:
                pass

            body_frame = ttk.Frame(dlg, style="TFrame")
            body_frame.pack(fill="both", expand=True, padx=14, pady=(14, 8))

            txt = tk.Text(
                body_frame,
                wrap=tk.WORD,
                font=(self.font, 10),
                bg=CommonElements.TEXT_BG,
                fg=CommonElements.TEXT_FG,
                borderwidth=0,
                padx=14,
                pady=12,
                relief=tk.FLAT,
            )
            self._render_formatted_help(txt, help_text)
            txt.config(state=tk.DISABLED)
            sb = ttk.Scrollbar(body_frame, orient="vertical", command=txt.yview)
            txt["yscrollcommand"] = sb.set
            txt.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")

            btn_frame = ttk.Frame(dlg, style="TFrame")
            btn_frame.pack(fill="x", padx=14, pady=(0, 12))
            ttk.Button(
                btn_frame,
                text=self._get_lang_text("btn_close", "Close"),
                command=dlg.destroy,
                style="TButton",
            ).pack(side="right")
        except Exception:
            try:
                messagebox.showinfo("SafePDF Help", help_text or LanguageElements.HELP_UNAVAILABLE)
            except Exception:
                pass
