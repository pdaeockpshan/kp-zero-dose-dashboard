# -*- coding: utf-8 -*-
"""Install the 20-Dec-2026 NID Dec-26 summary coverage read into the master.

Owner's instruction of 20-Dec: "kindly check the open spreadsheets in built-in browsers and NEOC dashboard
for triggers, data coverage updates, Recorded zero dose for which fresh files are downloaded in
c:/downloads, make the changes and publish", so the two summary exports in Downloads are in scope and this
round is allowed to land.

`_ndzd_capture_1220.py` parsed both files, joined them to the installed UC roster by UC code and wrote
_cap/dec20sum_1220.json. This script installs that capture and refuses to write unless the assembled page
still agrees with it. It is modelled on _ndzd_1218.py with one change of method: the 19-Dec recorded-zero
disclosure round edited four of the 18-Dec sentences after that patch landed, so literal OLD pairs copied
from _ndzd_1218.py would no longer match. Each anchor below is a (start, end) marker pair resolved against
index.html at run time, with the figures the span must still carry asserted before it is replaced.

What moves:

  NDZD   1,402 rows re-cut at the new read (covered stays element 3, never substituted for the UC code at
         element 2, because SECTIONS joins the UC Register on r[2]); read 20-Dec-2026 20:55-20:54 PKT,
         asof 20-Dec-2026, campaign day 9.
  ADV    r[43] recorded column re-based on NDZD, asof 2026-12-18 -> 2026-12-20, ADV.sm['NID Dec 2026']
         re-pointed at the 20-Dec file, ADV.src re-vintaged. Covered stays null by design.
  PROSE  every sentence that typed 50,159 / 283 children / 30 UCs / 2 of 37 districts / 35 of 37 /
         campaign Day 7 / the 18-Dec read stamp.

What deliberately does NOT move: CDLIVE, NDCOV and CQ stay on the 17-Dec 19:55 control-room read at
campaign Day 5 (48,653 recorded). The summary coverage export has no day dimension, so it cannot refresh
the day grid, and the split vintage is disclosed at every surface that shows both figures.

Two readings of the new figures are carried rather than smoothed over:
  - covered 283 -> 695 is +412, and all 412 come from one district (Dir Lower) opening its column; Hangu
    194 and Kurram 89 are byte-identical to the 18-Dec read. So this is one more district filing, not a
    province-wide move, and no covered share is taken from it anywhere.
  - campaign day 7 -> 9. The round's own activity calendar (NACD) plans 12-18 Dec, i.e. 7 days, so day 9
    sits two days past the planned close, which is why the recorded count can still rise between reads.
One downward restatement is disclosed: UC 33401116 (KHYBER / BARA / NOGAZI BABA) 65 -> 56.

Run with --apply to write; without it the report is printed and nothing is saved.
"""
import copy
import io
import json
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')
CAP = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap'
CAPTURE = os.path.join(CAP, 'dec20sum_1220.json')
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

CRLF = '\r\n'
DASH = '\u2013'
DUMPS = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731
fm = lambda n: format(n, ',')  # noqa: E731

FILE_UC = 'summary_NID DEC 26_2026-12-20_085400.xls'
FILE_DIST = 'summary_NID DEC 26_2026-12-20_085333.xls'
OLD_FILE_UC = 'summary_NID DEC 26_2026-12-18_064055.xls'
OLD_FILE_DIST = 'summary_NID DEC 26_2026-12-18_064048.xls'
READ = '20-Dec-2026 20:55-20:54 PKT'
ASOF = '20-Dec-2026'
DAY = 9
TOTAL, COVERED = 50543, 695
COV_UC, COV_DIST, NUCS, NDISTS, FIL = 66, 3, 1402, 37, 1301
MOVED_REP, MOVED_COV, DOWN = 82, 36, 1
ZEROES, ZERO_DIST, ZERO_TEHS, ZERO_BACK = 101, 13, 5, 81
PREV_TOTAL, PREV_COV, PREV_READ = 50159, 283, '18-Dec-2026 18:41-18:42 PKT'
PREV_ASOF, PREV_DAY, PREV_COV_UC, PREV_COV_DIST = '18-Dec-2026', 7, 30, 2
ISO_OLD_ASOF, ISO_NEW_ASOF = '2026-12-18', '2026-12-20'
ISO_OLD_READ = '2026-12-17 19:55 PKT'
GRID_TOTAL, PLAN = 48653, '12-18 Dec'
DOWN_CODE = '33401116'
DOWN_WHERE = 'KHYBER / BARA / NOGAZI BABA'
DOWN_A, DOWN_B = 65, 56
GAIN = COVERED - PREV_COV
T, C, P, G, F, CU, CD, ND = (fm(TOTAL), fm(COVERED), fm(PREV_TOTAL), fm(GAIN), fm(FIL),
                             fm(COV_UC), str(COV_DIST), str(NDISTS))
