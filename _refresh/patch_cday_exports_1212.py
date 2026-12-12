import io, sys

P = 'index.html'
CRLF = '\r\n'
with io.open(P, 'r', encoding='utf-8', newline='') as f:
    s = f.read()
assert s.count(CRLF) == s.count('\n'), 'master is not pure CRLF'


def one(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)


# ------------------------------------------------------------------ CSS
one('#p-cday .hmcbtn{min-width:112px}' + CRLF + '</style>',
    '#p-cday .hmcbtn{min-width:112px}' + CRLF +
    '#p-cday .cdins{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:10px 18px;margin-bottom:14px}' + CRLF +
    '#p-cday .cdins .cdih{grid-column:1/-1;font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--color-text-muted)}' + CRLF +
    '#p-cday .cdins .cdi{font-size:12.8px;line-height:1.5;border-left:3px solid var(--color-primary);padding:1px 0 1px 10px}' + CRLF +
    '#p-cday .cdins .cdi b{color:var(--color-text)}' + CRLF +
    '#cdMapGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}' + CRLF +
    '.cdmcell{border:1px solid var(--color-border-light);border-radius:10px;padding:8px 10px 6px;background:#fff;min-width:0}' + CRLF +
    '.cdmcell h4{margin:0 0 5px;font-size:12.5px;display:flex;justify-content:space-between;gap:8px;align-items:baseline}' + CRLF +
    '.cdmcell h4 span{font-size:11px;color:var(--color-text-muted);font-weight:500;white-space:nowrap}' + CRLF +
    '.cdmbar{height:7px;border-radius:4px;margin:0 0 3px;border:1px solid var(--color-border-light)}' + CRLF +
    '.cdmleg{display:flex;justify-content:space-between;font-size:10.5px;color:var(--color-text-muted);margin-bottom:4px}' + CRLF +
    '.cdmcell svg{width:100%;display:block;aspect-ratio:706.2/1000}' + CRLF +
    '@media (max-width:700px){#cdMapGrid{grid-template-columns:1fr}}' + CRLF +
    '</style>')

# ------------------------------------------------------------------ toolbar
one(' <button type="button" class="btn" id="cdCsvD" title="District table for the scope currently in view">Districts (CSV)</button>' + CRLF +
    ' <button type="button" class="btn" id="cdCsvU" title="UC table for the scope currently in view">UCs (CSV)</button>',
    ' <button type="button" class="btn" id="cdCsvD" title="District table for the scope currently in view">Districts (CSV)</button>' + CRLF +
    ' <button type="button" class="btn" id="cdCsvU" title="UC table for the scope currently in view">UCs (CSV)</button>' + CRLF +
    ' <button type="button" class="btn" id="cdXl" title="Districts, UCs, a division roll-up and a read-me in one workbook \u2014 for the scope and filters in view">Workbook (xlsx)</button>' + CRLF +
    ' <button type="button" class="btn" id="cdPpt" title="A short deck for the core team: numbers, map, charts, the districts to look at first, and the sources">Deck (pptx)</button>' + CRLF +
    ' <button type="button" class="btn" id="cdBriefB" title="One-page A4 brief for the EOC coordinator, ready to forward">Brief (PDF)</button>')

# ------------------------------------------------------------------ markup
one('<div class="hint" id="cdHint"></div>' + CRLF + '<div class="kpis" id="cdKpis"></div>',
    '<div class="hint" id="cdHint"></div>' + CRLF + '<div class="kpis" id="cdKpis"></div>' + CRLF +
    '<div class="card cdins" id="cdIns"></div>' +
    '<div class="card" id="cdMapCard">' + CRLF +
    ' <div class="tblhdr"><h3 style="margin:0">District map</h3><span class="cnt" id="cdMapCnt"></span><span style="flex:1"></span>'
    '<button type="button" class="hmcbtn synmsb" id="cdMapB" aria-label="Indicators (multi-select)"><span></span>'
    '<svg width="10" height="7" viewBox="0 0 10 7" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
    '<button type="button" class="btn" id="cdMapPng" title="PNG of the first map on screen">Map PNG</button>'
    '<button type="button" class="btn" id="cdMapJpg" title="JPEG of the first map on screen">Map JPG</button></div>' + CRLF +
    ' <div id="cdMapGrid"></div>' + CRLF +
    ' <div class="cap" id="cdMapCap"></div>' + CRLF +
    '</div>')

