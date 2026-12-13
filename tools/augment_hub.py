# -*- coding: utf-8 -*-
"""One-way edits to the authored Simplified hub, made idempotent.

`docs/index.html` is hand-maintained. This refreshes the pieces every
locale build needs and that nobody should have to keep in
sync by hand:

  1. the language control, beside the notation one
  2. Traditional spellings in each card's `data-q`, so 風間仁 finds Jin on all
     three hubs (the search index is shared verbatim across locales)
  3. the site's identity: the favicon links, `og:site_name`, and the `WebSite`
     node Google reads the site name from (tools/site_identity.py). This is
     the page at the root of the host, so it is the one that counts.
  4. portrait descriptions and accessible link names from the visible plates
  5. the localized practice tools, independent of the fighter grid

Safe to re-run: every edit detects its own output and no-ops.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from hub_fonts import apply_hub_fonts  # noqa: E402
from hub_tools import with_tools  # noqa: E402
from hub_i18n import (  # noqa: E402
    HUB, LANGUAGE_GROUP, label_portraits, locale_control, with_alternates,
)
from site_identity import (  # noqa: E402
    LD_JSON,
    OG_SITE_NAME,
    SITE_NAME,
    dump_structured,
    website_node,
    with_icon_links,
)
from zh_hant import convert  # noqa: E402

CARD = re.compile(
    r'(<a class="card"[^>]*?data-q=")(?P<q>[^"]*)("[^>]*>)(?P<body>.*?)</a>',
    re.S,
)
CARD_NAME = re.compile(r'<span class="cnm"><b>(?P<zh>[^<]*)</b>')
NOTATION_GROUP = re.compile(
    r'(<div class="grp">\s*<span class="lbl">记法</span>.*?</div>)', re.S
)


def add_traditional_search_terms(markup: str) -> tuple[str, int]:
    added = 0

    def rewrite(match: re.Match[str]) -> str:
        nonlocal added
        body = match.group("body")
        name = CARD_NAME.search(body)
        if not name:
            return match.group(0)
        traditional = convert(name.group("zh"))
        terms = match.group("q")
        if traditional == name.group("zh") or traditional in terms.split():
            return match.group(0)
        added += 1
        return (
            match.group(1)
            + f"{terms} {traditional}"
            + match.group(3)
            + body
            + "</a>"
        )

    return CARD.sub(rewrite, markup), added


def add_language_control(markup: str) -> tuple[str, bool]:
    if 'class="seg lseg"' in markup:
        updated, count = LANGUAGE_GROUP.subn(locale_control("hans"), markup)
        if count != 1:
            raise SystemExit(f"hub: expected one language control, found {count}")
        return updated, updated != markup
    match = NOTATION_GROUP.search(markup)
    if not match:
        raise SystemExit("notation control group not found in the hub")
    return (
        markup[: match.end()]
        + "\n    "
        + locale_control("hans")
        + markup[match.end() :],
        True,
    )


def add_site_identity(markup: str) -> str:
    """The hub's structured data is the `WebSite` node and nothing else.

    This page sits at the root of the host, so it is where Google reads the
    site name from, and the only one that lists the alternates. `build_hub.py`
    gives the two subdirectory hubs the same node without them.
    """
    markup, count = OG_SITE_NAME.subn(SITE_NAME, markup)
    if count != 1:
        raise SystemExit(f"hub: expected one og:site_name, found {count}")
    node = {"@context": "https://schema.org", **website_node(full=True)}
    markup, count = LD_JSON.subn(
        lambda m: m.group(1) + dump_structured(node) + m.group(3), markup
    )
    if count != 1:
        raise SystemExit(f"hub: expected one ld+json block, found {count}")
    return with_icon_links(markup)


def main() -> int:
    markup = HUB.read_text(encoding="utf-8")
    markup, added = add_traditional_search_terms(markup)
    markup = label_portraits(markup, "hans")
    markup, control = add_language_control(markup)
    # the hreflang cluster needs its return links here too
    markup = with_alternates(markup, "hans")
    markup = add_site_identity(markup)
    markup = with_tools(markup, "hans")
    # web fonts subset to this page's own text (tools/hub_fonts.py)
    markup = apply_hub_fonts(markup)
    HUB.write_text(markup, encoding="utf-8", newline="\n")
    print(f"data-q: {added} card(s) gained a Traditional spelling")
    print(f"language control: {'updated' if control else 'unchanged'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