DT, DZ = str(DOWN_A), str(DOWN_B)
D34 = str(NDISTS - COV_DIST)
DNU = str(COV_UC - PREV_COV_UC)

SRC_HEAD = u'; NID Dec 2026 recorded zero dose:'

# ------------------------------------------------------------------ the installed prose, span by span
# (label, start-marker, end-marker-or-None, [figures the span must carry], new text, count)
# With an end marker the whole span is replaced; with None only the start marker is, so those new texts
# must stop where the old ones stopped and leave the surviving clause alone.

S1_NEW = (u"NID Dec-2026 recorded zero dose is " + T + u" children, from the district" + DASH
          + u"UC summary coverage export read " + READ + u" and joined to the UC roster by UC code - "
          u"campaign Day " + str(DAY) + u", two days past the " + PLAN + u" plan, so returns filed after "
          u"the close are inside this figure. That export carries a covered column as well - " + C
          + u" children, filed non-zero by " + CU + u" UCs in " + CD + u" of " + ND + u" districts and "
          u"written as 0 wherever a district has not filed it - so it stays blank on this page, where "
          u"rounds are ranked against each other, and is shown in the campaign's own register instead; "
          u"no covered share or not-covered count is taken from it. The recorded column has the same "
          u"weakness one level down: " + fm(ZEROES) + u" of the " + fm(NUCS) + u" UC rows read 0, "
          + fm(ZERO_BACK) + u" of them filing a non-zero recorded count as recently as SNID Nov 2026 and "
          + str(ZERO_TEHS) + u" whole tehsils listing nothing but 0, so " + T + u" is the sum of the "
          u"returns that arrived rather than a census.")

S2_NEW = (u"NID Dec-2026 recorded zero dose here is " + T + u" children from the district" + DASH
          + u"UC summary coverage export read " + READ + u", cumulative through campaign Day " + str(DAY)
          + u" - two days past the " + PLAN + u" plan, so late returns are inside it. Its covered column "
          u"of " + C + u" children is deliberately left out of this table: " + D34 + u" of " + ND
          + u" districts write 0 rather than leaving it blank, and a post-close figure would rank against "
          u"closed rounds. Its recorded column is a floor too: " + fm(ZEROES) + u" of the " + fm(NUCS)
          + u" UC rows read 0 - " + str(ZERO_TEHS) + u" whole tehsils list nothing but 0 - so a 0 is an "
          u"absent return rather than a nil, and the December row is not comparable in a ranking of "
          u"recorded counts.")

S3_NEW = (u"NID Dec-2026 recorded zero dose is available - " + T + u" children read " + READ
          + u", campaign Day " + str(DAY) + u", two days past the " + PLAN + u" plan - and its covered "
          u"column gained a third filing district on this read: " + C + u" children filed non-zero by "
          + CU + u" UCs in " + CD + u" of " + ND + u" districts, the whole " + G + u"-child increase "
          u"coming from Dir Lower while Hangu and Kurram stand where the 18-Dec read left them, with 0 "
          u"written wherever a district has not filed, so no covered share or not-covered count is drawn "
          u"from it, and its recorded column carries the same hazard at UC grain - " + fm(ZEROES)
          + u" of " + fm(NUCS) + u" rows read 0, " + fm(ZERO_BACK) + u" of them after filing a non-zero "
          u"count in SNID Nov-26, so " + T + u" is a floor; digitized and validated returns are awaited")

S4_NEW = (u"+NDZD.asof+'), two days past the " + PLAN + u" plan, read '+NDZD.read+' from the IDIMS "
          u"district" + DASH + u"UC summary coverage export, joined to the UC roster by UC code. That "
          u"export carries a covered column too: " + C + u" children, filed non-zero by " + CU + u" UCs "
          u"in " + CD + u" of " + ND + u" districts, the " + G + u"-child increase since the 18-Dec read "
          u"filed entirely by Dir Lower with Hangu and Kurram unchanged, and written as 0 wherever a "
          u"district has not filed it - so a zero is not a measured nil, and no covered share, "
          u"not-covered count or district ranking is taken from it.'")

