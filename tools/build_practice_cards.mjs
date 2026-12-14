// Render the social images from dedicated, offline HTML artboards.
// Rebuild the practice pages first, then run node tools/build_practice_cards.mjs
// with the validation gate's NODE_PATH and Chrome. No page scripts are run.
// Append tool keys to refresh only those cards, e.g. finder strings.
import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const site = join(dirname(fileURLToPath(import.meta.url)), '..', 'docs');
const locales = {
  hans: { dir: '', chart: '{n} 名角色的首击发生帧', quiz: '最快第几帧命中？' },
  hant: { dir: 'zh-Hant', chart: '{n} 名角色的首擊發生幀', quiz: '最快第幾幀命中？' },
  en: { dir: 'en', chart: 'Startup across {n} fighters', quiz: 'How fast does it hit?' },
};
const files = {
  switch: 'switch-lab.html', explorer: 'frame-explorer.html', review: 'frame-review.html',
  finder: 'fighter-finder.html', strings: 'string-map.html',
};
const selected = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(files);
for (const key of selected) assert.ok(Object.hasOwn(files, key), 'Unknown practice tool: ' + key);
const captions = {
  hans: { match:'满足条件', verify:'资料不足', stop:'停手', mid:'中段', low:'下段', stance:'按住 F 转 DSS' },
  hant: { match:'符合條件', verify:'資料不足', stop:'停手', mid:'中段', low:'下段', stance:'按住 F 轉 DSS' },
  en: { match:'Match all filters', verify:'Need more data', stop:'Stop', mid:'Mid', low:'Low', stance:'Hold F → DSS' },
};
const input = 'df+2';
const width = 1200, height = 630;
const image = file => 'data:image/' + (file.endsWith('.svg') ? 'svg+xml' : 'png') +
  ';base64,' + readFileSync(join(site, file)).toString('base64');
const logo = image('favicon.svg');
const portrait = (slug, side) => `<img class="portrait ${side}" src="${image('avatars/' + slug + '.png')}">`;

function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const folders = [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA];
  const chrome = folders.filter(Boolean).map(dir => join(dir, 'Google', 'Chrome', 'Application', 'chrome.exe')).find(existsSync);
  if (!chrome) throw new Error('Chrome was not found. Set CHROME_PATH.');
  return chrome;
}

