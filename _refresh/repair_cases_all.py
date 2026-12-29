# -*- coding: utf-8 -*-
"""Repair the one line renderWVAll threw on: the counter used the patch script's Python middle-dot
variable name instead of the character, so '+M+' reached the browser as an undefined global.

The exception fired after drawTable but before the counter, the caption and both download handlers,
which is why the table printed 32 x 16 while #wvAllCnt and #capWVAll stayed empty and the card
header buttons kept their previous (missing) wiring.
"""
import hashlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.path.dirname(HERE), 'index.html')
BAD = "el('wvAllCnt').textContent=rows.length+' districts '+M+' '+(span||'no year picked')+' '+M+' '+cases+' cases';"
GOOD = "el('wvAllCnt').textContent=rows.length+' districts \u00b7 '+(span||'no year picked')+' \u00b7 '+cases+' cases';"


def main():
    raw = io.open(TARGET, encoding='utf-8', newline='').read()
    if raw.count(BAD) == 0:
        print('nothing to repair')
        return 0
    if raw.count(BAD) != 1:
        raise SystemExit('ERR bad line appears %d times' % raw.count(BAD))
    if raw.count('\n') != raw.count('\r\n'):
        raise SystemExit('ERR index.html is not pure CRLF')
    before = hashlib.md5(raw.encode('utf-8')).hexdigest()[:10]
    txt = raw.replace('\r\n', '\n').replace(BAD, GOOD)
    i = txt.index('function renderWVAll(')
    j = txt.index('function renderWVHist(){')
    fn = txt[i:j]
    if '+M+' in fn:
        raise SystemExit('ERR a +M+ reference survived')
    for name in ('wvAllCnt', 'capWVAll', 'btnNScsv', 'btnNSxls'):
        if fn.count("'%s'" % name) < 1:
            raise SystemExit('ERR %s wiring lost' % name)
    txt = txt.replace('\n', '\r\n')
    if txt.count('\n') != txt.count('\r\n') or txt.count('\r') != txt.count('\r\n'):
        raise SystemExit('ERR newline shape drifted')
    tmp = TARGET + '.tmp_repair'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as fh:
        fh.write(txt)
    if hashlib.md5(io.open(tmp, encoding='utf-8', newline='').read().encode('utf-8')).hexdigest()[:10] != \
            hashlib.md5(txt.encode('utf-8')).hexdigest()[:10]:
        raise SystemExit('ERR temp file does not round-trip')
    os.replace(tmp, TARGET)
    print('REPAIRED %s -> %s  size %d' % (before,
          hashlib.md5(io.open(TARGET, encoding='utf-8', newline='').read().encode('utf-8')).hexdigest()[:10],
          os.path.getsize(TARGET)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
