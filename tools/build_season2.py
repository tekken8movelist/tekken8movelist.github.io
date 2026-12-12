# -*- coding: utf-8 -*-
"""Build the generated Tekken 8 Chinese movelist pages.

The checked-in JSON snapshots are the reproducible source layer. This builder
does not access the network and writes byte-stable, self-contained HTML files.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import OrderedDict, defaultdict
from functools import lru_cache
from html import escape
from pathlib import Path


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SITE = ROOT / "docs"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from accent_contrast import band_color  # noqa: E402
from css_inline import strip_css_comments  # noqa: E402
from frame_advantage import (  # noqa: E402
    advantage_class,
    advantage_markup,
    advantage_text,
    column_switch,
    render_advantage_cells,
)
from locales import (  # noqa: E402
    DEFAULT_LOCALE,
    LOCALES,
    alternate_links,
    asset_href,
    notation,
    page_href,
    table_columns,
    public_url,
    strings,
)
from official_profile_zh import localized_profile  # noqa: E402
from pad_labels import pad_legend, pad_switch  # noqa: E402
from move_name_en import english_name  # noqa: E402
from move_guide import with_guide  # noqa: E402
from zh_hant import convert, convert_translation  # noqa: E402
from pipeline import first_step, parse_cmd  # noqa: E402
from roster import render_roster  # noqa: E402
from season2_config import (  # noqa: E402
    CHARACTERS,
    COMBO_SECTION_NAMES,
    COMMON_COMMAND_ALIASES,
    COMMON_PREFIXES,
    GLUED_COMBO_ANNOTATION,
    KNOWN_AGGREGATE_DAMAGE,
    KNOWN_BIG_DAMAGE,
    LATIN,
    PLACEHOLDER_COMBO,
    TARGET_TITLES,
)
from site_analytics import (  # noqa: E402
    CLOUDFLARE_WEB_ANALYTICS_TOKEN,
    inject_cloudflare_web_analytics,
)
from site_identity import SITE_NAME, icon_links, website_node  # noqa: E402


# The command column's state-capsule vocabulary, per locale. Cached because
# every rendered command asks for it and the Traditional column is built by
# running the Simplified one through the converter.
@lru_cache(maxsize=None)
def notation_for(locale: str) -> dict:
    return notation(locale, COMMON_PREFIXES, COMMON_COMMAND_ALIASES)


NOTATION_DEFAULT = notation_for(DEFAULT_LOCALE)


# comments stripped as they are inlined: tools/css_inline.py
PAGE_CSS = strip_css_comments("".join(
    (TOOLS / name).read_text(encoding="utf-8")
    for name in (
        # first, so the shrink tiers, English line-height and phone overrides
        # that season2_page.css layers on top keep winning
        "table_text.css",
        "season2_page.css",
        "header_card.css",
        "legend_card.css",
        "frame_columns.css",
        "pad_labels.css",
        "back_nav.css",
    )
))
PAGE_SCRIPT = (
    "\n"
    + (TOOLS / "season2_page.js").read_text(encoding="utf-8")
    + (TOOLS / "frame_columns.js").read_text(encoding="utf-8")
    + (TOOLS / "pad_labels.js").read_text(encoding="utf-8")
    + (TOOLS / "back_nav.js").read_text(encoding="utf-8")
)


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def write_if_changed(path: Path, content: str) -> None:
    try:
        if path.read_text(encoding="utf-8") == content:
            return
    except (OSError, UnicodeError):
        pass
    path.write_text(content, encoding="utf-8", newline="\n")


def first_impact(value: str) -> str | None:
    tokens = [token for token in re.split(r"[ ,]+", value or "") if token]
    if not tokens:
        return None
    impact = tokens[0].lstrip(".")
    return f"i{impact}" if impact[:1].isdigit() else impact


class StartupResolver:
    def __init__(self, moves: list[dict]):
        self.exact = defaultdict(list)
        self.folded = defaultdict(list)
        for move in moves:
            command = move["command"]
            startup = move.get("startup", "").strip()
            self.exact[command].append(startup)
            self.folded[command.casefold()].append(startup)

    def resolve(self, command: str, own_startup: str = "") -> str:
        own_startup = own_startup.strip()
        if own_startup.startswith("i"):
            return first_impact(own_startup) or "—"
        candidates = [first_step(command), command]
        seen = set()
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            values = self.exact.get(candidate)
            if values is None:
                values = self.folded.get(candidate.casefold(), [])
            for value in values:
                impact = first_impact(value)
                if impact:
                    return impact
        return "—"


def validate_translation(source: dict, translation: dict) -> None:
    move_ids = {move["id"] for move in source["moves"]}
    translated_ids = set(translation.get("move_names", {}))
    if move_ids != translated_ids:
        missing = sorted(move_ids - translated_ids)
        extra = sorted(translated_ids - move_ids)
        raise ValueError(f"translation ID mismatch: missing={missing}, extra={extra}")
    sections = {move["section"] for move in source["moves"]}
    translated_sections = set(translation.get("section_names", {}))
    if sections != translated_sections:
        missing = sorted(sections - translated_sections)
        extra = sorted(translated_sections - sections)
        raise ValueError(f"section mismatch: missing={missing}, extra={extra}")
    bad_names = {
        move_id: name
        for move_id, name in translation["move_names"].items()
        if not name.strip() or LATIN.search(name)
    }
    if bad_names:
        raise ValueError(f"non-Chinese move names: {bad_names}")


def validate_metadata(key: str, config: dict, documents: list[dict]) -> None:
    for document in documents:
        if document.get("character_key") != key:
            raise ValueError(
                f"character key mismatch: expected={key}, "
                f"actual={document.get('character_key')}"
            )
        if document.get("display_name_zh") != config["display"]:
            raise ValueError(
                f"display name mismatch for {key}: "
                f"expected={config['display']}, "
                f"actual={document.get('display_name_zh')}"
            )
        canonical = document.get("canonical_name")
        if canonical is not None and canonical != config["canonical"]:
            raise ValueError(
                f"canonical name mismatch for {key}: "
                f"expected={config['canonical']}, actual={canonical}"
            )


def validate_combo_annotations(combos: dict) -> None:
    for group in combos.get("sections", []):
        for entry in group.get("entries", []):
            for field in ("starter", "route"):
                value = entry.get(field, "")
                if GLUED_COMBO_ANNOTATION.search(value):
                    raise ValueError(
                        f"glued combo annotation in {field}: {value}"
                    )


def validate_damage_fields(key: str, source: dict) -> None:
    mismatches = set()
    big_allowed = KNOWN_BIG_DAMAGE.get(key, {})
    for record_id, move in record_ids(source["moves"]):
        damage_value = move.get("damage", "")
        if re.search(r"\d{3,}", damage_value):
            if big_allowed.get(move["id"]) != damage_value:
                raise ValueError(
                    f"joined damage token for {record_id}: {damage_value}"
                )
        targets = [
            part.strip()
            for part in move.get("target", "").split(",")
            if part.strip()
        ]
        damage = [
            part.strip()
            for part in damage_value.lstrip(",").split(",")
            if part.strip()
        ]
        if targets and damage and len(targets) != len(damage):
            mismatches.add(record_id)
    expected = KNOWN_AGGREGATE_DAMAGE[key]
    if mismatches != expected:
        raise ValueError(
            f"target/damage mismatch for {key}: "
            f"expected={sorted(expected)}, actual={sorted(mismatches)}"
        )


def state_label(value: str, nt: dict | None = None) -> str:
    """A stance name as it reads inside a capsule.

    Chinese stance names want a trailing 中 / 时 unless they already end
    in one; English capsules carry Wavu's own code and want nothing
    appended, which is what an empty stateSuffix expresses.
    """
    suffix = (nt or NOTATION_DEFAULT)["stateSuffix"]
    # both scripts: a Traditional 時 / 後 / 姿勢 ends a state name just as its
    # Simplified form does, and missing that appends a second 中 to every
    # converted capsule (對手倒地時中)
    if not suffix or value.endswith(("中", "时", "時", "后", "後", "姿势", "姿勢")):
        return value
    return value + suffix


def strip_state_prefixes(
    command: str, stance_names: dict[str, str], nt: dict | None = None
) -> tuple[str, list[str], list[tuple[str, str]]]:
    nt = nt or NOTATION_DEFAULT
    remaining = command.replace("\u200b", "")
    labels = []
    prefixes = OrderedDict(nt["prefixes"])
    for code, name in stance_names.items():
        token = code if code.endswith(".") else code + "."
        prefixes[token] = state_label(name, nt)
    ordered = sorted(prefixes.items(), key=lambda item: len(item[0]), reverse=True)
    while remaining:
        for token, label in ordered:
            if remaining.startswith(token):
                labels.append(label)
                remaining = remaining[len(token) :]
                break
        else:
            break

    return remaining, labels, ordered


def text_command(
    command: str, stance_names: dict[str, str], nt: dict | None = None
) -> str:
    remaining, labels, ordered = strip_state_prefixes(command, stance_names, nt)
    for token, label in ordered:
        remaining = remaining.replace("," + token, "," + label + " ")
    return " ".join(labels + [remaining])


def expand_command(
    command: str, stance_names: dict[str, str], nt: dict | None = None
) -> tuple[str, list[str]]:
    nt = nt or NOTATION_DEFAULT
    # wavu case quirks: "(back_to_wall)b,b,ub" / lowercase stance codes
    command = re.sub(r"^\(back_to_wall\)\.?", "(Back_to_wall).", command, flags=re.I)
    for code in sorted(stance_names, key=len, reverse=True):
        if code.isupper() and len(code) >= 2 and "(" not in code:
            command = re.sub(
                rf"(?<![A-Za-z]){code}(?=[.~,:]|$)", code, command, flags=re.I
            )
    command = nt["aliases"].get(command.casefold(), command)
    remaining, labels, ordered = strip_state_prefixes(command, stance_names, nt)

    for token, label in ordered:
        # the space matters only in English: a Chinese label ends at the script
        # boundary, `DVK` runs straight into the F of `DVK.F`. Tokenizers skip
        # whitespace, so the Chinese pages render the same either way.
        remaining = remaining.replace("," + token, "," + label + " ")
        remaining = remaining.replace(":" + token, ":" + label + " ")

    parry_label = state_label(stance_names.get("P", nt["parryDefault"]), nt)
    remaining = re.sub(r"(?:(?<=,)|^)P(?=,|$|_\()", parry_label, remaining)
    # parry follow-up prefixes: "P.2" / "P:b+2" / "b+1+3,P.4" / "ub+1.P.4"
    remaining = re.sub(
        r"(?:(?<=^)|(?<=,)|(?<=\.))P[.:]\s*", parry_label + " ", remaining
    )
    # hit-level variants: "_(High)" / "_(Low)" trailing the command
    remaining = re.sub(r"_\(High\)$", nt["levelHigh"], remaining, flags=re.I)
    remaining = re.sub(r"_\(Low\)$", nt["levelLow"], remaining, flags=re.I)
    # wavu notation quirks: lowercase ss / BT+n / mid-string lowercase
    # neutral / charge-level "*(n)"
    remaining = re.sub(r"^ss(?=[1-4])", "SS+", remaining)
    remaining = re.sub(
        r"^BT\+?(?=[1-4])",
        state_label(stance_names.get("BT", nt["btDefault"]), nt) + " ",
        remaining,
    )
    # lowercase cd at start: stance "CD+1" (jin) or crouch dash otherwise
    if "CD" in stance_names:
        remaining = re.sub(r"^cd(?=[.+])", "CD", remaining)
    remaining = re.sub(
        r"^CD\+(?=[1-4])",
        state_label(stance_names.get("CD", nt["cdDefault"]), nt) + " ",
        remaining,
    )
    remaining = re.sub(r"(?<=,)n(?=[+,]|$)", "N", remaining)
    remaining = re.sub(r"(?<=[~,])n$", "N", remaining)
    remaining = re.sub(r"\*\((\d+)\)", lambda m: nt["chargeTemplate"].format(level=m.group(1)),
        remaining,
    )

    remaining = re.sub(r"^ws\+?(?=[1-4+,]|$)", "WS+", remaining, flags=re.I)
    remaining = re.sub(
        r"^wr\+?(?![A-Za-z])",
        state_label(stance_names.get("wr", nt["wrDefault"]), nt),
        remaining,
        flags=re.I,
    )
    remaining = re.sub(r"(?<=,)n(?=,)", "N", remaining)
    remaining = re.sub(r"^n(?=,)", "N", remaining)
    for motion, sequence in (
        ("hcf", "b,d/b,d,d/f,f"),
        ("hcb", "f,d/f,d,d/b,b"),
        ("qcb", "d,d/b,b"),
    ):
        remaining = re.sub(rf"\b{motion}\b", sequence, remaining, flags=re.I)
    # mid-string stance transitions: "f+4~RFS.3" / "df+2~DCK~db" / ">LFS.4"
    mid = [
        (code if code.endswith(".") else code + ".", state_label(name, nt))
        for code, name in stance_names.items()
    ]
    mid += list(nt["prefixes"].items())
    for token, label in sorted(mid, key=lambda item: len(item[0]), reverse=True):
        remaining = re.sub(
            rf"(?<=[~,>]){re.escape(token)}", label + " ", remaining
        )
        code = token[:-1]
        if len(code) >= 3 and code.isalnum() and code.isupper():
            # bare stance code mid-string: "~DCK~db" / ",ORB1:2"
            remaining = re.sub(
                rf"(?<=[~,>]){re.escape(code)}(?=[~,>]|$)",
                label + " ",
                remaining,
            )
            remaining = re.sub(
                rf"(?:^|(?<=[~,>])){re.escape(code)}(?=[1-4])",
                label + " ",
                remaining,
            )
    # unmapped CD is crouch dash (kazuya / devil_jin combos): "CD.3" / "CD~WS3"
    if "CD" not in stance_names:
        remaining = re.sub(r"(?:^|(?<=[~,>\s]))CD[.:]?(?=\s*[1-4])", "qcf+", remaining)
        remaining = re.sub(r"(?:^|(?<=[~,>\s]))CD(?=~)", "qcf+", remaining)
        remaining = re.sub(r"(?:^|(?<=[~,>\s]))cd[.+]?(?=[1-4])", "qcf+", remaining)
    # "bf+2" / "bb" are b,f / b,b runs; SSR/SSL are sidestep capsules;
    # "u,f,n4" style lowercase neutral before a button
    remaining = re.sub(r"^bf(?=[+1-4])", "b,f", remaining)
    remaining = re.sub(r"^bb$", "b,b", remaining)
    remaining = re.sub(r"(?<![A-Za-z])SSR\.?(?=[1-4,~>\s]|$)", nt["sidestepRight"], remaining, flags=re.I)
    remaining = re.sub(r"(?<![A-Za-z])SSL\.?(?=[1-4,~>\s]|$)", nt["sidestepLeft"], remaining, flags=re.I)
    remaining = re.sub(r"(?<=,)n(?=[1-4])", "N", remaining)
    # lone stance code with nothing else ("SNK" / "BOK.n" leftover "n")
    lone = {code: state_label(name, nt) for code, name in stance_names.items()}
    if remaining in lone:
        remaining = lone[remaining]
    remaining = re.sub(r"(?<![A-Za-z])n$", "N", remaining)
    remaining = re.sub(
        r"(?<![A-Za-z])([dDuU])([fFbB])(?=[+,0-9#:]|$)",
        lambda match: match.group(1) + "/" + match.group(2),
        remaining,
    )
    return " ".join(labels + [remaining]), labels


CAPSULE_RE = re.compile(r'<span class="tk-state">(.*?)</span>')
CJK_CHAR = re.compile(r"[一-鿿]")


def capsule_weight(graphical: str) -> float:
    """How much of a cell's width the state capsules take, in grid units.

    The 2.0 the tier thresholds were calibrated against is a Chinese capsule --
    two or three full-width characters, near enough the same every time. Latin
    capsules are not: `BT` is narrower than a button grid and `Opponent
    wall-stunned` is four of them. So Chinese keeps the constant it was tuned
    with and Latin gets measured, at the same 3-half-widths-per-grid rate the
    constant implies.
    """
    total = 0.0
    for label in CAPSULE_RE.findall(graphical):
        if CJK_CHAR.search(label):
            total += 2.0
        else:
            total += max(1.0, len(label) / 3)
    return total


def render_graphical_command(
    command: str,
    css_class: str,
    stance_names: dict[str, str],
    cap: int | None = 6,
    cram_at: int = 5,
    weight_at: float = 4.8,
    cram2_at: float = 5.8,
    nt: dict | None = None,
) -> str | None:
    if not command:
        return None
    if re.search(r"[<>&]", command):
        return None
    nt = nt or NOTATION_DEFAULT
    expanded, labels = expand_command(command, stance_names, nt)
    states = list(
        dict.fromkeys(
            list(nt["states"])
            + [state_label(v, nt) for v in stance_names.values()]
            + labels
        )
    )
    graphical = parse_cmd(
        expanded,
        {
            "states": states,
            "stance_abbr": nt["stanceAbbr"],
            "or_words": (nt["orWord"],),
        },
        cap=cap,
    )
    if graphical is None:
        return None
    graphical = graphical.replace(
        'class="tk-in tk-sm"', f'class="tk-in tk-sm {css_class}"', 1
    )
    # long sequences get a compact tier so fixed-height table cells fit.
    # tier choice approximates rendered width (px @11px base ≈ 43 × weight):
    # a 2x2 button grid is ~2x as wide as an arrow, a state capsule ~2 grids
    grids = graphical.count('class="tk-b"')
    arrows = graphical.count('class="tk-dir') + graphical.count('class="tk-n"')
    weight = grids + 0.5 * arrows + capsule_weight(graphical)
    if grids >= 6 or weight >= cram2_at:
        tier = "tk-cram tk-cram2"
    elif grids >= cram_at or weight >= weight_at:
        tier = "tk-cram"
    else:
        tier = ""
    if tier:
        graphical = graphical.replace(
            'class="tk-in tk-sm', f'class="tk-in tk-sm {tier}', 1
        )
    return graphical


def render_command(
    command: str,
    css_class: str,
    stance_names: dict[str, str],
    cap: int | None = 6,
    cram_at: int = 5,
    weight_at: float = 4.8,
    cram2_at: float = 5.8,
    nt: dict | None = None,
) -> str:
    if not command:
        return "—"
    graphical = render_graphical_command(
        command, css_class, stance_names, cap, cram_at, weight_at, cram2_at, nt
    )
    if graphical is None:
        return escape(command.replace("\u200b", ""))
    plain = escape(command.replace("\u200b", ""))
    return (
        f'<span class="cmd-gfx" aria-hidden="true">{graphical}</span>'
        f'<span class="cmd-txt">{plain}</span>'
        f'<span class="sr-only cmd-a11y">{plain}</span>'
    )


# Wavu hangs a footnote marker on some levels (`l[2]`, `m![3]`). The note it
# points at is not on these pages, and with the marker attached the token
# missed every title, so the tooltip was the raw token.
TARGET_FOOTNOTE = re.compile(r"\[\d+\]")


def target_descriptor(
    token: str, s: dict, compact: bool = False
) -> tuple[str, str, str]:
    token = TARGET_FOOTNOTE.sub("", token)
    lowered = token.lower()
    labels = s["targetLabelsCompact" if compact else "targetLabels"]
    level = True
    if lowered.startswith("sm"):
        css_class, label = "sp", labels["sm"]
    elif lowered.startswith("sl"):
        css_class, label = "sp", labels["sl"]
    elif lowered.startswith("h"):
        css_class, label = "hi", labels["h"]
    elif lowered.startswith("m"):
        css_class, label = "md", labels["m"]
    elif lowered.startswith("l"):
        css_class, label = "lo", labels["l"]
    elif lowered.startswith("t"):
        css_class, label = "sp", labels["t"]
    else:
        css_class, label = "sp", labels["sp"]
        level = False
    # `!` is Wavu's unblockable modifier (wavu.wiki/t/Notation: "m!,m!" is an
    # "unblockable mid with two hits"), and the legend on every page explains
    # it -- but until 2026-12 the cell printed the bare level and kept the
    # fact in a tooltip, so the legend described a mark the table never
    # showed. Only on a real level: `ub(m)` is a token Wavu uses and its
    # Notation page does not define, so it stays as it was.
    if level and "!" in lowered:
        label += "!"
    titles = s["targetTitles"]
    title = titles.get(token, titles.get(lowered, token))
    # an uppercase Wavu target means the move also hits a grounded opponent
    if token.isupper() and token not in titles and lowered in titles:
        title += s["targetGrounded"]
    return css_class, label, title


def translate_target(target: str, s: dict) -> str:
    titles = [
        target_descriptor(part.strip(), s)[2]
        for part in target.split(",")
        if part.strip()
    ]
    return s["targetJoin"].join(titles) or s["dash"]


# Above this many hit levels, English switches to initials. The brief's case
# for spelling them out is a readability one, and it holds for the one or two
# levels most moves have. Leroy's seven-hit chain spells out to
# "High/High/High/High/High/High/High", which is four wrapped lines in a 15%
# column, bursts the fixed row height, and is not read as words anyway -- at
# that length the reader is scanning a rhythm. The title keeps the words.
SPELLED_OUT_TARGET_LIMIT = 3


def render_target(target: str, s: dict, compact: bool | None = None) -> str:
    if not target:
        return s["dash"]
    tokens = [part.strip() for part in target.split(",") if part.strip()]
    if compact is None:
        compact = len(tokens) > SPELLED_OUT_TARGET_LIMIT
    rendered = []
    for part in target.split(","):
        token = part.strip()
        if not token:
            continue
        css_class, label, title = target_descriptor(token, s, compact)
        title_attr = (
            f' title="{escape(title, quote=True)}"' if title != label else ""
        )
        rendered.append(
            f'<span class="{css_class}"{title_attr}>{escape(label)}</span>'
        )
    separator = s["targetSeparator"]
    if separator:
        # <wbr> so a three-hit string breaks at the separators rather than
        # mid-word: "High/Low/Low" has no spaces, so without it the cell either
        # overflows or splits "Low" into "L ow"
        glue = f'<i class="lvsep" aria-hidden="true">{escape(separator)}</i><wbr>'
        joined = glue.join(rendered)
    else:
        joined = "".join(rendered)
    return joined or s["dash"]


def throw_direction(move: dict, s: dict) -> str:
    section = move.get("section", "").lower()
    command = move.get("command", "").lower()
    notes = move.get("notes", "").lower()
    targets = {
        token.strip().lower()
        for token in move.get("target", "").split(",")
        if token.strip()
    }
    if "t(w)" in targets or command.startswith("wall."):
        return s["throwWall"]
    if "t(a)" in targets:
        return s["throwAir"]
    if "th(g)" in targets:
        return s["throwGround"]
    if "air" in section or "airborne" in command:
        return s["throwAir"]
    if "ground" in section or "grounded" in command:
        return s["throwGround"]
    if "crouch" in section:
        return s["throwCrouch"]
    if "back" in command or "背后" in notes:
        return s["throwBack"]
    if "left" in command:
        return s["throwLeft"]
    if "right" in command:
        return s["throwRight"]
    return s["throwFront"]


def throw_break(move: dict, s: dict) -> str | None:
    """The break input Wavu states, or None when it states none.

    None rather than a sentinel string: callers branch on "did Wavu say", and
    once that answer is a localised string, comparing it by value is a bug
    waiting for the first locale whose wording differs.
    """
    notes = move.get("notes", "")
    if re.search(
        r"(?:cannot throw break|cannot be broken|unbreakable|"
        r"throw break:?\s*none)",
        notes,
        re.I,
    ):
        return s["breakNone"]
    match = re.search(
        r"Throw break:?\s+(1\+2|1\s+or\s+2|2\s+or\s+1|1|2)(?=\s|$)",
        notes,
        re.I,
    )
    if match:
        return match.group(1).replace(" or ", s["breakOr"])
    match = re.search(
        r"(1\+2|1\s+or\s+2|2\s+or\s+1|1|2)\s+(?:throw\s+)?break\b",
        notes,
        re.I,
    )
    if match:
        return match.group(1).replace(" or ", s["breakOr"])
    if re.search(r"Throw break .*opposite", notes, re.I):
        return s["breakOpposite"]
    return None


def render_move_target(move: dict, s: dict) -> str:
    rendered = render_target(move.get("target", ""), s)
    has_throw_target = any(
        token.strip().lower().startswith("t")
        for token in move.get("target", "").split(",")
    )
    if not has_throw_target:
        return rendered
    break_value = throw_break(move, s)
    if break_value is None:
        return rendered
    break_label = (
        break_value
        if break_value == s["breakNone"]
        else s["breakLabel"].format(value=break_value)
    )
    return rendered + f'<span class="throw-break">{escape(break_label)}</span>'


def record_ids(moves: list[dict]) -> list[tuple[str, dict]]:
    occurrences = defaultdict(int)
    records = []
    for move in moves:
        move_id = move["id"]
        occurrences[move_id] += 1
        occurrence = occurrences[move_id]
        record_id = move_id if occurrence == 1 else f"{move_id}#{occurrence}"
        records.append((record_id, move))
    return records


def render_damage_cell(value: str) -> str:
    raw = (value or "").lstrip(",") or "—"
    compact = re.sub(r"\s+", "", raw)
    title = f' title="{escape(raw, quote=True)}"' if compact != raw else ""
    return f'<td class="dmg"{title}>{escape(compact)}</td>'


def render_startup_cell(startup: str) -> str:
    display = re.split(r"[(]", startup, maxsplit=1)[0].strip()
    if display != startup:
        return (
            f'<td class="fr" title="{escape(startup, quote=True)}">'
            f"{escape(display)}</td>"
        )
    return f'<td class="fr">{escape(startup)}</td>'


def render_move_row(
    record_id: str,
    move: dict,
    name_html: str,
    startup: str,
    kind: str,
    config: dict,
    stance_names: dict[str, str],
    s: dict,
    command_cap: int | None = 6,
) -> str:
    """`name_html` arrives escaped -- see move_name_cells, whose English
    fallback is markup rather than text."""
    attrs = (
        f'data-record-id="{escape(record_id, quote=True)}" '
        f'data-move-id="{escape(move["id"], quote=True)}" '
        f'data-command="{escape(move["command"], quote=True)}" '
        f'data-startup="{escape(startup, quote=True)}" data-kind="{kind}"'
    )
    # Wavu's card ID omits the charge marks on Asuka's Rage Art. A displayed
    # input can also be only a string suffix, so require the entire command.
    command = move["command"]
    displayed = move.get("displayed_input", "")
    if command and re.fullmatch(re.escape(command) + r"\*+", displayed):
        command = displayed
    cells = [
        f'<td class="name">{name_html}</td>',
        f'<td class="cmd">{render_command(command, config["css_class"], stance_names, command_cap, 5, 4.0 if kind == "throw" else 4.8, 5.8, notation_for(s["locale"]))}</td>',
        render_startup_cell(startup),
    ]
    damage_cell = render_damage_cell(move.get("damage", ""))
    if kind == "throw":
        break_value = throw_break(move, s)
        break_cell = (
            f'<td class="break" title="{escape(s["breakUnknownTitle"], quote=True)}">'
            f'{s["dash"]}</td>'
            if break_value is None
            else f'<td class="break">{break_value}</td>'
        )
        cells.extend(
            [
                f'<td class="direction">{throw_direction(move, s)}</td>',
                damage_cell,
                break_cell,
            ]
        )
    else:
        cells.extend(
            [
                damage_cell,
                f'<td class="rng">{render_move_target(move, s)}</td>',
                *render_advantage_cells(move, s),
            ]
        )
    return f"<tr {attrs}>" + "".join(cells) + "</tr>"


def render_table(
    records: list[tuple[str, dict]],
    translation: dict,
    resolver: StartupResolver,
    config: dict,
    kind: str,
    s: dict,
    command_cap: int | None = 6,
) -> str:
    table_class = "throw-table" if kind == "throw" else "move-table"
    if kind == "throw":
        header = (
            f'<tr><th>{s["thMove"]}</th><th>{s["thInput"]}</th>'
            f'<th>{s["thStartup"]}</th><th>{s["thSide"]}</th>'
            f'<th>{s["thDmg"]}</th><th>{s["thBreak"]}</th></tr>'
        )
    else:
        header = (
            f'<tr><th>{s["thMove"]}</th><th>{s["thInput"]}</th>'
            f'<th>{s["thStartup"]}</th><th class="c-dmg">{s["thDmg"]}</th>'
            f'<th class="c-lvl">{s["thLevel"]}</th>'
            f'<th class="c-blk">{s["thBlock"]}</th>'
            f'<th class="c-hit">{s["thOnHit"]}</th></tr>'
        )
    columns = table_columns(s["locale"], kind)
    rows = []
    for record_id, move in records:
        rows.append(
            render_move_row(
                record_id,
                move,
                translation["name_html"][move["id"]],
                resolver.resolve(move["command"], move.get("startup", "")),
                kind,
                config,
                translation.get("stance_names", {}),
                s,
                command_cap,
            )
        )
    colgroup = "<colgroup>" + "".join(
        f'<col style="width:{width}%">' for width in columns
    ) + "</colgroup>"
    return (
        f'<table class="{table_class}">{colgroup}<thead>{header}</thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def render_split_tables(
    records: list[tuple[str, dict]],
    translation: dict,
    resolver: StartupResolver,
    config: dict,
    kind: str,
    s: dict,
    command_cap: int | None = 6,
) -> str:
    midpoint = (len(records) + 1) // 2
    halves = (records[:midpoint], records[midpoint:])
    return '<div class="cols2">' + "".join(
        render_table(half, translation, resolver, config, kind, s, command_cap)
        for half in halves
        if half
    ) + "</div>"


def heading_alt(text: str) -> str:
    """The other-language twin beside a heading, or nothing.

    `投技 Throws` on a Chinese page is a gloss: the English is what Wavu and
    every frame-data site call the section, so it earns its place. `Throws
    投技` on an English page is the same trick run backwards and it earns
    nothing -- the reader cannot read it. The English column of those strings
    is therefore empty, and this drops the whole span rather than emitting an
    empty one.
    """
    text = text.strip()
    return f' <span class="en">{escape(text)}</span>' if text else ""


def section_code(section: str) -> str:
    return section.split(" (", 1)[0].upper()


def render_stance_matrix(
    stance_groups: OrderedDict,
    translation: dict,
    resolver: StartupResolver,
    config: dict,
    s: dict,
) -> str:
    cells = []
    for index, (section, records) in enumerate(stance_groups.items(), start=1):
        name = translation["section_names"][section]
        code = section_code(section)
        suffix = "" if code.casefold() == name.casefold() else heading_alt(code)
        cells.append(
            f'<td class="ltc stance-cell" id="stance-{index}">'
            f'<h2>{escape(name)}{suffix}</h2>'
            f'{render_table(records, translation, resolver, config, "move", s, 6)}</td>'
        )
    rows = []
    for index in range(0, len(cells), 2):
        pair = cells[index : index + 2]
        if len(pair) == 1:
            pair[0] = pair[0].replace('<td class="ltc stance-cell"', '<td colspan="2" class="ltc stance-cell"', 1)
        rows.append("<tr>" + "".join(pair) + "</tr>")
    return '<table class="lt"><tbody>' + "".join(rows) + "</tbody></table>"


def partition_records(
    records: list[tuple[str, dict]],
    config: dict,
) -> tuple[
    list[tuple[str, dict]],
    list[tuple[str, dict]],
    OrderedDict,
    list[tuple[str, dict]],
    list[tuple[str, dict]],
]:
    throws = []
    attacks = []
    stances = OrderedDict()
    heat = []
    ten_strings = []
    known_sections = {move["section"] for _, move in records}
    configured_sections = set(config["stance_sections"]) | set(
        config["throw_sections"]
    )
    missing_sections = configured_sections - known_sections
    if missing_sections:
        raise ValueError(f"configured sections missing from source: {sorted(missing_sections)}")

    for record in records:
        move = record[1]
        section = move["section"]
        folded = section.casefold()
        if folded == "heat":
            heat.append(record)
        elif "10 string" in folded or "10 hit" in folded:
            ten_strings.append(record)
        elif section in config["stance_sections"]:
            stances.setdefault(section, []).append(record)
        elif section in config["throw_sections"]:
            throws.append(record)
        else:
            attacks.append(record)
    partitioned_count = (
        len(throws)
        + len(attacks)
        + sum(len(group) for group in stances.values())
        + len(heat)
        + len(ten_strings)
    )
    if partitioned_count != len(records):
        raise ValueError(
            f"record partition mismatch: expected={len(records)}, actual={partitioned_count}"
        )
    return throws, attacks, stances, heat, ten_strings


def valid_combo_groups(combos: dict) -> list[tuple[str, list[tuple[str, str]]]]:
    groups = []
    for group in combos.get("sections", []):
        section = group.get("section", "")
        rows = []
        for entry in group.get("entries", []):
            starter = entry.get("starter", "").strip()
            route = entry.get("route", "").strip()
            if not route or PLACEHOLDER_COMBO.search(route):
                continue
            rows.append((starter, route))
        if rows:
            groups.append((section, rows))
    return groups


def valid_combo_entries(combos: dict) -> list[tuple[str, str, str]]:
    return [
        (section, starter, route)
        for section, rows in valid_combo_groups(combos)
        for starter, route in rows
    ]


# Residual English in combo routes/starters -> Chinese. Applied in order;
# longer and more specific phrases must precede their substrings.
COMBO_LITERAL_PHRASES = [
    (r"the last hit can sometimes be avoided with B getup", "最后一击可能被 B 受身躲开"),
    (r"\(works on ([^)]+)\)", r"（仅对 \1 有效）"),
    (r"presumably works only on ([^)]+)\)", r"推测仅对 \1 有效）"),
    (r"super hard", "极难"),
    (r"\bcan use\b", "可用"),
    (r"\bto catch\b", "抓"),
    (r"(?:it )?will not hit grounded\b", "打不中倒地"),
    (r"\bbut\b", "但"),
    (r"does not work on small characters", "对小体型角色无效"),
    (r"may not work on small characters", "对小体型角色可能无效"),
    (r"does not work off-axis", "偏轴时无效"),
    (r"works on Alisa,?\s*bigs?", "仅对阿丽莎/大体型有效"),
    (r"only the second hit should connect", "只需第二击命中"),
    (r"Kuma/Panda/Raven only", "仅熊/熊猫/雷文"),
    (r"Bears and Jack only", "仅熊类/杰克"),
    (r"challenge combo", "挑战连招"),
    (r"\bKND\b", "击倒"),
    (r"\bCorner Carry\b", "板边墙运"),
    (r"\bworse\b", "较差"),
    (r"\bMore\b", "更多"),
    (r"\bPKB\b", "窥视架"),
    (r"\bTransition\b", "过渡"),
    (r"\bReliable\b", "稳定"),
    (r"\bDoes no\b", "不造成"),
    (r"\bbreaks floors\b", "破地板"),
    (r"\bless\b", "较少"),
    (r"(?i)\bmax\b", "最大"),
    (r"\bon bigs\b", "对大体型"),
    (r"\bdemo(?=[A-Z])", "演示："),
    (r"\bdemo\b", "演示"),
    (r"'s\b", "的"),
    (r"\bspreadsheet\b", "表"),
    (r"\bfrom\b", "来自"),
    (r"if you do hold B\.", "按住 B 时"),
    (r"if you dont hold B\.", "不按 B 时"),
    (r"(?i)\bstaple\b", "常用"),
    (r"(?i)\bleft\b", "左"),
    (r"(?i)\bright\b", "右"),
    (r"\bcannot\b", "无法"),
    (r"\binterrupt\b", "打断"),
    (r"\bBnB\b", "基础连"),
    (r"\bclean\b", "净命中"),
    (r"\bsoft\b", "软"),
    (r"\bcannot interrupt\b", "无法打断"),
    (r"\bas the\b", "当"),
    (r"\bnss\b", "无刀之极"),
    (r"\bHeatsmash\b", "热能猛击"),
    (r"(?i)\bwall break\b", "破墙"),
    (r"(?i)\bhard\b", "难"),
    (r"(?i)\beasy\b", "简单"),
    (r"(?i)\bclose range\b", "近身"),
    (r"(?i)\bclose\b", "近身"),
    (r"(?i)\bfar\b", "远身"),
    (r"(?i)\bsuccessful\b", "成功"),
    (r"(?i)\bfast\b", "快"),
    (r"(?i)\badvanced\b", "进阶"),
    (r"(?i)\bconfirm\b", "确认"),
    (r"\bGoes into\b", "进入"),
    (r"\bOK\b", "可"),
    (r"\bopp\.", "对手"),
    (r"\bMax\b", "最大"),
    (r"\bBurst\b", "爆发"),
    (r"\bOR\b", "或"),
    (r"\bFloorblast\b", "地板爆破"),
    (r"\bbleft\b", "左"),
    (r"\bright\b", "右"),
    (r"2nd hit", "第二击"),
    (r"1st hit", "第一击"),
    (r"first hit whiff", "第一击挥空"),
    (r"beats side", "克制侧"),
    (r"back to 墙", "贴墙"),
    (r"at the 墙", "在墙边"),
    (r"one prior 墙 hit", "墙前已命中一击"),
    (r"no prior 墙 hit", "墙前未命中"),
    (r"\bblossom\b", "花开"),
    (r"(\d+)\s*hits?\b", r"\1击"),
    (r"\braw\b", "直接"),
    (r"\bfiller\b", "填充"),
    (r"\bcombo\b", "连招"),
    (r"\bconcept\b", "概念"),
    (r"\bhazards\b", "场地机关"),
    (r"\brelated\b", "相关"),
    (r"\bon 防御\b", "被防时"),
    (r"\bon 蹲姿\b", "对蹲姿"),
    (r"\bHigh 防反", "上段防反"),
    (r"\bLow 防反", "下段防反"),
    (r"\bSabaki\b", "当身"),
    (r"pre-T!", "龙卷前"),
    (r"\bSNKc\b", "潜步取消"),
    (r"\bRA\b", "怒气技"),
    (r"\bHE\b", "热能启动"),
    (r"combo showcase by|credit to", "出处："),
    (r"without JFFEs?", "不带 JFFE"),
    (r"two JFFEs", "两次 JFFE"),
    (r"in season 2", "第2季中"),
    (r"Instant flicker cancel", "即时弹指取消"),
    (r"wake up backwards", "向后起身"),
    (r"wall carry/wall blast", "墙运/爆墙"),
    (r"wall carry/wall splat", "墙运/撞墙"),
    (r"[Ww]all [Cc]arry", "墙运"),
    (r"[Ww]all [Ss]plat", "撞墙"),
    (r"[Ww]all [Bb]last", "爆墙"),
    (r"[Ff]loor [Bb]lasts?", "地板爆破"),
    (r"[Ff]loor [Bb]reaks?", "破地板"),
    (r"[Bb]alcony [Bb]reak", "阳台破落"),
    (r"(?i)\bwall\b", "墙"),
    (r"(?i)\bfloor\b", "地板"),
    (r"\bbreak\b", "破坏"),
    (r"\bBefore\b", "之前"),
    (r"\bused\b", "使用"),
    (r"\bhit\b", "命中"),
    (r"[Tt]ech [Rr]oll", "受身"),
    (r"\btech\b", "受身"),
    (r"\broll\b", "翻滚"),
    (r"[Cc]hip [Dd]amage", "磨血"),
    (r"[Cc]ounter[- ][Hh]it", "迎击"),
    (r"[Bb]ackdash[_ ]?ss", "后撤横移"),
    (r"[Bb]ackturn(?:ed)?", "背身"),
    (r"[Hh]eat [Ee]ngager", "热能启动"),
    (r"(?i)\bheat\b", "热能"),
    (r"[Oo]kizeme|\b[Oo]ki\b", "压起身"),
    (r"[Gg]etup|\bukemi\b", "受身"),
    (r"[Mm]icrodash|m\.dash|\bmd\b", "微冲刺"),
    (r"[Bb]ackdash", "后撤步"),
    (r"\bLaunches opponent\b", "对手浮空"),
    (r"\b[Ll]aunche?s?\b", "浮空"),
    (r"\bInstant\b", "即时"),
    (r"\bflicker\b", "弹指"),
    (r"\bcancel\b", "取消"),
    (r"\bneutral\b", "回中"),
    (r"\brun\b", "奔跑"),
    (r"\bopponent\b", "对手"),
    (r"\bcrouching\b", "蹲姿"),
    (r"\bstanding\b", "站立"),
    (r"\bsuccessful\b", "成功"),
    (r"\bactivated\b", "激活"),
    (r"\bNatural\b", "自然连段"),
    (r"\bvery hard\b", "很难"),
    (r"\bhard\b", "难"),
    (r"\bdifficult\b", "难"),
    (r"\beasy\b", "简单"),
    (r"\badvanced\b", "进阶"),
    (r"\bfor damage\b", "求伤害"),
    (r"\bfor oki\b", "求压起身"),
    (r"(?i)\bdamage\b", "伤害"),
    (r"\bfor (?=\d)", "得"),
    (r"\bclose range\b", "近身"),
    (r"\bclose\b", "近身"),
    (r"\bfar\b", "远身"),
    (r"\boff-axis\b", "偏轴"),
    (r"\bResplat\b", "重新撞墙"),
    (r"\bReset\b", "重置"),
    (r"\bPickup\b", "捞起身"),
    (r"\bstep\b", "侧步"),
    (r"\bStaple\b", "常用"),
    (r"\bnotes?\b", "备注"),
    (r"\bspecific\b", "特定"),
    (r"\bdirection\b", "方向"),
    (r"\boddities\b", "特例"),
    (r"\buseful\b", "实用"),
    (r"\brarely\b", "较少使用"),
    (r"\bon block\b", "被防"),
    (r"\bblock\b", "防御"),
    (r"\band\b", "与"),
    (r"\bor\b", "或"),
    (r"\bNo\b", "无"),
    (r"\bwithout\b", "不带"),
    (r"\bwith\b", "带"),
    (r"\be\.g\.?\b", "例如"),
    (r"\bssl\b|\bssL\b|\bSSL\b", "横移左"),
    (r"\bssr\b|\bssR\b|\bSSR\b", "横移右"),
    (r"\bcc\b", "蹲消"),
    (r"\bGB\b", "破防"),
    (r"\bLow\b", "下段"),
    (r"\bFor\b", "用于"),
    (r"\bGain\b", "获得"),
    (r"\bEnder\b", "收尾"),
    # move nicknames (kept as readable Chinese names)
    (r"\bPEWGF\b", "最速电风拳"),
    (r"\bDEWGF\b", "恶魔电风拳"),
    (r"\bEWGF\b", "电风拳"),
    (r"\bEWHF\b", "电风勾拳"),
    (r"\bPEWGK\b", "最速电风踢"),
    (r"\bEWGK\b", "电风踢"),
    (r"\bOTGF\b", "奥义电风拳"),
    (r"\bWGF\b", "风神拳"),
    (r"\bOrbital\b", "轨道踢"),
    (r"\bMatterhorn\b", "马特洪峰"),
    (r"\bDemoman\b", "爆破手"),
    (r"\bSecluded Training\b", "幽闭训练场"),
    (r"\(x(\d)\)", r"×\1"),
    (r"\bdash\b", "冲刺"),
    (r"\bdamage\b", "伤害"),
    (r"\bdelay\b", "延迟"),
    (r"\bwake up\b", "起身"),
    (r"\bx(\d)\b", r"×\1"),
]

# Character names appearing in combo notes -> Chinese (word-bounded,
# longer names first so "Devil Jin" wins over "Jin")
COMBO_CHAR_NAMES = {
    "Devil Jin": "恶魔仁",
    "Armor King": "铠甲王",
    "Miary Zo": "米亚莉·佐",
    "Marshall Law": "马歇尔·洛",
    "Alisa": "阿丽莎",
    "Azucena": "阿苏塞娜",
    "Jun": "风间准",
    "Lili": "莉莉",
    "Nina": "妮娜",
    "Leroy": "勒罗伊",
    "Claudio": "克劳迪奥",
    "Steve": "史蒂夫",
    "DJ": "恶魔仁",
    "King": "金",
    "Paul": "保罗",
    "Victor": "维克多",
    "Feng": "冯威",
    "Kuma": "熊",
    "Panda": "熊猫",
    "Raven": "雷文",
    "Jack": "杰克",
    "Bear": "熊",
    "Lidia": "莉迪亚",
    "Lee": "李超狼",
    "Reina": "蕾娜",
    "Law": "洛",
    "Xiaoyu": "凌晓雨",
    "Jin": "风间仁",
    "Kazuya": "三岛一八",
    "Leo": "雷欧",
    "Hwoarang": "花郎",
    "Yoshimitsu": "吉光",
    "Anna": "安娜",
    "Eddy": "艾迪",
    "Heihachi": "三岛平八",
    "Clive": "克莱夫",
    "Bryan": "布莱恩",
}


def translate_combo_literal(text: str) -> str:
    result = text
    for pattern, replacement in COMBO_LITERAL_PHRASES:
        result = re.sub(pattern, replacement, result)
    for name in sorted(COMBO_CHAR_NAMES, key=len, reverse=True):
        result = re.sub(
            rf"(?<![A-Za-z]){re.escape(name)}(?![A-Za-z])",
            COMBO_CHAR_NAMES[name],
            result,
        )
    return result


def translate_combo_starter(value: str) -> str:
    replacements = [
        (r"Tornado Available", "可用龙卷"),
        (r"No Tornado", "不用龙卷"),
        (r"Tornado launch", "龙卷浮空"),
        (r"Regular launch", "常规浮空"),
        (r"Regular carry", "常规墙运"),
        (r"Grounded hits", "倒地追击"),
        (r"\s*\(on lower hit\)", "（下段命中时）"),
        (r"Low Parry", "下段化解"),
        (r"With\s*Heat", "（热能中）"),
        (r"Counter-hit", "迎击"),
        (r"Counter hit", "迎击"),
        (r"Backturned", "背身"),
        (r"Wall splat", "墙壁命中"),
        (r"Heat Dash", "热能冲刺"),
        (r"During Heat", "热能中"),
        (r"scaling", "缩放"),
        (r"e\.g\.", "例如"),
        (r"heat", "热能"),
        (r"Instant Tornado", "直接龙卷"),
        (r"Tornado", "龙卷"),
        (r"wall blast", "爆墙"),
        (r"wall carry", "墙运"),
        (r"long dash", "长冲刺"),
        (r"dash", "冲刺"),
        (r"(\d+)\s*hits?", r"\1击"),
        (r"unavailable", "不可用"),
        (r"available", "可用"),
        (r"after taunt", "嘲讽后"),
        (r"taunt", "嘲讽"),
        (r"without", "不带"),
        (r"with", "带"),
        (r"into", "接"),
        (r"combos?", "连招"),
        (r"wall", "墙"),
        (r"blocked", "被防"),
        (r"block", "防御"),
        (r"opponent", "对手"),
        (r"crouching", "蹲姿"),
        (r"standing", "站立"),
        (r"launchers?", "浮空技"),
        (r"launch", "浮空"),
        (r"post-T!?", "龙卷后"),
        (r"chip damage", "磨血"),
        (r"for damage", "求伤害"),
        (r"example", "例"),
        (r"damage", "伤害"),
        (r"Regular", "常规"),
        (r"long", "长"),
        (r"splat", "命中"),
        (r"hits", "击"),
        (r"parry", "防反"),
        (r"mini", "小"),
        (r"enders?", "收尾"),
        (r"finishers?", "终结"),
        (r"after", "后接"),
        (r"both", "双侧"),
    ]
    result = value
    for pattern, replacement in replacements:
        result = re.sub(pattern, replacement, result, flags=re.I)
    return translate_combo_literal(result)


def build_english_name_map(source: dict, translation: dict) -> dict[str, str]:
    """English move names appearing in combo starters -> Chinese names."""
    names = {}
    for move in source["moves"]:
        name = move.get("name", "")
        if name and LATIN.search(name):
            zh = translation["move_names"].get(move["id"])
            if zh:
                names.setdefault(name, zh)
    return names


def combo_starter_label(starter: str, english_names: dict[str, str]) -> str:
    result = translate_combo_starter(starter)
    for name in sorted(english_names, key=len, reverse=True):
        if name in result:
            result = result.replace(name, english_names[name])
    return result


def split_combo_tokens(value: str) -> list[str]:
    # "[...]" (damage notes) and "(...)" (annotations / command groups) both
    # protect inner whitespace so each stays one token
    tokens = []
    start = 0
    stack = []
    pairs = {"[": "]", "(": ")"}
    for index, character in enumerate(value):
        if character in pairs:
            stack.append(pairs[character])
        elif stack and character == stack[-1]:
            stack.pop()
        elif character.isspace() and not stack:
            if start < index:
                tokens.append(value[start:index])
            start = index + 1
    if start < len(value):
        tokens.append(value[start:])
    return tokens


def normalize_combo_token(value: str, stance_names: dict[str, str]) -> str:
    # combo-only punctuation: "<" delay / ">" then / grouping parens
    value = value.replace("<", ",").replace(">", ",")
    value = re.sub(r"[,~]{2,}", lambda m: "~" if "~" in m.group() else ",", value)
    value = value.strip(",").strip()
    value = value.replace("(", " ").replace(")", " ").strip()
    # repeat markers: "(uf+3+4~F)x2" / "(uf+3+4~Fx2)" tail or "x2" head
    value = re.sub(r"^x(\d)(?=[~,+]|$)", r"×\1", value)
    value = re.sub(r"x(\d)$", r"×\1", value)
    # microdash is just a quick f,f; "ff3," / "3,1,ff" glue the same run
    value = re.sub(r"m\.dash|microdash", "f,f", value, flags=re.I)
    value = re.sub(r"^ff(?=[+1-4])", "f,f", value)
    value = re.sub(r"(?<=,)ff$", "f,f", value)
    # source key-name aliases (PKB->PAB / OG->OTG), combo data only
    value = re.sub(r"^PKB(?=[.~]|$)", "PAB", value)
    value = re.sub(r"^OG(?=[.~]|$)", "OTG", value)
    if value.casefold() in {"dash", "ff"}:
        return "f,f"
    value = re.sub(r"^iws\.?(?=[1-4])", "ws", value, flags=re.I)
    value = re.sub(r"^ss(?=[1-4])", "SS.", value, flags=re.I)
    value = re.sub(r"^qcf[.:]?(?=[1-4])", "qcf+", value, flags=re.I)
    if "WALL" in stance_names:
        value = re.sub(r"^W\.", "WALL.", value)
    return re.sub(
        r"(?<![A-Za-z])([dDuU])([fFbB])(?=[^A-Za-z]|$)",
        lambda match: match.group(1) + "/" + match.group(2),
        value,
    )


def render_combo_piece(
    value: str,
    css_class: str,
    stance_names: dict[str, str],
    nt: dict | None = None,
) -> str:
    nt = nt or NOTATION_DEFAULT
    if re.fullmatch(r"CH|![A-Z][A-Za-z]{0,3}|[A-Z][A-Za-z]{0,3}!", value, re.I):
        return f'<span class="tk-tbang">{escape(value.upper())}</span>'

    def literal(text: str) -> str:
        # the English build keeps Wavu's own wording; only the Chinese
        # builds swap these notes for a translation
        translated = translate_combo_literal(text) if nt["translateLiterals"] else text
        if nt["convertLiterals"]:
            translated = convert(translated)
        # stance codes surviving inside notes get their Chinese label too
        for code, name in sorted(
            stance_names.items(), key=lambda item: len(item[0]), reverse=True
        ):
            if code.isalnum() and code.isupper() and len(code) >= 3:
                translated = re.sub(
                    rf"\b{re.escape(code)}\b", state_label(name, nt), translated
                )
        return (
            '<span class="combo-literal">'
            f"{escape(translated)}</span>"
        )

    rendered = []
    for part in re.split(r"(\[[^\]]*\]|\([^()]*\))", value):
        if not part:
            continue
        if part.startswith("[") and part.endswith("]"):
            rendered.append(literal(part))
            continue
        if part.startswith("(") and part.endswith(")"):
            inner = part[1:-1]
            # command group ("(H.b+2)", "(LFS.1)"): convert, keep parens;
            # anything with whitespace is an annotation note -> translate
            if re.search(r"[1-4]", inner) and not re.search(r"\s", inner):
                graphical = render_graphical_command(
                    normalize_combo_token(inner, stance_names),
                    css_class,
                    stance_names,
                    None,
                    nt=nt,
                )
                if graphical is not None:
                    rendered.append(
                        f"{literal('(')}{graphical}{literal(')')}"
                    )
                    continue
            rendered.append(literal(part))
            continue

        normalized = normalize_combo_token(part, stance_names)
        graphical = render_graphical_command(
            normalized, css_class, stance_names, None, nt=nt
        )
        if graphical is None:
            rendered.append(literal(part))
        else:
            rendered.append(graphical)

    return '<span class="combo-token">' + "".join(rendered) + "</span>"


def render_combo_command(
    value: str,
    css_class: str,
    stance_names: dict[str, str],
    nt: dict | None = None,
) -> str:
    plain = escape(value)
    graphical = "".join(
        render_combo_piece(token, css_class, stance_names, nt)
        for token in split_combo_tokens(value)
    )
    return (
        f'<span class="cmd-gfx combo-gfx" aria-hidden="true">{graphical}</span>'
        f'<span class="cmd-txt">{plain}</span>'
        f'<span class="sr-only cmd-a11y">{plain}</span>'
    )


# Source key-name aliases seen only in combo data (PKB vs PAB etc.);
# merged into stance_names for combo rendering only.
COMBO_STANCE_ALIASES = {
    "steve": {"PKB": "窥视架"},
    "eddy": {"MD": "曼丁加"},
    "alisa": {"OG": "对手倒地时"},
    # Wavu's combo page writes Rocket Stance as RS; the movelist says ROC
    "roger_jr": {"RS": "火箭架势"},
}


def combo_stance_aliases(key: str, locale: str) -> dict[str, str]:
    """The combo-only aliases above, in this locale.

    These are authored Simplified, and unlike everything else in a stance table
    they never went through `localized_vocabulary` -- so 曼丁加 was showing up
    inside English combo capsules. English takes Wavu's code, matching every
    other capsule on the page.
    """
    aliases = COMBO_STANCE_ALIASES.get(key, {})
    if locale == "en":
        return {code: english_stance_label(code) for code in aliases}
    if locale == "hant":
        return {code: convert(name) for code, name in aliases.items()}
    return dict(aliases)


# Stage/heat combo markers shown as tk-tbang badges; the combos intro legend
# explains the ones actually used on each page.
COMBO_MARKER_LEGEND = {
    "W!": "撞墙",
    "WT!": "墙壁回旋",
    "WB!": "破墙/弹墙",
    "WH!": "墙壁机关",
    "HWB!": "硬破墙",
    "BB!": "阳台破坏",
    "FB!": "破地板",
    "FBl!": "地板爆破",
    "WBl!": "爆墙",
    "HB!": "热能爆发",
    "WS!": "撞墙",
    "RA": "怒气技",
}


def combo_marker_note(combos: dict, s: dict, nt: dict | None = None) -> str:
    """Legend line for stage/heat markers used in this character's combos."""
    nt = nt or NOTATION_DEFAULT
    text = " ".join(
        entry.get(field, "")
        for group in combos.get("sections", [])
        for entry in group.get("entries", [])
        for field in ("starter", "route")
    )
    localized = nt["markerLegend"] or {}
    used = []
    for marker, label in COMBO_MARKER_LEGEND.items():
        label = localized.get(marker, label)
        if marker == "RA":
            found = re.search(r"\bRA\b", text)
        else:
            found = re.search(rf"(?<![A-Za-z]){re.escape(marker)}", text)
        if found:
            used.append(f"{marker}={label}")
    if not used:
        return ""
    note = " · ".join(used)
    if nt["convertLiterals"]:
        note = convert(note)
    return s["comboMarkerPrefix"] + note


