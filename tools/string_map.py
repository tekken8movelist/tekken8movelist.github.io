"""String Map presentation, localized examples and compact per-locale snapshots."""

from __future__ import annotations

from html import escape
from string_data import load_branches, load_strings

TYPES = ('HM', 'ML', 'HL', 'HML')

TEXT = {
    "stringsIntro": ("记得上中下，就能查后续。", "記得上中下，就能查後續。", "Start with the hits you remember. See what can follow."),
    "smLookup": ("按判定查", "依判定查", "Hit sequence"),
    "smByInput": ("按指令查", "依指令查", "By input"),
    "smMap": ("全员热图", "全員熱圖", "Heatmap"),
    "smOpponent": ("对手", "對手", "Opponent"),
    "smChoose": ("选择对手", "選擇對手", "Choose an opponent"),
    "smOrder": ("按出招顺序点选", "依出招順序點選", "Tap in order"),
    "smHeights": (["上","中","下","?"], ["上","中","下","?"], ["High","Mid","Low","?"]),
    "smAny": ("不确定", "不確定", "Any hit"),
    "smClear": ("清空", "清除", "Clear"),
    "smUndo": ("退一击", "退一擊", "Undo"),
    "smNoHits": ("选择第一击", "選擇第一擊", "Choose the first hit"),
    "smMax": ("已达本表最长序列。", "已達本表最長序列。", "Longest sequence reached."),
    "smBlock": ("被防帧差", "被防幀差", "On block"),
    "smOptional": ("选填，如 −12", "選填，如 −12", "Optional, e.g. −12"),
    "smFilter": ("筛选", "篩選", "Filter"),
    "smExactHelp": ("帧差按出招方视角填写，仅匹配完整招式的单值。", "幀差以出招方視角填寫，僅比對完整招式的單值。", "Use the attacker’s frame advantage. This filter matches plain numbers on completed moves only."),
    "smWrong": ("请填写带正负号的整数，如 −12 或 +5。", "請填寫帶正負號的整數，如 −12 或 +5。", "Enter an integer such as −12 or +5."),
    "smInput": ("指令或招式名", "指令或招式名", "Input or move name"),
    "smTry": ("如 b+2 或 d/f+1,3", "如 b+2 或 d/f+1,3", "Try b+2 or d/f+1,3"),
    "smCmdHint": ("小写方向是轻点，大写是按住。按指令查也可找滑键、架势等变体。", "小寫方向是輕點，大寫是按住。依指令查也能找滑鍵、架勢等變化。", "Lowercase directions are taps. Uppercase means hold. Search here for stance inputs and other variants."),
    "smButton": ("查找", "查找", "Search"),
    "smFrom": ("已见判定", "已見判定", "Hits so far"),
    "smResults": ("候选招式", "候選招式", "Possible moves"),
    "smCount": ("{g} 组 · {n} 条记录", "{g} 組 · {n} 筆紀錄", "{g} groups · {n} entries"),
    "smCountOne": ("1 组 · {n} 条记录", "1 組 · {n} 筆紀錄", "1 group · {n} entries"),
    "smOnly": ("1 条记录", "1 筆紀錄", "1 entry"),
    "smExact": ("只看完整匹配", "只看完整比對", "Exact matches only"),
    "smAll": ("全部招式", "全部招式", "All attacks"),
    "smBad": ("链接中有无法识别的条件，已忽略。", "連結中有無法辨識的條件，已略過。", "Unsupported filters in the link were ignored."),
    "smNoResults": ("本站没有匹配的记录", "本站沒有符合的紀錄", "No entries match these filters"),
    "smEmpty": ("试试减少一击或清除帧差。特殊判定和未单列的变体可能需要查原表。", "試著減少一擊或清除幀差。特殊判定與未單列的變化可能需要查原表。", "Remove a hit or clear the block filter. Check the move list for special hit levels or unlisted variants."),
    "smCmdEmpty": ("检查方向大小写，或用更短的起手指令。", "檢查方向大小寫，或用更短的起手指令。", "Check capitalization or try a shorter input."),
    "smStop": ("停在这里", "停在這裡", "Stop here"),
    "smNext": ("后续", "後續", "Follow-up"),
    "smOnBlock": ("被防", "被防", "Block"),
    "smDSS": ("按住 F 进入龙构（DSS），被防变为 +5。", "按住 F 進入龍構（DSS），被防變為 +5。", "Hold F to enter DSS. On block this changes to +5."),
    "smLars": ("默认进入 SEN。按住 B 保持站姿，被防为 −11。", "預設進入 SEN。按住 B 保持站姿，被防為 −11。", "Enters SEN by default. Hold B to stay standing at −11 on block."),
    "smPush": ("被防后推开很远，离墙时需要核对反击距离。", "被防後推開很遠，離牆時需要核對反擊距離。", "Large pushback on block. Check your reach away from a wall."),
    "smUnclear": ("原表的被防数值有两个负号，暂不确定。", "原表的被防數值有兩個負號，暫不確定。", "The source lists two minus signs. The block value is unconfirmed."),
    "smUnlisted": ("原表未列判定，请用指令查找这招。", "原表未列判定，請用指令查找這招。", "No hit level is listed. Look up this move by input."),
    "smMore": ("其他变体", "其他變化", "Other variants"),
    "smNoStop": ("停手数据未单列", "停手資料未單列", "Opener not listed separately"),
    "smSource": ("打开打击技表", "開啟打擊技表", "Open attacks"),
    "smRaw": ("原注", "原註", "Source notes"),
    "smBase": ("出招方被防帧差。停手值仅适用于对手收招，不能用来推断下一击能否打断。", "出招方被防幀差。停手值僅適用於對手收招，無法據此推斷下一擊能否打斷。", "Values are from the attacker’s side. A stop value applies only if they stop. It does not tell you whether the next hit can be interrupted."),
    "smShowAll": ("显示其余 {n} 组", "顯示其餘 {n} 組", "Show {n} more groups"),
    "smFewer": ("收起", "收合", "Show less"),
    "smReset": ("恢复洛的示例", "還原洛的範例", "Restore Law example"),
    "smHeatTitle": ("哪些起手可接不同判定？", "哪些起手可接不同判定？", "Which openers have different follow-ups?"),
    "smRange": ("{n} 组派生 · 选择数字查看指令", "{n} 組派生 · 選擇數字查看指令", "{n} branches · Select a count to see the moves"),
    "smHeatHelp": ("每格统计符合条件的起手组数。颜色越亮，组数越多。空格表示本次未筛到，无法据此判断实战频率或角色强弱。", "每格統計符合條件的起手組數。顏色越亮，組數越多。空格代表本次未篩到，無法據此判斷實戰頻率或角色強弱。", "Brighter cells mean more qualifying openers. A dash means none passed these filters. Counts do not measure match frequency or fighter strength."),
    "smBands": (["上 / 中","中 / 下","上 / 下","上中下"],["上 / 中","中 / 下","上 / 下","上中下"],["H / M","M / L","H / L","H M L"]),
    "smTotal": ("合计", "合計", "Total"),
    "smGroups": ("{n} 组", "{n} 組", "{n} groups"),
    "smOne": ("1 组", "1 組", "1 group"),
    "smAllGroups": ("全部分支", "全部分支", "All branches"),
    "smRoster": ("返回热图", "回到熱圖", "Back to grid"),
    "smInspect": ("查完整派生", "查完整派生", "All follow-ups"),
    "smDefinitions": ("上 / 中表示严格样本里同一起手既能接上段也能接中段。三种都有的另列。每组只计一次。", "上 / 中表示嚴格樣本裡同一起手能接上段或中段。三種都有的另列。每組只計一次。", "H = high, M = mid, L = low. H / M means the same opener can lead to either. Openers with all three get a separate column. Each group counts once."),
    "smLawExample": ("洛的中段接下段", "洛的中段接下段", "Law’s mid into low"),
    "smHitMatch": ("判定按第一击起的顺序匹配。问号可代替任一普通判定。", "判定從第一擊起依序比對。問號可代替任一普通判定。", "Match from the first hit. A question mark stands for any high, mid or low."),
    "smSave": ("分享链接会保留对手、判定、可识别的指令或热图选项和键位，不包含自由搜索文字。", "分享連結會保留對手、判定、可辨識的指令或熱圖選項和按鍵，不含自由搜尋文字。", "Links preserve the opponent, hit pattern, recognized input or heatmap selection, and buttons. Free-form search text stays here."),
    "smFree": ("招式名只在本页搜索，选中一条指令后即可分享。", "招式名稱僅在本頁搜尋，選定指令後即可分享。", "Names stay on this page. Select a specific input to share it."),
    "smScope": ("{f} 名角色 · {n} 组派生", "{f} 名角色 · {n} 組派生", "{f} fighters · {n} branches"),
    "smRules": (
        "按判定检索只匹配打击技表里明确列出的上、中、下。热图另取普通方向和按键，每一步对应一击、被防是数字或范围、同一输入有不同后续判定的组。延迟、按住、滑键与转架等变体请再查原表。连携不一定是保证连招。",
        "依判定搜尋只比對打擊技表明確列出的上、中、下。熱圖另取普通方向和按鍵，每一步對應一擊、被防為數字或範圍、同一輸入有不同後續判定的組。延遲、按住、滑鍵與轉換架勢等變化請再查原表。連攜不一定是保證連段。",
        "Hit search uses listed high, mid and low attacks. The heatmap requires simple commands, one hit per step, numeric block values or ranges, and different follow-up levels. Check the original for holds, delays, slides and stance changes. Strings need not be guaranteed combos.",
    ),
}


