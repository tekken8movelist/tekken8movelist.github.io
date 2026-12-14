"""Bring the five legacy pipeline pages up to the current page design.

jun / xiaoyu / clive / kunimitsu / law came out of the one-shot `pipeline.py`
and are never regenerated (see CLAUDE.md), so everything the generator emits
from a template has to be patched into their published HTML instead. This
script owns two of those things:

* back navigation -- the breadcrumb and the reveal bar (`back_nav.css` / `.js`)
* the header card  -- portrait, restructured title, official profile row
                      (`header_card.css`)
* the legend       -- split into a notation-independent row plus one half per
                      notation (`legend_card.css`)
* the frames view  -- on-block / on-hit cells and the switch that shows them
                      (`frame_columns.css` / `.js`, `wavu_{key}_adv.txt`)
* site identity    -- the favicon links, `og:site_name` and the `WebSite` node
                      the page says it belongs to (`site_identity.py`)
* pad labels       -- the switch that prints PlayStation / Xbox buttons on the
                      button grids, and its legend line (`pad_labels.*`)

Both stylesheets are the single source of truth for all 41 pages; this script
only injects them and rewrites the markup around them. Anything visual belongs
in those files, never inlined here, or the two families drift apart.

Idempotent: re-running refreshes the injected blocks and re-derives the header
from its own output instead of stacking another copy.

    python tools/patch_legacy_pages.py [--check]
"""

from __future__ import annotations

import argparse
import re
import sys
from html import escape
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from accent_contrast import band_color  # noqa: E402
from css_inline import strip_css_comments  # noqa: E402
from frame_advantage import (  # noqa: E402
    column_heads,
    column_switch,
    render_advantage_cells,
)
from locales import (  # noqa: E402
    DEFAULT_LOCALE,
    LOCALES,
    page_href,
    strings,
    with_alternate_links,
)
from official_profile_zh import localized_profile  # noqa: E402
from move_guide import legacy_targets, strip_guide, with_guide  # noqa: E402
from pipeline import CONFIG as PIPELINE_CONFIG  # noqa: E402
from pipeline import candidates, convert_cells, load_wavu  # noqa: E402
from pad_labels import pad_legend, pad_switch  # noqa: E402
from roster import ROSTER_BLOCK, render_roster  # noqa: E402
from site_identity import with_icon_links, with_site_name  # noqa: E402

ROOT = TOOLS.parent
SITE = ROOT / "docs"

# page key -> published filename. The key also indexes official_profiles.json.
LEGACY_PAGES = {
    "jun": "jun_tk8_movelist.html",
    "xiaoyu": "xiaoyu_tk8_movelist.html",
    "clive": "clive_tk8_movelist.html",
    "kunimitsu": "kunimitsu_tk8_movelist.html",
    "law": "law_tk8_movelist.html",
}

def accent_binding(key: str) -> str:
    """Bind the shared chrome's colour hooks to what these pages call things.

    They name the accent `--jade` / `--jade-dark`, with `--acc` (the pale
    variant) only in dark mode. `--line` is a fixed light green -- dark mode
    overrides `.legend`'s border-color rather than the variable -- so the legend
    divider is bound per theme.

    `--accent-band` is the surface white text sits on: `--jade` is a mid tone
    (Law's #b88900 gives white 3.2:1), so it is recomputed here from the same
    accent/ink pair the pipeline used, exactly as the generator does.
    """
    config = PIPELINE_CONFIG[key]
    band = band_color(config["acc"], config["acc_ink"])
    return f"""
.revealbar, footer .roster {{ --bn-accent: var(--jade-dark); }}
html.dark .revealbar, html.dark footer .roster {{ --bn-accent: var(--acc); }}
body {{ --accent-band: {band}; }}
header {{ --hc-accent: var(--accent-band); --hc-ink: var(--jade-dark); }}
h2 {{ background: var(--accent-band); }}
h2 .en {{ opacity: 1; }}
/* these pages hard-code the active toggle's colour to `--jade`, which on Law
   is a mid gold (#b88900, 3.2:1 on the white pill) */
.ntgl button.on {{ color: var(--jade-dark); }}
.legend {{ --lg-line: var(--line); }}
html.dark .legend {{ --lg-line: #2a323d; }}
/* the footer: these pages wrote it as #8aa39a / #68737f (clive #8d97ad),
   2.7:1 and 3.9:1 -- the intro, the sources line and the roster all failed
   Lighthouse's 4.5. The generator's --muted pair passes on both themes. */
footer {{ color: #66756f; }}
html.dark footer {{ color: #98a4b1; }}
/* the plain tag badge (愤怒技, 量表, 霸体) is white on var(--misc), which dark
   mode turns into the pale #c39bff: 2.2:1. The light value reads 6.9:1 on
   either theme; the variable itself stays, the hit-level text uses it. */
.tag {{ background: #6b46a8; }}
"""

