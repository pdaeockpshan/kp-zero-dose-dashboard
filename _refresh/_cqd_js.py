# -*- coding: utf-8 -*-
"""Split the master's inline <script> blocks into files so each can be syntax-checked."""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = 'C:/Users/HD/Documents/kp-zero-dose-dashboard'
OUT = os.path.join(HERE, '_jsblk')
if not os.path.isdir(OUT):
    os.makedirs(OUT)
text = io.open(REPO + '/index.html', encoding='utf-8', newline='').read()
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', text, re.S)
for i, b in enumerate(blocks, 1):
    if not b.strip():
        continue
    io.open(os.path.join(OUT, 'blk_%02d.js' % i), 'w', encoding='utf-8', newline='\n').write(b)
print('blocks', len(blocks), 'written', len(os.listdir(OUT)))
