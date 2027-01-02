---
name: ai-music-studio
description: "创作、编曲、混音并渲染纯音乐（Instrumental，无人声）。当用户想作曲、写纯音乐、做配乐/BGM/片头/游戏音乐，或指定架子鼓、钢琴、电吉他、贝斯、萨克斯、弦乐、合成器等乐器音色制作音乐时使用。内置进阶乐理和声引擎（罗马数字/转位/副属/借和弦/民族与教会调式）与 HOYO-MiX（原神/崩坏3/星穹铁道/绝区零）风格作曲编曲知识库；110+ 音色预设、11 套鼓组、9 种电吉他音箱模拟（含 IR 箱体）、物理建模推弦拨弦与 SoundFont 采样双引擎、MIDI 导入导出、母带 LUFS 响度归一化与音频诊断、可视化钢琴卷帘播放器。导出 WAV/MP3/FLAC/多轨 MIDI/分轨 stems。"
---

# AI Music Studio — 纯音乐作曲与制作人技能

这是一个真正能**写出乐谱、多轨混音、母带处理并导出音频与 MIDI** 的工作室技能，而不只是文本建议。所有音乐均为纯音乐（无演唱人声；`pad.choir` 是无歌词的和声铺底音色）。

## 先把歌写好，再加乐器（每次创作先执行）

**不要按乐器清单逐轨从头写到尾。** 用户要的是能哼出来的音乐。除非明确要求复调、齐奏、持续律动或极简氛围，按以下顺序创作。简短请求也照做，不必向用户输出过程。

1. **先写一条时间轴。** 每段只记「小节范围 / 和弦 / 主角 / 留白 / 进入和撤出的乐器」。段落起拍由前面小节数累加，4/4 每小节 4 拍，6/8 为 3 拍。全曲只维护一份进行，各声部共用它，别给贝斯和铺底各编一套根音。`section()` 只是标记。
2. **先写 4～8 小节主旋律，唱得通才扩写。** 先做 2 小节问句，保留标志节奏写答句；强拍长音优先当前和弦音，经过音、倚音要有去处。跳进后试着反向级进。每句挑一个重音，留出半拍到两拍换气；别用连续等长八分音符爬音阶。回归时保留句首，只改句尾、节奏或音区中的一项。最后一句解决到稳定音，别把循环硬截断。
3. **逐层加，随时减。** 开头只让主角和一种伴奏说话。主奏 `role='lead'`，回答 `counter` 在主奏换气时进入；`harmony` 柱式和弦与 `arp` 分解通常二选一。贝斯 `bass` 先用长音锁底鼓，其他声部别在同一低八度堆三度。`pad` 只在需要拉开空间时进，别复制整轨钢琴。通常同时 3～5 个角色足够；高潮先减后加，优先提高旋律重心或改变节奏，别只加音量。纯钢琴、环境音乐或指定风格不强塞鼓和贝斯。
4. **让工具管微差，让作曲管表情。** 每轨明确写 `role`。`expressive=True`、`auto_balance=True` 默认开；不要再给每个音独立随机错拍。用分句 `vel` 描出段落变化，低动态段约 0.5～0.65，展开约 0.7～0.85，重音少量更强。无特殊效果不要整段踩踏板，每次换和声松开。电子音乐需严格网格就给对应轨 `humanize=0`。
5. **先查谱再渲染。** `validate` 的 `valid` 只说明能编译。读 `issues` 的小节和轨名：`low_cluster` 先去低音重复，`double_lead` 先错开主副句，`melody_rub` 检查持续半音，`no_rest` 先删音；有意的不协和可保留。修完再查。若能试听，先听主奏+贝斯，再听全曲，听不清主角就静音最忙的伴奏重比；不能试听不要声称听过。

**第一次写或模型容易跑偏时，优先读 `examples/phrase_first.py`。** 这是完整 16 小节原创示例，可借用时间轴和 API，换成这次请求的新旋律、和声与配器，不要每次输出同一首。

## 一、核心能力速览

