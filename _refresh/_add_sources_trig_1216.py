# -*- coding: utf-8 -*-
"""Document the 16-Dec CTRAN read and the 16-Dec trigger read + labelling fix.

Two files, four kinds of edit, every one anchored on a string that must occur exactly once:

SOURCES.md
  A. supersession clause on the 15-Dec 20:30 `CTRAN` bullet (a 16-Dec export went through);
  B. correction of the `CTRAN 46,661` figure quoted for the 15-Dec 22:17 sync guard - measured, not recalled;
  C. rewrite of the `### Special approved transit points: nothing to read, so nothing moved` subsection, which
     the completed read overtakes;
  D. a new section for the 16-Dec 05:13 `TRIG` read and the pendency-labelling patch, including the syntax
     break the patch caused and how it was repaired before any sync.

sources.json
  `ctran.note` / `ctran.howto` re-vintaged to the 16-Dec read, `trig.note` rewritten for the new figures and
  the new `TRIGFB` register, `trig.howto`'s two illustrative 15-Dec parentheticals refreshed plus a rule for
  keeping `TRIGFB` honest on the next read.

Figures are read out of `out/ctran_1216.json`, `out/trig_1216.json`, the embedded consts and the patch reports,
never from memory. `sources.json` is only written if an `indent=1 / ensure_ascii=False` round-trip reproduces the
file byte for byte first, so the formatter style is proven before any edit is applied.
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

# ---------------------------------------------------------------- SOURCES.md

A_OLD = "the route needs\n  the sheet open."
A_NEW = (
    "the route needs\n"
    "  the sheet open. **Superseded (16-Dec-2026, 04:56 export / 05:01 install):** the owner opened the *10 days SIA\n"
    "  Transit* sheet, a fresh anonymous `export?format=xlsx` went through, and `patch_ctran_1216.py` swapped the payload -\n"
    "  Day-4 is now 60 spots / 1,163 children over 7 districts and filed children stand at 85,414, so every figure in this\n"
    "  bullet is replaced by the 16-Dec transit section below.")

B_OLD = "CTRAN 46,661"
B_NEW = ("CTRAN 46,127 object / 46,128 emitted block - the `46,661` first written on this line was wrong and counted a\n"
         "wider brace span than the payload; re-measured 16-Dec against `git show HEAD:index.html` and `_ctrmeasure_1216.py`")

C_OLD_HEAD = "### Special approved transit points: nothing to read, so nothing moved"
C_OLD_TAIL = "`extract_ctran.py` -> a `patch_ctran_2030.py`-style guarded swap."

C_NEW = """### Special approved transit points: the blocked route cleared on 16-Dec

The subsection written at 00:34 concluded *nothing to read, so nothing moved*, because `list_pages` showed no
transit tab and no document id for one existed anywhere in `_refresh`. That was true when it was written and the
route it named was the right one; only its outcome is overtaken. At 04:56 the owner opened the *10 days SIA
Transit* sheet, so the anonymous `export?format=xlsx` route ran again - no cookies, no owner session, the sheet is
never written - and produced `_xfer_transit_1216.xlsx` (203,476 B). `extract_ctran.py` wrote
`out/ctran_1216.json`; `patch_ctran_1216.py` installed it.

**What moved, asserted against the previous read rather than eyeballed.** The approved-teams register is
byte-identical - 19 lines / 618 teams / 1,236 members - so this refresh moves filings, not approvals. The spot tab
still carries 534 rows in the same identities and the same sheet order (compared positionally, because the tab holds
one repeated unfilled identity: BANNU / BHARAT / 36106001 / *CFC Center* twice), and exactly 30 rows differ, each
only by gaining a Day-4 cell. Days 1-3 therefore stand untouched and the maximum filed day stays 4, so no consumer
needs a new day ceiling.

| day | 15-Dec 20:30 | 16-Dec 04:56 |
| --- | --- | --- |
| Day-1 | 430 spots / 34,641 | 430 / 34,641 |
| Day-2 | 426 / 26,276 | 426 / 26,276 |
| Day-3 | 403 / 23,334 | 403 / 23,334 |
| Day-4 | 30 / 546 (4 districts) | **60 / 1,163 (7 districts)** |
| filed children | 84,797 | **85,414** |

Day-4 districts went from DIKHAN, DIRLOWER, HARIPUR, LAKKIMRWT to those four plus ABOTABAD, KHYBER and MALAKAND -
and the patch asserts the new filers are exactly those three, so a fourth district filing appears as drift rather
than passing silently. Filed children rose 617, which the patch asserts equals the Day-4 delta exactly. Filed spots
stay 430 (499 filed teams of the 620 carried on spot rows). Day-4 filed-zero cells went 1 -> 4, register-wide 11:
a `0` is a filed zero and a blank is unfiled, and the extractor's own day tally is re-derived with that rule and
compared against the sheet's day columns before anything is written.

