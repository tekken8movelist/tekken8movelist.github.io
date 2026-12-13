"""Page-specific search snippets and visible worked examples."""

from __future__ import annotations


# Title, description, question and answer. Examples are rendered with the
# site's current data, even for readers who have turned JavaScript off.
PAGES = {
    "switch": {
        "hans": (
            "铁拳8 换角对照｜两名角色的同指令帧数比较",
            "在铁拳8中换角色，原来常用的招式还能照样用吗？选两名角色和最多六条指令，逐招对比发生帧、被防帧差、普通命中、反击命中和伤害。支持数字、PS5 与 Xbox 键位，可跳到原出招表核对条件，或把这组指令分享给练习伙伴。",
            "换角色后，哪些习惯应该先改？",
            "先查被防帧差。例如 df+2，{king}被防为 {king_block}，{kazuya}为 {kaz_block}。换角后先在练习模式验证对手能否反击。−10 只是复查提示，距离、姿势和推开效果都会影响结果。",
        ),
        "hant": (
            "鐵拳8 換角對照｜兩名角色的同指令幀數比較",
            "在鐵拳8換角色，原本常用的招式還能照樣用嗎？選兩名角色和最多六個指令，逐招比較發生幀、被防幀差、普通命中、反擊命中和傷害。支援數字、PS5 與 Xbox 按鍵，可跳到原出招表核對條件，或把這組指令分享給練習夥伴。",
            "換角色後，哪些習慣應該先改？",
            "先查被防幀差。例如 df+2，{king}被防為 {king_block}，{kazuya}為 {kaz_block}。換角後先在練習模式驗證對手能否反擊。−10 只是提醒，距離、姿勢和推開效果都會影響結果。",
        ),
        "en": (
            "Tekken 8 Switch Lab | Compare Frame Data for Two Fighters",
            "Compare the same input for two Tekken 8 fighters. Check startup, block, hit, counter hit and damage, then share up to six inputs or open the original move.",
            "Which habits should you check when switching fighters?",
            "Start with frames on block. For df+2, {king} is {king_block} and {kazuya} is {kaz_block}. Test the response in practice mode. Crossing −10 is a cue to check range, stance and pushback before assuming a punish.",
        ),
    },
    "explorer": {
        "hans": (
            "铁拳8 全员对比｜查同一指令的发生帧与被防帧差",
            "铁拳8 哪些角色的 df+2 发生最快？在全员对比中选择一个基础指令，查看 {count} 名角色的首击发生帧分布、被防帧差和命中数据。点柱形筛选相同帧数的角色，按发生或被防排序，再打开原招式核对范围、条件和状态后缀。",
            "多少名角色的 df+2 在第 15 帧发生？",
            "本站的 {count} 名角色中，{i15} 名角色的 df+2 最早在第 15 帧命中。点 i15 柱形可筛出这些角色。发生帧相同的招式，判定、距离和被防后的局面仍可能不同。",
        ),
        "hant": (
            "鐵拳8 全員對照｜查同一指令的發生幀與被防幀差",
            "鐵拳8 哪些角色的 df+2 發生最快？在全員對照中選擇一個基礎指令，查看 {count} 名角色的首擊發生幀分布、被防幀差和命中資料。點選長條篩選相同幀數的角色，依發生或被防排序，再開啟原招式核對範圍、條件和狀態後綴。",
            "多少名角色的 df+2 在第 15 幀發生？",
            "本站的 {count} 名角色中，{i15} 名角色的 df+2 最早在第 15 幀命中。點選 i15 長條可篩出這些角色。發生幀相同的招式，判定、距離和被防後的局面仍可能不同。",
        ),
        "en": (
            "Tekken 8 Frame Explorer | Compare One Input Across the Roster",
            "Which Tekken 8 fighters have the fastest df+2? Explore startup across {count} fighters, filter by first active frame and sort by frame advantage on block.",
            "How many fighters have an i15 df+2?",
            "For {i15} of the {count} fighters listed here, df+2 first hits on frame 15. Select the i15 bar to see them. Moves that start on the same frame can still differ in hit level, reach and safety on block.",
        ),
    },
    "review": {
        "hans": (
            "铁拳8 帧数复习｜用翻卡记住发生帧与被防帧差",
            "用铁拳8帧数复习卡练习换角。自选两名角色和一至六条常用指令，先回忆新角色的发生帧与被防帧差，再翻卡核对普通命中和反击命中。可单独重练没记住的招式，切换数字、PS5 或 Xbox 键位，分享练习内容时不会附带成绩。",
            "怎样用一张卡练习换角？",
            "先看原角色的数据，想一想换角后首击早了还是晚了，被防后谁能先动。说出两个数字再翻卡。还没记牢就选「再练一次」，本轮结束后可只重练标记过的指令。",
        ),
        "hant": (
            "鐵拳8 幀數複習｜用翻卡記住發生幀與被防幀差",
            "用鐵拳8幀數複習卡練習換角。自選兩名角色和一到六個常用指令，先回想新角色的發生幀與被防幀差，再翻卡核對普通命中和反擊命中。可單獨重練沒記住的招式，切換數字、PS5 或 Xbox 按鍵，分享練習內容時不會附帶成績。",
            "怎麼用一張卡練習換角？",
            "先看原角色的資料，想一想換角後首擊早了還是晚了，被防後誰能先動。說出兩個數字再翻卡。還沒記牢就選「再練一次」，本輪結束後可只重練標記過的指令。",
        ),
        "en": (
            "Tekken 8 Frame Review | Startup and Block Flashcards",
            "Practice Tekken 8 frame data with flashcards. Recall startup and frames on block for your new fighter, check both moves and retry just the inputs you missed.",
            "How do you practice a new fighter with flashcards?",
            "Use the first fighter as a reference. Does the new move hit earlier or later? Who acts first on block? Say both numbers before you reveal the card. Choose Review again to retry that input at the end of the round.",
        ),
    },
}
