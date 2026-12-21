# -*- coding: utf-8 -*-
"""Shared knowledge about the hub's localisable slots.

`docs/index.html` stays hand-maintained -- AGENTS.md allows editing it directly
and it carries the flux effect, the card grid and the whole design system. So
rather than templating it, the two other locales are *derived* from it, and
this module is the single description of what "derived" means: which slots
carry copy, and what each locale puts in them.

Kept apart from build_hub.py so the augment step (which edits the authored
Simplified page in place) and the derive step (which writes the other two) read
the same table.
"""

from __future__ import annotations

import re
import sys
from html import escape, unescape
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from locales import LOCALES, asset_href, page_href, strings, with_alternate_links  # noqa: E402

SITE = TOOLS.parent / "docs"
HUB = SITE / "index.html"

# Group headings. The Chinese builds read as an English kicker over a Chinese
# title; English cannot repeat itself there, so the kicker takes the roster tag
# and the title takes the plain name -- the pair still says two things.
GROUP_HEADINGS = {
    "Core Roster": {
        "hans": ("Core Roster", "核心阵容", "{n} 名"),
        "hant": ("Core Roster", "核心陣容", "{n} 名"),
        "en": ("Base Game", "Core Roster", "{n} fighters"),
    },
    "Season 1": {
        "hans": ("Season 1", "第1季 DLC", "{n} 名"),
        "hant": ("Season 1", "第1季 DLC", "{n} 名"),
        "en": ("DLC", "Season 1", "{n} fighters"),
    },
    "Season 2": {
        "hans": ("Season 2", "第2季 DLC", "{n} 名"),
        "hant": ("Season 2", "第2季 DLC", "{n} 名"),
        "en": ("DLC", "Season 2", "{n} fighters"),
    },
    "Season 3": {
        "hans": ("Season 3", "第3季 DLC", "{n} 名"),
        "hant": ("Season 3", "第3季 DLC", "{n} 名"),
        "en": ("DLC", "Season 3", "{n} fighters"),
    },
}

