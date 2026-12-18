# -*- coding: utf-8 -*-
"""Rebuild the transit intake workbook from the anonymous gviz CSV channel, no cookies.

`extract_ctran.py` reads an xlsx, but the sanctioned source channel for this shared sheet is the
per-tab gviz CSV export (the sheet renders on a canvas, so a DOM read returns nothing, and the
xlsx export route was refused). This script is the bridge: fetch each candidate tab, decide which
tab is which by its own header text rather than by its position, and write the two-sheet workbook
the extractor expects.

Identification matters. The spot tab is the one carrying "Name of Spot" plus "Coverage on Day-1";
the register is the one carrying "Additional 6 days". A gids-to-names guess has been wrong before,
so both are asserted here and an unrecognised tab aborts the capture.

Numeric cells stay numeric: the extractor resolves the sheet's 24 "number pasted over the district
label" rows by testing `isinstance(raw, (int, float))`, so writing everything as text would turn a
detectable defect into a blank district and an abort.

Usage: python _refresh/_ctran_capture_1218.py [--out _refresh/_xfer_transit_1218g.xlsx]
"""
import argparse
import csv
import io
import os
import re
import sys
import urllib.request

import openpyxl

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
DOC = '1hziJ5ecTwapZOKXqiyfolPKVX4gJLlv0fMiNvZcUkmE'
SPOT_TAB = 'District wise details'
REG_TAB = 'approved teams'
# gid candidates for this workbook; the tab strip can gain tabs, so each is classified by header.
GIDS = ['1064465878', '0']
NUMERIC = re.compile(r'^-?\d+(\.\d+)?$')


def fetch(gid):
    url = 'https://docs.google.com/spreadsheets/d/%s/gviz/tq?tqx=out:csv&headers=1&gid=%s' % (DOC, gid)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read().decode('utf-8-sig', 'replace')
    return url.split('?')[0], list(csv.reader(io.StringIO(raw)))


def classify(rows):
    def line(i, n):
        return ' '.join(str(c or '') for c in (rows[i] if len(rows) > i else [])[:n]).lower()
    head = line(0, 12) + ' | ' + line(1, 4)
    if 'name of spot' in head and 'coverage on day-1' in head:
        return SPOT_TAB
    if 'additional 6 days' in head or 'approved team' in head:
        return REG_TAB
    return None


def put(ws, rows):
    for i, r in enumerate(rows, 1):
        for j, v in enumerate(r, 1):
            v = (v or '').strip()
            if not v:
                continue
            ws.cell(row=i, column=j).value = float(v) if NUMERIC.match(v) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '_xfer_transit_1218g.xlsx'))
    a = ap.parse_args()
    found = {}
    for gid in GIDS:
        url, rows = fetch(gid)
        name = classify(rows)
        body = [r for r in rows[1:] if any((c or '').strip() for c in r)]
        print('gid %-12s rows %5d  ->  %s' % (gid, len(rows), name or 'UNRECOGNISED'))
        print('   header: %s' % ' | '.join((rows[0] if rows else [])[:7]))
        if name is None:
            raise SystemExit('ERR ctran capture: gid %s is not a tab this intake reads' % gid)
        if name in found:
            raise SystemExit('ERR ctran capture: tab %s came back twice (%s, %s)' % (name, gid, found[name][0]))
        found[name] = (gid, rows)
    for name in (SPOT_TAB, REG_TAB):
        if name not in found:
            raise SystemExit('ERR ctran capture: tab %s never came back' % name)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name in (REG_TAB, SPOT_TAB):
        put(wb.create_sheet(name), found[name][1])
    wb.save(a.out)
    spot = found[SPOT_TAB][1]
    hdr = spot[0]
    day_cols = [i for i, h in enumerate(hdr) if 'coverage on day' in (h or '').strip().lower()]
    filed = sum(int(float((r[i] or '0').replace(',', '')))
                for r in spot[1:] if len(r) > 3 and (r[3] or '').strip()
                for i in day_cols if (r[i] if i < len(r) else '').strip()
                and NUMERIC.match((r[i] or '').strip().replace(',', '')))
    print('OK ctran capture %s | spot rows %d | day columns %d | filed children %s'
          % (os.path.basename(a.out), len([r for r in spot[1:] if len(r) > 3 and (r[3] or '').strip()]),
             len(day_cols), format(filed, ',')))
    print('   gids %s' % {k: v[0] for k, v in found.items()})


if __name__ == '__main__':
    main()
