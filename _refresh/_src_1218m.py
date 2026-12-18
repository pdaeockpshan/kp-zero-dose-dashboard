# -*- coding: utf-8 -*-
"""Put the division/district deck subtitle on the same grain as the table beside it, 18-Dec-2026.

Why. The live verification of 9cbe04e read the Malakand slide as "NID Dec 2026 · 283 of 315 UCs carry a
recorded count" while the table on that slide totals 286 UCs and its Division total row prints
fN(t.uc). The numerator (rep) is counted over campUcs(), i.e. UCs the round's own export lists; the
denominator (ucN(K.size)) is counted over scopeKeys(), i.e. every UC in the UC register for that
division. Two roll-up levels inside one "X of Y UCs" sentence, so the slide reads as though 32 UCs
reported nothing when in fact they never filed at all. The owner's standing rule is that every total
carries the label of the level it was summed at, and the province slide already prints the export grain,
as does the zero-dose overview scope line ("1,301 of 1,402 UCs"), so the deck was the odd one out.

What changes. The denominator becomes fN(t.uc) - the same figure the table's total row prints - and the
register grain is stated separately and only when the two differ, so the sentence cannot be read as one
denominator again. Nothing else moves: no count, no share, no table cell, and the withheld covered column
keeps the wording installed by _src_1218c.py.

Scope. index.html (the master) only, exactly as the previous round left it until a sync is authorised.
No push_master.py, no commit, no push, no Pages. git HEAD (9cbe04e) is the rollback for this file.
"""

import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _src_1218c as base  # noqa: E402

# The master writes its separators as JS escapes, so the anchors carry a literal backslash-u.
OLD = (u"var sub=valOnly?(camp+' \\u00b7 validation register activity'):(camp+' \\u00b7 '+"
       u"fN(rep)+' of '+ucN(K.size)+' carry a recorded count');")

NEW = (u"var sub=valOnly?(camp+' \\u00b7 validation register activity'):(camp+' \\u00b7 '+"
       u"fN(rep)+' of '+fN(t.uc)+' UCs this round lists carry a recorded count'+(K.size>t.uc?"
       u"' \\u00b7 '+fN(t.uc)+' of '+ucN(K.size)+' in the register filed':''));")

# Measured off the built deck on 18-Dec-2026: the NID Dec 2026 export lists 1,402 UCs and the UC register
# behind scopeKeys() holds 1,452, so the register clause is real, not decoration. Pinned so a payload swap
# that makes the two equal (or a register edit) is noticed instead of silently dropping the clause.
PREMISE = dict(rows=1402, register=1452)


def read():
    return io.open(base.SRC, encoding='utf-8', newline='').read()


def prove(s):
    """Report the export grain out of the installed NDZD, so the new sentence can be quoted exactly."""
    nd = base.register(s)
    n = len(nd['r'])
    assert n == PREMISE['rows'], 'NDZD rows %d, documented %d' % (n, PREMISE['rows'])
    return n


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else '--check'
    s = read()
    old, new = s.count(OLD), s.count(NEW)
    assert CRLF_OK(s), 'the master is not pure CRLF, stop before writing'
    if mode == '--apply':
        assert old == 1, 'anchor found %d times, expected 1 - the deck moved under this patch' % old
        assert new == 0, 'already applied'
        out = s.replace(OLD, NEW)
        assert out.count(NEW) == 1 and out.count(OLD) == 0
        assert len(out) - len(s) == len(NEW) - len(OLD), 'the edit changed more than the line'
        rc = base.syntax_gate(out)
        if rc:
            print('SYNTAX GATE FAILED - the master was not written')
            return rc
        io.open(base.SRC, 'w', encoding='utf-8', newline='').write(out)
        print('master written: %+d chars' % (len(out) - len(s)))
        mode = '--gate'
    if mode == '--gate':
        s = read()
        assert s.count(NEW) == 1, 'the aligned label is not installed (%d)' % s.count(NEW)
        assert s.count(OLD) == 0, 'the old mixed-grain label survived'
        assert s.count(u"ucN(K.size)+' in the register filed'") == 1
        assert s.count(base.WITHHELD) == 4, 'the 18-Dec covered attribution moved: %d' % s.count(base.WITHHELD)
        n = prove(s)
        rc = base.syntax_gate(s)
        if rc:
            return rc
        print('label gate OK: export grain %d UCs in the numerator and denominator, '
              'register clause carried separately' % n)
        print('GATE PASSED - division/district subtitle aligned')
        return rc
    print('installed: old label %d, aligned label %d (pure CRLF OK, %d chars)' % (old, new, len(s)))
    print('DRY - nothing written. --apply to install, --gate to re-prove.')
    return 0


def CRLF_OK(text):
    return text.replace('\r\n', '').count('\n') == 0


if __name__ == '__main__':
    sys.exit(main())
