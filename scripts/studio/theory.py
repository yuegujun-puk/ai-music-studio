"""Music theory utilities for AI composition: pitches, durations, chords, roman numerals, voicings, motifs."""
from __future__ import annotations

import math
import random
import re
from functools import lru_cache

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
PC_MAP = {
    "C": 0, "B#": 0, "D": 2, "E": 4, "F": 5, "E#": 5, "G": 7, "A": 9, "B": 11,
    "C#": 1, "DB": 1, "D#": 3, "EB": 3, "F#": 6, "GB": 6, "G#": 8, "AB": 8, "A#": 10, "BB": 10,
    "CB": 11,
}
_NOTE_RE = re.compile(r"^([A-Ga-g])([#♯b♭-]?)(-?\d+)$")
_ROOT_RE = re.compile(r"^([A-Ga-g])([#♯b♭]?)(.*)$")


_PC_BY_KEY = {
    "C": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3, "E": 4, "FB": 4,
    "E#": 5, "F": 5, "F#": 6, "GB": 6, "G": 7, "G#": 8, "AB": 8, "A": 9,
    "A#": 10, "BB": 10, "B": 11, "CB": 11, "B#": 0,
}


def _letter_acc_pc(letter: str, acc: str) -> int:
    acc = acc.replace("♯", "#").replace("♭", "b")
    k = letter.upper() + ("#" if acc == "#" else ("B" if acc.lower() == "b" else ""))
    if k not in _PC_BY_KEY:
        raise ValueError(f"Invalid pitch class: {letter}{acc}")
    return _PC_BY_KEY[k]


def pitch_class(s: str) -> int:
    m = re.match(r"^\s*([A-Ga-g])([#♯b♭]?)\s*$", s)
    if not m:
        raise ValueError(f"Invalid pitch class: {s!r}")
    return _letter_acc_pc(m.group(1), m.group(2))


def note_to_midi(note, default_octave: int = 4) -> int:
    """Convert note name (C4 = middle C = 60) or int MIDI pitch to MIDI number."""
    if isinstance(note, (int, float)) and not isinstance(note, bool):
        midi = int(round(note))
    else:
        s = str(note).strip().replace("♯", "#").replace("♭", "b")
        m = _NOTE_RE.match(s)
        if m:
            pc = _letter_acc_pc(m.group(1), m.group(2))
            midi = (int(m.group(3)) + 1) * 12 + pc
        else:
            m2 = re.match(r"^([A-Ga-g])([#b]?)$", s)
            if not m2:
                raise ValueError(f"Invalid pitch name: {note!r}")
            midi = (default_octave + 1) * 12 + _letter_acc_pc(m2.group(1), m2.group(2))
    if not 0 <= midi <= 127:
        raise ValueError(f"MIDI pitch out of range 0..127: {note!r} -> {midi}")
    return midi


def midi_to_note(midi: int, prefer_flat: bool = False) -> str:
    flats = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
    names = flats if prefer_flat else NOTE_NAMES
    midi = int(round(midi))
    return f"{names[midi % 12]}{midi // 12 - 1}"


_DUR_NAMES = {"w": 4.0, "h": 2.0, "q": 1.0, "e": 0.5, "s": 0.25, "t": 1 / 6, "dq": 1.5, "de": 0.75, "ds": 0.375, "dh": 3.0}


def duration_beats(dur, beats_per_bar: float = 4.0) -> float:
    """Numeric dur = quarter-note beats. String '1/4' = quarter note (1 beat); '1/8'=0.5, '1/16'=0.25.
    Suffix '.' means dotted ('1/8.' = 0.75). Names q/e/s/h/w supported. '2b' = 2 beats, '1bar' = one bar.
    """
    if isinstance(dur, (int, float)) and not isinstance(dur, bool):
        if dur <= 0:
            raise ValueError(f"Duration must be positive, got {dur}")
        return float(dur)
    s = str(dur).strip().lower()
    if s in _DUR_NAMES:
        return _DUR_NAMES[s]
    if s.endswith("bar"):
        return float(s[:-3]) * beats_per_bar
    if s.endswith("b") and s[:-1].replace(".", "", 1).isdigit():
        return float(s[:-1])
    dotted = s.endswith(".")
    if dotted:
        s = s[:-1]
    if "/" in s:
        num, den = s.split("/", 1)
        val = float(num) / float(den) * 4.0
    else:
        val = float(s)
    if dotted:
        val *= 1.5
    if val <= 0:
        raise ValueError(f"Invalid duration: {dur!r}")
    return val


