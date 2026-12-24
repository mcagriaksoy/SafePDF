# SafePDF Roadmap & TODO

## Packaging, Installer & Distribution (`.exe` / Multi-Platform)
- [ ] **Cross-Platform Embedded OCR (Optional):** Windows already uses built-in `Windows.Media.Ocr` with zero external install; optionally ship portable Tesseract or RapidOCR (`latin`) if zero-dependency offline OCR is also needed on macOS/Linux builds.
- [x] **Windows Context Menu & `--file` CLI Launch:** Add `--file <path>` startup support in `SafePDF/safe_pdf_app.py` and optional Windows Explorer context menu entries ("Open / Compress / Encrypt with SafePDF") in `SafePDF/installer/safepdf.iss`.
- [x] **macOS & Linux Release Artifacts:** Add `macos-latest` (`.dmg`/`.app`) and `ubuntu-latest` (`.deb`/`.tar.gz`) jobs to `.github/workflows/release.yml` and link them on `docs/downloads.html`.
- [ ] **Windows Code Signing (Eliminate SmartScreen Warnings):** Evaluate Azure Artifact Signing (if registered as Gewerbe/Organization in EU), Certum SimplySign OV, or Microsoft Store (`winget` / MSIX) after `v1.2.1` release.
- [ ] **Microsoft Defender False-Positive Check:** Submit new `v1.2.1` Windows artifacts to `microsoft.com/en-us/wdsi/filesubmission` if Defender flags any heuristics after release.

## New SafePDF Tools & Features
- [x] **Metadata Wipe / Privacy Sanitizer:** One-click tool to strip PDF author, creator, producer, timestamps, XMP metadata, and embedded annotations/comments locally.
- [x] **Visual PNG Signature / Stamp:** Allow placing a transparent PNG signature or image stamp onto a chosen PDF page position (complementing text watermarking).
- [x] **Visual Page Organizer (Reorder / Delete Pages):** Thumbnail grid preview for dragging/reordering pages and deleting selected pages before saving.
- [x] **PDF Decrypt (Unlock) & Permanent Redaction:** Remove password protection (with known password) and permanently redact selected text/regions.
- [x] **Searchable OCR PDF & PDF/A-2b Archival Export:** Embed local Unicode invisible OCR text layers onto PDF pages and export archival PDF/A-2b documents with sRGB OutputIntent and XMP metadata.
- [x] **Page Numbers, Flatten PDF & Crop Margins:** Stamp formatted page numbers, permanently flatten annotations/AcroForm fields, and trim outer margins in millimetres.

## Website (`docs/`)
- [ ] **Contact & B2B Quote Form Upgrade (Optional):** Replace Formspree in `docs/contact.html` with a Cloudflare Worker + Resend + Turnstile endpoint to remove the 50/month submission cap and block bot spam.
