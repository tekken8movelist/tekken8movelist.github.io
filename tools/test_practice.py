"""End-to-end contracts for the generated, indexable practice pages."""

from __future__ import annotations

import json
import re
import struct
import sys
import unittest
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_practice import DEFAULTS, ROUTES, SITE, VIEWS, pages
from compare_data import load_data
from hub_tools import FEATURED, TOOLS
from string_data import load_strings, load_branches
from locales import LOCALES, asset_href, page_href, public_url
from site_analytics import with_tool_usage


class PracticeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = {path: markup for path, markup in pages()}
        cls.tables = {locale: load_data(locale) for locale in LOCALES}

    def test_build_matches_every_static_tool_in_all_locales(self):
        self.assertEqual(set(ROUTES.values()), {"switch-lab.html", "frame-explorer.html", "frame-review.html",
                                                 "fighter-finder.html", "string-map.html"})
        self.assertEqual(len(self.site), 15)
        for path, expected in self.site.items():
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file())
                self.assertTrue(path.read_text(encoding="utf-8") == expected, f"stale {path}")

    def test_search_and_language_navigation(self):
        for code, meta in LOCALES.items():
            for tool in TOOLS:
                if tool.key not in VIEWS:
                    continue
                with self.subTest(locale=code, tool=tool.key):
                    html = self.site[SITE / meta["dir"] / tool.page]
                    head, body = html.split("</head>")
                    own = public_url(code,tool.page)
                    self.assertNotRegex(head.lower(), r"noindex|nofollow|localhost|prototype|127\.0\.0\.1")
                    self.assertIn(f'<link rel="canonical" href="{own}">', head)
                    self.assertIn(f'<meta property="og:url" content="{own}">', head)
                    card = f'assets/practice-{code}-{tool.key}.png'
                    self.assertEqual(head.count(card), 2)
                    image = (SITE / card).read_bytes()
                    self.assertEqual(image[:8], b'\x89PNG\r\n\x1a\n')
                    self.assertEqual(struct.unpack(">II", image[16:24]), (1200, 630))
                    self.assertIn(f'<body data-practice="{tool.key}">', body)
                    self.assertIn(f'<h1>{tool.copy[code][0]}</h1>', body)
                    schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', head)[1])
                    self.assertEqual(schema["@type"], "WebPage")
                    self.assertEqual(schema["inLanguage"], meta["lang"])
                    self.assertEqual(schema["url"], own)
                    self.assertEqual(schema["name"], unescape(re.search(r"<title>(.*?)</title>", head)[1]))
                    self.assertEqual(schema["description"], unescape(re.search(
                        r'<meta name="description" content="([^"]+)"', head)[1]))
                    self.assertEqual([node["item"] for node in schema["breadcrumb"]["itemListElement"]],
                                     [public_url(code, "index.html"), own])
                    nav = re.search(r'<nav id="toolnav".*?</nav>', body)[0]
                    self.assertEqual(nav.count('aria-current="page"'), int(tool in FEATURED))
                    self.assertNotIn('frame-review.html', nav)
                    for dest in FEATURED:
                        self.assertIn(f'href="{dest.page}"', nav)
                        self.assertIn(dest.copy[code][0], nav)
                    for other in LOCALES:
                        if other != code:
                            self.assertIn(f'href="{page_href(code, other, tool.page)}"', body)
                    self.assertIn("Wavu Wiki", body)
                    self.assertIn("Bandai Namco Entertainment Inc.", body)
                    self.assertNotIn("c51fce7", body)

    def test_noscript_uses_real_localized_data_and_anchors(self):
        for code, meta in LOCALES.items():
            folder = SITE / meta["dir"]
            for view, file in ROUTES.items():
                with self.subTest(locale=code, page=file):
                    html = self.site[folder / file]
                    main = re.search(r'<main id="lab">(.*?)</main>', html, re.S)[1]
                    self.assertEqual(main.count("<h1>"), 1)
                    self.assertNotIn("<script", main)
                    self.assertNotIn("hidden", main)
                    data = json.loads(re.search(r'<script id="snapshot" type="application/json">(.*?)</script>', html)[1])
                    self.assertEqual(data["view"], view)
                    self.assertEqual(data["language"], code)
                    self.assertEqual(data["routes"], ROUTES)
                    if view != "E":
                        self.assertEqual(data["records"], self.tables[code])
                    self.assertEqual(data["fighters"].keys(), self.tables[code].keys())
                    for fighter in data["fighters"].values():
                        self.assertTrue(fighter["source"].startswith("https://wavu.wiki/t/"))
                        self.assertTrue((folder / fighter["file"]).is_file())
                    if view == "D":
                        self.assertEqual(main.count('scope="row"'), 14)
                        self.assertEqual(main.count("#attack-df1"), 14)
                        self.assertEqual(main.count("#attack-df2"), 28)
                        self.assertIn('14 / 43', main)
                    elif view == "E":
                        self.assertEqual(main.count('scope="row"'), 48)
                        self.assertIn(data['words']['smDSS'], main)
                        self.assertIn('+5', data['words']['smDSS'])
                        self.assertEqual(main.count('#attacks'), 43)
                        self.assertIn('b+2,3,d+4', main)
                        self.assertIn('-37', main)
                        self.assertEqual(main.count('law_tk8_movelist.html#string-'), 5)
                    elif view == "B":
                        self.assertEqual(main.count('scope="row"'), len(data["fighters"]))
                        self.assertEqual(main.count("#attack-df2"), len(data["fighters"]))
                        for fighter, records in self.tables[code].items():
                            self.assertIn(f'{fighter}_tk8_movelist.html#{records["df+2"][0]["anchor"]}', main)
                    else:
                        self.assertEqual(main.count("<details>" if view == "C" else 'scope="row"'), len(DEFAULTS))
                        for cmd in DEFAULTS:
                            for fighter in ("king","kazuya"):
                                source, = self.tables[code][fighter][cmd]
                                self.assertIn(f'{fighter}_tk8_movelist.html#{source["anchor"]}', main)
                                self.assertIn(source["name"], unescape(main))
                                self.assertIn(source["start"] + " / " + source["block"], main)
                    if view == "C":
                        guide = re.search(r'<section class="guide" aria-labelledby="guide-title">(.*?)</section>', html)[1]
                        self.assertNotRegex(guide, r"i14|[−-]12", "Do not give away the first answer")

    def test_all_packed_string_rows_and_branch_references_match_the_source(self):
        for code,meta in LOCALES.items():
            html = self.site[SITE / meta["dir"] / "string-map.html"]
            data = json.loads(re.search(r'<script id="snapshot" type="application/json">(.*?)</script>',html)[1])
            self.assertNotIn("records", data)
            rows = load_strings(code)
            groups = load_branches(rows)
            self.assertEqual(rows.keys(), data["strings"].keys())
            self.assertEqual(groups.keys(), data["branches"].keys())
            for slug, moves in rows.items():
                with self.subTest(code=code,slug=slug):
                    for packed,row in zip(data["strings"][slug], moves, strict=True):
                        self.assertEqual(packed[:5], [row[k] for k in ("cmd","shape","block","name","anchor")])
                        self.assertEqual(packed[5:], [row["level"]] if row["shape"] == "?" else [])
                    decoded = [{**group, **{k:[moves[i] for i in group[k]] for k in ("children","more")}}
                               for group in data["branches"][slug]]
                    self.assertEqual(decoded, groups[slug])
                    fighter=(SITE/meta["dir"]/data["fighters"][slug]["file"]).read_text(encoding="utf-8")
                    self.assertIn(f'href="string-map.html#fighter={slug}"', fighter)
                    self.assertEqual(len(re.findall(r'<a\b[^>]* data-tool="strings"', fighter)), 1)

    def test_event_asset_is_first_party_and_idempotent(self):
        client = (HERE / "usage" / "client.js").read_text(encoding="utf-8")
        self.assertEqual((SITE / "assets" / "tool-usage.js").read_text(encoding="utf-8"), client)
        self.assertRegex(client, r"const endpoint = '(?:https://tk8-practice-counts\.[a-z0-9-]+\.workers\.dev/event)?';")
        self.assertNotRegex(client, r"localStorage|sessionStorage|document\.cookie|location\.search|sendBeacon")
        self.assertNotIn("console.", (HERE / "usage" / "worker.mjs").read_text(encoding="utf-8"))
        self.assertIn("[observability]\nenabled = false", (HERE / "usage" / "wrangler.toml").read_text(encoding="utf-8"))
        for code, meta in LOCALES.items():
            for path in (SITE / meta["dir"]).glob("*.html"):
                page = path.read_text(encoding="utf-8")
                with self.subTest(locale=code, page=path.name):
                    if path.name == "404.html":
                        self.assertNotIn("tool-usage.js", page)
                        continue
                    self.assertEqual(page.count("tool-usage.js"), 1)
                    self.assertIn(f'<script defer src="{asset_href(code, "assets/tool-usage.js")}"></script>', page)
                    self.assertTrue(with_tool_usage(page, code) == page, path.name)


if __name__ == "__main__":
    unittest.main()
