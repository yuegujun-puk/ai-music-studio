# 乐谱 JSON Schema 与参数详解

乐谱是一份普通的 JSON 文件（UTF-8）。所有时间单位遵循统一规则，理解后就不会再填错。

## 0. 时间与音高铁律（最重要）

- **数值型 `t` / `dur` 的单位都是「四分音符拍数」**（与 BPM 同步）：
  - 在 4/4 拍里：1 小节 = **4** 拍，半音符 = `2`，四分音符 = `1`，八分音符 = `0.5`，十六分音符 = `0.25`，附点八分音符 = `0.75`。
  - 在 6/8 拍里：1 小节 = `3` 个四分音符拍（`beats_per_bar = 3 * 4 / 8 = 3.0`）。
- **字符串时值是「全音符的比例」**：`"1/4"` 表示四分之一全音符 = **1 拍**（四分音符），`"1/8"` = 0.5 拍，`"1/16"` = 0.25 拍；后缀 `.` 为附点（`"1/8."` = 0.75 拍）。还支持命名简写 `"w"=4, "h"=2, "q"=1, "e"=0.5, "s"=0.25, "dq"=1.5, "de"=0.75`，以及 `"2b"`（2 拍）、`"1bar"`（1 小节）。`t` 也可以写成 `"4bar"`（第 4 小节 = 第 16 拍，从 0 开始计）。
- **音高 `C4` = 中央 C = MIDI 60**。支持 `#` / `b`（如 `"F#4"`, `"Bb2"`, `"C#5"`）或 0–127 整数 MIDI 音高。
- 常用参考音高：大钢琴 `A0(21)`–`C8(108)`；标准调弦吉他 `E2(40)`–`E4(64)` 空弦，Solo 常在 `G3(55)`–`E6(88)`；电贝斯 `E1(28)`–`G3(55)`（slap 可更高）；鼓不用音高，用鼓件名。

## 1. 顶层字段

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `title` | string | `"Untitled Instrumental"` | 曲名 |
| `artist` | string | `"AI Music Studio"` | 署名 |
| `bpm` | number | 120 | 基础速度（范围建议 40–240） |
| `time_signature` | [int, int] | `[4, 4]` | 拍号，如 `[3, 4]`、`[6, 8]`、`[5, 4]` |
| `key` | string | `"C major"` | 调式，如 `"D minor"`, `"F major"`, `"C dorian"`, `"A minor_pentatonic"`, `"D miyako_bushi"`（都节）, `"E hijaz"`（希贾兹）, `"C harmonic_major"`, `"C double_harmonic"`, `"C lydian_dominant"` 等；完整列表见 `references/theory.md` 或 `studio.theory.SCALE_INTERVALS`；用于罗马数字和弦解析与调内检查 |
| `sample_rate` | int | 44100 | 44100 或 48000 |
| `seed` | int | 42 | 随机种子，固定后 humanize/微差可复现 |
| `expressive` | bool | true | 自动乐句表现总开关。关掉不影响写明的 swing/strum。 |
| `auto_balance` | bool | true | 有主奏时给伴奏轻微降推子，主奏发声时再衰减 1.6–2.4 dB，句间恢复；有贝斯且伴奏未写 eq 时适度低切。导入 MIDI 默认关闭本项和 expressive。 |
| `humanize` / `swing` | number | 0.10 / 0 | 各轨默认值，轨道同名参数优先。上述开关也可传给 Project，不写入 master。 |
| `tempo_map` | array | 无 | 变速表，如 `[{"t": 64, "bpm": 140}, {"t": 96, "bpm": 70}]`（`t` 为拍位，也支持 `"bar": 17`）。音频与 MIDI 均自动按变速表精确对齐。加 `"ramp": true` 表示从前一个速度线性渐变到此速度（可做 ritardando 渐慢） |
| `sections` | array | 无 | 段落标记，用于播放器段落跳转按钮：`[{"name":"Intro","bars":4}, ...]`（按顺序累计）或带 `"start": 拍位` 指定 |
| `master` | object | 见下表 | 母带与全局总线设置 |
| `tracks` | array | 必填 | 音轨列表 |

### `master` 母带参数

