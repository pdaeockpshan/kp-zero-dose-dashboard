r"""EPI compliance-table rework (29-Dec-2026).

Three things at once, all through dashpatch so nothing is written unless every anchor matches:

  1. swap the rebuilt ESUP / ERCA payloads in (the 29-Dec monthly outreach + RCA exports; ERCA now
     carries a UC x month grain so the focus-UC table can answer a month pick);
  2. give each of the four compliance tables its own division, district, month and row-grain picks
     plus a paired CSV + Excel download;
  3. retire the two chart-header buttons that labelled themselves "Download (Excel)" but went
     through csvDownload with a name XLP does not match, so they emitted CSV bytes as .xlsx.

Usage: python _refresh/patch_erc1229.py [--dry-run]
"""
import argparse
import io
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')

CSS = """.ecbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 8px}
.ecbar label{display:inline-flex;align-items:center;gap:6px;font:600 11.5px var(--font-sans);color:var(--color-text-secondary)}
.ecbar select{font:600 12px var(--font-sans);padding:5px 8px;border-radius:8px;border:1px solid var(--color-border);background:#fff;color:var(--color-text);cursor:pointer;max-width:200px}
.ecbar select:hover{border-color:var(--color-primary)}
.ecbar [data-ic]{display:inline-flex;opacity:.55}
.ecbar [data-ic] svg{width:13px;height:13px}
.ecbar .hmcbtn{min-width:0;font-size:12px;padding:5px 10px;gap:7px;border-radius:8px}
.ecbar .btn{font-size:11.5px;padding:5px 9px}
.ecbar .cnt{font-size:11px;color:#64748b}
@media (max-width:900px){.ecbar{gap:6px}.ecbar select{max-width:44vw}.ecbar .hmcbtn{width:100%}}"""

