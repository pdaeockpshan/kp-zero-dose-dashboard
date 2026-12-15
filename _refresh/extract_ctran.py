"""Build the special approved transit teams payload (const CTRAN) from the owner's sheet.

Usage: python _refresh/extract_ctran.py [--xlsx PATH] [--out PATH] [--self-test]
Prints: SRC ctran <path> then OK ctran <chars> <summary>, or ERR ctran <reason>

Source: `10 days SIA Transit` (shared Google sheet, read with the anonymous
`export?format=xlsx` route - no cookies, no owner session). Two tabs are used:
`approved teams` (the register: district lines, teams, members, status) and
`District wise details` (the spot register the districts file into).
`Copy of District wise details` is the sheet's own stale duplicate and is never
read - it lags the live tab by whole filing days.
`Sheet3` is empty.

The spot tab is the only filing channel, so a rebuild follows it exactly: rows are
added, renamed and merged there as the owner cleans the register. Nothing is unioned
with an earlier read - a spot that left the tab leaves the payload too, and the row
count printed at intake is the tab's own line count.

Three source defects are handled deliberately rather than quietly:
  * 24 rows carry a number in the `District` column (a stray paste over the label).
    Their district is resolved from the UC code against `out/ucreg.json`; a code that
    is not in the register aborts instead of guessing.
  * District spellings drift (`charsadda`, `Lakki Marwat`, `Nowshera` on a Miranshah
    spot) and are mapped onto the dashboard's own district keys.
  * The tab's `Total Coverage During the SIA` column does not add back to the day
    columns for some rows, so the day columns rule and the gap is reported.

`Coverage on Day-N` columns are positional: the array stored at index 6 is day-indexed
(index 0 = Day-1) with null for a day the spot skipped. Only trailing nulls are trimmed.
Nothing person-level exists on either tab and nothing person-level is taken.
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SPOT_TAB = 'District wise details'
REG_TAB = 'approved teams'
DISTRICT_MAP = {
    'ABBOTTABAD': 'ABOTABAD',
    'CHARSADDA': 'CHARSADA',
    'LAKKI MARWAT': 'LAKKIMRWT',
    'D.I. KHAN': 'DIKHAN',
    'D.I. KHAN': 'DIKHAN',
    'DIR UPPER': 'DIRUPPER',
    'DIR LOWER': 'DIRLOWER',
    'KURRAM': 'KURRAM',
    'NOWSHERA': 'NOWSHERA',
    'WAZIR-NORTH': 'WAZIR-N',
    'NORTH WAZIRISTAN': 'WAZIR-N',
}
# Miranshah spots sit in North Waziristan although the sheet's district cell reads
# "Nowshera" for two of the rows - the UC name settles it.
MIRANSHAH = 'WAZIR-N'
DAYS = 10


def cell(v):
    return '' if v is None else v


def squeeze(v):
    return ' '.join(str(cell(v)).replace('\u00a0', ' ').split()).strip()


def num(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        return int(v) if float(v).is_integer() else float(v)
    t = str(v).strip().replace(',', '')
    if not t:
        return None
    try:
        f = float(t)
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


def resolve_district(raw, uccode, ucname, reg_map):
    """Map the sheet's district cell onto a dashboard district key."""
    if isinstance(raw, (int, float)):
        d = reg_map.get(uccode)
        if not d:
            raise SystemExit('ERR ctran numeric district cell and UC code %s is not in ucreg' % uccode)
        return d, 'numeric'
    name = squeeze(raw)
    if not name:
        raise SystemExit('ERR ctran blank district for UC %s' % uccode)
    # Miranshah is in North Waziristan; two of its rows carry another district label.
    if ucname.upper().startswith('MIRANSHAH'):
        return MIRANSHAH, 'miranshah'
    key = DISTRICT_MAP.get(name.upper(), re.sub(r'[^A-Z]', '', name.upper()))
    return key, 'name'


