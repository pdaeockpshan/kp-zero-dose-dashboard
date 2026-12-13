"""Add the transit spot-coverage map (#435) and fix the morning map legend (#436).

435: a KP district map under the transit KPIs, coloured by the share of a district's
     approved transit spots that filed a figure on the selected register day, with a
     side legend, a Day 1-10 dropdown and a PNG export.
436: the morning deployment map legend passed status keys ('good', 'watch', ...) to CSS
     and canvas as if they were colours, so every band swatch rendered transparent on
     screen and black/uncoloured in the export. Map the keys through MDP_COL and print
     the district count per band.
"""
import datetime
import os
import shutil
import sys

P = 'index.html'
BAK = '_refresh/_bak_index_before_transitmap_%s.html' % datetime.datetime.now().strftime('%H%M%S')

CSS_ANCHOR = '#cdMapGrid.multi .cdmcell svg{max-height:430px}'
CSS_ADD = """

.cdtranmap{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:14px;align-items:start}
#cdTranMap svg{width:100%;height:auto;display:block;max-height:560px}
.cdtranleg{font:12.5px/1.5 var(--font-sans);color:var(--color-text)}
.cdtranleg .lg{border:1px solid var(--color-border);border-radius:12px;padding:10px 12px;background:var(--color-surface);margin-bottom:10px}
.cdtranleg h5{margin:0 0 6px;font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:#6b7280}
.cdtranleg .r{display:flex;align-items:center;gap:8px;margin:3px 0}
.cdtranleg .r i{width:18px;height:13px;border-radius:3px;border:1px solid rgba(15,23,42,.12);flex:0 0 auto}
.cdtranleg .r b{margin-left:auto;font-variant-numeric:tabular-nums}
@media(max-width:820px){.cdtranmap{grid-template-columns:1fr}.cdtranleg{order:-1}}"""

HTML_ANCHOR = ' <div class="kpis" id="cdTranKpis"></div>'
HTML_ADD = (
    '\n <div class="tblhdr" style="margin-top:10px"><h4 style="margin:0">Transit spot coverage by district</h4>'
    '<span class="cnt" id="cdTranMapCnt"></span><span style="flex:1"></span>'
    '<span class="cnt">Day</span><select class="hrc" id="cdTranDay" aria-label="Transit coverage day"></select>'
    '<button type="button" class="btn" id="cdTranMapPng" title="PNG of the transit coverage map">Map PNG</button></div>\n'
    ' <div class="cdtranmap"><div id="cdTranMap"></div><div class="cdtranleg" id="cdTranLeg"></div></div>\n'
    ' <div class="cap" id="cdTranMapCap"></div>'
)