const styles = `
* { box-sizing:border-box; margin:0 }
body { color:#eef3fa; font:700 30px/1 var(--face); font-variant-numeric:tabular-nums }
article {
  position:relative; isolation:isolate; overflow:hidden; width:${width}px; height:${height}px;
  background:
    radial-gradient(ellipse 65% 110% at 4% 58%,color-mix(in srgb,var(--left) 24%,transparent),transparent 70%),
    radial-gradient(ellipse 65% 110% at 96% 58%,color-mix(in srgb,var(--right) 24%,transparent),transparent 70%),
    linear-gradient(160deg,#151b23,#090d14 74%);
}
article::before {
  content:""; position:absolute; z-index:-2; inset:0;
  background:repeating-linear-gradient(116deg,transparent 0 12px,#ffffff0c 12px 13px);
  mask-image:linear-gradient(90deg,black,transparent 38% 62%,black);
}
header, h1, .brand, .command, .caption, .metric { display:flex; justify-content:center; align-items:center }
header { flex-direction:column; padding-top:32px; gap:16px }
.brand { gap:12px; color:#d7e1ed; font-size:32px; letter-spacing:1px }
.brand img { width:44px; height:44px }
.brand::before, .brand::after {
  content:""; margin:0 12px; height:2px; width:88px;
  background:linear-gradient(90deg,transparent,var(--accent)); opacity:.58;
}
.brand::after { transform:scaleX(-1) }
h1 { gap:20px; line-height:1.12; font-size:76px; letter-spacing:-1px }
h1 svg { width:60px; height:60px; color:var(--accent) }
.command { gap:28px; color:var(--accent); font:700 68px/1 var(--mono); letter-spacing:-3px }
.command svg { width:128px; height:51px; flex:none; color:var(--accent) }
.portrait { position:absolute; z-index:-1; mix-blend-mode:lighten; pointer-events:none }
.portrait.left { left:-77px }
.portrait.right { right:-77px }
.switch .portrait { top:63px; width:536px; opacity:.94;
  mask-image:linear-gradient(black 45%,transparent 98%),linear-gradient(var(--fade),black 50%,transparent 94%);
  mask-composite:intersect }
.switch .portrait.left { --fade:90deg }
.switch .portrait.right { --fade:270deg }
.switch .command { margin:28px 0 44px }
.matchup { display:grid; width:658px; grid-template-columns:1fr 166px 1fr; margin:auto; align-items:center; row-gap:18px; text-align:center }
.name { font-size:42px; text-shadow:0 2px 10px #090d14 }
.name:first-child { grid-column:1 }
.name:nth-child(2) { grid-column:3 }
.metric { color:#dae2ea; font-size:34px; font-weight:600; white-space:nowrap; gap:12px }
.metric::before, .metric::after { content:""; width:24px; height:2px; flex:none; background:#566475 }
.value { font:700 92px/.98 var(--mono); letter-spacing:-5px; text-shadow:0 3px 24px #0a0d11 }
.value:nth-of-type(odd) { color:var(--left) }
.value:nth-of-type(even) { color:var(--right) }
.block { font-size:76px }
.explorer .portrait { top:42px; width:510px; opacity:.40; mask-image:linear-gradient(black 32%,transparent 94%) }
.explorer .portrait.left { left:-115px }
.explorer .portrait.right { right:-115px }
.caption { margin-top:21px; gap:20px; color:#d9e8ec; font-size:34px; font-weight:600 }
.caption strong { color:var(--accent); font:700 47px/1 var(--mono); letter-spacing:-1px }
.caption span { border-left:2px solid #53717a; padding-left:20px }
.chart { width:636px; height:252px; margin:32px auto 0; display:flex; align-items:end;
  border-bottom:2px solid #587477; position:relative; gap:12px }
.bucket { flex:1; position:relative; text-align:center }
.bucket b { display:block; font-size:50px; padding-bottom:10px; color:#e1faf4 }
.bucket .bar { width:82px; margin:auto; background:linear-gradient(#82bfbb,#50898b); border-radius:5px 5px 0 0 }
.bucket.peak b { color:var(--accent); font-size:74px; letter-spacing:-2px }
.bucket.peak .bar { background:linear-gradient(#9ffce2,#43b79d); box-shadow:0 0 54px #76dac13d }
.bucket code { position:absolute; top:100%; left:0; right:0; margin-top:16px;
  color:#d3e6e8; font:700 38px/1 var(--mono) }
.bucket.peak code { color:var(--accent) }
.review { --left:#7692fc; --right:var(--accent) }
.deck { width:805px; height:322px; position:relative; margin:66px auto 0; isolation:isolate }
.deck::before, .deck::after, .flashcard {
  content:""; position:absolute; inset:0; border:2px solid #776793; border-radius:27px;
}
.deck::before { transform:rotate(5.5deg); background:#45345e }
.deck::after { transform:rotate(-5.5deg); background:#28273e }
.flashcard {
  z-index:1; isolation:isolate; overflow:hidden; border-color:#c9aeff;
  display:flex; flex-direction:column; justify-content:center; align-items:start; gap:27px; padding:0 42px 0 310px;
  background:linear-gradient(112deg,#4a3869,#1a192b 54%,#211e35);
  box-shadow:0 12px 45px #06061091;
}
.flashcard .portrait { left:-60px; bottom:-60px; width:371px; mask-image:linear-gradient(90deg,black 78%,transparent) }
.flashcard .name { font-size:38px }
.flashcard .command { font-size:78px }
.flashcard p { font-size:42px }
:lang(zh) h1 { font-size:70px; letter-spacing:5px }
:lang(zh) .metric { font-size:31px }
:lang(zh) .flashcard p { font-size:49px }
.finder .lineup {
  position:absolute; top:36px; bottom:20px; z-index:-1; display:flex; gap:9px;
  transform:skew(-8deg); mask-image:linear-gradient(transparent,black 24% 73%,transparent);
}
.lineup.left { left:-34px }
.lineup.right { right:-34px }
.lineup div {
  width:147px; overflow:hidden; display:flex; align-items:center; justify-content:center;
  border-inline:2px solid #ffc16c61; background:#ffca7212;
}
.lineup img { mix-blend-mode:lighten; width:406px; transform:skew(8deg); opacity:.6;
  mask-image:linear-gradient(transparent,black 12% 84%,transparent) }
.lineup.left div:first-child img,.lineup.right div:last-child img { opacity:.33 }
.counts {
  display:grid; grid-template-columns:1fr 1fr; text-align:center; margin:25px auto 0;
  width:592px; line-height:1.15; color:#d6dee8;
}
.counts div+div { border-left:2px solid #59534d }
.counts strong { display:block; font-size:89px; line-height:1.04; color:#ecf1fa }
.counts div:first-child strong { color:var(--accent) }
.counts small { font-size:53px; color:#d6dee8 }
.ticks { margin:21px auto; width:558px; display:grid; grid-auto-flow:column; grid-auto-columns:1fr; gap:3px }
.ticks i { height:15px; border-radius:2px; background:#45484c }
.ticks .ok { background:var(--accent) }
.ticks .unknown { background:none; border:2px solid #e1e7f2 }
.rules { width:554px; margin:auto }
.rules p { display:grid; grid-template-columns:1fr 1fr 1fr; align-items:center; height:59px; text-align:center }
.rules p+p { border-top:1px solid #494239 }
.rules code,.strings code { font:700 40px/1 var(--mono); color:var(--accent) }
.rules span { font-weight:600; color:#c5cfdc }
.rules b { font:700 39px/1 var(--mono) }
.strings .portrait { width:552px; top:65px; opacity:.84;
  mask-image:linear-gradient(90deg,black 54%,transparent 89%),linear-gradient(black 54%,transparent);
  mask-composite:intersect }
.branch-art { position:absolute; z-index:-1; right:-112px; top:75px; color:var(--accent); opacity:.13 }
.branch-art svg { width:470px; height:470px }
.strings .caption { margin-top:18px; font-size:37px }
.strings .caption strong { font:inherit; letter-spacing:0 }
.stem, .ending { display:flex; align-items:center; justify-content:center; gap:23px;
  border-radius:16px; border:2px solid #635581; background:#231f32; color:#ede8fc }
.stem { margin:22px auto 0; width:435px; height:86px; }
.stem code { font-size:51px }
.stem b, .ending b { font:700 55px/1 var(--mono); letter-spacing:-2px }
.stem span, .ending span { font-weight:600; font-size:30px }
.fork { display:block; margin:auto; width:320px; height:57px; color:var(--accent) }
.endings { width:600px; margin:auto; display:grid; grid-template-columns:1fr 1fr; gap:24px; text-align:center }
.ending { gap:15px; height:92px }
.ending code { font-size:45px }
.ending b { font-size:49px }
.ending.low { background:#302029; border-color:#8b536b }
.ending.low code { color:#ffa0ad }
.endings p { margin-top:14px; font-size:31px; color:#b1e9d1; font-weight:600 }
`;

