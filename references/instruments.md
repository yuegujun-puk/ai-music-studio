# 乐器、音色、鼓组与音箱参考表

共 **97** 种乐器预设、**54** 种打击乐器名、**11** 套鼓组、**13** 种音箱模型。也可运行 `python3 scripts/music_studio.py instruments --all` 查看。

## 引擎选择规则

- `engine: "auto"`（默认）：原声钢琴、木/电吉他、贝斯、弦乐、铜管、木管、风琴、八音盒等使用 **FluidSynth + SoundFont 真实采样音源**；合成器 Lead、Pad、808/部分音效以及标记为 `engine: "synth"` 的预设自动使用 **内置物理建模/模拟合成引擎**。
- `engine: "sf2"`：强制用 SoundFont 采样音源（适合追求真实采样的钢琴、弦乐、铜管、原声鼓）。显式传 `amp` 时仍会叠加音箱模拟。
- `engine: "synth"`：强制用内置合成器（适合带推弦/滑音的吉他 Solo、Supersaw、Reese、8-bit、Lo-fi 合成鼓组）。无 SoundFont 的环境下所有轨道自动回退到 `synth`，不会失败。

### 钢琴与键盘（`piano`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `piano.grand` | 0 | SoundFont | `piano` | 原声大钢琴 / Concert Grand Piano |
| `piano.bright` | 1 | SoundFont | `piano` | 亮音钢琴 / Bright Piano |
| `piano.honkytonk` | 3 | SoundFont | `piano` | 酒馆跑调钢琴 / Honky-tonk Piano |
| `ep.rhodes` | 4 | SoundFont | `epiano` | 罗德电钢琴（温暖电钢）/ Rhodes EP |
| `ep.wurlitzer` | 5 | SoundFont | `epiano` | Wurlitzer 电钢琴（复古颤音）/ Wurli EP |
| `ep.bell` | 5 | SoundFont | `ep_bell` | 晶莹铃音电钢琴 / Bell EP |
| `harpsichord` | 6 | SoundFont | `pluck` | 羽管键琴 / Harpsichord |
| `clavinet` | 7 | SoundFont | `pluck` | 击弦古钢琴（放克利器）/ Clavinet |

### 打击旋律乐器（八音盒/马林巴等）（`mallet`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `music_box` | 10 | SoundFont | `bell` | 八音盒 / Music Box |
| `celesta` | 8 | SoundFont | `bell` | 钢片琴 / Celesta |
| `glockenspiel` | 9 | SoundFont | `bell` | 钟琴 / Glockenspiel |
| `vibraphone` | 11 | SoundFont | `bell` | 颤音琴 / Vibraphone |
| `marimba` | 12 | SoundFont | `mallet` | 马林巴琴 / Marimba |
| `xylophone` | 13 | SoundFont | `mallet` | 木琴 / Xylophone |

