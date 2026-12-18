# -*- coding: utf-8 -*-
"""Install the 17-Dec-2026 evening transit-sheet read over the embedded CTRAN block.

Source: the open 10 days SIA Transit sheet (tabs "District wise details" + "approved teams"), read
20:05 PKT through the built-in browser, captured by out/ctran_1217p.json and emitted as
out/ctran_block_1217p.js.  What this patch installs is the emitted block, and it re-parses both the
block and the JSON to prove they agree row for row before a byte is written.

What moved:
  reg    19 approved-team lines, unchanged cell for cell (618 teams on the register, 650 on the
         filed spot rows - the same gap the sheet itself carries, published not reconciled)
  spots  560 rows, same order, same geography columns except one sheet-side spot rename
         (HARIPUR / Haripur Central / 31202011 "Abboatabad Adda" -> "Peshawar Adda")
  filed  92,949 -> 93,812 children.  Days 1-5 were restated upward as well as day 6 appearing,
         so the earlier days are not frozen: 37,133/27,784/24,745/2,471/816 ->
         37,195/27,850/24,857/2,561/978, plus a first day-6 column of 32 spots / 371 children.

Unmoved on purpose: the 19 spot rows that carry a UC name in the sheet and no UC code.  18 of them
file nothing at all; the 19th (Mohmand / Juma khel / Khapakh check post) carries 110 children and
stays published under its sheet name, never re-keyed onto a UC the sheet did not name.

The day grain is positional inside each spot's array and cdTranDayCounts() derives the picker from
the arrays, so no other const, caption or dropdown needs a change.  Recorded transit coverage is a
separate instrument from CDLIVE, which is still campaign day 5: the sheet already carries day-6
fielding while the IDIMS daily export has no Cday 6 row yet, and that one-day lead is stated in the
source notes rather than smoothed over.

STATUS: superseded on 18-Dec, and this module is no longer the route.  It installed on 17-Dec evening and
_rollback_ctran_1217r.py undid it the same night, because 7 of the 9 Karak lines carry the day-1..3 history
that the row two above them held on 16-Dec, verbatim, while all 560 spot names stay in place.  The hold was
resolved on 18-Dec without waiting for the owner's reading: extract_ctran.py's shift_runs()/repair() settle
the direction from the tab itself - the run returns (114, 120, lag 2), i.e. the copies sit on the lines
counted 116-122 - and _patch_ctran_1218e.py installs the re-keyed block.  Re-running this module would
publish the paste as filed, so it stands only as the record of the shift_report() refusal, which is what made
the defect visible in the first place.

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
BLOCK = os.path.join(HERE, 'out', 'ctran_block_1217p.js')
CAPTURE = os.path.join(HERE, 'out', 'ctran_1217p.json')
CRLF = '\r\n'
READ = '2026-12-17'
ROW = re.compile(r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]")
ANCHOR = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\r\n(?=function cdTranScoped\(\)\{)", re.S)

WANT = {
    'reg': 19, 'spots': 560, 'reg_teams': 618, 'spot_teams': 650,
    'filed': 93812, 'old_filed': 92949,
    'renamed': (168, 'HARIPUR', '31202011', 'Abboatabad Adda', 'Peshawar Adda'),
    # A spot files a day only if its positional array reaches that index and the cell is not null,
    # which is how the capture counted; children are the same cells summed.
    'day_spots': {1: 474, 2: 474, 3: 451, 4: 171, 5: 152, 6: 32},
    'day_new': {1: 37195, 2: 27850, 3: 24857, 4: 2561, 5: 978, 6: 371},
    'day_old': {1: 37133, 2: 27784, 3: 24745, 4: 2471, 5: 816, 6: 0},
    'day_old_spots': {1: 472, 2: 471, 3: 446, 4: 159, 5: 119, 6: 0},
    # 19 spot rows carry a UC name in the sheet's second column and no code.  They are a standing
    # condition of this sheet, already published, so the round must not create, fill or re-key one.
    'blank_codes': 19, 'blank_filed': 110,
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


def day_tot(rs, n):
    return sum(r[6][n - 1] or 0 for r in rs if len(r[6]) >= n and r[6][n - 1] is not None)


def day_spots(rs, n):
    return sum(1 for r in rs if len(r[6]) >= n and r[6][n - 1] is not None)


def shift_report(es, nsp, lag):
    """Districts whose new day history is verbatim the row `lag` above it's old.

    This is the guard that was missing when the block was first installed and then rolled back: a
    district that re-pastes its coverage columns a row or two off leaves every spot name in place but
    attaches a neighbour's filing history.  Karak did exactly that on 17-Dec at lag 2, so a patch that
    only checks row-for-row identity and totals will happily publish it.
    """
    out = {}
    for d in {r[0] for r in nsp}:
        o = [r for r in es if r[0] == d]
        n = [r for r in nsp if r[0] == d]
        if len(o) != len(n):
            continue
        hits = 0
        for i in range(lag, len(n)):
            a = [v or 0 for v in n[i][6][:3]]
            b = [v or 0 for v in o[i - lag][6][:3]]
            c = [v or 0 for v in o[i][6][:3]]
            if len(a) >= 3 and a == b and a != c:
                hits += 1
        if hits >= 5:
            out[d] = hits
    return out



def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    size0 = len(s)
    hits = list(ANCHOR.finditer(s))
    assert len(hits) == 1, 'CTRAN block anchors: %d' % len(hits)
    span, emb = hits[0].span(), hits[0].group(0)
    assert emb.startswith('const CTRAN={read:%r,' % READ), emb[:40]

    raw = io.open(BLOCK, encoding='utf-8', newline='').read()
    assert raw.endswith('};') or raw.endswith('};' + CRLF) or raw.rstrip().endswith('};')
    new = raw.replace(CRLF, '\n').replace('\n', CRLF).rstrip() + CRLF
    assert new.startswith('const CTRAN={read:%r,' % READ), new[:40]
    assert ANCHOR.search(new + 'function cdTranScoped(){'), 'emitted block does not fit the anchor'
    cap = json.loads(io.open(CAPTURE, encoding='utf-8', newline='').read())
    assert cap['read'] == READ, cap['read']
    au = cap['audit']
    assert au['total_gap_rows'] == 0 and au['total_gap'] == 0, 'sheet total contradicts its day columns'
    assert (au['district_fixed'], au['districts']) == (2, 19), 'district resolution moved: %r' % au
    assert au['zero_team_rows'] == 0, 'a spot row files with no approved team'
    # rows whose sheet Total cell is empty while the day columns carry children - 28 rows / 4,547
    # children, the same figure the 16-Dec read published, so the sheet's own arithmetic has not shifted
    assert (au['total_blank_rows'], au['total_blank_children']) == (28, 4547), 'blank-Total rows moved: %r' % au

    er, es = rows(emb, 'reg'), rows(emb, 'spots')
    nr, nsp = rows(new, 'reg'), rows(new, 'spots')
    # the installed text is the audited capture, not a hand-retyped copy of it
    assert shape(nr) == shape(cap['reg']), 'emitted register differs from the JSON capture'
    assert shape(nsp) == shape(cap['spots']), 'emitted spots differ from the JSON capture'
    assert (len(nr), len(nsp)) == (WANT['reg'], WANT['spots']), (len(nr), len(nsp))
    assert sum(int(r[1]) for r in nr) == WANT['reg_teams'], sum(int(r[1]) for r in nr)
    assert sum(int(r[5]) for r in nsp) == WANT['spot_teams'], sum(int(r[5]) for r in nsp)
    assert cap['teams'] == WANT['spot_teams'] and cap['filed'] == WANT['filed']
    print('approved-teams register carries %d teams against %d on the filed spot rows; both sides of '
          'that gap come from the same sheet and stay published, not reconciled'
          % (WANT['reg_teams'], WANT['spot_teams']))

    # the approved-teams register is byte-identical this round
    assert shape(er) == shape(nr), 'the approved-teams register moved; re-check before installing'
    assert len(es) == len(nsp), 'spot row count moved: %d -> %d' % (len(es), len(nsp))

    geo = [(a[:6] != b[:6]) for a, b in zip(es, nsp)]
    assert sum(geo) == 1, 'spot identity rows changed: %d' % sum(geo)
    k = [n for n, g in enumerate(geo) if g][0]
    dn, dc, duc, done, dnew = WANT['renamed']
    assert (k, nsp[k][0], nsp[k][2], es[k][3], nsp[k][3]) == (dn, dc, duc, done, dnew), \
        (k, es[k], nsp[k])
    assert es[k][:3] == nsp[k][:3] and es[k][4:6] == nsp[k][4:6], 'rename changed more than the label'
    print('spot row %d renamed sheet-side: %s / %s -> %s' % (k, nsp[k][0], done, dnew))

    f_old = sum(sum(v or 0 for v in r[6]) for r in es)
    f_new = sum(sum(v or 0 for v in r[6]) for r in nsp)
    assert (f_old, f_new) == (WANT['old_filed'], WANT['filed']), (f_old, f_new)
    for n in sorted(WANT['day_new']):
        assert day_tot(es, n) == WANT['day_old'][n], (n, day_tot(es, n), WANT['day_old'][n])
        assert day_tot(nsp, n) == WANT['day_new'][n], (n, day_tot(nsp, n), WANT['day_new'][n])
        assert day_spots(es, n) == WANT['day_old_spots'][n], (n, day_spots(es, n))
        assert day_spots(nsp, n) == WANT['day_spots'][n], (n, day_spots(nsp, n))
        print('  day %d: %9s -> %9s (%+5d) over %3d -> %3d filing spots'
              % (n, format(WANT['day_old'][n], ','), format(WANT['day_new'][n], ','),
                 WANT['day_new'][n] - WANT['day_old'][n],
                 WANT['day_old_spots'][n], WANT['day_spots'][n]))
    cd = [{'day': d['day'], 'children': d['children'], 'spots': d['spots']} for d in cap['days']]
    assert [c['children'] for c in cd] == [WANT['day_new'][n] for n in sorted(WANT['day_new'])]
    assert [c['spots'] for c in cd] == [WANT['day_spots'][n] for n in sorted(WANT['day_spots'])]
    assert sum(WANT['day_new'].values()) == f_new, 'day columns do not add to the filed total'
    assert not any(len(r[6]) > 7 for r in nsp), 'a day beyond 7 filed'
    changed = [n for n, (a, b) in enumerate(zip(es, nsp)) if a[6] != b[6]]
    assert len(changed) == 67, len(changed)
    print('filed children %s -> %s (%+d) across %d of 560 spot rows'
          % (format(f_old, ','), format(f_new, ','), f_new - f_old, len(changed)))
    dist = {}
    for n in changed:
        dist[nsp[n][0]] = dist.get(nsp[n][0], 0) + 1
    print('  restated districts: %s' % sorted(dist.items(), key=lambda x: (-x[1], x[0])))
    bad = {}
    for lag in (1, 2, 3):
        bad.update({'%s@lag%d' % (k, l): v for l, r in [(lag, shift_report(es, nsp, lag))] for k, v in r.items()})
    assert not bad, ('day columns shifted against the spot names, refuse to publish: %s' % bad)
    for r in nsp:
        assert int(r[5]) >= 0 and all((v is None) or (isinstance(v, int) and v >= 0) for v in r[6])
        # The sheet carries a UC name in column 2 and no code for 19 of its 560 spot rows.  That is a
        # standing condition of this source, already published, so the guard is "8 digits or blank" and
        # the blank set must be the same rows as last round - not a code this round invented or lost.
        assert re.match(r'^\d{8}$', str(r[2])) or r[2] == '', r[2]
    blank_old = {(r[0], r[1], r[3]) for r in es if r[2] == ''}
    blank_new = {(r[0], r[1], r[3]) for r in nsp if r[2] == ''}
    assert len(blank_new) == WANT['blank_codes'] == len(blank_old), (len(blank_old), len(blank_new))
    assert blank_new == blank_old, 'code-less spot rows moved: %s' % (blank_new ^ blank_old)
    bf = sum(sum(v or 0 for v in r[6]) for r in nsp if r[2] == '')
    assert bf == WANT['blank_filed'], bf
    print('  %d spot rows carry no UC code, unchanged rows over last round; %d of them file nothing '
          'and the %d that do carry %s children published under the sheet name, never re-keyed to a UC'
          % (len(blank_new), sum(1 for r in nsp if r[2] == '' and not r[6]),
             sum(1 for r in nsp if r[2] == '' and r[6]), format(bf, ',')))
    assert len({(r[0], r[1], r[3], r[4]) for r in nsp}) < len(nsp), 'duplicate spots vanished'

    s = s[:span[0]] + new + s[span[1]:]
    assert s.count(new) == 1 and s.count(emb) == 0, 'block swap not clean'
    # re-parse the assembled text: the const that renders is the one that must be right
    hits = list(ANCHOR.finditer(s))
    assert len(hits) == 1, 'anchor lost after the swap'
    rt = rows(hits[0].group(0), 'spots')
    assert shape(rt) == shape(nsp), 'installed block does not re-parse to the capture'
    assert sum(sum(v or 0 for v in r[6]) for r in rt) == WANT['filed']
    assert day_tot(rt, 6) == WANT['day_new'][6]
    assert s.count('const CTRAN={read:%r,' % READ) == 1, 'duplicate transit payload header'
    pure_crlf(s)
    assert s != original
    print('\ncdelta: file %d -> %d bytes (%+d)' % (size0, len(s), len(s) - size0))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_ctran1217r.html')
    assert not os.path.exists(bak), 'backup exists, refusing to overwrite: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    rt = rows(list(ANCHOR.finditer(check))[0].group(0), 'spots')
    assert sum(sum(v or 0 for v in r[6]) for r in rt) == WANT['filed'], 'filed total lost on disk'
    print('wrote %s (backup %s, re-parsed from disk)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
