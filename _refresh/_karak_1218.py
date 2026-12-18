"""Print the Karak block of the transit spot tab, sheet-row anchored, across captures.

Usage: python _refresh/_karak_1218.py
The point is to separate a *row displacement* (names move with their numbers, so the
block is self-consistent) from a *column paste* (names stay, numbers move, so every
spot's history is mis-attributed). Only the sheet's own row numbers can tell.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import openpyxl
from extract_ctran import SPOT_TAB, DAYS, squeeze, num, resolve_district, cell
import json

UCREG = json.load(open(os.path.join(HERE, 'out', 'ucreg.json'), encoding='utf-8'))
REG_MAP = {r[0]: r[3] for r in UCREG['r']}

FILES = ['_xfer_transit_1216c.xlsx', '_xfer_transit_1217c.xlsx',
         '_xfer_transit_1217p.xlsx', '_xfer_transit_1218b.xlsx']

for f in FILES:
    p = os.path.join(HERE, f)
    if not os.path.exists(p):
        print('MISSING %s' % f)
        continue
    wb = openpyxl.load_workbook(p, data_only=True)
    ws = wb[SPOT_TAB]
    print('\n=== %s  (spot tab %d lines)' % (f, ws.max_row))
    rows = []
    for i, r in enumerate(ws.iter_rows(), start=1):
        vals = [cell(c.value) for c in r]
        district, _ = None, None
        try:
            spot = squeeze(vals[3]) if len(vals) > 3 else ''
            if not spot:
                continue
            raw_code = vals[2] if len(vals) > 2 else ''
            n_code = num(raw_code)
            uccode = str(int(n_code)) if n_code is not None else squeeze(raw_code)
            district = resolve_district(vals[0] if vals else '', uccode, squeeze(vals[1]), REG_MAP)[0]
        except SystemExit:
            continue
        if district != 'KARAK':
            continue
        teams = num(vals[5]) if len(vals) > 5 else None
        days = [num(vals[6 + k]) if 6 + k < len(vals) else None for k in range(DAYS)]
        while days and days[-1] is None:
            days.pop()
        rows.append((i, squeeze(vals[1]), uccode, squeeze(vals[3]), squeeze(vals[4]), teams,
                     [d for d in days], num(vals[16]) if len(vals) > 16 else None))
    for r in rows:
        print(' row %3d | %-22s | %s | %-34s | %-11s | t=%s | %s | T=%s' % (
            r[0], r[1][:22], r[2], r[3][:34], r[4][:11], r[5],
            ','.join('-' if v is None else str(v) for v in r[6]), r[7]))
    print(' KARAK rows %d | day sums %s | teams %d' % (
        len(rows), [sum((r[6][k] or 0) for r in rows if k < len(r[6])) for k in range(5)],
        sum(r[5] or 0 for r in rows)))
