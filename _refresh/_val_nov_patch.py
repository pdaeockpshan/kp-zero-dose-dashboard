"""Patch the SNID Nov-26 validation prose into all four variants.

Payloads (VAL/VCH/VUC/VCAMP) were already swapped by _val_nov_ingest.py; the
internal build's PII-bearing VCH was restored verbatim. This script only edits
the surrounding prose, flips the awaited flag, and adds one derived helper.
Every replacement must occur exactly once per variant.
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp  # noqa: E402

EDITS = [
    # header strip (line 14)
    ('<b>Validation</b>: 20,916 children validated \u00b7 97.2% confirmed vaccinated \u00b7 7 campaigns (NID FEB 2026 to SNID Sep 2026)',
     '<b>Validation</b>: 21,709 children validated \u00b7 97.2% confirmed vaccinated \u00b7 8 campaigns (NID FEB 2026 to SNID Nov 2026)'),
    # section 3 caption (line 1305)
    ('<span class="cnt" id="s3h">20,916 children validated \u00b7 97.2% confirmed vaccinated \u00b7 7 campaigns (NID FEB 2026 to SNID Sep 2026)</span>',
     '<span class="cnt" id="s3h">21,709 children validated \u00b7 97.2% confirmed vaccinated \u00b7 8 campaigns (NID FEB 2026 to SNID Nov 2026)</span>'),
    # validation tab hint (line 1709)
    ('20,916 children validated on 2,960 forms in 795 UCs, 37 districts \u00b7 7 campaigns (NID FEB 2026, NID APR 2026, SNID May 2026, KP-Special-1-Jul 2026, KP Special Aug 2026, KP Special Aug-Sep 2026-3, SNID Sep 2026) \u00b7 entries 20-Jan-2026 to 18-Nov-2026. The 18-Nov-2026 combined export completes the SNID Sep-26 exercise \u2014 3,291 children on 516 forms in two activity batches; SNID Nov-26 validation has not started.',
     '21,709 children validated on 3,077 forms in 797 UCs, 37 districts \u00b7 8 campaigns (NID FEB 2026, NID APR 2026, SNID May 2026, KP-Special-1-Jul 2026, KP Special Aug 2026, KP Special Aug-Sep 2026-3, SNID Sep 2026, SNID Nov 2026) \u00b7 entries 20-Jan-2026 to 07-Dec-2026. The 07-Dec-2026 combined export adds SNID Nov-26 \u2014 781 children on 113 forms in 96 UCs and 12 districts, 773 confirmed vaccinated (99.0%), plus 12 late entries that carry SNID Sep-26 to 3,303 children on 520 forms.'),
    # home three-questions subtitle (line 1214)
    ('and its validation return has not started \u00b7 click a question',
     'and its validation return of 07-Dec-2026 is in \u00b7 click a question'),
    # zero-dose overview notes (line 1691)
    ('and its validation return has not started. Nov is therefore compared on reported ZDs only',
     'and its validation return of 07-Dec-2026 is in (99.0% of checked children confirmed vaccinated). Nov is therefore compared on reported ZDs only'),
    # Zero Dose hub header (line 2911)
    ('its province-wide covered figure is a post-campaign return awaited, LQAS is in and validation has not started.',
     'its province-wide covered figure is a post-campaign return awaited, LQAS is in and the SNID Nov-26 validation return of 07-Dec-2026 is in.'),
    # campaign drill note (line 4130)
    ('its validation has not started; its digitization return of 23-Nov-2026 is in for the 9 comparison-report districts.',
     'its validation return of 07-Dec-2026 is in; its digitization return of 23-Nov-2026 is in for the 9 comparison-report districts.'),
    # chart 1 data + caption (4281/4290)
    (' const vNovN=null, vNovF=null; // SNID Nov-26 validation has not started',
     ' const nvVA=novValAgg(), vNovN=nvVA?nvVA.n:null, vNovF=nvVA?nvVA.f:null; // SNID Nov-26 validation return of 07-Dec-2026'),
    ("'its validation has not started. '",
     "'its validation return of 07-Dec-2026 is in ('+pc(nvVA?nvVA.p:null)+' of '+fmt(vNovN)+' checked children confirmed vaccinated). '"),
    ("+' in Sept'):'')+'. '+(VCAMP.filter(x=>!x.z).length?('Other validation campaigns ('+VCAMP.filter(x=>!x.z).map(x=>x.l).join(', ')+') have no matching reported/covered campaign.'):'');",
     "+' in Sept'):'')+(vNovN!=null?(' and '+fmt(vNovN)+' in Nov'):'')+'. '+(VCAMP.filter(x=>!x.z&&x.l!==HZNOVCP).length?('Other validation campaigns ('+VCAMP.filter(x=>!x.z&&x.l!==HZNOVCP).map(x=>x.l).join(', ')+') have no matching reported/covered campaign.'):'');"),
    # insight sentence (4330)
    ('its LQAS and still-missed returns are in and validation has not started. ',
     'its LQAS and still-missed returns are in and its validation return of 07-Dec-2026 is in (${pc(nvVA?nvVA.p:null)} of ${fmt(vNovN)} checked children confirmed vaccinated). '),
    # awaited flag
    ('const HZNOVRET={dig:true,val:false}; // SNID Nov-26 post-campaign returns: dig on since the 23-Nov-2026 IDIMS return; the 07-Dec district close-out carries its covered figure',
     'const HZNOVRET={dig:true,val:true}; // SNID Nov-26 post-campaign returns: dig on since the 23-Nov-2026 IDIMS return, validation in from the 07-Dec-2026 combined export; the 07-Dec district close-out carries its covered figure'),
    # c3 deck validation aggregate prefers Nov (8474)
    (" const R=V.filter(r=>/^SNID Sep 2026$/i.test(r.cp||'')),o={n:0,vy:0,vn:0,vx:0,ucs:new Set()};",
     " const NOV=V.filter(r=>r.cp==='SNID Nov 2026'),R=NOV.length?NOV:V.filter(r=>/^SNID Sep 2026$/i.test(r.cp||'')),o={n:0,vy:0,vn:0,vx:0,ucs:new Set(),cp:NOV.length?'SNID Nov 2026':'SNID Sep 2026'};"),
    # c3 deck zero-dose slide (8794, 8803, 8830, 8850)
    ("{l:'Validated',v:n0(VL.n),s:n0(VL.nuc)+' UCs, Sept 2026 validation'},",
     "{l:'Validated',v:n0(VL.n),s:n0(VL.nuc)+' UCs, '+VL.cp+' validation'},"),
    (". Sept-26 validation confirmed '+p1(VL.pct)+' of checked children as vaccinated; SNID Nov-26 validation has not started.'",
     ". '+(VL.cp==='SNID Nov 2026'?'SNID Nov-26':'SNID Sept-26')+' validation confirmed '+p1(VL.pct)+' of checked children as vaccinated.'"),
    ("covered, and SNID Nov-26 validation has not started.'",
     "covered, and its SNID Nov-26 validation confirmed '+p1(VL.pct)+' of '+n0(VL.n)+' checked children as vaccinated.'"),
    ("['Zero-dose validation','SNID Sep 2026 validation export','18-Nov-2026','UC'],",
     "['Zero-dose validation','SNID Nov 2026 validation export, combined form 200','07-Dec-2026','UC'],"),
    # zreg strip caption (18702/18705)
    (", and validation has not started':'LQAS is in and validation has not started; coverage is the 07-Dec district close-out at district grain';",
     ", and the SNID Nov-26 validation return of 07-Dec-2026 is in':'LQAS and the SNID Nov-26 validation return of 07-Dec-2026 are in; coverage is the 07-Dec district close-out at district grain';"),
    ('LQAS is in; its validation has not started and the UC-grain covered return has not followed.',
     'LQAS and the SNID Nov-26 validation return of 07-Dec-2026 are in; the UC-grain covered return has not followed.'),
    # plate caption (19167)
    ('LQAS is in and validation has not started; SNID Sept-26 remains the last round measured at UC grain.',
     'LQAS and the SNID Nov-26 validation return of 07-Dec-2026 are in; SNID Sept-26 remains the last round measured at UC grain for covered figures.'),
    # round-brief caveat (23023)
    ('var CAV="Caveat: SNID Nov-26 has no covered figure yet \u2014 it is read on its UC target, LQAS and still-missed returns; validation has not started. Sept-26 coverage is the round\'s own self-reported export, not yet confirmed.";',
     'var CAV=(function(){var v=(typeof novValAgg===\'function\')?novValAgg():null;return "Caveat: SNID Nov-26 has no covered figure yet \u2014 it is read on its UC target, LQAS and still-missed returns; its validation return of 07-Dec-2026 is in ("+(v?(Math.round(v.p*10)/10).toFixed(1)+\'% of \'+fmt(v.n)+\' checked children confirmed vaccinated\':\'no records\')+\"). Sept-26 coverage is the round\'s own self-reported export, not yet confirmed.";})();'),
    # programme-brief caveat (23387)
    ("'; validation has not started. Sept-26 covered figures \u2014 '",
     "'; its validation return of 07-Dec-2026 is in ('+p1((function(){var v=novValAgg();return v?v.p:null;})())+' of '+n0((function(){var v=novValAgg();return v?v.n:null;})())+' checked children confirmed vaccinated). Sept-26 covered figures \u2014 '"),
    # district-brief caveat (23712/23713)
    ("function P1(v){return v==null?'\u2013':(Math.round(v*10)/10).toFixed(1)+'%';}\r\nvar CAV='Caveat: SNID Nov-26 has no covered figure yet \u2014 its coverage is read on the UC target, with LQAS and still-missed returns; validation has not started. Sept-26 coverage is the round\\'s own self-reported export, not confirmed.';",
     "function P1(v){return v==null?'\u2013':(Math.round(v*10)/10).toFixed(1)+'%';}\r\nvar NVA=(typeof novValAgg==='function')?novValAgg():null;\r\nvar CAV='Caveat: SNID Nov-26 has no covered figure yet \u2014 its coverage is read on the UC target, with LQAS and still-missed returns; its validation return of 07-Dec-2026 is in ('+P1(NVA?NVA.p:null)+' of '+N(NVA?NVA.n:null)+' checked children confirmed vaccinated). Sept-26 coverage is the round\\'s own self-reported export, not confirmed.';"),
    # district validation text (24000)
    ("', across '+v.u+' UCs. SNID Nov-26 validation has not started.'",
     "', across '+v.u+' UCs. SNID Nov-26 validation is in.'"),
    # zreg notes (25009, 25150, 25220, 25221)
    ("['Validated','Zero-dose validation register: 8 activities, entries 20-Jan-2026 to 18-Nov-2026. Confirmed = validator saw the child vaccinated.'],",
     "['Validated','Zero-dose validation register: '+VCPS.length+' campaigns, entries 20-Jan-2026 to 07-Dec-2026. Confirmed = validator saw the child vaccinated.'],"),
    ("Four advance-report rounds plus four special activities have register rows.'",
     "Five 2026 rounds carry a recorded count alongside their validation rows; the three special activities are validation-only.'"),
    ("['Validated','Zero-dose validation register: 7 activities, entries 20-Jan-2026 to 18-Nov-2026. Four map to advance-report rounds; KP-Special-1-Jul, KP Special Aug and KP Special Aug-Sep-3 are validation-only and show no recorded or covered figure.'],",
     "['Validated','Zero-dose validation register: '+VCPS.length+' campaigns, entries 20-Jan-2026 to 07-Dec-2026. Five 2026 rounds carry a recorded count; KP-Special-1-Jul, KP Special Aug and KP Special Aug-Sep-3 are validation-only and show no recorded or covered figure.'],"),
    ("['Freshness','The live IDIMS validation activity has continued past the register\\u2019s last entry. This deck prints the register as published; a newer export would move only the validated columns.']",
     "['Freshness','Validation rows are current to the 07-Dec-2026 combined export; a later export would move only the validated columns.']"),
    # zreg campaign/VALMAP link (24346): the ADV 'SNID Nov 2026' row must carry validation
    ("var VALMAP={'NIDAPR2026':'NID Apr 26','NIDFEB2026':'NID Feb 26','SNIDMAY2026':'SNID May 2026','SNIDSEP2026':'SNID Sept 2026','SNIDNOVEMBER2026':'SNID Nov 2026'};",
     "var VALMAP={'NIDAPR2026':'NID Apr 26','NIDFEB2026':'NID Feb 26','SNIDMAY2026':'SNID May 2026','SNIDSEP2026':'SNID Sept 2026','SNIDNOV2026':'SNID Nov 2026'};"),
    # synergy side-by-side notices (25717, 25782)
    ('carries a district-grain covered figure; its validation has not started. Deselect a campaign',
     'carries a district-grain covered figure; its SNID Nov-26 validation return of 07-Dec-2026 is in. Deselect a campaign'),
    ('the digitization return of 23-Nov-2026 is in for the 9 comparison-report districts, and validation has not started. ',
     'the digitization return of 23-Nov-2026 is in for the 9 comparison-report districts, and the SNID Nov-26 validation return of 07-Dec-2026 is in. '),
    ('with the UC-grain return still awaited; its validation has not started. ',
     'with the UC-grain return still awaited; its SNID Nov-26 validation return of 07-Dec-2026 is in. '),
]

HELPER_ANCHOR = 'function novzdD(){if(novzdD._c)return novzdD._c;const o={};novzdRows().forEach(r=>{const k=String(r.d||\'\').toUpperCase().replace(/[^A-Z0-9]/g,\'\');if(!k)return;const g=o[k]=o[k]||{d:r.d,dv:r.dv,rep:0,cov:0};g.rep+=r.rep||0;g.cov+=(r.cov||0);});Object.keys(o).forEach(k=>{const g=o[k];g.p=g.rep?g.cov/g.rep*100:null;});novzdD._c=o;return o;}'
HELPER = HELPER_ANCHOR + '\r\n' + (
    "function novValAgg(){const rs=(typeof VAL!=='undefined'?VAL:[]).filter(r=>r.cp==='SNID Nov 2026');"
    "if(!rs.length)return null;let n=0,vy=0,vn=0,f=0;const U=new Set(),DS=new Set();"
    "rs.forEach(r=>{n+=r.n||0;vy+=r.vy||0;vn+=r.vn||0;f+=r.f||0;U.add(r.c);DS.add(r.d);});"
    "return {n,f,vy,vn,u:U.size,dists:DS.size,p:n?vy/n*100:null};}")


def apply(v, write):
    text = v.text
    for old, new in EDITS:
        n = text.count(old)
        v.require(n == 1, 'edit anchor found %d times: %r' % (n, old[:90]))
        text = text.replace(old, new)
    v.require(text.count(HELPER_ANCHOR) == 1, 'novzdD anchor not unique')
    text = text.replace(HELPER_ANCHOR, HELPER)
    v.text = text
    v.require('validation has not started' not in text, 'stale "validation has not started" remains')
    dp.assert_crlf(v)


def main(write):
    cfg, vs = dp.load_variants()
    for v in vs:
        apply(v, write)
        print(v.rel, 'edited')
    if not write:
        print('dry run - nothing written')
        return
    dp.check_identical(cfg, vs)
    dp.write_variants(vs)
    print('written', [(v.rel, len(v.text)) for v in vs])


if __name__ == '__main__':
    main('--write' in sys.argv)
