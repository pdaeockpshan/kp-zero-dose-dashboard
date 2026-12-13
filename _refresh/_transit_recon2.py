import csv, io, json, re, collections

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
SHEET = ROOT + r'\_refresh\_transit_sheet_1064465878.csv'
REG = ROOT + r'\_refresh\_transit_sheet_0.csv'
HTML = ROOT + r'\index.html'

ALIAS = {
    'ABOTTABAD': 'ABBOTTABAD', 'ABBOTTABAD': 'ABBOTTABAD', 'ABOTABAD': 'ABBOTTABAD',
    'CHARSADA': 'CHARSADDA', 'CHARSADDA': 'CHARSADDA',
    'LAKKIMRWT': 'LAKKIMARWAT', 'LAKKIMARWAT': 'LAKKIMARWAT',
    'DIRLOWER': 'LOWERDIR', 'LOWERDIR': 'LOWERDIR',
    'NOWSHERA': 'NOWSHERA', 'NOSHERA': 'NOWSHERA',
}
def nd(d):
    d = re.sub(r'[^A-Z]', '', (d or '').strip().upper())
    return ALIAS.get(d, d)

rows = list(csv.reader(io.open(SHEET, 'r', encoding='utf-8-sig', newline='')))
data = [r + [''] * (17 - len(r)) for r in rows[1:] if any((c or '').strip() for c in r)]
sh = []
for r in data:
    d, uc, code, spot, typ = [(r[i] or '').strip() for i in range(5)]
    try: teams = int(float((r[5] or '0').strip() or 0))
    except: teams = 0
    days = []
    for i in range(6, 16):
        v = (r[i] or '').strip()
        try: days.append(int(float(v)) if v else None)
        except: days.append(None)
    try: tot = int(float((r[16] or '0').strip() or 0))
    except: tot = None
    sh.append(dict(row=r, d=d, dn=nd(d), uc=uc, code=code, spot=spot, typ=typ, teams=teams, days=days, tot=tot))

html = io.open(HTML, 'r', encoding='utf-8', newline='').read()
i = html.find('CTRAN={'); start = i + len('CTRAN=')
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
lit = html[start:brace_end(html, start)+1]
lit = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', lit)
CT = json.loads(js2json(lit))
p = CT['spots']

print('=== CTRAN.reg ===')
for x in CT['reg']:
    print(' ', x)

print('\n=== sheet rows with blank district or blank code (non-duplicate) ===')
for x in sh:
    if not x['d'] or not x['code']:
        print(' ', repr(x['d']), '|', x['uc'], '|', x['code'], '|', x['spot'], '|', x['typ'], '| teams', x['teams'], '| days', x['days'], '| tot', x['tot'])

print('\n=== total-column vs day-sum mismatches ===')
bad = 0
for x in sh:
    ds = sum(v for v in x['days'] if v is not None)
    if x['tot'] is not None and x['tot'] != ds:
        bad += 1
        if bad <= 12: print('  MISMATCH', x['dn'], x['spot'], 'tot', x['tot'], 'daysum', ds, x['days'])
print('  count:', bad)

key = lambda x: '|'.join([x['dn'], re.sub(r'\s+', ' ', x['uc'].upper()).strip(), x['code'], re.sub(r'\s+', ' ', x['spot'].upper()).strip()])
pkey = lambda x: '|'.join([nd(x[0]), re.sub(r'\s+', ' ', x[1].upper()).strip(), str(x[2] or ''), re.sub(r'\s+', ' ', x[3].upper()).strip()])
sk = collections.Counter(key(x) for x in sh)
pk = collections.Counter(pkey(x) for x in p)

print('\n=== PESHAWAR: sheet spot types ===')
ps = [x for x in sh if x['dn'] == 'PESHAWAR']
pp = [x for x in p if nd(x[0]) == 'PESHAWAR']
print(' sheet rows', len(ps), 'teams', sum(x['teams'] for x in ps))
print(' payload rows', len(pp), 'teams', sum(x[5] for x in pp))
print(' sheet type counts:', collections.Counter(x['typ'] for x in ps).most_common())
print(' payload type counts:', collections.Counter(x[4] for x in pp).most_common())

sonly = [x for x in ps if key(x) not in pk]
ponly = [x for x in pp if pkey(x) not in sk]
print('\n Peshawar sheet-only (%d):' % len(sonly))
for x in sonly[:25]: print('   +', x['uc'], '|', x['spot'], '|', x['typ'], '| t', x['teams'], '| d1', x['days'][0], '| code', x['code'])
print(' Peshawar payload-only (%d):' % len(ponly))
for x in ponly[:25]: print('   -', x[1], '|', x[3], '|', x[4], '| t', x[5], '| d1', x[6][0] if x[6] else None, '| code', x[2])

print('\n=== non-Peshawar key diffs ===')
for x in sh:
    if x['dn'] != 'PESHAWAR' and key(x) not in pk:
        print('  SONLY', x['dn'], '|', x['uc'], '|', x['spot'], '| t', x['teams'], '| code', x['code'])
for x in p:
    if nd(x[0]) != 'PESHAWAR' and pkey(x) not in sk:
        print('  PONLY', nd(x[0]), '|', x[1], '|', x[3], '| t', x[5], '| code', x[2])

print('\n=== reg sheet parse ===')
rrows = list(csv.reader(io.open(REG, 'r', encoding='utf-8-sig', newline='')))
for r in rrows:
    print(' ', r)
