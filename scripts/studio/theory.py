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
    "9sus4": [0, 5, 7, 10, 14], "m6/9": [0, 3, 7, 9, 14],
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
    "miyako_bushi": [0, 1, 5, 7, 8],
    "ryukyu": [0, 4, 5, 7, 11],
    "iwato": [0, 1, 5, 6, 10],
    "yo": [0, 2, 5, 7, 9],
    "hijaz": [0, 1, 4, 5, 7, 8, 10],
    "phrygian_dominant": [0, 1, 4, 5, 7, 8, 10],
    "double_harmonic": [0, 1, 4, 5, 7, 8, 11],
    "byzantine": [0, 1, 4, 5, 7, 8, 11],
    "harmonic_major": [0, 2, 4, 5, 7, 8, 11],
    "lydian_dominant": [0, 2, 4, 6, 7, 9, 10],
    "hungarian_minor": [0, 2, 3, 6, 7, 8, 11],
    "gypsy": [0, 2, 3, 6, 7, 8, 11],
    "wholetone": [0, 2, 4, 6, 8, 10],
    "whole_tone": [0, 2, 4, 6, 8, 10],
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
    if mode not in SCALE_INTERVALS and mode.replace(" ", "_") in SCALE_INTERVALS:
        mode = mode.replace(" ", "_")
    if mode not in SCALE_INTERVALS:
        raise ValueError(f"Unknown scale/mode '{mode}'. Available: {sorted(SCALE_INTERVALS)}")
    return root_pc, mode, SCALE_INTERVALS[mode]


_ROMAN_RE = re.compile(r"^(b|#)?(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)$")
_ROMAN_BASE_MAJOR = {"I": 0, "II": 2, "III": 4, "IV": 5, "V": 7, "VI": 9, "VII": 11}
_LETTERS = ["C", "D", "E", "F", "G", "A", "B"]
_LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_DEG_IDX = {"I": 0, "II": 1, "III": 2, "IV": 3, "V": 4, "VI": 5, "VII": 6}


def _spell_pc_for_letter(pc: int, letter: str) -> str:
    """Return note name for pitch class `pc` spelled using the given scale letter (A-G)."""
    natural = _LETTER_PC[letter]
    diff = (pc - natural) % 12
    if diff == 0:
        return letter
    if diff == 1:
        return letter + "#"
    if diff == 11:
        return letter + "b"
    # Fallback to enharmonic closest name (double accidentals avoided for readability)
    return re.sub(r"-?\d+$", "", midi_to_note(pc, prefer_flat=diff > 6))


def _degree_letter(key_root_pc: int, deg_idx: int, acc: str = "") -> tuple[str, int]:
    """Given key root pc and diatonic degree index (0..6), return (letter, target_pc).
    Without explicit accidental uses the major-scale degree letter spelling of key root."""
    # Find letter for key root from its pitch class (prefer simplest spelling)
    root_name = re.sub(r"-?\d+$", "", midi_to_note(key_root_pc, prefer_flat=(key_root_pc in (1, 3, 6, 8, 10))))
    r_letter = root_name[0]
    r_idx = _LETTERS.index(r_letter)
    letter = _LETTERS[(r_idx + deg_idx) % 7]
    # Base natural-major offset from _ROMAN_BASE_MAJOR
    major_off = _ROMAN_BASE_MAJOR[["I", "II", "III", "IV", "V", "VI", "VII"][deg_idx]]
    # Adjust natural offset if key root is sharp/flat relative to natural letter
    nat_root_pc = _LETTER_PC[r_letter]
    shift = (key_root_pc - nat_root_pc) % 12
    if shift > 6:
        shift -= 12
    target_pc = (nat_root_pc + major_off + shift + (-1 if acc == "b" else (1 if acc == "#" else 0))) % 12
    return letter, target_pc


