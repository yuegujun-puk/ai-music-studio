"""Instrument presets, GM soundfont mappings, synthesized models, drum kits and amp models."""


def _inst(program, synth, desc, category, gain_db=0.0, reverb=0.2, chorus=0.0, delay=0.0,
          amp=None, eq=None, engine="auto", **extra):
    d = {
        "program": program, "bank": 0, "synth": synth, "desc": desc, "category": category,
        "defaults": {
            "gain_db": gain_db, "reverb": reverb, "chorus": chorus, "delay": delay,
            "amp": amp, "eq": eq or {}, "pan": 0.0,
        },
        "engine": engine,
    }
    d.update(extra)
    return d


INSTRUMENTS = {
    # --- Pianos & mallets ---
    "piano.grand": _inst(0, "piano", "原声大钢琴 / Concert Grand Piano", "piano", gain_db=-1.5, reverb=0.22),
    "piano.bright": _inst(1, "piano", "亮音钢琴 / Bright Piano", "piano", gain_db=-1.5, reverb=0.2),
    "piano.honkytonk": _inst(3, "piano", "酒馆跑调钢琴 / Honky-tonk Piano", "piano", gain_db=-1.5, reverb=0.15, chorus=0.25),
    "ep.rhodes": _inst(4, "epiano", "罗德电钢琴（温暖电钢）/ Rhodes EP", "piano", gain_db=-1.0, reverb=0.24, chorus=0.28),
    "ep.wurlitzer": _inst(5, "epiano", "Wurlitzer 电钢琴（复古颤音）/ Wurli EP", "piano", gain_db=-1.0, reverb=0.2, chorus=0.3),
    "ep.bell": _inst(5, "ep_bell", "晶莹铃音电钢琴 / Bell EP", "piano", gain_db=-1.5, reverb=0.3, chorus=0.35, delay=0.12),
    "harpsichord": _inst(6, "pluck", "羽管键琴 / Harpsichord", "piano", gain_db=-1.5, reverb=0.2),
    "clavinet": _inst(7, "pluck", "击弦古钢琴（放克利器）/ Clavinet", "piano", gain_db=-1.0, reverb=0.12, eq={"mid": 3.0}),
    "music_box": _inst(10, "bell", "八音盒 / Music Box", "mallet", gain_db=-1.0, reverb=0.35, delay=0.15),
    "celesta": _inst(8, "bell", "钢片琴 / Celesta", "mallet", gain_db=-1.0, reverb=0.3),
    "glockenspiel": _inst(9, "bell", "钟琴 / Glockenspiel", "mallet", gain_db=-2.5, reverb=0.3),
    "vibraphone": _inst(11, "bell", "颤音琴 / Vibraphone", "mallet", gain_db=-1.5, reverb=0.3, chorus=0.2),
    "marimba": _inst(12, "mallet", "马林巴琴 / Marimba", "mallet", gain_db=-1.5, reverb=0.18),
    "xylophone": _inst(13, "mallet", "木琴 / Xylophone", "mallet", gain_db=-2.0, reverb=0.15),

    # --- Guitars ---
    "guitar.nylon": _inst(24, "guitar_nylon", "尼龙弦古典吉他 / Nylon Guitar", "guitar", gain_db=0.0, reverb=0.2, eq={"low_cut": 80}),
    "guitar.steel": _inst(25, "guitar_steel", "钢弦民谣木吉他 / Steel Acoustic Guitar", "guitar", gain_db=0.0, reverb=0.2, eq={"low_cut": 80, "high": 2.0}),
    "guitar.jazz": _inst(26, "guitar_jazz", "爵士空心电吉他（圆润厚声）/ Jazz Hollowbody", "guitar", gain_db=0.0, reverb=0.2, amp="jazz_clean", eq={"high": -2.0, "low_cut": 70}),
    "guitar.clean": _inst(27, "guitar_clean", "清音电吉他 / Clean Electric Guitar", "guitar", gain_db=-0.5, reverb=0.22, chorus=0.15, amp="clean", eq={"low_cut": 80, "mid": 1.0}),
    "guitar.80s_clean": _inst(27, "guitar_clean", "80年代合唱清音吉他 / 80s Chorus Clean", "guitar", gain_db=-0.5, reverb=0.3, chorus=0.55, delay=0.18, amp="clean", eq={"high": 2.5, "low_cut": 90}),
    "guitar.muted": _inst(28, "guitar_muted", "闷音电吉他 / Palm-muted Clean Guitar", "guitar", gain_db=-0.5, reverb=0.15, amp="clean", eq={"high": -2.0}),
    "guitar.funk": _inst(28, "guitar_funk", "放克哇音电吉他 / Funk Wah Guitar", "guitar", gain_db=-0.5, reverb=0.12, chorus=0.12, amp="crunch", eq={"mid": 2.0, "low_cut": 110}),
    "guitar.crunch": _inst(29, "guitar_drive", "Crunch 轻过载吉他 / Crunch Guitar", "guitar", gain_db=-3.0, reverb=0.16, amp="crunch", eq={"low_cut": 100, "mid": 2.0, "presence": 1.5}),
    "guitar.overdrive": _inst(29, "guitar_drive", "过载电吉他 / Overdrive Guitar", "guitar", gain_db=-5.5, reverb=0.18, amp="overdrive", eq={"low_cut": 100, "mid": 2.5, "presence": 2.0}),
    "guitar.distortion": _inst(30, "guitar_drive", "失真节奏电吉他 / Distorted Rhythm Guitar", "guitar", gain_db=-6.5, reverb=0.12, amp="high_gain", eq={"low_cut": 120, "high": -1.5}),
    "guitar.metal": _inst(30, "guitar_drive", "金属高增益吉他（双踩伴侣）/ Metal High-Gain", "guitar", gain_db=-6.5, reverb=0.1, amp="metal", eq={"low_cut": 140, "bass": -2.0, "high": 1.0, "presence": 1.5}),
    "guitar.djent": _inst(30, "guitar_drive", "Djent 紧致高增益吉他 / Tight Djent", "guitar", gain_db=-4.5, reverb=0.08, amp="djent", eq={"low_cut": 150, "bass": -3.0, "mid": -1.0}),
    "guitar.lead": _inst(29, "guitar_lead", "电吉他 Solo 主音（饱满延音）/ Guitar Lead", "guitar", gain_db=-2.5, reverb=0.3, delay=0.28, chorus=0.1, amp="lead_drive", eq={"low_cut": 120, "mid": 3.5, "high": 1.0}),
    "guitar.neoclassical": _inst(30, "guitar_lead", "新古典速弹吉他 / Neoclassical Shred", "guitar", gain_db=-4.0, reverb=0.26, delay=0.3, amp="metal", eq={"low_cut": 130, "mid": 2.0, "high": 2.0}),
    "guitar.harmonics": _inst(31, "bell", "人工泛音吉他 / Guitar Harmonics", "guitar", gain_db=-1.5, reverb=0.38, delay=0.2, amp="clean"),
    "guitar.ebow": _inst(95, "pad_sweep", "E-Bow 无限延音氛围吉他 / Ebow Pad Guitar", "guitar", gain_db=-3.0, reverb=0.5, delay=0.35, amp="overdrive"),

    # --- Basses ---
    "bass.finger": _inst(33, "bass_finger", "指弹电贝斯 / Finger Electric Bass", "bass", gain_db=0.0, reverb=0.05, amp="bass_clean", eq={"low_cut": 35, "bass": 2.0, "high": -2.0}),
    "bass.pick": _inst(34, "bass_pick", "拨片电贝斯（更有攻击性）/ Pick Bass", "bass", gain_db=0.0, reverb=0.05, amp="bass_clean", eq={"mid": 2.5, "high": 1.0}),
    "bass.fretless": _inst(35, "bass_finger", "无品贝斯 / Fretless Bass", "bass", gain_db=0.0, reverb=0.12),
    "bass.slap": _inst(36, "bass_slap", "Slap 击勾贝斯 / Slap Bass", "bass", gain_db=-0.5, reverb=0.08, eq={"mid": 3.0, "high": 2.0}),
    "bass.synth": _inst(38, "bass_synth", "模拟合成器贝斯 / Analog Synth Bass", "bass", gain_db=-0.5, reverb=0.05, synth_gain=0.9),
    "bass.reese": _inst(39, "bass_reese", "Reese 重低音（鼓打贝斯/ Dubstep）/ Reese Bass", "bass", gain_db=-1.5, reverb=0.05),
    "bass.808": _inst(38, "bass_808", "808 下潜超低贝斯 / 808 Sub Bass", "bass", gain_db=0.0, reverb=0.0, engine="synth"),
    "bass.acoustic": _inst(32, "bass_finger", "原声 upright 木贝斯 / Acoustic Upright Bass", "bass", gain_db=0.0, reverb=0.08, eq={"high": -3.0}),

    # --- Strings & orchestra ---
    "strings.ensemble": _inst(48, "strings", "弦乐群合奏 / Strings Ensemble", "strings", gain_db=-2.5, reverb=0.38, chorus=0.15, eq={"low_cut": 60}),
    "strings.slow": _inst(49, "strings_slow", "慢起音柔弦乐 / Slow Strings", "strings", gain_db=-2.5, reverb=0.45, eq={"low_cut": 60}),
    "strings.pizzicato": _inst(45, "pluck", "弦乐拨奏 / Pizzicato Strings", "strings", gain_db=-1.5, reverb=0.25),
    "strings.tremolo": _inst(44, "strings", "弦乐震音 / Tremolo Strings", "strings", gain_db=-3.0, reverb=0.35),
    "violin": _inst(40, "strings_solo", "小提琴独奏 / Solo Violin", "strings", gain_db=-2.0, reverb=0.35),
    "viola": _inst(41, "strings_solo", "中提琴 / Viola", "strings", gain_db=-2.0, reverb=0.32),
    "cello": _inst(42, "strings_solo", "大提琴 / Cello", "strings", gain_db=-1.5, reverb=0.3),
    "contrabass": _inst(43, "strings_solo", "低音提琴 / Contrabass", "strings", gain_db=-1.0, reverb=0.22),
    "harp": _inst(46, "guitar_nylon", "竖琴 / Concert Harp", "strings", gain_db=-1.0, reverb=0.35, chorus=0.08),
    "orchestra.hit": _inst(55, "brass", "管弦重击 / Orchestra Hit", "orchestra", gain_db=-3.5, reverb=0.3),

    # --- Brass & woodwinds ---
    "trumpet": _inst(56, "brass_solo", "小号 / Trumpet", "brass", gain_db=-2.5, reverb=0.28),
    "trombone": _inst(57, "brass_solo", "长号 / Trombone", "brass", gain_db=-2.5, reverb=0.25),
    "tuba": _inst(58, "brass_solo", "大号 / Tuba", "brass", gain_db=-2.0, reverb=0.22),
    "horn": _inst(60, "brass", "圆号 / French Horn", "brass", gain_db=-2.0, reverb=0.35),
    "brass.section": _inst(61, "brass", "铜管合奏 / Brass Section", "brass", gain_db=-3.0, reverb=0.3),
    "brass.stab": _inst(62, "brass", "铜管断奏（放克/嘻哈）/ Brass Stab", "brass", gain_db=-3.0, reverb=0.2),
    "sax.alto": _inst(65, "reed", "中音萨克斯 / Alto Sax", "brass", gain_db=-2.0, reverb=0.25, chorus=0.06),
    "sax.tenor": _inst(66, "reed", "次中音萨克斯 / Tenor Sax", "brass", gain_db=-2.0, reverb=0.25),
    "flute": _inst(73, "flute", "长笛 / Flute", "woodwind", gain_db=-1.5, reverb=0.3),
    "piccolo": _inst(72, "flute", "短笛 / Piccolo", "woodwind", gain_db=-3.0, reverb=0.3),
    "clarinet": _inst(71, "reed", "单簧管 / Clarinet", "woodwind", gain_db=-1.5, reverb=0.24),
    "oboe": _inst(68, "reed", "双簧管 / Oboe", "woodwind", gain_db=-1.5, reverb=0.25),
    "bassoon": _inst(70, "reed", "巴松管 / Bassoon", "woodwind", gain_db=-1.5, reverb=0.2),
    "pan_flute": _inst(75, "flute", "排箫 / Pan Flute", "woodwind", gain_db=-1.5, reverb=0.35, delay=0.15),
    "shakuhachi": _inst(77, "flute", "尺八（空灵气声）/ Shakuhachi", "woodwind", gain_db=-1.5, reverb=0.45, delay=0.25),
    "ocarina": _inst(80 - 0 + 0, "flute", "陶笛 / Ocarina (GM79)", "woodwind", gain_db=-1.5, reverb=0.35),
    "whistle": _inst(78, "flute", "哨笛 / Whistle", "woodwind", gain_db=-2.0, reverb=0.3),

    # --- Organs & ethnic ---
    "organ.drawbar": _inst(16, "organ", "拉杆管风琴 / Drawbar Organ", "organ", gain_db=-2.5, reverb=0.22, chorus=0.2),
    "organ.percussive": _inst(17, "organ", "打击感管风琴 / Percussive Organ", "organ", gain_db=-2.5, reverb=0.2, chorus=0.25),
    "organ.rock": _inst(18, "organ", "摇滚管风琴 / Rock Organ", "organ", gain_db=-3.0, reverb=0.22, chorus=0.3, amp="crunch"),
    "organ.pipe": _inst(19, "organ", "教堂管风琴 / Pipe Organ", "organ", gain_db=-2.5, reverb=0.5),
    "accordion": _inst(21, "organ", "手风琴 / Accordion", "organ", gain_db=-2.0, reverb=0.22, chorus=0.2),
    "harmonica": _inst(22, "reed", "口琴 / Harmonica", "organ", gain_db=-2.0, reverb=0.25),
    "sitar": _inst(104, "pluck", "西塔琴 / Sitar", "ethnic", gain_db=-1.5, reverb=0.28),
    "banjo": _inst(105, "pluck", "班卓琴 / Banjo", "ethnic", gain_db=-1.5, reverb=0.16),
    "shamisen": _inst(106, "guitar_steel", "三味线 / Shamisen", "ethnic", gain_db=-1.0, reverb=0.2),
    "koto": _inst(107, "guitar_steel", "古筝 / Koto", "ethnic", gain_db=-1.0, reverb=0.3, delay=0.15),
    "kalimba": _inst(108, "mallet", "卡林巴拇指琴 / Kalimba", "ethnic", gain_db=-1.0, reverb=0.32, delay=0.2),
    "steel_drums": _inst(114, "mallet", "钢鼓 / Steel Drums", "ethnic", gain_db=-1.5, reverb=0.28),

    # --- Synth leads, pads & FX ---
    "synth.square_lead": _inst(80, "synth_square", "方波合成主音（复古游戏/摇滚）/ Square Lead", "synth", gain_db=-2.5, reverb=0.2, chorus=0.15, delay=0.2, engine="synth"),
    "synth.saw_lead": _inst(81, "synth_saw", "锯齿波主音（热血摇滚/电子）/ Saw Lead", "synth", gain_db=-3.0, reverb=0.22, chorus=0.2, delay=0.2, engine="synth"),
    "synth.supersaw": _inst(81, "supersaw", "Supersaw 超级锯齿（EDM/日式燃曲）/ Supersaw Lead", "synth", gain_db=-3.5, reverb=0.25, chorus=0.2, delay=0.25, engine="synth"),
    "synth.chiff": _inst(83, "synth_chiff", "气声合成主音 / Chiff Lead", "synth", gain_db=-2.5, reverb=0.3, engine="synth"),
    "synth.bass_lead": _inst(87, "synth_square", "粗粝低音主音 / Bass Lead", "synth", gain_db=-2.5, reverb=0.12, engine="synth"),
    "synth.arp_pluck": _inst(98, "synth_pluck", "晶莹分解琶音 Pluck / Crystal Arp Pluck", "synth", gain_db=-2.0, reverb=0.3, chorus=0.15, delay=0.35, engine="synth"),
    "synth.retro_pulse": _inst(80, "chiptune_pulse", "8-bit 脉冲波主音 / 8-bit Pulse Lead", "synth", gain_db=-3.0, reverb=0.15, delay=0.2, engine="synth"),
    "synth.chip_triangle": _inst(80, "chiptune_tri", "8-bit 三角波主音 / 8-bit Triangle", "synth", gain_db=-2.0, reverb=0.1, engine="synth"),

    "pad.warm": _inst(89, "pad_warm", "温暖合成铺底 Pad / Warm Analog Pad", "pad", gain_db=-4.0, reverb=0.45, chorus=0.25, engine="synth"),
    "pad.polysynth": _inst(90, "supersaw_soft", "复音合成铺底 / Polysynth Pad", "pad", gain_db=-4.5, reverb=0.45, chorus=0.3, engine="synth"),
    "pad.choir": _inst(91, "choir_pad", "空灵人声合唱 Pad / Choir Ahh Pad", "pad", gain_db=-3.5, reverb=0.55, engine="synth"),
    "pad.new_age": _inst(88, "bell_pad", "新时代水晶 Pad / New Age Pad", "pad", gain_db=-4.0, reverb=0.5, delay=0.25, engine="synth"),
    "pad.glass": _inst(89, "glass_pad", "玻璃质感氛围 Pad / Glass Pad", "pad", gain_db=-4.0, reverb=0.55, delay=0.3, engine="synth"),
    "pad.dark": _inst(93, "pad_dark", "暗黑金属氛围 Pad / Dark Metallic Pad", "pad", gain_db=-4.0, reverb=0.5, engine="synth"),
    "pad.sweep": _inst(95, "pad_sweep", "滤波扫频 Pad / Sweeping Pad", "pad", gain_db=-4.0, reverb=0.45, engine="synth"),
    "fx.crystal": _inst(98, "bell", "水晶铃音 FX / Crystal FX", "fx", gain_db=-2.0, reverb=0.5, delay=0.35),
    "fx.atmosphere": _inst(99, "pad_dark", "大气氛围音效 / Atmosphere FX", "fx", gain_db=-4.0, reverb=0.6),
    "fx.soundtrack": _inst(97, "pad_sweep", "电影配乐张力铺底 / Soundtrack FX", "fx", gain_db=-4.0, reverb=0.5),

    # --- Percussion pitched ---
    "timpani": _inst(47, "drum_timpani", "定音鼓 / Timpani", "percussion", gain_db=-1.5, reverb=0.3),
    "taiko": _inst(116, "drum_taiko", "太鼓 / Taiko Drum", "percussion", gain_db=-1.5, reverb=0.28, engine="synth"),
}

