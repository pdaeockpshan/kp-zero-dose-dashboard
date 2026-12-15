# -*- coding: utf-8 -*-
"""Register the 15-Dec-2026 round's sources in _refresh/sources.json.

Adds the four consts that had no entry at all (CTRAN, REFC, ICMDD, ZDLIVE) and retargets the two
manual entries whose notes still narrated SNID Nov-26 (CQ, TRIG). Style is preserved: the file is
re-dumped with the same indent / ensure_ascii settings the existing file round-trips under, and the
script refuses to write if that round-trip would change anything else.
"""
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P = "C:/Users/HD/Documents/kp-zero-dose-dashboard/_refresh/sources.json"
DL = "Download"

raw = io.open(P, encoding="utf-8", newline="").read()
D = json.loads(raw)
M = D["manual"]
assert json.dumps(D, ensure_ascii=False, indent=1) == raw, "style drift before edit"
for k in ("ctran", "refc", "icmdd", "zdlive"):
    assert k not in M, "%s already registered" % k
known_roots = {r for g in ("auto", "manual") for e in D[g].values()
               if isinstance(e, dict) for r in (e.get("roots") or [])}

M["ctran"] = {
    "const": ["CTRAN"],
    "extractor": "extract_ctran.py",
    "label": "Special approved transit teams: approved-teams register + district-filed spot coverage",
    "portal": ("Owner's shared Google Sheet '10 days SIA Transit' - tabs 'approved teams' and "
               "'District wise details', read through the anonymous export?format=xlsx route: no cookies, "
               "no owner session, the Sheet is never written"),
    "roots": ["C:\\Users\\HD\\Documents\\kp-zero-dose-dashboard\\_refresh"],
    "patterns": ["_xfer_transit*.xlsx"],
    "howto": ("Export the sheet to _refresh/_xfer_transit_<date>.xlsx, then python _refresh/extract_ctran.py "
              "--xlsx <that file> --out _refresh/out/ctran.json (--self-test runs the offline parser and privacy "
              "checks with no file and no request). Install with a payload-replacement patch - "
              "patch_ctran_1215.py for the first inject, patch_ctran_2030.py for a later swap: each re-derives "
              "the day tally with the page's own rule (a 0 cell is filed, a null is not) and aborts on any "
              "drift, so a stale assertion fails loudly instead of publishing. refresh.py run skips this source "
              "because the route needs the owner's sheet open and fetches over the network."),
    "note": ("15-Dec-2026 20:30 read: 19 register lines carrying 618 approved teams (1,236 members), 534 spot "
             "rows of which 430 filed at least one day, 620 teams carried on the spot rows, 84,797 children "
             "filed. Day-1 430 spots / "
             "34,641 children, Day-2 426 / 26,276, Day-3 403 / 23,334, Day-4 30 / 546 (DIKHAN, DIRLOWER, "
             "HARIPUR, LAKKIMRWT). Coverage on Day-N columns are positional: the array at index 6 is day-indexed "
             "(index 0 = Day-1) with interior nulls kept and trailing nulls trimmed, and every consumer derives "
             "its own day ceiling, so a new filing day needs no UI change. A 0 is a filed zero (8 such cells) "
             "and a blank is unfiled - the two are never summed together. Three source defects are handled "
             "deliberately rather than quietly: 26 rows carry a number in the District column (a stray paste; "
             "the district is resolved from the UC code against out/ucreg.json and an unlisted code aborts "
             "instead of guessing), district spellings drift (charsadda, Lakki Marwat, Nowshera on a Miranshah "
             "spot) and are mapped onto the dashboard's own district keys, and on 3 rows the sheet's own Total "
             "Coverage During the SIA cell is blank while its day columns carry 934 children between them - on "
             "no row does that cell disagree with the day columns, so the day columns are the register and the "
             "blank totals are reported, not filled. 'Copy of District wise details' is the sheet's stale "
             "duplicate and is never read. Transit children stay out of the district coverage totals - the "
             "section is a separately approved channel, not extra coverage.")}

