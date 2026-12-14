# Practice tool counts

Each tool has one HTML page per language. Existing Cloudflare Web Analytics page views are independent of this optional event counter. Filter public paths by `switch-lab.html`, `frame-explorer.html`, `string-map.html`, `fighter-finder.html` or the older `frame-review.html`. Unprefixed paths are Simplified Chinese. `/zh-Hant/` and `/en/` are Traditional Chinese and English.

## What is measured

A document can report each combination of language, entry, tool and event once. The client keeps that set in memory. A reload starts a new document. Reports measure actions in page loads, with no unique visitor or retention estimate.

| Measure | Definition |
| --- | --- |
| Visible entry | At least half of an entry link became visible in a visible tab, or the link was activated. |
| Click-through rate | Documents with a click divided by documents with a visible link to the same tool from the same entry. |
| Opens | The tool document became visible. Direct, external and unattributed visits are grouped together. |
| Active use | A comparison, explorer or discovery filter changed, or a review answer was revealed. |
| Heatmap selection | A player selected a row or a combination of follow-up levels in String Map. |
| Relaxed | A player applied a suggested threshold in Fighter Finder. Conditions and fighter names are never included. |
| Review completion | Documents that finished a round divided by documents that revealed at least one answer. |
| Other actions | Changed input set, changed controller labels, opened the source row or successfully copied text or a link. A copy is not proof of a published share or a backlink. |

The report covers the latest 28 UTC dates, including today. These are ratios of aggregate counts within the period. Empty denominators return NULL. If a numerator exceeds its denominator, the affected ratio is NULL and the row is marked incomplete. The counts remain visible. Privacy settings, content blockers, missing referrers, failed requests and UTC boundaries can affect these ratios. A forged request can imitate a public site's Origin. Do not use these counts for billing or authentication.

The Worker accepts a short plain-text POST only from the published origin. D1 stores UTC date, language, entry group, tool, action and an incrementing total. No IP address, URL, raw input, fighter choice, grade, session ID, cookie or identifier is stored by this counter. Requests omit cookies and referrer. The client respects Global Privacy Control and Do Not Track and skips local previews, hidden tabs and automation. Application logs, Workers Logs and Logpush are disabled. Cloudflare still processes network requests on its infrastructure.

## Operate the counter

Run these commands from the repository root using PowerShell, Node 24 and Wrangler 4. The Wrangler install below stays in the ignored workbench. If the CLI is already available, use its existing JavaScript entry point. Keep OAuth credentials in the OS keychain. Do not put them in the repository.

```powershell
npm install --prefix workbench/usage-cli --no-fund --no-audit wrangler@4.173.1
$cli = (Resolve-Path workbench/usage-cli/node_modules/wrangler/bin/wrangler.js).Path
node tools/usage/manage.mjs check $cli
node $cli login --use-keyring --scopes account:read user:read workers_scripts:write d1:write
node tools/usage/manage.mjs enable $cli
pwsh -File tools/validate_season2.ps1
```

The check uses in-memory SQLite and a local Worker dry run. Enable is a real Cloudflare operation. It reads account metadata, checks the Free plan and the existing workers.dev subdomain, creates the dedicated D1 table and deploys the counter. It does not change billing, routes on other sites or account plans. If the account has several memberships, select the site account with `CLOUDFLARE_ACCOUNT_ID`. The manager refuses to overwrite an unfamiliar database or Worker. The local binding lives in `tools/usage/.wrangler/counter.toml`. The all-zero database ID in the checked-in config is for local tests only.

After the Worker rejects an invalid payload as expected and its aggregate report can be queried, the manager writes its public endpoint in `tools/usage/client.js`. Publish the client and its generated copy in `docs/assets/tool-usage.js` after the full gate passes. With a blank endpoint, the client makes no event requests. To pause collection, clear the endpoint, rebuild, test and publish. Analytics outages must never block the tools.

```powershell
node tools/usage/manage.mjs report $cli
```

The report is also available by running [report.sql](report.sql) in the private Cloudflare D1 console for `tk8-practice-counts`. There is no public read endpoint.

The [Workers Free plan](https://developers.cloudflare.com/workers/platform/pricing/) and [D1 Free plan](https://developers.cloudflare.com/d1/platform/pricing/) have daily account limits. Check current limits before enabling collection on another site. No client retries or paid fallback are configured.
