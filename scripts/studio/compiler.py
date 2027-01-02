"""Score JSON compiler: expands chords, roman numerals, guitar voicings, drum DSL, arps, swing and humanize."""
from __future__ import annotations

import math
import random
from bisect import bisect_right

import numpy as np

from .performance import role_for, connect, shape_events, balance

from .presets import INSTRUMENTS, DRUM_VOICES, resolve_instrument, resolve_kit, resolve_drum, resolve_amp
from .theory import (note_to_midi, duration_beats, chord_notes, roman_to_chord, guitar_voicing, arpeggiate,
                     midi_to_note)


def time_beats(v, beats_per_bar: float = 4.0) -> float:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v).strip().lower()
    if s in ("0", "0.0"):
        return 0.0
    if s.endswith("bar"):
        return float(s[:-3]) * beats_per_bar
    if s.endswith("b") and s[:-1].replace(".", "", 1).isdigit():
        return float(s[:-1])
    return duration_beats(v, beats_per_bar)


class TempoMap:
    def __init__(self, base_bpm: float, tempo_map: list | None, beats_per_bar: float):
        self.base_bpm = float(base_bpm)
        pts = [(0.0, self.base_bpm, False)]
        for tm in (tempo_map or []):
            t = float(tm["t"]) if "t" in tm else (float(tm["bar"]) * beats_per_bar if "bar" in tm else float(tm.get("beat", 0)))
            bpm = float(tm["bpm"])
            if not 10.0 <= bpm <= 400.0:
                raise ValueError(f"Tempo BPM out of sane range 10..400: {bpm}")
            pts.append((max(0.0, t), bpm, bool(tm.get("ramp", False))))
        pts.sort(key=lambda x: x[0])
        merged = []
        for p in pts:
            if merged and abs(merged[-1][0] - p[0]) < 1e-6:
                merged[-1] = p
            else:
                merged.append(list(p))
        if merged[0][0] > 0:
            merged.insert(0, [0.0, self.base_bpm, False])
        self.pts = merged  # list of [t_beats, bpm, ramp_into_this_point]
        # Precompute cumulative seconds at change points
        self.cum_sec = [0.0]
        for i in range(1, len(self.pts)):
            t0, b0, _ = self.pts[i - 1]
            t1, b1, ramp = self.pts[i]
            dt = t1 - t0
            if ramp and abs(b1 - b0) > 1e-6:
                sec = dt * 60.0 / (b1 - b0) * math.log(b1 / b0)
            else:
                sec = dt * 60.0 / b0
            self.cum_sec.append(self.cum_sec[-1] + sec)
        self._max_beat = max(64.0, self.pts[-1][0] + 256.0)
        self._grid = np.linspace(0.0, self._max_beat, int(self._max_beat * 50) + 1)

    def beat_to_sec(self, beat: float) -> float:
        b = float(beat)
        if b <= 0:
            return b * 60.0 / self.base_bpm
        # Binary search segment index
        idx = bisect_right([p[0] for p in self.pts], b) - 1
        idx = max(0, min(idx, len(self.pts) - 1))
        t0, b0, _ = self.pts[idx]
        if idx + 1 < len(self.pts):
            t1, b1, ramp = self.pts[idx + 1]
            u = b - t0
            dt = t1 - t0
            if ramp and abs(b1 - b0) > 1e-6 and u > 0:
                frac = u / dt
                sec = dt * 60.0 / (b1 - b0) * math.log1p((b1 - b0) * frac / b0)
            else:
                sec = u * 60.0 / b0
            return self.cum_sec[idx] + sec
        return self.cum_sec[idx] + (b - t0) * 60.0 / b0

    def beats_dur_to_sec(self, t_beats: float, dur_beats: float) -> float:
        return max(0.001, self.beat_to_sec(t_beats + dur_beats) - self.beat_to_sec(t_beats))


VEL_CHARS = {"X": 1.0, "x": 0.82, "o": 0.66, "+": 0.45, "(": 0.3}


