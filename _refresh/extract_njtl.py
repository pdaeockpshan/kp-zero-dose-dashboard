"""NID Jan-2027 activity timeline -> const NJTL (same shape as NACT).

`Timeline of activities.xlsx` is the EOC countdown calendar for the January 2027 round:
sheet 'SNID Jan 2027', row 1 month banners (C1:AC1 January 2027, AD1:AJ1 February 2027),
row 2 day numbers (6..31 Jan, 1..8 Feb), row 3 weekday letters, rows 4..31 the 28
numbered activities. Windows are cell fills as in the Nov-26 calendar:

  accent4 (theme 7)      main activity bars
  FF00B0F0               correction / re-do bars
  FFFF0000               post-campaign review bars
  accent2 (theme 5)      catch-up days and LQAS/PCM (row 22 -> q)
  accent6 (theme 9)      campaign week
  theme 0 (white) / FFFFC000 (Sundays)  grid base - never bars

Only a fill's own cell counts (the Nov-26 extractor's rule): the campaign week is one
merged cell V22:AB22, so the round's end date is read from the merged range, and the
notes merged inside the grid travel as activity text. The campaign month is asserted
against config.month and the file must not post-date the round's end.

The sheet title says "Countdown of SNIDs January 2027"; the scope workbook names the
same round 'NID JAN-27', and the payload carries camp 'NID Jan-2027' with the sheet
name in `sht` so the difference is on the page, not hidden.

Usage: python _refresh/extract_njtl.py [--out PATH]
Prints: OK njtl <json chars> <summary> | ERR njtl <reason>
"""
import argparse
import datetime
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import srcutil

DS = 'njtl'
PKT = datetime.timezone(datetime.timedelta(hours=5), 'PKT')
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
WD = ['Mon', 'Tue', 'Wed', 'Thr', 'Fri', 'Sat', 'Sun']
WD_ALT = {'Thu': 'Thr', 'Tues': 'Tue', 'Thurs': 'Thr'}
TITLES = [
    'Previous SIA action points review',
    'PEOC / divisional staff orientation',
    'District master-trainers training (PEOC)',
    'Post-campaign review + DPEC meeting',
    'Zero-dose list collection + micro plan update',
    'AIC & UCMO one-day training (micro plan updating)',
    'MP desk review + field validation (UC staff)',
    'UPEC meeting + summary micro plan to DEOC',
    'IDIMS data entry + target review',
    'Communication & social mobilization',
    'Real-time MPQA of selected UCs',
    'Course correction for failed UCs',
    'Re-MPQA if required',
    'FLW training (stall methodology)',
    'Training of defaulters',
    'Vaccine & logistics distribution',
    'District readiness meeting (DC chairs)',
    'Fixing pre-campaign issues',
    'Campaign implementation (bOPV)',
    'Market survey',
    'Zero-dose list to vaccinator',
    'Post-campaign evaluation (LQAS + PCM)',
    'LQAS/PCM investigation + UC improvement plan',
    'Retrieval of markers / vaccine / carriers / ID cards',
    'Post-campaign review at UC level',
    'Post-campaign review at district level',
    'Post-campaign review at provincial level',
    'Post-campaign review at national level',
]


def is_bar_fill(f):
    """kind letter for an activity-bar fill, or None for the grid base / Sunday."""
    if f is None or f.patternType is None:
        return None
    sc = f.start_color
    if getattr(sc, 'type', None) == 'rgb':
        rgb = getattr(sc, 'rgb', None)
        if rgb == 'FFFFC000':
            return None            # Sunday
        if rgb == 'FF00B0F0':
            return 's'
        if rgb == 'FFFF0000':
            return 'r'
        return None
    if getattr(sc, 'type', None) == 'theme':
        return {7: 'm', 5: 'u', 9: 'c'}.get(getattr(sc, 'theme', None))
    return None


def is_sunday_fill(f):
    if f is None or f.patternType is None:
        return False
    sc = f.start_color
    return getattr(sc, 'type', None) == 'rgb' and getattr(sc, 'rgb', None) == 'FFFFC000'