# Fix GM program numbers with direct literal for ocarina
INSTRUMENTS["ocarina"]["program"] = 79

# Aliases (friendly names -> canonical key)
ALIASES = {
    "piano": "piano.grand", "grand_piano": "piano.grand", "acoustic_grand_piano": "piano.grand",
    "bright_piano": "piano.bright", "rhodes": "ep.rhodes", "electric_piano": "ep.rhodes", "ep": "ep.rhodes",
    "wurlitzer": "ep.wurlitzer", "music_box": "music_box", "bell": "music_box", "marimba": "marimba",
    "vibraphone": "vibraphone", "celesta": "celesta",
    "nylon_guitar": "guitar.nylon", "classical_guitar": "guitar.nylon",
    "acoustic_guitar": "guitar.steel", "steel_guitar": "guitar.steel", "clean_guitar": "guitar.clean",
    "electric_guitar_clean": "guitar.clean", "overdrive_guitar": "guitar.overdrive",
    "distortion_guitar": "guitar.distortion", "distorted_guitar": "guitar.distortion",
    "guitar_distortion": "guitar.distortion", "metal_guitar": "guitar.metal",
    "lead_guitar": "guitar.lead", "guitar_solo": "guitar.lead", "jazz_guitar": "guitar.jazz",
    "muted_guitar": "guitar.muted", "funk_guitar": "guitar.funk",
    "bass": "bass.finger", "electric_bass": "bass.finger", "finger_bass": "bass.finger",
    "pick_bass": "bass.pick", "slap_bass": "bass.slap", "synth_bass": "bass.synth", "sub_bass": "bass.808",
    "strings": "strings.ensemble", "string_ensemble": "strings.ensemble", "slow_strings": "strings.slow",
    "pizzicato": "strings.pizzicato", "violin": "violin", "cello": "cello", "harp": "harp",
    "brass": "brass.section", "trumpet": "trumpet", "trombone": "trombone", "horn": "horn",
    "sax": "sax.alto", "alto_sax": "sax.alto", "tenor_sax": "sax.tenor", "flute": "flute",
    "organ": "organ.drawbar", "pipe_organ": "organ.pipe", "harmonica": "harmonica",
    "square_lead": "synth.square_lead", "saw_lead": "synth.saw_lead", "lead": "synth.saw_lead",
    "supersaw": "synth.supersaw", "pluck": "synth.arp_pluck", "arp": "synth.arp_pluck",
    "pad": "pad.warm", "warm_pad": "pad.warm", "choir": "pad.choir", "synth_pad": "pad.warm",
    "chiptune": "synth.retro_pulse", "koto": "koto", "taiko": "taiko",
}

