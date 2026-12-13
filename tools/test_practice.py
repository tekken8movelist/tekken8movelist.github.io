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
from hub_tools import TOOLS
from locales import LOCALES, asset_href, page_href, public_url
from site_analytics import with_tool_usage


class PracticeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = {path: markup for path, markup in pages()}
        cls.tables = {locale: load_data(locale) for locale in LOCALES}

    def test_build_matches_all_nine_static_pages(self):
        self.assertEqual(set(ROUTES.values()), {"switch-lab.html", "frame-explorer.html", "frame-review.html"})
        self.assertEqual(len(self.site), 9)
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
                    self.assertEqual(nav.count('aria-current="page"'), 1)
                    for dest in TOOLS:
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
                    self.assertEqual(data["records"], self.tables[code])
                    self.assertEqual(data["fighters"].keys(), self.tables[code].keys())
                    for fighter in data["fighters"].values():
                        self.assertTrue(fighter["source"].startswith("https://wavu.wiki/t/"))
                        self.assertTrue((folder / fighter["file"]).is_file())
                    if view == "B":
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
