import csv, io, json, re, collections, sys

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
SHEET = ROOT + r'\_refresh\_transit_sheet_1064465878.csv'
REG = ROOT + r'\_refresh\_transit_sheet_0.csv'
HTML = ROOT + r'\index.html'

def norm_dist(d):
    d = (d or '').strip().upper()
    d = re.sub(r'[^A-Z]', '', d)
    alias = {
        'ABOTTABAD': 'ABBOTTABAD', 'ABBOTTABAD': 'ABBOTTABAD', 'ABOTABAD': 'ABBOTTABAD',
        'CHARSADA': 'CHARSADDA', 'CHARSADDA': 'CHARSADDA',
        'LAKKIMRWT': 'LAKKIMARWAT', 'LAKKIMARWAT': 'LAKKIMARWAT', 'LAKKIMARWAT': 'LAKKIMARWAT',
        'NOWSHERA': 'NOWSHERA', 'NOSHERA': 'NOWSHERA',
        'DIRLOWER': 'LOWERDIR', 'LOWERDIR': 'LOWERDIR',
        'DIRUPPER': 'UPPERDIR', 'UPPERDIR': 'UPPERDIR',
        'BATAGRAM': 'BATAGRAM', 'BATTAGRAM': 'BATAGRAM',
        'KOHISTAN': 'KOHISTAN', 'KOHISTANLOWER': 'KOHISTAN', 'KOHISTANUPPER': 'KOHISTAN',
        'MOHMAND': 'MOHMAND', 'MOHMANDAGENCY': 'MOHMAND',
        'KHYBER': 'KHYBER', 'KHYBERAGENCY': 'KHYBER',
        'SOUTHWAZIRISTAN': 'SOUTHWAZIRISTAN', 'WAZIRISTANSOUTH': 'SOUTHWAZIRISTAN',
        'WAZIRISTANLOWER': 'LOWERWAZIRISTAN', 'LOWERWAZIRISTAN': 'LOWERWAZIRISTAN',
        'WAZIRISTANUPPER': 'UPPERWAZIRISTAN', 'UPPERWAZIRISTAN': 'UPPERWAZIRISTAN',
        'NORTHWAZIRISTAN': 'NORTHWAZIRISTAN',
        'TANK': 'TANK', 'SWABI': 'SWABI', 'HARIPUR': 'HARIPUR', 'HANGU': 'HANGU',
        'KARAK': 'KARAK', 'KOHAT': 'KOHAT', 'MALAKAND': 'MALAKAND', 'MARDAN': 'MARDAN',
        'PESHAWAR': 'PESHAWAR', 'SWAT': 'SWAT', 'BANNU': 'BANNU', 'DIKHAN': 'DIKHAN',
        'MANSEHRA': 'MANSEHRA', 'CHITRAL': 'CHITRAL', 'BUNER': 'BUNER', 'SHANGLA': 'SHANGLA',
    }
    return alias.get(d, d)

# --- approved teams sheet ---
rows = list(csv.reader(io.open(SHEET, 'r', encoding='utf-8-sig', newline='')))
hdr = rows[0]
data = [r for r in rows[1:] if any((c or '').strip() for c in r)]
print('SHEET header cols:', len(hdr))
sh = []
for r in data:
    r = r + [''] * (17 - len(r))
    d, uc, code, spot, typ = [ (r[i] or '').strip() for i in range(5) ]
    try: teams = int(float((r[5] or '0').strip() or 0))
    except: teams = 0
    days = []
    for i in range(6, 16):
        v = (r[i] or '').strip()
        try: days.append(int(float(v)) if v else None)
        except: days.append(None)
    sh.append(dict(d=d, dn=norm_dist(d), uc=uc, code=code, spot=spot, typ=typ, teams=teams, days=days))

print('SHEET rows:', len(sh))
print('SHEET teams:', sum(x['teams'] for x in sh))
print('SHEET districts:', len(set(x['dn'] for x in sh)))
print('SHEET raw district spellings:', sorted(set(x['d'] for x in sh)))
print('SHEET normalized districts:', sorted(set(x['dn'] for x in sh)))
print('SHEET coded:', sum(1 for x in sh if x['code']))
print('SHEET blank code:', sum(1 for x in sh if not x['code']))
for i, name in enumerate(['D1','D2','D3','D4','D5','D6','D7','D8','D9','D10']):
    vals = [x['days'][i] for x in sh if x['days'][i] is not None]
    print('SHEET %s spots=%d sum=%d' % (name, len(vals), sum(vals)))

