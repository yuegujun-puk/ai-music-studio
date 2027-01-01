# HOYO-MiX 作曲与编曲心法库（原神 / 崩坏3 / 星穹铁道 / 绝区零）

米哈游旗下 HOYO-MiX（蔡近翰主理，核心作曲/制作人包括陈致逸、苑迪萌、宫奇 Gon、文驰 Vinchi、姜以君等）的音乐之所以“好听又高级”，靠的不是单纯堆大编制，而是**一套高度自洽的创作方法论**。

本文件把官方创作分享（如苑迪萌在上音数字音乐节的《〈原神〉游戏音乐创作心得分享》）、作曲理念与经典曲目技法，拆解成**你能直接写进本 Skill 乐谱的规则、调式、配器与代码**。写奇幻、游戏、二次元、国风史诗、热血催泪纯音乐时，先读本文。

---

## 一、HOYO-MiX 的五条核心创作密码

### 1. 融合公式：管弦为骨 + 民族/地域乐器为魂 + 现代律动为血肉
- **管弦乐做基底**：管弦乐团提供史诗感、声部层次与大众熟悉的“电影感”，旋律可以非常坦诚直白，靠**音色对比**（如钢琴/竖琴独奏 → 弦乐群 → 铜管全奏）来发展音乐，而不是一味变复杂旋律。
- **民族乐器定地域身份**：民乐/异域乐器负责一耳朵听出的“文化坐标”（璃月=五声+民乐，稻妻=日本调式+三味线/尺八，须弥=中东/南亚调式+Ney/Duduk/Bansuri，枫丹=圆舞曲/巴洛克/手风琴/印象派，纳塔=非洲/拉丁律动+班卓琴）。
- **现代流行与地下节奏制造爽点**：不要觉得 Trap、Drum & Bass、重金属、电子、嘻哈和交响乐不搭——HOYO-MiX 最招牌的恰恰是这种融合！
  - 官方实例 1（钟离《尘世闲游》）：**二胡主奏 + 中国民乐 + 慢速 Trap 节奏**。大鼓与低沉特殊音色叠合增加历史厚重感，Trap 的慢速恰好衬出岩神的沉稳威严；高潮气势不足时，官方干脆**给二胡叠上失真效果器**（器乐化时：让 `violin` 高把位旋律与 `guitar.distortion` 或 `guitar.lead` 失真电吉他同度/八度叠奏！），瞬间气势拉满。
  - 官方实例 2（雷电将军演示《何妄何执》）：角色的“双面性”用**管弦/和风 ⇄ Trap / Drum & Bass 的动静、快慢切换**来表现——前段唯美和风弦乐，突然切入高速碎拍电子鼓与重低音，再切回舒缓弦乐。
  - 官方实例 3（《若陀龙王》）：**史诗管弦 + 中国民乐（二胡/京胡、琵琶、笛子、阮）+ 重金属摇滚（降调失真吉他音墙）+ 大鼓战鼓**，外加四言古体合唱的庄严吟诵（纯音乐中用 `pad.choir` 和声铺底替代，见下文）。

### 2. 极短动机贯穿 + 主题回收（Leitmotif）
- **先写“战斗/角色动机”**：每个主题先设计一个 **2～6 个音的短小动机**（包含标志性节奏），然后全曲靠它的重复、模进、倒影、节奏伸缩和换配器衍生出所有段落。动机越短，越容易反复插入不同场景而不显累赘（《原神》各国战斗音乐均源自登录主题曲动机的地域化变奏）。
- **主题回收（伏笔回收）**：把角色早期/前段的旋律主题，在剧情高潮或尾声**换调、换乐器、换速度**重新奏响。例：层岩巨渊动画《生死一刹》回收一年前角色魈 PV 的主题变奏，老玩家听到瞬间破防。纯音乐做法：在主奏弦乐或钢琴尾声里，轻轻重现 Intro 里出现过的那个 4 音小动机，哪怕只出现一次，叙事感立刻拉满。

### 3. 调性与调式双重变换（和声的“呼吸感”与“离调”）
- **调式交替（Modal Interchange）**：陈致逸受拉赫马尼诺夫与民族乐派（穆索尔斯基、里姆斯基-柯萨科夫、巴托克）影响很深，爱用**调性变换 + 调式变换叠加**来中和单调和声。比如 C 利底亚（升 #4）与 C 伊奥尼亚（还原 4）游移交替，主音持续在 C 不动，色彩却忽明忽暗（登录音乐案例）。
- **五声旋律 + 西洋/教会调式和声 + 离调**：中国五声旋律本身只有 1 2 3 5 6，但下方配的和弦可以大胆使用**七和弦、借用和弦、离调与下属方向转调**。在温暖旋律下突然引入 `iv`（小下属）、`bVI`、`bII`（那不勒斯）或向 IV 级方向转调，会产生一种“东方含蓄 + 命运跌宕”的独特张力（如浮舍剧情配乐：五声旋律下频繁离调与下属方向转调表现精神崩溃与牺牲）。

### 4. 节奏拼贴：民族音高 × 现代/爵士律动 × 本土打击乐
- 璃月战斗音乐（如《疾如猛火》《鲜衣游侠》）的底层逻辑：**爵士乐式的摇摆/切分律动**驱动和声，上方跑**五声音阶**旋律，同时打击乐用**锣鼓牌子式的短句重复与重音错位**（中国镲 `china`、梆子 `woodblock`、太鼓 `taiko`）——听觉上既有战斗的兴奋推力，又是鲜明的东方市井烟火气。
- 须弥战斗音乐善用**复合拍与阿拉伯节奏体系（Iqa）**：如 9/8 拍（一小节 4.5 个四分音符拍）里摇曳的复合分组节奏，搭配希贾兹调式，瞬间从 4/4 流行摇滚里跳出来。

### 5. 曲式 = 剧情/战斗阶段推进（给听众“听音乐看画面”的感觉）
专业游戏音乐赏析者常说“听前奏就知道 Boss 在第几阶段”。写游戏/Boss/史诗配乐时，按下面这个**五段情绪曲线**布局（总时长建议 1.5～3 分钟，30 轨以内）：

