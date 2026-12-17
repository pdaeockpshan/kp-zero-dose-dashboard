# -*- coding: utf-8 -*-
"""Remove the duplicated "PKT" in the A4 brief header line.

Found while reading the captured brief text for the Total-basis check (task 539):
the Dec-round head line reads "Read 2026-12-17 13:09 PKT PKT".  CDLIVE.read already carries
its own " PKT" suffix, so the literal ' PKT' appended at index.html:30396 is one too many.
Every other consumer passes CDLIVE.read bare (workbook sources, deck cover, sources slide),
so this single literal is the only place the unit is doubled.  Unrelated to the Total-basis
work but sitting in the same string.

Run with --apply to write; without it, only the report is printed.
"""
import os
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')

OLD = "  (isDec?'Read '+CDLIVE.read+' PKT \\u00b7 filing continues through the day':'Complete round \\u00b7 read '+CDLIVE.read)"
NEW = "  (isDec?'Read '+CDLIVE.read+' \\u00b7 filing continues through the day':'Complete round \\u00b7 read '+CDLIVE.read)"


def pure_crlf(s):
    assert '\n' not in s.replace('\r\n', ''), 'master gained a bare LF'
    return s


def main():
    apply = '--apply' in sys.argv
    with open(INDEX, 'rb') as f:
        raw = f.read()
    assert b'\r\n' in raw, 'master is not CRLF'
    s = raw.decode('utf-8')
    size0 = len(s)
    original = s
    pure_crlf(s)

    old = OLD.replace('\n', '\r\n')
    new = NEW.replace('\n', '\r\n')
    c = s.count(old)
    assert c == 1, 'needle occurs %d times, expected 1' % c
    s = s.replace(old, new, 1)
    print('ok  brief head  %+d chars' % (len(new) - len(old)))

    pure_crlf(s)
    assert s.count("CDLIVE.read+' PKT") == 0, 'a doubled PKT literal survives'
    assert s.count("'Complete round \\u00b7 read '+CDLIVE.read") == 1

    if not apply:
        print('DRY RUN - %+d chars, file unchanged (%d -> %d)' % (len(s) - size0, size0, len(s)))
        assert s != original
        return
    bak = os.path.join(HERE, '_bak_index_before_pkt1217k.html')
    shutil.copyfile(INDEX, bak)
    with open(bak, 'rb') as f:
        assert f.read() == raw, 'backup does not match the file it came from'
    with open(INDEX, 'wb') as f:
        f.write(s.encode('utf-8'))
    print('APPLIED wrote %+d chars (backup %s)' % (len(s) - size0, os.path.basename(bak)))


if __name__ == '__main__':
    main()