def render_combos(
    combos: dict,
    css_class: str,
    stance_names: dict[str, str],
    s: dict,
    english_names: dict[str, str] | None = None,
) -> tuple[str, int]:
    english_names = english_names or {}
    nt = notation_for(s["locale"])
    groups = valid_combo_groups(combos)
    if not groups:
        body = (
            f'<div class="tpFull"><h2>{s["secCombos"]}'
            f'{heading_alt(s["secCombosAlt"])}</h2>'
            f'<p class="empty-note">{s["comboEmpty"]}</p></div>'
        )
        return body, 0
    chunks = []
    combo_count = 0
    for section, rows in groups:
        combo_count += len(rows)
        if nt["translateLiterals"]:
            title = COMBO_SECTION_NAMES.get(section, section)
            if LATIN.search(title):
                raise ValueError(f"untranslated combo section: {section}")
            if nt["convertLiterals"]:
                title = convert(title)
        else:
            # Wavu's own section heading, which is already English
            title = section
        rendered_rows = []
        for starter, route in rows:
            translated_starter = (
                combo_starter_label(starter, english_names)
                if nt["translateLiterals"]
                else starter
            ) or s["comboGeneric"]
            if nt["convertLiterals"]:
                # the starter dictionary also produces Simplified
                translated_starter = convert(translated_starter)
            rendered_rows.append(
                "<tr>"
                '<td class="cmd combo-starter">'
                f"{render_combo_command(translated_starter, css_class, stance_names, nt)}"
                "</td>"
                '<td class="cmd combo-route">'
                f"{render_combo_command(route, css_class, stance_names, nt)}"
                "</td>"
                "</tr>"
            )
        chunks.append(
            f'<div class="tpFull"><h2>{escape(title)}'
            f'{heading_alt(s["secCombosAlt"])}</h2>'
            f'<table class="cb"><thead><tr><th>{s["comboStarter"]}</th>'
            f'<th>{s["comboRoute"]}</th></tr></thead>'
            f'<tbody>{"".join(rendered_rows)}</tbody></table></div>'
        )
    return "".join(chunks), combo_count


