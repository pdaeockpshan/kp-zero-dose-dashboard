"""Extract the UC administrative register payload (const UCREG) from the EOC admin workbook.

Usage: python _refresh/extract_ucreg.py [--source PATH] [--out PATH] [--self-test]
Prints: SRC ucreg <path> then OK ucreg <chars> <summary>, or ERR ucreg <reason>

Source: `Admin Updated V4.xlsx` (tab `Master`). One row per UC in the EOC administrative
register - the universe the campaign, zero-dose, EPI, HRA and SBC sections are measured against.
The Dec-2026 vintage carries 1,439 UCs across 37 districts and 7 divisions.

Only the columns on `HEADER` are read, and four of them are read purely to prove the sheet has
not changed shape: `EV Sample Collection Site`, `ARCamp`, `Drainage  To Site` and `Composit Site`
hold site-name free text, so they are counted as dropped and never reach the payload.
`UC Code2` is kept only as a consistency check against `UC Code` (it disagrees for the three
Kolai-Palas UCs whose downstream registers carry the other code). Nothing person-level exists on
this tab and nothing person-level is taken.

Everything else becomes a flag, a category index or an integer, so the payload stays an aggregate
register rather than a copy of the workbook.

Values are never invented: an unlisted cell counts as `unmapped.<col>` and aborts intake so the
enum is extended deliberately; a blank numeric stays null (never 0); the source's own `#N/A` risk
value maps to the explicit `Not categorized` option instead of being dropped. Districts are
revalidated against the dashboard's own `const EPI` register (unknown district or a conflicting
division aborts intake).

Cross-section joins are NOT baked in - every other UC-grain payload is already embedded in the
same page, so the page computes them at runtime and follows each section's own refresh.
"""
import argparse
import datetime
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import srcutil

DS = 'ucreg'
SHEET = 'Master'
# exact expected tab headers (normalized with norm_hdr) - columns are located by name, so a
# moved column cannot silently re-map the payload, and a renamed one aborts intake
HEADER = [
    'UC Code', 'ID', 'Division', 'District', 'Tehsil', 'UC', 'UC Code2', 'COMNet Status',
    'CBV Status', 'Tier', 'EV Sample Collection Site', 'Region', 'SKP/Rest KP',
    'Risk Categorization', 'ARCamp', 'Camp Status', 'Boardering UC', 'Corridor',
    'Drainage  To Site', 'UC Target', 'Under 5 AR Population', 'Drainage Status',
    'Composit Site', 'HRMP ( Ser)', 'Hard To reach Serv',
]
# read for the shape audit only: place-name free text, never in the payload
TEXT_ONLY = ['EV Sample Collection Site', 'ARCamp', 'Drainage  To Site', 'Composit Site']
# payload row order, emitted as `k`
FIELDS = ['code', 'id', 'dv', 'd', 't', 'u', 'cm', 'cbv', 'tier', 'rg', 'skp', 'rk',
          'camp', 'bord', 'cor', 'dr', 'hrmp', 'htr', 'tg', 'u5']
