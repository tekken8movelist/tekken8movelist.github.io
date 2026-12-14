"""Regression coverage for Fighter Finder's no-script results and source links."""

from __future__ import annotations

import re
import sys
import unittest
from copy import deepcopy
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from compare_data import load_data  # noqa: E402
from fighter_finder import _first, fallback, words  # noqa: E402
from locales import LOCALES  # noqa: E402
from practice_words import copy_for  # noqa: E402

SITE = HERE.parent / "docs"
MATCHES = {
    "asuka", "deviljin", "eddy", "heihachi", "hwoarang", "lars", "law", "lee",
    "leroy", "lidia", "miaryzo", "nina", "shaheen", "yoshimitsu",
}


class FighterFinderTests(unittest.TestCase):
    def test_first_impact_preserves_only_known_intervals(self):
        for raw, expected in (
            ("i13", 13), ("i13~14", 13), ("i15-i16", 15), ("i16-17", 16),
            ("i0", None), ("i14~12", None), (",i13", None), ("i12c", None),
            ("i12/15", None), ("—", None), ("", None),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(_first({"start": raw}), expected)

    def test_default_intersection_links_all_and_only_matching_fighters(self):
        for locale, meta in LOCALES.items():
            records = load_data(locale)
            fighters = {}
            for slug in records:
                file = f"{slug}_tk8_movelist.html"
                source = (SITE / meta["dir"] / file).read_text(encoding="utf-8")
                fighters[slug] = {"name": unescape(re.search(r"<h1>([^<]+)", source)[1]), "file": file}
            s = {**copy_for(locale), **words(locale)}
            markup = fallback(s, fighters, records)
            with self.subTest(locale=locale):
                self.assertTrue(markup.startswith(f'<div class="static"><h1>{s["finder"]}</h1>'))
                self.assertNotIn("<script", markup)
                self.assertIn(f'{s["ffMatch"]} 14 / 43', markup)
                self.assertIn(f'{s["ffUnknown"]} 7', markup)
                self.assertEqual(markup.count('scope="row"'), len(MATCHES))
                targets = re.findall(r'href="([a-z0-9_]+)_tk8_movelist\.html#([^"]+)"', markup)
                self.assertCountEqual(
                    targets, [(slug, anchor) for slug in MATCHES
                              for anchor in ("attack-df1", "attack-df2", "attack-df2")],
                )
                for slug in MATCHES:
                    self.assertIn(f'{fighters[slug]["file"]}#attack-df1', markup)
                    self.assertIn(fighters[slug]["name"], unescape(markup))

    def test_incomplete_and_ambiguous_rows_are_never_ranked(self):
        s = {**copy_for("en"), **words("en")}
        fighters = {"test": {"name": "A & B", "file": "test_tk8_movelist.html"}}
        valid = {"df+1": [{"start": "i13~15", "anchor": "attack-df1"}],
                 "df+2": [{"start": "i15", "block": "-9", "anchor": "attack-df2"}]}
        html = fallback(s, fighters, {"test": valid})
        self.assertIn("A &amp; B", html)
        self.assertIn("i13~15", html)
        for value in ("-9~-8", "-7c", "+2g", "+10?", "—", ""):
            with self.subTest(value=value):
                candidate = deepcopy(valid)
                candidate["df+2"][0]["block"] = value
                html = fallback(s, fighters, {"test": candidate})
                self.assertNotIn('scope="row"', html)
                self.assertIn(s["ffUnknown"] + " 1", html)
        for rows in ([], valid["df+1"] * 2):
            record = {**valid, "df+1": rows}
            html = fallback(s, fighters, {"test": record})
            self.assertNotIn('scope="row"', html)
            self.assertIn(s["ffUnknown"] + " 1", html)
