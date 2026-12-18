"""Trace the two unattributable Karak head values through every stored CTRAN vintage.

If the 18-Dec Karak block is a paste from a stale clipboard, the head values
[108,73,48,3,2] and [26,26,14,13,3] should appear in an older read of the tab, sitting two
rows above the Karak block there. If they appear nowhere, they are figures the districts
typed rather than moved, which the shift test cannot see.

It also proves that out/ctran_published_1217.json is what the master really embeds, so the
repair compares against the live site rather than a stale draft.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from _ctran_diag2_1218 import at, load, live_spots  # noqa

TARGETS = [[108, 73, 48], [26, 26, 14]]


def at3(row):
    return [at(row, k) for k in range(3)]


def main():
    for path in sorted(glob.glob(os.path.join(HERE, 'out', 'ctran*.json'))):
        rows = load(path)
        hits = []
        for target in TARGETS:
            for i, r in enumerate(rows):
                if at3(r) == target:
                    hits.append('%s @%d %s/%s d=%s' % (target, i, r[0], r[3][:24],
                                                       ' '.join(str(x) for x in r[6] if x is not None)))
        print('%-34s read %-11s rows %d  %s' % (os.path.basename(path),
                                                load.__self__ if False else json.load(open(path, encoding='utf-8'))['read'],
                                                len(rows), '; '.join(hits) or 'no head-value match'))

    print('\n=== Karak block per vintage (day1-5, in tab order) ===')
    for path in sorted(glob.glob(os.path.join(HERE, 'out', 'ctran*.json'))):
        rows = load(path)
        k = [i for i, r in enumerate(rows) if r[0] == 'KARAK']
        if not k:
            continue
        line = ' | '.join('%s:%s' % (rows[i][3][:14], ','.join('_' if at(rows[i], j) is None else str(at(rows[i], j)) for j in range(5)))
                          for i in k)
        print('%-24s rows %s..%s  %s' % (os.path.basename(path).replace('ctran_', '').replace('.json', ''),
                                          k[0], k[-1], line))

    print('\n=== what the master embeds ===')
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8', newline='').read()
    m = re.search(r"const CTRAN=\{read:'([^']*)',fix:'([^']*)'", s)
    print('master CTRAN read=%s fix=%r' % (m.group(1), m.group(2)[:200]))
    pub = json.load(open(os.path.join(HERE, 'out', 'ctran_published_1217.json'), encoding='utf-8'))
    print('published draft read=%s filed=%d spots=%d' % (pub['read'], pub['filed'], len(pub['spots'])))
    ms = [list(r) for r in pub['spots']]
    live = live_spots(os.path.join(HERE, '_xfer_transit_1218.xlsx'))
    print('draft matches the 18-Dec tab on the 5 head Karak columns:',
          all([at(live[i], j) for j in range(5)] == [at(ms[i], j) for j in range(5)] for i in range(114, 123)))


if __name__ == '__main__':
    main()