def render_sheet_section(
    section_id: str,
    title: str,
    english_title: str,
    records: list[tuple[str, dict]],
    translation: dict,
    resolver: StartupResolver,
    config: dict,
    kind: str,
    s: dict,
    *,
    split: bool = False,
    command_cap: int | None = 6,
) -> str:
    if not records:
        return ""
    if split:
        table_html = render_split_tables(
            records, translation, resolver, config, kind, s, command_cap
        )
    else:
        table_html = render_table(
            records,
            translation,
            resolver,
            config,
            kind,
            s,
            command_cap,
        )
    return (
        f'<section class="sheet-section" id="{escape(section_id, quote=True)}">'
        f"<h2>{escape(title)}{heading_alt(english_title)}</h2>"
        f"{table_html}</section>"
    )


def ten_string_leaves(
    records: list[tuple[str, dict]],
) -> list[tuple[str, dict]]:
    named = [
        record
        for record in records
        if record[1].get("name", "").casefold() == "10 hit combo"
    ]
    if named:
        return named
    commands = [move["command"] for _, move in records]
    return [
        record
        for record in records
        if not any(
            other.startswith(record[1]["command"] + ",")
            for other in commands
            if other != record[1]["command"]
        )
    ]


def render_ten_string_table(
    records: list[tuple[str, dict]],
    resolver: StartupResolver,
    config: dict,
    stance_names: dict[str, str],
    s: dict,
) -> str:
    leaves = ten_string_leaves(records)
    rows = []
    for record_id, move in leaves:
        command = move["command"]
        covered_ids = [
            candidate_id
            for candidate_id, candidate in records
            if command == candidate["command"]
            or command.startswith(candidate["command"] + ",")
        ]
        startup = resolver.resolve(command, move.get("startup", ""))
        attrs = (
            f'data-record-id="{escape(record_id, quote=True)}" '
            f'data-covered-record-ids="{escape("|".join(covered_ids), quote=True)}" '
            f'data-move-id="{escape(move["id"], quote=True)}" '
            f'data-command="{escape(command, quote=True)}" '
            f'data-startup="{escape(startup, quote=True)}" data-kind="move"'
        )
        rows.append(
            f"<tr {attrs}>"
            f'<td class="cmd">{render_command(command, config["css_class"], stance_names, None, 5, 4.8, 5.8, notation_for(s["locale"]))}</td>'
            f"{render_startup_cell(startup)}"
            f'{render_damage_cell(move.get("damage", ""))}'
            f'<td class="rng">{render_target(move.get("target", ""), s, compact=True)}</td>'
            "</tr>"
        )
    return (
        '<table class="ten-string-table"><colgroup><col style="width:55%">'
        '<col style="width:10%"><col style="width:22%"><col style="width:13%">'
        f'</colgroup><thead><tr><th>{s["thInput"]}</th><th>{s["thStartup"]}</th>'
        f'<th>{s["thDmg"]}</th><th>{s["thLevel"]}</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def render_system_sections(
    heat: list[tuple[str, dict]],
    ten_strings: list[tuple[str, dict]],
    translation: dict,
    resolver: StartupResolver,
    config: dict,
    s: dict,
) -> str:
    ten_table = (
        render_ten_string_table(
            ten_strings,
            resolver,
            config,
            translation.get("stance_names", {}),
            s,
        )
        if ten_strings
        else ""
    )
    if heat and ten_strings:
        heat_table = render_table(heat, translation, resolver, config, "move", s)
        return (
            '<section class="sheet-section keep" id="systems"><div class="colsRow">'
            f'<div id="heat"><h2>{s["secHeat"]}{heading_alt(s["secHeatAlt"])}</h2>'
            f"{heat_table}</div>"
            f'<div id="ten-strings"><h2>{s["secTen"]}{heading_alt(s["secTenAlt"])}</h2>'
            f"{ten_table}</div></div></section>"
        )
    heat_section = render_sheet_section(
            "heat",
            s["secHeat"],
            s["secHeatAlt"],
            heat,
            translation,
            resolver,
            config,
            "move",
            s,
        )
    ten_section = (
        '<section class="sheet-section keep" id="ten-strings">'
        f'<h2>{s["secTen"]}{heading_alt(s["secTenAlt"])}</h2>'
        f"{ten_table}</section>"
        if ten_strings
        else ""
    )
    return heat_section + ten_section


