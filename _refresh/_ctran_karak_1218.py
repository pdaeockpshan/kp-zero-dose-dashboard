# -*- coding: utf-8 -*-
"""Read the Karak / Nowshera window across three vintages and say which attribution the sheet supports.

Three registers of the same 560 spot rows are in play on 18-Dec:

  published  out/ctran_published_1217.json  - the block the page shows (17-Dec 10:54 read, 92,949 children)
  held       out/ctran_1217p.json           - the 17-Dec 20:05 read, installed then rolled back (93,812)
  live       _xfer_transit_1218.xlsx        - this morning's anonymous export

The rows are positional: every vintage has 560 spot rows in the tab's own order and only one label
moved between them, so index i is the same spot in all three.  That is what makes a displaced paste
visible at all - the spot names stay put while the numbers arrive from the neighbour above.

The question the owner asked ("resolve karak transit row issue from 116-122") is decided here by
asking, for each candidate lag, how many Karak rows carry exactly the day history that the row
`lag` above them held in the previously published register.  A lag that explains every contradicting
row is a paste; one that explains none is a genuine new filing.  Nothing is written by this module.

Usage: python _refresh/_ctran_karak_1218.py [--xlsx _xfer_transit_1218.xlsx]
"""
import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import extract_ctran as ec  # noqa: E402


def cut(row, n):
    return [(row[6][k] if k < len(row[6]) else None) for k in range(n)]


def same(a, b):
    return [x or 0 for x in a] == [x or 0 for x in b]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xlsx', default=os.path.join(HERE, '_xfer_transit_1218.xlsx'))
    ap.add_argument('--published', default=os.path.join(HERE, 'out', 'ctran_published_1217.json'))
    ap.add_argument('--held', default=os.path.join(HERE, 'out', 'ctran_1217p.json'))
    a = ap.parse_args()

    import openpyxl
    ur = json.load(io.open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
    reg_map = {r[0]: r[3] for r in ur['r']}
    audit = {k: 0 for k in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                            'total_blank_children', 'zero_team_rows', 'zero_cells')}
    audit['repair_untested'] = []
    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    live = [[r[0], r[1], r[2], r[3], r[4], int(r[5]), list(r[6])] for r in
            ec.read_spot_tab(wb[ec.SPOT_TAB], reg_map, audit)]
    pub = json.load(io.open(a.published, encoding='utf-8'))['spots']
    hld = json.load(io.open(a.held, encoding='utf-8'))['spots']
    print('rows published %d | held %d | live %d' % (len(pub), len(hld), len(live)))
    for nm, rs in (('published', pub), ('held', hld), ('live', live)):
        print('  %-9s filed %9s day sums %s' % (nm, format(sum(sum(v or 0 for v in r[6]) for r in rs), ','),
                                                [ec.day_sums(rs)[i] for i in range(7)]))
    lab = [n for n, (x, y) in enumerate(zip(pub, live)) if x[3] != y[3]]
    print('label moves published -> live: %s' % [(n, pub[n][3], live[n][3]) for n in lab])

    idx = [n for n, r in enumerate(live) if r[0] in ('KARAK', 'NOWSHERA')]
    lo = min(idx) - 2
    print('\nsheet window rows %d..%d (payload index, district, spot, then day1..6 by vintage)'
          % (lo + 2, max(idx) + 2))
    for n in range(lo, max(idx) + 1):
        print('  %3d %-9s %-26s P%s H%s L%s'
              % (n + 2, live[n][0], live[n][3][:26], cut(pub[n], 6), cut(hld[n], 6), cut(live[n], 6)))

    for target in ('KARAK', 'NOWSHERA'):
        rows = [n for n, r in enumerate(live) if r[0] == target]
        print('\n%s rows %d..%d (%d)' % (target, rows[0] + 2, rows[-1] + 2, len(rows)))
        brk = [n for n in rows if any(pub[n][6][k] is not None and live[n][6][k] != pub[n][6][k]
                                     for k in range(len(pub[n][6])))]
        print('  rows contradicting the published register: %d -> %s' % (len(brk), [n + 2 for n in brk]))
        for lag in (1, 2, 3, 4):
            hits = [n for n in rows if n - lag >= 0 and same(cut(live[n], 3), cut(pub[n - lag], 3))
                    and not same(cut(pub[n], 3), cut(pub[n - lag], 3))]
            print('  lag %d: %d of %d live rows carry the day1-3 history the row %d above published'
                  % (lag, len(hits), len(rows), lag))
        # the same test against the held (20:05) read, which is the vintage the owner was looking at
        for lag in (1, 2):
            hits = [n for n in rows if n - lag >= 0 and same(cut(live[n], 3), cut(hld[n - lag], 3))
                    and not same(cut(pub[n], 3), cut(pub[n - lag], 3))]
            hits2 = [n for n in rows if n - lag >= 0 and same(cut(hld[n], 3), cut(pub[n - lag], 3))
                     and not same(cut(pub[n], 3), cut(pub[n - lag], 3))]
            print('  vs held: live rows at lag %d = %d | held rows at lag %d = %d' % (lag, len(hits), lag, len(hits2)))


if __name__ == '__main__':
    main()
