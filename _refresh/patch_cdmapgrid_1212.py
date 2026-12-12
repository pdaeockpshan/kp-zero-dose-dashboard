# Rebuild the Daily analysis district map as the front-page compare grid:
# one compact card per selected indicator, auto-fill 270px tracks, capped height,
# title + sub-line header, band legend with counts, hover tip.
import io, os, sys, time, shutil, hashlib

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P = os.path.join(ROOT, 'index.html')

CSS_OLD = """#cdMapGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px}
.cdmcell{border:1px solid var(--color-border-light);border-radius:10px;padding:8px 10px 6px;background:#fff;min-width:0}
.cdmcell h4{margin:0 0 5px;font-size:12.5px;display:flex;justify-content:space-between;gap:8px;align-items:baseline}
.cdmcell h4 span{font-size:11px;color:var(--color-text-muted);font-weight:500;white-space:nowrap}
.cdmbar{height:7px;border-radius:4px;margin:0 0 3px;border:1px solid var(--color-border-light)}
.cdmleg{display:flex;justify-content:space-between;gap:8px;font-size:10.5px;color:var(--color-text-muted);margin-bottom:4px}
.cdmleg em{font-style:normal;font-size:10px;letter-spacing:.02em;opacity:.85}
.cdmcell svg{width:100%;display:block;aspect-ratio:706.2/1000}
@media (max-width:900px){#cdMapGrid{grid-template-columns:1fr}}"""

CSS_NEW = """#cdMapGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px}
.cdmcell{border:1px solid var(--color-border-light);border-radius:12px;padding:12px 12px 8px;background:#fff;min-width:0;position:relative}
.cdmcell h4{margin:0;font:700 12.5px var(--font-sans);color:#0f172a;line-height:1.3}
.cdmcell h4 small{display:block;font-weight:500;font-size:11px;color:var(--color-text-secondary);margin-top:2px}
.cdmbar{height:7px;border-radius:4px;margin:7px 0 4px;border:1px solid var(--color-border-light)}
.cdmleg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:11px;color:var(--color-text-secondary);margin:0 0 2px}
.cdmleg div{display:flex;align-items:center;gap:6px}
.cdmleg i{flex:none;width:11px;height:11px;border-radius:3px;border:1px solid rgba(15,23,42,.12)}
.cdmleg b{font-size:11.5px;color:#0f172a;font-variant-numeric:tabular-nums}
.cdmcell svg{width:100%;display:block;aspect-ratio:706.2/1000;margin-top:4px}
.cdmcell svg path{stroke:#fff;stroke-width:1.1;stroke-linejoin:round;transition:fill .3s ease}
.cdmcell svg path:hover{stroke:#0f172a;stroke-width:1.7}
#cdMapGrid.multi .cdmcell svg{max-height:430px}
.cdmtip{position:absolute;pointer-events:none;background:#0f172a;color:#fff;font-size:11px;line-height:1.35;padding:6px 8px;border-radius:6px;opacity:0;transition:opacity .12s;z-index:6;max-width:230px;box-shadow:0 6px 18px rgba(0,0,0,.22)}
@media (max-width:900px){#cdMapGrid{grid-template-columns:1fr}}"""