def english_section_label(section: str) -> str:
    """Wavu's own English name for a stance section.

    Sections are written `CODE (English Name)` -- `CD (Breaking Step)`,
    `ZEN (Zenshin/Zanshin)`. The parenthetical is the name; without one the
    whole string already is.
    """
    match = re.search(r"\(([^)]+)\)", section)
    return match.group(1).strip() if match else section.strip()


def english_stance_label(code: str) -> str:
    """What an English capsule calls a stance the translation lists by code.

    Wavu's own code is the right label -- 背身时 -> BT is what the reader is
    already looking at in the command column. Two exceptions come from the
    codes not all being codes: `H` and `R` are Heat and Rage, which the prefix
    table already names, and a handful of entries are Wavu annotations rather
    than codes (`(Back_to_wall)`, `Back_Throw`), which read as words once the
    brackets and underscores come off.
    """
    prefixes = notation_for("en")["prefixes"]
    named = prefixes.get(code if code.endswith(".") else code + ".")
    if named:
        return named
    return code.strip("()").replace("_", " ")


def localized_vocabulary(
    key: str,
    source: dict,
    translation: dict,
    s: dict,
    locale: str,
) -> dict:
    """What this locale's page calls every move, section and stance.

    Returned in the shape the renderers already expect, plus `name_html`: the
    ready-to-insert 招式 cell per move id. HTML rather than text because the
    English fallback below is markup, and one code path beats a flag every row
    renderer has to remember to honour.

    Traditional converts the Simplified corpus at build time, so there is no
    third snapshot to keep in sync. English does not translate the corpus at
    all -- section headings take Wavu's own English labels, and `.tk-state`
    capsules take Wavu's stance codes, because 背身时 -> BT is what an English
    reader is already looking at in the command column.

    Wavu leaves `name` empty for about a fifth of all moves. Those get the
    project's own English description, set in italics and carrying a tooltip
    that says so, with the legend explaining the italics once. What it must
    never do is let a description pass for a sourced name -- hence the italics
    and the wording of `footNote`, which no longer claims every name is Wavu's.
    """
    simplified_names = translation["move_names"]

    if locale == "hant":
        localized = convert_translation(translation, key)
    elif locale == "en":
        localized = {
            **translation,
            "section_names": {
                section: english_section_label(section)
                for section in translation.get("section_names", {})
            },
            "stance_names": {
                code: english_stance_label(code)
                for code in translation.get("stance_names", {})
            },
        }
    else:
        localized = dict(translation)

    if locale == "en":
        described_title = escape(s["refNameTitle"], quote=True)
        name_html = {}
        for move in source["moves"]:
            wavu_name = (move.get("name") or "").strip()
            if wavu_name:
                name_html[move["id"]] = escape(wavu_name)
                continue
            chinese = simplified_names[move["id"]]
            described = english_name(chinese)
            if described is None:
                raise SystemExit(
                    f"{key}: no English for {move['id']} ({chinese}) -- "
                    "run tools/move_name_en.py --check"
                )
            name_html[move["id"]] = (
                f'<span class="refname" title="{described_title}">'
                f"{escape(described)}</span>"
            )
    else:
        name_html = {
            move_id: escape(name)
            for move_id, name in localized["move_names"].items()
        }

    localized["name_html"] = name_html
    return localized