| 阶段 | 小节参考 | 音乐处理（编曲动作） |
|---|---|---|
| **A. 引子/潜伏** | 4–8 小节 | 低音持续音（Drone）或钢琴/古筝稀疏单音；动机碎片只露一半；`pad.dark`/`pad.warm` 低音量铺底；鼓只敲稀疏心跳（太鼓第 1 拍） |
| **B. 展开/交锋** | 8–16 小节 | 完整和声进行进入；主奏乐器亮出完整主题动机；鼓组进主节奏（Rock 鼓或切分律动），贝斯走 `root5` 或 `octave` |
| **C. 异变/间奏** | 8 小节 | **打破预期**：换调式（如小调转利底亚或多利亚）、换节奏风格（摇滚切 Trap 半速律动，或 4/4 切 3/4/6/8）、或突然只剩民乐 Solo + 竖琴（减法对比） |
| **D. 觉醒/决战高潮** | 8–16 小节 | 进入高潮前先做一个 **1 小节静默/留白（Grand Pause）**（只留一声镲片尾音或鼓滚奏渐强后骤停），随后 `crash` 大镲 + **全铜管齐奏 + 弦乐群高音旋律 + 失真双吉他音墙**砸下！主题动机**升半音/全音重现**（`transpose: 1` 或 `+2`），情绪顶点 |
| **E. 尾声/余韵** | 4–8 小节 | 高潮最后一击后，所有打击乐和失真吉他撤掉，只剩钢琴/八音盒/尺八把动机轻轻弹最后一遍，渐慢收尾（`tempo_change(beat, bpm*0.75, ramp=True)`）或自然延音消散 |

---

## 二、纯音乐怎么表现“人声”（崩 3 印象曲/知更鸟曲器乐化的核心）

本 Skill 产出**纯音乐**（`pad.choir` 是无词和声铺底），但这不妨碍写出《Nightglow》《Rubia》《野火》那种直击人心的力量。关键是把“歌声部分”正确地分配给主奏乐器：

1. **选谁当代唱歌手（Lead Voice）**：
   - 深情/哭腔/摇滚热血 → **电吉他 Solo**：`guitar.lead` 配 `"engine": "synth"`（Karplus-Strong 物理建模支持真实推弦 `bend`、滑音 `slide_to`、揉弦 `vibrato`），`amp` 用 `"lead_drive"` 或 `"crunch"`。长音写 `vibrato: 0.5` 和 `bend`（1～2 半音推弦后保持或释放），极像人声嘶吼与转音！
   - 唯美/圣洁/宿命咏叹 → **小提琴/大提琴独奏**（`violin` / `cello`）或**二胡模拟**（`violin` 高把位加滑音）。注意用 `engine: "synth"` 或 `"sf2"` 都可以，滑音参数在 synth 引擎下更顺滑。
   - 都市甜美/灵动歌姬 → `ep.bell`（铃音电钢）、`synth.saw_lead`（热血二次元歌声替代，非常像《星间旅行》的燃系 Synth Lead）、`synth.supersaw`（电子音浪）或 `sax.alto`（爵士歌姬）。
   - 空灵仙境/牧歌 → `flute`（长笛）、`shakuhachi`（尺八）、`pan_flute`（排箫）。
2. **合唱/戏曲吟唱怎么用 `pad.choir` 写才高级**：
   - **不要写快速旋律**！`pad.choir` 是铺底音色，最适合写 **2～4 小节一换的长音三和弦/五和弦/挂四和弦块**，铺在中高音区（`octave: 3`～`4`），`gain_db` 设在 `-4`～`-8`，`reverb: 0.5`。
   - 模仿**楚辞四言/圣咏吟诵**的节奏：写慢速庄重的大和弦 + 贝斯根音持续（如 `Dm` → `Bb/D` 或低音一直 D），上方铜管或弦乐吹短促的呼应乐句（长-长-短-长节奏），就会有古战场祭歌的苍茫感。
3. **“人声旋律”的写法细节**：
   - 音区控制在 **C4–A5** 之间（模仿人声舒适音区），乐句结尾用 2～4 拍的长音拉满情绪。
   - 乐句之间留 **0.5～1.5 拍休止**（换气口！没有人味的就是一句接一句不停歇的旋律）。
   - 叠音增肥：同一段人声旋律，用两条音色叠奏（如 `violin` + `sax.alto` 或 `guitar.lead` + `synth.saw_lead`），副叠轨音量低 3 dB、声像略偏左右（`pan: -0.12` / `+0.12`），既有厚度又不打架。

---

## 三、民族与异域乐器在本 Skill 里的“替代音色映射表”

本 Skill 预设键是固定集合（见 `presets.py`），**没有名为 `erhu`/`dizi`/`duduk` 的预设键**，但可以用下列真实存在的预设高度还原其神韵（下面写的都是可直接填进 `"instrument"` 的真实键名）：

