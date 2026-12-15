# -*- coding: utf-8 -*-
"""Append the 15-Dec-2026 evening sections to _refresh/SOURCES.md.

Two new prose sections (refusal clusters, evening re-read) plus one supersession sentence on the
existing `zdlive` MANUAL row, whose figures are the 08-Dec linelist vintage. Every edit is anchored
on a string that must occur exactly once, the LF-only style is asserted before and after, and the
file is written whole from the read copy so nothing else can drift.
"""
import io
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "SOURCES.md")

REFC = """## Refusal clusters and still-refusal PMCs (core team workbook, 15-Dec-2026)

The core team's second SBC file answers what the barrier register cannot: not *why* a UC was blocked,
but how much refusal each UC carried and which children were still refusals when the round closed.
`Ref Clusters & PMCs May to Nov 2026.xlsx` (686,564 B, in `C:\\Users\\HD\\Downloads` since 15-Dec-2026
19:21) holds a team-level refusal-cluster tab and a still-refusal PMC tab. `extract_refc.py` reads both
with `openpyxl` - local file only, no portal, no network, the workbook is never written - and emits
`_refresh/out/refc.json` (148,282 B); `patch_refc_sbc.py --apply` installs `const REFC`, the fifth SBC
view, its pane markup and its exports, dry run by default and anchoring every edit on a string that
must occur exactly once. `refresh.py run` / `inject --const REFC` can swap the payload now that the
block exists; the markup stays owned by the patch script.

* **The fold is recorded, not implied.** 12,672 team-level rows fold into 1,124 UC rows - SNID May-26
  323, Sep-26 413, Nov-26 388, over 439 distinct UC codes in 15 districts - and the PMC tab gives 976 rows
  (277 / 356 / 343) over 389 codes in 14 districts. A row is campaign x coded UC: it sums every team report
  filed against that UC in that round, so it is **not** a count of unique children and is never labelled as
  one. Each row keeps `srcRows`, the number of team rows folded into it, so the compression is visible.
  23,375 still-refusal children and 3,842 covered are the register's own filed figures, summed at district
  level and never presented as a province-wide child total.
* **Names are excluded at the parser and the exclusion is proved.** The clusters tab lists an AIC name and a
  team name per row; those two column positions are never selected. `--self-test` (writing
  `out/refc_selftest.json`) then collects every string cell that reached the registers and aborts unless each
  one is a campaign id or a district / tehsil / UC name from the UC administrative register, requires every UC
  code to exist in that register, and fails if the words *aic* or *team name* appear anywhere in the rows. That
  pass and the published pass produce identical `clusters`, `pmcs` and `campaigns` - only the `read` stamp and
  `elapsed` differ, 11 seconds apart - so the privacy claim is a structural result, not a promise.
* **Geography comes from the register, not the workbook.** District, tehsil and UC name are resolved by UC
  code against `out/ucreg.json`. Where the workbook text disagrees, the difference is reported as drift in
  the audit and never published as a location.
* **Blank is not zero.** No SNID Nov-26 covered cell is filed at all, so those groups emit `null` and render
  as a dash, while the PMCs tab files a literal `0` in all 343 Nov-26 rows. The two registers disagree on
  the same round; the view states the divergence instead of reconciling it.
* **Over-coverage is published, not clamped.** Sep-26 is internally inconsistent: 144 team rows file more
  covered children than reported and 130 more covered clusters than reported, some against a zero reported
  base. Those figures go out exactly as filed and the affected rows are flagged; nothing is capped at 100%.
* The view follows the shared SBC campaign / division / district / tehsil / UC / search filters and carries
  its own CSV and Excel exports named with the applied scope.

"""

