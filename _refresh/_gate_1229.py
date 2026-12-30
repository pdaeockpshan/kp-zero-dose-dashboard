# -*- coding: utf-8 -*-
"""Gate the 29-Dec round: CRLF purity, a node --check sweep of every inline block, the marker
counts the gallery/topnav/popover patches installed, and the TRIG const re-read proof.

Usage: python _refresh/_gate_1229.py [file ...]      (default: the master only)
"""
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DEC = json.JSONDecoder()
DEFAULT = ['index.html']
MARKERS = {'id="hdStyle"': 1, 'id="tnColor"': 1, 'id="galStyle"': 1, 'id="galScript"': 1,
           'id="hpGal"': 1, 'id="hpGalBtn"': 1, "photos:'": 1, 'galopen': 0,
           # count the photos, not the string "base64,": the Word-figure rasterizer installed by
           # patch_da9_1230.py carries an indexOf('base64,') in its own source, so the loose marker reads 11
           'data:image/jpeg;base64,': 10, '.tnb.on .ti': 4, '.tnb.act .ti': 2}
TRIG_TOT = {'mpqa': [48, 7, 55, 55], 'icm': [325, 106, 375, 368], 'admin': [57, 58, 115, 0],
            'mcov': [3, 3, 6, 0], 'stillna': [2, 2, 4, 0], 'stillref': [0, 1, 1, 0]}


def node_bin():
    for pat in (r'C:\Users\HD\.qoder-versions\*\Qoder.exe',
                r'C:\Users\HD\AppData\Local\.qoder-versions\*\Qoder.exe',
                r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\*\Qoder.exe'):
        for cand in sorted(glob.glob(pat)):
            if os.path.exists(cand):
                return cand
    return None


def trig(text):
    i = text.index('const TRIG = {') + len('const TRIG = ')
    while text[i].isspace():
        i += 1
    return DEC.raw_decode(text, i)[0]


def main():
    files = sys.argv[1:] or DEFAULT
    node = node_bin()
    assert node, 'no Qoder Node binary for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    tmp = os.path.join(HERE, 'tmp')
    os.makedirs(tmp, exist_ok=True)
    bad = 0
    for rel in files:
        raw = io.open(os.path.join(REPO, rel), 'rb').read()
        text = raw.decode('utf-8').replace('\r\n', '\n')
        lf = text.count('\n')
        crlf = raw.count(b'\r\n')
        print('%s  %d bytes  md5 %s  LF %d  CRLF %d' %
              (rel, len(raw), hashlib.md5(raw).hexdigest()[:10], lf, crlf))
        if lf != crlf:
            print('  FAIL mixed line endings')
            bad += 1
        bs = [m.group(1) for m in re.finditer(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', text, re.S)]
        fails = 0
        for k, b in enumerate(bs):
            p = os.path.join(tmp, '_gate_1229_%d.js' % k)
            io.open(p, 'w', encoding='utf-8', newline='\n').write(b)
            r = subprocess.run([node, '--check', p], env=env, capture_output=True, text=True)
            if r.returncode:
                print('  FAIL node --check block %d: %s' % (k, (r.stderr or '')[:600]))
                fails += 1
            os.remove(p)
        print('  blocks %d failures %d' % (len(bs), fails))
        bad += fails
        for m, want in MARKERS.items():
            got = text.count(m)
            if got != want:
                print('  FAIL marker %r count %d (want %d)' % (m, got, want))
                bad += 1
        t = trig(text)
        if t['asof'] != '2026-12-29' or t['uc'] != 472 or t['day'] != 1:
            print('  FAIL TRIG vintage %s uc %s day %s' % (t['asof'], t['uc'], t['day']))
            bad += 1
        got = {x['id']: x['tot'] for x in t['t']}
        if got != TRIG_TOT:
            print('  FAIL TRIG totals %s' % json.dumps(got))
            bad += 1
        if len(t['t']) != 6 or 'Nothing moved since the 20-Dec install' not in t['note']:
            print('  FAIL TRIG tables %d or the re-read sentence is missing' % len(t['t']))
            bad += 1
        print('  TRIG asof %s uc %s tables %d totals match' % (t['asof'], t['uc'], len(t['t'])))
    print('GATE %s' % ('PASS' if bad == 0 else 'FAIL (%d)' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
