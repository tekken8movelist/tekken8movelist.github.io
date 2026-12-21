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
from hub_tools import FEATURED, TOOLS as PRACTICE_TOOLS, with_tools  # noqa: E402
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

    def test_practice_links_are_localized_and_crawlable_without_scripts(self) -> None:
        expected = {
            "hans": ("训练工具", "换角对照", "全员对比", "派生速查", "按招选角"),
            "hant": ("訓練工具", "換角對照", "全員對照", "派生速查", "按招選角"),
            "en": ("Practice tools", "Switch Lab", "Frame Explorer", "String Map", "Fighter Finder"),
        }
        destinations = {
            "switch": "switch-lab.html",
            "explorer": "frame-explorer.html",
            "strings": "string-map.html",
            "finder": "fighter-finder.html",
        }
        self.assertEqual([tool.key for tool in FEATURED], list(destinations))
        self.assertEqual([tool.page for tool in PRACTICE_TOOLS if tool not in FEATURED], ["frame-review.html"])
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                shelves = re.findall(r'<nav data-tool-shelf\b.*?</nav>', markup, re.S)
                self.assertEqual(len(shelves), 1)
                shelf = shelves[0]
                self.assertLess(markup.index(shelf), markup.index('<input id="q"'))
                self.assertIn(f'<h2 id="practice-tools">{expected[code][0]}</h2>', shelf)
                self.assertIn('aria-labelledby="practice-tools"', shelf)
                self.assertNotIn('class="card"', shelf)
                self.assertNotIn("onclick", shelf)
                self.assertNotIn("nofollow", shelf)
                self.assertEqual(shelf.count("<a "), len(destinations))
                self.assertEqual(re.findall(r'data-tool="([^"]+)"', shelf), list(destinations))
                self.assertNotIn('href="frame-review.html"', shelf)
                head = markup.split("</head>", 1)[0]
                self.assertNotRegex(head, r"翻卡|复习|複習|[Ff]lashcards|Frame Review")
                for i, (key, href) in enumerate(destinations.items(), 1):
                    self.assertEqual(markup.count(f'href="{href}"'), 1)
                    link = re.search(rf'<a href="{re.escape(href)}" data-tool="{key}".*?</a>', shelf, re.S)
                    self.assertIsNotNone(link)
                    label = f"tool-{key}"
                    # The link's visible name and responsive explanation name it natively.
                    self.assertNotIn("aria-label", link[0])
                    self.assertIn(f'<b id="{label}">{expected[code][i]}</b>', link[0])
                    self.assertNotIn('aria-describedby=', link[0])
                    self.assertRegex(link[0], rf'<small id="{label}-hint">[^<]+')
                    self.assertIn('<svg aria-hidden="true"', link[0])

    def test_existing_review_stays_reachable_from_the_footer_in_each_language(self) -> None:
        labels = {"hans": "帧数复习", "hant": "幀數複習", "en": "Frame Review"}
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                intro = re.search(r'<div class="footer-intro">(.*?)</div>', markup, re.S)[1]
                self.assertEqual(markup.count('href="frame-review.html"'), 1)
                self.assertIn(
                    '<a class="legacy-review" href="frame-review.html" data-tool="review" '
                    f'data-entry="hub">{labels[code]}</a>', intro
                )
                stale = markup.replace(f'>{labels[code]}</a>', '>Old link</a>')
                self.assertNotEqual(stale, markup)
                self.assertEqual(with_tools(stale, code), markup)

    def test_practice_shelf_refreshes_stale_links_and_the_live_roster_count(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                self.assertEqual(markup.count('<style id="hub-tools">'), 1)
                self.assertEqual(with_tools(markup, code), markup)
                stale = markup.replace('href="fighter-finder.html"', 'href="frame-review.html"')
                self.assertNotEqual(stale, markup)
                self.assertEqual(with_tools(stale, code), markup)
                reduced = markup.replace('<a class="card"', '<a class="retired"', 1)
                size = reduced.count('<a class="card"')
                count = re.search(r'<small id="tool-explorer-hint">[^<]*?(\d+)', with_tools(reduced, code))
                self.assertIsNotNone(count)
                self.assertEqual(int(count[1]), size)

    def test_card_fallbacks_do_not_repeat_the_accessible_name(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                cards = re.findall(r'<a class="card".*?</a>', markup, re.S)
                self.assertTrue(cards)
                for card in cards:
                    for decoration in ("cwm", "cmono"):
                        self.assertIn(f'class="{decoration}" aria-hidden="true" data-nosnippet', card)
                    self.assertIn('class="cnm"', card)

    def test_portrait_candidates_resolve_in_each_locale_and_keep_loading_priority(self) -> None:
        for code, markup in self.hubs.items():
            with self.subTest(locale=code):
                root = "../avatars/" if LOCALES[code]["dir"] else "avatars/"
                images = re.findall(r'<img [^>]*>', markup)
                self.assertGreater(len(images), 8)
                for i, image in enumerate(images):
                    name = re.search(r'src="(?:\.\./)?avatars/(\w+\.webp)"', image)[1]
                    self.assertIn(f'src="{root}{name}"', image)
                    self.assertEqual(re.findall(r'srcset="([^"]+)"', image),
                                     [f"{root}320/{name} 320w, {root}{name} 512w"])
                    self.assertEqual(image.count(' sizes="'), 1)
                    self.assertEqual('fetchpriority="high"' in image, i == 0)
                    self.assertEqual('loading="lazy"' in image, i >= 8)
                stale = markup.replace("320w,", "999w,")
                self.assertEqual(label_portraits(stale, code), markup)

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