| 字段 | 默认 | 说明 |
|---|---:|---|
| `target_lufs` | -14.0 | 目标集成响度（ITU-R BS.1770-4）。流行/摇滚建议 `-14`，EDM 可 `-12`，Lo-fi/氛围建议 `-15`～`-16`，古典 `-14`～`-16` |
| `ceiling_db` | -1.0 | 真峰值限幅上限（dBTP），防止 MP3 编码后削波，不建议高于 -0.5 |
| `reverb_size` | 0.78 | 总线混响房间大小 / 尾长（0.5 紧凑～0.9 大教堂） |
| `reverb_damping` | 0.32 | 高频阻尼（越大越温暖暗一些，0.2–0.5 常用） |
| `reverb_predelay_ms` | 22 | 混响预延迟（毫秒） |
| `delay_feedback` | 0.34 | 乒乓延迟反馈量（0–0.6） |
| `delay_beats` | 0.75 | 总线乒乓延迟节拍数（`0.75` = 附点八分音符，Solo 神器；`0.5` = 八分音符） |
| `glue_compressor` | 0.35 | 母线胶合压缩并联量（0–1） |
| `tape_saturation` | 0.12 | 磁带饱和温暖度（0–0.4） |
| `stereo_width` | 1.05 | 母线立体声宽度（`0.8` 收窄，`1.2` 加宽；不要对低频猛加） |
| `air_db` | 1.2 | 10.5kHz 高频空气感补偿（dB） |
| `vinyl_noise` | 0.0 | 黑胶底噪与噼啪声量（Lo-fi 建议 `0.2`–`0.4`） |
| `fade_in` / `fade_out` | 0.15 / 3.0 | 开头淡入与结尾淡出秒数 |
| `tail_sec` | 自动 | 最后一个音符结束后的额外渲染尾音秒数（混响与延迟尾长所需） |

## 2. 音轨通用字段（`tracks[i]`）

| 字段 | 说明 |
|---|---|
| `name` | 音轨名（会出现在 MIDI 轨名、stems 文件名与播放器图例中） |
| `instrument` | 乐器预设名（如 `"piano.grand"`, `"guitar.distortion"`）或别名（如 `"rhodes"`, `"acoustic_guitar"`）或 GM 音色号 0–127。鼓轨可写 `"drumkit.power"` 等 |
| `kit` | **鼓轨专用**：指定鼓组（`"drumkit.standard"`, `"drumkit.power"`, `"drumkit.tr808"`, `"drumkit.tr909"`, `"drumkit.jazz"`, `"drumkit.brush"`, `"drumkit.lofi"`, `"drumkit.cinematic"` 等）。鼓轨只要有 `drums` / `drum_notes` 字段就会自动识别为鼓轨；写了 `kit` 时 `kit` 优先级最高 |
| `engine` | `"auto"`（默认，智能混合 SoundFont 与内置合成）/ `"sf2"`（强制采样音源）/ `"synth"`（强制内置物理建模与模拟合成） |
| `gain_db` | 轨道推子增益（dB）。负值减小，正值增大。默认已按预设设好平衡起点 |
| `pan` | 声像 `-1.0`（极左）～ `+1.0`（极右），`0` 居中。双轨节奏吉他经典做法：一轨 `-0.6` 一轨 `+0.6` |
| `reverb` | 送入共享总线混响的发送量（`0`–`1.0`，默认按乐器预设 0.12–0.45）。所有乐器共享同一空间混响，听感自然粘合 |
| `delay` | 送入共享附点八分乒乓延迟的发送量（`0`–`1.0`）。主音吉他 Solo 建议 `0.25`–`0.4` |
| `chorus` | 轨道合唱调制量（`0`–`1`）。电钢琴、清音吉他、Pad 加一点更有宽度 |
| `amp` | 音箱模拟：`"clean"`, `"crunch"`, `"overdrive"`, `"high_gain"`, `"metal"`, `"djent"`, `"lead_drive"`, `"fuzz"`, `"jazz_clean"`, `"bass_clean"`, `"off"`/`null`。使用 SF2 采样吉他时默认不叠加（防双重失真），显式写才叠加 |
| `eq` | 参量 EQ 字典：`{"low_cut": 80 (Hz), "high_cut": 8000, "bass": 2.0 (dB @120Hz), "lowmid": -2, "mid": 1.5, "presence": 2, "high": -1.5, "air": 2}`。也可传列表 `[{"type":"peaking","freq":300,"gain_db":-3,"q":1.2}]`（type 支持 `peaking/lowshelf/highshelf/highpass/lowpass`） |
| `compressor` | 轨道并联压缩量 `0`–`1`（鼓组、贝斯建议 `0.2`–`0.4` 更紧实） |
| `sidechain` | 底鼓侧链闪避深度 `0`–`1`（0.6 约 5dB 泵感衰减，Pad/Synthwave/EDM 铺底神器；自动检测所有鼓轨底鼓触发点） |
| `width` | 轨道立体声宽度倍率（默认 1.0） |
| `mute` / `solo` | 布尔值。只要有任一轨 `solo: true`，非独奏轨全部静音（静音轨不渲染进混音音频，但完整音符仍会写入 score.mid 方便在 DAW 中继续编辑） |
| `transpose` | 整轨移调半音数（如 `12` 高八度叠一层，`7` 五度叠层） |
| `role` | `lead` 主奏、`counter` 回答、`harmony` 和弦、`arp` 分解、`pad` 铺底、`bass` 低音、`neutral` 中性；鼓轨自动为 `drums`。省略时按名称、乐器、和弦等推断，建议主动标注。 |
| `humanize` | `0`–`1`，默认 `0.10`，支持顶层和轨道覆盖。按拍号重音、乐句起伏、句尾收音、共享拍点和轨内微偏移演奏。设 `0` 关闭该轨自动演奏处理，保留手写力度、swing 与 strum。 |
| `swing` | 摇摆度 `0`–`1`（默认 0 = 直拍；`0.3` 轻摇摆；`0.6` 明显爵士摇摆；`1.0` 三连音摇摆）。作用于 16 分网格的偶数步 |
| `mono` | 单音轨模式（默认贝斯轨为 true，自动截断重叠音符防止糊音）。旋律 Solo 轨也可设 `true` |

