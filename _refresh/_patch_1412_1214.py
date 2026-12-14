# -*- coding: utf-8 -*-
# NID DEC-26, 14-Dec-2026 afternoon read (day 3):
#   coverage 13:53 PKT, ICM HH clusters (district + UC-wise) 14:00,
#   supervisor 14:00, team 13:35, fixed 14:00, transit 14:00,
#   triggers re-read 14:12 (MPQA 55, ICM 283/154, admin 1,107/0).
# Every table reconciles against its portal Total row before anything is written.
# Payloads are replaced whole so stale keys drop.
import io, json, re, shutil, time

P = 'index.html'
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR found'
assert s.count('\r\n') == s.count('\n')
s = s.replace('\r\n', '\n')
BS = chr(92)
EN = '\u2013'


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
    d = json.loads(io.open('_refresh/' + name, encoding='utf-8').read())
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

# canonical dashboard district spellings from the ZD payload (37 districts)
ZD = json.loads(io.open('_refresh/_zd_keys_probe.json', encoding='utf-8').read()) if False else None
CQK = list(CQ['icm']['DEC-26-1'].keys())
CAN = {K(x): x for x in CQK}
assert len(CAN) == 37 and len(CQK) == 37, (len(CAN), len(CQK))

# ---------- 1. coverage grid (13:53) ----------
COV = cap('_cov_now.json')
G = {}
for r in COV:
    g = dict(r)
    G[K(g['d'])] = g
assert len(G) == 37 and set(G) == set(CAN), set(G) ^ set(CAN)
filed = len([1 for x in G if (G[x]['vh'] or 0) > 0])
assert filed == 35, filed
for k in ('tg', 'hp', 'hv', 'vh', 'tgo', 'vo', 'na', 'ref', 'rm', 'sna', 'srf', 'sm', 'left', 'zd'):
    sm = sum((G[x][k] or 0) for x in G)
    tv = {'tg': 6320355, 'hp': 3171651, 'hv': 3169434, 'vh': 3388208, 'tgo': 7246620,
          'vo': 3935314, 'na': 548756, 'ref': 27040, 'rm': 575796, 'sna': 301412,
          'srf': 19322, 'sm': 503759, 'left': 183025, 'zd': 29318}[k]
    assert sm == tv, (k, sm, tv)
print('coverage OK: 37 districts, %d filed, vh %d' % (filed, sum(G[x]['vh'] for x in G)))

newCD = {'src': CD['src'], 'read': '2026-12-14 13:53 PKT', 'asof': '2026-12-14', 'day': 3,
         'k': CD['k'], 'r': []}
for old in CD['r']:
    g = G[K(old[0])]
    newCD['r'].append([old[0], g['dv'], g['tg'], g['hp'], g['hv'], g['vh'], g['tgo'], g['vo'],
                       g['na'], g['ref'], g['rm'], g['sna'], g['srf'], g['sm'], g['left'], g['zd']])
assert len(newCD['r']) == 37

newND = dict(ND)
newND['read'] = '2026-12-14 13:53 PKT'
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
assert sums[0] == 6320355 and sums[1] == 7246620 and sums[2] == 3388208 and sums[3] == 3171651 and sums[4] == 3169434, sums
print('NDCOV/CDLIVE rebuilt; tot vh %d, tgo %d' % (sums[2], sums[1]))

# ---------- 2. ICM HH cluster district table + UC-wise payload (14:00) ----------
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
assert DTOT == {'tuc': 1402, 'ruc': 1119, 'cl': 7904, 'hh': 55328, 'door': 52938, 'nr': 2699,
                'dw': 849, 'rc': 124585, 'rv': 112544, 'mi': 12047, 'tdn': 356, 'tm': 1071,
                'na': 10001, 'rf': 619, 'gr': 6907, 'gv': 6328, 'seen': 102903, 'fm': 100665,
                'nvfm': 62, 'unv': 59, 'pca': 367, 'ma': 89}, DTOT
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
# portal total row -> UC column mapping (total index j == row column j+6)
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
        assert tv == 1129, tv
    else:
        assert tv == DTOT[k], ('district vs uc total', k, tv, DTOT[k])
# district table must equal UC aggregation
for d in DICM:
    for k in ('cl', 'hh', 'rc', 'rv', 'mi', 'na', 'rf', 'gr', 'gv', 'seen', 'fm', 'nvfm', 'tdn', 'tm', 'pca', 'ma'):
        s2 = sum(iv(UMAP[key][UCOL[k]]) for key in UMAP if CAN[K(UMAP[key][3])] == d)
        assert s2 == DICM[d][k], ('dist vs uc', d, k, s2, DICM[d][k])