JS = r"""// ---------- per-table scope for the EPI compliance tables ----------
// Each compliance table carries its own division, district and month pick, so one pane can show the
// KP-wide roll-up next to a single district's month trend. An empty pick means "follow the pane" -
// the EPI month dropdown for the period, the top-bar selects for geography - so the tab still opens
// on exactly the figures it showed before these controls existed. Only a tick or a choice here moves
// one table, and every caption says which grain the row it labels carries.
const ECSC={RV:{dv:'',ed:'',mo:[],by:''},AG:{dv:'',ed:'',mo:[],by:''},DG:{dv:'',ed:'',mo:[],by:''},RF:{dv:'',ed:'',mo:[],by:''}};
const ECBASE={RV:'EPIFM',AG:'EPIOR',DG:'EPIRO',RF:'EPIZC'};
const ECTAB={RV:'Field monitoring by district',AG:'Supervisory visits by organisation',DG:'Supervisory visits by designation',RF:'RCA coverage by union council'};
const ECFIRST={RV:'District',AG:'Organisation',DG:'Designation',RF:'Union council'};
const ECIDS=['RV','AG','DG','RF'];
const ECIK=['open','sign','chart','upd','plan','zd','sk','disp','aefi','tally','card','qr','so','mob','sbox','ret'];
// The table on screen keeps the seven checklist questions the district table showed before this
// rework; the download still carries all sixteen, as it did. Widening the pane was not the ask.
const ECVK=['open','sign','plan','zd','card','so','mob'];
const ECIL=['Site open %','Sign board %','Charts %','Charts updated %','Microplan %','ZD list %','Skilled vaccinator %','Safe disposal %','AEFI %','Tally %','EPI card %','QR %','Stockout %','Mobilization %','Safety boxes %','Syringes returned %'];
const ecLab=mo=>mo?['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+mo.slice(5,7)-1]+' '+mo.slice(0,4):'';
const ecDivs=()=>[...new Set((ESUP.rows||[]).map(r=>r.dv).concat((ERCA.rows||[]).map(r=>r.dv)))].filter(Boolean).sort();
// The payload stores divisions as the codes the export carries. The dashboard's own division picker
// shows those codes; only D.I. Khan reads badly, so it gets the one spelled label the site uses
// elsewhere. (divLabel in the zero-dose register block would do this, but it lives inside that
// block's IIFE and is not reachable from here.)
const ecDvLab=x=>!x?'':(x==='DIKHAN'?'D.I. Khan':x.charAt(0)+x.slice(1).toLowerCase());
// emDist folds each export's district spelling onto the dashboard's own key, but two exports can share
// one key: Kurram arrives as "Kurram Upper" and as "Kurram Lower and Central", both of which map to
// KURRAM. Printing the bare key puts the same word on two rows of one table, so a key that more than
// one export carries keeps the export's own name beside it.
let ECKEYS=null;
const ecKeyLab=()=>{if(ECKEYS)return ECKEYS;const m={};
 const add=r=>{if(!r||!r.ed)return;const k=emDist(r.ed)||r.ed;(m[k]=m[k]||new Set()).add(r.ed);};
 (ERCA.rows||[]).forEach(add);(ESUP.rows||[]).forEach(add);ECKEYS=m;return m;};
const ecDlab=ed=>{const k=emDist(ed)||ed,S=ecKeyLab()[k];return S&&S.size>1?k+' ('+ed+')':k;};
// dz() is the zero-dose register's own district jump; these tables sit in a different pane, so a
// district click narrows this table's own picker instead of pushing a value the register never sees.
const ecDlnk=(k,ed)=>'<button type="button" class="lnk" data-ecd="'+esc(ed)+'" data-ect="'+k+'">'+esc(ecDlab(ed))+'</button>';
function ecBind(k){const t=el('t'+k);if(!t)return;
 t.querySelectorAll('[data-ecd]').forEach(b=>{b.onclick=()=>{const kk=b.dataset.ect,s=ECSC[kk];
  s.ed=s.ed===b.dataset.ecd?'':b.dataset.ecd;const d=el('ec'+kk+'Dd');if(d)d.value=s.ed;ecTick(kk);ecDraw(kk);};});}
const ecDists=k=>{const dv=ECSC[k].dv,src=k==='RF'?(ERCA.rows||[]):(ESUP.rows||[]).concat(ERCA.rows||[]);
 const s=new Set();src.forEach(r=>{if(!dv||r.dv===dv)s.add(r.ed);});return [...s].sort();};
const ecList=k=>k==='RF'?(ERCA.mos||[]).slice():[...new Set((k==='RV'?(ESUP.rows||[]).concat(ERCA.rows||[]):(ESUP.rows||[])).map(r=>r.mo))].sort();
const ecMon=k=>ECSC[k].mo.length?ECSC[k].mo:(EM?[EM]:null);
// A table-local pick replaces the matching top-bar pick; it never narrows on top of it, or a
// district chosen in the header would silently veto the district chosen on the table.
const ecOk=(k,r)=>{const s=ECSC[k],mm=ecMon(k);
 return (s.dv?r.dv===s.dv:dvOK(r.dv))&&(s.ed?r.ed===s.ed:(r.ds||[]).some(dOK))&&(!mm||mm.indexOf(r.mo)>=0);};
const ecUcOk=(k,m)=>{const s=ECSC[k];
 return (s.dv?m.dv===s.dv:dvOK(m.dv))&&(s.ed?m.ed===s.ed:(m.ds||[]).some(dOK));};
const ecGeo=k=>{const s=ECSC[k];
 return s.ed?s.ed:(s.dv?ecDvLab(s.dv)+' division':(fDist.value?fDist.value:(fDiv.value?ecDvLab(fDiv.value)+' division':'KP-wide')));};
function ecPer(k){const mm=ecMon(k);
 if(mm)return mm.length===1?ecLab(mm[0]):ecLab(mm[0])+' – '+ecLab(mm[mm.length-1])+' ('+mm.length+' months combined)';
 return EM?emLab(EM):(k==='RF'?(ERCA.from||'')+' – '+(ERCA.to||''):'all months');}
function ecFile(k){const mm=ecMon(k),seg=v=>String(v).replace(/[^A-Za-z0-9]+/g,'_').replace(/^_+|_+$/g,'');
 const g=seg(ECSC[k].ed||ECSC[k].dv||fDist.value||fDiv.value||'KPwide');
 const m=mm?(mm.length===1?mm[0].replace('-',''):mm.length+'months_from_'+mm[0].replace('-','')+'_to_'+mm[mm.length-1].replace('-',''))
  :(EM?EM.replace('-',''):'allmonths');
 return ECBASE[k]+'_'+g+'_'+m+(ECSC[k].by==='m'?'_by_month':'');}
const ecPc=(p,inv)=>p==null?'–':`<span style="color:${inv?(p>20?'#dc2626':p>10?'#d97706':'#16a34a'):(p>=90?'#16a34a':p>=80?'#d97706':'#dc2626')}">${p.toFixed(0)}%</span>`;
function ecClear(){ECIDS.forEach(k=>{const w=el('ec'+k+'B');if(w){w.innerHTML='';w._on=false;}});}
const CARV='<svg width="10" height="7" viewBox="0 0 10 7" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function ecBar(k){
 const w=el('ec'+k+'B');if(!w||w._on)return w;
 w.innerHTML='<label><span data-ic="pin"></span>Division<select id="ec'+k+'Dv" aria-label="Division for the '+esc(ECTAB[k])+' table"></select></label>'
  +'<label><span data-ic="map"></span>District<select id="ec'+k+'Dd" aria-label="District for the '+esc(ECTAB[k])+' table"></select></label>'
  +'<span class="hmcwrap"><button type="button" class="hmcbtn" id="ec'+k+'Mb" aria-haspopup="true" aria-expanded="false" title="Tick two or more months to combine them in this table. Leave it empty to follow the EPI month picker at the top."><span data-ic="cal"></span><span id="ec'+k+'Mt">Months</span>'+CARV+'</button><span class="hmcpop" id="ec'+k+'Mp" hidden></span></span>'
  +'<label><span data-ic="layers"></span>Rows<select id="ec'+k+'By" aria-label="Row grain for the '+esc(ECTAB[k])+' table"></select></label>'
  +'<button type="button" class="btn" id="ec'+k+'Cs" title="Download this table, at this scope and grain, as CSV"><span data-ic="download"></span>CSV</button>'
  +'<button type="button" class="btn" id="ec'+k+'Xl" title="Download this table, at this scope and grain, as a formatted Excel workbook"><span data-ic="table"></span>Excel</button>'
  +'<button type="button" class="btn" id="ec'+k+'Rs" title="Clear this table\'s own division, district, month and grain picks and follow the pane again"><span data-ic="swap"></span>Reset</button>'
  +'<span class="cnt" id="ec'+k+'N"></span>';
 w._on=true;
 w.querySelectorAll('[data-ic]').forEach(i=>{if(!i.innerHTML)i.innerHTML=SVGI(ICO[i.dataset.ic]||ICO.pin);});
 const b=el('ec'+k+'Mb'),p=el('ec'+k+'Mp');
 b.onclick=e=>{e.stopPropagation();p.hidden=!p.hidden;b.setAttribute('aria-expanded',String(!p.hidden));};
 p.addEventListener('click',e=>e.stopPropagation());
 document.addEventListener('click',e=>{if(!w.contains(e.target)){p.hidden=true;b.setAttribute('aria-expanded','false');}});
 el('ec'+k+'Dv').onchange=()=>{ECSC[k].dv=el('ec'+k+'Dv').value;ECSC[k].ed='';ecRender(k);};
 el('ec'+k+'Dd').onchange=()=>{ECSC[k].ed=el('ec'+k+'Dd').value;ecRender(k);};
 el('ec'+k+'By').onchange=()=>{ECSC[k].by=el('ec'+k+'By').value;ecRender(k);};
 el('ec'+k+'Rs').onclick=()=>{ECSC[k].dv='';ECSC[k].ed='';ECSC[k].mo=[];ECSC[k].by='';ecRender(k);};
 return w;
}
function ecMonths(k){
 const p=el('ec'+k+'Mp'),list=ecList(k);if(!p||!list.length)return;
 const sel=new Set(ECSC[k].mo),key=list.join(',');
 if(p._mk===key){p.querySelectorAll('input').forEach(i=>{i.checked=sel.has(i.value);});return;}
 p._mk=key;
 let h='<div class="hmcacts"><button type="button" data-a="all">All '+list.length+'</button><button type="button" data-a="none">Clear</button>'
  +'<button type="button" data-a="l3">Last 3</button><button type="button" data-a="l6">Last 6</button></div>';
 let yr='';
 list.slice().reverse().forEach(mo=>{if(mo.slice(0,4)!==yr){h+='<div class="hmcgrp">'+mo.slice(0,4)+'</div>';yr=mo.slice(0,4);}
  h+='<label class="hmcopt"><input type="checkbox" value="'+mo+'"'+(sel.has(mo)?' checked':'')+'><span>'+ecLab(mo)+'</span></label>';});
 p.innerHTML=h;
 p.querySelectorAll('input').forEach(i=>i.onchange=()=>ecSync(k));
 p.querySelectorAll('.hmcacts button').forEach(b=>b.onclick=()=>{const a=b.dataset.a,n=list.length;
  p.querySelectorAll('input').forEach(i=>{const back=n-1-list.indexOf(i.value);
   i.checked=a==='all'?true:a==='none'?false:a==='l3'?back<3:back<6;});
  ecSync(k);});
}
function ecTick(k){const b=el('ec'+k+'Mt');if(!b)return;const m=ECSC[k].mo;
 b.textContent=m.length===1?ecLab(m[0]):m.length?m.length+' months chosen':(EM?'EPI month · '+emLab(EM):(k==='RF'?'whole period':'all months'));}
function ecSync(k){const p=el('ec'+k+'Mp');if(p)ECSC[k].mo=[...p.querySelectorAll('input:checked')].map(i=>i.value).sort();
 ecTick(k);ecDraw(k);}
function ecRender(k){
 if(!ecBar(k))return;
 const s=ECSC[k],D=ecDivs(),L=ecDists(k);
 if(s.dv&&D.indexOf(s.dv)<0)s.dv='';
 if(s.ed&&L.indexOf(s.ed)<0)s.ed='';
 el('ec'+k+'Dv').innerHTML='<option value="">All divisions</option>'+D.map(x=>'<option value="'+esc(x)+'"'+(s.dv===x?' selected':'')+'>'+esc(ecDvLab(x))+'</option>').join('');
 el('ec'+k+'Dd').innerHTML='<option value="">All districts</option>'+L.map(x=>'<option value="'+esc(x)+'"'+(s.ed===x?' selected':'')+'>'+esc(x)+'</option>').join('');
 el('ec'+k+'Dd').title=fmt(L.length)+' districts'+(s.dv?' in '+ecDvLab(s.dv)+' division':' in Khyber Pakhtunkhwa');
 el('ec'+k+'By').innerHTML='<option value="">'+ECFIRST[k]+'</option><option value="m"'+(s.by==='m'?' selected':'')+'>'+ECFIRST[k]+' × month</option>';
 ecMonths(k);ecTick(k);ecDraw(k);
}
function ecDL(k,H,rows){
 const f=ecFile(k)+'.csv',cs=el('ec'+k+'Cs'),xl=el('ec'+k+'Xl');if(!cs||!xl)return;
 // both buttons take the same .csv stem: xlsxDownload swaps it to .xlsx, and if the Excel library
 // never loads it falls back to csvRaw on that name, so a CDN miss cannot write CSV bytes into a
 // workbook extension.
 cs.onclick=()=>csvRaw(f,H,rows);
 xl.onclick=()=>xlsxDownload(f,H,rows);
 cs.disabled=xl.disabled=!rows.length;
}
function ecDraw(k){if(k==='RV')return ecDrawRV();if(k==='RF')return ecDrawUC();return ecDrawLG(k);}
function ecDrawRV(){
 const k='RV',byM=ECSC[k].by==='m',G={};
 const get=r=>{const key=(byM?r.mo+'|':'')+r.ed;
  return G[key]=G[key]||{ed:r.ed,dv:r.dv,ds:r.ds,mo:byM?r.mo:'',v:0,k:0,bcg:0,p3:0,mr1:0,f:0,o:0,m:0,i:{}};};
 (ERCA.rows||[]).filter(r=>ecOk(k,r)).forEach(r=>{const g=get(r);g.v+=r.v;g.k+=r.k;g.bcg+=r.bcg||0;g.p3+=r.p3||0;g.mr1+=r.mr1||0;});
 (ESUP.rows||[]).filter(r=>ecOk(k,r)).forEach(r=>{const g=get(r);g.f+=r.f;g.o+=r.o;g.m+=r.m||0;
  (ESUP.ind||[]).forEach(kk=>{const q=(r.i||{})[kk];if(q){const z=g.i[kk]=g.i[kk]||[0,0];z[0]+=q[0];z[1]+=q[1];}});});
 const rows=Object.keys(G).map(x=>{const g=G[x];g.p_bcg=rvP(g.bcg,g.k);g.p_p3=rvP(g.p3,g.k);g.p_mr1=rvP(g.mr1,g.k);return g;})
  .filter(g=>g.v||g.f||g.o||g.m);
 const indAll=(ESUP.ind||[]).filter(x=>ECIK.indexOf(x)>=0),ind=ECVK.filter(x=>indAll.indexOf(x)>=0);
 const ilab=kk=>ECIL[ECIK.indexOf(kk)];
 const pcv=kk=>({k:'i_'+kk,l:ilab(kk).replace(/ %$/,''),n:1,tt:(ESUP.indlab||{})[kk]||ilab(kk),
  sv:g=>g.i[kk]&&g.i[kk][1]?rvP(g.i[kk][0],g.i[kk][1]):null,
  f:g=>g.i[kk]&&g.i[kk][1]?ecPc(rvP(g.i[kk][0],g.i[kk][1]),kk==='so'):'–'});
 const cols=[].concat(byM?[{k:'mo',l:'Month',f:g=>ecLab(g.mo),sv:g=>g.mo}]:[],
  [{k:'ed',l:'District',f:g=>ecDlnk(k,g.ed)},
   {k:'v',l:'RCA visits',n:1,f:g=>g.v?fmt(g.v):'–'},{k:'k',l:'Children checked',n:1,f:g=>g.k?fmt(g.k):'–'},
   {k:'p_bcg',l:'BCG',cls:'ec',f:g=>ecPc(g.p_bcg)},{k:'p_p3',l:'Penta-3',cls:'ec',f:g=>ecPc(g.p_p3)},
   {k:'p_mr1',l:'MR-1',cls:'ec',f:g=>ecPc(g.p_mr1)},
   {k:'f',l:'Fixed visits',n:1,f:g=>g.f?fmt(g.f):'–'},{k:'o',l:'Outreach visits',n:1,f:g=>g.o?fmt(g.o):'–'},
   {k:'m',l:'Mobile visits',n:1,f:g=>g.m?fmt(g.m):'–'}],ind.map(pcv));
 const T={v:0,k:0,bcg:0,p3:0,mr1:0,f:0,o:0,m:0,i:{}};
 rows.forEach(g=>{T.v+=g.v;T.k+=g.k;T.bcg+=g.bcg;T.p3+=g.p3;T.mr1+=g.mr1;T.f+=g.f;T.o+=g.o;T.m+=g.m;
  indAll.forEach(kk=>{const q=g.i[kk];if(q){const z=T.i[kk]=T.i[kk]||[0,0];z[0]+=q[0];z[1]+=q[1];}});});
 const grain=fmt(rows.length)+(byM?' district-months':' districts');
 const cell={mo:byM?'Total':'',ed:'Total · '+grain,v:fmt(T.v),k:fmt(T.k),
  p_bcg:ecPc(rvP(T.bcg,T.k)),p_p3:ecPc(rvP(T.p3,T.k)),p_mr1:ecPc(rvP(T.mr1,T.k)),
  f:fmt(T.f),o:fmt(T.o),m:fmt(T.m)};
 ind.forEach(kk=>{const q=T.i[kk];cell['i_'+kk]=q&&q[1]?ecPc(rvP(q[0],q[1]),kk==='so'):'';});
 drawTable('tRV',cols,rows,'v',-1,'No district in this selection has an RCA or a supervisory-checklist export.',{cell});
 el('cntRV').textContent=grain+' · '+ecPer(k);
 el('ecRVN').textContent=ecGeo(k)+(byM?' · one row per district per month':' · one row per district');
 const H=(byM?['Month']:[]).concat(['District','Division','RCA visits','Children checked','BCG %','Penta-3 %','MR-1 %',
  'Fixed visits','Outreach visits','Mobile visits']).concat(indAll.map(ilab));
 const DR=rows.map(g=>[].concat(byM?[g.mo]:[],[g.ed,g.dv,g.v,g.k,X(g.p_bcg),X(g.p_p3),X(g.p_mr1),g.f,g.o,g.m],
  indAll.map(kk=>g.i[kk]&&g.i[kk][1]?rvP(g.i[kk][0],g.i[kk][1]).toFixed(1):'')));
 DR.push([].concat(byM?['all selected']:[],['TOTAL · '+grain,ecGeo(k),T.v,T.k,X(rvP(T.bcg,T.k)),X(rvP(T.p3,T.k)),
  X(rvP(T.mr1,T.k)),T.f,T.o,T.m],indAll.map(kk=>T.i[kk]&&T.i[kk][1]?rvP(T.i[kk][0],T.i[kk][1]).toFixed(1):'')));
 ecDL(k,H,DR);ecBind(k);
}
function ecDrawLG(c){
 const fk=c==='AG'?'ag':'dg',byM=ECSC[c].by==='m',M={};
 (ESUP.rows||[]).filter(r=>ecOk(c,r)).forEach(r=>{const o=r[fk]||{};
  Object.keys(o).forEach(lab=>{const v=o[lab];if(!v)return;const key=(byM?r.mo+'|':'')+lab;
   const g=M[key]=M[key]||{lab,mo:byM?r.mo:'',f:0,o:0,m:0};g.f+=v[0]||0;g.o+=v[1]||0;g.m+=v[2]||0;});});
 const rows=Object.keys(M).map(x=>{const g=M[x];g.n=g.f+g.o+g.m;return g;}).sort((a,b)=>b.n-a.n);
 const T={f:0,o:0,m:0,n:0};rows.forEach(g=>{T.f+=g.f;T.o+=g.o;T.m+=g.m;T.n+=g.n;});
 const noun=c==='AG'?'organisations':'roles';
 const cols=[].concat(byM?[{k:'mo',l:'Month',f:g=>ecLab(g.mo),sv:g=>g.mo}]:[],
  [{k:'lab',l:ECFIRST[c],f:g=>'<span style="white-space:nowrap">'+esc(g.lab)+'</span>'},
   {k:'f',l:'Fixed-site',n:1,f:g=>fmt(g.f)},{k:'o',l:'Outreach',n:1,f:g=>fmt(g.o)},
   {k:'m',l:'Mobile',n:1,f:g=>fmt(g.m)},{k:'n',l:'Total visits',n:1,f:g=>fmt(g.n)},
   {k:'sh',l:'Share',n:1,sv:g=>T.n?g.n/T.n:0,f:g=>T.n?pc(g.n/T.n*100):'–'}]);
 const grain=fmt(rows.length)+' '+(byM?noun.replace(/s$/,'')+'-months':noun);
 const cell={mo:byM?'Total':'',lab:'Total · '+grain,f:fmt(T.f),o:fmt(T.o),m:fmt(T.m),n:fmt(T.n),sh:T.n?'100%':'–'};
 drawTable('t'+c,cols,rows,'n',-1,'No '+(c==='AG'?'organisation':'designation')+' labels for this selection.',{cell});
 el('cnt'+c+'t').textContent=grain+' · '+fmt(T.n)+' visits · '+ecPer(c);
 el('ec'+c+'N').textContent=ecGeo(c)+(byM?' · one row per label per month':' · one row per label');
 el('cap'+c).textContent=c==='AG'
  ?'One row per organisation label at the scope chosen above: fixed-site, outreach and mobile checklist visits summed over '
   +(byM?'each district-month':'the selected months')+'. The chart above it keeps the pane-wide selection, so it does not move with these picks. Monitor names and CNICs are never read into this payload.'
  :'One row per role at the scope chosen above, after normalising the exports\' free-text spellings (about 200 variants of "1st level supervisor" collapse into one role). Blank fields stay "(not stated)" rather than being dropped; only the role label is kept, never the monitor.';
 const H=(byM?['Month']:[]).concat([ECFIRST[c],'Fixed-site visits','Outreach visits','Mobile visits','Total visits','Share %']);
 const DR=rows.map(g=>[].concat(byM?[g.mo]:[],[g.lab,g.f,g.o,g.m,g.n,T.n?(g.n/T.n*100).toFixed(1):'']));
 DR.push([].concat(byM?['all selected']:[],['TOTAL · '+grain,T.f,T.o,T.m,T.n,T.n?'100.0':'']));
 ecDL(c,H,DR);
}
function ecUcMeta(){
 const DM={};(ERCA.rows||[]).forEach(r=>{DM[r.ed]={ds:r.ds,dv:r.dv};});
 return (ERCA.u||[]).map(a=>{const d=DM[a[0]]||{ds:[],dv:''};return {ed:a[0],dv:d.dv,ds:d.ds,uc:a[1]};});
}
function ecDrawUC(){
 const k='RF',s=ECSC[k],byM=s.by==='m',mm=ecMon(k),U=ERCA.u||[],M=ecUcMeta();
 const pcR=p=>p==null?'–':`<span style="color:${p>=70?'#16a34a':p>=50?'#d97706':'#dc2626'}">${p.toFixed(0)}%</span>`;
 const pct=g=>{g.p_bcg=rvP(g.bcg,g.k);g.p_p3=rvP(g.p3,g.k);g.p_mr1=rvP(g.mr1,g.k);return g;};
 let rows;
 if(!mm&&!byM)rows=U.map((a,i)=>({...M[i],v:a[2],k:a[3],bcg:a[4],p3:a[5],mr1:a[6],m0:a[7],m1:a[8],mo:''}));
 else if(!(ERCA.um||[]).length)rows=[];
 else{const acc={};
  (ERCA.um||[]).forEach(r=>{const m=M[r[1]];if(!m||!ecUcOk(k,m))return;const mo=(ERCA.mos||[])[r[0]];
   if(mm&&mm.indexOf(mo)<0)return;const key=(byM?mo+'|':'')+r[1];
   const g=acc[key]=acc[key]||{ed:m.ed,dv:m.dv,ds:m.ds,uc:m.uc,mo:byM?mo:'',v:0,k:0,bcg:0,p3:0,mr1:0,m0:mo,m1:mo};
   g.v+=r[2];g.k+=r[3];g.bcg+=r[4];g.p3+=r[5];g.mr1+=r[6];if(mo<g.m0)g.m0=mo;if(mo>g.m1)g.m1=mo;});
  rows=Object.keys(acc).map(x=>acc[x]).filter(g=>g.k);}
 rows=rows.filter(g=>ecUcOk(k,g)).map(pct).sort((x,y)=>(x.p_p3==null?999:x.p_p3)-(y.p_p3==null?999:y.p_p3));
 const cols=[].concat(byM?[{k:'mo',l:'Month',f:g=>ecLab(g.mo),sv:g=>g.mo}]:[],
  [{k:'ed',l:'District',f:g=>ecDlnk(k,g.ed)},{k:'uc',l:'UC (as recorded)'},
   {k:'v',l:'Visits',n:1,f:g=>fmt(g.v)},{k:'k',l:'Children',n:1,f:g=>fmt(g.k)},
   {k:'p_bcg',l:'BCG',cls:'ec',f:g=>pcR(g.p_bcg)},{k:'p_p3',l:'Penta-3',cls:'ec',f:g=>pcR(g.p_p3)},
   {k:'p_mr1',l:'MR-1',cls:'ec',f:g=>pcR(g.p_mr1)}],
  byM?[]:[{k:'per',l:'Monitored',f:g=>ecLab(g.m0)+' – '+ecLab(g.m1)}],
  [{k:'st',l:'Status',sv:g=>(g.k<20||g.p_p3==null)?1:g.p_p3<50?3:g.p_p3<65?2:0,
    f:g=>(g.k<20||g.p_p3==null)?'':g.p_p3<50?tag('t-crit','Focus'):g.p_p3<65?tag('t-low','Watch'):''}]);
 const T={v:0,k:0,bcg:0,p3:0,mr1:0};rows.forEach(g=>{T.v+=g.v;T.k+=g.k;T.bcg+=g.bcg;T.p3+=g.p3;T.mr1+=g.mr1;});
 const grain=fmt(rows.length)+' '+(byM?'UC-months':'UCs');
 const cell={mo:byM?'Total':'',ed:'Total · '+grain,uc:ecPer(k),v:fmt(T.v),k:fmt(T.k),
  p_bcg:pcR(rvP(T.bcg,T.k)),p_p3:pcR(rvP(T.p3,T.k)),p_mr1:pcR(rvP(T.mr1,T.k)),per:'',st:''};
 drawTable('tRF',cols,rows.slice(0,1500),'p_p3',1,'No union council in this selection.',{cell});
 const FUn=rows.filter(g=>g.k>=20&&g.p_p3!=null&&g.p_p3<50).length;
 el('cntRF').textContent=grain+(FUn?' · '+fmt(FUn)+' flagged':'')+' · '+ecPer(k);
 el('ecRFN').textContent=ecGeo(k)+(byM?' · one row per UC per month':' · one row per UC')
  +(rows.length>1500?' · worst 1,500 on screen, the total and the download cover all '+fmt(rows.length):'');
 const uKP=rows.reduce((q,g)=>[q[0]+g.p3,q[1]+g.k],[0,0]);
 el('capRF').textContent=(mm||byM
   ?'The rows are union councils seen in the months picked above, re-summed from the UC × month grain of the RCA exports rather than split out of a whole-period figure. '
   :'UCs are aggregated over '+(ERCA.from||'')+' – '+(ERCA.to||'')+' ')
  +'and named as monitors recorded them (spelling variants can split a UC; '+fmt(U.length)+' in total across KP). Focus = Penta-3 confirmed below 50% with 20+ children checked at the row\'s own grain; Watch = below 65%. Confirmed average in this selection: '
  +(uKP[1]?(uKP[0]/uKP[1]*100).toFixed(1):'–')+'%.';
 const H=(byM?['Month']:[]).concat(['District','Division','UC (as recorded)','Visits','Children checked','BCG %','Penta-3 %','MR-1 %','First month','Last month','Status']);
 const DR=rows.map(g=>[].concat(byM?[g.mo]:[],[g.ed,g.dv,g.uc,g.v,g.k,X(g.p_bcg),X(g.p_p3),X(g.p_mr1),g.m0,g.m1,
  (g.k<20||g.p_p3==null)?'':g.p_p3<50?'Focus':g.p_p3<65?'Watch':'']));
 DR.push([].concat(byM?['all selected']:[],['TOTAL · '+grain,ecGeo(k),'',T.v,T.k,X(rvP(T.bcg,T.k)),X(rvP(T.p3,T.k)),
  X(rvP(T.mr1,T.k)),mm&&mm.length===1?mm[0]:(ERCA.from||''),(ERCA.to||''),'']));
 ecDL(k,H,DR);ecBind(k);
}
"""

