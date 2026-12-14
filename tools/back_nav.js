/* Shared by generated and legacy character pages. */
(() => {
  const HOME = 'index.html';
  const sections = new Set([
    'top', 'throws', 'attacks', 'stances', 'frame-data',
    'heat', 'ten-strings', 'combos', 'punishers',
  ]);

  // Only carry shared section IDs across translations. Keep the links
  // relative, including when the user copies one or opens it in a new tab.
  function syncSection() {
    const id = location.hash.slice(1);
    const shared = sections.has(id) || /^stance-\d+$/.test(id)
      || /^(?:attack-(?:[ud][fb]?|[fb])?[1-4]|string-[a-f0-9]{12})(?:-\d+)?$/.test(id);
    const hash = shared && document.getElementById(id) ? location.hash : '';
    document.querySelectorAll('.lcseg a[hreflang]').forEach((link) => {
      const path = link.getAttribute('href').split('#')[0];
      link.setAttribute('href', path + hash);
    });
  }

  // Only when the visitor actually arrived from the hub: going back instead of
  // navigating restores its scroll position and search term. A fresh visit
  // (bookmark, search result, shared link) still needs a real navigation.
  function cameFromHub() {
    if (!document.referrer) return false;
    let referrer;
    try {
      referrer = new URL(document.referrer, location.href);
    } catch (_) {
      return false;
    }
    if (referrer.origin !== location.origin) return false;
    const directory = new URL('./', location.href).pathname;
    return referrer.pathname === directory || referrer.pathname === directory + HOME;
  }

  // A fragment jump adds a history entry on this same page. Once that has
  // happened, even clearing the hash cannot guarantee Back leads to the hub.
  let useBack = !location.hash && cameFromHub();
  if (location.hash) syncSection();
  addEventListener('hashchange', () => {
    useBack = false;
    syncSection();
  });

  document.querySelectorAll('[data-home]').forEach((link) => {
    if (location.protocol === 'file:') link.setAttribute('href', HOME);
    link.addEventListener('click', (event) => {
      if (event.defaultPrevented || event.button !== 0) return;
      // never hijack open-in-new-tab / new-window
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      if (!useBack || location.hash || history.length < 2) return;
      event.preventDefault();
      history.back();
    });
  });

  const bar = document.querySelector('.revealbar');
  if (!bar) return;

  // "Has the banner left the viewport" is the exact question, and unlike a
  // pixel threshold it is unaffected by the 1.25 screen zoom on <body>.
  const banner = document.getElementById('top');
  const observable = Boolean(banner) && 'IntersectionObserver' in window;
  let pastBanner = false;
  if (observable) {
    new IntersectionObserver((entries) => {
      pastBanner = !entries[0].isIntersecting;
      if (!pastBanner) bar.classList.remove('show');
    }).observe(banner);
  }

  // Read lazily: taking window.scrollY here, while the page is still being
  // built, forced a synchronous layout (Lighthouse: ~100 ms on mobile).
  // The first scroll event, which runs after layout, sets the baseline.
  let previousY = null;
  let queued = false;

  function update() {
    queued = false;
    const y = window.scrollY;
    if (previousY === null) {
      previousY = y;
      return;
    }
    // Scrolling up means "I am looking for navigation". Only a deliberate
    // downward move puts the bar away again, so jitter cannot make it blink.
    if (!(observable ? pastBanner : y > 220)) bar.classList.remove('show');
    else if (y < previousY - 4) bar.classList.add('show');
    else if (y > previousY + 4) bar.classList.remove('show');
    previousY = y;
  }

  addEventListener('scroll', () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(update);
  }, { passive: true });
})();
