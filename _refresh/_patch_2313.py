# NID DEC-26, 13-Dec-2026 23:xx read: coverage grid 23:03 plus the five EOC
# monitoring tables (cluster 23:33, supervisor 23:25, fixed 23:30, team and
# transit 23:35) and the owner's transit spot sheet (548 spots, day 2).
# Every table's district sums are reconciled against its own portal Total row
# before anything is written. Payloads are replaced whole so stale keys drop.
import io, json, re, csv, shutil, time

P = 'index.html'
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR found'
assert s.count('\r\n') == s.count('\n')
s = s.replace('\r\n', '\n')
BS = chr(92)
K = lambda n: re.sub(r'[^A-Z0-9]', '', str(n).upper())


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


def load(prefix):
    a, b = grab(prefix)
    return json.loads(s[a:b]), a, b


ND, na, nb = load('const NDCOV = ')
CD, ca, cb = load('const CDLIVE=')
CQ, qa, qb = load('const CQ = ')
NO, oa, ob = load('const NOCD = ')

# ---------- 1. coverage grid (23:03) ----------
rows = []
for line in io.open('_refresh/_cov_2303.txt', encoding='utf-8').read().splitlines():
    f = line.split('|')
    if len(f) != 17:
        raise Exception('bad width %d: %s' % (len(f), line[:40]))
    rows.append(f)
tot = [r for r in rows if r[0] == '-'][0]
rows = [r for r in rows if r[0] != '-']


def num(x):
    x = x.strip()
    return None if x == '' else (float(x) if '.' in x else int(x))


assert len(rows) == 37, len(rows)
G = {}
for r in rows:
    G[K(r[1])] = {'name': r[1], 'dv': r[0], 'tg': num(r[2]), 'hp': num(r[3]), 'hv': num(r[4]),
                  'vh': num(r[5]), 'tgo': num(r[6]), 'vo': num(r[7]), 'cov': num(r[8]),
                  'na': num(r[9]), 'ref': num(r[10]), 'rm': num(r[11]), 'sna': num(r[12]),
                  'srf': num(r[13]), 'sm': num(r[14]), 'left': num(r[15]), 'zd': num(r[16])}
for gi, k in [(2, 'tg'), (3, 'hp'), (4, 'hv'), (5, 'vh'), (6, 'tgo'), (7, 'vo'), (9, 'na'),
              (10, 'ref'), (11, 'rm'), (12, 'sna'), (13, 'srf'), (14, 'sm'), (15, 'left'), (16, 'zd')]:
    sm = sum((G[x][k] or 0) for x in G)
    tv = num(tot[gi])
    assert sm == tv, (k, sm, tv)
KPG = [r[0] for r in CD['r']]
assert set(G) == set(K(x) for x in KPG)
filed = len([1 for x in G if (G[x]['vh'] or 0) > 0])
print('coverage grid OK: 37 districts, %d filed, vh %d' % (filed, sum(G[x]['vh'] for x in G)))

newCD = {'src': CD['src'], 'read': '2026-12-13 23:03 PKT', 'asof': '2026-12-13', 'day': 2,
         'k': CD['k'], 'r': []}
for old in CD['r']:
    g = G[K(old[0])]
    newCD['r'].append([old[0], g['dv'], g['tg'], g['hp'], g['hv'], g['vh'], g['tgo'], g['vo'],
                       g['na'], g['ref'], g['rm'], g['sna'], g['srf'], g['sm'], g['left'], g['zd']])
assert len(newCD['r']) == 37

newND = dict(ND)
newND['read'] = '2026-12-13 23:03 PKT'
newND['asof'] = '2026-12-13'
newND['day'] = 2
newND['sub'] = 'Day 2 \u2014 %d of 37 districts filed' % filed
oldUC = {r[0]: r[9] for r in ND['d']}
newND['d'] = []
for r in ND['d']:
    g = G[K(r[0])]
    newND['d'].append([r[0], g['dv'], g['tg'], g['tgo'], g['vh'], g['hp'], g['hv'], None, None, oldUC[r[0]]])
sums = [sum((r[i] or 0) for r in newND['d']) for i in (2, 3, 4, 5, 6)]
newND['tot'] = ['-', '-', sums[0], sums[1], sums[2], sums[3], sums[4], None, None, ND['tot'][9]]
assert sums[2] == 3371509, sums
print('NDCOV/CDLIVE rebuilt; tot vh %d, tgo %d' % (sums[2], sums[1]))

