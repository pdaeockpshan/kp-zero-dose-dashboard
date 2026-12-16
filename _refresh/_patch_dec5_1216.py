# -*- coding: utf-8 -*-
"""Ingest the 16-Dec-2026 campaign-day-5 portal reads into the master index.html.

Owner's instruction of 16-Dec covered seven streams; CTRAN was patched by _patch_ctran_1216b.py
and this pass takes the other six that moved: ICM household clusters (district + UC grain), team /
fixed-site / transit-site / supervisor monitoring, and recorded zero dose.

Coverage deliberately does NOT move. No 16-Dec IDIMS district-UC daily control-room export was
filed, and the portal coverage view carries no campaign-day dimension, so rewriting CDLIVE/NDCOV
from it would break vo == v1+v2+v3+v4 and mislabel day-attributed columns. The recorded-zero-dose
register therefore changes source mid-campaign (15-Dec 23:04 control-room, day 4 -> 16-Dec 18:36
portal coverage view, day 5) and the two zero-dose totals differ by 479. That split vintage is
stated in ADV.src, decZdNote(), #adHint, the round-by-round hint and cdHint rather than hidden.

Payloads written: CQ, ICMDD, NOCD, NDZD, ADV. Every figure is parsed from the capture JSONs; only
the historical restatement figures in the monitoring note are typed, and they cite _cap/team_grain_1216.txt.

Run with --apply to write; without it the report is printed and nothing is saved.
"""
import collections
import copy
import datetime
import io
import json
import os
import re
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path('C:/Users/HD/Documents/kp-zero-dose-dashboard/_refresh')
INDEX = HERE.parent / 'index.html'
CAMP = 'DEC-26-1'
DATE = '2026-12-16'
ASOF = '16-Dec-2026'
DAY = 5
ICM_D_READ = '15:40'
ICM_U_READ = '15:47'
MON_CAP = '16:11'
ZD_READ = '16-Dec-2026 18:36 PKT'
CRLF = '\r\n'
DECODER = json.JSONDecoder()
NAMES = ('CQ', 'ICMDD', 'NOCD', 'NDZD', 'ADV')
ND = '\u2013'          # real en dash: payload strings are written with ensure_ascii=False
EM = '\u2014'
OLD_ICM_CLUSTERS = '12,420'
OLD_TIME = '15-Dec-2026 21:15'   # substring common to every stale day-4 monitoring read note
UCS, DISTS, CLUSTERS = 1401, 37, 12599
ZD_ROWS, ZD_SUM = 1402, 46524
COVERAGE_ZD = 46045              # CDLIVE/NDCOV day-4 recorded zero dose, kept as-is
# team-monitoring column restatement history, from _cap/team_grain_1216.txt
PRIOR_TEAM_READS = (3286, 43422)
FORM24_ROWS = (85819, 87296)
FORM24_GRAINS = {'district-team': 295, 'UC-team': 5674, 'UC-team-day': 18997}
DF = {
    'tuc': 4, 'ruc': 5, 'cl': 6, 'hh': 7, 'door': 8, 'nr': 9, 'dw': 10,
    'rc': 11, 'rv': 12, 'mi': 14, 'tdn': 15, 'tm': 16, 'na': 17,
    'rf': 18, 'gr': 19, 'gv': 20, 'seen': 22, 'fm': 23, 'nvfm': 25,
    'epi': 26, 'unv': 29, 'pca': 30, 'ma': 31,
}
UF = {
    'cl': 7, 'hh': 8, 'door': 9, 'nr': 10, 'dw': 11, 'rc': 12, 'rv': 13,
    'mi': 15, 'tdn': 16, 'tm': 17, 'na': 18, 'rf': 19, 'gr': 20,
    'gv': 21, 'seen': 23, 'fm': 24, 'nvfm': 26, 'epi': 27,
    'unv': 30, 'pca': 31, 'ma': 32,
}
DSHIFT, USHIFT = 3, 6
FIELDS = ['cl', 'hh', 'rc', 'rv', 'mi', 'tdn', 'tm', 'na', 'rf', 'gr', 'gv',
          'seen', 'fm', 'nvfm', 'epi', 'mon', 'pca', 'ma']
ICM_KEYS = ['dv', 'd', 't', 'uc', 'cl', 'hh', 'rc', 'rv', 'mi', 'nt', 'tv',
            'na', 'rf', 'gr', 'gv', 'seen', 'fm', 'nvfm', 'epi', 'mon', 'pca', 'ma']

