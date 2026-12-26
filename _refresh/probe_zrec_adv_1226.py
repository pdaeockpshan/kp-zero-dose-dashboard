import json, sys

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
S = open(P, encoding='utf-8').read()


def const_json(name):
    import re
    m = re.search(r'const\s+%s\s*=' % name, S)
    if not m:
        raise SystemExit('const %s not found' % name)
    i = m.start()
    j = S.index('{', i)
    d = 0
    k = j
    in_str = False
    esc = False
    while True:
        c = S[k]
        if in_str:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == '{':
                d += 1
            elif c == '}':
                d -= 1
                if d == 0:
                    break
        k += 1
    return json.loads(S[j:k + 1])


ADV = const_json('ADV')
NDZD = const_json('NDZD')

print('NDZD label', NDZD['label'], 'day', NDZD['day'], 'read', NDZD.get('read'), 'asof', NDZD['asof'])
print('ADV campaigns', len(ADV['c']), 'last3', [c['n'] for c in ADV['c'][-3:]])

# Per-campaign recorded / covered roll-up exactly as hmAdvDist computes it.
ds = ADV['ds']
u = ADV['u']
rows_by_ci = {i: r for i, r in enumerate(ADV['r'])}
out = []
for ci, c in enumerate(ADV['c']):
    g = {}
    for x in ADV['r'][ci]:
        d = ds[u[x[0]][0]]
        if not d:
            continue
        t = g.setdefault(d, {'r': 0, 'c': 0, 'u': 0, 'rn': 0, 'un': 0, 'f': 0})
        if x[2] is not None:
            t['c'] += x[2]
            t['r'] += x[1] or 0
            t['u'] += 1
        if x[1] is not None or x[2] is not None:
            t['rn'] += x[1] or 0
            t['un'] += 1
            if x[1]:
                t['f'] += 1
    rec = sum(t['rn'] for t in g.values())
    cov = sum(t['c'] for t in g.values())
    covu = sum(t['u'] for t in g.values())
    filedu = sum(t['f'] for t in g.values())
    out.append((ci, c['n'], c['y'], rec, cov, len(g), covu, filedu, sum(t['un'] for t in g.values())))

print('%-4s %-22s %-6s %10s %10s %4s %6s %6s %6s' % ('idx', 'campaign', 'year', 'recorded', 'covered', 'dist', 'covUC', 'filedUC', 'nonNullUC'))
for row in out:
    print('%-4d %-22s %-6s %10s %10s %4d %6d %6d %6d' % (row[0], row[1][:22], row[2], row[3], row[4], row[5], row[6], row[7], row[8]))