- **乐器与音色**：110+ 预设（原声/电钢琴、古典/民谣木吉他、清音/过载/失真/金属/Djent 电吉他、Slap/指弹/拨片/合成/808 贝斯、弦乐群与独奏提琴、铜管/萨克斯、长笛/尺八、古筝/西塔琴/卡林巴、管风琴、八音盒/马林巴、Supersaw/Square/Saw Lead、Choir Pad、8-bit 芯片音色等），11 套鼓组与 60+ 鼓件名。完整列表见 `references/instruments.md` 或运行 `instruments --all`。
- **双引擎音源**：
  - **SoundFont 采样音源**（自动检测 FluidSynth + `.sf2`，已预装 FluidR3 GM）：钢琴、木/电吉他、弦乐、铜管、原声鼓等真实采样。
  - **内置物理建模与模拟合成器**（numpy/scipy/numba 驱动，零外部音源也能跑）：Karplus-Strong 拨弦（支持推弦 `bend`、滑音 `slide_to`、揉弦 `vibrato`）、FM 电钢琴、模拟四极滤波合成 Lead、Supersaw、Reese 贝斯、808 Sub、Lo-fi 合成鼓组。
- **专业混音与母带**：9 种带 2x 过采样非线性前级 + 箱体脉冲响应（Cab IR）的音箱模拟、参量 EQ、合唱、附点八分乒乓延迟、Freeverb 风格共享厅堂混响、轨道压缩、底鼓触发侧链闪避（`sidechain`）、磁带饱和、ITU-R BS.1770-4 响度（LUFS）测量与归一化、前瞻真峰值限幅（默认 -1.0 dBTP）。
- **乐理与作曲大脑**：原生乐理引擎支持 30+ 调式音阶（含都节、平调子、琉球、希贾兹、双和声、和声大调、利底亚属、吉普赛等日本/中东/民族调式）、罗马数字（含转位 `I6`/`V65`/`ii65`、副属 `V/V`、那不勒斯 `N6`）、和弦色彩升级（`colorize_chord`）、24+ 命名和声进行库（`PROGRESSIONS`）、贝斯线自动生成（`bassline` 支持 walking/octave/gallop/tumbao）、对位副旋律（`counter_melody`）与和弦移调（`transpose_chord`）。
- **HOYO-MiX 与进阶风格知识库**：`references/hoyomix.md`（米哈游音乐五大创作心法、七国调式与民族乐器替代映射、纯音乐替代人声技巧、崩 3/星铁/绝区零配方及 4 套已验证可运行代码）；`references/theory.md`（和声功能、色彩和弦、调式性格、离调转调、旋律对位、复合拍防错位指南与乐理 API）。
- **双向 MIDI**：导出多轨 `.mid`（含力度、弯音轮、延音踏板、变速 Tempo Map、10 通道鼓组与 bank 选择），也能把外部 MIDI 转成可编辑乐谱 JSON 进行改编、换音色、重混音。

## 二、标准工作流（重要：按这个流程做）

1. **环境自检**（首次使用或渲染异常时跑一次）：
   ```bash
   python3 <技能目录>/scripts/music_studio.py env
   ```
   如果 `sf2_ready: false` 但想要采样音色，运行 `bash <技能目录>/scripts/install_deps.sh` 安装 FluidSynth 与 GM SoundFont；装不上也没关系，内置合成引擎可以直接出完整作品。
2. **区分试听与创作**：只在用户明确要听内置 Demo 时直接渲染模板。要求创作时先做主旋律与段落设计，示例只参考技法。
3. **作曲与编曲**：根据用户指定的风格、情绪、时长或乐器要求创作。用户没给细节时**自己做主**（别反问一堆问题），选择合适 BPM、调式与段落结构（建议 40 秒～2 分钟的完整多段式作品，避免 8 秒碎片）。
   - **写之前先定四件事**：① 核心动机（2–6 个音 + 标志性节奏）② 调式与主和弦色彩（参考 `references/theory.md` 第二、三节）③ 和声进行（直接用 `PROGRESSIONS` 里的命名进行或罗马数字）④ 段落情绪曲线（铺垫→展开→异变→高潮→余韵，高潮可升调或先静默再爆发）。
   - **想做米哈游 / 原神 / 崩坏 / 星铁 / 绝区零 / 二次元游戏音乐风格**：**先读 `references/hoyomix.md`**（或其中对应地区/作品小节）获取调式、配器替代表与配方代码，不要只凭印象堆“钢琴+弦乐”。
   - 复杂编曲（多段落、鼓 Fill、Solo、贝斯走向、吉他 Riff）**优先写 Python 编曲脚本**调用 `studio.compose.Project`（见第三节）。
   - 简单或规则清晰的编曲可以直接写乐谱 JSON（完整规范见 `references/schema.md`）。
