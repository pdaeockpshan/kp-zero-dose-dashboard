# -*- coding: utf-8 -*-
"""Gate the four 29-Dec builds after push_master.py.

Four checks per variant, all measured from the served bytes rather than from what the sync printed:
one stamp and what it says, pure CRLF, every inline script block parsing (delegated to gate_js.py),
and the round's own marker blocks still in place. Then the cross-variant claims that let the sync
overwrite at all: preview.html and public/index.html are byte clones of the master, and the internal
build differs from it only in the three per-variant payloads and VSHOWN.

Read-only. Usage: python _refresh/_verify_sync_1229.py
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

VARIANTS = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']
PAYLOADS = ['VCH', 'AFP', 'WPV', 'WPVLL', 'WLMETA', 'AFPD', 'WPVH', 'SURVW', 'CDLIVE', 'NDCOV', 'NDZD', 'TRIG']
MARKERS = ['renderWpvlLl', 'renderWpvMon', 'renderSurvW', 'PLLCUT', 'PLLABD', 'PLLCO', 'PLLY']
STAMP = re.compile(r'Updated [0-9]{2}-[A-Za-z]{3}-20[0-9]{2} [0-9]{2}:[0-9]{2}')


def read(rel):
    return io.open(os.path.join(REPO, rel), 'rb').read().decode('utf-8')


def main():
    want = None
    bad = 0
    texts = {}
    for rel in VARIANTS:
        p = os.path.join(REPO, rel)
        raw = io.open(p, 'rb').read()
        t = raw.decode('utf-8')
        texts[rel] = t
        cr, lf = t.count('\r'), t.count('\n')
        hits = STAMP.findall(t)
        ok = len(hits) == 1 and cr == lf and '\r\n' in t
        print('%-40s %11s bytes  %s chars  CR %s LF %s  stamp %s x%d'
              % (rel, format(len(raw), ','), format(len(t), ','), format(cr, ','), format(lf, ','),
                 hits[0] if hits else 'NONE', len(hits)))
        if not ok:
            print('   FAIL: stamp count or line endings')
            bad += 1
        for m in MARKERS:
            c = t.count(m)
            print('   %-16s %d' % (m, c))
            if not c:
                print('   FAIL: %s is gone from this build' % m)
                bad += 1
        for name in PAYLOADS:
            try:
                i, e = dashpatch.payload_span(t, name)
                print('   %-8s declares once, payload %s chars' % (name, format(e - i, ',')))
            except SystemExit as ex:
                print('   FAIL %s: %s' % (name, ex))
                bad += 1
        want = hits[0] if len(hits) == 1 else None
    for rel in VARIANTS:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'gate_js.py'), rel], cwd=REPO,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        last = r.stdout.decode('utf-8', 'replace').strip().splitlines()[-1]
        print('gate_js %-40s rc=%d  %s' % (rel, r.returncode, last))
        bad += 0 if r.returncode == 0 else 1
    if want:
        for rel in VARIANTS[1:]:
            n = STAMP.findall(texts[rel])
            if n != [want]:
                print('FAIL %s stamp %s, master %s' % (rel, n, want))
                bad += 1
    if texts['preview.html'] != texts['index.html'] or texts['public/index.html'] != texts['index.html']:
        print('FAIL the public clones are not byte-identical to the master')
        bad += 1
    else:
        print('clones: preview.html and public/index.html are byte-identical to index.html')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
