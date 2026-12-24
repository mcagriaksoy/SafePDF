"""
Word (.docx) to PDF Conversion Module for SafePDF
Converts Word documents cleanly offline using python-docx + PyMuPDF Story pagination.
"""

from __future__ import annotations

import base64
import html
import os
import re
import shutil
import struct
import subprocess
import tempfile
from typing import Tuple

from SafePDF.logger.logging_config import get_logger

_HEADING_TAGS = {
    "Heading 1": "h1",
    "Title": "h1",
    "Heading 2": "h2",
    "Subtitle": "h2",
    "Heading 3": "h3",
    "Heading 4": "h4",
}

_ALIGN_CSS = {
    0: "left",
    1: "center",
    2: "right",
    3: "justify",
}

_BASE_CSS = """
body {
    font-family: sans-serif;
    font-size: 11pt;
    line-height: 1.45;
    color: #1f2937;
}
h1 { font-size: 20pt; margin: 0 0 10pt 0; color: #111827; }
h2 { font-size: 15pt; margin: 12pt 0 8pt 0; color: #111827; }
h3 { font-size: 12.5pt; margin: 10pt 0 6pt 0; color: #1f2937; }
h4 { font-size: 11pt; font-weight: bold; margin: 8pt 0 4pt 0; color: #1f2937; }
p { margin: 0 0 7pt 0; }
li { margin: 0 0 4pt 0; }
table {
    width: 100%;
    border-collapse: collapse;
    margin: 8pt 0 10pt 0;
    font-size: 10pt;
}
td, th {
    border: 0.75pt solid #cbd5e1;
    padding: 5pt 6pt;
    vertical-align: top;
}
th {
    background-color: #f1f5f9;
    font-weight: bold;
}
img {
    max-width: 100%;
    height: auto;
    margin: 4pt 0;
}
.page-break {
    page-break-before: always;
}
"""


