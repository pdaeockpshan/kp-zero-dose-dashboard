# -*- coding: utf-8 -*-
"""Inject the 2026-12-10 MPQA capture (UC-wise portal read) and its moved MPQAH round
into index.html (the master). preview/public are synced by push_master at the end of the
round, so this script touches the master only.

Pre-state: MPQA.asof 2026-12-09, 475 UC rows, tot [475,459,408,44,7]; MPQAH r[0].a 2026-12-09.
Post-state: MPQA.asof 2026-12-10, tot [475,467,412,48,7]; MPQAH r[0].a 2026-12-10, d equal.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import dashpatch
import srcutil

M2 = json.load(io.open(os.path.join(HERE, 'out', 'mpqa_1210.json'), encoding='utf-8'))
H2 = json.load(io.open(os.path.join(HERE, 'out', 'mpqah_1210.json'), encoding='utf-8'))
TOT = [475, 467, 412, 48, 7]

assert M2['asof'] == '2026-12-10' and M2['tot'] == TOT
assert len(M2['u']['r']) == 475 and len(M2['d']) == 37
assert H2['r'][0]['a'] == '2026-12-10' and H2['r'][0]['d'] == M2['d']
assert H2['r'][0]['t'] == TOT and H2['r'][0]['n'] == [37, 475]
assert H2['r'][0]['u']['36704004'] == [0, 100]
assert M2['d']['PESHAWAR'] == [54, 51, 46, 5, 0]
assert M2['d']['WAZIR-S Lower'] == [20, 19, 11, 6, 2]

P = os.path.join(REPO, 'index.html')
v = dashpatch.Variant(P, 'index.html')
dashpatch.assert_crlf(v)
m = json.loads(dashpatch.get_payload(v.text, 'MPQA'))
h = json.loads(dashpatch.get_payload(v.text, 'MPQAH'))
assert m['asof'] == '2026-12-09' and len(m['u']['r']) == 475, m['asof']
assert m['tot'] == [475, 459, 408, 44, 7], m['tot']
assert h['r'][0]['a'] == '2026-12-09', h['r'][0]['a']

before = len(v.text)
mjs, hjs = srcutil.dumps(M2), srcutil.dumps(H2)
assert dashpatch.swap_payload(v, 'MPQA', mjs), 'MPQA unchanged'
assert dashpatch.swap_payload(v, 'MPQAH', hjs), 'MPQAH unchanged'
assert json.loads(dashpatch.get_payload(v.text, 'MPQA'))['asof'] == '2026-12-10'
assert json.loads(dashpatch.get_payload(v.text, 'MPQAH'))['r'][0]['a'] == '2026-12-10'

dashpatch.assert_crlf(v)
assert '\r\n' not in v.text.replace('\r\n', ''), 'stray CR'
srcutil.write_text(P, v.text)
print('OK patch_mpqa_1210 %d -> %d chars' % (before, len(v.text)))