JS_ANCHOR = '/* ---------- per-chart and per-table downloads (owner request 12-Dec-2026) ---------- */'
JS_ADD = r'''/* ---------- transit spot coverage map (owner request 13-Dec-2026) ---------- */
const CDTCOL=['#eef1f4','#fde68a','#fbbf24','#86efac','#0d7d4c'];
const CDTLEG=['No spot filed','1\u201325% of spots','25\u201350% of spots','50\u201375% of spots','75\u2013100% of spots'];
let CDTD=0;
function cdTranBand(p){return p<=0?0:p<25?1:p<50?2:p<75?3:4;}
function cdTranDayCounts(sp){
 const A=[];for(let d=1;d<=10;d++)A.push(sp.filter(function(r){return r[6][d-1]!=null;}).length);return A;
}
function cdTranMapRender(T){
 const box=el('cdTranMap'),leg=el('cdTranLeg'),cap=el('cdTranMapCap'),cnt=el('cdTranMapCnt'),sel=el('cdTranDay');
 if(!box||!T)return;
 const sp=T.spots||[];
 if(!sp.length){
  box.innerHTML='<div class="empty">No approved transit spot matches this scope.</div>';
  if(leg)leg.innerHTML='';if(cap)cap.textContent='';if(cnt)cnt.textContent='';
  if(sel)sel.innerHTML='';return;
 }
 const dayC=cdTranDayCounts(sp);
 let last=0;dayC.forEach(function(n,d){if(n)last=d+1;});
 if(!CDTD||CDTD>10)CDTD=last||1;
 if(sel){
  sel.innerHTML=dayC.map(function(n,d){
   return '<option value="'+(d+1)+'">Day '+(d+1)+(n?' \u2014 '+fmt(n)+' spots':' \u2014 none filed')+'</option>';
  }).join('');
  sel.value=String(CDTD);
  sel.onchange=function(){CDTD=+sel.value||1;cdTranMapRender(cdTranScoped());};
 }
 const day=CDTD,D={};
 sp.forEach(function(r){
  const n=CDN(r[0]),o=D[n]||(D[n]={ap:0,fl:0,rec:0,tm:0});
  o.ap++;
  const v=r[6][day-1];
  if(v!=null){o.fl++;o.rec+=v;o.tm+=(r[5]||0);}
 });
 let ap=0,fl=0,rec=0,tm=0;
 Object.keys(D).forEach(function(n){ap+=D[n].ap;fl+=D[n].fl;rec+=D[n].rec;tm+=D[n].tm;});
 const INS={};Object.keys(D).forEach(function(n){INS[n]=1;});
 const OUT={};cdDistBase().filter(function(o){return !cdInD(o);}).forEach(function(o){OUT[CDN(o.d)]=1;});
 const DVM={};cdDistBase().forEach(function(o){DVM[CDN(o.d)]=o.dv;});
 const tip=function(code){
  const n=CDN(code),o=D[n];
  if(!INS[n])return DNAME(code)+'\n'+(OUT[n]?'Outside the selected division / district':'No approved transit spot in the register');
  return DNAME(code)+'\n'+(DVM[n]?cdDivName(DVM[n])+' division\n':'')
   +o.ap+' approved spot'+(o.ap===1?'':'s')+' \u00b7 '+o.fl+' filed on Day '+day
   +(o.fl?'\n'+fmt(o.rec)+' recorded at those spots\n'+fmt(o.tm)+' approved team'+(o.tm===1?'':'s')+' at them':'');
 };
 const colOf=function(code){
  const n=CDN(code);
  if(!INS[n])return OUT[n]?'#eef2f7':'#f8fafc';
  return CDTCOL[cdTranBand(D[n].fl/D[n].ap*100)];
 };
 const LAB=cdLab();
 let svg='<svg viewBox="0 0 '+KPGEO.vb[0]+' '+KPGEO.vb[1]+'" role="img" aria-label="Khyber Pakhtunkhwa district map of approved transit spots filing on Day '+day+'" style="width:100%;display:block">';
 svg+=KPGEO.d.map(function(p){
  return '<path d="'+p.p+'" fill="'+colOf(p.c)+'" stroke="#fff" stroke-width="1.1"><title>'+esc(tip(p.c))+'</title></path>';}).join('');
 const FU=KPGEO.vb[0]/540;
 svg+=LAB.filter(function(l){return l.ld;}).map(function(l){
  return '<g pointer-events="none"><line x1="'+l.cx.toFixed(1)+'" y1="'+l.cy.toFixed(1)+'" x2="'+l.x.toFixed(1)+'" y2="'+l.y.toFixed(1)
   +'" stroke="#334155" stroke-width="'+(0.8*FU).toFixed(2)+'" stroke-opacity=".6"/><circle cx="'+l.cx.toFixed(1)+'" cy="'+l.cy.toFixed(1)+'" r="'+(1.5*FU).toFixed(1)+'" fill="#334155"/></g>';}).join('');
 svg+=LAB.map(function(l){
  return '<text x="'+l.x.toFixed(1)+'" y="'+(l.y+l.fs*0.34).toFixed(1)+'" text-anchor="middle" font-size="'+l.fs.toFixed(1)
   +'" font-weight="600" fill="#0f172a" stroke="#fff" stroke-width="'+(l.fs*0.3).toFixed(1)+'" stroke-linejoin="round" paint-order="stroke" pointer-events="none">'+esc(l.n)+'</text>';}).join('');
 svg+='</svg>';
 box.innerHTML=svg;
 const dc=[0,0,0,0,0];
 Object.keys(D).forEach(function(n){dc[cdTranBand(D[n].fl/D[n].ap*100)]++;});
 const noSp=KPGEO.d.filter(function(p){const n=CDN(p.c);return !INS[n]&&!OUT[n];}).length;
 if(leg){
  leg.innerHTML='<div class="lg"><h5>Share of approved spots filing \u00b7 Day '+day+'</h5>'
   +CDTLEG.map(function(l,i){return '<div class="r"><i style="background:'+CDTCOL[i]+'"></i>'+l+'<b>'+dc[i]+'</b></div>';}).join('')
   +'<div class="r" style="margin-top:6px"><i style="background:#f8fafc;border:1px dashed #cbd5e1"></i>No approved spot<b>'+noSp+'</b></div>'
   +(Object.keys(OUT).length?'<div class="r"><i style="background:#eef2f7"></i>Outside the scope<b>'+Object.keys(OUT).length+'</b></div>':'')
   +'</div>'
   +'<div class="lg"><h5>Day '+day+' in this scope</h5>'
   +'<div class="r">Approved spots<b>'+fmt(ap)+'</b></div>'
   +'<div class="r">Filed that day<b>'+fmt(fl)+'</b></div>'
   +'<div class="r">Recorded at those spots<b>'+fmt(rec)+'</b></div>'
   +'<div class="r">Approved teams at them<b>'+fmt(tm)+'</b></div></div>';
 }
 if(cnt)cnt.textContent=fmt(fl)+' of '+fmt(ap)+' spots filed \u00b7 Day '+day;
 if(cap)cap.innerHTML='<b>What this is.</b> Each district is coloured by the share of its approved transit spots that filed a figure on the selected day. The day list is the register\u2019s own day columns, so a \u201cnone filed\u201d day is the register\u2019s blank, not a zero. In this scope, '+fmt(fl)+' of '+fmt(ap)+' approved spots carry a Day-'+day+' figure, recording '+fmt(rec)+' with '+fmt(tm)+' approved teams at them. Districts with no approved spot in the register are left pale. These are the register\u2019s spot figures, kept out of the district coverage table. Source: the owner-shared \u201c10 days SIA Transit\u201d spreadsheet, read '+CTRAN.read+'.';
 const pb=el('cdTranMapPng');if(pb)pb.onclick=cdTranMapPng;
}
function cdTranMapPng(){
 const svg=el('cdTranMap')&&el('cdTranMap').querySelector('svg');
 if(!svg){toast('The map is not on screen to download');return;}
 cdSvgImg(svg,2).then(function(im){
  const W=760,TB=52,LH=24,H=TB+Math.round((W-24)*im.h/im.w)+LH;
  const cv=document.createElement('canvas'),S=2;cv.width=W*S;cv.height=H*S;
  const x=cv.getContext('2d');x.scale(S,S);x.fillStyle='#fff';x.fillRect(0,0,W,H);
  x.fillStyle='#0f172a';x.font='bold 20px "Segoe UI",Arial,sans-serif';
  x.fillText('KP district map \u00b7 approved transit spots filing',16,28);
  x.fillStyle='#475569';x.font='12.5px "Segoe UI",Arial,sans-serif';
  x.fillText(cdScopeLabel()+' \u00b7 Day '+CDTD+' \u00b7 register read '+CTRAN.read,16,47);
  const g=new Image();
  g.onload=function(){
   const mh=Math.round((W-24)*im.h/im.w),mw=Math.round(mh*im.w/im.h);
   x.drawImage(g,(W-mw)/2,TB,mw,mh);
   x.fillStyle='#64748b';x.font='11.5px "Segoe UI",Arial,sans-serif';
   x.fillText('Share of approved spots filing that day \u00b7 register read '+CTRAN.read+' \u00b7 exported '+cdStamp()+'.',12,TB+mh+16);
   const a=document.createElement('a');
   a.href=cv.toDataURL('image/png');
   a.download=cdFileStem('transit_map_day'+CDTD)+'.png';
   document.body.appendChild(a);a.click();a.remove();
   toast('PNG downloaded');
  };
  g.onerror=function(){toast('Could not create the PNG');};
  g.src=im.url;
 }).catch(function(e){console.error(e);toast('Could not create the PNG');});
}

'''