M["refc"] = {
    "const": ["REFC"],
    "extractor": "extract_refc.py",
    "label": "Refusal clusters and still-refusal PMCs, SNID May / Sep / Nov 2026 (core team workbook)",
    "portal": "Core team workbook 'Ref Clusters & PMCs May to Nov 2026.xlsx' (" + DL + "s)",
    "roots": ["C:\\Users\\HD\\Downloads"],
    "patterns": ["Ref Clusters & PMCs*.xlsx"],
    "howto": ("python _refresh/extract_refc.py reads both tabs and writes _refresh/out/refc.json (--self-test "
              "runs the offline checks, including the structural proof that no person name can reach the payload). "
              "Install with python _refresh/patch_refc_sbc.py - dry run by default, --apply once the payload "
              "validates: it adds const REFC, the fifth SBC view that follows the shared campaign / division / "
              "district / tehsil / UC / search filters, and its own scope-named CSV and Excel exports, anchoring "
              "every edit on a string that must occur exactly once so a partially-applied patch cannot slip "
              "through. refresh.py run can swap the payload once the block exists; the markup stays owned by the "
              "patch script."),
    "note": ("3 campaigns: 1,124 UC cluster rows folded from 12,672 team rows (May 323 / Sep 413 / Nov 388 UC "
             "rows) and 976 PMC rows (277 / 356 / 343). Person-level fields are excluded at the parser - the "
             "clusters tab lists an AIC name and a team name per row, those two column positions are never "
             "touched, and the self-test collects every string that reached the registers and fails unless each "
             "one is a campaign id or a district / tehsil / UC name from the UC administrative register, so a "
             "name cannot pass. Geography comes from out/ucreg.json by UC code; workbook text is used only to "
             "report drift, never published as a location. Blank is not zero: no SNID Nov 2026 covered cell is "
             "filed, so those groups emit null and read as a dash, while the PMCs tab files a literal 0 in all "
             "343 Nov-26 rows - the divergence between the two registers is stated, not reconciled. Sep-26 is "
             "internally inconsistent (144 team rows file more covered children than reported, 130 more covered "
             "clusters, some against a zero reported base); those figures are published exactly as filed and "
             "flagged in the view, never clamped to 100%. Rows are campaign x coded UC, so they cannot be read "
             "as unique children.")}

M["icmdd"] = {
    "const": ["ICMDD"],
    "extractor": "_icm_val_1215e.py (validator) + _patch_icm_1215e.py (splicer)",
    "label": "ICM household-cluster monitoring, one row per UC (IDIMS form 11)",
    "portal": ("EOC dashboard > Intra-campaign monitoring, UC-wise cluster table (dataview 5) on NID DEC 26, KP, "
               "dayofwork All - read off the owner's signed-in tab, read-only DOM; the portal is never fetched "
               "with the owner's cookies by an external tool"),
    "roots": [],
    "patterns": [],
    "howto": ("Capture the district-wise (dataview 3) and UC-wise (dataview 5) tables to "
              "_refresh/_icm_dist_<date>.json and _refresh/_icm_uc_<date>.json, validate with python "
              "_refresh/_icm_val_1215e.py - leaf columns come from the header colspans on the live page and the "
              "Total row is narrower than a body row, hence the per-table shift - then python "
              "_refresh/_patch_icm_1215e.py, which rebuilds CQ.icm / CQ.meta, ICMDD and NOCD in one pass so a "
              "district figure cannot disagree with the UC table it was summed from."),
    "note": ("15-Dec-2026 21:15 read: 1,401 UC rows across 37 districts, 12,420 clusters, 86,940 households, "
             "82,620 doors knocked, 4,066 not reached, 195,732 children recorded, 178,110 vaccinated, 17,629 "
             "still missed, 9,908 GR children with 9,116 vaccinated, 161,940 seen. Khyber/Bara UC AKAKHEL MAIRA "
             "filed an all-zero row in the previous read and is absent from this one, so the monitoring register "
             "holds 1,401 UCs while NDCOV keeps the 1,402 of the administrative register - the two are shown "
             "side by side, never blended. The same 21:15-21:16 window produced the monitoring reads carried in "
             "NOCD (teams monitored 3,286 in 36 districts with Bannu absent, fixed sites monitored 4,410 in 37, "
             "transit sites visited 2,461 in 35, supervisor 5,685 supervisors over 5,685 clusters); the pages' own "
             "Last Update header is a cached stamp, not a data-as-of.")}

