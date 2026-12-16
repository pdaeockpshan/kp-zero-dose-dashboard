# -*- coding: utf-8 -*-
"""Document the 16-Dec-2026 day-5 round in _refresh/sources.json and _refresh/SOURCES.md.

Two files. sources.json gets six stale notes rewritten (cq, icmdd, noc, adv, ctran, zdlive), two
howto/extractor fields re-pointed at the patches that actually ran, and one new `cday` entry, because
CDLIVE / NDCOV / NDZD had never been registered at all - the three consts that carry the day-4
coverage grid and the day-5 zero-dose register were undocumented, which is exactly where a split
vintage hides. SOURCES.md gets the new prose section.

Every figure is copied out of the payloads as they now stand (read back with the bundled Node binary
and vm.runInNewContext, not with a regex) and against the HEAD blob for the before side, plus the two
guard reports re-run for this write-up: verify_dec5_1216.py (51 passed / 0 failed) and _jscheck_1216.py
(10 blocks ok, block 1 at 25,079,242 chars). check_ctran_intact.py supplies the per-const char measures
and proves CTRAN is byte-identical to the pre-day-5 backup.

sources.json is only written if an indent=1 / ensure_ascii=False round-trip reproduces the current
file byte for byte, so the formatter style is proven before any edit is applied.

Run with --apply to write; without it both edits are measured and reported, nothing is saved.
"""
import io
import json
import os
import shutil
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "SOURCES.md")
SJ = os.path.join(HERE, "sources.json")
STAMP = time.strftime("%Y%m%d_%H%M%S")
APPLY = "--apply" in sys.argv

ND = "\u2013"          # en dash, written literally so the exact-match asserts below are honest
EM = "\u2014"

# ------------------------------------------------------------------ notes

CQ = (
    "CQ carries the running round's operational read. NID Dec-26 (DEC-26-1, started 12-Dec) is at campaign day 5, "
    "ICM cluster and monitoring tables read 16-Dec-2026 15:40-16:11 PKT: CQ.icm 37 districts, 12,599 clusters / "
    "88,193 households / 198,475 children recorded / 180,561 vaccinated / 17,921 still missed, 1,173 of 1,401 UCs "
    "reporting (the 15-Dec 21:15 read was 1,166 UCs on 12,420 clusters and 195,732 recorded); team-monitoring "
    "entries 87,433 in 37 districts with Bannu filing again; fixed sites monitored 4,487 in 37; transit sites "
    "visited 2,567 in 35; supervisor monitoring 5,779 supervisors over 5,781 clusters - the two columns no longer "
    "agree, so both are published as read rather than reconciled. CQ.adm (37 districts, target 6,320,355, 5,062,432 "
    "vaccinated, 438,555 still missed, 778,700 NA) does NOT move with them: it is still the 15-Dec-2026 23:04 IDIMS "
    "district" + ND + "UC control-room export at day 4, because no 16-Dec district" + ND + "UC export was filed and "
    "the portal coverage view carries no campaign-day dimension. The page therefore shows a day-5 monitoring grain "
    "over a day-4 administrative grain and says so in src.admin, #adHint, decZdNote(), cdHint and the round-by-round "
    "hint instead of silently retagging one of them. Applied together with ICMDD, NOCD, NDZD and ADV by "
    "_patch_dec5_1216.py. The earlier round stays for comparison: SNID Nov-26 day 1 (02-Nov coverage district 10:43 "
    "reconciled cell-for-cell with UC 10:43 - 996 UCs, target 4,808,167, vaccinated 1,372,776, still missed 156,119; "
    "ICM cluster 10:33, 2,996 clusters in 882 of 996 UCs; team 10:35; transit 10:37), built by build_nov26_refresh.py "
    "and applied by patch_nov26_refresh.py. The supervisor UC export does not reproduce the portal's supervisor "
    "percentages, so CQ.icm.sv and NOCD.sp keep the portal values and that export only feeds ICMQ.aic.")

