# -*- coding: utf-8 -*-
"""Follow-ups for the Evening review campaign picker:
- compute the daily target from tg / days (the campaign scopes carry no dt)
- stop the hint printing "Coverage feed" twice
"""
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
    v.require(v.text.count('const dt=o.tg/(o.dy||1)') == 0, 'already patched')

    a = '  const c=erCum(o.i),t=erDay(o.i,ERD),exp=Math.min(o.tg,o.dt*ERD);'
    v.require(v.text.count(a) == 1, 'erRows dt anchor')
    v.text = v.text.replace(a, '  const c=erCum(o.i),t=erDay(o.i,ERD),dt=o.tg/(o.dy||1),exp=Math.min(o.tg,dt*ERD);', 1)

    a = '  return Object.assign({},o,{td:t?t[0]:0,'
    v.require(v.text.count(a) == 1, 'erRows return anchor')
    v.text = v.text.replace(a, '  return Object.assign({},o,{dt:dt,td:t?t[0]:0,', 1)

    a = "'<br><b>'+(ERCUR.feed?'Coverage feed':'EOC portal snapshot')+'</b> \\u00b7 '+erFeedLine()+(ERCUR.feed?' \\u2014 a cumulative district figure, not a daily split.':' \\u00b7 portal-reported running total.')"
    v.require(v.text.count(a) == 1, 'hint feed anchor')
    v.text = v.text.replace(a, "'<br>'+(ERCUR.feed?erFeedLine()+' \\u2014 a cumulative district figure, not a daily split.':'<b>EOC portal snapshot</b> \\u00b7 '+erFeedLine()+' \\u00b7 portal-reported running total.')", 1)

    dashpatch.assert_crlf(v)
    assert v.text.count('dt=o.tg/(o.dy||1)') == 1
    assert v.text.count('{dt:dt,td:') == 1

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_ercamp_1212b')
