# -*- coding: utf-8 -*-
# NID DEC-26, 14-Dec-2026 evening read (day 3):
#   coverage 21:03 PKT, ICM HH clusters (district + UC-wise) 21:12,
#   supervisor 21:25, team / fixed / transit 21:00, triggers 21:30,
#   special approved transit teams sheet 21:35 (day 3),
#   ZD Tracker dashboard (zd.eoc.gov.pk) SNID Nov 2026 view 21:40.
# Every table reconciles against its portal Total row before anything is written.
# Payloads are replaced whole so stale keys drop.
import ast, collections, csv, io, json, os, re, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, '..', 'index.html')
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR found'
assert s.count('\r\n') == s.count('\n')
s = s.replace('\r\n', '\n')
BS = chr(92)


def K(n):
    return str(n).upper().replace(' ', '')


def grab(prefix):
    i = s.index(prefix)
    j = s.index('{', i)
    d = 0
    k = j
    q = None
    esc = False
    while k < len(s):
        c = s[k]
        if q:
            if esc:
                esc = False
            elif c == BS:
                esc = True
            elif c == q:
                q = None
        else:
            if c in '"' + chr(39):
                q = c
            elif c == '{':
                d += 1
            elif c == '}':
                d -= 1
                if d == 0:
                    return j, k + 1
        k += 1
    raise Exception('no close ' + prefix)


def load_const(prefix):
    a, b = grab(prefix)
    return json.loads(s[a:b]), a, b


def cap(name):
    d = json.loads(io.open(os.path.join(HERE, name), encoding='utf-8').read())
    if isinstance(d, str):
        d = json.loads(d)
    return d


def num(x):
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return x
    x = str(x).strip().replace(',', '')
    if x == '':
        return None
    f = float(x)
    return int(f) if f == int(f) else f


def iv(x):
    return int(num(x) or 0)


ND, na, nb = load_const('const NDCOV = ')
CD, ca, cb = load_const('const CDLIVE=')
CQ, qa, qb = load_const('const CQ = ')
NO, oa, ob = load_const('const NOCD = ')
IOLD, ia, ib = load_const('const ICMDD = ')
TOLD, ta, tb = load_const('const TRIG = ')
ZD0, za, zb = load_const('const ZDLIVE = ')

CQK = list(CQ['icm']['DEC-26-1'].keys())
CAN = {K(x): x for x in CQK}
assert len(CAN) == 37 and len(CQK) == 37, (len(CAN), len(CQK))

# ---------- 1. coverage grid (21:03) ----------
COV = cap('_cov_now.json')
G = {}
for r in COV:
    g = dict(r)
    G[K(g['d'])] = g
assert len(G) == 37 and set(G) == set(CAN), set(G) ^ set(CAN)
filed = len([1 for x in G if (G[x]['vh'] or 0) > 0])
assert filed == 37, filed
for k in ('tg', 'hp', 'hv', 'vh', 'tgo', 'vo', 'na', 'ref', 'rm', 'sna', 'srf', 'sm', 'left', 'zd'):
    sm = sum((G[x][k] or 0) for x in G)
    tv = {'tg': 6320355, 'hp': 4713535, 'hv': 4735441, 'vh': 6852550, 'tgo': 7246620,
          'vo': 7664333, 'na': 777953, 'ref': 39672, 'rm': 817625, 'sna': 410664,
          'srf': 27685, 'sm': 677388, 'left': 239039, 'zd': 43169}[k]
    assert sm == tv, (k, sm, tv)
print('coverage OK: 37 districts, %d filed, vh %d, zd %d' % (filed, sum(G[x]['vh'] for x in G), sum(G[x]['zd'] for x in G)))

newCD = {'src': CD['src'], 'read': '2026-12-14 21:03 PKT', 'asof': '2026-12-14', 'day': 3,
         'k': CD['k'], 'r': []}
for old in CD['r']:
    g = G[K(old[0])]
    newCD['r'].append([old[0], g['dv'], g['tg'], g['hp'], g['hv'], g['vh'], g['tgo'], g['vo'],
                       g['na'], g['ref'], g['rm'], g['sna'], g['srf'], g['sm'], g['left'], g['zd']])
