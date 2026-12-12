"""Checks shared by the authored and derived character-select hubs."""

import re
import sys
import unittest
from html import unescape
from pathlib import Path
from urllib.parse import urljoin

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from augment_hub import add_language_control  # noqa: E402
from build_hub import derive  # noqa: E402
from hub_i18n import (  # noqa: E402
    COUNT_LINE, HUB, hub_strings, label_portraits, locale_control,
)
from locales import DEFAULT_LOCALE, LOCALES, public_url  # noqa: E402


class HubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        source = HUB.read_text(encoding="utf-8")
        cls.hubs = {
            code: source if code == DEFAULT_LOCALE else derive(source, code)
            for code in LOCALES
        }

    def test_source_and_disclaimer_are_separate_in_every_language(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                footer = markup.split("<footer ", 1)[1].split("</footer>", 1)[0]
                copies = re.findall(r'<p class="footer-copy">(.*?)</p>', footer, re.S)
                self.assertEqual(len(copies), 2)
                source, fan = copies
                self.assertIn('href="https://wavu.wiki/"', source)
                self.assertIn(">Wavu Wiki</a>", source)
                self.assertIn('href="https://www.bandainamcoent.com/games/tekken-8"', fan)
                self.assertIn(">Bandai Namco Entertainment Inc.</a>", fan)
                s = hub_strings(markup, code)
                for key in ("footerSource", "footerSourceTail"):
                    self.assertIn(s[key], source)
                for key in ("footerFan", "footerFanTail"):
                    self.assertIn(s[key], fan)
                self.assertIn(s["footerLegal"], footer)

    def test_titles_and_counts_distinguish_published_and_announced_fighters(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                s = hub_strings(markup, code)
                pages = len(re.findall(r'<a class="card"[^>]*href="[^"]+">', markup))
                upcoming = markup.count('<div class="card soon"')
                self.assertIn(COUNT_LINE[code].format(pages=pages, fighters=pages + upcoming), markup)
                self.assertEqual(markup.count('<h2 class="gt">'), markup.count(" data-gsec>"))
                self.assertEqual(re.findall(r"<h1>(.*?)</h1>", markup), [s["hubTitle"]])
                self.assertIn(f'<p class="sub">{s["hubSub"]}</p>', markup)
                self.assertEqual(re.findall(r"<title>(.*?)</title>", unescape(markup)), [s["pageTitle"]])
                for name, key in (
                    ("description", "metaDescription"),
                    ("og:title", "pageTitle"),
                    ("twitter:title", "pageTitle"),
                    ("og:description", "shareDescription"),
                    ("twitter:description", "shareDescription"),
                ):
                    found = re.findall(rf'<meta (?:name|property)="{name}" content="([^"]*)">', markup)
                    self.assertEqual([unescape(v) for v in found], [s[key]])
                for key in ("hubSub", "metaDescription", "shareDescription"):
                    for term in (str(pages), "PS5", "Xbox"):
                        self.assertIn(term, s[key])

    def test_language_links_match_canonical_hubs(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                control = locale_control(code)
                self.assertEqual(markup.count(control), 1)
                self.assertIn(">English<", control)
                if code == "hans":
                    self.assertIn(">繁體</a>", control)
                links = re.findall(r'<a href="([^"]+)" lang="[^"]+" hreflang="([^"]+)">', control)
                self.assertEqual(len(links), len(LOCALES) - 1)
                own = public_url(code, "index.html")
                self.assertEqual(
                    {lang: urljoin(own, href) for href, lang in links},
                    {m["hreflang"]: public_url(other, "index.html")
                     for other, m in LOCALES.items() if other != code},
                )

    def test_augment_updates_the_existing_language_control_once(self) -> None:
        source = self.hubs[DEFAULT_LOCALE]
        stale = source.replace(">English</a>", ">EN</a>")
        self.assertEqual(add_language_control(stale), (source, True))
        self.assertEqual(add_language_control(source), (source, False))

    def test_card_fallbacks_do_not_repeat_the_accessible_name(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                cards = re.findall(r'<a class="card".*?</a>', markup, re.S)
                self.assertTrue(cards)
                for card in cards:
                    for decoration in ("cwm", "cmono"):
                        self.assertIn(f'class="{decoration}" aria-hidden="true" data-nosnippet', card)
                    self.assertIn('class="cnm"', card)

    def test_portraits_describe_the_local_fighter_and_links_use_only_the_plate(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                cards = re.findall(r'<a class="card".*?</a>|<div class="card soon".*?</div>', markup, re.S)
                self.assertEqual(len(cards), markup.count("<img "))
                descriptions = set()
                for card in cards:
                    image = re.search(r'<img [^>]*>', card).group()
                    slug = re.search(r'avatars/([^/]+)\.webp"', image)[1]
                    name = unescape(re.search(r'<span class="cnm"><b>([^<]+)</b>', card)[1])
                    alt = re.findall(r' alt="([^"]*)"', image)
                    self.assertEqual(len(alt), 1, image)
                    text = unescape(alt[0]).strip()
                    self.assertIn(name, text)
                    self.assertIn({"hans": "头像", "hant": "頭像", "en": "portrait"}[code], text)
                    self.assertNotIn(text, descriptions)
                    descriptions.add(text)
                    if card.startswith("<a "):
                        target = f"fighter-{slug}"
                        self.assertEqual(re.findall(r'aria-labelledby="([^"]*)"', card), [target])
                        self.assertIn(f'<span class="cplate" id="{target}"><span class="cnm">', card)
                        self.assertEqual(markup.count(f'id="{target}"'), 1)
                        self.assertNotIn('aria-label="', card)
                    else:
                        self.assertIn('aria-hidden="true"', image)
                self.assertEqual(label_portraits(markup, code), markup)
                stale = re.sub(r'(<img [^>]*?) alt="[^"]*"', r'\1 alt=""', markup)
                self.assertNotEqual(stale, markup)
                self.assertEqual(label_portraits(stale, code), markup)


if __name__ == "__main__":
    unittest.main()