EVENING = """## NID Dec-26 evening re-read (EOC portal, live tracker and transit sheet, 15-Dec-2026)

The owner asked for a fresh pass over everything open on the running round - coverages, ICM household
clusters, team / supervisor / fixed / transit monitoring, triggers, recorded zero dose and the special
approved transit points - between 19:32 and 21:58 PKT on 15-Dec-2026. Six consts were re-cut and two
deliberately were not.

* **ICM clusters and the four monitoring tables moved in one pass.** The UC-wise (dataview 5) and district-wise
  (dataview 3) cluster tables were captured at 21:14-21:15 into `_icm_uc_1215e.json` / `_icm_dist_1215e_full.json`
  and the four monitoring tables at 21:15-21:16 into `_team_1215e.json`, `_fixed_1215e.json`, `_transit_1215e.json`
  and `_sv_1215e.json`, all read off the owner's signed-in tab through the DOM - no cookies leave the browser and
  no external tool fetches the portal. `_icm_val_1215e.py` validates them (leaf columns come from the header
  colspans on the live page, and a Total row is narrower than a body row, hence the per-table shift), then
  `_patch_icm_1215e.py` rebuilds `CQ.icm`, `ICMDD`, `NOCD` and `CQ.meta` in one pass so no district figure can
  disagree with the UC table it was summed from. The read: 1,401 UC rows in 37 districts, 12,420 clusters,
  86,940 households, 82,620 doors knocked, 4,066 not reached, 195,732 children recorded, 178,110 vaccinated,
  17,629 still missed, 9,908 GR children with 9,116 vaccinated, 161,940 seen; teams monitored 3,286 in 36 districts
  (Bannu absent, and the portal never states whether the basis is daily or cumulative), fixed sites monitored
  4,410 in 37, transit sites visited 2,461 in 35, supervisor 5,685 supervisors over 5,685 clusters in 37.
* **One UC dropped out of the monitoring register.** Khyber/Bara UC AKAKHEL MAIRA filed an all-zero row in the
  previous read and is absent from this one, so `ICMDD` holds 1,401 UCs while `NDCOV` keeps the 1,402 of the
  administrative register. They are shown side by side and never blended, and the reason is in the note.
* **Triggers: 20:48, day 1 stands.** The roll-up (`_trig_rollup_1215e.json`, written to disk 20:48:24) carries
  511 UC rows cut on campaign_day 1: MPQA 48 need improvement + 7 serious = 55 UCs in 17 districts, all 55 with
  feedback and 5 ready for revalidate; ICM 319 poorly covered + 105 missed with 46 meeting both, so 378 distinct
  UCs in 34 districts, 293 fed back; administrative coverage 122 below 70% + 44 above 115% = 166 UCs in 25
  districts with no feedback recorded. The day selector was driven through Days 2, 3 and 4 and each returned no UC
  rows, so the later days are published as an empty query and never as zero triggers. The portal's own total row
  prints 163 missed and 544 poorly covered **areas** - UC tallies come only from the UC-wise rows.
  `extract_trig.py` re-checks a+b==total, a+b-both==total for ICM, feedback<=total, both<=min(a,b), the Total row
  against the column sums, duplicate districts, and the MPQA table against the embedded `MPQA` payload.
* **The day-4 coverage read cannot feed the day-3 register, so coverage did not move.** `CDLIVE`, `NDCOV` and
  `CQ.adm` stay on the IDIMS district-UC daily control-room export read 15-Dec 08:00 PKT (as-of 14-Dec): day 3,
  37 of 37 districts filed, 1,402 UCs, target 6,320,355, vaccinated 5,062,432, and the NID Dec-26 recorded
  zero-dose figure of 43,176 across 37 districts in 7 divisions. The live portal coverage read taken the same
  evening is a different column set at a different grain; re-cutting the day-3 tables from it would change the
  denominator under a table the page labels day 3. A fresh district-UC export from the owner is what advances it.
* **Recorded zero dose on the closed round did not move either.** The live ZD tracker was re-read at 21:52 for
  SNID Nov-26 and the three rendered fields are unchanged - reported 26,478, and 22,651 Nov line-list rows +
  1,427 persistent = 24,078 digitized - so no card on the page altered. Only the NEIR vaccinated split moved,
  from 11,150 (10,858 newly + 292 persistent) to 11,235 (10,940 + 295) with 9,299 standing not vaccinated and
  3,544 refusals, and that lives in the source note. The NID DEC 26 tracker view is a separate in-round
  instrument (15-Dec: 16,612 Form-2B reported, 9,435 digitized including 494 persistent, 710 vaccinated, 781
  refusals) and is never blended with the 43,176 above. No child row was opened: the tracker's line list is PII.
* **Special approved transit points: 20:30 read.** `_xfer_transit_1215d.xlsx` (207,287 B) exported from the
  owner's shared sheet through the anonymous route - no cookies, no owner session, the sheet is never written -
  then `extract_ctran.py` -> `out/ctran_1215d.json` -> `patch_ctran_2030.py`, which re-derives the day tally with
  the page's own rule and aborts on drift. 19 register lines / 618 approved teams / 1,236 members; 534 spot rows,
  430 of which have filed at least one day, carrying 620 teams and 84,797 children: Day-1 430 spots / 34,641,
  Day-2 426 / 26,276, Day-3 403 / 23,334, Day-4 30 / 546 (DIKHAN, DIRLOWER, HARIPUR, LAKKIMRWT). The Day-N
  columns are positional (index 0 = Day-1), interior nulls are kept and trailing ones trimmed, so a new filing day
  needs no UI change. A `0` is a filed zero (8 such cells) and a blank is unfiled - never summed together. On 3
  rows the sheet's own *Total Coverage During the SIA* cell is blank while its day columns carry 934 children
  between them; on no row does that cell contradict the day columns, and the day columns rule. 26 rows carry a
  number in the District column (a stray paste) and are resolved from the UC code against `out/ucreg.json`, with
  an unlisted code aborting rather than a guess. Transit children stay out of the district coverage totals - this
  is a separately approved channel, not extra coverage. `refresh.py run` skips the source because the route needs
  the sheet open.

**Three published-provenance defects came out of the pass.** Each was fixed by a guarded one-shot that re-parses
the const, refuses to write if anything beyond the intended text moved, and proves the arithmetic it publishes:

* `TRIG` claimed a 21:05 read. Its own roll-up file was written at 20:48:24, so 21:05 cannot be the capture minute;
  `_patch_trig_note_1215e.py` re-stamped the note to 20:48 and the superseded `cache/trig_2026-12-15_2105.json`
  was deleted only after proving its three tables equal field for field to the 20:48 cache. A cache filename now
  carries the minute the read was captured to disk, not the minute the patch ran.
* `ZDLIVE.src` decomposed the 24,078 digitized total as 19,107 + 1,427. That pair is the QR-scanned subtotal
  (20,534), not the digitized total, so the note states both sums; `_patch_zdlive_1215e.py` asserts
  `ll + pers == 24078`, `rep - ll - pers == 2400`, `cov + perscov == 11235` and `19107 + 1427 == 20534` on the new
  figures, and proves `rep` / `ll` / `pers` unchanged before writing, because those three are all the page renders.
* `NOCD` and `CQ.meta` described the monitoring tables as "team monitoring 3,286 forms", "fixed sites 4,410" and
  "transit sites 2,461". The portal's headings are *# Teams Monitored*, *# Fixed Sites Monitored* and
  *# Sites Visited*, so those counts are teams, sites and visits - not forms. `_patch_nm_word_1215e.py` rewrote
  all three phrases in both hosts (each must occur exactly twice) and proved nothing else in either payload moved;
  `_patch_icm_1215e.py` now emits the corrected wording, so a re-run cannot reintroduce the old labels.

**Registered, plus one printer bug.** `sources.json` had no entry at all for `CTRAN`, `REFC`, `ICMDD` or `ZDLIVE`,
and the `CQ` / `TRIG` notes still narrated SNID Nov-26. `_add_sources_1215e.py` adds the four and retargets the
two (106,855 B, 20 alphabetical `manual` keys) and refuses to write unless the `indent=1 / ensure_ascii=False`
round-trip reproduces the file byte for byte and no pre-existing `roots` path style changed. The four new entries
carry `const` as a single-element list like their siblings, because a bare string broke the status printer:
`refresh.py` joined it per character, so `ZDLIVE` listed as `Z,D,L,I,V,E` - the same reason the pre-existing `SBC`
and `MS` rows had always printed wrong. Line 147 now normalises `str` to `[str]` the way the foreign-line guard at
451-463 already did.

"""

