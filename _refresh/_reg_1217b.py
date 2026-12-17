# -*- coding: utf-8 -*-
"""Document the 17-Dec-2026 second pass: six trigger registers, the 17-Dec transit read, the 17-Dec leftovers read.

No dashboard file is touched here. const TRIG was installed by _patch_trig6_1217.py and const CTRAN +
const SBC by _patch_ctran_sbc_1217.py. sources.json is rewritten from a parsed copy and every entry other
than the four edited ones is asserted byte-identical afterwards, so a documentation pass cannot move data.
"""
import io
import json
import os
import shutil
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')
DOC = os.path.join(HERE, 'SOURCES.md')
MARK = '## The 17-Dec second pass'
EDITED = ('trig', 'ctran', 'sbc')

TRIG_LABEL = ('EOC control-room triggers (MPQA, ICM, admin coverage, missed children covered, '
              'still NA, still refusal) - district-wise')

# ---------------------------------------------------------------- the false intake sentence, both files
TRIG_HOWTO_OLD = ("The portal's other three triggers (missed children covered, still NA, still refusal) "
                  "carry no feedback and are not extracted, and the NEAP table on the same page is not read.")
TRIG_HOWTO_NEW = (
    "The same page also lists missed children covered, still NA and still refusal. The portal exports all "
    "seven registers in one file, so const TRIG has carried six tables since the 17-Dec 10:32 read (mpqa, "
    "icm, admin, mcov, stillna, stillref); the three new ones have no feedback column, so they render as "
    "Not tracked exactly as admin coverage does. The NEAP table on the same page is still not read. tot is "
    "[flagA, flagB, distinct UCs, feedback] and the flag count is tot[0]+tot[1], which is deliberately not "
    "the UC count: a UC that met both conditions raises two flags but stays one UC, so 17-Dec prints 623 "
    "flags over 481 union councils as 568 UC-trigger pairs. The top-level uc field holds that register-wide "
    "distinct UC-row count (481) because summing the per-table UC columns would double-count those 55 ICM "
    "UCs. Each band table carries a cut sentence stating that its sub-band split (15%, 12%, 6%) is a reading "
    "aid and not a portal threshold.")
MD_OLD = ("The other three compliance triggers (missed children covered, still NA, still refusal) carry no "
          "feedback and are not extracted, and the NEAP table on the same page is not read.")
MD_NEW = ("The other three compliance triggers (missed children covered, still NA, still refusal) had no "
          "feedback column and were not extracted until 17-Dec-2026, when the portal's own export showed all "
          "seven registers in one file and the payload grew to six tables; the NEAP table on the same page is "
          "still not read.")

TRIG_NOTE_OLD = 'of which 355 have feedback, 19 pending.'
TRIG_NOTE_NEW = ('of which 355 had feedback at 07:53 and 356 by the 10:32 export, so 18 pending.')
TRIG_NOTE_ADD = (
    " Second read the same morning (10:32 PKT, the portal's own 'CR Trigger Feedback 2026-12-17_10-32-31.xls' "
    "export the owner downloaded, 481 UC rows over 37 districts) is what is published: it carries six registers "
    "where the browser read had three, which is the movement behind the owner's 'triggers are more' - the "
    "dashboard had simply never surfaced missed children covered (10 UCs in 5 districts), still NA (16 in 4) or "
    "still refusal (3 in 2). Flags 623 = MPQA 55 + ICM 429 + admin 110 + 10 + 16 + 3 over 481 distinct UCs, i.e. "
    "568 UC-trigger pairs, because ICM's 322 + 107 flags fall on 374 UCs with 55 carrying both. The three new "
    "registers are band tables and the pendency gate is unchanged: TRIGFB stays {mpqa:1,icm:1}, so none of them "
    "prints a Pending column. The published cut is still portal Day 1 and TRIG.asof stays 2026-12-17."
)

CTTRAN_HOWTO_OLD = 'patch_leftover_transit_1216d.py for the 16-Dec 23:11 evening one'
CTTRAN_HOWTO_NEW = ('patch_leftover_transit_1216d.py for the 16-Dec 23:11 evening one and '
                    '_patch_ctran_sbc_1217.py for the 17-Dec one (that module swaps CTRAN and SBC in a '
                    'single guarded pass and additionally asserts the emitted block row-for-row: the 8 '
                    'differing row lines must each be unique in the old block, present once in the master '
                    'and absent from the new block, so the swap cannot half-land and cannot be replayed)')
