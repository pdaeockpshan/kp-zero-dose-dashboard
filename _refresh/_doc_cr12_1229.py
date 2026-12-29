# -*- coding: utf-8 -*-
"""Record the 29-Dec control-room re-download check in SOURCES.md, its builder and the cday slot.

The morning paragraph said `Export_tbl_controlroom (12).csv` was "still waiting to be diffed against
const TRIG". That was wrong twice over: the file is not a trigger export (it is the IDIMS NID Dec-26
district-UC daily control-room coverage table behind CDLIVE) and it has now been diffed. This script
replaces that sentence, inserts the measured subsection ahead of "### Gates", and appends the same
finding to sources.json's cday note.

sources.json is edited as a raw string swap on the note's unique tail, never by re-dumping the parsed
file (a re-dump silently rewrites every other slot's escaping). SOURCES.md must stay LF-only and the
builder's SEC literal must end up byte-equal to the installed section.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, 'SOURCES.md')
PY = os.path.join(HERE, '_doc_wpvll_md_1229.py')
JS = os.path.join(HERE, 'sources.json')
NL = chr(10)

OLD_SENT = NL.join([
    'dashboard rather than a feed into it - the same 13-column profile table the page already prints - so it',
    'was read as an output check and installed nowhere. `Export_tbl_controlroom (12).csv` (10:54) is still',
    'waiting to be diffed against const TRIG and is not claimed by this round.',
])
NEW_SENT = NL.join([
    'dashboard rather than a feed into it - the same 13-column profile table the page already prints - so it',
    'was read as an output check and installed nowhere. A fifth download the same morning,',
    '`Export_tbl_controlroom (12).csv` (10:54), belongs to Campaigns rather than Surveillance: it is the',
    'IDIMS NID Dec-26 control-room coverage export behind `CDLIVE`, and it is measured in its own',
    'subsection below.',
])

SUB = NL.join([
    '### The 29-Dec control-room re-download, checked and held',
    '',
    '`Export_tbl_controlroom (12).csv` (1,003,829 B, mtime 29-Dec 10:54) is the IDIMS NID December 2026',
    'district-UC daily control-room export: 4,221 rows of one row per council x campaign day over 55 columns.',
    'The read the page carries is `(11).csv` taken 17-Dec-2026 19:55, so this is the same table twelve days',
    'later - a Campaigns source, not a surveillance one, and nothing in the WPV1 card reads it.',
    '',
    'Grain comes first, because a narrowed re-download is the known trap on this family of feeds. All 4,221',
    '`(UCID, Cday)` keys are present in both reads, none added and none dropped; `ActivityName`, `Phase`,',
    '`Province` and `Yr` each hold one value; `UC_fixed_target` sums identically at 22,527,836; and the day',
    'split is unchanged at 1,318 / 1,307 / 1,306 / 145 / 145 rows for day 1-5, so the export still holds no',
    'day 6 or 7 and day 5 (16-Dec) remains the newest filed campaign day. 509 rows carry a restated cell.',
    '',
    'The six `CDLIVE` keys this table owns reproduce the installed const exactly when re-summed from `(11)`',
    '- `vh` 5,494,476 (= HH059 + CovNA059 + CovRef059), `hp` 5,083,167, `hv` 5,068,772, `na` 842,188,',
    '`ref` 49,744 and `zd` 48,653 (= ZeroRt) - which is what makes the fresh read comparable at all:',
    '',
    '| measure | installed (17-Dec) | 29-Dec read | move |',
    '| --- | --- | --- | --- |',
    '| household children vaccinated (`vh`) | 5,494,476 | 5,495,090 | +614 |',
    '| households planned (`hp`) | 5,083,167 | 5,083,241 | +74 |',
    '| households visited (`hv`) | 5,068,772 | 5,069,369 | +597 |',
    '| recorded NA (`na`) | 842,188 | 842,225 | +37 |',
    '| recorded refusal (`ref`) | 49,744 | 49,749 | +5 |',
    '| recorded zero dose (`zd`) | 48,653 | 48,548 | -105 |',
    '',
    'Three columns outside those keys moved far more - `OPVGiven` -261,785 across 502 rows, `OPVUsed`',
    '-179,639, `OPVReturned` -74,159 - and none of them feeds a const on the page. `VaccinatedSchool` -604,',
    '`zero_houses` -985, `locked_houses` -260, `FixSite059` -374 and `HH059_MP` -973 are small restatements.',
    'The coverage movement sits in two districts: PESHAWAR (HH059 +374, HHvisit +597, CovMob +316) and TANK',
    '(ZeroRt -120).',
    '',
    'Held rather than installed, for two technical reasons:',
    '',
    '1. `CDLIVE` cannot be rebuilt from this CSV. Its `vo`, `tg`, `tgo` and `left` come from the portal\'s',
    '   district x day table (the 17-Dec round assembled `_cap/dec17z_1217q.json` from the page, and no',
    '   subset of the CSV columns reproduces `vo` 6,363,595), so a CSV-only swap would leave six keys',
    '   current and four stale inside a single const.',
    '2. The concluded round\'s recorded zero dose is published as one figure - 48,653 - carried by `CDLIVE`,',
    '   `NDZD`, `ADV.r[43]` and the prose that says the surfaces "both carry 48,653". Moving it to 48,548 is',
    '   the four-const-plus-prose round that `_patch_1217q.py` was, not a side effect of this card.',
    '',
    'One intake hazard for whoever reads this file next. The export changed shape with the re-download:',
    '`(11)` carried 56 columns and ISO stamps, `(12)` carries 55 and writes `13/12/2026 18:27` - day-first.',
    'Parsed month-first, only 1,182 of 4,221 stamps read and every one of them lands on 12-Dec, which would',
    'collapse the file\'s date spread to a single day. As already recorded for the PTP export, the period is',
    'bounded by the last timestamp and never re-derived from `Yr` or `Cday`. The person-level columns',
    '(`UserName` on all 4,221 rows, `reg_mob`, 86 non-empty `Remarks`) were counted and never read further.',
    '',
    '`_refresh/_cr12_profile_1229.py` and `_refresh/_cr12_cmp_1229.py` are the two scripts behind this;',
    'both read Downloads and the master and write nothing.',
    '',
    '',
])

# "### Gates" alone is not unique in SOURCES.md (an earlier round's section carries one), so the insert
# is anchored on the tail of this section's patcher paragraph.
GATES_ANCHOR = 'already applied so it can be re-run.' + NL + NL + '### Gates'

JSON_ANCHOR = 'the published targets are the 0-5 band.'
JSON_ADD = (' 29-Dec-2026 10:54 re-download checked and held, and it is not a trigger table: '
            'Export_tbl_controlroom (12).csv is the same IDIMS NID Dec-26 district-UC daily control-room '
            'coverage export this slot reads. All 4,221 (UCID,Cday) keys are present in both reads (none '
            'added or dropped), ActivityName/Phase/Province/Yr each hold one value, UC_fixed_target sums '
            'identically at 22,527,836 and the day split is unchanged at 1,318/1,307/1,306/145/145 - so no '
            'day 6 or 7 exists and day 5 (16-Dec) is still the newest filed day - with 509 rows restated. '
            'The six CDLIVE keys this table owns reproduce the installed const exactly when re-summed from '
            '(11) (vh 5,494,476 = HH059+CovNA059+CovRef059, hp 5,083,167, hv 5,068,772, na 842,188, '
            'ref 49,744, zd 48,653 = ZeroRt); on (12) they read vh +614, hp +74, hv +597, na +37, ref +5, '
            'zd -105 (48,548), concentrated in PESHAWAR and TANK, while OPVGiven -261,785 / OPVUsed '
            '-179,639 / OPVReturned -74,159 move most and feed no const. Not installed: vo/tg/tgo/left are '
            'portal-derived, so a CSV-only swap leaves four keys of one const stale, and 48,653 is quoted '
            'as a single recorded-zero figure across CDLIVE, NDZD, ADV.r[43] and page prose - a four-const '
            'round of its own, not part of the WPV1 card. Intake hazard: (12) dropped to 55 columns and its '
            'TimeStamp is now day-first (13/12/2026 18:27); read month-first, 1,182 of 4,221 parse and all '
            'land on 12-Dec. UserName, reg_mob and Remarks were counted, never read. Proved by '
            '_refresh/_cr12_profile_1229.py and _refresh/_cr12_cmp_1229.py, both read-only.')


def write(target, data, tag):
    tmp = target + '.tmp_cr12'
    with io.open(tmp, 'wb') as f:
        f.write(data)
    if io.open(tmp, 'rb').read() != data:
        print('ERR %s: round-trip mismatch, nothing replaced' % tag)
        os.remove(tmp)
        return 1
    for suf in ('', 'b', 'c'):
        bak = target + '.bak_cr12' + suf
        if not os.path.exists(bak):
            break
    os.replace(target, bak)
    os.replace(tmp, target)
    print('%s: backup %s' % (tag, os.path.basename(bak)))
    return 0


def edit_text(target, tag, subedits):
    raw = io.open(target, 'rb').read()
    if raw.count(b'\r'):
        print('ERR %s carries a CR' % tag)
        return 1, 0
    txt = raw.decode('utf-8')
    size0 = len(raw)
    done = 0
    for old, new, once in subedits:
        n = txt.count(old)
        if n == 0 and not once:
            continue
        if n != 1:
            print('ERR %s: anchor found %d times, expected 1' % (tag, n))
            return 1, 0
        txt = txt.replace(old, new, 1)
        done += 1
    if '\r' in txt:
        print('ERR %s: output carries a CR' % tag)
        return 1, 0
    data = txt.encode('utf-8')
    rc = write(target, data, tag)
    if rc:
        return rc, 0
    print('%s: %d -> %d bytes (%+d), %d edits, %d lines, LF-only'
          % (tag, size0, len(data), len(data) - size0, done, txt.count(NL)))
    return 0, len(data)


def json_edit():
    raw = io.open(JS, 'rb').read()
    if raw.count(b'\r\n') != raw.count(b'\n'):
        print('ERR sources.json is not pure CRLF')
        return 1
    txt = raw.decode('utf-8')
    if JSON_ADD[:60] in txt:
        print('sources.json: already recorded - nothing to do')
        return 0
    if txt.count(JSON_ANCHOR) != 1:
        print('ERR json anchor found %d times' % txt.count(JSON_ANCHOR))
        return 1
    esc = JSON_ADD.replace('\\', chr(92) * 2).replace('"', chr(92) + '"')
    txt = txt.replace(JSON_ANCHOR, JSON_ANCHOR + esc, 1)
    size0 = len(raw)
    data = txt.encode('utf-8')
    rc = write(JS, data, 'sources.json')
    if rc:
        return rc
    back = io.open(JS, 'rb').read()
    if back.count(b'\r\n') != back.count(b'\n'):
        print('ERR sources.json no longer pure CRLF')
        return 1
    try:
        d = json.loads(back.decode('utf-8'))
    except Exception as ex:
        print('ERR sources.json does not parse: %s' % ex)
        return 1
    note = d['manual']['cday']['note']
    if JSON_ADD.replace(chr(92) * 2, chr(92)).strip() not in note.replace('\\"', '"'):
        print('ERR the cday note did not take the addition')
        return 1
    print('sources.json: %d -> %d bytes (%+d), parses, cday note ends %r'
          % (size0, len(back), len(back) - size0, note[-70:].encode('ascii', 'replace').decode()))
    return 0


def verify():
    sys.path.insert(0, HERE)
    import _doc_wpvll_md_1229 as mod
    md = io.open(MD, 'r', encoding='utf-8').read()
    if md.count(mod.HEAD) != 1:
        print('ERR heading present %d times' % md.count(mod.HEAD))
        return 1
    if md[md.index(mod.HEAD):] != mod.SEC:
        print('ERR builder SEC no longer equals the installed section')
        return 1
    if md.count('### The 29-Dec control-room re-download, checked and held') != 1:
        print('ERR the subsection is not present exactly once')
        return 1
    print('OK builder SEC == installed section, subsection in place, LF-only, %d lines'
          % md.count(NL))
    return 0


def main():
    keep = GATES_ANCHOR[:-len('### Gates')]
    edits = [(OLD_SENT, NEW_SENT, True), (GATES_ANCHOR, keep + SUB + '### Gates', True)]
    for target, tag in ((MD, 'SOURCES.md'), (PY, '_doc_wpvll_md_1229.py')):
        rc, _ = edit_text(target, tag, edits)
        if rc:
            return rc
    rc = json_edit()
    if rc:
        return rc
    return verify()


if __name__ == '__main__':
    sys.exit(main())
