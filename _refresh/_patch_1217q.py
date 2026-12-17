# -*- coding: utf-8 -*-
"""Ingest the 17-Dec-2026 19:55 control-room re-capture (still campaign day 5) into the master.

The owner re-downloaded Export_tbl_controlroom (11).csv in the evening.  It is the same table as the
13:09 capture already installed, cut 6h46m later: last row stamp 2026-12-17 15:38:07 against
13:09:15.  Four consts move together because they share that one table, exactly as _patch_1217e.py:

  CDLIVE  district x day roll-up     56 cells in 5 districts
  NDCOV   the district coverage grid
  NDZD    UC-wise recorded zero dose, 1,402-UC grain held
  ADV     r[43] re-based row-for-row on NDZD, plus the src sentence

Recorded zero dose goes 48,646 -> 48,653 and stays identical on every surface, so the one-source
property built this afternoon is preserved rather than re-opened.  The day grain does NOT move: the
export carries no Cday 6 or 7 row, so day 5 (16-Dec) is still the newest filed campaign day and
Peshawar/Khyber remain the only day 4-5 filers.

Export_tbl_controlroom (10).csv (Ext. Age Peshawar/Khyber) stays excluded, and this capture makes the
reason stronger, not weaker: 745 of 745 (UCID,Cday) keys now also appear in the main export, against
743 of 745 at 13:09.

Run with --apply to write; without it the report is printed and nothing is saved.
"""
import copy
import io
import json
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')
CAP = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap'
CAPTURE = os.path.join(CAP, 'dec17z_1217q.json')
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

CAMP = 'DEC-26-1'
READ = '2026-12-17 19:55 PKT'
NREAD = '17-Dec-2026 19:55 PKT'
PREV = '17-Dec-2026 13:09 PKT'
ASOF = '2026-12-16'
NASOF = '16-Dec-2026'
DAY = 5
CRLF = '\r\n'
DASH = '\u2013'
MDASH = '\u2014'
DUMPS = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731
CARRY = ('d', 'dv', 'tg', 'tgo', 'left')
DAYS = (1, 2, 3, 4, 5)

EXP = {'vh': 5494476, 'vo': 6363595, 'hp': 5083167, 'hv': 5068772, 'na': 842188,
       'ref': 49744, 'zd': 48653, 'v1': 2129153, 'v2': 1910857, 'v3': 1951169,
       'v4': 194037, 'v5': 178379}
OLD_ZD = 48646

ADMIN_SRC_OLD = ('IDIMS NID December 2026 district' + DASH + 'UC daily control-room export, read '
                 + PREV + '; coverage as of ' + NASOF + ', day 5')
ADMIN_SRC_NEW = ('IDIMS NID December 2026 district' + DASH + 'UC daily control-room export, read '
                 + NREAD + '; coverage as of ' + NASOF + ', day 5')
SUB_OLD_PREFIX = ('Day 5 ' + MDASH + ' 2 of 37 districts (Peshawar, Khyber) have filed days 4 and 5; '
                  'the other 35 are carried at their day 1' + DASH + '3 figures, revised in 13 '
                  'districts since the ')
SUB_NEW = ('Day 5 ' + MDASH + ' 2 of 37 districts (Peshawar, Khyber) have filed days 4 and 5; the '
           'other 35 are carried at their day 1' + DASH + '3 figures, revised in 5 districts since '
           'the 17-Dec 13:09 read')

PROSE = [
    ('adHint total', 'one recorded total (' + format(OLD_ZD, ',') + ')',
     'one recorded total (' + format(EXP['zd'], ',') + ')'),
    ('ADV.src total', 'so both carry ' + format(OLD_ZD, ',') + ';',
     'so both carry ' + format(EXP['zd'], ',') + ';'),
]
STAMPS = [PREV, '2026-12-17 13:09 PKT']


def pure_crlf(text):
    assert CRLF in text
    remainder = text.replace(CRLF, '')
    assert '\r' not in remainder and '\n' not in remainder, 'Not pure CRLF'


def put(s, name, payload):
    i, e = dashpatch.payload_span(s, name)
    text = DUMPS(payload)
    assert '\n' not in text and '\r' not in text
    return s[:i] + text + s[e:]


def one(s, old, new, label, want=None):
    n = s.count(old)
    if want is not None:
        assert n == want, ('%s: anchor found %d times, expected %d' % (label, n, want))
    else:
        assert n == 1, ('%s: anchor found %d times' % (label, n))
    return s.replace(old, new, n)