EMPTY_OLD = ("el('tRV').innerHTML='';el('btnRVcsv').disabled=true;el('tRF').innerHTML='';el('btnRFcsv').disabled=true;"
             "el('cntRF').textContent='';el('capv5').textContent='';el('capv6').textContent='';el('capRF').textContent='';"
             "['tAG','tDG'].forEach(id=>el(id).innerHTML='');"
             "['cntAG','cntDG','capfm5','capfm6','capAG','capDG'].forEach(id=>el(id).textContent='');"
             "el('btnAGcsv').disabled=true;el('btnDGcsv').disabled=true;return;}")
EMPTY_NEW = ("el('tRV').innerHTML='';el('tRF').innerHTML='';['tAG','tDG'].forEach(id=>el(id).innerHTML='');"
             "['cntAG','cntDG','cntRV','cntRF','cntAGt','cntDGt','capfm5','capfm6','capAG','capDG','capv5','capv6','capRF']"
             ".forEach(id=>el(id).textContent='');ecClear();return;}")

OLD_TAIL = """// focus UCs (whole-period RCA by UC, names as recorded by monitors)"""

MARKUP = [
    ('<span style="flex:1"></span><button class="btn" id="btnAGcsv">Download (Excel)</button></div><div id="fm5"',
     '<span style="flex:1"></span></div><div id="fm5"'),
    ('<span style="flex:1"></span><button class="btn" id="btnDGcsv">Download (Excel)</button></div><div id="fm6"',
     '<span style="flex:1"></span></div><div id="fm6"'),
    ('<div class="tblhdr"><h3 style="margin:0">Organisation-wise visits</h3><span class="cnt">same selection as the charts above</span>'
     '<span style="flex:1"></span></div>\r\n<div class="scroll" style="max-height:420px"><table id="tAG">',
     '<div class="tblhdr"><h3 style="margin:0">Organisation-wise visits</h3><span class="cnt" id="cntAGt"></span>'
     '<span style="flex:1"></span></div>\r\n<div class="ecbar" id="ecAGB"></div>\r\n<div class="scroll" style="max-height:420px"><table id="tAG">'),
    ('<div class="tblhdr"><h3 style="margin:0">Designation-wise visits</h3><span class="cnt">monitor\'s role as recorded on the checklist</span>'
     '<span style="flex:1"></span></div>\r\n<div class="scroll" style="max-height:420px"><table id="tDG">',
     '<div class="tblhdr"><h3 style="margin:0">Designation-wise visits</h3><span class="cnt" id="cntDGt">monitor\'s role as recorded on the checklist</span>'
     '<span style="flex:1"></span></div>\r\n<div class="ecbar" id="ecDGB"></div>\r\n<div class="scroll" style="max-height:420px"><table id="tDG">'),
    ('<button class="btn" id="btnRFcsv">Download (CSV)</button></div></div>\r\n<div class="scroll" style="max-height:560px"><table id="tRF">',
     '</div></div>\r\n<div class="ecbar" id="ecRFB"></div>\r\n<div class="scroll" style="max-height:560px"><table id="tRF">'),
    ('<button class="btn" id="btnRVcsv">Download (CSV)</button></div></div>\r\n<div class="scroll" style="max-height:560px"><table id="tRV">',
     '</div></div>\r\n<div class="ecbar" id="ecRVB"></div>\r\n<div class="scroll" style="max-height:560px"><table id="tRV">'),
]