4. **静态检查（必做）**：
   ```bash
   python3 <技能目录>/scripts/music_studio.py validate score.json
   ```
   确保 `"valid": true`，并阅读 `issues` 中的音域/复音/调性提示（例如吉他同一刻超过 6 个音、钢琴超 88 键音域等）。
5. **正式渲染**：
   ```bash
   python3 <技能目录>/scripts/music_studio.py render score.json -o <输出目录> --formats mp3,wav --stems
   ```
   默认 `--engine auto`（智能混合采样与合成音源）。输出目录会生成 `mix.mp3`、`mix.wav`、`score.mid`、`score.json`、`analysis.json`、可选 `stems/*.wav` 和**内嵌音频与滚动钢琴卷帘的 `preview.html`**。
6. **读 `analysis.json` 做混音迭代**（这是拉开业余与专业差距的一步）：
   - 检查 `audio.integrated_lufs`（是否接近目标）、`true_peak_dbtp`（应 ≤ -0.5）、`clipped_samples`（必须为 0）、`stereo_correlation`（不能小于 0 太多，避免反相）、`spectral_bands_pct` 与 `diagnostics` 中的所有 `warn`/`error`。
   - 对比各轨 `tracks[i].lufs`：主旋律/Solo 应比伴奏铺底高出约 **2～5 LU**；鼓与贝斯稳定清晰。若某伴奏轨比主旋律还响，调低它的 `gain_db` 再渲染。
   - 若某条分轨渲染异常（如采样音源某音色意外无声），渲染器会自动回退到内置合成器并写入 `warnings`；也可对该轨指定 `"engine": "synth"` 强制内置合成。
7. **交付给用户**：调用 `present_files` 展示结果。建议顺序：
   - 第 1 个放 `preview.html`（会在预览面板直接打开，可边听边看钢琴卷帘与鼓点，支持 0.5×/0.75× 慢速不变调扒谱）；
   - 再放 `mix.mp3`、`score.mid`（方便用户拖进 DAW 二次制作），以及需要时的 `score.json`（可编辑源乐谱）。

> 说明：命令中的 `scripts/music_studio.py` 可换成绝对路径执行（例如 `python3 /root/.codebuddy/skills/ai-music-studio/scripts/music_studio.py ...`），脚本会自动把自身所在目录加入 `sys.path`，不依赖当前工作目录。

## 三、推荐作曲方式：Python 编曲构建器（适合多段落与独奏）

完整作品参考 `examples/phrase_first.py`。下方是分散的 API 用法片段，不是完整成曲，不要把未填满的段落或一直重复的 Riff 原样交付。在临时目录写 `compose_song.py`（通过 `PYTHONPATH` 或 `sys.path.insert` 指向技能 `scripts/`）：

