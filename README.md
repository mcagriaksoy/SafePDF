<p align="center">
  <img src="SafePDF/assets/icon.png" width="112" alt="SafePDF Logo" />
</p>

<h1 align="center">SafePDF</h1>

<p align="center">
  <strong>A fast, lightweight, 100% offline desktop PDF toolkit for Windows, macOS, and Linux.</strong><br/>
  Process PDF files locally — your documents never leave your device.
</p>

<p align="center">
  <a href="https://github.com/mcagriaksoy/SafePDF/releases/latest">
    <img src="https://img.shields.io/github/v/release/mcagriaksoy/SafePDF?style=flat-square&logo=github&color=e11d48&label=Release" alt="Latest Release" />
  </a>
  <a href="https://github.com/mcagriaksoy/SafePDF/releases">
    <img src="https://img.shields.io/github/downloads/mcagriaksoy/SafePDF/total?style=flat-square&logo=github&color=1e293b&label=Downloads" alt="Total Downloads" />
  </a>
  <a href="https://github.com/mcagriaksoy/SafePDF/issues">
    <img src="https://img.shields.io/github/issues/mcagriaksoy/SafePDF?style=flat-square&logo=github&color=475569&label=Issues" alt="Open Issues" />
  </a>
  <a href="#license">
    <img src="https://img.shields.io/github/license/mcagriaksoy/SafePDF?style=flat-square&color=e11d48&label=License" alt="GPL-3.0 License" />
  </a>
  <a href="https://github.com/mcagriaksoy/SafePDF/stargazers">
    <img src="https://img.shields.io/github/stars/mcagriaksoy/SafePDF?style=flat-square&logo=github&color=1e293b&label=Stars" alt="GitHub Stars" />
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%2F%2011-1e293b?style=flat-square&logo=windows&logoColor=white" alt="Windows 10 / 11" />
  <img src="https://img.shields.io/badge/macOS-Supported-1e293b?style=flat-square&logo=apple&logoColor=white" alt="macOS" />
  <img src="https://img.shields.io/badge/Linux-Supported-1e293b?style=flat-square&logo=linux&logoColor=white" alt="Linux" />
  <img src="https://img.shields.io/badge/Python-3.8%2B-1e293b?style=flat-square&logo=python&logoColor=white" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/Processing-100%25%20Offline-12b76a?style=flat-square" alt="100% Offline Processing" />
  <a href="https://safepdf.de/">
    <img src="https://img.shields.io/badge/Website-safepdf.de-e11d48?style=flat-square" alt="SafePDF Website" />
  </a>
</p>

**SafePDF** is a free, open-source desktop app for Windows, macOS and Linux. It compresses, splits, merges, organizes, signs, converts, encrypts, wipes metadata from, and redacts PDFs entirely on your own device — your sensitive documents never leave your computer.

<p align="center">
  <a href="https://github.com/mcagriaksoy/SafePDF/releases/latest">
    <img src="https://img.shields.io/badge/Download-Windows_Installer-e11d48?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows Installer" />
  </a>
  <a href="https://safepdf.de/downloads.html">
    <img src="https://img.shields.io/badge/All_Downloads-safepdf.de-1e293b?style=for-the-badge" alt="All Downloads" />
  </a>
  <a href="https://github.com/mcagriaksoy/SafePDF/issues">
    <img src="https://img.shields.io/badge/Report-Issue-475569?style=for-the-badge&logo=github&logoColor=white" alt="Report Issue" />
  </a>
</p>

## Why SafePDF?

**100% Offline** - No cloud uploads, no internet required  
**Fast & Lightweight** - Operations run directly on your device  
**Privacy First** - Ideal for sensitive documents (legal, healthcare, financial)  
**Multi-language** - English, German, Turkish support

