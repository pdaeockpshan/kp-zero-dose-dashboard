# -*- coding: utf-8 -*-
"""Prove the compliance-table downloads carry the payload figures.

Four CSV files were captured out of the page by hooking the Blob constructor, so what is checked
here is exactly the byte stream the owner's CSV/Excel buttons hand to the browser. The expected
side is re-derived from the embedded ERCA / ESUP / EPIM payloads in the master, independently of
the page's own JavaScript.
"""
import base64
import csv
import io
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRATCH = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac'
DASH = u'\u2013'

ECIK = ['open', 'sign', 'chart', 'upd', 'plan', 'zd', 'sk', 'disp', 'aefi', 'tally', 'card', 'qr',
        'so', 'mob', 'sbox', 'ret']
ECIL = ['Site open %', 'Sign board %', 'Charts %', 'Charts updated %', 'Microplan %', 'ZD list %',
        'Skilled vaccinator %', 'Safe disposal %', 'AEFI %', 'Tally %', 'EPI card %', 'QR %',
        'Stockout %', 'Mobilization %', 'Safety boxes %', 'Syringes returned %']

fails = []


def ck(cond, msg):
    print(('  ok   ' if cond else '  FAIL ') + msg)
    if not cond:
        fails.append(msg)


def const_json(t, name):
    m = re.search(r'const %s\s*=\s*' % name, t)
    if not m:
        raise SystemExit('const %s not found' % name)
    s = m.end()
    d = q = 0
    esc = False
    end = -1
    for j in range(s, len(t)):
        c = t[j]
        if q:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == q:
                q = 0
            continue
        if c in '"\'':
            q = c
        elif c in '{[':
            d += 1
        elif c in '}]':
            d -= 1
            if d == 0:
                end = j + 1
                break
    return json.loads(t[s:end])


def load_txt(name):
    with io.open(os.path.join(SCRATCH, name), 'r', encoding='utf-8') as fh:
        return json.loads(fh.read())


def rows_of(text):
    if text.startswith(u'\ufeff'):
        text = text[1:]
    return [r for r in csv.reader(io.StringIO(text.replace('\r\n', '\n'))) if r]


def f1(x):
    return '' if x is None else '%.1f' % x


def near(a, b):
    if a == '' and b is None:
        return True
    try:
        return abs(float(a) - float(b)) <= 0.051
    except (TypeError, ValueError):
        return False


with io.open(os.path.join(ROOT, 'index.html'), 'r', encoding='utf-8', newline='') as fh:
    T = fh.read()
ERCA = const_json(T, 'ERCA')
ESUP = const_json(T, 'ESUP')
EPIM = const_json(T, 'EPIM')
INALL = [x for x in (ESUP.get('ind') or []) if x in ECIK]
ILAB = {k: ECIL[ECIK.index(k)] for k in INALL}
print('payload: ERCA %d district rows / %d UC rows / %d UC-month rows / %d months; ESUP %d rows / %d months; indicators on the download: %d'
      % (len(ERCA['rows']), len(ERCA['u']), len(ERCA.get('um') or []), len(ERCA.get('mos') or []),
         len(ESUP['rows']), len(ESUP.get('mos') or []), len(INALL)))


def rvp(y, n):
    return (y / n * 100.0) if n else None


# ---------------------------------------------------------------- district table (RV)
G = {}


def grp(ed, dv):
    if ed not in G:
        G[ed] = {'dv': dv, 'v': 0, 'k': 0, 'bcg': 0, 'p3': 0, 'mr1': 0, 'f': 0, 'o': 0, 'm': 0, 'i': {}}
    return G[ed]


for r in ERCA['rows']:
    g = grp(r['ed'], r.get('dv', ''))
    g['v'] += r.get('v', 0) or 0
    g['k'] += r.get('k', 0) or 0
    g['bcg'] += r.get('bcg', 0) or 0
    g['p3'] += r.get('p3', 0) or 0
    g['mr1'] += r.get('mr1', 0) or 0
for r in ESUP['rows']:
    g = grp(r['ed'], r.get('dv', ''))
    g['f'] += r.get('f', 0) or 0
    g['o'] += r.get('o', 0) or 0
    g['m'] += r.get('m', 0) or 0
    for kk in INALL:
        q = (r.get('i') or {}).get(kk)
        if q:
            z = g['i'].setdefault(kk, [0, 0])
            z[0] += q[0]
            z[1] += q[1]

exp_rv = {}
for ed, g in G.items():
    if not (g['v'] or g['f'] or g['o'] or g['m']):
        continue
    row = [ed, g['dv'], str(g['v']), str(g['k']), f1(rvp(g['bcg'], g['k'])), f1(rvp(g['p3'], g['k'])),
           f1(rvp(g['mr1'], g['k'])), str(g['f']), str(g['o']), str(g['m'])]
    row += ['' if not g['i'].get(k, [0, 0])[1] else '%.1f' % rvp(g['i'][k][0], g['i'][k][1]) for k in INALL]
    exp_rv[ed] = row