# The per-character tail of each page's original hand-written legend, kept
# verbatim: it explains this character's stances and any notation only they use,
# and it was written against the page rather than derived, so nothing here can
# be regenerated. Jun is the exception -- that page never explained its three
# stances, so the codes come from `pipeline.CONFIG["jun"]["prefix"]`, the same
# map that turned those Chinese prefixes into Wavu notation.
LEGEND_EXTRA = {
    "jun": "<span><b>架势</b>　幻月中=GEN　出云中=IZU　御生中=MIA</span>",
    "xiaoyu": "<span><b>架势</b>　凤凰=凤凰架势(AOP)　背身=雨舞背身(BT)　催眠=催眠师(HYP)</span>",
    "clive": (
        "<span><b>专用记号</b>　qcf=下前1/4圈　~F=按住前</span>"
        "<span><b>架势</b>　光翼=光之翼　凤凰=不死鸟瞬移　气流=上升气流</span>"
    ),
    "kunimitsu": "<span><b>专用记号</b>　qcf=下前1/4圈(d,d/f,f)　~F=按住前</span>",
    "law": "<span><b>架势</b>　龙构=龙构架势(DSS)　背身=背身状态(BT)</span>",
}

LEGEND_JUDGEMENT = (
    '<b>判定</b><span><span class="hi">上</span>=上段　<span class="md">中</span>=中段　'
    '<span class="lo">下</span>=下段　<span class="sp">特</span>=特殊　'
    '<span class="sp">投</span>=投掷　<span class="sp">!</span>=不可防御</span>'
    "<b>发生</b><span>首击冲击帧（i=impact，越小越快，依 Wavu）</span>"
)
LEGEND_KEYS = (
    "<span><b>按键 · 方向</b>　1=左拳　2=右拳　3=左脚　4=右脚　|　"
    "f=前　b=后　u=上　d=下　d/f=前下　d/b=后下　u/f=前上　u/b=后上</span>"
    "<span><b>状态 · 分隔</b>　f,f=前冲　WS=起身中　FC=蹲伏中　SS=横移中　"
    "+=同时按　~=紧接　＊蓄力</span>"
)
LEGEND_GFX = (
    '<b>图形记法</b>　<span class="tk-in tk-sm"><span class="tk-b">'
    "<i>1</i><i>2</i><i>3</i><i>4</i></span></span> 四键方阵（左上1 右上2 左下3 右下4，亮=按下）　"
    '<span class="tk-in tk-sm"><span class="tk-dir f"></span></span>=轻点方向　'
    '<span class="tk-in tk-sm"><span class="tk-dir f hold"></span></span>=按住　'
    '<span class="tk-in tk-sm"><span class="tk-n">N</span></span>=回中　'
    '<span class="tk-in tk-sm"><span class="tk-state">架势中</span></span>=状态前缀　|　'
    "<b>分隔</b>　› 接续　+ 方向＋键　~ 紧接　＊蓄力　→ 下一招　"
    '<span class="tk-tbang">T!</span> 回旋'
)

