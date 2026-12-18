# -*- coding: utf-8 -*-
"""Gate the four 18-Dec-2026 evening builds before committing.

Proves, on the bytes actually written: the three clones are identical; every file is pure CRLF; the transit
payload parses to the figures the sheet was read at (including the day-7 column that opened this round and the
now-empty restatement line); the SBC literal carries the 18:18 read with its five restated Khyber records; and
none of the hand-built UI that a block-level patch used to destroy is still standing by accident.
"""
import ast
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

FILES = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']
CRLF = '\r\n'
STAMP = '18-Dec-2026 18:40'
TRANSIT_READ = "const CTRAN={read:'2026-12-18',"
SBC_READ = '2026-12-18T18:18:18+05:00'
MORNING_REST = 'NOWSHERA (2 rows: 91, 92)'
WPS = re.compile(r'\[[^\[\]]*(?:\[[^\]]*\][^\[\]]*)*\]')

WANT = dict(
    reg=19, reg_teams=618, reg_members=1236,
    spots=560, identities=531, dup_rows=29, dup_children=3873,
    filed_rows=492, filed_children=96979, blank_codes=19, max_day=7,
    day_spots={1: 492, 2: 492, 3: 469, 4: 190, 5: 173, 6: 97, 7: 48},
    day_new={1: 38327, 2: 28407, 3: 25434, 4: 2737, 5: 1054, 6: 788, 7: 232},
)
# Sheet-side audit figures the payload cannot carry (the tab's own total column is not installed), so they are
# proven against the read capture and then pinned here; SOURCES.md quotes the same numbers.
CAPTURE = os.path.join(HERE, 'out', 'ctran_1218h.json')
WANT_AUDIT = dict(district_fixed=2, total_gap_rows=0, total_gap=0, total_blank_rows=28,
                  total_blank_children=4571, zero_team_rows=0, zero_cells=75, districts=19,
                  repair_rows=7, repair_untested=[], repair_restated=[], repair_runs=[[114, 120, 2]],
                  repair_restored=2, repair_dropped=316, repair_delta=316)
WANT_SBC = dict(campaigns=27, rows=3145, target=4590983, covered=831748, missed=2790473,
                hh=1489320, postmissed=1780308)


def section(text, name):
    i = text.index(name + ':[') + len(name) + 2
    depth, j = 1, i
    while depth:
        if text[j] == '[':
            depth += 1
        elif text[j] == ']':
            depth -= 1
        j += 1
    return text[i:j - 1]


def rows(text, name, width):
    out = []
    for raw in WPS.findall(section(text, name)):
        py = re.sub(r'\bnull\b', 'None', raw.replace(CRLF, '\n'))
        row = ast.literal_eval(py)
        assert isinstance(row, list) and len(row) == width, (name, row[:4])
        out.append(row)
    return out


def day_spots(rs, n):
    return sum(1 for r in rs if len(r[6]) >= n and r[6][n - 1] is not None)


def day_new(rs, n):
    return sum(r[6][n - 1] for r in rs if len(r[6]) >= n and r[6][n - 1] is not None)


def check_transit(path, s, cap):
    assert s.count(TRANSIT_READ) == 1, '%s: transit header count %d' % (path, s.count(TRANSIT_READ))
    i = s.index(TRANSIT_READ)
    head = s[i:i + 4000]
    assert ",rest:''," in head, '%s: rest is not empty on the evening read' % path
    assert MORNING_REST not in s, '%s: the morning restatement line survived' % path
    assert 'KARAK rows 114-120' in head, '%s: the Karak disclosure sentence is gone' % path
    reg = rows(s[i:], 'reg', 5)
    sp = rows(s[i:], 'spots', 7)
    assert [list(r) for r in reg] == [list(r) for r in cap['reg']], '%s: reg differs from the 18:19 capture' % path
    assert [list(r) for r in sp] == [list(r) for r in cap['spots']], '%s: spots differ from the 18:19 capture' % path
    filed = [r for r in sp if len(r[6])]
    ids = {}
    for r in sp:
        k = (r[0], r[2], r[3])
        ids[k] = ids.get(k, 0) + 1
    dup = set(k for k, v in ids.items() if v > 1)
    seen, extra_rows, extra_children = set(), 0, 0
    for r in sp:
        k = (r[0], r[2], r[3])
        if k in dup:
            if k in seen:
                extra_rows += 1
                extra_children += sum(v for v in r[6] if v is not None)
            else:
                seen.add(k)
    got = dict(
        reg=len(reg), reg_teams=sum(r[1] for r in reg), reg_members=sum(r[2] for r in reg),
        spots=len(sp), identities=len(ids), dup_rows=extra_rows, dup_children=extra_children,
        filed_rows=len(filed), filed_children=sum(sum(v for v in r[6] if v is not None) for r in filed),
        blank_codes=sum(1 for r in sp if not r[2]),
        max_day=max(len(r[6]) for r in sp),
        day_spots={n: day_spots(filed, n) for n in range(1, 8)},
        day_new={n: day_new(filed, n) for n in range(1, 8)},
    )
    assert got == WANT, '%s:\n  got  %s\n  want %s' % (path, json.dumps(got, sort_keys=True),
                                                       json.dumps(WANT, sort_keys=True))
    for n in range(8, 11):
        assert day_spots(filed, n) == 0, '%s: day %d filed unexpectedly' % (path, n)
    assert sum(1 for r in filed for v in r[6] if v == 0) == cap['audit']['zero_cells'], \
        '%s: zero-day cells disagree with the capture audit' % path