| 目标民族/异域乐器 | 本 Skill 预设键 `instrument` | 模拟要领（演奏法 + 参数） |
|---|---|---|
| **二胡 / 京胡** | `violin` | 拉弦乐本质相通：在 E4–D6 中高音区演奏，`vibrato: 0.45`～`0.65`，音符衔接用 `slide_to` 滑音（如从下方大二度滑入目标音）+ 长音带悲泣感；`pan` 略偏左或右。京胡更尖：音区再高四度并用短促滑音装饰 |
| **琵琶 / 阮（弹拨扫弦与轮指）** | `shamisen`（偏刚劲）或 `guitar.nylon`（偏圆润） | 琵琶轮指：同一音快速重复 `0.125` 拍间隔、力度 0.4～0.75 波动，连续 2 拍；扫弦用和弦 `strum: 0.012` + 短促力度爆发 |
| **古筝 / 日本筝** | `koto` | **刮奏**：写一串五声音阶从低到高的快速连音（间隔 `0.07`～`0.12` 拍，共 8～14 个音，力度从 0.5 递增到 0.9），最后接主和弦长音！配大混响极仙 |
| **竹笛（曲笛/梆笛）** | `flute`（梆笛可用 `piccolo` 中音区） | 长音加 `vibrato: 0.4`，句首加短倚音装饰（提前 0.125 拍写一个上方二度的 0.1 拍短音），气息感靠乐句间休止 |
| **箫 / 奈伊笛（Ney，土耳其/中东气声笛）** | `shakuhachi`（尺八，自带气声与空灵感） | 箫：C4–A4 中音区慢旋律 + `reverb: 0.5`。奈伊笛：G4–C5 中音区吹 Hijaz 调式，多用 `b2` 半音下行回到主音，尾音轻揉 |
| **杜杜克（Duduk，亚美尼亚双簧管，沧桑沙哑）** | `oboe`（双簧管，GM 68） | **把 `oboe` 压在中低音区 C3–G4** 吹慢板长旋律，减少跳跃，音与音之间平滑连奏，`reverb: 0.35`，`gain_db: -1`。音色非常接近 Duduk！ |
| **班苏里（Bansuri，印度竹笛）** | `flute` | A4–E5 温暖音区，长音 + 大量回音式装饰（如 `E-D-E` 快速环绕后再落长音），配 Tabla 风切分低音鼓或西塔琴持续音 |
| **西塔琴 / 萨兹（Saz）** | `sitar` | 主音旋律前加**大量快速倚音与上下滑音**（在目标音前写 1～3 个极短的半音相邻装饰音 `dur: 0.08`），音阶按调式但用拨弦颗粒感呈现 |
| **乌德琴（Oud，中东鲁特琴）** | `guitar.nylon` | 低把位（A2–E4）弹中东节奏型分解与短促拨弦，音色低沉木质 |
| **马头琴 / 蒙古长调** | `cello` | G3–D4 中音区极慢悠长的旋律，宽颤音 `vibrato: 0.6`，长音之间跨五度/四度开阔跳进 |
| **唢呐（高亢嘹亮、民间庆典或反差幽默）** | `trumpet`（叠 `clarinet` 增亮） | E5–A5 高音区短促断奏，强力度 `vel: 0.95`，配 `taiko` 大鼓 + `china` 大镲，民间吹打乐瞬间成立 |
| **班卓琴（Banjo，美式乡村/纳塔元素）** | `banjo` | 原生预设！快速滚奏分解和弦（`arp` 用 `"up"`，`step: 0.125`），或切分拨弦旋律 |
| **手风琴（Accordion，枫丹街头/法式）** | `accordion` | 原生预设！写三拍子圆舞曲伴奏或巴黎街头小调旋律（多利亚/和声小调） |

**打击乐额外神器**（鼓轨 `drums` pattern 的字典键或 `drum_notes` 的 `"drum"` 字段）：
- `china`（中国大镲）：国风战斗重音点缀，比 `crash` 更有江湖杀气！
- `taiko`（太鼓/大鼓，鼓件名或乐器预设 `taiko`）：低频战鼓重击；用乐器预设 `"taiko"` 时它是独立的旋律打击乐轨（可以写不同音高的鼓点！）。
- `woodblock`（木鱼/梆子）：戏曲锣鼓点、国风轻快打击。
- `conga_low` / `conga_high_open` / `bongo_low` / `shaker` / `claves` / `tambourine`：拉丁、非洲、须弥雨林与纳塔部落律动必备。
- 鼓件名完整列表可运行 `python3 <技能目录>/scripts/music_studio.py instruments --drums` 查看。

---

## 四、分地区/作品风格配方速查表

### 1. 原神七国地域风格（写奇幻大陆配乐时直接套用）
| 地域原型 | 调式与和声 | 主力配器（本 Skill 键名） | 节奏与结构密码 |
|---|---|---|---|
| **蒙德**（欧陆田园/自由） | **利底亚 `lydian`**（#4 漂浮感）与 `major` 交替；进行 `lydian_dream`（`Imaj7-II`）、`royal_road`、重属 `V/V` 回主调 | `flute`/`oboe`/`clarinet` 木管主奏、`strings.ensemble`、`strings.pizzicato`（拨弦跳跃）、`harp`（竖琴分解）、`horn`/`brass.section`（明亮号角） | 3/4 或 4/4，BPM 100–125；木管活泼断奏 + 弦乐拨奏伴奏，高潮铜管长音号角把主题托向天空 |
| **璃月·山水抒情**（东方仙境） | 五声 `major_pentatonic`（宫调）或 `minor_pentatonic`；和声多用 `sus2`、`add9`、借用和弦 `bVI`/`iv`、离调与下属转调；进行 `chinese_sus`、`canon` 变体 | `koto`（古筝刮奏/分解）、`flute`（竹笛主奏）、`violin`（二胡替代主奏/副旋律）、`harp`、`strings.slow`、稀疏 `taiko` | BPM 60–85；大留白（音符少、延音长、休止多），五声旋律配七声华丽和声，山水空镜感 |
| **璃月·市井/战斗**（国风爵士×摇滚×民乐） | 五声旋律叠爵士/摇滚和声（`epic_battle`、`andalusian`、`komuro` 或爵士 `4536`），穿插 `bVI`/`bII` 离调 | `shamisen`（琵琶）、`koto`、`violin`（二胡 Solo 与失真电吉他叠奏）、`guitar.distortion` 双轨、`bass.pick` | BPM 128–150；鼓组爵士/摇滚切分 + 锣鼓牌子（`china`/`woodblock`/`taiko` 短句重音重复）；中段民乐独奏，尾段电吉他音墙 |
| **璃月·民乐 Trap**（钟离式神性） | 五声调式（如 C/D 五声）+ 小调色彩低音；和声少而稳（`i` → `bVI` 两和弦慢换即可，凸显神性不动如山） | `violin`（二胡式旋律，`vibrato` 浓）+ `guitar.lead` 失真叠层（高潮）、`koto`、`bass.808`（下潜滑音低音，长音 `glide` 可用 `slide_to`） | **BPM 65–78（Trap 半速感）或 130–150（双踩感写 808_hat 32 分滚奏）**：`drumkit.tr808`，`808_kick` 稀疏重击 + `808_hat` 16 分快速滚奏 + 反拍军鼓 `snare`/`clap` |
| **稻妻**（和风/雷樱/武士） | 日本调式 `miyako_bushi`（都节 0 1 5 7 8）、`hirajoshi`（平调子 0 2 3 7 8）、`in_sen`；`miyako_bushi` 写旋律时和声多用开放四五度或 `i - bVII` 避免三音冲突 | `shakuhachi`（尺八，长音+滑音）、`shamisen`（三味线快拨与切分）、`koto`、`taiko`（太鼓连打）、`strings.ensemble`、`guitar.metal`（雷神摇滚面） | 两种模式切换：**A. 慢 Trap/史诗摇滚**（BPM 75 或 140 half-time）铺垫压迫；**B. 极速 Drum & Bass**（BPM 165–175，碎拍鼓 `kick` 落第 0、2.5 拍，`snare` 落第 1、3 拍）配三味线疾走旋律——还原雷神“动与静”的双面性 |
| **须弥·雨林/沙漠**（中东/波斯/南亚） | **希贾兹 `hijaz`**（0 1 4 5 7 8 10）与 **`double_harmonic`**（0 1 4 5 7 8 11，赤王陵法老感）；和声以 `I - bII`（如 `D - Eb`）大二度摩擦为特色；或 `andalusian` | `shakuhachi`（奈伊笛 Ney）、`oboe`（杜杜克 Duduk，低中音区慢吹）、`flute`（班苏里）、`sitar`（西塔/萨兹装饰）、`strings.ensemble`（**单音齐奏或八度齐奏**） | 复合拍 **9/8（4.5 拍/小节）或 7/8（3.5 拍/小节）**，BPM 110–135；弦乐写低音 Ostinato 固定音型，木管吹带增二度跳进的长线条旋律 |
| **枫丹**（法式浪漫/审判/水） | 德奥圆舞曲 `major` 与印象派色彩交替；多用 `maj9`、`6/9`、`aug`（增三和弦）与 `wholetone` 全音阶片段；爵士乐段用 `four_three_six_jazz` | `accordion`（手风琴）、`harpsichord`（巴洛克羽管键琴复调跑动）、`piano.grand`、`strings.pizzicato`（圆舞曲伴奏）、`violin`/`sax.alto`、`vibraphone` | **3/4 圆舞曲**（BPM 135–165，“嘭-恰-恰”：第 1 拍低音根音/五音，第 2、3 拍上方和弦拨奏）；或用 **6/8**（3 拍/小节）写波光粼粼的波浪式琶音与回旋曲式（主题-插部-主题重现） |
| **纳塔**（部落火焰/热血非洲拉丁） | 大调/混合利底亚 `mixolydian`（`I - bVII - IV` 摇滚号角感）与 `dorian`；明亮宏大 | `brass.section`（高亢铜管）、`banjo`（班卓琴）、`guitar.crunch`/`guitar.distortion`、`bass.pick`、部落鼓群（`taiko` + `conga_*` + `bongo_*` + `tambourine`）、`pad.choir` 圣咏托底 | **复节奏（Polyrhythm）**：底鼓/大鼓在 4 拍框架里敲出三连音跨拍重音（3 对 4），或用 `euclidean_rhythm` 生成部落鼓型；BPM 118–135，热情舞蹈与运动会式昂扬感 |

