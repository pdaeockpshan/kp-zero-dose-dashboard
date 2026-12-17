"""Gate the four synced builds after the 17-Dec 22:19 SBC install: bytes, CRLF, stamp, payload, UI anchors, JS syntax.

The trio must be byte-identical and the internal build may differ only by the payload sizes it is known to
carry. Anchor counts are here because this round's hazard was a patch route deleting hand-built SBC UI, and
a payload check alone would not have seen it.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
NODE = r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\0.4.8\Qoder.exe'
VARIANTS = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']
ANCHORS = ['window.SBCAGG', 'sbcDeckData', 'const hsSbc=stats', 'hhSBCa', "id='bSBC'", 'data-sbc-view="register"',
           'id="p-sbc"', 'Still Leftover', 'Final Still missed']
env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
fails = []

for name in VARIANTS:
    path = os.path.join(REPO, name)
    raw = io.open(path, 'rb').read()
    text = raw.decode('utf-8')
    crlf = text.count('\r\n')
    pure = crlf == text.count('\n') == text.count('\r')
    sbc = json.loads(dashpatch.get_payload(text, 'SBC'))
    stamp = re.findall(r'Updated \d\d-\w\w\w-\d{4} \d\d:\d\d', text)
    counts = {a: text.count(a) for a in ANCHORS}
    print('%-38s %10d B md5 %s CRLF %d pure %s' % (name, len(raw), hashlib.md5(raw).hexdigest()[:12], crlf, pure))
    print('   SBC read %s rows %d campaigns %d | stamps %s' % (sbc['read'], len(sbc['rows']), len(sbc['campaigns']), sorted(set(stamp))))
    print('   anchors %s' % counts)
    if not pure:
        fails.append('%s not pure CRLF' % name)
    if sbc['read'] != '2026-12-17T22:19:02+05:00' or len(sbc['rows']) != 3145 or len(sbc['campaigns']) != 27:
        fails.append('%s carries the wrong SBC read' % name)
    if len(set(stamp)) != 1:
        fails.append('%s has split stamps %s' % (name, sorted(set(stamp))))
    if counts['window.SBCAGG'] < 2 or counts['const hsSbc=stats'] < 1 or counts['hhSBCa'] < 4:
        fails.append('%s lost hand-built SBC UI' % name)
    blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', text, re.S)
    bad = 0
    for i, b in enumerate(blocks, 1):
        tmp = os.path.join(HERE, 'out', '_gate_%s_%d.js' % (re.sub(r'\W+', '_', name), i))
        io.open(tmp, 'w', encoding='utf-8', newline='\n').write(b)
        r = subprocess.run([NODE, '--check', tmp], capture_output=True, text=True, env=env)
        if r.returncode:
            bad += 1
            print('   BLOCK %d FAIL %s' % (i, r.stderr.strip().splitlines()[:3]))
        os.remove(tmp)
    print('   inline blocks %d, syntax failures %d' % (len(blocks), bad))
    if bad:
        fails.append('%s JS blocks failed' % name)

trio = [hashlib.md5(io.open(os.path.join(REPO, v), 'rb').read()).hexdigest() for v in VARIANTS[:3]]
if len(set(trio)) != 1:
    fails.append('the public trio is not byte-identical')
print('\ntrio identical: %s' % (len(set(trio)) == 1))
print('version.txt: %s' % io.open(os.path.join(REPO, 'version.txt'), encoding='utf-8').read().strip().splitlines()[-1])
print('FAILS: %s' % (fails or 'none'))
