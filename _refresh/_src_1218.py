# -*- coding: utf-8 -*-
"""Re-vintage the zero-dose provenance entries for the 18-Dec-2026 NID Dec-26 summary read.

The owner's words were "kindly check the summary sheets downloaded in c:/downloads for zero dose reported
and covered for NID DEC-2026": sources to check, not a publish, so push_master.py, git and Pages stay out of
scope and only the registry moves.

Three entries asserted the opposite of what the master now does.  _ndzd_1218.py put NDZD and ADV.r[43] on the
portal UC-wise summary export (day 7, recorded 50,159) while CDLIVE/NDCOV stayed on the 17-Dec 19:55
control-room CSV (day 5, 48,653), and it withheld the export's 283-covered column from the round figure.  The
registry said "one figure out of one read", "Three consts, one vintage" and "the register and the grid agree",
so the next round that reads this file would have "corrected" a deliberate split back into a false agreement.
Every sentence replaced below is quoted from the bytes on disk and must land exactly once; the round log's
figures are re-derived from the capture JSON the patch was built from, never typed from memory.

sources.json is pure CRLF and SOURCES.md is pure LF, so they are read and written as two separate files with
their own newline handling - neither gets reformatted, both take literal edits.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')
LOG = os.path.join(HERE, 'SOURCES.md')
CAP = os.path.join(r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap', 'dec18sum_1218.json')

OLD_ADV = (
    u"NID Dec 2026 is fed by the IDIMS district\u2013UC daily control-room export, not by the portal view: "
    u"recorded 48,646 over 1,402 rows (1,300 non-zero), covered null until a later round reports it. "
    u"_patch_1217f.py re-bases ADV.r[43] positionally from NDZD \u2014 same ADV.u ordinals, same geography order "
    u"\u2014 and asserts NDZD grouped by district equals CDLIVE.zd for all 37 districts before writing, so the "
    u"register column and the day-attributed grid carry one figure out of one read. The 16-Dec state "
    u"(ADV 46,524 against CDLIVE 46,045, a disclosed +479 split vintage) is closed, and ADV.src now says the "
    u"register and the grid agree."
)
NEW_ADV = (
    u"NID Dec 2026 is fed by the portal's UC-wise summary coverage export, not by the control-room CSV: "
    u"summary_NID DEC 26_2026-12-18_064055.xls read 18-Dec-2026 18:41-18:42 PKT, cumulative through campaign "
    u"Day 7, recorded 50,159 over 1,402 rows (1,301 non-zero). Its district-wise partner "
    u"summary_NID DEC 26_2026-12-18_064048.xls (37 rows, stamped 18:41) re-adds the same 50,159 and the same 283, "
    u"which is what made the pair usable: _ndzd_capture_1218.py asserts both grains agree per district before "
    u"anything is installed. That same file carries a covered column of 283 "
    u"over 30 UCs in 2 of 37 districts, and it is deliberately NOT installed as the round's covered figure: the "
    u"export writes 0 wherever a district has not filed covered, so 0 cannot be told apart from not-yet-reported, "
    u"and 283 read as 0.56% coverage would rank districts by reporting lag rather than by children reached. "
    u"ADV.r[43]'s covered cells therefore stay null and every cross-round covered surface renders a dash, while "
    u"the covered count lives only in NDZD slot 3 and feeds the campaign's own register surfaces. _ndzd_1218.py "
    u"re-bases ADV.r[43] positionally from NDZD \u2014 same ADV.u ordinals \u2014 and asserts both columns re-add to "
    u"the same 50,159, but it no longer asserts NDZD equals CDLIVE.zd: the day-attributed grid is held on the "
    u"17-Dec 19:55 control-room read (48,653, day 5), so register and grid are two vintages on purpose and each "
    u"surface names both files and both dates. The 16-Dec state (ADV 46,524 against CDLIVE 46,045, a disclosed "
    u"+479 split vintage) was closed by the 17-Dec re-base and re-opened one level up on 18-Dec (ADV/NDZD 50,159 "
    u"at day 7 against CDLIVE 48,653 at day 5, a disclosed +1,506); ADV.src, cdHint and decZdNote now say the "
    u"register is the newer read rather than claiming the two agree."
)

OLD_HOWTO = (
    u"NDZD is now cut from that same export (ZeroRt summed per UC over its filed days), so the register and the "
    u"grid carry one recorded total; the older portal-view route (_patch_dec5_1216.py) is obsolete and must not "
    u"be replayed, because it puts NDZD a read ahead of CDLIVE and re-opens the +479 split vintage the 17-Dec "
    u"round retired."
)
NEW_HOWTO = (
    u"NDZD was cut from that same export (ZeroRt summed per UC over its filed days) up to the 17-Dec evening "
    u"round. On 18-Dec the owner designated the portal summary sheets as this round's source, so _ndzd_1218.py "
    u"moves NDZD and ADV.r[43] onto summary_NID DEC 26_2026-12-18_064055.xls (UC grain, day 7, recorded 50,159, "
    u"covered 283 withheld) while CDLIVE and NDCOV stay on this 17-Dec 19:55 CSV (day 5, 48,653). The register "
    u"and the grid therefore carry two recorded totals by design - the same shape _patch_dec5_1216.py was refused "
    u"for, and that route stays obsolete not because of its source but because it moved NDZD ahead of the grid and "
    u"said nothing about it. A later round may re-unify the two only by refreshing CDLIVE/NDCOV from a "
    u"same-vintage CSV in the same patch; if it keeps them split it must name both files and both dates on every "
    u"surface. _ndzd_1218.py makes that enforceable rather than a promise: its landed() re-parses the finished "
    u"bytes, asserts CDLIVE.read is still 2026-12-17 19:55 PKT and that NDZD and ADV both sum 50,159, and its "
    u"STALE gate refuses the write if any one-read-feeds-both sentence survives anywhere in the file."
)

OLD_VINT = u"Three consts, one vintage."
NEW_VINT = (
    u"Three consts, one vintage at that stamp - superseded on 18-Dec: NDZD moved to the portal UC-wise summary "
    u"export (day 7, recorded 50,159, 283 covered withheld), so CDLIVE, NDCOV and NDZD now sit at two disclosed "
    u"vintages rather than one."
)
OLD_ONEFIG = (u"so recorded zero dose is one figure at one vintage across CDLIVE.zd, NDZD, ADV and the prose.")
NEW_ONEFIG = (
    u"so recorded zero dose was one figure at one vintage across CDLIVE.zd, NDZD, ADV and the prose - true at "
    u"this stamp only; the 18-Dec read moved NDZD and ADV.r[43] ahead of CDLIVE/NDCOV and the prose names both "
    u"reads."
)

OLD_ZDLIVE = (
    u"- which since 16-Dec is 46,524 on 1,402 UCs in NDZD / ADV (portal coverage read, day 5) against CDLIVE's "
    u"46,045 at day 4."
)
NEW_ZDLIVE = (
    u"- which since 18-Dec is 50,159 on 1,402 UCs in NDZD / ADV (UC-wise summary coverage export, campaign day 7, "
    u"read 18-Dec-2026 18:41-18:42 PKT) against CDLIVE's 48,653 at day 5, a disclosed +1,506 split vintage that "
    u"every surface names."
)

SECTION = u"""## The 18-Dec zero-dose round: the portal summary sheets land recorded 50,159, and December files a covered column for the first time (18-Dec-2026, 18:41-18:42)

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
round: the browser page sits hidden, Chrome throttles its timers, and the JSZip write never finished - an
environment limit on the same deck path that produced files in earlier rounds, not a changed code path.