### 2. 崩坏 3 / 崩坏：星穹铁道 / 绝区零风格配方
- **《Nightglow》式（悲壮摇滚救赎）**：
  - BPM 68～76（柔板叙事）或 136～152（双速感摇滚）。调性：D 小调 / G 小调（摇滚顺手调）。
  - 结构：钢琴 + 大提琴压抑独白（`sad_piano` 或 `i - bVI - III - VII`）→ 鼓组与清音吉他渐进 → 副歌摇滚爆发（`hope_lift`：`i - bVI - bVII - bIII`，从 Am-F-G-C 奔向关系大调，歌词“把不完美的故事变成期待的样子”那股劲儿）→ 电吉他推弦 Solo 代唱高潮旋律 → 尾奏钢琴独留最后一个和弦。
- **《Starfall》式（空灵电音转辉煌大调）**：
  - BPM 90–105（half-time 鼓感）。开头 `pad.glass` + `pad.warm`（`sidechain` 微开）+ `music_box`/`piano.grand` 高音稀疏分解，营造宇宙孤独感；和声从 `vi` 小调色彩（如 F#m）缓缓滑向大调；副歌切**关系大调**并铺 `Cmaj9`/`Dmaj9` 式宽广和弦（用 `color_style="lush"`），主旋律用纯四度/五度向上跳进（如 `G4→C5→D5`），象征“纵使黑暗，仍仰望星光”。
- **《Rubia》式（圣洁治愈钢琴弦乐）**：
  - BPM 65–76，C 大调或 F 大调。只用 `piano.grand`（左手 `arp` 分解 + 右手旋律或双轨分开）+ `cello` 低音长弓 + `violin` 高音哼唱式副旋律 + `harp` 点缀。和声用 `canon` 简化版或 `borrowed_iv`（`I - iii - IV - iv`），极轻柔的力度（`vel: 0.45–0.65`），大混响 `reverb_size: 0.88`。
- **《野火 Wildfire》式（可可利亚 Boss 战：摇滚史诗 + 变调转折）**：
  - BPM 128–142。开场 `guitar.steel`（原声吉他分解）+ `drumkit.standard` 渐进鼓点（底鼓+军鼓渐强）+ 弦乐低音暗涌 → 第一爆发：失真双吉他 `guitar.distortion`（pan ±0.62）+ `bass.pick` 重 Riff → 中段（Bridge）**变调转折**（如从 D 小调切到 Eb 小调或 F 大调，或借用 `bII` 制造紧张）→ 终段“创世绝响”：最高音区弦乐 + 铜管 + 电吉他推弦 Solo 三轨齐飞。
- **仙舟/国风仙侠（《水龙吟》式器乐意象）**：
  - BPM 96–112（大气苍劲，4/4 或 6/8 战歌感）。羽调式（`A minor_pentatonic`）或宫调五声；旋律苍劲宽广（多用四度、五度大跳）；配器：`flute`/`shakuhachi` 悠远引子 + `violin`（二胡主奏）+ 交响弦乐群（`strings.ensemble` 低音写八分音符 Ostinato）+ `taiko` 战鼓 + 现代电子低音 `bass.synth` 或电吉他摇滚厚底。
- **匹诺康尼·爵士梦境（Swing / 老好莱坞 / Bossa）**：
  - BPM 120–145（Swing）或 125–135（Bossa Nova）。音色：`drumkit.brush`（刷子）或 `drumkit.jazz`（Ride 镲写 Swing，`swing: 0.35`～`0.5`）、`piano.grand` 用 `shell`/`rootless` 和弦、`bass.acoustic` 走 `style="walking"`、`brass.stab` 在反拍插和弦断奏（0.2 拍短音）、`sax.tenor`/`sax.alto`/`trombone` 独奏。和声：`doo_wop`（`I-vi-IV-V`）、`four_three_six_jazz`、布鲁斯 `I7 - IV7 - V7`。
