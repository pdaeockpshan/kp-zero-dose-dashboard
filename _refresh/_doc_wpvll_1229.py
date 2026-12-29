# -*- coding: utf-8 -*-
"""Register the WPV1 UC-wise case line list as its own manual slot in _refresh/sources.json.

Two edits, both raw string swaps - the file holds hand-written prose in every slot and a
json.dump round-trip would restyle all of it:
  1. insert a "wpvll" slot between "val" and "zd" (manual slots are alphabetical);
  2. append one sentence to the "surv" note sending a reader to the new card and slot.

Every figure in the inserted text was read out of out/wpvll_payload.json or stated by the card
itself on 29-Dec-2026; none is typed from memory of the workbook.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, 'sources.json')

SLOT = {
    "const": ["WPVLL", "WLMETA"],
    "extractor": "extract_wpvll.py",
    "howto": (
        "python _refresh/extract_wpvll.py takes the newest WPV1 Cases linelist*.xlsx in "
        "C:\\Users\\HD\\Downloads (--src overrides, --repo/--out move the paths) and writes "
        "_refresh/out/wpvll_payload.json. It reads the sheet named 'WPV1 Cases linelist' and only the "
        "12 allowlisted columns, and aborts if the header set changes at all. The guards raise rather "
        "than guess: an unexpected case Type; a Year column disagreeing with the parsed date of onset; "
        "an age that is not numeric or outside the 0-300 month scale; a sex outside M/F; a dose cell "
        "that is unparsable or outside 0-30; a UC name that reduces to only its list serial; a "
        "duplicate Epid #; a row count that drifted from the sheet; and any payload key outside the "
        "asserted set. Epid # is read solely to prove one row per case and is asserted absent from "
        "every emitted record, so it reaches neither the page nor either download. Join rule: district "
        "text goes through DMAP (WAZIRS/WAZIRN/WAZIRSUPPER to the register's labels), the UC name "
        "loses a leading list serial, then normalised equality against the UC register rows for that "
        "district; failing that, exactly one candidate within edit distance 2 is accepted and carries "
        "al=1, while two candidates or none leaves the row uncoded and it is listed in WLMETA.unmatched "
        "instead of being guessed into a council. Division and tehsil come from the register by UC "
        "code; an uncoded row falls back to the register's district parent and keeps a blank tehsil. "
        "Install with python _refresh/patch_wpvll_1229.py: the two consts land after WMETA, the card "
        "markup after the WPV1-by-district card, renderWpvlLl() plus its helpers ahead of renderSurvW() "
        "and its call beside renderWpvMon(SC) inside that function, one XLTAB sheet name, the pointer "
        "sentence in the cases-by-district caption, and icons on the four controls of the card above it "
        "that had none. patch_wpvll_yrfix_1229.py carries the three fixes the same day's browser pass "
        "found. Both are re-runnable: each anchor is an exact-count assertion with an already-applied "
        "skip, insertions are proved free of a stray CR, and the write lands through a temp file + "
        "os.replace with the pure-CRLF shape re-proved and delta/md5/CRLF printed. refresh.py does not "
        "run this route - the workbook arrives by the owner's own download and no portal request is "
        "made. Carrying the card to the other three variants is push_master.py's job and needs the "
        "owner's typed publish words."
    ),
    "label": ("WPV1 confirmed case line list at union-council grain, 2018-2026 "
              "(EOC workbook, one row per case)"),
    "note": (
        "29-Dec-2026 installed from out/wpvll_payload.json, workbook obtained the same day (WLMETA.got "
        "2026-12-29; WLMETA.asof 2026-12-15 is the latest onset on the file, not a read stamp). 200 "
        "rows, every one Type WPV: 2018 8, 2019 93, 2020 22, 2022 20, 2023 4, 2024 22, 2025 20, 2026 11 "
        "- no 2021 row, matching the register. 195 rows carry a UC code over 100 distinct councils, 20 "
        "districts, 7 divisions. 14 rows joined through 10 near-spelling variants and each keeps al=1 so "
        "the card can name the register spelling beside the file's (BANNU GHORABAKAKHEL/GHURABAKAKHEL "
        "36103002, BANNU SHAMSIKHEL/SHAMSHIKHEL 36101032, DIKHAN BEHRAN/BEHRAAN 36008003, LAKKIMRWT "
        "BAKHMALAHMEDZAI/BAKHMALAHMADZAI 36203022, LAKKIMRWT MARMANDIAZEEM/MARMANDIAZIM 36203024, "
        "LAKKIMRWT TAKHTIKHEL/THAKHTIKHEL 36203021, MOHMAND SANDOKHAIL/SANDOKHEL 33507025, TANK "
        "MULLAZAI/MULAZAI 36302007, WAZIR-N GARYOM/GARYOUM 36406001, WAZIR-S Lower MANTHOI/MANTOI "
        "36702001). 5 rows over 4 council names stayed uncoded and are disclosed as councils with no "
        "register entry rather than merged into a neighbour - LAKKIMRWT BETTANI 2024-09-29, GHUNDI "
        "HUSSAINKHEL 2020-01-22 and 2020-01-26, KOTKA ARAB KHAN 2020-01-24, WAZIR-S Lower LADAH "
        "2019-08-20; those same 5 are the only rows with no tehsil. 41 names arrived with a spreadsheet "
        "list number glued in front and the number was stripped. Absent dose cells keep their own token "
        "so an absent figure is never read as a zero dose: 18/17/30 EPI/SIA/IPV cells are empty, 2/2/1 "
        "are written N/A (N:) and 0/0/2 are written the word (blank) (B:); 6 SIA cells read 7+, stored "
        "as 7 with a P: floor flag. 129 cases record zero EPI doses, 134 were under 24 months at onset, "
        "114 are male, ages run 2 to 197 months. The card's reconciliation of the monthly register is "
        "computed at runtime, not typed: against const WPVH (181 rows, matched on council + onset month) "
        "it printed 178 rows in both, 22 only in this line list - 8 of them in months before "
        "WMETA.hist_from 2019-01, which is expected, and 14 inside its range - and 3 register rows with "
        "no row here (2025-05 SHAMSHI KHEL in Bannu, 2024-09 GABBAR BAGH in Lakki Marwat, 2022-06 MIR "
        "ALI 7 in Wazir-N); the register stays the published source for confirmed-case counts, so those "
        "months keep their printed figures. Against const WPV the 2026 slice is 11 register rows with "
        "all 11 joining, one disagreement (DIRMA KHEL IPV 2 in the register against 1 here) and one "
        "floor caveat (TALI's register note reads 'SIA doses under verification' against 7 rounds on "
        "this file), so both are named as a source conflict rather than corrected. Same day: const AFPD "
        "was refreshed from the owner's AFP (4).ZIP + AFPLAB (4).ZIP masters - asof 24-Dec-2026 -> "
        "29-Dec-2026, last 2026 onset 2026-12-16 -> 2026-12-21, lab collection 2026-12-21 -> 2026-12-24, "
        "monthly AFP 2026 Oct 499 -> 506, Nov 567 -> 569, Dec 195 -> 245, lab cleared-to-date 14,302 -> "
        "14,456 - proved as a key-by-key diff of the const in HEAD against the const in the working "
        "tree. Verification gates: all 14 inline script blocks parse, the file stays pure CRLF, the "
        "default view shows 200 rows and 7 KPI tiles over a 15-column sortable table with two stacked "
        "charts and their colour keys, 8 cut pills and 9 year pills, and downloads proved end to end as "
        "WPV1_case_line_list_KP_2026.csv (1,925 B) plus .xlsx (8,293 B, sheet 'WPV1 case line list', 12 "
        "rows x 17 columns) with no Epid # in either; cut-scoped stems proved by stub (4 rows _cut-noc, "
        "14 rows _cut-fuzzy), division and district narrowing proved (BANNU 2026 -> 5 rows, ABOTABAD -> "
        "0 rows with the empty-state row and toast). The three fixed defects: the year pills did not "
        "filter rows because the predicate omitted PLLY.has(r.y); a single year printed as 2026-2026 in "
        "both the span label and the download stem; and the register sentence read '3 register rows has "
        "no row here'. _wpvll_probe_1229.py profiled the workbook and _wpvll_diff_1229.py holds the "
        "offline reconciliation plus the year table that confirms the two standing source conflicts "
        "(2019 register 93 against line list 82, 2026 11 against 10). The install is strictly additive: "
        "WPVH, WPV, WPVAN and KSOC consumers are untouched, so no figure this site published before "
        "29-Dec moved."
    ),
    "patterns": ["WPV1 Cases linelist*.xlsx"],
    "portal": ("EOC surveillance portal > WPV1 case line list, UC-wise view (owner's signed-in browser; "
               "the dashboard never logs in and no request is made with the owner's cookies)"),
    "roots": ["C:\\Users\\HD\\Downloads"],
}

SURV_ADD = (
    ' 29-Dec-2026: the case-level source behind these WPV1 figures now has its own manual slot, '
    '\\"wpvll\\" - const WPVLL/WLMETA built by extract_wpvll.py from the owner\'s \\"WPV1 Cases '
    'linelist since 2018 to 2026.xlsx\\", installed by patch_wpvll_1229.py as a separate card below '
    'the WPV1-by-district view at day grain. Nothing on this tab was re-cut: WPVH, WPV, WPVAN and '
    'KSOC still drive the same figures, and the new card\'s caption carries the row-for-row '
    'reconciliation with the monthly register (181 rows, 178 in both, 22 line-list-only, 3 '
    'register-only) plus the 2026 cross-check against const WPV, so a year conflict found here is '
    'stated, not hidden.'
)

SURV_ANCHOR = "The register-as-printed 2010\u20132018 table and its own download are unchanged.\","
SURV_SEEN = "the case-level source behind these WPV1 figures"
ZD_ANCHOR = '\n  "zd": {\n'


def die(m):
    print('ERR ' + m)
    sys.exit(1)


def main():
    raw = io.open(TARGET, encoding='utf-8', newline='').read()
    lf = raw.count('\n')
    crlf = raw.count('\r\n')
    cr = raw.count('\r')
    if not (lf == crlf == cr):
        die('newline shape not pure CRLF: lf %d crlf %d cr %d' % (lf, crlf, cr))
    before = os.path.getsize(TARGET)
    txt = raw.replace('\r\n', '\n')

    if txt.count('\n  "wpvll": {\n'):
        print('slot already present - skipping insert')
    else:
        if txt.count(ZD_ANCHOR) != 1:
            die('zd anchor count %d' % txt.count(ZD_ANCHOR))
        body = json.dumps(SLOT, indent=1, ensure_ascii=False, sort_keys=True)
        ln = body.split('\n')
        if ln[0] != '{' or ln[-1] != '}':
            die('unexpected dumps shape')
        body = '  "wpvll": {\n' + '\n'.join('  ' + x if x else x for x in ln[1:-1]) + '\n  }'
        txt = txt.replace(ZD_ANCHOR, '\n' + body + ',' + ZD_ANCHOR, 1)
        if txt.count('"WPVLL"') != 1 or txt.count('"extractor": "extract_wpvll.py"') != 1:
            die('inserted slot not found where expected')

    if txt.count(SURV_SEEN):
        print('surv note already extended - skipping')
    else:
        if txt.count(SURV_ANCHOR) != 1:
            die('surv anchor count %d' % txt.count(SURV_ANCHOR))
        txt = txt.replace(SURV_ANCHOR, SURV_ADD + '",' , 1)
        if txt.count(SURV_SEEN) != 1:
            die('surv sentence not written')

    # the xlsx row count is header + data rows; state it the way the sheet was read
    OLD = "sheet 'WPV1 case line list', 12 "
    NEW = "sheet 'WPV1 case line list', a 17-column header over the 11 "
    if txt.count(OLD + "rows x 17 columns") == 1:
        txt = txt.replace(OLD + "rows x 17 columns", NEW + "2026 case rows", 1)
        print('rephrased the xlsx row count')

    # the file must still parse, and the slot must be readable as written
    d = json.loads(txt)
    man = d['manual']
    if 'wpvll' not in man:
        die('wpvll not under manual after parse')
    if man['wpvll']['const'] != ['WPVLL', 'WLMETA']:
        die('slot consts wrong')
    if 'wpvll' not in man['surv']['note']:
        die('surv note did not carry the pointer')
    keys = list(man)
    if keys != sorted(keys):
        die('manual slots no longer alphabetical: %s' % keys)
    if '\r' in txt:
        die('a CR crept into the text')

    out = txt.replace('\n', '\r\n')
    lf2 = out.count('\n')
    crlf2 = out.count('\r\n')
    cr2 = out.count('\r')
    if not (lf2 == crlf2 == cr2):
        die('output newline shape broken: lf %d crlf %d cr %d' % (lf2, crlf2, cr2))

    tmp = TARGET + '.tmp_wpvll'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(out)
    back = io.open(tmp, 'rb').read()
    if back != out.encode('utf-8'):
        die('round-trip mismatch')
    json.loads(back.decode('utf-8'))
    bak = None
    for suf in ('', 'b', 'c', 'd'):
        p = TARGET + '.bak_wpvll_1229' + suf
        if not os.path.exists(p):
            bak = p
            break
    if bak is None:
        die('no free backup name')
    with io.open(bak, 'wb') as f:
        f.write(io.open(TARGET, 'rb').read())
    os.replace(tmp, TARGET)
    size = os.path.getsize(TARGET)
    print('sources.json %d -> %d bytes (%+d), CRLF pairs %d, backup %s'
          % (before, size, size - before, crlf2, os.path.basename(bak)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