ICM = (
    "16-Dec-2026 15:47 UC-wise read (district-grain table read 15:40 agrees with it on every cluster count): 1,401 UC "
    "rows across 37 districts, 12,599 clusters, 88,193 households, 83,727 doors knocked, 4,164 not reached, 1,348 "
    "dwelling-without-door, 198,475 children recorded, 180,561 vaccinated, 17,921 still missed, 926 team-did-not and "
    "1,900 team-visited-but-missed, 14,112 NA, 983 refusal, 10,035 GR with 9,239 vaccinated, 164,319 seen, 160,303 "
    "marked on a form, 68 marked without a form, 1,837 EPI-register mismatches, 111 unvaccinated under-1, 558 PCA and "
    "176 MA. mon is 0 for the whole round. Khyber/Bara UC AKAKHEL MAIRA is still absent, so the monitoring register "
    "holds 1,401 UCs while NDCOV keeps the 1,402 of the administrative register - the two are shown side by side, "
    "never blended. The same window feeds CQ.icm / CQ.meta and NOCD, and the same patch moved NDZD to the 16-Dec "
    "18:36 portal coverage read while CDLIVE stayed at 15-Dec 23:04 / day 4; the pages' own Last Update header "
    "(03:35-04:00) is a cached label, not a data-as-of stamp.")

NOC = (
    "Every icm_*.csv under Downloads is loaded; module comes from the filename (_supervisor/_fixed/_transit, plain = "
    "team visits), campaign from the Campaign name column. District names must match the dashboard spellings "
    "(ABOTABAD, BAR SWAT, ...). NEOC is login-gated - drop the CSV exports into Downloads and re-run. NOCD's "
    "NID Dec 26 block is the 16-Dec-2026 16:11 report-table read: team-monitoring entries 87,433 in 37 districts, "
    "fixed sites monitored 4,487 in 37, transit sites visited 2,567 in 35, and per-district supervisor check/supervise "
    "rate objects in sp (rates, not counts - the 5,779 supervisors / 5,781 clusters live in CQ.meta.src). What the "
    "15-Dec corroboration settled, and what the 16-Dec read then proved, is that the teams column is not a team "
    "register: the same table reported 3,286 on 15-Dec at 21:15, 43,422 in a 16-Dec 16:00 read and 87,433 at 16:11, "
    "while form-24 line lists of 85,819 and 87,296 rows expose only 295 district-teams, 5,674 UC-teams and 18,997 "
    "UC-team-days at a distinct key, so the column counts monitoring forms and the daily/cumulative basis stays "
    "unconfirmed. The 15-Dec cross-check reconciled the other three at district grain (fixed 4,412 live rows vs 4,410 "
    "published, transit 2,466 vs 2,461, supervisor 5,697 vs 5,685 - the misses are rows filed after the report table "
    "was read). No published figure was moved on the strength of a line-list count: the report tables are the "
    "register and the line lists corroborate them.")

ADV = (
    "Every advance_reports_*.xls under the roots is loaded - each file is self-contained, and a campaign present in "
    "several exports is taken from the newest file (so dropping a new year's file is enough). Staleness tracks only "
    "the newest file. A campaign newer than the newest advance report (SNID Nov 2026 first) is taken from the "
    "portal's UC-wise summary coverage export summary_<campaign>_<date>_<time>.xls: its zero-routine-dose reported "
    "column is the same per-UC figure the advance report carries (proved on SNID Sept 2026, 62,128 on both), while "
    "its covered column counts children covered by the NEXT round, so such a round keeps recorded only and covered "
    "stays a dash until a later round reports. The district and province roll-ups of the same summary name are "
    "refused (no Tehsil / no UC Code) and the newest readable UC-wise file wins; its totals row must re-add from its "
    "own rows. Campaign names without a month/year go in config.campaigns; anything else unknown aborts the extract. "
    "NID Dec 2026 changes source mid-round, and the row states it: the recorded column is now the EOC portal "
    "summary-reported-coverage UC-wise table read 16-Dec-2026 18:36 PKT (day 5) - 1,402 rows, 46,524 recorded, covered "
    "null - because the 16-Dec IDIMS district" + ND + "UC daily control-room export was not filed. Before this read "
    "ADV row 43 carried 1,312 rows / 43,176 recorded while NDZD had already moved to 46,045, so the register was one "
    "round behind itself; the two now agree exactly, and NDZD is asserted equal to ADV.r[43] cell for cell. The "
    "consequence that must stay visible: this register sits one read ahead of the day-attributed coverage grid "
    "(CDLIVE day 4, 15-Dec 23:04) whose zd total is 46,045, a +479 split vintage, disclosed in ADV.src rather than "
    "reconciled away. Advancing it again needs a new IDIMS export, not another copy of the portal view.")