def display_name(config: dict, locale: str) -> str:
    """The character's name as this locale's readers know it."""
    if locale == "hant":
        return convert(config["display"])
    if locale == "en":
        return config["canonical"]
    return config["display"]


def render_locale_control(locale: str, filename: str, s: dict) -> str:
    """The language group in the title band.

    Plain links to the sibling paths, never buttons: a client-side toggle would
    give Google one URL in one language and the other two would never be
    indexed, which is the whole reason the locales are directories. Works with
    JS off for the same reason the breadcrumb does.
    """
    items = []
    for code, meta in LOCALES.items():
        label = escape(meta["endonym"] if code == "en" else meta["short"])
        if code == locale:
            items.append(f'<span aria-current="true">{label}</span>')
        else:
            href = escape(page_href(locale, code, filename), quote=True)
            items.append(
                f'<a href="{href}" lang="{meta["lang"]}" '
                f'hreflang="{meta["hreflang"]}">{label}</a>'
            )
    return (
        f'<div class="lcgl">'
        f'<span class="lcl" aria-hidden="true">{escape(s["languageLabel"])}</span>'
        f'<span class="lcseg" role="group" '
        f'aria-label="{escape(s["localeAria"], quote=True)}">'
        + "".join(items)
        + "</span></div>"
    )


