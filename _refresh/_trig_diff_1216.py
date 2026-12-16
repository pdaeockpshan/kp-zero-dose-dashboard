# -*- coding: utf-8 -*-
"""Diff the 16-Dec trigger capture against an independent DOM re-roll-up of the same portal table.

Both files are aggregate-only district counts. Any mismatch means one of the two JS
aggregations is wrong, so the capture is not usable - the script reports every difference
instead of silently preferring one.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = json.loads(io.open(os.path.join(HERE, '_trig_raw_1216.json'), encoding='utf-8').read())
GOT = json.loads(io.open(os.path.join(HERE, 'out', '_trig_recheck_1216.json'),
                         encoding='utf-8').read())
if isinstance(GOT, str):
    GOT = json.loads(GOT)
R = GOT['R']
# The portal's own district labels are "Wazir-N", "Wazir-S Lower", "Wazir-S Upper"; the
# capture compacted them, so both sides are folded to the portal spelling before comparing.
KEYFIX = {'WAZIRN': 'WAZIR-N', 'WAZIRSLOWER': 'WAZIR-SLOWER', 'WAZIRSUPPER': 'WAZIR-SUPPER'}
bad = 0

print('uc rows capture %s recheck %d' % (RAW['uc'], GOT['uc']))
if RAW['uc'] != GOT['uc']:
    bad += 1

# mpqa rows: [district, needImprovement, serious, total, feedback]
cap = {KEYFIX.get(r[0], r[0]): r[1:] for r in RAW['mpqa']}
for d, v in sorted(R.items()):
    e = cap.get(d)
    want = [v['mp'], v['ms'], v['mp'] + v['ms'], v['mfb']]
    if e is None:
        if any(want):
            print('MISSING mpqa %s %r' % (d, want))
            bad += 1
    elif e != want:
        print('DIFF mpqa %s capture %r recheck %r' % (d, e, want))
        bad += 1
for d in sorted(set(cap) - set(R)):
    print('EXTRA mpqa %s' % d)
    bad += 1
print('mpqa totals %r reval %d/%d' % ([sum(cap[d][i] for d in cap) for i in range(4)],
                                      RAW['reval'], sum(v['rev'] for v in R.values())))

# icm rows: [district, poorly, missed, distinct, distinctFeedback, both]
cap = {KEYFIX.get(r[0], r[0]): r[1:] for r in RAW['icm']}
for d, v in sorted(R.items()):
    e = cap.get(d)
    want = [v['p'], v['m'], v['dist'], v['fbd'], v['both']]
    if e is None:
        if any(want):
            print('MISSING icm %s %r' % (d, want))
            bad += 1
    elif e != want:
        print('DIFF icm %s capture %r recheck %r' % (d, e, want))
        bad += 1
for d in sorted(set(cap) - set(R)):
    print('EXTRA icm %s' % d)
    bad += 1
print('icm totals capture %r recheck %r'
      % ([sum(r[i] for r in RAW['icm']) for i in range(1, 6)],
         [sum(v[k] for v in R.values()) for k in ('p', 'm', 'dist', 'fbd', 'both')]))
print('icm split feedback poorly %d missed %d'
      % (sum(v['fbp'] for v in R.values()), sum(v['fbm'] for v in R.values())))

# admin rows: [district, below70, above115, total, feedback] - the split comes from the
# coverage column, the recheck only proves the combined flag count.
cap = {KEYFIX.get(r[0], r[0]): r[1:] for r in RAW['admin']}
for d, v in sorted(R.items()):
    e = cap.get(d)
    if e is None:
        if v['ad']:
            print('MISSING admin %s flagged %d' % (d, v['ad']))
            bad += 1
    elif e[2] != v['ad']:
        print('DIFF admin %s capture total %r recheck flagged %r (split %r)'
              % (d, e[2], v['ad'], e[:2]))
        bad += 1
    elif e[0] + e[1] != e[2]:
        print('DIFF admin %s split %r+%r != %r' % (d, e[0], e[1], e[2]))
        bad += 1
for d in sorted(set(cap) - set(R)):
    print('EXTRA admin %s %r' % (d, cap[d]))
    bad += 1
print('admin totals capture %r recheck flagged %d'
      % ([sum(r[i] for r in RAW['admin']) for i in range(1, 5)],
         sum(v['ad'] for v in R.values())))

print('RECHECK %s' % ('IDENTICAL' if not bad else '%d DIFFERENCES' % bad))
sys.exit(1 if bad else 0)
