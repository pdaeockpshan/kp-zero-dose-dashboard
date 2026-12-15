# -*- coding: utf-8 -*-
"""Patch the refusal cluster / still-refusal PMC registers into the SBC section.

Adds const REFC (from _refresh/out/refc.json), a fifth SBC view that follows the
shared campaign / division / district / tehsil / UC / search filters, and its own
scope-named CSV + Excel exports. Every edit is anchored on a string that must occur
exactly once in index.html, so a partially-applied patch cannot slip through.

Person names never enter the payload: the extractor drops the AIC-name and team-name
columns, and this patch only ever renders district / tehsil / UC text.

The aggregates reuse the module's own sum(rs,k) -> {n,v}, so a campaign with no covered
figure filed reads as a dash instead of the zero the cell would otherwise fall back to.
"""

import io
import json
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
P = ROOT / "index.html"
PAY = json.loads((HERE / "out" / "refc.json").read_text(encoding="utf-8"))

assert len(PAY["clusters"]) == 1124, len(PAY["clusters"])
assert len(PAY["pmcs"]) == 976, len(PAY["pmcs"])
assert [c["id"] for c in PAY["campaigns"]] == ["2026-05-snid", "2026-09-snid", "2026-11-snid"]
assert PAY["src"] == "Ref Clusters & PMCs May to Nov 2026.xlsx"
# The extractor already proved every district / tehsil / UC cell against the UC administrative
# register; this only re-checks that no free text or stray punctuation survived into what the page renders.
GEO_CHARS = re.compile(r"[^A-Za-z0-9 \-/'().]")
for row in PAY["clusters"] + PAY["pmcs"]:
    for cell in (row[2], row[3], row[4]):
        assert not GEO_CHARS.search(cell), row
    assert re.match(r"^[A-Z0-9 \-/'().]+$", row[2]), row          # districts stay uppercase
    assert all(v is None or (isinstance(v, int) and v >= 0) for v in row[5:]), row
assert "\r" not in PAY["read"] and "\n" not in PAY["src"]

BLOCK = "const REFC=" + json.dumps(PAY, ensure_ascii=True, separators=(",", ":")) + ";"
assert BLOCK.count("\n") == 0 and "</scr" not in BLOCK.lower()

CSS = (
    "#sbcRefusalView .sbc-bar-row{grid-template-columns:112px 1fr 62px}"
    "#p-sbc .sbc-ref-flag{color:#a8452f;font-weight:700}"
    "#p-sbc .sbc-ref-link{border:0;background:transparent;color:#5b4284;text-align:left;padding:0;cursor:pointer;font-weight:700}"
    "@media(max-width:500px){#sbcRefusalView .sbc-bar-row{grid-template-columns:96px 1fr 54px}}"
)

