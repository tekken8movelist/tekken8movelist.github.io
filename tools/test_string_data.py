"""Data and row-link contracts for String Map and hit-level lookup."""

from __future__ import annotations

import re
import sys
import unittest
from collections import Counter
from pathlib import Path
from statistics import median

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from compare_data import ATTACKS, ROW, SITE, SUFFIX, read_attack  # noqa: E402
from locales import LOCALES  # noqa: E402
from string_data import hit_shape, load_branches, load_strings, normalize  # noqa: E402


class BranchRulesTest(unittest.TestCase):
    def test_input_and_level_normalization_is_conservative(self) -> None:
        self.assertEqual(normalize("d/f+2, 1+2"), "df+2,1+2")
        self.assertEqual(normalize("d3"), "d+3")
        self.assertEqual(normalize("H.df+2, 4~3*~B"), "H.df+2,4~3*~B")
        self.assertNotEqual(normalize("U/F+4"), normalize("u/f+4"))
        self.assertNotEqual(normalize("1+2"), normalize("1,2"))
        self.assertEqual(hit_shape("High/Mid/Low"), "HML")
        self.assertEqual(hit_shape("M/H/H/L"), "MHHL")
        self.assertEqual(hit_shape("Mid/Low", "d/f+1,3"), "ML")
        self.assertEqual(hit_shape("Mid/Low", "1 / 3"), "?")
        for raw in ("Mid!", "Mid/Throw", "Low/Sp. low", "H/M/T", "Low/", "—", ""):
            self.assertEqual(hit_shape(raw), "?", raw)

    def test_uncertain_siblings_are_kept_out_of_the_comparison(self) -> None:
        rows = [
            {"cmd": cmd, "shape": shape, "block": block}
            for cmd, shape, block in (
                ("1", "H", "-4c"),
                ("1,1", "HH", "-3"),
                ("1,2", "HM", "-9~-4"),
                ("1,3", "HL", "-12"),
                ("1,3", "HL", "-16"),
                ("1,4", "HHL", "-15"),
                ("1,1+2", "HL", "+0c"),
                ("1,4~3", "HL", "-3"),
                ("1,DF+2", "HL", "-8"),
                ("1,2,1", "HML", "-2"),
            )
        ]
        group, = load_branches({"example": rows})["example"]
        self.assertEqual(group["cmd"], "1")
        self.assertEqual(group["pattern"], "H")
        self.assertEqual(group["endings"], "HM")
        self.assertEqual(group["stop"], "-4c")
        self.assertFalse(group["valid"])
        self.assertEqual(group["children"], rows[1:3])
        self.assertEqual(group["more"], rows[3:-1])
        self.assertIs(group["children"][0], rows[1])
        self.assertIs(group["more"][0], rows[3])
        rows[2]["shape"] = "MM"
        self.assertEqual(load_branches({"example": rows})["example"], [])


class PublishedStringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.localized = {locale: load_strings(locale, SITE) for locale in LOCALES}
        cls.rows = cls.localized["en"]
        cls.branches = load_branches(cls.rows)

    def test_every_attack_has_a_localized_name_and_unique_row_target(self) -> None:
        self.assertEqual(len(self.rows), 43)
        self.assertEqual(sum(map(len, self.rows.values())), 4343)
        for locale, fighters in self.localized.items():
            self.assertEqual(fighters.keys(), self.rows.keys())
            tree = SITE / LOCALES[locale]["dir"]
            for slug, entries in fighters.items():
                with self.subTest(locale=locale, fighter=slug):
                    text = (tree / (slug + SUFFIX)).read_text(encoding="utf-8")
                    section = ATTACKS.search(text)[1]
                    published = [row for row in ROW.findall(section) if '<td class="name">' in row]
                    self.assertEqual(len(entries), section.count('<td class="name">'))
                    self.assertEqual(len(published), len(entries))
                    anchors = [row["anchor"] for row in entries]
                    self.assertEqual(len(set(anchors)), len(entries))
                    self.assertEqual(re.findall(r'<tr id="((?:attack|string)-[^"]+)"', text), anchors)
                    self.assertEqual(len(entries), len(self.rows[slug]))
                    for markup, entry, original in zip(published, entries, self.rows[slug]):
                        self.assertTrue(markup.startswith(f'<tr id="{entry["anchor"]}"'))
                        cells = read_attack(markup)
                        self.assertEqual(entry["name"], cells["name"])
                        self.assertEqual(entry["level"], cells["level"])
                        self.assertEqual(entry["block"], cells["block"])
                        for key in ("anchor", "cmd", "shape", "block"):
                            self.assertEqual(entry[key], original[key])

    def test_ordinary_hit_lookup_preserves_multi_hit_buttons_and_long_plain_text(self) -> None:
        rows = [r for group in self.rows.values() for r in group]
        self.assertEqual(sum(r["shape"] == "?" for r in rows), 527)
        self.assertEqual(sum(r["shape"] in ("H", "M", "L") for r in rows), 2043)
        self.assertEqual(sum(len(r["shape"]) == 2 for r in rows), 1137)
        self.assertEqual(sum(r["anchor"].startswith("string-") for r in rows), 3224)
        self.assertTrue(any(r["cmd"] == "df+2" and r["shape"] == "MM" for r in self.rows["clive"]))
        self.assertTrue(any(r["cmd"] == "ub+1+2,1,2,1,2,1,2,1,2,1,4" for r in self.rows["bryan"]))
        self.assertTrue(any(r["cmd"] == "U/F+4" and r["block"] == "-17" for r in self.rows["law"]))
        self.assertEqual(
            [(r["cmd"], r["block"]) for r in self.rows["law"] if r["shape"] == "ML"],
            [("df+1,3", "-16"), ("b+2,3", "-12")],
        )

    def test_kunimitsu_mus_alternatives_are_two_distinct_single_hits(self) -> None:
        for locale, fighters in self.localized.items():
            with self.subTest(locale=locale):
                rows = fighters["kunimitsu"]
                self.assertNotIn("MUS2/4", {r["cmd"] for r in rows})
                moves = [r for r in rows if r["cmd"] in ("MUS.2", "MUS.4")]
                self.assertEqual(
                    [(r["cmd"], r["shape"], r["block"]) for r in moves],
                    [("MUS.2", "L", "-18"), ("MUS.4", "M", "-14")],
                )
                self.assertEqual(len({r["anchor"] for r in moves}), 2)
                self.assertTrue(all(r["anchor"].startswith("string-") for r in moves))
                kick, = [r for r in fighters["law"] if r["cmd"] == "U/F+4,3"]
                self.assertEqual(kick["shape"], "MM")

    def test_two_hit_lookup_does_not_collapse_unrelated_candidates(self) -> None:
        pairs = {}
        for slug, rows in self.rows.items():
            for row in rows:
                if len(row["shape"]) == 2 and re.fullmatch(r"[+-]?\d+", row["block"]):
                    record = (slug, row["shape"], int(row["block"]))
                    self.assertEqual(pairs.setdefault((slug, row["cmd"]), record), record)
        self.assertEqual(len(pairs), 991)
        for depth, expected in [(1, 25), (2, 6), (3, 1)]:
            counts = Counter(v[:depth] for v in pairs.values())
            self.assertEqual(median(counts[v[:depth]] for v in pairs.values()), expected)
        self.assertEqual(sum(n == 1 for n in Counter(pairs.values()).values()), 689)

    def test_split_families_have_consistent_prefixes_and_complete_children(self) -> None:
        groups = [g for members in self.branches.values() for g in members]
        self.assertEqual(len(self.branches), 43)
        self.assertTrue(all(self.branches.values()))
        self.assertEqual(len(groups), 204)
        self.assertEqual(
            Counter(g["endings"] for g in groups),
            {"HM": 157, "HL": 20, "ML": 18, "HML": 9},
        )
        self.assertEqual(sum(g["valid"] for g in groups), 197)
        self.assertEqual(sum(len(g["children"]) for g in groups), 460)
        self.assertEqual(sum(bool(g["more"]) for g in groups), 17)
        self.assertEqual(sum(len(g["more"]) for g in groups), 35)
        for slug, members in self.branches.items():
            for group in members:
                prefix = group["cmd"]
                with self.subTest(slug=slug, cmd=prefix):
                    family = [r for r in self.rows[slug] if r["cmd"].rpartition(",")[:2] == (prefix, ",")]
                    self.assertCountEqual(group["children"] + group["more"], family)
                    for child in group["children"]:
                        self.assertEqual(child["shape"][:-1], group["pattern"])
                        self.assertIn(child["shape"][-1], group["endings"])
                        self.assertEqual(child["cmd"].count(",") + 1, len(child["shape"]))

    def test_named_branch_examples_preserve_stops_suffixes_and_parallel_endings(self) -> None:
        def branch(slug, cmd):
            item, = [row for row in self.branches[slug] if row["cmd"] == cmd]
            return item

        law = branch("law", "b+2,3")
        self.assertEqual((law["pattern"], law["stop"], law["endings"]), ("ML", "-12", "ML"))
        self.assertEqual(
            [(r["cmd"], r["block"]) for r in law["children"]],
            [("b+2,3,4", "-7"), ("b+2,3,d+4", "-37")],
        )
        self.assertEqual(
            [r["block"] for r in branch("jin", "1,2")["children"] if r["shape"] == "HHM"],
            ["-16", "+0"],
        )
        self.assertEqual([r["block"] for r in branch("kazuya", "df+1")["more"]], ["+0c"])
        self.assertEqual(branch("asuka", "b+2")["stop"], "-4c")
        self.assertFalse(branch("asuka", "b+2")["valid"])
        self.assertIsNone(branch("clive", "1")["stop"])
        self.assertFalse(branch("clive", "1")["valid"])


if __name__ == "__main__":
    unittest.main()
