"""Practice destinations rendered as native links on every character-select hub."""

from __future__ import annotations

import re
from html import escape
from pathlib import Path
from typing import NamedTuple

from css_inline import strip_css_comments
from site_analytics import with_tool_usage


class Tool(NamedTuple):
    key: str
    page: str
    accent: str
    icon: str
    # Name, compact explanation, optional continuation for larger screens.
    copy: dict[str, tuple[str, str, str]]


HEADINGS = {"hans": "训练工具", "hant": "訓練工具", "en": "Practice tools"}
TOOLS = (
    Tool(
        "switch", "switch-lab.html", "#89c5ff",
        '<path d="M3 8h17l-4-4m5 12H4l4 4"/>'
        '<path d="m16 12 4-4M8 12l-4 4" opacity=".65"/>',
        {
            "hans": ("换角对照", "对比两名角色", "的同一指令"),
            "hant": ("換角對照", "比較兩名角色", "的同一指令"),
            "en": ("Switch Lab", "Two fighters", " · same input"),
        },
    ),
    Tool(
        "explorer", "frame-explorer.html", "#76dac1",
        '<path d="M4 19V9m5 10V4m5 15v-6m5 6V7" stroke-width="3"/>',
        {
            "hans": ("全员对比", "查 {n} 名角色", "的帧数分布"),
            "hant": ("全員對照", "查 {n} 名角色", "的幀數分布"),
            "en": ("Frame Explorer", "All {n} fighters", ", one input"),
        },
    ),
    Tool(
        "strings", "string-map.html", "#c9aeff",
        '<path d="M7 12h2c4 0 2-7 6-7h2m-8 7c4 0 2 7 6 7h2"/>'
        '<circle cx="5" cy="12" r="2.25"/><circle cx="19" cy="5" r="2.25"/>'
        '<circle cx="19" cy="19" r="2.25"/>',
        {
            "hans": ("派生速查", "按上中下找招", " · 全员热图"),
            "hant": ("派生速查", "依上中下找招", " · 全員熱圖"),
            "en": ("String Map", "Find strings", " · heatmap"),
        },
    ),
    Tool(
        "finder", "fighter-finder.html", "#ffc16c",
        '<circle cx="10" cy="10" r="7.5"/><path d="m15.5 15.5 6 6"/>'
        '<path d="m6.5 10 2.3 2.4 4.6-5"/>',
        {
            "hans": ("按招选角", "按指令和帧数", "筛选角色"),
            "hant": ("按招選角", "依指令與幀數", "篩選角色"),
            "en": ("Fighter Finder", "Filter by input", " and frames"),
        },
    ),
    Tool(
        "review", "frame-review.html", "#c9aeff",
        '<rect x="7" y="6" width="14" height="15" rx="2.5"/>'
        '<path d="M3 16V5a2 2 0 0 1 2-2h11" opacity=".7"/>'
        '<path d="m11 13 2.2 2.2L17 11"/>',
        {
            "hans": ("帧数复习", "翻卡自测", "发生帧和被防帧差"),
            "hant": ("幀數複習", "翻卡自測", "發生幀和被防幀差"),
            "en": ("Frame Review", "Test yourself", " with flashcards"),
        },
    ),
)

# Existing review links retain a quieter home in the footer.
REVIEW = next(tool for tool in TOOLS if tool.key == "review")
FEATURED = tuple(tool for tool in TOOLS if tool != REVIEW)

TOOL_STYLE = re.compile(r'<style id="hub-tools">.*?</style>\n?', re.S)
TOOL_NAV = re.compile(r'<nav data-tool-shelf\b[^>]*>.*?</nav>\n?', re.S)
FOOTER_REVIEW = re.compile(
    r'(<p class="footer-title">[^<]+</p>)(?:\s*<a class="legacy-review"[^>]*>[^<]*</a>)?'
)


def tool_shelf(locale: str, roster_size: int) -> str:
    links = []
    for tool in FEATURED:
        name, benefit, more = tool.copy[locale]
        label = f"tool-{tool.key}"
        links.append(
            f'    <a href="{tool.page}" data-tool="{tool.key}" style="--tool:{tool.accent}">'
            '<svg aria-hidden="true" focusable="false" width="24" height="24" viewBox="0 0 24 24" '
            'fill="none" stroke="currentColor" stroke-width="1.9" '
            f'stroke-linecap="round" stroke-linejoin="round">{tool.icon}</svg>'
            f'<span><b id="{label}">{escape(name)}</b> '
            f'<small id="{label}-hint">{escape(benefit.format(n=roster_size))}'
            f'<span>{escape(more)}</span></small></span></a>'
        )
    return (
        '<nav data-tool-shelf aria-labelledby="practice-tools">\n'
        f'  <h2 id="practice-tools">{HEADINGS[locale]}</h2>\n'
        '  <div class="practice-links">\n'
        + "\n".join(links)
        + "\n  </div>\n</nav>\n"
    )


def with_tools(markup: str, locale: str) -> str:
    """Refresh the entire shelf, including when deriving from the authored hub."""
    if markup.count("<main>\n") != 1 or markup.count("</head>") != 1:
        raise ValueError("hub: expected exactly one main and head")
    css = strip_css_comments(Path(__file__).with_name("hub_tools.css").read_text(encoding="utf-8"))
    style = f'<style id="hub-tools">\n{css.strip()}\n</style>\n'
    nav = tool_shelf(locale, markup.count('<a class="card"'))
    review = (
        f'\n      <a class="legacy-review" href="{REVIEW.page}" data-tool="{REVIEW.key}" '
        f'data-entry="hub">{escape(REVIEW.copy[locale][0])}</a>'
    )
    markup, count = FOOTER_REVIEW.subn(lambda m: m[1] + review, markup)
    if count != 1:
        raise ValueError(f"hub: expected one footer introduction, found {count}")
    markup = TOOL_STYLE.sub("", markup).replace("</head>", style + "</head>")
    return with_tool_usage(TOOL_NAV.sub("", markup).replace("<main>\n", "<main>\n" + nav), locale)