def roman_to_chord(roman: str, key: str = "C major", octave: int = 4) -> str:
    """Convert roman numeral (e.g. 'i', 'V7', 'bVI', 'VImaj7', 'iiø7', 'V/V', 'V6', 'ii65', 'N6') to a chord symbol.
    In minor keys bare numerals use natural-minor degree roots, while explicit b/# prefixes reference
    the parallel major scale degrees so both 'VI' and 'bVI' resolve to b6 in minor keys.
    Supports figured-bass inversions (6, 64, 65, 43, 42), secondary dominants (V/V, V/vi) and Neapolitan (N, N6).
    """
    root_pc, mode, scale = parse_key(key)
    s = roman.strip()
    if "/" in s:
        left, right = s.split("/", 1)
        # Secondary dominant/function: right side is the target degree in key
        r_match = re.match(r"^(b|#)?(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)$", right.strip())
        if r_match:
            r_acc, r_num = r_match.group(1) or "", r_match.group(2)
            r_off = _roman_offset(r_acc + r_num, scale, mode)
            letter, _ = _degree_letter(root_pc, _DEG_IDX[r_num.upper()], r_acc)
            r_root_name = _spell_pc_for_letter((root_pc + r_off) % 12, letter)
        else:
            r_root_name = re.sub(r"-?\d+$", "", midi_to_note((root_pc + _roman_offset(right, scale, mode)) % 12))
        return roman_to_chord(f"{left}", f"{r_root_name} major", octave)
    upper_s = s.upper()
    if upper_s in ("N", "N6"):
        s = "bII6" if upper_s == "N6" else "bII"
    m = _ROMAN_RE.match(s)
    if not m:
        raise ValueError(f"Invalid roman numeral: {roman!r}")
    acc, numeral, suffix = m.group(1) or "", m.group(2), m.group(3)
    offset = _roman_offset(acc + numeral, scale, mode)
    is_upper = numeral.isupper()
    is_minor_mode = mode in ("minor", "natural_minor", "harmonic_minor", "melodic_minor")
    if is_minor_mode and numeral.lower() == "vii" and (any(tok in suffix for tok in ("ø", "dim", "°"))):
        offset = 11
    deg_idx = _DEG_IDX[numeral.upper()]
    letter, _ = _degree_letter(root_pc, deg_idx, acc)
    pc_root = (root_pc + offset) % 12
    root_name = _spell_pc_for_letter(pc_root, letter)

    # Default quality
    if suffix == "":
        if is_upper:
            qual = ""
        else:
            deg_num = deg_idx + 1
            if mode in ("minor", "natural_minor", "harmonic_minor", "melodic_minor", "dorian", "phrygian") and deg_num == 2 and mode != "dorian":
                qual = "dim"
            else:
                qual = "m"
    else:
        qual = suffix

    # Figured-bass inversions: 6, 64 (triads); 65, 43, 42, 2 (sevenths)
    fig = suffix.replace("maj", "M").replace("/", "")
    if fig in ("6", "64"):
        tri_q = "" if is_upper else ("dim" if (mode in ("minor", "natural_minor", "harmonic_minor", "melodic_minor", "phrygian") and deg_num == 2 and mode != "dorian") else "m")
        intervals = CHORD_QUALITIES[tri_q]
        bass_iv = intervals[1] if fig == "6" else intervals[-1]
        b_letter = _LETTERS[(_LETTERS.index(root_name[0]) + (2 if fig == "6" else 4)) % 7]
        bass_name = _spell_pc_for_letter((pc_root + bass_iv) % 12, b_letter)
        return f"{root_name}{tri_q}/{bass_name}"
    if fig in ("65", "43", "42", "2"):
        if "ø" in suffix or "m7b5" in suffix:
            qual7 = "m7b5"
        elif "dim7" in suffix or "°7" in suffix or (numeral.lower() == "vii" and is_minor_mode):
            qual7 = "dim7" if ("dim7" in suffix or "°7" in suffix or is_upper) else "m7b5"
        elif suffix.startswith("M7") or suffix.startswith("maj"):
            qual7 = "maj7"
        elif suffix.startswith("7"):
            qual7 = "7"
        elif is_upper:
            qual7 = "7" if numeral.upper() == "V" else "maj7"
        elif deg_idx == 1 and mode in ("minor", "natural_minor", "harmonic_minor", "melodic_minor", "phrygian") and mode != "dorian":
            qual7 = "m7b5"
        else:
            qual7 = "m7"
        seventh_map = {
            "maj7": [0, 4, 7, 11], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10],
            "m7b5": [0, 3, 6, 10], "dim7": [0, 3, 6, 9],
        }
        ivs = seventh_map[qual7]
        idx = {"65": 1, "43": 2, "42": 3, "2": 3}[fig]
        b_letter = _LETTERS[(_LETTERS.index(root_name[0]) + {1: 2, 2: 4, 3: 6}[idx]) % 7]
        bass_name = _spell_pc_for_letter((pc_root + ivs[idx]) % 12, b_letter)
        return f"{root_name}{qual7}/{bass_name}"
    # Clean up exotic unicode quality strings into DAW-friendly symbols
    if qual in ("ø", "ø7"):
        qual = "m7b5"
    elif qual in ("°",):
        qual = "dim"
    elif qual == "°7":
        qual = "dim7"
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
    # Tolerate pitch-like root strings such as "Bb4" or "F#3" (trailing non-5 digit = octave number)
    s_chord = str(chord).strip()
    m_oct = re.match(r"^([A-Ga-g][#♯b♭]?)([12346789])$", s_chord)
    if m_oct:
        chord = m_oct.group(1)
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