VIEW = (
    ' <div id="sbcRefusalView" hidden>\n'
    '  <div class="sbc-actions"><button class="btn" id="sbcRefusalCSV" type="button"></button>'
    '<button class="btn" id="sbcRefusalExcel" type="button"></button></div>\n'
    '  <p class="sbc-caption">CSV and workbook follow the campaign, year, location and search filters. '
    'Barrier and resolution belong to the barrier register and do not narrow these two registers.</p>\n'
    '  <div id="sbcRefusalNote" class="sbc-note warning"></div>\n'
    '  <div id="sbcRefusalKpis" class="sbc-kpis"></div>\n'
    '  <div class="sbc-grid"><div class="sbc-card"><h3>Clusters reported, by district</h3>'
    '<p class="sbc-caption">Top ten districts in the selected refusal cluster register. Cluster counts are '
    'not children and are not the barrier records above.</p><div id="sbcRefusalCBars" class="sbc-bars"></div>'
    '</div><div class="sbc-card"><h3>Still-refusal PMCs, by district</h3>'
    '<p class="sbc-caption">Top ten districts by PMCs still recorded as refusal in the selected campaign.</p>'
    '<div id="sbcRefusalPMCBars" class="sbc-bars"></div></div></div>\n'
    '  <div class="sbc-card"><h3>District roll-up</h3>'
    '<p class="sbc-caption">Every figure is the sum of the rows in view; the percentages are computed on '
    'those same sums, never on a campaign target. Select a district to narrow every view to it.</p>'
    '<div class="sbc-table"><table id="sbcRefusalDistrictTable"></table></div></div>\n'
    '  <div class="sbc-card"><h3>Refusal cluster register (campaign x UC)</h3>'
    '<p class="sbc-caption" id="sbcRefusalCount"></p>'
    '<div class="sbc-table"><table id="sbcRefusalClusterTable"></table></div></div>\n'
    '  <div class="sbc-card"><h3>Still-refusal PMC register (campaign x UC)</h3>'
    '<div class="sbc-table"><table id="sbcRefusalPmcTable"></table></div></div>\n'
    '  <div class="sbc-card"><h3>Register footprint by campaign</h3>'
    '<p class="sbc-caption">One line per imported refusal campaign, narrowed by the year and location filters '
    'only. Campaigns differ in reporting footprint, so these rows are register sizes and are not comparable '
    'rates; they are never added together.</p>'
    '<div class="sbc-table"><table id="sbcRefusalFootTable"></table></div></div>\n'
    ' </div>\n'
)