### 吉他家族（重点）（`guitar`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `guitar.nylon` | 24 | SoundFont | `guitar_nylon` | 尼龙弦古典吉他 / Nylon Guitar |
| `guitar.steel` | 25 | SoundFont | `guitar_steel` | 钢弦民谣木吉他 / Steel Acoustic Guitar |
| `guitar.jazz` | 26 | SoundFont | `guitar_jazz` | 爵士空心电吉他（圆润厚声）/ Jazz Hollowbody |
| `guitar.clean` | 27 | SoundFont | `guitar_clean` | 清音电吉他 / Clean Electric Guitar |
| `guitar.80s_clean` | 27 | SoundFont | `guitar_clean` | 80年代合唱清音吉他 / 80s Chorus Clean |
| `guitar.muted` | 28 | SoundFont | `guitar_muted` | 闷音电吉他 / Palm-muted Clean Guitar |
| `guitar.funk` | 28 | SoundFont | `guitar_funk` | 放克哇音电吉他 / Funk Wah Guitar |
| `guitar.crunch` | 29 | SoundFont | `guitar_drive` | Crunch 轻过载吉他 / Crunch Guitar |
| `guitar.overdrive` | 29 | SoundFont | `guitar_drive` | 过载电吉他 / Overdrive Guitar |
| `guitar.distortion` | 30 | SoundFont | `guitar_drive` | 失真节奏电吉他 / Distorted Rhythm Guitar |
| `guitar.metal` | 30 | SoundFont | `guitar_drive` | 金属高增益吉他（双踩伴侣）/ Metal High-Gain |
| `guitar.djent` | 30 | SoundFont | `guitar_drive` | Djent 紧致高增益吉他 / Tight Djent |
| `guitar.lead` | 29 | SoundFont | `guitar_lead` | 电吉他 Solo 主音（饱满延音）/ Guitar Lead |
| `guitar.neoclassical` | 30 | SoundFont | `guitar_lead` | 新古典速弹吉他 / Neoclassical Shred |
| `guitar.harmonics` | 31 | SoundFont | `bell` | 人工泛音吉他 / Guitar Harmonics |
| `guitar.ebow` | 95 | SoundFont | `pad_sweep` | E-Bow 无限延音氛围吉他 / Ebow Pad Guitar |

### 贝斯家族（`bass`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `bass.finger` | 33 | SoundFont | `bass_finger` | 指弹电贝斯 / Finger Electric Bass |
| `bass.pick` | 34 | SoundFont | `bass_pick` | 拨片电贝斯（更有攻击性）/ Pick Bass |
| `bass.fretless` | 35 | SoundFont | `bass_finger` | 无品贝斯 / Fretless Bass |
| `bass.slap` | 36 | SoundFont | `bass_slap` | Slap 击勾贝斯 / Slap Bass |
| `bass.synth` | 38 | SoundFont | `bass_synth` | 模拟合成器贝斯 / Analog Synth Bass |
| `bass.reese` | 39 | SoundFont | `bass_reese` | Reese 重低音（鼓打贝斯/ Dubstep）/ Reese Bass |
| `bass.808` | 38 | 内置合成 | `bass_808` | 808 下潜超低贝斯 / 808 Sub Bass |
| `bass.acoustic` | 32 | SoundFont | `bass_finger` | 原声 upright 木贝斯 / Acoustic Upright Bass |

### 弦乐与竖琴（`strings`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `strings.ensemble` | 48 | SoundFont | `strings` | 弦乐群合奏 / Strings Ensemble |
| `strings.slow` | 49 | SoundFont | `strings_slow` | 慢起音柔弦乐 / Slow Strings |
| `strings.pizzicato` | 45 | SoundFont | `pluck` | 弦乐拨奏 / Pizzicato Strings |
| `strings.tremolo` | 44 | SoundFont | `strings` | 弦乐震音 / Tremolo Strings |
| `violin` | 40 | SoundFont | `strings_solo` | 小提琴独奏 / Solo Violin |
| `viola` | 41 | SoundFont | `strings_solo` | 中提琴 / Viola |
| `cello` | 42 | SoundFont | `strings_solo` | 大提琴 / Cello |
| `contrabass` | 43 | SoundFont | `strings_solo` | 低音提琴 / Contrabass |
| `harp` | 46 | SoundFont | `guitar_nylon` | 竖琴 / Concert Harp |

### 管弦重击（`orchestra`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `orchestra.hit` | 55 | SoundFont | `brass` | 管弦重击 / Orchestra Hit |

### 铜管与萨克斯（`brass`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `trumpet` | 56 | SoundFont | `brass_solo` | 小号 / Trumpet |
| `trombone` | 57 | SoundFont | `brass_solo` | 长号 / Trombone |
| `tuba` | 58 | SoundFont | `brass_solo` | 大号 / Tuba |
| `horn` | 60 | SoundFont | `brass` | 圆号 / French Horn |
| `brass.section` | 61 | SoundFont | `brass` | 铜管合奏 / Brass Section |
| `brass.stab` | 62 | SoundFont | `brass` | 铜管断奏（放克/嘻哈）/ Brass Stab |
| `sax.alto` | 65 | SoundFont | `reed` | 中音萨克斯 / Alto Sax |
| `sax.tenor` | 66 | SoundFont | `reed` | 次中音萨克斯 / Tenor Sax |

