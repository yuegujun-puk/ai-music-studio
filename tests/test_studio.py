"""Unit and integration tests for AI Music Studio. Run: python3 -m unittest discover -s tests -v"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from studio import theory, fx
from studio.presets import INSTRUMENTS, DRUM_VOICES
from studio.compiler import compile_score, TempoMap
from studio.renderer import render_score, environment_info, import_midi_to_score
from studio.compose import Project
from studio.midi_io import write_score_midi, read_midi


class TestTheory(unittest.TestCase):
    def test_note_parsing(self):
        self.assertEqual(theory.note_to_midi("C4"), 60)
        self.assertEqual(theory.note_to_midi("Bb3"), 58)
        self.assertEqual(theory.note_to_midi("C#4"), 61)
        self.assertEqual(theory.note_to_midi("A0"), 21)
        self.assertEqual(theory.note_to_midi(69), 69)
        with self.assertRaises(ValueError):
            theory.note_to_midi("H4")

    def test_durations(self):
        self.assertAlmostEqual(theory.duration_beats("1/4"), 1.0)
        self.assertAlmostEqual(theory.duration_beats("1/8"), 0.5)
        self.assertAlmostEqual(theory.duration_beats("1/8."), 0.75)
        self.assertAlmostEqual(theory.duration_beats("dq"), 1.5)
        self.assertAlmostEqual(theory.duration_beats("2bar", 4), 8.0)

    def test_chords_and_roman(self):
        self.assertEqual(theory.chord_notes("Dm", octave=3), [50, 53, 57])
        c_e = theory.chord_notes("C/E", octave=3)
        self.assertEqual(c_e[0] % 12, 4)  # bass E
        self.assertEqual(theory.roman_to_chord("i", "D minor"), "Dm")
        self.assertEqual(theory.roman_to_chord("bVI", "D minor"), "Bb")
        self.assertEqual(theory.roman_to_chord("VI", "D minor"), "Bb")
        self.assertEqual(theory.roman_to_chord("V7", "D minor"), "A7")
        self.assertEqual(theory.roman_to_chord("ii", "C major"), "Dm")

    def test_guitar_voicing_playability(self):
        for chord in ("Dm9", "Fmaj7", "G7", "Am9"):
            v = theory.guitar_voicing(chord, position=5)
            self.assertGreaterEqual(len(v), 3)
            self.assertLessEqual(v[-1] - v[0], 19)
            _, _, _ = theory.parse_chord(chord)


class TestCompilerAndFX(unittest.TestCase):
    def test_tempo_map_and_sync(self):
        tm = TempoMap(120, [{"t": 4, "bpm": 60}], 4)
        self.assertAlmostEqual(tm.beat_to_sec(4), 2.0)
        self.assertAlmostEqual(tm.beat_to_sec(5), 3.0)
        self.assertAlmostEqual(tm.beat_to_sec(6), 4.0)

    def test_drum_notes_and_patterns(self):
        score = {
            "bpm": 100, "tracks": [
                {"name": "D", "kit": "drumkit.standard",
                 "drums": [{"t": 0, "repeat": 2, "pattern": {"kick": "X...x...", "snare": "....X..."}}],
                 "notes": [{"t": 3, "drum": "crash", "vel": 0.9}]},
            ],
        }
        c = compile_score(score)
        tr = c["tracks"][0]
        self.assertTrue(tr["is_drum"])
        self.assertEqual(tr["program"], 0)
        self.assertEqual(tr["bank"], 128)
        kicks = [n for n in tr["notes"] if n["drum"] == "kick"]
        snares = [n for n in tr["notes"] if n["drum"] == "snare"]
        crashes = [n for n in tr["notes"] if n["drum"] == "crash"]
        self.assertEqual(len(kicks), 4)
        self.assertEqual(len(snares), 2)
        self.assertEqual(len(crashes), 1)

    def test_kit_priority_over_instrument_name(self):
        # Regression: passing kit alongside default piano instrument name must still select the kit
        score = {"bpm": 120, "tracks": [{"name": "D", "instrument": "piano.grand", "kit": "drumkit.tr808",
                                         "drums": [{"pattern": {"kick": "X"}}]}]}
        c = compile_score(score)
        self.assertTrue(c["tracks"][0]["is_drum"])
        self.assertEqual(c["tracks"][0]["program"], 25)
        self.assertEqual(c["tracks"][0]["bank"], 128)

    def test_limiter_ceiling(self):
        rng = np.random.default_rng(0)
        x = rng.normal(0, 2.0, (44100 * 2, 2))
        y = fx.limit(x, ceiling_db=-1.0, sr=44100)
        peak_db = fx.lin_to_db(np.max(np.abs(y)))
        self.assertLessEqual(peak_db, -0.98)

    def test_guitar_riff_and_bend_score(self):
        p = Project("riff", bpm=110, key="E minor")
        p.track("G", "guitar.overdrive").guitar_riff("E5", "x.x.X...", start=0, repeat=2, position=7)
        p.track("L", "guitar.lead", engine="synth").notes([{"t": 4, "dur": 2, "note": "B4", "bend": 2, "slide_to": "E5"}])
        s = p.to_dict()
        c = compile_score(s)
        self.assertEqual(c["tracks"][0]["note_count"], 3 * 2 * 3)
        self.assertIn("bend", c["tracks"][1]["notes"][0])


class TestRenderAndMidi(unittest.TestCase):
    def test_synth_render_and_preview(self):
        p = Project("Test Synth", bpm=100, key="C minor", target_lufs=-16)
        p.drums("D", kit="drumkit.tr808").pattern({"kick": "X...x...", "snare": "....X..."}, start=0, repeat=4)
        p.track("Bass", "bass.808").notes([{"t": 0, "dur": 3, "note": "C2"}, {"t": 4, "dur": 3, "note": "Ab1"}])
        p.track("Piano", "piano.grand").chords(["Cm9", "Abmaj7"], dur=4)
        with tempfile.TemporaryDirectory() as tmp:
            r = render_score(p.to_dict(), tmp, formats=("mp3", "wav"), engine_override="synth")
            files = r["files"]
            for key in ("mp3", "wav", "midi", "score_json", "analysis", "preview_html"):
                self.assertTrue(Path(files[key]).exists(), key)
            self.assertLess(abs(r["analysis"]["audio"]["integrated_lufs"] - (-16)), 1.2)
            self.assertEqual(r["analysis"]["audio"]["clipped_samples"], 0)
            html_txt = Path(files["preview_html"]).read_text(encoding="utf-8")
            self.assertIn("data:audio/mpeg;base64,", html_txt)

    def test_sf2_tempo_alignment_regression(self):
        env = environment_info()
        if not env["sf2_ready"]:
            self.skipTest("FluidSynth / SoundFont not installed")
        # At 60 BPM, beat 10 starts at 10 seconds. A missing Tempo meta (default 120) would play it at 5s.
        score = {
            "bpm": 60, "master": {"reverb": 0, "target_lufs": -14, "tail_sec": 3, "fade_in": 0, "fade_out": 0.5},
            "tracks": [
                {"name": "Piano", "instrument": "piano.grand", "reverb": 0, "humanize": 0,
                 "notes": [{"t": 0, "dur": 2, "note": "C4", "vel": 0.9}, {"t": 10, "dur": 2, "note": "G4", "vel": 0.9}]},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            r = render_score(score, tmp, formats=("wav",), engine_override="sf2", make_preview_html=False)
            import soundfile as sf
            y, sr = sf.read(r["files"]["wav"])
            mono = np.abs(y).max(axis=1)
            win_10s = float(np.mean(mono[int(10.3 * sr):int(11.5 * sr)]))
            gap_4_9s = float(np.mean(mono[int(4.5 * sr):int(9.5 * sr)]))
            self.assertGreater(win_10s, 0.005, "Note at beat 10 should sound at ~10 seconds")
            self.assertLess(gap_4_9s, 0.002, "Gap between notes should not contain early note triggered at wrong tempo")

    def test_midi_roundtrip(self):
        score = {
            "bpm": 95, "time_signature": [4, 4],
            "tracks": [
                {"name": "Lead", "instrument": "synth.saw_lead",
                 "notes": [{"t": 0, "dur": 1.5, "note": "E5", "vel": 0.8}, {"t": 2, "dur": 2, "note": 67, "vel": 0.6}]},
                {"name": "Drums", "kit": "drumkit.standard",
                 "drum_notes": [{"t": 0, "drum": "kick", "vel": 0.9}, {"t": 1, "drum": "snare", "vel": 0.8}]},
            ],
        }
        c = compile_score(score)
        view = {
            "bpm": c["bpm"], "time_signature": c["time_signature"], "_total_beats": c["_total_beats"],
            "_total_beats_with_tail": c["_total_beats_with_tail"],
            "tracks": [{"name": t["name"], "program": t["program"], "bank": t["bank"], "gain_db": t["gain_db"],
                        "pan": t["pan"], "reverb": 0.2, "_compiled_notes": t["notes"], "_is_drum": t["is_drum"],
                        "_sustain_secs": []} for t in c["tracks"]],
        }
        with tempfile.TemporaryDirectory() as tmp:
            mid = Path(tmp) / "t.mid"
            write_score_midi(mid, view)
            imported = read_midi(mid)
            self.assertAlmostEqual(imported["bpm"], 95.0)
            self.assertEqual(len(imported["tracks"]), 2)
            tonal = next(t for t in imported["tracks"] if "notes" in t)
            pitches = sorted(n["note"] for n in tonal["notes"])
            self.assertEqual(pitches, sorted([76, 67]))


if __name__ == "__main__":
    unittest.main()
