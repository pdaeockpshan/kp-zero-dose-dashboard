# -*- coding: utf-8 -*-
"""Give the SBC and UC Register home tiles the alarm row the other four hub tiles carry.

The owner's ask: "can we adopt Campaign, surveillance, EPI and synergy card style for SBC and
Register, for sbc and register we can also show alarms."

Measured on the live 17-Dec build, the six .hhub tiles are already identical in markup, computed
style and height (341-357 px).  The one structural difference is the child list: Campaigns,
Surveillance, PEI SYNERGY and EPI each carry a <div class="halarm"> between .hhv and .hgo3, while
SBC and UC Register run .hht,.hhs,.hhv,.hgo3 with no alarm row at all.  So "adopt the style" is
exactly "add the alarm row"; the measures themselves are new work, not a restyle.

Five edits to the master:
  1. tile markup   - insert the empty .halarm divs (ids hhSBCa, hhUCREGa) so the tiles keep their
                     shape even if a module script is ever skipped.
  2. SBC fill      - inside the SBC IIFE, after the existing #hhSBC pill row.
  3. register fill - inside the UC Register IIFE, after the existing #hhUCREG pill row.
  4. wiring        - each fill re-attaches its own [data-hgo] click handlers.  renderHomeHubs() is
                     chained onto renderHome and parses before both module IIFEs run, so without
                     this the new count bubbles would be unwired dead numbers.
  5. section blurb - the caption promised "red bubbles count districts"; two of the six tiles count
                     records and two count UCs, so the sentence now states the level per tile.

Nothing in the four existing hAlarm() calls is touched: their call text is asserted byte-identical
before and after, and the file must gain exactly 2 halarm divs, 2 hAlarm calls and 2 wirings.

Both alarm pairs are computed by the page's own functions over its own payloads, never typed in:
  SBC    stats(rows of campaigns[0]) -> 118 of 149 NID Dec 2026 records not resolved, 149-34 = 115
         with no vaccination outcome entered.
  UCREG  stats(rows).inSec -> 1,439-1,402 = 37 UCs with no NID Dec-26 zero-dose row and
         1,439-1,165 = 274 with no EPI-MIS row; the off-register code count comes from SETS.EPI
         against rowsByCode, the same join the register's own join table reports as 294.

Run with --apply to write; without it the report is printed and nothing is saved.
"""
import hashlib
import io
import os
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')
BACKUP = os.path.join(HERE, '_bak_index_before_hubalarm_1217s.html')
CRLF = '\r\n'
DOT = ' · '

PILL_END = "'</span>').join('');"

# ---- 1 + 5: static tile markup and the section caption --------------------------------------
SBC_TILE_OLD = '<span class="hhv" id="hhSBC"></span><span class="hgo3">Open SBC →</span>'
SBC_TILE_NEW = ('<span class="hhv" id="hhSBC"></span><div class="halarm" id="hhSBCa"></div>'
                '<span class="hgo3">Open SBC →</span>')
UR_TILE_OLD = '<span class="hhv" id="hhUCREG"></span><span class="hgo3">Open UC Register →</span>'
UR_TILE_NEW = ('<span class="hhv" id="hhUCREG"></span><div class="halarm" id="hhUCREGa"></div>'
               '<span class="hgo3">Open UC Register →</span>')
BLURB_OLD = 'each register keeps its own reporting footprint · red bubbles count districts that need attention'
BLURB_NEW = ('each register keeps its own reporting footprint · red bubbles flag the districts, '
             'records or UCs that need attention')

# ---- 2 + 3 + 4: the two fills ---------------------------------------------------------------
WIRE = ("el('%s').querySelectorAll('[data-hgo]').forEach(b=>{b.onclick=ev=>{"
        "ev.stopPropagation();setTab(b.dataset.hgo);};});")

