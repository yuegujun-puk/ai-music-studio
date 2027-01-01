# 12 种纯音乐曲风的编曲、和声与音色配方

给 AI 的作曲指导：好音乐的核心不是「音色堆满」，而是 **清晰的和声进行 + 抓耳的旋律动机（Motif）+ 段落对比与呼吸感 + 像真人一样的律动细节**。下面配方可直接用来快速搭架子再即兴发挥。

> **延伸阅读**：更多进阶和声（借和弦、转位低音线条、那不勒斯、转调与复合拍写法）与色彩和弦库见 **`references/theory.md`**；想做**米哈游 HOYO-MiX（原神/崩坏3/星铁/绝区零）或奇幻游戏配乐风格**，请读 **`references/hoyomix.md`**（含七国调式配器、民乐替代音色与完整配方代码）。

## 0. 通用的作曲质量原则

1. **动机重复与变形**：写一句 2 小节好听的核心动机（3–6 个音就够），第 2 遍原样重复加深记忆，第 3–4 遍做模进（整体上移/下移 2–3 度）、倒装或高八度变化。用 `studio.theory.motif_transform(notes, transpose=...)` 可自动做旋律变形。
2. **和声服务情绪**：
   - 明亮大调：`I - V - vi - IV`（流行万金油）、`I - iii - IV - V`、`IV - V - iii - vi`（日系王道进行，在 F 大调就是 `Bb - C - Am - Dm`）。
   - 忧郁小调/摇滚：`i - VI - III - VII`（Dm-Bb-F-C）、`i - VII - VI - V` 或 `i - bVII - bVI - V7`（**安达卢西亚终止式**，吉他 Solo 和史诗金属神级和声）。
   - 深情爵士/Citypop：`IVmaj9 - iii7 - ii9 - V7` 或 `iii7 - vi7 - ii9 - V7`、借用和弦 `iiim7 -> bIIImaj7`。
   - 史诗管弦/游戏配乐：`i - bVI - bIII - bVII`、`i - iv - VI - V`、持续低音（Pedal Point）上叠加上方和弦变化。
3. **节奏留呼吸**：旋律不要每一拍都塞满音符，乐句之间留 1–2 拍休止给鼓或回音回应（Call & Response）。用 `velocity` 做起伏：重拍和句首 `0.85–1.0`，经过音/弱拍 `0.55–0.7`。
4. **段落动态对比**：Intro 留白 -> Verse 减法（只留鼓的骨架、分解和弦、轻贝斯）-> Pre-Chorus 加军鼓密度/升高音区做张力 -> Chorus 全奏砸下来。可以用 `tempo_map` 在结尾做 `{"t": 拍位, "bpm": 慢速, "ramp": true}` 渐慢收尾。
5. **像真人演奏**：
   - 鼓：军鼓 2、4 拍落点清楚，加入 ghost note（`+` 字符）、反拍开镲（`open_hat` 在 `..o...o.` 位置）、每 4 或 8 小节做鼓 Fill（嗵鼓下行 `high_tom -> mid_tom -> low_tom` + 军鼓滚奏渐强），最后一个 Fill 后留半拍空白接副歌大镲 Crash，冲击力极强。
   - 钢琴：右手旋律轨与左手伴奏轨分开写（左 `pan: -0.15`、右 `pan: 0.12`），和弦 `strum: 0.02` 加上 `sustain` 踏板延长连接和弦，低音区不要塞密集三度（用 `octave` 或五度/八度）。
   - 电吉他：节奏吉他写双轨 `pan: ±0.6`；强力五和弦用 `guitar_riff` 或 `voicing: "guitar", style: "power"`；闷音段落用 `dur` 短音 + `x` 字符节奏。
   - 贝斯：普通流行/摇滚跟底鼓节奏锁死（Kick 响贝斯响），Root + 五音 + 八度跳跃就有推动力；爵士加半音趋近音（在下一根音前 1 拍弹 `下一根音±1` 半音的经过音）。
6. **避免频段打架**：
   - Pad / 弦乐铺底给中频让位：`eq: {"low_cut": 100, "lowmid": -2}`，音量 `gain_db` 放在 `-4`～`-8` 左右（比主旋律低 4–6 LU）。
   - 失真吉他低频收敛：`eq: {"low_cut": 110–130}`，给底鼓和贝斯让出低频空间。
   - 底鼓和贝斯保持居中（`pan: 0`），Sub/808 不要用宽立体声。
   - 铺底 Pad 加 `sidechain: 0.5`–`0.7`，底鼓一响 Pad 轻轻缩一下，立刻获得现代电子乐的律动感。

---