CTR = (
    "16-Dec-2026 midday read (export 14:54, installed 14:59 by patch_ctran_1216b.py in place of the same date's "
    "04:56 / 05:01 read - both copies carry read '2026-12-16', so the day-5 arrays are what prove which one is "
    "embedded): the approved-teams register is identical at 19 lines / 618 teams / 1,236 members, so this refresh "
    "moved filings, not approvals; the spot tab still carries 534 rows in the same (district, spot) order and 620 "
    "teams. Day-5 opened with 6 spots / 35 children in Lakki Marwat and Nowshera, one of them a filed zero on a spot "
    "whose days 1-4 stay blank (a leading null, rendered as unfiled). Days 1-4 were back-filled, not left frozen: D1 "
    "430/34,641 -> 446/35,398, D2 426/26,276 -> 444/26,872, D3 403/23,334 -> 419/23,861, D4 60/1,163 -> 104/1,895, "
    "and D4's district set widened from 7 to 10 (ABOTABAD, DIKHAN, DIRLOWER, HARIPUR, KHYBER, KOHAT, LAKKIMRWT, "
    "MALAKAND, MARDAN, NOWSHERA). Filed rows 430 -> 447, filed teams 499 -> 519, filed children 85,414 -> 88,061 "
    "(+2,647). 53 rows moved: 48 only extended their day array, 1 changed metadata only, and 4 DIKHAN rows were "
    "restated in place by the district - each row took the next-listed spot's figures (wrapping at row 155) and two "
    "cells were edited beyond the rotation (day-1 21 -> 19, day-2 103 -> 59), so 552 became 506 and day-2 fell 44. "
    "The dashboard follows the tab exactly; nothing is re-keyed by hand. Three rows gained the UC name/code the "
    "earlier read left blank, which is why district_fixed fell 26 -> 2 while districts stayed 19. Audit otherwise "
    "stable: total_gap_rows 0 / total_gap 0 (the sheet's own total never contradicts its day columns), 3 "
    "blank-total rows carrying 987 children, zero_team_rows 0, filed-zero cells 11 -> 14. Day columns stay positional "
    "(index 0 = Day-1, interior nulls kept, trailing trimmed) and every consumer derives its own day ceiling, so a "
    "new filing day needs no UI change - which is why no transit string on the page was edited for either read. "
    "'Copy of District wise details' is the sheet's stale duplicate and is never read. Transit children stay out of "
    "the district coverage totals.")

ZDL = (
    "SNID Nov-26: 26,478 reported (IDIMS Form-2B); 24,078 digitized = 22,651 Nov line-list rows + 1,427 persistent "
    "SNID Sept records; 2,400 reported children not yet digitized. Re-read 15-Dec-2026 21:52 PKT: reported, digitized "
    "and persistent are unchanged, so no rendered figure moves, while the NEIR vaccinated split moved from 11,150 "
    "(10,858 newly + 292 persistent) to 11,235 (10,940 + 295) with 9,299 standing not vaccinated and 3,544 refusals. "
    "The published source note once decomposed the 24,078 digitized total as 19,107 + 1,427; that pair is the "
    "QR-scanned subtotal (20,534), so the note now states both sums. nuc (376) is the district|tehsil|UC group count "
    "from the 08-Dec linelist export and is not re-derived from the dashboard. The NID DEC 26 tracker view is a "
    "different, in-round instrument (15-Dec: 16,612 Form-2B reported, 9,435 digitized incl. 494 persistent, 710 "
    "vaccinated, 781 refusals) and is never blended with the campaign's own recorded zero dose - which since 16-Dec "
    "is 46,524 on 1,402 UCs in NDZD / ADV (portal coverage read, day 5) against CDLIVE's 46,045 at day 4. The "
    "day-5 patch left ZDLIVE byte-identical; see the day-5 section of SOURCES.md.")

