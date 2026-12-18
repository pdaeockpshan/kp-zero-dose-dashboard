# -*- coding: utf-8 -*-
"""Disclose the 101 recorded-zero NDZD rows, 18-Dec-2026.

Owner instruction for this round, verbatim: "check the Bannu 101 zeros issue first".

What the check found.  NDZD (NID Dec 2026, read 18-Dec-2026 18:41-18:42 PKT) carries 1,402 UC rows,
1,301 of them non-zero, summing to 50,159 recorded children.  The remaining 101 rows read 0.  They
are not measured nils:

  * the export writes a literal 0 with the same cell style as a filed figure and no marker of any
    kind, so 0 and "no return" cannot be told apart in the file (verified in the raw sheet001.htm
    cells of summary_NID DEC 26_2026-12-18_064055.xls);
  * none of the 101 changed between the 17-Dec-2026 19:55 read and this one, while 456 other rows
    moved, so not one of them is a newly filed nil;
  * 81 of them filed a non-zero recorded count in SNID Nov 2026 (5,190 children between them) and 91
    in SNID Sept 2026 (7,668), so these UCs demonstrably report;
  * they arrive whole-tehsil rather than scattered: 5 tehsils are 0 across every row they list
    (Bannu/BANNU 23, Lakki Marwat/GHAZNI KHEL 11, Lakki Marwat/LAKKI MARWAT 11, Bannu/KAKKI 5,
    Wazir-N/RAZMAK 1) and 81 of the 101 sit in just two districts (Bannu 49, Lakki Marwat 32), whose
    district totals moved by +0 and +7 between the two reads;
  * all 101 are ordinary UCs in the administrative register - none flagged skipped, combined target
    483,768 children under five, so this is not a register of excluded areas.

The covered column of the same export already carries this disclosure because of the earlier round of
this read.  The recorded column did not: decZdNote warned only about covered, the home tile and the
scope panel counted filing UCs without naming the zeros, the on-screen sync note said "writes 0
wherever a district has not filed" while the zeros are also UC-level, the deck's Recorded card said
"UCs in scope carry a figure" without saying the rest read 0, and the division/district deck subtitle
claimed "1,402 of 1,417 UCs in the register filed" where only 1,301 filed.  50,159 itself stands -
both grains of the export re-add to its own Total row - but it now has to be labelled as a floor.

What changes.  One derived helper (decZdGap) counts the zeros, groups them by the districts and tehsils
that carry them and cross-reads them against ADV.r of the Nov-26 and Sept-26 rounds in the shared
ordinal space, all at round grain; decZdSum gains a scoped zero count; and every surface above states
figures from that helper rather than typed prose.  zdHold merges the helper onto the object the deck
already uses, so the deck builder still never reaches for NDZD by hand.

The register join is deliberately absent from the helper: UCREG is declared inside the UC Register
module's IIFE, so it is not reachable from block 0 (the try/catch that attempted it silently yielded
nothing, which is how it stayed invisible), and its tg column is an administrative target that the
module itself labels "not a campaign target" - it would have printed a children figure the source does
not support.  The four typed prose sites state the register finding as provenance for this read, where
it can be checked against the file, rather than as a live figure.

What does NOT change, on purpose.  The 0s are not rewritten as dashes: add() at the UC and district
grids drops null rows, so replacing 0 with null would silently remove the rows from the sums and
change what the source reported.  No recorded share, ranking or gap is computed against the zeros.
The Daily analysis coverage hint (cdHint) is left alone - it describes the 17-Dec control-room grid,
a different file.  index.html master only: no push_master.py, no sync, no commit, no push.
"""

import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _src_1218c as base  # noqa: E402

SRC, TMP = base.SRC, base.TMP
MID = u'\u00b7'          # real middle dots in the tile caption and the HTML hints