ICMDD_SRC = (
    'EOC portal ICM HH cluster monitoring (IDIMS form 11), UC-wise table, one row per UC '
    '(%s UCs, %d districts, %s clusters, all days of work), read %s %s PKT; the district-grain '
    'table read at %s earlier the same afternoon agrees with it on every cluster count, the UC '
    'list is the same %s as the 15-Dec read, and Khyber/Bara UC AKAKHEL MAIRA is still absent'
    % (format(UCS, ','), DISTS, format(CLUSTERS, ','), ASOF, ICM_U_READ, ICM_D_READ,
       format(UCS, ','))
)
CQ_ICM_SRC = ('EOC portal, Intra Campaign Monitoring (Cluster) district table '
              '(%s UCs, %d districts, %s clusters, all days of work), read %s %s PKT'
              % (format(UCS, ','), DISTS, format(CLUSTERS, ','), ASOF, ICM_D_READ))
ADMIN_SRC_KEEP = 'IDIMS NID December 2026 district' + ND + 'UC daily control-room export'
ADV_SRC_OLD = ('NID Dec 2026 recorded zero dose: district' + ND + 'UC daily control-room export '
               'read 15-Dec-2026 23:04 PKT, data through Day 4 (15-Dec) ' + EM + ' the same 23:04 '
               'read as the coverage grid; covered, digitization and validation returns awaited')
ADV_SRC_NEW = ('NID Dec 2026 recorded zero dose: EOC portal summary-reported-coverage UC-wise '
               'table read ' + ZD_READ + ', cumulative campaign day ' + str(DAY) + ' (16-Dec). '
               'The 16-Dec IDIMS district' + ND + 'UC daily control-room export was not filed, so '
               'this register sits one read ahead of the day-attributed coverage grid (15-Dec '
               '23:04, day 4) and the two recorded-zero-dose totals differ by '
               + format(ZD_SUM - COVERAGE_ZD, ',') + '; covered, digitization and validation '
               'returns awaited')

# JS prose keeps the 6-character \u escapes, so these anchors are raw strings
PROSE = [
    (r'15-Dec-2026 21:15\u201321:16', r'16-Dec-2026 15:40\u201316:11', 4),
    ('IDIMS form 11 (1,401 UCs), 15-Dec-2026.', 'IDIMS form 11 (1,401 UCs), 16-Dec-2026.', 1),
    ('cumulative through Day 4 (15-Dec), from the 15-Dec-2026 23:04 PKT export',
     'cumulative through campaign Day 5 (16-Dec), from the 16-Dec-2026 18:36 PKT portal coverage '
     'read; the 16-Dec IDIMS control-room export was not filed, so the coverage columns still '
     'carry the 15-Dec 23:04 day-4 register', 1),
    ('through Day 4 (15-Dec), read 15-Dec-2026 23:04 PKT',
     'through campaign Day 5 (16-Dec), read 16-Dec-2026 18:36 PKT from the portal UC-wise '
     'coverage table, while the day-attributed coverage grid still carries the 15-Dec 23:04 '
     'control-room export', 1),
    ("function decZdNote(){return NDZD.label+' is in progress. Recorded zero dose is cumulative "
     "through Day '+NDZD.day+' ('+NDZD.asof+'), read '+NDZD.read+'. Covered, digitized and "
     "validated returns are awaited; no uncovered count, coverage rate or performance ranking "
     "is inferred.';}",
     "function decZdNote(){return NDZD.label+' is in progress. Recorded zero dose is cumulative "
     "through campaign Day '+NDZD.day+' ('+NDZD.asof+'), read '+NDZD.read+' from the portal "
     "UC-wise coverage table; the 16-Dec IDIMS daily control-room export was not filed, so the "
     "day-attributed coverage columns still carry the 15-Dec 23:04 day-4 register. Covered, "
     "digitized and validated returns are awaited; no uncovered count, coverage rate or "
     "performance ranking is inferred.';}", 1),
    ("recorded zero dose: <b>IDIMS NID December 2026</b> district\\u2013UC daily control-room "
     "export, read <b>'+CDLIVE.read+'</b> \\u2014 filing continues through the day.",
     "<b>IDIMS NID December 2026</b> district\\u2013UC daily control-room export, read "
     "<b>'+CDLIVE.read+'</b> \\u2014 filing continues through the day; recorded zero dose: portal "
     "UC-wise coverage table, read <b>'+NDZD.read+'</b>.", 1),
]