print('UC-wise table OK: 1402 rows, 0 missing/extra, all totals reconcile')

# ---------- 3. supervisor (14:00) ----------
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
assert sum(int(str(r[3]).replace(',', '')) for r in svrows) == int(str(svtot[3]).replace(',', ''))
assert sum(int(str(r[4]).replace(',', '')) for r in svrows) == int(str(svtot[4]).replace(',', ''))
print('SV OK: 37 districts, supervisors %s, clusters %s' % (svtot[3], svtot[4]))

# ---------- 4. team / fixed / transit (13:35 / 14:00 / 14:00) ----------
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
TRN, tstt = mon('_transit_now.json', 32)
assert sum(TEAM.values()) == 25747 and sum(FIX.values()) == 2265 and sum(TRN.values()) == 1856, (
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
    'admin': 'EOC Reports summary reported coverage, district view, campaign DEC-26-1 (NID DEC 26), read from the portal 14-Dec-2026 13:53 PKT',
    'icm': 'EOC portal, Intra Campaign Monitoring (Cluster) district table (1,402 UCs, 37 districts, 7,904 clusters), read 14-Dec-2026 14:00 PKT',
    'sv': 'EOC portal, Supervisor Monitoring district table (37 districts), read 14-Dec-2026 14:00 PKT',
    'nm': 'EOC portal ICM monitoring tables (team monitoring 25,747 forms, fixed sites 2,265, transit sites 1,856), read 14-Dec-2026 14:00\u201314:12 PKT'})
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
newIcm = dict(IOLD)
newIcm['v'] = IOLD['v']
newIcm['src'] = 'EOC portal ICM HH cluster monitoring (IDIMS form 11), UC-wise table, one row per UC (1,402 UCs, 37 districts, 7,904 clusters), read 14-Dec-2026 14:00 PKT'
newIcm['camp'] = 'NID Dec 26'
newIcm['asof'] = '2026-12-14'
newIcm['k'] = IOLD['k']
newIcm['u'] = newu
newIcm['tot'] = {'cl': DTOT['cl'], 'hh': DTOT['hh'], 'door': DTOT['door'], 'nr': DTOT['nr'],
                 'dw': DTOT['dw'], 'rc': DTOT['rc'], 'rv': DTOT['rv'], 'mi': DTOT['mi'],
                 'tdn': DTOT['tdn'], 'tm': DTOT['tm'], 'na': DTOT['na'], 'rf': DTOT['rf'],
                 'gr': DTOT['gr'], 'gv': DTOT['gv'], 'seen': DTOT['seen'], 'fm': DTOT['fm'],
                 'nvfm': DTOT['nvfm'], 'epi': 1129, 'unv': DTOT['unv'], 'pca': DTOT['pca'],
                 'ma': DTOT['ma'], 'mon': 0}
assert sum(iv(r[27]) for r in urows) == newIcm['tot']['epi']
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
c['src'] = 'EOC portal ICM monitoring tables (team 25,747, fixed 2,265, transit 1,856 sites, supervisor 37 districts), read 14-Dec-2026 14:00\u201314:12 PKT'
NO['asof'] = '2026-12-14'
assert sum(c['tv'].values()) == 25747 and sum(c['fx'].values()) == 2265 and sum(c['tr'].values()) == 1856
assert len(c['sp']) == 37 and len(c['tv']) == 37 and len(c['fx']) == 37 and len(c['tr']) == 32
print('NOCD OK: tv %d (37), fx %d (37), tr %d (32), sp %d' % (
    sum(c['tv'].values()), sum(c['fx'].values()), sum(c['tr'].values()), len(c['sp'])))

# ---------- 8. TRIG from out/trig.json ----------
TRIG = json.loads(io.open('_refresh/out/trig.json', encoding='utf-8').read())
assert list(TRIG.keys()) == ['src', 'asof', 'note', 't'], list(TRIG.keys())
assert TRIG['asof'] == '2026-12-14' and len(TRIG['t']) == 3
for ttb in TRIG['t']:
    for d in ttb['d']:
        assert d in set(CAN.values()), ('trig unknown', d)
    assert sum(v[2] for v in ttb['d'].values()) == ttb['tot'][2], ttb['id']
tot_by_id = {ttb['id']: ttb['tot'] for ttb in TRIG['t']}
assert tot_by_id['mpqa'] == [48, 7, 55, 55], tot_by_id['mpqa']
assert tot_by_id['icm'] == [243, 62, 283, 154], tot_by_id['icm']
assert tot_by_id['admin'] == [1099, 8, 1107, 0], tot_by_id['admin']
print('TRIG OK: mpqa %s, icm %s, admin %s' % (tot_by_id['mpqa'], tot_by_id['icm'], tot_by_id['admin']))

