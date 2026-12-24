"""
PDF to Excel (.xlsx) Conversion Module for SafePDF
Extracts tables and structured text rows from PDF pages offline via PyMuPDF + openpyxl.
"""

from __future__ import annotations

import os
import re
from typing import Tuple

from SafePDF.logger.logging_config import get_logger

_ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]")
_MULTI_SPACE_SPLIT_RE = re.compile(r"\t+|\s{2,}")


def _clean_cell_text(value) -> str:
    """Normalize PDF table/text cell contents for safe XML/XLSX serialization."""
    if value is None:
        return ""
    text = _ILLEGAL_XML_RE.sub("", str(value))
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def _unique_sheet_title(existing_titles: set[str], candidate: str) -> str:
    """Return a valid Excel worksheet title (<= 31 chars) unique within the workbook."""
    sanitized = re.sub(r"[\\/*?:\[\]]", "_", candidate).strip() or "Sheet"
    title = sanitized[:31]
    if title not in existing_titles:
        existing_titles.add(title)
        return title
    suffix = 2
    while True:
        tag = f"_{suffix}"
        trimmed = f"{sanitized[: 31 - len(tag)]}{tag}"
        if trimmed not in existing_titles:
            existing_titles.add(trimmed)
            return trimmed
        suffix += 1


class PDFToExcelConverter:
    """Convert PDF tables and text into structured Excel (.xlsx) spreadsheets offline."""

    def __init__(self, progress_callback=None, language_manager=None, atomic_write_via_path=None):
        self.progress_callback = progress_callback
        self.language_manager = language_manager
        self._atomic_write_via_path = atomic_write_via_path
        self._cancel_requested = False
        self.logger = get_logger("SafePDF.PDF2Excel")

    def update_progress(self, value: int):
        if self.progress_callback:
            self.progress_callback(value)

    def request_cancel(self):
        self._cancel_requested = True

    def pdf_to_excel(self, input_path: str, output_path: str) -> Tuple[bool, str]:
        """Extract tables or structured text lines from `input_path` PDF into `output_path` (.xlsx)."""
        if not input_path or not os.path.isfile(input_path):
            msg = (
                self.language_manager.get("op_input_file_not_exist", "Input file does not exist")
                if self.language_manager
                else "Input file does not exist"
            )
            return False, msg

        try:
            import pymupdf
            from openpyxl import Workbook
            from openpyxl.styles import Alignment, Font, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError as exc:
            return False, f"Missing dependency for PDF to Excel conversion: {exc}"

        doc = None
        wb = Workbook()
        # Remove default empty sheet once we populate real sheets
        default_sheet = wb.active
        existing_titles: set[str] = set()
        sheets_added = 0
        tables_found = 0

        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="E8EEF5", end_color="E8EEF5", fill_type="solid")
        cell_align = Alignment(vertical="top", wrap_text=True)

        try:
            doc = pymupdf.open(input_path)
            total_pages = max(1, len(doc))

            for page_idx in range(len(doc)):
                if self._cancel_requested:
                    msg = (
                        self.language_manager.get("op_cancelled", "Operation cancelled by user")
                        if self.language_manager
                        else "Operation cancelled by user"
                    )
                    return False, msg

                page = doc[page_idx]
                page_tables = []
                try:
                    finder = page.find_tables()
                    if finder and getattr(finder, "tables", None):
                        page_tables = list(finder.tables)
                except Exception:
                    self.logger.debug(f"Table detection fallback on page {page_idx + 1}", exc_info=True)
                    page_tables = []

                if page_tables:
                    for t_idx, table in enumerate(page_tables):
                        raw_rows = table.extract() or []
                        cleaned_rows = [[_clean_cell_text(c) for c in row] for row in raw_rows if any(row)]
                        if not cleaned_rows:
                            continue
                        tables_found += 1
                        base_name = (
                            f"Page {page_idx + 1}"
                            if len(page_tables) == 1
                            else f"P{page_idx + 1} Table {t_idx + 1}"
                        )
                        ws = wb.create_sheet(title=_unique_sheet_title(existing_titles, base_name))
                        self._populate_worksheet(
                            ws,
                            cleaned_rows,
                            style_header=len(cleaned_rows) > 1,
                            header_font=header_font,
                            header_fill=header_fill,
                            cell_align=cell_align,
                            get_column_letter=get_column_letter,
                        )
                        sheets_added += 1
                else:
                    text = page.get_text("text") or ""
                    lines = [line.strip() for line in text.splitlines() if line.strip()]
                    if lines:
                        rows = []
                        for line in lines:
                            parts = [_clean_cell_text(p) for p in _MULTI_SPACE_SPLIT_RE.split(line)]
                            rows.append([p for p in parts if p] or [_clean_cell_text(line)])
                        ws = wb.create_sheet(title=_unique_sheet_title(existing_titles, f"Page {page_idx + 1}"))
                        self._populate_worksheet(
                            ws,
                            rows,
                            style_header=False,
                            header_font=header_font,
                            header_fill=header_fill,
                            cell_align=cell_align,
                            get_column_letter=get_column_letter,
                        )
                        sheets_added += 1

                self.update_progress(int(((page_idx + 1) / total_pages) * 90))

            if sheets_added > 0:
                wb.remove(default_sheet)
            else:
                default_sheet.title = "Page 1"
                default_sheet.append(["No extractable tables or text found in PDF."])

            if self._atomic_write_via_path is not None:
                self._atomic_write_via_path(output_path, lambda tmp: wb.save(tmp))
            else:
                parent = os.path.dirname(output_path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                wb.save(output_path)

            self.update_progress(100)
            msg = (
                self.language_manager.get(
                    "op_excel_success",
                    "PDF converted to Excel ({tables} table(s), {sheets} sheet(s)) at {output_path}",
                )
                if self.language_manager
                else "PDF converted to Excel ({tables} table(s), {sheets} sheet(s)) at {output_path}"
            )
            return True, msg.format(tables=tables_found, sheets=max(1, sheets_added), output_path=output_path)
        except Exception as exc:
            self.logger.error(f"PDF to Excel conversion failed: {exc}", exc_info=True)
            msg = (
                self.language_manager.get("op_excel_failed", "PDF to Excel conversion failed: {error}")
                if self.language_manager
                else "PDF to Excel conversion failed: {error}"
            )
            return False, msg.format(error=str(exc))
        finally:
            if doc is not None:
                try:
                    doc.close()
                except Exception:
                    pass

    @staticmethod
    def _populate_worksheet(
        ws,
        rows,
        *,
        style_header: bool,
        header_font,
        header_fill,
        cell_align,
        get_column_letter,
    ):
        max_widths = {}
        for r_idx, row in enumerate(rows, start=1):
            ws.append(row)
            for c_idx, val in enumerate(row, start=1):
                cell = ws.cell(row=r_idx, column=c_idx)
                cell.alignment = cell_align
                if style_header and r_idx == 1:
                    cell.font = header_font
                    cell.fill = header_fill
                first_line_len = max((len(part) for part in str(val).splitlines()), default=0)
                max_widths[c_idx] = max(max_widths.get(c_idx, 10), min(50, first_line_len + 3))

        if style_header:
            ws.freeze_panes = "A2"

        for c_idx, width in max_widths.items():
            ws.column_dimensions[get_column_letter(c_idx)].width = width