- **匹诺康尼·歌姬舞台（知更鸟式复古 Funk/Disco 纯音乐版）**：
  - BPM 112–120。律动：`drumkit.room` 四踩底鼓（`"kick": "X...X...X...X..."`）+ 反拍开镲（`"open_hat": "..o...o...o...o."`）+ `clap` 叠 2/4 拍军鼓；`guitar.funk` 用大量 `+` ghost 音写 16 分哇音切音（或用 `guitar_riff(..., style="triad")` 配 `funk` 律动）；`bass.slap` 或 `bass.finger` 弹有跳跃八度的律动贝斯；主旋律用 `synth.saw_lead` 或 `ep.bell` 演奏甜美、充满希望的上行旋律（进行用 `royal_road` 或 `pop_1564` 变体）。
- **绝区零式（街头嘻哈 / 电子放克 / 潮酷混搭）**：
  - BPM 92–108（Hip-hop/Trap 混合）或 124–128（Funk House）。鼓：`drumkit.tr808`/`drumkit.tr909` 与 `drumkit.room` 叠加，重切分底鼓 + 干脆拍手 `clap`；低频：`bass.808`（深沉 Sub，长音滑音 `slide_to`）或 `bass.reese`（Dubstep 粗粝低音）；中高频点缀：`guitar.funk`、铜管 `brass.stab`、`synth.square_lead`（8-bit 街头复古味）与短促钢琴和弦断奏（`ep.rhodes` 挂九和弦 `m9`/`9`）。技巧：每 2/4 小节结尾做半拍空白切分（Stutter），突然停半拍再进，痞帅感拉满。

---

## 五、四套可直接运行的 HOYO-MiX 风格编曲配方代码

> 以下代码均可直接放进 `compose_xxx.py` 运行（把 `<技能目录>` 替换为本 Skill 的实际绝对路径），生成 `score.json`。每个配方的音符拍位都与 `sections` 段落严格对齐，可直接进入 `validate` → `render` 流程。
>
> **⚠️ `repeat` 与 `dur` 的含义（极易混淆，务必牢记）**：在 `progression` / `chords` / `roman` 中，`dur` 是**每个和弦**持续的拍数，`repeat` 是**整个和弦列表**重复的次数！例如 4 个和弦、每和弦 `dur=4`（4 拍=1 小节），1 次 `repeat` 就是 4 小节（16 拍）。因此铺满 `B` 个小节时：`repeat = B / len(列表)`（如 32 小节铺满 4 和弦列表，应写 `repeat=8`，不是 32）。

### 配方 A：璃月国风史诗战斗（二胡式 Solo × 古筝刮奏 × 摇滚太鼓）
```python
import sys
sys.path.insert(0, "<技能目录>/scripts")
from studio.compose import Project

# 32 小节 = 128 拍（4/4 拍）：引子(4) -> 交锋(8) -> 对决(8) -> 决战高潮(8) -> 尾声(4)
p = Project("赤霄惊雷", bpm=136, key="D minor", style="Guofeng Orchestral Rock",
            target_lufs=-13.5, reverb_size=0.8, delay_beats=0.75)
for name, bars in [("Intro", 4), ("Battle", 8), ("Duel", 8), ("Climax", 8), ("Outro", 4)]:
    p.section(name, bars)

# 和声进行：Dm - Bb - C - A7（A7 属七拉回小调主和弦，经典热血张力）
prog_battle = ["i", "bVI", "bVII", "V7"]

# 1. 古筝琶音从头铺到尾（自带 compiler 声部平滑连接）
# repeat=8：每次循环 4 和弦 × 4 拍 = 16 拍（4 小节），8 次共 128 拍铺满全曲
p.track("古筝分解", "koto", pan=-0.3, gain_db=-2.5, reverb=0.35).progression(
    prog_battle, start=0, dur=4, repeat=8, color=True, color_style="anime",
    octave=3, arp={"pattern": "updown", "step": 0.25, "octaves": 2})

# 2. 琵琶（三味线模拟）扫弦，从交锋段进入
p.track("琵琶扫弦", "shamisen", pan=0.35, gain_db=-3.0, reverb=0.22).progression(
    prog_battle, start=16, dur=4, repeat=7, octave=4, voicing="close", vel=0.75, strum=0.012)  # 7*16=112 拍 -> 16..128

# 3. 弦乐群长弓铺底
p.track("弦乐群", "strings.slow", gain_db=-4.0, reverb=0.45).progression(
    ["Dm9", "Bbmaj7", "Cadd9", "A7sus4"], start=0, dur=4, repeat=7, voicing="open", octave=3, vel=0.6)  # 覆盖 0..112 拍

# 4. 铜管齐鸣（高潮 64..112 拍进入）
p.track("铜管齐鸣", "brass.section", gain_db=-4.0, pan=0.1, reverb=0.35).progression(
    prog_battle, start=64, dur=4, repeat=3, octave=3, voicing="wide", vel=0.85, strum=0.015)  # 3*16=48 拍 -> 64..112

# 5. 战鼓：交锋/对决段 + 高潮加强段（含 China 镲与太鼓鼓件）
dr = p.drums("战鼓摇滚", kit="drumkit.power", gain_db=0.5)
dr.pattern({"kick": "X.....x...x..X..", "snare": "....X.......X..+", "china": "X...............",
            "closed_hat": "x.x.x.x.x.x.x.x."}, start=16, repeat=12)
dr.pattern({"kick": "X..x..X.X..x..X.", "snare": "....X.......X..+", "crash": "X.......X.......",
            "taiko": "..X.....X.......", "open_hat": "..o.......o....."}, start=64, repeat=12)

# 6. 二胡式 Solo（violin 高把位 + 揉弦 vibrato；休止写成 ("r", 拍数) 显式对齐）
erhu = p.track("二胡主奏", "violin", pan=-0.12, gain_db=-0.5, reverb=0.32)
erhu.melody([("D5",0.75),("C5",0.25),("A4",0.5),("C5",0.5),("D5",1.5),("r",1),
             ("F5",0.75),("G5",0.25),("A5",1.5),("G5",0.5),("F5",1),("D5",1.5),("r",1)], start=32, vel=0.8)
erhu.melody([("D5",0.75),("F5",0.25),("G5",0.5),("A5",0.5),("C6",2),("r",1),
             ("A5",0.5),("G5",0.5),("F5",0.5),("D5",0.5),("C5",2)], start=48, vel=0.88)
climax_mel = [("D5",0.5),("E5",0.5),("F5",1),("G5",1),("A5",2),("C6",2),
              ("D6",1.5),("C6",0.5),("A5",2),("G5",2),("A5",4)]
erhu.melody(climax_mel, start=64, vel=0.95)

# 高潮给二胡叠一把失真电吉他（致敬钟离《尘世闲游》官方做法：二胡加失真效果器气势倍增）
solo = p.track("失真吉他叠奏", "guitar.lead", engine="synth", amp="lead_drive", gain_db=-3.5, delay=0.25, pan=0.1)
solo.melody(climax_mel, start=64, vel=0.85)

# 7. 贝斯（前段长音 drone，高潮 root5 摇滚推进）
bass = p.track("贝斯", "bass.pick", gain_db=-0.5)
bass.melody([("D2",8),("Bb1",8),("C2",8),("A1",8)], start=0, vel=0.7)
bass.melody([("D2",8),("Bb1",8),("C2",8),("A1",8)], start=32, vel=0.75)
bass.bassline(prog_battle, start=64, dur=4, repeat=3, style="root5", octave=2)  # 48 拍 -> 64..112

# 8. 尾声（钢琴轻轻重现二胡尾句动机，收在主和弦）
outro = p.track("尾声钢琴", "piano.grand", gain_db=-1, pan=0.1, reverb=0.4)
outro.melody([("A5",1),("G5",1),("F5",2),("D5",4)], start=112, vel=0.55)
outro.roman(["i"], start=120, dur=8, octave=3, vel=0.5, strum=0.04)
p.save("score.json")
```