ENUM_ORDER = ['cm', 'cbv', 'rg', 'skp', 'rk', 'camp', 'bord', 'cor', 'dr', 'hrmp', 'htr']
# normalized tab header -> payload key (`_` prefix = profiled then dropped)
COLS = {
    'UC CODE': 'code', 'ID': 'id', 'DIVISION': 'dv', 'DISTRICT': 'd', 'TEHSIL': 't',
    'UC': 'u', 'UC CODE2': 'code2', 'COMNET STATUS': 'cm', 'CBV STATUS': 'cbv', 'TIER': 'tier',
    'REGION': 'rg', 'SKP/REST KP': 'skp', 'RISK CATEGORIZATION': 'rk', 'CAMP STATUS': 'camp',
    'BOARDERING UC': 'bord', 'CORRIDOR': 'cor', 'UC TARGET': 'tg',
    'UNDER 5 AR POPULATION': 'u5', 'DRAINAGE STATUS': 'dr', 'HRMP ( SER)': 'hrmp',
    'HARD TO REACH SERV': 'htr', 'EV SAMPLE COLLECTION SITE': '_evsite', 'ARCAMP': '_arcamp',
    'DRAINAGE TO SITE': '_drsite', 'COMPOSIT SITE': '_compsite',
}
# canonical option lists; an unmatched cell never becomes a new option
ENUMS = {
    'cm': ['Non COMNet', 'COMNet'],
    'cbv': ['CBV', 'MT', 'SMT'],
    'rg': ['NORTH KP', 'SOUTH KP', 'CENTRAL KP'],
    'skp': ['SKP', 'Rest Of KP'],
    'rk': ['Outbreak Districts', 'Risk Reduction', 'Endemic Districts', 'Maintenance',
           'Not categorized'],
    'camp': ['Camp With In UC', 'Entire UC Is Camp'],
    'bord': ['AFG'],
    'cor': ['Northern Corridor', 'Central Corridor', 'Punjab', 'GB'],
    'dr': ['Non Drainage', 'Drainage UC'],
    'hrmp': ['Y', 'N'],
    'htr': ['Y', 'N'],
}
RISK_NA = '#N/A'
RISK_NA_INDEX = 4  # 'Not categorized'
# payload enum key -> tab column header (source spellings kept for readability)
SRC_COL = {'cm': 'COMNet Status', 'cbv': 'CBV Status', 'rg': 'Region', 'skp': 'SKP/Rest KP',
           'rk': 'Risk Categorization', 'camp': 'Camp Status', 'bord': 'Boardering UC',
           'cor': 'Corridor', 'dr': 'Drainage Status', 'hrmp': 'HRMP ( Ser)',
           'htr': 'Hard To reach Serv'}
LIMITS = {'id': (1, 999999), 'tier': (1, 4), 'tg': (1, 3000000), 'u5': (0, 300000)}
I = {k: FIELDS.index(k) for k in FIELDS}

NOTES = [
    'One row per UC in the EOC administrative register - the province UC universe, not a campaign scope list.',
    'Classification (COMNet, CBV, tier, region, SKP, risk band, camp, border, corridor, drainage, HRMP) is the registry value at its own as-of date; this dashboard does not derive or re-score it.',
    'Blank cells stay null and read as a dash, never as zero; an unlisted category aborts intake rather than defaulting.',
    'The register\u2019s own #N/A risk value is reported as Not categorized, not dropped, so the band total still equals the UC count.',
    'UC Target is this register\u2019s administrative under-5 figure; it is not reconciled with campaign targets and must not be added to campaign numbers.',
    'Site-name columns (EV sample collection site, AR camp, drainage site, composite site) are not ingested; only presence flags and categories are carried.',
    'Section joins (zero dose, routine EPI, campaign scope, HRA, SBC) are computed in the page from payloads already embedded here, so they move with each section instead of freezing a snapshot.',
    'Afghan-bordering UCs in this register are not interchangeable with the UC-criteria list; both are shown and the difference is reported.',
]


class UcregError(Exception):
    pass


def norm_hdr(v):
    return re.sub(r'\s+', ' ', str(v or '')).strip().upper()


def norm(v):
    return re.sub(r'\s+', ' ', str(v if v is not None else '')).strip()


def blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def code_str(v):
    t = norm(v)
    return t[:-2] if t.endswith('.0') else t


def as_int(v, key, counts):
    """Integer cell or null; every rejection is counted, never coerced to zero."""
    if blank(v):
        counts['missing.' + key] += 1
        return None
    if isinstance(v, bool):
        counts['invalid.' + key] += 1
        return None
    if isinstance(v, int):
        n = v
    elif isinstance(v, float):
        if not v.is_integer():
            counts['invalid.' + key] += 1
            return None
        n = int(v)
    else:
        t = norm(v).replace(',', '')
        if not re.fullmatch(r'\d+', t):
            counts['invalid.' + key] += 1
            return None
        n = int(t)
    lo, hi = LIMITS[key]
    if not lo <= n <= hi:
        counts['out_of_range.' + key] += 1
        return None
    return n


