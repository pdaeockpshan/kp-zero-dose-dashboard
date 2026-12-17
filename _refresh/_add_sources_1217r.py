# -*- coding: utf-8 -*-
"""Record the 17-Dec evening round (19:55-20:43 PKT) in _refresh/sources.json.

Four notes move. Nothing else in the registry is touched, and that is proved rather than asserted
from intent: the file is re-serialised and every entry other than the four edited notes must still
hash the same.

  cday   the 19:55 control-room re-capture, installed by _patch_1217q.py, with the 13:09 read kept
         below it as the superseded vintage.
  ctran  the 20:05 transit read is HELD, not installed, and says why (Karak lag-2) plus that an
         install happened first and was rolled back - the audit trail is the point.
  sbc    the 19:57 GViz read is a second filtered view, so the route now has a shrink tripwire, and
         the template that would have deleted the 16-Dec refusal UI was regenerated.
  refc   the 20:04 workbook re-download is data-identical, so no install was needed.

Run with --apply to write; without it the new note text is printed and nothing is saved.
"""
import hashlib
import io
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, 'sources.json')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CDAY_LEAD = (
    '17-Dec-2026 19:55 re-capture, installed by _patch_1217q.py; the 13:09 read below is the '
    'superseded vintage and is kept rather than rewritten. Same export, same campaign day 5, same '
    'as-of 16-Dec: 5 of 37 districts moved (CHITRALLOWER, CHITRALUPPER, KHYBER, PESHAWAR, WAZIR-N) '
    'across 20 cells - vo 6,362,020 -> 6,363,595 (+1,575, 87.79% -> 87.81% of the 7,246,620 over-5 '
    'target), vh 5,492,775 -> 5,494,476 (+1,701) on hp 5,078,845 -> 5,083,167 / hv 5,064,936 -> '
    '5,068,772, na 841,843 -> 842,188, ref 49,737 -> 49,744, rm 891,580 -> 891,932 (still exactly '
    'na+ref), recorded zero dose 48,646 -> 48,653. The day columns are not frozen: v1 2,129,920 -> '
    '2,129,153 is a 767-child downward restatement of day 1 while v2 +250, v3 +1,636, v4 +236 and '
    'v5 +220 rise, and at both vintages the five day columns add to vo exactly, so the export corrects '
    'earlier days as later data lands - a refresh that only read the newest day would miss that. '
    'NDZD holds its 1,402 UC codes and ordinals with 6 rows moved and +7 net (33405003 9 -> 16, '
    '33401108 40 -> 34, 37501002 8 -> 10, 37501004 17 -> 19, 37403003 6 -> 7, 33004009 19 -> 20); '
    'ADV.r[43] - the NID Dec 2026 recorded column, 1,402 cells - moves on those same six ordinals and '
    'sums 48,653, and CQ.meta[DEC-26-1].src.admin, NDCOV and NDZD all re-stamp to 19:55, so recorded '
    'zero dose is one figure at one vintage across CDLIVE.zd, NDZD, ADV and the prose. No Cday 6 row '
    'exists in the export, so day 5 and as-of 16-Dec stand even though the transit sheet already files '
    'a day 6: the two instruments are one day apart and the page says so. '
)

CDAY_HIST = ('Three consts, one vintage since 17-Dec. CDLIVE is the IDIMS',
             'Three consts, one vintage. CDLIVE is the IDIMS')
CDAY_STAMP = ('read 2026-12-17 13:09 PKT, campaign day 5, as-of 16-Dec:',
              'read 2026-12-17 13:09 PKT, campaign day 5, as-of 16-Dec (the vintage superseded above):')
CDAY_SUB = ('revised in 13 districts since the 15-Dec 23:04 read',
            'revised in 5 districts since the 17-Dec 13:09 read')

