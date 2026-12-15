# -*- coding: utf-8 -*-
"""Patch the 15-Dec-2026 form-200 validation reads into the register payloads and prose.

The Nov block is REPLACED, not merged: the 07-Dec-2026 read (781 children) is a strict subset of the
15-Dec combined post-round read, so summing would double-count it. SNID Sep-26 and KP Special
Aug-Sep-3 receive only the records no earlier export carried (47 and 9), taken from _val_dec15.json.

Excluded and disclosed instead of published: 446 in-round SNID Nov-26 self-validations (the round's
own teams, PerviousActivityName = SNID November 2026) and 49 rows naming a still-running round.
"""
import io
import json
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch as dp  # noqa: E402
from _val_nov_ingest import merge  # noqa: E402

NOV = 'SNID Nov 2026'
SEP = 'SNID Sep 2026'
AUG3 = 'KP Special Aug-Sep 2026-3'
CRLF = '\r\n'
SRC = os.path.join(HERE, '_val_dec15.json')


def dumps(o):
    t = json.dumps(o, ensure_ascii=False)
    assert '\n' not in t and '\r' not in t
    return t.replace('</', '<\\/')


def pure_crlf(text):
    assert CRLF in text
    remainder = text.replace(CRLF, '')
    assert '\r' not in remainder and '\n' not in remainder, 'Not pure CRLF'


def put(s, name, payload):
    i, e = dp.payload_span(s, name)
    return s[:i] + dumps(payload) + s[e:]


def one(s, old, new, label):
    n = s.count(old)
    assert n == 1, ('%s: anchor found %d times' % (label, n))
    return s.replace(old, new, 1)


def many(s, old, new, n, label):
    c = s.count(old)
    assert c == n, ('%s: expected %d anchors, found %d' % (label, n, c))
    return s.replace(old, new)


def stat(rows):
    n = sum(r['n'] for r in rows)
    return {'n': n, 'f': sum(r['f'] for r in rows), 'u': len({r['c'] for r in rows}),
            'd': len({r['d'] for r in rows}), 'vy': sum(r['vy'] for r in rows),
            'du': sum(r['du'] for r in rows),
            'p': (100.0 * sum(r['vy'] for r in rows) / n) if n else 0.0}


