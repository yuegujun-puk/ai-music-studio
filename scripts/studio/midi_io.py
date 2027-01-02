"""Standard MIDI File writer and reader (pure Python stdlib, format 0 & 1)."""
from __future__ import annotations

import math
import struct
from bisect import bisect_right
from collections import deque
from pathlib import Path

from .presets import DRUM_VOICES, INSTRUMENTS
from .theory import note_to_midi


def _vlq(n: int) -> bytes:
    n = max(0, int(n))
    buf = [n & 0x7F]
    n >>= 7
    while n:
        buf.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(buf))


class _EventList:
    def __init__(self):
        self.events = []  # (tick, priority, bytes)

    def add(self, tick: float, data: bytes, priority: int = 2):
        self.events.append((max(0, int(round(tick))), priority, bytes(data)))

    def meta(self, tick: float, meta_type: int, payload: bytes, priority: int = 0):
        self.add(tick, bytes([0xFF, meta_type]) + _vlq(len(payload)) + payload, priority)

    def cc(self, tick, ch, cc_num, val, priority=0):
        self.add(tick, bytes([0xB0 | (ch & 0xF), cc_num & 0x7F, max(0, min(127, int(val)))]), priority)

    def pitch_bend(self, tick, ch, value, priority=0):
        v = max(0, min(16383, int(value)))
        self.add(tick, bytes([0xE0 | (ch & 0xF), v & 0x7F, (v >> 7) & 0x7F]), priority)

    def program(self, tick, ch, prog, bank=0, priority=0):
        if bank and bank >= 128:
            self.cc(tick, ch, 0, bank, priority)
        elif bank:
            self.cc(tick, ch, 0, bank, priority)
        self.cc(tick, ch, 32, 0, priority)
        self.add(tick, bytes([0xC0 | (ch & 0xF), prog & 0x7F]), priority)

    def build_track(self) -> bytes:
        self.events.sort(key=lambda e: (e[0], e[1]))
        out = bytearray()
        last_tick = 0
        for tick, _, msg in self.events:
            out += _vlq(tick - last_tick) + msg
            last_tick = tick
        out += _vlq(0) + b"\xFF\x2F\x00"
        return b"MTrk" + struct.pack(">I", len(out)) + bytes(out)


def _emit_pitch_curve(el: _EventList, ch: int, t0_ref_beats: float, dur_ref_beats: float, start_semis: float,
                      end_semis: float, bend_range: int, ref_bpm: float, tpq: int, max_steps: int = 400):
    if abs(end_semis - start_semis) < 1e-4 or dur_ref_beats <= 1e-4:
        return
    dur_sec = dur_ref_beats * 60.0 / ref_bpm
    n_steps = min(max_steps, max(2, int(dur_sec / 0.035)))
    prev_tick = None
    for k in range(n_steps + 1):
        u = k / n_steps
        u_curve = 1.0 - (1.0 - u) ** 1.35 if end_semis > start_semis else u
        semis = start_semis + (end_semis - start_semis) * u_curve
        tick = round((t0_ref_beats + u * dur_ref_beats) * tpq)
        if tick == prev_tick:
            continue
        prev_tick = tick
        val = 8192 + int(round(max(-1.0, min(1.0, semis / bend_range)) * 8191))
        el.pitch_bend(tick, ch, val)