### 配方 B：稻妻双面性（和风尺八 ⇄ 高速 Drum & Bass 武士战斗）
```python
import sys
sys.path.insert(0, "<技能目录>/scripts")
from studio.compose import Project

# 36 小节 = 144 拍：静·尺八(8) -> 疾风DnB(12) -> 极·斩击(12) -> 寂·余樱(4)
p = Project("雷樱一闪", bpm=170, key="D miyako_bushi", time_signature=(4, 4),
            style="Inazuma Trap-DnB Hybrid", target_lufs=-13.0, reverb_size=0.78)
for name, bars in [("静·尺八", 8), ("疾风DnB", 12), ("极·斩击", 12), ("寂·余樱", 4)]:
    p.section(name, bars)

# 1. 尺八长音（都节调式 D Eb G A Bb：突出 b2=Eb 半音叹息滑向主音）
shaku = p.track("尺八", "shakuhachi", pan=-0.2, gain_db=-1, reverb=0.5, delay=0.2)
shaku.melody([("A4",3),("Bb4",1),("A4",4),("G4",2),("Eb4",2),("D4",4)], start=0, vel=0.65)
shaku.melody([("A4",2),("G4",2),("Eb4",2),("D4",6),("r",4)], start=16, vel=0.68)
shaku.melody([("D4",8)], start=128, vel=0.45)  # 尾声一声清音消散

# 2. 三味线急促切分拨奏（贯穿全曲不同段落）
sham = p.track("三味线", "shamisen", pan=0.28, gain_db=-1.5, reverb=0.22)
# 每句 8 拍（2 小节）严格对齐小节线：前 4 拍动机，后 4 拍落句
seq8 = [("D4",0.5),("Eb4",0.5),("D4",0.5),("A3",1),("G4",0.5),("A4",1),("Bb4",1),("A4",1),("G4",1),("Eb4",1)]  # 总长=8拍
for k in range(15):  # 15 * 8 = 120 拍 -> start=8 覆盖到 128 拍
    sham.melody(seq8, start=8 + k * 8, vel=0.82 if k < 5 else 0.88)

# 3. 太鼓开场低频心跳（0..32 拍，不与自身重叠）
taiko = p.track("太鼓", "taiko", gain_db=-1, pan=-0.05)
for bar in range(8):
    t0 = bar * 4
    taiko.notes([{"t": t0, "dur": 1.5, "note": "D2", "vel": 0.85},
                 {"t": t0 + 2, "dur": 0.5, "note": "A1", "vel": 0.7},
                 {"t": t0 + 3, "dur": 0.8, "note": "D2", "vel": 0.78}])

# 4. DnB 碎拍鼓组（第 32 拍进，覆盖 32..128 拍 = 96 拍 = 24 小节）
dnb = p.drums("疾风鼓组", kit="drumkit.tr909", gain_db=-0.5, reverb=0.12)
dnb.pattern({"kick": "X.......X.....", "snare": "....X.......X...", "closed_hat": "x.x.x.x.x.x.x.x.",
             "open_hat": "..o.......o....."}, start=32, repeat=24, step=0.25)

# 5. Reese 重低音（8 拍一循环，共 96 拍覆盖 32..128）
bass = p.track("Reese贝斯", "bass.reese", gain_db=-1.5, sidechain=0.5)
bass8 = [("D2",2),("D2",1),("C2",1),("Bb1",2),("A1",2)]
for k in range(12):
    bass.melody(bass8, start=32 + k * 8, vel=0.85)

# 6. 高潮斩击主音（第 48..128 拍，都节调式音阶疾走）
lead = p.track("电光主音", "synth.saw_lead", pan=0.05, gain_db=-3, delay=0.3)
# motif4 总长 = 8 * 0.5 = 4 拍，循环 20 次 = 80 拍（48..128）
motif4 = [("D5",0.5),("Eb5",0.5),("D5",0.5),("A4",0.5),("Bb4",0.5),("A4",0.5),("G4",0.5),("Eb4",0.5)]
for k in range(20):
    lead.melody(motif4, start=48 + k * 4, vel=0.88 if k % 2 == 0 else 0.8)

# 收尾太鼓最后一击
taiko.notes([{"t": 132, "dur": 6, "note": "D2", "vel": 0.85}])
p.save("score.json")
```

