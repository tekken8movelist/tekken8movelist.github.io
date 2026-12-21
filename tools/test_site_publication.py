"""Publication contract for the static GitHub Pages site."""

from __future__ import annotations

import json
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

from PIL import Image

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from accent_contrast import AA_NORMAL_TEXT, WHITE, contrast_ratio  # noqa: E402
from locales import LOCALES, page_href, public_url, strings  # noqa: E402
from pad_labels import pad_legend, pad_switch  # noqa: E402
from season2_config import CHARACTERS as GENERATOR_CHARACTERS  # noqa: E402
from site_identity import (  # noqa: E402
    ALTERNATE_NAMES,
    ICON_FILES,
    SITE_NAME,
    WEBSITE_ID,
    icon_links,
)
from zh_hant import simplified_only_codepoints  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
INDEX = SITE / "index.html"
SITEMAP = SITE / "sitemap.xml"
SITEMAP_TEXT = SITE / "sitemap.txt"
ROBOTS = SITE / "robots.txt"
PUBLIC_ROOT = "https://tekken8movelist.github.io/"
CLOUDFLARE_BEACON_SOURCE = "https://static.cloudflareinsights.com/beacon.min.js"
EXPECTED_CLOUDFLARE_WEB_ANALYTICS_TOKEN = "2b712855303a44c2ab09217bf6703fe1"

EXPECTED_CHARACTER_PAGES = 43
PRACTICE_PAGES = {"switch-lab.html", "frame-explorer.html", "frame-review.html",
                  "fighter-finder.html", "string-map.html"}
# The hub, practice tools and the 404 page (tools/build_404.py).
EXPECTED_HTML_FILES = EXPECTED_CHARACTER_PAGES + len(PRACTICE_PAGES) + 2
EXPECTED_AVATARS = 44

LEGACY_PIPELINE_PAGES = (
    "xiaoyu_tk8_movelist.html",
    "jun_tk8_movelist.html",
    "kunimitsu_tk8_movelist.html",
    "clive_tk8_movelist.html",
    "law_tk8_movelist.html",
)


class ReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.references: list[tuple[str, str]] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.references.append((name, value))
            if name == "srcset" and value:
                for candidate in value.split(","):
                    self.references.append((name, candidate.strip().partition(" ")[0]))


class ElementIdParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        for name, value in attrs:
            if name == "id" and value:
                self.ids.append(value)


class CloudflareBeaconParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.beacons: list[dict[str, str | None]] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag != "script":
            return
        attributes = dict(attrs)
        if attributes.get("src") == CLOUDFLARE_BEACON_SOURCE:
            self.beacons.append(attributes)


def parse_references(path: Path) -> list[tuple[str, str]]:
    parser = ReferenceParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser.references


def resolve_local_reference(source: Path, value: str) -> Path | None:
    parsed = urlsplit(value)
    if parsed.scheme in {"http", "https", "mailto", "data"} or parsed.netloc:
        return None
    if parsed.scheme:
        raise AssertionError(f"Unsupported URL scheme in {source}: {value}")
    if not parsed.path:
        return None
    if parsed.path.startswith(("/", "\\")):
        raise AssertionError(f"Site-root absolute reference in {source}: {value}")

    target = (source.parent / unquote(parsed.path)).resolve()
    try:
        target.relative_to(SITE.resolve())
    except ValueError as error:
        raise AssertionError(f"Reference escapes docs/ in {source}: {value}") from error
    return target


def published_pages() -> list[Path]:
    """Every HTML file the site actually serves, in all three locale trees."""
    pages = list(SITE.glob("*.html"))
    for meta in LOCALES.values():
        if meta["dir"]:
            pages.extend((SITE / meta["dir"]).glob("*.html"))
    return sorted(pages)


CHINESE = re.compile(r"[一-鿿]")
_CODE_BLOCK = re.compile(r"<(script|style)\b[^>]*>(.*?)</\1>", re.S | re.I)
# a source comment is not page copy: the shared notation stylesheet documents
# its per-character accents in Simplified (`/* 阿丽莎 · 樱粉 */`) and the legend
# stylesheet quotes the Chinese key it is describing
_SOURCE_COMMENT = re.compile(r"/\*.*?\*/|^[ \t]*//.*$", re.S | re.M)
_STRING_LITERAL = re.compile(r"'([^'\n]*)'|\"([^\"\n]*)\"")
_COPY_ATTRIBUTE = re.compile(
    r'\b(?:content|alt|title|placeholder|aria-label)="([^"]*)"'
)
# The one thing a page may say in a language that is not its own: a control
# that labels its choices in the reader's language cannot be used to leave, so
# `简` is the only way an English page can offer Simplified to someone who
# reads Simplified. That is the entire exemption -- two glyphs of link text.
#
# It used to be written as three regexes that deleted the whole switcher
# element before scanning. An exemption shaped like a region is wider than a
# rule about two glyphs, and the difference shipped: `aria-label="Language /
# 语言"` sat on the opening tag of `.lcseg`, inside the deleted span, on all 42
# English pages. Same failure as the "bilingual by design" slots this test was
# written to replace -- the shape of the hole is what copy hides in, not its
# size.
_LANGUAGE_SELF_NAMES = frozenset({"简", "繁"})


def reader_text(markup: str) -> list[str]:
    """Every string a reader, a crawler or a screen reader can end up seeing.

    Not just the rendered body: `<meta>` and `<title>` reach link previews and
    search results, `alt`/`aria-label` reach assistive tech, and a string
    literal inside an inline script reaches the screen the moment the script
    runs. All three shipped untranslated because the first sweep looked only
    between the tags.
    """
    found: list[str] = []
    for block in _CODE_BLOCK.finditer(markup):
        for literal in _STRING_LITERAL.finditer(
            _SOURCE_COMMENT.sub(" ", block.group(2))
        ):
            found.append(literal.group(1) or literal.group(2) or "")
    body = _CODE_BLOCK.sub(" ", markup)
    found.extend(match.group(1) for match in _COPY_ATTRIBUTE.finditer(body))
    found.extend(re.sub(r"<[^>]+>", "\n", body).split("\n"))
    return [text.strip() for text in found if text.strip()]


