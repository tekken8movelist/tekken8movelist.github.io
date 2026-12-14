"""Build crawlable practice pages from the published move rows, in every locale."""

from __future__ import annotations

import argparse
import json
import re
import sys
from html import escape, unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITE = ROOT / "docs"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from compare_data import load_data
import fighter_finder
import string_map
from css_inline import strip_css_comments
from hub_tools import FEATURED, HEADINGS, TOOLS
from locales import LOCALES, alternate_links, asset_href, page_href, public_url
from practice_seo import PAGES
from practice_words import copy_for
from roster import site_roster
from season2_config import CHARACTERS
from site_analytics import CLOUDFLARE_WEB_ANALYTICS_TOKEN, inject_cloudflare_web_analytics, with_tool_usage
from site_identity import PUBLIC_ROOT, SITE_NAME, dump_structured, icon_links, website_node

VIEWS = {"switch": "A", "explorer": "B", "review": "C", "finder": "D", "strings": "E"}
DISCOVERY = {"finder": fighter_finder, "strings": string_map}
ROUTES = {VIEWS[tool.key]: tool.page for tool in TOOLS if tool.key in VIEWS}
DEFAULTS = ("df+2", "uf+4", "b+1", "df+1", "d+4")
EXPLORER_FIELDS = ("start", "block", "hit")


def roster() -> dict:
    hub = (SITE / "index.html").read_text(encoding="utf-8")
    colors = {m[2]: m[1] for m in re.finditer(
        r'<a class="card" style="--acc:(#[0-9a-fA-F]{6})"[^>]* href="([a-z0-9_]+\.html)"', hub)}
    sources = {
        c["filename"]: json.loads((HERE / "source" / f"{key}.json").read_text(encoding="utf-8"))["source_url"]
        for key, c in CHARACTERS.items()
    }
    profiles = {}
    for file, _, _ in site_roster():
        slug = file.removesuffix("_tk8_movelist.html")
        pages = {code: (SITE / meta["dir"] / file).read_text(encoding="utf-8")
                 for code, meta in LOCALES.items()}
        names = {code: unescape(re.search(r"<h1>([^<]+)", page)[1].strip())
                 for code, page in pages.items()}
        url = sources.get(file)
        if url is None:
            path = re.search(r'wavu\.wiki/t/([A-Za-z0-9_.-]+_movelist)', pages["en"])[1]
            url = f"https://wavu.wiki/t/{path}"
        if not url.startswith("https://wavu.wiki/t/"):
            raise ValueError(f"unexpected fighter source for {slug}")
        profiles[slug] = dict(file=file, color=colors[file], source=url, names=names)
    return profiles


def navigation(locale, tool):
    languages = []
    for code, meta in LOCALES.items():
        label = meta["short"] if code != "en" else "English"
        if code == locale:
            languages.append(f'<span aria-current="page">{label}</span>')
        else:
            href = page_href(locale, code, tool.page)
            languages.append(f'<a lang="{meta["lang"]}" hreflang="{meta["hreflang"]}" href="{href}">{label}</a>')
    links = []
    for dest in FEATURED:
        active = ' aria-current="page"' if dest == tool else ""
        view = f' data-view="{VIEWS[dest.key]}"' if dest.key in VIEWS else ""
        links.append(
            f'<a href="{dest.page}"{view} data-tool="{dest.key}" style="--tool:{dest.accent}"{active}>'
            '<svg aria-hidden="true" focusable="false" width="20" height="20" viewBox="0 0 24 24" '
            'fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
            f'stroke-linejoin="round">{dest.icon}</svg>{escape(dest.copy[locale][0])}</a>'
        )
    return "".join(languages), "".join(links)