### 和弦与琶音相关轨道字段
- `octave`：和弦默认根音八度（默认 3，即根音 C3 附近；`4` 更明亮）。
- `voicing`：默认和弦排列：`close`（密集原位）、`open`（开放排列）、`drop2`（爵士/钢琴常用 drop2）、`drop3`、`wide`、`power`（强力五和弦 1-5-1）、`octave`、`shell`（根三五/三七壳）、`rootless`（无根音爵士排列）、`guitar`（按指板品位搜索真人可弹吉他指法）。
- `strum`：扫弦错位秒数（如 `0.02` 表示每根弦依次晚 20ms 发声，`true` = 0.028s），让和弦不机械。
- `position`：吉他品位位置参考（默认 3），`guitar` 指法会自动围绕该品位找 4 品跨度内的可弹指法。
- `voice_lead`：默认 `true`。相邻同音区 `close/open/shell` 柱式和弦在相邻八度搜索，优先保留共同音、减少跳进和低音拥挤。不改显式转位、斜杠和弦、吉他指法及贝斯。需固定原位就设 `false`。
- `arp`：给当前轨道的所有 `chords` 开启琶音器！写 `true` 或用对象 `{"pattern":"up|down|updown|downup|random|converge|up2","step":0.25,"octaves":1,"gate":0.88}`。开启后每个和弦事件自动展开为分解琶音（适合清音吉他分解、合成器琶音、钢琴流动伴奏）。
- `sustain`：钢琴延音踏板列表 `[{"t": 拍位, "dur": 拍数}]`，导出为 CC64 踏板信号。

## 3. 四种写入音符/鼓的方式（可混用在同一音轨）

### 3.1 `notes`：显式单音列表
```json
"notes": [
  {"t": 0, "dur": 1, "note": "D5", "vel": 0.85},
  {"t": 1, "dur": "1/8", "note": "F5", "vel": 0.75},
  {"t": 2, "dur": 4, "note": "A5", "vel": 0.95, "bend": 2, "bend_portion": 0.2, "vibrato": 0.6},
  {"t": 8, "dur": 2, "note": "D5", "slide_to": "F5", "slide_portion": 0.4},
  {"t": 12, "dur": 2, "note": ["C4", "E4", "G4"], "vel": 0.6}
]
```
- `note` 也可以是数组（一次叠多个音）。
- 高级表情字段（内置 `synth` 引擎支持效果最好，其中 `bend`/`slide_to`/`vibrato` 在 `sf2` 引擎下也会自动转换为弯音轮 Pitch Bend 事件与 RPN 弯音范围设置）：
  - `bend`：推弦目标半音数（支持小数，如 `1.5` 小三度推弦可用 `3`）。`bend_portion`：在音符时值的多少比例内推到目标音（默认 0.35）。
  - `slide_to`：滑音目标音（音名字符串或 MIDI 数），从 `note` 滑向 `slide_to`，`slide_portion` 控制滑音用时比例（默认 0.55）。
  - `vibrato`：揉弦深度 `0`–`1`（长音建议 0.4–0.7）。合成吉他 Lead 对超过 0.45 秒的长音自动加自然揉弦（可写 `vibrato: 0` 关闭）。
  - `palm_mute: true` 或 `articulation: "palm_mute"`：闷音（内置合成吉他降低 T60 阻尼快速收干；SF2 采样吉他自动配合短 `dur` 形成颗粒感）。

