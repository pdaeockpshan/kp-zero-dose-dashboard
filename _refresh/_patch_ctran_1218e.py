# -*- coding: utf-8 -*-
"""Install the 18-Dec-2026 transit-sheet read, with the Karak rows put back on their own spots.

Source: the open 10 days SIA Transit sheet, tabs "District wise details" + "approved teams", exported
anonymously to _xfer_transit_1218.xlsx, read through extract_ctran.py into out/ctran_1218e.json and
emitted as out/ctran_block_1218e.js.  This patch installs the emitted block and re-parses the block,
the JSON and the xlsx to prove all three agree row for row before a byte is written.

What closes #558: on 17-Dec evening the Karak block (payload rows 114-120) was found filing its day
columns two rows below the spot names they belong to, and the read was rolled back rather than publish
a neighbour's history as a Karak filing.  The defect is still on the tab this morning, so it is
corrected here instead of held again: rows 114-120 are re-keyed onto the spot whose published history
each row continues, rows 121-122 (Takht-e-Nasrati) go back to unfiled, and the 316 children the paste
carried - copies of NOWSHERA KABAR BAZAR and CAT. D HOSPITAL MANKI SHAREEF - come off the register.
Karak therefore reads 387 -> 423, not the 739 the tab would have published as filed.

What else moved:
  reg    19 approved-team lines, unchanged cell for cell (618 teams / 1,236 members on the register
         against 650 on the filed spot rows - the sheet's own gap, published not reconciled)
  spots  560 rows, same order, same geography columns except one sheet-side spot rename
         (HARIPUR / Haripur Central / 31202011 "Abboatabad Adda" -> "Peshawar Adda")
  filed  92,949 -> 96,469 children over 473 -> 492 filing spots, with a first day-6 column
         (67 spots / 530 children); days 1-5 restated upward as well.
  fix    the header now carries a fix line (what this register re-keyed) and a rest line (what a
         district changed for itself), and index.html renders both under the transit KPIs.

Unmoved on purpose: the 19 spot rows that carry a UC name in the sheet and no UC code, and the 29
rows that repeat a spot already listed elsewhere in the tab (531 identities over 560 rows, 3,873
children on the repeated half).  Duplicates are published and disclosed, never merged - owner's rule.

STATUS: applied 18-Dec-2026 10:26 PKT against the backup _bak_index_before_ctran1218e.html.  Verified in
the browser on the transit tab - read 2026-12-18, 492 of 560 spots filing over 17 districts, 96,469
children, day 6 open at 67 spots / 530 children, both Takht-e-Nasrati lines reading "never" - with all 10
inline script blocks clean under _syntax_check.py on a pure-CRLF master.  Installed on index.html only:
the other three variants still carry 17-Dec 22:34 until push_master.py runs on the owner's typed words.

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
BLOCK = os.path.join(HERE, 'out', 'ctran_block_1218e.js')
CAPTURE = os.path.join(HERE, 'out', 'ctran_1218e.json')
XLSX = os.path.join(HERE, '_xfer_transit_1218.xlsx')
UCREG = os.path.join(HERE, 'out', 'ucreg.json')
CRLF = '\r\n'
READ = '2026-12-18'
OLD_READ = '2026-12-17'
ROW = re.compile(r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]")
ANCHOR = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\r\n(?=function cdTranScoped\(\)\{)", re.S)

WANT = {
    'reg': 19, 'spots': 560, 'reg_teams': 618, 'reg_members': 1236, 'spot_teams': 650,
    'filed': 96469, 'old_filed': 92949,
    'renamed': (168, 'HARIPUR', '31202011', 'Abboatabad Adda', 'Peshawar Adda'),
    'day_spots': {1: 492, 2: 492, 3: 469, 4: 190, 5: 170, 6: 67},
    'day_new': {1: 38327, 2: 28407, 3: 25434, 4: 2737, 5: 1034, 6: 530},
    'day_old': {1: 37133, 2: 27784, 3: 24745, 4: 2471, 5: 816, 6: 0},
    'day_old_spots': {1: 472, 2: 471, 3: 446, 4: 159, 5: 119, 6: 0},
    'filed_spots': 492, 'old_filed_spots': 473,
    # 19 spot rows carry a UC name in the sheet's second column and no code; they are a standing
    # condition of this source, already published, so the round must not create, fill or re-key one.
    'blank_codes': 19, 'blank_filed': 110, 'blank_filing': 1,
    # 531 spot identities across 560 rows: the tab lists 29 spots twice.  Published and disclosed.
    'identities': 531, 'extra_rows': 29, 'extra_children': 3873,
    'moved': 100, 'moved_by': {'NOWSHERA': 26, 'MARDAN': 19, 'KOHAT': 13, 'MALAKAND': 13,
                               'HARIPUR': 10, 'HANGU': 7, 'KARAK': 7, 'LAKKIMRWT': 2,
                               'WAZIR-N': 2, 'KHYBER': 1},
    'run': (114, 120, 2), 'rekeyed': 7, 'reverted': 2, 'dropped': 316,
    'karak': (387, 423), 'karak_asfiled': 739,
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
    assert emb.startswith('const CTRAN={read:%r,' % OLD_READ), emb[:40]
    # the block being replaced carries no disclosure lines, which is why the consumer was patched first
    assert ",fix:'" not in emb.split(CRLF)[0] and ",rest:'" not in emb.split(CRLF)[0], \
        'a fix/rest line is already installed'
    assert s.count('id="cdTranFix"') == 1, 'the transit disclosure slot is not installed'
    assert s.count('(CTRAN.fix||') == 1 and s.count("(CTRAN.rest||'')") == 1, \
        'the disclosure consumer is not in place'

    raw = io.open(BLOCK, encoding='utf-8', newline='').read()
    assert raw.rstrip().endswith('};')
    new = raw.replace(CRLF, '\n').replace('\n', CRLF).rstrip() + CRLF
    head = new.split(CRLF)[0]
    assert head.startswith('const CTRAN={read:%r,' % READ), head[:40]
    assert ANCHOR.search(new + 'function cdTranScoped(){'), \
        'emitted block does not fit the anchor'
    assert "fix:'KARAK rows 114-120:" in head, 'the Karak fix line is not in the header'
    assert "rest:'NOWSHERA (2 rows: 91, 92)" in head, 'the restatement line is not in the header'

    cap = json.loads(io.open(CAPTURE, encoding='utf-8', newline='').read())
    assert cap['read'] == READ and cap['filed'] == WANT['filed'] and cap['teams'] == WANT['spot_teams']
    au = cap['audit']
    assert au['total_gap_rows'] == 0 and au['total_gap'] == 0, 'sheet total contradicts its day columns'
    assert (au['district_fixed'], au['districts']) == (2, 19), 'district resolution moved: %r' % au
    assert au['zero_team_rows'] == 0, 'a spot row files with no approved team'
    assert (au['total_blank_rows'], au['total_blank_children']) == (28, 4547), 'blank-Total rows moved: %r' % au
    assert [tuple(x) for x in au['repair_runs']] == [WANT['run']], au['repair_runs']
    assert (au['repair_rows'], au['repair_restored'], au['repair_dropped'], au['repair_delta']) \
        == (WANT['rekeyed'], WANT['reverted'], WANT['dropped'], WANT['dropped']), au
    assert not au['repair_untested'], au['repair_untested']
    assert au['repair_restated'] and len(au['repair_restated']) == 2, au['repair_restated']
    assert cap['fix'].startswith('KARAK rows 114-120'), cap['fix'][:60]
    assert cap['rest'].count(' | ') == 1, cap['rest']
    assert 'twice' in cap['rest'] and 'new figure' in cap['rest'], cap['rest']

    er, es = rows(emb, 'reg'), rows(emb, 'spots')
    nr, nsp = rows(new, 'reg'), rows(new, 'spots')
    assert shape(nr) == shape(cap['reg']), 'emitted register differs from the JSON capture'
    assert shape(nsp) == shape(cap['spots']), 'emitted spots differ from the JSON capture'
    assert (len(nr), len(nsp)) == (WANT['reg'], WANT['spots']), (len(nr), len(nsp))
    assert (sum(int(r[1]) for r in nr), sum(int(r[2]) for r in nr)) \
        == (WANT['reg_teams'], WANT['reg_members']), nr
    assert sum(int(r[5]) for r in nsp) == WANT['spot_teams']

    # the approved-teams register is byte-identical this round
    assert shape(er) == shape(nr), 'the approved-teams register moved; re-check before installing'
    assert len(es) == len(nsp), 'spot row count moved: %d -> %d' % (len(es), len(nsp))

    geo = [(a[:6] != b[:6]) for a, b in zip(es, nsp)]
    assert sum(geo) == 1, 'spot identity rows changed: %d' % sum(geo)
    k = [n for n, g in enumerate(geo) if g][0]
    dn, dc, duc, done, dnew = WANT['renamed']
    assert (k, nsp[k][0], nsp[k][2], es[k][3], nsp[k][3]) == (dn, dc, duc, done, dnew), (k, es[k], nsp[k])
    assert es[k][:3] == nsp[k][:3] and es[k][4:6] == nsp[k][4:6], 'rename changed more than the label'
    print('spot row %d renamed sheet-side: %s / %s -> %s' % (k, nsp[k][0], done, dnew))

    f_old = sum(filed(r) for r in es)
    f_new = sum(filed(r) for r in nsp)
    assert (f_old, f_new) == (WANT['old_filed'], WANT['filed']), (f_old, f_new)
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
    assert [c[1] for c in cd] == [WANT['day_spots'][n] for n in sorted(WANT['day_spots'])]
    assert [c[2] for c in cd] == [WANT['day_new'][n] for n in sorted(WANT['day_new'])]
    assert sum(WANT['day_new'].values()) == f_new, 'day columns do not add to the filed total'
    assert max(len(r[6]) for r in nsp) == 6, 'day grain moved past the 6 columns read'

    changed = [n for n, (a, b) in enumerate(zip(es, nsp)) if a[6] != b[6]]
    assert len(changed) == WANT['moved'], len(changed)
    got = {}
    for n in changed:
        got[nsp[n][0]] = got.get(nsp[n][0], 0) + 1
    assert got == WANT['moved_by'], sorted(got.items())
    print('filed children %s -> %s (%+d) across %d of 560 spot rows: %s'
          % (format(f_old, ','), format(f_new, ','), f_new - f_old, len(changed),
             sorted(got.items(), key=lambda x: (-x[1], x[0]))))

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
    assert runs == [WANT['run']], ('the mis-alignment is not where the hold said it was', runs)
    assert dist_tot(live, 'KARAK') == WANT['karak_asfiled'], dist_tot(live, 'KARAK')
    print('live tab: rows %d-%d file KARAK 2 rows below their spot names; publishing as filed would '
          'give Karak %s children against the %s it has already reported'
          % (WANT['run'][0], WANT['run'][1], format(WANT['karak_asfiled'], ','), format(WANT['karak'][1], ',')))
    assert shift_runs(es, nsp) == [], 'the installed block still carries a displaced run'
    assert not any(contradicts(nsp[i], es[i]) for i in range(114, 121)), \
        'a Karak row still denies its own published history'
    assert all(continues(nsp[i], es[i]) for i in range(114, 121)), \
        'a re-keyed Karak row does not continue what that spot already filed'
    assert dist_tot(es, 'KARAK') == WANT['karak'][0] and dist_tot(nsp, 'KARAK') == WANT['karak'][1], \
        (dist_tot(es, 'KARAK'), dist_tot(nsp, 'KARAK'))
    for i in range(*[WANT['tail'][0], WANT['tail'][1] + 1]):
        assert not nsp[i][6] or not any(v is not None for v in nsp[i][6]), \
            'tail row %d kept a second copy of the paste' % i
        assert shape([nsp[i][6]]) == shape([es[i][6]]), 'tail row %d did not revert' % i
    print('KARAK %s -> %s children over %d re-keyed rows; rows %d-%d (Takht-e-Nasrati) back to '
          'unfiled; the %d children the paste carried come off the register'
          % (format(WANT['karak'][0], ','), format(WANT['karak'][1], ','), WANT['rekeyed'],
             WANT['tail'][0], WANT['tail'][1], WANT['dropped']))
    assert dist_tot(es, 'WAZIR-N') == 337 and dist_tot(nsp, 'WAZIR-N') == 236, 'the Waziristan correction moved'
    assert dist_tot(nsp, 'NOWSHERA') == 7909, dist_tot(nsp, 'NOWSHERA')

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
    print('  %d spot rows carry no UC code, the same rows as last read; %d file nothing and the %d that '
          'do carry %s children published under the sheet name, never re-keyed to a UC'
          % (len(blank_new), len(blank_new) - WANT['blank_filing'], WANT['blank_filing'], format(bf, ',')))

    ids = {}
    for r in nsp:
        ids.setdefault(ident(r), []).append(r)
    ids_old = {}
    for r in es:
        ids_old.setdefault(ident(r), []).append(r)
    dup = {a: v for a, v in ids.items() if len(v) > 1}
    extra = sum(len(v) - 1 for v in dup.values())
    xc = sum(filed(x) for v in dup.values() for x in v[1:])
    assert (len(ids), extra, xc) == (WANT['identities'], WANT['extra_rows'], WANT['extra_children']), \
        (len(ids), extra, xc)
    assert len(ids_old) == WANT['identities'], 'the repeated set moved since the last published read'
    print('  %d spot identities across %d rows: %d rows list a spot the tab already carries, holding '
          '%s children.  Kept as filed and disclosed - never merged.'
          % (len(ids), len(nsp), extra, format(xc, ',')))
    assert 'twice' in cap['rest'], 'a double-counting row was corrected silently instead of disclosed'

    s = s[:span[0]] + new + s[span[1]:]
    assert s.count(new) == 1 and s.count(emb) == 0, 'block swap not clean'
    hits = list(ANCHOR.finditer(s))
    assert len(hits) == 1, 'anchor lost after the swap'
    rt = rows(hits[0].group(0), 'spots')
    assert shape(rt) == shape(nsp), 'installed block does not re-parse to the capture'
    assert sum(filed(r) for r in rt) == WANT['filed']
    assert day_tot(rt, 6) == WANT['day_new'][6]
    assert dist_tot(rt, 'KARAK') == WANT['karak'][1]
    assert shift_runs(es, rt) == []
    assert s.count('const CTRAN={read:%r,' % READ) == 1, 'duplicate transit payload header'
    pure_crlf(s)
    assert s != original
    print('\ncdelta: file %d -> %d bytes (%+d)' % (size0, len(s), len(s) - size0))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_ctran1218e.html')
    assert not os.path.exists(bak), 'backup exists, refusing to overwrite: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    rt = rows(list(ANCHOR.finditer(check))[0].group(0), 'spots')
    assert sum(filed(r) for r in rt) == WANT['filed'], 'filed total lost on disk'
    assert dist_tot(rt, 'KARAK') == WANT['karak'][1], 'Karak re-key lost on disk'
    print('wrote %s (backup %s, re-parsed from disk)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
