# 铁拳8 中文出招表项目 (Tekken 8 Chinese Movelist Sheets)

本项目为铁拳8角色制作**纯中文屏显出招表**,每角色一个自包含 HTML:
`{slug}_tk8_movelist.html`。页面内置三组即时切换(localStorage 记忆):

- **主题**:夜间(默认,`html.dark`)/ 浅色
- **记法**:按键图(图形化,默认)/ 无数字(纯方位)/ 文字(原始记法)
- 每招带**发生帧列**(首击冲击帧,依 Wavu)

> 2026-07 起废弃打印/PDF 流水线(A4 进阶版、weasyprint、夜间版注入均已删除)。
> 历史打印版如需恢复,参考 git/备份或按 `tools/jun_movelist_source_template.html` 的旧结构重做。

## 发布站点 docs/

`docs/` 是 GitHub Pages 的唯一发布根目录。`docs/index.html` 是角色选择画面风格的
导航主页（自包含单文件，无构建），实现定稿的 Movelist Hub 设计系统：
Saira/JetBrains Mono/Noto Sans SC 字体栈；分组小节布局（核心阵容 32 / 第1季 4 /
第2季 4 / 第3季 4，组头 = Saira kicker + 标题 + 计数）；卡片 = 顶部主题色条 +
头像区 + 字母徽标 + 名牌（中文名/英文名，无 → 箭头；无头像时显示斜体水印英文名）；S3 含
「即将上线」占位卡（现仅剩范马勇次郎一张；鲍勃/小罗杰 2026-11 已转为正式卡片；虚线框、不可点、键盘导航跳过）；
图例条（月燕 d/f+2,3 按键图示例 + LP/RP/LK/RK）；搜索时隐藏空分组。
主页**固定夜间版**（2026-07-22 起移除夜/日切换，浅色下特效效果不佳；boot script
无条件加 `html.dark`，忽略 `tk-theme`）；仅与角色页共享 `tk-notation`（gfx/txt）偏好，
角色页自身的夜/日切换不受影响。
角色主题色以角色页实际 `--acc` 为准（设计稿中 jun/clive 两色有出入，未采用）。

主页特效 = **flux v3「电脉·框流」**（2026-07-22 定稿，spec:
`design/specs/2026-07-22-homepage-circuit-pulse-design.md`）：电弧沿卡框环游、
跳电接力到相邻角色（3 条领地链 + 小分区各 1 条），阵型雷击（横扫/纵劈/对角/
十字/外扩/风暴/连锁）每 5~9s 一次；旧色团呼吸降为近静态垫底；悬停光环保留。
QA：`workbench/qa/flux-check.mjs`（28 断言）+ `flux-perception.mjs`（多窗口帧差）；
原型演练场 `workbench/qa/flux-ladder.html`。改参数先动原型再移植，两个 QA 必须过。

- 头像（可选）：放 `avatars/{slug}.png`，再跑 `python tools/build_avatars_webp.py` 生成
  页面实际加载的 `{slug}.webp`（2026-11 起：44 张 PNG 18.5 MB → WebP 1.8 MB；PNG 只留给
  og:image/twitter:image；门禁 `--check` 按 PNG 的 SHA-256 判过期，不看文件时间）。加载成功自动加 `.hasimg` 隐藏水印与字母徽标（避免与人物图重叠）；
  失败 `onerror` 移除 `<img>`，回退为徽标+水印，页面始终完整。
- 新增角色：在对应分组 `.grid` 复制一张 `<a class="card" style="--acc:主题色"
  data-q="中文名 英文名">` 卡片并更新组头计数与搜索行总数；未上线角色用
  `<div class="card soon">` 占位（见 S3 示例）。

## 搜索与性能（2026-11-19 夜间优化，依据 GSC / Bing / Lighthouse 实测）

- **标题**：英文尾巴写 Move List（GSC：用户搜 "move list" 两个词，是 "movelist" 的 4 倍）；
  繁體写 出招表・招式表；站名 `TEKKEN 8 Movelist` 作为名字不动。
- **描述**：`page_description_for()` 按本页实有内容组合（招式数、架势名、十连技、连招条数），
  ≤160 字符；门禁要求全站 100–160 且同语系不重复（Bing 的「太短」阈值约 100）。
- **页脚角色名单**（见上）、**sitemap `<lastmod>`**（按内容哈希，`source/sitemap_lastmod.json`）、
  **`docs/404.html`**（`tools/build_404.py`，全 URL 链接、noindex）。
- **社交卡片**：角色页 `twitter:card=summary`（方形头像）+ `og:image:width/height`；主页保持大图卡片。
- **Lighthouse（移动端）**：角色页性能 100 / SEO 100；无障碍修了触控目标
  （`header_card.css` 的 `pointer: coarse` 规则）、主页 `<main>` 地标与 `--kicker` 对比度
  （#808e9e，三种底色都过 4.5）。主页字体改为 preload 非阻塞后，**首屏头像成了 LCP**——
  前 8 张卡片不得 `loading="lazy"`，第一张 `fetchpriority="high"`；新增卡片时保持这个顺序约定。
- **主页字体**：Noto Sans SC 用 `text=` 只请求该主页实际渲染的字符（`tools/hub_fonts.py`，
  `augment_hub` / `build_hub` 每次重算，门禁校验覆盖）；两条字体链接都是 `media="print"` 低优先级，
  不得阻塞渲染（fonts.googleapis.com 在大陆不可达）。改主页文案后照常跑门禁即可。
- **共享 CSS 内联时去注释**（`tools/css_inline.py`）：设计理由照常写在源 CSS 注释里，
  页面上没有；每个角色页 gzip 29→21 KB。
- **主页 hreflang** 由 `hub_i18n.with_alternates()` 统一生成（简体主页此前漏了，门禁现覆盖主页）。
- **工具**：`tools/indexnow_submit.py`（发布后推 Bing 等）；Google 只能靠 Search Console。
- **站名与图标**（2026-12-08）：Google 在每条结果旁印站名和图标，此前印的是 **「GitHub」加一个空白地球**。
  全站没有任何 `<link rel="icon">`；站名则有四种写法——三个主页各带一份 `WebSite`（两份指向子目录），
  英文角色页的 `og:site_name` 干脆是一整句标题。Google **每个主机只认一个站名、只读根首页的 `WebSite`**，
  拿不准就退回域名级的名字（github.io → GitHub）。现在唯一真值是 `tools/site_identity.py`：
  `SITE_NAME = "TEKKEN 8 Movelist"`；`alternateName` = 两个中文站名 + 小写主机名（Google 文档写明的最后兜底），
  **只挂在根首页**；其余 131 页的 `isPartOf`、两个派生主页的 `WebSite` 同名、同 `@id`、同根 URL、不带别名
  （英文页不能出现中文）。`locales.py` 与 `hub_i18n.py` **不再有 `siteName`**，不要加回去；主页页脚 kicker
  是站名唯一的可见出处。图标 `docs/favicon.ico`（16/32/48）/ `favicon.svg` / `apple-touch-icon.png` 由
  `tools/build_favicon.py` 画出（2×2 按键方阵；需要 Pillow，产物签入，门禁不重画），页面用相对路径引用，
  404 用完整 URL。