S5_NEW = (u"December is recorded-only here: its 20-Dec covered column sits in the campaign\\u2019s own "
          u"register, the export writes 0 wherever a district has not filed it"
          u"'+(GG.gZero?' - on this read '+fmt(GG.gZero)+' of its '+fmt(GG.gRows)+' UC rows read 0 that "
          u"way'+(GG.gNov&&GG.gNov.n?', '+fmt(GG.gNov.n)+' of them having filed a non-zero recorded count "
          u"in '+GG.gNov.label:''):'')+', and a figure read two days past the " + PLAN
          + u" plan is not comparable with the closed rounds in this table.'")

S8_NEW = (u"the recorded bar is that round\\u2019s own " + ASOF + u" district\\u2013UC summary coverage "
          u"export and its covered bar is empty by design: " + CD + u" of " + ND + u" districts file a "
          u"covered figure there and the rest write 0, which is not a measured nil.")

S9_NEW = (u"NID Dec 2026 is read recorded-only from that round\\u2019s own district\\u2013UC summary "
          u"coverage export of " + ASOF + u", campaign day " + str(DAY) + u", two days past the " + PLAN
          + u" plan; its covered column is filed non-zero by " + CD + u" of " + ND + u" districts and "
          u"writes 0 wherever a district has not filed it, so it is not installed as a round figure and "
          u"shows a dash.")

S10_OLD = (u"NID Dec 2026 shows a dash because " + str(PREV_COV_DIST) + u" of " + ND
           + u" districts file a covered figure in its " + PREV_ASOF + u" export and the rest write 0")
S10_NEW = (u"NID Dec 2026 shows a dash because " + CD + u" of " + ND
           + u" districts file a covered figure in its " + ASOF + u" export and the rest write 0")

S12_NEW = (u"plus NID Dec 2026 recorded-only from its own district" + DASH + u"UC summary coverage export "
           u"of " + ASOF + u" - that round\\u2019s covered column is filed non-zero by " + CD + u" of "
           + ND + u" districts and writes 0 elsewhere")

S14_NEW = (u"NID Dec 2026 has no advance report either: its recorded count comes from that round"
           u"\\u2019s own district\\u2013UC summary coverage export of " + ASOF + u", read two days past "
           u"the " + PLAN + u" plan, and its covered column is not installed as a round figure because "
           u"that export writes 0 wherever a district has not filed it.")

SRC_NEW = (SRC_HEAD + u" district" + DASH + u"UC summary coverage export (" + FILE_UC
           + u" at UC grain, cross-checked against the district-grain file " + FILE_DIST
           + u", joined to the register by UC code) read " + READ + u", cumulative campaign day "
           + str(DAY) + u" - two days past the " + PLAN + u" plan, so returns entered after the close are "
           u"inside it - with " + T + u" recorded across " + F + u" filing UCs; this column stays "
           u"recorded-only - the same export's covered column of " + C + u" children is filed non-zero by "
           + CU + u" UCs in " + CD + u" of " + ND + u" districts and writes 0 wherever a district has not "
           u"filed it, so it is not installed as a round figure, no covered share is computed here, and "
           u"it is carried in the campaign's own NDZD register instead; the covered figure moved only "
           u"because Dir Lower opened its column on this read, adding " + G + u" children across " + DNU
           + u" UCs while Hangu (194) and Kurram (89) are unchanged from 18-Dec; the recorded column is "
           u"filed by " + F + u" of " + fm(NUCS) + u" UCs and the " + fm(ZEROES) + u" rows reading 0 are "
           u"returns that have not arrived rather than measured nils (" + fm(ZERO_BACK) + u" of them "
           u"filed a non-zero recorded count in SNID Nov 2026, and they are the same " + fm(ZEROES)
           + u" rows the 18-Dec read carried), so " + T + u" stands as a floor; one UC restated downward "
           u"on this read, " + DOWN_CODE + u" (" + DOWN_WHERE + u") " + DT + u" -> " + DZ
           + u"; the day-attributed coverage grid on the Campaigns tab is a separate, older read: IDIMS "
           u"district" + DASH + u"UC daily control-room export (Export_tbl_controlroom (11).csv, "
           u"ActivityName NID December 2026) of " + ISO_OLD_READ + u" through campaign day 5, carrying "
           + fm(GRID_TOTAL) + u"; digitization and validation returns awaited")

