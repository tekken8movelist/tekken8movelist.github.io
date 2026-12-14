// Count only a finite set of events. No raw request, URL, IP or identifier is stored.
const SITE = 'https://tekken8movelist.github.io';
const COMMON = ['impression','click','open','customize','pad','source','share'];
const ACTIONS = {
  switch: [...COMMON,'compare'],
  explorer: [...COMMON,'filter'],
  review: [...COMMON,'reveal','finish'],
  strings: [...COMMON,'filter','heatmap'],
  finder: [...COMMON,'filter','relax'],
};
const LANGUAGES = ['hans','hant','en'];
const ENTRIES = ['hub','fighter','finder','tools','direct'];

const ADD = "INSERT INTO tool_counts(day, language, entry, tool, event, total) " +
  "VALUES (date('now'), ?, ?, ?, ?, 1) " +
  "ON CONFLICT(day, language, entry, tool, event) DO UPDATE SET total = total + 1";

function response(status, cors = false) {
  const headers = {'Cache-Control':'no-store', 'X-Robots-Tag':'noindex, nofollow', Vary:'Origin'};
  if (cors) headers['Access-Control-Allow-Origin'] = SITE;
  return new Response(null, {status, headers});
}

function valid(fields) {
  if (fields.length !== 4) return false;
  const [language,entry,tool,event] = fields;
  if (!LANGUAGES.includes(language) || !ENTRIES.includes(entry) ||
      !Object.hasOwn(ACTIONS,tool) || !ACTIONS[tool].includes(event)) return false;
  if (entry === 'direct' && ['impression','click'].includes(event)) return false;
  if (entry === 'fighter') return tool === 'switch' || tool === 'strings';
  return entry !== 'finder' || tool === 'switch';
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== '/event' || url.search) return response(404);
    if (request.method !== 'POST') return response(405);
    if (request.headers.get('Origin') !== SITE) return response(403);
    if (request.headers.get('DNT') === '1' || request.headers.get('Sec-GPC') === '1') return response(204,true);
    const type = request.headers.get('Content-Type') || '';
    if (!/^text\/plain(?:;\s*charset=utf-8)?$/i.test(type)) return response(415,true);
    // String fetch bodies have a known byte length. Reject streams before reading.
    const size = Number(request.headers.get('Content-Length'));
    if (!Number.isInteger(size) || size < 1 || size > 48) return response(413,true);
    try {
      const fields = (await request.text()).split('|');
      if (!valid(fields)) return response(400,true);
      const {success} = await env.COUNTS.prepare(ADD).bind(...fields).run();
      return response(success ? 204 : 503,true);
    } catch {
      return response(503,true);
    }
  },
};
