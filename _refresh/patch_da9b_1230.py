r"""Repair the seven daFig({...}) closers that patch_da9_1230.py carried into the master.

The gate reported FAIL block 10 (136195 chars) with "SyntaxError: Unexpected token ')'" at
'comparable but never averaged together.');'.  Reading the nine figure builders side by side
showed why: two of them close the object literal correctly -

    N_(pt.D||0)+' in D of '+N_(F.risk.provinceN)+'.'});      <- daFigMap, daFigTrig

and seven drop the brace, so daFig({ stays open and the statement ends as a bare ')':

    'comparable but never averaged together.');               <- seven builders

Nothing else about those seven calls is wrong - the W/H/t/sub/inner/cap fields all parse, so the
brace is the only repair.  Each of the seven caption tails is a string that appears exactly once
in da_figs.js and once in the master, so the anchor is the tail text itself rather than a line
number: line numbers go stale the moment the block is re-inserted, and the master holds this block
with CRLF line endings while da_figs.js is LF, so a byte-level replace on the tail substring -
which contains no newline - works on both files with no normalisation step.

The same script repairs both copies because patch_da9_1230.py has already been applied - re-running
that patch is not an option (it asserts 'var DX_FSS=2' is absent, so it refuses its own output), and
rebuilding the master by un-applying 20 anchors would put four modules that share the renderSurv
anchor at risk.  The brace is a one-character fix at seven proven-unique sites.

Usage: python _refresh/patch_da9b_1230.py [--dry-run]
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, 'da_figs.js')
MASTER = os.path.join(HERE, '..', 'index.html')

# the seven caption tails that lost their brace, verbatim as written in da_figs.js
TA = [
    "'comparable but never averaged together.');",
    "'A district with no risk row is outside both columns.');",
    "' The tier above is a level snapshot; this movement is a separate reading.');",
    "'. Coverage is recomputed from the summed counts, "
    "never averaged from district percentages.');",
    "'are different spans and no figure on this sheet mixes them.');",
    "'detail sits on the Surveillance tab.');",
    "'register the table above links out to.');",
]


def read(path):
    return open(path, 'rb').read().decode('utf-8')


def fix(raw, label):
    before = len(raw)
    for old in TA:
        got = raw.count(old)
        assert got == 1, '%s: anchor %s found %d times (expected 1)' % (label, old[:44], got)
        # old ends in  '  )  ;   ->   '  }  )  ;   so the string quote survives
        new = old[:-3] + "'});"
        assert raw.count(new) == 0, '%s: %s already repaired' % (label, old[:44])
        raw = raw.replace(old, new)
    assert len(raw) == before + 7, '%s: grew by %d chars, expected 7' % (label, len(raw) - before)
    for old in TA:
        assert old not in raw, '%s: %s still brace-less' % (label, old[:44])
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    out = []
    for path, tag in ((FIGS, 'da_figs.js'), (MASTER, 'index.html')):
        raw = read(path)
        new = fix(raw, tag)
        crlf, lf = new.count('\r\n'), new.count('\n')
        if tag == 'index.html':
            assert lf == crlf, 'master: %d bare LF outside CRLF pairs' % (lf - crlf)
            assert 'Updated 29-Dec-2026 23:31' in new, 'master: stamp moved'
        assert new.count(".');") == raw.count(".');") - 7, tag
        print('%-12s %d closers repaired · %d -> %d chars · CRLF %d LF %d · ".\'); left %d'
              % (tag, 7, len(raw), len(new), crlf, lf, new.count(".');")))
        out.append((path, new))

    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    for path, new in out:
        open(path, 'wb').write(new.encode('utf-8'))
        print('WROTE', os.path.abspath(path))


if __name__ == '__main__':
    main()