GAP_JS = (
    "/* The same summary export writes 0 in two different situations, so the register keeps its own\n"
    "   count of the recorded zeros and cross-reads them against the two 2026 rounds that share this\n"
    "   ordinal space.  Round grain on purpose: these are provenance facts about one read, so they\n"
    "   must not move when a division or district filter narrows the surface that prints them. */\n"
    "function decZdGap(){if(decZdGap._c)return decZdGap._c;\n"
    " const all=decZdRows(),z=all.filter(r=>!r.rD),o={gRows:all.length,gZero:z.length,"
    "gRep:all.reduce((n,r)=>n+r.rD,0),gDists:0,gTop:'',gTehN:0,gTeh:'',gNov:null,gSept:null};\n"
    " if(z.length){\n"
    "  const NM=(typeof DNAME==='function'?function(k){return DNAME(k);}:function(k){return k;}),"
    "byD={},byT={};\n"
    "  all.forEach(r=>{const k=r.d+'~'+r.t;(byT[k]=byT[k]||{d:r.d,t:r.t,n:0,z:0}).n++;});\n"
    "  z.forEach(r=>{byT[r.d+'~'+r.t].z++;byD[r.d]=(byD[r.d]||0)+1;});\n"
    "  const dk=Object.keys(byD).sort((a,b)=>byD[b]-byD[a]||String(a).localeCompare(String(b)));\n"
    "  o.gDists=dk.length;o.gTop=dk.slice(0,2).map(k=>NM(k)+' '+fmt(byD[k])).join(', ');\n"
    "  const wt=Object.keys(byT).filter(k=>byT[k].z===byT[k].n)"
    ".sort((a,b)=>byT[b].n-byT[a].n||String(a).localeCompare(String(b)));\n"
    "  o.gTehN=wt.length;o.gTeh=wt.slice(0,3).map(k=>NM(byT[k].d)+' / '+byT[k].t+' ('+fmt(byT[k].n)+' UCs)')"
    ".join(', ');\n"
    "  const ord={},zn={};NDZD.r.forEach(x=>{ord[x[0]]=x[2];});z.forEach(x=>{zn[x.c]=1;});\n"
    "  const back=ci=>{if(ci<0)return null;const m={};(ADV.r[ci]||[]).forEach(t=>{const c=ord[t[0]];"
    "if(c&&zn[c]&&t[1])m[c]=t[1];});\n"
    "   const ks=Object.keys(m);"
    "return {n:ks.length,sum:ks.reduce((s,c)=>s+m[c],0),label:ADV.c[ci].n};};\n"
    "  o.gNov=back(ADV.c.findIndex(c=>c.y===2026&&c.m===11));"
    "o.gSept=back(ADV.c.findIndex(c=>c.y===2026&&c.m===9));\n"
    " }\n"
    " decZdGap._c=o;return o;}\n"
    "/* One sentence, every figure derived: the recorded column needs the same warning the covered\n"
    "   column already carries, and a typed count here would outlive the next re-ingest. */\n"
    "function decZdGapTxt(){const g=decZdGap();if(!g.gZero)return '';\n"
    " let t=' The recorded column carries the same hazard: '+fmt(g.gZero)+' of the '+fmt(g.gRows)"
    "+' UC rows in this read write 0, spread over '+fmt(g.gDists)+' districts ('+(g.gTop||'')+' with "
    "the most)';\n"
    " if(g.gTehN)t+=' and '+fmt(g.gTehN)+' tehsils are 0 across every row they list ('+g.gTeh+')';\n"
    " t+='.';\n"
    " if(g.gNov&&g.gNov.n)t+=' '+fmt(g.gNov.n)+' of them filed a non-zero recorded count in '+g.gNov.label"
    "+' ('+fmt(g.gNov.sum)+' children between them)'+(g.gSept&&g.gSept.n?' and '+fmt(g.gSept.n)+' in "
    "'+g.gSept.label:'')+', so none of them is a newly measured nil.';\n"
    " return t+' The '+fmt(g.gRep)+' therefore stands as the sum of the returns that arrived, not a "
    "census of the province.';}\n"
)

SUB_OLD = (u"  var sub=valOnly?(camp+' \\u00b7 validation register activity'):(camp+' \\u00b7 '+fN(rep)"
           u"+' of '+fN(t.uc)+' UCs this round lists carry a recorded count'+(K.size>t.uc?' \\u00b7 '+fN(t.uc)"
           u"+' of '+ucN(K.size)+' in the register filed':''));")

