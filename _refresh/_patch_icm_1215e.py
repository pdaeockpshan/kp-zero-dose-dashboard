# -*- coding: utf-8 -*-
"""Splice the 15-Dec-2026 evening ICM cluster + monitoring reads into the master.

Touches CQ (icm/meta), ICMDD and NOCD only. Coverage (CDLIVE/NDCOV) keeps the
15-Dec 08:00 IDIMS export grain, and TRIG was patched by _patch_trig_1215e.py.
"""
import collections
import copy
import datetime
import io
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path('C:/Users/HD/Documents/kp-zero-dose-dashboard/_refresh')
INDEX = HERE.parent / 'index.html'
CAMP = 'DEC-26-1'
DATE = '2026-12-15'
ASOF = '15-Dec-2026'
ICM_READ = '21:15'
MON_READ = '21:15\u201321:16'
CRLF = '\r\n'
DECODER = json.JSONDecoder()
ANCHORS = {'CQ': 'const CQ = ', 'ICMDD': 'const ICMDD = ', 'NOCD': 'const NOCD = '}
DROPPED = ('KHYBER', 'BARA', 'AKAKHEL MAIRA')
OLD_UCS, NEW_UCS = 1402, 1401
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


def const(text, name):
    anchor = ANCHORS[name]
    assert text.count(anchor) == 1, ('const anchor', name)
    start = text.index(anchor) + len(anchor)
    while text[start].isspace():
        start += 1
    value, end = DECODER.raw_decode(text, start)
    assert isinstance(value, dict) and text[end:].lstrip().startswith(';'), name
    return value, start, end


def pure_crlf(text):
    assert CRLF in text
    remainder = text.replace(CRLF, '')
    assert '\r' not in remainder and '\n' not in remainder, 'Not pure CRLF'


