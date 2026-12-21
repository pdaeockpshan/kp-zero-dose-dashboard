# -*- coding: utf-8 -*-
"""Stage G (21-Dec-2026): bring the zero-dose Insights pane up to the concluded NID Dec-2026 round.

Two problems are fixed.  The "How to read these numbers" list still asserts that SNID Nov-26 is the
latest round, which stopped being true when December closed on 18-Dec-2026, and the pane carries no
December inference at all, so a filtered reader sees a story that ends at Nov.

Every December figure is derived at render time: decZdSum is scope-filtered with the same matchG the
Nov block uses, and decZdGap is round-grain and stays labelled round-grain in the action list.  No
count is typed.  The covered column is reported only as its filing extent - the 20-Dec summary export
writes 0 wherever a district has not filed, so a coverage percentage taken from it would be an
artefact.  That is the same rule the campaign card already applies at index.html:27521.
"""
import _cqd_lib as L

J = lambda ls: '\r\n'.join(ls)  # noqa: E731

# ---------- G1: pane hint (no figures) ----------
HINT_OLD = 'self-reported for the round.</div>'
HINT_NEW = (
    'self-reported for the round. NID Dec-2026 is carried here on its recorded zero-dose return '
    'only; its covered column is withheld, because that export writes 0 wherever a district has '
    'not filed and a 0 is not a measured nil.</div>'
)

# ---------- G2: the derived December inference, after the Nov block ----------
GS_OLD = " const gs=G.filter(x=>x['g'+LCP]>0).sort((x,y)=>y['g'+LCP]-x['g'+LCP]);"
DEC_NEW = J([
    "// NID Dec-2026: the concluded round's own recorded return, scope-filtered the same way as Nov.",
    " const DX=(typeof decZdSum==='function')?decZdSum():null, DG=(typeof decZdGap==='function')?decZdGap():null;",
    " if(DX&&DX.n){const DM=DX.rows.filter(r=>NVM[r.c]!=null), dSep=S_(DM,r=>r.rN), dDec=S_(DM,r=>r.rD), dUp=DM.filter(r=>r.rD>r.rN).length, dDn=DM.filter(r=>r.rD<r.rN).length;",
    "  I.push('<b>NID Dec-2026 closed with '+fmt(DX.rep)+' zero-dose children recorded by '+fmt(DX.fil)+' of '+fmt(DX.n)+' UCs in '+fmt(DX.dists)+' district'+(DX.dists===1?'':'s')+'</b> (cumulative through campaign Day '+(typeof NDZD!=='undefined'?NDZD.day:'?')+', read '+(typeof NDZD!=='undefined'?NDZD.read:'not embedded')+'). '"
    "+(DX.zero?fmt(DX.zero)+' of those UCs write 0, so the figure is a floor of the returns that arrived rather than a census of the selection. ':'No UC in this selection writes 0. ')",
    "+(DM.length?' On the '+fmt(DM.length)+' UCs shared with SNID Nov-26, recorded zero dose went from '+fmt(dSep)+' to '+fmt(dDec)+' ('+sgn(dDec-dSep,0)+', '+sgn(dSep?(dDec/dSep-1)*100:null,1)+'%), with '+fmt(dUp)+' UCs rising and '+fmt(dDn)+' falling. A rise can mean more children found or more filed; a fall needs the digitized return to separate the two.':'')",
    "+(DX.covUc?' Its covered column is filed non-zero by only '+fmt(DX.covUc)+' of these '+fmt(DX.n)+' UCs, in '+fmt(DX.covD)+' of the '+fmt(DX.dists)+' districts in scope, and that export writes 0 where a district has not filed, so no December coverage percentage is taken from it.':' No covered figure is filed in this scope, so December is shown as recorded only.'));}",
    " else I.push('<b>NID Dec-2026 filed no recorded zero-dose return in this selection.</b> The round is closed; its own figures are carried on the Campaigns overview and in the Comparison section.');",
    GS_OLD,
])

# ---------- G3: two derived actions, last in the list ----------
RC_OLD = " el('ziR').innerHTML=Rc.map(x=>`<li>${x}</li>`).join('');"
RC_NEW = J([
    " if(DX&&DX.zero&&DG&&DG.gZero)Rc.push('<b>Get a recorded return out of the UCs writing 0.</b> '+fmt(DX.zero)+' of the '+fmt(DX.n)+' UCs in this selection file 0, against '+fmt(DG.gZero)+' of '+fmt(DG.gRows)+' UC rows for the whole round across '+fmt(DG.gDists)+' districts ('+esc(DG.gTop)+')'",
    "+(DG.gTehN?', with '+fmt(DG.gTehN)+' tehsils 0 on every row they list ('+esc(DG.gTeh)+')':'')+'. '",
    "+(DG.gNov&&DG.gNov.n?fmt(DG.gNov.n)+' of them filed a non-zero count in '+esc(DG.gNov.label)+' ('+fmt(DG.gNov.sum)+' children between them), so these are unfiled returns, not measured nils. ':'')+'Re-issue them before the January round opens, or the December total stays a floor.');",
    " if(DX&&DX.covUc&&DX.dists>DX.covD)Rc.push('<b>Ask the '+fmt(DX.dists-DX.covD)+' district'+((DX.dists-DX.covD)===1?'':'s')+' in this selection that filed December recorded zero dose to file the covered column too.</b> Only '+fmt(DX.covUc)+' UCs in '+fmt(DX.covD)+' districts carry a non-zero covered count, so the December gap cannot be measured at UC grain yet and the January round starts without a baseline.');",
    RC_OLD,
])

# ---------- G4: the reading-guide list ----------
LATEST_OLD = '<li><b>SNID Nov-26</b> is the latest round. Its reported'
LATEST_NEW = '<li><b>SNID Nov-26</b> is the latest round carried in the coverage trends above. Its reported'
VALID_OLD = 'validation return of 15-Dec-2026 is in (99.3% of checked children confirmed vaccinated).</li>'
VALID_NEW = J([
    VALID_OLD,
    '<li><b>NID Dec-2026</b> is the newest round and the one that has actually concluded. It is in here'
    ' on its recorded zero-dose return at UC grain only: its covered column is withheld because unfiled'
    ' districts are written as 0, and its digitization and validation returns are awaited. NID Jan-2027'
    ' follows, with no date communicated yet.</li>',
])


def patch(s):
    s = L.one(s, HINT_OLD, HINT_NEW, 'G1 pane hint')
    s = L.one(s, GS_OLD, DEC_NEW, 'G2 december inference')
    s = L.one(s, LATEST_OLD, LATEST_NEW, 'G4a latest-round claim')
    s = L.one(s, VALID_OLD, VALID_NEW, 'G4b december reading-guide entry')
    s = L.one(s, RC_OLD, RC_NEW, 'G3 december actions')
    return s


if __name__ == '__main__':
    L.run('g', patch)