### 木管与吹管（`woodwind`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `flute` | 73 | SoundFont | `flute` | 长笛 / Flute |
| `piccolo` | 72 | SoundFont | `flute` | 短笛 / Piccolo |
| `clarinet` | 71 | SoundFont | `reed` | 单簧管 / Clarinet |
| `oboe` | 68 | SoundFont | `reed` | 双簧管 / Oboe |
| `bassoon` | 70 | SoundFont | `reed` | 巴松管 / Bassoon |
| `pan_flute` | 75 | SoundFont | `flute` | 排箫 / Pan Flute |
| `shakuhachi` | 77 | SoundFont | `flute` | 尺八（空灵气声）/ Shakuhachi |
| `ocarina` | 79 | SoundFont | `flute` | 陶笛 / Ocarina (GM79) |
| `whistle` | 78 | SoundFont | `flute` | 哨笛 / Whistle |

### 风琴与手风琴口琴（`organ`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `organ.drawbar` | 16 | SoundFont | `organ` | 拉杆管风琴 / Drawbar Organ |
| `organ.percussive` | 17 | SoundFont | `organ` | 打击感管风琴 / Percussive Organ |
| `organ.rock` | 18 | SoundFont | `organ` | 摇滚管风琴 / Rock Organ |
| `organ.pipe` | 19 | SoundFont | `organ` | 教堂管风琴 / Pipe Organ |
| `accordion` | 21 | SoundFont | `organ` | 手风琴 / Accordion |
| `harmonica` | 22 | SoundFont | `reed` | 口琴 / Harmonica |

### 民族音色（`ethnic`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `sitar` | 104 | SoundFont | `pluck` | 西塔琴 / Sitar |
| `banjo` | 105 | SoundFont | `pluck` | 班卓琴 / Banjo |
| `shamisen` | 106 | SoundFont | `guitar_steel` | 三味线 / Shamisen |
| `koto` | 107 | SoundFont | `guitar_steel` | 古筝 / Koto |
| `kalimba` | 108 | SoundFont | `mallet` | 卡林巴拇指琴 / Kalimba |
| `steel_drums` | 114 | SoundFont | `mallet` | 钢鼓 / Steel Drums |

### 合成器 Lead 与琶音（`synth`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `synth.square_lead` | 80 | 内置合成 | `synth_square` | 方波合成主音（复古游戏/摇滚）/ Square Lead |
| `synth.saw_lead` | 81 | 内置合成 | `synth_saw` | 锯齿波主音（热血摇滚/电子）/ Saw Lead |
| `synth.supersaw` | 81 | 内置合成 | `supersaw` | Supersaw 超级锯齿（EDM/日式燃曲）/ Supersaw Lead |
| `synth.chiff` | 83 | 内置合成 | `synth_chiff` | 气声合成主音 / Chiff Lead |
| `synth.bass_lead` | 87 | 内置合成 | `synth_square` | 粗粝低音主音 / Bass Lead |
| `synth.arp_pluck` | 98 | 内置合成 | `synth_pluck` | 晶莹分解琶音 Pluck / Crystal Arp Pluck |
| `synth.retro_pulse` | 80 | 内置合成 | `chiptune_pulse` | 8-bit 脉冲波主音 / 8-bit Pulse Lead |
| `synth.chip_triangle` | 80 | 内置合成 | `chiptune_tri` | 8-bit 三角波主音 / 8-bit Triangle |

