"""Register the 2-Jan-2027 round in _refresh/sources.json.

Raw string swaps only (CRLF preserved, no re-dump): two new auto entries
(njsc, njtl) inserted in the file's alphabetical order, and this round's record
prepended to manual.ctran.note / manual.sbc.note. The result is re-parsed and
compared with the original dict so nothing else in the file can move.
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')

raw = open(SRC, encoding='utf-8', newline='').read()
before = json.loads(raw)
crlf = raw.count('\r\n')
assert crlf == raw.count('\n'), 'sources.json is not pure CRLF'

NJSC = {
    'config': {'campaign': 'NID Jan-2027', 'scope': 'Full District', 'start': '2027-01-25'},
    'const': 'NJSC',
    'exclude': ['~$*'],
    'extractor': 'extract_njsc.py',
    'label': 'NID Jan-2027 district scope as filed (const NJSC)',
    'note': ("KP SCOPE NID JAN-27.xlsx, read 2-Jan-2027: the Jan-2027 round is filed as a Full "
             "District scope over 30 districts - 132 tehsils, 1,214 UCs, 6,121,228 children - not "
             "the whole province. Six register districts are absent from the file (Batagram, Buner, "
             "Lower Chitral, Upper Chitral, Mansehra, Shangla) and they travel as NJSC.out, so the "
             "page names them instead of showing a zero target; the 3-tehsil / 28-UC Bar Swat zone "
             "that the Dec-2026 resource plan (auto.nrmp) listed beside SWAT is not in this scope "
             "either, so SWAT is published from its own filing (4 tehsils, 37 UCs: Babozi, Barikot, "
             "Charbagh, Kabal). The extractor asserts every UC row is KP and Full District, that "
             "Ucodes are unique and one division per district, that the 'District ' pivot agrees "
             "with the 'UC WISE' sheet per district and in the grand total, and that every district "
             "sits in the SOPS register (WAZIR-S LOWER/UPPER are renamed to the register spelling); "
             "block labels keep the workbook's case variants in NJSC rows only for display. Targets "
             "are administrative scope numbers, never EPI household targets. The Jan-2027 resource "
             "micro-plan (teams, staff, logistics) has not been shared, so no team count is shown "
             "anywhere: the scope card, the launch bubble and the front-page chip carry scope, "
             "tehsils, UCs and children only."),
    'patterns': ['KP SCOPE NID*.xlsx'],
    'portal': 'PEOC/NEOC district scope issued before each NID round (Downloads)',
    'roots': ['C:\\Users\\HD\\Downloads'],
}

NJTL = {
    'config': {'campaign': 'NID Jan-2027', 'month': '2027-01', 'start': '2027-01-25'},
    'const': 'NJTL',
    'exclude': ['~$*'],
    'extractor': 'extract_njtl.py',
    'label': 'NID Jan-2027 activities timeline (EOC countdown calendar, const NJTL)',
    'note': ("Timeline of activities.xlsx, sheet 'SNID Jan 2027' under the banner 'Countdown of SNIDs "
             "January 2027': the EOC countdown for the January 2027 round - 28 numbered activities "
             "over 2027-01-06 to 2027-02-08, campaign (bOPV) 25-31 Jan 2027. Windows are read from "
             "cell fills by the Nov-26 rule (auto.nact): accent4 main bars, FF00B0F0 "
             "correction/re-do, FFFF0000 post-campaign review, accent2 catch-up days and LQAS/PCM, "
             "accent6 campaign week (one merged cell V22:AB22, so the round end comes from the "
             "merged range), white/FFC000 grid base and Sundays never a bar; notes merged inside the "
             "grid travel as activity text. The extractor asserts the 28-activity numbering and the "
             "campaign month against auto.njtl.config.month, and refuses a calendar whose end "
             "post-dates the file. The sheet names the round 'SNID Jan 2027' while the scope "
             "workbook names it 'NID JAN-27'; the payload carries camp 'NID Jan-2027' with the sheet "
             "name in NJTL.sht so the difference is on the page, not hidden. NJTL is a separate const "
             "from NACT (SNID Nov-26) and NACD (NID Dec-26), which stay as the published records of "
             "those rounds; the Jan-2027 card renders NJTL only and no NEAP join is made because the "
             "Jan-2027 NEAP return has not been filed, so no bar carries a status chip."),
    'patterns': ['Timeline of activities*.xlsx'],
    'portal': 'PEOC/EOC activities timeline issued before each round',
    'roots': ['C:\\Users\\HD\\Downloads'],
}

CT = ("2-Jan-2027 re-read installed from the owner-shared '10 days SIA Transit' sheet (anonymous "
      "export?format=xlsx read, never written by us) through extract_ctran.py -> out/ctran_0102.json "
      "-> out/ctran_block_0102.js, swapped into const CTRAN by _refresh/_patch_0102_jan27.py: 560 "
      "rows / 531 distinct (district, UC code, spot name) identities, and the register is "
      "byte-identical to the 23-Dec read (19 lines over 18 districts, 618 approved teams, 1,236 "
      "members, CTRAN.fix unchanged), so this refresh moved filings, not approvals and not "
      "disclosures. Filed team-children 99,557 -> 106,411 (+6,854) over the same 10 day columns: "
      "103 of the 527 identities carried by both reads moved their filed total (+6,049), 107 "
      "changed their day arrays, and the four CHARSADA rows that gained their UC codes carry the "
      "remaining 805; nothing was restated downwards (0 identities). Per-day children: 39,559 / "
      "29,255 / 26,512 / 3,628 / 1,781 / 1,542 / 1,158 / 1,215 / 851 / 910, filed on 511 / 511 / "
      "499 / 249 / 245 / 214 / 214 / 215 / 212 / 219 of the 560 spots. The spot tab sums 650 teams "
      "across its 560 rows against 618 on the district lines, which cdTranCap states rather than "
      "reconciles. CHARSADA gained four UC codes (33103002 Tahta bazar, 33103004 RHC jamal abad, "
      "33103008 THQ tangi/Benazir income support office, 33103010) - all four were filed with no "
      "code at all on 23-Dec - and the last was renamed at source from RHC sherpao (hospital) to "
      "Sherpao Adda (Adda); those are the only key changes, so every other row is carried exactly "
      "as the tab files them. CTRAN.rest is empty in this read (the 23-Dec read held a two-row "
      "DIKHAN restatement note) and repair_restated is empty, so nothing is withheld this round. "
      "The KARAK lag-2 repair reproduced unchanged (rows 114-120, 7 rows re-keyed, 2 tail rows "
      "restored, 346 children off the register, repair_delta 346). Audit: 49 of the 560 rows file "
      "no children at all and all 49 carry approved teams; 25 rows filed 3,551 children but left "
      "the tab's own Total cell blank; 300 literal zero cells in the published day columns (the "
      "read's audit logged 305 on the raw tab); 0 gap rows; 29 identities still listed twice over "
      "58 rows (NOWSHERA 26, BANNU 3) carrying 3,873 twice-filed children, so cdTranCap keeps "
      "deriving that disclosure sentence at runtime. Children are filings against approved spots "
      "and are never added to district coverage. Historical notes follow. ")

SB = ("2-Jan-2027 re-read (out/sbc.json, read stamp 2027-01-02T23:14:05+05:00) is identical to what "
      "the master already carries from the 2026-12-23T16:35:07+05:00 read - same 27 campaign tabs, "
      "same 3,148 barrier records, same notes, same audit lines and the same source URL, compared key "
      "by key; the only key that differs is 'read'. Nothing was installed and const SBC did not "
      "change. Historical notes follow. ")


def jblock(key, obj):
    """The file's own style: json.dumps(indent=1, sort_keys=True) with the entry key
    sitting two spaces in, so 'njsc' lands as '  \"njsc\": {' at auto's child depth."""
    t = json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False)
    lines = t.split('\n')
    assert lines[0] == '{'
    return '  "' + key + '": ' + lines[0] + ''.join('\r\n  ' + ln for ln in lines[1:])


