# -*- coding: utf-8 -*-
"""Syntax-check every inline script block of the patched master, block by block.

Blocks are checked separately because the single-file app repeats top-level helper names across
<script> tags; joining them would report redeclarations that the browser never sees.
"""
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
NODE = r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\0.4.8\Qoder.exe'
OUT = os.path.join(HERE, 'out')

s = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', s, re.S)
print('inline script blocks', len(blocks), '| chars', sum(len(b) for b in blocks))
env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
bad = 0
for i, b in enumerate(blocks, 1):
    p = os.path.join(OUT, '_block_%d.js' % i)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(b)
    r = subprocess.run([NODE, '--check', p], env=env, capture_output=True, text=True)
    if r.returncode:
        bad += 1
        print('BLOCK %d FAILED (%d chars)\n%s' % (i, len(b), (r.stderr or '')[:1200]))
    else:
        print('   block %2d ok (%d chars)' % (i, len(b)))
for p in os.listdir(OUT):
    if re.match(r'_block_\d+\.js$', p):
        os.remove(os.path.join(OUT, p))

# Re-parse the payloads that were rewritten and restate the register totals from the file.
sys.path.insert(0, HERE)
import dashpatch as dp
VAL = json.loads(dp.get_payload(s, 'VAL'))
VCAMP = json.loads(dp.get_payload(s, 'VCAMP'))
VCH = json.loads(dp.get_payload(s, 'VCH'))
VUC = json.loads(dp.get_payload(s, 'VUC'))
tot = sum(r['n'] for r in VAL)
print('VAL rows %d children %d | confirmed %.1f%% | VCH %d | VUC %d | VCAMP %d rows'
      % (len(VAL), tot, 100.0 * sum(r['vy'] for r in VAL) / tot, len(VCH), len(VUC), len(VCAMP)))
assert sum(x['n'] for x in VCAMP) == tot, 'VCAMP children do not sum to the register'
print('NODE CHECK %s' % ('OK' if not bad else 'FAILED'))
sys.exit(1 if bad else 0)