def secondary_name(config: dict, locale: str) -> str:
    """The `<small>` beside the character's name, or nothing.

    On the Chinese pages it is the canonical English name, which is what the
    player sees in-game and what every frame-data site uses. The English
    pages have nothing to put there: `canonical` would print `Jin Kazama`
    twice, and 风间仁 is a string an English reader cannot use.
    """
    return "" if locale == "en" else config["canonical"]


DESCRIPTION_LIMIT = 160


def description_stances(
    stances: OrderedDict, translation: dict, locale: str, keep: int = 3
) -> str:
    """The stance names a meta description can afford, in this locale.

    Back-turned sections are skipped -- every character has a back, so it
    tells a searcher nothing -- and Wavu's alternates (`Beast Step/Crouch
    Dash`) keep their first name.
    """
    names = []
    for section in stances:
        head = section.split(" ", 1)[0]
        if head == "BT" or section.casefold().startswith("back turned"):
            continue
        label = translation.get("section_names", {}).get(section, section)
        label = label.split("/", 1)[0].strip()
        if locale != "en":
            # 野兽步与蹲冲招式 -> 野兽步与蹲冲: the template already says 架势
            label = label.removesuffix("招式")
        if label and label not in names:
            names.append(label)
    names = names[:keep]
    if locale == "en":
        return names[0] if len(names) == 1 else (
            ", ".join(names[:-1]) + " and " + names[-1] if names else ""
        )
    return "、".join(names)