### 合成铺底 Pad（`pad`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `pad.warm` | 89 | 内置合成 | `pad_warm` | 温暖合成铺底 Pad / Warm Analog Pad |
| `pad.polysynth` | 90 | 内置合成 | `supersaw_soft` | 复音合成铺底 / Polysynth Pad |
| `pad.choir` | 91 | 内置合成 | `choir_pad` | 空灵人声合唱 Pad / Choir Ahh Pad |
| `pad.new_age` | 88 | 内置合成 | `bell_pad` | 新时代水晶 Pad / New Age Pad |
| `pad.glass` | 89 | 内置合成 | `glass_pad` | 玻璃质感氛围 Pad / Glass Pad |
| `pad.dark` | 93 | 内置合成 | `pad_dark` | 暗黑金属氛围 Pad / Dark Metallic Pad |
| `pad.sweep` | 95 | 内置合成 | `pad_sweep` | 滤波扫频 Pad / Sweeping Pad |

### 氛围效果音源（`fx`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `fx.crystal` | 98 | SoundFont | `bell` | 水晶铃音 FX / Crystal FX |
| `fx.atmosphere` | 99 | SoundFont | `pad_dark` | 大气氛围音效 / Atmosphere FX |
| `fx.soundtrack` | 97 | SoundFont | `pad_sweep` | 电影配乐张力铺底 / Soundtrack FX |

### 定音鼓与太鼓（旋律音高演奏）（`percussion`）

| 预设名（`instrument` 字段） | GM 音色号 | `auto` 引擎倾向 | 内置合成模型 | 说明 |
|---|---:|---|---|---|
| `timpani` | 47 | SoundFont | `drum_timpani` | 定音鼓 / Timpani |
| `taiko` | 116 | 内置合成 | `drum_taiko` | 太鼓 / Taiko Drum |

## 常用别名（aliases）

可以直接使用友好别名，编译器会自动映射到上面的标准预设：

`acoustic_grand_piano`→`piano.grand`、`acoustic_guitar`→`guitar.steel`、`alto_sax`→`sax.alto`、`arp`→`synth.arp_pluck`、`bass`→`bass.finger`、`bell`→`music_box`、`brass`→`brass.section`、`bright_piano`→`piano.bright`、`celesta`→`celesta`、`cello`→`cello`、`chiptune`→`synth.retro_pulse`、`choir`→`pad.choir`、`classical_guitar`→`guitar.nylon`、`clean_guitar`→`guitar.clean`、`distorted_guitar`→`guitar.distortion`、`distortion_guitar`→`guitar.distortion`、`electric_bass`→`bass.finger`、`electric_guitar_clean`→`guitar.clean`、`electric_piano`→`ep.rhodes`、`ep`→`ep.rhodes`、`finger_bass`→`bass.finger`、`flute`→`flute`、`funk_guitar`→`guitar.funk`、`grand_piano`→`piano.grand`、`guitar_distortion`→`guitar.distortion`、`guitar_solo`→`guitar.lead`、`harmonica`→`harmonica`、`harp`→`harp`、`horn`→`horn`、`jazz_guitar`→`guitar.jazz`、`koto`→`koto`、`lead`→`synth.saw_lead`、`lead_guitar`→`guitar.lead`、`marimba`→`marimba`、`metal_guitar`→`guitar.metal`、`music_box`→`music_box`、`muted_guitar`→`guitar.muted`、`nylon_guitar`→`guitar.nylon`、`organ`→`organ.drawbar`、`overdrive_guitar`→`guitar.overdrive`、`pad`→`pad.warm`、`piano`→`piano.grand`、`pick_bass`→`bass.pick`、`pipe_organ`→`organ.pipe`、`pizzicato`→`strings.pizzicato`、`pluck`→`synth.arp_pluck`、`rhodes`→`ep.rhodes`、`saw_lead`→`synth.saw_lead`、`sax`→`sax.alto`、`slap_bass`→`bass.slap`、`slow_strings`→`strings.slow`、`square_lead`→`synth.square_lead`、`steel_guitar`→`guitar.steel`、`string_ensemble`→`strings.ensemble`、`strings`→`strings.ensemble`、`sub_bass`→`bass.808`、`supersaw`→`synth.supersaw`、`synth_bass`→`bass.synth`、`synth_pad`→`pad.warm`、`taiko`→`taiko`、`tenor_sax`→`sax.tenor`、`trombone`→`trombone`、`trumpet`→`trumpet`、`vibraphone`→`vibraphone`、`violin`→`violin`、`warm_pad`→`pad.warm`、`wurlitzer`→`ep.wurlitzer`