# Drum name -> (GM note on channel 10, built-in synth voice, Chinese label)
DRUM_VOICES = {
    "kick": (36, "kick", "底鼓"),
    "kick_2": (35, "kick", "低音鼓/第二底鼓"),
    "snare": (38, "snare", "军鼓"),
    "snare_side": (40, "snare", "边击军鼓"),
    "clap": (39, "clap", "拍手"),
    "rimshot": (37, "rim", "鼓边敲击 Rimshot"),
    "rim": (37, "rim", "鼓边"),
    "closed_hat": (42, "closed_hat", "闭镲 Closed Hi-Hat"),
    "hat": (42, "closed_hat", "闭镲"),
    "open_hat": (46, "open_hat", "开镲 Open Hi-Hat"),
    "pedal_hat": (44, "pedal_hat", "踩镲踏板"),
    "low_tom": (41, "tom_low", "落地嗵鼓 Low Tom"),
    "tom_low_2": (43, "tom_low", "低嗵鼓"),
    "mid_tom": (45, "tom_mid", "中嗵鼓 Mid Tom"),
    "high_tom": (48, "tom_high", "高嗵鼓 High Tom"),
    "tom_high_2": (50, "tom_high", "高嗵鼓2"),
    "crash": (49, "crash", "强音镲 Crash"),
    "crash_2": (57, "crash", "强音镲2"),
    "ride": (51, "ride", "叮叮镲 Ride"),
    "ride_bell": (53, "ride_bell", "叮叮镲帽 Ride Bell"),
    "china": (52, "china", "中国镲 China Cymbal"),
    "splash": (55, "splash", "水镲 Splash"),
    "cowbell": (56, "cowbell", "牛铃 Cowbell"),
    "vibra_slap": (58, "woodblock", "响板震音"),
    "woodblock": (76, "woodblock", "木鱼/木块"),
    "tambourine": (54, "tambourine", "铃鼓 Tambourine"),
    "shaker": (70, "shaker", "沙锤 Shaker"),
    "maracas": (70, "shaker", "沙锤"),
    "guiro": (74, "shaker", "刮瓜 Guiro"),
    "whistle_short": (71, "bell", "短哨"),
    "claves": (75, "claves", "响棒 Claves"),
    "agogo_high": (67, "cowbell", "高音阿哥哥"),
    "agogo_low": (68, "cowbell", "低音阿哥哥"),
    "conga_high_open": (63, "conga_high", "高音康加（开音）"),
    "conga_high_mute": (62, "conga_high", "高音康加（闷音）"),
    "conga_low": (64, "conga_low", "低音康加"),
    "bongo_high": (60, "bongo_high", "高音邦戈"),
    "bongo_low": (61, "bongo_low", "低音邦戈"),
    "timbale_high": (65, "tom_high", "高音天巴鼓"),
    "timbale_low": (66, "tom_mid", "低音天巴鼓"),
    "taiko": (116, "drum_taiko", "太鼓"),
    "timpani": (47, "drum_timpani", "定音鼓"),
    "castanets": (85, "claves", "响板"),
    "triangle": (81, "ride_bell", "三角铁"),
    # 808 / electronic special lanes (separate GM positions for distinct pitches)
    "808_kick": (36, "kick_808", "808 底鼓"),
    "808_snare": (38, "snare_808", "808 军鼓"),
    "808_clap": (39, "clap_808", "808 拍手"),
    "808_hat": (42, "hat_808", "808 闭镲"),
    "808_open_hat": (46, "ohat_808", "808 开镲"),
    "808_tom_low": (41, "tom_low", "808 低嗵"),
    "909_kick": (36, "kick_909", "909 底鼓"),
    "909_snare": (38, "snare_909", "909 军鼓"),
    "909_hat": (42, "hat_909", "909 闭镲"),
    "909_open_hat": (46, "ohat_909", "909 开镲"),
}