**Nothing about the source defects changed shape.** `district_fixed` 26, `districts` 19, `zero_team_rows` 0,
`total_gap_rows` 0 / `total_gap` 0 - on no row does the sheet's own *Total Coverage During the SIA* cell contradict
its day columns - and the same 3 blank-total rows, now carrying 987 children between them rather than the 934 the
20:30 read showed, because their day columns grew. Transit children stay out of the district coverage totals.

**Guard mechanics worth repeating.** `REPLACED ctran block 46128 -> 46209 chars`; the payload object measured the way
`_verify_sync_1215.py` measures it is 46,127 -> 46,208, i.e. the block is one brace-span character longer than the
object, which is why the two numbers must not be conflated (see the correction to the sync-guard line above). The
patch refuses to run unless the embedded copy is still the 15-Dec read (`const CTRAN={read:'2026-12-15',`), refuses
if any 16-Dec day-4 signature (`[89,88,71,38]`, `[631,520,371,58]`, `[295,241,205,134]`) is already present, and
requires those three spots to be frozen at day 3 in the file it is replacing. It then greps every transit line for a
hardcoded day count or filed-spot figure (`30 spots`, `546 children`, `on day 1`) and aborts if one survives, because
every transit string on the page is derived at runtime (`cdTranCnt`, `cdTranSrc`, `cdTranDayCounts`) - so no UI copy
changed for this refresh.

`_patch_trig_1216.py` and the trigger work that followed ran against the same file afterwards; the master now stands
at 28,939,531 B (see the trigger section below) and `index.html` is the only variant carrying these two reads."""

D_NEW = """

## The 16-Dec trigger read, and why 55 answered MPQA triggers still read as open (16-Dec-2026, 05:13-05:45)

The owner's ask was specific: *"chief update triggers section which i have opened for you in built-in browser and
check for MPQA triggers which are all answered by concerned districts but in our dashboard we still have 55
triggers"*. Two things had to be settled: whether the portal had moved, and why an MPQA trigger with every district
answered still presented as an open problem.

### The payload already said MPQA was closed

The read went through on the portal's Control Room Trigger Feedback page (`https://www.eoc.gov.pk/trigger/feedback/`,
page 8 of the owner's browser) at 05:13 PKT: campaign NID DEC 26, province KP, UC-wise view (dataview 3), rolled up to
districts from 511 UC rows, and cached as `cache/trig_2026-12-16_0513.json` - the filename minute is the capture minute,
per the defect fixed on 15-Dec, not the minute the patch ran. `_patch_trig_1216.py` swapped `const TRIG`:

| table | 15-Dec 20:48 | 16-Dec 05:13 | district rows |
| --- | --- | --- | --- |
| MPQA | 48 / 7 / 55 / **55** | 48 / 7 / 55 / **55** | 17 |
| ICM | 319 / 105 / 378 / 293 | **321 / 109 / 380 / 324** | 34 |
| Admin coverage | 122 / 44 / 166 / 0 | **120 / 45 / 165 / 0** | 25 -> **26** |

`[flagA, flagB, distinct UCs, feedback]`. So MPQA feedback equalled flagged UCs (55 of 55) on the previous read too:
the *data* was right, and `alertRows()` already returned `[]`, the reminder generator already produced "nothing
pending" and the intensity card already counted 55. The `TRIG` object grew 3,445 -> 3,485 chars, district rows 76 ->
77, and that single extra row is the admin table gaining SHANGLA (`SHANGLA[2] == 1`) and nothing else - asserted, not
absorbed, because a district appearing or vanishing is a register change, not a feedback change. `day` stays 1,
`scopeNote` now names Days 2, 3, 4 and 5 as returning no UC rows, and no `u` field is published. Asserted before the
write: `src`/`asof`/`note` equal between cache and snapshot, the three table ids in order, each district column sum
equal to its own `tot`, and `feedback <= distinct <= a + b` with `max(a, b) <= distinct`.

### What made it look like 55 open triggers

Six surfaces, all labelling, none numeric. The root cause was arithmetic the page applied to a table the portal has no
feedback field for: pendency is `T[2] - T[3]`, and for administrative coverage `T[3]` is 0 because the trigger has no
feedback column, so 165 flagged UCs rendered as 165 *pending*. MPQA's own pill read `Current` rather than answered, so
a fully closed trigger wore the same badge as a live one.

