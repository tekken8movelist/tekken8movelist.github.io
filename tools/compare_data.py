"""Read the practice tools' inputs and deep links from the final attack tables.

Both generators render these cells after localization and frame resolution.
The rendered command distinguishes held inputs and variants that would be
lost by grouping source records by ID or by taking the first hit of a string.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from collections.abc import Iterator
from html import unescape
from pathlib import Path

from locales import LOCALES


SITE = Path(__file__).resolve().parent.parent / "docs"
SUFFIX = "_tk8_movelist.html"
DASH = "—"
ATTACKS = re.compile(r'<section\b[^>]*\sid="attacks"[^>]*>(.*?)</section>', re.S)
ROW = re.compile(r"<tr\b[^>]*>(?:(?!<tr\b).)*?</tr>", re.S)
COMMAND = re.compile(r'<span class="cmd-txt">([^<]+)</span>')
COMMAND_CELL = re.compile(r'<td class="cmd\b[^"]*"[^>]*>(.*?)</td>', re.S)
RECORD = re.compile(r'\sdata-record-id="([^"]+)"')
SIMPLE = re.compile(r'(?:(?P<direction>[ud](?:/?[fb])?|[fb])\+?)?(?P<button>[1-4])')
ANCHOR = re.compile(
    r'(?<=<tr) id="(?:attack-(?:[ud][fb]?|[fb])?[1-4]|string-[a-f0-9]{12})(?:-\d+)?"'
)
CELL = re.compile(r'<td class="(name|fr|blk|ohit|dmg|rng)\b[^"]*"([^>]*)>(.*?)</td>', re.S)
TITLE = re.compile(r'\stitle="([^"]*)"')
BADGE = re.compile(r'<(?:span class="tag(?: [^"]*)?"|i class="adl")>[^<]*</(?:span|i)>')
COUNTER_HIT = re.compile(r'<span class="adch"([^>]*)><b>CH</b>(.*?)</span>\s*$', re.S)
FIELDS = {"name": "name", "fr": "start", "blk": "block", "ohit": "hit",
          "dmg": "damage", "rng": "level"}


def command_text(row: str) -> str:
    """Long strings may be plain text instead of a paired diagram and label."""
    command = COMMAND.search(row)
    if command:
        return unescape(command[1]).strip()
    cell = COMMAND_CELL.search(row)
    if not cell or "<" in cell[1] or not cell[1].strip():
        raise ValueError("missing or unrecognized attack command")
    return unescape(cell[1]).strip()


def _string_anchor(row: str, command: str) -> str:
    # The five legacy sheets have no record IDs. Their diagrams share the same
    # direction, hold and pressed-button markup even when state labels differ.
    record = RECORD.search(row)
    if record:
        identity = record[1]
    else:
        diagram = COMMAND_CELL.search(row)[1].partition('<span class="cmd-txt">')[0]
        identity = re.sub(r"(?<=>)[^<]+(?=<)", "", diagram) or command
    return "string-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]


def attack_rows(markup: str) -> Iterator[tuple[re.Match[str], str | None, str]]:
    """Yield each attack, its optional single-button key and its shared fragment."""
    section = ATTACKS.search(markup)
    if not section:
        return
    counts: Counter[str] = Counter()
    for row in ROW.finditer(markup, *section.span(1)):
        if '<td class="name">' not in row[0]:
            continue
        command = command_text(row[0])
        # Panda uses d3. Uppercase directions are holds, not taps.
        match = SIMPLE.fullmatch(command)
        if match:
            direction = (match["direction"] or "").replace("/", "")
            button = match["button"]
            key = f"{direction}+{button}" if direction else button
            anchor = f"attack-{direction}{button}"
        else:
            key = None
            anchor = _string_anchor(row[0], command)
        counts[anchor] += 1
        suffix = f"-{counts[anchor]}" if counts[anchor] > 1 else ""
        yield row, key, anchor + suffix


def _value(attrs: str, body: str) -> str:
    # Only the cell's own title expands a shortened value. A nested title
    # may explain the provenance of a move name or a hit-level modifier.
    title = TITLE.search(attrs)
    text = title[1] if title else re.sub(r"<[^>]*>", "", BADGE.sub("", body))
    return unescape(text).strip() or DASH


def read_attack(row: str) -> dict[str, str]:
    """Keep normal hit separate from the optional counter-hit line."""
    record = {"ch": DASH}
    for field, attrs, body in CELL.findall(row):
        if field == "ohit":
            extra = COUNTER_HIT.search(body)
            if extra:
                record["ch"] = _value(extra[1], extra[2])
                body = body[:extra.start()]
        key = FIELDS[field]
        if key in record:
            raise ValueError(f"duplicate attack cell: {field}")
        record[key] = _value(attrs, body)
    missing = set(FIELDS.values()) - record.keys()
    if missing:
        raise ValueError(f"missing attack cells: {sorted(missing)}")
    return record


def load_data(locale: str, site: Path = SITE) -> dict[str, dict[str, list[dict[str, str]]]]:
    """Group by fighter and exact input. Repeated commands are separate rows."""
    tree = site / LOCALES[locale]["dir"]
    fighters = {}
    for path in sorted(tree.glob(f"*{SUFFIX}")):
        entries = {}
        for row, key, anchor in attack_rows(path.read_text(encoding="utf-8")):
            if key is None:
                continue
            record = read_attack(row[0])
            record["anchor"] = anchor
            entries.setdefault(key, []).append(record)
        if not entries:
            raise ValueError(f"{path}: no simple inputs in the attack table")
        fighters[path.name.removesuffix(SUFFIX)] = entries
    if not fighters:
        raise ValueError(f"{tree}: no fighter pages found")
    return fighters


def strip_anchors(markup: str) -> str:
    """Drop generated row IDs before repatching or translating a legacy page."""
    return ANCHOR.sub("", markup)


def add_anchors(markup: str) -> str:
    """Insert target IDs without reserializing the table or its commands."""
    parts = []
    cursor = 0
    for row, _, anchor in attack_rows(markup):
        current = re.search(r'\sid="([^"]*)"', row[0].partition(">")[0])
        if current:
            if current[1] != anchor:
                raise ValueError(f"{anchor}: row already has id {current[1]}")
            continue
        position = row.start() + len("<tr")
        parts.extend((markup[cursor:position], f' id="{anchor}"'))
        cursor = position
    if not parts:
        return markup
    parts.append(markup[cursor:])
    return "".join(parts)
