"""Index attack rows and their strictly comparable one-step continuations."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from compare_data import SITE, SUFFIX, attack_rows, command_text, read_attack
from locales import LOCALES


STEP = r"(?:(?:[ud][fb]?|[fb])\+)?[1-4](?:\+[1-4])*"
PLAIN = re.compile(STEP + r"(?:," + STEP + r")*")
BLOCK = re.compile(r"[+-]?\d+(?:~[+-]?\d+)?")
HEIGHT = {"High": "H", "Mid": "M", "Low": "L", "H": "H", "M": "M", "L": "L"}


def normalize(command: str) -> str:
    """Normalize directional slashes and Panda's d3, preserving holds and states."""
    token = re.sub(r"([ud])/([fb])", r"\1\2", command.strip().replace(" ", ""))
    return re.sub(r"^([ud][fb]?|[fb])([1-4])$", r"\1+\2", token)


def hit_shape(level: str, command: str = "") -> str:
    """A partial sequence must not match a shorter high/mid/low search."""
    tokens = level.split("/")
    # A spaced slash separates alternative commands, unlike a diagonal d/f.
    # Their levels cannot be read as successive hits.
    if len(tokens) > 1 and re.search(r"\s/\s", command):
        return "?"
    if any(token not in HEIGHT for token in tokens):
        return "?"
    return "".join(HEIGHT[token] for token in tokens)


def _sheet(path: Path) -> list[dict]:
    rows = []
    for row, _, anchor in attack_rows(path.read_text(encoding="utf-8")):
        cells = read_attack(row[0])
        command = command_text(row[0])
        rows.append({
            **cells, "cmd": normalize(command), "anchor": anchor,
            "shape": hit_shape(cells["level"], command),
        })
    if not rows:
        raise ValueError(f"{path}: no attack rows")
    return rows


def load_strings(locale: str, site: Path = SITE) -> dict[str, list[dict]]:
    """Use English command and level notation, with names from the reader's sheet."""
    tree = site / LOCALES[locale]["dir"]
    english = site / LOCALES["en"]["dir"]
    files = sorted(p.name for p in english.glob(f"*{SUFFIX}"))
    if not files or set(files) != {p.name for p in tree.glob(f"*{SUFFIX}")}:
        raise ValueError(f"{locale}: missing or mismatched fighter pages")
    fighters = {}
    for filename in files:
        canonical = _sheet(english / filename)
        local = canonical if tree == english else _sheet(tree / filename)
        if len(canonical) != len(local):
            raise ValueError(f"{locale}/{filename}: attack counts differ")
        moves = []
        for source, translated in zip(canonical, local):
            # Legacy commands may contain translated conditions. Only the English
            # notation decides eligibility, never a guessed reverse translation.
            for key in ("anchor", "start", "block", "hit", "ch", "damage"):
                if source[key] != translated[key]:
                    raise ValueError(f"{locale}/{filename}#{source['anchor']}: {key} differs")
            if PLAIN.fullmatch(source["cmd"]) and source["cmd"] != translated["cmd"]:
                raise ValueError(f"{locale}/{filename}#{source['anchor']}: command differs")
            moves.append({
                "cmd": source["cmd"],
                "shape": source["shape"],
                "level": translated["level"],
                "block": source["block"],
                "name": translated["name"],
                "anchor": source["anchor"],
            })
        fighters[filename.removesuffix(SUFFIX)] = moves
    return fighters


def _eligible(row: dict) -> bool:
    # A single input can hit more than once. Do not assign one level per
    # button unless the number of levels agrees with the number of steps.
    cmd, shape = row["cmd"], row["shape"]
    return bool(
        PLAIN.fullmatch(cmd)
        and shape and re.fullmatch("[HML]+", shape)
        and len(shape) == cmd.count(",") + 1
        and BLOCK.fullmatch(row["block"])
    )


def _branches(moves: list[dict]) -> list[dict]:
    counts = Counter(row["cmd"] for row in moves)
    unique = {row["cmd"]: row for row in moves if counts[row["cmd"]] == 1}
    families = defaultdict(list)
    for row in moves:
        prefix, separator, _ = row["cmd"].rpartition(",")
        if separator:
            families[prefix].append(row)

    branches = []
    for prefix, family in families.items():
        children = [r for r in family if r["cmd"] in unique and _eligible(r)]
        if len(children) < 2:
            continue
        pattern = children[0]["shape"][:-1]
        if any(r["shape"][:-1] != pattern for r in children):
            continue
        final = {r["shape"][-1] for r in children}
        if len(final) < 2:
            continue
        parent = unique.get(prefix)
        branches.append({
            "cmd": prefix,
            "pattern": pattern,
            "endings": "".join(level for level in "HML" if level in final),
            "stop": parent["block"] if parent else None,
            "valid": bool(parent and parent["shape"] == pattern and _eligible(parent)),
            "children": children,
            "more": [r for r in family if r not in children],
        })
    return sorted(branches, key=lambda b: (len(b["pattern"]), b["cmd"]))


def load_branches(rows: dict[str, list[dict]]) -> dict[str, list[dict]]:
    """Preserve direct children in sheet order, including excluded rows in more."""
    return {slug: _branches(moves) for slug, moves in rows.items()}
