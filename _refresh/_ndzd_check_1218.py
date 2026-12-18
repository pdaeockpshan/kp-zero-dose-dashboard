# -*- coding: utf-8 -*-
"""Re-run the 18-Dec zero-dose install gates against the file on disk.

main() refuses to run twice ("this round is already installed"), so the post-write proof has to live
somewhere else.  This imports the patch module, reads index.html as written, and calls the same
landed()/STALE/count assertions main() would have run before saving - nothing is written here.
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _ndzd_1218 as P  # noqa: E402

s = io.open(P.INDEX, encoding='utf-8', newline='').read()
P.pure_crlf(s)
ci = P.landed(s)
print('landed() ok - ADV campaign index %d' % ci)

for phrase in P.STALE:
    assert phrase not in s, 'a one-read claim survived: ' + phrase
assert s.count(P.PREV_READ) == P.WANT_PREV, (s.count(P.PREV_READ), P.WANT_PREV)
assert s.count(P.READ) == P.WANT_READ, (s.count(P.READ), P.WANT_READ)
assert s.count(P.ISO_OLD_READ) == P.WANT_ISO_OLD
assert s.count('carrying ' + P.P) == P.WANT_CARRY
assert s.count(P.C + ' children') == P.WANT_CHILD
assert 'NID Dec 2026 (export ' not in s and "(export '+ADV.asof)" not in s
print('stale-phrase + count gates ok - %s names the old read %d times, the new one %d'
      % ('', s.count(P.PREV_READ), s.count(P.READ)))


def syntax():
    """node --check every inline script block that the patch touched.

    The shell PATH has no node, so this uses the Qoder-bundled Electron binary as node.
    """
    node = r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\0.4.8\Qoder.exe'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', s, re.S)
    assert len(blocks) >= 3, len(blocks)
    tmp = os.path.join(tempfile.gettempdir(), 'ndzd1218_%d.js' % os.getpid())
    for n, b in enumerate(blocks):
        if 'decZdNote' not in b and 'NDZD' not in b:
            continue
        io.open(tmp, 'w', encoding='utf-8', newline='\n').write(b)
        r = subprocess.run([node, '--check', tmp], capture_output=True, text=True, env=env)
        assert r.returncode == 0, 'block %d (%d chars) fails node --check:\n%s' % (n, len(b), r.stderr[:2000])
        print('block %d  %9d chars  node --check ok' % (n, len(b)))
    os.remove(tmp)


syntax()

nz = json.loads(P.dashpatch.get_payload(s, 'NDZD'))
top = sorted(((x[1], x[2], x[3]) for x in nz['r']), reverse=True)[:5]
adv = json.loads(P.dashpatch.get_payload(s, 'ADV'))
u = adv['u']
print('recorded top 5 UC (recorded, ucCode, covered):')
for rec, code, cov in top:
    print('  %s %8s  recorded %6s  covered %s' % (adv['ds'][u[next(i for i, x in enumerate(nz['r']) if x[2] == code)][0]],
                                                  code, format(rec, ','), cov or '-'))
print('\nmaster holds alone: no push_master.py, no commit, no push')