# ---------------------------------------------------------------------------
# HOYO-MiX / Anime / Game-score harmony toolkit
# ---------------------------------------------------------------------------

def _split_root_qual_bass(chord: str) -> tuple[str, str, str | None]:
    """Split chord symbol into (root_str, quality_str, slash_bass_str). Handles 6/9 and m6/9 safely."""
    s = str(chord).strip().replace("♯", "#").replace("♭", "b")
    bass_str = None
    if not s.endswith("6/9"):
        idx = s.rfind("/")
        if idx > 0 and re.match(r"^[A-Ga-g][#b]?$", s[idx + 1:]):
            bass_str = s[idx + 1:]
            s = s[:idx]
    m = re.match(r"^([A-Ga-g][#b]?)(.*)$", s)
    if not m:
        raise ValueError(f"Invalid chord symbol: {chord!r}")
    root_str = m.group(1)[0].upper() + m.group(1)[1:]
    return root_str, m.group(2), bass_str


def transpose_chord(chord: str, semitones: int, prefer_flat: bool | None = None) -> str:
    """Transpose a chord symbol by semitones, preserving its quality and slash bass.
    Example: transpose_chord('Bbmaj7', 2) -> 'Cmaj7'.
    """
    root_str, qual, bass_str = _split_root_qual_bass(chord)
    r_pc = pitch_class(root_str)
    if prefer_flat is None:
        prefer_flat = True  # flat spellings (Bb/Eb/Ab) read cleaner in chord progressions by default
    new_root = re.sub(r"-?\d+$", "", midi_to_note(r_pc + int(semitones), prefer_flat=prefer_flat))
    out = f"{new_root}{qual}"
    if bass_str:
        b_pc = pitch_class(bass_str)
        new_bass = re.sub(r"-?\d+$", "", midi_to_note(b_pc + int(semitones), prefer_flat=prefer_flat))
        out += f"/{new_bass}"
    return out


def colorize_chord(chord: str, style: str = "anime") -> str:
    """Upgrade plain triads (or basic 7ths) into color-rich voicings used in anime/game scores.
    style:
      - 'anime' (default): clear & open — major -> add9, minor -> madd9, dom7 -> 9sus4/7 (keeps dom7 crisp -> 9)
      - 'lush': dreamy & wide strings/pad — major -> maj9, minor -> m9
      - 'jazz': neo-soul / city pop / Fontaine — major -> maj9, minor -> m9 or m11 (m9), dom7 -> 9, 6 -> 6/9
    Existing extended chords (9/11/13/maj9/m9/sus etc.) are kept so special colors are never lost.
    """
    root_str, qual, bass_str = _split_root_qual_bass(chord)
    st = style.lower()
    q = qual
    # Strip accidental suffix spaces
    q = q.strip()
    if st == "anime":
        mapping = {"": "add9", "maj": "add9", "M": "add9", "m": "madd9", "min": "madd9",
                   "6": "6/9", "m6": "m6/9", "7": "9", "sus4": "7sus4"}
    elif st == "lush":
        mapping = {"": "maj9", "maj": "maj9", "M": "maj9", "m": "m9", "min": "m9",
                   "add9": "maj9", "madd9": "m9", "7": "9", "sus4": "9sus4"}
    elif st == "jazz":
        mapping = {"": "maj9", "maj": "maj9", "M": "maj9", "m": "m9", "min": "m9",
                   "add9": "maj9", "madd9": "m9", "6": "6/9", "7": "9", "sus4": "9sus4"}
    else:
        raise ValueError(f"Unknown colorize style '{style}'. Use anime/lush/jazz")
    new_q = mapping.get(q, q)
    out = f"{root_str}{new_q}"
    if bass_str:
        out += f"/{bass_str}"
    return out


