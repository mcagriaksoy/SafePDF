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

    def create_compress_settings(self, quality_var, update_compression_visual_callback):
        """Create settings for PDF compression"""
        self.quality_var = quality_var

        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get("settings_compression", "Compression Quality:"),
        ).pack(anchor="w", pady=5)

        # Create quality frame with visual feedback
        quality_frame = ttk.Frame(self.settings_container)
        quality_frame.pack(anchor="w", pady=5, fill="x")

        # Left side - radio buttons
        radio_frame = ttk.Frame(quality_frame)
        radio_frame.pack(side="left", fill="y")

        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_low", "Low (Smaller file)"),
            variable=self.quality_var,
            value="low",
            command=update_compression_visual_callback,
        ).pack(anchor="w")
        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_medium", "Medium (Balanced)"),
            variable=self.quality_var,
            value="medium",
            command=update_compression_visual_callback,
        ).pack(anchor="w")
        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_high", "High (Better quality)"),
            variable=self.quality_var,
            value="high",
            command=update_compression_visual_callback,
        ).pack(anchor="w")
        ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_very_high", "Very High (Best quality)"),
            variable=self.quality_var,
            value="very_high",
            command=update_compression_visual_callback,
        ).pack(anchor="w")

        # Pro feature: Ultra quality
        self.ultra_radio = ttk.Radiobutton(
            radio_frame,
            text=self.lang_manager.get("settings_ultra", "Ultra (Pro - Maximum quality)"),
            variable=self.quality_var,
            value="ultra",
            command=update_compression_visual_callback,
        )
        self.ultra_radio.pack(anchor="w")
        # Enable/disable based on pro status
        self.ultra_radio.config(state="normal" if self.controller.is_pro_activated else "disabled")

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

    def create_jpg_to_pdf_settings(self):
        """Create settings for JPG to PDF conversion"""
        ttk.Label(
            self.settings_container,
            text=self.lang_manager.get(
                "settings_jpg_to_pdf_intro",
                "Convert a JPG/JPEG image into a single-page PDF document",
            ),
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_jpg_to_pdf_bullet_single",
                "• Creates one PDF page from the selected image",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_jpg_to_pdf_bullet_quality",
                "• Keeps the original image appearance as closely as possible",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text=self.lang_manager.get(
                "settings_jpg_to_pdf_bullet_output",
                "• Saves as a standard PDF file",
            ),
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")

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

        # Define custom style for smaller buttons
        style = ttk.Style()
        style.configure(
            "Small.TButton",
            font=(CommonElements.FONT, 9),
            padding=4,
        )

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

        # Show selected files frame
        files_frame = ttk.LabelFrame(
            self.settings_container,
            text=self.lang_manager.get("settings_files_to_merge", "Files to Merge (in order)"),
            padding="10",
        )
        files_frame.pack(fill="both", expand=True, pady=(8, 6))

        # Main layout frame inside files_frame: left is listbox, right is control buttons
        layout_frame = ttk.Frame(files_frame)
        layout_frame.pack(fill="both", expand=True)

        # Listbox container (with scrollbars)
        list_container = ttk.Frame(layout_frame)
        list_container.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Create Listbox
        self.merge_listbox = tk.Listbox(
            list_container,
            bg=CommonElements.ENTRY_BG,
            fg=CommonElements.TEXT_FG,
            selectbackground=CommonElements.RED_COLOR,
            selectforeground="#ffffff",
            font=(CommonElements.FONT, 10),
            height=6,
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self.merge_listbox.pack(side="left", fill="both", expand=True)

        # Scrollbar for Listbox
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.merge_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.merge_listbox.config(yscrollcommand=scrollbar.set)

        # Control buttons frame
        btn_frame = ttk.Frame(layout_frame)
        btn_frame.pack(side="right", fill="y")

        # Localized button labels
        up_text = self.lang_manager.get("merge_move_up", "▲ Move Up")
        down_text = self.lang_manager.get("merge_move_down", "▼ Move Down")
        add_text = self.lang_manager.get("merge_add_file", "➕ Add File")
        remove_text = self.lang_manager.get("merge_remove", "❌ Remove")

        # Function to update Listbox and Controller
        def update_listbox_from_controller():
            self.merge_listbox.delete(0, tk.END)
            for f in self.controller.selected_files:
                self.merge_listbox.insert(tk.END, f)

        # Initial populate
        update_listbox_from_controller()

        def move_up():
            selected_indices = self.merge_listbox.curselection()
            if not selected_indices:
                return
            index = selected_indices[0]
            if index == 0:
                return
            # Swap in controller list
            files = list(self.controller.selected_files)
            files[index], files[index - 1] = files[index - 1], files[index]
            self.controller.selected_files = files
            self.controller.selected_file = files[0] if files else None
            update_listbox_from_controller()
            self.merge_listbox.select_set(index - 1)
            self.merge_listbox.see(index - 1)
            if on_files_changed:
                on_files_changed()

        def move_down():
            selected_indices = self.merge_listbox.curselection()
            if not selected_indices:
                return
            index = selected_indices[0]
            if index == self.merge_listbox.size() - 1:
                return
            # Swap in controller list
            files = list(self.controller.selected_files)
            files[index], files[index + 1] = files[index + 1], files[index]
            self.controller.selected_files = files
            self.controller.selected_file = files[0] if files else None
            update_listbox_from_controller()
            self.merge_listbox.select_set(index + 1)
            self.merge_listbox.see(index + 1)
            if on_files_changed:
                on_files_changed()

        def add_file():
            from tkinter import filedialog
            file_paths = filedialog.askopenfilenames(
                title=self.lang_manager.get("select_merge_files", "Select PDF Files to Merge"),
                filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            )
            if file_paths:
                files = list(self.controller.selected_files)
                for f in file_paths:
                    if f not in files:
                        files.append(f)
                self.controller.selected_files = files
                self.controller.selected_file = files[0] if files else None
                update_listbox_from_controller()
                # Select the last added item
                self.merge_listbox.select_set(tk.END)
                self.merge_listbox.see(tk.END)
                if on_files_changed:
                    on_files_changed()

        def remove_file():
            selected_indices = self.merge_listbox.curselection()
            if not selected_indices:
                return
            index = selected_indices[0]
            files = list(self.controller.selected_files)
            if 0 <= index < len(files):
                del files[index]
                self.controller.selected_files = files
                self.controller.selected_file = files[0] if files else None
                update_listbox_from_controller()
                # Select the next or previous item
                new_len = len(files)
                if new_len > 0:
                    new_idx = min(index, new_len - 1)
                    self.merge_listbox.select_set(new_idx)
                if on_files_changed:
                    on_files_changed()

        # Pack control buttons
        ttk.Button(btn_frame, text=up_text, style="Small.TButton", width=15, command=move_up).pack(pady=2, fill="x")
        ttk.Button(btn_frame, text=down_text, style="Small.TButton", width=15, command=move_down).pack(pady=2, fill="x")
        ttk.Button(btn_frame, text=add_text, style="Small.TButton", width=15, command=add_file).pack(pady=2, fill="x")
        ttk.Button(btn_frame, text=remove_text, style="Small.TButton", width=15, command=remove_file).pack(pady=2, fill="x")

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
                "• Searchable OCR PDF can be added later as a separate export option",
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

    def create_extract_info_settings(self):
        """Create settings for PDF information extraction"""
        ttk.Label(
            self.settings_container,
            text="Extract hidden information and metadata from PDF",
        ).pack(anchor="w", pady=5)

        info_frame = ttk.Frame(self.settings_container)
        info_frame.pack(anchor="w", pady=5, fill="x")

        ttk.Label(
            info_frame,
            text="• Extracts PDF metadata (title, author, etc.)",
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text="• Includes file properties and creation info",
            foreground=CommonElements.FG_SECONDARY,
        ).pack(anchor="w")
        ttk.Label(
            info_frame,
            text="• Saves detailed information to text file",
            foreground=CommonElements.FG_SECONDARY,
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
