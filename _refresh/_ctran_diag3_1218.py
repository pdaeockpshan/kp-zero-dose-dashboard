"""Check what else moved and whether the tab's trailing block repeats earlier rows.

The lag scan isolated the Karak window, but three other rows changed against their own
published figures (91, 92, 532) and the tab is known to carry a repeated Nowshera block
near its end. A single-row change is a district correcting a figure and publishes as
filed; a repeated block would mean the same spot is counted twice in every day total,
which changes how the Karak re-key has to be described.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openpyxl
import extract_ctran as ec


def at(row, k):
    return row[6][k] if k < len(row[6]) else None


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


def fmt(row, n):
    return ' '.join('_' if at(row, k) is None else str(at(row, k)) for k in range(n))


def main():
    n = 6
    pub = load(os.path.join(HERE, 'out', 'ctran_published_1217.json'))
    held = load(os.path.join(HERE, 'out', 'ctran_1217p.json'))
    live = live_spots(os.path.join(HERE, '_xfer_transit_1218.xlsx'))

    print('=== rows 88..96 (the other self-contradicting rows) ===')
    for i in range(88, 97):
        print('%4d %-9.9s %-13.13s %-30.30s | pub %s | held %s | live %s' % (
            i, live[i][0], live[i][1], live[i][3][:30], fmt(pub[i], n), fmt(held[i], n), fmt(live[i], n)))

    print('\n=== rows 528..560 (tail) ===')
    for i in range(528, len(live)):
        print('%4d %-9.9s %-13.13s %-30.30s | pub %s | held %s | live %s' % (
            i, live[i][0], live[i][1], live[i][3][:30], fmt(pub[i], n), fmt(held[i], n), fmt(live[i], n)))

    print('\n=== duplicate spot identities inside the live tab ===')
    seen = {}
    for i, r in enumerate(live):
        seen.setdefault((r[0], r[1], r[2], r[3], r[4]), []).append(i)
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    print('%d spot identities appear more than once out of %d rows' % (len(dup), len(live)))
    for k, v in sorted(dup.items(), key=lambda x: x[1][0])[:40]:
        vals = [fmt(live[i], n) for i in v]
        pv = [fmt(pub[i], n) for i in v]
        print('  %s %s rows %s live[%s] pub[%s]' % (k[0], k[3][:26], v, ' | '.join(vals), ' | '.join(pv)))

    print('\n=== identical day arrays repeated across districts in the live tab ===')
    byvals = {}
    for i, r in enumerate(live):
        if r[6]:
            byvals.setdefault(tuple(r[6]), []).append((i, r[0], r[3]))
    rep = {k: v for k, v in byvals.items() if len(v) > 1 and len({x[1] for x in v}) > 1}
    for k, v in sorted(rep.items(), key=lambda x: -len(x[1]))[:15]:
        print('  %s -> %s' % (list(k), v))

    print('\n=== district totals, published vs live vs a lag-2 Karak re-key ===')

    def tot(rows):
        out = {}
        for r in rows:
            out[r[0]] = out.get(r[0], 0) + sum(v for v in r[6] if v)
        return out

    tp, tl = tot(pub), tot(live)
    fixed = [list(r) for r in live]
    for i in range(114, 121):
        fixed[i][6] = list(live[i + 2][6])
    for i in (121, 122):
        fixed[i][6] = []
    tf = tot(fixed)
    for d in sorted(set(tp) | set(tl)):
        if tp.get(d, 0) != tl.get(d, 0) or tl.get(d, 0) != tf.get(d, 0):
            print('  %-10s published %6d | as filed %6d | re-keyed %6d' % (d, tp.get(d, 0), tl.get(d, 0), tf.get(d, 0)))
    print('  KP total published %d | as filed %d | re-keyed %d' % (sum(tp.values()), sum(tl.values()), sum(tf.values())))


if __name__ == '__main__':
    main()