STYLE_BLOCK = re.compile(
    r"\n?<style id=\"(?:back-nav|back-nav-style|legacy-chrome)\">.*?</style>", re.DOTALL
)
SCRIPT_BLOCK = re.compile(
    r"\n?<script id=\"(?:back-nav|back-nav-script)\">.*?</script>", re.DOTALL
)
HEADER_BLOCK = re.compile(r"<header(?: id=\"top\")?>\n(.*?)\n</header>", re.DOTALL)
# The banner is the only header carrying an <h1>. Both patterns must match the
# pristine markup AND this script's own output, or a second run explodes.
TITLE = re.compile(
    r"<h1>(.*?)<small>(.*?)</small>(?:<span class=\"hsub\">.*?</span>)?</h1>",
    re.DOTALL,
)
TOGGLE = re.compile(r"<div class=\"ntgl\"[^>]*>.*?</span></div>", re.DOTALL)
PAGE_INTRO = re.compile(r"\s*<p class=\"page-intro\">.*?</p>", re.DOTALL)
FOOTER = re.compile(r"(<footer[^>]*>)")
# Two shapes again: pristine is one always-visible legend followed by a separate
# `.legend.gfx-only` block; this script's own output is a single id'd block whose
# only line starting with `</div>` is its own closing tag.
LEGEND = re.compile(
    r"<div class=\"legend\" id=\"notation-legend\">\n.*?\n</div>"
    r"|<div class=\"legend\">\s*<b>指令说明</b>"
    r".*?<div class=\"legend gfx-only\">.*?\n</div>",
    re.DOTALL,
)


def built_locales(filename: str) -> set[str]:
    """Which locales this page has actually been produced in.

    Read from disk rather than declared, so the control follows the build:
    Traditional appeared the day `build_legacy_hant.py` started converting
    these pages, and English will appear the day the migration gives them a
    structured snapshot.
    """
    found = {DEFAULT_LOCALE}
    for code, meta in LOCALES.items():
        if meta["dir"] and (SITE / meta["dir"] / filename).is_file():
            found.add(code)
    return found


def locale_control(filename: str, current: str = DEFAULT_LOCALE) -> str:
    """The same language group the generator pages carry.

    A locale this page has not been built in is shown dimmed rather than
    dropped: the control is on the other 36 pages, and a switcher that
    silently vanishes on 5 of 41 reads as a bug, where a disabled choice reads
    as "not translated yet" -- which is what it is, until the migration in
    design/plans/2026-07-26-pipeline-page-migration.md lands.
    """
    s = strings(current)
    available = built_locales(filename)
    items = []
    for code, meta in LOCALES.items():
        label = escape(meta["endonym"] if code == "en" else meta["short"])
        if code == current:
            items.append(f'<span aria-current="true">{label}</span>')
        elif code in available:
            href = escape(page_href(current, code, filename), quote=True)
            items.append(
                f'<a href="{href}" lang="{meta["lang"]}" '
                f'hreflang="{meta["hreflang"]}">{label}</a>'
            )
        else:
            title = escape(
                s["localeMissing"].format(language=meta["endonym"]), quote=True
            )
            items.append(f'<span class="off" title="{title}">{label}</span>')
    return (
        '<div class="lcgl">'
        f'<span class="lcl" aria-hidden="true">{escape(s["languageLabel"])}</span>'
        f'<span class="lcseg" role="group" '
        f'aria-label="{escape(s["localeAria"], quote=True)}">'
        + "".join(items)
        + "</span></div>"
    )