CTTRAN_NOTE_ADD = (
    "17-Dec-2026 read, installed by _patch_ctran_sbc_1217.py: the approved-teams register is again "
    "byte-identical at 19 lines / 618 teams / 1,236 members, the spot tab keeps its 560 rows in the same "
    "order with the same 531 identities, and days 1-3 did not move at all - 472/37,133, 471/27,784 and "
    "446/24,745 in both reads. Eight rows only extended: seven HANGU spots (Baland Khel bridage, Tora Wari "
    "Adda, Kacha Pakha Adda, CH Hangu, Dr Hamid Akbar Clinic, Abdul Ali CP, DHQ hospital) gained days 4 and "
    "5, and DIKHAN / Bannu Road gained day 5. Day 4 therefore went 152 spots / 2,317 children -> 159 / 2,471 "
    "and day 5 111 / 664 -> 119 / 816, so filed children rose 92,643 -> 92,949 (+306) with filed rows steady "
    "at 473, filed teams at 549 and tab teams at 650. Nothing was restated, so no closed day was rewritten. "
    "The 29 repeated spot identities and the 982 double-filed children are unchanged, so cdTranCap still "
    "derives the same disclosure sentence. Read through the same anonymous export?format=xlsx route; the "
    "sheet was never written and _diff_1217 was a positional comparison, because keying the 560 rows by "
    "(district, UC code, spot name) collapses the 29 duplicates and had first reported 18 NOWSHERA rows as "
    "going blank - see _ctran_cmp_1217.py."
)

SBC_HOWTO_OLD = 'which is what patch_leftover_transit_1216d.py did for the 16-Dec 22:50 read'
SBC_HOWTO_NEW = (SBC_HOWTO_OLD + ' and _patch_ctran_sbc_1217.py did for the 17-Dec 10:57 one')
SBC_NOTE_STAMP_OLD = 'Embedded read 2026-12-16T22:50:48+05:00'
SBC_NOTE_STAMP_NEW = 'Embedded read 2026-12-17T10:57:56+05:00'
SBC_NOTE_MIX_OLD = 'rather than guessed into an existing code.'
SBC_NOTE_MIX_NEW = (
    'rather than guessed into an existing code. The 17-Dec read is what sits in the file now: the same 3,141 '
    'rows and the same 27 tabs, with only two rows moved - 2026-12-nid:q148 and :q149, both MANSEHRA / Balakot, '
    're-coded by the owner from Unclassified to Other. So the NID Dec 26 mix reads Boycott 96 / Security 47 / '
    'HR 3 / Other 3 / Unclassified 0, KP-wide Other goes 72 -> 74 and Unclassified 284 -> 282, and the tab\'s '
    'audit note no longer carries unknown_category.why=2 because nothing is unclassified any more. Every target, '
    'covered, missed, NA, household, area, team and status figure is identical between the two reads: the owner '
    'restates classifications in place, which is the ordinary movement on this sheet and changes no coverage '
    'claim. The installer proves it - extract_sbc.validate() runs first, the embedded span is asserted equal to '
    'its own json.dumps serialization before replacement, all 3,141 ids are asserted present in both reads, and '
    'the only allowed row delta is that q148/q149 pair.')

