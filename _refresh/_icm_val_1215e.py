# -*- coding: utf-8 -*-
"""Validate the 15-Dec-2026 evening ICM reads before rebuilding CQ.icm / ICMDD / NOCD.

Captures (all NID DEC 26, KP, dayofwork All, from the owner's signed-in tab):
  _icm_dist_1215e_full.json  dataview 3, district wise, 37 rows + 29-cell total
  _icm_uc_1215e.json         dataview 5, UC wise, 1,401 rows + 27-cell total
  _sv_1215e.json             /icm/supervisormonitoring
  _team_1215e.json           /icm/team
  _fixed_1215e.json          /icm/fixedsite
  _transit_1215e.json        /icm/transitsite

Leaf-column maps are the ones derived from the header colspans on the live page;
the Total row is narrower than a body row, hence the per-table SHIFT.
"""
import collections
import io
import json
import os
import sys
from decimal import Decimal

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _epicache  # noqa: E402

CAMP = 'DEC-26-1'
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


def load(name):
    value = json.loads(io.open(os.path.join(HERE, name), encoding='utf-8-sig').read())
    if isinstance(value, str):
        value = json.loads(value)
    return value


def table(name, header_rows, cell_width, total_width, body_count):
    d = load(name)
    rows = d['rows']
    assert d['nrows'] == len(rows) == body_count + header_rows + 1, (name, d['nrows'], len(rows))
    assert rows[-1][0] == 'Total', name
    widths = d['widths']
    assert widths[:header_rows] and all(rows[i] for i in range(header_rows))
    body = rows[header_rows:-1]
    assert len(body) == body_count
    assert all(len(r) == cell_width for r in body), (name, sorted({len(r) for r in body}))
    assert len(rows[-1]) == total_width, (name, len(rows[-1]))
    for r in body:
        assert r[0] == 'NID DEC 26' and r[1] == 'KP', (name, r[:2])
    return d, rows, body