assert len(newCD['r']) == 37

newND = dict(ND)
newND['read'] = '2026-12-14 21:03 PKT'
newND['asof'] = '2026-12-14'
newND['day'] = 3
newND['sub'] = 'Day 3 \u2014 %d of 37 districts filed' % filed
oldUC = {r[0]: r[9] for r in ND['d']}
newND['d'] = []
for r in ND['d']:
    g = G[K(r[0])]
    newND['d'].append([r[0], g['dv'], g['tg'], g['tgo'], g['vh'], g['hp'], g['hv'], None, None, oldUC[r[0]]])
sums = [sum((r[i] or 0) for r in newND['d']) for i in (2, 3, 4, 5, 6)]
newND['tot'] = ['-', '-', sums[0], sums[1], sums[2], sums[3], sums[4], None, None, ND['tot'][9]]
assert sums == [6320355, 7246620, 6852550, 4713535, 4735441], sums
print('NDCOV/CDLIVE rebuilt; tot vh %d, tgo %d' % (sums[2], sums[1]))

# ---------- 2. ICM HH cluster district table + UC-wise payload (21:12) ----------
D = cap('_icm_now.json')
drows = D['rows'][2:-1]
dtot = D['rows'][-1]
assert len(drows) == 37 and set(len(r) for r in drows) == {32}
assert set(K(r[3]) for r in drows) == set(CAN)
DF = {'tuc': 4, 'ruc': 5, 'cl': 6, 'hh': 7, 'door': 8, 'nr': 9, 'dw': 10, 'rc': 11, 'rv': 12,
      'mi': 14, 'tdn': 15, 'tm': 16, 'na': 17, 'rf': 18, 'gr': 19, 'gv': 20, 'seen': 22,
      'fm': 23, 'nvfm': 25, 'unv': 29, 'pca': 30, 'ma': 31}
DICM = {}
for r in drows:
    DICM[CAN[K(r[3])]] = {k: int(num(r[i])) for k, i in DF.items()}
DTOT = {k: int(num(dtot[i - 3])) for k, i in DF.items()}
assert DTOT == {'tuc': 1402, 'ruc': 1149, 'cl': 10013, 'hh': 70091, 'door': 66760, 'nr': 3359,
                'dw': 1073, 'rc': 158217, 'rv': 142916, 'mi': 15307, 'tdn': 523, 'tm': 1493,
                'na': 12479, 'rf': 812, 'gr': 8417, 'gv': 7725, 'seen': 130500, 'fm': 127442,
                'nvfm': 66, 'unv': 82, 'pca': 475, 'ma': 124}, DTOT
for k in DF:
    sm = sum(v[k] for v in DICM.values())
    assert sm == DTOT[k], ('district', k, sm, DTOT[k])
print('ICM district table OK: cl %d, rc %d, seen %d' % (DTOT['cl'], DTOT['rc'], DTOT['seen']))

U = cap('_icm_uc_now.json')
urows = U['rows'][2:-1]
utot = U['rows'][-1]
assert len(urows) == 1402 and set(len(r) for r in urows) == {33}
oldkeys = [r[1] + '|' + r[2] + '|' + r[3] for r in IOLD['u']]
assert len(oldkeys) == 1402 and len(set(oldkeys)) == 1402
UMAP = {}
for r in urows:
    d = CAN[K(r[3])]
    key = d + '|' + str(r[4]).strip() + '|' + str(r[5]).strip()
    assert key not in UMAP, 'dup UC ' + key
    UMAP[key] = r
assert set(oldkeys) == set(UMAP), (len(set(oldkeys) - set(UMAP)), len(set(UMAP) - set(oldkeys)))
UTOT = {'cl': 1, 'hh': 2, 'door': 3, 'nr': 4, 'dw': 5, 'rc': 6, 'rv': 7, 'mi': 9, 'tdn': 10,
        'tm': 11, 'na': 12, 'rf': 13, 'gr': 14, 'gv': 15, 'seen': 17, 'fm': 18, 'nvfm': 20,
        'epi': 21, 'unv': 24, 'pca': 25, 'ma': 26}
