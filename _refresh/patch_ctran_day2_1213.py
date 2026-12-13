# Special approved transit teams: refresh the spot register from the owner's
# "10 days SIA Transit" sheet (spot tab, gid 1064465878), read 2026-12-13.
# Day 1 is now filed at 132 spots (14,496 children) and day 2 at 9 Dir Lower
# spots (1,030). The approved-teams tab (gid 0) is unchanged: 19 lines,
# 618 teams. Days are index-aligned (index i = day i+1) with nulls for blanks.
import csv, io, json, os, shutil, sys, time

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expandvars(r"%TEMP%\ctran_gid.csv")
P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"

M = {'ABBOTTABAD': 'ABOTABAD', 'BANNU': 'BANNU', 'DIKHAN': 'DIKHAN', 'DIRLOWER': 'DIRLOWER',
     'HANGU': 'HANGU', 'HARIPUR': 'HARIPUR', 'KARAK': 'KARAK', 'KOHAT': 'KOHAT', 'KHYBER': 'KHYBER',
     'LAKKI MARWAT': 'LAKKIMRWT', 'MARDAN': 'MARDAN', 'MOHMAND': 'MOHMAND', 'MALAKAND': 'MALAKAND',
     'MANSEHRA': 'MANSEHRA', 'NOWSHERA': 'NOWSHERA', 'PESHAWAR': 'PESHAWAR', 'SWAT': 'SWAT',
     'CHARSADDA': 'CHARSADA'}


def num(x):
    x = (x or '').strip().replace(',', '')
    return int(float(x)) if x else 0


def norm(x):
    return ' '.join((x or '').split())


rows = list(csv.reader(io.open(SRC, encoding='utf-8-sig', newline='')))
body = [r for r in rows[1:] if r[0].strip()]
out = []
for r in body:
    days = []
    for i in range(10):
        v = (r[6 + i] or '').strip()
        days.append(num(v) if v else None)
    while days and days[-1] is None:
        days.pop()
    out.append([M[r[0].strip().upper()], norm(r[1]), r[2].strip(), norm(r[3]),
                norm(r[4]), num(r[5]), days])
out.sort(key=lambda x: (x[0], x[3].lower()))

assert len(out) == 483, len(out)
assert sum(x[5] for x in out) == 618
assert sum(1 for x in out if x[6]) == 132
assert sum(sum(v for v in x[6] if v) for x in out) == 14496 + 1030
assert sum(1 for x in out if len(x[6]) > 1) == 9


def q(v):
    return "'" + v.replace('\\', '\\\\').replace("'", "\\'") + "'"


lines = ['  [' + ','.join([q(x[0]), q(x[1]), q(x[2]), q(x[3]), q(x[4]),
                           str(x[5]), json.dumps(x[6])]) + ']' for x in out]
SPOTS = ',\n'.join(lines)

s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR found'
assert s.count('\r\n') == s.count('\n')
s = s.replace('\r\n', '\n')


def rep(old, new, tag, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit('anchor %s: %d' % (tag, c))
    s = s.replace(old, new)


# 1. the spot register array (positional splice inside const CTRAN)
i = s.find('const CTRAN={')
assert i > 0 and s.count('const CTRAN={') == 1
a = s.find(' spots:[\n', i)
assert a > i and s.count(' spots:[\n') == 1
b = s.find('\n ]\n};', a)
assert b > a
old_body = s[a: b]
assert old_body.count("['") == 483, old_body.count("['")
s = s[:a] + ' spots:[\n' + SPOTS + '\n ]' + s[b + len('\n ]'):]

# 2. caption: multi-day wording
rep("' teams recorded '+fmt(dT)+' on day '+dayN+' ('+(dT/fT)",
    "' teams recorded '+fmt(dT)+' '+(dayN>1?'across days 1\\u2013'+dayN:'on day 1')+' ('+(dT/fT)",
    'caption days')

# 3. deck plate text: same
rep("+fmt(dT)+' recorded on day '+dayN+' ('+(dT/fT)",
    "+fmt(dT)+' recorded '+(dayN>1?'across days 1\\u2013'+dayN:'on day 1')+' ('+(dT/fT)",
    'deck days')

# 4. deck sources: no hardcoded day 1
rep("read '+CTRAN.read+'; at day 1, '",
    "read '+CTRAN.read+'; so far, '",
    'deck source')

bk = P.replace('index.html', '_refresh/_bak_index_before_ctran_day2_' + time.strftime('%H%M%S') + '.html')
shutil.copy2(P, bk)
assert '\r' not in s
s = s.replace('\n', '\r\n')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
chk = io.open(P, encoding='utf-8', newline='').read()
assert chk.count('\r\n') == chk.count('\n')
print('patched index.html -> %d chars, crlf %d' % (len(chk), chk.count('\r\n')))
print('backup', bk)