```python
import sys
sys.path.insert(0, "<技能目录>/scripts")
from studio.compose import Project

# 1. 创建工程：调式用于罗马数字和弦解析；master 参数直接写在关键字参数里
p = Project("雨夜公路", bpm=112, key="D minor", time_signature=(4, 4), style="Synth Rock",
            target_lufs=-14.0, reverb_size=0.8, delay_beats=0.75)

# 2. 标注段落（播放器里会出现可点击的段落跳转标签；只是标记，不会自动排列音符）
for name, bars in [("Intro", 4), ("Verse", 8), ("Chorus", 8), ("Guitar Solo", 8), ("Outro", 4)]:
    p.section(name, bars)

# 3. 鼓：kit 指定鼓组，pattern 写步进鼓谱；repeat 控制循环小节数
dr = p.drums("架子鼓", kit="drumkit.power", gain_db=1.0, compressor=0.3)
dr.pattern({"kick": "X.....x...x.....", "snare": "....X.......X..+", "closed_hat": "x.x.x.x.x.x.x.x."}, start=16, repeat=4)
# 过门精确鼓击：drum_notes（或 notes 里写 {"drum": ...}）
dr.notes([{"t": 30, "drum": "high_tom", "vel": 0.9}, {"t": 30.25, "drum": "mid_tom", "vel": 0.9},
          {"t": 30.5, "drum": "low_tom", "vel": 0.9}, {"t": 31, "drum": "crash", "vel": 1.0}])

# 4. 钢琴：罗马数字进行（自动按拍位顺序展开），和弦扫弦错位 strum + 延音踏板
keys = p.track("钢琴", "piano.grand", role='harmony', pan=0.15, reverb=0.3)
keys.roman(["i", "VI", "III", "VII"], start=0, dur=4, repeat=3, voicing="open", octave=3, vel=0.65, strum=0.02)
for b in range(1, 9):
    keys.sustain(b, 1)

# 5. 节奏电吉他：双轨声像 + 闷音 Riff（x=闷音, X=开放重扫, .=休止）
gL = p.track("吉他L", "guitar.distortion", pan=-0.62, gain_db=-4)
gL.guitar_riff("D5", "x.x.xx..x.x.xx..", start=32, repeat=8, step=0.25, position=5)

# 6. 贝斯：旋律写法支持固定时值列表或 (音高, 时值) 元组
bass = p.track("贝斯", "bass.pick", gain_db=0)
bass.melody([("D2", 1), ("D2", 0.5), ("D3", 0.5), ("A2", 1), ("D2", 1)], start=32, vel=0.85)

# 7. 带推弦和揉弦的电吉他 Solo：建议 engine="synth" + amp 音箱
solo = p.track("Solo吉他", "guitar.lead", role='lead', mono=True, engine="synth", amp="lead_drive", gain_db=-2, delay=0.18)
solo.notes([
    {"t": 32, "dur": 2, "note": "A4", "bend": 3, "bend_portion": 0.2, "vibrato": 0.6, "vel": 0.95},
    {"t": 34, "dur": 1, "note": "D5", "slide_to": "F5", "vel": 0.9},
])

# 8. 可选：只在转场两小节托住长音，不复制钢琴全段
p.track("Pad", "pad.warm", role='pad', gain_db=-5, sidechain=0.25).at(7).melody([('F4', 3.5), ('r', 0.5), ('G4', 3)], vel=0.48)

p.save("score.json")
```

关键 API（`studio.compose`）：
- `p.track(name, instrument=None, kit=None, **轨道字段)` -> `TrackBuilder`；鼓轨用 `p.drums(name, kit=...)` 更省事。
- `tb.notes(list_of_dicts, start=None)`：不写 `start` 时 `t` 是绝对拍位；写了 `start` 时 `t` 是相对 `start` 的偏移。字典里含 `"drum"` 自动进入鼓轨事件。
- `tb.melody(seq, start=..., dur=..., vel=..., octave=4)`：`seq` 元素为音名/MIDI 数、`(音高, 时值)` 元组或 `"r"` 休止符，自动串成连续旋律并推进光标，可连续多次调用写多句。
- `tb.chords(list, start=..., dur=拍数, repeat=次数, roman=False, voicing=..., octave=..., strum=...)` 与 `tb.roman(罗马数字列表, ...)`：按顺序排拍位，不会叠音。
- `tb.progression(source, start=..., dur=每和弦拍数, repeat=列表循环次数, color=False, color_style="anime"|"lush"|"jazz", voicing="open", octave=3, vel=0.7, strum=0.02, arp=None)`：**一键写命名进行或罗马数字/和弦列表**！`source` 支持进行名（`'royal_road'` 日系王道、`'hope_lift'` 崩3救赎、`'epic_battle'` 史诗战斗、`'borrowed_iv'` 小下属催泪、`'chinese_sus'` 国风悬置、`'funk_two'` 放克等 24+ 个，支持中文别名如 `'王道'`、`'救赎'`），也支持罗马数字列表或具体和弦列表。`color=True` 自动把三和弦升级成 add9/maj9/m9 等色彩和弦。`arp` 可传 `'updown'` 或 `{"pattern":"up","step":0.25,"octaves":2}` 开启琶音器（轨道级开关，琶音轨请单独建轨）。**注意 `repeat` 是整个列表的循环次数**：4 和弦 `dur=4` 时 1 次 `repeat` = 4 小节（16 拍）！
- `tb.bassline(source, start=..., dur=每和弦拍数, repeat=1, style="root5"|"whole"|"octave"|"gallop"|"walking"|"tumbao", octave=2, vel=0.85)`：自动生成跟着和弦走的贝斯线（含 walking 半音趋近、摇滚 gallop、拉丁 tumbao），写进该轨 `notes`。
- **其他乐理函数**（`from studio import theory`）：`theory.get_progression(名字, key="D minor", color=True)` 返回和弦列表；`theory.colorize_chord("C","jazz")` → `'Cmaj9'`；`theory.transpose_chord("Bbmaj7", 2)` → `'Cmaj7'`（整段和弦转调用）；`theory.counter_melody(主旋律notes, key, motion="mix")` 自动生成三六度/反向对位副旋律；`theory.motif_transform` 做动机模进/倒影/逆行；`theory.scale_notes("D miyako_bushi", octave=4)` 取调式音阶 MIDI 列表。
- `tb.pattern(pattern_dict_or_str, start=..., repeat=..., step=0.25)`、`tb.fill(pattern, bar=第几小节)`：鼓 Pattern 与指定小节 Fill。
- `tb.guitar_riff(chord, pattern, start=..., repeat=..., step=0.25, position=品位, style="power")`：五和弦闷音 Riff。
- 内部光标链式定位：新 `TrackBuilder` 的 `cursor` 初始为 0，也可以用 `.at(小节号)`（1 起算）、`.advance(bars=小节数)` 移动光标后省略 `start` 连续写作。

