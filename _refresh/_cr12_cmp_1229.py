# -*- coding: utf-8 -*-
"""Diff the 29-Dec 10:54 control-room re-download against the 17-Dec read the master publishes.

The file is the IDIMS NID December 2026 district-UC daily control-room export (55 columns, one row per
UC x campaign day) - the source behind const CDLIVE, not a trigger table. Two things had to be proved
before any figure could be trusted:

  1. the derivation used here reproduces const CDLIVE from the installed (11) read, district by
     district, so the (12) deltas are measured on the same arithmetic the page uses;
  2. (12) is the same 4,221-row UC x day register rather than a narrowed selection - the failure mode
     this project has been bitten by twice on other feeds.

vo = HH059 + CovNA059 + CovRef059 (household children vaccinated, as the page's own source note says);
zd = zero_houses, and the day columns are the same measures sliced on Cday. UserName, reg_mob and
Remarks are person-level and are never read past this file.

Read-only: prints, writes nothing.
"""
import csv
import io
import json
import os
import sys
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DL = r'C:\Users\HD\Downloads'
NEW = 'Export_tbl_controlroom (12).csv'
OLD = 'Export_tbl_controlroom (11).csv'
NUMCOLS = ['UC_fixed_target', 'TeamsRpt', 'HH059', 'RecNA059', 'RecRef059', 'CovNA059', 'CovRef059',
           'OutofH059', 'Guests', 'VaccinatedSchool', 'NewBorn', 'AlreadyVaccinated', 'FixSite059',
           'Transit059', 'CovMob', 'HHvisit', 'HHPlan', 'MultipleFamily', 'Weakness', 'fm_issued',
           'ZeroRt', 'OPVGiven', 'OPVUsed', 'OPVReturned', 'Stage34', 'Inaccessible', 'V_Age611',
           'v_Age1259', 'V_capGiven', 'V_capUsed', 'V_capRet', 'zero_houses', 'locked_houses']
SUMKEYS = ['tg', 'hp', 'hv', 'vh', 'tgo', 'vo', 'na', 'ref', 'rm', 'zd']


def a(s):
    return str(s).encode('ascii', 'replace').decode()


def num(v):
    v = (v or '').replace(',', '').strip()
    if not v or v.upper() in ('N/A', 'NA', '-', 'NIL', 'NULL', '#N/A', '#DIV/0!'):
        return None
    try:
        f = float(v)
    except ValueError:
        return None
    return int(f) if f == int(f) else round(f, 2)


def load(name):
    p = os.path.join(DL, name)
    txt = io.open(p, 'rb').read().decode('utf-8-sig', errors='replace')
    rows = [r for r in csv.reader(io.StringIO(txt)) if any(c.strip() for c in r)]
    hdr = [h.strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        d = dict(zip(hdr, [c.strip() for c in r] + [''] * len(hdr)))
        rec = {'uc': d['UCID'], 'cd': int(num(d['Cday']) or 0), 'dist': d['District'].upper(),
               'dv': d['Tehsil'].upper()}
        for c in NUMCOLS:
            rec[c] = num(d.get(c, ''))
        out.append(rec)
    return hdr, out


def agg(rows):
    """District -> the CDLIVE key totals the page publishes."""
    per = collections.defaultdict(lambda: collections.defaultdict(int))
    for r in rows:
        k = r['dist']
        hh, na, rf = r['HH059'] or 0, r['CovNA059'] or 0, r['CovRef059'] or 0
        per[k]['tg'] += r['UC_fixed_target'] or 0
        per[k]['hp'] += r['HHPlan'] or 0
        per[k]['hv'] += r['HHvisit'] or 0
        per[k]['vh'] += r['TeamsRpt'] or 0
        per[k]['tgo'] += hh + (r['RecNA059'] or 0) + (r['RecRef059'] or 0)
        per[k]['vo'] += hh + na + rf
        per[k]['na'] += r['RecNA059'] or 0
        per[k]['ref'] += r['RecRef059'] or 0
        per[k]['rm'] += r['ZeroRt'] or 0
        per[k]['zd'] += r['zero_houses'] or 0
    return per


def total(per):
    return {k: sum(v[k] for v in per.values()) for k in SUMKEYS}


def cmp_files(h1, r1, h2, r2):
    i1 = {(x['uc'], x['cd']): x for x in r1}
    i2 = {(x['uc'], x['cd']): x for x in r2}
    print('keys: old %d, new %d, shared %d, only-old %d, only-new %d'
          % (len(i1), len(i2), len(set(i1) & set(i2)), len(set(i1) - set(i2)), len(set(i2) - set(i1))))
    changed = collections.Counter()
    delta = collections.Counter()
    rows_changed = 0
    dist_delta = collections.defaultdict(lambda: collections.Counter())
    for k in sorted(set(i1) & set(i2)):
        x, y = i1[k], i2[k]
        hit = False
        for c in NUMCOLS:
            if x[c] != y[c]:
                changed[c] += 1
                delta[c] += (y[c] or 0) - (x[c] or 0)
                dist_delta[x['dist']][c] += (y[c] or 0) - (x[c] or 0)
                hit = True
        if hit:
            rows_changed += 1
    print('rows with at least one restated cell: %d of %d' % (rows_changed, len(i1)))
    for c, n in changed.most_common():
        print('   %-18s %5d rows  KP delta %+d' % (a(c), n, delta[c]))
    top = sorted(dist_delta.items(), key=lambda kv: -sum(abs(v) for v in kv[1].values()))[:8]
    print('largest district moves (sum of |delta| over the restated columns):')
    for d, c in top:
        parts = '; '.join('%s %+d' % (a(k), v) for k, v in c.most_common(3))
        print('   %-16s %s' % (a(d), parts))
    return dist_delta


def main():
    h1, r1 = load(OLD)
    h2, r2 = load(NEW)
    print('%s: %d rows %d cols | %s: %d rows %d cols' % (OLD, len(r1), len(h1), NEW, len(r2), len(h2)))
    p1, p2 = agg(r1), agg(r2)
    t1, t2 = total(p1), total(p2)
    print('derived from the installed (11) read: %s' % a(json.dumps(t1)))
    print('derived from the fresh   (12) read: %s' % a(json.dumps(t2)))
    print('delta                              : %s'
          % a(json.dumps({k: t2[k] - t1[k] for k in SUMKEYS})))
    sys.path.insert(0, HERE)
    import dashpatch
    raw = io.open(os.path.join(ROOT, 'index.html'), 'rb').read().decode('utf-8')
    s, e = dashpatch.payload_span(raw, 'CDLIVE')
    cd = json.loads(raw[s:e])
    pub = {k: sum((r[cd['k'].index(k)] or 0) for r in cd['r']) for k in SUMKEYS}
    print('const CDLIVE published (read %s, day %d): %s' % (a(cd['read']), cd['day'], a(json.dumps(pub))))
    bad = [k for k in SUMKEYS if pub[k] != t1[k]]
    print('derivation reproduces the installed const exactly: %s%s'
          % ('yes' if not bad else 'no', '' if not bad else ' - differs on ' + a(str(bad))))
    print('per-district agreement with the const on vo: %s'
          % a(json.dumps(sorted([d for d in p1 if pub and p1[d]['vo'] !=
                                 sum((r[cd['k'].index('vo')] or 0) for r in cd['r'] if r[0] == d)]))))
    print('')
    cmp_files(h1, r1, h2, r2)
    return 0


if __name__ == '__main__':
    sys.exit(main())
