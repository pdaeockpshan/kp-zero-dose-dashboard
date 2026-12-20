# -*- coding: utf-8 -*-
"""20-Dec-2026 round, part 2: install the control-room trigger read and the transit register read.

Two const splices into the master index.html, nothing else:

  TRIG    six district tables re-based on the 20-Dec built-in-browser read of the portal's UC-wise
          trigger view (472 UC rows / 36 districts), with a new scopeNote and a note whose every
          figure is derived in this script.
  CTRAN   the approved-transit register re-keyed for the 20-Dec sheet read (19 district lines,
          560 spots, day columns 7 -> 9, filed 96,979 -> 97,989).

No JS is edited: the trigger chips, the home #trigStatus span, the pendency popovers, the deck and
every transit caption read these consts at render time.

Usage:  python _trigctran_1220.py          dry-run, prints the diff and proves the asserts
          python _trigctran_1220.py --apply  backs up index.html, then writes it
"""
import io
import json
import os
import re
import shutil
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, 'index.html')
TRIGJSON = os.path.join(HERE, 'out', 'trig_1220.json')
BLOCK = os.path.join(HERE, 'out', 'ctran_block_1220.js')
CTJ = os.path.join(HERE, 'out', 'ctran_1220.json')
CAP = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap\trig_live_1220.tsv'
DECODER = json.JSONDecoder()

TA = 'const TRIG = '
CA = 'const CTRAN='
SRC = 'EOC portal - Control Room Trigger Feedback (https://www.eoc.gov.pk/trigger/feedback/)'
SCOPE = ('Portal Day 1 selection only. Days 2-9 of the NID DEC 26 window were not queried on '
         '20-Dec; this does not establish zero triggers on those days.')
NOTE = (
    "Read 20-Dec-2026 from the portal's Control Room Trigger Feedback page in the built-in browser - "
    "province KP, NID DEC 26 campaign, the portal's Day 1 filter, UC-wise view, 472 UC rows across 36 "
    "districts, rolled up to districts here. Six tables publish. The register shrank 481 -> 472 rows "
    "since the 17-Dec (10:32 PKT) export read, and the whole fall sits in the three registers that "
    "carry no portal feedback field: missed children covered 10 -> 6 UCs, still Not Available 16 -> 4 "
    "and still refusing 3 -> 1, while the answered registers held or grew. MPQA is unchanged row for "
    "row: 55 UCs in 17 districts (48 need improvement, 7 serious), all 55 carrying feedback and 5 "
    "marked ready for revalidate, so an answered trigger stays on the portal register until the "
    "control room revalidates it. The ICM trigger raises 325 poorly-covered and 106 missed-area flags, "
    "56 UCs met both, so 431 flags sit on 375 distinct UCs and 368 carry feedback - 12 feedbacks "
    "entered since 17-Dec, pending 18 -> 7. Administrative coverage flags 57 UCs below 70% and 58 "
    "above 115% (115, up from 110) in 24 districts, down from 26. No district entered a register "
    "between the two reads: Chitral Lower left the page entirely, Chitral Upper left the missed-area "
    "flag and the admin register, Waziristan (North) left missed children covered and Peshawar left "
    "both still-NA and still-refusal. Khyber cleared most of its unfeedbacked flags (missed children "
    "covered 4 -> 1, still Not Available 5 -> 1) and Peshawar's admin flags are now 7 above 115% "
    "with none below 70% (the 17-Dec read had 1 below and 1 above). The three unfeedbacked registers now read 10.29-24.05% missed "
    "children covered, 10.51-17.91% still Not Available and 6.67% still refusing; each of their two "
    "columns is a severity cut of ours, named as such in the caption, never a portal threshold. 612 "
    "flags and 556 UC-trigger pairs across the 472 distinct councils, so a council can and does appear "
    "in more than one table. The portal's own total row prints 165 missed and 567 poorly covered areas "
    "- area counts, never UC counts; every UC tally above comes from the UC-wise rows."
)