# ------------------------------------------------------------------ JS: replace cdExport with shared sheet builders + slug
old_exp = s[s.find('function cdExport(which){'):s.find('function renderCDay(){')]
new_exp = r'''function cdScSlug(){
 const p=[];
 if(CDY.div)p.push(CDY.div.replace(/[^A-Za-z0-9]+/g,'_'));
 if(CDY.dist.size===1)p.push(String(DNAME([...CDY.dist][0])).replace(/[^A-Za-z0-9]+/g,'_'));
 else if(CDY.dist.size)p.push(CDY.dist.size+'dist');
 else if(!CDY.div)p.push('KP');
 if(CDY.camp==='DEC-26-1'&&CDY.mod!=='all')p.push(CDY.mod==='ext'?'EXT':'U5');
 if(CDY.teh.size)p.push(CDY.teh.size+'teh');
 if(CDY.uc.size)p.push(CDY.uc.size+'uc');
 return p.join('_');
}
function cdFileStem(what){
 return cdCampOf().l.replace(/\s+/g,'_')+'_daily_analysis_'+what+'_'+cdScSlug()+'_'+CDLIVE.asof;
}
function cdDistSheet(R){
 const H=['District','Division','Age band','Overall target','Vaccinated','Coverage %','Still missed','Still missed % of HH target','Still NA','Still refusals','Leftover','Recorded ZD','ICM children missed','ICM clusters','Supervisor UCs assessed','Supervisor UCs passed','Team visits','UCs started','UCs in register'];
 const rows=R.map(r=>[DNAME(r.d),r.dv,r.ext?'0-10 extended':'under-5',r.tg,r.vo,r.cov==null?'':Math.round(r.cov*100)/100,r.sm,r.smp==null?'':Math.round(r.smp*100)/100,r.sna,r.srf,r.left,r.zd,r.mi,r.cl,r.mua,r.mup,r.tv,r.us,r.ucp]);
 return {H:H,rows:rows};
}
function cdUcSheet(){
 const isDec=CDY.camp==='DEC-26-1';
 const reg=cdRegRows().filter(r=>(CDY.div?r.dv===CDY.div:true)&&(!CDY.dist.size||CDY.dist.has(r.d))&&(!CDY.teh.size||CDY.teh.has(r.d+'|'+r.t))&&(!CDY.uc.size||CDY.uc.has(r.d+'|'+r.t+'|'+r.u)));
 let H,rows;
 if(isDec){
  const M={};(ICMDD.u||[]).forEach(x=>{M[x[1]+'|'+x[2]+'|'+x[3]]=x;});
  H=['District','Tehsil','UC','Clusters','Households','Children seen','Missed','Not available','Refusals','Other missed','Recalled','Recalled vaccinated'];
  rows=reg.map(r=>{const u=M[r.d+'|'+r.t+'|'+r.u]||[];return [DNAME(r.d),r.t,r.u,u[4]||0,u[5]||0,u[15]||0,u[8]||0,u[11]||0,u[12]||0,Math.max(0,(u[8]||0)-(u[11]||0)-(u[12]||0)),u[6]||0,u[7]||0];});
 }else{
  H=['District','Tehsil','UC','Target','Vaccinated','Coverage %','Still NA','Refusals','Leftover','Still missed','Clusters'];
  const M={};cdNovRows().forEach(o=>{M[o.d+'|'+o.t+'|'+o.u]=o;});
  rows=reg.map(r=>{const o=M[r.d+'|'+r.t+'|'+r.u]||{};const cov=(o.tg&&o.vac!=null)?Math.round(o.vac/o.tg*10000)/100:'';return [DNAME(r.d),r.t,r.u,o.tg,o.vac,cov,o.sna,o.srf,o.slo,(o.sna||0)+(o.srf||0)+(o.slo||0),o.cl];});
 }
 return {H:H,rows:rows};
}
function cdExport(which){
 if(which==='d'){const t=cdDistSheet(cdScoped());cqCSV(cdFileStem('districts'),t.H,t.rows,'');}
 else{const t=cdUcSheet();cqCSV(cdFileStem('UCs'),t.H,t.rows,'');}
}

/* ---------- derived insights ---------- */
function cdInsightItems(R){
 const isDec=CDY.camp==='DEC-26-1';
 const S=k=>R.reduce((a,r)=>a+(r[k]||0),0);
 const out=[];
 const tg=S('tg'),vo=S('vo'),sm=S('sm'),sna=S('sna'),srf=S('srf'),left=S('left');
 const cov=R.filter(r=>r.cov!=null).sort((a,b)=>a.cov-b.cov);
 if(cov.length>=2){
  const low=cov.slice(0,3);
  out.push({h:'Lowest coverage',
   t:low.map(r=>DNAME(r.d)+' '+r.cov.toFixed(1)+'%').join(', ')+', at the bottom of the '+cov.length+'-district view. '
    +(tg?'The scope as a whole sits at '+(vo/tg*100).toFixed(2)+'% of the overall target.':'')});
 }
 if(sm>0){
  const top=R.slice().sort((a,b)=>(b.sm||0)-(a.sm||0)).slice(0,3);
  const t3=top.reduce((a,r)=>a+(r.sm||0),0);
  out.push({h:'Where the children are',
   t:'three districts carry '+(t3/sm*100).toFixed(0)+'% of the '+fmt(sm)+' still missed \u2014 '
    +top.map(r=>DNAME(r.d)+' '+fmt(r.sm||0)).join(', ')
    +'. A catch-up day or extra teams in these three moves the province furthest.'});
  out.push({h:'Why they are still missed',
   t:fmt(sna)+' not available ('+(sna/sm*100).toFixed(0)+'%), '+fmt(srf)+' refusals ('+(srf/sm*100).toFixed(0)+'%), '
    +fmt(left)+' leftover ('+(left/sm*100).toFixed(0)+'%) \u2014 '
    +(srf>sna?'refusal engagement, not only revisit lists, is the larger lever this round.':'revisiting absent households is the larger lever this round.')});
 }
 const cl=S('cl'),mi=S('mi'),seen=S('seen');
 if(cl){
  const worst=R.filter(r=>r.cl&&r.seen).map(r=>({d:r.d,y:r.mi/r.seen*1000})).sort((a,b)=>b.y-a.y)[0];
  out.push({h:'ICM household check',
   t:fmt(cl)+' clusters assessed, '+fmt(seen)+' children seen and '+fmt(mi)+' found missed'
    +(seen?' \u2014 '+(mi/seen*1000).toFixed(1)+' per 1,000 children seen':'')
    +(worst?', highest in '+DNAME(worst.d)+' at '+worst.y.toFixed(1)+'.':'.')});
 }
 const ua=S('mua'),up=S('mup');
 if(ua){
  const lowS=R.filter(r=>r.mua&&r.mpp!=null).sort((a,b)=>a.mpp-b.mpp)[0];
  out.push({h:'Supervisor checklist',
   t:fmt(up)+' of '+fmt(ua)+' assessed UCs passed ('+(up/ua*100).toFixed(0)+'%)'
    +(lowS?'; the weakest is '+DNAME(lowS.d)+' at '+lowS.mpp.toFixed(0)+'% of '+lowS.mua+' UCs.':'.')});
 }
 if(isDec){
  const typed=R.filter(r=>r.us!=null);
  if(typed.length){
   const ucp=S('ucp'),st=typed.reduce((a,r)=>a+(r.us||0),0);
   const gap=typed.filter(r=>r.ucp&&r.us<r.ucp).length;
   out.push({h:'UCs started vaccination',
    t:fmt(st)+' of '+fmt(ucp)+' UCs in the register have started ('+(ucp?(st/ucp*100).toFixed(0):'\u2013')+'%); '
     +gap+' district'+(gap===1?'':'s')+' report fewer UCs started than they hold.'});
  }else{
   out.push({h:'UCs started vaccination',
    t:'no district has typed its count into the morning sheet yet, so the column stays blank until it does.'});
  }
  if(S('zd'))out.push({h:'Recorded zero dose',
   t:fmt(S('zd'))+' children were reported with no routine dose on campaign days \u2014 hand these districts to the routine team while the round data is fresh.'});
 }
 return out;
}
function cdInsights(R){
 const box=el('cdIns');if(!box)return;
 const it=cdInsightItems(R);
 box.innerHTML='<div class="cdih">For the core team and the EOC coordinator \u2014 every figure derived from the tables in view</div>'
  +it.map(i=>'<div class="cdi"><b>'+esc(i.h)+'.</b> '+esc(i.t)+'</div>').join('');
}

/* ---------- district map, multi-indicator ---------- */
const CDMIND={
 cov:{l:'Coverage of overall target',hi:1,v:r=>r.cov,f:v=>v.toFixed(1)+'%',dec:0},
 smp:{l:'Still missed % of household target',hi:0,v:r=>r.smp,f:v=>v.toFixed(1)+'%',dec:0},
 sm:{l:'Children still missed',hi:0,v:r=>r.sm,f:v=>fmt(v),dec:0},
 mi:{l:'ICM children missed',hi:0,v:r=>r.mi,f:v=>fmt(v),dec:0},
 cl:{l:'ICM household clusters assessed',hi:1,v:r=>r.cl,f:v=>fmt(v),dec:0},
 zd:{l:'Recorded zero-dose children',hi:0,v:r=>r.zd,f:v=>fmt(v),dec:1},
 mpp:{l:'UCs passing the supervisor checklist',hi:1,v:r=>r.mpp,f:v=>v.toFixed(0)+'%',dec:1},
 us:{l:'UCs started vaccination',hi:1,v:r=>r.us,f:v=>fmt(v),dec:0},
 tv:{l:'Team monitoring visits filed',hi:1,v:r=>r.tv,f:v=>fmt(v),dec:1}
};
let CDMS=new Set(['cov','sm']);
const cdMindKeys=()=>Object.keys(CDMIND).filter(k=>CDY.camp==='DEC-26-1'||!CDMIND[k].dec);
function cdRamp(t){
 const S=[[241,245,249],[254,226,226],[252,165,165],[248,113,113],[153,27,27]];
 t=Math.max(0,Math.min(1,t));const x=t*(S.length-1),i=Math.min(S.length-2,Math.floor(x)),f=x-i,a=S[i],b=S[i+1];
 return 'rgb('+Math.round(a[0]+(b[0]-a[0])*f)+','+Math.round(a[1]+(b[1]-a[1])*f)+','+Math.round(a[2]+(b[2]-a[2])*f)+')';
}
function cdMapCell(k,R,big){
 const M=CDMIND[k],IN={},SEL={},UN={};
 R.forEach(r=>{IN[CDN(r.d)]=r;});
 cdDistBase().filter(cdInD).forEach(o=>{SEL[CDN(o.d)]=1;});
 cdDistBase().forEach(o=>{UN[CDN(o.d)]=1;});
 const vals=R.map(M.v).filter(v=>v!=null&&isFinite(v));
 if(!vals.length)return '<div class="cdmcell" data-k="'+k+'"><h4>'+esc(M.l)+'</h4><div class="empty">No figure in this scope.</div></div>';
 const lo=Math.min(...vals),hi=Math.max(...vals),span=(hi-lo)||1;
 const col=r=>{const v=M.v(r);if(v==null||!isFinite(v))return '#e2e8f0';
  return cdRamp(M.hi?1-(v-lo)/span:(v-lo)/span);};
 const tip=(c,r,inS,inU)=>{
  if(!inU)return DNAME(c)+'\nnot in this campaign';
  const h=DNAME(c)+'\n'+(r?r.dv+' division':'');
  if(!inS)return h+'\noutside the selected division / district';
  const v=r?M.v(r):null;
  return h+'\n'+M.l+': '+(v==null?'no figure':M.f(v));
 };
 const LAB=big?hrvLab():null;
 let svg='<svg viewBox="0 0 '+KPGEO.vb[0]+' '+KPGEO.vb[1]+'" role="img" aria-label="Khyber Pakhtunkhwa district map, '+esc(M.l)+'">';
 svg+=KPGEO.d.map(p=>{const n=CDN(p.c);
  const f=!UN[n]?'#ffffff':!SEL[n]?'#f1f5f9':(IN[n]?col(IN[n]):'#e2e8f0');
  return '<path d="'+p.p+'" fill="'+f+'" stroke="#fff" stroke-width="1.1"><title>'+esc(tip(p.c,IN[n],SEL[n],UN[n]))+'</title></path>';}).join('');
 if(big){
  const FU=KPGEO.vb[0]/540;
  svg+=LAB.filter(l=>l.ld).map(l=>'<g pointer-events="none"><line x1="'+l.cx.toFixed(1)+'" y1="'+l.cy.toFixed(1)+'" x2="'+l.x.toFixed(1)+'" y2="'+l.y.toFixed(1)+'" stroke="#334155" stroke-width="'+(0.8*FU).toFixed(2)+'" stroke-opacity=".6"/><circle cx="'+l.cx.toFixed(1)+'" cy="'+l.cy.toFixed(1)+'" r="'+(1.5*FU).toFixed(1)+'" fill="#334155"/></g>').join('');
  svg+=LAB.map(l=>'<text x="'+l.x.toFixed(1)+'" y="'+(l.y+l.fs*0.34).toFixed(1)+'" text-anchor="middle" font-size="'+l.fs.toFixed(1)+'" font-weight="600" fill="#0f172a" stroke="#fff" stroke-width="'+(l.fs*0.3).toFixed(1)+'" stroke-linejoin="round" paint-order="stroke" pointer-events="none">'+esc(l.n)+'</text>').join('');
 }
 svg+='</svg>';
 const gr=M.hi?'#991b1b,#f87171,#fecaca,#f1f5f9':'#f1f5f9,#fecaca,#f87171,#991b1b';
 return '<div class="cdmcell" data-k="'+k+'"><h4>'+esc(M.l)+'<span>'+esc(M.f(lo))+' \u2013 '+esc(M.f(hi))+'</span></h4>'
  +'<div class="cdmbar" style="background:linear-gradient(90deg,'+gr+')"></div>'
  +'<div class="cdmleg"><span>'+esc(M.f(lo))+'</span><span>'+esc(M.f(hi))+'</span></div>'+svg+'</div>';
}
function cdMap(R){
 const box=el('cdMapGrid');if(!box)return;
 const keys=cdMindKeys(),sel=keys.filter(k=>CDMS.has(k));
 if(!sel.length){box.innerHTML='<div class="empty">Pick at least one indicator.</div>';if(el('cdMapCnt'))el('cdMapCnt').textContent='';return;}
 box.style.gridTemplateColumns=sel.length===1?'1fr':'';
 box.innerHTML=sel.map(k=>cdMapCell(k,R,sel.length===1)).join('');
 const cov=R.filter(r=>r.cov!=null).length;
 if(el('cdMapCnt'))el('cdMapCnt').textContent=sel.length+(sel.length===1?' indicator':' indicators');
 if(el('cdMapCap'))el('cdMapCap').innerHTML='Colour is this scope\u2019s own range for the selected indicator \u2014 <b>darker is worse</b>, the pale slate is a district outside the selected division or district, and grey is a district with no figure for that column. '
  +'Values and decimals are as the table reports them; Peshawar and Khyber carry their own 0\u201310 denominators, so read their cells apart rather than adding them into an under-5 total. '
  +'Boundaries: '+esc(KPGEO.src)+' + '+esc(KPGEO.ucsrc)+'.';
}
function cdMapPick(){
 const b=el('cdMapB');if(!b)return;
 const keys=cdMindKeys(),items=keys.map(k=>({v:k,l:CDMIND[k].l}));
 msOpen(b,{title:'Map indicators',items:items,sel:CDMS.size?CDMS:new Set(keys),onApply:s=>{
  CDMS=new Set(s.length?s:['cov']);
  const sp=b.querySelector('span');if(sp)sp.textContent=CDMS.size+(CDMS.size===1?' indicator':' indicators');
  cdMap(cdScoped());
 }});
}

/* ---------- raster helpers ---------- */
function cdSvgImg(svg,scale){
 const vb=(svg.getAttribute('viewBox')||'').split(/[\s,]+/).map(Number),c=svg.cloneNode(true);
 c.setAttribute('xmlns','http://www.w3.org/2000/svg');
 c.setAttribute('width',String(vb[2]));c.setAttribute('height',String(vb[3]));
 c.setAttribute('font-family','"Segoe UI",Arial,sans-serif');
 const img=new Image();
 return new Promise((res,rej)=>{
  img.onload=()=>{
   const S=scale||2,cv=document.createElement('canvas');
   cv.width=Math.round(vb[2]*S);cv.height=Math.round(vb[3]*S);
   const x=cv.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,cv.width,cv.height);
   x.drawImage(img,0,0,cv.width,cv.height);
   res({url:cv.toDataURL('image/png'),w:vb[2],h:vb[3]});
  };
  img.onerror=()=>rej(new Error('map svg would not raster'));
  img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(c));});
}
async function cdMapImgs(){
 const cells=[].slice.call(el('cdMapGrid')?el('cdMapGrid').querySelectorAll('.cdmcell'):[]);
 const out=[];
 for(const c of cells){
  const svg=c.querySelector('svg');if(!svg)continue;
  const k=c.getAttribute('data-k');
  try{const im=await cdSvgImg(svg,1.6);im.t=CDMIND[k]?CDMIND[k].l:k;out.push(im);}catch(e){}
 }
 return out;
}
async function cdMapDownload(kind){
 const cells=[].slice.call(el('cdMapGrid')?el('cdMapGrid').querySelectorAll('.cdmcell'):[]);
 if(!cells.length){toast('The map is not on screen to download');return;}
 const svg=cells[0].querySelector('svg');if(!svg){toast('The map is not on screen to download');return;}
 const im=await cdSvgImg(svg,2),W=760,TB=52,LH=20;
 const H=TB+Math.round((W-24)*im.h/im.w)+LH+8;
 const cv=document.createElement('canvas'),S=2;cv.width=W*S;cv.height=H*S;
 const x=cv.getContext('2d');x.scale(S,S);x.fillStyle='#fff';x.fillRect(0,0,W,H);
 x.fillStyle='#0f172a';x.font='bold 20px "Segoe UI",Arial,sans-serif';x.fillText('KP district map \u00b7 '+CDMIND[cells[0].getAttribute('data-k')].l,16,28);
 x.fillStyle='#475569';x.font='12.5px "Segoe UI",Arial,sans-serif';x.fillText(cdScopeLabel()+' \u00b7 read '+CDLIVE.read,16,47);
 const mh=Math.round((W-24)*im.h/im.w),mw=Math.round(mh*im.w/im.h);
 x.drawImage(await new Promise((res,rej)=>{const g=new Image();g.onload=()=>res(g);g.onerror=()=>rej(new Error('img'));g.src=im.url;}),(W-mw)/2,TB,mw,mh);
 x.fillStyle='#64748b';x.font='11.5px "Segoe UI",Arial,sans-serif';
 x.fillText('Darker is worse. Source: '+KPGEO.src+'. Exported '+stamp()+'.',12,TB+mh+14);
 const a=document.createElement('a');
 a.href=cv.toDataURL(kind==='jpg'?'image/jpeg':'image/png',0.92);
 a.download='cdmap_'+CDLIVE.asof+'.'+(kind==='jpg'?'jpg':'png');
 document.body.appendChild(a);a.click();a.remove();
 toast((kind==='jpg'?'JPEG':'PNG')+' downloaded');
}

/* ---------- workbook ---------- */
function cdXlTbl(ws,head,rows){
 const hr=ws.addRow(head);hr.height=30;
 hr.font={bold:true,size:9,color:{argb:'FFFFFFFF'}};
 hr.alignment={wrapText:true,vertical:'middle'};
 hr.eachCell(c=>{c.fill={type:'pattern',pattern:'solid',fgColor:{argb:MDP_TEAL}};});
 rows.forEach(r=>ws.addRow(r));
 ws.views=[{state:'frozen',ySplit:hr.number}];
 head.forEach((h,i)=>{ws.getColumn(i+1).width=Math.max(11,Math.min(46,String(h).length+4));});
 return hr.number;
}
function cdXlHead(ws,title,sub){
 const r=ws.addRow([title]);r.font={bold:true,size:12,color:{argb:'FF0D9488'}};
 const r2=ws.addRow([sub]);r2.font={size:9,color:{argb:'FF6B7280'}};
 ws.addRow([]);
}
function cdReadMe(){
 const isDec=CDY.camp==='DEC-26-1',L=[];
 L.push('Daily analysis workbook \u2014 '+cdCampOf().l);
 L.push('Scope: '+cdScopeLabel()+'.');
 L.push('Coverage and still missed: EOC Reports Campaign Coverage, district view'+(isDec?', read '+CDLIVE.read+' \u2014 filing continues through the day.':', complete round.'));
 L.push('ICM household-cluster findings: IDIMS form 11. Supervisor checklist: MPQA. Team monitoring: NEOC exports of 12-Dec-2026 19:09\u201319:11 PKT. UCs started: district morning sheet, read by this dashboard.');
 L.push('Grain: the district sheet is whole-district. A tehsil or UC pick only chooses which districts appear there; the UC sheet is the one that binds at UC grain.');
 L.push('Age bands: Peshawar and Khyber run the 0\u201310 extended band this round; every other district is under-5. Their denominators are never added into one total.');
 L.push('Still missed = still not available + still refusals + leftover children. Coverage = vaccinated \u00f7 overall target, the portal\u2019s own cell.');
 L.push('Blank is not zero: a dash on screen means no figure was filed, and the cell here is left empty.');
 L.push('Counts only \u2014 no child, household or worker is identified in this file.');
 L.push('Made '+new Date().toLocaleString());
 return L;
}
async function cdWorkbook(){
 const b=el('cdXl');if(b)b.disabled=true;
 try{
  const X=await xlLib(),wb=new X.Workbook(),R=cdScoped(),isDec=CDY.camp==='DEC-26-1';
  wb.creator='KP Polio and Synergy Dashboard';wb.created=new Date();wb.title='Daily analysis';
  const d=cdDistSheet(R),ws=wb.addWorksheet('District table');
  cdXlHead(ws,cdCampOf().l+' \u2014 daily analysis, district table',cdScopeLabel()+' \u00b7 '+(isDec?'day '+(CDLIVE.day||1)+' \u00b7 read '+CDLIVE.read:'complete round'));
  cdXlTbl(ws,d.H,d.rows);
  const u=cdUcSheet(),wu=wb.addWorksheet('UC table');
  cdXlHead(wu,cdCampOf().l+' \u2014 UC table',u.rows.length+' UCs in view \u00b7 '+(isDec?'ICM cluster findings at UC grain':'complete-round admin UC rows'));
  cdXlTbl(wu,u.H,u.rows);
  const wd=wb.addWorksheet('Division roll-up');
  cdXlHead(wd,'Division roll-up \u2014 '+R.length+' districts in view','Each row is the sum of its districts; the last row is the total for this scope, not for the province.');
  const G={};R.forEach(r=>{const g=G[r.dv]||(G[r.dv]={dv:r.dv,n:0,tg:0,vo:0,sm:0,na:0,rf:0,left:0,zd:0,mi:0,cl:0,ua:0,up:0,us:0,ucp:0,usN:0});
   g.n++;g.tg+=r.tg||0;g.vo+=r.vo||0;g.sm+=r.sm||0;g.na+=r.sna||0;g.rf+=r.srf||0;g.left+=r.left||0;
   g.zd+=r.zd||0;g.mi+=r.mi||0;g.cl+=r.cl||0;g.ua+=r.mua||0;g.up+=r.mup||0;g.ucp+=r.ucp||0;
   if(r.us!=null){g.us+=r.us;g.usN++;}});
  const dv=[...new Set(R.map(r=>r.dv))].sort((a,b)=>{const ia=CDDORD.indexOf(a),ib=CDDORD.indexOf(b);return (ia<0?99:ia)-(ib<0?99:ib);});
  const gs=dv.map(k=>G[k]);
  cdXlTbl(wd,['Division','Districts','Overall target','Vaccinated','Coverage %','Still missed','Still NA','Still refusals','Leftover','Recorded ZD','ICM children missed','ICM clusters','Supervisor UCs assessed','Supervisor UCs passed','UCs started','UCs in register'],
   gs.map(g=>[g.dv,g.n,g.tg,g.vo,g.tg?Math.round(g.vo/g.tg*10000)/100:'',g.sm,g.na,g.rf,g.left,g.zd,g.mi,g.cl,g.ua,g.up,g.usN?g.us:'',g.ucp]));
  const T=gs.reduce((a,g)=>{Object.keys(g).forEach(k=>{if(k!=='dv')a[k]=(a[k]||0)+g[k];});return a;},{});
  wd.addRow(['Total \u2014 '+R.length+' districts in view',T.n,T.tg,T.vo,T.tg?Math.round(T.vo/T.tg*10000)/100:'',T.sm,T.na,T.rf,T.left,T.zd,T.mi,T.cl,T.ua,T.up,T.usN?T.us:'',T.ucp]).font={bold:true};
  const rm=wb.addWorksheet('Read me',{views:[{showGridLines:false}]});
  rm.getColumn(1).width=118;
  cdReadMe().forEach((t,i)=>{const r=rm.addRow([t]);r.alignment={wrapText:true,vertical:'top'};r.font=i===0?{bold:true,size:12,color:{argb:'FF0D9488'}}:{size:10};});
  const buf=await wb.xlsx.writeBuffer();
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([buf],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}));
  a.download=cdFileStem('workbook')+'.xlsx';
  document.body.appendChild(a);a.click();a.remove();
  toast('Workbook downloaded \u2014 districts, UCs, division roll-up and read-me');
 }catch(e){
  console.error('cday workbook',e);
  toast('The workbook could not be built: '+((e&&e.message)||'unknown error'));
 }finally{if(b)b.disabled=false;}
}

/* ---------- charts as images ---------- */
async function cdChartImg(id){
 const ch=(Highcharts.charts||[]).find(z=>z&&z.renderTo===el(id));
 if(!ch)return null;
 try{return await SYN.chartImg(ch,'png');}catch(e){return null;}
}

/* ---------- deck ---------- */
async function cdDeck(){
 const b=el('cdPpt');if(b)b.disabled=true;
 toast('Preparing the deck\u2026');
 const F='Segoe UI',TEAL='0E7490',DARK='0F172A',GREY='475569';
 try{
  await loadPptx();
  const P=window.PptxGenJS,p=new P(),R=cdScoped(),isDec=CDY.camp==='DEC-26-1';
  p.layout='LAYOUT_WIDE';p.title=cdCampOf().l+' daily analysis';p.subject=cdScopeLabel();
  const S=k=>R.reduce((a,r)=>a+(r[k]||0),0);
  const tg=S('tg'),vo=S('vo'),sm=S('sm');
  const cov=tg?vo/tg*100:null;
  const head=(sl,t,sub)=>{
   sl.addShape(p.ShapeType.rect,{x:0,y:0,w:13.333,h:0.12,fill:{color:TEAL},line:{color:TEAL}});
   sl.addText(t,{x:0.5,y:0.24,w:12.3,h:0.55,fontFace:F,fontSize:22,bold:true,color:TEAL});
   if(sub)sl.addText(sub,{x:0.5,y:0.78,w:12.3,h:0.4,fontFace:F,fontSize:11.5,color:GREY});
  };
  // 1 plate
  let sl=p.addSlide();sl.background={color:'FFFFFF'};
  sl.addShape(p.ShapeType.rect,{x:0,y:0,w:13.333,h:0.16,fill:{color:TEAL},line:{color:TEAL}});
  sl.addText(cdCampOf().l+' \u2014 daily analysis',{x:0.6,y:0.5,w:12.1,h:0.7,fontFace:F,fontSize:30,bold:true,color:DARK});
  sl.addText(cdScopeLabel(),{x:0.6,y:1.18,w:12.1,h:0.4,fontFace:F,fontSize:14,color:GREY});
  sl.addText((isDec?'Day '+(CDLIVE.day||1)+' \u00b7 coverage read '+CDLIVE.read:'Complete round')+' \u00b7 made '+stamp(),{x:0.6,y:1.55,w:12.1,h:0.35,fontFace:F,fontSize:11,color:'94A3B8'});
  const plate=[
   ['Districts in view',String(R.length),'of '+cdDistBase().length],
   ['Coverage',cov==null?'\u2013':cov.toFixed(2)+'%',fmt(vo)+' of '+fmt(tg)],
   ['Still missed',fmt(sm),(S('hht')?'of ':'')+(S('hht')?fmt(S('hht'))+' household target':'children')],
   ['Not available',fmt(S('sna')),'children still absent'],
   ['Refusals',fmt(S('srf')),'still refusing'],
   ['Leftover',fmt(S('left')),'left at end of day'],
   ['UCs started',R.some(r=>r.us!=null)?fmt(S('us')):'\u2013',fmt(S('ucp'))+' UCs in register'],
   ['ICM clusters',fmt(S('cl')),fmt(S('mi'))+' children missed']
  ];
  plate.forEach((c,i)=>{
   const x=0.6+(i%4)*3.1,y=2.15+Math.floor(i/4)*1.75;
   sl.addShape(p.ShapeType.rect,{x:x,y:y,w:2.9,h:1.5,fill:{color:'F8FAFC'},line:{color:'E2E8F0'}});
   sl.addText(c[0],{x:x+0.15,y:y+0.12,w:2.6,h:0.3,fontFace:F,fontSize:10,color:GREY});
   sl.addText(c[1],{x:x+0.15,y:y+0.42,w:2.6,h:0.55,fontFace:F,fontSize:21,bold:true,color:DARK});
   sl.addText(c[2],{x:x+0.15,y:y+1.02,w:2.6,h:0.4,fontFace:F,fontSize:9.5,color:'64748B'});
  });
  sl.addText('Peshawar and Khyber run the 0\u201310 extended band; every other district is under-5, and their denominators are never mixed.',{x:0.6,y:6.95,w:12.1,h:0.35,fontFace:F,fontSize:9.5,color:'94A3B8'});
  // 2 insights
  sl=p.addSlide();sl.background={color:'FFFFFF'};head(sl,'What the numbers say today',cdScopeLabel());
  const ins=cdInsightItems(R).slice(0,5);
  let y=1.35;
  ins.forEach(i=>{
   sl.addText(i.h+'.',{x:0.6,y:y,w:3.2,h:0.75,fontFace:F,fontSize:13,bold:true,color:TEAL,valign:'top'});
   sl.addText(i.t,{x:3.9,y:y,w:8.85,h:0.95,fontFace:F,fontSize:12,color:DARK,valign:'top'});
   y+=1.02;
  });
  // 3 map
  const maps=await cdMapImgs();
  if(maps.length){
   sl=p.addSlide();sl.background={color:'FFFFFF'};
   head(sl,maps.length===1?'Where the selected indicator stands':maps.length+' indicators, one map each',cdScopeLabel()+' \u00b7 darker is worse');
   if(maps.length===1){
    const im=maps[0],ih=5.2,iw=ih*im.w/im.h;
    sl.addImage({data:im.url,x:(13.333-iw)/2,y:1.3,w:iw,h:ih});
    sl.addText(im.t,{x:0.6,y:6.6,w:12.1,h:0.35,fontFace:F,fontSize:11,bold:true,color:DARK});
   }else{
    const n=Math.min(maps.length,4),cols=n<=2?n:2,rows=n<=2?1:2,cw=6.1,chh=2.55;
    maps.slice(0,4).forEach((im,i)=>{
     const cx=0.5+(i%cols)*(cw+0.25),cy=1.3+Math.floor(i/cols)*(chh+0.35);
     let ih=chh-0.3,iw=ih*im.w/im.h;if(iw>cw-0.3){iw=cw-0.3;ih=iw*im.h/im.w;}
     sl.addImage({data:im.url,x:cx+(cw-iw)/2,y:cy,w:iw,h:ih});
     sl.addText(im.t,{x:cx,y:cy+chh-0.28,w:cw-0.2,h:0.3,fontFace:F,fontSize:9.5,bold:true,color:DARK,align:'center'});
    });
   }
  }
  // 4-5 charts
  for(const pair of [['cd1','Worst districts, in view'],['cd2','Why children are still missed']]){
   const im=await cdChartImg(pair[0]);if(!im)continue;
   sl=p.addSlide();sl.background={color:'FFFFFF'};head(sl,pair[1],cdScopeLabel());
   const ar=im.h/im.w;let W=12.2,H=W*ar;if(H>5.5){H=5.5;W=H/ar;}
   sl.addImage({data:im.url,x:(13.333-W)/2,y:1.35,w:W,h:H});
  }
  // 6 table
  sl=p.addSlide();sl.background={color:'FFFFFF'};
  head(sl,'The districts to look at first','Lowest coverage first \u00b7 district grain');
  const rows=R.filter(r=>r.cov!=null).sort((a,b)=>a.cov-b.cov).slice(0,12);
  const tb=rows.map(r=>[DNAME(r.d),r.cov.toFixed(1)+'%',fmt(r.sm||0),r.smp==null?'\u2013':r.smp.toFixed(1)+'%',r.us==null?'\u2013':fmt(r.us)]);
  sl.addTable([['District','Coverage','Still missed','SM % HH','UCs started']].concat(tb),{x:0.6,y:1.35,w:12.1,fontFace:F,fontSize:11,color:DARK,border:{type:'solid',color:'E2E8F0',pt:0.5},rowH:0.33,
   fill:{color:'FFFFFF'},align:'left'});
  // 7 sources
  sl=p.addSlide();sl.background={color:'FFFFFF'};head(sl,'Where these numbers come from','Read only from the tables on the Daily analysis tab');
  sl.addText(
   (isDec?'Coverage and still missed: EOC Reports Campaign Coverage, district view, read '+CDLIVE.read+'; filing continues through the day.':'Coverage and still missed: complete SNID Nov-2026 UC-wise admin table, rolled up to district.')+'\n\n'
   +'ICM household clusters: IDIMS form 11; supervisor checklist: MPQA; team monitoring: NEOC exports of 12-Dec-2026 19:09\u201319:11 PKT; UCs started: the district morning sheet.\n\n'
   +'Still missed = still not available + still refusals + leftover. Coverage = vaccinated \u00f7 overall target.\n\n'
   +'Peshawar and Khyber run the 0\u201310 extended band this round; every other district is under-5. Their denominators are never added into one total.\n\n'
   +'Made '+stamp()+' \u00b7 KP Polio and Synergy Dashboard',
   {x:0.6,y:1.35,w:12.1,h:4.9,fontFace:F,fontSize:12,color:DARK,valign:'top',lineSpacingMultiple:1.15});
  await p.writeFile({fileName:cdFileStem('deck')+'.pptx'});
  toast('Deck downloaded');
 }catch(e){
  console.error('cday deck',e);
  toast('The deck could not be built: '+((e&&e.message)||'unknown error'));
 }finally{if(b)b.disabled=false;}
}

/* ---------- one-page A4 brief ---------- */
const JSPDF_URL='https://cdn.jsdelivr.net/npm/jspdf@2.5.2/dist/jspdf.umd.min.js';
let _JPD=null,_JPP=null;
function jpLib(){
 if(_JPD)return Promise.resolve(_JPD);
 if(!_JPP)_JPP=new Promise((res,rej)=>{
  const sc=document.createElement('script');sc.src=JSPDF_URL;
  sc.onload=()=>{_JPD=(window.jspdf&&window.jspdf.jsPDF)||window.jsPDF||null;
   if(_JPD)res(_JPD);else{_JPP=null;rej(new Error('jsPDF absent'));}};
  sc.onerror=()=>{_JPP=null;rej(new Error('jsPDF blocked'));};
  document.head.appendChild(sc);});
 return _JPP;
}
function cdWrapLines(x,t,w,font){
 x.font=font;const out=[];
 String(t).split(/\n/).forEach(par=>{
  let cur='';
  par.split(/\s+/).filter(Boolean).forEach(v=>{const s2=cur?cur+' '+v:v;
   if(x.measureText(s2).width>w&&cur){out.push(cur);cur=v;}else cur=s2;});
  out.push(cur);
 });
 return out;
}
function cdBriefPage1(){
 const W=1240,H=1754,M=56,R=cdScoped(),isDec=CDY.camp==='DEC-26-1';
 const cv=document.createElement('canvas');cv.width=W;cv.height=H;
 const x=cv.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,W,H);
 x.fillStyle='#0e7490';x.fillRect(0,0,W,10);
 x.fillStyle='#0f172a';x.font='bold 34px "Segoe UI",Arial,sans-serif';
 x.fillText(cdCampOf().l+' \u2014 daily analysis brief',M,70);
 x.fillStyle='#475569';x.font='16px "Segoe UI",Arial,sans-serif';
 x.fillText(cdScopeLabel(),M,100);
 x.fillStyle='#94a3b8';x.font='12.5px "Segoe UI",Arial,sans-serif';
 x.fillText((isDec?'Day '+(CDLIVE.day||1)+' \u00b7 coverage read '+CDLIVE.read:'complete round')
  +' \u00b7 made '+stamp()+' \u00b7 KP Polio and Synergy Dashboard',M,122);
 const S=k=>R.reduce((a,r)=>a+(r[k]||0),0);
 const tg=S('tg'),vo=S('vo'),sm=S('sm'),cov=tg?vo/tg*100:null;
 const tiles=[
  ['Districts in view',String(R.length),'of '+cdDistBase().length],
  ['Coverage',cov==null?'\u2013':cov.toFixed(2)+'%',fmt(vo)+' of '+fmt(tg)],
  ['Still missed',fmt(sm),'children'],
  ['UCs started',R.some(r=>r.us!=null)?fmt(S('us')):'\u2013',fmt(S('ucp'))+' UCs in register'],
  ['Not available',fmt(S('sna')),(sm?(S('sna')/sm*100).toFixed(0):'0')+'% of still missed'],
  ['Refusals',fmt(S('srf')),(sm?(S('srf')/sm*100).toFixed(0):'0')+'% of still missed'],
  ['Leftover',fmt(S('left')),'at end of day'],
  ['Recorded zero dose',isDec?fmt(S('zd')):'\u2013',isDec?'on campaign days':'not filed'],
  ['ICM clusters',fmt(S('cl')),'household clusters'],
  ['ICM children missed',fmt(S('mi')),fmt(S('seen'))+' children seen'],
  ['Supervisor UCs passed',S('mua')?fmt(S('mup'))+'\u00a0/\u00a0'+fmt(S('mua')):'\u2013',S('mua')?((S('mup')/S('mua'))*100).toFixed(0)+'% of assessed':'none assessed'],
  ['Team visits',isDec?fmt(S('tv')):'\u2013','form 24 records']
 ];
 const tw=(W-2*M-3*12)/4;
 tiles.forEach((c,i)=>{
  const cx=M+(i%4)*(tw+12),cy=148+Math.floor(i/4)*116;
  x.fillStyle='#f8fafc';x.strokeStyle='#e2e8f0';x.lineWidth=1;
  x.beginPath();x.roundRect(cx,cy,tw,104,8);x.fill();x.stroke();
  x.fillStyle='#475569';x.font='10.5px "Segoe UI",Arial,sans-serif';x.fillText(c[0].toUpperCase(),cx+12,cy+22);
  x.fillStyle='#0f172a';x.font='bold 24px "Segoe UI",Arial,sans-serif';x.fillText(String(c[1]),cx+12,cy+52);
  x.fillStyle='#64748b';x.font='10.5px "Segoe UI",Arial,sans-serif';x.fillText(String(c[2]),cx+12,cy+72);
 });
 let y=148+3*116+18;
 x.fillStyle='#0e7490';x.font='bold 15px "Segoe UI",Arial,sans-serif';
 x.fillText('What to act on today',M,y);y+=10;
 x.strokeStyle='#e2e8f0';x.beginPath();x.moveTo(M,y);x.lineTo(W-M,y);x.stroke();y+=24;
 cdInsightItems(R).slice(0,5).forEach(i=>{
  x.fillStyle='#0f172a';x.font='bold 13.5px "Segoe UI",Arial,sans-serif';
  x.fillText(i.h+'.',M,y);
  x.fillStyle='#334155';x.font='13px "Segoe UI",Arial,sans-serif';
  const lines=cdWrapLines(x,i.t,W-2*M-150,'13px "Segoe UI",Arial,sans-serif');
  lines.forEach((l,li)=>{x.fillText(l,M+150,y+li*17);});
  y+=Math.max(1,lines.length)*17+12;
 });
 y+=8;
 x.fillStyle='#0e7490';x.font='bold 15px "Segoe UI",Arial,sans-serif';
 x.fillText('Lowest-coverage districts',M,y);y+=10;
 x.strokeStyle='#e2e8f0';x.beginPath();x.moveTo(M,y);x.lineTo(W-M,y);x.stroke();y+=22;
 const cols=[M,M+300,M+430,M+600,M+760,M+960];
 const th=['District','Division','Coverage','Still missed','SM % HH','UCs started'];
 x.fillStyle='#475569';x.font='bold 11px "Segoe UI",Arial,sans-serif';
 th.forEach((t,i)=>x.fillText(t,cols[i],y));y+=8;
 x.strokeStyle='#cbd5e1';x.beginPath();x.moveTo(M,y);x.lineTo(W-M,y);x.stroke();y+=18;
 R.filter(r=>r.cov!=null).sort((a,b)=>a.cov-b.cov).slice(0,10).forEach(r=>{
  x.fillStyle='#0f172a';x.font='12.5px "Segoe UI",Arial,sans-serif';
  x.fillText(DNAME(r.d),cols[0],y);
  x.fillStyle='#475569';x.font='12px "Segoe UI",Arial,sans-serif';
  x.fillText(r.dv,cols[1],y);
  x.fillStyle='#0f172a';x.font='bold 12.5px "Segoe UI",Arial,sans-serif';
  x.fillText(r.cov.toFixed(1)+'%',cols[2],y);
  x.font='12.5px "Segoe UI",Arial,sans-serif';
  x.fillText(fmt(r.sm||0),cols[3],y);
  x.fillText(r.smp==null?'\u2013':r.smp.toFixed(1)+'%',cols[4],y);
  x.fillText(r.us==null?'\u2013':fmt(r.us),cols[5],y);
  y+=21;
 });
 x.fillStyle='#64748b';x.font='10.5px "Segoe UI",Arial,sans-serif';
 const foot=[
  'Read only from the tables on the Daily analysis tab. '+(isDec?'Coverage and still missed: EOC Reports Campaign Coverage, district view, read '+CDLIVE.read+'; filing continues through the day.':'Coverage and still missed: complete Nov-2026 UC-wise admin table.'),
  'ICM clusters: IDIMS form 11 \u00b7 supervisor checklist: MPQA \u00b7 team visits: NEOC exports 12-Dec-2026 19:09\u201319:11 PKT \u00b7 UCs started: district morning sheet.',
  'Still missed = not available + refusals + leftover. Peshawar and Khyber carry their own 0\u201310 denominators and are never added into an under-5 total.'
 ];
 let fy=H-24-foot.length*15;
 foot.forEach(t=>{cdWrapLines(x,t,W-2*M,'10.5px "Segoe UI",Arial,sans-serif').forEach(l=>{x.fillText(l,M,fy);fy+=15;});});
 return cv;
}
async function cdBriefPage2(){
 const maps=(await cdMapImgs()).slice(0,4);
 const W=1240,H=1754,M=56;
 const cv=document.createElement('canvas');cv.width=W;cv.height=H;
 const x=cv.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,W,H);
 x.fillStyle='#0e7490';x.fillRect(0,0,W,10);
 x.fillStyle='#0f172a';x.font='bold 30px "Segoe UI",Arial,sans-serif';
 x.fillText('District map',M,66);
 x.fillStyle='#475569';x.font='14px "Segoe UI",Arial,sans-serif';
 x.fillText(cdScopeLabel()+' \u00b7 darker is worse \u00b7 '+CDKPG(),M,94);
 if(!maps.length){
  x.fillStyle='#64748b';x.font='14px "Segoe UI",Arial,sans-serif';
  x.fillText('No map indicator is selected on the tab.',M,140);
  return cv;
 }
 const cols=maps.length===1?1:2,rows=Math.ceil(maps.length/cols);
 const cw=(W-2*M-(cols-1)*24)/cols;
 let cy=124;
 const imgs=[];
 for(const im of maps){
  const g=await new Promise((res,rej)=>{const i2=new Image();i2.onload=()=>res(i2);i2.onerror=()=>rej(new Error('img'));i2.src=im.url;});
  imgs.push({g:g,im:im});
 }
 for(let r2=0;r2<rows;r2++){
  const row=imgs.slice(r2*cols,r2*cols+cols);
  let mh=0;
  row.forEach((o,i)=>{
   const maxH=cols===1?1180:560;
   let h=maxH,w=h*o.im.w/o.im.h;
   if(w>cw){w=cw;h=w*o.im.h/o.im.w;}
   o.dw=w;o.dh=h;mh=Math.max(mh,h);
  });
  row.forEach((o,i)=>{
   const cx=M+i*(cw+24)+(cw-o.dw)/2;
   x.drawImage(o.g,cx,cy+22,o.dw,o.dh);
   x.fillStyle='#0f172a';x.font='bold 13px "Segoe UI",Arial,sans-serif';x.fillText(o.im.t,M+i*(cw+24),cy+12);
  });
  cy+=mh+58;
 }
 x.fillStyle='#64748b';x.font='10.5px "Segoe UI",Arial,sans-serif';
 const cap=['Colour is this scope\u2019s own range for each indicator; pale slate = outside the selected division or district, grey = no figure for that column.',
  'Boundaries: '+KPGEO.src+' + '+KPGEO.ucsrc+' (UC layer '+KPGEO.uc_asof+'). Peshawar and Khyber carry their own 0\u201310 denominators.'];
 let fy=H-28-cap.length*15;
 cap.forEach(t=>{cdWrapLines(x,t,W-2*M,'10.5px "Segoe UI",Arial,sans-serif').forEach(l=>{x.fillText(l,M,fy);fy+=15;});});
 return cv;
}
function CDKPG(){return 'KP district map';}
function cdDlURL(url,name){
 const a=document.createElement('a');a.href=url;a.download=name;a.rel='noopener';
 document.body.appendChild(a);a.click();a.remove();
}
async function cdBrief(){
 const b=el('cdBriefB');if(b)b.disabled=true;
 toast('Building the brief\u2026');
 try{
  const c1=cdBriefPage1(),c2=await cdBriefPage2();
  try{
   const J=await jpLib(),pdf=new J({unit:'mm',format:'a4',orientation:'portrait'});
   pdf.addImage(c1.toDataURL('image/jpeg',0.92),'JPEG',0,0,210,297);
   pdf.addPage();
   pdf.addImage(c2.toDataURL('image/jpeg',0.92),'JPEG',0,0,210,297);
   pdf.save(cdFileStem('brief')+'.pdf');
   toast('Brief downloaded \u2014 two A4 pages');
  }catch(e){
   console.warn('jsPDF',e);
   cdDlURL(c1.toDataURL('image/png'),cdFileStem('brief')+'.png');
   toast('The PDF library did not load, so page 1 went out as PNG');
  }
 }catch(e){
  console.error('cday brief',e);
  toast('The brief could not be built: '+((e&&e.message)||'unknown error'));
 }finally{if(b)b.disabled=false;}
}

'''
s = s.replace(old_exp, new_exp)

