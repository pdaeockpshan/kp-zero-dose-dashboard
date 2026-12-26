"""Expected figures for the campaign-driven 'Zero dose recorded' map, derived from const ADV only."""
import io, os, re, sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')
S = io.open(P, encoding='utf-8', newline='').read()


def const_json(name):
    i = S.index('const %s' % name)
    j = S.index('{', i)
    d = 0
    for k in range(j, len(S)):
        if S[k] == '{':
            d += 1
        elif S[k] == '}':
            d -= 1
            if d == 0:
                return __import__('json').loads(S[j:k + 1])
    raise ValueError(name)


ADV = const_json('ADV')
BK = lambda r: 'n' if not r else ('x' if r >= 2000 else 'h' if r >= 1000 else 'm' if r >= 500 else 'l')

for idx in [int(x) for x in sys.argv[1:]] or [43, 42]:
    c = ADV['c'][idx]
    g = {}
    for row in ADV['r'][idx]:
        d = ADV['ds'][ADV['u'][row[0]][0]]
        if not d:
            continue
        t = g.setdefault(d, [0, 0, 0])
        if row[1] is not None or row[2] is not None:
            t[0] += row[1] or 0
            t[1] += 1
            if row[1]:
                t[2] += 1
    tot = sum(v[0] for v in g.values())
    ret = sum(v[1] for v in g.values())
    fld = sum(v[2] for v in g.values())
    bands = {}
    for v in g.values():
        bands[BK(v[0])] = bands.get(BK(v[0]), 0) + 1
    print('%-2d %-24s total %7d  dist %2d  UCret %5d  filed %5d  bands %s' % (
        idx, c['n'], tot, len(g), ret, fld,
        ' '.join('%s%d' % (k, bands.get(k, 0)) for k in 'xhmln')))
    top = sorted(g.items(), key=lambda kv: -kv[1][0])[:8]
    print('    top8: ' + ', '.join('%s %s' % (k, f'{v[0]:,}') for k, v in top))
    sm = ADV['sm'].get(c['n'], {})
    print('    sm: d=%s f=%s n=%s' % (sm.get('d'), sm.get('f'), sm.get('n')))