### 3.2 `chords`：和弦符号 / 罗马数字块
```json
"chords": [
  {"t": 0, "dur": 4, "chord": "Dm9", "voicing": "open", "octave": 3, "strum": 0.02, "vel": 0.7},
  {"t": 4, "dur": 4, "roman": "VI", "voicing": "drop2", "vel": 0.65},
  {"t": 8, "dur": 4, "chord": "G7#9", "voicing": "shell"}
]
```
- **字符串简写自动顺序排列**：`"chords": ["Dm9", "Bbmaj7", "Fmaj7", "C"]`（或混写 `{"chord":...}` 省略 `t`）会按 `dur` 依次自动往后排拍位（从 0 或上一项结束处开始）；写了显式 `"t"` 的项则跳到指定拍位并从那里继续排。这让纯 JSON 写和弦进行也非常干净！
- 罗马数字规则：大写为大三和弦性质（`V` 在 minor 调里是大三和弦 A，构成完美属功能），小写为小三和弦（`i`、`iv`）；无升降号的小调级数按自然小调音阶取根音（`VI` 在 D 小调 = Bb），带 `b`/`#` 前缀时相对平行大调级数升降（所以 `bVI` 和 `VI` 在 D 小调都是 Bb，两种写法都不会错！）。支持 `iiø7`（自动写成 DAW 友好的 `m7b5` 后缀）、`dim7`/`°7`、离调副属和弦 `V/V` / `V/vi`。
  - **进阶支持**：转位数字低音（`"I6"`=第一转位如 `C/E`、`"IV64"`=第二转位、`"ii65"`/`"V65"`/`"V43"`/`"V42"` 七和弦转位；注意罗马数字后的 `6` 表示第一转位，想要六和弦请直接写和弦符号 `"C6"`）、那不勒斯和弦 `"N"`/`"N6"`、小调导七正确根音（`"viiø7"` 在 D 小调 = `C#m7b5`）。更多详见 `references/theory.md`。
- 吉他指法：写 `"voicing": "guitar"`（可加 `"position": 5`, `"style": "full"|"power"`），会用真人指板约束搜索和弦形状（跨度 ≤4 品，必含根音与三音），比随手堆音更像真人弹的吉他。

### 3.3 `drums`：步进鼓谱 DSL（最推荐写鼓的方式）
```json
"drums": [
  {"t": 0, "repeat": 8, "step": 0.25, "vel_scale": 1.0,
   "pattern": {
     "kick": "X.....x...x.....",
     "snare": ["....X.......X...", "....X.......X..+"],
     "closed_hat": "x.x.x.x.x.x.x.x.",
     "open_hat": "..............o.",
     "crash": "X..............."
   }}
]
```
- `pattern` 的值可以是**字符串列表**，每次 `repeat` 循环轮换不同 pattern（例如上面军鼓第二遍结尾多一个 ghost note），非常适合写 4 小节循环 + 每 4 小节小过门！
- 字符力度：`X` = 重音(1.0)、`x` = 标准(0.82)、`o` = 中力度(0.68)、`+` = 幽灵音/弱起(0.45)、`(` = 极弱(0.3)、`1`–`9` = 指定 10%–90% 力度、`.` `-` `_` 空格 = 休止。
- 每个字符代表的时间长度由 `step` 决定（默认 `0.25` 拍 = 16 分音符；写八分律动可用 `step: 0.5`）。一个周期步数默认取各行最长字符串长度，也支持 `cycle_steps` 指定（可玩 5 对 16 的复节奏 polyrhythm！）。
- 也支持紧凑字符串写法：`"pattern": "kick: X...X... | snare: ..x....."`。
- 多小节过门（Fill）直接写 `drum_notes` 精确指定嗵鼓连击和军鼓滚奏渐强（`vel` 从 0.35 递增到 1.0），比写死在 16 字符里更灵活。

### 3.4 `drum_notes`：精确鼓击列表（也支持 `notes` 内混写 `"drum"`）
```json
"drum_notes": [
  {"t": 0, "drum": "kick", "vel": 0.95},
  {"t": 1.5, "drum": "snare", "vel": 0.85},
  {"t": 2, "drum": "high_tom", "vel": 0.8},
  {"t": 2.25, "drum": "mid_tom", "vel": 0.8}
]
```
鼓件名见 `references/instruments.md`（`kick`, `snare`, `clap`, `rimshot`, `closed_hat`, `open_hat`, `pedal_hat`, `low_tom`, `mid_tom`, `high_tom`, `crash`, `ride`, `ride_bell`, `china`, `splash`, `cowbell`, `tambourine`, `shaker`, `claves`, `woodblock`, `conga_low`, `conga_high_open`, `bongo_low`, `bongo_high` 等，还有独立的 `808_kick` / `909_kick` 等键名用于内置合成器精确指定鼓机音色）。
