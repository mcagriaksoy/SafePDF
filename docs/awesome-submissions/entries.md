# SafePDF — Hedef `awesome-*` Liste Matrisi ve Giriş Taslakları

> **Önemli Uyarı:** Bu dosyadaki her hedef repo için **tam bölüm başlıkları (`## ...`)**, **alfabetik komşu satırlar** ve **güncel `CONTRIBUTING.md` / `RULES.md` satır kuralları** repo dışındaki canlı dosyalara bağlı olduğu için `[DOĞRULA]` olarak işaretlenmiştir. PR açmadan önce ilgili reponun canlı `README.md` ve `CONTRIBUTING.md` dosyaları birebir kontrol edilmelidir.

---

## 1. Hedef Liste Matrisi

| Hedef Repo | Önerilen Bölüm (`[DOĞRULA]`) | `CONTRIBUTING.md` / Format Kuralları (`[DOĞRULA]`) | Uyum Riski | Risk Nedeni ve Strateji |
| --- | --- | --- | --- | --- |
| **`py-pdf/awesome-pdf`** | Desktop Tools / End-User GUI Apps veya Python PDF Tools `[DOĞRULA]` | Topluluk odaklı `RULES.md` / PR şablonu; tek satır format (`- [Name](url) - Description.`), alfabetik sıra, aktif bakım ve FOSS lisansı beklenir `[DOĞRULA]` | **Düşük–Orta** | SafePDF GPL-3.0 Python projesi olduğu için bu ekosisteme doğal uyumlu. İsteğe bağlı Pro özelliklerinin kaynak kodda açıkça Ed25519 yerel doğrulama kullandığı ve 18 çekirdek işlemin ücretsiz GPL-3.0 olduğu şeffafça yazılmalı. |
| **`karllhughes/awesome-pdf`** | Applications / Tools & Utilities veya Open Source Tools `[DOĞRULA]` | Standart awesome-lint stili (`- [Name](url) - Short description.`), kısa açıklama, pazarlama dili yok, alfabetik sıra `[DOĞRULA]` | **Düşük** | Geniş kapsamlı PDF kaynak listesi. Sade, abartısız teknik açıklama ile kabul olasılığı yüksek. *(Not: Çoğunlukla geliştirici kütüphaneleri ağırlıklı ise son kullanıcı masaüstü aracı bölümü olup olmadığı `[DOĞRULA]`)* |
| **`OneOffTech/awesome-pdf`** | Desktop Applications / Utilities `[DOĞRULA]` | `contributing.md` içinde değerlendirme kriterleri ve kategori kuralları bulunur; ağırlık parser/library/viewer odaklı olabilir `[DOĞRULA]` | **Orta** | Eğer liste yalnızca PDF parser/viewer/SDK kabul ediyorsa masaüstü çok amaçlı araçlar kapsam dışı sayılabilir. Önce `contributing.md` kapsam maddesi doğrulanmalı. |
| **`pluja/awesome-privacy`** | Productivity / Document Editors / PDF Tools `[DOĞRULA]` | **Çok katı privacy & FOSS kuralları:** Ücretsiz/açık kaynak şartı, telemetri olmaması, web sitesi/app izleyicileri konusunda hassasiyet, belirli format/badge kuralları `[DOĞRULA]` | **Yüksek** | **2 kritik engel ihtimali:** (1) Uygulama içi Pro özellik kilitleri ("open-core / freemium") maintainer tarafından reddedilebilir `[DOĞRULA]`; (2) `safepdf.de` web sitesindeki `docs/head.js` (GTM/AdSense/Cookiebot) nedeniyle site URL'si yerine doğrudan GitHub repo URL'si verilse bile incelenebilir. Açılış güncellemelerinin `strict_offline` ile kapandığı mutlaka belirtilmeli. |
| **`DataDaoDe/awesome-foss-apps`** | Office / Document / PDF Tools `[DOĞRULA]` | Tamamen FOSS lisansı (GPL-3.0 uyumlu), aktif depo, kısa tek satır tanım, alfabetik sıralama `[DOĞRULA]` | **Düşük–Orta** | GPL-3.0 ve çoklu platform (.exe/.dmg/.deb) artı puan. Open-core / Pro ayrımına karşı tutum `[DOĞRULA]`. |
| **`unicodeveloper/awesome-opensource-apps`** *(Alternatif)* | Cross-Platform / Desktop / Utilities `[DOĞRULA]` | Standart awesome liste kuralları; ancak listenin son güncelleme ve aktiflik durumu (stale PR birikimi) kontrol edilmeli `[DOĞRULA]` | **Orta** | Bakımsız / PR kabul etmeyen bir listeye zaman harcamamak için önce son commit/merged PR tarihleri `[DOĞRULA]`. |

---

## 2. Liste Bazında Hazır Ekleme Satırları (Copy-Paste Taslaklar)

> **Biçim Notu:** Tüm satırlar pazarlama sıfatlarından arındırılmış, tek cümlelik teknik özet olarak yazılmıştır. Bir reponun link hedefi olarak GitHub URL yerine web sitesi isteyip istemediği `CONTRIBUTING.md` içinde kontrol edilmelidir (`[DOĞRULA]`).

