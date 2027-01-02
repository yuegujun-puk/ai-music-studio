# ai-music-studio

给予AI各种音乐创作相关工具，以达到为用户输出更优质音乐的目的

一个面向 AI Agent（CodeBuddy / WorkBuddy / Claude Code 等兼容技能目录的工具）的**纯音乐（Instrumental）作曲、编曲、混音与母带技能**。AI 不只是写提示词，而是直接调用本地多乐器工具链写出完整乐曲，并导出可听的音频、MIDI、分轨与可视化播放器。

## 先听一首疏密有别的原创示例

安装依赖后，在项目根目录执行：

```bash
python3 examples/phrase_first.py
python3 scripts/music_studio.py validate phrase_first.json
python3 scripts/music_studio.py render phrase_first.json -o out/phrase_first --formats wav,mp3 --stems
```

`examples/phrase_first.py` 用同一条和声线安排 16 小节《潮水退后》：先长笛与钢琴，第二段在笛声留白处加电钢回应与节奏组，第三段变奏，末段撤鼓渐慢。想对比自己的旧曲，直接重新渲染原 JSON 即可；建议标注轨道 `role`，尤其是 `lead`、`counter` 与 `harmony`。用相同响度比较，避免只挑更响的版本。

- `expressive` 和 `auto_balance` 是默认开启的顶层开关，可分别关闭做演奏/混音对照。`humanize: 0` 可单独保留某一轨的严格节拍；柱式和弦要保留原位用 `voice_lead: false`。详见 `references/schema.md`。
- `validate` 和 `analysis.json` 提示低音区挤压、主旋律半音摩擦、双主奏及长句无休止等问题。提示不是禁令，刻意的紧张音、齐奏可以保留。`analysis.json` 分轨会列出角色、静态补偿 `balance_db` 与让位深度 `duck_db`。MIDI 保留演奏拍点、力度和扫弦，不包含音频效果和动态让位包络。

## 核心能力

- **双引擎音源**
  - **FluidSynth + SoundFont**：110+ 真实采样乐器预设（钢琴、电钢琴、弦乐、木管、铜管、贝斯、清音/失真吉他等）与 11 套鼓组（Standard、Rock、Jazz、Brush、TR-808、TR-909、Lo-fi、Cinematic 等），60+ 独立鼓件。
  - **内置物理建模 / 模拟合成引擎**（NumPy + SciPy + Numba）：Karplus-Strong 电吉他（支持推弦、滑音、揉弦、闷音、Power Chord Riff）、FM Rhodes、Supersaw、Reese、808 Sub、Choir Pad、合成鼓机等，**支持 10 种电吉他音箱模拟与箱体 IR**（clean / crunch / overdrive / high_gain / metal / djent / fuzz 等）。
- **乐理与作曲大脑（含 HOYO-MiX 风格知识库）**
  - **30+ 调式音阶**：大小调、教会调式（多利亚/弗里吉亚/利底亚/混合利底亚等）、五声与七声民族调式，以及都节调式 `miyako_bushi`、平调子 `hirajoshi`、琉球 `ryukyu`、岩户 `iwato`、希贾兹 `hijaz`、双和声 `double_harmonic`、和声大调 `harmonic_major`、吉普赛 `hungarian_minor`、利底亚属 `lydian_dominant` 等日本/中东/异域调式。
  - **罗马数字和声**：支持副属和弦 `V/V` / `V/vi`、转位数字低音（`I6`、`IV64`、`V65`、`ii65`、`V43`、`V42`）、那不勒斯和弦 `N` / `N6`、半减七 `iiø7` 与小调导七正确根音；正确的升降号拼写（F 大调四级输出 `Bb` 而非 `A#`）。
  - **作曲算法 API**：`colorize_chord` 色彩和弦升级（anime / lush / jazz）、24+ 命名进行库 `PROGRESSIONS`（日系王道 4536、小室进行、崩坏 3 式救赎进行 `hope_lift`、那不勒斯宿命进行等，支持中文别名查询）、`transpose_chord` 和弦移调、`counter_melody` 对位副旋律生成、6 种风格贝斯线生成（whole / root5 / octave / gallop / walking / tumbao）。
  - `TrackBuilder` 新增 `.progression(...)`（支持命名进行/罗马数字/和弦符号与琶音器联动）与 `.bassline(...)` 方法。
  - **HOYO-MiX 风格知识库**（`references/hoyomix.md`）：米哈游（原神/崩坏3/星穹铁道/绝区零）五大作曲心法、七国调式与配器映射、民族乐器替代音色表、纯音乐替代人声技巧、4 套已验证可运行的完整编曲代码配方。
