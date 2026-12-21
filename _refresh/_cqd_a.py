# -*- coding: utf-8 -*-
"""Stage A - install the concluded SNID Nov-26 and NID Dec-26 reads.

Owner's instruction of 21-Dec-2026: "check the overall data for SNID NOV and NID DEC-2026 in this
section as campaigns are concluded now". Both rounds have since closed and each has a concluded
district-grain summary export in Downloads, so the campaign overview moves off the mid-round
portal tables:

  CQ.adm    NOV-26-1 and DEC-26-1 re-based on _cap/concl_1221.json (asserted there).
  CQ.meta   closed / admRead / admHh / admMiss flags plus a re-vintaged src.admin.
  NOVF      the 29-key district rows re-based on the 11-Dec-2026 close-out export.
  NDCOV     household target and household children vaccinated re-based on the 20-Dec-2026
            concluded export; the administrative target column stays on the 17-Dec read.
  cqDist    the admin fallback carries the export own still-left-over split.

Nothing here changes a label; the day-N wording is stage B.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import CAP, DASH, MD, get, one, put, run  # noqa: E402

NOV_FILE = 'summary_SNID Nov 2026_2026-12-11_103332.xls'
# The export own district column is written free-hand ("WAZIR-S   LOWER", "BAR   SWAT", mixed case),
# while the payloads spell the same districts their own way, so every raw lookup goes through a
# spelling-free key. Nothing is renamed in the payloads themselves.
norm = lambda x: re.sub(r'[^A-Z0-9]', '', str(x).upper())  # noqa: E731
fmt_ = lambda v: '{:,}'.format(int(v))  # noqa: E731
DEC_FILE = 'summary_NID DEC 26_2026-12-20_085333.xls'
NOV_ASOF, NOV_READ, NOV_CLOSED = '2026-12-11', '11-Dec-2026 10:33', '2026-11-10'
DEC_ASOF, DEC_READ, DEC_CLOSED = '2026-12-20', '20-Dec-2026 08:53', '2026-12-18'
CQ_ASOF = '2026-12-21'
NOV = {'tgt': 4183183, 'vac': 4071582, 'pct': 97.33, 'sna': 72897, 'srf': 21517,
       'slo': 68460, 'stl': 162874, 'stp': 3.89, 'zd': 43484, 'zcv': 28717, 'afp': 176}
DEC = {'tgt': 6320085, 'vac': 5895194, 'ucs': 1402}
TAIL = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 18, 19, 20,
        22, 23, 24, 25, 26, 27, 28, 29, 30, 31]
SRC_NOV = ('EOC portal summary reported coverage export, SNID Nov 2026, province KP, district view, '
           'downloaded ' + NOV_READ + ' as the concluded close-out read (household target from '
           'planning, 27 districts, 996 UCs); supersedes the 05-Nov-2026 portal table taken while '
           'the round was running')
SRC_DEC = ('EOC portal summary coverage export, NID DEC 26, province KP, district view, downloaded '
           + DEC_READ + ' as the concluded read (household target from planning, 37 districts, '
           '1,402 UCs). This export publishes the household target and household children vaccinated '
           'only, so still NA, still refusing and the still-missed total are carried from the '
           '16-Dec-2026 portal table, which no concluded export has restated')


def num(x):
    return float(x) if '.' in str(x) else int(x)


def build():
    conc = json.load(open(os.path.join(CAP, 'concl_1221.json'), encoding='utf-8'))
    raw = json.load(open(os.path.join(CAP, 'concl_1221_raw.json'), encoding='utf-8'))
    assert len(conc['NOV-26-1']) == 27 and len(conc['DEC-26-1']) == 37
    for k, v in conc['NOV-26-1'].items():
        assert v['na'] + v['ref'] + v['slo'] == v['missed'], k
        assert v['target'] == v['kidsHH'], k
    assert {f: sum(v[f] or 0 for v in conc['NOV-26-1'].values())
            for f in ('target', 'vacc', 'na', 'ref', 'slo', 'missed')} == {
        'target': NOV['tgt'], 'vacc': NOV['vac'], 'na': NOV['sna'], 'ref': NOV['srf'],
        'slo': NOV['slo'], 'missed': NOV['stl']}
    assert sum(v['vacc'] for v in conc['DEC-26-1'].values()) == DEC['vac']
    return conc, raw


def fn(s):
    conc, rawr = build()
    cq = get(s, 'CQ')
    novf = get(s, 'NOVF')
    nd = get(s, 'NDCOV')
    nz = get(s, 'NOVZD')

    # ---- CQ.adm: both rounds on their concluded district-grain read ----
    # NOV is installed on the administrative target (4,808,167 province) while DEC already uses the
    # household planning target, so the same overview column means two different things. Both
    # concluded exports publish the household planning target only, so NOV moves onto that basis too.
    keys = set(cq['adm']['NOV-26-1']['BANNU'])
    assert cq['adm']['NOV-26-1']['BANNU']['target'] == 277922
    assert cq['adm']['NOV-26-1']['BANNU']['kidsHH'] == 223980
    assert sum(v['target'] for v in cq['adm']['NOV-26-1'].values()) == 4808167
    assert sum(v['vacc'] for v in cq['adm']['NOV-26-1'].values()) == 4114155
    assert cq['adm']['DEC-26-1']['BANNU']['vacc'] == 8054
    assert cq['adm']['DEC-26-1']['BANNU']['target'] == cq['adm']['DEC-26-1']['BANNU']['kidsHH']
    assert sum(v['target'] for v in cq['adm']['DEC-26-1'].values()) == 6320355
    assert sum(v['vacc'] for v in cq['adm']['DEC-26-1'].values()) == 5062432
    cq['adm']['NOV-26-1'] = conc['NOV-26-1']
    cq['adm']['DEC-26-1'] = conc['DEC-26-1']
    assert set(cq['adm']['NOV-26-1']['BANNU']) == keys | {'slo'}
    assert set(cq['adm']['DEC-26-1']['BANNU']) == keys | {'slo'}
    for d, v in cq['adm']['NOV-26-1'].items():
        assert abs(v['cov'] - round(v['vacc'] / v['target'] * 100, 2)) <= 0.02, d
    for d, v in cq['adm']['DEC-26-1'].items():
        assert v['target'] == v['kidsHH'] and v['slo'] == 0, d
    assert sum(v['target'] for v in cq['adm']['NOV-26-1'].values()) == NOV['tgt']
    assert sum(v['vacc'] for v in cq['adm']['NOV-26-1'].values()) == NOV['vac']
    assert sum(v['target'] for v in cq['adm']['DEC-26-1'].values()) == DEC['tgt']
    assert sum(v['vacc'] for v in cq['adm']['DEC-26-1'].values()) == DEC['vac']

    # ---- CQ.meta: closure, admin vintage, basis ----
    mn = cq['meta']['NOV-26-1']
    assert mn['day'] == 4 and mn['asof'] == '05-Nov-2026'
    mn['closed'] = NOV_CLOSED
    mn['admRead'] = NOV_ASOF
    mn['admHh'] = 1
    mn['admMiss'] = 1
    mn['src']['admin'] = SRC_NOV
    md = cq['meta']['DEC-26-1']
    assert md['day'] == 5 and md['asof'] == '16-Dec-2026' and md['admHh'] == 1
    md['closed'] = DEC_CLOSED
    md['admRead'] = DEC_ASOF
    md['admMiss'] = 0
    md['src']['admin'] = SRC_DEC
    assert cq['asof'] == '2026-12-16'
    cq['asof'] = CQ_ASOF
    s = put(s, 'CQ', cq)

    # ---- NOVF: the 11-Dec close-out export, same 26-value tail ----
    assert novf['asof'] == '2026-11-10' and len(novf['tot']) == 26 and len(novf['u']) == 27
    idx = dict((k, i - 3) for i, k in enumerate(novf['k']) if i >= 3)
    novr = dict((norm(k), v) for k, v in rawr['nov'].items())
    assert len(novr) == len(rawr['nov']) == 27
    rows, used = [], set()
    for row in novf['u']:
        d = row[1]
        nk = norm(d)
        assert nk not in used, 'duplicate district ' + d
        used.add(nk)
        src = novr[nk]
        assert src[1] == row[0] and norm(src[2]) == nk, d
        tail = [num(src[i]) for i in TAIL]
        assert len(tail) == 26
        rows.append([row[0], row[1], row[2]] + tail)
    assert used == set(novr) and len(rows) == 27
    tot = [num(rawr['nov_total'][i]) for i in TAIL]
    for k, want in NOV.items():
        assert tot[idx[k]] == want, (k, tot[idx[k]], want)
    for r in rows:
        assert r[3 + idx['sna']] + r[3 + idx['srf']] + r[3 + idx['slo']] == r[3 + idx['stl']], r[1]
    znz = dict((norm(x[1]), x) for x in nz['u'])
    assert len(znz) == len(nz['u']) == 27 and nz['camp'] == 'SNID Nov 2026'
    zd_mv = []
    for r in rows:
        z = znz[norm(r[1])]
        zd, zcv = r[3 + idx['zd']], r[3 + idx['zcv']]
        assert z[2] == zd, ('recorded zero dose disagrees', r[1], z[2], zd)
        if z[3] != zcv:
            zd_mv.append((r[1], z[3], zcv))
        z[3] = zcv
    assert sum(x[2] for x in nz['u']) == NOV['zd'], 'NOVZD reported'
    assert sum(x[3] for x in nz['u']) == NOV['zcv'], 'NOVZD covered'
    novf['u'] = rows
    novf['tot'] = tot
    novf['asof'] = NOV_ASOF
    novf['src'] = ('EOC portal summary coverage export, SNID Nov 2026, district-grain concluded '
                   'close-out read ' + NOV_READ)
    s = put(s, 'NOVF', novf)

    # ---- NOVZD: the same concluded export restated the covered side for one district ----
    assert nz['asof'] == '2026-12-10' and nz['tot']['cov'] == 28624
    nz['tot'] = {'rep': sum(x[2] for x in nz['u']), 'cov': sum(x[3] for x in nz['u']), 'n': len(nz['u'])}
    assert nz['tot']['rep'] == NOV['zd'] and nz['tot']['cov'] == NOV['zcv']
    nz['asof'] = NOV_ASOF
    nz['src'] = ('Export Summary Coverage (summary_SNID Nov 2026, district grain), read ' + NOV_READ
                 + ' as the concluded close-out read')
    nz['note'] = ('Concluded-round read, 27 districts. Reported holds at ' + fmt_(nz['tot']['rep'])
                  + ' in every district; covered moved from 28,624 (10-Dec read) to '
                  + fmt_(nz['tot']['cov']) + ' at the ' + NOV_READ + ' close-out export, '
                  + ', '.join('%s +%d' % (x[0], x[2] - x[1]) for x in zd_mv) + '.')
    s = put(s, 'NOVZD', nz)

    # ---- NDCOV: household target and vaccinated from the concluded 20-Dec export ----
    assert nd['day'] == 5 and nd['asof'] == '2026-12-16' and len(nd['d']) == 37
    decr = dict((norm(k), v) for k, v in rawr['dec'].items())
    assert len(decr) == len(rawr['dec']) == 37
    moved, dused = 0, set()
    for r in nd['d']:
        nk = norm(r[0])
        assert nk not in dused, 'duplicate district ' + r[0]
        dused.add(nk)
        src = decr[nk]
        assert src[1] == r[1] and norm(src[2]) == nk, r[0]
        if r[2] != int(src[3]):
            moved += 1
        r[2] = int(src[3])
        r[9] = int(src[4])
        r[4] = int(src[5])
    assert dused == set(decr)
    assert moved == 1, 'expected only the ORAKZAI target restatement, saw %d' % moved
    assert sum(r[2] for r in nd['d']) == DEC['tgt']
    assert sum(r[4] for r in nd['d']) == DEC['vac']

    nd['tot'][2] = sum(r[2] for r in nd['d'])
    nd['tot'][4] = sum(r[4] for r in nd['d'])
    nd['tot'][9] = sum(r[9] for r in nd['d'])
    assert nd['tot'][2] == DEC['tgt'] and nd['tot'][4] == DEC['vac'], 'NDCOV tot'
    assert nd['tot'][9] == DEC['ucs'] == nd['ucs'], 'NDCOV ucs'
    for i in (3, 5, 6):
        assert nd['tot'][i] == sum(r[i] for r in nd['d']), 'NDCOV tot column %d' % i
    nd['asof'] = DEC_ASOF
    nd['read'] = DEC_READ + ' PKT'
    nd['sub'] = ('Concluded round. Household target (planning) and household children vaccinated '
                 'are the 20-Dec-2026 08:53 PKT EOC portal summary coverage close-out read for all '
                 '37 districts; houses planned and houses visited stay on the 17-Dec-2026 19:55 '
                 'IDIMS district-UC daily read, which no concluded export has restated.')
    nd['src'] = ('EOC portal summary coverage export, NID DEC 26 (campaign DEC-26-1), province KP, '
                 'district view, downloaded ' + DEC_READ + ' PKT as the concluded read; the houses '
                 'planned and visited columns carry the 17-Dec-2026 19:55 PKT IDIMS NID December 2026 '
                 'district-UC daily control-room export')
    s = put(s, 'NDCOV', nd)

    # ---- CHD: the derived Dec entry must not divide household doses by the admin target ----
    s = one(s, '// NID Dec-26 is still filing: its campaign entry is derived from the day-by-day coverage',
            '// NID Dec-26 closed on 18-Dec-2026; its campaign entry is derived from the coverage',
            'chd-comment-1')
    s = one(s, '// feed (NDCOV) so each refresh of that feed lands here without copying the figures.',
            '// feed (NDCOV), so the concluded export lands here without re-copying the figures.',
            'chd-comment-2')
    s = one(s, 'a[0]=di;a[1]=r[3];a[2]=r[4];rows.push(a);});',
            'a[0]=di;a[1]=r[2];a[2]=r[4];rows.push(a);});', 'chd-basis')
    cov = DEC['vac'] / DEC['tgt'] * 100
    assert 93.0 < cov < 93.6, 'CHD derived coverage moved to %.2f%%' % cov

    # ---- cqDist: the admin fallback row carries the export own still-left-over split ----
    s = one(s, 'srf:a.ref,slo:0,n:1,adm:true,', 'srf:a.ref,slo:(a.slo||0),n:1,adm:true,', 'cqdist-slo')
    return s


if __name__ == '__main__':
    run('a-data', fn)
