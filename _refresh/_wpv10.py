# -*- coding: utf-8 -*-
import io, sys

TRIO = ['index.html', 'preview.html', 'public/index.html']
INT = 'Zero_Dose_Digitization_Dashboard.html'
FILES = TRIO + [INT]

NEW_PUB = ('{"dv": "BANNU", "d": "BANNU", "t": "BANNU", "u": "DIRMA KHEL", '
           '"c": "36101010", "mo": "2026-11", "on": "2026-11", "m": "exact", '
           '"pt": [117.5, 380.1], "ag": 60, "sx": "M", "ty": "WPV1", "zd": false, '
           '"ri": 3, "ipv": 2, "sia": 7}')
NEW_INT = NEW_PUB.replace('"on": "2026-11"', '"on": "2026-11-13"')

NEWH = ('{"dv": "BANNU", "d": "BANNU", "t": "BANNU", "u": "DIRMA KHEL", '
        '"c": "36101010", "on": "2026-11"}')

CAP1934_OLD = ('<div class="cap">From the EOC portal WPV and cVDPV line lists: WPV line list to '
               '06-Nov-2026 (EOC-confirmed to 01-Dec-2026), plus the Karak case (onset 08-Nov-2026) '
               'and the Tora Wela, Landi Kotal case in Khyber (onset 07-Nov-2026). "Zero-dose" = the '
               'same child (EPID) is on the ZD AFP list. The third Khyber case (onset 16-Oct-2026) has '
               'no OPV-dose entry on that export, so it is carried as not zero-dose until the doses are '
               'confirmed.</div>')
CAP1934_NEW = ('<div class="cap">From the EOC portal WPV and cVDPV line lists, read 07-Dec-2026: WPV '
               'onsets to 13-Nov-2026. "Zero-dose" = the same child (EPID) is on the ZD AFP list. The '
               'Bannu/Dirma Khel case (onset 13-Nov-2026) has RI 3, IPV 2 and SIA 7 doses on record, so '
               'it is carried as not zero-dose. The Khyber case with onset 16-Oct-2026 has no OPV-dose '
               'entry on the export, so it is carried as not zero-dose until the doses are confirmed.</div>')

HUB_OLD = ('<b>WPV register to 08-Nov-2026 (EOC-confirmed to 01-Dec-2026):</b> the latest case is Karak '
           '(S.G.Khel, Takht-e-Nasrati, onset 08-Nov-2026, zero-dose); the newest Khyber case is Tora '
           'Wela (Landi Kotal, onset 07-Nov-2026), and the Mastak UC case (Bara, onset 16-Oct-2026) is '
           'on the line list as well. All are counted in the cards, the onset trend and the district '
           'chart below.')
HUB_NEW = ('<b>WPV register to 13-Nov-2026 (portal read 07-Dec-2026):</b> the latest case is Bannu '
           '(Dirma Khel, onset 13-Nov-2026; RI 3, IPV 2 and SIA 7 doses, not zero-dose); the Karak case '
           '(S.G.Khel, Takht-e-Nasrati, onset 08-Nov-2026) is zero-dose, and the Khyber cases at Tora '
           'Wela (Landi Kotal, onset 07-Nov-2026) and Mastak (Bara, onset 16-Oct-2026) are on the '
           'register as well. All are counted in the cards, the onset trend and the district chart below.')

# (old, new, expected count) applied in order
COMMON = [
    ('"wlast": "08-Nov-26"', '"wlast": "13-Nov-26"', 1),
    ('"hist_from": "2019-01", "n": 176,', '"hist_from": "2019-01", "n": 177,', 1),
    ('{y:2026,dist:4,cases:9,m:3,f:6,lt2:7,zrd:0,ref:0,pas:9}',
     '{y:2026,dist:4,cases:10,m:4,f:6,lt2:7,zrd:0,ref:0,pas:10}', 1),
    (CAP1934_OLD, CAP1934_NEW, 1),
    ('EOC register, line list to 06-Nov-2026 (confirmed to 01-Dec-2026), incl. Karak and Tora Wela',
     'EOC register, onsets to 13-Nov-2026, read 07-Dec-2026', 2),
    ('plus the EOC WPV register (line list to 06-Nov-2026, confirmed to 01-Dec-2026, including the '
     'Karak and Tora Wela cases) for confirmed polio.',
     'plus the EOC WPV register (onsets to 13-Nov-2026, read 07-Dec-2026) for confirmed polio.', 1),
    (HUB_OLD, HUB_NEW, 1),
    ('WPV register to 08-Nov-2026 (EOC-confirmed to 01-Dec-2026)',
     'WPV register to 13-Nov-2026 (portal 07-Dec-2026)', 1),
    ('(KP & KPTD, read 9 Oct 2026)', '(KP & KPTD, read 7 Dec 2026)', 1),
    ('read 2026-10-09.', 'read 2026-12-07.', 1),
]

def run(path):
    t = io.open(path, encoding='utf-8', newline='').read()
    if t.count('const WPV = [') != 1:
        raise SystemExit('%s: WPV anchor not unique' % path)
    npub = NEW_INT if path == INT else NEW_PUB
    t = t.replace('const WPV = [', 'const WPV = [' + npub + ', ', 1)
    t = t.replace('const WPVH = [', 'const WPVH = [' + NEWH + ', ', 1)
    for old, new, n in COMMON:
        c = t.count(old)
        if c != n:
            raise SystemExit('%s: count %d != %d for %r' % (path, c, n, old[:70]))
        t = t.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='').write(t)
    print(path, 'ok', len(t))

for f in FILES:
    run(f)