- **派生页的结构化数据要跟着页面走**：管线页的繁體/英文副本曾把 `url` / `inLanguage` / 面包屑留在简体页上
  （十页、数月，因为唯一的断言是「有一个 WebPage 节点」）。`site_identity.retarget_structured_data()` 必须在
  **最后一次改标题之后**调用——繁體标题后补的「招式表」此前也没进 `name`。
- **`build_legacy_hant.CHROME_FIXES`**：转换器在 chrome 文案上的已知问题。`全角色→全形色`（s2twp 把「全角」
  当排版术语「全形」，面包屑和顶栏里挂了几个月，不含简体专用字所以字形门禁看不见）；`手柄→手把` 是用词不是错字。
  另外 38 页的 chrome 是 `locales.py` 手写三列，不经过转换器，所以只有这 5 页会中招。
- **搜索摘要是页脚 intro，不是 meta description**（2026-12-09 在金、吉光的英文结果上逐字对上）：
  `introPrimaryTemplate`（管线页在 `legacy_en.PHRASES`）要当摘要来写——约 160 字符处截断，重要的词靠前；
  `<name> has N moves listed here` 这半句别删，它让页面在 "how many moves does X have" 上排第 1。
- **先看抓取日期，再谈改动有没有效**：GSC「设置 → 抓取统计信息 → HTML」逐条列出抓取时间。全站 90 天约 550 次
  HTML 抓取（平均每页三周一次），sitemap 从未被取过；12-09 时 42 个英文角色页里有 24 页自 12-03 发布后没被重抓。
  没被重抓的页面不可能体现改动，前后对比要按每页的抓取日期拆开。

## 角色页标题带（2026-07-25 改版，Claude Design 方案 A「铭牌」）

41 页共用同一张标题带（spec 来源：Claude Design `Character Page · Avatar.dc.html`，
treatment A）：

- **头像编入标题带**：`header > .hero > img`，用横竖双向遮罩 `mask-composite: intersect`
  溶进渐变。选 A 而非 B（边栏）是因为实测——版心 1120px × `zoom:1.25` 后，
  1480px 视口只剩 64px 留白，B 承诺的「表格宽度不变」要 ≥1700px 才成立。
- **深色垫板**：`.hero::before` 是一块同样遮罩、`opacity:.5` 的 `#0a0d11`。头像是
  深底白描，只有 `mix-blend-mode: lighten` 才能抠掉黑底，而 lighten 只在深色背景上
  成立——熊猫/莉莉这类近白主题色下头像会整个消失。垫板让它无论主题色深浅都落在深底上。
- **切换上移**：主题/记法两组切换进入 `.hdrtop` 右侧，与返回面包屑同行。
- **官方档案行** `dl.hdrbio`：国家 · 拳法 · 架势。前两项来自 tekken.com 官方 fighter
  页（`fetch_official_profiles.py` 抓取 → `official_profile_zh.py` 译），架势由
  `stance_sections` + `{key}_zh.json` 的 `section_names` 推导。**不写「定位/打法评价」**
  ——那是主观内容，与「不补写未经来源验证」相抵触。
- **图例按记法切换**（2026-07-25 起 41 页统一，真值 `tools/legend_card.css`）：
  `.legend > .lgtop`（判定/发生，讲的是表格列，恒显）+ `.lgsub.gfx-only`（按键图/无数字）
  与 `.lgsub.txt-only`（文字）互斥。分隔线颜色两家不同，经 `--lg-line` 中转，各自
  在 `.legend` 上绑定一次。管线页原本是逐角色手写的单行「指令说明」，两种记法下都常驻；
  改造时其**专属尾巴原样保留**（凌晓雨的架势表、克莱夫/国光二世的 `qcf`·`~F` 记号、
  洛的 `龙构=龙构架势(DSS)`），登记在 `patch_legacy_pages.py` 的 `LEGEND_EXTRA`——
  那是针对页面手写的内容，无法从任何快照重新生成。
  `page-intro` 从标题带移到页脚。

## 帧数视图（2026-12-03）

每个招式行同时带两组列，一次只显示一组：默认「伤害 + 判定」，标题带「数据」开关切到
「被防 + 命中」（`body.fd-mode`，localStorage `tk-cols`）。起因：标题写着 Frame Data，
页面却只有发生帧；GSC 12 天里搜 frame data 的词展示 130 次、点击 0 次。

- **不加第六、七列**：`TABLE_COLUMNS` 除招式名外都已卡在下限。藏掉一组后，剩下两列仍落在
  第 4、5 个 `<col>` 上，所以几何与默认视图相同。
- **数值一律是 Wavu 原文**，不重算、不补值；只去掉脚注号 `[1]`，空 / `-` / `N/A` 显示 `—`。
  后缀字母含义出自 wavu.wiki/t/Notation；`cg` 这类组合 Wavu 没有定义，图例只解释单字母。
- **上色规则**：整个区间都 > 0 才蓝，整个区间都 ≤ −10 才红（`-12~-8` 不上色）。
- **换行只许在 `~` 和 `/` 之后**（标记里的 `<wbr>`）；`-18d` 断成两行会读成两个数，
  门禁 `brokenFrameValues` 盯这个。
- **帧差属于最后一击**，所以管线页只接受整串匹配（`patch_legacy_pages.advantage_for`），
  与英文名那次「借第一击」是同一个坑；句中带条件词的行显示 `—`。
- 投技表与十连技表没有这一组，不参与切换。
- 共用文件：`frame_columns.css` / `.js`、`frame_advantage.py`。38 个生成器页读
  `source/{key}.json` 的 block/hit/counter_hit；5 个管线页读 `wavu_{key}_adv.txt`
  （`tools/wavu_frames.py` 从保存的 Wavu 页面提取）。

## 手柄键位标注（2026-12-08）

标题带第四组开关「手柄 / 手把 / Pad」：`数字 · PS · Xbox`（`body.pad-ps` / `body.pad-xb`，localStorage `tk-pad`）。
按下的格子不印 1–4，改印该键在手柄上的名字——游戏默认键位 1=□/X、2=△/Y、3=×/A、4=○/B。
起因：GSC 28 天里带 ps5 / controller 的可见查询 181 次展示（`tekken 8 king move list controller` 排第 3.5、
0 点击），而页面从头到尾没出现过 PS5 或 Xbox；只看过游戏内出招表的玩家认的是手柄键，不是 1234。
（带 xbox 的查询只有 1 次展示——需求几乎全在 PS5，Xbox 是顺手带上的。）