PROGRESSIONS: dict[str, dict] = {
    # --- Japanese / Anime signature progressions (HOYO-MiX J-pop & rock DNA) ---
    "royal_road": {"romans": ["IV", "V", "iii", "vi"], "mood": "热血、青春、仰望天空、副歌爆发（日系王道 4536 进行）", "mode": "major"},
    "komuro": {"romans": ["vi", "IV", "V", "iii"], "mood": "90年代日系热血摇滚/电音（小室进行：Am-F-G-Em）", "mode": "major"},
    "pop_1564": {"romans": ["I", "V", "vi", "IV"], "mood": "明亮流行、阳光、冒险启程（1564）", "mode": "major"},
    "pop_6415": {"romans": ["vi", "IV", "I", "V"], "mood": "抒情流行、青春伤感中带希望（6415）", "mode": "major"},
    "canon": {"romans": ["I", "V", "vi", "iii", "IV", "I", "IV", "V"], "mood": "古典浪漫、婚礼/星空/唯美钢琴、帕赫贝尔卡农", "mode": "major"},
    "tearjerker_jpop": {"romans": ["vi", "IV", "I", "V"], "mood": "细腻青春回忆、温柔钢琴与弦乐（小调起笔的大调抒情）", "mode": "major"},
    "borrowed_iv": {"romans": ["I", "iii", "IV", "iv"], "mood": "小下属借和弦催泪：温暖中突然一丝心酸与释怀（Modal Interchange）", "mode": "major"},
    "borrowed_epic": {"romans": ["I", "bVI", "bVII", "I"], "mood": "英雄凯旋、格局打开、摇滚/史诗大调（bVI-bVII-I 火星进行）", "mode": "major"},
    "suspense_build": {"romans": ["vi", "iii", "IV", "V"], "mood": "疑问句悬置推进、Pre-Chorus 情绪爬坡", "mode": "major"},
    "lydian_dream": {"romans": ["Imaj7", "II"], "mood": "蒙德/利底亚漂浮感：升四级带来的空灵微风与仙境", "mode": "lydian"},
    "lydian_suspense": {"romans": ["I", "II", "iii", "II"], "mood": "利底亚色彩交替：奇幻秘境、魔法森林", "mode": "lydian"},

    # --- Minor key emotional / cinematic / battle progressions ---
    "hope_lift": {"romans": ["i", "bVI", "bVII", "bIII"], "mood": "崩坏3式从黑暗奔向光明（Am-F-G-C）：绝望中抬头看见希望，副歌救赎感", "mode": "minor"},
    "epic_battle": {"romans": ["i", "bVI", "bIII", "bVII"], "mood": "史诗交响/奇幻大战：悲壮、宏大、一往无前（Dm-Bb-F-C）", "mode": "minor"},
    "andalusian": {"romans": ["i", "bVII", "bVI", "V7"], "mood": "安达卢西亚终止式：弗拉明戈/中东/摇滚金属的宿命压迫与紧张（Dm-C-Bb-A7）", "mode": "minor"},
    "andalusian_minor": {"romans": ["i", "bVII", "bVI", "bVII"], "mood": "摇滚/金属音墙循环：硬朗冷峻的骑士或魔物战斗", "mode": "minor"},
    "neapolitan_doom": {"romans": ["i", "iv", "bII", "V7"], "mood": "那不勒斯和弦宿命感（Dm-Gm-Eb-A7）：终极 Boss 降临、悲剧高潮前的窒息张力", "mode": "minor"},
    "phrygian_dark": {"romans": ["i", "bII", "bVII", "i"], "mood": "弗里吉亚 bII 摩擦：暗黑、阴森、深渊魔物战斗", "mode": "phrygian"},
    "minor_canon": {"romans": ["i", "bVII", "VI", "III", "iv", "bVI", "iv", "V7"], "mood": "小调悲壮卡农/巴洛克摇滚（羽根/镇魂曲感）", "mode": "minor"},
    "sad_piano": {"romans": ["i", "bVI", "III", "bVII"], "mood": "雨夜钢琴独白、孤独内省、静谧叙事", "mode": "minor"},
    "chinese_sus": {"romans": ["Isus2", "VIadd9", "IVadd9", "Vsus4"], "mood": "东方五声/悬置留白：山水空镜、古筝与笛声（也可换小调 iadd9 写法）", "mode": "major"},

    # --- Jazz / Funk / CityPop (Fontaine, Penacony, ZZZ street vibe) ---
    "two_five_one": {"romans": ["ii", "V7", "Imaj7"], "mood": "经典爵士 251 终止式（结尾暖身与回合解决）", "mode": "major"},
    "four_three_six_jazz": {"romans": ["IVmaj7", "iii7", "ii7", "V7"], "mood": "日系爵士 4536：复古浪漫、萨克斯/电钢琴（枫丹咖啡馆/爵士酒吧）", "mode": "major"},
    "citypop_royal": {"romans": ["IVmaj7", "V7", "iii7", "vi7"], "mood": "CityPop 王道进行：霓虹夜景、都市律动", "mode": "major"},
    "funk_two": {"romans": ["I9", "IV9"], "mood": "Funk/Disco 双和弦循环：律动贝斯与哇音吉他（绝区零街头/星铁舞厅）", "mode": "major"},
    "doo_wop": {"romans": ["I", "vi", "IV", "V"], "mood": "50年代美式复古甜美、摇摆爵士与旧好莱坞动画感", "mode": "major"},
}

