# -*- coding: utf-8 -*-
"""Reshape the 16-Dec-2026 portal trigger capture into an extract_trig cache snapshot.

The raw file (_trig_raw_1216.json) is the aggregate-only district roll-up read from the
signed-in portal's UC-wise view: no identity value is stored. This step only renames the
four district keys to the dashboard spelling and attaches the labels already published in
const TRIG, so the extractor's norm_map() asserts can run. It writes no dashboard file.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch as dp

REMAP = {
    'WAZIRN': 'WAZIR-N',
    'WAZIRSLOWER': 'WAZIR-S Lower',
    'WAZIRSUPPER': 'WAZIR-S Upper',
    'BARSWAT': 'BAR SWAT',
}
OUT = os.path.join(HERE, 'cache', 'trig_2026-12-16_0513.json')

raw = json.loads(io.open(os.path.join(HERE, '_trig_raw_1216.json'), encoding='utf-8').read())
s = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
TRIG = json.loads(dp.get_payload(s, 'TRIG'))
published = {t['id']: t for t in TRIG['t']}

NOTE = ('Read 16-Dec-2026 (early morning, 05:13 PKT) from the portal\'s Control Room Trigger '
        'Feedback page, province KP, UC-wise view (dataview 3) on the NID DEC 26 campaign, '
        'rolled up to districts from 511 UC rows. The page was opened on campaign_day 1 and '
        'that is the cut below; the day selector was then driven through Days 2, 3, 4 and 5 '
        'and each returned no UC rows, so no later-day trigger table can be published. All '
        'three tables print on NID DEC 26: the MPQA table flags 55 UCs in 17 districts (48 '
        'need improvement, 7 serious), all 55 carry trigger feedback, and 5 are ready for '
        'revalidate. The ICM trigger flags 321 UCs for a poorly covered area and 109 for a '
        'missed area, 50 met both, so 380 distinct UCs and 324 with feedback. Administrative '
        'coverage flags 120 UCs below 70% and 45 above 115% (165), and the portal records no '
        'feedback column for this trigger. The portal\'s own total row prints 168 missed and '
        '554 poorly covered areas - area counts, never UC counts; the UC tallies above come '
        'from the UC-wise rows.')

tables = {}
for tid in ('mpqa', 'icm', 'admin'):
    rows = []
    for r in raw[tid]:
        d = REMAP.get(r[0], r[0])
        if d != r[0]:
            print('remap %s -> %s (%s)' % (r[0], d, tid))
        rows.append([d] + list(r[1:]))
    pub = published[tid]
    # The portal's Total row prints no per-trigger counts (those cells are text), so the
    # cache total is the sum of the district rows and extract_trig's equality assert is the
    # transcription check, not a second source.
    tot = ['Total'] + [sum(r[i] for r in rows) for i in (1, 2, 3, 4)]
    tables[tid] = {'camp': pub['camp'], 'rule': pub['rule'], 'cols': pub['cols'],
                   'rows': rows, 'tot': tot}
    print('%-6s rows %d a %d b %d tot %d fb %d'
          % (tid, len(rows), sum(r[1] for r in rows), sum(r[2] for r in rows),
             sum(r[3] for r in rows), sum(r[4] for r in rows)))

snap = {
    'src': TRIG['src'],
    'asof': '2026-12-16',
    'note': NOTE,
    'tables': tables,
}
io.open(OUT, 'w', encoding='utf-8', newline='\n').write(json.dumps(snap, ensure_ascii=False, separators=(',', ':')))
print('wrote %s %d bytes | uc %d reval %d portalTot %r'
      % (os.path.basename(OUT), os.path.getsize(OUT), raw['uc'], raw['reval'], raw['portalTot']))
