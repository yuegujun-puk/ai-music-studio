"""Ergonomic Python composition builder for AI agents writing arrangement scripts."""
from __future__ import annotations

import json
from pathlib import Path

from .theory import (note_to_midi, duration_beats, roman_to_chord, guitar_voicing, motif_transform,
                     arpeggiate, chord_notes, snap_to_scale, colorize_chord, bassline_from_chords,
                     _resolve_chord_symbols)
from .compiler import time_beats, parse_pattern_map


class TrackBuilder:
    def __init__(self, project: "Project", track_dict: dict):
        self.p = project
        self.d = track_dict
        self.cursor = 0.0  # in beats

    def at(self, bar: float) -> "TrackBuilder":
        """Move cursor to bar index (1-based bar 1 = beat 0)."""
        self.cursor = (bar - 1) * self.p.bpb
        return self

    def advance(self, bars: float = 1.0) -> "TrackBuilder":
        self.cursor += bars * self.p.bpb
        return self

    def notes(self, items: list, start=None) -> "TrackBuilder":
        """Add note dicts. If start is None, 't' is an absolute beat position; if start is given, 't' is relative to start."""
        base = time_beats(start, self.p.bpb) if start is not None else None
        lst = self.d.setdefault("notes", [])
        for it in items:
            if isinstance(it, dict):
                d = dict(it)
                if base is not None:
                    d["t"] = base + time_beats(d.get("t", 0), self.p.bpb)
                else:
                    d["t"] = time_beats(d["t"], self.p.bpb) if "t" in d else self.cursor
                if "drum" in d:
                    self.d.setdefault("drum_notes", []).append(d)
                else:
                    lst.append(d)
            else:
                b0 = base if base is not None else self.cursor
                lst.append({"t": b0 + float(it[0]), "dur": it[1], "note": it[2], **({"vel": it[3]} if len(it) > 3 else {})})
        return self

    def melody(self, seq: list, start=None, dur=0.5, vel: float = 0.8, octave: int = 4, quantize_scale: bool = False) -> "TrackBuilder":
        """Write a melody from pitch strings/MIDI ints or (pitch, dur) tuples or 'r'/None rests.
        Advances internal cursor so multiple melody() calls chain naturally!
        """
        pos = self.cursor if start is None else time_beats(start, self.p.bpb)
        out = self.d.setdefault("notes", [])
        for item in seq:
            if isinstance(item, (list, tuple)):
                p, d = item[0], time_beats(item[1], self.p.bpb)
            else:
                p, d = item, time_beats(dur, self.p.bpb)
            if p is not None and str(p).lower() not in ("r", "rest"):
                midi = note_to_midi(p, default_octave=octave)
                if quantize_scale and self.p.key:
                    midi = snap_to_scale(midi, self.p.key)
                out.append({"t": round(pos, 6), "dur": d, "note": midi, "vel": vel})
            pos += d
        self.cursor = pos
        return self

    def chords(self, chord_list: list, start=None, dur=None, repeat: int = 1, roman: bool = False,
               voicing: str | None = None, octave: int | None = None, vel: float | None = None,
               strum=None, position: int | None = None, gap: float = 0.0, **extra) -> "TrackBuilder":
        """Add chord blocks spaced by dur (default 1 bar). roman=True converts roman numerals in score key."""
        pos = self.cursor if start is None else time_beats(start, self.p.bpb)
        step_b = time_beats(dur, self.p.bpb) if dur is not None else self.p.bpb
        out = self.d.setdefault("chords", [])
        for r in range(repeat):
            for c in chord_list:
                sym = roman_to_chord(c, self.p.key, octave=octave or 3) if roman else c
                entry = {"t": round(pos, 6), "dur": max(0.05, step_b - gap), "chord": sym}
                if voicing: entry["voicing"] = voicing
                if octave is not None: entry["octave"] = octave
                if vel is not None: entry["vel"] = vel
                if strum is not None: entry["strum"] = strum
                if position is not None: entry["position"] = position
                entry.update(extra)
                out.append(entry)
                pos += step_b
        self.cursor = pos
        return self

    def roman(self, romans: list, start=None, dur=None, repeat: int = 1, **kw) -> "TrackBuilder":
        return self.chords(romans, start=start, dur=dur, repeat=repeat, roman=True, **kw)

    def progression(self, source, start=None, dur=None, repeat: int = 1, color: bool = False,
                    color_style: str = "anime", roman: bool = False, octave: int | None = 3,
                    voicing: str | None = "open", vel: float | None = 0.7, strum=None,
                    arp=None, **extra) -> "TrackBuilder":
        """Add a harmonic progression by named preset ('royal_road', 'hope_lift', '王道', ...),
        list of roman numerals, or list of explicit chord symbols.
        color=True upgrades plain triads via theory.colorize_chord (anime/lush/jazz).
        arp (str or dict, e.g. 'updown' or {'pattern':'up','step':0.25,'octaves':2}) sets track-level arpeggiator
        so put arpeggiated parts on their own dedicated track. Inherits compiler smooth voice_lead by default.
        """
        chord_syms = _resolve_chord_symbols(source, self.p.key, color=color, color_style=color_style)
        step_b = time_beats(dur, self.p.bpb) if dur is not None else self.p.bpb
        self.chords(chord_syms, start=start, dur=step_b, repeat=repeat, roman=False,
                    voicing=voicing, octave=octave, vel=vel, strum=strum, **extra)
        self._apply_arp(arp)
        return self

    def _apply_arp(self, arp):
        if arp:
            self.d["arp"] = arp if isinstance(arp, dict) else {"pattern": str(arp)}
        return self

    def bassline(self, source, start=None, dur=None, repeat: int = 1, style: str = "root5",
                 octave: int = 2, vel: float = 0.85) -> "TrackBuilder":
        """Generate a bassline following a progression (named preset, roman numerals, or chord symbols).
        style: whole / root5 / octave / gallop / walking / tumbao. Writes to track 'notes' and advances cursor.
        """
        step_b = time_beats(dur, self.p.bpb) if dur is not None else self.p.bpb
        t0 = self.cursor if start is None else time_beats(start, self.p.bpb)
        seq = bassline_from_chords(source, key=self.p.key, dur=step_b, start=t0,
                                   repeat=repeat, style=style, octave=octave, vel=vel)
        self.d.setdefault("notes", []).extend(seq)
        n_chords = max(1, len(_resolve_chord_symbols(source, self.p.key)))
        self.cursor = t0 + repeat * n_chords * step_b
        return self

    def pattern(self, pattern, start=None, repeat: int = 1, step: float = 0.25, vel_scale: float = 1.0, **kw) -> "TrackBuilder":
        t_b = self.cursor if start is None else time_beats(start, self.p.bpb)
        out = self.d.setdefault("drums", [])
        out.append({"t": round(t_b, 6), "pattern": pattern, "repeat": repeat, "step": step, "vel_scale": vel_scale, **kw})
        # Advance cursor by pattern duration for chaining convenience
        longest = max((len(s) for vals in parse_pattern_map(pattern).values() for s in vals), default=16)
        self.cursor = t_b + repeat * int(kw.get('cycle_steps', longest)) * step
        return self

    def fill(self, pattern, bar: float, step: float = 0.25, **kw) -> "TrackBuilder":
        t_b = (bar - 1) * self.p.bpb
        self.pattern(pattern, start=t_b, repeat=1, step=step, **kw)
        return self

    def guitar_riff(self, chord: str, pattern: str, start=None, repeat: int = 1, step: float = 0.25,
                    position: int | None = None, style: str = "power", strum: float = 0.004) -> "TrackBuilder":
        """Write palm-muted guitar riff. X = open ringing accent, x = palm mute, + = light palm mute, . = rest."""
        t0 = self.cursor if start is None else time_beats(start, self.p.bpb)
        pos = position if position is not None else int(self.d.get("position", 3))
        voicing = list(guitar_voicing(chord, position=pos, style=style))
        out = self.d.setdefault("notes", [])
        pat_clean = pattern.replace(" ", "").replace("/", "")
        for r in range(repeat):
            for i, ch in enumerate(pat_clean):
                t_b = t0 + (r * len(pat_clean) + i) * step
                if ch in ("X", "x", "+"):
                    if ch == "X":
                        dur = step * 3.8
                        v, pm = 0.98, False
                    elif ch == "x":
                        dur = step * 0.85
                        v, pm = 0.86, True
                    else:
                        dur = step * 0.7
                        v, pm = 0.6, True
                    for j, n in enumerate(voicing):
                        sec_off = j * strum
                        # Convert tiny strum seconds into beat offset via local bpm approximation
                        b_off = sec_off * self.p.bpm / 60.0
                        out.append({"t": round(t_b + b_off, 6), "dur": round(max(0.03, dur - b_off), 4),
                                    "note": n, "vel": round(v * (1 - j * 0.02), 3),
                                    **({"palm_mute": True} if pm else {})})
        self.cursor = t0 + repeat * len(pat_clean) * step
        return self

    def sustain(self, start_bar: float, bars: float) -> "TrackBuilder":
        t0 = (start_bar - 1) * self.p.bpb
        self.d.setdefault("sustain", []).append({"t": t0, "dur": bars * self.p.bpb})
        return self