def enum(v, key, counts):
    """Option index, or null for blank; an unlisted value never extends the enum."""
    if blank(v):
        counts['blank.' + key] += 1
        return None
    t = norm(v)
    if key == 'rk' and t.upper() == RISK_NA:
        counts['risk_not_categorized'] += 1
        return RISK_NA_INDEX
    for i, o in enumerate(ENUMS[key]):
        if o.upper() == t.upper():
            return i
    counts['unmapped.' + key] += 1
    counts['unmapped_value.' + key + '|' + t] += 1
    return None


def geo_register():
    """district -> set(divisions) from the dashboard's own embedded EPI UC register."""
    path = os.path.join(srcutil.repo_root(), 'index.html')
    try:
        text = srcutil.read_text(path)
    except OSError:
        raise UcregError('index.html unreadable for the geography allowlist')
    m = re.search(r'\b(?:const|let|var)\s+EPI\s*=\s*', text)
    if not m:
        raise UcregError('const EPI not found in index.html')
    register = json.JSONDecoder().raw_decode(text[m.end():])[0]
    if not isinstance(register, list) or not register:
        raise UcregError('const EPI is not a non-empty register list')
    out = {}
    for item in register:
        d, dv = norm(item.get('d')).upper(), norm(item.get('dv')).upper()
        if d:
            out.setdefault(d, set()).add(dv)
    return out


def header_map(rows):
    for i, r in enumerate(rows[:5]):
        cells = [norm_hdr(c) for c in r]
        if 'UC CODE' in cells and 'DISTRICT' in cells and 'UC' in cells:
            want = [norm_hdr(h) for h in HEADER]
            missing = [x for x in want if x not in cells]
            extra = [x for x in cells if x and x not in want]
            if missing or extra:
                raise UcregError('tab %s header drifted (missing %s, unexpected %s) - re-profile '
                                 'before ingesting' % (SHEET, missing or 'none', extra or 'none'))
            dup = sorted({x for x in cells if x and cells.count(x) > 1})
            if dup:
                raise UcregError('tab %s has duplicate header names %s' % (SHEET, dup))
            return i, {cells.index(x): x for x in want}
    raise UcregError('header row (first cell "UC Code") not found in the first 5 rows')


