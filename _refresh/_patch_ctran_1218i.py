# -*- coding: utf-8 -*-
"""Install the 18-Dec-2026 evening transit-sheet re-read (const CTRAN, day 7 opens).

Source: the open "10 days SIA Transit" sheet, tabs "District wise details" + "approved teams", pulled
anonymously over the gviz CSV route by _ctran_capture_1218.py into _xfer_transit_1218g.xlsx, read
through extract_ctran.py --prev out/ctran_embedded_1218.json into out/ctran_1218h.json and emitted as
out/ctran_block_1218h.js.  Like the 1218e patch, this installs the emitted block and then re-parses the
block, the JSON capture and the xlsx to prove all three agree row for row before a byte is written.

Baseline for the diff is the block as it sits in index.html right now - the 1218e/1218f install - not a
disk cache, so the figures this patch asserts are the figures readers see on the live page.

What moved (filing progress only, nothing structural):
  reg    19 approved-team lines, byte-identical to the installed block (618 teams / 1,236 members on the
         register against 650 on the filed spot rows - the sheet's own gap, published not reconciled)
  spots  560 rows, same order, and for once no sheet-side edit at all: geography, UC code, spot name,
         type and team count are unchanged on every one of the 560 rows
  filed  96,469 -> 96,979 children over 492 filing spots (the count does not move); 67 spot rows changed -
         62 added children (DIKHAN +176 (20 rows), MARDAN +101 (19), ABOTABAD +160 (10), MALAKAND +39 (13),
         LAKKIMRWT +17 (1), NOWSHERA +17 (4)) and 5 filed a zero on the new day-7 column
  days   1-4 unchanged spot-for-spot; day 5 grew 170/1,034 -> 173/1,054; day 6 67/530 -> 97/788; and a
         first day-7 column, 48 spots / 232 children.  No filed day was restated downwards and nothing
         files past day 7.
  rest   the two restatements the morning read carried (NOWSHERA rows 91-92 double-listing rows 537-538,
         WAZIR-N row 532 over its earlier 96/98) are now the published figures, so the per-round change
         log is empty and only the re-key line shows.  The register-level duplicate disclosure stands:
         531 spot identities across 560 rows, 29 rows listing a spot the tab already carries.

Unmoved on purpose: the Karak mis-alignment is still live on the tab, so the same repair runs again -
rows 114-120 re-keyed onto the spots whose published history their figures continue, rows 121-122
(Takht-e-Nasrati) back to unfiled, the 316 pasted children off the register, Karak 423 rather than the
739 the tab would have filed, WAZIR-N 236.  The 19 code-less spot rows are the same 19 rows, and the
duplicates are published and disclosed, never merged - owner's rule.

STATUS: applied 18-Dec-2026 against the backup _bak_index_before_ctran1218i.html.  Master only: the
other three variants still carry the morning build until push_master.py runs on the owner's words.

Run with --apply to write; without it the report is printed and nothing is saved.
"""
import ast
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
BLOCK = os.path.join(HERE, 'out', 'ctran_block_1218h.js')
CAPTURE = os.path.join(HERE, 'out', 'ctran_1218h.json')
XLSX = os.path.join(HERE, '_xfer_transit_1218g.xlsx')
UCREG = os.path.join(HERE, 'out', 'ucreg.json')
CRLF = '\r\n'
READ = '2026-12-18'
ROW = re.compile(r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]")
ANCHOR = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\r\n(?=function cdTranScoped\(\)\{)", re.S)
MORNING_REST = 'NOWSHERA (2 rows: 91, 92)'

WANT = {
    'reg': 19, 'spots': 560, 'reg_teams': 618, 'reg_members': 1236, 'spot_teams': 650,
    'filed': 96979, 'old_filed': 96469,
    'geo_changes': 0,
    'day_spots': {1: 492, 2: 492, 3: 469, 4: 190, 5: 173, 6: 97, 7: 48},
    'day_new': {1: 38327, 2: 28407, 3: 25434, 4: 2737, 5: 1054, 6: 788, 7: 232},
    'day_old': {1: 38327, 2: 28407, 3: 25434, 4: 2737, 5: 1034, 6: 530, 7: 0},
    'day_old_spots': {1: 492, 2: 492, 3: 469, 4: 190, 5: 170, 6: 67, 7: 0},
    'filed_spots': 492, 'old_filed_spots': 492,
    # 19 spot rows carry a UC name in the sheet's second column and no code; a standing condition of
    # this source, already published, so the round must not create, fill or re-key one.
    'blank_codes': 19, 'blank_filed': 110, 'blank_filing': 1,
    # 531 spot identities across 560 rows: the tab lists 29 spots twice.  Published and disclosed.
    'identities': 531, 'extra_rows': 29, 'extra_children': 3873,
    'moved': 67, 'flat': 5,
    'moved_by': {'DIKHAN': 20, 'MARDAN': 19, 'MALAKAND': 13, 'ABOTABAD': 10,
                              'NOWSHERA': 4, 'LAKKIMRWT': 1},
    'gain': {'ABOTABAD': 5495, 'DIKHAN': 2266, 'LAKKIMRWT': 122, 'MALAKAND': 3713,
             'MARDAN': 4629, 'NOWSHERA': 7909},
    'to': {'ABOTABAD': 5655, 'DIKHAN': 2442, 'LAKKIMRWT': 139, 'MALAKAND': 3752,
           'MARDAN': 4730, 'NOWSHERA': 7926},
    'run': (114, 120, 2), 'rekeyed': 7, 'reverted': 2, 'dropped': 316,
    'karak': (423, 423), 'karak_asfiled': 739, 'wazir': 236,
    'tail': (121, 122),
}


def pure_crlf(text):
    assert CRLF in text
    rest = text.replace(CRLF, '')
    assert '\r' not in rest and '\n' not in rest, 'Not pure CRLF'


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


WIDTH = {'reg': 5, 'spots': 7}


def rows(text, name):
    out = []
    for raw in ROW.findall(section(text, name)):
        py = re.sub(r'\bnull\b', 'None', raw.replace(CRLF, '\n'))
        py = re.sub(r'\btrue\b', 'True', re.sub(r'\bfalse\b', 'False', py))
        row = ast.literal_eval(py)
        assert isinstance(row, list) and len(row) == WIDTH[name], (name, row[:4])
        if name == 'spots':
            assert isinstance(row[6], list), row[:4]
        out.append(row)
    return out


def shape(rs):
    return json.dumps([[str(c) for c in r] for r in rs], ensure_ascii=False)


def filed(row):
    return sum(v for v in row[6] if v is not None)


def day_tot(rs, n):
    return sum(r[6][n - 1] for r in rs if len(r[6]) >= n and r[6][n - 1] is not None)


def day_spots(rs, n):
    return sum(1 for r in rs if len(r[6]) >= n and r[6][n - 1] is not None)


def dist_tot(rs, d):
    return sum(filed(r) for r in rs if r[0] == d)


def ident(r):
    """What the tab calls a spot: district, UC code, spot name and type.  `aligned` deliberately drops
    the name to survive a rename, so it cannot answer how often a spot is listed twice."""
    return (r[0], r[2], r[3], r[4])


def main():
    apply = '--apply' in sys.argv
    sys.path.insert(0, HERE)
    from extract_ctran import SPOT_TAB, read_spot_tab, aligned, continues, contradicts, shift_runs

    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    size0 = len(s)
    hits = list(ANCHOR.finditer(s))
    assert len(hits) == 1, 'CTRAN block anchors: %d' % len(hits)
    span, emb = hits[0].span(), hits[0].group(0)
    old_head = emb.split(CRLF)[0]
    assert old_head.startswith("const CTRAN={read:'%s'," % READ), old_head[:40]
    # the morning read is what is being replaced; the fix line survives and the rest line does not
    assert "fix:'KARAK rows 114-120:" in old_head, 'the installed block carries no Karak fix line'
    assert "rest:'%s" % MORNING_REST in old_head, 'the installed block is not the 1218e/f read'
    assert s.count('id="cdTranFix"') == 1, 'the transit disclosure slot is not installed'
    assert s.count('(CTRAN.fix||') == 1 and s.count("(CTRAN.rest||'')") == 1, \
        'the disclosure consumer is not in place'

    raw = io.open(BLOCK, encoding='utf-8', newline='').read()
    assert raw.rstrip().endswith('};')
    new = raw.replace(CRLF, '\n').replace('\n', CRLF).rstrip() + CRLF
    head = new.split(CRLF)[0]
    assert head.startswith("const CTRAN={read:'%s'," % READ), head[:40]
    assert ANCHOR.search(new + 'function cdTranScoped(){'), 'emitted block does not fit the anchor'
    assert "fix:'KARAK rows 114-120:" in head, 'the Karak fix line is not in the header'
    assert ",rest:''," in head, 'the evening read should carry no restatement line: %s' % head[head.find(',rest:'):]
    assert head != old_head, 'the emitted block is the installed block'

    cap = json.loads(io.open(CAPTURE, encoding='utf-8', newline='').read())
    assert cap['read'] == READ and cap['filed'] == WANT['filed'] and cap['teams'] == WANT['spot_teams']
    au = cap['audit']
    assert au['total_gap_rows'] == 0 and au['total_gap'] == 0, 'sheet total contradicts its day columns'
    assert (au['district_fixed'], au['districts']) == (2, 19), 'district resolution moved: %r' % au
    assert au['zero_team_rows'] == 0, 'a spot row files with no approved team'
    assert (au['total_blank_rows'], au['total_blank_children']) == (28, 4571), 'blank-Total rows moved: %r' % au
    assert au['zero_cells'] == 75, 'zero-filed day cells moved: %r' % au['zero_cells']
    assert [tuple(x) for x in au['repair_runs']] == [WANT['run']], au['repair_runs']
    assert (au['repair_rows'], au['repair_restored'], au['repair_dropped'], au['repair_delta']) \
        == (WANT['rekeyed'], WANT['reverted'], WANT['dropped'], WANT['dropped']), au
    assert not au['repair_untested'], au['repair_untested']
    assert au['repair_restated'] == [], 'a district restated a figure this round: %r' % au['repair_restated']
    assert cap['fix'].startswith('KARAK rows 114-120'), cap['fix'][:60]
    assert cap['rest'] == '' and cap['fixes'] and len(cap['fixes']) == 1, cap['rest']

    er, es = rows(emb, 'reg'), rows(emb, 'spots')
    nr, nsp = rows(new, 'reg'), rows(new, 'spots')
    assert shape(nr) == shape(cap['reg']), 'emitted register differs from the JSON capture'
    assert shape(nsp) == shape(cap['spots']), 'emitted spots differ from the JSON capture'
    assert (len(nr), len(nsp)) == (WANT['reg'], WANT['spots']), (len(nr), len(nsp))
    assert (sum(int(r[1]) for r in nr), sum(int(r[2]) for r in nr)) \
        == (WANT['reg_teams'], WANT['reg_members']), nr
    assert sum(int(r[5]) for r in nsp) == WANT['spot_teams']

    # the approved-teams register is identical this round, and so is every spot row's geography
    assert shape(er) == shape(nr), 'the approved-teams register moved; re-check before installing'
    assert len(es) == len(nsp), 'spot row count moved: %d -> %d' % (len(es), len(nsp))
    moved_geo = [n for n, (a, b) in enumerate(zip(es, nsp)) if a[:6] != b[:6]]
    assert len(moved_geo) == WANT['geo_changes'], \
        'spot identity rows changed: %s' % [(n, es[n][:5], nsp[n][:5]) for n in moved_geo]
    print('spot register unchanged row for row: %d lines, %d teams / %s members, %d spot rows, '
          'no rename or re-geocoding' % (len(nr), WANT['reg_teams'], format(WANT['reg_members'], ','), len(nsp)))

    f_old = sum(filed(r) for r in es)
    f_new = sum(filed(r) for r in nsp)
    assert (f_old, f_new) == (WANT['old_filed'], WANT['filed']), (f_old, f_new)
    assert f_new - f_old == 510, 'this round is not +510 children'
    assert (sum(1 for r in es if r[6]), sum(1 for r in nsp if r[6])) \
        == (WANT['old_filed_spots'], WANT['filed_spots'])
    for n in sorted(WANT['day_new']):
        assert day_tot(es, n) == WANT['day_old'][n], (n, day_tot(es, n))
        assert day_tot(nsp, n) == WANT['day_new'][n], (n, day_tot(nsp, n))
        assert day_spots(es, n) == WANT['day_old_spots'][n], (n, day_spots(es, n))
        assert day_spots(nsp, n) == WANT['day_spots'][n], (n, day_spots(nsp, n))
        print('  day %d: %9s -> %9s (%+5d) over %3d -> %3d filing spots'
              % (n, format(WANT['day_old'][n], ','), format(WANT['day_new'][n], ','),
                 WANT['day_new'][n] - WANT['day_old'][n],
                 WANT['day_old_spots'][n], WANT['day_spots'][n]))
    cd = [[d['day'], d['spots'], d['children']] for d in cap['days']]
    assert [c[0] for c in cd] == sorted(WANT['day_new'])
    assert [c[1] for c in cd] == [WANT['day_spots'][n] for n in sorted(WANT['day_spots'])]
    assert [c[2] for c in cd] == [WANT['day_new'][n] for n in sorted(WANT['day_new'])]
    assert sum(WANT['day_new'].values()) == f_new, 'day columns do not add to the filed total'
    assert max(len(r[6]) for r in nsp) == 7, 'day grain moved past the 7 columns filed'
    for n in range(8, 11):
        assert day_spots(nsp, n) == 0, 'a day-%d column appeared' % n

    changed = [n for n, (a, b) in enumerate(zip(es, nsp)) if a[6] != b[6]]
    assert len(changed) == WANT['moved'], len(changed)
    got = {}
    for n in changed:
        assert filed(nsp[n]) >= filed(es[n]), 'row %d lost children outside the Karak repair' % n
        assert nsp[n][6][:len(es[n][6])] == es[n][6], \
            'row %d restated a filed day: %r -> %r' % (n, es[n][6], nsp[n][6])
        got[nsp[n][0]] = got.get(nsp[n][0], 0) + 1
    assert got == WANT['moved_by'], sorted(got.items())
    # 5 of the 67 rows changed only by taking a zero on the new day-7 column: the spot reported and
    # covered nothing, so the day counts it among its filers while the children total does not move.
    flat = [n for n in changed if filed(nsp[n]) == filed(es[n])]
    assert len(flat) == WANT['flat'] and all(nsp[n][6][-1] == 0 and len(nsp[n][6]) == 7 for n in flat), flat
    for d in sorted(got):
        assert (dist_tot(es, d), dist_tot(nsp, d)) == (WANT['gain'][d], WANT['to'][d]), d
    print('filed children %s -> %s (%+d) across %d of 560 spot rows: %d gained children, %d filed a '
          'zero on the new day-7 column (%s)'
          % (format(f_old, ','), format(f_new, ','), f_new - f_old, len(changed),
             len(changed) - len(flat), len(flat), sorted(nsp[n][3] for n in flat)))
    print('  district movement: %s' % sorted(got.items(), key=lambda x: (-x[1], x[0])))

    # ---- the Karak verdict, proven twice: against the live tab and against the installed block ----
    import openpyxl
    ur = json.load(io.open(UCREG, encoding='utf-8'))
    reg_map = {r[0]: r[3] for r in ur['r']}
    live_audit = {x: 0 for x in ('district_fixed', 'total_gap_rows', 'total_gap', 'total_blank_rows',
                                 'total_blank_children', 'zero_team_rows', 'zero_cells', 'districts')}
    live = read_spot_tab(openpyxl.load_workbook(XLSX, data_only=True)[SPOT_TAB], reg_map, live_audit)
    assert len(live) == len(nsp) and all(aligned(a) == aligned(b) for a, b in zip(live, nsp)), \
        'the tab no longer holds these 560 spots in this order'
    runs = shift_runs(es, live)
    assert runs == [WANT['run']], ('the mis-alignment is not where the morning read left it', runs)
    assert dist_tot(live, 'KARAK') == WANT['karak_asfiled'], dist_tot(live, 'KARAK')
    print('live tab: rows %d-%d still file KARAK 2 rows below their spot names; publishing as filed '
          'would give Karak %s children against the %s it has already reported'
          % (WANT['run'][0], WANT['run'][1], format(WANT['karak_asfiled'], ','),
             format(WANT['karak'][1], ',')))
    assert shift_runs(es, nsp) == [], 'the installed block still carries a displaced run'
    assert not any(contradicts(nsp[i], es[i]) for i in range(114, 121)), \
        'a Karak row still denies its own published history'
    assert all(continues(nsp[i], es[i]) for i in range(114, 121)), \
        'a re-keyed Karak row does not continue what that spot already filed'
    assert dist_tot(es, 'KARAK') == WANT['karak'][0] and dist_tot(nsp, 'KARAK') == WANT['karak'][1], \
        (dist_tot(es, 'KARAK'), dist_tot(nsp, 'KARAK'))
    assert all(shape([nsp[i][6]]) == shape([es[i][6]]) for i in range(114, 121)), \
        'the Karak block itself moved this round; it should be the morning figures re-keyed unchanged'
    for i in range(*[WANT['tail'][0], WANT['tail'][1] + 1]):
        assert not any(v is not None for v in nsp[i][6]), 'tail row %d kept a second copy of the paste' % i
        assert shape([nsp[i][6]]) == shape([es[i][6]]), 'tail row %d did not stay reverted' % i
    print('KARAK holds at %s children over %d re-keyed rows; rows %d-%d (Takht-e-Nasrati) stay unfiled; '
          'the %d pasted children stay off the register'
          % (format(WANT['karak'][1], ','), WANT['rekeyed'], WANT['tail'][0], WANT['tail'][1],
             WANT['dropped']))
    assert dist_tot(es, 'WAZIR-N') == WANT['wazir'] == dist_tot(nsp, 'WAZIR-N'), 'Waziristan moved'
    assert dist_tot(nsp, 'NOWSHERA') == WANT['to']['NOWSHERA'], dist_tot(nsp, 'NOWSHERA')

    for r in nsp:
        assert int(r[5]) >= 0 and all((v is None) or (isinstance(v, int) and v >= 0) for v in r[6])
        assert re.match(r'^\d{8}$', str(r[2])) or r[2] == '', r[2]
    blank_old = {(r[0], r[1], r[3]) for r in es if r[2] == ''}
    blank_new = {(r[0], r[1], r[3]) for r in nsp if r[2] == ''}
    assert len(blank_new) == WANT['blank_codes'] == len(blank_old), (len(blank_old), len(blank_new))
    assert blank_new == blank_old, 'code-less spot rows moved: %s' % (blank_new ^ blank_old)
    bf = sum(filed(r) for r in nsp if r[2] == '')
    assert bf == WANT['blank_filed'], bf
    assert sum(1 for r in nsp if r[2] == '' and not any(v is not None for v in r[6])) \
        == WANT['blank_codes'] - WANT['blank_filing'], 'the code-less filing set moved'
    print('  %d spot rows carry no UC code, the same rows as the morning read; %d file nothing and the %d '
          'that do carry %s children published under the sheet name, never re-keyed to a UC'
          % (len(blank_new), len(blank_new) - WANT['blank_filing'], WANT['blank_filing'], format(bf, ',')))

    ids, ids_old = {}, {}
    for r in nsp:
        ids.setdefault(ident(r), []).append(r)
    for r in es:
        ids_old.setdefault(ident(r), []).append(r)
    dup = {a: v for a, v in ids.items() if len(v) > 1}
    extra = sum(len(v) - 1 for v in dup.values())
    xc = sum(filed(x) for v in dup.values() for x in v[1:])
    assert (len(ids), extra, xc) == (WANT['identities'], WANT['extra_rows'], WANT['extra_children']), \
        (len(ids), extra, xc)
    assert len(ids_old) == WANT['identities'], 'the repeated set moved since the morning read'
    assert set(ids) == set(ids_old), 'a spot left or joined the duplicated half of the tab'
    print('  %d spot identities across %d rows: %d rows list a spot the tab already carries, holding '
          '%s children.  Kept as filed and disclosed - never merged.'
          % (len(ids), len(nsp), extra, format(xc, ',')))
    assert cap['rest'] == '', 'the change log should be empty now that both restatements are published'

    s = s[:span[0]] + new + s[span[1]:]
    assert s.count(new) == 1 and s.count(emb) == 0, 'block swap not clean'
    assert s.count(MORNING_REST) == 0, 'the morning restatement line survived the swap'
    hits = list(ANCHOR.finditer(s))
    assert len(hits) == 1, 'anchor lost after the swap'
    rt = rows(hits[0].group(0), 'spots')
    assert shape(rt) == shape(nsp), 'installed block does not re-parse to the capture'
    assert sum(filed(r) for r in rt) == WANT['filed']
    assert day_tot(rt, 7) == WANT['day_new'][7] and day_spots(rt, 7) == WANT['day_spots'][7]
    assert dist_tot(rt, 'KARAK') == WANT['karak'][1]
    assert shift_runs(es, rt) == []
    assert s.count("const CTRAN={read:'%s'," % READ) == 1, 'duplicate transit payload header'
    pure_crlf(s)
    assert s != original
    print('\nctran: file %d -> %d bytes (%+d)' % (size0, len(s), len(s) - size0))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_ctran1218i.html')
    assert not os.path.exists(bak), 'backup exists, refusing to overwrite: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    rt = rows(list(ANCHOR.finditer(check))[0].group(0), 'spots')
    assert sum(filed(r) for r in rt) == WANT['filed'], 'filed total lost on disk'
    assert day_tot(rt, 7) == WANT['day_new'][7], 'the day-7 column lost on disk'
    assert dist_tot(rt, 'KARAK') == WANT['karak'][1], 'Karak re-key lost on disk'
    print('wrote %s (backup %s, re-parsed from disk)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
