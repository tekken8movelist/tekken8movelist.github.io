// One count per action, tool and entry per document. No persistent state.
(() => {
  'use strict';
  const endpoint = '';
  if (!endpoint || location.origin !== 'https://tekken8movelist.github.io' ||
      navigator.webdriver || navigator.globalPrivacyControl || navigator.doNotTrack === '1' ||
      window.doNotTrack === '1' || typeof fetch !== 'function') return;

  const locale = {'zh-CN':'hans', 'zh-Hant':'hant', en:'en'}[document.documentElement.lang];
  if (!locale) return;
  const current = document.body.dataset.practice;
  const tools = {A:'switch', B:'explorer', C:'review', D:'finder', E:'strings'};
  const entries = new Set(['hub','fighter','finder','tools','direct']);
  const actions = new Set(['compare','filter','reveal','finish','customize','pad','source','share','heatmap','relax']);
  const seen = new Set();
  function count(entry, tool, event) {
    if (document.visibilityState !== 'visible' || !entries.has(entry) || !Object.values(tools).includes(tool)) return;
    const body = [locale,entry,tool,event].join('|');
    if (seen.has(body)) return;
    seen.add(body);
    try {
      fetch(endpoint, {method:'POST', body, keepalive:true, credentials:'omit',
        referrerPolicy:'no-referrer', redirect:'error', mode:'cors', cache:'no-store'}).catch(() => {});
    } catch (_) { /* A blocked request must never interfere with navigation. */ }
  }

  function originGroup() {
    if (!document.referrer) return 'direct';
    try {
      const ref = new URL(document.referrer);
      if (ref.origin !== location.origin) return 'direct';
      const file = ref.pathname.split('/').pop();
      if (!file || file === 'index.html') return 'hub';
      if (file.endsWith('_tk8_movelist.html')) {
        return new URLSearchParams(location.hash.slice(1)).get('entry') === 'finder' ? 'finder' : 'fighter';
      }
      if (['switch-lab.html','frame-explorer.html','frame-review.html','string-map.html','fighter-finder.html'].includes(file)) return 'tools';
    } catch (_) {}
    return 'direct';
  }
  const entryFor = link => link.dataset.entry || (link.closest('[data-tool-shelf]') ? 'hub' : 'tools');
  const toolFor = link => link.dataset.tool || tools[link.dataset.view];
  const destinations = 'a[data-tool],a[data-view]';
  const visible = new Set();
  const origin = current && originGroup();
  function impression(link) {
    count(entryFor(link),toolFor(link),'impression');
  }
  function onVisible() {
    if (current) count(origin,current,'open');
    visible.forEach(impression);
  }
  document.addEventListener('visibilitychange',onVisible);
  onVisible();
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(items => {
      for (const item of items) {
        if (item.intersectionRatio >= .5) {
          visible.add(item.target);
          impression(item.target);
        } else visible.delete(item.target);
      }
    }, {threshold:.5});
    const observed = new Set();
    function refreshLinks() {
      for (const link of observed) {
        if (link.isConnected) continue;
        observer.unobserve(link);
        observed.delete(link);
        visible.delete(link);
      }
      document.querySelectorAll(destinations).forEach(link => {
        if (link.hasAttribute('aria-current') || observed.has(link)) return;
        observed.add(link);
        observer.observe(link);
      });
    }
    refreshLinks();
    const content = current && document.getElementById('lab');
    if (content && 'MutationObserver' in window) {
      new MutationObserver(refreshLinks).observe(content,{childList:true});
    }
  }
  function activate(e) {
    if (!e.isTrusted || (e.type === 'auxclick' && e.button !== 1)) return;
    let link = e.target.closest?.(destinations);
    // A click on a table cell delegates to its fighter link. That follow-up
    // click is synthetic, so attribute the original interaction here.
    if (!link && current === 'explorer' && e.type === 'click' && !e.target.closest?.('a') &&
        !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey && !window.getSelection()?.toString()) {
      link = e.target.closest?.('.pick-row')?.querySelector('a[data-action="pick-roster"]');
    }
    if (!link || link.hasAttribute('aria-current')) return;
    impression(link);
    count(entryFor(link),toolFor(link),'click');
  }
  document.addEventListener('click',activate,true);
  document.addEventListener('auxclick',activate,true);
  if (current) document.addEventListener('practice-action',e => {
    if (actions.has(e.detail)) count(origin,current,e.detail);
  });
})();
