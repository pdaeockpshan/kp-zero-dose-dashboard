"""Swap the embedded AFPD payload in index.html (master only - no variant sync, no stamp bump).

Round: AFP (4).ZIP / AFPLAB (4).ZIP, downloaded 29-Dec-2026 15:57 (masters AFP.REC / AFPLAB.REC).
Supersedes the 24-Dec-2026 vintage installed on 26-Dec. Proof steps:
  1. re-dump the embedded payload and require byte equality with what is in the file, so the
     swap can only move data, never formatting;
  2. re-prove the internal identities the extractor asserts, at the new vintage, so a cell that
     moved out of step with its own group is caught here rather than on the page;
  3. require KP-2026 monotonicity on the measures that can only grow as a cohort matures, with
     the two measures that legitimately move the other way (unclassified dose status, pending
     classification) bounded instead of pinned;
  4. keep the CRLF shape of the file untouched.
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
NEW = os.path.join(HERE, 'out', 'afpd_1229.json')

# KP 2026 metrics that must not fall when a master gets fresher.
GROW = ['n', 'ad', 'n7', 'i48', 'zd', 'c1', 'cw', 'c3', 'd1', 'd2', 'd3', 'zc', 'zi']
MN = dict((m, i + 1) for i, m in enumerate(
    ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']))


def en(s):
    d, m, y = s.split('-')
    return '%s-%02d-%02d' % (y, MN[m], int(d))


def identities(a, tag):
    """Re-prove the group sums the extractor guarantees, for every year."""
    for yr, v in a['y'].items():
        c = dict(zip(a['k'], v))
        if c['zd'] + c['d1'] + c['d2'] + c['d3'] + c['du'] != c['n']:
            raise AssertionError('%s %s: dose groups %d != n %d'
                                 % (tag, yr, c['zd'] + c['d1'] + c['d2'] + c['d3'] + c['du'], c['n']))
        if c['cp'] + c['c3'] + c['cw'] != c['n']:
            raise AssertionError('%s %s: classification groups %d != n %d'
                                 % (tag, yr, c['cp'] + c['c3'] + c['cw'], c['n']))
        if c['zp'] + c['zc'] + c['zw'] != c['zd']:
            raise AssertionError('%s %s: zero-dose classes %d != zd %d'
                                 % (tag, yr, c['zp'] + c['zc'] + c['zw'], c['zd']))
        if c['c1'] > c['cw']:
            raise AssertionError('%s %s: WPV1 %d exceeds confirmed %d' % (tag, yr, c['c1'], c['cw']))
    if sum(a['mon26']) != a['y']['2026'][a['k'].index('n')]:
        raise AssertionError('%s: mon26 sums to %d, not the 2026 case count' % (tag, sum(a['mon26'])))
    ki = {k: i for i, k in enumerate(a['k'])}
    UN = 'WAZIR-S (undivided)'
    for i, yr in enumerate(a['yrs']):
        div = sum(a['dy'][d][i][ki['n']] for d in a['dy'] if d != UN)
        leg = a['dy'][UN][i][ki['n']] if UN in a['dy'] else 0
        # WAZIR split into Lower/Upper mid-2022: the legacy row carries the pre-split cases,
        # so the divided districts alone under-report exactly that year by that amount.
        if div + leg != a['y'][str(yr)][ki['n']]:
            raise AssertionError('%s: %s district n sums to %d (+%d legacy), payload says %d'
                                 % (tag, yr, div, leg, a['y'][str(yr)][ki['n']]))
    mki = {k: i for i, k in enumerate(a['mk'])}
    for d, per_year in a['mm'].items():
        for i, yr in enumerate(a['yrs']):
            for k, mi in mki.items():
                sm = sum(per_year[i][mi])
                if sm != a['dy'][d][i][a['k'].index(k)]:
                    raise AssertionError('%s: mm %s %s %s = %d, dy says %d' % (tag, d, yr, k, sm,
                                                                               a['dy'][d][i][a['k'].index(k)]))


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
    for yr in [str(x) for x in new['yrs']]:
        if old['y'][yr] != new['y'][yr] and yr != '2026':
            raise AssertionError('closed year %s moved: %s -> %s' % (yr, old['y'][yr], new['y'][yr]))

    identities(old, 'embedded')
    identities(new, 'new')

    ki = {k: x for x, k in enumerate(new['k'])}
    o26, n26 = old['y']['2026'], new['y']['2026']
    dn = n26[ki['n']] - o26[ki['n']]
    for k in GROW:
        if n26[ki[k]] < o26[ki[k]]:
            raise AssertionError('%s fell %d -> %d' % (k, o26[ki[k]], n26[ki[k]]))
    # du is "dose status could not be resolved": it drains as the master is cleaned up.
    # A fall is only legal if the resolved dose groups absorbed the difference.
    if n26[ki['du']] > o26[ki['du']]:
        raise AssertionError('du rose %d -> %d' % (o26[ki['du']], n26[ki['du']]))
    dres = sum(n26[ki[k]] - o26[ki[k]] for k in ('zd', 'd1', 'd2', 'd3'))
    if dres < dn + (o26[ki['du']] - n26[ki['du']]):
        raise AssertionError('du drained by %d but the dose groups only gained %d'
                             % (o26[ki['du']] - n26[ki['du']], dres))
    # cp is "awaiting expert classification": new entries arrive pending, so it may grow,
    # but never faster than the cohort itself.
    if n26[ki['cp']] - o26[ki['cp']] > dn:
        raise AssertionError('pending rose %d -> %d (+%d) against a cohort gain of only %d'
                             % (o26[ki['cp']], n26[ki['cp']], n26[ki['cp']] - o26[ki['cp']], dn))
    if n26[ki['zp']] > o26[ki['zp']]:
        raise AssertionError('zero-dose pending rose %d -> %d' % (o26[ki['zp']], n26[ki['zp']]))
    for k in ('sp', 'rs', 'pv1', 'npev'):
        if new['lab'][k] < old['lab'][k]:
            raise AssertionError('lab.%s fell %s -> %s' % (k, old['lab'][k], new['lab'][k]))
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
    moved = [d for d in new['dy'] if new['dy'][d] != old['dy'][d]]
    print('districts moved: %d/%d; mm cells moved: %d'
          % (len(moved), len(new['dy']),
             sum(1 for d in new['mm'] for i in range(len(new['yrs'])) for j in range(len(new['mk']))
                 if new['mm'][d][i][j] != old['mm'][d][i][j])))
    print('zm identical: %s' % (new['zm'] == old['zm']))
    if dry:
        print('DRY RUN - nothing written')
        return 0

    tmp = P + '.afpd1229.tmp'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(out)
    os.replace(tmp, P)
    print('WROTE %s (%d chars on disk, crlf=%d)' % (P, len(out), io.open(P, encoding='utf-8',
                                                                        newline='').read().count('\r\n')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
