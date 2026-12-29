"""Give the current top-nav module its lit icon.

_refresh/patch_tncolor.py styled `.tnb.on .ti`, copied from tnStyle's own `.tnb.on` rules. At runtime
the bar never carries that: the live classes are `tnb act` on the module you are in and `tnb tnall` on
the All chip, while `.on` belongs to the sheet tabs inside each module (`.tnsheet .tab` has one `.on`
of 54). So the strongest colour state - the three-stop gradient and the full ring - applied to nothing.

Both selectors are kept: `.on` still covers a group trigger when tnStyle's expanded state is used, and
`.act` is what actually marks the current module today. The parallel `.tnsheet .tab.on .ti` rules need
no change - that component really does use `.on`.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_tnact.html'
PAIRS = [
    ('.tnb.on .ti{background:linear-gradient(', '.tnb.on .ti,.tnb.act .ti{background:linear-gradient('),
    ('.tnb.on .ti::after{opacity:.9', '.tnb.on .ti::after,.tnb.act .ti::after{opacity:.9'),
]


def build(txt):
    if '.tnb.act .ti' in txt:
        raise SystemExit('already patched')
    if 'id="tnColor"' not in txt:
        raise SystemExit('tnColor block is not installed yet')
    if '\r\n' not in txt:
        raise SystemExit('master is not CRLF - this script assumes the worktree form')
    for old, new in PAIRS:
        if txt.count(old) != 1:
            raise SystemExit('anchor %r count=%d (want 1)' % (old, txt.count(old)))
        if txt.count(new) != 0:
            raise SystemExit('replacement %r already present' % new)
    out = txt
    for old, new in PAIRS:
        out = out.replace(old, new, 1)
    if out.count('.tnb.act .ti') != 2:
        raise SystemExit('.tnb.act .ti installed %d times (want 2)' % out.count('.tnb.act .ti'))
    # tnStyle owns one of the three document-wide .tnb.on .ti selectors, so only the count is checked.
    if out.count('.tnb.on .ti') != txt.count('.tnb.on .ti'):
        raise SystemExit('the .on selector changed shape')
    return out


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.actTmp'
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
