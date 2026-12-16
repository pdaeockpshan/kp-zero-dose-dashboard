import io, os, re, shutil, hashlib, time

REPO = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
IDX = os.path.join(REPO, 'index.html')
JS = os.path.join(REPO, '_refresh', 'js')
BAK = os.path.join(REPO, '_refresh', 'bak_1216_sbcdeck')

EXPECT_SHA = 'a411c9ec24563d03b83f1bcec67a7e47154a8498'
EXPECT_BYTES = 28939531
EXPECT_LINES = 30772

raw = open(IDX, 'rb').read()
sha = hashlib.sha1(raw).hexdigest()
assert sha == EXPECT_SHA, 'master sha1 changed: %s' % sha
assert len(raw) == EXPECT_BYTES, 'master size changed: %d' % len(raw)

txt = raw.decode('utf-8')
assert '\r\r\n' not in txt, 'bare CR pair already present'
L = txt.split('\r\n')
assert len(L) == EXPECT_LINES, 'unexpected line count %d' % len(L)


def block(name, indent=None):
    p = os.path.join(JS, name)
    s = open(p, encoding='utf-8').read()
    assert '\r' not in s, '%s must be LF-only' % name
    lines = s.split('\n')
    while lines and lines[-1] == '':
        lines.pop()
    assert lines, '%s is empty' % name
    return lines


def anchor(n, startswith=None, contains=None, exact=None, endswith=None):
    t = L[n - 1]
    if exact is not None:
        assert t == exact, 'line %d is not the expected text:\n%r' % (n, t[:200])
    if startswith is not None:
        assert t.startswith(startswith), 'line %d does not start with %r:\n%r' % (n, startswith, t[:200])
    if endswith is not None:
        assert t.endswith(endswith), 'line %d does not end with %r:\n%r' % (n, endswith, t[:200])
    if contains is not None:
        assert contains in t, 'line %d does not contain %r:\n%r' % (n, contains, t[:200])
    return t


def rep(old, new, note):
    s = '\r\n'.join(L)
    assert s.count(old) == 1, 'replacement %s: expected 1 hit, got %d' % (note, s.count(old))
    for i in range(len(L)):
        if old in L[i]:
            L[i] = L[i].replace(old, new)
    return True


# ---------------------------------------------------------------- anchors
anchor(4744, startswith=" ['Permanent transit points (2 slides)'", endswith=',')
anchor(4745, exact=" ['Recommended actions','Next steps based on the data','#b45309'],")
anchor(4748, startswith='const pptCount=()=>PPT_SLIDES.filter')
anchor(4759, exact='function collectDeckData(){')
anchor(4779, startswith=' return {act:atRows().filter(atScope()),ptp:ptpDeckData()')
anchor(5019, exact=' // 17 Actions')
anchor(5020, startswith=" if(D.sel[17]){const s=base('Recommended actions',AMB,")
anchor(5047, exact=' // 18 Action follow-up')
anchor(5048, startswith=" if(D.sel[18]){const s=base('")
anchor(9160, exact='')
anchor(9161, exact='// 19 — actions')
anchor(9191, startswith="   ['Triggers','EOC Control Room Trigger Feedback'", endswith=']],')
anchor(9192, exact='   {x:0.5,y:1.35,w:12.3,colW:[3.1,5.5,1.7,2.0],rh:0.33,fs:9.5});')
anchor(9195, exact='   {x:0.5,y:5.6,w:12.3,h:1.1,fs:10});}')
anchor(29655, exact='  }')
anchor(29657, exact='  // 11 special approved transit teams (Dec only)')
anchor(29799, startswith="   +'Special approved transit teams:")
anchor(30476, startswith='async function deck(){const b=$(\'sbcDeck\');')
anchor(30485, exact='window.renderSBC=renderSBC;')
print('anchors verified')

# ---------------------------------------------------------------- backups
os.makedirs(BAK, exist_ok=True)
if not os.listdir(BAK):
    shutil.copy2(IDX, os.path.join(BAK, 'index.html.%d' % int(time.time())))
    print('backup written to', BAK)

# ---------------------------------------------------------------- string edits
rep(" if(D.sel[18]){const s=base('⑩ Action follow-up'",
    " if(D.sel[19]){const s=base('⑩ Action follow-up'", 'action follow-up gate')
rep(' // 18 Action follow-up', ' // 19 Action follow-up', 'action follow-up comment')
rep(" if(D.sel[17]){const s=base('Recommended actions'",
    " if(D.sel[18]){const s=base('Recommended actions'", 'recommended actions gate')
rep(' // 17 Actions', ' // 18 Actions', 'recommended actions comment')
rep(' return {act:atRows().filter(atScope()),ptp:ptpDeckData()',
    ' return {sbc:sbcDeckData(),act:atRows().filter(atScope()),ptp:ptpDeckData()', 'deck data sbc field')
rep("+(()=>{const c=el('px16');return !c||c.checked!==false?1:0;})();",
    "+(()=>{const c=el('px16');return !c||c.checked!==false?1:0;})()+(()=>{const c=el('px17');return !c||c.checked!==false?1:0;})();",
    'pptCount px17')
rep('   {x:0.5,y:1.35,w:12.3,colW:[3.1,5.5,1.7,2.0],rh:0.33,fs:9.5});',
    '   {x:0.5,y:1.35,w:12.3,colW:[3.1,5.5,1.7,2.0],rh:0.26,fs:9});', 'c3 sources row height')
rep("   'LQAS and market survey are samples. Where a figure for November 2026 is not yet compiled, the deck says so rather than substituting an earlier round.',",
    "   'LQAS and market survey are samples. Where a figure for November 2026 is not yet compiled, the deck says so rather than substituting an earlier round. "+
    "The SBC barrier and refusal registers are separate workbooks: one barrier row is one report filed by a team, not one child, and neither register is added to the missed-child counts above.',",
    'c3 sources sbc caveat')