def build_header(key: str, block: str, slug: str) -> tuple[str, str]:
    """Return (new header inner HTML, the page-intro lifted out of it)."""
    title = TITLE.search(block)
    if not title:
        raise ValueError(f"{key}: no <h1> in the banner header")
    display = title.group(1).strip()
    # legacy small text is "CANONICAL · 铁拳 8 出招表"; keep the canonical only
    canonical = title.group(2).split("·")[0].strip()

    # the columns and pad switches are this script's own output, not ones to
    # carry over
    toggles = [
        t for t in TOGGLE.findall(block)
        if 'id="clgl"' not in t and 'id="pdgl"' not in t
    ]
    if len(toggles) != 2:
        raise ValueError(f"{key}: expected 2 .ntgl toggles, found {len(toggles)}")

    intro = PAGE_INTRO.search(block)
    intro_html = intro.group(0).strip() if intro else ""

    profile = localized_profile(key)
    rows = "".join(
        f"<div><dt>{label}</dt><dd>{escape(value)}</dd></div>"
        for label, value in (("国家", profile["country_zh"]), ("拳法", profile["style_zh"]))
        if value
    )
    bio = f'<dl class="hdrbio">{rows}</dl>' if rows else ""

    s = strings(DEFAULT_LOCALE)
    header = (
        f'<div class="hero"><img src="avatars/{slug}.webp" '
        f'alt="{escape(display, quote=True)} · 飞白轮廓角色像" decoding="async"></div>\n'
        '  <div class="hdrmain">\n'
        '    <div class="hdrtop">\n'
        f'      <a class="home" href="./" data-home aria-label="{escape(s["crumbAria"])}">'
        f'<span aria-hidden="true">←</span>{escape(s["crumb"])}</a>\n'
        f"      {locale_control(LEGACY_PAGES[key])}\n"
        "    </div>\n"
        '    <div class="hdrtop hdrtop2">\n'
        '      <div class="hdrctl">\n'
        f"        {toggles[0]}\n"
        f"        {toggles[1]}\n"
        f"        {pad_switch(strings(DEFAULT_LOCALE))}\n"
        f"        {column_switch(strings(DEFAULT_LOCALE))}\n"
        "      </div>\n"
        "    </div>\n"
        f'    <h1>{display}<small>{canonical}</small>'
        '<span class="hsub">铁拳 8 出招表</span></h1>\n'
        f"    {bio}\n"
        "  </div>"
    )
    return header, intro_html


def build_legend(key: str) -> str:
    """The judgement/startup row, plus one half per notation."""
    return (
        '<div class="legend" id="notation-legend">\n'
        f'  <div class="lgtop">{LEGEND_JUDGEMENT}</div>\n'
        f'  <div class="lgsub fd-only">{strings(DEFAULT_LOCALE)["legendFrames"]}</div>\n'
        f'  <div class="lgsub txt-only">{LEGEND_KEYS}{LEGEND_EXTRA[key]}</div>\n'
        f'  <div class="lgsub gfx-only">{LEGEND_GFX}</div>\n'
        f"  {pad_legend(strings(DEFAULT_LOCALE))}\n"
        "</div>"
    )


def reveal_bar(display: str, canonical: str) -> str:
    s = strings(DEFAULT_LOCALE)
    return (
        f'<nav class="revealbar" aria-label="{escape(s["quickNav"])}">'
        f'<a href="./" data-home aria-label="{escape(s["crumbAria"])}">'
        f'<span aria-hidden="true">←</span> {escape(s["crumbShort"])}</a>'
        f"<b>{display}<small>{canonical}</small></b></nav>\n"
    )


def load_advantage(key: str) -> dict[str, dict]:
    """`command|block|hit|ch` per Wavu card (tools/wavu_frames.py), by command.

    A command can be listed twice, once under its section and once under Heat;
    the one that carries values wins.
    """
    table: dict[str, dict] = {}
    path = TOOLS / f"wavu_{key}_adv.txt"
    for line in path.read_text(encoding="utf-8").splitlines():
        command, block, hit, counter = line.split("|")
        entry = {"block": block, "hit": hit, "counter_hit": counter}
        if command not in table or not any(table[command].values()):
            table[command] = entry
    return table


