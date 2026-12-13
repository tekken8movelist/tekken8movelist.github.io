// Use the official Wrangler CLI for all writes. The only hosted site change is
// a public workers.dev URL in the source client, after the endpoint is verified.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const [command, binary] = process.argv.slice(2);
if (!['check','enable','report'].includes(command) || !binary) {
  throw new Error('Usage: node tools/usage/manage.mjs check|enable|report path/to/wrangler/bin/wrangler.js');
}
const cli = resolve(binary);
const local = join(here,'.wrangler');
const config = join(here,'wrangler.toml');
const live = join(local,'counter.toml');
const name = 'tk8-practice-counts';
const site = 'https://tekken8movelist.github.io';
const env = {...process.env, WRANGLER_SEND_METRICS:'false', WRANGLER_HIDE_BANNER:'true', CI:'true'};
function run(args, quiet = false) {
  try {
    return execFileSync(process.execPath,[cli,...args], {
      cwd:here,env,encoding:'utf8',stdio:['ignore','pipe',quiet?'ignore':'inherit'],
    }).trim();
  } catch {
    throw new Error('Wrangler failed at ' + args[0] +
      (args[0]==='whoami'?' — sign in with Wrangler first.':''));
  }
}
function info(args) {
  const response = run([...args,'--json'],true);
  try { return JSON.parse(response); }
  catch { throw new Error('Invalid Wrangler response for ' + args[0]); }
}
function localChecks() {
  execFileSync(process.execPath,['test.mjs'],{cwd:here,stdio:'inherit'});
  console.log(run(['deploy','--config',config,'--dry-run','--outdir',join(local,'check')]));
}
function account() {
  const user = info(['whoami']);
  const accounts = (user.accounts || []).filter(a => !env.CLOUDFLARE_ACCOUNT_ID || a.id === env.CLOUDFLARE_ACCOUNT_ID);
  if (accounts.length !== 1 || !/^[a-f0-9]{32}$/.test(accounts[0].id)) {
    throw new Error('Select the site’s Cloudflare account with CLOUDFLARE_ACCOUNT_ID.');
  }
  env.CLOUDFLARE_ACCOUNT_ID = accounts[0].id;
  return accounts[0].id;
}
async function verifyAccount(id) {
  // Read only account plan and resource metadata. Keep the token in this process.
  const auth = info(['auth','token']);
  if (!auth.token) throw new Error('Use scoped Wrangler OAuth or a scoped API token.');
  async function metadata(path, allowMissing=false) {
    const response = await fetch('https://api.cloudflare.com/client/v4/accounts/'+id+path,{
      headers:{Authorization:'Bearer '+auth.token}, redirect:'error',
    });
    if (allowMissing && response.status===404) return null;
    if (!response.ok) throw new Error('Cannot verify Cloudflare '+path+' (HTTP '+response.status+'). No plan changes are made.');
    const data = await response.json();
    if (!data.success) throw new Error('Cloudflare did not confirm '+path);
    if (path==='/subscriptions' && (!Array.isArray(data.result) ||
        data.result_info?.total_count !== data.result.length)) {
      throw new Error('Incomplete subscription information. No resources will be created.');
    }
    return data.result;
  }
  // Cloudflare defaults to Workers Free without a paid Workers subscription.
  // A zone plan is unrelated. Stop on any unknown account entitlement.
  const plans = await metadata('/subscriptions');
  const verified = plans.every(plan => {
    const rate = plan?.rate_plan;
    if (rate?.scope==='zone' || ['Expired','Cancelled'].includes(plan?.state)) return true;
    return rate?.scope==='account' && plan.price===0 && !rate.is_contract &&
      /^(?:workers[-_ ]free|free[-_ ]workers|free)$/i.test(rate.id) &&
      /^(?:cloudflare )?(?:workers )?free(?: plan)?$/i.test(rate.public_name);
  });
  if (!verified) throw new Error('Could not confirm Workers Free. No new resources will be provisioned.');
  const domain = (await metadata('/workers/subdomain')).subdomain;
  if (typeof domain !== 'string' || !/^[a-z0-9-]+$/.test(domain)) {
    throw new Error('The account needs a workers.dev subdomain.');
  }
  const prior = await metadata('/workers/scripts/'+name+'/settings',true);
  return {domain,prior};
}
function dbs() {
  return info(['d1','list','--config',config]).filter(db=>db.name===name);
}
function report() {
  if (!existsSync(live) || !readFileSync(live,'utf8').includes('account_id = "'+env.CLOUDFLARE_ACCOUNT_ID+'"')) {
    throw new Error('No local D1 binding for this account. Run report.sql in its private D1 console.');
  }
  // Remote --file imports a dump and returns import metadata, not SELECT results.
  const sql = readFileSync(join(here,'report.sql'),'utf8').replace(/^--[^\n]*\n/gm,'');
  const rows = info(['d1','execute','COUNTS','--remote','--config',live,'--command',sql]);
  if (!rows[0]?.success || !Array.isArray(rows[0].results)) throw new Error('The report query failed.');
  console.table(rows[0].results);
}
async function enable() {
  localChecks();
  const id = account();
  const {domain,prior} = await verifyAccount(id);
  const endpoint = 'https://'+name+'.'+domain+'.workers.dev/event';
  const source = join(here,'client.js');
  const client = readFileSync(source,'utf8');
  const match = /const endpoint = '([^']*)';/.exec(client);
  if (!match || (match[1] && match[1]!==endpoint)) throw new Error('Counter client already configured for another site.');
  let databases = dbs();
  const saved = existsSync(live) ? readFileSync(live,'utf8') : '';
  if ((prior || databases.length) && (!databases[0]?.uuid ||
      !saved.includes('database_id = "'+databases[0].uuid+'"') ||
      !saved.includes('account_id = "'+id+'"'))) {
    throw new Error('A resource with this name already exists outside this setup. Nothing was overwritten.');
  }
  if (prior && !prior.bindings?.some(binding => binding.name==='COUNTS' && binding.id===databases[0].uuid)) {
    throw new Error('Existing Worker does not have the expected D1 binding.');
  }
  if (databases.length===0) {
    run(['d1','create',name,'--config',config,'--no-update-config']);
    databases = dbs();
  }
  const uuid = databases[0]?.uuid;
  if (databases.length!==1 || !/^[0-9a-f-]{36}$/.test(uuid)) throw new Error('D1 database ID missing.');
  const cfg = readFileSync(config,'utf8').replace('00000000-0000-0000-0000-000000000000',uuid)
    .replace('main = "worker.mjs"','main = "../worker.mjs"');
  writeFileSync(live,'account_id = "'+id+'"\n'+cfg);
  run(['d1','execute','COUNTS','--remote','--config',live,'--file','schema.sql','--yes']);
  console.log(run(['deploy','--config',live]));
  // Verify CORS and validation without generating a synthetic visit.
  const check = await fetch(endpoint,{method:'POST',headers:{Origin:site},body:'invalid',redirect:'error'});
  if (check.status!==400 || check.headers.get('access-control-allow-origin')!==site) {
    throw new Error('Counter endpoint did not pass validation. Client remains unchanged.');
  }
  report();
  writeFileSync(source,client.replace(match[0],"const endpoint = '"+endpoint+"';"));
  console.log('Counter linked. Run the full site gate and publish the generated client.');
}
mkdirSync(local,{recursive:true});
if (command==='check') localChecks();
if (command==='report') { account(); report(); }
if (command==='enable') await enable();
