"""Settle the Karak day-column attribution against the published register.

Three vintages are put side by side at the same tab index:
  pub   out/ctran_published_1217.json  - what is live on the site
  held  out/ctran_1217p.json           - the read that was put on hold
  live  _xfer_transit_1218.xlsx        - this morning's anonymous export

It prints the boundary window in full (all day columns, both labels) and then scans
every constant displacement lag over the WHOLE tab, because the Karak block is
displaced across the Nowshera boundary, so a per-district shift test cannot see it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openpyxl
import extract_ctran as ec

PUB = json.load(open(os.path.join(HERE, 'out', 'ctran_published_1217.json'), encoding='utf-8'))


def live_spots(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ur = json.load(open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
    reg_map = {r[0]: r[3] for r in ur['r']}
    audit = {k: 0 for k in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                            'total_blank_children', 'zero_team_rows', 'zero_cells')}
    audit['repair_untested'] = []
    audit['repair_restated'] = []
    return [list(r) for r in ec.read_spot_tab(wb[ec.SPOT_TAB], reg_map, audit)], audit


def cut(row, n):
    return [(row[6][k] if k < len(row[6]) else None) for k in range(n)]


def fmt(row, n):
    return ' '.join('_' if v is None else str(v) for v in cut(row, n))


def same(a, b):
    return [x or 0 for x in a] == [x or 0 for x in b]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    pub = PUB['spots']
    live, _ = live_spots(os.path.join(HERE, '_xfer_transit_1218.xlsx'))
    held_path = os.path.join(HERE, 'out', 'ctran_1217p.json')
    held = json.load(open(held_path, encoding='utf-8'))['spots'] if os.path.exists(held_path) else None

    print('rows: published %d, live %d, held %s' % (len(pub), len(live), len(held) if held else '-'))
    if len(pub) != len(live):
        print('INDEX ALIGNMENT BROKEN - row counts differ, a lag scan is meaningless')
        return

    moved = [i for i in range(len(live)) if not same(cut(live[i], n), cut(pub[i], n))]
    print('rows whose day1-%d differ published vs live: %d' % (n, len(moved)))

    lo = int(os.environ.get('LO', '108'))
    hi = int(os.environ.get('HI', '132'))
    print('\nidx  dist      tehsil        spot                              | pub day1-%d              | live day1-%d' % (n, n))
    for i in range(lo, min(hi, len(live))):
        star = '*' if i in moved else ' '
        print('%s%4d %-9.9s %-13.13s %-34.34s | %-24s | %s' % (
            star, i, live[i][0], live[i][1], live[i][3][:34], fmt(pub[i], n), fmt(live[i], n)))

    print('\n--- constant-lag scan over the whole tab (live row i carries published row i-lag) ---')
    for lag in range(1, 5):
        hits = [i for i in range(lag, len(live))
                if same(cut(live[i], n), cut(pub[i - lag], n))
                and not same(cut(pub[i], n), cut(pub[i - lag], n))
                and live[i][0] != pub[i - lag][0]]
        inside = [i for i in range(lag, len(live))
                  if same(cut(live[i], n), cut(pub[i - lag], n))
                  and not same(cut(pub[i], n), cut(pub[i - lag], n))]
        print('lag %d: %d rows carry the day1-%d history of the row %d above them, %d of them across a '
              'district boundary: %s' % (lag, len(inside), n, lag, len(hits), hits))

    print('\n--- duplicate day-array search across the live tab ---')
    key = '108,73,48'
    for target in ([108, 73, 48], [26, 26, 14]):
        hits = [(i, live[i][0], live[i][3]) for i in range(len(live)) if cut(live[i], 3) == target]
        phits = [(i, pub[i][0], pub[i][3]) for i in range(len(pub)) if cut(pub[i], 3) == target]
        print('%s -> live %s | published %s' % (target, hits, phits))


if __name__ == '__main__':
    main()
