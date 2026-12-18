"""Decide whether the tab's repeated Nowshera rows are one section or two team categories.

The register tab carries two blocks - teams approved for an additional 6 days and for an
additional 3 days - so the same spot can legitimately be listed twice with different team
counts. If the repeated rows share a section, identical figures in both halves are a paste
and the day totals double-count; if they sit in different blocks, they are separate teams
and both halves are real.

This prints the sheet row number, the raw district cell and the teams count for every
repeated spot identity, plus the section header rows the intake skips.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openpyxl
import extract_ctran as ec

XLSX = os.path.join(HERE, '_xfer_transit_1218.xlsx')
SPOT_ROWS = None


def main():
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    ws = wb[ec.SPOT_TAB]
    raw = [[ec.cell(c.value) for c in r] for r in ws.iter_rows()]
    print('tab has %d sheet rows, %d columns' % (len(raw), max(len(r) for r in raw)))
    print('header: %s' % ' | '.join(ec.squeeze(x) for x in raw[0][:18]))

    print('\n=== rows that are not spot rows (blank name) but carry text ===')
    for i, r in enumerate(raw):
        name = ec.squeeze(r[3]) if len(r) > 3 else ''
        if name:
            continue
        txt = ' '.join(ec.squeeze(x) for x in r[:8]).strip()
        if txt:
            print('  sheet row %2d: %s' % (i + 1, txt[:120]))

    pairs = list(zip(range(88, 114), range(534, 560)))
    print('\n=== repeated Nowshera identities: payload index -> sheet row, tehsil, spot, type, teams ===')
    spots = [i for i, r in enumerate(raw) if ec.squeeze(r[3]) if i]
    # rebuild with intake so payload index maps to a sheet row
    ur = json.load(open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
    reg_map = {x[0]: x[3] for x in ur['r']}
    audit = {k: 0 for k in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                            'total_blank_children', 'zero_team_rows', 'zero_cells')}
    rows = ec.read_spot_tab(ws, reg_map, dict(audit, repair_untested=[], repair_restated=[]))
    idx = []
    k = 0
    for i, r in enumerate(raw):
        if i and ec.squeeze(r[3]):
            idx.append(i + 1)
    for a, b in pairs:
        ra, rb = rows[a], rows[b]
        print('  pub%-4d sheet%-4d %-13.13s %-30.30s type=%-10.10s teams=%-3s | pub%-4d sheet%-4d '
              '%-13.13s %-30.30s type=%-10.10s teams=%-3s  %s' % (
                  a, idx[a], ra[1], ra[3][:30], ra[4], ra[5],
                  b, idx[b], rb[1], rb[3][:30], rb[4], rb[5],
                  'SAME TEAMS' if ra[5] == rb[5] else 'different teams'))

    print('\n=== teams summed per section, to see whether the halves are additive ===')
    tot_up = sum(rows[i][5] for i in range(88, 114))
    tot_lo = sum(rows[i][5] for i in range(534, 560))
    print('  rows 88-113 teams %d | rows 534-559 teams %d' % (tot_up, tot_lo))


if __name__ == '__main__':
    main()
