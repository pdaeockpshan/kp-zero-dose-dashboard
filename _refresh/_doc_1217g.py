# -*- coding: utf-8 -*-
"""Register the 17-Dec-2026 13:09 coverage round in sources.json.

Five entries move. cday (CDLIVE/NDCOV/NDZD) and adv carry the new vintage and the two tooling rules
this round exposed: an added campaign day changes the payload contract and every day-bound in the JS,
and a src string that cites a new total must be written in the same patch as the rows behind it.
sbc and ctran record reads that were deliberately NOT installed, with the reason, so a later round
does not mistake the held payload for a missed refresh. icmdd's extractor field named two scripts
under _cap/ that do not exist in this repo.

Run with --apply to write.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')

DASH = '\u2013'   # en dash, as used throughout the registry
MDASH = '\u2014'  # em dash

CDAY_HOWTO = (
    'CDLIVE and NDCOV are cut together from the IDIMS district' + DASH + 'UC daily control-room export '
    '(Export_tbl_controlroom *.csv in Downloads) at the same grain and the same day, so one day cannot '
    'move without the other ' + MDASH + ' _patch_1215h.py installed day 4 and _patch_1217e.py installed '
    'day 5. NDZD is now cut from that same export (ZeroRt summed per UC over its filed days), so the '
    'register and the grid carry one recorded total; the older portal-view route (_patch_dec5_1216.py) '
    'is obsolete and must not be replayed, because it puts NDZD a read ahead of CDLIVE and re-opens the '
    '+479 split vintage the 17-Dec round retired. Adding a day changes the payload contract, not only the '
    'numbers: CDLIVE goes from 28 to 31 columns' + ' (v5/hp5/hv5 inserted after the v4 group), and every '
    'day-bound in the JS moves with it (hp/hv day guard, dose columns, cumulative day sum, cdDayInc, dayOK, '
    'tot.cell.dcov, the deck dayBasis test, F.dcov, the F.dayN tile, the tab badge) ' + MDASH + ' the EDITS '
    'list in _patch_1217e.py is that sweep and its stale-bound probes (dayN<=4, dN<=4, n>4, dayOK<=5) refuse '
    'to write if any survivor is left. Before writing, assert vo == v1+v2+v3+v4+v5, rm == na+ref and '
    'sm == sna+srf against the KP totals, NDZD grouped by district == CDLIVE.zd district by district, and '
    'that tg/tgo/left are carried from the previous payload rather than re-derived (the build JSON omits '
    'them deliberately, so a KeyError there is the guard working). NDCOV labels districts in display case '
    '(WAZIR-S Lower) while CDLIVE carries the export codes (WAZIR-S LOWER): join them through the same '
    'strip-and-upper the master uses and assert 37/37 unique, or a rename drops a district silently.'
)

CDAY_NOTE = (
    'Three consts, one vintage since 17-Dec. CDLIVE is the IDIMS NID December 2026 district' + DASH + 'UC '
    'daily control-room export (Export_tbl_controlroom (11).csv) read 2026-12-17 13:09 PKT, campaign day 5, '
    'as-of 16-Dec: 37 district rows over 31 columns (d,dv,tg,hp,hv,vh,tgo,vo,na,ref,rm,sna,srf,sm,left,zd,'
    'v1-v5,hp1-5,hv1-5). KP figures: vaccinated all-children 6,362,020 against the 7,246,620 over-5 target '
    '(87.79%), households vaccinated 5,492,775 on 5,078,845 planned / 5,064,936 visited, NA 841,843, '
    'refusals 49,737 (rm = na+ref = 891,580), recorded zero dose 48,646; day totals v1 2,129,920 / v2 '
    '1,910,607 / v3 1,949,533 / v4 193,801 (restated from 193,293) / v5 178,159, and only the extended-age '
    'pair (Peshawar, Khyber) filed days 4 and 5. asof is the campaign day' + "'" + 's own date, never the '
    'extraction time ' + MDASH + ' proved from the export itself: Cday 5 stamps 143 of its 144 rows 16-Dec and '
    'Cday 4 stamps 143 of 144 rows 15-Dec, so the 17-Dec stamps in the file are late corrections to earlier '
    'days, and no Cday 6 exists. NID Dec-26 started 12-Dec, so day N is 11+N Dec. The first install of this '
    'read stamped asof 17-Dec and the browser caught it (decZdNote rendered "Day 5 (17-Dec-2026)" against '
    'hardcoded "Day 5 (16-Dec)" prose); index.html was restored from backup and re-patched rather than '
    'patched again on top. Two-stage row shape, and both halves matter: in the embedded literal CDLIVE.r is '
    'positional arrays indexed against CDLIVE.k, and the statement immediately after the const rewrites them '
    'into keyed objects (CDLIVE.r=CDLIVE.r.map(a=>{const o={};CDLIVE.k.forEach((x,i)=>o[x]=a[i]);return o;})), '
    'so a payload tool reads and writes arrays while a page consumer reads r.d / r.zd. NDCOV is the same read '
    're-cut for the campaign tables (day 5, 1,402 UCs = tot[9], targets carried unchanged) and its sub states '
    'that the other 35 districts are held at their day 1' + DASH + '3 figures, revised in 13 districts since '
    'the 15-Dec 23:04 read. NDZD is the recorded-zero-dose register at UC grain, [rowIndex, zd, ucCode]: 1,402 '
    'rows / 48,646, held at the published 1,402-UC grain as 1,318 filed UCs plus 84 explicit zeros, 125 rows '
    'moved (+2,122 net) against the 16-Dec read. ADV.r[43] is the same campaign' + "'" + 's recorded column on '
    'the Recorded & Covered page: _patch_1217e.py rewrote ADV.src to cite one 48,646 total but left that '
    'column at 46,524, so the table contradicted its own source note until _patch_1217f.py re-based it '
    'row-for-row on NDZD (they share ADV.u ordinals positionally). Extended-age (0-10 Peshawar/Khyber) rows '
    'stay out of the district grid: Export_tbl_controlroom (10).csv (vo 1,132,368, zd 443) shares 743 of its '
    '745 (UCID,Cday) keys with (11) at different values, so the two are the same UC-days filed under two '
    'activity names and summing them double-counts; the published targets are the 0-5 band.'
)

ADV_TAIL = (
    'NID Dec 2026 is fed by the IDIMS district' + DASH + 'UC daily control-room export, not by the portal '
    'view: recorded 48,646 over 1,402 rows (1,300 non-zero), covered null until a later round reports it. '
    '_patch_1217f.py re-bases ADV.r[43] positionally from NDZD ' + MDASH + ' same ADV.u ordinals, same '
    'geography order ' + MDASH + ' and asserts NDZD grouped by district equals CDLIVE.zd for all 37 districts '
    'before writing, so the register column and the day-attributed grid carry one figure out of one read. '
    'The 16-Dec state (ADV 46,524 against CDLIVE 46,045, a disclosed +479 split vintage) is closed, and '
    'ADV.src now says the register and the grid agree. The tooling rule this round exposed: the Recorded & '
    'Covered table draws ADV.r[ci] at runtime, so rewriting ADV.src to cite a new total without moving that '
    'row in the same patch leaves the page contradicting itself two lines below the note ' + MDASH + ' check '
    'the Total row, not the prose.'
)
ADV_ANCHOR = 'NID Dec 2026 changes source mid-round'

ICMDD_EXTRACTOR = (
    '_icm_val_1215e.py (validator) + _patch_icm_1215e.py (15-Dec splicer) + _patch_dec5_1216.py (16-Dec '
    'day-5 splicer). The 16-Dec cross-grain pair named here earlier (verify_icm_dist_1216.py, '
    'verify_uc_1216.py) ran as one-shots out of the capture folder outside this repo and read transient '
    'page dumps that are not kept, so it is not re-runnable from a clone; the two repo-resident scripts are '
    'the route.'
)

SBC_APPEND = (
    ' 17-Dec held read: a 13:28 GViz re-query returned 2,338/2,352 rows where the installed 10:57 read '
    'carried 3,141, and it dropped a campaign, while every surviving 2026 record stayed why=' + chr(39) +
    'Boycott' + chr(39) + ' and 95 of 96 NID Dec-26 rows were byte-identical ' + MDASH +
    ' a filtered view of the same workbook, not an owner deletion, so const SBC still stamps 10:57 '
    'deliberately. Installing it would delete ~789 barrier records; ask the owner to clear the sheet '
    'filter instead.'
)

CTRAN_APPEND = (
    ' 17-Dec held, not installed: the fresh read keeps 560 spot rows / 531 spot identities and the same '
    '29 duplicated identities, but the Karak block restated its filing history two lines sideways '
    '(new[i][6][:3] == old[i-2][6][:3] for i = 116..122), Karak day-1 moved from 159 to 293, two '
    'previously blank Takht-e-Nasrati lines now file, one UC renamed (HARIPUR/31202011 Abboatabad Adda renamed to Peshawar Adda) and the province total went from 92,949 to 93,542. That breaks the '
    'documented append-only assertion new[:len(old)] == old, so the register waits for the owner to confirm '
    'the restatement rather than publishing a row-order shift as new filing.'
)


def main():
    apply = '--apply' in sys.argv
    raw = io.open(SRC, encoding='utf-8', newline='').read()
    assert '\r' not in raw, 'sources.json is LF-only by convention'
    d = json.loads(raw)

    old_howto = d['manual']['cday']['howto']
    old_note = d['manual']['cday']['note']
    assert 'portal' in old_howto and '28 columns' in old_note
    d['manual']['cday']['howto'] = CDAY_HOWTO
    d['manual']['cday']['note'] = CDAY_NOTE

    adv = d['auto']['adv']['note']
    i = adv.index(ADV_ANCHOR)
    d['auto']['adv']['note'] = adv[:i] + ADV_TAIL

    d['manual']['icmdd']['extractor'] = ICMDD_EXTRACTOR
    d['manual']['sbc']['howto'] = d['manual']['sbc']['howto'] + SBC_APPEND
    d['manual']['ctran']['howto'] = d['manual']['ctran']['howto'] + CTRAN_APPEND

    # the file is hand-keyed, not sorted: prove the writer reproduces it byte for byte apart from the edits
    trail = '\n' if raw.endswith('\n') else ''
    probe = json.dumps(json.loads(raw), indent=1, ensure_ascii=False) + trail
    assert probe == raw, 'sources.json is not plain indent=1 output - refusing to re-serialise it'
    j = json.dumps(d, indent=1, ensure_ascii=False) + trail

    # guards on the registry as it will read
    doc = json.loads(j)
    assert doc['manual']['cday']['note'] == CDAY_NOTE
    assert doc['auto']['adv']['note'].endswith('not the prose.')
    for frag in ('48,646', '31 columns', '_patch_1217e.py', '_patch_1217f.py'):
        assert frag in doc['manual']['cday']['note'], frag
    assert '_cap/verify_icm_dist_1216.py' not in j, 'the stale _cap path survived'
    assert doc['manual']['sbc']['howto'].endswith('clear the sheet filter instead.')
    assert doc['manual']['ctran']['howto'].endswith('as new filing.')
    assert len(j) > len(raw)

    print('sources.json %d -> %d chars' % (len(raw), len(j)))
    print('  cday.howto %d -> %d, cday.note %d -> %d' % (
        len(old_howto), len(CDAY_HOWTO), len(old_note), len(CDAY_NOTE)))
    print('  adv.note %d -> %d' % (len(adv), len(d['auto']['adv']['note'])))
    if not apply:
        print('DRY RUN - file unchanged')
        return
    bak = os.path.join(HERE, '_bak_sources_before_1217g.json')
    io.open(bak, 'w', encoding='utf-8', newline='').write(raw)
    io.open(SRC, 'w', encoding='utf-8', newline='').write(j)
    print('APPLIED wrote sources.json (backup %s)' % os.path.basename(bak))


if __name__ == '__main__':
    main()
