# -*- coding: utf-8 -*-
"""Parse-check every inline script block of a dashboard build."""
import io
import os
import re
import subprocess
import sys

NODE = r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\0.4.8\Qoder.exe'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
SRC = sys.argv[1] if len(sys.argv) > 1 else 'index.html'

with io.open(SRC, encoding='utf-8', newline='') as fh:
    html = fh.read().replace('\r\n', '\n')

blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, re.S)
bad = 0
for i, body in enumerate(blocks):
    if not body.strip():
        continue
    p = os.path.join(OUT, '_gate_blk_%02d.js' % i)
    with io.open(p, 'w', encoding='utf-8', newline='') as fh:
        fh.write(body)
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    r = subprocess.run([NODE, '--check', p], env=env, capture_output=True, text=True)
    n = len(body)
    if r.returncode != 0:
        bad += 1
        print('FAIL block %d (%d chars)\n%s' % (i, n, (r.stderr or '').strip()[:600]))
    else:
        print('ok   block %d (%d chars)' % (i, n))
    os.remove(p)
print('%d blocks, %d failed, %d chars total'
      % (len(blocks), bad, sum(len(b) for b in blocks)))
sys.exit(1 if bad else 0)
