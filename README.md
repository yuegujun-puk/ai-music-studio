# ai-music-studio

给予AI各种音乐创作相关工具，以达到为用户输出更优质音乐的目的

一个面向 AI Agent（CodeBuddy / WorkBuddy / Claude Code 等兼容技能目录的工具）的**纯音乐（Instrumental）作曲、编曲、混音与母带技能**。AI 不只是写提示词，而是直接调用本地多乐器工具链写出完整乐曲，并导出可听的音频、MIDI、分轨与可视化播放器。

## 核心能力

- **双引擎音源**
  - **FluidSynth + SoundFont**：110+ 真实采样乐器预设（钢琴、电钢琴、弦乐、木管、铜管、贝斯、清音/失真吉他等）与 11 套鼓组（Standard、Rock、Jazz、Brush、TR-808、TR-909、Lo-fi、Cinematic 等），60+ 独立鼓件。
  - **内置物理建模 / 模拟合成引擎**（NumPy + SciPy + Numba）：Karplus-Strong 电吉他（支持推弦、滑音、揉弦、闷音、Power Chord Riff）、FM Rhodes、Supersaw、Reese、808 Sub、Choir Pad、合成鼓机等，**支持 10 种电吉他音箱模拟与箱体 IR**（clean / crunch / overdrive / high_gain / metal / djent / fuzz 等）。
- **作曲与编曲工具链**
  - Python 编曲构建器（`Project` / `TrackBuilder`）或纯 JSON 乐谱双入口。
  - 和弦符号解析（含 slash bass、九/十一/十三和弦、alter）、罗马数字级数与副属和弦、吉他可弹指法自动搜索、平滑声部连接、琶音器、Euclidean 节奏、动机变形。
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

- 「来一首 145 BPM 的金属纯音乐，双踩密集一点，电吉他带 breakdown 和推弦 solo」
- 「用钢琴和大提琴写一段雨夜氛围纯音乐，3 分钟左右，导出 WAV 和分轨」
- 「把这个 `score.mid` 改编成 Lo-fi 爵士，用 Rhodes 和 Brush 鼓组重新混音」

### 方式二：命令行直接调用

```bash
# 查看支持的乐器 / 鼓件 / 音箱模型
python3 scripts/music_studio.py instruments --category guitar
python3 scripts/music_studio.py instruments --amps

# 校验并渲染乐谱（输出 MP3、WAV、MIDI、分轨和 preview.html）
python3 scripts/music_studio.py validate song.json
python3 scripts/music_studio.py render song.json --stems --formats mp3,wav

# 渲染内置示范模板：neon_rain / lofi_cafe / starlit_piano
python3 scripts/music_studio.py demo --list
python3 scripts/music_studio.py demo --style neon_rain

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
│       ├── theory.py         # 乐理、和弦、罗马数字、吉他指法、动机变形
│       ├── presets.py        # 110+ 乐器预设、鼓件映射、鼓组与 10 种音箱模型
│       ├── synth.py          # 物理建模与模拟合成引擎、合成鼓机
│       ├── fx.py             # EQ、音箱 IR、延迟混响、压缩、侧链、LUFS 与限幅母带
│       ├── compiler.py       # 乐谱编译、鼓 DSL 展开、TempoMap 变速对齐
│       ├── compose.py        # Python 编曲构建器 Project / TrackBuilder
│       ├── midi_io.py        # 多轨 SMF MIDI 读写与弯音轮
│       ├── renderer.py       # 并行多轨渲染、效果链、混音母带与导出
│       ├── analyze.py        # 乐谱检查与混音音频诊断
│       └── html_player.py    # 自包含可视化播放器生成器
├── references/
│   ├── schema.md             # JSON 乐谱字段与时间/音高规则详解
│   ├── instruments.md        # 全部乐器、别名、鼓件、鼓组与音箱模型对照表
│   └── styles.md             # 12 种曲风（摇滚/金属/Synthwave/Lo-fi/爵士/管弦等）编曲配方
├── templates/                # 三首完整编曲 JSON 模板
│   ├── neon_rain.json        # 《霓虹雨夜》：Synthwave × Melodic Rock（BPM 116，14 轨，含推弦吉他 Solo）
│   ├── lofi_cafe.json        # 《落日喫茶店》：Lo-fi Jazz（BPM 78，黑胶脏鼓 + Rhodes + 萨克斯）
│   └── starlit_piano.json    # 《星轨夜曲》：新古典钢琴（BPM 70，左右手钢琴 + 弦乐 + 大提琴）
└── tests/
    └── test_studio.py        # 12 项单元与集成测试
```

## 运行测试

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## 许可证

本仓库采用仓库根目录 `LICENSE` 中的 **PolyForm Strict License 1.0.0**。使用该许可证允许的范围内，请保留 `LICENSE` 文件。