head, body = [None], []
for r in rows_of(load_txt('_dl_rv.csv.txt')):
    if head[0] is None:
        head[0] = r
    else:
        body.append(r)
H = head[0]
HRV = H
data, total = body[:-1], body[-1]
RVROWS = data + [total]          # kept: H, data and total are rebound by the later blocks
ck(H == ['District', 'Division', 'RCA visits', 'Children checked', 'BCG %', 'Penta-3 %', 'MR-1 %',
          'Fixed visits', 'Outreach visits', 'Mobile visits'] + [ILAB[k] for k in INALL],
   'RV header: %d columns' % len(H))
ck(len(data) == len(exp_rv), 'RV has one row per non-empty district (%d)' % len(data))
bad = []
for r in data:
    e = exp_rv.get(r[0])
    if e is None:
        bad.append('unknown district %s' % r[0])
        continue
    for j in (1, 2):
        if r[j] != e[j]:
            bad.append('%s col%d %s/%s' % (r[0], j, r[j], e[j]))
    for j in (3, 4, 8, 9, 10):
        if r[j] != e[j]:
            bad.append('%s col%d %s/%s' % (r[0], j, r[j], e[j]))
    for j in (5, 6, 7):
        if not near(r[j], None if e[j] == '' else float(e[j])):
            bad.append('%s pct col%d %s/%s' % (r[0], j, r[j], e[j]))
    for n, j in enumerate(range(11, len(e))):
        if not near(r[j], None if e[j] == '' else float(e[j])):
            bad.append('%s ind %s %s/%s' % (r[0], INALL[n], r[j], e[j]))
ck(not bad, 'every RV cell equals the payload sum' if not bad else 'RV mismatches: %s' % (bad[:8],))
TV = {n: sum(G[e][n] for e in exp_rv) for n in 'vkfom'}
TB = {n: sum(G[e][n] for e in exp_rv) for n in ('bcg', 'p3', 'mr1')}
ck(total[0] == 'TOTAL \u00b7 %d districts' % len(exp_rv) and total[1] == 'KP-wide',
   'RV total row names its own roll-up level: %s' % total[0])
# the header order is District, Division, visits, children, three percentages, then the visit types
ck(total[2] == str(TV['v']) and total[3] == str(TV['k']) and total[7] == str(TV['f'])
   and total[8] == str(TV['o']) and total[9] == str(TV['m']),
   'RV total row = %s visits / %s children / %s fixed / %s outreach / %s mobile'
   % (TV['v'], TV['k'], TV['f'], TV['o'], TV['m']))
ck(near(total[5], rvp(TB['p3'], TV['k'])) and near(total[4], rvp(TB['bcg'], TV['k']))
   and near(total[6], rvp(TB['mr1'], TV['k'])),
   'RV total percentages are re-computed from the totals, not averaged from the rows')

# ---------------------------------------------------------------- organisation / designation
for tab, key, first in (('AG', 'ag', 'Organisation'), ('DG', 'dg', 'Designation')):
    M = {}
    for r in ESUP['rows']:
        for lab, v in ((r.get(key) or {}).items()):
            if not v:
                continue
            g = M.setdefault(lab, [0, 0, 0])
            g[0] += v[0] or 0
            g[1] += v[1] or 0
            g[2] += v[2] or 0
    order = sorted(M, key=lambda k: -(sum(M[k])))
    tn = sum(sum(M[k]) for k in M)
    head, body = [None], []
    for r in rows_of(load_txt('_dl_%s.csv.txt' % tab.lower())):
        if head[0] is None:
            head[0] = r
        else:
            body.append(r)
    H, data, total = head[0], body[:-1], body[-1]
    ck(H == [first, 'Fixed-site visits', 'Outreach visits', 'Mobile visits', 'Total visits', 'Share %'],
       '%s header: %s' % (tab, ','.join(H)))
    ck(len(data) == len(M), '%s has one row per label (%d)' % (tab, len(data)))
    ck([r[0] for r in data] == order[:len(data)], '%s rows are ordered by total visits' % tab)
    bad = []
    for i, r in enumerate(data):
        e = M[r[0]]
        if [int(r[1]), int(r[2]), int(r[3])] != e:
            bad.append('%s %s %s/%s' % (tab, r[0], r[1:4], e))
        if int(r[4]) != sum(e):
            bad.append('%s %s total %s/%s' % (tab, r[0], r[4], sum(e)))
        if not near(r[5], sum(e) / tn * 100.0):
            bad.append('%s %s share %s' % (tab, r[0], r[5]))
    ck(not bad, '%s cells equal the payload sums' % tab if not bad else '%s: %s' % (tab, bad[:6]))
    ck(total[0] == 'TOTAL \u00b7 %d %s' % (len(M), 'organisations' if tab == 'AG' else 'roles'),
       '%s total row labels its grain: %s' % (tab, total[0]))
    ck([int(total[1]), int(total[2]), int(total[3]), int(total[4])] ==
       [sum(G[e]['f'] for e in exp_rv), sum(G[e]['o'] for e in exp_rv),
        sum(G[e]['m'] for e in exp_rv), tn],
       '%s total row = %s visits, and matches the district table visit columns' % (tab, total[4]))

