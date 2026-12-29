# -*- coding: utf-8 -*-
"""Install the fresh WPV1 UC-wise case line list as its own Surveillance card.

The owner's request: "i have downloaded fresh file for WPV1 cases uc wise details, kindly incorporate
it as well in dashboard it has much details." The page already holds WPVH (178 rows at month grain)
and WPV (the 2026 confirmed cases); the new workbook carries 200 rows since 2018 with the exact onset
day, division, district, tehsil, union council, age, sex and the EPI/SIA/IPV counts. Rather than
re-cut WPVH (some twenty consumers read it) this adds two new consts and one new card, so nothing
that is published today changes its numbers.

Replacements: the WPVLL/WLMETA payload after WMETA, the card markup after the WPV1-by-district
card, a call in renderSurvW, the renderer plus its helpers ahead of renderSurvW, an XLTAB sheet name
for the Excel twin, one pointer sentence in the cases-by-district caption so a reader chasing a year
conflict is sent to the card that reconciles it, and icons on the four controls of the card above,
which reached this site without any. Every figure in the new captions is computed at runtime from the
payload (register diff, 2026 cross-check, aliases, absent dose cells), so a later re-extract cannot
leave a stale sentence behind.
"""
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TARGET = os.path.join(REPO, 'index.html')
PAYLOAD = os.path.join(HERE, 'out', 'wpvll_payload.json')
BAK = os.path.join(HERE, '_bak_index_pre_wpvll.html')
DL = '⬇'      # the download glyph the surveillance cards already use
D = '–'       # en dash, for HTML markup text only - JS strings use \u2013

sys.path.insert(0, HERE)
import srcutil  # noqa: E402  (dumps: the payload literal builder)

IDS = ['cntPLL', 'pllYr', 'pllSh', 'kPLL', 'pllY', 'cappllY', 'pllA', 'cappllA',
       'tPLL', 'capPLL', 'btnPLLcsv', 'btnPLLxl', 'btnPLLrst']

HELPERS = """// ---- WPV1 case line list: one row per confirmed case, union-council grain ----
let PLLY=null,PLLSH='all';
const PLLM=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const PLLCO=['#b91c1c','#d97706','#15803d','#94a3b8'];
const PLLCUT=[['all','All cases on file','Every row the workbook holds for the years picked.'],
 ['zd','Zero EPI dose','The case has a recorded EPI count and that count is zero.'],
 ['nosia','No SIA dose','Zero supplementary (campaign) rounds recorded.'],
 ['noipv','No IPV dose','Zero inactivated polio vaccine doses recorded.'],
 ['u2','Under 2 years','Age at onset below 24 months.'],
 ['fuzzy','Joined by near spelling','The council name differs from the UC register spelling, so the code joined on a near match.'],
 ['noc','No UC code','The council named in the line list has no UC register entry, so the row carries no code and no tehsil.'],
 ['partial','A dose cell absent','At least one of EPI, SIA or IPV is blank, N/A or written (blank) in the source - an absent figure, not a zero.']];
const PLLNZ=s=>String(s==null?'':s).toUpperCase().replace(/[^A-Z0-9]+/g,'');
const PLLLHAS=(r,t)=>((r&&r.fx)||[]).indexOf(t)>=0;
const PLLBND=[['0 EPI doses',0],['1-2 doses',1],['3+ doses',2],['EPI not recorded',3]];
const PLLSBD=[['No SIA dose',0],['1-4 SIA doses',1],['5+ SIA doses',2],['SIA not recorded',3]];
const PLLABD=['Under 1 year','1 to under 2','2 to under 5','5 to under 10','10 years and over'];
function pllDv(x){return !x?'\\u2013':x==='DIKHAN'?'D.I. Khan':x[0]+x.slice(1).toLowerCase();}
function plldn(x){return '<span style="color:#475569">'+esc(pllDv(x))+'</span>';}
function pllDate(iso){const d=new Date(String(iso)+'T12:00:00');
 return isNaN(d.getTime())?String(iso):d.toLocaleDateString('en-GB',{day:'2-digit',month:'short',year:'numeric'});}
function pllEband(v){return v==null?3:v===0?0:v<=2?1:2;}
function pllSband(v){return v==null?3:v===0?0:v<=4?1:2;}
function pllAband(a){return a==null?4:a<12?0:a<24?1:a<60?2:a<120?3:4;}
function pllCut(r){
 return PLLSH==='zd'?r.epi===0:PLLSH==='nosia'?r.sia===0:PLLSH==='noipv'?r.ipv===0
  :PLLSH==='u2'?(r.ag!=null&&r.ag<24):PLLSH==='fuzzy'?!!r.al:PLLSH==='noc'?!r.c
  :PLLSH==='partial'?(r.epi==null||r.sia==null||r.ipv==null):true;}
function pllDoseTxt(r,f){return r[f]==null?'\\u2013':String(r[f])+(PLLLHAS(r,'P:'+f)?'+':'');}
function pllDoseExp(r,f){if(r[f]!=null)return r[f]+(PLLLHAS(r,'P:'+f)?'+ (at least)':'');
 return PLLLHAS(r,'N:'+f)?'source wrote N/A':PLLLHAS(r,'B:'+f)?'source wrote (blank)':'no value in the source';}
function pllNote(r){const a=[];
 ['epi','sia','ipv'].forEach(function(f){if(PLLLHAS(r,'P:'+f))a.push(f.toUpperCase()+' written as a floor');
  if(PLLLHAS(r,'N:'+f))a.push(f.toUpperCase()+' written N/A');if(PLLLHAS(r,'B:'+f))a.push(f.toUpperCase()+' written (blank)');});
 if(r.al)a.push('council name joined to the register by a near spelling');
 if(!r.c)a.push('no UC code, the council is not in the register');
 if(r.c&&!r.t)a.push('tehsil not given in the source');
 return a.join('; ');}
function pllMsg(id,t){const b=el(id); if(!b)return;
 const n=b.nextElementSibling; if(n&&n.classList&&n.classList.contains('kleg'))n.remove();
 b.innerHTML='<div style="padding:34px 10px;color:var(--color-text-muted);font-size:13px">'+esc(t)+'</div>';}
"""