def advantage_for(command: str, config: dict, table: dict[str, dict]) -> dict:
    """The Wavu card for this whole command, or an empty one.

    Frame advantage belongs to the LAST hit, so only candidates as deep as the
    whole string count -- candidates() lists the first hit first, which is
    right for startup and would give every string its opener's advantage. The
    same trap gave strings their first hit's English name (KNOWLEDGE 15).

    A condition word inside the command (`d/f+3 命中时 1`, `d/f+1 (转背身)`) ends
    candidates()'s reading of it, so what is left names a different move: those
    rows show a dash. A leading state (`背身时`) is a prefix candidates() maps,
    `(或 u)` is an alternative direction, and `(命中时)` continues the string.
    """
    bare = re.sub(r"\(或[^)]*\)", "", command)
    bare = re.sub(r"^[一-鿿·+\s]+", "", bare)
    bare = re.sub(r"\((?:命中|被防|命中/被防)时\)", ",", bare)
    if re.search(r"[一-鿿]", bare) or " / " in re.sub(r"\([^)]*\)", "", command):
        return {}
    # `d/b+4, (4, 4)` is one row for three strings; no single value is its own
    if re.search(r",\s*\(", command):
        return {}
    options = list(candidates(command, config))
    if not options:
        return {}
    depth = max(option.count(",") for option in options)
    lowered = {name.lower(): entry for name, entry in reversed(table.items())}
    whole = [option for option in options if option.count(",") == depth]
    for lookup, fold in ((table, False), (lowered, True)):
        for option in whole:
            entry = lookup.get(option.lower() if fold else option)
            if entry:
                return entry
    return {}


MOVE_ROW = re.compile(r"<tr[^>]*>(?:(?!<tr).)*?</tr>", re.S)
FRAME_CELLS = re.compile(r'<td class="(?:blk|ohit)[^"]*"[^>]*>.*?</td>', re.S)
FRAME_HEADS = re.compile(r'<th class="c-(?:blk|hit)">[^<]*</th>')
ROW_COMMAND = re.compile(
    r'<span class="cmd-txt">([^<]*)</span>|<td class="cmd">([^<]*)</td>'
)
MOVE_HEAD = "<th>招式</th><th>指令</th><th>发生</th><th>伤害</th><th>判定</th>"
MOVE_HEAD_MARKED = (
    "<th>招式</th><th>指令</th><th>发生</th>"
    '<th class="c-dmg">伤害</th><th class="c-lvl">判定</th>'
)


def restore_law_somersault(text: str) -> str:
    """Law-UF+4 and its follow-up hold the direction, unlike Law-uf+4."""
    cfg = PIPELINE_CONFIG["law"]
    frames, _ = load_wavu(TOOLS / cfg["wavu"])

    def cells(name: str, command: str, damage: str) -> str:
        command_cell = convert_cells(f'<td class="cmd">{command}</td>', cfg)
        # Startup belongs to the opener. Block and hit use the whole command below.
        startup = frames[command.partition(",")[0].replace("/", "")]
        return (
            f'<td class="name">{name}</td>{command_cell}'
            f'<td class="fr">{startup}</td><td class="dmg">{damage}</td>'
        )

    for name, command, damage in (
        ("空翻踢", "U/F+4", "23"),
        ("后空翻踢", "U/F+4,3", "23 16"),
    ):
        held = cells(name, command, damage)
        text = text.replace(cells(name, command.lower(), damage), held)
        if text.count(held) != 1:
            raise ValueError(f"law: expected one {name} row for {command}")
    return text