# Chinese / English aliases so agents can look up by musical concept names
PROGRESSION_ALIASES = {
    "王道": "royal_road", "日系王道": "royal_road", "4536": "royal_road", "royal": "royal_road",
    "小室": "komuro", "小室进行": "komuro", "komuro_progression": "komuro",
    "1564": "pop_1564", "6415": "pop_6415", "卡农": "canon", "卡农进行": "canon",
    "小下属": "borrowed_iv", "借和弦催泪": "borrowed_iv", "modal_interchange": "borrowed_iv",
    "火星进行": "borrowed_epic", "利底亚": "lydian_dream", "lydian": "lydian_dream",
    "希望": "hope_lift", "救赎": "hope_lift", "am-f-g-c": "hope_lift", "崩坏3": "hope_lift",
    "史诗战斗": "epic_battle", "战斗": "epic_battle", "epic": "epic_battle",
    "安达卢西亚": "andalusian", "andalusian_cadence": "andalusian",
    "那不勒斯": "neapolitan_doom", "neapolitan": "neapolitan_doom", "boss": "neapolitan_doom",
    "弗里吉亚": "phrygian_dark", "phrygian": "phrygian_dark",
    "国风悬置": "chinese_sus", "国风": "chinese_sus", "山水": "chinese_sus",
    "251": "two_five_one", "251终止": "two_five_one", "爵士": "four_three_six_jazz",
    "citypop": "citypop_royal", "放克": "funk_two", "funk": "funk_two", "复古甜美": "doo_wop",
}


def get_progression(name: str, key: str | None = None, color: bool = False,
                    color_style: str = "anime") -> list[str]:
    """Look up a named progression (English key, alias, or 'IV V iii vi' string) and return roman numerals
    or concrete chord symbols when `key` is provided. Also accepts a list of roman numerals."""
    if isinstance(name, (list, tuple)):
        romans = [str(x).strip() for x in name]
    else:
        raw = str(name).strip()
        norm = raw.lower().replace(" ", "_").replace("-", "_")
        key_hit = raw if raw in PROGRESSIONS else (norm if norm in PROGRESSIONS else None)
        if key_hit is None:
            key_hit = PROGRESSION_ALIASES.get(raw) or PROGRESSION_ALIASES.get(raw.lower())
        if key_hit:
            romans = list(PROGRESSIONS[key_hit]["romans"])
        elif re.match(r"^(b|#)?(V|I|i|v)", raw) and " " in raw:
            romans = raw.split()
        else:
            raise KeyError(f"Unknown progression '{name}'. Available keys: {sorted(PROGRESSIONS.keys())}")
    if key is None:
        return romans
    return [colorize_chord(roman_to_chord(r, key), color_style) if color else roman_to_chord(r, key) for r in romans]


