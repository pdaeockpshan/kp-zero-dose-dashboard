# -*- coding: utf-8 -*-
"""Undo the 20:05 CTRAN install, and prove the undo touches nothing else.

Tonight's transit read carries the same Karak mis-alignment that made the 17-Dec 13:27 read a HOLD
(SOURCES.md 1565-1571).  I installed it before re-reading that note; this script reverses only that
one block swap and proves the rest of the file is untouched - specifically that the 19:55
coverage / zero-dose install from _patch_1217q.py, which is sound, survives the rollback byte for
byte.

The mis-alignment is mechanical, not fielding: for seven of the nine Karak lines, the new day-1..3
history is verbatim what the line two rows above it carried on 16-Dec.  A restatement would not
reproduce a neighbour's entire prior history.
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')
BAK = os.path.join(HERE, '_bak_index_before_ctran1217r.html')
sys.path.insert(0, HERE)
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location('p17r', os.path.join(HERE, '_patch_ctran_1217r.py'))
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)
ANCHOR = patch.ANCHOR

CAMP = 'DEC-26-1'
ZD, VO, VH = 48653, 6363595, 5494476


def landed(t):
    """The 19:55 coverage / zero-dose install, independent of transit - must still hold afterwards."""
    import json
    import dashpatch
    nz = json.loads(dashpatch.get_payload(t, 'NDZD'))
    cd = json.loads(dashpatch.get_payload(t, 'CDLIVE'))
    adv = json.loads(dashpatch.get_payload(t, 'ADV'))
    cq = json.loads(dashpatch.get_payload(t, 'CQ'))
    keys = list(cd['k'])
    assert cd['read'] == '2026-12-17 19:55 PKT' and cd['day'] == 5
    assert sum(r[keys.index('zd')] for r in cd['r']) == ZD
    assert sum(r[keys.index('vo')] for r in cd['r']) == VO
    assert sum(r[keys.index('vh')] for r in cd['r']) == VH
    assert sum(r[1] for r in nz['r']) == ZD and nz['read'] == '17-Dec-2026 19:55 PKT'
    ci = [i for i, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026'][0]
    assert sum(a[1] or 0 for a in adv['r'][ci]) == ZD
    assert cq['meta'][CAMP]['src']['admin'].endswith('read 17-Dec-2026 19:55 PKT; coverage as of 16-Dec-2026, day 5')
    return True


def main():
    cur = io.open(INDEX, encoding='utf-8', newline='').read()
    old = io.open(BAK, encoding='utf-8', newline='').read()
    assert landed(old), 'the backup did not already carry the 19:55 coverage install'
    assert landed(cur), 'the live file lost the 19:55 coverage install'
    hc, ho = list(ANCHOR.finditer(cur)), list(ANCHOR.finditer(old))
    assert len(hc) == len(ho) == 1, (len(hc), len(ho))
    assert hc[0].start() == ho[0].start(), 'the block moved position, not just content'
    outside_c = cur[:hc[0].start()] + cur[hc[0].end():]
    outside_o = old[:ho[0].start()] + old[ho[0].end():]
    assert outside_c == outside_o, 'restoring would change bytes outside the CTRAN block'
    print('everything outside CTRAN is identical between the live file and the pre-install backup')
    assert cur[hc[0].start():hc[0].end()] != old[ho[0].start():ho[0].end()], 'nothing to roll back'

    sp = patch.rows(old[ho[0].start():ho[0].end()], 'spots')
    filed = sum(sum(v or 0 for v in r[6]) for r in sp)
    ka = [r for r in sp if re.sub(r'[^A-Z]', '', str(r[0]).upper()) == 'KARAK']
    d1 = sum(r[6][0] or 0 for r in ka if r[6])
    assert filed == 92949 and d1 == 159, (filed, d1)
    print('restoring the 13:09 register: %d spot rows, filed %d, Karak day-1 %d, max day column %d'
          % (len(sp), filed, d1, max(len(r[6]) for r in sp)))

    if '--apply' not in sys.argv:
        print('DRY RUN, nothing written')
        return
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(old)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == old, 'write-back differs from the backup'
    assert landed(check), 'coverage install lost on disk'
    sp = patch.rows(list(ANCHOR.finditer(check))[0].group(0), 'spots')
    assert sum(sum(v or 0 for v in r[6]) for r in sp) == 92949, 'transit total not restored'
    print('restored %s to the pre-1217r transit state; 19:55 coverage/zero-dose install intact' % INDEX)


if __name__ == '__main__':
    main()