def read_spot_tab(ws, reg_map, audit):
    rows = [[cell(c.value) for c in r] for r in ws.iter_rows()]
    hdr = rows[0] if rows else []
    joined = ' | '.join(squeeze(h).lower() for h in hdr)
    if 'name of spot' not in joined or 'coverage on day-1' not in joined:
        raise SystemExit('ERR ctran spot tab header changed: %s' % joined[:160])
    out = []
    seen = {}
    for i, r in enumerate(rows[1:], start=2):
        spot = squeeze(r[3]) if len(r) > 3 else ''
        if not spot:
            continue
        uccode = ''
        raw_code = cell(r[2]) if len(r) > 2 else ''
        n_code = num(raw_code)
        if n_code is not None:
            uccode = str(int(n_code))
        else:
            uccode = squeeze(raw_code)
        district, how = resolve_district(cell(r[0]) if r else '', uccode, squeeze(r[1]), reg_map)
        if how != 'name':
            audit['district_fixed'] += 1
        teams = num(cell(r[5]) if len(r) > 5 else '') or 0
        days = []
        for k in range(DAYS):
            v = num(cell(r[6 + k])) if 6 + k < len(r) else None
            days.append(v)
        while days and days[-1] is None:
            days.pop()
        for v in days:
            if v is not None and v < 0:
                raise SystemExit('ERR ctran negative day value row %d' % i)
            if v == 0:
                audit['zero_cells'] += 1
        tot = num(cell(r[16]) if len(r) > 16 else '')
        filed = sum(v for v in days if v)
        if filed and tot is None:
            audit['total_blank_rows'] += 1
            audit['total_blank_children'] += filed
        elif tot is not None and tot != filed:
            audit['total_gap_rows'] += 1
            audit['total_gap'] += tot - filed
        if not teams:
            audit['zero_team_rows'] += 1
        out.append([district, squeeze(r[1]), uccode, spot, squeeze(r[4]), teams, days])
        seen[district] = seen.get(district, 0) + 1
    audit['districts'] = len(seen)
    return out


def read_reg_tab(ws):
    rows = [[cell(c.value) for c in r] for r in ws.iter_rows()]
    reg = []
    block = None
    for r in rows:
        first = squeeze(r[0]) if r else ''
        line = ' '.join(squeeze(x) for x in r[:3]).lower()
        if 'additional 6 days' in line:
            block = 'MT'
            continue
        if 'additional 3 days' in line:
            block = 'SMT'
            continue
        if block is None or not first:
            continue
        if first.lower() in ('district', 'teams', 'total'):
            continue
        t, m = num(r[1]) if len(r) > 1 else None, num(r[2]) if len(r) > 2 else None
        if t is None:
            continue
        reg.append([re.sub(r'[^A-Z]', '', first.upper()), t, m or 0, block, squeeze(r[3]) if len(r) > 3 else ''])
    if len(reg) < 10:
        raise SystemExit('ERR ctran register tab parsed only %d lines' % len(reg))
    mt = [x for x in reg if x[3] == 'MT']
    if sum(x[1] for x in mt) != 323 and len(mt) < 15:
        raise SystemExit('ERR ctran MT block lost its district lines')
    return reg


def js(v):
    if v is None:
        return 'null'
    if isinstance(v, (int, float)):
        return str(v)
    # The published block quotes with single marks; a spot name carrying an
    # apostrophe falls back to JSON's double-quote form rather than escaping.
    if "'" not in v and '\\' not in v:
        return "'%s'" % v
    return json.dumps(v, ensure_ascii=False)


