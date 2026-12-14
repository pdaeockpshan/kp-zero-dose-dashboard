# -*- coding: utf-8 -*-
import io, os, re, sys, json, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
s = io.open(os.path.join(os.path.dirname(HERE), 'index.html'), encoding='utf-8', newline='').read().replace('\r\n', '\n')
L = s.split('\n')

def line_of(prefix):
    for i, l in enumerate(L):
        if l.startswith(prefix):
            return i + 1, l
    return None, None

i, l = line_of('const WPVH = ')
arr = json.loads(l[len('const WPVH = '):].rstrip(';'))
print('WPVH line', i, 'n', len(arr))
Y = collections.defaultdict(lambda: {'n': 0, 'd': collections.Counter()})
for x in arr:
    y = int(str(x['on'])[:4])
    Y[y]['n'] += 1
    Y[y]['d'][x['d']] += 1
for y in sorted(Y):
    print(' ', y, Y[y]['n'], 'districts', len(Y[y]['d']), sorted(Y[y]['d'].items(), key=lambda t: -t[1]))
print('total', sum(Y[y]['n'] for y in Y))
print('distinct WPVH d:', sorted(set(x['d'] for x in arr)))

i2, l2 = line_of('const WMETA = ')
print('WMETA line', i2, l2[:300])
i3, l3 = line_of('const WPV = ')
arr2 = json.loads(l3[len('const WPV = '):].rstrip(';'))
print('WPV line', i3, 'n', len(arr2), 'sample', arr2[0])

van = json.loads(io.open(os.path.join(HERE, '_wpvan_payload.json'), encoding='utf-8').read())
print('\nWPVAN yrs', van['yrs'], 'rows', len(van['rows']))
tot = [sum(r['c'][i] for r in van['rows']) for i in range(len(van['yrs']))]
print('WPVAN year totals', dict(zip(van['yrs'], tot)), 'grand', sum(tot))

dr = {r['d']: r['c'] for r in van['rows']}
for y in (2019, 2020, 2022, 2023, 2024, 2025, 2026):
    j = van['yrs'].index(y)
    reg = {r['d']: r['c'][j] for r in van['rows'] if r['c'][j]}
    print('\n', y, 'register', tot[j], 'vs dashboard', Y[y]['n'])
    names = set(reg) | set(Y[y]['d'])
    for n in sorted(names):
        a = reg.get(n, 0)
        b = Y[y]['d'].get(n, 0)
        if a != b:
            print('   DIFF', n, 'register', a, 'dash', b)

print('\nWPVH usage lines:')
for k, ln in enumerate(L):
    if 'WPVH' in ln and len(ln) < 2000:
        print(k + 1, ln[:220])
print('\nWMETA usage lines:')
for k, ln in enumerate(L):
    if 'WMETA' in ln and len(ln) < 2000:
        print(k + 1, ln[:220])
print('\nwpvByYear usage lines:')
for k, ln in enumerate(L):
    if 'wpvByYear' in ln and len(ln) < 2000:
        print(k + 1, ln[:220])