- **纯 CSS 叠加，标记不变**：方阵永远是 4 个 `<i>`、顺序 1234，标什么只看 `nth-child`。数字留在 DOM 里
  （复制、文字记法、`.cmd-a11y` 都读它），只是变透明，标签画在 `::after` 上，所以几何与数字模式逐像素相同。
  不要改成替换文本节点。
- **PS 图形是 mask 不是字符**：□ △ ✕ ○ 在多数系统上来自四套字体、四种大小粗细，9px 下总有一个糊成一团。
  mask 是同一种笔画，用 `--tk-bg`（数字原来的颜色）填色，两种主题与所有主题色都不需要单独规则。
  图例与主页的**文字**里用 `×`（U+00D7，任何字体都有）而不是 `✕`（U+2715，会回退到符号字体）。
- **选了就得看得见**：在「文字」或「无数字」记法下点手柄选项，会把记法切回按键图（`pad_labels.js` 点 `#ng`）。
  「无数字」仍是什么都不标，优先于手柄开关。
- **图例行 `.lgsub.lgpad` 不绑定记法**：文字记法里同样是 1234，读者同样想知道按哪个键。
- **映射写在三处**（样式表、三语图例、三个主页的键位说明），
  `test_the_pad_mapping_is_the_same_everywhere_it_is_stated` 要求三处一致——教人按错键比什么都不说更糟。
- **两套页面同一份标记**：`pad_labels.py` 的 `pad_switch()` / `pad_legend()` 由生成器、管线页补丁、英文管线
  构建三处共用；英文管线页与帧数开关同一机制（`swap_frame_chrome` 拿 `locales` 的两列互换），不进 `PHRASES`；
  繁體管线页靠转换 + `CHROME_FIXES` 得到与生成器逐字相同的「手把」。
- 浏览器门禁：每语系一个桌面手柄状态 + 简体一个手机状态，另验「从文字/无数字点 PS 会切回按键图」与刷新保持；
  **带手柄标注时 `graphicalColorsValid` 的预期要反过来**（数字必须透明），这是加状态时第一个会撞上的断言。
- 标题没动（12-03 刚改过，等 12 月中旬的对比）。`(PS5 & Xbox)` 进标题是下一步可选项，不是这次的内容。

## 角色页 → 主页 返回导航

2026-07-24 起 41 页统一带两个回主页入口（spec:
`design/specs/2026-07-24-movelist-back-navigation-design.md`，来源 Claude Design 方案 1a + 2b）：

- **面包屑**：`header#top` 内第一个子元素 `.homerow > a.home`，独占一行，沿用 `.ntgl .seg`
  的白色描边胶囊。纯 `<a href="index.html">`，断 JS 仍可用，是保底入口。
- **上滑浮现顶栏**：`nav.revealbar`（`<body>` 首个子元素），`position:fixed` 默认收在视口外，
  **仅在向上滚动且已离开 banner 时**滑出。收起时同时切 `visibility` —— 只用 `transform`
  位移的元素仍会被 Tab 聚焦。是否"已离开 banner"用 `IntersectionObserver` 观察 `#top` 判定，
  比像素阈值更可靠（`body` 有 `zoom:1.25`，像素常量在两套坐标系间含义不稳）。
- **智能返回**：`[data-home]` 若来源是同源同目录的 `index.html` 则走 `history.back()`，
  保住主页滚动位与搜索词；带修饰键的点击一律放行。

- **页脚角色名单**（2026-11）：每个角色页页脚末尾 `nav.roster` 一行列出全部已上线角色，
  链到同语系同目录页面，当前页为 `aria-current`。名单与顺序**从手写主页的 `a.card` 解析**
  （`tools/roster.py`），占位卡是 `<div>` 所以未上线角色不会出现；繁體走转换器，英文用卡片
  `<i>` 里的英文名（管线页英文版把整段换掉，不进 PHRASES）。起因：此前每个角色页唯一的
  站内入链是主页，GSC 有 8 页「已抓取 - 尚未编入索引」。门禁
  `test_every_character_page_links_every_other_fighter`。

CSS/JS 唯一真值在 `tools/back_nav.css` / `back_nav.js`，**两套页面逐字共用**；因此只依赖
两家都成立的东西（`color: inherit`、写死的 `--bg` 实值），强调色经 `--bn-accent` 中转，
由各自样式块赋值一次。改动后：生成器页重建，管线页跑 `python tools/patch_legacy_back_nav.py`。

## 三语构建（2026-07-26）

站点出三份：简体 `docs/`（`zh-CN`，**URL 一寸不动**，持有现有排名）、繁體
`docs/zh-Hant/`（`zh-Hant`）、英文 `docs/en/`（`en`）。语系表与三列 chrome 文案的
唯一真值是 `tools/locales.py`；`build_season2.py --locale` 可单独构建一支。

- **繁體在构建期转换**，不产生第三份快照。`tools/opencc/` 逐字签入 OpenCC 的四个
  词典，`tools/zh_hant.py` 自己走 s2twp 的三段链——构建因此仍是离线、零依赖、
  逐字节可复现。等价性由 `tools/verify_zh_hant.py` 对真 OpenCC 全语料对拍
  （6924 条 0 不一致），换词典后必须重跑。逐 move id 的例外写 `zh_hant_overrides.json`，
  陈旧条目会让 `check_zh.py` 失败。
- **「简体专用字」的判定有两个条件**：该字不在自己的 STCharacters 候选里（否则
  香格里拉的 `里`、征服者的 `征`、背后的 `后` 会被误杀），**且**整条链真的会改它
  （否则 `峰→峯→峰`、`秘→祕→秘` 这类回环会被误杀）。
- **chrome 文案手写三列**，不机器转换：`记法→記法` 是机械的，但 `数据→資料`
  是台湾用词。语料（招式/分区/架势名）走转换器。
- **英文页不出现任何中文**（2026-07-26 定稿）。唯一例外是语言控件里的 `简`/`繁`
  ——控件用读者的语言标注选项，否则没法用它离开。门禁
  `test_the_english_tree_carries_no_chinese_at_all` 扫的是 `reader_text()`：
  正文 + `<meta>`/`<title>` + `alt`/`aria-label`/`title` 等属性 + **内联脚本里的
  字符串字面量**（`n + ' 名匹配'`、og:description 都是这样漏掉的），只剔除
  CSS/JS 注释。旧版门禁放行「四个双语槽位」，于是 `Throws 投技`、h1 下的 `风间仁`、
  页脚那句中文全都合规通过——**放行槽位就是文案藏身的地方**。
  第二版门禁又栽在同一件事上（2026-07-28 修）：它把整个 `<span class="lcseg">…</span>`
  删掉再扫，而 `aria-label="Language / 语言"` 长在这个元素的开标签上，于是 42 个
  英文页的语言控件一直用中文播报给屏幕阅读器。**豁免的形状必须和规则的形状一致**
  ——规则说的是「简 和 繁 两个字」，豁免却是「一整块区域」，区域里还装着别的东西。
  现在 `reader_text()` 不删除任何区域，两个测试各自只放行**内容恰好等于 `简` 或
  `繁`** 的片段；繁體那侧同理，夹在长句里的 `简` 照旧会被抓住。