def main():
    apply = '--apply' in sys.argv
    path = os.path.join(REPO, 'index.html')
    s = io.open(path, encoding='utf-8', newline='').read()
    pure_crlf(s)

    VAL = json.loads(dp.get_payload(s, 'VAL'))
    VCH = json.loads(dp.get_payload(s, 'VCH'))
    VUC = json.loads(dp.get_payload(s, 'VUC'))
    VCAMP = json.loads(dp.get_payload(s, 'VCAMP'))
    # The three payloads are already in the spaced style this writer emits, so an untouched payload
    # must round-trip byte-for-byte; otherwise the diff would be formatting, not data.
    for nm, obj in (('VAL', VAL), ('VCH', VCH), ('VUC', VUC), ('VCAMP', VCAMP)):
        i, e = dp.payload_span(s, nm)
        assert dumps(obj) == s[i:e], '%s serializer style differs from the file' % nm

    d = json.load(io.open(SRC, encoding='utf-8'))
    nov_val = [r for r in d['VAL'] if r['cp'] == NOV]
    aug_val = [r for r in d['DVAL'] if r['cp'] == AUG3]
    sep_val = [r for r in d['DVAL'] if r['cp'] == SEP]
    nov_vch = [r for r in d['VCH'] if r['cp'] == NOV]
    fresh_vch = [r for r in d['DVCH'] if r['cp'] in (SEP, AUG3)]
    keys = set(VAL[0])
    assert all(set(r) == keys for r in nov_val + sep_val + aug_val), 'VAL schema drift'
    assert all(set(r) == set(VCH[0]) for r in nov_vch + fresh_vch), 'VCH schema drift'
    assert sum(r['n'] for r in sep_val) == 47 and sum(r['n'] for r in aug_val) == 9
    assert len(nov_vch) == 341 and len(fresh_vch) == 14

    # ---- VAL ------------------------------------------------------------------
    old_nov = [r for r in VAL if r['cp'] == NOV]
    assert (len(old_nov), sum(r['n'] for r in old_nov)) == (96, 781)
    VAL2, added = merge([r for r in VAL if r['cp'] != NOV], sep_val + aug_val, None)
    VAL2 = VAL2 + nov_val
    assert len(VAL2) == len(VAL) - 96 + added + len(nov_val)
    reg, nov = stat(VAL2), stat(nov_val)
    sep2, aug2 = stat([r for r in VAL2 if r['cp'] == SEP]), stat([r for r in VAL2 if r['cp'] == AUG3])
    assert reg['n'] == 21709 - 781 + 47 + 9 + 1814
    assert len({r['cp'] for r in VAL2}) == 8
    assert not any(r['c'] not in VUC and r['c'] not in d['UCI'] for r in VAL2), 'UC without a label'

    # ---- VCH ------------------------------------------------------------------
    old_vnov = [r for r in VCH if r['cp'] == NOV]
    assert len(old_vnov) == 145
    VCH2 = [r for r in VCH if r['cp'] != NOV] + nov_vch + fresh_vch
    assert len(VCH2) == len(VCH) - 145 + 341 + 14
    assert not any('nm' in r or 'fn' in r for r in VCH2), 'names in VCH'
    assert not any(r['cd'] or r['mo'] for r in VCH2), 'card/contact values in VCH'

    # ---- VUC ------------------------------------------------------------------
    VUC2 = dict(VUC)
    newuc = 0
    for c, row in d['UCI'].items():
        if c not in VUC2:
            VUC2[c] = row
            newuc += 1
        else:
            assert VUC2[c] == row, 'UC label changed for %s' % c

    # ---- VCAMP ----------------------------------------------------------------
    pdate = lambda t: datetime.strptime(t, '%d-%b-%Y')  # noqa: E731
    span_all, span_fresh = d['span_all'], d['span_fresh']
    assert span_all[NOV] == d['nov_span'] and span_all[NOV][0][:2] + '-Nov' == '20-Nov'
    # Entry dates come from the records, not from VCH, which only carries flagged rows.
    last = max((v[1] for v in span_all.values()), key=pdate)
    assert (max(r['dt'] for r in VCH2 if r.get('dt')) or '') == pdate(last).strftime('%Y-%m-%d')
    added_span = {NOV: span_all[NOV][1], SEP: span_fresh[SEP][1], AUG3: span_fresh[AUG3][1]}
    vcamp = [dict(x) for x in VCAMP]
    for x in vcamp:
        rows = [r for r in VAL2 if r['cp'] == x['l']]
        assert rows, 'VCAMP row with no VAL data: %s' % x['l']
        assert x['n'] == sum(r['n'] for r in rows) or x['l'] in (NOV, SEP, AUG3)
        x['n'] = sum(r['n'] for r in rows)
        x['u'] = len({r['c'] for r in rows})
        mv = added_span.get(x['l'])
        if mv and pdate(mv) > pdate(x['to']):
            x['to'] = mv
    novx = [x for x in vcamp if x['l'] == NOV][0]
    assert novx['fr'] == '20-Nov' and novx['to'] == d['nov_span'][1]
    assert [x['n'] for x in vcamp] == [sum(r['n'] for r in VAL2 if r['cp'] == x['l']) for x in vcamp]

    # ---- prose ----------------------------------------------------------------
    fmt = lambda x: format(x, ',')  # noqa: E731
    pc = lambda x: '%.1f%%' % x  # noqa: E731

    s = many(s, 'validation return of 07-Dec-2026', 'validation return of 15-Dec-2026', 16, 'return date')

    ir, held = d['inround'], d['held']
    nheld = sum(held.values())
    old_hint = ('<div class="hint">Data: <b>ZERO DOSE VALIDATION DATA.xlsx</b> · 21,709 children '
                'validated on 3,077 forms in 797 UCs, 37 districts · 8 campaigns (NID FEB 2026, '
                'NID APR 2026, SNID May 2026, KP-Special-1-Jul 2026, KP Special Aug 2026, '
                'KP Special Aug-Sep 2026-3, SNID Sep 2026, SNID Nov 2026) · entries 20-Jan-2026 to '
                '07-Dec-2026. The 07-Dec-2026 combined export adds SNID Nov-26 — 781 children on '
                '113 forms in 96 UCs and 12 districts, 773 confirmed vaccinated (99.0%), plus 12 '
                'late entries that carry SNID Sep-26 to 3,303 children on 520 forms. % vaccinated = '
                'children the validator confirmed as vaccinated ÷ children validated. '
                '<span id="vmNote"></span></div>')
    assert s.count(old_hint) == 1, 'hint anchor not found'
    new_hint = ('<div class="hint">Data: <b>ZERO DOSE VALIDATION DATA.xlsx</b> · %s children '
                'validated on %s forms in %d UCs, %d districts · 8 campaigns (NID FEB 2026, '
                'NID APR 2026, SNID May 2026, KP-Special-1-Jul 2026, KP Special Aug 2026, '
                'KP Special Aug-Sep 2026-3, SNID Sep 2026, SNID Nov 2026) · entries 20-Jan-2026 to '
                '%s. The 15-Dec-2026 form 200 exports restate SNID Nov-26 from the post-round '
                'return — %s children on %s forms in %d UCs and %d districts, %s confirmed '
                'vaccinated (%s) — combining the post-round form with the extended-age track, and '
                'add %d late SNID Sep-26 entries taking that round to %s children on %s forms plus '
                '%d on KP Special Aug-Sep-3. The %s in-round SNID Nov-26 self-validations (filed '
                '%s to %s by that round\'s own teams, %s confirmed) and %d rows naming NID '
                'Dec-2026 as the validated round are held out: the Nov block carries only the '
                'post-round return, and the December round is still running. %% vaccinated = '
                'children the validator confirmed as vaccinated ÷ children validated. '
                '<span id="vmNote"></span></div>') % (
                    fmt(reg['n']), fmt(reg['f']), reg['u'], reg['d'], last,
                    fmt(nov['n']), fmt(nov['f']), nov['u'], nov['d'], fmt(nov['vy']), pc(nov['p']),
                    sum(r['n'] for r in sep_val), fmt(sep2['n']), fmt(sep2['f']),
                    sum(r['n'] for r in aug_val), fmt(ir['n']), ir['fr'], ir['to'], fmt(ir['vy']),
                    nheld)
    s = one(s, old_hint, new_hint, 'section hint')

    s = many(s, 'entries 20-Jan-2026 to 07-Dec-2026', 'entries 20-Jan-2026 to ' + last, 2, 'entry span')
    s = many(s, '07-Dec-2026 combined export', '15-Dec-2026 form 200 exports', 2, 'export name')
    s = one(s, 'is in (99.0% of checked children confirmed vaccinated)',
            'is in (%s of checked children confirmed vaccinated)' % pc(nov['p']), 'nov pct')
    s = many(s, '21,709 children validated · 97.2% confirmed vaccinated',
             '%s children validated · %s confirmed vaccinated' % (fmt(reg['n']), pc(reg['p'])),
             2, 'register total')
    s = one(s, "['Zero-dose validation','SNID Nov 2026 validation export, combined form 200',"
               "'07-Dec-2026','UC'],",
            "['Zero-dose validation','SNID Nov 2026 post-round form 200 exports, combined and "
            "extended-age','15-Dec-2026','UC'],", 'sources row')
    s = one(s, 'or a repeated child record ID.',
            'or a repeated child record ID. Records from the 15-Dec-2026 exports carry the '
            'record-ID test only, as those reads were taken without the name columns.',
            'duplicate rule')

    # ---- splice ---------------------------------------------------------------
    s = put(s, 'VAL', VAL2)
    s = put(s, 'VCH', VCH2)
    s = put(s, 'VUC', VUC2)
    s = put(s, 'VCAMP', vcamp)
    pure_crlf(s)
    for nm, obj in (('VAL', VAL2), ('VCH', VCH2), ('VUC', VUC2), ('VCAMP', vcamp)):
        assert json.loads(dp.get_payload(s, nm)) == obj, '%s does not re-parse' % nm

    print('VAL rows %d -> %d (+%d new UC rows) | children %s -> %s | forms %s -> %s'
          % (len(VAL), len(VAL2), added, fmt(stat(VAL)['n']), fmt(reg['n']),
             fmt(stat(VAL)['f']), fmt(reg['f'])))
    print('   register UCs %d -> %d | districts %d | confirmed %s -> %s | duplicates %d -> %d'
          % (stat(VAL)['u'], reg['u'], reg['d'], pc(stat(VAL)['p']), pc(reg['p']),
             stat(VAL)['du'], reg['du']))
    print('   Nov block %d rows/%d children -> %d rows/%s children, %s forms, %d UCs, %d districts, %s'
          % (len(old_nov), 781, len(nov_val), fmt(nov['n']), fmt(nov['f']), nov['u'], nov['d'],
             pc(nov['p'])))
    print('   Sept %s -> %s children on %s forms | Aug-Sep-3 %d -> %d'
          % (fmt(3303), fmt(sep2['n']), fmt(sep2['f']), 14, aug2['n']))
    print('VCH %d -> %d | entries to %s | VUC %d -> %d (+%d)'
          % (len(VCH), len(VCH2), last, len(VUC), len(VUC2), newuc))
    print('held out: in-round %s children/%s forms/%d UCs/%d districts %s->%s; live-round rows %d'
          % (fmt(ir['n']), fmt(ir['f']), ir['u'], ir['d'], ir['fr'], ir['to'], nheld))
    for x in vcamp[-3:]:
        print('   VCAMP', x)
    # Only the seven unrelated 07-Dec reads may survive: the WPV register/cVDPV line-list reads
    # (2004, 3059, 7663, 7695, 20287, 24412) and the covered-vs-recorded close-out note (9996).
    assert s.count('07-Dec-2026') == 7, 'unrelated dates moved: %d' % s.count('07-Dec-2026')

    if '--show' in sys.argv:
        for i, l in enumerate(s.split(CRLF), 1):
            if any(k in l for k in ('ZERO DOSE VALIDATION DATA.xlsx', 'of checked children confirmed',
                                    'children validated ·', 'Zero-dose validation',
                                    'Possible duplicate', 'entries 20-Jan-2026', 'post-campaign returns',
                                    'Validation rows are current')):
                print('\n>> %d: %s' % (i, l[:1400]))
    if not apply:
        print('\nDRY RUN - index.html untouched (%d chars)' % len(s))
        return
    bak = path + '.bak-val1215i'
    assert not os.path.exists(bak), 'backup already exists: %s' % bak
    io.open(bak, 'w', encoding='utf-8', newline='').write(
        io.open(path, encoding='utf-8', newline='').read())
    io.open(path, 'w', encoding='utf-8', newline='').write(s)
    print('\nWROTE index.html (%d -> %d chars, backup %s)'
          % (os.path.getsize(path), len(s), os.path.basename(bak)))


if __name__ == '__main__':
    main()