def generator_pages() -> set[str]:
    """Filenames build_season2.py owns.

    Only a build-provenance split now, not a contract one. The five one-shot
    pipeline pages (jun, xiaoyu, kunimitsu, clive, law) are still published
    from hand-converted HTML rather than a structured snapshot, so their two
    other locales come from their own producers -- `build_legacy_hant.py` and
    `build_legacy_en.py` -- instead of from the generator. They reached all
    three trees anyway, with the same hreflang block as everyone else, so the
    locale contract below covers all 41 pages and both callers below take this
    set unioned with `LEGACY_PIPELINE_PAGES`.

    Migrating them into the generator is still an open project of its own --
    see design/plans/2026-07-26-pipeline-page-migration.md -- but nothing in
    this file waits on it any more.
    """
    return {config["filename"] for config in GENERATOR_CHARACTERS.values()}


class SearchLinkParser(HTMLParser):
    """Read head links without assuming attribute order or hiding duplicates."""

    def __init__(self) -> None:
        super().__init__()
        self.canonicals: list[str] = []
        self.alternates: list[tuple[str, str]] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag != "link":
            return
        attributes = dict(attrs)
        rel = (attributes.get("rel") or "").lower().split()
        href = attributes.get("href") or ""
        if "canonical" in rel:
            self.canonicals.append(href)
        if "alternate" in rel:
            self.alternates.append((attributes.get("hreflang") or "", href))


