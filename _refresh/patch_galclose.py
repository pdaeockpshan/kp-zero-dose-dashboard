"""Dismiss the enlarged photograph when the Pictorial view dialog closes.

The gallery and the home-photograph lightbox (#hpLb) are two layers. Until now only Escape and the
lightbox's own close button could drop the top layer, so pressing the dialog's x while a photograph
was enlarged closed the grid and left the full-screen picture floating over the front page - with the
nine figures now inside the dialog, there was no strip underneath it to return to.

#hpLb's close is literally `const close=()=>{lb.hidden=true;};` in the boot block, so the dialog can
set the same property directly without reaching into an unexported function.

The anchor is the last line of galScript's close(), and appears once.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_galclose.html'
OLD = "btn.setAttribute('aria-expanded','false');btn.focus();}"
NEW = ("btn.setAttribute('aria-expanded','false');"
       "var lb=document.getElementById('hpLb');if(lb)lb.hidden=true;"
       'btn.focus();}')


def build(txt):
    if "if(lb)lb.hidden=true;" in txt:
        raise SystemExit('already patched')
    if '\r\n' not in txt:
        raise SystemExit('master is not CRLF - this script assumes the worktree form')
    if txt.count(OLD) != 1:
        raise SystemExit('anchor count=%d (want 1)' % txt.count(OLD))
    if txt.count('<script id="galScript">') != 1:
        raise SystemExit('galScript block missing or duplicated')
    out = txt.replace(OLD, NEW, 1)
    if out.count('getElementById(\'hpLb\')') != txt.count("getElementById('hpLb')") + 1:
        raise SystemExit('lightbox reference count changed unexpectedly')
    return out


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    assert b"const close=()=>{lb.hidden=true;}" in payload
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.clsTmp'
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
