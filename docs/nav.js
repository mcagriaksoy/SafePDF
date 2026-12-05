// Common navigation for SafePDF website
// The link set is defined in one place so every page stays consistent.
// Language switching uses real, static URLs (/de/, /tr/) so search engines
// see correctly localised pages instead of client-side machine translation.
const flagMap = {
    en: "assets/flag-en.svg",
    tr: "assets/flag-tr.svg",
    de: "assets/flag-de.svg"
};

const flagMapLangFolder = {
    en: "../assets/flag-en.svg",
    tr: "../assets/flag-tr.svg",
    de: "../assets/flag-de.svg"
};

const navLabels = {
    en: {
        features: "Features", converters: "Converters", pricing: "Pricing", downloads: "Downloads", guides: "Guides",
        newsBadge: "NEW",
        newsText: "SafePDF v1.2.0 — Offline Pro & B2B Licensing, AES-256 Encryption & Watch Folder",
        support: "Support"
    },
    de: {
        features: "Funktionen", converters: "Konverter", pricing: "Preise", downloads: "Downloads", guides: "Anleitungen",
        newsBadge: "NEU",
        newsText: "SafePDF v1.2.0 — Offline Pro & B2B-Lizenzen, AES-256-Schutz & Ordnerüberwachung",
        support: "Support"
    },
    tr: {
        features: "Özellikler", converters: "Dönüştürücüler", pricing: "Fiyatlar", downloads: "İndir", guides: "Rehberler",
        newsBadge: "YENİ",
        newsText: "SafePDF v1.2.0 — Çevrimdışı Pro & B2B Lisanslama, AES-256 Şifreleme ve Klasör İzleme",
        support: "Destek"
    }
};

function getCurrentLang() {
    if (/^\/de(\/|$)/.test(window.location.pathname)) return "de";
    if (/^\/tr(\/|$)/.test(window.location.pathname)) return "tr";
    return "en";
}

function shouldSuggestGerman() {
    const isEnglishHomepage = window.location.pathname === "/" ||
        window.location.pathname.endsWith("/index.html");
    const hasLanguageChoice = window.localStorage.getItem("safepdf-language-choice");
    const browserLanguages = navigator.languages || [navigator.language || ""];

    return isEnglishHomepage && !hasLanguageChoice &&
        browserLanguages.some(language => language.toLowerCase().startsWith("de"));
}

// Pages that have a static de/tr translation. When the current page has one,
// switching language keeps the user on the same page; otherwise it falls back
// to the localised homepage.
const TRANSLATED_PAGES = new Set([
    "pdf-to-word.html", "pdf-to-excel.html", "pdf-to-powerpoint.html",
    "pdf-to-jpg.html", "pdf-to-png.html", "pdf-to-text.html",
    "word-to-pdf.html", "excel-to-pdf.html", "powerpoint-to-pdf.html",
    "jpg-to-pdf.html", "png-to-pdf.html"
]);