## 打击乐器名（鼓 pattern 字典的键，或 `drum` 字段）

| 鼓件键名 | GM 音高（10 通道） | 中文说明 |
|---|---:|---|
| `kick` | 36 | 底鼓 |
| `kick_2` | 35 | 低音鼓/第二底鼓 |
| `snare` | 38 | 军鼓 |
| `snare_side` | 40 | 边击军鼓 |
| `clap` | 39 | 拍手 |
| `rimshot` | 37 | 鼓边敲击 Rimshot |
| `rim` | 37 | 鼓边 |
| `closed_hat` | 42 | 闭镲 Closed Hi-Hat |
| `hat` | 42 | 闭镲 |
| `open_hat` | 46 | 开镲 Open Hi-Hat |
| `pedal_hat` | 44 | 踩镲踏板 |
| `low_tom` | 41 | 落地嗵鼓 Low Tom |
| `tom_low_2` | 43 | 低嗵鼓 |
| `mid_tom` | 45 | 中嗵鼓 Mid Tom |
| `high_tom` | 48 | 高嗵鼓 High Tom |
| `tom_high_2` | 50 | 高嗵鼓2 |
| `crash` | 49 | 强音镲 Crash |
| `crash_2` | 57 | 强音镲2 |
| `ride` | 51 | 叮叮镲 Ride |
| `ride_bell` | 53 | 叮叮镲帽 Ride Bell |
| `china` | 52 | 中国镲 China Cymbal |
| `splash` | 55 | 水镲 Splash |
| `cowbell` | 56 | 牛铃 Cowbell |
| `vibra_slap` | 58 | 响板震音 |
| `woodblock` | 76 | 木鱼/木块 |
| `tambourine` | 54 | 铃鼓 Tambourine |
| `shaker` | 70 | 沙锤 Shaker |
| `maracas` | 70 | 沙锤 |
| `guiro` | 74 | 刮瓜 Guiro |
| `whistle_short` | 71 | 短哨 |
| `claves` | 75 | 响棒 Claves |
| `agogo_high` | 67 | 高音阿哥哥 |
| `agogo_low` | 68 | 低音阿哥哥 |
| `conga_high_open` | 63 | 高音康加（开音） |
| `conga_high_mute` | 62 | 高音康加（闷音） |
| `conga_low` | 64 | 低音康加 |
| `bongo_high` | 60 | 高音邦戈 |
| `bongo_low` | 61 | 低音邦戈 |
| `timbale_high` | 65 | 高音天巴鼓 |
| `timbale_low` | 66 | 低音天巴鼓 |
| `taiko` | 116 | 太鼓 |
| `timpani` | 47 | 定音鼓 |
| `castanets` | 85 | 响板 |
| `triangle` | 81 | 三角铁 |
| `808_kick` | 36 | 808 底鼓 |
| `808_snare` | 38 | 808 军鼓 |
| `808_clap` | 39 | 808 拍手 |
| `808_hat` | 42 | 808 闭镲 |
| `808_open_hat` | 46 | 808 开镲 |
| `808_tom_low` | 41 | 808 低嗵 |
| `909_kick` | 36 | 909 底鼓 |
| `909_snare` | 38 | 909 军鼓 |
| `909_hat` | 42 | 909 闭镲 |
| `909_open_hat` | 46 | 909 开镲 |

