// Common head elements for SafePDF website
// Note: Critical SEO meta tags are now in static HTML for better SEO
function createCommonHead(pageConfig = {}) {
  const canonicalUrl = pageConfig.canonicalUrl || `${window.location.origin}${window.location.pathname}`;
  const includeJsonLd = pageConfig.jsonLd !== false;
  const headContent = `
    <!-- Theme and UI Meta Tags -->
    <meta name="theme-color" content="#0f1720">
    <meta name="geo.region" content="DE">
    <meta name="geo.placename" content="Germany">
    <meta name="color-scheme" content="dark light">

    <!-- Google Site Verification -->
    <meta name="google-site-verification" content="mQnGPoNx88KSBPyDdHNruiZHFH4WV-oMpTWV8IbjlQA" />

    <!-- Privacy / browser hints -->
    <meta name="referrer" content="strict-origin-when-cross-origin">

    <!-- Apple / PWA hints -->
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="apple-mobile-web-app-title" content="SafePDF">
    <meta name="msapplication-TileColor" content="#0f1720">

    <!-- FontAwesome Icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css" integrity="sha512-DTOQO9RWCH3ppGqcWaEA1BIZOC6xxalwEsw9c2QQeAIftl+Vegovlnee1c9QX4TctnWMn13TZye+giMm8e2LwA==" crossorigin="anonymous" referrerpolicy="no-referrer">
    
    <!-- Preload hero image to improve LCP -->
    <!-- Hreflang: English + x-default, unless the page already defines its own -->
    <script>
        (function() {
            var base = '${canonicalUrl}';
            if (!document.querySelector('link[rel="alternate"][hreflang="en"]')) {
                [
                    { code: 'en', url: base },
                    { code: 'x-default', url: base }
                ].forEach(function(l) {
                    var link = document.createElement('link');
                    link.rel = 'alternate';
                    link.hreflang = l.code;
                    link.href = l.url;
                    document.head.appendChild(link);
                });
            }
        })();
    </script>

    ${includeJsonLd ? `
    <!-- JSON-LD structured data -->
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "SoftwareApplication",
      "name": "SafePDF",
      "@id": "${canonicalUrl}#softwareapplication",
      "url": "${canonicalUrl}",
      "description": "Open source privacy-first offline PDF toolkit for compressing, splitting, merging, converting, rotating and repairing PDF documents locally.",
      "author": { "@type": "Person", "name": "mcagriaksoy", "url": "https://github.com/mcagriaksoy" },
      "publisher": {
        "@type": "Person",
        "name": "mcagriaksoy",
        "email": "info@safepdf.de",
        "url": "https://github.com/mcagriaksoy"
      },
      "contactPoint": {
        "@type": "ContactPoint",
        "email": "info@safepdf.de",
        "contactType": "customer support"
      },
      "operatingSystem": "Windows, macOS, Linux",
      "applicationCategory": "UtilitiesApplication",
      "offers": {
        "@type": "Offer",
        "price": "0",
        "priceCurrency": "EUR"
      },
      "featureList": [
        "Offline PDF processing",
        "Open source PDF software",
        "Privacy-focused operations",
        "PDF compression",
        "Split and merge PDFs",
        "Convert PDF to JPG/TXT/DOCX",
        "Rotate PDF pages",
        "Repair corrupted PDFs",
        "Edit PDF metadata"
      ]
    }
    </script>` : ''}
    `;

  // Insert into head
  document.head.insertAdjacentHTML('beforeend', headContent);

  // Google Consent Mode v2 defaults (strict GDPR/DSGVO: denied until Cookiebot opt-in)
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  if (!window.__safepdfConsentInitialized) {
    window.__safepdfConsentInitialized = true;
    window.gtag('consent', 'default', {
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied',
      analytics_storage: 'denied',
      functionality_storage: 'granted',
      security_storage: 'granted',
      wait_for_update: 500
    });
    window.gtag('js', new Date());

    const syncCookiebotConsent = function () {
      const c = window.Cookiebot && window.Cookiebot.consent;
      if (!c) return;
      window.gtag('consent', 'update', {
        ad_storage: c.marketing ? 'granted' : 'denied',
        ad_user_data: c.marketing ? 'granted' : 'denied',
        ad_personalization: c.marketing ? 'granted' : 'denied',
        analytics_storage: c.statistics ? 'granted' : 'denied'
      });
    };
    window.addEventListener('CookiebotOnAccept', syncCookiebotConsent);
    window.addEventListener('CookiebotOnDecline', syncCookiebotConsent);
    window.addEventListener('CookiebotOnLoad', syncCookiebotConsent);
  }

  // Load Google Tag Manager after Consent Mode v2 default is registered
  if (!document.getElementById('safepdf-gtm')) {
    const gtm = document.createElement('script');
    gtm.id = 'safepdf-gtm';
    gtm.async = true;
    gtm.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-W5DQWW2S';
    document.head.appendChild(gtm);
  }

  // Optional Google AdSense loader (fill ADSENSE_CLIENT_ID once approved, e.g. 'ca-pub-XXXXXXXXXXXXXXXX')
  // By default, pages can opt out via pageConfig.disableAds = true (recommended for homepage & downloads).
  const ADSENSE_CLIENT_ID = 'ca-pub-3456164589806161';
  if (ADSENSE_CLIENT_ID && !pageConfig.disableAds && !document.getElementById('safepdf-adsense')) {
    const ads = document.createElement('script');
    ads.id = 'safepdf-adsense';
    ads.async = true;
    ads.crossOrigin = 'anonymous';
    ads.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${encodeURIComponent(ADSENSE_CLIENT_ID)}`;
    document.head.appendChild(ads);
  }

  // Load Cookiebot CMP across all pages unless already present
  if (!document.getElementById('Cookiebot')) {
    const cb = document.createElement('script');
    cb.id = 'Cookiebot';
    cb.src = 'https://consent.cookiebot.com/uc.js';
    cb.setAttribute('data-cbid', 'cf2f0abf-8e12-4582-8ebd-b84ff5f1b35b');
    cb.type = 'text/javascript';
    document.head.appendChild(cb);
  }

  // Cookie-free, privacy-first Cloudflare Web Analytics (production only)
  const isProdHost = /(^|\.)safepdf\.de$/i.test(window.location.hostname);
  if (isProdHost && !document.getElementById('cf-web-analytics')) {
    const cf = document.createElement('script');
    cf.id = 'cf-web-analytics';
    cf.defer = true;
    cf.src = 'https://static.cloudflareinsights.com/beacon.min.js';
    cf.setAttribute('data-cf-beacon', '{"token": "c884f710d00d42f2804cb87f2cf3a46b"}');
    document.head.appendChild(cf);
  }

}

function loadDeferredFonts() {
  const fontLink = document.getElementById('deferred-google-fonts');
  if (fontLink) {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = fontLink.dataset.href;
    document.head.appendChild(link);
    fontLink.remove();
  }
}