def _resolve_chord_symbols(source, key: str, color: bool = False, color_style: str = "anime") -> list[str]:
    """Resolve progression name / roman numerals / explicit chord symbols into chord symbols."""
    if isinstance(source, str):
        s = source.strip()
        if s.lower() in PROGRESSIONS or s in PROGRESSION_ALIASES or s.lower() in PROGRESSION_ALIASES:
            return get_progression(s, key=key, color=color, color_style=color_style)
        # Try known key with underscores
        if s.lower().replace(" ", "_") in PROGRESSIONS:
            return get_progression(s, key=key, color=color, color_style=color_style)
        parts = s.split()
    else:
        parts = list(source)
    out = []
    for p in parts:
        if isinstance(p, dict) and ("chord" in p or "roman" in p):
            sym = p.get("chord") or roman_to_chord(p["roman"], key)
        else:
            st = str(p).strip()
            # Roman numerals never start with A-G (except none); chord symbols start with A-G or N (Napolitan handled)
            if re.match(r"^(b|#)?(V|I|i|v)", st):
                sym = roman_to_chord(st, key)
            elif st in ("N", "N6") or st.startswith(("bII", "#IV", "#i", "#V")):
                sym = roman_to_chord(st, key)
            else:
                sym = st
        out.append(colorize_chord(sym, color_style) if color else sym)
    return out


def _chord_pitch_classes(chord: str) -> tuple[int, list[int]]:
    root_pc, intervals, _ = parse_chord(chord)
    return root_pc, [(root_pc + i) % 12 for i in intervals]


