"""Musical decisions made on score time, before either synthesis backend."""
from __future__ import annotations

import math
from itertools import product


SUPPORT = {'harmony', 'pad', 'counter', 'arp'}


def role_for(track, category, is_drum):
    if is_drum:
        return 'drums'
    role = str(track.get('role', 'auto')).strip().lower()
    if role != 'auto':
        return role
    name = str(track.get('name', '')).lower()
    if category == 'bass':
        return 'bass'
    if any(w in name for w in ('副旋律', '对位', '答句', 'counter', '回应')):
        return 'counter'
    if any(w in name for w in ('主奏', '主旋', '独奏', '右手', '旋律', 'lead', 'solo', 'melody')):
        return 'lead'
    if track.get('arp') or '分解' in name or '琶音' in name:
        return 'arp'
    if category == 'pad' or '铺底' in name:
        return 'pad'
    if track.get('chords') or '伴奏' in name or '左手' in name:
        return 'harmony'
    if category == 'woodwind' or 'lead' in str(track.get('instrument', '')):
        return 'lead'
    return 'neutral'


def connect(notes, previous, anchor):
    """Search non-crossing inversions around a fixed register; no accumulated drift."""
    if not previous or not 2 <= len(notes) <= 7:
        return notes
    width = notes[-1] - notes[0]
    # Match ordered voices by relative position if the chord size changes.
    targets = [previous[round(i * (len(previous)-1) / (len(notes)-1))] for i in range(len(notes))]
    def cost(ns):
        travel = sum(abs(x-y) + 1.5 * max(0, abs(x-y)-5) for x, y in zip(ns, targets))
        gaps = sum(max(0, (7 if a < 43 else 4 if a < 48 else 3) - (b-a)) for a, b in zip(ns, ns[1:]))
        drift = max(0, abs(sum(ns)/len(ns) - anchor) - 4)
        return travel + gaps*3 + drift*4 + abs(ns[-1]-ns[0]-width)*0.85 - len(set(ns) & set(previous))
    # Only enumerate moves within one octave. Keep open chords open, triads compact.
    best, score = notes, cost(notes)
    for moves in product((0, -12, 12), repeat=len(notes)):
        ns = sorted(n + offset for n, offset in zip(notes, moves))
        if ns[0] < 0 or ns[-1] > 127 or len(set(ns)) != len(ns):
            continue
        if abs(ns[-1] - ns[0] - width) > 6:
            continue
        c = cost(ns)
        if c < score:
            best, score = ns, c
    return best


def shape_events(events, role, amount, bpb, ts, seed, rng):
    """Move ensembles together, not individual fingers. Shape actual phrases between rests."""
    if amount <= 0 or not events:
        return
    strength = 1.8 * amount / (amount + 0.09)
    compound = ts[1] == 8 and ts[0] >= 6 and ts[0] % 3 == 0
    pulse = 1.5 if compound else 4 / ts[1]
    groups = {}
    for n in events:
        groups.setdefault(round(n['t'], 6), []).append(n)
    starts = sorted(groups)
    phrases = []
    end = -math.inf
    for t in starts:
        if not phrases or t-end >= 0.36*pulse or t-phrases[-1][0] >= 4*bpb:
            phrases.append([])
        phrases[-1].append(t)
        end = max(end, t + max(n['dur'] for n in groups[t]))
    for phrase in phrases:
        for i, t in enumerate(phrase):
            pos = t % bpb
            down = min(pos, bpb-pos) < 0.001
            on = abs(t/pulse - round(t/pulse)) < 0.001
            accent = 0.038 if down else (0.008 if on else -0.048)
            # Small shared push/pull and one residual per attack, in seconds.
            drift = 0.0025 * math.sin(t * math.pi / bpb + seed)
            local = rng.uniform(-0.002, 0.002)
            variation = rng.uniform(-0.023, 0.023)
            arc = 0.0
            if len(phrase) >= 3 and role not in ('drums', 'bass'):
                u = (t-phrase[0]) / (phrase[-1]-phrase[0])
                arc = 0.11 * math.sin(math.pi*u) - 0.04 - 0.045*u
            for n in groups[t]:
                delay, weight = local, accent + variation + arc
                if role == 'bass' or (role == 'drums' and n['midi'] in (35, 36)):
                    delay, weight = 0.0, accent * 0.42 + variation * 0.4
                elif role == 'drums':
                    if n['midi'] in (38, 40):
                        delay += 0.004
                    if n['midi'] in (42, 44, 46) and not on:
                        weight -= 0.075
                elif role in SUPPORT:
                    delay += 0.003
                n['_feel'] = strength * (drift + delay)
                n['vel'] = min(1.0, max(0.02, n['vel'] * (1 + strength * weight)))
                # Leave air before a rest, but never shorten a sustained pad or bend.
                if role in ('lead', 'counter', 'neutral', 'arp') and not any(k in n for k in ('bend', 'slide_to', 'articulation')):
                    n['_gate'] = 1.0 - strength * (0.065 if i == len(phrase)-1 else (0.042 if not on else 0.018))


def balance(tracks, sources):
    """Apply small, inspectable offsets AFTER stem normalization, never rewrite source faders."""
    solo = any(tr['solo'] for tr in tracks)
    live = [tr for tr in tracks if tr['notes'] and not tr['mute'] and (not solo or tr['solo'])]
    has_bass = any(tr['role'] == 'bass' for tr in live)
    has_lead = any(tr['role'] == 'lead' for tr in live)
    for tr, src in zip(tracks, sources):
        role = tr['role']
        if role not in SUPPORT or not tr['notes'] or tr['mute'] or (solo and not tr['solo']):
            continue
        if has_lead:
            trim = {'harmony': -2.2, 'pad': -2.8, 'arp': -1.8, 'counter': -1.1}[role]
            if 'gain_db' in src:
                trim *= 0.5
            tr['balance_db'] = trim
            tr['gain_db'] += trim
            tr['duck_db'] = 2.4 if role == 'counter' else 1.6
        if has_bass and 'eq' not in src and isinstance(tr['eq'], dict) and role != 'counter':
            cutoff = 120 if role == 'pad' else 85
            tr['eq']['low_cut'] = max(cutoff, tr['eq'].get('low_cut', 0))


def lead_windows(tracks):
    """Merge gaps short enough to be part of a phrase; envelope is unity in longer rests."""
    spans = sorted((n['sec'], n['sec'] + n['sec_dur']) for tr in tracks
                   if not tr.get('_skip') and tr['role'] == 'lead' for n in tr['notes'])
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1] + 0.32:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return merged
