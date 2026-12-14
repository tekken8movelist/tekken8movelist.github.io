// Deterministic browser-event and Worker tests. Never contact an analytics service.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { runInNewContext } from 'node:vm';
import worker from './worker.mjs';

const read = file => readFileSync(new URL(file, import.meta.url), 'utf8');
const site = 'https://tekken8movelist.github.io';
const endpoint = 'https://counter.invalid/event';
const client = read('./client.js');
const db = new DatabaseSync(':memory:');
db.exec(read('./schema.sql'));
db.exec(read('./schema.sql'));
const env = { COUNTS: { prepare: sql => ({
  bind: (...params) => ({
    async run() {
      const result = db.prepare(sql).run(...params);
      return {success:result.changes === 1};
    },
  }),
}) } };
const stored = () => db.prepare('SELECT * FROM tool_counts ORDER BY day, language, entry, tool, event').all();
const report = () => db.prepare(read('./report.sql')).all();
const send = (body, {method='POST', url=endpoint, headers={}, binding=env} = {}) => {
  const request = new Request(url, {method, headers: {
    Origin:site, 'Content-Type':'text/plain;charset=UTF-8', 'Content-Length':String(Buffer.byteLength(body)),
    ...headers,
  }, body: method === 'POST' ? body : undefined});
  return worker.fetch(request,binding);
};

function visit({tool, lang='en', origin=site, referrer='', hash='', navigator={}, state='visible', links=[],
                disabled=false} = {}) {
  const handlers = {}, writes = [];
  let observe;
  const document = {
    documentElement: {lang}, body:{dataset:{practice:tool}}, visibilityState:state, referrer,
    addEventListener(type, handler) { handlers[type] = handler; },
    getElementById() { return {}; },
    querySelectorAll(selector) {
      return links.filter(link=>selector.includes(link.dataset.view?'a[data-view]':'a[data-tool]'));
    },
  };
  const window = {IntersectionObserver:true,MutationObserver:true};
  const observed = new Set();
  class MutationObserver {
    constructor(callback) { handlers.refresh = callback; }
    observe() {}
  }
  class IntersectionObserver {
    constructor(callback) { observe = callback; }
    observe(link) { observed.add(link); }
    unobserve(link) { observed.delete(link); }
  }
  const fetch = (url, options) => {
    assert.equal(url,endpoint);
    assert.equal(options.method,'POST');
    assert.equal(options.referrerPolicy,'no-referrer');
    assert.equal(options.credentials,'omit');
    assert.equal(options.keepalive,true);
    assert.equal(options.redirect,'error');
    assert.doesNotMatch(options.body,/SECRET|df\+2|https?:|king/);
    writes.push(options.body);
    return Promise.reject(new Error('simulated offline'));
  };
  const script = client.replace(/const endpoint = '[^']*';/, "const endpoint = '" + (disabled?'':endpoint) + "';");
  runInNewContext(script, {document, navigator, window, URL, URLSearchParams, IntersectionObserver, MutationObserver, fetch,
    location:{origin,hash,search:'?q=SECRET'}});
  return {
    writes, observed, refresh:handlers.refresh,
    show() { document.visibilityState='visible'; handlers.visibilitychange?.(); },
    event(detail) { handlers['practice-action']?.({detail}); },
    expose(target,intersectionRatio) { observe?.([{target,intersectionRatio}]); },
    click(link,isTrusted=true) { handlers.click?.({target:{closest:() => link},isTrusted}); },
  };
}

const link = {dataset:{tool:'review'}, closest:() => true, hasAttribute:() => false};
for (const flags of [{disabled:true},{origin:'null'},{origin:'http://localhost'},{lang:'es'},
    {navigator:{doNotTrack:'1'}},{navigator:{globalPrivacyControl:true}},{navigator:{webdriver:true}}]) {
  const blocked = visit({tool:'review', ...flags});
  blocked.show(); blocked.click(link); blocked.event('finish');
  assert.deepEqual(blocked.writes,[]);
}

const hub = visit({state:'hidden'});
hub.expose(link,1);
assert.deepEqual(hub.writes,[]);
hub.expose(link,.1);
hub.show();
assert.deepEqual(hub.writes,[]);
hub.expose(link,.5);
hub.click({...link,dataset:{tool:'review',entry:'SECRET'}});
hub.click(link,false);
assert.deepEqual(hub.writes,['en|hub|review|impression']);
hub.click(link);
hub.click(link);
hub.show();
assert.deepEqual(hub.writes,['en|hub|review|impression','en|hub|review|click']);

const cta = {dataset:{view:'A'}, closest:()=>null, hasAttribute:()=>false, isConnected:true};
const links = [cta];
const explorer = visit({tool:'explorer',links});
assert.ok(explorer.observed.has(cta));
explorer.expose(cta,1);
assert.equal(explorer.writes.at(-1),'en|tools|switch|impression');
cta.isConnected=false;
links[0] = {...cta,isConnected:true,dataset:{view:'C'}};
explorer.refresh();
assert.ok(!explorer.observed.has(cta));
assert.ok(explorer.observed.has(links[0]));
explorer.expose(links[0],1);
assert.equal(explorer.writes.at(-1),'en|tools|review|impression');

