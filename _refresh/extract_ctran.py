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
  * The tab's `Coverage on Day-N` columns do not add back to the `Total Coverage
    During the SIA` column for some rows, so the day columns rule and the gap is reported.

A fourth is repaired against the published payload rather than accepted. A district can re-paste its
day columns from a stale copy of the tab, so the block lands a row or two below the spot names it
belongs to. Every label, UC code, type and team count stays in place and the block simply arrives
offset, so the only instrument that can see it is continuity with the previous read: a run of rows that
contradict their own published history while the row a fixed distance below them reproduces it exactly.
The offset is measured on the whole tab rather than inside a district because a paste made near a block
boundary pulls in the tail of the district above - that is what happened to Karak on 17-Dec, where a
copy of Nowshera's last spots plus Karak's own filed rows landed two rows low over Karak rows 114-122.
So each distance is tested for maximal runs, a run must be at least three rows long to count as a
re-paste, and two distances explaining the same row abort the read, because guessing an attribution is
the failure mode this exists to prevent. A run is repaired by moving its figures back up onto the names
whose history they continue and returning the run's tail rows to the figures the tab held for them
before the paste, and the whole thing is disclosed in the `fix` line. A re-paste from a stale block
changes totals - some rows carry another spot's figures and the tail rows carry copies - so the children
that come off are counted and reported. Rows that contradict their own history without forming a run are
a district correcting a figure: new data, so it publishes as filed and is reported as restated. See --prev.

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


def aligned(r):
    """A spot row's identity apart from its label, so a sheet-side rename is not a moved row."""
    return (r[0], r[2], r[4], r[5])


def same_row(a, b):
    """True when row b still sits where row a sat.

    Besides an unchanged identity, a district filling a blank UC code or correcting a
    spot-type label leaves the same spot name in the same district on the same row -
    that is enrichment of a row, not a moved row, and must not disable the repair.
    """
    if aligned(a) == aligned(b) or (a[0] == b[0] and a[3] == b[3]):
        return True
    # A row the previous read held without a UC code can be relabelled (name and type)
    # alongside the code being filled; district, UC and team count still pin it in place.
    return not a[2] and bool(b[2]) and a[0] == b[0] and a[1] == b[1] and a[5] == b[5]


def day(row, k):
    """The figure a row filed for day index k, or None when it never filed that day."""
    return row[6][k] if k < len(row[6]) else None


def filed(row):
    return [(k, v) for k, v in enumerate(row[6]) if v is not None]


def continues(new_row, old_row):
    """Every figure the older row filed reappears on the live row."""
    f = filed(old_row)
    return bool(f) and all(day(new_row, k) == v for k, v in f)


def contradicts(new_row, old_row):
    f = filed(old_row)
    return any(day(new_row, k) != v for k, v in f)


def shift_runs(old, new, min_rows=3, max_lag=3):
    """Maximal runs of tab rows whose day columns arrive `lag` rows BELOW their own spot names.

    Returns [(start, end, lag)] over inclusive payload indices of the rows whose figures were pushed
    down, so the rows that must be re-keyed are exactly start..end. Row i counts as displaced for
    distance L when it contradicts the history published against its own spot name AND the row L below
    it reproduces that history. Testing from the displaced row rather than from the row that received
    the copy is what makes the run start where the paste starts: Karak's first row carries a copy that
    was stale even against the previous read, so it matches nothing above it, but the copy two rows
    below it carries its own filed history and says so. A row with nothing filed yet cannot be
    contradicted, so a first-time filing never reads as a paste.
    """
    if len(old) != len(new):
        return []
    runs = []
    for lag in range(1, max_lag + 1):
        hit = [i for i in range(len(new) - lag)
               if contradicts(new[i], old[i]) and continues(new[i + lag], old[i])]
        i = 0
        while i < len(hit):
            j = i
            while j + 1 < len(hit) and hit[j + 1] == hit[j] + 1:
                j += 1
            if j - i + 1 >= min_rows:
                runs.append((hit[i], hit[j], lag))
            i = j + 1
    return runs


def repair(spots, prev, audit):
    """Move re-pasted day columns back onto the spot names whose history they continue.

    Returns (spots, [notes]). Index alignment is only safe while the tab holds the same spot in the
    same place, so a row added or removed anywhere leaves every district reported as untested.
    """
    if len(prev) != len(spots) or any(not same_row(a, b) for a, b in zip(prev, spots)):
        diff = next((i for i in range(min(len(prev), len(spots))) if not same_row(prev[i], spots[i])), None)
        audit['repair_untested'].append('tab rows or spot identities changed (%d against %d rows%s), so no '
                                        'row-index continuity exists to test'
                                        % (len(spots), len(prev), '' if diff is None else ' at row %d' % diff))
        return [list(r) for r in spots], []

    runs = shift_runs(prev, spots)
    covered = {}
    for s, e, lag in runs:
        for i in range(s, e + 1):
            covered.setdefault(i, []).append(lag)
    clash = {i: v for i, v in covered.items() if len(v) > 1}
    if clash:
        raise SystemExit('ERR ctran %d rows are explained by more than one paste distance (%s), so none is '
                         'trusted' % (len(clash), sorted(clash.items())[:6]))

    out = [list(r) for r in spots]
    notes = []
    for s, e, lag in runs:
        # Rows s..e hold copies of the figures belonging to rows s-lag..e-lag, so each of them is
        # re-keyed from the row `lag` below it. Rows e+1..e+lag hold the tail of the same copy - the
        # figures for spots that were already re-keyed inside this run - so they go back to whatever
        # the previous read held for them instead of keeping a second copy.
        head = list(range(s, min(s + lag, e + 1)))
        tail = list(range(e + 1, min(e + lag + 1, len(spots))))
        window = list(range(s, min(e + lag + 1, len(spots))))
        before = sum(v for i in window for v in spots[i][6] if v is not None)
        moved = 0
        for i in range(s, e + 1):
            if list(spots[i][6]) != list(spots[i + lag][6]):
                moved += 1
            out[i][6] = list(spots[i + lag][6])
        reverted = 0
        for i in tail:
            if list(spots[i][6]) != list(prev[i][6]):
                reverted += 1
            out[i][6] = list(prev[i][6])
        after = sum(v for i in window for v in out[i][6] if v is not None)
        dropped = sum(v for i in head for v in spots[i][6] if v is not None)
        across = sorted({spots[i - lag][0] for i in head} - {spots[s][0]})
        audit['repair_rows'] += moved
        audit['repair_restored'] += reverted
        audit['repair_dropped'] += dropped
        audit['repair_delta'] += before - after
        audit['repair_runs'].append([s, e, lag])
        notes.append('%s rows %d-%d: the tab files their day columns %d rows below the spots they belong '
                     'to, so every figure is published against the spot name whose history it continues. '
                     '%d row%s re-keyed, %d tail row%s returned to the figures the previous read held, and '
                     'the %d children sitting on rows %d-%d come off the register because those rows hold '
                     'copies of %s%s - so the filed total for the window moves %+d.'
                     % (spots[s][0], s, e, lag,
                        moved, '' if moved == 1 else 's',
                        reverted, '' if reverted == 1 else 's',
                        dropped, s, min(s + lag - 1, e),
                        ' and '.join('%s %s' % (spots[i - lag][0], spots[i - lag][3]) for i in head) or 'nothing',
                        '' if not across else ', and the copy reaches back into ' + ' and '.join(across),
                        -(before - after)))
    hit = set()
    for s, e, lag in runs:
        hit.update(range(s, e + lag + 1))
    for d in sorted({r[0] for r in spots}):
        br = [i for i, r in enumerate(spots) if r[0] == d and i not in hit and contradicts(out[i], prev[i])]
        if not br:
            continue
        # A restatement has two very different reasons, and the caption must not guess. When the row's new
        # figures reproduce what a second listing of the SAME spot files, the tab simply kept the two copies
        # in step, so the children are counted twice. When they reproduce another spot's history, the read
        # says so and still follows the sheet.
        why = []
        for i in br:
            if not filed(prev[i]):
                why.append('row %d files for the first time' % i)
                continue
            twin = [j for j in range(len(prev)) if j != i and aligned(prev[j]) == aligned(prev[i])
                    and filed(prev[j]) and continues(out[i], prev[j])]
            other = [j for j in range(len(prev)) if j != i and aligned(prev[j]) != aligned(prev[i])
                     and filed(prev[j]) and continues(out[i], prev[j])]
            if twin:
                why.append('row %d now repeats what the same spot files at row %d, so the pair counts those '
                           '%d children twice' % (i, twin[0], sum(v for v in out[i][6] if v is not None)))
            elif other:
                why.append('row %d carries figures that %s at row %d had already filed' % (i, spots[other[0]][3], other[0]))
            else:
                why.append('row %d is a new figure for a name that had filed %s' % (
                    i, ', '.join('_' if v is None else str(v) for v in prev[i][6])))
        audit['repair_restated'].append('%s (%d row%s: %s) - %s' % (
            d, len(br), '' if len(br) == 1 else 's', ', '.join(str(x) for x in br[:8]), '; '.join(why)))
    return out, notes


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
    body = ['const CTRAN={read:%s,fix:%s,rest:%s,' % (js(payload['read']), js(payload.get('fix', '')),
                                                       js(payload.get('rest', ''))), ' reg:[']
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
    ap.add_argument('--prev', default=os.path.join(HERE, 'out', 'ctran.json'))
    ap.add_argument('--read', default=None,
                    help='date the sheet was actually read; the stamp is the source vintage, not the build time')
    ap.add_argument('--no-repair', action='store_true',
                    help='skip the name-anchored re-key; a displaced district then aborts the read')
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
             'zero_team_rows': 0, 'zero_cells': 0, 'districts': 0,
             'repair_rows': 0, 'repair_untested': [], 'repair_restated': [],
             'repair_runs': [], 'repair_restored': 0, 'repair_dropped': 0, 'repair_delta': 0}
    spots = read_spot_tab(wb[SPOT_TAB], reg_map, audit)
    reg = read_reg_tab(wb[REG_TAB])

    # The previous read is the only instrument that can tell a fresh filing from a re-paste, because a
    # district that pastes a stale block leaves every label and team count in place. A tab whose rows
    # moved is reported as untested rather than repaired, since row continuity is what the test needs.
    fix = ''
    notes = []
    raw = [list(r[:6]) + [list(r[6])] for r in spots]
    raw_filed = sum(v for r in spots for v in r[6] if v is not None)
    prev = None
    if os.path.exists(a.prev):
        prev = json.load(open(a.prev, encoding='utf-8'))
        prev_spots = prev['spots']
        runs = shift_runs(prev_spots, spots)
        if a.no_repair:
            if runs:
                raise SystemExit('ERR ctran day columns off their spot names, no repair run: %s' % runs)
        else:
            spots, notes = repair(spots, prev_spots, audit)
            assert not shift_runs(prev_spots, spots), 'a re-paste survived the repair, so it was only part applied'
            assert sum(v for r in spots for v in r[6] if v is not None) == raw_filed - audit['repair_delta'], \
                'the reported delta does not match the figures the re-key actually moved'
            fix = ' | '.join(notes)
            if not notes and prev.get('fix') and raw == prev_spots:
                # A re-run over a read that was already re-keyed: the sheet defect is still
                # there, so the disclosure must survive rather than quietly vanish.
                fix = prev['fix']
                notes = prev.get('fixes', [fix])
    else:
        audit['repair_untested'].append('no previous payload at %s' % a.prev)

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
        'read': a.read or datetime.date.today().isoformat(),
        'src': '10 days SIA Transit sheet, tabs %s + %s (anonymous export)' % (SPOT_TAB, REG_TAB),
        'reg': reg,
        'spots': spots,
        'days': days,
        'filed': filed,
        'teams': teams,
        'fix': fix,
        'fixes': notes,
        # Carried separately from `fix` because the page must not blur the two: `fix` is what this
        # register moved onto its own spot names, `rest` is what a district changed for itself.
        'rest': ' | '.join(audit['repair_restated']),
        'audit': audit,
    }
    block = emit(payload)
    print('OK ctran %d chars | %d register lines | %d spots | %s | filed %d | teams %d | district cells fixed %d | filed-zero cells %d | total cell blank on %d rows carrying %d | total cell disagrees on %d rows by %d | %d districts' % (
        len(block), len(reg), len(spots),
        ' + '.join('D%d %d/%d' % (d['day'], d['spots'], d['children']) for d in days),
        filed, teams, audit['district_fixed'], audit['zero_cells'],
        audit['total_blank_rows'], audit['total_blank_children'],
        audit['total_gap_rows'], audit['total_gap'], audit['districts']))
    print('%s ctran re-key | %d rows moved onto their own spot names | %d tail rows reverted | %d children '
          'dropped | filed %+d | runs %s | restated %s | untested %s' % (
        'FIX' if fix else 'NOFIX', audit['repair_rows'], audit['repair_restored'], audit['repair_dropped'],
        -audit['repair_delta'], audit['repair_runs'] or 'none',
        '; '.join(audit['repair_restated']) or 'none',
        '; '.join(audit['repair_untested']) or 'none'))
    for note in notes:
        print('FIX ctran %s' % note)

    if a.self_test:
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', payload['read']), payload['read']
        assert sum(d['children'] for d in days) == filed
        for r in spots:
            assert isinstance(r[6], list) and (not r[6] or r[6][-1] is not None), r
            assert re.match(r'^[A-Z0-9\-]+$', r[0]), r
            assert all(v is None or isinstance(v, int) for v in r[6]), r
        assert 'undefined' not in block
        assert block.startswith("const CTRAN={read:'"), 'header not single-quoted'
        assert ",fix:'" in block.split('\n')[0], 'header carries no fix line'
        assert ",rest:'" in block.split('\n')[0], 'header carries no restatement line'
        assert block.count('{') == block.count('}') and block.count('[') == block.count(']'), 'unbalanced literals'
        assert block.count('\n  [') == len(spots) + (len(reg) + 2) // 3, 'row lines missing from block'
        # The rule itself, proved on a synthetic tab, so it does not depend on the sheet still carrying
        # the defect: a stale 7-row block pasted two rows low, so the first two copies belong to the
        # district above, rows 0-1 keep filing their own new day, and the tail rows end up holding a
        # second copy of figures that were already filed.
        def mk(d, name, vals, code=None):
            return [d, 'T', code or name, name, 'ADDA', 1, list(vals)]
        stale = [mk('A', 'a1', [1, 1]), mk('A', 'a2', [2, 2]), mk('B', 'b1', [3, 3]),
                 mk('B', 'b2', [4, 4]), mk('B', 'b3', [5, 5]), mk('B', 'b4', [6, 6]),
                 mk('B', 'b5', [7, 7]), mk('B', 'b6', [8, 8]), mk('B', 'b7', [])]
        pasted = [mk('A', 'a1', [1, 1, 9]), mk('A', 'a2', [2, 2, 8]), mk('B', 'b1', [1, 1]),
                  mk('B', 'b2', [2, 2]), mk('B', 'b3', [3, 3]), mk('B', 'b4', [4, 4]),
                  mk('B', 'b5', [5, 5]), mk('B', 'b6', [6, 6]), mk('B', 'b7', [7, 7])]
        got = shift_runs(stale, pasted)
        assert got == [(2, 6, 2)], got
        assert not shift_runs(stale, pasted, min_rows=6), 'a run under the threshold was taken as a paste'
        au = dict(audit, repair_rows=0, repair_restored=0, repair_dropped=0, repair_delta=0,
                  repair_runs=[], repair_untested=[], repair_restated=[])
        fixed, fnote = repair(pasted, stale, au)
        assert [r[6] for r in fixed] == [[1, 1, 9], [2, 2, 8], [3, 3], [4, 4], [5, 5], [6, 6],
                                         [7, 7], [8, 8], []], [r[6] for r in fixed]
        assert not shift_runs(stale, fixed), 'the synthetic paste was not cleared'
        assert (au['repair_rows'], au['repair_restored'], au['repair_dropped'], au['repair_delta']) \
            == (5, 2, 6, -10), au
        assert len(fnote) == 1 and 'B rows 2-6' in fnote[0] and 'reaches back into A' in fnote[0], fnote
        assert not au['repair_restated'], au['repair_restated']
        # A single row correcting its own figure is new data, not a paste: nothing may be moved for it
        # and the read must not abort.
        restated = [list(r) for r in stale]
        restated[3][6] = [4, 9]
        assert not shift_runs(stale, restated), shift_runs(stale, restated)
        au2 = dict(au, repair_rows=0, repair_restored=0, repair_dropped=0, repair_delta=0,
                   repair_runs=[], repair_untested=[], repair_restated=[])
        kept, n2 = repair(restated, stale, au2)
        assert kept == restated and not n2, (kept, n2)
        assert len(au2['repair_restated']) == 1 and au2['repair_restated'][0].startswith('B (1 row: 3) - row 3 is a new figure'), au2['repair_restated']
        # A row that restates by repeating a second listing of the SAME spot is a double count, not a
        # correction, and the disclosure has to say which one the reader is looking at.
        twin = [mk('B', 'z1', [1, 1], '9001'), mk('B', 'z2', [2, 2]), mk('B', 'z3', [3, 3]),
                mk('B', 'z4', [4, 4]), mk('B', 'z1', [7, 7], '9001'), mk('B', 'z5', [])]
        twin_live = [list(r) for r in twin]
        twin_live[0][6] = [7, 7, 3]
        twin_live[4][6] = [7, 7, 3]
        au3 = dict(au, repair_rows=0, repair_restored=0, repair_dropped=0, repair_delta=0,
                   repair_runs=[], repair_untested=[], repair_restated=[])
        _, n3 = repair(twin_live, twin, au3)
        assert not n3 and not au3['repair_rows'], (n3, au3)
        assert 'repeats what the same spot files at row 4' in au3['repair_restated'][0] \
            and 'twice' in au3['repair_restated'][0], au3['repair_restated']
        # The whole point of the repair: after it, no row reproduces another name's filed history in a
        # run, and every row that still contradicts its own past is disclosed as restated.
        if prev is not None:
            inside = set()
            for s, e, lag in audit['repair_runs']:
                inside.update(range(s, e + lag + 1))
            for i, r in enumerate(spots):
                if contradicts(r, prev_spots[i]) and i not in inside:
                    assert any(d.split(' (')[0] == r[0] for d in audit['repair_restated']), \
                        'row %d (%s %s) contradicts its own published history unreported' % (i, r[0], r[3])
            if fix:
                assert audit['repair_rows'], 'a fix line was published with no rows moved'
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
