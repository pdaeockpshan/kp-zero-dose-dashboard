import io, os, shutil, sys

P = 'index.html'
NEW = r'''/* ---------- per-chart and per-table downloads (owner request 12-Dec-2026) ---------- */
const CDTBL={tCDayD:['Low-performing districts','districts'],tCDayU:['Low-performing UCs','UCs'],
 tCDayT1:['Approved teams by district line','transit_teams'],tCDayT2:['Day-wise coverage at the approved spots','transit_spots']};
function cdDlScope(what){
 return [['Dashboard','KP Polio and Synergy Dashboard \u00b7 PEI Synergy'],['Page','Campaigns \u2014 Daily analysis'],
  ['Table / chart',what],['Campaign',cdCampOf().l],['Scope',cdScopeLabel()],
  ['Rank districts by',(CDRKD[CDY.rkD]||{}).l||'\u2013'],['Rank UCs by',(CDRKU[CDY.rkU]||{}).l||'\u2013'],
  ['Coverage read',CDLIVE.read+' \u00b7 day '+(CDLIVE.day||1)],
  ['Totals','A pinned total row, where the table carries one, is exported as its last data row'],
  ['Exported',cdStamp()+' PKT']];
}
function cdDlBar(anchor,label,btns,onPick){
 if(!anchor||!anchor.parentNode)return;
 const pv=anchor.previousElementSibling;
 if(pv&&pv.classList&&pv.classList.contains('cddl'))return;
 const b=document.createElement('div');b.className='syndl cddl';
 b.innerHTML='<span>'+label+'</span>'+btns.map(x=>'<button type="button" data-k="'+x[0]+'">'+x[1]+'</button>').join('');
 b.onclick=e=>{const x=e.target.closest('button');if(x&&!x.disabled)onPick(x.dataset.k);};
 anchor.insertAdjacentElement('beforebegin',b);
}
function cdTableExport(tb,title,stem,k){
 if(!tb||!tb.tBodies[0]||!tb.tBodies[0].rows.length){toast('Nothing in this scope to download');return;}
 const t=readTable(tb),H=t.H,R=t.R,meta=cdDlScope(title);
 if(k==='csv'){
  const q_=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"';
  const L=meta.map(m=>q_(m[0])+','+q_(m[1]));L.push('');L.push(H.map(q_).join(','));R.forEach(r=>L.push(r.map(q_).join(',')));
  dlBlob(new Blob(['\ufeff'+L.join('\r\n')],{type:'text/csv;charset=utf-8'}),cdFileStem(stem)+'.csv');
  toast('CSV downloaded ('+fmt(R.length)+' rows)');return;
 }
 const {H2,R2}=numify(H,R);
 xlWrite(cdFileStem(stem)+'.xlsx',[{sheet:'Data',H:H2,rows:R2},{sheet:'Scope',H:['Item','Value'],rows:meta}],false)
  .then(()=>toast('Excel downloaded ('+fmt(R.length)+' rows)'))
  .catch(()=>{toast('Excel library did not load, so the table went out as CSV');cdTableExport(tb,title,stem,'csv');});
}
async function cdChartImg(ch,type){
 const svg=ch.container&&ch.container.querySelector('svg');if(!svg)throw new Error('no svg');
 const w=ch.chartWidth,h=ch.chartHeight,cl=svg.cloneNode(true);
 cl.setAttribute('xmlns','http://www.w3.org/2000/svg');cl.setAttribute('width',w);cl.setAttribute('height',h);
 cl.querySelectorAll('.highcharts-tooltip,.highcharts-exporting-group,foreignObject').forEach(n=>n.remove());
 const xml=new XMLSerializer().serializeToString(cl),img=new Image();
 await new Promise((res,rej)=>{img.onload=res;img.onerror=()=>rej(new Error('svg image'));img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(xml);});
 const S=2,cv=document.createElement('canvas'),x=cv.getContext('2d');x.font='11px "Segoe UI",Arial,sans-serif';
 const L=wrapTxt(x,cdScopeLabel()+' \u00b7 read '+CDLIVE.read,w-24).slice(0,3);
 const src='KP Polio and Synergy Dashboard \u00b7 Daily analysis \u00b7 exported '+cdStamp()+' PKT',foot=16+(L.length+1)*14;
 cv.width=w*S;cv.height=(h+foot)*S;x.scale(S,S);x.fillStyle='#fff';x.fillRect(0,0,w,h+foot);x.drawImage(img,0,0,w,h);
 x.fillStyle='#475569';L.forEach((l,i)=>x.fillText(l,12,h+16+i*14));
 x.fillStyle='#94a3b8';x.fillText(src,12,h+16+L.length*14);
 return {url:cv.toDataURL(type==='jpg'?'image/jpeg':'image/png',0.92),w,h:h+foot};
}
function cdChartCsv(ch){
 const cats=(ch.xAxis&&ch.xAxis[0]&&ch.xAxis[0].categories)||[];
 const ss=(ch.series||[]).filter(s=>s&&s.name);
 const H=['Item'].concat(ss.map(s=>s.name));
 const R=cats.map((c,i)=>[c].concat(ss.map(s=>{const y=s.yData?s.yData[i]:(s.points&&s.points[i]?s.points[i].y:null);
  return y==null||!isFinite(y)?'':Math.round(y*100)/100;})));
 return {H,R};
}
async function cdChartExport(id,stem,k){
 const ch=CH[id];if(!ch){toast('Chart not ready');return;}
 const title=chTitle(ch)||'Chart';
 try{
  if(k==='csv'){
   const t=cdChartCsv(ch);if(!t.R.length){toast('Nothing in this scope to download');return;}
   const q_=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"',meta=cdDlScope(title);
   const L=meta.map(m=>q_(m[0])+','+q_(m[1]));L.push('');L.push(t.H.map(q_).join(','));t.R.forEach(r=>L.push(r.map(q_).join(',')));
   dlBlob(new Blob(['\ufeff'+L.join('\r\n')],{type:'text/csv;charset=utf-8'}),cdFileStem(stem)+'.csv');
   toast('CSV downloaded ('+fmt(t.R.length)+' rows)');return;
  }
  toast(k==='pptx'?'Preparing slide\u2026':'Preparing image\u2026');
  const im=await cdChartImg(ch,k==='jpg'?'jpg':'png');
  if(k==='png'||k==='jpg'){
   const a=document.createElement('a');a.href=im.url;a.download=cdFileStem(stem)+'.'+(k==='jpg'?'jpg':'png');
   document.body.appendChild(a);a.click();a.remove();toast((k==='jpg'?'JPEG':'PNG')+' downloaded');return;
  }
  await loadPptx();
  const p=new PptxGenJS();p.layout='LAYOUT_WIDE';const s=p.addSlide();s.background={color:'FFFFFF'};
  s.addShape(p.ShapeType.rect,{x:0,y:0,w:13.333,h:0.12,fill:{color:'0E7490'},line:{color:'0E7490'}});
  s.addText(title,{x:0.5,y:0.28,w:12.3,h:0.6,fontFace:'Segoe UI',fontSize:24,bold:true,color:'0E7490'});
  s.addText(cdScopeLabel(),{x:0.5,y:0.86,w:12.3,h:0.32,fontFace:'Segoe UI',fontSize:12,color:'475569'});
  const ar=im.h/im.w;let W=12.3,Hh=W*ar;if(Hh>5.55){Hh=5.55;W=Hh/ar;}
  s.addImage({data:im.url,x:(13.333-W)/2,y:1.32,w:W,h:Hh});
  s.addText('KP Polio and Synergy Dashboard \u00b7 Daily analysis \u00b7 read '+CDLIVE.read,{x:0.5,y:7.08,w:12,h:0.3,fontFace:'Segoe UI',fontSize:10,color:'6B7280'});
  await p.write({fileName:cdFileStem(stem)+'.pptx'});toast('PPTX downloaded');
 }catch(e){console.warn(e);toast('Could not export this chart ('+(e&&e.message||'error')+')');}
}
function cdDlBars(){
 const P=el('p-cday');if(!P)return;
 Object.keys(CDTBL).forEach(id=>{
  const tb=el(id);if(!tb||!tb.tBodies[0]||!tb.tBodies[0].rows.length)return;
  const t=CDTBL[id];
  cdDlBar(tb.closest('.scroll')||tb,'Download table:',[['csv','CSV'],['xlsx','Excel']],k=>cdTableExport(tb,t[0],t[1],k));
 });
 [['cd1','chart_district_rank'],['cd2','chart_missed_split']].forEach(p=>{
  const n=el(p[0]);if(n&&CH[p[0]])cdDlBar(n,'Download chart:',[['png','PNG'],['jpg','JPEG'],['pptx','PPTX'],['csv','CSV']],k=>cdChartExport(p[0],p[1],k));
 });
 [].slice.call(P.querySelectorAll('#cdMapGrid .cdmcell')).forEach(c=>{
  const k=c.getAttribute('data-k'),sv=c.querySelector('svg');if(!k||!sv)return;
  cdDlBar(sv,'Download map:',[['png','PNG'],['jpg','JPG']],kd=>cdMapDownload(kd,k));
 });
}
'''

