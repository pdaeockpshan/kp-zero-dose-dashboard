# -*- coding: utf-8 -*-
"""Three fixes the 29-Dec browser pass found in renderWpvlLl.

1. The row filter read ALL.filter(r=>inSc(r)&&pllCut(r)). The picked years
   reached the count strip, the KPI sub-line, the chart categories, the export
   file name and the caption, but never the filter, so switching 2019 off left
   all 200 rows on screen while the header claimed 7 of 8 years.
2. span/fspan joined sel[0] and sel[last] with a dash, so one picked year
   printed "2026-2026" in the count strip, the chart subtitles and the file name.
3. The register-reconciliation sentence read "3 register rows has no row here".

Each anchor is applied only if its own fix is absent, so the script stays
re-runnable and records all three edits in one place.
"""
import hashlib
import io
import os
import sys

TARGET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html')

PAIRS = [
    (' const rows=sel.length?ALL.filter(r=>inSc(r)&&pllCut(r)):[];',
     ' const rows=sel.length?ALL.filter(r=>PLLY.has(r.y)&&inSc(r)&&pllCut(r)):[];'),
    (" const sel=YRS.filter(y=>PLLY.has(y)),span=sel.length?(sel[0]+'\\u2013'+sel[sel.length-1]):'';",
     " const sel=YRS.filter(y=>PLLY.has(y)),span=sel.length?(sel.length===1?String(sel[0]):"
     "(sel[0]+'\\u2013'+sel[sel.length-1])):'';"),
    (" const fspan=sel.length?(sel[0]+'-'+sel[sel.length-1]):'no-year';",
     " const fspan=sel.length?(sel.length===1?String(sel[0]):(sel[0]+'-'+sel[sel.length-1])):'no-year';"),
    ("+(onB?fmt(onB)+' register row'+(onB===1?'':'s')+' has no row here ('",
     "+(onB?fmt(onB)+' register row'+(onB===1?'':'s')+' '+(onB===1?'has':'have')+' no row here ('"),
]


def main():
    with io.open(TARGET, 'r', encoding='utf-8', newline='') as fh:
        raw = fh.read()
    # the size printed at the end is in bytes, so measure bytes here - len(raw) is
    # characters, and this file carries multi-byte punctuation.
    before = os.path.getsize(TARGET)
    md5b = hashlib.md5(raw.encode('utf-8')).hexdigest()
    if raw.count('\n') != raw.count('\r\n') or raw.count('\r') != raw.count('\r\n'):
        raise SystemExit('ERR newline shape is not pure CRLF: \\n %d, \\r\\n %d, \\r %d'
                         % (raw.count('\n'), raw.count('\r\n'), raw.count('\r')))
    txt = raw.replace('\r\n', '\n')
    if txt.count('function renderWpvlLl(SC){') != 1:
        raise SystemExit('ERR renderWpvlLl definition drifted')
    done = 0
    for old, new in PAIRS:
        if txt.count(new) == 1:
            print('skip  already applied: %s' % old.strip()[:60])
            continue
        if txt.count(old) != 1:
            raise SystemExit('ERR anchor appears %d times, expected 1: %r' % (txt.count(old), old[:70]))
        if '\r' in new:
            raise SystemExit('ERR carriage return inside the insertion')
        txt = txt.replace(old, new, 1)
        done += 1
    if txt.count('PLLY.has(r.y)') != 1:
        raise SystemExit('ERR the year predicate did not land exactly once')
    if txt.count('sel.length===1?String(sel[0])') != 2:
        raise SystemExit('ERR the single-year label did not land in both span and fspan')
    if txt.count("' has no row here (") or txt.count("' '+(onB===1?'has':'have')+' no row here (") != 1:
        raise SystemExit('ERR the register-row sentence did not end up plural-correct once')
    out = txt.replace('\n', '\r\n')
    if out.count('\n') != out.count('\r\n') or out.count('\r') != out.count('\r\n'):
        raise SystemExit('ERR newline shape drifted after the CRLF rewrite')
    if not done:
        print('nothing left to do')
        return
    tmp = TARGET + '.tmp_yrfix'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as fh:
        fh.write(out)
    with io.open(tmp, 'rb') as fh:
        if hashlib.md5(fh.read()).hexdigest() != hashlib.md5(out.encode('utf-8')).hexdigest():
            raise SystemExit('ERR md5 round-trip mismatch on the temp file')
    bak = TARGET + '.bak_yrfix_1229'
    n = 0
    while os.path.exists(bak):
        n += 1
        bak = TARGET + '.bak_yrfix_1229' + chr(ord('b') + n - 1)
    os.rename(TARGET, bak)
    os.replace(tmp, TARGET)
    size = os.path.getsize(TARGET)
    print('%d block(s) applied' % done)
    print('old md5 %s  new size %d  delta %+d bytes' % (md5b, size, size - before))
    print('new md5 %s' % hashlib.md5(io.open(TARGET, 'rb').read()).hexdigest()[:10])
    print('backup %s' % os.path.basename(bak))
    print('CRLF pairs %d' % out.count('\r\n'))


if __name__ == '__main__':
    sys.exit(main())
