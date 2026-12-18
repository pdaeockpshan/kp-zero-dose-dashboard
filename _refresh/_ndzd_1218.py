# -*- coding: utf-8 -*-
"""Install the 18-Dec-2026 NID Dec-26 summary coverage read (recorded 50,159, covered 283) into the master.

Owner's instruction of 18-Dec: "kindly check the summary sheets downloaded in c:/downloads for zero dose
reported and covered for NID DEC-2026".  _ndzd_capture_1218.py parses the two exports, joins them to the
installed register and writes _cap/dec18sum_1218.json; this script only installs that capture, and refuses
to write unless the assembled page still agrees with it.

What moves:

  NDZD   1,402 UC rows re-cut at the new read, with covered APPENDED as element 3 - never substituted for
         the UC code at element 2, because SECTIONS joins the UC Register on r[2].
  ADV    r[43] recorded column re-based on NDZD, asof 2026-12-16 -> 2026-12-18, and the round registered in
         ADV.sm so no view can attribute it to an IDIMS advance report.
  JS     decZdRows/decZdSum carry covered; decZdNote/hzdStrip/decZdPanel/syncpn render it; the deck's
         ADV.sm sentences stop claiming covered for a round whose covered column is not installed.
  PROSE  #adHint, the round-by-round hint, the hub blurb, cdHint, ADV.src, and the three strings that read
         ADV.asof as an advance-report export date.

What deliberately does NOT move: CDLIVE, NDCOV and CQ stay on the 17-Dec 19:55 control-room read at
campaign Day 5 (48,653 recorded).  This patch therefore re-opens a split vintage on purpose - the summary
coverage export has no campaign-day dimension, so it cannot refresh the day grid, and a newer UC-grain
recorded total now sits above the day-attributed one.  Every sentence that used to say "one read feeds
both, so both carry the same total" is rewritten to name both files and both dates, and the stale-phrase
gate below fails the write if any survivor is left.

ADV.r[43] covered stays null, and no covered share, not-covered count or district ranking is derived from
the 283 anywhere.  The export writes an explicit 0 in the covered column for the districts that have not
filed it, so 0 is not a measured nil; the figure is shown where the campaign's own register is read (hub
strip, Synergy status panel, decZdNote) and kept out of the round-comparison views, where an in-progress
0.6% would rank against closed rounds at 63% and 96%.

Run with --apply to write; without it the report is printed and nothing is saved.  The owner's words for
this round named sources to check, not a publish, so push_master.py, git and Pages stay out of scope and
the master holds alone.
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
CAPTURE = os.path.join(CAP, 'dec18sum_1218.json')
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

CRLF = '\r\n'
DASH = '\u2013'
MDASH = '\u2014'
MID = '\u00b7'
DUMPS = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731
NK = lambda x: re.sub(r'[^A-Z0-9]+', '', str(x).upper())  # noqa: E731
fm = lambda n: format(n, ',')  # noqa: E731

FILE_UC = 'summary_NID DEC 26_2026-12-18_064055.xls'
FILE_DIST = 'summary_NID DEC 26_2026-12-18_064048.xls'
READ = '18-Dec-2026 18:41-18:42 PKT'
ASOF = '18-Dec-2026'
DAY = 7
TOTAL, COVERED = 50159, 283
COV_UC, COV_DIST, NUCS, NDISTS, FIL = 30, 2, 1402, 37, 1301
MOVED, DOWN = 456, 2
PREV_TOTAL, PREV_READ = 48653, '17-Dec-2026 19:55 PKT'
PREV_ASOF, PREV_DAY = '16-Dec-2026', 5
ISO_OLD_READ = '2026-12-17 19:55 PKT'
ISO_OLD_ASOF, ISO_NEW_ASOF = '2026-12-16', '2026-12-18'
CAMP = 'DEC-26-1'
T, C, P = fm(TOTAL), fm(COVERED), fm(PREV_TOTAL)
F, CU, CD, ND = fm(FIL), fm(COV_UC), str(COV_DIST), fm(NDISTS)

# ------------------------------------------------------------------ the edit list, literal to the byte
# (raw triple-quoted: the JS is single-quoted and carries both quote types, and 30622 carries \uXXXX escapes)

ROWS_OLD = r"""function decZdRows(){return NDZD.r.map(x=>{const u=ADV.u[x[0]];return {d:ADV.ds[u[0]],dv:ADV.dv[u[0]],t:u[1],u:u[2],c:x[2],rD:x[1],cD:null};});}"""
ROWS_NEW = r"""function decZdRows(){return NDZD.r.map(x=>{const u=ADV.u[x[0]];return {d:ADV.ds[u[0]],dv:ADV.dv[u[0]],t:u[1],u:u[2],c:x[2],rD:x[1],cD:x[3]};});}"""

SUM_OLD = r"""function decZdSum(){const rows=decZdRows().filter(matchG);return {rows,rep:rows.reduce((n,r)=>n+r.rD,0),n:rows.length,dists:new Set(rows.map(r=>r.d)).size};}"""
SUM_NEW = r"""function decZdSum(){const rows=decZdRows().filter(matchG),cv=rows.filter(r=>r.cD);return {rows,rep:rows.reduce((n,r)=>n+r.rD,0),n:rows.length,fil:rows.filter(r=>r.rD).length,cov:cv.reduce((n,r)=>n+r.cD,0),covUc:cv.length,covD:new Set(cv.map(r=>r.d)).size,dists:new Set(rows.map(r=>r.d)).size};}"""

NOTE_OLD = r"""function decZdNote(){return NDZD.label+' is in progress. Recorded zero dose is cumulative through campaign Day '+NDZD.day+' ('+NDZD.asof+'), read '+NDZD.read+' from the IDIMS district–UC daily control-room export; the register and the day-attributed coverage columns come from that one read, so both totals are the same figure. Covered, digitized and validated returns are awaited; no uncovered count, coverage rate or performance ranking is inferred.';}"""
NOTE_NEW = r"""function decZdNote(){return NDZD.label+' is in progress. Recorded zero dose is cumulative through campaign Day '+NDZD.day+' ('+NDZD.asof+'), read '+NDZD.read+' from the IDIMS district–UC summary coverage export, joined to the UC roster by UC code. That export carries a covered column too: 283 children, filed non-zero by 30 UCs in 2 of 37 districts, and written as 0 wherever a district has not filed it - so a zero is not a measured nil, and no covered share, not-covered count or district ranking is taken from it. The day-attributed coverage grid on the Campaigns tab is a separate, older read: the IDIMS district–UC daily control-room export of 2026-12-17 19:55 PKT, campaign Day 5 (16-Dec), carrying 48,653 recorded. Digitized and validated returns are awaited.';}"""

STRIP1_OLD = r""" ['Zero dose recorded',x.n?fmt(x.rep):'–',NDZD.label+' · '+fmt(x.n)+' reporting UCs · '+fmt(x.dists)+' districts'],"""
STRIP1_NEW = r""" ['Zero dose recorded',x.n?fmt(x.rep):'–',NDZD.label+' · campaign Day '+NDZD.day+' · '+fmt(x.fil)+' of '+fmt(x.n)+' UCs filed · '+fmt(x.dists)+' districts'],"""

STRIP2_OLD = r""" ['ZD children covered','–','return awaited','#0f766e'],['Not covered','–','cannot infer without covered return','#b91c1c'],"""
STRIP2_NEW = r""" ['ZD children covered',x.covD?fmt(x.cov):'–',x.covD?('same read · '+fmt(x.covUc)+' UCs in '+fmt(x.covD)+' of '+fmt(x.dists)+' districts · a district that has not filed writes 0'):'no district in this scope has filed a covered figure','#0f766e'],['Not covered','–','not inferable while an unfiled covered column reads 0','#b91c1c'],"""

PANEL_OLD = r""" box.textContent=NDZD.label+' — '+(x.n?fmt(x.rep)+' recorded in '+fmt(x.n)+' reporting UCs across '+fmt(x.dists)+' districts in the selected scope. ':'No recorded return in the selected scope. ')+decZdNote()"""
PANEL_NEW = r""" box.textContent=NDZD.label+' — '+(x.n?fmt(x.rep)+' recorded in '+fmt(x.fil)+' of '+fmt(x.n)+' UCs across '+fmt(x.dists)+' districts in the selected scope'+(x.covD?', '+fmt(x.cov)+' covered in '+fmt(x.covUc)+' UCs across '+fmt(x.covD)+' districts (an unfiled district writes 0, so this is not a share)':', no covered figure filed in this scope')+'. ':'No recorded return in the selected scope. ')+decZdNote()"""

SYNC_OLD = r""" December is recorded-only; all outcome returns are awaited."""
SYNC_NEW = r""" December is recorded-only here: its 18-Dec covered column sits in the campaign\u2019s own register, the export writes 0 wherever a district has not filed it, and a day-7 figure is not comparable with the closed rounds in this table."""

ADHINT_OLD = r"""NID Dec-2026 is recorded-only, cumulative through campaign Day 5 (16-Dec), from the IDIMS district–UC daily control-room export read 17-Dec-2026 19:55 PKT; that one read feeds both the UC-wise register and the day-attributed coverage grid, so they carry one recorded total (48,653); covered, digitized and validated returns are awaited."""
ADHINT_NEW = r"""NID Dec-2026 recorded zero dose is 50,159 children through campaign Day 7 (18-Dec), from the district–UC summary coverage export read 18-Dec-2026 18:41-18:42 PKT and joined to the UC roster by UC code. That export carries a covered column as well - 283 children, filed non-zero by 30 UCs in 2 of 37 districts and written as 0 wherever a district has not filed it - so it stays blank on this page, where rounds are ranked against each other, and is shown in the campaign's own register instead; no covered share or not-covered count is taken from it. The day-attributed coverage grid on the Campaigns tab is a separate, older read: the IDIMS district–UC daily control-room export of 2026-12-17 19:55 PKT, cumulative through campaign Day 5 and carrying 48,653 recorded. Digitized and validated returns are awaited."""

