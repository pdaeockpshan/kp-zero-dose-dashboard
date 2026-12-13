import csv, io, re, os, shutil, datetime, json, collections

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
HTML = ROOT + r'\index.html'
SHEET = ROOT + r'\_refresh\_transit_sheet_1064465878.csv'

CANON = {
    'ABBOTTABAD': 'ABOTABAD', 'ABOTABAD': 'ABOTABAD',
    'CHARSADDA': 'CHARSADA', 'CHARSADA': 'CHARSADA',
    'LAKKIMARWAT': 'LAKKIMRWT', 'LAKKIMRWT': 'LAKKIMRWT',
    'LOWERDIR': 'DIRLOWER', 'DIRLOWER': 'DIRLOWER',
    'NOWSHERA': 'NOWSHERA', 'NOSHERA': 'NOWSHERA',
    'BATAGRAM': 'BATAGRAM', 'BATTAGRAM': 'BATAGRAM',
}
def canon(d):
    k = re.sub(r'[^A-Z]', '', (d or '').strip().upper())
    return CANON.get(k, k)

rows = list(csv.reader(io.open(SHEET, 'r', encoding='utf-8-sig', newline='')))
spots = []
for r in rows[1:]:
    r = r + [''] * (17 - len(r))
    d_raw, uc, code, spot, typ = [(r[i] or '').strip() for i in range(5)]
    if not d_raw and not spot:
        continue
    tv = (r[5] or '').strip()
    teams = int(float(tv.replace(',', ''))) if tv else 0
    days = []
    for i in range(6, 16):
        v = (r[i] or '').strip()
        days.append(int(float(v.replace(',', ''))) if v else None)
    while days and days[-1] is None:
        days.pop()
    spots.append([canon(d_raw), uc, code, spot, typ, teams, days])

def q(s):
    s = re.sub(r'\s+', ' ', s).strip()
    return s.replace('\\', '').replace("'", "\\'")

lines = []
for x in spots:
    da = ','.join('null' if v is None else str(v) for v in x[6])
    lines.append("  ['%s','%s','%s','%s','%s',%d,[%s]]" % (q(x[0]), q(x[1]), q(x[2]), q(x[3]), q(x[4]), x[5], da))
new_spots = '\n spots:[\n' + ',\n'.join(lines) + '\n ]'

new_stats = dict(spots=len(spots), teams=sum(x[5] for x in spots),
                 d1n=sum(1 for x in spots if x[6] and x[6][0] is not None),
                 d1s=sum(x[6][0] for x in spots if x[6] and x[6][0] is not None),
                 d2n=sum(1 for x in spots if len(x[6]) > 1 and x[6][1] is not None),
                 d2s=sum(x[6][1] for x in spots if len(x[6]) > 1 and x[6][1] is not None))

html = io.open(HTML, 'r', encoding='utf-8', newline='').read()
crlf = html.count('\r\n'); lf = html.count('\n')
assert crlf == lf, (crlf, lf)
src = html.replace('\r\n', '\n')
assert '\r' not in src

a = src.find("const CTRAN={read:'2026-12-13',")
assert a >= 0
b = a + len('const CTRAN=')
depth = 0; qc = None; i = b; end = -1
while i < len(src):
    c = src[i]
    if qc:
        if c == '\\': i += 2; continue
        if c == qc: qc = None
    else:
        if c in ('"', "'"): qc = c
        elif c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: end = i; break
    i += 1
assert end > 0
block = src[b:end+1]
sp0 = block.find('\n spots:[')
assert sp0 > 0
sp1 = block.rfind('\n ]')
assert sp1 > sp0
old_spots_txt = block[sp0:sp1]
new_block = block[:sp0] + new_spots + block[sp1+len('\n ]'):]

cap_old = ("join(' and ')+'. '\n  +(filed.length?")
cap_new = ("join(' and ')+'. '\n"
           "  +(spT!==tT?('The spot tab sums to '+fmt(spT)+' teams across its '+fmt(sp.length)+' spots against '+fmt(tT)+' on the district lines'+(function(){const a={},b={};reg.forEach(function(r){a[r[0]]=(a[r[0]]||0)+r[1];});sp.forEach(function(r){b[r[0]]=(b[r[0]]||0)+r[5];});const m=Object.keys(a).filter(function(d){return (b[d]||0)!==a[d];}).map(function(d){return DNAME(d)+' '+fmt(b[d]||0)+' against '+fmt(a[d]);});return m.length?' ('+m.join('; ')+')':'';})()+'. '):'')\n"
           "  +(filed.length?")

# old stats for the report
old_lit = src[b:end+1]
def js2json(s):
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c in ('"', "'"):
            qq = c; i += 1; buf = []
            while i < n:
                ch = s[i]
                if ch == '\\':
                    nx = s[i+1] if i+1 < n else ''
                    if nx == "'": buf.append("'")
                    elif nx == '"': buf.append('\\"')
                    else: buf.append(ch); buf.append(nx)
                    i += 2; continue
                if ch == qq: i += 1; break
                if ch == '"': buf.append('\\"')
                else: buf.append(ch)
                i += 1
            out.append('"' + ''.join(buf) + '"')
        else:
            out.append(c); i += 1
    return ''.join(out)
old = json.loads(js2json(re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', old_lit)))
os_ = old['spots']
old_stats = dict(spots=len(os_), teams=sum(x[5] for x in os_),
                 d1n=sum(1 for x in os_ if x[6]), d1s=sum(sum(x[6][:1]) for x in os_ if x[6]),
                 d2n=sum(1 for x in os_ if len(x[6]) > 1), d2s=sum(x[6][1] for x in os_ if len(x[6]) > 1))

# write
ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
bak = ROOT + r'\_refresh\_bak_index_before_ctran_' + ts + '.html'
shutil.copyfile(HTML, bak)
out_src = src[:b] + new_block + src[end+1:]
assert out_src.count(cap_old) == 1, out_src.count(cap_old)
out_src = out_src.replace(cap_old, cap_new)
out = out_src.replace('\n', '\r\n')
io.open(HTML, 'w', encoding='utf-8', newline='').write(out)

print('backup:', bak)
print('old:', old_stats)
print('new:', new_stats)
print('size old/new:', len(html), len(out))
print('CRLF ok:', out.count('\r\n') == out.count('\n') == out.count('\r') )
