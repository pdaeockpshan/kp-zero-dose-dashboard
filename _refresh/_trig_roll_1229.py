# -*- coding: utf-8 -*-
"""Roll the 29-Dec UC-wise trigger capture up to districts and diff it against installed const TRIG.

The capture (`out/trig_1229_raw.json`) is the live `#exportsummarycoverage` table read from the
owner's signed-in tab: campaign DEC-26-1, province KP, dataview 3 (UC Wise), campaign_day 1, all
seven compliance triggers - the same filter state as the 20-Dec read, so the diff is like-for-like.
Column positions are the ones `_trig_conv.py` used: identity 0-4, MPQA 5-8, ICM missed 9-15,
ICM poorly covered 16-22, admin 23-24, missed-children-covered 25-26, still NA 27-28, still
refusal 29-30.

Nothing here writes a dashboard file.
"""
import io
import json
import os
import re
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _epicache  # noqa: E402

RAW = os.path.join(HERE, 'out', 'trig_1229_raw.json')
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731

BANDS = {
    'mcov': (25, 26, lambda v: v < 15),
    'stillna': (27, 28, lambda v: v < 12),
    'stillref': (29, 30, lambda v: v < 6),
}


def s(v):
    return str(v).strip()


def main():
    raw = json.loads(io.open(RAW, encoding='utf-8').read())
    rows = raw['rows']
    assert len(rows) == 475, len(rows)
    head = [r for r in rows if len(r) != 31]
    assert [len(r) for r in head] == [12, 26], [len(r) for r in head]
    body = [r for r in rows if len(r) == 31]
    assert s(body[-1][0]) == 'Total', s(body[-1][0])
    data = body[:-1]
    tot = body[-1]
    assert len(data) == 472, len(data)
    ucids = {s(r[4]) for r in data}
    assert len(ucids) == len(data), ('duplicate UC code', len(ucids), len(data))

    zdl = _epicache.embedded_const(REPO, 'ZD', array=True)
    names = {NK(r['d']): r['d'] for r in zdl if r.get('d')}

    mpqa, icm, admin = {}, {}, {}
    band = {k: {} for k in BANDS}
    rdy = 0
    for r in data:
        d = names.get(NK(r[1]))
        assert d, ('unknown district', r[1])
        res5 = s(r[5])
        if res5:
            assert res5 in ('Need Improvement', 'Serious Issues'), res5
            v = mpqa.setdefault(d, [0, 0, 0, 0])
            v[0 if res5 == 'Need Improvement' else 1] += 1
            v[2] += 1
            if s(r[6]) == 'Yes':
                v[3] += 1
            if s(r[7]) == 'Yes':
                rdy += 1
        p, m = bool(s(r[16])), bool(s(r[9]))
        if p or m:
            v = icm.setdefault(d, [0, 0, 0, 0])
            v[0] += 1 if p else 0
            v[1] += 1 if m else 0
            v[2] += 1
            if s(r[17]) == 'Yes' or s(r[10]) == 'Yes':
                v[3] += 1
        if s(r[23]) == 'Yes':
            c = float(s(r[24]) or 0)
            v = admin.setdefault(d, [0, 0, 0, 0])
            assert c < 70 or c > 115, ('admin yes in band', d, c)
            v[0] += 1 if c < 70 else 0
            v[1] += 1 if c > 115 else 0
            v[2] += 1
        for tid, (flagc, valc, low) in BANDS.items():
            if s(r[flagc]) == 'Yes':
                v = float(s(r[valc]) or 0)
                b = band[tid].setdefault(d, [0, 0, 0])
                b[0 if low(v) else 1] += 1
                b[2] += 1

    for v in mpqa.values():
        assert v[0] + v[1] == v[2] and v[3] <= v[2], v
    for v in icm.values():
        assert v[3] <= v[2], v
    for v in admin.values():
        assert v[0] + v[1] == v[2], v
    for tid, b in band.items():
        for v in b.values():
            assert v[0] + v[1] == v[2], (tid, v)

    # the portal Total row reconciles the area counts against the UC rows
    for col in (15, 22):
        assert abs(sum(float(s(r[col]) or 0) for r in data) - float(s(tot[col]) or 0)) < 0.5, col
    print('total row %s' % json.dumps(tot, ensure_ascii=False))

    print('rows %d UCs | districts %d | MPQA-flagged ready for revalidate %d' % (len(data), len(names), rdy))
    print('portal total row: missed areas %s, poorly covered areas %s, avg MPQA score %s'
          % (s(tot[15]), s(tot[22]), s(tot[7])))
    print('admin avg coverage cell %s | still NA %s | still ref %s' % (s(tot[24]), s(tot[28]), s(tot[30])))

    old = _epicache.embedded_const(REPO, 'TRIG')
    otab = {t['id']: t for t in old['t']}
    label = {'mpqa': 'mpqa', 'icm': 'icm', 'admin': 'admin',
             'mcov': 'mcov', 'stillna': 'stillna', 'stillref': 'stillref'}
    new = {}
    changed = 0
    for tid in ('mpqa', 'icm', 'admin', 'mcov', 'stillna', 'stillref'):
        src = {'mpqa': mpqa, 'icm': icm, 'admin': admin}.get(tid) or band[tid]
        nd = {}
        for d, v in src.items():
            vv = list(v) + [0] * (4 - len(v))
            nd[d] = vv
        tot4 = [sum(v[j] for v in nd.values()) for j in range(4)] if tid in ('mpqa', 'icm', 'admin') \
            else [sum(v[j] for v in nd.values()) for j in range(3)] + [0]
        pub = otab[tid]
        new[tid] = nd
        same_set = set(pub['d']) == set(nd)
        moved = [(k, pub['d'].get(k), nd.get(k)) for k in sorted(set(pub['d']) | set(nd))
                 if pub['d'].get(k) != nd.get(k)]
        flag = 'CHANGED' if (moved or tot4 != pub['tot']) else 'same'
        changed += 1 if flag == 'CHANGED' else 0
        print('\n%-9s %s  tot %s -> %s  districts %d -> %d  %s'
              % (tid, flag, pub['tot'], tot4, len(pub['d']), len(nd),
                 'same district set' if same_set else 'district set differs'))
        for k, a, b in moved:
            print('     %-18s %s -> %s' % (k, a, b))

    print('\n== %d of 6 tables changed since %s ==' % (changed, old['asof']))
    print('installed uc %s vs captured %d' % (old['uc'], len(data)))
    io.open(os.path.join(HERE, 'out', 'trig_1229_roll.json'), 'w', encoding='utf-8').write(
        json.dumps({'asof': '2026-12-29', 'uc': len(data), 'rdy': rdy,
                    'totalRow': {'missedAreas': s(tot[15]), 'poorlyAreas': s(tot[22]),
                                 'mpqaScore': s(tot[7]), 'adminCov': s(tot[24]),
                                 'stillNA': s(tot[28]), 'stillRef': s(tot[30])},
                    'tables': {k: dict(sorted(v.items())) for k, v in new.items()}},
                   ensure_ascii=False, indent=1, sort_keys=True))
    print('wrote out/trig_1229_roll.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