# ---------------------------------------------------------------- union-council table (RF)
DM = {}
for r in ERCA['rows']:
    DM.setdefault(r['ed'], {'ds': r.get('ds') or [], 'dv': r.get('dv', '')})
uc = []
for a in ERCA['u']:
    m = DM.get(a[0], {'ds': [], 'dv': ''})
    g = {'ed': a[0], 'dv': m['dv'], 'uc': a[1], 'v': a[2], 'k': a[3], 'bcg': a[4], 'p3': a[5],
         'mr1': a[6], 'm0': a[7], 'm1': a[8]}
    g['p_bcg'] = rvp(g['bcg'], g['k'])
    g['p_p3'] = rvp(g['p3'], g['k'])
    g['p_mr1'] = rvp(g['mr1'], g['k'])
    uc.append(g)
uc.sort(key=lambda g: 999.0 if g['p_p3'] is None else g['p_p3'])


def status(g):
    if g['k'] < 20 or g['p_p3'] is None:
        return ''
    return 'Focus' if g['p_p3'] < 50 else ('Watch' if g['p_p3'] < 65 else '')


head, body = [None], []
for r in rows_of(load_txt('_dl_rf.csv.txt')):
    if head[0] is None:
        head[0] = r
    else:
        body.append(r)
H, data, total = head[0], body[:-1], body[-1]
ck(H == ['District', 'Division', 'UC (as recorded)', 'Visits', 'Children checked', 'BCG %',
          'Penta-3 %', 'MR-1 %', 'First month', 'Last month', 'Status'], 'RF header: %d columns' % len(H))
ck(len(data) == len(ERCA['u']), 'RF download covers all %d UC rows, not only the 1,500 on screen' % len(data))
bad = []
for i, r in enumerate(data):
    e = uc[i]
    if r[0] != e['ed'] or r[1] != e['dv'] or r[2] != e['uc']:
        bad.append('row %d identity %s/%s' % (i, r[:3], [e['ed'], e['dv'], e['uc']]))
        continue
    if int(r[3]) != e['v'] or int(r[4]) != e['k']:
        bad.append('%s/%s counts %s/%s vs %s/%s' % (e['ed'], e['uc'], r[3], r[4], e['v'], e['k']))
    for j, pv in ((5, e['p_bcg']), (6, e['p_p3']), (7, e['p_mr1'])):
        if not near(r[j], pv):
            bad.append('%s/%s col%d %s/%s' % (e['ed'], e['uc'], j, r[j], pv))
    if r[8] != e['m0'] or r[9] != e['m1']:
        bad.append('%s/%s span %s-%s vs %s-%s' % (e['ed'], e['uc'], r[8], r[9], e['m0'], e['m1']))
    if r[10] != status(e):
        bad.append('%s/%s status %s vs %s' % (e['ed'], e['uc'], r[10], status(e)))
ck(not bad, 'every RF cell equals the payload row and its own threshold status' if not bad
   else 'RF mismatches: %s' % (bad[:8],))
TF = {n: sum(g[n] for g in uc) for n in ('v', 'k', 'bcg', 'p3', 'mr1')}
ck(total[0] == 'TOTAL \u00b7 {:,} UCs'.format(len(uc)), 'RF total row names its grain: %s' % total[0])
ck(int(total[3]) == TF['v'] and int(total[4]) == TF['k'],
   'RF total = %s visits / %s children at the UC grain' % (total[3], total[4]))
# The UC grain cannot see an RCA visit whose union-council cell was left blank, so the two totals
# differ by exactly those rows. The page discloses the gap on the UC table; the check keeps it pinned
# to the month/district cells the extractor actually lost, not to a rounded difference.
gap = (TV['v'] - TF['v'], TV['k'] - TF['k'])
DC = {}
UC = {}
for r in ERCA['rows']:
    z = DC.setdefault((r['mo'], r['ed']), [0, 0])
    z[0] += r['v']
    z[1] += r['k']
for a in ERCA['um']:
    z = UC.setdefault((ERCA['mos'][a[0]], ERCA['u'][a[1]][0]), [0, 0])
    z[0] += a[2]
    z[1] += a[3]
