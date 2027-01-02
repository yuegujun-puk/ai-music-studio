"""Regression tests for ensemble timing, voicings, diagnostics and synthesis."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from studio.compose import Project
from studio.compiler import compile_score, TempoMap
from studio.theory import bassline_from_chords, chord_notes
from studio.performance import lead_windows
from studio.analyze import validate_score
from studio.midi_io import write_score_midi, read_midi
from studio.renderer import _make_room, _render_synth_track


class TestPerformance(unittest.TestCase):
    def test_cursor(self):
        p = Project('cursor', time_signature=(6, 8), swing=0.3)
        k = p.track('keys').chords(['C', 'G']).progression(['Am', 'F'])
        self.assertEqual([c['t'] for c in k.d['chords']], [0, 3, 6, 9])
        self.assertEqual(k.cursor, 12)
        self.assertEqual(p.drums().pattern({'kick':'X... / ....'}, cycle_steps=12).cursor, 3)
        self.assertEqual(p.to_dict()['swing'], 0.3)

    def test_slash_bass_and_diminished_fifth(self):
        ns = bassline_from_chords(['C/E', 'Bdim'], dur=2)
        self.assertEqual([n['note'] % 12 for n in ns], [4, 7, 11, 5])

    def test_smooth_voices_and_fixed_bass(self):
        p = Project('voices', humanize=0)
        p.track('keys').chords(['C', 'G', 'C/E'])
        ns = compile_score(p.to_dict())['tracks'][0]['notes']
        a, b = ([n['midi'] for n in ns if n['t']==i] for i in (0, 4))
        self.assertEqual(set(x%12 for x in b), {7, 11, 2})
        self.assertLess(sum(abs(x-y) for x,y in zip(a,b)), 8)
        self.assertEqual(ns[6]['midi'], chord_notes('C/E')[0])

    def test_swing_strum_and_dedup(self):
        p = Project('release', bpm=60, swing=1, humanize=0)
        p.track('keys').chords(['C'], strum=0.03, dur=1)
        p.track('solo').notes([(0.25, 0.25, 'C5'), (0.25, 0.25, 'C5')])
        keys, lead = compile_score(p.to_dict())['tracks']
        for n in keys['notes']:
            self.assertAlmostEqual(n['sec'] + n['sec_dur'], 1)
        self.assertEqual(lead['note_count'], 1)
        self.assertAlmostEqual(lead['notes'][0]['sec'], 1/3)
        self.assertAlmostEqual(lead['notes'][0]['sec_dur'], 1/6)

    def test_reproducible_phrase_and_rhythm(self):
        p = Project('groove', seed=8)
        p.drums().pattern({'kick':'X...X...X...X...'})
        p.track('bass', 'bass.finger').melody(['C2']*4, dur=1)
        p.track('主旋律').melody(['E5']*8, dur=0.5)
        s = p.to_dict()
        a = compile_score(s)['tracks']
        self.assertEqual(a, compile_score(s)['tracks'])
        self.assertEqual([e['sec'] for e in a[0]['notes']], [e['sec'] for e in a[1]['notes']])
        self.assertGreater(len({e['vel'] for e in a[2]['notes']}), 4)
        flat = compile_score(dict(s, expressive=False))['tracks'][2]
        self.assertEqual({e['vel'] for e in flat['notes']}, {0.8})
        self.assertEqual([e['sec'] for e in flat['notes']], [i/4 for i in range(8)])

    def test_diagnosis_and_mute(self):
        p = Project('warning')
        p.track('低音').notes([(4, 2, 'C2')])
        p.track('左手').notes([(4, 1, 'D2')])
        p.track('主奏').notes([(4, 2, 'F5')])
        p.track('伴奏').notes([(4, 1, 'E5')])
        p.track('独奏', mute=True).notes([(4, 1, 'G5')])
        issues = validate_score(p.to_dict())
        self.assertEqual({q['code'] for q in issues}, {'low_cluster','melody_rub'})
        self.assertTrue(all(q['bars']==[2] for q in issues))

    def test_lead_duck_releases(self):
        p = Project('mix', bpm=60, humanize=0)
        p.track('主奏').notes([(1, 1, 'F5')])
        p.track('伴奏', gain_db=-4).chords(['F'])
        tracks = compile_score(p.to_dict())['tracks']
        self.assertLess(tracks[1]['gain_db'], -4)
        x = np.ones((3000, 2))
        _make_room(x, lead_windows(tracks), tracks[1]['duck_db'], 1000)
        self.assertLess(x[1200, 0], 0.90)
        self.assertEqual(x[2500, 0], 1)
        self.assertEqual(x[500, 0], 1)
        off = compile_score(dict(p.to_dict(), auto_balance=False))['tracks']
        self.assertEqual(off[1]['gain_db'], -4)
        self.assertNotIn('duck_db', off[1])

    def test_performed_midi_with_ramp(self):
        p = Project('midi', bpm=108, swing=0.5).tempo_change(6, 72, True)
        p.track('Lead').notes([(2.25, 1, 'E5'), (6.25, 1, 'A5')])
        s = p.to_dict()
        tr = compile_score(s)['tracks'][0]
        view = dict(s, tracks=[{'_compiled_notes':tr['notes']}])
        with tempfile.TemporaryDirectory() as tmp:
            mid = write_score_midi(Path(tmp)/'song.mid', view)
            imported = read_midi(mid)
        clock = TempoMap(imported['bpm'], imported.get('tempo_map'), 4)
        self.assertEqual(len(imported['tracks'][0]['notes']), 2)
        for n, event in zip(imported['tracks'][0]['notes'], tr['notes']):
            self.assertAlmostEqual(clock.beat_to_sec(n['t']), event['sec'], delta=0.002)
            self.assertAlmostEqual(clock.beat_to_sec(n['t']+n['dur']), event['sec']+event['sec_dur'], delta=0.002)

    def test_synth_pedal(self):
        p = Project('pedal', bpm=60, humanize=0)
        k = p.track('Keys').notes([(0, 0.15, 'C4')])
        def measure():
            c = compile_score(p.to_dict())
            x = _render_synth_track(c['tracks'][0], c)
            self.assertTrue(np.isfinite(x).all())
            return np.mean(np.abs(x[22050:26000]))
        dry = measure()
        k.sustain(1, 0.25)
        self.assertGreater(measure(), dry*3)


if __name__ == '__main__':
    unittest.main()