# ------------------------------------------------------------------ renderCDay hook
one('  cdRenderKpis(R);cdRenderD(R);cdRenderU(R);cdCharts(R);',
    '  cdRenderKpis(R);cdRenderD(R);cdRenderU(R);cdCharts(R);cdInsights(R);cdMap(R);')

# ------------------------------------------------------------------ bindings
one(" on('cdCsvD','onclick',()=>cdExport('d'));" + CRLF +
    " on('cdCsvU','onclick',()=>cdExport('u'));",
    " on('cdCsvD','onclick',()=>cdExport('d'));" + CRLF +
    " on('cdCsvU','onclick',()=>cdExport('u'));" + CRLF +
    " on('cdXl','onclick',()=>cdWorkbook());" + CRLF +
    " on('cdPpt','onclick',()=>cdDeck());" + CRLF +
    " on('cdBriefB','onclick',()=>cdBrief());" + CRLF +
    " on('cdMapB','onclick',()=>cdMapPick());" + CRLF +
    " on('cdMapPng','onclick',()=>cdMapDownload('png'));" + CRLF +
    " on('cdMapJpg','onclick',()=>cdMapDownload('jpg'));")

# indicator label on first paint
one(" cdFillCamp();cdFillDiv();cdFillRank();cdPaintBtns();" + CRLF + '}',
    " cdFillCamp();cdFillDiv();cdFillRank();cdPaintBtns();" + CRLF +
    " {const sp=el('cdMapB')&&el('cdMapB').querySelector('span');if(sp)sp.textContent=CDMS.size+(CDMS.size===1?' indicator':' indicators');}" + CRLF + '}')

# the inserted blocks are written with LF; normalise the whole file back to CRLF
s = s.replace(CRLF, '\n').replace('\n', CRLF)

with io.open(P, 'w', encoding='utf-8', newline='') as f:
    f.write(s)
print('patched', len(s))