def write_score_midi(path: str | Path, score: dict, ref_bpm: float | None = None, for_soundfont: bool = False,
                     fixed_channel: int | None = None) -> Path:
    """Write a multi-track SMF (or single-track SMF when fixed_channel is provided for SoundFont stems).
    All tick positions are computed in real wall-clock time mapped through ref_bpm, so when paired with
    a constant tempo meta of ref_bpm, FluidSynth renders sample-aligned audio even with tempo_map changes.
    When writing a full DAW export (for_soundfont=False and fixed_channel is None), uses real beat ticks and tempo_map.
    """
    path = Path(path)
    tpq = 960
    ref_bpm = float(ref_bpm or score.get("bpm", 120))
    tempo_map = score.get("tempo_map") or []
    ts = score.get("time_signature", [4, 4])
    ts_num, ts_den = int(ts[0]), int(ts[1]) if isinstance(ts, (list, tuple)) else 4
    tracks_out = []

    # Tempo & meta conductor track for full export
    if fixed_channel is None:
        cond = _EventList()
        cond.meta(0, 0x03, b"Conductor")
        # MIDI has tempo steps, not ramps. Use the exact integrated time over each
        # subinterval and invert the resulting clock for humanized note positions.
        from .compiler import TempoMap
        clock = TempoMap(ref_bpm, tempo_map, ts_num * 4.0 / ts_den)
        points = {round(t*tpq) for t, _, _ in clock.pts}
        for (t0, b0, _), (t1, b1, ramp) in zip(clock.pts, clock.pts[1:]):
            if ramp and b0 != b1:
                count = min(8192, math.ceil((t1-t0)*16))
                points.update(round((t0+(t1-t0)*j/count)*tpq) for j in range(1, count))
        ticks = sorted(points)
        seconds = [0.0]
        rates = []
        for i, tick in enumerate(ticks):
            if i+1 < len(ticks):
                dt = ticks[i+1]-tick
                us = round((clock.beat_to_sec(ticks[i+1]/tpq)-seconds[i])*1e6*tpq/dt)
            else:
                us = round(60_000_000 / clock.pts[-1][1])
            us = max(1, min(0xffffff, us))
            cond.meta(tick, 0x51, us.to_bytes(3, 'big'))
            rates.append(us / (1e6*tpq))
            if i+1 < len(ticks):
                seconds.append(seconds[i]+dt*rates[i])
        cond.meta(0, 0x58, bytes([ts_num, max(1, int(round(math.log2(ts_den)))), 24, 8]))
        tracks_out.append(cond.build_track())

    def sec_to_ref_tick(sec):
        return round(sec * ref_bpm / 60.0 * tpq)

    def performed_tick(sec):
        if fixed_channel is not None or for_soundfont:
            return sec_to_ref_tick(sec)
        i = max(0, bisect_right(seconds, sec)-1)
        return ticks[i] + round((sec-seconds[i])/rates[i])

    for ti, tr in enumerate(score.get("tracks", [])):
        notes = tr.get("_compiled_notes", [])
        if not notes and not tr.get("drums"):
            continue
        el = _EventList()
        is_drum = tr.get("_is_drum", False)
        if fixed_channel is not None:
            ch = fixed_channel
        else:
            ch = 9 if is_drum else min(15, (ti % 15) if ti < 9 else (ti % 15 + 1 if ti >= 9 else 0))
            # Avoid channel 9 for non-drums in full export
            if not is_drum and ch == 9:
                ch = 11
        program = int(tr.get("program", 0))
        bank = int(tr.get("bank", 128 if is_drum else 0))
        if for_soundfont or fixed_channel is not None:
            el.program(0, ch, program, bank)
            el.cc(0, ch, 7, 110)
            el.cc(0, ch, 10, 64)
        else:
            el.program(0, ch, program, bank)
            el.cc(0, ch, 7, int(max(20, min(127, 100 + tr.get("gain_db", 0) * 1.5))))
            pan_val = int(round((tr.get("pan", 0.0) * 0.5 + 0.5) * 127))
            el.cc(0, ch, 10, max(0, min(127, pan_val)))
            el.cc(0, ch, 91, int(max(0, min(127, tr.get("reverb", 0.2) * 90))))
        # Always emit tempo meta so single-track FluidSynth renders honor ref_bpm (never default 120 BPM)
        if fixed_channel is not None or for_soundfont:
            el.meta(0, 0x51, int(round(60_000_000 / ref_bpm)).to_bytes(3, "big"), priority=0)
        name_bytes = str(tr.get("name", f"Track {ti+1}")).encode("utf-8")[:100]
        el.meta(0, 0x03, name_bytes)

        max_bend = 2.0
        for n in notes:
            b = abs(float(n.get("bend", 0.0)))
            if "slide_to" in n:
                b = max(b, abs(note_to_midi(n["slide_to"]) - n["midi"]))
            max_bend = max(max_bend, b)
        bend_range = max(2, int(math.ceil(max_bend)))
        el.cc(0, ch, 101, 0)
        el.cc(0, ch, 100, 0)
        el.cc(0, ch, 6, min(48, bend_range))
        el.cc(0, ch, 38, 0)

        # Sustain pedal intervals in seconds
        for ped in tr.get("_sustain_secs", []):
            t0s, t1s = ped[0], ped[1]
            if fixed_channel is not None or for_soundfont:
                t0_tick, t1_tick = sec_to_ref_tick(t0s), sec_to_ref_tick(t1s)
            else:
                t0_tick, t1_tick = round(ped[2] * tpq), round(ped[3] * tpq)
            el.cc(t0_tick, ch, 64, 127)
            el.cc(t1_tick, ch, 64, 0)

        for n in notes:
            pitch = int(n["midi"])
            vel = max(1, min(127, int(round(n.get("vel", 0.8) * 127))))
            t0s = float(n.get("sec", 0.0))
            durs = float(n.get("sec_dur", 0.5))
            if 'sec' in n and 'sec_dur' in n:
                t0_tick = performed_tick(t0s)
                t1_tick = max(t0_tick + 1, performed_tick(t0s + durs))
            else:
                t0_tick = round(n["t"] * tpq)
                t1_tick = max(t0_tick + 1, round((n["t"] + n["dur"]) * tpq))
            el.add(t0_tick, bytes([0x90 | (ch & 0xF), pitch, vel]), priority=2)
            el.add(t1_tick, bytes([0x80 | (ch & 0xF), pitch, 0]), priority=1)
            bend = float(n.get("bend", 0.0))
            portion = float(n.get("bend_portion", 0.4))
            if "slide_to" in n:
                bend = float(note_to_midi(n["slide_to"]) - pitch)
                portion = float(n.get("slide_portion", 0.6))
            if abs(bend) > 0.01 and not is_drum:
                t0_rb = t0_tick / tpq
                dur_rb = max(0, t1_tick - t0_tick - 1) / tpq
                _emit_pitch_curve(el, ch, t0_rb, dur_rb * min(1.0, max(0.05, portion)), 0.0, bend, bend_range, ref_bpm, tpq)
                el.pitch_bend(t1_tick, ch, 8192)
            # Gentle vibrato via pitch wheel for sustained synth/lead notes when requested
            vib = n.get("vibrato")
            if vib and not is_drum and isinstance(vib, (int, float)) and vib > 0.02 and durs > 0.45:
                n_v = min(160, int(durs / 0.025))
                base_t_sec = t0s
                dur_sec_v = durs
                el.pitch_bend(t1_tick, ch, 8192)
                for k in range(1, n_v + 1):
                    dt = k * (dur_sec_v * 0.85) / n_v
                    depth = float(vib) * 0.28 * min(1.0, (dt - 0.15) / 0.3) if dt > 0.15 else 0.0
                    tick = performed_tick(base_t_sec + dt)
                    if abs(bend) > 0.01 and dt < durs * portion:
                        continue
                    semis = bend + depth * math.sin(2 * math.pi * 5.4 * dt)
                    val = 8192 + int(round(max(-1.0, min(1.0, semis / bend_range)) * 8191))
                    el.pitch_bend(tick, ch, val)
        # Reset pitch wheel at end of track
        last_tick = max((e[0] for e in el.events), default=0)
        el.pitch_bend(last_tick + tpq // 4, ch, 8192)
        # Pad EOT with tail beats so FluidSynth renders full release/decay tail
        if fixed_channel is not None or for_soundfont:
            total_beats = float(score.get("_total_beats_with_tail", score.get("beats", 64) + 8))
            end_tick = max(last_tick + sec_to_ref_tick(float(score.get('_tail_pad_sec', 4.0))),
                           round(total_beats * tpq))
            # Ensure EOT beyond last event
            end_tick = max(end_tick, (el.events[-1][0] if el.events else 0) + 1)
        else:
            end_tick = round((float(score.get("_total_beats", 64)) + 1.0) * tpq)
        el.meta(end_tick, 0x01, b"End")
        tracks_out.append(el.build_track())

    header = b"MThd" + struct.pack(">IHHH", 6, 1 if len(tracks_out) > 1 else 0, len(tracks_out), tpq)
    path.write_bytes(header + b"".join(tracks_out))
    return path


# ---------------- MIDI Reader (import) ----------------

def _read_vlq(data: bytes, pos: int):
    val = 0
    for _ in range(4):
        b = data[pos]
        pos += 1
        val = (val << 7) | (b & 0x7F)
        if not (b & 0x80):
            return val, pos
    raise ValueError("Malformed VLQ in MIDI file")


def read_midi(path: str | Path, key_hint: str = "C major", bpm_fallback: float = 120.0) -> dict:
    """Parse MIDI format 0/1 into an ai-music-studio score JSON dict (beat-based timings)."""
    raw = Path(path).read_bytes()
    if raw[:4] != b"MThd":
        raise ValueError("Not a Standard MIDI File (missing MThd header)")
    hdr_len, fmt, ntrks, division = struct.unpack(">IHHH", raw[4:14])
    pos = 8 + hdr_len
    tpq = division if division < 0x8000 else 480
    tracks_parsed = []
    global_tempos = []  # collected from 0x51 events; fallback added after scan if none
    time_sig = [4, 4]

    for _ti in range(ntrks):
        while pos < len(raw) and raw[pos:pos + 4] != b"MTrk":
            pos += 1
        if pos >= len(raw):
            break
        length = struct.unpack(">I", raw[pos + 4:pos + 8])[0]
        data = raw[pos + 8:pos + 8 + length]
        pos += 8 + length
        p = 0
        abs_tick = 0
        running = None
        name = f"Track {len(tracks_parsed) + 1}"
        prog_by_ch = {}
        chan_msgs = []  # (abs_tick, ch, type, a, b)
        while p < len(data):
            delta, p = _read_vlq(data, p)
            abs_tick += delta
            if p >= len(data):
                break
            first = data[p]
            if first == 0xFF:
                mt = data[p + 1]
                ln, np_ = _read_vlq(data, p + 2)
                payload = data[np_:np_ + ln]
                p = np_ + ln
                if mt == 0x03 and payload:
                    name = payload.decode("utf-8", errors="ignore").strip("\x00") or name
                elif mt == 0x51 and len(payload) == 3:
                    us = int.from_bytes(payload, "big")
                    if us > 0:
                        global_tempos.append((abs_tick, us))
                elif mt == 0x58 and len(payload) >= 2:
                    time_sig = [payload[0], 2 ** payload[1]]
                elif mt == 0x2F:
                    break
            elif first in (0xF0, 0xF7):
                ln, np_ = _read_vlq(data, p + 1)
                p = np_ + ln
            else:
                if first & 0x80:
                    status = first
                    p += 1
                    running = status
                else:
                    if running is None:
                        break
                    status = running
                hi = status & 0xF0
                ch = status & 0x0F
                if hi in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
                    a, b = data[p], data[p + 1]
                    p += 2
                    chan_msgs.append((abs_tick, ch, hi, a, b))
                    if hi == 0xB0:
                        pass
                elif hi in (0xC0, 0xD0):
                    a = data[p]
                    p += 1
                    chan_msgs.append((abs_tick, ch, hi, a, 0))
                    if hi == 0xC0:
                        prog_by_ch[ch] = a
        tracks_parsed.append({"name": name, "msgs": chan_msgs, "progs": prog_by_ch})

    # Tempo map in beats (only synthesize fallback BPM if file has no tempo meta at all)
    if not global_tempos:
        global_tempos = [(0, int(round(60_000_000.0 / bpm_fallback)))]
    global_tempos.sort(key=lambda x: x[0])
    tempo_map = []
    seen_t = set()
    for tick, us in global_tempos:
        b = round(tick / tpq, 6)
        if b in seen_t:
            continue
        seen_t.add(b)
        tempo_map.append({"t": b, "bpm": round(60_000_000.0 / us, 3)})
    base_bpm = next((float(tm["bpm"]) for tm in tempo_map if tm["t"] == 0), float(tempo_map[0]["bpm"]) if tempo_map else bpm_fallback)
    extra_tempos = [tm for tm in tempo_map if tm["t"] > 0]

    # Program -> preset name lookup
    prog_to_preset = {}
    for k, v in INSTRUMENTS.items():
        prog_to_preset.setdefault(v["program"], k)
    gm_note_to_drum = {}
    for k, (gm, _, _) in DRUM_VOICES.items():
        gm_note_to_drum.setdefault(gm, k)

    out_tracks = []
    for tp in tracks_parsed:
        # Split notes by channel (a single MIDI track can host multiple instruments)
        by_ch = {}
        active = {}
        for tick, ch, hi, a, b in sorted(tp["msgs"], key=lambda x: (x[0], 0 if x[2] == 0x80 or (x[2] == 0x90 and x[4] == 0) else 1)):
            key = (ch, a)
            if hi == 0x90 and b > 0:
                active.setdefault(key, deque()).append((tick, b))
            elif hi == 0x80 or (hi == 0x90 and b == 0):
                q = active.get(key)
                if q and len(q) > 0:
                    st, vel = q.popleft()
                    dur_t = max(1, tick - st)
                    by_ch.setdefault(ch, []).append({"t": round(st / tpq, 6), "dur": round(dur_t / tpq, 6),
                                                    "midi": a, "vel": round(vel / 127.0, 3)})
            elif hi == 0xB0 and a == 123:  # all notes off
                for (c2, p2), q in list(active.items()):
                    if c2 == ch:
                        while q:
                            st, vel = q.popleft()
                            dur_t = max(1, tick - st)
                            by_ch.setdefault(ch, []).append({"t": round(st / tpq, 6), "dur": round(dur_t / tpq, 6),
                                                            "midi": p2, "vel": round(vel / 127.0, 3)})
        # Flush hanging notes at last tick
        last_tick = max((m[0] for m in tp["msgs"]), default=tpq * 4)
        for (ch, a), q in active.items():
            while q:
                st, vel = q.popleft()
                by_ch.setdefault(ch, []).append({"t": round(st / tpq, 6), "dur": round(max(1, last_tick - st) / tpq, 6),
                                                "midi": a, "vel": round(vel / 127.0, 3)})
        for ch, evs in sorted(by_ch.items()):
            if not evs:
                continue
            prog = tp["progs"].get(ch, 0)
            if ch == 9:
                dnotes = []
                for e in evs:
                    dn = gm_note_to_drum.get(e["midi"], str(e["midi"]))
                    dnotes.append({"t": e["t"], "drum": dn, "vel": e["vel"]})
                kit_map = {0: "drumkit.standard", 8: "drumkit.room", 16: "drumkit.power", 24: "drumkit.electronic",
                           25: "drumkit.tr808", 32: "drumkit.jazz", 40: "drumkit.brush", 48: "drumkit.orchestral"}
                out_tracks.append({"name": tp["name"] if len(by_ch) == 1 else f"{tp['name']} Drums",
                                   "instrument": "drumkit.standard", "kit": kit_map.get(prog, "drumkit.standard"),
                                   "drum_notes": dnotes})
            else:
                preset = prog_to_preset.get(prog, "piano.grand")
                nlist = [{"t": e["t"], "dur": e["dur"], "note": e["midi"], "vel": e["vel"]} for e in sorted(evs, key=lambda x: x["t"])]
                out_tracks.append({"name": f"{tp['name']}" + (f" (ch{ch + 1})" if len(by_ch) > 1 else ""),
                                   "instrument": preset, "notes": nlist})
    score = {
        "title": Path(path).stem + " (MIDI import)",
        "expressive": False, "auto_balance": False,
        "bpm": round(base_bpm, 3),
        "time_signature": time_sig,
        "key": key_hint,
        "tracks": out_tracks,
    }
    if extra_tempos:
        score["tempo_map"] = extra_tempos
    return score