## 四、纯 JSON 作曲速查（适合直接手写或改模板）

完整字段与取值范围见 `references/schema.md`。最小可读示例：

```json
{
  "title": "晨光练习曲", "bpm": 96, "key": "C major", "time_signature": [4, 4],
  "master": {"target_lufs": -14.5, "reverb_size": 0.8},
  "sections": [{"name": "Intro", "bars": 2}, {"name": "Main", "bars": 4}],
  "tracks": [
    {"name": "钢琴左手", "instrument": "piano.grand", "pan": -0.15, "octave": 2,
     "arp": {"pattern": "updown", "step": 0.5, "octaves": 2},
     "chords": ["Cmaj7", "Am7", "Fmaj7", "G7", "Cmaj7", "Am7"]},
    {"name": "钢琴右手", "instrument": "piano.grand", "pan": 0.12,
     "notes": [{"t": 0, "dur": 1.5, "note": "E5"}, {"t": 1.5, "dur": 0.5, "note": "G5"},
               {"t": 2, "dur": 2, "note": "C5"}]},
    {"name": "鼓", "kit": "drumkit.standard", "humanize": 0.06,
     "drums": [{"t": 8, "repeat": 4, "pattern": {"kick": "x...x...", "snare": "..x...x.", "closed_hat": "x.x.x.x.x.x.x.x."}}]}
  ]
}
```
- 音高 `C4` = 中央 C = MIDI 60；数值 `t`/`dur` 单位是**四分音符拍数**（4/4 拍一小节 = 4）；字符串 `"1/4"` = 四分音符 1 拍，`"1/8"` = 0.5 拍，`"1bar"` = 一小节。
- 省略 `t` 的 `chords` 会自动按 `dur` 依次排列，不会叠在一起。
- 鼓步进字符：`X` 重音、`x` 正常、`o` 中、`+` 幽灵音、`.`/`-` 休止；`pattern` 的值也可以是字符串列表，按 `repeat` 循环轮换做变化。
- 风格与乐器具体怎么配，参考 `references/styles.md` 里的 **12 种曲风配方**（摇滚/金属、Synthwave、Lo-fi、爵士、放克、史诗管弦、新古典钢琴、EDM、后摇氛围、8-bit、国风、Bossa Nova），以及 `references/hoyomix.md` 的米哈游地域/作品专属配方。

## 五、内置参考曲谱模板（可直接听，也可当改编起点）