def parse_drum_step_char(ch: str):
    if ch in VEL_CHARS:
        return VEL_CHARS[ch]
    if ch in (".", "-", "_", " "):
        return None
    if ch.isdigit() and ch != "0":
        return int(ch) / 10.0
    if ch == "0":
        return None
    raise ValueError(f"Invalid drum pattern character {ch!r}. Use X, x, o, +, ., - or 1-9.")


def parse_pattern_map(pattern) -> dict[str, list[str]]:
    """Accept dict {drum: 'x...' or ['x...', '...x']} or string 'kick: x... | snare: ..x.'"""
    raw = {}
    if isinstance(pattern, str):
        parts = pattern.replace(";", "|").split("|")
        for part in parts:
            if ":" not in part:
                raise ValueError(f"Drum pattern string segment must be 'drum: steps': {part!r}")
            k, v = part.split(":", 1)
            raw[k.strip()] = v.strip()
    elif isinstance(pattern, dict):
        raw = dict(pattern)
    else:
        raise ValueError(f"pattern must be dict or string, got {type(pattern)}")
    out = {}
    for k, val in raw.items():
        vals = val if isinstance(val, list) else [val]
        cleaned = []
        for s in vals:
            s = str(s).replace(" ", "").replace("/", "")
            cleaned.append(s)
        out[k] = cleaned
    return out


def _apply_inversion(notes: list[int], inversions: int) -> list[int]:
    ns = sorted(notes)
    for _ in range(abs(int(inversions))):
        if inversions > 0:
            ns.append(ns.pop(0) + 12)
        else:
            ns.insert(0, ns.pop() - 12)
        ns.sort()
    return [n for n in ns if 0 <= n <= 127]