# ---------- 2. ICM HH cluster table (23:33) ----------
icm = json.load(open('_refresh/_icm_2313.json', encoding='utf-8'))
icmr = [r for r in icm if r[0] != 'Total']
icmt = [r for r in icm if r[0] == 'Total'][0]
assert len(icmr) == 37
FLD = {'tuc': 4, 'ruc': 5, 'cl': 6, 'hh': 7, 'door': 8, 'nr': 9, 'dw': 10, 'rc': 11, 'rv': 12,
       'mi': 14, 'tdn': 15, 'tm': 16, 'na': 17, 'rf': 18, 'gr': 19, 'gv': 20, 'seen': 22,
       'fm': 23, 'nvfm': 25, 'unv': 29, 'pca': 30, 'ma': 31}
for k, i in FLD.items():
    sm = sum(int(r[i]) for r in icmr)
    tv = int(icmt[i - 3])
    assert sm == tv, ('ICM', k, sm, tv)
ICM = {}
for r in icmr:
    ICM[K(r[3])] = {k: int(r[i]) for k, i in FLD.items()}
for d in ICM:
    ICM[d]['op'] = round((ICM[d]['tdn'] + ICM[d]['tm']) / ICM[d]['mi'] * 100, 2) if ICM[d]['mi'] else 0.0
print('ICM totals OK: cl %d, rc %d, mi %d' % (int(icmt[3]), int(icmt[8]), int(icmt[11])))

# ---------- 3. supervisor (23:25) ----------
sv = json.load(open('_refresh/_sv_2313.json', encoding='utf-8'))
svr = [r for r in sv['body'] if r[0] != 'Total']
svt = [r for r in sv['body'] if r[0] == 'Total'][0]
assert len(svr) == 35
for r in svr:
    assert all(0 <= float(r[i]) <= 100 for i in range(3, 13)), r
# The portal's Total line is checklist-weighted but publishes no denominators, so
# it is not reproducible from the district rows; the dashboard labels its own
# bottom line as the unweighted mean of the districts in view.
SV = {K(r[2]): [round(float(r[i]), 2) for i in range(3, 13)] for r in svr}
print('SV OK: 35 districts, chk total %s, sup total %s' % (svt[10], svt[11]))

oldI = CQ['icm']['DEC-26-1']
assert set(K(x) for x in oldI) == set(ICM), (set(K(x) for x in oldI) ^ set(ICM))
CQ = dict(CQ)
CQ['asof'] = '2026-12-13'
CQ['icm'] = dict(CQ['icm'])
CQ['adm'] = dict(CQ['adm'])
CQ['meta'] = dict(CQ['meta'])
newI = {}
for d in oldI:
    o = dict(ICM[K(d)])
    o['sv'] = SV.get(K(d), oldI[d].get('sv', []))
    newI[d] = o
CQ['icm']['DEC-26-1'] = newI
noadm = 0
newA = {}
for d in CQ['adm']['DEC-26-1']:
    g = G[K(d)]
    cov = round((g['vh'] or 0) / g['tg'] * 100, 2) if g['tg'] else 0
    newA[d] = {'kidsHH': g['tg'], 'housesP': g['hp'], 'housesV': g['hv'], 'target': g['tg'],
               'vacc': g['vh'], 'cov': cov, 'na': g['na'], 'ref': g['ref'], 'missed': g['sm'],
               'mobile': None, 'waste': None}
CQ['adm']['DEC-26-1'] = newA
m = dict(CQ['meta']['DEC-26-1'])
m.update({'day': 2, 'start': '2026-12-12', 'asof': '13-Dec-2026', 'read': '2026-12-13', 'svUc': 0, 'ucIcm': 0})
m['src'] = dict(m['src'])
m['src'].update({
    'admin': 'EOC Reports summary reported coverage, district view, campaign DEC-26-1 (NID DEC 26), read from the portal 13-Dec-2026 23:03 PKT',
    'icm': 'EOC portal, Intra Campaign Monitoring (Cluster) district table (1,402 UCs, 37 districts, 6,630 clusters), read 13-Dec-2026 23:33 PKT',
    'sv': 'EOC portal, Supervisor Monitoring district table (35 districts), read 13-Dec-2026 23:25 PKT',
    'nm': 'EOC portal ICM monitoring tables (team monitoring 47,547 forms, fixed sites 2,439, transit sites 1,335), read 13-Dec-2026 23:30\u201323:35 PKT'})
