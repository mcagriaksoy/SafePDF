"""
PDF/A-2b Archival Helper and Shared Font Utilities for SafePDF.

Applies local PDF/A-2b preparation using PyMuPDF and Pillow without
uploading files or relying on cloud services.
"""

from __future__ import annotations

import os
from typing import Optional
from xml.sax.saxutils import escape as xml_escape


def find_unicode_font_path() -> Optional[str]:
    """Return a system TTF/OTF font path supporting Latin/Turkish/German Unicode, if available."""
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def _build_srgb_icc_bytes() -> Optional[bytes]:
    """Generate an embedded sRGB ICC profile payload using Pillow's ImageCms."""
    try:
        from PIL import ImageCms

        return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    except Exception:
        return None


def _build_pdfa_2b_xmp(title: str, creator: str = "SafePDF", producer: str = "SafePDF (PyMuPDF)") -> str:
    """Build a standard XMP packet declaring PDF/A-2b conformance."""
    safe_title = xml_escape(title or "SafePDF Document")
    safe_creator = xml_escape(creator)
    safe_producer = xml_escape(producer)
    return (
        '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:xmp="http://ns.adobe.com/xap/1.0/" '
        'xmlns:pdf="http://ns.adobe.com/pdf/1.3/">'
        "<pdfaid:part>2</pdfaid:part>"
        "<pdfaid:conformance>B</pdfaid:conformance>"
        f"<xmp:CreatorTool>{safe_creator}</xmp:CreatorTool>"
        f"<pdf:Producer>{safe_producer}</pdf:Producer>"
        "<dc:title><rdf:Alt>"
        f'<rdf:li xml:lang="x-default">{safe_title}</rdf:li>'
        "</rdf:Alt></dc:title>"
        "</rdf:Description>"
        "</rdf:RDF>"
        "</x:xmpmeta>"
        '<?xpacket end="w"?>'
    )


def apply_pdfa_2b(doc, title: Optional[str] = None, source_path: Optional[str] = None) -> None:
    """Prepare an open PyMuPDF Document for PDF/A-2b archival output.

    Steps performed locally:
    1. Reject encrypted PDFs (PDF/A forbids encryption).
    2. Bake annotations and form widgets into static page content.
    3. Subset/embed font programs where supported.
    4. Attach an sRGB ICC OutputIntent in the PDF catalog.
    5. Write PDF/A-2b XMP identification metadata.
    """
    if getattr(doc, "is_encrypted", False):
        raise ValueError("PDF/A archival format does not allow encryption. Unlock the PDF first.")

    # Convert dynamic annotations & form widgets into static content
    doc.bake(annots=True, widgets=True)

    # Subset fonts to keep embedded programs compact and self-contained
    try:
        doc.subset_fonts()
    except Exception:
        pass

    existing_meta = dict(doc.metadata or {})
    resolved_title = (
        (title or "").strip()
        or (existing_meta.get("title") or "").strip()
        or (os.path.splitext(os.path.basename(source_path))[0] if source_path else "")
        or "SafePDF Document"
    )
    existing_meta["title"] = resolved_title
    existing_meta["creator"] = "SafePDF"
    existing_meta["producer"] = "SafePDF (PyMuPDF)"
    doc.set_metadata(existing_meta)

    icc_bytes = _build_srgb_icc_bytes()
    if icc_bytes:
        icc_xref = doc.get_new_xref()
        doc.update_object(icc_xref, "<</N 3>>")
        doc.update_stream(icc_xref, icc_bytes, compress=True)

        oi_xref = doc.get_new_xref()
        doc.update_object(
            oi_xref,
            (
                "<</Type /OutputIntent /S /GTS_PDFA1 "
                "/OutputConditionIdentifier (sRGB IEC61966-2.1) "
                "/Info (sRGB) "
                f"/DestOutputProfile {icc_xref} 0 R>>"
            ),
        )
        doc.xref_set_key(doc.pdf_catalog(), "OutputIntents", f"[{oi_xref} 0 R]")

    xmp_packet = _build_pdfa_2b_xmp(resolved_title)
    doc.set_xml_metadata(xmp_packet)