def sub1(s, a, b):
    assert s.count(a) == 1, 'anchor not unique (%d): %r' % (s.count(a), a[:70])
    return s.replace(a, b)


out = raw

# 1. two new auto entries, in the file's alphabetical position between "nepd" and "noc"
anchor = '  "noc": {'
assert out.count(anchor) == 1, out.count(anchor)
ins = '\r\n' + jblock('njsc', NJSC) + ',\r\n' + jblock('njtl', NJTL) + ',\r\n'
out = sub1(out, anchor, ins + anchor)

# 2. prepend this round's record to the two manual notes
def raw_note_span(text, key):
    m = text.find('\r\n "manual": {')
    assert m > 0
    p = text.find('"%s": {' % key, m)
    assert p > 0, key
    q = text.find('"note": "', p)
    r = text.find('\r\n', q)
    # the note value is a single JSON string on one line
    assert q > 0 and r > q, key
    return q, r


crlf_added = 0
for key, new in (('ctran', CT), ('sbc', SB)):
    q, r = raw_note_span(out, key)
    val = out[q + len('"note": "'):r]
    assert '\\n' not in val, (key, val[-40:])
    if val.endswith('",'):
        inner, tail = val[:-2], '",'
    elif val.endswith('"'):
        inner, tail = val[:-1], '"'
    else:
        raise AssertionError((key, val[-40:]))
    out = out[:q] + '"note": "' + new + inner + tail + out[r:]

# 3. prove only the intended keys moved
after = json.loads(out)
added = set(after['auto']) - set(before['auto'])
assert added == {'njsc', 'njtl'}, added
for k in before['auto']:
    if k not in added:
        assert after['auto'][k] == before['auto'][k], 'auto.' + k + ' moved'
assert after['auto']['njsc'] == NJSC and after['auto']['njtl'] == NJTL
assert list(after['auto']) == sorted(after['auto']), 'auto keys are no longer alphabetical'
for sec in ('identical_group', 'repo', 'variants', 'version_files'):
    assert after[sec] == before[sec], sec
for k in before['manual']:
    if k in ('ctran', 'sbc'):
        a, b = after['manual'][k]['note'], before['manual'][k]['note']
        new = CT if k == 'ctran' else SB
        assert a == new + b, k + ' note was not a clean prepend'
        for f in before['manual'][k]:
            if f != 'note':
                assert after['manual'][k][f] == before['manual'][k][f], k + '.' + f + ' moved'
    else:
        assert after['manual'][k] == before['manual'][k], 'manual.' + k + ' moved'

assert len(out) - len(raw) == len(ins) + len(CT) + len(SB), (len(out) - len(raw), len(ins), len(CT), len(SB))
assert out.count('\r\n') == crlf + ins.count('\r\n'), (out.count('\r\n'), crlf, ins.count('\r\n'))
assert out.count('\n') == out.count('\r\n'), 'a bare LF slipped in'
assert ',\r\n  "noc": {' in out and out.count('  "njsc": {') == 1 and out.count('  "njtl": {') == 1

open(SRC, 'w', encoding='utf-8', newline='').write(out)
print('OK sources.json %d -> %d chars, CRLF %d -> %d' % (len(raw), len(out), crlf, out.count('\r\n')))
print('auto keys', len(after['auto']))