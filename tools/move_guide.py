"""Links into a fighter's sheet and a small, always-visible frame reference.

The two page families do not share a source format. They do share the final
move cells, after startup resolution, localization and Wavu footnote cleanup.
Read those cells so the comparison never supplies data missing from the sheet.
"""

from __future__ import annotations

import re
from html import escape, unescape

from compare_data import ATTACKS, COMMAND, ROW, add_anchors, read_attack, strip_anchors
from hub_tools import TOOLS
from locales import strings
from site_analytics import with_tool_usage


NAV = re.compile(r'<nav class="move-jumps".*?</nav>\n', re.S)
REFERENCE = re.compile(r'<section id="frame-data".*?</section>\n', re.S)
FIGHTER = re.compile(r'<link rel="canonical" href="[^"]+/([a-z0-9_]+)_tk8_movelist\.html">')
SWITCH_TOOL = next(tool for tool in TOOLS if tool.key == "switch")
STRING_TOOL = next(tool for tool in TOOLS if tool.key == "strings")
SAMPLE_INPUTS = ("1", "df+1", "df+2", "d+4", "uf+4", "b+1", "f+4", "df+4",
                 "db+4", "b+4", "d+2", "d+1", "f+2", "f+3", "4", "3")


def strip_guide(markup: str) -> str:
    """Discard generated copy before repatching or translating a legacy page."""
    return strip_anchors(NAV.sub("", REFERENCE.sub("", markup)))


def switch_link(locale: str, slug: str, entry: str) -> str:
    """The source fighter is available even without the optional search script."""
    command = '<span class="switch-command"></span>' if entry == "finder" else ""
    return (
        f'<a class="switch-entry" href="{SWITCH_TOOL.page}#from={slug}" '
        f'data-tool="{SWITCH_TOOL.key}" data-entry="{entry}">'
        '<svg width="16" height="16" viewBox="0 0 20 20" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true" focusable="false">'
        '<path d="M2 8l2-2h13m-4-4 4 4-4 4M18 12l-2 2H3m4 4-4-4 4-4"/></svg>'
        f'{escape(SWITCH_TOOL.copy[locale][0])}{command}</a>'
    )


def string_link(locale: str, slug: str) -> str:
    return (
        f'<a class="switch-entry string-entry" href="{STRING_TOOL.page}#fighter={slug}" '
        f'data-tool="{STRING_TOOL.key}" data-entry="fighter">'
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'{STRING_TOOL.icon}</svg>{escape(STRING_TOOL.copy[locale][0])}</a>'
    )


def legacy_targets(markup: str) -> str:
    """Keep anchors on actual headings even when Heat shares a stance table."""
    for target, heading in (
        ("throws", "投技"), ("attacks", "打击技"), ("stances", ""),
    ):
        section = '<section class="keep"' if target == "stances" else "<section"
        pattern = re.escape(section) + rf'(?: id="{target}")?>(?=\s*<h2>{heading})'
        if target == "stances":
            pattern = re.escape(section) + r'(?: id="stances")?>'
        markup, n = re.subn(pattern, f'{section} id="{target}">', markup, count=1)
        if not n:
            raise ValueError(f"missing legacy section: {target}")
    for target, heading in (
        ("heat", "热能"), ("ten-strings", "十连"), ("combos", "连招"),
        ("punishers", "确(?:定反击|反)"),
    ):
        pattern = rf'<h2(?: id="{target}")?((?: style="[^"]+")?>)(?={heading})'
        markup, n = re.subn(pattern, rf'<h2 id="{target}"\1', markup, count=1)
        if not n:
            raise ValueError(f"missing legacy heading: {target}")
    return markup