CHORD_QUALITIES = {
    "": [0, 4, 7], "maj": [0, 4, 7], "M": [0, 4, 7],
    "m": [0, 3, 7], "min": [0, 3, 7], "-": [0, 3, 7],
    "5": [0, 7], "power": [0, 7],
    "sus2": [0, 2, 7], "sus4": [0, 5, 7], "sus": [0, 5, 7],
    "dim": [0, 3, 6], "°": [0, 3, 6], "dim7": [0, 3, 6, 9], "°7": [0, 3, 6, 9],
    "aug": [0, 4, 8], "+": [0, 4, 8], "aug7": [0, 4, 8, 10],
    "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9], "6/9": [0, 4, 7, 9, 14], "69": [0, 4, 7, 9, 14],
    "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10], "min7": [0, 3, 7, 10],
    "maj7": [0, 4, 7, 11], "M7": [0, 4, 7, 11], "Δ": [0, 4, 7, 11], "Δ7": [0, 4, 7, 11], "ma7": [0, 4, 7, 11],
    "7sus4": [0, 5, 7, 10], "7sus2": [0, 2, 7, 10], "7sus": [0, 5, 7, 10],
    "add9": [0, 4, 7, 14], "madd9": [0, 3, 7, 14], "add11": [0, 4, 7, 17],
    "9": [0, 4, 7, 10, 14], "m9": [0, 3, 7, 10, 14], "maj9": [0, 4, 7, 11, 14], "M9": [0, 4, 7, 11, 14],
    "11": [0, 4, 7, 10, 14, 17], "m11": [0, 3, 7, 10, 14, 17], "maj11": [0, 4, 7, 11, 14, 17],
    "13": [0, 4, 7, 10, 14, 21], "m13": [0, 3, 7, 10, 14, 21], "maj13": [0, 4, 7, 11, 14, 21],
    "7b9": [0, 4, 7, 10, 13], "7#9": [0, 4, 7, 10, 15], "7b5": [0, 4, 6, 10], "7#5": [0, 4, 8, 10],
    "7#11": [0, 4, 7, 10, 18], "7b9sus4": [0, 5, 7, 10, 13], "13sus4": [0, 5, 7, 10, 14, 21],
    "m7b5": [0, 3, 6, 10], "ø": [0, 3, 6, 10], "ø7": [0, 3, 6, 10], "m7b5b9": [0, 3, 6, 10, 13],
    "m9b5": [0, 3, 6, 10, 14], "maj7b5": [0, 4, 6, 11], "maj7#5": [0, 4, 8, 11], "maj7#11": [0, 4, 7, 11, 18],
    "alt": [0, 4, 6, 10, 13, 15],
}


@lru_cache(maxsize=4096)
def parse_chord(chord: str):
    """Return (root_pc, intervals list of semitones, slash_bass_pc or None)."""
    s = str(chord).strip().replace("♯", "#").replace("♭", "b").replace("MIN", "min")
    slash_bass = None
    if "/" in s and not s.endswith("6/9"):
        left, right = s.split("/", 1)
        if left.endswith("6/9"):
            left = left + "/9"
        # Distinguish 6/9 suffix from slash bass
        if "/" in left and not left.endswith("6"):
            pass
        if right.strip().upper() in PC_MAP or re.match(r"^[A-Ga-g][#b]?$", right.strip()):
            m_b = re.match(r"^([A-Ga-g][#b]?)$", right.strip())
            if m_b:
                rn = m_b.group(1)
                flats = {"Cb": 11, "Db": 1, "Eb": 3, "Gb": 6, "Ab": 8, "Bb": 10}
                sharps = {"C#": 1, "D#": 3, "F#": 6, "G#": 8, "A#": 10}
                slash_bass = _letter_acc_pc(rn[0], rn[1] if len(rn) > 1 else "")
                s = left
    # Handle 6/9 explicitly before generic slash parsing
    m = _ROOT_RE.match(s)
    if not m:
        raise ValueError(f"Invalid chord symbol: {chord!r}")
    letter, acc, qual = m.group(1).upper(), m.group(2).replace("♯", "#"), m.group(3)
    root_pc = _letter_acc_pc(letter, acc)
    qual = qual.strip()
    # Normalize case-insensitive common forms while keeping M maj distinctions
    if qual in CHORD_QUALITIES:
        intervals = CHORD_QUALITIES[qual]
    else:
        q_low = qual.lower()
        lookup = {
            "maj7": "maj7", "min7": "m7", "maj9": "maj9", "min9": "m9", "maj11": "maj11",
            "min11": "m11", "maj13": "maj13", "min13": "m13", "dim": "dim", "dim7": "dim7",
            "aug": "aug", "sus4": "sus4", "sus2": "sus2", "add9": "add9", "madd9": "madd9",
            "7sus4": "7sus4", "m7b5": "m7b5", "7b9": "7b9", "7#9": "7#9",
        }
        if q_low in lookup and lookup[q_low] in CHORD_QUALITIES:
            intervals = CHORD_QUALITIES[lookup[q_low]]
        else:
            raise ValueError(f"Unsupported chord quality in {chord!r} (quality='{qual}')")
    return root_pc, list(intervals), slash_bass