> **Read more:** [The Security Concerns of Online PDF Tools](https://medium.com/dev-genius/the-untold-security-concerns-of-online-pdf-editing-tools-6ee1d83facd6)

![SafePDF v1.2.X Pro & B2B](gumroad_assets/gumroad-cover-1280x720.png)

## Demo Video

Watch the walkthrough on YouTube: [SafePDF: An Offline PDF Toolkit](https://www.youtube.com/watch?v=ANb1FlL0qdk)

[![SafePDF: An Offline PDF Toolkit](https://img.youtube.com/vi/ANb1FlL0qdk/hqdefault.jpg)](https://www.youtube.com/watch?v=ANb1FlL0qdk)

## What's New in v1.2.6

- **Upgraded PDF Compression (`compress`) & Grayscale / Text-Safe Modes:** Added image-downsampling optimization for scanned PDFs plus **Grayscale** and **Keep text selectable** toggles, clearer preset labels, and file-size preview.
- **Upgraded Image to PDF (`jpg_to_pdf`):** Automatic EXIF rotation fix, **Page Size & Fit** (`Auto A4`, portrait/landscape, original), **Page Margins**, **Quality** presets, and a reorderable image queue.
- **Remove Blank Pages (`remove_blank_pages`):** Locally detects and strips empty digital pages and blank duplex-scanned sheets (`strict`, `standard`, `aggressive`).
- **Operations Quick Search & Unlocked Operations Tab:** Browse and search all PDF tools right from startup without choosing a file first.
- **Compare PDFs Integration (DiffAnyDoc):** Companion shortcut to launch locally installed **DiffAnyDoc** (`diffanydoc.com`) for side-by-side PDF comparison.
- **Minimal Vector Icon & Open-Core Build Architecture:** New crisp vector icon (`icon.svg`) and optional compiled `safepdf_pro` extension support.

## What's New in v1.2.5

- **Searchable OCR PDF & Archival PDF/A-2b:** Embed an invisible Unicode selectable text layer directly onto scanned PDF pages (`Windows.Media.Ocr` or local `Tesseract`) and convert PDFs locally into archival **PDF/A-2b** (`sRGB OutputIntent` + XMP metadata + embedded fonts).
- **Page Numbers, Flatten PDF & Crop Margins:** Stamp formatted page numbers, permanently bake annotations & AcroForm fields into page graphics, and trim whitespace/scanner borders in millimetres.
- **macOS & Linux Release Packages:** Automated native macOS `.dmg` (`.app`) and Linux `.deb` / `.tar.gz` bundles built alongside Windows releases.
- **1-Run Pro Free Trial & Updated Plans:** Try any Pro tool once locally before upgrading, with Monthly, Annual, Lifetime (no subscription), and B2B Team plans.

## What's New in v1.2.4

- **Visual Page Organizer:** Thumbnail grid editor to reorder pages, rotate individual sheets, and delete unwanted pages losslessly offline.
- **Visual PNG Signature & Stamp:** Place transparent PNG signatures or company seals onto chosen pages with position, size, and opacity controls.
- **Windows Explorer Integration & CLI `--file` Launch:** Optional *"Open with SafePDF"* right-click menu entry and direct file pre-loading via `--file` / drag onto executable.
- **Privacy & Workflow Preferences:** Persistent **Default Output Folder**, **Strict Offline / Air-Gapped Mode**, **Zero-Trace on Exit**, **Auto-Open Output**, and **Reduce Motion**.
- **Privacy Suite & UI Polish:** **Metadata Wipe**, **Unlock PDF**, **Permanent Redaction (PRO)**, File-first workflow with hover loupe magnifier, DPI-aware Dark Mode, and redesigned 2-column Help tab.

## What's New in v1.2.0

- **Offline Pro & B2B Licensing (Ed25519):** 100% offline asymmetric license verification (`pro_annual`, `pro_lifetime`, `b2b_team`, `b2b_enterprise`) with zero telemetry or network calls.
- **New Pro/B2B PDF Workflows:** AES-256 PDF Encryption, Text Watermarking, Unlimited OCR Scan, Batch Processing (2+ files), and background **Watch Folder** automation.
- **Enterprise Silent Deployment:** Automatic license discovery in user (`~/.safepdf/license.key`, `%APPDATA%\SafePDF\license.key`) and system directories (`C:\ProgramData\SafePDF\license.key`, `/etc/safepdf/license.key`), plus `--activate-key` CLI and Inno Setup `/LICENSEKEY=` support.
- **Refreshed Desktop UI:** 5-column operation grid, top-right Notification Center 🔔, Settings shortcut ⚙, License/B2B profile pill, Preview filename indicator & 🔍 Magnifier modal, and a local 4-step offline guide.

## Features

**Free (Unlimited Single-File Tools):**
- **Compress** - Reduce PDF file size with quality control
- **Split** - Separate PDFs by pages or custom ranges
- **Merge** - Combine two PDF files into one
- **Convert to Images / JPG to PDF** - Export PDF pages as JPG or create PDFs from images
- **Rotate** - Rotate pages (90°, 180°, 270°)
- **Repair** - Fix corrupted PDF files
- **Visual Page Organizer, PNG Signature, Page Numbers, Flatten, Crop & PDF/A-2b** - Complete local page editing and archival preparation
- **Convert to Word / Extract Text / Extract Info / Metadata Wipe** - Export DOCX, plain text, PDF metadata, or scrub hidden XMP data

**Pro & B2B:**
- **Batch Processing** - Process multiple PDFs at once
- **Ultra Compression, Searchable OCR PDF & PDF/A-2b** - Maximum quality compression and local Windows OCR / Tesseract OCR
- **AES-256 Encryption, Permanent Redaction & Watermark** - Password-protect, permanently erase sensitive text, or stamp PDFs locally
- **Watch Folder** - Auto-compress newly dropped PDFs in a monitored directory

**Interface Features:**
- Drag & drop file selection with live PDF preview & 🔍 magnifier zoom
- In-app Notification Center & real-time progress tracking
- Multi-language UI (English, German, Turkish)
- Light and dark themes
- Native window frame with a compact, modern layout

## Pro & B2B Licensing (100% Offline, No Forced Subscription)

Core single-file PDF tools are free and open source under GPL-3.0. Optional Pro & B2B licenses unlock batch processing, AES-256 encryption, permanent redaction, watermarking, unlimited searchable OCR PDF/A, and Watch Folder automation — verified completely offline using **Ed25519** cryptographic signatures:

> **Year-End Launch (35% OFF all plans with code `M5MFG8Y`, auto-applied via the links below):**

- **Pro Monthly (€2.59 / mo, was €3.99):** [Get Pro Monthly (-35%) on Gumroad](https://safepdf.gumroad.com/l/month/M5MFG8Y)
- **Pro Annual (€16.24 / yr, was €24.99):** [Get Pro Annual (-35%) on Gumroad](https://safepdf.gumroad.com/l/annual/M5MFG8Y)
- **Pro Lifetime (€32.49, was €49.99, no subscription, never expires):** [Get Pro Lifetime (-35%) on Gumroad](https://safepdf.gumroad.com/l/lifetime/M5MFG8Y)
- **B2B Office & Team (From €64.35 with `M5MFG8Y`, was €99+):** Multi-seat packs, organization badge, silent IT deployment (`C:\ProgramData\SafePDF\license.key` or `/etc/safepdf/license.key`), CLI activation (`safepdf --activate-key "SPDF-..."`), VAT invoices, and Inno Setup `/LICENSEKEY=` support — [Request via Contact](https://safepdf.de/contact.html).

## Quick Start

### Option 1: Download Installer or Package (Recommended)
1. Download the latest release from [Releases](https://github.com/mcagriaksoy/SafePDF/releases/) or [safepdf.de/downloads.html](https://safepdf.de/downloads.html):
   - **Windows:** `SafePdf_v<version>_iwin64.exe` (installer) or `SafePdf_v<version>_portable_win64.exe` (portable)
   - **macOS:** `SafePdf_v<version>_macos_arm64.dmg`
   - **Linux:** `SafePdf_v<version>_linux_amd64.deb` or `SafePdf_v<version>_linux_x86_64.tar.gz`
2. Install or extract the package for your system and launch **SafePDF** (Linux/macOS users can also install via PyPI or source below)

### Option 2: Install from PyPI

**Requirements:**
- Python 3.8+
- pip

**Installation:**
```bash
# Install from PyPI
pip install SafePDF

# Optional extras
# OCR support: pip install "SafePDF[ocr]"
# All optional extras: pip install "SafePDF[full]"

# Run the app
safepdf
```

### Option 3: Run from Source

**Requirements:**
- Python 3.8+ with `venv`
- pip
- On Linux, Tk is also required (for Debian/Ubuntu: `sudo apt install python3-tk`)

```bash
# Clone the repository
git clone https://github.com/mcagriaksoy/SafePDF.git
cd SafePDF

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install core dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# Optional extras
# OCR support: pip install ".[ocr]"
# All optional extras: pip install ".[full]"

# Run the application
python run_safe_pdf.py
```

> **Troubleshooting:** If you get `ModuleNotFoundError` (for example `No module named 'pypdfium2'`), the system Python is being used instead of the project virtual environment. Activate the venv first (`source .venv/bin/activate`) or run `.venv/bin/python run_safe_pdf.py`. The `safepdf` command installed by `pip`/`pipx` may point to a separate installation, so run the source checkout explicitly when testing local changes.

**OCR note:** OCR uses Tesseract. Install the Python extra with `SafePDF[ocr]` and make sure the Tesseract OCR application is installed on your system as well.

## How to Use

1. **Select Operation** - Choose what you want to do (compress, split, merge, etc.)
2. **Select File** - Drag & drop your PDF or click to browse
3. **Adjust Settings** - Configure operation-specific options
4. **Execute** - Click to process your file
5. **View Results** - See output and open the processed file

## Development

### Project Structure
```
SafePDF/
├── SafePDF/
│   ├── assets/         # Icons and operation graphics
│   ├── ctrl/           # Controllers
│   ├── installer/      # Inno Setup / InstallForge scripts (Windows)
│   ├── licensing/      # Offline Ed25519 Pro & B2B license verifier
│   ├── logger/         # Logging
│   ├── ops/            # PDF operations & Watch Folder service
│   ├── test/           # Test suite
│   ├── text/           # Localized UI content (en, de, tr)
│   └── ui/             # User interface
├── docs/               # Marketing website (safepdf.de)
├── img/                # README screenshots
├── scripts/            # CI/release build helpers
├── run_safe_pdf.py     # Main launcher
└── requirements.txt    # Dependencies
```

### Website

The marketing site lives in [`docs/`](docs/) and is published at [safepdf.de](https://safepdf.de). It is plain HTML, CSS and JavaScript with no build step:

```bash
cd docs
python3 -m http.server 8000
# open http://localhost:8000
```

The homepage and the converter pages are also available in German ([`docs/de/`](docs/de/)) and Turkish ([`docs/tr/`](docs/tr/)). Language switching uses real, static URLs so search engines index each language separately — no client-side machine translation.

### Releasing

Releases are driven by version tags. The version in [`SafePDF/__init__.py`](SafePDF/__init__.py) (`__version__`) is the single source of truth and **must match the tag**.

```bash
# 1. Bump __version__ in SafePDF/__init__.py (and SafePDF/version.txt)
# 2. Commit, then create and push a matching tag
git tag v1.2.0
git push origin v1.2.0
```

Pushing a `v*` tag triggers two GitHub Actions workflows:

- **[`release.yml`](.github/workflows/release.yml)** — verifies the tag matches `__version__`, builds the Windows portable executable with PyInstaller, packages the per-user installer with Inno Setup ([`SafePDF/installer/safepdf.iss`](SafePDF/installer/safepdf.iss)), and publishes a GitHub Release with `SafePdf_v<version>_iwin64.exe` and `SafePdf_v<version>_portable_win64.exe`.
- **[`publish-pypi.yml`](.github/workflows/publish-pypi.yml)** — publishes the sdist and wheel to PyPI (Trusted Publishing), which is how Linux and macOS users get SafePDF via `pip install SafePDF`.

Each released executable is also given a signed **build-provenance attestation** (via `actions/attest-build-provenance`). Anyone can verify that a downloaded file was produced by this repository's release workflow:

```bash
gh attestation verify SafePdf_v1.2.0_iwin64.exe --repo mcagriaksoy/SafePDF
```

Build the Windows artifacts locally with:

```bash
pip install -r requirements.txt pyinstaller
python scripts/build_windows.py           # -> SafePDF/dist/SafePdf_v<version>_portable_win64.exe
# then compile the installer with Inno Setup's ISCC.exe and SafePDF/installer/safepdf.iss
```

The legacy InstallForge flow (`python SafePDF/build_installer.py`) still works for local Windows builds that use InstallForge.

### Contributing

Contributions are welcome! Please:
- Report bugs via [Issues](https://github.com/mcagriaksoy/SafePDF/issues)
- Submit pull requests for improvements
- Follow existing code style

## Support

- **Website:** [safepdf.de](https://safepdf.de) · [Deutsch](https://safepdf.de/de/) · [Türkçe](https://safepdf.de/tr/)
- **Guides:** [Offline PDF tools](https://safepdf.de/offline-pdf-tools.html) · [Secure PDF processing](https://safepdf.de/secure-pdf-processing.html)
- **Companion Tool (Compare PDF/Word offline):** [DiffAnyDoc](https://diffanydoc.com/) ([GitHub](https://github.com/mcagriaksoy/DiffAnyDoc))
- **Email:** [info@safepdf.de](mailto:info@safepdf.de)
- **Bug reports & feature requests:** [GitHub Issues](https://github.com/mcagriaksoy/SafePDF/issues)

## License

Released under [GPL-3.0](/LICENSE) by [@mcagriaksoy](https://github.com/mcagriaksoy).

## Support the Project

<a href="https://www.buymeacoffee.com/mcagriaksoy">
  <img src="https://img.shields.io/badge/-buy_me_a%C2%A0coffee-gray?logo=buy-me-a-coffee" alt="Buy Me A Coffee">
</a>

---

Made for privacy-conscious users

