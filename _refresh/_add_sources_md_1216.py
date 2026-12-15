# -*- coding: utf-8 -*-
"""Append the 15-Dec-2026 late-round sections to _refresh/SOURCES.md.

Three edits: one supersession clause on the evening re-read's "coverage did not move" bullet (a
district-UC export did arrive 35 minutes after that bullet was written), one on the `val` MANUAL
row (the 07-Dec export is no longer the current source), and the new prose section for the day-4
coverage read, the form-200 validation refresh, the monitoring corroboration and the transit sheet
that could not be read. Every edit is anchored on a string that must occur exactly once, the
LF-only style is asserted before and after, and the file is written whole from the read copy.

Figures are quoted from the payloads and the patch reports, never from memory: the day-4 numbers
come from CDLIVE / NDCOV / NDZD and their pre-patch backup, the validation numbers from
_val_dec15.json and the patched VAL / VCH / VUC / VCAMP, the corroboration from a re-run of
_mon_count_1215g.py.
"""
import io
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
P = os.path.join(HERE, "SOURCES.md")

SUPERSEDE_OLD = "A fresh district-UC export from the owner is what advances it."
SUPERSEDE_NEW = (
    "A fresh district-UC export from the owner is what advances it - and one arrived at 23:04, so "
    "**this bullet is superseded by the day-4 section below** on every coverage figure it quotes.")

VAL_ROW_OLD = "so nothing was lost and the Sept figures did not move. |"
VAL_ROW_NEW = (
    "so nothing was lost and the Sept figures did not move. **Superseded (15-Dec-2026 23:08-23:09 "
    "form-200 exports):** the SNID Nov-26 block is restated from the post-round return - 1,814 children "
    "on 249 forms in 187 UCs and 16 districts, 1,801 confirmed (99.3%), entries 20-Nov to 15-Dec - "
    "*replacing* the 781-child 07-Dec block rather than merging into it, because the new read is a "
    "superset of it (proved by record-id set inclusion, so a merge would double count). 47 late SNID "
    "Sep-26 entries take that round to 3,350 on 530 forms (to 13-Dec) and 9 more land on KP Special "
    "Aug-Sep-3. Register now 1,945 rows / 3,224 forms / 22,798 children / 801 UCs / 37 districts, 97.3% "
    "confirmed; `VCH` 4,618 -> 4,828 public rows. Route: `python _refresh/_val_dec15.py` then `python "
    "_refresh/_patch_val_1215i.py --apply`. The 446 in-round Nov-26 self-validations and the 49 rows "
    "naming the live Dec-26 rounds are held out, and the duplicate test on the new rows is record-ID "
    "repetition only - see the day-4 / validation section below. |")