SCALE_INTERVALS = {
    "major": [0, 2, 4, 5, 7, 9, 11], "ionian": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10], "natural_minor": [0, 2, 3, 5, 7, 8, 10], "aeolian": [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
    "melodic_minor": [0, 2, 3, 5, 7, 9, 11],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "locrian": [0, 1, 3, 5, 6, 8, 10],
    "pentatonic": [0, 2, 4, 7, 9], "major_pentatonic": [0, 2, 4, 7, 9],
    "minor_pentatonic": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "hirajoshi": [0, 2, 3, 7, 8],
    "in_sen": [0, 1, 5, 7, 10],
    "yo": [0, 2, 5, 7, 9],
    "wholetone": [0, 2, 4, 6, 8, 10],
    "chromatic": list(range(12)),
}


def parse_key(key: str):
    """'D minor' -> (root_pc, scale_name, scale_intervals)."""
    s = (key or "C major").strip().lower().replace("♯", "#").replace("♭", "b")
    parts = s.split()
    root_part = parts[0]
    flats = {"cb": 11, "db": 1, "eb": 3, "gb": 6, "ab": 8, "bb": 10}
    sharps = {"c#": 1, "d#": 3, "f#": 6, "g#": 8, "a#": 10}
    rl = root_part.lower()
    root_pc = sharps.get(rl, flats.get(rl))
    if root_pc is None:
        root_pc = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}[rl]
    mode = " ".join(parts[1:]) if len(parts) > 1 else "major"
    mode_map = {"m": "minor", "min": "minor", "maj": "major", "ionian": "major", "aeolian": "minor"}
    mode = mode_map.get(mode, mode)
    if mode not in SCALE_INTERVALS:
        raise ValueError(f"Unknown scale/mode '{mode}'. Available: {sorted(SCALE_INTERVALS)}")
    return root_pc, mode, SCALE_INTERVALS[mode]


_ROMAN_RE = re.compile(r"^(b|#)?(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)$")
_ROMAN_BASE_MAJOR = {"I": 0, "II": 2, "III": 4, "IV": 5, "V": 7, "VI": 9, "VII": 11}


def roman_to_chord(roman: str, key: str = "C major", octave: int = 4) -> str:
    """Convert roman numeral (e.g. 'i', 'V7', 'bVI', 'VImaj7', 'iiø7', 'V/V') to a chord symbol.
    In minor keys bare numerals use natural-minor degree roots, while explicit b/# prefixes reference
    the parallel major scale degrees so both 'VI' and 'bVI' resolve to b6 in minor keys.
    """
    root_pc, mode, scale = parse_key(key)
    s = roman.strip()
    if "/" in s:
        left, right = s.split("/", 1)
        # Secondary dominant/function or chord with roman inversion: treat right as secondary tonic
        r_root_name = re.sub(r"-?\d+$", "", midi_to_note((root_pc + _roman_offset(right, scale, mode)) % 12))
        return roman_to_chord(f"{left}", f"{r_root_name} major", octave)
    m = _ROMAN_RE.match(s)
    if not m:
        raise ValueError(f"Invalid roman numeral: {roman!r}")
    acc, numeral, suffix = m.group(1) or "", m.group(2), m.group(3)
    offset = _roman_offset(acc + numeral, scale, mode)
    is_upper = numeral.isupper()
    # Default quality
    if suffix == "":
        if is_upper:
            qual = ""
        else:
            # degree number 1..7
            deg_num = {0: 1, 2: 2, 4: 3, 5: 4, 7: 5, 9: 6, 11: 7}[_ROMAN_BASE_MAJOR[numeral.upper()]]
            if mode in ("minor", "natural_minor", "harmonic_minor", "melodic_minor", "dorian", "phrygian") and deg_num == 2 and mode != "dorian":
                qual = "dim"
            else:
                qual = "m"
    else:
        qual = suffix
    root_name = midi_to_note((root_pc + offset) % 12, prefer_flat=("b" in (acc or "") or mode in ("minor", "natural_minor", "dorian", "phrygian") or "b" in key.lower()[:2]))
    # Convert MIDI note name root (strip octave digits) cleanly
    root_name = re.sub(r"-?\d+$", "", root_name)
    return f"{root_name}{qual}"