// The comparison and review share down-forward plus right punch.
const diagram = `<svg viewBox="0 0 128 51" fill="currentColor" aria-hidden="true">
  <path d="M4 8 33 37l-15-1 5 7 24 1-1-24-7-5 1 15L11 1z"/>
  <path d="M57 23h16v4H57zm6-6h4v16h-4z"/>
  <g stroke="currentColor" stroke-width="2" fill="none" opacity=".45">
    <rect x="81" y="2" width="20" height="20" rx="4"/>
    <rect x="81" y="29" width="20" height="20" rx="4"/>
    <rect x="107" y="29" width="20" height="20" rx="4"/>
  </g>
  <rect x="106" y="1" width="22" height="22" rx="5"/>
  <text x="117" y="18" fill="#0e1116" font-family="Consolas,monospace" font-weight="bold" font-size="18" letter-spacing="0" text-anchor="middle">2</text>
</svg>`;
const command = `<div class="command">${diagram}${input}</div>`;
const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

function move(data, slug) {
  const rows = data.records[slug]?.[input];
  assert.equal(rows?.length, 1, slug + ' must have a single ' + input + ' entry');
  return rows[0];
}

function matchup(data) {
  const a = move(data, 'king'), b = move(data, 'kazuya');
  for (const row of [a, b]) {
    assert.match(row.start, /^i\d+$/, 'expected a single startup frame');
    assert.match(row.block, /^[+-]?\d+$/, 'expected a single on-block value');
  }
  const { king, kazuya } = data.fighters;
  const values = (field, label) => `
    <strong class="value ${field}">${escape(a[field]).replace('-', '−')}</strong>
    <span class="metric">${escape(label)}</span>
    <strong class="value ${field}">${escape(b[field]).replace('-', '−')}</strong>`;
  return portrait('king', 'left') + portrait('kazuya', 'right') + command + `
    <div class="matchup">
      <b class="name">${escape(king.name)}</b><b class="name">${escape(kazuya.name.split(' ')[0])}</b>
      ${values('start', data.words.start)}${values('block', data.words.block)}
    </div>`;
}