HOOK_ANCHOR = """  +' These are the register\\u2019s spot figures, not the portal\\u2019s district coverage, so they are kept out of the table above and never added into it. Source: the owner-shared \\u201c10 days SIA Transit\\u201d spreadsheet, both tabs, read '+CTRAN.read+'.';
}"""
HOOK_ADD = """  +' These are the register\\u2019s spot figures, not the portal\\u2019s district coverage, so they are kept out of the table above and never added into it. Source: the owner-shared \\u201c10 days SIA Transit\\u201d spreadsheet, both tabs, read '+CTRAN.read+'.';
 cdTranMapRender(T);
}"""

LEG_OLD = """ const LEG=[['good','On plan \\u00b7 95% and above'],['watch','Watch \\u00b7 85-95%'],
  ['low','Short \\u00b7 70-85%'],['crit','Critical \\u00b7 below 70%'],['no','No report for '+dl]];
 if(filterOn)LEG.push(['#eef2f7','Outside the selected division / district']);
 LEG.push(['#f8fafc','Not in the '+mdpCampLbl()+' register']);"""
LEG_NEW = """ const _LC={};R.forEach(function(o){if(o.rep&&o.pct!=null)_LC[o.st]=(_LC[o.st]||0)+1;});
 const _nNo=Math.max(0,Object.keys(BASE).length-(_LC.good||0)-(_LC.watch||0)-(_LC.low||0)-(_LC.crit||0));
 const LEG=[['good','On plan \\u00b7 95% and above',_LC.good||0],['watch','Watch \\u00b7 85-95%',_LC.watch||0],
  ['low','Short \\u00b7 70-85%',_LC.low||0],['crit','Critical \\u00b7 below 70%',_LC.crit||0],['no','No report for '+dl,_nNo]]
  .map(function(b){return [MDP_COL[b[0]],b[1]+' \\u00b7 '+b[2]];});
 if(filterOn)LEG.push(['#eef2f7','Outside the selected division / district']);
 LEG.push(['#f8fafc','Not in the '+mdpCampLbl()+' register']);"""