- **副标题槽位只有中文页有**：`投技 / THROWS` 里的 THROWS 是 Wavu 和所有帧数站的
  叫法，值一行；反过来 `Throws / 投技` 读者根本读不了。英文列 `sec*Alt` 一律空串，
  `heading_alt()` 直接不输出 span；`<h1>` 的 `<small>` 与页脚 intro 副句同理。
- **Wavu 未命名的招式**（1371 条 / 6275，22%）由 `tools/move_name_en.py` 给出英文
  **描述**（不是官方名）。构成方式是分词合成而非逐条
  罗列：843 个不同中文名共用一张 segment 表，新角色的 `左中踢` 因此自动得到和别人
  一样的英文。**架势词直接从快照挖 Wavu 自己的英文**（section 写成 `PKB (Peekaboo)`），
  所以 `窥视`=Peekaboo 是 Wavu 说的，不是谁定的。`--check` 对 843 条全覆盖，
  接进门禁；`EXPECTED_DESCRIBED_NAMES` 仍锁「Wavu 没给名字」的条数。
  **逐行不做任何视觉标记**（2026-07-27 定稿）。试过两版都退回了：先是 `ref` 角标
  （屏幕上什么都没解释，复制出来是 `Mid Kickref`），后是斜体（「这行长得不一样」）。
  一张表里五分之一的行长得与众不同，读起来像是坏了，而不像在标注来源。
  现在来源声明是**页面级**的：图例 `.lgref` 一行 + 页脚 `footNote`，外加每条名字
  自带的 `title`。`.refname` 这个 span 保留（承载 `title`，也是门禁计数的锚点），
  但只留 `cursor: help`。规则放 `legend_card.css`（两套页面都读那份），
  **不要**放回 `season2_page.css`：5 个管线页不加载它。
- **指令列不翻译**，只有 `.tk-state` 胶囊本地化，英文用 Wavu 码（背身时→BT）。
  胶囊词汇有四个来源，全部经 `locales.notation()`：`COMMON_PREFIXES`、
  `expand_command` 的回退默认值、`COMMON_COMMAND_ALIASES`、以及
  `pipeline.parse_cmd` 的 `STANCE_ABBR`。
- **拉丁胶囊要显式登记**（2026-07-26 修）：`parse_cmd` 原来只把**开头的 CJK 连续段**
  当胶囊，拉丁标签没有这种连续段，于是 `Left_throw`、所有 `BT.` / `H.` 指令都被判成
  杂散字母、整格回退文字——英文页 1732/5946 格是纯文字，中文页只有 10 格。
  现在 `pipeline.latin_states()` 把**非 CJK 且 TOKEN_RE 认不出**的状态词编进 tokenizer
  （`stateword`），`或`/`or` 编成 `orword`；CJK 词一律不进这条路，所以简繁两棵树
  逐字节不变。别名里的引导词（Left/Right/Back…）必须写进 `locales._ALIAS_STATES_EN`，
  中文靠"开头 CJK 一律成胶囊"白拿，拉丁没有这个兜底。
  门禁：`test_every_locale_draws_the_same_commands_graphically` 要求三语回退**格数相等**
  （不是阈值——那 10 格是六方阵上限的设计内回退，三语理应一致）。
- **连招区有两张表容易漏本地化**（2026-07-26 修）：`COMBO_MARKER_LEGEND`
  （`W!=撞墙`）英文列在 `locales._MARKER_LEGEND_EN`，**逐条注明取自哪份 Wavu 快照的
  哪句话**——这些码的展开是 Wavu 用语，不是回译；新增标记必须补英文，
  `test_english_names_every_combo_marker` 会挡。`COMBO_STANCE_ALIASES`
  （eddy MD→曼丁加）过去直接并进 `stance_names`，绕开了 `localized_vocabulary`，
  于是简体胶囊漏进英文页和繁體页；现走 `combo_stance_aliases(key, locale)`。
- **判定列**：英文 1~3 段拼写全称（High/Mid/Low），超过 3 段改用缩写——
  勒罗伊七段连拳拼全称是四行、撑爆行高，十连技十七段更是撑爆整张表；全称留在 title。
- **行高按语系**：中文 38px、英文 46px（`html.loc-en`）。英文靠行高而非列宽换空间，
  指令列在两张表里都保持中文的宽度份额（主表 37%、投技表 34%）——规格把投技表压到
  28% 是错的，实测溢出。
- **主页**：`docs/index.html` 仍手写，另两份由 `tools/build_hub.py` 派生；
  `augment_hub.py` 负责语言控件与 `data-q` 的繁體检索词（三语共用同一份检索索引）。
  卡片链接是相对路径，派生页会**原样继承**——所以 `retarget_missing_pages()` 必须把
  该语系没有的页面改指 `../`，否则 `/en/` 上点风间准就是 404（2026-07-26 修）。
  门禁 `test_all_local_references_resolve_inside_docs` 原来只扫 `docs/*.html` 根目录，
  这正是它漏掉的原因；现已覆盖三棵树。
- **语言控件与「记法」同形**（2026-07-26）：主页 `<span class="lbl">语言</span>`、
  角色页 `.lcgl > .lcl` + `.lcseg`，都是「小标签 + 选项组」，不再用 `文/A` 徽标。
  `.lcgl` 复述了 `.ntgl` 的三条属性而非共用——`.ntgl` 在两套页面里各定义一次，
  `header_card.css` 才是两家都读的那一份。
- `docs/sitemap.xml` 由 `tools/build_sitemap.py` 按磁盘实际页面生成（132 条 URL），
  只给真实存在的语系发 `xhtml:link`。同一次构建还会写出 **`docs/sitemap.txt`**
  （2026-11-25 起）：同一份 URL 列表、同样的顺序、一行一个，robots.txt 两份都列出。
  起因是 GSC 从 2026-08 首次提交起就一直把 XML 报成「Couldn't fetch」，没有读取日期；
  文件本身返回 200、XML 合法，其他 *.github.io 站点也报告过同样的情况。
  门禁要求 txt 与 XML 的 `<loc>` 逐行一致，`--check` 两份都比对。