CDAY = {
    "const": ["CDLIVE", "NDCOV", "NDZD"],
    "howto": "CDLIVE and NDCOV are cut together from the IDIMS district" + ND + "UC daily control-room export "
             "(Export_tbl_controlroom *.csv in Downloads) at the same grain and the same day, so one day cannot "
             "move without the other - _patch_1215h.py is the day-4 install. NDZD comes from the portal's "
             "summary-reported-coverage UC-wise view read off the owner's signed-in tab (read-only DOM), and the "
             "16-Dec day-5 install is _patch_dec5_1216.py. A patch that moves NDZD without a fresh IDIMS export "
             "must state the split vintage in ADV.src and the hints, and must assert vo == v1+v2+v3+v4 still holds "
             "in CDLIVE before writing.",
    "label": "NID Dec-26 day-attributed coverage grid (CDLIVE / NDCOV) and the recorded zero-dose register (NDZD)",
    "note": "Three consts, two vintages on purpose. CDLIVE is the IDIMS NID December 2026 district" + ND + "UC daily "
            "control-room export read 2026-12-15 23:04 PKT, as-of 15-Dec, campaign day 4: 37 district rows over 28 "
            "columns (d,dv,tg,hp,hv,vh,tgo,vo,na,ref,rm,sna,srf,sm,left,zd,v1-v4,hp1-4,hv1-4), totalling target "
            "6,320,355, all-children vaccinated 6,130,122 against the 7,246,620 over-5 target, houses planned "
            "4,896,681 / visited 4,885,353, rm = na+ref = 811,903+44,602, sm = sna+srf = 427,407+30,767 and recorded "
            "zero dose 46,045. NDCOV is the same read re-cut for the campaign tables (day 4, 1,402 UCs = tot[9]). "
            "Only 2 of 37 districts (Peshawar, Khyber - the extended-age pair) filed a day-4 row; the other 35 are "
            "carried at their day 1-3 figures, revised in 24 districts since the 08:00 read, and NDCOV.sub says so. "
            "NDZD is the recorded-zero-dose register at UC grain, [rowIndex, zd, ucCode], and since 16-Dec it comes "
            "from a different instrument: the EOC portal summary-reported-coverage UC-wise table read 16-Dec-2026 "
            "18:36 PKT, 1,402 rows / 46,524 children, campaign day 5. No 16-Dec IDIMS district" + ND + "UC export was "
            "filed and the portal coverage view has no campaign-day dimension, so the day-4 grid was NOT rewritten "
            "from it - doing so would break vo == v1+v2+v3+v4 and mislabel day-attributed columns. The +479 between "
            "NDZD and CDLIVE.zd is therefore a disclosed source change mid-round, stated in ADV.src, decZdNote(), "
            "#adHint and cdHint, never smoothed. Extended-age (0-10 Peshawar/Khyber) rows stay out of the district "
            "rows: the published targets are the 0-5 band, so that activity is a caveat, not a numerator.",
    "patterns": ["Export_tbl_controlroom*.csv"],
    "portal": "IDIMS > NID December 2026 district" + ND + "UC daily control-room export (CSV) for CDLIVE / NDCOV; "
              "EOC portal summary-reported-coverage UC-wise view for NDZD - both read as exports or read-only DOM, "
              "never fetched with the owner's session by an external tool",
    "roots": ["C:\\Users\\HD\\Downloads"],
}

# ------------------------------------------------------------------- main

raw = io.open(MD, encoding="utf-8", newline="").read()
if "\r" in raw:
    raise SystemExit("ERR SOURCES.md is not LF-only")
assert "## NID Dec-26 day 5" not in raw, "day-5 section already written"
assert raw.endswith("\n")

