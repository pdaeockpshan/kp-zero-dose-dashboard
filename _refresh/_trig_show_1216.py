# -*- coding: utf-8 -*-
"""Print the published const TRIG shape so the 16-Dec cache reuses its fields verbatim."""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch as dp

s = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
raw = dp.get_payload(s, 'TRIG')
t = json.loads(raw)
print('raw chars', len(raw))
print('top keys', list(t.keys()))
for k in ('src', 'asof', 'day', 'u', 'scopeNote', 'note'):
    if k in t:
        print('%-10s %s' % (k, t[k]))
for x in t['t']:
    print('--- %s keys %s' % (x['id'], list(x.keys())))
    for k in ('l', 'camp', 'rule', 'cols', 'tot'):
        print('    %-6s %r' % (k, x[k]))
    print('    districts %d' % len(x['d']))