常用短别名：`k`/`bd`=kick, `s`/`sd`=snare, `ch`/`hat`/`hh`=closed_hat, `oh`=open_hat, `cp`=clap, `rs`=rimshot, `lt`/`mt`/`ht`=low/mid/high_tom, `cc`=crash, `rc`/`ride`=ride, `cb`=cowbell, `sh`=shaker。

## 鼓组 Kits（`kit` 字段，或 `instrument: "drumkit.xxx"`）

鼓轨推荐使用 `{"name": "Drums", "kit": "drumkit.power", "drums": [...]}` 写法，或 `Project.drums(name, kit=...)`。也支持短别名 `standard`/`rock`/`room`/`jazz`/`brush`/`808`/`909`/`lofi`/`cinematic`/`orchestral`。

| Kit 键名 | GM Bank/Program | 合成鼓组风格 | 说明 |
|---|---|---|---|
| `drumkit.standard` | bank 128, prog 0 | `acoustic` | 标准原声鼓组（摇滚/流行） |
| `drumkit.room` | bank 128, prog 8 | `room` | 房间原声鼓组（自然鼓房感） |
| `drumkit.power` | bank 128, prog 16 | `power` | 强力摇滚鼓组（大腔体大空间） |
| `drumkit.electronic` | bank 128, prog 24 | `electronic` | 电子鼓组（合成打击乐） |
| `drumkit.tr808` | bank 128, prog 25 | `808` | TR-808 经典鼓机 |
| `drumkit.tr909` | bank 128, prog 24 | `909` | TR-909 风格鼓机（EDM/Techno/House） |
| `drumkit.jazz` | bank 128, prog 32 | `jazz` | 爵士鼓组（轻盈 Ride 泛音） |
| `drumkit.brush` | bank 128, prog 40 | `brush` | 爵士刷子鼓组 / Brush Kit |
| `drumkit.orchestral` | bank 128, prog 48 | `cinematic` | 管弦打击乐鼓组 / Orchestral Percussion |
| `drumkit.lofi` | bank 128, prog 8 | `lofi` | Lo-fi 黑胶颗粒脏鼓（默认自带 lo-fi 滤波） |
| `drumkit.cinematic` | bank 128, prog 16 | `cinematic` | 史诗电影打击鼓组（超重低频与厅堂） |

## 音箱模拟（`amp` 字段）

| amp 值 | 适用场景 | 说明 |
|---|---|---|
| `clean` | 清音电吉他 / 单线圈明亮音色（含 2x12 箱体 IR） | drive=1.4, cab=2x12 |
| `jazz_clean` | 爵士空心电吉他温暖圆润音色 | drive=1.2, cab=1x12_jazz |
| `bass_clean` | 电贝斯干净下潜（1x15 贝斯箱体，保留低频冲击） | drive=1.3, cab=1x15_bass |
| `crunch` | 布鲁斯/硬摇滚轻过载 Crunch（4x12） | drive=5.0, cab=4x12 |
| `overdrive` | 经典过载 Overdrive（大和弦、摇滚主音） | drive=10.0, cab=4x12 |
| `high_gain` | 高增益失真（重型节奏吉他） | drive=22.0, cab=4x12 |
| `metal` | 现代金属高增益（紧实低频、强中频穿透） | drive=34.0, cab=4x12_tight |
| `djent` | Djent 超紧致高增益（高弦低切，低频收得很干净） | drive=40.0, cab=4x12_tight |
| `lead_drive` | Solo 主音过载（高延音、中频突出，配 delay 极佳） | drive=24.0, cab=4x12 |
| `fuzz` | Fuzz 法兹（毛刺感强、迷幻/石人摇滚） | drive=60.0, cab=4x12 |

> 重要：当电吉他轨使用 `engine: "sf2"`（例如 GM 29/30 自带过载/失真采样的预设）时，预设默认的 `amp` **不会重复叠加**（避免双重失真变泥浆），只保留 EQ 与混响；只有你显式写出 `"amp": "..."` 才会叠加音箱链。使用内置合成吉他（`engine: "synth"`）时，预设的默认 `amp` 会自动生效。