### 配方 C：须弥赤王陵异域压迫（7/8 复合拍 × Hijaz 调式 × Duduk & 齐奏铜管）
```python
import sys
sys.path.insert(0, "<技能目录>/scripts")
from studio.compose import Project

# 7/8 拍：1 小节 = 3.5 个四分音符拍！24 小节 = 84 拍
# 段落：遗迹低语(14拍) -> 沙暴来袭(28拍) -> 法老之怒(28拍) -> 风沙平息(14拍)
p = Project("赤沙之冕", bpm=126, key="D hijaz", time_signature=(7, 8),
            style="Sumeru Desert Battle", target_lufs=-13.5, reverb_size=0.82, delay_beats=0.75)
for name, bars in [("遗迹低语", 4), ("沙暴来袭", 8), ("法老之怒", 8), ("风沙平息", 4)]:
    p.section(name, bars)

# 1. 低音弦乐：开场 drone，14..70 拍弹 Hijaz Ostinato（每小节精确 3.5 拍），尾声回 drone
bass = p.track("低音弦乐", "strings.ensemble", gain_db=-2.5, eq={"low_cut": 40})
bass.melody([("D2",14)], start=0, vel=0.65)
ost_pattern = [("D2",0.5),("D2",0.5),("Eb2",0.5),("F#2",0.5),("D2",0.5),("C2",1.0)]  # 总和 = 3.5 拍
for bar in range(16):  # 16 * 3.5 = 56 拍，覆盖 14..70 拍
    t0 = 14 + bar * 3.5
    pos = t0
    for pitch, d in ost_pattern:
        bass.notes([{"t": round(pos, 4), "dur": round(d*0.9, 3), "note": pitch, "vel": 0.75}])
        pos += d
bass.melody([("D2",14)], start=70, vel=0.6)

# 2. 异域战鼓：7/8 拍 step=0.25 时一小节 14 个字符！
dr = p.drums("异域战鼓", kit="drumkit.cinematic", gain_db=0.5)
pat_78 = {
    "taiko": "X...x...X..x..",   # 14 字符
    "kick": "X.....X.....x.",    # 14 字符
    "shaker": "x.x.x.x.x.x.xx",  # 14 字符
}
dr.pattern(pat_78, start=14, repeat=18)  # 18 * 3.5 = 63 拍 -> 14..77 拍，鼓尾自然淡出

# 3. Hijaz 和声：用显式大三和弦写 I - bII（D ↔ Eb 小二度摩擦）
horn = p.track("圆号长鸣", "horn", gain_db=-3, pan=-0.1)
horn.chords(["D", "Eb", "D", "Eb"], start=14, dur=3.5, repeat=2, voicing="open", octave=3, vel=0.75)  # 14..42 拍
horn.chords(["D", "Eb"], start=42, dur=3.5, repeat=2, voicing="open", octave=3, vel=0.8)  # 42..56 拍

# 高潮铜管切分齐奏（56..70 拍）
brass = p.track("铜管法老", "brass.section", gain_db=-3.5, pan=0.12)
brass.chords(["D", "Eb", "Bb", "A"], start=56, dur=3.5, repeat=1, voicing="open", octave=3, vel=0.85, strum=0.02)
# 尾声终止主和弦（70..84 拍）
brass.chords(["D"], start=70, dur=14, repeat=1, voicing="open", octave=3, vel=0.6)

# 4. 杜杜克（低音区 oboe 模拟）与奈伊笛（shakuhachi 模拟）：首尾呼应
duduk = p.track("Duduk古管", "oboe", pan=0.22, gain_db=-1.0, reverb=0.4)
duduk.melody([("A3",1),("Bb3",0.5),("A3",0.5),("G3",0.5),("F#3",0.5),("G3",1),("Eb3",1),("D3",3)], start=0, vel=0.65)
duduk.melody([("A4",1.5),("G4",1),("F#4",1),("Eb4",1.5),("D4",9)], start=70, vel=0.68)
ey_placeholder = None
ney = p.track("Ney奈伊笛", "shakuhachi", pan=-0.2, gain_db=-1.5, reverb=0.5)
ney.melody([("A4",1.5),("Bb4",0.5),("A4",1),("G4",1),("F#4",1),("G4",1),("Eb4",2),("D4",6),("r",3)], start=42, vel=0.78)

# 5. 萨兹琴（sitar 模拟）装饰音点缀
saz = p.track("萨兹琴", "sitar", pan=-0.35, gain_db=-3)
for bar in range(8):
    t0 = 14 + bar * 3.5
    saz.melody([("A5",0.12),("Bb5",0.12),("A5",0.12),("G5",0.14),("F#5",0.5),("G5",1.0)], start=t0, vel=0.7)
p.save("score.json")
```
> **Hijaz 和声避坑**：D Hijaz 音阶是 `D, Eb, F#, G, A, Bb, C`。一级三和弦是 **D 大三和弦**（D-F#-A），`bII` 是 **Eb 大三和弦**，五级是 **A 大三和弦**（A-C#-E，借用和声大调色彩）。直接写和弦符号 `"D"`、`"Eb"`、`"A"` 最准；写罗马数字请用大写 `"I"`、`"bII"`（小写 `"i"` 会被默认解析成小三和弦 Dm，失去 Hijaz 味道！）。
> 配方 D 说明：升全音段落的弦乐铺底若与主音太挤，可将其 `gain_db` 再降 1–2 dB。

