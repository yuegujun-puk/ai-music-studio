"""Original 16-bar arrangement. Run from project root: python3 examples/phrase_first.py"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from studio.compose import Project


def song():
    p = Project('潮水退后', bpm=88, key='F major', seed=31, humanize=0.11,
                target_lufs=-15, reverb_size=0.65, fade_out=2.0)
    for label in ['留白', '问答', '展开', '归岸']:
        p.section(label, 4)
    keys = p.track('钢琴 · 伴奏', 'piano.grand', role='harmony', pan=-0.18, reverb=0.18)
    lead = p.track('长笛 · 主旋律', 'flute', role='lead', mono=True, reverb=0.19)
    reply = p.track('电钢 · 回答', 'ep.rhodes', role='counter', pan=0.23, gain_db=-4)
    bass = p.track('贝斯', 'bass.finger', role='bass', gain_db=-2)
    beat = p.drums('鼓', kit='drumkit.standard', gain_db=-5, reverb=0.08)
    verse = ['Fmaj7', 'Dm7', 'Bbmaj7', 'C7']
    lift = ['Dm7', 'Bbmaj7', 'F/A', 'C7']
    ending = ['Gm7', 'C7', 'F6', 'F']
    for section, changes in enumerate([verse, verse, lift, ending]):
        bar = section * 4 + 1
        # The slash note belongs to the bass player, not a second low piano key.
        upper = [chord.split('/')[0] for chord in changes]
        keys.at(bar).chords(upper, gap=0.32 if section != 2 else 0.65,
                            strum=0.022, vel=[0.52, 0.59, 0.69, 0.49][section])
        if section in (1, 2):
            bass.at(bar).bassline(changes, style='whole' if section == 1 else 'root5', vel=0.72)
    beat.at(5).pattern({'kick':'X.........o.....','snare':'....o.......x...','closed_hat':'o...o...o...o...'}, repeat=4)
    beat.at(9).pattern({'kick':'X.....o.X.......','snare':'....x.......X...','closed_hat':'x.+.o.+.x.+.o.+.'}, repeat=3)
    beat.at(12).pattern({'kick':'X.......x.......','snare':'....o.....+.o...','closed_hat':'o...o...o.......'})
    # Each phrase is placed explicitly. The last two beats of a question belong to the reply.
    question = [('r',0.5),('A4',0.5),('C5',1.5),('G4',0.5),('A4',1),('F4',2)]
    for bar, vel in [(1,0.66), (5,0.76)]:
        lead.at(bar).melody(question, vel=vel)
    lead.at(3).melody([('D5',1.5),('C5',0.5),('A4',1),('F4',0.75),('r',0.25),('G4',2.5)], vel=0.64)
    lead.at(7).melody([('D5',1.5),('C5',0.5),('A4',1),('Bb4',1),('C5',2)], vel=0.78)
    reply.at(6.5).melody([('A3',0.5),('C4',0.5),('D4',0.8)], vel=0.56)
    reply.at(8.5).melody([('G4',0.75),('E4',0.5),('C4',0.5)], vel=0.63)
    lead.at(9).melody([('r',0.5),('A4',0.5),('D5',1.5),('C5',0.5),('F5',1),('D5',2.5),('C5',0.5),('Bb4',0.75)], vel=0.88)
    lead.at(11).melody([('C5',1),('A4',0.5),('C5',0.5),('F5',1.5),('E5',0.5),('G5',1.5),('E5',1)], vel=0.85)
    lead.at(13).melody([('r',0.5),('Bb4',0.5),('D5',1.5),('A4',0.5),('G4',1),('E4',2)], vel=0.67)
    reply.at(14.5).melody([('G4',0.5),('Bb4',0.5),('G4',0.75)], vel=0.52)
    lead.at(15).melody([('A4',1.5),('G4',0.5),('F4',3.5)], vel=0.59)
    p.tempo_change(56, 88).tempo_change(62, 76, ramp=True)
    return p


if __name__ == '__main__':
    print(song().save('phrase_first.json'))