DRUM_ALIASES = {
    "k": "kick", "bd": "kick", "bass_drum": "kick", "kick_drum": "kick",
    "s": "snare", "sd": "snare", "snare_drum": "snare",
    "ch": "closed_hat", "hh": "closed_hat", "hihat": "closed_hat", "closed_hihat": "closed_hat",
    "oh": "open_hat", "open_hihat": "open_hat",
    "ph": "pedal_hat",
    "lt": "low_tom", "mt": "mid_tom", "ht": "high_tom", "tom1": "high_tom", "tom2": "mid_tom", "tom3": "low_tom",
    "cc": "crash", "rc": "ride", "cy": "crash",
    "cp": "clap", "rs": "rimshot", "cb": "cowbell", "sh": "shaker",
    "kick2": "kick_2", "snare2": "snare_side", "sidestick": "rim",
    "conga1": "conga_high_open", "conga2": "conga_low",
}

DRUM_KITS = {
    "drumkit.standard": {"program": 0, "bank": 128, "synth_kit": "acoustic", "desc": "标准原声鼓组（摇滚/流行）"},
    "drumkit.room": {"program": 8, "bank": 128, "synth_kit": "room", "desc": "房间原声鼓组（自然鼓房感）"},
    "drumkit.power": {"program": 16, "bank": 128, "synth_kit": "power", "desc": "强力摇滚鼓组（大腔体大空间）"},
    "drumkit.electronic": {"program": 24, "bank": 128, "synth_kit": "electronic", "desc": "电子鼓组（合成打击乐）"},
    "drumkit.tr808": {"program": 25, "bank": 128, "synth_kit": "808", "desc": "TR-808 经典鼓机"},
    "drumkit.tr909": {"program": 24, "bank": 128, "synth_kit": "909", "desc": "TR-909 风格鼓机（EDM/Techno/House）"},
    "drumkit.jazz": {"program": 32, "bank": 128, "synth_kit": "jazz", "desc": "爵士鼓组（轻盈 Ride 泛音）"},
    "drumkit.brush": {"program": 40, "bank": 128, "synth_kit": "brush", "desc": "爵士刷子鼓组 / Brush Kit"},
    "drumkit.orchestral": {"program": 48, "bank": 128, "synth_kit": "cinematic", "desc": "管弦打击乐鼓组 / Orchestral Percussion"},
    "drumkit.lofi": {"program": 8, "bank": 128, "synth_kit": "lofi", "desc": "Lo-fi 黑胶颗粒脏鼓（默认自带 lo-fi 滤波）"},
    "drumkit.cinematic": {"program": 16, "bank": 128, "synth_kit": "cinematic", "desc": "史诗电影打击鼓组（超重低频与厅堂）"},
}

