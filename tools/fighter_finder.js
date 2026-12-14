function createTool(api) {
  const {s, fighters, records, main, escape: esc, icon, controls, moveLabel, start, block, parse, url, commit} = api;
  const ids = Object.keys(fighters).sort((a, b) => fighters[a].en.localeCompare(fighters[b].en, 'en'));
  const commands = ['', 'df', 'd', 'db', 'b', 'f', 'uf', 'u', 'ub'].flatMap(dir =>
    ['1', '2', '3', '4'].map(button => dir ? dir + '+' + button : button));
  const groups = {all:s.ffAll, match:s.ffMatch, near:s.ffNear, miss:s.ffMiss, unknown:s.ffUnknown};
  const metrics = {
    s: {key:'start', title:s.ffStart, symbol:'≤', initial:15, min:1, read:start},
    b: {key:'block', title:s.ffBlock, symbol:'≥', initial:-9, min:-60, read:block},
    h: {key:'hit', title:s.ffHit, symbol:'≥', initial:0, min:-60,
      read:row => /^[+-]?\d+$/.test(row.hit) && Number.isSafeInteger(Number(row.hit)) ? Number(row.hit) : null},
  };
  const preset = 'df1.s13,df2.s15,df2.b-9';
  const maxRules = 6;
  const name = id => fighters[id].name;
  const signed = n => n > 0 ? '+' + n : String(n).replace('-', '−');
  const limitText = (metric,n) => metric === 's' ? 'i' + n : signed(n);
  const line = rule => rule.cmd + ' ' + metrics[rule.metric].title + ' ' +
    metrics[rule.metric].symbol + ' ' + limitText(rule.metric, rule.threshold);
  const joinNames = items => items.map(name).join(api.language === 'en' ? ', ' : '、');
  const other = id => id === 'kazuya' ? 'king' : 'kazuya';
  let rules, group, from, to, invalid;
  const undo = [];

  function decode(raw) {
    if (!raw || raw.length > 96) return null;
    const pieces = raw.split(',');
    if (pieces.length > maxRules) return null;
    const parsed = [];
    for (const token of pieces) {
      const parts = /^([a-z]{0,2}[1-4])\.([sbh])(-?\d{1,2})$/.exec(token);
      if (!parts) return null;
      const cmd = parse(parts[1]), metric = parts[2], threshold = Number(parts[3]);
      if (!commands.includes(cmd) || threshold < metrics[metric].min || threshold > 60 ||
          parsed.some(r => r.cmd === cmd && r.metric === metric)) return null;
      parsed.push({cmd, metric, threshold});
    }
    return parsed;
  }
  function read(p) {
    const one = key => p.getAll(key).length === 1 ? p.get(key) : null;
    const chosen = decode(one('rules'));
    rules = chosen || decode(preset);
    group = Object.hasOwn(groups, one('group')) ? one('group') : 'all';
    from = ids.includes(one('from')) ? one('from') : 'king';
    to = ids.includes(one('to')) && one('to') !== from ? one('to') : other(from);
    invalid = (p.has('rules') && !chosen) || (p.has('group') && one('group') !== group) ||
      (p.has('from') && one('from') !== from) || (p.has('to') && one('to') !== to);
    undo.length = 0;
  }
  function params() {
    const encoded = rules.map(r => r.cmd.replace('+', '') + '.' + r.metric + r.threshold);
    return {from, to, rules:encoded.join(','), group};
  }
  function context() {
    const list = [...new Set(rules.map(r => r.cmd))];
    return {from, to, cmd:list[0], list};
  }
  function evaluate(id) {
    const cells = rules.map(rule => {
      const rows = records[id][rule.cmd] || [];
      const value = rows.length === 1 ? metrics[rule.metric].read(rows[0]) : null;
      const gap = value === null ? null : rule.metric === 's'
        ? value - rule.threshold : rule.threshold - value;
      return {rows, gap};
    });
    const misses = cells.filter(c => c.gap > 0).length;
    const status = cells.some(c => c.gap === null) ? 'unknown'
      : misses === 0 ? 'match' : misses === 1 ? 'near' : 'miss';
    return {id, status, cells};
  }
  function evaluateAll() {
    const buckets = {match:[], near:[], miss:[], unknown:[]};
    for (const id of ids) {
      const candidate = evaluate(id);
      buckets[candidate.status].push(candidate);
    }
    const added = undo.at(-1)?.added || [];
    buckets.match.sort((a,b) => Number(added.includes(b.id)) - Number(added.includes(a.id)));
    return {all:Object.values(buckets).flat(), ...buckets};
  }
  // A one-filter change can admit only complete records that miss just that filter.
  function minimum(index, near) {
    const possible = near.filter(r => r.cells[index].gap > 0);
    if (!possible.length) return null;
    const gap = Math.min(...possible.map(r => r.cells[index].gap));
    const added = possible.filter(r => r.cells[index].gap === gap).map(r => r.id);
    const rule = rules[index];
    return {gap, added, threshold:rule.threshold + (rule.metric === 's' ? gap : -gap)};
  }

  function options(items, selected, label, disabled = () => false) {
    return items.map(v => `<option value="${esc(v)}"${v === selected ? ' selected' : ''}${disabled(v) ? ' disabled' : ''}>${esc(label(v))}</option>`).join('');
  }
  function commandLabel(cmd) {
    const face = api.pad() === 'num' ? '' : moveLabel(cmd).split(' · ')[1];
    return face ? cmd + ' ' + face : cmd;
  }
  function editor(rule, i) {
    const {cmd, metric, threshold} = rule;
    const taken = (input, field) => rules.some((r,j) => j !== i && r.cmd === input && r.metric === field);
    const limits = Array.from({length:61 - metrics[metric].min}, (_,j) => metrics[metric].min + j);
    const select = (key, label, items) => `<select data-ff-field="${key}" aria-label="${esc(label)} ${i+1}">${items}</select>`;
    return `<div class="ff-rule" data-ff-rule="${i}">
      <span class="ff-diagram" title="${esc(moveLabel(cmd))}">${controls(cmd)}</span>
      ${select('cmd', s.ffInput, options(commands, cmd, commandLabel, c => taken(c, metric)))}
      ${select('metric', s.ffMetric, options(Object.keys(metrics), metric, k => metrics[k].title+' '+metrics[k].symbol, m => taken(cmd, m)))}
      ${select('threshold', s.ffLimit, options(limits, threshold, n => limitText(metric, n)))}
      <button type="button" data-ff-remove="${i}" aria-label="${esc(s.ffRemove)} ${i+1}"${rules.length === 1 ? ' disabled' : ''}>${icon('close')}</button>
    </div>`;
  }
  function suggestion(rule, i, near) {
    const plan = minimum(i, near);
    if (!plan) return '';
    const {gap, added, threshold} = plan;
    const gain = s.ffGain.replace('{n}', added.length);
    return `<button type="button" class="ff-change" data-ff-relax="${i}">
      <span class="ff-change-line"><b>${esc(line(rule))}</b> → <strong>${limitText(rule.metric,threshold)}</strong>
        <span>${s.ffStep.replace('{n}',gap)}</span></span>
      <span class="ff-names">${esc(joinNames(added))}</span>
      <span class="ff-gain">${gain} ${icon('next')}</span>
    </button>`;
  }
  function rulePanels(data) {
    const plans = rules.map((rule,i) => suggestion(rule, i, data.near)).join('');
    return `<div class="ff-panels">
      <section class="panel ff-editor" aria-labelledby="ff-rules">
        <div class="ff-heading"><h2 id="ff-rules">${s.ffRules} <small>${rules.length} / ${maxRules}</small></h2>
          <button type="button" class="ff-link" data-ff-reset>${icon('rotate')}${s.reset}</button></div>
        ${rules.map(editor).join('')}
        <button type="button" class="ff-add" data-ff-add${rules.length === maxRules ? ' disabled' : ''}>${icon('add')}${s.ffAdd}</button>
      </section>
      <section class="panel ff-plans" aria-labelledby="ff-relax">
        <div class="ff-heading"><h2 id="ff-relax">${s.ffRelax}</h2>
          <button type="button" class="ff-link" data-ff-undo${undo.length ? '' : ' disabled'}>${icon('rotate')}${s.ffUndo}</button></div>
        <p>${plans ? s.ffMinimum : s.ffNoGain}</p>${plans}
      </section>
    </div>`;
  }
  function cell(id, {rows,gap}, i) {
    const rule = rules[i], metric = metrics[rule.metric];
    const result = gap === null ? 'check' : gap > 0 ? 'fail' : 'pass';
    const mark = gap === null ? '?' : gap > 0 ? '×' : '✓';
    const source = (row,j) => {
      const value = row ? row[metric.key].replaceAll('-', '−') : s.ffMissing;
      const text = rows.length > 1 ? (j+1) + ' · ' + value : value;
      const href = fighters[id].file + '#' + (row ? row.anchor : 'attacks');
      const label = [name(id), rule.cmd, row?.name, metric.title, text, s.source].filter(Boolean).join(' · ');
      return `<a href="${esc(href)}" data-action="source" aria-label="${esc(label)}" title="${esc(label)}">${esc(text)}</a>`;
    };
    return `<td class="ff-cell ${result}"><span class="ff-key">${rule.cmd} · ${metric.title}</span>
      <div><b>${mark}</b><span>${rows.length > 1 ? '<small>'+s.multi+'</small>' : ''}${rows.length ? rows.map(source).join('') : source(null)}</span></div></td>`;
  }
  function tableRow({id, cells, status}) {
    const person = fighters[id];
    const added = undo.at(-1)?.added.includes(id) || false;
    const compare = id === from ? `<span class="ff-base">${s.ffBase}</span>`
      : `<a data-ff-compare="${id}" data-tool="switch" data-entry="tools"
          aria-label="${esc(s.ffCompare + ' · ' + name(from) + ' → ' + name(id))}"
          href="${esc(url('A', {...context(), to:id}))}">${s.ffCompare}${icon('next')}</a>`;
    return `<tr data-ff-id="${id}" data-ff-status="${status}"${added ? ' class="ff-new"' : ''}>
      <th scope="row"><a href="${esc(person.file)}#attacks" data-action="source">
        <img src="${api.prefix}avatars/${id}.webp" width="34" height="34" loading="lazy" alt="">
        ${esc(person.name)}</a></th>
      ${cells.map((c,i) => cell(id,c,i)).join('')}
      <td class="ff-state">${added ? s.ffNew : groups[status]}</td><td class="ff-action">${compare}</td></tr>`;
  }
  function table(data) {
    const items = data[group];
    const head = rules.map(r => `<th scope="col"><code>${r.cmd}</code>
      <span>${metrics[r.metric].title} ${metrics[r.metric].symbol} ${limitText(r.metric,r.threshold)}</span></th>`).join('');
    return `<section class="ff-results" aria-labelledby="ff-results">
      <div class="ff-heading"><h2 id="ff-results" tabindex="-1">${s.ffResults} <small>${items.length} / ${ids.length}</small></h2>
        <button class="ff-edit" type="button" data-ff-edit>↑ ${s.ffRules}</button>
        <label>${s.ffFrom} <select data-ff-from>${options(ids,from,name)}</select></label></div>
      <p>${s.ffHint}</p>
      ${items.length ? `<table class="ff-table" data-ff-count="${rules.length}" aria-label="${s.ffResults}">
        <thead><tr><th scope="col">${s.fighter}</th>${head}<th scope="col">${s.ffStatus}</th><th scope="col">${s.lab}</th></tr></thead>
        <tbody>${items.map(tableRow).join('')}</tbody>
      </table>` : `<div class="ff-empty">${s.ffEmpty} <button type="button" data-ff-show>${s.ffShowAll}</button></div>`}
    </section>`;
  }
  function render() {
    const data = evaluateAll();
    const preview = group === 'all' ? data.match : data[group];
    const previewSize = api.language === 'en' ? 2 : 3;
    return `<div class="ff">
      ${invalid ? `<p class="ff-invalid" role="alert">${s.ffInvalid}</p>` : ''}
      <div class="ff-stats" role="group" aria-label="${s.ffGroup}">
        ${Object.entries(groups).map(([key, title]) => `<button type="button" data-ff-group="${key}" aria-pressed="${group === key}">
          <strong>${data[key].length}</strong><span>${title}</span></button>`).join('')}
      </div>
      <button class="ff-jump" type="button" data-ff-jump>
        <span>${esc(joinNames(preview.slice(0, previewSize).map(item => item.id)))}${preview.length > previewSize ? '…' : ''}</span>
        <b>${s.ffResults} ↓</b>
      </button>
      ${rulePanels(data)}
      <p class="ff-note">${s.ffHow}</p>
      ${table(data)}
    </div>`;
  }
  function summary() {
    const data = evaluateAll();
    return [
      ...rules.map(line),
      Object.keys(groups).map(k => groups[k] + ' ' + data[k].length).join(' · '),
      groups[group === 'all' ? 'match' : group] + ' — ' +
        (joinNames((group === 'all' ? data.match : data[group]).map(item => item.id)) || '—'),
    ].join('\n');
  }
  const focusField = (index, field) => `[data-ff-rule="${index}"] [data-ff-field="${field}"]`;
  function change(next, focus, clear = true) {
    rules = next;
    invalid = false;
    if (clear) undo.length = 0;
    const data = evaluateAll();
    api.emit('customize');
    commit('filter', focus, s.ffMatch + ' ' + data.match.length + ' / ' + ids.length);
  }
  main.addEventListener('change', event => {
    const el = event.target;
    if (el.matches('[data-ff-from]')) {
      const previous = from;
      from = el.value;
      if (to === from) to = previous;
      commit('customize','[data-ff-from]');
      return;
    }
    const key = el.dataset.ffField;
    if (!key) return;
    const index = Number(el.closest('[data-ff-rule]').dataset.ffRule);
    const next = rules.map(rule => ({...rule}));
    next[index][key] = key === 'threshold' ? Number(el.value) : el.value;
    if (key === 'metric') next[index].threshold = metrics[el.value].initial;
    change(next, focusField(index,key));
  });
  main.addEventListener('click', event => {
    const button = event.target.closest('.ff button');
    if (!button || button.disabled) return;
    const d = button.dataset;
    if (d.ffJump !== undefined || d.ffEdit !== undefined) {
      const target = d.ffJump !== undefined ? '#ff-results' : `[data-ff-group="${group}"]`;
      const element = main.querySelector(target);
      element.focus({preventScroll:true});
      element.scrollIntoView({block:'start'});
    } else if (d.ffGroup || button.hasAttribute('data-ff-show')) {
      group = d.ffGroup || 'all';
      commit('filter', `[data-ff-group="${group}"]`);
    } else if (button.hasAttribute('data-ff-add') && rules.length < maxRules) {
      const cmd = ['uf+4','1','b+1','d+4','df+1','df+2',...commands]
        .find(input => !rules.some(r => r.cmd === input));
      change([...rules,{cmd,metric:'s',threshold:15}], focusField(rules.length,'cmd'));
    } else if (d.ffRemove !== undefined && rules.length > 1) {
      const index = Number(d.ffRemove);
      change(rules.filter((_,i) => i !== index), focusField(Math.min(index,rules.length-2),'cmd'));
    } else if (button.hasAttribute('data-ff-reset')) {
      group = 'all';
      change(decode(preset), '[data-ff-reset]');
    } else if (d.ffRelax !== undefined) {
      const i = Number(d.ffRelax);
      const plan = minimum(i, evaluateAll().near);
      if (!plan) return;
      undo.push({rules, group, added:plan.added});
      api.emit('relax');
      if (group !== 'all') group = 'match';
      change(rules.map((rule,j) => j === i ? {...rule,threshold:plan.threshold} : rule), '[data-ff-undo]', false);
    } else if (button.hasAttribute('data-ff-undo') && undo.length) {
      const previous = undo.pop();
      group = previous.group;
      change(previous.rules, undo.length ? '[data-ff-undo]' : '[data-ff-reset]', false);
    }
  });
  return {read,params,render,summary,context};
}
