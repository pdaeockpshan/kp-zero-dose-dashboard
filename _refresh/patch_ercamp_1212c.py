# -*- coding: utf-8 -*-
"""Drop the doubled "EOC portal" in the Evening review hint."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dashpatch
import srcutil

cfg = srcutil.load_sources()

_, vs = dashpatch.load_variants(cfg)
for v in vs:
    dashpatch.assert_crlf(v)
    v.require(v.text.count("erFeedLine().replace(/^EOC portal /,'')") == 0, 'already patched')
    a = "'<b>EOC portal snapshot</b> \\u00b7 '+erFeedLine()+' \\u00b7 portal-reported running total.'"
    v.require(v.text.count(a) == 1, 'portal hint anchor')
    v.text = v.text.replace(a, "'<b>EOC portal snapshot</b> \\u00b7 '+erFeedLine().replace(/^EOC portal /,'')+' \\u00b7 portal-reported running total.'", 1)
    dashpatch.assert_crlf(v)
    assert v.text.count("erFeedLine().replace(/^EOC portal /,'')") == 1

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_ercamp_1212c')