class WordToPDFConverter:
    """Convert Word (.docx) files to paginated PDF offline via python-docx and PyMuPDF."""

    def __init__(self, progress_callback=None, language_manager=None, atomic_write_via_path=None):
        self.progress_callback = progress_callback
        self.language_manager = language_manager
        self._atomic_write_via_path = atomic_write_via_path
        self._cancel_requested = False
        self.logger = get_logger("SafePDF.Word2PDF")

    def update_progress(self, value: int):
        if self.progress_callback:
            self.progress_callback(value)

    def request_cancel(self):
        self._cancel_requested = True

    def _run_to_html(self, run, doc) -> str:
        chunks = []
        # Check for embedded images inside run XML (<a:blip r:embed="...">)
        try:
            blips = run._element.xpath(".//a:blip/@r:embed")
            for rel_id in blips:
                part = doc.part.related_parts.get(rel_id)
                if part is not None and getattr(part, "blob", None):
                    ctype = getattr(part, "content_type", "image/png") or "image/png"
                    b64 = base64.b64encode(part.blob).decode("ascii")
                    chunks.append(f'<img src="data:{html.escape(ctype)};base64,{b64}" />')
        except Exception:
            pass

        text = html.escape(run.text or "").replace("\n", "<br/>")
        if text:
            if run.bold:
                text = f"<b>{text}</b>"
            if run.italic:
                text = f"<i>{text}</i>"
            if run.underline:
                text = f"<u>{text}</u>"
            chunks.append(text)
        return "".join(chunks)

    def _paragraph_to_html(self, para, doc) -> str:
        parts = []
        has_page_break = False
        try:
            for br in para._element.xpath('.//w:br[@w:type="page"]'):
                has_page_break = True
                break
        except Exception:
            pass

        if has_page_break:
            parts.append('<div class="page-break"></div>')

        inner = "".join(self._run_to_html(run, doc) for run in para.runs)
        if not inner and (para.text or "").strip():
            inner = html.escape(para.text)
        if not inner:
            inner = "&nbsp;"

        style_name = getattr(getattr(para, "style", None), "name", "") or ""
        tag = _HEADING_TAGS.get(style_name, "p")

        is_list = False
        if "List" in style_name:
            is_list = True
        else:
            try:
                pPr = para._element.pPr
                if pPr is not None and pPr.numPr is not None:
                    is_list = True
            except Exception:
                pass

        align_attr = ""
        try:
            align_val = para.alignment
            if align_val is not None and int(align_val) in _ALIGN_CSS:
                align_attr = f' style="text-align: {_ALIGN_CSS[int(align_val)]};"'
        except Exception:
            pass

        if is_list and tag == "p":
            parts.append(f"<p{align_attr}>&bull;&nbsp;{inner}</p>")
        else:
            parts.append(f"<{tag}{align_attr}>{inner}</{tag}>")
        return "".join(parts)

    def _table_to_html(self, table, doc) -> str:
        rows_html = ["<table>"]
        for r_idx, row in enumerate(table.rows):
            rows_html.append("<tr>")
            cell_tag = "th" if r_idx == 0 and len(table.rows) > 1 else "td"
            for cell in row.cells:
                cell_parts = [self._paragraph_to_html(p, doc) for p in cell.paragraphs]
                rows_html.append(f"<{cell_tag}>{''.join(cell_parts) or '&nbsp;'}</{cell_tag}>")
            rows_html.append("</tr>")
        rows_html.append("</table>")
        return "".join(rows_html)

    def _docx_to_html(self, input_path: str) -> str:
        from docx import Document
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        doc = Document(input_path)
        body_chunks = []
        children = list(doc.element.body.iterchildren())
        total = max(1, len(children))

        for idx, child in enumerate(children):
            if self._cancel_requested:
                raise InterruptedError("Operation cancelled by user")
            if isinstance(child, CT_P):
                body_chunks.append(self._paragraph_to_html(Paragraph(child, doc), doc))
            elif isinstance(child, CT_Tbl):
                body_chunks.append(self._table_to_html(Table(child, doc), doc))
            if idx % 20 == 0:
                self.update_progress(10 + int(((idx + 1) / total) * 45))

        content = "\n".join(body_chunks) or "<p>&nbsp;</p>"
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>{_BASE_CSS}</style></head><body>{content}</body></html>"
        )

    @staticmethod
    def _find_soffice() -> str | None:
        """Locate a local LibreOffice binary if installed (optional high-fidelity .doc path)."""
        for name in ("soffice", "libreoffice"):
            found = shutil.which(name)
            if found:
                return found
        for candidate in (
            r"C:\Program Files\LibreOffice\program\soffice.exe",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
            "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        ):
            if os.path.isfile(candidate):
                return candidate
        return None

    def _convert_doc_with_libreoffice(self, input_path: str, output_path: str) -> bool:
        """Convert legacy `.doc` using local LibreOffice headless mode when available."""
        soffice = self._find_soffice()
        if not soffice:
            return False

        tmp_dir = tempfile.mkdtemp(prefix="safepdf_lo_")
        try:
            cmd = [
                soffice,
                "--headless",
                "--nologo",
                "--nolockcheck",
                "--norestore",
                "--convert-to",
                "pdf",
                "--outdir",
                tmp_dir,
                input_path,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if res.returncode != 0:
                return False
            stem = os.path.splitext(os.path.basename(input_path))[0]
            produced = os.path.join(tmp_dir, f"{stem}.pdf")
            if not os.path.isfile(produced):
                candidates = [
                    os.path.join(tmp_dir, f) for f in os.listdir(tmp_dir) if f.lower().endswith(".pdf")
                ]
                if not candidates:
                    return False
                produced = candidates[0]

            def _copy_out(tmp_pdf_path: str):
                shutil.copyfile(produced, tmp_pdf_path)

            if self._atomic_write_via_path is not None:
                self._atomic_write_via_path(output_path, _copy_out)
            else:
                parent = os.path.dirname(output_path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                _copy_out(output_path)
            return True
        except Exception:
            self.logger.debug("LibreOffice headless fallback failed; switching to pure-Python extractor", exc_info=True)
            return False
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    @staticmethod
    def _extract_ole2_streams(data: bytes) -> dict[str, bytes]:
        """Minimal pure-Python OLE2 Compound File Binary Format reader for MS-DOC streams."""
        if len(data) < 512 or data[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
            raise ValueError("Not an OLE2 Compound File.")

        sec_shift = struct.unpack_from("<H", data, 0x1E)[0]
        mini_shift = struct.unpack_from("<H", data, 0x20)[0]
        sec_size = 1 << sec_shift
        mini_sec_size = 1 << mini_shift
        sect_dir = struct.unpack_from("<I", data, 0x30)[0]
        mini_cutoff = struct.unpack_from("<I", data, 0x38)[0]
        sect_mini_fat = struct.unpack_from("<I", data, 0x3C)[0]
        csect_mini_fat = struct.unpack_from("<I", data, 0x40)[0]
        dif_start = struct.unpack_from("<I", data, 0x44)[0]
        csect_dif = struct.unpack_from("<I", data, 0x48)[0]

        def sec_slice(sid: int) -> bytes:
            off = (sid + 1) * sec_size
            return data[off : off + sec_size]

        fat_secs = [s for s in struct.unpack_from("<109I", data, 0x4C) if s < 0xFFFFFFFA]
        cur_dif = dif_start
        for _ in range(csect_dif):
            if cur_dif >= 0xFFFFFFFA:
                break
            buf = sec_slice(cur_dif)
            if len(buf) < sec_size:
                break
            entries = struct.unpack_from(f"<{sec_size // 4 - 1}I", buf, 0)
            fat_secs.extend(s for s in entries if s < 0xFFFFFFFA)
            cur_dif = struct.unpack_from("<I", buf, sec_size - 4)[0]

        fat: list[int] = []
        for fsid in fat_secs:
            chunk = sec_slice(fsid)
            if len(chunk) == sec_size:
                fat.extend(struct.unpack_from(f"<{sec_size // 4}I", chunk, 0))

        def read_chain(start_sid: int) -> bytes:
            out = bytearray()
            sid = start_sid
            seen = set()
            while sid < 0xFFFFFFFA and sid < len(fat) and sid not in seen:
                seen.add(sid)
                out.extend(sec_slice(sid))
                sid = fat[sid]
            return bytes(out)

        dir_bytes = read_chain(sect_dir)
        mini_fat: list[int] = []
        if sect_mini_fat < 0xFFFFFFFA and csect_mini_fat:
            mfb = read_chain(sect_mini_fat)
            mini_fat = list(struct.unpack_from(f"<{len(mfb) // 4}I", mfb, 0))

        streams: dict[str, bytes] = {}
        mini_stream = b""
        for i in range(len(dir_bytes) // 128):
            ent = dir_bytes[i * 128 : (i + 1) * 128]
            nlen = struct.unpack_from("<H", ent, 64)[0]
            etype = ent[66]
            if etype == 0:
                continue
            name = ent[: max(0, nlen - 2)].decode("utf-16-le", errors="ignore")
            start_s = struct.unpack_from("<I", ent, 116)[0]
            size = struct.unpack_from("<I", ent, 120)[0]
            if etype == 5:
                mini_stream = read_chain(start_s)[:size]
            elif etype == 2:
                if size < mini_cutoff and mini_stream:
                    out = bytearray()
                    ms = start_s
                    seen = set()
                    while ms < 0xFFFFFFFA and ms < len(mini_fat) and ms not in seen:
                        seen.add(ms)
                        out.extend(mini_stream[ms * mini_sec_size : (ms + 1) * mini_sec_size])
                        ms = mini_fat[ms]
                    streams[name] = bytes(out[:size])
                else:
                    streams[name] = read_chain(start_s)[:size]
        return streams

    @classmethod
    def _extract_msdoc_text(cls, data: bytes) -> str:
        """Extract main document text (including table cell delimiters) from a `.doc` binary."""
        streams = cls._extract_ole2_streams(data)
        wd = streams.get("WordDocument")
        if not wd or len(wd) < 0x1B0:
            raise ValueError("Missing WordDocument stream in legacy .doc file.")
        flags = struct.unpack_from("<H", wd, 0x0A)[0]
        tbl = streams.get("1Table" if (flags & 0x0200) else "0Table")
        if not tbl:
            raise ValueError("Missing Table stream in legacy .doc file.")

        csw = struct.unpack_from("<H", wd, 0x20)[0]
        off = 0x22 + csw * 2
        cslw = struct.unpack_from("<H", wd, off)[0]
        ccp_text = struct.unpack_from("<I", wd, off + 2 + 3 * 4)[0]
        off += 2 + cslw * 4 + 2  # skip cbRgFcLcb
        fc_clx, lcb_clx = struct.unpack_from("<II", wd, off + 33 * 8)

        clx = tbl[fc_clx : fc_clx + lcb_clx]
        pos = 0
        while pos < len(clx) and clx[pos] == 1:
            cb = struct.unpack_from("<H", clx, pos + 1)[0]
            pos += 3 + cb
        if pos >= len(clx) or clx[pos] != 2:
            raise ValueError("Missing piece table in legacy .doc file.")
        lcb_pcd = struct.unpack_from("<I", clx, pos + 1)[0]
        pcd_data = clx[pos + 5 : pos + 5 + lcb_pcd]
        n = (lcb_pcd - 4) // 12
        cps = struct.unpack_from(f"<{n + 1}I", pcd_data, 0)

        chunks: list[str] = []
        for k in range(n):
            cp0, cp1 = cps[k], cps[k + 1]
            if cp0 >= ccp_text:
                break
            cnt = min(cp1, ccp_text) - cp0
            if cnt <= 0:
                continue
            fc = struct.unpack_from("<I", pcd_data, (n + 1) * 4 + k * 8 + 2)[0]
            if fc & 0x40000000:
                real_fc = (fc & ~0x40000000) // 2
                chunks.append(wd[real_fc : real_fc + cnt].decode("cp1252", errors="replace"))
            else:
                chunks.append(wd[fc : fc + cnt * 2].decode("utf-16-le", errors="replace"))
        return "".join(chunks)

    @staticmethod
    def _clean_doc_field_codes(text: str) -> str:
        """Strip MS-DOC field instructions (`\\x13 ... \\x14 visible \\x15`) while preserving visible text."""
        out: list[str] = []
        depth = 0
        in_result = False
        for ch in text:
            if ch == "\x13":
                depth += 1
                in_result = False
            elif ch == "\x14" and depth > 0:
                in_result = True
            elif ch == "\x15" and depth > 0:
                depth = max(0, depth - 1)
                in_result = depth > 0
            elif depth == 0 or in_result:
                out.append(ch)
        return "".join(out)

    @staticmethod
    def _rtf_to_plain_text(rtf_bytes: bytes) -> str:
        """Lightweight pure-Python RTF text extractor for `.doc`-named RTF files."""
        text = rtf_bytes.decode("cp1252", errors="replace")
        # Remove common non-body destinations
        text = re.sub(r"\{\\(?:fonttbl|colortbl|stylesheet|info|pict|object)[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", text)
        text = re.sub(r"\\par\b", "\n", text)
        text = re.sub(r"\\tab\b", "\t", text)
        text = re.sub(r"\\line\b", "\n", text)
        text = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes.fromhex(m.group(1)).decode("cp1252", errors="replace"), text)
        text = re.sub(r"\\u(-?\d+)\??", lambda m: chr(int(m.group(1)) & 0xFFFF), text)
        text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
        text = text.replace("{", "").replace("}", "")
        return text

    @classmethod
    def _doc_text_to_html(cls, raw_text: str) -> str:
        """Convert extracted MS-DOC text with `\\r` paragraphs and `\\x07` table markers into HTML."""
        cleaned = cls._clean_doc_field_codes(raw_text)
        body: list[str] = []
        table_rows: list[list[str]] = []
        current_row: list[str] = []
        token: list[str] = []

        def _flush_table():
            nonlocal table_rows
            if not table_rows:
                return
            body.append("<table>")
            for r_idx, row in enumerate(table_rows):
                tag = "th" if r_idx == 0 and len(table_rows) > 1 else "td"
                body.append("<tr>")
                for cell in row:
                    esc = html.escape(cell.strip()).replace("\n", "<br/>") or "&nbsp;"
                    body.append(f"<{tag}>{esc}</{tag}>")
                body.append("</tr>")
            body.append("</table>")
            table_rows = []

        for ch in cleaned:
            if ch == "\x07":
                cell_val = "".join(token)
                token.clear()
                if current_row and cell_val == "":
                    # Second consecutive \x07 (end-of-row marker \x07\x07 in MS-DOC)
                    table_rows.append(current_row)
                    current_row = []
                else:
                    current_row.append(cell_val)
            elif ch in ("\r", "\n"):
                if current_row:
                    current_row.append("".join(token))
                    token.clear()
                elif token:
                    _flush_table()
                    line = html.escape("".join(token).strip())
                    token.clear()
                    body.append(f"<p>{line or '&nbsp;'}</p>")
                elif not table_rows:
                    body.append("<p>&nbsp;</p>")
            elif ch == "\x0c":
                _flush_table()
                body.append('<div class="page-break"></div>')
            elif ord(ch) >= 0x20 or ch == "\t":
                token.append(ch)

        if current_row:
            table_rows.append(current_row)
        _flush_table()
        if token:
            body.append(f"<p>{html.escape(''.join(token).strip())}</p>")

        content = "\n".join(body) or "<p>&nbsp;</p>"
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>{_BASE_CSS}</style></head><body>{content}</body></html>"
        )

    def word_to_pdf(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Convert a `.docx` or legacy `.doc` Word document to `.pdf` completely offline."""
        if not input_path or not os.path.isfile(input_path):
            msg = (
                self.language_manager.get("op_input_file_not_exist", "Input file does not exist")
                if self.language_manager
                else "Input file does not exist"
            )
            return False, msg

        lower_path = str(input_path).lower()
        if not lower_path.endswith((".docx", ".doc")):
            return False, "Only .docx and .doc Word documents are supported."

        try:
            import pymupdf
        except ImportError as exc:
            return False, f"Missing dependency for Word to PDF conversion: {exc}"

        try:
            self.update_progress(10)
            with open(input_path, "rb") as fh:
                magic = fh.read(16)

            is_zip_docx = magic.startswith(b"PK\x03\x04")
            is_ole2_doc = magic.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
            is_rtf = magic.lstrip().startswith(b"{\\rtf")
            is_html = b"<html" in magic.lower() or b"<!doctype" in magic.lower()

            if is_zip_docx or (lower_path.endswith(".docx") and not is_ole2_doc):
                import docx  # noqa: F401

                html_doc = self._docx_to_html(input_path)
            elif is_ole2_doc:
                # High-fidelity local LibreOffice conversion when available; otherwise pure-Python OLE2 fallback.
                if self._convert_doc_with_libreoffice(input_path, output_path):
                    self.update_progress(100)
                    msg = (
                        self.language_manager.get(
                            "op_word_to_pdf_success", "Word document converted to PDF: {output_path}"
                        )
                        if self.language_manager
                        else "Word document converted to PDF: {output_path}"
                    )
                    return True, msg.format(output_path=output_path)

                with open(input_path, "rb") as fh:
                    raw_bytes = fh.read()
                extracted = self._extract_msdoc_text(raw_bytes)
                html_doc = self._doc_text_to_html(extracted)
            elif is_rtf:
                with open(input_path, "rb") as fh:
                    raw_bytes = fh.read()
                plain = self._rtf_to_plain_text(raw_bytes)
                paras = "".join(
                    f"<p>{html.escape(line) or '&nbsp;'}</p>" for line in plain.splitlines()
                )
                html_doc = (
                    "<!doctype html><html><head><meta charset='utf-8'>"
                    f"<style>{_BASE_CSS}</style></head><body>{paras or '<p>&nbsp;</p>'}</body></html>"
                )
            elif is_html:
                with open(input_path, "r", encoding="utf-8", errors="replace") as fh:
                    html_doc = fh.read()
            else:
                return False, "Unrecognized Word document format."

            if self._cancel_requested:
                msg = (
                    self.language_manager.get("op_cancelled", "Operation cancelled by user")
                    if self.language_manager
                    else "Operation cancelled by user"
                )
                return False, msg

            self.update_progress(60)

            def _write_pdf(tmp_path: str):
                mediabox = pymupdf.paper_rect("a4")
                where = mediabox + (54, 54, -54, -54)
                writer = pymupdf.DocumentWriter(tmp_path)
                try:
                    story = pymupdf.Story(html=html_doc)
                    more = 1
                    while more:
                        if self._cancel_requested:
                            raise InterruptedError("Operation cancelled by user")
                        device = writer.begin_page(mediabox)
                        more, _ = story.place(where)
                        story.draw(device, None)
                        writer.end_page()
                finally:
                    writer.close()

            if self._atomic_write_via_path is not None:
                self._atomic_write_via_path(output_path, _write_pdf)
            else:
                parent = os.path.dirname(output_path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                _write_pdf(output_path)

            self.update_progress(100)
            msg = (
                self.language_manager.get("op_word_to_pdf_success", "Word document converted to PDF: {output_path}")
                if self.language_manager
                else "Word document converted to PDF: {output_path}"
            )
            return True, msg.format(output_path=output_path)
        except InterruptedError:
            msg = (
                self.language_manager.get("op_cancelled", "Operation cancelled by user")
                if self.language_manager
                else "Operation cancelled by user"
            )
            return False, msg
        except Exception as exc:
            self.logger.error(f"Word to PDF conversion failed: {exc}", exc_info=True)
            msg = (
                self.language_manager.get("op_word_to_pdf_failed", "Word to PDF conversion failed: {error}")
                if self.language_manager
                else "Word to PDF conversion failed: {error}"
            )
            return False, msg.format(error=str(exc))
