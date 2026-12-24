'use strict';
(() => {
    // Public measurement ID for the owner-approved, dedicated GitHub Pages GA4 stream.
    const measurementId = 'G-LZT9JX6HJB';
    const origin = 'https://dejoski.github.io';
    const rootPath = '/vocal-height-guesser/';
    const estimatorPath = rootPath + 'deployment/static_index.html';
    const path = window.location.pathname;
    const canonicalPath = path === rootPath || path === rootPath.slice(0, -1) ? rootPath :
        path === estimatorPath ? estimatorPath : null;
    if (!/^G-[A-Z0-9]{6,20}$/.test(measurementId) || window.location.origin !== origin ||
        canonicalPath === null || navigator.globalPrivacyControl === true || navigator.doNotTrack === '1') return;

    const page = origin + canonicalPath;
    const title = canonicalPath === rootPath ? 'Voice Height Guesser Documentation' : 'Voice Height Guesser Frequency Estimator';
    const allowed = canonicalPath === rootPath ? new Set(['page_view']) :
        new Set(['page_view', 'estimate_started', 'estimate_completed']);
    let enabled = false, loaded = false, pageViewSent = false;
    function track(name) {
        if (!enabled || !loaded || !allowed.has(name)) return false;
        try {
            window.gtag('event', name, { send_to: measurementId, page_location: page, page_title: title,
                page_referrer: '', ignore_referrer: true });
            return true;
        } catch (_) { return false; }
    }
    window.vocalUsage = Object.freeze({ track });
    function init() {
        const section = document.createElement('section');
        section.id = 'analyticsPreferences';
        section.setAttribute('aria-label', 'Optional usage analytics');
        section.style.cssText = 'border:1px solid #ddd;padding:12px;margin:16px 0;border-radius:4px';
        const label = document.createElement('label');
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox'; checkbox.id = 'analyticsConsent'; checkbox.autocomplete = 'off';
        checkbox.checked = false;
        label.append(checkbox, document.createTextNode(' Allow optional usage analytics for this visit'));
        const note = document.createElement('p');
        note.textContent = 'Google Analytics receives standard browser/network measurements and a session identifier, not audio, voice frequency, gender, height estimate or form values. Uncheck to stop. The estimator works either way.';
        section.append(label, note);
        (document.querySelector('main') || document.querySelector('.container') || document.body).prepend(section);
        checkbox.addEventListener('change', () => {
            enabled = checkbox.checked;
            window['ga-disable-' + measurementId] = !enabled;
            if (!enabled) return;
            if (!loaded) {
                window.dataLayer = window.dataLayer || [];
                window.gtag = function() { window.dataLayer.push(arguments); };
                window.gtag('consent', 'default', {
                    analytics_storage: 'granted', ad_storage: 'denied',
                    ad_user_data: 'denied', ad_personalization: 'denied'
                });
                window.gtag('js', new Date());
                window.gtag('config', measurementId, {
                    send_page_view: false, page_location: page, page_title: title,
                    page_referrer: '', ignore_referrer: true, allow_google_signals: false,
                    allow_ad_personalization_signals: false, cookie_expires: 0, cookie_update: false
                });
                const script = document.createElement('script');
                script.async = true;
                script.referrerPolicy = 'no-referrer';
                script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(measurementId);
                document.head.appendChild(script);
                loaded = true;
            }
            if (!pageViewSent) pageViewSent = track('page_view');
        });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once: true});
    else init();
})();
