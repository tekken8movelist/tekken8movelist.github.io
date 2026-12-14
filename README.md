<div align="center">

# TEKKEN 8 · 铁拳8 全角色中文出招表

### 看懂招式，也看懂怎么按。

**高质量中文招式名 · 图形化四键映射 · 三种记法一键切换**

[**简体中文出招表**](https://tekken8movelist.github.io/) · [**繁體中文招式表**](https://tekken8movelist.github.io/zh-Hant/) · [**English move lists**](https://tekken8movelist.github.io/en/)

<sub>当前已发布 43 份角色出招表</sub>

</div>

## 带着同一组指令换角色

| 训练工具 | 试一次 |
| --- | --- |
| [换角对照](https://tekken8movelist.github.io/switch-lab.html) | 对照金与三岛一八的 `df+2`。发生从 i13 变成 i14，被防从 −6 变成 −12。点击招式名可核对原表。 |
| [全员对比](https://tekken8movelist.github.io/frame-explorer.html) | 选择 i15，查看哪些角色的 `df+2` 最早在第 15 帧发生。点角色名即可带回对照。 |
| [派生速查](https://tekken8movelist.github.io/string-map.html) | 只记得对手打了中段、下段？选角色，按判定或指令查后续和被防帧差。点[全员热图](https://tekken8movelist.github.io/string-map.html#fighter=law&mode=map&band=ML)里的数字查看不同结尾。 |
| [按招选角](https://tekken8movelist.github.io/fighter-finder.html) | 用 1–6 项指令与帧数条件筛选角色，查看放宽哪一项能新增哪些人，再进入换角对照。 |

换角对照、全员对比和按招选角使用 36 种基础输入。派生速查从打击技表读取完整指令，并保留各自的原行链接。热图统计符合条件的起手组数，无法据此判断使用频率和对局胜率。已分享的[帧数复习](https://tekken8movelist.github.io/frame-review.html)题组仍可打开。

![TEKKEN 8 铁拳8 全角色中文出招表首页](docs/assets/homepage-preview.png)

![凌晓雨飞白轮廓角色像与完整角色出招表](docs/assets/character-page-preview.png)

以飞白轮廓识别角色；进入后，完整招式、按键、发生帧、判定与伤害在一页展开。

![同一招式的带数字按键图、无数字按键图与标准文字视图](docs/assets/notation-modes-preview.png)

带数字认键位，无数字看位置，`d/f+2, 3` 对照训练模式与社区资料。三种视图一键切换，偏好自动保留。
按键图还能直接标成手柄键位：PS 的 □ △ × ○ 或 Xbox 的 X Y A B（游戏默认键位）。

![译其名，亦解其招——白鹭之舞、最速风神拳与翻滚死亡摇篮固示例](docs/assets/chinese-move-names-preview.png)

招式名结合原文语义、武术语境与作品既有译名逐招整理，并明确标注为非官方中文意译。

## 一页看全，直接开练

**完整招式** · **发生帧** · **判定与伤害** · **架势** · **投技** · **Heat 招式** · **示例连招**

无需安装，手机与桌面浏览器都能直接打开；深浅主题与记法偏好会跨角色保留。

点角色页顶部的「帧数表」，输入招式名或指令，即可对照发生帧、被防和命中帧差。[试查金的帧数表](https://tekken8movelist.github.io/king_tk8_movelist.html#frame-data)，`df+2` 和 `d/f+2` 都能匹配。也可以直接跳到[三岛一八的架势](https://tekken8movelist.github.io/kazuya_tk8_movelist.html#stances)或[小罗杰的连招](https://tekken8movelist.github.io/rogerjr_tk8_movelist.html#combos)。

<div align="center">

[**选择你的角色 →**](https://tekken8movelist.github.io/)

</div>

<details>
<summary><strong>开发与验证</strong></summary>

站点为可直接部署到 GitHub Pages 的静态 HTML。结构化招式与翻译数据位于 [`tools/source/`](tools/source/)；Codex 项目约束见 [`AGENTS.md`](AGENTS.md)，生成管线与构建说明见 [`CLAUDE.md`](CLAUDE.md)。

```powershell
python -m http.server 3000 --directory docs
pwsh -File tools\validate_season2.ps1
```

</details>

## English

Find moves, throws, stances, Heat moves and combos for 43 TEKKEN 8 fighters in English, Simplified Chinese or Traditional Chinese. Switch between button diagrams and text notation, or show the default PS5 and Xbox buttons.

Try [Switch Lab](https://tekken8movelist.github.io/en/switch-lab.html) to compare King and Kazuya’s `df+2`. Open [Frame Explorer](https://tekken8movelist.github.io/en/frame-explorer.html) to see which fighters hit on frame 15. [String Map](https://tekken8movelist.github.io/en/string-map.html) finds follow-ups from high, mid and low hits. Its [heatmap](https://tekken8movelist.github.io/en/string-map.html#fighter=law&mode=map&band=ML) counts qualifying openers for each fighter. [Fighter Finder](https://tekken8movelist.github.io/en/fighter-finder.html) matches fighters across multiple inputs and shows how a one-filter change affects the results.

Search [King’s frame data](https://tekken8movelist.github.io/en/king_tk8_movelist.html#frame-data) by attack name or command. Try `df+2` or `d/f+2` to compare startup and frame advantage on block and hit. You can also jump straight to [Kazuya’s stances](https://tekken8movelist.github.io/en/kazuya_tk8_movelist.html#stances) or [Roger Jr.’s combos](https://tekken8movelist.github.io/en/rogerjr_tk8_movelist.html#combos).

[**Open the English move lists →**](https://tekken8movelist.github.io/en/)

## 来源与声明 / Credits

招式数据整理自 [Wavu Wiki](https://wavu.wiki/)。中文招式名为非官方意译；角色头像为本项目使用生成式 AI 制作的非官方轮廓风格演绎。

本项目为非商业性质的非官方同人项目，仅供个人学习、研究与交流；与 Bandai Namco Entertainment Inc. 无隶属关系，亦未获其赞助或认可。TEKKEN™ 8 及其角色、名称、商标与原始设计的相关权利归 Bandai Namco Entertainment Inc. 及其他相应权利人所有。

Movelist data is compiled from [Wavu Wiki](https://wavu.wiki/). Chinese move names are unofficial reference interpretations. Character portraits are unofficial generative-AI outline-style interpretations created for this project.

This is a non-commercial, unofficial fan project for personal study, research, and discussion. It is not affiliated with, sponsored by, or endorsed by Bandai Namco Entertainment Inc. TEKKEN™ 8 and its characters, names, trademarks, and original designs belong to Bandai Namco Entertainment Inc. and their respective rights holders.
