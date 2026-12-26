"""Swap the embedded AFPD payload in index.html (master only - no variant sync, no stamp bump).

Round: AFP (3).ZIP / AFPLAB (3).ZIP, downloaded 26-Dec-2026 21:32, masters dated 25-Dec 10:11 / 10:28.
Supersedes the 17-Dec-2026 AFP.DBF cut. Proof steps:
  1. re-dump the embedded payload and require byte equality with what is in the file, so the
     serializer matches the producer and the swap can only move data, never formatting;
  2. require the new payload to be monotone at KP level (no dropped district/year/metric, no shrink);
  3. keep the CRLF shape of the file untouched.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402
import srcutil  # noqa: E402

ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, 'index.html')
NEW = os.path.join(HERE, 'tmp', 'afp_1226', 'afpd_new.json')

# KP 2026 metrics that must not fall when a master gets fresher (entered-to, not re-scoped).
GROW = ['n', 'ad', 'n7', 'i48', 'zd', 'du', 'c1', 'cw', 'c3', 'd1', 'd2', 'd3', 'zc', 'zi']
# ...and these must not rise: pending / unclassified work always drains as the cohort matures.
SHRINK = ['cp', 'zp']
LAB_GROW = ['sp', 'rs', 'pv1', 'npev']


def main():
    dry = '--dry-run' in sys.argv
    s = io.open(P, encoding='utf-8', newline='').read()
    crlf = s.count('\r\n')
    lone = len([m for m in range(len(s)) if s[m] == '\n' and (m == 0 or s[m - 1] != '\r')])
    assert lone == 0, 'unexpected lone LF before the swap: %d' % lone

    i, e = dashpatch.payload_span(s, 'AFPD')
    old_txt = s[i:e]
    old = json.loads(old_txt.replace('<\\/', '</'))
    new = json.load(io.open(NEW, encoding='utf-8'))

    # 1. serializer parity - a mismatch here means the embedded literal was hand-edited.
    if srcutil.dumps(old) != old_txt:
        raise AssertionError('embedded AFPD does not round-trip through srcutil.dumps; refusing a '
                             'format-changing swap')

    assert sorted(old) == sorted(new), 'top-level keys changed: %s' % (set(old) ^ set(new))
    assert old['k'] == new['k'] and old['mk'] == new['mk'], 'metric order changed'
    assert old['yrs'] == new['yrs'], 'year list changed: %s -> %s' % (old['yrs'], new['yrs'])
    assert set(old['d']) == set(new['d']), 'district set changed: %s' % (set(old['d']) ^ set(new['d']))
    assert set(old['dm']) == set(new['dm']) and set(old['zm']) == set(new['zm']), 'per-district month keys changed'
    assert set(old['mm']) == set(new['mm']), 'mm district set changed'

    ki = {k: x for x, k in enumerate(new['k'])}
    o26, n26 = old['y']['2026'], new['y']['2026']
    for k in GROW:
        if n26[ki[k]] < o26[ki[k]]:
            raise AssertionError('%s fell %d -> %d' % (k, o26[ki[k]], n26[ki[k]]))
    for k in SHRINK:
        if n26[ki[k]] > o26[ki[k]]:
            raise AssertionError('%s rose %d -> %d' % (k, o26[ki[k]], n26[ki[k]]))
    for k in LAB_GROW:
        if new['lab'][k] < old['lab'][k]:
            raise AssertionError('lab.%s fell %s -> %s' % (k, old['lab'][k], new['lab'][k]))
    MN = dict((m, i + 1) for i, m in enumerate(
        ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']))

    def en(s):
        d, m, y = s.split('-')
        return '%s-%02d-%02d' % (y, MN[m], int(d))
    if not (new['onset'] > old['onset'] and en(new['asof']) > en(old['asof'])):
        raise AssertionError('not fresher: onset %s->%s entered %s->%s'
                             % (old['onset'], new['onset'], old['asof'], new['asof']))

    js = srcutil.dumps(new)
    out = s[:i] + js + s[e:]
    assert out.count('\r\n') == crlf, 'CRLF count moved'
    assert len(out) - len(s) == len(js) - len(old_txt)

    print('AFPD %s -> %s chars (%+d)' % (format(len(old_txt), ','), format(len(js), ','), len(js) - len(old_txt)))
    print('asof   %s -> %s' % (old['asof'], new['asof']))
    print('onset  %s -> %s   src %s -> %s' % (old['onset'], new['onset'], old['src'], new['src']))
    print('lab    entered %s/%s -> %s/%s' % (old['lcoll'], old['lres'], new['lcoll'], new['lres']))
    for k in new['k']:
        if o26[ki[k]] != n26[ki[k]]:
            print('  2026 %-4s %6d -> %6d' % (k, o26[ki[k]], n26[ki[k]]))
    for k in ('sp', 'rs', 'pv1', 'npev', 'tt', 't14'):
        if old['lab'][k] != new['lab'][k]:
            print('  lab  %-4s %6s -> %6s' % (k, old['lab'][k], new['lab'][k]))
    if dry:
        print('DRY RUN - nothing written')
        return 0

    tmp = P + '.afpd1226.tmp'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(out)
    os.replace(tmp, P)
    print('WROTE %s (%d chars on disk, crlf=%d)' % (P, len(out), io.open(P, encoding='utf-8',
                                                                        newline='').read().count('\r\n')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
