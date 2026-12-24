// Shared Formspree + Cloudflare Turnstile AJAX submission handler
(function () {
  let contactWidgetId;

  window.onSafePdfTurnstileLoad = function () {
    const container = document.getElementById('contact-turnstile');
    if (!container || !window.turnstile) return;
    const sitekey = container.dataset.sitekey;
    if (!sitekey) return;
    contactWidgetId = window.turnstile.render(container, {
      sitekey: sitekey,
      action: container.dataset.action || 'contact'
    });
  };

  function setStatus(statusEl, message, isError) {
    if (!statusEl) return;
    statusEl.textContent = message;
    statusEl.hidden = !message;
    statusEl.style.color = isError ? '#b91c1c' : '#166534';
  }

  document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('safepdf-contact-form');
    if (!form) return;

    const submitBtn = form.querySelector('button[type="submit"]');
    const statusEl = document.getElementById('contact-form-status');
    const defaultBtnText = submitBtn ? submitBtn.textContent : '';

    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      setStatus(statusEl, '', false);

      const formData = new FormData(form);
      const token = formData.get('cf-turnstile-response');
      if (typeof token !== 'string' || token.trim().length === 0) {
        setStatus(
          statusEl,
          form.dataset.turnstileMissing || 'Please complete the security check before sending.',
          true
        );
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = form.dataset.sendingText || 'Sending...';
      }

      let redirected = false;
      try {
        const res = await fetch(form.action, {
          method: 'POST',
          headers: { Accept: 'application/json' },
          body: formData
        });
        const data = await res.json().catch(function () { return {}; });
        if (!res.ok) {
          const msg = Array.isArray(data.errors) && data.errors.length
            ? data.errors.map(function (e) { return e.message; }).join(' ')
            : (form.dataset.errorText || 'Could not send message. Please try again.');
          throw new Error(msg);
        }
        redirected = true;
        window.location.href = form.dataset.redirectUrl || 'contact-thanks.html';
      } catch (err) {
        setStatus(
          statusEl,
          (err && err.message) || form.dataset.errorText || 'Could not send message. Please try again.',
          true
        );
      } finally {
        if (!redirected && submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = defaultBtnText;
        }
        if (!redirected && contactWidgetId !== undefined && window.turnstile) {
          window.turnstile.reset(contactWidgetId);
        }
      }
    });
  });
})();