UCOL = {'cl': 7, 'hh': 8, 'door': 9, 'nr': 10, 'dw': 11, 'rc': 12, 'rv': 13, 'mi': 15, 'tdn': 16,
        'tm': 17, 'na': 18, 'rf': 19, 'gr': 20, 'gv': 21, 'seen': 23, 'fm': 24, 'nvfm': 26,
        'epi': 27, 'unv': 30, 'pca': 31, 'ma': 32}
for k, j in UTOT.items():
    sm = sum(iv(r[UCOL[k]]) for r in urows)
    tv = iv(utot[j])
    assert sm == tv, ('uc total', k, sm, tv)
    if k == 'epi':
        assert tv == 1489, tv
    else:
        assert tv == DTOT[k], ('district vs uc total', k, tv, DTOT[k])
for d in DICM:
    for k in ('cl', 'hh', 'rc', 'rv', 'mi', 'na', 'rf', 'gr', 'gv', 'seen', 'fm', 'nvfm', 'tdn', 'tm', 'pca', 'ma'):
        s2 = sum(iv(UMAP[key][UCOL[k]]) for key in UMAP if CAN[K(UMAP[key][3])] == d)
        assert s2 == DICM[d][k], ('dist vs uc', d, k, s2, DICM[d][k])
print('UC-wise table OK: 1402 rows, 0 missing/extra, all totals reconcile (epi 1489)')

# ---------- 3. supervisor (21:25) ----------
S = cap('_sv_now.json')
svrows = S['rows'][2:-1]
svtot = S['rows'][-1]
assert len(svrows) == 37 and set(len(r) for r in svrows) == {15}
assert set(K(r[2]) for r in svrows) == set(CAN)
SV = {}
for r in svrows:
    vals = [round(float(r[i]), 2) for i in range(5, 15)]
    assert all(0 <= v <= 100 for v in vals), r
    SV[CAN[K(r[2])]] = vals
assert sum(int(str(r[3]).replace(',', '')) for r in svrows) == int(str(svtot[3]).replace(',', '')) == 4431
assert sum(int(str(r[4]).replace(',', '')) for r in svrows) == int(str(svtot[4]).replace(',', '')) == 4431
print('SV OK: 37 districts, supervisors %s, clusters %s' % (svtot[3], svtot[4]))

# ---------- 4. team / fixed / transit (21:00) ----------
def mon(name, expect):
    X = cap(name)
    body = X['rows'][1:-1]
    tt = X['rows'][-1]
    assert len(body) == expect, (name, len(body), expect)
    out = {}
    for r in body:
        d = CAN[K(r[2])]
        assert d not in out, (name, d)
        out[d] = int(num(r[3]))
    assert sum(out.values()) == int(num(tt[3])), (name, sum(out.values()), tt[3])
    return out, X['stamp']


TEAM, tst = mon('_team_now.json', 37)
FIX, fst = mon('_fixed_now.json', 37)
TRN, tstt = mon('_transit_now.json', 34)
assert sum(TEAM.values()) == 40781 and sum(FIX.values()) == 3615 and sum(TRN.values()) == 1963, (
    sum(TEAM.values()), sum(FIX.values()), sum(TRN.values()))
print('monitoring OK: team %d (%s), fixed %d (%s), transit %d (%s)' % (
    sum(TEAM.values()), tst, sum(FIX.values()), fst, sum(TRN.values()), tstt))

# ---------- 5. CQ rebuild ----------
oldI = CQ['icm']['DEC-26-1']
CQ = dict(CQ)
CQ['asof'] = '2026-12-14'
CQ['icm'] = dict(CQ['icm'])
CQ['adm'] = dict(CQ['adm'])
CQ['meta'] = dict(CQ['meta'])
newI = {}
for d in oldI:
    src = DICM[d]
    o = {}
    for k in oldI[d].keys():
        if k == 'op':
            o[k] = round((src['tdn'] + src['tm']) / src['mi'] * 100, 2) if src['mi'] else 0.0
        elif k == 'sv':
            o[k] = SV[d]
        else:
            o[k] = src[k]
    assert set(o.keys()) == set(oldI[d].keys()) and len(o['sv']) == 10, d
    newI[d] = o