JS_NEW = r'''function cdMapCell(k,R,big){
 const M=CDMIND[k],IN={},SEL={},UN={};
 R.forEach(r=>{IN[CDN(r.d)]=r;});
 cdDistBase().filter(cdInD).forEach(o=>{SEL[CDN(o.d)]=1;});
 cdDistBase().forEach(o=>{UN[CDN(o.d)]=1;});
 const vals=R.map(M.v).filter(v=>v!=null&&isFinite(v));
 if(!vals.length)return '<div class="cdmcell" data-k="'+k+'"><h4>'+esc(M.l)+'<small>No figure in this scope</small></h4><div class="empty" style="margin-top:8px">No district in the selected scope has filed this indicator yet.</div><div class="cdmtip"></div></div>';
 const lo=Math.min.apply(null,vals),hi=Math.max.apply(null,vals),span=(hi-lo)||1;
 const col=r=>{const v=M.v(r);if(v==null||!isFinite(v))return '#e2e8f0';return cdRamp(M.hi?1-(v-lo)/span:(v-lo)/span);};
 const LAB=cdLab();
 let svg='<svg viewBox="0 0 '+KPGEO.vb[0]+' '+KPGEO.vb[1]+'" role="img" aria-label="Khyber Pakhtunkhwa district map, '+esc(M.l)+'">';
 svg+=KPGEO.d.map(p=>{const n=CDN(p.c);
  const f=!UN[n]?'#ffffff':!SEL[n]?'#f1f5f9':(IN[n]?col(IN[n]):'#e2e8f0');
  const st=!UN[n]?'nocamp':!SEL[n]?'out':(IN[n]?'in':'nofig');
  const v=IN[n]?M.v(IN[n]):null;
  return '<path data-d="'+esc(p.c)+'" data-st="'+st+'" data-dv="'+esc(IN[n]?(IN[n].dv||''):'')+'" data-v="'+(v==null?'':esc(M.f(v)))+'" d="'+p.p+'" fill="'+f+'" stroke="#fff" stroke-width="1.1"><title>'+esc(DNAME(p.c))+'</title></path>';}).join('');
 {
  const FU=KPGEO.vb[0]/540;
  svg+=LAB.filter(l=>l.ld).map(l=>'<g pointer-events="none"><line x1="'+l.cx.toFixed(1)+'" y1="'+l.cy.toFixed(1)+'" x2="'+l.x.toFixed(1)+'" y2="'+l.y.toFixed(1)+'" stroke="#334155" stroke-width="'+(0.8*FU).toFixed(2)+'" stroke-opacity=".6"/><circle cx="'+l.cx.toFixed(1)+'" cy="'+l.cy.toFixed(1)+'" r="'+(1.5*FU).toFixed(1)+'" fill="#334155"/></g>').join('');
  svg+=LAB.map(l=>'<text x="'+l.x.toFixed(1)+'" y="'+(l.y+l.fs*0.34).toFixed(1)+'" text-anchor="middle" font-size="'+l.fs.toFixed(1)+'" font-weight="600" fill="#0f172a" stroke="#fff" stroke-width="'+(l.fs*0.3).toFixed(1)+'" stroke-linejoin="round" paint-order="stroke" pointer-events="none">'+esc(l.n)+'</text>').join('');
 }
 svg+='</svg>';
 const cuts=[lo+span/4,lo+span/2,lo+3*span/4],cnt=[0,0,0,0];
 Object.keys(IN).forEach(n=>{const v=M.v(IN[n]);if(v==null||!isFinite(v))return;cnt[v<cuts[0]?0:v<cuts[1]?1:v<cuts[2]?2:3]++;});
 const miss=Object.keys(IN).filter(n=>{const v=M.v(IN[n]);return v==null||!isFinite(v);}).length;
 const sw=i=>cdRamp(M.hi?1-(i+0.5)/4:(i+0.5)/4);
 const lb=i=>i===0?'up to '+M.f(cuts[0]):i===3?M.f(cuts[2])+' and above':M.f(cuts[i-1])+'\u2013'+M.f(cuts[i]);
 const gr=M.hi?'#991b1b,#f87171,#fecaca,#f1f5f9':'#f1f5f9,#fecaca,#f87171,#991b1b';
 const nIn=Object.keys(IN).length,nAll=Object.keys(UN).length;
 return '<div class="cdmcell" data-k="'+k+'"><h4>'+esc(M.l)
  +'<small>'+esc(M.f(lo))+' \u2013 '+esc(M.f(hi))+' \u00b7 '+nIn+' of '+nAll+' districts with data \u00b7 darker is worse</small></h4>'
  +'<div class="cdmbar" style="background:linear-gradient(90deg,'+gr+')"></div>'
  +'<div class="cdmleg">'+[0,1,2,3].map(i=>'<div><i style="background:'+sw(i)+'"></i>'+esc(lb(i))+'<b>'+cnt[i]+'</b></div>').join('')
  +(miss?'<div><i style="background:#e2e8f0"></i>No figure<b>'+miss+'</b></div>':'')+'</div>'
  +svg+'<div class="cdmtip"></div></div>';
}
function cdMapWire(){
 const box=el('cdMapGrid');if(!box)return;
 [].slice.call(box.querySelectorAll('.cdmcell')).forEach(cell=>{
  const tip=cell.querySelector('.cdmtip');if(!tip)return;
  const M=CDMIND[cell.getAttribute('data-k')];
  cell.querySelectorAll('path[data-d]').forEach(pa=>{
   pa.onmousemove=ev=>{
    const r=cell.getBoundingClientRect(),st=pa.getAttribute('data-st'),v=pa.getAttribute('data-v');
    tip.textContent='';
    const b=document.createElement('b');b.textContent=DNAME(pa.getAttribute('data-d'));tip.appendChild(b);
    const dv=pa.getAttribute('data-dv');
    if(dv){tip.appendChild(document.createElement('br'));tip.appendChild(document.createTextNode(dv+' division'));}
    tip.appendChild(document.createElement('br'));
    tip.appendChild(document.createTextNode(st==='nocamp'?'Not in this campaign':st==='out'?'Outside the selected division / district':st==='nofig'?'No figure for this indicator':((M?M.l:'Value')+': '+v)));
    let lx=ev.clientX-r.left+12,ly=ev.clientY-r.top+14;
    if(lx>r.width-180)lx=Math.max(4,r.width-186);
    tip.style.left=lx+'px';tip.style.top=ly+'px';tip.style.opacity=1;
   };
   pa.onmouseleave=()=>{tip.style.opacity=0;};
  });
 });
}
function cdMap(R){
 const box=el('cdMapGrid');if(!box)return;
 const keys=cdMindKeys(),sel=keys.filter(k=>CDMS.has(k));
 if(!sel.length){box.className='';box.innerHTML='<div class="empty">Pick at least one indicator.</div>';if(el('cdMapCnt'))el('cdMapCnt').textContent='';return;}
 const multi=sel.length>1;
 box.className=multi?'multi':'one';
 box.style.gridTemplateColumns=multi?'':'1fr';
 box.innerHTML=sel.map(k=>cdMapCell(k,R,sel.length===1)).join('');
 cdMapWire();
 if(el('cdMapCnt'))el('cdMapCnt').textContent=sel.length+(sel.length===1?' indicator \u00b7 1 map':' indicators \u00b7 '+sel.length+' maps');
 if(el('cdMapCap'))el('cdMapCap').innerHTML='Pick any combination of indicators \u2014 each selected indicator gets its own map, laid out like the front-page compare grid: one card per indicator, its own colour range and district names, and a count of districts in each band. Darker is worse; the pale slate is a district outside the selected division or district, and grey is a district with no figure for that column. '
  +'Coverage, same-day household coverage (houses visited \u00f7 houses planned today) and the missed split are the EOC coverage read; ICM clusters, children missed and recall are IDIMS form 11; team, fixed-site and transit visits and the supervisor shares are the NEOC intra-campaign exports of 12-Dec-2026 19:09\u201319:11; the MPQA column is the campaign checklist. '
  +'Values and decimals are as the table reports them; Peshawar and Khyber carry their own 0\u201310 denominators, so read their cells apart rather than adding them into an under-5 total. '
  +'Boundaries: '+esc(KPGEO.src)+' + '+esc(KPGEO.ucsrc)+'.';
}
'''