- **作曲与编曲工具链**
  - Python 编曲构建器（`Project` / `TrackBuilder`）或纯 JSON 乐谱双入口。
  - 和弦符号解析（含 slash bass、九/十一/十三和弦、alter）、吉他可弹指法自动搜索、平滑声部连接、琶音器、Euclidean 节奏、动机变形。
  - 鼓步进 DSL（`X x o + (` 与 `.` 休止）、16 分网格 swing、可复现人性化力度、延音踏板 CC64、MIDI 弯音轮。
  - 变速 `TempoMap`（线性渐变速积分），保证 SF2 采样音源、合成音源、MIDI 与音频精确对齐。
- **混音与母带**
  - 自动分轨电平配平、RBJ EQ、压缩、合唱、乒乓延迟、厅堂混响、底鼓侧链闪避、Lo-fi 黑胶底噪与磁带饱和。
  - ITU-R BS.1770-4 K 加权 LUFS 响度归一化、4x 过采样真峰值检测与前瞻限幅器（零削波）。
- **丰富交付物与可视化播放器**
  - 导出 MP3、24-bit WAV、可选 FLAC、多轨 SMF Format 1 MIDI、每轨独立 `stems/*.wav`、`score.json`、`analysis.json`（响度/真峰值/频段/动态范围诊断与改进建议）。
  - 单文件自包含 `preview.html`（内嵌音频，免 HTTP 服务）：滚动钢琴卷帘 + 鼓轨道 + 频谱柱 + 段落跳转 + 0.5×/0.75×/1.25× 变速不变调播放 + 分轨高亮。
  - MIDI 导入改编：读取外部 `.mid` 转为乐谱 JSON 重新配器渲染。

## 安装

### 1. 克隆到技能目录

```bash
git clone https://github.com/yuegujun-puk/ai-music-studio.git ~/.codebuddy/skills/ai-music-studio
```

### 2. 安装系统与 Python 依赖

脚本支持 `apt` / `brew` / `dnf` / `pacman`，会安装 FluidSynth、`FluidR3_GM.sf2` SoundFont、ffmpeg 及 Python 依赖：

```bash
bash ~/.codebuddy/skills/ai-music-studio/scripts/install_deps.sh
```

> 即使没有 SoundFont，技能也会自动回退到内置合成引擎，仍可完整出曲。

### 3. 环境自检

```bash
python3 ~/.codebuddy/skills/ai-music-studio/scripts/music_studio.py env
```

## 快速上手

### 方式一：直接用自然语言让 AI 作曲

在支持技能的对话里直接说，例如：

- 「来一首原神璃月风格的国风史诗战斗纯音乐，二胡和竹笛对话，高潮加电吉他」
- 「写一首崩坏 3 风格的催泪钢琴摇滚纯音乐，先钢琴独白最后升调爆发」
- 「来一首 145 BPM 的金属纯音乐，双踩密集一点，电吉他带 breakdown 和推弦 solo」
- 「把这个 `score.mid` 改编成 Lo-fi 爵士，用 Rhodes 和 Brush 鼓组重新混音」

### 方式二：命令行直接调用

