"""
SafePDF Controller - Core Logic
by mcagriaksoy - 2026

This module handles the core application logic, state management,
and coordination of PDF operations.
"""

import os
import shutil
from datetime import datetime, timedelta
from os import makedirs
from os import path as os_path
from threading import Thread

from SafePDF.licensing.license_manager import LicenseManager
from SafePDF.logger.logging_config import get_logger
from SafePDF.ops.pdf_operations import PDFOperations
from SafePDF.ops.updates import SafePDFUpdates
from SafePDF.ops.watch_folder import WatchFolderService
from SafePDF.pro_bridge import PRO_UNAVAILABLE_MSG, is_pro_package_installed, load_pro_module


class SafePDFController:
    """Controller class that manages application state and logic"""

    def __init__(self, progress_callback=None, language_manager=None):
        # Application state
        self.selected_files = []
        self.selected_file = None
        self.selected_operation = None
        self.current_tab = 0
        self.operation_settings = {}
        self.app_settings = {}
        self.operation_running = False
        self.output_path = None
        self.output_dir = None
        self.current_output = None

        # Activation state
        self.is_pro_activated = False
        self.activation_key = None
        self.pro_expiry_date = None
        self.license_tier = None
        self.license_org_name = None
        self.license_seats = 1
        self.is_lifetime_license = False
        self.is_b2b_license = False
        self.license_data = None
        # Single-use local Pro trial state (allows trying 1 Pro/Batch operation free)
        self.pro_trial_active = False
        self.pro_trial_used = False
        self.pro_trial_just_consumed = False

        # Module logger (needed for _load_pro_status)
        self.logger = get_logger("SafePDF.Controller")

        # Language manager for localization
        self.language_manager = language_manager

        # License manager for verification (must be initialized BEFORE _load_pro_status)
        if LicenseManager is not None:
            self.license_manager = LicenseManager(logger=self.logger)
        else:
            self.license_manager = None

        # Load saved pro status
        self._load_pro_status()

        # PDF operations handler
        self.pdf_ops = PDFOperations(
            progress_callback=progress_callback,
            language_manager=language_manager,
            status_callback=self._emit_status,
        )

        # Updates handler for GitHub releases and signed keys.
        # Never let update subsystem failures block app startup.
        try:
            self.updates = SafePDFUpdates()
        except Exception as e:
            self.logger.error(f"Failed to initialize update subsystem: {e}", exc_info=True)
            self.updates = None

        self.watch_service = None

        # Callbacks for UI updates
        self.progress_callback = progress_callback
        self.update_ui_callback = None
        self.completion_callback = None
        self.status_callback = None

    def set_ui_callbacks(self, update_ui_callback=None, completion_callback=None, status_callback=None):
        """Set callback functions for UI updates"""
        self.update_ui_callback = update_ui_callback
        self.completion_callback = completion_callback
        self.status_callback = status_callback

    def _emit_status(self, message):
        """Send a live status update to the UI if available."""
        if self.status_callback and message:
            self.status_callback(message)

    IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
    WORD_EXTENSIONS = (".docx", ".doc")

    @classmethod
    def is_operation_compatible(cls, operation: str, files) -> bool:
        """Return True if `operation` supports all currently selected input `files`."""
        if not operation:
            return False
        if operation == "watch_folder" or not files:
            return True
        lowers = [str(f).lower() for f in files]
        if all(p.endswith(cls.IMAGE_EXTENSIONS) for p in lowers):
            return operation == "jpg_to_pdf"
        if all(p.endswith(cls.WORD_EXTENSIONS) for p in lowers):
            return operation == "word_to_pdf"
        if all(p.endswith(".pdf") for p in lowers):
            return operation not in ("jpg_to_pdf", "word_to_pdf")
        return False

    def select_file(self, file_path, allow_type_switch: bool = False):
        """Select and validate file(s) without overwriting existing selection on error."""
        candidate_files = list(file_path) if isinstance(file_path, list) else [file_path]
        candidate_files = [f for f in candidate_files if f]
        if not candidate_files:
            return False, "No file selected."

        # Validate all files first before mutating self.selected_files / self.selected_file
        has_pdf = False
        has_image = False
        has_word = False
        for f in candidate_files:
            if not os_path.exists(f):
                return False, f"File does not exist: {f}"
            lower = str(f).lower()
            is_img = lower.endswith(self.IMAGE_EXTENSIONS)
            is_pdf = lower.endswith(".pdf")
            is_word = lower.endswith(self.WORD_EXTENSIONS)
            if is_img:
                has_image = True
            if is_pdf:
                has_pdf = True
            if is_word:
                has_word = True

            if not (is_pdf or is_img or is_word):
                return False, f"Please select PDF, image, or Word (.doc/.docx) files only. Invalid: {os_path.basename(f)}"

        if sum([has_pdf, has_image, has_word]) > 1:
            return False, "Please select files of one type (PDF, images, or Word), not mixed types."

        if self.selected_operation is not None and not self.is_operation_compatible(
            self.selected_operation, candidate_files
        ):
            if allow_type_switch:
                self.selected_operation = None
            else:
                if self.selected_operation == "jpg_to_pdf":
                    return False, f"Please select image files (JPG/PNG) only. Invalid: {os_path.basename(candidate_files[0])}"
                if self.selected_operation == "word_to_pdf":
                    return False, f"Please select Word (.doc / .docx) files only. Invalid: {os_path.basename(candidate_files[0])}"
                return False, f"Please select PDF files only. Invalid: {os_path.basename(candidate_files[0])}"

        self.selected_files = candidate_files
        self.selected_file = candidate_files[0]
        filenames = [os_path.basename(f) for f in self.selected_files]
        return True, f"Selected: {', '.join(filenames)}"

    def get_pdf_info(self):
        """Get information about the selected PDF file"""
        if not self.selected_file:
            return None

        return self.pdf_ops.get_pdf_info(self.selected_file)

    def select_operation(self, operation):
        """Select a PDF operation"""
        valid_operations = [
            "compress",
            "split",
            "merge",
            "jpg_to_pdf",
            "to_jpg",
            "rotate",
            "repair",
            "to_word",
            "to_excel",
            "to_powerpoint",
            "word_to_pdf",
            "to_txt",
            "to_ocr",
            "extract_info",
            "encrypt",
            "watermark",
            "watch_folder",
            "sanitize",
            "decrypt",
            "redact",
            "organize",
            "sign",
            "page_numbers",
            "flatten",
            "crop",
            "pdfa",
            "remove_blank_pages",
        ]
        if operation in valid_operations:
            self.selected_operation = operation
            return True
        return False

    def set_operation_settings(self, settings_dict):
        """Set operation-specific settings"""
        self.operation_settings.update(settings_dict)

    def can_proceed_to_tab(self, tab_index):
        """Check if the user can proceed to a specific tab (0=Home, 1=File, 2=Operation, 3=Settings)."""
        if tab_index == 2:  # File -> Operation
            if not self.selected_file:
                return False, "Please select a file first!"
        elif tab_index == 3:  # Operation -> Settings
            if not self.selected_operation:
                return False, "Please select an operation first!"
            if not self.selected_file:
                return False, "Please select a file first!"
            if not self.is_operation_compatible(self.selected_operation, self.selected_files):
                return False, "The selected operation does not support this file type."
            if self.selected_operation == "merge" and len(self.selected_files) < 2:
                return False, "Merge requires at least two files. Please select more files."
            if self.is_batch_restricted():
                return False, "Batch processing (multiple files) requires SafePDF Pro or B2B."

        return True, ""

    def is_batch_restricted(self) -> bool:
        """Return True if current file selection is a batch operation blocked in Free mode."""
        if self.is_pro_activated or self.pro_trial_active:
            return False
        count = len(self.selected_files)
        if self.selected_operation == "merge":
            return count > 2
        return count >= 2

    def _resolve_base_output_dir(self, input_file: str, base_dir_override: str = None) -> str:
        """Return the destination folder for an operation output."""
        if base_dir_override:
            makedirs(base_dir_override, exist_ok=True)
            return base_dir_override
        pref_output_dir = str(self.app_settings.get("default_output_dir") or "").strip()
        if pref_output_dir:
            try:
                makedirs(pref_output_dir, exist_ok=True)
                return pref_output_dir
            except Exception:
                pass
        return os_path.dirname(input_file)

    def _default_output_for(self, input_file: str, base_dir_override: str = None, stem_suffix: str = ""):
        """Compute default (output_path, output_dir) for a given input file and active operation."""
        base_dir = self._resolve_base_output_dir(input_file, base_dir_override=base_dir_override)
        file_stem = os_path.splitext(os_path.basename(input_file))[0] + stem_suffix

        if self.selected_operation in [
            "compress",
            "rotate",
            "repair",
            "to_word",
            "to_excel",
            "to_powerpoint",
            "word_to_pdf",
            "to_txt",
            "to_ocr",
            "extract_info",
            "merge",
            "jpg_to_pdf",
            "encrypt",
            "watermark",
            "sanitize",
            "decrypt",
            "redact",
            "organize",
            "sign",
            "page_numbers",
            "flatten",
            "crop",
            "pdfa",
            "remove_blank_pages",
        ]:
            base_name = os_path.join(base_dir, file_stem)
            if self.selected_operation == "to_word":
                return f"{base_name}.docx", None
            elif self.selected_operation == "to_excel":
                return f"{base_name}.xlsx", None
            elif self.selected_operation == "to_powerpoint":
                return f"{base_name}.pptx", None
            elif self.selected_operation == "word_to_pdf":
                return f"{base_name}.pdf", None
            elif self.selected_operation == "to_txt":
                return f"{base_name}.txt", None
            elif self.selected_operation == "to_ocr":
                ocr_format = self.operation_settings.get("ocr_output_format", "txt")
                if ocr_format == "pdfa":
                    return f"{base_name}_ocr_pdfa.pdf", None
                ext_map = {"docx": ".docx", "pdf": ".pdf"}
                extension = ext_map.get(ocr_format, ".txt")
                return f"{base_name}_ocr{extension}", None
            elif self.selected_operation == "extract_info":
                return f"{base_name}_info.txt", None
            elif self.selected_operation == "merge":
                return f"{base_name}_merged.pdf", None
            elif self.selected_operation == "jpg_to_pdf":
                return f"{base_name}.pdf", None
            elif self.selected_operation == "encrypt":
                return f"{base_name}_encrypted.pdf", None
            elif self.selected_operation == "watermark":
                return f"{base_name}_watermarked.pdf", None
            elif self.selected_operation == "sanitize":
                return f"{base_name}_sanitized.pdf", None
            elif self.selected_operation == "decrypt":
                return f"{base_name}_unlocked.pdf", None
            elif self.selected_operation == "redact":
                return f"{base_name}_redacted.pdf", None
            elif self.selected_operation == "organize":
                return f"{base_name}_organized.pdf", None
            elif self.selected_operation == "sign":
                return f"{base_name}_signed.pdf", None
            elif self.selected_operation == "page_numbers":
                return f"{base_name}_numbered.pdf", None
            elif self.selected_operation == "flatten":
                return f"{base_name}_flattened.pdf", None
            elif self.selected_operation == "crop":
                return f"{base_name}_cropped.pdf", None
            elif self.selected_operation == "pdfa":
                return f"{base_name}_pdfa.pdf", None
            elif self.selected_operation == "remove_blank_pages":
                return f"{base_name}_no_blanks.pdf", None
            return f"{base_name}_{self.selected_operation}.pdf", None

        dir_path = os_path.join(base_dir, f"{file_stem}_{self.selected_operation}")
        makedirs(dir_path, exist_ok=True)
        return None, dir_path

    def prepare_output_paths(self, custom_output_path=None, use_default=True):
        """Optimized output path preparation"""
        if not use_default and custom_output_path:
            if self.selected_operation in ["split", "to_jpg"]:
                return None, custom_output_path
            else:
                return custom_output_path, None

        return self._default_output_for(self.selected_file)

    def execute_operation_async(self, output_path=None, output_dir=None):
        """Execute the selected operation asynchronously"""
        if not self.selected_file or not self.selected_operation:
            return False, "Please select a file and operation first!"

        if self.operation_running:
            return False, "Operation is already running!"

        # Start operation in a separate thread
        self.operation_running = True
        thread = Thread(target=self._run_operation_thread, args=(output_path, output_dir), daemon=True)
        thread.start()
        return True, "Operation started"

    def _execute_single_file_operation(self, input_file: str, output_path: str, output_dir: str):
        """Run the active per-file operation on a single `input_file`."""
        op = self.selected_operation
        if op == "compress":
            quality = self.operation_settings.get("quality", "medium")
            grayscale = bool(self.operation_settings.get("grayscale", False))
            preserve_text = bool(self.operation_settings.get("preserve_text", False))
            return self.pdf_ops.compress_pdf(
                input_file,
                output_path,
                quality,
                grayscale=grayscale,
                preserve_text=preserve_text,
            )

        if op == "split":
            method = self.operation_settings.get("method", "pages")
            page_range = self.operation_settings.get("page_range", None)
            return self.pdf_ops.split_pdf(input_file, output_dir, method, page_range)

        if op == "rotate":
            angle = int(self.operation_settings.get("angle", 90))
            return self.pdf_ops.rotate_pdf(input_file, output_path, angle)

        if op == "repair":
            return self.pdf_ops.repair_pdf(input_file, output_path)

        if op == "to_jpg":
            dpi = int(self.operation_settings.get("dpi", 200))
            return self.pdf_ops.pdf_to_jpg(input_file, output_dir, dpi)

        if op == "to_word":
            self._emit_status(
                self.language_manager.get("status_to_word_running", "Converting PDF text to DOCX...")
                if self.language_manager
                else "Converting PDF text to DOCX..."
            )
            return self.pdf_ops.pdf_to_word(input_file, output_path)

        if op == "to_excel":
            self._emit_status(
                self.language_manager.get("status_to_excel_running", "Extracting PDF tables to XLSX...")
                if self.language_manager
                else "Extracting PDF tables to XLSX..."
            )
            return self.pdf_ops.pdf_to_excel(input_file, output_path)

        if op == "to_powerpoint":
            self._emit_status(
                self.language_manager.get("status_to_pptx_running", "Converting PDF pages to PPTX slides...")
                if self.language_manager
                else "Converting PDF pages to PPTX slides..."
            )
            dpi = int(self.operation_settings.get("dpi", 150))
            return self.pdf_ops.pdf_to_powerpoint(input_file, output_path, dpi=dpi)

        if op == "word_to_pdf":
            self._emit_status(
                self.language_manager.get("status_word_to_pdf_running", "Converting Word (.docx) to PDF...")
                if self.language_manager
                else "Converting Word (.docx) to PDF..."
            )
            return self.pdf_ops.word_to_pdf(input_file, output_path)

        if op == "to_txt":
            self._emit_status(
                self.language_manager.get("status_to_txt_running", "Extracting selectable text from PDF...")
                if self.language_manager
                else "Extracting selectable text from PDF..."
            )
            return self.pdf_ops.pdf_to_txt(input_file, output_path)

        if op == "to_ocr":
            self._emit_status(
                self.language_manager.get("status_to_ocr_running", "Preparing OCR engine...")
                if self.language_manager
                else "Preparing OCR engine..."
            )
            ocr_format = self.operation_settings.get("ocr_output_format", "txt")
            if ocr_format == "pdfa":
                return self.pdf_ops.pdf_ocr_to_pdf(input_file, output_path, as_pdfa=True)
            if ocr_format == "pdf":
                return self.pdf_ops.pdf_ocr_to_pdf(input_file, output_path)
            if ocr_format == "docx":
                return self.pdf_ops.pdf_ocr_to_docx(input_file, output_path)
            return self.pdf_ops.pdf_ocr_to_txt(input_file, output_path)

        if op == "extract_info":
            self._emit_status(
                self.language_manager.get(
                    "status_extract_info_running", "Extracting PDF metadata and hidden information..."
                )
                if self.language_manager
                else "Extracting PDF metadata and hidden information..."
            )
            return self.pdf_ops.extract_hidden_info(input_file, output_path)

        if op == "encrypt":
            if not self.is_pro_feature_enabled("encrypt"):
                return False, "AES-256 Encryption requires SafePDF Pro or B2B."
            password = self.operation_settings.get("encrypt_password", "")
            return self.pdf_ops.encrypt_pdf(input_file, output_path, password)

        if op == "watermark":
            if not self.is_pro_feature_enabled("watermark"):
                return False, "PDF Watermark requires SafePDF Pro or B2B."
            wm_text = self.operation_settings.get("watermark_text", "CONFIDENTIAL")
            opacity = float(self.operation_settings.get("watermark_opacity", 0.25))
            return self.pdf_ops.watermark_pdf(input_file, output_path, wm_text, opacity)

        if op == "sanitize":
            strip_annots = bool(self.operation_settings.get("strip_annotations", True))
            return self.pdf_ops.sanitize_metadata(input_file, output_path, strip_annots)

        if op == "decrypt":
            password = self.operation_settings.get("decrypt_password", "")
            return self.pdf_ops.decrypt_pdf(input_file, output_path, password)

        if op == "redact":
            if not self.is_pro_feature_enabled("redact"):
                return False, "Permanent Redaction requires SafePDF Pro or B2B."
            terms = self.operation_settings.get("redact_terms", "")
            regions = self.operation_settings.get("redact_regions") or []
            style = self.operation_settings.get("redact_style", "black")
            fill_color = self.operation_settings.get("redact_color", "#000000")
            redact_label = self.operation_settings.get("redact_label", "")
            sanitize_meta = bool(self.operation_settings.get("redact_sanitize", False))
            return self.pdf_ops.redact_pdf(
                input_file,
                output_path,
                terms,
                regions=regions,
                style=style,
                fill_color=fill_color,
                redact_label=redact_label,
                sanitize_metadata=sanitize_meta,
            )

        if op == "organize":
            page_plan = self.operation_settings.get("organize_page_plan") or []
            return self.pdf_ops.organize_pages(input_file, output_path, page_plan)

        if op == "sign":
            return self.pdf_ops.sign_pdf(
                input_file,
                output_path,
                self.operation_settings.get("sign_image_path", ""),
                page_spec=self.operation_settings.get("sign_page_spec", "last"),
                position=self.operation_settings.get("sign_position", "bottom_right"),
                width_pct=float(self.operation_settings.get("sign_width_pct", 25.0)),
                opacity=float(self.operation_settings.get("sign_opacity", 1.0)),
            )

        if op == "page_numbers":
            return self.pdf_ops.add_page_numbers(
                input_file,
                output_path,
                position=self.operation_settings.get("page_num_position", "bottom_center"),
                format_style=self.operation_settings.get("page_num_format", "1_of_n"),
                start_num=int(self.operation_settings.get("page_num_start", 1) or 1),
                font_size=float(self.operation_settings.get("page_num_size", 10.0) or 10.0),
                page_spec=self.operation_settings.get("page_num_spec", "all"),
            )

        if op == "flatten":
            return self.pdf_ops.flatten_pdf(
                input_file,
                output_path,
                flatten_annots=bool(self.operation_settings.get("flatten_annots", True)),
                flatten_widgets=bool(self.operation_settings.get("flatten_widgets", True)),
            )

        if op == "crop":
            return self.pdf_ops.crop_pdf(
                input_file,
                output_path,
                left_mm=float(self.operation_settings.get("crop_left_mm", 10.0) or 0.0),
                top_mm=float(self.operation_settings.get("crop_top_mm", 10.0) or 0.0),
                right_mm=float(self.operation_settings.get("crop_right_mm", 10.0) or 0.0),
                bottom_mm=float(self.operation_settings.get("crop_bottom_mm", 10.0) or 0.0),
                page_spec=self.operation_settings.get("crop_page_spec", "all"),
            )

        if op == "pdfa":
            return self.pdf_ops.convert_to_pdfa(
                input_file,
                output_path,
                title=str(self.operation_settings.get("pdfa_title", "") or ""),
            )

        if op == "remove_blank_pages":
            return self.pdf_ops.remove_blank_pages(
                input_file,
                output_path,
                sensitivity=str(self.operation_settings.get("blank_sensitivity", "standard") or "standard"),
            )

        return False, f"Unsupported operation: {op}"

    def _run_operation_thread(self, output_path, output_dir):
        """Run the PDF operation (single-file, multi-image, merge, or batch) in a background thread."""
        try:
            success = False
            message = ""
            final_output = output_path or output_dir

            if hasattr(self.pdf_ops, "_cancel_requested"):
                self.pdf_ops._cancel_requested = False

            files = list(self.selected_files or ([self.selected_file] if self.selected_file else []))

            if self.selected_operation == "merge":
                if len(files) < 2:
                    success = False
                    message = "Merge requires at least 2 PDF files to be selected."
                elif len(files) > 2 and not (self.is_pro_activated or self.pro_trial_active):
                    success = False
                    message = "Batch processing (3+ files merge) requires SafePDF Pro or B2B."
                else:
                    if not output_path:
                        output_path, _ = self.prepare_output_paths(custom_output_path=None, use_default=True)
                    try:
                        success, message = self.pdf_ops.merge_pdfs(files, output_path)
                        final_output = output_path if success else None
                    except Exception as e:
                        success = False
                        message = f"Merge failed: {e}"

            elif self.selected_operation == "jpg_to_pdf":
                if len(files) > 1 and not (self.is_pro_activated or self.pro_trial_active):
                    success = False
                    message = "Batch processing (multiple images to PDF) requires SafePDF Pro or B2B."
                else:
                    img_input = files if len(files) > 1 else self.selected_file
                    jpg_page_size = self.operation_settings.get("jpg_page_size", "original")
                    jpg_margin = self.operation_settings.get("jpg_margin", "none")
                    jpg_quality = self.operation_settings.get("jpg_quality", "original")
                    success, message = self.pdf_ops.jpg_to_pdf(
                        img_input,
                        output_path,
                        page_size=jpg_page_size,
                        margin=jpg_margin,
                        quality=jpg_quality,
                    )
                    final_output = output_path if success else None

            elif len(files) > 1:
                if not (self.is_pro_activated or self.pro_trial_active):
                    success = False
                    message = "Batch processing (multiple files) requires SafePDF Pro or B2B."
                else:
                    pro_batch = load_pro_module("batch_pro")
                    if pro_batch is None:
                        success = False
                        message = PRO_UNAVAILABLE_MSG
                    else:
                        batch_dir_override = output_dir or (os_path.dirname(output_path) if output_path else None)
                        success, message, final_output = pro_batch.run_batch_files(
                            files,
                            batch_dir_override=batch_dir_override,
                            default_output_for=self._default_output_for,
                            execute_single=self._execute_single_file_operation,
                            emit_status=self._emit_status,
                            progress_callback=self.progress_callback,
                            is_cancelled=lambda: bool(getattr(self.pdf_ops, "_cancel_requested", False)),
                        )
            else:
                success, message = self._execute_single_file_operation(self.selected_file, output_path, output_dir)
                final_output = (output_path or output_dir) if success else None

            self.current_output = final_output if success else None

            if success and self.pro_trial_active and not self.is_pro_activated:
                used_on_batch = len(files) >= (3 if self.selected_operation == "merge" else 2)
                if used_on_batch or self.selected_operation in ("to_ocr", "encrypt", "watermark", "redact"):
                    self.consume_pro_trial()

            if self.completion_callback:
                self.completion_callback(success, message, self.current_output)

        except Exception as e:
            error_msg = f"Operation failed with error: {str(e)}"
            if self.completion_callback:
                self.completion_callback(False, error_msg, None)
        finally:
            self.operation_running = False

    def cancel_operation(self):
        """Cancel the current operation (if possible)"""
        # Cooperative cancellation: ask pdf_ops to cancel and clear flags
        try:
            if hasattr(self.pdf_ops, "request_cancel"):
                self.pdf_ops.request_cancel()
        except Exception:
            self.logger.debug("Error requesting operation cancellation", exc_info=True)
            pass

        # Wait briefly for operation to observe cancel request
        # Do not block indefinitely; poll a few times
        for _ in range(20):
            if not self.operation_running:
                break
            import time

            time.sleep(0.05)

        # Force-clear running flag as last resort
        self.operation_running = False

    def _apply_verified_license(self, license_data, source_path=None):
        """Populate controller state from verified license payload."""
        expires_at = license_data.get("expires_at") or license_data.get("expires")
        if expires_at is None:
            expiry_date = None
        else:
            try:
                expiry_date = datetime.strptime(expires_at, "%Y-%m-%d")
            except ValueError:
                expiry_date = datetime.now() + timedelta(days=365)

        self.is_pro_activated = True
        self.activation_key = source_path
        self.pro_expiry_date = expiry_date
        self.license_tier = license_data.get("tier")
        self.license_org_name = license_data.get("org_name")
        self.license_seats = license_data.get("seats", 1)
        self.is_lifetime_license = bool(license_data.get("is_lifetime", expiry_date is None))
        self.is_b2b_license = bool(license_data.get("is_b2b", False))
        self.license_data = license_data

    def _reset_license_state(self):
        """Reset all Pro/B2B license state to FREE mode."""
        self.is_pro_activated = False
        self.activation_key = None
        self.pro_expiry_date = None
        self.license_tier = None
        self.license_org_name = None
        self.license_seats = 1
        self.is_lifetime_license = False
        self.is_b2b_license = False
        self.license_data = None

    def activate_pro_features(self, license_file_or_key):
        """Activate Pro/B2B features from a license file path or raw license key string."""
        if self.license_manager is None:
            return False, "Pro licensing module is not available in this build."
        try:
            if not license_file_or_key or not str(license_file_or_key).strip():
                return False, "Please provide a license file or key."

            raw_input = str(license_file_or_key).strip()
            is_file = os_path.isfile(raw_input)

            success, message, license_data = self.license_manager.verify_license(raw_input)
            if not success:
                self.logger.warning(f"License verification failed: {message}")
                return False, f"License verification failed: {message}"

            config_dir = self.license_manager.get_user_config_dir()
            makedirs(config_dir, exist_ok=True)
            dest_license_path = os_path.join(config_dir, "license.key")

            if is_file:
                if os_path.abspath(raw_input) != os_path.abspath(dest_license_path):
                    shutil.copy2(raw_input, dest_license_path)
            else:
                with open(dest_license_path, "w", encoding="utf-8") as f:
                    f.write(raw_input)

            if not os_path.exists(dest_license_path):
                return False, "Failed to save license to config directory."

            self._apply_verified_license(license_data, dest_license_path)
            self.logger.info(
                f"✓ License activated ({self.license_tier}, org={self.license_org_name}): {dest_license_path}"
            )
            return True, "Pro features activated successfully!"

        except Exception as e:
            self.logger.error(f"Error activating pro features: {e}", exc_info=True)
            return False, f"Activation failed: {str(e)}"

    def deactivate_pro_features(self):
        """Deactivate pro features by deleting the user license file."""
        try:
            if self.activation_key and os_path.exists(self.activation_key):
                os.remove(self.activation_key)
                self.logger.info(f"License file deleted: {self.activation_key}")
        except Exception as e:
            self.logger.error(f"Error deleting license file: {e}")

        self._reset_license_state()
        self.logger.info("Pro features deactivated")

    def grant_pro_trial(self) -> bool:
        """Enable a single-run Pro trial if not yet consumed."""
        if self.is_pro_activated or self.pro_trial_used:
            return False
        self.pro_trial_active = True
        self.pro_trial_just_consumed = False
        return True

    def consume_pro_trial(self) -> None:
        """Mark the single-run Pro trial as consumed."""
        self.pro_trial_active = False
        self.pro_trial_used = True
        self.pro_trial_just_consumed = True

    def is_pro_feature_enabled(self, feature_name=None):
        """Check if Pro/B2B features are enabled, optionally for a specific feature."""
        if self.is_pro_activated:
            if feature_name == "b2b_deployment":
                return self.is_b2b_license
            return True
        if self.pro_trial_active and feature_name != "b2b_deployment":
            return True
        return False

    def start_watch_folder(self, folder_path: str, quality: str = "medium"):
        """Start background Watch Folder service (Pro/B2B only)."""
        if not self.is_pro_feature_enabled("watch_folder"):
            return False, "Watch Folder requires SafePDF Pro or B2B."
        if not is_pro_package_installed():
            return False, PRO_UNAVAILABLE_MSG
        self.stop_watch_folder()
        service = WatchFolderService(
            pdf_ops=self.pdf_ops,
            folder_path=folder_path,
            quality=quality,
            status_callback=self._emit_status,
        )
        if not service.start():
            return False, f"Invalid folder path: {folder_path}"
        self.watch_service = service
        return True, f"Watching folder: {folder_path}"

    def stop_watch_folder(self):
        """Stop any running Watch Folder service."""
        if self.watch_service is not None:
            self.watch_service.stop()
            self.watch_service = None

    def check_for_updates(self):
        """Check for available updates from GitHub Releases"""
        if self.app_settings.get("strict_offline"):
            self.logger.info("Update check skipped: Strict Offline Mode is enabled")
            return {"available": False, "error": "strict_offline"}
        if not self.updates:
            return {"available": False, "error": "updates_unavailable"}
        return self.updates.check_for_updates()

    def download_update(self, download_url, signature_url):
        """Download and verify an update"""
        if not self.updates:
            return False, None, "Update subsystem unavailable."
        return self.updates.download_and_verify(download_url, signature_url)

    def get_release_info(self, version=None):
        """Get information about a specific release"""
        if not self.updates:
            return None
        return self.updates.get_release_info(version)

    def apply_settings(self, settings_dict):
        """Apply application settings (merges into existing app_settings)."""
        if isinstance(settings_dict, dict):
            self.app_settings.update(settings_dict)
            if "pro_trial_used" in settings_dict:
                self.pro_trial_used = bool(settings_dict["pro_trial_used"])
        self.logger.debug(f"Applied settings: {settings_dict}")

    def set_app_settings(self, settings_dict):
        """Set application settings (alias for apply_settings)"""
        self.apply_settings(settings_dict)

    def reset_state(self):
        """Reset the application state completely"""
        # Cancel any running operation first
        self.cancel_operation()

        # Reset all state variables
        self.selected_files = []
        self.selected_file = None
        self.selected_operation = None
        self.operation_settings = {}
        self.operation_running = False
        self.current_output = None
        self.current_tab = 0

        # Clear operation settings dictionary completely
        self.operation_settings.clear()

        # Reset PDF operations handler (clears any cached data)
        if hasattr(self.pdf_ops, "_fitz"):
            setattr(self.pdf_ops, "_fitz", None)
        if hasattr(self.pdf_ops, "_imagetk"):
            setattr(self.pdf_ops, "_imagetk", None)

    def get_state_summary(self):
        """Get a summary of the current application state"""
        return {
            "selected_files": self.selected_files,
            "selected_file": self.selected_file,
            "selected_operation": self.selected_operation,
            "current_tab": self.current_tab,
            "operation_running": self.operation_running,
            "has_output": bool(self.current_output),
            "output_location": self.current_output,
        }

    def _load_pro_status(self):
        """Load and verify Pro/B2B license on startup (user dir + system-wide silent activation)."""
        if self.license_manager is None:
            self.logger.info("[STARTUP] Running in FREE mode (no licensing module)")
            self._reset_license_state()
            return
        try:
            search_paths = self.license_manager.get_license_search_paths()
            existing_files = [p for p in search_paths if os_path.isfile(p)]

            if existing_files:
                self.logger.info(f"[STARTUP] Checking {len(existing_files)} license candidate(s)")
                for license_file_path in existing_files:
                    success, message, license_data = self.license_manager.verify_license(license_file_path)
                    if success and license_data:
                        self._apply_verified_license(license_data, license_file_path)
                        self.logger.info(
                            f"[STARTUP] License verified ({self.license_tier}, "
                            f"org={self.license_org_name or 'N/A'}, seats={self.license_seats})"
                        )
                        return
                    else:
                        self.logger.warning(f"[STARTUP] License invalid ({license_file_path}): {message}")
            else:
                self.logger.info("[STARTUP] No license files found in user or system directories")

            self._reset_license_state()

        except Exception as e:
            self.logger.error(f"[STARTUP] Error loading pro status: {e}", exc_info=True)
            self._reset_license_state()

    def get_pro_remaining_days(self):
        """Get remaining days for expiring license, or None for lifetime licenses."""
        if not self.is_pro_activated:
            return 0
        if self.is_lifetime_license or self.pro_expiry_date is None:
            return None
        remaining = self.pro_expiry_date - datetime.now()
        return max(0, remaining.days)