REPL = [
    ('function cdRenderKpis(R){', NEW + 'function cdRenderKpis(R){'),
    ('cdRenderKpis(R);cdRenderD(R);cdRenderU(R);cdCharts(R);cdInsights(R);cdMap(R);cdRenderTran();',
     'cdRenderKpis(R);cdRenderD(R);cdRenderU(R);cdCharts(R);cdInsights(R);cdMap(R);cdRenderTran();cdDlBars();'),
    ('function cdMapDownload(kind){', 'function cdMapDownload(kind,key){'),
    ("const svg=cells[0].querySelector('svg');if(!svg){toast('The map is not on screen to download');return;}",
     "const cell=key?cells.filter(c=>c.getAttribute('data-k')===key)[0]:cells[0];"
     "if(!cell){toast('That map is not on screen');return;}\n"
     " const svg=cell.querySelector('svg');if(!svg){toast('The map is not on screen to download');return;}"),
    ('+CDMIND[cells[0].getAttribute(\'data-k\')].l', '+CDMIND[cell.getAttribute(\'data-k\')].l'),
    ("cdFileStem('map_'+cells[0].getAttribute('data-k'))", "cdFileStem('map_'+cell.getAttribute('data-k'))"),
]

s = io.open(P, encoding='utf-8', newline='').read()
assert '\r\n' in s and s.count('\n') == s.count('\r\n'), 'not uniformly CRLF'
s = s.replace('\r\n', '\n')
assert '\r' not in s, 'lone CR'
if 'function cdDlBars(){' in s:
    sys.exit('ABORT: downloads block already present, this patch has run')

for a, b in REPL:
    n = s.count(a)
    if n != 1:
        sys.exit('ABORT: anchor found %d times: %s' % (n, a[:90]))
    s = s.replace(a, b)

for tag in ['function cdDlBars(){', 'cdDlBars();', 'function cdTableExport(', 'async function cdChartExport(']:
    if s.count(tag) != 1:
        sys.exit('ABORT: post-check %s count %d' % (tag, s.count(tag)))

out = s.replace('\n', '\r\n')
assert out.count('\r') == out.count('\r\n')

shutil.copyfile(P, '_refresh/_bak_index_before_cdaydl.html')
io.open(P, 'w', encoding='utf-8', newline='').write(out)
print('PATCHED, size', len(out))