CQ['icm']['DEC-26-1'] = newI
newA = {}
for d in CQ['adm']['DEC-26-1']:
    g = G[K(d)]
    newA[d] = {'kidsHH': g['tg'], 'housesP': g['hp'], 'housesV': g['hv'], 'target': g['tg'],
               'vacc': g['vh'], 'cov': round((g['vh'] or 0) / g['tg'] * 100, 2) if g['tg'] else 0,
               'na': g['na'], 'ref': g['ref'], 'missed': g['sm'], 'mobile': None, 'waste': None}
CQ['adm']['DEC-26-1'] = newA
m = dict(CQ['meta']['DEC-26-1'])
m.update({'day': 3, 'start': '2026-12-12', 'asof': '14-Dec-2026', 'read': '2026-12-14', 'svUc': 0, 'ucIcm': 0, 'admHh': 1})
m['src'] = dict(m['src'])
m['src'].update({
    'admin': 'EOC Reports summary reported coverage, district view, campaign DEC-26-1 (NID DEC 26), read from the portal 14-Dec-2026 21:03 PKT',
    'icm': 'EOC portal, Intra Campaign Monitoring (Cluster) district table (1,402 UCs, 37 districts, 10,013 clusters), read 14-Dec-2026 21:12 PKT',
    'sv': 'EOC portal, Supervisor Monitoring district table (37 districts), read 14-Dec-2026 21:25 PKT',
    'nm': 'EOC portal ICM monitoring tables (team monitoring 40,781 forms, fixed sites 3,615, transit sites 1,963), read 14-Dec-2026 21:00\u201321:25 PKT'})
CQ['meta']['DEC-26-1'] = m
print('CQ rebuilt: icm 37 districts, adm 37 districts, sv 10 values each')

# ---------- 6. ICMDD rebuild (UC-wise, live portal table) ----------
newu = []
for old in IOLD['u']:
    key = old[1] + '|' + old[2] + '|' + old[3]
    r = UMAP[key]
    newu.append([old[0], old[1], old[2], old[3],
                 iv(r[7]), iv(r[8]), iv(r[12]), iv(r[13]),
                 iv(r[15]), iv(r[16]), iv(r[17]), iv(r[18]),
                 iv(r[19]), iv(r[20]), iv(r[21]), iv(r[23]),
                 iv(r[24]), iv(r[26]), iv(r[27]), 0,
                 iv(r[31]), iv(r[32])])
assert len(newu) == 1402 and set(len(r) for r in newu) == {22}
EPI = sum(iv(r[27]) for r in urows)
assert EPI == 1489 == iv(utot[21])
newIcm = dict(IOLD)
newIcm['v'] = IOLD['v']
newIcm['src'] = 'EOC portal ICM HH cluster monitoring (IDIMS form 11), UC-wise table, one row per UC (1,402 UCs, 37 districts, 10,013 clusters), read 14-Dec-2026 21:12 PKT'
newIcm['camp'] = 'NID Dec 26'
newIcm['asof'] = '2026-12-14'
newIcm['k'] = IOLD['k']
newIcm['u'] = newu
newIcm['tot'] = {'cl': DTOT['cl'], 'hh': DTOT['hh'], 'door': DTOT['door'], 'nr': DTOT['nr'],
                 'dw': DTOT['dw'], 'rc': DTOT['rc'], 'rv': DTOT['rv'], 'mi': DTOT['mi'],
                 'tdn': DTOT['tdn'], 'tm': DTOT['tm'], 'na': DTOT['na'], 'rf': DTOT['rf'],
                 'gr': DTOT['gr'], 'gv': DTOT['gv'], 'seen': DTOT['seen'], 'fm': DTOT['fm'],
                 'nvfm': DTOT['nvfm'], 'epi': EPI, 'unv': DTOT['unv'], 'pca': DTOT['pca'],
                 'ma': DTOT['ma'], 'mon': 0}