# (label, old, new)
EDITS = [
    ("decZdSum, scoped zero count",
     "fil:rows.filter(r=>r.rD).length,cov:cv.reduce((n,r)=>n+r.cD,0)",
     "fil:rows.filter(r=>r.rD).length,zero:rows.filter(r=>!r.rD).length,cov:cv.reduce((n,r)=>n+r.cD,0)"),

    ("the gap helper, in place of the bare zdHold",
     "function zdHold(c){return c===NDZD.label?decZdSum():null;}",
     GAP_JS + "function zdHold(c){if(c!==NDZD.label)return null;"
              "const x=decZdSum(),g=decZdGap();Object.keys(g).forEach(k=>{x[k]=g[k];});return x;}"),

    ("decZdNote, recorded sentence",
     "or district ranking is taken from it. The day-attributed",
     "or district ranking is taken from it.'+decZdGapTxt()+' The day-attributed"),

    ("home tile caption",
     u"' of '+fmt(x.n)+' UCs filed " + MID + " '+fmt(x.dists)+' districts'],",
     u"' of '+fmt(x.n)+' UCs filed " + MID + " '+fmt(x.dists)+' districts'"
     u"+(x.zero?' " + MID + " '+fmt(x.zero)+' writing 0':'')],"),

    ("scope panel line",
     "+' UCs across '+fmt(x.dists)+' districts in the selected scope'+(x.covD?",
     "+' UCs across '+fmt(x.dists)+' districts in the selected scope'"
     "+(x.zero?', '+fmt(x.zero)+' of them writing 0':'')+(x.covD?"),

    ("division and district deck subtitle",
     SUB_OLD,
     u"  var z0=(ADV.sm&&ADV.sm[camp])?us.filter(function(x){return x.rep===0;}).length:0;\n"
     u"  var sub=valOnly?(camp+' \\u00b7 validation register activity'):(camp+' \\u00b7 '+fN(rep)"
     u"+' of '+fN(t.uc)+' UCs this round lists carry a recorded count'"
     u"+(K.size>t.uc?' \\u00b7 the round lists '+fN(t.uc)+' of the '+ucN(K.size)+' in this scope':'')"
     u"+(z0?' \\u00b7 '+fN(z0)+' of those rows read 0, which this export also writes for a UC whose "
     u"return has not arrived':''));"),

    ("deck Recorded card",
     "+' UCs in scope carry a figure.':'This activity has no IDIMS advance report",
     "+' UCs in scope carry a figure.'+(zd&&zd.gZero?(' '+fN(zd.gZero)+' of the '+fN(zd.gRows)"
     "+' UC rows this export lists province-wide write 0, and it writes the same 0 for a UC whose "
     "return has not arrived, so recorded is read as a floor and not as a nil.'):'')"
     ":'This activity has no IDIMS advance report"),

    ("deck notes, Recorded and covered",
     "told apart in it.'):'IDIMS advance report for this round.'",
     "told apart in it.'+(zd&&zd.gZero?'. Its recorded column carries the same ambiguity: '+fN(zd.gZero)"
     "+' of '+fN(zd.gRows)+' UC rows read 0'+(zd.gNov&&zd.gNov.n?', '+fN(zd.gNov.n)+' of them having "
     "filed a non-zero recorded count in '+zd.gNov.label:'')+', so a 0 is an absent return rather "
     "than a nil and the recorded total stands as a floor':''))"
     ":'IDIMS advance report for this round.'"),

    ("bind the gap helper in the sync note",
     "const D=campDefs(g),S=SYNCP[g];",
     "const D=campDefs(g),S=SYNCP[g],GG=decZdGap();"),

    ("campaigns sync note",
     "register, the export writes 0 wherever a district has not filed it, and a day-7 figure is not "
     "comparable with the closed rounds in this table.'",
     "register, the export writes 0 wherever a district has not filed it'+(GG.gZero?' - on this read "
     "'+fmt(GG.gZero)+' of its '+fmt(GG.gRows)+' UC rows read 0 that way'+(GG.gNov&&GG.gNov.n?', "
     "'+fmt(GG.gNov.n)+' of them having filed a non-zero recorded count in '+GG.gNov.label:''):'')"
     "+', and a day-7 figure is not comparable with the closed rounds in this table.'"),

    ("advance-report page hint",
     "no covered share or not-covered count is taken from it. The day-attributed",
     "no covered share or not-covered count is taken from it. The recorded column has the same "
     "weakness one level down: 101 of the 1,402 UC rows read 0, 81 of them filing a non-zero "
     "recorded count as recently as SNID Nov 2026 and 5 whole tehsils listing nothing but 0, so "
     "50,159 is the sum of the returns that arrived rather than a census. The day-attributed"),

    ("round-by-round table hint",
     "and a day-7 figure would rank against closed rounds.",
     "and a day-7 figure would rank against closed rounds. Its recorded column is a floor too: "
     "101 of the 1,402 UC rows read 0 - 5 whole tehsils list nothing but 0 - so a 0 is an absent "
     "return rather than a nil, and the December row is not comparable in a ranking of recorded "
     "counts."),

    ("home Zero Dose hub blurb",
     "with 0 written wherever a district has not filed, so no covered share or not-covered count is "
     "drawn from it;",
     "with 0 written wherever a district has not filed, so no covered share or not-covered count is "
     "drawn from it, and its recorded column carries the same hazard at UC grain - 101 of 1,402 rows "
     "read 0, 81 of them after filing a non-zero count in SNID Nov-26, so 50,159 is a floor;"),

    ("ADV.src provenance",
     "so it is not installed as a round figure, no covered share is computed here, and it is carried "
     "in the campaign's own NDZD register instead;",
     "so it is not installed as a round figure, no covered share is computed here, and it is carried "
     "in the campaign's own NDZD register instead; the recorded column is filed by 1,301 of 1,402 "
     "UCs and the 101 rows reading 0 are returns that have not arrived rather than measured nils "
     "(81 of them filed a non-zero recorded count in SNID Nov 2026, none of them changed since the "
     "17-Dec read), so 50,159 stands as a floor;"),
]