RENDER = """function renderWpvlLl(SC){
 const tbl=el('tPLL'); if(!tbl||typeof WPVLL==='undefined'||!Array.isArray(WPVLL)||!WPVLL.length)return;
 const WM=(typeof WLMETA!=='undefined'&&WLMETA)||{},ALL=WPVLL;
 const YRS=[...new Set(ALL.map(r=>r.y))].sort();
 if(PLLY===null)PLLY=new Set(YRS);
 const sel=YRS.filter(y=>PLLY.has(y)),span=sel.length?(sel[0]+'\\u2013'+sel[sel.length-1]):'';
 const fspan=sel.length?(sel[0]+'-'+sel[sel.length-1]):'no-year';
 const dn=k=>(typeof DNAME==='function'?DNAME(k):k);
 const cutL=(PLLCUT.filter(c=>c[0]===PLLSH)[0]||['','All cases on file',''])[1];
 const dvKey=SC.key.indexOf('DIV:')===0?SC.key.slice(4):null,isD=!dvKey&&SC.key!=='KP',dk=isD?SC.key:null;
 const inSc=r=>SC.key==='MULTI'?SC.ds.indexOf(r.d)>=0:isD?(r.d===dk):dvKey?(SC.ds.indexOf(r.d)>=0):true;
 const rows=sel.length?ALL.filter(r=>inSc(r)&&pllCut(r)):[];
 el('btnPLLrst').onclick=()=>{PLLY=new Set(YRS);PLLSH='all';renderWpvlLl(afpdScope());};
 [['btnPLLcsv','download'],['btnPLLxl','table'],['btnPLLrst','swap']].forEach(function(pair){
  const b=el(pair[0]); if(!b)return;const i=b.querySelector('[data-ic]');
  if(i&&!i.innerHTML&&typeof SVGI!=='undefined'&&typeof ICO!=='undefined')i.innerHTML=SVGI(ICO[pair[1]]||ICO.download);});
 el('pllYr').innerHTML='<button class="pill'+(sel.length===YRS.length?' on':'')+'" data-y="all">All years</button>'
  +YRS.map(y=>'<button class="pill'+(PLLY.has(y)?' on':'')+'" data-y="'+y+'">'+y+'</button>').join('');
 el('pllYr').querySelectorAll('button').forEach(function(b){b.onclick=()=>{
  if(b.dataset.y==='all')PLLY=new Set(YRS);else{const y=+b.dataset.y;if(PLLY.has(y))PLLY.delete(y);else PLLY.add(y);}
  renderWpvlLl(afpdScope());};});
 el('pllSh').innerHTML=PLLCUT.map(c=>'<button class="pill'+(PLLSH===c[0]?' on':'')+'" data-c="'+c[0]+'" title="'+esc(c[2])+'">'+esc(c[1])+'</button>').join('');
 el('pllSh').querySelectorAll('button').forEach(function(b){b.onclick=()=>{PLLSH=b.dataset.c;renderWpvlLl(afpdScope());};});
 // the join both the last column and the caption need: union council + onset month vs the monthly register
 const kOf=r=>(r.c||('NC|'+PLLNZ(r.d)+'|'+PLLNZ(r.u)))+'|'+String(r.on).slice(0,7);
 const cA={},cB={},mB={};
 ALL.forEach(function(r){const k=kOf(r);cA[k]=(cA[k]||0)+1;});
 (typeof WPVH!=='undefined'&&Array.isArray(WPVH)?WPVH:[]).forEach(function(r){const k=kOf(r);cB[k]=(cB[k]||0)+1;mB[k]=r;});
 const MK=k=>cB[k]?1:0;
 const AL={};(WM.aliases||[]).forEach(a=>{AL[PLLNZ(a.d)+'|'+PLLNZ(a.file)]=a.reg;});
 const alOf=r=>AL[PLLNZ(r.d)+'|'+PLLNZ(r.u)]||'';
 const hf=String((typeof WMETA!=='undefined'&&WMETA.hist_from)||'9999-99');
 let both=0,onA=0,onB=0,onAb=0;const yA={},yAb={};
 Object.keys(cA).forEach(function(k){const a=cA[k],b=cB[k]||0,s=Math.min(a,b);both+=s;const x=a-b;
  if(x>0){onA+=x;const mo=k.slice(-7);if(mo<hf){onAb+=x;yAb[mo]=(yAb[mo]||0)+x;}else yA[mo]=(yA[mo]||0)+x;}});
 Object.keys(cB).forEach(function(k){const a=cA[k]||0,b=cB[k],x=b-a;if(x>0)onB+=x;});
 const bList=Object.keys(cB).filter(k=>!cA[k]).map(k=>String(k).slice(-7)+' '+(mB[k].u||'?')+' ('+dn(mB[k].d)+')');
 const lst=o=>Object.keys(o).sort().map(k=>k+' +'+o[k]).join(', ');
 // cross-check the confirmed-case register the 2026 cards plot
 const WV=(typeof WPV!=='undefined'&&Array.isArray(WPV))?WPV:[];
 const byC={};ALL.forEach(function(r){if(r.c)(byC[r.c]=byC[r.c]||[]).push(r);});
 let jn=0;const dif26=[],flo=[];
 WV.forEach(function(w){const mo=String(w.on).slice(0,7),L=(byC[w.c]||[]).filter(r=>String(r.on).slice(0,7)===mo);
  if(!L.length)return;
  jn++;const f=L[0],cm=[],nm=w.u||w.d;
  if(f.ag!=null&&w.ag!=null&&f.ag!==w.ag)cm.push(nm+' age '+w.ag+' vs '+f.ag+' months');
  if(f.sx&&w.sx&&f.sx!==w.sx)cm.push(nm+' sex '+w.sx+' vs '+f.sx);
  if(f.epi!=null&&w.ri!=null&&f.epi!==w.ri)cm.push(nm+' EPI '+w.ri+' vs '+f.epi);
  if(f.sia!=null&&w.sia!=null&&f.sia!==w.sia)cm.push(nm+' SIA '+w.sia+' vs '+f.sia);
  if(f.ipv!=null&&w.ipv!=null&&f.ipv!==w.ipv)cm.push(nm+' IPV '+w.ipv+' vs '+f.ipv);
  if(cm.length)dif26.push(cm.join(' and '));
  if(PLLLHAS(f,'P:sia')&&w.dose_note)flo.push(nm+'\\u2019s register note says \\u201c'+w.dose_note+'\\u201d against '+w.sia+' rounds');});
 const cnt=f=>rows.filter(r=>r[f]!=null).length,zer=f=>rows.filter(r=>r[f]===0).length;
 const pce=(a,b)=>b?((Math.round(a/b*1000)/10).toFixed(1)+'%'):'\\u2013';
 const KT=(l,v,s,c)=>'<div class="card"><div class="kl">'+l+'</div><div class="kv"'+(c?' style="color:'+c+'"':'')+'>'+v+'</div><div class="ks">'+s+'</div></div>';
 const ucs=new Set(rows.map(r=>r.d+'|'+PLLNZ(r.u))).size,ds=new Set(rows.map(r=>r.d)).size;
 const mons=new Set(rows.map(r=>String(r.on).slice(0,7))).size,u2=rows.filter(r=>r.ag!=null&&r.ag<24).length;
 el('cntPLL').textContent=fmt(rows.length)+' of '+fmt(WM.n)+' case rows \\u00b7 '+SC.name+' \\u00b7 '+(sel.length||0)+' of '+YRS.length
  +' years '+(span||'none picked')+' \\u00b7 read '+pllDate(WM.got)+(PLLSH==='all'?'':' \\u00b7 cut: '+cutL);
 el('kPLL').innerHTML=[
  KT('Cases in view',fmt(rows.length),fmt(WM.n)+' rows on file \\u00b7 '+fmt(mons)+' onset months in view \\u00b7 '+sel.length+' of '+YRS.length+' years picked'),
  KT('Districts with a case',fmt(ds),fmt(WM.dist)+' districts appear across the whole file'),
  KT('Union councils',fmt(ucs),'distinct district + council names in view \\u00b7 '+fmt(WM.uc)+' across the file'),
  KT('Zero EPI dose',fmt(zer('epi')),pce(zer('epi'),cnt('epi'))+' of '+fmt(cnt('epi'))+' cases with an EPI count','#b91c1c'),
  KT('No SIA dose',fmt(zer('sia')),pce(zer('sia'),cnt('sia'))+' of '+fmt(cnt('sia'))+' with an SIA count','#b45309'),
  KT('Never had IPV',fmt(zer('ipv')),pce(zer('ipv'),cnt('ipv'))+' of '+fmt(cnt('ipv'))+' with an IPV count','#b45309'),
  KT('Under 2 years',fmt(u2),pce(u2,cnt('ag'))+' of '+fmt(cnt('ag'))+' with a recorded age')].join('');
 const Z=[0,0,0,0];
 const yc={},ab={};
 rows.forEach(function(r){const e=pllEband(r.epi),s=pllSband(r.sia),g=pllAband(r.ag);
  (yc[r.y]=yc[r.y]||Z.slice())[e]++;const A=(ab[g]=ab[g]||[0,0,0,0,0]);A[s]++;});
 if(!sel.length){
  pllMsg('pllY','Pick at least one year above to plot the EPI dose profile.');
  pllMsg('pllA','Pick at least one year above to plot the SIA age profile.');
  el('cappllY').textContent='No year is picked, so nothing is plotted. These year pills belong to this card only and do not touch the WPV1-by-district chart above.';
  el('cappllA').textContent='';
 }else{
  HC('pllY',{chart:{type:'column'},title:{text:'EPI dose status by year of onset'},
   subtitle:{text:SC.name+' \\u00b7 cut: '+cutL+' \\u00b7 '+span},xAxis:{categories:sel.map(String)},
   yAxis:{title:{text:'Cases'},allowDecimals:false},legend:{enabled:false},tooltip:{shared:true},
   plotOptions:{column:{stacking:'normal',borderRadius:1,dataLabels:{...dl,format:'{y}',allowOverlap:false}}},
   series:PLLBND.map(function(e,i){return {name:e[0],color:PLLCO[i],
    data:sel.map(y=>{const v=(yc[y]||Z)[i];return v?v:null;})};})});
  CKEY('pllY',PLLBND.map((e,i)=>[PLLCO[i],e[0]]));
  el('cappllY').textContent=fmt(rows.length)+' case rows in view, banded by the routine EPI dose count the source writes. '
   +'Red = no EPI dose ('+fmt(zer('epi'))+' of the '+fmt(cnt('epi'))+' rows that carry a count, '+pce(zer('epi'),cnt('epi'))+'), amber = 1-2 doses, green = 3 or more, grey = no count in the source. '
   +'The four bands are slices of the same rows, so they add to '+fmt(rows.length)+'. Year of onset, not year of report.';
  HC('pllA',{chart:{type:'column'},title:{text:'SIA rounds by age band'},
   subtitle:{text:SC.name+' \\u00b7 cut: '+cutL+' \\u00b7 '+span},xAxis:{categories:PLLABD},
   yAxis:{title:{text:'Cases'},allowDecimals:false},legend:{enabled:false},tooltip:{shared:true},
   plotOptions:{column:{stacking:'normal',borderRadius:1,dataLabels:{...dl,format:'{y}',allowOverlap:false}}},
   series:PLLSBD.map(function(e,i){return {name:e[0],color:PLLCO[i],
    data:PLLABD.map((g,j)=>{const v=(ab[j]||Z)[i];return v?v:null;})};})});
  CKEY('pllA',PLLSBD.map((e,i)=>[PLLCO[i],e[0]]));
  el('cappllA').textContent='The same '+fmt(rows.length)+' rows, grouped by age at onset (months, the unit every age figure here uses) against supplementary-round counts. '
   +'Red = no SIA dose recorded ('+fmt(zer('sia'))+' of '+fmt(cnt('sia'))+' rows with a count, '+pce(zer('sia'),cnt('sia'))+'), amber = 1-4, green = 5 or more, grey = no count. '
   +(WM.sia7p?fmt(WM.sia7p)+' rows give SIA as a floor (the source writes 7+), shown as 7+ and counted in the 5+ band. ':'')
   +'A case with no recorded age sits outside the bands, so the columns can sum to less than '+fmt(rows.length)+'.';
 }
 const cg=(l,v)=>'<span style="color:'+l+'">'+v+'</span>';
 drawTable('tPLL',[
  {k:'ons',l:'Date of onset',tt:'Day of onset, exactly as the EOC line list writes it',sv:r=>r.on,f:r=>'<b>'+pllDate(r.on)+'</b>'},
  {k:'y',l:'Year',n:1},
  {k:'dv',l:'Division',sv:r=>String(r.dv||''),f:r=>plldn(r.dv)},
  {k:'d',l:'District',sv:r=>dn(r.d),f:r=>'<b>'+esc(dn(r.d))+'</b>'},
  {k:'t',l:'Tehsil',sv:r=>String(r.t||''),f:r=>r.t?esc(r.t):cg('#94a3b8','not in source')},
  {k:'u',l:'Union council',sv:r=>String(r.u||''),f:function(r){const a=alOf(r);
   return '<b>'+esc(r.u)+'</b>'+(r.al&&a?' '+cg('#64748b','<span style="font-size:11px" title="'+esc('The UC register spells this council '+a+'; the row joined to code '+String(r.c)+' on that near match.')+'">(register: '+esc(a)+')</span>'):'')
    +(r.c?'':' '+cg('#b45309','<span style="font-size:11px" title="'+esc('No council of this name is in the UC register, so the row carries no code and no tehsil.')+'">(no code)</span>'));}},
  {k:'c',l:'UC code',sv:r=>String(r.c||''),f:r=>r.c?esc(r.c):cg('#94a3b8','\\u2013')},
  {k:'ag',l:'Age (months)',n:1,tt:'Age at onset in months, the unit the whole site uses; the next column restates it in years',sv:r=>r.ag,f:r=>r.ag==null?cg('#94a3b8','\\u2013'):fmt(r.ag)},
  {k:'agy',l:'Age (years)',n:1,sv:r=>r.ag,f:r=>r.ag==null?cg('#94a3b8','\\u2013'):(r.ag/12).toFixed(1)},
  {k:'sx',l:'Sex',sv:r=>String(r.sx||''),f:r=>r.sx?esc(r.sx):cg('#94a3b8','\\u2013')},
  {k:'epi',l:'EPI doses',n:1,tt:'Recorded routine EPI dose count. A dash means the source gave no figure, which is not a zero.',
   sv:r=>r.epi,f:r=>{if(r.epi==null)return cg('#94a3b8','<span title="'+esc(pllDoseExp(r,'epi'))+'">\\u2013</span>');
    return '<b style="color:'+(r.epi===0?'#b91c1c':r.epi>=3?'#15803d':'#d97706')+'">'+pllDoseTxt(r,'epi')+'</b>';}},
  {k:'sia',l:'SIA rounds',n:1,tt:'Supplementary campaign rounds recorded. A dash means no figure in the source; 7+ is a floor.',
   sv:r=>r.sia,f:r=>{if(r.sia==null)return cg('#94a3b8','<span title="'+esc(pllDoseExp(r,'sia'))+'">\\u2013</span>');
    return '<b style="color:'+(r.sia===0?'#b91c1c':r.sia>=5?'#15803d':'#d97706')+'">'+pllDoseTxt(r,'sia')+'</b>';}},
  {k:'ipv',l:'IPV doses',n:1,tt:'Inactivated polio vaccine doses recorded. The source writes No/Yes, kept here as 0/1.',
   sv:r=>r.ipv,f:r=>{if(r.ipv==null)return cg('#94a3b8','<span title="'+esc(pllDoseExp(r,'ipv'))+'">\\u2013</span>');
    return '<b style="color:'+(r.ipv===0?'#b45309':'#15803d')+'">'+pllDoseTxt(r,'ipv')+'</b>';}},
  {k:'nt',l:'Notes on the source cells',sv:r=>pllNote(r),f:r=>{const t=pllNote(r);
   return t?'<span style="color:#64748b;font-size:11.5px" title="'+esc(t)+'">'+esc(t.length>46?t.slice(0,45)+'\\u2026':t)+'</span>':cg('#94a3b8','\\u2013');}},
  {k:'mt',l:'In monthly register',tt:'Yes = the monthly WPV1 register the case cards plot carries a row for the same union council and the same onset month.',
   sv:r=>MK(kOf(r)),f:r=>MK(kOf(r))?cg('#15803d','yes'):cg('#b45309','no')}
 ],rows,'ons',-1,'No WPV1 case line-list row falls in this scope, these years and this cut.');
 const HD=['Date of onset','Year','Month','Division','District','Tehsil','Union council','UC code',
  'UC register spelling','Age (months)','Age (years)','Sex','EPI doses','SIA rounds','IPV doses',
  'Notes on the source cells','In monthly register'];
 const OUT=rows.map(function(r){return [r.on,r.y,PLLM[Number(String(r.on).slice(5,7))-1]||'',pllDv(r.dv),dn(r.d),
  r.t||'',r.u,r.c||'',alOf(r),r.ag==null?'':r.ag,r.ag==null?'':(r.ag/12).toFixed(1),r.sx||'',
  pllDoseExp(r,'epi'),pllDoseExp(r,'sia'),pllDoseExp(r,'ipv'),pllNote(r),MK(kOf(r))?'yes':'no'];});
 const stem='WPV1_case_line_list_'+SC.short+'_'+fspan+(PLLSH==='all'?'':'_cut-'+PLLSH);
 el('btnPLLcsv').onclick=()=>{if(!rows.length){toast('No line-list row in this scope to download');return;}
  csvDownload(stem+'.csv',HD,OUT);};
 el('btnPLLxl').onclick=()=>{if(!rows.length){toast('No line-list row in this scope to download');return;}
  xlsxDownload(stem+'.csv',HD,OUT);};
 const unq=[];(WM.unmatched||[]).forEach(function(x){const s=x.u+' ('+dn(x.d)+')';if(unq.indexOf(s)<0)unq.push(s);});
 const B=WM.blank||{},NA=WM.na||{},SB=WM.srcblank||{};
 const cap=[];
 cap.push('Source: '+(WM.src||'WPV1 case line list')+', sheet '+(WM.sheet||'-')+', read '+pllDate(WM.got)
  +'. '+fmt(WM.n)+' confirmed-case rows with onset dated to '+pllDate(WM.asof)+', one row per case at union-council grain. '
  +fmt(rows.length)+' of them sit in '+SC.name+' under the '+(sel.length||0)+' year'+(sel.length===1?'':'s')+' picked'
  +(PLLSH==='all'?'.':' with the \\u201c'+cutL+'\\u201d cut.'));
 cap.push('This card narrows with the division, district and designated-district controls in the top bar, like the WPV1-by-district chart above it; the tehsil, union-council and free-text filters do not narrow it, so a district selection still shows every case recorded in that district.');
 cap.push(fmt(WM.coded)+' of '+fmt(WM.n)+' rows carry a UC code from the union-council register ('+fmt(WM.dist)+' districts, '
  +fmt(WM.dv)+' divisions, '+fmt(WM.uc)+' councils across the whole file). '
  +(WM.alias?fmt(WM.alias)+' rows joined through '+((WM.aliases||[]).length)+' near-spelling variants, and the register spelling is printed beside the name and carried in the download. ':'')
  +(unq.length?fmt(unq.length)+' row'+(unq.length===1?'':'s')+' name a council the register has no entry for, so they show no code and no tehsil and are not merged into a neighbouring council ('+unq.join(', ')+'). ':'')
  +(WM.serial?fmt(WM.serial)+' rows arrived with a spreadsheet list number glued in front of the council name; the number is stripped here because it is not part of the name. ':''));
 cap.push('Against the monthly WPV1 register the case cards plot ('+fmt((typeof WPVH!=='undefined'&&WPVH?WPVH.length:0))+' rows, from '+hf+' on), matched on union council + onset month: '
  +fmt(both)+' rows are in both, '+fmt(onA)+' exist only in this line list'+(onA
   ?(' \\u2014 '+fmt(onAb)+' of them in months before the monthly register starts, which is expected ('+lst(yAb)+'), and '
     +fmt(onA-onAb)+' fall inside its range where this list carries a case the monthly register does not ('+lst(yA)+')'):'')+'. '
  +(onB?fmt(onB)+' register row'+(onB===1?'':'s')+' has no row here ('+bList.join('; ')+'). The register stays the published source for confirmed-case counts, so those months keep their printed figures until EOC says otherwise.'
      :'Every monthly register row has a row here.'));
 if(WV.length)cap.push('The confirmed-case cards read the 2026 register ('+fmt(WV.length)+' rows). '+fmt(jn)+' of them join to a row here on council + onset month; '
  +(dif26.length?'the two disagree on '+fmt(dif26.length)+' point'+(dif26.length===1?'':'s')+': '+dif26.join('; ')+'. Those are source conflicts, not corrected figures \\u2014 the cards keep printing the register value and this table keeps its own, which is why both are named here.'
   :'on every shared field (age, sex, EPI, SIA and IPV) the two sources agree.')
  +(flo.length?' Where this list writes SIA as a floor, the register prints the same number with its own caveat ('+flo.join('; ')+'), so that figure is a minimum.':''));
 if(typeof WPVAN!=='undefined'&&WPVAN.asof&&WM.asof&&String(WM.asof)>String(WPVAN.asof))cap.push('The EOC register aggregate behind the year columns is as of '+pllDate(WPVAN.asof)
  +', earlier than the last onset in this line list ('+pllDate(WM.asof)+'), so the newest case can appear here before it appears in those counts.');
 cap.push('A dash in a dose column means the source gave no figure, never a zero dose: '+fmt(B.epi||0)+' / '+fmt(B.sia||0)+' / '+fmt(B.ipv||0)
  +' EPI / SIA / IPV cells are empty in the workbook, '+fmt(NA.epi||0)+' / '+fmt(NA.sia||0)+' / '+fmt(NA.ipv||0)+' are written N/A and '
  +fmt(SB.epi||0)+' / '+fmt(SB.sia||0)+' / '+fmt(SB.ipv||0)+' are written (blank) as text. The notes column repeats what the source wrote for that row. IPV arrives as No/Yes and is kept as 0/1.');
 cap.push('The workbook\\'s "Epid #" column identifies the individual child: it is not carried into this page or either download, the same rule the rest of this site follows for person-level fields.');
 cap.push('Both downloads carry exactly the rows in view: every column the table shows, plus the onset month and the '
  +'register spelling of the council name, in that order. The file name states the scope, the year span and the cut; the '
  +'Excel twin lands on its own named sheet.');
 el('capPLL').textContent=cap.join(' ');
}
"""