HINT_OLD = r"""NID Dec-2026 is recorded-only from the IDIMS district–UC daily control-room export, through campaign Day 5 (16-Dec), read 17-Dec-2026 19:55 PKT; the UC-wise register and the day-attributed coverage grid come from that same read, so their recorded totals agree; its outcome returns are awaited."""
HINT_NEW = r"""NID Dec-2026 recorded zero dose here is 50,159 children from the district–UC summary coverage export read 18-Dec-2026 18:41-18:42 PKT, cumulative through campaign Day 7 (18-Dec). Its covered column of 283 children is deliberately left out of this table: 35 of 37 districts write 0 rather than leaving it blank, and a day-7 figure would rank against closed rounds. The day-attributed coverage grid on the Campaigns tab is the older IDIMS daily control-room read of 2026-12-17 19:55 PKT through campaign Day 5, carrying 48,653 recorded, so the two recorded figures are two reads of one campaign and each view names its own; digitization and validation returns are awaited."""

HUB_OLD = r"""NID Dec-2026 recorded zero dose is available; covered, digitized and validated returns are awaited."""
HUB_NEW = r"""NID Dec-2026 recorded zero dose is available - 50,159 children through campaign Day 7, read 18-Dec-2026 18:41-18:42 PKT - and its covered column has only just opened: 283 children filed non-zero by 30 UCs in 2 of 37 districts, with 0 written wherever a district has not filed, so no covered share or not-covered count is drawn from it; digitized and validated returns are awaited."""