`const TRIGFB={mpqa:1,icm:1};` is now the register of which trigger tables carry any portal feedback field, and
`pendTrig` / the home chips derive `hasFb=!!TRIGFB[t.id]` once and branch everything on it:

* **chips** - `tbPill done` "Answered" (MPQA), plain `tbPill` "Open" (ICM, 56 pending), `tbPill na` "Not tracked"
  (admin), with a steady dot instead of the pulse on the closed one and grey on the untracked one;
* **bars** - "55 of 55 flagged UCs have feedback" (100 %), "324 of 380 flagged UCs have feedback" (85 %), and for
  admin a `tbBar flat` hatch titled "The portal keeps no feedback field for this trigger" instead of an empty 0 % bar;
* **feet** - "55 of 55 feedbacked - nothing pending", "324 feedbacked - 56 pending", "flagged UCs only - no portal
  feedback field";
* **the district popover** - MPQA title "MPQA trigger - feedback by district", sub ending "<b>all feedback filed</b>",
  cap ending "... nothing is pending on this trigger"; ICM unchanged at "pendency by district"; admin retitled
  "Administrative coverage trigger - flagged UCs by district" and now prints **4 columns instead of 6** - no Feedback
  and no Pending column - and its CSV header is the same 4 columns with a 4-column KP total row;
* **the NEAP sub-line** - "... 6 MPQA reports not filed - all MPQA trigger feedbacks filed - NEAP of SNID Nov-26 read
  01-Nov-2026", so the two different MPQA counts stay distinguishable;
* **the PTF ask and the home caption** - "MPQA: 55 UCs sit below the 90% microplan benchmark (48 need improvement, 7
  serious) in 17 districts. Trigger feedback is filed for all 55, so nothing is pending on this trigger." and "Click a
  trigger for the district table - all three NID Dec-26 triggers are live: MPQA feedback is fully filed, ICM feedback
  is still arriving, and the admin coverage trigger has no portal feedback field - portal read 16-Dec-2026 - portal Day
  1 selection".

### The patch, the syntax break it caused, and the repair

`_refresh/_patch_trigui_1216.py` is 18 edits (two CSS, one const insert, eight `pendTrig`/chips, one NEAP sub, one
PTF ask, one home caption, plus the flags), each anchored on a string that must occur exactly once, with an entry
guard `assert 'const TRIGFB' not in text` and `text.count(name) == 0` for both `TRIGFB` and `hasFb` so it can only
ever run against the un-patched state, a timestamped backup, post-write re-read equality and CRLF purity asserted on
the whole file. It prints "No publishing performed."

**It broke the file first.** The `pend-csv-rows` edit's replacement dropped one closing bracket from the tail of the
`csv:` array, which left script block 1 (25,059,453 chars) as `SyntaxError: Unexpected token '}'` - the whole app
would have shipped dead. Caught before any sync by `node --check`, located with `_refresh/_scanjs.py` (a string-aware
bracket stack) and a node-checked matrix of candidate tails, then repaired the only safe way: restore the master from
`_bak_index.html_before_trigui_20261216_053621.html` - proven by sha256 against the pre-patch file, by CRLF count, and
by the absence of `TRIGFB` / `hasFb` - and re-apply with the correct tail
`:[])])]};`. `python _refresh/_jscheck_1216.py` now prints `block 1 ok (25059453 chars)` through `block 10` and
`NODE CHECK OK`. This is the standing reason the check is per block: a whole-file check hides a collision, and no
browser verification is worth anything on a file that cannot parse.

### Verified in the local build, and what is not claimed

Driven on the local `index.html` in the in-app browser by calling the render functions directly (`pendTrig` for all
three tables, `pendOpen('trig')`, `pendNEAP()`, `ptfAsks(X)`, `remOpen()`): every string above was read back from the
live DOM, the MPQA and ICM CSVs came out at 6 columns and the admin CSV at 4 - proving both branches of the new code,
not just the rendered one - and `remOpen()` shows sub "Clear - no MPQA feedback pending - portal read 16-Dec-2026",
subject "No reminder generated today", body "Nothing is pending against the MPQA trigger today, so no reminder is
generated...", all three send buttons disabled, stamp "nothing pending - no reminder today". No console messages.

**Not claimed:** no visual review. `take_screenshot` returns `NATIVE_BROWSER_VIEWPORT_UNAVAILABLE (visible=false)`
while the browser surface is hidden, so this is structural DOM verification only.