rep('   {x:0.5,y:5.6,w:12.3,h:1.1,fs:10});}',
    '   {x:0.5,y:5.80,w:12.3,h:0.95,fs:10});}', 'c3 sources note position')

TRIG_OLD = "   ['Triggers','EOC Control Room Trigger Feedback','30-Nov-2026','UC']],"
TRIG_NEW = (
    "   ['Triggers','EOC Control Room Trigger Feedback','30-Nov-2026','UC']].concat((function(){const Q=window.SBCDECK;"
    "return Q&&Q.found?[['SBC barrier register','Owner-shared SBC workbook, tab \u201c'+Q.campaign.tab+'\u201d',Q.readLbl+' PKT','District / UC'],"
    "['Refusal clusters and PMCs','Owner-shared refusal register, '+Q.refusal.label,Q.rreadLbl+' PKT','UC \u00d7 team']]"
    ":[['SBC registers','Owner-shared SBC and refusal workbooks \u2014 no imported tab for the November round','\u2014','\u2014']];})()),")
rep(TRIG_OLD, TRIG_NEW, 'c3 sources rows')

MAIN_NOTE_OLD = "{x:8.35,y:3.28+(W.length?(W.length+1)*0.32+0.25:0.6),w:4.48,h:1.8,fs:10,i:true});}}"
MAIN_NOTE_NEW = "{x:8.35,y:Math.min(5.72,3.28+(W.length?(W.length+1)*0.32+0.25:0.6)),w:4.48,h:1.24,fs:10,i:true});}}"
rep(MAIN_NOTE_OLD, MAIN_NOTE_NEW, 'main deck ZD-polio slide note kept inside the canvas')

TRANSIT_OLD = "sl.addTable(pr,{x:6.45,y:2.62,colW:[2.3,1.0,1.1,1.8],rowH:0.30,fontFace:F,fontSize:9,"
TRANSIT_NEW = ("sl.addTable(pr,{x:6.45,y:2.62,colW:[2.3,1.0,1.1,1.8],rowH:Math.min(0.30,3.55/pr.length),"
               "fontFace:F,fontSize:pr.length>12?8.4:9,margin:0.03,")
rep(TRANSIT_OLD, TRANSIT_NEW, 'daily transit-teams district table kept above the highlight band')
print('string edits applied')

# ---------------------------------------------------------------- line inserts
ppt_entry = [" ['SBC boycotts & access barriers (2 slides)',"
             "'Barrier reasons and unresolved load by district, then the refusal clusters and still-refusal PMCs',"
             "'#5b4284'],"]
bridge = block('sbc_bridge.js')
deckb = block('sbc_deck.js')
daily = block('sbc_host_daily.js')
c3 = block('sbc_host_c3.js')
mainb = block('sbc_host_main.js')
fnb = block('sbc_host_fn.js')
cdsrc = ["   +(SBCD&&SBCD.found?('SBC boycotts and access barriers: the owner-shared SBC workbook, tab \u201c'+SBCD.campaign.tab+'\u201d, read '+SBCD.readLbl+' PKT, plus the refusal cluster and PMC register read '+SBCD.rreadLbl+' PKT. Both are records and cluster counts, never children, and neither is added to the coverage figures above.\\n\\n')"
         ":(SBCD?'SBC boycotts and access barriers: the workbook carries no imported tab for '+cdCampOf().l+', so the SBC slide in this deck states that rather than borrowing another round.\\n\\n':''))"]

assert len(L) == EXPECT_LINES, 'a string edit changed the line count (%d) - insert offsets are invalid' % len(L)
L[30485 - 1:30485 - 1] = bridge
L[30476 - 1:30476] = deckb
L[29799:29799] = cdsrc
L[29657 - 1:29657 - 1] = daily
L[9161 - 1:9161 - 1] = c3
L[5019 - 1:5019 - 1] = mainb
L[4759 - 1:4759 - 1] = fnb
L[4745 - 1:4745 - 1] = ppt_entry
print('inserts staged: +%d lines' % (len(bridge) + len(deckb) - 1 + len(cdsrc) + len(daily) + len(c3) + len(mainb) + len(fnb) + len(ppt_entry)))

out = '\r\n'.join(L)
assert '\r\r\n' not in out, 'double CR introduced'
assert out.count('async function deck(){const b=$(\'sbcDeck\')') == 1
assert out.count('window.SBCAGG=sbcAgg') == 1
assert out.count('function sbcDeckData(){') == 1
assert out.count('SBC boycotts & access barriers (2 slides)') == 1
assert out.count('const SBCD=(typeof window.SBCAGG') == 2, 'SBCD declarations changed'
assert out.count('window.SBCDECK=SBCD') == 1
assert not any('2022' in x for x in deckb), 'literal year range leaked into the deck block'
assert out.count('async function deck(){const b=$(\'sbcDeck\');b.disabled=true;') == 1
assert out.count('colW:[3.1,5.5,1.7,2.0],rh:0.26,fs:9') == 1, 'c3 sources table not tightened'
assert out.count('{x:0.5,y:5.80,w:12.3,h:0.95,fs:10});') == 1, 'c3 sources note not moved'
assert out.count('neither register is added to the missed-child counts above') == 1, 'c3 sbc caveat missing'
assert out.count(MAIN_NOTE_NEW) == 1, 'main deck note not clamped'
assert out.count(TRANSIT_NEW) == 1, 'daily transit table not clamped'
open(IDX, 'w', encoding='utf-8', newline='').write(out)
print('written %d bytes, %d lines' % (len(out.encode('utf-8')), len(L)))