JS = r"""
const rDist=v=>{const a=aliases[norm(v)]||v;return dnames[norm(a)]||a||'District not matched';};
const refcC=REFC.clusters.map(r=>{const d=rDist(r[2]);return {cp:r[0],c:String(r[1]),_d:d,_dv:D2DV[d]||'Unmapped',_t:r[3],_u:r[4],repC:r[5],repCh:r[6],covC:r[7],covCh:r[8],src:r[9]};});
const refcP=REFC.pmcs.map(r=>{const d=rDist(r[2]);return {cp:r[0],c:String(r[1]),_d:d,_dv:D2DV[d]||'Unmapped',_t:r[3],_u:r[4],still:r[5],cov:r[6],src:r[7]};});
const rsel=(s,v)=>s===null||[...s].some(x=>norm(x)===norm(v));
const rtext=r=>[r._d,r._t,r._u,r.c].join(' ').toLowerCase();
function rgeo(kind){const rs=kind==='p'?refcP:refcC;return rs.filter(r=>selected(state.div,r._dv)&&selected(state.dist,r._d)&&rsel(state.teh,r._t)&&rsel(state.uc,r._u)&&(!state.q||rtext(r).includes(state.q.toLowerCase())));}
function rscoped(kind){return rgeo(kind).filter(r=>r.cp===state.cp);}
const rn=(a,b)=>a.v==null||!b.v?'—':(a.v/b.v*100).toFixed(1)+'%';
const rnp=(a,b)=>a==null||!b?'—':(a/b*100).toFixed(1)+'%';
const rvc=(key,tot,lbl)=>r=>N(r[key].v)+'<br><small>'+r[key].n+'/'+r[tot]+' '+lbl+'</small>';
function rstats(cs,ps){return {cN:cs.length,cD:new Set(cs.map(r=>r._d)).size,cSrc:sum(cs,'src'),repC:sum(cs,'repC'),covC:sum(cs,'covC'),repCh:sum(cs,'repCh'),covCh:sum(cs,'covCh'),excC:cs.filter(r=>r.covC!=null&&r.repC!=null&&r.covC>r.repC).length,excH:cs.filter(r=>r.covCh!=null&&r.repCh!=null&&r.covCh>r.repCh).length,pN:ps.length,pD:new Set(ps.map(r=>r._d)).size,pSrc:sum(ps,'src'),still:sum(ps,'still'),pcov:sum(ps,'cov')};}
function rdistricts(cs,ps){return [...new Set(cs.map(r=>r._d).concat(ps.map(r=>r._d)))].map(d=>Object.assign({d:d},rstats(cs.filter(r=>r._d===d),ps.filter(r=>r._d===d)))).sort((a,b)=>(b.still.v??-1)-(a.still.v??-1)||(b.repC.v??-1)-(a.repC.v??-1)||a.d.localeCompare(b.d));}
function rfootRows(){const cg=rgeo('c'),pg=rgeo('p');return REFC.campaigns.filter(c=>!state.year||String(c.year)===state.year).map(c=>{const a=cg.filter(r=>r.cp===c.id),b=pg.filter(r=>r.cp===c.id);return Object.assign({label:c.label+(c.id===state.cp?' — selected':''),order:c.year*12+c.month,notes:(c.notes||[]).map(n=>({'covered_clusters_not_filed':'covered clusters unfilled','covered_children_not_filed':'covered children unfilled','pmc_covered_all_literal_zero':'PMC covered filed as 0','covered_exceeds_reported':'covered above reported in '+N(c.excessClusterGroups)+' rows'}[n]||n)).join(' · ')||'filed as expected'},rstats(a,b));}).sort((a,b)=>b.order-a.order);}
function rbars(id,rs,key){const vs=rs.map(r=>r[key].v||0),mx=Math.max(1,...vs);$(id).innerHTML=rs.length?rs.map((r,i)=>'<div class="sbc-bar-row"><span>'+E(r.d)+'</span><div class="sbc-bar-track"><div class="sbc-bar-fill" style="width:'+Math.round(vs[i]/mx*100)+'%"></div></div><b>'+N(vs[i])+'</b></div>').join(''):'<div class="sbc-empty">No refusal rows match these filters.</div>';}
function rkpis(s){return [['Refusal cluster rows',N(s.cN),N(s.cD)+' districts · '+N(s.cSrc.v)+' team-level reports folded into them'],['Clusters reported',N(s.repC.v),s.repC.n+'/'+s.cN+' rows carry a reported-cluster figure'],['Clusters covered',N(s.covC.v),s.covC.n+'/'+s.cN+' rows filed · '+rn(s.covC,s.repC)+' of clusters reported'],['Children in reported clusters',N(s.repCh.v),N(s.covCh.v)+' covered · '+rn(s.covCh,s.repCh)+' of reported children'],['Still-refusal PMCs',N(s.still.v),N(s.pN)+' coded-UC rows · '+N(s.pD)+' districts'],['PMCs covered after follow-up',N(s.pcov.v),s.pcov.n+'/'+s.pN+' rows filed · '+rn(s.pcov,s.still)+' of still-refusal PMCs']].map(([l,v,h])=>'<div class="sbc-kpi"><small>'+E(l)+'</small><b>'+E(v)+'</b><span>'+E(h)+'</span></div>').join('');}
function rwarn(meta,s){const w=[];
 if(!meta.id)w.push('The refusal workbook has no tab for '+meta.label+'. The imported refusal registers cover '+REFC.campaigns.map(c=>c.label).join(', ')+'; a blank here means the campaign was not reported to this workbook, not that no refusal took place.');
 (meta.notes||[]).forEach(n=>{
  if(n==='covered_clusters_not_filed')w.push('Covered clusters are blank in the source for '+meta.label+', so they read as — here. A blank cell is an unfilled report, not zero coverage.');
  if(n==='covered_children_not_filed')w.push('Covered children are unfilled for the same reason in '+meta.label+'; the reported-cluster figures are still filed.');
  if(n==='pmc_covered_all_literal_zero')w.push('The still-refusal PMC register files a literal 0 covered for every '+meta.label+' row while the cluster register leaves covered blank. Both are published exactly as reported, so the two registers disagree.');
  if(n==='covered_exceeds_reported')w.push(meta.label+': '+N(s.excC)+' UC rows file more covered clusters and '+N(s.excH)+' more covered children than they report clusters or children, including rows reporting zero clusters. Those figures are published as filed and flagged in the register below — nothing is capped, because the register is the record.');});
 return w;}
function rrows(){const ps={};rscoped('p').forEach(r=>{ps[r.c]=r;});const seen=new Set();const out=rscoped('c').map(r=>{const p=ps[r.c];if(p)seen.add(r.c);return [cp().label,r._d,r._t,r._u,r.c,r.repC,r.covC,r.repCh,r.covCh,r.src,p?p.still:'',p?p.cov:'',p?p.src:''];});
 rscoped('p').forEach(p=>{if(!seen.has(p.c))out.push([cp().label,p._d,p._t,p._u,p.c,'','','','',0,p.still,p.cov,p.src]);});
 return out.map(r=>r.map(safe));}
const RH=['Campaign','District','Tehsil','UC','UC code','Clusters reported','Clusters covered','Children reported','Children covered','Team reports','PMCs still refusal','PMCs covered','PMC source rows'];
function rscale(full){const a=[];for(const [k,l] of [['div','Division'],['dist','District'],['teh','Tehsil'],['uc','UC']])if(state[k]!==null){const v=[...state[k]].sort();a.push(l+': '+(!v.length?'none':!full&&v.length>3?v.length+' selected':v.join(', ')));}if(state.q)a.push('Search: '+state.q);return a.join(' · ')||'All reporting areas';}
function rstem(){const s=rscale(true),h=[...s].reduce((a,c)=>((a*31+c.charCodeAt(0))>>>0),0).toString(16);return 'SBC_refusal_'+state.cp+'_'+s.replace(/[^a-z0-9]+/gi,'_').slice(0,110)+(s.length>110?'_'+h:'')+'_read-'+String(REFC.read).slice(0,10);}
function rsheets(){const ds=rdistricts(rscoped('c'),rscoped('p'));return [
 {sheet:'Refusal clusters and PMCs',H:RH,rows:rrows()},
 {sheet:'District roll-up',H:['District','Cluster rows','Team reports','Clusters reported','Clusters covered','Cluster rows with covered filed','Children reported','Children covered','PMC rows','PMCs still refusal','PMCs covered'],rows:ds.map(r=>[r.d,r.cN,r.cSrc.v,r.repC.v,r.covC.v,r.covC.n,r.repCh.v,r.covCh.v,r.pN,r.still.v,r.pcov.v].map(safe))},
 {sheet:'Campaign footprint',H:['Campaign','Cluster rows','Team reports','Clusters reported','Clusters covered','Children reported','Children covered','PMC rows','PMCs still refusal','PMCs covered','Register notes'],rows:rfootRows().map(r=>[r.label,r.cN,r.cSrc.v,r.repC.v,r.covC.v,r.repCh.v,r.covCh.v,r.pN,r.still.v,r.pcov.v,r.notes].map(safe))},
 {sheet:'Definitions and sources',H:['Item','Detail'],rows:[['Workbook',REFC.src],['Source read (PKT)',REFC.read],['Selected campaign',cp().label],['Selected scope',rscale(true)],['Grain','Campaign x coded UC. A cluster row folds every team-level report filed for that UC, so rows are not unique clusters and not children.'],['Person data','The source lists an AIC name and a team name per row. Neither column is extracted, stored or rendered; only the count of folded source rows is kept.'],['Blank vs zero','A blank covered cell means the register did not file it and reads as a dash. A 0 is a filed figure.'],['Coverage basis','Percentages are covered over reported within the rows in view. They are not campaign coverage and cannot be compared with the barrier register.'],['Excess coverage','Where covered exceeds reported the register figures stand and the row is flagged for field reconciliation.'],['Cross-campaign totals','The campaign footprint rows are never summed: reporting footprints differ.'],...REFC.notes.map(n=>['Limitation',n]),...REFC.audit.map(a=>[a.item,String(a.value)])].map(r=>r.map(safe))}];}
function refusal(){const cs=rscoped('c'),ps=rscoped('p'),s=rstats(cs,ps),found=REFC.campaigns.filter(c=>c.id===state.cp)[0],meta=found||{label:cp().label},ds=rdistricts(cs,ps),w=rwarn(meta,s);
 $('sbcScope').textContent='Refusal registers — '+cp().label+' — '+rscale()+' — '+N(s.cN)+' cluster rows and '+N(s.pN)+' still-refusal PMC rows in this view, read '+REFC.read+'. These are cluster and PMC counts from a second source; they are not the barrier records above.';
 $('sbcRefusalNote').hidden=!w.length;
 $('sbcRefusalNote').innerHTML=w.map(x=>'<div>'+E(x)+'</div>').join('');
 $('sbcRefusalKpis').innerHTML=rkpis(s);
 rbars('sbcRefusalCBars',ds.slice().sort((a,b)=>(b.repC.v??-1)-(a.repC.v??-1)||a.d.localeCompare(b.d)).slice(0,10),'repC');
 rbars('sbcRefusalPMCBars',ds.slice(0,10),'still');
 drawTable('sbcRefusalDistrictTable',[{k:'d',l:'District',f:r=>'<button class="sbc-ref-link" type="button" data-sbc-ref-d="'+E(r.d)+'">'+E(r.d)+'</button>'},{k:'cN',l:'Cluster rows',n:1},{k:'cSrc',l:'Team reports',n:1,f:rvc('cSrc','cN','folded'),sv:r=>r.cSrc.v},{k:'repC',l:'Clusters reported',n:1,f:rvc('repC','cN','filed'),sv:r=>r.repC.v},{k:'covC',l:'Clusters covered',n:1,f:rvc('covC','cN','filed'),sv:r=>r.covC.v},{k:'repCh',l:'Children reported',n:1,f:rvc('repCh','cN','filed'),sv:r=>r.repCh.v},{k:'covCh',l:'Children covered',n:1,f:r=>N(r.covCh.v)+'<br><small>'+rn(r.covCh,r.repCh)+' of reported</small>',sv:r=>r.covCh.v},{k:'pN',l:'PMC rows',n:1},{k:'still',l:'Still-refusal PMCs',n:1,f:rvc('still','pN','filed'),sv:r=>r.still.v},{k:'pcov',l:'PMCs covered',n:1,f:r=>N(r.pcov.v)+'<br><small>'+rn(r.pcov,r.still)+'</small>',sv:r=>r.pcov.v}],ds,'still',-1,'No refusal rows match these filters.',{cell:{d:'Selected registers total',cN:N(s.cN),cSrc:N(s.cSrc.v),repC:N(s.repC.v),covC:N(s.covC.v),repCh:N(s.repCh.v),covCh:N(s.covCh.v),pN:N(s.pN),still:N(s.still.v),pcov:N(s.pcov.v)}});
 drawTable('sbcRefusalClusterTable',[{k:'_d',l:'District',f:r=>E(r._d)},{k:'_t',l:'Tehsil',f:r=>E(r._t||'—')},{k:'_u',l:'UC',f:r=>E(r._u||'—')},{k:'c',l:'UC code',f:r=>E(r.c)},{k:'repC',l:'Clusters reported',n:1},{k:'covC',l:'Clusters covered',n:1,f:r=>r.covC!=null&&r.repC!=null&&r.covC>r.repC?'<span class="sbc-ref-flag" title="Covered exceeds reported in the source">'+fmt(r.covC)+' ▲</span>':N(r.covC),sv:r=>r.covC},{k:'repCh',l:'Children reported',n:1},{k:'covCh',l:'Children covered',n:1,f:r=>r.covCh!=null&&r.repCh!=null&&r.covCh>r.repCh?'<span class="sbc-ref-flag" title="Covered exceeds reported in the source">'+fmt(r.covCh)+' ▲</span>':N(r.covCh),sv:r=>r.covCh},{k:'src',l:'Team reports',n:1}],cs,'repCh',-1,'No cluster rows match these filters.',{cell:{_d:'Selected cluster register total',repC:N(s.repC.v),covC:N(s.covC.v),repCh:N(s.repCh.v),covCh:N(s.covCh.v),src:N(s.cSrc.v)}});
 drawTable('sbcRefusalPmcTable',[{k:'_d',l:'District',f:r=>E(r._d)},{k:'_t',l:'Tehsil',f:r=>E(r._t||'—')},{k:'_u',l:'UC',f:r=>E(r._u||'—')},{k:'c',l:'UC code',f:r=>E(r.c)},{k:'still',l:'PMCs still refusal',n:1},{k:'cov',l:'PMCs covered',n:1,f:r=>N(r.cov)+'<br><small>'+rnp(r.cov,r.still)+'</small>',sv:r=>r.cov},{k:'src',l:'Source rows',n:1}],ps,'still',-1,'No PMC rows match these filters.',{cell:{_d:'Selected PMC register total',still:N(s.still.v),cov:N(s.pcov.v),src:N(s.pSrc.v)}});
 drawTable('sbcRefusalFootTable',[{k:'label',l:'Campaign',f:r=>E(r.label),sv:r=>r.order},{k:'cN',l:'Cluster rows',n:1},{k:'cSrc',l:'Team reports',n:1,f:rvc('cSrc','cN','folded'),sv:r=>r.cSrc.v},{k:'repC',l:'Clusters reported',n:1,f:rvc('repC','cN','filed'),sv:r=>r.repC.v},{k:'covC',l:'Clusters covered',n:1,f:r=>N(r.covC.v)+'<br><small>'+rn(r.covC,r.repC)+'</small>',sv:r=>r.covC.v},{k:'repCh',l:'Children reported',n:1,f:rvc('repCh','cN','filed'),sv:r=>r.repCh.v},{k:'pN',l:'PMC rows',n:1},{k:'still',l:'PMCs still refusal',n:1,f:rvc('still','pN','filed'),sv:r=>r.still.v},{k:'pcov',l:'PMCs covered',n:1,f:r=>N(r.pcov.v)+'<br><small>'+rn(r.pcov,r.still)+'</small>',sv:r=>r.pcov.v},{k:'notes',l:'Register notes',f:r=>E(r.notes)}],rfootRows(),'order',-1,'No refusal campaign tabs match the year filter.',null);
 $('sbcRefusalCount').textContent=N(cs.length)+' cluster rows and '+N(ps.length)+' PMC rows · '+REFC.src+' · read '+REFC.read+'. Geography is resolved from the UC administrative register by UC code. AIC and team names are never extracted, so a row shows a team-report count instead.';
 document.querySelectorAll('#sbcRefusalDistrictTable [data-sbc-ref-d]').forEach(b=>b.onclick=e=>{e.stopPropagation();state.dist=new Set([b.dataset.sbcRefD]);clearGeo(2);renderSBC();});
}
"""