XLT_OLD = "const XLTAB={ptp_district_inventory:'District inventory'"
XLT_NEW = ("const XLTAB={EPIFM:'Field monitoring by district',EPIOR:'Supervisory visits by organisation',\n"
           " EPIRO:'Supervisory visits by designation',EPIZC:'RCA coverage by union council',\n"
           " ptp_district_inventory:'District inventory'")


def crlf(block):
    return '\r\n'.join(block.replace('\r\n', '\n').rstrip('\n').split('\n'))


def nl(s):
    """Normalize any newline in an anchor/replacement to the master's CRLF, without doubling."""
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def splice(v, start_anchor, end_anchor, repl):
    """Remove the whole lines from the line holding start_anchor to the line holding end_anchor."""
    i = v.text.find(start_anchor)
    v.require(i >= 0, 'start anchor absent: %.60s' % start_anchor)
    v.require(v.text.count(start_anchor) == 1, 'start anchor not unique: %.60s' % start_anchor)
    j = v.text.find(end_anchor, i)
    v.require(j >= 0, 'end anchor absent after start: %.60s' % end_anchor)
    ls = v.text.rfind('\r\n', 0, i) + 2
    le = v.text.find('\r\n', j)
    v.require(le > ls, 'no line end after end anchor')
    return v.text[:ls] + repl + v.text[le + 2:], v.text[ls:le]


