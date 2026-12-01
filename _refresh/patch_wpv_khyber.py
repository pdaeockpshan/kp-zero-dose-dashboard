"""Add the 9th confirmed 2026 WPV1 case (Khyber / Tora Wela, Landi Kotal) and fix the
confirmed-count cards so they read the EOC register instead of the lagging AFP master.

Public build: WPV + WPVH + KSOC 2026 row, two narrative captions, the AFP register caption,
the a3 card and the hsurv strip. No EPID and month-only onset in the public payload.
Internal build: WPV row only (with EPID and the exact onset); push_master regenerates the rest.

Person-level fields from the case report (child name, father's name, phone) are never written.
"""
import json
import os
import re
import sys

import srcutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'index.html')
INT = os.path.join(ROOT, 'Zero_Dose_Digitization_Dashboard.html')

N = 9
PUB_ROW = {"dv": "PESHAWAR", "d": "KHYBER", "t": "LANDI KOTAL", "u": "TORA WELA",
           "c": "33404077", "mo": "2026-11", "on": "2026-11", "m": "exact",
           "pt": [149.5, 295.1], "ag": 20, "sx": "F", "ty": "WPV1", "zd": False}
INT_ROW = dict(PUB_ROW, on="2026-11-07", ep="PAK/KP/34/26/170")
H_ROW = {"dv": "PESHAWAR", "d": "KHYBER", "t": "LANDI KOTAL", "u": "TORA WELA",
         "c": "33404077", "on": "2026-11"}

KSOC_OLD = '{y:2026,dist:4,cases:8,m:3,f:5,lt2:6,zrd:1,ref:0,pas:8}'
KSOC_NEW = '{y:2026,dist:4,cases:9,m:3,f:6,lt2:7,zrd:1,ref:0,pas:9}'

A3_OLD = ("el('a3').textContent=nf(B.cw);el('a3s').textContent=nf(B.c1)+' WPV1 \u00b7 '"
          "+nf(B.zw)+' zero-dose confirmed cases \u00b7 master + WPV line list to 06-Nov-2026 "
          "(EOC-confirmed to 01-Dec-2026)';")
A3_NEW = ("const Wg=WPV.filter(matchG);el('a3').textContent=nf(Wg.length);"
          "el('a3s').textContent=Wg.filter(r=>r.ty==='WPV1').length+' WPV1 \u00b7 '"
          "+Wg.filter(r=>r.zd).length+' zero-dose confirmed \u00b7 EOC register, line list to "
          "06-Nov-2026 (confirmed to 01-Dec-2026), incl. Karak and Tora Wela';")

HS_OLD = ("['Confirmed polio 2026',nf(B.cw),'master + WPV line list to 06-Nov-2026 "
          "(EOC-confirmed to 01-Dec-2026)','#b91c1c']")
HS_NEW = ("['Confirmed polio 2026',nf(W.length),'EOC register, line list to 06-Nov-2026 "
          "(confirmed to 01-Dec-2026), incl. Karak and Tora Wela','#b91c1c']")

HINT_OLD = ("plus the EOC WPV line list to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026) "
            "for confirmed polio")
HINT_NEW = ("plus the EOC WPV register (line list to 06-Nov-2026, confirmed to 01-Dec-2026, "
            "including the Karak and Tora Wela cases) for confirmed polio")

CAP_OLD = ("WPV line list to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026), plus the Karak case "
           "(onset 08-Nov-2026).")
CAP_NEW = ("WPV line list to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026), plus the Karak case "
           "(onset 08-Nov-2026) and the Tora Wela, Landi Kotal case in Khyber "
           "(onset 07-Nov-2026).")

HUB_OLD = ("<b>WPV register to 08-Nov-2026 (EOC-confirmed to 01-Dec-2026):</b> the latest case "
           "is Karak (S.G.Khel, Takht-e-Nasrati, onset 08-Nov-2026, zero-dose); the third Khyber "
           "case (Mastak UC, Bara, onset 16-Oct-2026) is also on the line list. Both are counted "
           "in the cards, the onset trend and the district chart below.")
HUB_NEW = ("<b>WPV register to 08-Nov-2026 (EOC-confirmed to 01-Dec-2026):</b> the latest case "
           "is Karak (S.G.Khel, Takht-e-Nasrati, onset 08-Nov-2026, zero-dose); the newest Khyber "
           "case is Tora Wela (Landi Kotal, onset 07-Nov-2026), and the Mastak UC case (Bara, "
           "onset 16-Oct-2026) is on the line list as well. All are counted in the cards, the "
           "onset trend and the district chart below.")

SRC_OLD = "WPV line list to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026), weekly log"
SRC_NEW = "WPV register to 08-Nov-2026 (EOC-confirmed to 01-Dec-2026), weekly log"


