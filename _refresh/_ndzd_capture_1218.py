# -*- coding: utf-8 -*-
"""Build the 18-Dec-2026 NID Dec-26 zero-dose capture from the two portal summary exports.

Owner's instruction of 18-Dec: "kindly check the summary sheets downloaded in c:/downloads for zero
dose reported and covered for NID DEC-2026".  Two exports were filed one minute apart:
summary_NID DEC 26_2026-12-18_064048.xls at district grain and ..._064055.xls at UC grain.  Both are
HTML frameset shells; the table lives in the companion <name>_files/sheet001.htm.

The parsed table carries no header semantics (pandas returns positional names) and repeats its
column line three times plus an "n / n" unit row, so the first four rows are skipped by position and
each column is addressed by index after its label text is checked.

This script parses both, proves each grain re-adds to the export's own Total row and to the other
grain, joins the UC rows onto the installed ADV/NDZD register by UC code, and writes
_cap/dec18sum_1218.json for _ndzd_1218.py to install.  Nothing here touches index.html.

The filename clock is a 12-hour clock (064048 was written at 18:41 local), so the read stamps come
from the file mtimes, not from the name.
"""
import datetime
import io
import json
import os
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
DL = r'C:\Users\HD\Downloads'
HERE = os.path.dirname(os.path.abspath(__file__))
CAP = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap'
OUT = os.path.join(CAP, 'dec18sum_1218.json')
DIST = 'summary_NID DEC 26_2026-12-18_064048'
UCS = 'summary_NID DEC 26_2026-12-18_064055'
HEAD = ['Province', 'Division', 'District', 'Tehsil', 'UC', 'UC Code',
        'Zero Routine dose children reported', 'Zero Dose Children Covered']
REPD, COVD = HEAD[6], HEAD[7]
NHEAD = 4           # three repeated column lines and the n / n unit row
TOTAL, COVERED = 50159, 283
PREV_TOTAL, PREV_READ = 48653, '17-Dec-2026 19:55 PKT'
NDISTS, NUCS = 37, 1402
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731
WS = lambda x: re.sub(r'\s+', ' ', str(x)).strip()  # noqa: E731


def parse(tag, cols):
    path = os.path.join(DL, tag + '_files', 'sheet001.htm')
    raw = open(path, 'rb').read()
    frames = pd.read_html(io.BytesIO(raw))
    assert len(frames) == 1, (tag, len(frames))
    df = frames[0]
    df.columns = [str(c) for c in df.columns]
    assert [WS(c) for c in df.columns] == [str(i) for i in range(len(cols))], (tag, list(df.columns))
    assert df.shape[1] == len(cols), (tag, df.shape)
    for i in range(NHEAD - 1):
        assert [WS(v) for v in df.iloc[i]] == cols[:len(cols)], (tag, i, list(df.iloc[i]))
    sub = [WS(v) for v in df.iloc[NHEAD - 1]]
    assert sub[:len(cols) - 2] == cols[:len(cols) - 2] and set(sub[-2:]) == {'n'}, (tag, sub)
    total = df.iloc[-1]
    assert WS(total['0']) == 'Total' and {WS(total[str(i)]) for i in range(1, len(cols) - 2)} <= {'-', ''}, (
        tag, list(total))
    body = df.iloc[NHEAD:-1]
    out = []
    for row in body.to_dict('records'):
        rec = {cols[i]: WS(row[str(i)]) for i in range(len(cols))}
        for c in (REPD, COVD):
            v = rec[c].replace(',', '')
            assert re.fullmatch(r'\d+', v), (tag, c, rec[c])
            rec[c] = int(v)
        out.append(rec)
    stamp = datetime.datetime.fromtimestamp(os.stat(path).st_mtime)
    assert sum(r[REPD] for r in out) == TOTAL and sum(r[COVD] for r in out) == COVERED, (
        tag, sum(r[REPD] for r in out), sum(r[COVD] for r in out))
    got = [int(WS(total[str(len(cols) - 2)]).replace(',', '')), int(WS(total[str(len(cols) - 1)]).replace(',', ''))]
    assert got == [TOTAL, COVERED], (tag, 'export Total row', got)
    for r in out:
        assert r[COVD] <= r[REPD], ('covered above reported', tag, r)
    print('%-40s rows %4d  shell %7d B  sheet %8d B  read %s' % (
        tag[-17:], len(out), os.path.getsize(os.path.join(DL, tag + '.xls')), len(raw),
        stamp.strftime('%Y-%m-%d %H:%M')))
    return out, stamp