def K(value):
    return str(value).upper().replace(' ', '')


def integer(value, blank=False):
    text = '' if value is None else str(value).strip().replace(',', '')
    if not text or text == '-':
        assert blank, 'Unexpected blank count'
        return 0
    number = Decimal(text)
    assert number.is_finite() and number >= 0 and number == number.to_integral_value(), value
    return int(number)


def dump(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).replace('<', '\\u003c')


def decl(text, name):
    """Start offset of the single top-level `const/var/let name = ...` declaration."""
    hits = [m for m in re.finditer(r'(?:const|var|let)\s+' + name + r'\s*=\s*', text)
            if m.start() == 0 or text[m.start() - 1] == '\n']
    assert len(hits) == 1, ('const anchor', name, len(hits))
    return hits[0]


def raw_head(text, name, window=4000):
    """Declaration-anchored head of a const, compared without parsing it (CTRAN is JS, not JSON)."""
    start = decl(text, name).start()
    head = text[start:start + window]
    assert len(head) == window, ('short literal', name)
    return head


def literal(text, name):
    """(start, end, parsed) of the JSON literal in the top-level `const name = {...};`"""
    start = decl(text, name).end()
    assert text[start] in '{[', ('literal start', name)
    depth, instr, esc, i = 0, False, False, start
    while i < len(text):
        c = text[i]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c in '{[':
            depth += 1
        elif c in '}]':
            depth -= 1
            if depth == 0:
                break
        i += 1
    assert depth == 0 and not instr, ('unterminated literal', name)
    assert text[i + 1:i + 2] == ';', ('literal terminator', name)
    value = json.loads(text[start:i + 1])
    assert isinstance(value, dict), name
    return start, i + 1, value


def pure_crlf(text):
    assert CRLF in text
    remainder = text.replace(CRLF, '')
    assert '\r' not in remainder and '\n' not in remainder, 'Not pure CRLF'


