"""The comparison index must point back to the same rows in all three sheets."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from compare_data import SUFFIX, add_anchors, load_data, read_attack, strip_anchors  # noqa: E402
from locales import LOCALES  # noqa: E402

SITE = TOOLS.parent / "docs"


class AttackExtractionTests(unittest.TestCase):
    def test_only_whole_unmodified_inputs_get_single_button_ids(self) -> None:
        def row(command: str) -> str:
            return (
                '<tr><td class="name">Attack</td>'
                f'<td class="cmd"><span class="cmd-txt">{command}</span></td></tr>'
            )

        other = '<section id="throws">' + row("df+2") + "</section>"
        markup = other + '<section id="attacks">' + "".join(row(c) for c in (
            "1", "DF+2", "d/f+2", "df+2,1", "H.df+2", "d3", "df+2", "f+2*",
            "1+2", "WS.2", "uf+2~F", "u/f", "F+1", "FC.df+1", "df+2+3",
        )) + "</section>"
        marked = add_anchors(markup)
        anchors = re.findall(r'<tr id="([^"]+)"', marked)
        self.assertEqual(len(anchors), 15)
        self.assertEqual(len(set(anchors)), 15)
        self.assertEqual([a for a in anchors if a.startswith("attack-")],
                         ["attack-1", "attack-df2", "attack-d3", "attack-df2-2"])
        self.assertEqual(sum(a.startswith("string-") for a in anchors), 11)
        self.assertTrue(marked.startswith(other))
        self.assertEqual(add_anchors(marked), marked)
        self.assertEqual(strip_anchors(marked), markup)

    def test_string_ids_survive_translation_and_inserting_an_unrelated_row(self) -> None:
        def mark(*rows: str) -> list[str]:
            section = '<section id="attacks">' + "".join(rows) + "</section>"
            return re.findall(r'<tr id="([^"]+)"', add_anchors(section))

        def row(command: str, label: str) -> str:
            return (
                f'<tr><td class="name">{label}</td><td class="cmd">'
                f'<span class="cmd-gfx"><span class="tk-state">{label}</span>'
                '<span class="tk-b"><i class="on">1</i><i>2</i><i>3</i><i>4</i></span></span>'
                f'<span class="cmd-txt">{command}</span></td></tr>'
            )

        first = row("WS 1", "WS")
        translated = row("起身中 1", "起身中")
        unrelated = '<tr><td class="name">Test</td><td class="cmd">df+1,2</td></tr>'
        self.assertEqual(mark(first), mark(translated))
        self.assertEqual(mark(first)[0], mark(unrelated, translated)[1])
        self.assertNotEqual(*mark(first, row("FC 1", "FC")))
        with self.assertRaisesRegex(ValueError, "already has id"):
            mark(first.replace("<tr>", '<tr id="unrelated">'))

    def test_titles_expand_only_their_own_value(self) -> None:
        row = (
            '<tr><td class="name"><span class="refname" title="Attribution">'
            'A &amp; B</span><span class="tag heat">Heat</span></td>'
            '<td class="fr" title="i15 (hold)">i15</td>'
            '<td class="dmg" title="20 (38)">20(38)</td>'
            '<td class="rng"><span title="Mid (hits grounded)">Mid</span></td>'
            '<td class="blk punish"><i class="adl">Block</i>-13~<wbr>-11</td>'
            '<td class="ohit" title="+14d (-3) FDFA"><i class="adl">Hit</i>+14d…'
            '<span class="adch" title="+28a (+18)"><b>CH</b> +28a…</span></td></tr>'
        )
        self.assertEqual(read_attack(row), {
            "name": "A & B", "level": "Mid", "damage": "20 (38)", "start": "i15 (hold)",
            "block": "-13~-11", "hit": "+14d (-3) FDFA", "ch": "+28a (+18)",
        })
        with self.assertRaisesRegex(ValueError, "missing attack cells"):
            read_attack(row.replace('class="fr"', 'class="other"'))


class PublishedAttackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = {code: load_data(code, SITE) for code in LOCALES}

    def test_every_language_preserves_all_inputs_and_variants(self) -> None:
        baseline = self.data["hans"]
        self.assertEqual(len(baseline), 43)
        self.assertEqual(sum(map(len, baseline.values())), 1114)
        self.assertEqual(sum(len(rs) for x in baseline.values() for rs in x.values()), 1119)
        self.assertEqual(
            {(slug, key) for slug, x in baseline.items() for key, rs in x.items() if len(rs) > 1},
            {("fahkumram", "d+2"), ("jack", "3"), ("king", "d+1"),
             ("leroy", "f+3"), ("steve", "db+2")},
        )
        for code, fighters in self.data.items():
            self.assertEqual(fighters.keys(), baseline.keys())
            for slug, moves in fighters.items():
                with self.subTest(locale=code, fighter=slug):
                    self.assertEqual(moves.keys(), baseline[slug].keys())
                    self.assertEqual(len(moves["df+2"]), 1)
                    for key, records in moves.items():
                        self.assertEqual(len(records), len(baseline[slug][key]))
                        for record, original in zip(records, baseline[slug][key]):
                            for field in ("start", "block", "hit", "ch", "damage", "anchor"):
                                self.assertEqual(record[field], original[field], (key, field))
                            self.assertTrue(record["name"] and record["level"])

    def test_named_examples_distinguish_missing_data_from_counter_hits(self) -> None:
        data = self.data["en"]
        # The 23 damage Somersault Kick is a hold (UF+4), not a second tap.
        self.assertEqual([r["damage"] for r in data["law"]["uf+4"]], ["14"])
        self.assertEqual(data["panda"]["d+3"][0]["anchor"], "attack-d3")
        self.assertEqual(data["rogerjr"]["uf+4"][0]["hit"], "+32a (+22)")
        self.assertEqual(data["paul"]["db+2"][0]["hit"], "+14d (-3) FDFA")
        self.assertEqual(data["king"]["df+2"][0]["ch"], "—")
        self.assertEqual(data["kazuya"]["df+2"][0]["hit"], "+5")
        self.assertEqual(data["kazuya"]["df+2"][0]["ch"], "+59a")

    def test_every_row_link_and_fighter_handoff_is_static_and_local(self) -> None:
        for code, fighters in self.data.items():
            for slug, moves in fighters.items():
                with self.subTest(locale=code, fighter=slug):
                    page = SITE / LOCALES[code]["dir"] / (slug + SUFFIX)
                    html = page.read_text(encoding="utf-8")
                    expected = [r["anchor"] for rows in moves.values() for r in rows]
                    self.assertCountEqual(re.findall(r'<tr id="(attack-[^"]+)"', html), expected)
                    self.assertEqual(len(set(expected)), len(expected))
                    self.assertEqual(add_anchors(strip_anchors(html)), html)
                    links = re.findall(r'<a [^>]*data-tool="switch"[^>]*>', html)
                    self.assertEqual(len(links), 2)
                    self.assertEqual(sum('data-entry="fighter"' in a for a in links), 1)
                    self.assertEqual(sum('data-entry="finder"' in a for a in links), 1)
                    for link in links:
                        self.assertIn(f'href="switch-lab.html#from={slug}"', link)
