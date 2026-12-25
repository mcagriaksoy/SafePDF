"""
PDF Operations Backend for SafePDF
Implements various PDF manipulation operations using PyPDF2/pypdf and Pillow
"""

import os
from os import path as os_path
from tempfile import mkstemp as tmp_mkstemp
from typing import List, Tuple, Union

from SafePDF.logger.logging_config import get_logger
from SafePDF.pro_bridge import PRO_UNAVAILABLE_MSG, load_pro_module


def _get_pypdf2():
    """Lazily import PyPDF2 classes only when a PyPDF2-backed method runs."""
    try:
        from PyPDF2 import PdfReader, PdfWriter
        from PyPDF2.errors import PdfReadError

        return PdfReader, PdfWriter, PdfReadError
    except ImportError:
        return None, None, Exception


def _get_pil_image():
    """Lazily import PIL.Image only when image conversion runs."""
    try:
        from PIL import Image

        return Image
    except ImportError:
        return None


class PDFOperations:
    """Class containing all PDF manipulation operations"""

    def __init__(self, progress_callback=None, language_manager=None, status_callback=None):
        """
        Initialize PDF operations handler

        Args:
            progress_callback: Function to call for progress updates (0-100)
            language_manager: Language manager for localization
        """
        self.progress_callback = progress_callback
        self._language_manager = language_manager
        self.status_callback = status_callback
        # Cancellation flag that can be set by controller/UI
        self._cancel_requested = False

        # Module logger
        self.logger = get_logger("SafePDF.PDFOps")

        # Converters are instantiated lazily on first operation call to keep app startup fast.
        self._compressor = None
        self._jpeg_converter = None
        self._word_converter = None
        self._excel_converter = None
        self._pptx_converter = None
        self._word2pdf_converter = None
        self.ocr_converter = None
        self._splitter = None
        self._merger = None
        self._rotator = None

    @property
    def language_manager(self):
        return self._language_manager

    @language_manager.setter
    def language_manager(self, value):
        self._language_manager = value
        for converter in (
            self._compressor,
            self._jpeg_converter,
            self._word_converter,
            self._excel_converter,
            self._pptx_converter,
            self._word2pdf_converter,
            self.ocr_converter,
            self._splitter,
            self._merger,
            self._rotator,
        ):
            if converter is not None:
                converter.language_manager = value

    @property
    def compressor(self):
        if self._compressor is None:
            from SafePDF.ops.pdf_compress import PDFCompressor

            self._compressor = PDFCompressor(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_file=self._atomic_write_file,
                validate_pdf=self.validate_pdf,
            )
        return self._compressor

    @property
    def jpeg_converter(self):
        if self._jpeg_converter is None:
            from SafePDF.ops.pdf2jpeg import PDFToJPEGConverter

            self._jpeg_converter = PDFToJPEGConverter(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
            )
        return self._jpeg_converter

    @property
    def word_converter(self):
        if self._word_converter is None:
            from SafePDF.ops.pdf2docx import PDFToWordConverter

            self._word_converter = PDFToWordConverter(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_via_path=self._atomic_write_via_path,
            )
        return self._word_converter

    @property
    def splitter(self):
        if self._splitter is None:
            from SafePDF.ops.pdf_split import PDFSplitter

            self._splitter = PDFSplitter(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_file=self._atomic_write_file,
            )
        return self._splitter

    @property
    def merger(self):
        if self._merger is None:
            from SafePDF.ops.pdf_merge import PDFMerger

            self._merger = PDFMerger(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_file=self._atomic_write_file,
            )
        return self._merger

    @property
    def rotator(self):
        if self._rotator is None:
            from SafePDF.ops.pdf_rotate import PDFRotator

            self._rotator = PDFRotator(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_file=self._atomic_write_file,
            )
        return self._rotator

    @property
    def excel_converter(self):
        if self._excel_converter is None:
            from SafePDF.ops.pdf2excel import PDFToExcelConverter

            self._excel_converter = PDFToExcelConverter(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_via_path=self._atomic_write_via_path,
            )
        return self._excel_converter

    @property
    def pptx_converter(self):
        if self._pptx_converter is None:
            from SafePDF.ops.pdf2pptx import PDFToPowerPointConverter

            self._pptx_converter = PDFToPowerPointConverter(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_via_path=self._atomic_write_via_path,
            )
        return self._pptx_converter

    @property
    def word2pdf_converter(self):
        if self._word2pdf_converter is None:
            from SafePDF.ops.word2pdf import WordToPDFConverter

            self._word2pdf_converter = WordToPDFConverter(
                progress_callback=self.update_progress,
                language_manager=self.language_manager,
                atomic_write_via_path=self._atomic_write_via_path,
            )
        return self._word2pdf_converter

    def _ensure_parent_dir(self, file_path: str):
        """
        Ensure the parent directory for `file_path` exists. If `file_path`
        does not contain a directory component, do nothing.
        """
        try:
            parent = os_path.dirname(file_path) if file_path else ""
            if parent:
                os.makedirs(parent, exist_ok=True)
        except Exception:
            # Creation failure should be handled by the caller when opening/writing files.
            self.logger.error(f"Failed to create parent directory for {file_path}", exc_info=True)
            pass

    def _atomic_write_file(self, final_path: str, write_func):
        """
        Atomically write to `final_path` using a temp file in the same directory.
        `write_func` is called with an open file object (binary mode) to write content.
        Uses os.replace for atomic move and ensures cleanup on errors.
        """
        parent = os_path.dirname(final_path) or os.getcwd()
        self._ensure_parent_dir(final_path)

        fd = None
        tmp_path = None
        try:
            # Create secure temp file in same directory as target
            fd, tmp_path = tmp_mkstemp(
                prefix=".safepdf_tmp_", suffix=os_path.splitext(final_path)[1] or ".tmp", dir=parent
            )

            # Write content via callback
            with os.fdopen(fd, "wb") as tmpf:
                fd = None  # fdopen takes ownership
                write_func(tmpf)
                tmpf.flush()
                try:
                    os.fsync(tmpf.fileno())
                except (OSError, AttributeError):
                    pass

            # Atomic replace
            os.replace(tmp_path, final_path)
            tmp_path = None  # Successfully moved

        except Exception:
            self.logger.error(f"Error during atomic write to {final_path}", exc_info=True)
            raise
        finally:
            # Cleanup on error
            if fd is not None:
                try:
                    os.close(fd)
                except Exception:
                    self.logger.error("Error closing file descriptor", exc_info=True)
                    pass
            if tmp_path and os_path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    self.logger.error("Error removing temporary file", exc_info=True)
                    pass

    def _atomic_write_via_path(self, final_path: str, write_path_func):
        """
        Atomically write to `final_path` by providing a temp path to write_path_func.
        `write_path_func` is called with a temp file path (string) to write to.
        Uses os.replace for atomic move and ensures cleanup on errors.
        """
        parent = os_path.dirname(final_path) or os.getcwd()
        self._ensure_parent_dir(final_path)

        fd = None
        tmp_path = None
        try:
            # Create secure temp file in same directory
            fd, tmp_path = tmp_mkstemp(
                prefix=".safepdf_tmp_", suffix=os_path.splitext(final_path)[1] or ".tmp", dir=parent
            )
            os.close(fd)
            fd = None

            # Let caller write to temp path
            write_path_func(tmp_path)

            # Atomic replace
            os.replace(tmp_path, final_path)
            tmp_path = None  # Successfully moved

        except Exception:
            raise
        finally:
            # Cleanup on error
            if fd is not None:
                try:
                    os.close(fd)
                except Exception:
                    pass
            if tmp_path and os_path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    def update_progress(self, value):
        """Update progress if callback is available"""
        if self.progress_callback:
            self.progress_callback(value)

    def update_status(self, message):
        """Forward live status updates if callback is available."""
        if self.status_callback and message:
            self.status_callback(message)

    def _get_ocr_converter(self):
        """Create the OCR converter only when an OCR operation is actually used."""
        if self.ocr_converter is None:
            from SafePDF.ops.pdf_ocr import PDFOCRConverter

            self.ocr_converter = PDFOCRConverter(
                progress_callback=self.update_progress,
                status_callback=self.update_status,
                language_manager=self.language_manager,
                atomic_write_file=self._atomic_write_file,
                atomic_write_via_path=self._atomic_write_via_path,
            )
        return self.ocr_converter

    def request_cancel(self):
        """Request cancellation of a running operation."""
        self._cancel_requested = True
        for conv in (
            self._word_converter,
            self._excel_converter,
            self._pptx_converter,
            self._word2pdf_converter,
            self.ocr_converter,
        ):
            if conv is not None:
                try:
                    conv.request_cancel()
                except Exception:
                    pass

    def validate_pdf(self, file_path: str) -> bool:
        """
        Validate if file is a valid PDF

        Args:
            file_path: Path to PDF file

        Returns:
            True if valid PDF, False otherwise
        """
        PdfReader, _, PdfReadError = _get_pypdf2()
        try:
            if not PdfReader:
                return False

            with open(file_path, "rb") as file:
                reader = PdfReader(file)
                # Try to access pages to ensure it's readable
                len(reader.pages)
            return True
        except (PdfReadError, Exception):
            return False

    def compress_pdf(
        self,
        input_path: str,
        output_path: str,
        quality: str = "medium",
        grayscale: bool = False,
        preserve_text: bool = False,
    ) -> Tuple[bool, str]:
        """
        Compress PDF file (delegates to PDFCompressor)

        Args:
            input_path: Input PDF file path
            output_path: Output PDF file path
            quality: Compression quality ("low", "medium", "high", "very_high", "ultra")
            grayscale: Convert embedded/rendered images to grayscale
            preserve_text: Keep selectable text by skipping rasterization

        Returns:
            Tuple of (success, message)
        """
        # Sync cancellation flag
        self.compressor._cancel_requested = self._cancel_requested
        return self.compressor.compress_pdf(
            input_path,
            output_path,
            quality,
            grayscale=grayscale,
            preserve_text=preserve_text,
        )

    def split_pdf(
        self, input_path: str, output_dir: str, method: str = "pages", page_range: str = None
    ) -> Tuple[bool, str]:
        """
        Split PDF into multiple files (delegates to PDFSplitter)

        Args:
            input_path: Input PDF file path
            output_dir: Directory to save split files
            method: Split method ("pages" for each page, "range" for specific range)
            page_range: Page range if method is "range" (e.g., "1-5,7,10-12")

        Returns:
            Tuple of (success, message)
        """
        # Sync cancellation flag
        self.splitter._cancel_requested = self._cancel_requested
        return self.splitter.split_pdf(input_path, output_dir, method, page_range)

    def merge_pdfs(self, input_paths: List[str], output_path: str) -> Tuple[bool, str]:
        """
        Merge multiple PDF files (delegates to PDFMerger)

        Args:
            input_paths: List of input PDF file paths
            output_path: Output merged PDF file path

        Returns:
            Tuple of (success, message)
        """
        # Sync cancellation flag
        self.merger._cancel_requested = self._cancel_requested
        return self.merger.merge_pdfs(input_paths, output_path)

    def pdf_to_jpg(self, input_path: str, output_dir: str, dpi: int = 200) -> Tuple[bool, str]:
        """
        Convert PDF pages to JPG images (delegates to PDFToJPEGConverter)

        Args:
            input_path: Input PDF file path
            output_dir: Directory to save JPG files
            dpi: Resolution for images (scale factor)

        Returns:
            Tuple of (success, message)
        """
        # Sync cancellation flag
        self.jpeg_converter._cancel_requested = self._cancel_requested
        return self.jpeg_converter.pdf_to_jpg(input_path, output_dir, dpi)

    def jpg_to_pdf(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        page_size: str = "original",
        margin: str = "none",
        quality: str = "original",
    ) -> Tuple[bool, str]:
        """
        Convert one or multiple images (JPG/JPEG/PNG/WEBP/BMP) into a single PDF offline.

        Args:
            input_path: Single input image path or ordered list of image paths
            output_path: Output PDF file path
            page_size: "original", "auto_a4", "a4_portrait", or "a4_landscape"
            margin: "none" (0pt), "small" (18pt), or "standard" (36pt)
            quality: "original", "high", "medium", or "low"

        Returns:
            Tuple of (success, message)
        """
        out_doc = None
        try:
            import io

            import pymupdf
            from PIL import ImageOps

            Image = _get_pil_image()
            if not Image:
                return False, self.language_manager.get(
                    "op_pil_unavailable", "PIL/Pillow not available"
                ) if self.language_manager else "PIL/Pillow not available"

            paths = [input_path] if isinstance(input_path, (str, os.PathLike)) else list(input_path or [])
            paths = [str(p) for p in paths if p]
            if not paths:
                return False, self.language_manager.get(
                    "op_input_file_not_exist", "Input file does not exist"
                ) if self.language_manager else "Input file does not exist"

            for img_p in paths:
                if not os_path.exists(img_p):
                    return False, self.language_manager.get(
                        "op_input_file_not_exist", "Input file does not exist"
                    ) if self.language_manager else "Input file does not exist"

            quality_map = {
                "low": {"max_px": 1200, "jpeg_quality": 52},
                "medium": {"max_px": 1800, "jpeg_quality": 74},
                "high": {"max_px": 2400, "jpeg_quality": 88},
                "original": None,
            }
            margin_map = {"none": 0.0, "small": 18.0, "standard": 36.0}
            q_cfg = quality_map.get(str(quality or "original").lower(), None)
            margin_pt = margin_map.get(str(margin or "none").lower(), 0.0)
            size_mode = str(page_size or "original").lower()

            self.update_progress(15)
            self._ensure_parent_dir(output_path)

            out_doc = pymupdf.open()
            total = len(paths)
            a4_w, a4_h = 595.0, 842.0

            for idx, img_p in enumerate(paths):
                if self._cancel_requested:
                    return False, self.language_manager.get(
                        "op_cancelled", "Operation cancelled by user"
                    ) if self.language_manager else "Operation cancelled by user"

                with Image.open(img_p) as raw_image:
                    transposed = ImageOps.exif_transpose(raw_image)
                    work_img = transposed
                    try:
                        # PDF export requires RGB without alpha transparency; flatten onto white.
                        if work_img.mode in ("RGBA", "LA") or (
                            work_img.mode == "P" and "transparency" in work_img.info
                        ):
                            rgba = work_img.convert("RGBA")
                            flat = Image.new("RGB", rgba.size, (255, 255, 255))
                            flat.paste(rgba, mask=rgba.getchannel("A"))
                            rgba.close()
                            if work_img is not raw_image:
                                work_img.close()
                            work_img = flat
                        elif work_img.mode not in ("RGB", "L"):
                            conv = work_img.convert("RGB")
                            if work_img is not raw_image:
                                work_img.close()
                            work_img = conv

                        if q_cfg is not None:
                            w, h = work_img.size
                            if max(w, h) > q_cfg["max_px"]:
                                scale = q_cfg["max_px"] / float(max(w, h))
                                new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                                resized = work_img.resize(new_size, Image.LANCZOS)
                                if work_img is not raw_image:
                                    work_img.close()
                                work_img = resized

                        img_w, img_h = work_img.size
                        buf = io.BytesIO()
                        if q_cfg is not None:
                            work_img.save(
                                buf,
                                format="JPEG",
                                quality=q_cfg["jpeg_quality"],
                                optimize=True,
                                progressive=True,
                            )
                        else:
                            work_img.save(buf, format="PNG")
                        img_bytes = buf.getvalue()
                    finally:
                        if work_img is not raw_image:
                            try:
                                work_img.close()
                            except Exception:
                                pass

                if size_mode == "original":
                    page_w = max(72.0, (img_w * 72.0 / 100.0) + 2.0 * margin_pt)
                    page_h = max(72.0, (img_h * 72.0 / 100.0) + 2.0 * margin_pt)
                else:
                    use_landscape = (size_mode == "a4_landscape") or (
                        size_mode == "auto_a4" and img_w > img_h
                    )
                    page_w, page_h = (a4_h, a4_w) if use_landscape else (a4_w, a4_h)

                page = out_doc.new_page(width=page_w, height=page_h)
                avail_w = max(10.0, page_w - 2.0 * margin_pt)
                avail_h = max(10.0, page_h - 2.0 * margin_pt)
                fit_scale = min(avail_w / max(1, img_w), avail_h / max(1, img_h))
                draw_w = img_w * fit_scale
                draw_h = img_h * fit_scale
                x0 = (page_w - draw_w) / 2.0
                y0 = (page_h - draw_h) / 2.0
                page.insert_image(pymupdf.Rect(x0, y0, x0 + draw_w, y0 + draw_h), stream=img_bytes)

                self.update_progress(15 + int(70 * (idx + 1) / total))

            self._atomic_write_via_path(
                output_path,
                lambda tmp_p: out_doc.save(tmp_p, garbage=3, deflate=True),
            )
            self.update_progress(100)

            if len(paths) > 1:
                success_msg = f"Combined {len(paths)} images into PDF successfully"
            else:
                success_msg = (
                    self.language_manager.get("op_jpg_to_pdf_success", "Image converted to PDF successfully")
                    if self.language_manager
                    else "Image converted to PDF successfully"
                )
            return True, success_msg
        except Exception as e:
            error_msg = (
                self.language_manager.get("op_jpg_to_pdf_failed", "JPG to PDF conversion failed: {error}")
                if self.language_manager
                else "JPG to PDF conversion failed: {error}"
            )
            return False, error_msg.format(error=str(e))
        finally:
            if out_doc is not None:
                try:
                    out_doc.close()
                except Exception:
                    pass

    def rotate_pdf(self, input_path: str, output_path: str, angle: int = 90) -> Tuple[bool, str]:
        """
        Rotate PDF pages (delegates to PDFRotator)

        Args:
            input_path: Input PDF file path
            output_path: Output PDF file path
            angle: Rotation angle (90, 180, 270)

        Returns:
            Tuple of (success, message)
        """
        # Sync cancellation flag
        self.rotator._cancel_requested = self._cancel_requested
        return self.rotator.rotate_pdf(input_path, output_path, angle)

    def repair_pdf(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """
        Attempt to repair a corrupted PDF

        Args:
            input_path: Input PDF file path
            output_path: Output repaired PDF file path

        Returns:
            Tuple of (success, message)
        """
        try:
            PdfReader, PdfWriter, _ = _get_pypdf2()
            if not PdfReader or not PdfWriter:
                return False, self.language_manager.get(
                    "op_pypdf_unavailable", "PyPDF2/pypdf not available"
                ) if self.language_manager else "PyPDF2/pypdf not available"

            self.update_progress(10)

            with open(input_path, "rb") as input_file:
                reader = PdfReader(input_file, strict=False)  # Less strict parsing
                writer = PdfWriter()

                self.update_progress(30)

                pages_recovered = 0
                total_pages = len(reader.pages) if hasattr(reader, "pages") else 0

                try:
                    for i, page in enumerate(reader.pages):
                        if self._cancel_requested:
                            return False, self.language_manager.get(
                                "op_cancelled", "Operation cancelled by user"
                            ) if self.language_manager else "Operation cancelled by user"
                        try:
                            writer.add_page(page)
                            pages_recovered += 1
                            if total_pages > 0:
                                self.update_progress(30 + (60 * i // total_pages))
                        except Exception:
                            # Skip corrupted pages
                            continue

                except Exception:
                    pass  # Continue with whatever pages we could recover

                if pages_recovered > 0:

                    def _write_repaired(tmpf):
                        writer.write(tmpf)

                    self._atomic_write_file(output_path, _write_repaired)
                    self.update_progress(100)
                    success_msg = (
                        self.language_manager.get(
                            "op_repair_success", "PDF repaired. Recovered {pages_recovered} pages"
                        )
                        if self.language_manager
                        else "PDF repaired. Recovered {pages_recovered} pages"
                    )
                    return True, success_msg.format(pages_recovered=pages_recovered)
                else:
                    return False, self.language_manager.get(
                        "op_repair_no_pages", "Could not recover any pages from the PDF"
                    ) if self.language_manager else "Could not recover any pages from the PDF"

        except Exception as e:
            error_msg = (
                self.language_manager.get("op_repair_failed", "Repair failed: {error}")
                if self.language_manager
                else "Repair failed: {error}"
            )
            return False, error_msg.format(error=str(e))

    def get_pdf_info(self, file_path: str) -> dict:
        """
        Get basic information about a PDF file

        Args:
            file_path: Path to PDF file

        Returns:
            Dictionary with PDF information
        """
        try:
            PdfReader, _, _ = _get_pypdf2()
            if not PdfReader:
                return {"error": "PyPDF2/pypdf not available"}

            with open(file_path, "rb") as file:
                reader = PdfReader(file)

                info = {
                    "pages": len(reader.pages),
                    "file_size": os_path.getsize(file_path),
                    "file_name": os_path.basename(file_path),
                }

                if reader.metadata:
                    info.update(
                        {
                            "title": reader.metadata.get("/Title", "Unknown"),
                            "author": reader.metadata.get("/Author", "Unknown"),
                            "creator": reader.metadata.get("/Creator", "Unknown"),
                            "producer": reader.metadata.get("/Producer", "Unknown"),
                        }
                    )

                return info

        except Exception as e:
            return {"error": str(e)}

    def pdf_to_txt(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """
        Extract text from PDF and save to TXT file

        Args:
            input_path: Path to input PDF file
            output_path: Path to output TXT file

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            PdfReader, _, _ = _get_pypdf2()
            if not PdfReader:
                return False, self.language_manager.get(
                    "op_pypdf_unavailable", "PyPDF2/pypdf not available"
                ) if self.language_manager else "PyPDF2/pypdf not available"

            with open(input_path, "rb") as file:
                reader = PdfReader(file)
                text_content = ""

                total_pages = len(reader.pages)
                for i, page in enumerate(reader.pages):
                    self.update_progress(int((i + 1) / total_pages * 100))
                    if self._cancel_requested:
                        return False, self.language_manager.get(
                            "op_word_cancelled", "Operation cancelled"
                        ) if self.language_manager else "Operation cancelled"

                    text_content += (page.extract_text() or "") + "\n\n"

            def _write_text(tmpf):
                tmpf.write(text_content.encode("utf-8"))

            self._atomic_write_file(output_path, _write_text)
            success_msg = (
                self.language_manager.get("op_text_success", "Text extracted to {output_path}")
                if self.language_manager
                else "Text extracted to {output_path}"
            )
            return True, success_msg.format(output_path=output_path)

        except Exception as e:
            error_msg = (
                self.language_manager.get("op_text_failed", "Text extraction failed: {error}")
                if self.language_manager
                else "Text extraction failed: {error}"
            )
            return False, error_msg.format(error=str(e))

    def pdf_ocr_to_txt(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Extract text from image-based PDFs using OCR."""
        return self._get_ocr_converter().pdf_ocr_to_txt(input_path, output_path)

    def pdf_ocr_to_docx(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Extract text from image-based PDFs using OCR and save as DOCX."""
        return self._get_ocr_converter().pdf_ocr_to_docx(input_path, output_path)

    def pdf_ocr_to_pdf(self, input_path: str, output_path: str, as_pdfa: bool = False) -> Tuple[bool, str]:
        """Run OCR on image-based PDFs and embed an invisible searchable text layer."""
        return self._get_ocr_converter().pdf_ocr_to_pdf(input_path, output_path, as_pdfa=as_pdfa)

    def extract_hidden_info(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """
        Extract hidden information and metadata from PDF

        Args:
            input_path: Path to input PDF file
            output_path: Path to output TXT file with extracted info

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            PdfReader, _, _ = _get_pypdf2()
            if not PdfReader:
                return False, self.language_manager.get(
                    "op_pypdf_unavailable", "PyPDF2/pypdf not available"
                ) if self.language_manager else "PyPDF2/pypdf not available"

            info = self.get_pdf_info(input_path)
            if "error" in info:
                return False, info["error"]

            # Extract additional hidden information
            hidden_info = []
            hidden_info.append("=== PDF METADATA ===")
            hidden_info.append(f"Title: {info.get('title', 'N/A')}")
            hidden_info.append(f"Author: {info.get('author', 'N/A')}")
            hidden_info.append(f"Creator: {info.get('creator', 'N/A')}")
            hidden_info.append(f"Producer: {info.get('producer', 'N/A')}")
            hidden_info.append(f"Pages: {info.get('pages', 'N/A')}")
            hidden_info.append(f"File Size: {info.get('file_size', 'N/A')} bytes")

            # Try to extract more detailed info
            try:
                with open(input_path, "rb") as file:
                    reader = PdfReader(file)
                    if reader.trailer and "/Info" in reader.trailer:
                        info_dict = reader.trailer["/Info"]
                        hidden_info.append("\n=== ADDITIONAL INFO DICTIONARY ===")
                        for key, value in info_dict.items():
                            hidden_info.append(f"{key}: {value}")
            except Exception as e:
                hidden_info.append(f"\nError extracting additional info: {str(e)}")

            hidden_info.append("\n=== END OF EXTRACTED INFORMATION ===")
            hidden_info.append("These details are extracted by SafePDF.")

            # Write to output file atomically
            def _write_info(tmpf):
                tmpf.write("\n".join(hidden_info).encode("utf-8"))

            self._atomic_write_file(output_path, _write_info)
            success_msg = (
                self.language_manager.get("op_hidden_success", "Hidden information extracted to {output_path}")
                if self.language_manager
                else "Hidden information extracted to {output_path}"
            )
            return True, success_msg.format(output_path=output_path)

        except Exception as e:
            error_msg = (
                self.language_manager.get("op_hidden_failed", "Hidden info extraction failed: {error}")
                if self.language_manager
                else "Hidden info extraction failed: {error}"
            )
            return False, error_msg.format(error=str(e))

    def pdf_to_word(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """
        Convert PDF to Word document (delegates to PDFToWordConverter)

        Args:
            input_path: Path to input PDF file
            output_path: Path to output DOCX file

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Sync cancellation flag
        self.word_converter._cancel_requested = self._cancel_requested
        return self.word_converter.pdf_to_word(input_path, output_path)

    def pdf_to_excel(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Convert PDF tables/text to Excel (.xlsx) offline."""
        self.excel_converter._cancel_requested = self._cancel_requested
        return self.excel_converter.pdf_to_excel(input_path, output_path)

    def pdf_to_powerpoint(self, input_path: str, output_path: str, dpi: int = 150) -> Tuple[bool, str]:
        """Convert PDF pages to PowerPoint (.pptx) offline."""
        self.pptx_converter._cancel_requested = self._cancel_requested
        return self.pptx_converter.pdf_to_powerpoint(input_path, output_path, dpi=dpi)

    def word_to_pdf(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Convert a Word (.docx) document to PDF offline."""
        self.word2pdf_converter._cancel_requested = self._cancel_requested
        return self.word2pdf_converter.word_to_pdf(input_path, output_path)

    def encrypt_pdf(self, input_path: str, output_path: str, password: str) -> Tuple[bool, str]:
        """Encrypt a PDF file with AES-256 password protection (Pro/B2B)."""
        pro_sec = load_pro_module("security")
        if pro_sec is None:
            return False, PRO_UNAVAILABLE_MSG
        return pro_sec.encrypt_pdf(
            input_path,
            output_path,
            password,
            progress_callback=self.update_progress,
            atomic_write_via_path=self._atomic_write_via_path,
        )

    def watermark_pdf(
        self, input_path: str, output_path: str, text: str = "CONFIDENTIAL", opacity: float = 0.25
    ) -> Tuple[bool, str]:
        """Add a text watermark across all pages of a PDF (Pro/B2B)."""
        pro_sec = load_pro_module("security")
        if pro_sec is None:
            return False, PRO_UNAVAILABLE_MSG
        return pro_sec.watermark_pdf(
            input_path,
            output_path,
            text=text,
            opacity=opacity,
            progress_callback=self.update_progress,
            atomic_write_via_path=self._atomic_write_via_path,
        )

    def sanitize_metadata(
        self, input_path: str, output_path: str, strip_annotations: bool = True
    ) -> Tuple[bool, str]:
        """Strip standard metadata, XMP XML metadata, and optionally annotations/comments."""
        try:
            import fitz

            self.update_progress(15)
            doc = fitz.open(input_path)
            try:
                doc.set_metadata({})
                try:
                    doc.del_xml_metadata()
                except Exception:
                    pass

                if strip_annotations:
                    total = max(1, len(doc))
                    for idx, page in enumerate(doc):
                        annots = list(page.annots() or [])
                        for annot in annots:
                            page.delete_annot(annot)
                        self.update_progress(20 + int(70 * (idx + 1) / total))

                def _write_clean(tmp_path):
                    doc.save(tmp_path, garbage=4, deflate=True)

                self._atomic_write_via_path(output_path, _write_clean)
            finally:
                doc.close()
            self.update_progress(100)
            return True, f"Metadata sanitized: {output_path}"
        except Exception as e:
            return False, f"Metadata sanitization failed: {e}"

    def decrypt_pdf(self, input_path: str, output_path: str, password: str) -> Tuple[bool, str]:
        """Remove password protection from a PDF when the valid password is provided."""
        try:
            import fitz

            self.update_progress(15)
            doc = fitz.open(input_path)
            try:
                if doc.needs_pass:
                    if not password or not doc.authenticate(password):
                        return False, "Incorrect password for encrypted PDF."

                def _write_unlocked(tmp_path):
                    doc.save(tmp_path, encryption=fitz.PDF_ENCRYPT_NONE)

                self._atomic_write_via_path(output_path, _write_unlocked)
            finally:
                doc.close()
            self.update_progress(100)
            return True, f"PDF unlocked: {output_path}"
        except Exception as e:
            return False, f"PDF decryption failed: {e}"

    def scan_sensitive_data(self, input_path: str):
        """Scan a PDF locally for PII/sensitive patterns (IBAN, Card, Email, Phone, ID, IPv4)."""
        pro_sec = load_pro_module("security")
        if pro_sec is None:
            return False, PRO_UNAVAILABLE_MSG, []
        return pro_sec.scan_sensitive_data(input_path)

    def redact_pdf(
        self,
        input_path: str,
        output_path: str,
        terms_text: str,
        regions=None,
        style: str = "black",
        fill_color: str = "#000000",
        redact_label: str = "",
        sanitize_metadata: bool = False,
    ) -> Tuple[bool, str]:
        """Permanently redact matching sensitive text and/or visual regions across pages (Pro/B2B)."""
        pro_sec = load_pro_module("security")
        if pro_sec is None:
            return False, PRO_UNAVAILABLE_MSG
        return pro_sec.redact_pdf(
            input_path,
            output_path,
            terms_text,
            regions=regions,
            style=style,
            fill_color=fill_color,
            redact_label=redact_label,
            sanitize_metadata=sanitize_metadata,
            progress_callback=self.update_progress,
            atomic_write_via_path=self._atomic_write_via_path,
        )

    def organize_pages(self, input_path: str, output_path: str, page_plan) -> Tuple[bool, str]:
        """Reorder, rotate, and/or delete PDF pages according to page_plan.

        `page_plan` is a list of `(zero_based_page_index, extra_rotation_deg)` tuples.
        """
        if not page_plan:
            return False, "Please keep at least one page before saving."
        try:
            import fitz

            self.update_progress(10)
            src = fitz.open(input_path)
            out = fitz.open()
            try:
                total = max(1, len(page_plan))
                src_len = len(src)
                for i, entry in enumerate(page_plan):
                    if isinstance(entry, (tuple, list)):
                        page_idx, extra_rot = int(entry[0]), int(entry[1])
                    else:
                        page_idx, extra_rot = int(entry), 0
                    if not (0 <= page_idx < src_len):
                        continue
                    out.insert_pdf(src, from_page=page_idx, to_page=page_idx)
                    if extra_rot % 360 != 0:
                        new_page = out[-1]
                        new_page.set_rotation((new_page.rotation + extra_rot) % 360)
                    self.update_progress(10 + int(80 * (i + 1) / total))

                if len(out) == 0:
                    return False, "No valid pages selected to save."

                def _write_organized(tmp_path):
                    out.save(tmp_path, garbage=4, deflate=True)

                self._atomic_write_via_path(output_path, _write_organized)
                kept = len(out)
            finally:
                out.close()
                src.close()
            self.update_progress(100)
            return True, f"Saved organized PDF ({kept} page(s)): {output_path}"
        except Exception as e:
            return False, f"Page organization failed: {e}"

    @staticmethod
    def _parse_page_indices(page_spec: str, num_pages: int, default_spec: str = "all") -> List[int]:
        """Parse a page selector string ('all', 'first', 'last', or '1,3-5') into 0-based indices."""
        if num_pages <= 0:
            return []
        spec = str(page_spec or default_spec).strip().lower()
        if spec == "last":
            return [num_pages - 1]
        if spec == "first":
            return [0]
        if spec == "all":
            return list(range(num_pages))
        indices: List[int] = []
        for part in spec.split(","):
            part = part.strip()
            if "-" in part:
                a_s, b_s = part.split("-", 1)
                if a_s.strip().isdigit() and b_s.strip().isdigit():
                    lo = max(1, int(a_s.strip()))
                    hi = min(num_pages, int(b_s.strip()))
                    if lo <= hi:
                        indices.extend(range(lo - 1, hi))
            elif part.isdigit():
                p = int(part)
                if 1 <= p <= num_pages:
                    indices.append(p - 1)
        unique = sorted(set(indices))
        if unique:
            return unique
        return [num_pages - 1] if default_spec == "last" else list(range(num_pages))

    def sign_pdf(
        self,
        input_path: str,
        output_path: str,
        image_path: str,
        page_spec: str = "last",
        position: str = "bottom_right",
        width_pct: float = 25.0,
        opacity: float = 1.0,
    ) -> Tuple[bool, str]:
        """Stamp a transparent PNG signature or image stamp onto selected PDF page(s) locally."""
        if not image_path or not os.path.isfile(image_path):
            return False, "Please select a valid PNG or image file for the signature/stamp."
        try:
            import io

            import fitz
            from PIL import Image

            self.update_progress(10)
            with Image.open(image_path) as raw_img:
                img = raw_img.convert("RGBA")
            try:
                img_w, img_h = img.size
                if img_w <= 0 or img_h <= 0:
                    return False, "Selected image has invalid dimensions."

                clamped_opacity = max(0.15, min(1.0, float(opacity)))
                if clamped_opacity < 0.99:
                    r, g, b, a = img.split()
                    a = a.point(lambda p: int(p * clamped_opacity))
                    merged = Image.merge("RGBA", (r, g, b, a))
                    img.close()
                    img = merged

                with io.BytesIO() as buf:
                    img.save(buf, format="PNG")
                    png_bytes = buf.getvalue()
            finally:
                try:
                    img.close()
                except Exception:
                    pass

            doc = fitz.open(input_path)
            try:
                num_pages = len(doc)
                if num_pages == 0:
                    return False, "PDF has no pages."

                target_indices = self._parse_page_indices(page_spec, num_pages, default_spec="last")

                pct = max(8.0, min(65.0, float(width_pct))) / 100.0
                margin = 36.0
                pos = str(position or "bottom_right").strip().lower()

                total = max(1, len(target_indices))
                for i, p_idx in enumerate(target_indices):
                    page = doc[p_idx]
                    pw, ph = page.rect.width, page.rect.height
                    stamp_w = pw * pct
                    stamp_h = stamp_w * (img_h / img_w)

                    if pos == "bottom_left":
                        x0, y0 = margin, ph - margin - stamp_h
                    elif pos == "bottom_center":
                        x0, y0 = (pw - stamp_w) / 2.0, ph - margin - stamp_h
                    elif pos == "top_right":
                        x0, y0 = pw - margin - stamp_w, margin
                    elif pos == "top_left":
                        x0, y0 = margin, margin
                    elif pos == "center":
                        x0, y0 = (pw - stamp_w) / 2.0, (ph - stamp_h) / 2.0
                    else:  # bottom_right
                        x0, y0 = pw - margin - stamp_w, ph - margin - stamp_h

                    rect = fitz.Rect(x0, y0, x0 + stamp_w, y0 + stamp_h)
                    page.insert_image(rect, stream=png_bytes, overlay=True)
                    self.update_progress(20 + int(70 * (i + 1) / total))

                def _write_signed(tmp_path):
                    doc.save(tmp_path, garbage=4, deflate=True)

                self._atomic_write_via_path(output_path, _write_signed)
            finally:
                doc.close()

            self.update_progress(100)
            return True, f"Signature/stamp applied to {len(target_indices)} page(s): {output_path}"
        except Exception as e:
            return False, f"PNG signature/stamp failed: {e}"

    def add_page_numbers(
        self,
        input_path: str,
        output_path: str,
        position: str = "bottom_center",
        format_style: str = "1_of_n",
        start_num: int = 1,
        font_size: float = 10.0,
        page_spec: str = "all",
    ) -> Tuple[bool, str]:
        """Stamp formatted page numbers locally onto selected PDF pages."""
        try:
            import pymupdf

            from SafePDF.ops.pdfa import find_unicode_font_path

            self.update_progress(10)
            doc = pymupdf.open(input_path)
            try:
                num_pages = len(doc)
                if num_pages == 0:
                    return False, "PDF has no pages."

                target_indices = self._parse_page_indices(page_spec, num_pages, default_spec="all")
                pos = str(position or "bottom_center").strip().lower()
                style = str(format_style or "1_of_n").strip().lower()
                try:
                    start_offset = max(1, int(start_num))
                except (TypeError, ValueError):
                    start_offset = 1
                try:
                    fsize = max(6.0, min(28.0, float(font_size)))
                except (TypeError, ValueError):
                    fsize = 10.0

                margin = 28.0
                font_path = find_unicode_font_path()
                total_display = start_offset + num_pages - 1
                total = max(1, len(target_indices))

                for i, p_idx in enumerate(target_indices):
                    page = doc[p_idx]
                    pw, ph = page.rect.width, page.rect.height
                    display_num = start_offset + p_idx

                    if style == "numeric":
                        label = str(display_num)
                    elif style == "1_slash_n":
                        label = f"{display_num} / {total_display}"
                    else:
                        label = f"Page {display_num} of {total_display}"

                    if font_path:
                        page.insert_font(fontname="safepdf_pnum", fontfile=font_path)
                        fname = "safepdf_pnum"
                        # get_text_length on builtin helv is an accurate width estimate for positioning
                        text_w = pymupdf.get_text_length(label, fontname="helv", fontsize=fsize)
                    else:
                        fname = "helv"
                        text_w = pymupdf.get_text_length(label, fontname="helv", fontsize=fsize)

                    if pos.endswith("_left"):
                        px = margin
                    elif pos.endswith("_right"):
                        px = max(margin, pw - margin - text_w)
                    else:
                        px = max(margin, (pw - text_w) / 2.0)

                    if pos.startswith("top_"):
                        py = margin + fsize
                    else:
                        py = max(fsize + 8.0, ph - margin)

                    page.insert_text(
                        pymupdf.Point(px, py),
                        label,
                        fontname=fname,
                        fontsize=fsize,
                        color=(0.15, 0.15, 0.15),
                        overlay=True,
                    )
                    self.update_progress(15 + int(75 * (i + 1) / total))

                def _write_numbered(tmp_path):
                    doc.save(tmp_path, garbage=4, deflate=True)

                self._atomic_write_via_path(output_path, _write_numbered)
            finally:
                doc.close()

            self.update_progress(100)
            return True, f"Added page numbers to {len(target_indices)} page(s): {output_path}"
        except Exception as e:
            return False, f"Page numbering failed: {e}"

    def flatten_pdf(
        self,
        input_path: str,
        output_path: str,
        flatten_annots: bool = True,
        flatten_widgets: bool = True,
    ) -> Tuple[bool, str]:
        """Flatten annotations, comments, signatures, and form fields into permanent page content."""
        if not flatten_annots and not flatten_widgets:
            return False, "Select annotations and/or form fields to flatten."
        try:
            import pymupdf

            self.update_progress(15)
            doc = pymupdf.open(input_path)
            try:
                if doc.is_encrypted:
                    return False, "Cannot flatten an encrypted PDF. Unlock the PDF first."
                num_pages = len(doc)
                if num_pages == 0:
                    return False, "PDF has no pages."

                self.update_progress(45)
                doc.bake(annots=bool(flatten_annots), widgets=bool(flatten_widgets))
                self.update_progress(80)

                def _write_flattened(tmp_path):
                    doc.save(tmp_path, garbage=4, deflate=True)

                self._atomic_write_via_path(output_path, _write_flattened)
            finally:
                doc.close()

            self.update_progress(100)
            return True, f"Flattened {num_pages} page(s) permanently: {output_path}"
        except Exception as e:
            return False, f"PDF flatten failed: {e}"

    def crop_pdf(
        self,
        input_path: str,
        output_path: str,
        left_mm: float = 10.0,
        top_mm: float = 10.0,
        right_mm: float = 10.0,
        bottom_mm: float = 10.0,
        page_spec: str = "all",
    ) -> Tuple[bool, str]:
        """Trim outer margins (in millimetres) from selected PDF pages locally."""
        try:
            import pymupdf

            mm_to_pt = 72.0 / 25.4
            l_pt = max(0.0, float(left_mm or 0.0)) * mm_to_pt
            t_pt = max(0.0, float(top_mm or 0.0)) * mm_to_pt
            r_pt = max(0.0, float(right_mm or 0.0)) * mm_to_pt
            b_pt = max(0.0, float(bottom_mm or 0.0)) * mm_to_pt
        except (TypeError, ValueError):
            return False, "Invalid crop margin values."

        if l_pt == 0.0 and t_pt == 0.0 and r_pt == 0.0 and b_pt == 0.0:
            return False, "Please set at least one non-zero crop margin."

        try:
            self.update_progress(10)
            doc = pymupdf.open(input_path)
            try:
                num_pages = len(doc)
                if num_pages == 0:
                    return False, "PDF has no pages."

                target_indices = self._parse_page_indices(page_spec, num_pages, default_spec="all")
                total = max(1, len(target_indices))

                for i, p_idx in enumerate(target_indices):
                    page = doc[p_idx]
                    vis = page.rect
                    new_w = (vis.x1 - r_pt) - (vis.x0 + l_pt)
                    new_h = (vis.y1 - b_pt) - (vis.y0 + t_pt)
                    if new_w < 36.0 or new_h < 36.0:
                        return (
                            False,
                            f"Crop margins are too large for page {p_idx + 1} "
                            "(remaining page area would be smaller than 12.7 mm).",
                        )
                    vis_cropped = pymupdf.Rect(vis.x0 + l_pt, vis.y0 + t_pt, vis.x1 - r_pt, vis.y1 - b_pt)
                    unrot_cropped = vis_cropped * page.derotation_matrix
                    unrot_cropped.intersect(page.mediabox)
                    page.set_cropbox(unrot_cropped)
                    self.update_progress(15 + int(75 * (i + 1) / total))

                def _write_cropped(tmp_path):
                    doc.save(tmp_path, garbage=4, deflate=True)

                self._atomic_write_via_path(output_path, _write_cropped)
            finally:
                doc.close()

            self.update_progress(100)
            return True, f"Cropped margins on {len(target_indices)} page(s): {output_path}"
        except Exception as e:
            return False, f"PDF crop failed: {e}"

    def convert_to_pdfa(
        self,
        input_path: str,
        output_path: str,
        title: str = "",
    ) -> Tuple[bool, str]:
        """Convert a PDF to archival PDF/A-2b format locally."""
        try:
            import pymupdf

            from SafePDF.ops.pdfa import apply_pdfa_2b

            self.update_progress(15)
            doc = pymupdf.open(input_path)
            try:
                num_pages = len(doc)
                if num_pages == 0:
                    return False, "PDF has no pages."
                self.update_progress(45)
                apply_pdfa_2b(doc, title=title or None, source_path=input_path)
                self.update_progress(80)

                def _write_pdfa(tmp_path):
                    doc.save(tmp_path, garbage=3, deflate=True)

                self._atomic_write_via_path(output_path, _write_pdfa)
            finally:
                doc.close()

            self.update_progress(100)
            return True, f"Saved archival PDF/A-2b ({num_pages} page(s)): {output_path}"
        except ValueError as e:
            return False, str(e)
        except Exception as e:
            return False, f"PDF/A conversion failed: {e}"

    def remove_blank_pages(
        self,
        input_path: str,
        output_path: str,
        sensitivity: str = "standard",
    ) -> Tuple[bool, str]:
        """Remove blank or near-blank pages (including empty scanner sheets) locally."""
        thresholds = {
            "strict": 0.0005,
            "standard": 0.003,
            "aggressive": 0.012,
        }
        max_ink_ratio = thresholds.get(str(sensitivity or "standard").lower(), thresholds["standard"])

        try:
            import pymupdf

            self.update_progress(10)
            src = pymupdf.open(input_path)
            out = pymupdf.open()
            try:
                total = max(1, len(src))
                kept_indices = []

                for idx, page in enumerate(src):
                    if self._cancel_requested:
                        return False, "Operation cancelled by user"

                    text_content = (page.get_text("text") or "").strip()
                    if text_content:
                        kept_indices.append(idx)
                    else:
                        has_visual_objects = bool(page.get_images() or page.get_drawings() or list(page.annots() or []))
                        if not has_visual_objects:
                            is_blank = True
                        else:
                            pix = page.get_pixmap(colorspace=pymupdf.csGRAY, dpi=60, alpha=False)
                            w, h = pix.width, pix.height
                            samples = pix.samples
                            mx = w // 20 if w >= 40 else 0
                            my = h // 20 if h >= 40 else 0
                            checked = 0
                            dark = 0
                            row_start = my
                            row_end = max(row_start + 1, h - my)
                            col_start = mx
                            col_end = max(col_start + 1, w - mx)
                            for y in range(row_start, row_end):
                                offset = y * w
                                row_slice = samples[offset + col_start : offset + col_end]
                                checked += len(row_slice)
                                dark += sum(1 for px in row_slice if px < 225)
                            ink_ratio = (dark / checked) if checked > 0 else 0.0
                            is_blank = ink_ratio <= max_ink_ratio

                        if not is_blank:
                            kept_indices.append(idx)

                    self.update_progress(10 + int(75 * (idx + 1) / total))

                if not kept_indices:
                    return False, "All pages appear blank under the selected sensitivity — nothing saved."

                for kept_idx in kept_indices:
                    out.insert_pdf(src, from_page=kept_idx, to_page=kept_idx)

                removed_count = len(src) - len(kept_indices)

                def _write_clean(tmp_path):
                    out.save(tmp_path, garbage=3, deflate=True)

                self._atomic_write_via_path(output_path, _write_clean)
            finally:
                out.close()
                src.close()

            self.update_progress(100)
            if removed_count == 0:
                return True, f"No blank pages detected; kept all {len(kept_indices)} page(s): {output_path}"
            return True, f"Removed {removed_count} blank page(s); kept {len(kept_indices)} page(s): {output_path}"
        except Exception as e:
            return False, f"Remove blank pages failed: {e}"