for ki, key in [(4, 'cl'), (5, 'hh'), (6, 'rc'), (7, 'rv'), (8, 'mi'), (9, 'tdn'), (10, 'tm'),
                (11, 'na'), (12, 'rf'), (13, 'gr'), (14, 'gv'), (15, 'seen'), (16, 'fm'),
                (17, 'nvfm'), (18, 'epi'), (20, 'pca'), (21, 'ma')]:
    sm = sum(r[ki] for r in newu)
    assert sm == newIcm['tot'][key], ('icmdd', key, sm, newIcm['tot'][key])
assert sum(1 for r in newu if r[19] == 0) == 1402
print('ICMDD rebuilt: 1402 rows, cl %d, seen %d' % (newIcm['tot']['cl'], newIcm['tot']['seen']))

# ---------- 7. NOCD rebuild ----------
NO = json.loads(json.dumps(NO))
c = NO['camps']['NID Dec 26']
c['tv'] = {d: TEAM[d] for d in sorted(TEAM)}
c['fx'] = {d: FIX[d] for d in sorted(FIX)}
c['tr'] = {d: TRN[d] for d in sorted(TRN)}
c['sp'] = {d: {'chk': SV[d][7], 'sup': SV[d][8]} for d in sorted(SV)}
c['asof'] = '14-Dec-2026'
c['src'] = 'EOC portal ICM monitoring tables (team 40,781, fixed 3,615, transit 1,963 sites, supervisor 37 districts), read 14-Dec-2026 21:00\u201321:25 PKT'
NO['asof'] = '2026-12-14'
assert sum(c['tv'].values()) == 40781 and sum(c['fx'].values()) == 3615 and sum(c['tr'].values()) == 1963
assert len(c['sp']) == 37 and len(c['tv']) == 37 and len(c['fx']) == 37 and len(c['tr']) == 34
print('NOCD OK: tv %d (37), fx %d (37), tr %d (34), sp %d' % (
    sum(c['tv'].values()), sum(c['fx'].values()), sum(c['tr'].values()), len(c['sp'])))

# ---------- 8. TRIG from out/trig.json ----------
TRIG = json.loads(io.open(os.path.join(HERE, 'out', 'trig.json'), encoding='utf-8').read())
assert list(TRIG.keys()) == ['src', 'asof', 'note', 't'], list(TRIG.keys())
assert TRIG['asof'] == '2026-12-14' and len(TRIG['t']) == 3
for ttb in TRIG['t']:
    for d in ttb['d']:
        assert d in set(CAN.values()), ('trig unknown', d)
    assert sum(v[2] for v in ttb['d'].values()) == ttb['tot'][2], ttb['id']
tot_by_id = {ttb['id']: ttb['tot'] for ttb in TRIG['t']}
assert tot_by_id['mpqa'] == [48, 7, 55, 55], tot_by_id['mpqa']
assert tot_by_id['icm'] == [290, 85, 341, 213], tot_by_id['icm']
assert tot_by_id['admin'] == [239, 28, 267, 0], tot_by_id['admin']
print('TRIG OK: mpqa %s, icm %s, admin %s' % (tot_by_id['mpqa'], tot_by_id['icm'], tot_by_id['admin']))

# ---------- 9. ZDLIVE rebuild (ZD Tracker dashboard, SNID Nov 2026 view) ----------
newZD = dict(ZD0)
newZD.update({
    'camp': 'SNID Nov 2026',
    'asof': '2026-12-14',
    'src': 'ZD Tracker dashboard (zd.eoc.gov.pk/dashboard), KP province filter, SNID Nov 2026 view, read 2026-12-14 21:40 PKT: 26,478 reported; 24,078 digitized (19,107 newly QR-scanned + 1,427 persistent); 11,150 vaccinated (10,858 newly + 292 persistent); 3,544 refusals; aggregates only, no child rows',
    'rep': 26478, 'll': 22651, 'cov': 10858, 'pers': 1427, 'perscov': 292, 'nuc': 376})
assert set(newZD.keys()) == set(ZD0.keys()), (set(newZD) ^ set(ZD0))
assert newZD['ll'] + newZD['pers'] == 24078
assert newZD['cov'] + newZD['perscov'] == 11150
assert newZD['rep'] - newZD['ll'] - newZD['pers'] == 2400
assert newZD['ll'] == 19107 + 3544
print('ZDLIVE OK: rep %d, ll %d + pers %d = %d digitized, cov %d + perscov %d = %d' % (
    newZD['rep'], newZD['ll'], newZD['pers'], newZD['ll'] + newZD['pers'],
    newZD['cov'], newZD['perscov'], newZD['cov'] + newZD['perscov']))