- **5 个管线页三语齐了**（繁體 2026-07-26，英文 2026-07-27）。繁體从来不需要第三份
  快照——它就是把简体语料过一遍转换器，而这 5 页**自己就是自己的语料**，以简体 HTML
  躺在磁盘上。`tools/build_legacy_hant.py` 直接转已发布页面：先按 `<script>`/`<style>`
  切块，只转**标签之间的文本 + 文案属性 + ld+json 的字符串值**（当 JSON 解析，不做
  模式匹配），CSS、脚本、每一条指令逐字节不动。
  语言控件按**磁盘实际存在**渲染（`patch_legacy_pages.built_locales()`）：有页面就给链接，
  没有就 `.lcgl .off`（`<span>`，不可点、不进 Tab、`title` 说明原因）——控件凭空消失
  读起来像坏了，禁用态读起来才是「还没翻」。三语齐备后这个禁用态已经没有页面会用到，
  但保留着，下次多一个语系还是它。
- **英文管线页**（`tools/build_legacy_en.py` + `tools/legacy_en.py`，2026-07-27）。
  英文不能靠转换得到——招式的英文名不是中文名的变换，它要么是 Wavu 的，要么不存在。
  所以这支是**替换**而非转换：
  - **招式名接 Wavu**。`tools/wavu_{key}_names.txt` 是浏览器抓的 `指令|名字`，用
    `pipeline.candidates()` 按指令回接到行上——就是当初给这 5 页接发生帧的那套映射。
    **只接受整串的名字**（2026-11-19）：`candidates()` 按 `[第一击, 整串]` 排序，对发生帧
    对、对名字错——曾让洛的 `1,2,2,2` 显示成 "Jab"。现在整串在 Wavu 无名或缺席时绝不借
    第一击的名字。招式表 651 行：597 行是 Wavu 的名字，54 行斜体描述。`legacy_en.MOVE_NAMES`
    **优先于** Wavu 匹配：既补接不上的（`d/f+3 命中时 1` 对 Wavu `df+3,1`），也纠正接错卡的
    （条件词截断后变体拿了本招的名字：天照→Amaterasu 而非 Genjitsu），逐条注明 Wavu 出处。
    **不要**为此去改 `candidates`，简体页的帧数据依赖它。门禁
    `test_a_string_never_borrows_another_moves_name` 锁住「一个英文名对应多个招式」只剩
    Wavu 自己的 7 组。
  - **判定列必须重排**。简体页一段一个 span、不加分隔，中文单字连排读得通，英文变成
    `MidThrow`。而且切分并不稳定：同一个 `上上中` 有时 3 个 span 有时 2 个。所以
    `render_hit_levels()` **读字不读标记**，转成 Wavu 记号（`中×5`→5 个 m、`(地)`→
    大写、`!`→`m!`、`(投)`→`m (t)`）后交给生成器的 `render_target()`，
    ≤3 段拼全称、>3 段用缩写这套规则因此和另外 36 页完全一致。
  - **其余文案全部手写**，`legacy_en.PHRASES` 逐条对照（键是页面原文，含 `&amp;`）。
    **没有条目就构建失败并打印出来**——`docs/en/` 无中文不是事后扫出来的，是建不出来。
  - `--report` 只报缺口不写盘；语言控件先挖成占位符再翻译，`简`/`繁` 那个唯一例外
    因此不会混进缺口清单。

## 已完成角色

基础 32 人 + S1 DLC 4 人 + S2 DLC 4 人 + S3 DLC 3 人（国光二世、鲍勃、小罗杰），共 43 页（2026-11）。
S3 末位范马勇次郎尚未发售，主页保留其占位卡。

一次式管线角色（tools/pipeline.py，勿重跑转换）：

| 角色 | 页面主题色 --acc | 帧数据 |
|------|------------|--------|
| 风间准 (Jun) | #7ed6b8 | tools/wavu_jun.txt (125/129) |
| 凌晓雨 (Xiaoyu) | #ff9fce | tools/wavu_xiaoyu.txt (132/136) |
| 国光二世 (Kunimitsu II) | #ff93a6 | tools/wavu_kunimitsu.txt (122/122) |
| 克莱夫 (Clive) | #9db9ff | tools/wavu_clive.txt (95/96) |
| 马歇尔·洛 (Law) | #ffe07a | tools/wavu_law.txt (159/170) |

可重复生成器角色（tools/build_season2.py，源快照在 tools/source/）：

| 角色 | 页面主题色 --acc | 帧数据 |
|------|------------|--------|
| 风间仁 (Jin Kazama) | #6fb3ff | tools/wavu_jin.txt (133/144) |
| 安娜·威廉斯 (Anna Williams) | #e07a8f | tools/wavu_anna.txt (169/184) |
| 法昆拉姆 (Fahkumram) | #6fe0c9 | tools/wavu_fahkumram.txt (158/161) |
| 铠甲王 (Armor King) | #7f8fb3 | tools/wavu_armor_king.txt (168/182) |
| 米亚莉·佐 (Miary Zo) | #c9e896 | tools/wavu_miary_zo.txt (115/130) |
| 三岛一八 (Kazuya Mishima) | #b18cff | tools/wavu_kazuya.txt (132/159) |
| 保罗 (Paul Phoenix) | #ff8087 | tools/wavu_paul.txt (166/177) |
| 金 (King) | #e8a04c | tools/wavu_king.txt (213/254) |
| 拉斯 (Lars Alexandersson) | #8fa8ff | tools/wavu_lars.txt (131/141) |
| 杰克-8 (Jack-8) | #a9cf74 | tools/wavu_jack8.txt (220/229) |
| 妮娜·威廉斯 (Nina Williams) | #d8a9ff | tools/wavu_nina.txt (185/210) |
| 勒罗伊 (Leroy Smith) | #9db4c9 | tools/wavu_leroy.txt (138/147) |
| 风间飞鸟 (Asuka Kazama) | #7fc4e8 | tools/wavu_asuka.txt (156/164) |
| 莉莉 (Lili) | #cdd6e0 | tools/wavu_lili.txt (141/155) |
| 布莱恩 (Bryan Fury) | #9ad0c2 | tools/wavu_bryan.txt (168/175) |
| 花郎 (Hwoarang) | #ff8f4d | tools/wavu_hwoarang.txt (205/220) |
| 克劳迪奥 (Claudio Serafino) | #bcd4ff | tools/wavu_claudio.txt (110/114) |
| 阿苏塞娜 (Azucena) | #d9a878 | tools/wavu_azucena.txt (137/164) |
| 雷文 (Raven) | #9f86d9 | tools/wavu_raven.txt (172/195) |
| 雷欧 (Leo) | #e0c187 | tools/wavu_leo.txt (139/148) |
| 史蒂夫 (Steve Fox) | #84a9e0 | tools/wavu_steve.txt (165/189) |
| 熊 (Kuma) | #c99b6e | tools/wavu_kuma.txt (141/150) |
| 熊猫 (Panda) | #e6e9ee | tools/wavu_panda.txt (134/144) |
| 吉光 (Yoshimitsu) | #7fd6a8 | tools/wavu_yoshimitsu.txt (330/376) |
| 沙欣 (Shaheen) | #e8cf9a | tools/wavu_shaheen.txt (100/105) |
| 德拉古诺夫 (Sergei Dragunov) | #aab6c2 | tools/wavu_dragunov.txt (155/167) |
| 冯威 (Feng Wei) | #b5d98a | tools/wavu_feng.txt (155/169) |
| 李超狼 (Lee Chaolan) | #c39bff | tools/wavu_lee.txt (161/173) |
| 阿丽莎 (Alisa Bosconovitch) | #ffb3c6 | tools/wavu_alisa.txt (172/198) |
| 扎菲娜 (Zafina) | #c98fd0 | tools/wavu_zafina.txt (150/165) |
| 恶魔仁 (Devil Jin) | #a17fe0 | tools/wavu_devil_jin.txt (148/159) |
| 维克多 (Victor Chevalier) | #de9fe6 | tools/wavu_victor.txt (127/139) |
| 蕾娜 (Reina) | #cf9ef0 | tools/wavu_reina.txt (168/192) |
| 艾迪 (Eddy Gordo) | #9fd97f | tools/wavu_eddy.txt (160/176) |
| 莉迪亚 (Lidia Sobieska) | #ffb0a6 | tools/wavu_lidia.txt (151/176) |
| 三岛平八 (Heihachi Mishima) | #ffcf66 | tools/wavu_heihachi.txt (139/152) |
| 鲍勃 (Bob) | #a6d4ff | tools/wavu_bob.txt (163/172) |
| 小罗杰 (Roger Jr.) | #ff8f7a | tools/wavu_roger_jr.txt (126/137) |

