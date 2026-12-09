# -*- coding: utf-8 -*-
"""The site's one name, its icon, and the structured data that carries both.

Search results print two things beside every title: a site name and a favicon.
Until 2026-12 this site gave Google neither. No page linked an icon, and the
name was told four ways -- the Simplified hub said 铁拳8 全角色中文出招表, the
English hub `TEKKEN 8 Movelist`, the English character pages `TEKKEN 8
Movelist · Frame Data & Command List`, and each locale's pages pointed their
`WebSite` node at a different URL. Google's rule is one name per host, read
from the home page at the root of that host
(developers.google.com/search/docs/appearance/site-names); given four it used
none, fell back to the registrable domain, and every result read "GitHub".

So the name is a constant, not a locale string. A site name is an identity,
not copy: it does not translate, and the subdirectory hubs cannot have their
own.

    SITE_NAME             the name, everywhere: `WebSite.name`, `og:site_name`
    ALTERNATE_NAMES       what Google may use if it will not use the name --
                          ending in the hostname, which the documentation says
                          is "strongly considered" and is still better than
                          the name of the host we happen to be served from
    website_node()        the single node every page's structured data uses
    icon_links(prefix)    the favicon links, relative like every other asset
"""

from __future__ import annotations

import html
import json
import re

PUBLIC_ROOT = "https://tekken8movelist.github.io/"

SITE_NAME = "TEKKEN 8 Movelist"
# In order of preference. The two Chinese names are what the Chinese hubs call
# themselves in their titles; the hostname has to be lower case to be read as
# a hostname.
ALTERNATE_NAMES = (
    "铁拳8 全角色中文出招表",
    "鐵拳8 全角色中文出招表",
    "tekken8movelist.github.io",
)
WEBSITE_ID = PUBLIC_ROOT + "#website"

# Served from the publish root. `favicon.ico` carries 16/32/48 (Google asks for
# a multiple of 48), the SVG is what browsers that take one will prefer, and
# the 180px PNG is the iOS home-screen icon. tools/build_favicon.py draws them.
ICON_FILES = ("favicon.ico", "favicon.svg", "apple-touch-icon.png")
ICON_BLOCK = re.compile(
    r'<link rel="icon" href="[^"]*favicon\.ico" sizes="48x48">\n'
    r'<link rel="icon" href="[^"]*favicon\.svg" type="image/svg\+xml">\n'
    r'<link rel="apple-touch-icon" href="[^"]*apple-touch-icon\.png">\n'
)


def website_node(*, full: bool = False) -> dict:
    """The `WebSite` every page belongs to.

    `full` is for the hubs, where the node is the page's own subject and has
    to carry the alternates; a character page only needs to say which site it
    is part of, and says it with the same name and the same root URL.
    """
    node = {"@type": "WebSite", "@id": WEBSITE_ID, "name": SITE_NAME}
    if full:
        node["alternateName"] = list(ALTERNATE_NAMES)
    node["url"] = PUBLIC_ROOT
    return node


def icon_links(prefix: str = "") -> str:
    """The three icon links, each followed by a newline.

    `prefix` is the way up to the publish root (`""` or `"../"`), or the full
    public root on the 404 page, which is served at whatever path was asked
    for. Never a bare `/`: the publication gate rejects root-relative
    references, because they break a `file://` copy of the tree.
    """
    return (
        f'<link rel="icon" href="{prefix}favicon.ico" sizes="48x48">\n'
        f'<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml">\n'
        f'<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png">\n'
    )


def with_icon_links(markup: str, prefix: str = "") -> str:
    """Put the icon links in a page that was not built from a template.

    They go directly before the canonical link, which every indexable page
    has exactly once. Re-running replaces the block, so a page one directory
    down ends up with `../` links however it was derived.
    """
    markup = ICON_BLOCK.sub("", markup)
    anchor = '<link rel="canonical"'
    if markup.count(anchor) != 1:
        raise ValueError("expected exactly one canonical link to anchor the icons")
    return markup.replace(anchor, icon_links(prefix) + anchor, 1)


OG_SITE_NAME = re.compile(r'(?<=<meta property="og:site_name" content=")[^"]*(?=")')
LD_JSON = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def with_site_name(markup: str) -> str:
    """`og:site_name` and the `isPartOf` node of a hand-converted page."""
    markup, count = OG_SITE_NAME.subn(SITE_NAME, markup)
    if count != 1:
        raise ValueError(f"expected one og:site_name, found {count}")

    def rewrite(match: re.Match[str]) -> str:
        data = json.loads(match.group(2))
        if "isPartOf" in data:
            data["isPartOf"] = website_node()
        return match.group(1) + dump_structured(data) + match.group(3)

    markup, count = LD_JSON.subn(rewrite, markup)
    if count != 1:
        raise ValueError(f"expected one ld+json block, found {count}")
    return markup


def dump_structured(data: dict) -> str:
    """Compact, and safe inside a `<script>`: `<` never appears literally."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )


TITLE = re.compile(r"<title>(.*?)</title>", re.S)


def retarget_structured_data(
    markup: str, *, page_url: str, hub_url: str, language: str
) -> str:
    """Point a derived page's `WebPage` node at the page it is now on.

    The Traditional and English pipeline pages are made from the published
    Simplified page, and for months their structured data went on saying so:
    `url`, `inLanguage` and both breadcrumb items were the Simplified page's,
    on a page whose canonical said otherwise. `name` follows the `<title>`
    as it stands when this runs, so call it after the last title rewrite --
    the Traditional titles gain 招式表 late, and the node used to miss it.
    """
    titles = TITLE.findall(markup)
    if len(titles) != 1:
        raise ValueError(f"expected one <title>, found {len(titles)}")
    name = html.unescape(titles[0])

    def rewrite(match: re.Match[str]) -> str:
        data = json.loads(match.group(2))
        data["name"] = name
        data["url"] = page_url
        data["inLanguage"] = language
        crumbs = data["breadcrumb"]["itemListElement"]
        if len(crumbs) != 2:
            raise ValueError(f"expected a two-step breadcrumb, found {len(crumbs)}")
        crumbs[0]["item"] = hub_url
        crumbs[1]["item"] = page_url
        return match.group(1) + dump_structured(data) + match.group(3)

    markup, count = LD_JSON.subn(rewrite, markup)
    if count != 1:
        raise ValueError(f"expected one ld+json block, found {count}")
    return markup
