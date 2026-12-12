# -*- coding: utf-8 -*-
"""Inject the 2026-12-12 MPQA/MPQAH/TRIG payloads into all four variants.

Built by out/_mkmpqa_1212.py from the signed-in portal reads and the UC-wise
export. push_master runs after this and proves the internal variant still equals
preview + own payloads.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dashpatch
import srcutil

cfg = srcutil.load_sources()
M = json.load(open(os.path.join(HERE, 'out', 'mpqa_1212.json'), encoding='utf-8'))
H = json.load(open(os.path.join(HERE, 'out', 'mpqah_1212.json'), encoding='utf-8'))
T = json.load(open(os.path.join(HERE, 'out', 'trig_1212.json'), encoding='utf-8'))

assert M['asof'] == '2026-12-12' and M['tot'] == [475, 469, 414, 48, 7]
assert M['d']['WAZIR-S Lower'] == [20, 20, 12, 6, 2]
assert H['asof'] == '2026-12-12' and H['r'][0]['a'] == '2026-12-12'
assert H['r'][0]['t'] == M['tot'] and H['r'][0]['d'] == M['d']
assert H['r'][0]['u']['36701002'] == [0, 92.34]
assert T['asof'] == '2026-12-12' and T['u'] == 74
assert [t['tot'] for t in T['t']] == [[48, 7, 55, 55], [329, 130, 395, 379], [59, 61, 120, 0]]

_, vs = dashpatch.load_variants(cfg)
for v in vs:
    dashpatch.assert_crlf(v)
    old = json.loads(dashpatch.get_payload(v.text, 'MPQA'))
    assert old['asof'] == '2026-12-11', (v.rel, old['asof'])
    for name, obj, stamp in (('MPQA', M, '2026-12-12'), ('MPQAH', H, '2026-12-12'),
                             ('TRIG', T, '2026-12-12')):
        assert dashpatch.swap_payload(v, name, srcutil.dumps(obj)), (v.rel, name)
        assert json.loads(dashpatch.get_payload(v.text, name))['asof'] == stamp, (v.rel, name)
    dashpatch.assert_crlf(v)

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_mpqa_trig_1212')
