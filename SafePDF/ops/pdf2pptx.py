"""
PDF to PowerPoint (.pptx) Conversion Module for SafePDF
Renders PDF pages cleanly into PowerPoint slides with speaker notes offline via PyMuPDF + python-pptx.
"""

from __future__ import annotations

import io
import os
from typing import Tuple

from SafePDF.logger.logging_config import get_logger


class PDFToPowerPointConverter:
    """Convert PDF documents into PowerPoint (.pptx) presentations offline."""

    def __init__(self, progress_callback=None, language_manager=None, atomic_write_via_path=None):
        self.progress_callback = progress_callback
        self.language_manager = language_manager
        self._atomic_write_via_path = atomic_write_via_path
        self._cancel_requested = False
        self.logger = get_logger("SafePDF.PDF2PPTX")

    def update_progress(self, value: int):
        if self.progress_callback:
            self.progress_callback(value)

    def request_cancel(self):
        self._cancel_requested = True

    def pdf_to_powerpoint(self, input_path: str, output_path: str, dpi: int = 150) -> Tuple[bool, str]:
        """Render every page of `input_path` PDF as a crisp PowerPoint slide with extracted notes."""
        if not input_path or not os.path.isfile(input_path):
            msg = (
                self.language_manager.get("op_input_file_not_exist", "Input file does not exist")
                if self.language_manager
                else "Input file does not exist"
            )
            return False, msg

        try:
            import pymupdf
            from pptx import Presentation
            from pptx.util import Inches
        except ImportError as exc:
            return False, f"Missing dependency for PDF to PowerPoint conversion: {exc}"

        doc = None
        try:
            doc = pymupdf.open(input_path)
            if len(doc) == 0:
                return False, "Input PDF has no pages."

            first_rect = doc[0].rect
            aspect = (first_rect.height / first_rect.width) if first_rect.width > 0 else (9.0 / 16.0)
            slide_w_in = 13.333 if first_rect.width >= first_rect.height else 10.0
            slide_h_in = max(4.0, min(50.0, slide_w_in * aspect))

            prs = Presentation()
            prs.slide_width = Inches(slide_w_in)
            prs.slide_height = Inches(slide_h_in)
            blank_layout = prs.slide_layouts[6]

            total_pages = len(doc)
            render_dpi = max(72, min(300, int(dpi or 150)))

            for idx in range(total_pages):
                if self._cancel_requested:
                    msg = (
                        self.language_manager.get("op_cancelled", "Operation cancelled by user")
                        if self.language_manager
                        else "Operation cancelled by user"
                    )
                    return False, msg

                page = doc[idx]
                pix = page.get_pixmap(dpi=render_dpi, alpha=False)
                png_bytes = pix.tobytes("png")
                img_stream = io.BytesIO(png_bytes)

                slide = prs.slides.add_slide(blank_layout)
                page_w = max(1.0, float(page.rect.width))
                page_h = max(1.0, float(page.rect.height))
                scale = min(slide_w_in / page_w, slide_h_in / page_h)
                pic_w_in = page_w * scale
                pic_h_in = page_h * scale
                left_in = (slide_w_in - pic_w_in) / 2.0
                top_in = (slide_h_in - pic_h_in) / 2.0

                slide.shapes.add_picture(
                    img_stream,
                    Inches(left_in),
                    Inches(top_in),
                    width=Inches(pic_w_in),
                    height=Inches(pic_h_in),
                )

                page_text = (page.get_text("text") or "").strip()
                if page_text:
                    try:
                        notes_frame = slide.notes_slide.notes_text_frame
                        notes_frame.text = page_text
                    except Exception:
                        pass

                self.update_progress(int(((idx + 1) / total_pages) * 90))

            if self._atomic_write_via_path is not None:
                self._atomic_write_via_path(output_path, lambda tmp: prs.save(tmp))
            else:
                parent = os.path.dirname(output_path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                prs.save(output_path)

            self.update_progress(100)
            msg = (
                self.language_manager.get(
                    "op_pptx_success",
                    "PDF converted to PowerPoint ({pages} slide(s)) at {output_path}",
                )
                if self.language_manager
                else "PDF converted to PowerPoint ({pages} slide(s)) at {output_path}"
            )
            return True, msg.format(pages=total_pages, output_path=output_path)
        except Exception as exc:
            self.logger.error(f"PDF to PowerPoint conversion failed: {exc}", exc_info=True)
            msg = (
                self.language_manager.get("op_pptx_failed", "PDF to PowerPoint conversion failed: {error}")
                if self.language_manager
                else "PDF to PowerPoint conversion failed: {error}"
            )
            return False, msg.format(error=str(exc))
        finally:
            if doc is not None:
                try:
                    doc.close()
                except Exception:
                    pass