CDHINT_OLD = r"""recorded zero dose: the same export summed per UC, read <b>'+NDZD.read+'</b>."""
CDHINT_NEW = r"""recorded zero dose on the zero-dose pages comes from a newer file - the district–UC summary coverage export read <b>'+NDZD.read+'</b>, cumulative through campaign Day '+NDZD.day+' - so it carries 50,159 against the 48,653 filed in this grid."""

ADNOTE_OLD = r"""' \u00b7 export '+ADV.asof+(nvz?"""
ADNOTE_NEW = r"""' \u00b7 register as of '+ADV.asof+(nvz?"""

DECKNOTE_OLD = r"""['Recorded / covered','IDIMS advance reports 2022 to SNID Sept 2026 (export '+ADV.asof+'), plus SNID Nov 2026 from its own UC-wise summary coverage export of 10-Dec-2026, recorded and covered at UC grain (self-reported for the round, not yet confirmed by a later round). Covered means vaccinated during the same round, and the covered share uses only the rounds that report covered.']"""
DECKNOTE_NEW = r"""['Recorded / covered','IDIMS advance reports 2022 to SNID Sept 2026 (newest export 14-Oct-2026), plus SNID Nov 2026 from its own UC-wise summary coverage export of 10-Dec-2026, recorded and covered at UC grain (self-reported for the round, not yet confirmed by a later round), plus NID Dec 2026 recorded-only from its own district–UC summary coverage export of 18-Dec-2026 - that round\u2019s covered column is filed non-zero by 2 of 37 districts and writes 0 elsewhere, so it is held in the campaign register and never ranked here. Covered means vaccinated during the same round, and the covered share uses only the rounds that report covered.']"""

SRCFOOT_OLD = r"""'Sources: IDIMS advance reports (export '+ADV.asof+'), the Sept-26 linelist-vs-IDIMS exercise"""
SRCFOOT_NEW = r"""'Sources: IDIMS advance reports and the UC-wise summary coverage exports (register as of '+ADV.asof+'), the Sept-26 linelist-vs-IDIMS exercise"""

SM717_OLD = r""" if(rr.adv>=0&&ADV.sm&&ADV.sm[camp])src.push('Recorded and covered: the UC-wise summary coverage export for '+camp+' of '+ADV.sm[camp].d+', self-reported for the round and not yet confirmed by a later round.');"""
SM717_NEW = r""" if(rr.adv>=0&&ADV.sm&&ADV.sm[camp]){var smCov=!!ADV.r[rr.adv]&&ADV.r[rr.adv].some(function(a){return a[2]!=null;});src.push('Recorded'+(smCov?' and covered':' only')+': the UC-wise summary coverage export for '+camp+' of '+ADV.sm[camp].d+(smCov?', self-reported for the round and not yet confirmed by a later round.':': whose covered column is not installed as a round figure, because the export writes 0 wherever a district has not filed it'));}"""

S718_OLD = r""" else if(rr.adv>=0)src.push('Recorded and covered: IDIMS advance report for '+camp+(ADV.asof?' (export '+ADV.asof+')':'')+'.');"""
S718_NEW = r""" else if(rr.adv>=0)src.push('Recorded and covered: IDIMS advance report for '+camp+'.');"""

N857_OLD = r"""'UC-wise summary coverage export for this round ('+ADV.sm[camp].d+'): recorded and covered at UC grain, self-reported for the round and not yet confirmed by a later round.':"""
N857_NEW = r"""'UC-wise summary coverage export for this round ('+ADV.sm[camp].d+'): recorded'+(rr.uc&&rr.uc.some(function(x){return x.cov!=null;})?' and covered at UC grain, self-reported for the round and not yet confirmed by a later round.':'. The covered column of that export is not installed for this round, because a zero and an unfiled column cannot be told apart in it.'):"""