## 1. 摇滚 / 金属 / 新古典速弹（Rock / Metal / Neoclassical）
- **BPM**：摇滚 110–135，金属 130–180，力量金属 160–190。
- **音色**：鼓 `drumkit.power` 或 `drumkit.standard`；节奏吉他 L/R 双轨（`guitar.distortion` + `guitar.overdrive` 或 `guitar.metal`/`guitar.djent`），电吉他 Solo 用 `guitar.lead` 配 `engine: "synth"` + `amp: "lead_drive"`（能真实弯音轮推弦、滑音、揉弦）；贝斯 `bass.pick`；可加 `strings.slow` 或 `synth.saw_lead` 增强交响/热血感。
- **技巧**：写 Riff 用 `TrackBuilder.guitar_riff("D5", "x..xx...x..xx...", step=0.25, position=5)`。Solo 音阶：小调五声（`D minor_pentatonic`）、布鲁斯音阶（`blues`）、和声小调（`harmonic_minor`，配 `V7` 属和弦演奏非常新古典）。推弦动作：小三度推弦（`bend: 3`）落在和弦三音/五音上最带感。
- **参考曲谱**：内置模板 `templates/neon_rain.json`。

## 2. Synthwave / 赛博朋克 / 复古合成器浪潮
- **BPM**：84–110（Outrun 律动）或 110–125（Darksynth 更猛）。
- **音色**：`pad.warm`（开 `sidechain: 0.65` 泵感）、`synth.supersaw` 主旋律、`synth.saw_lead` 高八度叠层（`transpose: 12`）、`synth.arp_pluck` 16 分琶音（`arp: {"pattern":"up","step":0.25,"octaves":2}`）、`bass.synth` 八分音符跳跃根音（根音与八度交替）、`guitar.80s_clean` 清音合唱分解、`drumkit.tr909` 或 `drumkit.power`（大混响门限鼓可用高 `reverb` 轨值 + 短房间模拟）。
- **混音**：大空间混响（`reverb: 0.3–0.45`）、附点八分延迟（`master.delay_beats: 0.75`）、`target_lufs: -13.5`。

## 3. Lo-fi Hip-hop / Chillhop / 爵士嘻哈
- **BPM**：70–85。
- **音色**：`drumkit.lofi` 配 `engine: "synth"`（自动黑胶暖声低通+饱和链路），`ep.rhodes`（`chorus: 0.3`、`strum: 0.02`、挂九和弦 `maj9`/`m9`/`7b9`），`guitar.jazz` 用 `rootless` 或 `shell` 省略根音排列，`bass.finger` 加半音趋近音，`sax.alto` 或 `flute` 或 `vibraphone` 主奏旋律。
- **混音**：`master.vinyl_noise: 0.3`、`tape_saturation: 0.22`、`target_lufs: -15.5`，轨道 `swing: 0.25–0.4`、`humanize: 0.08–0.12`（让节奏慵懒地躺后一点）。
- **参考曲谱**：内置模板 `templates/lofi_cafe.json`。

## 4. 爵士 / Smooth Jazz / Bossa Nova
- **BPM**：Bossa Nova 115–135，Swing Jazz 140–180。
- **音色**：`drumkit.brush`（刷子鼓组！Bossa/Swing 绝配）或 `drumkit.jazz`（Ride 叮叮镲用 `ride` 写 Swing 律动 `"ride": "X..xX..x"` 配合 `swing: 0.6`），钢琴 `piano.grand` 用 `rootless`/`shell` 和弦，贝斯 `bass.acoustic` 写 Walking Bass（每拍一个音，1-3-5-经过音顺着和弦音走），主奏 `sax.tenor` / `sax.alto` / `vibraphone` / `trumpet`。

## 5. City Pop / 日系放克 / Funk
- **BPM**：105–120。
- **音色**：切分节奏放克吉他 `guitar.funk`（用大量 16 分 `+` ghost 音符与 `x` 短促切音写哇音断奏），贝斯 `bass.slap`（Slap 击勾贝斯），铜管断奏 `brass.stab`（短促 0.2 拍和弦插入反拍），鼓 `drumkit.room`（干净带房间感，四踩或切分底鼓 + 清晰 Snare），电钢琴 `ep.wurlitzer` 或 `clavinet`。

## 6. 史诗管弦 / 电影配乐 / 游戏战斗曲（Cinematic / Orchestral）
- **BPM**：80–95（抒情史诗）或 120–150（战斗）。
- **音色**：`strings.ensemble`（断奏节奏用短 `dur` 写固定音型 ostinato，如每 0.25 拍一弓同音反复）、`strings.slow`（长弓旋律铺底）、`cello`/`violin`（独奏主题）、`brass.section`（号角齐鸣主题）、`trombone`/`horn`（低音铜管持续低音）、`choir`（`pad.choir` 史诗人声垫）、`taiko` 或 `drumkit.cinematic`（太鼓战鼓：`kick` + `taiko` 叠加写切分重击）、`timpani`（定音鼓旋律通道写根音鼓点）、打击重音 `orchestra.hit`。
- **技巧**：弦乐 Ostinato 用同一和弦音在固定节奏型中高低交替；低音贝斯持续音（Drone）叠上方和声转换；高潮前用一拍全体静默（Grand Pause）再进定音鼓与全铜管齐奏。