def fallback(view, title, words, fighters, records):
    """Offer useful, linked examples before hydration or with scripts disabled."""
    def first(slug, cmd):
        move, = records[slug][cmd]
        return move

    def link(slug, cmd, label):
        move = first(slug, cmd)
        target = f'{fighters[slug]["file"]}#{move["anchor"]}'
        return f'<a href="{target}">{escape(label)}</a>'

    def answer(slug, cmd):
        row = first(slug, cmd)
        text = f'{row["name"]} · {row["start"]} / {row["block"]}'
        return link(slug, cmd, text)

    names = [fighters[key]["name"] for key in ("king", "kazuya")]
    intro = escape(words[{"A": "intro", "B": "explorerIntro", "C": "reviewIntro"}[view]])
    if view == "C":
        question = words["practiceQ"].format(to=names[1], **{"from": names[0]})
        cards = []
        for cmd in DEFAULTS:
            answers = " · ".join(
                f'{escape(fighters[key]["name"])} {answer(key, cmd)}' for key in ("king", "kazuya")
            )
            cards.append(f'<details><summary>{cmd} · {escape(question)}</summary>'
                         f'<p>{words["start"]} / {words["block"]}</p><p>{answers}</p></details>')
        content = "".join(cards)
    else:
        rows = []
        if view == "B":
            columns = [words[key] for key in ("fighter", "start", "block", "normal")]
            for slug, fighter in fighters.items():
                move = first(slug, "df+2")
                name = link(slug, "df+2", fighter["name"])
                cells = "".join(f'<td>{escape(move[key])}</td>' for key in EXPLORER_FIELDS)
                rows.append(f'<tr><th scope="row">{name}</th>{cells}</tr>')
            caption = f'df+2 · {words["dist"]}'
        else:
            columns = [words["moves"], *names]
            for cmd in DEFAULTS:
                cells = "".join(f'<td>{answer(key, cmd)}</td>' for key in ("king", "kazuya"))
                rows.append(f'<tr><th scope="row">{cmd}</th>{cells}</tr>')
            caption = f'{words["start"]} / {words["block"]}'
        heads = "".join(f'<th scope="col">{escape(c)}</th>' for c in columns)
        content = (f'<table><caption>{escape(caption)}</caption><thead><tr>{heads}</tr></thead>'
                   f'<tbody>{"".join(rows)}</tbody></table>')
    return f'<div class="static"><h1>{escape(title)}</h1><p>{intro}</p>{content}</div>'


def head(locale, tool, title, description, home):
    url = public_url(locale, tool.page)
    meta = LOCALES[locale]
    image = PUBLIC_ROOT + f"assets/practice-{locale}-{tool.key}.png"
    steps = [(home, public_url(locale, "index.html")), (tool.copy[locale][0], url)]
    schema = {
        "@context": "https://schema.org", "@type": "WebPage",
        "url": url, "name": title, "description": description, "inLanguage": meta["lang"],
        "isPartOf": website_node(), "breadcrumb": {
            "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": index, "name": name, "item": item}
                for index, (name, item) in enumerate(steps, start=1)
            ],
        },
    }
    t, d = escape(title), escape(description)
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
{icon_links(asset_href(locale, ""))}<link rel="canonical" href="{url}">
{alternate_links(tool.page)}
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:type" content="website">
<meta property="og:locale" content="{meta["og"]}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{t}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{t}">
<script type="application/ld+json">{dump_structured(schema)}</script>"""


def render(locale, tool, fighters, records, css, script):
    prefix = asset_href(locale, "")
    view = VIEWS[tool.key]
    s = copy_for(locale)
    languages, links = navigation(locale, tool)
    king, kazuya = (records[key]["df+2"][0] for key in ("king", "kazuya"))
    facts = dict(count=len(fighters), king=fighters["king"]["name"], kazuya=fighters["kazuya"]["name"],
                 king_block=king["block"].replace("-", "−"), kaz_block=kazuya["block"].replace("-", "−"),
                 i15=sum(
                     bool(re.fullmatch(r"i15(?:[~-]i?\d+)?", data["df+2"][0]["start"]))
                     for data in records.values()))
    title, desc, question, answer = (part.format(**facts) for part in PAGES[tool.key][locale])
    payload = {"records": records}
    if tool.key in DISCOVERY:
        module = DISCOVERY[tool.key]
        s.update(module.words(locale))
        s["shareHelp"] = s["newShare"]
        if tool.key == "strings":
            payload = string_map.string_dataset(locale, SITE)
            n = sum(map(len, payload["branches"].values()))
            s.update(scope=s["smScope"].format(f=len(fighters), n=n), rules=s["smRules"], shareHelp=s["smSave"])
            demo = module.fallback(s, fighters, payload)
        else:
            demo = module.fallback(s, fighters, records)
        extra = (HERE / f"{module.__name__}.css").read_text(encoding="utf-8")
        css += "\n" + strip_css_comments(extra)
        feature = (HERE / f"{module.__name__}.js").read_text(encoding="utf-8")
        script = "(() => {\n'use strict';\n" + feature + "\n" + script + "\n})();"
    else:
        demo = fallback(view, tool.copy[locale][0], s, fighters, records)
    data = dump_structured(dict(language=locale, prefix=prefix, words=s, fighters=fighters,
                                view=view, routes=ROUTES, **payload))
    html = f"""<!doctype html>