# ---- the round-comparison surfaces that name a source per round -------------------------------------
# Installing Dec-26 recorded at UC grain makes six more sentences false: each one either calls the
# Dec-26 count an IDIMS advance report or lists Nov-26 as the only summary-sourced exception.  They are
# patched here because they read off ADV, not NDZD, so no payload edit would reach them.

ADV1_OLD = r"""subtitle:{text:'IDIMS advance reports \u00b7 click a campaign to open it \u00b7 selected campaigns in full colour'+(nvz?' \u00b7 Nov-26 pair at UC grain':'')"""
ADV1_NEW = r"""subtitle:{text:'IDIMS advance reports and UC-grain summary coverage exports \u00b7 click a campaign to open it \u00b7 selected campaigns in full colour'+(nvz?' \u00b7 Nov-26 pair at UC grain':'')+(ADV.sm&&ADV.sm['NID Dec 2026']?' \u00b7 Dec-26 recorded only, 18-Dec summary export':'')"""

ADV2_OLD = r"""+(nvz?(' For SNID Nov 26, both bars come from the 10-Dec-2026 UC-wise summary coverage export ('+fmt(nvz.cov)+' covered of '+fmt(nvz.rep)+' recorded).'):'');"""
ADV2_NEW = r"""+(nvz?(' For SNID Nov 26, both bars come from the 10-Dec-2026 UC-wise summary coverage export ('+fmt(nvz.cov)+' covered of '+fmt(nvz.rep)+' recorded).'):'')+(ADV.sm&&ADV.sm['NID Dec 2026']?' For NID Dec 2026 the recorded bar is that round\u2019s own 18-Dec-2026 district\u2013UC summary coverage export and its covered bar is empty by design: 2 of 37 districts file a covered figure there and the rest write 0, which is not a measured nil.':'');"""

CAP3_OLD = r"""SNID Nov 2026 is read at UC grain from that round\u2019s own UC-wise summary coverage export of 10-Dec-2026, recorded and covered alike — self-reported for the round, not yet confirmed by a later round. '"""
CAP3_NEW = r"""SNID Nov 2026 is read at UC grain from that round\u2019s own UC-wise summary coverage export of 10-Dec-2026, recorded and covered alike — self-reported for the round, not yet confirmed by a later round. NID Dec 2026 is read recorded-only from that round\u2019s own district\u2013UC summary coverage export of 18-Dec-2026; its covered column is filed non-zero by 2 of 37 districts and writes 0 wherever a district has not filed it, so it is not installed as a round figure and shows a dash. '"""

CPT_OLD = r"""SNID Nov 2026 reports covered at UC grain from the 10-Dec-2026 summary coverage export, self-reported for the round'"""
CPT_NEW = r"""SNID Nov 2026 reports covered at UC grain from the 10-Dec-2026 summary coverage export, self-reported for the round; NID Dec 2026 shows a dash because 2 of 37 districts file a covered figure in its 18-Dec-2026 export and the rest write 0'"""

ZRCAP_OLD = r"""Recorded and covered come from the IDIMS advance reports (2022 to SNID Sept 2026) plus, for SNID Nov 2026, that round\u2019s own UC-wise summary coverage export of 10-Dec-2026. Covered means vaccinated during that same round; SNID Nov 2026 now reports it at UC grain, self-reported for the round and not yet confirmed by a later round, and the covered share is taken over the rounds that report covered."""
ZRCAP_NEW = r"""Recorded and covered come from the IDIMS advance reports (2022 to SNID Sept 2026) plus, for SNID Nov 2026 and NID Dec 2026, each round\u2019s own summary coverage export (Nov from 10-Dec-2026, Dec from 18-Dec-2026). Covered means vaccinated during that same round; SNID Nov 2026 reports it at UC grain, self-reported for the round and not yet confirmed by a later round, and the covered share is taken over the rounds that report covered. NID Dec 2026 is recorded-only here: 2 of 37 districts file a covered figure in its export and the rest write 0, so that column stays in the campaign register instead of becoming a round figure."""

REG_OLD = r"""except SNID Nov 2026, whose count comes from that round\u2019s own UC-wise summary coverage export. All '+ROWS.filter(function(r){return r.adv>=0;}).length+' rounds from SNID Jan-22 to SNID Nov 2026 carry a recorded figure, and SNID Nov 2026 does not yet carry a covered one."""
REG_NEW = r"""except SNID Nov 2026 and NID Dec 2026, whose counts come from each round\u2019s own summary coverage export. All '+ROWS.filter(function(r){return r.adv>=0;}).length+' rounds from SNID Jan-22 to NID Dec-26 carry a recorded figure; SNID Nov 2026 carries a covered one at UC grain and NID Dec 2026 does not, because 2 of 37 districts file it in the Dec export and the rest write 0."""