CQ['meta']['DEC-26-1'] = m

# ---------- 4. NOCD: team / fixed / transit / supervisor ----------
tm = json.load(open('_refresh/_team_2313.json', encoding='utf-8'))
fx = json.load(open('_refresh/_fixed_2313.json', encoding='utf-8'))['body']
tr = json.load(open('_refresh/_transit_2313.json', encoding='utf-8'))['body']
tmr = [r for r in tm if r[0] != 'Total']
tmT = [r for r in tm if r[0] == 'Total'][0]
fxr = [r for r in fx if r[0] != 'Total']
fxT = [r for r in fx if r[0] == 'Total'][0]
trr = [r for r in tr if r[0] != 'Total']
trT = [r for r in tr if r[0] == 'Total'][0]
NID = NO['camps']['NID Dec 26']
assert set(K(r[2]) for r in tmr) == set(K(x) for x in NID['tv'])
assert set(K(r[2]) for r in fxr) == set(K(x) for x in NID['fx'])
assert set(K(r[2]) for r in trr) <= set(K(x) for x in oldI)
print('transit districts dropped:', sorted(set(K(x) for x in NID['tr']) - set(K(r[2]) for r in trr)))
assert set(K(r[2]) for r in svr) == set(K(x) for x in NID['sp'])
# canonical spellings keep the dashboard's existing case (e.g. WAZIR-S Lower)
CAN = {}
for src in (NID['tv'], NID['fx'], NID['tr'], NID['sp']):
    for x in src:
        CAN.setdefault(K(x), x)


def dictn(rows, col):
    out = {}
    for r in rows:
        out[CAN[K(r[2])]] = int(r[col])
    return out


newtv = dictn(tmr, 3)
newfx = dictn(fxr, 3)
newtr = dictn(trr, 3)
newsp = {}
for r in svr:
    newsp[CAN[K(r[2])]] = {'chk': round(float(r[10]), 2), 'sup': round(float(r[11]), 2)}
assert sum(newtv.values()) == int(tmT[3]) == 47547, sum(newtv.values())
assert sum(newfx.values()) == int(fxT[3]) == 2439, sum(newfx.values())
assert sum(newtr.values()) == int(trT[3]) == 1335, sum(newtr.values())
NO = json.loads(json.dumps(NO))
c = NO['camps']['NID Dec 26']
c['tv'] = newtv
c['fx'] = newfx
c['sp'] = newsp
c['tr'] = newtr
c['asof'] = '13-Dec-2026'
c['src'] = 'EOC portal ICM monitoring tables (team 47,547, fixed 2,439, transit 1,335 sites, supervisor 35 districts), read 13-Dec-2026 23:25\u201323:35 PKT'
NO['asof'] = '2026-12-13'
NO['src'] = 'EOC portal intra-campaign monitoring tables: team visits, fixed sites, supervisor checklists, transit sites'
print('NOCD OK: tv %d, fx %d, tr %d, sp %d' % (sum(newtv.values()), sum(newfx.values()), sum(newtr.values()), len(newsp)))

# ---------- 5. splice the four JSON payloads (descending spans) ----------
D = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
repl = [(na, nb, D(newND)), (ca, cb, D(newCD)), (qa, qb, D(CQ)), (oa, ob, D(NO))]
for a, b, txt in sorted(repl, key=lambda x: -x[0]):
    s = s[:a] + txt + s[b:]

# ---------- 6. CTRAN spot register (owner's sheet, 23:50) ----------
M = {'ABBOTTABAD': 'ABOTABAD', 'BANNU': 'BANNU', 'DIKHAN': 'DIKHAN', 'DIRLOWER': 'DIRLOWER',
     'HANGU': 'HANGU', 'HARIPUR': 'HARIPUR', 'KARAK': 'KARAK', 'KOHAT': 'KOHAT', 'KHYBER': 'KHYBER',
     'LAKKI MARWAT': 'LAKKIMRWT', 'MARDAN': 'MARDAN', 'MOHMAND': 'MOHMAND', 'MALAKAND': 'MALAKAND',
     'MANSEHRA': 'MANSEHRA', 'NOWSHERA': 'NOWSHERA', 'PESHAWAR': 'PESHAWAR', 'SWAT': 'SWAT',
     'CHARSADDA': 'CHARSADA'}