class SitePublicationContractTest(unittest.TestCase):
    def test_publication_root_is_isolated(self) -> None:
        self.assertTrue(INDEX.is_file())
        self.assertTrue((SITE / ".nojekyll").is_file())
        self.assertEqual(list(ROOT.glob("*.html")), [])
        site_directories = {path.name for path in SITE.iterdir() if path.is_dir()}
        self.assertIn("avatars", site_directories)
        # the locale trees are the only directories the build may add, and they
        # come from the locale table rather than a hand-kept list, so adding a
        # fourth language does not need this assertion edited
        locale_directories = {
            meta["dir"] for meta in LOCALES.values() if meta["dir"]
        }
        self.assertLessEqual(
            site_directories, {"avatars", "assets"} | locale_directories
        )

    def test_every_locale_tree_holds_every_page(self) -> None:
        """No locale is short of a page any more.

        The five pipeline pages have no structured snapshot, so neither
        locale can come from `build_season2.py`. Traditional converts the
        published Simplified page (`build_legacy_hant.py`); English rebuilds
        it, taking move names from the Wavu scrape in `wavu_*_names.txt` and
        the rest of the copy from `legacy_en.py` (`build_legacy_en.py`).
        """
        owned = generator_pages() | set(LEGACY_PIPELINE_PAGES)
        expected = {"hant": owned, "en": owned}
        for code, meta in LOCALES.items():
            if not meta["dir"]:
                continue
            with self.subTest(locale=code):
                tree = SITE / meta["dir"]
                self.assertTrue(tree.is_dir(), f"{meta['dir']} not built")
                self.assertEqual(
                    {path.name for path in tree.glob("*_tk8_movelist.html")},
                    expected[code],
                )

    def test_locale_trees_declare_their_language_and_cross_link(self) -> None:
        # the hubs too: the Simplified one carried no hreflang at all until
        # 2026-11-19, because this test only looked at character pages
        owned = generator_pages() | set(LEGACY_PIPELINE_PAGES) | {"index.html"} | PRACTICE_PAGES
        expected = {info["hreflang"]: other for other, info in LOCALES.items()}
        expected.update({"zh-TW": "hant", "x-default": "en"})
        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            for page in sorted(p for p in tree.glob("*.html")
                               if p.name in owned):
                with self.subTest(locale=code, page=page.name):
                    markup = page.read_text(encoding="utf-8")
                    self.assertIn(f'<html lang="{meta["lang"]}"', markup)
                    self.assertIn(
                        f'<link rel="canonical" href='
                        f'"{public_url(code, page.name)}">',
                        markup,
                    )
                    for language, target in expected.items():
                        self.assertIn(
                            f'<link rel="alternate" hreflang="{language}" '
                            f'href="{public_url(target, page.name)}">',
                            markup,
                        )

    def test_the_traditional_tree_carries_no_simplified_only_glyph(self) -> None:
        """Nothing else would catch a string that skipped the converter.

        Same reach as the English check, and for the same reason: the hub's
        og:description and its search script's `' 名匹配'` both skipped the
        converter and neither was between a pair of tags.
        """
        alphabet = simplified_only_codepoints()
        tree = SITE / LOCALES["hant"]["dir"]
        for page in sorted(tree.glob("*.html")):
            stray = set("".join(
                fragment
                for fragment in reader_text(page.read_text(encoding="utf-8"))
                if fragment not in _LANGUAGE_SELF_NAMES
            ))
            stray &= alphabet
            with self.subTest(page=page.name):
                self.assertEqual(stray, set(), f"{page.name}: {sorted(stray)}")

    def test_the_english_tree_carries_no_chinese_at_all(self) -> None:
        """One exception, and it is the language switcher naming itself.

        The first version of this test allowed four "bilingual by design"
        slots and passed while the pages still showed `Throws 投技`, 风间仁
        under every h1, and a Chinese sentence in the footer. Allowing a slot
        is how copy hides. The only Chinese an English page may now contain is
        简 and 繁 as the switcher's own link text, because a language control
        that labels its choices in the reader's language cannot be used to
        leave -- and the exemption is those two glyphs, not the element they
        sit in. Deleting the element instead is what let `Language / 语言` ride
        along in its `aria-label`, which a screen reader reads out.

        `reader_text` deliberately reaches past the rendered body into script
        string literals and the head -- `n + ' 名匹配'` and the og:description
        are both copy, and both shipped in Chinese because the earlier sweep
        only looked at what was between the tags.
        """
        tree = SITE / LOCALES["en"]["dir"]
        for page in sorted(tree.glob("*.html")):
            stray = sorted({
                fragment for fragment in reader_text(page.read_text(encoding="utf-8"))
                if CHINESE.search(fragment) and fragment not in _LANGUAGE_SELF_NAMES
            })
            with self.subTest(page=page.name):
                self.assertEqual(stray, [], f"{page.name}: {stray[:3]}")

    def test_expected_page_and_avatar_inventory(self) -> None:
        html_files = sorted(SITE.glob("*.html"))
        character_pages = sorted(SITE.glob("*_tk8_movelist.html"))
        avatars = sorted((SITE / "avatars").glob("*.png"))
        self.assertEqual(len(html_files), EXPECTED_HTML_FILES)
        self.assertEqual(len(character_pages), EXPECTED_CHARACTER_PAGES)
        self.assertEqual(len(avatars), EXPECTED_AVATARS)

    def test_portrait_variants_match_declared_sizes_and_reduce_transfer(self) -> None:
        portraits = SITE / "avatars"
        full = sorted(portraits.glob("*.webp"))
        for width in (128, 320, 512):
            directory = portraits if width == 512 else portraits / str(width)
            files = sorted(directory.glob("*.webp"))
            self.assertEqual([p.name for p in files], [p.name for p in full])
            for path, original in zip(files, full):
                with self.subTest(image=path.relative_to(SITE)):
                    with Image.open(path) as image:
                        self.assertEqual(image.format, "WEBP")
                        self.assertEqual(image.size, (width, width))
                        image.load()
                    if width < 512:
                        self.assertLess(path.stat().st_size, original.stat().st_size)

    def test_homepage_links_every_character_page(self) -> None:
        references = parse_references(INDEX)
        linked_pages = {
            value
            for name, value in references
            if name == "href" and value.endswith("_tk8_movelist.html")
        }
        checked_in_pages = {
            path.name for path in SITE.glob("*_tk8_movelist.html")
        }
        self.assertEqual(linked_pages, checked_in_pages)

        linked_avatars = {
            value
            for name, value in references
            if name == "src" and value.startswith("avatars/")
        }
        # cards load the WebP copy (tools/build_avatars_webp.py); the PNG
        # stays for og:image / twitter:image
        checked_in_avatars = {
            f"avatars/{path.name}" for path in (SITE / "avatars").glob("*.webp")
        }
        self.assertEqual(linked_avatars, checked_in_avatars)
        self.assertEqual(
            {p.stem for p in (SITE / "avatars").glob("*.webp")},
            {p.stem for p in (SITE / "avatars").glob("*.png")},
        )
        # homepage is dark-only (2026-07-22): the light-avatar swap must stay gone
        self.assertNotIn("avatars-light/", INDEX.read_text(encoding="utf-8"))

    def test_all_local_references_resolve_inside_docs(self) -> None:
        # every tree, not just the root: the derived hubs inherit the authored
        # page's relative links, so a page that exists only in Simplified has
        # to be re-pointed at ../ or the /en/ card is a 404
        failures: list[str] = []
        for page in sorted(published_pages()):
            for _, value in parse_references(page):
                try:
                    target = resolve_local_reference(page, value)
                except AssertionError as error:
                    failures.append(str(error))
                    continue
                if target is not None and not target.exists():
                    failures.append(f"Missing reference from {page.name}: {value}")
        self.assertEqual(failures, [])

    def test_homepage_discovers_every_canonical_in_two_clicks(self) -> None:
        """Use plain anchors only, without sitemap, head metadata or JavaScript."""
        homes = {
            public_url(code, "index.html"): SITE / meta["dir"] / "index.html"
            for code, meta in LOCALES.items()
        }
        expected = set(homes)
        for code, meta in LOCALES.items():
            expected.update(public_url(code, name) for name in PRACTICE_PAGES)
            expected.update(
                public_url(code, path.name)
                for path in (SITE / meta["dir"]).glob("*_tk8_movelist.html")
            )
        reached = {PUBLIC_ROOT}
        for home, path in homes.items():
            self.assertIn(home, reached, "locales must be linked from the root")
            body = path.read_text(encoding="utf-8").split("<body", 1)[1]
            links = {urljoin(home, href) for href in re.findall(r'<a\b[^>]* href="([^"]+)"', body)}
            reached.update(link for link in links if link.startswith(PUBLIC_ROOT))
        self.assertEqual(reached, expected)

    def test_section_links_and_frame_samples_in_every_locale(self) -> None:
        sections = {}
        for code, meta in LOCALES.items():
            for path in (SITE / meta["dir"]).glob("*_tk8_movelist.html"):
                with self.subTest(locale=code, page=path.name):
                    markup = path.read_text(encoding="utf-8")
                    self.assertEqual(markup.count('<nav class="move-jumps"'), 1)
                    jumps = markup.split('<nav class="move-jumps"', 1)[1].split("</nav>", 1)[0]
                    targets = re.findall(r'href="#([^"]+)"', jumps)
                    self.assertEqual(len(set(targets)), len(targets))
                    self.assertLessEqual(
                        {"attacks", "throws", "frame-data", "combos", "heat"}, set(targets)
                    )
                    self.assertEqual("stances" in targets, ' id="stances"' in markup)
                    self.assertEqual("ten-strings" in targets, ' id="ten-strings"' in markup)
                    self.assertEqual("punishers" in targets, path.name in LEGACY_PIPELINE_PAGES)
                    links = set(re.findall(r'<a\b[^>]* href="#([^"]+)"', markup))
                    self.assertEqual(links, sections.setdefault(path.name, links))
                    for target in links:
                        self.assertEqual(markup.count(f' id="{target}"'), 1, target)
                    stance_ids = set(re.findall(r' id="(stance-\d+)"', markup))
                    self.assertLessEqual(stance_ids, links)
                    self.assertEqual(markup.count('id="frame-results"'), 1)
                    tbody = markup.split('<tbody id="frame-results">', 1)[1].split("</tbody>", 1)[0]
                    self.assertEqual(tbody.count("<tr>"), 5)
                    self.assertNotIn("—", tbody)
                    self.assertNotIn("…", tbody)
                    self.assertIn(strings(code)["frameSearch"], markup)
                    if code == "en":
                        desc = re.search(r'<meta name="description" content="([^"]+)"', markup)[1]
                        for term in ("move list", "frame data", "PS5", "Xbox"):
                            self.assertIn(term, desc)
                        self.assertNotRegex(markup, r"(?<!\d)1 combo routes|[Ss]tance stances")

    def test_html_files_are_parseable(self) -> None:
        for page in published_pages():
            with self.subTest(page=str(page.relative_to(SITE))):
                parse_references(page)

    def test_cloudflare_web_analytics_covers_every_published_page(self) -> None:
        tokens: set[str] = set()
        for page in published_pages():
            with self.subTest(page=str(page.relative_to(SITE))):
                html = page.read_text(encoding="utf-8")
                parser = CloudflareBeaconParser()
                parser.feed(html)
                parser.close()

                self.assertEqual(len(parser.beacons), 1)
                attributes = parser.beacons[0]
                self.assertEqual(attributes.get("type"), "module")
                beacon_data = attributes.get("data-cf-beacon")
                self.assertIsNotNone(beacon_data)
                config = json.loads(beacon_data)
                token = config.get("token")
                self.assertIsInstance(token, str)
                self.assertRegex(token, r"^[0-9a-f]{32}$")
                self.assertEqual(token, EXPECTED_CLOUDFLARE_WEB_ANALYTICS_TOKEN)
                self.assertLess(
                    html.index(CLOUDFLARE_BEACON_SOURCE), html.rindex("</body>")
                )
                tokens.add(token)

        self.assertEqual(len(tokens), 1)

    def test_search_discovery_files_cover_every_published_page(self) -> None:
        self.assertTrue(SITEMAP.is_file())
        self.assertTrue(ROBOTS.is_file())

        namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        root = ElementTree.parse(SITEMAP).getroot()
        self.assertEqual(root.tag, "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
        sitemap_urls = {
            location.text
            for location in root.findall("sm:url/sm:loc", namespace)
            if location.text
        }
        # Every URL appears once, even when several language codes share it.
        expected_urls = set()
        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            expected_urls.add(public_url(code, "index.html"))
            expected_urls.update(public_url(code, name) for name in PRACTICE_PAGES)
            expected_urls.update(
                public_url(code, page.name)
                for page in tree.glob("*_tk8_movelist.html")
            )
        self.assertEqual(sitemap_urls, expected_urls)
        self.assertEqual(len(root.findall("sm:url", namespace)), len(expected_urls))

        # every URL dates its last content change (tools/build_sitemap.py
        # derives it from a content hash, so it never claims a change that
        # did not happen), and the manifest agrees with the pages on disk
        for url in root.findall("sm:url", namespace):
            lastmod = url.findtext("sm:lastmod", namespaces=namespace)
            with self.subTest(lastmod_for=url.findtext("sm:loc", namespaces=namespace)):
                self.assertEqual(len(url.findall("sm:loc", namespace)), 1)
                self.assertRegex(lastmod or "", r"^\d{4}-\d{2}-\d{2}$")
        import build_sitemap  # noqa: E402  (local: only this test needs it)
        _, changed = build_sitemap.refresh_lastmod(build_sitemap.load_lastmod(), "9999-12-31")
        self.assertEqual(changed, 0, "a page changed without its sitemap lastmod moving")

        # and each URL declares the alternates that exist for it
        xhtml = {"xhtml": "http://www.w3.org/1999/xhtml"}
        for url in root.findall("sm:url", namespace):
            location = url.findtext("sm:loc", namespaces=namespace)
            alternates = url.findall("xhtml:link", xhtml)
            with self.subTest(url=location):
                self.assertTrue(alternates, "no alternates declared")
                self.assertIn(
                    "x-default",
                    {link.get("hreflang") for link in alternates},
                )
                for link in alternates:
                    self.assertIn(link.get("href"), expected_urls)

        # the plain-text sitemap (Google reads it when it will not read the XML)
        # is the XML's <loc> list, same order, one URL per line and nothing else
        self.assertTrue(SITEMAP_TEXT.is_file())
        text_bytes = SITEMAP_TEXT.read_bytes()
        self.assertFalse(text_bytes.startswith(b"\xef\xbb\xbf"), "BOM in sitemap.txt")
        self.assertNotIn(b"\r", text_bytes)
        self.assertEqual(
            text_bytes.decode("utf-8").splitlines(),
            [
                location.text
                for location in root.findall("sm:url/sm:loc", namespace)
            ],
        )

        robots = ROBOTS.read_text(encoding="utf-8")
        self.assertIn("User-agent: *", robots)
        self.assertIn("Allow: /", robots)
        self.assertIn(f"Sitemap: {PUBLIC_ROOT}sitemap.xml", robots)
        self.assertIn(f"Sitemap: {PUBLIC_ROOT}sitemap.txt", robots)

    def test_phone_layout_media_query_covers_every_page(self) -> None:
        for name in LEGACY_PIPELINE_PAGES:
            with self.subTest(page=name):
                html = (SITE / name).read_text(encoding="utf-8")
                self.assertIn('<style id="mobile-phone">', html)
                self.assertIn("@media (max-width: 640px)", html)

        generated_pages = [
            path
            for path in SITE.glob("*_tk8_movelist.html")
            if path.name not in LEGACY_PIPELINE_PAGES
        ]
        self.assertEqual(
            len(generated_pages),
            EXPECTED_CHARACTER_PAGES - len(LEGACY_PIPELINE_PAGES),
        )
        for page in generated_pages:
            with self.subTest(page=page.name):
                html = page.read_text(encoding="utf-8")
                self.assertIn("@media (max-width: 640px)", html)
                self.assertNotIn("width: 600px", html)

    def test_every_character_page_can_reach_the_hub(self) -> None:
        for code, meta in LOCALES.items():
            pages = sorted((SITE / meta["dir"]).glob("*_tk8_movelist.html"))
            self.assertEqual(len(pages), EXPECTED_CHARACTER_PAGES)
            s = strings(code)
            for page in pages:
                with self.subTest(locale=code, page=page.name):
                    html = page.read_text(encoding="utf-8")
                    self.assertEqual(html.count('<div class="hdrtop">'), 1)
                    self.assertEqual(html.count('<nav class="revealbar"'), 1)
                    self.assertEqual(html.count('<header id="top">'), 1)
                    self.assertIn("visibility: hidden;", html)
                    # The HTML alone must point at the canonical hub. Both
                    # accessible names must include their visible link text.
                    self.assertEqual(html.count('href="./" data-home'), 2)
                    for selector, text in ((' class="home"', s["crumb"]), ("", s["crumbShort"])):
                        self.assertIn(text, s["crumbAria"])
                        self.assertIn(
                            f'<a{selector} href="./" data-home aria-label="{s["crumbAria"]}">'
                            f'<span aria-hidden="true">←</span>{" " if not selector else ""}{text}</a>',
                            html,
                        )

    def test_language_links_keep_the_same_fighter(self) -> None:
        for code, meta in LOCALES.items():
            for page in (SITE / meta["dir"]).glob("*_tk8_movelist.html"):
                with self.subTest(locale=code, page=page.name):
                    markup = page.read_text(encoding="utf-8")
                    controls = re.findall(r'<div class="lcgl">.*?</div>', markup, re.S)
                    self.assertEqual(len(controls), 1)
                    self.assertEqual(controls[0].count("<a "), len(LOCALES) - 1)
                    for other, info in LOCALES.items():
                        label = "English" if other == "en" else info["short"]
                        if code == other:
                            self.assertIn(f'<span aria-current="true">{label}</span>', controls[0])
                        else:
                            self.assertIn(
                                f'<a href="{page_href(code, other, page.name)}" lang="{info["lang"]}" '
                                f'hreflang="{info["hreflang"]}">{label}</a>', controls[0],
                            )

    def test_character_pages_show_portrait_and_official_profile(self) -> None:
        pages = sorted(SITE.glob("*_tk8_movelist.html"))
        self.assertEqual(len(pages), EXPECTED_CHARACTER_PAGES)
        for page in pages:
            with self.subTest(page=page.name):
                html = page.read_text(encoding="utf-8")
                slug = page.name.removesuffix("_tk8_movelist.html")
                # the portrait is set into the header band, and the file it
                # points at has to exist inside the publication root
                self.assertEqual(html.count('<div class="hero">'), 1)
                self.assertIn(f'<img src="avatars/{slug}.webp"', html)
                self.assertTrue((SITE / "avatars" / f"{slug}.png").is_file())
                # country and fighting style, taken from the official site
                self.assertEqual(html.count('<dl class="hdrbio">'), 1)
                self.assertIn("<dt>国家</dt>", html)
                self.assertIn("<dt>拳法</dt>", html)
                # ... and nothing left in English inside that row
                bio = re.search(r'<dl class="hdrbio">(.*?)</dl>', html, re.DOTALL)
                self.assertIsNotNone(bio)
                values = [
                    re.sub(r'<a href="#stance-\d+">([^<]+)</a>', r"\1", value)
                    for value in re.findall(r"<dd>(.*?)</dd>", bio.group(1))
                ]
                self.assertTrue(values)
                for value in values:
                    self.assertNotRegex(
                        value,
                        r"[A-Za-z]{4,}",
                        f"untranslated profile text in {page.name}: {value}",
                    )

    def test_character_pages_split_the_legend_by_notation(self) -> None:
        # the legend explains the notation in force, so the half describing the
        # other one is noise. The legacy pages shipped a single always-visible
        # key for months because nothing asserted this.
        pages = sorted(SITE.glob("*_tk8_movelist.html"))
        self.assertEqual(len(pages), EXPECTED_CHARACTER_PAGES)
        for page in pages:
            with self.subTest(page=page.name):
                html = page.read_text(encoding="utf-8")
                self.assertEqual(html.count('<div class="lgtop">'), 1)
                self.assertEqual(html.count('<div class="lgsub txt-only">'), 1)
                self.assertEqual(html.count('<div class="lgsub gfx-only">'), 1)
                # the spelled-out key belongs to text notation only
                self.assertNotIn("<b>指令说明</b>", html)
                for rule in (
                    ".legend .lgsub.txt-only {",
                    "body.txt-mode .legend .lgsub.txt-only {",
                    "body.txt-mode .legend .lgsub.gfx-only {",
                ):
                    self.assertIn(rule, html)
                # the divider needs a colour in both families
                self.assertIn("--lg-line", html)

    def test_white_text_surfaces_clear_wcag_aa_on_every_page(self) -> None:
        # The 41 accents were picked to read as accents on a dark page, so they
        # are pale: white on the raw accent ran from 3.2:1 down to Panda's
        # 1.2:1. Both the section headings and the title band paint white text
        # on the character colour, and both now use --accent-band instead.
        pages = sorted(SITE.glob("*_tk8_movelist.html"))
        self.assertEqual(len(pages), EXPECTED_CHARACTER_PAGES)
        for page in pages:
            with self.subTest(page=page.name):
                html = page.read_text(encoding="utf-8")
                bands = set(re.findall(r"--accent-band:\s*(#[0-9a-fA-F]{6})", html))
                self.assertEqual(
                    len(bands), 1, f"{page.name}: expected one --accent-band, got {bands}"
                )
                band = bands.pop()
                ratio = contrast_ratio(WHITE, band)
                self.assertGreaterEqual(
                    ratio,
                    AA_NORMAL_TEXT,
                    f"{page.name}: white on {band} is {ratio:.2f}:1",
                )
                # ... and that the surfaces actually reference it
                self.assertRegex(html, r"h2\s*\{[^}]*background:\s*var\(--accent-band\)")
                self.assertRegex(html, r"--hc-accent:\s*var\(--accent-band\)")
                # Dimming the label would spend the whole contrast margin. The
                # legacy pages still carry their original `.75` rule, so what
                # matters is the last one to be declared, not the absence of it.
                opacities = re.findall(
                    r"h2 \.en\s*\{[^}]*?opacity:\s*([0-9.]+)", html, re.DOTALL
                )
                self.assertTrue(opacities, f"{page.name}: no h2 .en opacity rule")
                self.assertEqual(
                    opacities[-1],
                    "1",
                    f"{page.name}: heading label ends up at opacity {opacities[-1]}",
                )

    def test_every_page_declares_a_reciprocal_hreflang_cluster(self) -> None:
        """Each page names itself as canonical, and every alternate answers back.

        The Simplified hub shipped with no alternates at all for months while
        the other two hubs pointed at it -- the cross-link test looked only at
        character pages. This one walks every page that carries a cluster.
        """
        clusters: dict[str, dict[str, str]] = {}
        for page in published_pages():
            if page.name == "404.html":
                continue
            relative = page.relative_to(SITE).as_posix()
            markup = page.read_text(encoding="utf-8")
            own = PUBLIC_ROOT + (relative[: -len("index.html")] if relative.endswith("index.html") else relative)
            with self.subTest(page=relative):
                head, _, body = markup.partition("</head>")
                self.assertIsNone(
                    re.search(r"""(?i)<link\b[^>]*\brel=["'](?:canonical|alternate)["']""", body),
                    "search links belong in the head",
                )
                parser = SearchLinkParser()
                parser.feed(head)
                parser.close()
                self.assertEqual(parser.canonicals, [own])
                cluster = dict(parser.alternates)
                self.assertEqual(len(cluster), len(parser.alternates), "duplicate hreflang")
                self.assertEqual(len(cluster), len(LOCALES) + 2)
                self.assertIn("x-default", cluster)
                self.assertIn(own, cluster.values(), "the cluster leaves this page out")
                clusters[own] = cluster
        for own, cluster in clusters.items():
            for language, target in cluster.items():
                with self.subTest(page=own, alternate=language):
                    self.assertIn(target, clusters, "alternate is not a published page")
                    self.assertEqual(clusters[target], cluster, "alternate answers differently")

        # Compare pairs before coercing XML to a map: duplicates must fail even
        # when their last occurrence points to the correct translation.
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
              "xhtml": "http://www.w3.org/1999/xhtml"}
        entries = ElementTree.parse(SITEMAP).findall("sm:url", ns)
        self.assertCountEqual(
            [entry.findtext("sm:loc", namespaces=ns) for entry in entries], clusters.keys()
        )
        for entry in entries:
            own = entry.findtext("sm:loc", namespaces=ns)
            with self.subTest(sitemap=own):
                links = entry.findall("xhtml:link", ns)
                self.assertCountEqual(
                    [(link.get("rel"), link.get("hreflang"), link.get("href")) for link in links],
                    [("alternate", lang, target) for lang, target in clusters[own].items()],
                )

    def test_no_placeholder_or_double_escaped_text_reaches_a_reader(self) -> None:
        """`undefined`, `NaN`, a replacement glyph or `&amp;amp;` on screen.

        Body text and copy attributes only: inline scripts legitimately say
        `typeof x === 'undefined'`, and that never reaches a reader.
        """
        import html as html_module

        suspects = ("undefined", "NaN", "[object", "�", "&amp;", "&lt;", "&gt;",
                    "​", "‌", "‍", "﻿")
        for page in published_pages():
            with self.subTest(page=page.relative_to(SITE).as_posix()):
                body = _CODE_BLOCK.sub(" ", page.read_text(encoding="utf-8"))
                texts = [m.group(1) for m in _COPY_ATTRIBUTE.finditer(body)]
                texts += re.sub(r"<[^>]+>", "\n", body).split("\n")
                # one unescape is what the browser does; anything entity-like
                # left after it was escaped twice
                shown = "\n".join(html_module.unescape(text) for text in texts)
                for suspect in suspects:
                    self.assertNotIn(suspect, shown)

    def test_titles_are_unique_across_the_site(self) -> None:
        seen: dict[str, str] = {}
        for page in published_pages():
            title = re.search(r"<title>(.*?)</title>", page.read_text(encoding="utf-8"), re.S)
            relative = page.relative_to(SITE).as_posix()
            with self.subTest(page=relative):
                self.assertIsNotNone(title)
                self.assertNotIn(title.group(1), seen, f"same title as {seen.get(title.group(1))}")
                seen[title.group(1)] = relative

    def test_share_images_exist(self) -> None:
        for page in published_pages():
            markup = page.read_text(encoding="utf-8")
            for url in re.findall(
                r'<meta (?:property="og:image"|name="twitter:image") content="([^"]+)">', markup
            ):
                with self.subTest(page=page.relative_to(SITE).as_posix(), image=url):
                    self.assertTrue(url.startswith(PUBLIC_ROOT))
                    self.assertTrue((SITE / url[len(PUBLIC_ROOT):]).is_file())

    def test_character_pages_have_unique_element_ids(self) -> None:
        # the browser gate only covers the 36 generator pages, so duplicate ids
        # injected into the 5 legacy ones would otherwise go unnoticed -- and
        # the hubs and both locale trees are published too
        for page in published_pages():
            with self.subTest(page=page.relative_to(SITE).as_posix()):
                parser = ElementIdParser()
                parser.feed(page.read_text(encoding="utf-8"))
                duplicates = sorted(
                    {value for value in parser.ids if parser.ids.count(value) > 1}
                )
                self.assertEqual(duplicates, [])

    def test_homepage_phone_layout_rules(self) -> None:
        html = INDEX.read_text(encoding="utf-8")
        marker = "@media (max-width:640px)"
        self.assertIn(marker, html)
        phone_block = html.split(marker, 1)[1]
        self.assertIn("aspect-ratio:4/5", phone_block)
        self.assertIn("body{zoom:1}", phone_block)

    def test_public_disclaimer_is_present(self) -> None:
        html = INDEX.read_text(encoding="utf-8")
        required_phrases = (
            "Wavu Wiki",
            "角色头像为非官方同人艺术演绎",
            "不作商业用途",
            "Bandai Namco Entertainment Inc.",
            "无隶属关系",
            "相关权利归 Bandai Namco Entertainment Inc. 及其他相应权利人所有",
        )
        for phrase in required_phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, html)
        self.assertNotIn("生成式 AI", html)

    def test_hub_font_subset_covers_every_rendered_character(self) -> None:
        """Noto Sans SC is requested with text=<the hub's own characters>.

        A glyph missing from the subset would quietly render in the fallback
        face, so each hub's request must cover everything that hub shows
        (tools/hub_fonts.py), and both font links must load without blocking.
        """
        import html as html_module
        from urllib.parse import unquote

        from hub_fonts import rendered_characters

        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            with self.subTest(locale=code):
                markup = (tree / "index.html").read_text(encoding="utf-8")
                noto = re.findall(r'href="(https://fonts\.googleapis\.com/css2\?family=Noto[^"]*)"', markup)
                self.assertTrue(noto)
                subset = unquote(html_module.unescape(noto[0]).split("text=", 1)[1])
                missing = set(rendered_characters(markup)) - set(subset)
                self.assertEqual(missing, set())
                # the <noscript> twins are meant to be plain links
                scripted = re.sub(r"<noscript>.*?</noscript>", "", markup, flags=re.S)
                links = re.findall(r'<link rel="stylesheet" href="https://fonts[^>]*>', scripted)
                self.assertEqual(len(links), 2)
                for link in links:
                    self.assertIn('media="print"', link)

    def test_every_character_page_links_every_other_fighter(self) -> None:
        """The footer roster: each page reachable from every other one.

        Before 2026-11 a character page's only internal inbound link was the
        hub, and Search Console held eight of them at "crawled - currently
        not indexed".
        """
        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            pages = {p.name for p in tree.glob("*_tk8_movelist.html")}
            self.assertEqual(len(pages), EXPECTED_CHARACTER_PAGES)
            for name in sorted(pages):
                with self.subTest(locale=code, page=name):
                    html = (tree / name).read_text(encoding="utf-8")
                    roster = re.search(r'<nav class="roster".*?</nav>', html, re.S)
                    self.assertIsNotNone(roster)
                    linked = set(re.findall(r'href="([a-z0-9]+_tk8_movelist\.html)"', roster.group(0)))
                    self.assertEqual(linked, pages - {name})
                    self.assertIn('aria-current="page"', roster.group(0))

    def test_meta_descriptions_are_long_enough_and_distinct(self) -> None:
        """Bing Webmaster flagged 12 pages as "too short" in 2026-11.

        Every flagged one was under 100 characters (the hubs at 88, 金/熊/雷欧
        at 94-95); Bing asks for 150-160. Chinese reads far more per character
        than English, so the floor is Bing's threshold rather than its target,
        and the ceiling is where search results truncate. Within one tree no
        two pages may share a description -- the old template differed only by
        the name.
        """
        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            seen: dict[str, str] = {}
            for page in sorted(tree.glob("*.html")):
                with self.subTest(locale=code, page=page.name):
                    html = page.read_text(encoding="utf-8")
                    match = re.search(r'<meta name="description" content="([^"]*)"', html)
                    self.assertIsNotNone(match)
                    description = match.group(1).replace("&amp;", "&")
                    self.assertGreaterEqual(len(description), 100, description)
                    self.assertLessEqual(len(description), 160, description)
                    self.assertNotIn(description, seen, seen.get(description))
                    seen[description] = page.name

    def test_every_page_carries_the_one_site_name(self) -> None:
        """Google prints a site name beside every result, and reads one per host.

        It printed "GitHub" for this one until 2026-12: three hubs and four
        page families each named the site their own way, two of them pointing
        the `WebSite` node at a subdirectory, which Google does not accept as
        a site. Every page now says the same name about the same root URL, and
        only the page at that root lists the alternates.
        """
        for page in published_pages():
            relative = page.relative_to(SITE).as_posix()
            if relative == "404.html":
                continue
            markup = page.read_text(encoding="utf-8")
            with self.subTest(page=relative):
                self.assertEqual(
                    re.findall(r'<meta property="og:site_name" content="([^"]*)">', markup),
                    [SITE_NAME],
                )
                blocks = re.findall(
                    r'<script type="application/ld\+json">(.*?)</script>', markup, re.S
                )
                self.assertEqual(len(blocks), 1)
                data = json.loads(blocks[0])
                site = data if data["@type"] == "WebSite" else data["isPartOf"]
                self.assertEqual(site["@type"], "WebSite")
                self.assertEqual(site["@id"], WEBSITE_ID)
                self.assertEqual(site["name"], SITE_NAME)
                self.assertEqual(site["url"], PUBLIC_ROOT)
                if relative == "index.html":
                    # the last resort Google documents: the hostname itself
                    self.assertEqual(site["alternateName"], list(ALTERNATE_NAMES))
                    self.assertEqual(site["alternateName"][-1], "tekken8movelist.github.io")
                else:
                    self.assertNotIn("alternateName", site)
        # and the name is somewhere a reader of the root hub can see it
        hub_body = _CODE_BLOCK.sub(" ", INDEX.read_text(encoding="utf-8"))
        self.assertIn(f">{SITE_NAME}<", hub_body)

    def test_structured_data_describes_the_page_it_is_on(self) -> None:
        """`url`, language and breadcrumb agree with the canonical beside them.

        The Traditional and English pipeline pages are derived from the
        published Simplified page, and their structured data went on naming
        the Simplified URL and `zh-CN` -- on ten pages, unnoticed, because the
        only assertion was that a WebPage node existed.
        """
        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            for page in sorted(tree.glob("*_tk8_movelist.html")):
                with self.subTest(locale=code, page=page.name):
                    markup = page.read_text(encoding="utf-8")
                    data = json.loads(re.search(
                        r'<script type="application/ld\+json">(.*?)</script>', markup, re.S
                    ).group(1))
                    own = public_url(code, page.name)
                    self.assertEqual(data["@type"], "WebPage")
                    self.assertEqual(data["url"], own)
                    self.assertEqual(data["inLanguage"], meta["lang"])
                    title = re.search(r"<title>(.*?)</title>", markup, re.S).group(1)
                    self.assertEqual(data["name"], title.replace("&amp;", "&"))
                    self.assertEqual(
                        [step["item"] for step in data["breadcrumb"]["itemListElement"]],
                        [public_url(code, "index.html"), own],
                    )

    def test_every_page_links_the_site_icon(self) -> None:
        """A favicon is the other half of how a result looks; there was none.

        Relative like every other asset, so a `file://` copy of the tree
        shows it too -- except on the 404 page, which is served at whatever
        path was asked for and so links the full URL.
        """
        for name in ICON_FILES:
            self.assertTrue((SITE / name).is_file(), name)
        # Google wants a multiple of 48px; the .ico must really contain one.
        # ICONDIR: reserved, type 1, count; then 16-byte entries, width first
        icon = (SITE / "favicon.ico").read_bytes()
        self.assertEqual(icon[:4], bytes([0, 0, 1, 0]))
        count = int.from_bytes(icon[4:6], "little")
        widths = {icon[6 + 16 * index] for index in range(count)}
        self.assertIn(48, widths)
        self.assertIn("<svg", (SITE / "favicon.svg").read_text(encoding="utf-8"))

        for page in published_pages():
            relative = page.relative_to(SITE).as_posix()
            if relative == "404.html":
                prefix = PUBLIC_ROOT
            else:
                prefix = "../" * relative.count("/")
            with self.subTest(page=relative):
                markup = page.read_text(encoding="utf-8")
                self.assertEqual(markup.count(icon_links(prefix)), 1)
                self.assertEqual(markup.count('rel="icon"'), 2)
                self.assertEqual(markup.count('rel="apple-touch-icon"'), 1)

    def test_the_traditional_chrome_is_not_typography_vocabulary(self) -> None:
        """全角色 is "every fighter"; the converter reads 全角 as "full-width".

        s2twp turned 返回全角色选择 into 返回全形色選擇 on the five converted
        pipeline pages -- visible in the breadcrumb and the reveal bar. No
        Simplified-only glyph is involved, so the glyph gate could not see it.
        """
        tree = SITE / LOCALES["hant"]["dir"]
        for page in sorted(tree.glob("*.html")):
            with self.subTest(page=page.name):
                self.assertNotIn("全形色", page.read_text(encoding="utf-8"))

    def test_every_character_page_carries_the_pad_switch(self) -> None:
        """Lit cells can be labelled with a pad's own buttons (2026-12).

        People search "king move list ps5" and "move list controller"; the
        pages drew 1-4 and nowhere said which button that is. Both page
        families print the same switch and the same legend line from
        `locales`, so a locale's 43 pages cannot disagree -- including the
        five Traditional ones that are converted rather than generated.
        """
        for code, meta in LOCALES.items():
            tree = SITE / meta["dir"] if meta["dir"] else SITE
            s = strings(code)
            pages = sorted(tree.glob("*_tk8_movelist.html"))
            self.assertEqual(len(pages), EXPECTED_CHARACTER_PAGES)
            for page in pages:
                with self.subTest(locale=code, page=page.name):
                    markup = page.read_text(encoding="utf-8")
                    self.assertEqual(markup.count(pad_switch(s)), 1)
                    self.assertEqual(markup.count(pad_legend(s)), 1)
                    # between the notation it relabels and the columns switch
                    order = [markup.index(f'id="{name}"') for name in ("ntgl", "pdgl", "clgl")]
                    self.assertEqual(order, sorted(order))
                    self.assertIn("body.pad-ps .tk-b i.on", markup)
                    self.assertIn("'tk-pad'", markup)

    def test_the_pad_mapping_is_the_same_everywhere_it_is_stated(self) -> None:
        """1 = □ / X, 2 = △ / Y, 3 = × / A, 4 = ○ / B: the default controls.

        The mapping is written down three times -- drawn by the stylesheet,
        spelled out in each legend, and listed on each hub -- and a page that
        told a reader to press the wrong button would be worse than one that
        said nothing.
        """
        shapes = ("□", "△", "×", "○")
        letters = ("X", "Y", "A", "B")
        css = (TOOLS / "pad_labels.css").read_text(encoding="utf-8")
        drawn = dict(re.findall(
            r'body\.pad-xb \.tk-b i\.on:nth-child\((\d)\)::after \{ content: "(\w)"; \}', css
        ))
        self.assertEqual(drawn, {str(n + 1): letter for n, letter in enumerate(letters)})
        # the four masks are, in order, a rect, a triangle path, a cross path
        # and a circle
        masks = re.findall(r"body\.pad-ps \.tk-b i:nth-child\((\d)\) \{\s*--pad-shape: url\(\"([^\"]+)\"\)", css)
        self.assertEqual([number for number, _ in masks], ["1", "2", "3", "4"])
        for (_, uri), element in zip(masks, ("rect", "path", "path", "circle")):
            self.assertIn(f"%3C{element} ", uri)
        self.assertIn("M8 2.4", masks[1][1])   # the triangle's apex
        self.assertIn("M3 3l10 10", masks[2][1])  # the cross's first stroke

        for code in LOCALES:
            legend = strings(code)["legendPad"]
            with self.subTest(locale=code):
                for number, (shape, letter) in enumerate(zip(shapes, letters), start=1):
                    self.assertIn(f"{number}={shape}", legend)
                    self.assertIn(f"{number}={letter}", legend)
        for code, meta in LOCALES.items():
            hub = (SITE / meta["dir"] / "index.html").read_text(encoding="utf-8")
            keys = re.findall(
                r'<i class="on">(\d)</i>(?:<i>\d</i>)*</span></span>[^<]*· (\S) / (\w)</div>', hub
            )
            with self.subTest(hub=code):
                self.assertEqual(
                    keys,
                    [(str(n + 1), shape, letter) for n, (shape, letter) in enumerate(zip(shapes, letters))],
                )

    def test_character_pages_have_seo_contract(self) -> None:
        for page in sorted(SITE.glob("*_tk8_movelist.html")):
            with self.subTest(page=page.name):
                html = page.read_text(encoding="utf-8")
                self.assertEqual(html.count("<h1"), 1)
                self.assertRegex(
                    html,
                    r"<title>铁拳8 .+（.+）出招表 \| TEKKEN 8 .+ Move List</title>",
                )
                self.assertIn('<meta name="description" content="', html)
                self.assertIn(
                    f'<link rel="canonical" href="{PUBLIC_ROOT}{page.name}">',
                    html,
                )
                self.assertIn(
                    f'<meta property="og:url" content="{PUBLIC_ROOT}{page.name}">',
                    html,
                )
                title = re.search(r"<title>(.*?)</title>", html).group(1)
                self.assertIn(
                    f'<meta property="og:title" content="{title}">', html
                )
                slug = page.name.removesuffix("_tk8_movelist.html")
                self.assertIn(
                    '<meta property="og:image" content='
                    f'"{PUBLIC_ROOT}avatars/{slug}.png">',
                    html,
                )
                self.assertIn('<script type="application/ld+json">', html)
                self.assertIn('"@type":"WebPage"', html)
                self.assertIn('"@type":"BreadcrumbList"', html)
                self.assertEqual(html.count('class="page-intro"'), 1)


if __name__ == "__main__":
    unittest.main()