def main():
    dcols = ['Province', 'Division', 'District', REPD, COVD]
    ucols = ['Province', 'Division', 'District', 'Tehsil', 'UC', 'UC Code', REPD, COVD]
    dist, dstamp = parse(DIST, dcols)
    ucs, ustamp = parse(UCS, ucols)
    assert len(dist) == NDISTS and len(ucs) == NUCS, (len(dist), len(ucs))
    assert {r['Province'] for r in dist + ucs} == {'KP'}
    dname = {NK(r['District']): r for r in dist}
    assert len(dname) == NDISTS
    assert len({r['UC Code'] for r in ucs}) == NUCS, 'duplicate UC code'

    agg = {}
    for r in ucs:
        g = agg.setdefault(NK(r['District']), [0, 0])
        g[0] += r[REPD]
        g[1] += r[COVD]
    assert set(agg) == set(dname), sorted(set(agg) ^ set(dname))
    bad = [dname[k]['District'] for k in dname if agg[k] != [dname[k][REPD], dname[k][COVD]]]
    assert not bad, 'district/UC grain disagrees: %s' % bad[:6]
    print('grains agree on all %d districts, reported and covered' % NDISTS)

    # ---- join onto the installed register --------------------------------------
    sys.path.insert(0, HERE)
    import dashpatch  # noqa: E402
    s = io.open(os.path.join(os.path.dirname(HERE), 'index.html'), encoding='utf-8', newline='').read()
    nz = json.loads(dashpatch.get_payload(s, 'NDZD'))
    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, ci
    arows = adv['r'][ci[0]]
    assert len(nz['r']) == len(arows) == NUCS
    assert [x[0] for x in nz['r']] == [x[0] for x in arows]
    assert sum(x[1] for x in nz['r']) == PREV_TOTAL
    assert sum(a[1] or 0 for a in arows) == PREV_TOTAL
    assert not [a for a in arows if a[2] is not None], 'ADV already carries covered'
    assert nz['read'] == PREV_READ and nz['day'] == 5 and nz['asof'] == '16-Dec-2026', nz
    code2i = {x[2]: x[0] for x in nz['r']}
    assert len(code2i) == NUCS
    prev = {x[2]: x[1] for x in nz['r']}

    rows, missing, name = [], [], []
    for r in ucs:
        code = r['UC Code']
        if code not in code2i:
            missing.append(code + ' ' + r['UC'])
            continue
        i = code2i[code]
        u = adv['u'][i]
        assert NK(adv['ds'][u[0]]) == NK(r['District']), (code, adv['ds'][u[0]], r['District'])
        for a, b, what in ((u[1], r['Tehsil'], 'tehsil'), (u[2], r['UC'], 'uc')):
            if NK(a) != NK(b):
                name.append('%s %s: register %r vs export %r' % (code, what, a, b))
        rows.append([i, r[REPD], code, r[COVD]])
    assert not missing, '%d UC codes not in the register: %s' % (len(missing), missing[:6])
    assert len({x[0] for x in rows}) == len(rows) == NUCS
    # NDZD keeps the register's own row order (district/tehsil grouping, not ascending ordinals), so
    # re-emit the export in that order rather than sorting - the UC Register join depends on it.
    byx = {x[0]: x for x in rows}
    rows = [byx[x[0]] for x in nz['r']]
    assert [x[0] for x in rows] == [x[0] for x in nz['r']], 'register ordinal order moved'
    assert sum(x[1] for x in rows) == TOTAL and sum(x[3] for x in rows) == COVERED
    print('name joins: %d register labels differ from the export spelling%s' % (
        len(name), '' if not name else ' (%s)' % '; '.join(name[:4])))

    moved = [{'code': x[2], 'prev': prev[x[2]], 'now': x[1]} for x in rows if prev[x[2]] != x[1]]
    down = [m for m in moved if m['now'] < m['prev']]
    print('reported %s -> %s (%+d): %d of %d UC rows moved, %d restated downward' % (
        format(PREV_TOTAL, ','), format(TOTAL, ','), TOTAL - PREV_TOTAL, len(moved), NUCS, len(down)))
    for m in sorted(moved, key=lambda m: -abs(m['now'] - m['prev']))[:10]:
        print('   %s %+d (%d -> %d)' % (m['code'], m['now'] - m['prev'], m['prev'], m['now']))

    per = {}
    for x in rows:
        d = adv['ds'][adv['u'][x[0]][0]]
        g = per.setdefault(NK(d), {'d': d, 'rep': 0, 'cov': 0, 'prev': 0, 'uc': 0, 'moved': 0,
                                   'fil': 0})
        g['rep'] += x[1]
        g['cov'] += x[3]
        g['prev'] += prev[x[2]]
        g['uc'] += 1
        g['fil'] += 1 if x[1] else 0
        g['moved'] += 1 if prev[x[2]] != x[1] else 0
    for g in per.values():
        g['delta'] = g['rep'] - g['prev']
    assert len(per) == NDISTS
    assert sum(g['rep'] for g in per.values()) == TOTAL
    assert sum(g['cov'] for g in per.values()) == COVERED
    assert sum(g['prev'] for g in per.values()) == PREV_TOTAL
    assert sum(g['uc'] for g in per.values()) == NUCS
    up = sorted((g for g in per.values() if g['delta'] > 0), key=lambda g: -g['delta'])
    dn = sorted((g for g in per.values() if g['delta'] < 0), key=lambda g: g['delta'])
    print('districts: %d up, %d flat, %d down' % (len(up), len(per) - len(up) - len(dn), len(dn)))
    for g in dn:
        print('   %s %+d (%s -> %s)' % (g['d'], g['delta'], format(g['prev'], ','), format(g['rep'], ',')))
    cov_d = sorted((g for g in per.values() if g['cov']), key=lambda g: -g['cov'])
    print('covered in %d districts: %s' % (len(cov_d), ', '.join(
        '%s %s' % (g['d'], format(g['cov'], ',')) for g in cov_d)))
    cu = [x for x in rows if x[3]]
    print('covered carried by %d UCs; %d UCs report recorded with 0 covered' % (
        len(cu), sum(1 for x in rows if x[1] and not x[3])))
    silent = [x for x in rows if not x[1]]
    print('UCs with no recorded return in this read: %d' % len(silent))

    out = {
        'read': '%s %02d:%02d-%02d:%02d PKT' % (dstamp.strftime('%d-%b-%Y'), dstamp.hour,
                                                dstamp.minute, ustamp.hour, ustamp.minute),
        'date': dstamp.strftime('%Y-%m-%d'), 'asof': dstamp.strftime('%d-%b-%Y'),
        'files': {'district': DIST, 'UC': UCS},
        'stamps': {'district': dstamp.strftime('%Y-%m-%d %H:%M'), 'UC': ustamp.strftime('%Y-%m-%d %H:%M')},
        'total': TOTAL, 'covered': COVERED, 'prev_total': PREV_TOTAL, 'prev_read': PREV_READ,
        'dists': NDISTS, 'ucs': NUCS,
        'rows': rows, 'moved': moved,
        'districts': {k: v for k, v in sorted(per.items())},
        'covered_uc': len(cu), 'zero_uc': len(silent),
        'name_mismatch': name,
    }
    io.open(OUT, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False))
    print('\nwrote %s (%d bytes), read stamp %s' % (OUT, os.path.getsize(OUT), out['read']))


if __name__ == '__main__':
    main()
