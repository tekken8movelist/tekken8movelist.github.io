
(() => {
  // which pair of columns the move tables show: damage + hit level, or
  // frames on block + on hit. Both are in the page; this only switches them.
  const columnButtons = {dmg: 'cdm', fd: 'cfd'};
  function setColumns(mode) {
    if (!columnButtons[mode]) mode = 'dmg';
    document.body.classList.toggle('fd-mode', mode === 'fd');
    Object.entries(columnButtons).forEach(([key, id]) => {
      const active = key === mode;
      const button = document.getElementById(id);
      button.classList.toggle('on', active);
      button.setAttribute('aria-pressed', String(active));
    });
    try { localStorage.setItem('tk-cols', mode); } catch (_) {}
  }
  let columns = 'dmg';
  try { columns = localStorage.getItem('tk-cols') || 'dmg'; } catch (_) {}
  setColumns(columns);
  Object.entries(columnButtons).forEach(([mode, id]) => {
    document.getElementById(id).addEventListener('click', () => setColumns(mode));
  });

  const guide = document.getElementById('frame-data');
  if (!guide) return;
  const search = guide.querySelector('input');
  const status = guide.querySelector('[role="status"]');
  const sampleLabel = status.textContent;
  const results = document.getElementById('frame-results');
  const examples = Array.from(results.children);
  const allFrames = guide.querySelector('a[href="#attacks"]');
  allFrames.hidden = search.hidden = false;
  allFrames.addEventListener('click', (event) => {
    if (event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
      setColumns('fd');
    }
  });

  // Match only complete, single-button taps. The row ID confirms this
  // fighter has an independent record, not just a string with that prefix.
  function simpleInput(text) {
    const match = /^(?:([ud](?:\/?[fb])?|[fb])(?:\s*\+\s*)?)?([1-4])$/.exec(text.trim());
    if (!match) return '';
    return match[1] ? match[1].replace('/', '') + '+' + match[2] : match[2];
  }
  const fighter = document.querySelector('.move-jumps [data-tool="switch"]');
  const strings = document.querySelector('.move-jumps [data-tool="strings"]');
  const stringBase = strings?.getAttribute('href');
  const finder = guide.querySelector('[data-tool="switch"]');
  const base = fighter.getAttribute('href');
  const command = finder.querySelector('.switch-command');
  function syncLinks() {
    const input = simpleInput(search.value);
    const row = input && document.getElementById('attack-' + input.replace('+', ''));
    const exact = row && row.closest('#attacks') ? input : '';
    const pad = document.body.classList.contains('pad-ps') ? 'ps'
      : document.body.classList.contains('pad-xb') ? 'xb' : 'num';
    fighter.setAttribute('href', base + '&pad=' + pad);
    if (stringBase) strings.setAttribute('href', stringBase + '&pad=' + pad);
    finder.setAttribute('href', base + (exact ? '&cmd=' + encodeURIComponent(exact) : '') + '&pad=' + pad + '&entry=finder');
    command.textContent = exact;
  }
  // Pad buttons update the body before the click reaches their group.
  document.getElementById('pdgl').addEventListener('click', syncLinks);
  // The rest of this inline script restores the saved pad. Do not wait for
  // external modules (analytics) to finish loading before sharing it.
  queueMicrotask(syncLinks);

  // Index only on first use. The cells are the source for both the samples
  // and live results. Counter hit is a different value from a normal hit.
  let moves;
  function value(cell) {
    const copy = cell.cloneNode(true);
    copy.querySelectorAll('.tag,.adl,.adch').forEach(node => node.remove());
    return copy.textContent.trim();
  }
  function normalized(text) {
    return simpleInput(text) || text.replace(/([du])\/([fb])/gi, '$1$2').replace(/\s+/g, '');
  }
  function readMoves() {
    // Kunimitsu's Heat summary lists several commands in one row. It has no
    // startup cell and is not a move, unlike an attack with a printed dash.
    const unique = new Map();
    for (const block of document.querySelectorAll('td.fr ~ td.blk')) {
      const row = block.parentElement;
      const cmd = row.querySelector('.cmd-txt') || row.querySelector('td.cmd');
      const input = value(cmd);
      const name = value(row.querySelector('td.name'));
      const hit = row.querySelector('td.ohit');
      const stats = [value(row.querySelector('td.fr')), block.title || value(block), hit.title || value(hit)];
      // Heat and stance tables can repeat the exact same attack.
      unique.set(JSON.stringify([input, name, ...stats]), {
        input, name, stats, key: normalized(input), label: normalized(name).toLowerCase(),
      });
    }
    return Array.from(unique.values());
  }
  function resultRow(move) {
    const row = document.createElement('tr');
    const command = document.createElement('code');
    command.textContent = move.input;
    row.insertCell().append(command, ' ', move.name);
    move.stats.forEach(stat => {
      const cell = row.insertCell();
      for (const part of stat.split(/(?<=[~/ ])/)) {
        if (cell.firstChild) cell.appendChild(document.createElement('wbr'));
        const token = document.createElement('span');
        token.textContent = part;
        cell.appendChild(token);
      }
    });
    return row;
  }
  function find() {
    syncLinks();
    const key = normalized(search.value);
    if (!key) {
      status.textContent = sampleLabel;
      results.replaceChildren(...examples);
      return;
    }
    if (!moves) moves = readMoves();
    const query = key.toLowerCase();
    const matches = moves.filter(move =>
      move.key.toLowerCase().includes(query) || move.label.includes(query)
    );
    // Preserve the distinction between tapping and holding a direction.
    const rank = move => move.key === key || move.label === query ? 0
      : move.key.startsWith(key) || move.label.startsWith(query) ? 1 : 2;
    matches.sort((a, b) => rank(a) - rank(b));
    status.textContent = status.dataset.matches + ' · ' + matches.length;
    results.replaceChildren(...matches.map(resultRow));
  }
  search.addEventListener('input', find);
  window.addEventListener('pageshow', () => { if (search.value) find(); });
})();