# ---------- 9. splice payloads + prose timestamps ----------
D_ = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
repl = [(na, nb, D_(newND)), (ca, cb, D_(newCD)), (qa, qb, D_(CQ)), (oa, ob, D_(NO)),
        (ia, ib, D_(newIcm)), (ta, tb, D_(TRIG))]
for a, b, txt in sorted(repl, key=lambda x: -x[0]):
    s = s[:a] + txt + s[b:]

old_t = '14-Dec-2026 08:00' + BS + 'u201308:30'
new_t = '14-Dec-2026 14:00' + BS + 'u201314:12'
assert s.count(old_t) == 4, s.count(old_t)
s = s.replace(old_t, new_t)
assert s.count(old_t) == 0 and s.count(new_t) == 4
assert s.count('IDIMS form 11 (1,402 UCs), 12-Dec-2026.') == 1
s = s.replace('IDIMS form 11 (1,402 UCs), 12-Dec-2026.', 'IDIMS form 11 (1,402 UCs), 14-Dec-2026.')

# ---------- 10. round-trip verify before writing ----------
ND2, _, _ = load_const('const NDCOV = ')
CD2, _, _ = load_const('const CDLIVE=')
CQ2, _, _ = load_const('const CQ = ')
NO2, _, _ = load_const('const NOCD = ')
I2, _, _ = load_const('const ICMDD = ')
T2, _, _ = load_const('const TRIG = ')
assert ND2['read'] == '2026-12-14 13:53 PKT' and ND2['day'] == 3 and '35 of 37' in ND2['sub']
assert ND2['tot'][4] == 3388208 and sum(r[4] for r in ND2['d']) == 3388208
assert CD2['read'] == '2026-12-14 13:53 PKT' and len(CD2['r']) == 37 and sum(r[5] for r in CD2['r']) == 3388208
assert sum(v['cl'] for v in CQ2['icm']['DEC-26-1'].values()) == 7904
assert sum(v['rc'] for v in CQ2['icm']['DEC-26-1'].values()) == 124585
assert all(len(v['sv']) == 10 for v in CQ2['icm']['DEC-26-1'].values())
assert sum(v['missed'] for v in CQ2['adm']['DEC-26-1'].values()) == 503759
assert '14:00' in CQ2['meta']['DEC-26-1']['src']['icm'] and '13:53' in CQ2['meta']['DEC-26-1']['src']['admin']
assert '37 districts' in CQ2['meta']['DEC-26-1']['src']['sv']
assert len(I2['u']) == 1402 and I2['asof'] == '2026-12-14'
assert sum(r[4] for r in I2['u']) == 7904, sum(r[4] for r in I2['u'])
assert sum(r[15] for r in I2['u']) == 102903, sum(r[15] for r in I2['u'])
assert I2['u'][0] == newu[0], I2['u'][0]
assert I2['tot']['cl'] == 7904 and I2['tot']['epi'] == 1129 and I2['tot']['unv'] == 59
assert sum(NO2['camps']['NID Dec 26']['tv'].values()) == 25747
assert sum(NO2['camps']['NID Dec 26']['fx'].values()) == 2265
assert sum(NO2['camps']['NID Dec 26']['tr'].values()) == 1856
assert len(NO2['camps']['NID Dec 26']['sp']) == 37 and len(NO2['camps']['NID Dec 26']['tv']) == 37
assert {tb['id']: tb['tot'] for tb in T2['t']} == {'mpqa': [48, 7, 55, 55], 'icm': [243, 62, 283, 154],
                                                 'admin': [1099, 8, 1107, 0]}
assert T2['asof'] == '2026-12-14'
cot = s.index('const CTRAN={')
a2 = s.index(' spots:[\n', cot)
b2 = s.find('\n ]\n};', a2)
assert s[a2:b2].count("['") == 548, s[a2:b2].count("['")
print('round-trip OK')

bk = '_refresh/_bak_index_before_1412_' + time.strftime('%H%M%S') + '.html'
shutil.copy2(P, bk)
assert '\r' not in s
s = s.replace('\n', '\r\n')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
chk = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in chk.replace('\r\n', '')
assert chk.count('\r\n') == chk.count('\n')
print('wrote index.html: %d chars, %d CRLF' % (len(chk), chk.count('\r\n')))
print('backup', bk)
