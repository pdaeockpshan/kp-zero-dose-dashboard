# Diff the fresh (17-Dec) special approved transit read against the embedded payload.
# Both reads carry 560 spot rows; the page follows the tab exactly, so a row that left the tab
# leaves the payload too. This prints what moved per day and per row before anything is patched.
import io
import json
import sys

PREV = r'C:/Users/HD/Documents/kp-zero-dose-dashboard/_refresh/out/ctran.json'
NEW = r'C:/Users/HD/Documents/kp-zero-dose-dashboard/_refresh/out/ctran_1217.json'

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

a = json.load(io.open(PREV, encoding='utf-8'))
b = json.load(io.open(NEW, encoding='utf-8'))
print('read %s (%d spots, filed %d) -> %s (%d spots, filed %d)'
      % (a['read'], len(a['spots']), a['filed'], b['read'], len(b['spots']), b['filed']))
assert a['reg'] == b['reg'], 'approved-teams register moved: %r' % [
    (x, y) for x, y in zip(a['reg'], b['reg']) if x != y]
print('register identical: %d lines, %d teams, %d members'
      % (len(b['reg']), sum(x[1] for x in b['reg']), sum(x[2] for x in b['reg'])))

key = lambda r: (r[0], r[3], r[2])
ka, kb = [key(r) for r in a['spots']], [key(r) for r in b['spots']]
print('row order identical:', ka == kb)
if ka != kb:
    print('  only in the 16-Dec read:', [x for x in ka if x not in kb][:10])
    print('  only in the 17-Dec read:', [x for x in kb if x not in ka][:10])

# 29 of the 560 rows repeat a (district, UC code, spot) identity, so an identity-keyed dict would
# pair a row with another district-mate's figures. The tab's order is unchanged, so compare position.
assert ka == kb, 'row identity order moved'
cell = lambda d, i: d[i] if i < len(d) else None
moved = []
for ra, rb in zip(a['spots'], b['spots']):
    old, new = ra[6], rb[6]
    if any(cell(old, i) != cell(new, i) for i in range(max(len(old), len(new)))):
        moved.append(((ra[0], ra[3]), old, new, (ra[4], ra[5]), (rb[4], rb[5])))
print('rows whose day array changed:', len(moved))
for k, o, n, oa, ob in moved:
    print('  %-14s %-28s %r -> %r  (teams %r -> %r)' % (k[0], k[1][:28], o, n, oa[1], ob[1]))

day = lambda p, i: (sum(1 for r in p['spots'] if i < len(r[6]) and r[6][i] is not None),
                    sum((r[6][i] if i < len(r[6]) else 0) or 0 for r in p['spots']))
print('day  embedded        fresh           delta')
for i in range(5):
    x, y = day(a, i), day(b, i)
    print('  D%d  %3d spots %6d  %3d spots %6d  %+d spots %+d children'
          % (i + 1, x[0], x[1], y[0], y[1], y[0] - x[0], y[1] - x[1]))
assert [day(b, i) for i in range(5)] == [(d['spots'], d['children']) for d in b['days']], \
    'extractor day tally != its own days block'
print('filed children %d -> %d (%+d)' % (a['filed'], b['filed'], b['filed'] - a['filed']))
print('filed spots  %d -> %d' % (sum(1 for r in a['spots'] if r[6]), sum(1 for r in b['spots'] if r[6])))
print('distinct spot identities %d -> %d' % (len(set(ka)), len(set(kb))))
print('audit embedded', a['audit'])
print('audit fresh   ', b['audit'])
print('new src', b['src'])