CTRAN_LEAD = (
    'HELD, NOT INSTALLED, after the 20:05 read (capture out/ctran_1217p.json, emitted block '
    'out/ctran_block_1217p.js). The embedded register stays the 13:09 read - 560 spot rows, 92,949 '
    'filed children, day columns 1-5 only, Karak day-1 159 - and the browser confirms it, because the '
    'transit day picker renders Day 1 - 472 / Day 2 - 471 / Day 3 - 446 / Day 4 - 159 / Day 5 - 119 '
    'spots with Day 6 "none filed". What the 20:05 sheet adds is genuine: a first day-6 column '
    '(32 spots / 371 children), days 1-5 restated upward (37,133/27,784/24,745/2,471/816 -> '
    '37,195/27,850/24,857/2,561/978), filed children 92,949 -> 93,812 (+863) across 67 of 560 rows, '
    'one sheet-side rename (HARIPUR / Haripur Central / 31202011 "Abboatabad Adda" -> "Peshawar Adda") '
    'and an approved-teams register byte-identical at 19 lines / 618 teams / 1,236 members. It was '
    'installed once before this hold was read, and rolled back by _rollback_ctran_1217r.py, which '
    'proves every byte outside the CTRAN span is unchanged so the 19:55 coverage install survived the '
    'undo. The reason is the KARAK block: for the seven Karak rows at index 116..122 the new day array '
    'begins with the row two above its own old history (new[i][6][:3] == old[i-2][6][:3] and != '
    'old[i][6][:3]), so Karak day-1 would move 159 -> 293 by row order rather than by filing. The same '
    'lag-2 signature is in the 13:27 capture (out/ctran_1217d.json, 93,542 filed) and again at 20:05, '
    'which rules out a transient save-time artefact, and all nine Karak spot names are unchanged between '
    'the two reads - the shift is stable, the attribution is not. _patch_ctran_1217r.py '
    'now runs shift_report() over lags 1-3 for every district before it writes and refuses with '
    "'KARAK@lag2', so the route cannot repeat the install; the same guards pin the 19 spot rows that "
    'file a UC name with no 8-digit code (110 filed children, the identical set in both reads, never '
    'merged or re-coded), the sheet audit at total_blank_rows 28 / 4,547 children, district_fixed 2 and '
    'total_gap 0, and that zero spot rows file with no approved team. Waiting on the owner\'s reading of '
    'the Karak block - re-pasted day columns or a genuine re-attribution - before anything installs. '
)

SBC_LEAD = (
    '17-Dec 19:57 GViz re-read held as a second filtered view (out/sbc_1217_1957_filtered.json, '
    '756,581 B, sha256 bf10798897731026, read 2026-12-17T19:57:44+05:00): 2,503 rows against the 3,141 installed, the same '
    '27 campaign tabs, no tab emptied and no tab added, while four 2026 tabs collapse to a handful of '
    'rows (2026-02-nid 186 -> 1, 2026-09-snid 169 -> 2, 2026-05-snid 162 -> 4, 2026-04-nid 155 -> 27). '
    'A narrowed selection over 638 of 3,141 records that keeps every campaign id and every column on the '
    'allowlist is exactly the shape extract_sbc.validate() cannot see, so installing it would delete 638 '
    'barrier records from the page while reporting a clean 27-campaign build. const SBC therefore keeps '
    '"read":"2026-12-17T10:57:56+05:00" and the 3,141 rows until the source filter is cleared. '
    'patch_sbc.py now reads the const back out of the master bytes (published()/counts()) and refuses in '
    'guard() when a campaign drops to zero rows or shrinks, unless that campaign is named on '
    '--allow-shrink, so a real owner deletion stays possible and a filtered read is not (proved both '
    'ways by _sbctest_1217r.py on the 14:54, 19:57 and 16-Dec captures). The same pass found a worse '
    'fault on the same route: _refresh/sbc_block.html was still the 15-Dec 14:32 template at 35,741 '
    'chars while the installed SBC script block is 1,160,404, missing the 19 functions behind the 16-Dec '
    'refusal-cluster and PMC views (rbars, rdistricts, refusal, rfootRows, rgeo, rkpis, rrows, rscale, '
    'rscoped, rsheets, rstats, rstem, rwarn, sbcAgg, sbcDts, sbcFlags, sbcMatch, tLblOf), and '
    'patch_sbc.py replaces both marker blocks wholesale - one --apply would have deleted that UI and '
    'printed the same clean build line. _resync_sbcblock_1217r.py regenerated the template from the '
    "marker blocks in the master (234,144 chars, stale copy kept as _bak_sbc_block_before_1217r.html) "
    'and proves the route lossless by idempotence: build() on the published payload returns index.html '
    'byte-for-byte, so the next data re-read changes only const SBC. Nothing in this round reinstalled '
    'SBC - the master already carries the 10:57 read, and DOM inspection of the live tab shows the '
    'refusal-cluster and PMC surfaces rendering: 17 headings, 31 inline figures and 10 tables. '
)

