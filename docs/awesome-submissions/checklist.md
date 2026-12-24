# SafePDF — `awesome-*` Gönderim Öncesi Son Kontrol Listesi

> Bu rehber hiçbir otomatik dış işlem yapmaz; yalnızca sizin el ile Fork → Branch → Doğrulama → PR açma akışınızı güvenli biçimde tamamlamanız içindir.

---

## Adım 0: Kendi Reponuzda (`mcagriaksoy/SafePDF`) Hazırlık (Opsiyonel ama Şiddetle Önerilen)

`awesome-*` maintainer'ları PR'ı incelerken ilk olarak `README.md` ve son release sayfasına bakar. PR açmadan önce:

- [ ] `README.md` içinde Python sürüm tutarsızlığını düzeltin (`3.9+` rozeti vs `3.8+` metin/`setup.py`).
- [ ] `README.md` Quick Start içine `v1.2.5` macOS `.dmg` ve Linux `.deb` / `.tar.gz` indirme seçeneklerini ekleyin.
- [ ] `README.md` içine kısa bir **Privacy & Offline Verification** bölümü ekleyin (`Strict Offline Mode`, `Zero-Trace on Exit`, Ed25519 çevrimdışı lisans, GitHub update check davranışı).
- [ ] `README.md` OCR notuna Windows 10/11 yerleşik `Windows.Media.Ocr` desteğini ekleyin.
- [ ] PyPI paketinin (`pip install SafePDF`) v1.2.5 ile güncel olup olmadığını kontrol edin `[DOĞRULA]`.
- [ ] SmartScreen / Gatekeeper notlarının `downloads` veya `README.md` üzerinde anlaşılır biçimde yer aldığından emin olun `[DOĞRULA]`.

---

## Adım 1: Upstream Repo Kontrolü (Her Hedef Liste İçin Tek Tek)

PR göndermeden önce hedef GitHub reposunda **şu 5 şeyi** doğrulayın (`[DOĞRULA]`):

- [ ] **Repo aktif mi?** Son 6–12 ay içinde merge edilmiş PR var mı? (Ölü repolara PR bırakmayın.)
- [ ] **`CONTRIBUTING.md` / `RULES.md` okundu mu?**
  - Ücretsiz vs ücretli/open-core kuralı nedir?
  - Doğrudan GitHub repo linki mi yoksa ürün web sitesi linki mi isteniyor?
  - Rozet/badge, yıldız sayısı sınırı, minimum repo yaşı veya tek PR = tek satır kuralı var mı?
- [ ] **Tam bölüm başlığı doğrulandı mı?** (`entries.md` içindeki geçici bölüm adını canlı `README.md` başlığıyla eşleştirin.)
- [ ] **Alfabetik sıra ve noktalama kontrol edildi mi?**
  - Tire veya yıldız işareti (`- ` vs `* `), ayraç (` - ` vs `: ` vs ` — `), cümle sonu nokta (`.`) canlı komşu satırlarla birebir aynı mı?
- [ ] **Daha önce reddedilmiş veya açık PR var mı?** Hedef reponun açık/kapalı PR listesinde `"SafePDF"` araması yapın.

---

## Adım 2: Yerel Çalışma Akışı (Fork & `add-safepdf` Branch)

Her hedef repo için aşağıdaki komut akışını kullanabilirsiniz:

```bash
# 1. GitHub arayüzünden hedef repoyu kendi hesabınıza Fork edin.
# 2. Fork'unuzu klonlayın:
git clone https://github.com/<KULLANICI_ADINIZ>/<HEDEF_REPO>.git
cd <HEDEF_REPO>

# 3. Upstream remote ekleyin ve güncel tutun:
git remote add upstream https://github.com/<HEDEF_SAHIBI>/<HEDEF_REPO>.git
git fetch upstream
git checkout -b add-safepdf upstream/main   # Varsayılan branch 'master' ise upstream/master kullanın [DOĞRULA]

# 4. README.md dosyasını düzenleyip yalnızca kendi tek satırınızı ekleyin.
```

---

## Adım 3: Lint ve Biçim Kontrolleri (Push Öncesi)

Hedef repoda `.github/workflows/` altında otomatik kontrol tanımlıysa aynı kontrolleri yerelde çalıştırın:

- [ ] **Fark kontrolü (`git diff`):** Yalnızca 1 yeni satır eklendiğinden, istemeden boş satır veya başka satırların değişmediğinden emin olun:
  ```bash
  git diff
  ```
- [ ] **Markdown / Awesome Lint (varsa):**
  ```bash
  # Reponun package.json / GitHub Actions içinde kullandığı araca göre [DOĞRULA]:
  npx awesome-lint        # veya repo içindeki lint betiği
  npx markdownlint README.md
  ```
- [ ] **Link kontrolü:** Eklediğiniz URL'lerin `200 OK` döndüğünü ve yönlendirme hatası olmadığını doğrulayın.
- [ ] **Satır sonu ve karakter kontrolü:** Fazladan trailing space, emoji veya pazarlama sıfatı ("best", "world's first", "100% private forever" vb.) kalmadığından emin olun.

---

## Adım 4: Commit ve Manuel PR Gönderimi

```bash
git add README.md
git commit -m "Add SafePDF"
git push -u origin add-safepdf
```

GitHub üzerinden PR açarken:
- [ ] `pr-drafts.md` içindeki ilgili PR başlığı ve 2–3 cümlelik açıklamayı yapıştırın.
- [ ] Upstream reponun `.github/PULL_REQUEST_TEMPLATE.md` şablonu açılırsa tüm onay kutucuklarını okuyup işaretleyin.
- [ ] `Allow edits from maintainers` seçeneğini açık bırakın (küçük alfabetik/noktalama düzeltmelerini doğrudan yapabilsinler).

---

## Gönderim Önerilen Sıra (Düşük Riskten Yüksek Riske)

1. `karllhughes/awesome-pdf` *(Düşük risk — kapsam doğrulaması sonrası)*
2. `py-pdf/awesome-pdf` *(Düşük–Orta risk — Python ekosistemi uyumu yüksek)*
3. `DataDaoDe/awesome-foss-apps` *(Düşük–Orta risk)*
4. `OneOffTech/awesome-pdf` *(Orta risk — son kullanıcı aracı kabulü doğrulanmalı)*
5. `pluja/awesome-privacy` *(Yüksek risk — open-core Pro + `safepdf.de` web betikleri politikası mutlaka kontrol edilmeli)*