`templates/` 下内置四首手工编曲的完整多段落纯音乐模板：
- `liyue_crimson_thunder.json`：《赤霄惊雷 Crimson Thunder》— **HOYO-MiX 式国风史诗战斗**：五声旋律与摇滚和声交织、尺八引子、古筝刮奏与分解、琵琶（三味线）扫弦、竹笛与二胡（小提琴）对话、太鼓与中国镲融入摇滚鼓、高潮二胡叠失真电吉他 Solo，BPM 132，D 小调，18 轨，时长约 1:03。
- `neon_rain.json`：《霓虹雨夜 Neon Rain Overdrive》— Synthwave × 摇滚/新古典，BPM 116，D 小调，14 轨（双轨失真/过载吉他、80s 清音分解、推弦吉他 Solo、Rhodes、钢琴、Supersaw 主音、双贝斯、弦乐与侧链 Pad），时长约 1:48。
- `lofi_cafe.json`：《落日喫茶店 Lo-fi Jazz Sunset》— Lo-fi Jazzhop / Neo-Soul，BPM 78，F 大调，黑胶底噪 + 合成 Lo-fi 鼓 + Rhodes + 爵士吉他省略根音 + 半音趋近贝斯 + 萨克斯/颤音琴对话，时长约 1:47。
- `starlit_piano.json`：《星轨夜曲 Starlit Nocturne》— 新古典双手钢琴 + 大提琴对位 + 弦乐 + 钢片琴，BPM 70，Ab 大调，时长约 1:58。

命令行一键渲染模板：
```bash
python3 <技能目录>/scripts/music_studio.py demo --list
python3 <技能目录>/scripts/music_studio.py demo --style neon_rain --out-dir <输出目录>
```

## 六、混音与音色实战建议（避坑清单）

1. **吉他超像真人的秘诀**：
   - 节奏吉他用两轨声像 `pan: -0.62` 与 `+0.62`（如 `guitar.distortion` 和 `guitar.overdrive`），写相似的 Riff 但力度/扫弦略微差异（`guitar_riff` 轻松做到），立刻获得唱片级宽度。
   - 采样失真吉他（`engine: auto/sf2` 的 `guitar.distortion` / `guitar.overdrive`）本身已有音箱失真，**不要重复开 `amp`**（编译器对非显式 `amp` 已自动防叠加）；短 `dur` 音符天然形成闷音断奏。
   - 需要真实推弦、滑音、揉弦的电吉他 Solo 或前奏独奏时，用 `"engine": "synth"` + `amp: "lead_drive"`，内置 Karplus-Strong 拨弦 + 音箱 IR 会把推弦弯音表现得非常生动；音符写 `bend`（半音数，可小数如 1.5/3）与 `vibrato: 0.5`。
   - 一把吉他只有 6 根弦：单轨同一时刻不要超过 6 个音（`validate` 会检查）；需要交响或键盘厚度和声交给钢琴/Pad。
2. **让鼓有灵魂**：别整首歌只用同一个 4 小节 Loop！主歌闭镲 8 分、副歌换开镲反拍或 Ride，每 4/8 小节加一个小 Fill，Pre-Chorus 最后一拍做军鼓滚奏渐强（`drum_notes` 力度从 0.35 写到 1.0），下一段开头砸 `crash`。
3. **贝斯不糊**：贝斯居中 `pan: 0`，开启 `mono: true`（贝斯预设已默认开启）；低频段在底鼓和贝斯之间协调（底鼓足时贝斯 `eq: {"low_cut": 35, "bass": 1}`）。
4. **空间与宽度**：所有乐器的 `reverb` 是送到**同一个共享厅堂混响**的发送量（干声近、混响远：主旋律 `reverb` 0.15–0.25，弦乐/Pad 0.35–0.5），比各轨各自加混响更干净。`delay` 是共享的附点八分（或 `master.delay_beats` 指定拍数）乒乓延迟，Solo/Arp 发 0.2–0.35 最好听。
5. **响度与动态**：不要为了「大声」把 `target_lufs` 压到 -8！母带会自动限幅，塞太满会失去冲击力。流行/摇滚 `-14` 到 `-13`、EDM `-12` 到 `-13`、Lo-fi `-15` 到 `-16`、古典/氛围 `-15` 最自然。
6. **改编现有 MIDI**：
   ```bash
   python3 <技能目录>/scripts/music_studio.py import-midi input.mid -o imported_score.json
   ```
   导入后的 JSON 每轨带有 `instrument`（自动按 GM 音色号匹配预设）与 `notes`/`drum_notes`，你可以直接给某轨换乐器（比如把钢琴改成 `guitar.clean`）、调鼓组、加效果器再渲染。

