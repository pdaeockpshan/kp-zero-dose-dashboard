# -*- coding: utf-8 -*-
"""Profile the 29-Dec WPV1 UC-wise line list (2018-2026) and diff it against the
embedded WPVH / WPVAN / WPV consts. Read-only: writes one JSON summary."""
import re, json, os, collections, openpyxl

SRC = r'C:\Users\HD\Downloads\WPV1 Cases linelist since 2018 to 2026.xlsx'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_refresh', 'out', 'wpvll_1229.json')

def grab(html, name):
    m = re.search(r'\nconst ' + re.escape(name) + r'\s*=\s*', html)
    i = m.end(); depth = 0
    for j in range(i, len(html)):
        c = html[j]
        if c in '[{':
            depth += 1
        elif c in ']}':
            depth -= 1
            if depth == 0:
                return json.loads(html[i:j + 1])
    raise SystemExit('unterminated ' + name)

def nz(s):
    return re.sub(r'[^A-Z0-9]+', '', str(s).upper().strip())

# file district label -> the register/admin label used by the dashboard
DMAP = {'WAZIRS': 'WAZIR-S Lower', 'WAZIRN': 'WAZIR-N', 'LAKKIMRWT': 'LAKKIMRWT',
        'TORGHAR': 'TORGHAR', 'DIKHAN': 'DIKHAN', 'TANK': 'TANK', 'Tank': 'TANK'}
# UC label -> register UC label, only where the district holds one candidate
UALI = {('LAKKIMRWT', 'MARMANDIAZEEM'): 'MARMANDI AZIM',
        ('MOHMAND', 'SANDOKHAIL'): 'SANDOKHEL',
        ('LAKKIMRWT', 'BAKHMALAHMEDZAI'): 'BAKHMAL AHMAD ZAI'}
ORD = re.compile(r'^\s*\d{1,2}\s*[.\-/]?\s*')

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8', errors='replace').read()
WPV, WPVH, WPVAN, UCREG = (grab(html, n) for n in ['WPV', 'WPVH', 'WPVAN', 'UCREG'])

wb = openpyxl.load_workbook(SRC, data_only=True)
rows = list(wb['WPV1 Cases linelist'].iter_rows(values_only=True))
hdr = [str(h).strip() for h in rows[0]]
raw = [dict(zip(hdr, r)) for r in rows[1:] if any(c not in (None, '') for c in r)]

byD = collections.defaultdict(dict)
for r in UCREG['r']:
    byD[nz(r[3])][nz(r[5])] = r[0]
DV = {}
for r in UCREG['r']:
    DV[r[0]] = r[2]

def dlab(s):
    return DMAP.get(str(s).strip(), DMAP.get(nz(s), nz(s)))

recs = []
for x in raw:
    dl = dlab(x['District'])
    uc = str(x['UC Name']).strip()
    key = nz(ORD.sub('', uc))
    key = nz(UALI.get((nz(dl), key), key)) if nz(dl) in ('LAKKIMRWT', 'MOHMAND') else key
    code = byD.get(nz(dl), {}).get(key)
    if code is None and nz(dl) == 'LAKKIMRWT':
        code = byD.get(nz(dl), {}).get(key)
    on = str(x['Date of onset'])[:10]
    def num(v):
        s = str(v).strip() if v is not None else ''
        if s in ('', 'N/A', 'None'):
            return None
        m = re.match(r'^(\d+)', s)
        return int(m.group(1)) if m else s
    recs.append({'e': str(x['Epid #']).strip(), 'y': str(int(x['Year'])), 'on': on,
                 'om': on[:7], 'd': dl, 'u': uc, 'c': code, 'ag': num(x['Age']),
                 'sx': {'M': 'M', 'F': 'F', 'MALE': 'M', 'FEMALE': 'F'}.get(nz(x['Gender']), str(x['Gender'])),
                 'epi': num(x['EPI']), 'sia': (7 if str(x['SIA']).strip() == '7+' else num(x['SIA'])),
                 'siap': str(x['SIA']).strip(), 'ipv': num(x['IPV']),
                 'dv': DV.get(code), 'tehsil': None})