CARD = """<div class="card">
<div class="tblhdr"><h3 style="margin:0">WPV1 case line list &mdash; every confirmed case, union-council detail</h3><span style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="cnt" id="cntPLL"></span><button class="btn" id="btnPLLcsv"><span data-ic></span> """ + DL + """ Download (CSV)</button><button class="btn" id="btnPLLxl"><span data-ic></span> """ + DL + """ Download (Excel)</button><button class="btn" id="btnPLLrst"><span data-ic></span> Reset picks</button></span></div>
<div class="hint" style="margin:0 0 12px">One row per confirmed WPV1 case, with the day of onset, the division, district, tehsil and union council it was found in, the child's age and sex, and the EPI, SIA and IPV counts the source holds. Pick onset years and a cut; the table and both downloads follow the selection.</div>
<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 8px"><span style="font-size:11.5px;color:var(--color-text-muted);white-space:nowrap">Year of onset</span><div class="pills" id="pllYr"></div></div>
<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 14px"><span style="font-size:11.5px;color:var(--color-text-muted);white-space:nowrap">Cut</span><div class="pills" id="pllSh"></div></div>
<div class="kpis" id="kPLL"></div>
<div class="grid2">
<div><div class="ch" id="pllY" style="height:330px"></div><div class="cap" id="cappllY"></div></div>
<div><div class="ch" id="pllA" style="height:330px"></div><div class="cap" id="cappllA"></div></div>
</div>
<div class="scroll" style="margin-top:14px"><table id="tPLL"></table></div>
<div class="cap" id="capPLL"></div>
</div>
"""