### Held, not published

The owner's words named sources to check, not a publish. `push_master.py`, git and Pages stayed out of scope, so
the other three variants do not carry this read yet and `index.html` holds it alone, uncommitted.
"""


def one(s, old, new, label):
    n = s.count(old)
    assert n == 1, '%s: anchor found %d times, expected 1' % (label, n)
    assert new not in s, label + ': already installed'
    return s.replace(old, new)


def figures():
    """Prove every number the notes and the round log assert, out of the capture the patch was built from."""
    z = json.loads(io.open(CAP, encoding='utf-8').read())
    dd = z['districts']
    rise = sum(1 for v in dd.values() if v['delta'] > 0)
    flat = sum(1 for v in dd.values() if v['delta'] == 0)
    fall = [k for k, v in dd.items() if v['delta'] < 0]
    down = {m['code']: (m['prev'], m['now']) for m in z['moved'] if m['now'] < m['prev']}
    assert (z['total'], z['covered'], z['covered_uc'], z['ucs'], z['dists']) == (50159, 283, 30, 1402, 37)
    assert z['read'] == '18-Dec-2026 18:41-18:42 PKT' and z['asof'] == '18-Dec-2026'
    assert z['prev_total'] == 48653 and z['prev_read'] == '17-Dec-2026 19:55 PKT'
    assert z['files'] == {'UC': 'summary_NID DEC 26_2026-12-18_064055',
                          'district': 'summary_NID DEC 26_2026-12-18_064048'}
    assert z['stamps'] == {'UC': '2026-12-18 18:42', 'district': '2026-12-18 18:41'}, z['stamps']
    assert z['total'] - z['prev_total'] == 1506
    assert len(z['moved']) == 456 and len(z['name_mismatch']) == 24
    assert (rise, flat, fall) == (29, 7, ['TANK']), (rise, flat, fall)
    assert dd['TANK']['prev'] - dd['TANK']['rep'] == 98
    assert down == {'33006011': (140, 137), '36302011': (171, 53)}, down
    assert {k: v['cov'] for k, v in dd.items() if v['cov']} == {'HANGU': 194, 'KURRAM': 89}
    assert sum(v['fil'] for v in dd.values()) == 1301 and sum(v['uc'] for v in dd.values()) == 1402
    assert z['ucs'] - 1301 == 101, 'the explicit-zero count drifted'
    assert round(100.0 * 283 / 50159, 2) == 0.56 and 50159 - 283 == 49876
    return z


def main():
    apply = '--apply' in sys.argv
    figures()

    js = io.open(SRC, encoding='utf-8', newline='').read()
    assert js.count('\r\n') == js.count('\n'), 'sources.json stopped being pure CRLF'
    md = io.open(LOG, encoding='utf-8', newline='').read()
    assert '\r' not in md, 'SOURCES.md is no longer pure LF'
    j0 = json.loads(js)
    assert '50,159' not in js and '50,159' not in md, 'this round is already registered'
    assert 'summary_NID DEC 26_2026-12-18' not in js and 'The 18-Dec zero-dose round' not in md

    js = one(js, OLD_ADV, NEW_ADV, 'auto.adv.note')
    js = one(js, OLD_HOWTO, NEW_HOWTO, 'manual.cday.howto')
    js = one(js, OLD_VINT, NEW_VINT, 'manual.cday.note vintage')
    js = one(js, OLD_ONEFIG, NEW_ONEFIG, 'manual.cday.note one-figure')
    js = one(js, OLD_ZDLIVE, NEW_ZDLIVE, 'manual.zdlive.note')
    md2 = md.rstrip('\n') + u'\n\n' + SECTION

    d = json.loads(js)
    adv, cd, zdl = d['auto']['adv']['note'], d['manual']['cday'], d['manual']['zdlive']['note']
    for txt, label in ((adv, 'adv.note'), (cd['note'], 'cday.note'), (cd['howto'], 'cday.howto'),
                       (zdl, 'zdlive.note')):
        assert 'one figure out of one read' not in txt, label + ' still claims one read'
        assert 'Three consts, one vintage.' not in txt, label + ' still claims one vintage'
        assert 'register and the grid agree' not in txt, label + ' still claims agreement'
    assert '48,646 over 1,402 rows' not in adv and '46,524 on 1,402 UCs' not in zdl
    assert 'carry one recorded total;' not in cd['howto']
    assert 'was one figure at one vintage across CDLIVE.zd' in cd['note']
    assert 'superseded on 18-Dec' in cd['note']
    assert d['auto']['adv']['patterns'] == ['advance_reports_*.xls*', 'summary_*.xls*']
    assert d['auto']['adv']['const'] == 'ADV'
    assert d['manual']['cday']['const'] == ['CDLIVE', 'NDCOV', 'NDZD']

    for fname in ('summary_NID DEC 26_2026-12-18_064055.xls', 'summary_NID DEC 26_2026-12-18_064048.xls'):
        assert fname in js, 'the registry lost a source file name: ' + fname
        assert fname in md2, 'the round log lost a source file name: ' + fname
    for phrase in (u'50,159 over 1,402 rows (1,301 non-zero)',
                   u'covered column of 283 over 30 UCs in 2 of 37 districts',
                   u'0.56% coverage would rank districts by reporting lag',
                   u'both grains agree per district',
                   u'read 18-Dec-2026 18:41-18:42 PKT, cumulative through campaign Day 7'):
        assert phrase in adv, 'the ADV note lost a figure: ' + phrase
    for phrase in (u'+1,506 gap is 456 UC rows', u'33006011 140 -> 137 (-3)', u'36302011 171 -> 53 (-118)',
                   u'29 rose, 7 held and 1 fell - TANK 882 -> 784 (-98)', u"24 of the export's tehsil labels",
                   u'HANGU 194', u'KURRAM 89', u'101 explicit zeros', u'49,876',
                   u'file stamp 2026-12-18 18:42', u'file stamp 2026-12-18 18:41'):
        assert phrase in md2, 'the round log lost a figure: ' + phrase

    # only the five intended fields moved anywhere in the registry
    touched = {('auto', 'adv', 'note'), ('manual', 'cday', 'note'), ('manual', 'cday', 'howto'),
               ('manual', 'zdlive', 'note')}
    assert set(j0) == set(d) and set(j0['auto']) == set(d['auto']) and set(j0['manual']) == set(d['manual'])
    for sec in ('auto', 'manual'):
        for k in j0[sec]:
            for f in j0[sec][k]:
                if (sec, k, f) in touched:
                    continue
                assert j0[sec][k][f] == d[sec][k][f], 'untouched field moved: %s.%s.%s' % (sec, k, f)

    print('anchors 5/5 in sources.json (%d -> %d chars); SOURCES.md %d -> %d chars'
          % (len(io.open(SRC, encoding="utf-8", newline="").read()), len(js), len(md), len(md2)))
    if not apply:
        print('dry run - nothing written.  re-run with --apply')
        return 0

    io.open(SRC, 'w', encoding='utf-8', newline='').write(js)
    io.open(LOG, 'w', encoding='utf-8', newline='').write(md2)
    js2 = io.open(SRC, encoding='utf-8', newline='').read()
    md3 = io.open(LOG, encoding='utf-8', newline='').read()
    assert js2 == js and md3 == md2, 'the bytes written are not the bytes proved'
    json.loads(js2)
    assert md3.count('## The 18-Dec zero-dose round') == 1 and md3.count('\r') == 0
    print('sources.json re-vintaged and SOURCES.md section appended')
    print('held locally: no push_master.py, no commit, no push')
    return 0


if __name__ == '__main__':
    sys.exit(main())