SEC = """## NID Dec-26 day 4 and the late form-200 validation read (15-Dec-2026, 23:04-23:09)

Thirty-five minutes after the evening re-read section was written, three control-room and form-200
exports landed in `C:\\Users\\HD\\Downloads` (stamped 23:04-23:07) and three form-200 validation zips
(23:08-23:09). They moved two payload families on one page: the running round's coverage from day 3 to
day 4, and the zero-dose validation register. `_patch_1215h.py` (coverage) and `_patch_val_1215i.py`
(validation) each ran dry, then `--show` to print every prose line they would mutate, then `--apply`.

### Coverage day 3 -> day 4 (five consts, one read)

`Export_tbl_controlroom (9).csv`, the IDIMS NID December 2026 district-UC daily control-room export read
2026-12-15 23:04 PKT (as-of 15-Dec). Five consts move together because they share that one table, so no
day-4 figure can be quoted at two vintages on the same page:

* **`CDLIVE`**: 25 -> 28 keys (`v4`, `hp4`, `hv4`), `day` 3 -> 4. The district target cells are asserted
  unchanged row for row, only the day-4 columns are added. Exactly 2 districts file a day-4 row (Peshawar,
  Khyber - the two extended-age districts), so `NDCOV.sub` says so in those words rather than letting 35
  carried-forward districts read as day-4 zeros. Household children vaccinated (`vh`) 5,062,432 ->
  **5,285,303** against the 6,320,355 planning target (**83.62 %**), houses planned 4,706,783 -> 4,896,681
  and visited 4,698,519 -> 4,885,353, all-children vaccinated (`vo`) 5,874,011 -> 6,130,122. The day split
  is asserted to add back: `vo = v1+v2+v3+v4` per district (2,128,821 / 1,905,104 / 1,902,904 / 193,293
  province-wide), `hv <= vo`, and the two missed pairs re-add (`rm = na+ref` = 811,903 + 44,602 = 856,505;
  `sm = sna+srf` = 427,407 + 30,767 = 458,174). Nothing negative.
* **`NDCOV`**: re-cut from the same read at the same grain, `day` 4, `sub` replaced. The 37 rows' UC counts
  are asserted to sum to 1,402 = `tot[9]` = `ucs`, and the district column sums are asserted against
  `CDLIVE`'s own total row before anything is written.
* **`NDZD`**: re-vintaged with `CDLIVE` rather than left on the 08:00 read. 1,312 -> **1,316 UC rows** and
  43,176 -> **46,045** recorded zero dose, which equals `CDLIVE.zd` exactly - the reason the two must move
  together is that they are the same measure, so a day-4 coverage grid over a day-3 zero-dose register
  would split one figure across two reads. The administrative register holds 1,402 UCs, so **86 UCs filed
  no zero-dose row**; that is a filing gap and is never rendered as zero zero-dose children.
* **`CQ.meta`** day 3 -> 4 with its admin source sentence rewritten; **`ADV`**'s recorded-zero-dose note
  moved in the same pass. Nine day-3 guards in the Daily analysis and brief code (e.g.
  `tot.cell.dcov=(sDt&&dayN<=3)?`) became day-4 guards, or the new columns would have been computed and
  then hidden by their own filter.
* **Extended-age rows stay out of the district rows deliberately.** The export carries them; the published
  targets are the 0-5 band, so mixing the 0-10 activity in would report a coverage rate against a target
  that does not include those children. It is published as a caveat, not as numerator.

### Validation: the Nov-26 return is restated, 21,709 -> 22,798

Three zips, each a different `ActivityName` filter: `report_2026-12-15_23-08-55.zip` (111,949 B,
ActivityName *SNID November 2026* - the round's own teams), `report_2026-12-15_23-09-10.zip` (64,237 B,
*NID December 2026* - post-round) and `report_2026-12-15_23-09-18.zip` (8,603 B, *Ext. Age - NID Dec 2026*).
`_val_dec15.py` reads them **in place from the zip stream** - nothing is extracted or copied into the repo -
plus the six prior combined CSVs, and keys every row on `PerviousActivityName`, the round actually
validated, which is the rule the 07-Dec ingest was published under. 4,263 union rows, 1,089 of them records
no earlier export carried.

* **Replace, don't merge.** The published 781-child Nov block is a subset of the new read - proved on the
  record-id sets, which are disjoint between files and nested across reads - so `VAL`'s Nov rows are dropped
  and rebuilt, while Sept-26 and KP Special Aug-Sep-3 only receive the fresh delta. `merge()` sums
  `SUM_KEYS` into existing `(c,cp)` rows, so merging the Nov block would have counted 781 children twice.
  The extended-age track (247 post-round rows) is independent work and **is** counted.
* **Two sets are held out and said so.** The 446 in-round SNID Nov-26 self-validations (filed 15-Oct-2026 to
  10-Dec-2026 by that round's own teams, 399 confirmed: 60 UCs, 84 forms, 15 districts) are excluded - a round
  checking its own return is not an independent validation - and so are the 49 rows naming the still-live
  NID Dec-26 (43) / Ext. Age Dec-26 (6) rounds, which wait until that round closes. Both are disclosed in the
  section hint. A `'SNID Nov 2026 (in-round)'` entry was **not** added to `VCAMP`: a provenance split is not a
  campaign and would have appeared in every picker and deck.
* **The register after the swap**: `VAL` 1,849 -> 1,945 UC rows, 21,709 -> **22,798 children**, 3,077 -> 3,224
  forms, 797 -> 801 UCs, 37 districts, 97.2 % -> **97.3 %** confirmed vaccinated; `VCH` 4,618 -> **4,828**
  flagged rows (AG 2,629 / NR 1,778 / NE 594 / DU 372 / NV 430 / NX 183); `VUC` 801 rows; `VCAMP` Nov-26
  781/96 -> 1,814/187 with `to` 15-Dec-2026, Sept-26 3,303 -> 3,350 with `to` 13-Dec-2026, Aug-Sep-3 14 -> 23.
  Every `VCAMP.n` is asserted equal to the sum of its own `VAL` rows and `sum(n) == 22,798`.
* **The duplicate test narrowed, and the page says so.** This read carries no name columns, so `Possible
  duplicate` on the new rows is record-ID repetition only - narrower than the name-level screen the 07-Dec read
  used. Rather than invent a name-free proxy (a hash of the name columns would have stored derived PII), the
  rule text now states the limit and the register's duplicate total **fell 376 -> 372** when the Nov block was
  restated. No name, card number, address, CNIC or contact column was read; `epi_card_number` is reduced to a
  present/absent flag.
* **Prose is static, so it moved by hand.** The section header line and the `s3h` counter do not recompute from
  `VAL`, so 16 `validation return of 07-Dec-2026` anchors, 2 register totals, 2 entry spans
  (`20-Jan-2026 to 07-Dec-2026` -> `... 15-Dec-2026`), the `sources` row, the duplicate rule and the freshness
  note were each rewritten with exactly-once anchors, and the 99.0 % Nov figure was recomputed from the payload
  (1,801/1,814 = 99.3 %). The guard is on what must *survive*: exactly 7 unrelated `07-Dec-2026` strings remain
  (six WPV line-list / cVDPV reads and the covered-vs-recorded close-out note), and the patch asserts that count
  so a missed anchor fails.
* **`VCAMP` dates now come from records, not from flagged rows.** The first dry run derived each round's `to`
  from `VCH`, which only carries flagged children - Sept-26 therefore looked like 11-Dec when the records ran
  to 13-Dec. `_val_dec15.py` now emits `span_all` / `span_fresh` over the record frame and the patch reads
  those, with `%d-%b-%Y` compared by parsed date, not as text (lexicographic order put 19-Nov-2026 above
  15-Dec-2026).

### Monitoring: the 23:04-23:07 line lists corroborate the 21:15 report tables - except one

The four monitoring line lists exported at 23:04-23:07 were counted against the report-table figures published
from the 21:15-21:16 read (`_mon_count_1215g.py`, structural columns only, no identity value read or printed):

| module | line list | published | districts matching |
| --- | --- | --- | --- |
| fixed sites | 4,412 live rows | 4,410 | 35 of 37 (+1 WAZIR-S Upper, +1 KOHISTANLOWER) |
| transit sites | 2,466 | 2,461 | 33 of 35 (+4 DIKHAN, +1 BAR SWAT) |
| supervisors | 5,697 | 5,685 | +12 overall |
| team visits | 85,814 live rows | 3,286 | 0 of 36 at any grain tested |

Three of the four are the same register a few filing minutes newer, which is what the small positive gaps look
like. Team monitoring is not: no distinct key reproduces a single published district figure (`uc|team` 5,827,
`uc|team|day` 19,417, `district|team` 299, `tehsil|uc|team` 5,901, `uc|day` 4,775 - each 0 of 36), and the page
never states whether the basis is daily or cumulative. So **no published monitoring figure was moved on the
strength of a line-list count** - the report tables are the register, the line lists corroborate them, and
`NOCD` keeps the 21:15-21:16 provenance it already carries. `sources.json`'s `noc` note records the corroboration.

### Special approved transit points: nothing to read, so nothing moved

The owner named an "Approved transit points" spreadsheet opened in the built-in browser. `list_pages` shows no
such tab, and no document id for it is recorded anywhere in `_refresh` - the transit data on the page comes from
the owner's *10 days SIA Transit* sheet (`approved teams` + `District wise details`) read through the anonymous
`export?format=xlsx` route. `CTRAN` therefore stands at the 20:30 read documented in the evening section (19
lines / 618 approved teams / 534 spot rows / 430 filed / 84,797 children) and the round reports it as blocked
rather than inventing a source. The route for the next refresh is unchanged: `_xfer_transit_<date>.xlsx` ->
`extract_ctran.py` -> a `patch_ctran_2030.py`-style guarded swap.

### Verification and what is still open

`_jscheck_1216.py` extracts the 10 inline `<script>` blocks and runs `node --check` on each one separately
(via the Electron binary with `ELECTRON_RUN_AS_NODE`, since the single-file app repeats top-level helper names
across blocks and a whole-file check would hide a collision), then re-parses `VAL` / `VCH` / `VUC` / `VCAMP`
through `dashpatch.get_payload` and asserts `sum(x['n'] for x in VCAMP) == 22,798`. CRLF purity is asserted on
the whole file after every write. **Known and accepted divergence, now wider than before:** `push_master.py`
carries `VCH` as one of three per-variant payloads (`['VCH', 'AFP', 'WPV']`) and re-injects the internal build's
own copy, so `Zero_Dose_Digitization_Dashboard.html` keeps its named `VCH` of 4,470 rows while the public builds
now carry 4,828. `VAL`, `VUC` and `VCAMP` are *not* per-variant, so the internal register moves to 1,945 rows /
22,798 children with the master while its flagged-child list does not, and its Nov-26 flagged rows still reflect
the 07-Dec block this read replaced. Closing that gap needs the name columns, which is not permitted, so it stays
the legacy pipeline's job (`harvest_val.py` derives the public `VCH` from the internal one - never the reverse)
and is stated here rather than silently patched.

"""