def unchanged_except(before, after, allowed):
    assert before.keys() == after.keys(), ('schema changed', list(before), list(after))
    for key in before:
        if key not in allowed:
            assert before[key] == after[key], ('unintended change', key)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O: validation assertions are required')
    apply = '--apply' in sys.argv
    original_bytes = INDEX.read_bytes()
    original = original_bytes.decode('utf-8')
    original_stat = INDEX.stat()
    pure_crlf(original)
    before, spans = {}, {}
    for name in NAMES:
        a, b, value = literal(original, name)
        before[name], spans[name] = value, (a, b)
    after = copy.deepcopy(before)
    inputs = {}

    def load(name):
        raw = (HERE / name).read_bytes()
        inputs[HERE / name] = raw
        value = json.loads(raw.decode('utf-8-sig'))
        if isinstance(value, str):
            value = json.loads(value)
        assert isinstance(value, dict), name
        assert value['stamp'].startswith('Last Update: Dec 16, 2026 '), (name, value['stamp'])
        if 'sel' in value:
            for key in ('cday[]', 'district[]', 'province[]'):
                assert not value['sel'].get(key) or value['sel'].get(key) == ['All'], (name, key)
        return value

    old_cq = before['CQ']
    canonical = {K(d): d for d in old_cq['icm'][CAMP]}
    assert len(canonical) == len(old_cq['icm'][CAMP]) == DISTS

    def district(value):
        assert K(value) in canonical, ('Unknown district', value)
        return canonical[K(value)]

    # ---- ICM household clusters, district wise ----
    dcap = load('_icm_dist_1216_full.json')
    assert dcap['nrows'] == len(dcap['rows']) == DISTS and dcap['ncols'] == len(dcap['leaf']) == 32
    assert dcap['day'] == 'All' and dcap['viewName'] == 'District Wise'
    drows = dcap['rows']
    assert all(len(r) == 32 and r[0] == 'NID DEC 26' and r[1] == 'KP' for r in drows)
    tf = dcap['total_raw'].split(',')
    assert tf[0] == 'Total' and len(tf) == 29, (tf[0], len(tf))
    dicm = {}
    for row in drows:
        d = district(row[3])
        assert d not in dicm, ('Duplicate district', d)
        dicm[d] = {key: integer(row[i]) for key, i in DF.items()}
    assert set(dicm) == set(canonical.values())
    dtot = {key: sum(v[key] for v in dicm.values()) for key in DF}
    assert dtot == {key: integer(tf[i - DSHIFT]) for key, i in DF.items()}, 'ICM district total row'
    for d, v in dicm.items():
        assert v['ruc'] <= v['tuc'] and v['rv'] <= v['rc'] and v['gv'] <= v['gr'], d
        assert v['fm'] <= v['seen'] and v['nvfm'] <= v['fm'] and v['door'] <= v['hh'], d
        assert v['mi'] == v['tdn'] + v['tm'] + v['na'] + v['rf'], ('Missed breakdown', d)
    assert dtot['tuc'] == UCS and dtot['cl'] == CLUSTERS, (dtot['tuc'], dtot['cl'])

    # ---- ICM household clusters, UC wise ----
    ucap = load('_icm_uc_1216_full.json')
    urows = ucap['rows']
    assert ucap['nrows'] == len(urows) == UCS and ucap['ncols'] == len(ucap['leaf']) == 33
    assert ucap['day'] == 'All' and ucap['viewName'] == 'UC Wise'
    assert ucap['read'].endswith('%s PKT' % ICM_U_READ)
    assert all(len(r) == 33 and r[0] == 'NID DEC 26' and r[1] == 'KP' for r in urows)
    umap, uagg = {}, {d: collections.Counter() for d in dicm}
    for row in urows:
        d = district(row[3])
        key = (d, str(row[4]).strip(), str(row[5]).strip())
        assert key not in umap, ('Duplicate UC', key)
        umap[key] = row
        uagg[d].update({field: integer(row[UF[field]], blank=True) for field in UF})
    utot = {field: sum(v[field] for v in uagg.values()) for field in UF}
    assert utot == {field: dtot[field] for field in UF}, 'ICM district/UC totals disagree'
    for d in dicm:
        assert dict(uagg[d]) == {field: dicm[d][field] for field in UF}, ('District/UC grain', d)
    assert ucap['checks']['rows_per_district_equals_total_ucs'] is True
    assert ucap['checks']['ucs'] == UCS and ucap['checks']['districts'] == DISTS
    alias = lambda m: {('unv' if k == 'fu' else k): v for k, v in m.items()}  # noqa: E731
    for tag in ('total_row', 'kp_sums'):
        got = alias(ucap['checks'][tag])
        assert set(UF) <= set(got), (tag, sorted(set(UF) - set(got)))
        for field in UF:
            assert integer(got[field]) == utot[field], (tag, field, got[field], utot[field])

    # ---- ICMDD payload ----
    old_icm = before['ICMDD']
    assert old_icm['k'] == ICM_KEYS and old_icm['v'] == CAMP
    old_keys = [(r[1], r[2], r[3]) for r in old_icm['u']]
    assert len(old_keys) == len(set(old_keys)) == UCS
    assert set(old_keys) == set(umap), ('UC register moved',
                                        sorted(set(old_keys) ^ set(umap))[:4])
    icm = after['ICMDD']
    icm['asof'] = DATE
    icm['src'] = ICMDD_SRC
    icm['u'] = []
    for old in old_icm['u']:
        assert len(old) == 22
        row = umap[(old[1], old[2], old[3])]
        assert [K(old[0]), K(old[1]), K(old[2]), K(old[3])] == \
               [K(row[2]), K(row[3]), K(row[4]), K(row[5])], ('UC identity moved', old[:4])
        icm['u'].append(old[:4] + [0 if field == 'mon' else integer(row[UF[field]], blank=True)
                                   for field in FIELDS])
    assert len(icm['u']) == UCS
    assert set(old_icm['tot']) == set(UF) | {'mon'}
    icm['tot'] = {key: (0 if key == 'mon' else utot[key]) for key in old_icm['tot']}
    for i, field in enumerate(FIELDS, 4):
        assert sum(r[i] for r in icm['u']) == icm['tot'][field], ('ICMDD sum', field)

    # ---- supervisor monitoring ----
    svcap = load('_sv_1216.json')
    srows = svcap['rows']
    assert svcap['nrows'] == len(srows) == DISTS + 3 and svcap['widths'] == [len(r) for r in srows]
    assert srows[0][:5] == ['Campaign name', 'Province name', 'District name',
                            '# Supervisors Monitored', '# of Cluster']
    assert srows[0][5:9] == ['Supervisor Carrying Necessary Items for Missed Children and Team Support',
                             '% Checklist Completed', '% Supervisor supported teams',
                             '% Quality of the IPC Skills of the supervisor with the teams']
    assert srows[1] == ['% Vaccine Carrier', '% OPV vials', '% Finger markers',
                        '% Cold Chain maintained', '% Microplan Updated',
                        '% Supervisor carrying Vitamin-A', '% Name and ID match']
    assert srows[-1][0] == 'Total' and len(srows[-1]) == 15
    sbody = srows[2:-1]
    assert len(sbody) == DISTS and all(len(r) == 15 for r in sbody)
    sv = {}
    for row in sbody:
        assert row[0] == 'NID DEC 26' and row[1] == 'KP', row[:2]
        d = district(row[2])
        assert d not in sv, d
        # columns 5-14: 7 item shares, checklist, teams supported, IPC quality
        sv[d] = [round(float(v), 2) for v in row[5:15]]
        assert all(0 <= v <= 100 for v in sv[d]), (d, sv[d])
    assert set(sv) == set(dicm)
    supervisors = sum(integer(row[3]) for row in sbody)
    svclusters = sum(integer(row[4]) for row in sbody)
    assert supervisors == integer(srows[-1][3]) == 5779, supervisors
    assert svclusters == integer(srows[-1][4]) == 5781, svclusters
    assert supervisors != svclusters, 'supervisors and clusters became equal again'

    def monitoring(name, header, count, width):
        value = load(name)
        rows = value['rows']
        assert value['nrows'] == len(rows) == count + 2, (name, value['nrows'])
        assert value['widths'] == [len(r) for r in rows], name
        assert rows[0][:4] == ['Campaign name', 'Province name', 'District name', header], (name, rows[0][:4])
        assert len(rows[0]) == width and all(len(r) == width for r in rows), (
            name, sorted({len(r) for r in rows}))
        assert rows[-1][0] == 'Total', name
        body = rows[1:-1]
        assert len(body) == count, (name, len(body))
        result = {}
        for row in body:
            assert row[0] == 'NID DEC 26' and row[1] == 'KP', (name, row[:2])
            d = district(row[2])
            assert d not in result, (name, d)
            result[d] = integer(row[3])
        assert sum(result.values()) == integer(rows[-1][3]), name
        return result

    team = monitoring('_team_1216.json', '# Teams Monitored', DISTS, 27)
    fixed = monitoring('_fixed_1216.json', '# Fixed Sites Monitored', DISTS, 20)
    transit = monitoring('_transit_1216.json', '# Sites Visited', 35, 25)
    assert set(team) == set(dicm), 'Bannu is back in the team table: 36 -> 37 districts'
    assert set(fixed) == set(dicm)
    assert set(transit) < set(dicm), sorted(set(dicm) - set(transit))

    MON_HEAD = (
        'EOC portal ICM monitoring tables, read %s %s%s%s PKT: team-monitoring entries %s in '
        '%d districts, snapshot %s (Bannu files again); the column counts monitoring forms, not '
        'distinct teams '
        % (ASOF, ICM_D_READ, ND, MON_CAP, format(sum(team.values()), ','), len(team), MON_CAP)
    )
    MON_TAIL = (
        'the same table reported %s on 15-Dec at 21:15 and %s in a 16-Dec 16:00 read, against '
        'form-24 line lists of %s and %s rows whose distinct grains are only %s district-teams, '
        '%s UC-teams and %s UC-team-days, so the daily/cumulative basis stays unconfirmed; '
        'fixed sites monitored %s in %d districts; transit sites visited %s in %d districts; '
        'supervisor %s supervisors over %s clusters in %d districts. All timestamps are %s PKT; '
        'the pages own Last Update header (03:35%s04:00) is a cached label, not a data-as-of stamp.'
        % (format(PRIOR_TEAM_READS[0], ','), format(PRIOR_TEAM_READS[1], ','),
           format(FORM24_ROWS[0], ','), format(FORM24_ROWS[1], ','),
           format(FORM24_GRAINS['district-team'], ','), format(FORM24_GRAINS['UC-team'], ','),
           format(FORM24_GRAINS['UC-team-day'], ','), format(sum(fixed.values()), ','), len(fixed),
           format(sum(transit.values()), ','), len(transit), format(supervisors, ','),
           format(svclusters, ','), len(sv), ASOF, ND)
    )
    monitoring_source = MON_HEAD + EM + ' ' + MON_TAIL

    # ---- CQ ----
    cq = after['CQ']
    cq['asof'] = DATE
    cq['icm'][CAMP] = {}
    for d, old in old_cq['icm'][CAMP].items():
        g = dicm[d]
        value = {}
        for key in old:
            if key == 'op':
                value[key] = round((g['tdn'] + g['tm']) / g['mi'] * 100, 2) if g['mi'] else 0.0
            elif key == 'sv':
                value[key] = sv[d]
            else:
                value[key] = g[key]
        assert value.keys() == old.keys(), d
        cq['icm'][CAMP][d] = value
    assert sum(v['cl'] for v in cq['icm'][CAMP].values()) == CLUSTERS
    assert all(len(v['sv']) == 10 for v in cq['icm'][CAMP].values())
    assert {K(d) for d in cq['adm'][CAMP]} == set(canonical)
    meta = cq['meta'][CAMP]
    meta.update(day=DAY, start='2026-12-12', asof=ASOF, read=DATE, svUc=0, ucIcm=0, admHh=1)
    meta['src'].update({
        'icm': CQ_ICM_SRC,
        'sv': ('EOC portal, Supervisor Monitoring district table (%d districts, %s supervisors, '
               '%s clusters %s the two columns no longer agree), read %s %s PKT'
               % (len(sv), format(supervisors, ','), format(svclusters, ','), EM, ASOF, MON_CAP)),
        'nm': monitoring_source,
    })
    assert meta['src']['admin'] == old_cq['meta'][CAMP]['src']['admin'] == ADMIN_SRC_KEEP + \
        ', read 15-Dec-2026 23:04 PKT; coverage as of 15-Dec-2026, day 4'
    assert meta['src']['op'] == old_cq['meta'][CAMP]['src']['op']

    no = after['NOCD']
    no['asof'] = DATE
    nc = no['camps']['NID Dec 26']
    nc.update(tv=dict(sorted(team.items())), fx=dict(sorted(fixed.items())),
              tr=dict(sorted(transit.items())),
              sp={d: {'chk': sv[d][7], 'sup': sv[d][8]} for d in sorted(sv)},
              asof=ASOF, src=monitoring_source)

    # ---- recorded zero dose (new source, disclosed) ----
    zcap = load('_dec5_1216.json')
    assert zcap['stamp'] == 'Last Update: Dec 16, 2026 06:28 pm)'
    assert zcap['n'] == len(zcap['rows']) == ZD_ROWS and zcap['dists'] == DISTS
    assert zcap['dropped_idle_ucs'] == 0 and zcap['campaign'] == CAMP
    assert sum(r['rep'] for r in zcap['rows']) == zcap['sum'] == ZD_SUM
    adv_old, u_old, ds_old = before['ADV'], before['ADV']['u'], before['ADV']['ds']
    seen_i = set()
    for r in zcap['rows']:
        assert 0 <= r['i'] < len(u_old) and r['i'] not in seen_i, r['i']
        seen_i.add(r['i'])
        assert re_full(str(ds_old[u_old[r['i']][0]])) == re_full(str(r['d'])), r
        assert re_full(str(u_old[r['i']][2])) == re_full(str(r['u'])), r
        assert str(r['code']).isdigit() and len(str(r['code'])) == 8, r
    nz = after['NDZD']
    old_nz = before['NDZD']
    old_by_i = {x[0]: x for x in old_nz['r']}
    assert set(old_by_i) < seen_i, 'the day-4 UC set must be a strict subset'
    for r in zcap['rows']:
        if r['i'] in old_by_i:
            assert old_by_i[r['i']][2] == r['code'], ('UC code moved', r['i'])
    nz['r'] = [[r['i'], r['rep'], r['code']] for r in zcap['rows']]
    nz.update(read=ZD_READ, asof=ASOF, day=DAY)
    assert set(nz) == set(old_nz) and nz['label'] == old_nz['label']
    assert sum(x[1] for x in nz['r']) == ZD_SUM

    # ---- ADV: same register as NDZD, so the two grains cannot disagree ----
    adv = after['ADV']
    adv['asof'] = DATE
    assert adv['src'].count(ADV_SRC_OLD) == 1, 'ADV note anchor'
    adv['src'] = adv['src'].replace(ADV_SRC_OLD, ADV_SRC_NEW, 1)
    assert len(adv['c']) == len(adv['r']) == 44 and adv['c'][43]['n'] == 'NID Dec 2026'
    row43 = [[r['i'], r['rep'], None] for r in zcap['rows']]
    assert [[x[0], x[1]] for x in row43] == [[x[0], x[1]] for x in nz['r']]
    assert sum(x[1] for x in row43) == ZD_SUM
    assert len(adv_old['r'][43]) == 1312 and sum(x[1] for x in adv_old['r'][43]) == 43176
    adv['r'] = adv_old['r'][:43] + [row43]
    for i in range(43):
        assert adv['r'][i] == adv_old['r'][i], ('earlier campaign moved', i)

    unchanged_except(old_icm, icm, {'src', 'asof', 'u', 'tot'})
    unchanged_except(old_cq, cq, {'asof', 'icm', 'adm', 'meta'})
    unchanged_except(old_cq['adm'], cq['adm'], set())
    unchanged_except(old_cq['adm'][CAMP], cq['adm'][CAMP], set())
    for section in ('icm', 'meta'):
        unchanged_except(old_cq[section], cq[section], {CAMP})
    unchanged_except(old_cq['meta'][CAMP], meta,
                     {'day', 'start', 'asof', 'read', 'svUc', 'ucIcm', 'admHh', 'src'})
    unchanged_except(old_cq['meta'][CAMP]['src'], meta['src'], {'icm', 'sv', 'nm'})
    unchanged_except(before['NOCD'], no, {'asof', 'camps'})
    unchanged_except(before['NOCD']['camps'], no['camps'], {'NID Dec 26'})
    unchanged_except(before['NOCD']['camps']['NID Dec 26'], nc,
                     {'tv', 'fx', 'tr', 'sp', 'asof', 'src'})
    unchanged_except(old_nz, nz, {'read', 'asof', 'day', 'r'})
    unchanged_except(adv_old, adv, {'asof', 'src', 'r'})

    edits = []

    def edit(a, b, value, label):
        assert 0 <= a < b <= len(original)
        edits.append((a, b, value, label))

    for name in NAMES:
        edit(spans[name][0], spans[name][1], dump(after[name]), name)
    for old, new, count in PROSE:
        assert original.count(old) == count, ('Prose count', old[:60], original.count(old))
        start = 0
        for _ in range(count):
            a = original.index(old, start)
            edit(a, a + len(old), new, 'prose')
            start = a + len(old)

    pieces, reverse_spans = [], []
    cursor = candidate_length = 0
    for a, b, value, label in sorted(edits):
        assert a >= cursor, ('Overlapping edits', label)
        unchanged = original[cursor:a]
        pieces.extend((unchanged, value))
        candidate_length += len(unchanged)
        reverse_spans.append((candidate_length, candidate_length + len(value), original[a:b]))
        candidate_length += len(value)
        cursor = b
    pieces.append(original[cursor:])
    candidate = ''.join(pieces)
    pure_crlf(candidate)
    restored = candidate
    for a, b, old in reversed(reverse_spans):
        restored = restored[:a] + old + restored[b:]
    assert restored == original, 'Changes outside the payload/prose allowlist'
    for name in ('CDLIVE', 'NDCOV', 'TRIG', 'CTRAN'):
        # CTRAN is a single-quoted JS literal so json.loads cannot reach it; restored == original
        # is the complete guarantee, this pins each untouched const by its declaration head.
        assert raw_head(original, name) == raw_head(candidate, name), (name, 'head moved')
    for name in NAMES:
        _, _, value = literal(candidate, name)
        assert value == after[name], ('Payload round-trip', name)
        _, _, again = literal(original, name)
        assert again == before[name], ('Original re-parse', name)
    stale = (OLD_TIME, OLD_ICM_CLUSTERS)
    for name in ('CQ', 'ICMDD', 'NOCD'):
        _, _, value = literal(candidate, name)
        text = dump(value)
        for pat in stale:
            assert pat not in text, (name, pat)
    for pat, names in (('23:04', ('NDZD',)), ('23:04 read as the coverage grid', ('ADV',))):
        for name in names:
            _, _, value = literal(candidate, name)
            assert pat in dump(before[name]) and pat not in dump(value), (name, pat)
    assert ADMIN_SRC_KEEP in dump(after['CQ']), 'coverage provenance must survive'
    for old, new, count in PROSE:
        assert old not in candidate, ('stale prose survived', old[:60])
        assert candidate.count(new) == original.count(new) + count, ('new prose count', new[:50])
    for guard in ('dN<=4', 'dayN<=4', '(CDY.dayBasis||1)<=4', 'F.dayN<=4',
                  'isDec&&F.dt&&dayN<=4', 'sDt&&dayN<=4'):
        assert original.count(guard) == candidate.count(guard) > 0, ('day guard moved', guard)
    for gone in ('dN<=3', 'dayN<=3'):
        assert original.count(gone) == candidate.count(gone) == 0, gone
    # the coverage grid keeps its day-4 filing label (raw_head above proved the const itself is
    # byte-identical, so this only pins that the label really was there before)
    assert original.count('"sub":"Day 4') == candidate.count('"sub":"Day 4') == 1

    def original_unchanged():
        stat = INDEX.stat()
        assert (stat.st_size, stat.st_mtime_ns) == (original_stat.st_size, original_stat.st_mtime_ns), \
            'index.html changed while building'
        assert INDEX.read_bytes() == original_bytes, 'index.html changed while building'

    for path, raw in inputs.items():
        assert path.read_bytes() == raw, ('Input changed while building', str(path))
    original_unchanged()

    print('ICMDD: %d UC rows, %s clusters, %s houses, recall %s/%s, missed %s, seen %s' % (
        len(icm['u']), format(utot['cl'], ','), format(utot['hh'], ','),
        format(utot['rc'], ','), format(utot['rv'], ','), format(utot['mi'], ','),
        format(utot['seen'], ',')))
    print('CQ.icm: %d districts, op recomputed, sv[10] refreshed; ABOTABAD cl %d tdn %d tm %d' % (
        len(cq['icm'][CAMP]), cq['icm'][CAMP]['ABOTABAD']['cl'],
        cq['icm'][CAMP]['ABOTABAD']['tdn'], cq['icm'][CAMP]['ABOTABAD']['tm']))
    print('Monitoring: team %s (%d districts, Bannu back), fixed %s (%d), transit %s (%d), '
          'supervisor %s / clusters %s' % (
              format(sum(team.values()), ','), len(team), format(sum(fixed.values()), ','),
              len(fixed), format(sum(transit.values()), ','), len(transit),
              format(supervisors, ','), format(svclusters, ',')))
    print('NDZD: %d rows -> %s (was %d / %s, day 4); +86 UCs, 0 dropped, delta vs CDLIVE.zd %+d' % (
        len(nz['r']), format(ZD_SUM, ','), len(old_nz['r']),
        format(sum(x[1] for x in old_nz['r']), ','), ZD_SUM - COVERAGE_ZD))
    print('ADV.r[43]: 1,312 / 43,176 (stale) -> %s rows / %s, aligned with NDZD'
          % (format(len(row43), ','), format(sum(x[1] for x in row43), ',')))
    print('CDLIVE day 4, NDCOV day 4, CQ.admin, TRIG, CTRAN untouched')
    for tag, note in (('ICMDD.src', icm['src']), ('CQ.sv', meta['src']['sv']),
                      ('CQ.nm', monitoring_source), ('ADV.src', adv['src'])):
        print('\n%s: %s' % (tag, note))
    print('delta: %d -> %d chars (%+d)' % (len(original), len(candidate), len(candidate) - len(original)))
    if not apply:
        print('\nDRY RUN, nothing written')
        return
    backup = HERE / ('_bak_index_before_dec5_' +
                     datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.html')
    with backup.open('xb') as handle:
        handle.write(original_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    assert backup.read_bytes() == original_bytes
    original_unchanged()
    with INDEX.open('r+', encoding='utf-8', newline='') as handle:
        assert handle.read() == original, 'index.html changed immediately before write'
        handle.seek(0)
        handle.write(candidate)
        handle.truncate()
        handle.flush()
        os.fsync(handle.fileno())
    written = INDEX.read_bytes()
    assert written == candidate.encode('utf-8'), 'Written candidate mismatch; backup: ' + str(backup)
    pure_crlf(written.decode('utf-8'))
    print('Updated: %s\nBackup: %s' % (INDEX, backup))
    print('No publishing performed.')


def re_full(text):
    """Normalise a place name for comparison (case, spaces and punctuation dropped)."""
    return ''.join(ch for ch in text.upper() if ch.isalnum())


if __name__ == '__main__':
    main()