EDITS = [
    ("css", "</style>\n<section class=\"pane\" id=\"p-sbc\">",
     CSS + "\n</style>\n<section class=\"pane\" id=\"p-sbc\">"),
    ("tab", '<button class="btn" data-sbc-view="register" type="button"></button><button class="btn" data-sbc-view="history"',
     '<button class="btn" data-sbc-view="register" type="button"></button>'
     '<button class="btn" data-sbc-view="refusal" type="button"></button>'
     '<button class="btn" data-sbc-view="history"'),
    ("view", '<div id="sbcHistoryView" hidden>', VIEW + '<div id="sbcHistoryView" hidden>'),
    ("payload", "const SBC={", BLOCK + "\nconst SBC={"),
    ("js", "const cp=()=>campaigns.find(c=>c.id===state.cp);",
     JS.strip("\n") + "\n" + "const cp=()=>campaigns.find(c=>c.id===state.cp);"),
    ("viewlist", "for(const v of ['overview','register','history','brief'])",
     "for(const v of ['overview','register','refusal','history','brief'])"),
    ("refusalcall", "if(state.view==='register')tables(rs,s,ds);if(state.view==='history')history();",
     "if(state.view==='register')tables(rs,s,ds);if(state.view==='refusal')refusal();if(state.view==='history')history();"),
    ("viewicon", "register:['table','Priority register'],",
     "register:['table','Priority register'],refusal:['shield','Refusal clusters & PMCs'],"),
    ("buttons", "sbcDeck:['present','Presentation']};",
     "sbcDeck:['present','Presentation'],sbcRefusalCSV:['download','Refusal registers CSV'],"
     "sbcRefusalExcel:['download','Refusal workbook']};" ),
    ("handlers", "$('sbcDeck').onclick=deck;",
     "$('sbcDeck').onclick=deck;\n"
     "$('sbcRefusalCSV').onclick=()=>csvRaw(rstem()+'-refusal-registers.csv',RH,rrows());\n"
     "$('sbcRefusalExcel').onclick=async()=>{const b=$('sbcRefusalExcel');b.disabled=true;try{await xlWrite(rstem()+'-refusal-registers.xlsx',rsheets(),false);toast('Refusal workbook downloaded');}catch(e){console.error('REFC workbook',e);toast('Excel could not load; use the refusal CSV for the same selected rows.');}finally{b.disabled=false;}};"),
    ("sources", "SBC.audit.map(a=>'<tr><td>'+E(a.tab)+'</td><td>'+E(a.status)+'</td><td>'+E(a.note)+'</td></tr>').join('')+'</tbody></table></div>';",
     "SBC.audit.map(a=>'<tr><td>'+E(a.tab)+'</td><td>'+E(a.status)+'</td><td>'+E(a.note)+'</td></tr>').join('')+'</tbody></table></div>';\n"
     " $('sbcSourceContent').insertAdjacentHTML('beforeend','<p><b>Refusal registers:</b> '+E(REFC.src)+' \\u00b7 read '+E(REFC.read)+'. Two tabs are folded in: refusal clusters (campaign x UC x team) and still-refusal PMCs (campaign x UC). The AIC-name and team-name columns of the clusters tab are person data and are never extracted, stored or exported; each UC row keeps only the count of folded team reports. These are cluster and PMC counts from a different workbook and are never added to the barrier records above.</p><ul>'+REFC.notes.map(n=>'<li>'+E(n)+'</li>').join('')+'</ul>');"),
]

