# -*- coding: utf-8 -*-
"""Ingest the 15-Dec-2026 23:04 control-room read (campaign day 4) into the master.

Five payloads move together because they share one source table, so the day-4 figures cannot
be quoted at two vintages in one page:
  CDLIVE  district x day roll-up, extended from 25 to 28 keys (v4/hp4/hv4)
  NDCOV   the district coverage grid fed from the same read
  NDZD    UC-wise recorded zero dose (the 08:00 round reconciled to CDLIVE.zd exactly, so a
          day-4 CDLIVE over a day-3 NDZD would have split the same measure across two reads)
  CQ      meta day + the admin source sentence
  ADV     the recorded-zero-dose note in its src string

Prose and the nine day-3 guards in the Daily analysis / brief code move to day 4 in the same
pass.  Extended-age rows from Export_tbl_controlroom (9).csv stay out of the district rows on
purpose: the published targets are the 0-5 band, so mixing the 0-10 activity into them would
report a coverage rate against a target that does not include those children.  It is stated as
a caveat instead.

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
READ = '2026-12-15 23:04 PKT'
NREAD = '15-Dec-2026 23:04 PKT'
ASOF = '2026-12-15'
NASOF = '15-Dec-2026'
DAY = 4
CRLF = '\r\n'
DUMPS = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731

EDITS = [
    # (label, old, new)  -- each must occur exactly once
    ('hp/hv day guard',
     "const hpD=dN<=3?(L['hp'+dN]||0):null, hvD=dN<=3?(L['hv'+dN]||0):null;",
     "const hpD=dN<=4?(L['hp'+dN]||0):null, hvD=dN<=4?(L['hv'+dN]||0):null;"),
    ('dose columns',
     'v1:L.v1||0,v2:L.v2||0,v3:L.v3||0,',
     'v1:L.v1||0,v2:L.v2||0,v3:L.v3||0,v4:L.v4||0,'),
    ('cumulative day sum',
     'let v=0;if(n>=1)v+=(r.v1||0);if(n>=2)v+=(r.v2||0);if(n>=3)v+=(r.v3||0);return v;',
     'let v=0;if(n>=1)v+=(r.v1||0);if(n>=2)v+=(r.v2||0);if(n>=3)v+=(r.v3||0);if(n>=4)v+=(r.v4||0);return v;'),
    ('cdDayInc bound', 'if(n<1||n>3)return null;', 'if(n<1||n>4)return null;'),
    ('kpi day ok', 'const dayOK=dayN>=1&&dayN<=3;', 'const dayOK=dayN>=1&&dayN<=4;'),
    ('grid total vs-day', "tot.cell.dcov=(sDt&&dayN<=3)?", "tot.cell.dcov=(sDt&&dayN<=4)?"),
    ('deck total vs-day', "isDec?body((ledDt&&(CDY.dayBasis||1)<=3)?", "isDec?body((ledDt&&(CDY.dayBasis||1)<=4)?"),
    ('brief dcov', 'F.dcov=(isDec&&F.dt&&dayN<=3)?', 'F.dcov=(isDec&&F.dt&&dayN<=4)?'),
    ('brief tile', 's:(F.dayN<=3?', 's:(F.dayN<=4?'),
    ('tab badge', '<span class="badge" id="bCD">Day 3</span>', '<span class="badge" id="bCD">Day 4</span>'),
    ('adHint',
     'cumulative through Day 3 (14-Dec), from the 15-Dec-2026 08:00 PKT export',
     'cumulative through Day 4 (15-Dec), from the 15-Dec-2026 23:04 PKT export'),
    ('round-by-round hint',
     'through Day 3 (14-Dec), read 15-Dec-2026 08:00 PKT',
     'through Day 4 (15-Dec), read 15-Dec-2026 23:04 PKT'),
]

ADMIN_SRC = ('IDIMS NID December 2026 district\u2013UC daily control-room export, read '
             + NREAD + '; coverage as of ' + NASOF + ', day 4')
ADV_SRC_OLD = ('NID Dec 2026 recorded zero dose: UC-wise IDIMS summary coverage export read '
               '15-Dec-2026 08:00 PKT, data through Day 3 (14-Dec); covered, digitization and '
               'validation returns awaited')
ADV_SRC_NEW = ('NID Dec 2026 recorded zero dose: district\u2013UC daily control-room export read '
               '15-Dec-2026 23:04 PKT, data through Day 4 (15-Dec) \u2014 the same 23:04 read as '
               'the coverage grid; covered, digitization and validation returns awaited')
SUB = ('Day 4 \u2014 2 of 37 districts (Peshawar, Khyber) have filed day 4; the other 35 are '
       'carried at their day 1\u20133 figures, revised in 24 districts since the 08:00 read')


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
    cap = json.loads(io.open(os.path.join(CAP, 'new_cdlive_1215g.json'), encoding='utf-8').read())
    dec = json.loads(io.open(os.path.join(CAP, 'dec4_1215h.json'), encoding='utf-8').read())

    # ---- CDLIVE ------------------------------------------------------------
    cd = json.loads(dashpatch.get_payload(s, 'CDLIVE'))
    before_cd = copy.deepcopy(cd)
    assert [k for k in cap['keys'] if k not in cd['k']] == ['v4', 'hp4', 'hv4'], cap['keys']
    assert [k for k in cd['k'] if k in cap['keys']] == [k for k in cap['keys'] if k in cd['k']], \
        'key order changed, not just extended'
    newk = list(cap['keys'])
    caprows = {NK(r['d']): r for r in cap['rows']}
    assert len(caprows) == len(cd['r']) == 37
    rows = []
    for old in cd['r']:
        o = dict(zip(cd['k'], old))
        g = caprows[NK(o['d'])]
        rows.append([g[k] for k in newk])
    for r, o in zip(rows, cd['r']):
        assert r[0] == o[0] and r[1] == o[1], 'district order or division moved'
        for key in ('tg', 'tgo', 'left'):
            i = newk.index(key)
            assert r[i] == o[cd['k'].index(key)], ('target/left moved: ' + key)
    cd.update(k=newk, r=rows, read=READ, asof=ASOF, day=DAY)
    for key in ('v1', 'v2', 'v3', 'v4', 'vh', 'vo', 'hp', 'hv', 'zd'):
        tot = sum(r[newk.index(key)] for r in rows)
        assert tot == cap['tot'][key], (key, tot, cap['tot'][key])
    for r in rows:
        d = dict(zip(newk, r))
        assert d['vo'] == d['v1'] + d['v2'] + d['v3'] + d['v4'], d['d']
        assert d['vh'] <= d['vo'], d['d']
        assert min(d[k] for k in ('vh', 'vo', 'hp', 'hv', 'na', 'ref', 'zd')) >= 0, d['d']
        assert d['sm'] == d['sna'] + d['srf'] and d['rm'] == d['na'] + d['ref'], d['d']
    assert sum(1 for r in rows if dict(zip(newk, r))['v4']) == 2
    unchanged = set(before_cd) | set(cd)
    assert unchanged == set(before_cd), sorted(unchanged - set(before_cd))
    for key in before_cd:
        if key not in ('k', 'r', 'read', 'asof', 'day'):
            assert before_cd[key] == cd[key], ('CDLIVE extra key moved: ' + key)
    s = put(s, 'CDLIVE', cd)

    # ---- NDCOV -------------------------------------------------------------
    nd = json.loads(dashpatch.get_payload(s, 'NDCOV'))
    ix = {r[0]: i for i, r in enumerate(nd['d'])}
    newd = []
    for old in nd['d']:
        g = caprows[NK(old[0])]
        assert old[2] == g['tg'] and old[3] == g['tgo'], ('target moved ' + old[0])
        newd.append([old[0], old[1], g['tg'], g['tgo'], g['vh'], g['hp'], g['hv'], None, None, old[9]])
    uc_total = sum(r[9] for r in newd)
    assert uc_total == nd['tot'][9] == nd['ucs'] == 1402, uc_total
    sums = [sum(r[i] for r in newd) for i in (2, 3, 4, 5, 6)]
    assert sums == [cap['tot']['tg'], cap['tot']['tgo'], cap['tot']['vh'],
                    cap['tot']['hp'], cap['tot']['hv']], sums
    nd.update(d=newd, tot=['-', '-'] + sums + [None, None, uc_total],
              asof=ASOF, read=READ, day=DAY, sub=SUB)
    assert nd['camp'] == 'NID DEC 26' and nd['hh'] == 1
    s = put(s, 'NDCOV', nd)

    # ---- NDZD --------------------------------------------------------------
    nz = json.loads(dashpatch.get_payload(s, 'NDZD'))
    old_nz = copy.deepcopy(nz)
    ucs = dec['rows']
    assert len(ucs) == dec['n'] == 1316
    assert sum(u['rep'] for u in ucs) == dec['sum'] == cap['tot']['zd'] == 46045, dec['sum']
    nz['r'] = [[u['i'], u['rep'], u['code']] for u in ucs]
    nz.update(read=NREAD, asof=NASOF, day=DAY)
    assert nz['label'] == old_nz['label']
    assert set(nz) == set(old_nz)
    old_by_i = {r[0]: r[1] for r in old_nz['r']}
    moved = [(r[0], old_by_i.get(r[0]), r[1]) for r in nz['r'] if old_by_i.get(r[0]) != r[1]]
    print('NDZD %d UC rows (was %d), %d UCs changed, %d new UC rows'
          % (len(nz['r']), len(old_nz['r']), len(moved), len(nz['r']) - len(old_nz['r'])))
    print('  sum %s (was %s)' % (format(sum(r[1] for r in nz['r']), ','),
                                 format(sum(r[1] for r in old_nz['r']), ',')))
    s = put(s, 'NDZD', nz)

    # ---- CQ ----------------------------------------------------------------
    cq = json.loads(dashpatch.get_payload(s, 'CQ'))
    meta = cq['meta'][CAMP]
    assert meta['day'] == 3 and meta['start'] == '2026-12-12'
    meta['day'] = DAY
    meta['src']['admin'] = ADMIN_SRC
    s = put(s, 'CQ', cq)

    # ---- ADV ---------------------------------------------------------------
    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    assert adv['src'].count(ADV_SRC_OLD) == 1, 'ADV note anchor'
    adv['src'] = adv['src'].replace(ADV_SRC_OLD, ADV_SRC_NEW, 1)
    s = put(s, 'ADV', adv)

    # ---- code + prose ------------------------------------------------------
    for label, old, new in EDITS:
        s = one(s, old, new, label)

    pure_crlf(s)
    assert s != original
    print('\ncdelta: file %d -> %d bytes (%+d)' % (len(original), len(s), len(s) - len(original)))
    print('CDLIVE day %s asof %s read %s, %d keys, %d rows, vo %s, vh %s, zd %s'
          % (cd['day'], cd['asof'], cd['read'], len(cd['k']), len(cd['r']),
             format(cap['tot']['vo'], ','), format(cap['tot']['vh'], ','), format(cap['tot']['zd'], ',')))
    print('coverage of overall target: 5,874,011/7,246,620 = 81.06%% -> %s/%s = %.2f%%'
          % (format(cap['tot']['vo'], ','), format(cap['tot']['tgo'], ','),
             cap['tot']['vo'] / cap['tot']['tgo'] * 100))
    print('NDCOV tot', nd['tot'])
    if not apply:
        print('\nDRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_dec4_1215h.html')
    assert not os.path.exists(bak), 'backup exists, refusing to overwrite: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    print('wrote %s (backup %s)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