`—` 表示 Wavu 快照未给出可用的首击发生帧;常见于当身/防反、架势进入和纯移动
动作,不应凭招式动画推测补值。

## 图形记法组件(设计定稿)

来源:`design/notation-wireframe/`(README + demo.html + tekken-input-notation.css,
生产级 CSS 直接内联进各 HTML)。核心约定:

- 2×2 单色按键方阵 `.tk-b`(1左上 2右上 3左下 4右下;按下 `.on` 实心,未按幽灵格)。
  页面额外规则:指令格里未按键**不显示数字**;「无数字」模式按下键也隐藏数字。
- 方向 = clip-path 粗箭头 `.tk-dir f|b|u|d|df|db|uf|ub`,按住(大写)加 `.hold` 套圈;
  `qcf` 渲染为 d·df·f 三箭头;N = `.tk-n`。
- 状态/条件前缀 = 主题色胶囊 `.tk-state`(背身时/凤凰中/WS→起身中…);
  按键图与箭头恒单色,主题色只用于胶囊与标签(`--tk-acc`,每角色一色)。
- 分隔:`›` 接续 · `+` 方向+键 · `~` 紧接 · `＊` 蓄力 · `→` 下一招(连招);
  `T!`/`CH`/`SWL` 等标记 = `.tk-tbang` 橙色徽标。
- 双 span 结构:`<span class="cmd-gfx">图形</span><span class="cmd-txt">原文</span>`,
  记法切换纯 CSS(body class),断 JS 仍可读。
- 解析守卫:含杂散字母/数字(BnB、H.2、+5)或纯文字的格整格回退原文;
  连招/十连所在全宽区不限方阵数,窄表超 6 个方阵回退文字。

## 新角色流程

1. **数据**:Wavu Wiki 唯一数据源(fandom 已弃用,错误多)。有 Anubis 反爬,
   必须真实浏览器(Claude in Chrome),加载后等 3~4 秒:
   - 出招表 `wavu.wiki/t/{Char}_movelist`:`.movedata` 卡片;**完整指令在卡片 `id`**
     (`{Char}-df+2,3`),`.movedata-startup` 为发生帧;输出含零宽字符需清理,
     结果超长需分片(存 window 变量再 slice)。存为 `tools/wavu_{char}.txt`(`input|startup` 每行)。
   - 连招 `wavu.wiki/t/{Char}_combos`。
2. **基础 HTML**:按 `tools/jun_movelist_source_template.html` 的结构手工制作
   (header/legend/投技/打击技 cols2/架势 lt 表/热能/十连技/tipsPage 攻略区,
   含夜间覆盖 `<style>` 块与 zoom 1.25 注入;翻译准则见下节)。
3. **跑管线**:在 `tools/pipeline.py` 的 CONFIG 加角色条目——
   `acc/acc_ink`(页面主题色/深色变体)、`states`(中文状态词,供胶囊分词)、
   `prefix`(中文前缀→Wavu 记法前缀,如 背身时→BT.、凤凰中→AOP.;
   当身类映射为 "" 或对应序列,查不到自动显示 —)。然后
   `python tools/pipeline.py {char}`(幂等,含 tk-notation 即跳过)。
   管线自动完成:指令图形化、连招表全宽一行一条、3 列架势区改 2×2、
   发生帧列、主题合并与三组切换注入、标题去「夜间版」。
4. **校验**:headless Chrome 全页截图逐段读图
   (`chrome --headless=new --screenshot=... --window-size=1480,6600`),
   另用注入 click 的副本验证 浅色/无数字/文字 三种模式;帧 MISS 列表逐条核对
   (真缺=当身/架势进入,可修=前缀映射缺失)。

### 可重复生成流程（通用，38 角色）

除上述 5 个管线角色外，全部角色（jin + S2 四人 + 2026-07 批量的 31 人 + 2026-11 的鲍勃/小罗杰）都由
`tools/build_season2.py` 从结构化源数据生成，不走一次式 `pipeline.py` 转换：

1. 每角色源快照位于 `tools/source/{key}.json`、`{key}_zh.json`、
   `{key}_combos.json`；对应发生帧索引保存在 `tools/wavu_{key}.txt`。
2. 新角色接入顺序：抓取（见 KNOWLEDGE §7 批量管线）→ 写 `{key}_zh.json`
   （`python tools/check_zh.py {key}` 校验契约：全 ID 覆盖、纯中文、
   stance 前缀完备、按键图零回退）→ 在 `season2_config.py`、
   `test_season2_pages.py`、`validate_season2.mjs` 三处登记
   （期望值用分区/覆盖率脚本推导，勿手算）→ 构建 → 门禁。