const round = visit({tool:'review',referrer:site+'/en/?q=SECRET'});
for (const event of ['SECRET','reveal','reveal','finish','finish','reveal','share']) round.event(event);
assert.deepEqual(round.writes, ['en|hub|review|open','en|hub|review|reveal',
  'en|hub|review|finish','en|hub|review|share']);
const other = visit({tool:'review',referrer:site+'/en/index.html'});
other.event('reveal');
const finder = visit({lang:'zh-Hant',tool:'switch',hash:'#from=king&entry=finder&cmd=df%2B2',
  referrer:site+'/zh-Hant/king_tk8_movelist.html'});
finder.event('compare');
assert.deepEqual(finder.writes,['hant|finder|switch|open','hant|finder|switch|compare']);
const incoming = visit({lang:'zh-CN',tool:'explorer',referrer:'https://example.org/?q=SECRET'});
incoming.event('filter');
assert.deepEqual(incoming.writes,['hans|direct|explorer|open','hans|direct|explorer|filter']);

const strings = visit({tool:'strings',referrer:site+'/en/law_tk8_movelist.html',
  hash:'#fighter=law&input=SECRET'});
strings.event('filter');
strings.event('heatmap');
strings.event('heatmap');
assert.deepEqual(strings.writes,['en|fighter|strings|open','en|fighter|strings|filter','en|fighter|strings|heatmap']);
const choose = visit({tool:'finder',referrer:site+'/en/string-map.html#input=SECRET'});
choose.event('filter');
choose.event('customize');
choose.event('relax');
assert.deepEqual(choose.writes,['en|tools|finder|open','en|tools|finder|filter',
  'en|tools|finder|customize','en|tools|finder|relax']);
for (const page of [hub,round,other,finder,incoming,strings,choose]) {
  for (const payload of page.writes) {
    const result = await send(payload);
    assert.equal(result.status,204,payload);
    assert.equal(result.headers.get('Access-Control-Allow-Origin'),site);
    assert.equal(result.headers.get('Cache-Control'),'no-store');
    assert.equal(await result.text(),'');
  }
}
const review = report().find(row => row.tool==='review');
assert.equal(report().find(row=>row.tool==='strings').heatmap_selections,1);
assert.equal(report().find(row=>row.tool==='finder').relaxed,1);
assert.equal(report().find(row=>row.tool==='finder').active,1);
assert.equal(review.ctr_pct,100);
assert.equal(review.opens,2);
assert.equal(review.active,2);
assert.equal(review.completed,1);
assert.equal(review.completion_pct,50);
assert.equal(review.copied,1);
assert.equal(report().find(row => row.tool==='explorer').ctr_pct,null);
assert.deepEqual(Object.keys(stored()[0]),['day','language','entry','tool','event','total']);

const snapshot = stored();
const valid = 'en|hub|review|open';
for (const [code, payload, options] of [
  [403,valid,{headers:{Origin:'https://example.org'}}],
  [403,valid,{headers:{Origin:site+'.example.org'}}],
  [405,valid,{method:'GET'}],
  [404,valid,{url:endpoint+'?extra=SECRET'}],
  [404,valid,{url:endpoint+'s'}],
  [415,valid,{headers:{'Content-Type':'application/json'}}],
  [413,'a'.repeat(49)],
  [413,valid,{headers:{'Content-Length':''}}],
  [400,'en|hub|review|open|SECRET'],
  [400,'en|hub|switch|finish'],
  [400,'en|hub|strings|relax'],
  [400,'en|hub|finder|heatmap'],
  [400,'en|finder|review|open'],
  [400,'en|direct|review|click'],
  [400,'en|hub|constructor|click'],
  [400,'es|hub|review|open'],
  [400,valid+'\n'],
  [204,valid,{headers:{DNT:'1'}}],
  [204,valid,{headers:{'Sec-GPC':'1'}}],
  [503,valid,{binding:{}}],
]) assert.equal((await send(payload,options)).status,code,payload);
assert.deepEqual(stored(),snapshot);
await Promise.all(Array.from({length:25}, () => send(valid)));
assert.equal(report().find(row=>row.tool==='review').opens,27);
// Late events at the edge of a reporting period can lack their denominators.
for (const event of ['impression','click','click','open','reveal','reveal','finish','finish','finish']) {
  await send('hant|hub|review|'+event);
}
const partial = report().find(row=>row.tool==='review' && row.language==='hant');
assert.equal(partial.warning,'incomplete');
assert.equal(partial.ctr_pct,null);
assert.equal(partial.active_pct,null);
assert.equal(partial.completion_pct,null);
assert.equal(partial.completed,3);
db.close();
console.log('Practice counts OK: privacy, visibility, deduplication, validation, atomic increments and report.');
