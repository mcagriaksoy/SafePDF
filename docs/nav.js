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
        newsText: "SafePDF v1.2.5 — Searchable OCR PDF/A, Page Numbers, Flatten, Crop & macOS/Linux Releases",
        support: "Support"
    },
    de: {
        features: "Funktionen", converters: "Konverter", pricing: "Preise", downloads: "Downloads", guides: "Anleitungen",
        newsBadge: "NEU",
        newsText: "SafePDF v1.2.5 — Durchsuchbares OCR-PDF/A, Seitenzahlen, Glätten, Zuschnitt & macOS/Linux",
        support: "Support"
    },
    tr: {
        features: "Özellikler", converters: "Dönüştürücüler", pricing: "Fiyatlar", downloads: "İndir", guides: "Rehberler",
        newsBadge: "YENİ",
        newsText: "SafePDF v1.2.5 — Aranabilir OCR PDF/A, Sayfa Numarası, Düzleştir, Kırp ve macOS/Linux",
        support: "Destek"
    }
};

const SUPPORTED_LANGS = new Set(["en", "de", "tr"]);
const LANG_STORAGE_KEY = "safepdf-language-choice";
const NAV_LANG_SESSION_KEY = "safepdf-nav-lang";

function safeStorageGet(storage, key) {
    try {
        return storage.getItem(key);
    } catch (_) {
        return null;
    }
}

function safeStorageSet(storage, key, value) {
    try {
        storage.setItem(key, value);
    } catch (_) {
        // Ignore storage errors in restricted browsing contexts.
    }
}

function getPathLang(pathname = window.location.pathname) {
    if (/^\/de(\/|$)/.test(pathname)) return "de";
    if (/^\/tr(\/|$)/.test(pathname)) return "tr";
    return "en";
}