3. 运行 `pwsh -File tools\validate_season2.ps1`：单一入口会重建全部自包含 HTML，
   执行生成器与 Law 回归，并用 Playwright 按每角色 10 状态（桌面 6 + 响应式 4）
   校验 UI、几何、裁切、状态恢复与 console 错误（38 角色 × 3 语系共 1140 状态，含帧数视图与手柄标注），另跑
   5 个管线页 × 3 语系 ×（3 记法 + 帧数视图 + 手柄标注）共 75 状态的检查（这些页不在 1140 状态门禁内），并检查
   `docs/` 发布边界、主页链接、头像清单、免责声明与本地资源完整性。
   仅做非浏览器快速检查时可加 `-SkipBrowser`；最终交付不应跳过浏览器门禁。
   `$env:CHARACTERS='jin,king'` 可过滤角色，`$env:SCREENSHOT_DIR` 保留全页截图。
   门禁最后一步是全站扫描 `validate_site_sweep.mjs`（约 90 秒，不受 CHARACTERS 过滤）。
4. 设计内文字回退（>6 方阵窄表）登记在测试的 `EXPECTED_GFX_FALLBACKS`；
   已核实的超大伤害真值（如 Gigaton Punch 199）登记在 `KNOWN_BIG_DAMAGE`。

这些页面有修改时应改源快照或生成器后重建，不要直接手改生成的 HTML。

## 翻译准则(纯中文招式名)

- 日文技名用对应汉字直取:月读、天丛云、白拍子、时雨、彼岸花…
- 神话/FF等专有名词用通行中文译名:审判之雷、十亿核爆、日珥、斩铁剑、昆古尼尔…
- 英文描述性技名意译:White Heron Dance→白鹭之舞、Dragon Wheel Kick→龙车踢。
- 指令保留通用记号:f/b/u/d、d/f、WS、FC、SS、qcf、+、~F;架势名在指令列用中文。
- 判定:High=上、Mid=中、Low=下、Throw=投、!=不可防御;
  Wavu target 列 sl/sm=特下/特中、大写=可击中倒地。
  `!` **印在单元格里**(`中!` / `Mid!` / `M!`,2026-12-08):图例一直在解释 `!`,而 38 个生成器页
  只把它放进 tooltip——115 招、33 个角色的不可防技在表里读起来就是普通的上/中段。
  脚注号(`l[2]`、`m![3]`)不是判定的一部分,先剥掉再查表。
  `ub(m)` / `ub!(m)`(9 招)**保持原样**:Wavu 用了这个记号,但 Notation 页没有定义,招式备注里也没说。
- 页脚署名:`数据来源:Wavu Wiki (wavu.wiki/t/{X}_movelist · {X}_combos) · 打法参考:{来源} · 招式名为中文意译,供参考`

## 排版与主题要点

- 单文件、内联 CSS;字体 "Noto Sans SC"/"Microsoft YaHei",记法组件用等宽栈。
- 夜间样式全部作用域于 `html.dark`(由 head 内 boot script 依 localStorage 先行打标,
  防白闪);浅色 = 无 .dark 时的基础样式 + `.tk-in` light 变量(墨色、关辉光)。
- 屏显缩放:`@media screen { body { zoom: 1.25 } }`(4K 250% 第二屏用)。
- 跨列大区块用布局表格 `table.lt > td.ltc`;架势区超过 2 列会在管线里改 2×2。
- 连招表 `table.cb`:全宽、一条一行、加大行距、起手列右分隔线。
- **白字不压原始主题色**(2026-07-25):41 个 `--accent` 是按"深色页上的点缀"选的,
  都很浅,白字压上去从 3.2:1 一路掉到熊猫的 1.2:1(等于看不见)。凡是白字压角色色的
  表面——分区标题 `h2`、标题带渐变亮端(`--hc-accent`)——一律改用 **`--accent-band`**:
  由 `tools/accent_contrast.py` 把 `--accent` 朝 `--accent-ink` 压深,**逐角色**取
  仍能让白字过 WCAG AA(4.5:1)的最大主题色比例,构建时算成字面 hex 写进页面
  (生成器写 `<body style>`,管线页写注入的 `legacy-chrome` 块)。深色主题色角色因此
  几乎不变,近白色角色让出大部分。**不要给这些表面上的文字加 `opacity`**——band 是按
  不透明白字标定的,`h2 .en` 原来的 `.75` 会把 4.5 打回 3.2。
  门禁两道:`test_site_publication` 逐页算 `--accent-band` 对比度并检查引用,
  浏览器门禁按计算样式实测 `h2` / `h2 .en`(360 生成器状态 + 15 管线状态)。
- **表格正文尺寸的唯一真值是 `tools/table_text.css`**(2026-07-28,41 页共用,
  与 `header_card.css` 同一机制):招式名 11px、按键图 12px、**文字记法的指令 11px**
  (2026-12-03 起;此前继承 `td.cmd` 的 8.5px 底字,屏幕上约 10.6px,比招式名小三成;
  管线页的文字指令同时允许换行,否则会挤进邻格或在手机上撑宽页面)。原来是 9.5px/11px
  (管线页招式名 10.5px,来自 `body` 继承)。
  **这次放大的钱是从判定列出的**——实测 1480px 下判定列占 81px 只放 20px 的字,
  `TABLE_COLUMNS` 因此改成中文 `(27,41,9,13,10)`、英文 `(28,40,9,11,12)`。
  **不先腾出列宽就调字号会适得其反**:37% 下 `b,f+2,1,df+2` 在 11.5px 就溢出,
  唯一出路是把它丢进 9px 收缩档——为了放大反而变小。
  收缩档的档位与阈值一律不动:把档位按比例放大过,溢出数从 2 涨到 6。
  **英文除招式名外全部卡在下限**:指令 198.9px→40%(法昆拉姆 `f+3,2,4~3*`)、
  判定 ~50px→12%(铠甲王 `f,n,d,df+1+3` 有个不可断的长串;中文判定一个字写完,
  所以中文只要 10%)、伤害 45.5px→11%(杰克-8 `1+4*,1`)、发生 →9%。
  **只有招式名能让**,因为它会换行,让出的宽度由行高吸收;再要加宽只能继续压它并抬行高。
- **发生/伤害是单值列,不许折行,而门禁看不见折行**(2026-07-28 的教训):
  `td.fr` 在换行白名单里,列宽不够时它不溢出、只折行,`i23~i24` 变成 `i23~i2` 加 `4`,
  648 状态全绿——是看截图才发现的。而且**「最宽墨迹」这个测量对已折行的格子会失灵**:
  折过之后最长行反而变窄,于是它报告「够用」。发生列因此固定 9%(中英文、主表与投技表
  四处都是)。全站仍有 9 格发生在折行(`i17~18/i19~20`、`i100~279`、吉光蓄力剑等),
  那是真的长值,改动前后一致。
  伤害列的多段串(`10,12,9,5,…`)折行是**设计内**的,别跟着一起「修」。
- **固定行高必须盖住内容自然高度**,否则高行支棱出来、`unevenTables` 报警。
  行高按实测定:中文 38→39px(最高行 38.2px,阿丽莎 `DES.f+1+2,1+2`)、
  英文 46→53px(最高 52px,铠甲王 `Phenomenon Shadow DDT` 占三行);
  `validate_season2.mjs` 的英文区间随之改成 `[65,68]`。