SEC = """## NID Dec-26 day 5: the portal moved, the control-room export did not (16-Dec-2026, 14:54-19:42)

The owner's instruction of 16-Dec named seven streams - *"kindly check and update special approved transit teams
coverage data from spreadsheet opened in built-in browser. Also kindly check coverage data, ICM HH clusters data, ICM
team monitoring, fixed site, transit site, supervisors data, recorded zero dose data and update the dashboard"*. Six
of them moved, the seventh (coverage) could not, and that asymmetry is the whole story of this round: it is the first
day of the campaign where the monitoring instruments and the administrative register are at different vintages, and
the page says so at every place a reader would otherwise infer agreement.

Two patches ran against `index.html` and nothing else: `patch_ctran_1216b.py` (transit sheet, 14:59) then
`_patch_dec5_1216.py` (portal reads, 19:42). Both went dry first, then `--apply`, each behind a timestamped backup.
The master stands at **28,999,290 B / sha1 8d168a3672**, 31,322 CRLF pairs, 0 lone CR, and the three clones are
still at HEAD (28,994,488 B, stamp `Updated 16-Dec-2026 14:45`), so the round is +4,802 B of master-only work.

### Coverage stayed day 4, and the register that changed source mid-round

The 16-Dec IDIMS NID December 2026 district{sep}UC **daily control-room export was not filed**. `CDLIVE` and `NDCOV`
are cut from that one table, so they stay at read 2026-12-15 23:04 PKT / as-of 15-Dec / **day 4** - byte-identical,
verified by hash against the pre-patch state rather than asserted. `vo == v1+v2+v3+v4` still holds per district and
`CDLIVE.zd` is still 46,045.

Recorded zero dose *did* move, because a different instrument carries it: the EOC portal summary-reported-coverage
UC-wise table read **16-Dec-2026 18:36 PKT**, cumulative campaign day 5. `NDZD` therefore goes 1,316 -> **1,402 UC
rows** and 46,045 -> **46,524 children**, and `ADV` row 43 (NID Dec 2026) is rebuilt from the same rows so the
register agrees with itself.

| zero-dose surface | before | after | source |
| --- | --- | --- | --- |
| `CDLIVE.zd` (day-attributed grid) | 46,045 | **46,045 (unchanged)** | IDIMS district{sep}UC export, 15-Dec 23:04, day 4 |
| `NDZD` UC rows | 1,316 / 46,045 | **1,402 / 46,524** | portal coverage view, 16-Dec 18:36, day 5 |
| `ADV.r[43]` | 1,312 / 43,176 | **1,402 / 46,524** | same rows as `NDZD`, asserted cell for cell |
| `NDCOV.ucs` | 1,402 | 1,402 | administrative register, unchanged |

Two things fall out of that table and both are published, not hidden:

* **The two zero-dose totals now differ by +479.** Until this round `NDZD` equalled `CDLIVE.zd` exactly, because
  both came from the 23:04 export. That tie is gone by design: rewriting the day-attributed grid from a view with no
  campaign-day dimension would have broken the day-sum identity and mislabelled columns, so the split vintage is
  stated in `ADV.src`, `decZdNote()`, `#adHint`, the round-by-round hint and `cdHint`.
* **`ADV` was the stale one, not the portal.** Its Dec-26 row still carried 43,176 on 1,312 UCs - the day-3 figure -
  while `NDZD` had already been re-vintaged to 46,045 at day 4. So the fix here is not "the portal value is newer":
  it is that one register had been left a round behind its own source. `ADV.asof` moves to 2026-12-16; covered stays
  null until a later round reports, exactly as the Nov-26 rule already states.

`ZDLIVE` is byte-identical after the patch (checked against the pre-day-5 backup), and the live tracker's NID DEC 26
funnel is a separate in-round instrument that is never blended with either zero-dose register.

### ICM household clusters (form 11), district 15:40 and UC 15:47

`ICMDD` and `CQ.icm` move to the 16-Dec reads together: 1,401 UC rows in 37 districts, **12,599 clusters** (was
12,420), 88,193 households, 83,727 doors knocked, 4,164 not reached, **198,475 children recorded** (was 195,732),
**180,561 vaccinated** (was 178,110 - 91.0 % recall), 17,921 still missed, 10,035 GR / 9,239 GR vaccinated, 164,319
seen. The district-grain table read at 15:40 agrees with the UC-grain table read at 15:47 on every cluster count, and
the UC list is the same 1,401 as the 15-Dec read - Khyber/Bara UC AKAKHEL MAIRA is **still absent**, so the monitoring
register holds 1,401 UCs against the administrative register's 1,402 and the two are shown side by side, never
blended. `CQ.adm` (37 districts, 5,062,432 vaccinated, 438,555 still missed, 778,700 NA) stays the 15-Dec 23:04 export
for the same reason `CDLIVE` does.

### Team, fixed-site, transit-site and supervisor monitoring (16:11 snapshot)

`NOCD`'s NID Dec 26 block and `CQ.meta` are re-cut from the 16-Dec 15:40-16:11 window: team-monitoring entries
**87,433 in 37 districts** (Bannu files again - 36 districts on 15-Dec), fixed sites monitored **4,487 in 37**,
transit sites visited **2,567 in 35**, supervisor monitoring **5,779 supervisors over 5,781 clusters**.

The teams column is now provably a form counter, not a team register, and the page says so. The same table reported
3,286 on 15-Dec at 21:15, 43,422 in a 16-Dec 16:00 read and 87,433 at 16:11, against form-24 line lists of 85,819 and
87,296 rows whose distinct grains are only **295 district-teams, 5,674 UC-teams and 18,997 UC-team-days**
(`_cap/team_grain_1216.py`). No daily/cumulative basis is stated anywhere on the portal, so `CQ.meta.src.nm` carries
the restatement rather than a cleaner-sounding claim. Supervisor 5,779 {ne} clusters 5,781 is the first read where the
two columns disagree; both are published as read instead of one being reconciled into the other. `NOCD.sp` holds
per-district check/supervise *rate* objects, not counts - a sum of it is meaningless, which is why the supervisor
figures live in the prose and not in that field.

There was no fixed-site IDIMS export on 16-Dec, so the fixed-site stream is the portal report table only.

### Special approved transit points: the midday re-read opened day 5 and rewrote days 1-4

The sheet was opened again at 14:54, so the anonymous `export?format=xlsx` route ran a second time the same day
(`_xfer_transit_1216b.xlsx`, 110,873 B - no cookies, no owner session, the sheet is never written). Both reads are
stamped 2026-12-16, so `patch_ctran_1216b.py` proves which copy is embedded by the day-5 arrays, not by the date.

| day | 16-Dec 04:56 | 16-Dec midday |
| --- | --- | --- |
| Day-1 | 430 spots / 34,641 | **446 / 35,398** |
| Day-2 | 426 / 26,276 | **444 / 26,872** |
| Day-3 | 403 / 23,334 | **419 / 23,861** |
| Day-4 | 60 / 1,163 (7 districts) | **104 / 1,895 (10 districts)** |
| Day-5 | not filed | **6 / 35 (LAKKIMRWT, NOWSHERA)** |
| filed children | 85,414 | **88,061** |

Days 1-4 were *back-filled*, which is the opposite of the 05:01 read's behaviour (there, exactly 30 rows moved and
each only gained a Day-4 cell). This time 53 rows moved: 48 extended their day array, 1 changed metadata only, and
**4 DIKHAN rows were restated in place by the district**. That is a re-key, not a new filing: each row took the
next-listed spot's figures (wrapping at row 155) and two cells were edited beyond the rotation (day-1 21{arrow}19,
day-2 103{arrow}59), so the four arrays go 552{arrow}506 and the province's day-2 total *falls* by 44. The dashboard
follows the tab exactly - nothing is re-keyed by hand - and the patch lists those four rows by index so a future
refresh sees the restatement rather than absorbing it.

Register-side nothing else moved: 19 lines / 618 teams / 1,236 members identical, 534 spot rows in the same order
carrying 620 teams. Filed spots 430{arrow}447, filed teams 499{arrow}519, filed-zero cells 11{arrow}14 - including a
Day-5 filed zero on `MOTORWAY TOLL PLAZA` whose days 1-4 stay blank (`[null,null,null,null,0]`, a leading null the
page renders as unfiled, never as zero). Three rows gained the UC name/code the earlier read left blank, which is why
the extractor's `district_fixed` fell 26{arrow}2; `total_gap` stays 0, so on no row does the sheet's own total cell
contradict its day columns, and the 3 blank-total rows still carry 987 children between them. No UI string changed:
`dayN`, `cdTranDayCounts` and `cdTranCompRender` derive the day ceiling and every transit figure at runtime, and the
patch greps the transit lines for a hardcoded day or filed-spot figure and aborts if one survives.

### Verification, and what this round did not touch

Figures were not trusted from the patch's own report. `_cap/head_vs_work.py` compares every payload const between
`git show HEAD:index.html` and the working copy by brace span and hash: **exactly six consts differ** -
`CQ` 73,672{arrow}74,011, `ICMDD` 124,997{arrow}125,232, `NOCD` 10,272{arrow}10,627, `NDZD` 26,544{arrow}28,178,
`ADV` 485,620{arrow}487,022, `CTRAN` 46,209{arrow}46,507 emitted block{sep}47,052 object{sep}chars - and four are
byte-identical (`CDLIVE`, `NDCOV`, `TRIG`, `ZDLIVE`). Note the two CTRAN units are different measures of the same
payload, not a contradiction. `check_ctran_intact.py` then proves the current `CTRAN` is hash-identical to the
pre-day-5 backup, so the transit work and the portal work did not overlap.

`verify_dec5_1216.py` is an independent post-apply guard that re-derives every figure from the capture JSONs rather
than importing the patch, so a shared bug cannot certify itself: **51 passed, 0 failed**, including `NDZD` stamped
16-Dec day 5, `ADV.r[43]` identical to `NDZD`, `CDLIVE` still day 4 / 23:04 with `vo == v1+v2+v3+v4` and `zd` still
46,045, the split disclosed as +479, the day-5 window present at all four JS prose sites, no stale 21:15{arrow}21:16
escape left, and the day guards (`dN<=4`, `dayN<=4`, `(CDY.dayBasis||1)<=4`) intact rather than widened.
`_jscheck_1216.py` re-checks all 10 inline script blocks separately (the single-file app repeats top-level helper
names across `{sep}script` tags, so a whole-file check would hide a collision): all ok, block 1 at 25,079,242 chars,
and `VAL` still 1,945 rows / 22,798 children / 97.3 % confirmed with `VCH` 4,828 - this round touched no validation
payload.

Driven in the in-app browser on the local `index.html`: the Daily analysis tab renders day 5 correctly and degrades
honestly where nothing is filed ("day 5 not filed yet", "1,116,498 behind"), the transit panel shows the 6-spot /
35-child Day-5 register with its "no figure filed" card and map caption, and `p-cday`, `p-hcamp`, `p-cpost`, `p-hzd`,
`p-zreg` / `p-adv` all carry the day-5 values with zero console errors. **Not claimed:** no visual screenshot review
- `take_screenshot` returns `NATIVE_BROWSER_VIEWPORT_UNAVAILABLE` while the surface is hidden, so this is DOM
verification.

One pre-existing divergence is reported rather than patched: 24 `ADV` tehsil spellings disagree with the portal's own
(`_cap/probe_zdjoin_1216.py`), which is why the zero-dose join is keyed on district + UC name + 8-digit UC code and
never on tehsil.

"""