with io.open(P, 'r', encoding='utf-8', newline='') as f:
    s = f.read()
assert s.count('\r\n') == s.count('\n'), 'not uniform CRLF'
s = s.replace('\r\n', '\n')

assert s.count(CSS_OLD) == 1, 'css block count %d' % s.count(CSS_OLD)
i1 = s.index(CSS_OLD); i2 = i1 + len(CSS_OLD)

a1 = 'function cdMapCell(k,R,big){'; a2 = 'function cdMapPick(){'
assert s.count(a1) == 1 and s.count(a2) == 1
j1 = s.index(a1); j2 = s.index(a2)
assert i2 <= j1, 'regions overlap'

before = s
s = s[:i1] + CSS_NEW + s[i2:j1] + JS_NEW + s[j2:]

assert s.count('function cdMapCell(k,R,big){') == 1
assert s.count('function cdMapWire(){') == 1
assert s.count('function cdMapPick(){') == 1
assert s.count('repeat(auto-fill,minmax(270px,1fr))') == 2, 'hmgrid + cdMapGrid'
assert 'minmax(430px,1fr)' not in s
assert '#cdMapGrid.multi .cdmcell svg{max-height:430px}' in s
assert '.cdmtip{' in s
assert 'aspect-ratio:706.2/1000' in s
assert 'cdMapWire();' in s
assert 'function cdMapDownload(kind,key){' in s

bak = os.path.join(ROOT, '_refresh', '_bak_index_before_cdmapgrid_' + time.strftime('%H%M%S') + '.html')
shutil.copy2(P, bak)
out = s.replace('\n', '\r\n')
assert out.count('\r\n') == out.count('\n')
with io.open(P, 'w', encoding='utf-8', newline='') as f:
    f.write(out)
print('ok bytes', len(out), 'md5', hashlib.md5(out.encode('utf-8')).hexdigest(), 'bak', os.path.basename(bak))