AFTER = ["const REFC={", 'id="sbcRefusalView"', 'data-sbc-view="refusal"',
         "function refusal()", "sbcRefusalCSV:['download'", "rstem()+'-refusal-registers.csv'"]


def main():
    raw = io.open(P, encoding="utf-8").read()   # universal newlines -> LF only
    assert "\r" not in raw, "read back CRs; re-run from a clean checkout"
    s = raw
    for name, old, new in EDITS:
        n = s.count(old)
        assert n == 1, "anchor %s occurs %d times" % (name, n)
        s = s.replace(old, new, 1)
    for probe in AFTER:
        assert probe in s, "post-condition missing: " + probe
    assert s.count('id="sbcRefusalView"') == 1 and s.count('data-sbc-view="refusal"') == 1
    assert s.count("function refusal()") == 1 and s.count("const REFC={") == 1
    crlf = s.replace("\n", "\r\n")
    assert crlf.count("\r\n") == crlf.count("\n"), "CRLF conversion doubled a CR"
    bak = HERE / ("_bak_index_before_refc_%s.html" % time.strftime("%H%M%S"))
    shutil.copyfile(P, bak)
    with io.open(P, "w", encoding="utf-8", newline="") as f:
        f.write(crlf)
    out = io.open(P, encoding="utf-8", newline="").read()
    assert out.count("\r\n") == out.count("\n"), "written file has a bare LF"
    for probe in AFTER:
        assert out.count(probe) == s.count(probe), "probe drifted: " + probe
    print("OK patched %s -> %s bytes (was %s) | %d CRLF lines | backup %s"
          % (P.name, len(out.encode("utf-8")), len(raw.encode("utf-8")),
             out.count("\r\n"), bak.name))
    print("REFC payload %d chars | refusal JS %d chars" % (len(BLOCK), len(JS)))


if __name__ == "__main__":
    main()