cells = sorted([c for c in set(list(DC) + list(UC)) if DC.get(c, [0, 0]) != UC.get(c, [0, 0])])
dv = sum(DC.get(c, [0, 0])[0] - UC.get(c, [0, 0])[0] for c in cells)
dk = sum(DC.get(c, [0, 0])[1] - UC.get(c, [0, 0])[1] for c in cells)
for c in cells:
    print('   %-8s %-18s district %d/%d  UC %d/%d' % (c[0], c[1], DC[c][0], DC[c][1], UC[c][0], UC[c][1]))
ck(dv == gap[0] and dk == gap[1], 'the %d-visit / %d-child gap is fully accounted for by %d month-district '
   'cells whose UC register is thinner, not lost in the roll-up' % (gap[0], gap[1], len(cells)))
ck(all(DC[c][0] >= UC.get(c, [0, 0])[0] and DC[c][1] >= UC.get(c, [0, 0])[1] for c in cells),
   'no month-district cell carries more at the UC grain than at the district grain')
ck(sum(UC[c][0] for c in UC) == TF['v'], 'the UC-month rows re-sum to the UC table total the download shows')
ck(near(total[6], rvp(TF['p3'], TF['k'])), 'RF total Penta-3 = %.1f%% weighted by children checked'
   % rvp(TF['p3'], TF['k']))
nflag = len([g for g in uc if g['k'] >= 20 and g['p_p3'] is not None and g['p_p3'] < 50])
ck(len({r[10] for r in data} - {'', 'Focus', 'Watch'}) == 0, 'RF status column only uses the two defined bands')
print('RF flags: %d UCs with 20+ children checked and Penta-3 under 50%%' % nflag)

# ---------------------------------------------------------------- the Excel workbook
raw = load_txt('_dl_rv_xlsx.b64.txt')
raw = raw.split(',', 1)[1] if raw.startswith('data:') else raw
blob = base64.b64decode(raw)
zf = zipfile.ZipFile(io.BytesIO(blob))
names = zf.namelist()
ck('xl/workbook.xml' in names and 'xl/worksheets/sheet1.xml' in names,
   'the workbook is a real OOXML package (%d parts)' % len(names))
wb = zf.read('xl/workbook.xml').decode('utf-8')
m = re.search(r'<sheet[^>]*name="([^"]+)"', wb)
ck(bool(m) and m.group(1) == 'Field monitoring by district',
   'sheet tab is named for the table, not the file: %s' % (m.group(1) if m else 'none'))
sh = zf.read('xl/worksheets/sheet1.xml').decode('utf-8')
nrow = len(re.findall(r'<row ', sh))
ck(nrow == 1 + len(RVROWS), 'the workbook carries header + the %d district rows + the total row of the '
   'same table it downloaded as CSV' % (nrow - 2))
ck('<pane' in sh and 'frozen' in sh, 'the header row is frozen')
ck('autoFilter' in sh, 'the header row carries an autofilter range')
ck(not re.search(r'<c[^>]*t="s"[^>]*>\s*(?:15319|1111628)\s*<', sh)
   and re.search(r'<v>15319</v>', sh) is not None,
   'counts land as numbers, not text (Peshawar RCA visits = 15319 as a numeric cell)')
st = zf.read('xl/styles.xml').decode('utf-8')
# ExcelJS writes the two thousands-separated layouts as the builtin id 3 and a custom format, so the
# check reads the numFmtId actually attached to the cells rather than the literal string the page set.
fmts = dict(re.findall(r'<numFmt numFmtId="(\d+)" formatCode="([^"]+)"/>', st))
used = set(re.findall(r'<xf[^>]*numFmtId="(\d+)"', re.search(r'<cellXfs.*?</cellXfs>', st, re.S).group(0)))
ck('3' in used, 'count cells take the built-in thousands format (numFmtId 3)')
ck(any(v.replace('&quot;', '"') == '0.0"%"' for v in fmts.values()),
   'percent cells keep a one-decimal percent format: %s' % sorted(fmts.items()))
ck('5B21B6' in st or '5b21b6' in st, 'the header fill is the dashboard purple')
first = re.search(r'<row[^>]*>(.*?)</row>', sh, re.S)
ck(first is not None and first.group(1).count('<c') == len(HRV),
   'row 1 has one cell per header column (%d of %d)' % (first.group(1).count('<c') if first else 0, len(HRV)))
print('workbook bytes %d, sheet parts %d' % (len(blob), len(names)))

print('')
print('DOWNLOAD CROSS-CHECK PASSED' if not fails else 'DOWNLOAD CROSS-CHECK FAILED: %d' % len(fails))
sys.exit(1 if fails else 0)
