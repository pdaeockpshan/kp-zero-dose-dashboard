# -*- coding: utf-8 -*-
import dashpatch, srcutil

cfg = srcutil.load_sources()
cfg2, vs = dashpatch.load_variants(cfg)
new = dashpatch.pkt_stamp()
print('new stamp:', new)
old = None
for v in vs:
    o = dashpatch.get_stamp(v)
    if old is None:
        old = o
    v.require(o == old, 'stamp mismatch %s vs %s' % (o, old))
    dashpatch.set_stamp(v, new, o)
    dashpatch.assert_crlf(v)
dashpatch.write_variants(vs)
for v in vs:
    print(v.rel, 'changed' if v.changed else 'unchanged', v.changes)