def repair():
    """Bring the installed module up to the template without re-injecting the whole block.

    Three findings from driving the build in the browser, none of which node --check could see:
    divLabel is IIFE-local to the zero-dose register, so the first ecRender threw and left all four
    tables empty; emDist folds Kurram Upper and Kurram Lower and Central onto one key, so two rows of
    one table printed the identical word; and the district cells were drawn with dz(), whose jump the
    register's own bindZ never reaches here, leaving 1,445 dead buttons. Scoped to the module span so
    the divLabel/dz uses elsewhere on the page stay put."""
    cfg, vs = dashpatch.load_variants()
    v = [x for x in vs if x.rel == 'index.html'][0]
    a = v.text.find('// ---------- per-table scope for the EPI compliance tables ----------')
    b = v.text.find('function renderERv(){', a)
    v.require(a >= 0 and b > a, 'module span not found')
    seg = v.text[a:b]
    anchor = [x for x in seg.split('\r\n') if x.startswith('const ecDivs=')]
    v.require(len(anchor) == 1, 'ecDivs line not unique in the module')
    jl = JS.replace('\r\n', '\n').split('\n')

    def block(from_prefix, to_prefix):
        p = [n for n, x in enumerate(jl) if x.startswith(from_prefix)]
        q = [n for n, x in enumerate(jl) if x.startswith(to_prefix)]
        v.require(len(p) == 1 and len(q) == 1 and q[0] > p[0], 'template block not found: %.40s' % from_prefix)
        return crlf('\n'.join(jl[p[0]:q[0]]))

    dv = block('// The payload stores divisions as', "// emDist folds each export's district")
    ln = block("// emDist folds each export's district", 'const ecDists=')
    add = dv + ln
    for name in ('ecDvLab', 'ecKeyLab', 'ecDlab', 'ecDlnk', 'ecBind'):
        v.require(('const %s=' % name) in add or ('function %s(' % name) in add, 'template lacks %s' % name)
    if 'const ecDvLab=' not in seg:
        seg = seg.replace(anchor[0] + '\r\n', anchor[0] + '\r\n' + dv + '\r\n', 1)
    if 'function ecBind(' not in seg:
        dl = [x for x in seg.split('\r\n') if x.startswith('const ecDvLab=')]
        v.require(len(dl) == 1, 'ecDvLab anchor not unique for the label block')
        seg = seg.replace(dl[0] + '\r\n', dl[0] + '\r\n' + ln + '\r\n', 1)
    v.require(seg.count('divLabel(') == 4 or 'const ecDvLab=' in seg,
              'unexpected divLabel count in module: %d' % seg.count('divLabel('))
    seg = seg.replace('divLabel(', 'ecDvLab(')
    # The explanatory comment names the old helper, so test for calls rather than the bare word.
    v.require(seg.count('divLabel(') == 0, 'a divLabel call survived')
    v.require(seg.count('dz(emDist(g.ed)||g.ed)') + seg.count('ecDlnk(k,g.ed)') == 2,
              'district cells not where the repair expects them: %d dz, %d ecDlnk'
              % (seg.count('dz(emDist'), seg.count('ecDlnk(k,g.ed)')))
    seg = seg.replace('dz(emDist(g.ed)||g.ed)', 'ecDlnk(k,g.ed)')
    v.require(seg.count('dz(emDist(') == 0, 'a dz() district cell survived')
    v.require(seg.count('ecDL(k,H,DR);') == 2, 'ecDL tail anchors moved: %d' % seg.count('ecDL(k,H,DR);'))
    seg = seg.replace(' ecDL(k,H,DR);\r\n}', ' ecDL(k,H,DR);ecBind(k);\r\n}')
    v.require(seg.count('ecDlnk(k,g.ed)') == 2 and seg.count('ecDL(k,H,DR);ecBind(k);') == 2,
              'repair counts wrong: %d links, %d binds' % (seg.count('ecDlnk(k,g.ed)'),
                                                           seg.count('ecDL(k,H,DR);ecBind(k);')))
    v.require(seg.count('const ecDvLab=') == 1 and seg.count('function ecBind(') == 1,
              'helper redefined in the module')
    v.text = v.text[:a] + seg + v.text[b:]
    dashpatch.assert_crlf(v)
    print('variant %s: %d -> %d chars' % (v.rel, len(v.orig), len(v.text)))
    if v.orig == v.text:
        print('already repaired, nothing written')
        return
    dashpatch.write_variants([v])
    print('written %s md5=%s' % (v.path, v.md5()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--repair', action='store_true', help='fix the installed module in place')
    a = ap.parse_args()
    if a.repair:
        repair()
        return
    cfg, vs = dashpatch.load_variants()
    v = [x for x in vs if x.rel == 'index.html'][0]

    esup = srcutil.read_text(os.path.join(OUT, 'esup.json')).strip()
    erca = srcutil.read_text(os.path.join(OUT, 'erca.json')).strip()
    for name, blob in (('ESUP', esup), ('ERCA', erca)):
        if dashpatch.swap_payload(v, name, blob):
            print('swapped %s (%d chars)' % (name, len(blob)))
        else:
            print('%s already current' % name)

    # 1. CSS
    v.require(v.count('.hmcopt span{flex:1}') == 1, 'css anchor not unique')
    v.text = v.text.replace('.hmcopt span{flex:1}', '.hmcopt span{flex:1}\r\n' + crlf(CSS), 1)
    v.changes.append('css .ecbar block')

    # 2. markup
    for old, new in MARKUP:
        o, n = nl(old), nl(new)
        v.require(v.count(o) == 1, 'markup anchor absent/ambiguous: %.70s' % old)
        v.text = v.text.replace(o, n, 1)
    v.changes.append('4 table headers + 2 chart headers')

    # 3. XLTAB
    v.require(v.count(XLT_OLD) == 1, 'XLTAB anchor not unique')
    v.text = v.text.replace(XLT_OLD, nl(XLT_NEW), 1)
    v.changes.append('XLTAB epi prefixes')

    # 4. orgDG: the hand-rolled table helper, its two calls, and the two mis-routed downloads
    v.text, gone = splice(v, "const table=(id,L,T,first)=>{if(!T){el(id).innerHTML='';return;}",
                           "el(id).innerHTML=h;};", '')
    v.require("el(id).innerHTML=h;};" in gone and gone.count('\r\n') == 6, 'table helper span wrong: %d lines' % (gone.count('\r\n') + 1))
    v.changes.append('orgDG table helper removed (%d chars)' % len(gone))
    old = "\r\n table('tAG',LA,TA,'Organisation'); table('tDG',LD,TD,'Designation');"
    v.require(v.count(old) == 1, 'orgDG table calls not found')
    v.text = v.text.replace(old, '', 1)

    # 4b. orgDG's two captions and its two chart-header download handlers: the captions are now
    # written per table (they must state the table's own scope), and the handlers are the pair that
    # sent CSV bytes out under an .xlsx name.
    v.text, gone = splice(v, "el('capAG').textContent=", "LD.reduce((a,x)=>a+x.m,0),TD,'100.0']]));", '')
    v.require(gone.count('\r\n') == 7, 'orgDG handler span wrong: %d lines' % (gone.count('\r\n') + 1))
    v.changes.append('orgDG captions + 2 download handlers removed (%d chars)' % len(gone))

    # 5. the whole focus-UC + district-table tail of renderERv, replaced by the four scoped draws
    v.require(v.count(OLD_TAIL) == 1, 'renderERv tail anchor not unique')
    i = v.text.find(OLD_TAIL)
    ls = v.text.rfind('\r\n', 0, i) + 2
    end = "el('btnRVcsv').onclick=()=>csvDownload('EPI_Field_Monitoring_'+_slug()+'.csv',H,rows);}"
    j = v.text.find(end, i)
    v.require(j > i, 'renderERv tail end anchor absent')
    le = v.text.find('\r\n', j)
    tail = (" // the four compliance tables draw themselves, each at the scope picked in its own bar\r\n"
            " ECIDS.forEach(ecRender);")
    v.changes.append('renderERv tail %d -> %d chars' % (le - ls, len(tail)))
    v.text = v.text[:ls] + nl(tail) + v.text[le:]

    # 6. the empty-data branch must clear the new controls, not the retired buttons
    v.require(v.count(nl(EMPTY_OLD)) == 1, 'empty-state anchors not found')
    v.text = v.text.replace(nl(EMPTY_OLD), nl(EMPTY_NEW), 1)
    v.require('btnAGcsv' not in v.text and 'btnDGcsv' not in v.text, 'retired button ids still present')
    v.require('btnRFcsv' not in v.text and 'btnRVcsv' not in v.text, 'retired download ids still present')

    # 7. the new module, straight before renderERv
    v.require(v.count('function renderERv(){') == 1, 'renderERv anchor not unique')
    v.text = v.text.replace('function renderERv(){', crlf(JS) + '\r\nfunction renderERv(){', 1)
    v.changes.append('compliance module %d chars' % len(JS))

    dashpatch.assert_crlf(v)
    for probe in ('ECIDS.forEach(ecRender);', 'function ecDrawUC(){', 'id="ecRFB"', '.ecbar{display:flex',
                  "EPIZC:'RCA coverage by union council'", '"mos":', '"um":'):
        v.require(probe in v.text, 'post-check absent: %s' % probe)
    v.require(v.text.count('function ecDraw(') == 1, 'ecDraw defined more than once')
    print('variant %s: %d -> %d chars' % (v.rel, len(v.orig), len(v.text)))
    for c in v.changes:
        print('  - %s' % c)
    if a.dry_run:
        print('dry run: nothing written')
        return
    dashpatch.write_variants([v])
    print('written %s md5=%s' % (v.path, v.md5()))


if __name__ == '__main__':
    main()