def expand_track(track: dict, tempo: TempoMap, score: dict, track_idx: int, beats_per_bar: float) -> dict:
    t_name = track.get("name", f"Track {track_idx + 1}")
    inst_spec = track.get("instrument")
    drum_only_fields = any(k in track for k in ("drums", "drum_notes")) and "notes" not in track and "chords" not in track
    is_drum = False
    kit_info = None
    if track.get("type") == "drums" or drum_only_fields:
        is_drum = True
    if inst_spec is None:
        inst_spec = "drumkit.standard" if is_drum else "piano.grand"
    inst_key = str(inst_spec).strip()
    kit_info = None
    preset = None
    if track.get("kit") is not None:
        # Explicit kit always wins for drum tracks
        kit_name, kit_info = resolve_kit(track["kit"])
        is_drum = True
        inst_key = kit_name
    if inst_key.lower() in ("drums", "drumkit", "drum_kit", "drumkit.custom"):
        is_drum = True
        if kit_info is None:
            kit_name, kit_info = resolve_kit(track.get("kit", "drumkit.standard"))
            inst_key = kit_name
        preset = None
    elif inst_key.startswith("drumkit."):
        is_drum = True
        if kit_info is None:
            kit_name, kit_info = resolve_kit(inst_key)
            inst_key = kit_name
        preset = None
    elif not is_drum:
        inst_key, preset = resolve_instrument(inst_key)
    else:
        # Drum track with a tonal preset name given: keep kit defaults
        preset = None
        if kit_info is None:
            kit_name, kit_info = resolve_kit("drumkit.standard")
            inst_key = kit_name

    defaults = (preset or {}).get("defaults", {}) if not is_drum else {}
    kit_synth = kit_info["synth_kit"] if kit_info else None
    is_drum = is_drum or (kit_info is not None)
    program = int(track.get("program", kit_info["program"] if kit_info else (preset["program"] if preset else 0)))
    bank = int(track.get("bank", kit_info["bank"] if kit_info else (128 if is_drum else 0)))

    def g(key, fallback):
        return track[key] if key in track else fallback

    gain_db = float(g("gain_db", 1.5 if is_drum else defaults.get("gain_db", 0.0)))
    pan = float(np.clip(g("pan", defaults.get("pan", 0.0)), -1.0, 1.0))
    reverb = float(np.clip(g("reverb", defaults.get("reverb", 0.2)), 0.0, 1.5))
    delay = float(np.clip(g("delay", defaults.get("delay", 0.0)), 0.0, 1.5))
    chorus_amt = float(np.clip(g("chorus", defaults.get("chorus", 0.0)), 0.0, 1.5))
    amp = track["amp"] if "amp" in track else defaults.get("amp")
    resolve_amp(amp)  # validate early

    eq = dict(defaults.get("eq") or {})
    if "eq" in track:
        if track["eq"] is None:
            eq = {}
        elif isinstance(track["eq"], dict) and isinstance(eq, dict):
            eq.update(track["eq"])
        else:
            eq = track["eq"]

    transpose = int(track.get("transpose", 0))
    base_octave = track.get("octave", 3)
    strum_default = track.get("strum", 0.0)
    arp_cfg = track.get("arp")
    role = role_for(track, (preset or {}).get('category'), is_drum)
    expressive = score.get('expressive', True)
    humanize = float(np.clip(track.get('humanize', score.get('humanize', 0.10 if expressive else 0.0)), 0.0, 1.0))
    swing = float(np.clip(track.get("swing", score.get("swing", 0.0)), 0.0, 1.0))
    rng = random.Random(int(score.get("seed", 42)) * 1009 + track_idx * 131 + 7)

    raw_notes = []

    def push_note(midi_pitch, t_b, dur_b, vel, extra=None):
        d = dict(extra or {})
        d.update({"midi": int(midi_pitch), "t": float(t_b), "dur": max(0.01, float(dur_b)),
                  "vel": float(np.clip(vel, 0.02, 1.0))})
        raw_notes.append(d)

    # 1. Explicit notes
    for item in track.get("notes", []) or []:
        if isinstance(item, (list, tuple)):
            item = {"t": item[0], "dur": item[1], "note": item[2], **({"vel": item[3]} if len(item) > 3 else {})}
        t_b = time_beats(item.get("t", 0.0), beats_per_bar)
        dur_b = time_beats(item.get("dur", item.get("length", 1.0)), beats_per_bar)
        vel = float(item.get("vel", item.get("velocity", 0.8)))
        if "drum" in item:
            dname, gm_note, voice = resolve_drum(item["drum"])
            extra_d = {k: v for k, v in item.items() if k not in ("t", "dur", "length", "drum", "vel", "velocity")}
            raw_notes.append({"midi": gm_note, "drum": dname, "voice": voice, "t": t_b, "dur": dur_b,
                              "vel": vel, "_drum": True, **extra_d})
            continue
        nfield = item.get("note", item.get("pitch"))
        pitches = nfield if isinstance(nfield, list) else [nfield]
        extra = {k: v for k, v in item.items() if k not in ("t", "dur", "length", "note", "pitch", "vel", "velocity")}
        for p in pitches:
            push_note(note_to_midi(p) + transpose, t_b, dur_b, vel, extra)

    # 2. Chords (+ optional track-level arpeggiator)
    previous, anchor, last_register = [], None, None
    prev_g_pos = int(track.get("position", 3))
    key_name = score.get("key", "C major")
    chord_cursor = 0.0
    for spec in track.get("chords", []) or []:
        if isinstance(spec, str):
            spec = {"chord": spec}
        dur_b = time_beats(spec.get("dur", beats_per_bar), beats_per_bar)
        if "t" in spec:
            t_b = time_beats(spec["t"], beats_per_bar)
        else:
            t_b = chord_cursor  # auto-sequence omitted t by previous chord duration
        chord_cursor = t_b + dur_b
        chord_sym = spec.get("chord")
        if not chord_sym and spec.get("roman"):
            chord_sym = roman_to_chord(spec["roman"], spec.get("key", key_name))
        if not chord_sym:
            raise ValueError(f"Chord entry missing 'chord' or 'roman': {spec}")
        vel = float(spec.get("vel", 0.72))
        voicing = spec.get("voicing", track.get("voicing", "close"))
        octv = int(spec.get("octave", base_octave))
        is_guitar_v = voicing == "guitar" or spec.get("style") in ("guitar", "power") or track.get("guitar_voicing")
        extra = {k: v for k, v in spec.items() if k not in ("t", "dur", "chord", "roman", "vel", "voicing", "octave", "strum", "position", "style")}

        if arp_cfg:
            acfg = dict(arp_cfg) if isinstance(arp_cfg, dict) else {}
            pat = spec.get("arp_pattern", acfg.get("pattern", "up"))
            step = float(spec.get("arp_step", acfg.get("step", 0.25)))
            octs = int(spec.get("arp_octaves", acfg.get("octaves", 1)))
            gate = float(acfg.get("gate", 0.88))
            base_notes = chord_notes(chord_sym, octave=octv, voicing="close" if voicing == "guitar" else voicing)
            arp_notes = arpeggiate(base_notes, pattern=pat, length_beats=dur_b, step_beats=step,
                                   octave=octv, octaves=octs, gate=gate, vel=vel)
            for an in arp_notes:
                d = dict(extra)
                for k in ("strum_offset", "palm_mute", "articulation"):
                    if k in d and k not in an:
                        an[k] = d.pop(k)
                push_note(note_to_midi(an["note"]) + transpose, t_b + an["t"], an["dur"], an["vel"], {**extra, **an})
            continue

        if is_guitar_v:
            from .theory import parse_chord
            root_pc, _, _ = parse_chord(chord_sym)
            style_g = spec.get("style", track.get("guitar_style", "power" if voicing == "power" else "full"))
            if "position" in spec:
                pos = int(spec["position"])
            else:
                root_f5 = (root_pc - 9) % 12  # fret on A string for root
                target_pos = max(0, root_f5 - 1)
                diff = target_pos - prev_g_pos
                pos = int(np.clip(prev_g_pos + int(round(diff * 0.35)) if abs(diff) > 3 else prev_g_pos, 0, 18))
                if abs(pos - target_pos) > 6:
                    pos = target_pos
            prev_g_pos = pos
            notes = list(guitar_voicing(chord_sym, position=pos, style="power" if style_g in ("power",) else style_g))
            notes = [n + transpose for n in notes]
        else:
            notes = chord_notes(chord_sym, octave=octv, voicing=voicing)
            notes = [n + transpose for n in notes]
            if spec.get("invert", 0):
                notes = _apply_inversion(notes, int(spec["invert"]))
            # Do not change written inversions, slash bass, register changes or guitar fingerings.
            register = (octv, voicing)
            if (notes and role != 'bass' and voicing in ('close', 'open', 'shell') and not spec.get('invert')
                    and '/' not in chord_sym and spec.get('voice_lead', track.get('voice_lead', True))):
                if last_register != register:
                    previous, anchor = [], sum(notes) / len(notes)
                notes = connect(notes, previous, anchor)
                previous, last_register = notes, register
            else:
                last_register = None
        if is_guitar_v:
            last_register = None
        strum_sec = spec.get("strum", strum_default)
        if strum_sec is True:
            strum_sec = 0.028
        strum_sec = float(strum_sec or 0.0)
        for i, n in enumerate(notes):
            d = dict(extra)
            if strum_sec > 0:
                off = i * strum_sec
                push_note(n, t_b, dur_b, vel * (1.0 - i * 0.025), d)
                # Compress an overlong strum proportionally to fit the written chord.
                span = 0.8 * tempo.beats_dur_to_sec(t_b, dur_b)
                raw_notes[-1]['strum_sec'] = min(off, span * i / max(1, len(notes) - 1))
            else:
                push_note(n, t_b, dur_b, vel * (1.0 - i * 0.015), d)

    # 3. Drum step patterns
    for blk in track.get("drums", []) or []:
        if isinstance(blk, str):
            blk = {"pattern": blk}
        t0_b = time_beats(blk.get("t", 0.0), beats_per_bar)
        repeat = int(blk.get("repeat", 1))
        step_b = float(blk.get("step", 0.25))
        vel_scale = float(blk.get("vel_scale", 1.0))
        pmap = parse_pattern_map(blk["pattern"])
        cycle_steps = int(blk.get("cycle_steps", max((len(s) for vals in pmap.values() for s in vals), default=16)))
        cycle_beats = cycle_steps * step_b
        for rep in range(repeat):
            rep_t = t0_b + rep * cycle_beats
            for dname, strings in pmap.items():
                pat = strings[rep % len(strings)]
                _, gm_note, voice = resolve_drum(dname)
                for i, ch in enumerate(pat):
                    v = parse_drum_step_char(ch)
                    if v is None:
                        continue
                    vel = min(1.0, max(0.05, v * vel_scale))
                    tb = rep_t + i * step_b
                    if tb < rep_t - 1e-6 or tb >= rep_t + cycle_beats + 1e-6:
                        continue
                    raw_notes.append({"midi": gm_note, "drum": dname, "voice": voice, "t": tb, "dur": step_b * 0.85,
                                      "vel": vel, "_drum": True})

    # 4. Direct drum notes
    for item in track.get("drum_notes", []) or []:
        if isinstance(item, (list, tuple)):
            item = {"t": item[0], "drum": item[1], "vel": item[2] if len(item) > 2 else 0.8}
        t_b = time_beats(item.get("t", 0.0), beats_per_bar)
        dur_b = time_beats(item.get("dur", 0.2), beats_per_bar)
        vel = float(item.get("vel", 0.8))
        dname, gm_note, voice = resolve_drum(item.get("drum", item.get("note", "kick")))
        extra = {k: v for k, v in item.items() if k not in ("t", "dur", "drum", "note", "vel")}
        n_dict = {"midi": gm_note, "drum": dname, "voice": voice, "t": t_b, "dur": dur_b, "vel": vel, "_drum": True}
        if "note" in item and isinstance(item["note"], (str, int)) and item["note"] != item.get("drum"):
            try:
                n_dict["pitch"] = note_to_midi(item["note"])
            except Exception:
                pass
        n_dict.update(extra)
        raw_notes.append(n_dict)

    # A repeated chord block or drum fill can double-trigger the same MIDI note.
    unique = {}
    for n in raw_notes:
        key = (round(n['t'], 7), n['midi'], n.get('_drum', is_drum), n.get('pitch'))
        prev = unique.get(key)
        if prev is not None:
            n['dur'] = max(prev['dur'], n['dur'])
            n['vel'] = max(prev['vel'], n['vel'])
        unique[key] = n
    raw_notes = list(unique.values())
    if expressive:
        shape_events(raw_notes, role, humanize, beats_per_bar, score.get('time_signature', [4, 4]),
                     int(score.get('seed', 42)), rng)

    def swung(beat):
        # Piecewise-linear warp on each pair of sixteenths: 1:1 -> 2:1.
        # Warp releases too, so short offbeats cannot spill into the next beat.
        phase = beat % 0.5
        return beat + min(phase, 0.5-phase) * swing / 3.0

    compiled = []
    for d in raw_notes:
        t_b = d["t"]
        sec_t = tempo.beat_to_sec(swung(t_b))
        sec_end = tempo.beat_to_sec(swung(t_b + d['dur']))
        strum_s = d.pop('strum_sec', 0.0)
        sec_start = max(0.0, sec_t + strum_s + d.pop('_feel', 0.0))
        dur_sec = (sec_end - sec_t - strum_s) * d.pop('_gate', 1.0)
        vel = min(1.0, max(0.02, d['vel']))
        out = dict(d)
        out.update({"t": t_b, "vel": vel, "sec": sec_start, "sec_dur": max(0.02, dur_sec)})
        compiled.append(out)

    mono = bool(track.get("mono", (not is_drum and (preset or {}).get("category") == "bass")))
    compiled.sort(key=lambda x: (x["sec"], x["midi"]))
    if mono:
        for i in range(len(compiled) - 1):
            nxt = compiled[i + 1]["sec"]
            if compiled[i]["sec"] + compiled[i]["sec_dur"] > nxt:
                compiled[i]["sec_dur"] = max(0.015, nxt - compiled[i]["sec"] - 0.002)
    else:
        # Per-pitch overlap fix to avoid note-off collisions on synths
        last_by_pitch = {}
        for i, n in enumerate(compiled):
            key = (n["midi"], bool(n.get("_drum", is_drum)))
            if key in last_by_pitch:
                pi = last_by_pitch[key]
                p = compiled[pi]
                if p["sec"] + p["sec_dur"] > n["sec"] and not n.get("_drum", is_drum):
                    p["sec_dur"] = max(0.02, n["sec"] - p["sec"] - 0.003)
            last_by_pitch[key] = i

    # Sustain pedal intervals (seconds)
    sustain_secs = []
    for p in track.get("sustain", []) or []:
        t0b = time_beats(p.get("t", 0), beats_per_bar)
        d0b = time_beats(p.get("dur", beats_per_bar), beats_per_bar)
        s0, s1 = tempo.beat_to_sec(t0b), tempo.beat_to_sec(t0b + d0b)
        sustain_secs.append((s0, s1, t0b, t0b + d0b))

    synth_model = track.get("synth", kit_synth if is_drum and track.get("engine") == "synth" else (preset.get("synth") if preset else "piano"))
    engine_req = track.get("engine", (preset.get("engine", "auto") if preset else "auto"))
    if is_drum and "engine" not in track:
        # Acoustic kits default to SoundFont if available; electronic kits can use synth or SF2 bank
        engine_req = "auto"
    fx_cfg = {
        "compressor": track.get("compressor", 0.0),
        "delay_feedback": track.get("delay_feedback"),
        "delay_beats": track.get("delay_beats"),
        "reverb_size": track.get("reverb_size"),
        "width": track.get("width", 1.0),
        "highpass_only": track.get("highpass_only", False),
        "sidechain": track.get("sidechain", 0.0),
    }

    return {
        "name": t_name,
        "role": role,
        "width": float(track.get('width', 1.0)),
        "instrument": inst_key,
        "program": program,
        "bank": bank,
        "is_drum": is_drum,
        "synth_model": synth_model,
        "kit": kit_info["synth_kit"] if kit_info else (kit_synth or "acoustic"),
        "engine_req": engine_req,
        "gain_db": gain_db,
        "pan": pan,
        "reverb": reverb,
        "delay": delay,
        "chorus": chorus_amt,
        "amp": amp,
        "eq": eq,
        "mute": bool(track.get("mute", False)),
        "solo": bool(track.get("solo", False)),
        "sidechain": float(track.get("sidechain", 0.0)),
        "compressor": float(track.get("compressor", 0.0)),
        "amp_explicit": "amp" in track,
        "sustain_secs": sustain_secs,
        "notes": compiled,
        "note_count": len(compiled),
    }


