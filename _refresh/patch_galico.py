"""Move the camera icon path from TABICO into ICO.

Applies to index.html, the master. _refresh/patch_gallery.py installed ICO.photos against the
anchor "zreg:'table'};", but that literal closes `const TABICO` (tab key -> icon *name*), not
`const ICO` (icon name -> svg path). kxInit reads `SVGI(ICO[TABICO[tab]])`, so the key landed where
no lookup goes and the gallery button and header rendered without their icon.

Two edits, one move: the path string is cut out of TABICO and pasted at the end of ICO, and the
script proves the byte-exact result by comparing the repaired TABICO region against
_refresh/_bak_index_pre_gallery.html - the file as it stood before the gallery patch ran. The
anchor for ICO's end is the closing `table` path, which appears once.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
PREVIOUS = '_refresh/_bak_index_pre_gallery.html'
BACKUP = '_refresh/_bak_index_pre_galico.html'
VALUE = ('<rect x="2.5" y="6.5" width="19" height="13.5" rx="3.2"/>'
         '<path d="M8.2 6.5 9.9 4h4.2l1.7 2.5"/><circle cx="12" cy="13.2" r="3.6"/>')
BAD_OLD = "zreg:'table',\r\n photos:'" + VALUE + "'};"
BAD_NEW = "zreg:'table'};"
ICO_OLD = 'M9 10v10"/>\'};'
ICO_NEW = 'M9 10v10"/>\',\r\n photos:\'' + VALUE + "'};"


def build(txt):
    if 'photos:\'' not in txt:
        raise SystemExit('the mis-placed photos key is not here - nothing to move')
    if '\r\n' not in txt:
        raise SystemExit('master is not CRLF - this script assumes the worktree form')
    if txt.count(BAD_OLD) != 1:
        raise SystemExit('BAD_OLD count=%d (want 1)' % txt.count(BAD_OLD))
    if txt.count(BAD_NEW) != 0:
        raise SystemExit('the key is not where the gallery patch put it')

    tabico_at = txt.index('const TABICO={')
    ico_at = txt.index('const ICO={')
    if not (ico_at < tabico_at):
        raise SystemExit('ICO/TABICO order not as expected')
    tabico_end = txt.index(BAD_OLD, tabico_at)
    if txt.count(ICO_OLD) != 1:
        raise SystemExit('ICO anchor %r count=%d (want 1)' % (ICO_OLD, txt.count(ICO_OLD)))
    ico_end = txt.index(ICO_OLD, ico_at)
    if not (ico_end < tabico_end):
        raise SystemExit('ICO does not close before TABICO')

    was = open(PREVIOUS, 'rb').read().decode('utf-8')
    w0 = was.index('const TABICO={')
    w1 = was.index(BAD_NEW, w0) + len(BAD_NEW)
    before_tabico = was[w0:w1]

    txt = txt.replace(BAD_OLD, BAD_NEW, 1)
    txt = txt.replace(ICO_OLD, ICO_NEW, 1)

    if txt.count("photos:'" + VALUE) != 1:
        raise SystemExit('camera path installed %d times' % txt.count("photos:'" + VALUE))
    n0 = txt.index('const TABICO={')
    if txt[n0:txt.index(BAD_NEW, n0) + len(BAD_NEW)] != before_tabico:
        raise SystemExit('repaired TABICO differs from the pre-gallery file - the move was not lossless')
    return txt


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    assert b"ucreg:'table',zreg:'table'};" in payload
    assert b"table:'<rect x=\"3\" y=\"4\"" in payload
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.icoTmp'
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
