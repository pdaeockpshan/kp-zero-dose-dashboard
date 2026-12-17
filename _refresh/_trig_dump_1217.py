# -*- coding: utf-8 -*-
"""Print the embedded const TRIG in full, plus the 16-Dec raw capture, for the 17-Dec diff.

Aggregate district counts only - the payload holds no UC or person identity values.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import dashpatch as dp

s = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
T = json.loads(dp.get_payload(s, 'TRIG'))
print('asof %s  day %s' % (T['asof'], T['day']))
print('src  %s' % T['src'])
print('scope %s' % T['scopeNote'])
print('note %s' % T['note'])
for t in T['t']:
    print('===== %s | %s | camp %s' % (t['id'], t['l'], t.get('camp')))
    print('  rule  %s' % t.get('rule'))
    print('  cols  %s' % t['cols'])
    print('  tot   %s' % t['tot'])
    print('  other %s' % {k: v for k, v in t.items()
                          if k not in ('id', 'l', 'camp', 'rule', 'cols', 'tot', 'd')})
    print('  dists %d' % len(t['d']))
    for name, row in sorted(t['d'].items()):
        print('    %-14s %s' % (name, row))

raw = json.loads(io.open(os.path.join(HERE, '_trig_raw_1216.json'), encoding='utf-8').read())
print('== 16-Dec raw: day %s uc %s reval %s portalTot %s' % (raw['day'], raw['uc'], raw['reval'], raw['portalTot']))
