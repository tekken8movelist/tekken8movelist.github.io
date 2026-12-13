// Exercise the published practice tools as linked documents. The broad sweep
// covers static layouts; these checks follow state across user interactions.
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const site = resolve(process.env.SITE_ROOT || join(dirname(fileURLToPath(import.meta.url)), '..', 'docs'));
const local = 'http://127.0.0.1';
const published = 'https://tekken8movelist.github.io';
const locales = { 'zh-CN': '/', 'zh-Hant': '/zh-Hant/', en: '/en/' };
const tools = { switch: 'switch-lab.html', explorer: 'frame-explorer.html', review: 'frame-review.html' };

function findChrome() {
  if (process.env.CHROME_PATH) return resolve(process.env.CHROME_PATH);
  const folders = [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA];
  const chrome = folders.filter(Boolean).map(folder => join(folder, 'Google', 'Chrome', 'Application', 'chrome.exe')).find(existsSync);
  if (!chrome) throw new Error('Chrome was not found. Set CHROME_PATH.');
  return chrome;
}

// Fulfill only local requests from docs/. No listening port, browser profile,
// live telemetry or OS clipboard is needed, even when testing a copied URL.
async function serve(route) {
  const url = new URL(route.request().url());
  if (url.origin !== local) return route.abort();
  const path = resolve(site, '.' + decodeURIComponent(url.pathname) + (url.pathname.endsWith('/') ? 'index.html' : ''));
  if (!path.startsWith(site + sep) || !existsSync(path)) return route.fulfill({ status: 404, body: 'Not found' });
  return route.fulfill({ path });
}

const state = url => new URLSearchParams(new URL(url).hash.slice(1));
const action = (page, id, key) => page.locator('[data-action="' + id + '"]' +
  (key === undefined ? '' : '[data-key="' + key + '"]'));

async function layout(page) {
  const problems = await page.evaluate(() => {
    const issues = [];
    const root = document.documentElement;
    if (root.scrollWidth > root.clientWidth) issues.push('page overflow: ' + (root.scrollWidth - root.clientWidth));
    const selectors = [
      'dialog[open]', '.fighter-label', '.takeaway', '.data-line', '.data-line > *', '.raw-stats dd',
      '.roster-pick span', '.roster-table td', '.review-status', '.queue-item', '.question', '.finish',
    ];
    for (const el of document.querySelectorAll(selectors.join(','))) {
      if (!el.clientWidth || el.scrollWidth <= el.clientWidth + 2) continue;
      issues.push(el.tagName + '.' + el.className + ' clips ' + el.textContent.trim().slice(0, 38));
    }
    return issues.slice(0, 5);
  });
  assert.deepEqual(problems, [], 'layout at ' + page.url());
}

async function openTool(page, home, key, scripting) {
  await page.goto(local + home);
  const link = page.locator('[data-tool-shelf] a[data-tool="' + key + '"]');
  assert.equal(await link.getAttribute('href'), tools[key]);
  const title = await link.locator('b').innerText();
  await link.click();
  await page.waitForURL(url => url.pathname === home + tools[key]);
  await page.locator(scripting ? '#lab .toolbar' : '.static').waitFor();
  assert.equal(await page.locator('h1:visible').innerText(), title);
  assert.equal(await page.locator('#toolnav [aria-current="page"]').getAttribute('data-tool'), key);
  await layout(page);
}

async function staticFallbacks(page, home) {
  for (const key of Object.keys(tools)) {
    await openTool(page, home, key, false);
    if (key === 'review') {
      const cards = page.locator('.static details');
      assert.equal(await cards.count(), 5);
      const card = cards.first();
      const open = await card.evaluate(el => el.open);
      await card.locator('summary').click();
      assert.equal(await card.evaluate(el => el.open), !open);
    } else {
      const rows = page.locator('.static tbody tr');
      assert.equal(await rows.count(), key === 'switch' ? 5 : 43);
      assert.match(await page.locator('.static').innerText(), /df\+2/);
    }
    const source = 'king_tk8_movelist.html#attack-df2';
    await sourceRow(page, home, page.locator('.static a[href="' + source + '"]').first(), source);
  }
}

