"""Append the 2-Jan-2027 round's section to _refresh/SOURCES.md.

SOURCES.md is LF-only on disk; the append must keep it LF and must only add.
"""
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'SOURCES.md')

SEC = """
## The 2-Jan-2027 round: NID Jan-27 scope at Full District grain, its own countdown calendar, and a transit re-read that moved filings only (2027-01-02)

The owner's ask was *"i have downloaded Scope for NID JANUARY-27 along with activities timeline in
c:/downloads. Kindly check and incorporate it in dashboard, also i have opened spreadsheets in
built-in browser check for any updates, make changes and publish please."* Three things came out of
it: two new payloads for the round that has not started yet, a re-read of the transit sheet that
moved filings and nothing else, and a re-read of the SBC sheet that moved nothing at all.

### NJSC: the January round is filed as a district scope, not as the province

`KP SCOPE NID JAN-27.xlsx` is not a whole-province file and not a UC file. It is a **Full District**
scope over **30 districts - 132 tehsils, 1,214 UCs, 6,121,228 children** - and the difference is the
whole ingest. `extract_njsc.py` reads the `District ` pivot and the `UC WISE` sheet and asserts they
agree per district and in the grand total (both routes sum to 6,121,228), that every UC row is KP and
Full District, that Ucodes are unique, that one division sits per district, and that every district
resolves in the SOPS register - `WAZIR-S LOWER` / `WAZIR-S UPPER` are renamed to the register's own
spelling, because the tehsil and UC filters test against the register and a portal spelling that
differs by case is a silent filter, not a cosmetic one.

Six register districts are **absent from the file** - Batagram, Buner, Lower Chitral, Upper Chitral,
Mansehra, Shangla - and they travel as `NJSC.out`, so the page names them as out of scope instead of
drawing a zero target for each. The 3-tehsil / 28-UC **Bar Swat** zone that the Dec-2026 resource plan
(`auto.nrmp`) listed beside SWAT is not in this scope either; SWAT is published from its own filing -
4 tehsils, 37 UCs, 324,204 children, Malakand. Targets here are administrative scope numbers and are
never read as EPI household targets.

**No Jan-2027 resource micro-plan has been shared**, so no team count appears anywhere: the scope
card, the launch bubble and the front-page chip carry scope, tehsils, UCs and children only. That is
the standing rule for an absent register - a dash or a named gap, never a zero - applied to a round
whose staffing has not been filed yet.

### NJTL: a second countdown const, because the January calendar is not the November one

`Timeline of activities.xlsx`, sheet `SNID Jan 2027` under the banner *"Countdown of SNIDs January
2027"*, is the EOC countdown for this round: **28 numbered activities over 2027-01-06 to
2027-02-08**, campaign (bOPV) **25-31 Jan 2027**. Windows are read from cell fills by the Nov-26 rule
(`auto.nact`): theme-7 accent4 main bars (23), FF00B0F0 correction / re-do (2), FFFF0000
post-campaign review (2), theme-5 accent2 catch-up and LQAS/PCM days (2 plus one `q` - the LQAS/PCM
day on the post-campaign evaluation row), theme-9 accent6 campaign week (1), and the white / FFFFC000
grid base plus Sundays are never a bar. The campaign week is **one merged cell V22:AB22**, so the
round's end date is read from the merged range rather than from the filled cell; the notes merged
inside the grid travel as activity text, and the plain in-grid labels (`Catch Up Day`, `MPQA`,
`LQAS/PCM`) travel the same way.

The naming divergence is on the page rather than hidden: the sheet calls the round *"SNID Jan 2027"*
while the scope workbook calls it *"NID JAN-27"*. `NJTL` carries camp `NID Jan-2027` with the sheet
name in `NJTL.sht`, so a reader can see both. `NJTL` is a separate const from `NACT` (SNID Nov-26)
and `NACD` (NID Dec-26), which stay as the published records of those rounds; the January card renders
`NJTL` only. **No NEAP join is made** because the Jan-2027 NEAP return has not been filed, so no bar
carries a status chip.

Both extractors are registered in `sources.json` (`auto.njsc`, pattern `KP SCOPE NID*.xlsx`;
`auto.njtl`, pattern `Timeline of activities*.xlsx`), so the next file for this round is auto-detected
rather than hand-matched.

### What the page gained

Two cards after `#cpreNew` on the pre-campaign page - `#cardNJSC` (`renderNJSC`, four figure slots
`#nj1..#nj4`, table `#tNJSC`, caption `#capNJSC`, hint `#njscHint`) and `#cardNJTL` (`renderNJTL`,
grid `#njtlG`, caption `#capNJTL`). Both Excel buttons call `xlWrite` directly with a `csvRaw`
fallback, because the older `csvDownload('NID_Dec-…xlsx', …)` buttons in that page emit CSV even when
their label says xlsx - the new ones do not inherit that. `renderCPre` grew an `isN` branch and
`fCPCnote`, and the `#fCPC` picker reads *"round as filed · NID Jan-2027 scope & timeline"*.

The **launch bubble and the hero chip were rewritten for the new round** rather than relabelled: the
countdown now counts to 2027-01-25, `ndMap` / `ndLegend` colour 30 of the 37 register districts and
leave the seven out-of-scope ones uncoloured with a legend that says why, and `njDtxt` / `njRange` /
`njShort` / `njMs` drive the day text and scope string from the live selection. No team count is
printed in any of them, for the reason above.

### CTRAN: the re-read moved filings, and the record was corrected before it was written

The owner-shared `10 days SIA Transit` sheet was read anonymously (`export?format=xlsx`, never
written by us) and installed through `extract_ctran.py` -> `out/ctran_0102.json` ->
`out/ctran_block_0102.js` -> `const CTRAN`.

**The register is byte-identical to the 23-Dec read** - 19 lines over 18 districts, 618 approved
teams, 1,236 members, `CTRAN.fix` unchanged - so this refresh moved filings, not approvals and not
disclosures. Filed team-children went **99,557 -> 106,411 (+6,854)** over the same 10 day columns.
Under the page's own identity key (district + UC code + spot name, which is what `cdTranCap` uses at
`index.html:30117`) there are **531 distinct identities over 560 rows**, 527 carried by both reads:
103 of them moved their filed total (+6,049), 107 changed their day arrays, and **nothing was
restated downwards** (0 identities). The four CHARSADA rows that gained their UC codes - 33103002
Tahta bazar, 33103004 RHC jamal abad, 33103008 THQ tangi/Benazir income support office, 33103010, all
four filed with no code at all on 23-Dec - carry the remaining 805 (6,049 + 805 = 6,854), and the
last of them was renamed at source from *RHC sherpao (hospital)* to *Sherpao Adda (Adda)*. Those are
the only key changes; every other row is carried exactly as the tab files them.

Per-day children: **39,559 / 29,255 / 26,512 / 3,628 / 1,781 / 1,542 / 1,158 / 1,215 / 851 / 910**,
filed on 511 / 511 / 499 / 249 / 245 / 214 / 214 / 215 / 212 / 219 of the 560 spots. The spot tab sums
**650 teams** across its 560 rows against **618** on the district lines, which `cdTranCap` states
rather than reconciles. `CTRAN.rest` is empty in this read - the 23-Dec read held a two-row DIKHAN
restatement note - and `repair_restated` is empty, so nothing is withheld this round. The KARAK lag-2
repair reproduced unchanged (rows 114-120, 7 rows re-keyed, 2 tail rows restored, 346 children off
the register, `repair_delta` 346). Audit: **49 of the 560 rows file no children at all** and all 49
carry approved teams; **25 rows filed 3,551 children but left the tab's own Total cell blank**; 300
literal zero cells in the published day columns (the read's audit logged 305 on the raw tab); 0 gap
rows; **29 identities still listed twice over 58 rows** (NOWSHERA 26, BANNU 3) carrying 3,873
twice-filed children, so `cdTranCap` keeps deriving that disclosure sentence at runtime. Children are
filings against approved spots and are never added to district coverage.

**The first draft of this record was wrong in four places and was rolled back before it was
committed.** It said *"25 rows still file no children (3,551 team-children absent from the tab)"*,
which mis-describes `audit.total_blank_rows` - those 25 rows **did** file children and left the tab's
Total cell blank; the rows that file nothing are 49. It said the two DIKHAN restatements (rows 147
Poli Technical College, 155 Bhakkar Road) "are the figures the tab now carries", which no row
supported: both rows are byte-identical across the two reads and the day arrays quoted in the old
`rest` note match no row in either. It said *"107 of the 527 … changed their day arrays (+6,049)"*,
conflating 107 array changes with the 103 total changes that actually carry the +6,049. And it quoted
"305 zero cells", which is the raw-tab audit while the published rows carry 300. Every figure above
was recomputed from `out/ctran_0102.json` against `out/_emb_CTRAN_0102.json` under the page's own
key; `_refresh/sources.json` was restored from its pristine backup and the registration re-run, so no
uncorrected claim reached a commit.

### SBC: re-read, identical, deliberately not installed

The `Leftovers` sheet was re-read at 2027-01-02T23:14:05+05:00 and compared key by key against the
embedded `const SBC` (read stamp 2026-12-23T16:35:07+05:00): same 27 campaign tabs, same 3,148
barrier records, same 12 notes, same 33 audit lines, same source URL. **The only key that differs is
`read`.** Nothing was installed and `const SBC` did not change - the same discipline as the 30-Dec
LQAS byte-identity, where a re-download of a file the page already holds cannot refresh a payload.

### Verified before publishing

Browser probes on `http://127.0.0.1:8795/index.html?v=0102#home`, one re-rendering action per call:
18 script blocks, 17,799 nodes, the countdown ticking, the bubble's scope string and day text exact,
30 of 37 map cells coloured with the legend naming the seven gaps, all 30 district rows equal to
`NJSC.rows`, both Excel button specs correct, the nine-card `p-cpre` chain intact, and the Dec-26
`p-nid` page untouched (37 districts / 1,402 UCs / 8,157,390 / 31,601, 28-row calendar). Gates:
`gate_js.py` 14 blocks / 0 failures; `_gate_1229.py` `index.html 30,147,950 bytes md5
ae9e79a395a9cbb99a843c21ba742fe3 / LF 35,709 CRLF 35,709 / blocks 14 failures 0 / TRIG asof
2026-12-29 uc 472 tables 6 totals match / GATE PASS`.

### Still open after this round

- No Jan-2027 resource micro-plan, so the round has no team, staff or logistics figures anywhere and
  the "Approved resource & micro plan" nav group still lists Dec-2026 only.
- No Jan-2027 NEAP return, so the January timeline carries no readiness status chips and NEPD stays
  on the Dec-2026 round.
- NID Jan-2027 coverage is not compiled (the round starts 2027-01-25), so nothing enters the coverage,
  daily-analysis or zero-dose views yet.
- The six out-of-scope districts and the Bar Swat zone are named, not zeroed; if a later January file
  widens the scope, `NJSC.out` empties rather than being deleted.
- CTRAN still carries 29 duplicate spot identities over 58 rows; the disclosure is derived at runtime
  and the double-filing is not merged.
"""

raw = open(SRC, encoding='utf-8', newline='').read()
assert raw.count('\r') == 0, 'SOURCES.md is not LF-only'
assert raw.endswith('\n')
before = len(raw)
crlf_before = raw.count('\r\n')
assert SEC.count('\r') == 0

out = raw + SEC
open(SRC, 'w', encoding='utf-8', newline='').write(out)

after = open(SRC, encoding='utf-8', newline='').read()
assert after.startswith(raw), 'the append was not lossless'
assert after == raw + SEC
assert after.count('\r\n') == crlf_before, 'a CRLF slipped in'
assert len(after) - len(raw) == len(SEC)
heads = [l for l in after.split('\n') if l.startswith('## ')]
print('OK SOURCES.md %d -> %d chars, LF %d -> %d, headings %d'
      % (before, len(after), raw.count('\n'), after.count('\n'), len(heads)))
print('last heading:', heads[-1][:90])