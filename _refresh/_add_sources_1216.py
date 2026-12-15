# -*- coding: utf-8 -*-
"""Register the 15-Dec-2026 form-200 validation route and the monitoring corroboration.

Two edits, both guarded: `manual.val` is retargeted from the old D:\\AMAZON DATA combined-CSV route onto
the three 15-Dec zip exports actually used this round (the CSV history stays documented), and `auto.noc`
gains the 23:04-23:06 line-list corroboration of the 21:15-21:16 monitoring read, including the one table
that could not be reproduced at any grain.

Style is preserved: the file is re-dumped with the indent / ensure_ascii settings the existing file
round-trips under, and the script refuses to write unless that round-trip is byte-identical before the
edit and no root path outside those the file already uses is introduced.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "sources.json")

raw = io.open(P, encoding="utf-8", newline="").read()
D = json.loads(raw)
assert json.dumps(D, ensure_ascii=False, indent=1) == raw, "style drift before edit"
assert "\r" not in raw, "sources.json carries CR"
known_roots = {r for g in ("auto", "manual") for e in D[g].values()
               if isinstance(e, dict) for r in (e.get("roots") or [])}
assert list(D["manual"]) == sorted(D["manual"]), "manual keys already unsorted"

VAL = dict(D["manual"]["val"])
assert VAL["const"] == ["VAL", "VCH", "VUC", "VCAMP"]
VAL["label"] = ("Zero-dose validation register (SMC Tracker form 200): one row per campaign x UC, "
                "plus the flagged child rows")
VAL["portal"] = ("SMC Tracker form 200 > combined export (owner's signed-in portal). The 15-Dec-2026 read "
                 "is three zip exports sitting in C:\\Users\\HD\\Downloads: report_2026-12-15_23-08-55.zip "
                 "(the Nov round's own forms), report_2026-12-15_23-09-10.zip (post-round, filed under "
                 "NID December 2026) and report_2026-12-15_23-09-18.zip (the Dec-26 extended-age track). "
                 "The dashboard never logs in and no portal request is made with the owner's cookies.")
VAL["roots"] = ["D:\\AMAZON DATA", "C:\\Users\\HD\\Downloads"]
VAL["patterns"] = ["*ZERO DOSE*VALIDATION*.xlsx",
                   "Zero_Dose_Coverage_Validation-200_combined_*.csv",
                   "report_2026-12-15_23-08-55.zip",
                   "report_2026-12-15_23-09-10.zip",
                   "report_2026-12-15_23-09-18.zip"]
VAL["howto"] = (
    "python _refresh/_val_dec15.py reads the three zips in place from the download stream (no extraction, "
    "no copy) plus the six prior combined CSVs, keys every row on PerviousActivityName - the round actually "
    "validated, not the round whose teams filed - and writes _refresh/_val_dec15.json with the per-round "
    "blocks, the record-date spans, the held-out counts and the in-round cut. Then python "
    "_refresh/_patch_val_1215i.py: dry run by default, --show prints every prose line it would mutate, "
    "--apply writes. It replaces the SNID Nov-26 block rather than merging it (the 15-Dec read is a superset "
    "of the published one, proved by record-id set inclusion, so a merge would double count) and applies only "
    "the fresh delta to SNID Sep-26 and KP Special Aug-Sep-3, whose published blocks were already harvested "
    "from the 01/12/17-Oct, 18-Nov and 07-Dec exports. Every payload edit round-trips byte-identically before "
    "the patch touches it and the serializer is the spaced json.dumps(...).replace('</','<\\\\/') style the "
    "block was written under. The older route stays valid for a child-level harvest: save the combined export "
    "as C:\\Users\\HD\\Downloads\\ZD_Dashboard\\_portal\\val_<campaign>.csv (move the previous copy into "
    "_portal\\_prev) - each val_*.csv REPLACES every master row of the campaigns it contains, so keep one file "
    "per campaign - then rebuild and harvest (see SOURCES.md). VCH is the only payload that differs per "
    "variant: the internal build carries nm/fn plus real cd/mo, the public build drops nm and fn and blanks cd "
    "and mo. Derive the public one from the internal one - never copy either way blindly. Do NOT mirror these "
    "CSVs into the repo's own _portal folder: it is published on GitHub Pages and they carry child names, "
    "father names, EPI card numbers, monitor names and surveyor emails.")
VAL["note"] = (
    "15-Dec-2026 register after the third form-200 read: 1,945 UC rows, 22,798 children on 3,224 forms in 801 "
    "UCs across 37 districts, 22,185 confirmed vaccinated (97.3%), 2,629 outside the under-5 frame, 153 over "
    "reporting days, entries 20-Jan-2026 to 15-Dec-2026. SNID Nov-26 is restated from the post-round return: "
    "1,814 children on 249 forms in 187 UCs and 16 districts, 1,801 confirmed (99.3%), 20-Nov to 15-Dec. The "
    "47 late SNID Sep-26 entries take that round to 3,350 on 530 forms (11-Sep to 13-Dec) and 9 more land on "
    "KP Special Aug-Sep-3. Two sets are deliberately held out, not silently dropped: the 446 in-round Nov-26 "
    "self-validations (filed 15-Oct to 10-Dec by that round's own teams, 399 confirmed - a round validating "
    "itself is not an independent check) and the 49 rows naming the still-live NID Dec-26 / Ext. Age Dec-26 as "
    "the validated round, which wait for that round to close. The 247-row extended-age track is post-round "
    "work by the Dec-26 teams and is counted. Nothing is person-level: no name, card number, address, CNIC or "
    "contact column is read, epi_card_number reduces to a present/absent flag, and because this read carries no "
    "name columns the Possible duplicate screen on the new rows is record-ID repetition only - narrower than the "
    "name-level screen the 07-Dec read used, so the published rule text says so and the register's duplicate "
    "total fell 376 -> 372 when the Nov block was restated rather than growing. VCH holds 4,828 flagged rows "
    "(AG 2,629, NR 1,778, NE 594, DU 372, NV 430, NX 183) and is issue-only: names and card/contact values are "
    "asserted absent before writing, in both builds.")
D["manual"]["val"] = VAL

NOC = dict(D["auto"]["noc"])
NOC["note"] = (
    "Every icm_*.csv under Downloads is loaded; module comes from the filename (_supervisor/_fixed/_transit, "
    "plain = team visits), campaign from the Campaign name column. District names must match the dashboard "
    "spellings (ABOTABAD, BAR SWAT, ...). NEOC is login-gated - drop the CSV exports into Downloads and re-run. "
    "The 15-Dec-2026 NOCD read (21:15-21:16 PKT, off the owner's signed-in tab) was cross-checked at 23:04-23:07 "
    "against four form line-list zips: fixed sites 4,412 live rows vs the published 4,410 and transit 2,466 vs "
    "2,461 both reconcile district-for-district (35/37 and 33/35; the misses are +1 WAZIR-S Upper, +1 "
    "KOHISTANLOWER, +4 DIKHAN, +1 BAR SWAT, i.e. rows filed after the report table was read), and supervisor "
    "5,697 rows vs the published 5,685 is +12. Team monitoring does not reproduce at any grain - 85,814 live "
    "rows, and no distinct key (uc|team, uc|team|day, district|team, tehsil|uc|team, uc|day) matches a single "
    "published district figure - so the 3,286 stands as the portal report table's own count, the basis of which "
    "(daily or cumulative) the page never states. No published figure was moved on the strength of a line-list "
    "count: the report tables are the register and the line lists corroborate them.")
D["auto"]["noc"] = NOC

for k in ("val",):
    for r in D["manual"][k]["roots"]:
        assert r in known_roots, "%s root %r is not a path style the file already uses" % (k, r)

out = json.dumps(D, ensure_ascii=False, indent=1)
assert list(D["manual"]) == sorted(D["manual"])
assert list(D["auto"]) == sorted(D["auto"])
io.open(P, "w", encoding="utf-8", newline="").write(out)
chk = io.open(P, encoding="utf-8", newline="").read()
assert chk == out and json.loads(chk) == D
print("sources.json %d -> %d bytes, manual keys %d, auto keys %d"
      % (len(raw.encode("utf-8")), len(chk.encode("utf-8")), len(D["manual"]), len(D["auto"])))
print("val roots", D["manual"]["val"]["roots"])
print("val patterns", len(D["manual"]["val"]["patterns"]))
print("val note chars", len(D["manual"]["val"]["note"]), "| noc note chars", len(D["auto"]["noc"]["note"]))
for pair in (("1,945", "22,798"), ("1,814", "3,350"), ("4,828", "376 -> 372")):
    assert all(x in D["manual"]["val"]["note"] for x in pair)
for x in ("4,412", "2,466", "5,697", "85,814", "3,286"):
    assert x in D["auto"]["noc"]["note"], x
print("anchors ok")
