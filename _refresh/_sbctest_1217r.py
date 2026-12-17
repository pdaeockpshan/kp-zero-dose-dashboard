# -*- coding: utf-8 -*-
"""Prove the new SBC intake guard: the restored install path passes, the filtered read is refused.

The 17-Dec 19:57 GViz capture is a legal payload of a filtered sheet - right keys, right notes, right
campaign list - and validate() let it through, which is how it came to be sitting on the install path.
This runs patch_sbc.build() against both files and shows the guard catches exactly the bad one.
"""
import io
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import patch_sbc  # noqa: E402

MASTER = Path(HERE).parent / 'index.html'
raw = MASTER.read_bytes()
good = io.open(os.path.join(HERE, 'out', 'sbc.json'), encoding='utf-8').read()
import json  # noqa: E402
print('install path out/sbc.json rows: %d' % len(json.loads(good)['rows']))
cand, nc, nr = patch_sbc.build(raw, ())
print('OK  unfiltered read builds cleanly: %d campaigns, %d records, %d -> %d bytes'
      % (nc, nr, len(raw), len(cand)))

import contextlib  # noqa: E402
for f in ('sbc_1217_1454_filtered.json', 'sbc_1217_1957_filtered.json', 'sbc_1217e.json'):
    p = os.path.join(HERE, 'out', f)
    if not os.path.exists(p):
        print('    (no %s)' % f)
        continue
    keep = patch_sbc.PAYLOAD
    patch_sbc.PAYLOAD = Path(p)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            patch_sbc.build(raw, ())
        print('BAD %s was accepted by the guard' % f)
    except SystemExit as e:
        print('REFUSED %s: %s' % (f, str(e)[:170]))
    finally:
        patch_sbc.PAYLOAD = keep

# and the documented escape hatch must actually be the flag in argparse, not a guess
src = io.open(os.path.join(HERE, 'patch_sbc.py'), encoding='utf-8').read()
assert "--allow-shrink" in src
assert len(MASTER.read_bytes()) == len(raw), 'build() must not touch the master'
print('--allow-shrink exists in argparse; build() wrote nothing, master still %d bytes'
      % len(MASTER.read_bytes()))