def build(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    if SHEET not in wb.sheetnames:
        names = list(wb.sheetnames)
        wb.close()
        raise UcregError('sheet %r missing (workbook has %s)' % (SHEET, names))
    rows = [r for r in wb[SHEET].iter_rows(values_only=True)]
    wb.close()
    hi, ix = header_map(rows)
    at = {name: pos for pos, name in ix.items()}
    body = [r for r in rows[hi + 1:] if any(not blank(c) for c in r)]
    if not body:
        raise UcregError('no data rows below the header on tab %s' % SHEET)

    allow = geo_register()
    # seeded so the page can always read its own data-quality figures
    counts = Counter({'invalid.code': 0, 'code2_differs': 0, 'risk_not_categorized': 0,
                      'missing.id': 0, 'missing.tier': 0, 'missing.tg': 0, 'missing.u5': 0})

    def cell(r, name):
        pos = at.get(norm_hdr(name))
        return None if pos is None or len(r) <= pos else r[pos]

    seen, out = set(), []
    for r in body:
        code = code_str(cell(r, 'UC Code'))
        if not re.fullmatch(r'\d{8}', code or ''):
            counts['invalid.code'] += 1
            continue
        if code in seen:
            raise UcregError('duplicate UC code %s (%s / %s)'
                             % (code, norm(cell(r, 'District')), norm(cell(r, 'UC'))))
        seen.add(code)
        d, dv = norm(cell(r, 'District')).upper(), norm(cell(r, 'Division')).upper()
        if d not in allow:
            counts['unknown_district|' + d] += 1
            continue
        if dv not in allow[d]:
            counts['division_conflict|' + d] += 1
            continue
        if code_str(cell(r, 'UC Code2')) != code:
            counts['code2_differs'] += 1
            counts['code2_differs|' + code] += 1
        for h in TEXT_ONLY:
            if not blank(cell(r, h)):
                counts['text_column_dropped|' + norm_hdr(h)] += 1
        row = [None] * len(FIELDS)
        row[I['code']] = code
        row[I['id']] = as_int(cell(r, 'ID'), 'id', counts)
        row[I['dv']] = norm(cell(r, 'Division'))
        row[I['d']] = norm(cell(r, 'District'))
        row[I['t']] = norm(cell(r, 'Tehsil'))
        row[I['u']] = norm(cell(r, 'UC'))
        row[I['tier']] = as_int(cell(r, 'Tier'), 'tier', counts)
        row[I['tg']] = as_int(cell(r, 'UC Target'), 'tg', counts)
        row[I['u5']] = as_int(cell(r, 'Under 5 AR Population'), 'u5', counts)
        for key in ENUM_ORDER:
            row[I[key]] = enum(cell(r, SRC_COL[key]), key, counts)
        out.append(row)

    unk = sorted(x.split('|', 1)[1] for x in counts if x.startswith('unknown_district|'))
    if unk:
        raise UcregError('register districts absent from the dashboard EPI geography: %s' % unk)
    conf = sorted(x.split('|', 1)[1] for x in counts if x.startswith('division_conflict|'))
    if conf:
        raise UcregError('division assignment disagrees with the dashboard EPI geography: %s' % conf)
    drift = sorted({x.split('|', 1)[1] for x in counts if x.startswith('unmapped_value.')})
    if drift:
        raise UcregError('unlisted category values (%s) - extend ENUMS deliberately, never silently'
                         % ', '.join(drift[:6]))
    assert len(out) + counts['invalid.code'] == len(body), 'row accounting mismatch'
    for key in ['cm', 'rg', 'rk', 'dr']:
        n = sum(1 for x in out if x[I[key]] is None)
        if n:
            raise UcregError('required category %s is blank for %d UCs' % (key, n))

    payload = {'src': os.path.basename(path),
               'asof': datetime.datetime.fromtimestamp(os.stat(path).st_mtime).date().isoformat(),
               'sheet': SHEET, 'n': len(out), 'k': FIELDS, 'e': ENUMS, 'r': out,
               'notes': NOTES, 'audit': dict(sorted(counts.items()))}
    cnt = lambda key, *vals: sum(1 for x in out if (x[I[key]] in vals if vals else x[I[key]] is not None))
    summary = ('%d UCs, %d districts, %d divisions, %d tehsils, COMNet %d/%d, tiers %s, risk %s, '
               'border %d, corridor %d (N %d / C %d), drainage %d, camp %d, CBV %d, SKP %d, target %s'
               % (len(out), len(set(x[I['d']] for x in out)), len(set(x[I['dv']] for x in out)),
                  len(set(x[I['t']] for x in out)), cnt('cm', 1), cnt('cm', 0),
                  '/'.join(str(cnt('tier', t)) for t in (1, 2, 3, 4)),
                  '/'.join(str(cnt('rk', i)) for i in range(5)),
                  cnt('bord'), cnt('cor', 0, 1), cnt('cor', 0), cnt('cor', 1),
                  cnt('dr', 1), cnt('camp'), cnt('cbv'), cnt('skp', 0),
                  'n/a' if not cnt('tg') else format(sum(x[I['tg']] or 0 for x in out), ',')))
    return payload, summary


def validate(payload):
    if set(payload) != {'src', 'asof', 'sheet', 'n', 'k', 'e', 'r', 'notes', 'audit'}:
        raise UcregError('payload keys drifted')
    if payload['sheet'] != SHEET or payload['notes'] != NOTES or payload['k'] != FIELDS:
        raise UcregError('payload shape drifted')
    if payload['e'] != ENUMS:
        raise UcregError('payload enums drifted')
    if payload['n'] != len(payload['r']) or not payload['r']:
        raise UcregError('row count disagrees with the rows')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', payload['asof']):
        raise UcregError('as-of date is not an ISO date')
    if any(k not in payload['audit'] for k in ('invalid.code', 'code2_differs')):
        raise UcregError('audit block is missing its intake counters')
    codes = set()
    for row in payload['r']:
        if len(row) != len(FIELDS):
            raise UcregError('row width != len(FIELDS)')
        code = row[I['code']]
        if not isinstance(code, str) or not re.fullmatch(r'\d{8}', code) or code in codes:
            raise UcregError('bad or duplicate UC code %r' % (code,))
        codes.add(code)
        for key in ('dv', 'd', 't', 'u'):
            v = row[I[key]]
            if not isinstance(v, str) or not v.strip() or ',' in v:
                raise UcregError('bad geography text for %s on %s' % (key, code))
        for key in ENUM_ORDER:
            v = row[I[key]]
            if v is not None and (type(v) is not int or not 0 <= v < len(ENUMS[key])):
                raise UcregError('category index %r out of range for %s on %s' % (v, key, code))
        for key in ('id', 'tier', 'tg', 'u5'):
            v = row[I[key]]
            if v is not None and type(v) is not int:
                raise UcregError('%s must be an integer or null on %s' % (key, code))
        if not isinstance(payload['audit'], dict):
            raise UcregError('audit block is not a mapping')


def self_test():
    c = Counter()
    assert norm_hdr('  Drainage   To Site ') == 'DRAINAGE TO SITE'
    assert norm_hdr('Camp Status ') == 'CAMP STATUS'
    assert norm_hdr('HRMP ( Ser)') == 'HRMP ( SER)'
    assert code_str(31001001) == '31001001' and code_str(31001001.0) == '31001001'
    assert as_int('', 'tg', c) is None and as_int(None, 'tg', c) is None
    assert c['missing.tg'] == 2
    assert as_int(0, 'tg', c) is None and c['out_of_range.tg'] == 1
    assert as_int(0, 'u5', c) == 0
    assert as_int('16,030', 'tg', c) == 16030 and as_int(15258, 'u5', c) == 15258
    assert as_int(True, 'id', c) is None and as_int(-5, 'id', c) is None
    assert as_int(12.5, 'u5', c) is None and as_int('7/12', 'tier', c) is None
    assert enum('non COMNET', 'cm', c) == 0 and enum('COMNet', 'cm', c) == 1
    assert enum(None, 'cbv', c) is None and enum('  ', 'cbv', c) is None
    assert enum('#N/A', 'rk', c) == RISK_NA_INDEX and c['risk_not_categorized'] == 1
    assert enum('entire uc is camp ', 'camp', c) == 1
    assert enum('Made-up Category', 'cor', c) is None and c['unmapped.cor'] == 1
    assert 'unmapped_value.cor|Made-up Category' in c
    assert len(COLS) == len(HEADER) == 25 and len(set(COLS.values())) == 25
    assert set(COLS.values()) - {'code2'} - {'_evsite', '_arcamp', '_drsite', '_compsite'} == set(FIELDS)
    assert len(set(FIELDS)) == len(FIELDS) == 20 == len(I)
    for key in ENUMS:  # option lists stay index-stable for the page
        assert len(ENUMS[key]) == len(set(x.upper() for x in ENUMS[key]))
        assert key in FIELDS
    assert [x for x in ENUM_ORDER] == [k for k in FIELDS if k in ENUMS]
    assert norm(RISK_NA).upper() == RISK_NA and ENUMS['rk'][RISK_NA_INDEX] == 'Not categorized'

    good = ('UC Code', 'ID', 'Division', 'District', 'Tehsil', 'UC', 'UC Code2', 'COMNet Status',
            'CBV Status', 'Tier', 'EV Sample Collection Site', 'Region', 'SKP/Rest KP',
            'Risk Categorization', 'ARCamp', 'Camp Status ', 'Boardering UC', 'Corridor',
            'Drainage  To Site', 'UC Target', 'Under 5 AR Population ', 'Drainage Status',
            'Composit Site', 'HRMP ( Ser)', 'Hard To reach Serv')
    pos, ix = header_map([good])
    assert pos == 0 and len(ix) == 25 and ix[0] == 'UC CODE' and ix[5] == 'UC'
    assert sorted(ix.values()) == sorted(norm_hdr(h) for h in HEADER)
    try:
        header_map([('UC Code', 'ID', 'Division', 'District', 'Tehsil', 'UC', 'UC Code2',
                     'COMNet Status', 'CBV Status', 'Tier', 'EV Sample Collection Site', 'Region',
                     'SKP/Rest KP', 'Risk Categorization', 'ARCamp', 'Camp Status ', 'Child CNIC',
                     'Corridor', 'Drainage  To Site', 'UC Target', 'Under 5 AR Population ',
                     'Drainage Status', 'Composit Site', 'HRMP ( Ser)', 'Hard To reach Serv')])
        raise AssertionError('new column accepted silently')
    except UcregError:
        pass
    try:
        header_map([('x',) * 25])
        raise AssertionError('loose header accepted')
    except UcregError:
        pass

    row = ['31001001', 4634, 'HAZARA', 'ABOTABAD', 'ABBOTTABAD', 'ABBOTTABAD CANTT WAR',
           0, None, 4, 0, None, 0, None, None, None, 1, None, None, 16030, None]
    assert len(row) == len(FIELDS)
    payload = {'src': 'Admin Updated V4.xlsx', 'asof': '2026-12-14', 'sheet': SHEET, 'n': 1,
               'k': FIELDS, 'e': ENUMS, 'r': [row], 'notes': NOTES,
               'audit': {'invalid.code': 0, 'code2_differs': 0}}
    validate(payload)
    js = srcutil.dumps(payload)
    assert json.loads(js.replace('<\\/', '</'))['n'] == 1
    for label, bad in [
        ('short code', dict(payload, r=[['3100100'] + row[1:]])),
        ('duplicate code', dict(payload, n=2, r=[row, list(row)])),
        ('bad index', dict(payload, r=[row[:I['rk']] + [9] + row[I['rk'] + 1:]])),
        ('zero instead of null', dict(payload, r=[row[:I['u5']] + [0.0] + row[I['u5'] + 1:]])),
        ('missing enum block', {k: v for k, v in payload.items() if k != 'e'}),
    ]:
        try:
            validate(bad)
            raise AssertionError('validate accepted %s' % label)
        except UcregError:
            pass
    print('OK ucreg self-test: header guard, enum indexes, blank-vs-zero, code rules, '
          'row validate, payload round-trip')


def main():
    ap = argparse.ArgumentParser(description='Build the UCREG payload from the EOC admin register')
    ap.add_argument('--source', help='workbook path (default: newest source match)')
    ap.add_argument('--out', help='output json (default: _refresh/out/ucreg.json)')
    ap.add_argument('--self-test', action='store_true',
                    help='offline checks only; reads no workbook and writes nothing')
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    cfg = srcutil.load_sources()
    entry = cfg['auto'].get(DS)
    if not entry:
        raise UcregError('%r is not registered in sources.json' % DS)
    rec = srcutil.stat_rec(a.source) if a.source else srcutil.newest(entry)
    if not rec or not os.path.exists(rec['path']):
        raise UcregError('no admin register workbook found under %s' % entry['roots'])
    payload, summary = build(rec['path'])
    validate(payload)
    js = srcutil.dumps(payload)
    dest = a.out or os.path.join(srcutil.OUT, 'ucreg.json')
    srcutil.write_text(dest, js)
    print('SRC ucreg %s' % rec['path'])
    print('OK ucreg %d %s' % (len(js), summary))


if __name__ == '__main__':
    try:
        main()
    except UcregError as exc:
        raise SystemExit('ERR ucreg %s' % exc) from None