async function checkShare(page, home, key) {
  await action(page, 'share').click();
  const field = page.locator('#output');
  const summary = await field.inputValue();
  assert.match(summary, /df\+2/);
  assert.doesNotMatch(summary, /file:|127\.0\.0\.1|localhost/);
  if (key === 'explorer') {
    assert.match(summary, /i15 × 27/);
    assert.match(summary, /i13 × 3/);
    assert.match(summary, /i20 × 1/);
  }
  if (key === 'review') assert.doesNotMatch(summary, /\bi14\b|[−-]12|\+59a|\bmarks=/);
  await layout(page);

  // Reject once to exercise the manual-copy fallback without granting permissions.
  await action(page, 'copylink').click();
  await page.locator('#copy-result:not(:empty)').waitFor();
  const url = await field.inputValue();
  assert.equal(url.split('#')[0], published + home + tools[key]);
  assert.match(url, /cmd=df%2B2/);
  assert.equal(await field.evaluate(el => el.selectionEnd - el.selectionStart), url.length);
  assert.equal(await page.evaluate(() => window.shareSignals), 0, 'a rejected copy must not count as a share');
  await action(page, 'copylink').click();
  assert.equal(await page.evaluate(() => window.copied), url);
  assert.equal(await page.evaluate(() => window.shareSignals), 1, 'a successful copy should signal a share');
  await action(page, 'copy').click();
  assert.equal(await page.evaluate(() => window.copied), summary);
  assert.ok(summary.includes(url));
  await page.keyboard.press('Escape');
  await page.locator('#picker').waitFor({ state: 'hidden' });
  return url;
}

async function sourceRow(page, home, link, fragment) {
  await link.click();
  await page.waitForURL(local + home + fragment);
  const target = page.locator('#attacks tr:target');
  await target.waitFor();
  const box = await target.boundingBox();
  assert.ok(box.y >= -1 && box.y < page.viewportSize().height, 'source row is off-screen');
  return target;
}