def read_calendar(path):
    import openpyxl
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    sht = ws.title
    b1 = re.sub(r'\s+', ' ', str(ws.cell(row=1, column=2).value or '')).strip()
    m = re.search(r'([A-Za-z]+)\s+(\d{4})', b1)
    if not m:
        raise RuntimeError('cannot read the campaign month from B1 %r' % b1[:80])
    mon = m.group(1)
    mo = None
    for i, x in enumerate(MONTHS):
        if mon.lower().startswith(x.lower()):
            mo = i + 1
    if mo is None:
        raise RuntimeError('unknown month %r in B1' % mon)
    year = int(m.group(2))
    camp = 'NID %s-%d' % (MONTHS[mo - 1], year)

    # date axis: row 2 day numbers starting in the B1 month; the month rolls over when
    # the day number drops back. The row-1 month banners are merged one column past the
    # month change (C1:AC1 reaches AD, Feb 1), so they are not used for the axis - the
    # weekday row below is the check that this roll is right.
    dates = {}
    yy, mm, prev = year, mo, None
    for col in range(3, ws.max_column + 1):
        v = ws.cell(row=2, column=col).value
        if v is None:
            break
        day = int(v)
        if prev is not None and day <= prev:
            mm += 1
            if mm > 12:
                mm, yy = 1, yy + 1
        prev = day
        dates[col] = '%04d-%02d-%02d' % (yy, mm, day)
    if len(dates) < 20:
        raise RuntimeError('date axis too short (%d columns)' % len(dates))
    if dates[min(dates)][:7] != '%04d-%02d' % (year, mo):
        raise RuntimeError('day axis starts %s, not in the B1 month %04d-%02d'
                           % (dates[min(dates)], year, mo))
    seq = [datetime.date.fromisoformat(dates[c]) for c in sorted(dates)]
    for a, b in zip(seq, seq[1:]):
        if (b - a).days != 1:
            raise RuntimeError('day numbering is not consecutive at %s -> %s' % (a, b))
    for col in sorted(dates):
        w = ws.cell(row=3, column=col).value
        if w is None or not str(w).strip():
            continue
        w = str(w).strip()
        w = WD_ALT.get(w, w)
        exp = WD[datetime.date.fromisoformat(dates[col]).weekday()]
        if w != exp:
            raise RuntimeError('weekday row says %r on %s (expected %r)' % (w, dates[col], exp))

    acts, sundays, camp_col = [], set(), None
    for r in range(4, ws.max_row + 1):
        n = ws.cell(row=r, column=1).value
        name = ws.cell(row=r, column=2).value
        if n is None or name is None or not str(name).strip():
            continue
        if int(n) != len(acts) + 1:
            raise RuntimeError('activity numbering broken at row %d (%r)' % (r, n))
        n = int(n)
        bars, kinds = [], []
        for col in sorted(dates):
            c = ws.cell(row=r, column=col)
            k = is_bar_fill(c.fill)
            if not k:
                if is_sunday_fill(c.fill):
                    sundays.add(dates[col])
                continue
            if k == 'u' and n == 22:
                k = 'q'            # LQAS/PCM day on the post-campaign evaluation row
            if k == 'c':
                if camp_col is not None:
                    raise RuntimeError('two campaign-week cells (%d, %d)' % (camp_col, col))
                camp_col = (r, col)
            if kinds and col == kinds[-1][0] + 1 and k == kinds[-1][1]:
                bars[-1][1] = dates[col]
            else:
                bars.append([dates[col], dates[col], k])
            kinds.append((col, k))
        if not bars:
            raise RuntimeError('activity %d (row %d) has no bar cells' % (n, r))
        acts.append({'n': n, 't': TITLES[n - 1],
                     'd': re.sub(r'\s+', ' ', str(name)).strip(),
                     's': bars[0][0], 'e': bars[-1][1], 'b': bars})
    if len(acts) != 28:
        raise RuntimeError('expected 28 activities, found %d' % len(acts))

    # campaign week: the 'c' cell is the anchor of the merged range it sits in
    if camp_col is None:
        raise RuntimeError('no campaign-week (theme 9) cell found')
    cr, cc = camp_col
    end_col = cc
    for mr in ws.merged_cells.ranges:
        if mr.min_row <= cr <= mr.max_row and mr.min_col <= cc <= mr.max_col:
            end_col = max(end_col, mr.max_col)
    st = dates[cc]
    en = dates[end_col]
    if en < st:
        raise RuntimeError('campaign week ends before it starts (%s..%s)' % (st, en))
    for a in acts:
        for b in a['b']:
            if b[2] == 'c':
                b[1] = en

    # merged text blocks inside the grid become activity notes
    rows_by_n = {a['n']: a for a in acts}
    for mr in ws.merged_cells.ranges:
        if mr.min_row < 4 or mr.max_row > 3 + len(acts) or mr.min_col < 3:
            continue
        v = ws.cell(row=mr.min_row, column=mr.min_col).value
        if v is None or not str(v).strip():
            continue
        a = rows_by_n[mr.min_row - 3]
        a['x'] = re.sub(r'\s+', ' ', str(v)).strip()
    # plain (unmerged) text cells too ('Catch Up Day', 'MPQA', 'LQAS/PCM')
    for r in range(4, 4 + len(acts)):
        for col in sorted(dates):
            c = ws.cell(row=r, column=col)
            if c.value is None or not str(c.value).strip():
                continue
            if any(c.coordinate in mr for mr in ws.merged_cells.ranges):
                continue
            a = rows_by_n[r - 3]
            txt = re.sub(r'\s+', ' ', str(c.value)).strip()
            a['x'] = (a.get('x') + ' ' + txt).strip() if a.get('x') else txt

    # the orange fill must be exactly the Sundays spanning the grid
    d = datetime.date.fromisoformat(min(dates.values()))
    d1 = datetime.date.fromisoformat(max(dates.values()))
    d += datetime.timedelta(days=(6 - d.weekday()) % 7)
    exp_sun = []
    while d <= d1:
        exp_sun.append(d.isoformat())
        d += datetime.timedelta(days=7)
    if sundays != set(exp_sun):
        raise RuntimeError('Sunday (orange) columns %s do not match %s - day numbering shifted?'
                           % (sorted(sundays), sorted(exp_sun)))

    # vaccine named on the campaign implementation row
    cm = re.search(r'\b(bOPV|mOPV\w*|nOPV\w*|fIPV|IPV)\b', acts[18]['d'])
    vac = cm.group(1) if cm else ''
    return camp, vac, st, en, acts, sht, b1


