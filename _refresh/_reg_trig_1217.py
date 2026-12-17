# -*- coding: utf-8 -*-
"""Register the 17-Dec-2026 control-room trigger read in sources.json + SOURCES.md.

Nothing here touches a dashboard file: const TRIG was already injected by _patch_trig_1217.py.
Both documents are rewritten from a parsed copy, so the script asserts that every other entry
is byte-identical after the write - a documentation pass must not be able to move data.
"""
import io
import json
import os
import shutil
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')
DOC = os.path.join(HERE, 'SOURCES.md')
MARK = '## The 17-Dec trigger re-read'

NOTE = (
    '17-Dec-2026 07:53 PKT read on NID DEC 26 portal Day 1, rolled up to districts from 481 UC '
    'rows into the same 77 district rows (17 MPQA / 34 ICM / 26 admin): MPQA 48 need improvement / '
    '7 serious = 55 UCs, all 55 carrying trigger feedback and only 5 marked ready for revalidate - '
    'district for district identical to the 16-Dec read, which is the answer to the owner\'s question '
    'about 55 open MPQA triggers: portal feedback means answered, and a trigger stays on the register '
    'until the control room revalidates it, so 55 is the portal\'s own count, not a stale dashboard '
    'number. ICM 322 poorly covered + 107 missed = 374 distinct UCs (55 met both flags) of which 355 '
    'have feedback, 19 pending. Administrative coverage 60 below 70% + 50 above 115% = 110 UCs and '
    'still no portal feedback column, so no pendency exists for it. UC rows fell 511 -> 481 and 17 ICM '
    '+ 6 admin district rows moved, but no district entered or left any register. const TRIGFB='
    '{mpqa:1,icm:1} is the register of which tables carry a feedback field, and the pendency pill, bar, '
    'foot, popover title, table columns and CSV header all branch on it, because printing T[2]-T[3] for '
    'the admin table rendered flagged UCs as pending. The page was opened on campaign_day 1 and that is '
    'the published cut; the day selector was driven through Days 2, 3, 4, 5, 6 and 7 and each returned '
    'no UC rows, so no later-day table exists - stated as an empty query, never as zero triggers. The '
    'portal\'s own total row prints 167 missed and 563 poorly covered areas, which are area counts and '
    'never UC counts. Counts are UCs only - no UC code, no child name, no feedback text, no credential '
    'read or stored.'
)

HOWTO_OLD = '_patch_trig_1216.py is the 16-Dec one-shot'
HOWTO_NEW = ('_patch_trig_1216.py and _patch_trig_1217.py are the 16-Dec and 17-Dec one-shots '
             '(each asserts the previous published totals it is replacing, the expected new totals, '
             'the district-row count per table and that the MPQA table is unchanged rather than '
             'refreshed)')

SECTION = """## The 17-Dec trigger re-read: MPQA stays at 55 because feedback is not revalidation (17-Dec-2026, 07:53)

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
"""


def main():
    old_doc = io.open(DOC, encoding='utf-8', newline='').read()
    assert MARK not in old_doc, 'SOURCES.md already carries the 17-Dec section'
    raw = io.open(SRC, encoding='utf-8', newline='').read()
    data = json.loads(raw)
    trig = data['manual']['trig']
    before = json.loads(raw)
    written = trig['note'] == NOTE
    if written:
        print('sources.json already carries the 17-Dec note - only SOURCES.md remains')
    else:
        assert '16-Dec-2026 05:13 read' in trig['note'], 'unexpected previous trig note'
        assert trig['howto'].count(HOWTO_OLD) == 1, 'howto anchor missing'
        assert MARK not in old_doc, 'SOURCES.md already carries the 17-Dec section'

        stamp = time.strftime('%Y%m%d_%H%M%S')
        shutil.copyfile(SRC, os.path.join(HERE, '_bak_sources.json_before_trig_17_%s.json' % stamp))
        shutil.copyfile(DOC, os.path.join(HERE, '_bak_SOURCES.md_before_trig_17_%s.md' % stamp))

        trig['note'] = NOTE
        trig['howto'] = trig['howto'].replace(HOWTO_OLD, HOWTO_NEW)
        out = json.dumps(data, ensure_ascii=False, indent=1)
        assert out != raw
        io.open(SRC, 'w', encoding='utf-8', newline='').write(out)

    # Every entry other than manual.trig must be untouched, byte for byte.
    back_text = io.open(SRC, encoding='utf-8', newline='').read()
    back = json.loads(back_text)
    out = json.dumps(back, ensure_ascii=False, indent=1)
    assert out == back_text
    for group in ('auto', 'identical_group', 'repo', 'variants', 'version_files'):
        assert json.dumps(before[group], ensure_ascii=False) == json.dumps(back[group], ensure_ascii=False), group
    assert sorted(before['manual']) == sorted(back['manual'])
    for k in before['manual']:
        if k == 'trig':
            continue
        assert json.dumps(before['manual'][k], ensure_ascii=False) == json.dumps(back['manual'][k], ensure_ascii=False), k
    assert back['manual']['trig']['const'] == ['TRIG']
    assert back['manual']['trig']['extractor'] == 'extract_trig.py'
    assert '481 UC' in back['manual']['trig']['note'] and '17-Dec-2026 07:53' in back['manual']['trig']['note']
    assert HOWTO_NEW in back['manual']['trig']['howto']

    new_doc = old_doc.rstrip('\n') + '\n\n' + SECTION
    io.open(DOC, 'w', encoding='utf-8', newline='').write(new_doc)
    chk = io.open(DOC, encoding='utf-8', newline='').read()
    assert chk == new_doc and chk.startswith(old_doc[:2000])
    assert chk.count(MARK) == 1
    assert len(chk) > len(old_doc)

    print('%s sources.json %d -> %d bytes, trig note now %d chars'
          % ('OK' if not written else 'OK (unchanged)', len(raw.encode('utf-8')),
             len(back_text.encode('utf-8')), len(NOTE)))
    print('OK SOURCES.md %d -> %d bytes, section +%d chars'
          % (len(old_doc.encode('utf-8')), len(chk.encode('utf-8')), len(SECTION.encode('utf-8'))))
    print('No dashboard file touched. No publishing performed.')


if __name__ == '__main__':
    main()
