# -*- coding: utf-8 -*-
"""Extract the inline scripts from the patched-in-memory master and syntax-check them."""
import io, json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_zr_cascade_map as P
import dashpatch as dp
import srcutil

cfg, vs = dp.load_variants()
teo = json.load(io.open(srcutil.outp('out', 'kpte.json'), encoding='utf-8'))
payload = srcutil.dumps(teo)
v = [x for x in vs if x.rel == 'index.html'][0]
P.apply(v, payload)
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', v.text, re.S)
js = '\n;\n'.join(blocks)
out = srcutil.outp('out', '_patched_inline.js')
io.open(out, 'w', encoding='utf-8', newline='\n').write(js)
print('blocks', len(blocks), 'chars', len(js))
