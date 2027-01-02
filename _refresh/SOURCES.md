# Dashboard data sources and how to refresh them

Every number in the dashboard is embedded in the HTML as a single-line JSON literal
(`const ZD = [...];`, `const CHD = {...};` …). A "refresh" means: find the newest export
for a dataset, re-extract it to JSON, and swap that literal in **all four variants**.

```
python _refresh/refresh.py status          # what is stale, and where the newest export is
python _refresh/refresh.py status --deep   # regenerate every mismatching payload; report only the ones that really differ
python _refresh/refresh.py run             # re-extract stale sources + swap + stamp + version note
python _refresh/refresh.py run --dry-run   # same, but write nothing
python _refresh/refresh.py publish         # commit + push + verify the Pages build
python _refresh/refresh.py run --publish   # both in one go
```

Run from anywhere; paths are absolute. Python 3.12 + `openpyxl` is the only dependency.

### Why `status` rarely says STALE outright

Staleness is judged by comparing the newest discovered file's id with the id recorded at the last
apply, and that comparison is wrong in two everyday situations: a year-to-date export can never feed
the monthly archive datasets (`epm` / `epim`), and a dataset injected through
`refresh.py inject` records `_refresh/out/<const>.json` rather than the export behind it, so its id
never matches anything in Downloads. Both look permanently stale. `status` therefore says
`NEWER FILE THAN LAST APPLY` and only `status --deep` - which regenerates the payload into a
throwaway file and diffs it against the embedded literal - is allowed to call something
`STALE - payload would change`. A dataset whose apply timestamp is at or after the newest export is
reported as `up to date (applied after this export)` without extracting anything.

## The four variants

| file | role |
| --- | --- |
| `index.html` | live site (GitHub Pages source, `VSHOWN=false`) |
| `preview.html` | byte-identical copy of `index.html` |
| `public/index.html` | byte-identical copy (sanitised build) |
| `Zero_Dose_Digitization_Dashboard.html` | internal copy, `VSHOWN=true` (validator names visible) |

The first three must stay md5-identical; `refresh.py` asserts that before writing and
refuses to write anything unless every variant passed its asserts. Line endings stay CRLF.

Structural edits (markup, CSS, a render function) are hand-written once into `index.html`, then
`python _refresh/push_master.py --dry-run` and `push_master.py` copy the master to `preview.html`
and `public/index.html` and regenerate the internal build from the new master plus the internal
file's own `VCH` / `AFP` / `WPV` payloads and `VSHOWN = true`. Before writing anything the tool
proves that the same regeneration still reproduces the *current* internal build from the previous
copy byte for byte, so a per-variant difference outside those four regions cannot be flattened away
by an overwrite. It then bumps the PKT stamp in all four files, appends the version.txt note and
records the push under `state.json → last_push`. Payload-only changes go through
`refresh.py run` / `refresh.py inject` instead, which swap a single `const` literal in all four.

## 23-Dec-2026 campaign expansion and source refresh

The campaign directory now exposes every distinct activity available in its source: 91 campaign identities in campaign quality, indicators and comparison; 127 source-specific monitoring datasets; and all 44 ADV rounds in the zero-dose overview, comparison, insights and performance history. Same-month special activities remain separate. Existing native source indices are preserved, selectors display newest first, and unavailable counts remain blank rather than being inferred from percentages.

NID Dec-26 uses the owner's open EOC district summary and regular under-5 ICM tables, read 23-Dec-2026. Household coverage is 5,896,536 / 6,320,085 (93.3%); overall coverage uses the separate 7,246,620 target. Still missed reconciles as 478,658 = 73,749 NA + 14,992 refusals + 389,917 leftover. ICM carries 12,713 clusters, 1,177 / 1,402 UCs reporting, 182,627 / 200,636 recall verification (91.0%) and 162,041 / 166,090 finger-mark verification (97.6%). Historical readiness, surveillance and current UC geography are not invented for older rounds. District-only sources return no results under Tehsil/UC filters and disclose their grain. At that read December had no concluded UC-grain coverage, PCM or LQAS return, and the separately dated market survey was the only post-campaign survey available. **Superseded on 26-Dec-2026:** the round now carries its district-grain PCM export (4 of 37 districts) and 104 LQAS lots (20 districts), and a reported-form DQA card of its own - see *The 26-Dec round* at the end of this file. UC-grain coverage for December is still not compiled.

The zero-dose history preserves the NDZD source: 50,543 recorded is a floor, 695 self-reported covered on 66 positive-covered rows whose own recorded cohort is 2,188; the other 1,336 covered cells remain unavailable. The portal's routine-dose fields (48,548 administrative / 1,857 ICM) are not substituted into that register. Daily analysis keeps its own day-wise vintage; a district summary without a day dimension does not restamp it.

SBC was refreshed from the owner's anonymous, read-only sheet intake at 2026-12-23T16:35:07+05:00: 27 campaign tabs and 3,148 barrier records, with no shrinking tab accepted. The transit sheet read of 23-Dec retains 560 rows / 531 spot identities, now files 99,557 team-children over days 1-10, and retains duplicate/repair disclosures. Both sheets were read without cookies and never edited. Installation changes only their payload literals, preserving the existing SBC/deck interfaces.

Applied through `_apply_1223_data.py` and the scoped `_patch_1223_campaigns.py`, `_patch_1223_monitor.py`, `_patch_1223_missed.py`, `_patch_1223_zdhistory.py` builders, followed by null/grain/identity corrections in the master. These are one-shot builders, not repeatable refresh routes. Synchronization uses `push_master.py`, preserving the internal build's private payloads; browser and four-variant checks precede publication.

## AUTO - `refresh.py run` handles these end to end

| id | const | source file (newest match wins) | sheet(s) | notes |
| --- | --- | --- | --- | --- |
| `chd` | `CHD` | `C:\Users\HD\Dropbox\Joint Database\1 Spotting\kp+td uc spotting*.xlsx` | `DATA` | 134 MB. KP/KPTD rows are cached in `_refresh/cache/ch_rows.pkl` and only re-read when the workbook's path/mtime/size change (~70 s when it does). 86 campaigns, 1 553 UCs, 75 777 UC rows. |
| `snd` | `SND` | `D:\AMAZON DATA\**\Final Scope*.xlsx` (also `*Scope*SNID*.xlsx`) | `District`, `UC Wise` | Campaign name/start date/districts-on-5-days live in `sources.json → auto.snd.config`. **When a new campaign is announced, edit `name` and `start` there** - the tab, hero chip, countdown popup and Evening Review day dates all follow `SND.n` / `SND.st`. |
| `ucc` | `UCC` | `Master Sheet*.xlsx` in `C:\Users\HD\Downloads` (+ `D:\AMAZON DATA`) | `Master Sheet` | EOC UC master categorization (1 402 UCs) behind the **UC criteria** column on every Campaign-section triangulation and the criteria quick-picks in the district multi-select. Only the geo columns plus `Boardering UC` and `SKP/Rest KP` are read; COMNet staff names, PDA and IDIMS figures stay out of the payload. District categories are NOT taken from the workbook - they come from the dashboard's own `SND` scope categories, so the criteria vocabulary follows the campaign; a UC flagged `AFG` is labelled Afghan bordering even when its district sits in another category. Districts outside the SND scope fall back to `Rest of KP`, asserted against the workbook's own SKP/Rest KP value; `al` carries legacy spellings used by older payloads (combined `WAZIR-S` in `CHD`) and `aluc` (`legacy_afg` config) repeats the Afghan-bordering UC names under that legacy district so pre-split rows also tag Afghan bordering (incl. CHD's NIZAI NARAI spelling). The campaign-history district/league tables and their CSVs show the district **Category**; every other campaign-section download carries **UC criteria** / **Category**. |
| `fipv` | `FIPV` | `fIPV Peshawar*UCs.xlsx` + `fIPV Peshawar*Scope*.pptx` in `C:\Users\HD\Downloads` | `UC wise` (workbook) | Separate fIPV distribution plan for Peshawar and Khyber launching **26-Oct-2026** (children aged 4 months-10 years), rendered as its own "fIPV Peshawar & Khyber" tab and, with the SNID Nov-26 final return, on the **Pre-campaign readiness (all rounds)** archive tab (fIPV card plus a short callout); it is no longer on the live Pre-campaign tab, which carries the NID Dec-26 round only. SNID Nov-26 closed with these 78 UCs unvisited by fIPV, so the card records the plan, not delivery. The workbook supplies the 78 per-UC targets (1,184,376 children, 534,888 households, 245,869 school target); the scope slide supplies the 26-new / 52-existing UC split and the five border groups. All 78 UCs already sit inside the SNID Nov-26 full-district scope - fIPV is an additional activity, not a coverage change. Only the workbook is tracked for staleness; if the slide is revised run `--only fipv --force`. |
| `icm` | `ICMD` | `C:\Users\HD\Downloads\ICM Sheet*.xlsx` (also `D:\AMAZON DATA`) | `Sheet0` | `config.asof = null` keeps the as-of date already embedded; set it to `YYYY-MM-DD` when a new monitoring round is loaded. |
| `adv` | `ADV` | `advance_reports_*.xls*` + `summary_*.xls*` in `D:\AMAZON DATA` + `C:\Users\HD\Downloads` | (HTML table or UC-wise workbook, first sheet) | **Every** matching file is loaded, newest export wins per campaign (so D:-drive and Downloads copies of the same file are harmless). Some 2026-10 re-exports are small `.xls` shells whose table sits in a sibling `<name>_files/sheet001.htm` - read from there; the newest layout carries explicit ZERO DOSE REPORTED / ZERO DOSE COVERED columns, and shell HTML pads names with doubled spaces (collapsed on read). 43 campaigns 2022-2026, 35 239 UC rows; rendered on its own "Recorded & Covered 2022-26" page under PEI SYNERGY. District-level (no-UC) exports and unreadable fragments are skipped with a WARN. Where the export leaves the reported column empty, the campaigns also tracked on the ZD reported & covered page (NID Apr 26, SNID May 2026, SNID Sept 2026) are filled from the dashboard's own `ZD` payload instead (incl. UCs missing from the export rows); other such campaigns keep the tracked children as reported with coverage unknown (shown as `-`). A campaign newer than the newest advance report is taken from the portal's UC-wise summary export `summary_<campaign>_<date>_<time>.xls` instead: its zero-routine reported column is the same per-UC figure the advance report carries (proved on SNID Sept 2026, 62 128 on both), while its covered column is the NEXT round's, so the round keeps **recorded only** and covered stays a dash - **SNID Nov 2026, 42 653 recorded, 996 UCs, export 2026-11-06** is the first such round, and the register divides coverage by the recorded children of the rounds that do report covered, so a recorded-only round never enters a denominator as uncovered and earlier percentages do not move. District/province roll-ups of the summary are refused (no Tehsil / UC Code) and the UC rows are mapped onto the existing ADV geography; the workbook totals row must re-add from its own rows. A campaign name without a readable month/year aborts the extract - add it to `sources.json → auto.adv.config.campaigns`. |
| `novf` | `NOVF` | `coverage_*NOV*.xls` / `coverage_*Nov*.xls` plus the older `summary_*NOV*.xls` / `summary_*Nov*.xls` in `C:\Users\HD\Downloads` (+ `D:\AMAZON DATA`) | (HTML table, district grain) | SNID Nov-26 final coverage at **district grain** - the district layer of the Campaign-section coverage, plan-versus-scope and triangulation reads. The 10-Nov-2026 close-out carries 27 district rows plus a totals row, no Tehsil / UC columns and no ICM or LQAS figures; the extractor re-adds the totals row from the district rows and aborts otherwise. It supersedes only the district layer - the UC rows of the same round stay at their last UC-wise read (`NOVUC`, portal table read 11-Nov-2026 16:01). **13-Nov-2026 re-read:** the owner's fresh `coverage_SNID Nov 2026_*.xls` pair (district and UC grain) is byte-equivalent to the embedded payloads - every district and UC figure matches `NOVF` / `NOVUC` exactly (4,183,183 target, 996 UCs, 4,071,582 vaccinated, 97.33% of target) - so nothing was re-injected and the only change is the widened pattern list, which now recognises the `coverage_*` filename. Unfiltered summary-coverage exports yield the KP row only; a district-grain file is required. |
| `pcm` | `PCM` | `PCHS Data*.xlsx` + `POST CAMPAIGN MONITORING*.xlsx` in `D:\AMAZON DATA`, plus the ICM/LQAS/coverage columns of the `chd` spotting workbook (reuses its cache) | see below | One payload, rendered on the "Monitoring analysis" tab under Campaigns. Sources: ICM mark-checks during the round (2017-2026 trend), PCHS household checks Jan-Aug 2026, PCM Sept-2026 onward, LQAS lots + missed-children reasons (72 campaigns since Sep 2017) and administrative campaign coverage (85 campaigns) from the spotting workbook DATA sheet. 88 campaign x-slots; same-month campaigns get distinguishing labels (`CR Jul 2019 · BANNU`/`· NORTH`) and the case-variant NIDApr19 pair is merged. Payload shape: `tr` trend rows carry the ICM recall columns `rc`/`rv` (recall-checked / verified, ICM only); `cv` carries the coverage register chain per campaign - target, vaccinated, zero-dose subset, recorded missed, still missed, recorded NA, still NA (8 columns, 85 campaigns); `ad` joins the ADV advance-report zero-dose chain where campaign/month/year match (35 slots, 2022+, `cov` null when every covered cell is blank) - it reads `_refresh/out/adv.json`, so run `--only adv` before `--only pcm` or the chain reflects the previous ADV extract. Per-UC rows take their UC code from the dashboard's own `ZD` payload (`zd_codes`); it is parsed as JSON because `refresh.py` rewrites `ZD` compactly, and a `"d": "..."`-style pattern silently matches nothing. The Sept-26 PCM file has a two-row header (merged group row + real names) - the extractor prefers row 1. Surveyor name/designation columns are **never** extracted (public site). Same-day NA coverage is not collected in any of these sources - the dashboard shows NA recovery by round end instead. Staleness tracks the newest matching file only - drop a new PCHS or PCM file into `D:\AMAZON DATA` and run `--only pcm --force`. **SNID Nov-2026 (read 16-Nov-2026):** `PCM - SNID Nov 2026.xlsx`, sheet `PCM`, 82 UCs over 8 districts - 4 921 children checked, 4 728 finger-marked (96.1 %), 193 not marked (45 no visit, 68 team missed, 50 away, 30 refused). The Nov-26 workbook has no `# of PCM MS` and no spot-check columns, so those print a dash rather than 0. The pack and the payload are written together by `python _refresh/patch_ms_pcm_pack.py --write`: it swaps `const PCM` from the same extractor output that fills `PKX.pcm`, so the Monitoring tab and the Campaign-section table cannot drift apart, and it proves the Nov-26 rows district for district against `_refresh/out/pcm.json` before writing. Run `--only pcm` first so that file exists. **NID Dec-2026 (read 26-Dec-2026):** `PCM_Cluster_Analytics (1).xls` (exported 10:38, an HTML table) is a **district-grain** PCM export - 4 district rows (Waziristan North, Dikhani, Tank, Waziristan South Upper) plus the workbook's own Total - so it went in through the one-shot `python _refresh/extract_pcm_dec26.py` → `python _refresh/_apply_1226_data.py` route, not `refresh.py run --only pcm`: that run rebuilds the whole payload from its own file patterns and would drop the Nov-26 UC rows this export cannot supply. 1 977 children checked, 1 852 finger-marked (93.68 %), 125 not marked (54 no visit, 42 team missed, 23 away, 6 refused - the four reasons re-add to the missed count, which itself re-adds to checked less marked, and the extractor asserts both). The new `PCM.ds` entry carries `grain:'district'` and a read label of `2026-12-26 · 4 of 37 districts`, so the Monitoring tab names its own grain and scope instead of implying a province-wide read; the picker shows 1 of 4 UC-grain datasets, and no `cv` coverage chain or `ad` ADV join is fabricated for the round, because the export holds neither. `PCM.tr` gains the trend row (campaign slot 91, `after-campaign`, 1 977 / 1 852 / 125) and `PCM.lq` the round's LQAS roll-up derived from `out/lqr.json`, never typed. **Not in `PKX.pcm`** - see the `ms` row. **NID Dec-2026 re-filed at UC grain (read 30-Dec-2026):** `Downloads/PCM.xlsx` (sheet `PCM`, exported 10:32, md5 `9784b4858735d2819d41016f44324bd4`) carries the same post-campaign read as 38 per-UC rows in those same 4 districts - DIKHAN 16, WAZIR-N 14, TANK 3, WAZIR-S Upper 5 - with no Total row, installed by `python _refresh/patch_pcm_uc1230.py --write`. It is a **grain upgrade, not a numeric refresh**: the script refuses to write unless the 38 rows re-add to the four district rows on all seven measures and to `PCM.tr`'s Dec-26 after-campaign row, so 1 977 / 1 852 / 125 and the 93.68 % stand exactly where the 26-Dec read left them. The `ds` entry drops `grain:'district'` and reads `2026-12-30 · 38 UCs in 4 districts`, which is what unlocks the Tehsil and UC filters on the Monitoring tab (`monCollect()` no longer sets `blocked`), the picker's `UCs` suffix, the deck's `UC grain` label, the UC branch of the CSV header, and - newly - the WPV1 case profile, whose join keys on `a[4]` and saw `''` in every district row. `PCM.r` goes 6,707 → 6,741 rows, `PCM.ds` stays 15 entries, and `tc` / `tr` / `lq` / `cv` / `ad` are untouched. **Still not in `PKX.pcm`**, and for a new reason: the export files only the seven after-campaign count columns, so the pack's cluster / household / spot-check measures are absent and their 15 joined cells are stored `null` (dash, never 0). See *The 30-Dec PCM round* below. |
| `ms` | `PKX.ms` | `MS.xlsx` (EOC market-survey export, UC wise) in `C:\Users\HD\Downloads` | `Sheet0` | Market survey on Campaigns → Campaign overview / Post-campaign (the "Market survey" card) and on slide 13 of the Last-3-campaigns deck. One row per UC carrying that UC’s survey count; district rows are the sum of those UC rows and their percentages are recomputed from the counts (`ud: 1` on the pack entry, so the table caption says so). **Not an auto source** - the pack is written by `python _refresh/patch_ms_pcm_pack.py --write`, which also refreshes `PKX.pcm` from the PCM workbook in the same run; there is no `extract_ms.py` and `refresh.py` cannot drive it. **SNID Nov-2026 (read 16-Nov-2026):** 85 UC rows, 25 districts, 103 surveys, 6 739 children checked, 6 205 verified (92.1 %), 534 missed - the export’s four named reasons (284 no team visit, 131 team visited but missed the child, 98 away, 21 refused) plus its "Other" bucket (21) re-add to the 534, so the missed total includes children the export files under "Other". It has no child-asleep column and its two trailing reason columns (mark washed away, mark not applied - both 0) sit outside the compiled 11-column series, so `MS Child Asleep` and `VBNFM` print a dash; the note on the table names every dash. The build asserts 85 / 25 / 103 / 6 739 / 6 205 / 534 against the workbook before writing. **NID Dec-2026 (read 21-Dec-2026):** the round's portal market-survey export (`MS Result NID Dec 2026.xlsx`, UC wise) was added by `python _refresh/patch_ms_dec26.py --write` as the first `PKX.ms` entry (the pack picker default); the SNID Nov-2026 entry is kept underneath. 1 402 UC rows across 37 districts (91 UCs reporting, 32 districts), 106 surveys, 6 805 children checked, 6 430 verified (94.5 %), 375 missed - 57 no team visit, 93 team visited but missed the child, 169 away, 34 refused, plus the export's "Other" bucket (22) which re-adds to the 375. The export's four other-reason columns (finger mark washed away, vaccinated but no finger mark applied, family refused finger marking, any other - all 0) sit outside the compiled 11-column series, so `MS Child Asleep` and `VBNFM` print a dash and the note on the table names every dash. The build asserts 1 402 / 37 / 106 / 6 805 / 6 430 / 375 against the workbook and that the same 1 402 UC codes equal `NDZD` (NID Dec 2026); rows whose UC name repeats inside a district are placed by the export's Tehsil. At that read no NID Dec-2026 PCM workbook existed. One arrived on 26-Dec-2026 and went into `const PCM` only (district grain, 4 of 37 districts - see the `pcm` row above and *The 26-Dec round* below); `PKX.pcm` still carries only SNID Nov-2026, because the pack card is UC-grain and the Dec-26 export has no UC rows to put there. |
| `epm` | `EMETA` | `Consolidated_Facility_Wise_Vaccination*.xls*` single-month exports under `D:\AMAZON DATA` (+ `C:\Users\HD\Downloads`) | (HTML table) | EPI month index. 46 complete months, Jan 2023 – Oct 2026, plus **Nov 2026 flagged in progress** (entry `{mo:'2026-11', pt:true, prog:true, rep:2, nd:37}`, appended 01-Dec-2026 by the one-off `epi_nov_part` route in MANUAL) - the picker offers it and the part-report machinery greys it, but `from`/`to`/`per`/`last_full` stay at the complete span (2026-10). Every month comes from its own single-month export (2024 district-level - `Distcode`, no `Uncode`; 2023, 2025 and 2026 UC-wise; period header `<h5>YYYY-MM - YYYY-MM</h5>` must name one month); a month with no on-disk export keeps whatever the embedded `EMETA` already carries, and the newest file wins for a month exported twice. A part-report flag left by an earlier build is cleared once the month's own export lands - Sep 2026 lost `pt`/`partial`/`partial_pct` on 28-Oct-2026 when its complete UC-wise export arrived (103,339 BCG against the 58,135 part-report), the Oct 2026 export arrived on 05-Nov-2026 and `last_full` therefore now reaches Oct 2026. Parse results cache per file in `_refresh/cache/epi25mon.pkl` (bad old-shape Downloads copies are cached as errors and WARN-skipped - delete the pkl to reparse). `EMETA.ag` (the dose panel the whole EPI section reads) is regenerated from the shared spec `_refresh/epi_ag.py`, so adding a dose means editing one table; cached months carry that panel as an `agv` signature and entries parsed under an older panel are ignored rather than trusted. |
| `epim` | `EPIM` | same single-month exports as `epm` | (HTML table) | District x month routine-coverage rows. Every month with an export on disk is rebuilt from it (2024 district-level, 2023/2025/2026 UC-wise; the shared cache filters on `Uncode` or `Distcode`), so 37 districts x 46 complete months **plus the 2 Nov-2026 rows whose districts had already filed** (1 704 rows in all; the 35 districts that had not filed are left absent, not zero-filled), and every one of them carries the full 19-dose `epi_ag` panel. **Do not run `--only epm` / `--only epim` before the compiled November export lands:** the 01-Dec-2026 target-only file (70 BCG doses from 2 districts) would rebuild November as 37 rows with 35 zeros. `extract_emeta` keeps an existing month entry and clears only `pt`, so when the compiled month arrives the `prog`/`rep`/`nd` keys must be removed by hand or the month stays labelled "in progress". Before 28-Oct-2026 the 2026 months were kept verbatim from an older build - eleven core doses only and a partial September - which made them disagree with their own monthly exports; that freeze is gone, and a month with no on-disk export is the only case that still keeps its embedded rows. **Which copy wins (23-Nov-2026):** a month exported twice (the October 2026 UC-wise pull, then the complete facility-wise one) is settled on volume, not on shape - the copy with the larger BCG total wins and a UC-wise copy only overrides a district-level one when the two agree within 1%; the earlier "UC-wise always wins" rule was keeping a mid-month part-report (BCG 48,269) over the complete October file (BCG 100,728). Unknown district names abort the extract. **Oct 2026 re-download (01-Dec-2026):** the owner re-exported a complete UC-wise October file carrying late-filing revisions (Mansehra +407 BCG / +470 Penta-1, Dir Lower +22 / +28); `patch_epi_oct_uc.py` re-adopted the 37 October rows on volume (BCG 101,157 > 100,728) and asserted every district's UC sums match, so `EPIM` and `EPIUC` October stay in lock-step. |
| `epiuc` | `EPIUC` | same UC-wise monthly exports as `epim` (shares its discovery and parse cache) | (HTML table) | UC x month **dose counts** for the UC-wise months — Jan-Dec 2023, Jan-Dec 2025 and Jan-Oct 2026 — behind the numbers table and the custom month/year download on the Antigen coverage pane. 34 months x 1,459 UCs x the key/panel fields. 2024 is district-level and yields no UC-month rows, so the UI says so instead of interpolating; 2026 does yield them since 28-Oct-2026, when the 2026 monthly exports began arriving (Oct 2026 was first added 05-Nov-2026 as a 53% part-report, then replaced 01-Dec-2026 by the re-downloaded **complete** UC-wise export - BCG 101,157, Penta-1 99,483 - via `patch_epi_oct_uc.py`), and the Jan-Oct months re-add **exactly** to the published `EPI` year-to-date register for every dose and every UC (27,721 cells, zero differences) - that is the extractor's gate, along with a per-district-month check that the UC rows re-add to `EPIM`: a month that is short everywhere (every district at or below the district Penta-1 figure and the province total under 90% of it) is a mid-month part-report, kept and named on stdout with its share (Oct 2026 carried 53% until the re-downloaded complete UC-wise export replaced it on 01-Dec-2026, so it now re-adds exactly and is no longer flagged), so the dashboard can label a genuine part-report and hold its coverage at district grain, while any other disagreement aborts rather than lands. A month on disk twice keeps its newest UC-wise copy: older district-level downloads disagree (Jan 2025 BCG 2,538 over its UCs against 2,119 in the summary). Rows stay in the embedded `EPI` UC order and the extractor aborts if the UC count or the mapping moves. Counts only - no names, no percentages; the 19-dose panel comes from `epi_ag.py`. 1,177 of the UC-dose series are all zero and are reported on stdout, not hidden. Rebuild: `python _refresh/extract_epi_ucm.py --out _refresh/out/epi_ucm.json`, then `python _refresh/refresh.py inject --const EPIUC --from _refresh/out/epi_ucm.json`. |
| `rca` | `ERCA` | `RCA_Report*.xls` under `D:\AMAZON DATA\EPI DATA` + `C:\Users\HD\Downloads` | (HTML table, streamed) | Rapid coverage assessments rendered on the "Field monitoring" tab under EPI Synergy. Visit-level 67-column rows (per-antigen vaccinated/checked pairs) aggregated to month x district; newest export wins per month x district. 113k visits / 1.04m children checked, Feb 2025 – Oct 2026. Each row also carries `og` = monitor-organization visit/child counts for that district-month (cells[12], spelling-normalized — Govt/GOVT./GOV merge and WHO-POLIO + WHO-PEI are merged into one `WHO-POLIO/PEI` organization at build stage; aggregate-safe, no names), and the payload carries `u` = per-UC whole-period aggregation (cells[3], 1.4k UC rows with visits/children/BCG/Penta-3/MR-1 and first-last month) for the focus-UC table; UC names are as monitors typed them, so spelling variants can appear. Cached per file in `_refresh/cache/rcamon.pkl` — the cache value shape changed when `og`/`u` were added (16-Oct-2026); if payloads ever come back without them, delete the pkl and re-run with `--force`. Monitor name/ID/designation columns are **never** read into the payload (public site). `RCA_Report (36).xls` (16-Oct-2026) is a NATIONAL export (GB/Punjab/Sindh/ICT districts, 593 rows), not the KP series - excluded in `sources.json`. |
| `esup` | `ESUP` | `Supervisory_Checklist_Report*.xls*` under the same roots | (HTML table, streamed) | Supervisory checklists for the same tab: fixed-site + outreach-session visits aggregated to month x district x site type (newest file wins per triple), with 16 checklist quality indicators (share of visits answering yes). **23-Nov-2026 rebuild:** 82 exports on disk (one fixed + one outreach per 2026 month; every discovered export contributes, superseded copies are collapsed by the newest-file-per-month×district×site rule) give 109,407 visits = **66,221 fixed + 43,186 outreach**, 37 districts, Aug 2024 – 21-Nov-2026; the earlier 102.6k read was short by the October-November exports. Every row now also carries `ag` (agency counts) and `dg` (designation counts) as `[fixed, outreach]` pairs, and both re-add to the visit total (109,407 = agency sum = designation sum, asserted per row). Labels are canonicalised at build time, the cache stays raw: WHO / PEI / WHO-PEI merge to `WHO-POLIO/PEI`, and the ~457 free-text designation spellings collapse into 24 roles (about 200 variants of "1st level supervisor" become one; person names and column-shift fragments in that column land in `Other roles`), so **only labels reach the payload** - names never do. The meaningful series is fixed from Feb 2025, outreach monthly from Jan 2026 plus a Feb 2025 batch (a handful of stray Aug-Dec 2024 visits come along). Indicator columns are located by header label, and questions an older export lacks are simply absent from its contribution (only site/date columns are required). Cached per file in `_refresh/cache/esumon.pkl`. Monitor names/CNICs and vaccinator names are **never** read into the payload. |
| `sops` | `SOPS` | `Active-visit (20??).xlsx`, `Zero Reporting IDIMS*.xlsx`, `Pendency Status on *.xlsx`, `ERC Cases Documentation status*.xlsx`, `Zero_Report_Cases*ONLY.xlsx` (either spelling) in `C:\Users\HD\Downloads` | `Total (2)` / `Monthly` / `Weekly Analysis`, `ZeroReports_2026`, three pendency snapshot sheets, ERC status sheet, `Sumamy` | **Surveillance operations** block on the Surveillance tab: five EOC workbooks in one payload, five denominators that are never blended. Active visits: expected/done per district by frequency (weekly 8 681/8 175, fortnightly 4 284/3 894, monthly 2 508/2 200 → 15 473/14 269 = 92.2% to week 44) plus a province weekly series and per-district months; the workbook's own frequency totals are asserted against its overall totals and against the monthly sheet. Zero reporting: site-weeks expected / received / received in time (97 880 / 97 723 / 97 064, weeks 1–44; week 45 held out because only 2 of 44 districts had filed when the export was pulled, recorded in `zr.zx` and named in the caption) - received can exceed expected where a site reports twice in a week, so the chart axis is dynamic rather than capped at 100%. Pendency: stool / case-documentation / geolocation rate per monthly tracker snapshot (Mar-2023 → 21-Oct-2026) plus district detail for the latest snapshot only. ERC: the AFP case files still awaiting ERC documentation (39 tracked, 16 documented, 23 open, 19 districts, median wait 102 days / range 31–232, age bands 15 / 20 / 4 at 11-Nov-2026), sorted by outstanding files and captioned as the ERC working list rather than an AFP documentation rate. VPD: weekly AFP / measles-rubella / NNT case counts per district. Deliberately excluded: the pendency workbook's per-record validation sheets (officer names, designations, emails, EPIDs, child names - only the three snapshot sheets are read, and only district labels and counts reach the payload); the ERC workbook's EPID column, which is read only to count rows - no EPID, name or onset date reaches the payload, and the snapshot date is proved from onset + days-after-onset across all rows instead of taken from the filename; tracker snapshots before Mar-2023, where the older blocks carry the previous year's tally or a gap count in a rate column; the per-district weekly VPD series (province only, to keep the payload small). Never reconciled with each other or with `SURVW` / `AFPD`: IDIMS zero-report timeliness (98.1% of expected site-weeks) and the weekly log's own zero-report timeliness (92.9%) measure different things and are captioned side by side, the log's active-visit figure (92.6%) is quoted next to the workbook's 92.2% as a cross-check, and VPD weekly AFP reports (2 757 to week 45), tracker line-list AFP cases (4 551), the ERC working list (49 files, 23 still open) and `AFPD` master cases (4 370, entered to 03-Nov-2026) are four different populations. Refresh with `python _refresh/refresh.py run --only sops`. Registered 23-Oct-2026: the block was authored in `index.html` and `_refresh/push_master.py` propagated it to all four variants the same day, so `run` / `inject` now drive every variant like any other auto dataset. 12-Nov-2026 vintage: visits to week 44 (14 269/15 473), zero reports weeks 1–44 with week 45 held out, ERC workbook added (new card, counts only); pendency and VPD unchanged since 08-Nov-2026 (VPD still week 43). Not ingested: `Monthly Surveillance Review Meeting Tracking (1).xlsx` - the 2026 Jan–Oct district grid is entirely empty while the summary row prints 36/100% (8/22% for October) from formulas over blank cells, so any 2026 claim from it would be fabricated. 23-Nov-2026 vintage: active visits to week 45 (14 451/15 667 = 92.2%, weekly 8 875/8 357 and fortnightly 4 284/3 894), zero reports weeks 1–45 (received 98 163 of 100 101 expected = 98.1%, 97.4% in time; week 45 filed by 31 of 36 districts, so it clears the half-district rule and is kept), pendency to 18-Nov-2026 (stool 97.5%, case documentation 3.3%, geolocation 99.3%; 4 551 AFP on the tracker line list), ERC 49 files tracked / 26 received / 23 open across 22 districts at 18-Nov-2026 (median 103 days, 38–239), VPD week 45 (2 757 AFP / 17 412 measles-rubella / 103 NNT). **Schema change:** the 23-Nov IDIMS export dropped the `Total_Sites` column; site counts are a network fact that does not move week to week, so they are carried from `Zero Reporting IDIMS -(2026) (1).xlsx` (the 12-Nov export, 2 308 sites across the same 36 districts, asserted on the normalised district set) and the chart caption says so. Deriving sites from `Total_Expected` was rejected — the two differ on 572 district-weeks in the earlier export (e.g. Abottabad 86 sites vs 70 expected). The Active-visit and Zero_Report_Cases globs were widened to `Active-visit (20??)*.xlsx` / `Zero_Report_Cases*ONLY*.xlsx` because the fresh copies arrive as `… (2).xlsx`. Not ingested this round: `MSRM_Submission_Status_2026.xlsx` — same trap as the older MSRM tracking sheet, its 2026 Jan–Oct district grid is entirely blank while `Number` prints 36 for Jan–Sep and 20 for October and `%` prints 100 / 56 over those blank cells, so an October submission rate from it would be fabricated. |
| `neap` | `NEAP` | `NEAP*.xls`/`.csv` in `C:\Users\HD\Downloads` (frozen copy) | (HTML table) | **Closed SNID Nov-26 pre-campaign return, frozen at close** (`NEAP (63).xls`, asof 2026-11-01, 27 districts), rendered with its briefing, activity timeline and MPQA on the **Pre-campaign readiness (all rounds)** archive tab. It is no longer refreshed: the archive keeps the round exactly as it was filed, and the live NID Dec-26 round is the separate `nepd` payload below, read from the same two portal shapes. The portal saves **two shapes under one `NEAP (n)` counter**: district-wise (~35 KB, one row per district, 14 indicators behind Province/District) and UC-wise (~1.3 MB, Province/District/Tehsil/UC before the same 14 indicators); `u` carries the per-UC rows (district name, tehsil index, UC name, 14 values) for the drill-down table. A file matching neither shape is skipped; unknown districts abort. UC names are as reported to the portal. **Web source:** https://www.eoc.gov.pk/analysis/precampaign/NOV-26-1/2 (district-wise) and https://www.eoc.gov.pk/analysis/precampaign/NOV-26-1/3 (UC-wise). They are login-gated (a plain request redirects to `/login`), so the refresh never fetches the portal: in the signed-in browser use the page's **Export to Excel** button (table2excel filename `NEAP`, saved as `NEAP.xls` / `NEAP (n).xls` in Downloads). The watcher `_refresh/neap_auto.py` (Windows task `KP Dashboard NEAP auto-refresh`, 30 minutes, interactive only) now runs `refresh.py run --only nepd --publish`; it reads local files only - no portal session or credentials. |
| `nepd` | `NEPD` | newest district-wise + newest UC-wise `NEAP*.xls` pair in `C:\Users\HD\Downloads` (same `NEAP (n)` counter; `neapreport*`/`allneapreport*` excluded) | (HTML table) | **Live NID Dec-26 pre-campaign grid**, rendered on the Pre-campaign tab: NEAP table + UC grid, core-team briefing and push list, the countdown-calendar comparison, the 13-column "districts meeting each readiness column" chart and the readiness map. Read by `_refresh/extract_nepd.py` (auto dataset `nepd`, 30-minute watcher) from the newest district-wise file (`src`, `NEAP (73).xls`) plus the newest UC-wise file (`srcu`, `NEAP (74).xls`), asof 2026-12-01: 37 portal rows = 36 districts + `BAR SWAT`, the portal's reporting sub-unit inside Swat (kept as its own row, named in `extra`, never merged or dropped); `n` 37 / `nd` 36, campaign start 2026-12-12. The export carries no campaign column, so name and start come from the dashboard's own upcoming-round plan (`NRMP`), never from the filename. 14 indicator keys: `dpec`/`dc`/`dho`/`must`/`ucmo`/`ucsec`/`aic`/`trn`/`mpv`/`adult`/`loc`/`gov`/`fem`/`inacc`; `u` 158 tehsils / 1,402 UC rows, all counted: the 28 BAR SWAT UCs fold into Swat in the briefing totals through the payload's `xp` map while the portal row stays its own line of the grid. At this read 35 districts hold a DPEC - every district except KOLAIPALAS and WAZIR-N - so DPEC / DC / DHO / must-members each read 94.6% on the payload's 37-row mean. WAZIR-N has no data updated at all; KOLAIPALAS has updated AIC, adult vaccination, local recruitment and government membership but has not recorded a DPEC. AIC training has widened to 34 districts, from 53.1% (KARAK) and 60.9% (TANK) up to 100%, 86.7% on the same 37-row mean; BUNER, WAZIR-S Lower and WAZIR-N have not started. Teams trained still read 0 everywhere, while microplan validation has begun at 10.8% province-wide (HANGU, KOHISTANLOWER, KURRAM and MANSEHRA at 100%) and inaccessible UCs still read 0. Team composition has moved in three districts (MALAKAND 60.7%, HARIPUR 8.9%, KURRAM 2.6% on UCMO and UC secretary, 2.0% province-wide); adult vaccination is 17.1% (HARIPUR, KOHISTANLOWER, KOLAIPALAS, KURRAM and TORGHAR at 100%, PESHAWAR 99.6%, ORAKZAI 0.5%); local recruitment 16.4% (PESHAWAR 79.7%); government membership 12.8% (PESHAWAR and KOLAIPALAS 100%, HARIPUR 98.9%); female membership 5.6% (HARIPUR 98.8%, PESHAWAR 93.1%). 1,366 of 1,402 UCs carry a DPEC: the 36 that are not are exactly the 13 KOLAIPALAS UCs and the 23 WAZIR-N UCs. The read date (1 Dec) is past the planned DPEC window (25-26 Nov-2026), so the briefing derives "past its planned DPEC date" from that window rather than hard-coding it, and the chart draws every column at its true 0-10 of 37 rather than hiding the short bars. **Counting policy from 2026-11-30:** BAR SWAT is counted in every district total, so the brief, cards, chart, map, captions and SITREP all read 37 district rows (at the 1-Dec read 35/37 DPEC, 2 with no data updated), not 36; the district list in the brief is comma-separated instead of joined with "and", and data entry is described as "data updated by districts" rather than filing. Map joins `KPGEO` + `hrvLab` over the same district filter; the SITREP deck `PreCampaign_SITREP_<KP|division>_NID_Dec-26_<iso>.pptx` (8 slides) is built from this payload, while the archive's `btnSITREP` still builds the frozen Nov-26 deck from `NEAP`. |
| `mpqa` | `MPQA` | `Micro_Plan_Scoring*.xls` in `C:\Users\HD\Downloads` | (HTML table) | Micro-plan quality assessment (MPQA), rendered as the MPQA card on the Pre-campaign tab and Section 4 of the SITREP deck. **What it is (owner, 25-Oct-2026):** the assigned UC list is a **targeted sample** - picked at random among low-performing UCs or UCs flagged on some other indicator - and scoring every UC of a district is **not a requirement**. So the assigned share of the campaign is never a coverage target, and the pass / needs-improvement / serious bands split deliberately problem-selected plans, so they are not a province-wide micro-plan quality rate either. The one figure that is an obligation is completing the assigned list, reported / assigned. Two shapes of one round are read: the district summary (`#UCs Planned` / `#UCs Assessed` are really **UCs assigned for MPQA** and **UCs reported** - the payload keeps them in that order and the dashboard labels them so) and the UC-level export (`u`, one row per assigned UC with its reported state and desk / field / over-all scores). The summary carries **counts only**, so every band share is re-computed and asserted against the portal's own printed percentages per district and on the Total row (0.006 tolerance) - a silent column change aborts instead of landing half-truths. The pair is reconciled both ways per district and on the totals: assigned = Yes + Partial, pass = over-all ≥90, needs improvement 70-89, serious = under 70 **plus** any reported row with no over-all %, which is how the portal bands a `Partial` row (seen on TANK/SARANGZOONA); that rule is asserted, not assumed, and a same-date pair that fails to reconcile aborts the run. The UC export's per-item columns are read but **never published**: its header lists 20 checklist questions over 17 score columns, so no item label can be tied to a column with certainty - only identity, reported state and the three headline scores survive. The file has no campaign field: `camp` comes from `snd_scope()` and the district list is asserted to be exactly the SND districts. The UC partner is chosen by export date (nearest mtime to the summary), so when no same-round UC file is in Downloads `u` is simply absent and the drill-down card hides itself. Newest mtime wins, ties broken by name - the portal re-saves one table twice (`02-59-57` / `03-00-11` on 24-Oct). Other-round shapes in the family (2024-10-09 district-wise with per-item columns, 2024-10-14 and 2025-12-12 UC-wise) are refused rather than blended. Registered 24-Oct-2026; relabelled for the sampling semantics 25-Oct-2026 by `_refresh/patch_mpqa_framing.py`, which is a chained patch over the MPQA UI and SITREP blocks - un-apply the three modules in reverse order. |
| `hra` | `HRA` | `*HRA*.xlsx` in `C:\Users\HD\Downloads` (one workbook per division, plus the province-wide `KP HRA UC Level (2).xlsx`) | `UC Level HRA Template*` / `HRA *` | **The EOC's own high-risk analysis at UC level** - the portal's scoring criteria, adopted as the way to pinpoint high-risk UCs and roll them up to districts for supportive supervision in the upcoming campaign. Model read off the template's own formulas, not assumed: 27 indicators in 4 scored blocks (geographic terrain and security access 4, epidemiology and surveillance 11, SIA operations 7, EPI-PEI synergy 5), each scored 0-3, plus descriptive columns with no score (drainage UC, terrain). `achieved` = the four block subtotals; `possible` = the column headed **"Total score"**, which is a **maximum and not a score** - its own formula adds a fixed 12 (geography) and 15 (EPI) to `3 × COUNT` or `3 × COUNTA` over the exact cells it names; `pct` = achieved/possible; band = >79% Low Risk, <60% High Risk, else Medium, decided by exact integer cross-multiplication so an on-boundary row is Medium. The epi and SIA blocks hold if-applicable-else-blank indicators, so the maximum **shrinks with the blanks** and two UCs with the same failures can carry different percentages. Both the counted cell list and the counting function come from the formula because neither is uniform: province and most division files use `COUNT` over the raw columns, Mardan uses `COUNTA`, and Hangu divides its epi percentage by the *score* columns while the maximum counts the *raw* ones - where the two disagree the band follows the maximum (the column the sheet's own Risk formula divides by) and the rows are counted in `lg` as `splitrule`. **Direction is inverted** against the dashboard's own combined UC risk score (here a HIGH percentage means LOW risk), so the two axes are never blended and HRA keeps its own Low/Medium/High names; the template's `Rank` is computed over a fixed range that does not match the rows present, so it is not published either. A sheet only enters the payload if its overall percentage is four-subtotals-over-its-own-maximum - `HRA SW Lower.xlsx [HRA 2026]` prints `=maximum*100/113` with fixed block maxima, i.e. an earlier draft of the criteria card, and is skipped and named rather than blended onto a different scale. Columns are found by header text, never position (Abbottabad ships an extra Tehsil column, Bannu an extra `Remarks`), and **`Remarks` is dropped** - free text never reaches a public payload; no person-identifying field exists in this template. Per row, aborting on drift: block subtotal = sum of its non-blank scores, overall pct = achieved/possible, and where the row still carries live formulas the printed maximum = what the Total-score formula's own addends compute; UC code 8 digits and unique per sheet, aggregates numeric, Risk label in the known vocabulary, district spelling resolvable (ALIAS covers ABBOTTABAD, BATTAGRAM, LAKKIMARWT, LAKKI MARWAT, NORTH WAZIRISTAN). A score is blank or an integer 0-3: a text cell there (`Q1`, `,`, `13%`) is read as no score the way SUM/COUNT would and counted, and a number outside the card **excludes that row and names it** (two Abbottabad rows hold 13 and 23 in a score column, which is why their own percentage prints over 100%). **Two-tier provenance:** 1,382 of the 1,418 province rows carry their aggregate columns as pasted values, not formulas, so a block percentage printing over 100%, a Risk label left behind by an earlier state, a pasted maximum that no longer counts its own cells and split-rule rows are all counted in `lg` (7 counters, `LAGK` order: rows read, pasted, stale display, stale maxima, text scores, off-scale rows excluded, split rule), printed on stdout and recomputed from each row's own inputs - **never published as printed**. Files merge newest-first by 8-digit UC code and every row carries its own vintage index: the 26-Oct-2026 Mardan Division round replaces the March province-wide rows for its 132 UCs while the rest of the province keeps 26-Mar-2026, so there is no single as-of date and the per-division Mar-2026 workbooks are superseded, not added. The join to `const ZD` is asserted ≥95% (97.95%, 1,389 of 1,418). Current payload (25-Nov-2026, 288,047 chars): the compiled workbook's **Sep-2026** sheet, **783 Low / 517 Medium / 71 High / 31 Excluded** over 1,402 UCs in 37 districts, with the **May-2026** round carried beside it (931 Low / 397 Medium / 87 High over 1,415 UCs in 36 districts). **25-Nov-2026 - the compiled two-round workbook.** The newest download is `HRA compiled.xlsx`, whose dated sheets `May26` and `Sep26` are the province compilation; two or more dated template sheets in one workbook is what tells it apart, and the extractor reads it before the newest-first division merge, so the division files are still read to confirm their UCs and then superseded by name - never blended. `Sep26` is the final, cleaned September return the owner named: 37 districts (BAR SWAT now present, 28 UCs), 1,381 of 1,402 codes joined to `const ZD` (98.50%). An **Excluded** row earns marks in a block beyond that block's own maximum, or carries `possible<=0`, so no percentage can be read from it: it keeps band 3 in the payload, is counted in `n`, and is kept out of every share, average and the marks ratio. 27 rows are over-max and the sheet itself labels 4 as `Exclude` - the two rules agree - and all 31 sit in Mansehra (27) and Khyber (4). 390 Sep rows print a block percentage or Risk label that disagrees with their own arithmetic, and 11 an overall percentage; every one is recomputed and none is published as printed. `May26` is published in the top-level `may` block as a second round, not a second vintage: `v` stays a single date and the two rounds are never merged, which is what the HRA card's movement read compares. Route: `python _refresh/extract_hra.py --out _refresh/out/hra.json`; `const HRA` is embedded in the master and registered in `auto`, so `refresh.py status` watches it and `run --only hra` is drivable. Registered 26-Oct-2026 master-only; `_refresh/push_master.py` carried it and the `hrd` UI into all four variants at 27-Oct-2026 03:00, which cleared the `payload_span` abort on `preview.html` / `public/index.html` / the internal build - the same passage `mtm` and `sta` went through (see those rows). The pane is applied to the master by `_refresh/patch_hrd_ui.py`. |
| `nact` | `NACT` | `SNID*ACTIVITY*CALENDAR*.xlsx` in `C:\Users\HD\Downloads` | `Nov - 26 SNIDs` (Gantt grid) | SNID Nov-26 activity countdown calendar, rendered as the "Activity timeline" card on the Pre-campaign tab and summarised in the core-team briefing (planned window vs NEAP status per DPEC/AIC/training/microplan activity). Day numbers sit in row 2 (C..AC = Oct 5..31, AD..AS = Nov 1..16), activities 1-28 in rows 4..31, windows are cell fills: accent4 = main bars, FF00B0F0 = secondary, FFFF0000 = post-campaign review, accent2 = catch-up / LQAS-PCM days, accent6 = campaign week; white + orange = grid base / Sundays (asserted, so a layout change aborts). Grid notes ride along as activity notes. The B1 header supplies title/vaccine/dates; the campaign month is asserted against `auto.snd.config.start`, so a stale calendar cannot land after the scope moves to the next round. |
| `nrmp` | `NRMP` | `KP RMP*.xlsx` in `C:\Users\HD\Downloads` (+ `D:\AMAZON DATA`) | `Sheet1` (A1:Z39, two header rows) | **NID Dec-2026 resource micro-plan**, rendered on the "NID Dec-26 micro-plan" tab (campaign start **12-Dec-2026**, whole KP). 37 district rows, no total row in the file - every total on the page and in the Excel download is the province roll-up of those 37 rows: 159 tehsils, 1,402 UCs, **8,157,390** children, 28,676 mobile + 1,083 transit/school + 1,573 fixed teams (**31,332 vaccination teams**, plus 269 SMT teams = 31,601 resource teams), 7,313 AICs, 1,269 UCMOs, 3,323 CBV members, 905 CBV AICs, 185 vehicles, 552,000 ice packs. Columns are located by header prefix (`# of Tehsils`, `# of UCs`, `Target`, `Mobile Teams`, `Transit/School Teams`, `Fixed Teams`, `AICs`, `UCMOs`, `Driver for Female AIC/UCMO`, the `SMT*` block, `CBV Members`, `CBV AICs`, `District Campaign Facilitator`, `DDM Focal Persons`, `Data Entry Operators`, `DDM Tehsil Validator`, `Ice of Ice`, `Vehicle`), so a header drift aborts rather than shifts a column. The plan's single `KURRAM` row (76 UCs) is shown as `Kurram (Lower, Central & Upper)` and rolls up to KOHAT; every other district is mapped onto the embedded `EPIM` spelling and division, and an unmapped district aborts. The extract aborts on a non-numeric count cell or if the sheet does not hold exactly 37 district rows. 23-Nov-2026 workbook: `KP RMP Dec.xlsx`. |
| `nacd` | `NACD` | `*NIDs*ACTIVITY CALENDAR*.xlsx` / `*ACTIVITY CALENDAR*Dec*.xlsx` in `C:\Users\HD\Downloads` (+ `D:\AMAZON DATA`) | `NIDs Dec 2026` (Gantt grid) | **NID Dec-2026 activity countdown calendar**, rendered as the "Countdown calendar — NID Dec-2026" card under the micro-plan table on the NID Dec-26 tab. Same 28-activity template as `nact`, but the layout is read rather than assumed: month groups come from the row-1 merged headers (November cols C..N, December O..AS) and day numbers from row 2, and every merged fill range counts as one bar (campaign week Z22:AF22 = 12–18 Dec, communication I13:Y13 = 25 Nov–11 Dec, LQAS/PCM AD25:AJ25 = 16–22 Dec, retrieval AG27:AI27 = 19–21 Dec). A merge spanning rows (AM4:AM31, the Christmas holiday) is a column-wide note, not a bar. Fill kinds: FF00B0F0 scheduled, theme 7 main, FFFF0000 post-campaign review, theme 5 catch-up / LQAS-PCM, theme 9 campaign week (catch-up where the cell text says "Catch"). Asserted: 28 activities in 1..28 order, Sunday columns, and the campaign dates in B1 equal `auto.nacd.config.start` (12-Dec-2026). Joined to the live `NEPD` grid: the "Activity countdown - NID Dec-26 calendar vs the live NEAP grid" card on the Pre-campaign tab draws the same calendar and attaches a status chip to the four activities that map to a readiness column (`DEC_CALMAP`: activity 4 DPEC -> `dpec`, 6 AIC training -> `aic`, 7 microplan validation -> `mpv`, 14 team training -> `trn`), each reading "c of n districts at target" in the current division/district scope. With the 24-Nov-2026 return that is 2/36 for DPEC and 0/36 for the other three; a column nobody has filed reads 0/n, not blank. 23-Nov-2026 workbook: `Copy of NIDs December 2026 ACTIVITY CALENDAR.xlsx` - 28 activities, 33 bars, 19 Nov - 30 Dec, campaign 12-18 Dec, holiday note 25 Dec. |
| `ind` | `INDIC` | `Indicators*.csv` in `C:\Users\HD\Downloads` | (portal CSV export) | Campaign data pack on Campaigns → Campaign overview / Post-campaign. 85 campaigns (2017 → SNID May 2026), 75 792 UC rows, 1 873 UCs, 37 districts (incl. legacy `WAZIR-S`); district aggregates exist for all 85 campaigns, raw UC rows only for 2025+ (`ucmin`), and each of the five cards (Admin / ICM / Market survey / LQAS / PCM) has a district/UC toggle. Percent columns are recomputed from their count pairs; Same Day coverage and ICM Seen % are UC means. The export still ends at SNID May 2026 — the Sept-2026 admin round is supplied by `inda`. |
| `inda` | `INDA` | `cov_SNID Sept*.xls` in `C:\Users\HD\Downloads\ZD_Dashboard\_portal` | (HTML table, first sheet) | Admin coverage and missed children for **SNID Sept 2026**, merged into the data pack's Admin picker only (the compiled `INDIC` export has no Sept rows; the other four tables stay at May-2026). 1 402 UC rows, 37 districts incl. BAR SWAT (28 UCs missing from `INDIC`, appended). Values come from the same UC-wise coverage workbook as the Missed children tab: Administrative Target ← household target, Total Adm Covered / Adm HH Coverage ← HH children vaccinated, Adm Rec NA / Refusal ← record NA / record refusal, Adm Recorded Missed ← record total, Adm Still NA / Refusal / Missed ← still NA / still refusal / still total, Admin Zero Dose ← ZD reported, Reported AFP ← AFP. The portal's "Total Adm Covered" is not derivable from the workbook, so for Sept it equals the total children vaccinated (same definition as the Missed children tab); MP target, same-day coverage, guest, HRMP-mobile and school stay blank. The same portal round arrives in two shapes under one name (the UC-wise table and a district-wise roll-up of Province/Division/District plus one measure column, both `.xls`), so `extract_inda.py` probes headers newest-first, names every skip on stdout and uses the newest file that carries UC rows; `refresh.py run` then records the file it actually read, not the newest match on disk. The 26-Oct-2026 roll-up is provably a cut of the same data, not a revision: its zero-dose reported column equals this payload's own district sums for the Bannu and D.I. Khan divisions (4 205 / 4 555 / 492 / 5 284 / 967 / 572 / 290 = 16 365 of the province's 62 128). Drop a new export in `Downloads` or the legacy `_portal` and run `--only inda`. |
| `cin` | `CIN` | `Khyber Pakhtunkhwa District and UCs Wise Campaign Indicators.xlsx` in `C:\Users\HD\Downloads` | `District Wise`, `UC Wise` | **Campaign indicators at one plate** - the "Campaign indicators" tab under Campaigns (`data-tab="cind"`, with a chip on the Campaign overview hub). The workbook the data cell pre-filled carries four 2026 rounds on each tab; three of them are the dashboard's own data re-cut, and that is proved before anything is emitted: Feb/Apr/May 2026 reproduce `INDIC` row for row at both grains and the Sept district admin block reproduces `INDA` on six columns, 17 415 values checked (UC rows on Administrative Target 1 418/1 418, 1 417/1 418, 928/928). So only **SNID Sept 2026** is stored: 37 districts, 1 402 UC rows, 18 columns (the workbook's 17 plus `LQAS Total Missed`, whose values come from the E-LQAS lot export rather than the sheet; the workbook's own `ICM Total Missed` heading ships with no district values and a UC column that repeats Team No Visit, and is filled as below), `-1` = not reported. Every earlier round merges from `INDIC` at render time into the same 18 columns, deriving that total from the reasons the round records (Still Leftover = Adm Still Missed − Still NA − Still Refusal, which reproduces the workbook), so the plate and the data pack cannot disagree and no second copy of 86 campaigns enters the page. Units differ per block and are declared then proved: Feb/Apr/May percentages are fractions on both tabs, Sept district is already percent, Sept UC SM% is percent while ICM%/LQAS% are fractions. Labels are the sheet's own except where the sheet names nothing: its LQAS block is headed bare `Pass` / `Intermediate` / `Fail`, so those three print as `LQAS Pass` / `LQAS Intermediate` / `LQAS Fail` (and `LQAS_NT` / `LQAS_TVBMC` lose the underscore) - a display map only, since `CIN.k` keeps the source labels as the join keys into `INDIC`. The tabs do not carry the same 17 indicators - the district tab has no ICM Total Missed, the UC tab no ICM TVBCM - so a row keeps `-1` where its tab stops and the page leaves a column out only when nothing in the selection reports it, naming it in the caption; multi-campaign selections add a Campaign column and keep one row per campaign, because counts are never summed across rounds. 975 UC rows are counted and skipped from the cross-check because the workbook groups by district+UC name while the portal keeps the tehsil split (Bannu's two AMANDI UCs sum into one workbook row), and six Lakki Marwat UCs missing from the Sept summary report keep the workbook's row with only their admin columns uncross-checked. Sept covers 37 districts - the coverage report has no old Wazir-S district, only Lower and Upper. Route: `python _refresh/extract_cin.py` -> `_refresh/out/cin.json` (94 033 chars), then `python _refresh/patch_campaign_indicators.py` (master only, aborts if run twice), then `python _refresh/patch_cin_lqtm.py` for the LQAS Total Missed column and the SNID Nov 2026 relabel (it asserts the pre-insert 17-column shape, so a second run fails loudly instead of inserting a duplicate). **ICM Total Missed (16-Nov-2026):** the sheet's district tab has no such block and its UC `Total Missed` column repeats Team No Visit in all 1 402 rows (province 1 092), so `python _refresh/patch_cin_icm_total.py` takes the district grain from `PKX.icm`'s SNID Sept 2026 entry - 22 396 = 1 069 team did not visit + 1 879 team missed the child + 17 658 away + 1 790 refused, the sum asserted per district and on the total - and sets every UC row to -1, so the plate drops the column at UC grain and its caption says the source column is duplicated rather than the sample being empty. SNID Nov 2026 keeps its own `CINN` values (17 577), which already match `PKX.icm` row for row. Run it after the two patches above; it aborts if index 8 is not already headed `ICM Total Missed`. Two downloads carry the plate exactly as filtered: **CSV** (`cqCSV`) and a client-side **Excel** workbook built with the page's shared ExcelJS helpers (`xlLib` / `xlSheet`) - numbers stay numbers, percent columns take the `0.0"%"` format inferred from a marked copy of the header, and the page's own labels (`HH %of Total MP`, `SM % of Target`, `ICM Recall %`, whose sign sits mid-string) are written back over row 1 so the workbook reads like the screen; sheet names are `Campaign indicators` and `Campaign indicators UC detail`, and a library that fails to load falls back to the same rows as CSV rather than silently doing nothing. Verified 29-Oct-2026 by re-reading the produced workbook: 37 / 1 402 / 60 rows in the district, UC and two-campaign selections. **Scope and MPQA (29-Oct-2026).** Two cascading selects and a multi-UC picker sit above the plate - `#cinDiv`, `#cinDist` and the popover button `#cinUB` over `#cinUP` (`CINS.div` / `CINS.dist` / `CINS.ucs`, an array) - so a reader can cut the table and both downloads to one division, one district or any set of UCs. Division comes from `D2DV`, with two spellings it lacks mapped in `CINDV` (`WAZIR-S` → DIKHAN, `BAR SWAT` → MALAKAND); the district list narrows to the chosen division, and `cinRows` filters the scoped set that `cinGrid` then reuses, so the screen, the CSV and the Excel cannot disagree. The picker's list is built by `cinUCNames` from the UCs the *selected campaigns* actually carry rows for, so it narrows with the picker and never offers a UC with no row behind it; `#cinUB` stays disabled until a district is chosen. The popover reuses the campaign picker's idiom (`All 57` / `Clear`, one checkbox per UC labelled with its tehsil) and rebuilds its markup only when the district or the roster changes, so ticking a row leaves the list where it was and a second tick is not thrown away; the button reads `n UCs`, ticking any UC switches the plate to UC grain (`CINS.lvl='u'`), `All UCs` keeps that grain for the whole district, and `Clear` drops back to the district grain. The tick set clears when the division, the district or the Districts button changes it, a UC that leaves the roster is pruned on redraw, and a pre-2025 campaign (no `CINUCOK` rows) shows `No UC rows for this selection` with the picker disabled. `Reset` (`#cinRst`) returns the plate to SNID Sept 2026, every division and district, district grain and no UC - the default the tab opens on - and an empty campaign tick set falls back to that same default campaign instead of leaving the last single one. The scope rides in the download stem (`Campaign_indicators_SNID Sept 2026_HAZARA`, `..._HARIPUR`, `..._UC_HARIPUR_ALI KHAN`, `..._UC_BANNU_2 UCs`), with the district repeated only when it differs from the division; because the stem already names the crop, the plate now passes an empty suffix to `cqCSV` instead of the default `_slug()`, so a scoped CSV no longer ends `_All_districts` while an unscoped one still does (`cinSlug` returns `''` for any scope and `undefined` otherwise). MPQA is joined in per campaign from the `MPQAH` payload - 28 portal rounds, **SNID JAN 2022** to **SNID Nov 2026**, portal read 29-Oct-2026 with the Nov-26 round re-cut from the 30-Oct-2026 exports: the district grain adds assigned / reported / Pass 90+ / Needs improvement 70-89 / Serious issues (<70) from `MPQAH.r[round].d[name]`, the UC grain adds state (Reported / Partial / Not reported / Cancelled from planning), over-all % and band from `MPQAH.r[round].u[ucCode]`, thresholds `MPQAH.thr=[90,70]`. Each row reads its own campaign's round, so a multi-campaign table carries one round per campaign instead of repeating one round on every row. The UC grain needs UC rows for the campaign, and the plate holds those for the 2025-26 rounds only (`CINUCOK`), so a pre-2025 campaign shows MPQA at the district grain alone - the round is in the payload, there is no UC row to hang it on. The two portal formats split at Sept-2026 - **MPQA (NEW)** `/analysis/mpqa/` for Sept-2026 onward, **MPQA (OLD)** `/analysis/microplanqualityassessment/` for May-2026 and earlier - and only the nine identity/score columns both carry are published, because the item columns differ between the formats (17 in the NEW UC export, 21 in the OLD one) and no item label can be tied to a column with certainty. It is a targeted sample, never a coverage target (Nov-26: 27 districts / 402 assigned UCs, 399 reported by 30-Oct-2026; Sept-26: 36 / 277), so a district or UC outside that round's sample prints `–` (never 0), a campaign with no round (NID FEB 2024, OBR JUL 2024, SNID APR 2024, SNID NOV (OBR) 2023, SNID JUN 2023 (OBR)-1, SNID AUG (OBR) 23 and NID AUG 2022 among them, plus everything before SNID JAN 2022) drops the columns and says so in the caption, and the caption names which of the two reasons applies when a campaign does have a round but a column still drops - no row in this scope is in that round's assigned sample (Haripur), versus no campaign in the selection having a round at all - and `Cancelled from Planning` is carried as assigned-but-not-reported with its own state so the UC grain prints Cancelled instead of No. Route: `_refresh/cache/mpqa_hist_2026-10-30.json` (portal harvest; only the Nov-26 round re-cut from the 30-Oct Micro Plan Scoring district/UC pair, each round carrying its own `a`) -> `python _refresh/extract_mpqa_hist.py` -> `_refresh/out/mpqah.json` (193 786 chars); the extractor asserts per district that planned = UC rows, assessed = Yes + Partial, the three buckets = the district summary (a reported row with no over-all % bands into serious), that UC codes are unique and the district sets equal, and reproduces `const MPQA` row for row for Nov-26. **16-Nov-2026 re-read:** the owner's `Micro_Plan_Scoring__2026-11-16_11-5*.xls` pairs - district and UC grain for SNID Sept 2026 and for SNID May 2026 - were compared UC by UC with the embedded rounds: 260 of 277 assigned UCs reported in Sept and 178 of 214 in May, reported state and over-all % identical on every one, 0 differences, and the round totals unchanged (277/260/217/40/3 and 214/178/138/28/12). Nothing was re-injected. The pairs carry UC names, tehsils and desk/field scores, which `MPQAH` does not, but they list only **reported** UCs, so they cannot rebuild a full assigned sample (the 17 and 36 UCs never filed would vanish); the pre-campaign tab's 2026 round-history card therefore reads `MPQAH` and states that the re-read matched it. **NID APR 2026 / NID FEB 2026 (same day):** the `_12-11-*` quartet - UC exports `..._12-11-10.xls` (505 rows, APR) and `..._12-11-59.xls` (493, FEB) plus their district summaries `..._12-11-32.xls` / `..._12-11-51.xls` - was checked the same way: reported = Yes + Partial gives 476 of 505 in APR and 466 of 493 in FEB, the district summaries reproduce 409/50/17 and 385/58/23, and every reported UC's over-all % equals the embedded round (the only deltas are blank-vs-`-1` over-all on unreported UCs). Round totals unchanged. The history card now carries a `Round detail` picker that draws MPQAH.d for any 2026 round at district grain, with a pinned total row and its own CSV, so a closed round reads below the province total without a second copy of the payload. Registered in `sources.json → auto` on 29-Oct-2026; `const CIN` is embedded in the master only, so `run` / `inject` stay blocked on the missing span in the other three variants until `push_master.py` carries the block over - and that sync counts as publishing and needs the owner's word. |
| `ptp` | `PTP` | `PTP_Export_Coverage*.xls` in `C:\Users\HD\Downloads` + `C:\Users\HD\Dropbox\Joint Database\3. HRMP\Raw IDIMS FIles` | (tab-separated text, `.xls` name) | **Permanent Transit Points** tab: the IDIMS PTP coverage panel export, one row per post per reporting day. Current file `PTP_Export_Coverage (1).xls` (downloaded 24-Oct-2026; the portal restarts its `(n)` counter, so the newest number is not the newest file - `srcutil` picks by mtime across both roots): 263 027 rows read, 262 779 kept (139 tab-shifted rows with unreadable year/month, 106 rows with a valid year but Mth=0, 3 non-KP), 1 149 posts, 461 UCs, 37 district units, 2016-2026, payload 425 981 chars. `last_stamp()` reads the newest TimeStamp in the export itself (**22-Oct-2026**) and drops rows dated after it as source typos instead of re-dating them, so no month the export could not have received is offered in the UI. Aggregated to district x year, district x month and UC x year/month: `d[i][0..2]` are the district index, roster UC count and roster post count, `d[i][3]` the year cells and `d[i][4]` the month cells (311 and 2 929 of them) in the `k` column order - a month cell's `months` slot is always 1 because the cell IS one month. UC rows (`u[i]`, `uk` fields) carry the same two cell lists in `u[i][7]`/`u[i][8]` in the shorter `q` order (`posts, months, rows, zd, cbu`), so nothing may index them with `k`. A month cell is indexed `yearIndex*12 + (month-1)`, so months exist only inside a chosen year and no cross-year month figure is published: a post that filed in March 2024 and again in March 2025 is one post in each of those two cells, never one post for a "March" summed over the window. The extractor refuses to write unless every district-year's month cells add back to its year cell in every column, no month cell exceeds its year cell on posts or UCs, the UC cells add back to the district cells, every summed column ties to the kept-row count, and no post ID is reported under two districts. **Month/year missing-data audit** (the reason the export was re-pulled): `gap` lists the month slots up to `last` that carry no report anywhere in KP - 3 of the `gden`=130 slots so far, **Apr-2020, Jun-2020 and Jul-2020** - and `gden` counts slots that were due, so a missing month is the source's own hole, not a district that stopped filing. Those three columns are marked `*` in the grid header, read `-` for every district, are named in the grid caption, and their cells say so in the tooltip. Columns after `last` (Nov-2026, Dec-2026) are `due:false` and show `-` for the same reason: nothing was due yet. Thin-but-present months are left visible because a real 0 is the finding: 2016 Jan/Feb/Mar hold 4/1/3 posts, 2021 collapses to 46 reporting posts (4.0% of the roster) against 42.2% in 2023 and 16.2% in 2026, and the KP series across the window is 11.2, 13.7, 14.3, 21.0, 16.3, 4.0, 13.4, 42.2, 39.2, 30.7, 16.2%. **Reporting-coverage grid (`tPTc`)**: district x month, or district x year, one card on the PTP tab, and it is the answer to "we have no table for PTP coverage". A cell is the share of the district's whole-window listed PTPs that filed at least one daily report in that column - **coverage of the reporting channel, never coverage of children**, because the export's own `Coverage` columns are held out (below). The denominator is the roster, not that month's post list, because the panel lists a post once whatever the period: `0` means the district filed nothing in that month, `-` means not due / a source gap / before the district's first report, and the tooltip carries the last month with a report so a run of red at the right edge reads as a lapsed channel. Bands are >=75% green, 50-75% amber, >0 red, 0 dark red; rows sort weakest-first on average coverage; the pinned total row is district-unit breadth, not coverage, and the CSV exports both the reporting-post counts and the shares. Every table on the tab follows the Year -> month cascade: `ptpUCC()` gives UC cells per period (a UC that filed nothing is counted and named in the caption instead of drawn as a zero), and `tPTa` gained a **Refusals** column reading `no_of_refusals`, which the source only fills from `reft`=2026 (30 401 across 2026, 8 905 in Jun-2026) - periods before that render `-`, never a false 0. Held out of the payload deliberately: `PostName` / `PostLocation` (they name fixed checkpoints and this is a public site), and `Coverage`, `Coverage_under5/above5`, `OPVGiven/Used/Returned`, `VacRecvd`, `aav_cards` - in this export `Coverage` totals 53.4M against `ExpChildrenDay` 34.0M and exceeds it in 143 830 rows, the under5/above5 split is populated in only 3 997 rows (none before 2023), the Coverage/Exp median drifts from 3.71 in 2016 to 0.66 in 2026 so the field is not one thing over time, and `OPVGiven` reconciles to Used+Returned to within 0.005% i.e. vaccine issued to the post, not doses administered. No PTP coverage percentage is published anywhere until the report definition is confirmed with the owner (`hold` lists the withheld columns). Every summed column adds one row per post per reporting day, so zero-dose and cross-border figures are **counts of reports, not distinct children** - said so in the note, the KPI subtitles, the tooltips and every caption that leads with them. Posts are keyed on `Site_ID`, falling back to `ID`: from the 23-Oct-2026 export `ID` is a per-row id (263 024 rows, 263 024 ids) and the post number moved to `Site_ID` (1 150), while older exports have no `Site_ID` and their `ID` is that same post number - Site_IDs 805 and 782 are the 20-Apr-2025 export's IDs 805 and 782, same UC codes, same post names. District spellings match case-insensitively where unambiguous: this export writes `WAZIR-S LOWER` / `WAZIR-S UPPER` where the 2025 export wrote `WAZIR-S Lower`, and an exact match silently drops the 20 539 rows behind those two spellings. `KURRAM`, `CHITRAL` and `WAZIR-S` are kept as IDIMS reports them because the dashboard's EPI split cannot be recovered from them; Kohistan Palas is in the campaign and EPI data but has no PTP report at all. Triangulation joins campaign `ZD` and routine `EPI` **by UC code exactly as the cross-cutting pages do it**, so a blank OPV-3 means no EPI row carried that code, not zero doses given; `EMETA.per` is cumulative and cannot be narrowed to the selected PTP period. UC lists, the post-status chart and the roster post count are whole-window rosters inside the Division / District filter (a post or UC is listed once) and say so beside the period-filtered figures. **Refresh route:** `ptp` *is* registered in `sources.json -> auto` and `const PTP` sits in all four variants (the tab was synced on 23-Oct-2026), so `run --only ptp` is a valid swap target - but `state.json` has no `ptp` entry, so a run never skips it as unchanged and re-extracts it every time, and `run`/`inject` still abort at the identical-group assert while the master carries unsynced blocks (see the `mtm` row). Today the extractor is run by hand and the payload swapped into the master's `const PTP = {...}` line. Row detail carries no surveyor fields, unlike the nine `*_combined_*.csv` HRMP checklist exports in the same folder, which do (`surveyor_name`, designation, `Surveyor Email`, `teams_valid_cnic`, per-row latitude/longitude) and are not ingested. Two PTP presentations read this payload, both built client-side with PptxGenJS and both following the reporting-period selector: the main deck's `Permanent transit points (IDIMS)` pair (gated by the `px16` checkbox) and the standalone `PTP_Update_<area>_<date>.pptx` from `renderPTPDeck`/`ptpDeckData()`. They repeat the same three limits: reports and not distinct children, no coverage denominator while the held-out columns stay unconfirmed, and SNID Sept-26 covered is a same-round self-report. Whole-window wording stays inside what the payload can show - `agg()` leaves `rep`/`ucS` as roster counts when no year is selected, the lapse and thin-UC counts come from the year and month cells, and any count summed across years is quoted as distinct posts, never as a "March" figure. Also feeds the transit-point lapse and report-yield inputs of the combined UC risk score - see the `ptpm` row. |
| `ptpm` | `PTPM` | `PTPs-STPs_Monitoring_Checklist*.csv`, `PTPs-STPs_Spot_Survey_Checklist*.csv`, `PTPs-STPs_Logistic_Check_List*.csv` in `C:\Users\HD\Dropbox\Joint Database\3. HRMP\Raw IDIMS FIles` | CSV, one row per field visit | **HRMP field checks at the PTP posts** - the card under the reporting grid on the Permanent Transit Points tab. Three IDIMS forms (monitoring checklist, spot survey, logistics check) joined to the panel roster on `ptp_loc = Site_ID`, and keyed on the same district index and month slots as `PTP`, so the tab's year/month picker scopes both grids. **Pulled 21-Apr-2025**: monitoring covers 2024-08..2025-04 and the other two 2021-11..2025-04, while the panel runs to Oct-2026 - a later period is a dash with that form's span in its tooltip, never a zero, so 2026 reads empty here by design and not by omission. Monitoring months come from `date_conducted`; the spot and logistics exports carry no conduct date, so their months are entry months (310 monitoring rows were entered in a different month from the visit). Published columns are counts only: checklists, surveys, logistics checks, distinct panel posts reached, `teams_monitored`, `present_teams` and the export's own four under-5 columns (`sick_5`, `refused_5`, `ptp_missed_5`, `over_loading_5` - headed as the source heads them because the questionnaire wording does not travel with the file). `Posts ever checked` is a stored union per district plus `n.reached_any` (520 of 1,150 panel posts ever reached, 8 posts filed under two districts, so the district sum 528 is not the province union) and is blank in a period view. Held out of the payload and named in the caption: every person, email, designation, CNIC-derived field, free-text remark and per-row coordinate (public site); the answer fields the source stores as 1/2/3 with no legend (`shift`, `docs_avail`, `app_loc`, `post_identity`, `team_identity`, `security_pres`, `sup_visit`, `secu_assist1`, `site_type`, `incoming_type`); the eight team-attribute columns that mirror one answer across themselves in 99.2-99.8% of rows; `total_team` and `transit_teams` (202 and 141 in single rows); the `up_to_10`/`*_fm` family (233 rows, all `site_type` 9) beside the `up_to_5`/`nofm_5` family (19,986 rows, all `site_type` 1) - two survey designs in one table that must not be blended; and the 15 logistics item families, whose abbreviations are undefined and whose `available` exceeds `total` in 846 family rows. Nothing on this card is a coverage measure and no coverage percentage is derived from it; the panel's own `Coverage`/OPV columns remain held out pending the owner's definition (#156). The extractor aborts unless each source's month cells add back to its year cells and to its kept-row count, no month cell exceeds its year cell on any column, every read row is kept or dropped under a named reason, and no post is monitored under two districts. **Folded into the combined UC risk score on 24-Oct-2026 (master only):** `ptpRiskSignals()` and `ptpRiskPut()` in `index.html` add three inputs - the share of months the panel posts filed for the UC (2 points under a tenth, 1 under a quarter, ceiling only where IDIMS lists posts), zero-dose children per 100 reports (1 point at 75+, only for UCs with 20+ reports and a rate under 500), and `ptp_missed_5` per 100 spot-survey checklists in the district (1 point at 20+, only where 100 or more surveys stand behind it). That last input is a count per 100 surveys and is never shown as a percentage: DIKHAN logs 526 children over 511 checklists, about one per survey, so a percentage would read 103%. Applied and reversed by `_refresh/patch_ptp_risk.py` (`--unpatch` restores the previous score byte for byte); the before/after movement is in `_focus/risk_movement.json` in the session directory. |
| `afpd` | `AFPD` | `AFP` (cases) + `AFPLAB` (stool specimens) as `.DBF` or Epi Info `.REC` in `C:\Users\HD\Downloads` | dBase III table or Epi Info REC, one row per case / per specimen; the newest file of each slot wins | EOC master AFP case database and polio lab database, KP only, onset years 2022-2026, typically a week fresher than the published weekly log (`survw`). Aggregates only - names and addresses never leave the DBF, and the public build additionally strips the exact onset day and EPID from `AFP` / `WPV`. Payload: `y` (province, 17 indicators listed in `k`), `dy` and `dm` (district x year indicators and monthly case counts), `d` (five 2026 headline counts per district), `zm` (2026 zero-dose AFP by district, dose bucket and month), `lab` (specimens, results, isolation shares, turnaround). Since 22-Oct-2026 also `mk` (ten indicators) and `mm` (those ten **per district, per year, per onset month**) - the Surveillance tab's year / month KPI filter reads `mm`, and the extractor aborts unless every district-month column sums back to `dm`, `dy` and the province `y` totals. **04-Nov-2026 REC cut.** The portal now exports both masters as Epi Info `.REC`; the reader takes either format (`.REC` = a field-definition block then fixed-width records wrapped every 78 bytes with a trailing `!`, dates DD/MM/YYYY normalised on read) and `sources.json` lists all four filenames, newest per slot. `AFP.REC` (25 336 rows, entered to 04-Nov-2026) gives 4 445 KP 2026 cases, 91 zero-dose, 7 WPV1, 291 pending; 2022-2025 reproduce the previous payload exactly, which identifies the same register. The master still carries the 7th confirmed case (onset 16-Oct) with a blank CLASS and blank dose fields, because the district has not closed the investigation; the extractor lists that EPID in `CONFIRMED` and counts it as CLASS 1 so the payload agrees with the WPV line list, aborting if the record is missing or ever classifies differently. The EPID never reaches the payload. The old payload's `nq` key (4 184, the previous DBF row count left behind when the 03-Nov count was bumped to 4 370) is gone; every percentage now divides by `n`. Refresh with `python _refresh/extract_afpd.py` then `python _refresh/refresh.py inject --const AFPD --from _refresh/out/afpd_rec.json`. |
| `mtm` | `MTM` | the six `*_combined_*.csv` HRMP exports in `C:\Users\HD\Dropbox\Joint Database\3. HRMP\Raw IDIMS FIles` (pulled together 21-Apr-2025, never re-pulled) | CSV, one row per record | **HRMP mobile and migrant teams** - the card under the search-team block on the Permanent Transit Points tab. Six forms in one payload: `Migrant_and_Mobile_Populations_Mapping_Form-174` (mapping records), `Nomads_immunization_team_activity_-130` / `Search_Team_Activity-157` / `Special_Biker_Teams__Coverage-178` (team activity and coverage) and `Monitoring_checklist_Nomads_immunization_team_-137` / `Search_Team_Monitoring_Checklist-158` (checklists). Aggregated to district x year and district x month on the same district index, year list and month-slot arithmetic as `PTP`, so the tab's one Year-then-month picker drives every grid; 34 district units, panel window 2016-2026, spans per form 2022-09..2025-04 (mapping 2024-08..2025-04, biker 2024-10..2025-04), so a 2026 period reads as a dash with that form's span in its tooltip and never a zero. Rows read then kept: mapping 114,954 -> 114,894 (33 districts, 1,050 district-UC pairs), nomad activity 16,414 -> 16,365 (9 districts), nomad checklists 4,729 -> 4,718 (11), search-team activity 15,300 -> 14,720 (5), search-team checklists and biker coverage in the same shape. Counts are one column per form, never one blended total, so a period view can say which form filed the rows it shows. Published: mapping records by household origin (`origin_country` 1 = Pakistan-origin, 2 = Afghan-origin - proved by `orgin_dist_pak` being blank in 31,694 of 31,694 Afghan-origin rows and filled in 83,206 of 83,207 Pakistan-origin ones), sessions planned against conducted, children missed as not-available or as a refusal, under-two zero-dose recorded, EPI cards issued, biker refusals and not-availables recorded against still open, and AFP / AEFI tallies. Team numbers repeat across districts (nomad 23 distinct province-wide against 63 once scoped to their district, biker 29 against 82), so team counts are district-scoped unions summed and the province figure is that sum - the export carries no province-wide team id. Every published month is the month the entry was made: only three of the six forms carry a separate activity date and those disagree with the entry month in 12.8% of search-team and 8% of biker rows. One mapping spelling is not on the KP district index (KOLAIPALAS, 2 rows) and is dropped under a named reason rather than guessed onto a district. Held out and named in the caption: every name, email, user id, designation, coordinate, free-text remark and settlement or area name (public site); every `target_*` / `coverage_*` / `un_recorded_*_coverage` column - the same field family the PTP panel holds out under the open IDIMS report-definition question, and in these exports coverage exceeds target in 4,245 of 103,143 search rows with one `target_ipv_1` at -3; the bare dose columns, empty in every live search-team row and, in the nomad form, sitting beside three mutually inconsistent OPV tallies (`vacc_opv` 203,129 against `opv_does1+2+3` 192,307 against `target_opv` 245,337); `no_of_families` / `no_of_child`, whose median is 3 but where 906 rows carry more than 100 children, up to 7,640 in one mapping record - a tail holding 20% of the province sum; and every integer answer code with no caption (`mmp_types`, `hrmp_type`, `riadmin`, `duration` max 100,000,000, `mob_pop_card_issued` max 3,134 in one session, `team_planned` 0/1/8 and the checklist item columns), four of which - `items_checked`, `data_Recording`, `vaccination`, `search_team` - are blank in every row of both checklists. A negative in a published count column voids that one cell and is counted rather than fatal or silently added: one Peshawar search row writes `session_conducted` -2, the visit happened, so the row and its other columns stand. The extractor aborts unless each form's month cells add back to its year cells and to its kept-row count, no cell exceeds its year cell, every read row is kept or dropped under a named reason, the origin split adds back to the mapping rows, the province sessions-conducted total does not exceed sessions-planned, the biker still-open tallies do not exceed their recorded columns, and the emitted cells hold nothing but numbers. **These two search-team forms are superseded in depth by `sta`** (below): the same IDsIMS forms, the 21-Apr-2025 CSV re-read inside the owner's 26-Oct-2026 workbook pull, where they grow from 14,720 to 26,698 kept activity rows. The two cards are cross-labelled and no figure is ever added across them. Route: `python _refresh/extract_mtm.py` -> `_refresh/out/mtm.json` (28,135 chars), card applied to the master by `python _refresh/patch_mtm_ui.py`. **Driven by `refresh.py run --only mtm` since 27-Oct-2026.** `const MTM` sits in all four variants (the 26-Oct-2026 14:43 sync carried the block to `preview.html`, `public/index.html` and the internal build) and `state.json` now has a `mtm` entry (28,135 chars, applied 27-Oct-2026), so `run` re-extracts and swaps every variant in one step, `status` reports the dataset up to date, and the faithfulness test in "Adding a dataset" (`run --only mtm --force --dry-run` coming back byte-identical) works - it does, both payloads regenerate identical today apart from the generation stamp. The card markup stays owned by `patch_mtm_ui.py`; only the payload moves on this route. `run` and `inject` still abort at the identical-group assert while a structural edit leaves the master differing from `preview`/`public`, so a new master-only block has to go over with `push_master.py` first - that sync counts as publishing and needs the owner's word. |
| `sta` | `STA` | `Search Team Activity Peshawar*.twbx` + `Search Team Monitoring Check *LIst*.twbx` in `C:\Users\HD\Dropbox\Joint Database\3. HRMP` (both re-pulled 26-Oct-2026; `status` tracks the newer of the pair, and the vintage the payload prints is the two workbooks' own file dates, never a constant - a hard-coded September made every October row read as activity filed after the pull) | the data embedded in the two Tableau workbooks | **HRMP search teams, read from the owner's own workbooks** - the card under the mobile-team block on the Permanent Transit Points tab, and the block that answers the target-vs-coverage question the transit-point panel still holds open (#156). Two IDIMS forms, the same ones `mtm` publishes from the April CSVs, in a later and deeper pull, and the vintage proof rides in the payload (`vint`) instead of being assumed: 15,281 of the 15,282 row ids in the April activity CSV also sit in the workbook, the 1 that does not is carried into these totals under its own id (`n.sact.carried`) rather than lost, and the workbook adds 11,978 rows filed since April; checklists share 6,001 of 6,001 ids, none missing, and add 5,009 newer rows. Two vintages of two forms, not two more forms - so nothing here is ever added to the card above it and the caption says so. Rows: 27,279 activity read -> 26,698 kept (562 archived under the source's own `is_archive` flag, 20 repeated `unique_id`) plus the 1 carried id; 11,011 checklist read -> 11,001 kept (9 archived, 1 repeated id). 8 district units carry search-team rows (Bannu, D.I. Khan, Lakki Marwat, Malakand, Peshawar, SW Mehsud Belt, SW Wazir Belt, Shangla) and activity reports sit in 5 of them; window 2016-2026 with both forms spanning 2023-09..2026-10 and no month hole in either (`gap` empty), so a dash is a district that did not file, never a source gap. Keyed on the same district index, year list and month-slot arithmetic as `PTP` / `PTPM` / `MTM`, so the tab's single Year-then-month picker scopes all four grids. **What the owner pointed at is here and it is not what the column names suggest:** the activity form has a dose column for every antigen in the ladder and every one of them is blank in all 27,279 workbook rows, so the measure the form actually carries is the target / coverage pair per antigen - 21 pairs (zero-dose, new-born, BCG, OPV 0-3, Penta 1-3, Pneumo 1-3, Rota 1-2, IPV 1-2, IPV booster, TD) published as children targeted, children covered and the rows that wrote a pair contradicting themselves, each pair keeping its own void count instead of those rows vanishing: 600 zero-dose, 1,378 OPV-3, 593 BCG voided rows. The ladder is district x year and never by month, because a target for a month the team did not work is exactly what the void rule exists to catch. `td` is withheld outright by a computed rule - a pair is refused when more than a fifth of the rows that recorded it contradicted themselves, and td sits at 33.6% (8,959 of the 26,696 that recorded it) where the worst column that is published manages 7.7%: the form fills td's coverage side and almost never its target side, so across the whole pull 18,938 covered were written against a target of 3 and, once the row rule has voided the contradictions, the pair would publish as 3 targeted against nothing covered. It renders as a labelled `Withheld` row carrying those four numbers, not as a silent absence. That is the answer for these two forms to the definition question the PTP panel holds open: the owner's workbook shows the family means targeted / covered / self-contradicting, so the pairs are published here while the PTP export's own `Coverage` columns stay held out - a divergence between two sources of one field family, named on both cards, not resolved by picking the prettier number. Every published month is the entry month: activity month and entry month differ in 4,150 rows, 1 row's activity date cannot be read, sessions conducted exceed sessions planned in 156, 4 `ipv_booster` cells are not a number, and covered-above-target runs per antigen (largest ipv_1 at 2,065) - all of it in `n.sact.dq` and said in the caption, while the checklist form disagrees with itself nowhere (`n.smon.dq` empty). Of the checklist's 32 item columns, 25 are answered by at least one row and published per district; 7 no row ever answered (`search_team`, `logistics`, `vaccination`, `cold_chain`, `team_assistant`, `data_recording`, `operational_modality`) are named in `inever` and never rendered as a 0. Team and UC counts are district-scoped unions summed (activity 56 team numbers / 96 UCs across districts against 24 / 95 distinct province-wide; checklist 55 / 93 against 26 / 92) because a team number repeats across districts and the export carries no province-wide team id. Spellings match the KP district index case-insensitively where unambiguous - `WAZIR-S LOWER` on this form is the panel's SW Wazir Belt - and a spelling that matches two districts aborts the build instead of picking one. The EPI comparison (`tri`) sets the two registers side by side over the 33 months both cover (2024-01 to 2026-09, from `const EPIM`, the facility EPI register): facility OPV-3 and BCG doses against the search team's covered sides plus the report count behind them, with the ratio published as **search-team OPV-3 per 100 facility doses** - two registers of the same districts, never a coverage percentage, and a figure above 100 per 100 aborts the build rather than being published. The team linkage (`lnk`) stays as counts - 236 activity team-months, 271 checklist team-months, 166 on both forms - because a district with 147 activity team-months and 121 matched is a different finding from one with a single checklist month and no activity at all, and one percentage would flatten both. Held out of the payload and named in the caption (`hold`, 9 groups): reporter names, the address they sign with, entry and update ids and the vaccinator / monitor / focal-person columns; position coordinates and their accuracy; every free-text note including why a row was archived; the reporting body and post columns; the bare dose columns blank in all 27,279 rows; `un_recorded_<antigen>_coverage` (a third number that reconciles with the pair in none of the rows checked); the ladder by month; `td`; the 7 never-answered checklist fields. The extractor aborts unless the district x year and district x month cells add back to the kept-row count in every published column, no month cell exceeds its year cell, every read row is kept or dropped under a named reason, each pair's three counts tie to the rows that recorded it, the ladder ties back to the pair counts, the item columns tie to `iyes` + `inever`, the linkage sums tie to `n.link`, and no district spelling is ambiguous. Rendered as one card (`cSTa`) with six period-aware tables (forms, districts, antigen ladder, checklist items, team linkage, EPI comparison), six CSV downloads and a caption that carries the vintage proof, the void counts and the withheld pair; it also corrects four claims the mobile-team caption makes about these two forms. Route: `python _refresh/extract_sta.py` -> `_refresh/out/sta.json` (94,367 chars), then `python _refresh/patch_sta_ui.py` (master only, `--unpatch` reverses byte for byte). **Driven by `refresh.py run --only sta` since 27-Oct-2026.** `const STA` sits in all four variants (the 26-Oct-2026 14:43 sync carried the block to `preview.html`, `public/index.html` and the internal build) and `state.json` now has a `sta` entry (94,367 chars, applied 27-Oct-2026), so `run` re-extracts and swaps every variant in one step, `status` reports the dataset up to date, and the faithfulness test in "Adding a dataset" (`run --only sta --force --dry-run` coming back byte-identical) works - it does, both payloads regenerate identical today apart from the generation stamp. The card markup stays owned by `patch_sta_ui.py`; only the payload moves on this route. `run` and `inject` still abort at the identical-group assert while a structural edit leaves the master differing from `preview`/`public`, so a new master-only block has to go over with `push_master.py` first - that sync counts as publishing and needs the owner's word. |
| `hrat` | `HRAT` | `*HRA*.xlsx` / `*HRA*.xls` in `D:\AMAZON DATA\HRA TEMPLATE` and `C:\Users\HD\Downloads` | `UC Level HRA Template` | **The compilation card itself, not a dataset** - the HRA button in the Campaigns nav reproduces the UC-level High Risk Assessment sheet the divisions fill after every campaign, so staff can type it online, upload the sheet they already have, and download it back with the formulas alive. Column order, the row-1 block titles and merges, the header wording, the printed rules and the number formats are read from the owner's blank template (`HRA UC LEVEL TEMPLATE.xlsx`, which carries no formula by design); all 39 computed formulas come from the newest workbook that still carries all 39 live **and** holds at least one answer - `KP HRA UC Level (2).xlsx` today, because the blank card this page exports is skipped by name (it carries the formulas but nobody has typed an answer, and reading it would print 34,008 empty marks as a finding) and the Mardan Sep round is skipped too (28 of 39 - its eleven epidemiology scores are pasted values). Two restatements, both named on the page: `AJ`'s printed rule reads `AI>=10` against a percent column and is applied as `AI>=10%`, and the Rank anchor `$BR$3:$BR$38` is replaced by the rows present (the template's own anchor prints `#N/A` below row 38; the download writes the range over the rows it writes). The card's own `3*COUNT(...)` stays in the maximum: two of the three filled workbooks grade it with COUNT, and restating it as COUNTA moves Charsadda's AGRA from 79.17% Low to 76% Medium - so a blank scores 0 the way Excel does (1,060 marks over 473 rows sit on an empty cell in the source). Picker vocabulary is the one the divisions really type, not an invented list: `E` and `AK` Y/N, `M` and `BM` Yes/No (their formulas test the word `Yes`), `G` G1/G2/G3 plus the `G1/G2` and `G2/G3` the province sheet writes on two rows and its own IF already grades 1, `I` Green/COMVI/Red/Black, `BE` 1-4 - while `F` (Terrain) stays free text because no formula reads it and the divisions answer in their own words (Charsadda Yes/No down 131 rows, Mardan `Plain`). Import reads the 33 input columns back: a percent column holding a percent number (87) is divided by 100 because the formulas read fractions (181 such cells in the Charsadda sheet, and the log says the file itself shows 8,700%), a value outside its picker is kept and listed rather than rewritten, and the 39 computed cells are compared with the card's own formula with every disagreement named (Charsadda row 3: BH/BJ/BL 3 vs 2, BO 12 vs 9, BP 80% vs 60%, BR 79.17% vs 75%). Export writes either the blank card (roster in A-D for 1,417 councils, every score cell empty, 55,263 live formulas) or the filled sheet, and both are Excel-valid by construction: RANK.EQ is stored as `_xlfn.RANK.EQ` (written bare it opens as `#NAME?`, as the divisions' own files know), `fullCalcOnLoad` is set because formulas ship without cached results, and each answered column carries one list validation over its exact range (ExcelJS takes `formulae` - the per-cell form wrote 16 overlapping ranges with no list at all, so the pickers arrived empty). Nothing personal is read or written: the sheet is geography, UC code, ratios and scores. Route: `python _refresh/build_hrat.py` -> `_refresh/out/hrat.json`, then `python _refresh/patch_hrat_ui.py`, which embeds `const HRAT` and the card into the master (`--unpatch` reverses byte for byte, but only while its JS is unchanged - once edited, restore `_refresh/out/index_pre_hrat.html` and re-apply). Master-only so far: `push_master.py` has to carry it to the other three variants, and that sync counts as publishing and needs the owner's word. |
| `ucreg` | `UCREG` | `Admin Updated V*.xlsx` in `C:\Users\HD\Downloads` (+ `D:\AMAZON DATA`), `min_bytes` 5,000,000, `~$*` lock files excluded | `Master` (1 of the workbook's 19 tabs) | **UC administrative register** - the sixth hub: the province UC universe every other section is measured against, as the EOC itself classifies it. Current vintage `Admin Updated V4.xlsx` (asof 2026-12-14): **1,439 UCs** (codes unique), 37 districts, 7 divisions, **158 tehsil spellings over 159 district-tehsil pairs**, 1,393 distinct UC names. Columns are located by normalized header and the exact 25-column set is asserted, so a renamed or moved column aborts intake instead of silently re-mapping the payload. Four headers (`EV Sample Collection Site`, `ARCamp`, `Drainage  To Site`, `Composit Site`) are read only to prove the shape and are counted as dropped (`text_column_dropped…` = 41 / 59 / 107 / 41) - they hold site-name free text and never reach the payload; `UC Code2` is kept only as a drift check and disagrees with `UC Code` for the **3 Kolai-Palas UCs** (`37102001-02-03`, counted as `code2_differs`) whose downstream registers carry the other code. Everything published is a flag, a category index or an integer: COMNet 634 / non 805, tier 1-4 = 155 / 722 / 306 / 255 + 1 not stated, region North 544 / South 473 / Central 422, risk Outbreak 496 / Risk reduction 266 / Endemic 265 / Maintenance 384 / **Not categorized 28** (the source's own `#N/A`, kept so the bands add to 1,439), camp-in-UC 43 + entire-UC-camp 16, Afghan-bordering 51, corridor Northern 651 / Central 473 / Punjab 5 / GB 1, drainage 107, HRMP 42 Y + 63 N, hard-to-reach 105, CBV-status values on 155 UCs, Σ UC Target **7,299,498** (1,418 UCs), registered under-5 122,227 on only **59** populated rows. Blanks stay null and read as a dash, never 0 (`missing.id` 21, `missing.tg` 21, `missing.u5` 1,380); a boolean in an integer cell is rejected, not cast to 1; an unlisted category counts as `unmapped.<col>` and aborts. District is revalidated against the embedded `const EPI` register and district→division must agree with it. **Cross-section joins are computed in the page, never baked into the payload** - the other UC-grain payloads are already embedded, so the join follows each section's own refresh. Not read: the other 18 tabs, including `LeftOver` (3,192 rows x 83 columns, carries a `UserName` column). Route: `python _refresh/extract_ucreg.py` (`--self-test` proves the parser and the four rejection paths offline) -> `_refresh/out/ucreg.json`, then `python _refresh/patch_ucreg.py` (dry run by default, `--apply` writes the marked `UCREG MODULE PANE` / `UCREG MODULE SCRIPT` blocks into the master only). See the dated section below for the join figures and the two Afghan lists. |

District names in the scope workbook must exist in the dashboard's own `ZD` payload
(that is where divisions come from, so the global Division/District/Tehsil/UC filters keep
working). Unknown names abort the extract with the list; `--allow-unknown-districts`
overrides. `WAZIR-S LOWER/UPPER` casing is fixed via `config.rename`.

## MANUAL - login-gated portals, never auto-fetched

No script here reads your passwords, session cookies or browser sessions, and none of
these portals is ever requested over HTTP. You export the file (or use the in-dashboard
import); then the payload goes in with `inject`, which does the same asserts, stamp bump,
version note and publish as `run`:

```
python _refresh/refresh.py inject --const ZD --from C:\path\to\zd.json --publish
```

| id | const | portal | what to do |
| --- | --- | --- | --- |
| `zd` | `DATA`, `DORDER`, `NOTES`, `DHIST`, `RLOG`, `WMETA` | IDIMS / SMC Tracker | Drop the newest `Comparison_Report_YYYY-MM-DD.xlsx` into `D:\AMAZON DATA` **and** `C:\Users\HD\Downloads`, then harvest from the legacy pipeline (below). |
| `dnov` | `DNOV` | IDIMS comparison report (UC level) | **Current source (01-Dec-2026):** `C:\Users\HD\Downloads\Comparison_Report_2026-12-01 (1).xlsx` - the same UC-grain comparison report as `zd`, this time for **SNID Nov 2026**. Route: `python _refresh/patch_zdnov01.py` (no generic inject yet; it rebuilds `DNOV` from the workbook with asserts against the report's own Grand Total, against the `DATA` UC set and against district/tehsil identity, so it aborts on a scope drift). 421 UCs across the same 9 districts as the Sept `DATA` view; row shape `[uc code, ZD reported, linelist entered, covered, still zero-dose, duplicates]` = 26 478 / 22 641 / 9 248 / 1 456 / 3. Covered and still-zero-dose are the **report's own columns**, so they are a 9-district figure, not the province-wide covered number (that column is still uncompiled in `ZD`/`NOVF`, whose `zcv` is 0). Rebuilding also flips `HZNOVRET.dig` to true, which turns on the Nov reading of the home digitization card, the `hzdStrip` digitized metric and the c3 deck zero-dose slide. **Superseded:** the 03-Nov-2026 file, which carried only reported/entered for the in-progress round. The Sept `DATA` layer is untouched - `DNOV` is a second, clearly-scoped view shown beside it on the Digitization tab and in the Nov campaign reading. **Do not** merge `DATA` and `DNOV` rows; they are two rounds on the same 421 UCs. |
| `zdlive` | `ZDLIVE` | IDIMS ZD linelist exports | **Current source (08-Dec-2026):** `C:\Users\HD\Downloads\ZD_Linelist_complete_20261208_095251.xlsx` and `C:\Users\HD\Downloads\ZD_Linelist_digitizedpluspersistent_20261208_095617.xlsx`. Read only `Campaign, District, Tehsil, UC, Vaccination Status, ZD Type` - the exports carry child-level PII, so nothing below UC grain is kept and no child row, name, CNIC or cell number enters the payload. The complete export gives 22,644 entered / 10,082 vaccinated in 376 UCs; the digitized-plus-persistent export adds 1,427 persistent children carried from SNID Sept-2026 (253 vaccinated), 24,071 / 10,335 in all. `ZDLIVE` exists to explain why the live ZD tracker's digitized total runs above the 01-Dec comparison report, which excludes persistent rows. Route: `python _refresh/patch_zdnov01.py` (asserts the two exports reproduce 22,644 + 1,427 and 10,082 + 253 before writing). **Superseded (15-Dec-2026 21:52 tracker re-read):** `ZDLIVE` is now restamped from the live SNID Nov-26 funnel cards, not from a linelist export - reported 26,478, 22,651 Nov line-list rows + 1,427 persistent = 24,078 digitized, 11,235 NEIR vaccinated (10,940 newly + 295 persistent), 2,400 reported children not digitized; the entered count moved 22,644 -> 22,651 between the two reads, so the 08-Dec figure is the export vintage and the page shows the tracker's. Route for a later swap: `_refresh/_patch_zdlive_1215e.py` (see the evening re-read section). |
| `zdcov` | `ZD` | IDIMS zero dose reported/covered | Update `D:\AMAZON DATA\ZERO DOSE REPORTED AND COVERED.xlsx` and/or the `_portal\cov_<campaign>.xls` overlays in the legacy folder, then harvest. Not produced by the Comparison Report. **Current source (23-Oct-2026, designated by the owner):** `C:\Users\HD\Downloads\ucneapreport261023053947.xls` - the portal's one-column UC-wise `ZERO DOSE COVERED` table, taken as SNID Sept-26's coverage measured against the recorded SNID Sept-26 reported counts. Route: `python _refresh/extract_zdcov.py --uc-covered <file> --out _refresh/out/zd_uc.json`, then `python _refresh/refresh.py inject --const ZD --from _refresh/out/zd_uc.json`, then `python _refresh/refresh.py run --only adv --force` because ADV joins `ZD`. 1 402 export rows joined to the 1 417 tracked UCs; 62 128 reported, 39 176 covered (63.1%), 93 explicit zeros, 323 UCs above their own recorded count (286 of them over 110%, banded `Verify (>110%)`), 15 tracked UCs absent from the export. **Superseded:** `C:\Users\HD\Downloads\summary_SNID Sept 2026_2026-10-23_052653.xls` - that campaign's own UC-wise summary coverage report, which carries both the "Zero Routine reported" (→ `rS`) and "Zero Dose Covered" (→ `cS`/`pS`/`bS`) count columns and gave 24 052 covered on the same 62 128 reported (the 22-Oct export gave 19 144). The two disagree UC by UC on 872 of the 975 UCs where the summary carries a figure, and the register column reproduces SNID May-26's per-UC covered on 836 of 921 UCs (its May-scope subtotal is May's 26 620 exactly), so on the evidence it reads as a carried-forward register rather than Sept-only round coverage; the owner directed that it stand as SNID Sept-26 coverage, so both totals are named and the divergence stated wherever the covered column leads. April and May keep the reconciled workbook columns, and the round after Sept (SNID Nov-26) has not run yet, so nothing here is confirmed by a later round. |
| `val` | `VAL`, `VCH`, `VUC`, `VCAMP` | SMC Tracker form 200 combined export | Save the combined CSV as `_portal\val_<campaign>.csv` in the legacy folder (one file per campaign - each file *replaces* every master row of the campaigns it contains), then harvest. **Never mirror these CSVs into this repo's `_portal/`** - it is published on Pages and they carry child-level PII. **Current source (07-Dec-2026):** `C:/Users/HD/Downloads/Zero_Dose_Coverage_Validation-200_combined_2026-12-07_13-39-35.csv` (38 columns, 793 child rows). The export is filed under `ActivityName` = "NID December 2026" (the round being filled), so the validated round is read from `PerviousActivityName`: 781 rows name "SNID Nov 2026" and 12 late rows name "SNID Sep 2026". Nov-26: 781 children / 113 forms / 96 UCs / 12 districts, 773 confirmed vaccinated (99.0%), entries 20-Nov to 07-Dec-2026. The 12 Sept rows postdate the 18-Nov export and merge UC by UC into SNID Sep-26, taking it to 3 303 children / 520 forms / 325 UCs / 26 districts. Published totals: `VAL` 1 849 UC x campaign rows / 3 077 forms / 21 709 children / 797 UCs / 37 districts, 97.2% confirmed vaccinated; `VCAMP` carries 8 campaigns, NID FEB 2026 to SNID Nov 2026. A future form-200 export adds its round on `PerviousActivityName`, never on `ActivityName`. `VCH` is **not every child**: it holds only the children with at least one issue (not vaccinated, no EPI report, not in the register, a suspected duplicate, or age 5+), 4 470 rows in the internal build (kept verbatim); the public build re-derives the same rule at 4 618 rows after the 07-Dec export. Route: the legacy pipeline rebuilds the internal page from the per-campaign `_portal\val_*.csv`, `harvest_val.py` reads that page, derives the public `VCH` by dropping `nm`/`fn` and blanking `cd`/`mo` (asserted against the live non-Nov rows before writing), then `push_master.py --rebase-internal`. **Disclosure:** the working 711-row `val_SNID_Sep_2026.csv` was overwritten by this combined file before it was archived; the 341 subset reproduces the previously published Sept rows exactly (proved by comparing the embedded `VAL`/`VCH` Sept rows against the prior commit), so nothing was lost and the Sept figures did not move. **Superseded (15-Dec-2026 23:08-23:09 form-200 exports):** the SNID Nov-26 block is restated from the post-round return - 1,814 children on 249 forms in 187 UCs and 16 districts, 1,801 confirmed (99.3%), entries 20-Nov to 15-Dec - *replacing* the 781-child 07-Dec block rather than merging into it, because the new read is a superset of it (proved by record-id set inclusion, so a merge would double count). 47 late SNID Sep-26 entries take that round to 3,350 on 530 forms (to 13-Dec) and 9 more land on KP Special Aug-Sep-3. Register now 1,945 rows / 3,224 forms / 22,798 children / 801 UCs / 37 districts, 97.3% confirmed; `VCH` 4,618 -> 4,828 public rows. Route: `python _refresh/_val_dec15.py` then `python _refresh/_patch_val_1215i.py --apply`. The 446 in-round Nov-26 self-validations and the 49 rows naming the live Dec-26 rounds are held out, and the duplicate test on the new rows is record-ID repetition only - see the day-4 / validation section below. |
| `epi` | `EPI`, `EPIYTD` | IDIMS facility-wise report | Export the **year-to-date** `Consolidated_Facility_Wise_Vaccination_of_Childern_and_Women*.xls` (period header `YYYY-MM - YYYY-MM` spanning several months, `Report Type: all_ucs`), then `python _refresh/extract_epi_ytd.py --out _refresh/out/epi_ytd.json --meta-out _refresh/out/epi_ytd.meta.json` and `refresh.py inject --const EPI --from ...` plus `--const EPIYTD --from ...`. The extractor keeps the embedded UC identity and the reviewed polio-UC mapping and only overwrites the numeric fields; it aborts on an unknown UC code, a name/district drift, a district-less row with doses, or a blank/negative dose cell - new UCs need polio matching first, and nothing is ever invented. Rows with a non-numeric `S No.` are the footer/total row (their values shift into `Uncode`), so that filter is load-bearing; 10 Chitral Upper tehsil rows carry district `0` with all-zero doses and are dropped. Each row carries the **19-dose panel** defined once in `_refresh/epi_ag.py` (BCG, OPV-0/1/2/3, Penta-1/2/3, PCV-1/2/3, IPV-1/2, Rota-1/2, MR-1/2, TCV, fully immunized); the eleven flagged *core* there are what the district and UC tables show plus whichever extra dose is clicked, and the UC CSV always holds all 19. The eleven core columns abort when a file lacks them; the other eight are optional, and a dose the export does not carry is stored as missing (rendered '-') and dropped from the aggregate - the extractor deletes antigen keys absent from the current file so last period's number can never be carried forward as if it were current. Deliberately not in the panel: HEP B (reported zero everywhere), DTP (404 doses in 36 UCs - not a routine EPI dose), the TT/PLW maternal block (a different denominator and a different programme), and the portal's own pre-computed `%` columns (recomputed here from doses ÷ target instead). `EPIYTD` is the small metadata const the labels read (`per`, `got`, `ucs`, `dists`, `matched`) - `EPER` in the page is its `per` with an en dash. UC-level `EPI` is YTD-only - `EMETA`/`EPIM` (AUTO above) come from the separate single-month archive and must never be derived from a YTD file, so a fresh YTD export leaves the monthly charts alone. The 22-Oct-2026 YTD file has a complete September, and since 28-Oct-2026 the archived Sep-2026 single-month export is complete too (103,339 BCG; the 65% part-report it replaced is gone, and the *part-report* captions no longer fire). The 2026 monthly exports re-add to this register per dose and per UC, which is what lets `EPIUC` cut 2026 into months. **Current (25-Nov-2026): `Consolidated_Facility_Wise_Vaccination_of_Childern_and_Women (48).xls`, period `2026-01 - 2026-10`, 1,459 UCs in 37 districts, 1,167 matched, 10 district-less all-zero rows dropped; BCG 984,909, Penta-1 983,116, Penta-3 911,499, MR-1 927,217, MR-2 769,766.** October's UC-wise month row is a part-report (52,469 of the district file's 98,985 Penta-1, 53%), so the download card keeps UC and Tehsil October switched off while `EPIM` already carries a complete October (100,728 BCG, from file 46). The UC year-to-date and the district-month archive differ by 22 BCG / 28 Penta-1 doses (about 0.002%), so the hint no longer claims the months add up exactly. The year-to-date labels moved Sep → Oct in all four variants (header, EPI section, year table, download card, workbook notes, brief and deck strings). |
| `epi_nov_part` | `EPIM` / `EMETA` (partial slice) | IDIMS single-month `Consolidated_Facility_Wise_Vaccination*.xls` for November 2026 in `C:\Users\HD\Downloads` | **One-off, owner-directed (01-Dec-2026): show November before the month is compiled.** `python _refresh/extract_epim_nov_part.py` reads the 01-Dec target-only export (70 BCG doses, 2 of 37 districts) and writes `_refresh/out/epim_nov_part.json` (2 rows) plus `.meta.json` (month entry + totals); `python _refresh/patch_epi_nov_part.py` appends the rows and the `prog` entry, the three amber banners, the picker label, the download/dropout/RCA-map gating and the `isProg`/`progInfo` helpers to all four variants, then records `state.json → epi_nov_part`. It never touches `EPI`/`EPIYTD`/`EPIUC`, so no November dose enters the year-to-date register or the UC download (there is no 2026-11 row in either). One-shot: re-run only from a clean tree after `git checkout --` of the six touched files (the same reverse-order discipline as the HRA modules). Retire it when the compiled November export arrives - run `--only epm --only epim` and delete the `prog`/`rep`/`nd` keys (see the `epm`/`epim` rows). |
| `epi_oct_uc` | `EPIM` / `EPIUC` (October column) | IDIMS single-month **UC-wise** `Consolidated_Facility_Wise_Vaccination_of_Childern_and_Women*.xls` for October 2026 in `C:\Users\HD\Downloads` | **One-off, owner-directed (01-Dec-2026): complete the October month at UC grain from the re-downloaded export** (the earlier 05-Nov-2026 October UC-wise export was a 53% part-report). `python _refresh/patch_epi_oct_uc.py` reads the single-month file (header `2026-10 - 2026-10`, 37 districts, 1,459 UCs, drops 10 all-zero Chitral Upper rows), guards the old totals (Penta-1 98,985 district / 52,469 UC), replaces only the 37 October `EPIM` rows and only `EPIUC`'s October column (sha1 of every other cell proven unchanged), asserts each district's UC sums equal its new `EPIM` row, updates `EPIUC.got`, and rewrites the prose captions/hints that called October a part-report. Because `EUCPART` is computed at load from `EPIM` vs the `EPIUC` sums, the part-report gate and the UC/Tehsil download switch clear automatically. Never touches `EPI`/`EPIYTD` or the November `prog` slice. Idempotent on its guards; re-run only from a clean tree. `_refresh/_verify_oct_uc.py` re-checks CRLF, the 3-file md5 group, the exact district/UC equality, the HEAD-vs-now cell diff (October only) and the inline JS with `node --check`. |
| `epidrop` | `EPIDROP` | IDIMS EPI dropouts report (district wise) | Export `Dropouts_Report*.xls`, then `python _refresh/extract_epi_drop.py --out _refresh/out/epi_drop.json` and `refresh.py inject --const EPIDROP --from ...`. District-level **published** dropout rates (Penta-1→MR-1, Penta-1→Penta-3, MR-1→MR-2, TT-1→TT-2, IPV-1→IPV-2; male/female/total, plus the KP total row). These are sex-split dose-cohort rates with no denominators, so they are rendered as their own labelled table and **never averaged into a division or blended with the coverage-derived dropout** the dashboard computes from UC doses - the two disagree materially on the Penta-1 pairs (KP 5% vs 7.2% Penta-1→Penta-3) and agree on MR/IPV. Negative rates are real (catch-up of older children) and are not clipped. District names map to polio codes through the embedded `EPI` rows; an unknown district aborts rather than fuzzy-matching. |
| `kpgeo` | `KPGEO` | no portal - boundary shapefiles on disk | `D:\AMAZON DATA\District Wise KP Shape File.shp` (37 district polygons) + `D:\extra tasks\KP UC Shapefile\...\PK_Admin4-KP_UCs_23OCt21.shp/.dbf` (1 414 UCs, 23-Oct-2021). Run `python _refresh/extract_kpgeo.py` for the report, then `--emit` and `refresh.py inject --const KPGEO --from _refresh/out/kpgeo.json`. **The district file carries no attribute table, so the names are not in the shapefile**: each polygon is labelled by a containment vote of the UCs inside it, joined through the dashboard's own `Ucode → EPI.c → district` mapping (1 152 of 1 414 UCs resolve; a polygon needs ≥5 resolved UCs and 75% agreement, and the extractor aborts unless the result is a strict 37↔37 bijection with no unresolved, duplicated or missing district). Rings are simplified with Douglas-Peucker at 0.0025° and emitted as projected integer paths, with hard asserts on max vertex deviation (≤0.004°) and area drift (≤2%); the 37 polygons total 101 545 km² against KP's ~102 344, which is what makes the labelling credible. The boundary file cannot separate **Swat from Bar Swat** or **Upper from Lower South Waziristan**, so where the portal reports one combined figure the extractor leaves the polygons distinct and the map shows the same number on both, labelled as combined rather than inventing a split. Geometry only - no people, no UC-level detail, and nothing about coverage. Rendered as the district map on the EPI Field monitoring tab. |
| `cq` | `CQ` | NEOC | Export to `_portal/camp_quality.json`, or use the NEOC import block on the Intra-campaign tab (writes `localStorage['kpNEOC.icm.v1']`, never the repo). **Campaign-day seed (02-Nov-2026):** the `adm`, `icm`/`op`/`sv` and `meta` sub-payloads for `NOV-26-1` come from the EOC portal district exports (`/whoapi/summaryreportedcoverage?compaignid=NOV-26-1`, `/icm/who_api_ICM` day 1, `/icm/supervisormonitoring`, `/icm/reports/2`), captured in `_refresh/nov26_day1_2026-11-02.json` and applied by `python _refresh/patch_nov26_day1.py`. A second read of the same day (exports stamped 10:33-10:43 on 02-Nov) is built by `build_nov26_refresh.py` into `_refresh/nov26_refresh_2026-11-02.json` and applied by `patch_nov26_refresh.py`: coverage **district 10:43** (`adm`; reconciled cell-for-cell with the **UC 10:43** export - 996 UCs, target 4,808,167, vaccinated 1,372,776, still missed 156,119), ICM **cluster 10:33** (`icm`; 2,996 clusters, 882 of 996 UCs reported, 6,013 missed, `op` recomputed for all 27), **team monitoring 10:35** (`NOCD.tv`, 19,092 forms over 27 districts) and **transit 10:37** (`NOCD.tr`, 665). The same refresh fills `ICMQ` with the Nov UC-level team (913 records) and AIC (643) rows, flagging AIC `vit` as not asked, and keeps the Nov supervisor checklist percentages in `NOCD.sp` and `CQ.icm.sv`. Two exports stamped 02-Nov but labelled **"SNID May 2026"** (team old format, fixed sites) were excluded, so SNID Nov fixed-site monitoring is still missing and prints "-" on the ops table. `CQ.pre` stays without a Nov entry, so it reads as not-yet-reported until the round closes; Nov-26's LQAS lots arrived on 12-Nov-2026 and come through the `lqas` entry. |
| `mism` | `MIS`, `MISM` | EOC dashboard coverage export | One `_portal/cov_<campaign>.xls` per campaign (the `.xls` is really an HTML table), then harvest. Not derived from the `val_*.csv` validation exports. **Current source (23-Oct-2026):** Apr-26 and May-26 still come from the newest `Downloads` exports, Sept-26 from `C:\Users\HD\Downloads\summary_SNID Sept 2026_2026-10-23_052653.xls` - 3 719 UC-per-campaign rows in total (Sept 1 402, May 928, Apr 1 389). The 23-Oct Sept re-export left every MIS value unchanged (Sept vaccinated 6 235 824, still missed 121 677); it only revised the zero-dose covered column, which `zdcov` owns. |
| `surv` | `SURVM`, `AFP` | EOC surveillance / AFP line-list | Refresh `_portal/surv_district.json`, `afp_last.json`, `polio_cases.json`. |
| `survw` | `SURVW` | `Surv. Weekly Updates Log*.xlsx` + `LineList-*.xlsx` in `C:\Users\HD\Downloads` | Official WHO AFP surveillance indicators (stool adequacy, notification <7d, investigation <48h, NP-AFP / true-AFP / GBS rates, EV / SL isolation, residual weakness, EV+SL) 2012–2026 per district + division roll-ups, month-wise case detection 2019–2026, district pendency, and the 2023–2026 AFP line list as aggregates only (dose buckets, adequate stool, notification/investigation flags, classification — **no names, addresses or EPID-level rows**; the public site never carries them). Rendered on the Surveillance tab (indicators table + monthly + OPV-dose charts) and the MSRM-format surveillance deck (KP or division). Weekly log quirks: the sheet dims are misdeclared so every read pins `min_col=1`; the Indicators sheet name has a trailing space; division rows sit *below* `Grand Total` and six share names with districts (`DIV:` prefix in the payload); 2026 columns end mid-year. The 2023 line-list sheet lacks the notification/investigation flags, so they are derived from the case dates. Line list class codes: 3 = discarded / NP-AFP, 1/2 = polio, blank = pending. 08-Nov-2026 vintage: `LineList-2023-2024-2025-2026 (1).xlsx`, line list to 28-Oct-2026, last EPID KP/32/26/185 — 2026 cases 4 445, zero-dose 91, pending 292, discarded 4 147; 2023–2025 unchanged (4 934 / 5 887 / 5 410), which is what identifies it as the same register. 23-Nov-2026 vintage: `Surv. Weekly Updates Log 18-Nov-2026.xlsx` and `LineList-2023-2024-2025-2026 (2).xlsx`; weekly log as at 18-Nov-2026 (NP-AFP 30.1, stool adequacy 86.6%, notified <7 d 82.0%, investigated <48 h 97.2%, weekly AS visits 92.6%, zero-report timeliness 92.9%, 36 districts + 6 division rows), pendency to 18-Nov-2026, line list to 12-Nov-2026, last EPID KP/30/26/602 — 2026 cases 4 733, 2023–2025 unchanged at 4 934 / 5 887 / 5 410. 02-Dec-2026 vintage: `Surv. Weekly Updates Log 2-Dec-2026.xlsx` as at 02-Dec-2026 (NP-AFP 30.4, stool adequacy 86.6%, notified <7 d 81.9%, investigated <48 h 97.2%, weekly AS visits 92.6%, zero-report timeliness 92.9%) with `LineList-2023-2024-2025-2026 (3).xlsx`, line list to 26-Nov-2026, last EPID KP/54/26/083 — 2026 cases 4 981. That export ships only the 2025 and 2026 sheets (2025 re-reads identically at 5 410), so the closed 2023/2024 aggregates are carried forward from the previous payload (`ll.cf` / `ll.cfsrc`) rather than zeroed; date strings now arrive with single-digit days (`2-Dec-2026`) and are zero-padded on ingest. The line-list 2026 count (4 981) and the `AFPD` master remain different registers and are not reconciled. |
| `wpv` | `WPV`, `WPVH`, `KSOC` (year rows), confirmed-register metadata | EOC portal > Surveillance > WPV line list, exported as `afp_cases_sampling (N).xls` in `C:\Users\HD\Downloads` (an HTML table despite the extension; read with `pandas.read_html`) | Hand-maintained case list of **confirmed** WPV1 cases, one row per child with district / tehsil / UC / UC code / sex / age / onset / district map point - no name, no address, no EPID in the public payloads (`WPV` carries no `ep`; only the internal build adds it, from the same export). `WPVH` is the year-on-year roll-up 2019-2026, `KSOC` the portal's "Key Social Characteristics" year rows, and confirmed-register metadata move together. AFP master (`AFPD`) and line-list classification keep their own source cutoffs; never top them up from the WPV register. **06-Nov-2026 vintage:** 7 KP cases in 2026 - `KP/34/26/159` MASTAK / BARA / KHYBER, onset 16-Oct-2026, male 7 m (adds the third Khyber case) and `KP/34/26/151` JANBAZ A, onset 16-Sep-2026, female 13 m; 177 cases since 2019; `AFPD.y.2026` `c1`/`cw` 6 -> 7 and `cp` 309 -> 308 (the Mastak child was already a pending AFP record, so the total is unchanged). `_refresh/patch_wpv7.py` records the master patch. The export's OPV-dose columns are blank on every row, so the new case is carried as **not** zero-dose until the doses are confirmed. On a publish, `push_master.py` regenerates the internal build from the master plus its own `WPV`/`AFP`/`VCH`, so the `ep` values in the internal copy must be brought forward by hand - adding a case to the master alone leaves that build's case list short while its cards read the new total. **07-Dec-2026 read (10th case):** the portal WPV line list read today adds BANNU / BANNU / DIRMA KHEL (UC `36101010`), male, 60 months, onset 13-Nov-2026, with RI 3 / IPV 2 / SIA 7 doses on record (case vaccination history supplied by the owner) - carried as not zero-dose; the map point comes from `UCPT['36101010']`. The register is now 10 cases in 4 districts and 180 entries since 2019 (`WMETA.n` 177 after its 3 unmatched). The `KSOC` 2026 row was re-read the same day from the portal's "Key Social Characteristics" table and already counts the case: 10 cases / 4 districts, male 4, female 6, <2 yr 7, zero routine dose 0, refusal 0, Pashto 10. Public `WPV` carries no `ep`; the internal build's new row has no EPID because no EPID was taken for this case.  **23-Dec-2026 owner technical summary:** Bajour / Salarzai / Tali, UC `33305049`, map point `[188.7, 207.5]`; female, 18 months, onset Dec-2026 (internal 05-Dec-2026), RI 3 / IPV 0 / SIA 7 under verification, not zero-dose. Source: owner attachment `13. Technical  Summary of Polio case (KP-33-26-162).docx`, not a fresh portal export. 11 KP cases across 5 districts; 181 historical rows, 178 matched after 3 unmatched. National total 13 is labelled Pakistan-wide. Genetic cluster A3A, 99.89% similarity to the Kunar/Dangam Afghanistan case cited in the summary; no travel history reported. `KSOC` age/sex/case/district totals include the new case; refusal and spoken language are unreported for it, so their known counts cover only 10 of 11 cases. `WMETA.ref` advances to 23-Dec-2026, ES stays through 30-Nov; `WPVAN` remains the 14-Dec source snapshot. The internal build receives only its private `WPV` row now; common markup/history await explicit variant-sync approval. |
| `afpuc` | `AFPUC` | EOC surveillance > AFP line list, four sheets | `LineList-2023-2024-2025-2026 (2).xlsx` in `C:\Users\HD\Downloads` (sheets `2023`/`2024`/`2025`/`2026 Line List`), then `python _refresh/extract_afpuc.py` and `python _refresh/patch_wpvprof.py` (idempotent: `--check`, `--dry-run`, `--unpatch`). One compact row per AFP case - UC code, district, tehsil, UC, onset, age, sex, stool adequacy, notification / investigation dates, doses and final class - and **no** NAME / ADDRESS / EPID / LABNO in the published payload (`load_data()` fails the patch if any of those strings appear). The 2026 sheet carries no OPV dose cell, so a case's doses stay blank rather than being read as zero. Feeds only the WPV1 case-profile picker on the Surveillance tab; the profile is rendered client-side from `AFPUC`, `CHD`, `ZD`, `LQR`/`LQM`, `PCM`, `EPI`/`EPIYTD` and `EPIUC`. **Current source:** as of 2026-11-12, 20 874 cases across 1 419 UCs; the same file is the 2026 denominator behind the picker's `This UC` / district / province counts. |
| `dprof` | `DPROF` | EOC dashboard | Refresh `_portal/dprofile.json`. |
| `neoc` | (none - localStorage) | NEOC | In-dashboard import only: paste the table, import a CSV/TSV/HTML export, or run the copied snippet in your own NEOC console. |
| `trig` | `TRIG` | EOC dashboard > Control Room Trigger Feedback (`https://www.eoc.gov.pk/trigger/feedback/`) | Read from the signed-in portal with **campaign NID DEC 2026, province KP, UC-wise view, all seven compliance triggers selected**. The **05-Nov-2026** read (Day 4 of the round) carries all three tables on the running round; the older caveat - that ICM and admin coverage print zeros before a round starts - no longer applies. **MPQA**: 53 need-improvement + 5 serious = 58 UCs, 58 feedbacked, 19 districts. **ICM**: 319 poorly-covered + 124 missed = 443 flags across **380 distinct UCs** (63 met both), 285 feedbacked (71 missed-area, 249 poorly-covered), 25 districts; the portal's two ICM results are separate triggers, so a snapshot row stores `[poorly, missed, distinct, feedback, both]` and `total` is the distinct count. **Admin coverage**: the page's own **<70% / >115%** threshold (outside 75-115% on Sept-26), 173 low + 45 high = 218 UCs, **no feedback field**, 20 districts. The other three compliance triggers (missed children covered, still NA, still refusal) had no feedback column and were not extracted until 17-Dec-2026, when the portal's own export showed all seven registers in one file and the payload grew to six tables; the NEAP table on the same page is still not read. Chitral Upper has no row on the page (the MPQA export holds it at 0 flags) and the extractor tolerates that. Save the tables to `_refresh/cache/trig_<date>.json` as `{src,asof,note,uc,tables:{mpqa,icm,admin,mcov,stillna,stillref}}` with per-district rows plus `tot` (three tables until 16-Dec, six since the 17-Dec export), then `python _refresh/extract_trig.py` and `refresh.py inject --const TRIG --from _refresh/out/trig.json`. The extractor aborts if a district row does not add up (`a+b==total`; `a+b-both==total` for ICM), feedback exceeds its total, `both` exceeds either flag column, the Total row disagrees with the column sums, a district repeats, or the MPQA table does not match the embedded `MPQA` payload district by district. The round is in progress, so the counts move as monitoring and feedback continue. Counts are UCs only - no child names, no feedback text, and no credentials are read or stored. |
| `mpqah` | `MPQAH` | EOC dashboard > Campaign > Pre Campaign: **MPQA (NEW)** `https://www.eoc.gov.pk/analysis/mpqa/` for Sept-2026 onward and **MPQA (OLD)** `https://www.eoc.gov.pk/analysis/microplanqualityassessment/` for May-2026 and earlier (Repeat MPQA NEW/OLD and MPQA Validation are different tables and are not read) | One harvest per batch, from the signed-in portal: POST `form.searchform` with `compaignid[]` per round, `province[]` KP, blank `district[]` for all, `dataview=3` for the UC table and `2` for the district summary, and save each round's two tables to `_refresh/cache/mpqa_hist_<date>.json` as `{asof,harvested,src:{new,old},rounds:{<round>:{d,u,a}}}` (`a` is that round's own as-of - a round re-cut from a later export carries the export's date, the rest keep the harvest date) (the 29-Oct-2026 harvest carries 28 rounds, **SNID JAN 2022** to **SNID Nov 2026**, from two passes over the portal - the 11 rounds the plate already showed, then every OLD-page round back to Jan-2022 that still has a table; seven plate rounds in that span are left unharvested and drop the MPQA columns - NID FEB 2024, SNID APR 2024, OBR JUL 2024, SNID NOV (OBR) 2023, SNID JUN 2023 (OBR)-1 and SNID AUG (OBR) 23 return an empty table, and NID AUG 2022 carries data but the portal files that month as SNID Aug 2022 Phase I (the name the ADV payload uses for the Aug-22 round), so it cannot be asserted to be the plate's NID row). The `mpqa_hist_2026-10-30.json` cache leaves those 27 rounds untouched and re-cuts only **NOV-26-1** from the 30-Oct Micro Plan Scoring district/UC pair (27 districts, 402 assigned UCs, 399 reported), so the plate's Nov-26 round and the pre-campaign `MPQA` card are the same cut; then `python _refresh/extract_mpqa_hist.py` (reads the newest cache file) and `refresh.py inject --const MPQAH --from _refresh/out/mpqah.json`. The extractor asserts, per round and district, that planned = UC rows, assessed = Yes + Partial, the three buckets = the portal's own district summary (a reported row with no over-all % bands into serious), UC codes unique and the district sets equal, that the round label exists in `INDIC` (Nov-26 is the one exemption, cross-checked row for row against the embedded `MPQA` instead); it aborts rather than publish a half-reconciled round. Only the nine identity/score columns both formats carry are published - the item columns differ (17 in the NEW UC export, 21 in the OLD one) and the export's header lists 20 checklist questions over its score columns, so no item label can be tied to a column with certainty. Counts only: the district summary's printed percentages are recomputed from them and asserted back against the portal's (0.006 tolerance). `MPQA` stays the single Nov-26 round the Pre-campaign card, the home trigger popover and `extract_trig.py` read; `MPQAH` is what the Campaign indicators plate joins, one round per campaign row. Cache rebuild, not a Downloads pickup - `refresh.py run` cannot find it, so a harvest ends with the extractor and `inject` by hand. |
| `dqa` | `DQA` | EOC dashboard > Campaign > Post Campaign: DQA (`https://www.eoc.gov.pk/analysis/dqareport/`) | Reported-form data quality: how far the team tally sheet, Form 2A, the district Form 2B, the DEOC's copy and the IDIMS entry agree. Two grains of intake, deliberately kept apart in `DQA.read`: **DEC-26-1** from the pair of portal score exports (`icm_zero_zero_2026-12-26_10-39-14.xls` = UC grain, `icm_zero_zero_2026-12-26_10-39-21.xls` = district grain, both HTML tables), and **NOV-26-1 / SEP-26-1** harvested from the same-day `/analysis/dqareport/` page read into `_refresh/dqa_harvest_1226.json` - the two older rounds had no export on disk, and the page still lists them, so they were read, not re-exported. Route: `python _refresh/extract_dqa.py` (writes `_refresh/out/dqa.json`, reconciling the UC rows into the district rows before anything is written), then `python _refresh/_patch_1226_dqa.py`, which installs the const, the markup, the renderer and the deck source row and proves every new element id occurs exactly once and that the payload round-trips. It is a single const, so `refresh.py run` cannot drive it and `inject` is the only generic step available; the dataset is registered as `manual.dqa`. **Shape:** `u` rows `[round, district, tehsil, UC, UC code, block1..block4, overall]` (56 rows over 3 rounds), `d` rows `[round, district, UCs, n0..n3, p0..p3]` (25), `rounds` carries each round's own per-item count, UC and district totals and intake kind. Band cuts are the portal's own (`dqaBand`: 100 / 95-<100 / 90-<95 / <90 → Excellent / Satisfactory / Need improvement / Poor-flagged) and the district band counts are proved to reconcile with the UC rows at full scope - DEC-26-1 24 UCs in 12 districts banding 2 / 9 / 4 / 9, NOV-26-1 20 in 9 at 0 / 8 / 7 / 5, SEP-26-1 12 in 4 at 1 / 6 / 5 / 0 - so the district table is a roll-up, never a re-score. **What stays out:** the 14 per-item accuracy percentages behind each of the four blocks (56 cells per UC) are excluded on purpose, because the portal publishes no item-level audit trail a reader could cross-check; and the overall score is the portal's weighted figure - **not** the mean of the four blocks - so it is printed exactly as reported. A dash means no score was returned for that block, never a zero (SEP-26-1 carries the overall only). `noqa` names the portal rounds that returned no DQA for KP (DEC-26-2, SP-26-59/62/64) and `outofscope` the two outside KP on that page (SP-26-60/61), so an absent round is visible rather than implied. No child-level field is read: the exports are aggregate score tables, and nothing below UC grain is kept. The card sits on Monitoring analysis sub-view **b** and is called from the end of `renderPCM`, so the shared Division / District / Tehsil / UC scope bar drives it; `DQA.asof` is the read date, not a portal update date. |
| `watch` | *(no const - derived at run time)* | none, by design | The polio watch list has **no payload and no intake**. `watchCalc()` scores every UC of `ZD` from `WPVH`, `ESD`, `riskAll()`, `misUC()`, `ptpRiskSignals()` and `window.SBC` in the browser, so it refreshes whenever those datasets do and can never drift out of date on its own. It is deliberately **not** in `sources.json`: there is no file to drop, and `status` reporting a stale source for it would be false. A UC scoring 0 therefore means "none of the six checks flagged it", never "no data was read for it" - the `nq/6` column is what separates the two. Method, weights and the 23-Dec-2026 rework are in *Polio watch list re-scored on four evidence domains* below. |
| `lqas` | `LQR`, `LQM` | EOC dashboard > post-campaign LQAS, UC-wise and district summary exports | Download **both** grains of a round into `C:\Users\HD\Downloads`: the UC sheet (`lqas_<date>_<time>.xls`, a header that carries a `UC` column) and its district sibling from the same session (header district-only). Run `python _refresh/extract_lqas.py`, then `refresh.py inject --const LQR --from _refresh/out/lqr.json` and `--const LQM --from _refresh/out/lqm.json` - lots and campaigns are two payloads, so `run` cannot drive them. The `.xls` files are HTML tables: the extractor parses `<tr>/<td>` with `html.unescape`, not `xlrd`/`read_html`. The UC sheet's header is two rows (8 row-spanned identity columns, then the label row at offset 8) and the district summary's is three, so both parsers index from the label row. Before anything is written the two grains must reconcile **lot for lot** - per district lots / pass / intermediate / fail, all seven missed-child reasons and the grand total - every UC row's reasons must re-add to its own Grand Total, the exported Grand Total row must re-add, each row must hold exactly one lot, and the export must carry exactly one round; the build aborts otherwise. The district name set must match on both sides exactly, so a renamed district fails loudly instead of silently dropping lots. A campaign is identified by the round named inside the export, never by the filename. New lots enter at `ci=0`, older rounds shift one campaign down, and rows of a re-exported round replace their own round, so a revised export supersedes rather than appends. **Current source (26-Dec-2026):** `lqas_2026-12-26_10-38-18.xls` (UC, 104 lots) + `lqas_2026-12-26_10-38-25.xls` (district, 20 districts) from the same session, reconciled lot for lot - 89 pass / 13 intermediate / 2 fail, 160 missed children (21 team did not visit, 75 team visited but missed the child, 55 child away, 9 refused) - taken as **NID DEC 26** and placed ahead of the seven earlier rounds (`LQM.camps` = NID DEC 26, SNID Nov 2026, SNID Sept 2026, SNID May 2026, NID Apr 26, NID Feb 26, NID DEC 2025, NID OCT 25; 104 / 80 / 120 / 128 / 122 / 124 / 129 / 217 lots = **1 024 rows**). Because the round enters at `ci=0`, every older round shifts one campaign down, so `python _refresh/_apply_1226_data.py` proves the shift is lossless before writing: the 920 rows read at `ci-1` in the old file must equal the 1 024-row file's `ci>0` rows cell for cell across all fourteen identity/reason keys, and the Nov-26 lots must still re-add to the `PCM.lq` row published for them (80 lots, 67/9/4, 157 missed, 14 not-visited, 90 team-missed, 44 away, 9 refused) after the re-index. **Previous read (12-Nov-2026):** `lqas_2026-11-12_03-03-54.xls` (UC, 80 lots) + `lqas_2026-11-12_03-04-02.xls` (district, 16 districts) - 67 pass / 9 intermediate / 4 fail, 157 missed children (44 child away, 9 refused, 14 not visited, 90 team-missed) - the round the plate's Nov-26 rows still carry. `PKX.lqas` (the E-LQAS card on Campaign overview and Post-campaign analysis) and `CINN` (the Campaign indicators plate) are fed from here by `python _refresh/patch_lqas_views.py [--write]`: both carry a 14-column reason taxonomy (`Pass`/`Intermediate`/`Fail`/`Pass %`/`NT`/`TVBMC`/`NA`/`Asleep`/`Migrated`/`Born`/`REF`/`VBNFM`/`FMwoSV`/`Inacessible`), so the patch maps the portal's seven reasons onto it - NT = team did not visit, TVBMC = team missed the child, NA = away, Migrated/Born/REF pass through, and Asleep/VBNFM/FMwoSV/Inacessible are not in the export and print a dash. The plate's **LQAS Total Missed** column (index 15, immediately before `LQAS_NT`) is the round's missed-child total, not the sum of the two columns beside it: NID Dec 2026, SNID Sept 2026 and SNID Nov 2026 carry the export's own Grand Total (`tt`, 160, 210 and 157, each proved equal to its seven reasons), while an earlier round sums every reason its data pack records (NT through Inaccessible; the last three only where the round reports them) and keeps a dash when it reports none. The portal's "others" (`ot`) has no column in either reason table but is 0 in all 1 024 lot rows of the current export, so no figure is lost by leaving it out. `python _refresh/patch_cin_lqtm.py` builds the column at both grains, resolving a lot to its CIN row by code first and district+UC name second (LORA / PAWA), and asserts the 210 / 157 totals. The mapping is **proved, not assumed**: the same builder is re-run over the SNID Sept 2026 lots and must reproduce the 20 district and 120 UC rows already published in `PKX.lqas` exactly, else nothing is written. The Nov-26 join is 80 lots / 16 districts (67/9/4) at both grains - 16 district rows on the plate, 80 UC rows carrying at least one LQAS figure, and the district and UC grains both re-add to 67 pass; two ABOTABAD UCs (LORA, PAWA) carry portal codes the register does not hold and are matched on district and name. A district the sample did not reach keeps dashes, and the 27-district campaign scope is never implied by the 16-district sample. The district brief's LQAS actions stay pinned to September by name - its pre-campaign wording ("re-draw the September lots") is about that round, and an 80-lot sample over 16 districts is not a stand-in for it. **NID Dec 2026 (read 26-Dec-2026) reaches the plate live, not through the pack.** `PKX.lqas` still holds only SNID Nov-2026 (16 district rows) and SNID Sept-2026 (20), because the E-LQAS card is UC-grain and is fed from the Indicators CSV, for which no Dec-26 export exists; `patch_lqas_views.py` and `patch_cin_lqtm.py` were not re-run and their assertions still describe the rounds they wrote. The plate's Dec-26 LQAS columns are instead rolled up from `LQR` at the round's own `ci` inside `cmInit()` (`decLq`, keyed on `INDIC.dn`), so no second copy of the lot figures can drift: the 14 slots follow the pack's own layout (Pass / Intermediate / Fail / Pass % / NT / TVBMC / NA / Asleep / Migrated / Born / REF / VBNFM / FMwoSV / Inacessible) with the four reasons the lot export does not carry held at -1, so they print a dash rather than 0, and a district outside the 20-district sample keeps dashes across the whole LQAS band. `CINEX[ci]` is filled through the same `cinMerge` used by the older rounds, and the caption names the round, its read date and the lot/district counts instead of claiming province scope. Verified at the Total row: 89/13/2 = 104 lots, 85.6 % pass, NT 21, TVBMC 75, NA 55, REF 9, LQAS Total Missed 160. The Monitoring tab's LQAS card and the Last-3-campaigns deck need no per-round edit - both read `LQM.camps` / `PCM.lq`, so the new round appears at its head with its own read date. **30-Dec-2026 re-download moved nothing:** `lqas_2026-12-30_10-26-22.xls` (167 290 B) is byte-identical to the installed `lqas_2026-12-26_10-38-18.xls` (both md5 `f2eef8cd097edad93684e6fd618bc296`) and no district summary newer than `lqas_2026-12-26_10-38-25.xls` is on disk, so `LQR` / `LQM` were left alone and the published LQAS figures stand. |

`status` lists the newest file it can see for each manual dataset too, so a waiting export
is obvious even when the refresh itself has to be done by hand.

> **Known and accepted:** `_portal/` is part of the published Pages tree, and the four
> `val_*.csv` files in it (two current, two under `_prev/`) carry child-level PII - child
> and father names, EPI card numbers, monitor names, surveyor emails. This is the same data
> the public build strips out of `VCH`. Reviewed with the owner on 12-Oct-2026 and left in
> place deliberately; do not add more, and do not treat the existing ones as an oversight.

### Harvesting from the legacy pipeline

`C:\Users\HD\Downloads\ZD_Dashboard\_pipeline\zd_refresh.py` is the pre-October build
system. It **rebuilds the whole page from `dashboard_template.html`** (937 KB), which does
not contain the Campaign history, SNID scope, Evening review, ICM/NEOC, countdown popup or
mobile layout work, and it also predates the Jan-Sep EPI patch. Never run it against this
repo and never copy its HTML over ours.

`_pipeline\_epi_jansep_patch.py` is retired as the `EPI` producer for the same reason (it
double-adds September if rerun). `_refresh\extract_epi_ytd.py` replaces it.

It is still the only producer of `DATA`/`NOTES`/`VAL`/`VCH`, so the safe pattern is: let it
rebuild **in its own folder**, then harvest only the JSON payloads out of the result.

1. Snapshot its current output (`Zero_Dose_Digitization_Dashboard.html`) - it is the
   baseline for the diff in step 4.
2. Put the new exports where it looks for them: `Comparison_Report_*.xlsx` in
   `C:\Users\HD\Downloads`, validation overlays in `ZD_Dashboard\_portal\val_<campaign>.csv`.
3. Run it with the no-change check disabled:
   `python -c "g={'FORCE':True,'__name__':'__main__'}; exec(compile(open('zd_refresh.py',encoding='utf-8').read(),'zd_refresh.py','exec'), g)"`
   from `_pipeline`. It prints one `ZD_RESULT {…}` line with every headline number.
   It writes only into `ZD_Dashboard\` - the repo is untouched.
4. Diff baseline vs rebuilt with all payload literals masked, and split the changes into
   *data* (apply) and *reverts* (drop). In October 2026 the reverts were `EPI`, `EMETA`,
   the `Jan 2026 - Sep 2026` labels and a CSS block; the data was `DATA`, `DORDER`,
   `NOTES`, `VAL`, `VCH`, `VUC`, `VCAMP`, `DHIST`, `RLOG`, `WMETA` plus six prose strings
   (`report of DD-Mon-YYYY`, `N children validated`, `on N forms in N UCs`,
   `entries … to DD-Mon-YYYY`, the digitization report-date note, the PPT slide line).
5. Before applying, prove the harvest is faithful: every payload that should not have
   changed must still be byte-identical to what the repo carries, `DHIST`/`RLOG` must be
   append-only, and each prose anchor must occur the expected number of times in each
   variant. `VCH` needs one extra step - see below.

`VCH` is the only payload that differs per variant. The pipeline emits it twice, from
`cfg['val_show_names']`: the internal build keeps `nm`/`fn` and the real `cd`/`mo`, the
public build drops `nm` and `fn` and blanks `cd` and `mo`. Since it only writes the
internal file, derive the public one - drop those two keys, blank those two fields, and
re-serialise with the pipeline's own `json.dumps(o, ensure_ascii=False).replace('</','<\/')`.
Verify the rule by re-deriving today's public payload from today's internal one and
requiring a byte-exact match, and assert the result contains no names before writing.

## What `run` guarantees

* **Two-phase**: every variant is mutated in memory; nothing is written until all asserts
  pass (payload parses as JSON, `const X` appears exactly once, all line endings CRLF,
  the identical group still matches).
* **Size guard**: a payload that would shrink below 20 % or grow past 500 % of its current
  size aborts the run (catches truncated or empty exports). `--force` overrides.
* **No-op detection**: if the regenerated JSON is byte-identical to what is embedded,
  nothing is written and the timestamps are left alone (`NO_CHANGE`).
* **Stamps**: the hero `Updated …` chip and, when the variant carries one, the header
  `Last updated …` stamp are set to the current PKT time, and one line is appended to
  `version.txt` and `public/version.txt`. `--no-stamp` skips both. Only a prefixed
  occurrence moves, because the extractors write their own build time (`gen`) into the
  payloads in the same format - a blind replace re-dated datasets the run never touched.
* **Provenance**: `_refresh/state.json` records, per dataset, the source path/mtime/size,
  the payload SHA-1, its char count, the summary line and the stamp applied. `status`
  compares against it to decide what is stale.
* **Publish** is opt-in (`--publish` or the separate `publish` command). It stages only the
  four variants, the two version files and `_refresh/state.json`, pushes, then polls
  `/pages/builds/latest` and compares the live `content-length` with the local file
  (raw or LF-normalised - the huge HTML blobs are stored byte-for-byte and keep CRLF
  even with `autocrlf`). The GitHub token comes from
  `git credential fill`, is piped into curl over stdin, and is never printed.
* **Publish carries only its own work.** The staged-files rule is not enough: the variant
  HTML *is* this route's output, so a feature edit and a payload swap land in the same file
  and a path allowlist cannot tell them apart. So before staging, `publish` diffs every
  variant against `HEAD` line by line, both added and removed, and refuses (exit 3, nothing
  staged, files left on disk) unless each changed line is one of the payload `const …`
  declarations listed in `sources.json` or carries a visible `Updated …` stamp chip. The
  26-Oct-2026 scheduled NEAP run is what this catches: it committed 310 added lines into all
  four variants, 4 of them payload consts and 1 the stamp, the other 305 an unfinished PTP
  feature published under a data-refresh message. `--allow-pending` says you mean it and names
  the count; use it when the pending work is deliberate and already reviewed. The guard only
  runs when a variant is actually dirty, and a publish with nothing of its own to commit says
  so instead of trying an empty commit.

## Adding a dataset

1. Add an entry to `sources.json` (`auto` with an `extractor`, or `manual` with a `howto`).
2. Write `_refresh/extract_<id>.py`: discover the source with `srcutil.newest(cfg['auto'][id])`,
   build the object, write `srcutil.dumps(obj)` to `--out`, print
   `SRC <id> <path>` and `OK <id> <chars> <summary>`.
3. `python _refresh/refresh.py run --only <id> --force --dry-run` - the payload should come
   back byte-identical if nothing in the source changed. That is the faithfulness test.


## SNID Nov-26 awaited cards (Zero Dose overview)

`DATA` (IDIMS linelist-vs-entry) has no campaign field and `VAL` holds every validation round,
so neither payload can say on its own whether the current campaign's return exists. The
overview therefore carries an explicit switch next to `hAlarm` in the app block:

```js
const HZNOVRET={dig:true,val:true};
```

* `dig` - **now `true`**: the 01-Dec-2026 comparison report carries the SNID Nov-26 IDIMS return
  (421 UCs, 9 districts, 85.5% entered). The Nov view is shown beside the Sept `DATA` layer, not
  instead of it; Sept / May / Apr keep their own figures.
* `val` - **now `true`**: the 07-Dec-2026 combined export carries 781 SNID Nov-26 children (773 confirmed, 99.0%) on 113 forms in 96 UCs / 12 districts. The card reads only `cp === 'SNID Nov 2026'`, so earlier rounds cannot leak back in; the earlier 220 partial Nov rows were superseded by the labelled return.

Both flags apply only to the Nov campaign view (`hzCampaign() === 'N'`); Sept / May / Apr keep
the figures they had.

## SNID Nov-26 zero-dose covered close-out (UC grain, 10-Dec-2026)

`summary_SNID Nov 2026_2026-12-10_115807.xls` (Downloads, read 10-Dec-2026) is the UC-wise return:
43,484 recorded and 28,624 covered (65.8%) over 996 UCs in 27 districts, with a covered cell on
every row. It refills `ADV` r[42]; the district export of the same minute
(`..._2026-12-10_115447.xls`, 43,484 / 28,624 / 27) refreshes the `NOVZD` payload, and the two are
asserted equal row-for-row. The 09-Dec read carried 27,839 covered; the 10-Dec rise (+785) sits in
three districts — HANGU +54, CHARSADA +320, NOWSHERA +411 — and is spelled out in `NOVZD.note`.
The earlier 08-Dec cut (27,499 covered, 63.2%) and the 07-Dec workbook (24,977 covered) are
superseded; recorded has never moved.

* Chart 1 still leaves the Nov covered bar off the axis and states the close-out in its caption.
* `novzdAgg()` returns null whenever a tehsil, UC or search filter is on, so scoped views use the
  round's own UC-wise return rather than a province total under a narrower label.
* On the ADV page, when the only selected campaign is SNID Nov-26, the KPI strip, the covered
  share chart and the district table read the UC return; the district table keeps its pinned total
  labelled with its district count and its own covered / recorded denominator.
* The punch-list for districts with no coverage entry is two fixed cards on the same pane, below
  the district summary: "Entry trigger — district-wise" and "Entry trigger — UC-wise (SNID Nov-26)".
  A UC is a gap when its coverage is not entered: **No entry** = 0 recorded and 0 covered (a
  0/0 UC can be genuinely clear of zero-dose children, so the caption asks the district to
  confirm); **Covered entered as 0** = children recorded but coverage keyed as zero. The 10-Dec
  return gives 79 gap UCs in 27 districts — 27 no entry, 52 covered-as-0 — while 917 UCs carry a
  covered figure; the gap UCs sit in 11 districts. The district table ranks by gap UCs, the UC
  table lists only gaps with their status, and both carry pinned totals labelled with their
  district / UC counts. They follow the Division / District / Tehsil and search filters, not the
  campaign picker (fixed to SNID Nov-26), and the CSV / Excel downloads name the applied scope in
  the filename.
* Nov-26 validation is in from the three 15-Dec-2026 form-200 exports (1,814 children on 249 forms
  across 187 UCs in 16 districts, 99.3% confirmed, entries 20-Nov to 15-Dec-2026) - the 07-Dec export's
  781 children is that round's earlier vintage and is superseded, see the day-4 section.
  The digitization return of 01-Dec-2026 is a separate, 9-district IDIMS exercise and is not the close-out's covered figure.

## SBC boycotts and access barriers (core team Google Sheet, 15-Dec-2026)

The core team asked for an SBC section and shared `1d2kRGXlVPB9V25wAR-P_Gb6b8WanP3jIbYPetw5Dbx8`
(gid=0), a workbook with one tab per campaign from Nov-2022 to Dec-2026. `extract_sbc.py` reads it
through anonymous GViz `/gviz/tq` calls only: no cookies, no credentials, and the Sheet is never
written. The header of each tab is found by a bounded A:C probe, then a server-side `SELECT` returns
exactly the allowlisted columns. `patch_sbc.py` validates the payload, refuses any intake that loses
records the master already publishes (see the tripwire below), and writes. With no flag it is a dry run;
`--apply` installs. On a *first* install it inserts the marked `SBC MODULE PANE` / `SBC MODULE SCRIPT`
blocks; once the section exists it swaps the `const SBC` literal and nothing else, because replaying the
block route from `_refresh/sbc_block.html` on a data re-read overwrites hand-built UI. `refresh.py run`
skips this source (the route needs the Sheet open and fetches over the network).

**What the section is.** A boycott / access-barrier register, not an SBC activity or impact
assessment. The workbook records why a UC was blocked and what happened to that barrier, so the page
answers "which UCs are blocked, on what, and is it open?" It cannot show an SBC effect on coverage,
and no causal claim is made anywhere on it.

* 27 tabs verified and included, 3,116 records. Per-tab row counts run from 3 (Bordering UC Jul-2025)
  to 277 (NID Feb-2025); NID Dec-2026 carries 124.
* Two tabs excluded by name, not requested: **Border UC's** (its source period is ambiguous) and
  **All Data** (a partial helper copy, not the archive). Four tabs came back unavailable:
  **fIPV/ CR/ OBR Aug 2023** (period not verified) and **OBR June 2023**, **fIPV/ SNID May 23**,
  **SNID Mar 23** (no header within the first 12 rows). All six are named on the page's source note
  rather than counted as zeros.
* Privacy is enforced at the column allowlist and again in `validate()`: names, CNIC, phone numbers,
  addresses, Area Name, Demand Boycott, reason narratives, actions, influencers, remarks, dates and
  helper columns are never selected, and a payload carrying an off-allowlist key, an off-enum barrier
  or status, a geography value absent from the local EPI register, or a note outside the fixed list is
  rejected before it reaches the file. Four synthetic payloads (one per rejection) are proved refused.
* `id` is campaign ID + `:q` + the row's own `row` ordinal (corrected 16-Dec-2026 — the text written on
  15-Dec said `:r`; both reads were re-parsed and every id ends `:q{n}` with `n == row`). It is *not* a
  physical Sheet row: the ordinal runs over the rows the extractor kept, so a mismatch with the Sheet
  grid is expected and the id is not a pointer that survives a later edit of the tab.
* Blank numbers stay blank. In NID Dec-26, 110 of 124 records have no vaccination entry and render as
  a dash, while a keyed `0` renders as 0. Any count that mixes the two would be wrong, so the KPIs
  report known and unknown separately.
* `missed` is the source's own *Final Still missed*; `postmissed` is its *Still after NA & Ref*.
  Neither is computed from missing coverage. "Resolved" is the barrier's status, not a child
  vaccinated - the two are reported side by side, never added.
* Security and HR barriers are listed as access barriers, not as SBC failures.
* The target column is the source's *initial* under-5 figure, so the label follows the tab: recent
  rounds read "Under-5 target", legacy tabs such as SNID Nov-2022 read "Initial under-5 missed". The
  KPI, the register header, the CSV and the Excel all take the label from one `targetLabel()`.
* Rows are records, not unique children, and no cross-campaign child total exists - the page states
  this wherever a number could be mistaken for one. Repeat-UC analysis is by exact source UC code only.

**The December-2026 read on 15-Dec-2026**: 124 barrier records across 12 districts and 122 coded UCs
(23 records whose UC label did not match the register), Boycott 90 / Security 31 / HR 3, 110 not
resolved / 7 partially resolved / 7 resolved, 237,332 known still-missed, and 1,109 reported
vaccinated in the 14 records that carry a vaccination figure, against a 238,441 under-5 baseline.

**Carried to all four variants the same day.** On the owner's "publish when done changes" the block went
out through `push_master.py` (dry-run proof first, then the real run), was committed as `3c80641` and
pushed, and all four variants now carry `const SBC` under the 15-Dec-2026 15:41 stamp. A later
data-only refresh can use `refresh.py inject --const SBC --from _refresh/out/sbc.json`, which now
finds the literal in every variant; the markup stays owned by `patch_sbc.py`.

### Restated by the core team on 17-Dec-2026: three reads, two refused

The owner edited the workbook during the day, so the sheet was re-read anonymously (GViz, no cookies)
rather than trusted from the morning's payload. Diff two SBC reads by
`(district, tehsil, UC code, UC name)` plus the numbers - never by the `:q{n}` id, because a mid-tab
insert shifts every later ordinal and invents a hundred phantom "new" rows.

* **21:46 and 21:56 refused.** Both returned a legal shape and both were filtered views of the same
  sheet: 2,503 rows against the published 3,141, with four campaigns collapsed to 1-27 rows each. No
  owner deletion was reported, and `validate()` cannot see the difference - a filtered read passes it.
  That is exactly the case `patch_sbc.py::guard()` exists for: it reads the `const SBC` back out of the
  master's bytes and aborts on any per-campaign shrink unless the owner names that campaign with
  `--allow-shrink`. Neither read was accepted, and no `--allow-shrink` was used.
* **22:19 accepted: 27 tabs, 3,145 records**, +4 net over the published 3,141, with no campaign losing
  rows. The register now reads 1,549 barriers not resolved / 340 partially resolved / 1,230 resolved /
  26 blank; Security 1,999 / Boycott 748 / Unclassified 282 / Other 74 / HR 42; 4,590,298 under-5 target
  on 3,125 rows, 831,706 reported vaccinated on 2,223, 2,789,830 known still-missed on 2,349.
* **NID December 2026: 149 -> 153 records** - 14 districts, 145 coded UCs, 120 not resolved / 8 partial /
  25 resolved, 390,437 still missed on all 153 rows, 5,670 vaccinated on the 39 that carry a figure,
  against a 396,183 under-5 target. The home SBC alarm reads 120 barriers not resolved / 114 with no
  outcome entered.
* **One header relabel, not a new measure.** Column U on the NID Dec-26 tab now reads *Still Leftover*
  where every other tab says *Final Still missed*. It is the same slot - all 153 cells equal
  `target - covered - Still NA - Still Ref` - so `extract_sbc.py` aliases it
  (`"missed": ("Final Still missed", "Still Leftover")`) and follows the series rather than the wording.
  `--self-test` still passes.

**A stale block template nearly cost live UI.** Before the route was hardened, the 22:19 candidate was
built through the old whole-block replacement and the line diff against the master showed what that
would have deleted: the `hsSbc` hub-alarm statement, the `bSBC` badge/tab-initialisation line and the
`hhSBC` home row, with `hhSBCa` markers falling 4 -> 1. None of those existed in `_refresh/sbc_block.html`,
because they were hand-built after the template was cut. Two fixes: the template was re-captured from the
live master only after proving byte-exact idempotence (`_sbc_recap_1217v.py`, old copy kept as
`_bak_sbc_block_before_recap_20261217_222247.html`), and the re-read branch in `patch_sbc.py` now swaps
the literal alone, so no future data intake can depend on the template being current. A dry run after the
change returns the same byte count and SHA256 as the installed master.

## UC administrative register (EOC admin workbook, 15-Dec-2026)

The fifth and sixth programme areas (zero dose, SBC) each answer a question about a *reporting*
register. The core team's UC list answers the prior question none of the sections could show:
which UCs exist, how the EOC classifies each one, and which of them a section does not report on
at all. `Admin Updated V4.xlsx` (tab `Master`, asof 2026-12-14) is that register - 1,439 UCs,
37 districts, 7 divisions - and it is now the sixth hub (`data-tab="ucreg"`), built by
`extract_ucreg.py` -> `_refresh/out/ucreg.json` (162,645 B) -> `patch_ucreg.py --apply`.
`refresh.py run` drives the payload swap once the block is in all four variants; the markup is
owned by the patch script (dry run by default).

**What the section is.** The register's own classification, not a dashboard score. Tier, COMNet,
region, SKP, risk category, camp, border, corridor, drainage and HRMP values are carried exactly as
entered and are never re-derived or blended with the combined UC risk score, which is a different
model on a different axis. Three views: an overview (KPIs, tier / COMNet / risk / region / flag bars,
division roll-up, "where the register is least covered"), a register view (district summary + the
UC-level table) and a coverage view (the section joins, the unmatched rows in both directions, the
two Afghan lists). The Division / District / Tehsil / UC cascade scopes all three, and every export
(CSV, Excel workbook of 5 sheets, 5-slide deck, print) names the applied scope in its stem.

* **Blank is unknown, never absent.** 1,380 of 1,439 UCs have no under-5 figure and 1,388 carry no
  border flag, so each bar set reports its own blank count and the KPI subtitles state how many rows
  a figure rests on. A 0 `UC Target` is refused as out of range rather than read as an unpopulated
  cell, because the register never legitimately holds one; 21 UCs (10 Kohistan-Upper, 11 Abbottabad /
  Lora) have no ID and no target and are named in the quality note.
* **Every total is labelled with the level it was summed at.** The division table's pinned row is the
  whole selection, the district summary is one row per district, and the register header states the
  UC / district / tehsil / division counts in scope.
* **The joins are read live, so they cannot go stale.** `joinRows()` reads the eight-digit UC code out
  of each embedded section payload (`EPI`, `ZD`, `HRA`, `NOVUC`-era NID Dec-26 zero dose, the SBC
  barrier register, the UCC Afghan list) and reports matched codes, codes with no register row, and
  register UCs with no row in that section. Where a code misses, the UC *name* is checked, so a
  re-coding reads as drift rather than as a new UC.
* **15-Dec-2026 read of the six section payloads against the 1,439:** EPI-MIS 1,459 codes / 1,165
  matched (80%) / 294 outside the register (21 of them under a register UC name) / 274 register UCs
  with no EPI row; zero-dose register 1,417 / 1,414 / 3 off-codes (all 3 name-matched) / 25; HRA
  Sep-2026 1,402 / 1,399 / 3 (3 name-matched) / 40; NID Dec-26 zero dose 1,312 / 1,312 / 0 / 127;
  SNID Nov-26 UC return 996 / 993 / 3 (3 name-matched) / 446; SBC 555 / 552 / 3 (2 name-matched) / 887.
  The three off-codes recurring in zero dose, HRA and the Nov-26 UC return are the *other* codes of the same
  three Kolai-Palas / Battara UCs: the sections carry `37101001 / 37101003 / 37101006`, which the workbook
  holds in `UC Code2` for register rows `37102001` BATARA, `37102002` DARAMADA KHAIL and `37102003` KOLAI.
  The payload keys on `UC Code`, so the join reports them as off-codes and wins them back by name; the
  district's other 10 UCs agree on both columns. SBC's three are unrelated - `36000000` AMANDI (register
  `36101001`), `36506007` Sanga (register `36702003`) and `36203018`, a Lakkimrwt row carrying no UC name -
  which is why that join reads 2 name-matched, not 3. 392 UCs appear in every reporting section;
  1,047 are absent from at least one.
* **Two Afghan lists, deliberately unreconciled.** The register flags 51 UCs as bordering; the
  UC-criteria list the campaign sections use (`UCC`) carries 55 codes - 48 in both, 7 criteria-only,
  3 register-only. Both are shown and never added, because `UCC` still drives the UC-criteria column on
  the campaign pages. The register's `Corridor` column is an approach direction (Northern / Central /
  Punjab / GB), not a border count, and says so on the card.
* **`window.SBC = SBC;`** is published by the patch because the SBC payload sits inside that module's
  IIFE; without it the register's SBC join silently reads an empty set and reports 555 unmatched codes.
* Two layout fixes came out of the rendered page, not the source: `.ur-grid>div{min-width:0}` (a grid
  item defaults to `min-width:auto`, so the 760 px register table forced the whole page sideways
  221 px at a 587 px viewport instead of scrolling inside its card) and `.ur-prose` / `.ur-prose-s`
  min-widths applied through `drawTable`'s existing `cls` column hook, which had been squeezing the
  join table's read column to 85 px and its rows to 109-173 px tall. No shared helper signature changed,
  so no other section's tables moved.
* **Export names state the scope, and only the collision guard is opaque.** `stem()` writes `UCREG_KP`
  for the whole province and `UCREG_Division_HAZARA_District_KOLAIPALAS_Tehsil_BATAIRA_UC_…` under the
  geography cascade, then the active tier / risk / COMNet / corridor / attribute / gap tags. The hex
  suffix is appended only when the scope slug is cut at 58 characters - the same rule the SBC page uses -
  so a normal download opens as a readable name.

**Carried to all four variants the same day.** `push_master.py --dry-run` first proved the internal build
still regenerates byte for byte from the master plus its own VCH / AFP / WPV payloads, then the sync put
`const UCREG` + pane + module into `preview.html`, `public/index.html` and
`Zero_Dose_Digitization_Dashboard.html`: the three clones md5-match the master (`d936963f…`, 28,701,966 B)
and the internal build is `52e09a7c…` (28,908,248 B) carrying the identical `const UCREG`; all four are
pure CRLF at 30,716 lines with one `id="p-ucreg"`, one `data-tab="ucreg"` and the 15-Dec-2026 17:46 stamp.
The register was then driven in the browser on the synced build: the three views render exclusively
(overview 2 tables / 31 rows, register 3 tables / 1,501 rows for 1,439 UCs plus the district summary,
coverage 5 tables), Tier 1 scopes to 155 of 1,439 and Reset restores the full register, the Division ->
District -> Tehsil -> UC cascade narrows to one UC, and CSV / Excel / deck / print all fire with no console
errors and no page-level horizontal overflow at a 602 px viewport. A later data-only refresh uses
`refresh.py run --only ucreg` or `refresh.py inject --const UCREG --from _refresh/out/ucreg.json`, since
all four variants now carry the const.

## Refusal clusters and still-refusal PMCs (core team workbook, 15-Dec-2026)

The core team's second SBC file answers what the barrier register cannot: not *why* a UC was blocked,
but how much refusal each UC carried and which children were still refusals when the round closed.
`Ref Clusters & PMCs May to Nov 2026.xlsx` (686,564 B, in `C:\Users\HD\Downloads` since 15-Dec-2026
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

## NID Dec-26 evening re-read (EOC portal, live tracker and transit sheet, 15-Dec-2026)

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
  denominator under a table the page labels day 3. A fresh district-UC export from the owner is what advances it - and one arrived at 23:04, so **this bullet is superseded by the day-4 section below** on every coverage figure it quotes.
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
  the sheet open. **Superseded (16-Dec-2026, 04:56 export / 05:01 install):** the owner opened the *10 days SIA
  Transit* sheet, a fresh anonymous `export?format=xlsx` went through, and `patch_ctran_1216.py` swapped the payload -
  Day-4 is now 60 spots / 1,163 children over 7 districts and filed children stand at 85,414, so every figure in this
  bullet is replaced by the 16-Dec transit section below.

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

**Carried to all four variants the same day.** On the owner's "make these changes and publish please" the round went
out through `push_master.py` and nothing else. The dry run first proved the internal build still regenerates byte for
byte from the master plus its own VCH / AFP / WPV payloads and that the master stood +167,581 chars over the previous
copy (28,689,876 -> 28,857,457 chars); the real run stamped 15-Dec-2026 22:17 and wrote `index.html`, `preview.html`
and `public/index.html` under one md5 (`df4deeae…`, 28,869,584 B) with the internal build `44eb3c9d…` (29,075,866 B),
all four pure CRLF at 30,765 lines. It was committed as `5da62ae` and pushed. `_refresh/_verify_sync_1215.py` is the
guard for that claim and is re-runnable: it extracts each of the 11 consts the evening touched from all four files and
aborts unless length and md5 match (REFC 148,281 / UCREG 162,655 / CTRAN 46,661, which is the guard's CRLF-unit span and 533 characters above the patch report's LF-unit
emitted block for the same payload (46,128); both rose to 46,742 / 46,209 on the 16-Dec read / CDLIVE 5,797 / TRIG 3,445 /
ZDLIVE 640 / ICMDD 124,983 / NOCD 10,259 / CQ 73,661 / NDCOV 2,836 / SBC 932,384 chars), asserts the three corrected
strings are present while `team monitoring 3,286`, `transit sites 2,461` and `21:05` survive nowhere, and proves
`preview.html` and `public/index.html` are byte clones of the master. The refusal view was then driven on the synced
public build: NID Dec 2026 - the campaign the picker opens on - shows the honest empty state (the note names the three
registers the workbook carries and the footprint table lists them), and SNID Nov 2026 fills 388 cluster rows and 343
PMC rows over 13 districts with 999 clusters reported and covered published blank exactly as the source files it; no
console errors.

**Which consts a later refresh can swap, and which it cannot.** Tested rather than assumed:
`refresh.py inject --const REFC --from _refresh/out/refc.json --dry-run` reports `NO_CHANGE`, so a payload-only swap of
the refusal register is a real route - `dashpatch.payload_span` matches `const NAME=` as well as `const NAME = `, which
is why it reaches the module-scoped consts written unspaced. `ICMDD` and `ZDLIVE` have no payload file in
`_refresh/out` at all, so they are re-derived only by `_icm_val_1215e.py` + `_patch_icm_1215e.py` from a fresh portal
capture, and `ZDLIVE` prose edits go through `_patch_zdlive_1215e.py`. `CTRAN` is written as a JS literal with unquoted
keys by `patch_ctran_2030.py`, so its producer stays that script rather than an injected JSON file. The trap for the
next extractor: `_epicache.embedded_const` - which the EPI and trigger consumers read payloads with - matches only the
*spaced* form, so it cannot see `REFC`, `UCREG`, `CTRAN`, `CDLIVE` or `SBC`; a consumer of those either parses the
payload file it produced or uses `dashpatch.get_payload`.

## NID Dec-26 day 4 and the late form-200 validation read (15-Dec-2026, 23:04-23:09)

Thirty-five minutes after the evening re-read section was written, three control-room and form-200
exports landed in `C:\Users\HD\Downloads` (stamped 23:04-23:07) and three form-200 validation zips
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

### Special approved transit points: the blocked route cleared on 16-Dec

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

**Guard mechanics worth repeating.** `REPLACED ctran block 46128 -> 46209 chars`, counted as the patch sees it: the emitted block
normalised to LF. `_verify_sync_1215.py` measures the same payload in CRLF file units, so its number is higher by
exactly the CR count in the block - 46,128 / 46,661 became 46,209 / 46,742 - and a re-measurement this round first
quoted one helper's unit against the other's and called the older figure wrong when both were right. The
patch refuses to run unless the embedded copy is still the 15-Dec read (`const CTRAN={read:'2026-12-15',`), refuses
if any 16-Dec day-4 signature (`[89,88,71,38]`, `[631,520,371,58]`, `[295,241,205,134]`) is already present, and
requires those three spots to be frozen at day 3 in the file it is replacing. It then greps every transit line for a
hardcoded day count or filed-spot figure (`30 spots`, `546 children`, `on day 1`) and aborts if one survives, because
every transit string on the page is derived at runtime (`cdTranCnt`, `cdTranSrc`, `cdTranDayCounts`) - so no UI copy
changed for this refresh.

`_patch_trig_1216.py` and the trigger work that followed ran against the same file afterwards; the master now stands
at 28,939,531 B (see the trigger section below) and `index.html` is the only variant carrying these two reads.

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

### Published on the owner's words (16-Dec-2026, 06:45)

*"please publish"* cleared the gate, and only that. `push_master.py` ran dry first - it proved the internal build still
regenerates exactly from `index.html` plus its own `VCH` / `AFP` / `WPV` payloads and that the master stood **+1,665
chars** over the previous copy (28,925,731 -> 28,927,396), which is the sum of the three changes and nothing else:
`TRIG` +40, `CTRAN` +81, trigger labelling +1,544. The real run stamped **16-Dec-2026 06:45** and wrote all four files:
`index.html`, `preview.html` and `public/index.html` under one md5 (`ba9ba336...`, 28,939,531 B each) with the internal
build `4c0b52c3...` (29,109,478 B), all four pure CRLF at 30,771 lines.

`_refresh/_verify_sync_1216.py` is the new guard for that claim and is re-runnable. It is a sibling of
`_verify_sync_1215.py`, not an edit to it, because the 15-Dec round's `LIVE` probe *was* the 20:48 trigger note this
read replaced - the old script now fails on that one string and passes its other 11 const comparisons, which is the
expected behaviour of a vintage guard rather than a defect. The 16-Dec guard checks one stamp across four files, the 11
consts' length and md5, CRLF purity, byte-clone equality for the two public builds, `const TRIGFB` occurring exactly
once and `hasFb=!!TRIGFB[t.id]` exactly twice, then re-parses `const TRIG` as JSON and re-derives the arithmetic it
publishes (77 district rows, each district column summing to its own `tot`, `feedback <= distinct <= a + b`, MPQA 55
of 55, ICM 56 pending, admin 165 untracked) instead of trusting the patch's own log. Seven superseded strings are
proved absent (including both old `tot` arrays and the 15-Dec CTRAN stamp) and three preserved strings present -
among them `pendency by district`, which is still the honest title for ICM.

**One measurement lesson from this round, recorded because it nearly went out as an erratum.** Before publishing I
"corrected" the `CTRAN 46,661` on the sync-guard line above as wrong, measured against `46,128` from the patch report.
Both were right: `_verify_sync_1215.py` spans the payload in **file units** (every line break costs two characters in
a CRLF file), while `patch_ctran_1216.py` counts the **emitted block normalised to LF**, so the two differ by exactly
the CR count in the block - 533. The line above now states the units instead of replacing a number that was never
wrong, and the 16-Dec read is 46,742 / 46,209 in the same two units.

## SBC at presentation level - one bridge, four decks (16-Dec-2026)

The SBC section shipped on 15-Dec as a page. The owner then asked for the same material at presentation level:
*"please check the SBC section PPTX, it is not eye catching like other sections, formatting required, we can include
charts, graphs, maps and also title slide and thank you slide in the end. Please do check that slides from register
also included in SBC deck and for overall presentation from dashboard or for daily analysis and post campaign
presentation a slide or two may be included for SBC section"*, and on the follow-up *"Go build A and B and also add
a slide for the refusal clusters in the post-campaign deck"*. Both halves are built. Nothing new was fetched for it:
the deck path reads only the `SBC` and `REFC` consts already installed, so this round changes presentation, not
provenance.

### The bridge, not four copies of a query

`window.SBCAGG=sbcAgg` (`_refresh/js/sbc_bridge.js`, 80 lines, appended inside the SBC MODULE SCRIPT) is the only
place a barrier figure is computed. It takes `{live:true}` for the page's own filter state or
`{match,scope,districts}` for a deck run, and returns one object: `found`, `campaign` (tab, label, period), `stats`,
`districts`, `notes`, `hist`, the `readLbl` of the imported tab, and the refusal half (`rstats`, `clusters`,
`pmcs`, `rdistricts`, `rreadLbl`) folded from `const REFC`. Every deck consumer reads that object; none of them
re-aggregates `SBC.rows`. This is deliberate - four decks each doing their own roll-up is four chances for a slide
to disagree with the page underneath it, and the owner presents from both in the same meeting.

`window.SBCDECK` is that same object published by the post-campaign deck builder so its sources slide can name the
PKT the slides were drawn from rather than a stamp typed elsewhere.

### A - the standalone SBC deck (`sbcDeck`, hash `#sbc`)

`_refresh/js/sbc_deck.js` (292 lines) replaces the original deck - four slides, Arial, two tables and a paragraph,
no cover, no chart, no map, no closing slide - with 11 slides in the house style
(plum `5B4284`, Segoe UI, `LAYOUT_WIDE`, no invented figure): cover, headline cards, barrier mix (chart plus a
district x barrier table), *resolved is not vaccinated*, a district choropleth of unresolved records with a numeric
band legend and an explicit unshaded-district note, the district follow-up table with a scope-total row, the register
extract, refusal clusters and still-refusal PMCs on their own denominators - and when the selected round has no refusal
tab, as NID Dec 2026 does not, that slide states the absence and names the rounds that are filed instead of
borrowing another campaign's clusters - campaign history labelled *records, not
children*, sources / definitions / next steps, thank you. The register extract slide is the owner's specific ask
("slides from register also included"); it lists barrier rows scoped to the current selection, non-personal columns
only, and it is a sample of the register with its row count stated, never the whole workbook.

### B - SBC inside the three shared decks

| Surface | Button | SBC slides | Where they land |
| --- | --- | --- | --- |
| Dashboard deck | `btnPPT` | 2 | slides 19-20, ahead of the recommended-actions and follow-up pair |
| Daily analysis deck | `cdPpt` | 1 | slide 12, **before** the special approved transit teams slide |
| Post-campaign review deck | `btnC3PPTX` (hash `#c3`) | 2 | barrier register 19, refusal clusters 20, sources 22 |

`_refresh/js/sbc_host_fn.js` exposes `sbcDeckData()` and `_refresh/js/sbc_host_main.js` (67 lines) draws the
dashboard pair; the deck's `PPT_SLIDES` list gained a *SBC boycotts & access barriers (2 slides)* entry and the
`px17` checkbox so the section is selectable like the others (`pptCount` now counts both `px16` and `px17`).
`_refresh/js/sbc_host_daily.js` (47 lines) scopes the daily slide to the districts actually present in that day's
rows and `cdCampOf().l` as the campaign, and `_refresh/js/sbc_host_c3.js` (58 lines) draws the post-campaign pair for
SNID Nov 2026 - the round that deck reviews, and its tab *is* imported (118 barrier rows, register read 15-Dec-2026),
so both slides carry real figures. The *no imported tab for this round* branch the code carries is a fallback for a
campaign the workbook never filed; the 16-Dec capture shows it was not taken. Each of the three surfaces also gained source rows on its own sources slide
(none of them was previously listing the SBC workbooks) and a caveat sentence: *one barrier row is one report filed by
a team, not one child, and neither register is added to the missed-child counts*.

### How it was installed

`python _refresh/patch_sbcdeck_1216.py` rebuilds the master from the pristine pre-SBC state (`_refresh/bak_1216_sbcdeck/index.html.1797391162`,
sha1 `a411c9ec...`, 28,939,531 B, 30,772 lines) by replaying those six fragments on hard line anchors, with 11
`rep()` string edits and 8 bottom-up inserts. It asserts every anchor text, refuses to insert once any string edit
has changed the line count, and re-asserts 9 uniqueness guards on the output before writing. It is a one-shot builder
for this round, not a repeatable refresh - the anchor set is valid only against that pristine file. Result: master
**28,994,439 B**, sha1 `d867601c7d700fd0f3d03b2cb626788a1c54a1e3`, 31,323 lines / 31,322 CRLF pairs, all 10 inline
script blocks passing `node --check`.

### Two off-canvas defects the audit caught, both pre-existing

Auditing this round meant measuring every slide of all four decks, which also measured slides nobody had touched.
Two real overflows came out of it, fixed in the same pass:

- Dashboard deck slide 11 (zero-dose vs polio): the right-hand note box was placed at `y:3.28+(rows+1)*0.32+0.25`
  with `h:1.8`, so with a long district list its bottom ran past 7.5 in. Now clamped to
  `y:Math.min(5.72,...)` with `h:1.24` - bottom 6.96, clearing the footer rule at 6.98.
- Daily analysis deck transit-teams slide: the district table used a fixed `rowH:0.30` and, at 17 districts, its
  last row sat on top of the highlight band. Now `rowH:Math.min(0.30,3.55/pr.length)` with `fontSize:8.4` above 12
  rows - bottom about 6.17 against the band at 6.30.

Two overlaps are reported and **not** changed: the post-campaign deck's slide 4 note box overlaps the footer band at
the *box* level only (single-line ink ends about 6.83 inside a box drawn to 7.15) and the daily deck's last slide
subtitle overlaps its sources-table box by 0.618 sq in. Both are pre-existing, both are invisible on screen, and
neither is in this round's scope.

### What "verified" meant here

There is no rendered file to look at, so the decks were measured in the browser by stubbing the writer
(`PptxGenJS.prototype.writeFile` / `.write` and `window.saveDeck` push into `window.__CAPS`), clicking each deck
button, and walking the in-memory objects: `deck._slides[i]._slideObjects[j]`, each exposing `_type`, `text`,
`options` and - for tables - `arrTabRows`. Two units traps cost time and are worth recording: text and shape
`x/y/w/h` arrive in **inches** while a table's arrive in **EMU** (`colW` / `rowH` are inches either way), and tables
report `h:0`, so a table's bottom is `y + sum(rowH)`. With those handled, the audit found zero off-canvas and zero
ink collisions on the SBC deck (11 slides) and the dashboard deck (22 slides), zero off-canvas on the daily deck
(18 slides), and only the two box-level overlaps above on the post-campaign deck (22 slides).

### The sync, and the guard that proves it

`push_master.py --dry-run` first: the internal build still regenerates byte-for-byte from `index.html` plus its own
`VCH` / `AFP` / `WPV` payloads, and the round measures **+54,709 chars** against the previous copy (28,927,396 ->
28,982,105) - the six fragments less the old one-line deck, and nothing else. The real run stamped
**16-Dec-2026 12:22** and wrote all four: `index.html`, `preview.html`, `public/index.html` under one md5
(`803df9ab...`, 28,994,439 B each) with the internal build `e01c6161...` (29,164,386 B), all four pure CRLF at
31,322 pairs, `node --check` clean on all 10 inline script blocks in both the master and the internal build.

`_refresh/_verify_sbcdeck_1216.py` is the new sibling guard and is re-runnable. It does not trust this write-up: it
counts the stamp, CRLF and byte-clone equality, then requires each of 15 deck-surface markers exactly once in every
variant (the bridge export, `sbcDeckData()`, `window.SBCDECK`, the `PPT_SLIDES` entry, the three host blocks, both
geometry clamps, the `px17` counter, the shifted `D.sel[18]` / `D.sel[19]` indices, the caveat sentence) and the seven
strings those edits replaced present nowhere. It re-derives the payload arithmetic the slides print - 27 tabs and
3,116 barrier rows with every tab matching its own declared count, Nov-26 at 118 rows and Dec-26 at 124, 1,124
cluster rows and 976 PMC rows with every round matching its declaration and every row's campaign id declared - and
sweeps the 20 SBC / 10 cluster / 8 PMC field names against a person-level pattern. `teams` is the one field the sweep
trips, so the guard proves it numeric over all 3,116 rows instead of waiving it by name. It ends by re-parsing
`PPT_SLIDES` and asserting the SBC entry sits between the transit-points entry and Recommended actions at checkbox
`px17`, which is what makes the two `D.sel` index shifts above correct rather than arbitrary.

**Nothing here is published.** The working copy is synced and committed; the live Pages site still runs the 06:45
push, and the deck round goes public only when the owner types the publish words.
## NID Dec-26 day 5: the portal moved, the control-room export did not (16-Dec-2026, 14:54-19:42)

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

The 16-Dec IDIMS NID December 2026 district–UC **daily control-room export was not filed**. `CDLIVE` and `NDCOV`
are cut from that one table, so they stay at read 2026-12-15 23:04 PKT / as-of 15-Dec / **day 4** - byte-identical,
verified by hash against the pre-patch state rather than asserted. `vo == v1+v2+v3+v4` still holds per district and
`CDLIVE.zd` is still 46,045.

Recorded zero dose *did* move, because a different instrument carries it: the EOC portal summary-reported-coverage
UC-wise table read **16-Dec-2026 18:36 PKT**, cumulative campaign day 5. `NDZD` therefore goes 1,316 -> **1,402 UC
rows** and 46,045 -> **46,524 children**, and `ADV` row 43 (NID Dec 2026) is rebuilt from the same rows so the
register agrees with itself.

| zero-dose surface | before | after | source |
| --- | --- | --- | --- |
| `CDLIVE.zd` (day-attributed grid) | 46,045 | **46,045 (unchanged)** | IDIMS district–UC export, 15-Dec 23:04, day 4 |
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
the restatement rather than a cleaner-sounding claim. Supervisor 5,779 – clusters 5,781 is the first read where the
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
next-listed spot's figures (wrapping at row 155) and two cells were edited beyond the rotation (day-1 21—19,
day-2 103—59), so the four arrays go 552—506 and the province's day-2 total *falls* by 44. The dashboard
follows the tab exactly - nothing is re-keyed by hand - and the patch lists those four rows by index so a future
refresh sees the restatement rather than absorbing it.

Register-side nothing else moved: 19 lines / 618 teams / 1,236 members identical, 534 spot rows in the same order
carrying 620 teams. Filed spots 430—447, filed teams 499—519, filed-zero cells 11—14 - including a
Day-5 filed zero on `MOTORWAY TOLL PLAZA` whose days 1-4 stay blank (`[null,null,null,null,0]`, a leading null the
page renders as unfiled, never as zero). Three rows gained the UC name/code the earlier read left blank, which is why
the extractor's `district_fixed` fell 26—2; `total_gap` stays 0, so on no row does the sheet's own total cell
contradict its day columns, and the 3 blank-total rows still carry 987 children between them. No UI string changed:
`dayN`, `cdTranDayCounts` and `cdTranCompRender` derive the day ceiling and every transit figure at runtime, and the
patch greps the transit lines for a hardcoded day or filed-spot figure and aborts if one survives.

### Verification, and what this round did not touch

Figures were not trusted from the patch's own report. `_cap/head_vs_work.py` compares every payload const between
`git show HEAD:index.html` and the working copy by brace span and hash: **exactly six consts differ** -
`CQ` 73,672—74,011, `ICMDD` 124,997—125,232, `NOCD` 10,272—10,627, `NDZD` 26,544—28,178,
`ADV` 485,620—487,022, `CTRAN` 46,209—46,507 emitted block–47,052 object–chars - and four are
byte-identical (`CDLIVE`, `NDCOV`, `TRIG`, `ZDLIVE`). Note the two CTRAN units are different measures of the same
payload, not a contradiction. `check_ctran_intact.py` then proves the current `CTRAN` is hash-identical to the
pre-day-5 backup, so the transit work and the portal work did not overlap.

`verify_dec5_1216.py` is an independent post-apply guard that re-derives every figure from the capture JSONs rather
than importing the patch, so a shared bug cannot certify itself: **51 passed, 0 failed**, including `NDZD` stamped
16-Dec day 5, `ADV.r[43]` identical to `NDZD`, `CDLIVE` still day 4 / 23:04 with `vo == v1+v2+v3+v4` and `zd` still
46,045, the split disclosed as +479, the day-5 window present at all four JS prose sites, no stale 21:15—21:16
escape left, and the day guards (`dN<=4`, `dayN<=4`, `(CDY.dayBasis||1)<=4`) intact rather than widened.
`_jscheck_1216.py` re-checks all 10 inline script blocks separately (the single-file app repeats top-level helper
names across `–script` tags, so a whole-file check would hide a collision): all ok, block 1 at 25,079,242 chars,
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


## Leftovers and approved transit teams re-read (16-Dec-2026, 22:50–23:11)

Owner instruction: *"chief check the opened site of leftovers and approved transit teams data and update
dashboard please."* Both sources were already open in the built-in browser and were read the way they are always
read - the owner's own shared Google sheets through the anonymous GViz / export route, no cookies, no owner
session, nothing written back to either sheet. The leftovers workbook is the one `extract_sbc.py` already owns
(*"Leftovers due to Boycott or Any other reason - details and Status Sheet"*), so this is an SBC re-read rather
than a new module; the transit register is *"10 days SIA Transit"* behind `CTRAN`. One patch carried both:
`_refresh/patch_leftover_transit_1216d.py`, dry first, then `--apply` at 23:11 behind
`_refresh/_bak_index_before_leftoverstransit_20261216_231159.html`.

### The leftovers register moved on one tab, and that tab moved by restating a district

`SBC.read` 2026-12-15T14:17:35+05:00 — **2026-12-16T22:50:48+05:00**; 27 tabs, **3,141 rows** (was 3,116),
33 audit entries, 12 standing notes. Twenty-six tabs are unchanged *as ordered lists* - the installer compares
every non-Dec row on the sanitized key tuple and aborts if one moved - so the whole delta is
**NID Dec 26, 124 — 149 records**.

| NID Dec 26 | 15-Dec read | 16-Dec read |
| --- | --- | --- |
| barrier records | 124 | **149** |
| districts / tehsils / distinct UC codes | 12 / 27 / 122 | **14 / 36 / 141** |
| initial under-5 target | 238,441 | **394,366** |
| covered / Final Still missed / after NA & Ref | 1,109 / 237,332 / 206,832 | **4,168 / 390,139 / 342,487** |
| NA children / rows holding one | 0 on 1 row | **59 on 8 rows** |
| households / areas / teams | 107,137 / 314 / 1,027 | **109,016 / 330 / 1,066** |
| status | 110 not resolved / 7 partial / 7 resolved | **118 / 10 / 21** |

**The headline growth is a restatement, not 25 new barriers.** Bannu's per-UC targets went 68,663 —
**214,800** on 54 — 58 records with covered still 0 - 54.5 % of the tab's target from one district - while
MANSEHRA and ORAKZAI joined the tab for the first time. Province-wide `SBC` therefore moves 4,432,556 —
**4,588,481** target, 827,145 — **830,204** covered, 2,636,725 — **2,789,532** Final Still missed, and
a reader who compares this round with the 15-Dec one without knowing that is what happened will mistake a
baseline edit for 25 fresh boycotts. The page's own framing stays what it has always been: these are **barrier
records, not unique children**, no cross-campaign child total is offered, and `missed` / `postmissed` are the
source's own columns, never derived.

**The 25 added rows are the small part – the tab also rewrote the 124 records it already carried.** Ids held
as the join key (0 dropped, 25 added at `q126`–`q150`, order of the carried set preserved), but all 124
carried rows changed their `target`, and geography moved with them: 37 switched from one named district to
another, 52 from one tehsil to another, 88 from one set UC code to another with 3 losing theirs, and on the UC
*name* column 12 rows gained a register match while 16 lost one – the mirror of `unmatched_geography.u`
23 — 28. No district went between blank and named, so this is re-parenting inside the register rather than
new matching. That is also how
MANSEHRA and ORAKZAI appear: the district sets went 12 — 14 while BAJOUR 1—2, KHYBER 1—3,
KURRAM 1—6, MOHMAND 8—11 and TANK 7—11 absorbed rows. Consequence for anyone trending this
tab: **per-district figures on NID Dec 26 are not comparable row-for-row between the two reads** – only the
record count and the tab total are – so the 15-Dec district table should not be charted against this one
without that caveat. The `day` column went the other way from the coverage columns: 73 — 23 rows carry a
parseable day, and the tab's new `invalid_numeric.day=116` entry is the extractor's own count of day cells that
held non-numeric text and were nulled rather than guessed (blank cells are not counted there). `covered` filled
in the opposite direction, 14 — 34 rows.

The tab's audit note carries the data-quality side rather than the page inventing it:
`campaign_period_match` 116 — **149** with `unrecognized_campaign`=8 gone, `invalid_boycottID`
107 — **122**, `invalid_numeric.day=116` and `unknown_category.why=2` newly present,
`rows_without_geography_skipped` 1,022 — **1,005**, `unmatched_geography.u` 23 — **28**, duplicate
signatures 0. The barrier mix on the tab is Boycott 96 / Security 47 / HR 3 / Unclassified 2 / Other 1, and those
last two rows are exactly what `unknown_category.why=2` is counting.

### The transit register: same approvals, one district listed twice, and a day 5 that opened up

`CTRAN.read` stays `2026-12-16` – the sheet stamps a date, not a time – so the installer proves which copy
is embedded by asserting the day-5 arrays (`[131,99,71,20,1]`, `[42,31,25,5,0]`, `[23,21,17,9,0]`,
`[107,8,35,2]`, `[157,125,103,78,8]`) absent from the file before the swap and present exactly once after, and by
carrying the identical row `[100,80,52,1,6]` (TARU JABBA STOP) twice, as the tab does.

| transit measure | midday read | evening read |
| --- | --- | --- |
| approved register | 19 lines / 618 teams / 1,236 members | **byte-identical** |
| spot rows / spot identities | 534 / 531 | **560 / 531** |
| filed rows / filed teams / children | 447 / 519 / 88,061 | **473 / 549 / 92,643** |
| tab team sum vs district lines | 620 vs 618 | **650 vs 618** |
| day 1 | 446 / 35,398 | **472 / 37,133** |
| day 2 | 444 / 26,872 | **471 / 27,784** |
| day 3 | 419 / 23,861 | **446 / 24,745** |
| day 4 | 104 / 1,895 | **152 / 2,317** |
| day 5 | 6 / 35 | **111 / 664** |
| blank-total rows / their children | 3 / 987 | **28 / 4,547** |
| filed-zero cells | 14 | **41** |

Row by row against the midday read: **453** of the 534 carried rows arrived with the same day array, **80**
extended it (MANSEHRA 20, MARDAN 19, DIKHAN 19, MALAKAND 13, ABOTABAD 7, LAKKIMRWT 1, KHYBER 1) and **1** was
restated rather than extended – NOWSHERA / MANKI SHAREEF / 33202029 / *CAT. D HOSPITAL MANKI SHAREEF*,
`[108, 73, 48]` — `[107, 8, 35, 2]`, so day 2 lost 65 children in place and that spot's second line reads
`[107, 8, 35, 2, 0]`. No spot identity is new, and no other district gained a line: the other 18 districts kept
their **508** rows, so all **+26** are Nowshera listing each of its 26 spots on a second tab line.

**Which part of the growth is first-time filing and which is a second count.** Nowshera went
**1,205 — 5,001** filed children while those other 508 rows went **86,856 — 87,642**, so the
re-listed district supplies **82.8 %** of the province's **+4,582**. Per day, and how much of each rise is
Nowshera's:

| day | KP children | change | Nowshera part |
| --- | --- | --- | --- |
| 1 | 35,398 — 37,133 | **+1,735** | **+1,735**, all of it |
| 2 | 26,872 — 27,784 | +912 | +887 |
| 3 | 23,861 — 24,745 | +884 | +856 |
| 4 | 1,895 — 2,317 | +422 | +240 |
| 5 | 35 — 664 | +629 | +78 |

20 of the 26 spots file on only one of their two lines – 19 because the carried line holds an empty day
array, and MOTORWAY TOLL PLAZA's holds nothing but a day-5 zero – so their children are first-time figures
rather than a second count. Six file on both lines (*SHEERNY KOTAY STOP, CAT. D HOSPITAL MANKI SHAREEF,
DHQ HOSPITAL, HOSPITAL CHUNGI, KABAR BAZAR, TARU JABBA STOP*, the last listed twice with the identical array
`[100,80,52,1,6]`), and the smaller half of those six is the 982 that cannot both be true.

**The duplication is published, not hidden.** At least **982** of the 92,643 filed children are the same spot
filed twice – the smaller half of the six Nowshera pairs that file on both lines. Collapsing each repeated
identity to a single row would
read **91,661** keeping the larger block or **88,624** keeping the other; the page shows the as-read 92,643
because the dashboard follows the sheet exactly, and `cdTranCap` now derives its disclosure sentence at runtime
from the same (district, UC code, spot name) key the patch asserts. What it renders today, verbatim:

> "29 spot rows repeat a spot already listed on the tab (Bannu 3, Nowshera 26), so at least 982 of the children in the day columns are filed twice. The sheet is followed exactly, so those rows are not merged here."

Because that sentence is derived, it shrinks and then vanishes on its own the moment the owner de-duplicates the
tab – it is not a hardcoded accusation sitting in the page. The three BANNU pairs predate this read (they were
already duplicated on the 15-Dec and 16-Dec midday reads) and file nothing, so they contribute 0 children to the
figure while still being named in the row count, and the pre-existing teams clause still reports the
650-vs-618 gap with its "(Nowshera 60 against 30)" detail.

### Registry corrections applied in this write-up

Two things `manual.*` stated wrongly were fixed here rather than carried forward, both found by re-deriving the
figures from the payloads instead of from the previous note.

**`CDLIVE` rows are arrays in the literal and objects on the page.** My 16-Dec write-up said the `CDLIVE`
row-shape note was *"now fixed in the registry"*. It was not – no
registry edit was made that round – so the correction is applied here and the false claim is on the record.
In the embedded literal `CDLIVE.r` is a list of **positional arrays** indexed against `CDLIVE.k`
(`d,dv,tg,...,hv4`), and the statement immediately after the const turns them into keyed objects:

```js
CDLIVE.r=CDLIVE.r.map(a=>{const o={};CDLIVE.k.forEach((x,i)=>o[x]=a[i]);return o;});
```

Both halves of the earlier contradiction were real observations of different stages: `_patch_1215h.py` and every
payload comparison read arrays, while `cdRegRows()`, `cdTranScoped()` and the rest of the page read
`r.d` / `r.tg`. `manual.cday.note` now states the two-stage shape, which is what the next extractor needs before
it touches that const. The figures in the 16-Dec write-up were correct either way.

**`SBC` row ids use `:q`, not `:r`.** `manual.sbc.note` described them as *"campaign ID + ':r' + GViz projection
ordinal"*. Both the installed payload and the pre-patch backup were re-parsed for this write-up: 3,141 and 3,116
rows respectively, and every id in both ends `:q{ordinal}` with the ordinal equal to the row's own `row` field,
running contiguously from 2 (header on row 1) inside each campaign tab. The note now says that, and adds the part
that matters for a future refresh: the ordinal is over the rows the extractor kept, so it is not a pointer that
survives a later edit of the tab. No id changed between the two reads beyond the 25 added NID Dec-26 records.

### What was checked, and what this round deliberately did not do

Nothing in the transit or SBC prose was edited, because every figure on both surfaces is derived from the two
consts at runtime; the installer's consumer sweep instead *rejects* hardcoded values on any line that reads
`CTRAN`, `cdTran*` or `SBC.` (`88,061`, `92,643`, `473 spots`, `560 approved spots`, `day 4 of 10`, and the
rest). `extract_sbc.validate()` runs before anything is written, and the emitted `CTRAN` block's row count is
asserted against `len(payload.spots)`, so a truncated emit cannot land. the master went 28,999,290 — **29,009,987 B** (31,322 — **31,348** CRLF pairs, 0 lone CR, sha1 `5f6b87ab6c`); the `SBC` object literal 932,384 — **939,786** chars, a single physical line so the same in either unit, and the `CTRAN` object literal 46,494 — **48,944** chars normalised to LF where the same span reads 47,040 — 49,516 raw because that block carries 546 then 572 internal line breaks (a unit difference, not a lost byte). All 10 inline script blocks
pass `node --check` on the bundled Electron binary – checked per block, because this single-file app repeats
top-level helper names across `<script>` tags.

Driven in the built-in browser on the local master, zero console messages. Transit panel: 19/19 lines marked
done, "473 / 560 … 17 districts · day 5 of 10 filed", 92,643 at 168.7 per team, the Day-1–Day-10 picker with
days 6–10 reading "none filed", the map caption at "111 of 560 spots filed · Day 5 … recording 664 with 149
approved teams at them", the compliance card at 473 of 560, and the table's pinned total row
560 spots / 650 teams / 37,133 / 27,784 / 24,745 / 2,317 / 664 / 92,643. SBC tab: scope line
"NID Dec 2026 · All reporting areas · 149 records in this view", KPIs 149 records over 14 districts and 141
distinct coded UCs, 118 not resolved / 10 partial, 21 resolved, 390,139 still missed, 4,168 covered in 34 of 149
records, 394,366 target; the district table shows 14 rows plus its scoped total, the priority register 149 rows,
the repeat-UC table 387 rows, and Bannu 58 records / 214,800. The refusal view still blanks honestly, because the
workbook has no NID Dec 2026 refusal tab – that empty state is correct, not a regression. The home hub and
badge re-derive ("NID Dec 2026 · 149 barrier records", New) and the one-page brief and `collectDeckData().sbc`
both carry the new read (`readLbl` 16-Dec-2026). **Not claimed:** no screenshot review
(`NATIVE_BROWSER_VIEWPORT_UNAVAILABLE` while the surface is hidden, so this is DOM verification), and no deck was
regenerated this round – `sbcDeck` downloads a file, so that stays the owner's call.

**Nothing was published.** `push_master.py` owns the stamp, the four-variant sync and the commit, and the owner
has not given publish words for this round, so `preview.html` and `public/index.html` are still unmodified
against `586f139` (28,999,290 B on disk each, sha1 `c0fb4a2433`; git reports them clean because the blobs are the
same content with the 31,322 CR bytes normalised away), and the internal build still carries the pre-round
payloads for the same reason.
The master header therefore still prints "Updated 16-Dec-2026 20:27" under payloads that postdate it: that is the
state `push_master.py` resolves, and running it is a publishing decision rather than a formatting one, so it
stays unrun until asked. One side effect for the owner's awareness: clicking the SBC export buttons during
verification wrote four files into `Downloads`, each named for the scope it exported rather than a temp name -
`SBC_refusal_2026-12-nid_All_reporting_areas_read-2026-12-15-refusal-registers.csv` (195 B), `SBC_refusal_2026-12-nid_All_reporting_areas_read-2026-12-15-refusal-registers.xlsx` (11107 B), `SBC_2026-12-nid_All_reporting_areas_history-all-years_2026-12-16.csv` (20448 B), `SBC_2026-12-nid_All_reporting_areas_history-all-years_2026-12-16.xlsx` (24178 B) - and each stamping the read date of its own register, so the two refusal files still carry
`read-2026-12-15` while the register pair carries `2026-12-16`. They were parsed
to confirm the exports carry the new read, not deleted – that is the owner's directory and only the owner
deletes.

## The 17-Dec trigger re-read: MPQA stays at 55 because feedback is not revalidation (17-Dec-2026, 07:53)

The owner's instruction was *"triggers page is open"*, on the back of the 16-Dec question about 55 answered MPQA
triggers still reading as 55 triggers. The page was re-read from the same signed-in Control Room Trigger Feedback tab,
same route as 16-Dec: NID DEC 26, province KP, UC-wise view (dataview 3), read-only DOM, no export button, no reload,
no cookies leaving the browser, aggregate district counts only.

### What the portal said at 07:53 PKT

The register had shrunk from 511 to **481 UC rows** and the day selector still returned nothing beyond Day 1 - Days 2,
3, 4, 5, 6 and 7 each came back with no UC rows, which is published as an empty query in `TRIG.scopeNote`, never as
zero triggers on those days. `cache/trig_2026-12-17_0753.json` -> `extract_trig.py` -> `out/trig_1217.json` ->
`_patch_trig_1217.py` swapped `const TRIG` (3,485 -> 3,672 chars, backup
`_bak_index.html_before_trig_20261217_075625.html`):

| table | 16-Dec 05:13 | 17-Dec 07:53 | district rows |
| --- | --- | --- | --- |
| MPQA | 48 / 7 / 55 / 55 | **48 / 7 / 55 / 55** (identical) | 17 |
| ICM | 321 / 109 / 380 / 324 | **322 / 107 / 374 / 355** | 34 |
| Admin coverage | 120 / 45 / 165 / 0 | **60 / 50 / 110 / 0** | 26 |

`[flagA, flagB, distinct UCs, feedback]`. The ICM `both` count moved 50 -> 55, so 322 + 107 - 55 = 374 distinct UCs, of
which 355 now carry feedback: pendency fell from 56 UCs to **19**. Per-flag feedback is 306 poorly / 95 missed, which
sums above 355 precisely because a UC flagged by both is counted once in the distinct column. Administrative coverage
halved (165 -> 110) and the portal still keeps no feedback column for it, so it stays labelled *Not tracked* rather
than 110 pending.

Only district-level movement could be mistaken for a register change, so both snapshots were diffed row by row: 17 ICM
rows and 6 admin rows moved and **no district entered or left any table** - the 17-Dec read has the same 77 district
rows as 16-Dec. The admin fall is concentrated: PESHAWAR 21 -> 2, WAZIR-N 19 -> 2, KHYBER 14 -> 3, CHITRALUPPER 10 -> 1,
TANK 6 -> 5, with DIRLOWER the only district up (4 -> 6). On the ICM side WAZIR-N was the outlier - 18 flagged UCs with
**0** feedback on 16-Dec, 19 with 9 on 17-Dec - while BAJOUR 33 -> 31, MARDAN 25 -> 24, SWABI 17 -> 16 and TANK 18 -> 16
showed flagged UCs clearing.

### Why the dashboard still shows 55 MPQA triggers

Because the portal does. The MPQA table is not merely the same total: all 17 district rows carry the identical
`[need improvement, serious, total, feedback]` tuple, 55 of 55 UCs have feedback filed, and only **5** of those 55 are
marked *Ready for Revalidate*. A trigger feedback entry closes the district's answer, not the control room's finding,
so the UC stays on the trigger register until someone revalidates the corrected micro-plan. Reducing the card to 0
would have contradicted the source. `extract_trig.py` still cross-checks the table against `const MPQA` (48 / 7 match
per district), so the trigger count and the readiness-card count cannot drift apart; `_patch_trig_1217.py` additionally
asserts `old.t[0].tot == new.t[0].tot` - an MPQA figure that *did* move would abort the patch rather than be published.

### What was checked before this was believed

The 16-Dec aggregation JS was never saved to disk, so the roll-up was rebuilt from the live leaf headers and then
reconciled three ways: the column map was re-derived per column, the district sums were matched against the portal's own
Total row (167 missed / 563 poorly covered *areas* - area counts, and the only reason they are quoted here is to say
they are not UC counts), and three independent in-page roll-ups of the same table agreed on every field. `_trig_raw_1217.json`
stores district aggregates only; no UC code, name, feedback text or credential is written anywhere.

### Verified in the browser, master only

`index.html` loaded from disk, home tab driven: `#trigAsof` reads "17-Dec-2026 - portal Day 1 selection"; the three chips
read ANSWERED 55 / OPEN 374 / NOT TRACKED 110; the pendency popover tables sum to 48 / 7 / 55 / 55 / 0 pending over 17 rows,
322 / 107 / 374 / 355 / 19 over 34, and 60 / 50 / 110 over 26 with no Feedback or Pending column; the intensity card reads
"55 of 475 assigned UCs flagged (11.6%) - 7 serious in 5 districts - all 55 trigger feedbacks filed" over 17 rows;
`remPend()` returns `{pend: 0, asof: '2026-12-17'}` and the reminder body now says "MPQA trigger - NID Dec-26 (0 UCs pending
in 0 districts)", so the daily EOC-KP mail has nothing left to chase on this trigger. `alertRows()` returns `[]` because
`ALERTC` is deliberately keyed to `mpqa` only - the alert card was already empty on the 16-Dec payload, so that is not a
regression from this patch. `node --check` passed on all 10 inline script blocks and the payload re-parsed from the written
file.

**`preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html` still carry the 16-Dec payload.** Only the
master moved this round; the three clones sync when `push_master.py` runs, which needs fresh typed publish words.

## The 17-Dec second pass: six trigger registers, then the transit and leftovers re-reads (17-Dec-2026, 10:32-11:07)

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

## The 17-Dec coverage read: campaign day 5, and recorded zero dose finally cut from the coverage sheet (17-Dec-2026, 13:01-14:05)

The owner re-downloaded seven things for this round - coverage, ICM HH clusters, ICM supervisor monitoring,
fixed-site, transit-site, the approved special transit points sheet and the SBC workbook - and added the ask
that shaped it: *check the recorded zero dose data from coverage sheet for NID DEC-2026*. Until today the
page could not do that. The 16-Dec register total had to come from the EOC portal's UC-wise coverage view
because no IDIMS district-UC export had been filed for that day, which left two recorded-zero-dose totals on
the page 479 apart and four prose surfaces explaining the split. This read is one export feeding both
consumers, so the split is closed rather than re-worded.

### What the coverage export moved

`C:\Users\HD\Downloads\Export_tbl_controlroom (11).csv` - 56 columns, 4,218 UC-day rows, every row
`ActivityName = NID December 2026`, extraction stamped 17-Dec-2026 13:09 PKT. Three consts move together
because they share that table:

| | previous (15-Dec 23:04 read) | now (17-Dec 13:09 read) |
| --- | --- | --- |
| CDLIVE columns | 28 (`v1-v4`, `hp1-4`, `hv1-4`) | 31 (`v5`/`hp5`/`hv5` inserted after the v4 group) |
| vaccinated all-children (`vo`) | 6,130,122 | **6,362,020** (87.79% of 7,246,620) |
| households vaccinated / planned / visited | 5,301,... / 4,896,681 / 4,885,353 | **5,492,775 / 5,078,845 / 5,064,936** |
| NA / refusals (`rm`) | 811,903 / 44,602 | **841,843 / 49,737** (rm = 891,580) |
| recorded zero dose (`zd`) | 46,045 | **48,646** |
| day totals | v1 2,129,920 / v2 1,910,607 / v3 1,949,533 / v4 193,293 | v1-v3 unchanged, **v4 restated to 193,801**, **v5 added 178,159** |
| districts revised | 24 since the 08:00 read | 15 since the 15-Dec read |

Only the extended-age pair (Peshawar, Khyber) filed days 4 and 5; the other 35 districts are carried at their
day 1-3 figures, which is what `NDCOV.sub` says. Peshawar alone took +144,545 `vo`; Wazir-N +43,124, Khyber
+35,925, Chitral Upper +6,817, Mansehra +1,179 - and four districts went *down* (Mohmand -378, Swabi -10,
Batagram -20, Wazir-S Lower -34), so this is restatement plus filing, not growth. Lakki Marwat lost 3 recorded
zero-dose children. Bannu filed day 1 only.

Two guards earned their keep. `tg`, `tgo` and `left` are **carried**, never re-derived - the build JSON omits
them by design, so the first `KeyError: 'tg'` was the guard working, not a bug. And NDCOV labels districts in
display case (`WAZIR-S Lower`) while CDLIVE carries export codes (`WAZIR-S LOWER`): the join runs through the
same `[^A-Z0-9]+` strip-and-upper the master uses, asserted unique over all 37 districts, after a
`KeyError: 'WAZIR-S Lower'` showed a naive name join drops a district in silence.

`Export_tbl_controlroom (10).csv` (Ext. Age Peshawar/Khyber, `vo` 1,132,368, `zd` 443) stays out of the
district grid, and the reason is now measured rather than assumed: 743 of its 745 `(UCID,Cday)` keys also
appear in `(11)` at different values, so the two files are the same UC-days filed under two activity names.
Summing them would double-count the numerator against a 0-5 target.

### Vintage: `asof` is the campaign day's own date, not the extraction time

The first install of this read stamped `asof 2026-12-17` because that is when the CSV was pulled. The browser
caught it: `decZdNote()` rendered "Day 5 (17-Dec-2026)" against prose that says Day 5 is 16-Dec. The export
settles it - Cday 5 stamps 143 of its 144 rows **16-Dec**, Cday 4 stamps 143 of 144 rows **15-Dec**, the
17-Dec stamps are late corrections to earlier days, and no Cday 6 exists. NID Dec-26 started 12-Dec, so day N
is 11+N Dec: day 4 = 15-Dec, day 5 = 16-Dec.

`index.html` was **restored from `_refresh/_bak_index_before_dec17_1217e.html` and re-patched** rather than
patched a second time on top, so no first-attempt stamp survives anywhere. `read` stays the extraction time
(`2026-12-17 13:09 PKT` / `17-Dec-2026 13:09 PKT`), `asof` the campaign date (`2026-12-16` / `16-Dec-2026`).

### Recorded zero dose now has one number on every surface

`ZeroRt` accumulated per UC-day row over the days a UC filed: **48,646** across 1,318 filing UCs, held at the
published 1,402-UC grain as 1,318 filed + 84 explicit zeros. Against the 16-Dec register, 125 UC rows moved,
net **+2,122** (48,646 - 2,122 = 46,524, the figure being replaced).

Five prose sites carried the old split-vintage caveat and all five were rewritten, not softened - `#adHint`,
the zero-dose overview hint, `ADV.src`, `decZdNote()` and the `cdHint` line under Daily analysis - plus
`CQ.meta['DEC-26-1'].src.admin`. `_patch_1217e.py` asserts the stale strings are *absent* rather than merely
reduced: `portal UC-wise coverage table` x0, `18:36` x0, and every old day bound (`dayN<=4`, `dN<=4`, `n>4`,
`dayOK<=4`) x0. The `cdHint` site was only found because the assert fired on a surviving occurrence: it is a
fifth surface, inside `renderCDay()`, that no screenshot of the zero-dose pages would have shown.

**One payload was missed in that pass and this round caught it in the browser.** `ADV.src` was rewritten to
cite 48,646 while `ADV.r[43]` - the NID Dec 2026 recorded column the Recorded & Covered table actually draws
at runtime - still summed 46,524 from the 16-Dec portal read. So the page contradicted its own source note two
lines below it. `_patch_1217f.py` re-bases that column row-for-row on `NDZD`, which shares `ADV.u` ordinals
positionally (1,402/1,402 verified), and refuses to write unless NDZD grouped by district equals `CDLIVE.zd`
for all 37 districts and both sides re-add to 48,646. The registry rule that follows: *a `src` rewrite that
changes a cited total must move the rows behind it in the same patch, and verification must read the Total row,
not the prose.*

### Held, with the reason - not skipped

- **ICM and the four monitoring tables stay at the 16-Dec portal read.** `CQ.icm`, `ICMDD` and `NOCD` are cut
  from EOC portal report tables, and the portal was not open this round (`list_pages` showed only the live
  Pages build, the transit sheet and the local file). The 17-Dec line-list zips in Downloads did move, and are
  kept as corroboration only: transit 2,567 -> 2,623, supervisor 5,779 -> 5,809, fixed 4,487 -> 4,522, team
  87,433 -> 88,003, cluster households 88,193 -> 90,047 with ruc 1,173 -> 1,198. Those are line-list row counts,
  not the portal's report aggregates, so they cannot stand in for a re-read.
- **SBC stays at the 10:57 read.** A 13:28 GViz re-query returned 2,338/2,352 rows where the installed read
  carries 3,141 and it lost a campaign outright, while every surviving 2026 record was `why = 'Boycott'` and
  95 of 96 NID Dec-26 rows were byte-identical. That is a filtered view of the same sheet, not an owner
  deletion; installing it would delete ~789 barrier records. `const SBC` deliberately keeps
  `"read":"2026-12-17T10:57:56+05:00"` until the filter is cleared.
- **CTRAN is held on an integrity finding.** The 17-Dec read keeps 560 spot rows / 531 spot identities and the
  same 29 duplicated identities, but the Karak block restated its day-1..3 filing history two lines sideways
  (`new[i][6][:3] == old[i-2][6][:3]` for i = 116..122), Karak day-1 moved 159 -> 293, two previously blank
  Takht-e-Nasrati lines now file, one UC was renamed (HARIPUR/31202011 "Abboatabad Adda" -> "Peshawar Adda")
  and the province total went 92,949 -> 93,542. That breaks the documented append-only assertion
  `new[:len(old)] == old`, so the register waits for the owner's confirmation instead of publishing a row-order
  shift as new filing.

### Guards and verification

`_patch_1217e.py` and `_patch_1217f.py` both dry-run by default, keep pure CRLF, and land through a verified
backup. `_jscheck_1216.py` reports **NODE CHECK OK** on all 10 inline script blocks (26,926,939 chars) after
each write. `sources.json` was round-tripped through `json.dumps(indent=1)` byte-for-byte before the registry
edit was written, so the update touches no other entry's formatting.

Browser pass on the local master (`file:///C:/Users/HD/Documents/kp-zero-dose-dashboard/index.html`, reloaded
with `ignoreCache`; no screenshots - the surface was hidden, so this is DOM inspection, not a pixel render):

- **Payloads**: `CDLIVE.day` 5, `read` 2026-12-17 13:09 PKT, `asof` 2026-12-16, 31 keys, 37 rows, `vo`
  6,362,020, `vh` 5,492,775, `zd` 48,646; `NDCOV.day` 5 with `tot[9]` = 1,402; `NDZD` 1,402 rows / 48,646 /
  asof 16-Dec-2026.
- **Daily analysis**: badge "Day 5", day picker `Day 1 ... Day 5 — filed, Day 6, Day 7, Day 8` with value 5,
  KPI strip `37 · 87.79% · 7.8% · 87.8% · 1,076 · 475,181 · 441,042 · 34,139 · 48,646 · 12,599`, 2,477 grid
  rows, and `cdHint` reading "... recorded zero dose: the same export summed per UC, read 17-Dec-2026 13:09
  PKT". The transit day picker still lists `Day 4 — 159 spots / Day 5 — 119 spots`, which is CTRAN's own day
  grain and correctly untouched.
- **Zero-dose family**: `#adHint`, `decZdNote` ("cumulative through campaign Day 5 (16-Dec-2026), read
  17-Dec-2026 13:09 PKT from the IDIMS district-UC daily control-room export"), `decZdSum()` = 1,402 rows /
  48,646 / 37 districts, and `adv`, `zov`, `zreg`, `zcmp`, `zperf`, `zins`, `er` all render 48,646 with zero
  occurrences of 46,524, 46,045 or the old 18:36 stamp. The Recorded & Covered Total row for NID Dec 2026 reads
  **48,646** across 37 districts with `covered` still a dash.
- Console: no messages after the tab sweep.

**The clones (`preview.html`, `public/index.html`, `Zero_Dose_Digitization_Dashboard.html`) still carry the
16-Dec reads until `push_master.py` runs** - the owner's typed "publish" in this request authorises that sync,
commit, push and the Pages byte-identity check.

## The 17-Dec evening round: coverage landed, transit held itself, and the SBC route was found to be loaded (17-Dec-2026, 19:55-20:49)

The same eight asks as the afternoon round, re-issued in the evening: coverage, ICM HH clusters, supervisor,
fixed and transit monitoring from Downloads, the approved special transit points sheet and the SBC workbook in
the built-in browser, and recorded zero dose from the NEOC site. One of the four sources the owner named was
not reachable and one of the files named did not exist tonight, so the round is a mix of an install, two holds,
one no-change and one honest "could not read" - each with the evidence that made it that way.

### Installed: the 19:55 control-room re-capture (`_patch_1217q.py`)

`Export_tbl_controlroom (11).csv` was re-downloaded at 19:55 (1,016,200 B) - the same table as the 13:09 read
already on the page, cut 6h46m later, its newest row stamped 15:38:07 against 13:09:15. Four consts move
together because they share that one table, and `CDLIVE`, `NDCOV` and `NDZD` all re-stamp to 19:55 so recorded
zero dose stays one number at one vintage:

| | 13:09 read | 19:55 read |
| --- | --- | --- |
| districts revised | - | **5 of 37** over 20 cells (CHITRALLOWER, CHITRALUPPER, KHYBER, PESHAWAR, WAZIR-N) |
| `vo` vaccinated all children | 6,362,020 | **6,363,595** (+1,575; 87.79% -> 87.81% of 7,246,620) |
| `vh` / `hp` / `hv` | 5,492,775 / 5,078,845 / 5,064,936 | **5,494,476 / 5,083,167 / 5,068,772** |
| `na` / `ref` / `rm` | 841,843 / 49,737 / 891,580 | **842,188 / 49,744 / 891,932** (`rm` still exactly `na`+`ref`) |
| recorded zero dose `zd` | 48,646 | **48,653** |
| day columns v1..v5 | 2,129,920 / 1,910,607 / 1,949,533 / 193,801 / 178,159 | **2,129,153 / 1,910,857 / 1,951,169 / 194,037 / 178,379** |

**The day columns are not frozen and one moved down.** `v1` fell 767 children while `v2` +250, `v3` +1,636,
`v4` +236 and `v5` +220 rose - and at both vintages the five day columns add to `vo` exactly (re-asserted on
the installed payload, not assumed). A refresh that only carried the newest day would have left day 1
overstated by 767 in the export and in every download that reads it. This is the second time today the
instrument corrected its own history: the 13:09 round restated day 4 upward.

`NDZD` keeps 1,402 UC codes and ordinals with **6 rows moved, net +7**: 33405003 9 -> 16, 33401108 40 -> 34,
37501002 8 -> 10, 37501004 17 -> 19, 37403003 6 -> 7, 33004009 19 -> 20. Per yesterday's registry rule - a
`src` rewrite that changes a cited total must move the rows behind it in the same patch - `ADV.r[43]` moves on
those same six ordinals and reads **48,653 reported across 1,402 cells with `covered` still null in every one
of them**, which is why the Recorded & Covered Total row shows the figure and a dash. No Cday 6 row exists in
the export, so day 5 / as-of 16-Dec stand even though the transit sheet already files a day 6; the page says so
rather than smoothing the one-day gap between the two instruments.

### Held: CTRAN against the 20:05 transit read, after an install had already landed

The 20:05 sheet read is genuinely newer and mostly good: a first day-6 column (32 spots / 371 children), days
1-5 up (92,949 -> 93,812 filed, +863 across 67 of 560 rows), one sheet-side rename (HARIPUR / Haripur Central /
31202011 "Abboatabad Adda" -> "Peshawar Adda"), two previously blank Takht-e-Nasrati lines now filing, and the
approved-teams register byte-identical at 19 lines / 618 teams / 1,236 members. `_patch_ctran_1217r.py`
installed it - **before I re-read the hold note written at 13:27** - and `_rollback_ctran_1217r.py` reversed
exactly that one block swap, proving every byte outside the `const CTRAN` span is unchanged so the 19:55
coverage install survived the undo byte for byte.

The reason is the Karak block, and it is not a row-count quibble: for the seven Karak rows at index 116..122
the new day array opens with the history of the row **two above it** (`new[i][6][:3] == old[i-2][6][:3]` and
`!= old[i][6][:3]`), so Karak day-1 would move 159 -> 293 by row order rather than by anything filed. The same
lag-2 signature sits in the 13:27 capture (`out/ctran_1217d.json`) and again at 20:05, and all nine Karak spot
names are identical between the reads - so the shift is stable while the attribution is not, which rules out a
transient save-time artefact. `_patch_ctran_1217r.py` now runs `shift_report()` over lags 1-3 for every district
before it writes and refuses on `{'KARAK@lag2': 7}`, so the route cannot repeat tonight's install; the same pass
pins the 19 spot rows that file a UC name with no 8-digit code (110 filed children, the identical set in both
reads, never merged or re-coded), `total_blank_rows` 28 / 4,547 children, `district_fixed` 2, `total_gap` 0 and
zero spot rows filing without an approved team. The master therefore still renders the 13:09 register and the
browser confirms it: `Day 1 - 472 / Day 2 - 471 / Day 3 - 446 / Day 4 - 159 / Day 5 - 119` spots, Day 6
**none filed**. Waiting on the owner's reading of the Karak block - re-pasted columns or a real re-attribution.

### Held: the 19:57 SBC re-read is a second filtered view, and the route behind it was stale

Two findings, one of them about a fault that had nothing to do with tonight's data.

**The read.** The 19:57 GViz pull returned 2,503 rows against the 3,141 installed - the same 27 campaign tabs,
no tab emptied, no tab added, while four 2026 tabs collapse to a handful of rows (2026-02-nid 186 -> 1,
2026-09-snid 169 -> 2, 2026-05-snid 162 -> 4, 2026-04-nid 155 -> 27). A narrowed selection over 638 records that
keeps every campaign id and every allowlisted column is precisely the shape `extract_sbc.validate()` cannot see,
so installing it would have deleted 638 barrier records and printed a clean 27-campaign build. `const SBC` keeps
`"read":"2026-12-17T10:57:56+05:00"` and its 3,141 rows. `patch_sbc.py` now reads the const back out of the
master bytes (`published()` / `counts()`) and refuses in `guard()` when a campaign drops to zero rows or shrinks
unless that campaign is named on `--allow-shrink` - a real owner deletion stays possible, a filtered read is not.

**The stale template.** `_refresh/sbc_block.html` was still the 15-Dec 14:32 file at 35,741 chars while the
installed SBC script block is 1,160,404, because `patch_sbc.py` replaces **both** marker blocks wholesale. One
`--apply` would have deleted the 16-Dec refusal-cluster and PMC UI - all 19 functions behind it (`rbars`,
`rdistricts`, `refusal`, `rfootRows`, `rgeo`, `rkpis`, `rrows`, `rscale`, `rscoped`, `rsheets`, `rstats`,
`rstem`, `rwarn`, `sbcAgg`, `sbcDts`, `sbcFlags`, `sbcMatch`, `tLblOf`) - and reported the same clean build line.
`_resync_sbcblock_1217r.py` regenerated the template from the marker blocks inside the master itself (234,144
chars, the stale copy kept as `_bak_sbc_block_before_1217r.html`) and proves it lossless by idempotence:
`build()` on the published payload returns `index.html` byte-for-byte (29,022,961 bytes, 27 campaigns, 3,141
records), so the next re-read changes only `const SBC`. Getting that assert to pass took two real fixes - the
extraction was leaving the END marker inside the script text, and the first lossless attempt came out +10 bytes
because `build()` re-emits the opening `<script>` tag around the split point, so the template must carry the body
only.

### No change: the 20:04 refusal-cluster workbook

The owner re-downloaded `Ref Clusters & PMCs May to Nov 2026 (1).xlsx` at 20:04 (686,564 B). `extract_refc.py`
turns it into 148,282 bytes that are **data-identical to the embedded `const REFC`** - 1,124 campaign x UC
cluster rows folded from the same 12,672 team rows (May 323 / Sep 413 / Nov 388), 976 PMC rows (277 / 356 / 343),
439 UC codes over 15 districts, three campaigns, `geo` drift `{}`, the same two parse notes - with only `read`
(2026-12-15T20:08:37 -> 2026-12-17T20:43:17+05:00) and parse elapsed (2.2 -> 1.2 s) differing. Proof kept as
`out/refc_1217_2004.json`. Nothing was installed; a re-download is not an update.

### Could not read: the NEOC page and the transit-site report

- **Recorded zero dose from the NEOC site did not happen.** The tab the owner opened was at the EOC login page,
  and driving an authenticated session is off-limits regardless. The 48,653 above came from the owner's own
  19:55 IDIMS export instead - the better instrument for it anyway, since it is UC-grain and ties to `NDZD`.
- **There is no transit-site monitoring export tonight.** Downloads at 19:59-20:02 hold four ICM families
  (cluster-11, supervisor-10, fixed-12, team-24, each in a full and a scoped copy); no
  `ICM_Transit_Site_Monitoring*` file exists for 17-Dec. `NOCD.tr` stays 2,567 and no report table moved,
  because `CQ.icm`, `ICMDD` and `NOCD` are cut from portal report tables and the portal was not open.
- **The line lists moved and are corroboration only** (`out/_icm_cmp_1217p.txt`): cluster households 88,193
  published -> 90,390 (13:15 read 90,047, +343), `rc` 198,475 -> 203,793, `rv` 180,561 -> 185,552, `ruc`
  1,173 -> 1,199; team 87,433 -> 88,194, supervisor 5,779 -> 5,832, fixed 4,487 -> 4,528. Those are row counts
  from line lists, not the portal's aggregates, so they cannot stand in for a re-read - but the direction is
  consistent and the scoped `x` copies (69-267 UC keys, 1,008-15,695 rows) are the same filtered-view shape the
  SBC sheet showed an hour earlier, which is now a pattern worth naming: **an ICM/NEOC export can be a filter
  of its own form, and nothing in the file says so.**

### Seen, not ingested: the catch-up tables

`Export_tbl_catchup (2).csv` (1,315 rows, 36 districts, 1,293 UCs, Cday 1-2, newest stamp 19:51:40) and
`Export_tbl_aftercatchup.csv` (405 rows, 16 districts, 329 UCs, newest 19:37:39) both arrived at 19:56 for NID
December 2026. They carry their own measure families (`CCovNA059`, `CNewBorn`, `CFixSite059`, `CTransit059`,
`PersistentlyMC*`) and no payload on the page draws them, so they were profiled and left alone rather than
fitted to an existing card. `More than 8 AICs.xlsx` (20:24, 114 UC rows x `# AICs` over three column groups plus
an 8-and-above / 10-and-above / 12-and-above pivot) arrived the same evening and is likewise unregistered.

### Guards and verification

`_jscheck_1216.py` reports **NODE CHECK OK** on all 10 inline script blocks after each write; the master is pure
CRLF at 29,022,961 bytes. `sources.json` round-trips byte-for-byte through `json.dumps(indent=1)` and
`_add_sources_1217r.py` hashes all 58 entries before and after, so four notes moved (`manual.cday`,
`manual.ctran`, `manual.sbc`, `manual.refc`) and 54 are provably untouched. Browser pass on the local master
(DOM inspection, not a pixel render): `CDLIVE.read` 2026-12-17 19:55 PKT, `NDZD` 1,402 rows / 48,653 / day 5 /
as-of 16-Dec, ADV, `zov`, `zreg` and the prose stamps agreeing, the transit day picker at 5 columns, and no
console messages after the tab sweep.

**Master-only until the owner says so** - the wording as it stood that evening. `preview.html`,
`public/index.html` and the internal build still carried the 17-Dec 13:09 coverage read
(`preview.html` and `public/index.html` at 29,010,605 chars each, the internal build at 29,180,465, all three
unmodified at HEAD `6a2d9f0`) while `git status` showed 7 insertions / 7 deletions in `index.html` alone. The
owner's message that night listed sources to check and update, not words authorising a publish, so
`push_master.py` waited - and cleared when the publish words came: that round went out under the
17-Dec 21:40 stamp as `ae0f5f6`, and the four variants were byte-identical again.

## 17-Dec-2026 22:19 - the SBC re-read published on "publish please"

The owner restated the boycott / access-barrier workbook during the day and asked for it in. Three reads
were refused before one was accepted, and the route that would have installed it was itself found unsafe -
both are written up in the SBC section above (`Restated by the core team on 17-Dec-2026`).

* **Installed**: `extract_sbc.py` -> `_refresh/out/sbc.json` (940,735 B, read `2026-12-17T22:19:02+05:00`,
  27 tabs, 3,145 rows) -> `patch_sbc.py --apply`, which took the master from 29,024,646 to 29,025,657 bytes
  by swapping the `const SBC` literal alone. The pre-install master is kept as
  `_bak_index_before_sbc_20261217_222318_342546.html`, which is what `_sbc_rddiff_1217p.py` diffs against.
* **Guard**: `guard()` cleared without any `--allow-shrink` being offered, because no campaign lost records.
* **What moved**: only `2026-12-nid`, 149 -> 153 records. 26 tabs are identical in row count *and* in every
  numeric sum, so each KP-wide delta equals the NID tab's: target 4,588,481 -> 4,590,298, covered 830,204 ->
  831,706, known still-missed 2,789,532 -> 2,789,830, status 1,547/342/1,226/26 -> 1,549/340/1,230/26.
  The 4 new rows are Security barriers (KHYBER/Bara, KHYBER/Tirah Maidan, KURRAM Central x2), so KP-wide
  Security goes 1,995 -> 1,999 and every other reason category holds. Six older records were restated on
  status only - four closed to Resolved, one to Partially resolved, one reopened to Not resolved - which is
  why the tab's NID Dec-26 mix reads 120 / 8 / 25 not resolved / partial / resolved against 118 / 10 / 21.
* **Untouched**: `const REFC` stays at the 15-Dec 20:08 read (1,124 rows, 3 campaigns) - the refusal-cluster
  workbook was not restated today - and no other payload, prose figure or transit register moved. Every SBC
  consumer derives from `const SBC`, so no hard-coded number needed editing.
* **Verification** (`_sbc_gate_1217q.py`, browser pass on the local master): all four builds pure CRLF with
  one stamp, the trio byte-identical at 29,025,657 B (md5 `10c12beb8d04…`), the internal build at
  29,195,604 B, 10 inline script blocks syntax-clean in each, and the hand-built SBC anchors still present
  (`window.SBCAGG` x8, `sbcDeckData` x2, the `hsSbc` hub-alarm statement, 4 `hhSBCa` markers). In the
  browser the home SBC tile reads *153 NID Dec 2026 barrier records* with `ALARM 120 barriers not resolved /
  114 no outcome entered`, all five SBC views draw (14 district rows + totals, 153 UC rows), and
  `window.SBCAGG({live:true})` returns `{n:153, open:120, partial:8, resolved:25, missed:390437,
  covered:5670, target:396183}` - the same figures the deck bridge publishes. DOM inspection, not a pixel
  render.
* **Synced and published on the owner's typed "publish please"**: `push_master.py` (dry-run proof first,
  then the real run) carried the master into all four variants under `Updated 17-Dec-2026 22:34`, and
  `version.txt` records the re-read. `preview.html`, `public/index.html`, `Zero_Dose_Digitization_Dashboard.html`,
  `state.json` and this round's `_refresh` tooling (`patch_sbc.py`, `sbc_block.html`, `extract_sbc.py`) go in
  the same commit; the poller logs stay uncommitted as usual.
* **Live** (`_pages_1217p.py`, 22:43 PKT): `origin/main` is at `353f15a` and the Pages body is byte-equal to
  the local master - 28,981,900 chars LF-normalised, md5 `a5ba7eed2ba7…` - with `stamp-2234`, `sbc-read-2219`,
  `nid-q153`, `sbc-derived`, `sbc-alarm-div` and `deck-bridge` all present and neither stale marker (the
  21:40 stamp, the 10:57 read) found. Driving the published page rather than the local file: stamp
  *Updated 17-Dec-2026 22:34*, home tile *153 NID Dec 2026 barrier records / 1,124 refusal cluster rows -
  3 rounds / 976 still-refusal PMC rows*, `hhSBCa` = *120 barriers not resolved, 114 no outcome entered*, and
  all five views draw - overview KPIs *153 records, 14 reporting districts, 145 distinct coded UCs*, register
  14 district rows plus 153 UC rows, refusal correctly empty for NID Dec-26 above its three-round campaign
  table, history 27 campaign rows plus 387 repeat-UC rows, brief 8 district rows - with no console messages.

## The 18-Dec round: the Karak transit hold resolved on the tab's own evidence, and three re-reads that moved nothing (18-Dec-2026, 09:40-10:40)

Two asks in one round: *"please resolve karak transit row issue from 116-122"*, then a sweep of everything open
for a data update - Downloads, the NEOC trigger page, the leftovers sheet and the transit sheet. The first
closed without waiting for the owner's reading, because the tab carries the evidence itself, and CTRAN is now
installed at `read 2026-12-18`. The sweep found nothing else worth installing, and each no-change is a diff
rather than an impression.

### The Karak paste: 116-122 and 114-120 are one window seen from either side

The 17-Dec hold was written from the **receiving** side - `new[i][6][:3] == old[i-2][6][:3]` for i = 116..122.
The 18-Dec read reproduces it, and the extractor now names the **displaced** side: `shift_runs()` calls a row
displaced when it contradicts the history published against its own spot name **and** the row two below it
reproduces that history, so the run returns `(114, 120, lag 2)`. Payload rows 114-120 are the seven Karak spots
whose figures were pushed down; the misplaced copies are the lines the owner counted at 116-122. Same window, two
counting conventions, and the disclosure publishes both - because the paste begins two rows early, rows 114-115
hold copies of **NOWSHERA CAT. D HOSPITAL MANKI SHAREEF** and **NOWSHERA KABAR BAZAR**, which is what "the copy
reaches back into NOWSHERA" means.

**Re-keying, not reverting, is the reading the data supports.** Pulled back onto its own name, each of the seven
rows reproduces its published day-1..3 history and adds genuinely new day-4/day-5 figures (`[25,23,35] ->
[25,23,35,13,0]`, `[18,2,7] -> [18,2,7,2,1]`). Left as-filed, the same seven rows would have published Karak at
**739 children** - double-counting two Nowshera spots and crediting Karak with 316 children none of its spot
names ever filed. KARAK therefore moves **387 -> 423** (+36 across 7 re-keyed rows), and the two
Takht-e-Nasrati lines that appeared to "start filing" in the held read go back to unfiled; the browser confirms
both read **never**. Nothing was merged - the 29 repeated spot identities and their double-filed children publish
exactly as the tab lists them, per the standing rule.

### Installed: the 18-Dec register (`_patch_ctran_1218e.py` payload at 10:26, `_patch_ctran_1218f.py` wording at 10:29)

| | 17-Dec 13:09 register (was live) | 18-Dec read, after repair |
| --- | --- | --- |
| spot rows / identities | 560 / 531 | 560 / 531 - same order, same 29 repeats |
| filed spots | 473 | **492** |
| filed children | 92,949 | **96,469** (+3,520; as-filed the same tab reads 96,785) |
| day 1 | 472 spots / 37,133 | **492 / 38,327** |
| day 2 | 471 / 27,784 | **492 / 28,407** |
| day 3 | 446 / 24,745 | **469 / 25,434** |
| day 4 | 159 / 2,471 | **190 / 2,737** |
| day 5 | 119 / 816 | **170 / 1,034** |
| day 6 | none filed | **67 / 530** - a first day-6 column |
| approved-teams register | 19 lines / 618 teams / 1,236 members | byte-identical |
| districts filing | 17 of 19 | 17 of 19 |

100 of the 560 rows arrived with a changed day array (NOWSHERA 26, MARDAN 19, KOHAT 13, MALAKAND 13, HARIPUR 10,
HANGU 7, KARAK 7, LAKKIMRWT 2, WAZIR-N 2, KHYBER 1) and one row was renamed at source (HARIPUR / Haripur Central
/ 31202011 "Abboatabad Adda" -> "Peshawar Adda"). The audit still holds every invariant the hold note pinned -
`district_fixed` 2, `total_gap_rows` 0 / `total_gap` 0, `total_blank_rows` 28 carrying 4,547 children,
`zero_team_rows` 0, `zero_cells` 68 - and `repair_untested` is empty, which is the whole precondition: the tab
kept 560 rows in the same order with the same (district, UC code, spot type, teams) identities, so row-index
continuity exists to test. Had a row been added or removed anywhere, `repair()` reports every district untested
and publishes the tab as-read instead of re-keying anything.

### Two restatements outside the run - published, disclosed, not smoothed

`repair()` then classifies every row that *still* contradicts its own published history once the runs are
re-keyed, and refuses to guess between the reasons a row can do that:

* **NOWSHERA rows 91 and 92 - a twin.** Each row's new figures reproduce what a **second listing of the same
  spot** files (row 537 and row 538), so the tab simply kept its two copies in step: **105 children and 80
  children are counted twice**. They publish, because the sheet is followed exactly.
* **WAZIR-N row 532 - a new figure.** DHQ Hospital Miranshah had filed `96, 98` and files `24, 31, 10, 14`, with
  no twin and no other spot's history behind it, so the cell is followed and the district moves **337 -> 236**.
  Chashma CP Miranshah extends `72, 71` -> `72, 71, 14, 0` in the same district, and the two reconcile exactly:
  -115 + 14 = -101.

Both sentences render in the new disclosure slot `#cdTranFix` under the transit KPIs. Each line opens with the
district key the extractor wrote it for, so a scoped view carries only the corrections belonging to the rows it
is showing - Karak's pane hides the Nowshera and Waziristan lines. The consumer terminates each line once
(`dot()` appends a period only when one is missing) so the closing sentence reads as a sentence: the sheet's own
cell is followed, therefore a corrected figure **replaces** the one published earlier instead of adding to it.

### The sweep: three sources open, none of them moved

* **Downloads** - nothing newer than 17-Dec 22:23. The two files at that minute are `Ref Clusters & PMCs May to
  Nov 2026 (1).xlsx` (686,489 B), already the REFC source and re-extracting byte-identical, and
  **`Resource Plan KP NID-DEC-26 fed.xlsx` (528,421 B) - a new file with no registered consumer**, flagged to the
  owner rather than ingested.
* **Leftovers / SBC sheet** - the GViz re-read at 10:35 PKT is byte-identical to the installed payload in rows,
  audit, campaigns and notes (27 tabs, 3,145 rows, 940,735 B); only the read timestamp moved, so no install. The
  baseline is kept as `out/sbc_1217_installed.json` and the re-read log is `_sbc_read_1218b.txt`.
* **NEOC `/trigger`** - the MPQA area register on the page equals the published `TRIG.t.mpqa` exactly (48 poorly
  / 7 missed / 55 open / 55 feedback across 17 districts). The live **area-grain** ICM totals have moved since the
  17-Dec 10:32 export printed 563 / 167 - now **567 poorly / 165 missed / 419 feedback of 732 (57.24%)** - but
  TRIG publishes the **UC-grain** register built from the owner's `/trigger/feedback` export, so refreshing it
  needs a fresh export, not a page read. No install.
* **Transit sheet** - became this round's CTRAN install.

### Verified, deliberately not published

All 10 inline script blocks pass `_syntax_check.py` (Qoder's own Node), and the master is pure CRLF at 29,028,078
B / 29,015,723 chars (31,417 CRLF, 0 bare LF). The browser drove `#cday` -> special approved transit teams:
register read 2026-12-18, KPIs 618 teams / 1,236 members / 19 of 19 district lines / 492 of 560 spots filed over
17 districts at day 6 of 10 / 96,469 children (168.9 per team over the 571 teams on filed rows), the day picker
matching the extractor's per-day spot counts, both Takht-e-Nasrati rows reading "never", `dblPeriod:false` in the
disclosure, and the Karak-scoped view showing 423 with the other districts' lines hidden.

Nothing synced, nothing pushed. `preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html`
still carry the 17-Dec 22:34 trio (29,013,302 chars, md5 `10c12beb8d04`) and the internal build is 29,183,162
chars (`bbe5c41cd6a6`) - 2,421 chars behind the master, because the round waits on the owner's typed publish
words and `push_master.py` remains the only sync route.

## The 18-Dec evening round: a seventh transit day opens, and the core team restates five Khyber SBC rows (18-Dec-2026, 18:18-18:40)

One instruction, both sheets, with publishing attached: *"check spreadsheet for approved transit points and SBC
spreadsheet for updates, both are opened in built-in browser. Publish the changes when done."* Both re-reads moved,
both were installed into `index.html`, and the sentence carries its own authorization, so this round also syncs.

### Transit (`_patch_ctran_1218i.py`, backup `_bak_index_before_ctran1218i.html`)

The morning register is still the live one at `read 2026-12-18`, which is why the patch identifies the block it is
replacing by the **morning `rest` text** rather than by the read date - both rounds carry the same date.

| | 18-Dec 10:26 install | 18-Dec 18:19 read, after repair |
| --- | --- | --- |
| approved-teams register | 19 lines / 618 teams / 1,236 members | byte-identical |
| spot rows / identities | 560 / 531 | 560 / 531 - same order, **0** geography changes |
| filed spots / teams | 492 / 571 | 492 / 571 |
| filed children | 96,469 | **96,979** (+510) |
| day 1-4 | 492/38,327 - 492/28,407 - 469/25,434 - 190/2,737 | unchanged |
| day 5 | 170 spots / 1,034 | **173 / 1,054** |
| day 6 | 67 / 530 | **97 / 788** |
| day 7 | did not exist | **48 spots / 232 children** - the column opens |
| repeats | 29 identities / 3,873 children | 29 / 3,873 - published, disclosed, not merged |
| code-less rows | 19 | 19 |
| audit | blank rows 28 / 4,547 children, `zero_cells` 68 | blank rows 28 / **4,571** children, `zero_cells` **75** |

67 rows arrived with a longer day array (DIKHAN 20, MARDAN 19, MALAKAND 13, ABOTABAD 10, NOWSHERA 4, LAKKIMRWT 1)
and every one of them **gained** - no row lost a child. 5 more rows changed without moving their total because they
appended a **day-7 zero**: MARDAN/THQ Takht Bai and MALAKAND's CH Thana, Kandao Checkpost, Shin Gat Palai
Interchange and Gudar Kale Checkpost. Those five matter for the day picker: they are filed at day 7 with 0 children,
so `day_spots[7]` is 48 while only 43 of them added anything. The patch proves the earlier days are untouched
(`nsp[n][6][:len(es[n][6])] == es[n][6]` for every changed row), so no filed day was restated downwards on the sly.

Per-district filed children: ABOTABAD 5,495 -> 5,655, DIKHAN 2,266 -> 2,442, LAKKIMRWT 122 -> 139, MALAKAND
3,713 -> 3,752, MARDAN 4,629 -> 4,730, NOWSHERA 7,909 -> 7,926.

**The Karak repair runs unchanged, and that is the finding.** Rows 114-120 are still filed two rows below the spots
they belong to, so `shift_runs()` returns the same `(114, 120, lag 2)`, 7 rows re-key, 2 tail rows return to the
figures the previous read held, and the 316 children sitting on the two Nowshera copies still come off. KARAK
publishes **423**, and the as-filed tab would have said 739. `repair_untested` is empty again: the tab kept 560 rows
in the same order, so row-index continuity existed to test.

**`rest` is legitimately empty this round, so the disclosure shrank on purpose.** `repair_restated` came back `[]` -
no district changed a figure already published. The two morning restatements (NOWSHERA rows 91/92 as a twin, WAZIR-N
row 532 as a new figure) are now the installed history, so `restatement_lines()` has nothing left to flag. The
consumer at `cdTranKpis` splits `CTRAN.rest` on `' | '` and simply renders no restatement lines for an empty string,
and the scoped `keep()` filter plus `dot()` terminator are untouched, so no page code changed for this read - only
the Karak `fix` sentence, which is identical text on a new read.

### SBC (`patch_sbc.py --apply`, literal-only swap)

Read 2026-12-18T18:18:18+05:00: **27 campaigns and 3,145 records - both unchanged**, no tab gained or lost a row, so
the shrink guard and the filtered-read guard both had nothing to refuse. What moved is five **NID Dec 26 records,
all KHYBER**, restated at source between the 10:35 and 18:18 reads:

| UC code | tehsil | target | covered | missed | hh |
| --- | --- | --- | --- | --- | --- |
| 33401108 | JANBAZ B | 38 -> **75** | 22 -> **45** | 16 -> **30** | - -> **42** |
| 33401123 | TAUDA CHEENA | 34 -> **54** | - -> **0** | 34 -> **54** | - |
| 33401113 | MILWARD A | 64 -> **162** | - -> **19** | 64 -> **143** | - |
| 33401112 | MASTAK | - | - | - | - -> **142** |
| 33405005 | TIRAH MAIDAN | 510 -> **1,040** | - -> **0** | 510 -> **1,040** | - -> **689** |

Roll-up: target **+685** (4,590,298 -> 4,590,983), covered **+42**, missed **+643**, households **+873**, post-NA
missed **+34**. Three records received their first `covered` value, and two of those are keyed **0** rather than
left blank, so the register shows `1,040 / 0 / 1,040` for TIRAH MAIDAN - a genuinely reported zero, distinct from
the 115-odd records that still carry no coverage figure and read as a dash. The only audit delta is NID Dec 26
`invalid_numeric.day` 116 -> 117 (one more day cell holds non-numeric text); `duplicate_safe_signature_groups`,
`rows_without_geography_skipped` 1,005 and `unmatched_geography.u` 29 all hold.

### Verified before publishing

`_syntax_check.py` on all 10 inline blocks (Qoder's own Node) returned rc 0 for each, and the master is pure CRLF at
29,027,922 B / 29,015,567 chars (31,417 CRLF, 0 bare LF). The browser drove `#cday` -> special approved transit
teams: `register read 2026-12-18`, **492 of 560 spots filed**, **96,979 children recorded**, the day picker offering
and correctly reporting **day 7** at 48 spots / 232 children, both Takht-e-Nasrati lines still reading **never**, and
the Karak-scoped view at 423 with the other districts' disclosure lines hidden. The SBC priority-register view shows
the restated `TIRAH MAIDAN 33405005 ... 1,040 / 0 / 1,040` row against `Read 2026-12-18T18:18:18+05:00`.

## The 18-Dec zero-dose round: the portal summary sheets land recorded 50,159, and December files a covered column for the first time (18-Dec-2026, 18:41-18:42)

The owner's instruction was to check the summary sheets downloaded in c:/downloads for zero dose reported and
covered for NID DEC-2026. Two files arrived a minute apart and both were used; nothing else in Downloads was
newer for these datasets.

- `summary_NID DEC 26_2026-12-18_064055.xls` - UC-wise, 1,402 rows, file stamp 2026-12-18 18:42
- `summary_NID DEC 26_2026-12-18_064048.xls` - district-wise, 37 rows, file stamp 2026-12-18 18:41

Both are the portal's advance report for the round in progress: cumulative through campaign Day 7, as-of
18-Dec-2026 (NID Dec-26 started 12-Dec, so day N is 11+N Dec). They are a different instrument from the IDIMS
district-UC daily control-room CSV behind CDLIVE/NDCOV, and they carry a covered column that instrument never
filed for December. The UC-wise and district-wise files agree on both totals, which is what made the pair usable.

### Installed (`_ndzd_1218.py --apply`, backup `_bak_index_before_ndzd1218.html`)

- NDZD re-based onto `[ordinal, recorded, ucCode, covered]` from the 18-Dec read: **50,159 recorded**, 1,301 UCs
  non-zero, 101 explicit zeros, 37 districts, as-of 18-Dec-2026, campaign Day 7.
- ADV.r[43] - the NID Dec 2026 recorded column on Recorded & Covered - re-based row-for-row on the same ADV.u
  ordinals, so the table and its own source note carry one figure. ADV.sm['NID Dec 2026'] reads d 2026-12-18 over
  n 1,402 with f 30 covered-filing UCs, and ADV.src cites the summary export instead of an advance report.
- The covered column is carried at UC grain only: **283 children over 30 UCs in 2 districts - HANGU 194,
  KURRAM 89**. `decZdRows()` maps `cD:x[3]` and `decZdSum()` returns cov / covUc / covD, which feeds the zero-dose
  strip cards and the register panel.

### Withheld, and why

The 283 is not this round's covered figure on any comparison surface. ADV's covered cells stay null, the Recorded
& Covered grid renders a dash for NID Dec 2026, the deck reads "Recorded only", and the NOT COVERED card renders a
dash rather than 49,876. The reason is the export's own shape: covered writes 0 for a district that has not filed
it, so 35 districts' zeros cannot be told apart from a real nil, 283 of 50,159 (0.56%) measures reporting lag
rather than children reached, and any share, not-covered count or district ranking built on it would be a
fabricated statistic. This is the treatment SNID Nov 2026's first covered column got when it arrived.

### Two vintages, disclosed instead of resolved

- NDZD / ADV: 50,159, read 18-Dec-2026 18:41-18:42 PKT, day 7, UC grain.
- CDLIVE / NDCOV / CQ: 48,653, read 17-Dec-2026 19:55 PKT, day 5, day-attributed. Those consts were left
  byte-identical on purpose - the summary export has no day dimension, so it cannot refresh a day grid.
- the +1,506 gap is 456 UC rows that moved and exactly 2 that fell: `33006011 140 -> 137 (-3)` and
  `36302011 171 -> 53 (-118)`. At district grain 29 rose, 7 held and 1 fell - TANK 882 -> 784 (-98).
  Keeping only the newest total would have hidden three restatements inside a rise.
- 24 of the export's tehsil labels disagree with the register's (Abbotabad UCs come out as LORA / LOWER TANAWAL,
  Dassu as HARBAN BHASHA / KANDIA / SEO, Palas as BATAIRA). The install kept the register's geography and left the
  export's spellings in the capture, because re-labelling tehsils would move every tehsil-level join that sits
  outside this round's scope. The UC codes and the 1,402 ordinals are identical between the two reads.
- Prose surfaces naming both reads: `decZdNote`, `cdHint`, the hzd strip's `.syncpn`, the deck's "How to read"
  card, and ADV.src. The old one-read-feeds-both sentences are gone and the STALE gate keeps them gone.

### Verified

`_ndzd_1218.landed()` re-parses the finished bytes and proves NDZD, ADV, CDLIVE, NDCOV and CQ against every
literal figure the new prose asserts; the count gates hold the superseded read's name at its stated mentions;
`node --check` passes on the 4 script blocks carrying patched JS (0, 6, 7, 9) through the Qoder Node binary; and
in the reloaded page `decZdSum()` returned {rep:50159, n:1402, fil:1301, cov:283, covUc:30, covD:2, dists:37} with
no console errors, the strip cards read 50,159 / 283 / dash / dash, ADV rendered 1,402 UC rows with covered as
dashes and the note "44 campaigns - 2022-2026 - register as of 2026-12-18", and cdHint carried the 50,159 against
48,653 sentence. The register deck's Dec-26 source line resolves from the live payload to "Recorded only: the
UC-wise summary coverage export for NID Dec 2026 of 2026-12-18: whose covered column is not installed as a round
figure, because the export writes 0 wherever a district has not filed it" - ADV.r[43]'s covered cells are all
null, so `smCov` is false and the conditional takes the "only" branch. The PPTX binary was not re-downloaded this
round. Measured on the same page: `JSZip.generateAsync` resolves, but pptxgenjs `write()` never completes
while `document.visibilityState` is `hidden` - no `requestAnimationFrame` callback fires at all - so nothing
lands in Downloads. That is an environment limit on the same deck path that produced files in earlier
rounds, not a changed code path. Slide *content* was captured instead, by wrapping `PptxGenJS.prototype.addSlide`
and each slide's `addText`/`addTable`, which is the route that found the contradiction below.

### The deck contradicted its own source line, and was patched (18-Dec, after the payload install)

Capturing the deck's text rather than its binary showed the register deck still attributing the covered dash to a
source that had not reported: "covered not yet reported" on the province KPI caption, the province scope line, the
province "Total:" line and the Recorded & Covered chart title, "no covered figure yet" on the How to read Covered
card and the division/district footnote. Several of those sit on the same slide as ADV.src, which says the column
does exist and writes 0 wherever a district has not filed - so the deck argued with itself about the very round this
task was set for.

`_src_1218c.py` (11 anchors, `--apply`, then `--repair` for the two typos it shipped with) fixes the attribution
without installing the withheld column anywhere:

- Summary-sourced rounds (`ADV.sm`) now read "covered not installed as a round figure". A round whose source truly
  has no covered column keeps the old wording, so nothing is overstated in the other direction.
- The Recorded & Covered chart title spans a whole selection, so it names no cause at all: "no covered figure
  installed for this round" / "... in this selection".
- The How to read Covered card for the round NDZD actually holds quotes the filed column through a new
  `zdHold(camp)` -> `decZdSum()` helper, so the figures are read at run time under the page's own geography filter
  instead of being typed into the deck: "files 283 covered on 30 of 1,402 UCs but writes 0 where a district has not
  filed, so it is not installed as a round figure: a dash here is not a measured nil." Nothing on any slide divides
  by it, ranks districts on it, or prints a per-district covered figure. Division and district slides stop lying and
  print nothing more.
- The all-rounds deck's typed "for SNID Nov 2026" became a derived list of the 2026 rounds in scope that carry no
  installed covered figure.

Verified in the reloaded local page: `zdHold('NID Dec 2026')` returns cov 283 / covUc 30 / n 1,402 / covD 2 /
dists 37 and `zdHold('SNID Nov 2026')` returns null. The campaign deck rebuilt to 48 slides in which "covered not
yet reported" and "no covered figure yet" occur zero times, "covered not installed as a round figure" 47 times, and
the derived 283 / 30 / 1,402 sentence once. The all-rounds deck rebuilt to 50 slides with zero stale claims; its own
2026 line takes the covered branch (36,085 recorded, 69.5% covered), so its new fallback is proved present in the
bytes and syntactically live rather than printed. Both moved `<script>` blocks pass `node --check` through the
Qoder Electron binary - that gate, not a prose assert, is what caught a dropped `)` in the card ternary and a
dropped `'` in the province total line, both recorded in the script's `REPAIRS`.

### Held at the time, published on the owner's next word

The owner's words named sources to check, not a publish, so at the time this section was written
`push_master.py`, git and Pages stayed out of scope and `index.html` held the read alone.

That state no longer describes the file. The owner then typed "publish all the changes", and the read went out:
`9cbe04e` (18-Dec-2026 21:51 PKT) carries `index.html`, `preview.html`, `Zero_Dose_Digitization_Dashboard.html` and
`public/index.html` at one stamp, `origin/main` matches it, and the Pages deploy was verified live. The
recorded-zero disclosure below was built on top of it and published the same evening in `3722bb8`.

## The 18-Dec recorded-zero check: 101 NDZD rows read 0 because the return has not arrived (18-Dec-2026)

### Asked

"check the Bannu 101 zeros issue first" - the same read as the section above, but the other column of it. NDZD
(NID Dec 2026, read 18-Dec-2026 18:41-18:42 PKT from `summary_NID DEC 26_2026-12-18_064055.xls`) holds 1,402 UC
rows that sum to 50,159 recorded zero-dose children. 1,301 of them are non-zero; the other 101 read 0, and 81 of
those 101 sit in Bannu (49) and Lakki Marwat (32). The question was whether a 0 there is a measured nil - a UC
that counted and found nobody - or a UC whose return has not arrived and whose cell the export filled with 0
anyway. The second reading would make 50,159 a floor rather than a total and would make Bannu and Lakki Marwat
look like low zero-dose burden districts when the honest statement is that they have not reported.

### Found: not measured nils

Five independent proofs, each read out of the files rather than argued:

- The export cannot express the difference. In the raw `sheet001.htm` cells of the .xls, a 0 arrives with the same
  cell style as a filed figure and no marker of any kind, so 0 and "no return" are not separable inside the file.
  This is the same shape that made the covered column withholdable in the section above.
- None of the 101 changed between the 17-Dec-2026 19:55 read and this one, while 456 other rows moved. A newly
  filed nil would have had to move; not one of them did.
- They demonstrably report in other rounds: 81 of the 101 filed a non-zero recorded count in SNID Nov 2026 (5,190
  children between them) and 91 in SNID Sept 2026 (7,668). Cross-read through `ADV.r` in the shared ordinal space,
  so no geography join is needed to make the claim.
- They arrive whole-tehsil, not scattered. 5 tehsils read 0 across every row they list - Bannu/BANNU (23),
  Lakki Marwat/GHAZNI KHEL (11), Lakki Marwat/LAKKI MARWAT (11), Bannu/KAKKI (5), Wazir-North/RAZMAK (1) - and the
  two host districts' totals moved by +0 and +7 between the reads. A field that genuinely found zero children in 5
  whole tehsils while its neighbours found hundreds is a reporting gap, not an epidemiological result.
- All 101 are ordinary UCs in the administrative register: none flagged skipped, combined target 483,768 children
  under five. So this is not a register of excluded or inaccessible areas, which is the only benign explanation the
  shape would otherwise have.

### Changed

`_src_1218n.py` (14 anchors + 9 repairs, `--check` / `--apply` / `--gate` / `--repair`) installs the disclosure on
every surface that had been treating a 0 as a nil, and takes its figures from a new derived helper rather than from
typed prose:

- `decZdGap()` (block 0) counts the zeros at round grain, groups them by the districts and tehsils that carry them,
  and cross-reads them against `ADV.r` for the Nov-26 and Sept-26 rounds. `decZdSum()` gained a scoped `zero` count
  so the figure follows the page's own geography filter. `zdHold()` merges the helper onto the object the deck
  builder already uses, so block 5 still never reaches for NDZD by hand.
- `decZdNote()`, the home hub tile, the register-deck scope panel, the hzd strip's `.syncpn`, `ADV.src` and the
  Daily analysis `#adHint` hint now name the zeros instead of counting filing UCs silently. The home tile reads
  "NID Dec 2026 - campaign Day 7 - 1,301 of 1,402 UCs filed - 37 districts - 101 writing 0".
- The division/district deck subtitle claimed "1,402 of 1,417 UCs in the register filed". Only 1,301 filed, so the
  clause is gone: the line now states how many rows in scope carry a recorded count, names the round-list/register
  grain split when they differ (the label alignment from the round before), and appends that N of those rows read 0,
  "which this export also writes for a UC whose return has not arrived".
- The deck notes for the round add the recorded column to the ambiguity already disclosed for covered: N of 1,402 UC
  rows read 0, M of them having filed a non-zero recorded count in SNID Nov 2026, "so a 0 is an absent return rather
  than a nil and the recorded total stands as a floor".

### Deliberately unchanged

- The 0s are not rewritten as dashes. `add()` at the UC and district grids drops null rows, so replacing 0 with null
  would silently remove those rows from the sums and change what the source reported - the same reason the covered
  column was disclosed rather than installed.
- No recorded share, ranking or gap is computed against the zeros, and no per-UC or per-district covered figure is
  printed anywhere.
- `cdHint` is left alone: it describes the 17-Dec control-room grid, a different file at a different grain.
- The register finding (none skipped, 483,768 under-5 targets) stays in typed provenance prose rather than in the
  helper. `UCREG` is declared inside the UC Register module's IIFE, so block 0 cannot reach it - a try/catch that
  attempted the join silently yielded nothing, which is how it stayed invisible - and its `tg` column is an
  administrative target the module itself labels "not a campaign target", so it would have printed a children
  figure the source does not support. The dead join and its sentence were removed by repair.

### Verified

File level: `premise()` re-parses the finished bytes against the export, `proof()` holds the literal counts, the
removed-register-join literals appear zero times, and `node --check` passes on the three moved blocks (0, 5, 6)
through the Qoder Electron binary; the file is 29,030,188 chars, pure CRLF, byte-identical after a re-apply.
Runtime, on the reloaded local page: `decZdGap()` returns gRows 1,402 / gZero 101 / gRep 50,159 / gDists 13 /
gTop "Bannu 49, Lakki Marwat 32" / gTehN 5 / gNov [81, 5,190] / gSept [91, 7,668] with no `gTgt` key,
`decZdSum()` returns rep 50,159, fil 1,301, n 1,402, zero 101, dists 37, and the campaign deck rebuilt to 48 slides
carrying the grain-correct subtitles and both cleaned notes sentences.

Three defects were caught only by the gates, not by reading the patch: `gDists` first counted all 37 districts in
the read because `byD` was seeded from every row rather than only the zeros - the naive fix would have printed NaN,
so the increment was made self-initialising; an assert on `gTgt` matched inside a base64 photo blob (line 1327) and
had to be narrowed to punctuation-bearing literals; and the deck notes shipped a double full stop plus a missing
terminal period, invisible to both `node --check` and the prose asserts, which is why slide text was captured by
hooking `PptxGenJS.prototype.addSlide` rather than trusted.

### Published

The owner's next word was "publish", so this disclosure went out the same evening: `push_master.py` carried the
master to all four variants at the 22:58 stamp (+4,963 chars), `_verify_sync_1218n.py` proved on the written files
- not on `index.html` alone - that each carries the helper, the 101-zero premise, both repaired literals from the
covered round, pure CRLF and a clean `node --check` on all three moved blocks, with the internal build still holding
its own VCH / AFP / WPV payloads. `3722bb8` is on `origin/main`, and the served page is md5-identical to
`public/index.html` after the CRLF normalisation Pages applies (29,011,107 B). Driven live: the zero-dose card reads
"1,301 of 1,402 UCs filed - 37 districts - 101 writing 0", `decZdGap()` returns 1,402 / 101 / 50,159 / 13 districts /
5 whole-tehsil blocks / Nov 81 of 5,190 / Sept 91 of 7,668 with no `gTgt`, the sync strip and `decZdGapTxt()` carry
the sentences, and the register deck rebuilds to 48 slides in which every slide carries the disclosure and the
province total line reads "covered not installed as a round figure". No console errors.

Carried into the next round: the table CSV/Excel downloads built by `addTblDl` still export the zeros with no header
note, so a downloaded grid can still be read as if a 0 were a nil.

## The 20-Dec round: the trigger register falls to 472 UCs, transit days 8-9 open, and the recorded-zero read lands on campaign day 9 (20-Dec-2026)

Three payloads moved and two sources were read but deliberately not installed. The owner asked to check the open
spreadsheets in the built-in browsers and the NEOC dashboard for triggers and data-coverage updates, plus the
recorded zero dose whose fresh files were downloaded in c:/downloads, make the changes and publish. TRIG and CTRAN
were re-based in one pass (`_refresh/_trigctran_1220.py`), NDZD and the matching ADV column earlier the same evening
(`_refresh/_ndzd_1220.py`), two payload wordings were corrected after install (`_refresh/_note_1220.py` for the TRIG
note, `_refresh/_rdstamp_1220.py` for the read-stamp range), and no
JavaScript was edited: every trigger chip, popover, home strip, deck note, transit day cell and zero-dose disclosure
derives its figures from the payloads at render time. The SBC leftovers tabs and the open NEOC coverage page were
re-read and both stood still, as recorded below.

### Trigger - the portal's register shrank, and the fall is honest

20-Dec-2026 built-in-browser read of the portal's Control Room Trigger Feedback page, installed by _trigctran_1220.py in the same pass as const CTRAN (backup _bak_index_before_trigctran_20261220_220937.html), note corrected the same evening by _note_1220.py. Capture _cap/trig_live_1220.tsv, 472 UC rows over 36 districts, rolled up to six district tables; the installer re-derives every published figure from that TSV and aborts if the derivation disagrees with out/trig_1220.json or with what the master already carries. Register 481 -> 472 UC rows and 37 -> 36 districts: Chitral Lower left the page entirely and no district entered any register, proved per table. Table totals mpqa 48/7/55/55 -> 48/7/55/55; icm 322/107/374/356 -> 325/106/375/368; admin 60/50/110/0 -> 57/58/115/0; mcov 4/6/10/0 -> 3/3/6/0; stillna 11/5/16/0 -> 2/2/4/0; stillref 1/2/3/0 -> 0/1/1/0. District rows fell only where Chitral Lower and Chitral Upper left: admin coverage 26 -> 24 district rows, missed children covered 5 -> 4 district rows, still NA 4 -> 3 district rows, still refusing 2 -> 1 district rows (admin coverage lost CHITRALLOWER and CHITRALUPPER; missed children covered lost WAZIR-N; still NA lost PESHAWAR; still refusing lost PESHAWAR); every other district row carried over. ICM 325 + 106 flags sit on 375 distinct UCs (56 met both) of which 368 carry feedback, so pending 18 -> 7 after 12 feedbacks entered since 17-Dec. Three ICM district cells moved (CHITRALUPPER 1/1/2/2 -> 1/0/1/1; WAZIR-N 16/10/19/10 -> 19/10/21/21; WAZIR-S Lower 29/14/33/31 -> 29/14/33/33) - note Chitral Upper's answered count falls 2 -> 1 because its flagged UC left the register, not because an answer was withdrawn. MPQA is row-for-row unchanged (48/7/55/55, 5 marked ready for revalidate), which is the standing answer on open MPQA triggers: feedback means answered and a trigger stays on the portal register until the control room revalidates it. 612 flags over 472 UCs = 556 UC-trigger pairs (was 568): a council appears in more than one table. The portal's own total row prints 165 missed and 567 poorly covered AREAS, never UC counts. Published cut stays portal Day 1: TRIG.asof 2026-12-17 -> 2026-12-20 with day 1, and the scopeNote states that days 2-9 of the NID DEC 26 window were not queried, which does not establish zero triggers on them. Counts are UCs and flags only - no UC code, no child name, no feedback text, no credential read or stored.

### Transit - filing progress, plus two rows the tab renamed

INSTALLED 20-Dec-2026 by _trigctran_1220.py in the same pass as const TRIG, from out/ctran_1220.json over the anonymous export?format=xlsx read of the owner's sheet (never written by us). The approved-teams register is byte-identical to the installed 18-Dec read - 19 lines over 18 districts, 618 teams, 1236 members, every line still marked done - and so are CTRAN.fix (500 chars, the Karak sentence) and CTRAN.rest (empty in both vintages), so this refresh moved filings, not approvals and not disclosures. The spot tab keeps 560 rows, 531 distinct (district, UC code, spot name) identities, 650 tab teams and 29 identities still listed twice (58 rows), so cdTranCap derives the same double-filing sentence at runtime instead of restating it. Nothing was restated: 0 of the 560 rows changed a carried day cell, the team column is unchanged row-for-row, so the read only extends arrays - 186 new day cells, day columns 7 -> 9, filed children 96,979 -> 97,989 (+1,010). Per day (spots/filed children): day 1 492/38,327 -> 492/38,327, day 2 492/28,407 -> 492/28,407, day 3 469/25,434 -> 469/25,434, day 4 190/2,737 -> 190/2,737, day 5 173/1,054 -> 174/1,057, day 6 97/788 -> 131/968, day 7 48/232 -> 99/618, day 8 0/0 -> 69/365, day 9 0/0 -> 31/76. The Karak run reproduced exactly: audit repair_runs again [[114, 120, lag 2]], 7 rows re-keyed, 2 tail rows returned to what the previous read held, 316 children dropped with repair_delta 316, nothing restated and nothing left untested - so the fix window moves -316 while the province total still rises. Audit: blank rows 28 -> 28 carrying 4,571 -> 4,611 children, filed-zero cells 75 -> 121, district_fixed 2, total_gap_rows 0 / total_gap 0, zero_team_rows 0, spot districts 19. Two Abbottabad rows arrived with the tab's own spot label rewritten and publish as filed: row 177 (ABOTABAD / 31001025): tehsil 'MIRPUR' -> 'Mirpur( Shifted to Salhad interchange)', spot 'Chishma Stand' -> 'moterway Interchange', type 'Main Suzuki Stand' -> 'Havelian Interchange', teams 2 -> 2, day array [89, 88, 71, 38] -> [89, 88, 71, 38]; row 179 (ABOTABAD / 31001018): tehsil 'JHANGI' -> 'JHANGI (Shifted to Pluck)', spot 'Shimla Hill Check Post' -> 'Barian Check post', type 'Tehsil Lower Tanawal Check Post' -> 'Checkpost', teams 1 -> 1, day array [16, 16, 15, 9] -> [16, 16, 15, 9, 3, 2, 4, 4, 3]. Both keep their district and UC code and their team count, so these are 2 identities leaving and 2 arriving, which is why the distinct count holds at 531 rather than rising; the geography is the tab renaming a stand, not spots added or dropped. Day columns stay positional (index 0 = Day-1, interior nulls kept, trailing trimmed) and every consumer derives its own day ceiling, so days 8-9 opening needed no JavaScript edit: cdTranDayCounts scans a fixed 1-10 and the picker now offers Day 1-10 (Day 10 printing "none filed"), defaulting on its own to Day 9 - the last day with filings, which is what the map caption shows.

### Recorded zero dose - campaign day 9, two days past the window

20-Dec-2026 campaign-day-9 read, installed by _ndzd_1220.py (backup _bak_index_before_ndzd1220.html) from summary_NID DEC 26_2026-12-20_085400.xls: 50,543 recorded across 1,301 of 1,402 UC rows in 37 districts. NID Dec-26 runs 2026-12-12 -> 2026-12-18 (NACD), so 20-Dec is campaign day 9, two days past the window; read stamp 20-Dec-2026 20:54-20:55 PKT. Recorded rose 50,159 -> 50,543 (+384) over the day-7 read of 18-Dec-2026: 82 UC rows moved, 81 up and 1 down (33401116 (KHYBER / BARA / NOGAZI BABA) 65 -> 56). The covered column widened from 283 children on 30 UCs in 2 districts to 695 on 66 UCs in 3 districts (36 rows moved, +412) - that is 66 of the 1,301 UCs with a return, 5.1% of them, so it is never a share and never divided against recorded. The 101 rows that write 0 are the same 101 UC codes the 18-Dec read carried, spread over 13 district codes (310 / 314 / 320 / 323 / 330 / 334 / 352 / 353 / 361 / 362 / 363 / 364 / 367), and none of them recorded non-zero on that read either, so the 18-Dec finding stands unchanged and is not re-derived here: a 0 in NDZD is an absent return, not a measured nil, which makes 50,543 a floor. const ADV's NID Dec-2026 column (index 43 of 44) is re-based on the same rows cell-for-cell and its covered slot stays None for all 1402 entries, so no surface divides by it; ADV.asof and ADV.sm both point at this summary_NID DEC 26_2026-12-20_085400.xls. CDLIVE's 48,653 at the 17-Dec 19:55 day-5 read stays a separate, older instrument - the summary export has no day dimension, so days 6-9 cannot be derived from it - and the two figures carry their own vintage wherever both appear.

### Why the note was patched after it was installed

The 20-Dec TRIG note read "the whole fall sits in the three registers that carry no portal feedback field" and
"The three unfeedbacked registers now read 10.29-24.05%". Both say three where the payload has four: TRIGFB is
mpqa and icm, so admin coverage is the fourth register with no portal feedback field, and it grew
110 -> 115 while the other three fell. Read the second way,
the note hides a register that moved the other direction and mislabels admin as if it published our own severity
cuts. `_note_1220.py` changes only those two sentences: the
installer's note was 2106 chars, the corrected one 2145 (+39);
the round as a whole replaced HEAD's 1743-char note of the 17-Dec read. The patch script asserts
the counts it now quotes, and this doc re-derives the pre-fix note by undoing its two substitutions, so the change
is proved to be wording only - the six tables, the scopeNote and every rendered figure stayed untouched. The runtime
strings were already correct: `renderTRIG` builds its own split (`NF=TB.filter(x=>!TRIGFB[x.id])`, which is why the
chip strip prints "4 registers") and the deck string lists `TG.filter(t=>t.id!=='admin'&&!TRIGFB[t.id])` ahead of
"none with a portal feedback field" - so the defect existed only in the payload note, where nothing recomputes.

### The read stamp ran backwards, and was re-ordered

`_ndzd_1220.py` installed the recorded-zero read stamp as "20:55-20:54 PKT" - descending. Both Downloads
exports are 10,155 bytes and their local mtimes are 20:54:50 for the UC-grain file
(summary_NID DEC 26_2026-12-20_085400.xls) and 20:55:27 for the district-grain cross-check
(..._085333.xls), so the read runs 20:54 -> 20:55; the stamp it
replaced on HEAD, "18-Dec-2026 18:41-18:42 PKT", is ascending (18:41 < 18:42), which is the convention the page already
sets. `_rdstamp_1220.py` re-orders the 5 literal occurrences (const NDZD.read, const ADV.src and three
display strings) to "20-Dec-2026 20:54-20:55 PKT" and asserts each const is otherwise field-for-field byte-equal, the byte count
is unchanged, and the master stays uniformly CRLF. Nothing parses this string - it is printed, never compared - so the
fix is presentation only, and it landed before the round went out rather than after.

### Verified before publishing

- `_trigctran_1220.py` proves the splice structurally: the master stays uniformly CRLF, the three untouched
  segments (before TRIG, between the two consts, after CTRAN) compare byte-equal, the emitted block carries
  exactly 560 spot lines, and the per-day children recompute to
  [38327, 28407, 25434, 2737, 1057, 968, 618, 365, 76].
- All ten inline `<script>` blocks pass `node --check` on the patched master, re-run after `_note_1220.py` and again
  after `_rdstamp_1220.py`, which holds the file at 29,044,328 bytes because both replacements are
  character-length neutral.
- `_refresh/_verify_ctran_1220.py` evaluates the installed const in the bundled node runtime and compares the dump
  row-for-row against `out/ctran_1220.json`, including the 650-team spot tab and the 500-character
  Karak `fix` string.
- `_refresh/_ctrancmp_1220.py` diffs disk against `git show HEAD:index.html`: `reg`, `fix` and `rest` identical,
  `read` 2026-12-18 -> 2026-12-20, 0 carried day cells restated, 186 new day cells,
  2 spot labels rewritten by the tab.
- Browser, patched master loaded as a `file://` page: `#trigAsof` reads "20-Dec-2026 . portal Day 1 selection" and
  `#trigStatus` renders "all 6 NID Dec-26 portal triggers carried - 612 flags across 472 union councils (556 UC-trigger pairs): MPQA all 55 answered, ICM 7 feedbacks pending; 4 registers (Admin coverage, Missed children covered, Still NA, Still refusal) have no portal feedback field" - recomputed here from `TRIG.t` plus `TRIGFB` with the renderer's own
  table order, label trim and answered/pending branch, not retyped from the page. All 6 `.trigbtn`
  chips rendered and enabled. Each popover was opened and its district rows hashed against
  `TRIG.t[*].d` on the page: mpqa 17 rows, icm 34,
  admin 24, mcov 4, stillna
  3, stillref 1 - equal canonical string length and
  char-code sum, zero row diffs, and each footer total equal to the payload `tot`.
- Transit card: `#cdTranSrc` "register read 2026-12-20", `#cdTranCnt` 19 district lines /
  560 approved spots / 492 filed, `#cdTranKpis`
  618 teams / 1236 members /
  19 of 19 lines done / 492 of 560 spots filed
  / 97,989 recorded, the day picker offering Day 1-10, `#cdTranMapCnt`
  "31 of 560 spots filed . Day 9", `#tCDayT1` 21 rows and
  `#tCDayT2` 562 rows, `#cdTranMissCnt` 529 of 560
  without a Day-9 figure.
- Deliberately unmoved, and proved so: `#cdDay` still reads "Total - days 1-5 filed" because CDLIVE/NDCOV/CQ stay on
  the 17-Dec 19:55 read; the SBC leftovers tabs re-read on 20-Dec compare equal, field-group by field-group, to const
  SBC as installed from the 2026-12-18T18:18:18+05:00 read (27 tabs, 3,145 rows,
  12 notes, 33 audit lines and the source URL all equal, only the read stamp
  differing), so const SBC did not move - `sbc_facts()` in this script *is* that comparison, so documenting the round
  re-runs the proof. A line scan over the master's code - payload const lines and
  lines over 4,000 chars excluded - finds no hard-coded 17-Dec trigger figure or 18-Dec transit figure left in any
  render or deck string.

## The 21-Dec round: both concluded campaigns re-based on their close-out exports, the day-N labels gone, NID Dec-26 in the comparison, and an undated Jan-2027 sticker (2026-12-21)

The owner asked, in one message, whether "SNID NOV 2026 Day 4 reading" and "NID DEC 2026 Day 5 reading" meant one day
or the whole round, then to remove those labels, check the overall SNID Nov-26 and NID Dec-26 data "as campaigns are
concluded now", replace the front-page NID Dec-26 sticker with NID Jan-2027 "dont mention date as its not communicated
yet", add NID DEC-2026 to the comparison section, and check the insights section for updates - "make these changes and
publish please". One payload group moved (CQ, with NOVF / NOVZD / NDCOV re-vintaged beside it) and 14 stages
in all, the first of them data and the rest wording. Nothing was fetched for this round: both rounds closed, and each
already had its concluded district-grain summary export in Downloads, so the whole re-base ran on local disk. No portal
session, no IDIMS call.

The chain is `_cqd_a.py` (payloads), `_cqd_b.py` (day-N wording), `_cqd_c.py` (sticker), `_cqd_d.py` (comparison),
`_cqd_e.py` / `_cqd_e2.py` / `_cqd_e3.py` (decks), `_cqd_f.py` (briefs) and `_cqd_g.py` .. `_cqd_g7.py` (insights,
daily analysis, readiness labels). Each stage wrote its own `_refresh/_bak_index_before_cqd_<stage>_1221.html` before
patching, so the round is reversible stage by stage; `_cqd_e2.py` is the one exception - it repaired stage E in place,
so the recovery point for E and E2 together stays `_bak_index_before_cqd_e-deck-vintage_1221.html`. The master moves
from 29,031,959 chars (29,044,328 bytes) to 29,049,580 chars (29,061,983 bytes, md5 7fd0854d60, 31,529 CRLF pairs,
still pure CRLF): +17,621 across the stages, A +1477 -> B +1844 -> C +160 -> D +4793 -> E +581 -> E3 +2791 -> F +1478 -> G +3478 -> G2 +69 -> G3 +126 -> G4 +57 -> G5 +701 -> G6 +9 -> G7 +57.

### What the day-N label meant

It named the round-to-date cumulative figure read on a date, never a single day, and the payload proved it before any
wording changed. Two facts fix the reading, both derivable from the shipped consts rather than asserted. First, the
administrative table has no day dimension at either vintage: the rows carried only `cov` / `housesP` / `housesV` / `kidsHH` / `missed` / `mobile` / `na` / `ref` / `target` / `vacc` / `waste` before stage A, and
`slo` is the single column stage A adds - a round-total split, not a day. The day grain lives only in the
separate control-room payload, which is a different shape entirely: 31 keys, 15 of them day columns (hp1-hp5 / hv1-hv5 / v1-v5). Second, the label's own arithmetic is a
date difference, not a filter: NOV: read 2026-11-05 minus start 2026-11-02 = day 4, exactly what the payload said; DEC: read 2026-12-16 minus start 2026-12-12 = day 5, exactly what the payload said. So the number is the cumulative total the portal
printed for that district on the read date. The label was misleading for a second and larger reason: both rounds have
since closed, so a mid-round reading is no longer the number to show at all - which is why stage A came before stage B
rather than after it.

### Campaign overview - the payloads re-based on the close-out reads (stage A)

INSTALLED 21-Dec-2026 by _cqd_a.py (8 edits (4 one, 4 put, 0 ed)) from `_cap/concl_1221.json` over two Downloads exports read locally:
`summary_SNID Nov 2026_2026-12-11_103332.xls` (51,707 bytes, mtime 11-Dec-2026 10:33:33) and `summary_NID DEC 26_2026-12-20_085333.xls` (10,155 bytes, mtime 20-Dec-2026 20:55:27).
SNID Nov-26 closed 2026-11-10 and NID Dec-26 closed 2026-12-18, so these are post-round close-out reads, not progress
tables. The Dec totals row reads Total / - / - / 6320085 / 1402 / 5895194 / 50543 / 695 against the column order [Province, Division, District, household target,
UCs, vaccinated, recorded zero dose, covered], and that mapping is proved rather than assumed: column 6 is 50,543
and column 7 is 695, which are exactly the recorded and covered totals const NDZD carries from the 20-Dec
UC-grain export (1,301 of 1,402 UC rows filed a return, 101 write 0; NID Dec 2026, read 20-Dec-2026 20:54-20:55 PKT, campaign day 9; documented in the 20-Dec section). Two independent files agreeing on
both figures is what licenses the reading. The Nov totals row is Total / - / - / 4183183 / 996 / 4071582 / 97.33 / 613303 / 61536 / 674839 / 316590 / 19326.

`CQ.adm['NOV-26-1']` (27 districts) moves to target 4,183,183, vaccinated 4,071,582
(97.33% of the household planning target), still NA 72,897, still refusing 21,517, still
left over 68,460, still missed 162,874; pre-stage-A the same round read target 4,808,167,
vaccinated 4,114,155, missed 327,865; the pre-stage-A Nov table carries no `slo` field at all, so the
close-out gained that split rather than restating it. `CQ.adm['DEC-26-1']`
(37 districts) moves to target 6,320,085 and vaccinated 5,895,194 (93.28%), from
6,320,355 / 5,062,432. `CQ.asof` 2026-12-16 -> 2026-12-21.

The Nov round changed target basis, which is why its coverage moves so much more than the child counts did. The
mid-round table published the administrative target 4,808,167; the close-out publishes the household planning
target 4,183,183. The stage asserts `target == kidsHH` per row and that the missed split re-adds
(`na + ref + slo == missed`) in all 27 Nov rows, so the denominator a district is scored against is the one
its own export filed. Mean-of-districts coverage reads 91.11% -> 96.62% for Nov and
82.66% -> 93.84% for Dec, while every province figure comes from the rows re-added rather than a
typed percentage. `CQ.meta` keeps start / read / src and gains the concluded-round state: Nov closed 2026-11-10, admRead 2026-12-11, admHh 1, admMiss 1, start 2026-11-02 (was
day 4 / asof 05-Nov-2026), Dec closed 2026-12-18, admRead 2026-12-20, admHh 1, admMiss 0, start 2026-12-12 (was day 5 / asof 16-Dec-2026). `day` and `asof` are removed from both, and the new
`cqLive(lab)` helper - 1 definition + 3 call sites - is the only route by which any surface can still claim a running round; with
`closed` set it returns null for both labels, so a campaign-day sentence cannot render even if a string were
re-introduced later.

Dec publishes no missed split: the concluded export files the household target and household children vaccinated only,
so still NA 778,700, still refusing 39,419 and still missed 438,555 are carried from the
16-Dec-2026 portal table, and `CQ.meta['DEC-26-1'].admMiss = 0` records the carry. That is why the Dec trio does not
satisfy na + ref + left-over = missed (778,700 + 39,419 against 438,555): the carried columns belong to a different grain than the re-based
coverage. It is published as carried and named as carried in `src.admin`, never silently reconciled, and `admHh = 1`
marks both rounds as household-target reads.

### NOVF, NOVZD and NDCOV re-vintage with the overview

`NOVF` is the SNID Nov-26 district-grain payload the comparison pane and the last-three-campaigns deck compute from.
Its source line now reads "EOC portal summary coverage export, SNID Nov 2026, district-grain concluded close-out read 11-Dec-2026 10:33" and `asof` moves 2026-11-10 -> 2026-12-11 over 29 -> 29 keys and 27 district rows:
target 4,183,183 -> 4,183,183, vaccinated 4,069,297 -> 4,071,582, coverage 97.28 -> 97.33, still NA 72,704 -> 72,897, still refusing 21,396 -> 21,517, left
over 71,059 -> 68,460, still missed 165,159 -> 162,874, still to pay 3.95 -> 3.89, zero dose reported 43,497 -> 43,484, zero dose covered
0 -> 28,717. Both vintages' totals rows re-add from their own district rows before and after the splice -
9 of 9 additive keys re-add from the 27 district rows at the 2026-11-10 read and 9 of 9 additive keys re-add from the 27 district rows at the 2026-12-11 one - so this
is the same instrument read later, not a re-cut, and the row grain
(27 districts, no Tehsil or UC columns, no ICM or LQAS figures) is unchanged.

`NOVZD` reported 43,484 / covered 28,624 over 27 districts / asof 2026-12-10 -> reported 43,484 / covered 28,717 over 27 districts / asof 2026-12-11, and its note states its own movement: "Concluded-round read, 27 districts. Reported holds at 43,484 in every district; covered moved from 28,624 (10-Dec read) to 28,717 at the 11-Dec-2026 10:33 close-out export, DIRUPPER +93.". `NDCOV` is where the Dec
close-out lands: household target 6,320,355 -> 6,320,085 restated in 1 of 37 districts (ORAKZAI 39,574 -> 39,304), vaccinated 5,494,476 -> 5,895,194
with 36 of 37 districts moving and BANNU the single district the concluded export leaves where it was, over
1,402 UC rows. The houses planned / houses visited columns deliberately stay on the older control-room read
(planned 5,083,167, visited 5,068,772, byte-equal to the 17-Dec read) because the summary export carries no house layer for them, and `src` now names both files on the payload
(EOC portal summary coverage export, NID DEC 26 (campaign DEC-26-1), province KP, district view, downloaded 20-Dec-2026 08:53 PKT as the concluded read; the houses planned and visited columns carry the 17-Dec-2026 19:55 PKT IDIMS NID December 2026 district-UC daily control-room export); the const states its own concluded vintage (closed 2026-12-18, asof 2026-12-20, read 20-Dec-2026 08:53 PKT). `CDLIVE` did not move at all: read 2026-12-17 19:55 PKT, asof 2026-12-16, day 5 over 37 district rows.

The re-base also closed a contradiction the round exposed. Before stage A the last-three-campaigns deck printed
"4,071,582 vaccinated against a household target of 4,183,183 (97.33%)" as typed text in two slide notes, while the
payload those slides compute from still carried the 2026-11-10 read (4,069,297 -> 4,071,582 in `NOVF.tot`). The deck was right about
the portal and wrong about its own data - it quoted the conclusion rather than the figures - and nothing surfaced it
because both readings round to a convincing coverage percentage. Stage A brought the payload up; stage E3 removed the
typing, so those notes now print `n0(T.vac)` / `n0(T.tgt)` / `p1(T.pct)` and the literal "4,071,582" survives 0
times in the master.

### Two districts still file short, and the page says so from the data

The Dec close-out leaves two districts far below their household target: BANNU 3.59%, LAKKIMRWT 6.23%. Both predate this round -
BANNU target 224,615, vaccinated 8,054 -> 8,054, coverage 3.59% -> 3.59%, with the concluded export not moving its vaccinated count at all, and LAKKI target 168,299, vaccinated 9,918 -> 10,480, coverage 5.89% -> 6.23% - and the
day-grain instrument corroborates the reading instead of contradicting it: at the 17-Dec 19:55 control-room read BANNU
day 1 8,696, days 2-5 0 / 0 / 0 / 0 and Lakki Marwat day 1 4,451, days 2-5 3,068 / 2,982 / 0 / 0. The low totals are missing returns, not measured coverage. The
campaign card now derives that disclosure at render time rather than naming the districts: any scoped district under
50% of the household planning target is listed with its own percentage and labelled an incomplete return. The same
test finds 0 Nov districts under 50%, which is exactly why the sentence is written as a computed clause
- a static sentence would have been wrong the moment a filtered scope contained neither district.

### The wording sweep (stage B)

`_cqd_b.py` applies 43 anchor/replacement pairs in _cqd_b_edits.json so no quoting layer sits between the dashboard text and the patch. The
"(day N reading)" suffix comes out of `cqSel`, and every consumer that spoke of a
concluded round as still filing is restated: the overview captions, the administrative hint, the coverage note, the
deck Status row, `cpostLive`, and the CSV export name, which writes `concluded_` where it wrote `dayN_`. No
"Day 4 reading" or "Day 5 reading" string survives anywhere in the file - proved by a regex over the whole master, not
by reading the two cards.

The sweep is deliberately narrow. The Daily analysis day grid, the CTRAN transit day columns, the morning deployment
day tabs, the TRIG portal-day note and the Evening review day line all keep their day wording, because those
instruments genuinely are day-grain and their payloads still carry a day; deleting the word there would have hidden a
real dimension rather than a misleading label. What stage B guarantees is structural: the day sentence in every CQ
consumer sits behind `cqLive(lab)`, so a future live round still prints its campaign day and a concluded one cannot.

### Front page - the Dec sticker out, an undated Jan-2027 one in (stage C)

`_cqd_c.py` applies 24 edits (1 one, 0 put, 23 ed). `#hNdChip` reads "NID Jan-2027 · second half of January · dates awaited" and its hover bubble "NID Jan-2027 is planned for the second half of January 2027; the official dates are not communicated yet. Click to dismiss this chip — the launch bubble opens from the button below.". No date is stated for the January round
anywhere on the front page, because the dates are not communicated - only the owner's "late half of January 2027"
horizon, which is what the chip says. It is the dismissible hero chip plus the popup bubble rather than a persistent
home card, and the dismissal key was raised (kpNDFLOAT.v1) so a reader who dismissed the December chip sees the
January one. The December countdown stays where it belongs, on the concluded NID page itself: there it is history, not
a launch notice.

### Comparison - NID Dec-2026 joins at district grain (stage D)

`_cqd_d.py` applies 36 edits (0 one, 0 put, 36 ed). The picker already listed NID Dec-2026, but only through the campaign-history row set that the runtime
push adds with an empty UC list, so the round reached the pane through the advance-report slot alone: zero dose
reported, no target, no vaccinated. An empty coverage column, which reads as a district-by-district failure rather
than as missing data. It now enters as a real round:

    add({id:'D26',l:'NID Dec-26 \u00b7 district totals',sh:'NID Dec-26',y:2026,m:12,t:'NID',src:'dec',bas:'hhd',adv:null,ncv:'covered column filed by a few UCs only and written 0 everywhere else'})

There is no concluded UC-grain coverage export for the round - the 20-Dec close-out is district grain and the 17-Dec
control-room file is daily - so the rows come from `NDCOV.d` at district grain, are marked `r.agg=1; r.c=''` and are
kept out of the UC focus ranking, the tehsil filter and the UC filter rather than joined on a key they do not carry.
The round names its own basis (`bas:'hhd'`, "household planning target (EOC close-out read, district totals)") so it cannot be read against a UC-wise round as if the two
denominators were the same, `ncv` states why the covered column is excluded (the summary writes 0 wherever a district
has not filed, so a coverage share taken from it is an artefact), and the deck grain sentence prints each round's
basis. The default picker stays May/Sep/Nov, so nothing changes until the owner selects the round - an additive
option, opt-in by construction.

### Decks - every date read out of the payload it describes (stages E, E2, E3)

Stage E applied 9 edits (0 one, 0 put, 9 ed), its in-place repair 1 edit (the missing + operator, no separate backup), and stage E3 37 edits (0 one, 0 put, 37 ed). Stage E replaced hand-typed source dates on the campaign deck with values
taken from the consts, and two of them were actually swapped: the household figures come from NOVF, the 11-Dec
close-out, not the 11-Nov portal table, and the ICM cluster forms were re-downloaded complete on 09-Dec while the slide
still said cluster forms were last in 04-Nov. Stage E2 repaired a defect stage E introduced and the syntax gate caught
- splitting one JS string across a newline dropped its `+` operator, so block 01 stopped parsing - which is why a
`node --check` sweep runs between stages rather than only at the end. Stage E3 recomputed the last-three-campaigns
deck against the payloads and fixed what the typing had got wrong: slide 11 titled household-cluster recall at 89.0%
where `ICMDN.tot` is 206,545 / 229,416 = 90.03%; an action line said LQAS and ICM recall were both under the 90%
line; the sources row credited the 11-Nov 16:01 UC-wise portal table for figures slides 4-7 take from NOVF; another
named routine EPI Oct-2026 while the EPI slide computes the last full month; the triggers row said 30-Nov-2026 while
`TRIG.asof` is 20-Dec-2026; and slide 8 printed the payload rebuild date as the November round's reading date. The
district-grain rows stage D added also carried their internal join key into the Code column and the CSV download, so
that key is blanked. Everything else in the pass keeps the displayed value and moves it from the keyboard to the
payload.

### Briefs (stage F)

`_cqd_f.py` applies 20 edits (20 one, 0 put, 0 ed). The programme brief and the district monitor brief are re-based on the concluded December round and the
undated January horizon. No new figure is introduced: round state comes from `NDCOV.closed`, `NDCOV.read` and
`CQ.meta['DEC-26-1'].start`, and the December action rows keep their filed dates relabelled as filed rather than being
re-dated into a future tense.

### Insights - a December story that adds up (stages G to G7)

Seven stages (G 5, G2 2, G3 2, G4 2, G5 16, G6 1, G7 13) apply 41 edits across `_cqd_g.py` / `_cqd_g2.py` / `_cqd_g3.py` / `_cqd_g4.py` / `_cqd_g5.py` / `_cqd_g6.py` / `_cqd_g7.py`. The zero-dose insights pane still asserted that SNID Nov-26 was the latest round and carried no
December inference at all, so a filtered reader saw a story that ended in November. The December bullets derive every
figure at render time: `decZdSum` is scope-filtered with the same `matchG` the Nov block uses, `decZdGap` stays
round-grain and is labelled round-grain, and the covered column is reported only as its filing extent - the same rule
the campaign card applies. The browser read of the new bullets then found four real defects, each repaired in its own
stage: the trend bullet read `r.rN` off the December row set, where the November count lives on `NVM[r.c]`, so it
printed a real number paired with a fabricated movement ("went from 0 to 37,664 ... with 0 UCs rising and 0 falling");
the shared-UC bullet printed "414 UCs rising and 497 falling" against "972 UCs shared", 61 short of its own
denominator, and scored an unreported November UC as a rise because `rD > null` coerces to `rD > 0`; an action line
read "for the whole round across 13 districts" where 13 is the count of districts holding a recorded zero, not the
round's district count; and a one-UC selection printed "1 of those UCs write 0". Stages G5-G7 move the same live-claim
problem out of the rest of the campaign area: the Daily analysis district caption, insights strip, WhatsApp copy,
workbook provenance row, two deck captions and the EOC coordinator brief all spoke of a closed round as filing now;
the close-out pointer stage G5 added named a tab that does not exist (the nav button is "Campaign overview"); and the
NID Dec-26 readiness surfaces - static card headings, the campaigns hub chip, the all-rounds bar button, the
campaign-indicator source option, the readiness map caption and two SITREP deck subtitles - still called a concluded
round live.

### What this section supersedes

The 20-Dec section closes with "Deliberately unmoved, and proved so: `#cdDay` still reads Total - days 1-5 filed
because CDLIVE/NDCOV/CQ stay on the 17-Dec 19:55 read". That was true of the payloads and misleading about the round.
CDLIVE does stay on the 17-Dec 19:55 read - the summary export has no day dimension, so days 6-9 cannot be derived
from it, and the day grid still says so - but CQ and NDCOV no longer do: stage A moved both onto the concluded
close-out exports. The split that section describes as a two-vintage design is now a three-vintage one stated per
surface (concluded coverage close-out 20-Dec 20:55, day grid 2026-12-17 19:55 PKT, recorded-zero register 20-Dec-2026 20:54-20:55 PKT), and
stage B removed the day-N suffix that made the newest CQ read look like a single campaign day. The 20-Dec NDZD
decision - register on the summary export, grid on the control-room CSV - stands unchanged and is what makes the
column mapping in this section provable at all.

### Verified before publishing

- `_cqd_verify.py` re-derives every claim above from the shipped master against
  `_bak_index_before_cqd_a-data_1221.html`: 36 checks, all pass. It proves `target == kidsHH` on both rounds, that the
  Nov missed split adds up row-for-row while the Dec carried trio does not, that both NOVF totals rows re-add from
  their 27 district rows at both vintages, that `NDCOV.tot` sums its own district rows for target, vaccinated and UC
  count, that the only target restatement is ORAKZAI, that houses planned and visited are equal to the 17-Dec read,
  that no "Day 4 reading" / "Day 5 reading" string survives, that the hero chip names Jan-2027 and states no date, and
  that the comparison round set carries a district-grain D26 entry with no join key.
- A line scan over the master's code - payload const lines and lines over 4,000 chars excluded - finds no
  concluded-round total hard-coded in any render or deck string. That is the only reason stage A alone is enough to
  move every surface, and it is the reason the deck's two typed Nov figures were a defect worth fixing rather than
  cosmetic.
- `python _cqd_js.py` writes 10 inline blocks and `node --check` passes on all 10 (rc=0) on the patched master,
  re-run after the final stage. The syntax gate is what caught the stage E defect and forced stage E2 into the record.
- The 14 stage backups let the character delta be re-added from disk instead of trusted from the drivers:
  A +1477 -> B +1844 -> C +160 -> D +4793 -> E +581 -> E3 +2791 -> F +1478 -> G +3478 -> G2 +69 -> G3 +126 -> G4 +57 -> G5 +701 -> G6 +9 -> G7 +57, summing to +17,621, which equals the shipped file's growth over the pre-stage-A state.
- Carried forward, not re-derived here: TRIG, CTRAN, MPQA, NDZD, ADV, SBC and NEPD payloads all stand at their
  20-Dec vintages. const NEPD did not move; only the surfaces that called it live were relabelled.


## Polio watch list re-scored on four evidence domains (23-Dec-2026)

The `watch` card inside the Surveillance section is **derived at run time** - there is no payload
and no extractor for it. It reads `WPVH` (case register), `ESD` (sewage), `riskAll()` (EPI/zero-dose
UC grain), `misUC()` (missed-children register), `ptpRiskSignals()` (transit-point reports) and the
`SBC` barrier register, and scores every UC in `ZD`. Nothing was fetched for this change; every input
was already embedded. The scoring code is `index.html` lines 8276-8341 (constants, `wBarRnds`,
`watchCalc`, `watchRank`, `watchDist`, `watchBT`) with the surfaces at 8357-8416 (`renderWatch`),
8452 (`collectBrief`) and 8456 (`watchSlide`).

### What the old score got wrong, measured on the 23-Dec payloads

The previous model was 21 points over seven terms (`uc` 4, `th` 3, `ds` 3, `dc` 2, `d5` 3, `es` 3,
`im` 3) and a top-10% cut. Six defects made it hard to defend in a room:

- **8 of the 21 points were district constants.** `dc` + `d5` + `es` did not vary between UCs in a
  district, so BANNU contributed 57 of the 142 watch UCs on district membership rather than UC risk.
- **Only 29 of the 142 listed UCs had a case in the UC itself.** The list was mostly a map of where
  cases had been *nearby*, which is not what a watch list is for.
- **`im` was mislabelled and leaked.** It was ⑥ risk points minus the polio-case points divided by
  `(r.max-5)` - a composite score, not an immunity measure - and because ⑥ uses current-vintage
  campaign and EPI records, the historical backtest was scoring past cases with future data. That is
  how the backtest read 22 of 53 (41.5%).
- **`WKM` was 1.2 on a projection that is 100 units per degree.** Distances were overstated by ~8%.
- **The 50 km near-case band made `ds` near-universal**, so it ranked rather than discriminated.
- **The campaign, EPI and SBC evidence already in the dashboard was unused**, and 14 of 37 districts
  have no sewage site at all, which the old note did not say.

### The model now: 26 points, four domains, capped district term

| Domain | Pts | Terms |
| --- | --- | --- |
| ① Outbreak evidence | 8 | `uc` 4/3/2/1 for a case in the UC at <=12 / 13-24 / 25-48 / 49-72 months; `th` 2/1 for 4+ / 1-3 other cases in the tehsil (2 yr); `ds` 2/1 for the nearest other case UC under 10 / 10-25 km |
| ② Susceptible children | 8 | `p3` 3/2/1 below 60 / 80 / 90%; `cov` 2/1 below 50 / 80%; `mr2` 1 below 80%; `afp` 2 for a zero-dose AFP case in the UC |
| ③ Children left unreached | 7 | `mis` 2/1 for 5%+ / 3-5% of target still missed; `ref` 2/1 for 1%+ / 0.5-1% still refusing; `bar` 2/1 for a barrier open in 2+ / 1 campaign round; `mv` 1 for a high-yield transit point |
| ④ District background | 3 | `es` 2/1 for 40%+ sewage positives **on 12+ samples** / any positive; `bg` 1 for 5+ cases in 2 yr or 10+ in 5 yr |

① + ② + ③ are UC-specific and carry 23 of 26 points. ④ is capped at 3 so district membership can
never decide a ranking on its own. Every term's threshold and its points are shown in the card's
method table (`WPTS`), so the list can be audited without reading code.

### Selection: top decile, plus every UC that had a case

`watchRank` (8322) sets `td` for the top 10% by score, then `w = td` **or** "a case occurred in this
UC within 24 months". The forced rows carry `must` and get a red "case" tag in the table. On the
23-Dec payloads: 1,417 UCs scored, **142 in the decile + 7 forced = 149 watch UCs**, highest score
18/26. The decile and the forced additions are counted separately everywhere they are stated, so the
list size is never read as "10% of UCs".

### Data confidence: absence is never safe

`nq` counts how many of six checks exist for the UC (Penta-3, MR-2, zero-dose coverage,
missed-children register, transit reports, coordinates) and renders as `nq/6`. A missing check scores
0 and is named in the "Why it scores" cell under `not checked:`, so an unassessed UC looks unassessed,
never low-risk. 5 watch UCs have 3 or fewer checks; the insight calls them out for a verification
visit. `Immunity shortfall` is a separate column and now reads from `p3`, `mr2` and `vac` only -
`cov` was dropped from its basis because zero-dose list coverage is a reporting figure, not immunity.
Without that change JANI KHEL COLONY (no Penta-3 or MR-2 row at all) displayed `0.0%` shortfall,
which is data absence rendered as "no gap". 7 watch UCs now read "no data" there.

### Backtest: honest about which half it can test

`watchBT` (8333) rebuilds the list at 1 January of each year with `live=false`, which drops the ② and
③ terms (EPI, zero-dose, missed-child and barrier records exist only for the current vintage) and
scores ① + ④ only - `sch`, 11 of 26 points. The catch set is `r.td`, the true top decile, not the
case-forced rows. Result: **21 of 53 cases (39.6%, about 4.0x chance) fell in that year's top 10% of
UCs; 29 of 53 (54.7%) fell in the top 6 districts.** The card, the deck slide and the brief all state
that this measures the outbreak-evidence and background half of the model only.

### The barrier join, and the script-order guard it needed

`wBarRnds(y, mo)` (8285) counts, per UC code, how many **distinct campaign rounds in the trailing 12
months** have an SBC row for that UC whose status is `Not resolved` or `Partially resolved`. Rounds
come from `SBC.campaigns` matched on `year`/`month`; the join key is the UC code, and a UC only scores
if it appears in 1 round (1 pt) or 2+ (2 pts). Resolved-only rows never score.

This exposed a real ordering bug, not a scoring one: the main script block boots at `setTab()` and
fills the lazy `_WA` cache, but the SBC block assigns `window.SBC` ~7,400 lines later, so on first
paint the barrier term was silently 0 for all 1,417 UCs - `wBarRnds` returned 280 codes and 279 joined
the register, none of them used. Line 31676 now invalidates the cache when SBC arrives:
`window.SBC=SBC;try{_WA=_WD=_WBT=null;render();}catch(e){}`. The `try/catch` is required, not tidiness
- the same block is present in builds that do not carry the watch module. After the fix, **125 of the
149 watch UCs score on barriers** and 20 are listed on campaign evidence alone (`!D1 && D3>=2`),
11 of them with a 2+ round open barrier.

### What was verified before publishing

- Syntax and line-ending gate on the master: 10 inline blocks, 0 failures, `loneLf=0`.
- Browser probe of the reloaded page: clean console, `watchAll()` = 1,417 rows with `td` 142 /
  `must` 7 / `w` 149, `watchBT()` = 2024 5/22, 2025 14/20, 2026 2/11.
- DOM: the watch table renders 149 rows with the four domain columns and `no data` in exactly the 7
  rows that lack p3/mr2/vac; the home tiles read "Watch-list UCs 149" and "Watch districts 6";
  `watchBadge()` reads "149 UCs"; `collectBrief('kp','KP').watch` carries A 1,417 / W 149 / D 37 /
  T {n 53, u 21, d 29}.
- The map (`hmWatch`) and the deck slide (`watchSlide`) both take their numbers from `watchAll` /
  `watchBTsum` at call time, so they re-derive rather than reuse the old bands.

### Not claimed

The 26-point weights are a design decision, not a validated risk model; nothing here was fit to
outcome. The backtest cannot test ② or ③ for past years and is not a sensitivity analysis. Barrier
scoring is only as complete as the SBC sheet, which is a core-team working register - a UC with no
row is "no barrier recorded", not "no barrier". The list is a watch list: it says where to look, not
what will happen.


## The 18-Dec AFP master refresh: the database reaches December, and the confirmed-case figure moves to the register (23-Dec-2026)

The originating instruction is task #581 - *"i have downloaded fresh files for surveillance section in c:/downlaods kindly check and update the surveillance section please"* - scoped to *"diff them against the embedded surveillance consts and install what moved. No publish words yet."* Nothing from this round entered git: `HEAD` is still `d6c7884` and the four builds, `version.txt` and `_refresh/` are modified in the working tree only.

### What arrived, and how it was proved usable

Four files in `Downloads`: `AFP (1).DBF` + `AFP (2).ZIP` and `AFPLAB (1).DBF` + `AFPLAB (2).ZIP`. Each ZIP carries the `.REC` + `.MDX` pair for the same database, so the two formats were parsed independently as a cross-check rather than treated as two candidate vintages.

- **Cross-format agreement.** The DBF read and the REC read produce identical district rows, monthly onset series and lab aggregates. This is one database exported twice. The `.DBF` was installed and labelled canonically (`AFPD.src = AFP.DBF`, `AFPD.lsrc = AFPLAB.DBF`) because it parses without the index sidecar.
- **Superset proof.** Every 2022-2025 row in the new export is identical to the value already embedded, so the refresh only adds and revises 2026. Full-year 2025 still reads 5,411 on the KPI card, and no historical caption needed re-basing.

`extract_afpd.py` needed one change to accept the drop: `canon()` now strips the browser's ` (n)` dedup suffix before matching. `sources.json` gained `AFP (*).DBF` / `AFPLAB (*).ZIP` in the afpd `patterns` list plus the 18-Dec vintage note.

### What moved

`refresh.py run --only afpd` swapped the `AFPD` const in all four variants, bumped the PKT stamp to 23-Dec-2026 23:35 and appended the version note. It touches no git. KP-wide 2026, committed 04-Nov build against installed 17-Dec build:

| measure | 04-Nov build | 17-Dec build |
| --- | --- | --- |
| source files | `AFP.REC` / `AFPLAB.REC` | `AFP.DBF` / `AFPLAB.DBF` |
| entered to / latest onset | 04-Nov-2026 / 2026-10-28 | 17-Dec-2026 / **2026-12-11** |
| lab collection and results as of | 2026-11-02 | 2026-12-14 |
| AFP cases | 4,445 | **5,220** |
| stool adequate | 3,857 (86.8%) | 4,525 (86.7%) |
| notified within 7 days | 3,587 (80.7%) | 4,186 (80.2%) |
| investigated within 2 days | 4,152 (93.4%) | 4,858 (93.1%) |
| zero-dose AFP | 91 | 105 |
| pending classification | 291 | 277 |
| CLASS-1 in the master | 7 | 10 |
| discarded | 4,147 | 4,933 |
| specimens / results | 11,955 / 11,983 | 13,946 / 14,041 |
| PV1 / NPEV positive records | 8 / 1,265 | 12 / 1,472 |
| median turnaround / within 14 days | 15 d / 31.6% | 15 d / 31.6% |

The monthly onset series went from `[413, 367, 374, 475, 436, 440, 490, 502, 569, 379, 0, 0]` to `[413, 367, 374, 475, 437, 442, 493, 508, 587, 564, 482, 78]`. Two readings of that chart are easy to get wrong, so both are stated here:

- November and December are **newly populated, not newly observed**. October itself was re-based upward from 379 to 564 as cases with an October onset were entered after the 04-Nov export. The rising right edge of the series is entry lag closing, not a December surge.
- The three quality percentages **fell** while every count rose 17.4%. The cases arriving since November are notified and investigated slightly less often within their windows than the year-to-date average, so the KPI cards moving down is the honest read of the new rows, not a regression in the arithmetic.

All 36 district rows in `d` changed, and with them the 37-entry `mm` / `dm` matrices whose 37th row is the KP-wide roll-up - that roll-up row is why the `version.txt` line reads "37 districts" where the table renders 36. No district was added or removed, so the map, the district table and the reporting-proxy denominators needed no structural change. Peshawar leads at 659 cases.

### The 10-against-11 gap, and the fix that followed it

The refreshed master classifies 10 cases as CLASS-1 for 2026. The EOC WPV register carries 11 confirmed cases with a 2026 onset (Bannu 4, Khyber 4, Bajour 1, Karak 1, Waziristan-N 1). The difference is the Bajour case `KP/33/26/162` (onset 2026-12-05): it is present in the master as an AFP record, but its classification field is still blank, so the register remains authoritative for confirmed counts. This is the direction the previous round ran the other way, and the reason the two sources now disagree by one rather than four.

`capAFPD` (11116) states the lag in the caption and derives both numbers at runtime (`AFPD.y['2026'][k.indexOf('cw')]` against `WPV.length`), so the caption cannot go stale against either source. The KPI sub-label (11106) now reads *"classified WPV1 in the master"* rather than implying a programme-wide confirmed count.

The substantive part is that the disagreement was not only captioned but removed from the consumers that had been silently mixing sources. `rbData()` (24952) feeds the Round brief, the programme brief and deck slide 13, and its `cases` field had been reading `sv.s.w` - the sum of the master's per-district `c1` - while every other confirmed-case figure on the site reads the register. Line 25046 now reads the register through the same scope predicate the rest of the brief uses:

```
cases:(typeof WPV!=='undefined'&&WPV?WPV.filter(function(c){return dIn(c.d);}).length:null)
```

Verified through `window._RBD`: 11 at KP scope, and 1 in Bajaur where the master-based figure showed 0 - the case that had been invisible in the brief. The deck card label (25323) and the programme brief sentence (25188, which also had a run-on repaired) now name the EOC register explicitly. Lines 9242 and 9608, which had hard-coded the source names in the source list and the section table, now derive them from `AFPD.src` / `AFPD.lsrc`, so the next format change cannot leave the provenance text naming `AFP.REC` behind a `AFP.DBF` payload.

Everything else that says "confirmed polio" was checked and already read the register: `WPVL.length` (9449), `new Set(WPV.map(w=>w.d))` in the home alarm row (19678), `WPV.filter(...)` in the triangulation and district brief (19833, 20712), and the hub strip's `W.length`. The two master-only zero-dose subsets (`zw`, 7927 and 7947) are captioned as the master database and were deliberately left on the master, because that is the only source that links a zero-dose flag to a classification field.

### Checked, and deliberately not moved

- `SURVW` - the weekly log's newest row is 02-Dec-2026 and no fresher weekly export is in `Downloads`. The weekly-log as-of in the MSRM captions stays where the 23-Dec round put it.
- `AFP` (UC-grain line list) - `llasof` 2026-11-26. The DBF is the case database; the line list is a different export of a different view and did not arrive in this drop.
- `SOPS` - its five xlsx inputs are unchanged, newest 02-Dec.
- `WPV`, `WPVH`, `WPVAN` - register and history payloads, not derived from these files.
- `WMETA.ref` is 2026-12-23, which already postdates the new newest onset of 2026-12-11, so the watch-list vintage set in the 23-Dec round still holds and the scoring did not need re-basing.

`tAFPD` (8001-8002) is fed by an empty `const DR = []` at 7999. That view is dead in all four builds and predates this round; it was left alone rather than quietly deleted.

### What was verified before stopping

- Gate on the patched master: 10 inline blocks, 0 syntax failures, `crlf=31,964`, `loneLf=0`, 29,184,751 bytes.
- The `AFPD` const line is byte-identical across all four builds (73,767 chars, md5 prefix `d9d6584ba1`), so the payload sync is complete even though the prose is not.
- Browser probe of the reloaded master: clean console; `AFPD` meta reads asof 17-Dec-2026, onset 2026-12-11, lab 2026-12-14; `tAFPDb` renders 36 rows; the month chart carries 12 points summing to 5,220 and the lab chart 12 points summing to 13,946; `window._RBD` reads cases 11 / afp 5,220 / pend 277 / blind 16; Bajaur scope reads cases 1 / afp 163 / pend 7 against master `c1` 0; the database CSV exports 11 columns x 36 rows; `svDays()` = 345 with `svWin()` at 1.058 per 100k annualised, and a December-only pick narrows to 11 days at 33.18.
- Screenshot review of the KPI grid and the month chart: six cards un-clipped, all twelve bars labelled, the December bar visibly distinct as the part-month.

### Not published

The payload swap reached all four builds because `refresh.py` writes the const in each. The seven hand-written lines (9242, 9608, 11106, 11116, 25046, 25188, 25323) exist **only in `index.html`** - confirmed by grepping each marker across the builds, all five distinctive strings return 1 in the master and 0 in the other three. Propagating them is `push_master.py`, which is a publish action, and no publish words were typed for this round. The other three builds and the live site therefore still show the pre-fix confirmed-case figure and the `AFP.REC` source names. **Closed by the 26-Dec round below**, which was published with `push_master.py`: the master is the only hand-edited file, so that sync carries this prose plus every 26-Dec payload into the other three builds.

## The 26-Dec round: NID Dec-26 LQAS lands, its PCM enters for the first time, and reported-form DQA becomes its own card (2026-12-26)

The owner downloaded the post-campaign trio for **NID Dec 2026** into `C:\Users\HD\Downloads` between 10:38 and 10:39 and asked for all three to be incorporated, for the three pages left open in the built-in browser to be re-checked, and for the NEOC DQA of *previous* campaigns to be backfilled if the dashboard was missing it. All four landed in one publishable round; two re-reads moved nothing and say so.

| file (read 26-Dec) | grain | what it gave |
| --- | --- | --- |
| `lqas_2026-12-26_10-38-18.xls` | UC (104 lots) | the round's lot list, with all seven missed-child reasons |
| `lqas_2026-12-26_10-38-25.xls` | district (20) | the same 104 lots summarised, used as the reconciliation target |
| `PCM_Cluster_Analytics (1).xls` | district (4 + Total) | the round's first PCM read: 1 977 checked / 1 852 finger-marked / 125 missed |
| `icm_zero_zero_2026-12-26_10-39-14.xls` | UC (24) | DEC-26-1 block scores and portal overall score |
| `icm_zero_zero_2026-12-26_10-39-21.xls` | district (12) | DEC-26-1 band mix per district, the roll-up the UC rows must re-add to |
| `/analysis/dqareport/` page read | UC + district | NOV-26-1 (20 UCs / 9 districts) and SEP-26-1 (12 / 4), which had no export on disk |

### LQAS: 104 new lots on top of a 920-row re-index

`python _refresh/extract_lqas.py` parsed both grains as HTML tables and reconciled them **lot for lot** before writing anything: 104 lots in 20 districts, 89 pass / 13 intermediate / 2 fail, 160 missed children re-adding from 21 team-did-not-visit, 75 team-visited-but-missed, 55 away and 9 refused, with as-yet/unregistered/born and the portal's "others" bucket all 0. `LQR` therefore went 920 → **1,024 rows** and `LQM.camps` from 7 → 8 with `NID DEC 26` at the head, so every older round's `ci` shifts by one. That shift is proved, not assumed: `_refresh/_apply_1226_data.py` re-signals the 920 old rows at `ci+1` and requires them to match the new file's `ci>0` rows cell for cell across the fourteen identity/reason keys, and separately requires the Nov-26 lots to still re-add to their published `PCM.lq` row (80 lots, 67/9/4, 157 missed, 14/90/44/9 by reason). Both asserts passed, which is why the Sept/May/Apr/Feb/Dec-25/Oct-25 figures, the E-LQAS card and the Last-3-campaigns deck needed no edits at all.

The Campaign indicators plate is the one place the new round needed code, because the plate's LQAS columns come from the *data pack* (`PKX.lqas`), which is UC-grain from the Indicators CSV and has no Dec-26 export. Rather than type a second copy of the lot figures, `cmInit()` now rolls Dec-26 up from `LQR` at its own `ci` (`decLq`, keyed on `INDIC.dn`) and feeds it through the existing `cinMerge`, mapping onto the pack's 14-slot taxonomy and leaving the four reasons the lot export does not carry at -1 so the plate prints a dash, never a 0. `patch_lqas_views.py` / `patch_cin_lqtm.py` were deliberately **not** re-run - their assertions describe the rounds they wrote, and re-running them against a UC-grain-less round would have rewritten the Nov/Sept rows to chase a figure the pack does not hold. Verified at the plate's Total row: 89/13/2 = 104, 85.6 % pass, NT 21, TVBMC 75, NA 55, REF 9, LQAS Total Missed 160, and the caption names the round, its read date and its 20-district sample instead of implying the 37-district scope. The Monitoring tab's LQAS card picks the round up on its own and now reads "NID DEC 26: 15 of 104 lots did not pass (14.4%)".

### PCM: the round's first PCM export, and the grain it is stuck at

The Dec-26 cluster-analytics export is **district grain** - Waziristan North, Dikhani, Tank and Waziristan South Upper, plus the workbook's own Total row - so it could not go through `refresh.py run --only pcm`: that run rebuilds the whole payload from its own patterns and would have dropped the Nov-26 UC rows the Dec-26 file cannot supply. `_refresh/extract_pcm_dec26.py` reads the four rows and asserts both identities the export must satisfy (checked = marked + missed, and the four reasons re-adding to missed) before emitting `ds` / `r` / `tr` / `lq` only: 1 977 checked, 1 852 finger-marked (93.68 %), 125 missed (54 no visit, 42 team missed, 23 away, 6 refused). No `cv` coverage chain and no `ad` ADV join is invented for the round, because the export carries neither. The new `PCM.ds` entry declares `grain:'district'` and reads `2026-12-26 · 4 of 37 districts`, which is what makes the Monitoring tab state its own scope; `PKX.pcm` still carries only SNID Nov-2026 for the same reason the pack's LQAS card does not carry December - it is a UC-grain card. `_apply_1226_data.py` also asserts that every Dec-26 PCM district already exists in the page's own campaign register (`CQ.icm['DEC-26-1']`), so the PCM rows cannot name a district the scope view does not know.

### DQA: a new card, plus the previous-campaign backfill

The dashboard had no DQA at all before this round - `grep -i dqa` over `SOURCES.md` and `sources.json` returned nothing, and there was no `const DQA`. The NEOC post-campaign DQA report scores how far the same children's count agrees across the team tally sheet, Form 2A, the district Form 2B, the DEOC's copy and IDIMS, which is a distinct question from PCM (were they marked) and LQAS (were they found), so it got its own card on Monitoring analysis sub-view **b** rather than being folded into either. `const DQA` is 3 rounds, 56 UC rows, 25 district rows: **DEC-26-1** 24 UCs in 12 districts from the two portal exports, **NOV-26-1** 20 in 9 and **SEP-26-1** 12 in 4 from the same-day page read, with each round's intake kind recorded separately in `DQA.read` so a page read is never presented as an export. Band cuts are the portal's own and the district rows are proved to reconcile with the UC rows at full scope (2 / 9 / 4 / 9, 0 / 8 / 7 / 5, 1 / 6 / 5 / 0 against 24 / 20 / 12 UCs), so the district table is a roll-up. The overall score is the portal's weighted figure and is **never** recomputed here; the 14 per-item percentages behind each block (56 cells per UC) stay out because the portal offers no item-level audit trail; a dash means no score was returned, not a zero, which is exactly the SEP-26-1 case; and `noqa` / `outofscope` name the rounds that returned no KP DQA (DEC-26-2, SP-26-59/62/64) and those outside KP on the page (SP-26-60/61) so an absent round is visible rather than implied.

Two defects surfaced during verification and are worth recording:

- The card rendered its four KPIs and then stopped. `renderDQA()` writes `el('cntDQA')`, and the markup the patch installed had a `#cntDQA`-sibling `#dqaNote` but no `#cntDQA` span, so a bare `TypeError` killed the rest of the card - silently, because the exception landed inside a `setTimeout`-deferred render. Fixed by adding the span to the UC-table header and dropping the round code from it (the code was already printed by `dqaNote`), which is the second time this round the "element id exists in JS but not in markup" class of bug bit; `_patch_1226_dqa.py` now asserts every new id occurs exactly once in the file, which catches the duplicate case but not the missing one, so the browser probe is what closes it.
- `fDist` and `fPCM` have no `.onchange` handler (they rely on a delegated listener), so driving them from a probe needs `dispatchEvent(new Event('change',{bubbles:true}))`; calling `.onchange()` throws `TypeError: fd.onchange is not a function` and looks like a page bug. `#fDQA` does carry its own handler.

Registered as `manual.dqa` in `sources.json` and as a `dqa` row in the MANUAL table, and added to the deck's own source register (slide 20) next to the PCM row it is read alongside, with the deck caveat extended to state that the Dec-26 PCM and DQA rows are not province-wide readings.

### Two re-reads that moved nothing, and one that was unreadable

- **SBC leftovers sheet** - a full cookieless `python _refresh/extract_sbc.py` run over the owner-shared sheet (27 tabs, 3,148 records, read stamped `2026-12-26T16:28:43+05:00`) diffs **clean** against the embedded `const SBC`: same 3,148 ids with 0 rows missing on either side, **0 rows with any field change**, identical campaign row counts and notes, identical audit tabs and identical 12/12 payload notes, the only difference being the read stamps themselves. So the sheet has not been edited since the 23-Dec install and nothing was re-injected. The 582 rows whose `u` is null are **intake allowlist nulls, not sheet blanks** - the same 582 rows are null in both reads; 212 of them carry no UC code at all and the rest are geography the local register does not match (the per-tab `unmatched_geography.u` counters sum to 561). A backfill from `const UCREG` was tested and rejected: 370 of the 582 carry a code and 364 of those exist in the register, but 36 of the matches disagree with the row's own district or tehsil, so installing it would relabel UCs from a second register while contradicting the geography in the same row. The names stay null and the intake notes say why.
- **Zero-dose children tracker** - the owner's tab is sitting on `https://zd.eoc.gov.pk/login`, so there is nothing to read and no session cookie was used to force one. `NDZD` therefore keeps its **20-Dec-2026 20:54-20:55 PKT** read (campaign day 9, recorded 50,159) and the card states that vintage rather than implying a 26-Dec figure. A tracker refresh needs the owner signed in on that tab.
- **NEOC post-campaign page** - did move, and is the source of NOV-26-1 / SEP-26-1 above. It also confirmed the round's own state: December still has no concluded UC-grain coverage export, and the market-survey card keeps its 21-Dec `PKX.ms` entry.

### What was verified before publishing

- Gate on the patched master: `blocks=10 bad=0 crlf=32076 loneLf=0 bytes=29,192,870`, i.e. every inline script parses and the file keeps its CRLF-only shape (a lone LF in a payload line is how the 21-Dec round almost shipped a truncated const).
- Every payload was parsed back out of the *written* file with `json.JSONDecoder().raw_decode` and compared to the input objects - `const` bodies are single lines, so a regex read silently loses rows, which is a documented past failure here.
- Browser probe of the reloaded master (DOM checks only): DQA card at all three rounds - KPIs, both tables with their pinned Total rows, both charts and all five captions - and again under a district-scoped filter; Dec-26 PCM KPIs, captions and 7 charts at plate index 14; the LQAS card's Dec-26 line; the plate's Dec-26 LQAS band and its 37-district-row header; the Sept/May/Nov single-campaign plate totals and the three-campaign multi view unchanged from before the re-index. `take_screenshot` is unavailable in this Browser panel (`NATIVE_BROWSER_VIEWPORT_UNAVAILABLE`) and `list_console_messages` returns nothing even for thrown errors, so this round has **no visual/rendering claim** - the verification is DOM-state, plus a helper-name sweep (`cinMerge`, `cmMatch` = 1 definition each, `decLq` local) that guards the single-file override trap.

### Still open after this round

- UC-grain NID Dec-2026 coverage is not compiled, so the round cannot enter `NOVUC`-style UC views; the DQA card shows only the sampled UCs. The PCM read is UC-grain since 30-Dec-2026 (38 UCs) but still covers 4 of 37 districts, and it files only the seven after-campaign count columns, so `PKX.pcm`, `PKX.lqas` and the plate still carry November rather than December - a December export with the cluster/household/spot-check columns would close that.
- DQA per-item block detail (14 percentages × 4 blocks per UC) remains excluded by choice, not by lack of data - it is on the portal page, but with no item-level audit trail it is not publishable as a figure a reader could check.
- `NDZD` waits on a signed-in tracker tab; `ZDLIVE` on a live funnel read.

### NID Dec 2026 in the map's Campaign picker, and the recorded-only round it exposed (26-Dec-2026, synced to all four variants and published)

The owner's first ask was answered by adding the `zrec` indicator ("Zero dose recorded: NID Dec 2026") to the front-page map's **indicator** dropdown `#hMSel`, published in `c4a8cb9`. The follow-up - "i cant see NID DEC-2026 campaign in District map list" - was a different control: the **Campaign** picker `#hMC` beside it, whose option list is built by `hmCampOpts()` from `ADV.c`. The round really was missing there. `hmAdvDist()` aggregated the register with `if(x[2]==null)return`, i.e. it threw away every UC row that has no **covered** figure, and `hmCampOpts()` then dropped any campaign whose covered `r` summed to zero. NID Dec 2026 is `ADV.c[43]`: 1,402 rows carrying recorded zero dose (50,543) with `covered` null on every one of them, because no covered column has been filed for the round - so the round collapsed to no districts and never reached the list. Proven against the live build before touching anything: the deployed picker holds 42 options ending at SNID Nov 2026, with no Dec-26 entry.

The patch keeps the covered aggregation byte-identical and adds a recorded-only tally beside it (`rn`/`un`/`f` per district), so the picker guard can qualify a round on recorded alone while `hmData('cov')`'s `p = c/r` denominator never moves. Recomputed from the written payload, SNID Nov 2026 is still 43,484 recorded / 28,624 covered over the same 27 districts and the coverage map still bands 5 / 9 / 13 / 10 with the same lowest list (WAZIR-N 0.0%, WAZIR-S Lower 41.5%, PESHAWAR 42.8%), so **no published percentage changed**. Exactly one round newly qualifies: `ADV` index 43.

Two guards keep the new option from changing anything anyone already sees:

- `hmCampDefault('cov')` picks the first campaign that actually has covered rows, so the card still opens on SNID Nov 2026 rather than on the newly-listed round.
- A Dec-26-only selection cannot draw a coverage map - every district would read 0%, which is an **absence of filing, not a measured nil**. `_hmOne` detects a covered-empty selection and routes it to `hmCovRec()`: the same choropleth as `zrec` but built from `ADV.c[43]`, titled "Zero dose recorded", stating the export date from `ADV.sm`, the share of the round total and the filed/total UC returns in each tooltip, plus the reminder that an unfiled UC writes 0 so every count is a floor. Two or more campaigns keep the existing per-campaign grid, so a recorded cell sits beside the Nov-26 coverage cell instead of being averaged into it.

`hmCovRec()` reads `ADV` while `zrec` reads `NDZD`, so the two routes were reconciled rather than assumed: `ADV.c[43]` and `NDZD` agree on **all 37 districts** and on the KP totals - 50,543 recorded from 1,301 of 1,402 UC returns - which is what makes the fallback honest. `zrec` itself is untouched by that patch (it never calls `hmAdvDist`); **the next round re-points it at ADV, so read that sentence as the state at publish time of this round only**. `git diff` is 17 inserted / 4 deleted lines, all inside `hmAdvDist`, `hmCampOpts`, `hmCampDefault`, the three new helpers and the `_hmOne` dispatch.

Verified on the local build (`http://127.0.0.1:8795/index.html?fix641b=1`, gate `blocks=10 bad=0 crlf=32097 loneLf=0 bytes=29,196,070`): 14 script tags parsed, indicator dropdown 41 options, campaign picker **42 -> 43** with NID Dec 2026 listed and unchecked, default button still "SNID Nov 2026"; Dec-26 alone fills all 37 districts in bands 6 / 10 / 11 / 10 / 0 with top-8 PESHAWAR 10,941 -> KHYBER 1,762 and PESHAWAR's tooltip "10,941 recorded / 21.6% of the round total / 102 of 103 UCs filed" - each figure re-derived from `const ADV` in Python, not read off the page; the Nov-26 + Dec-26 pair renders the 2-cell grid as described. `list_console_messages` is empty, and the tooltip needed a `mouseenter` (a bare `mouseover` sweep returns nothing), so that is a probe detail, not a page defect. **No visual claim**: `take_screenshot` is unavailable in this panel. `preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html` were then synced from the master with `push_master.py` (stamp 26-Dec-2026 21:10, all four gated `blocks=10 bad=0 crlf=32097 loneLf 0`; variants byte-identical to the master at md5 `4198e3a85fa458957c86217337690547`, internal `f9b8267f406fc5f079498e32c0f84771`) and published, so the deployed picker lists 43 campaigns. Live post-deploy check recorded separately below.

### "Zero dose recorded" made campaign-driven, so the indicator follows the picker (26-Dec-2026, master only - NOT synced, NOT committed, NOT published)

The owner's follow-up: "in zero dose section there is Zero dose recorded NID Dec-2026, it should be zero dose recorded so that when a campaign is selected and indicator is selected it shows for the same campaign." The option label was welded to one round and the map under it was hard-wired to `NDZD`, so `zrec` could not answer for any other campaign: `hmCampOpts()` returned null for it (no Campaign picker at all) and `HMNEW.zrec()` aggregated `decZdRows()` (the NID Dec-26 tracker read) with a "of the KP total" tooltip and `NDZD.label` in the title. That made the indicator list carry a data vintage as its name, exactly the pattern rejected for every other option.

`_refresh/patch_zrec_by_campaign.py` (C1-C7 exact-string edits + C8 positional block swap) re-points `zrec` at the same ADV register the covered map now uses, which the previous round had already proven against `NDZD`:

- option label `['zrec','Zero dose recorded: '+NDZD.label]` -> `['zrec','Zero dose recorded']`, and the round name moved into the map title where it belongs;
- `hmCampOpts()` now builds the list for `HMM==='cov'||HMM==='zrec'`, so the Campaign picker appears for `zrec` with the same 43 qualifying rounds; `hmCampDefault` falls through to `[o[0][0]]` = the newest qualifying round = NID Dec 2026, i.e. the default view is the same figures the owner was already shown;
- `hmCovSel()` reads `HMCamp[HMM]` instead of `HMCamp.cov`, because `HMCamp` is keyed per indicator and both indicators share one renderer;
- `hmCovRec()` became the one-parameter `hmRecMap(cav)`, with the vintage clause now derived per selection - `ADV.sm[<round>].d` as "export <date>" when a round has a filed summary, else "register as of `ADV.asof`", so a 2022-2025 round is never labelled with a 2026 export date - and `hmCovRec()` kept as a wrapper that passes the covered-empty caveat unchanged, which is why that published string stays byte-identical;
- `HMNEW.zrec()` is now `zrec(){hmRecMap(...)}`, 8 lines -> 1.

`_refresh/patch_zrec_floor_note.py` then restored one disclosure that the rewrite nearly lost: the published NDZD card ended its subtitle with "an unfiled UC writes 0, so every count is a floor", and a generic route that renders *every* round needs it more, not less - an absent UC contributes nothing to the district sum in any round. The clause now travels with both routes, so the phrase appears twice in the file and the `cov` fallback text is untouched.

`decZdRows()` was deliberately kept: 8 other consumers (the Synergy zero-dose register, the day-wise cards, the deck builders) still read it, and `git grep` proves it - the patch deletes only the map's use of it. `NDZD.label` is still referenced elsewhere, so the tracker const is not orphaned.

Verified against the local build (`http://127.0.0.1:8795/index.html?zrec643c=1#home`, gates `blocks=10 bad=0 crlf=32093 loneLf 0 bytes=29,195,116`, patcher gate `len 29182570 pinnedLabel 0 floor 2`), with every figure re-derived from `const ADV` by `_refresh/probe_zrec_expect_1226.py` rather than read off the page - the page matched on all of them:

| selection | title | bands x/h/m/l/n | top district |
| --- | --- | --- | --- |
| NID Dec 2026 (default) | 50,543 from 1,301 of 1,402 UC returns, export 2026-12-20 | 6/10/11/10/0 | PESHAWAR 10,941 |
| SNID Nov 2026 | 43,484 from 961 of 996, export 2026-12-10 | 5/9/6/7/10 | PESHAWAR 12,184 |
| NID Feb 26 | 55,868 from 1,337 of 1,418, register as of 2026-12-20 | 7/10/9/10/1 | PESHAWAR 14,075 |
| Dec 26 + Nov 26 | per-campaign grid, 2 cells of 37 paths, no duplicate ids | each cell its own bands | each cell its own round |
| Clear | "Zero dose recorded . no campaign selected", 37 grey, empty list | 0/0/0/0/37 | - |

PESHAWAR's tooltip on the Dec-26 selection reads "10,941 recorded / 21.6% of the round total / 102 of 103 UCs filed"; the register gives 10,941 over 103 UC rows with 102 carrying a non-zero figure, so the share is 10,941/50,543. Note the tooltip wording moved from "of the KP total" to "of the round total" - with a picker in play, KP is no longer the denominator's name.

Nothing already published moved: the front page still opens on `cov` / SNID Nov 2026 with bands 5/9/13/10 and the same lowest list (WAZIR-N 0.0%, WAZIR-S Lower 41.5%, PESHAWAR 42.8%), the covered-empty fallback still renders its byte-identical Dec-26 title, all 22 non-EPI indicator options paint districts without throwing, and the console stays empty. `git diff --stat` is 10 inserted / 14 deleted lines in `index.html` alone.

**This round was held back on purpose at the time it was written.** `preview.html`, `public/index.html` and `Zero_Dose_Digitization_Dashboard.html` still carried `e95d9a3` (the 21:10 build whose live byte-proof closed the previous round: Pages serves 29,163,973 bytes, md5 `8c3bd58a4a51862e8b928ef52e647eb2`, exactly the pushed blob, stamp 26-Dec-2026 21:10, 43 campaign options), and no publish words had been typed for this change, so `push_master.py`, the commit and the push all waited. The owner's *"publish all the changes made"* later cleared both held rounds together; see the published paragraph at the end of the AFP master section, which covers this one too.

## The 25-Dec AFP master refresh: eight more days of entry, and the register-vs-master WPV1 gap closes (written 26-Dec-2026 as a master-only round, published the same evening)

The owner's instruction was *"chief you can also check the the c:/downloads for freshly downloaded surveillance files."* That is the sanctioned channel for this round: inventory and extract from local disk, no portal fetch with the owner's session. The sweep found one genuinely fresher surveillance source - the AFP case + lab master pair - and it is now installed in `index.html`. Nothing else surveillance-related moved.

### What arrived, and how it was dated

`AFP (3).ZIP` (2,635,167 B) and `AFPLAB (3).ZIP` (2,889,334 B), both downloaded **26-Dec-2026 21:32**. Each carries the Epi Info `.REC` + `.MDX` pair for the same database, and the masters themselves are stamped a day older than the download - which is precisely what a browser filename cannot show:

- `AFP.REC` 28,121,266 B, md5 `60f8333a9f27e35be3a62724a7723c30`, master dated **25-Dec 10:11** - 26,248 KP AFP cases across onset years 2022-2026.
- `AFPLAB.REC` 75,918,584 B, md5 `b798c5995528404bb50a70a7fe3288cd`, master dated **25-Dec 10:28**.

Eight days newer than the installed 18-Dec cut, whose own `asof` read 17-Dec-2026. Both were unpacked into `_refresh/tmp/afp_1226/` - scratch, never committed, and these ~104 MB masters must stay out of every commit - and read by the existing `_refresh/extract_afpd.py` **without a single line of change**. Its own cross-check line is the proof the payload is internally consistent before anything touches the page:

> `OK afpd 73780 26248 KP AFP cases 2022-2026, 5357 in 2026 (onset to 2026-12-16, entered to 2026-12-24): adequacy 86.5%, notified <7d 79.7%, investigated <48h 92.8%, 108 zero-dose, 11 WPV1, 261 pending; lab 2026: 14302 specimens, 14347 results (to 2026-12-24), 13 PV1 / 1503 NPEV isolations, median turnaround 15d (31.9% within 14d)`

`_refresh/_afpd_diff_1226.py` ran first as a read-only leaf-delta diff against the embedded const: **741 leaf deltas, no structural change** - same keys, same `k` / `mk` order, same 36 districts, same 5 years. That is what turned the rest of the round into a payload swap rather than a figure-by-figure prose chase, and the prose sweep confirmed it: all 67 `AFPD` references derive their numbers from the const, and the strings `17-Dec-2026`, `AFP.DBF` and `AFPLAB.DBF` occur nowhere outside the const line itself.

### Why this went in through its own patcher, not `refresh.py`

`refresh.py inject` is a **sync**, not a master edit: `cmd_inject` (refresh.py:378) loads all four variants, swaps the const in each, bumps the `Updated` stamp, appends a `version.txt` note and writes state - i.e. running it would perform the propagation the owner has not authorized in typed words. So the round got a single-purpose, master-only patcher.

`_refresh/patch_afpd_1226.py` locates the const with `dashpatch.payload_span`, parses it out of the *written* file with `json.JSONDecoder().raw_decode`, and refuses to proceed unless the embedded text round-trips exactly through `srcutil.dumps(old)` - a format-changing payload swap is how a const silently loses rows. It then requires the new object to be structurally equal (same `keys`, `k`, `mk`, `yrs`, `d`, `dm`, `zm`, `mm`), monotone in every count that can only grow (`n, ad, n7, i48, zd, du, c1, cw, c3, d1, d2, d3, zc, zi`), free to move either way only where a reclassification can move it (`cp, zp`), and **strictly fresher** on `asof`, `onset`, `lcoll`, `lres` - compared as real dates through a month-name map, not lexically, since `%d-%b-%Y` strings sort wrong. `index.html` is written to a temp file and `os.replace`d, and the CRLF count is asserted unchanged. `--dry-run` runs every assert and writes nothing.

### What moved (2026, KP-wide)

| measure | 17-Dec build (published) | 25-Dec master (this round) |
| --- | --- | --- |
| source files | `AFP.DBF` / `AFPLAB.DBF` | `AFP.REC` / `AFPLAB.REC` |
| entered to / latest onset | 17-Dec-2026 / 2026-12-11 | **24-Dec-2026 / 2026-12-16** |
| lab collection / results as of | 2026-12-14 / 2026-12-14 | **2026-12-21 / 2026-12-24** |
| AFP cases | 5,220 | **5,357** (+137, +2.6%) |
| stool adequate | 4,525 (86.7%) | 4,636 (86.5%) |
| notified within 7 days | 4,186 (80.2%) | 4,271 (79.7%) |
| investigated within 2 days | 4,858 (93.1%) | 4,969 (92.8%) |
| dose count blank | 112 | 134 |
| zero-dose AFP | 105 | 108 |
| CLASS-1 (WPV1) | 10 | **11** |
| classified CLASS 1 or 2 | 10 | **11** |
| pending classification | 277 | **261** |
| discarded (CLASS 3) | 4,933 | 5,085 |
| 3+ doses | 4,936 | 5,048 |
| zero-dose and pending | 5 | 2 |
| zero-dose and discarded | 99 | 105 |
| specimens / results | 13,946 / 14,041 | **14,302 / 14,347** |
| PV1 / NPEV positive records | 12 / 1,472 | **13 / 1,503** |
| median turnaround / within 14 days | 15 d / 31.6% | 15 d / 31.9% |

Four of the seventeen indicators did not move at all: `d1`, `d2`, `zw` and `zi`. The last two matter for interpretation - the case that newly reached CLASS-1 is **not** a zero-dose child and its stool adequacy status is unchanged, so this round added a confirmed case without altering the zero-dose-AFP story the watch list and the briefs tell.

The same pattern as the 18-Dec round repeats, and the same caution applies: the three timeliness percentages **fell** while every count rose, because the 137 cases entered during that week are notified and investigated slightly less often inside their windows than the year-to-date average. That is the honest read of the new rows, not a regression in the arithmetic. The `mon26` series moved only in its last three months - Oct/Nov/Dec `564 / 482 / 78` -> `567 / 499 / 195` - which is entry lag closing on the right edge, not a December surge. Worth recording: `AFPD.mon26` has **no consumers** in the page (`O.mon26` at 24282-24512 is a deck-local array built from `recs`, not from this const), so the series is carried and kept correct without being displayed.

The footprint was checked position by position rather than assumed. `y` changed **only** in its 2026 row, so 2022-2025 are identical and full-year 2025 still reads 5,411 - no historical caption needed re-basing. In `dy`, all 36 districts are identical for 2022-2025 and 33 changed for 2026. `d` (the 2026 district grid, which is `[n, ad, n7, i48, zd]` per district, not a year series) moved in 31 of 36 rows; `dm` 30 of 37 keys, `mm` 33 of 37 (the 37th being the KP roll-up), `zm` 6 of 36. In `lab`, `sm` and `rm` changed **only at index 11** - December, 444 -> 800 specimens and 614 -> 920 results - so November and every earlier month are byte-identical. Peshawar stays the largest district at 682 cases.

### The 10-against-11 gap closed, and the caption that would have gone stale

The 18-Dec round documented (the section headed *"The 10-against-11 gap, and the fix that followed it"*) that the master held 10 CLASS-1 cases while the EOC WPV register carried 11, and named the cause: Bajour case `KP/33/26/162` (onset 2026-12-05) was present in the master with a blank `CLASS` field. In this drop it carries CLASS 1, so `c1` and `cw` both move 10 -> 11 and **the two sources now agree**. The divergence is closed for now - but it is a divergence of process (the register records confirmation when the classification is made; the master lags by however long data entry takes), so it will reopen on the next new case.

That is exactly why the caption was not simply re-typed. `capAFPD` previously asserted in prose that *"Expert classification in the master lags the EOC register ... because the newest case is entered there but not yet classified"* - a sentence that, left alone, would have printed "11 ... against 11" while explaining a lag that no longer exists. The edit at line 11222 makes it a three-way branch that still derives both numbers at runtime (`AFPD.y['2026'][AFPD.k.indexOf('cw')]` against `WPV.length`), so the caption states whichever relationship is true and cannot go stale against either source:

- master **below** register: the old lag sentence, with its reason;
- master **equal** to register: "Expert classification in the master now matches the EOC register: 11 CLASS-1 cases for 2026 in the database, the same count the register confirms - confirmed-case counts on this site are read from the register, and this round the two sources no longer disagree.";
- master **above** register: the master's extra classification is disclosed and the register is still named as the published source.

No confirmed-case *figure* changed anywhere, because none was ever read from the master: `WPVL.length` (9470), `WPV.length` (7971, 19784, 19806, 19808, 20564) and the register-scoped filter in `rbData` are the site's confirmed counts, per the rule set in the 18-Dec round. The new `_cwM` local was swept against the single-file name-collision trap - it appears on 2 lines only, both inside this statement.

### One structural fact about the card, found while verifying

`cntAFPD`, `kAFPD`, `capafpdM`, `capafpdL`, `capAFPD`, `tAFPDb` and `btnAFPD` are written by `renderSurDB()` (11200), whose **only call site is 13496** - `renderSurvW();renderSurDB();` inside the Surveillance renderer. On the `afp` tab the router (7669) calls `renderAFP()` (7982) -> `renderAFPMaster()` (7941) for the case-database views and never reaches `renderSurDB`. So those elements read empty *and hidden* on `afp` by design; a probe that lands on `afp` and finds a blank caption is testing the wrong tab, not a broken card. Each id occurs exactly once in the file, and the card populates correctly once the `surv` tab is active, so verification for this round drives `surv`.

### Checked, and deliberately not moved

- `AFPUC` - still `asof 2026-11-12`, `src "LineList-2023-2024-2025-2026 (2).xlsx"`, 20,874 rows. The UC-grain line list is a different export of a different view, no fresher copy exists in `Downloads`, and the page already labels it as the older snapshot.
- `AMETA` - `ZD List.xlsx`, asof 2026-10-08, Jan-Sep 2026. Same reason.
- `SURVW` - the published weekly log's newest row is still 02-Dec-2026 and no newer weekly export is on disk, so the MSRM captions stay where they are. The master running a week ahead of the weekly log is the documented division of labour between the two payloads, not a discrepancy to reconcile.
- `SOPS`, `WPV`, `WPVH`, `WPVAN` - different sources. The register is where an 11th confirmed case would have to arrive and it already holds 11.
- `WMETA.ref` = 2026-12-23 postdates the new newest onset (2026-12-16), so the watch-list vintage set still holds and the scoring needed no re-base.

### A discovery blind spot this round exposed

`python _refresh/refresh.py status` reported **`afpd up to date`** while a week-newer master sat in `Downloads`. The cause is narrow and belongs in a deliberate fix, not a mid-round change: the `auto.afpd` `patterns` list accepts `AFP.DBF`, `AFPLAB.DBF`, `AFP.REC`, `AFPLAB.REC` and each with a ` (*)` dedup suffix, but **not `.ZIP`**, and `extract_afpd.py` contains no `zipfile` handling at all (other one-off scripts such as `_icm_cmp_1217d.py` do unpack zips, so the gap is specific to this slot rather than a repo-wide absence). Portal surveillance drops arrive as a zip holding `.REC` + `.MDX`, so discovery can only ever see an already-unpacked copy. Until the slot gains zip awareness, an AFP/AFPLAB drop must be unpacked first, and freshness judged on the master file's own timestamp rather than the download time. The `sources.json` note now states that, and corrects the stale lag sentence.

### What was verified, and what is not claimed

- Gate on the patched master: `blocks=10 bad=0 crlf=32,094 loneLf=0 bytes=29,195,697` (29,183,147 chars), with the `Updated 26-Dec-2026 21:10` stamp deliberately left alone at that point because the patch itself does not sync; the stamp moved to 22:41 only when the publish ran.
- The const line grew 73,766 -> 73,794 chars (+28), matching the extractor's reported 73,780 payload body chars.
- Browser probe of the reloaded master at `http://127.0.0.1:8795/index.html?afpd1226c=1`, **`surv` tab**: caption reads "master cases entered to 24-Dec-2026"; KPI grid 5,357 cases, onset to 2026-12-16, full-year 2025 5,411, adequacy 86.5% (4,636), notified within 7 days 79.7% (4,271), investigated within 48h 92.8% (4,969), 108 zero-dose; lab caption 14,302 specimens to 2026-12-21 and 14,347 results to 2026-12-24, median 15 days, 31.9% within 14, 13 PV1, 1,503 NPEV; `svHint` "5,357 AFP cases, 108 zero-dose, 261 pending"; and the **match** branch of `capAFPD` rendering "Expert classification in the master now matches the EOC register: 11 CLASS-1 cases ...". Console clean. `take_screenshot` remains unavailable in this Browser panel, so this is DOM-state verification and carries **no visual or rendering claim**.
- Also proven before the swap: `AFPD.asofm` exists in **neither** the old nor the new payload, and all six readers (11216, 13471, 13487, 13492, 13645, 13650) use `(AFPD.asofm||AFPD.asof)`, so the absent field falls back safely instead of printing `undefined`.

### Published

The owner typed *"publish all the changes made"* on 26-Dec-2026, which covers this payload together with the `zrec`-by-campaign round above. `push_master.py --dry-run` first re-proved that the internal build regenerates byte-for-byte from the master plus its own `VCH`/`AFP`/`WPV` payloads, and reported master 29,183,516 -> 29,183,147 chars (-369 against the previous copy). Before overwriting anything, a line-level `preview.html` against `index.html` diff returned **exactly 10 opcode groups**, each attributable to one of the two rounds - the `AFPD` const, `hmCampOpts`, the two-line conditional `capAFPD`, the `HMOPT` label, the one-line `zrec()`, `hmCovSel`, the `hmCovRec` -> `hmRecMap(cav)` rewrite, the map title and its `vin` clause, the title tail, and the restored `hmCovRec` wrapper - so the sync could not silently drop a hand-built view.

Then `python _refresh/push_master.py` wrote all four files: `index.html` at 29,195,697 bytes, `preview.html` and `public/index.html` byte-identical behind it at the same md5 `456253291ba6d4bdb22928e880cfbaae`, and `Zero_Dose_Digitization_Dashboard.html` at 29,365,669 bytes / md5 `286b1134c8b44fb7e197c8cadcd916b1` because it keeps the unsanitised registers. The stamp moved 26-Dec-2026 21:10 -> **22:41**. All four then gated `blocks=10 bad=0 crlf=32,094 loneLf=0` and each carries every intended marker exactly once (`"asof":"24-Dec-2026"`, `"src":"AFP.REC"`, `['zrec','Zero dose recorded']`, `HMM==='cov'||HMM==='zrec'`, `function hmRecMap(`, `const _cwM=AFPD.y['2026']`, `now matches the EOC register`), with `an unfiled UC writes 0` legitimately twice - once on the campaign-driven `zrec` title and once on the covered-empty fallback. Stale-marker sweep across all four: `AFP.DBF` 0, `17-Dec-2026` 0, `Zero dose recorded: NID` 0. In each build `AFPD.y['2026'][cw]` is 11 against `WPV.length` 11, so the caption takes the **match** branch everywhere, not only in the master. The commit carrying this file sits on top of `e95d9a3` on `main` and is the pushed blob that Pages then serves.

The deploy was proven on the **blob**, not on a log line. `git rev-parse HEAD:public/index.html` gives `73d888087f0db5dcf6b0c0e55244432d122f0090` and `git cat-file -s` gives 29,163,603 bytes - CRLF already stripped by `core.autocrlf=true`, which is why the served object is 32,094 bytes (one CR per line) smaller than the 29,195,697-byte worktree file. The GitHub contents API for `public/index.html` at that commit returned the same sha and the same size, and a `Range: bytes=0-0` GET returned `Content-Range: bytes 0-0/29163603` with `Last-Modified: Sat, 26 Dec 2026 17:51:40 GMT`, so the edge object is that blob. A full download of the served copy hashes to md5 `05a2ce7540e3056822b9f700737539cb`, identical to the local build normalised the same way the blob was, and it carries `Updated 26-Dec-2026 22:41`, `"asof":"24-Dec-2026"`, `function hmRecMap(` and `now matches the EOC register` once each with `AFP.DBF` and `17-Dec-2026` at zero.

Driving that byte-identical copy in the built-in browser over local http (not the CDN) is what stands in for a live click-through, because the Pages URL itself truncated three times on this machine - `readyState: complete` with 854,298 chars, 536 nodes, zero inline scripts and `setTab` undefined, i.e. the document never arrived, which says nothing about the build. On the served bytes: `#hMSel` lists the option as exactly **Zero dose recorded** (41 options, no campaign name in the label), `hmCampOpts()` returns **43** campaigns for it, and the map follows the selection - default `c43` reads "Zero dose recorded · NID Dec 2026 - 50,543 children from 1,301 of 1,402 UC returns · export 2026-12-20 · an unfiled UC writes 0, so every count is a floor", `c0` reads SNID JAN 22 with 63,082 from 849 of 881 returns and falls back to "register as of 2026-12-20", `c40` reads SNID May 2026 with 32,750 from 871 of 928; all 37 districts repaint each time and a three-campaign selection renders the 3-cell per-campaign grid. The pre-existing `cov` indicator is untouched on the same load ("ZD children covered · SNID Nov 2026 Target 90% · 27 of 37 districts with data"). The surveillance tab renders the new master: "2026 · all months: 5,357 AFP cases, 108 zero-dose, 261 pending. Master AFP database entered to 24-Dec-2026, latest onset 2026-12-16", the **match** branch of the classification note (11 CLASS-1 in the database against the register's 11), and lab text "14,302 specimens collected in 2026 (to 2026-12-21); 14,347 results reported in 2026 (to 2026-12-24) ... median 15 days, 31.9% within 14 days. 13 PV1 and 1,503 NPEV positive lab records". No `AFP.DBF`, `17-Dec-2026` or `5,220` string survives anywhere in the rendered pane. No screenshot was available, so this is a DOM assertion, not a visual review.

**This closing paragraph is documentation written after the push and is deliberately uncommitted.** Nothing on `main` needs it; the site already serves the verified blob. It waits for the owner's next publish words along with whatever round travels with it.


**29-Dec-2026 05:01 PKT - wording correction, no data change.** The NID Jan-2027 hero chip, its hover bubble, the awaiting-dates card and the launch-bubble subtitle read 'the latter half of January 2027'. That was correct English for the second half of the month, but it reads as a misspelling of 'later' to anyone skimming a page that goes to EOC and WHO, so all four strings now read 'second half of January 2027'. Same character count, so no reflow and no other line moved. _cqd_c.py carries the phrase in 7 places including its STAY assertion list, so the extractor moved with the shipped text; the stage C paragraph above was corrected in place rather than left to contradict the page. Verified from the built files: 0 occurrences of the old phrase in each of the four variants, sizes unchanged at 29,285,727 and 29,455,699 bytes, the three public builds still md5-identical, stamp 29-Dec-2026 05:01. Left uncommitted and unpublished pending the owner's publish words.

## The 29-Dec daytime round: the cases-by-district download spans every year on file, the triggers did not move, and three UI rounds ship

Four separate owner requests travelled together and are published together. Two are data questions
(the trigger register, the surveillance download), three are presentation (header scope prose,
top-nav icon colour, the photograph strip). Nothing here re-types a figure: the new table reads the
same dictionaries the charts already plot, and the trigger pass changed no table at all.

### The report, and what the button was actually doing

*"Chief check surveillance section, surveillance overview , Cases by district when click download it
only shows cases from 2023 to 2026 and not all, also add table download option as well and correct it
and publish the changes"*

The complaint is precise and so is its cause. The Surveillance overview card header had **one**
download, `btnNScsv`, and it exported `const KSOC` - the EOC "Key Social Characteristics" summary -
which the portal holds for **2023-2026 only**, four rows. So the file was correct for what it was
exporting and wrong for what its label promised: no downloadable table on that card spanned the
years the trend chart plots. The register-as-printed 2010-2018 table below it had its own button, so
the honest summary is that the page could give you 2010-2018 or 2023-2026 in a file, and nothing
gave you 2010 onward.

### The all-years matrix, built out of the charts' own numbers

`renderWVAll(get,isH,YRS,selSet)` was installed immediately before `renderWVHist()` (the renderer it
shares its two sources with) and is called on every pass from the same statement that runs the
register table. One row per district, one column per year in the Years picker, all 16 years on file
by default, and the cells are read from `get(y)` - literally `const get=y=>H[y]||Y[y], isH=y=>!!H[y]`
at [index.html:19987](file:///C:/Users/HD/Documents/kp-zero-dose-dashboard/index.html#L19987), the
same authority the trend chart, the district chart and the cards use. Register years (2010-2018) are
tinted grey, line-list years red, and every column header carries its own `tt` title naming which
source produced it, so the exported file says the same thing the screen does. A pinned `tfoot` gives
the KP total, labelled with its roll-up level.

The header keeps two buttons now, both iconned, and the social-characteristics export moved onto the
profile block under its own label:

- **Cases by district (CSV)** and **Cases by district (Excel)** - `tWVAll`, the all-years matrix.
- **Case profile (CSV)** - `KSOC`, on its own table, with a counter that states how many of the
  summary's four years the current selection includes.

`csvDownload`/`xlsxDownload` needed no change; the Excel twin only needed an `XLTAB` entry so its
sheet tab reads "Cases by district, all years" instead of a filename stem.

### What this did *not* touch, and why

The deck slide was left alone deliberately. `nsSlide` builds its chart from `const ys=yrs.slice(-4)`
under the heading "Cases by district, last 4 years" - four years is what that heading says it is, so
"not all" does not apply to it. Same reasoning for the register-as-printed table and its download,
which stay 2010-2018 and were proved unchanged.

### Verified against the payload, not against itself

The rendered table was compared with an independent Python derivation from the embedded consts:
**32 district rows, 783 cases, 16 year columns** (2010-2026 with no 2021), per-year sums
**98/82/47/76/247/33/10/1/8** for the nine register years and **82/22/20/4/22/20/11** for the seven
line-list years, i.e. 602 + 181 = 783 - matched cell for cell. The four profile years in the new
table read **4/22/20/11**, identical to `KSOC`'s own case counts, which is the proof that the fix
widened the span without moving any figure the old export already printed.

The captions surfaced the source conflicts on their own rather than being written around them:
**2019** register 93 against line list 82, **2026** register 10 against line list 11, both named in
`capWVAll` (1,325 chars) with the register-as-printed view pointed at the table below. Five district
spellings in the sources are not on the current 37-district list; they keep their source spelling and
are listed in the caption instead of being merged into the areas they were later split into.

Exports were proved by stubbing `csvDownload`/`xlsxDownload` (no files written) on the live DOM:
`WPV1_cases_by_district_all_years_2010-2026_KP.csv` - **18 columns, 33 rows** (32 districts + total) -
and its `.xlsx` twin; `Polio_cases_key_social_characteristics_2023-2026_All_districts.csv` - 4 rows;
`WPV1_cases_by_district_2010_2018_9yrs_All_districts.csv` - 31 rows, byte-identical behaviour to
before. A 3-year pick (first 2014, last 2026) exported **5 columns / 20 rows, 280 cases** and named
the span it was given, which is the check that the picker drives both the table and the filename.
`kscCnt` renders "4 of 4 summary years (2023-2026)". The bug found on the first pass and fixed the
same day: `renderWVAll` contained a leaked Python variable name (`+M+`), which threw at runtime, left
`wvAllCnt` and `capWVAll` empty and never wired the two header handlers - `node --check` passed it,
because the syntax was legal. `repair_cases_all.py` replaced that one line, and the same fix is now
in `patch_cases_all.py` so a re-run from the backup reaches the same bytes.

### Trigger re-read: nothing moved, so nothing was re-injected

*"chief also check triggers section from NEOC dashboard opened in built-in browser and update if
anything is updated"* - the answer is that the register had not moved since the 20-Dec install. The
owner's signed-in tab was read in the filter state they left it (NID DEC 26 = DEC-26-1, province KP,
dataview 3 UC Wise, campaign_day 1, all seven triggers), rolled up by `_trig_roll_1229.py` and
compared per UC against `out/trig_1220.json`. All six tables identical - mpqa 48/7/55/55, icm
325/106/375/368, admin 57/58/115/0, mcov 3/3/6/0, stillna 2/2/4/0, stillref 0/1/1/0 - the same 472 UC
codes over 36 districts, no flag/score/percentage field changed, and the portal's own total row
printing the same 165 missed / 567 poorly covered areas. `patch_trig_1229.py` therefore moved only
`"asof":"2026-12-20"` -> `"2026-12-29"` and the prose that names which read produced each comparison;
`day` stays 1 and no register was rewritten. The portal tab was read from the DOM only and left where
the owner had it.

### Three presentation rounds that had been sitting master-only

All three were verified on 29-Dec and never propagated, because the owner's publish words had not
arrived; they ride this publish. Each is documented from its own patch script:

- **Header scope prose behind a popover** (`patch_hdpop.py`, marker `id="hdStyle"`). The ~1,000-char
  `.sub` provenance line keeps its bytes untouched inside a `.hds` wrapper and only gains
  `display:none`, so the refresh patches that rewrite those sentences still find their anchors. One
  pill button hands the node to the existing `ntOpen`/`ntClose` note machinery, which is why
  outside-click, Escape, resize and scroll already close it and the print rules hide the trigger with
  the header. `ntOpen` gained an optional width argument instead of a forked function, and the panel
  styles key off `.hds` **never** off a class on `#ntpop`: that one element serves every note in the
  app and keeps its classes, so a panel-level marker would leak chip styling onto the next note
  opened.
- **Colourful, interactive top-nav icons** (`patch_tncolor.py` + `patch_tnact.py`, marker
  `id="tnColor"`). Nothing here picks a colour - each menu button already carries `--mc` from `TNM`
  and each tab `--tc` from its rail group class; the rules only change how a tile paints and answers
  the pointer (tinted gradient, expanding ring, sheen sweep on hover, a press that sets the tile
  down, heavier gradient when open). A menu added to `TNM` later inherits all of it. The repair was
  necessary: `patch_tncolor.py` copied `tnStyle`'s `.tnb.on` convention, but at runtime the bar
  carries `tnb act` on the current module and `tnb tnall` on the All chip, so the strongest colour
  state applied to nothing. Both selectors now exist (`.tnb.on .ti` x4, `.tnb.act .ti` x2) because
  `.on` is genuinely the class the in-module sheet tabs use.
- **Photographs behind a "Pictorial view" button** (`patch_gallery.py` + `patch_galico.py` +
  `patch_galesc.py` + `patch_galclose.py`, markers `id="galStyle"`, `id="galScript"`, `id="hpGal"`,
  `id="hpGalBtn"`). The nine `<figure>` blocks stay exactly where they are - the patch only wraps the
  existing `.hphotos` in a hidden dialog and puts the trigger where the strip sat, so no base64
  payload (100-300 KB each) is read, re-encoded or re-emitted. The figures keep their class, so the
  existing click-to-enlarge binding and the `#hpLb` lightbox (z-index 70, above the dialog's 64) work
  unchanged. The photograph count in the button label is read from the DOM, never typed, and the one
  main picture the owner asked to keep is the hero's own `--hbg` background, untouched. Three follow-
  ups the first pass needed: the camera icon path had been anchored into `TABICO` (tab -> icon name)
  instead of `ICO` (icon name -> svg path), so `SVGI(ICO[TABICO[tab]])` found nothing; the Escape
  guard had to move to the capture phase, because the lightbox's own document listener is registered
  earlier and fired first, so one keypress dismissed both layers; and closing the dialog while a
  photograph was enlarged left the full-screen picture floating over the front page, so `close()` now
  clears `#hpLb.hidden` too.

### Gates

`_refresh/_gate_1229.py index.html` on the working master: **29,319,563 bytes, md5 `6228cefb59`,
33,908 lines all CRLF (lone LF 0), 14 inline script blocks, node --check failures 0**, every marker
count as intended (`base64,` 10, `galopen` 0), and `const TRIG` re-read from the file as
`asof 2026-12-29`, `uc 472`, `day 1`, six tables with totals matching the 20-Dec install. Patch
chain for the master this round: `282ed59c82` -> `b5d275ebe6` (`patch_cases_all.py`) ->
`6228cefb59` (`repair_cases_all.py`). `take_screenshot` refused on this machine's hidden browser tab,
so every claim above is a DOM assertion and carries **no visual or rendering claim**.

### Published

The owner's typed words for this round were *"correct it and publish the changes"* on the
cases-by-district report and *"update if anything is updated and than publish all the changes made and
than publish all the changes"* on the trigger re-read, so the two rounds plus the three master-only
presentation rounds were released together. `push_master.py --dry-run` first re-proved that the
internal build still regenerates byte-for-byte from the master plus its own unsanitised
`VCH`/`AFP`/`WPV` payloads, then the real run wrote all four files: `index.html` at **29,319,563
bytes / md5 `77eb669d91c58f9f219a6741fbf6f7af`**, with `preview.html` and `public/index.html`
byte-identical behind it, and `Zero_Dose_Digitization_Dashboard.html` at 29,489,535 bytes / md5
`1db29bde4f5e6be7e2fb9dae51f1333b`. The stamp moved 28-Dec-2026 -> **29-Dec-2026 15:36** and only the
stamp line differed from the gated working master (md5 `6228cefb59`), which is the check that
propagation added no unintended bytes. Each build then gated independently on
`_refresh/_gate_1229.py`: **14 inline script blocks, 0 node --check failures, 33,908 lines all CRLF,
0 lone LF, GATE PASS** four times, with `const TRIG` re-read from each file as `asof 2026-12-29`,
`uc 472`, `day 1`, six tables whose totals match the 20-Dec install. `version.txt` and
`public/version.txt` carry a descriptive 15:36 entry rather than an auto-derived line, and
`_refresh/state.json` records `at 2026-12-29T15:36:53+05:00`, `chars 29306818`, both build md5s. The
29-Dec 05:01 wording correction also rode this publish: 4 occurrences of "second half of January
2027" and 0 of the old phrase in every build.

Commit `f873a8c` *"Make the surveillance cases-by-district download cover every year on file"* staged
22 explicit paths - the four HTML builds, both `version.txt` files, `state.json`, `SOURCES.md`,
`sources.json` and the 13 patch/roll/gate/doc scripts for the four rounds - and pushed `5abf3be..f873a8c
main -> main`, confirmed as `origin/main = f873a8ce2bb956b1a0e0c611959d481733abd032`. `_refresh/out`
JSON captures were deliberately not added (that directory has no tracked files), and `_refresh/neap_auto.log`
plus `hyperd.log` stayed unstaged, which is the whole remaining working diff.

The deploy was proven on the **blob**, not on a log line. `git rev-parse HEAD:public/index.html` gives
`62cc0b699076e34bea6cc07d613c0abd833882df` and `git cat-file -s` gives **29,285,655 bytes** - exactly
the 29,319,563-byte worktree file minus one CR per line (33,908), because `core.autocrlf=true`. The
GitHub contents API for that path at `f873a8c` returned the same sha and the same size, and the CDN
answered the first ranged GET with the *previous* object (29,265,665 bytes, `Last-Modified: Tue, 29 Dec
2026 06:02:56 GMT`); the second poll returned `Content-Range: bytes 0-0/29285655` with
`Last-Modified: Tue, 29 Dec 2026 10:39:46 GMT`, so the edge had caught up. Three further ranged slices
spread across the object (offsets 19,344,205, 26,834,733 and 26,839,017) compared byte-for-byte with
the same regions of the local blob - all three `match=True` - which is the cheap proof that Pages serves
this build without pulling 29 MB through the tool layer.

Unlike the three prior truncations on this machine, the live Pages URL loaded complete in the built-in
browser: `readyState complete`, 17,463 nodes, 18 script tags, 14 inline blocks, `setTab` defined, and
`tWVAll`, `hpGal`, `tnColor`, `hdStyle` all present on the live object - i.e. the four rounds reached the
CDN together. Driving it: `setTab('hsurv')` renders `#p-hsurv` with the new table at **32 rows x 18
columns**, count "32 districts · 2010–2026 · 783 cases", title "Cases by district, all years on file
(16 years, 2010–2026)", a 1,325-char caption, and **both** header buttons wired (CSV + Excel); the old
social-characteristics card below still reads "4 of 4 summary years (2023–2026)". The 05:01 wording and
the trigger `asof` were read from the same live payload rather than from the local copy.

**This closing paragraph is documentation written after the push and is deliberately uncommitted.**
Nothing on `main` needs it; the site already serves the verified blob. `take_screenshot` is still
unavailable on this machine's hidden tab, so every statement above is a DOM or byte assertion and carries
**no visual or rendering claim**.

## The 29-Dec evening round: a WPV1 case line list at council grain, and the AFP masters that moved with it

The owner downloaded four things into `C:\Users\HD\Downloads` on 29-Dec and asked for the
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

The two files this round wrote into `C:\Users\HD\Downloads` are verification artifacts of the
card, not deliverables. `C:\Users\HD\AppData\Local\Temp\afp1229` held the copied AFP
masters (`AFP.REC` 28,184,455 B, `AFPLAB.REC` 76,100,249 B); they are person-level, so that directory was
removed once the payload was installed. Nothing was lost by it: each member was read out of the
owner's own zip first and proved byte-identical to the copy on disk (`AFP.REC` md5 297749074d6c,
`AFPLAB.REC` md5 5386f558c8c7, both archives passing a CRC test), so re-extracting from Downloads
reproduces the masters whenever the extractor needs them again.

## The 29-Dec compliance round: month grain, per-table scope and CSV + Excel on all four EPI compliance tables

The owner asked, in one message: *"add months in compliance tables in EPI section and download options
as CVS and excel tables and custom selection for months if anyone wants to add more than one month. Also
i want you to add divisions dropdown and district dropdown with each compliance tables , also update the
Outreach, fixed and mobile and RCA tables if not updated. i will download fixed and mobile as well for
november and december 2026"*. Four asks, so four pieces of work: the payloads behind the Outreach,
fixed-site, mobile and RCA tables were rebuilt from the 29-Dec monthly exports; each of the four tables
got its own scope bar; each got a real CSV **and** a real Excel download; and the month picker takes any
number of months at once. `patch_erc1229.py` is the installer and `_refresh/_gate_erc1229.py` is this
round's gate.

### What the rebuild moved

Both exports the owner downloaded on 29-Dec cover months the site had never seen: the outreach checklist
run now reaches **Dec-2026** and the RCA run reaches **Dec-2026** too, and the October that had arrived
part-filed is now complete.

| register | committed before this round | now | what changed |
| --- | --- | --- | --- |
| `ESUP.rows` | 825 district-months, through Nov-2026 | **862**, 2024-08 - 2026-12, `asof` 2026-12-29 | Dec-2026 entered (37 districts, 3,068 fixed + 3,845 outreach + 90 mobile); Nov-2026 +10 fixed / +7 outreach |
| `ESUP` visits | 109,407 (23-Nov note) | **118,277** = 70,181 fixed + 47,943 outreach + **153 mobile** | the mobile stream is now a column of its own on every compliance table |
| `ERCA.rows` | 781 district-months, `to` = Nov 2026 | **819**, `from` Feb 2025 `to` **Dec 2026**, 120,152 visits / 1,111,628 children | Oct-2026 completed (**1,649 → 3,315** visits) and Dec-2026 entered (3,530 / 35,300) |
| `ERCA.u` | 1,406 union-council rows | **1,408** (1,375 distinct spellings) | +2 councils |
| `ERCA.um` | *absent* | **23,476** UC × month rows, `mos` = 23 months | new grain: it is what lets a UC table honour a month selection instead of only a whole-period figure |

`_refresh/_shrink_1229.py` reads the previous payloads out of `git show HEAD:index.html` and diffs them
month by month, district by district and indicator by indicator. **Nothing went down**: every ESUP month
and district is equal or larger, all 16 checklist indicators gained denominator (e.g. `sk` 107,973 →
114,782 sites seen), and every ERCA month is equal or larger. Against the 23-Nov per-file cache no
checklist export name that fed the earlier build is missing (all 55 old names present, 41 new), so the
file count in the old note (137) was a different counting basis rather than 36 lost sources; the rebuilt
note now states what the current cache holds (101 reads over 96 names, 5 of them present in both roots).

### The scope bar on each table

`ecBar()` writes one bar per table (`ecRVB`, `ecAGB`, `ecDGB`, `ecRFB`), all seven controls carrying an
icon: **Division** (`pin`), **District** (`map`, cascaded off the division, its title stating how many
districts are in the list), **Months** (`cal`, a checkbox popover grouped by year with All / None / Last 3
/ Last 6 shortcuts), **Rows** (`layers`, `<first column>` vs `<first column> × month`), **CSV**
(`download`), **Excel** (`table`), **Reset** (`swap`). `ECSC` holds each table's own `{dv, ed, mo[], by}`,
so four tables can be scoped four different ways at once, and the chart above each pane keeps following the
pane-wide selection - which the caption says out loud.

A table-local pick **replaces** the matching top-bar pick rather than narrowing on top of it (`ecOk`,
`ecUcOk`): if both applied, a district chosen in the header would silently veto the district chosen on the
table and every row would disappear. With no local pick the table follows the pane exactly as before, so
the shipped default is unchanged - this round is additive.

The month popover drives `ERCA.um` on the RCA table: selecting months re-sums the councils out of the UC ×
month grain rather than splitting a whole-period figure, and the row label and caption both restate the
period through one function (`ecPer`, so a total can never carry a subset's label) as
`Feb 2025 – Dec 2026 (23 months combined)`-style text.

### Downloads that are what they say

`ecDL()` binds both buttons to the **same** row set and header the table is drawing (`csvRaw` for CSV,
`xlsxDownload` → ExcelJS for the workbook), so a download is the view, not a summary const. Both take the
`.csv` stem: `xlsxDownload` swaps it to `.xlsx`, and if the CDN never delivers ExcelJS it falls back to
`csvRaw` **on that same name** - which is why a library miss cannot write CSV bytes into a workbook
extension. Filenames come from `ecFile()` and state their own scope: `EPIFM_Kohat_202610_by_month.csv`,
`EPIZC_KPwide_allmonths.csv`, the geography segment falling back through district → division → header pick
→ `KPwide`, and the period segment through single month → `Nmonths_from_X_to_Y` → the pane month →
`allmonths` (the RCA table naming `ERCA.from`–`ERCA.to` instead, since it has no month bound until one is
picked).

Two buttons already on the chart headers and labelled **"Download (Excel)"** emitted CSV bytes into a
`.xlsx` name. They are retired rather than relabelled: `btnAGcsv`, `btnDGcsv`, `btnRFcsv` are proved
absent by `_refresh/_gate_erc1229.py`, and the compliance bars replace them.

### Proved against the payloads, twice

`_refresh/_xcheck_erc1229.py` re-derives every on-screen cell from `ERCA` / `ESUP` in Python and compares
it with what the page renders: 37 payload groups = 37 rows on screen, unique labels, every cell equal to
its payload sum. **XCHECK PASSED.**

`_refresh/_xcheck2_erc1229.py` is the harder one: four CSVs and one workbook were captured out of the
running page by hooking the `Blob` constructor, so what it parses is the byte stream the buttons hand the
browser. Header order, one row per district/label/council, every cell, the `TOTAL ·` rows and their
roll-up-level labels, cross-table equality (organisation total = role total = district-table
fixed+outreach+mobile = **118,277**), the workbook as a real OOXML package (16 parts, sheet tab *Field
monitoring by district*, header row frozen, autofilter, counts as numeric cells under built-in `numFmtId
3`, percentages under a custom `0.0"%"` numFmt, header fill `5B21B6`) - all of it. **DOWNLOAD CROSS-CHECK
PASSED.**

That verifier also turned a hand-wave into a derived fact. The UC grain sums to 120,131 visits /
1,111,473 children while the district grain says 120,152 / 1,111,628, so the two CSVs differ by exactly
**21 visits / 155 children**. Comparing `rows` against `um` cell by cell locates all of it in **3
month-district cells whose UC register is thinner than the district register** - 2025-02 Kohat
(1,133/7,433 vs 1,122/7,378), 2025-02 SW Mehsud Belt (200/1,757 vs 196/1,717) and 2025-07 SW Mehsud Belt
(335/3,271 vs 329/3,211) - and proves no cell runs the other way, so the shortfall is thin reporting at
council level, not a roll-up loss. The assertion is pinned at `(21, 155)`.

### Reading the tables honestly

`IPV-1` is non-zero in only **6 of 819** district-month rows (50 doses across 1.1m children checked:
Feb-2025 Khyber 7 / Mardan 7 / Swat 10, Jul-2025 Mohmand 6 / North Waziristan 11, May-2026 Mardan 9), so
on any antigen column it reads as *not recorded at RCA visits*, not as zero coverage. HepB-BD is blank in
51 rows, OPV-0 in 2 (both Mar-2025 Swat belts) and Rota-2 in 1. **41 UC-month rows report visits with 0
children checked** - 39 of them in March 2026 - which is why the UC table keeps a council out of its
percentages until its own `k` is non-zero. There are no pre-2025-02 RCA exports and no pre-2024-08
checklist exports at all, so an empty month on either axis is absence of source, never a 0%.

Union councils are named as monitors recorded them: 1,375 distinct spellings fill 1,408 district-council
rows, 30 spellings appear in two or more districts, and 446 month × name cells are carried by two or more
rows, so one council can split and the same name can mean two places. The table says so in its own caption
and the download keeps `UC (as recorded)` as the header rather than pretending to an authority the export
does not have. Kurram arrives as two export districts that share the site key `KURRAM` and stays that way.

### The Nov/Dec fixed + mobile files the owner still owes

No code is waiting on them. `extract_esup.py` reads every `Supervisory_Checklist_Report*.xls*` under
`D:\AMAZON DATA` and `C:\Users\HD\Downloads`, newest file wins per month × district × site type, and the
per-file cache is `_refresh/cache/esumon2.pkl`; re-running it and then the installer is the whole route.
Mobile is currently filed only in Nov-2026 (63 visits / 23 districts) and Dec-2026 (90 / 21), so those two
columns will grow and no new grain is needed. Monitor names and CNICs never enter the payload, and both
the gate and the second verifier assert that on both consts.

### Gates on this build

14 inline script blocks, all clean under Electron-as-node `--check`; pure CRLF (34,350 newline pairs, 0
bare LF); master 29,946,081 B, md5 `cfd8652e43ea57fa8aff18c31e4df7ae` after the stamp (`960974e376720c487b7616fc0a3f4690`
before it, the build the browser was verified on), **+572,428 chars** against the build
the variants carry (mostly the new `um` grain) - that is the count `push_master.py` prints and writes into
`version.txt`, measured disk-to-disk. Two other bases exist for the same edit and must not be mixed with it:
against `HEAD:index.html` *as committed* the delta is 572,219 chars, because the blob is LF-normalised while
the disk files are CRLF, and the newline pairs differ by 209 (34,350 now vs 34,141 at HEAD); quoting a disk
char count against a blob char count inflates the delta by that whole 34,141. See
[crlf-variant-hazard]: compare chars only with the tool's own numbers.
`_refresh/_gate_erc1229.py` additionally proves the retired buttons are gone,
`ECIDS.forEach(ecRender)` and `function ecDrawUC(){` are present, all four bar ids exist, the UC × month
keys are unique and in range, `um` re-sums to `u` with 0 mismatches, and neither payload carries a
person-level field. In the browser the patched pane drew all four tables and their bars with no console
error or warning; the captured downloads never reached `C:\Users\HD\Downloads` because the anchor click was
suppressed during capture.

### Published on the owner's words

The owner typed "publish the changes please" on 29-Dec-2026, which for this project is the whole chain.
`push_master.py` ran dry-run first, then the real sync: stamp `29-Dec-2026 20:24` -> `29-Dec-2026 23:31`,
and the same sentence written once into `version.txt` and `public/version.txt` (the script appends its own
`Timestamp refresh ... PKT` clause, so the note deliberately does not carry one). After the sync all four
builds were re-measured rather than trusted from the script receipt: `index.html`, `preview.html` and
`public/index.html` byte-identical at 29,946,081 B / md5 `cfd8652e43ea57fa8aff18c31e4df7ae`, the internal
build 30,116,053 B / md5 `735d85e65449365f5d7d7d0438ee1ea6` (+170k for its own VCH / AFP / WPV payloads,
which is what the dry-run proof line asserts), one stamp per file, CR count == LF count in each, 14 inline
blocks each clean under `--check`, and in each of the four: `ESUP` 862 rows summing 70,181 fixed + 47,943
outreach + 153 mobile = 118,277 with the designation `[fixed, outreach, mobile]` triples re-adding to the
same 118,277, and `ERCA` 819 rows / 120,152 visits / 1,111,628 children / 1,408 `u` / 23,476 `um` / 23
months. The retired ids `btnAGcsv`, `btnDGcsv`, `btnRFcsv` are absent from all four; `function ecBar(`,
the four bar ids, `function ecDL(`, `csvRaw(f,H,rows)` and `xlsxDownload(f,H,rows)` are present in all four.

Staging stays explicit: `index.html`, `preview.html`, `public/index.html`,
`Zero_Dose_Digitization_Dashboard.html`, `version.txt`, `public/version.txt`, `_refresh/state.json`,
`_refresh/sources.json`, `_refresh/SOURCES.md`, `_refresh/extract_rca.py`, the installer
`_refresh/patch_erc1229.py`, and the round evidence `_refresh/_gate_erc1229.py`,
`_refresh/_xcheck_erc1229.py`, `_refresh/_xcheck2_erc1229.py`, `_refresh/_shrink_1229.py`. No `_bak_*`
dump, no `*.bak_*` copy, no log (`_refresh/neap_auto.log`, `hyperd.log`) and no file from
`C:\Users\HD\Downloads` enters the commit.

## The 30-Dec detailed-analysis round: a Word report for every scope, and four export defects (2026-12-30)

The owner asked for four things on the Decision support / Detailed analysis tab and the EPI section: a Word report
like the hand-built Hangu one of 29-Dec-2026 but for every other district and division; the Gaps sheet in the
workbook formatted rather than ugly; the ES table to link into the Surveillance section's year-wise detail; and the
antigen-wise coverage download to stop losing its colours. Four patch modules went into the master only —
`patch_da4_1230.py`, `patch_da5_1230.py`, `patch_da6_1230.py`, `patch_da7_1230.py`, plus `patch_da8_1230.py` on the
same thread — and no stamp moved, so this whole round is still master-only.

**This section also covers the 29-Dec tab itself.** Commit `a7d4d5b` landed the Detailed analysis module with six
lines added to this file, all of which belong to the `zrec`-by-campaign round above, so the tab had no passage here
until now.

### What the module is

`<section id="p-pdax">` and a script block delimited by `<script id="pdax-app">` … `<!-- PDAXJS:END -->`. A scope is
a province read, one division, one district, or a ticked custom set; `daFacts(keys)` assembles the figures and
`daSheet(F)` renders the pane the owner sees. `daSheets(F)` returns the 21-sheet workbook, `daDeck(PptxGenJS,F)` the
slide deck, and `daWordBytes(F,title)` the report. Campaign-shaped measures hold to the six rounds NID Feb-26 → NID
Dec-26; monthly registers to Jun-Nov 2026 plus the Jan-Nov 2026 YTD; every figure states its own window, roll-up
level and source vintage in its own caption.

**There is no new payload const.** Nothing in this tab is a stored dataset — every number is derived at click time
from the consts the other tabs already read. That is the whole reason the Word route was built the way it was:
adding a second fact engine in Python (as the 29-Dec Hangu pack did) would put a second source of truth in the
build, and the two would drift the first time a payload refreshed.

### The Word report walks the markup, it does not re-derive the facts

`daWordRoot(F)` sets `d.innerHTML = daSheet(F)` on a detached `div` and walks the resulting nodes — section headers,
paragraphs, notes, tables — into WordprocessingML. The `.docx` therefore says exactly what the pane says, because it
is built from the same HTML the pane was built from. Seven parts are written by hand and packed by `dxZip`:
`[Content_Types].xml`, `_rels/.rels`, `docProps/core.xml`, `word/document.xml`, `word/_rels/document.xml.rels`,
`word/styles.xml`, `word/footer1.xml`.

The typographic language is the one the 29-Dec Hangu report was praised for: Calibri throughout, ink `1F3B57`,
grey `5A6672`, red `B01E1E`, green `1E6B34`, amber `8A6300`, band `F2F5F8`, rule `C9D4DE`; 13 pt numbered H1 with a
bottom rule and `outlineLvl 0` so the Word navigation pane lists the sections; 10.5 pt H2 at `outlineLvl 1`; white
on ink header rows with `tblHeader` so they repeat across pages; 8 pt italic grey notes; A4 portrait with a
10,092 dxa text column, percentage table widths and `tblLayout fixed`. The footer part carries the privacy line and
a real `PAGE` field, so the page number updates in Word rather than being baked in.

Two buttons: `#daWordBtn` (Word report) writes the current scope, `#daWordAll` (Word pack · all areas) writes the
province, all 7 divisions and all 37 districts plus an `index.csv`, in folders, into one archive.

### Three defects the browser pass found in the first working version

`patch_da6_1230.py` produced a valid, openable report immediately. Driving it showed up:

**A. The headings swallowed their own sub-lines.** `sect()` emits `<h3>TITLE<small>sub</small></h3>`, and the walker
read `txt(h3)` whole, so every section heading read *"1. Campaign performance, the last six roundscounts pooled
across…"*. The walker now takes only the h3's own text nodes; the `<small>` still gets its own italic line below.

**B. The file name named districts on a province roll-up.** `daFileName` used `scopeSlug()`, which for the province
prints three district names plus `plus34`. The level belongs in the name: province → `KP`, division → the division,
district or custom set → the existing slug. Live proof, all three at Kohat division scope (5 districts) and province
scope (37): `detailed_analysis_division_KOHAT_through_Nov2026_2026-12-30.docx` / `.xlsx` / `.pptx` and
`detailed_analysis_province_KP_through_Nov2026_2026-12-30.xlsx`.

**C. The archive was stored, not compressed, and the XML was redundant.** The province `document.xml` is 1,880,505
chars across 7,104 runs, and every run repeated `rFonts` plus an `sz` pair. Fixed twice over: `dxRPr` now emits only
what differs from the styles.xml `docDefaults` (Calibri 10 pt — no `rFonts` at all, no `sz`/`szCs` at 20 half-points,
and nothing at all when a run is plain body text), and `dxZip` deflates with `CompressionStream('deflate-raw')`
where the browser has it, falling back to stored method 0 when not.

| download | stored build | deflated build |
| --- | --- | --- |
| province `.docx` | 2,326,986 B | **47,815 B** |
| Hangu district `.docx` | 36,337 B | **15,164 B** |
| Kohat division `.docx` | — | **21,457 B** |
| all-areas pack (45 reports + `index.csv`) | ~20 MB projected | **732,117 B, 46 entries** |

The province body alone packs 1,880,505 → 45,165 bytes. Both archive shapes are legal ZIPs: the deflate path and the
store path (exercised by deleting `CompressionStream` before the build) each return `None` from
`zipfile.testzip()` and parse in `python-docx`.

`patch_da8_1230.py` then closed the naming thread: `daFileName` had exactly one caller, because the workbook and the
deck each rebuilt the same string inline over `scopeSlug()`. Both now call `daFileName(F,ext)`, so the three files
describing one view arrive under one name at every level.

### The pack's own index is checked, not assumed

`index.csv` carries 45 rows — 1 province, 7 division, 37 district — and the figures on it re-add: province UCs
1,417 equals the sum of the district rows, the division district-counts sum to 37, tiers are varied rather than flat
(D 20, A 17, C 6, B 2), and the rounds column reads 3-6 because not every district was in every campaign. Each total
is labelled with the level it was summed at.

### What the comparison with the owner's 29-Dec Hangu pack showed

The 29-Dec report was built by `hangu_pack.py` from a Python fact base; the new one is built in the page from the
rendered pane. Old: 929 paragraphs, 15 tables, 152 rows, 10 numbered sections plus a provenance block, no outline
levels. New: 665 paragraphs, 17 tables, 93 rows, 8 numbered H1 + 11 H2, navigable in the Word pane, and 12
scope-derived caveats where the old report had hand-written notes. Same analytical coverage, richer caveats, fewer
rows per table — because the per-table row counts are the DA page's own top-N limit. The full grids stay where they
belong: in the workbook.

### The other three asks

**Gaps sheet (ask 2).** The sheet printed one long sentence per row into a 46-char unwrapped column, which reads as
clipped junk. It wraps now.

**The workbook never wrote at all** — found while fixing the Gaps sheet. `daSheets()` ships its own *Read me* sheet
and `xlWrite(fn,sh,true)` calls `xlMeta()` which adds a second one; ExcelJS rejected the duplicate worksheet name,
the catch branch fired the CSV fallback, and the owner got 21 loose files including the unformatted Gaps sheet they
had just complained about. The call is now `xlWrite(fn,sh,false)`.

**ES link (ask 3).** `patch_da4_1230.py` added a year-wise sewage card to Surveillance quality — the only place the
`ESD` register can be read district by district — and a `#daESJump` button on the ES table in the report. The jump
initially switched tab and tagged the card but never landed on it: `setTab()` ends with its own animated scroll to
the top of the pane, which cancels a smooth `scrollIntoView`, and a smooth scroll does not run at all in a background
tab. `patch_da5_1230.py` lands instantly, measured against the live sticky nav, then re-lands once `setTab` settles.

**Antigen bands (ask 4) — and what they are not.** `xlSheet` gained opt-in `band` / `delta` / `wrap` switches and the
three coverage call sites turned them on, so every other download is byte-identical. The colours land as **static
per-cell fills computed from the same thresholds the screen uses**, not as Excel `conditionalFormatting` rules: the
file has 5 solid fills (`5B21B6` header, `EAFBF0` green, `FEF4E0` amber, `FDEDED` red, `F3EEFF` the >100% doses band)
and zero `<conditionalFormatting>` blocks. Proof from `EPI_Antigen_Coverage_by_Year_HANGU.xlsx` (sheet
`EPI Antigen Coverage by Year HA`, A1:K21): green on 50 cells reading 95.9 / 95.7 / 95.1, red on 7 cells reading 41.6
/ 36.9 / 25.9 / 17.1, amber on 6 cells at 85.4 / 84.3, lavender on 13 cells at 115 / 114.3. Consequence a reader
should know: edit a cell in Excel and it keeps the colour it was exported with — it does not re-band. Native rules
would be a different change and were not asked for.

### Nothing person-level, proven on the real download

The footer on every report reads *"<scope> · detailed analysis · dashboard snapshot <stamp> · aggregates only, no
child, household or monitor identifier"*. On the downloaded province and Hangu files: 588 runs of 8+ consecutive
digits, every one an 8-digit union-council code, and no match anywhere for cnic, phone, guardian, gps or passport.
Council grain is the finest grain any of these exports can reach.

### Gates on this build

`_refresh/gate_js.py`: 14 inline blocks, 0 failed, 27,818,203 chars. Master 29,979,823 B, md5
`3277a7f3efdf5cc66be73bcd26940a1c`, pure CRLF (34,867 newline pairs, 0 bare LF), stamp still **Updated 29-Dec-2026
23:31** — no stamp move in this round. `function dxZip(` appears once, `function dxCmp(` once, `daFileName` has three
callers and one definition, and `'detailed_analysis_'+F.meta.level` survives in exactly one place (inside
`daFileName` itself). Against `HEAD:index.html` the working diff is +535/−18 lines.

Offline proof of the byte-level parts is `_refresh/_da6_zip_test.js`, run with Electron-as-node: it extracts the
live word block out of `index.html` by its `/* ===== word report ===== */` … `/* ===== wiring ===== */` delimiters,
so it tests the shipped code rather than a copy, builds a body from the same primitives the walker emits (including a
synthetic 600-run block to exercise deflate), writes both archive shapes and prints the derived file names.
`_da6_check_pre-da7.js` is the pre-fix snapshot it no longer reads, kept only so the diff against the shipped block
is available.

The downloads were driven in the built-in browser over `file:///`, with `HTMLAnchorElement.prototype.click` hooked
so the names could be read without filling Downloads: division scope returned all three names and
`word report downloaded` with 8 sections rendered; province scope returned the `KP` workbook name.
Regression-checked on the same load: `daBook` → *workbook downloaded*, `daDeckBtn` → *deck downloaded*, division
scope renders its 8 sections.

One Chrome artefact worth recording so nobody chases it: files written by the page sat in
`C:\Users\HD\Downloads` as `<guid>.tmp` for a few minutes (safe-browsing scan) before renaming. All 15 cleared; the
bytes were validated from the `.tmp` names meanwhile and match the renamed files.

### Figures on the sheet, in the print, in the Word report (`patch_da9_1230.py`)

The owner read the first 30-Dec reports and asked for maps and charts in them. The sheet was all tables and KPI
pills: every number was present, no shape was, so a division reader had to build the comparison in their head.

Nine builders live in a registry keyed by section number — `DA_TOP={2:daFigMap}` over the `KPGEO` boundary
geometry, `DA_FIG={1:daFigRounds, 2:tier+hra, 3:daFigZero, 4:daFigEpi, 5:afp+es, 6:daFigTrig}` — and `sect()` emits
them through `daFigHead(n)` before the body and `daFigTail(n)` after it. `sect()` is the single place a section
heading is written, so no section builder needed editing and no new numbered badge was invented: `.da-sn` renders
as a filled pill, so a figure could not have been introduced as "section 9". Each figure is one inline `<svg>`
drawn from the same `F` the tables beside it read, which is what keeps the pane, the A4 print and the workbook
from ever disagreeing. Word cannot hold an inline svg in a hand-written document part, so `daWordFigs(root)`
rasterises each figure through `dxRaster` to a 1,120-px PNG and embeds it as a real image part; a figure that will
not rasterise keeps its caption plus the reason instead of disappearing.

Two data defects the figures forced into the open, closed in the same round:

  * the `TRIG` arrays are `[band-1 flags, band-2 flags, distinct UCs, UCs with feedback]` — proved by `pendTrig`
    and by the payload's own `cols` names — but the sheet, the workbook and the deck labelled them
    Open / Answered / Raised / Closed. "Raised" is the distinct-UC tally and "Closed" is a feedback count; neither
    is a state of a trigger. All three now name each table's own two bands and say "UCs flagged" / "Feedback filed".
  * only MPQA and ICM carry a portal feedback field (`TRIGFB`). Every other table printed 0 there, which reads as
    "nobody filed feedback"; it reads "no feedback field" now.

`daCampaign` had no province comparator for the round chart to sit beside. It is the same `daBandSet` arithmetic
summed over every district in the build — never an average of the district scores — and is used only as a
comparator column.

Seven of the nine builders shipped broken (`patch_da9b_1230.py`): the gate reported `FAIL block 10 (136195 chars)
SyntaxError: Unexpected token ')'`. Two closers were `…});` and seven had dropped the brace, so `daFig({` stayed
open. Each of the seven caption tails is a string appearing exactly once in both `da_figs.js` and the master, so the
anchor is the tail text itself, not a line number — and because it contains no newline, one byte-level replace
lands on the LF source and the CRLF master with no normalisation. Re-running `patch_da9_1230.py` was not an option
(it asserts `var DX_FSS=2` is absent, so it refuses its own output) and un-applying its 20 anchors would have put
four modules that share the `renderSurv` anchor at risk.

### An AFP block that had been empty in every report (`patch_da10` / `patch_da11_1230.py`)

Section 5's new AFP chart did not appear on the province sheet. `daSurv` builds the per-year rows with
`afpdSum(SC.keys, y)` inside a per-year `try/catch`, and `afpdSum` indexes `AFPD.dy` by the master's own spelling
("WAZIR-S Lower", "WAZIR-S Upper", no "BAR SWAT" at all) while the detailed-analysis scope keys are upper case.
Three of 37 districts threw, which killed every year, which left `F.surv.afp.years = []` — so the pane table, the
workbook "AFP master" sheet, the deck surveillance slide and the figure all rendered nothing. Proven live, not
inferred: `afpdSum(["WAZIR-S LOWER"],2026)` throws `Cannot read properties of undefined (reading '4')` while
`AFPD.dy["WAZIR-S Lower"]` holds all five year rows. Fixed at the facts layer so all four consumers recover from
one change: match on the upper-case form, keep `BAR SWAT` out of the sum because the master genuinely has no row
for it, and carry `nd` / `nScope` / `absent` so the total says 36 of 37.

`patch_da11_1230.py` closed the mirror case the first patch missed. Selecting Bar Swat alone left the key set empty,
and `afpdSum([],y)` does not throw — it returns a row of zeros — so the sheet printed five year rows of "0 AFP
cases / 0 zero-dose cases" for a district the master has no record of, which is exactly what an absent register
must never look like. Now the year rows are not built at all when no district in scope is carried, so
`daFigAfp`'s `Y.length<2` guard drops the figure and the workbook sheet and deck slide fall back to their no-row
branches on their own; the gaps register states the absent-register case in its own sentence instead of "summed
across 0 of the 1 district"; and the caption agrees in number.

### The same defect in the trigger register — and it stated something false (`patch_da12` / `patch_da12b_1230.py`)

Worse than the AFP one, because the AFP failure only emptied a block while this one asserted a clean report.
`daTrig` built the scope column with `x.d[d]` using the upper-case detailed-analysis key, but `TRIG` keys districts
on the portal spelling. "WAZIR-N" survives by luck; the two Subaya districts never match, so their rows dropped out
of all six tables and nothing downstream noticed. Measured from the `TRIG` const in this build (Dikhan division =
DIKHAN + WAZIR-S Lower + WAZIR-S Upper):

| table | scope column printed | register carries |
| --- | --- | --- |
| mpqa | 3 flags on 3 UCs | 11 flags on 11 UCs |
| icm | 35 flags on 32 UCs | 106 flags on 86 UCs |
| admin | 0 | 33 flags on 33 UCs |
| mcov | 0 | 1 flag on 1 UC |
| stillna | 0 | 2 flags on 2 UCs |

So the Dikhan division report understated five of its six registers, and selecting Waziristan (Lower) or (Upper)
alone put *"No trigger of any type fires inside this scope on this snapshot"* on a sheet a reader hands a DC —
against 11 MPQA + 43 ICM flags in the lower district and 28 ICM + 23 admin + 2 still-NA in the upper one.
`patch_da12_1230.py` matched the keys at the facts layer, carried which districts in scope appear in no table at
all (Chitral Lower left the portal page on the 29-Dec re-read), and stopped the no-flags line claiming a clean
round: the portal lists only councils that met a rule, so a district absent from all six tables is either genuinely
clear or was never queued and the payload cannot tell them apart.

Two defects survived that patch, both found by driving the pane afterwards, and
`patch_da12b_1230.py` closed them. The gaps sentence pluralised backwards — the province read printed "summed over
the 36 district in scope that appears on the page" — and the six scope columns still printed 0 for a scope no
district of which appears on the read: Chitral Lower alone produced six rows of "0 / 0 / 0" above a paragraph
saying it appears in none of the six tables. The columns are dashed for one condition only, `nOn===0`; a district
missing from one table while present in another was queued and simply had nothing to report, so Dikhan's
still-refusing row keeps a genuine 0. Applied to all three re-emission sites — the pane table, the workbook
"Triggers" sheet and the deck slide — and the Word report scrapes the rendered pane, so it recovers with the first.

### Measured on the rebuilt pack

Driven in the built-in browser over `file:///…index.html#pdax`, cell level, in all three re-emission sites and the
Word layer:

  * province: 36 of 37 districts with `off=CHITRALLOWER`, and the plural branch — *"carries a flagged council for
    36 of the 37 districts in scope"*, *"summed over the 36 districts in scope that appear on the page"*.
  * Malakand division: 9 of 10.
  * Chitral Lower alone (`nOn=0`): 20 of 24 scope cells dashed, the other 4 reading "no feedback field", workbook
    cells empty rather than 0, deck slide reading "not on this read", the gaps paragraph in its own branch, and the
    trigger figure absent — the report embeds 8 PNGs where a scope with a carried district embeds 9.
  * Dikhan division: the still-refusal row keeps 0/0/0, proving the dash is scoped to `nOn===0` and has not
    swallowed real zeros.
  * custom CHITRALLOWER + SWAT: the singular branch, previously untested — "summed over the 1 district in scope
    that appears on the page".
  * figures: nine scope-aware inline SVGs render in the live pane, are carried by `daSheet(F)`, and rasterise to
    1,120-px PNGs with 8.6–41.3 % ink and no black frames. In the pack every `r:embed` resolves and `png` is
    declared in `[Content_Types].xml`.

The 45-document pack rebuilt after the repair is 19,470,638 B (45 `.docx` + `index.csv`), replacing the 15:33
build at 19,346,016 B. Chrome had still not renamed it out of `<guid>.tmp` when the archive was tested, so the
bytes were validated from the `.tmp` name as before.

### Gates on the figures + scope build

`index.html` 30,023,032 B, md5 `b2462d3133ef35cb0fc4e6a784fc9fe1`, pure CRLF (35,563 newline pairs, 0 bare LF),
`_refresh/gate_js.py` 14 inline blocks 0 failed, `TRIG asof 2026-12-29 uc 472 tables 6 totals match`, **GATE PASS**.
The photo guard counts `data:image/jpeg;base64,` at 10, not the loose `base64,`: the marker would read 11 on this
build because `dxRaster`, installed by `patch_da9_1230.py`, carries an `indexOf('base64,')` in its own source.

### Not synced, not published

This section was written while the round sat master-only: the owner had not yet typed the publish words. It shipped on 30-Dec-2026 in the push that carried the NID Dec-26 PCM UC-grain read (*The 30-Dec PCM round* below), which is the round those words arrived for. So the detailed-analysis work and the PCM ingest went out together on one master file, and that was said to the owner before the push rather than after it.

No Word or LibreOffice render was inspected: validity was proven by unzipping and parsing the parts, and by
`python-docx` reading the tables, rows, headings and the footer field back out. **Whether the report looks right on
the page is still the owner's eye.**


## The 30-Dec PCM round: the same December read at UC grain, and an LQAS re-download that moved nothing (2026-12-30)

The owner's ask was open-ended - *"check PCM and LQAS files downloaded in C:/downloads for NID
DEC-2026 kindly incorporate it and publish changes"*. Two files arrived on 30-Dec-2026:
`PCM.xlsx` (12 430 B, mtime 10:32) and `lqas_2026-12-30_10-26-22.xls` (167 290 B, mtime 10:29).
They went in differently, and the difference is the whole round.

### LQAS: identical bytes, so nothing to incorporate

`certutil -hashfile` puts both 30-Dec LQAS reads and the 26-Dec one already installed on the same
digest - `f2eef8cd097edad93684e6fd618bc296` at 167 290 B - and the round's district partner on disk
is still `lqas_2026-12-26_10-38-25.xls`. `extract_lqas.py` was therefore not re-run: the payload
cannot be refreshed from a file the page already holds, and re-running it would only add a second
read date over the same 104 lots. **The published LQAS figures stand unchanged** (89 pass /
13 intermediate / 2 fail, 160 missed children, 85.6 % pass), and that was said plainly rather than
letting a PCM-only diff imply the whole post-campaign block had moved.

### PCM: a grain upgrade, checked as one

`PCM.xlsx` is not fresher data. It is the same post-campaign monitoring read the 26-Dec
`PCM_Cluster_Analytics (1).xls` carried, exported at the level underneath: 38 UC rows instead of
4 district rows plus the workbook's own Total. Because "nothing moved numerically" is a claim the
build has to prove rather than a hope, `patch_pcm_uc1230.py` reads the page's own payload out of
`index.html` (`json.JSONDecoder().raw_decode`, never a regex) and aborts unless:

- all 38 rows carry `NID DEC 26` in `Camp Name` and `KP` in `Province`;
- every row satisfies both identities - `fm + ms == chk` and `nt + tv + na + rf == ms`;
- each district's UC rows re-add to the row the page already prints on all seven measures
  (WAZIR-N 638/539/99/51/35/11/2, DIKHAN 973/963/10/0/3/6/1, TANK 169/166/3/0/2/0/1,
  WAZIR-S Upper 197/184/13/3/2/6/2), and the whole file re-adds to `PCM.tr`'s Dec-26
  after-campaign row - **1 977 checked / 1 852 finger-marked / 125 missed, 93.7 % FM**;
- all 38 UC names resolve to a `const ZD` code with no duplicate and no miss, the division agrees
  with the register on every row, and the export's tehsil matches the register's.

Only then does it rewrite `PCM.ds[14]` - dropping `grain:'district'`, reading
`2026-12-30 · 38 UCs in 4 districts` - and swap the 4 tail rows for 38 UC rows
(`PCM.r` 6,707 → 6,741, `PCM.ds` still 15 entries). `tc`, `tr`, `lq`, `cv` and `ad` stay byte-for-byte.

### What the finer grain actually unlocks on the page

The grain flag is load-bearing, not cosmetic, and each surface was read before writing:

- `monCollect()` sets `blocked = district && !!(fTeh.value || fUC.value || UCSEL)`, so a district-grain
  December dataset **empty the whole card** under any Tehsil or UC pick. At UC grain the filters work.
- the picker suffix, the deck label and the CSV header all branch on
  `d.grain === 'district'` - three places that described a 4-row file and now describe a 38-row one.
- the WPV1 case profile joins PCM on `String(a[4]) !== String(code)`, and `a[4]` was `''` in every
  district row, so December could never reach a UC's profile.
- **the tehsil spelling is a silent filter.** `fTeh`/`ucOK()` test against the register, so the rows
  carry the register's own label. 5 of 38 rows needed it (LADHA/SARAROGHA/SARWEKAI →
  Ladha/Sararogha/Sarwekai) - all case-only, proved by normalising both sides - because the register
  keeps `WAZIR-S Upper` in mixed case while the portal export shouts.

### The defect this exposed before publishing: an unmeasured column drawn as 0

The Dec-26 export files seven of the 22 measure columns. The other 15 are stored `null`, which is how
`F()` and `PC()` are built to render them - a dash. But the WPV1 case-profile join read them as
`cl:a[5]||0`, so the first rows in the payload that are UC-grain **and** blank were December's: the
profile table, its Excel sheet and its fact rows would have published `Clusters 0 / HH 0 / ZD found 0`.

That is the owner's standing rule - an absent register reads as a dash or as no rows, never as a zero -
so the fix shipped with the data rather than after it. `patch_pcm_profile.py` replaces the 15 `||0`
coercions with a `pmNum` helper and recomputes the ratios only where the numerator exists:
`fmp`/`msp` still come from `chk`/`fm`/`ms` the export does file, `rcp` returns null with no
numerator. Proven before it was called a fix: of the 14 UC-grain datasets already in `PCM.r`, exactly
0 rows carry a null in any of the 15 joined cells; all 38 nulls per column are `di=14`. So this is a
latent defect the new rows would have been the first to reach, not a published figure being rewritten.
### The one way this block disappears by itself

The December read lives **only** in `index.html`, not in the PCM extractor's output. Measured on
this build: `_refresh/out/pcm.json` carries 14 datasets / 6 703 rows; the page carries 15 / 6 741,
and `ds[14]` - the 38 UC rows - is the only entry the extractor file does not have. That is expected,
because the source file names decide it: `PCM.xlsx` matches neither `PCM - *.xlsx` nor `PCM *.xlsx`
(both require something after `PCM`), and `PCM_Cluster_Analytics (1).xls` matches none of them, so
`refresh.py run --only pcm` never sees either December export.

The hazard is `patch_ms_pcm_pack.py`. It loads `out/pcm.json` and, at index time, does
`if old_pcm != pay: swap_const(t, 'PCM', pay)` - a wholesale write, not a merge. So the next time
anyone runs it for a future PCM round, `const PCM` silently returns to 14 datasets, the December
card loses all 38 rows, and nothing in that script complains, because the December block is not
part of its world. `patch_pcm_uc1230.py` is not the reinstaller either: it asserts the
district-grain entry it replaced (`grain:'district'`, `u == 4`, four tail rows), so it is a
one-shot and now refuses to run.

Recorded here rather than fixed here: the round the owner asked for is the ingest, not a refactor of
the pack patcher. The options, in the order that keeps the assertions honest, are to teach
`extract_pcm.py` the December layout so `out/pcm.json` carries the block, or to re-apply a
December-install step after every `patch_ms_pcm_pack.py` run.


### Verified on the patched master

Browser probes on the reloaded `file:///…/index.html`, one re-rendering action per call:

- Monitoring tab (`c3Sub('b')` first - `fPCM` lives in the hidden `#c3B` pane, and driving it while it
  is display:none is why an earlier round saw `PMS:-1` with 0 options): the picker lists
  `NID Dec 2026 · PCM · after campaign · UC detail` at 38 UCs with **no** duplicate district-grain
  December entry; a Tehsil and then a UC pick return rows instead of the "District-grain monitoring is
  excluded" notice; the ranking table carries the UC code, the register's tehsil spelling and the UC
  criteria; the Total row is labelled at its own roll-up level; the CSV header comes from the UC branch
  with the unmeasured columns **blank, not 0**; the deck reports `UC grain` and `district:false`.
- Campaign-level figures unchanged, as they must be: `S` = 1 977 / 1 852 / 125 / 54 / 42 / 23 / 6,
  FM 93.7 %, trend points `Dec 26 → 93.7` (fm1) and `Dec 26 → 91` (rec_tr).
- WPV1 case profile, WAZIR-S Upper / Sararogha / Bangi Wala (code 36603008): the post-campaign table
  prints dashes for Clusters, Households, Recall % and Zero-dose found with `48` checked, `83.3 %` FM
  and `16.7 %` missed at that UC. `csvDownload` and `xlWrite` were stubbed to capture the payloads
  without writing files - the Monitoring rows are `""`/`null`, never `0` - and the deck builder ran to
  12 slides with an empty console.
- Gate: `index.html 30,028,362 bytes md5 7c40bb58ac LF 35,565 CRLF 35,565 / blocks 14 failures 0 /
  TRIG asof 2026-12-29 uc 472 tables 6 totals match / GATE PASS`.

### Carried by the same push

The detailed-analysis round (*The 30-Dec detailed-analysis round* above) was already sitting in this
same `index.html` when the PCM ingest was written, so one master file means one push: the owner's
"publish changes" clears both. That was stated to the owner before the push, not discovered in the
diff afterwards, and the detailed-analysis section's *Not synced, not published* note was rewritten to
record where it actually landed.

### Still open after this round

- December PCM is UC-grain but only for 38 UCs in 4 of 37 districts, and it files seven measure
  columns. The cluster / household / spot-check / recall measures stay dashes, so `PKX.pcm`,
  `PKX.lqas` and the Campaign indicators plate still show November as the December-comparable round.
- UC-grain NID Dec-2026 coverage is still not compiled, so the round cannot enter `NOVUC`-style UC
  views and the DQA card stays limited to the sampled UCs.
- Two pre-existing wording slips found while verifying and deliberately left alone: `pcmNote` prints
  "1 districts" / "1 UCs" for a single-value scope, and the profile deck's bullet calls `O.pm[0]`
  "Latest" although `pm` is pushed in `PCM.r` order. Both are labels, not figures; they move on request.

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