DECK66_OLD = r"""SNID Nov 2026 has no advance report yet: its recorded and covered counts come from that round\u2019s own UC-wise summary coverage export of 10-Dec-2026, at UC grain, self-reported for the round and not yet confirmed by a later round.'],"""
DECK66_NEW = r"""SNID Nov 2026 has no advance report yet: its recorded and covered counts come from that round\u2019s own UC-wise summary coverage export of 10-Dec-2026, at UC grain, self-reported for the round and not yet confirmed by a later round. NID Dec 2026 has no advance report either: its recorded count comes from that round\u2019s own district\u2013UC summary coverage export of 18-Dec-2026, and its covered column is not installed as a round figure because that export writes 0 wherever a district has not filed it.'],"""

HOW_OLD = r"""['Recorded',rr.adv>=0?'Zero-dose children reported per UC in the IDIMS advance report for '+camp+'. '+fN(ucRep)+' UCs in scope carry a figure."""
HOW_NEW = r"""['Recorded',rr.adv>=0?'Zero-dose children reported per UC in the '+(ADV.sm&&ADV.sm[camp]?'UC-wise summary coverage export':'IDIMS advance report')+' for '+camp+'. '+fN(ucRep)+' UCs in scope carry a figure."""

MAP_OLD = r"""'Recorded and covered both come from the IDIMS advance reports, so the two numbers behind every colour share one denominator."""
MAP_NEW = r"""'Recorded and covered come from one register per round \u2014 the IDIMS advance reports, or that round\u2019s own summary coverage export for SNID Nov 2026 and NID Dec 2026 \u2014 so the two numbers behind every colour share one denominator."""
SRC_OLD = r"""; NID Dec 2026 recorded zero dose: IDIMS district–UC daily control-room export (Export_tbl_controlroom (11).csv, ActivityName NID December 2026) read 17-Dec-2026 19:55 PKT, cumulative campaign day 5 (16-Dec), summed per UC over its filed days; the same read feeds the day-attributed coverage grid, so both carry 48,653; covered, digitization and validation returns awaited"""
SRC_NEW = r"""; NID Dec 2026 recorded zero dose: district–UC summary coverage export (summary_NID DEC 26_2026-12-18_064055.xls at UC grain, cross-checked against the district-grain file summary_NID DEC 26_2026-12-18_064048.xls, joined to the register by UC code) read 18-Dec-2026 18:41-18:42 PKT, cumulative campaign day 7 (18-Dec), 50,159 recorded across 1,301 filing UCs; this column stays recorded-only - the same export's covered column of 283 children is filed non-zero by 30 UCs in 2 of 37 districts and writes 0 wherever a district has not filed it, so it is not installed as a round figure, no covered share is computed here, and it is carried in the campaign's own NDZD register instead; the day-attributed coverage grid on the Campaigns tab is a separate, older read: IDIMS district–UC daily control-room export (Export_tbl_controlroom (11).csv, ActivityName NID December 2026) of 2026-12-17 19:55 PKT through campaign day 5, carrying 48,653; digitization and validation returns awaited"""

EDITS = [
    ('decZdRows', ROWS_OLD, ROWS_NEW),
    ('decZdSum', SUM_OLD, SUM_NEW),
    ('decZdNote', NOTE_OLD, NOTE_NEW),
    ('hzdStrip recorded', STRIP1_OLD, STRIP1_NEW),
    ('hzdStrip covered', STRIP2_OLD, STRIP2_NEW),
    ('decZdPanel', PANEL_OLD, PANEL_NEW),
    ('syncpn note', SYNC_OLD, SYNC_NEW),
    ('#adHint', ADHINT_OLD, ADHINT_NEW),
    ('round hint', HINT_OLD, HINT_NEW),
    ('hub blurb', HUB_OLD, HUB_NEW),
    ('cdHint', CDHINT_OLD, CDHINT_NEW),
    ('adNote', ADNOTE_OLD, ADNOTE_NEW),
    ('deck recorded/covered note', DECKNOTE_OLD, DECKNOTE_NEW),
    ('deck sources footer', SRCFOOT_OLD, SRCFOOT_NEW),
    ('deck sm scope line', SM717_OLD, SM717_NEW),
    ('deck advance scope line', S718_OLD, S718_NEW),
    ('deck round notes row', N857_OLD, N857_NEW),
    ('ad1 chart subtitle', ADV1_OLD, ADV1_NEW),
    ('ad1 chart caption', ADV2_OLD, ADV2_NEW),
    ('ad3 chart caption', CAP3_OLD, CAP3_NEW),
    ('covered % tooltip', CPT_OLD, CPT_NEW, 2),
    ('zero-dose page caption', ZRCAP_OLD, ZRCAP_NEW),
    ('register how-to-read', REG_OLD, REG_NEW),
    ('deck Nov-26 caveat', DECK66_OLD, DECK66_NEW),
    ('round notes Recorded row', HOW_OLD, HOW_NEW),
    ('map slide source line', MAP_OLD, MAP_NEW),
]