function buildLangUrl(lang) {
    const path = window.location.pathname.replace(/^\/(de|tr)(\/|$)/, "/");
    const rel = path.replace(/index\.html$/, "");
    const isHome = rel === "/" || rel === "";
    const slug = isHome ? "" : rel.replace(/^\//, "");
    if (lang === "en") {
        return isHome ? "/" : "/" + slug;
    }
    if (isHome || TRANSLATED_PAGES.has(slug)) {
        return "/" + lang + "/" + slug;
    }
    // No localized version of this page yet: go to the localized homepage.
    return "/" + lang + "/";
}

function createNavigation() {
    if (shouldSuggestGerman()) {
        window.localStorage.setItem("safepdf-language-choice", "de");
        window.location.replace("/de/");
        return;
    }

    const path = window.location.pathname;
    const inLangFolder = /^\/(de|tr)\//.test(path);
    const isIndex = path.endsWith('/') || path.endsWith('/index.html') || path.endsWith('index.html');

    const lang = getCurrentLang();
    const labels = navLabels[lang] || navLabels.en;
    const base = inLangFolder ? '../' : '';
    const anchorPrefix = isIndex ? '' : 'index.html';
    // index.html always lives in the same folder as the current page.
    const brandLink = 'index.html';
    const flags = inLangFolder ? flagMapLangFolder : flagMap;

    const links = [
        { href: `${anchorPrefix}#features`, text: labels.features },
        { href: `${anchorPrefix}#converters`, text: labels.converters },
        { href: `${anchorPrefix}#buy-pro`, text: labels.pricing },
        { href: `${base}downloads.html`, text: labels.downloads },
        { href: `${base}offline-pdf-tools.html`, text: labels.guides }
    ];

    const navContent = `
    <div class="top-news-bar">
        <div class="container top-news-inner">
            <a href="${base}downloads.html" class="top-news-link">
                <span class="top-news-badge">${labels.newsBadge}</span>
                <span>${labels.newsText}</span>
                <span aria-hidden="true">›</span>
            </a>
            <div class="top-news-utils">
                <a href="https://github.com/mcagriaksoy/SafePDF" target="_blank" rel="noopener">GitHub</a>
                <a href="${base}contact.html">${labels.support}</a>
            </div>
        </div>
    </div>
    <nav class="navbar">
        <div class="container">
            <a href="${brandLink}" class="nav-brand">
                <img src="${base}assets/icon.png" alt="SafePDF" class="nav-logo-icon" width="24" height="24" />
                <span>SafePDF<span class="brand-tm">™</span></span>
            </a>
            <ul class="nav-links">
                ${links.map(link => `<li><a href="${link.href}">${link.text}</a></li>`).join('')}
            </ul>
            <div class="lang-selector">
                <img id="lang-flag" src="${flags[lang] || flags.en}" alt="Selected language flag" width="22" height="15" class="lang-flag-img">
                <label for="language-select" style="display:none">Language</label>
                <select class="language-select" id="language-select" aria-label="Language">
                    <option value="en"${lang === 'en' ? ' selected' : ''}>English</option>
                    <option value="tr"${lang === 'tr' ? ' selected' : ''}>Türkçe</option>
                    <option value="de"${lang === 'de' ? ' selected' : ''}>Deutsch</option>
                </select>
            </div>
        </div>
    </nav>
    `;

    document.body.insertAdjacentHTML('afterbegin', navContent);

    initializeNavigation(flags, lang);
}

function initializeNavigation(flags, currentLang) {
    const langSelect = document.getElementById('language-select');
    const langFlag = document.getElementById('lang-flag');

    if (langSelect && langFlag) {
        function updateFlag() {
            const selected = langSelect.value;
            langFlag.src = flags[selected] || flags.en;
            langFlag.alt = `${langSelect.options[langSelect.selectedIndex].text} flag`;
        }

        langSelect.addEventListener('change', function () {
            const selected = langSelect.value;
            updateFlag();
            window.localStorage.setItem("safepdf-language-choice", selected);
            if (selected === currentLang) return;
            window.location.href = buildLangUrl(selected);
        });

        updateFlag();
    }
}

function initHeroGalleries() {
    document.querySelectorAll('[data-hero-gallery]').forEach(gallery => {
        const mainImg = gallery.querySelector('.hero-shot > img');
        const captionText = gallery.querySelector('.hero-shot-caption-text');
        const counterText = gallery.querySelector('.hero-shot-counter');
        const thumbs = Array.from(gallery.querySelectorAll('.hero-thumb'));
        const prevBtn = gallery.querySelector('.hero-nav-prev');
        const nextBtn = gallery.querySelector('.hero-nav-next');
        if (!mainImg || thumbs.length === 0) return;

        let activeIndex = Math.max(0, thumbs.findIndex(t => t.classList.contains('is-active')));
        let timer = null;

        function selectSlide(index, userTriggered) {
            activeIndex = (index + thumbs.length) % thumbs.length;
            const thumb = thumbs[activeIndex];
            const src = thumb.dataset.src;
            const alt = thumb.dataset.alt || mainImg.alt;
            const caption = thumb.dataset.caption || '';

            if (src && mainImg.getAttribute('src') !== src) {
                mainImg.src = src;
            }
            mainImg.alt = alt;
            if (captionText) captionText.textContent = caption;
            if (counterText) counterText.textContent = `${activeIndex + 1} / ${thumbs.length}`;

            thumbs.forEach((btn, idx) => {
                const isActive = idx === activeIndex;
                btn.classList.toggle('is-active', isActive);
                btn.setAttribute('aria-selected', isActive ? 'true' : 'false');
            });

            if (userTriggered) restartAutoplay();
        }

        function stopAutoplay() {
            if (timer) {
                clearInterval(timer);
                timer = null;
            }
        }

        function restartAutoplay() {
            stopAutoplay();
            if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
            timer = setInterval(() => selectSlide(activeIndex + 1, false), 5000);
        }

        thumbs.forEach((btn, idx) => {
            btn.addEventListener('click', () => selectSlide(idx, true));
        });

        if (prevBtn) prevBtn.addEventListener('click', () => selectSlide(activeIndex - 1, true));
        if (nextBtn) nextBtn.addEventListener('click', () => selectSlide(activeIndex + 1, true));

        gallery.addEventListener('mouseenter', stopAutoplay);
        gallery.addEventListener('mouseleave', restartAutoplay);
        gallery.addEventListener('focusin', stopAutoplay);
        gallery.addEventListener('focusout', restartAutoplay);

        selectSlide(activeIndex, false);
        restartAutoplay();
    });
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initHeroGalleries);
} else {
    initHeroGalleries();
}
