"""Prove or repair the name-anchored day history of a CTRAN re-read.

Usage: python _refresh/_ctran_continuity_1218.py [OLD.json NEW.json]

A district that re-pastes its Coverage-on-Day-N columns a row or two off leaves every spot name, UC
code, type and team count in place and moves only the numbers.  No total shows it: the block is a
permutation, so the district, division, day and province sums are identical either way.  Only
continuity against the previously published read separates the two states, because a spot's real
history is the one it carried yesterday with the new day appended.

`breaks()` counts rows whose new array contradicts the old array on a day both already carried.
`rotation()` returns the smallest uniform cyclic shift of the district's numeric block that removes
all of them.  A district with no breaks needs no shift; a district no shift can explain is left for a
human, because inventing an attribution is what this module exists to prevent.
"""
import json
import sys


def align_key(r):
    """Row identity minus its label, so a sheet-side rename is not mistaken for a moved row.

    Karak's nine spot names are byte-identical in every read, and that is exactly what makes its
    numbers provably displaced: only the day columns moved.
    """
    return (r[0], r[2], r[4], r[5])


def cmp_day(o, n, k):
    a = o[k] if k < len(o) else None
    b = n[k] if k < len(n) else None
    if a is None and b is None:
        return None
    if a is None:
        return 'new'
    if b is None:
        return 'lost'
    return 'same' if a == b else 'diff'


def breaks(old, new):
    """Rows whose re-read contradicts the published history on a day the published history has."""
    out = []
    assert len(old) == len(new), 'row count moved %d -> %d' % (len(old), len(new))
    for i, (o, n) in enumerate(zip(old, new)):
        assert align_key(o) == align_key(n), 'row identity moved at %d: %s vs %s' % (i, align_key(o), align_key(n))
        hits = [(k, cmp_day(o[6], n[6], k)) for k in range(max(len(o[6]), len(n[6])))]
        bad = [h for h in hits if h[1] in ('diff', 'lost')]
        if bad:
            out.append((i, o[3], n[3], bad, o[6], n[6]))
    return out


def rotate(rows, lag):
    """Move each row's numeric array up by `lag` positions, wrapping inside the district block."""
    n = len(rows)
    return [r[:6] + [list(rows[(i + lag) % n][6])] for i, r in enumerate(rows)]


def rotation(old, new):
    """Smallest uniform shift that restores continuity, or (None, breaks at lag 0)."""
    for lag in range(0, len(new)):
        if not breaks(old, rotate(new, lag)):
            return lag, 0
    return None, len(breaks(old, new))


def totals(rows, days=10):
    t = [0] * days
    for r in rows:
        for k, v in enumerate(r[6]):
            if v is not None:
                t[k] += v
    return t


def report(old_p, new_p):
    E = json.load(open(old_p, encoding='utf-8'))['spots']
    N = json.load(open(new_p, encoding='utf-8'))['spots']
    print('%s (%d spots) -> %s (%d spots)' % (old_p, len(E), new_p, len(N)))
    assert len(E) == len(N), 'spot row count moved: %d -> %d' % (len(E), len(N))
    bo, bn = {}, {}
    for r in E:
        bo.setdefault(r[0], []).append(r)
    for r in N:
        bn.setdefault(r[0], []).append(r)
    assert set(bo) == set(bn), sorted(set(bo) ^ set(bn))
    moved = 0
    for d in sorted(bo):
        o, n = bo[d], bn[d]
        rn = [(i, a[3], b[3]) for i, (a, b) in enumerate(zip(o, n)) if a[3] != b[3]]
        if rn:
            print('%-12s label moved sheet-side: %s' % (d, ['%s -> %s' % (a[1], a[2]) for a in rn]))
        b = breaks(o, n)
        if not b:
            continue
        moved += 1
        lag, after = rotation(o, n)
        keep = totals(rotate(n, lag)) == totals(n) if lag is not None else False
        print('%-12s %3d rows | %2d rows contradict their published history | uniform shift %s '
              'leaves %d breaks | shift preserves every district and day sum: %s'
              % (d, len(o), len(b), '+%d' % lag if lag is not None else 'NONE', after, keep))
        for (i, onm, nnm, hits, oa, na) in b:
            print('    row %2d %-32s old %-24s new %-24s %s' % (i, onm[:32], oa, na, hits))
        if lag is not None:
            for (i, onm, nnm, hits, oa, na) in breaks(o, rotate(n, lag))[:4]:
                print('    after +%d: %s %s %s' % (lag, onm[:24], oa, na))
    print('\ndistricts needing a decision: %d of %d' % (moved, len(bo)))
    print('province day sums old %s' % totals(E)[:7])
    print('province day sums new %s' % totals(N)[:7])


if __name__ == '__main__':
    a = sys.argv[1:]
    report(a[0] if a else 'out/ctran.json', a[1] if len(a) > 1 else 'out/ctran_1218b.json')
