"""Settle the Karak day-column attribution with a prefix-only lag scan.

The first pass compared whole day arrays over 8 columns, which cannot see a
displacement: the 18-Dec rows carry day-4/5 figures the 17-Dec read never had, so
every row "differs" no matter how the older columns line up. The real question is
whether the columns the OLDER read already filed continue under a different name.

For each pair (i, lag) the test is: at every day position where the older row has a
figure, does live row i agree - and does live row i disagree with the row sitting under
its own name? That isolates "the numbers moved" from "new days were filed".
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openpyxl
import extract_ctran as ec


def load(path):
    return json.load(open(path, encoding='utf-8'))['spots']


def live_spots(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ur = json.load(open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
    reg_map = {r[0]: r[3] for r in ur['r']}
    audit = {k: 0 for k in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                            'total_blank_children', 'zero_team_rows', 'zero_cells')}
    audit['repair_untested'] = []
    audit['repair_restated'] = []
    return [list(r) for r in ec.read_spot_tab(wb[ec.SPOT_TAB], reg_map, audit)]


def at(row, k):
    return row[6][k] if k < len(row[6]) else None


def old_positions(row, n):
    return [k for k in range(n) if at(row, k) is not None]


def agrees(live, old, n):
    """Do all figures the older row filed reappear on the live row?"""
    pos = old_positions(old, n)
    return bool(pos) and all(at(live, k) == at(old, k) for k in pos)


def fresh(live, own, n):
    """Does the live row disagree with the row published under its own name?"""
    return any(at(live, k) != at(own, k) for k in old_positions(own, n))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    pub = load(os.path.join(HERE, 'out', 'ctran_published_1217.json'))
    held = load(os.path.join(HERE, 'out', 'ctran_1217p.json'))
    live = live_spots(os.path.join(HERE, '_xfer_transit_1218.xlsx'))

    for tag, old in (('published', pub), ('held 17-Dec evening', held)):
        print('\n=== live vs %s (%d rows vs %d) ===' % (tag, len(live), len(old)))
        if len(old) != len(live):
            print('row counts differ, no index scan')
            continue
        for lag in range(1, 4):
            hits = [i for i in range(lag, len(live))
                    if agrees(live[i], old[i - lag], n) and not agrees(live[i], old[i], n)
                    and live[i][0] != old[i - lag][0]]
            same_d = [i for i in range(lag, len(live))
                      if agrees(live[i], old[i - lag], n) and not agrees(live[i], old[i], n)
                      and live[i][0] == old[i - lag][0]]
            print('lag %d: %d rows carry the day1-%d history of the row %d above across a district '
                  'boundary %s' % (lag, len(hits), n, lag, hits))
            print('      %d rows carry it inside their own district %s' % (len(same_d), same_d[:24]))
        own = [i for i in range(len(live)) if not agrees(live[i], old[i], n) and old_positions(old[i], n)]
        print('rows whose own published day1-%d figures changed: %d %s' % (n, len(own), own[:40]))

    lo = int(os.environ.get('LO', '106'))
    hi = int(os.environ.get('HI', '126'))
    print('\nidx  dist      spot                              | pub d1-%d | held d1-%d | live d1-%d' % (n, n, n))
    for i in range(lo, hi):
        print('%4d %-9.9s %-32.32s | %-19s | %-19s | %s' % (
            i, live[i][0], live[i][3][:32],
            ' '.join('_' if at(pub[i], k) is None else str(at(pub[i], k)) for k in range(n)),
            ' '.join('_' if at(held[i], k) is None else str(at(held[i], k)) for k in range(n)),
            ' '.join('_' if at(live[i], k) is None else str(at(live[i], k)) for k in range(n))))

    print('\n--- where do the Karak day1-3 triples appear? ---')
    for target in ([108, 73, 48], [26, 26, 14], [25, 23, 35], [19, 16, 7]):
        rows = [(i, live[i][0], live[i][3]) for i in range(len(live))
                if [at(live[i], k) for k in range(3)] == target]
        prows = [(i, pub[i][0], pub[i][3]) for i in range(len(pub))
                 if [at(pub[i], k) for k in range(3)] == target]
        hrows = [(i, held[i][0], held[i][3]) for i in range(len(held))
                 if [at(held[i], k) for k in range(3)] == target]
        print('%s: live %s\n   published %s\n   held %s' % (target, rows, prows, hrows))


if __name__ == '__main__':
    main()