def sample_rows(attacks: str) -> list[tuple[str, ...]]:
    """Compare the same simple inputs where possible. Never guess a variant."""
    entries = {}
    for row in ROW.finditer(attacks):
        command = COMMAND.search(row[0])
        if not command:
            continue
        key = command[1].replace("/", "")
        if key not in SAMPLE_INPUTS:
            continue
        if key in entries:
            entries[key] = None  # ambiguous without its context
            continue
        cells = read_attack(row[0])
        values = [cells[field] for field in ("name", "start", "block", "hit")]
        if all(value and value != "—" and "…" not in value for value in values):
            entries[key] = (command[1], *values)
    return [entries[key] for key in SAMPLE_INPUTS if entries.get(key)][:5]


def frame_value(value: str) -> str:
    # Keep each sign, number and suffix together, even in a narrow phone cell.
    return "<wbr>".join(
        f"<span>{escape(part)}</span>" for part in re.split(r"(?<=[~/ ])", value) if part
    )


def frame_reference(attacks: str, display: str, s: dict, slug: str) -> str:
    samples = sample_rows(attacks)
    if not samples:
        raise ValueError(f"{display}: no complete attack examples")
    rows = "".join(
        f'<tr><td><code>{escape(cmd)}</code> {escape(name)}</td>'
        f'<td>{frame_value(start)}</td><td>{frame_value(block)}</td><td>{frame_value(hit)}</td></tr>'
        for cmd, name, start, block, hit in samples
    )
    heading = escape(s["frameHeading"].format(display=display))
    search = escape(s["frameSearch"], quote=True)
    return (
        '<section id="frame-data" aria-labelledby="frame-heading">'
        f'<h2 id="frame-heading">{heading}</h2>'
        '<div class="frame-tools">'
        f'<input hidden type="search" aria-label="{search}" placeholder="{search}" '
        'autocomplete="off" spellcheck="false" autocapitalize="off" aria-controls="frame-results">'
        f'<span role="status" data-matches="{s["frameMatches"]}">{s["frameSample"]}</span>'
        f'<a hidden href="#attacks">{s["frameAll"]} ↑</a>'
        f'{switch_link(s["locale"], slug, "finder")}</div>'
        '<table aria-labelledby="frame-heading"><thead><tr>'
        f'<th scope="col">{s["thMove"]}</th><th scope="col">{s["frameStartup"]}</th>'
        f'<th scope="col">{s["thBlock"]}</th><th scope="col">{s["thOnHit"]}</th>'
        f'</tr></thead><tbody id="frame-results">{rows}</tbody></table>'
        f'<p>{s["frameNote"]}</p></section>\n'
    )


def with_guide(markup: str, locale: str) -> str:
    """Render after translation, so command and move names match the table."""
    s = strings(locale)
    targets = (
        ("throws", "secThrows"), ("attacks", "secAttacks"),
        ("stances", "bioStances"), ("heat", "jumpHeat"),
        ("ten-strings", "secTen"), ("frame-data", "frameData"),
        ("combos", "secCombos"), ("punishers", "jumpPunish"),
    )
    name = re.search(r"<h1>([^<]+)", markup)
    attacks = ATTACKS.search(markup)
    fighter = FIGHTER.search(markup)
    if not name or not attacks or not fighter or markup.count('<section class="tipsPage"') != 1:
        raise ValueError("missing fighter or section boundary")
    reference = frame_reference(attacks[1], unescape(name[1]).strip(), s, fighter[1])
    markup = markup.replace('<section class="tipsPage"', reference + '<section class="tipsPage"', 1)
    links = "".join(
        f'<a href="#{target}">{escape(s[label].capitalize() if label == "bioStances" else s[label])}</a>'
        for target, label in targets if f' id="{target}"' in markup
    )
    links += switch_link(locale, fighter[1], "fighter") + string_link(locale, fighter[1])
    nav = f'<nav class="move-jumps" aria-label="{s["sectionNav"]}">{links}</nav>\n'
    return with_tool_usage(add_anchors(markup.replace("</header>\n", "</header>\n" + nav, 1)), locale)