def page_description_for(
    s: dict,
    names: dict,
    *,
    moves: int,
    throws: bool,
    stances: OrderedDict,
    translation: dict,
    locale: str,
    heat: bool,
    ten: bool,
    combos: int,
) -> str:
    """Meta description built from what this page actually carries.

    Bing flagged the one-line template as too short (under ~100 characters
    for the short names: 金, 熊, 雷欧) and every page read the same apart from
    the name. This says how many moves, which stances, whether there is a
    ten-string and how many combo routes -- and nothing the page lacks. Parts
    fall away in a fixed order until the whole fits in 160 characters.
    """
    lead = s["descLead"].format(moves=moves, **names)
    tail = s["descTail"].format(**names)
    keep_stances = 1 if locale == "en" else 3
    optional = {
        "throws": throws,
        "heat": heat,
        "ten": ten,
        "combos": combos > 0,
        "stances": bool(description_stances(stances, translation, locale)),
    }
    with_tail = True

    def build() -> str:
        parts = []
        if optional["throws"]:
            parts.append(s["descThrows"])
        if optional["stances"]:
            label = description_stances(stances, translation, locale, keep_stances)
            parts.append(s["descStances"].format(value=label))
        if optional["heat"]:
            parts.append(s["descHeat"])
        if optional["ten"]:
            parts.append(s["descTen"])
        if optional["combos"]:
            parts.append(s["descCombo"] if combos == 1 else s["descCombos"].format(count=combos))
        return lead + "".join(parts) + s["descClose"] + (tail if with_tail else "")

    text = build()
    # least distinctive first: every page has Heat moves and throws
    drops = ["heat", "throws"]
    drops += [f"stances-{n}" for n in range(keep_stances - 1, 0, -1)]
    for drop in (*drops, "ten", "stances", "combos", "tail"):
        if len(text) <= DESCRIPTION_LIMIT:
            break
        if drop == "tail":
            with_tail = False
        elif drop.startswith("stances-"):
            keep_stances = int(drop[-1])
        else:
            optional[drop] = False
        text = build()
    return text


def stance_links(stances: OrderedDict, translation: dict) -> str:
    """Use the same order as render_stance_matrix, including on mobile."""
    chips = []
    for index, section in enumerate(stances, start=1):
        label = translation["section_names"][section]
        head = section.split(" ", 1)[0].strip()
        if re.fullmatch(r"[A-Z0-9]{2,5}", head) and head.casefold() != label.casefold():
            label += " " + head
        chips.append(f'<a href="#stance-{index}">{escape(label)}</a>')
    return " · ".join(chips)


