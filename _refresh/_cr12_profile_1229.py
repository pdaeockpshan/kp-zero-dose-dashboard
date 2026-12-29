# -*- coding: utf-8 -*-
"""Profile the 29-Dec `Export_tbl_controlroom (12).csv` against what the master publishes.

This is the IDIMS district-UC daily control-room coverage export, not a trigger table: it is the
source behind CDLIVE / NDCOV / CQ.adm / NDZD (see sources.json "crcover"). The installed read is
`Export_tbl_controlroom (11).csv` taken 17-Dec-2026 19:55, cumulative campaign day 5 of NID Dec-26.
A 29-Dec re-download of the same table can legitimately carry more filed days or restated returns,
so the question is: same grain? same campaign? which days exist now, and what would move?

Read-only - nothing here writes a payload. Person-level columns (UserName, reg_mob, Remarks) are
counted as present but never printed.
"""
import csv
import datetime
import io
import os
import re
import sys

DL = r'C:\Users\HD\Downloads'
SRC = 'Export_tbl_controlroom (12).csv'
OLD = 'Export_tbl_controlroom (11).csv'
KEY = ('UCID', 'Ex_Ucode', 'Ucode', 'District', 'UC', 'Cday', 'TimeStamp', 'ActivityName')


def a(s):
    return str(s).encode('ascii', 'replace').decode()


def read(name):
    p = os.path.join(DL, name)
    raw = io.open(p, 'rb').read()
    txt = raw.decode('utf-8-sig', errors='replace')
    rows = [r for r in csv.reader(io.StringIO(txt)) if any(c.strip() for c in r)]
    hdr = rows[0]
    out = []
    for r in rows[1:]:
        d = dict(zip(hdr, r + [''] * (len(hdr) - len(r))))
        d = {k: (v or '').strip() for k, v in d.items()}
        out.append(d)
    return p, hdr, out


def num(v):
    v = (v or '').replace(',', '').strip()
    if not v or v.upper() in ('N/A', 'NA', '-', 'NIL', 'NULL', '#N/A', '#DIV/0!'):
        return None
    try:
        return float(v)
    except ValueError:
        return None


FMTS = ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%m/%d/%Y %H:%M:%S', '%d/%m/%Y %H:%M:%S',
        '%m/%d/%Y %H:%M', '%m/%d/%Y', '%Y-%m-%d', '%d-%b-%Y %H:%M:%S', '%d-%b-%Y', '%b %d, %Y')


def ts(v):
    v = (v or '').strip().rstrip('Z')
    for f in FMTS:
        try:
            return datetime.datetime.strptime(v, f)
        except Exception:
            pass
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', v)
    if m:
        return datetime.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def profile(tag, hdr, rows):
    print('== %s: %d data rows, %d columns' % (tag, len(rows), len(hdr)))
    for col in ('ActivityName', 'Phase', 'Province', 'Yr', 'Tier', 'Category'):
        vals = {}
        for r in rows:
            vals[r.get(col, '')] = vals.get(r.get(col, ''), 0) + 1
        top = sorted(vals.items(), key=lambda kv: -kv[1])[:6]
        print('   %-13s %d distinct: %s' % (a(col), len(vals), a('; '.join('%s=%d' % kv for kv in top))))
    days = {}
    for r in rows:
        days[r.get('Cday', '')] = days.get(r.get('Cday', ''), 0) + 1
    print('   Cday          %s' % a('; '.join('%s=%d' % kv for kv in sorted(days.items()))))
    stamps = [ts(r.get('TimeStamp', '')) for r in rows]
    print('   raw samples   %s' % a(' | '.join(repr(r.get('TimeStamp', '')) for r in rows[:3])))
    got = [s for s in stamps if s]
    print('   TimeStamp     parsed %d of %d, min %s, max %s'
          % (len(got), len(rows), min(got) if got else '-', max(got) if got else '-'))
    if got:
        lastday = max(got).date()
        bydate = {}
        for s in got:
            bydate[s.date()] = bydate.get(s.date(), 0) + 1
        near = sorted([d for d in bydate if (lastday - d).days <= 9])
        print('   dates on file %d, last 7: %s'
              % (len(bydate), a(', '.join('%s=%d' % (d.isoformat(), bydate[d]) for d in near))))
    ucs = set(r.get('Ucode') or r.get('Ex_Ucode') for r in rows if (r.get('Ucode') or r.get('Ex_Ucode')))
    dists = set(r.get('District') for r in rows if r.get('District'))
    print('   geography     %d distinct UC codes over %d district labels' % (len(ucs), len(dists)))
    grain = {}
    for r in rows:
        k = (r.get('UCID'), r.get('Cday'))
        grain[k] = grain.get(k, 0) + 1
    dup = [k for k, v in grain.items() if v > 1]
    print('   grain         %d (UCID,Cday) keys, %d carrying more than one row' % (len(grain), len(dup)))
    for col in ('TeamsRpt', 'HH059', 'RecNA059', 'RecRef059', 'zero_houses', 'locked_houses',
                'OPVGiven', 'OPVUsed', 'Weakness', 'fm_issued', 'Stage34'):
        vals = [num(r.get(col, '')) for r in rows]
        nn = [v for v in vals if v is not None]
        print('   %-14s %d numeric, %d blank, sum %s'
              % (a(col), len(nn), len(vals) - len(nn), ('%.0f' % sum(nn)) if nn else '-'))
    for col in ('Remarks', 'UserName', 'reg_mob'):
        n = sum(1 for r in rows if r.get(col, ''))
        print('   %-14s %d rows non-empty (person-level, never read further)' % (a(col), n))
    return rows


def main():
    for name in (SRC, OLD):
        p = os.path.join(DL, name)
        if not os.path.exists(p):
            print('MISSING %s' % a(name))
            continue
        st = os.stat(p)
        print('%s  %d B  mtime %s' % (a(name), st.st_size,
                                      datetime.datetime.fromtimestamp(st.st_mtime).strftime('%d-%b %H:%M')))
    p, hdr, rows = read(SRC)
    profile('NEW (12)', hdr, rows)
    p2, hdr2, rows2 = read(OLD)
    print('old (11) header differs: %s' % (set(hdr) ^ set(hdr2) or 'no'))
    profile('OLD (11)', hdr2, rows2)
    return 0


if __name__ == '__main__':
    sys.exit(main())