# ---------- 10. splice payloads + prose/date replacements ----------
D_ = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
repl = [(na, nb, D_(newND)), (ca, cb, D_(newCD)), (qa, qb, D_(CQ)), (oa, ob, D_(NO)),
        (ia, ib, D_(newIcm)), (ta, tb, D_(TRIG)), (za, zb, D_(newZD))]
for a, b, txt in sorted(repl, key=lambda x: -x[0]):
    s = s[:a] + txt + s[b:]

pairs = [
    ('in the 09-Dec live linelist', 'in the 14-Dec live linelist', 2),
    ('persistent Sept records (09-Dec)', 'persistent Sept records (14-Dec)', 1),
    ('in the 09-Dec linelist + ', 'in the 14-Dec linelist + ', 1),
    ('live linelist matches the ZD portal of 09-Dec', 'live linelist matches the ZD portal of 14-Dec', 1),
    ("['Zero-dose linelist (live)','IDIMS ZD campaign summary export, 421 UCs in 9 districts (09-Dec-2026); aggregates only','09-Dec-2026','child \u2192 district'],",
     "['Zero-dose linelist (live)','ZD Tracker dashboard, KP, SNID Nov 2026 view (26,478 reported; 24,078 digitized); aggregates only','14-Dec-2026','child \u2192 district'],", 1),
    ('14-Dec-2026 14:00' + BS + 'u201314:12', '14-Dec-2026 21:00' + BS + 'u201321:25', 4),
    ("['DIKHAN',20,40,'MT','10 - partial']", "['DIKHAN',20,40,'MT','Done']", 1),
    ("['MOHMAND',4,8,'MT','04 teams']", "['MOHMAND',4,8,'MT','done']", 1),
]
for old, new, cnt in pairs:
    got = s.count(old)
    assert got == cnt, (old[:60], got, cnt)
    s = s.replace(old, new)
assert s.count('IDIMS form 11 (1,402 UCs), 14-Dec-2026.') == 1

# ---------- 11. CTRAN spots + register (special approved transit teams sheet) ----------
def nk(v):
    return re.sub(r'\s+', ' ', str(v or '').strip().lower())


MX = {'ABBOTTABAD': 'ABOTABAD', 'LAKKI MARWAT': 'LAKKIMRWT', 'CHARSADDA': 'CHARSADA'}


def canon_d(x):
    u = str(x).strip().upper()
    u = MX.get(u, u)
    assert u in CAN, x
    return CAN[u]


with io.open(os.path.join(HERE, '_ctran_now.csv'), encoding='utf-8-sig', newline='') as f:
    sp_rows = list(csv.reader(f))
data = [r for r in sp_rows[1:] if r and r[0].strip()]
newrows = []
for r in data:
    r = r + [''] * (17 - len(r))
    vals = [x.strip().replace(',', '') for x in r[6:16]]
    last = -1
    for k, v in enumerate(vals):
        if v != '':
            last = k
    day = []
    if last >= 0:
        for k in range(last + 1):
            v = vals[k]
            day.append(None if v == '' else (int(float(v)) if float(v) == int(float(v)) else float(v)))
    newrows.append({'d': canon_d(r[0]), 'u': r[1].strip(), 'c': r[2].strip(), 'sp': r[3].strip(),
                    'ty': r[4].strip(), 't': int(float(r[5] or 0)), 'day': day, 'tot': r[16].strip()})
assert len(newrows) == 548
bad = [(n['d'], n['sp'], n['day'], n['tot']) for n in newrows
       if n['tot'] and abs(float(n['tot']) - sum(v or 0 for v in n['day'])) > 0.001]
