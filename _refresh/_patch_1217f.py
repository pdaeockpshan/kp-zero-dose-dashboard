# -*- coding: utf-8 -*-
"""Re-base the ADV register's NID Dec 2026 recorded column on the 17-Dec-2026 13:09 read.

_patch_1217e.py rewrote CDLIVE, NDCOV, NDZD and every prose surface that claims one recorded
zero-dose total (48,646 from the IDIMS control-room export).  It left ADV.r[43] - the UC-wise
register column the "Recorded & Covered 2022-26" page actually draws - at the 16-Dec portal read,
so the page's table summed 46,524 directly under a source note saying 48,646.

ADV.r[43] and NDZD.r are keyed to the same 1,402 ADV.u ordinals in the same geography order, so the
column is re-based row-for-row rather than re-extracted.  Guards proved before writing:
  - positional ordinal equality over all 1,402 rows
  - NDZD grouped by district == CDLIVE zd per district (37/37) and 48,646 on both sides
  - the covered slot stays None (validation returns for Dec-26 have not been filed)

Run with --apply to write; without it, only the report is printed.
"""
import io
import json
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731
DUMPS = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731
CAMP_NAME = 'NID Dec 2026'
NEW_TOTAL = 48646
OLD_TOTAL = 46524

sys.path.insert(0, HERE)
import dashpatch  # noqa: E402


def pure_crlf(s):
    assert '\n' not in s.replace('\r\n', ''), 'master gained a bare LF'
    return s


def put(s, name, payload):
    i, e = dashpatch.payload_span(s, name)
    text = DUMPS(payload)
    assert '\n' not in text and '\r' not in text
    return s[:i] + text + s[e:]


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    size0 = len(s)

    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    nd = json.loads(dashpatch.get_payload(s, 'NDZD'))
    cd = json.loads(dashpatch.get_payload(s, 'CDLIVE'))

    ci = [n for n, c in enumerate(adv['c']) if c['n'] == CAMP_NAME]
    assert len(ci) == 1, 'campaign column not found exactly once: ' + CAMP_NAME
    ci = ci[0]
    assert adv['c'][ci] == {'n': CAMP_NAME, 'y': 2026, 'm': 12, 't': 'NID'}, adv['c'][ci]
    rows = adv['r'][ci]
    assert len(rows) == len(nd['r']) == 1402, (len(rows), len(nd['r']))

    # NDZD must roll up to the district grid before it is allowed to feed the register.
    zg, zi = {}, cd['k'].index('zd')
    for a, b in zip(rows, nd['r']):
        assert a[0] == b[0], 'ordinal drift at %d' % len(zg)
        assert a[2] is None, 'a covered value exists for Dec-26 - re-check this patch'
        d = NK(adv['ds'][adv['u'][a[0]][0]])
        zg[d] = zg.get(d, 0) + b[1]
    cdd = {NK(r[0]): r[zi] for r in cd['r']}
    assert len(cdd) == len(cd['r']) == 37 and len(zg) == 37, (len(cdd), len(zg))
    assert sum(zg.values()) == sum(cdd.values()) == NEW_TOTAL, (sum(zg.values()), sum(cdd.values()))
    for k in cdd:
        assert zg.get(k, 0) == cdd[k], 'district drift ' + k

    old_total = sum(a[1] or 0 for a in rows)
    assert old_total == OLD_TOTAL, 'register already moved: ' + str(old_total)
    moved = [(a[0], a[1], b[1]) for a, b in zip(rows, nd['r']) if (a[1] or 0) != b[1]]
    print('campaign index %d, rows %d, total %d -> %d' % (ci, len(rows), old_total, NEW_TOTAL))
    print('rows moved %d, net %+d' % (len(moved), NEW_TOTAL - old_total))
    for o in moved[:6]:
        print('  uc ordinal %d: %d -> %d' % o)

    # District-wise roll-up of the register as it will read after the patch.
    per = {}
    for a, b in zip(rows, nd['r']):
        d = adv['ds'][adv['u'][a[0]][0]]
        per[d] = per.get(d, 0) + b[1]
    top = sorted(per.items(), key=lambda kv: -kv[1])[:5]
    print('  largest districts: ' + ', '.join('%s %d' % (k, v) for k, v in top))
    assert sum(v for _, v in top) <= NEW_TOTAL

    adv['r'][ci] = [[a[0], b[1], None] for a, b in zip(rows, nd['r'])]
    assert sum(x[1] for x in adv['r'][ci]) == NEW_TOTAL
    assert sum(1 for x in adv['r'][ci] if x[2] is not None) == 0, 'invented a covered value'
    s = put(s, 'ADV', adv)

    assert s.count(CAMP_NAME) >= 1
    # the register is the only remaining consumer of the 16-Dec portal total for this campaign
    assert 'portal UC-wise coverage table' not in s, 'a surface still cites the portal table'
    assert s.count('18:36') == 0, 'a stale 16-Dec read stamp survived'

    if not apply:
        print('DRY RUN - %d chars, file unchanged (%d -> %d)' % (len(s) - size0, size0, len(s)))
        assert s != original
        return
    bak = os.path.join(HERE, '_bak_index_before_adv1217f.html')
    shutil.copyfile(INDEX, bak)
    assert io.open(bak, encoding='utf-8', newline='').read() == original, 'backup drifted'
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    print('APPLIED  wrote %d chars (backup %s)' % (len(s) - size0, os.path.basename(bak)))


if __name__ == '__main__':
    main()