M["zdlive"] = {
    "const": ["ZDLIVE"],
    "label": "Zero-dose tracker funnel for the closed SNID Nov-26 round (aggregates only)",
    "portal": ("ZD Tracker dashboard (https://zd.eoc.gov.pk/dashboard), KP province filter, SNID Nov 2026 view - "
               "read off the owner's signed-in tab, read-only DOM"),
    "roots": [],
    "patterns": [],
    "howto": ("Read the funnel cards off the tracker page (reported / linelist digitized / QR-scanned / "
              "vaccinated / refusals) and swap const ZDLIVE with a guarded patch - _refresh/_patch_zdlive_1215e.py "
              "is the 15-Dec one. The page consumes rep, ll and pers only, so cov, perscov, nuc, asof and src are "
              "provenance metadata and a patch must prove the three rendered fields before writing. The tracker's "
              "child-level linelist is PII: no line-list file is opened, exported or stored, and the figures are "
              "aggregates."),
    "note": ("SNID Nov-26: 26,478 reported (IDIMS Form-2B); 24,078 digitized = 22,651 Nov line-list rows + 1,427 "
             "persistent SNID Sept records; 2,400 reported children not yet digitized. Re-read 15-Dec-2026 21:52 "
             "PKT: reported, digitized and persistent are unchanged, so no rendered figure moves, while the NEIR "
             "vaccinated split moved from 11,150 (10,858 newly + 292 persistent) to 11,235 (10,940 + 295) with "
             "9,299 standing not vaccinated and 3,544 refusals. The published source note once decomposed the "
             "24,078 digitized total as 19,107 + 1,427; that pair is the QR-scanned subtotal (20,534), so the "
             "note now states both sums. nuc (376) is the district|tehsil|UC group count from the 08-Dec linelist "
             "export and is not re-derived from the dashboard. The NID DEC 26 tracker view is a different, "
             "in-round instrument (15-Dec: 16,612 Form-2B reported, 9,435 digitized incl. 494 persistent, 710 "
             "vaccinated, 781 refusals) and is never blended with CDLIVE's day-3 recorded zero dose of 43,176 - "
             "see SOURCES.md.")}

M["cq"] = dict(M["cq"])
M["cq"]["label"] = "Campaign quality / intra-campaign operational indicators (running round + history)"
M["cq"]["portal"] = ("EOC / NEOC portal, intra-campaign monitoring tables on NID DEC 26 (DEC-26-1) - read off the "
                     "owner's signed-in tab, read-only DOM")
M["cq"]["howto"] = ("Read the live tables off the owner's signed-in portal tab and splice with a guarded patch "
                    "(_patch_icm_1215e.py for the 15-Dec evening read), or export from NEOC into "
                    "_portal/camp_quality.json. The in-dashboard NEOC import block stores to localStorage, never "
                    "to the repo.")
M["cq"]["note"] = (
    "CQ carries the running round's operational read. NID Dec-26 (DEC-26-1, started 12-Dec, day 3 of filing) as "
    "of 15-Dec-2026 21:15-21:16 PKT: CQ.icm 37 districts, 12,420 clusters / 86,940 households / 195,732 children "
    "recorded / 178,110 vaccinated / 17,629 still missed, every district's sv supervisor array 10 long; teams "
    "monitored 3,286 in 36 districts (Bannu absent, and the portal does not state whether the basis is "
    "daily or cumulative); fixed sites monitored 4,410 in 37; transit sites visited 2,461 in 35; "
    "supervisor monitoring 5,685 supervisors over 5,685 clusters. CQ.adm (37 districts, 5,062,432 vaccinated, "
    "438,555 still missed) keeps the 15-Dec 08:00 IDIMS district-UC export grain because no fresher district-UC "
    "return has been filed - the 21:20 live coverage read is a different column set at a different grain and "
    "cannot feed it. Applied together with ICMDD and NOCD by _patch_icm_1215e.py. The earlier round stays for "
    "comparison: SNID Nov-26 day 1 (02-Nov coverage district 10:43 reconciled cell-for-cell with UC 10:43 - 996 "
    "UCs, target 4,808,167, vaccinated 1,372,776, still missed 156,119; ICM cluster 10:33, 2,996 clusters in 882 "
    "of 996 UCs; team 10:35; transit 10:37), built by build_nov26_refresh.py and applied by patch_nov26_refresh.py. "
    "The supervisor UC export does not reproduce the portal's supervisor percentages, so CQ.icm.sv and NOCD.sp "
    "keep the portal values and that export only feeds ICMQ.aic.")