def n2(x):
    x = (x or '').strip().replace(',', '')
    return int(float(x)) if x else 0


def norm(x):
    return ' '.join((x or '').split())


crows = list(csv.reader(io.open(r'C:\Users\HD\AppData\Local\Temp\ctran_spot_new.csv', encoding='utf-8-sig', newline='')))
cbody = [r for r in crows[1:] if r[0].strip()]
out = []
for r in cbody:
    days = []
    for i in range(10):
        v = (r[6 + i] or '').strip()
        days.append(n2(v) if v else None)
    while days and days[-1] is None:
        days.pop()
    out.append([M[r[0].strip().upper()], norm(r[1]), r[2].strip(), norm(r[3]), norm(r[4]), n2(r[5]), days])
out.sort(key=lambda x: (x[0], x[3].lower()))
assert len(out) == 548, len(out)
assert sum(x[5] for x in out) == 620, sum(x[5] for x in out)
assert sum(1 for x in out if x[6]) == 422
assert sum(sum(v for v in x[6] if v) for x in out) == 33143 + 4319
assert sum(1 for x in out if len(x[6]) > 1) == 60
assert sum(1 for x in out if len(x[6]) > 2) == 0


def q(v):
    return "'" + v.replace(BS, BS + BS).replace("'", BS + "'") + "'"


lines = ['  [' + ','.join([q(x[0]), q(x[1]), q(x[2]), q(x[3]), q(x[4]), str(x[5]), json.dumps(x[6])]) + ']' for x in out]
SPOTS = ',\n'.join(lines)
i = s.find('const CTRAN={')
assert i > 0 and s.count('const CTRAN={') == 1
a = s.find(' spots:[\n', i)
assert a > i and s.count(' spots:[\n') == 1
b = s.find('\n ]\n};', a)
assert b > a
old_body = s[a:b]
assert old_body.count("['") == 548, old_body.count("['")
s = s[:a] + ' spots:[\n' + SPOTS + '\n ]' + s[b + len('\n ]'):]
print('CTRAN spliced: 548 spots, 620 teams, day1 422 / 33,143, day2 60 / 4,319')

# ---------- 7. round-trip verify before writing ----------
ND2 = json.loads(s[grab('const NDCOV = ')[0]:grab('const NDCOV = ')[1]])
CD2 = json.loads(s[grab('const CDLIVE=')[0]:grab('const CDLIVE=')[1]])
CQ2 = json.loads(s[grab('const CQ = ')[0]:grab('const CQ = ')[1]])
NO2 = json.loads(s[grab('const NOCD = ')[0]:grab('const NOCD = ')[1]])
assert ND2['tot'][4] == 3371509 and ND2['read'] == '2026-12-13 23:03 PKT' and ND2['day'] == 2
assert sum(r[5] for r in CD2['r']) == 3371509 and len(CD2['r']) == 37
assert sum(v['cl'] for v in CQ2['icm']['DEC-26-1'].values()) == 6630
assert sum(v['rc'] for v in CQ2['icm']['DEC-26-1'].values()) == 104843
assert sum(NO2['camps']['NID Dec 26']['tv'].values()) == 47547
assert sum(NO2['camps']['NID Dec 26']['fx'].values()) == 2439
assert sum(NO2['camps']['NID Dec 26']['tr'].values()) == 1335
assert len(NO2['camps']['NID Dec 26']['sp']) == 35
iot = s.index('const CTRAN={')
a2 = s.index(' spots:[\n', iot)
b2 = s.find('\n ]\n};', a2)
assert s[a2:b2].count("['") == 548
print('round-trip OK')

bk = P.replace('index.html', '_refresh/_bak_index_before_2313_' + time.strftime('%H%M%S') + '.html')
shutil.copy2(P, bk)
assert '\r' not in s
s = s.replace('\n', '\r\n')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
chk = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in chk.replace('\r\n', '')
assert chk.count('\r\n') == chk.count('\n')
print('wrote index.html: %d chars, %d CRLF' % (len(chk), chk.count('\r\n')))
print('backup', bk)