function histogram(data, copy) {
  const roster = Object.keys(data.fighters);
  const counts = new Map();
  for (const slug of roster) {
    const raw = move(data, slug).start;
    const match = /^i(\d+)(?:[~-]i?(\d+))?$/.exec(raw);
    assert.ok(match && +match[1] > 0 && +match[1] <= +(match[2] || match[1]), slug + ' startup: ' + raw);
    const frame = Number(match[1]);
    counts.set(frame, (counts.get(frame) || 0) + 1);
  }
  const peak = Math.max(...counts.values());
  const bars = [...counts].sort(([a], [b]) => a - b).map(([frame, count]) => `
    <div class="bucket${count === peak ? ' peak' : ''}"><b>${count}</b>
      <div class="bar" style="height:${count * 160 / peak}px"></div><code>i${frame}</code></div>`);
  return portrait('heihachi', 'left') + portrait('feng', 'right') + `
    <div class="caption"><strong>${input}</strong><span>${copy.chart.replace('{n}', roster.length)}</span></div>
    <div class="chart">${bars.join('')}</div>`;
}

function quiz(data, copy) {
  return `<div class="deck"><div class="flashcard">
    ${portrait('kazuya', '')}<b class="name">${escape(data.fighters.kazuya.name)}</b>
    ${command}<p>${copy.quiz}</p>
  </div></div>`;
}