OLD_TOT = {'mpqa': [48, 7, 55, 55], 'icm': [322, 107, 374, 356], 'admin': [60, 50, 110, 0],
           'mcov': [4, 6, 10, 0], 'stillna': [11, 5, 16, 0], 'stillref': [1, 2, 3, 0]}
NEW_TOT = {'mpqa': [48, 7, 55, 55], 'icm': [325, 106, 375, 368], 'admin': [57, 58, 115, 0],
           'mcov': [3, 3, 6, 0], 'stillna': [2, 2, 4, 0], 'stillref': [0, 1, 1, 0]}
NEW_ND = {'mpqa': 17, 'icm': 34, 'admin': 24, 'mcov': 4, 'stillna': 3, 'stillref': 1}


def read_crlf(path):
    with io.open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    crlf = text.count('\r\n')
    if text.count('\r') != crlf or text.count('\n') != crlf:
        raise SystemExit('ERR %s is not uniformly CRLF' % path)
    return text.replace('\r\n', '\n')


def write_crlf(path, text):
    if '\r' in text:
        raise SystemExit('ERR stray CR in the patched text')
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text.replace('\n', '\r\n'))


def span_of(text, anchor):
    if text.count(anchor) != 1:
        raise SystemExit('ERR %r appears %d times' % (anchor, text.count(anchor)))
    i = text.index(anchor) + len(anchor)
    return i


def capture():
    """Re-derive the portal read straight from the browser capture, ignoring both JSONs."""
    rows = [l.rstrip('\n').rstrip('\r').split('\t')
            for l in io.open(CAP, encoding='utf-8')]
    assert len(rows) == 475 and len(rows[0]) == 12, len(rows)
    data = rows[2:474]
    assert len(data) == 472 and rows[474][0] == 'Total'
    assert len({r[4].strip() for r in data}) == 472, 'a UC code repeats on the register'

    def num(x):
        x = x.strip()
        return float(x) if re.match(r'^-?[0-9.]+$', x) else 0.0

    flag = lambda r: bool(r[5].strip() or r[9].strip() or r[16].strip()
                          or r[23].strip() not in ('', '0') or r[25].strip() not in ('', '0')
                          or r[27].strip() not in ('', '0') or r[29].strip() not in ('', '0'))
    assert all(flag(r) for r in data), 'a register row carries no trigger flag'
    tot = {k: 0 for k in ('missed_area', 'poor_area')}
    tot['missed_area'] = int(sum(num(r[15]) for r in data))
    tot['poor_area'] = int(sum(num(r[22]) for r in data))
    assert tot['missed_area'] == int(rows[474][15]) == 165, tot
    assert tot['poor_area'] == int(rows[474][22]) == 567, tot
    NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())
    dists = {NK(r[1]) for r in data}
    assert len(dists) == 36 and 'CHITRALLOWER' not in dists, len(dists)
    m = lambda r, c: r[c].strip() not in ('', '0')
    counts = {
        'mpqa': [sum(1 for r in data if r[5].strip().lower() == 'need improvement'),
                 sum(1 for r in data if r[5].strip().lower() == 'serious issues')],
        'icm': [sum(1 for r in data if r[16].strip()), sum(1 for r in data if r[9].strip())],
        'admin': [sum(1 for r in data if m(r, 23) and num(r[24]) < 70),
                  sum(1 for r in data if m(r, 23) and num(r[24]) > 115)],
    }
    counts['icm'] += [sum(1 for r in data if r[9].strip() or r[16].strip()),
                      sum(1 for r in data if (r[9].strip() and m(r, 10)) or (r[16].strip() and m(r, 17)))]
    counts['mpqa'] += [counts['mpqa'][0] + counts['mpqa'][1],
                       sum(1 for r in data if r[5].strip() and m(r, 6))]
    counts['admin'] += [sum(1 for r in data if m(r, 23)), 0]
    bands = {
        'mcov': (lambda v: v < 15, lambda v: 15 <= v < 25, lambda v: v < 25),
        'stillna': (lambda v: 10 <= v < 12, lambda v: v >= 12, lambda v: v >= 10),
        'stillref': (lambda v: 5 <= v < 6, lambda v: v >= 6, lambda v: v >= 5),
    }
    col = {'mcov': (25, 26), 'stillna': (27, 28), 'stillref': (29, 30)}
    rng = {}
    for tid, (nc, vc) in col.items():
        lo, hi, bound = bands[tid]
        vals = [num(r[vc]) for r in data if m(r, nc)]
        counts[tid] = [sum(1 for v in vals if lo(v)), sum(1 for v in vals if hi(v)),
                       len(vals), 0]
        assert all(bound(v) for v in vals), (tid, min(vals), max(vals))
        assert all(lo(v) or hi(v) for v in vals), (tid, vals)
        rng[tid] = (min(vals), max(vals))
    assert counts == {k: v for k, v in NEW_TOT.items()}, counts
    rfr = sum(1 for r in data if m(r, 7))
    assert rfr == 5
    codes = {r[4].strip() for r in data}
    assert len(codes) == len(data) == 472
    both = sum(1 for r in data if r[9].strip() and r[16].strip())
    assert both == 56, both
    return counts, rng, tot, rfr, len(data), len(dists), codes, both