async function comparison(page, home) {
  await openTool(page, home, 'switch', true);
  const values = () => page.locator('.compare .fig strong').allTextContents();
  assert.deepEqual(await values(), ['i13', 'i14', '-6', '-12']);
  const bars = await page.locator('.compare .track').evaluateAll(elements => elements.map(el => ({
    height: el.getBoundingClientRect().height, mask: getComputedStyle(el).maskImage,
    fill: el.firstElementChild.getBoundingClientRect().width / el.getBoundingClientRect().width,
  })));
  assert.equal(bars.length, 2);
  for (const [index, bar] of bars.entries()) {
    assert.ok(bar.height > 0 && bar.height <= 4);
    assert.equal(bar.mask, 'none');
    assert.ok(Math.abs(bar.fill - (13 + index) / 20) < 0.002);
  }
  assert.match(await page.locator('.compare').innerText(), /\+59a/);
  await action(page, 'swap').click();
  assert.deepEqual(await values(), ['i14', 'i13', '-12', '-6']);
  await action(page, 'swap').click();

  await action(page, 'fighter', 'to').click();
  assert.equal(await page.locator('.roster-pick').count(), 43);
  assert.ok(await action(page, 'choose', 'king').isDisabled());
  await layout(page);
  const query = page.locator('#name-search');
  await query.fill('not-a-fighter');
  assert.ok(await page.locator('#no-results').isVisible());
  await query.fill('Jin Kazama');
  await query.press('Enter');
  await action(page, 'fighter', 'from').click();
  await action(page, 'choose', 'victor').click();
  const pair = ['i15~16', 'i16~17', '-14', '-9'];
  assert.deepEqual(await values(), pair);
  await action(page, 'pad', 'ps').click();
  assert.ok(await page.locator('.command-title .tk-b i.on').evaluate(el =>
    getComputedStyle(el, '::after').maskImage.startsWith('url')));
  await action(page, 'edit').click();
  await layout(page);
  const field = page.locator('#new-input');
  for (const invalid of ['DF+2', 'FC.df+2', 'df+2,1', '1+2']) {
    await field.fill(invalid);
    await field.press('Enter');
    assert.ok((await page.locator('#error').innerText()).length, invalid);
  }
  await action(page, 'direction', 'db').click();
  await action(page, 'button', '4').click();
  await action(page, 'apply').click();
  assert.equal(state(page.url()).get('cmd'), 'db+4');
  assert.equal(state(page.url()).get('list').split(',').length, 6);
  await page.locator('.move-list [data-key="df+2"]').click();
  await action(page, 'pad', 'xb').click();
  const shared = await checkShare(page, home, 'switch');
  const saved = state(shared);
  assert.equal(saved.get('from'), 'victor');
  assert.equal(saved.get('to'), 'jin');
  assert.equal(saved.get('pad'), 'xb');
  assert.equal(saved.get('list').split(',').length, 6);

  // Re-open the copied selection from the local fixture, then change language.
  await page.goto(local + home);
  await page.goto(shared.replace(published, local));
  assert.deepEqual(await values(), pair);
  const other = page.locator('.langs a').first();
  const language = await other.getAttribute('lang');
  await other.click();
  await page.waitForURL(url => url.pathname === locales[language] + tools.switch);
  assert.deepEqual(await values(), pair);
  for (const param of ['from', 'to', 'cmd', 'list', 'pad']) {
    assert.equal(state(page.url()).get(param), saved.get(param), param);
  }
  await page.goBack();
  await sourceRow(page, home, page.locator('.move-name').first(), 'victor_tk8_movelist.html#attack-df2');
  await page.goBack();
  assert.deepEqual(await values(), pair);
  if (page.viewportSize().width <= 390) {
    const [left,right] = await page.evaluate(() => {
      const fighters = JSON.parse(document.querySelector('#snapshot').textContent).fighters;
      return Object.keys(fighters).sort((a,b) => fighters[b].name.length - fighters[a].name.length).slice(0,2);
    });
    await page.goto(local + home + tools.switch + '#from=' + left + '&to=' + right + '&pad=xb');
    await layout(page);
    assert.ok(await page.evaluate(() => {
      const swap = document.querySelector('.swap').getBoundingClientRect();
      return [...document.querySelectorAll('.fighter-label strong')].every(el => {
        const r = el.getBoundingClientRect();
        return r.height <= 2.1 * parseFloat(getComputedStyle(el).lineHeight)
          && (r.top > swap.bottom || r.right < swap.left || r.left > swap.right);
      });
    }), 'long names should fit in two lines clear of the swap button');
  }
}

async function explorer(page, home) {
  await openTool(page, home, 'explorer', true);
  const rows = page.locator('.roster-table tbody tr');
  const bins = await page.locator('.histogram strong').allTextContents();
  assert.equal(bins.reduce((sum, value) => sum + Number(value), 0), 43);
  assert.equal(await rows.count(), 43);
  await action(page, 'bin', '15').click();
  assert.equal(await rows.count(), 27);
  await page.locator('#sort-by').selectOption('block');
  await layout(page);
  const shared = await checkShare(page, home, 'explorer');
  assert.equal(state(shared).get('sort'), 'block');
  assert.equal(state(shared).get('bin'), '15');
  await page.reload();
  assert.equal(await rows.count(), 27);
  assert.equal(await page.locator('#sort-by').inputValue(), 'block');
  await action(page, 'bin', 'all').first().click();
  assert.equal(await rows.count(), 43);
  await action(page, 'pick-roster', 'jack').click();
  await page.waitForURL(url => url.pathname === home + tools.switch);
  assert.equal(state(page.url()).get('to'), 'jack');
  await page.locator('#toolnav a[data-view="B"]').click();
  await page.waitForURL(url => url.pathname === home + tools.explorer);
  assert.equal(state(page.url()).get('to'), 'jack');
}

async function review(page, home) {
  await openTool(page, home, 'review', true);
  const queue = page.locator('.queue-item');
  assert.equal(await queue.count(), 5);
  assert.equal(await page.locator('.study .compare').count(), 0);
  for (let i = 0; i < 5; i++) {
    await action(page, 'reveal').click();
    if (!i) await layout(page);
    await action(page, 'mark', i ? 'yes' : 'no').click();
  }
  assert.ok(await page.locator('.finish').isVisible());
  await action(page, 'redo').click();
  assert.equal(await queue.count(), 1);
  const shared = await checkShare(page, home, 'review');
  assert.equal(state(shared).get('review'), 'df+2');
  await page.reload();
  assert.equal(await queue.count(), 1);
  await action(page, 'reveal').click();
  await action(page, 'mark', 'yes').click();
  await action(page, 'restart').click();
  assert.equal(await queue.count(), 5);
}

