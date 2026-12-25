"""Bridge proxy for SafePDF OCR (implementation lives in compiled `safepdf_pro.ocr`)."""

from __future__ import annotations

from typing import Tuple

from SafePDF.pro_bridge import PRO_UNAVAILABLE_MSG, load_pro_module

_pro_ocr = load_pro_module("ocr")

if _pro_ocr is not None:
    OCREngineUnavailableError = _pro_ocr.OCREngineUnavailableError
    PDFOCRConverter = _pro_ocr.PDFOCRConverter
else:
    class OCREngineUnavailableError(RuntimeError):
        """Raised when OCR is invoked without the official SafePDF Pro extension module."""

    class PDFOCRConverter:
        """Stub OCR converter when `safepdf_pro` is not installed."""

        def __init__(self, *args, **kwargs):
            self.language_manager = kwargs.get("language_manager")

        def pdf_ocr_to_txt(self, input_path: str, output_path: str, dpi: int = 300) -> Tuple[bool, str]:
            return False, PRO_UNAVAILABLE_MSG

        def pdf_ocr_to_docx(self, input_path: str, output_path: str, dpi: int = 300) -> Tuple[bool, str]:
            return False, PRO_UNAVAILABLE_MSG

        def pdf_ocr_to_pdf(
            self, input_path: str, output_path: str, dpi: int = 300, as_pdfa: bool = False
        ) -> Tuple[bool, str]:
            return False, PRO_UNAVAILABLE_MSG
