"""Prove the 18-Dec re-key row by row: what the tab filed, what the repair published, and why.

Karak's block is checked against the history each spot name had already published, so the verdict does
not rest on the extractor's own arithmetic. The two restated windows are dumped too - they are the rows
the repair deliberately leaves as filed, so they must read as corrections rather than as a second paste.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openpyxl
from extract_ctran import SPOT_TAB, cell, squeeze, num, read_spot_tab, aligned, continues, contradicts, DAYS

prev = json.load(open(os.path.join(HERE, 'out', 'ctran_published_1217.json'), encoding='utf-8'))
new = json.load(open(os.path.join(HERE, 'out', 'ctran_1218d.json'), encoding='utf-8'))
ur = json.load(open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
reg_map = {r[0]: r[3] for r in ur['r']}
wb = openpyxl.load_workbook(os.path.join(HERE, '_xfer_transit_1218.xlsx'), data_only=True)
audit = {k: 0 for k in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                        'total_blank_children', 'zero_team_rows', 'zero_cells')}
audit['districts'] = 0
live = read_spot_tab(wb[SPOT_TAB], reg_map, dict(audit))
pub, rep = prev['spots'], new['spots']

assert len(pub) == len(live) == len(rep) == 560, (len(pub), len(live), len(rep))
assert all(aligned(a) == aligned(b) == aligned(c) for a, b, c in zip(pub, live, rep)), \
    'the re-key moved a row, not just a figure'


def tot(rows, d, lo=0, hi=10):
    return sum(v for r in rows if r[0] == d for v in r[6][lo:hi] if v is not None)


def fmt(r):
    return '[%s]' % ','.join('_' if v is None else str(v) for v in r[6])


print('rows agree on identity: %d, read %s -> %s, fix carried: %d chars' % (
    sum(1 for a, b in zip(pub, rep) if aligned(a) == aligned(b)), prev['read'], new['read'], len(new['fix'])))
print()
print('KARAK window, payload index / spot name / teams / published / as the tab filed / re-keyed')
for i in range(110, 126):
    tag = 'KARAK' if rep[i][0] == 'KARAK' else rep[i][0]
    mark = ' <== re-keyed' if list(rep[i][6]) != list(live[i][6]) else ''
    print('%3d %-8s %-38s t%-3d pub %-22s tab %-22s out %-22s%s' % (
        i, tag, rep[i][3][:38], rep[i][5], fmt(pub[i]), fmt(live[i]), fmt(rep[i]), mark))
print()
for d in ('KARAK', 'NOWSHERA'):
    print('%-9s published %6d | as filed %6d | re-keyed %6d | filed spots %d -> %d' % (
        d, tot(pub, d), tot(live, d), tot(rep, d),
        sum(1 for r in pub if r[0] == d and r[6]), sum(1 for r in rep if r[0] == d and r[6])))
print('%-9s published %6d | as filed %6d | re-keyed %6d' % (
    'KP', tot(pub, '') if 0 else sum(v for r in pub for v in r[6] if v is not None),
    sum(v for r in live for v in r[6] if v is not None),
    sum(v for r in rep for v in r[6] if v is not None)))
print()
print('Restated windows - the repair leaves these as filed, so each must read as a correction:')
for i in (91, 92, 532):
    print('%3d %-9s %-34s pub %-20s tab %-20s continues its own past: %s  contradicts: %s' % (
        i, live[i][0], live[i][3][:34], fmt(pub[i]), fmt(live[i]),
        continues(live[i], pub[i]), contradicts(live[i], pub[i])))
print()
print('Register tab lines: %d, teams %d, members %d' % (
    len(new['reg']), sum(r[1] for r in new['reg']), sum(r[2] for r in new['reg'])))
print('Spot tab teams total %d' % sum(r[5] for r in rep))
print('spot rows carrying no team: %d' % sum(1 for r in rep if not r[5]))
print('day columns as re-keyed: ' + ' + '.join('D%d %d spots/%d children' % (
    k + 1, sum(1 for r in rep if len(r[6]) > k and r[6][k] is not None),
    sum(r[6][k] for r in rep if len(r[6]) > k and r[6][k] is not None))
    for k in range(DAYS) if any(len(r[6]) > k and r[6][k] is not None for r in rep)))
assert not any(contradicts(rep[i], pub[i]) for i in range(114, 121)), 'a Karak row still denies its own history'
assert tot(rep, 'KARAK') == 423 and sum(v for r in rep for v in r[6] if v is not None) == 96469
print('\nASSERT karak 423 / kp 96,469 / identity preserved - agrees with the diagonal run of 17-Dec')
