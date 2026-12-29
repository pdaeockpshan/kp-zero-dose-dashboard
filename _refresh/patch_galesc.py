"""Make the gallery's Escape guard read the lightbox state before the lightbox changes it.

_refresh/patch_gallery.py installed this keydown listener on document in the bubble phase, and the
home-photograph lightbox (#hpLb) registers its own Escape listener on document earlier, at boot:

    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !lb.hidden) close(); });

Both fire for one keypress in registration order, so the lightbox closes itself first and the
gallery's `if (lb && !lb.hidden) return;` test then reads true-hidden and closes too - one Escape
dismissed both layers instead of only the enlarged photograph. Registering the gallery listener in
the capture phase runs it on the way down, while #hpLb is still open, so it bails as intended and
the bubbling pass still reaches the lightbox handler.

The two-line anchor is the last statement of the galScript block and appears once.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_galesc.html'
OLD = "if(lb&&!lb.hidden)return;\r\n  close();});"
NEW = "if(lb&&!lb.hidden)return;\r\n  close();},{capture:true});"


def build(txt):
    if NEW in txt:
        raise SystemExit('already patched')
    if '\r\n' not in txt:
        raise SystemExit('master is not CRLF - this script assumes the worktree form')
    if txt.count(OLD) != 1:
        raise SystemExit('anchor count=%d (want 1)' % txt.count(OLD))
    if txt.count('<script id="galScript">') != 1:
        raise SystemExit('galScript block missing or duplicated')
    return txt.replace(OLD, NEW, 1)


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    assert payload.count(b'},{capture:true});') == 1
    assert b"if(lb&&!lb.hidden)return;" in payload
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.escTmp'
    with open(tmp, 'wb') as fh:
        fh.write(payload)
    if hashlib.md5(open(tmp, 'rb').read()).hexdigest() != hashlib.md5(payload).hexdigest():
        raise SystemExit('temp write mismatch - original left untouched')
    print('size %d -> %d delta %+d' % (len(raw), len(payload), len(payload) - len(raw)))
    if '--apply' in sys.argv:
        shutil.copyfile(TARGET, BACKUP)
        os.replace(tmp, TARGET)
        print('APPLIED md5 %s -> %s' % (before[:10], hashlib.md5(payload).hexdigest()[:10]))
    else:
        os.remove(tmp)
        print('DRY-RUN only')


if __name__ == '__main__':
    main()
