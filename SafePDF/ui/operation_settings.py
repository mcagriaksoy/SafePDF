"""
SafePDF Operation Settings UI - Handles settings UI for specific PDF operations
"""

import tkinter as tk
from tkinter import ttk

from SafePDF.ui.common_elements import CommonElements


class OperationSettingsUI:
    """Helper class to manage operation-specific settings UI creation"""

    def __init__(self, settings_container, lang_manager, controller):
        """
        Initialize operation settings manager.

        Args:
            settings_container: The ttk.Frame to populate with settings
            lang_manager: LanguageManager instance for localized strings
            controller: SafePDFController instance
        """
        self.settings_container = settings_container
        self.lang_manager = lang_manager
        self.controller = controller

        # Settings variables (passed from main UI)
        self.quality_var = None
        self.rotation_var = None
        self.img_quality_var = None
        self.split_var = None
        self.page_range_var = None
        self.repair_var = None
        self.merge_var = None
        self.ocr_output_format_var = None
        self.use_default_output = None
        self.output_path_var = None

        # UI state
        self.compression_visual_frame = None
        self.compression_indicator = None
        self.custom_output_frame = None
        self.ultra_radio = None
        self.ultra_pro_badge = None
        self._ultra_base_label = ""

    def create_compress_settings(
        self,
        quality_var,
        update_compression_visual_callback,
        grayscale_var=None,
        preserve_text_var=None,
        on_upgrade_callback=None,
    ):
        """Create settings for PDF compression"""
        self.quality_var = quality_var
        self.compress_grayscale_var = grayscale_var
        self.compress_preserve_text_var = preserve_text_var

        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get("settings_compression", "Compression Quality:"),
        ).pack(anchor="w", pady=5)

        # Create quality frame with visual feedback
        quality_frame = ttk.Frame(self.settings_container)
        quality_frame.pack(anchor="w", pady=5, fill="x")

        # Left side - radio buttons + extra options
        radio_frame = ttk.Frame(quality_frame)
        radio_frame.pack(side="left", fill="y")

        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_low", "Maximum Compression (Smallest file)"),
            variable=self.quality_var,
            value="low",
            command=update_compression_visual_callback,
        ).pack(anchor="w")
        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_medium", "Balanced (Recommended)"),
            variable=self.quality_var,
            value="medium",
            command=update_compression_visual_callback,
        ).pack(anchor="w")
        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_high", "High Quality (Lighter compression)"),
            variable=self.quality_var,
            value="high",
            command=update_compression_visual_callback,
        ).pack(anchor="w")
        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_very_high", "Very High Quality (Minimal compression)"),
            variable=self.quality_var,
            value="very_high",
            command=update_compression_visual_callback,
        ).pack(anchor="w")

        # Pro feature: Ultra quality
        is_pro = bool(self.controller.is_pro_activated or getattr(self.controller, "pro_trial_active", False))
        self._ultra_base_label = self.lang_manager.get("settings_ultra", "Ultra (Pro - Near-lossless quality)")
        ultra_text = self._ultra_base_label if is_pro else f"🔒 {self._ultra_base_label}"
        ultra_row = ttk.Frame(radio_frame)
        ultra_row.pack(anchor="w")

        self.ultra_radio = ttk.Radiobutton(
            ultra_row,
            text=ultra_text,
            variable=self.quality_var,
            value="ultra",
            command=update_compression_visual_callback,
        )
        self.ultra_radio.pack(side="left")
        self.ultra_radio.config(state="normal" if is_pro else "disabled")
        self.ultra_pro_badge = None
        if not is_pro:
            self.ultra_pro_badge = tk.Label(
                ultra_row,
                text="PRO",
                font=(CommonElements.FONT, 7, "bold"),
                bg=CommonElements.RED_COLOR,
                fg="#ffffff",
                padx=5,
                pady=1,
                cursor="hand2" if on_upgrade_callback else "arrow",
            )
            self.ultra_pro_badge.pack(side="left", padx=(6, 0))
            if on_upgrade_callback:
                def _on_locked_ultra(_event=None):
                    if str(self.ultra_radio.cget("state")) == "disabled":
                        on_upgrade_callback()
                        return "break"
                    return None

                self.ultra_radio.config(cursor="hand2")
                self.ultra_radio.bind("<Button-1>", _on_locked_ultra)
                self.ultra_pro_badge.bind("<Button-1>", lambda _e: on_upgrade_callback())

        if self.compress_grayscale_var is not None or self.compress_preserve_text_var is not None:
            ttk.Separator(radio_frame, orient="horizontal").pack(fill="x", pady=(8, 6))
        if self.compress_grayscale_var is not None:
            ttk.Checkbutton(
                radio_frame,
                text=self.lang_manager.get(
                    "settings_compress_grayscale",
                    "Convert to grayscale (30–60% smaller scans & invoices)",
                ),
                variable=self.compress_grayscale_var,
                command=update_compression_visual_callback,
            ).pack(anchor="w", pady=(0, 2))
        if self.compress_preserve_text_var is not None:
            ttk.Checkbutton(
                radio_frame,
                text=self.lang_manager.get(
                    "settings_compress_preserve_text",
                    "Keep text selectable (skip full-page rasterization)",
                ),
                variable=self.compress_preserve_text_var,
                command=update_compression_visual_callback,
            ).pack(anchor="w")

        # Right side - visual indicator
        self.compression_visual_frame = tk.Frame(quality_frame, bg=CommonElements.BG_CARD, relief=tk.RIDGE, bd=1)
        self.compression_visual_frame.pack(side="right", padx=(20, 0), fill="both", expand=True)

        # Create visual indicator label
        self.compression_indicator = tk.Label(
            self.compression_visual_frame,
            text=self.lang_manager.get("settings_preview", "📊 Compression Preview"),
            font=(CommonElements.FONT, 10, "bold"),
            bg=CommonElements.BG_CARD,
            fg=CommonElements.RED_COLOR,
            pady=CommonElements.PADDING,
        )
        self.compression_indicator.pack(fill="both", expand=True)

        # Initialize visual feedback
        update_compression_visual_callback()

    def update_compression_visual(self, quality_var):
        """Update visual feedback for compression quality"""
        quality = quality_var.get()
        text = self.lang_manager.get(
            "settings_preview_note",
            "Compression results vary by PDF content.",
        )

        if quality == "low":
            text = self.lang_manager.get(
                "settings_low_quality",
                "📊 Low Compression Quality\n• Strongest size reduction\n• More visible image loss\n• Best for sharing drafts",
            )
        elif quality == "medium":
            text = self.lang_manager.get(
                "settings_medium_quality",
                "📊 Medium Compression Quality\n• Balanced reduction\n• Moderate quality retention\n• Good default for most PDFs",
            )
        elif quality == "high":
            text = self.lang_manager.get(
                "settings_high_quality",
                "📊 High Compression Quality\n• Lighter compression\n• Better visual retention\n• File size reduction is less predictable",
            )
        elif quality == "very_high":
            text = self.lang_manager.get(
                "settings_very_high_quality",
                "📊 Very High Compression Quality\n• Minimal compression\n• Strong visual preservation\n• Good when quality matters most",
            )
        elif quality == "ultra":
            text = self.lang_manager.get(
                "settings_ultra_quality",
                "📊 Ultra Compression Quality (Pro)\n• Lightest compression available\n• Maximum visual preservation\n• Typically the largest output among presets",
            )

        extras = []
        src_file = getattr(self.controller, "selected_file", None)
        if src_file:
            try:
                from os import path as os_path

                if os_path.isfile(src_file):
                    mb = os_path.getsize(src_file) / (1024 * 1024)
                    size_str = f"{mb:.2f} MB" if mb >= 0.05 else f"{os_path.getsize(src_file) / 1024:.0f} KB"
                    extras.append(f"{self.lang_manager.get('settings_compress_orig_size', 'Current file')}: {size_str}")
            except Exception:
                pass
        if getattr(self, "compress_grayscale_var", None) is not None and self.compress_grayscale_var.get():
            extras.append(self.lang_manager.get("settings_compress_tag_gray", "• Grayscale mode active"))
        if getattr(self, "compress_preserve_text_var", None) is not None and self.compress_preserve_text_var.get():
            extras.append(self.lang_manager.get("settings_compress_tag_text", "• Text selectability preserved"))
        if extras:
            text = f"{text}\n\n" + "\n".join(extras)

        self.compression_indicator.config(text=text)
        self.compression_visual_frame.config(bg=CommonElements.BG_COLOR)

    def create_rotate_settings(self, rotation_var, on_change_callback=None):
        """Create settings for PDF rotation"""
        self.rotation_var = rotation_var

        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get("settings_rotation", "Rotation Angle:"),
        ).pack(anchor="w", pady=5)
        rotation_frame = ttk.Frame(self.settings_container)
        rotation_frame.pack(anchor="w", pady=5)

        for angle in ["90", "180", "270"]:
            ttk.Radiobutton(
                rotation_frame,
                text=f"{angle}°",
                variable=self.rotation_var,
                value=angle,
                command=on_change_callback,
            ).pack(anchor="w")

    def create_to_jpg_settings(self, img_quality_var):
        """Create settings for PDF to JPG conversion"""
        self.img_quality_var = img_quality_var

        ttk.Label(self.settings_container, text="Image Quality:").pack(anchor="w", pady=5)
        img_quality_frame = ttk.Frame(self.settings_container)
        img_quality_frame.pack(anchor="w", pady=5)

        ttk.Radiobutton(
            img_quality_frame,
            text="Low (Smaller size)",
            variable=self.img_quality_var,
            value="low",
        ).pack(anchor="w")
        ttk.Radiobutton(
            img_quality_frame,
            text="Medium (Balanced)",
            variable=self.img_quality_var,
            value="medium",
        ).pack(anchor="w")
        ttk.Radiobutton(
            img_quality_frame,
            text="High (Better quality)",
            variable=self.img_quality_var,
            value="high",
        ).pack(anchor="w")

    def create_jpg_to_pdf_settings(
        self,
        page_size_var=None,
        margin_var=None,
        quality_var=None,
        on_files_changed=None,
    ):
        """Create interactive settings and image ordering controls for Image to PDF."""
        options_row = ttk.Frame(self.settings_container)
        options_row.pack(fill="x", pady=(2, 6))

        if page_size_var is not None:
            size_frame = ttk.LabelFrame(
                options_row,
                text=self.lang_manager.get("settings_jpg_page_size", "Page Size & Fit"),
                padding="8",
            )
            size_frame.pack(side="left", fill="both", expand=True, padx=(0, 6))
            for label_text, val in (
                (self.lang_manager.get("settings_jpg_size_auto_a4", "Auto A4 (Portrait / Landscape)"), "auto_a4"),
                (self.lang_manager.get("settings_jpg_size_a4_p", "A4 Portrait"), "a4_portrait"),
                (self.lang_manager.get("settings_jpg_size_a4_l", "A4 Landscape"), "a4_landscape"),
                (self.lang_manager.get("settings_jpg_size_orig", "Original Image Size"), "original"),
            ):
                ttk.Radiobutton(size_frame, text=label_text, variable=page_size_var, value=val).pack(anchor="w")

        if quality_var is not None or margin_var is not None:
            right_col = ttk.Frame(options_row)
            right_col.pack(side="left", fill="both", expand=True)

            if quality_var is not None:
                qual_frame = ttk.LabelFrame(
                    right_col,
                    text=self.lang_manager.get("settings_jpg_quality_lbl", "Image Quality / PDF Size"),
                    padding="8",
                )
                qual_frame.pack(fill="x", pady=(0, 6))
                for label_text, val in (
                    (self.lang_manager.get("settings_jpg_qual_med", "Balanced (Recommended)"), "medium"),
                    (self.lang_manager.get("settings_jpg_qual_low", "Compact (Smallest PDF)"), "low"),
                    (self.lang_manager.get("settings_jpg_qual_high", "High Detail"), "high"),
                    (self.lang_manager.get("settings_jpg_qual_orig", "Original Uncompressed"), "original"),
                ):
                    ttk.Radiobutton(qual_frame, text=label_text, variable=quality_var, value=val).pack(anchor="w")

            if margin_var is not None:
                marg_frame = ttk.LabelFrame(
                    right_col,
                    text=self.lang_manager.get("settings_jpg_margin_lbl", "Page Margin"),
                    padding="8",
                )
                marg_frame.pack(fill="x")
                for label_text, val in (
                    (self.lang_manager.get("settings_jpg_margin_none", "None (Edge-to-edge)"), "none"),
                    (self.lang_manager.get("settings_jpg_margin_small", "Small border"), "small"),
                    (self.lang_manager.get("settings_jpg_margin_std", "Standard border"), "standard"),
                ):
                    ttk.Radiobutton(marg_frame, text=label_text, variable=margin_var, value=val).pack(anchor="w")

        self._create_ordered_file_list(
            group_title=self.lang_manager.get("settings_images_order", "Images to Convert (in order)"),
            dialog_title=self.lang_manager.get("select_jpg", "Select Image File(s) (JPG / PNG)"),
            filetypes=[("Image files (JPG / PNG)", "*.jpg;*.jpeg;*.png;*.webp;*.bmp"), ("All files", "*.*")],
            on_files_changed=on_files_changed,
        )

    def _create_ordered_file_list(
        self,
        group_title: str,
        dialog_title: str,
        filetypes,
        on_files_changed=None,
    ):
        """Render a reusable ordered listbox with Move Up / Move Down / Add / Remove controls."""
        style = ttk.Style()
        style.configure("Small.TButton", font=(CommonElements.FONT, 9), padding=4)

        files_frame = ttk.LabelFrame(self.settings_container, text=group_title, padding="10")
        files_frame.pack(fill="both", expand=True, pady=(6, 6))

        layout_frame = ttk.Frame(files_frame)
        layout_frame.pack(fill="both", expand=True)

        list_container = ttk.Frame(layout_frame)
        list_container.pack(side="left", fill="both", expand=True, padx=(0, 10))

        listbox = tk.Listbox(
            list_container,
            bg=CommonElements.ENTRY_BG,
            fg=CommonElements.TEXT_FG,
            selectbackground=CommonElements.RED_COLOR,
            selectforeground="#ffffff",
            font=(CommonElements.FONT, 10),
            height=5,
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        listbox.pack(side="left", fill="both", expand=True)
        self.merge_listbox = listbox

        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=listbox.yview)
        scrollbar.pack(side="right", fill="y")
        listbox.config(yscrollcommand=scrollbar.set)

        btn_frame = ttk.Frame(layout_frame)
        btn_frame.pack(side="right", fill="y")

        def refresh_listbox():
            listbox.delete(0, tk.END)
            for f in self.controller.selected_files:
                listbox.insert(tk.END, f)

        refresh_listbox()

        def move_up():
            sel = listbox.curselection()
            if not sel or sel[0] == 0:
                return
            idx = sel[0]
            files = list(self.controller.selected_files)
            files[idx], files[idx - 1] = files[idx - 1], files[idx]
            self.controller.selected_files = files
            self.controller.selected_file = files[0] if files else None
            refresh_listbox()
            listbox.select_set(idx - 1)
            listbox.see(idx - 1)
            if on_files_changed:
                on_files_changed()

        def move_down():
            sel = listbox.curselection()
            if not sel or sel[0] >= listbox.size() - 1:
                return
            idx = sel[0]
            files = list(self.controller.selected_files)
            files[idx], files[idx + 1] = files[idx + 1], files[idx]
            self.controller.selected_files = files
            self.controller.selected_file = files[0] if files else None
            refresh_listbox()
            listbox.select_set(idx + 1)
            listbox.see(idx + 1)
            if on_files_changed:
                on_files_changed()

        def add_file():
            from tkinter import filedialog

            picked = filedialog.askopenfilenames(title=dialog_title, filetypes=filetypes)
            if picked:
                files = list(self.controller.selected_files)
                for f in picked:
                    if f not in files:
                        files.append(f)
                self.controller.selected_files = files
                self.controller.selected_file = files[0] if files else None
                refresh_listbox()
                listbox.select_set(tk.END)
                listbox.see(tk.END)
                if on_files_changed:
                    on_files_changed()

        def remove_file():
            sel = listbox.curselection()
            if not sel:
                return
            idx = sel[0]
            files = list(self.controller.selected_files)
            if 0 <= idx < len(files):
                del files[idx]
                self.controller.selected_files = files
                self.controller.selected_file = files[0] if files else None
                refresh_listbox()
                if files:
                    listbox.select_set(min(idx, len(files) - 1))
                if on_files_changed:
                    on_files_changed()

        ttk.Button(btn_frame, text=self.lang_manager.get("merge_move_up", "▲ Move Up"), style="Small.TButton", width=15, command=move_up).pack(pady=2, fill="x")
        ttk.Button(btn_frame, text=self.lang_manager.get("merge_move_down", "▼ Move Down"), style="Small.TButton", width=15, command=move_down).pack(pady=2, fill="x")
        ttk.Button(btn_frame, text=self.lang_manager.get("merge_add_file", "➕ Add File"), style="Small.TButton", width=15, command=add_file).pack(pady=2, fill="x")
        ttk.Button(btn_frame, text=self.lang_manager.get("merge_remove", "❌ Remove"), style="Small.TButton", width=15, command=remove_file).pack(pady=2, fill="x")

    def create_repair_settings(self, repair_var):
        """Create settings for PDF repair"""
        self.repair_var = repair_var

        ttk.Label(self.settings_container, text="Repair Options:").pack(anchor="w", pady=5)
        repair_frame = ttk.Frame(self.settings_container)
        repair_frame.pack(anchor="w", pady=5)

        ttk.Checkbutton(
            repair_frame,
            text="Attempt to recover corrupted structure",
            variable=self.repair_var,
        ).pack(anchor="w")

    def create_merge_settings(self, merge_var, selected_files, on_files_changed=None):
        """Create settings for PDF merging with interactive ordering, adding, and removing files"""
        self.merge_var = merge_var

        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get("settings_merge_options", "Merge Options:"),
        ).pack(anchor="w", pady=5)

        merge_frame = ttk.Frame(self.settings_container)
        merge_frame.pack(anchor="w", pady=5)

        ttk.Checkbutton(
            merge_frame,
            text=self.lang_manager.get("settings_merge_page_numbers", "Add page numbers to merged PDF"),
            variable=self.merge_var,
        ).pack(anchor="w")

        self._create_ordered_file_list(
            group_title=self.lang_manager.get("settings_files_to_merge", "Files to Merge (in order)"),
            dialog_title=self.lang_manager.get("select_merge_files", "Select PDF Files to Merge"),
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            on_files_changed=on_files_changed,
        )

    def create_split_settings(self, split_var, page_range_var):
        """Create settings for PDF splitting"""
        self.split_var = split_var
        self.page_range_var = page_range_var

        ttk.Label(self.settings_container, text="Split Method:").pack(anchor="w", pady=5)
        split_frame = ttk.Frame(self.settings_container)
        split_frame.pack(anchor="w", pady=5)

        ttk.Radiobutton(split_frame, text="Split by pages", variable=self.split_var, value="pages").pack(anchor="w")
        ttk.Radiobutton(split_frame, text="Split by range", variable=self.split_var, value="range").pack(anchor="w")

        # Add range entry for custom ranges
        range_frame = ttk.Frame(self.settings_container)
        range_frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(range_frame, text="Page Range (e.g., 1-5,7,10-12):").pack(anchor="w")
        range_entry = ttk.Entry(range_frame, textvariable=self.page_range_var)
        range_entry.pack(anchor="w", fill="x", pady=2)

    def create_to_word_settings(self):
        """Create settings for PDF to Word conversion"""
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_to_word_intro",
                "Convert a text-based PDF into an editable DOCX document",
            ),
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_word_bullet_extracts",
                "• Extracts embedded text from PDF",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_word_bullet_formatting",
                "• Attempts to preserve basic formatting",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_word_bullet_images",
                "• Includes images where possible",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_word_bullet_requires",
                "• Requires python-docx and pypdfium2",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")

    def create_to_excel_settings(self):
        """Create settings for PDF to Excel (.xlsx) conversion."""
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_to_excel_intro",
                "Extract detected PDF tables and structured text rows into an Excel (.xlsx) workbook offline.",
            ),
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        for key, fallback in (
            ("settings_to_excel_bullet_tables", "• Detects bordered and aligned tables automatically"),
            ("settings_to_excel_bullet_sheets", "• Exports each page or table to its own worksheet tab"),
            ("settings_to_excel_bullet_offline", "• Processed 100% locally via PyMuPDF + openpyxl"),
        ):
            ttk.Label(
                info_frame,
                text=self.lang_manager.get(key, fallback),
                foreground=CommonElements.FG_SECONDARY,
            ).pack(anchor="w")

    def create_to_powerpoint_settings(self, img_quality_var):
        """Create settings for PDF to PowerPoint (.pptx) conversion."""
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_to_pptx_intro",
                "Convert PDF pages into PowerPoint (.pptx) slides with speaker notes offline.",
            ),
        ).pack(anchor="w", pady=5)

        quality_frame = ttk.Frame(self.settings_container)
        quality_frame.pack(anchor="w", pady=6, fill="x")
        ttk.Label(
            quality_frame,
            text=self.lang_manager.get("settings_to_pptx_quality", "Slide Render Quality:"),
        ).pack(anchor="w")

        for label_text, val in (
            (self.lang_manager.get("settings_to_pptx_low", "Compact (100 DPI)"), "low"),
            (self.lang_manager.get("settings_to_pptx_med", "Balanced (150 DPI - Recommended)"), "medium"),
            (self.lang_manager.get("settings_to_pptx_high", "High Detail (220 DPI)"), "high"),
        ):
            ttk.Radiobutton(
                quality_frame,
                text=label_text,
                variable=img_quality_var,
                value=val,
            ).pack(anchor="w", pady=2)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=4, fill="x")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_pptx_bullet_notes",
                "• Copies selectable page text into PowerPoint Speaker Notes",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")

    def create_word_to_pdf_settings(self):
        """Create settings for Word (.docx) to PDF conversion."""
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_word_to_pdf_intro",
                "Convert Word (.docx) documents into paginated A4 PDF files completely offline.",
            ),
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        for key, fallback in (
            ("settings_word_to_pdf_bullet_layout", "• Preserves headings, bold/italic styles, lists, and tables"),
            ("settings_word_to_pdf_bullet_images", "• Embeds inline DOCX images locally"),
            ("settings_word_to_pdf_bullet_offline", "• Zero external office suite required (100% local)"),
        ):
            ttk.Label(
                info_frame,
                text=self.lang_manager.get(key, fallback),
                foreground=CommonElements.FG_SECONDARY,
            ).pack(anchor="w")

    def create_to_txt_settings(self):
        """Create settings for PDF to TXT conversion"""
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_to_txt_intro",
                "Extract selectable text from a PDF into a plain text file",
            ),
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_txt_bullet_extracts",
                "• Extracts all readable text from PDF",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_txt_bullet_selectable",
                "• Works on PDFs that already contain selectable text",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_txt_bullet_no_ocr",
                "• Does not perform OCR on scanned/image-only PDFs",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_txt_bullet_utf8",
                "• UTF-8 encoded output",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")

    def create_to_ocr_settings(self, ocr_output_format_var):
        """Create settings for OCR-based PDF to TXT conversion."""
        self.ocr_output_format_var = ocr_output_format_var
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_to_ocr_intro",
                "Run OCR on scanned or image-only PDFs and choose how to save the detected text",
            ),
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_ocr_bullet_best",
                "• Best for scanned or image-only PDFs",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_ocr_bullet_language",
                "• Uses the app language when an OCR language pack is available",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_ocr_bullet_output_hint",
                "• TXT is best for quick copy/edit, DOCX is better for sharing",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_ocr_bullet_future_pdf",
                "• Searchable PDF keeps the original pages with an invisible, selectable text layer",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_to_ocr_bullet_requires",
                "• Uses built-in Windows OCR (or Tesseract OCR) locally",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")

        format_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_ocr_output_format", "OCR Output Format"),
            padding="10",
        )
        format_frame.pack(anchor="w", pady=(10, 5), fill="x")
        ttk.Radiobutton(
            format_frame,
            text=self.lang_manager.get("settings_ocr_output_txt", "TXT (Recommended)"),
            variable=self.ocr_output_format_var,
            value="txt",
        ).pack(anchor="w")
        ttk.Radiobutton(
            format_frame,
            text=self.lang_manager.get("settings_ocr_output_docx", "DOCX"),
            variable=self.ocr_output_format_var,
            value="docx",
        ).pack(anchor="w")
        ttk.Radiobutton(
            format_frame,
            text=self.lang_manager.get("settings_ocr_output_pdf", "Searchable PDF"),
            variable=self.ocr_output_format_var,
            value="pdf",
        ).pack(anchor="w")
        ttk.Radiobutton(
            format_frame,
            text=self.lang_manager.get("settings_ocr_output_pdfa", "Searchable PDF/A (Archival)"),
            variable=self.ocr_output_format_var,
            value="pdfa",
        ).pack(anchor="w")

    def _inspect_pdf_summary(self, pdf_path: str, include_stats: bool = False) -> list[str]:
        """Inspect a PDF locally and return human-readable metadata/hidden-info lines."""
        lines: list[str] = []
        if not pdf_path:
            return lines
        try:
            import fitz

            doc = fitz.open(pdf_path)
            try:
                if include_stats:
                    lines.append(f"• Pages: {len(doc)}")
                    lines.append(f"• Encrypted: {'Yes' if doc.is_encrypted else 'No'}")
                meta = doc.metadata or {}
                for k, v in meta.items():
                    if v:
                        lines.append(f"• {k}: {v}")
                if doc.get_xml_metadata():
                    lines.append("• XMP XML Metadata: Present")
                annot_count = sum(len(list(p.annots() or [])) for p in doc)
                if annot_count:
                    lines.append(f"• Annotations / Comments: {annot_count}")
                if include_stats:
                    link_count = sum(len(p.get_links() or []) for p in doc)
                    if link_count:
                        lines.append(f"• Embedded Links: {link_count}")
                    font_names = sorted({f[3] for p in doc for f in (p.get_fonts() or []) if len(f) > 3 and f[3]})
                    if font_names:
                        lines.append(f"• Embedded Fonts ({len(font_names)}): {', '.join(font_names[:6])}")
            finally:
                doc.close()
        except Exception as exc:
            lines.append(f"Could not inspect PDF: {exc}")
        return lines

    def create_extract_info_settings(self):
        """Create settings for PDF information extraction with live preview and optional .txt export."""
        ext_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_extract_title", "Extract Hidden PDF Info"),
            padding="10",
        )
        ext_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            ext_frame,
            text=self.lang_manager.get(
                "settings_extract_preview", "Detected Metadata, Properties & Hidden Data:"
            ),
            font=(CommonElements.FONT, 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        preview_box = tk.Text(
            ext_frame,
            height=8,
            wrap="word",
            font=(CommonElements.FONT, 9),
            bg="#f8fafc",
            fg="#1e293b",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#cbd5e1",
            padx=8,
            pady=6,
        )
        preview_box.pack(fill="x", pady=(0, 8))

        pdf_path = getattr(self.controller, "selected_file", None)
        summary_lines = self._inspect_pdf_summary(pdf_path, include_stats=True)
        if not summary_lines:
            summary_lines.append(
                self.lang_manager.get("settings_sanitize_none", "No embedded metadata or annotations detected.")
            )
        preview_box.insert("1.0", "\n".join(summary_lines))
        preview_box.config(state="disabled")

        def save_as_txt():
            from pathlib import Path
            from tkinter import filedialog, messagebox

            if not pdf_path:
                return
            default_name = f"{Path(pdf_path).stem}_info.txt"
            out_path = filedialog.asksaveasfilename(
                title=self.lang_manager.get("settings_save_txt", "Save Info as .txt"),
                initialfile=default_name,
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if not out_path:
                return
            ok, msg = self.controller.pdf_ops.extract_hidden_info(pdf_path, out_path)
            if ok:
                messagebox.showinfo(self.lang_manager.get("success", "Success"), msg)
            else:
                messagebox.showerror(self.lang_manager.get("error", "Error"), msg)

        ttk.Button(
            ext_frame,
            text=self.lang_manager.get("settings_save_txt", "Save Report as .txt..."),
            command=save_as_txt,
        ).pack(anchor="w")

    def create_output_path_selection(self, is_directory, use_default_output, output_path_var, browse_callback):
        """Create output path selection UI"""
        # If an earlier output_frame exists (from previous settings render), destroy it
        try:
            self.custom_output_frame.destroy()
        except Exception:
            pass

        output_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_output_location", "Output Location"),
            padding="10",
        )
        output_frame.pack(fill="x", pady=(10, 5))

        # Default option
        default_cb = ttk.Checkbutton(
            output_frame,
            text=self.lang_manager.get("settings_use_default_output", "Use default output location"),
            variable=use_default_output,
        )
        default_cb.pack(anchor="w", pady=2)

        # Show active default output folder from Preferences for clarity
        pref_dir = ""
        if self.controller is not None:
            pref_dir = str(getattr(self.controller, "app_settings", {}).get("default_output_dir") or "").strip()
        active_default_txt = (
            pref_dir
            if pref_dir
            else self.lang_manager.get("settings_default_output_same", "Same folder as source file")
        )
        ttk.Label(
            output_frame,
            text=f"↳ {active_default_txt}",
            font=(CommonElements.FONT, 8),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w", padx=(22, 0), pady=(0, 4))

        # Custom path selection
        self.custom_output_frame = ttk.Frame(output_frame)
        self.custom_output_frame.pack(fill="x", pady=5)

        ttk.Label(
            self.custom_output_frame,
            text=self.lang_manager.get("settings_output_path", "Custom path:"),
        ).pack(anchor="w")

        path_frame = ttk.Frame(self.custom_output_frame)
        path_frame.pack(fill="x", pady=2)

        path_label = ttk.Label(
            path_frame,
            text=output_path_var.get() or self.lang_manager.get("settings_no_path_selected", "No path selected"),
            foreground=CommonElements.FG_SECONDARY,
        )
        path_label.pack(side="left", fill="x", expand=True)

        browse_btn = ttk.Button(
            path_frame,
            text=self.lang_manager.get("settings_browse_directory", "Browse...")
            if is_directory
            else self.lang_manager.get("settings_browse_file", "Browse File..."),
            command=browse_callback,
            width=15,
        )
        browse_btn.pack(side="right", padx=(5, 0))

        # Bind variable to update label
        def update_label(*args):
            path_label.config(
                text=output_path_var.get() or self.lang_manager.get("settings_no_path_selected", "No path selected")
            )

        output_path_var.trace("w", update_label)
        self.output_path_var = output_path_var

    def create_encrypt_settings(self, password_var):
        """Create AES-256 PDF encryption settings (Pro/B2B)."""
        enc_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_encrypt_title", "AES-256 Encryption (PRO)"),
            padding="10",
        )
        enc_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            enc_frame,
            text=self.lang_manager.get(
                "settings_encrypt_desc", "Protect this PDF locally with 256-bit AES encryption."
            ),
            font=(CommonElements.FONT, 9),
        ).pack(anchor="w", pady=(0, 8))

        ttk.Label(
            enc_frame,
            text=self.lang_manager.get("settings_encrypt_password", "Password:"),
        ).pack(anchor="w")

        pw_entry = ttk.Entry(enc_frame, textvariable=password_var, show="*", width=36)
        pw_entry.pack(anchor="w", pady=(4, 0), fill="x")

    def create_watermark_settings(self, text_var, opacity_var):
        """Create PDF watermark settings (Pro/B2B)."""
        wm_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_watermark_title", "PDF Watermark (PRO)"),
            padding="10",
        )
        wm_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            wm_frame,
            text=self.lang_manager.get("settings_watermark_text", "Watermark Text:"),
        ).pack(anchor="w")
        ttk.Entry(wm_frame, textvariable=text_var, width=36).pack(anchor="w", pady=(4, 8), fill="x")

        ttk.Label(
            wm_frame,
            text=self.lang_manager.get("settings_watermark_opacity", "Opacity (0.1 - 0.8):"),
        ).pack(anchor="w")
        ttk.Scale(wm_frame, from_=0.1, to=0.8, variable=opacity_var, orient="horizontal").pack(
            fill="x", pady=(4, 0)
        )

    def create_sanitize_settings(self, strip_annotations_var):
        """Create Metadata Wipe / Privacy Sanitizer settings."""
        san_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_sanitize_title", "Metadata Wipe / Privacy Sanitizer"),
            padding="10",
        )
        san_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            san_frame,
            text=self.lang_manager.get(
                "settings_sanitize_desc",
                "Strips author, creator, producer, timestamps, and XMP metadata locally.",
            ),
            font=(CommonElements.FONT, 9),
        ).pack(anchor="w", pady=(0, 8))

        ttk.Checkbutton(
            san_frame,
            text=self.lang_manager.get(
                "settings_sanitize_annots", "Also remove embedded annotations & comments"
            ),
            variable=strip_annotations_var,
        ).pack(anchor="w", pady=(0, 8))

        ttk.Label(
            san_frame,
            text=self.lang_manager.get("settings_sanitize_found", "Detected Metadata & Hidden Data:"),
            font=(CommonElements.FONT, 9, "bold"),
        ).pack(anchor="w", pady=(2, 4))

        found_box = tk.Text(
            san_frame,
            height=7,
            wrap="word",
            font=(CommonElements.FONT, 9),
            bg="#f8fafc",
            fg="#1e293b",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#cbd5e1",
            padx=8,
            pady=6,
        )
        found_box.pack(fill="x")

        pdf_path = getattr(self.controller, "selected_file", None)
        summary_lines = self._inspect_pdf_summary(pdf_path, include_stats=False)

        if not summary_lines:
            summary_lines.append(
                self.lang_manager.get("settings_sanitize_none", "No embedded metadata or annotations detected.")
            )

        found_box.insert("1.0", "\n".join(summary_lines))
        found_box.config(state="disabled")

    def create_decrypt_settings(self, password_var):
        """Create PDF Decrypt (Unlock) settings."""
        dec_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_decrypt_title", "Unlock / Decrypt PDF"),
            padding="10",
        )
        dec_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            dec_frame,
            text=self.lang_manager.get(
                "settings_decrypt_desc", "Enter the document password to save an unlocked copy locally."
            ),
            font=(CommonElements.FONT, 9),
        ).pack(anchor="w", pady=(0, 8))

        ttk.Label(
            dec_frame,
            text=self.lang_manager.get("settings_encrypt_password", "Password:"),
        ).pack(anchor="w")
        ttk.Entry(dec_frame, textvariable=password_var, show="*", width=36).pack(anchor="w", pady=(4, 0), fill="x")

    def create_redact_settings(self, terms_var):
        """Create Permanent Redaction settings (Pro/B2B)."""
        red_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_redact_title", "Permanent Redaction (PRO)"),
            padding="10",
        )
        red_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            red_frame,
            text=self.lang_manager.get(
                "settings_redact_desc",
                "Enter sensitive words, emails, or IDs (comma-separated) to permanently black out and erase:",
            ),
            font=(CommonElements.FONT, 9),
            wraplength=420,
        ).pack(anchor="w", pady=(0, 6))

        ttk.Entry(red_frame, textvariable=terms_var, width=44).pack(anchor="w", pady=(2, 0), fill="x")

    def create_organize_settings(self, page_plan_holder):
        """Create visual Organize Pages (Reorder / Rotate / Delete) thumbnail editor."""
        org_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_organize_title", "Organize Pages (Reorder / Rotate / Delete)"),
            padding="10",
        )
        org_frame.pack(fill="both", expand=True, pady=(0, 10))

        pdf_path = getattr(self.controller, "selected_file", None) if self.controller else None
        total_pages = 0
        thumb_images = {}

        if pdf_path:
            try:
                import fitz
                from PIL import Image, ImageTk

                doc = fitz.open(pdf_path)
                try:
                    total_pages = len(doc)
                    # Render compact thumbnails for up to 36 pages to keep UI instant
                    for idx in range(min(total_pages, 36)):
                        page = doc[idx]
                        rect = page.rect
                        scale = min(68.0 / max(1.0, rect.width), 88.0 / max(1.0, rect.height))
                        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        thumb_images[idx] = ImageTk.PhotoImage(img)
                finally:
                    doc.close()
            except Exception:
                pass

        # Initialize plan: list of [orig_idx, extra_rot]
        items = [[i, 0] for i in range(total_pages)]
        page_plan_holder["plan"] = [(i, 0) for i in range(total_pages)]
        org_frame._thumb_refs = thumb_images  # prevent GC

        top_bar = ttk.Frame(org_frame)
        top_bar.pack(fill="x", pady=(0, 6))
        status_lbl = ttk.Label(top_bar, text="", font=(CommonElements.FONT, 9))
        status_lbl.pack(side="left")

        def _sync_plan():
            page_plan_holder["plan"] = [(it[0], it[1]) for it in items]
            status_lbl.config(
                text=self.lang_manager.get(
                    "settings_organize_count",
                    "Keeping {kept} of {total} page(s) — use ◀ ▶ to reorder, ↻ to rotate, ✕ to remove",
                ).format(kept=len(items), total=total_pages)
            )

        def _reset_all():
            items[:] = [[i, 0] for i in range(total_pages)]
            _render_cards()

        ttk.Button(
            top_bar,
            text=self.lang_manager.get("btn_reset", "Reset"),
            command=_reset_all,
            style="TButton",
        ).pack(side="right")

        # Scrollable canvas for page cards
        list_wrap = ttk.Frame(org_frame)
        list_wrap.pack(fill="both", expand=True)
        canvas = tk.Canvas(
            list_wrap,
            height=210,
            bg=CommonElements.TEXT_BG,
            highlightthickness=1,
            highlightbackground=CommonElements.TAB_BG,
        )
        v_sb = ttk.Scrollbar(list_wrap, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=v_sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        v_sb.pack(side="right", fill="y")

        inner = tk.Frame(canvas, bg=CommonElements.TEXT_BG)
        canvas_win = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(canvas_win, width=e.width))

        def _move(pos, delta):
            new_pos = pos + delta
            if 0 <= new_pos < len(items):
                items[pos], items[new_pos] = items[new_pos], items[pos]
                _render_cards()

        def _rotate(pos):
            items[pos][1] = (items[pos][1] + 90) % 360
            _render_cards()

        def _delete(pos):
            if len(items) <= 1:
                return
            items.pop(pos)
            _render_cards()

        def _render_cards():
            for w in inner.winfo_children():
                w.destroy()
            _sync_plan()

            if not items:
                ttk.Label(inner, text="No PDF pages found.").pack(pady=16)
                return

            cols = 4
            for pos, (orig_idx, rot) in enumerate(items):
                r, c = divmod(pos, cols)
                card = tk.Frame(
                    inner,
                    bg=CommonElements.BG_CARD,
                    highlightthickness=1,
                    highlightbackground=CommonElements.TAB_BG,
                    padx=6,
                    pady=6,
                )
                card.grid(row=r, column=c, padx=5, pady=5, sticky="nsew")
                inner.columnconfigure(c, weight=1)

                thumb = thumb_images.get(orig_idx)
                if thumb is not None:
                    tk.Label(card, image=thumb, bg=CommonElements.BG_CARD).pack(pady=(0, 4))
                else:
                    tk.Label(
                        card,
                        text=f"P{orig_idx + 1}",
                        font=(CommonElements.FONT, 12, "bold"),
                        bg=CommonElements.BG_CARD,
                        fg=CommonElements.FG_TEXT,
                        height=3,
                    ).pack(pady=(0, 4))

                rot_suffix = f" ({rot}°)" if rot else ""
                tk.Label(
                    card,
                    text=f"#{pos + 1} · P{orig_idx + 1}{rot_suffix}",
                    font=(CommonElements.FONT, 8, "bold"),
                    bg=CommonElements.BG_CARD,
                    fg=CommonElements.FG_TEXT,
                ).pack(pady=(0, 4))

                btn_row = tk.Frame(card, bg=CommonElements.BG_CARD)
                btn_row.pack()
                for sym, cmd in (
                    ("◀", lambda p=pos: _move(p, -1)),
                    ("▶", lambda p=pos: _move(p, 1)),
                    ("↻", lambda p=pos: _rotate(p)),
                    ("✕", lambda p=pos: _delete(p)),
                ):
                    tk.Button(
                        btn_row,
                        text=sym,
                        command=cmd,
                        font=(CommonElements.FONT, 8, "bold"),
                        bg=CommonElements.BUTTON_BG,
                        fg=CommonElements.BUTTON_FG,
                        bd=0,
                        padx=5,
                        pady=1,
                        cursor="hand2",
                        relief=tk.FLAT,
                    ).pack(side="left", padx=1)

        _render_cards()

    def create_sign_settings(self, image_path_var, page_spec_var, position_var, width_pct_var, opacity_var):
        """Create Visual PNG Signature / Stamp settings."""
        from tkinter import filedialog

        sign_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_sign_title", "PNG Signature / Image Stamp"),
            padding="10",
        )
        sign_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            sign_frame,
            text=self.lang_manager.get(
                "settings_sign_desc",
                "Stamp a transparent PNG signature or company seal onto your PDF locally.",
            ),
            font=(CommonElements.FONT, 9),
        ).pack(anchor="w", pady=(0, 8))

        # Image file picker row + small preview
        file_row = ttk.Frame(sign_frame)
        file_row.pack(fill="x", pady=(0, 8))

        ttk.Entry(file_row, textvariable=image_path_var, width=32).pack(side="left", fill="x", expand=True, padx=(0, 6))
        preview_lbl = tk.Label(sign_frame, text="", bg=CommonElements.BG_CARD, fg=CommonElements.FG_SECONDARY)

        def _update_stamp_preview(path_str):
            if not path_str:
                preview_lbl.config(image="", text="")
                return
            try:
                from PIL import Image, ImageTk

                im = Image.open(path_str).convert("RGBA")
                im.thumbnail((150, 56))
                photo = ImageTk.PhotoImage(im)
                preview_lbl._photo = photo
                preview_lbl.config(image=photo, text="")
            except Exception:
                preview_lbl.config(image="", text="")

        def _browse_png():
            chosen = filedialog.askopenfilename(
                title=self.lang_manager.get("settings_sign_pick", "Select PNG Signature or Stamp"),
                filetypes=[("PNG & Images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")],
            )
            if chosen:
                image_path_var.set(chosen)
                _update_stamp_preview(chosen)

        ttk.Button(
            file_row,
            text=self.lang_manager.get("btn_browse", "Browse…"),
            command=_browse_png,
            style="TButton",
        ).pack(side="left")
        preview_lbl.pack(anchor="w", pady=(0, 6))
        if image_path_var.get():
            _update_stamp_preview(image_path_var.get())

        # Target page & Position grid
        grid_f = ttk.Frame(sign_frame)
        grid_f.pack(fill="x", pady=(0, 6))

        ttk.Label(
            grid_f, text=self.lang_manager.get("settings_sign_pages", "Target page(s) (last, first, all, or 1,3):")
        ).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=3)
        page_combo = ttk.Combobox(grid_f, textvariable=page_spec_var, values=("last", "first", "all", "1"), width=14)
        page_combo.grid(row=0, column=1, sticky="w", pady=3)

        ttk.Label(grid_f, text=self.lang_manager.get("settings_sign_position", "Position:")).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=3
        )
        pos_combo = ttk.Combobox(
            grid_f,
            textvariable=position_var,
            values=("bottom_right", "bottom_left", "bottom_center", "top_right", "top_left", "center"),
            state="readonly",
            width=14,
        )
        pos_combo.grid(row=1, column=1, sticky="w", pady=3)

        # Size & Opacity sliders
        size_row = ttk.Frame(sign_frame)
        size_row.pack(fill="x", pady=(4, 2))
        ttk.Label(size_row, text=self.lang_manager.get("settings_sign_size", "Size (% of page width):")).pack(
            side="left", padx=(0, 8)
        )
        ttk.Scale(size_row, from_=10, to=55, variable=width_pct_var, orient="horizontal").pack(
            side="left", fill="x", expand=True
        )

        op_row = ttk.Frame(sign_frame)
        op_row.pack(fill="x", pady=(4, 0))
        ttk.Label(op_row, text=self.lang_manager.get("settings_watermark_opacity", "Opacity:")).pack(
            side="left", padx=(0, 8)
        )
        ttk.Scale(op_row, from_=0.25, to=1.0, variable=opacity_var, orient="horizontal").pack(
            side="left", fill="x", expand=True
        )

    def create_page_numbers_settings(self, position_var, format_var, start_num_var, font_size_var, page_spec_var):
        """Create settings UI for stamping page numbers onto PDF pages."""
        frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_page_numbers_title", "Page Numbering Options"),
            padding="10",
        )
        frame.pack(anchor="w", pady=5, fill="x")

        grid_f = ttk.Frame(frame)
        grid_f.pack(fill="x", pady=(0, 6))

        ttk.Label(grid_f, text=self.lang_manager.get("settings_sign_position", "Position:")).grid(
            row=0, column=0, sticky="w", padx=(0, 8), pady=3
        )
        ttk.Combobox(
            grid_f,
            textvariable=position_var,
            values=("bottom_center", "bottom_right", "bottom_left", "top_center", "top_right", "top_left"),
            state="readonly",
            width=16,
        ).grid(row=0, column=1, sticky="w", pady=3)

        ttk.Label(grid_f, text=self.lang_manager.get("settings_page_numbers_format", "Format:")).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=3
        )
        ttk.Combobox(
            grid_f,
            textvariable=format_var,
            values=("1_of_n", "1_slash_n", "numeric"),
            state="readonly",
            width=16,
        ).grid(row=1, column=1, sticky="w", pady=3)

        ttk.Label(grid_f, text=self.lang_manager.get("settings_page_numbers_start", "Start number:")).grid(
            row=2, column=0, sticky="w", padx=(0, 8), pady=3
        )
        ttk.Spinbox(grid_f, from_=1, to=9999, textvariable=start_num_var, width=8).grid(
            row=2, column=1, sticky="w", pady=3
        )

        ttk.Label(grid_f, text=self.lang_manager.get("settings_page_numbers_size", "Font size (pt):")).grid(
            row=3, column=0, sticky="w", padx=(0, 8), pady=3
        )
        ttk.Spinbox(grid_f, from_=6, to=28, textvariable=font_size_var, width=8).grid(
            row=3, column=1, sticky="w", pady=3
        )

        ttk.Label(
            grid_f, text=self.lang_manager.get("settings_pages_spec", "Target pages (all, first, last, or 1-5):")
        ).grid(row=4, column=0, sticky="w", padx=(0, 8), pady=3)
        ttk.Combobox(
            grid_f,
            textvariable=page_spec_var,
            values=("all", "first", "last", "2-999"),
            width=16,
        ).grid(row=4, column=1, sticky="w", pady=3)

    def create_flatten_settings(self, flatten_annots_var, flatten_widgets_var):
        """Create settings UI for flattening annotations and form fields."""
        frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_flatten_title", "Flatten PDF Content"),
            padding="10",
        )
        frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            frame,
            text=self.lang_manager.get(
                "settings_flatten_desc",
                "Convert comments, markup, and interactive form fields into permanent non-editable page graphics.",
            ),
            wraplength=520,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        ttk.Checkbutton(
            frame,
            text=self.lang_manager.get("settings_flatten_annots", "Flatten annotations, stamps & comments"),
            variable=flatten_annots_var,
        ).pack(anchor="w", pady=2)
        ttk.Checkbutton(
            frame,
            text=self.lang_manager.get("settings_flatten_widgets", "Flatten fillable form fields (AcroForms)"),
            variable=flatten_widgets_var,
        ).pack(anchor="w", pady=2)

    def create_crop_settings(self, left_mm_var, top_mm_var, right_mm_var, bottom_mm_var, page_spec_var):
        """Create settings UI for trimming outer margins in millimetres."""
        frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_crop_title", "Crop Margins (mm)"),
            padding="10",
        )
        frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            frame,
            text=self.lang_manager.get(
                "settings_crop_desc",
                "Trim whitespace or scanner borders from selected pages. Values are in millimetres.",
            ),
            wraplength=520,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        grid_f = ttk.Frame(frame)
        grid_f.pack(fill="x")

        labels = [
            (self.lang_manager.get("settings_crop_left", "Left (mm):"), left_mm_var, 0, 0),
            (self.lang_manager.get("settings_crop_top", "Top (mm):"), top_mm_var, 0, 2),
            (self.lang_manager.get("settings_crop_right", "Right (mm):"), right_mm_var, 1, 0),
            (self.lang_manager.get("settings_crop_bottom", "Bottom (mm):"), bottom_mm_var, 1, 2),
        ]
        for lbl, var, r_idx, c_idx in labels:
            ttk.Label(grid_f, text=lbl).grid(row=r_idx, column=c_idx, sticky="w", padx=(0, 6), pady=3)
            ttk.Spinbox(grid_f, from_=0, to=150, increment=1, textvariable=var, width=8).grid(
                row=r_idx, column=c_idx + 1, sticky="w", padx=(0, 16), pady=3
            )

        ttk.Label(
            grid_f, text=self.lang_manager.get("settings_pages_spec", "Target pages (all, first, last, or 1-5):")
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=(0, 8), pady=(6, 2))
        ttk.Combobox(
            grid_f,
            textvariable=page_spec_var,
            values=("all", "first", "last", "1"),
            width=14,
        ).grid(row=2, column=2, columnspan=2, sticky="w", pady=(6, 2))

    def create_pdfa_settings(self, title_var):
        """Create settings UI for PDF/A-2b archival conversion."""
        frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_pdfa_title", "PDF/A-2b Archival Export"),
            padding="10",
        )
        frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            frame,
            text=self.lang_manager.get(
                "settings_pdfa_desc",
                "Flattens annotations/forms, subsets fonts, embeds an sRGB OutputIntent, and writes PDF/A-2b XMP metadata locally.",
            ),
            wraplength=520,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Label(row, text=self.lang_manager.get("settings_pdfa_doc_title", "Document title (optional):")).pack(
            side="left", padx=(0, 8)
        )
        ttk.Entry(row, textvariable=title_var, width=30).pack(side="left", fill="x", expand=True)

    def create_remove_blank_pages_settings(self, sensitivity_var):
        """Create settings UI for removing blank PDF pages."""
        frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_blank_title", "Blank Page Detection"),
            padding="10",
        )
        frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            frame,
            text=self.lang_manager.get(
                "settings_blank_desc",
                "Detects both empty digital pages and blank duplex-scanned sheets locally without modifying non-blank pages.",
            ),
            wraplength=520,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        options = [
            (
                "strict",
                self.lang_manager.get("settings_blank_strict", "Strict (Empty & zero-mark pages only)"),
            ),
            (
                "standard",
                self.lang_manager.get("settings_blank_standard", "Standard (Ignores light scanner dust — Recommended)"),
            ),
            (
                "aggressive",
                self.lang_manager.get("settings_blank_aggressive", "Aggressive (Also removes faint bleed-through / borders)"),
            ),
        ]
        for val, label in options:
            ttk.Radiobutton(
                frame,
                text=label,
                variable=sensitivity_var,
                value=val,
            ).pack(anchor="w", pady=2)