def main():
    apply = '--apply' in sys.argv[1:]
    counts, rng, areas, rfr, urows, ndists, codes, both = capture()

    new = json.loads(io.open(TRIGJSON, encoding='utf-8').read())
    assert new['ucRows'] == urows == len(new['uc']) == 472
    assert set(new['uc']) == codes, 'the derived register is not the captured set of councils'
    assert sum(new['icmBoth'].values()) == both == 56, new['icmBoth']
    assert new['installed'] == {'asof': '2026-12-17', 'day': 1, 'tot': OLD_TOT, 'uc': 481}, new['installed']
    assert new['kp'] == NEW_TOT, new['kp']
    assert new['rfr'] == rfr
    assert int(new['totalRow'][15]) == areas['missed_area'] and int(new['totalRow'][22]) == areas['poor_area']
    for tid, v in new['kp'].items():
        d = new['tables'][tid]
        assert [sum(x[j] for x in d.values()) for j in range(4)] == v, tid
        assert len(d) == NEW_ND[tid], (tid, len(d))

    ct = json.loads(io.open(CTJ, encoding='utf-8').read())
    blk = io.open(BLOCK, encoding='utf-8').read()
    assert '\r' not in blk, 'the generated transit block must be LF-only before splicing'
    blk = blk.rstrip('\n')
    assert blk.startswith(CA) and blk.endswith('};')
    assert ct['read'] == '2026-12-20' and len(ct['reg']) == 19 and len(ct['spots']) == 560
    perday = [x['children'] for x in ct['days']]
    assert [x['day'] for x in ct['days']] == list(range(1, len(perday) + 1))
    assert len(perday) == 9 and perday == [38327, 28407, 25434, 2737, 1057, 968, 618, 365, 76], perday
    assert ct['filed'] == 97989 == sum(perday) and ct['teams'] == 650
    assert sum(sum(r[6]) for r in ct['spots']) == ct['filed']
    assert sum(r[5] for r in ct['spots']) == ct['teams']

    text = read_crlf(MASTER)
    before = len(text), os.path.getsize(MASTER)

    # ---- the installed TRIG, exactly as the 17-Dec round left it ----------------
    s1 = span_of(text, TA)
    while text[s1].isspace():
        s1 += 1
    old, e1 = DECODER.raw_decode(text, s1)
    assert text[e1:e1 + 1] == ';', 'const TRIG is not terminated by ;'
    e1 += 1
    assert set(old) == {'src', 'asof', 'day', 'scopeNote', 'uc', 'note', 't'}
    assert old['src'] == SRC and old['asof'] == '2026-12-17' and old['day'] == 1 and old['uc'] == 481
    assert '10:32 PKT' in old['note']
    assert [x['id'] for x in old['t']] == ['mpqa', 'icm', 'admin', 'mcov', 'stillna', 'stillref']
    assert {x['id']: x['tot'] for x in old['t']} == OLD_TOT
    old_tab = {x['id']: x for x in old['t']}
    moved = {}
    for tid, tab in old_tab.items():
        assert tab['camp'] == 'NID Dec-26' and tab['l'].endswith(' trigger')
        assert set(tab['d']) >= set(new['tables'][tid]), (tid, 'a district entered the register')
        for k in tab['d']:
            if k in new['tables'][tid] and tab['d'][k] != new['tables'][tid][k]:
                moved.setdefault(tid, []).append((k, tab['d'][k], new['tables'][tid][k]))
    exits = {tid: sorted(set(old_tab[tid]['d']) - set(new['tables'][tid])) for tid in old_tab}
    assert exits['admin'] == ['CHITRALLOWER', 'CHITRALUPPER'], exits
    assert exits['mcov'] == ['WAZIR-N'] and exits['stillna'] == ['PESHAWAR'] and exits['stillref'] == ['PESHAWAR']
    assert not exits['mpqa'] and not exits['icm']
    assert [x for x in moved.get('mpqa', [])] == []

    tabs = []
    for tid in ('mpqa', 'icm', 'admin', 'mcov', 'stillna', 'stillref'):
        pub = old_tab[tid]
        d = {k: list(v) for k, v in new['tables'][tid].items()}
        t = {'id': tid, 'l': pub['l'], 'camp': pub['camp'], 'rule': pub['rule'], 'cols': pub['cols']}
        if 'cut' in pub:
            t['cut'] = pub['cut']
        t['tot'] = [sum(v[j] for v in d.values()) for j in range(4)]
        t['d'] = d
        tabs.append(t)
    flags = sum(t['tot'][0] + t['tot'][1] for t in tabs)
    pairs = sum(t['tot'][2] for t in tabs)
    assert (flags, pairs) == (612, 556), (flags, pairs)
    assert sum(1 for t in tabs if 'cut' in t) == 3
    for frag, val in (('472 UC rows', urows), ('36 districts', ndists), ('612 flags', flags),
                      ('556 UC-trigger pairs', pairs), ('165 missed', areas['missed_area']),
                      ('567 poorly covered', areas['poor_area'])):
        assert frag in NOTE, frag

    payload = {'src': SRC, 'asof': '2026-12-20', 'day': 1, 'scopeNote': SCOPE, 'uc': urows,
               'note': NOTE, 't': tabs}
    lit = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    assert json.loads(lit) == payload

    # ---- the installed CTRAN ---------------------------------------------------
    c0 = span_of(text, CA)
    cA = c0 - len(CA)
    assert text[cA:c0] == CA and text[c0] == '{', 'unexpected const CTRAN opener'
    assert text[c0:c0 + len("{read:'2026-12-18'")] == "{read:'2026-12-18'", 'unexpected installed transit vintage'
    c1 = text.index('\n};\n', c0) + 4
    assert text[c1:c1 + len('function cdTranScoped(){')] == 'function cdTranScoped(){'
    old_blk = text[cA:c1]
    assert len(re.findall(r"^\s*\['", old_blk[old_blk.index('spots:'):], re.M)) == 560
    assert old_blk.rstrip().endswith('};')

    order = sorted([(s1, e1), (cA, c1)])
    assert order[0][1] <= order[1][0], 'the two const spans overlap'

    # e1 already sits past the terminating ';', so the literal has to carry it back
    litj = lit + ';'
    patched = text[:s1] + litj + text[e1:cA] + blk + '\n' + text[c1:]
    assert patched.count(TA) == 1 and patched.count(CA) == 1
    assert len(re.findall(r"^\s*\['", patched[patched.index('spots:', patched.index(CA)):
                                               patched.index('\n};', patched.index(CA))], re.M)) == 560
    assert patched.count('const PENDTABS') == 1 and patched.count('const TRIGFB') == 1
    assert blk.count(CA) == 1 and blk.startswith(CA) and blk.endswith('};')
    # nothing outside the two const spans may move, so compare the three untouched segments
    assert patched[:s1] == text[:s1]
    assert patched[s1 + len(litj):s1 + len(litj) + (cA - e1)] == text[e1:cA]
    assert patched.endswith(text[c1:])
    KC = patched.index(CA)
    assert patched[KC:KC + len(blk)] == blk and patched[KC + len(blk)] == '\n'
    FN = 'function cdTranScoped(){'
    assert patched[KC + len(blk) + 1:KC + len(blk) + 1 + len(FN)] == FN
    assert patched.count(CA) == 1 and blk.count(CA) == 1
    reparsed, rend = DECODER.raw_decode(patched, s1)
    assert reparsed == payload and patched[rend:rend + 1] == ';', 'the spliced TRIG does not re-parse'
    assert patched[rend + 1:rend + 2] == '\n', 'the spliced TRIG is not followed by a newline'

    print('TRIG  %d -> %d chars   CTRAN %d -> %d chars' % (e1 - s1, len(litj), c1 - cA, len(blk) + 1))
    print('      %d UC rows / %d districts / %d flags / %d UC-trigger pairs / %d areas (missed+poor %d/%d)'
          % (urows, ndists, flags, pairs, areas['missed_area'] + areas['poor_area'],
             areas['missed_area'], areas['poor_area']))
    for t in tabs:
        print('   %-9s tot %-16s districts %2d  %s' % (t['id'], t['tot'], len(t['d']),
                                                       'no portal feedback field' if 'cut' in t or t['id'] == 'admin' else 'feedback carried'))
        if t['id'] in moved:
            for k, a, b in moved[t['id']]:
                print('        %-16s %s -> %s' % (k, a, b))
        if exits[t['id']]:
            print('        left the register: %s' % ', '.join(exits[t['id']]))
    print('      ranges mcov %.2f-%.2f  stillNA %.2f-%.2f  stillRef %.2f-%.2f  rfr %d'
          % (rng['mcov'][0], rng['mcov'][1], rng['stillna'][0], rng['stillna'][1],
             rng['stillref'][0], rng['stillref'][1], rfr))
    print('CTRAN read 2026-12-18 -> 2026-12-20, day columns 7 -> %d, filed 96,979 -> %s, teams %d'
          % (len(perday), '{:,}'.format(ct['filed']), ct['teams']))
    print('      per-day filed %s' % perday)

    if not apply:
        print('\nDRY RUN. Nothing written.')
        return

    stamp = time.strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(HERE, '_bak_index_before_trigctran_%s.html' % stamp)
    shutil.copyfile(MASTER, bak)
    write_crlf(MASTER, patched)

    chk = read_crlf(MASTER)
    assert chk == patched, 'the file on disk is not the patched text'
    i2 = span_of(chk, TA)
    while chk[i2].isspace():
        i2 += 1
    again, e2 = DECODER.raw_decode(chk, i2)
    assert again == payload and chk[e2:e2 + 1] == ';'
    k0 = span_of(chk, CA) - len(CA)
    k1 = chk.index('\n};\n', k0 + len(CA)) + 4
    assert chk[k0:k1] == blk + '\n'
    assert chk[k1:k1 + len(FN)] == FN
    for tag in ('id="trigStatus"', 'const PENDTABS', "read:'2026-12-20'", "'stillref'"):
        assert chk.count(tag) >= 1, tag
    print('\nOK wrote index.html: %d chars / %d bytes (was %d / %d)' % (len(chk), os.path.getsize(MASTER),
                                                                       before[0], before[1]))
    print('   backup %s' % os.path.basename(bak))
    print('   no variant sync, no commit, no publishing performed.')


if __name__ == '__main__':
    main()