SEC = SEC.format(sep=ND, arrow=EM, ne=ND)

before = io.open(SJ, encoding="utf-8", newline="").read()
if "\r" in before:
    raise SystemExit("ERR sources.json is not LF-only")
data = json.loads(before)
assert json.dumps(data, indent=1, ensure_ascii=False) == before, "formatter style would not round-trip"
untouched = {g: {k: json.loads(json.dumps(v)) for k, v in data[g].items()} for g in ("auto", "manual")}
keys_before = {g: sorted(data[g]) for g in ("auto", "manual")}
assert keys_before["manual"] == sorted(keys_before["manual"])

m, a = data["manual"], data["auto"]
assert m["cq"]["note"].startswith("CQ carries the running round's operational read. NID Dec-26"), m["cq"]["note"][:48]
assert "15-Dec-2026 21:15-21:16 PKT" in m["cq"]["note"], "cq note is not the 15-Dec evening one"
assert m["icmdd"]["note"].startswith("15-Dec-2026 21:15 read:"), m["icmdd"]["note"][:40]
assert "85,814 live rows" in a["noc"]["note"] and "3,286 stands" in a["noc"]["note"]
assert "NID Dec 2026 recorded zero dose" not in a["adv"]["note"]
assert m["ctran"]["note"].startswith("16-Dec-2026 04:56 read, installed by patch_ctran_1216.py"), m["ctran"]["note"][:56]
assert "day-3 recorded zero dose of 43,176" in m["zdlive"]["note"], "stale day-3 claim has already gone"
assert "cday" not in m, "cday already registered"