def unchanged_except(before, after, allowed):
    assert before.keys() == after.keys(), ('schema changed', before.keys(), after.keys())
    for key in before:
        if key not in allowed:
            assert before[key] == after[key], ('unintended change', key)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O: validation assertions are required')
    original_bytes = INDEX.read_bytes()
    original = original_bytes.decode('utf-8')
    original_stat = INDEX.stat()
    pure_crlf(original)
    before, spans = {}, {}
    for name in ANCHORS:
        before[name], a, b = const(original, name)
        spans[name] = (a, b)
    after = copy.deepcopy(before)
    inputs = {}

    def load(name):
        raw = (HERE / name).read_bytes()
        inputs[HERE / name] = raw
        value = json.loads(raw.decode('utf-8-sig'))
        if isinstance(value, str):
            value = json.loads(value)
        assert isinstance(value, dict), name
        assert value['stamp'].startswith('Last Update: Dec 15, 2026 '), name
        return value

    def table(name, header_rows, cell_width, total_width, body_count):
        value = load(name)
        rows = value['rows']
        assert value['nrows'] == len(rows) == body_count + header_rows + 1, (name, value['nrows'])
        assert value['widths'] == [len(row) for row in rows], name
        assert rows[-1][0] == 'Total', name
        body = rows[header_rows:-1]
        assert len(body) == body_count and all(len(r) == cell_width for r in body), name
        assert len(rows[-1]) == total_width, (name, len(rows[-1]))
        for row in body:
            assert row[0] == 'NID DEC 26' and row[1] == 'KP', (name, row[:2])
        return rows, body

    old_cq = before['CQ']
    canonical = {K(d): d for d in old_cq['icm'][CAMP]}
    assert len(canonical) == len(old_cq['icm'][CAMP]) == 37

    def district(value):
        assert K(value) in canonical, ('Unknown district', value)
        return canonical[K(value)]

    # ---- ICM household clusters, district wise (all days of work) ----
    drows, dbody = table('_icm_dist_1215e_full.json', 2, 32, 29, 37)
    assert drows[0][:6] == ['Campaign Name', 'Province', 'Division', 'District',
                            "Total UC's", "Reported UC's"]
    assert drows[1][:6] == ['Total Recall Children (0-59)', 'Total Recall Vaccinated (0-59)',
                            'Recall %', 'Total Missed', 'Team did not visit house',
                            'Team visited but missed child']
    dicm = {}
    for row in dbody:
        d = district(row[3])
        assert d not in dicm, ('Duplicate district', d)
        dicm[d] = {key: integer(row[i]) for key, i in DF.items()}
    assert set(dicm) == set(canonical.values())
    dtot = {key: sum(v[key] for v in dicm.values()) for key in DF}
    assert dtot == {key: integer(drows[-1][i - DSHIFT]) for key, i in DF.items()}, 'ICM district totals'
    for d, v in dicm.items():
        assert v['ruc'] <= v['tuc'] and v['rv'] <= v['rc'] and v['gv'] <= v['gr'], d
        assert v['fm'] <= v['seen'] and v['nvfm'] <= v['fm'] and v['door'] <= v['hh'], d
        assert v['mi'] == v['tdn'] + v['tm'] + v['na'] + v['rf'], ('Missed breakdown', d)
    assert dtot['tuc'] == NEW_UCS and dtot['cl'] == 12420 and dtot['rv'] <= dtot['rc']

    # ---- ICM household clusters, UC wise ----
    urows, ubody = table('_icm_uc_1215e.json', 2, 33, 27, NEW_UCS)
    assert urows[0][:7] == ['Campaign Name', 'Province', 'Division', 'District',
                            'Tehsil', 'UC', 'UC Code']
    assert urows[1] == drows[1], 'UC/district recall headers disagree'
    umap, uagg = {}, {d: collections.Counter() for d in dicm}
    for row in ubody:
        d = district(row[3])
        key = (d, str(row[4]).strip(), str(row[5]).strip())
        assert key not in umap, ('Duplicate UC', key)
        umap[key] = row
        uagg[d].update({field: integer(row[UF[field]], blank=True) for field in UF})
    utot = {field: sum(v[field] for v in uagg.values()) for field in UF}
    assert utot == {field: integer(urows[-1][i - USHIFT]) for field, i in UF.items()}, 'ICM UC totals'
    assert utot == {field: dtot[field] for field in UF}, 'ICM district/UC totals disagree'
    for d in dicm:
        assert dict(uagg[d]) == {field: dicm[d][field] for field in UF}, ('District/UC reconciliation', d)
    assert len(umap) == NEW_UCS

    # ---- ICMDD payload ----
    old_icm = before['ICMDD']
    assert old_icm['k'] == ICM_KEYS and len(FIELDS) == len(ICM_KEYS) - 4 and old_icm['v'] == CAMP
    old_uc_keys = [(r[1], r[2], r[3]) for r in old_icm['u']]
    assert len(old_uc_keys) == len(set(old_uc_keys)) == OLD_UCS
    assert set(old_uc_keys) - set(umap) == {DROPPED} and not set(umap) - set(old_uc_keys), \
        'UC register moved outside the expected drop'
    gone = [r for r in old_icm['u'] if (r[1], r[2], r[3]) == DROPPED]
    assert len(gone) == 1 and all(value == 0 for value in gone[0][4:]), \
        ('Dropped UC carried measures', gone)
    icm = after['ICMDD']
    icm['asof'] = DATE
    icm['src'] = (
        'EOC portal ICM HH cluster monitoring (IDIMS form 11), UC-wise table, '
        'one row per UC (1,401 UCs, 37 districts, %s clusters, all days of work), '
        'read 15-Dec-2026 %s PKT; Khyber/Bara UC AKAKHEL MAIRA is absent from this '
        'list and had no clusters in the previous read' % (format(dtot['cl'], ','), ICM_READ)
    )
    icm['u'] = []
    for old, key in zip(old_icm['u'], old_uc_keys):
        assert len(old) == 22
        if key == DROPPED:
            continue
        row = umap[key]
        assert [K(old[0]), K(old[1]), K(old[2]), K(old[3])] == \
               [K(row[2]), K(row[3]), K(row[4]), K(row[5])], ('UC identity moved', key)
        icm['u'].append(old[:4] + [0 if field == 'mon' else integer(row[UF[field]], blank=True)
                                   for field in FIELDS])
    assert len(icm['u']) == NEW_UCS and set((r[1], r[2], r[3]) for r in icm['u']) == set(umap)
    assert set(old_icm['tot']) == set(UF) | {'mon'}
    icm['tot'] = {key: 0 if key == 'mon' else utot[key] for key in old_icm['tot']}
    for i, field in enumerate(FIELDS, 4):
        assert sum(r[i] for r in icm['u']) == icm['tot'][field], ('ICMDD sum', field)

    # ---- supervisor monitoring ----
    svrows, svbody = table('_sv_1215e.json', 2, 15, 15, 37)
    assert svrows[0][:5] == ['Campaign name', 'Province name', 'District name',
                             '# Supervisors Monitored', '# of Cluster']
    assert svrows[0][5:9] == ['Supervisor Carrying Necessary Items for Missed Children and Team Support',
                              '% Checklist Completed', '% Supervisor supported teams',
                              '% Quality of the IPC Skills of the supervisor with the teams']
    assert svrows[1] == ['% Vaccine Carrier', '% OPV vials', '% Finger markers',
                         '% Cold Chain maintained', '% Microplan Updated',
                         '% Supervisor carrying Vitamin-A', '% Name and ID match']
    sv = {}
    for row in svbody:
        d = district(row[2])
        assert d not in sv
        # columns 5-14: 7 item shares, checklist, teams supported, IPC quality
        sv[d] = [round(float(v), 2) for v in row[5:15]]
        assert all(0 <= v <= 100 for v in sv[d]), (d, sv[d])
    assert set(sv) == set(dicm)
    supervisors = sum(integer(row[3]) for row in svbody)
    svclusters = sum(integer(row[4]) for row in svbody)
    assert supervisors == integer(svrows[-1][3]) == 5685, supervisors
    assert svclusters == integer(svrows[-1][4]) == 5685, svclusters

    def monitoring(name, header, count, expected):
        value = load(name)
        rows = value['rows']
        assert value['stamp'].startswith('Last Update: Dec 15, 2026 '), name
        assert rows[0][:4] == ['Campaign name', 'Province name', 'District name', header], (name, rows[0][:4])
        assert all(len(row) == len(rows[0]) for row in rows), (name, sorted({len(r) for r in rows}))
        body = rows[1:-1]
        assert len(body) == count, (name, len(body))
        assert rows[-1][0] == 'Total', name
        result = {}
        for row in body:
            assert row[0] == 'NID DEC 26' and row[1] == 'KP', (name, row[:2])
            d = district(row[2])
            assert d not in result, (name, d)
            result[d] = integer(row[3])
        total = sum(result.values())
        assert total == integer(rows[-1][3]) == expected, (name, total)
        return result, len(rows[0])

    team, team_width = monitoring('_team_1215e.json', '# Teams Monitored', 36, 3286)
    fixed, _ = monitoring('_fixed_1215e.json', '# Fixed Sites Monitored', 37, 4410)
    transit, _ = monitoring('_transit_1215e.json', '# Sites Visited', 35, 2461)
    assert team_width == 27
    assert set(dicm) - set(team) == {district('BANNU')}, sorted(set(dicm) - set(team))
    assert set(fixed) == set(dicm)
    assert set(transit) <= set(dicm) and district('CHITRALUPPER') in transit

    monitoring_source = (
        'EOC portal ICM monitoring tables, read 15-Dec-2026 %s PKT: '
        'teams monitored %s in %d districts, snapshot at %s '
        '(Bannu absent; daily/cumulative basis unconfirmed); fixed sites monitored %s in %d districts at 21:16; '
        'transit sites visited %s in %d districts at 21:16; supervisor %s supervisors / %s clusters '
        'in %d districts at %s. All timestamps are 15-Dec-2026 PKT; the pages own '
        'Last Update label (09:00) is a cached header, not a data-as-of stamp.'
        % (MON_READ, format(sum(team.values()), ','), len(team), ICM_READ,
           format(sum(fixed.values()), ','), len(fixed), format(sum(transit.values()), ','),
           len(transit), format(supervisors, ','), format(svclusters, ','), len(sv), ICM_READ)
    )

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
    assert {K(d) for d in cq['adm'][CAMP]} == set(canonical)
    meta = cq['meta'][CAMP]
    meta.update(day=3, start='2026-12-12', asof=ASOF, read=DATE, svUc=0, ucIcm=0, admHh=1)
    meta['src'].update({
        'icm': 'EOC portal, Intra Campaign Monitoring (Cluster) district table '
               '(1,401 UCs, 37 districts, %s clusters, all days of work), read 15-Dec-2026 %s PKT'
               % (format(dtot['cl'], ','), ICM_READ),
        'sv': 'EOC portal, Supervisor Monitoring district table '
              '(37 districts, %s supervisors, %s clusters), read 15-Dec-2026 %s PKT'
              % (format(supervisors, ','), format(svclusters, ','), ICM_READ),
        'nm': monitoring_source,
    })
    assert sum(v['cl'] for v in cq['icm'][CAMP].values()) == dtot['cl']
    assert all(len(v['sv']) == 10 for v in cq['icm'][CAMP].values())

    no = after['NOCD']
    no['asof'] = DATE
    nc = no['camps']['NID Dec 26']
    nc.update(tv=dict(sorted(team.items())), fx=dict(sorted(fixed.items())),
              tr=dict(sorted(transit.items())),
              sp={d: {'chk': sv[d][7], 'sup': sv[d][8]} for d in sorted(sv)},
              asof=ASOF, src=monitoring_source)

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
    unchanged_except(before['NOCD']['camps']['NID Dec 26'], nc, {'tv', 'fx', 'tr', 'sp', 'asof', 'src'})
    for key in ('admin', 'op'):
        assert old_cq['meta'][CAMP]['src'][key] == meta['src'][key], key

    edits = []

    def edit(a, b, value, label):
        assert 0 <= a < b <= len(original)
        edits.append((a, b, value, label))

    for name, value in after.items():
        edit(*spans[name], dump(value), name)
    prose = [
        (r'15-Dec-2026 12:00\u201312:35', r'15-Dec-2026 21:15\u201321:16', 4),
        ('IDIMS form 11 (1,402 UCs), 15-Dec-2026.',
         'IDIMS form 11 (1,401 UCs), 15-Dec-2026.', 1),
    ]
    for old, new, count in prose:
        assert original.count(old) == count, ('Prose count', old, original.count(old))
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
    for name, intended in after.items():
        actual, _, _ = const(candidate, name)
        assert actual == intended, ('Payload round-trip', name)
    for old, new, count in prose:
        assert old not in candidate and candidate.count(new) == original.count(new) + count

    def original_unchanged():
        stat = INDEX.stat()
        assert (stat.st_size, stat.st_mtime_ns) == (original_stat.st_size, original_stat.st_mtime_ns), \
            'index.html changed while building'
        assert INDEX.read_bytes() == original_bytes, 'index.html changed while building'

    for path, raw in inputs.items():
        assert path.read_bytes() == raw, ('Input changed while building', str(path))
    original_unchanged()
    backup = HERE / ('_bak_index_before_icm1215e_' +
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

    print('Updated:', INDEX)
    print('Backup:', backup)
    print('ICMDD: %d UC rows (dropped %s, all-zero), %s clusters, %s houses, recall %s/%s, missed %s' % (
        len(icm['u']), '/'.join(DROPPED), format(dtot['cl'], ','), format(dtot['hh'], ','),
        format(dtot['rc'], ','), format(dtot['rv'], ','), format(dtot['mi'], ',')))
    print('Supervisor: %s supervisors / %s clusters; team %s (%d districts, Bannu absent), '
          'fixed %s (%d), transit %s (%d)' % (
              format(supervisors, ','), format(svclusters, ','), format(sum(team.values()), ','),
              len(team), format(sum(fixed.values()), ','), len(fixed),
              format(sum(transit.values()), ','), len(transit)))
    print('Coverage (CDLIVE/NDCOV) and TRIG untouched; CQ.admin stays on the 15-Dec 08:00 day-3 export.')
    print('No publishing performed.')


if __name__ == '__main__':
    main()