# duplicates by district|uc|code|spot
key = lambda x: '|'.join([x['dn'], re.sub(r'\s+',' ',x['uc'].upper()).strip(), x['code'], re.sub(r'\s+',' ',x['spot'].upper()).strip()])
cnt = collections.Counter(key(x) for x in sh)
dups = {k:v for k,v in cnt.items() if v>1}
print('\nSHEET duplicate keys:', len(dups), 'extra rows:', sum(v-1 for v in dups.values()))
for k in list(dups)[:10]:
    print('  DUP:', k, dups[k], [x['teams'] for x in sh if key(x)==k])

# --- payload ---
html = io.open(HTML, 'r', encoding='utf-8', newline='').read()
i = html.find('CTRAN={')
start = i + len('CTRAN=')
def brace_end(s, a):
    depth = 0; q = None; i = a
    while i < len(s):
        c = s[i]
        if q:
            if c == '\\': i += 2; continue
            if c == q: q = None
        else:
            if c in ('"', "'"): q = c
            elif c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0: return i
        i += 1
    raise ValueError('unbalanced')
j = brace_end(html, start)
lit = html[start:j+1]
def js2json(s):
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c in ('"', "'"):
            q = c; i += 1; buf = []
            while i < n:
                ch = s[i]
                if ch == '\\':
                    nx = s[i+1] if i+1 < n else ''
                    if nx == "'": buf.append("'")
                    elif nx == '"': buf.append('\\"')
                    else: buf.append(ch); buf.append(nx)
                    i += 2; continue
                if ch == q: i += 1; break
                if ch == '"': buf.append('\\"')
                else: buf.append(ch)
                i += 1
            out.append('"' + ''.join(buf) + '"')
        else:
            out.append(c); i += 1
    return ''.join(out)
lit2 = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', lit)
liter = js2json(lit2)
try:
    CT = json.loads(liter)
except Exception as e:
    print('PARSE FAIL at', e)
    print(liter[:300])
    raise
print('\nPAYLOAD read:', CT.get('read'))
print('PAYLOAD reg lines:', len(CT['reg']), 'teams:', sum(x[1] for x in CT['reg']), 'members:', sum(x[2] for x in CT['reg']))
p = CT['spots']
print('PAYLOAD spots:', len(p), 'teams:', sum(x[5] for x in p), 'coded:', sum(1 for x in p if x[2]))
print('PAYLOAD raw districts:', sorted(set(x[0] for x in p)))
print('PAYLOAD norm districts:', len(set(norm_dist(x[0]) for x in p)), sorted(set(norm_dist(x[0]) for x in p)))
for i in range(10):
    vals = []
    for x in p:
        a = x[6]
        if i < len(a) and a[i] is not None:
            vals.append(a[i])
    print('PAYLOAD D%d spots=%d sum=%d' % (i+1, len(vals), sum(vals)))
# day array lengths
print('PAYLOAD max day-array len:', max(len(x[6]) for x in p))

pkey = lambda x: '|'.join([norm_dist(x[0]), re.sub(r'\s+',' ',x[1].upper()).strip(), str(x[2] or ''), re.sub(r'\s+',' ',x[3].upper()).strip()])
pcnt = collections.Counter(pkey(x) for x in p)
pdups = {k:v for k,v in pcnt.items() if v>1}
print('\nPAYLOAD duplicate keys:', len(pdups), 'extra rows:', sum(v-1 for v in pdups.values()))
for k in list(pdups)[:10]:
    print('  DUP:', k, pdups[k])

# --- keyed comparison ---
sk = set(k for k in cnt)
pk = set(k for k in pcnt)
print('\nKEY diff: sheet-only=%d payload-only=%d shared=%d' % (len(sk-pk), len(pk-sk), len(sk&pk)))

# per-district rows/teams comparison
def bydist(items, dk, tk):
    m = collections.defaultdict(lambda: [0,0])
    for x in items:
        m[dk(x)][0] += 1
        m[dk(x)][1] += tk(x)
    return m
sbd = bydist(sh, lambda x: x['dn'], lambda x: x['teams'])
pbd = bydist(p, lambda x: norm_dist(x[0]), lambda x: x[5])
print('\n%-16s %8s %8s %8s %8s' % ('DISTRICT','SHEETn','SHEETteams','PAYLn','PAYLteams'))
for d in sorted(set(sbd)|set(pbd)):
    a = sbd.get(d,[0,0]); b = pbd.get(d,[0,0])
    flag = '' if a==b else '  <--'
    print('%-16s %8d %8d %8d %8d%s' % (d, a[0], a[1], b[0], b[1], flag))

# --- reg sheet ---
print('\nREG sheet rows:')
for r in rows:
    print('  ', r)
