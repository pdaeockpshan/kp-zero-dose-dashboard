# -*- coding: utf-8 -*-
"""Derive the 17-Dec-2026 trigger district roll-up from the verbatim page read and diff it.

Input (_trig_reread_1217.json) is what the UC-wise table produced when the page was re-roll-uped
in the browser at 07:53 PKT: per-district counters plus the portal's own Total row. No identity
value is held - only district counts. This script does two jobs:

  1. rebuild the three TRIG-shaped tables from those counters and prove the internal identities
     (mp+ms == total, p+m-both == distinct, lo+hi == flagged, feedback <= distinct), then write
     _trig_raw_1217.json in the same shape as the 16-Dec capture so the existing reshape step
     can be reused unchanged;
  2. diff every district row against the TRIG payload already embedded in index.html, so the
     report states which tables moved rather than asserting a refresh was needed.

The portal's own Total row is carried through for the note: its # of Missed Area / # of Poorly
Covered Area cells (167 / 563 on this read) are area counts and were matched against a separate
row-by-row sum of the same table, so they reconcile with the table but are never UC counts.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch as dp  # noqa: E402

R = json.loads(io.open(os.path.join(HERE, '_trig_reread_1217.json'), encoding='utf-8').read())
A = R['A']
bad = []

# --- 1. rebuild the tables ---------------------------------------------------------------
mpqa = [[d, v['mp'], v['ms'], v['mp'] + v['ms'], v['mfb']] for d, v in sorted(A.items())
        if v['mp'] + v['ms']]
icm = [[d, v['p'], v['m'], v['dist'], v['fbd'], v['both']] for d, v in sorted(A.items()) if v['dist']]
admin = [[d, v['lo'], v['hi'], v['ad'], 0] for d, v in sorted(A.items()) if v['ad']]

for rows, name in ((mpqa, 'mpqa'), (icm, 'icm'), (admin, 'admin')):
    for r in rows:
        both = r[5] if name == 'icm' else 0
        if r[1] + r[2] - both != r[3]:
            bad.append('%s %s: %d+%d-%d != %d' % (name, r[0], r[1], r[2], both, r[3]))
        if r[4] > r[3]:
            bad.append('%s %s: feedback %d > total %d' % (name, r[0], r[4], r[3]))
        if name == 'admin' and r[1] + r[2] != r[3]:
            bad.append('admin %s: split %d+%d != %d' % (r[0], r[1], r[2], r[3]))

# every flagged UC of a district must appear once in the read, so the sum of the three "any
# trigger" branches can never exceed the row count of the table.
uc_rows = R['ucRows']
if sum(v['dist'] for v in A.values()) > uc_rows:
    bad.append('icm distinct %d exceeds %d UC rows' % (sum(v['dist'] for v in A.values()), uc_rows))

out = {
    'day': '1', 'uc': uc_rows, 'reval': sum(v['rev'] for v in A.values()),
    'mpqa': mpqa, 'icm': icm, 'admin': admin,
    'portalTot': {'missedAreas': R['totalRow']['missedAreas'], 'poorlyAreas': R['totalRow']['poorlyAreas']},
    'fbSplit': {'icmMissed': sum(v['fbm'] for v in A.values()), 'icmPoorly': sum(v['fbp'] for v in A.values())},
    'readAt': R['readAt'],
}

s = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
TRIG = json.loads(dp.get_payload(s, 'TRIG'))
pub = {t['id']: {r[0]: r[1:] for r in [[d] + v for d, v in t['d'].items()]} for t in TRIG['t']}

FIX = {'WAZIR-N': 'WAZIRN', 'WAZIR-S Lower': 'WAZIRSLOWER', 'WAZIR-S Upper': 'WAZIRSUPPER', 'BAR SWAT': 'BARSWAT'}
print('embedded TRIG asof %s day %s | read %s' % (TRIG['asof'], TRIG['day'], R['readAt']))
print('UC rows embedded note 511 -> read %d' % uc_rows)
for tid, rows in (('mpqa', mpqa), ('icm', icm), ('admin', admin)):
    new = {r[0]: r[1:5] for r in rows}
    old = {FIX.get(k, k): v for k, v in pub[tid].items()}
    print('--- %s  tot was %r now %r' % (tid, [sum(v[i] for v in old.values()) for i in range(4)],
                                         [sum(r[i] for r in rows) for i in range(1, 5)]))
    for d in sorted(set(old) | set(new)):
        o, n = old.get(d), new.get(d)
        if o == n:
            continue
        if o is None:
            print('    + %s %r (new district)' % (d, n))
        elif n is None:
            print('    - %s %r (dropped)' % (d, o))
        else:
            label = ['A', 'B', 'total', 'feedback'] if tid != 'icm' else ['poorly', 'missed', 'distinct', 'feedback']
            if tid == 'admin':
                label = ['below70', 'above115', 'total', 'feedback']
            if tid == 'mpqa':
                label = ['needImprove', 'serious', 'total', 'feedback']
            print('    ~ %s %s' % (d, ', '.join('%s %d->%d' % (label[i], o[i], n[i])
                                                for i in range(4) if o[i] != n[i])))

io.open(os.path.join(HERE, '_trig_raw_1217.json'), 'w', encoding='utf-8', newline='\n').write(
    json.dumps(out, ensure_ascii=False, separators=(',', ':')))
print('wrote _trig_raw_1217.json (%d mpqa / %d icm / %d admin district rows, reval %d)'
      % (len(mpqa), len(icm), len(admin), out['reval']))
if bad:
    print('IDENTITY FAILURES')
    for b in bad:
        print('  ' + b)
    sys.exit(1)
print('identities OK')
