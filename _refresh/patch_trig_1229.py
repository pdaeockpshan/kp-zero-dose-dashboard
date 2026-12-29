# -*- coding: utf-8 -*-
"""Restamp const TRIG for the 29-Dec control-room re-read, which confirmed every register unchanged.

Usage: python _refresh/patch_trig_1229.py [--apply]

The 20-Dec install is re-read live from the owner's signed-in tab (`out/trig_1229_raw.json`, same
filter state: NID DEC 26 = DEC-26-1, province KP, dataview 3 UC Wise, campaign_day 1, all seven
compliance triggers). `_refresh/_trig_roll_1229.py` rolls the 472 UC rows up and proves the six
district tables and their totals are identical to the installed payload; a per-UC comparison against
`out/trig_1220.json` then shows the same 472 UC codes with no flag, score or percentage field
changed. So the tables, `day` and `uc` do not move - only the vintage and the prose that names which
read produced each comparison. Eight replacements, all inside the single TRIG line, all plain ASCII.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_trig1229.html'

PAIRS = [
    ('"asof":"2026-12-20","day":1,"scopeNote":"Portal Day 1 selection only. Days 2-9 of the NID '
     'DEC 26 window were not queried on 20-Dec; this does not establish zero triggers on those days."',
     '"asof":"2026-12-29","day":1,"scopeNote":"Portal Day 1 selection only, on the 20-Dec install '
     'and again on the 29-Dec re-read. Days 2-9 of the NID DEC 26 window were not queried; this does '
     'not establish zero triggers on those days."'),
    ('"note":"Read 20-Dec-2026 from the portal\'s Control Room Trigger Feedback page in the built-in '
     'browser - province KP, NID DEC 26 campaign, the portal\'s Day 1 filter, UC-wise view, 472 UC '
     'rows across 36 districts, rolled up to districts here. Six tables publish. The register shrank '
     '481 -> 472 rows since the 17-Dec (10:32 PKT) export read,',
     '"note":"Read 29-Dec-2026 from the portal\'s Control Room Trigger Feedback page in the built-in '
     'browser - province KP, NID DEC 26 campaign, the portal\'s Day 1 filter, UC-wise view, 472 UC '
     'rows across 36 districts, rolled up to districts here. Six tables publish. Nothing moved since '
     'the 20-Dec install: the same 472 UC codes are on the register and no flag, score or percentage '
     'field changed on any row, so all six district tables below are the 20-Dec figures re-read nine '
     'days later. The register shrank 481 -> 472 rows between the 17-Dec (10:32 PKT) export read and '
     'the 20-Dec install,'),
    ('MPQA is unchanged row for row: 55 UCs in 17 districts',
     'MPQA held row for row from 17-Dec through 29-Dec: 55 UCs in 17 districts'),
    ('431 flags sit on 375 distinct UCs and 368 carry feedback - 12 feedbacks entered since 17-Dec, '
     'pending 18 -> 7.',
     '431 flags sit on 375 distinct UCs and 368 carry feedback - 12 feedbacks entered between 17-Dec '
     'and 20-Dec, pending 18 -> 7, and none of them moved on the 29-Dec re-read.'),
    ('No district entered a register between the two reads:',
     'No district entered a register between those two reads, and none entered or left on 29-Dec:'),
    ('and Peshawar\'s admin flags are now 7 above 115% with none below 70% (the 17-Dec read had 1 '
     'below and 1 above).',
     'and Peshawar\'s admin flags stand at 7 above 115% with none below 70% (the 17-Dec read had 1 '
     'below and 1 above), unchanged on 29-Dec.'),
    ('The three band registers now read 10.29-24.05% missed children covered, 10.51-17.91% still Not '
     'Available and 6.67% still refusing;',
     'The three band registers read 10.29-24.05% missed children covered, 10.51-17.91% still Not '
     'Available and 6.67% still refusing, on 20-Dec and again on 29-Dec;'),
    ('area counts, never UC counts; every UC tally above comes from the UC-wise rows."',
     'area counts, never UC counts; every UC tally above comes from the UC-wise rows, and the 29-Dec '
     'total row prints the same 165 and 567 areas."'),
]


def build(txt):
    if '"asof":"2026-12-29"' in txt:
        raise SystemExit('already patched')
    if '\r\n' not in txt:
        raise SystemExit('master is not CRLF - this script assumes the worktree form')
    at = txt.index('const TRIG = {')
    end = txt.index('\r\n', at)
    line = txt[at:end]
    for i, (old, new) in enumerate(PAIRS):
        if line.count(old) != 1:
            raise SystemExit('anchor %d count=%d (want 1)' % (i, line.count(old)))
        if old not in txt or txt.count(old) != 1:
            raise SystemExit('anchor %d is not unique in the file' % i)
    out = line
    for old, new in PAIRS:
        out = out.replace(old, new, 1)
    for keep in ('"uc":472', '"day":1', '"id":"mpqa"', '"id":"stillref"',
                 '"tot":[48,7,55,55]', '"tot":[325,106,375,368]', '"tot":[57,58,115,0]'):
        if keep not in out:
            raise SystemExit('data field %s lost from the const' % keep)
    if out.count('"WAZIR-S Upper"') != line.count('"WAZIR-S Upper"'):
        raise SystemExit('district keys changed shape')
    return txt[:at] + out + txt[end:]


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.trigTmp'
    with open(tmp, 'wb') as fh:
        fh.write(payload)
    if hashlib.md5(open(tmp, 'rb').read()).hexdigest() != hashlib.md5(payload).hexdigest():
        raise SystemExit('temp write mismatch - original left untouched')
    print('size %d -> %d delta %+d' % (len(raw), len(payload), len(payload) - len(raw)))
    if '--apply' in sys.argv:
        shutil.copyfile(TARGET, BACKUP)
        os.replace(tmp, TARGET)
        print('APPLIED md5 %s -> %s' % (before[:10], hashlib.md5(payload).hexdigest()[:10]))
    else:
        os.remove(tmp)
        print('DRY-RUN only')


if __name__ == '__main__':
    main()