def premise(s):
    """The claim this patch rests on, read out of the finished bytes rather than assumed."""
    nd = base.register(s)
    dec = json.JSONDecoder()
    m = re.search(r'const ADV\s*=\s*', s)
    adv, _ = dec.raw_decode(s[m.end():m.end() + 8000000])
    m = re.search(r'const UCREG\s*=\s*', s)
    uc, _ = dec.raw_decode(s[m.end():m.end() + 8000000])
    z = [x for x in nd['r'] if not x[1]]
    assert len(nd['r']) == 1402 and len(z) == 101, (len(nd['r']), len(z))
    assert sum(x[1] for x in nd['r']) == 50159
    ord2c = {x[0]: x[2] for x in nd['r']}
    zn = {x[2] for x in z}
    for mm, want in ((11, 81), (9, 91)):
        ci = [i for i, c in enumerate(adv['c']) if c['y'] == 2026 and c['m'] == mm][0]
        hit = [t for t in adv['r'][ci] if ord2c[t[0]] in zn and (t[1] or 0)]
        assert len(hit) == want, (mm, len(hit), want)
        if mm == 11:
            assert sum(t[1] for t in hit) == 5190, sum(t[1] for t in hit)
        else:
            assert sum(t[1] for t in hit) == 7668, sum(t[1] for t in hit)
    byD, byT = {}, {}
    for x in nd['r']:
        u = adv['u'][x[0]]
        d = adv['ds'][u[0]]
        byT.setdefault((d, u[1]), [0, 0])[0] += 1
        if not x[1]:
            byD[d] = byD.get(d, 0) + 1
            byT[(d, u[1])][1] += 1
    assert len(byD) == 13, len(byD)
    top = sorted(byD.items(), key=lambda kv: (-kv[1], kv[0]))
    assert [t[0] for t in top[:2]] == ['BANNU', 'LAKKIMRWT'], top[:3]
    assert [t[1] for t in top[:2]] == [49, 32], top[:2]
    allz = [k for k, v in byT.items() if v[1] and v[0] == v[1]]
    assert len(allz) == 5, allz
    k = uc['k']
    tg = {r[k.index('code')]: (r[k.index('tg')] or 0) for r in uc['r']}
    skp = {r[k.index('code')]: r[k.index('skp')] for r in uc['r']}
    assert sum(tg[c] for c in zn) == 483768, sum(tg[c] for c in zn)
    assert not [c for c in zn if skp.get(c)], 'a zero row is flagged skipped'
    return {'rows': len(nd['r']), 'zero': len(z), 'rep': 50159, 'dists': len(byD),
            'tehsils': len(allz), 'nov': 81, 'sept': 91, 'tgt': 483768}


def crlf(t):
    return t.replace('\n', '\r\n')


def one(s, old, new, label):
    n = s.count(old)
    assert n == 1, '%s: anchor found %d times, expected 1' % (label, n)
    return s.replace(old, new)


