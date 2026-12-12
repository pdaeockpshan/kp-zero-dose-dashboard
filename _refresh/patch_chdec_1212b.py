# -*- coding: utf-8 -*-
"""Follow-up to patch_chdec_1212: the coverage-only campaign's empty UC table
says why it is empty, and the district caption explains a 0.0% row."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dashpatch
import srcutil

cfg = srcutil.load_sources()

REPL = [
    (" drawTable('tCH',colsU,U,'sm',-1,null,chUTot);",
     " drawTable('tCH',colsU,U,'sm',-1,only?'NID DEC 2026 has no UC rows yet \\u2014 the UC-wise campaign export has not landed':null,chUTot);",
     'uc empty'),
    ("so the missed-child and monitoring columns stay blank.';",
     "so the missed-child and monitoring columns stay blank. A 0.0% row is a district that has not filed a vaccination figure yet, not measured zero coverage.';",
     'zero caveat'),
]

_, vs = dashpatch.load_variants(cfg)
for v in vs:
    dashpatch.assert_crlf(v)
    for old, new, label in REPL:
        v.require(v.text.count(old) == 1, 'anchor %s (count %d)' % (label, v.text.count(old)))
        v.text = v.text.replace(old, new, 1)
    dashpatch.assert_crlf(v)

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_chdec_1212b')