KIT_ALIASES = {
    "standard": "drumkit.standard", "rock": "drumkit.power", "power": "drumkit.power",
    "room": "drumkit.room", "jazz": "drumkit.jazz", "brush": "drumkit.brush",
    "808": "drumkit.tr808", "tr808": "drumkit.tr808", "tr-808": "drumkit.tr808",
    "909": "drumkit.tr909", "tr909": "drumkit.tr909", "tr-909": "drumkit.tr909",
    "electronic": "drumkit.electronic", "lofi": "drumkit.lofi", "lo-fi": "drumkit.lofi",
    "cinematic": "drumkit.cinematic", "orchestral": "drumkit.orchestral", "epic": "drumkit.cinematic",
}

AMP_MODELS = {
    "off": None, "none": None, None: None,
    "clean": {"drive": 1.4, "threshold": 0.85, "asym": 0.05, "tone": 0.7, "bass_cut": 90, "high_cut": 6500, "cab": "2x12", "drive_gain": 0.0, "post_gain": 1.0},
    "jazz_clean": {"drive": 1.2, "threshold": 0.9, "asym": 0.02, "tone": 0.55, "bass_cut": 80, "high_cut": 4800, "cab": "1x12_jazz", "drive_gain": 0.0, "post_gain": 1.1},
    "bass_clean": {"drive": 1.3, "threshold": 0.9, "asym": 0.05, "tone": 0.5, "bass_cut": 30, "high_cut": 5000, "cab": "1x15_bass", "drive_gain": 0.0, "post_gain": 1.0},
    "crunch": {"drive": 5.0, "threshold": 0.55, "asym": 0.18, "tone": 0.75, "bass_cut": 110, "high_cut": 6200, "cab": "4x12", "drive_gain": 0.9, "post_gain": 0.42},
    "overdrive": {"drive": 10.0, "threshold": 0.42, "asym": 0.25, "tone": 0.8, "bass_cut": 120, "high_cut": 6500, "cab": "4x12", "drive_gain": 1.0, "post_gain": 0.32},
    "high_gain": {"drive": 22.0, "threshold": 0.3, "asym": 0.14, "tone": 0.85, "bass_cut": 130, "high_cut": 6000, "cab": "4x12", "drive_gain": 1.1, "post_gain": 0.23},
    "metal": {"drive": 34.0, "threshold": 0.24, "asym": 0.08, "tone": 0.9, "bass_cut": 140, "high_cut": 5800, "cab": "4x12_tight", "drive_gain": 1.15, "post_gain": 0.21},
    "djent": {"drive": 40.0, "threshold": 0.22, "asym": 0.06, "tone": 0.95, "bass_cut": 165, "high_cut": 5500, "cab": "4x12_tight", "drive_gain": 1.15, "post_gain": 0.21},
    "lead_drive": {"drive": 24.0, "threshold": 0.28, "asym": 0.2, "tone": 0.78, "bass_cut": 115, "high_cut": 6400, "cab": "4x12", "drive_gain": 1.0, "post_gain": 0.25},
    "fuzz": {"drive": 60.0, "threshold": 0.16, "asym": 0.35, "tone": 0.7, "bass_cut": 90, "high_cut": 5200, "cab": "4x12", "drive_gain": 1.0, "post_gain": 0.2},
}