# Copy slots keyed by a regex that captures exactly the text to replace.
# Each value is the per-locale replacement.
HUB_STRINGS = {
    "hubTitle": {
        "hans": "铁拳8 全角色出招表",
        "hant": "鐵拳8 全角色出招表",
        "en": "TEKKEN 8 Move List",
    },
    "hubSub": {
        "hans": "查看 {pages} 名角色的招式、连招和帧数。按键图可切换数字、PS5 或 Xbox 键位。",
        "hant": "查看 {pages} 名角色的招式表、連段與幀數。按鍵圖可切換數字、PS5 或 Xbox 按鍵標示。",
        "en": (
            "Choose from {pages} fighters to see PS5 or Xbox inputs, combos "
            "and frame data for startup, block and hit."
        ),
    },
    "notationLabel": {"hans": "记法", "hant": "記法", "en": "Notation"},
    "ntGfx": {"hans": "按键图", "hant": "按鍵圖", "en": "Buttons"},
    "ntTxt": {"hans": "文字", "hant": "文字", "en": "Text"},
    "languageLabel": {"hans": "语言", "hant": "語言", "en": "Language"},
    # Season 3 Character Pass: https://en.bandainamcoent.eu/tekken/tekken-8
    "yujiroRelease": {
        "hans": "预计 2027 年 1–3 月",
        "hant": "預計 2027 年 1–3 月",
        "en": "Jan–Mar 2027",
    },
    # the empty-search state, half of it built by the inline search script
    "noneTitle": {"hans": "未找到", "hant": "未找到", "en": "No matches"},
    "noneHint": {
        "hans": "试试角色的中文名或英文名",
        "hant": "試試角色的中文名或英文名",
        "en": "Try the fighter's name or an alias",
    },
    "noneQueryOpen": {"hans": "未找到「", "hant": "未找到「", "en": "No match for \""},
    "noneQueryClose": {"hans": "」", "hant": "」", "en": "\""},
    "matchCount": {"hans": " 名匹配", "hant": " 名符合", "en": " found"},
    "searchPlaceholder": {
        "hans": "搜索角色 · 中文名 / English",
        "hant": "搜尋角色 · 中文名 / English",
        "en": "Search fighters · name or alias",
    },
    "demoCap": {
        "hans": "示例 · 月燕（凌晓雨）",
        "hant": "範例 · 月燕（凌曉雨）",
        "en": "Example · Rainbow Kick (Xiaoyu)",
    },
    # each of the four with its pad button on default controls, PlayStation
    # then Xbox -- people search "move list ps5", and this is the one place on
    # the hub that says what 1-4 are on a pad (tools/pad_labels.css)
    "keyLP": {"hans": "左拳 LP · □ / X", "hant": "左拳 LP · □ / X", "en": "Left punch LP · □ / X"},
    "keyRP": {"hans": "右拳 RP · △ / Y", "hant": "右拳 RP · △ / Y", "en": "Right punch RP · △ / Y"},
    "keyLK": {"hans": "左脚 LK · × / A", "hant": "左腳 LK · × / A", "en": "Left kick LK · × / A"},
    "keyRK": {"hans": "右脚 RK · ○ / B", "hant": "右腳 RK · ○ / B", "en": "Right kick RK · ○ / B"},
    "footerTitle": {
        "hans": "非官方《铁拳 8》中文出招参考",
        "hant": "非官方《鐵拳 8》中文出招參考",
        "en": "An unofficial TEKKEN 8 movelist reference",
    },
    # The disclaimer is a rights statement, so the English wording is taken
    # verbatim from README.md rather than translated here. The links inside it
    # are preserved by matching only the text around them.
    "footerSource": {
        "hans": "招式数据整理自 ",
        "hant": "招式資料整理自 ",
        "en": "Movelist data is compiled from ",
    },
    "footerSourceTail": {
        "hans": "；中文招式名为非官方意译，仅供参考。",
        "hant": "；中文招式名為非官方意譯，僅供參考。",
        "en": (
            ". Chinese move names are unofficial reference interpretations. "
            "Character portraits are unofficial generative-AI outline-style "
            "interpretations created for this project."
        ),
    },
    "footerFan": {
        "hans": "角色头像为非官方同人艺术演绎。本项目仅供个人学习、研究与交流，不作商业用途；与 ",
        "hant": "角色頭像為非官方同人藝術演繹。本專案僅供個人學習、研究與交流，不作商業用途；與 ",
        "en": (
            "This is a non-commercial, unofficial fan project for personal "
            "study, research, and discussion. It is not affiliated with, "
            "sponsored by, or endorsed by "
        ),
    },
    "footerFanTail": {
        "hans": " 无隶属关系，亦未获其赞助或认可。",
        "hant": " 無隸屬關係，亦未獲其贊助或認可。",
        "en": ".",
    },
    "footerLegal": {
        "hans": " 及其角色、名称、商标与原始设计的相关权利归 Bandai Namco Entertainment Inc. 及其他相应权利人所有。",
        "hant": " 及其角色、名稱、商標與原始設計的相關權利歸 Bandai Namco Entertainment Inc. 及其他相應權利人所有。",
        "en": (
            " and its characters, names, trademarks, and original designs "
            "belong to Bandai Namco Entertainment Inc. and their respective "
            "rights holders."
        ),
    },
    "footerAria": {
        "hans": "项目来源与法律声明",
        "hant": "專案來源與法律聲明",
        "en": "Sources and legal notice",
    },
    "pageTitle": {
        "hans": "铁拳8 全角色中文出招表｜TEKKEN 8 Move List",
        "hant": "鐵拳8 全角色中文出招表・招式表｜TEKKEN 8 Move List",
        "en": "TEKKEN 8 Move List · Combos & Frame Data for {pages} Fighters",
    },
    # The head block: everything a crawler, a link preview or a screen reader
    # reads before the page renders. Missed in the first pass because it is
    # invisible on screen -- which is exactly why it needed the audit.
    "metaDescription": {
        # Bing flagged the old 88-character line as too short (2026-11)
        "hans": (
            "铁拳8（TEKKEN 8）全角色中文出招表，收录 {pages} 名角色的招式、连招和帧数。"
            "切换 PS5、Xbox 键位或数字记法，查招式判定、伤害、发生帧和被防帧差。"
            "对比不同角色的同一指令，查看连击的下一步派生，或按常用招式和帧数条件筛选角色。"
        ),
        "hant": (
            "鐵拳8（TEKKEN 8）繁體中文出招表，收錄 {pages} 名角色的招式表、連段與幀數。"
            "切換 PS5、Xbox 按鍵或數字記法，查看招式判定、傷害、發生幀與被防幀差。"
            "比較不同角色的同一指令，查看連擊的後續派生，或依常用招式與幀數條件篩選角色。"
        ),
        "en": (
            "Browse the TEKKEN 8 move list for {pages} fighters. Check PS5 and Xbox inputs, "
            "combos and frame data. Trace string follow-ups and find fighters by move."
        ),
    },
    "shareDescription": {
        "hans": "查 {pages} 名角色的 PS5 和 Xbox 出招指令，对比帧数、查看派生，还能按常用招式选角色。",
        "hant": "查 {pages} 名角色的 PS5 與 Xbox 出招指令，比較幀數、查看派生，也能依常用招式選角色。",
        "en": "Compare PS5 and Xbox inputs for {pages} TEKKEN 8 fighters, explore string follow-ups and find fighters by move.",
    },
    "imageAlt": {
        "hans": "铁拳8 全角色中文出招表角色选择页",
        "hant": "鐵拳8 全角色中文出招表角色選擇頁",
        "en": "TEKKEN 8 Movelist fighter select",
    },
}