class Project:
    """Compose a complete multi-instrument instrumental in Python, then export to score JSON.

    Example:
        p = Project("Neon Sky", bpm=110, key="F minor")
        p.track("Keys", "ep.rhodes").roman(["i", "VI", "VII", "v"], dur=4, repeat=4, strum=0.03)
        p.track("Drums", kit="lofi").pattern({"kick": "x...x...", "snare": "....x..."}, repeat=32)
    """

    def __init__(self, title: str, bpm: float = 120, key: str = "C major", time_signature=(4, 4),
                 style: str = "", seed: int = 42, **master_kwargs):
        self.title = title
        self.bpm = float(bpm)
        self.key = key
        self.ts = list(time_signature)
        self.bpb = self.ts[0] * 4.0 / self.ts[1]
        self.style = style
        self.seed = seed
        self.performance = {k: master_kwargs.pop(k) for k in ('expressive', 'auto_balance', 'swing', 'humanize')
                            if k in master_kwargs}
        self.master = dict(master_kwargs)
        self._tracks = []
        self._sections = []
        self.tempo_map = []

    def track(self, name: str, instrument: str = "piano.grand", kit: str | None = None, **kwargs) -> TrackBuilder:
        td = {"name": name, "instrument": instrument or ("drumkit.custom" if kit else "piano.grand")}
        if kit is not None:
            td["kit"] = kit
        td.update(kwargs)
        self._tracks.append(td)
        return TrackBuilder(self, td)

    def drums(self, name: str = "Drums", kit: str = "drumkit.standard", **kwargs) -> TrackBuilder:
        return self.track(name, "drumkit.custom", kit=kit, **kwargs)

    def section(self, name: str, bars: float) -> "Project":
        self._sections.append({"name": name, "bars": bars})
        return self

    def tempo_change(self, beat: float, bpm: float, ramp: bool = False) -> "Project":
        self.tempo_map.append({"t": beat, "bpm": bpm, "ramp": ramp})
        return self

    def to_dict(self) -> dict:
        d = {
            "title": self.title, "bpm": self.bpm, "key": self.key,
            "time_signature": self.ts, "seed": self.seed, "tracks": self._tracks,
        }
        d.update(self.performance)
        if self.style:
            d["style"] = self.style
        if self.master:
            d["master"] = self.master
        if self._sections:
            d["sections"] = self._sections
        if self.tempo_map:
            d["tempo_map"] = self.tempo_map
        return d

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return p
