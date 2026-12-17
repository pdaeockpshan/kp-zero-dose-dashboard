# -*- coding: utf-8 -*-
"""Append the 17-Dec coverage-read section to SOURCES.md. Dry-run unless --apply."""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'SOURCES.md')
FRAG = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap\_md_1217g.md'
TAIL = "owner's typed publish words.\n"


def main():
    apply = '--apply' in sys.argv
    s = io.open(SRC, encoding='utf-8', newline='').read()
    assert '\r' not in s.replace('\r\n', ''), 'SOURCES.md gained a bare CR'
    assert s.endswith(TAIL), 'SOURCES.md no longer ends where the draft expected'
    head = io.open(FRAG, encoding='utf-8', newline='').read()
    assert '\r' not in head.replace('\r\n', ''), 'fragment gained a bare CR'
    assert head.startswith('## The 17-Dec coverage read:'), 'unexpected fragment opening'
    assert head.endswith('\n'), 'fragment must end with a newline'
    assert '48,646' in head, 'fragment lost the current recorded total'
    # retired figures are allowed only where the prose marks them as history
    MARK = ('was', 'old', 'before', 'replac', 'still', 'Against', 'moved', '16-Dec',
            'assert', 'zero', 'retired', 'superseded', 'v4 res')
    for needle in ('46,524', '46,045', '18:36'):
        for m in re.finditer(re.escape(needle), head):
            ctx = head[max(0, m.start() - 260):m.start() + 60]
            assert any(k in ctx for k in MARK), 'bare retired figure: ' + needle
    assert s.count(head.split('\n')[0]) == 0, 'section already installed'
    out = s + '\n' + head
    print('SOURCES.md %d -> %d chars' % (len(s), len(out)))
    if not apply:
        print('dry run, nothing written')
        return
    io.open(SRC, 'w', encoding='utf-8', newline='').write(out)
    chk = io.open(SRC, encoding='utf-8', newline='').read()
    assert chk == out and chk.startswith(s), 'write did not append cleanly'
    print('written')


if __name__ == '__main__':
    main()