def compile_score(score_in: dict) -> dict:
    import copy
    score = copy.deepcopy(score_in)
    bpm = float(score.get("bpm", 120.0))
    ts = score.get("time_signature", [4, 4])
    ts_num, ts_den = (int(ts[0]), int(ts[1])) if isinstance(ts, (list, tuple)) and len(ts) >= 2 else (4, 4)
    if not 10 <= bpm <= 400 or ts_num <= 0 or ts_den <= 0:
        raise ValueError('Check BPM (10..400) and positive time signature.')
    beats_per_bar = ts_num * (4.0 / ts_den)
    score['time_signature'] = [ts_num, ts_den]
    tempo = TempoMap(bpm, score.get("tempo_map"), beats_per_bar)
    tracks_in = score.get("tracks") or []
    if not tracks_in:
        raise ValueError("Score has no tracks. Add at least one track in 'tracks'.")

    compiled_tracks = [expand_track(t, tempo, score, i, beats_per_bar) for i, t in enumerate(tracks_in)]
    if score.get('auto_balance', True):
        balance(compiled_tracks, tracks_in)
    max_sec = 0.0
    max_beats = 0.0
    for tr in compiled_tracks:
        for n in tr["notes"]:
            end_s = n["sec"] + n["sec_dur"]
            max_sec = max(max_sec, end_s)
            max_beats = max(max_beats, n["t"] + n["dur"])
    if max_sec <= 0:
        raise ValueError("All tracks are empty or muted. Nothing to render.")

    master = score.get("master") or {}
    tail_sec = float(master.get("tail_sec", max(3.5, float(master.get("fade_out", 3.0)) + 1.0)))
    total_sec = max_sec + tail_sec
    sample_rate = int(score.get("sample_rate", master.get("sample_rate", 44100)))
    if sample_rate not in (32000, 44100, 48000):
        sample_rate = 44100

    # Section markers in beats and seconds
    sections_out = []
    bar_cursor = 0
    for sec in score.get("sections", []) or []:
        if "start" in sec or "t" in sec:
            start_b = time_beats(sec.get("start", sec.get("t")), beats_per_bar)
            if "bars" in sec:
                end_b = start_b + float(sec["bars"]) * beats_per_bar
            elif "dur" in sec:
                end_b = start_b + time_beats(sec["dur"], beats_per_bar)
            else:
                end_b = None
            bar_cursor = int(round(end_b / beats_per_bar)) if end_b else 0
        else:
            start_b = bar_cursor * beats_per_bar
            bars = float(sec.get("bars", 4))
            end_b = start_b + bars * beats_per_bar
            bar_cursor += int(bars) if float(bars).is_integer() else 0
            if not float(bars).is_integer():
                bar_cursor = int(round(end_b / beats_per_bar))
        if end_b is None:
            end_b = max_beats
        sections_out.append({"name": sec.get("name", f"Section {len(sections_out)+1}"), "start_beat": start_b,
                             "end_beat": end_b, "start_sec": tempo.beat_to_sec(start_b), "end_sec": tempo.beat_to_sec(end_b)})

    compiled = {
        "title": score.get("title", "Untitled Instrumental"),
        "artist": score.get("artist", "AI Music Studio"),
        "style": score.get("style", ""),
        "bpm": bpm,
        "time_signature": [ts_num, ts_den],
        "key": score.get("key", ""),
        "beats_per_bar": beats_per_bar,
        "sample_rate": sample_rate,
        "master": {
            "target_lufs": float(master.get("target_lufs", -14.0)),
            "reverb_size": float(master.get("reverb_size", 0.78)),
            "reverb_damping": float(master.get("reverb_damping", 0.32)),
            "reverb_predelay_ms": float(master.get("reverb_predelay_ms", 22.0)),
            "delay_feedback": float(master.get("delay_feedback", 0.34)),
            "delay_beats": float(master.get("delay_beats", 0.75)),
            "glue_compressor": float(master.get("glue_compressor", 0.35)),
            "tape_saturation": float(master.get("tape_saturation", 0.12)),
            "stereo_width": float(master.get("stereo_width", 1.05)),
            "air_db": float(master.get("air_db", 1.2)),
            "vinyl_noise": float(master.get("vinyl_noise", 0.0)),
            "fade_in": float(master.get("fade_in", 0.15)),
            "fade_out": float(master.get("fade_out", 3.0)),
            "ceiling_db": float(master.get("ceiling_db", -1.0)),
        },
        "tracks": compiled_tracks,
        "sections": sections_out,
        "total_beats": round(max_beats, 4),
        "_total_beats": round(max_beats, 4),
        "_total_beats_with_tail": round(max_beats + tail_sec * bpm / 60.0 + 8.0, 4),
        "tail_sec": tail_sec,
        "duration_sec": round(total_sec, 4),
    }
    return compiled


# Public note conversion helpers exposed to renderer via compiled score
def attach_tempo_map(compiled_score: dict, original_score: dict):
    ts = compiled_score["time_signature"]
    bpb = compiled_score["beats_per_bar"]
    tempo = TempoMap(compiled_score["bpm"], original_score.get("tempo_map"), bpb)
    compiled_score["_tempo_map_obj"] = tempo
    return compiled_score