REFC_LEAD = (
    '17-Dec re-check, no install needed: the owner re-downloaded the same workbook at 20:04 '
    '(686,564 B) and it extracts to 148,282 bytes that are data-identical to the embedded const - 1,124 '
    'campaign x UC cluster rows folded from the same 12,672 team rows (May 323 / Sep 413 / Nov 388), 976 '
    'PMC rows (277 / 356 / 343), 439 UC codes over 15 districts, the same three campaigns, the same '
    'geography drift {} and the same two parse notes - with only read (2026-12-15T20:08:37 -> '
    '2026-12-17T20:43:17+05:00) and parse elapsed (2.2 -> 1.2 s) differing. Proof kept as '
    'out/refc_1217_2004.json. '
)


def entries(d):
    return [(grp, k) for grp in ('auto', 'manual') for k in sorted(d[grp])]


def main():
    apply = '--apply' in sys.argv
    raw = io.open(REG, encoding='utf-8', newline='').read()
    assert '\r' not in raw, 'registry is not LF-only'
    data = json.loads(raw)
    assert json.dumps(data, indent=1, ensure_ascii=False) == raw, 'registry does not round-trip'
    before = {e: json.dumps(data[e[0]][e[1]], ensure_ascii=False, sort_keys=True) for e in entries(data)}
    digests = {e: hashlib.sha256(v.encode('utf-8')).hexdigest()[:12] for e, v in before.items()}
    note_len = {e: len(data[e[0]][e[1]].get('note', '')) for e in entries(data)}

    def one(grp, key, old, new, prepend=False):
        note = data[grp][key].get('note', '')
        if prepend:
            assert note and not note.startswith(old[:24]), ('already prepended', key)
            data[grp][key]['note'] = old + note
            return
        assert note.count(old) == 1, ('anchor', key, old[:60], note.count(old))
        data[grp][key]['note'] = note.replace(old, new, 1)

    one('manual', 'cday', CDAY_LEAD, '', prepend=True)
    one('manual', 'cday', *CDAY_HIST)
    one('manual', 'cday', *CDAY_STAMP)
    one('manual', 'cday', *CDAY_SUB)
    one('manual', 'ctran', CTRAN_LEAD, '', prepend=True)
    one('manual', 'sbc', SBC_LEAD, '', prepend=True)
    one('manual', 'refc', REFC_LEAD, '', prepend=True)

    out = json.dumps(data, indent=1, ensure_ascii=False)
    assert out != raw
    after = {e: json.dumps(data[e[0]][e[1]], ensure_ascii=False, sort_keys=True) for e in entries(data)}
    changed = sorted(e for e in after if after[e] != before[e])
    assert changed == [('manual', 'cday'), ('manual', 'ctran'), ('manual', 'refc'), ('manual', 'sbc')], changed
    for e, h in digests.items():
        if e not in changed:
            assert hashlib.sha256(after[e].encode('utf-8')).hexdigest()[:12] == h, e
    json.loads(out)
    print('registry %d -> %d bytes; %d of %d entries untouched and byte-identical'
          % (len(raw), len(out), len(after) - len(changed), len(after)))
    for grp, key in changed:
        n = data[grp][key]['note']
        print('  %s.%s note %d -> %d chars: %s...' % (grp, key, note_len[(grp, key)], len(n), n[:74]))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_sources_before_1217r.json')
    if not os.path.exists(bak):
        shutil.copyfile(REG, bak)
    assert io.open(REG, encoding='utf-8', newline='').read() == raw, 'registry changed during build'
    io.open(REG, 'w', encoding='utf-8', newline='').write(out)
    check = io.open(REG, encoding='utf-8', newline='').read()
    assert check == out and json.loads(check) == data
    print('wrote %s (backup %s, re-parsed from disk at %s)'
          % (REG, os.path.basename(bak), time.strftime('%H:%M')))


if __name__ == '__main__':
    main()