def arr_span(text, name):
    m = re.search(r'const ' + name + r' = (\[.*?\]);', text, re.S)
    if not m:
        raise SystemExit('ABORT: %s array not found' % name)
    i, e = m.span(1)
    return i, e


def load_arr(text, name):
    i, e = arr_span(text, name)
    raw = text[i:e]
    arr = json.loads(raw)
    # canonical check: the payload must round-trip byte for byte
    if json.dumps(arr) != raw:
        raise SystemExit('ABORT: %s is not canonical JSON; refusing to re-dump it' % name)
    return i, e, arr


def dump_arr(arr):
    return json.dumps(arr)


def add_rows(text, name, row, idx=1):
    i, e, arr = load_arr(text, name)
    hit = [r for r in arr if r.get('c') == row['c'] and str(r.get('on', '')).startswith('2026-11')]
    if hit:
        return text, 0
    arr.insert(idx, dict(row))
    return text[:i] + dump_arr(arr) + text[e:], 1


def sub1(text, old, new, what):
    n = text.count(old)
    if n == 0:
        if text.count(new):
            return text, 0
        raise SystemExit('ABORT: %s anchor not found' % what)
    if n > 1:
        raise SystemExit('ABORT: %s anchor occurs %d times' % (what, n))
    return text.replace(old, new, 1), 1


def check_crlf(rel, text):
    if not text or text.count('\n') != text.count('\r\n'):
        raise SystemExit('ABORT: %s has LF-only or mixed line endings' % rel)


def write(rel, path, text, before):
    check_crlf(rel, text)
    if len(text) == before:
        print('%-42s unchanged' % rel)
        return
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    os.replace(tmp, path)
    print('%-42s %s -> %s bytes (%+d)' % (rel, format(before, ','), format(len(text), ','),
                                          len(text) - before))


def check_register(text, name, expect):
    _, _, arr = load_arr(text, name)
    if len(arr) != expect:
        raise SystemExit('ABORT: %s has %d rows, expected %d' % (name, len(arr), expect))
    tot = {}
    for r in arr:
        y = str(r.get('on', ''))[:4]
        tot[y] = tot.get(y, 0) + 1
    if tot.get('2026') != N:
        raise SystemExit('ABORT: %s carries %s 2026 rows, expected %d' % (name, tot.get('2026'), N))
    print('%-42s %d rows, 2026=%d, 2026 districts=%s'
          % (name, len(arr), tot['2026'],
             sorted({r['d'] for r in arr if str(r.get('on', '')).startswith('2026')})))
    return arr


def main():
    pub = srcutil.read_text(PUB)
    pub_before = len(pub)
    if '34026/170' in pub or '34/26/170' in pub:
        pass  # EPID must never appear in the public build; asserted below
    if 'PAK/KP/34/26/170' in pub:
        raise SystemExit('ABORT: EPID leaked into the public build')

    pub, a = add_rows(pub, 'WPV', PUB_ROW)
    pub, b = add_rows(pub, 'WPVH', H_ROW)
    if pub.count(KSOC_OLD):
        pub = pub.replace(KSOC_OLD, KSOC_NEW, 1)
        c = 1
    elif pub.count(KSOC_NEW):
        c = 0
    else:
        raise SystemExit('ABORT: KSOC 2026 row not found')
    pub, d = sub1(pub, A3_OLD, A3_NEW, 'renderAFPMaster a3')
    pub, e = sub1(pub, HS_OLD, HS_NEW, 'hsurvStrip confirmed card')
    pub, f = sub1(pub, HINT_OLD, HINT_NEW, 'aHint register sentence')
    pub, g = sub1(pub, CAP_OLD, CAP_NEW, 'AFP register caption')
    pub, h = sub1(pub, HUB_OLD, HUB_NEW, 'hsurv hub caption')
    pub, i = sub1(pub, SRC_OLD, SRC_NEW, 'round-brief sources line')
    print('public edits: WPV +%d, WPVH +%d, KSOC %d, a3 %d, strip %d, hint %d, cap %d, hub %d, src %d'
          % (a, b, c, d, e, f, g, h, i))
    check_register(pub, 'WPV', N)
    check_register(pub, 'WPVH', 179)

    pin = srcutil.read_text(INT)
    int_before = len(pin)
    pin, j = add_rows(pin, 'WPV', INT_ROW)
    print('internal edits: WPV +%d' % j)
    _, _, iw = load_arr(pin, 'WPV')
    if iw[1].get('ep') != 'PAK/KP/34/26/170' or iw[1].get('on') != '2026-11-07':
        raise SystemExit('ABORT: internal row landed out of order or without EPID/onset')
    check_register(pin, 'WPV', N)

    write('index.html', PUB, pub, pub_before)
    write('Zero_Dose_Digitization_Dashboard.html', INT, pin, int_before)


if __name__ == '__main__':
    sys.exit(main())