- **管线页的英文招式名原来是被截断的**:那 5 页按中文写的,`td.name` 是 `nowrap`
  加省略号,`背向右拳` 合适,`Back-Turned Right Punch` 就被切掉。修好后
  `docs/en/clive` 那个 **149px 的整页横向溢出也一并消失**——根源就是不换行的
  英文名把架势表撑宽。这 5 页不在 648 状态几何门禁内,所以一直没被发现。

## tools/ 目录

- `KNOWLEDGE.md` — **约定/陷阱/事故教训知识库,新角色动工前必读**
- `pipeline.py` — 一次式转换管线(旧 5 角色;解析器 parse_cmd 被生成器复用)
- `build_season2.py` / `season2_config.py` / `season2_page.css` / `season2_page.js` — 全部生成器角色(38)的可重复页面生成器、配置与前端资源
- `table_text.css` — **41 页共用**的表格正文尺寸(招式名/按键图字号 + 英文名换行);
  生成器与管线页都读,改这里两边都要重新产出
- `header_card.css` / `legend_card.css` / `back_nav.css` / `back_nav.js` — **41 页共用**的
  标题带（头像 + 标题 + 官方档案行）、按记法切换的图例、返回导航（面包屑 + 上滑浮现顶栏）
  唯一真值,由生成器拼进 PAGE_CSS/PAGE_SCRIPT,也由管线页补丁脚本注入;改这里后两边都要
  重新产出
- `patch_legacy_pages.py` — 给 5 个管线页注入同一套标题带、图例与返回导航的幂等补丁脚本
  (另含 `<main>` 地标、页脚/徽标对比度修正，2026-11-19);
  `--check` 模式已接入门禁,页面与共享资源脱节即失败
- `build_legacy_hant.py` / `build_legacy_en.py` / `legacy_en.py` — 5 个管线页的繁體
  （转换已发布的简体页）与英文（招式名接 Wavu 快照、其余文案照 `legacy_en` 的对照表
  替换）产出器;英文的对照表缺任何一条即构建失败
- `wavu_{char}_names.txt` — 5 个管线角色的 `指令|英文名`(浏览器抓取存档,英文页专用)
- `test_legacy_en.py` — 管线页英文的回归:缺口为零、磁盘与产出一致、名字九成来自
  Wavu、斜体与其图例说明不得分家、判定列不得连排
- `fetch_official_profiles.py` / `source/official_profiles.json` — 从
  tekken.com 官方 fighter 页抓取 称号/国家/拳法 的抓取器与快照(离线构建)
- `official_profile_zh.py` — 官方英文档案 → 中文的对照表;遇到未登记词条直接报错,
  绝不让英文漏进纯中文页面
- `accent_contrast.py` — WCAG 对比度与 `band_color()`:把主题色朝其 ink 压深到白字过 AA
  为止,**两套页面共用**,保证是构建期可断言的,而不是 CSS 里赌一把
- `wavu_extract.js` / `wavu_snapshot.py` — Wavu 抓取的两半（2026-11 起签入；7 月那版注入脚本
  只存在于会话 scratchpad，已丢失）。浏览器半边在过了 Anubis 的 wavu.wiki 标签页里注入，
  `TK8.grab('Bob')` 后点红按钮走剪贴板落盘；Python 半边离线把原始抓取转成
  `source/{key}.json` / `_combos.json` / `wavu_{key}.txt`，`--compare` 与现有快照逐字段对比
  （新抽取器对 7 月快照的复现：除 Wavu 自身后来的编辑外逐字段一致）。
  **Wavu 已把多数角色的十连技从招式卡片迁成 wikitable**：刷新时必须带
  `--tables`（`TK8.grabTens` 抓的表格），否则这些角色的十连技会被静默删光。
  表格合成按「每个 10 Hit Combo N 一条链」，表头行不是一击（见 KNOWLEDGE §15）。
- `frame_advantage.py` / `frame_columns.css` / `frame_columns.js` / `wavu_frames.py` — 帧数视图（见上，43 页共用）
- `pad_labels.css` / `pad_labels.js` / `pad_labels.py` — 手柄键位标注（见上，43 页共用）：样式、开关脚本、
  开关与图例行的标记
- `site_identity.py` / `build_favicon.py` — 站名、`WebSite` 结构化数据、图标链接的唯一真值；图标绘制脚本
  （需要 Pillow，产物签入 `docs/`）
- `roster.py` — 页脚角色名单（解析主页卡片，两套页面共用；样式在 `back_nav.css`）
- `build_404.py` — 生成 `docs/404.html`（门禁重建）；`build_sitemap.py` 含按内容哈希的 lastmod
- `carry_translations.py` — Wavu 刷新后承接中文名、十连技按位次命名、列出待人工翻译（流程见 KNOWLEDGE §15）
- `build_avatars_webp.py` / `source/avatar_webp.json` — 头像 WebP 副本与其来源 PNG 的哈希清单
- `indexnow_submit.py` / `docs/{key}.txt` — IndexNow 提交（Bing/Yandex/Naver/Seznam）；
  发布上线后运行。Google 不参与 IndexNow、2023 年起也不收 sitemap ping，走 Search Console。
- `check_zh.py` — 单角色翻译契约检查(ID 覆盖/纯中文/stance 前缀/按键图回退)
- `scan_gfx_fallbacks.py` — 扫描 41 页 td.cmd 未图形化格子（主表回退快查）
- `scan_combo_literals.py` — 连招区 combo-literal 回退清单（分类统计英文残句/架势码/伤害标注；不含 COMBO_STANCE_ALIASES 合并，eddy 的 MD 类别名在构建页生效）
- `test_season2_pages.py` — 数据、分区、DOM 与幂等回归测试(38 角色)
- `validate_season2.ps1` / `validate_season2.mjs` — 重建、回归测试与 1140 状态 Playwright 几何门禁的单一入口(支持 CHARACTERS 过滤)
- `validate_site_sweep.mjs` — 门禁的「宽而浅」一步(2026-11-19):**全部 133 页**(含主页、404、5 个管线页)
  × 360/768/1024/1480 查横向溢出、脚本错误、坏图、表格文字截断,两种主题下查页脚与徽标对比度;
  `SITE_ROOT=` 可指向旧构建证明它会失败。上面那 1140 状态是「深而窄」,两者互补
- `legacy_layout.css` — 只注入管线页:与生成器相同的 1280px 单栏断点(此前 768px 平板横向溢出最多 251px)
- `source/{key}.json` / `{key}_zh.json` / `{key}_combos.json` — 结构化源快照
- `wavu_{char}.txt` — 各角色 input|startup 帧数据(浏览器抓取存档)
- `jun_movelist_source_template.html` — 管线处理前的 Jun 基础 HTML 结构示例