SECTION = """## The 17-Dec second pass: six trigger registers, then the transit and leftovers re-reads (17-Dec-2026, 10:32-11:07)

The owner's instruction was *"i have downloaded triggers fresh file in C:/downloads kindly check and update the dashboard
as on NEOC dashboard triggers are more. Also check the approved transit points spreadsheet for any updated coverage, SBC
spread sheet for any updates and publish the changes."* Three sources, one round. The trigger part landed first
(`_patch_trig6_1217.py`), then the two sheet reads (`_patch_ctran_sbc_1217.py`).

### Why the portal showed more triggers than the dashboard

Because the dashboard had been reading three registers and the portal publishes seven in one export. The owner's
`CR Trigger Feedback 2026-12-17_10-32-31.xls` (Downloads, read-only parse, district aggregates only) carries 481 UC rows
across 37 districts and, besides MPQA / ICM / administrative coverage, three more NID DEC-26 registers:

| table | rule | columns | flags | distinct UCs | district rows | feedback |
| --- | --- | --- | --- | --- | --- | --- |
| mpqa | UC microplan score below 90% | Need improvement / Serious issues | 55 | 55 | 17 | 55 |
| icm | poorly covered or missed area | Poorly covered area / Missed area | 429 | 374 | 34 | 356 |
| admin | UC coverage outside 70-115% | Coverage < 70% / Coverage > 115% | 110 | 110 | 26 | none |
| mcov | covered < 25% of its missed children | Covered < 15% / Covered 15-25% | 10 | 10 | 5 | none |
| stillna | >= 10% of tracked children still NA | Still NA 10-12% / Still NA >=12% | 16 | 16 | 4 | none |
| stillref | >= 5% of tracked children still refusing | Still refusal 5-6% / Still refusal >=6% | 3 | 3 | 2 | none |

**623 flags across 481 union councils, i.e. 568 UC-trigger pairs.** Flags and UCs are different numbers and the dashboard
now says so everywhere: `tot` is `[flagA, flagB, UCs, feedback]`, flags are `tot[0]+tot[1]`, and the only place the two
diverge is ICM, where 55 UCs met both conditions (322 + 107 flags on 374 UCs). The new top-level `uc` field is the
register-wide distinct UC-row count, because adding the per-table UC columns would double-count those 55. Each band table
carries a `cut` sentence so nobody reads 15%, 12% or 6% as a portal threshold - they are sub-splits of a single flag.
MPQA is byte-for-byte the 07:53 read (48 / 7 / 55 / 55) and ICM's feedback column moved 355 -> 356, so pendency is 18 not
19. `TRIGFB` stays `{mpqa:1, icm:1}`: the portal has no feedback column for the other four, so they print *Not tracked*
rather than a pending count, which the earlier admin table already established.

The owner's ask was specifically to see how many UCs raised how many triggers, so the count is now on every surface:
`pendTrig()` gained a **Triggers** column next to *Flagged UCs* (with a tooltip stating the double-count rule) and a
**KP total** row, each chip prints its flag number and its UC number as two figures rather than one, `#trigStatus`
derives the whole sentence from the payload, `PENDTABS` runs to seven entries, and the deck's trigger slide header is
`Trigger / Round / Rule / Flagged UCs / Triggers / Feedback`. Nothing is typed - all of it is `tot[0]+tot[1]` at render time.

### Special approved transit teams: an extension, not a restatement

Re-read from the owner's shared *10 days SIA Transit* sheet through the anonymous `export?format=xlsx` route (no cookies,
no owner session, nothing written back; `_refresh/_xfer_transit_1217.xlsx` -> `extract_ctran.py` ->
`out/ctran_1217.json` + `out/ctran_block_1217.js`). Against the embedded 16-Dec evening read:

- approved-teams register **byte-identical** (19 lines / 618 teams / 1,236 members), so approvals did not move;
- spot tab keeps **560 rows in the same order** with the same **531 identities**; **days 1-3 unchanged**
  (472/37,133, 471/27,784, 446/24,745 in both reads);
- **8 rows extended only**: seven HANGU spots gained days 4 and 5 (Baland Khel bridage `[155,55,114]` ->
  `[155,55,114,141,108]`, Tora Wari Adda, Kacha Pakha Adda, CH Hangu, Dr Hamid Akbar Clinic, Abdul Ali CP, DHQ hospital)
  and DIKHAN / Bannu Road gained day 5. No day-1..3 cell was rewritten;
- day 4 **152 spots / 2,317 children -> 159 / 2,471**, day 5 **111 / 664 -> 119 / 816**, so filed children
  **92,643 -> 92,949** (+306) with filed rows steady at 473, filed teams 549 and tab teams 650;
- the **29 repeated spot identities and 982 double-filed children are unchanged**, so `cdTranCap` still derives the same
  disclosure sentence and the published figure stays the as-read total rather than a de-duplicated one.

`_ctran_cmp_1217.py` is the diff, and it is **positional on purpose**. Keying the 560 rows by (district, UC code, spot
name) collapses the 29 duplicates and pairs a row with a district-mate's figures - the first run reported "18 NOWSHERA
rows went blank" while its own day tallies said nothing had moved. The corrected version asserts the identity order is
unchanged and then zips, which is what produced the 8-row result above.

### Leftovers / SBC register: two rows re-coded, nothing else

Re-read through `extract_sbc.py` (anonymous GViz, allowlisted columns only, 330 s scan, no cookies, nothing written
back; `out/sbc.json`, run log `out/sbc_1217_run.log`). 27 tabs and 3,141 rows in both reads, ids identical. Exactly two
rows moved: `2026-12-nid:q148` and `:q149`, both MANSEHRA / Balakot, `why` re-coded **Unclassified -> Other** by the
owner. So the NID Dec-26 mix is Boycott 96 / Security 47 / HR 3 / Other 3 / Unclassified 0, KP-wide Other 72 -> 74 and
Unclassified 284 -> 282, and the tab's audit note lost `unknown_category.why=2`. Every target, covered, missed, NA,
household, area, team and status figure is identical (NID Dec-26 still 149 records, 394,366 target, 4,168 covered,
390,139 still missed, 118 / 10 / 21 resolution). This is the ordinary movement on that sheet: restating a classification
is not new filing, so no coverage claim changed.

A note on the two diff scripts: the SBC row comparison first keyed on a signature tuple, which hid the change as an
add/remove pair; the stable `id` field is the join key and showed the truth (2 rows, not 25). The byte delta is
accounted for exactly: -14 (the two category strings) -25 (campaign note) -24 (audit note) = -63, which is what the
installer asserts before writing.

### Guards on the payload swap

`_patch_ctran_sbc_1217.py` dry-runs by default. It runs `extract_sbc.validate()` on the leftovers payload, proves the
embedded `const SBC` span equals its own `json.dumps` serialization (so it is not guessing the shape), re-derives the
transit day tallies with the page's own rule (a 0 cell is filed, a null is not) and refuses to write if they differ from
159/2,471 and 119/816, asserts the transit register text identical, asserts each of the 8 new row lines unique in the new
block and absent from the master while each old line is unique in both, sweeps every `cdTran` / `CTRAN` / `SBC.` consumer
line for a hardcoded figure, keeps pure CRLF and an unchanged line count (31,359), and lands through a temp file +
`os.replace` after re-verifying the written bytes. Backup
`_bak_index_before_ctransbc_1217_20261217_110637.html`; `const TRIG` was patched by `_patch_trig6_1217.py` against
`_bak_index.html_before_trig6_20261217_105011.html`.

### Verified in the browser, master only

`index.html` reloaded from disk on the patched build (built-in browser, no screenshots taken - the surface was hidden, so
this is DOM and geometry inspection, not a pixel render). Zero console messages on either tab.

- **Daily analysis / transit card**: `#cdTranSrc` = "register read 2026-12-17"; `#cdTranCnt` = "19 district lines - 560
  approved spots - 473 filed"; cards read 618 teams / 1,236 members / 19 of 19 lines Done / 473 of 560 filed / **92,949**
  recorded ("549 teams ... across days 1-5 (169.3 per team)"); `#cdTranDay` lists all ten days with the live counts in
  the labels (Day 4 - 159 spots, Day 5 - 119 spots, Days 6-10 none filed); driving it to Day 4 gives "159 of 560 spots
  filed - Day 4", legend "Approved spots 560 / Filed that day 159 / Recorded at those spots **2,471** / Approved teams at
  them 205" and 401 spots still unfiled for that day; the unfiled register header reads "441 of 560 approved spots have no
  Day-5 figure - 87 have never filed". The duplicate-spot sentence still renders "29 spot rows repeat a spot already
  listed on the tab (Bannu 3, Nowshera 26), so at least 982 ... are filed twice."
- **SBC tab**: header "Read 2026-12-17T10:57:56+05:00", NID Dec 2026 selected, "149 records in this view", cards 149
  records / 118 not resolved / 21 resolved / 390,139 still missed / 4,168 vaccinated / 394,366 under-5 target, barrier
  mix Boycott 96 / Security 47 / HR 3 / Other **3** / Unclassified **0**, Mansehra follow-up row 2 records / 3,262
  children. The Barrier filter still offers Unclassified, which is correct - it is a real code on other tabs.
- **Triggers**: `node --check` passed on all 10 inline script blocks (26,926,936 chars) and the re-patched file re-parses.

**`preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html` still carry the 16-Dec reads.** The
master moved three times this round (TRIG, then CTRAN + SBC); the clones sync when `push_master.py` runs, which needs the
owner's typed publish words.
"""


