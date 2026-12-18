"""Test the three restated rows for a second displacement before they publish as filed.

A re-paste leaves a diagonal trail: the row's new figures reproduce some neighbour's published history
while that neighbour loses its own. A correction does not - the new figures belong to no other row. So
for each flagged row, every published row within six places is compared against what the tab filed, and
the filed row's own prefix is tested against its neighbours in both directions.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openpyxl
from extract_ctran import SPOT_TAB, read_spot_tab, continues, contradicts, filed

prev = json.load(open(os.path.join(HERE, 'out', 'ctran_published_1217.json'), encoding='utf-8'))
ur = json.load(open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
reg_map = {r[0]: r[3] for r in ur['r']}
wb = openpyxl.load_workbook(os.path.join(HERE, '_xfer_transit_1218.xlsx'), data_only=True)
a = {k: 0 for k in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                    'total_blank_children', 'zero_team_rows', 'zero_cells')}
a['districts'] = 0
live = read_spot_tab(wb[SPOT_TAB], reg_map, a)
pub = prev['spots']


def fmt(r, n=7):
    return '[%s]' % ','.join('_' if v is None else str(v) for v in r[6][:n])


def s(r):
    return sum(v for v in r[6] if v is not None)


for target in (91, 92, 532):
    print('=== row %d  %s / %s  teams %d' % (target, live[target][0], live[target][3], live[target][5]))
    print('    published %s (%d)   tab filed %s (%d)' % (fmt(pub[target]), s(pub[target]),
                                                          fmt(live[target]), s(live[target])))
    print('    own history continued by the tab row: %s   contradicted: %s' % (
        continues(live[target], pub[target]), contradicts(live[target], pub[target])))
    # Does the tab's new figure set reproduce any nearby row's published history?
    hits = []
    for j in range(max(0, target - 6), min(len(pub), target + 7)):
        if j == target or not filed(pub[j]):
            continue
        if continues(live[target], pub[j]):
            hits.append((j, 'lag %+d' % (target - j), s(pub[j]), fmt(pub[j])))
    print('    nearby published rows the tab row reproduces: %s' % (hits or 'none - it is nobody else\'s history'))
    # Does any nearby tab row reproduce the published history of THIS row (a copy pushed down)?
    down = [(j, s(pub[target]), fmt(live[j])) for j in range(max(0, target - 6), min(len(live), target + 7))
            if j != target and filed(pub[target]) and continues(live[j], pub[target])]
    print('    nearby tab rows carrying this row\'s own history: %s' % (down or 'none'))
    print('    neighbours as filed:')
    for j in range(max(0, target - 3), min(len(live), target + 4)):
        print('      %3d %s %-9s %-30s pub %-22s tab %-22s %s%s' % (
            j, '*' if j == target else ' ', live[j][0], live[j][3][:30], fmt(pub[j]), fmt(live[j]),
            'continues-own' if continues(live[j], pub[j]) else 'CONTRADICTS',
            '' if filed(pub[j]) else ' (nothing filed yet)'))
    print()

# Whole-tab: every row that contradicts its own published history, with how many of them a shift explains.
br = [i for i in range(len(live)) if contradicts(live[i], pub[i])]
print('rows across the tab that contradict their own published history: %d of %d' % (len(br), len(live)))
for d in sorted({live[i][0] for i in br}):
    rows = [i for i in br if live[i][0] == d]
    print('  %-9s %3d rows  %s' % (d, len(rows), rows[:12]))
