# -*- coding: utf-8 -*-
"""Compare the working ESUP/ERCA payloads against the committed HEAD versions, month by month.

The 29-Dec rebuild was driven by a source-file inventory that reads 101 checklist files where the
23-Nov note claimed 137, so this proves the smaller file list did not make any month thinner.
"""
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def const_json(t, name):
    m = re.search(r'const %s\s*=\s*' % name, t)
    if not m:
        return None
    s = m.end()
    d = q = 0
    esc = False
    end = -1
    for j in range(s, len(t)):
        c = t[j]
        if q:
            if esc:
                esc = False
            elif c == chr(92):
                esc = True
            elif c == q:
                q = 0
            continue
        if c in '"\'':
            q = c
        elif c in '{[':
            d += 1
        elif c in '}]':
            d -= 1
            if d == 0:
                end = j + 1
                break
    return json.loads(t[s:end])


old_txt = subprocess.check_output(['git', '-C', ROOT, 'show', 'HEAD:index.html']).decode('utf-8', 'replace')
with io.open(os.path.join(ROOT, 'index.html'), 'r', encoding='utf-8', newline='') as fh:
    new_txt = fh.read()

for nm in ('ESUP', 'ERCA'):
    o, n = const_json(old_txt, nm), const_json(new_txt, nm)
    print('%s: HEAD rows=%d -> now %d' % (nm, len(o['rows']), len(n['rows'])))

o, n = const_json(old_txt, 'ESUP'), const_json(new_txt, 'ESUP')


def bym(R):
    d = {}
    for r in R['rows']:
        z = d.setdefault(r['mo'], [0, 0, 0])
        z[0] += r.get('f', 0) or 0
        z[1] += r.get('o', 0) or 0
        z[2] += r.get('m', 0) or 0
    return d


OB, NB = bym(o), bym(n)
print('ESUP month   HEAD f/o/m            now f/o/m            delta')
for k in sorted(set(list(OB) + list(NB))):
    a, b = OB.get(k, [0, 0, 0]), NB.get(k, [0, 0, 0])
    flag = ''
    if any(b[i] < a[i] for i in range(3)):
        flag = '  <-- SHRANK'
    print('  %s  %8d %8d %5d -> %8d %8d %5d %+d%+d%+d%s' % (k, a[0], a[1], a[2], b[0], b[1], b[2],
                                                             b[0] - a[0], b[1] - a[1], b[2] - a[2], flag))
lost = [k for k in OB if k not in NB]
print('months dropped entirely: %s' % (lost,))


def byd(R):
    d = {}
    for r in R['rows']:
        z = d.setdefault(r['ed'], [0, 0, 0])
        z[0] += r.get('f', 0) or 0
        z[1] += r.get('o', 0) or 0
        z[2] += r.get('m', 0) or 0
    return d


OD, ND = byd(o), byd(n)
print('ESUP district shrink list: %s' % ([k for k in OD if any(ND.get(k, [0, 0, 0])[i] < OD[k][i] for i in range(3))],))
print('districts in HEAD: %d, now: %d; new districts: %s' % (len(OD), len(ND), sorted(set(ND) - set(OD))))

# indicators: HEAD vs now, one tally per indicator key
OI, NI = {}, {}
for r in o['rows']:
    for k, q in (r.get('i') or {}).items():
        z = OI.setdefault(k, [0, 0])
        z[0] += q[0]
        z[1] += q[1]
for r in n['rows']:
    for k, q in (r.get('i') or {}).items():
        z = NI.setdefault(k, [0, 0])
        z[0] += q[0]
        z[1] += q[1]
print('indicator   HEAD y/n        now y/n         denom delta')
for k in sorted(set(list(OI) + list(NI))):
    a, b = OI.get(k, [0, 0]), NI.get(k, [0, 0])
    print('  %-8s %7d/%-8d %7d/%-8d %+d' % (k, a[0], a[1], b[0], b[1], b[1] - a[1]))

E, F = const_json(old_txt, 'ERCA'), const_json(new_txt, 'ERCA')
print('')
print('ERCA HEAD: from=%s to=%s rows=%d u=%s um=%s mos=%d' % (E.get('from'), E.get('to'), len(E['rows']),
                                                              len(E.get('u') or []), len(E.get('um') or []), len(E.get('mos') or [])))
print('ERCA now : from=%s to=%s rows=%d u=%d um=%d mos=%d' % (F.get('from'), F.get('to'), len(F['rows']),
                                                              len(F.get('u') or []), len(F.get('um') or []), len(F.get('mos') or [])))
OER, NER = {}, {}
for r in E['rows']:
    z = OER.setdefault(r['mo'], [0, 0])
    z[0] += r['v']
    z[1] += r['k']
for r in F['rows']:
    z = NER.setdefault(r['mo'], [0, 0])
    z[0] += r['v']
    z[1] += r['k']
print('ERCA month  HEAD v/k           now v/k            delta')
for k in sorted(set(list(OER) + list(NER))):
    a, b = OER.get(k, [0, 0]), NER.get(k, [0, 0])
    print('  %s %8d %9d -> %8d %9d %+d %+d%s' % (k, a[0], a[1], b[0], b[1], b[0] - a[0], b[1] - a[1],
                                                 '  <-- SHRANK' if b[0] < a[0] or b[1] < a[1] else ''))
print('')
zr = {}
for a in F['um']:
    mo = (F.get('mos') or [])[a[0]]
    if a[3] == 0:
        zr[mo] = zr.get(mo, 0) + 1
print('um rows with children checked = 0, by month: %s' % dict(sorted(zr.items(), key=lambda x: -x[1])[:8]))
print('um rows total=%d; distinct (month, u index)=%d' % (
    len(F['um']), len({(a[0], a[1]) for a in F['um']})))
print('HEAD ERCA had a u grain: %s (len %s) / um: %s' % ('u' in E, len(E.get('u') or []), len(E.get('um') or [])))
print('HEAD ERCA keys %s' % sorted(E.keys()))
print('now  ERCA keys %s' % sorted(F.keys()))