def split_kunimitsu_mus(text: str) -> str:
    """Split the two Sasabi alternatives before resolving their frame advantage."""
    cfg = PIPELINE_CONFIG["kunimitsu"]
    frames, _ = load_wavu(TOOLS / cfg["wavu"])

    def command(button: str) -> str:
        return convert_cells(f'<td class="cmd">鼯鼠中 {button}</td>', cfg)

    combined = (
        '<tr><td class="name">鼯鼠扫 / 鼯鼠挫</td>' + command("2 / 4")
        + '<td class="fr">i25</td><td class="dmg">25 / 30</td>'
        '<td class="rng"><span class="lo">下</span>/<span class="md">中</span></td></tr>'
    )
    # Wavu Kunimitsu-MUS.2 and Kunimitsu-MUS.4, revision 62066.
    # Keep the stance in each diagram's identity, distinct from WS and SS.
    rows = []
    for button, name, damage, level, label in (
        ("2", "鼯鼠扫", 25, "lo", "下(地)"),
        ("4", "鼯鼠挫", 30, "md", "中"),
    ):
        key = f"MUS.{button}"
        cell = command(button).replace('class="cmd-gfx"', f'class="cmd-gfx" data-input="{key}"')
        rows.append(
            f'<tr><td class="name">{name}</td>{cell}<td class="fr">{frames[key]}</td>'
            f'<td class="dmg">{damage}</td><td class="rng"><span class="{level}">{label}</span></td></tr>'
        )
    text = text.replace(combined, "\n      ".join(rows))
    if any(text.count(row) != 1 for row in rows):
        raise ValueError("kunimitsu: expected one attack each for MUS.2 and MUS.4")
    return text


def add_frame_columns(key: str, text: str) -> str:
    """The frames view's cells on every move row, re-derived on each run.

    Only rows shaped name / command / startup / damage / level: throw rows end
    in a break column instead and the ten-string tables have no name.
    """
    s = strings(DEFAULT_LOCALE)
    table = load_advantage(key)
    config = PIPELINE_CONFIG[key]
    head, marker, tips = text.partition('<section class="tipsPage">')
    if not marker:
        raise ValueError(f"{key}: no tipsPage section to stop at")
    head = FRAME_HEADS.sub("", head).replace(MOVE_HEAD_MARKED, MOVE_HEAD)
    head = FRAME_CELLS.sub("", head)
    if key == "kunimitsu":
        head = split_kunimitsu_mus(head)
    if MOVE_HEAD not in head:
        raise ValueError(f"{key}: no move table header found")
    head = head.replace(MOVE_HEAD, MOVE_HEAD_MARKED + column_heads(s))

    def one_row(match: re.Match) -> str:
        row = match.group(0)
        if '<td class="name"' not in row or '<td class="rng"' not in row:
            return row
        found = ROW_COMMAND.search(row)
        command = (found.group(1) or found.group(2) or "").strip() if found else ""
        # a parry has no frame advantage of its own to give
        entry = (
            {}
            if not command or ">防反<" in row
            else advantage_for(command, config, table)
        )
        cells = "".join(render_advantage_cells(entry, s))
        return row[: row.rindex("</tr>")] + cells + "</tr>"

    return MOVE_ROW.sub(one_row, head) + marker + tips