reg_y = {str(y): sum(r['c'][k] for r in WPVAN['rows']) for k, y in enumerate(WPVAN['yrs'])}
h_y = collections.Counter(r['on'][:4] for r in WPVH)
f_y = collections.Counter(r['y'] for r in recs)
reg_rd = collections.defaultdict(dict)
for k, y in enumerate(WPVAN['yrs']):
    for r in WPVAN['rows']:
        reg_rd[str(y)][r['d']] = r['c'][k]

def per_d(y):
    return dict(collections.Counter(r['d'] for r in recs if r['y'] == y))

peryear = {}
for y in sorted(set(list(reg_y) + list(h_y) + list(f_y))):
    fd, rd = per_d(y), reg_rd.get(y, {})
    dd = sorted(set([k for k, v in fd.items() if v] + [k for k, v in rd.items() if v]), key=lambda s: (-max(fd.get(s, 0), rd.get(s, 0)), s))
    peryear[y] = {'file': f_y.get(y, 0), 'WPVH': h_y.get(y, 0), 'register': reg_y.get(y, 0),
                  'bydistrict': {k: [fd.get(k, 0), rd.get(k, 0)] for k in dd}}

hkeys = collections.Counter((nz(r['d']), nz(r['u']), r['on']) for r in WPVH)
fkeys = collections.Counter((nz(r['d']), nz(r['u']), r['om']) for r in recs)
only_h = sum(v for k, v in hkeys.items() if k not in fkeys)
only_f = sum(v for k, v in fkeys.items() if k not in hkeys)
shared = sum(min(hkeys[k], v) for k, v in fkeys.items() if k in hkeys)

v26 = {r['c']: r for r in WPV if r.get('c')}
agree = {'ag': 0, 'sx': 0, 'sia': 0, 'ipv': 0, 'tot': 0, 'diffs': []}
for r in recs:
    if r['y'] != '2026' or not r['c'] or r['c'] not in v26:
        continue
    w = v26[r['c']]; agree['tot'] += 1
    if w.get('ag') == r['ag']:
        agree['ag'] += 1
    else:
        agree['diffs'].append(['ag', r['c'], w.get('ag'), r['ag']])
    if w.get('sx') == r['sx']:
        agree['sx'] += 1
    else:
        agree['diffs'].append(['sx', r['c'], w.get('sx'), r['sx']])
    if r['sia'] is not None and w.get('sia') is not None:
        if w['sia'] == r['sia']:
            agree['sia'] += 1
        else:
            agree['diffs'].append(['sia', r['c'], w['sia'], r['sia']])

unmatched = [r['e'] for r in recs if not r['c']]
report = {
    'src': os.path.basename(SRC), 'rows': len(recs), 'cols': hdr,
    'years': sorted(f_y), 'peryear': peryear, 'join': {
        'withcode': sum(1 for r in recs if r['c']), 'without': len(unmatched),
        'ucnames': len(set(r['u'] for r in recs)), 'ucdistinct_code': len(set(r['c'] for r in recs if r['c'])),
        'districts': len(set(r['d'] for r in recs)), 'unmatched_epid': unmatched},
    'overlap': {'shared': shared, 'onlyWpvH': only_h, 'onlyFile': only_f, 'wpvh': len(WPVH)},
    'agree2026': agree,
    'profile': {
        'age': sorted(r['ag'] for r in recs if isinstance(r['ag'], int)),
        'sex': dict(collections.Counter(str(r['sx']) for r in recs)),
        'epi': dict(collections.Counter(str(r['epi']) for r in recs)),
        'sia': dict(collections.Counter(str(r['sia']) for r in recs)),
        'ipv': dict(collections.Counter(str(r['ipv']) for r in recs)),
        'blankEpi': sum(1 for r in recs if r['epi'] is None),
        'epi0': sum(1 for r in recs if r['epi'] == 0),
        'epi3p': sum(1 for r in recs if isinstance(r['epi'], int) and r['epi'] >= 3)},
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump({'report': report, 'recs': recs}, fh, ensure_ascii=False, indent=1)
print(json.dumps(report['peryear'], ensure_ascii=False, indent=1)[:1500])
print('JOIN', json.dumps(report['join'], ensure_ascii=False)[:600])
print('OVERLAP', report['overlap'])
print('AGREE2026', json.dumps(agree, ensure_ascii=False)[:500])
print('PROFILE', json.dumps(report['profile'], ensure_ascii=False)[:900])
print('wrote', OUT)
