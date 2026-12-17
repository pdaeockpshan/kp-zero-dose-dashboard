# -*- coding: utf-8 -*-
"""Reshape the 17-Dec-2026 portal trigger capture into an extract_trig cache snapshot.

_trig_raw_1217.json is the aggregate-only district roll-up read from the signed-in portal's
UC-wise view (_trig_diff_1217.py derives it from the verbatim page read); no identity value is
stored. This step only renames four district keys to the dashboard spelling and carries the
labels already published in const TRIG, so extract_trig's asserts can run. It writes no dashboard
file.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch as dp  # noqa: E402

REMAP = {
    'WAZIRN': 'WAZIR-N',
    'WAZIRSLOWER': 'WAZIR-S Lower',
    'WAZIRSUPPER': 'WAZIR-S Upper',
    'BARSWAT': 'BAR SWAT',
}
OUT = os.path.join(HERE, 'cache', 'trig_2026-12-17_0753.json')

raw = json.loads(io.open(os.path.join(HERE, '_trig_raw_1217.json'), encoding='utf-8').read())
s = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
TRIG = json.loads(dp.get_payload(s, 'TRIG'))
published = {t['id']: t for t in TRIG['t']}

NOTE = ('Read 17-Dec-2026 (07:53 PKT) from the portal\'s Control Room Trigger Feedback page, '
        'province KP, UC-wise view (dataview 3) on the NID DEC 26 campaign, rolled up to '
        'districts from 481 UC rows. The page was opened on campaign_day 1 and that is the cut '
        'below; the day selector was then driven through Days 2, 3, 4, 5, 6 and 7 and each '
        'returned no UC rows, so no later-day trigger table can be published. All three tables '
        'print on NID DEC 26: the MPQA table flags 55 UCs in 17 districts (48 need improvement, '
        '7 serious), all 55 carry trigger feedback and 5 are marked ready for revalidate - the '
        'same 55 rows the 16-Dec read published, so an answered trigger stays on the portal '
        'register until the control room revalidates it. The ICM trigger flags 322 UCs for a '
        'poorly covered area and 107 for a missed area, 55 met both, so 374 distinct UCs and 355 '
        'with feedback (16-Dec: 380 distinct, 324 with feedback). Administrative coverage flags '
        '60 UCs below 70% and 50 above 115% (110, down from 165) and the portal records no '
        'feedback column for this trigger. The portal\'s own total row prints 167 missed and 563 '
        'poorly covered areas - area counts, never UC counts; the UC tallies above come from the '
        'UC-wise rows.')

tables = {}
for tid in ('mpqa', 'icm', 'admin'):
    rows = []
    for r in raw[tid]:
        d = REMAP.get(r[0], r[0])
        if d != r[0]:
            print('remap %s -> %s (%s)' % (r[0], d, tid))
        rows.append([d] + list(r[1:]))
    pub = published[tid]
    # The portal's Total row prints no per-trigger counts (those cells are text), so the cache
    # total is the sum of the district rows and extract_trig's equality assert is the
    # transcription check, not a second source.
    tot = ['Total'] + [sum(r[i] for r in rows) for i in (1, 2, 3, 4)]
    tables[tid] = {'camp': pub['camp'], 'rule': pub['rule'], 'cols': pub['cols'],
                   'rows': rows, 'tot': tot}
    print('%-6s rows %d a %d b %d tot %d fb %d'
          % (tid, len(rows), sum(r[1] for r in rows), sum(r[2] for r in rows),
             sum(r[3] for r in rows), sum(r[4] for r in rows)))

snap = {'src': TRIG['src'], 'asof': '2026-12-17', 'note': NOTE, 'tables': tables}
io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
    json.dumps(snap, ensure_ascii=False, separators=(',', ':')))
print('wrote %s %d bytes | uc %d reval %d portalTot %r'
      % (os.path.basename(OUT), os.path.getsize(OUT), raw['uc'], raw['reval'], raw['portalTot']))