m["cq"]["note"], m["icmdd"]["note"], a["noc"]["note"] = CQ, ICM, NOC
a["adv"]["note"] = ADV
m["ctran"]["note"], m["zdlive"]["note"] = CTR, ZDL
m["icmdd"]["extractor"] = ("_icm_val_1215e.py (validator) + _patch_icm_1215e.py (15-Dec splicer); "
                           "_cap/verify_icm_dist_1216.py + _cap/verify_uc_1216.py (16-Dec cross-grain check) + "
                           "_patch_dec5_1216.py (16-Dec day-5 splicer)")
m["cq"]["howto"] = m["cq"]["howto"].replace(
    "splice with a guarded patch (_patch_icm_1215e.py for the 15-Dec evening read)",
    "splice with a guarded patch (_patch_icm_1215e.py for the 15-Dec evening read, _patch_dec5_1216.py for the "
    "16-Dec day-5 portal reads)")
m["ctran"]["howto"] = m["ctran"]["howto"].replace(
    "patch_ctran_1216.py for the 16-Dec one:",
    "patch_ctran_1216.py for the 16-Dec 05:01 one and patch_ctran_1216b.py for the 16-Dec midday one: "
    "when two reads share a date, the patch asserts the newest day array it is installing, not just the read date:")
assert "patch_ctran_1216b.py" in m["ctran"]["howto"] and "_patch_dec5_1216.py" in m["cq"]["howto"]
m["cday"] = CDAY
data["manual"] = {k: m[k] for k in sorted(m)}
data["auto"] = {k: a[k] for k in sorted(a)}