SBC_JS = (
    "const hsSbc=stats(rows.filter(r=>r.cp===campaigns[0].id));if(el('hhSBCa')){hAlarm('hhSBCa','Alarm',"
    "[[hsSbc.open,'barriers not resolved',campaigns[0].label+': '+hsSbc.open+' of '+hsSbc.n+' barrier records "
    "are not resolved"+DOT+"'+hsSbc.partial+' partially, '+hsSbc.resolved+' resolved, and a resolved record "
    "does not confirm the child was vaccinated','sbc'],"
    "[hsSbc.n-hsSbc.covered.n,'no outcome entered','Vaccination outcome left blank on '+(hsSbc.n-hsSbc.covered.n)"
    "+' of '+hsSbc.n+' '+campaigns[0].label+' records"+DOT+"a blank is unknown, not zero; the Resolution "
    "filter on the SBC tab narrows the list to these rows','sbc']]);" + WIRE % 'hhSBCa' + "}"
)

UR_JS = (
    "const urHome=stats(rows),urOffCodes=SETS.EPI?[...SETS.EPI].filter(c=>!rowsByCode.has(c)).length:0;"
    "if(el('hhUCREGa')){hAlarm('hhUCREGa','Alarm',"
    "[[rows.length-urHome.inSec.NDZD,'UCs with no NID Dec-26 row',fmt(urHome.inSec.NDZD)+' of '+fmt(rows.length)"
    "+' registered UC codes have a row in the NID Dec-26 zero-dose return; the rest do not"+DOT
    +"set Reporting gap to \"No row in NID Dec-26\" on the register tab to list them','ucreg'],"
    "[rows.length-urHome.inSec.EPI,'UCs with no EPI row','Only '+fmt(urHome.inSec.EPI)+' of '+fmt(rows.length)"
    "+' registered UCs join the EPI-MIS UC list, which also reports '+fmt(urOffCodes)+' UC codes the register "
    "does not carry"+DOT+"use Reporting gap \"No row in the EPI UC list\" there','ucreg']]);"
    + WIRE % 'hhUCREGa' + "}"
)

# Each fill is one physical line of JS, so an unbalanced bracket there breaks the whole module.
for name, js in (('SBC fill', SBC_JS), ('register fill', UR_JS)):
    for oc, cc in (('{', '}'), ('(', ')'), ('[', ']')):
        if js.count(oc) != js.count(cc):
            raise SystemExit('ABORT: %s unbalanced on %s%s (%d/%d)' % (name, oc, cc, js.count(oc), js.count(cc)))
    if CRLF in js or DOT + DOT in js or ' ,' in js or "''" in js:
        raise SystemExit('ABORT: %s carries a newline or a doubled/dangling separator' % name)
    print('%-14s %d chars, brackets balanced' % (name, len(js)))

EDITS = [
    ('SBC tile markup', SBC_TILE_OLD, SBC_TILE_NEW),
    ('UC Register tile markup', UR_TILE_OLD, UR_TILE_NEW),
    ('section blurb', BLURB_OLD, BLURB_NEW),
    ('SBC alarm fill', PILL_END + "const badge=$('bSBC');",
     PILL_END + CRLF + SBC_JS + CRLF + "const badge=$('bSBC');"),
    ('UC Register alarm fill', PILL_END + CRLF + "const badge=$('bUCREG');",
     PILL_END + CRLF + UR_JS + CRLF + "const badge=$('bUCREG');"),
]

KEEP = [  # the four existing tile alarms must survive untouched
    "hAlarm('hhCa','Alarm',[[S.cls.f.length,'needs focus'",
    "hAlarm('hhSa','Alarm',[[new Set(WPV.map(w=>w.d)).size,'infected districts'",
    "hAlarm('hhZa','Alarm',[[zD,'districts <80% covered'",
    "hAlarm('hhEa','Alarm',[[gE.filter(x=>x.p_p3!=null&&x.p_p3<80).length,'districts <80% Penta-3'",
]
FREE = ['hsSbc', 'urHome', 'urOffCodes', 'hhSBCa', 'hhUCREGa']  # whole-word: short names occur inside base64 blobs