OLD_ZDLIVE_TAIL = (
    "Route: `python _refresh/patch_zdnov01.py` (asserts the two exports reproduce 22,644 + 1,427 "
    "and 10,082 + 253 before writing). |")
NEW_ZDLIVE_TAIL = (
    "Route: `python _refresh/patch_zdnov01.py` (asserts the two exports reproduce 22,644 + 1,427 "
    "and 10,082 + 253 before writing). **Superseded (15-Dec-2026 21:52 tracker re-read):** `ZDLIVE` is now "
    "restamped from the live SNID Nov-26 funnel cards, not from a linelist export - reported 26,478, "
    "22,651 Nov line-list rows + 1,427 persistent = 24,078 digitized, 11,235 NEIR vaccinated (10,940 newly "
    "+ 295 persistent), 2,400 reported children not digitized; the entered count moved 22,644 -> 22,651 "
    "between the two reads, so the 08-Dec figure is the export vintage and the page shows the tracker's. "
    "Route for a later swap: `_refresh/_patch_zdlive_1215e.py` (see the evening re-read section). |")

raw = io.open(P, encoding="utf-8", newline="").read()
if "\r" in raw:
    raise SystemExit("ERR SOURCES.md is not LF-only")
assert raw.count(OLD_ZDLIVE_TAIL) == 1, "zdlive row tail anchor count != 1"
for head in ("## Refusal clusters and still-refusal PMCs", "## NID Dec-26 evening re-read"):
    assert head not in raw, head + " already present"
assert raw.endswith("\n")

before = len(raw)
text = raw.replace(OLD_ZDLIVE_TAIL, NEW_ZDLIVE_TAIL) + REFC + EVENING
assert text.count(NEW_ZDLIVE_TAIL) == 1
assert text.startswith(raw[:2000])
bak = os.path.join(HERE, "_bak_sources_before_evening_" + time.strftime("%Y%m%d_%H%M%S") + ".md")
io.open(bak, "w", encoding="utf-8", newline="").write(raw)
io.open(P, "w", encoding="utf-8", newline="").write(text)
chk = io.open(P, encoding="utf-8", newline="").read()
assert chk == text, "written SOURCES.md != patched text"
assert "\r" not in chk
lines = chk.split("\n")
print("SOURCES.md: %d -> %d bytes, %d lines (was %d)" % (
    before, len(chk.encode("utf-8")), len(lines), len(raw.split("\n"))))
for i, l in enumerate(lines, 1):
    if l.startswith("## "):
        print("  heading %4d %s" % (i, l[:90]))
print("backup", os.path.basename(bak))
