// Footer component for SafePDF website
// Links use root-absolute paths so the footer works on the homepage, on
// subpages and on the /de/ and /tr/ localised pages alike.
const footerLabels = {
    en: {
        tagline: "Offline PDF toolkit for secure local processing. Merge, split, compress, convert, and repair without uploading files.",
        licensePrefix: "Released under",
        popularTools: "Popular Tools",
        pdfToWord: "PDF to Word",
        pdfToExcel: "PDF to Excel",
        pdfToPptx: "PDF to PPTX",
        pdfToJpg: "PDF to JPG",
        wordToPdf: "Word to PDF",
        jpgToPdf: "JPG to PDF",
        resources: "Resources",
        downloads: "Downloads",
        guides: "All Guides",
        about: "About SafePDF",
        offlineGuide: "Offline PDF Guide",
        secureProcessing: "Secure PDF Processing",
        sustainability: "Sustainability",
        terms: "Terms of Use",
        privacy: "Privacy",
        cookiePolicy: "Cookie Policy",
        impressum: "Impressum",
        sitemap: "Sitemap",
        contact: "Contact",
        contactForm: "Contact Form",
        cookieSettings: "Cookie Settings",
        rights: "All rights reserved.",
        repository: "Repository",
        backToTop: "Back to top"
    },
    de: {
        tagline: "Offline-PDF-Werkzeug für sichere lokale Verarbeitung. Zusammenfügen, teilen, komprimieren, konvertieren und reparieren – ohne Uploads.",
        licensePrefix: "Veröffentlicht unter",
        popularTools: "Beliebte Tools",
        pdfToWord: "PDF in Word",
        pdfToExcel: "PDF in Excel",
        pdfToPptx: "PDF in PPTX",
        pdfToJpg: "PDF in JPG",
        wordToPdf: "Word in PDF",
        jpgToPdf: "JPG in PDF",
        resources: "Ressourcen",
        downloads: "Downloads",
        guides: "Alle Anleitungen",
        about: "Über SafePDF",
        offlineGuide: "Offline-PDF-Ratgeber",
        secureProcessing: "Sichere PDF-Verarbeitung",
        sustainability: "Nachhaltigkeit",
        terms: "Nutzungsbedingungen",
        privacy: "Datenschutz",
        cookiePolicy: "Cookie-Richtlinie",
        impressum: "Impressum",
        sitemap: "Sitemap",
        contact: "Kontakt",
        contactForm: "Kontaktformular",
        cookieSettings: "Cookie-Einstellungen",
        rights: "Alle Rechte vorbehalten.",
        repository: "Quellcode",
        backToTop: "Nach oben"
    },
    tr: {
        tagline: "Güvenli yerel işleme için çevrimdışı PDF araç seti. Dosyaları yüklemeden birleştirin, bölün, sıkıştırın, dönüştürün ve onarın.",
        licensePrefix: "Lisans:",
        popularTools: "Popüler Araçlar",
        pdfToWord: "PDF'ten Word'e",
        pdfToExcel: "PDF'ten Excel'e",
        pdfToPptx: "PDF'ten PPTX'e",
        pdfToJpg: "PDF'ten JPG'ye",
        wordToPdf: "Word'den PDF'e",
        jpgToPdf: "JPG'den PDF'e",
        resources: "Kaynaklar",
        downloads: "İndirmeler",
        guides: "Tüm Rehberler",
        about: "Hakkında",
        offlineGuide: "Çevrimdışı PDF Rehberi",
        secureProcessing: "Güvenli PDF İşleme",
        sustainability: "Sürdürülebilirlik",
        terms: "Kullanım Koşulları",
        privacy: "Gizlilik",
        cookiePolicy: "Çerez Politikası",
        impressum: "Impressum",
        sitemap: "Site Haritası",
        contact: "İletişim",
        contactForm: "İletişim Formu",
        cookieSettings: "Çerez Ayarları",
        rights: "Tüm hakları saklıdır.",
        repository: "Depo",
        backToTop: "Yukarı çık"
    }
};