def counter_melody(melody: list, key: str = "C major", motion: str = "mix",
                   vel_scale: float = 0.82, min_midi: int = 48, max_midi: int = 91) -> list[dict]:
    """Generate a harmonizing counter-melody from a lead melody (dicts with t/dur/note or (t,dur,pitch) tuples).
    motion: 'parallel' (3rds/6ths diatonic harmony), 'contrary' (contrary motion), 'mix' (parallel thirds
    for small steps + contrary motion after leaps, like real string/flute counterpoint).
    """
    root_pc, _, scale = parse_key(key)
    scale_pcs = sorted({(root_pc + iv) % 12 for iv in scale})

    def diatonic_step(midi: int, steps: int) -> int:
        # Move along scale pitches by N scale degrees (negative = down)
        snapped = snap_to_scale(midi, key)
        step = 0
        cur = snapped
        direction = 1 if steps >= 0 else -1
        for _ in range(abs(steps)):
            nxt = cur + direction
            while nxt % 12 not in scale_pcs:
                nxt += direction
            cur = nxt
            step += 1
        return cur

    parsed = []
    for m in melody:
        if isinstance(m, dict):
            t = float(m.get("t", 0))
            dur = float(m.get("dur", 1.0))
            p = note_to_midi(m.get("note", m.get("pitch")))
            v = float(m.get("vel", 0.8))
        else:
            t, dur, p = float(m[0]), float(m[1]), note_to_midi(m[2])
            v = float(m[3]) if len(m) > 3 else 0.8
        parsed.append((t, dur, p, v))
    parsed.sort(key=lambda x: x[0])
    out = []
    prev_p = None
    for i, (t, dur, p, v) in enumerate(parsed):
        # Harmony interval below the melody: diatonic 3rd (-2 scale degrees) or 6th (-4 scale degrees)
        offset_deg = -4 if (i // 4) % 2 == 1 else -2
        base_h = diatonic_step(p, offset_deg)
        if motion == "parallel" or prev_p is None:
            new_p = base_h
        elif motion == "contrary":
            delta = p - prev_p
            new_p = diatonic_step(base_h, -max(1, min(2, int(round(abs(delta) / 2)))) if delta != 0 else 0) if delta != 0 else base_h
        else:  # 'mix'
            delta = p - prev_p
            if abs(delta) >= 4:
                # After a leap, move contrary (opposite direction)
                move_steps = 2 if delta < 0 else -2
                new_p = diatonic_step(base_h, move_steps)
            else:
                new_p = base_h
        while new_p < min_midi:
            new_p += 12
        while new_p > max_midi:
            new_p -= 12
        out.append({"t": t, "dur": dur, "note": int(new_p), "vel": round(min(1.0, v * vel_scale), 3)})
        prev_p = p
    return out


def bassline_from_chords(source, key: str = "C major", dur: float | None = 4.0, start: float = 0.0,
                         repeat: int = 1, style: str = "root5", octave: int = 2,
                         vel: float = 0.85) -> list[dict]:
    """Generate a bassline following chords/roman numerals.
    style: 'whole' (sustained root), 'root5' (root & fifth pulse), 'octave' (driving 8th root/octave),
    'gallop' (metal gallop rhythm), 'walking' (jazz walking bass with chromatic approach), 'tumbao' (latin).
    dur = beats per chord (default 4.0 = one 4/4 bar).
    """
    symbols = _resolve_chord_symbols(source, key)
    if not symbols:
        return []
    step_b = float(dur) if dur is not None else 4.0
    out = []

    def clamp_bass(m: int) -> int:
        while m > 46:
            m -= 12
        while m < 26:
            m += 12
        return m

    def roots_for(idx_in_rep: int) -> tuple[int, int]:
        cur = symbols[idx_in_rep % len(symbols)]
        nxt = symbols[(idx_in_rep + 1) % len(symbols)]
        c_pc, _, bass = parse_chord(cur)
        n_pc, _, next_bass = parse_chord(nxt)
        c_pc = c_pc if bass is None else bass
        n_pc = n_pc if next_bass is None else next_bass
        base = (octave + 1) * 12 + c_pc
        base = clamp_bass(base)
        nbase = (octave + 1) * 12 + n_pc
        # Nearest next root in similar octave for walking
        while nbase - base > 6:
            nbase -= 12
        while base - nbase > 6:
            nbase += 12
        return base, nbase

    t_cursor = float(start)
    for _ in range(repeat):
        for ci in range(len(symbols)):
            root, next_root = roots_for(ci)
            chord_root, intervals, _ = parse_chord(symbols[ci])
            # Use actual chord tones, including diminished fifths and slash chords.
            def upper_tone(choices):
                iv = next((v for v in choices if v in intervals), 0)
                return root + ((chord_root + iv - root) % 12)
            fifth = upper_tone((7, 6, 8))
            if fifth == root:
                fifth = upper_tone((0,))
            eighth = root + 12
            st = style.lower()
            if st == "whole":
                out.append({"t": round(t_cursor, 4), "dur": round(step_b * 0.96, 4), "note": root, "vel": round(vel * 0.95, 3)})
            elif st == "root5":
                n_beats = max(1, int(round(step_b)))
                for b in range(n_beats):
                    note = root if b % 2 == 0 else fifth
                    v = vel if b % 2 == 0 else vel * 0.85
                    out.append({"t": round(t_cursor + b, 4), "dur": round(min(1.0, step_b - b) * 0.9, 4), "note": note, "vel": round(v, 3)})
            elif st == "octave":
                steps = int(round(step_b / 0.5))
                for s in range(steps):
                    note = eighth if s % 2 == 1 else root
                    if s == steps - 2 and steps >= 4:
                        note = fifth
                    v = vel if s % 2 == 0 else vel * 0.78
                    out.append({"t": round(t_cursor + s * 0.5, 4), "dur": 0.44, "note": note, "vel": round(v, 3)})
            elif st == "gallop":
                pos = 0.0
                idx_s = 0
                while pos < step_b - 0.05:
                    rem = step_b - pos
                    if rem >= 0.99:
                        pair = [(0.0, 0.72), (0.75, 0.22)]
                        note = fifth if idx_s % 4 == 3 else root
                        for off, ln in pair:
                            out.append({"t": round(t_cursor + pos + off, 4), "dur": ln, "note": note, "vel": round(vel * (1.0 if off == 0.0 else 0.82), 3)})
                        pos += 1.0
                    else:
                        out.append({"t": round(t_cursor + pos, 4), "dur": round(rem * 0.85, 3), "note": root, "vel": round(vel, 3)})
                        pos = step_b
                    idx_s += 1
            elif st == "walking":
                n_beats = max(1, int(round(step_b)))
                third = upper_tone((3, 4, 5, 2))
                tones = [root, third, fifth]
                for b in range(n_beats):
                    if b and b == n_beats - 1:
                        # Chromatic approach from below or above to next root
                        cand = next_root + (1 if (ci % 2 == 0) else -1)
                        note = cand
                    else:
                        note = tones[b % len(tones)]
                    out.append({"t": round(t_cursor + b, 4), "dur": round(min(1.0, step_b-b) * 0.92, 4), "note": note, "vel": round(vel * (0.95 if b == 0 else 0.84), 3)})
            elif st == "tumbao":
                pattern = [(0.0, 1.2, root), (1.5, 0.8, fifth), (2.5, 0.7, root), (3.5, 0.45, fifth)]
                for off, ln, note in pattern:
                    if off < step_b:
                        out.append({"t": round(t_cursor + off, 4), "dur": round(min(ln, step_b - off), 3), "note": note, "vel": round(vel * 0.95, 3)})
            else:
                raise ValueError(f"Unknown bassline style '{style}'. Use whole/root5/octave/gallop/walking/tumbao")
            t_cursor += step_b
    return out