function getNormalizedSlug(pathname = window.location.pathname) {
    const path = pathname.replace(/^\/(de|tr)(\/|$)/, "/");
    const rel = path.replace(/index\.html$/, "");
    const isHome = rel === "/" || rel === "";
    const slug = isHome ? "" : rel.replace(/^\//, "");
    return { isHome, slug };
}

// Pages that have a static de/tr translation. When the current page has one,
// switching language keeps the user on the same page; otherwise it falls back
// to the localised homepage.
const TRANSLATED_PAGES = new Set([
    "downloads.html", "contact.html", "pdf-to-pdfa.html", "smartscreen-guide.html",
    "pdf-to-word.html", "pdf-to-excel.html", "pdf-to-powerpoint.html",
    "pdf-to-jpg.html", "pdf-to-png.html", "pdf-to-text.html",
    "word-to-pdf.html", "excel-to-pdf.html", "powerpoint-to-pdf.html",
    "jpg-to-pdf.html", "png-to-pdf.html"
]);

function isLocalizedPage(pathname = window.location.pathname) {
    if (getPathLang(pathname) !== "en") return true;
    const { isHome, slug } = getNormalizedSlug(pathname);
    return isHome || TRANSLATED_PAGES.has(slug);
}

function hasGermanBrowserLanguage() {
    const browserLanguages = navigator.languages || [navigator.language || ""];
    return browserLanguages.some(language => String(language).toLowerCase().startsWith("de"));
}

function getGermanRedirectTarget() {
    if (getPathLang() !== "en" || !isLocalizedPage()) return null;
    if (safeStorageGet(window.localStorage, LANG_STORAGE_KEY)) return null;
    if (!hasGermanBrowserLanguage()) return null;

    const { isHome, slug } = getNormalizedSlug();
    const targetPath = isHome ? "/de/" : "/de/" + slug;
    return targetPath + window.location.search + window.location.hash;
}

function getReferrerLang() {
    if (!document.referrer) return null;
    try {
        const refUrl = new URL(document.referrer, window.location.href);
        if (refUrl.origin !== window.location.origin) return null;
        const refLang = getPathLang(refUrl.pathname);
        if (refLang !== "en") return refLang;
        if (isLocalizedPage(refUrl.pathname)) return "en";
    } catch (_) {
        // Ignore malformed referrer.
    }
    return null;
}

function getCurrentLang() {
    if (isLocalizedPage()) {
        const pageLang = getPathLang();
        safeStorageSet(window.sessionStorage, NAV_LANG_SESSION_KEY, pageLang);
        return pageLang;
    }

    const sessionLang = safeStorageGet(window.sessionStorage, NAV_LANG_SESSION_KEY);
    if (SUPPORTED_LANGS.has(sessionLang)) return sessionLang;

    const refLang = getReferrerLang();
    if (SUPPORTED_LANGS.has(refLang)) {
        safeStorageSet(window.sessionStorage, NAV_LANG_SESSION_KEY, refLang);
        return refLang;
    }

    const storedLang = safeStorageGet(window.localStorage, LANG_STORAGE_KEY);
    if (SUPPORTED_LANGS.has(storedLang)) {
        safeStorageSet(window.sessionStorage, NAV_LANG_SESSION_KEY, storedLang);
        return storedLang;
    }

    if (hasGermanBrowserLanguage()) {
        safeStorageSet(window.sessionStorage, NAV_LANG_SESSION_KEY, "de");
        return "de";
    }

    return "en";
}

window.getSafePdfLang = getCurrentLang;

function buildLangUrl(lang) {
    const { isHome, slug } = getNormalizedSlug();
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
    const redirectTarget = getGermanRedirectTarget();
    if (redirectTarget) {
        safeStorageSet(window.localStorage, LANG_STORAGE_KEY, "de");
        safeStorageSet(window.sessionStorage, NAV_LANG_SESSION_KEY, "de");
        window.location.replace(redirectTarget);
        return;
    }

    const path = window.location.pathname;
    const inLangFolder = /^\/(de|tr)\//.test(path);
    const isIndex = path.endsWith('/') || path.endsWith('/index.html') || path.endsWith('index.html');

    const lang = getCurrentLang();
    const labels = navLabels[lang] || navLabels.en;
    const base = inLangFolder ? '../' : '';
    const anchorPrefix = isIndex ? '' : (inLangFolder ? 'index.html' : (lang === 'en' ? 'index.html' : '/' + lang + '/'));
    // Keep users in their active language when clicking the brand logo from shared root pages.
    const brandLink = inLangFolder ? 'index.html' : (lang === 'en' ? 'index.html' : '/' + lang + '/');
    const flags = inLangFolder ? flagMapLangFolder : flagMap;

    const localizedRootLink = (slug) => (inLangFolder || lang === 'en') ? `${base}${slug}` : `/${lang}/${slug}`;
    const links = [
        { href: `${anchorPrefix}#features`, text: labels.features },
        { href: `${anchorPrefix}#converters`, text: labels.converters },
        { href: `${anchorPrefix}#buy-pro`, text: labels.pricing },
        { href: localizedRootLink('downloads.html'), text: labels.downloads },
        { href: `${base}guides.html`, text: labels.guides }
    ];

    const navContent = `
    <div class="top-news-bar">
        <div class="container top-news-inner">
            <a href="${localizedRootLink('downloads.html')}" class="top-news-link">
                <span class="top-news-badge">${labels.newsBadge}</span>
                <span>${labels.newsText}</span>
                <span aria-hidden="true">›</span>
            </a>
            <div class="top-news-utils">
                <a href="https://github.com/mcagriaksoy/SafePDF" target="_blank" rel="noopener">GitHub</a>
                <a href="${localizedRootLink('contact.html')}">${labels.support}</a>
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
            safeStorageSet(window.localStorage, LANG_STORAGE_KEY, selected);
            safeStorageSet(window.sessionStorage, NAV_LANG_SESSION_KEY, selected);
            if (selected === currentLang) return;
            window.location.href = buildLangUrl(selected);
        });

        updateFlag();
    }
}

function rewriteSharedPageLinks() {
    if (isLocalizedPage()) return;
    const lang = getCurrentLang();
    if (lang === "en") return;

    const prefix = window.location.protocol === "file:" ? lang + "/" : "/" + lang + "/";

    document.querySelectorAll("a[href]").forEach(anchor => {
        if (anchor.closest(".navbar, .top-news-bar, .site-footer")) return;
        const rawHref = anchor.getAttribute("href");
        if (!rawHref || rawHref.startsWith("#") || /^(mailto:|tel:|javascript:)/i.test(rawHref)) return;

        try {
            const resolved = new URL(rawHref, window.location.href);
            if (resolved.origin !== window.location.origin) return;
            if (getPathLang(resolved.pathname) !== "en") return;

            let isHome = false;
            let slug = "";
            if (window.location.protocol === "file:") {
                const fileName = resolved.pathname.split("/").pop() || "";
                isHome = fileName === "" || fileName === "index.html";
                slug = isHome ? "" : fileName;
            } else {
                ({ isHome, slug } = getNormalizedSlug(resolved.pathname));
            }

            if (isHome) {
                anchor.setAttribute("href", prefix + (window.location.protocol === "file:" ? "index.html" : "") + resolved.search + resolved.hash);
            } else if (TRANSLATED_PAGES.has(slug)) {
                anchor.setAttribute("href", prefix + slug + resolved.search + resolved.hash);
            }
        } catch (_) {
            // Ignore unparseable href values.
        }
    });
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

function initNavEnhancements() {
    rewriteSharedPageLinks();
    initHeroGalleries();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initNavEnhancements);
} else {
    initNavEnhancements();
}