### A. `py-pdf/awesome-pdf`
- **Hedef Bölüm:** Desktop Applications / GUI Tools `[DOĞRULA]`
- **Alfabetik Konum:** `S` harfi altında (`R...` ile `T...` arası; mevcut `S` komşuları PR öncesi canlı dosyadan kontrol edilmeli `[DOĞRULA]`).
- **Taslak Satır:**
```markdown
- [SafePDF](https://github.com/mcagriaksoy/SafePDF) - Offline desktop PDF toolkit (GPL-3.0) built in Python/Tkinter for compressing, merging, splitting, converting, repairing, and archiving (PDF/A-2b) documents locally.
```
- **Web sitesi dahil eden alternatif (yalnızca `CONTRIBUTING.md` iki linke veya `website` vurgusuna izin veriyorsa `[DOĞRULA]`):**
```markdown
- [SafePDF](https://github.com/mcagriaksoy/SafePDF) - Cross-platform offline Python/Tkinter PDF toolkit (compress, merge, split, convert, sanitize metadata, PDF/A-2b) with optional local OCR.
```

---

### B. `karllhughes/awesome-pdf`
- **Hedef Bölüm:** Tools / Desktop Utilities `[DOĞRULA]`
- **Alfabetik Konum:** İlgili bölüm içinde `S` harfine göre alfabetik sıra `[DOĞRULA]`.
- **Taslak Satır:**
```markdown
- [SafePDF](https://github.com/mcagriaksoy/SafePDF) - Cross-platform open-source desktop PDF toolkit (Python, GPL-3.0) for local compression, conversion, page organization, metadata sanitization, and PDF/A-2b output.
```

---

### C. `OneOffTech/awesome-pdf`
- **Hedef Bölüm:** Applications / Desktop Tools `[DOĞRULA]` *(yalnızca `contributing.md` son kullanıcı GUI araçlarını kabul ediyorsa)*
- **Alfabetik Konum:** Bölüm içi `S` harfi `[DOĞRULA]`.
- **Taslak Satır:**
```markdown
- [SafePDF](https://github.com/mcagriaksoy/SafePDF) - Local-first Python/Tkinter PDF utility (GPL-3.0) for Windows, macOS, and Linux with single-file compression, format conversion, metadata removal, and PDF/A-2b support.
```

---

### D. `pluja/awesome-privacy`
- **Hedef Bölüm:** Document / PDF Tools `[DOĞRULA]` *(Not: Bu repoda tablo veya özel markdown şablonu/ikon kullanımı olabilir; exact format `[DOĞRULA]`)*
- **Alfabetik Konum:** Bölüm içi `S` harfi `[DOĞRULA]`.
- **Taslak Satır (standart liste formatıysa `[DOĞRULA]`):**
```markdown
- [SafePDF](https://github.com/mcagriaksoy/SafePDF) - Offline desktop PDF toolkit (GPL-3.0) that processes, converts, and sanitizes documents locally on Windows, macOS, and Linux with zero account requirement and a strict offline mode.
```
- **Uyarı:** `pluja/awesome-privacy` eğer tablo/rozet (`[Source Code]`, OS ikonları vb.) kullanıyorsa yukarıdaki düz liste satırı doğrudan kullanılmamalı, canlı `README.md` şablonuna birebir uyarlanmalıdır `[DOĞRULA]`.

---

### E. `DataDaoDe/awesome-foss-apps` (veya `unicodeveloper/awesome-opensource-apps`)
- **Hedef Bölüm:** Office / Productivity / PDF `[DOĞRULA]`
- **Alfabetik Konum:** Bölüm içi `S` harfi `[DOĞRULA]`.
- **Taslak Satır:**
```markdown
- [SafePDF](https://github.com/mcagriaksoy/SafePDF) - Privacy-focused offline PDF toolkit (GPL-3.0) for Windows, macOS, and Linux supporting compression, merge/split, Word/JPG/TXT export, metadata wipe, and PDF/A-2b.
```

---

## 3. Kısa Karakter ve Format Kontrol Özeti

| Repo Taslağı | Tahmini Açıklama Uzunluğu | Pazarlama Dili / Emoji Var mı? | Link Hedefi |
| --- | --- | --- | --- |
| `py-pdf/awesome-pdf` | ~140 karakter | Yok | `github.com/mcagriaksoy/SafePDF` |
| `karllhughes/awesome-pdf` | ~155 karakter | Yok | `github.com/mcagriaksoy/SafePDF` |
| `OneOffTech/awesome-pdf` | ~152 karakter | Yok | `github.com/mcagriaksoy/SafePDF` |
| `pluja/awesome-privacy` | ~158 karakter | Yok | `github.com/mcagriaksoy/SafePDF` |
| `DataDaoDe/awesome-foss-apps` | ~156 karakter | Yok | `github.com/mcagriaksoy/SafePDF` |