SITES = [
    ('#adHint', u"NID Dec-2026 recorded zero dose is 50,159", u"rather than a census.",
     [u"50,159", u"283 children", u"30 UCs", u"campaign Day 7"], S1_NEW),
    ('round hint', u"NID Dec-2026 recorded zero dose here is 50,159",
     u"not comparable in a ranking of recorded counts.",
     [u"50,159", u"283 children", u"35 of 37", u"day-7"], S2_NEW),
    ('hub zero-dose card', u"NID Dec-2026 recorded zero dose is available - 50,159",
     u"so 50,159 is a floor; digitized and validated returns are awaited",
     [u"50,159", u"283 children", u"30 UCs", u"campaign Day 7"], S3_NEW),
    ('decZdNote status', u"NDZD.label+' is in progress. Recorded zero dose is cumulative", None, None,
     u"NDZD.label+' is read past its " + PLAN + u" plan and its returns are still arriving. Recorded "
     u"zero dose is cumulative"),
    ('decZdNote covered', u"+NDZD.asof+'), read '+NDZD.read+' from the IDIMS district",
     u"not-covered count or district ranking is taken from it.'",
     [u"283 children", u"30 UCs", u"2 of 37 districts"], S4_NEW),
    ('syncpn note', u"December is recorded-only here: its 18-Dec covered column sits",
     u"is not comparable with the closed rounds in this table.'", [u"18-Dec", u"day-7"], S5_NEW),
    ('ad1 chart subtitle', u"\\u00b7 Dec-26 recorded only, 18-Dec summary export", None, None,
     u"\\u00b7 Dec-26 recorded only, 20-Dec summary export"),
    ('ad1 chart caption', u"the recorded bar is that round\\u2019s own 18-Dec-2026 district",
     u"which is not a measured nil.", [u"18-Dec-2026", u"2 of 37 districts"], S8_NEW),
    ('ad3 chart caption', u"NID Dec 2026 is read recorded-only from that round\\u2019s own district",
     u"and shows a dash.", [u"18-Dec-2026", u"2 of 37 districts"], S9_NEW),
    ('covered % tooltip', S10_OLD, None, None, S10_NEW, 2),
    ('zr caption dec date', u"(Nov from 10-Dec-2026, Dec from 18-Dec-2026)", None, None,
     u"(Nov from 10-Dec-2026, Dec from 20-Dec-2026)"),
    ('zr caption covered', u"NID Dec 2026 is recorded-only here: 2 of 37 districts file a covered figure "
                           u"in its export", None, None,
     u"NID Dec 2026 is recorded-only here: " + CD + u" of " + ND + u" districts file a covered figure in "
     u"its " + ASOF + u" export"),
    ('deck recorded/covered note',
     u"plus NID Dec 2026 recorded-only from its own district\u2013UC summary coverage export of "
     u"18-Dec-2026", u"and writes 0 elsewhere", [u"18-Dec-2026", u"2 of 37"], S12_NEW),
    ('register how-to-read',
     u"NID Dec 2026 does not, because 2 of 37 districts file it in the Dec export", None, None,
     u"NID Dec 2026 does not, because " + CD + u" of " + ND + u" districts file it in the Dec export"),
    ('deck Nov-26 caveat', u"NID Dec 2026 has no advance report either: its recorded count comes from that "
                           u"round\\u2019s own district\\u2013UC summary coverage export of 18-Dec-2026",
     u"wherever a district has not filed it.", [u"18-Dec-2026"], S14_NEW),
    ('cdHint gap', u"so it carries 50,159 against the 48,653 filed in this grid", None, None,
     u"so it carries " + T + u" against the " + fm(GRID_TOTAL) + u" filed in this grid, four campaign "
     u"days and three reading days apart"),
]