def emit(payload):
    per = []
    rows = ['[' + ','.join(js(x) for x in row) + '],' for row in payload['reg']]
    for i in range(0, len(rows), 3):
        per.append('  ' + ' '.join(rows[i:i + 3]))
    body = ['const CTRAN={read:%s,' % js(payload['read']), ' reg:[']
    body.extend(per)
    body.append(' ],')
    body.append(' spots:[')
    for row in payload['spots']:
        cells = ','.join(js(x) for x in row[:6])
        days = ','.join('null' if v is None else str(v) for v in row[6])
        body.append('  [%s,[%s]],' % (cells, days))
    body[-1] = body[-1].rstrip(',')
    body.append(' ]')
    body.append('};')
    return '\n'.join(body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xlsx', default=os.path.join(HERE, '_xfer_transit_1215c.xlsx'))
    ap.add_argument('--ucreg', default=os.path.join(HERE, 'out', 'ucreg.json'))
    ap.add_argument('--out', default=os.path.join(HERE, 'out', 'ctran.json'))
    ap.add_argument('--js', default=os.path.join(HERE, 'out', 'ctran_block.js'))
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()

    import openpyxl
    if not os.path.exists(a.xlsx):
        raise SystemExit('ERR ctran missing source %s' % a.xlsx)
    print('SRC ctran %s' % a.xlsx)
    ur = json.load(open(a.ucreg, encoding='utf-8'))
    reg_map = {r[0]: r[3] for r in ur['r']}

    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    for t in (SPOT_TAB, REG_TAB):
        if t not in wb.sheetnames:
            raise SystemExit('ERR ctran tab %s missing from %s' % (t, wb.sheetnames))
    audit = {'district_fixed': 0, 'total_gap_rows': 0, 'total_gap': 0,
             'total_blank_rows': 0, 'total_blank_children': 0,
             'zero_team_rows': 0, 'zero_cells': 0, 'districts': 0}
    spots = read_spot_tab(wb[SPOT_TAB], reg_map, audit)
    reg = read_reg_tab(wb[REG_TAB])

    day_sp = [0] * DAYS
    day_tot = [0] * DAYS
    for r in spots:
        for k, v in enumerate(r[6]):
            # A filed 0 is a figure the register reported, not a blank: the page
            # counts it as filed (r[6][d-1] != null), so the tally must too.
            if v is not None:
                day_sp[k] += 1
                day_tot[k] += v
    days = [{'day': k + 1, 'spots': day_sp[k], 'children': day_tot[k]} for k in range(DAYS) if day_sp[k]]
    filed = sum(day_tot)
    teams = sum(r[5] for r in spots)
    payload = {
        'read': datetime.date.today().isoformat(),
        'src': '10 days SIA Transit sheet, tabs %s + %s (anonymous export)' % (SPOT_TAB, REG_TAB),
        'reg': reg,
        'spots': spots,
        'days': days,
        'filed': filed,
        'teams': teams,
        'audit': audit,
    }
    block = emit(payload)
    print('OK ctran %d chars | %d register lines | %d spots | %s | filed %d | teams %d | district cells fixed %d | filed-zero cells %d | total cell blank on %d rows carrying %d | total cell disagrees on %d rows by %d | %d districts' % (
        len(block), len(reg), len(spots),
        ' + '.join('D%d %d/%d' % (d['day'], d['spots'], d['children']) for d in days),
        filed, teams, audit['district_fixed'], audit['zero_cells'],
        audit['total_blank_rows'], audit['total_blank_children'],
        audit['total_gap_rows'], audit['total_gap'], audit['districts']))

    if a.self_test:
        assert sum(d['children'] for d in days) == filed
        for r in spots:
            assert isinstance(r[6], list) and (not r[6] or r[6][-1] is not None), r
            assert re.match(r'^[A-Z0-9\-]+$', r[0]), r
            assert all(v is None or isinstance(v, int) for v in r[6]), r
        assert 'undefined' not in block
        assert block.startswith("const CTRAN={read:'"), 'header not single-quoted'
        assert block.count('{') == block.count('}') and block.count('[') == block.count(']'), 'unbalanced literals'
        assert block.count('\n  [') == len(spots) + (len(reg) + 2) // 3, 'row lines missing from block'
        print('SELFTEST ctran ok')
        return

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False)
    with open(a.js, 'w', encoding='utf-8', newline='\n') as f:
        f.write(block)
    print('WROTE %s (%d bytes) and %s (%d bytes)' % (a.out, os.path.getsize(a.out), a.js, os.path.getsize(a.js)))


if __name__ == '__main__':
    main()
