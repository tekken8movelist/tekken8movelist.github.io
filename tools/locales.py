# -*- coding: utf-8 -*-
"""Locale table and hand-written chrome vocabulary for the trilingual site.

Three columns, one place.

**The Simplified column is byte-identical to the literals the generator carried
before this file existed.** That is not a nicety -- it is the acceptance test
for the whole locale refactor: a Simplified page rebuilt through this table
must not change by a single byte, because those URLs hold the site's current
rankings and the spec forbids moving them.

Chrome is authored in all three columns rather than machine-converted between
the Chinese variants. 记法 -> 記法 is mechanical, but 数据 -> 資料 and
视频 -> 影片 are Taiwan vocabulary, not character mapping, and no converter
knows which of those a given string wants. The *corpus* -- move, section and
stance names -- is a different matter and does go through `zh_hant.convert`.

Adding a fourth locale is meant to be config-only: append to `LOCALES`, add a
column to every table below, and the generator picks it up.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from collections.abc import Collection

PUBLIC_ROOT = "https://tekken8movelist.github.io/"
# Simplified owns the existing root URLs. Search can fall back to a different
# language without changing any URL or redirecting visitors.
DEFAULT_LOCALE = "hans"
SEARCH_FALLBACK_LOCALE = "en"


LOCALES = OrderedDict(
    [
        (
            "hans",
            {
                "lang": "zh-CN",
                # the publish root: these URLs must never move
                "dir": "",
                "og": "zh_CN",
                "hreflang": "zh-Hans",
                "short": "简",
                # the language's own name, for prose that has to name it
                "endonym": "简体中文",
                "body_class": "",
            },
        ),
        (
            "hant",
            {
                "lang": "zh-Hant",
                "dir": "zh-Hant",
                "og": "zh_TW",
                "hreflang": "zh-Hant",
                "short": "繁",
                "endonym": "繁體中文",
                "body_class": "loc-hant",
            },
        ),
        (
            "en",
            {
                "lang": "en",
                "dir": "en",
                "og": "en_US",
                "hreflang": "en",
                "short": "EN",
                "endonym": "English",
                "body_class": "loc-en",
            },
        ),
    ]
)


# ---------------------------------------------------------------------------
# Hit-level vocabulary.
#
# The Chinese pages show one glyph per level and put the full reading in a
# title. English spells the level out instead -- 上/中/下 are as short as a
# glyph gets, H/M/L would read as an abbreviation of something the reader has
# not been told. Uppercase Wavu targets (M, L) mean "hits grounded", which is
# why several titles carry a parenthetical the label does not.
# ---------------------------------------------------------------------------

_TARGET_LABELS_ZH = {
    "sm": "特中",
    "sl": "特下",
    "h": "上",
    "m": "中",
    "l": "下",
    "t": "投",
    "sp": "特",
}

_TARGET_LABELS_HANT = {
    "sm": "特中",
    "sl": "特下",
    "h": "上",
    "m": "中",
    "l": "下",
    "t": "投",
    "sp": "特",
}

# The ten-hit table lists one level per hit -- seventeen of them for King.
# Spelled out that is a 590px wall of words in a 374px table and unreadable
# even where it fits, so that one table uses initials. The title attribute
# still carries the word, and the main move table stays spelled out.
_TARGET_LABELS_EN_COMPACT = {
    "sm": "sM",
    "sl": "sL",
    "h": "H",
    "m": "M",
    "l": "L",
    "t": "T",
    "sp": "Sp",
}

_TARGET_LABELS_EN = {
    "sm": "Sp. mid",
    "sl": "Sp. low",
    "h": "High",
    "m": "Mid",
    "l": "Low",
    "t": "Throw",
    "sp": "Sp.",
}

_TARGET_TITLES_ZH = {
    "!": "不可防",
    "h": "上",
    "h!": "上（不可防）",
    "m": "中",
    "m!": "中（不可防）",
    "l": "下",
    "l!": "下（不可防）",
    "l (t)": "下（龙卷）",
    "m (t)": "中（龙卷）",
    "t": "投",
    "t!": "投（不可防）",
    "t(a)": "空中投",
    "t(s)": "站立投",
    "t(w)": "墙边投",
    "th": "上段投",
    "th(g)": "地面投",
    "th(h)": "上段投",
    "th(m)": "中段投",
    "sm": "特中",
    "sl": "特下",
    "SM": "特中（可击中倒地）",
    "SL": "特下（可击中倒地）",
    "sp": "特殊动作",
}

_TARGET_TITLES_HANT = {
    "!": "不可防",
    "h": "上",
    "h!": "上（不可防）",
    "m": "中",
    "m!": "中（不可防）",
    "l": "下",
    "l!": "下（不可防）",
    "l (t)": "下（龍捲）",
    "m (t)": "中（龍捲）",
    "t": "投",
    "t!": "投（不可防）",
    "t(a)": "空中投",
    "t(s)": "站立投",
    "t(w)": "牆邊投",
    "th": "上段投",
    "th(g)": "地面投",
    "th(h)": "上段投",
    "th(m)": "中段投",
    "sm": "特中",
    "sl": "特下",
    "SM": "特中（可擊中倒地）",
    "SL": "特下（可擊中倒地）",
    "sp": "特殊動作",
}

_TARGET_TITLES_EN = {
    "!": "Unblockable",
    "h": "High",
    "h!": "High (unblockable)",
    "m": "Mid",
    "m!": "Mid (unblockable)",
    "l": "Low",
    "l!": "Low (unblockable)",
    "l (t)": "Low (tornado)",
    "m (t)": "Mid (tornado)",
    "t": "Throw",
    "t!": "Throw (unblockable)",
    "t(a)": "Air throw",
    "t(s)": "Standing throw",
    "t(w)": "Wall throw",
    "th": "High throw",
    "th(g)": "Ground throw",
    "th(h)": "High throw",
    "th(m)": "Mid throw",
    "sm": "Special mid",
    "sl": "Special low",
    "SM": "Special mid (hits grounded)",
    "SL": "Special low (hits grounded)",
    "sp": "Special move",
}


STRINGS: dict[str, dict[str, object]] = {
    # -------------------------------------------------------------------
    "hans": {
        "locale": "hans",
        # --- navigation and the title band ---
        "crumb": "全角色出招表",
        "crumbShort": "全角色",
        "crumbAria": "返回全角色出招表",
        "sectionNav": "本页导航",
        "frameData": "帧数表",
        "frameStartup": "发生",
        "frameHeading": "{display}帧数表",
        "frameSearch": "搜索打击技名称或指令",
        "frameSample": "常用指令示例",
        "frameMatches": "匹配招式",
        "frameAll": "查看打击技帧数",
        "frameNote": "发生为首击帧数。被防、命中后的帧差为正时你先行动，为负时对手先行动。",
        "jumpHeat": "热能",
        "jumpPunish": "确反",
        "quickNav": "快速导航",
        "localeAria": "语言 / Language",
        "languageLabel": "语言",
        "localeMissing": "本页暂无{language}版本",
        "themeLabel": "主题",
        "themeAria": "主题",
        "themeDark": "夜间",
        "themeLight": "浅色",
        "notationLabel": "记法",
        "notationAria": "指令记法",
        "ntGfx": "按键图",
        "ntNn": "无数字",
        "ntTxt": "文字",
        "colsLabel": "数据",
        "colsAria": "数据列",
        "colsDmg": "伤害",
        "colsFd": "帧数",
        # the pad-label switch (tools/pad_labels.css). `PS` and `Xbox` are
        # the same in every language and live in the markup, not here.
        "padLabel": "手柄",
        "padAria": "手柄按键",
        "padNum": "数字",
        "legendPad": (
            "<span><b>手柄</b>　默认键位　PS5 / PS4：1=□　2=△　3=×　4=○　·　"
            "Xbox：1=X　2=Y　3=A　4=B　·　上方「手柄」开关可把它们标在按键图上</span>"
        ),
        "pageKind": "铁拳 8 出招表",
        "bioCountry": "国家",
        "bioStyle": "拳法",
        "bioStances": "架势",
        "heroAltSuffix": " · 飞白轮廓角色像",
        # --- section headings; `Alt` is the other-locale line, not "English" ---
        "secThrows": "投技",
        "secThrowsAlt": "THROWS",
        "secAttacks": "打击技",
        "secAttacksAlt": "ATTACKS",
        "secHeat": "热能系统",
        "secHeatAlt": "HEAT",
        "secTen": "十连技",
        "secTenAlt": "10 HIT COMBO",
        "secCombos": "连招",
        "secCombosAlt": "COMBOS",
        "secTips": "进阶攻略",
        "secTipsSub": " · Wavu Wiki 连招数据",
        # --- table headers ---
        "thMove": "招式",
        "thInput": "指令",
        "thStartup": "发生",
        "thDmg": "伤害",
        "thLevel": "判定",
        "thBlock": "被防",
        "thOnHit": "命中",
        "advBlock": "防",
        "advHit": "命中",
        "thSide": "方向",
        "thBreak": "挣脱",
        # --- hit levels ---
        "targetLabels": _TARGET_LABELS_ZH,
        "targetLabelsCompact": _TARGET_LABELS_ZH,
        "targetTitles": _TARGET_TITLES_ZH,
        "targetGrounded": "（倒地）",
        # single glyphs read fine run together; English words do not
        "targetSeparator": "",
        "targetJoin": "、",
        "dash": "—",
        # --- throws ---
        "throwFront": "正面",
        "throwLeft": "左侧",
        "throwRight": "右侧",
        "throwBack": "背后",
        "throwAir": "空中",
        "throwGround": "地面",
        "throwCrouch": "蹲姿",
        "throwWall": "墙边",
        "breakNone": "不可挣脱",
        "breakOr": "或",
        "breakOpposite": "首/末异键",
        "breakLabel": "挣脱 {value}",
        "breakUnknownTitle": "Wavu 未注明挣脱键",
        # --- combos ---
        "comboStarter": "起手",
        "comboRoute": "路线（[数字]=伤害 · T!=回旋 · ~F=按住前 · →=下一招）",
        "comboGeneric": "通用",
        "comboMarkerPrefix": "<br><b>标记</b>：",
        "comboEmpty": (
            "Wavu 连招页当前没有可用路线；占位文本已剔除。"
            "为避免编造，本页暂不补写未经来源验证的连招。"
        ),
        "comboNote": (
            "仅收录 Wavu 连招页实际存在的 {count} 条路线；"
            "原始记法与伤害标注保持不变（方括号数字为该段伤害，如 [25]），"
            "占位内容已剔除，不补写未经来源验证的打法。"
        ),
        # --- legend ---
        "legendJudgementLabel": "判定",
        "legendJudgement": (
            '<span class="hi">上</span>=上段　<span class="md">中</span>=中段　'
            '<span class="lo">下</span>=下段　<span class="sp">特</span>=特殊　'
            '<span class="sp">投</span>=投掷　<span class="sp">!</span>=不可防御'
        ),
        "legendStartupLabel": "发生",
        "legendStartup": "首击冲击帧（i=impact，越小越快，依 Wavu）",
        # suffix letters as defined on wavu.wiki/t/Notation; combinations such as
        # `cg` are not defined there, so only the single letters are explained
        "legendFrames": (
            "<span><b>被防 · 命中</b>　+ 我方先动　− 对方先动　"
            '<span class="sp-plus">蓝</span>=防住也有利　'
            '<span class="sp-punish">红</span>=−10 或更差　CH=康特时</span>'
            "<span><b>后缀（对手状态）</b>　a=浮空　d=倒地　c=蹲姿　g=可防御　"
            "s=踉跄　b=背身　w=撞墙　括号=可受身的帧　大写代码=架势/状态</span>"
        ),
        "legendCount": "{moves} 条源记录 / {visible} 条表内招式 / {frames} 条有发生帧{collapsed}",
        "legendCollapsed": "；十连技的 {count} 条递进源卡合并为完整招式",
        "legendKeys": (
            "<span><b>按键 · 方向</b>　1=左拳　2=右拳　3=左脚　4=右脚　|　"
            "f=前　b=后　u=上　d=下　d/f=前下　d/b=后下　u/f=前上　u/b=后上</span>"
            "<span><b>状态 · 分隔</b>　f,f=前冲　WS=起身中　FC=蹲伏中　SS=横移中　"
            "+=同时按　~=紧接　＊蓄力</span>"
        ),
        "legendGfxLabel": "图形记法",
        "legendGrid": "四键方阵（左上1 右上2 左下3 右下4，亮=按下）",
        "legendTap": "=轻点方向",
        "legendHold": "=按住",
        "legendNeutral": "=回中",
        "legendStanceChip": "架势中",
        "legendStance": "=状态前缀",
        "legendSepLabel": "分隔",
        "legendSeps": "› 接续　+ 方向＋键　~ 紧接　＊蓄力　→ 下一招",
        "legendTornado": "回旋",
        # --- SEO, footer, intro ---
        # (the site's name is not here: it is one name for every locale, in
        # tools/site_identity.py -- Google reads one per host)
        "titleTemplate": "铁拳8 {display}（{canonical}）出招表 | TEKKEN 8 {canonical} Move List",
        # meta description, composed per character by page_description():
        # lead + whichever parts the page actually has + close + tail, trimmed
        # to 160 characters. Bing flags anything under ~100 as too short, and
        # the old one-line template claimed punish data no table carries.
        "descLead": (
            "{display}（{canonical}）《铁拳8》中文出招表：{moves} 招，支持 PS5 与 Xbox 键位。"
            "按招式名或指令查发生帧、被防和命中帧差，另有伤害与判定"
        ),
        "descThrows": "，投技挣脱键",
        "descStances": "，架势：{value}",
        "descHeat": "，热能技",
        "descTen": "，十连技",
        "descCombo": "，1 条 Wavu 连招",
        "descCombos": "，{count} 条 Wavu 连招",
        "descClose": "。",
        "descTail": "TEKKEN 8 {canonical} move list & frame data.",
        "ogImageAltTemplate": "铁拳8 {display}（{canonical}）头像",
        "breadcrumbHome": "首页",
        "breadcrumbPageTemplate": "{display}出招表",
        "introPrimaryTemplate": (
            "本页收录《铁拳8》（TEKKEN 8）{display}（{canonical}）"
            "的 {moves} 招和 {count} 条连招。可切换数字、PS5 和 Xbox 键位，"
            "按招式名或指令查打击技的发生帧、被防和命中帧差。"
        ),
        "introSecondaryTemplate": (
            "The complete TEKKEN 8 {canonical} move list — "
            "full command list, frame data, and combos, written in Chinese."
        ),
        "footSource": "数据来源：",
        "footSourceLink": "Wavu Wiki movelist",
        "footCombos": "打法参考：",
        "footCombosLink": "Wavu Wiki combos",
        "footProfile": "角色资料（国家 · 拳法）来自 ",
        "footOfficial": "TEKKEN 8 官方网站",
        "footNote": "招式名为中文意译，供参考；发生帧表示首击冲击帧。",
        "rosterLabel": "全部角色",
        "refNameTitle": "",
        "legendRefNames": "",
    },
    # -------------------------------------------------------------------
    "hant": {
        "locale": "hant",
        "crumb": "全角色出招表",
        "crumbShort": "全角色",
        "crumbAria": "返回全角色出招表",
        "sectionNav": "本頁導覽",
        "frameData": "幀數表",
        "frameStartup": "發生",
        "frameHeading": "{display}幀數表",
        "frameSearch": "搜尋打擊技名稱或指令",
        "frameSample": "常用指令範例",
        "frameMatches": "符合的招式",
        "frameAll": "查看打擊技幀數",
        "frameNote": "發生為首擊幀數。被防、命中後的幀差為正時你先行動，為負時對手先行動。",
        "jumpHeat": "熱能",
        "jumpPunish": "確反",
        "quickNav": "快速導航",
        "localeAria": "語言 / Language",
        "languageLabel": "語言",
        "localeMissing": "本頁暫無{language}版本",
        "themeLabel": "主題",
        "themeAria": "主題",
        "themeDark": "夜間",
        "themeLight": "淺色",
        "notationLabel": "記法",
        "notationAria": "指令記法",
        "ntGfx": "按鍵圖",
        "ntNn": "無數字",
        "ntTxt": "文字",
        "colsLabel": "資料",
        "colsAria": "資料欄",
        "colsDmg": "傷害",
        "colsFd": "幀數",
        # 手把, not the Mainland 手柄. The five converted pipeline pages reach
        # the same wording through build_legacy_hant.CHROME_FIXES.
        "padLabel": "手把",
        "padAria": "手把按鍵",
        "padNum": "數字",
        "legendPad": (
            "<span><b>手把</b>　預設鍵位　PS5 / PS4：1=□　2=△　3=×　4=○　·　"
            "Xbox：1=X　2=Y　3=A　4=B　·　上方「手把」開關可把它們標在按鍵圖上</span>"
        ),
        "pageKind": "鐵拳 8 出招表",
        "bioCountry": "國家",
        "bioStyle": "拳法",
        "bioStances": "架勢",
        "heroAltSuffix": " · 飛白輪廓角色像",
        "secThrows": "投技",
        "secThrowsAlt": "THROWS",
        "secAttacks": "打擊技",
        "secAttacksAlt": "ATTACKS",
        "secHeat": "熱能系統",
        "secHeatAlt": "HEAT",
        "secTen": "十連技",
        "secTenAlt": "10 HIT COMBO",
        "secCombos": "連招",
        "secCombosAlt": "COMBOS",
        "secTips": "進階攻略",
        "secTipsSub": " · Wavu Wiki 連招資料",
        "thMove": "招式",
        "thInput": "指令",
        "thStartup": "發生",
        "thDmg": "傷害",
        "thLevel": "判定",
        "thBlock": "被防",
        "thOnHit": "命中",
        "advBlock": "防",
        "advHit": "命中",
        "thSide": "方向",
        "thBreak": "掙脫",
        "targetLabels": _TARGET_LABELS_HANT,
        "targetLabelsCompact": _TARGET_LABELS_HANT,
        "targetTitles": _TARGET_TITLES_HANT,
        "targetGrounded": "（倒地）",
        # single glyphs read fine run together; English words do not
        "targetSeparator": "",
        "targetJoin": "、",
        "dash": "—",
        "throwFront": "正面",
        "throwLeft": "左側",
        "throwRight": "右側",
        "throwBack": "背後",
        "throwAir": "空中",
        "throwGround": "地面",
        "throwCrouch": "蹲姿",
        "throwWall": "牆邊",
        "breakNone": "不可掙脫",
        "breakOr": "或",
        "breakOpposite": "首/末異鍵",
        "breakLabel": "掙脫 {value}",
        "breakUnknownTitle": "Wavu 未註明掙脫鍵",
        "comboStarter": "起手",
        "comboRoute": "路線（[數字]=傷害 · T!=迴旋 · ~F=按住前 · →=下一招）",
        "comboGeneric": "通用",
        "comboMarkerPrefix": "<br><b>標記</b>：",
        "comboEmpty": (
            "Wavu 連招頁目前沒有可用路線；佔位文字已剔除。"
            "為避免編造，本頁暫不補寫未經來源驗證的連招。"
        ),
        "comboNote": (
            "僅收錄 Wavu 連招頁實際存在的 {count} 條路線；"
            "原始記法與傷害標註保持不變（方括號數字為該段傷害，如 [25]），"
            "佔位內容已剔除，不補寫未經來源驗證的打法。"
        ),
        "legendJudgementLabel": "判定",
        "legendJudgement": (
            '<span class="hi">上</span>=上段　<span class="md">中</span>=中段　'
            '<span class="lo">下</span>=下段　<span class="sp">特</span>=特殊　'
            '<span class="sp">投</span>=投擲　<span class="sp">!</span>=不可防禦'
        ),
        "legendStartupLabel": "發生",
        "legendStartup": "首擊衝擊幀（i=impact，越小越快，依 Wavu）",
        "legendFrames": (
            "<span><b>被防 · 命中</b>　+ 我方先動　− 對方先動　"
            '<span class="sp-plus">藍</span>=防住也有利　'
            '<span class="sp-punish">紅</span>=−10 或更差　CH=康特時</span>'
            "<span><b>後綴（對手狀態）</b>　a=浮空　d=倒地　c=蹲姿　g=可防禦　"
            "s=踉蹌　b=背身　w=撞牆　括號=可受身的幀　大寫代碼=架勢/狀態</span>"
        ),
        "legendCount": "{moves} 條源紀錄 / {visible} 條表內招式 / {frames} 條有發生幀{collapsed}",
        "legendCollapsed": "；十連技的 {count} 條遞進來源卡合併為完整招式",
        "legendKeys": (
            "<span><b>按鍵 · 方向</b>　1=左拳　2=右拳　3=左腳　4=右腳　|　"
            "f=前　b=後　u=上　d=下　d/f=前下　d/b=後下　u/f=前上　u/b=後上</span>"
            "<span><b>狀態 · 分隔</b>　f,f=前衝　WS=起身中　FC=蹲伏中　SS=橫移中　"
            "+=同時按　~=緊接　＊蓄力</span>"
        ),
        "legendGfxLabel": "圖形記法",
        "legendGrid": "四鍵方陣（左上1 右上2 左下3 右下4，亮=按下）",
        "legendTap": "=輕點方向",
        "legendHold": "=按住",
        "legendNeutral": "=回中",
        "legendStanceChip": "架勢中",
        "legendStance": "=狀態前綴",
        "legendSepLabel": "分隔",
        "legendSeps": "› 接續　+ 方向＋鍵　~ 緊接　＊蓄力　→ 下一招",
        "legendTornado": "迴旋",
        "titleTemplate": "鐵拳8 {display}（{canonical}）出招表・招式表 | TEKKEN 8 {canonical} Move List",
        "descLead": (
            "{display}（{canonical}）《鐵拳8》繁體中文出招表：{moves} 招，支援 PS5 與 Xbox 按鍵。"
            "依招式名稱或指令查發生幀、被防與命中幀差，另有傷害與判定"
        ),
        "descThrows": "，投技掙脫鍵",
        "descStances": "，架勢：{value}",
        "descHeat": "，熱能技",
        "descTen": "，十連技",
        "descCombo": "，1 條 Wavu 連招",
        "descCombos": "，{count} 條 Wavu 連招",
        "descClose": "。",
        "descTail": "TEKKEN 8 {canonical} move list & frame data.",
        "ogImageAltTemplate": "鐵拳8 {display}（{canonical}）頭像",
        "breadcrumbHome": "首頁",
        "breadcrumbPageTemplate": "{display}出招表",
        "introPrimaryTemplate": (
            "本頁收錄《鐵拳8》（TEKKEN 8）{display}（{canonical}）"
            "的 {moves} 招與 {count} 條連招。可切換數字、PS5 與 Xbox 按鍵，"
            "依招式名稱或指令查打擊技的發生幀、被防與命中幀差。"
        ),
        "introSecondaryTemplate": (
            "The complete TEKKEN 8 {canonical} move list — "
            "full command list, frame data, and combos, written in Chinese."
        ),
        "footSource": "資料來源：",
        "footSourceLink": "Wavu Wiki movelist",
        "footCombos": "打法參考：",
        "footCombosLink": "Wavu Wiki combos",
        "footProfile": "角色資料（國家 · 拳法）來自 ",
        "footOfficial": "TEKKEN 8 官方網站",
        "footNote": "招式名為中文意譯，供參考；發生幀表示首擊衝擊幀。",
        "rosterLabel": "全部角色",
        "refNameTitle": "",
        "legendRefNames": "",
    },
    # -------------------------------------------------------------------
    "en": {
        "locale": "en",
        "crumb": "All fighters",
        "crumbShort": "All fighters",
        "crumbAria": "All fighters",
        "sectionNav": "Move list sections",
        "frameData": "Frame data",
        "frameStartup": "Startup",
        "frameHeading": "{display} frame data",
        "frameSearch": "Search attacks by name or input",
        "frameSample": "Sample inputs",
        "frameMatches": "Matching moves",
        "frameAll": "All attack frames",
        "frameNote": "Startup counts frames to the first impact. On block or hit, a positive number means you can act first. A negative number gives your opponent the advantage.",
        "jumpHeat": "Heat",
        "jumpPunish": "Punishers",
        "quickNav": "Quick navigation",
        "localeAria": "Language",
        "languageLabel": "Language",
        "localeMissing": "This page is not available in {language} yet",
        "themeLabel": "Theme",
        "themeAria": "Theme",
        "themeDark": "Dark",
        "themeLight": "Light",
        "notationLabel": "Notation",
        "notationAria": "Command notation",
        "ntGfx": "Buttons",
        "ntNn": "No digits",
        "ntTxt": "Text",
        "colsLabel": "Columns",
        "colsAria": "Table columns",
        "colsDmg": "Damage",
        "colsFd": "Frames",
        "padLabel": "Pad",
        "padAria": "Pad button labels",
        "padNum": "1234",
        "legendPad": (
            "<span><b>Pad</b>　default controller layout　PS5 / PS4: 1=□　2=△　3=×　4=○　·　"
            "Xbox: 1=X　2=Y　3=A　4=B　·　the Pad switch above prints these on "
            "the buttons</span>"
        ),
        "pageKind": "TEKKEN 8 move list",
        "bioCountry": "COUNTRY",
        "bioStyle": "STYLE",
        "bioStances": "STANCES",
        "heroAltSuffix": " · flying-white outline portrait",
        # The `Alt` line is the other locale's name for the section. On the
        # Chinese pages that is English, which is what Wavu and every
        # frame-data site call it -- worth the second line. Running it the
        # other way gives `Throws 投技`, which an English reader cannot read
        # and gains nothing from, so the English column is empty and the
        # generator drops the span entirely.
        "secThrows": "Throws",
        "secThrowsAlt": "",
        "secAttacks": "Attacks",
        "secAttacksAlt": "",
        "secHeat": "Heat",
        "secHeatAlt": "",
        "secTen": "10-hit combo",
        "secTenAlt": "",
        "secCombos": "Combos",
        "secCombosAlt": "",
        "secTips": "Combos & notes",
        "secTipsSub": " · Wavu Wiki combo data",
        "thMove": "Move",
        "thInput": "Input",
        "thStartup": "i",
        "thDmg": "Dmg",
        "thLevel": "Hit",
        "thBlock": "Block",
        "thOnHit": "On hit",
        "advBlock": "Block",
        "advHit": "Hit",
        "thSide": "Side",
        "thBreak": "Break",
        "targetLabels": _TARGET_LABELS_EN,
        "targetLabelsCompact": _TARGET_LABELS_EN_COMPACT,
        "targetTitles": _TARGET_TITLES_EN,
        "targetGrounded": " (hits grounded)",
        # "HighHighMid" is unreadable and breaks mid-word in a 15% column
        "targetSeparator": "/",
        "targetJoin": ", ",
        "dash": "—",
        "throwFront": "Front",
        "throwLeft": "Left",
        "throwRight": "Right",
        "throwBack": "Back",
        "throwAir": "Air",
        "throwGround": "Ground",
        "throwCrouch": "Crouch",
        "throwWall": "Wall",
        "breakNone": "No break",
        "breakOr": " or ",
        # the Break column is 17% of a 1120px body; the full phrase
        # ("opposite of the first or last button") lives in no tooltip, so
        # keep the word that carries the meaning
        "breakOpposite": "Opposite",
        "breakLabel": "Break {value}",
        "breakUnknownTitle": "Wavu does not state the break",
        "comboStarter": "Starter",
        "comboRoute": "Route ([n]=damage · T!=tornado · ~F=hold forward · →=next move)",
        "comboGeneric": "Any",
        "comboMarkerPrefix": "<br><b>Markers</b>: ",
        "comboEmpty": (
            "Wavu's combo page currently lists no usable routes, and its "
            "placeholder text has been stripped. Nothing unsourced is written "
            "in to fill the gap."
        ),
        "comboNote": (
            "Combo routes from Wavu Wiki ({count}). Follow the inputs from left "
            "to right. A number in brackets, such as [25], gives that hit's damage."
        ),
        "legendJudgementLabel": "Hit level",
        "legendJudgement": (
            '<span class="hi">High</span>　<span class="md">Mid</span>　'
            '<span class="lo">Low</span>　<span class="sp">Sp.</span>=special　'
            '<span class="sp">Throw</span>　<span class="sp">!</span>=unblockable'
        ),
        "legendStartupLabel": "i",
        "legendStartup": "startup frames to first impact — lower is faster, per Wavu",
        "legendFrames": (
            "<span><b>Block · Hit</b>　+ you move first　− they move first　"
            '<span class="sp-plus">blue</span> = plus on block　'
            '<span class="sp-punish">red</span> = −10 or worse　'
            "CH = on counter hit</span>"
            "<span><b>Suffix (opponent)</b>　a = airborne　d = downed　"
            "c = crouching　g = can guard　s = stagger　b = back turned　"
            "w = wall crush　( ) = frame they can tech　"
            "capitals = stance or state</span>"
        ),
        "legendCount": "{visible} listed moves · {frames} of {moves} source records have startup data{collapsed}",
        "legendCollapsed": " · {count} partial 10-hit records grouped into full strings",
        "legendKeys": (
            "<span><b>Buttons · directions</b>　1=left punch　2=right punch　"
            "3=left kick　4=right kick　|　f=forward　b=back　u=up　d=down　"
            "d/f=down-forward　d/b=down-back　u/f=up-forward　u/b=up-back</span>"
            "<span><b>States · separators</b>　f,f=dash　WS=while standing　"
            "FC=full crouch　SS=sidestep　+=together　~=immediately after　"
            "＊=charge</span>"
        ),
        "legendGfxLabel": "Notation",
        "legendGrid": "four-button grid (1 LP, 2 RP, 3 LK, 4 RK — lit = pressed)",
        "legendTap": "= tap direction",
        "legendHold": "= hold",
        "legendNeutral": "= neutral",
        "legendStanceChip": "STANCE",
        "legendStance": "= state prefix",
        "legendSepLabel": "Separators",
        "legendSeps": "› follow-up　+ direction & button　~ immediately after　＊ charge　→ next move",
        "legendTornado": "tornado",
        "titleTemplate": "TEKKEN 8 {canonical} Move List · Combos & Frame Data",
        "descLead": "TEKKEN 8 {canonical} move list with {moves} moves",
        "descThrows": ", throw breaks",
        "descStances": ", attacks from {value}",
        "descHeat": ", Heat moves",
        "descTen": ", 10-hit strings",
        "descCombo": " and 1 combo route",
        "descCombos": " and {count} combo routes",
        "descClose": ".",
        "descTail": " Search frame data by name or command and see PS5 or Xbox inputs.",
        "ogImageAltTemplate": "TEKKEN 8 {canonical} portrait",
        "breadcrumbHome": "Home",
        "breadcrumbPageTemplate": "{canonical} move list",
        # Google prints this sentence, not the meta description, as the result
        # snippet (seen on the King and Yoshimitsu results, 2026-12-09), so it
        # is written as one: the pad labels come before the frame columns
        # because a snippet is cut near 160 characters and the title already
        # says "Combos & Frame Data".
        "introPrimaryTemplate": (
            "In TEKKEN 8, {canonical} has {moves} moves listed here. Switch between "
            "1234, PS5 and Xbox inputs. Search frame data by name or command, "
            "or browse the combo routes ({count})."
        ),
        # same rule as the section headings: the Chinese pages carry an English
        # summary that a Chinese reader can use, the reverse helps nobody
        "introSecondaryTemplate": "",
        "footSource": "Data: ",
        "footSourceLink": "Wavu Wiki movelist",
        "footCombos": "Combos: ",
        "footCombosLink": "Wavu Wiki combos",
        "footProfile": "Fighter profile (country · style) from the ",
        "footOfficial": "TEKKEN 8 official site",
        "footNote": (
            "Move names are Wavu Wiki's where Wavu publishes one; the rest are "
            "the project's own descriptions. Startup is frames to first impact."
        ),
        "rosterLabel": "All fighters",
        # Only the English build has moves Wavu never named, so only it needs
        # these. Both earlier attempts marked such rows individually -- a `ref`
        # badge, then italics -- and both made a fifth of the table look
        # broken rather than sourced. The disclosure is page-level now: this
        # line in the legend, the footer note, and a tooltip on the name.
        "refNameTitle": (
            "Wavu Wiki publishes no name for this move; this is the project's "
            "own description of it, not an official name"
        ),
        "legendRefNames": (
            "Where Wavu lists no move name, this guide uses a description. "
            "Hover over a name to check."
        ),
    },
}


# ---------------------------------------------------------------------------
# Notation vocabulary: the `.tk-state` capsules inside the command column.
#
# The command column itself never translates -- d/f+2, WS, FC, SS, CD and qcf
# are the same worldwide. What does localise is the state capsule in front of
# it, and the handful of words the expander splices into a command.
#
# Traditional is derived rather than authored here, unlike the chrome above:
# these are notation labels, so 背身时 -> 背身時 is pure character mapping with
# none of the Taiwan-vocabulary judgement that makes 数据 -> 資料 a human call.
# English is authored, because it is not a conversion at all -- the capsule
# takes Wavu's own stance code, which is what the reader is already looking at.
# ---------------------------------------------------------------------------

_NOTATION_EN = {
    "prefixes": {
        "(Back_to_wall).": "Back to wall",
        "(Opponent_grounded).": "Opponent down",
        "(Airborne).": "vs airborne",
        "hFC.": "FC",
        "FC.": "FC",
        "BT.": "BT",
        "SS.": "SS",
        "WR.": "WR",
        "CH.": "CH",
        "H.": "Heat",
        "R.": "Rage",
    },
    "parryDefault": "Parry",
    "btDefault": "BT",
    "cdDefault": "CD",
    "wrDefault": "WR",
    "levelHigh": " (high)",
    "levelLow": " (low)",
    "chargeTemplate": "* (charge {level})",
    "sidestepRight": "SSR ",
    "sidestepLeft": "SSL ",
    # Chinese state labels end in 中 / 时 / 后; English ones are already whole
    "stateSuffix": "",
    # combo notes are Wavu's own English -- translating them is what the
    # Chinese builds do, and undoing it would be a round trip
    "translateLiterals": False,
    # bare WS / FC / SS capsules keep Wavu's codes in English
    "stanceAbbr": {"WS": "WS", "FC": "FC", "SS": "SS"},
    # nothing to convert: English never goes through the Chinese tables
    "convertLiterals": False,
    # "1+3 (or 2+4)" -- the word between the brackets, so the parser prints it
    # instead of reading it as stray letters
    "orWord": "or",
}

# Leading words the alias table below puts in front of a command. Chinese gets
# these for nothing -- any leading CJK run becomes a capsule whether or not it
# is a declared state -- but a Latin label has to be declared or the tokenizer
# has no way to tell "Left" from two directions and a typo.
_ALIAS_STATES_EN = (
    "Left",
    "Right",
    "Back",
    "Opponent wall-stunned",
    "After two steps",
)

# states the expander produces directly rather than via the prefix table
_EXTRA_STATES_ZH = ("起身中", "横移左", "横移右")

# Wavu id quirks whose normalised form carries a word rather than pure notation.
# Only the ones with a word need a column here; the rest are notation and are
# the same everywhere, so they stay in season2_config.COMMON_COMMAND_ALIASES.
_ALIAS_EN = {
    "left_throw": "Left 1+3 (or 2+4)",
    "right_throw": "Right 1+3 (or 2+4)",
    "back_throw": "Back 1+3 (or 2+4)",
    "back_throw_1+3": "Back 1+3",
    "back_throw_2+4": "Back 2+4",
    "(during_enemy_wall_stun)_1+3": "Opponent wall-stunned 1+3",
    "d+3,1_(wall_stun)": "d+3,1 (wall stun)",
    "fdft.3_(close)": "FDFT.3 (close)",
    "after-2steps+1": "After two steps 1",
}

# English for the stage/heat markers in the combo legend. Every one of these is
# Wavu's own wording, taken from the combo snapshots rather than translated
# back out of the Chinese -- the marker itself is the code Wavu prints, and the
# snapshot names it in prose nearby:
#
#   W!    raven      "Wall splat with T!" heading over W! routes
#   WS!   lee        "f+2,1 (WS!)" in a wall combo; same gloss as W!
#   WT!   leo, nina  only ever inside the "With Tornado" sections
#   WB!   reina      wall-break routes; kazuya "Wall Break, both soft and hard"
#   HWB!  reina      "raw HWB! (one prior wall hit)", the hard case of the above
#   WH!   armor_king "f+1+4 WH! ... Wall Hazard Combo Here"
#   WBl!  kazuya     "!WBl ... Wall Blast Heatsmash"
#   BB!   lee        "u/f+3+4 (BB!)"; move notes say "Balcony Break" 283 times
#   FB!   eddy       "d+4,3 Floor Breaks"
#   FBl!  kazuya     "Floor Blast", the blast counterpart of FB!
#   HB!   lee        "Heat Burst" heading over the H. routes
#   RA    all        move notes say "Rage Art"
_MARKER_LEGEND_EN = {
    "W!": "Wall splat",
    "WT!": "Wall tornado",
    # the one that is not clear-cut: armor_king's template row reads
    # "Wall Blast Combo Here" next to WB!, but reina's WB! routes are wall
    # breaks, kazuya writes "Wall Break, both soft and hard", and HWB! is the
    # hard case of exactly this. Went with the three, not the one.
    "WB!": "Wall break",
    "WH!": "Wall hazard",
    "HWB!": "Hard wall break",
    "BB!": "Balcony break",
    "FB!": "Floor break",
    "FBl!": "Floor blast",
    "WBl!": "Wall blast",
    "HB!": "Heat burst",
    "WS!": "Wall splat",
    "RA": "Rage Art",
}

_NOTATION_ZH = {
    "prefixes": None,  # filled from season2_config.COMMON_PREFIXES by the caller
    "parryDefault": "防反成功后",
    "btDefault": "背身时",
    "cdDefault": "蹲步中",
    "wrDefault": "奔跑中",
    "levelHigh": " （上段）",
    "levelLow": " （下段）",
    "chargeTemplate": "* (蓄{level}段)",
    "sidestepRight": "横移右 ",
    "sidestepLeft": "横移左 ",
    "stateSuffix": "中",
    "translateLiterals": True,
    "stanceAbbr": {"WS": "起身中", "FC": "蹲伏中", "SS": "横移中"},
    "convertLiterals": False,
    "orWord": "或",
}


def notation(
    locale: str,
    common_prefixes: dict[str, str],
    command_aliases: dict[str, str] | None = None,
) -> dict:
    """State-capsule vocabulary for one locale.

    `common_prefixes` / `command_aliases` are season2_config's tables, passed in
    rather than imported so this module stays free of build-time config.
    """
    command_aliases = dict(command_aliases or {})
    if locale == "en":
        vocabulary = {**_NOTATION_EN, "prefixes": dict(_NOTATION_EN["prefixes"])}
        command_aliases.update(_ALIAS_EN)
        # `b+1+3,P` expands to the parry word, which is a capsule in English
        # for the same reason BT is -- there is no CJK run to carry it
        extra = (
            ("WS", "SSL", "SSR")
            + _ALIAS_STATES_EN
            + (_NOTATION_EN["parryDefault"],)
        )
    elif locale == "hant":
        from zh_hant import convert

        vocabulary = {
            **{
                key: (convert(value) if isinstance(value, str) else value)
                for key, value in _NOTATION_ZH.items()
                if key != "prefixes"
            },
            "prefixes": {
                token: convert(label) for token, label in common_prefixes.items()
            },
        }
        command_aliases = {
            token: convert(value) for token, value in command_aliases.items()
        }
        # the combo note dictionary translates into Simplified, so the
        # Traditional build has to convert what comes out of it
        vocabulary["convertLiterals"] = True
        vocabulary["stanceAbbr"] = {
            code: convert(label)
            for code, label in _NOTATION_ZH["stanceAbbr"].items()
        }
        extra = tuple(convert(value) for value in _EXTRA_STATES_ZH)
    else:
        vocabulary = {**_NOTATION_ZH, "prefixes": dict(common_prefixes)}
        extra = _EXTRA_STATES_ZH

    vocabulary["aliases"] = command_aliases
    # the Chinese column is the authored one and Traditional converts it, so
    # only English needs a table of its own here
    vocabulary["markerLegend"] = _MARKER_LEGEND_EN if locale == "en" else None
    # what parse_cmd will accept as a capsule: every prefix label, plus the
    # states the expander splices in without going through the prefix table
    vocabulary["states"] = tuple(
        dict.fromkeys(list(vocabulary["prefixes"].values()) + list(extra))
    )
    return vocabulary


# ---------------------------------------------------------------------------
# Table column shares.
#
# English move names run about 2.5x wider than Chinese (恶魔裂爪 -> Fiendish
# Rend). The room used to be bought with row height rather than column width,
# because narrowing 指令 pushes `b,f+2,1,df+2` out of the 11px tier and into
# .tk-cram at 9px.
#
# The shares below take the room from 判定 instead, which had far more than it
# needs. Measured on the published tables at 1480px (Range over the cell ink,
# converted out of the 1.25 zoom, worst cell of yoshimitsu/king/jin/nina):
#
#     column   share   width   widest ink   slack
#     招式      24%     129px    86px        43px
#     指令      37%     199px   170px        29px
#     发生       9%      48px    30px        18px
#     伤害      15%      81px    58px        23px
#     判定      15%      81px    20px        61px   <-- three quarters unused
#
# 判定 holds at most `中×5` or, in English, three spelled-out levels; it was
# sized as if it held a sentence. Handing most of that back lets both of the
# columns a reader actually reads -- the name and the button maps -- grow,
# and it is what makes the 12px notation tier fit: at 37% the single cell
# `b,f+2,1,df+2` overflowed by 12px, which is why the size was pinned at 11px.
# Widening 指令 is the same lever the note above warned not to reverse.
# ---------------------------------------------------------------------------

# 发生 keeps its 9%. It was cut to 8% here once and the gate stayed green,
# because `td.fr` is in the wrap list -- a startup range does not overflow when
# it runs out of room, it breaks, and `i23~i24` came out as `i23~i2` over `4`.
# Nothing in the geometry gate objects to a legal line break; it took reading a
# screenshot. Treat 发生/伤害 as single-token columns: they must not wrap.
_COLUMNS_ZH = {
    #      招式  指令  发生  伤害  判定
    "move": (27, 41, 9, 13, 10),
    #       招式  指令  发生  方向  伤害  挣脱
    "throw": (19, 37, 9, 8, 15, 12),
}

_COLUMNS_EN = {
    # Every share here is at its floor except 招式, measured across all 41
    # English pages (widest ink per column, out of the zoom, vs the content box):
    #
    #     指令  needs 198.9px -> 40%   (fahkumram f+3,2,4~3*, and the weight-4.5
    #                                   four-part commands generally)
    #     判定  needs  ~50px  -> 12%   armor king's f,n,d,df+1+3 renders one
    #                                   unbreakable run; Chinese writes the same
    #                                   level as a single glyph, hence 11% there
    #     伤害  needs  45.5px -> 11%   jack 1+4*,1
    #     发生  needs   ~35px ->  9%   asuka's i31~i33 broke across two lines
    #                                   at 8%; a wrapped cell reports a NARROW
    #                                   longest line, so the ink measurement
    #                                   called 8% sufficient. Read the column,
    #                                   not the number, when the cell may wrap.
    #     招式         the rest -> 28%  it wraps by design, so it takes what is
    #                                   left and the row height absorbs it
    #
    # Cutting any of the first four puts cells back over their box: 10% 判定
    # overflowed on armor king, leo and eddy, and 39% 指令 overflowed on jin,
    # devil jin, paul and fahkumram by 2px.
    "move": (28, 40, 9, 11, 12),
    # 指令 keeps its Chinese share here too. The brief narrowed it to 28% for
    # the throw table while stating the opposite rule for the move table, and
    # 28% overflows: Jack-8's uf+1+2,d,df+2 needs 156px and gets 150. Side and
    # Break still need more room than one or two glyphs ("Crouch", "No break").
    # 发生 is 9% here for the same reason it is in the move table: at 8% jin's
    # throws showed i12~i14 broken over two lines.
    "throw": (24, 37, 9, 10, 9, 11),
}

TABLE_COLUMNS = {
    "hans": _COLUMNS_ZH,
    "hant": _COLUMNS_ZH,
    "en": _COLUMNS_EN,
}


def table_columns(locale: str, kind: str) -> tuple[int, ...]:
    return TABLE_COLUMNS[locale]["throw" if kind == "throw" else "move"]


def strings(locale: str) -> dict[str, object]:
    return STRINGS[locale]


def _depth(locale: str) -> int:
    return 1 if LOCALES[locale]["dir"] else 0


def page_href(from_locale: str, to_locale: str, filename: str) -> str:
    """Relative link between two locale trees.

    Relative, not absolute, so the tree works the same from a local `docs/`
    server, a `file://` copy and the published root -- the same reason
    AGENTS.md requires relative links on the hub.
    """
    if from_locale == to_locale:
        return filename
    directory = LOCALES[to_locale]["dir"]
    return "../" * _depth(from_locale) + (
        f"{directory}/{filename}" if directory else filename
    )


def asset_href(locale: str, path: str) -> str:
    """Assets live once, at the publish root; locale trees reach up to them."""
    return "../" * _depth(locale) + path


def public_url(locale: str, filename: str) -> str:
    directory = LOCALES[locale]["dir"]
    prefix = f"{directory}/" if directory else ""
    if filename == "index.html":
        return f"{PUBLIC_ROOT}{prefix}"
    return f"{PUBLIC_ROOT}{prefix}{filename}"


def alternate_urls(filename: str, present: Collection[str] = LOCALES) -> dict[str, str]:
    """One hreflang cluster for the HTML head and the XML sitemap."""
    urls = {code: public_url(code, filename) for code in LOCALES if code in present}
    targets = {LOCALES[code]["hreflang"]: url for code, url in urls.items()}
    if "hant" in urls:
        targets["zh-TW"] = urls["hant"]
    for code in (SEARCH_FALLBACK_LOCALE, DEFAULT_LOCALE):
        if code in urls:
            targets["x-default"] = urls[code]
            break
    return targets


def alternate_links(filename: str) -> str:
    """The same head links on every translation of a page."""
    return "\n".join(
        f'<link rel="alternate" hreflang="{language}" href="{url}">'
        for language, url in alternate_urls(filename).items()
    )


def with_alternate_links(markup: str, locale: str, filename: str) -> str:
    """Refresh previously generated links, including stale or duplicated ones."""
    canonical = f'<link rel="canonical" href="{public_url(locale, filename)}">'
    if markup.count(canonical) != 1:
        raise ValueError(f"{locale}/{filename}: expected exactly one canonical link")
    markup = re.sub(
        r'\n?<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", markup
    )
    return markup.replace(canonical, canonical + "\n" + alternate_links(filename))
