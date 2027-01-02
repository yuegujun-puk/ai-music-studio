"""Measure simultaneous parts, not just the total track count."""
from collections import defaultdict


def arrangement_issues(compiled):
    tracks = compiled['tracks']
    solo = any(tr.get('solo') for tr in tracks)
    bpb = compiled['beats_per_bar']
    reports = defaultdict(list)
    events = []
    issues = []
    for i, tr in enumerate(tracks):
        if tr.get('mute') or (solo and not tr.get('solo')) or tr['is_drum']:
            continue
        notes = tr['notes']
        if not notes:
            continue
        if tr.get('role') == 'lead' and len(notes) >= 12:
            if max(n['vel'] for n in notes) - min(n['vel'] for n in notes) < 0.03:
                issues.append({'severity': 'info', 'code': 'flat_dynamics', 'message': f'「{tr["name"]}」旋律力度几乎不变。给句子一个重心，尾音轻收。'})
            end = -1
            start = 0
            for n in notes:
                if n['t'] - end >= 0.3:
                    start = n['t']
                end = max(end, n['t'] + n['dur'])
                if end-start >= bpb * 8:
                    issues.append({'severity': 'info', 'code': 'no_rest', 'message': f'「{tr["name"]}」从第 {int(start/bpb)+1} 小节起连续 8 小节无明显休止，试着在问答句之间空半拍。'})
                    break
        for j, n in enumerate(notes):
            events.append((n['sec'], 1, i, j))
            events.append((n['sec'] + n['sec_dur'], 0, i, j))
    active = {}
    for sec, on, i, j in sorted(events):
        if not on:
            active.pop((i, j), None)
            continue
        n = tracks[i]['notes'][j]
        bar = int(n['t'] // bpb) + 1
        # Ignore grace notes and brief legato crossings. Test overlap at the later attack.
        if n['sec_dur'] < 0.18:
            continue
        for (other, _), m in active.items():
            if m['sec'] + m['sec_dur'] - sec < 0.18:
                continue
            diff = abs(n['midi'] - m['midi'])
            roles = {tracks[i].get('role'), tracks[other].get('role')}
            if max(n['midi'], m['midi']) < 50 and diff < 5 and (diff or i != other):
                code = 'low_cluster'
            elif i != other and diff == 1 and 'lead' in roles:
                code = 'melody_rub'
            elif i != other and roles == {'lead'}:
                code = 'double_lead'
            else:
                continue
            reports[code].append((bar, min(i, other), max(i, other)))
        active[i, j] = n
    tips = {'low_cluster': '低音区持续挤在一起：让贝斯独占低音，伴奏上移八度或去掉根音。',
            'melody_rub': '主旋律与另一轨持续相差半音：检查是否为有意倚音，否则移动伴奏内声。',
            'double_lead': '两条主奏同时发声：若非刻意齐奏，改为轮流回答或缩短副句。'}
    for code, hits in reports.items():
        bar, a, b = hits[0]
        names = ' / '.join(tracks[idx]['name'] for idx in sorted({a,b}))
        bars = sorted({h[0] for h in hits})
        issues.append({'severity': 'info' if code != 'low_cluster' else 'warn', 'code': code,
                       'bars': bars[:12], 'message': f'第 {bar} 小节「{names}」{tips[code]}（共涉及 {len(bars)} 小节）'})
    return issues