function createFooter() {
    // Converter pages exist in /de/ and /tr/ too, so link to the active
    // localised version both on localised pages and on shared pages.
    const detectedLang = typeof window.getSafePdfLang === 'function'
        ? window.getSafePdfLang()
        : ((window.location.pathname.match(/^\/(de|tr)(\/|$)/) || [])[1] || 'en');
    const lang = footerLabels[detectedLang] ? detectedLang : 'en';
    const t = footerLabels[lang];
    const langPrefix = (lang === 'de' || lang === 'tr') ? `${lang}/` : '';
    const footerHTML = `
    <div class="container footer-grid">
        <div class="footer-col footer-brand-col">
            <h3>SafePDF</h3>
            <p class="muted">${t.tagline}</p>
            <p class="small">${t.licensePrefix} <a href="https://github.com/mcagriaksoy/SafePDF/blob/main/LICENSE">GPL-3.0</a></p>
        </div>

        <div class="footer-col">
            <h3>${t.popularTools}</h3>
            <ul class="footer-links">
                <li><a href="/${langPrefix}pdf-to-word.html">${t.pdfToWord}</a></li>
                <li><a href="/${langPrefix}pdf-to-excel.html">${t.pdfToExcel}</a></li>
                <li><a href="/${langPrefix}pdf-to-powerpoint.html">${t.pdfToPptx}</a></li>
                <li><a href="/${langPrefix}pdf-to-jpg.html">${t.pdfToJpg}</a></li>
                <li><a href="/${langPrefix}word-to-pdf.html">${t.wordToPdf}</a></li>
                <li><a href="/${langPrefix}jpg-to-pdf.html">${t.jpgToPdf}</a></li>
                <li><a href="/${langPrefix}pdf-to-pdfa.html">PDF/A &amp; OCR</a></li>
            </ul>
        </div>

        <div class="footer-col">
            <h3>${t.resources}</h3>
            <ul class="footer-links">
                <li><a href="/${langPrefix}downloads.html">${t.downloads}</a></li>
                <li><a href="/guides.html">${t.guides}</a></li>
                <li><a href="/about.html">${t.about}</a></li>
                <li><a href="/offline-pdf-tools.html">${t.offlineGuide}</a></li>
                <li><a href="/secure-pdf-processing.html">${t.secureProcessing}</a></li>
                <li><a href="/sustainability.html">${t.sustainability}</a></li>
                <li><a href="/terms.html">${t.terms}</a></li>
                <li><a href="/privacy.html">${t.privacy}</a></li>
                <li><a href="/cookie-policy.html">${t.cookiePolicy}</a></li>
                <li><a href="/impressum.html">${t.impressum}</a></li>
                <li><a href="/sitemap.xml">${t.sitemap}</a></li>
            </ul>
        </div>

        <div class="footer-col">
            <h3>${t.contact}</h3>
            <p class="small"><a href="mailto:info@safepdf.de">info@safepdf.de</a></p>
            <p class="small"><a href="/${langPrefix}contact.html">${t.contactForm}</a></p>
            <p class="small"><a href="/cookie-policy.html" id="cookie-settings-footer">${t.cookieSettings}</a></p>
            <div class="footer-social-buttons">
                <a href="https://github.com/mcagriaksoy/SafePDF" class="footer-social-btn" title="GitHub" aria-label="GitHub">
                    <i class="fab fa-github"></i>
                </a>
                <a href="https://linkedin.com/in/mcagriaksoy" class="footer-social-btn" title="LinkedIn" aria-label="LinkedIn">
                    <i class="fab fa-linkedin-in"></i>
                </a>
                <a href="mailto:info@safepdf.de" class="footer-social-btn" title="Email" aria-label="Email">
                    <i class="fas fa-envelope"></i>
                </a>
            </div>
        </div>
    </div>

    <div class="container footer-bottom">
        <p class="muted">© <span id="copy-year"></span> SafePDF. ${t.rights} <a href="https://github.com/mcagriaksoy/SafePDF">${t.repository}</a></p>
        <div class="footer-trust-badges">
            <a href="https://launchaf.com/" target="_blank" rel="noopener" data-launchaf-badge="true"><img src="https://launchaf.com/api/badge/light?v=launchaf-blue-2026-2" alt="Featured on LaunchAF" width="200" height="56" /></a>
            <a href="https://www.producthunt.com/products/safepdf-privacy-first-pdf-toolkit/reviews/new?utm_source=badge-product_review&utm_medium=badge&utm_source=badge-safepdf&#0045;privacy&#0045;first&#0045;pdf&#0045;toolkit" target="_blank" rel="noopener noreferrer" class="footer-badge-link"><img src="https://api.producthunt.com/widgets/embed-image/v1/product_review.svg?product_id=1129974&theme=neutral" alt="SafePDF&#0058;&#0032;An&#0032;Offline&#0032;PDF&#0032;Toolkit - Offline&#0032;PDF&#0032;toolkit&#0046;&#0032;Your&#0032;files&#0032;never&#0032;leave&#0032;your&#0032;device&#0046; | Product Hunt" width="250" height="54" /></a>
            <a href="https://launchbuff.com/products/safepdf-bgorgs" target="_blank" rel="noopener noreferrer" title="Featured on LaunchBuff" class="footer-badge-link"><img src="https://launchbuff.com/badge-featured-light.svg" alt="Featured on LaunchBuff" width="256" height="80" /></a>
            <a href="https://www.checkdomain.de/unternehmen/garantie/ssl/popup/"
               onclick="window.open(this.href + '?host=' + window.location.host,'','height=600,width=560,scrollbars=yes'); return false;" class="ssl-seal-link" title="SSL-Zertifikat">
                <img src="https://www.checkdomain.de/assets/bundles/web/app/widget/seal/img/ssl_certificate/de/150x150.png" alt="SSL-Zertifikat" class="ssl-seal-img" />
            </a>
            <div class="footer-payment-logos" role="group" aria-label="Accepted payment methods: Visa, Mastercard, PayPal, Apple Pay, Google Pay">
                <i class="fab fa-cc-visa" title="Visa" aria-hidden="true"></i>
                <i class="fab fa-cc-mastercard" title="Mastercard" aria-hidden="true"></i>
                <i class="fab fa-cc-paypal" title="PayPal" aria-hidden="true"></i>
                <i class="fab fa-cc-apple-pay" title="Apple Pay" aria-hidden="true"></i>
                <i class="fab fa-google-pay" title="Google Pay" aria-hidden="true"></i>
            </div>
        </div>
    </div>

    <button id="back-to-top" class="back-to-top" title="${t.backToTop}" aria-label="${t.backToTop}">↑</button>
    `;

    const footer = document.querySelector("footer.site-footer#contact");
    if (footer) {
        footer.innerHTML = footerHTML;
    } else {
        document.body.insertAdjacentHTML("beforeend", `<footer class="site-footer" id="contact">${footerHTML}</footer>`);
    }

    // Initialize footer functionality
    initializeFooter();
}

function initializeFooter() {
    // Set copyright year
    const copyYear = document.getElementById('copy-year');
    if (copyYear) {
        copyYear.textContent = new Date().getFullYear();
    }

    // Back to top button functionality
    const backToTopBtn = document.getElementById('back-to-top');
    if (backToTopBtn) {
        backToTopBtn.addEventListener('click', function () {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });

        // Show/hide back to top button based on scroll position
        window.addEventListener('scroll', function () {
            if (window.pageYOffset > 300) {
                backToTopBtn.style.display = 'block';
            } else {
                backToTopBtn.style.display = 'none';
            }
        });
    }

    // Cookie settings functionality (Cookiebot CMP)
    const cookieSettingsBtn = document.getElementById('cookie-settings-footer');
    if (cookieSettingsBtn) {
        cookieSettingsBtn.addEventListener('click', function (e) {
            if (window.Cookiebot && typeof window.Cookiebot.renew === 'function') {
                e.preventDefault();
                window.Cookiebot.renew();
            }
        });
    }
}

// Auto-initialize footer when DOM is ready
document.addEventListener('DOMContentLoaded', function () {
    createFooter();
});
