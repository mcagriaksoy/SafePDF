"""
PDF OCR conversion module for SafePDF.

Extracts text from scanned/image-based PDFs 100% locally using:
1. Built-in Windows OCR (`Windows.Media.Ocr` via `winrt`) on Windows 10/11 — zero external install.
2. Tesseract OCR (`pytesseract`) on Linux/macOS or as a fallback when installed.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, List, Optional, Tuple

import pypdfium2 as pdfium

from SafePDF.logger.logging_config import get_logger

try:
    import pytesseract
    from pytesseract import TesseractNotFoundError
except ImportError:
    pytesseract = None
    TesseractNotFoundError = RuntimeError

try:
    if sys.platform == "win32":
        from winrt.windows.globalization import Language as WinRTGlobalizationLanguage
        from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
        from winrt.windows.media.ocr import OcrEngine as WinRTOcrEngine
        from winrt.windows.storage.streams import DataWriter as WinRTDataWriter
    else:
        WinRTGlobalizationLanguage = None
        BitmapPixelFormat = None
        SoftwareBitmap = None
        WinRTOcrEngine = None
        WinRTDataWriter = None
except ImportError:
    WinRTGlobalizationLanguage = None
    BitmapPixelFormat = None
    SoftwareBitmap = None
    WinRTOcrEngine = None
    WinRTDataWriter = None


class OCREngineUnavailableError(RuntimeError):
    """Raised when no offline OCR engine is available on the current system."""


class PDFOCRConverter:
    """Class handling OCR-based PDF conversions."""

    OCR_LANG_MAP = {
        "en": "eng",
        "de": "deu+eng",
        "tr": "tur+eng",
    }

    WINRT_LANG_CANDIDATES = {
        "en": ("en-US", "en-GB", "en"),
        "de": ("de-DE", "de-AT", "de-CH", "en-US"),
        "tr": ("tr-TR", "en-US"),
    }

    def __init__(
        self,
        progress_callback=None,
        status_callback=None,
        language_manager=None,
        atomic_write_file=None,
        atomic_write_via_path=None,
    ):
        self.progress_callback = progress_callback
        self.status_callback = status_callback
        self.language_manager = language_manager
        self._atomic_write_file = atomic_write_file
        self._atomic_write_via_path = atomic_write_via_path
        self._cancel_requested = False
        self.logger = get_logger("SafePDF.PDFOCR")
        self._tesseract_checked = False
        self._winrt_engine: Any = None
        self._active_backend: Optional[str] = None

    def update_progress(self, value):
        """Update progress if callback is available."""
        if self.progress_callback:
            self.progress_callback(value)

    def update_status(self, message):
        """Update live status if callback is available."""
        if self.status_callback:
            self.status_callback(message)

    def _lang_text(self, key: str, default: str) -> str:
        """Return a localized string when a language manager is available."""
        if self.language_manager:
            return self.language_manager.get(key, default)
        return default

    def request_cancel(self):
        """Request cancellation of a running operation."""
        self._cancel_requested = True

    def _get_app_lang(self) -> str:
        if not self.language_manager:
            return "en"
        return str(getattr(self.language_manager, "lang", "en") or "en").lower()

    def _get_ocr_langs(self) -> str:
        return self.OCR_LANG_MAP.get(self._get_app_lang(), "eng")

    def _configure_tesseract_binary(self):
        """Use the default Windows Tesseract install if it exists."""
        if pytesseract is None or pytesseract.pytesseract.tesseract_cmd != "tesseract":
            return

        candidate_paths = [
            Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        ]
        for candidate in candidate_paths:
            if candidate.exists():
                pytesseract.pytesseract.tesseract_cmd = str(candidate)
                return

    def _init_winrt_engine(self) -> Tuple[Any, bool]:
        """Try to initialize Windows.Media.Ocr engine. Returns (engine, exact_lang_matched)."""
        if WinRTOcrEngine is None or WinRTGlobalizationLanguage is None:
            return None, False

        app_lang = self._get_app_lang()
        candidates = self.WINRT_LANG_CANDIDATES.get(app_lang, ("en-US", "en-GB", "en"))
        primary_prefix = app_lang.lower()

        for idx, tag in enumerate(candidates):
            try:
                lang_obj = WinRTGlobalizationLanguage(tag)
                if WinRTOcrEngine.is_language_supported(lang_obj):
                    engine = WinRTOcrEngine.try_create_from_language(lang_obj)
                    if engine is not None:
                        exact = tag.lower().startswith(primary_prefix) or idx == 0
                        return engine, exact
            except Exception:
                continue

        try:
            engine = WinRTOcrEngine.try_create_from_user_profile_languages()
            if engine is not None:
                return engine, False
        except Exception:
            pass

        try:
            avail = list(WinRTOcrEngine.available_recognizer_languages or [])
            for lang_obj in avail:
                engine = WinRTOcrEngine.try_create_from_language(lang_obj)
                if engine is not None:
                    return engine, False
        except Exception:
            pass

        return None, False

    def _try_tesseract(self) -> bool:
        """Check whether pytesseract + tesseract binary are usable."""
        if pytesseract is None:
            return False
        self._configure_tesseract_binary()
        if self._tesseract_checked:
            return True
        try:
            pytesseract.get_tesseract_version()
            self._tesseract_checked = True
            return True
        except Exception:
            return False

    def _ensure_ocr_available(self):
        """Select and initialize an available offline OCR engine (Windows OCR or Tesseract)."""
        self.update_status(self._lang_text("ocr_status_loading_model", "Loading OCR model..."))

        winrt_engine, exact_match = self._init_winrt_engine()
        if winrt_engine is not None and (exact_match or not self._try_tesseract()):
            self._winrt_engine = winrt_engine
            self._active_backend = "winrt"
            self.logger.info("Using built-in Windows.Media.Ocr engine")
            self.update_status(self._lang_text("ocr_status_model_ready", "OCR model ready."))
            return

        if self._try_tesseract():
            self._winrt_engine = None
            self._active_backend = "tesseract"
            self.logger.info("Using Tesseract OCR engine")
            self.update_status(self._lang_text("ocr_status_model_ready", "OCR model ready."))
            return

        if winrt_engine is not None:
            self._winrt_engine = winrt_engine
            self._active_backend = "winrt"
            self.logger.info("Using built-in Windows.Media.Ocr engine (fallback language)")
            self.update_status(self._lang_text("ocr_status_model_ready", "OCR model ready."))
            return

        raise OCREngineUnavailableError(
            self._lang_text(
                "op_ocr_engine_missing",
                "No offline OCR engine available. On Linux/macOS install Tesseract OCR; on Windows enable an OS OCR language pack.",
            )
        )

    @staticmethod
    def _prepare_winrt_image(pil_image: Any, max_dim: int) -> Any:
        """Ensure image is RGBA8 and within Windows.Media.Ocr max_image_dimension."""
        img = pil_image.convert("RGBA")
        limit = int(max_dim or 2600)
        longest = max(img.width, img.height)
        if longest > limit > 0:
            scale = limit / float(longest)
            new_w = max(1, int(img.width * scale))
            new_h = max(1, int(img.height * scale))
            img = img.resize((new_w, new_h))
        return img

    def _recognize_with_winrt(self, pil_image: Any) -> str:
        """Run built-in Windows.Media.Ocr on an in-memory PIL image."""
        if (
            self._winrt_engine is None
            or WinRTDataWriter is None
            or SoftwareBitmap is None
            or BitmapPixelFormat is None
        ):
            raise OCREngineUnavailableError("Windows.Media.Ocr engine is not initialized.")

        max_dim = getattr(WinRTOcrEngine, "max_image_dimension", 2600)
        rgba = self._prepare_winrt_image(pil_image, max_dim)

        writer = WinRTDataWriter()
        writer.write_bytes(rgba.tobytes())
        buffer = writer.detach_buffer()

        bitmap = SoftwareBitmap(BitmapPixelFormat.RGBA8, rgba.width, rgba.height)
        bitmap.copy_from_buffer(buffer)

        async def _recognize():
            return await self._winrt_engine.recognize_async(bitmap)

        result = asyncio.run(_recognize())
        lines: List[str] = []
        for line in getattr(result, "lines", None) or []:
            line_text = str(getattr(line, "text", "") or "").strip()
            if line_text:
                lines.append(line_text)
        if lines:
            return "\n".join(lines).strip()
        return str(getattr(result, "text", "") or "").strip()

    def _recognize_page(self, pil_image: Any, ocr_langs: str) -> str:
        """Recognize text from a PIL image using the active OCR backend."""
        if self._active_backend == "winrt":
            return self._recognize_with_winrt(pil_image)
        if pytesseract is None:
            raise OCREngineUnavailableError("pytesseract is not installed.")
        return pytesseract.image_to_string(pil_image, lang=ocr_langs).strip()

    def _extract_page_text_chunks(self, input_path: str, dpi: int = 300):
        """Run OCR on each PDF page and return per-page text chunks."""
        pdf = pdfium.PdfDocument(input_path)
        try:
            total_pages = len(pdf)
            ocr_langs = self._get_ocr_langs()
            self._ensure_ocr_available()
            scale = max(dpi, 72) / 72.0
            text_chunks = []

            for page_num in range(total_pages):
                page_index = page_num + 1
                self.update_status(
                    self._lang_text(
                        "ocr_status_rendering_page",
                        "Rendering page {page} of {total}...",
                    ).format(page=page_index, total=total_pages)
                )
                self.update_progress(int((page_num / total_pages) * 100))
                if self._cancel_requested:
                    return False, self._lang_text("op_word_cancelled", "Operation cancelled")

                page = pdf[page_num]
                pil_image = page.render(scale=scale).to_pil()
                self.update_status(
                    self._lang_text(
                        "ocr_status_recognizing_page",
                        "Recognizing text on page {page} of {total}...",
                    ).format(page=page_index, total=total_pages)
                )
                text = self._recognize_page(pil_image, ocr_langs)
                text_chunks.append((page_index, text))
                self.update_progress(int((page_index / total_pages) * 100))

            return True, text_chunks
        finally:
            pdf.close()

    def _save_text_output(self, text_chunks, output_path: str):
        """Write OCR text output to a TXT file."""
        self.update_status(self._lang_text("ocr_status_saving_txt", "Saving OCR text as TXT..."))
        text_content = (
            "\n".join(f"--- Page {page_num} ---\n{text.strip()}\n" for page_num, text in text_chunks).strip() + "\n"
        )

        def _write_text(tmpf):
            tmpf.write(text_content.encode("utf-8"))

        if self._atomic_write_file:
            self._atomic_write_file(output_path, _write_text)
        else:
            with open(output_path, "wb") as out_file:
                _write_text(out_file)

    def _save_docx_output(self, text_chunks, output_path: str):
        """Write OCR text output to a DOCX file."""
        self.update_status(self._lang_text("ocr_status_saving_docx", "Saving OCR text as DOCX..."))
        try:
            from docx import Document
        except ImportError:
            return False, self._lang_text(
                "op_docx_unavailable",
                "python-docx not installed. Please install with: pip install python-docx",
            )

        doc = Document()
        doc.add_heading("OCR Output", level=1)
        for page_num, text in text_chunks:
            doc.add_heading(f"Page {page_num}", level=2)
            doc.add_paragraph(text if text.strip() else "[No text detected on this page]")

        def _save_docx(tmp_path):
            doc.save(tmp_path)

        if self._atomic_write_via_path:
            self._atomic_write_via_path(output_path, _save_docx)
        else:
            doc.save(output_path)
        return True, None

    def _run_ocr_pipeline(self, input_path: str, output_path: str, output_format: str, dpi: int = 300) -> Tuple[bool, str]:
        """Shared OCR execution pipeline for TXT and DOCX output."""
        if not pdfium:
            return False, self._lang_text("op_pdfium_unavailable", "pypdfium2 not available")

        try:
            success, result = self._extract_page_text_chunks(input_path, dpi=dpi)
            if not success:
                return False, result

            if output_format == "docx":
                ok_save, error = self._save_docx_output(result, output_path)
                if not ok_save:
                    return False, error
                success_msg = self._lang_text("op_word_success", "PDF converted to DOCX document: {output_path}")
            else:
                self._save_text_output(result, output_path)
                success_msg = self._lang_text("op_ocr_success", "OCR text extracted to {output_path}")

            return True, success_msg.format(output_path=output_path)
        except (TesseractNotFoundError, OCREngineUnavailableError) as e:
            return False, str(e) or self._lang_text("op_ocr_engine_missing", "OCR engine not found.")
        except Exception as e:
            self.logger.error("OCR conversion failed", exc_info=True)
            error_msg = self._lang_text("op_ocr_failed", "PDF OCR failed: {error}")
            return False, error_msg.format(error=str(e))

    def pdf_ocr_to_txt(self, input_path: str, output_path: str, dpi: int = 300) -> Tuple[bool, str]:
        """Run OCR on each PDF page and save the extracted text to a TXT file."""
        return self._run_ocr_pipeline(input_path, output_path, output_format="txt", dpi=dpi)

    def pdf_ocr_to_docx(self, input_path: str, output_path: str, dpi: int = 300) -> Tuple[bool, str]:
        """Run OCR on each PDF page and save the extracted text to a DOCX file."""
        return self._run_ocr_pipeline(input_path, output_path, output_format="docx", dpi=dpi)