def main():
    old = _epicache.embedded_const(REPO, 'CQ')
    old_icmdd = _epicache.embedded_const(REPO, 'ICMDD')
    old_nocd = _epicache.embedded_const(REPO, 'NOCD')
    canonical = {K(x): x for x in old['icm'][CAMP]}
    assert len(canonical) == len(old['icm'][CAMP]) == 37

    def district(value):
        assert K(value) in canonical, ('Unknown district', value)
        return canonical[K(value)]

    # ---- district-wise ICM ----
    dd, drows, dbody = table('_icm_dist_1215e_full.json', 2, 32, 29, 37)
    assert drows[0][:6] == ['Campaign Name', 'Province', 'Division', 'District',
                            "Total UC's", "Reported UC's"]
    assert drows[0][6:8] == ['# of Cluster', '# of Houses Checked']
    dicm, dorder = {}, []
    for row in dbody:
        d = district(row[3])
        assert d not in dicm, ('Duplicate district', d)
        dicm[d] = {k: integer(row[i]) for k, i in DF.items()}
        dorder.append(d)
    assert len(dicm) == 37 and set(dicm) == set(canonical.values())
    dtot = {k: sum(v[k] for v in dicm.values()) for k in DF}
    assert dtot == {k: integer(drows[-1][i - DSHIFT]) for k, i in DF.items()}, 'ICM district totals'
    for d, v in dicm.items():
        assert v['ruc'] <= v['tuc'], ('Reported UCs over total', d)
        assert v['rv'] <= v['rc'] and v['gv'] <= v['gr'], ('Recall/guest over-count', d)
        assert v['fm'] <= v['seen'], ('Finger marks over seen', d)
        assert v['mi'] == v['tdn'] + v['tm'] + v['na'] + v['rf'], ('Missed breakdown', d)
        assert v['door'] <= v['hh'], ('Door marking over houses', d)
        assert v['nvfm'] <= v['fm'], ('Unvaccinated finger-marked over marks', d)

    # ---- UC-wise ICM ----
    ud, urows, ubody = table('_icm_uc_1215e.json', 2, 33, 27, dtot['tuc'])
    assert urows[0][:7] == ['Campaign Name', 'Province', 'Division', 'District',
                            'Tehsil', 'UC', 'UC Code']
    assert urows[1] == drows[1], 'UC/district recall headers disagree'
    umap, uagg = {}, {d: collections.Counter() for d in dicm}
    for row in ubody:
        d = district(row[3])
        key = (d, str(row[4]).strip(), str(row[5]).strip())
        assert key not in umap, ('Duplicate UC', key)
        umap[key] = row
        uagg[d].update({k: integer(row[i], blank=True) for k, i in UF.items()})
    utot = {k: sum(v[k] for v in uagg.values()) for k in UF}
    assert utot == {k: integer(urows[-1][i - USHIFT]) for k, i in UF.items()}, 'ICM UC totals'
    assert utot == {k: dtot[k] for k in UF}, 'ICM district/UC totals disagree'
    for d in dicm:
        assert dict(uagg[d]) == {k: dicm[d][k] for k in UF}, ('District/UC reconciliation', d)
    assert len(umap) == dtot['tuc'] == 1401, (len(umap), dtot['tuc'])

    # ---- UC identity change vs the embedded register ----
    old_uc = {(x[1], x[2], x[3]) for x in old_icmdd['u']}
    new_uc = set(umap)
    gone = sorted(old_uc - new_uc)
    added = sorted(new_uc - old_uc)
    print('UC rows embedded %d, evening %d' % (len(old_uc), len(new_uc)))
    print('UCs dropped:', gone)
    print('UCs added:  ', added)

    # ---- monitoring tables ----
    svd, svrows, svbody = table('_sv_1215e.json', 2, 15, 15, 37)
    assert svrows[0][:5] == ['Campaign name', 'Province name', 'District name',
                             '# Supervisors Monitored', '# of Cluster']
    assert svrows[1] == ['% Vaccine Carrier', '% OPV vials', '% Finger markers',
                         '% Cold Chain maintained', '% Microplan Updated',
                         '% Supervisor carrying Vitamin-A', '% Name and ID match']
    sv = {}
    for row in svbody:
        d = district(row[2])
        assert d not in sv
        sv[d] = [round(float(v), 2) for v in row[5:15]]
        assert all(0 <= v <= 100 for v in sv[d]), (d, sv[d])
    assert set(sv) == set(dicm)
    supervisors = sum(integer(r[3]) for r in svbody)
    svclusters = sum(integer(r[4]) for r in svbody)
    assert supervisors == integer(svrows[-1][3]) == svclusters == integer(svrows[-1][4]), 'SV total'

    def mon(name, header, count, cell_width):
        d = load(name)
        rws = d['rows']
        assert rws[0][:4] == ['Campaign name', 'Province name', 'District name', header], rws[0][:4]
        assert all(len(r) == cell_width for r in rws), name
        body = rws[1:-1]
        assert len(body) == count and rws[-1][0] == 'Total', name
        result = {}
        for row in body:
            assert row[0] == 'NID DEC 26' and row[1] == 'KP', (name, row[:2])
            result[district(row[2])] = integer(row[3])
        assert sum(result.values()) == integer(rws[-1][3]), (name, sum(result.values()), rws[-1][3])
        return d, result

    teamd, team = mon('_team_1215e.json', '# Teams Monitored', 36, 27)
    fixedd, fixed = mon('_fixed_1215e.json', '# Fixed Sites Monitored', 37, 20)
    transitd, transit = mon('_transit_1215e.json', '# Sites Visited', 35, 25)
    assert set(fixed) == set(dicm)
    assert set(dicm) - set(team) == {district('BANNU')}, sorted(set(dicm) - set(team))
    print('teams %d in %d districts | fixed %d in %d | transit %d in %d | supervisors %s / clusters %s in %d'
          % (sum(team.values()), len(team), sum(fixed.values()), len(fixed),
             sum(transit.values()), len(transit), supervisors, svclusters, len(sv)))

    # ---- what the embedded payloads carry today ----
    nc = old_nocd['camps']['NID Dec 26']
    for key, fresh in (('tv', team), ('fx', fixed), ('tr', transit)):
        before, after = nc[key], {d: v for d, v in fresh.items()}
        moved = {d: (before.get(d), after[d]) for d in after if before.get(d) != after[d]}
        print('NOCD.%s districts %d->%d, moved %d, sum %s->%s'
              % (key, len(before), len(after), len(moved), sum(before.values()), sum(after.values())))
        if moved:
            print('   ', moved)
    emb_icm = old['icm'][CAMP]
    print('CQ.icm embedded total clusters %d, evening %d'
          % (sum(v['cl'] for v in emb_icm.values()), dtot['cl']))
    for key in ('cl', 'hh', 'rc', 'rv', 'mi', 'na', 'pca', 'ma', 'unv', 'tuc', 'ruc'):
        print('   %-4s embedded %9s  evening %9s' % (key, format(sum(v[key] for v in emb_icm.values()), ','),
                                                     format(dtot[key], ',')))
    for key in ('epi', 'tdn', 'tm', 'rf', 'gr', 'gv', 'seen', 'fm', 'nvfm', 'door', 'nr', 'dw'):
        print('   %-4s ICMDD    %9s  evening %9s' % (key, format(old_icmdd['tot'][key], ','),
                                                     format(dtot[key], ',')))
    print('ICMDD src:', old_icmdd['src'][:120])
    print('CQ.meta src icm:', old['meta'][CAMP]['src']['icm'][:140])
    print('OK _icm_val_1215e')


if __name__ == '__main__':
    main()