def build(cfg):
    e = cfg['auto'][DS]
    files = srcutil.discover(e)
    if not files:
        raise SystemExit('ERR %s no timeline workbook under %s' % (DS, e.get('roots')))
    rec = files[0]
    camp, vac, st, en, acts, sht, b1 = read_calendar(rec['path'])
    c = e.get('config') or {}
    if c.get('month') and st[:7] != c['month']:
        raise SystemExit('ERR %s calendar is %s (%s..%s) but auto.njtl.config.month is %s - '
                         'update the config or drop the right calendar' % (DS, camp, st, en, c['month']))
    asof = datetime.datetime.fromtimestamp(rec['mtime'], PKT).strftime('%Y-%m-%d')
    if asof > en:
        raise SystemExit('ERR %s timeline (%s..%s) ended before the file date %s - stale calendar'
                         % (DS, st, en, asof))
    out = {'camp': camp, 'vac': vac, 'st': st, 'en': en,
           'from': min(a['s'] for a in acts), 'to': max(a['e'] for a in acts),
           'asof': asof, 'src': rec['name'], 'sht': sht, 'bt': b1, 'a': acts}
    nb = sum(len(a['b']) for a in acts)
    return out, '%d activities, %d bars, %s..%s, campaign %s%s (sheet %r, banner %r)' % (
        len(acts), nb, out['from'], out['to'], st, ' (' + vac + ')' if vac else '', sht, b1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source')
    ap.add_argument('--out')
    a = ap.parse_args()
    cfg = srcutil.load_sources()
    if a.source:
        cfg['auto'][DS] = dict(cfg['auto'].get(DS) or {},
                               roots=[os.path.dirname(os.path.abspath(a.source))],
                               patterns=[os.path.basename(a.source)], exclude=[])
    try:
        out, summary = build(cfg)
    except RuntimeError as ex:
        raise SystemExit('ERR %s %s' % (DS, ex))
    js = srcutil.dumps(out)
    dest = a.out or os.path.join(srcutil.OUT, DS + '.json')
    srcutil.write_text(dest, js)
    print('OK %s %d %s' % (DS, len(js), summary))


if __name__ == '__main__':
    main()