def gate(text):
    node = base.node_bin()
    assert node, 'no Qoder Node binary found for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    bs = base.blocks(text)
    moved = [i for i, b in enumerate(bs) if 'decZdGap' in b or 'gZero' in b]
    assert moved, 'no script block carries the patch'
    for i in moved:
        p = os.path.join(TMP, '_zgap_1218n_%d.js' % i)
        io.open(p, 'w', encoding='utf-8', newline='\n').write(bs[i])
        r = subprocess.run([node, '--check', p], env=env, capture_output=True, text=True)
        if r.returncode:
            print('node --check FAILED block %d\n%s' % (i, (r.stderr or '')[:1500]))
            return 1
        print('node --check block %d OK (%d chars)' % (i, len(bs[i])))
        os.remove(p)
    return 0


# Two edits spliced code into a sentence and left the string literal open: the deck notes dropped
# the closing ." ' and the sync note dropped the re-opening ' before its trailing clause.  Both were
# caught by node --check on the moved blocks, not by any prose assert, exactly as in _src_1218c, so
# they are repaired on the installed bytes here and the EDITS entries above carry the corrected text.
REPAIRS = [
    ("deck notes literal close",
     "told apart in it()+(zd&&zd.gZero?",
     "told apart in it.'+(zd&&zd.gZero?"),
    ("sync note literal reopen",
     "GG.gNov.label:''):''), and a day-7 figure",
     "GG.gNov.label:''):'')+', and a day-7 figure"),
    # gDists counted every district in the read, because byD was seeded from all rows, so the
    # sentence claimed the zeros were spread over 37 districts when 13 carry them.
    ("seed byD from the zeros only",
     ".n++;byD[r.d]=byD[r.d]||0;});",
     ".n++;});"),
    ("count without the seed",
     "byT[r.d+'~'+r.t].z++;byD[r.d]++;",
     "byT[r.d+'~'+r.t].z++;byD[r.d]=(byD[r.d]||0)+1;"),
    ("drop the unreachable register join",
     "  try{const K=UCREG.k,ci=K.indexOf('code'),ti=K.indexOf('tg'),M={};UCREG.r.forEach(r=>{M[r[ci]]="
     "r[ti]||0;});o.gTgt=z.reduce((n,r)=>n+(M[r.c]||0),0);}catch(e){}\n",
     ""),
    ("drop the target sentence",
     " if(g.gTgt)t+=' They are ordinary listed UCs rather than excluded ones, '+fmt(g.gTgt)+' children "
     "under their own register targets.';\n",
     ""),
    ("drop the target field from the init",
     "gNov:null,gSept:null,gTgt:null};",
     "gNov:null,gSept:null};"),
    # Read back out of the built deck: the appended clause reopened a sentence the base string had
    # already closed, so the notes slide printed "told apart in it.. Its recorded", and its last
    # clause ran out without a full stop.
    ("deck notes double full stop",
     "told apart in it.'+(zd&&zd.gZero?'. Its recorded",
     "told apart in it.'+(zd&&zd.gZero?' Its recorded"),
    ("deck notes clause close",
     "the recorded total stands as a floor':''))",
     "the recorded total stands as a floor.':''))"),
]


def proof(s):
    assert s.count('function decZdGap()') == 1 and s.count('function decZdGapTxt()') == 1
    assert s.count('+decZdGapTxt()+') == 1 and s.count('GG=decZdGap()') == 1
    assert s.count('const x=decZdSum(),g=decZdGap();') == 1
    assert s.count('in the register filed') == 0, 'the false filed clause survived'
    assert s.count('zero:rows.filter(r=>!r.rD).length') == 1
    # the helper must not reach for the module-scoped register, and must count only the districts
    # that carry a zero rather than every district the read lists. Each literal carries punctuation
    # that base64 cannot produce - a bare 'gTgt' count hits a photo blob on line 1327.
    assert s.count('gTgt:null') == 0 and s.count('if(g.gTgt)') == 0
    assert s.count('o.gTgt=') == 0 and s.count('try{const K=UCREG.k') == 0
    assert s.count("byD[r.d]=byD[r.d]||0") == 0
    # the appended deck-notes clause must read as one sentence with the base string, not "..",
    # and it must end like one
    assert s.count("told apart in it.'+(zd&&zd.gZero?'.") == 0
    assert s.count("stands as a floor.':''))") == 1
    # neither phrase existed before this patch, so the totals are the sentences this round wrote.
    # 7, not 6: the four typed prose sites, the derived sentence in decZdGapTxt, the deck notes card,
    # and the comment above the helper - proved one by one below rather than accepted as a count.
    assert s.count('recorded column') == 7, s.count('recorded column')
    assert s.count('writing 0') == 2, s.count('writing 0')
    assert s.count("The recorded column carries the same hazard") == 1
    assert s.count("the recorded column needs the same warning the covered") == 1
    assert s.count("The recorded column has the same weakness one level down") == 1
    assert s.count("Its recorded column is a floor too") == 1
    assert s.count("recorded column carries the same hazard at UC grain") == 1
    assert s.count("the recorded column is filed by 1,301 of 1,402 UCs") == 1
    assert s.count("Its recorded column carries the same ambiguity") == 1
    assert s.count('so a 0 is an absent return rather than a nil and the recorded total stands as a floor') == 1
    assert s.count('50,159 is the sum of the returns that arrived rather than a census') == 1
    assert s.count('50,159 stands as a floor') == 1
    premise(s)