### 配方 D：崩坏 3 式催泪救赎摇滚（钢琴独白 → 借和弦心酸 → 电吉他代唱高潮 → 升全音重现 → 八音盒闪回）
```python
import sys
sys.path.insert(0, "<技能目录>/scripts")
from studio.compose import Project
from studio.theory import transpose_chord

# 4/4 拍，共 38 小节 = 152 拍：
# Verse(8小节=0..32) -> Pre(4小节=32..48) -> Chorus(8小节=48..80) -> Bridge(4小节=80..96)
# -> Final升全音(8小节=96..128) -> Outro(6小节=128..152)
p = Project("薪火永燃", bpm=76, key="D minor", style="Honkai Emotional Rock Ballad",
            target_lufs=-14.0, reverb_size=0.85, delay_beats=0.75)
for name, bars in [("Verse独白", 8), ("Pre推向高潮", 4), ("Chorus救赎", 8),
                   ("Bridge呼吸", 4), ("Final升调爆发", 8), ("Outro回忆", 6)]:
    p.section(name, bars)
p.tempo_change(beat=128, bpm=68, ramp=True)  # 尾奏渐慢留白

# 1. 钢琴（左手分解/和弦铺底，旋律让位给弦乐与电吉他）
piano = p.track("钢琴", "piano.grand", pan=0.08, gain_db=-1.0, reverb=0.35)
piano.roman(["i", "bVI", "III", "bVII"], start=0, dur=4, repeat=2, octave=3, voicing="open", vel=0.45, strum=0.035)
piano.chords(["Bbmaj7", "Gm9", "Asus4", "A7"], start=32, dur=4, vel=0.62, voicing="open", strum=0.03)
piano.progression("hope_lift", start=48, dur=4, repeat=2, color=False, octave=3, voicing="open", vel=0.8, strum=0.025)
piano.chords(["Gm9", "Bbmaj7", "Gm9", "A7sus4"], start=80, dur=4, vel=0.52, voicing="open", strum=0.03)
# Final 升全音重现（D 小调 -> E 小调，和弦变为 Em - C - D - G，干净明亮！）
final_romans = ["i", "bVI", "bVII", "bIII"]
piano.progression(["Em", "C", "D", "G"], start=96, dur=4, repeat=2, octave=3, voicing="open", vel=0.9, strum=0.02)
piano.chords(["Cadd9"], start=128, dur=8, repeat=1, octave=3, vel=0.38, strum=0.05)

# 2. 弦乐群长弓托底
str_slow = p.track("弦乐长弓", "strings.slow", pan=-0.15, gain_db=-4.5, reverb=0.5)
str_slow.roman(["i", "bVI", "III", "bVII"], start=0, dur=4, repeat=2, octave=3, voicing="open", vel=0.5)
str_slow.chords(["Gm9", "Bbmaj7", "Asus4", "A7"], start=32, dur=4, vel=0.65, voicing="open")
str_slow.progression("hope_lift", start=48, dur=4, repeat=2, octave=3, voicing="open", vel=0.8)
str_slow.chords(["Gm9", "Ebmaj7", "Bbadd9", "A7sus4"], start=80, dur=4, vel=0.5, voicing="open")
str_slow.chords(["Em9", "Cmaj7", "Dadd9", "Gadd9"], start=96, dur=4, repeat=2, octave=3, voicing="open", vel=0.85)
str_slow.chords(["Emadd9"], start=128, dur=12, repeat=1, octave=3, vel=0.4, strum=0.06)

# 3. 鼓组渐进：心跳底鼓 -> Pre 军鼓加密 -> 副歌爆发 -> Bridge 收 -> Final 全奏
dr = p.drums("摇滚鼓", kit="drumkit.power", gain_db=-1.0)
dr.pattern({"kick": "X.......X......."}, start=16, repeat=4)
dr.pattern({"kick": "X...x...X...x...", "snare": "....X.......X..+", "closed_hat": "x.x.x.x.x.x.x.x."}, start=32, repeat=4)
dr.fill({"snare": "+xXxXxXxXXXXXXXX"}, bar=12, step=0.25)
dr.pattern({"kick": "X..x....X..x....", "snare": "....X.......X...", "crash": "X...............",
            "open_hat": "..o.......o....."}, start=48, repeat=8)
dr.pattern({"kick": "X..x..x.X..x..x.", "snare": "....X.......X..+", "crash": "X...X.......X...", "open_hat": "..o...o...o...o."}, start=96, repeat=8)

# 4. 电吉他“人声代唱”（副歌起用推弦与揉弦歌唱）
lead = p.track("电吉他Solo", "guitar.lead", engine="synth", amp="lead_drive", pan=-0.05, gain_db=-2.0, delay=0.3, reverb=0.3)
# 32 拍（8 小节）两问两答人声式乐句（含推弦 bend 与揉弦 vibrato）
vocal_melody = [
    # 第一问句（0..16 拍相对偏移）
    {"t": 0, "dur": 1.5, "note": "A4", "vel": 0.8, "vibrato": 0.3},
    {"t": 1.5, "dur": 0.5, "note": "Bb4", "vel": 0.75},
    {"t": 2, "dur": 2, "note": "A4", "vel": 0.85, "vibrato": 0.5},
    {"t": 4, "dur": 1, "note": "G4", "vel": 0.75}, {"t": 5, "dur": 1, "note": "F4", "vel": 0.8},
    {"t": 6, "dur": 2, "note": "G4", "vibrato": 0.4, "vel": 0.82},
    # 留白 4..8 拍中 t=8..10 休止（气口）
    {"t": 10, "dur": 1, "note": "A4", "vel": 0.8}, {"t": 11, "dur": 1, "note": "C5", "vel": 0.85},
    {"t": 12, "dur": 2, "note": "D5", "vel": 0.9, "vibrato": 0.45},
    {"t": 14, "dur": 1, "note": "C5", "vel": 0.82}, {"t": 15, "dur": 1, "note": "A4", "vel": 0.8},
    # 第二答句（16..32 拍）
    {"t": 16, "dur": 2, "note": "F5", "vel": 0.95, "vibrato": 0.5},
    {"t": 18, "dur": 1, "note": "E5", "vel": 0.88}, {"t": 19, "dur": 1, "note": "D5", "vel": 0.88},
    {"t": 20, "dur": 3, "note": "C5", "bend": 2, "bend_portion": 0.12, "vibrato": 0.6, "vel": 0.96},
    {"t": 24, "dur": 1, "note": "Bb4", "vel": 0.85}, {"t": 25, "dur": 1, "note": "A4", "vel": 0.85},
    {"t": 26, "dur": 2, "note": "G4", "vel": 0.88},
    {"t": 28, "dur": 4, "note": "A4", "vibrato": 0.7, "vel": 0.95},
]
lead.notes([{**n, "t": n["t"] + 48} for n in vocal_melody])  # 副歌 48..80 拍
# Bridge 高潮前一句长音铺垫（80..96 拍）
lead.notes([{"t": 88, "dur": 2, "note": "A4", "vel": 0.7, "vibrato": 0.3},
            {"t": 90, "dur": 2, "note": "C5", "vel": 0.75, "vibrato": 0.4},
            {"t": 92, "dur": 4, "note": "E5", "bend": 2, "vibrato": 0.6, "vel": 0.9}])
# Final 升全音（+2 半音）在 96..128 拍重现人声主题
lead_final = p.track("电吉他Final", "guitar.lead", engine="synth", amp="lead_drive", gain_db=-1.2, delay=0.3, pan=0.08)
from studio import theory
lead_final.notes([{**n, "t": n["t"] + 96, "note": theory.note_to_midi(n["note"]) + 2} for n in vocal_melody])

# 5. 八音盒尾声：温柔闪回主题动机
mb = p.track("八音盒回忆", "music_box", pan=0.15, gain_db=-1.5, reverb=0.45)
mb.melody([("B5",1),("A5",1),("G5",2),("E5",4)], start=136, vel=0.5)
mb.chords(["Emadd9"], start=140, dur=10, octave=4, vel=0.35, strum=0.06)
p.save("score.json")
```
