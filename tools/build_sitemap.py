# -*- coding: utf-8 -*-
"""Generate docs/sitemap.xml across every locale tree.

Only pages present on disk get URLs. The HTML and XML generators share the
language targets, with the sitemap restricted to the available translations.

Each URL also carries <lastmod>, the day its page last changed. Google and
Bing use lastmod to schedule recrawls only while it stays accurate, so it is
derived from content rather than from file times or the build date:
tools/source/sitemap_lastmod.json keeps a SHA-256 and a date per URL, and a
page's date moves to today only when its bytes change. Rebuilding an
unchanged site leaves every date where it was.

docs/sitemap.txt lists the same URLs in the same order, one per line, which
is Google's plain-text sitemap format. It exists because Search Console has
reported sitemap.xml as "Couldn't fetch", with no last-read date, ever since
its first submission in 2026-08, even though the file serves 200 and parses.
Other *.github.io sites report the same thing. The text file gives Google a
second, simpler file to read. It carries no lastmod or hreflang, so the XML
stays the complete one; both come from one URL list, so they cannot drift.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from locales import LOCALES, alternate_urls, public_url  # noqa: E402
from hub_tools import TOOLS as PRACTICE_TOOLS  # noqa: E402

SITE = TOOLS.parent / "docs"
SITEMAP = SITE / "sitemap.xml"
SITEMAP_TEXT = SITE / "sitemap.txt"
LASTMOD = TOOLS / "source" / "sitemap_lastmod.json"


def locale_dir(locale: str) -> Path:
    directory = LOCALES[locale]["dir"]
    return SITE / directory if directory else SITE


def built_pages() -> dict[str, list[str]]:
    """filename -> the locales it exists in, hub first, tools, then characters."""
    pages: dict[str, list[str]] = {}
    for name in ["index.html", *(tool.page for tool in PRACTICE_TOOLS)] + sorted(
        path.name for path in SITE.glob("*_tk8_movelist.html")
    ):
        present = [
            locale
            for locale in LOCALES
            if (locale_dir(locale) / name).is_file()
        ]
        if present:
            pages[name] = present
    return pages


def load_lastmod() -> dict[str, dict[str, str]]:
    if LASTMOD.is_file():
        return json.loads(LASTMOD.read_text(encoding="utf-8"))
    return {}


def refresh_lastmod(manifest: dict, today: str) -> tuple[dict, int]:
    """The manifest for what is on disk now; a page whose bytes changed gets today."""
    fresh: dict[str, dict[str, str]] = {}
    changed = 0
    for name, present in built_pages().items():
        for locale in present:
            url = public_url(locale, name)
            digest = hashlib.sha256((locale_dir(locale) / name).read_bytes()).hexdigest()
            known = manifest.get(url)
            if known and known["sha256"] == digest:
                fresh[url] = known
            else:
                fresh[url] = {"sha256": digest, "lastmod": today}
                changed += 1
    return fresh, changed


def render(manifest: dict[str, dict[str, str]]) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
        ' xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for name, present in built_pages().items():
        alternates = alternate_urls(name, present)
        for locale in present:
            url = public_url(locale, name)
            entry = [
                f"  <url><loc>{url}</loc>"
                f"<lastmod>{manifest[url]['lastmod']}</lastmod>"
            ]
            for language, target in alternates.items():
                entry.append(
                    f'<xhtml:link rel="alternate" '
                    f'hreflang="{language}" href="{target}"/>'
                )
            entry.append("</url>")
            lines.append("".join(entry))
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def render_text() -> str:
    """The plain-text sitemap: every <loc> of render(), in order, one per line."""
    return "".join(
        public_url(locale, name) + "\n"
        for name, present in built_pages().items()
        for locale in present
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="fail if either sitemap or the lastmod dates are out of date")
    args = parser.parse_args(argv)

    manifest, changed = refresh_lastmod(load_lastmod(), date.today().isoformat())
    content = render(manifest)
    text = render_text()
    total = content.count("<loc>")
    if args.check:
        stale = [
            path.name
            for path, wanted in ((SITEMAP, content), (SITEMAP_TEXT, text))
            if not path.is_file() or path.read_text(encoding="utf-8") != wanted
        ]
        if changed or stale:
            print(f"STALE {', '.join(stale) or 'sitemap.xml'} "
                  f"({changed} pages changed since their lastmod)")
            return 1
        print(f"ok    docs/sitemap.xml + sitemap.txt ({total} URLs)")
        return 0

    LASTMOD.write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    SITEMAP.write_text(content, encoding="utf-8", newline="\n")
    SITEMAP_TEXT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote docs/sitemap.xml + sitemap.txt ({total} URLs, {changed} new lastmod dates)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