def check_capture_audit():
    cap = json.load(io.open(CAPTURE, encoding='utf-8', newline=''))
    a = dict(cap['audit'])
    for k, v in WANT_AUDIT.items():
        assert a.get(k) == v, 'capture audit %s = %r, documented %r' % (k, a.get(k), v)
    assert cap['read'] == '2026-12-18' and cap['rest'] == '' and cap['filed'] == WANT['filed_children']
    return cap


def check_sbc(path, s):
    head = s[s.index('const SBC='):s.index('const SBC=') + 300]
    assert SBC_READ in head, '%s: SBC read is %r' % (path, head[:120])
    p = json.loads(dashpatch.get_payload(s, 'SBC'))
    rs = p['rows']
    got = dict(campaigns=len(p['campaigns']), rows=len(rs))
    for k in ('target', 'covered', 'missed', 'hh', 'postmissed'):
        got[k] = sum(r[k] for r in rs if isinstance(r.get(k), (int, float)))
    assert got == WANT_SBC, '%s:\n  got  %s\n  want %s' % (path, json.dumps(got, sort_keys=True),
                                                           json.dumps(WANT_SBC, sort_keys=True))
    tir = [r for r in rs if r['cp'] == '2026-12-nid' and r.get('c') == 33405005]
    assert len(tir) == 1 and (tir[0]['target'], tir[0]['covered'], tir[0]['missed'], tir[0]['hh']) == (1040, 0, 1040, 689), \
        '%s: the restated TIRAH MAIDAN row is %s' % (path, json.dumps(tir))
    assert p['campaigns'][0]['rows'] == 153, '%s: NID Dec 26 tab lost records' % path


def check_ui(path, s):
    for needle, why in (
        ('window.SBCAGG', 'the SBC deck bridge'),
        ('sbcDeckData', 'the SBC deck builder'),
        ('id="cdTranFix"', 'the transit disclosure slot'),
        ('function cdTranScoped()', 'the scoped transit view'),
        ('class="halarm"', 'the hub alarm rows'),
        ('hhSBC', 'the SBC home tile'),
        ('hhUCREG', 'the UC Register home tile'),
    ):
        assert needle in s, '%s: %s is missing (%s)' % (path, why, needle)
    assert s.count(STAMP) >= 1, '%s: stamp %s not present' % (path, STAMP)


def main():
    cap = check_capture_audit()
    print('OK capture  audit pinned (blank rows %d / %d children, zero cells %d, run %s, restated %d)' % (
        cap['audit']['total_blank_rows'], cap['audit']['total_blank_children'], cap['audit']['zero_cells'],
        cap['audit']['repair_runs'][0], len(cap['audit']['repair_restated'])))
    md5 = {}
    for f in FILES:
        p = os.path.join(REPO, f.replace('/', os.sep))
        raw = io.open(p, encoding='utf-8', newline='').read()
        assert CRLF in raw and raw.replace(CRLF, '').count('\n') == 0, '%s: bare LF present' % f
        b = raw.encode('utf-8')
        md5[f] = hashlib.md5(b).hexdigest()
        check_transit(f, raw, cap)
        check_sbc(f, raw)
        check_ui(f, raw)
        print('OK %-40s %11d chars %11d bytes  md5 %s' % (f, len(raw), len(b), md5[f][:12]))
    trio = [md5[f] for f in FILES[:3]]
    assert len(set(trio)) == 1, 'the three clones differ: %s' % trio
    assert md5[FILES[3]] != md5[FILES[0]], 'the internal build is a byte clone - VSHOWN/payloads lost'
    v = io.open(os.path.join(REPO, 'version.txt'), encoding='utf-8', newline='').read()
    assert STAMP in v, 'version.txt does not carry the new stamp'
    print('clones identical:', trio[0][:12])
    print('version.txt head:', v.split(CRLF)[0][:120])
    print('GATE PASSED - 4 variants, transit 96,979 / day 7 at 48 spots, SBC 3,145 rows at 18:18')


if __name__ == '__main__':
    main()