assert len(bad) == 0, bad[:5]
holes = [(n['d'], n['sp'], n['day']) for n in newrows if any(v is None for v in n['day'])]
assert holes == [('KHYBER', 'Madrasa Chowk', [150, None, 39])], holes
assert sum(n['t'] for n in newrows) == 620
assert len(set(n['d'] for n in newrows)) == 18
for dnum in range(3):
    rr = [n for n in newrows if len(n['day']) > dnum and n['day'][dnum] is not None]
    exp = {0: (426, 33149), 1: (131, 7949), 2: (55, 2171)}[dnum]
    assert (len(rr), sum(n['day'][dnum] for n in rr)) == exp, (dnum, len(rr), sum(n['day'][dnum] for n in rr))
assert sum(sum(v or 0 for v in n['day']) for n in newrows) == 43269
assert sum(1 for n in newrows if n['day']) == 426

cot = s.index('const CTRAN={')
assert "read:'2026-12-14'" in s[cot:cot + 200]
a2 = s.index(' spots:[\n', cot)
b2 = s.find('\n ]\n};', a2)
seg = s[a2 + len(' spots:[\n'):b2]
lines = seg.split('\n')
assert len(lines) == 548, len(lines)
oldrows = []
for ln in lines:
    st = ln.strip()
    assert st.startswith('['), ln[:40]
    comma = st.endswith(',')
    t = st[:-1] if comma else st
    assert t.endswith(']')
    row = ast.literal_eval(t)
    assert len(row) == 7 and isinstance(row[6], list), row
    inner = t[:-1]
    p = inner.rfind(',[')
    assert p > 0
    assert ast.literal_eval(inner[p + 1:]) == row[6], ln[:80]
    oldrows.append({'row': row, 'comma': comma, 'p': p, 't': t})

def okey(row):
    return (K(canon_d(row[0])), nk(row[1]), str(row[2]).strip(), nk(row[3]), nk(row[4]), int(row[5]))


def nkey(n):
    return (K(n['d']), nk(n['u']), str(n['c']).strip(), nk(n['sp']), nk(n['ty']), n['t'])


oldk = collections.defaultdict(list)
for i, o in enumerate(oldrows):
    oldk[okey(o['row'])].append(i)
newk = collections.defaultdict(list)
for n in newrows:
    newk[nkey(n)].append(n)
assert set(oldk) == set(newk), (len(set(oldk) - set(newk)), len(set(newk) - set(oldk)))
days_by_idx = {}
for k in oldk:
    oi = oldk[k]
    nl = newk[k]
    assert len(oi) == len(nl), (k, len(oi), len(nl))
    for i, n in zip(oi, nl):
        assert oldrows[i]['row'][5] == n['t']
        days_by_idx[i] = n['day']
chg = [i for i in range(548) if oldrows[i]['row'][6] != days_by_idx[i]]
lost = [i for i in chg if oldrows[i]['row'][6] and not days_by_idx[i]]
assert len(chg) == 82, len(chg)
assert len(lost) == 0, len(lost)
newlines = []
for i, ln in enumerate(lines):
    if i not in days_by_idx or oldrows[i]['row'][6] == days_by_idx[i]:
        newlines.append(ln)
        continue
    o = oldrows[i]
    indent = ln[:len(ln) - len(ln.lstrip())]
    pre = o['t'][:o['p'] + 1]
    rec = indent + pre + json.dumps(days_by_idx[i], separators=(',', ':')) + ']' + (',' if o['comma'] else '')
    newlines.append(rec)
newseg = '\n'.join(newlines)
s = s[:a2 + len(' spots:[\n')] + newseg + s[b2:]
print('CTRAN spots updated: 548 rows, %d day-array lines changed, register 2 lines -> Done' % len(chg))