raw = io.open(P, encoding="utf-8", newline="").read()
if "\r" in raw:
    raise SystemExit("ERR SOURCES.md is not LF-only")
for a in (SUPERSEDE_OLD, VAL_ROW_OLD):
    assert raw.count(a) == 1, "anchor count != 1: %r" % a[:50]
assert "## NID Dec-26 day 4 and the late form-200 validation read" not in raw
assert raw.endswith("\n")

text = raw.replace(SUPERSEDE_OLD, SUPERSEDE_NEW, 1).replace(VAL_ROW_OLD, VAL_ROW_NEW, 1) + SEC
assert text.count(SUPERSEDE_NEW) == 1 and text.count(VAL_ROW_NEW) == 1
assert text.startswith(raw[:2000])
bak = os.path.join(HERE, "_bak_sources_before_day4_" + time.strftime("%Y%m%d_%H%M%S") + ".md")
io.open(bak, "w", encoding="utf-8", newline="").write(raw)
io.open(P, "w", encoding="utf-8", newline="").write(text)
chk = io.open(P, encoding="utf-8", newline="").read()
assert chk == text and "\r" not in chk
for x in ("5,285,303", "46,045", "1,316", "22,798", "4,828", "1,814", "376 -> 372", "85,814"):
    assert x in chk, x
lines = chk.split("\n")
print("SOURCES.md: %d -> %d bytes, %d lines (was %d)"
      % (len(raw.encode("utf-8")), len(chk.encode("utf-8")), len(lines), len(raw.split("\n"))))
for i, l in enumerate(lines, 1):
    if l.startswith("## ") or l.startswith("### "):
        print("  %4d %s" % (i, l[:92]))
print("backup", os.path.basename(bak))