function finder(data, html) {
  const copy = captions[data.language];
  const rows = Object.keys(data.fighters);
  const limits = [
    ['df+1', data.words.ffStart, '≤ i13'],
    ['df+2', data.words.ffStart, '≤ i15'],
    ['df+2', data.words.ffBlock, '≥ −9'],
  ];
  // The published example already classifies unknowns and ambiguous inputs.
  // Use its actual matches and thresholds so the card cannot silently diverge.
  const table = html.match(/<table class="ff-static">(.*?)<\/table>/s)?.[1];
  assert.ok(table, 'Missing static Fighter Finder example');
  const labels = limits.map(parts => parts.join(' '));
  assert.deepEqual([...table.matchAll(/<th scope="col">([^<]+)<\/th>/g)].slice(1).map(m => m[1]), labels);
  const totals = table.match(/<caption>[^<]*?(\d+) \/ (\d+)[^<]*?(\d+)<\/caption>/);
  assert.ok(totals, 'Missing Fighter Finder counts');
  const [matches, total, unknown] = totals.slice(1).map(Number);
  assert.equal(total, rows.length);
  const matched = new Set([...table.matchAll(/href="([a-z0-9_]+)_tk8_movelist\.html#attack-df1"/g)].map(m => m[1]));
  assert.equal(matched.size, matches);
  const lineup = (side, slugs) => `<div class="lineup ${side}">${slugs.map(slug => {
    assert.ok(matched.has(slug), 'Choose a featured fighter who meets the filters: ' + slug);
    return `<div><img src="${image('avatars/' + slug + '.png')}"></div>`;
  }).join('')}</div>`;
  return lineup('left', ['deviljin','asuka']) + lineup('right', ['yoshimitsu','lee']) + `
    <div class="counts">
      <div><strong>${matches}<small> / ${total}</small></strong>${copy.match}</div>
      <div><strong>${unknown}</strong>${copy.verify}</div>
    </div>
    <div class="ticks">${rows.map((_, i) =>
      `<i class="${i < matches ? 'ok' : i >= total - unknown ? 'unknown' : ''}"></i>`).join('')}</div>
    <div class="rules">${limits.map(([cmd, metric, limit]) =>
      `<p><code>${cmd}</code><span>${escape(metric)}</span><b>${limit}</b></p>`).join('')}</div>`;
}

function stringMap(data, icon) {
  const copy = captions[data.language];
  const branch = data.branches.law.find(row => row.cmd === 'b+2,3');
  assert.ok(branch?.valid, 'Missing Law b+2,3 stopping point');
  const steps = branch.children.map(index => data.strings.law[index]);
  const ending = (cmd, level) => {
    const row = steps.find(([key]) => key === branch.cmd + ',' + cmd);
    assert.equal(row?.[1], branch.pattern + level);
    return escape(row[2]).replace('-', '−');
  };
  const note = data.words.smDSS;
  assert.ok(/\bF\b/.test(note) && note.includes('DSS') && /\+5\b/.test(note), 'Missing Law DSS exception');
  return portrait('law', 'left') + `
    <div class="branch-art">${icon}</div>
    <div class="caption"><strong>${escape(data.fighters.law.name)}</strong><span>${escape(data.words.block)}</span></div>
    <div class="stem"><code>${branch.cmd}</code><span>${copy.stop}</span><b>${escape(branch.stop).replace('-', '−')}</b></div>
    <svg class="fork" viewBox="0 0 320 57" fill="none" stroke="currentColor" stroke-width="4">
      <path d="M160 0v23Q160 28 155 28H14Q4 28 4 38v19M160 23Q160 28 165 28h141Q316 28 316 38v19"/>
      <circle cx="160" cy="28" r="6" fill="#171322"/>
    </svg>
    <div class="endings">
      <div><div class="ending"><code>4</code><span>${copy.mid}</span><b>${ending('4','M')}</b></div>
        <p>${copy.stance} +5</p></div>
      <div class="ending low"><code>d+4</code><span>${copy.low}</span><b>${ending('d+4','L')}</b></div>
    </div>`;
}

function toolHeading(html, data) {
  const current = html.match(/style="--tool:(#[0-9a-f]{6})" aria-current="page">(<svg .*?<\/svg>)([^<]+)<\/a>/s);
  if (current) return current.slice(1);
  // Frame Review remains public but no longer has a current tab. Preserve
  // the original card's icon and accent when regenerating the whole set.
  assert.equal(data.view, 'C', 'Missing current practice tool');
  return ['#c9aeff',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" ' +
    'stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="6" width="14" height="15" rx="2.5"/>' +
    '<path d="M3 16V5a2 2 0 0 1 2-2h11" opacity=".7"/><path d="m11 13 2.2 2.2L17 11"/></svg>',
    escape(data.words.review)];
}