def main():
    text = open(P, 'r', encoding='utf-8', newline='').read()
    assert text.count('\r\n') == text.count('\n'), 'mixed line endings'
    assert text.count('\r\n') > 29000
    s = text.replace('\r\n', '\n')

    for a in (CSS_ANCHOR, HTML_ANCHOR, JS_ANCHOR, HOOK_ANCHOR, LEG_OLD):
        n = s.count(a)
        if n != 1:
            raise SystemExit('ABORT: anchor found %d times: %r' % (n, a[:70]))

    s = s.replace(CSS_ANCHOR, CSS_ANCHOR + CSS_ADD, 1)
    s = s.replace(HTML_ANCHOR, HTML_ANCHOR + HTML_ADD, 1)
    s = s.replace(JS_ANCHOR, JS_ADD + JS_ANCHOR, 1)
    s = s.replace(HOOK_ANCHOR, HOOK_ADD, 1)
    s = s.replace(LEG_OLD, LEG_NEW, 1)

    assert s.count('cdTranMapRender(') == 3, s.count('cdTranMapRender(')
    assert s.count('MDP_COL[b[0]]') == 1

    if not os.path.exists(BAK):
        shutil.copyfile(P, BAK)
    out = s.replace('\n', '\r\n')
    assert out.count('\r\n') == out.count('\n')
    open(P, 'w', encoding='utf-8', newline='').write(out)
    print('patched %s  backup %s  delta %+d chars' % (P, BAK, len(out) - len(text)))


if __name__ == '__main__':
    main()
