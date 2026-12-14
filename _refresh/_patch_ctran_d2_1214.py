import io, re, csv, shutil, sys, time
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

P = 'index.html'
CSV = '_refresh/_tran_now.csv'
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR before patch'

i0 = s.index('const CTRAN=')
j0 = s.index(']};', i0) + 3
head, seg, tail = s[:i0], s[i0:j0], s[j0:]

pat = re.compile(r"\n  \['([^']*)','([^']*)','([^']*)','([^']*)','([^']*)',(\d+),\[([^\]]*)\]\]")
matches = list(pat.finditer(seg))
assert len(matches) == 548, len(matches)

def parse_arr(a):
    a = a.strip()
    if not a:
        return []
    return [None if v.strip() == '' or v.strip().lower() == 'null' else int(float(v)) for v in a.split(',')]

# register spellings used by CTRAN; the sheet uses today's district names
AL = {'LAKKI MARWAT': 'LAKKIMRWT', 'ABBOTTABAD': 'ABOTABAD', 'CHARSADDA': 'CHARSADA'}

def norm(d, uc, code, sp):
    return (AL.get(d.strip().upper(), d.strip().upper()), uc.strip().upper(), code.strip(), ' '.join(sp.split()))

with io.open(CSV, encoding='utf-8', newline='') as f:
    rows = list(csv.reader(f))
cm = defaultdict(list)
for row in rows[1:]:
    row = row + [''] * (30 - len(row))
    k = (row[0], row[1], row[2], row[3])
    if not any(x.strip() for x in k):
        continue
    days = [None if (row[x] or '').strip() == '' else int(float(row[x])) for x in range(6, 16)]
    while days and days[-1] is None:
        days.pop()
    cm[norm(*k)].append(days)
assert sum(len(v) for v in cm.values()) == 548

ct = defaultdict(list)
for m in matches:
    ct[norm(m.group(1), m.group(2), m.group(3), m.group(4))].append(parse_arr(m.group(7)))
assert set(ct) == set(cm), (len(set(ct) - set(cm)), len(set(cm) - set(ct)))

chg = {}
for k in ct:
    a, b = sorted([tuple(x) for x in ct[k]]), sorted([tuple(x) for x in cm[k]])
    if a != b:
        assert len(cm[k]) == 1 and len(ct[k]) == 1, k
        chg[k] = cm[k][0]
assert len(chg) == 23, len(chg)

edits = []
for m in matches:
    k = norm(m.group(1), m.group(2), m.group(3), m.group(4))
    if k in chg:
        new = ','.join('null' if v is None else str(v) for v in chg[k])
        edits.append((m.start(7), m.end(7), new, k))
assert len(edits) == 23, len(edits)

for a, b, new, k in sorted(edits, reverse=True):
    seg = seg[:a] + new + seg[b:]

s2 = head + seg + tail
assert s2.count('const CTRAN=') == 1
assert '\r' not in s2.replace('\r\n', '')

i = s2.index('const CTRAN=')
j = s2.index(']};', i) + 3
m2 = list(pat.finditer(s2[i:j]))
assert len(m2) == 548
vals = [parse_arr(x.group(7)) for x in m2]
d1 = sum((v[0] or 0) for v in vals if len(v) > 0)
d2 = sum((v[1] or 0) for v in vals if len(v) > 1)
d3 = sum((v[2] or 0) for v in vals if len(v) > 2)
assert (d1, d2, d3) == (33012, 6040, 0), (d1, d2, d3)
filed = sum(1 for v in vals if v)
assert filed == 422, filed

bk = '_refresh/_bak_index_before_ctran_d2_' + time.strftime('%H%M%S') + '.html'
shutil.copy2(P, bk)
io.open(P, 'w', encoding='utf-8', newline='').write(s2)
print('wrote', len(s2), 'chars;', len(edits), 'spot day-arrays updated')
print('day1', d1, 'day2', d2, 'filed spots', filed)
print('backup', bk)
