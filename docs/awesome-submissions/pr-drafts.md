# SafePDF — PR Başlık, Açıklama Taslakları ve Maintainer Soru-Cevap Notları

> Tüm PR metinleri kısa, teknik, abartısız ve doğrudan repodaki koda dayalıdır. Üst akış (upstream) repolara gitmeden önce her PR şablonunda (`PULL_REQUEST_TEMPLATE.md`) istenen zorunlu kutucuklar ayrıca işaretlenmelidir `[DOĞRULA]`.

---

## 1. Repo Bazlı PR Taslakları

### 1.1 `py-pdf/awesome-pdf`
- **PR Başlığı:** `Add SafePDF (GPL-3.0 local Python/Tkinter PDF toolkit)`
- **PR Açıklaması:**
  > Adds [SafePDF](https://github.com/mcagriaksoy/SafePDF) (`v1.2.5`, GPL-3.0), a cross-platform Python/Tkinter desktop PDF toolkit built on `PyMuPDF`, `PyPDF2`, `pypdfium2`, and `python-docx`.
  > It performs 18 single-file operations locally without uploading documents (compression, merge/split, Word/JPG/TXT export, page organization, metadata sanitization, PNG signing, flattening, and PDF/A-2b), with prebuilt releases for Windows, macOS (arm64), and Linux plus optional CLI flags.
  > Optional Pro features (local OCR via Windows OCR/Tesseract, AES-256, watermarking, redaction, batch queue) unlock via offline Ed25519 signature checks with zero telemetry.

---

### 1.2 `karllhughes/awesome-pdf`
- **PR Başlığı:** `Add SafePDF to tools list`
- **PR Açıklaması:**
  > Adds [SafePDF](https://github.com/mcagriaksoy/SafePDF), an open-source (`GPL-3.0`) desktop PDF utility written in Python for Windows, macOS, and Linux.
  > All PDF processing runs locally using `PyMuPDF`, `PyPDF2`, and `pypdfium2` — covering compression, merge/split, format conversions, repair, metadata wiping, and PDF/A-2b export without server uploads or user accounts.

---

### 1.3 `OneOffTech/awesome-pdf`
- **PR Başlığı:** `Add SafePDF desktop PDF toolkit`
- **PR Açıklaması:**
  > Adds [SafePDF](https://github.com/mcagriaksoy/SafePDF) (`v1.2.5`, GPL-3.0), a cross-platform desktop application in Python/Tkinter for local PDF manipulation.
  > Core capabilities include single-file compression, conversion (DOCX/JPG/TXT/PDF-A), repair, page organization, and metadata sanitization, distributed as native desktop installers and Python package source.

---

### 1.4 `pluja/awesome-privacy`
- **PR Başlığı:** `Add SafePDF - local-first open-source PDF toolkit`
- **PR Açıklaması:**
  > Adds [SafePDF](https://github.com/mcagriaksoy/SafePDF) (`GPL-3.0`), a local desktop PDF toolkit for Windows, macOS, and Linux designed as a privacy-preserving replacement for cloud upload PDF websites.
  > All file operations and OCR (built-in `Windows.Media.Ocr` on Windows or local `tesseract-ocr`) run strictly on-device with zero telemetry or accounts; the only optional network request is the GitHub Releases update check, which is disabled in **Strict Offline Mode** (`strict_offline`).
  > Source code is GPL-3.0 with 18 core tools unlocked by default; optional batch/Pro workflows use offline Ed25519 license verification without contacting any licensing server.

---

### 1.5 `DataDaoDe/awesome-foss-apps`
- **PR Başlığı:** `Add SafePDF (GPL-3.0 cross-platform PDF toolkit)`
- **PR Açıklaması:**
  > Adds [SafePDF](https://github.com/mcagriaksoy/SafePDF) (`v1.2.5`, GPL-3.0), a cross-platform desktop PDF utility built with Python and Tkinter with prebuilt packages for Windows, macOS, and Linux.
  > Core PDF operations (compress, merge, split, convert, metadata wipe, repair, organize, PDF/A-2b) run entirely offline on the user's machine.

---

## 2. Maintainer Sorularına Hazır Yanıt Notları (Faktüel)

### S1: "Uygulamada ücretli Pro/B2B katmanı var; bu liste için tamamen ücretsiz/FOSS şartına uygun mu?"
- **Dürüst Teknik Yanıt:**
  > The entire application source code in the repository is licensed under `GPL-3.0` (`LICENSE`), and 18 core single-file tools (compress, merge, split, JPG/Word/TXT export, rotate, repair, metadata sanitize, unlock, organize, PNG sign, page numbers, flatten, crop, and PDF/A-2b) are unlocked out of the box without any key or account. Optional Pro features (multi-file batch queue, local OCR, AES-256 encryption, watermark, watch folder, redaction) are gated by an **offline Ed25519 key** (`SafePDF/licensing/license_manager.py`) — there is no license server, no DRM phone-home, and no telemetry.
- *Not:* Maintainer kuralları "uygulamada herhangi bir ücretli özellik/upsell kesinlikle olamaz" diyorsa zorlamayın; saygıyla kapatın.

### S2: "Gerçekten %100 çevrimdışı mı? Arka planda güncelleme veya analitik isteği var mı?"
- **Dürüst Teknik Yanıt:**
  > PDF file processing (`SafePDF/ops/`) and Ed25519 license checks (`SafePDF/licensing/license_manager.py`) make **zero network calls**. By default (`update_frequency = "daily"`), the GUI performs a non-blocking update check against GitHub Releases via `PyGitHub` (`SafePDF/ui/safe_pdf_ui.py` & `SafePDF/ops/updates.py`). Enabling **Strict Offline Mode** (`strict_offline = True`) or setting update cadence to `manual` disables even GitHub API update checks (`SafePDF/ctrl/safe_pdf_controller.py`).
- **Web sitesi (`safepdf.de`) sorulursa:**
  > Note that the marketing website (`safepdf.de`, `docs/head.js`) uses Cookiebot consent management (default denied) and web analytics scripts (`GTM` / `Cloudflare Web Analytics`), while the desktop application itself contains no telemetry or analytics SDKs. That's why our PR links directly to the GitHub repository.

### S3: "OCR buluta mı gönderiyor yoksa yerel mi?"
- **Dürüst Teknik Yanıt:**
  > OCR (`SafePDF/ops/pdf_ocr.py`) runs 100% locally using either the built-in Windows OCR engine (`Windows.Media.Ocr` via `winrt` on Windows) or local `tesseract-ocr` (`pytesseract` on Linux/macOS). No external OCR endpoints exist.

### S4: "Hangi dosya türleri / platformlar destekleniyor ve neden Python?"
- **Dürüst Teknik Yanıt:**
  > SafePDF targets desktop end users on Windows (`iwin64.exe`, `portable_win64.exe`), macOS (`macos_arm64.dmg`), and Linux (`amd64.deb`, `x86_64.tar.gz`) via `.github/workflows/release.yml`, as well as Python `>=3.8` source/CLI users (`safepdf --file ... --operation ...`). Python + Tkinter keeps dependencies inspectable and packaging cross-platform.