def _roman_offset(acc_numeral: str, scale, mode: str) -> int:
    m = re.match(r"^(b|#)?(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)$", acc_numeral.strip())
    if not m:
        raise ValueError(f"Invalid roman degree: {acc_numeral!r}")
    acc, num = m.group(1) or "", m.group(2).upper()
    major_off = _ROMAN_BASE_MAJOR[num]
    is_minor_mode = mode in ("minor", "natural_minor", "aeolian", "harmonic_minor", "melodic_minor")
    if acc:
        off = major_off + (-1 if acc == "b" else 1)
    else:
        # natural scale degree offset
        deg_idx = ["I", "II", "III", "IV", "V", "VI", "VII"].index(num)
        off = scale[deg_idx] if len(scale) == 7 else major_off
    return off % 12


def chord_notes(chord: str, octave: int = 3, voicing: str = "close", root_octave=None) -> list[int]:
    """Build MIDI pitches for a chord symbol.
    voicing: close, open, drop2, drop3, wide, power, octave, shell, rootless.
    """
    root_pc, intervals, slash_bass = parse_chord(chord)
    base = (octave + 1) * 12 + root_pc if root_octave is None else int(root_octave) + root_pc
    notes = [base + i for i in intervals]
    v = voicing.lower()
    if v == "close":
        pass
    elif v == "open":
        if len(notes) >= 3:
            notes[1] += 12
            notes.sort()
        else:
            notes.append(notes[0] + 12)
    elif v == "drop2":
        if len(notes) >= 3:
            notes[-2] -= 12
            notes.sort()
    elif v == "drop3":
        if len(notes) >= 4:
            notes[-3] -= 12
            notes.sort()
    elif v == "wide":
        notes = sorted(set(notes + [notes[0] + 12]))
    elif v == "power":
        notes = [base, base + 7]
        if len(intervals) > 2:
            notes = [base, base + 7, base + 12]
        else:
            notes = [base, base + 7]
    elif v == "octave":
        notes = [base, base + 12]
    elif v == "shell":
        third = next((i for i in intervals if i in (3, 4)), intervals[1] if len(intervals) > 1 else 3)
        seventh = next((i for i in intervals if i in (10, 11, 9)), None)
        notes = [base, base + third] + ([base + seventh] if seventh is not None else [])
    elif v == "rootless":
        notes = [base + i for i in intervals[1:]] + ([base + intervals[1] + 12] if len(intervals) >= 3 else [])
        notes.sort()
    else:
        raise ValueError(f"Unknown voicing '{voicing}'. Use close/open/drop2/drop3/wide/power/octave/shell/rootless")
    if slash_bass is not None:
        bass_midi = (base // 12 - 1) * 12 + slash_bass
        while bass_midi >= base:
            bass_midi -= 12
        notes = [bass_midi] + [n for n in notes if n != bass_midi]
    return sorted(set(int(n) for n in notes if 0 <= n <= 127))


GUITAR_TUNING = [40, 45, 50, 55, 59, 64]  # E2 A2 D3 G3 B3 E4


@lru_cache(maxsize=2048)
def guitar_voicing(chord: str, position: int = 3, max_stretch: int = 4, style: str = "full") -> tuple[int, ...]:
    """Find a playable 6-string guitar voicing near a fret position.
    position = approximate lowest fret (1..15). style: full, power, triad, shell, funky.
    Returns sorted MIDI pitches low-to-high (2..6 notes, playable on standard tuning).
    """
    root_pc, intervals, slash_bass = parse_chord(chord)
    pcs = {(root_pc + i) % 12 for i in intervals}
    pos = max(0, min(20, int(position)))
    window = range(max(0, pos - 1), min(24, pos + max_stretch + 2))

    if style == "power":
        root_midi_base = 40 + (root_pc - 4) % 12  # E string fret for root (E pc=4)
        best = None
        for r_str in (0, 1):
            open_m = GUITAR_TUNING[r_str]
            fret = (root_pc - open_m) % 12
            for cand_f in range(max(0, pos - 4), min(22, pos + 6)):
                if (open_m + cand_f - root_pc) % 12 == 0:
                    fret = cand_f
                    break
            if fret > 22:
                continue
            cand = [open_m + fret, open_m + fret + 7, open_m + fret + 12]
            score = abs(cand[0] - (40 + pos))
            if best is None or score < best[0]:
                best = (score, tuple(cand))
        return best[1]

    # Per-string candidate frets within a hand position
    candidates = []
    for s_idx, open_m in enumerate(GUITAR_TUNING):
        opts = []
        for f in window:
            m = open_m + f
            pc = m % 12
            if pc in pcs or (slash_bass is not None and pc == slash_bass and s_idx == 0):
                opts.append((f, m, pc))
        candidates.append(opts)

    # Beam search over strings with partial-shape pruning
    beams = [([], 999, -999)]
    for s_idx, s_opts in enumerate(candidates):
        new_beams = []
        for sel, lo_f, hi_f in beams:
            new_beams.append((sel, lo_f, hi_f))
            for f, m, pc in s_opts:
                nlo, nhi = min(lo_f, f), max(hi_f, f)
                if nhi - nlo <= max_stretch:
                    new_beams.append((sel + [(f, m, pc)], nlo, nhi))
        uniq = {}
        for sel, lo_f, hi_f in new_beams:
            key = tuple(x[1] for x in sel)
            avg_f = ((lo_f + hi_f) / 2.0) if sel else pos
            stretch = (hi_f - lo_f) if sel else 0
            pscore = stretch * 0.7 + abs(avg_f - (pos + max_stretch / 2)) * 0.3 - len(sel) * 0.8
            if key not in uniq or pscore < uniq[key][3]:
                uniq[key] = (sel, lo_f, hi_f, pscore)
        ranked = sorted(uniq.values(), key=lambda x: x[3])
        beams = [(sel, lo_f, hi_f) for sel, lo_f, hi_f, _ in ranked[:1800]]
    best_score = None
    best_res = None
    min_notes = 4 if style == "full" else 3
    if style == "shell":
        min_notes = 2
    target_mid = (pos + max_stretch / 2)
    for sel, lo_f, hi_f in beams:
        if len(sel) < min_notes or len(sel) > 6:
            continue
        notes = [x[1] for x in sel]
        active_pcs = {n % 12 for n in notes}
        has_third = any((root_pc + i) % 12 in active_pcs for i in intervals if i in (3, 4))
        has_root = root_pc in active_pcs
        if style != "shell" and (not has_third or not has_root):
            continue
        stretch = (hi_f - lo_f) if sel else 99
        span_pen = max(0, (notes[-1] - notes[0]) - 19) * 0.8
        fret_dist = abs((lo_f + hi_f) / 2 - target_mid)
        bass_is_root = notes[0] % 12 == root_pc
        bass_pen = 0.0 if bass_is_root else 1.2
        density_pen = max(0, len(notes) - 5) * 0.4
        score = bass_pen + stretch * 0.5 + span_pen + fret_dist * 0.2 + density_pen - len(notes) * 0.45
        if best_score is None or score < best_score:
            best_score = score
            best_res = tuple(sorted(notes))
    if best_res is None:
        # Fallback to power chord
        return guitar_voicing(chord, position, max_stretch, "power")
    return best_res


def scale_notes(key: str, octave: int = 4, octaves: int = 2) -> list[int]:
    root_pc, _, scale = parse_key(key)
    base = (octave + 1) * 12 + root_pc
    out = []
    for o in range(octaves):
        out.extend(base + o * 12 + i for i in scale)
    out.append(base + octaves * 12)
    return out


def snap_to_scale(midi: int, key: str) -> int:
    root_pc, _, scale = parse_key(key)
    pcs = sorted({(root_pc + i) % 12 for i in scale})
    pc = midi % 12
    best = min(pcs, key=lambda p: min((pc - p) % 12, (p - pc) % 12))
    diff = (pc - best) % 12
    delta = -diff if diff <= 6 else 12 - diff
    return int(midi + delta)


def motif_transform(notes: list, transpose: int = 0, invert: bool = False, retrograde: bool = False,
                    stretch: float = 1.0, duration_scale: float | None = None, octave_wrap: int = 0) -> list[dict]:
    """Transform a motif (list of note dicts or (t, dur, pitch) tuples) around its first note.
    notes items: dict {'t','dur','note',...} or tuple (t, dur, pitch).
    """
    parsed = []
    for n in notes:
        if isinstance(n, dict):
            d = dict(n)
            p = note_to_midi(d.get("note", d.get("pitch")))
            t = d.get("t", 0.0)
            dur = d.get("dur", 1.0)
            extra = {k: v for k, v in d.items() if k not in ("t", "dur", "note", "pitch")}
        else:
            t, dur, p = float(n[0]), float(n[1]), note_to_midi(n[2])
            extra = {}
        parsed.append((t, dur, p, extra))
    if not parsed:
        return []
    anchor = parsed[0][2]
    t_end = max(t for t, _, _, _ in parsed)
    seq = list(reversed(parsed)) if retrograde else parsed
    out = []
    ds = duration_scale if duration_scale is not None else stretch
    for t, dur, p, extra in seq:
        if retrograde:
            new_t = t_end - (t + dur)
        else:
            new_t = t
        new_p = p + transpose if not invert else 2 * anchor - p + transpose
        if octave_wrap:
            while new_p - anchor > octave_wrap:
                new_p -= 12
            while new_p - anchor < -octave_wrap:
                new_p += 12
        d = dict(extra)
        d.update({"t": round(new_t * stretch, 6), "dur": round(dur * ds, 6), "note": int(max(0, min(127, new_p)))})
        out.append(d)
    out.sort(key=lambda x: x["t"])
    return out


def euclidean_rhythm(pulses: int, steps: int, offset: int = 0) -> list[int]:
    """Bjorklund-style Euclidean rhythm step indices (0-based)."""
    if steps <= 0 or pulses <= 0:
        return []
    pulses = min(pulses, steps)
    pattern = []
    bucket = 0
    for i in range(steps):
        bucket += pulses
        if bucket >= steps:
            bucket -= steps
            pattern.append((i + offset) % steps)
    return sorted(pattern)


def arpeggiate(chord_or_notes, pattern: str = "up", length_beats: float = 4.0, step_beats: float = 0.25,
              octave: int = 3, octaves: int = 1, gate: float = 0.9, vel: float = 0.7) -> list[dict]:
    """Generate arpeggio notes. pattern: up, down, updown, downup, random, converge, up2 (two steps forward one back), strum."""
    if isinstance(chord_or_notes, str):
        base = chord_notes(chord_or_notes, octave=octave)
    else:
        base = [note_to_midi(n) for n in chord_or_notes]
    pool = []
    for o in range(max(1, octaves)):
        pool.extend(n + 12 * o for n in base)
    pool = sorted(set(pool))
    if not pool:
        return []
    rng = random.Random(42)
    steps_n = int(round(length_beats / step_beats))
    seq = []
    if pattern == "up":
        for i in range(steps_n):
            seq.append(pool[i % len(pool)])
    elif pattern == "down":
        rev = list(reversed(pool))
        for i in range(steps_n):
            seq.append(rev[i % len(rev)])
    elif pattern == "updown":
        cyc = pool + list(reversed(pool[1:-1])) if len(pool) > 2 else pool
        for i in range(steps_n):
            seq.append(cyc[i % len(cyc)])
    elif pattern == "downup":
        rev = list(reversed(pool))
        cyc = rev + list(reversed(rev[1:-1])) if len(rev) > 2 else rev
        for i in range(steps_n):
            seq.append(cyc[i % len(cyc)])
    elif pattern == "random":
        for i in range(steps_n):
            seq.append(rng.choice(pool))
    elif pattern == "converge":
        lo, hi, up = 0, len(pool) - 1, True
        for i in range(steps_n):
            seq.append(pool[lo if up else hi])
            if up:
                lo += 1
            else:
                hi -= 1
            if lo > hi:
                lo, hi = 0, len(pool) - 1
            up = not up
    elif pattern == "up2":
        idx_seq = [0, 1, 2, 1, 2, 3, 2, 3, 4]
        for i in range(steps_n):
            seq.append(pool[idx_seq[i % len(idx_seq)] % len(pool)])
    elif pattern == "strum":
        return [dict(t=0.0, dur=length_beats * gate, note=n, vel=vel * (1 - i * 0.03), strum_offset=i * 0.018)
                for i, n in enumerate(base)]
    else:
        raise ValueError(f"Unknown arpeggio pattern '{pattern}'")
    out = []
    for i, p in enumerate(seq):
        accent = 1.08 if i % 4 == 0 else (0.92 if i % 2 == 0 else 0.86)
        out.append({"t": round(i * step_beats, 6), "dur": round(step_beats * gate, 6), "note": int(p),
                    "vel": round(min(1.0, vel * accent), 4)})
    return out