WMETA_OLD = ('const WMETA = {"ref": "2026-12-23", "es_asof": "2026-11-30", "es_years": ["2024", "2025", "2026"], '
             '"hist_from": "2019-01", "n": 178, "unmatched": 3};')

PAIRS = [
    # 1. payload: two new consts after the surveillance metadata line they are reconciled against.
    (WMETA_OLD, WMETA_OLD + '\n'
     '// EOC WPV1 case line list since 2018: one row per confirmed case at union-council grain, with the\n'
     '// onset day and the EPI/SIA/IPV counts. WPVH above is the same programme source at month grain.\n'
     'const WPVLL = %(LL)s;\nconst WLMETA = %(LM)s;'),

    # 2. the card, between the WPV1-by-district chart and the AFP master card.
    ('<div class="cap" id="capwpvM"></div>\n</div>\n<div class="card">\n',
     '<div class="cap" id="capwpvM"></div>\n</div>\n' + CARD + '<div class="card">\n'),

    # 3. render it on every surveillance pass, beside the chart that shares its years.
    ('renderWpvMon(SC);', 'renderWpvMon(SC);renderWpvlLl(SC);'),

    # 4. helpers + renderer, ahead of the surveillance render that calls them.
    ('function renderSurvW(){', HELPERS + RENDER + 'function renderSurvW(){'),

    # 5. a readable sheet tab for the Excel twin.
    ("WPV1_cases_by_district_all_years:'Cases by district, all years'};",
     "WPV1_cases_by_district_all_years:'Cases by district, all years',"
     "WPV1_case_line_list:'WPV1 case line list'};"),

    # 6. send a reader chasing a year conflict to the card that reconciles it.
    ("the register-as-printed view is the separate 2010" + D + "2018 table below. '):'')",
     "the register-as-printed view is the separate 2010" + D + "2018 table below. The UC-wise WPV1 case "
     "line list card further down re-reads the same line-list source at day grain and states, year by "
     "year, how its rows compare with the monthly counts plotted here. '):'')"),

    # 7. the four controls on the card above carried no icon; the site rule is an icon on every control.
    ('<button class="btn" id="btnWPVMpptx">Download slide (PPTX)</button><button class="btn" id="btnWPVMjpg">Download JPG</button>'
     '<button class="btn" id="btnWPVMpng">Download PNG</button><button class="btn" id="btnWPVMcsv">Download table (CSV)</button>',
     '<button class="btn" id="btnWPVMpptx"><span data-ic="present"></span> Download slide (PPTX)</button>'
     '<button class="btn" id="btnWPVMjpg"><span data-ic="photos"></span> Download JPG</button>'
     '<button class="btn" id="btnWPVMpng"><span data-ic="photos"></span> Download PNG</button>'
     '<button class="btn" id="btnWPVMcsv"><span data-ic="table"></span> Download table (CSV)</button>'),

    (' el(\'btnWPVMcsv\').onclick=wpvMonCsv;\n el(\'btnWPVMpptx\').onclick=wpvMonPptx;',
     ' el(\'btnWPVMcsv\').onclick=wpvMonCsv;\n el(\'btnWPVMpptx\').onclick=wpvMonPptx;\n'
     " [['btnWPVMpptx','present'],['btnWPVMjpg','photos'],['btnWPVMpng','photos'],['btnWPVMcsv','table']].forEach(function(p){\n"
     '  const b=el(p[0]); if(!b)return;const i=b.querySelector(\'[data-ic]\');\n'
     "  if(i&&!i.innerHTML&&typeof SVGI!=='undefined'&&typeof ICO!=='undefined')i.innerHTML=SVGI(ICO[p[1]]||ICO.download);});"),
]