APPLY = '--apply' in sys.argv
raw = io.open(INDEX, encoding='utf-8', newline='').read()
before = hashlib.md5(raw.encode('utf-8')).hexdigest()
crlf = raw.count(CRLF)
lone = len(raw.split('\n')) - 1 - crlf
print('master %s chars, md5 %s, %s CRLF pairs, %d lone LFs'
      % (format(len(raw), ','), before, format(crlf, ','), lone))

for name, old, new in EDITS:
    n = raw.count(old)
    if n != 1:
        raise SystemExit('ABORT: %s anchored %d times, expected 1' % (name, n))
    print('%-24s anchor 1 | %+d chars' % (name, len(new) - len(old)))
for s in KEEP:
    if raw.count(s) != 1:
        raise SystemExit('ABORT: existing alarm call missing or duplicated: %s' % s[:44])
import re as _re
for v in FREE:
    n = len(_re.findall(r'' + v + r'', raw))
    if n:
        raise SystemExit('ABORT: %s already appears %d times' % (v, n))
if raw.count('id="hhSBC"') != 1 or raw.count('id="hhUCREG"') != 1:
    raise SystemExit('ABORT: the two pill spans are not each unique')
print('existing 4 tile alarms intact | %d new names free' % len(FREE))

out = raw
for name, old, new in EDITS:
    out = out.replace(old, new, 1)

# post-conditions on the candidate, before a byte is written
for name, old, new in EDITS:
    if out.count(new) != 1:
        raise SystemExit('ABORT after build: %s did not land exactly once' % name)
for s in KEEP:
    if out.count(s) != 1:
        raise SystemExit('ABORT after build: existing alarm lost: %s' % s[:44])
gained = [('class="halarm"', 2), ('hAlarm(', 2), ('setTab(b.dataset.hgo)', 2),
          ('id="hhSBCa"', 1), ('id="hhUCREGa"', 1), ("const hsSbc=stats(rows.filter", 1),
          ("const urHome=stats(rows)", 1), ('urHome.inSec.NDZD', 2), ('urHome.inSec.EPI', 2), ('urOffCodes', 2)]
for token, want in gained:
    got = out.count(token) - raw.count(token)
    if got != want:
        raise SystemExit('ABORT after build: %s gained %d, expected %d' % (token, got, want))
if len(out.split('\n')) - 1 - out.count(CRLF) != lone:
    raise SystemExit('ABORT after build: a lone LF was introduced')
if out.count(CRLF) != crlf + 3:
    raise SystemExit('ABORT after build: expected 3 inserted CRLF lines, got %d' % (out.count(CRLF) - crlf))
new_glyphs = sorted(set(out) - set(raw))
if new_glyphs:
    print('note: new glyphs %s' % ''.join(new_glyphs))
print('candidate %s chars (%+d), %d CRLF pairs, %d lines added'
      % (format(len(out), ','), len(out) - len(raw), out.count(CRLF),
         len(out.split('\n')) - len(raw.split('\n'))))

if not APPLY:
    print('\nDRY RUN - nothing written.  Inserted JS for review:\n')
    print('[SBC ] ' + SBC_JS)
    print()
    print('[REG ] ' + UR_JS)
    sys.exit(0)

shutil.copy2(INDEX, BACKUP)
back = io.open(BACKUP, encoding='utf-8', newline='').read()
if back != raw:
    raise SystemExit('ABORT: backup does not match the master that was read')
io.open(INDEX, 'w', encoding='utf-8', newline='').write(out)
now = io.open(INDEX, encoding='utf-8', newline='').read()
if now != out:
    raise SystemExit('ABORT after write: the master does not read back as the candidate')
print('WROTE index.html (%s bytes, md5 %s)'
      % (format(os.path.getsize(INDEX), ','), hashlib.md5(now.encode('utf-8')).hexdigest()))
print('backup %s verified against the pre-edit master' % os.path.basename(BACKUP))