# ------------------------------------------------------------------ the claims that must not survive
STALE = [
    '50,159 children', '50,159 recorded', '50,159 stands as a floor', '50,159 is a floor',
    '50,159 against', '283 children', '30 UCs', 'campaign Day 7', 'day-7 figure',
    'cumulative campaign day 7', PREV_READ, 'its 18-Dec covered column',
    'Dec-26 recorded only, 18-Dec summary export', 'filed non-zero by 2 of 37 districts',
    '2 of 37 districts file a covered figure', '2 of 37 districts file it in the Dec export',
    '35 of 37', 'coverage export of 18-Dec-2026', 'own 18-Dec-2026 district',
    'in its 18-Dec-2026 export', 'is in progress. Recorded zero dose',
    OLD_FILE_UC, OLD_FILE_DIST,
]

WANT_TOTAL = 8     # five sites name the recorded total; #adHint and the hub card name it twice each
WANT_COV = 5       # #adHint, round hint, hub card, decZdNote, ADV src
WANT_CUC = 4       # #adHint, hub card, decZdNote, ADV src
WANT_CDIST = 11    # the covered-district split, everywhere the covered column is described
WANT_READ = 5      # NDZD const, ADV src, #adHint, round hint, hub card
WANT_2OF37 = 1     # the NDCOV day-5 payload string: a different register, and it stays put


def span_of(s, a, b, must, label, cnt=1):
    """Resolve (start, end) to the exact installed literal, asserting the figures it is meant to carry."""
    assert s.count(a) == cnt, '%s: start marker found %d times, expected %d' % (label, s.count(a), cnt)
    if b is None:
        return a
    i = s.index(a)
    j = s.index(b, i)
    out = s[i:j + len(b)]
    assert out.count(a) == 1 and out.count(b) == 1, '%s: the span is not the sentence it names' % label
    for m in must:
        assert m in out, '%s: the installed span no longer carries %r' % (label, m)
    return out


def pure_crlf(text):
    assert CRLF in text
    remainder = text.replace(CRLF, '')
    assert '\r' not in remainder and '\n' not in remainder, 'Not pure CRLF'


def put(s, name, payload):
    i, e = dashpatch.payload_span(s, name)
    text = DUMPS(payload)
    assert '\n' not in text and '\r' not in text
    return s[:i] + text + s[e:]


def one(s, old, new, label, cnt=1):
    n = s.count(old)
    assert n == cnt, '%s: anchor found %d times, expected %d' % (label, n, cnt)
    assert new not in s, label + ': the replacement already exists'
    return s.replace(old, new)


