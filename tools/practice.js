// Each tool has a real document. Only the user's selection belongs in the fragment.
(() => {
  'use strict';
  const snapshot = JSON.parse(document.getElementById('snapshot').textContent);
  const {language, prefix, words:s, fighters, records={}, view, routes} = snapshot;
  const title = {A:s.lab, B:s.explorer, C:s.review, D:s.finder, E:s.strings}[view];
  const intro = {A:s.intro, B:s.explorerIntro, C:s.reviewIntro, D:s.finderIntro, E:s.stringsIntro}[view];
  const ids = Object.keys(fighters);
  const main = document.getElementById('lab');
  const dialog = document.getElementById('picker');
  const notice = document.getElementById('notice');
  const icons = {
    next: 'M5 12h14m-6-6 6 6-6 6',
    down: 'm6 9 6 6 6-6', swap: 'M3 8h17l-4-4m5 12H4l4 4',
    close: 'm6 6 12 12M6 18 18 6', add: 'M12 5v14M5 12h14',
    share: 'M12 15V3m-5 5 5-5 5 5M5 11H3v10h18V11h-2',
    link: 'M7 17 18 6M7 6h11v11',
    check: 'm4 12 5 5L20 6',
    chart: 'M3 20h18M6 16V9m6 7V4m6 12v-5',
    copy: 'M8 8h12v13H8zM4 16V3h12',
    book: 'M4 4h16v16H4zM8 9h8m-8 5h5',
    rotate: 'M3 10a9 9 0 1 1 1 7M3 4v6h6',
    edit: 'm4 16 12-12 4 4-12 12-5 1zM13 7l4 4',
    find: 'M16 16l5 5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
    reveal: 'M2 12Q12-3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
    branch: 'M3 12h4c6 0 2-7 9-7h5m-4-4 4 4-4 4M7 12c6 0 2 7 9 7h5m-4-4 4 4-4 4',
  };
  function icon(key) {
    return `<svg aria-hidden="true" class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[key]}"/></svg>`;
  }
  const escape = value => String(value).replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  })[c]);
  const msg = (text, values) => text.replace(/\{(\w+)\}/g, (_, name) => values[name]);
  const dirs = ['ub','u','uf','b','','f','db','d','df'];
  const padMap = {num:['1','2','3','4'], ps:['□','△','×','○'], xb:['X','Y','A','B']};
  const pads = {num:'1234',ps:'PS5',xb:'Xbox'};
  const buttons = ['1','2','3','4'];
  const limit = 6;
  const emit = code => document.dispatchEvent(new CustomEvent('practice-action', {detail:code}));
  const defaults = ['df+2','uf+4','b+1','df+1','d+4'];
  const keyFor = (dir, b) => dir ? dir+'+'+b : b;
  function parse(raw) {
    // URLSearchParams decodes a literal + as a space. Do not fold uppercase holds.
    const m = /^(?:([ud](?:\/?[fb])?|[fb])\s*\+?\s*)?([1-4])$/.exec((raw || '').trim());
    return m ? keyFor((m[1] || '').replace('/', ''),m[2]) : null;
  }
  const entries = (id,cmd) => records[id]?.[cmd] || [];
  function single(id,cmd) {
    const matches = entries(id,cmd);
    return matches.length === 1 ? matches[0] : null;
  }
  function options(from,to,chosen) {
    const candidates = [...defaults,'1','df+4','d+2','f+4','db+4','b+2','3','4'];
    const shared = candidates.filter(cmd => single(from,cmd) && single(to,cmd));
    return [...new Set([chosen,...shared])].slice(0,5);
  }
  function start(row) {
    const m = row && /^i(\d+)(?:[~-]i?(\d+))?$/.exec(row.start);
    if (!m) return null;
    const first = Number(m[1]), last = Number(m[2] || m[1]);
    return Number.isSafeInteger(first) && Number.isSafeInteger(last) && first > 0 && last >= first
      ? first : null;
  }
  function block(row) {
    if (!row || !/^[+-]?\d+$/.test(row.block)) return null;
    const n = Number(row.block);
    return Number.isSafeInteger(n) ? n : null;
  }
  const diff = (a,b) => a === null || b === null || !Number.isSafeInteger(b-a) ? null : b-a;
  const fmt = n => ({n:Math.abs(n)});
  const binFor = speed => speed === null ? 'other' : String(speed);
  function readState() {
    const p = new URLSearchParams(location.hash.slice(1));
    const from = ids.includes(p.get('from')) ? p.get('from') : 'king';
    const to = ids.includes(p.get('to')) && p.get('to') !== from ? p.get('to')
      : (from === 'kazuya' ? 'king' : 'kazuya');
    let invalid = (p.has('from') && from !== p.get('from')) || (p.has('to') && to !== p.get('to'));
    let pad = p.get('pad');
    if (!Object.hasOwn(pads,pad)) {
      if (p.has('pad')) invalid = true;
      try { pad = localStorage.getItem('tk-pad'); } catch (_) {}
    }
    if (!Object.hasOwn(pads,pad)) pad = 'num';

    function readList(key) {
      if (!p.has(key)) return [];
      const parsed = p.get(key).split(',',limit+1).map(parse);
      if (parsed.includes(null) || parsed.length > limit) invalid = true;
      return [...new Set(parsed.filter(Boolean))].slice(0,limit);
    }
    let list = readList('list');
    const chosen = parse(p.get('cmd'));
    if (p.has('cmd') && !chosen) invalid = true;
    const cmd = chosen || list[0] || 'df+2';
    if (!list.length) list = options(from,to,cmd);
    if (!list.includes(cmd)) list = [cmd,...list.slice(0,limit-1)];

    let bin = 'all', sort = 'start', round = [...list];
    if (view === 'B') {
      const requested = p.get('bin');
      if (ids.some(id => binFor(start(single(id,cmd))) === requested)) bin = requested;
      if (p.get('sort') === 'block') sort = 'block';
    }
    if (view === 'C' && p.has('review')) {
      const subset = readList('review');
      if (subset.includes(cmd)) round = list.filter(c => subset.includes(c));
      else invalid = true;
    }
    return {from,to,pad,cmd,list,bin,sort,round,invalid};
  }

  let state = readState();
  let draft, pickResult, reveal = false;
  const marks = new Map();
  function resetReview() {
    marks.clear();
    state.round = [...state.list];
    reveal = false;
  }
  const name = id => fighters[id].name;
  const portraits = prefix + 'avatars/';
  function thumbnail(id, size) {
    return `<img src="${portraits}128/${id}.webp" width="${size}" height="${size}" loading="lazy" alt="" draggable="false">`;
  }
  function portrait(id, className='') {
    const file = id + '.webp';
    const sizes = className === 'hero-art' ? '(max-width: 620px) max(150px, 42.5vw - 12px), 270px'
      : className === 'review-art' ? '(max-width: 620px) 55vw, 440px' : 'auto, 120px';
    const loading = className ? 'fetchpriority="high"' : 'loading="lazy"';
    return `<img class="${className}" src="${portraits}${file}" alt="" ${loading} draggable="false"
      srcset="${portraits}128/${file} 128w, ${portraits}320/${file} 320w, ${portraits}${file} 512w" sizes="${sizes}">`;
  }

  // Serialize validated IDs and input keys only. Search fields and scores never leave the page.
  function fragment(target = view, selection = state) {
    if (extension && target === view) return '#' + new URLSearchParams({...extension.params(),pad:state.pad});
    const {from,to,cmd,list,pad,bin,sort,round} = {...state,...selection};
    if (target==='D') {
      const params = new URLSearchParams({from,to,pad});
      if (selection.rules) params.set('rules',selection.rules);
      return '#' + params;
    }
    if (target==='E') return '#' + new URLSearchParams({fighter:to,input:cmd,pad});
    const params = new URLSearchParams({from,to,cmd,list:list.join(','),pad});
    if (target === 'B') {
      if (bin !== 'all') params.set('bin',bin);
      if (sort !== 'start') params.set('sort',sort);
    }
    if (target === 'C' && round.length < list.length) params.set('review',round.join(','));
    return '#' + params.toString();
  }
  const toolUrl = (target,selection) => routes[target] + fragment(target,selection);
  // Only the active discovery tool is packaged into its document.
  const extension = typeof createTool === 'function' ? createTool({
    s, language, prefix, fighters, records, main, snapshot, escape, icon, controls, moveLabel, thumbnail,
    start, block, parse, pad:()=>state.pad, pick:openFighters, url:toolUrl, emit,
    commit:(action,focus,message)=>commit(focus,action,message),
  }) : null;
  function readExtension() {
    extension?.read(new URLSearchParams(location.hash.slice(1)));
  }
  readExtension();
  function syncLinks() {
    const selection = extension ? extension.context() : state;
    document.querySelectorAll('#toolnav a[data-view]').forEach(link => {
      link.setAttribute('href',toolUrl(link.dataset.view,selection));
    });
    document.querySelectorAll('.langs a').forEach(link => {
      link.setAttribute('href',link.getAttribute('href').split('#')[0] + fragment());
    });
  }
  function writeSelection() {
    const hash = fragment();
    if (location.hash === hash) return;
    try {
      history.replaceState(history.state,'',hash);
    } catch (_) {
      // File viewers can forbid history writes. The links and copy action still work.
      try { location.replace(hash); } catch (_) {}
    }
  }
  function sourceUrl(id,r) {
    return fighters[id].file + '#' + (r ? r.anchor : 'attacks');
  }
  function summary(command) {
    const a = single(state.from,command), b = single(state.to,command);
    if (!a || !b) {
      const reason = entries(state.from,command).length>1 || entries(state.to,command).length>1 ? s.multi : s.unlisted;
      return {text:reason, labels:[],tone:'quiet'};
    }
    const before = block(a), after = block(b);
    const speed = diff(start(a),start(b)), guard = diff(before,after);
    const speedText = speed === null ? '' : speed === 0 ? s.sameStart : msg(speed > 0 ? s.slower : s.faster, fmt(speed));
    const guardText = guard === null ? '' : guard === 0 ? s.sameBlock : msg(guard > 0 ? s.blockUp : s.blockDown, fmt(guard));
    const labels = [speedText,guardText].filter(Boolean);
    const cross = guard !== null && (before <= -10) !== (after <= -10);
    let text = s.plain, tone = 'neutral';
    if (cross) { text = guard < 0 ? s.over : s.under; tone = guard < 0 ? 'warn' : 'good'; }
    else if (a.level !== b.level && ![a.level,b.level].includes('—')) text = s.changesLevel;
    else if (speed) text = speedText;
    else if (guard) text = guardText;
    else if ([a,b].some(r=>[r.start,r.block,r.hit].includes('—'))) text = s.incomplete;
    else if (speed === 0 && a.start !== b.start) text = s.changesWindow;
    else if (a.hit !== b.hit || a.ch !== b.ch) text = s.changesHit;
    else if (speed===0 && guard===0) text = s.same;
    return {text,labels,tone,cross};
  }
  function controls(cmd) {
    const n = cmd.slice(-1), dir = cmd.includes('+') ? cmd.split('+')[0] : '';
    return `<span class="tk-in" aria-hidden="true">${dir ? `<span class="tk-dir ${dir}"></span><span class="tk-sep">+</span>` : ''}
      <span class="tk-b">${buttons.map(b=>`<i${n===b?' class="on"':''}>${b}</i>`).join('')}</span></span>`;
  }
  function moveLabel(cmd) {
    const n = +cmd.slice(-1), dir = cmd.includes('+') ? dirs.indexOf(cmd.split('+')[0]) : 4;
    return `${dir===4?'':s.dir[dir]+' + '}${s.hand[n-1]}${state.pad==='num'?'':' · '+padMap[state.pad][n-1]}`;
  }
  function bar() {
    return `<section class="toolbar">
      <div class="headline"><h1>${title}</h1><p>${intro}</p></div>
      <div class="actions"><div class="pad-tabs" role="group" aria-label="${s.pad}">
        ${Object.keys(pads).map(k=>`<button data-action="pad" data-key="${k}" aria-pressed="${k===state.pad}">${pads[k]}</button>`).join('')}</div>
      <button class="share" data-action="share">${icon('share')}${s.share}</button></div>
    </section>`;
  }
  function banner(id,side) {
    const f = fighters[id];
    return `<button class="fighter ${side}" style="--color:${f.color}" data-action="fighter" data-key="${side}" title="${s.pick}" aria-haspopup="dialog">
      ${portrait(id,'hero-art')}
      <span class="fighter-label"><small>${s[side]}</small>
      <strong>${escape(f.name)}${icon('down')}</strong>
      ${language==='en' ? '' : `<em>${escape(f.en)}</em>`}</span>
    </button>`;
  }
  function pair() {
    return `<section class="pair" aria-label="${s.pick}">${banner(state.from,'from')}${banner(state.to,'to')}
      <button class="swap" data-action="swap" aria-label="${s.swap}" title="${s.swap}">${icon('swap')}</button></section>`;
  }
  function commandHead(cmd) {
    return `<div class="command-title">${controls(cmd)}<div><code>${escape(cmd)}</code><p>${moveLabel(cmd)}</p></div></div>`;
  }
  function flagged() { return state.list.filter(c=>summary(c).cross); }
  function practiceFocus() {
    const inputs = flagged();
    if (!inputs.length) return '';
    const link = toolUrl('C',{...state, cmd:inputs[0], round:inputs});
    return `<div class="watch"><span>${s.watch}</span>
      <div>${inputs.map(c=>`<button data-action="input" data-key="${c}"><code>${c}</code></button>`).join('')}
      <a class="watch-go" data-action="focus" data-view="C" href="${escape(link)}">${s.focus} ${icon('next')}</a></div></div>`;
  }
  function moveList() {
    return `<aside class="set panel">
      <div class="label-row"><h2>${s.moves}<small>${state.list.length}</small></h2><button data-action="edit" class="subtle">${icon('edit')}${s.edit}</button></div>
      <div class="move-list">${state.list.map(cmd=>{
        const info = summary(cmd);
        return `<button data-action="input" data-key="${cmd}" aria-pressed="${cmd===state.cmd}">
          ${controls(cmd)}<span><code>${cmd}</code><small class="${info.tone}">${info.text}</small></span>${icon('next')}</button>`;
      }).join('')}</div>
    </aside>`;
  }

  function origins(id) {
    return `<a target="_blank" rel="noreferrer" href="${escape(fighters[id].source)}">${escape(name(id))} · Wavu${icon('link')}</a>`;
  }
  function condition(cmd) {
    const notes = cmd === 'df+2' ? [state.from,state.to].filter(id=>['paul','reina','kazuya'].includes(id)).map(id=>s[id]) : [];
    return notes.join(' ') || s.primary;
  }
  function numeric(v) {
    if (v==null) return '—';
    return String(v).split(/(?<=[~/ ])/).map(part=>`<span class="token">${escape(part)}</span>`).join('<wbr>');
  }
  function singleMove(id,r) {
    return `<a class="move-name" data-action="source" href="${escape(sourceUrl(id,r))}" title="${s.opening} · ${escape(name(id))}">
      <span><small><i style="background:${fighters[id].color}"></i>${escape(name(id))}</small><b>${escape(r.name)}</b></span>${icon('link')}</a>`;
  }
  function itemLine(label,key,cls='') {
    return `<div class="data-line ${cls}"><span>${label}</span>${[state.from,state.to].map(id=>{
      const r=single(id,state.cmd);
      return `<b><span>${numeric(r && r[key])}</span></b>`;
    }).join('')}</div>`;
  }
  function differences(id,r,field,maximum) {
    const n = field === 'start' ? start(r) : null;
    const length = n !== null && maximum > 0 ? Math.min(100,n / maximum * 100) : 0;
    const raw = r[field];
    return `<div class="fig" style="--tone:${fighters[id].color}">
      <strong>${numeric(raw)}</strong>${field==='start' && n!==null ?
        `<div class="track" aria-hidden="true"><div style="width:${length}%"></div></div>` : ''}
    </div>`;
  }
  function flags(cmd) {
    const info = summary(cmd);
    if (!info.labels.length) return '';
    return `<div class="takeaway"><span class="fact-mark">${icon('swap')}</span>
      <span>${escape(name(state.to))}</span>
      ${info.labels.map(label=>`<strong>${label}</strong>`).join('')}
      </div>`;
  }
  function stats(rows) {
    return `<dl class="raw-stats">${[['start',s.start],['block',s.block],['hit',s.normal],['ch',s.counter],['level',s.level],['damage',s.damage]].map(([field,label])=>`<div><dt>${label}</dt><dd>${numeric(rows[field])}</dd></div>`).join('')}</dl>`;
  }
  function explainException(id,cmd) {
    const rows=entries(id,cmd);
    return `<div class="exception">
      <h3><span style="color:${fighters[id].color}">${escape(name(id))}</span>
        ${rows.length===1?'':`<small>${rows.length===0?s.unlisted:s.multi}</small>`}</h3>
      ${rows.length===0?`<p>${s.missing}</p><a class="text-link" data-action="source" href="${escape(sourceUrl(id))}">${s.source}${icon('link')}</a>`:''}
      ${rows.map((r,i)=>`<div class="record"><a data-action="source" href="${escape(sourceUrl(id,r))}">${rows.length>1?`${i+1} · `:''}${escape(r.name)} ${icon('link')}</a>${stats(r)}</div>`).join('')}
      </div>`;
  }
  function detail(cmd) {
    const a = single(state.from,cmd), b = single(state.to,cmd);
    if (!a || !b) {
      const counts = [state.from,state.to].map(id => entries(id,cmd).length);
      const notes = [counts.some(n=>n>1) && s.chooseNone, counts.includes(0) && s.noAssume];
      return `<div class="exception-pair">${explainException(state.from,cmd)}${explainException(state.to,cmd)}</div>
        <p class="context">${notes.filter(Boolean).join(' ')}</p>`;
    }
    const max = Math.max(20,...[a,b].map(start).filter(value=>value !== null));
    return `<div class="compare">
      <div class="data-line titles"><span>${s.fighter}</span>${singleMove(state.from,a)}${singleMove(state.to,b)}</div>
      <div class="data-line metric"><span>${s.start}</span>${differences(state.from,a,'start',max)}${differences(state.to,b,'start',max)}</div>
      <div class="data-line metric"><span>${s.block}</span>${differences(state.from,a,'block',max)}${differences(state.to,b,'block',max)}</div>
      ${itemLine(s.normal,'hit')}${itemLine(language==='en'?s.counter:s.counter+' · CH','ch')}${itemLine(s.level,'level','level')}${itemLine(s.damage,'damage')}
      </div>
      <div class="explanation"><p class="context">${condition(cmd)}</p></div>`;
  }
  function originalData() {
    return `<div class="notes"><span>${s.frameNote}</span><div>${origins(state.from)}${origins(state.to)}</div></div>`;
  }
  function findSimilar() {
    const rules=state.list.flatMap(cmd=>{
      const impact=start(single(state.from,cmd));
      return impact===null ? [] : [cmd.replace('+','')+'.s'+impact];
    });
    if (!rules.length) return '';
    const href=toolUrl('D',{...state,rules:rules.join(',')});
    return `<a data-view="D" href="${escape(href)}">${icon('find')}${s.jumpD}${icon('next')}</a>`;
  }
  function switchLab() {
    return `${pair()}<div class="workspace">
      <div class="rail">${moveList()}${practiceFocus()}</div>
      <section class="panel details">
        <div class="label-row">${commandHead(state.cmd)}
          ${flags(state.cmd)}
        </div>${detail(state.cmd)}
        <div class="rail-actions">
          <a data-action="view" data-view="B" href="${escape(toolUrl('B'))}">${icon('chart')}${s.jumpB}${icon('next')}</a>
          ${findSimilar()}
          <a data-action="view" data-view="E" href="${escape(toolUrl('E'))}">${icon('branch')}${s.jumpE}${icon('next')}</a>
        </div>
      </section>
    </div>${originalData()}`;
  }


  function selectCmd() {
    return `<div class="inline-inputs">${state.list.map(c=>`<button data-action="input" data-key="${c}" aria-pressed="${state.cmd===c}"><code>${c}</code></button>`).join('')}
      <button data-action="edit" aria-label="${s.edit}">${icon('edit')}</button></div>`;
  }
  function mini(id,side) {
    return `<button title="${s.pick}" aria-haspopup="dialog" data-action="fighter" data-key="${side}" class="mini">
      ${thumbnail(id,44)}<span><small>${s[side]}</small><b style="color:${fighters[id].color}">${escape(name(id))}</b></span>${icon('down')}</button>`;
  }
  function miniPair() {
    return `<div class="mini-pair">${mini(state.from,'from')}<button class="mini-swap" data-action="swap" aria-label="${s.swap}" title="${s.swap}">${icon('swap')}</button>${mini(state.to,'to')}</div>`;
  }
  function rosterStats() {
    const {bin,sort} = state;
    const rows = ids.map(id=>{
      const r=single(id,state.cmd);
      const count=entries(id,state.cmd).length;
      return {id, r, count, speed:start(r), guard:block(r)};
    });
    const bins = new Map();
    for (const row of rows) {
      const key = binFor(row.speed);
      bins.set(key,(bins.get(key)||0)+1);
    }
    const numericBins = [...bins.keys()].filter(key=>key !== 'other').sort((a,b)=>Number(a)-Number(b));
    const values = bins.has('other') ? [...numericBins,'other'] : numericBins;
    const max = Math.max(1,...bins.values());
    const most = Math.max(0,...numericBins.map(key=>bins.get(key)));
    const modes = numericBins.filter(key=>bins.get(key)===most);
    const caption = !most ? s.notRankedNote : modes.length === 1
      ? msg(s.firstCount,{n:most,f:modes[0]})
      : msg(s.tiedCount,{n:most,frames:modes.map(key=>'i'+key).join(' / ')});
    const ordered = rows.filter(row => bin === 'all' || binFor(row.speed) === bin);
    ordered.sort((a,b) => {
      const field = sort === 'start' ? 'speed' : 'guard';
      const x = a[field], y = b[field];
      if (x === null || y === null) return Number(x === null) - Number(y === null);
      return sort === 'start' ? x-y : y-x;
    });
    return {bins, values, max, caption, ordered};
  }
  const binTitle = key => key === 'other' ? s.notRanked : 'i'+key;
  function rosterRows() {
    const {bin,sort} = state;
    const {bins,values,max,caption,ordered} = rosterStats();
    const distribution = values.map(k=>{
      const n=bins.get(k), title=binTitle(k);
      const baseline=binFor(start(single(state.from,state.cmd)))===k;
      const target=binFor(start(single(state.to,state.cmd)))===k;
      return `<button class="bin${k==='other'?' other':''}" data-action="bin" data-key="${k}" aria-pressed="${bin===k}" title="${title} · ${n}">
        <strong>${n}</strong><span class="column" style="--height:${Math.max(.04,n/max)}"></span>
        <span class="tick">${title}</span><span class="dots">${baseline?'<i class="dot a"></i>':''}${target?'<i class="dot b"></i>':''}</span>
        </button>`;
    }).join('');
    const lines=ordered.map(({id,r,count})=>{
      const selected=id===state.from?'a':id===state.to?'b':'';
      const target=id===state.from?state.to:id;
      const label=escape(name(id));
      const result=r?`<td class="ro-start">${numeric(r.start)}</td><td class="ro-block">${numeric(r.block)}</td><td>${numeric(r.hit)}</td>`:
        `<td colspan="3" class="na">${count?s.multi:s.unlisted}</td>`;
      return `<tr class="pick-row ${selected}" data-target="${target}">
        <td><a data-action="pick-roster" data-view="A" data-key="${target}"
          href="${escape(toolUrl('A',{...state,to:target}))}" title="${s.compareThis} · ${escape(name(state.from))} → ${escape(name(target))}">
        ${thumbnail(id,34)}<span>${label}${selected?` <small>${selected==='a'?s.from:s.to}</small>`:''}</span></a></td>
        <td class="ro-move">${r?escape(r.name):'—'}</td>
        ${result}<td><a class="view-source" data-action="source" href="${escape(sourceUrl(id,r))}" aria-label="${label} · ${r?s.opening:s.source}" title="${r?s.opening:s.source}">${icon('link')}</a></td></tr>`;
    }).join('');
    return `<div class="panel distribution">
      <div class="chart-caption"><div><h2>${s.dist}</h2>
        <p>${caption}</p>
        <small>${msg(s.reliable,{n:ids.length-(bins.get('other')||0)})}</small></div>
        <div class="dots-key"><span><i class="dot a"></i>${escape(name(state.from))}</span><span><i class="dot b"></i>${escape(name(state.to))}</span></div><small class="bar-help">${s.pickBin}</small></div>
      <div class="histogram" style="--bins:${values.length}">${distribution}</div>
    </div>
    <section class="panel roster-table">
      <div class="label-row"><div><button class="filter" data-action="bin" data-key="all" aria-pressed="${bin==='all'}">${s.all} · ${ids.length}</button>
        ${bin!=='all'?`<button class="filter selected" data-action="bin" data-key="all">${bin==='other'?s.notRanked:'i'+bin} · ${ordered.length} ${icon('close')}</button>`:''}
        </div>
        <select id="sort-by" aria-label="${s.rank}"><option value="start" ${sort==='start'?'selected':''}>${s.rank}</option>
          <option value="block" ${sort==='block'?'selected':''}>${s.byBlock}</option></select>
      </div>
      <p class="ro-guide">${s.chooseRow}</p>
      <table aria-label="${s.explorer} · ${state.cmd}"><thead><tr><th>${s.fighter}</th><th class="ro-move">${s.moveName}</th><th class="ro-start">${s.start}</th><th class="ro-block">${s.block}</th><th>${s.normal}</th><th><span class="visually-hidden">${s.source}</span></th></tr></thead>
        <tbody>${lines}</tbody></table>
      <p class="context">${s.notRankedNote} ${s.frameNote}</p></section>`;
  }
  function frameExplorer() {
    return `<section class="roster-head">${miniPair()}${selectCmd()}</section>
      <div class="plot-top">${commandHead(state.cmd)}<a class="text-button" data-action="view" data-view="A" href="${escape(toolUrl('A'))}">${s.jumpA} ${icon('next')}</a></div>
      ${rosterRows()}`;
  }
  function frameReview(){
    const {round} = state;
    const {cmd,from,to}=state;
    const a=single(from,cmd),b=single(to,cmd);
    const done=round.every(c=>marks.has(c));
    const repeat=round.filter(c=>marks.get(c)==='no');
    const total=round.filter(c=>marks.has(c)).length;
    const index=round.indexOf(cmd);
    const progress = `<div class="review-status"><span>${s.reviewTitle}</span><span>${total} / ${round.length}</span></div>
      <div class="segments">${round.map(c=>`<i class="${marks.get(c)||''}"></i>`).join('')}</div>`;
    const question = a && b && start(a)!==null && start(b)!==null && block(a)!==null && block(b)!==null ?
      msg(s.practiceQ,{to:escape(name(to)),from:escape(name(from))}) : s.unknownQ;
    const grading = `<div class="review-actions">
      <button class="second" data-action="mark" data-key="no">${icon('rotate')}${s.again}</button>
      <button class="primary" data-action="mark" data-key="yes">${icon('check')}${s.got}</button></div>`;
    const answer = `<div class="revealed"><div class="label-row">${commandHead(cmd)}${flags(cmd)}</div>${detail(cmd)}${grading}</div>`;
    const prompt = `<div class="question">
        <div class="question-art">${portrait(to,'review-art')}</div>
        <small>${String(index+1).padStart(2,'0')} / ${String(round.length).padStart(2,'0')}</small>
        ${commandHead(cmd)}
        <h2>${question}</h2>
        ${a?`<p><b style="color:var(--from)">${escape(name(from))}</b> · ${s.start} ${escape(a.start)} · ${s.block} ${escape(a.block)}</p>`:''}
        <button class="primary" data-action="reveal">${icon('reveal')}${s.reveal}</button>
      </div>`;
    const finish = `<div class="finish"><div class="finished-mark">${icon('check')}</div>
      <h2>${s.finish}</h2><p>${s.known} · ${total-repeat.length}　${s.no} · ${repeat.length}</p>
      <p>${s.try}</p>
      <div class="review-actions"><button class="second" data-action="restart">${icon('rotate')}${s.restart}</button>
      ${repeat.length?`<button class="primary" data-action="redo">${s.redo}</button>`:''}</div></div>`;
    return `<section class="roster-head">${miniPair()}<a class="text-button" data-action="view" data-view="A" href="${escape(toolUrl('A'))}">${s.jumpA}${icon('next')}</a></section>
      <div class="review-grid">
        <div class="panel study">${progress}${done?finish:reveal?answer:prompt}</div>
        <aside class="panel queue">
          <div class="label-row"><h2>${s.queue}</h2><button class="subtle" data-action="edit">${icon('edit')}${s.edit}</button></div>
          ${round.map(c=>`<button class="queue-item ${marks.get(c)||''}" data-action="study" data-key="${c}" aria-pressed="${cmd===c&&!done}">
            ${controls(c)}<code>${c}</code><span>${s[marks.get(c)||'newCard']}</span></button>`).join('')}
        </aside>
      </div>${originalData()}`;
  }


  function openBox(title,content,type,initial) {
    dialog.className=type;
    dialog.innerHTML=`<div class="label-row"><h2 id="picker-title">${title}</h2>
      <button data-action="close" class="icon-btn" aria-label="${s.close}">${icon('close')}</button></div>${content}`;
    dialog.showModal();
    dialog.querySelector(initial)?.focus({preventScroll:true});
  }
  function openFighters(current,label,onSelect,forbidden) {
    pickResult=onSelect;
    const cards=ids.map(id=>`<button class="roster-pick" data-action="choose" data-key="${id}"
        style="--tone:${fighters[id].color}" aria-pressed="${current===id}" ${id===forbidden?'disabled':''}>
        ${portrait(id)}<span>${escape(name(id))}</span></button>`).join('');
    openBox(label,
      `<label class="search-box">${icon('find')}<input id="name-search" type="search" autocomplete="off"
      placeholder="${s.pickSearch}" aria-label="${s.pickSearch}"></label>
      <div id="choose-list">${cards}</div><p id="no-results" hidden>${s.empty}</p>`,
      'fighters-box',innerWidth>700?'#name-search':'.icon-btn');
  }
  function chooseFighter(side) {
    openFighters(state[side],s.pick+' · '+s[side],key=>{
      changePair(side==='from'?key:state.from,side==='to'?key:state.to,
        `[data-action="fighter"][data-key="${side}"]`);
    },side==='from'?state.to:state.from);
  }
  function draftList() {
    return draft.list.map(c=>`<button class="tag" data-action="remove" data-key="${c}"
      aria-label="${s.remove} ${c}"><code>${c}</code>${icon('close')}</button>`).join('');
  }
  function draftPad() {
    const cmd = keyFor(draft.dir,draft.b);
    return `<div class="input-picker">
      <div class="stick">${dirs.map((d,i)=>`<button aria-label="${s.dir[i]}" title="${s.dir[i]}"
        data-action="direction" data-key="${d}" aria-pressed="${d===draft.dir}">
        ${d?`<span class="tk-dir ${d}"></span>`:'<b>·</b>'}</button>`).join('')}</div>
      <div>${icon('add')}</div>
      <div class="buttons">${buttons.map((b,i)=>`<button data-action="button" data-key="${b}" title="${s.hand[i]}"
        aria-label="${s.hand[i]} ${padMap[state.pad][i]}" aria-pressed="${b===draft.b}">${padMap[state.pad][i]}</button>`).join('')}</div>
      </div><div class="preview-cmd">${controls(cmd)}<code>${cmd}</code>${moveLabel(cmd)}</div>`;
  }
  function editList(){
    draft = {pending:false,list:[...state.list],dir:state.cmd.includes('+')?state.cmd.split('+')[0]:'',b:state.cmd.slice(-1),selected:state.cmd};
    openBox(s.editor,`<p>${s.editorHelp}</p>
      <div id="draft-list">${draftList()}</div><div id="draft-pad">${draftPad()}</div>
      <form id="add-input"><input id="new-input" placeholder="${s.type}" aria-label="${s.type}" value="${state.cmd}"
      autocomplete="off" spellcheck="false" autocapitalize="off" maxlength="24">
      <button class="second" type="submit">${icon('add')}${s.add}</button></form>
      <p id="error" role="status"></p><div class="editor-end">
        <button class="subtle" data-action="reset">${icon('rotate')}${s.reset}</button>
        <button class="primary" data-action="apply">${s.done}</button></div>`,
      'edit-box','.icon-btn');
  }
  function updateDraft(cmd,focus='') {
    if (cmd) {
      draft.dir=cmd.includes('+') ? cmd.split('+')[0] : '';
      draft.b=cmd.slice(-1);
      dialog.querySelector('#draft-pad').innerHTML=draftPad();
    }
    dialog.querySelector('#draft-list').innerHTML=draftList();
    dialog.querySelector('#error').textContent='';
    dialog.querySelector('[data-action="apply"]').disabled=!draft.list.length && !draft.pending;
    if(focus) dialog.querySelector(focus)?.focus({preventScroll:true});
  }
  function submitInput() {
    const field=dialog.querySelector('#new-input');
    const cmd=parse(field.value);
    const status=dialog.querySelector('#error');
    if (!cmd) {status.textContent=s.invalid; return;}
    if (draft.list.includes(cmd)) {draft.selected=cmd;draft.pending=false;status.textContent=s.already;return;}
    if (draft.list.length>=limit) {status.textContent=s.full;return;}
    draft.selected=cmd;draft.pending=false;
    draft.list.push(cmd);
    field.value=cmd;
    updateDraft(cmd);
    status.textContent=s.edited+' · '+cmd;
    field.select();
  }
  function publicUrl(relative) {
    const folder = {hans:'',hant:'zh-Hant/',en:'en/'}[language];
    return 'https://tekken8movelist.github.io/' + folder + relative;
  }
  function summaryText() {
    if (extension) return [`TEKKEN 8 · ${title} · ${pads[state.pad]}`,publicUrl(toolUrl(view)),
      '',extension.summary(),'','TEKKEN 8 Movelist · Wavu Wiki'].join('\n');
    if (view === 'B') {
      const {bins,values,caption,ordered} = rosterStats();
      const lines = [
        `TEKKEN 8 · ${title} · ${state.cmd} · ${moveLabel(state.cmd)}`,
        publicUrl(toolUrl(view)),
        '', s.dist + ' · ' + ids.length,
        values.map(key => binTitle(key)+' × '+bins.get(key)).join('   '),
        caption,
      ];
      if (state.bin !== 'all') {
        lines.push('',binTitle(state.bin)+' · '+ordered.length,
          ordered.map(row => name(row.id)).join(language === 'en' ? ', ' : '、'));
      }
      if (bins.has('other')) lines.push('',s.notRankedNote);
      lines.push('',s.version,'TEKKEN 8 Movelist · Wavu Wiki');
      return lines.join('\n');
    }
    const lines = [
      `TEKKEN 8 · ${title} · ${name(state.from)} → ${name(state.to)} · ${pads[state.pad]}`,
      publicUrl(toolUrl(view)),
    ];
    if (view === 'C') {
      // Send a playable exercise without revealing the answers or the sender's grades.
      lines.push('',s.reviewIntro,...state.round.map(cmd=>cmd+' · '+moveLabel(cmd)));
      return lines.join('\n');
    }
    lines.push(`${s.start} / ${s.block} / ${s.normal} / CH`);
    function describe(id,cmd) {
      const item=single(id,cmd);
      if (!item) return entries(id,cmd).length ? s.multi : s.unlisted;
      return [item.start,item.block,item.hit,item.ch].join(' / ');
    }
    for (const cmd of [state.cmd,...state.list.filter(c=>c!==state.cmd)]) {
      lines.push('',cmd+' · '+moveLabel(cmd),
        ...[state.from,state.to].map(id=>name(id)+'   '+describe(id,cmd)));
      if (cmd==='df+2' && condition(cmd)!==s.primary) lines.push(condition(cmd));
    }
    lines.push('',s.frameNote,s.version,'Wavu Wiki · '+s.source);
    for (const id of [state.from,state.to]) {
      lines.push(publicUrl(sourceUrl(id,single(id,state.cmd))));
    }
    return lines.join('\n');
  }
  function share() {
    openBox(s.share,`<p>${s.shareHelp}</p>
        <textarea readonly aria-label="${s.copy}" id="output" rows="11"></textarea>
        <div class="editor-end"><button class="second" data-action="copylink">${icon('link')}${s.copyLink}</button>
        <button class="primary" data-action="copy">${icon('copy')}${s.copy}</button></div>
        <p role="status" id="copy-result"></p>`,
      'share-box','.icon-btn');
    dialog.querySelector('#output').value=summaryText();
  }
  async function copy(link) {
    const field = dialog.querySelector('#output');
    const result = dialog.querySelector('#copy-result');
    const text = link ? publicUrl(toolUrl(view)) : summaryText();
    result.textContent = '';
    field.value = text;
    try {
      await navigator.clipboard.writeText(text);
    } catch (_) {
      if (dialog.open && field.isConnected && field.value === text) {
        field.focus({preventScroll:true});
        field.select();
        result.textContent = s.manual;
      }
      return;
    }
    if (field.value === text) result.textContent = s.copied;
    emit('share');
  }
  dialog.addEventListener('submit',event=>{
    if (event.target.id !== 'add-input') return;
    event.preventDefault();
    submitInput();
  });
  dialog.addEventListener('input',e=>{
    if (e.target.id==='new-input'){
      const cmd=parse(e.target.value);
      draft.pending=!!e.target.value.trim();
      if(cmd)updateDraft(cmd);
      else {
        dialog.querySelector('#error').textContent=draft.pending?s.invalid:'';
        dialog.querySelector('[data-action="apply"]').disabled=!draft.list.length;
      }
    }
    if(e.target.id==='name-search'){
      const normalize=v=>v.toLowerCase().replace(/[\s.-]/g,'');
      const query=normalize(e.target.value);
      let hits=0;
      dialog.querySelectorAll('.roster-pick').forEach(btn=>{
        const id=btn.dataset.key;
        btn.hidden=!normalize([name(id),fighters[id].en,id].join(' ')).includes(query);
        if(!btn.hidden)hits++;
      });
      dialog.querySelector('#no-results').hidden=!!hits;
    }
  });
  dialog.addEventListener('click', e=>{
    const box=dialog.getBoundingClientRect();
    if(e.target===dialog && (e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)) dialog.close();
  });


  function draw(focus,message) {
    syncLinks();
    document.body.classList.toggle('pad-ps',state.pad==='ps');
    document.body.classList.toggle('pad-xb',state.pad==='xb');
    document.documentElement.style.setProperty('--from',fighters[state.from].color);
    document.documentElement.style.setProperty('--to',fighters[state.to].color);
    const content = extension ? extension.render : {A:switchLab, B:frameExplorer, C:frameReview}[view];
    main.innerHTML = bar() + (state.invalid ? `<p class="unsupported">${s.selectFrom}</p>` : '') + content();
    if (focus) {
      const el = main.querySelector(focus);
      el?.focus({preventScroll:true});
      if (view === 'C' && el?.closest('.study')) {
        main.querySelector('.study').scrollIntoView({block:'start'});
      } else {
        el?.scrollIntoView({block:'nearest',inline:'nearest'});
      }
      if (!extension) notice.textContent = `${name(state.from)} → ${name(state.to)} · ${state.cmd} · ${title}`;
    }
    if (extension) notice.textContent = message || title;
    extension?.afterRender?.();
  }
  function commit(focus,action,message) {
    state.invalid = false;
    writeSelection();
    draw(focus,message);
    if (action) emit(action);
  }
  function changePair(from,to,focus) {
    if (state.from===from && state.to===to) return;
    state.from=from;
    state.to=to;
    state.bin='all';
    resetReview();
    commit(focus, view==='A' ? 'compare' : null);
  }
  function applyInputs() {
    if (draft.pending) submitInput();
    if (draft.pending || !draft.list.length) return;
    dialog.close();
    const cmd = draft.list.includes(draft.selected) ? draft.selected : draft.list[0];
    const edited = draft.list.join(',') !== state.list.join(',');
    const changed = state.cmd !== cmd;
    if (!edited && !changed) return;
    state.list=draft.list;
    state.cmd=cmd;
    state.bin='all';
    resetReview();
    const action = view==='A' ? 'compare' : view==='B' && changed ? 'filter' : null;
    commit('[data-action="edit"]',action);
    if (edited) emit('customize');
  }
  function grade(key) {
    if (!reveal) return;
    const {cmd,round} = state;
    marks.set(cmd,key);
    reveal=false;
    const pos=round.indexOf(cmd);
    const next=[...round.slice(pos+1),...round.slice(0,pos)].find(c=>!marks.has(c));
    if (next) {
      state.cmd=next;
      commit('[data-action="reveal"]');
    } else {
      commit('[data-action="restart"]','finish');
    }
  }

  // A fragment can change through a shared link to this same document.
  window.addEventListener('hashchange',()=>{
    if (location.hash === fragment()) return;
    if (dialog.open) dialog.close();
    state=readState();
    readExtension();
    marks.clear();
    reveal=false;
    draw();
  });
  dialog.addEventListener('keydown',event=>{
    if (event.isComposing || event.key!=='Enter' || event.target.id!=='name-search') return;
    event.preventDefault();
    dialog.querySelector('.roster-pick:not([hidden]):not(:disabled)')?.click();
  });
  main.addEventListener('change',event=>{
    if (event.target.id!=='sort-by' || event.target.value===state.sort) return;
    state.sort=event.target.value;
    commit('#sort-by','filter');
  });
  main.addEventListener('click',event=>{
    if (event.defaultPrevented) return;
    const link=event.target.closest('a');
    if (link) {
      if (link.dataset.action==='source') emit('source');
      return;
    }
    // Keep a real anchor in each row so keyboard and modified link clicks work.
    const row=view==='B' && event.target.closest('.pick-row');
    if (row && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey
        && !window.getSelection()?.toString()) {
      row.querySelector('[data-action="pick-roster"]').click();
      return;
    }
    const btn=event.target.closest('button[data-action]');
    if (!btn || btn.disabled) return;
    const {action,key}=btn.dataset;
    if (extension && action!=='pad' && action!=='share') return;
    const selector=`[data-action="${action}"][data-key="${key}"]`;
    switch (action) {
      case 'pad':
        if (state.pad===key) return;
        state.pad=key;
        commit(selector,'pad');
        break;
      case 'input':
        if (state.cmd===key) return;
        state.cmd=key;
        state.bin='all';
        commit(selector,view==='A' ? 'compare' : 'filter');
        break;
      case 'swap':
        changePair(state.to,state.from,'[data-action="swap"]');
        break;
      case 'fighter':
        chooseFighter(key);
        break;
      case 'bin': {
        const next=key===state.bin ? 'all' : key;
        if (next===state.bin) return;
        state.bin=next;
        commit(next==='all' ? '.filter' : selector,'filter');
        break;
      }
      case 'reveal':
        reveal=true;
        commit('[data-action="mark"]','reveal');
        break;
      case 'mark':
        grade(key);
        break;
      case 'study':
        state.cmd=key;
        marks.delete(key);
        reveal=false;
        commit('[data-action="reveal"]');
        break;
      case 'restart':
        resetReview();
        state.cmd=state.round[0];
        commit('[data-action="reveal"]');
        break;
      case 'redo':
        state.round=state.round.filter(c=>marks.get(c)==='no');
        marks.clear();
        state.cmd=state.round[0];
        reveal=false;
        commit('[data-action="reveal"]');
        break;
      case 'edit':
        editList();
        break;
      case 'share':
        share();
        break;
    }
  });

  dialog.addEventListener('click',event=>{
    const btn=event.target.closest('button[data-action]');
    if (!btn || btn.disabled) return;
    const {action,key}=btn.dataset;
    const field=dialog.querySelector('#new-input');
    switch (action) {
      case 'choose':
        dialog.close();
        pickResult?.(key);
        break;
      case 'close':
        dialog.close();
        break;
      case 'copy':
      case 'copylink':
        copy(action==='copylink');
        break;
      case 'reset':
        draft.pending=false;
        draft.list=options(state.from,state.to,'df+2');
        draft.selected=draft.list[0];
        field.value=draft.selected;
        updateDraft(draft.selected);
        break;
      case 'remove':
        if (parse(field.value)===key) {
          field.value='';
          draft.pending=false;
        }
        draft.list=draft.list.filter(c=>c!==key);
        updateDraft(null,'#draft-list button, #draft-pad button');
        break;
      case 'direction':
      case 'button':
        draft.pending=true;
        field.value=keyFor(action==='direction'?key:draft.dir, action==='button'?key:draft.b);
        updateDraft(field.value,`[data-action="${action}"][data-key="${key}"]`);
        break;
      case 'apply':
        applyInputs();
        break;
    }
  });
  draw();
})();
