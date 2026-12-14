"""Fighter Finder copy and a working, precomputed example for static readers."""

from __future__ import annotations

import re
from html import escape


TEXT = {
    "finderIntro": (
        "选常用指令，看看哪些角色满足你的帧数要求。",
        "選常用指令，看看哪些角色符合你的幀數需求。",
        "Find fighters who meet your frame limits for the inputs you use.",
    ),
    "ffRules": ("筛选条件", "篩選條件", "Your filters"),
    "ffAdd": ("添加条件", "新增條件", "Add filter"),
    "ffRemove": ("删除条件", "刪除條件", "Remove filter"),
    "ffInput": ("指令", "指令", "Input"),
    "ffMetric": ("比较项", "比較項目", "Measure"),
    "ffLimit": ("帧数限制", "幀數限制", "Frame limit"),
    "ffStart": ("发生", "發生", "Startup"),
    "ffBlock": ("被防", "被防", "Block"),
    "ffHit": ("命中", "命中", "Hit"),
    "ffRelax": ("放宽一项", "放寬一項", "Relax one filter"),
    "ffUndo": ("撤销", "復原", "Undo"),
    "ffStep": ("放宽 {n} 帧", "放寬 {n} 幀", "Relax by {n}f"),
    "ffGain": ("新增 {n} 人", "新增 {n} 人", "{n} more"),
    "ffNoGain": (
        "只放宽一项无法增加匹配。可以换一条指令或删减条件。",
        "只放寬一項無法增加符合的角色。可以更換指令或減少條件。",
        "No single change can add a match. Try another input or remove a filter.",
    ),
    "ffMinimum": (
        "每行只改一项，列出能增加匹配的最小调整。",
        "每列只改一項，列出能增加符合人數的最小調整。",
        "Each option shows the smallest change that adds a match.",
    ),
    "ffNew": ("新增", "新增", "New"),
    "ffAll": ("全部", "全部", "All"),
    "ffMatch": ("匹配", "符合", "Match"),
    "ffNear": ("差一项", "差一項", "Miss 1"),
    "ffMiss": ("差多项", "差多項", "Miss 2+"),
    "ffUnknown": ("待核对", "待核對", "Check"),
    "ffGroup": ("按结果筛选", "依結果篩選", "Filter results"),
    "ffResults": ("筛选结果", "篩選結果", "Results"),
    "ffStatus": ("结果", "結果", "Result"),
    "ffFrom": ("对照基准", "對照基準", "Compare with"),
    "ffBase": ("基准", "基準", "Base"),
    "ffCompare": ("对照", "對照", "Compare"),
    "ffEmpty": ("这一组暂无角色", "這一組暫無角色", "No fighters in this group"),
    "ffShowAll": ("查看全部角色", "查看全部角色", "Show all fighters"),
    "ffHow": (
        "发生取首击最早帧。被防和普通命中只比较单个数值。区间、状态后缀、缺值或多条记录均需核对。",
        "發生取首擊最早幀。被防和普通命中只比較單一數值。區間、狀態後綴、缺值或多筆紀錄均需核對。",
        "Startup uses the first active frame. Block and normal hit require one plain number. "
        "Ranges on those fields, state suffixes, missing values and multiple entries need checking.",
    ),
    "ffHint": (
        "点数值查看原招。相同按法也可能有不同用途。",
        "點數值查看原招。相同按法也可能有不同用途。",
        "Select a value to see the move. The same input can serve different purposes.",
    ),
    "ffMissing": ("未单列", "未單列", "Unlisted"),
    "ffInvalid": (
        "链接中的部分设置无效，已恢复相应的默认值。",
        "連結中的部分設定無效，已還原對應的預設值。",
        "Some settings in the link were invalid. Defaults were used for those settings.",
    ),
    "ffDefault": ("默认筛选", "預設篩選", "Default filters"),
}


def words(locale: str) -> dict[str, str]:
    column = ("hans", "hant", "en").index(locale)
    return {key: row[column] for key, row in TEXT.items()}


def _first(row: dict) -> int | None:
    match = re.fullmatch(r"i([0-9]+)(?:[~-]i?([0-9]+))?", row["start"])
    if match:
        first = int(match[1])
        if 0 < first <= int(match[2] or match[1]):
            return first
    return None


def fallback(s: dict, fighters: dict, records: dict) -> str:
    """Render the default intersection with source links, without guessing variants."""
    rows = []
    unknown = 0
    for slug, fighter in fighters.items():
        first, second = (records[slug].get(cmd, []) for cmd in ("df+1", "df+2"))
        if len(first) != 1 or len(second) != 1:
            unknown += 1
            continue
        one, two = first[0], second[0]
        a, b = _first(one), _first(two)
        if a is None or b is None or not re.fullmatch(r"[+-]?[0-9]+", two["block"]):
            unknown += 1
            continue
        if a > 13 or b > 15 or int(two["block"]) < -9:
            continue
        cells = "".join(
            f'<td><a href="{escape(fighter["file"])}#{escape(move["anchor"])}" '
            f'data-action="source">{escape(move[field])}</a></td>'
            for move, field in ((one, "start"), (two, "start"), (two, "block"))
        )
        rows.append(f'<tr><th scope="row">{escape(fighter["name"])}</th>{cells}</tr>')
    headings = (s["fighter"], f'df+1 {s["ffStart"]} ≤ i13',
                f'df+2 {s["ffStart"]} ≤ i15', f'df+2 {s["ffBlock"]} ≥ −9')
    header = "".join(f'<th scope="col">{escape(label)}</th>' for label in headings)
    return (
        f'<div class="static"><h1>{escape(s["finder"])}</h1>'
        f'<p>{escape(s["finderIntro"])}</p><p>{escape(s["ffHow"])}</p>'
        f'<table class="ff-static"><caption>{s["ffDefault"]} · {s["ffMatch"]} {len(rows)}'
        f' / {len(fighters)} · {s["ffUnknown"]} {unknown}</caption>'
        f'<thead><tr>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    )