async function handoff(page, home) {
  await page.goto(local + home + 'law_tk8_movelist.html#frame-data');
  const lookup = page.locator('.frame-tools input');
  const link = page.locator('.frame-tools [data-tool="switch"]');
  await page.locator('#pdp').click();
  await lookup.fill('UF+4');
  assert.equal(state(await link.evaluate(a => a.href)).has('cmd'), false);
  await lookup.fill('u/f+4');
  await link.click();
  await page.waitForURL(url => url.pathname === home + tools.switch);
  const params = state(page.url());
  assert.equal(params.get('from'), 'law');
  assert.equal(params.get('cmd'), 'uf+4');
  assert.equal(params.get('pad'), 'ps');
  assert.equal(params.get('entry'), 'finder');
  const law = await sourceRow(page, home, page.locator('.move-name').first(), 'law_tk8_movelist.html#attack-uf4');
  assert.equal(await law.locator('td.dmg').textContent(), '14');
  await page.goto(local + home + tools.switch + '#from=king&to=jin&cmd=d%2B1');
  await layout(page);
  const variants = page.locator('.exception').first().locator('.record');
  assert.equal(await variants.count(), 2);
  const second = variants.nth(1);
  assert.equal(await second.locator('dd').last().innerText(), '5');
  const row = await sourceRow(page, home, second.locator('a'), 'king_tk8_movelist.html#attack-d1-2');
  assert.equal(await row.locator('td.dmg').textContent(), '5');
  await page.goto(local + home + tools.switch + '#from=jun&to=king&cmd=1');
  const absent = page.locator('.exception').first();
  assert.equal(await absent.locator('.record').count(), 0);
  assert.equal(await absent.locator('a').getAttribute('href'), 'jun_tk8_movelist.html#attacks');
  await layout(page);
}

async function run(browser, language, width, scripting) {
  const home = locales[language];
  const mobile = width <= 640;
  const context = await browser.newContext({
    viewport: { width, height: mobile ? 780 : 950 }, hasTouch: mobile, isMobile: mobile,
    javaScriptEnabled: scripting, offline: true, serviceWorkers: 'block', reducedMotion: 'reduce',
  });
  const errors = [];
  try {
    await context.route('**/*', serve);
    await context.addInitScript(() => {
      let deny = true;
      window.shareSignals = 0;
      document.addEventListener('practice-action', event => {
        if (event.detail === 'share') window.shareSignals++;
      });
      Object.defineProperty(navigator, 'clipboard', { value: {
        writeText: async text => {
          if (deny) { deny = false; throw new Error('Clipboard unavailable'); }
          window.copied = text;
        },
      } });
    });
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('response', response => {
      if (response.status() >= 400) errors.push(response.status() + ' ' + response.url());
    });
    for (const test of scripting ? [comparison, explorer, review, handoff] : [staticFallbacks]) {
      try {
        await test(page, home);
        assert.deepEqual(errors, []);
      } catch (error) {
        throw new Error(test.name + ' at ' + page.url() + ': ' + error.message, { cause: error });
      }
    }
  } finally {
    await context.close();
  }
}

const browser = await chromium.launch({ executablePath: findChrome(), headless: true });
const failures = [];
let checks = 0;
try {
  for (const language of Object.keys(locales)) {
    for (const [width, scripting] of [[320, true], [390, true], [768, true], [1480, true], [320, false]]) {
      const label = language + ' ' + width + 'px ' + (scripting ? 'interactive' : 'no JS');
      try {
        await run(browser, language, width, scripting);
        checks++;
        console.log('ok ' + label);
      } catch (error) {
        failures.push({ label, error: error.message, at: error.cause?.stack.split('\n')[1] });
      }
    }
  }
} finally {
  await browser.close();
}
console.log(JSON.stringify({ checks, failures }, null, 2));
if (failures.length) process.exitCode = 1;
