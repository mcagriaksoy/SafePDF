# SafePDF — Doğrulanmış Teknik Bilgi Fişi (Fact Sheet)

> Bu doküman yalnızca bu repodaki gerçek dosyalara dayanarak hazırlanmıştır. Repoda doğrudan doğrulanamayan veya dış kaynaklarda (upstream repo / mağaza / PyPI) kontrol edilmesi gereken maddeler `[DOĞRULA]` etiketiyle işaretlenmiştir.

## 1. Temel Kimlik ve Lisans

| Alan | Doğrulanmış Değer | Kanıt (Dosya Yolu) |
| --- | --- | --- |
| Proje Adı | **SafePDF** (UI pencere başlığı: `SafePDF™ - An Offline PDF Toolkit`) | `setup.py`, `SafePDF/ui/safe_pdf_ui.py` |
| Güncel Sürüm | `1.2.5` | `SafePDF/__init__.py` (`__version__ = "1.2.5"`), `.github/workflows/release.yml` |
| Lisans (Kaynak Kod) | **GNU General Public License v3.0** (`GPL-3.0`) | `LICENSE` (satır 1–45), `README.md` (satır 275) |
| Ticari / Paket Modeli | Açık kaynak çekirdek (GPL-3.0, 18 tekil PDF işlemi ücretsiz) + isteğe bağlı **Pro / B2B** özellikleri (çevrimdışı Ed25519 lisans anahtarı ile açılır; 1 kez yerel Pro deneme hakkı mevcut) | `SafePDF/ctrl/safe_pdf_controller.py`, `SafePDF/licensing/license_manager.py`, `README.md` |
| Ana Repo URL (Kanonik) | `https://github.com/mcagriaksoy/SafePDF` *(Not: `setup.py` satır 18'de küçük harfli `https://github.com/mcagriaksoy/safepdf` yazıyor)* | `setup.py`, `README.md` |
| Web Sitesi | `https://safepdf.de` | `docs/head.js`, `README.md` |
| Dil ve Arayüz Çatısı | Python (`>=3.8` in `setup.py`; badge `3.9+` in `README.md`), Tkinter + `tkinterdnd2` sürükle-bırak masaüstü GUI ve CLI argüman desteği | `setup.py`, `SafePDF/safe_pdf_app.py`, `README.md` |
| CLI Giriş Noktası | `safepdf=SafePDF.safe_pdf_app:main` (`--file`, `--operation`, `--activate-key`, konumsal dosya argümanları) | `setup.py`, `SafePDF/safe_pdf_app.py` |

---

## 2. Desteklenen Platformlar ve Dağıtım Paketleri

`.github/workflows/release.yml` yapılandırmasına göre v1.2.5 sürüm çıktıları:

| Platform | Üretilen Paket / Kurulum Yöntemi | Kanıt |
| --- | --- | --- |
| **Windows (x64)** | Kurulum: `SafePdf_v1.2.5_iwin64.exe` / Taşınabilir: `SafePdf_v1.2.5_portable_win64.exe` | `.github/workflows/release.yml`, `README.md` |
| **macOS** | `SafePdf_v1.2.5_macos_arm64.dmg` (Apple Silicon arm64) — *Intel x86_64/Rosetta 2 uyumluluğu `[DOĞRULA]`* | `.github/workflows/release.yml` |
| **Linux** | `SafePdf_v1.2.5_linux_amd64.deb` ve `SafePdf_v1.2.5_linux_x86_64.tar.gz` | `.github/workflows/release.yml` |
| **PyPI / Kaynak Kod** | `pip install SafePDF` veya `pip install "SafePDF[ocr]"` — *PyPI üzerindeki canlı sürümün `1.2.5` ile senkron olup olmadığı `[DOĞRULA]`* | `README.md`, `setup.py` |
| **Kod İmzalama / SmartScreen / Gatekeeper** | Build provenance attestation CI workflow içinde tanımlı; Windows Authenticode veya Apple Developer ID notarization durumu `[DOĞRULA]` | `.github/workflows/release.yml` |

---

## 3. Doğrulanmış PDF Yetenekleri (23 İşlem)

`SafePDF/ctrl/safe_pdf_controller.py` içinde tanımlanan işlemler:

### Ücretsiz Çekirdek İşlemler (18 İşlem)
1. **Compress** (`compress`) — PDF boyut küçültme
2. **Split** (`split`) — Sayfa aralığı / sayfa bölme
3. **Merge** (`merge`) — Çoklu PDF birleştirme (ücretsiz sürümde tekil iş akışı / limitler controller'da tanımlı)
4. **JPG/Images to PDF** (`jpg_to_pdf`) — Görsellerden PDF oluşturma
5. **PDF to JPG** (`to_jpg`) — PDF sayfalarını görsele dönüştürme
6. **Rotate** (`rotate`) — Sayfa döndürme
7. **Repair** (`repair`) — Bozuk PDF yapısını onarma
8. **PDF to Word** (`to_word`) — DOCX dışa aktarma (`python-docx`)
9. **PDF to TXT** (`to_txt`) — Düz metin çıkarma
10. **Extract Info / Metadata** (`extract_info`) — Belge üst verilerini okuma/düzenleme
11. **Sanitize / Metadata Wipe** (`sanitize`) — Gizli/üst veri temizleme
12. **Decrypt / Unlock** (`decrypt`) — Parolalı PDF kilidini açma (bilinen parola ile)
13. **Organize Pages** (`organize`) — Sayfa sıralama / düzenleme
14. **Sign** (`sign`) — PNG görsel imza ekleme
15. **Page Numbers** (`page_numbers`) — Sayfa numarası ekleme
16. **Flatten** (`flatten`) — Form ve katmanları düzleştirme
17. **Crop** (`crop`) — Sayfa kırpma
18. **PDF/A Archival** (`pdfa`) — PDF/A-2b arşiv formatına dönüştürme (`SafePDF/ops/pdfa.py`)

### Pro / B2B Özellikleri (5 İşlem + Toplu İşlem)
1. **Local OCR** (`to_ocr`) — Aranabilir PDF, Searchable PDF/A, TXT ve DOCX çıktı (`SafePDF/ops/pdf_ocr.py`)
2. **AES-256 Encryption** (`encrypt`) — Güçlü parola şifreleme
3. **Watermark** (`watermark`) — Metin/filigran ekleme
4. **Watch Folder** (`watch_folder`) — Klasör izleme otomasyonu
5. **Permanent Redaction** (`redact`) — İçerik kalıcı sansürleme
6. **Multi-File Batch Queue** — Çoklu dosya kuyruğu (2+ dosya, birleştirmede 3+ dosya)

---

## 4. OCR Mimarisi (Doğrulanmış Gerçekler)

`SafePDF/ops/pdf_ocr.py` ve `requirements.txt` incelemesine göre:
- **Çift Yerel Motor:**
  1. **Windows 10/11 Yerleşik OCR:** `win32` platformunda `Windows.Media.Ocr` (`winrt-*` paketleri) kullanılır; harici Tesseract kurulumu gerekmez.
  2. **Tesseract Fallback (Linux / macOS / Alternatif):** `pytesseract` üzerinden sistemdeki `tesseract-ocr` ikili dosyası çağrılır.
- **Ağ Davranışı:** Her iki OCR motoru da **yalnızca yerel cihazda** çalışır; bulut OCR API çağrısı yapılmaz.

---

## 5. Gizlilik, Çevrimdışı Çalışma ve Ağ Davranışı Kanıtları

Bu bölüm `awesome-privacy` ve `awesome-foss` gibi listelerin denetçileri için en kritik kanıtları içerir:

| Bileşen | Davranış | Kanıt |
| --- | --- | --- |
| **PDF İşleme Katmanı** | Tüm sıkıştırma, dönüştürme, sansürleme, OCR ve PDF/A işlemleri yerel kütüphanelerle (`PyMuPDF`, `PyPDF2`, `pypdfium2`, `Pillow`, `python-docx`, `winrt`/`pytesseract`) cihaz içinde çalışır; PDF dosyası hiçbir sunucuya yüklenmez. | `setup.py`, `SafePDF/ops/pdf_operations.py`, `SafePDF/ops/pdf_ocr.py`, `SafePDF/ops/pdfa.py` |
| **Lisans Doğrulama** | İnternet veya lisans sunucusu gerektirmez. `cryptography` kütüphanesi ile **çevrimdışı Ed25519 dijital imza doğrulaması** yapar. | `SafePDF/licensing/license_manager.py` |
| **Güncelleme Denetimi (Varsayılan vs Strict Offline)** | Varsayılan ayarlarda açılıştan `1500 ms` sonra (`update_frequency` varsayılanı `"daily"`) `PyGitHub` / GitHub Releases API üzerinden yeni sürüm kontrolü yapılır; kullanıcı indirirse `urllib.request.urlopen` + `python-gnupg` imza kontrolü çalışır. **Ancak** `Strict Offline Mode` (`strict_offline = True`) veya `manual` güncelleme sıklığı seçilirse bu istek tamamen engellenir. | `SafePDF/ui/safe_pdf_ui.py` (satır 237, 327, 2473–2480), `SafePDF/ctrl/safe_pdf_controller.py` (satır 668–676), `SafePDF/ops/updates.py` |
| **Telemetri / Hesap** | Uygulama içinde kullanıcı hesabı, analitik veya kullanım telemetrisi yoktur. | `SafePDF/safe_pdf_app.py`, `SafePDF/ctrl/safe_pdf_controller.py` |
| **Web Sitesi (`safepdf.de`) Analitik & Çerezler** | `docs/head.js` içinde Cookiebot CMP (`consent.cookiebot.com`), Consent Mode v2 (`denied` varsayılanı), Google Tag Manager (`GTM-W5DQWW2S`), Google AdSense (sayfa bazlı `disableAds` yoksa) ve Cloudflare Web Analytics (`static.cloudflareinsights.com`) betikleri bulunur. *(Not: `awesome-privacy` gibi sıkı listeler için masaüstü uygulaması tamamen çevrimdışı olsa bile web sitesinin üçüncü taraf betikleri soru işareti doğurabilir — PR notlarında açıkça ayrılmalıdır.)* | `docs/head.js` (satır 95–166) |

---

## 6. `README.md` Eksiklik ve Tutarlılık Kontrol Listesi

PR göndermeden önce maintainer'ların ilk inceleyeceği dosya `README.md` olduğu için tespit edilen tutarsızlıklar aşağıdadır (bu görev kapsamında `README.md` değiştirilmemiştir):

- [ ] **Python Sürüm Tutarsızlığı:** `README.md` satır 29 rozeti `Python 3.9+` gösterirken, satır 126/137/156 ve `setup.py` (`python_requires=">=3.8"`) `Python 3.8+` belirtiyor. İkisi eşitlenmeli.
- [ ] **Kurulum (Option 1) Eksik Platform Paketleri:** `README.md` Quick Start Option 1 yalnızca Windows `.exe` kurulumundan bahsedip Linux/macOS için sadece PyPI öneriyor; oysa `.github/workflows/release.yml` artık v1.2.5 için `macos_arm64.dmg`, `linux_amd64.deb` ve `linux_x86_64.tar.gz` paketlerini de üretiyor. Bunlar kurulum bölümüne eklenmeli.
- [ ] **OCR Notu Eksik:** `README.md` satır 183 yalnız `SafePDF[ocr]` ve sistem Tesseract kurulumunu anlatıyor; Windows 10/11'deki yerleşik `Windows.Media.Ocr` (`winrt`) desteği (ekstra Tesseract gerektirmeden çalışması) belirtilmemiş.
- [ ] **Security / Privacy / Network Behavior Bölümü Yok:** `README.md` içinde şunları tek yerde net açıklayan bir başlık eksik:
  - PDF dosyalarının sıfır ağ çağrısıyla işlenmesi,
  - Ed25519 çevrimdışı lisans doğrulaması (telemetri/sunucu olmaması),
  - Varsayılan günlük GitHub Releases güncelleme kontrolü ve bunu kapatan **Strict Offline Mode** (`strict_offline`) + **Zero-Trace on Exit** seçenekleri.
- [ ] **CLI Kullanım Örneği Eksik:** `SafePDF/safe_pdf_app.py` içinde `--file`, `--operation`, `--activate-key` CLI argümanları bulunmasına rağmen `README.md` CLI kullanım örneği göstermiyor.
- [ ] **Repo URL Küçük/Büyük Harf Farkı:** `setup.py` satır 18 `https://github.com/mcagriaksoy/safepdf` (küçük harf) içeriyor; kanonik `https://github.com/mcagriaksoy/SafePDF` ile hizalanabilir.
- [ ] **PyPI Sürüm Senkronizasyonu:** `README.md` PyPI kurulumunu öneriyor; PyPI'daki paketin `v1.2.5` ile aynı olup olmadığı kontrol edilmeli `[DOĞRULA]`.
