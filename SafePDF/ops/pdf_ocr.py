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
from SafePDF.ops.pdfa import apply_pdfa_2b, find_unicode_font_path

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

    @staticmethod
    def _find_unicode_font_path() -> Optional[str]:
        """Return a cross-platform Unicode TTF path for invisible PDF OCR text layers."""
        return find_unicode_font_path()

    @staticmethod
    def _fallback_line_boxes(text: str) -> List[Tuple[str, float, float, float, float]]:
        """Build evenly spaced normalized line boxes when word coordinates are absent."""
        lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
        if not lines:
            return []
        step = min(0.035, 0.85 / max(1, len(lines)))
        return [(ln, 0.05, 0.05 + idx * step, 0.90, step * 0.8) for idx, ln in enumerate(lines)]

    def _recognize_with_winrt(self, pil_image: Any, include_layout: bool = False):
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
        boxes: List[Tuple[str, float, float, float, float]] = []
        img_w = max(1, rgba.width)
        img_h = max(1, rgba.height)

        for line in getattr(result, "lines", None) or []:
            line_text = str(getattr(line, "text", "") or "").strip()
            if line_text:
                lines.append(line_text)
            if include_layout:
                for word in getattr(line, "words", None) or []:
                    w_text = str(getattr(word, "text", "") or "").strip()
                    rect = getattr(word, "bounding_rect", None)
                    if w_text and rect is not None:
                        rw = float(getattr(rect, "width", 0) or 0)
                        rh = float(getattr(rect, "height", 0) or 0)
                        if rw > 0 and rh > 0:
                            rx = float(getattr(rect, "x", 0) or 0)
                            ry = float(getattr(rect, "y", 0) or 0)
                            boxes.append((w_text, rx / img_w, ry / img_h, rw / img_w, rh / img_h))

        full_text = "\n".join(lines).strip() if lines else str(getattr(result, "text", "") or "").strip()
        if include_layout and not boxes and full_text:
            boxes = self._fallback_line_boxes(full_text)
        return (full_text, boxes) if include_layout else full_text

    def _recognize_with_tesseract_layout(
        self, pil_image: Any, ocr_langs: str
    ) -> Tuple[str, List[Tuple[str, float, float, float, float]]]:
        """Run Tesseract OCR and extract normalized word bounding boxes."""
        if pytesseract is None:
            raise OCREngineUnavailableError("pytesseract is not installed.")

        output_cls = getattr(pytesseract, "Output", None)
        dict_type = getattr(output_cls, "DICT", None)
        boxes: List[Tuple[str, float, float, float, float]] = []
        full_text = ""

        if dict_type is not None:
            try:
                data = pytesseract.image_to_data(pil_image, lang=ocr_langs, output_type=dict_type)
            except Exception:
                data = None
            if isinstance(data, dict) and isinstance(data.get("text"), list):
                img_w = max(1, pil_image.width)
                img_h = max(1, pil_image.height)
                texts = data.get("text") or []
                lefts = data.get("left") or []
                tops = data.get("top") or []
                widths = data.get("width") or []
                heights = data.get("height") or []
                confs = data.get("conf") or []
                line_words: List[str] = []

                for idx, raw_word in enumerate(texts):
                    word = str(raw_word or "").strip()
                    if not word:
                        continue
                    try:
                        conf_val = float(confs[idx]) if idx < len(confs) else 0.0
                    except (TypeError, ValueError):
                        conf_val = 0.0
                    if conf_val < 0:
                        continue
                    w_px = float(widths[idx]) if idx < len(widths) else 0.0
                    h_px = float(heights[idx]) if idx < len(heights) else 0.0
                    if w_px <= 0 or h_px <= 0:
                        continue
                    x_px = float(lefts[idx]) if idx < len(lefts) else 0.0
                    y_px = float(tops[idx]) if idx < len(tops) else 0.0
                    boxes.append((word, x_px / img_w, y_px / img_h, w_px / img_w, h_px / img_h))
                    line_words.append(word)
                full_text = " ".join(line_words).strip()

        if not full_text:
            full_text = pytesseract.image_to_string(pil_image, lang=ocr_langs).strip()
        if not boxes and full_text:
            boxes = self._fallback_line_boxes(full_text)
        return full_text, boxes

    def _recognize_page(self, pil_image: Any, ocr_langs: str, include_layout: bool = False):
        """Recognize text (and optional normalized layout boxes) from a PIL image."""
        if self._active_backend == "winrt":
            return self._recognize_with_winrt(pil_image, include_layout=include_layout)
        if pytesseract is None:
            raise OCREngineUnavailableError("pytesseract is not installed.")
        if include_layout:
            return self._recognize_with_tesseract_layout(pil_image, ocr_langs)
        return pytesseract.image_to_string(pil_image, lang=ocr_langs).strip()

    def _extract_page_text_chunks(self, input_path: str, dpi: int = 300, include_layout: bool = False):
        """Run OCR on each PDF page and return per-page text (and optional word boxes)."""
        pdf = pdfium.PdfDocument(input_path)
        try:
            total_pages = len(pdf)
            ocr_langs = self._get_ocr_langs()
            self._ensure_ocr_available()
            scale = max(dpi, 72) / 72.0
            chunks = []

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

                page = None
                pil_image = None
                try:
                    page = pdf[page_num]
                    pil_image = page.render(scale=scale).to_pil()
                    self.update_status(
                        self._lang_text(
                            "ocr_status_recognizing_page",
                            "Recognizing text on page {page} of {total}...",
                        ).format(page=page_index, total=total_pages)
                    )
                    recognized = self._recognize_page(pil_image, ocr_langs, include_layout=include_layout)
                finally:
                    if pil_image is not None:
                        try:
                            pil_image.close()
                        except Exception:
                            pass
                    if page is not None:
                        try:
                            page.close()
                        except Exception:
                            pass
                if include_layout:
                    _text, boxes = recognized
                    chunks.append((page_index, boxes))
                else:
                    chunks.append((page_index, recognized))
                self.update_progress(int((page_index / total_pages) * 100))

            return True, chunks
        finally:
            pdf.close()

    def _save_searchable_pdf_output(
        self, input_path: str, page_layouts, output_path: str, as_pdfa: bool = False
    ):
        """Embed invisible searchable OCR text layer onto each page of a copy of input_path."""
        self.update_status(self._lang_text("ocr_status_saving_pdf", "Saving searchable OCR PDF..."))
        try:
            import pymupdf
        except ImportError:
            return False, self._lang_text("op_pymupdf_unavailable", "PyMuPDF not available")

        font_path = self._find_unicode_font_path()
        doc = pymupdf.open(input_path)
        try:
            for page_num, boxes in page_layouts:
                if not boxes or page_num < 1 or page_num > len(doc):
                    continue
                page = doc[page_num - 1]
                rect = page.rect
                if font_path:
                    page.insert_font(fontname="safepdf_ocr", fontfile=font_path)
                    fontname = "safepdf_ocr"
                else:
                    fontname = "helv"

                for word_text, xn, yn, _wn, hn in boxes:
                    if not word_text:
                        continue
                    box_h = max(4.0, hn * rect.height)
                    fontsize = max(4.0, min(72.0, box_h * 0.85))
                    px = max(0.0, min(rect.width - 2.0, xn * rect.width))
                    py = max(fontsize, min(rect.height - 1.0, (yn + hn * 0.85) * rect.height))
                    page.insert_text(
                        pymupdf.Point(px, py),
                        word_text,
                        fontname=fontname,
                        fontsize=fontsize,
                        render_mode=3,
                        overlay=True,
                    )

            if as_pdfa:
                apply_pdfa_2b(doc, source_path=input_path)

            def _save_pdf(tmp_path):
                doc.save(tmp_path, garbage=3, deflate=True)

            if self._atomic_write_via_path:
                self._atomic_write_via_path(output_path, _save_pdf)
            else:
                doc.save(output_path, garbage=3, deflate=True)
        finally:
            doc.close()
        return True, None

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

    def _run_ocr_pipeline(
        self,
        input_path: str,
        output_path: str,
        output_format: str,
        dpi: int = 300,
        as_pdfa: bool = False,
    ) -> Tuple[bool, str]:
        """Shared OCR execution pipeline for TXT, DOCX, Searchable PDF, and Searchable PDF/A output."""
        if not pdfium:
            return False, self._lang_text("op_pdfium_unavailable", "pypdfium2 not available")

        try:
            include_layout = output_format in ("pdf", "pdfa")
            success, result = self._extract_page_text_chunks(input_path, dpi=dpi, include_layout=include_layout)
            if not success:
                return False, result

            if output_format in ("pdf", "pdfa"):
                pdfa_enabled = as_pdfa or output_format == "pdfa"
                ok_save, error = self._save_searchable_pdf_output(
                    input_path, result, output_path, as_pdfa=pdfa_enabled
                )
                if not ok_save:
                    return False, error
                if pdfa_enabled:
                    success_msg = self._lang_text(
                        "op_ocr_pdfa_success", "Searchable OCR PDF/A saved to {output_path}"
                    )
                else:
                    success_msg = self._lang_text("op_ocr_pdf_success", "Searchable OCR PDF saved to {output_path}")
            elif output_format == "docx":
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

    def pdf_ocr_to_pdf(
        self, input_path: str, output_path: str, dpi: int = 300, as_pdfa: bool = False
    ) -> Tuple[bool, str]:
        """Run OCR on each PDF page and embed an invisible searchable text layer into a PDF."""
        fmt = "pdfa" if as_pdfa else "pdf"
        return self._run_ocr_pipeline(input_path, output_path, output_format=fmt, dpi=dpi, as_pdfa=as_pdfa)