def words(locale):
    i = ('hans', 'hant', 'en').index(locale)
    return {k: v[i] for k, v in TEXT.items()}


def string_dataset(locale, site):
    """One row per source anchor. Branch references reuse the row without duplicating it."""
    rows = load_strings(locale, site)
    groups = load_branches(rows)
    compact, branches = {}, {}
    for slug, entries in rows.items():
        indexes = {r["anchor"]: i for i, r in enumerate(entries)}
        if len(indexes) != len(entries):
            raise ValueError(f"{slug}: duplicate row target")
        # A sixth element preserves the original label for special or unlisted levels.
        compact[slug] = [
            [r[k] for k in ("cmd", "shape", "block", "name", "anchor")]
            + ([r["level"]] if r["shape"] == "?" else [])
            for r in entries
        ]
        branches[slug] = [
            {**g, **{k: [indexes[r["anchor"]] for r in g[k]] for k in ("children", "more")}}
            for g in groups[slug]
        ]
    return {"strings": compact, "branches": branches}


def fallback(s, fighters, data):
    groups = data["branches"]
    entries = {cmd: (hits, block, label, anchor)
               for cmd, hits, block, label, anchor, *_ in data["strings"]["law"]}
    sample = []
    for cmd in ('b+2,3', 'b+2,3,4', 'b+2,3,d+4', 'df+1,3', 'df+1,3,2'):
        hits, block, label, anchor = entries[cmd]
        sequence = ' · '.join(s["smHeights"]['HML'.index(h)] for h in hits)
        sample.append(f'<tr><th scope="row"><a href="{fighters["law"]["file"]}#{anchor}">'
                      f'<code>{cmd}</code> {escape(label)}</a></th>'
                      f'<td>{sequence}</td><td>{escape(block)}</td></tr>')
    records = []
    for slug, f in fighters.items():
        counts = ''.join(f'<td>{sum(g["endings"] == k for g in groups[slug])}</td>' for k in TYPES)
        records.append(f'<tr><th scope="row"><a href="{f["file"]}#attacks">{escape(f["name"])}</a></th>'
                       f'{counts}<td>{len(groups[slug])}</td></tr>')

    def heads(labels):
        return ''.join(f'<th scope="col">{escape(label)}</th>' for label in labels)

    return (
        f'<div class="static sm-static"><h1>{s["strings"]}</h1><p>{s["stringsIntro"]}</p>'
        f'<table><caption>{s["smLawExample"]}</caption><thead><tr>'
        f'{heads([s["moveName"],s["level"],s["smOnBlock"]])}</tr></thead>'
        f'<tbody>{"".join(sample)}</tbody></table><p><code>b+2,3,4</code> · {s["smDSS"]}</p>'
        f'<h2>{s["smHeatTitle"]}</h2><p>{s["smDefinitions"]}</p>'
        f'<table><thead><tr>{heads([s["fighter"],*s["smBands"],s["smTotal"]])}</tr></thead>'
        f'<tbody>{"".join(records)}</tbody></table><p>{s["smHeatHelp"]}</p></div>'
    )