def landed(t):
    """Re-parse the assembled text and prove every zero-dose / coverage surface agrees.

    The 13:09 round left ADV one vintage behind NDZD because a payload was edited in memory and never
    written back, so the checks here read from the finished bytes, not from the dicts the patch holds.
    """
    cd = json.loads(dashpatch.get_payload(t, 'CDLIVE'))
    nd = json.loads(dashpatch.get_payload(t, 'NDCOV'))
    nz = json.loads(dashpatch.get_payload(t, 'NDZD'))
    adv = json.loads(dashpatch.get_payload(t, 'ADV'))
    cq = json.loads(dashpatch.get_payload(t, 'CQ'))
    keys = list(cd['k'])
    assert cd['read'] == READ and cd['day'] == DAY, (cd['read'], cd['day'])
    assert nd['read'] == READ and nd['day'] == DAY
    assert nz['read'] == NREAD and nz['asof'] == NASOF and nz['day'] == DAY
    zd_cd = sum(r[keys.index('zd')] for r in cd['r'])
    vo = sum(r[keys.index('vo')] for r in cd['r'])
    assert (zd_cd, vo) == (EXP['zd'], EXP['vo']), (zd_cd, vo)
    for k, want in EXP.items():
        assert sum(r[keys.index(k)] for r in cd['r']) == want, k
    assert nd['tot'][4] == EXP['vh'] and nd['tot'][5] == EXP['hp'] and nd['tot'][6] == EXP['hv']
    assert [r[9] for r in nd['d']] and sum(r[9] for r in nd['d']) == nd['ucs'] == 1402
    assert nd['sub'] == SUB_NEW, nd['sub']
    ci = [i for i, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, ci
    arows = adv['r'][ci[0]]
    assert len(arows) == len(nz['r']) == 1402
    assert [a[0] for a in arows] == [b[0] for b in nz['r']], 'ADV/NDZD ordinals differ'
    assert [(a[1] or 0) for a in arows] == [b[1] for b in nz['r']], 'ADV row differs from NDZD'
    assert sum(a[1] or 0 for a in arows) == EXP['zd'], sum(a[1] or 0 for a in arows)
    assert not [a for a in arows if a[2] is not None]
    assert cq['meta'][CAMP]['src']['admin'] == ADMIN_SRC_NEW
    assert cq['meta'][CAMP]['day'] == DAY
    zg = {}
    for a, b in zip(arows, nz['r']):
        d = NK(adv['ds'][adv['u'][a[0]][0]])
        zg[d] = zg.get(d, 0) + b[1]
    for r in cd['r']:
        assert zg.get(NK(r[0]), 0) == r[keys.index('zd')], 'district split differs: ' + r[0]
    assert 'one recorded total (' + format(EXP['zd'], ',') + ')' in t
    assert 'so both carry ' + format(EXP['zd'], ',') + ';' in t
    return ci[0]


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    size0 = len(s)
    z = json.loads(io.open(CAPTURE, encoding='utf-8').read())
    dist = z['districts']
    distn = {NK(k): v for k, v in dist.items()}
    assert len(distn) == len(dist) == 37, (len(distn), len(dist))
    assert z['day'] == DAY and z['read'] == READ, (z['day'], z['read'])
    assert z['asof'] == ASOF
    for key, want in EXP.items():
        got = int(round(sum(g.get(key, 0.0) for g in dist.values())))
        assert got == want, (key, got, want)
    print('capture %s, rows %d, last stamp %s' % (z['read'], len(z['ucs']), z['stamp'][1]))
    print('moved in %d districts / %d cells' % (len(z['changed_districts']), len(z['moved'])))

    # ---- CDLIVE ------------------------------------------------------------
    cd = json.loads(dashpatch.get_payload(s, 'CDLIVE'))
    before_cd = copy.deepcopy(cd)
    keys = list(cd['k'])
    assert len(keys) == 31 and 'v5' in keys, keys
    rows = []
    for old in cd['r']:
        o = dict(zip(keys, old))
        g = distn[NK(o['d'])]
        nrow = []
        for k in keys:
            if k in CARRY:
                nrow.append(o[k])
            elif k == 'rm':
                nrow.append(int(round(g['na'] + g['ref'])))
            elif k == 'sm':
                nrow.append(int(round(g['sna'] + g['srf'])))
            else:
                nrow.append(int(round(g.get(k, 0))))
        rows.append(nrow)
    for r, o in zip(rows, cd['r']):
        assert r[0] == o[0] and r[1] == o[1], 'district order or division moved'
        for key in CARRY:
            assert r[keys.index(key)] == o[keys.index(key)], 'carried column moved: ' + r[0] + ' ' + key
    for r in rows:
        d = dict(zip(keys, r))
        assert d['vo'] == sum(d['v%d' % n] for n in DAYS), d['d']
        assert d['hp'] == sum(d['hp%d' % n] for n in DAYS), d['d']
        assert d['hv'] == sum(d['hv%d' % n] for n in DAYS), d['d']
        assert d['vh'] <= d['vo'], d['d']
        assert d['rm'] == d['na'] + d['ref'] and d['sm'] == d['sna'] + d['srf'], d['d']
        assert min(d[k] for k in ('vh', 'vo', 'hp', 'hv', 'na', 'ref', 'zd')) >= 0, d['d']
        assert d['zd'] <= d['vh'], d['d']
    for key, want in EXP.items():
        tot = sum(r[keys.index(key)] for r in rows)
        assert tot == want, (key, tot, want)
    filed5 = sorted(dict(zip(keys, r))['d'] for r in rows if dict(zip(keys, r))['v5'])
    assert filed5 == ['KHYBER', 'PESHAWAR'], filed5
    # The 31-key grid stops at v5, so the "no new campaign day filed" proof is read off the capture,
    # where the builder sums every Cday it saw.
    assert [n for n in (6, 7) if z['totals'].get('v%d' % n)] == [], 'a day 6 appeared - day grain must move'
    assert not [g for g in dist.values() if any(k in g for k in ('v6', 'hp6', 'hv6'))]
    assert z['day4districts'] == z['day5districts'] == ['KHYBER', 'PESHAWAR']
    assert before_cd['day'] == DAY and before_cd['read'] == READ.replace('19:55', '13:09')
    cd.update(r=rows, read=READ)
    for key in before_cd:
        if key not in ('r', 'read'):
            assert before_cd[key] == cd[key], 'CDLIVE metadata drifted: ' + key
    s = put(s, 'CDLIVE', cd)
    print('CDLIVE  day %d read %s: vo %s (%+d), vh %s (%+d), zd %s (%+d)'
          % (cd['day'], cd['read'], format(EXP['vo'], ','), EXP['vo'] - 6362020,
             format(EXP['vh'], ','), EXP['vh'] - 5492775,
             format(EXP['zd'], ','), EXP['zd'] - OLD_ZD))

    # ---- NDCOV -------------------------------------------------------------
    nd = json.loads(dashpatch.get_payload(s, 'NDCOV'))
    assert nd['read'] == '2026-12-17 13:09 PKT' and nd['day'] == DAY
    assert nd['sub'].startswith(SUB_OLD_PREFIX), nd['sub'][:80]
    newd = []
    for old in nd['d']:
        g = distn[NK(old[0])]
        assert old[2] != '' and old[3] != '', 'missing target ' + old[0]
        newd.append([old[0], old[1], old[2], old[3], g['vh'], g['hp'], g['hv'], None, None, old[9]])
    for old, new in zip(nd['d'], newd):
        assert new[:4] == old[:4] and new[9] == old[9], 'grain moved ' + old[0]
    uc_total = sum(r[9] for r in newd)
    assert uc_total == nd['tot'][9] == nd['ucs'] == 1402, uc_total
    sums = [sum(r[i] for r in newd) for i in (2, 3, 4, 5, 6)]
    assert sums[0:2] == [nd['tot'][2], nd['tot'][3]], 'a published target moved'
    assert sums[2:5] == [EXP['vh'], EXP['hp'], EXP['hv']], sums
    assert nd['camp'] == 'NID DEC 26' and nd['hh'] == 1
    nd.update(d=newd, tot=['-', '-'] + sums + [None, None, uc_total],
              read=READ, sub=SUB_NEW)
    s = put(s, 'NDCOV', nd)
    print('NDCOV   tot', nd['tot'])

    # ---- NDZD --------------------------------------------------------------
    nz = json.loads(dashpatch.get_payload(s, 'NDZD'))
    old_nz = copy.deepcopy(nz)
    ucs = z['ucs']
    assert len(ucs) == len(old_nz['r']) == 1402, (len(ucs), len(old_nz['r']))
    assert [r[0] for r in ucs] == [r[0] for r in old_nz['r']], 'register row order moved'
    assert [r[2] for r in ucs] == [r[2] for r in old_nz['r']], 'register UC codes moved'
    nz_sum = sum(r[1] for r in ucs)
    assert nz_sum == EXP['zd'] == sum(r[keys.index('zd')] for r in rows), nz_sum
    assert sum(a[1] for a in old_nz['r']) == OLD_ZD, sum(a[1] for a in old_nz['r'])
    moved = [(a[2], a[1], r[1]) for r, a in zip(ucs, old_nz['r']) if r[1] != a[1]]
    assert len(moved) == len(z['uc_moved']) == 6, (len(moved), len(z['uc_moved']))
    filed = sum(1 for r in ucs if r[1])
    print('NDZD    %d rows, %d filing, %d explicit zero, sum %s (was %s, %+d) in %d UC rows'
          % (len(ucs), filed, len(ucs) - filed, format(nz_sum, ','), format(OLD_ZD, ','),
             nz_sum - OLD_ZD, len(moved)))
    for code, a, b in moved:
        print('   %s: %d -> %d' % (code, a, b))
    nz.update(r=[[r[0], r[1], r[2]] for r in ucs], read=NREAD, asof=NASOF, day=DAY)
    assert nz['label'] == old_nz['label'] and set(nz) == set(old_nz)
    s = put(s, 'NDZD', nz)

    # ---- ADV register column ------------------------------------------------
    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, ci
    ci = ci[0]
    arows = adv['r'][ci]
    assert len(arows) == 1402
    zg = {}
    for a, b in zip(arows, nz['r']):
        assert a[0] == b[0] and a[2] is None, 'ADV/NDZD ordinal drift at %d' % a[0]
        d = NK(adv['ds'][adv['u'][a[0]][0]])
        zg[d] = zg.get(d, 0) + b[1]
    cdd = {NK(r[0]): r[keys.index('zd')] for r in rows}
    assert len(cdd) == len(zg) == 37
    assert sum(zg.values()) == sum(cdd.values()) == EXP['zd']
    for k in cdd:
        assert zg.get(k, 0) == cdd[k], 'district drift ' + k
    assert sum(a[1] or 0 for a in arows) == OLD_ZD, 'ADV already moved'
    adv_moved = sum(1 for a, b in zip(arows, nz['r']) if (a[1] or 0) != b[1])
    adv['r'][ci] = [[a[0], b[1], None] for a, b in zip(arows, nz['r'])]
    assert sum(x[1] for x in adv['r'][ci]) == EXP['zd']
    assert not [x for x in adv['r'][ci] if x[2] is not None], 'invented a covered value'
    print('ADV.r[%d] re-based: %d rows moved, total %s, district grid agrees 37/37'
          % (ci, adv_moved, format(EXP['zd'], ',')))
    s = put(s, 'ADV', adv)

    # ---- CQ admin source sentence --------------------------------------------
    cq = json.loads(dashpatch.get_payload(s, 'CQ'))
    meta = cq['meta'][CAMP]
    assert meta['day'] == DAY and meta['start'] == '2026-12-12'
    assert meta['src']['admin'] == ADMIN_SRC_OLD, meta['src']['admin']
    meta['src']['admin'] = ADMIN_SRC_NEW
    s = put(s, 'CQ', cq)

    # ---- ADV src + prose + stamps --------------------------------------------
    assert s.count('ActivityName NID December 2026) read ' + PREV) == 1, 'ADV src anchor'
    for label, old, new in PROSE:
        s = one(s, old, new, label)
    s = one(s, PREV, NREAD, 'prose stamp', want=3)
    assert s.count('2026-12-17 13:09 PKT') == 0, 'a payload read stamp survived'
    for stamp in (PREV, '2026-12-17 13:09 PKT'):
        assert s.count(stamp) == 0, 'a 13:09 vintage survived: ' + stamp
    assert s.count(NREAD) == 5, s.count(NREAD)
    assert s.count(READ) == 2, s.count(READ)
    assert s.count('one recorded total (' + format(EXP['zd'], ',') + ')') == 1
    assert s.count('so both carry ' + format(EXP['zd'], ',') + ';') == 1
    for stale in ('one recorded total (' + format(OLD_ZD, ',') + ')',
                  'so both carry ' + format(OLD_ZD, ',') + ';'):
        assert stale not in s, 'a 48,646 prose figure survived'

    pure_crlf(s)
    assert s != original
    assert landed(s) == ci
    print('\ncdelta: file %d -> %d bytes (%+d)' % (size0, len(s), len(s) - size0))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_cov1217q.html')
    if os.path.exists(bak):
        # The first apply of this round installed ADV in memory only; the master was restored to that
        # backup, so it holds exactly the pre-patch state and is kept rather than replaced.
        same = open(bak, 'rb').read() == original.encode('utf-8', 'surrogatepass')
        assert same, 'a backup exists for a different pre-patch state: ' + bak
    else:
        shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    landed(check)
    print('wrote %s (backup %s, re-parsed from disk)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
