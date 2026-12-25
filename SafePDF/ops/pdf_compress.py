"""
PDF Compression Module for SafePDF
Handles all PDF compression operations
"""

import tkinter as tk
from os import path as os_path
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import Button, Label, Toplevel, messagebox
from typing import Tuple

import pypdfium2 as pdfium
from PIL import Image, ImageTk
from PyPDF2 import PdfReader, PdfWriter

from SafePDF.logger.logging_config import get_logger
from SafePDF.pro_bridge import PRO_UNAVAILABLE_MSG, load_pro_module
from SafePDF.ui.common_elements import CommonElements


class PDFCompressor:
    """Class handling PDF compression operations"""

    QUALITY_PROFILES = {
        "low": {"dpi": 96, "jpeg_quality": 42, "max_img_px": 1000},
        "medium": {"dpi": 130, "jpeg_quality": 58, "max_img_px": 1400},
        "high": {"dpi": 170, "jpeg_quality": 74, "max_img_px": 1800},
        "very_high": {"dpi": 210, "jpeg_quality": 86, "max_img_px": 2200},
    }

    @classmethod
    def _resolve_profile(cls, quality: str):
        """Return compression profile dict, delegating `ultra` to compiled `safepdf_pro`."""
        if quality == "ultra":
            pro_compress = load_pro_module("compress_pro")
            if pro_compress is None:
                return None
            return pro_compress.get_ultra_profile()
        return cls.QUALITY_PROFILES.get(quality, cls.QUALITY_PROFILES["medium"])

    def __init__(self, progress_callback=None, language_manager=None, atomic_write_file=None, validate_pdf=None):
        """
        Initialize PDF compressor

        Args:
            progress_callback: Function to call for progress updates (0-100)
            language_manager: Language manager for localization
            atomic_write_file: Function for atomic file writing
            validate_pdf: Function to validate PDF files
        """
        self.progress_callback = progress_callback
        self.language_manager = language_manager
        self._atomic_write_file = atomic_write_file
        self._validate_pdf = validate_pdf
        self._cancel_requested = False
        self.logger = get_logger("SafePDF.PDFCompress")

    def update_progress(self, value):
        """Update progress if callback is available"""
        if self.progress_callback:
            self.progress_callback(value)

    def request_cancel(self):
        """Request cancellation of a running operation."""
        self._cancel_requested = True

    def _compress_with_pymupdf(
        self,
        input_path: str,
        output_path: str,
        quality: str,
        *,
        recompress_images: bool = True,
        grayscale: bool = False,
    ) -> Tuple[bool, str]:
        """Optimize streams/xrefs cleanly via PyMuPDF and optionally downsample embedded images while keeping vector text sharp."""
        try:
            import io

            import pymupdf
        except ImportError:
            return False, "PyMuPDF not available"

        profile = self._resolve_profile(quality)
        if profile is None:
            return False, PRO_UNAVAILABLE_MSG
        jpeg_quality = profile["jpeg_quality"]
        max_img_px = profile["max_img_px"]

        doc = None
        try:
            doc = pymupdf.open(input_path)
            if (recompress_images or grayscale) and Image is not None:
                processed_xrefs: set[int] = set()
                for page in doc:
                    if self._cancel_requested:
                        return False, "Operation cancelled by user"
                    for img_info in page.get_images(full=True):
                        xref = img_info[0]
                        smask = img_info[1] if len(img_info) > 1 else 0
                        if xref in processed_xrefs or smask:
                            continue
                        processed_xrefs.add(xref)
                        try:
                            extracted = doc.extract_image(xref)
                            orig_bytes = extracted.get("image") or b""
                            if not grayscale and len(orig_bytes) < 2048:
                                continue
                            with Image.open(io.BytesIO(orig_bytes)) as raw_im:
                                im = raw_im
                                w, h = im.size
                                if max(w, h) > max_img_px:
                                    scale = max_img_px / float(max(w, h))
                                    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                                    im = im.resize(new_size, Image.LANCZOS)
                                if grayscale:
                                    if im.mode == "P" and "transparency" in im.info:
                                        continue
                                    im = im.convert("L")
                                elif im.mode in ("RGBA", "LA", "P"):
                                    if im.mode == "P" and "transparency" in im.info:
                                        continue
                                    im = im.convert("RGB")
                                elif im.mode not in ("RGB", "L"):
                                    im = im.convert("RGB")
                                buf = io.BytesIO()
                                im.save(buf, format="JPEG", quality=jpeg_quality, optimize=True, progressive=True)
                                if im is not raw_im:
                                    try:
                                        im.close()
                                    except Exception:
                                        pass
                            new_bytes = buf.getvalue()
                            if new_bytes and (grayscale or len(new_bytes) < len(orig_bytes)):
                                page.replace_image(xref, stream=new_bytes)
                        except Exception:
                            continue

            doc.save(
                output_path,
                garbage=4,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
                clean=True,
            )
            return True, output_path
        except Exception as exc:
            return False, str(exc)
        finally:
            if doc is not None:
                try:
                    doc.close()
                except Exception:
                    pass

    def _compress_streams_only(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Try lightweight stream compression first."""
        reader = PdfReader(input_path)
        writer = PdfWriter()
        total_pages = len(reader.pages)

        for i, page in enumerate(reader.pages):
            if self._cancel_requested:
                return False, self.language_manager.get(
                    "op_cancelled", "Operation cancelled by user"
                ) if self.language_manager else "Operation cancelled by user"
            try:
                page.compress_content_streams()
            except Exception:
                pass
            writer.add_page(page)
            self.update_progress(10 + (25 * i // max(1, total_pages)))

        def _write_compressed(tmpf):
            writer.write(tmpf)

        if self._atomic_write_file:
            self._atomic_write_file(output_path, _write_compressed)
        else:
            with open(output_path, "wb") as f:
                _write_compressed(f)

        return True, output_path

    def _compress_by_rasterizing(
        self, input_path: str, output_path: str, quality: str, *, grayscale: bool = False
    ) -> Tuple[bool, str]:
        """Rebuild the PDF from downsampled JPEG page renders."""
        if not pdfium or not Image:
            return False, self.language_manager.get(
                "op_pdfium_unavailable", "pypdfium2 not available"
            ) if self.language_manager else "pypdfium2 not available"

        profile = self._resolve_profile(quality)
        if profile is None:
            return False, PRO_UNAVAILABLE_MSG
        dpi = profile["dpi"]
        jpeg_quality = profile["jpeg_quality"]
        scale = max(dpi, 72) / 72.0
        target_mode = "L" if grayscale else "RGB"

        with TemporaryDirectory(prefix="safepdf_compress_") as temp_dir:
            pdf = pdfium.PdfDocument(input_path)
            try:
                total_pages = len(pdf)
                image_paths = []

                for i in range(total_pages):
                    if self._cancel_requested:
                        return False, self.language_manager.get(
                            "op_cancelled", "Operation cancelled by user"
                        ) if self.language_manager else "Operation cancelled by user"

                    page = None
                    pil_image = None
                    try:
                        page = pdf[i]
                        pil_image = page.render(scale=scale).to_pil()
                        if pil_image.mode != target_mode:
                            converted = pil_image.convert(target_mode)
                            pil_image.close()
                            pil_image = converted

                        page_path = os_path.join(temp_dir, f"page_{i:04d}.jpg")
                        pil_image.save(
                            page_path,
                            "JPEG",
                            quality=jpeg_quality,
                            optimize=True,
                            progressive=True,
                        )
                        image_paths.append(page_path)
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
                    self.update_progress(35 + (55 * (i + 1) // max(1, total_pages)))
            finally:
                pdf.close()

            if not image_paths:
                return False, self.language_manager.get(
                    "op_invalid_output", "Compression completed but output file is invalid"
                ) if self.language_manager else "Compression completed but output file is invalid"

            images = []
            try:
                for image_path in image_paths:
                    image = Image.open(image_path)
                    if image.mode != target_mode:
                        converted = image.convert(target_mode)
                        image.close()
                        image = converted
                    images.append(image)

                first_image, remaining_images = images[0], images[1:]

                def _write_pdf(tmpf):
                    first_image.save(
                        tmpf,
                        "PDF",
                        save_all=True,
                        append_images=remaining_images,
                        resolution=dpi,
                    )

                if self._atomic_write_file:
                    self._atomic_write_file(output_path, _write_pdf)
                else:
                    with open(output_path, "wb") as f:
                        _write_pdf(f)
            finally:
                for image in images:
                    try:
                        image.close()
                    except Exception:
                        pass

        return True, output_path

    def compress_pdf(
        self,
        input_path: str,
        output_path: str,
        quality: str = "medium",
        grayscale: bool = False,
        preserve_text: bool = False,
    ) -> Tuple[bool, str]:
        """
        Compress PDF file

        Args:
            input_path: Input PDF file path
            output_path: Output PDF file path
            quality: Compression quality ("low", "medium", "high", "very_high", "ultra")
            grayscale: Convert embedded/rasterized images to single-channel grayscale
            preserve_text: Skip full-page rasterization so selectable text stays sharp

        Returns:
            Tuple of (success, message)
        """
        try:
            if not PdfReader or not PdfWriter:
                return False, self.language_manager.get(
                    "op_pypdf_unavailable", "PyPDF2/pypdf not available"
                ) if self.language_manager else "PyPDF2/pypdf not available"

            if quality == "ultra" and self._resolve_profile("ultra") is None:
                return False, PRO_UNAVAILABLE_MSG

            self.update_progress(5)

            # Validate input file
            if not os_path.exists(input_path):
                return False, self.language_manager.get(
                    "op_input_file_not_exist", "Input file does not exist"
                ) if self.language_manager else "Input file does not exist"

            if self._validate_pdf and not self._validate_pdf(input_path):
                return False, self.language_manager.get(
                    "op_invalid_pdf", "Input file is not a valid PDF"
                ) if self.language_manager else "Input file is not a valid PDF"

            self.update_progress(10)

            with TemporaryDirectory(prefix="safepdf_compress_compare_") as temp_dir:
                struct_path = os_path.join(temp_dir, "struct_compressed.pdf")
                img_opt_path = os_path.join(temp_dir, "img_opt_compressed.pdf")
                stream_path = os_path.join(temp_dir, "stream_compressed.pdf")
                raster_path = os_path.join(temp_dir, "raster_compressed.pdf")

                struct_ok, _ = self._compress_with_pymupdf(
                    input_path, struct_path, quality, recompress_images=False, grayscale=False
                )
                self.update_progress(20)
                img_opt_ok, _ = self._compress_with_pymupdf(
                    input_path, img_opt_path, quality, recompress_images=True, grayscale=grayscale
                )
                self.update_progress(35)
                stream_success, _ = self._compress_streams_only(input_path, stream_path)

                raster_success, raster_result = False, ""
                if not preserve_text:
                    raster_success, raster_result = self._compress_by_rasterizing(
                        input_path, raster_path, quality, grayscale=grayscale
                    )
                if not raster_success and not struct_ok and not img_opt_ok:
                    return False, raster_result or "Compression failed"

                candidates = []
                for ok_flag, cand_path in (
                    (img_opt_ok, img_opt_path),
                    (struct_ok, struct_path),
                    (stream_success, stream_path),
                    (raster_success, raster_path),
                ):
                    if ok_flag and os_path.exists(cand_path) and os_path.getsize(cand_path) > 0:
                        candidates.append(cand_path)

                if not candidates:
                    return False, self.language_manager.get(
                        "op_invalid_output", "Compression completed but output file is invalid"
                    ) if self.language_manager else "Compression completed but output file is invalid"

                best_output = min(candidates, key=os_path.getsize)

                def _copy_best(tmpf):
                    with open(best_output, "rb") as src:
                        tmpf.write(src.read())

                if self._atomic_write_file:
                    self._atomic_write_file(output_path, _copy_best)
                else:
                    with open(output_path, "wb") as f:
                        _copy_best(f)

            self.update_progress(100)

            # Compare sizes and warn if increased
            if os_path.exists(output_path):
                if self._validate_pdf and not self._validate_pdf(output_path):
                    return False, self.language_manager.get(
                        "op_invalid_output", "Compression completed but output file is invalid"
                    ) if self.language_manager else "Compression completed but output file is invalid"

                original_size = os_path.getsize(input_path)
                compressed_size = os_path.getsize(output_path)
                if original_size == 0:
                    return False, self.language_manager.get(
                        "op_zero_size", "Original file size is zero. Cannot calculate compression."
                    ) if self.language_manager else "Original file size is zero. Cannot calculate compression."
                if compressed_size < original_size:
                    compression_ratio = (1 - (compressed_size / original_size)) * 100
                    success_msg = (
                        self.language_manager.get(
                            "op_compress_success",
                            "PDF compressed successfully. Quality: {quality}. Size reduced by {compression_ratio:.1f}%",
                        )
                        if self.language_manager
                        else "PDF compressed successfully. Quality: {quality}. Size reduced by {compression_ratio:.1f}%"
                    )
                    return True, success_msg.format(quality=quality, compression_ratio=abs(compression_ratio))
                else:
                    # Show warning immediately when compression doesn't reduce size
                    self.show_compression_error_popup()
                    if compressed_size == original_size:
                        return (
                            False,
                            self.language_manager.get(
                                "op_no_compression",
                                "No size reduction achieved. Please try a different quality setting or use 'Microsoft Print to PDF' from the print dialog.",
                            )
                            if self.language_manager
                            else "No size reduction achieved. Please try a different quality setting or use 'Microsoft Print to PDF' from the print dialog.",
                        )
                    else:
                        increase_pct = ((compressed_size / original_size) - 1) * 100
                        error_msg = (
                            self.language_manager.get(
                                "op_compress_increased",
                                "Compression increased file size by {increase_pct:.1f}%. Please try a different quality setting.",
                            )
                            if self.language_manager
                            else "Compression increased file size by {increase_pct:.1f}%. Please try a different quality setting."
                        )
                        return False, error_msg.format(increase_pct=increase_pct)

            return False, self.language_manager.get(
                "op_invalid_output", "Compression completed but output file is invalid"
            ) if self.language_manager else "Compression completed but output file is invalid"

        except Exception as e:
            error_msg = (
                self.language_manager.get("op_compress_failed", "Compression failed: {error}")
                if self.language_manager
                else "Compression failed: {error}"
            )
            return False, error_msg.format(error=str(e))

    def show_compression_error_popup(self):
        """
        Show a custom popup with compression error gif when no compression is achieved
        """
        try:
            if not tk or not Toplevel or not Image:
                return

            # Create popup window
            popup = Toplevel()
            CommonElements.apply_window_icon(popup)
            popup.title(
                self.language_manager.get("op_compression_info", "Compression Info")
                if self.language_manager
                else "Compression Info"
            )
            popup.geometry("550x400")
            popup.resizable(False, False)
            # Disable menu bar
            popup.overrideredirect(False)

            # Center the window
            popup.transient()
            popup.grab_set()

            # Load and display the gif using package-relative path
            module_dir = Path(__file__).parent
            gif_path = module_dir / "assets" / "compression_err.gif"
            if gif_path.exists():
                try:
                    # Load the GIF and handle animation cleanly without leaving handle open
                    frames = []
                    with Image.open(str(gif_path)) as gif_image:
                        try:
                            while True:
                                frames.append(ImageTk.PhotoImage(gif_image.copy()))
                                gif_image.seek(gif_image.tell() + 1)
                        except EOFError:
                            pass  # End of frames

                    # Display animated GIF
                    img_label = Label(popup)
                    img_label.pack(pady=10)

                    def animate_gif(frame_index=0):
                        if frames:
                            img_label.config(image=frames[frame_index])
                            popup.after(100, animate_gif, (frame_index + 1) % len(frames))

                    animate_gif()

                except Exception:
                    # If gif loading fails, show text instead
                    Label(
                        popup,
                        text=self.language_manager.get("op_compression_info", "Compression Info")
                        if self.language_manager
                        else "Compression Info",
                        font=(CommonElements.FONT, 16, "bold"),
                    ).pack(pady=10)
                    self.logger.error("Error loading compression error GIF", exc_info=True)
            else:
                # If gif file doesn't exist, show icon
                Label(
                    popup,
                    text=self.language_manager.get("op_compression_info", "Compression Info")
                    if self.language_manager
                    else "Compression Info",
                    font=(CommonElements.FONT, 16, "bold"),
                ).pack(pady=10)

            # Info message with better formatting
            info_text = (
                self.language_manager.get(
                    "op_compression_info_msg",
                    "Compression completed but no size reduction detected.\nThis file has already been optimized or contains\nelements that cannot be compressed further.\nIf you need further compression, consider using the\n'Microsoft Print to PDF' option from the print dialog.",
                )
                if self.language_manager
                else "Compression completed but no size reduction detected.\nThis file has already been optimized or contains\nelements that cannot be compressed further.\nIf you need further compression, consider using the\n'Microsoft Print to PDF' option from the print dialog."
            )

            Label(
                popup,
                text=info_text,
                justify="center",
                wraplength=400,
                font=(CommonElements.FONT, 10),
                padx=20,
                pady=10,
            ).pack(pady=10)

            # OK button
            Button(popup, text="OK", command=popup.destroy, width=10, font=(CommonElements.FONT, 10)).pack(pady=15)

            # Center the popup on screen
            popup.update_idletasks()
            x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
            y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
            popup.geometry(f"+{x}+{y}")

        except Exception:
            # Fallback to simple messagebox if custom popup fails
            if messagebox:
                messagebox.showinfo(
                    self.language_manager.get("op_compression_info", "Compression Info")
                    if self.language_manager
                    else "Compression Info",
                    self.language_manager.get(
                        "op_compression_info_msg",
                        "Compression completed but no size reduction detected.\nThis file has already been optimized or contains elements that cannot be compressed further.\nIf you need further compression, consider using the 'Microsoft Print to PDF' option from the print dialog.",
                    )
                    if self.language_manager
                    else "Compression completed but no size reduction detected.\nThis file has already been optimized or contains elements that cannot be compressed further.\nIf you need further compression, consider using the 'Microsoft Print to PDF' option from the print dialog.",
                )