def main():
    s = io.open(SRC, encoding='utf-8', newline='').read()
    assert s.count('\r\n') == s.count('\n'), 'index.html stopped being pure CRLF'
    if '--repair' in sys.argv:
        n0 = len(s)
        fixes = [(lab, crlf(bug) if '\n' in bug else bug, crlf(fix) if '\n' in fix else fix)
                 for lab, bug, fix in REPAIRS]
        for lab, bug, fix in fixes:
            if bug in s:
                s = one(s, bug, fix, lab)
                print('repaired: %s' % lab)
        for lab, bug, fix in fixes:
            assert s.count(bug) == 0, 'repair left %s unresolved' % lab
            assert s.count(fix) >= (1 if fix else 0), 'repair lost %s' % lab
        assert s.count('gTgt:null') == 0 and s.count('if(g.gTgt)') == 0 \
            and s.count('o.gTgt=') == 0 and s.count('try{const K=UCREG.k') == 0, \
            'the unreachable register join survived'
        io.open(SRC, 'w', encoding='utf-8', newline='').write(s)
        back = io.open(SRC, encoding='utf-8', newline='').read()
        assert back == s, 'the bytes written are not the bytes proved'
        assert back.count('\r\n') == back.count('\n'), 'CRLF discipline broken'
        print('repairs written (%d -> %d chars)' % (n0, len(back)))
        rc = gate(back)
        proof(back)
        print('recorded-zero disclosure gate %s' % ('OK' if rc == 0 else 'FAILED'))
        return rc

    if '--gate' in sys.argv:
        assert 'function decZdGap()' in s, 'the helper is not installed'
        print('installed state proved at %d chars' % len(s))
        rc = gate(s)
        proof(s)
        print('recorded-zero disclosure gate %s' % ('OK' if rc == 0 else 'FAILED'))
        return rc

    n0 = len(s)
    assert 'decZdGap' not in s, 'this patch is already installed'
    facts = premise(s)
    print('premise from the installed bytes: %s' % facts)

    pre = {lab: s.count(crlf(old) if '\n' in old else old) for lab, old, new in EDITS}
    bad = {k: v for k, v in pre.items() if v != 1}
    assert not bad, 'anchor pre-check: %s' % bad

    for lab, old, new in EDITS:
        s = one(s, crlf(old) if '\n' in old else old, crlf(new) if '\n' in new else new, lab)

    # the figures typed into the static prose must be the ones the helper derives at run time
    assert (facts['zero'], facts['rows'], facts['rows'] - facts['zero']) == (101, 1402, 1301), facts
    assert s.count('101 of the 1,402 UC rows read 0') == 2, s.count('101 of the 1,402 UC rows read 0')
    assert s.count('101 of 1,402 rows read 0') == 1
    assert s.count('filed by 1,301 of 1,402 UCs') == 1
    assert s.count('5 whole tehsils') == 2
    print('anchors %d/%d (%d -> %d chars)' % (len(EDITS), len(EDITS), n0, len(s)))
    if '--apply' not in sys.argv:
        print('dry run - nothing written.  re-run with --apply')
        return 0

    io.open(SRC, 'w', encoding='utf-8', newline='').write(s)
    back = io.open(SRC, encoding='utf-8', newline='').read()
    assert back == s, 'the bytes written are not the bytes proved'
    assert back.count('\r\n') == back.count('\n'), 'CRLF discipline broken'
    proof(back)
    rc = gate(back)
    if rc:
        return rc
    print('index.html recorded-zero disclosure patched and byte-verified')
    print('held locally: no push_master.py, no sync, no commit, no push')
    return 0


if __name__ == '__main__':
    sys.exit(main())