def landed(t):
    """Re-parse the assembled bytes and prove every zero-dose surface against the installed payloads."""
    nz = json.loads(dashpatch.get_payload(t, 'NDZD'))
    adv = json.loads(dashpatch.get_payload(t, 'ADV'))
    cd = json.loads(dashpatch.get_payload(t, 'CDLIVE'))
    nd = json.loads(dashpatch.get_payload(t, 'NDCOV'))
    assert nz['read'] == READ and nz['asof'] == ASOF and nz['day'] == DAY, (nz['read'], nz['asof'])
    assert nz['label'] == 'NID Dec 2026'
    rows = nz['r']
    assert len(rows) == NUCS and all(len(x) == 4 for x in rows)
    assert (sum(x[1] for x in rows), sum(x[3] for x in rows)) == (TOTAL, COVERED)
    assert sum(1 for x in rows if x[1]) == FIL
    assert sum(1 for x in rows if not x[1]) == ZEROES
    assert len({x[2] for x in rows}) == NUCS and len({x[0] for x in rows}) == NUCS
    assert not [x for x in rows if x[3] > x[1]], 'covered above recorded in a UC row'
    assert not [x for x in rows if x[3] and not x[1]], 'a UC filed covered without filing recorded'
    assert all(isinstance(b[2], str) and len(b[2]) == 8 and b[2].isdigit() for b in rows)
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, ci
    arows = adv['r'][ci[0]]
    assert [a[0] for a in arows] == [b[0] for b in rows], 'ADV/NDZD ordinals differ'
    assert [(a[1] or 0) for a in arows] == [b[1] for b in rows], 'ADV row differs from NDZD'
    assert not [a for a in arows if a[2] is not None], 'ADV covered was installed against the design'
    assert sum(a[1] or 0 for a in arows) == TOTAL
    assert adv['asof'] == ISO_NEW_ASOF, adv['asof']
    sm = adv['sm'].get('NID Dec 2026')
    assert sm and sm['d'] == ISO_NEW_ASOF and sm['n'] == NUCS and sm['f'] == FILE_UC, sm
    assert adv['sm']['SNID Nov 2026']['d'] == '2026-12-10', 'the Nov round moved'
    for frag in (READ, FILE_UC, FILE_DIST, T, C, CU, fm(GRID_TOTAL), DOWN_CODE):
        assert frag in adv['src'], 'ADV src lost ' + frag
    # the previous total is not a figure this round's provenance line carries any more, and '50,159' is
    # counted nowhere file-wide: _probe_1218.py found it 15 times inside unrelated digit arrays.
    assert P not in adv['src'], 'ADV src still names the 18-Dec recorded total'

    dist, zbyd, tehs = {}, {}, {}
    for x in rows:
        uu = adv['u'][x[0]]
        d, te = adv['ds'][uu[0]], uu[1]
        g = dist.setdefault(NK(d), {'rep': 0, 'cov': 0, 'z': 0, 'cu': 0})
        g['rep'] += x[1]
        g['cov'] += x[3]
        g['z'] += 1 if not x[1] else 0
        g['cu'] += 1 if x[3] else 0
        k = NK(d) + '~' + NK(te)
        h = tehs.setdefault(k, [0, 0])
        h[0] += 1
        h[1] += 1 if not x[1] else 0
        if not x[1]:
            zbyd[NK(d)] = zbyd.get(NK(d), 0) + 1
    assert len(dist) == NDISTS
    assert sum(g['rep'] for g in dist.values()) == TOTAL
    assert sum(g['cov'] for g in dist.values()) == COVERED
    assert sum(g['z'] for g in dist.values()) == ZEROES
    order = sorted(((g['cov'], k) for k, g in dist.items() if g['cov']), key=lambda x: (-x[0], x[1]))
    assert [k for _, k in order] == ['DIRLOWER', 'HANGU', 'KURRAM'], order
    assert [v for v, _ in order] == [412, 194, 89], order
    assert sum(g['cu'] for g in dist.values()) == COV_UC
    assert dist['DIRLOWER']['cu'] == 36 and dist['HANGU']['cu'] == 19 and dist['KURRAM']['cu'] == 11
    assert len([k for k in dist if not dist[k]['cov']]) == NDISTS - COV_DIST
    assert len(zbyd) == ZERO_DIST and sorted(zbyd.values(), reverse=True)[:2] == [49, 32]
    assert zbyd['BANNU'] + zbyd['LAKKIMRWT'] == ZERO_BACK
    allz = [k for k, v in tehs.items() if v[0] == v[1]]
    assert len(allz) == ZERO_TEHS and sorted((tehs[k][0] for k in allz), reverse=True) == [23, 11, 11, 5, 1]

    # the older grid stands untouched, so the split-vintage prose names two real reads
    keys = list(cd['k'])
    assert cd['read'] == ISO_OLD_READ and cd['day'] == 5 and cd['asof'] == '2026-12-16'
    assert sum(r[keys.index('zd')] for r in cd['r']) == GRID_TOTAL, 'the day grid moved'
    assert nd['read'] == ISO_OLD_READ and nd['day'] == 5

    for phrase in (T + ' children, from the district', T + ' children from the district',
                   T + ' children read ' + READ, C + ' children, filed non-zero by ' + CU,
                   C + ' children filed non-zero by ' + CU, C + ' children is deliberately left out',
                   'carrying ' + fm(GRID_TOTAL), 'so it carries ' + T + ' against the',
                   G + '-child increase coming from Dir Lower',
                   G + '-child increase since the 18-Dec read',
                   T + ' recorded across ' + F + ' filing UCs',
                   'the same ' + fm(ZEROES) + ' rows the 18-Dec read carried',
                   DT + ' -> ' + DZ, 'campaign Day ' + str(DAY) + ', two days past the ' + PLAN,
                   'its covered column gained a third filing district',
                   'read past its ' + PLAN + ' plan and its returns are still arriving'):
        assert phrase in t, 'a prose figure has no anchor: ' + phrase
    for site in SITES:
        new, cnt = site[4], (site[5] if len(site) > 5 else 1)
        assert t.count(new) == cnt, 'edit landed %d times, expected %d: %s' % (t.count(new), cnt, site[0])
    for phrase in STALE:
        assert phrase not in t, 'a superseded claim survived: ' + phrase
    assert t.count(C + ' children') == WANT_COV, t.count(C + ' children')
    assert t.count(CU + ' UCs') == WANT_CUC, t.count(CU + ' UCs')
    # a bare substring count would be off by one: L1611's SNID May-26 caveat reads "ran in 23 of 37
    # districts", which contains this phrase, so the split is counted only where a digit does not precede it.
    assert len(re.findall(r'(?<![0-9])' + CD + ' of ' + ND + ' districts', t)) == WANT_CDIST, \
        len(re.findall(r'(?<![0-9])' + CD + ' of ' + ND + ' districts', t))
    assert t.count('2 of 37 districts') == WANT_2OF37, t.count('2 of 37 districts')
    assert t.count(READ) == WANT_READ, t.count(READ)
    assert t.count(fm(ZEROES) + ' of the ' + fm(NUCS) + ' UC rows read 0') == 2
    assert t.count(fm(ZEROES) + ' of ' + fm(NUCS) + ' rows read 0') == 1
    assert t.count(OLD_FILE_UC) == 0 and t.count(OLD_FILE_DIST) == 0, 'a 18-Dec file name survived'
    return ci[0]


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original, size0 = s, len(s)
    keys = (READ, T, C + ' children', CU + ' UCs', '2 of 37 districts', '3 of 37 districts',
            OLD_FILE_UC, P + ' children', fm(PREV_COV) + ' children', '18-Dec-2026')
    pre = dict((k, s.count(k)) for k in keys)
    assert not pre[READ] and not pre[C + ' children'] and not pre[CU + ' UCs']
    assert pre[OLD_FILE_UC] == 2, 'the 18-Dec file name is not where the last round left it'
    assert pre[P + ' children'] == 3 and pre[fm(PREV_COV) + ' children'] == 5, pre
    assert pre['2 of 37 districts'] == 12, pre

    z = json.loads(io.open(CAPTURE, encoding='utf-8').read())
    assert z['read'] == READ and z['asof'] == ASOF and z['date'] == ISO_NEW_ASOF
    assert z['files'] == {'district': FILE_DIST[:-4], 'UC': FILE_UC[:-4]}, z['files']
    assert z['totals'] == {'HH Target': 6320085, 'Total UCs': NUCS, 'HH Vaccinated': 5895194,
                           'Reported': TOTAL, 'Covered': COVERED}, z['totals']
    assert z['prev_total'] == PREV_TOTAL and z['prev_covered'] == PREV_COV
    assert z['nd_read'] == PREV_READ and z['cd_read'] == ISO_OLD_READ
    assert len(z['rows']) == NUCS and sum(r[1] for r in z['rows']) == TOTAL
    assert sum(r[3] for r in z['rows']) == COVERED
    assert len(z['moved_rep']) == MOVED_REP and len(z['moved_cov']) == MOVED_COV
    assert sum(1 for m in z['moved_rep'] if m[2] < m[1]) == DOWN
    assert [m for m in z['moved_rep'] if m[2] < m[1]] == [[DOWN_CODE, DOWN_A, DOWN_B]]
    assert not [m for m in z['moved_cov'] if m[2] < m[1]], 'a covered figure was withdrawn'
    assert sorted(z['zeros_now']) == sorted(z['zeros_prev']) and len(z['zeros_now']) == ZEROES
    print('capture %s: recorded %s (was %s, +%s), covered %s in %s UCs / %s districts, %s of %s UCs filed'
          % (READ, T, P, fm(TOTAL - PREV_TOTAL), C, COV_UC, COV_DIST, F, fm(NUCS)))

    # ---- NDZD ------------------------------------------------------------------
    nz = json.loads(dashpatch.get_payload(s, 'NDZD'))
    old_nz = copy.deepcopy(nz)
    assert nz['read'] == PREV_READ and nz['asof'] == PREV_ASOF and nz['day'] == PREV_DAY, nz['read']
    assert len(nz['r']) == NUCS and all(len(x) == 4 for x in nz['r']), 'NDZD shape is not the 18-Dec one'
    assert sum(x[1] for x in nz['r']) == PREV_TOTAL, sum(x[1] for x in nz['r'])
    assert sum(x[3] for x in nz['r']) == PREV_COV
    assert [x[0] for x in nz['r']] == [r[0] for r in z['rows']], 'register row order moved'
    assert [x[2] for x in nz['r']] == [r[2] for r in z['rows']], 'register UC codes moved'
    rows = [[r[0], r[1], r[2], r[3]] for r in z['rows']]
    rep_moved = [(a[2], a[1], b[1]) for a, b in zip(nz['r'], rows) if a[1] != b[1]]
    cov_moved = [(a[2], a[3], b[3]) for a, b in zip(nz['r'], rows) if a[3] != b[3]]
    assert len(rep_moved) == MOVED_REP and len(cov_moved) == MOVED_COV
    assert [m for m in rep_moved if m[2] < m[1]] == [(DOWN_CODE, DOWN_A, DOWN_B)]
    assert not [m for m in cov_moved if m[2] < m[1]]
    nz.update(r=rows, read=READ, asof=ASOF, day=DAY)
    assert set(nz) == set(old_nz), sorted(set(nz) ^ set(old_nz))
    assert nz['label'] == old_nz['label']
    s = put(s, 'NDZD', nz)
    print('NDZD    %d rows: recorded %s -> %s, covered %s -> %s, campaign day %d -> %d'
          % (NUCS, P, T, fm(PREV_COV), C, PREV_DAY, DAY))
    for code, a, b in sorted(rep_moved, key=lambda m: -abs(m[2] - m[1]))[:5]:
        print('   %s %+d (%d -> %d)' % (code, b - a, a, b))
    for code, a, b in rep_moved:
        if b < a:
            print('   restated downward: %s %d -> %d' % (code, a, b))

    # ---- ADV -------------------------------------------------------------------
    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026'][0]
    arows = adv['r'][ci]
    assert sum(a[1] or 0 for a in arows) == PREV_TOTAL, 'ADV already moved'
    assert not [a for a in arows if a[2] is not None], 'ADV already carries covered'
    assert [a[0] for a in arows] == [x[0] for x in rows], 'ADV ordinals differ from NDZD'
    adv['r'][ci] = [[a[0], b[1], None] for a, b in zip(arows, rows)]
    assert sum(x[1] for x in adv['r'][ci]) == TOTAL
    assert not [x for x in adv['r'][ci] if x[2] is not None], 'invented a covered value'
    assert adv['asof'] == ISO_OLD_ASOF, adv['asof']
    assert adv['sm']['NID Dec 2026']['f'] == OLD_FILE_UC, 'the round is not on the 18-Dec file'
    adv['asof'] = ISO_NEW_ASOF
    adv['sm']['NID Dec 2026'] = {'f': FILE_UC, 'd': ISO_NEW_ASOF, 'n': NUCS}
    assert adv['src'].count(SRC_HEAD) == 1, 'ADV src head anchor'
    assert adv['src'].endswith('digitization and validation returns awaited')
    adv['src'] = adv['src'][:adv['src'].index(SRC_HEAD)] + SRC_NEW
    assert adv['src'].count(FILE_UC) == 1 and adv['src'].count(FILE_DIST) == 1
    s = put(s, 'ADV', adv)
    print('ADV     r[%d] re-based on NDZD (%s recorded, covered stays null), asof %s -> %s, sm -> %s'
          % (ci, T, ISO_OLD_ASOF, ISO_NEW_ASOF, FILE_UC))

    # ---- JS + prose -------------------------------------------------------------
    for site in SITES:
        label, a_, b_, must, new = site[0], site[1], site[2], site[3], site[4]
        cnt = site[5] if len(site) > 5 else 1
        old = span_of(s, a_, b_, must or [], label, cnt)
        s = one(s, old, new, label, cnt)
        print('  edit  %-26s ok%s' % (label, '' if cnt == 1 else '  x%d' % cnt))

    pure_crlf(s)
    assert s != original
    assert landed(s) == ci
    assert s.count(T) == pre[T] + WANT_TOTAL, (s.count(T), pre[T])
    assert s.count('18-Dec-2026') == 1, 'only the page stamp should still read 18-Dec'
    print('\ncdelta: file %d -> %d chars (%+d)' % (size0, len(s), len(s) - size0))
    if not apply:
        print('DRY RUN, nothing written')
        return 0
    bak = os.path.join(HERE, '_bak_index_before_ndzd1220.html')
    assert not os.path.exists(bak), 'a backup exists for another pre-patch state: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    landed(check)
    print('wrote %s (backup %s, re-parsed from disk)' % (INDEX, os.path.basename(bak)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