def build_page(
    key: str,
    config: dict,
    component_css: str,
    locale: str = DEFAULT_LOCALE,
) -> str:
    s = strings(locale)
    source = load_json(TOOLS / "source" / f"{key}.json")
    simplified = load_json(TOOLS / "source" / f"{key}_zh.json")
    combos = load_json(TOOLS / "source" / f"{key}_combos.json")
    validate_metadata(key, config, [source, simplified, combos])
    validate_translation(source, simplified)
    validate_damage_fields(key, source)
    validate_combo_annotations(combos)
    resolver = StartupResolver(source["moves"])
    # the Simplified snapshot stays the source of truth; every locale is
    # derived from it here rather than kept as its own corpus
    translation = localized_vocabulary(key, source, simplified, s, locale)

    records = record_ids(source["moves"])
    throws, attacks, stances, heat, ten_strings = partition_records(records, config)
    sections = (
        render_sheet_section(
            "throws",
            s["secThrows"],
            s["secThrowsAlt"],
            throws,
            translation,
            resolver,
            config,
            "throw",
            s,
            split=True,
        )
        + render_sheet_section(
            "attacks",
            s["secAttacks"],
            s["secAttacksAlt"],
            attacks,
            translation,
            resolver,
            config,
            "move",
            s,
            split=True,
        )
        + (
            '<section class="sheet-section keep" id="stances">'
            + render_stance_matrix(stances, translation, resolver, config, s)
            + "</section>"
            if stances
            else ""
        )
        + render_system_sections(
            heat, ten_strings, translation, resolver, config, s
        )
    )
    combo_html, combo_count = render_combos(
        combos,
        config["css_class"],
        {
            **translation.get("stance_names", {}),
            **combo_stance_aliases(key, locale),
        },
        s,
        # combo starters name moves in English; the Chinese builds swap those
        # for the curated Chinese names, the English build leaves them alone
        {} if locale == "en" else build_english_name_map(source, simplified),
    )
    marker_note = combo_marker_note(combos, s, notation_for(locale))
    frame_count = sum(
        resolver.resolve(move["command"], move.get("startup", "")) != "—"
        for move in source["moves"]
    )
    move_count = len(source["moves"])
    visible_move_count = move_count - len(ten_strings) + len(
        ten_string_leaves(ten_strings)
    )
    collapsed_note = (
        s["legendCollapsed"].format(count=len(ten_strings))
        if len(ten_strings) > 1
        else ""
    )
    movelist_url = source["source_url"]
    combos_url = combos["source_url"]
    boot_script = """<script>(function(){try{var t=localStorage.getItem('tk-theme');if(t!=='light')document.documentElement.classList.add('dark')}catch(_){document.documentElement.classList.add('dark')}})();</script>"""
    display = display_name(config, locale)
    # empty on English, where there is no other-language name worth printing
    secondary = secondary_name(config, locale)
    secondary_html = f"<small>{escape(secondary)}</small>" if secondary else ""
    locale_control = render_locale_control(locale, config["filename"], s)
    # the reveal bar upper-cases a Latin name; upper() on Chinese is a no-op
    secondary_bar = (
        f"<small>{escape(secondary.upper())}</small>" if secondary else ""
    )
    alternates = alternate_links(config["filename"])
    names = {"display": display, "canonical": config["canonical"]}
    page_title = s["titleTemplate"].format(**names)
    page_description = page_description_for(
        s,
        names,
        moves=visible_move_count,
        throws=bool(throws),
        stances=stances,
        translation=translation,
        locale=locale,
        heat=bool(heat),
        ten=bool(ten_strings),
        combos=combo_count,
    )
    page_url = public_url(locale, config["filename"])
    avatar_slug = config["filename"].removesuffix("_tk8_movelist.html")
    og_image = f"https://tekken8movelist.github.io/avatars/{avatar_slug}.png"
    profile = localized_profile(key)
    if locale == "en":
        # tekken.com's own wording, not a round trip out of the Chinese table
        country, style = profile["country_en"], profile["style_en"]
    elif locale == "hant":
        country, style = convert(profile["country_zh"]), convert(profile["style_zh"])
    else:
        country, style = profile["country_zh"], profile["style_zh"]
    bio_rows = "".join(
        f"<div><dt>{label}</dt><dd>{escape(value)}</dd></div>"
        for label, value in (
            (s["bioCountry"], country),
            (s["bioStyle"], style),
        )
        if value
    )
    if stances:
        bio_rows += (
            f'<div><dt>{s["bioStances"]}</dt>'
            f'<dd>{stance_links(stances, translation)}</dd></div>'
        )
    header_bio = f'<dl class="hdrbio">{bio_rows}</dl>' if bio_rows else ""
    hero = (
        f'<div class="hero"><img src="{asset_href(locale, f"avatars/{avatar_slug}.webp")}" '
        f'alt="{escape(display, quote=True)}{s["heroAltSuffix"]}" '
        f'decoding="async"></div>'
    )
    json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": page_title,
            "description": page_description,
            "url": page_url,
            "inLanguage": LOCALES[locale]["lang"],
            # one site, one name, at the root of the host -- whichever
            # locale this page is in (tools/site_identity.py)
            "isPartOf": website_node(),
            "breadcrumb": {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": s["breadcrumbHome"],
                        "item": public_url(locale, "index.html"),
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": s["breadcrumbPageTemplate"].format(**names),
                        "item": page_url,
                    },
                ],
            },
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    intro = escape(
        s["introPrimaryTemplate"].format(
            moves=visible_move_count, count=combo_count, **names
        )
    )
    intro_alt = s["introSecondaryTemplate"].format(**names).strip()
    if intro_alt:
        intro += f'<span class="en">{escape(intro_alt)}</span>'
    body_class = LOCALES[locale]["body_class"]
    html_attrs = f'lang="{LOCALES[locale]["lang"]}"' + (
        f' class="{body_class}"' if body_class else ""
    )
    legend_top = (
        f'<b>{s["legendJudgementLabel"]}</b><span>{s["legendJudgement"]}</span>'
        f'<b>{s["legendStartupLabel"]}</b><span>{s["legendStartup"]}</span>'
        f'<span class="lgcount">'
        + s["legendCount"].format(
            moves=move_count,
            visible=visible_move_count,
            frames=frame_count,
            collapsed=collapsed_note,
        )
        + "</span>"
    )
    # Only English has names the project wrote itself, and the reader needs to
    # be told once what the italics mean -- the alternative is a badge on every
    # such row, which is noise on a fifth of the table.
    if s["legendRefNames"]:
        legend_top += f'<span class="lgref">{s["legendRefNames"]}</span>'
    legend_gfx = (
        f'<b>{s["legendGfxLabel"]}</b>　'
        '<span class="tk-in tk-sm"><span class="tk-b">'
        "<i>1</i><i>2</i><i>3</i><i>4</i></span></span> "
        f'{s["legendGrid"]}　'
        '<span class="tk-in tk-sm"><span class="tk-dir f"></span></span>'
        f'{s["legendTap"]}　'
        '<span class="tk-in tk-sm"><span class="tk-dir f hold"></span></span>'
        f'{s["legendHold"]}　'
        '<span class="tk-in tk-sm"><span class="tk-n">N</span></span>'
        f'{s["legendNeutral"]}　'
        '<span class="tk-in tk-sm"><span class="tk-state">'
        f'{s["legendStanceChip"]}</span></span>{s["legendStance"]}　|　'
        f'<b>{s["legendSepLabel"]}</b>　{s["legendSeps"]}　'
        f'<span class="tk-tbang">T!</span> {s["legendTornado"]}'
    )
    footer_sources = (
        f'{s["footSource"]}<a href="{escape(movelist_url, quote=True)}">'
        f'{s["footSourceLink"]}</a> · '
        f'{s["footCombos"]}<a href="{escape(combos_url, quote=True)}">'
        f'{s["footCombosLink"]}</a> · '
        f'{s["footProfile"]}<a href="https://tekken.com/fighters/">'
        f'{s["footOfficial"]}</a> · {s["footNote"]}'
    )
    html = f"""<!doctype html>
<html {html_attrs}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(page_title)}</title>
<meta name="description" content="{escape(page_description, quote=True)}">
{icon_links(asset_href(locale, ""))}<link rel="canonical" href="{page_url}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:locale" content="{LOCALES[locale]["og"]}">
<meta property="og:site_name" content="{escape(SITE_NAME, quote=True)}">
<meta property="og:title" content="{escape(page_title, quote=True)}">
<meta property="og:description" content="{escape(page_description, quote=True)}">
<meta property="og:url" content="{page_url}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="512">
<meta property="og:image:height" content="512">
<meta property="og:image:alt" content="{escape(s["ogImageAltTemplate"].format(**names), quote=True)}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{escape(page_title, quote=True)}">
<meta name="twitter:description" content="{escape(page_description, quote=True)}">
<meta name="twitter:image" content="{og_image}">
<script type="application/ld+json">{json_ld}</script>
{boot_script}
<style>{PAGE_CSS}</style>
<style id="tk-notation">{strip_css_comments(component_css)}</style>
</head>
<body style="--accent:{config['accent']};--accent-ink:{config['accent_ink']};--accent-band:{band_color(config['accent'], config['accent_ink'])}">
<nav class="revealbar" aria-label="{escape(s["quickNav"], quote=True)}"><a href="./" data-home aria-label="{escape(s["crumbAria"], quote=True)}"><span aria-hidden="true">←</span> {s["crumbShort"]}</a><b>{escape(display)}{secondary_bar}</b></nav>
<header id="top">
{hero}
  <div class="hdrmain">
    <div class="hdrtop">
      <a class="home" href="./" data-home aria-label="{escape(s["crumbAria"], quote=True)}"><span aria-hidden="true">←</span>{s["crumb"]}</a>
      {locale_control}
    </div>
    <div class="hdrtop hdrtop2">
      <div class="hdrctl">
        <div class="ntgl" id="thgl" aria-label="{escape(s["themeAria"], quote=True)}">{s["themeLabel"]}<span class="seg"><button type="button" id="thd" class="on" aria-pressed="true">{s["themeDark"]}</button><button type="button" id="thl" aria-pressed="false">{s["themeLight"]}</button></span></div>
        <div class="ntgl" id="ntgl" aria-label="{escape(s["notationAria"], quote=True)}">{s["notationLabel"]}<span class="seg"><button type="button" id="ng" class="on" aria-pressed="true">{s["ntGfx"]}</button><button type="button" id="nn" aria-pressed="false">{s["ntNn"]}</button><button type="button" id="nt" aria-pressed="false">{s["ntTxt"]}</button></span></div>
        {pad_switch(s)}
        {column_switch(s)}
      </div>
    </div>
    <h1>{escape(display)}{secondary_html}<span class="hsub">{s["pageKind"]}</span></h1>
    {header_bio}
  </div>
</header>
<div class="legend">
  <div class="lgtop">{legend_top}</div>
  <div class="lgsub fd-only">{s["legendFrames"]}</div>
  <div class="lgsub txt-only">{s["legendKeys"]}</div>
  <div class="lgsub gfx-only">{legend_gfx}</div>
  {pad_legend(s)}
</div>
<main>
  <div id="movelist" data-source-record-count="{move_count}" data-visible-record-count="{visible_move_count}">{sections}</div>
  <section class="tipsPage" id="combos">
    <header><h2>{s["secTips"]}<small>{escape(display)}{s["secTipsSub"]}</small></h2></header>
    <div class="legend">{s["comboNote"].format(count=combo_count)}{marker_note}</div>
    {combo_html}
    <footer id="sources"><p class="page-intro">{intro}</p>{footer_sources}{render_roster(config["filename"], locale, s["rosterLabel"])}</footer>
  </section>
</main>
<script>{PAGE_SCRIPT}</script>
</body>
</html>
"""
    return inject_cloudflare_web_analytics(
        with_guide(html, locale), CLOUDFLARE_WEB_ANALYTICS_TOKEN
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, default=SITE, help="directory for generated HTML"
    )
    parser.add_argument(
        "--character", choices=list(CHARACTERS), help="build one character only"
    )
    parser.add_argument(
        "--locale", choices=list(LOCALES), help="build one locale only"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    component_css = (
        ROOT / "design" / "notation-wireframe" / "tekken-input-notation.css"
    ).read_text(encoding="utf-8")
    selected = [args.character] if args.character else list(CHARACTERS)
    locales = [args.locale] if args.locale else list(LOCALES)
    for locale in locales:
        directory = LOCALES[locale]["dir"]
        destination_dir = args.output_dir / directory if directory else args.output_dir
        destination_dir.mkdir(parents=True, exist_ok=True)
        for key in selected:
            config = CHARACTERS[key]
            html = build_page(key, config, component_css, locale)
            write_if_changed(destination_dir / config["filename"], html)
        print(f"built {locale}: {len(selected)} pages -> {destination_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
