"""
Update UI Components - Handles update-related dialogs and interactions
"""

import logging
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .common_elements import CommonElements
from .theme import palette as theme_palette

logger = logging.getLogger("SafePDF.UI.Update")


class UpdateUI:
    def __init__(self, root, controller, font=CommonElements.FONT, language_manager=None):
        self.root = root
        self.controller = controller
        self.font = font
        self.language_manager = language_manager

    def _resolve_colors(self, ui=None):
        """Return active theme palette and normalized button/surface colors."""
        if ui is not None and hasattr(ui, "_resolve_theme_palette"):
            pal = ui._resolve_theme_palette()
        else:
            pal = theme_palette("dark" if str(CommonElements.BG_MAIN).lower() == "#13161c" else "light")

        bg_main = pal["bg_main"]
        fg_text = pal["fg_text"]
        border_col = pal.get("border", "#e3e6eb")
        is_dark = (
            str(pal.get("theme", "")).lower() == "dark"
            if "theme" in pal
            else bg_main.lower() not in ("#ffffff", "#f8fafc", "#f4f5f7", "#f5f6f8")
        )
        return {
            "pal": pal,
            "is_dark": is_dark,
            "bg_main": bg_main,
            "card_bg": pal["bg_card"],
            "fg_text": fg_text,
            "muted_text": pal["muted_text"],
            "border": border_col,
            "accent": pal.get("accent", "#e11d48"),
            "accent_hover": pal.get("accent_hover", "#be123c"),
            "accent_fg": pal.get("accent_fg", "#ffffff"),
            "entry_bg": pal.get("entry_bg", "#151921" if is_dark else "#ffffff"),
            "entry_fg": pal.get("entry_fg", fg_text),
            "btn_sec_bg": pal.get("secondary_button_bg", "#262d3a" if is_dark else "#eef0f4"),
            "btn_sec_active": pal.get("secondary_button_active", border_col),
            "btn_sec_fg": pal.get("button_fg", fg_text),
        }

    def _apply_window_icon(self, window):
        """Apply the SafePDF application icon to a popup Toplevel window."""
        try:
            base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
            ico_path = base / "assets" / "icon.ico"
            png_path = base / "assets" / "icon.png"
            if sys.platform == "win32" and ico_path.exists():
                window.iconbitmap(str(ico_path))
            elif png_path.exists():
                img = tk.PhotoImage(file=str(png_path))
                window._popup_icon_img = img
                window.wm_iconphoto(False, img)
        except Exception:
            pass

    def load_pro_features(self):
        """Load pro features list from pro_features.txt or return fallback list"""
        try:
            # Prefer localized pro_features under text/<lang>/pro_features.txt
            lang_code = CommonElements.SELECTED_LANGUAGE or "en"
            try:
                lang_var = getattr(self.controller, "language_var", None)
                if lang_var and hasattr(lang_var, "get"):
                    v = lang_var.get()
                    if v and isinstance(v, str) and len(v) <= 5:
                        lang_code = v
            except Exception:
                lang_code = CommonElements.SELECTED_LANGUAGE or "en"

            # Get base directory - handle both Python and PyInstaller
            if getattr(sys, "frozen", False):
                base_dir = Path(sys._MEIPASS)
            else:
                base_dir = Path(__file__).parent.parent

            candidates = [base_dir / "text" / lang_code / "pro_features.txt", base_dir / "text" / "pro_features.txt"]
            for pro_features_path in candidates:
                try:
                    if pro_features_path.exists():
                        with open(str(pro_features_path), "r", encoding="utf-8") as f:
                            features = [line.strip() for line in f if line.strip()]
                            return features
                except Exception:
                    logger.debug(f"Error reading pro features from {pro_features_path}", exc_info=True)
                    continue
        except Exception:
            logger.debug("Error loading pro features from file", exc_info=True)
            pass

        return [
            "Ultra High Quality & Lossless Compression (300 DPI)",
            "Multi-File Batch Processing Queue (2+ PDFs at once)",
            "Local OCR Scan (Searchable PDF, PDF/A-2b, DOCX & TXT)",
            "AES-256 Password Encryption for sensitive PDFs",
            "Permanent Redaction (scrub confidential text & areas)",
            "Custom Text Watermarking with opacity and angle controls",
            "Background Watch Folder automation for incoming PDFs",
            "100% Offline Ed25519 License Verification (zero telemetry)",
        ]

    def update_pro_ui(self, ui):
        """Update UI widgets related to Pro status. `ui` is the main SafePDFUI instance."""
        try:
            is_pro = self.controller.is_pro_activated

            # Update ultra compression option
            ultra_unlocked = bool(is_pro or getattr(self.controller, "pro_trial_active", False))
            if hasattr(ui, "ultra_radio") and ui.ultra_radio is not None:
                try:
                    base_label = getattr(ui, "_ultra_base_label", "") or str(ui.ultra_radio.cget("text")).lstrip("🔒 ")
                    ui.ultra_radio.config(
                        state="normal" if ultra_unlocked else "disabled",
                        text=base_label if ultra_unlocked else f"🔒 {base_label}",
                        cursor="arrow" if ultra_unlocked else "hand2",
                    )
                    if hasattr(ui, "ultra_pro_badge") and ui.ultra_pro_badge is not None:
                        if ultra_unlocked:
                            ui.ultra_pro_badge.pack_forget()
                        else:
                            ui.ultra_pro_badge.pack(side="left", padx=(6, 0))
                except tk.TclError:
                    pass

            # Update bottom pro status button
            if hasattr(ui, "pro_status_btn"):
                if is_pro:
                    remaining_days = self.controller.get_pro_remaining_days()
                    is_expired = (
                        not getattr(self.controller, "is_lifetime_license", False)
                        and self.controller.pro_expiry_date is not None
                        and datetime.now() > self.controller.pro_expiry_date
                    )
                    if is_expired:
                        status_text = (
                            self.language_manager.get("pro_status_expired", "✓ PRO (EXPIRED)")
                            if self.language_manager
                            else "✓ PRO (EXPIRED)"
                        )
                        status_color = "#ff6b35"
                    elif getattr(self.controller, "is_b2b_license", False):
                        org = getattr(self.controller, "license_org_name", None) or "Team"
                        status_text = f"✓ B2B: {org}"
                        status_color = "#1e293b"
                    elif remaining_days is None:
                        status_text = (
                            self.language_manager.get("pro_status_lifetime", "✓ PRO Lifetime")
                            if self.language_manager
                            else "✓ PRO Lifetime"
                        )
                        status_color = "#00b386"
                    else:
                        days_plural = "" if remaining_days == 1 else "s"
                        status_text = (
                            self.language_manager.get(
                                "pro_status_active", "✓ PRO ({days} day{days_plural} remaining)"
                            ).format(days=remaining_days, days_plural=days_plural)
                            if self.language_manager
                            else f"✓ PRO ({remaining_days} day{'s' if remaining_days != 1 else ''} remaining)"
                        )
                        status_color = "#00b386"
                else:
                    status_text = (
                        self.language_manager.get("pro_status_free", "FREE Version - Upgrade now!")
                        if self.language_manager
                        else "FREE Version - Upgrade now!"
                    )
                    status_color = "#888888"
                try:
                    ui.pro_status_btn.config(text=status_text, bg=status_color)
                except Exception:
                    pass

            if hasattr(ui, "refresh_b2b_badge"):
                try:
                    ui.refresh_b2b_badge()
                except Exception:
                    pass

            # Refresh operation cards so [PRO] locks/badges reflect new state (only if already built)
            if (
                getattr(ui, "_operation_tab_built", False)
                and hasattr(ui, "operation_frame")
                and ui.operation_frame is not None
            ):
                try:
                    for w in ui.operation_frame.winfo_children():
                        w.destroy()
                    ui.create_operation_tab(async_build=False)
                except Exception:
                    pass

            # Update title bar pro badge
            if hasattr(ui, "pro_badge_label"):
                pro_badge_color = "#00b386" if is_pro else "#888888"
                if is_pro:
                    is_expired = self.controller.pro_expiry_date and datetime.now() > self.controller.pro_expiry_date
                    pro_badge_text = (
                        self.language_manager.get("pro_badge_expired", "PRO (Expired)")
                        if is_expired
                        else self.language_manager.get("pro_badge_active", "PRO (Active)")
                        if self.language_manager
                        else ("PRO (Expired)" if is_expired else "PRO (Active)")
                    )
                else:
                    pro_badge_text = (
                        self.language_manager.get("pro_badge_free", "FREE") if self.language_manager else "FREE"
                    )
                try:
                    ui.pro_badge_label.config(text=pro_badge_text, bg=pro_badge_color)
                except Exception:
                    pass

            # If ultra was selected but pro is deactivated, switch to very high
            try:
                if not is_pro and getattr(ui, "quality_var", None) and ui.quality_var.get() == "ultra":
                    ui.quality_var.set("very_high")
                    if hasattr(ui, "update_compression_visual"):
                        ui.update_compression_visual()
            except Exception:
                pass
        except Exception:
            logger.debug("Error updating pro UI", exc_info=True)

    def show_pro_dialog(self, ui, retry_command=None):
        """Show pro activation/features dialog. `ui` is the SafePDFUI instance."""
        try:
            c = self._resolve_colors(ui)
            bg_main = c["bg_main"]
            card_bg = c["card_bg"]
            fg_text = c["fg_text"]
            muted_text = c["muted_text"]
            border_col = c["border"]
            accent_color = c["accent"]
            accent_hover = c["accent_hover"]
            accent_fg = c["accent_fg"]
            is_dark = c["is_dark"]
            entry_bg = c["entry_bg"]
            entry_fg = c["entry_fg"]
            btn_sec_bg = c["btn_sec_bg"]
            btn_sec_active = c["btn_sec_active"]
            btn_sec_fg = c["btn_sec_fg"]

            def _t(key, default):
                return self.language_manager.get(key, default) if self.language_manager else default

            dlg = tk.Toplevel(self.root)
            dlg.title(_t("pro_dialog_title", "SafePDF Pro"))
            dlg.transient(self.root)
            CommonElements.safe_grab_set(dlg)
            dlg_w = 740 if self.controller.is_pro_activated else 960
            dlg_h = 560 if self.controller.is_pro_activated else 710
            dlg.resizable(True, True)
            dlg.minsize(
                700 if self.controller.is_pro_activated else 920,
                520 if self.controller.is_pro_activated else 680,
            )
            self._apply_window_icon(dlg)

            dlg.geometry(f"{dlg_w}x{dlg_h}")
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - (dlg_w // 2))
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - (dlg_h // 2))
            dlg.geometry(f"+{x}+{y}")
            dlg.configure(bg=bg_main)

            body = tk.Frame(dlg, bg=bg_main)
            body.pack(fill="both", expand=True, padx=22, pady=18)

            if self.controller.is_pro_activated:
                tier_label = (getattr(self.controller, "license_tier", None) or "pro").replace("_", " ").upper()
                header_title = (
                    f"B2B License Active — {self.controller.license_org_name}"
                    if getattr(self.controller, "is_b2b_license", False) and getattr(self.controller, "license_org_name", None)
                    else _t("pro_active_header", "Pro License Active")
                )

                remaining_days = self.controller.get_pro_remaining_days()
                is_expired = (
                    not getattr(self.controller, "is_lifetime_license", False)
                    and self.controller.pro_expiry_date is not None
                    and datetime.now() > self.controller.pro_expiry_date
                )
                if is_expired:
                    expiry_text = _t("pro_expired", "Your Pro license has expired")
                    status_bg = "#2b161b" if is_dark else "#fff7ed"
                    status_border = "#f97316"
                    status_fg = "#fb923c" if is_dark else "#c2410c"
                else:
                    seats = getattr(self.controller, "license_seats", 1)
                    if remaining_days is None:
                        expiry_text = f"Lifetime (Never Expires)  •  Seats: {seats}"
                    else:
                        day_text = _t(
                            "pro_remaining_single" if remaining_days == 1 else "pro_remaining",
                            "day remaining" if remaining_days == 1 else "days remaining",
                        )
                        expiry_text = f"{remaining_days} {day_text}  •  Seats: {seats}"
                    status_bg = "#062e24" if is_dark else "#ecfdf5"
                    status_border = "#10b981"
                    status_fg = "#34d399" if is_dark else "#047857"

                lic_data = getattr(self.controller, "license_data", None) or {}
                lic_id = lic_data.get("license_id") or "-"
                issued_at = lic_data.get("issued_at") or "-"
                meta_text = f"License ID: {lic_id}  •  Issued: {issued_at}"

                def copy_license_details():
                    details = (
                        f"SafePDF License\n"
                        f"Tier: {tier_label}\n"
                        f"License ID: {lic_id}\n"
                        f"Organization: {getattr(self.controller, 'license_org_name', None) or 'N/A'}\n"
                        f"Seats: {getattr(self.controller, 'license_seats', 1)}\n"
                        f"Issued: {issued_at}\n"
                        f"Expires: {lic_data.get('expires_at') or 'Never (Lifetime)'}"
                    )
                    dlg.clipboard_clear()
                    dlg.clipboard_append(details)
                    messagebox.showinfo(
                        _t("pro_copy_details_title", "Copied"),
                        _t("pro_copy_details_msg", "License details copied to clipboard."),
                    )

                status_card = tk.Frame(
                    body,
                    bg=status_bg,
                    highlightbackground=status_border,
                    highlightthickness=1,
                    padx=18,
                    pady=14,
                )
                status_card.pack(fill="x", pady=(0, 14))

                status_left = tk.Frame(status_card, bg=status_bg)
                status_left.pack(side="left", fill="x", expand=True)

                title_row = tk.Frame(status_left, bg=status_bg)
                title_row.pack(anchor="w", pady=(0, 4))
                tk.Label(
                    title_row,
                    text=header_title,
                    font=(CommonElements.FONT, 13, "bold"),
                    bg=status_bg,
                    fg=status_fg,
                ).pack(side="left")
                tk.Label(
                    title_row,
                    text=tier_label,
                    font=(CommonElements.FONT, 8, "bold"),
                    bg=status_border,
                    fg="#ffffff",
                    padx=7,
                    pady=1,
                ).pack(side="left", padx=(10, 0))

                tk.Label(
                    status_left,
                    text=expiry_text,
                    font=(CommonElements.FONT, 10, "bold"),
                    bg=status_bg,
                    fg=fg_text,
                ).pack(anchor="w", pady=(0, 2))
                tk.Label(
                    status_left,
                    text=meta_text,
                    font=(CommonElements.FONT, 8),
                    bg=status_bg,
                    fg=muted_text,
                ).pack(anchor="w")

                tk.Button(
                    status_card,
                    text=_t("pro_copy_details", "Copy License Details"),
                    command=copy_license_details,
                    font=(CommonElements.FONT, 9, "bold"),
                    bg=btn_sec_bg,
                    fg=btn_sec_fg,
                    activebackground=btn_sec_active,
                    activeforeground=btn_sec_fg,
                    highlightbackground=border_col,
                    highlightthickness=1,
                    bd=0,
                    padx=12,
                    pady=7,
                    cursor="hand2",
                    relief=tk.FLAT,
                ).pack(side="right", anchor="n", padx=(12, 0))

                features_card = tk.Frame(
                    body,
                    bg=card_bg,
                    highlightbackground=border_col,
                    highlightthickness=1,
                    padx=18,
                    pady=14,
                )
                features_card.pack(fill="both", expand=True, pady=(0, 14))

                tk.Label(
                    features_card,
                    text=_t("pro_enabled_features", "Enabled Pro Capabilities"),
                    font=(CommonElements.FONT, 11, "bold"),
                    bg=card_bg,
                    fg=fg_text,
                ).pack(anchor="w", pady=(0, 10))

                features_grid = tk.Frame(features_card, bg=card_bg)
                features_grid.pack(fill="both", expand=True)
                features_grid.grid_columnconfigure(0, weight=1, uniform="profeat")
                features_grid.grid_columnconfigure(1, weight=1, uniform="profeat")

                features = self.load_pro_features()
                check_fg = "#34d399" if is_dark else "#059669"
                for idx, feature in enumerate(features):
                    clean_feat = feature.lstrip("•✓- ").strip()
                    row = idx // 2
                    col = idx % 2
                    item_row = tk.Frame(features_grid, bg=card_bg)
                    item_row.grid(row=row, column=col, sticky="nw", padx=(0, 14 if col == 0 else 0), pady=4)
                    tk.Label(
                        item_row,
                        text="✓",
                        font=(CommonElements.FONT, 9, "bold"),
                        bg=card_bg,
                        fg=check_fg,
                    ).pack(side="left", anchor="n", padx=(0, 6))
                    tk.Label(
                        item_row,
                        text=clean_feat,
                        font=(CommonElements.FONT, 9),
                        bg=card_bg,
                        fg=fg_text,
                        justify="left",
                        wraplength=280,
                        anchor="w",
                    ).pack(side="left", fill="x", expand=True)

                renewal_frame = tk.Frame(
                    body,
                    bg=card_bg,
                    highlightbackground=border_col,
                    highlightthickness=1,
                    padx=18,
                    pady=14,
                )
                renewal_frame.pack(fill="x")

                tk.Label(
                    renewal_frame,
                    text=_t("pro_extend_license", "Update or Switch License Key"),
                    font=(CommonElements.FONT, 10, "bold"),
                    bg=card_bg,
                    fg=fg_text,
                ).pack(anchor="w", pady=(0, 3))

                tk.Label(
                    renewal_frame,
                    text=_t(
                        "pro_extend_desc",
                        "Paste a new license key (SPDF-...) below, or optionally browse for a .key file.",
                    ),
                    font=(CommonElements.FONT, 9),
                    bg=card_bg,
                    fg=muted_text,
                ).pack(anchor="w", pady=(0, 8))
            else:
                header_frame = tk.Frame(body, bg=bg_main)
                header_frame.pack(fill="x", pady=(0, 10))

                tk.Label(
                    header_frame,
                    text=_t("pro_upgrade_header", "Upgrade to SafePDF Pro"),
                    font=(CommonElements.FONT, 16, "bold"),
                    bg=bg_main,
                    fg=accent_color,
                ).pack(pady=(0, 4))

                tk.Label(
                    header_frame,
                    text=_t(
                        "pro_upgrade_sub",
                        "Unlock batch queues, local OCR PDF/A-2b, AES-256 encryption, redaction, and Watch Folder.",
                    ),
                    font=(CommonElements.FONT, 9),
                    bg=bg_main,
                    fg=muted_text,
                ).pack()

                renewal_frame = tk.Frame(
                    body,
                    bg=card_bg,
                    highlightbackground=border_col,
                    highlightthickness=1,
                    padx=16,
                    pady=12,
                )
                renewal_frame.pack(fill="x", pady=(4, 12))

                tk.Label(
                    renewal_frame,
                    text=_t("pro_have_license", "Have a license key?"),
                    font=(CommonElements.FONT, 10, "bold"),
                    bg=card_bg,
                    fg=fg_text,
                ).pack(anchor="w", pady=(0, 3))

                tk.Label(
                    renewal_frame,
                    text=_t(
                        "pro_upload_desc",
                        "Paste your license key (SPDF-...) below, or optionally browse for a .key file.",
                    ),
                    font=(CommonElements.FONT, 9),
                    bg=card_bg,
                    fg=muted_text,
                ).pack(anchor="w", pady=(0, 8))

            key_frame = tk.Frame(renewal_frame, bg=card_bg)
            key_frame.pack(fill="x")

            entry_box = tk.Frame(
                key_frame,
                bg=entry_bg,
                highlightbackground=border_col,
                highlightthickness=1,
                padx=6,
                pady=4,
            )
            entry_box.pack(side="left", fill="both", expand=True)

            license_text = tk.Text(
                entry_box,
                height=3,
                wrap="char",
                font=(CommonElements.FONT, 9),
                bg=entry_bg,
                fg=entry_fg,
                insertbackground=entry_fg,
                bd=0,
                highlightthickness=0,
                relief=tk.FLAT,
            )
            license_sb = ttk.Scrollbar(entry_box, orient="vertical", command=license_text.yview)
            license_text.configure(yscrollcommand=license_sb.set)
            license_text.pack(side="left", fill="both", expand=True)
            license_sb.pack(side="right", fill="y")

            def _set_license_input(value: str):
                license_text.delete("1.0", "end")
                license_text.insert("1.0", value)

            def paste_license():
                try:
                    clip = dlg.clipboard_get()
                    if clip:
                        _set_license_input(clip.strip())
                except Exception:
                    messagebox.showwarning(
                        _t("pro_activation", "Activation"),
                        _t("pro_clipboard_empty", "Clipboard does not contain text."),
                    )

            def browse_license():
                file_path = filedialog.askopenfilename(
                    parent=dlg,
                    title=_t("pro_select_file", "Select License File"),
                    filetypes=[
                        (_t("pro_file_type", "License files"), "*.key *.lic"),
                        ("All files", "*.*"),
                    ],
                )
                if file_path:
                    _set_license_input(file_path)
                    activate_pro()

            btn_col = tk.Frame(key_frame, bg=card_bg)
            btn_col.pack(side="left", padx=(8, 0), anchor="n")

            paste_btn = tk.Button(
                btn_col,
                text=_t("btn_paste", "Paste"),
                command=paste_license,
                font=(CommonElements.FONT, 9),
                bg=btn_sec_bg,
                fg=btn_sec_fg,
                activebackground=btn_sec_active,
                activeforeground=btn_sec_fg,
                bd=0,
                padx=10,
                pady=5,
                cursor="hand2",
                relief=tk.FLAT,
            )
            paste_btn.pack(side="left", padx=(0, 6))

            browse_btn = tk.Button(
                btn_col,
                text=_t("btn_browse", "Browse"),
                command=browse_license,
                font=(CommonElements.FONT, 9),
                bg=btn_sec_bg,
                fg=btn_sec_fg,
                activebackground=btn_sec_active,
                activeforeground=btn_sec_fg,
                bd=0,
                padx=10,
                pady=5,
                cursor="hand2",
                relief=tk.FLAT,
            )
            browse_btn.pack(side="left")

            def activate_pro():
                license_input = license_text.get("1.0", "end").strip()
                if not license_input:
                    messagebox.showwarning(
                        _t("pro_activation", "Activation"),
                        _t("pro_select_file_warning", "Please paste a license key or select a .key file."),
                        parent=dlg,
                    )
                    return
                success, message = self.controller.activate_pro_features(license_input)
                if success:
                    messagebox.showinfo(
                        _t("pro_activation_success", "Activation Successful"),
                        message,
                        parent=dlg,
                    )
                    dlg.destroy()
                    try:
                        self.update_pro_ui(ui)
                        if hasattr(ui, "add_notification"):
                            tier = (getattr(self.controller, "license_tier", None) or "pro").replace("_", " ").upper()
                            ui.add_notification("License Activated", f"{tier} unlocked.", level="success")
                    except Exception:
                        pass
                else:
                    messagebox.showerror(
                        _t("pro_activation_failed", "Activation Failed"),
                        message,
                        parent=dlg,
                    )

            activate_btn = tk.Button(
                btn_col,
                text=_t("btn_activate_now", "Activate Now!"),
                command=activate_pro,
                font=(CommonElements.FONT, 9, "bold"),
                bg=accent_color,
                fg=accent_fg,
                activebackground=accent_hover,
                activeforeground=accent_fg,
                bd=0,
                padx=14,
                pady=5,
                cursor="hand2",
                relief=tk.FLAT,
            )
            activate_btn.pack(side="left", padx=(6, 0))
            license_text.bind("<Return>", lambda e: (activate_pro(), "break")[1])

            if not self.controller.is_pro_activated:
                def open_checkout(url):
                    try:
                        import webbrowser

                        webbrowser.open(url)
                    except Exception:
                        messagebox.showerror(
                            "Error",
                            self.language_manager.get("pro_could_not_open", "Could not open website.")
                            if self.language_manager
                            else "Could not open website.",
                        )

                promo_bar = tk.Frame(body, bg="#101419", padx=12, pady=6)
                promo_bar.pack(fill="x", pady=(0, 8))
                tk.Label(
                    promo_bar,
                    text=(
                        self.language_manager.get(
                            "pro_promo_banner",
                            "Year-End Launch — 35% OFF all plans (Code: M5MFG8Y auto-applied at checkout)",
                        )
                        if self.language_manager
                        else "Year-End Launch — 35% OFF all plans (Code: M5MFG8Y auto-applied at checkout)"
                    ),
                    font=(CommonElements.FONT, 9, "bold"),
                    bg="#101419",
                    fg="#ffffff",
                ).pack(side="left")
                tk.Label(
                    promo_bar,
                    text="M5MFG8Y",
                    font=(CommonElements.FONT, 8, "bold"),
                    bg=accent_color,
                    fg="#ffffff",
                    padx=8,
                    pady=2,
                ).pack(side="right")

                plans_frame = tk.Frame(body, bg=bg_main)
                plans_frame.pack(fill="both", expand=True, pady=(4, 8))
                for col in range(4):
                    plans_frame.grid_columnconfigure(col, weight=1, uniform="plans")

                card_default_bg = card_bg
                card_rec_bg = "#2b161b" if is_dark else "#fff8f8"

                plans = [
                    {
                        "title": self.language_manager.get("plan_monthly_title", "Pro Monthly")
                        if self.language_manager
                        else "Pro Monthly",
                        "price": self.language_manager.get("plan_monthly_price", "€2.59 / mo (was €3.99)")
                        if self.language_manager
                        else "€2.59 / mo (was €3.99)",
                        "badge": None,
                        "desc": self.language_manager.get(
                            "plan_monthly_desc",
                            "• Batch Processing (2+ files)\n• OCR PDF & PDF/A-2b\n• Redact, AES-256 & Watermark\n• Watch Folder Automation",
                        )
                        if self.language_manager
                        else "• Batch Processing (2+ files)\n• OCR PDF & PDF/A-2b\n• Redact, AES-256 & Watermark\n• Watch Folder Automation",
                        "highlight": False,
                        "btn_bg": "#334155",
                        "url": "https://safepdf.gumroad.com/l/month/M5MFG8Y",
                    },
                    {
                        "title": self.language_manager.get("plan_annual_title", "Pro Annual")
                        if self.language_manager
                        else "Pro Annual",
                        "price": self.language_manager.get("plan_annual_price", "€16.24 / yr (was €24.99)")
                        if self.language_manager
                        else "€16.24 / yr (was €24.99)",
                        "badge": None,
                        "desc": self.language_manager.get(
                            "plan_annual_desc",
                            "• Save ~48% vs. monthly\n• All Pro tools unlocked\n• Offline Ed25519 License Key\n• Zero telemetry",
                        )
                        if self.language_manager
                        else "• Save ~48% vs. monthly\n• All Pro tools unlocked\n• Offline Ed25519 License Key\n• Zero telemetry",
                        "highlight": False,
                        "btn_bg": "#334155",
                        "url": "https://safepdf.gumroad.com/l/annual/M5MFG8Y",
                    },
                    {
                        "title": self.language_manager.get("plan_lifetime_title", "Pro Lifetime")
                        if self.language_manager
                        else "Pro Lifetime",
                        "price": self.language_manager.get("plan_lifetime_price", "€32.49 (was €49.99)")
                        if self.language_manager
                        else "€32.49 (was €49.99)",
                        "badge": self.language_manager.get("plan_popular_badge", "MOST POPULAR")
                        if self.language_manager
                        else "MOST POPULAR",
                        "desc": self.language_manager.get(
                            "plan_lifetime_desc",
                            "• No subscription — pay once, use forever\n• All Pro tools included\n• 100% Offline Ed25519 Key\n• Free future updates",
                        )
                        if self.language_manager
                        else "• No subscription — pay once, use forever\n• All Pro tools included\n• 100% Offline Ed25519 Key\n• Free future updates",
                        "highlight": True,
                        "btn_bg": "#b62020",
                        "url": "https://safepdf.gumroad.com/l/lifetime/M5MFG8Y",
                    },
                    {
                        "title": self.language_manager.get("plan_b2b_title", "B2B Office")
                        if self.language_manager
                        else "B2B Office",
                        "price": self.language_manager.get("plan_b2b_price", "From €64.35 (-35%)")
                        if self.language_manager
                        else "From €64.35 (-35%)",
                        "badge": "B2B TEAM",
                        "desc": self.language_manager.get(
                            "plan_b2b_desc",
                            "• Multi-seat (5+ / Unlimited)\n• Organization badge in app\n• IT Silent Deployment\n• CLI & VAT Invoice",
                        )
                        if self.language_manager
                        else "• Multi-seat (5+ / Unlimited)\n• Organization badge in app\n• IT Silent Deployment\n• CLI & VAT Invoice",
                        "highlight": False,
                        "btn_bg": "#1e293b",
                        "url": "https://safepdf.de/contact.html",
                    },
                ]

                for idx, plan in enumerate(plans):
                    border_color = accent_color if plan["highlight"] else border_col
                    plan_card_bg = card_rec_bg if plan["highlight"] else card_default_bg
                    card = tk.Frame(
                        plans_frame,
                        bg=plan_card_bg,
                        highlightbackground=border_color,
                        highlightthickness=2 if plan["highlight"] else 1,
                        padx=10,
                        pady=10,
                    )
                    card.grid(row=0, column=idx, sticky="nsew", padx=5, pady=4)

                    if plan["badge"]:
                        tk.Label(
                            card,
                            text=plan["badge"],
                            font=(CommonElements.FONT, 8, "bold"),
                            bg=accent_color if plan["highlight"] else "#1e293b",
                            fg="#ffffff",
                            padx=8,
                            pady=2,
                        ).pack(pady=(0, 6))
                    else:
                        tk.Label(card, text="", bg=plan_card_bg, font=(CommonElements.FONT, 8)).pack(pady=(0, 6))

                    tk.Label(
                        card,
                        text=plan["title"],
                        font=(CommonElements.FONT, 11, "bold"),
                        bg=plan_card_bg,
                        fg=fg_text,
                        wraplength=190,
                        justify="center",
                    ).pack(pady=(2, 4))

                    tk.Label(
                        card,
                        text=plan["price"],
                        font=(CommonElements.FONT, 11, "bold"),
                        bg=plan_card_bg,
                        fg="#fb7185" if (plan["highlight"] and is_dark) else (accent_color if plan["highlight"] else fg_text),
                        wraplength=195,
                        justify="center",
                    ).pack(pady=(0, 8))

                    tk.Label(
                        card,
                        text=plan["desc"],
                        font=(CommonElements.FONT, 9),
                        bg=plan_card_bg,
                        fg=muted_text,
                        justify="left",
                        wraplength=195,
                    ).pack(fill="both", expand=True, pady=(0, 10))

                    btn_text = (
                        self.language_manager.get("pro_request_b2b", "Contact / Quote")
                        if plan["url"].endswith("contact.html") and self.language_manager
                        else (
                            self.language_manager.get("pro_get_now", "Select Plan")
                            if self.language_manager
                            else "Select Plan"
                        ).lstrip("🌐 ")
                    )
                    tk.Button(
                        card,
                        text=btn_text,
                        command=lambda target_url=plan["url"]: open_checkout(target_url),
                        font=(CommonElements.FONT, 9, "bold"),
                        fg="#ffffff",
                        bg=plan["btn_bg"],
                        bd=0,
                        padx=10,
                        pady=6,
                        cursor="hand2",
                        relief=tk.FLAT,
                    ).pack(fill="x")

                footer_bar = tk.Frame(body, bg=bg_main)
                footer_bar.pack(fill="x", pady=(2, 0))
                tk.Label(
                    footer_bar,
                    text=(
                        self.language_manager.get(
                            "pro_trust_note",
                            "No subscription on Lifetime • Instant Ed25519 key • 14-day refund",
                        )
                        if self.language_manager
                        else "No subscription on Lifetime • Instant Ed25519 key • 14-day refund"
                    ),
                    font=(CommonElements.FONT, 8),
                    bg=bg_main,
                    fg=muted_text,
                ).pack(side="left")

                can_try = (
                    hasattr(self.controller, "grant_pro_trial")
                    and not getattr(self.controller, "pro_trial_used", False)
                    and not getattr(self.controller, "pro_trial_active", False)
                )
                if can_try:
                    def activate_single_trial():
                        if self.controller.grant_pro_trial():
                            dlg.destroy()
                            self.update_pro_ui(ui)
                            if callable(retry_command):
                                retry_command()

                    tk.Button(
                        footer_bar,
                        text=_t("btn_try_pro_free", "Try 1 Pro Tool Free (1 left)"),
                        command=activate_single_trial,
                        font=(CommonElements.FONT, 8, "bold"),
                        bg=btn_sec_bg,
                        fg=btn_sec_fg,
                        activebackground=border_col,
                        activeforeground=btn_sec_fg,
                        bd=0,
                        padx=10,
                        pady=5,
                        cursor="hand2",
                        relief=tk.FLAT,
                    ).pack(side="right")

        except Exception as e:
            logger.error(f"Error showing pro dialog: {e}", exc_info=True)
            messagebox.showerror(
                self.language_manager.get("error_generic", "Error") if self.language_manager else "Error",
                f"{self.language_manager.get('error_open_dialog', 'Could not open dialog:') if self.language_manager else 'Could not open dialog:'} {e}",
            )

    def check_for_updates(self, event=None):
        """Check for updates from GitHub Releases with improved progress dialog"""
        try:
            if getattr(self.controller, "app_settings", {}).get("strict_offline"):
                title = (
                    self.language_manager.get("strict_offline_active_title", "Strict Offline Mode")
                    if self.language_manager
                    else "Strict Offline Mode"
                )
                msg = (
                    self.language_manager.get(
                        "strict_offline_active_msg",
                        "Strict Offline Mode is enabled in Preferences. All network update checks are disabled.",
                    )
                    if self.language_manager
                    else "Strict Offline Mode is enabled in Preferences. All network update checks are disabled."
                )
                messagebox.showinfo(title, msg)
                return

            c = self._resolve_colors()
            progress_dlg = tk.Toplevel(self.root)
            progress_dlg.title(
                self.language_manager.get("update_checking_title", "Checking for Updates")
                if self.language_manager
                else "Checking for Updates"
            )
            progress_dlg.transient(self.root)
            CommonElements.safe_grab_set(progress_dlg)
            self._apply_window_icon(progress_dlg)
            progress_dlg.geometry("360x120")
            progress_dlg.resizable(False, False)
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - (360 // 2))
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - (120 // 2))
            progress_dlg.geometry(f"+{x}+{y}")
            progress_dlg.configure(bg=c["bg_main"])

            card_frame = tk.Frame(
                progress_dlg,
                bg=c["card_bg"],
                highlightbackground=c["border"],
                highlightthickness=1,
                padx=20,
                pady=16,
            )
            card_frame.pack(fill="both", expand=True, padx=14, pady=14)

            tk.Label(
                card_frame,
                text=(
                    self.language_manager.get("update_checking", "Checking for updates...")
                    if self.language_manager
                    else "Checking for updates..."
                ).lstrip("🔄 "),
                font=(self.font, 11, "bold"),
                bg=c["card_bg"],
                fg=c["fg_text"],
            ).pack(pady=(4, 10))
            progress_bar = ttk.Progressbar(card_frame, mode="indeterminate", style="TProgressbar")
            progress_bar.pack(fill="x", pady=(0, 4))
            progress_bar.start()

            def check_updates():
                try:
                    update_info = self.controller.check_for_updates()
                    progress_dlg.destroy()

                    if update_info and update_info.get("available"):
                        self.show_update_dialog(update_info)
                    elif update_info and update_info.get("error") == "rate_limit":
                        messagebox.showinfo(
                            self.language_manager.get("update_limited_title", "Update Check Limited")
                            if self.language_manager
                            else "Update Check Limited",
                            self.language_manager.get(
                                "update_limited_message",
                                "GitHub API rate limit reached. Try again later or set checks to weekly/manual.",
                            )
                            if self.language_manager
                            else "GitHub API rate limit reached. Try again later or set checks to weekly/manual.",
                        )
                    else:
                        messagebox.showinfo(
                            self.language_manager.get("update_up_to_date", "✅ Up to Date")
                            if self.language_manager
                            else "✅ Up to Date",
                            self.language_manager.get("update_latest_version", "You are running the latest version!")
                            if self.language_manager
                            else "You are running the latest version!",
                        )
                except Exception as e:
                    progress_dlg.destroy()
                    messagebox.showerror(
                        self.language_manager.get("update_check_failed", "❌ Update Check Failed")
                        if self.language_manager
                        else "❌ Update Check Failed",
                        f"{self.language_manager.get('update_could_not_check', 'Could not check for updates:') if self.language_manager else 'Could not check for updates:'} {e}",
                    )

            self.root.after(100, check_updates)
        except Exception as e:
            messagebox.showerror(
                self.language_manager.get("error_generic", "Error") if self.language_manager else "Error",
                f"Could not check for updates: {e}",
            )

    @staticmethod
    def _clean_label_text(text: str) -> str:
        """Strip legacy emoji prefixes from update dialog button/label strings."""
        return (text or "").lstrip("❌✕✖×⬇️🔗📋🔄🔍✅ ").strip()

    @staticmethod
    def _format_changelog(raw_notes: str, fallback: str = "No changelog available") -> str:
        """Clean GitHub release notes: remove duplicate '## What's Changed' headers and bot noise."""
        import re

        text = (raw_notes or "").strip()
        if not text:
            return fallback

        cleaned_lines = []
        raw_lines = text.splitlines()
        for idx, raw_line in enumerate(raw_lines):
            stripped = raw_line.strip()
            if not stripped:
                if cleaned_lines and cleaned_lines[-1] != "":
                    cleaned_lines.append("")
                continue
            if re.match(r"^#{1,6}\s*what['’]?s\s+changed\s*:?$", stripped, re.IGNORECASE):
                continue
            if "chore(web): refresh docs/stats.json" in stripped.lower():
                continue
            if stripped.startswith("#"):
                heading = re.sub(r"^#{1,6}\s*", "", stripped).strip()
                if heading:
                    if cleaned_lines and cleaned_lines[-1] != "":
                        cleaned_lines.append("")
                    cleaned_lines.append(heading)
                continue
            if stripped.startswith(("- ", "* ")):
                stripped = "• " + stripped[2:].strip()
            cleaned_lines.append(stripped)

        result = "\n".join(cleaned_lines).strip()
        return result or text

    def show_update_dialog(self, update_info):
        """Enhanced update available dialog with modern design"""
        try:
            c = self._resolve_colors()
            dlg = tk.Toplevel(self.root)
            dlg.title(
                self.language_manager.get("update_available_title", "Update Available")
                if self.language_manager
                else "Update Available"
            )
            dlg.transient(self.root)
            CommonElements.safe_grab_set(dlg)
            dlg.resizable(True, True)
            dlg.minsize(560, 470)
            self._apply_window_icon(dlg)
            dlg.geometry("580x480")
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - (580 // 2))
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - (480 // 2))
            dlg.geometry(f"+{x}+{y}")
            dlg.configure(bg=c["bg_main"])

            card_frame = tk.Frame(
                dlg,
                bg=c["card_bg"],
                highlightbackground=c["border"],
                highlightthickness=1,
                padx=20,
                pady=18,
            )
            card_frame.pack(fill="both", expand=True, padx=16, pady=16)

            header_frame = tk.Frame(card_frame, bg=c["card_bg"])
            header_frame.pack(fill="x", pady=(0, 12))
            tk.Label(
                header_frame,
                text="UPDATE",
                font=(self.font, 8, "bold"),
                bg=c["accent"],
                fg=c["accent_fg"],
                padx=8,
                pady=2,
            ).pack(side="left", padx=(0, 10))
            tk.Label(
                header_frame,
                text=f"Update Available: v{update_info['latest_version']}",
                font=(self.font, 14, "bold"),
                bg=c["card_bg"],
                fg=c["fg_text"],
            ).pack(side="left")

            changelog_frame = tk.Frame(card_frame, bg=c["card_bg"])
            changelog_frame.pack(fill="both", expand=True, pady=(0, 12))

            tk.Label(
                changelog_frame,
                text=self._clean_label_text(
                    self.language_manager.get("update_whats_new", "What's New:")
                    if self.language_manager
                    else "What's New:"
                ),
                font=(self.font, 10, "bold"),
                bg=c["card_bg"],
                fg=c["fg_text"],
            ).pack(anchor="w", pady=(0, 6))

            text_box = tk.Frame(
                changelog_frame,
                bg=c["entry_bg"],
                highlightbackground=c["border"],
                highlightthickness=1,
            )
            text_box.pack(fill="both", expand=True)

            changelog_text = tk.Text(
                text_box,
                wrap=tk.WORD,
                height=10,
                font=(self.font, 10),
                bg=c["entry_bg"],
                fg=c["entry_fg"],
                insertbackground=c["entry_fg"],
                relief="flat",
                highlightthickness=0,
                padx=10,
                pady=8,
                bd=0,
            )
            no_changelog_text = (
                self.language_manager.get("update_no_changelog", "No changelog available")
                if self.language_manager
                else "No changelog available"
            )
            changelog_text.insert(
                "1.0",
                self._format_changelog(update_info.get("changelog", ""), fallback=no_changelog_text),
            )
            changelog_text.config(state=tk.DISABLED)

            sb = ttk.Scrollbar(text_box, orient="vertical", command=changelog_text.yview)
            changelog_text["yscrollcommand"] = sb.set

            changelog_text.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")

            release_url = (update_info.get("release_url") or "").strip() or (
                "https://github.com/mcagriaksoy/SafePDF/releases/latest"
            )
            download_url = (update_info.get("download_url") or "").strip()
            website_url = "https://safepdf.de/downloads.html"

            links_frame = tk.Frame(card_frame, bg=c["card_bg"])
            links_frame.pack(fill="x", pady=(0, 10))
            link_fg = "#60a5fa" if c["is_dark"] else "#0284c7"

            def _add_clickable_link(parent, label_text, url):
                row = tk.Frame(parent, bg=c["card_bg"])
                row.pack(fill="x", pady=1)
                tk.Label(
                    row,
                    text=label_text,
                    font=(self.font, 9, "bold"),
                    bg=c["card_bg"],
                    fg=c["muted_text"],
                ).pack(side="left", padx=(0, 6))
                lbl = tk.Label(
                    row,
                    text=url,
                    font=(self.font, 9, "underline"),
                    bg=c["card_bg"],
                    fg=link_fg,
                    cursor="hand2",
                    anchor="w",
                )
                lbl.pack(side="left", fill="x", expand=True)
                lbl.bind("<Button-1>", lambda _e, target=url: self.open_url(target))

            _add_clickable_link(
                links_frame,
                self.language_manager.get("update_link_website", "Website:")
                if self.language_manager
                else "Website:",
                website_url,
            )
            _add_clickable_link(
                links_frame,
                self.language_manager.get("update_link_github", "GitHub:")
                if self.language_manager
                else "GitHub:",
                release_url,
            )
            if download_url:
                _add_clickable_link(
                    links_frame,
                    self.language_manager.get("update_link_direct", "Direct Download:")
                    if self.language_manager
                    else "Direct Download:",
                    download_url,
                )

            button_frame = tk.Frame(card_frame, bg=c["card_bg"])
            button_frame.pack(fill="x", pady=(4, 0))

            if download_url:
                tk.Button(
                    button_frame,
                    text=self._clean_label_text(
                        self.language_manager.get("update_download", "Download Update")
                        if self.language_manager
                        else "Download Update"
                    ),
                    command=lambda: self.download_update(update_info, dlg),
                    font=(self.font, 9, "bold"),
                    bg=c["accent"],
                    fg=c["accent_fg"],
                    activebackground=c["accent_hover"],
                    activeforeground=c["accent_fg"],
                    bd=0,
                    padx=14,
                    pady=7,
                    cursor="hand2",
                    relief=tk.FLAT,
                ).pack(side="left", padx=(0, 8))
            else:
                tk.Button(
                    button_frame,
                    text=(
                        self.language_manager.get("update_open_downloads", "Open Download Page")
                        if self.language_manager
                        else "Open Download Page"
                    ),
                    command=lambda: self.open_url(website_url),
                    font=(self.font, 9, "bold"),
                    bg=c["accent"],
                    fg=c["accent_fg"],
                    activebackground=c["accent_hover"],
                    activeforeground=c["accent_fg"],
                    bd=0,
                    padx=14,
                    pady=7,
                    cursor="hand2",
                    relief=tk.FLAT,
                ).pack(side="left", padx=(0, 8))
            tk.Button(
                button_frame,
                text=self._clean_label_text(
                    self.language_manager.get("update_view_release", "View Release")
                    if self.language_manager
                    else "View Release"
                ),
                command=lambda: self.open_url(release_url),
                font=(self.font, 9),
                bg=c["btn_sec_bg"],
                fg=c["btn_sec_fg"],
                activebackground=c["btn_sec_active"],
                activeforeground=c["btn_sec_fg"],
                bd=0,
                padx=12,
                pady=7,
                cursor="hand2",
                relief=tk.FLAT,
            ).pack(side="left", padx=(0, 8))
            tk.Button(
                button_frame,
                text=self._clean_label_text(
                    self.language_manager.get("update_later", "Later")
                    if self.language_manager
                    else "Later"
                ),
                command=dlg.destroy,
                font=(self.font, 9),
                bg=c["btn_sec_bg"],
                fg=c["btn_sec_fg"],
                activebackground=c["btn_sec_active"],
                activeforeground=c["btn_sec_fg"],
                bd=0,
                padx=12,
                pady=7,
                cursor="hand2",
                relief=tk.FLAT,
            ).pack(side="right")

        except Exception as e:
            messagebox.showerror("Error", f"Could not show update dialog: {e}")

    def download_update(self, update_info, parent_dlg=None):
        """Download and install update with progress feedback"""
        try:
            if parent_dlg:
                parent_dlg.destroy()

            c = self._resolve_colors()
            download_dlg = tk.Toplevel(self.root)
            download_dlg.title(
                (
                    self.language_manager.get("update_downloading_title", "Downloading Update")
                    if self.language_manager
                    else "Downloading Update"
                ).lstrip("⬇️ ")
            )
            download_dlg.transient(self.root)
            CommonElements.safe_grab_set(download_dlg)
            self._apply_window_icon(download_dlg)
            download_dlg.geometry("400x140")
            download_dlg.resizable(False, False)
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() // 2) - (400 // 2))
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() // 2) - (140 // 2))
            download_dlg.geometry(f"+{x}+{y}")
            download_dlg.configure(bg=c["bg_main"])

            card_frame = tk.Frame(
                download_dlg,
                bg=c["card_bg"],
                highlightbackground=c["border"],
                highlightthickness=1,
                padx=20,
                pady=18,
            )
            card_frame.pack(fill="both", expand=True, padx=14, pady=14)

            tk.Label(
                card_frame,
                text=self.language_manager.get("update_downloading", "Downloading update...")
                if self.language_manager
                else "Downloading update...",
                font=(self.font, 11, "bold"),
                bg=c["card_bg"],
                fg=c["fg_text"],
            ).pack(pady=(4, 10))
            progress_bar = ttk.Progressbar(card_frame, mode="determinate", style="TProgressbar")
            progress_bar.pack(fill="x", pady=(0, 4))

            def perform_download():
                try:
                    success, file_path, error = self.controller.download_update(
                        update_info.get("download_url"), update_info.get("signature_url")
                    )
                    download_dlg.destroy()

                    if success:
                        messagebox.showinfo(
                            self.language_manager.get("update_downloaded", "✅ Update Downloaded")
                            if self.language_manager
                            else "✅ Update Downloaded",
                            self.language_manager.get(
                                "update_download_success",
                                "Update downloaded and verified successfully!\n\nPlease restart the application to apply the update.",
                            )
                            if self.language_manager
                            else "Update downloaded and verified successfully!\n\nPlease restart the application to apply the update.",
                        )
                    else:
                        messagebox.showerror(
                            self.language_manager.get("update_download_failed", "❌ Download Failed")
                            if self.language_manager
                            else "❌ Download Failed",
                            f"{self.language_manager.get('update_could_not_download', 'Could not download update:') if self.language_manager else 'Could not download update:'} {error}",
                        )
                except Exception as e:
                    download_dlg.destroy()
                    messagebox.showerror(
                        self.language_manager.get("update_error", "Error") if self.language_manager else "Error",
                        f"{self.language_manager.get('update_could_not_download_e', 'Could not download update:') if self.language_manager else 'Could not download update:'} {e}",
                    )

            self.root.after(100, perform_download)
        except Exception as e:
            messagebox.showerror("Error", f"Could not download update: {e}")

    def open_github_repo(self):
        """Open the GitHub repository in browser"""
        try:
            import webbrowser

            webbrowser.open("https://github.com/mcagriaksoy/SafePDF")
        except Exception as e:
            messagebox.showerror(
                self.language_manager.get("github_error", "Could not open GitHub repository.")
                if self.language_manager
                else "Could not open GitHub repository.",
                str(e),
            )

    def open_url(self, url):
        """Safely open a URL (reused from main UI)"""
        try:
            from urllib.parse import urlparse

            parsed = urlparse(url)
            if parsed.scheme.lower() in ("http", "https"):
                import webbrowser

                webbrowser.open(url)
                logger.info(f"Opened URL: {url}")
            else:
                messagebox.showwarning(
                    self.language_manager.get("url_security_warning", "Security Warning")
                    if self.language_manager
                    else "Security Warning",
                    self.language_manager.get("url_invalid_scheme", "Invalid URL scheme.")
                    if self.language_manager
                    else "Invalid URL scheme.",
                )
        except Exception as e:
            logger.error(f"Error opening URL {url}: {e}", exc_info=True)
            messagebox.showerror(
                self.language_manager.get("url_error", "Could not open URL:")
                if self.language_manager
                else "Could not open URL:",
                str(e),
            )


"""
UpdateUI - Handles update checking and notifications for SafePDF
"""