def patch(key: str, text: str, css: str, script: str) -> str:
    text = strip_guide(text)
    if key == "law":
        text = restore_law_somersault(text)
    # The original Wavu snapshots are not guaranteed to match the latest patch.
    text = text.replace("连招 (Wavu 现版本)", "连招 (Wavu)")
    text = text.replace("连招依据 Wavu Wiki (现行版本)", "连招依据 Wavu Wiki")
    text = text.replace("连招依据 Wavu Wiki 当前页面", "连招依据 Wavu Wiki")
    slug = LEGACY_PAGES[key].removesuffix("_tk8_movelist.html")

    match = HEADER_BLOCK.search(text)
    if not match or "<h1>" not in match.group(1):
        raise ValueError(f"{key}: banner header not found")
    header_inner, intro_html = build_header(key, match.group(1), slug)
    title = TITLE.search(match.group(1))
    display, canonical = title.group(1).strip(), title.group(2).split("·")[0].strip()

    text = (
        text[: match.start()]
        + f'<header id="top">\n{header_inner}\n</header>'
        + text[match.end() :]
    )

    text = with_alternate_links(text, DEFAULT_LOCALE, LEGACY_PAGES[key])

    legend = LEGEND.search(text)
    if not legend:
        raise ValueError(f"{key}: notation legend not found")
    text = text[: legend.start()] + build_legend(key) + text[legend.end() :]

    # Refresh the existing bar as well as inserting it on unpatched pages.
    text, bars = re.subn(
        r'(<body>\n)(?:<nav class="revealbar"[^>]*>.*?</nav>\n)?(?=\s*<header id="top">)',
        lambda m: m.group(1) + reveal_bar(display, canonical),
        text,
        flags=re.S,
    )
    if bars != 1:
        raise ValueError(f"{key}: expected one location for the reveal bar")

    # the intro paragraph now belongs to the footer, as on the generator pages
    if intro_html and 'class="page-intro"' not in text:
        text = FOOTER.sub(lambda m: m.group(1) + intro_html, text, count=1)

    # every other fighter, as on the generator pages (tools/roster.py);
    # replaced rather than skipped when present, so --check sees a stale list
    text = ROSTER_BLOCK.sub("", text)
    roster = render_roster(LEGACY_PAGES[key], DEFAULT_LOCALE, strings(DEFAULT_LOCALE)["rosterLabel"])
    if text.count("</footer>") != 1:
        raise ValueError(f"{key}: expected exactly one footer")
    text = text.replace("</footer>", roster + "</footer>", 1)

    # a <main> landmark, as the generator pages have (Lighthouse: "Document
    # does not have a main landmark"): from the end of the banner to the end of
    # the section that holds the footer -- the same span the generator wraps
    if "<main>" not in text:
        top_end = text.index("</header>", text.index('<header id="top">')) + len("</header>")
        section_end = text.index("</section>", text.index("</footer>")) + len("</section>")
        text = (
            text[:top_end] + "\n<main>" + text[top_end:section_end]
            + "\n</main>" + text[section_end:]
        )

    # the one site name and the favicon, as on every generator page
    text = with_icon_links(with_site_name(text))

    text = STYLE_BLOCK.sub("", text)
    text = SCRIPT_BLOCK.sub("", text)
    text = text.replace(
        "</head>",
        # comments stripped as they are inlined: tools/css_inline.py
        f'<style id="legacy-chrome">{strip_css_comments(css + accent_binding(key))}</style>\n</head>',
        1,
    )
    text = text.replace(
        "</body>", f'<script id="back-nav-script">{script}</script>\n</body>', 1
    )
    return with_guide(legacy_targets(add_frame_columns(key, text)), DEFAULT_LOCALE)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail instead of writing when a page is out of date",
    )
    args = parser.parse_args(argv)

    css = "".join(
        (TOOLS / name).read_text(encoding="utf-8")
        for name in (
            "table_text.css",
            "header_card.css",
            "legend_card.css",
            "frame_columns.css",
            "pad_labels.css",
            "back_nav.css",
            # pipeline-only: the generator's 1280px stacking breakpoint
            "legacy_layout.css",
        )
    )
    script = "".join(
        (TOOLS / name).read_text(encoding="utf-8")
        for name in ("back_nav.js", "frame_columns.js", "pad_labels.js")
    )

    stale: list[str] = []
    for key, name in LEGACY_PAGES.items():
        path = SITE / name
        current = path.read_text(encoding="utf-8")
        patched = patch(key, current, css, script)
        if patched == current:
            print(f"unchanged {name}")
            continue
        stale.append(name)
        if args.check:
            continue
        path.write_text(patched, encoding="utf-8")
        print(f"patched   {name}")

    if args.check and stale:
        print(f"out of date: {', '.join(stale)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