out = json.dumps(data, indent=1, ensure_ascii=False)
assert "\r" not in out and json.loads(out) == data
assert sorted(json.loads(out)["manual"]) == sorted(keys_before["manual"] + ["cday"])
assert sorted(json.loads(out)["auto"]) == keys_before["auto"], "auto keys moved"
back = json.loads(out)
for g in ("auto", "manual"):
    for k, v in back[g].items():
        if (g, k) in (("manual", "cq"), ("manual", "icmdd"), ("manual", "ctran"), ("manual", "zdlive"),
                      ("manual", "cday"), ("auto", "noc"), ("auto", "adv")):
            continue
        assert v == untouched[g][k], "unrelated entry %s.%s changed" % (g, k)
for need in ("12,599", "46,524", "87,433", "88,061", "5,779", "1,173", "+479", "295 district-teams"):
    assert need in out, "figure missing from the registry: %s" % need
assert "day-3 recorded zero dose of 43,176" not in out and "12,420 clusters / 86,940" not in out
assert back["manual"]["cday"]["roots"] == ["C:\\Users\\HD\\Downloads"], "cday root moved or got escape-mangled"

if APPLY:
    shutil.copyfile(SJ, os.path.join(HERE, "_bak_sources_before_dec5_%s.json" % STAMP))
    shutil.copyfile(MD, os.path.join(HERE, "_bak_sources_before_dec5_%s.md" % STAMP))
    io.open(SJ, "w", encoding="utf-8", newline="").write(out)
    io.open(MD, "w", encoding="utf-8", newline="").write(raw + SEC)
    chk = io.open(SJ, encoding="utf-8", newline="").read()
    assert chk == out and json.loads(chk) == data
    md = io.open(MD, encoding="utf-8", newline="").read()
    assert md == raw + SEC and "\r" not in md
    print("sources.json %d -> %d chars (manual %d -> %d entries)"
          % (len(before), len(out), len(keys_before["manual"]), len(back["manual"])))
    print("SOURCES.md %d -> %d bytes, %d -> %d lines"
          % (len(raw.encode("utf-8")), len(md.encode("utf-8")),
             len(raw.split("\n")), len(md.split("\n"))))
    print("backups _bak_sources_before_dec5_%s.{json,md}" % STAMP)
else:
    print("DRY sources.json %d -> %d chars, manual %d -> %d entries, 7 edits"
          % (len(before), len(out), len(keys_before["manual"]), len(back["manual"])))
    print("DRY SOURCES.md +%d bytes, +%d lines, %d headings"
          % (len(SEC.encode("utf-8")), SEC.count("\n"), SEC.count("\n## ") + SEC.count("\n### ")))
print("No publishing performed - stamp and version.txt belong to push_master.py, not this script.")