def build():
    with io.open(PAYLOAD, encoding='utf-8') as fh:
        d = json.load(fh)
    ll, lm = d['WPVLL'], d['WLMETA']
    assert len(ll) == lm['n'], 'payload row count disagrees with WLMETA.n'
    assert all(isinstance(r['on'], str) and re.match(r'^\d{4}-\d{2}-\d{2}$', r['on']) for r in ll)
    for r in ll:  # person-level fields must never reach the page
        assert 'Epid' not in r and 'epid' not in r and 'name' not in r, 'person field in a row'
    subs = {'%(LL)s': srcutil.dumps(ll), '%(LM)s': srcutil.dumps(lm)}
    pairs = []
    for old, new in PAIRS:
        for k, v in subs.items():
            new = new.replace(k, v)
        assert '%(LL)s' not in new and '%(LM)s' not in new, 'an unexpanded payload token survived'
        pairs.append((old, new))
    return pairs


def main():
    raw = io.open(TARGET, encoding='utf-8', newline='').read()
    if 'WPVLL' in raw:
        print('already patched')
        return 0
    if raw.count('\n') != raw.count('\r\n') or raw.count('\r') != raw.count('\r\n'):
        raise SystemExit('ERR index.html is not pure CRLF')
    before = hashlib.md5(raw.encode('utf-8')).hexdigest()[:10]
    txt = raw.replace('\r\n', '\n')
    for old, new in build():
        n = txt.count(old)
        if n != 1:
            raise SystemExit('ERR anchor %d times: %r' % (n, old[:90]))
        if '\r' in new:
            raise SystemExit('ERR carriage return inside an insertion')
    for old, new in build():
        txt = txt.replace(old, new, 1)
    for i in IDS:
        if txt.count('id="%s"' % i) != 1 or txt.count("'%s'" % i) < 1:
            raise SystemExit('ERR new id not wired exactly once: %s (markup %d, js %d)'
                             % (i, txt.count('id="%s"' % i), txt.count("'%s'" % i)))
    for f, want in [('renderWpvMon(SC);renderWpvlLl(SC);', 1), ('function renderWpvlLl(SC){', 1),
                    ('const WPVLL = ', 1), ('const WLMETA = ', 1), ('function renderWpvlLl', 1),
                    ('WPV1_case_line_list', 2),  # the download stem and its XLTAB sheet key
                    ('id="btnWPVMpptx"><span data-ic="present"></span>', 1),
                    ("[['btnWPVMpptx','present']", 1)]:
        if txt.count(f) != want:
            raise SystemExit('ERR %r appears %d times, expected %d' % (f, txt.count(f), want))
    if txt.count('function renderSurvW(){') != 1 or txt.count('function pllw2') != 0:
        raise SystemExit('ERR renderSurvW definition drifted or a stub leaked in')
    txt = txt.replace('\n', '\r\n')
    if txt.count('\n') != txt.count('\r\n') or txt.count('\r') != txt.count('\r\n'):
        raise SystemExit('ERR newline shape drifted after the CRLF rewrite')
    tmp = TARGET + '.tmp_wpvll'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as fh:
        fh.write(txt)
    chk = io.open(tmp, encoding='utf-8', newline='').read()
    if hashlib.md5(chk.encode('utf-8')).hexdigest()[:10] != hashlib.md5(txt.encode('utf-8')).hexdigest()[:10]:
        raise SystemExit('ERR temp file does not round-trip')
    os.replace(tmp, TARGET)
    if os.path.exists(BAK):
        os.remove(BAK)
    io.open(BAK, 'w', encoding='utf-8', newline='').write(raw)
    print('size %d -> %d delta %+d' % (len(raw.encode('utf-8')), os.path.getsize(TARGET),
                                       os.path.getsize(TARGET) - len(raw.encode('utf-8'))))
    print('APPLIED %s -> %s   backup %s' % (before,
          hashlib.md5(io.open(TARGET, encoding='utf-8', newline='').read().encode('utf-8')).hexdigest()[:10],
          os.path.basename(BAK)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
