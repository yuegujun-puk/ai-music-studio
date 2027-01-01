"""Unit tests for the upgraded theory engine & HOYO-MiX harmony toolkit."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from studio import theory
from studio.compose import Project
from studio.compiler import compile_score


class TestScalesAndModes(unittest.TestCase):
    def test_ethnic_and_modal_scales(self):
        root, mode, ivs = theory.parse_key("D miyako_bushi")
        self.assertEqual(root, 2)
        self.assertEqual(ivs, [0, 1, 5, 7, 8])
        self.assertEqual(theory.parse_key("E hijaz")[2], [0, 1, 4, 5, 7, 8, 10])
        self.assertEqual(theory.parse_key("C double harmonic")[2], [0, 1, 4, 5, 7, 8, 11])
        self.assertEqual(theory.parse_key("C harmonic_major")[2], [0, 2, 4, 5, 7, 8, 11])
        self.assertEqual(theory.parse_key("C major pentatonic")[2], [0, 2, 4, 7, 9])
        self.assertEqual(theory.parse_key("A ryukyu")[2], [0, 4, 5, 7, 11])
        self.assertEqual(theory.parse_key("F lydian_dominant")[2], [0, 2, 4, 6, 7, 9, 10])

    def test_scale_notes_and_snap(self):
        notes = theory.scale_notes("D miyako_bushi", octave=4, octaves=1)
        self.assertEqual(notes[0] % 12, 2)  # D
        self.assertEqual(notes[-1] - notes[0], 12)
        snapped = theory.snap_to_scale(theory.note_to_midi("C#4"), "D miyako_bushi")
        self.assertIn(snapped % 12, {(2 + i) % 12 for i in [0, 1, 5, 7, 8]})


class TestAdvancedRomanAndChords(unittest.TestCase):
    def test_roman_backward_compatible(self):
        self.assertEqual(theory.roman_to_chord("i", "D minor"), "Dm")
        self.assertEqual(theory.roman_to_chord("bVI", "D minor"), "Bb")
        self.assertEqual(theory.roman_to_chord("VI", "D minor"), "Bb")
        self.assertEqual(theory.roman_to_chord("V7", "D minor"), "A7")
        self.assertEqual(theory.roman_to_chord("ii", "C major"), "Dm")

    def test_letter_spelling_and_key_signatures(self):
        self.assertEqual(theory.roman_to_chord("IV", "F major"), "Bb")
        self.assertEqual(theory.roman_to_chord("IV", "Bb major"), "Eb")
        self.assertEqual(theory.roman_to_chord("bVI", "C major"), "Ab")
        self.assertEqual(theory.roman_to_chord("bII", "C major"), "Db")

    def test_inversions_and_neapolitan_and_leading_tone(self):
        self.assertEqual(theory.roman_to_chord("V6", "C major"), "G/B")
        self.assertEqual(theory.roman_to_chord("I6", "C major"), "C/E")
        self.assertEqual(theory.roman_to_chord("IV64", "C major"), "F/C")
        self.assertEqual(theory.roman_to_chord("V65", "D minor"), "A7/C#")
        self.assertEqual(theory.roman_to_chord("ii65", "D minor"), "Em7b5/G")
        self.assertEqual(theory.roman_to_chord("V43", "G minor"), "D7/A")
        self.assertEqual(theory.roman_to_chord("V42", "C major"), "G7/F")
        self.assertEqual(theory.roman_to_chord("N6", "D minor"), "Eb/G")
        self.assertEqual(theory.roman_to_chord("N", "D minor"), "Eb")
        self.assertEqual(theory.roman_to_chord("viiø7", "D minor"), "C#m7b5")
        self.assertEqual(theory.roman_to_chord("vii°7", "C minor"), "Bdim7")
        # Ensure compiler can expand slash basses
        score = {"bpm": 120, "key": "D minor", "tracks": [
            {"name": "P", "instrument": "piano.grand", "chords": [
                {"t": 0, "dur": 4, "roman": "N6"}, {"t": 4, "dur": 4, "roman": "V65"}]}]}
        comp = compile_score(score)
        self.assertTrue(len(comp["tracks"][0]["notes"]) > 0)

    def test_colorize_and_transpose(self):
        self.assertEqual(theory.colorize_chord("C", "anime"), "Cadd9")
        self.assertEqual(theory.colorize_chord("Dm", "anime"), "Dmadd9")
        self.assertEqual(theory.colorize_chord("C", "lush"), "Cmaj9")
        self.assertEqual(theory.colorize_chord("Dm", "jazz"), "Dm9")
        self.assertEqual(theory.colorize_chord("G7", "jazz"), "G9")
        # Already extended qualities are preserved
        self.assertEqual(theory.colorize_chord("Bbmaj7", "anime"), "Bbmaj7")
        self.assertEqual(theory.transpose_chord("Bbmaj7/D", 2), "Cmaj7/E")
        self.assertEqual(theory.transpose_chord("C6/9", -2), "Bb6/9")

    def test_progressions_lookup(self):
        self.assertEqual(theory.get_progression("王道"), ["IV", "V", "iii", "vi"])
        self.assertEqual(theory.get_progression("hope_lift", key="A minor"),
                         ["Am", "F", "G", "C"])
        self.assertEqual(theory.get_progression(["i", "V7"], key="D minor"), ["Dm", "A7"])
        with self.assertRaises(KeyError):
            theory.get_progression("nonexistent_progression_xyz")

    def test_guitar_voicing_accepts_pitch_octave_input(self):
        # "Bb4" should be treated as root Bb (octave 4 ignored), not quality '4'
        v = theory.guitar_voicing("Bb4", position=5, style="power")
        self.assertEqual(v[0] % 12, 10)  # Bb pc = 10


class TestMelodyBassAndBuilder(unittest.TestCase):
    def test_counter_melody(self):
        mel = [{"t": 0, "dur": 1, "note": "A4"}, {"t": 1, "dur": 1, "note": "C5"},
               {"t": 2, "dur": 2, "note": "E5"}, {"t": 4, "dur": 2, "note": "D5"}]
        cm = theory.counter_melody(mel, key="A minor", motion="parallel")
        self.assertEqual(len(cm), len(mel))
        for orig, c in zip(mel, cm):
            self.assertEqual(c["t"], orig["t"])
            self.assertIn(c["note"] % 12, {9, 11, 0, 2, 4, 5, 7})  # A natural minor PCs

    def test_bassline_styles(self):
        for style in ("whole", "root5", "octave", "gallop", "walking", "tumbao"):
            bl = theory.bassline_from_chords("hope_lift", key="A minor", dur=4, repeat=2, style=style)
            self.assertTrue(len(bl) > 0, style)
            for n in bl:
                self.assertTrue(25 <= n["note"] <= 60)
        # Walking last beat chromatic approach to next root
        bl = theory.bassline_from_chords(["Am", "F"], key="A minor", dur=4, repeat=1, style="walking")
        last_note = [n for n in bl if abs(n["t"] - 3.0) < 0.01][0]
        self.assertEqual(abs(last_note["note"] - 41) % 12, 1)  # F2=41, approach is E2=40 or F#2=42

    def test_trackbuilder_progression_and_bassline(self):
        p = Project("T", bpm=120, key="D minor")
        p.track("Keys", "piano.grand").progression("hope_lift", dur=4, repeat=2, color=True)
        p.track("Bass", "bass.finger").bassline("hope_lift", dur=4, repeat=2, style="root5")
        p.track("Arp", "harp").progression(["i", "bVI"], dur=4, repeat=1,
                                           arp={"pattern": "up", "step": 0.25, "octaves": 2})
        comp = compile_score(p.to_dict())
        self.assertEqual(len(comp["tracks"]), 3)
        self.assertTrue(all(len(t["notes"]) > 0 for t in comp["tracks"]))
        # Arp track should have many more notes than plain block chords
        self.assertGreater(len(comp["tracks"][2]["notes"]), 4)
        # Chord colors upgraded to madd9 / add9
        syms = [c["chord"] for c in p._tracks[0]["chords"]]
        self.assertTrue(any("add9" in s for s in syms))


if __name__ == "__main__":
    unittest.main()