M["trig"] = dict(M["trig"])
M["trig"]["portal"] = ("EOC dashboard > Control Room Trigger Feedback (https://www.eoc.gov.pk/trigger/feedback/), "
                       "signed-in browser - campaign NID DEC 2026, province KP, UC-wise view (dataview 3), all "
                       "seven compliance triggers selected")
M["trig"]["howto"] = (
    "Read the three tables off the Control Room Trigger Feedback page while signed in to the EOC portal "
    "(read-only DOM; the portal is never fetched with the owner's cookies by an external tool). Save the "
    "roll-up to _refresh/cache/trig_<date>_<hhmm>.json as {src,asof,note,tables:{mpqa,icm,admin}} with "
    "per-district [flagA,flagB,total,feedback] plus tot - hhmm is the minute the read was captured to disk, not "
    "the minute the patch ran, because the payload stamps a portal read. The ICM rows carry a sixth 'both' count "
    "because a UC can be flagged for a poorly covered area and a missed area (15-Dec: 46 met both, so 378 "
    "distinct UCs from 319 + 105), and its total is the distinct count. Run python _refresh/extract_trig.py "
    "(checks a+b==total, a+b-both==total for ICM, feedback<=total, both<=min(a,b), the Total row against the "
    "column sums, duplicate districts, and matches the MPQA table against the embedded MPQA payload) and inject "
    "with refresh.py inject --const TRIG --from _refresh/out/trig.json; _patch_trig_1215e.py is the equivalent "
    "one-shot. Administrative coverage uses the page's own <70% / >115% threshold (it was outside 75-115% on "
    "Sept-26). The portal's own total row prints area counts (15-Dec: 163 missed, 544 poorly covered), never UC "
    "counts - the UC tallies come only from the UC-wise rows. The portal's other three triggers (missed children "
    "covered, still NA, still refusal) carry no feedback and are not extracted, and the NEAP table on the same "
    "page is not read. Counts are UCs only - no child names, no feedback text, no credentials read or stored.")
M["trig"]["note"] = (
    "15-Dec-2026 20:48 read on NID DEC 26, rolled up to districts from 511 UC rows: MPQA 48 need improvement / 7 "
    "serious = 55 UCs in 17 districts, all 55 with feedback and 5 ready for revalidate; ICM 319 poorly covered + "
    "105 missed = 378 distinct UCs, 293 with feedback; administrative coverage 122 below 70% + 44 above 115% = 166 "
    "UCs with no feedback recorded. The page was opened on campaign_day 1 and that is the published cut; the day "
    "selector was driven through Days 2, 3 and 4 and each returned no UC rows, so no later-day table exists - "
    "stated as an empty query, never as zero triggers.")

D["manual"] = {k: M[k] for k in sorted(M)}
out = json.dumps(D, ensure_ascii=False, indent=1)
io.open(P, "w", encoding="utf-8", newline="").write(out)
chk = io.open(P, encoding="utf-8", newline="").read()
assert chk == out and json.loads(chk) == D
assert list(D["manual"].keys()) == sorted(D["manual"].keys()), "manual keys not alphabetical"
known = {r for g in ("auto", "manual") for e in D[g].values() if isinstance(e, dict)
         for r in (e.get("roots") or [])}
assert known == known_roots | {r for k in ("ctran", "refc") for r in M[k]["roots"]}, "a root changed"
for k in ("ctran", "refc", "icmdd", "zdlive"):
    for r in M[k]["roots"]:
        assert r in known_roots, "%s root %r is not a path style the file already uses" % (k, r)
consts = sorted({c for g in ("auto", "manual") for e in D[g].values()
                 for c in (e["const"] if isinstance(e["const"], list) else [e["const"]])})
for name in ("CTRAN", "REFC", "ICMDD", "ZDLIVE", "TRIG", "CQ"):
    assert name in consts, name
print("sources.json manual keys:", ", ".join(D["manual"].keys()))
print("payload consts now listed:", len(consts))
print("bytes", len(chk.encode("utf-8")), "(was", len(raw.encode("utf-8")), ")")