<html lang="{LOCALES[locale]["lang"]}" class="dark">
<head>
{head(locale, tool, title, desc, s['home'])}
<style>{css}</style>
</head>
<body data-practice="{tool.key}">
<div class="shell">
  <header class="mast">
  <div class="sitebar">
    <a class="brand" href="index.html" aria-label="{SITE_NAME}"><img src="{prefix}favicon.svg" alt="" width="24" height="24"><b>TEKKEN 8 <span>Movelist</span></b></a>
    <a class="home" href="index.html"><span aria-hidden="true">←</span> {s["home"]}</a>
    <nav class="langs" aria-label="{s["language"]}">{languages}</nav>
  </div>
  <nav id="toolnav" aria-label="{HEADINGS[locale]}">{links}</nav>
  </header>
  <main id="lab">{demo}</main>
  <section class="guide" aria-labelledby="guide-title"><h2 id="guide-title">{escape(question)}</h2><p>{escape(answer)}</p></section>
  <footer><details><summary>{s["data"]} · Wavu Wiki</summary>
    <p>{s["meaning"]}</p><p>{s["rules"]}</p><p>{s["version"]}</p>
    <p><a href="https://wavu.wiki/t/Notation" rel="noreferrer">Wavu Wiki · {s["notation"]}</a> ·
    <a href="https://github.com/tekken8movelist/tekken8movelist.github.io/commits/main/docs/" rel="noreferrer">{s["snapshot"]}</a></p>
    <p>{s["privacy"]}</p>
    <p>{s["legal"]}</p></details><span>{s["scope"]}</span>
  </footer>
</div>
<dialog id="picker" aria-labelledby="picker-title"></dialog>
<div role="status" aria-live="polite" id="notice"></div>
<script id="snapshot" type="application/json">{data}</script>
<script>{script}</script>
</body>
</html>
"""
    return inject_cloudflare_web_analytics(with_tool_usage(html, locale), CLOUDFLARE_WEB_ANALYTICS_TOKEN)


def pages():
    profiles = roster()
    css = strip_css_comments("\n".join(path.read_text(encoding="utf-8") for path in (
        ROOT / "design/notation-wireframe/tekken-input-notation.css",
        HERE / "pad_labels.css", HERE / "practice.css",
    )))
    css = "\n".join(line.rstrip() for line in css.split("\n"))
    script = (HERE / "practice.js").read_text(encoding="utf-8")
    all_keys = None
    for code, meta in LOCALES.items():
        records = load_data(code)
        keys = {(slug, cmd, len(rows)) for slug, commands in records.items() for cmd, rows in commands.items()}
        if all_keys is None:
            all_keys = keys
        if keys != all_keys or set(records) != set(profiles):
            raise ValueError(f"{code}: inconsistent fighter or input coverage")
        fighters = {
            slug: dict(name=p["names"][code], en=p["names"]["en"], color=p["color"],
                       source=p["source"], file=p["file"]) for slug, p in profiles.items()
        }
        for tool in TOOLS:
            if tool.key in VIEWS:
                target = SITE / meta["dir"] / tool.page
                yield target, render(code, tool, fighters, records, css, script)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated pages are stale")
    args = parser.parse_args()
    stale = []
    usage = (HERE / "usage" / "client.js").read_text(encoding="utf-8")
    for path, markup in [(SITE / "assets" / "tool-usage.js", usage), *pages()]:
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != markup:
                stale.append(str(path))
        else:
            path.write_text(markup, encoding="utf-8", newline="\n")
        print(f'{path.relative_to(SITE)} ({len(markup.encode()):,} bytes)')
    if stale:
        print("Stale practice pages: " + ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
