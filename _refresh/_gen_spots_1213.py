import csv, io, json, sys

rows = list(csv.reader(io.open(sys.argv[1], encoding='utf-8-sig', newline='')))
body = [r for r in rows[1:] if (r[0] or '').strip()]
M = {'ABBOTTABAD': 'ABOTABAD', 'BANNU': 'BANNU', 'DIKHAN': 'DIKHAN', 'DIRLOWER': 'DIRLOWER',
     'HANGU': 'HANGU', 'HARIPUR': 'HARIPUR', 'KARAK': 'KARAK', 'KOHAT': 'KOHAT', 'KHYBER': 'KHYBER',
     'LAKKI MARWAT': 'LAKKIMRWT', 'MARDAN': 'MARDAN', 'MOHMAND': 'MOHMAND', 'MALAKAND': 'MALAKAND',
     'MANSEHRA': 'MANSEHRA', 'NOWSHERA': 'NOWSHERA', 'PESHAWAR': 'PESHAWAR', 'SWAT': 'SWAT',
     'CHARSADDA': 'CHARSADA'}


def q(v):
    return "'" + v.replace('\\', '\\\\').replace("'", "\\'") + "'"


out = []
for r in body:
    days = [int(r[6 + i]) for i in range(10) if r[6 + i].strip() != '']
    out.append([M[r[0].strip().upper()], r[1].strip(), r[2].strip(), ' '.join(r[3].split()),
                ' '.join(r[4].split()), int(float(r[5])), days])
out.sort(key=lambda r: (r[0], r[3].lower()))
lines = ['  [' + ','.join([q(str(x[0])), q(x[1]), q(x[2]), q(x[3]), q(x[4]), str(x[5]), json.dumps(x[6])]) + ']' for x in out]
io.open('ctran_spots.js', 'w', encoding='utf-8').write(',\n'.join(lines))
print('n', len(out), 'filed', sum(1 for r in out if r[6]), 'teams', sum(r[5] for r in out))
print([l for l in lines if 'Dean' in l][0])