function artboard(locale, tool) {
  const copy = locales[locale];
  const html = readFileSync(join(site, copy.dir, files[tool]), 'utf8');
  const data = JSON.parse(html.match(/<script id="snapshot" type="application\/json">(.*?)<\/script>/s)[1]);
  assert.equal(data.language, locale);
  assert.equal(data.routes[data.view], files[tool]);
  const lang = html.match(/<html lang="([^"]+)"/)[1];
  const brand = html.match(/<meta property="og:site_name" content="([^"]+)"/)[1];
  const font = html.match(/--mono:[^;]+;\s*--face:[^;]+;/)[0];
  const [accent, icon, title] = toolHeading(html, data);
  const colors = tool === 'switch'
    ? `--left:${data.fighters.king.color};--right:${data.fighters.kazuya.color}`
    : '--left:var(--accent);--right:var(--accent)';
  const renderers = {
    switch: () => matchup(data),
    explorer: () => histogram(data, copy),
    review: () => quiz(data, copy),
    finder: () => finder(data, html),
    strings: () => stringMap(data, icon),
  };
  const content = renderers[tool]();
  return `<!doctype html><html lang="${lang}"><meta charset="utf-8">
    <style>:root{${font};--accent:${accent};${colors}}${styles}</style>
    <article class="${tool}">
      <header><div class="brand"><img src="${logo}">${brand}</div><h1>${icon}${title}</h1></header>
      ${content}
    </article></html>`;
}

async function renderCard(page, file, markup) {
  await page.setContent(markup);
  const clipped = await page.evaluate(async () => {
    await Promise.all([...document.images].map(img => img.decode()));
    await document.fonts.ready;
    // All labels must survive square center crops as well as the wide format.
    const margin = (innerWidth - innerHeight) / 2;
    const text = document.createTreeWalker(document.querySelector('article'), NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    const problems = [];
    while (text.nextNode()) {
      const node = text.currentNode;
      if (!node.textContent.trim()) continue;
      range.selectNodeContents(node);
      const r = range.getBoundingClientRect();
      if (!r.width || r.left < margin || r.right > innerWidth - margin || r.top < 0 || r.bottom > innerHeight) {
        problems.push(node.textContent.trim());
      }
    }
    return problems;
  });
  assert.deepEqual(clipped, [], file + ': text outside the square crop');
  const output = await page.locator('article').screenshot({ type: 'png', animations: 'disabled' });
  assert.deepEqual([output.readUInt32BE(16), output.readUInt32BE(20)], [width, height], file);
  return output;
}

const cards = new Map();
const browser = await chromium.launch({ executablePath: findChrome(), headless: true });
try {
  // Chrome rounds a few gradient pixels differently on the first two frames of
  // each page. Keep the original sequence even if only one image is requested.
  for (const batch of [['switch', 'explorer', 'review'], ['finder', 'strings']]) {
    if (!batch.some(key => selected.includes(key))) continue;
    const page = await browser.newPage({ viewport: { width, height }, offline: true, deviceScaleFactor: 1 });
    await page.route('**/*', route => route.abort());
    for (const locale of Object.keys(locales)) {
      for (const tool of batch) {
        const file = `practice-${locale}-${tool}.png`;
        const output = await renderCard(page, file, artboard(locale, tool));
        if (selected.includes(tool)) cards.set(file, output);
      }
    }
    await page.close();
  }
} finally {
  await browser.close();
}

for (const [file, output] of cards) {
  const path = join(site, 'assets', file);
  const changed = !existsSync(path) || !readFileSync(path).equals(output);
  if (changed) writeFileSync(path, output);
  console.log(changed ? 'built' : 'unchanged', file, Math.round(output.length / 1024), 'KiB');
}
