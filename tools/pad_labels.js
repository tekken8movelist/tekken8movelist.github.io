(() => {
  // what a lit cell of a button grid is labelled with: Tekken's 1-4, or the
  // face buttons of a PlayStation or Xbox pad on default controls. The labels
  // are drawn by CSS from these two body classes; nothing in the tables moves.
  const padButtons = {num: 'pdn', ps: 'pdp', xb: 'pdx'};
  function setPad(mode) {
    if (!padButtons[mode]) mode = 'num';
    document.body.classList.toggle('pad-ps', mode === 'ps');
    document.body.classList.toggle('pad-xb', mode === 'xb');
    Object.entries(padButtons).forEach(([key, id]) => {
      const active = key === mode;
      const button = document.getElementById(id);
      button.classList.toggle('on', active);
      button.setAttribute('aria-pressed', String(active));
    });
    try { localStorage.setItem('tk-pad', mode); } catch (_) {}
  }
  let pad = 'num';
  try { pad = localStorage.getItem('tk-pad') || 'num'; } catch (_) {}
  setPad(pad);
  Object.entries(padButtons).forEach(([mode, id]) => {
    document.getElementById(id).addEventListener('click', () => {
      setPad(mode);
      // the labels live on the button grids. Picking one while the grids are
      // replaced by text, or have their labels turned off, would change
      // nothing the reader can see -- so the pick brings the grids back.
      if (document.body.matches('.txt-mode, .nn-mode')) {
        document.getElementById('ng').click();
      }
    });
  });
})();