```bash
# 查看支持的乐器 / 鼓件 / 音箱模型
python3 scripts/music_studio.py instruments --category guitar
python3 scripts/music_studio.py instruments --amps

# 校验并渲染乐谱（输出 MP3、WAV、MIDI、分轨和 preview.html）
python3 scripts/music_studio.py validate song.json
python3 scripts/music_studio.py render song.json -o out/song --stems --formats mp3,wav

# 渲染内置示范模板：liyue_crimson_thunder / neon_rain / lofi_cafe / starlit_piano
python3 scripts/music_studio.py demo --list
python3 scripts/music_studio.py demo --style liyue_crimson_thunder

# 导入外部 MIDI 改编
python3 scripts/music_studio.py import-midi input.mid --out score.json

# 音频响度与混音诊断
python3 scripts/music_studio.py analyze mix.wav
```

## 目录结构

```text
ai-music-studio/
├── SKILL.md                  # 技能入口定义（触发描述、标准工作流、示例与避坑清单）
├── scripts/
│   ├── music_studio.py       # CLI 主入口（render / validate / analyze / instruments / demo / import-midi / env）
│   ├── install_deps.sh       # 跨平台依赖安装脚本
│   └── studio/               # 核心库
│       ├── theory.py         # 乐理引擎：30+ 调式、罗马数字转位/副属、色彩和弦、进行库、对位与贝斯生成
│       ├── presets.py        # 110+ 乐器预设、鼓件映射、鼓组与 10 种音箱模型
│       ├── synth.py          # 物理建模与模拟合成引擎、合成鼓机
│       ├── fx.py             # EQ、音箱 IR、延迟混响、压缩、侧链、LUFS 与限幅母带
│       ├── compiler.py       # 乐谱编译、鼓 DSL 展开、TempoMap 变速对齐
│       ├── compose.py        # Python 编曲构建器 Project / TrackBuilder（含 progression / bassline）
│       ├── midi_io.py        # 多轨 SMF MIDI 读写与弯音轮
│       ├── renderer.py       # 并行多轨渲染、效果链、混音母带与导出
│       ├── analyze.py        # 乐谱检查与混音音频诊断
│       └── html_player.py    # 自包含可视化播放器生成器
├── references/
│   ├── schema.md             # JSON 乐谱字段与时间/音高规则详解
│   ├── instruments.md        # 全部乐器、别名、鼓件、鼓组与音箱模型对照表
│   ├── styles.md             # 12 种曲风（摇滚/金属/Synthwave/Lo-fi/爵士/管弦等）编曲配方
│   ├── theory.md             # 实战乐理手册（和声功能、调式性格、色彩和弦、离调转调、复合拍防错位指南）
│   └── hoyomix.md            # HOYO-MiX（米哈游系游戏音乐）风格拆解与 4 套完整编曲配方代码
├── templates/                # 四首完整编曲 JSON 模板
│   ├── liyue_crimson_thunder.json  # 《赤霄惊雷》：HOYO-MiX 式国风史诗战斗（BPM 132，18 轨，二胡叠失真吉他）
│   ├── neon_rain.json        # 《霓虹雨夜》：Synthwave × Melodic Rock（BPM 116，14 轨，含推弦吉他 Solo）
│   ├── lofi_cafe.json        # 《落日喫茶店》：Lo-fi Jazz（BPM 78，黑胶脏鼓 + Rhodes + 萨克斯）
│   └── starlit_piano.json    # 《星轨夜曲》：新古典钢琴（BPM 70，左右手钢琴 + 弦乐 + 大提琴）
└── tests/
    ├── test_studio.py        # 核心管线单元与集成测试
    └── test_theory_hoyomix.py # 新增乐理引擎与 HOYO-MiX 进行/调式测试
```

## 运行测试

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## 许可证

本仓库采用仓库根目录 `LICENSE` 中的 **PolyForm Strict License 1.0.0**。使用该许可证允许的范围内，请保留 `LICENSE` 文件。