# ---------- 12. round-trip verify before writing ----------
ND2, _, _ = load_const('const NDCOV = ')
CD2, _, _ = load_const('const CDLIVE=')
CQ2, _, _ = load_const('const CQ = ')
NO2, _, _ = load_const('const NOCD = ')
I2, _, _ = load_const('const ICMDD = ')
T2, _, _ = load_const('const TRIG = ')
Z2, _, _ = load_const('const ZDLIVE = ')
assert ND2['read'] == '2026-12-14 21:03 PKT' and ND2['day'] == 3 and '37 of 37' in ND2['sub']
assert ND2['tot'][4] == 6852550 and sum(r[4] for r in ND2['d']) == 6852550
assert CD2['read'] == '2026-12-14 21:03 PKT' and len(CD2['r']) == 37 and sum(r[5] for r in CD2['r']) == 6852550
assert sum(v['cl'] for v in CQ2['icm']['DEC-26-1'].values()) == 10013
assert sum(v['rc'] for v in CQ2['icm']['DEC-26-1'].values()) == 158217
assert all(len(v['sv']) == 10 for v in CQ2['icm']['DEC-26-1'].values())
assert sum(v['missed'] for v in CQ2['adm']['DEC-26-1'].values()) == 677388
assert '21:03' in CQ2['meta']['DEC-26-1']['src']['admin'] and '21:12' in CQ2['meta']['DEC-26-1']['src']['icm']
assert '21:25' in CQ2['meta']['DEC-26-1']['src']['sv'] and '37 districts' in CQ2['meta']['DEC-26-1']['src']['sv']
assert '21:00' in CQ2['meta']['DEC-26-1']['src']['nm']
assert len(I2['u']) == 1402 and I2['asof'] == '2026-12-14'
assert sum(r[4] for r in I2['u']) == 10013, sum(r[4] for r in I2['u'])
assert sum(r[15] for r in I2['u']) == 130500, sum(r[15] for r in I2['u'])
assert I2['u'][0] == newu[0], I2['u'][0]
assert I2['tot']['cl'] == 10013 and I2['tot']['hh'] == 70091 and I2['tot']['rc'] == 158217
assert I2['tot']['fm'] == 127442 and I2['tot']['na'] == 12479
assert I2['tot']['epi'] == 1489 and I2['tot']['unv'] == 82 and I2['tot']['pca'] == 475 and I2['tot']['ma'] == 124
assert sum(NO2['camps']['NID Dec 26']['tv'].values()) == 40781
assert sum(NO2['camps']['NID Dec 26']['fx'].values()) == 3615
assert sum(NO2['camps']['NID Dec 26']['tr'].values()) == 1963
assert len(NO2['camps']['NID Dec 26']['sp']) == 37 and len(NO2['camps']['NID Dec 26']['tv']) == 37
assert len(NO2['camps']['NID Dec 26']['fx']) == 37 and len(NO2['camps']['NID Dec 26']['tr']) == 34
assert {tb['id']: tb['tot'] for tb in T2['t']} == {'mpqa': [48, 7, 55, 55], 'icm': [290, 85, 341, 213],
                                                 'admin': [239, 28, 267, 0]}
assert T2['asof'] == '2026-12-14'
assert Z2 == newZD, Z2
assert s.count('09-Dec live linelist') == 0 and s.count('14-Dec live linelist') == 2
assert s.count("14-Dec-2026 14:00" + BS + "u201314:12") == 0
assert s.count("14-Dec-2026 21:00" + BS + "u201321:25") == 4
assert s.count('IDIMS ZD campaign summary') == 0
cot2 = s.index('const CTRAN={')
a3 = s.index(' spots:[\n', cot2)
b3 = s.find('\n ]\n};', a3)
l3 = s[a3 + len(' spots:[\n'):b3].split('\n')
assert len(l3) == 548
rows3 = [ast.literal_eval(x.strip().rstrip(',').replace('null', 'None')) for x in l3]
assert sum(sum(v for v in r[6] if v is not None) for r in rows3) == 43269
assert len([1 for r in rows3 if r[6]]) == 426
none_rows = [r[6] for r in rows3 if any(v is None for v in r[6])]
assert none_rows == [[150, None, 39]], none_rows
assert "['DIKHAN',20,40,'MT','Done']" in s[cot2:cot2 + 2000]
assert "['MOHMAND',4,8,'MT','done']" in s[cot2:cot2 + 2000]
print('round-trip OK')

bk = os.path.join(HERE, '_bak_index_before_2114_' + time.strftime('%H%M%S') + '.html')
shutil.copy2(P, bk)
assert '\r' not in s
s = s.replace('\n', '\r\n')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
chk = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in chk.replace('\r\n', '')
assert chk.count('\r\n') == chk.count('\n')
print('wrote index.html: %d chars, %d CRLF' % (len(chk), chk.count('\r\n')))
print('backup', bk)
