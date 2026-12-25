# Changelog

All notable changes to SafePDF are documented in this file.

## [1.2.6] - 2026-12-25

### Highlights
- **PDF Compression Upgrade (`compress`):** Added image-downsampling optimization via PyMuPDF for dramatic size savings on scanned PDFs, plus **Grayscale** (`--grayscale`) and **Keep text selectable** (`--preserve-text`) options, clearer preset labels, and file-size preview.
- **Image to PDF Upgrade (`jpg_to_pdf`):** Added automatic EXIF orientation correction, **Page Size & Fit** (`auto_a4`, `a4_portrait`, `a4_landscape`, `original`), **Page Margins** (`none`, `small`, `standard`), **Image Quality** presets, and a reorderable multi-image list (`--page-size`, `--margin`, `--jpg-quality`).
- **New Operation — Remove Blank Pages (`remove_blank_pages`):** Automatically detects and removes empty digital pages and blank duplex-scanned sheets locally (`strict`, `standard`, `aggressive`, CLI `--blank-sensitivity`).
- **Operations Quick Search & Unlocked Flow:** Added a live search bar at the top of the Operations tab and unlocked the Operations view before file selection so users can browse all tools immediately.
- **Compare PDFs Integration (DiffAnyDoc):** Added a transparent `Compare PDFs (APP ↗)` card, Help tab shortcut, and site links to launch locally installed DiffAnyDoc (or open an offline-safe info dialog).
- **Minimal Vector Icon, Open-Core Separation & UX Fixes:** Redesigned minimal `icon.svg`/`icon.png`/`icon.ico`, separated `safepdf_pro` extension hooks (`pro_bridge`), improved `Ultra (Pro)` lock clarity (`🔒` + clickable `PRO` badge), improved wrapped license-key pasting, added update release links, and localized the top-right Free Plan pill (`EN`/`DE`/`TR`).

**Full Changelog**: https://github.com/mcagriaksoy/SafePDF/compare/v1.2.5...v1.2.6

## [1.2.5] - 2026-12-24

- Searchable OCR PDF & Archival PDF/A-2b (`Windows.Media.Ocr` + local `Tesseract`)
- Page Numbers, Flatten PDF & Crop Margins
- Offline PDF-to-Excel, PDF-to-PowerPoint & Word-to-PDF converters (including pure-Python `.doc` support)
- Native macOS `.dmg` and Linux `.deb` / `.tar.gz` release packages
- Multi-file Pro batch processing, headless CLI `--cli`, lazy tab loading, and 1-run Pro trial
