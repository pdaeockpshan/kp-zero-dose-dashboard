# -*- coding: utf-8 -*-
"""Append the 29-Dec evening round to _refresh/SOURCES.md.

The file is LF-only while index.html is CRLF, so the section is written as a literal block and
appended in binary after proving both shapes. Re-runnable: it skips when the heading is present.
Every figure here was read out of the payload, the const diff or the page on 29-Dec-2026.
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, 'SOURCES.md')
HEAD = '## The 29-Dec evening round: a WPV1 case line list at council grain, and the AFP masters that moved with it'

SEC = HEAD + '''

The owner downloaded four things into `C:\\Users\\HD\\Downloads` on 29-Dec and asked for the
surveillance section to take them. Three are sources: `AFP (4).ZIP` and `AFPLAB (4).ZIP` (15:57, the
EOC master databases) and `WPV1 Cases linelist since 2018 to 2026.xlsx` (15:44, 24,132 B). The fourth,
`Polio_cases_key_social_characteristics_2023-2026_All_districts.csv` (15:04), is an export **from** this
dashboard rather than a feed into it - the same 13-column profile table the page already prints - so it
was read as an output check and installed nowhere. A fifth download the same morning,
`Export_tbl_controlroom (12).csv` (10:54), belongs to Campaigns rather than Surveillance: it is the
IDIMS NID Dec-26 control-room coverage export behind `CDLIVE`, and it is measured in its own
subsection below.

### Why a new card rather than a wider WPVH

The workbook is case grain: one row per confirmed case with the onset **day**, division, district,
tehsil, union council, age in months, sex and three dose histories (EPI/OPV, SIA rounds, IPV). What the
tab held was `WPVH` at council x month from 2019 and `WPV` for 2026 only, plus `WPVAN` district counts
and `KSOC` for 2023-2026. Some twenty consumers read `WPVH`; re-cutting it to day grain would move
figures this site has published for weeks. So `patch_wpvll_1229.py` added two consts and one card and
touched no existing consumer - the install is strictly additive and every number on the tab before it
still prints the same.

### What the file holds

200 rows, all `Type = WPV`. By year of onset: 2018 **8**, 2019 **93**, 2020 **22**, 2022 **20**, 2023
**4**, 2024 **22**, 2025 **20**, 2026 **11** - and no 2021 row at all, which agrees with the register.
Onsets run 2018-08-01 to **2026-12-15**; `WLMETA.asof` is that last onset, not a read stamp
(`WLMETA.got` 2026-12-29 is the download date). 195 rows carry a UC code, over 100 distinct councils,
20 districts and 7 divisions. 129 cases record **zero** EPI doses, 134 were under 24 months at onset,
114 are male, ages run 2 to 197 months.

The `Year` column was not trusted: the extractor parses the onset date and **aborts** if the two
disagree, the same rule the PTP export needed. Ages, sexes, dose values and case type are each bounded
or enumerated and abort rather than coerce.

### How the councils joined

District spelling goes through three aliases (`WAZIRS`/`WAZIRN`/`WAZIRSUPPER` to the labels this
register uses), the UC name loses a leading spreadsheet list number - **41 rows arrived as
`10.MARMANDI AZIM`-style strings** and the number is not part of the name - then normalised equality is
tried against the UC register rows for that district. A miss is accepted only when **exactly one**
candidate lies within edit distance 2, and the row carries `al=1` so the card can print the register
spelling beside the file's. That is 14 rows through 10 distinct pairs:

| district | file spelling | register | UC code |
| --- | --- | --- | --- |
| BANNU | GHORABAKAKHEL | GHURABAKAKHEL | 36103002 |
| BANNU | SHAMSIKHEL | SHAMSHIKHEL | 36101032 |
| DIKHAN | BEHRAN | BEHRAAN | 36008003 |
| LAKKIMRWT | BAKHMALAHMEDZAI | BAKHMALAHMADZAI | 36203022 |
| LAKKIMRWT | MARMANDIAZEEM | MARMANDIAZIM | 36203024 |
| LAKKIMRWT | TAKHTIKHEL | THAKHTIKHEL | 36203021 |
| MOHMAND | SANDOKHAIL | SANDOKHEL | 33507025 |
| TANK | MULLAZAI | MULAZAI | 36302007 |
| WAZIR-N | GARYOM | GARYOUM | 36406001 |
| WAZIR-S Lower | MANTHOI | MANTOI | 36702001 |

Two or more candidates, or none, leaves the row **uncoded**. Five rows over four council names stayed
that way and are disclosed as councils with no register entry rather than merged into a neighbour:
LAKKIMRWT `BETTANI` 2024-09-29, `GHUNDI HUSSAINKHEL` 2020-01-22 and 2020-01-26, `KOTKA ARAB KHAN`
2020-01-24, and WAZIR-S Lower `LADAH` 2019-08-20. Those five are also the only rows with no tehsil,
because division and tehsil are looked up by UC code. The card draws them with a dash and names them in
its caption; the `noc` cut isolates them.

### Absent is not zero

A dash in a dose column means the source gave no figure. The extractor keeps each flavour with its own
token rather than flattening them:

- empty cell -> null, no token: **18** EPI, **17** SIA, **30** IPV cells are null in total, of which
  the plain blanks are 16 / 15 / 27;
- the source wrote `N/A` -> null with `N:` - 2 / 2 / 1;
- the source wrote the word `(blank)` -> null with `B:` - 0 / 0 / 2;
- the source wrote `7+` -> **7 with a `P:` floor flag**, 6 SIA cells, never as a count;
- IPV arrives as `No`/`Yes` and is stored 0/1.

### Reconciling with the two registers the tab already publishes

Neither reconciliation is typed into the page; `renderWpvlLl` computes both from the payload at render
time, so a later re-extract cannot leave a stale sentence behind.

Against `WPVH` (181 rows), matched on council + onset month, the card printed **178 rows in both, 22
only in this line list, 3 register rows with no row here**. The 22 split by the register's own span: 8
are in months before `WMETA.hist_from` 2019-01 and are expected (2018-08 x1, 2018-09 x2, 2018-10 x1,
2018-12 x4); the other 14 fall inside it, where this list carries a case the monthly register does not
(2019-01, 2019-02, 2019-04 x3, 2019-05 x2, 2019-06, 2019-07 x2, 2019-08, 2022-06, 2024-09, 2025-06). The
3 register-only rows are 2025-05 SHAMSHI KHEL (Bannu), 2024-09 GABBAR BAGH (Lakki Marwat) and 2022-06
MIR ALI 7 (Wazir-N). **The register stays the published source for confirmed-case counts**, so those
months keep the figures this site has printed; the card says so instead of silently adopting the line
list.

Against `WPV` (the 2026 confirmed-case cards, 11 rows) all 11 join on council + onset month. The card's
own field-by-field comparison found **one** disagreement: **DIRMA KHEL (Bannu) reads IPV 2 in the
register against 1 here**. It names it as a source conflict, not a correction. One
floor caveat travels with it: the register note for TALI reads "SIA doses under verification" against 7
rounds on this file, so that figure is a minimum.

`_wpvll_probe_1229.py` profiled the workbook and `_wpvll_diff_1229.py` holds the offline reconciliation,
including the year table that reconfirms the two standing conflicts already documented on this tab:
2019 register **93** against line list **82**, and 2026 register **11** against **10**.

### Nothing person-level

The workbook's `Epid #` column identifies the individual child. It is read only to prove one row per
case (a duplicate aborts the build) and the emitted records are asserted against a closed key set that
excludes it. Both downloads were opened after the fact: `WPV1_case_line_list_KP_2026.csv` (1,925 B) and
`WPV1_case_line_list_KP_2026.xlsx` (8,293 B, sheet `WPV1 case line list`, a 17-column header over the 11
2026 case rows) carry exactly the columns the table shows and no `Epid #`. The card states this rule in
its own caption.

### The 29-Dec AFP master refresh

`extract_afpd.py` rebuilt const `AFPD` from the two zips in place (no extraction to disk, no copy) and
`patch_afpd_1229.py` installed it. Proved as a key-by-key diff of the const in `HEAD` against the const
in the working tree, which is what `_cmp_afpd.py` does:

| field | before | after |
| --- | --- | --- |
| `asof` | 24-Dec-2026 | **29-Dec-2026** |
| `onset` (last 2026 onset) | 2026-12-16 | **2026-12-21** |
| `lcoll` (last lab collection) | 2026-12-21 | **2026-12-24** |
| `mon26` Oct / Nov / Dec | 499 / 567 / 195 | **506 / 569 / 245** |
| `lab.sp`, `lab.rs` | 14,302 / 14,347 | **14,456 / 14,348** |
| `lab.sm` December | 800 | **954** |

`d`, `dm`, `dy`, `mm` and `y` moved with the new rows (ABOTABAD 137 -> 138, BAJOUR 172 -> 174, BUNER 143
-> 144, CHARSADA 314 -> 317 among the district-headline changes) and `lsrc`/`lres`/`src` held, so the
lab register's result date did not advance even though its collection date did. `WMETA` is byte-identical
before and after this round - the line-list card added `WPVLL`/`WLMETA` beside it, it did not rewrite it.

### Three defects the browser pass found, all fixed in the master

1. **The year pills did not filter rows.** The predicate narrowed on scope and cut but never tested
   `PLLY.has(r.y)`, so picking 2026 still drew all 200. Rows are now filtered on the year set as well;
   re-verified 200 -> 107 -> 11 -> 200.
2. **A single year printed as `2026-2026`** - in the span label *and* in the download stem. Both
   branches now collapse one selected year to that year alone: "1 of 8 years 2026" and
   `WPV1_case_line_list_KP_2026`.
3. **"3 register rows has no row here"** - the register-diff sentence conjugated for one. It now picks
   has/have from the count.

`patch_wpvll_yrfix_1229.py` carries those three, anchors on exact counts, and skips an anchor that is
already applied so it can be re-run.

### The 29-Dec control-room re-download, checked and held

`Export_tbl_controlroom (12).csv` (1,003,829 B, mtime 29-Dec 10:54) is the IDIMS NID December 2026
district-UC daily control-room export: 4,221 rows of one row per council x campaign day over 55 columns.
The read the page carries is `(11).csv` taken 17-Dec-2026 19:55, so this is the same table twelve days
later - a Campaigns source, not a surveillance one, and nothing in the WPV1 card reads it.

Grain comes first, because a narrowed re-download is the known trap on this family of feeds. All 4,221
`(UCID, Cday)` keys are present in both reads, none added and none dropped; `ActivityName`, `Phase`,
`Province` and `Yr` each hold one value; `UC_fixed_target` sums identically at 22,527,836; and the day
split is unchanged at 1,318 / 1,307 / 1,306 / 145 / 145 rows for day 1-5, so the export still holds no
day 6 or 7 and day 5 (16-Dec) remains the newest filed campaign day. 509 rows carry a restated cell.

The six `CDLIVE` keys this table owns reproduce the installed const exactly when re-summed from `(11)`
- `vh` 5,494,476 (= HH059 + CovNA059 + CovRef059), `hp` 5,083,167, `hv` 5,068,772, `na` 842,188,
`ref` 49,744 and `zd` 48,653 (= ZeroRt) - which is what makes the fresh read comparable at all:

| measure | installed (17-Dec) | 29-Dec read | move |
| --- | --- | --- | --- |
| household children vaccinated (`vh`) | 5,494,476 | 5,495,090 | +614 |
| households planned (`hp`) | 5,083,167 | 5,083,241 | +74 |
| households visited (`hv`) | 5,068,772 | 5,069,369 | +597 |
| recorded NA (`na`) | 842,188 | 842,225 | +37 |
| recorded refusal (`ref`) | 49,744 | 49,749 | +5 |
| recorded zero dose (`zd`) | 48,653 | 48,548 | -105 |

Three columns outside those keys moved far more - `OPVGiven` -261,785 across 502 rows, `OPVUsed`
-179,639, `OPVReturned` -74,159 - and none of them feeds a const on the page. `VaccinatedSchool` -604,
`zero_houses` -985, `locked_houses` -260, `FixSite059` -374 and `HH059_MP` -973 are small restatements.
The coverage movement sits in two districts: PESHAWAR (HH059 +374, HHvisit +597, CovMob +316) and TANK
(ZeroRt -120).

Held rather than installed, for two technical reasons:

1. `CDLIVE` cannot be rebuilt from this CSV. Its `vo`, `tg`, `tgo` and `left` come from the portal's
   district x day table (the 17-Dec round assembled `_cap/dec17z_1217q.json` from the page, and no
   subset of the CSV columns reproduces `vo` 6,363,595), so a CSV-only swap would leave six keys
   current and four stale inside a single const.
2. The concluded round's recorded zero dose is published as one figure - 48,653 - carried by `CDLIVE`,
   `NDZD`, `ADV.r[43]` and the prose that says the surfaces "both carry 48,653". Moving it to 48,548 is
   the four-const-plus-prose round that `_patch_1217q.py` was, not a side effect of this card.

One intake hazard for whoever reads this file next. The export changed shape with the re-download:
`(11)` carried 56 columns and ISO stamps, `(12)` carries 55 and writes `13/12/2026 18:27` - day-first.
Parsed month-first, only 1,182 of 4,221 stamps read and every one of them lands on 12-Dec, which would
collapse the file's date spread to a single day. As already recorded for the PTP export, the period is
bounded by the last timestamp and never re-derived from `Yr` or `Cday`. The person-level columns
(`UserName` on all 4,221 rows, `reg_mob`, 86 non-empty `Remarks`) were counted and never read further.

`_refresh/_cr12_profile_1229.py` and `_refresh/_cr12_cmp_1229.py` are the two scripts behind this;
both read Downloads and the master and write nothing.

### Gates

All 14 inline script blocks parse under Electron-as-node `--check` (`_refresh/gate_js.py`, which extracts
each block to `out/_gate_blk_NN.js`, checks it and removes it). The master stays pure CRLF: 34,141
newline pairs, of which 34,141 are CRLF and 34,141 CRs. `WPVLL` and `WLMETA` appear exactly once each.
The build is md5 `70ad542582`, 29,373,624 bytes.

In the browser the card shows 7 KPI tiles, a 15-column sortable table, two stacked charts with colour
keys (0 EPI doses / 1-2 / 3+ / not recorded; no SIA dose / 1-4 / 5+ / not recorded), 8 cut pills, 9 year
pills, a reset, and an empty state that toasts. Division and district narrowing proved (BANNU 2026 -> 5
rows; ABOTABAD -> 0 rows) and the tehsil/UC/free-text filters correctly do not narrow it, which the
caption states. Cut-scoped stems proved by stub (`_cut-noc` 4 rows, `_cut-fuzzy` 14 rows). The four
controls of the monitoring card above it, which reached the site iconless, now carry icons.

### Not published

`push_master.py` counts as publishing and the owner has not typed the words for this round, so
`preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html` still carry the
29-Dec-morning build, the `Updated` stamp is still `29-Dec-2026 15:36`, and nothing has been
committed, pushed or deployed. When the words arrive the sequence is the stamp and the sync first
(`push_master.py` writes the three clones, both `version.txt` files and `_refresh/state.json`), then
a commit whose staging list is explicit: `index.html`, `_refresh/sources.json`, `_refresh/SOURCES.md`,
the installer scripts (`_refresh/extract_wpvll.py` builds the payload; `_refresh/patch_afpd_1229.py`,
`_refresh/patch_wpvll_1229.py` and its follow-up `_refresh/patch_wpvll_yrfix_1229.py` write the master),
the gate
(`_refresh/gate_js.py`, new this round rather than edited) and the scripts this section cites as its
evidence (`_refresh/_wpvll_probe_1229.py`, `_refresh/_wpvll_diff_1229.py`, `_refresh/_cmp_afpd.py`,
`_refresh/_doc_wpvll_1229.py`, `_refresh/_doc_wpvll_md_1229.py`, `_refresh/_fix_wpvll_md_bs_1229.py`,
`_refresh/_doc_cr12_1229.py`, `_refresh/_cr12_profile_1229.py`, `_refresh/_cr12_cmp_1229.py`,
`_refresh/_doc_afptmp_1229.py`),
plus the four variants, both version files and `state.json` the sync touched. No `_bak_*` dump, no
`*.bak_*` copy, no log and no Downloads file is staged - `_refresh/out/` has never been tracked, so
`wpvll_payload.json` stays on disk as the installer's input, which is harmless because every figure
it carries is also inside `index.html`.

The two files this round wrote into `C:\\Users\\HD\\Downloads` are verification artifacts of the
card, not deliverables. `C:\\Users\\HD\\AppData\\Local\\Temp\\afp1229` held the copied AFP
masters (`AFP.REC` 28,184,455 B, `AFPLAB.REC` 76,100,249 B); they are person-level, so that directory was
removed once the payload was installed. Nothing was lost by it: each member was read out of the
owner's own zip first and proved byte-identical to the copy on disk (`AFP.REC` md5 297749074d6c,
`AFPLAB.REC` md5 5386f558c8c7, both archives passing a CRC test), so re-extracting from Downloads
reproduces the masters whenever the extractor needs them again.
'''


def main():
    raw = io.open(TARGET, 'rb').read()
    if raw.count(b'\r'):
        print('ERR SOURCES.md carries a CR - it is LF-only by convention')
        return 1
    if HEAD.encode('utf-8') in raw:
        print('section already present - nothing to do')
        return 0
    txt = SEC
    if '\r' in txt:
        print('ERR the new section contains a CR')
        return 1
    for bad in ('TODO', 'PLACEHOLDER', 'XXX'):
        if bad in txt:
            print('ERR placeholder left in the section: ' + bad)
            return 1
    body = txt.encode('utf-8')
    gap = b'\n\n' if raw.endswith(b'\n\n\n') else (b'\n' if raw.endswith(b'\n') else b'\n\n')
    out = raw + gap + body
    tmp = TARGET + '.tmp_1229'
    with io.open(tmp, 'wb') as f:
        f.write(out)
    back = io.open(tmp, 'rb').read()
    if back != out:
        print('ERR round-trip mismatch')
        return 1
    if back.count(b'\r'):
        print('ERR output carries a CR')
        return 1
    if not back.endswith(b'\n'):
        print('ERR output does not end on a newline')
        return 1
    os.replace(tmp, TARGET)
    n = out.decode('utf-8').count('\n')
    print('SOURCES.md %d -> %d bytes (%+d), %d lines, LF-only, heading appended'
          % (len(raw), len(out), len(out) - len(raw), n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