def resolve_instrument(name: str) -> tuple[str, dict]:
    key = str(name).strip()
    if key in INSTRUMENTS:
        return key, INSTRUMENTS[key]
    alias = ALIASES.get(key.lower())
    if alias:
        return alias, INSTRUMENTS[alias]
    # Allow bare GM program numbers
    try:
        prog = int(key)
        if 0 <= prog <= 127:
            for k, v in INSTRUMENTS.items():
                if v["program"] == prog and v["bank"] == 0:
                    return k, v
    except (ValueError, TypeError):
        pass
    close = [k for k in INSTRUMENTS if key.lower() in k.lower()][:8]
    raise ValueError(f"Unknown instrument preset '{name}'. Similar presets: {close or list(INSTRUMENTS)[:12]}")


def resolve_drum(name) -> tuple[str, int, str]:
    if isinstance(name, (int, float)) and not isinstance(name, bool):
        gm = int(name)
        for k, (g, v, _) in DRUM_VOICES.items():
            if g == gm:
                return k, gm, v
        return f"gm_{gm}", gm, "closed_hat"
    s = str(name).strip().lower()
    if s.isdigit():
        gm = int(s)
        for k, (g, v, _) in DRUM_VOICES.items():
            if g == gm:
                return k, gm, v
        return f"gm_{gm}", gm, "closed_hat"
    if s in DRUM_VOICES:
        k = s
    elif s in DRUM_ALIASES:
        k = DRUM_ALIASES[s]
    else:
        raise ValueError(f"Unknown drum voice '{name}'. Use instruments command to list drum names.")
    gm, voice, _ = DRUM_VOICES[k]
    return k, gm, voice


def resolve_kit(kit: str) -> tuple[str, dict]:
    key = kit if kit in DRUM_KITS else KIT_ALIASES.get(str(kit).lower(), str(kit))
    if key not in DRUM_KITS:
        raise ValueError(f"Unknown drum kit '{kit}'. Available: {list(DRUM_KITS)}")
    return key, DRUM_KITS[key]


def resolve_amp(amp):
    if amp is None or amp in ("off", "none"):
        return None
    if amp not in AMP_MODELS:
        raise ValueError(f"Unknown amp model '{amp}'. Available: {[k for k in AMP_MODELS if k]}")
    return AMP_MODELS[amp]