def main():
    raw = io.open(SRC, encoding='utf-8', newline='').read()
    before = json.loads(raw)
    old_doc = io.open(DOC, encoding='utf-8', newline='').read()
    assert MARK not in old_doc, 'SOURCES.md already carries this section'
    assert '\r' not in old_doc, 'SOURCES.md is not LF-only'

    d = json.loads(raw)
    trig, ctran, sbc = d['manual']['trig'], d['manual']['ctran'], d['manual']['sbc']

    def rep(field, holder, old, new, label):
        assert holder[field].count(old) == 1, '%s anchor %r not unique' % (label, old[:40])
        holder[field] = holder[field].replace(old, new)

    assert trig['label'] != TRIG_LABEL
    trig['label'] = TRIG_LABEL
    rep('howto', trig, TRIG_HOWTO_OLD, TRIG_HOWTO_NEW, 'trig.howto')
    rep('note', trig, TRIG_NOTE_OLD, TRIG_NOTE_NEW, 'trig.note')
    assert trig['note'].endswith('read or stored.'), trig['note'][-40:]
    trig['note'] = trig['note'] + TRIG_NOTE_ADD
    rep('howto', ctran, CTTRAN_HOWTO_OLD, CTTRAN_HOWTO_NEW, 'ctran.howto')
    ctran['note'] = CTTRAN_NOTE_ADD + ' ' + ctran['note']
    rep('howto', sbc, SBC_HOWTO_OLD, SBC_HOWTO_NEW, 'sbc.howto')
    rep('note', sbc, SBC_NOTE_STAMP_OLD, SBC_NOTE_STAMP_NEW, 'sbc.note stamp')
    rep('note', sbc, SBC_NOTE_MIX_OLD, SBC_NOTE_MIX_NEW, 'sbc.note mix')

    out = json.dumps(d, ensure_ascii=False, indent=1)
    assert out != raw
    back = json.loads(out)
    assert json.dumps(back, ensure_ascii=False, indent=1) == out, 'sources.json is not round-trippable'
    for group in ('auto', 'identical_group', 'repo', 'variants', 'version_files'):
        assert json.dumps(before[group], ensure_ascii=False) == json.dumps(back[group], ensure_ascii=False), group
    assert sorted(before['manual']) == sorted(back['manual'])
    for k in before['manual']:
        if k in EDITED:
            continue
        assert json.dumps(before['manual'][k], ensure_ascii=False) == json.dumps(back['manual'][k], ensure_ascii=False), k
    for k, v in (('trig', trig), ('ctran', ctran), ('sbc', sbc)):
        assert back['manual'][k] == v
        assert sorted(before['manual'][k]) == sorted(v), k
    assert TRIG_HOWTO_OLD not in out and 'are not extracted, and the NEAP' not in out
    assert '19 pending' not in out
    assert back['manual']['ctran']['const'] == ['CTRAN'] and back['manual']['sbc']['const'] == 'SBC'
    assert '92,949' in back['manual']['ctran']['note'] and 'q148' in back['manual']['sbc']['note']
    assert '623' in back['manual']['trig']['note'] and '481' in back['manual']['trig']['howto']

    new_doc = old_doc.rstrip('\n') + '\n\n' + SECTION
    assert old_doc.count(MD_OLD) == 1, 'SOURCES.md trigger sentence anchor missing'
    new_doc = new_doc.replace(MD_OLD, MD_NEW)
    assert MD_OLD not in new_doc and MARK in new_doc and new_doc.count(MARK) == 1
    assert new_doc.startswith(old_doc[:800])

    stamp = time.strftime('%Y%m%d_%H%M%S')
    shutil.copyfile(SRC, os.path.join(HERE, '_bak_sources.json_before_1217b_%s.json' % stamp))
    shutil.copyfile(DOC, os.path.join(HERE, '_bak_SOURCES.md_before_1217b_%s.md' % stamp))
    if '--apply' not in sys.argv:
        print('DRY RUN sources.json %d -> %d bytes, SOURCES.md %d -> %d bytes'
              % (len(raw.encode('utf-8')), len(out.encode('utf-8')),
                 len(old_doc.encode('utf-8')), len(new_doc.encode('utf-8'))))
        raise SystemExit('not applied - pass --apply')
    io.open(SRC, 'w', encoding='utf-8', newline='').write(out)
    io.open(DOC, 'w', encoding='utf-8', newline='').write(new_doc)
    chk = io.open(SRC, encoding='utf-8', newline='').read()
    assert chk == out, 'sources.json written != candidate'
    assert json.loads(chk)['manual']['trig']['label'] == TRIG_LABEL
    assert io.open(DOC, encoding='utf-8', newline='').read() == new_doc
    print('OK sources.json %d -> %d bytes; SOURCES.md %d -> %d bytes'
          % (len(raw.encode('utf-8')), len(chk.encode('utf-8')),
             len(old_doc.encode('utf-8')), len(new_doc.encode('utf-8'))))
    print('No dashboard file touched. No publishing performed.')


if __name__ == '__main__':
    main()