# 'so both carry counts only' at L21427 is an unrelated comment in the sync helper, so the stale claim
# is matched with its figure attached, not as a bare phrase.
STALE = ['so both carry ' + P, 'one recorded total (', 'that one read feeds', 'from that same read',
         'the same register and the day-attributed', 'cannot infer without covered return',
         """ December is recorded-only; all outcome""", SRC_OLD[:70],
         # the nine source-naming sentences this round supersedes, matched on the clause that made Dec-26
         # read as an advance-report figure or Nov-26 as the only summary-sourced round.  L10114 carries a
         # literal backslash-u escape in the file, so the pattern is a raw string, not a real middot.
         r"""IDIMS advance reports \u00b7 click a campaign""",
         'Recorded and covered come from the IDIMS advance reports (2022 to SNID Sept 2026) plus, for SNID Nov 2026, that',
         'except SNID Nov 2026, whose count comes',
         'Recorded and covered both come from the IDIMS advance reports',
         "children reported per UC in the IDIMS advance report for '+camp",
         'SNID Jan-22 to SNID Nov 2026 carry a recorded figure']

# expected literal counts in the finished text.  The two campaign totals are NOT counted file-wide:
# _probe_1218.py found "48,653" 7 times and "50,159" 15 times already, inside unrelated digit arrays,
# so only the stamps and the phrases below carry a trustworthy gate.
WANT_READ = 5      # NDZD const, ADV src, #adHint, round hint, hub blurb
WANT_ISO_OLD = 6   # CDLIVE const, NDCOV const, decZdNote, #adHint, round hint, ADV src
WANT_PREV = 1      # CQ.meta only: the day grid's own read stamp
WANT_CARRY = 4     # decZdNote, #adHint, round hint, ADV src each say "carrying 48,653"
WANT_CHILD = 5     # decZdNote, #adHint, round hint, hub blurb, ADV src name the 283 children
WANT_REPORT = 1    # the EPI deck string at L25339, which is not this round's and must survive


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
    """Re-parse the assembled text and prove every zero-dose surface against the installed payloads.

    Read from the finished bytes, not from the dicts this patch holds: the 13:09 round on 17-Dec wrote a
    payload in memory that never landed, and the page contradicted its own source note until it was caught.
    """
    nz = json.loads(dashpatch.get_payload(t, 'NDZD'))
    adv = json.loads(dashpatch.get_payload(t, 'ADV'))
    cd = json.loads(dashpatch.get_payload(t, 'CDLIVE'))
    nd = json.loads(dashpatch.get_payload(t, 'NDCOV'))
    cq = json.loads(dashpatch.get_payload(t, 'CQ'))
    assert nz['read'] == READ and nz['asof'] == ASOF and nz['day'] == DAY, (nz['read'], nz['asof'], nz['day'])
    assert nz['label'] == 'NID Dec 2026'
    rows = nz['r']
    assert len(rows) == NUCS and all(len(x) == 4 for x in rows)
    rep = sum(x[1] for x in rows)
    cov = sum(x[3] for x in rows)
    assert (rep, cov) == (TOTAL, COVERED), (rep, cov)
    assert sum(1 for x in rows if x[1]) == FIL, sum(1 for x in rows if x[1])
    assert len({x[2] for x in rows}) == NUCS, 'a UC code doubled in the register'
    assert len({x[0] for x in rows}) == NUCS, 'a register ordinal doubled'
    assert not [x for x in rows if x[3] > x[1]], 'covered above recorded in a UC row'
    cuv = [x for x in rows if x[3]]
    assert len(cuv) == COV_UC, len(cuv)
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, ci
    arows = adv['r'][ci[0]]
    assert len(arows) == NUCS
    assert [a[0] for a in arows] == [b[0] for b in rows], 'ADV/NDZD ordinals differ'
    # ADV rows are [ordinal, recorded, covered] and carry no UC code: element 2 is this round's covered
    # slot, which stays null by design.  The UC code lives only in NDZD, so its shape is checked there.
    assert all(isinstance(b[2], str) and len(b[2]) == 8 and b[2].isdigit() for b in rows), \
        'a register UC code lost its 8-digit shape'
    assert [(a[1] or 0) for a in arows] == [b[1] for b in rows], 'ADV row differs from NDZD'
    assert not [a for a in arows if a[2] is not None], 'ADV covered was installed against the design'
    assert sum(a[1] or 0 for a in arows) == TOTAL
    assert adv['asof'] == ISO_NEW_ASOF, adv['asof']
    sm = adv['sm'].get('NID Dec 2026')
    assert sm and sm['d'] == ISO_NEW_ASOF and sm['n'] == NUCS and sm['f'] == FILE_UC, sm
    assert adv['sm']['SNID Nov 2026']['d'] == '2026-12-10', 'the Nov round moved'
    assert adv['src'].count(READ) == 1 and T in adv['src'] and P in adv['src'], 'ADV src not re-vintaged'
    # covered UCs, districts, from the ADV geography the register joins through
    dist = {}
    for x in rows:
        d = adv['ds'][adv['u'][x[0]][0]]
        g = dist.setdefault(NK(d), {'rep': 0, 'cov': 0})
        g['rep'] += x[1]
        g['cov'] += x[3]
    assert len(dist) == NDISTS, len(dist)
    assert sum(g['rep'] for g in dist.values()) == TOTAL and sum(g['cov'] for g in dist.values()) == COVERED
    cd_d = [k for k, g in dist.items() if g['cov']]
    assert len(cd_d) == COV_DIST and sorted(cd_d) == ['HANGU', 'KURRAM'], cd_d
    assert sorted((g['cov'] for g in dist.values()), reverse=True)[:2] == [194, 89]
    # the older grid stands untouched, so the split-vintage prose names two real reads
    keys = list(cd['k'])
    assert cd['read'] == ISO_OLD_READ and cd['day'] == PREV_DAY and cd['asof'] == ISO_OLD_ASOF
    assert sum(r[keys.index('zd')] for r in cd['r']) == PREV_TOTAL, 'the day grid moved'
    assert nd['read'] == ISO_OLD_READ and nd['day'] == PREV_DAY
    assert cq['meta'][CAMP]['src']['admin'].endswith(PREV_READ + '; coverage as of 16-Dec-2026, day 5')
    # every literal figure the new prose asserts, re-derived from the payloads
    for phrase in (T + ' children through campaign Day 7', C + ' children, filed non-zero by ' + CU,
                   C + ' children filed non-zero by ' + CU, C + ' children is deliberately left out',
                   'carrying ' + P + ' recorded', 'so it carries ' + T + ' against the ' + P + ' filed'):
        assert phrase in t, 'a prose figure has no anchor: ' + phrase
    assert 'campaign Day 5 (16-Dec), carrying ' + P in t
    assert t.count("""(newest export 14-Oct-2026)""") == 1
    assert t.count("' \\u00b7 register as of '+ADV.asof") == 1
    assert t.count('(register as of ' + "'+ADV.asof+')") == 1
    assert t.count("src.push('Recorded and covered: IDIMS advance report for '+camp+'.');") == 1
    assert t.count("(smCov?' and covered':' only')") == 1, 'the deck sm sentence is not conditional'
    assert t.count("rr.uc.some(function(x){return x.cov!=null;})") == 1
    # every anchor in the list landed exactly once and left no contradiction behind.  Reading the finished
    # bytes for this is the only way to catch a pair whose replacement text re-contains another pair's
    # old sentence, which the per-edit count check inside main() cannot see.
    for label, old, new, cnt in [e if len(e) == 4 else e + (1,) for e in EDITS]:
        assert t.count(new) == cnt, 'edit landed %d times, expected %d: %s' % (t.count(new), cnt, label)
        assert old not in t, 'a superseded sentence survived: ' + label
    # the round-comparison surfaces now gate on the register rather than naming Dec-26 an advance report
    assert t.count("ADV.sm&&ADV.sm['NID Dec 2026']") == 2, 'the ADV page does not gate on the Dec register'
    assert t.count("(ADV.sm&&ADV.sm[camp]?'UC-wise summary coverage export':'IDIMS advance report')") == 1
    assert 'NID Dec 2026 is read recorded-only' in t and 'NID Dec 2026 has no advance report either' in t
    assert 'rounds from SNID Jan-22 to NID Dec-26 carry a recorded figure' in t
    assert t.count('for SNID Nov 2026 and NID Dec 2026') == 2, 'the two summary rounds are named twice? '
    return ci[0]


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original, size0 = s, len(s)
    pre = {k: s.count(k) for k in (READ, ISO_OLD_READ, PREV_READ, 'carrying ' + P, 'reporting UCs',
                                   '283 children')}
    assert not pre[READ] and not pre['283 children'], 'this round is already installed'
    assert pre['carrying ' + P] == 0 and pre[PREV_READ] == 5, pre
    z = json.loads(io.open(CAPTURE, encoding='utf-8').read())
    assert z['read'] == READ and z['asof'] == ASOF, (z['read'], z['asof'])
    assert z['total'] == TOTAL and z['covered'] == COVERED and z['prev_total'] == PREV_TOTAL
    assert z['prev_read'] == PREV_READ and z['ucs'] == NUCS and z['dists'] == NDISTS
    assert z['covered_uc'] == COV_UC and z['zero_uc'] == NUCS - FIL, (z['covered_uc'], z['zero_uc'])
    assert len(z['rows']) == NUCS and sum(r[1] for r in z['rows']) == TOTAL
    assert sum(r[3] for r in z['rows']) == COVERED
    assert len(z['moved']) == MOVED and sum(1 for m in z['moved'] if m['now'] < m['prev']) == DOWN
    assert [m['code'] for m in z['moved'] if m['now'] < m['prev']] == ['33006011', '36302011']
    assert {m['code']: (m['prev'], m['now']) for m in z['moved']}['36302011'] == (171, 53)
    assert {k: v['cov'] for k, v in z['districts'].items() if v['cov']} == \
        {NK('HANGU'): 194, NK('KURRAM'): 89}, z['districts']
    print('capture %s: recorded %s (was %s, +%s), covered %s in %s UCs / %s districts, %s of %s UCs filed'
          % (READ, T, P, fm(TOTAL - PREV_TOTAL), C, COV_UC, COV_DIST, F, fm(NUCS)))

    # ---- NDZD ------------------------------------------------------------------
    nz = json.loads(dashpatch.get_payload(s, 'NDZD'))
    old_nz = copy.deepcopy(nz)
    assert nz['read'] == PREV_READ and nz['asof'] == PREV_ASOF and nz['day'] == PREV_DAY, nz['read']
    assert len(nz['r']) == NUCS and all(len(x) == 3 for x in nz['r']), 'NDZD row shape is not the 17-Dec one'
    assert sum(x[1] for x in nz['r']) == PREV_TOTAL, sum(x[1] for x in nz['r'])
    prev = {x[2]: x[1] for x in nz['r']}
    assert len(prev) == NUCS
    assert [x[0] for x in nz['r']] == [r[0] for r in z['rows']], 'register row order moved'
    assert [x[2] for x in nz['r']] == [r[2] for r in z['rows']], 'register UC codes moved'
    rows = [[r[0], r[1], r[2], r[3]] for r in z['rows']]
    moved = [(a[2], a[1], b[1]) for a, b in zip(nz['r'], rows) if a[1] != b[1]]
    assert len(moved) == MOVED, len(moved)
    nz.update(r=rows, read=READ, asof=ASOF, day=DAY)
    assert set(nz) == set(old_nz), sorted(set(nz) ^ set(old_nz))
    assert nz['label'] == old_nz['label']
    s = put(s, 'NDZD', nz)
    print('NDZD    %d rows now [ordinal, recorded, ucCode, covered]: %s -> %s, %d rows moved, '
          'covered %s in %d UCs' % (NUCS, P, T, len(moved), C, COV_UC))
    for code, a, b in sorted(moved, key=lambda m: -abs(m[2] - m[1]))[:5]:
        print('   %s %+d (%d -> %d)' % (code, b - a, a, b))
    for code, a, b in moved:
        if b < a:
            print('   restated downward: %s %d -> %d' % (code, a, b))

    # ---- ADV -------------------------------------------------------------------
    adv = json.loads(dashpatch.get_payload(s, 'ADV'))
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, ci
    ci = ci[0]
    arows = adv['r'][ci]
    assert sum(a[1] or 0 for a in arows) == PREV_TOTAL, 'ADV already moved'
    assert not [a for a in arows if a[2] is not None], 'ADV already carries covered'
    assert [a[0] for a in arows] == [x[0] for x in rows], 'ADV ordinals differ from NDZD'
    adv['r'][ci] = [[a[0], b[1], None] for a, b in zip(arows, rows)]
    assert sum(x[1] for x in adv['r'][ci]) == TOTAL
    assert not [x for x in adv['r'][ci] if x[2] is not None], 'invented a covered value'
    assert adv['asof'] == ISO_OLD_ASOF, adv['asof']
    assert 'NID Dec 2026' not in adv['sm'], 'the round is already summary-sourced'
    adv['asof'] = ISO_NEW_ASOF
    adv['sm']['NID Dec 2026'] = {'f': FILE_UC, 'd': ISO_NEW_ASOF, 'n': NUCS}
    assert adv['src'].count(SRC_OLD) == 1, 'ADV src tail anchor'
    adv['src'] = adv['src'].replace(SRC_OLD, SRC_NEW, 1)
    assert adv['src'].count(FILE_UC) == 1 and adv['src'].count(FILE_DIST) == 1
    s = put(s, 'ADV', adv)
    print('ADV     r[%d] re-based on NDZD (%s recorded, covered stays null), asof %s -> %s, registered in sm'
          % (ci, T, ISO_OLD_ASOF, ISO_NEW_ASOF))

    # ---- JS + prose -------------------------------------------------------------
    for label, old, new, cnt in [e if len(e) == 4 else e + (1,) for e in EDITS]:
        s = one(s, old, new, label, cnt)
        print('  edit  %-28s ok%s' % (label, '' if cnt == 1 else '  x%d' % cnt))
    # ---- the split-vintage gate ---------------------------------------------------
    for phrase in STALE:
        assert phrase not in s, 'a one-read claim survived: ' + phrase
    assert s.count(PREV_READ) == WANT_PREV, (s.count(PREV_READ), PREV_READ)
    assert s.count(READ) == WANT_READ, (s.count(READ), WANT_READ)
    assert s.count(ISO_OLD_READ) == WANT_ISO_OLD, (s.count(ISO_OLD_READ), WANT_ISO_OLD)
    assert s.count('carrying ' + P) == WANT_CARRY, s.count('carrying ' + P)
    assert s.count(C + ' children') == WANT_CHILD, s.count(C + ' children')
    assert s.count('reporting UCs') == WANT_REPORT == pre['reporting UCs'] - 2, 'a scope label survived'
    assert 'NID Dec 2026 (export ' not in s and "(export '+ADV.asof)" not in s, 'asof still sold as an export'

    pure_crlf(s)
    assert s != original
    assert landed(s) == ci
    print('\ncdelta: file %d -> %d chars (%+d)' % (size0, len(s), len(s) - size0))
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_ndzd1218.html')
    assert not os.path.exists(bak), 'a backup exists for another pre-patch state: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == s, 'write-back differs'
    pure_crlf(check)
    landed(check)
    print('wrote %s (backup %s, re-parsed from disk)' % (INDEX, os.path.basename(bak)))
    print('held locally: no push_master.py, no commit, no push - the owner gave no publish words')


if __name__ == '__main__':
    main()