## 7. 新古典钢琴 / 纯钢琴独奏 / 唯美轻音乐
- **BPM**：60–85。
- **音色**：只用 `piano.grand` 拆成左右手两轨（左伴奏右旋律）+ 可选 `cello` / `strings.slow` / `celesta` 点缀，不要加鼓（或极轻踩镲）。
- **和声**：`Imaj9 - vi9 - IVmaj9 - Vadd9`（如 Ab 大调 `Abmaj9 - Fm9 - Dbmaj9 - Ebadd9`）、`i - VI - III - VII` 大调化（如 `Am - Fmaj7 - Cmaj7 - G`）。
- **技巧**：左手 `arp` 分解和弦或开放十度低音，右手旋律在八度之间歌唱；加 `sustain` 踏板每半小节换一次；`humanize: 0.06–0.09`；`master.reverb_size: 0.86` 模拟音乐厅空间，`target_lufs: -14.5`。
- **参考曲谱**：内置模板 `templates/starlit_piano.json`。

## 8. EDM / House / Future Bass / 电音
- **BPM**：House 122–126，Future Bass 140–160（half-time 鼓感），Trance 132–138。
- **音色**：底鼓 `kick` 四踩 `X...X...X...X...`（808/909 鼓组可选），军鼓拍手 `snare` + `clap` 同叠在 2、4 拍，反拍开镲 `open_hat` 在每拍的 `0.5` 位置（`"..o...o...o...o."`）。和弦铺底 `synth.supersaw` 或 `pad.warm` 开 `sidechain: 0.75` 强泵感，Bass 用 `bass.reese`（Dubstep）或 `bass.synth`，高音琶音 `synth.arp_pluck`（`delay: 0.4`），Drop 主旋律 `synth.supersaw`（octave 4–5）。
- **技巧**：Build-up 小节里军鼓从四分到八分再到十六分加密 + 高通滤波渐开（把 Pad `eq` 的 `low_cut` 分段从 100 升到 600 再 Drop 时降回 0）。

## 9. 后摇 / 氛围 / Post-rock / Ambient
- **BPM**：60–90。
- **音色**：清音电吉他 `guitar.80s_clean` 或 `guitar.clean` 开高 `delay`（0.35–0.5）和 `reverb`（0.4）弹分解和弦，情感爆发后叠 `guitar.overdrive` 双轨长延音开放和弦，贝斯 `bass.fretless` 长音滑音，铺底 `pad.glass` / `fx.atmosphere` / `strings.slow`。
- **技巧**：用 8–16 小节慢慢堆叠声部层数（Layering）制造浪潮式起伏（Crescendo），鼓组用 Ride 或 Crash 滚镲铺底，音符密度比音色更重要——少弹、长延音。

## 10. 8-bit / Chiptune / 复古游戏音乐
- **BPM**：130–170。
- **音色**：主音 `synth.retro_pulse`（方波 12.5% 占空比，可加 `"duty": 0.25` 换音色），副旋律 `synth.chip_triangle` 或方波高八度，贝斯用 `chiptune_tri` 或三角波低音（音色预设 `synth.chip_triangle` 把音区放低即可），鼓用 `drumkit.tr808` 或合成器噪声鼓 `hat`/`snare`（`engine: "synth"`）。
- **技巧**：快速装饰音用 16 分/32 分上下邻音（arpeggio chord 快速循环模拟 NES 硬件和弦——在没有多声部硬件限制的合成器里也可直接用和弦短音模拟）。

## 11. 国风 / 东方五声纯音乐
- **音阶**：五声音阶（`key` 可用 `"D major_pentatonic"` 或 `"A minor"` 内的五声音 D E F# A B）。
- **音色**：古筝音色用 `koto`（或 `guitar.steel` 模拟筝的钢弦泛音）写刮奏（同方向极快音符串 `strum`）和分解和弦，笛子用 `flute`（长音加 `vibrato: 0.4`）、尺八/箫的空灵感用 `shakuhachi`（大混响 + 长延迟），底色铺 `strings.slow` 或 `pad.warm`，点缀 `kalimba`（卡林巴）和 `music_box`，鼓用 `taiko` 太鼓（稀疏低频重击）与 `woodblock`（木鱼/梆子点节奏）。
- **技巧**：大量运用五声音阶内的级进与四度跳进，多用休止留白（「此时无声胜有声」），空间混响 `reverb_size: 0.85`。

## 12. Bossa Nova / 拉丁器乐
- **BPM**：110–130。
- **鼓组**：`drumkit.room`，Bossa 底鼓标准切分：`"kick": "x..x..x...x.x..."`（第 1 拍和第 2 拍后半拍、第 3 拍后半拍的经典波萨节奏）+ `rimshot` 交叉棍节奏 `"rimshot": "x..x..x..x..x..."`（Clave 变体）+ 八分 `closed_hat`。
- **音色**：尼龙吉他 `guitar.nylon` 弹 Bossa 和弦节奏（根音在五弦/六弦交替，上方弹七九和弦）+ `flute` 或 `vibraphone` 或 `sax.tenor` 演奏带附点切分的拉丁旋律，贝斯 `bass.fretless` 弹根音与五音交替。