PORTRAIT_ALT = {
    "hans": "{name}的线描头像",
    "hant": "{name}的線描頭像",
    "en": "Outline portrait of {name}",
}
ROSTER_CARD = re.compile(r'<(?P<tag>a|div) class="card(?: soon)?"[^>]*>.*?</(?P=tag)>', re.S)
PORTRAIT = re.compile(
    r'(<img src="(?:\.\./)?avatars/(?P<slug>[a-z0-9_]+)\.webp")'
    r'(?: alt="[^"]*")?(?: aria-hidden="true")?'
    r'(?: srcset="[^"]*")?(?: sizes="[^"]*")?'
)
# The square image covers a 4:5 phone tile. Its height determines the
# required resolution. Wider grids display roughly 256px including body zoom.
PORTRAIT_SIZES = "(max-width: 640px) calc(62.5vw - 26px), 256px"


def label_portraits(markup: str, locale: str) -> str:
    """Refresh each portrait's accessible name and locale-relative sources."""
    root = asset_href(locale, "avatars/")

    def label(match: re.Match[str]) -> str:
        card = match.group()
        image = PORTRAIT.search(card)
        caption = re.search(r'<span class="cnm"><b>([^<]+)</b>', card)
        if not image or not caption:
            raise ValueError("expected a portrait and a visible name on every fighter card")
        alt = escape(PORTRAIT_ALT[locale].format(name=unescape(caption[1])))
        live = match["tag"] == "a"
        # An unlinked placeholder already presents the fighter's name as text.
        hidden = "" if live else ' aria-hidden="true"'
        file = image["slug"] + ".webp"
        sources = f"{root}320/{file} 320w, {root}{file} 512w"
        card = (card[:image.end(1)] + f' alt="{alt}"{hidden}'
                f' srcset="{sources}" sizes="{PORTRAIT_SIZES}"' + card[image.end():])
        if live:
            target = f'fighter-{image["slug"]}'
            card = re.sub(
                r'(?: aria-labelledby="[^"]*")? href="',
                f' aria-labelledby="{target}" href="', card, count=1,
            )
            card = re.sub(
                r'<span class="cplate"(?: id="[^"]*")?>',
                f'<span class="cplate" id="{target}">', card, count=1,
            )
        return card

    return ROSTER_CARD.sub(label, markup)


# The count line carries two numbers the build knows; keep them substituted
# rather than hard-coded so a new character does not need this file edited.
COUNT_LINE = {
    "hans": "{pages} 页出招表 · 已公布 {fighters} 名角色",
    "hant": "{pages} 頁出招表 · 已公布 {fighters} 名角色",
    "en": "{pages} move lists · {fighters} announced fighters",
}


def hub_strings(markup: str, locale: str) -> dict[str, str]:
    """Only linked cards have move lists. Unreleased fighters are divs."""
    pages = markup.count('<a class="card"')
    return {key: value[locale].format(pages=pages) for key, value in HUB_STRINGS.items()}


LANGUAGE_GROUP = re.compile(
    r'<div class="grp"><span class="lbl">语言</span><span class="seg lseg"[^>]*>'
    r'.*?</span></div>', re.S
)


def locale_control(locale: str) -> str:
    """The hub's language group, shaped like the notation control beside it."""
    items = []
    for code, meta in LOCALES.items():
        label = meta["short"]
        if code == "en":
            label = meta["endonym"]
        elif code == "hant" and locale != "en":
            label = "繁體"
        elif code == locale == "hans":
            label = "简体"
        href = page_href(locale, code, "")
        if code == locale:
            items.append(f'<button type="button" class="on" aria-current="true" disabled>{label}</button>')
        else:
            items.append(f'<a href="{href}" lang="{meta["lang"]}" hreflang="{meta["hreflang"]}">{label}</a>')
    label = HUB_STRINGS["languageLabel"][locale]
    return (
        '<div class="grp">'
        f'<span class="lbl">{label}</span>'
        f'<span class="seg lseg" role="group" aria-label="{strings(locale)["localeAria"]}">'
        + "".join(items)
        + "</span></div>"
    )


def with_alternates(markup: str, locale: str) -> str:
    return with_alternate_links(markup, locale, "index.html")


def strip_tags(fragment: str) -> str:
    return re.sub(r"<[^>]+>", "", fragment).strip()
