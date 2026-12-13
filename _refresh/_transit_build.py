import csv, io, re, json, collections

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
SHEET = ROOT + r'\_refresh\_transit_sheet_1064465878.csv'
OUT = ROOT + r'\_refresh\_ctran_new.js'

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
data = [r + [''] * (17 - len(r)) for r in rows[1:]]
bad_num = []
spots = []
skipped = 0
for r in data:
    if not any((c or '').strip() for c in r):
        skipped += 1; continue
    d_raw, uc, code, spot, typ = [(r[i] or '').strip() for i in range(5)]
    tv = (r[5] or '').strip()
    try:
        teams = int(float(tv.replace(',', ''))) if tv else 0
    except Exception:
        bad_num.append(('teams', tv, d_raw, spot)); teams = 0
    days = []
    for i in range(6, 16):
        v = (r[i] or '').strip()
        if not v:
            days.append(None); continue
        try: days.append(int(float(v.replace(',', ''))))
        except Exception:
            days.append(None); bad_num.append(('day%d' % (i-5), v, d_raw, spot))
    while days and days[-1] is None: days.pop()
    spots.append([canon(d_raw), uc, code, spot, typ, teams, days])

print('data rows', len(data), 'skipped blank', skipped, 'kept', len(spots))
print('bad numeric cells', len(bad_num))
for b in bad_num[:10]: print('  ', b)
print('teams total', sum(x[5] for x in spots))
print('districts', len(set(x[0] for x in spots)))
print('rows by district:', collections.Counter(x[0] for x in spots).most_common())
print('teams by district:', dict(sorted(collections.Counter().items())))
tm = collections.defaultdict(int)
for x in spots: tm[x[0]] += x[5]
print('teams by district:', dict(sorted(tm.items())))
print('teams=0 rows:', sum(1 for x in spots if not x[5]))
for i in range(10):
    n = sum(1 for x in spots if len(x[6]) > i and x[6][i] is not None)
    s = sum(x[6][i] for x in spots if len(x[6]) > i and x[6][i] is not None)
    print('Day %d: %d spots, %d children' % (i+1, n, s))
print('\nDay-2 spots:')
for x in spots:
    if len(x[6]) > 1 and x[6][1] is not None:
        print('  ', x[0], '|', x[1], '|', x[3], '|', x[6][1])
print('\nmax day array', max(len(x[6]) for x in spots))
print('rows with day1>0 but teams=0:', sum(1 for x in spots if x[6] and x[6][0] and not x[5]))

# write candidate literal (reg kept verbatim by caller)
lines = []
for x in spots:
    da = ','.join('null' if v is None else str(v) for v in x[6])
    lines.append(" ['%s','%s','%s','%s','%s',%d,[%s]]" % (
        x[0].replace("\\", "").replace("'", "\\'"),
        x[1].replace("'", "\\'"),
        x[2].replace("'", "\\'"),
        x[3].replace("'", "\\'"),
        x[4].replace("'", "\\'"),
        x[5], da))
io.open(OUT, 'w', encoding='utf-8', newline='').write(',\n'.join(lines) + '\n')
print('\nwrote', OUT, 'rows', len(lines))
