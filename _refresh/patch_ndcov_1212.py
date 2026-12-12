# -*- coding: utf-8 -*-
"""Patch the NID Dec-26 day-1 coverage card and the extended-age modality
into all four dashboard variants.

- embeds const NDCOV (out/ndcov_1212.json) next to the other payloads
- adds cardNDCOV (KPI strip + district table + CSV) under the live NID Dec-26
  readiness grid on the Pre-campaign tab
- calls renderNDCOV() from the NID Dec-26 branch of setTab
- states the modality change: Peshawar & Khyber 0-10 years, others under 5
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dashpatch
import srcutil

cfg = srcutil.load_sources()
N = json.load(open(os.path.join(HERE, 'out', 'ndcov_1212.json'), encoding='utf-8'))
PAYLOAD = srcutil.dumps(N)
assert N['asof'] == '2026-12-12' and len(N['d']) == 37 and N['tot'][4] == 6320

CARD = ('<div class="card" id="cardNDCOV" style="margin-bottom:16px">'
        '<div class="tblhdr"><h3 style="margin:0">NID Dec-26 coverage &mdash; as districts file it (day 1)</h3>'
        '<span class="cnt" id="cntNDCOV"></span><span style="flex:1"></span>'
        '<button class="btn" id="btnNDCOVcsv" title="District-wise NID Dec-26 day-1 coverage from the EOC Reports summary-reported-coverage page">Download (CSV)</button></div>'
        '<div class="hint" id="ndcovHint"></div>'
        '<div class="kpis">'
        '<div class="card"><div class="kl">Children vaccinated</div><div class="kv" id="ndc1">&ndash;</div><div class="ks" id="ndc1s"></div></div>'
        '<div class="card"><div class="kl">% of overall target</div><div class="kv" id="ndc2">&ndash;</div><div class="ks" id="ndc2s"></div></div>'
        '<div class="card"><div class="kl">Districts filed</div><div class="kv" id="ndc3">&ndash;</div><div class="ks" id="ndc3s"></div></div>'
        '<div class="card"><div class="kl">Houses visited</div><div class="kv" id="ndc4">&ndash;</div><div class="ks" id="ndc4s"></div></div>'
        '</div><div class="scroll"><table id="tNDCOV"></table></div><div class="cap" id="capNDCOV"></div></div>')

FUNC = r"""// ---------- NID Dec-26 coverage: day-1 snapshot from EOC Reports ----------
function renderNDCOV(){
 const C=(typeof NDCOV!=='undefined'&&NDCOV)||null;
 if(!el('cardNDCOV'))return;
 if(!C||!(C.d||[]).length){el('cntNDCOV').textContent='no coverage snapshot loaded';el('ndcovHint').textContent='';el('tNDCOV').innerHTML='';el('capNDCOV').textContent='';return;}
 const R=C.d.map(a=>({d:a[0],dv:a[1],mp:a[2],tg:a[3],v:a[4],hp:a[5],hv:a[6],hh:a[7],ac:a[8]}));
 const n=R.length, filed=R.filter(r=>r.v>0).length;
 const tv=R.reduce((a,r)=>a+r.v,0), tt=R.reduce((a,r)=>a+r.tg,0), tm=R.reduce((a,r)=>a+r.mp,0);
 const thp=R.reduce((a,r)=>a+(r.hp||0),0), thv=R.reduce((a,r)=>a+(r.hv||0),0), thd=R.reduce((a,r)=>a+(r.hh||0),0), tha=R.reduce((a,r)=>a+(r.ac||0),0);
 const pct=tt?tv/tt*100:null;
 el('ndcovHint').innerHTML='<b>'+esc(C.camp||'NID Dec-26')+'</b> coverage as districts file it to <b>EOC Reports</b> (summary reported coverage), read <b>'+esc(C.read||C.asof)+'</b> \u2014 <b>'+filed+' of '+n+'</b> districts carry a vaccination figure so far. A day-1 point-in-time snapshot, not a closed round.';
 el('ndc1').innerHTML='<b>'+fmt(tv)+'</b>';
 el('ndc1s').textContent='children vaccinated across the province';
 el('ndc2').innerHTML=pct==null?'\u2013':'<b>'+pct.toFixed(2)+'%</b>';
 el('ndc2s').textContent='of the report\u2019s overall target ('+fmt(tt)+')';
 el('ndc3').innerHTML='<b>'+filed+'</b> / '+n;
 el('ndc3s').textContent='districts with a figure filed';
 el('ndc4').innerHTML='<b>'+fmt(thv)+'</b>';
 el('ndc4s').textContent='houses visited of '+fmt(thp)+' planned in the MP';
 const zero='<span class="cnt">0</span>';
 const cols=[
  {k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'},
  {k:'dv',l:'Division'},
  {k:'mp',l:'MP target',n:1,f:x=>fmt(x.mp)},
  {k:'tg',l:'Overall target',n:1,f:x=>fmt(x.tg)},
  {k:'v',l:'Vaccinated',n:1,f:x=>x.v?fmt(x.v):zero},
  {k:'p',l:'% of overall',n:1,f:x=>x.tg?((x.v/x.tg*100).toFixed(2)+'%'):'\u2013',sv:x=>x.tg?x.v/x.tg:-1},
  {k:'hp',l:'Houses planned',n:1,f:x=>x.hp==null?'\u2013':fmt(x.hp)},
  {k:'hv',l:'Houses visited',n:1,f:x=>x.hv==null?'\u2013':fmt(x.hv)},
  {k:'hh',l:'Vaccinated on HH campaign days',n:1,f:x=>x.hh?fmt(x.hh):zero},
  {k:'ac',l:'Vaccinated on campaign days (all)',n:1,f:x=>x.ac?fmt(x.ac):zero}
 ];
 const tot={cell:{d:esc('Total \u2014 '+n+' districts'),dv:'',mp:fmt(tm),tg:fmt(tt),v:fmt(tv),p:pct==null?'\u2013':pct.toFixed(2)+'%',hp:fmt(thp),hv:fmt(thv),hh:fmt(thd),ac:fmt(tha)}};
 drawTable('tNDCOV',cols,R,'v',-1,null,tot);
 el('cntNDCOV').textContent=n+' districts \u00b7 day 1 \u00b7 read '+esc(C.read||C.asof);
 el('capNDCOV').textContent='Source: EOC Reports, Summary reported coverage (campaign DEC-26-1, NID DEC 26; province KP, district view), read '+C.read+'. The report\u2019s Export endpoint returns only the KP aggregate row, so these rows were scraped from the portal\u2019s district view. '+filed+' of '+n+' districts carry a vaccination figure: '+fmt(tv)+' children of the report\u2019s '+fmt(tt)+' overall target ('+(pct==null?'\u2013':pct.toFixed(2)+'%')+'). Overall Target is the report\u2019s own column; its MP target column is still the 0\u201311 and 12\u201359 month bands, and neither is the NID tab\u2019s administrative plan target. A zero means the district\u2019s row still prints zero in the portal \u2014 on day 1 that is a district that has not filed yet, not measured zero coverage. Peshawar and Khyber run the extended 0\u201310 year age band this round; every other district runs the usual under-5 band.';
 el('btnNDCOVcsv').onclick=()=>cqCSV('NID_Dec-26_day1_coverage_district',['District','Division','MP target','Overall target','Children vaccinated','% of overall target','Houses planned (MP)','Houses visited','Vaccinated on HH campaign days','Vaccinated on campaign days (all)'],R.map(r=>[r.d,r.dv,r.mp,r.tg,r.v,r.tg?Math.round(r.v/r.tg*10000)/100:'',r.hp==null?'':r.hp,r.hv==null?'':r.hv,r.hh,r.ac]),'_KP');
}
// ---------- NID Dec-26 readiness: the live NEAP grid ----------"""
FUNC = FUNC.replace('\n', '\r\n')

_, vs = dashpatch.load_variants(cfg)
for v in vs:
    dashpatch.assert_crlf(v)
    v.require(v.text.count('cardNDCOV') == 0, 'cardNDCOV already present')

    # 1) payload next to the other Dec-26 consts
    anchor = '\nconst MPQA = '
    v.require(v.text.count(anchor) == 1, 'MPQA anchor')
    v.text = v.text.replace(anchor, '\nconst NDCOV = ' + PAYLOAD + ';\r\nconst MPQA = ', 1)

    # 2) card under the readiness grid hint
    anchor = '<div class="hint" id="decHint"></div>\r\n'
    v.require(v.text.count(anchor) == 1, 'decHint anchor')
    v.text = v.text.replace(anchor, anchor + CARD + '\r\n', 1)

    # 3) renderer before the NEPD renderer
    anchor = '// ---------- NID Dec-26 readiness: the live NEAP grid ----------'
    v.require(v.text.count(anchor) == 1, 'renderNEPD comment anchor')
    v.text = v.text.replace(anchor, FUNC, 1)

    # 4) call it from the live-round branch of setTab
    anchor = 'renderNEPD(); renderDEC(); return;'
    v.require(v.text.count(anchor) == 1, 'setTab call anchor')
    v.text = v.text.replace(anchor, 'renderNEPD(); renderNDCOV(); renderDEC(); return;', 1)

    # 5) modality wording
    a = 'NID Dec-2026 is the next round: <b>Saturday 12 December 2026</b>, whole KP.'
    v.require(v.text.count(a) == 1, 'NID hint anchor')
    v.text = v.text.replace(a, a + ' <b>Peshawar and Khyber</b> run the extended age band <b>0&ndash;10 years</b> this round; every other district runs the usual <b>under-5</b> band.', 1)

    a = "'administrative target (children under 5)'"
    v.require(v.text.count(a) == 1, 'nd3s anchor')
    v.text = v.text.replace(a, "'administrative plan target \\u00b7 Peshawar & Khyber 0\\u201310 years, others under 5'", 1)

    a = 'Plan target per district (administrative, not the EPI household target)'
    v.require(v.text.count(a) == 1, 'nd3 footnote anchor')
    v.text = v.text.replace(a, a + ' \\u2014 Peshawar & Khyber are planned for the extended 0\\u201310 band this round, all other districts under 5.', 1)

    a = 'the countdown calendar, a readiness chart and the district map.'
    v.require(v.text.count(a) == 1, 'hub header anchor')
    v.text = v.text.replace(a, 'the countdown calendar, a readiness chart, the district map and the day-1 coverage districts file to EOC Reports.', 1)

    dashpatch.assert_crlf(v)
    assert v.text.count('cardNDCOV') == 2
    assert v.text.count('const NDCOV = ') == 1
    assert v.text.count('renderNDCOV()') == 2

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_ndcov_1212')