**Not done:** nothing was published. `push_master.py` has not run since the owner's earlier round, so
`preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html` still carry the 15-Dec 20:48 `TRIG` and
the 15-Dec 20:30 `CTRAN`, and `_verify_sync_1215.py` will (correctly) fail on those two consts until the sync runs. The
master is 28,937,987 -> 28,939,531 B (+1,544 chars, 30,765 -> 30,771 newline-terminated lines) over the state the
trigger round started from and its stamp is still `Updated 16-Dec-2026 00:41`. Publishing this round needs the owner's
typed words.
"""

raw = io.open(MD, encoding="utf-8", newline="").read()
if "\r" in raw:
    raise SystemExit("ERR SOURCES.md is not LF-only")
for a in (A_OLD, B_OLD, C_OLD_HEAD, C_OLD_TAIL):
    assert raw.count(a) == 1, "anchor count != 1: %r" % a[:46]
assert "The 16-Dec trigger read, and why 55 answered MPQA" not in raw
assert raw.endswith("\n")
i, j = raw.index(C_OLD_HEAD), raw.index(C_OLD_TAIL) + len(C_OLD_TAIL)
assert raw.count(C_OLD_HEAD) == 1 and j > i

text = raw[:i] + C_NEW + raw[j:] + D_NEW
text = text.replace(A_OLD, A_NEW, 1).replace(B_OLD, B_NEW, 1)
for need in ("85,414", "60 / 1,163", "46,127", "TRIGFB={mpqa:1,icm:1}", "3,485",
             "nothing pending - no reminder today", "28,939,531", "987 children between them"):
    assert need in text, "missing from the new text: %r" % need
assert text.count("nothing to read, so nothing moved") == 1
assert text.count(A_NEW) == 1 and text.count(B_NEW) == 1 and text.count(C_NEW) == 1
assert text.startswith(raw[:2000])

bak_md = os.path.join(HERE, "_bak_sources_before_trig_%s.md" % STAMP)
if "--apply" not in sys.argv:
    print("DRY SOURCES.md %d -> %d bytes, %d -> %d lines"
          % (len(raw.encode("utf-8")), len(text.encode("utf-8")),
             len(raw.split("\n")), len(text.split("\n"))))
else:
    shutil.copyfile(MD, bak_md)
    io.open(MD, "w", encoding="utf-8", newline="").write(text)
    chk = io.open(MD, encoding="utf-8", newline="").read()
    assert chk == text and "\r" not in chk
    print("SOURCES.md %d -> %d bytes, %d -> %d lines, backup %s"
          % (len(raw.encode("utf-8")), len(chk.encode("utf-8")),
             len(raw.split("\n")), len(chk.split("\n")), os.path.basename(bak_md)))

# -------------------------------------------------------------- sources.json

before = io.open(SJ, encoding="utf-8", newline="").read()
if "\r" in before:
    raise SystemExit("ERR sources.json is not LF-only")
data = json.loads(before)
assert json.dumps(data, indent=1, ensure_ascii=False) == before, "formatter style would not round-trip"
roots_before = {k: v.get("roots") for k, v in data["manual"].items()}
keys_before = sorted(data["manual"])

CT = ("16-Dec-2026 04:56 read, installed by patch_ctran_1216.py in place of the 15-Dec 20:30 read: 19 register lines "
      "carrying 618 approved teams (1,236 members) - byte-identical to the previous read, so this refresh moved "
      "filings, not approvals; 534 spot rows in unchanged identities and sheet order, of which 430 have filed at "
      "least one day, carrying 620 teams (499 on filed rows) and 85,414 children filed. Day-1 430 spots / 34,641, "
      "Day-2 426 / 26,276, Day-3 403 / 23,334, Day-4 60 / 1,163 over 7 districts (ABOTABAD, DIKHAN, DIRLOWER, "
      "HARIPUR, KHYBER, LAKKIMRWT, MALAKAND - ABOTABAD, KHYBER and MALAKAND filed their first Day-4 rows on this "
      "read). Exactly 30 rows moved between the reads and each only gained a Day-4 cell, so days 1-3 stand untouched, "
      "and the +617 filed children equal the Day-4 delta exactly. Coverage on Day-N columns are positional: the array "
      "at index 6 is day-indexed (index 0 = Day-1) with interior nulls kept and trailing nulls trimmed, and every "
      "consumer derives its own day ceiling, so a new filing day needs no UI change. A 0 is a filed zero (11 such "
      "cells, 4 of them on Day-4, was 8 and 1) and a blank is unfiled - the two are never summed together. Three "
      "source defects are handled deliberately rather than quietly: 26 rows carry a number in the District column (a "
      "stray paste; the district is resolved from the UC code against out/ucreg.json and an unlisted code aborts "
      "instead of guessing), district spellings drift (charsadda, Lakki Marwat, Nowshera on a Miranshah spot) and are "
      "mapped onto the dashboard's own district keys, and on 3 rows the sheet's own Total Coverage During the SIA cell "
      "is blank while its day columns carry 987 children between them (934 on the 15-Dec read) - on no row does that "
      "cell contradict the day columns (total_gap 0), so the day columns are the register and the blank totals are "
      "reported, not filled. 'Copy of District wise details' is the sheet's stale duplicate and is never read. "
      "Transit children stay out of the district coverage totals - the section is a separately approved channel, not "
      "extra coverage.")
TR = ("16-Dec-2026 05:13 read on NID DEC 26 portal Day 1, rolled up to districts from 511 UC rows into 77 district "
      "rows (17 MPQA / 34 ICM / 26 admin): MPQA 48 need improvement / 7 serious = 55 UCs, all 55 with trigger "
      "feedback and 5 ready for revalidate, so nothing is pending; ICM 321 poorly covered + 109 missed = 380 distinct "
      "UCs (50 met both flags) of which 324 have feedback, 56 pending; administrative coverage 120 below 70% + 45 "
      "above 115% = 165 UCs, and the portal keeps no feedback column for that trigger at all, so no pendency exists "
      "for it. const TRIGFB={mpqa:1,icm:1} is the register of which tables carry a feedback field, and the pendency "
      "pill, bar, foot, popover title, table columns and CSV header all branch on it, because printing T[2]-T[3] for "
      "the admin table rendered 165 flagged UCs as 165 pending. The page was opened on campaign_day 1 and that is the "
      "published cut; the day selector was driven through Days 2, 3, 4 and 5 and each returned no UC rows, so no "
      "later-day table exists - stated as an empty query, never as zero triggers.")

m = data["manual"]
assert m["ctran"]["note"].startswith("15-Dec-2026 20:30 read:"), m["ctran"]["note"][:40]
assert m["trig"]["note"].startswith("15-Dec-2026 20:48 read on NID DEC 26"), m["trig"]["note"][:48]
assert m["ctran"]["note"].count("934 children between them") == 1
assert m["trig"]["howto"].count("15-Dec: 46 met both, so 378 distinct UCs from 319 + 105") == 1
assert m["trig"]["howto"].count("15-Dec: 163 missed, 544 poorly covered") == 1
assert "TRIGFB" not in m["trig"]["howto"] and "patch_ctran_1216" not in m["ctran"]["howto"]
m["ctran"]["note"] = CT
m["trig"]["note"] = TR
m["ctran"]["howto"] = m["ctran"]["howto"].replace(
    "patch_ctran_2030.py for a later swap:",
    "patch_ctran_2030.py for the 15-Dec swap and patch_ctran_1216.py for the 16-Dec one: each asserts the exact "
    "payload it is replacing,")
m["trig"]["howto"] = (m["trig"]["howto"]
    .replace("15-Dec: 46 met both, so 378 distinct UCs from 319 + 105",
             "16-Dec: 50 met both, so 380 distinct UCs from 321 + 109")
    .replace("15-Dec: 163 missed, 544 poorly covered", "16-Dec: 168 missed, 554 poorly covered")
    + " A refresh must also keep const TRIGFB honest: add a table id to it only when the portal actually shows a "
      "feedback column for that trigger, because the pill, bar, foot, popover title, column set and CSV header all "
      "derive their pendency wording from it.")

out = json.dumps(data, indent=1, ensure_ascii=False)
assert "\r" not in out and json.loads(out) == data
assert sorted(json.loads(out)["manual"]) == keys_before, "manual keys changed"
assert {k: v.get("roots") for k, v in json.loads(out)["manual"].items()} == roots_before, "roots path style moved"
for k, v in json.loads(out)["manual"].items():
    if k not in ("ctran", "trig"):
        assert v == json.loads(before)["manual"][k], "unrelated entry %s changed" % k

bak_sj = os.path.join(HERE, "_bak_sources_before_trig_%s.json" % STAMP)
if "--apply" not in sys.argv:
    print("DRY sources.json %d -> %d chars, %d manual keys, %d entries touched"
          % (len(before), len(out), len(keys_before), 2))
else:
    shutil.copyfile(SJ, bak_sj)
    io.open(SJ, "w", encoding="utf-8", newline="").write(out)
    back = json.loads(io.open(SJ, encoding="utf-8", newline="").read())
    assert back == data and json.dumps(back, indent=1, ensure_ascii=False) == out
    print("sources.json %d -> %d chars, %d manual keys, backup %s"
          % (len(before), len(out), len(keys_before), os.path.basename(bak_sj)))
print("No publishing performed.")
