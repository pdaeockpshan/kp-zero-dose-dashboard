# -*- coding: utf-8 -*-
"""Ingest the 17-Dec-2026 13:09 control-room read (campaign day 5) into the master.

Four payloads move together because they share one source table:
  CDLIVE  district x day roll-up, extended from 28 to 31 keys (v5/hp5/hv5)
  NDCOV   the district coverage grid fed from the same read
  NDZD    UC-wise recorded zero dose, rebuilt from this export at the published 1,402-UC grain
  CQ      the admin source sentence (meta.day was already 5 from the 16-Dec portal read)
  ADV     the recorded-zero-dose note in its src string

The 16-Dec round could only move NDZD, from the portal UC-wise table, because no IDIMS export had
been filed for that day - so the page carried two recorded-zero-dose totals 479 apart and said so
in four places.  This read is one export for both consumers, so those caveats are retired rather
than re-worded, and the totals are asserted equal.

Export_tbl_controlroom (10).csv (Ext. Age Peshawar/Khyber) stays out of the district rows: 743 of
its 745 (UCID,Cday) keys also appear in the main export at different values, so the two are the
same UC-days under two activities and must not be summed; the published targets are the 0-5 band.

ICM (CQ.icm, ICMDD, NOCD) does NOT move: those consts are read from the EOC portal report tables,
and the portal is not open this round.  The 17-Dec line-list zips are held as corroboration only.

Run with --apply to write; without it, only the report is printed.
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
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

CAMP = 'DEC-26-1'
READ = '2026-12-17 13:09 PKT'
NREAD = '17-Dec-2026 13:09 PKT'
# asof is the campaign day's own date, not the extraction time: day 5 rows are stamped 16-Dec
# (143 of 144), and the 17-Dec stamps in the file are late corrections to earlier days.
ASOF = '2026-12-16'
NASOF = '16-Dec-2026'
DAY = 5
PREV = '15-Dec 23:04'
CRLF = '\r\n'
DUMPS = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731
DASH = '\u2013'
MDASH = '\u2014'

# ---- payload figures this read must reproduce --------------------------------
EXP = {'vh': 5492775, 'vo': 6362020, 'hp': 5078845, 'hv': 5064936, 'na': 841843,
       'ref': 49737, 'zd': 48646, 'v1': 2129920, 'v2': 1910607, 'v3': 1949533,
       'v4': 193801, 'v5': 178159}
OLD_ZD_NDZD = 46524
OLD_ZD_CDLIVE = 46045

EDITS = [
    ('hp/hv day guard',
     "const hpD=dN<=4?(L['hp'+dN]||0):null, hvD=dN<=4?(L['hv'+dN]||0):null;",
     "const hpD=dN<=5?(L['hp'+dN]||0):null, hvD=dN<=5?(L['hv'+dN]||0):null;"),
    ('dose columns',
     'v1:L.v1||0,v2:L.v2||0,v3:L.v3||0,v4:L.v4||0,',
     'v1:L.v1||0,v2:L.v2||0,v3:L.v3||0,v4:L.v4||0,v5:L.v5||0,'),
    ('cumulative day sum',
     'let v=0;if(n>=1)v+=(r.v1||0);if(n>=2)v+=(r.v2||0);if(n>=3)v+=(r.v3||0);if(n>=4)v+=(r.v4||0);return v;',
     'let v=0;if(n>=1)v+=(r.v1||0);if(n>=2)v+=(r.v2||0);if(n>=3)v+=(r.v3||0);if(n>=4)v+=(r.v4||0);'
     'if(n>=5)v+=(r.v5||0);return v;'),
    ('cdDayInc bound', 'if(n<1||n>4)return null;', 'if(n<1||n>5)return null;'),
    ('kpi day ok', 'const dayOK=dayN>=1&&dayN<=4;', 'const dayOK=dayN>=1&&dayN<=5;'),
    ('grid total vs-day', "tot.cell.dcov=(sDt&&dayN<=4)?", "tot.cell.dcov=(sDt&&dayN<=5)?"),
    ('deck total vs-day', "isDec?body((ledDt&&(CDY.dayBasis||1)<=4)?",
     "isDec?body((ledDt&&(CDY.dayBasis||1)<=5)?"),
    ('brief dcov', 'F.dcov=(isDec&&F.dt&&dayN<=4)?', 'F.dcov=(isDec&&F.dt&&dayN<=5)?'),
    ('brief tile', 's:(F.dayN<=4?', 's:(F.dayN<=5?'),
    ('tab badge', '<span class="badge" id="bCD">Day 4</span>', '<span class="badge" id="bCD">Day 5</span>'),
    ('cdHint zero-dose source',
     "recorded zero dose: portal UC-wise coverage table, read <b>'+NDZD.read+'</b>",
     "recorded zero dose: the same export summed per UC, read <b>'+NDZD.read+'</b>"),
]

ADMIN_SRC = ('IDIMS NID December 2026 district' + DASH + 'UC daily control-room export, read '
             + NREAD + '; coverage as of ' + NASOF + ', day 5')
ADMIN_SRC_OLD = ('IDIMS NID December 2026 district' + DASH + 'UC daily control-room export, read '
                 '15-Dec-2026 23:04 PKT; coverage as of 15-Dec-2026, day 4')

ADHINT_OLD = ('NID Dec-2026 is recorded-only, cumulative through campaign Day 5 (16-Dec), from the '
              '16-Dec-2026 18:36 PKT portal coverage read; the 16-Dec IDIMS control-room export was '
              'not filed, so the coverage columns still carry the ' + PREV + ' day-4 register; '
              'covered, digitized and validated returns are awaited.')
ADHINT_NEW = ('NID Dec-2026 is recorded-only, cumulative through campaign Day 5 (16-Dec), from the '
              'IDIMS district' + DASH + 'UC daily control-room export read ' + NREAD + '; that one '
              'read feeds both the UC-wise register and the day-attributed coverage grid, so they '
              'carry one recorded total (' + format(EXP['zd'], ',') + '); covered, digitized and '
              'validated returns are awaited.')

ZDOV_OLD = ('NID Dec-2026 is recorded-only from the daily control-room export, through campaign '
            'Day 5 (16-Dec), read 16-Dec-2026 18:36 PKT from the portal UC-wise coverage table, '
            'while the day-attributed coverage grid still carries the ' + PREV + ' control-room '
            'export; its outcome returns are awaited.')
ZDOV_NEW = ('NID Dec-2026 is recorded-only from the IDIMS district' + DASH + 'UC daily control-room '
            'export, through campaign Day 5 (16-Dec), read ' + NREAD + '; the UC-wise register and '
            'the day-attributed coverage grid come from that same read, so their recorded totals '
            'agree; its outcome returns are awaited.')

ZDNOTE_OLD = ("' from the portal UC-wise coverage table; the 16-Dec IDIMS daily control-room export "
              "was not filed, so the day-attributed coverage columns still carry the " + PREV +
              " day-4 register.")
ZDNOTE_NEW = ("' from the IDIMS district" + DASH + "UC daily control-room export; the register and "
              "the day-attributed coverage columns come from that one read, so both totals are the "
              "same figure.")

ADV_OLD = ('NID Dec 2026 recorded zero dose: EOC portal summary-reported-coverage UC-wise table '
           'read 16-Dec-2026 18:36 PKT, cumulative campaign day 5 (16-Dec). The 16-Dec IDIMS '
           'district' + DASH + 'UC daily control-room export was not filed, so this register sits '
           'one read ahead of the day-attributed coverage grid (' + PREV + ', day 4) and the two '
           'recorded-zero-dose totals differ by 479; covered, digitization and validation returns '
           'awaited')
ADV_NEW = ('NID Dec 2026 recorded zero dose: IDIMS district' + DASH + 'UC daily control-room export '
           '(Export_tbl_controlroom (11).csv, ActivityName NID December 2026) read ' + NREAD + ', '
           'cumulative campaign day 5 (16-Dec), summed per UC over its filed days; the same read '
           'feeds the day-attributed coverage grid, so both carry ' + format(EXP['zd'], ',') +
           '; covered, digitization and validation returns awaited')

SUB = ('Day 5 ' + MDASH + ' 2 of 37 districts (Peshawar, Khyber) have filed days 4 and 5; the other '
       '35 are carried at their day 1' + DASH + '3 figures, revised in 13 districts since the '
       + PREV + ' read')


def pure_crlf(text):
    assert CRLF in text
    remainder = text.replace(CRLF, '')
    assert '\r' not in remainder and '\n' not in remainder, 'Not pure CRLF'


def put(s, name, payload):
    i, e = dashpatch.payload_span(s, name)
    text = DUMPS(payload)
    assert '\n' not in text and '\r' not in text
    return s[:i] + text + s[e:]


def one(s, old, new, label):
    n = s.count(old)
    assert n == 1, ('%s: anchor found %d times' % (label, n))
    return s.replace(old, new, 1)


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    z = json.loads(io.open(os.path.join(CAP, 'dec17z_1217e.json'), encoding='utf-8').read())
    dist = z['districts']
    # NDCOV carries display-case labels (WAZIR-S Lower) while CDLIVE carries the export codes.
    distn = {NK(k): v for k, v in dist.items()}
    assert len(distn) == len(dist) == 37, (len(distn), len(dist))
    assert z['day'] == DAY and z['read'] == READ, (z['day'], z['read'])

    # ---- CDLIVE ------------------------------------------------------------
    cd = json.loads(dashpatch.get_payload(s, 'CDLIVE'))
    before_cd = copy.deepcopy(cd)
    oldk = list(cd['k'])
    newk = list(oldk)
    for base, new in (('v4', 'v5'), ('hp4', 'hp5'), ('hv4', 'hv5')):
        newk.insert(newk.index(base) + 1, new)
    assert [k for k in newk if k not in oldk] == ['v5', 'hp5', 'hv5'], newk
    rows = []
    for old in cd['r']:
        o = dict(zip(oldk, old))
        g = distn[NK(o['d'])]
        nrow = []
        for k in newk:
            if k in ('d', 'dv', 'tg', 'tgo', 'left'):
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
        for key in ('tg', 'tgo', 'left'):
            assert r[newk.index(key)] == o[oldk.index(key)], ('target/left moved: ' + r[0] + ' ' + key)
    cd.update(k=newk, r=rows, read=READ, asof=ASOF, day=DAY)
    for key, want in EXP.items():
        tot = sum(r[newk.index(key)] for r in rows)
        assert tot == want, (key, tot, want)
    assert sum(r[newk.index('rm')] for r in rows) == EXP['na'] + EXP['ref']
    assert sum(r[newk.index('sm')] for r in rows) == sum(g['sna'] + g['srf'] for g in dist.values())
    for r in rows:
        d = dict(zip(newk, r))
        assert d['vo'] == d['v1'] + d['v2'] + d['v3'] + d['v4'] + d['v5'], d['d']
        assert d['hp'] == d['hp1'] + d['hp2'] + d['hp3'] + d['hp4'] + d['hp5'], d['d']
        assert d['hv'] == d['hv1'] + d['hv2'] + d['hv3'] + d['hv4'] + d['hv5'], d['d']
        assert d['vh'] <= d['vo'], d['d']
        assert d['rm'] == d['na'] + d['ref'] and d['sm'] == d['sna'] + d['srf'], d['d']
        assert min(d[k] for k in ('vh', 'vo', 'hp', 'hv', 'na', 'ref', 'zd')) >= 0, d['d']
    filed5 = [dict(zip(newk, r))['d'] for r in rows if dict(zip(newk, r))['v5']]
    assert sorted(filed5) == ['KHYBER', 'PESHAWAR'], filed5
    assert before_cd['day'] == 4 and before_cd['asof'] == '2026-12-15', before_cd['day']
    for key in before_cd:
        if key not in ('k', 'r', 'read', 'asof', 'day'):
            assert before_cd[key] == cd[key], ('CDLIVE extra key moved: ' + key)
    s = put(s, 'CDLIVE', cd)
    print('CDLIVE day %d read %s, %d keys, %d rows, vo %s, vh %s, zd %s'
          % (cd['day'], cd['read'], len(cd['k']), len(cd['r']),
             format(EXP['vo'], ','), format(EXP['vh'], ','), format(EXP['zd'], ',')))
    print('  day-5 filers: %s' % ', '.join(filed5))

    # ---- NDCOV -------------------------------------------------------------
    nd = json.loads(dashpatch.get_payload(s, 'NDCOV'))
    newd = []
    for old in nd['d']:
        g = distn[NK(old[0])]
        assert old[2] != '' and old[3] != '', ('missing target ' + old[0])
        newd.append([old[0], old[1], old[2], old[3], g['vh'], g['hp'], g['hv'],
                     None, None, old[9]])
    for old, new in zip(nd['d'], newd):
        assert new[:4] == old[:4] and new[9] == old[9], ('grain moved ' + old[0])
    uc_total = sum(r[9] for r in newd)
    assert uc_total == nd['tot'][9] == nd['ucs'] == 1402, uc_total
    sums = [sum(r[i] for r in newd) for i in (2, 3, 4, 5, 6)]
    assert sums == [nd['tot'][2], nd['tot'][3], EXP['vh'], EXP['hp'], EXP['hv']], sums
    nd.update(d=newd, tot=['-', '-'] + sums + [None, None, uc_total],
              asof=ASOF, read=READ, day=DAY, sub=SUB)
    assert nd['camp'] == 'NID DEC 26' and nd['hh'] == 1
    s = put(s, 'NDCOV', nd)
    print('NDCOV tot', nd['tot'])

    # ---- NDZD --------------------------------------------------------------
    nz = json.loads(dashpatch.get_payload(s, 'NDZD'))
    old_nz = copy.deepcopy(nz)
    ucs = z['ucs']
    assert len(ucs) == len(old_nz['r']) == 1402, (len(ucs), len(old_nz['r']))
    assert [r[0] for r in ucs] == [r[0] for r in old_nz['r']], 'register row order moved'
    assert [r[2] for r in ucs] == [r[2] for r in old_nz['r']], 'register UC codes moved'
    nz_sum = sum(r[1] for r in ucs)
    assert nz_sum == EXP['zd'] == sum(r[newk.index('zd')] for r in rows), nz_sum
    moved = [(r[0], a[1], r[1]) for r, a in zip(ucs, old_nz['r']) if r[1] != a[1]]
    assert sum(a[1] for a in old_nz['r']) == OLD_ZD_NDZD
    nz.update(r=[[r[0], r[1], r[2]] for r in ucs], read=NREAD, asof=NASOF, day=DAY)
    assert nz['label'] == old_nz['label'] and set(nz) == set(old_nz)
    s = put(s, 'NDZD', nz)
    print('NDZD %d UC rows, %d moved, sum %s (was %s, %s since the %s portal-only read)'
          % (len(nz['r']), len(moved), format(nz_sum, ','), format(OLD_ZD_NDZD, ','),
             '+' + format(nz_sum - OLD_ZD_NDZD, ','), '16-Dec 18:36'))
    nonfilers = len(z['nonfiler_codes'])
    print('  %d of 1,402 UCs filed in this export; %d carried as an explicit zero'
          % (len(ucs) - nonfilers, nonfilers))
    print('  CDLIVE.zd was %s at the %s read; the two registers now agree exactly'
          % (format(OLD_ZD_CDLIVE, ','), PREV))

    # ---- CQ ----------------------------------------------------------------
    cq = json.loads(dashpatch.get_payload(s, 'CQ'))
    meta = cq['meta'][CAMP]
    assert meta['day'] == 5 and meta['start'] == '2026-12-12'
    assert meta['src']['admin'] == ADMIN_SRC_OLD, meta['src']['admin']
    meta['src']['admin'] = ADMIN_SRC
    s = put(s, 'CQ', cq)

    # ---- ADV ---------------------------------------------------------------
    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    assert adv['src'].count(ADV_OLD) == 1, 'ADV note anchor'
    adv['src'] = adv['src'].replace(ADV_OLD, ADV_NEW, 1)
    s = put(s, 'ADV', adv)

    # ---- code + prose ------------------------------------------------------
    for label, old, new in EDITS:
        s = one(s, old, new, label)
    s = one(s, ADHINT_OLD, ADHINT_NEW, 'adHint')
    s = one(s, ZDOV_OLD, ZDOV_NEW, 'zero dose overview')
    s = one(s, ZDNOTE_OLD, ZDNOTE_NEW, 'decZdNote')

    for probe in ('dayN<=4', 'dN<=4', 'n>4)return null', 'dayBasis||1)<=4', 'F.dayN<=4'):
        assert probe not in s, 'stale day bound left: ' + probe
    for probe in (PREV, '16-Dec-2026 18:36', 'one read ahead', 'portal UC-wise coverage table'):
        n = s.count(probe)
        print('  left-over %r x%d' % (probe, n))
    assert s.count('portal UC-wise coverage table') == 0, 'a consumer still cites the portal table'
    assert s.count(PREV) == 1, 'the prior read should survive only in the NDCOV subtitle'
    left = [m.start() for m in re.finditer(re.escape('16-Dec-2026 18:36'), s)]
    for pos in left:
        print('  LEFTOVER 18:36 in: ...' + s[max(0, pos - 200):pos + 120].replace('\r\n', ' ~ ') + '...')
    assert not left, 'the 16-Dec portal-only vintage is still quoted'

    pure_crlf(s)
    assert s != original
    print('\ncdelta: file %d -> %d bytes (%+d)' % (len(original), len(s), len(s) - len(original)))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_dec17_1217e.html')
    assert not os.path.exists(bak), 'backup exists, refusing to overwrite: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    print('wrote %s (backup %s)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
