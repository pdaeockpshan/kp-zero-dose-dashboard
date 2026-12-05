# -*- coding: utf-8 -*-
"""Zero-dose register: cascading Division › District › Tehsil › UC scope bar,
tehsil map grain and the GOP design tokens.

Every edit is a single-line / single-block anchored replacement with a
count==1 assert, applied to all four variants.  CRLF is preserved because the
script splits on '\r\n' and joins on '\r\n'.

    python patch_zr_cascade_map.py          # dry run, report only
    python patch_zr_cascade_map.py --write  # write the four variants
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp
import srcutil

WRITE = '--write' in sys.argv


def edit(v, old, new, n=1):
    c = v.text.count(old)
    v.require(c == n, 'anchor found %d times (want %d): %r' % (c, n, old[:90]))
    v.text = v.text.replace(old, new)
    v.changes.append('edit %r' % old[:50])


def edit_line(v, exact, new):
    L = v.text.split('\r\n')
    idx = [i for i, l in enumerate(L) if l == exact]
    v.require(len(idx) == 1, 'line matched %d times: %r' % (len(idx), exact[:90]))
    L[idx[0]] = new
    v.text = '\r\n'.join(L)
    v.changes.append('line %r' % exact[:50])


def insert_before(v, pred, block, what):
    L = v.text.split('\r\n')
    idx = [i for i, l in enumerate(L) if pred(l)]
    v.require(len(idx) == 1, '%s: predicate matched %d lines' % (what, len(idx)))
    L[idx[0]:idx[0]] = block
    v.text = '\r\n'.join(L)
    v.changes.append('insert before ' + what)


def insert_after(v, pred, block, what):
    L = v.text.split('\r\n')
    idx = [i for i, l in enumerate(L) if pred(l)]
    v.require(len(idx) == 1, '%s: predicate matched %d lines' % (what, len(idx)))
    L[idx[0] + 1:idx[0] + 1] = block
    v.text = '\r\n'.join(L)
    v.changes.append('insert after ' + what)


def replace_block(v, start_exact, end_exact, block, what):
    L = v.text.split('\r\n')
    ii = [i for i, l in enumerate(L) if l == start_exact]
    v.require(len(ii) == 1, '%s: start matched %d lines' % (what, len(ii)))
    i = ii[0]
    jj = [j for j in range(i, len(L)) if L[j] == end_exact]
    v.require(bool(jj), '%s: end not found' % what)
    L[i:jj[0] + 1] = block
    v.text = '\r\n'.join(L)
    v.changes.append('block ' + what)


def replace_func(v, header, js):
    L = v.text.split('\r\n')
    idx = [i for i, l in enumerate(L) if l.startswith(header)]
    v.require(len(idx) == 1, 'func %r matched %d' % (header, len(idx)))
    i = idx[0]
    j = i
    while j < len(L) and L[j] != '}':
        j += 1
    v.require(j < len(L), 'closing brace missing for ' + header)
    L[i:j + 1] = js.strip('\n').split('\n')
    v.text = '\r\n'.join(L)
    v.changes.append('func ' + header)


def b(s):
    s = s.strip('\n')
    assert '\r' not in s
    return s.split('\n')


# ---------------------------------------------------------------- new JS text

TEH_HELPERS = b(r'''
/* ---------- tehsil level of the cascade ---------- */
function thKey(d,t){return d+'|'+t;}
function tehList(){
 var seen={},out=[];
 Object.keys(UC).forEach(function(k){var g=UC[k];
  if(S.div&&g.dv!==S.div)return;
  if(S.dist.size&&!S.dist.has(g.d))return;
  if(!g.t)return;
  var kk=thKey(g.d,g.t);if(seen[kk])return;seen[kk]=1;
  out.push({k:kk,d:g.d,dv:g.dv,t:g.t});});
 out.sort(function(a,b){return a.d.localeCompare(b.d)||a.t.localeCompare(b.t);});
 return out;
}
function tehLab(k){var p=String(k).split('|');return p.length>1?p[1]:k;}
function thBtn(){
 var b=$('zrTehB'),t=$('zrTehT');if(!b)return;
 b.disabled=!S.dist.size;
 t.textContent=!S.dist.size?'Pick a district first':!S.teh.size?'All tehsils':S.teh.size===1?tehLab([...S.teh][0]):S.teh.size+' tehsils';
 b.title=!S.dist.size?'Tehsils unlock once a district is picked':S.teh.size?('Selected: '+[...S.teh].map(tehLab).join(', ')):'Filter by tehsil inside the chosen districts';
}
function thBuild(){
 var p=$('zrTehP');
 p.addEventListener('change',function(e){if(e.target&&e.target.type==='checkbox')readTeh();});
 p.addEventListener('click',function(e){
  var bt=e.target.closest('button[data-a]');if(!bt)return;e.preventDefault();
  var all=bt.dataset.a==='all';
  p.querySelectorAll('input[type=checkbox]').forEach(function(x){x.checked=all;});
  readTeh();
 });
}
function thList(){
 var p=$('zrTehP'),L=p.querySelector('#zrTehL');if(!L)return;
 var list=tehList();
 if(!list.length){L.innerHTML='<div class="cap" style="padding:6px 8px">No tehsil under this selection.</div>';return;}
 var byD={};list.forEach(function(o){(byD[o.d]=byD[o.d]||[]).push(o.t);});
 L.innerHTML=Object.keys(byD).sort().map(function(d){
  return '<div class="hmcgrp">'+esc(dn(d))+'</div>'+byD[d].map(function(t){
   var kk=thKey(d,t);
   return '<label class="hmcopt"><input type="checkbox" value="'+esc(kk)+'"'+(S.teh.has(kk)?' checked':'')+'><span>'+esc(t)+'</span></label>';}).join('');
 }).join('');
}
function thOpen(){thList();$('zrTehP').hidden=false;$('zrTehB').setAttribute('aria-expanded','true');}
function thClose(){$('zrTehP').hidden=true;$('zrTehB').setAttribute('aria-expanded','false');}
function thSync(){
 var p=$('zrTehP'),b=$('zrTehB');if(!p||!b)return;
 b.disabled=!S.dist.size;
 if(!S.dist.size){p.innerHTML='';p.dataset.key='';S.teh=new Set();thBtn();return;}
 var list=tehList(),codes=new Set(list.map(function(o){return o.k;}));
 if([...S.teh].some(function(k){return !codes.has(k);}))S.teh=new Set([...S.teh].filter(function(k){return codes.has(k);}));
 var keyv=[...S.dist].join(',')+'|'+list.length;
 if(p.dataset.key!==keyv){
  p.dataset.key=keyv;p.scrollTop=0;
  p.innerHTML=list.length?'<div class="hmcacts"><button type="button" data-a="all">All '+list.length+'</button><button type="button" data-a="none">Clear</button></div>'
   +'<input placeholder="Search tehsil…" autocomplete="off" style="width:100%;margin:0 0 6px;padding:6px 8px;font:13px var(--font-sans);border:1px solid var(--color-border);border-radius:8px">'
   +'<div id="zrTehL"></div>':'';
  var qq=p.querySelector('input:not([type=checkbox])');
  if(qq)qq.oninput=function(e){var s=e.target.value.trim().toLowerCase();
   p.querySelectorAll('.hmcopt').forEach(function(l){l.style.display=l.textContent.toLowerCase().indexOf(s)>=0?'':'none';});};
 }else{if(!p.querySelector('#zrTehL'))p.innerHTML='<div class="hmcacts"><button type="button" data-a="all">All '+list.length+'</button><button type="button" data-a="none">Clear</button></div><input placeholder="Search tehsil…" autocomplete="off" style="width:100%;margin:0 0 6px;padding:6px 8px;font:13px var(--font-sans);border:1px solid var(--color-border);border-radius:8px"><div id="zrTehL"></div>';}
 thList();thBtn();
}
function readTeh(){
 var sel=[...$('zrTehP').querySelectorAll('input[type=checkbox]:checked')].map(function(x){return x.value;});
 S.teh=new Set(sel);thBtn();usSync();draw();
}
''')

TRAIL_HELPERS = b(r'''
/* ---------- scope trail + map grain control ---------- */
function stepState(){
 var s=document.querySelectorAll('#p-zreg .zrstep');
 if(s.length>2)s[2].classList.toggle('off',!S.dist.size);
 if(s.length>3)s[3].classList.toggle('off',!S.dist.size);
}
function trailDraw(K){
 var el=$('zrScope');if(!el)return;
 var h=['<span class="tl'+(S.div?'':' on')+'" data-lv="div" title="Clear the whole geography filter">All KP</span>'];
 if(S.div)h.push('<span class="tsep">›</span><span class="tl on" data-lv="div" title="Clear the division and everything under it">'+esc(divLabel(S.div))+'</span>');
 if(S.dist.size)h.push('<span class="tsep">›</span><span class="tl on" data-lv="dist" title="Clear the district filter">'+(S.dist.size===1?esc(dn([...S.dist][0])):S.dist.size+' districts')+'</span>');
 if(S.teh.size)h.push('<span class="tsep">›</span><span class="tl on" data-lv="teh" title="Clear the tehsil filter">'+(S.teh.size===1?esc(tehLab([...S.teh][0])):S.teh.size+' tehsils')+'</span>');
 if(S.ucs.size)h.push('<span class="tsep">›</span><span class="tl on" data-lv="uc" title="Clear the UC filter">'+(S.ucs.size===1?esc(UC[[...S.ucs][0]]?UC[[...S.ucs][0]].u:'1 UC'):S.ucs.size+' UCs')+'</span>');
 h.push('<span class="tcnt">'+esc(S.year||'2022–2026')+(S.camp?' · '+esc(S.camp):'')+' · '+ucN([...K].length)+' in scope</span>');
 el.innerHTML=h.join(' ');
 stepState();
}
function clearLv(lv){
 if(lv==='div'){S.div='';$('zrDiv').value='';S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();}
 else if(lv==='dist'){S.dist=new Set();S.teh=new Set();S.ucs=new Set();}
 else if(lv==='teh'){S.teh=new Set();S.ucs=new Set();}
 else if(lv==='uc'){S.ucs=new Set();}
 dsBtn();thSync();usSync();draw();
}
function grainBtn(){
 var g=$('zrGrain');if(!g)return;
 g.querySelectorAll('button').forEach(function(b){b.classList.toggle('on',b.dataset.g===S.grain);});
}
function setGrain(g){S.grain=g==='t'?'t':'d';grainBtn();draw();}
''')

TEH_MAP = b(r'''
/* ---------- tehsil grain: every UC polygon filled with its tehsil ---------- */
function tNor(s){return String(s||'').toUpperCase().replace(/[^A-Z0-9]/g,'');}
var _TEON=null;
function teoBase(){
 if(_TEON)return _TEON;
 _TEON={};
 Object.keys(UC).forEach(function(k){var g=UC[k],n=tNor(g.u),b=g.d+'|'+n;
  if(!_TEON[b]||(!_TEON[b].t&&g.t))_TEON[b]={d:g.d,t:g.t||'',k:k};});
 return _TEON;
}
function teoPick(p,K){
 var b=teoBase(),cand=[],g=b[p.d+'|'+p.n];
 if(g)cand.push(g);
 if(p.al)p.al.forEach(function(a){var gg=b[a[0]+'|'+p.n];if(gg&&cand.indexOf(gg)<0)cand.push(gg);});
 for(var i=0;i<cand.length;i++)if(K.has(cand[i].k))return cand[i];
 return cand.length?cand[0]:null;
}
function tehRows(K){
 var sr=scopeRounds(),seen={};
 [...K].forEach(function(k){var g=UC[k];if(g&&g.t)seen[thKey(g.d,g.t)]=1;});
 return Object.keys(seen).sort().map(function(tk){
  var p=tk.split('|'),d=p[0],tn=p[1];
  var ks=scopeKeys({div:S.div,dist:new Set([d]),teh:new Set([tk]),ucs:S.ucs.size?S.ucs:null});
  var o={t:tk,d:d,dv:DIST[d],tn:tn,rep:0,cov:0,covUc:0,covRep:0,repUc:0,dig:0,digRep:0,dUc:0,val:0,conf:0,vUc:0};
  sr.forEach(function(r){var a=agg(r,ks);
   o.rep+=a.rep;o.cov+=a.cov;o.covUc+=a.covUc;o.covRep+=a.covRep;o.repUc+=a.repUc;
   if(a.dUc){o.dig+=a.dig;o.digRep+=a.digRep;o.dUc+=a.dUc;}
   if(a.vUc){o.val+=a.val;o.conf+=a.conf;o.vUc+=a.vUc;}});
  return o;
 });
}
function zrTehSvg(TT){
 if(typeof TEO==='undefined'||!TEO.d||!TEO.d.length)return '<div class="empty">Tehsil geometry not embedded in this file.</div>';
 var K=visibleKeys(),TH={};TT.forEach(function(o){TH[o.t]=o;});
 var vb=TEO.vb,FU=vb[0]/540;
 var svg='<svg id="zrTehSvg" viewBox="0 0 '+vb[0]+' '+vb[1]+'" role="img" aria-label="Khyber Pakhtunkhwa tehsil map: every UC polygon filled with its tehsil colour by the share of recorded zero-dose children covered in the same round" style="width:100%;display:block;aspect-ratio:'+vb[0]+'/'+vb[1]+'">';
 svg+=TEO.d.map(function(p){
  var g=teoPick(p,K),o=g&&K.has(g.k)?TH[thKey(g.d,g.t)]:null;
  var col=o?covBin(o).f:'#f1f5f9',op=o&&o.rep>0&&o.rep<25?'0.55':'1',tip;
  if(!g)tip=dn(p.d)+' — UC not on the roster, so it carries no tehsil value';
  else if(!K.has(g.k))tip=dn(p.d)+' · '+(g.t||p.t)+' — UC outside this scope';
  else if(!o)tip=dn(p.d)+' · '+(g.t||p.t)+' — no zero-dose figure';
  else tip=dn(p.d)+' · '+g.t+' — '+fN(o.rep)+' recorded'+(o.covUc?', '+fN(o.cov)+' covered ('+fP(pct(o.cov,crp(o)))+')':', covered not reported');
  return '<path d="'+p.p+'" fill="'+col+'" fill-opacity="'+op+'" stroke="#ffffff" stroke-opacity=".35" stroke-width=".4"><title>'+esc(tip)+'</title></path>';
 }).join('');
 svg+=TEO.t.map(function(t){return '<path d="'+t.b+'" fill="none" stroke="#ffffff" stroke-width="1.4" stroke-linejoin="round" pointer-events="none"/>';}).join('');
 if(typeof KPGEO!=='undefined'&&KPGEO.d)svg+=KPGEO.d.map(function(p){return '<path d="'+p.p+'" fill="none" stroke="#0f172a" stroke-opacity=".5" stroke-width="1.5" pointer-events="none"/>';}).join('');
 var LAB=hrvLab();
 svg+=LAB.map(function(l){
  return '<text x="'+l.x.toFixed(1)+'" y="'+(l.y+l.fs*0.34).toFixed(1)+'" text-anchor="middle" font-size="'+(l.fs*0.82).toFixed(1)+'" font-weight="600" fill="#0f172a" stroke="#fff" stroke-width="'+(l.fs*0.28).toFixed(1)+'" stroke-linejoin="round" paint-order="stroke" pointer-events="none" opacity=".9">'+esc(l.n)+'</text>';}).join('');
 return svg+'</svg>';
}
function zrTehLeg(TT){
 var cnt={};TT.forEach(function(o){var b=covBin(o);cnt[b.f]=(cnt[b.f]||0)+1;});
 return [['#15803d','90%+ covered'],['#b45309','80–89.9%'],['#b91c1c','below 80%'],['#cbd5e1','no covered figure'],['#f1f5f9','UC outside scope']]
  .map(function(x){return '<span style="display:inline-flex;align-items:center;gap:4px"><i style="width:10px;height:10px;border-radius:2px;background:'+x[0]+';display:inline-block"></i>'+x[1]+(x[0]==='#f1f5f9'?'':' '+(cnt[x[0]]||0))+'</span>';}).join('');
}
function tehBarsHtml(TT){
 if(!TT.length)return '<div class="cap" style="padding:8px 2px">No tehsil carries a zero-dose figure in this scope.</div>';
 var max=0;TT.forEach(function(o){if(o.rep>max)max=o.rep;});
 return TT.slice().sort(function(a,b){return b.rep-a.rep;}).map(function(o){
  var b=covBin(o),w=max?Math.max(1.5,o.rep/max*100):0;
  var tip=dn(o.d)+' · '+o.tn+' — '+fN(o.rep)+' recorded'+(o.covUc?', '+fN(o.cov)+' covered ('+fP(pct(o.cov,crp(o)))+')':', covered not reported');
  return '<div style="display:flex;align-items:center;gap:8px;padding:3px 0;font-size:12px" title="'+esc(tip)+'">'
   +'<span style="flex:0 0 150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'+esc(dn(o.d))+' · '+esc(o.tn)+'</span>'
   +'<span style="flex:1 1 auto;height:10px;border-radius:3px;overflow:hidden;background:'+(b.p==null?'#cbd5e1':'#e2e8f0')+'"><i style="display:block;height:100%;width:'+(b.p==null?0:Math.max(0,Math.min(100,b.p)))+'%;background:'+b.f+'"></i></span>'
   +'<span class="cnt" style="flex:0 0 148px;text-align:right;font-variant-numeric:tabular-nums">'+fN(o.rep)+' · '+(b.p==null?'–':fP(b.p))+'</span>'
   +'</div>';
 }).join('');
}
function renderTehViz(){
 vzSync();
 var K=visibleKeys(),TT=tehRows(K),t=totals(TT),rs=scopeRounds();
 $('zrMap').innerHTML=zrTehSvg(TT);
 $('zrMapLeg').innerHTML=zrTehLeg(TT);
 $('zrBars').innerHTML=tehBarsHtml(TT);
 if($('zrBarsT'))$('zrBarsT').textContent='Tehsils by zero-dose children recorded';
 vzBtn();
 if($('zrMCnt'))$('zrMCnt').textContent=TT.length+' tehsils · '+rs.length+' round'+(rs.length===1?'':'s');
 if($('zrMCap'))$('zrMCap').textContent='Tehsil grain. Each UC polygon of the 23-Oct-2021 UC layer is filled with its tehsil’s colour — covered ÷ recorded over '+vizRoundsText()+': '+fN(t.rep)+' recorded and '+(t.covUc?fN(t.cov)+' covered ('+fP(pct(t.cov,crp(t)))+')':'no covered figure')+'. Tehsil outlines are dissolved from the UC polygons, district outlines sit on top, and a pale grey polygon is a UC outside the current scope. Green is 90% or more, amber 80 to 89.9%, red below 80%; slate means the source carries no covered figure for that tehsil, and a tehsil is drawn pale where fewer than 25 children are recorded. Bar length is recorded children, the filled segment the covered share of them. The UC layer carries the one SWAT outline, so BAR SWAT tehsils are drawn from the same polygons.';
}
''')

CSS_BLOCK = b(r'''
#p-zreg .zrbar{padding:10px 12px;border:1px solid var(--gop-line);border-radius:14px;background:var(--gop-tint)}
#p-zreg .zrf>label .zrstep{display:inline-flex;align-items:center;justify-content:center;width:15px;height:15px;margin-right:5px;border-radius:50%;background:var(--gop-green);color:#fff;font:700 9.5px/1 var(--font-sans);font-style:normal;vertical-align:-2px}
#p-zreg .zrf>label .zrstep.off{background:#cbd5e1}
#p-zreg .zrtrail{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:-2px 0 12px;font:12px var(--font-sans);color:var(--color-text-secondary)}
#p-zreg .zrtrail .tl{padding:3px 9px;border-radius:999px;border:1px solid var(--color-border);background:#fff;cursor:pointer;line-height:1.3}
#p-zreg .zrtrail .tl:hover{background:var(--gop-tint);border-color:var(--gop-line)}
#p-zreg .zrtrail .tl.on{border-color:var(--gop-green);color:var(--gop-green);font-weight:600}
#p-zreg .zrtrail .tl.base{background:var(--gop-tint);border-color:var(--gop-line)}
#p-zreg .zrtrail .tsep{color:#94a3b8}
#p-zreg .zrtrail .tcnt{margin-left:4px;color:var(--color-text-muted)}
#p-zreg .gseg{display:inline-flex;border:1px solid var(--color-border);border-radius:999px;overflow:hidden;background:#fff}
#p-zreg .gseg button{border:0;background:transparent;font:600 11px var(--font-sans);color:var(--color-text-secondary);padding:4px 11px;cursor:pointer}
#p-zreg .gseg button.on{background:var(--gop-green);color:#fff}
''')

SCOPE_BAR = b(r'''
 <div class="zrf"><label for="zrDiv"><i class="zrstep">1</i>Division</label><select id="zrDiv"></select></div>
 <div class="zrf"><label><i class="zrstep">2</i>District &middot; pick one or many</label><div class="hmcwrap"><button type="button" class="hmcbtn" id="zrDistB" aria-haspopup="true" aria-expanded="false"><span id="zrDistT">All districts</span><svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button><div class="hmcpop" id="zrDistP" hidden></div></div></div>
 <div class="zrf"><label><i class="zrstep off">3</i>Tehsil &middot; pick one or many</label><div class="hmcwrap"><button type="button" class="hmcbtn" id="zrTehB" aria-haspopup="true" aria-expanded="false" disabled><span id="zrTehT">Pick a district first</span><svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button><div class="hmcpop" id="zrTehP" hidden></div></div></div>
 <div class="zrf"><label><i class="zrstep off">4</i>UC &middot; pick one or many</label><div class="hmcwrap"><button type="button" class="hmcbtn" id="zrUCB" aria-haspopup="true" aria-expanded="false" disabled><span id="zrUCT">Pick a district first</span><svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button><div class="hmcpop" id="zrUCP" hidden></div></div></div>
 <div class="zrf"><label for="zrYear">Year</label><select id="zrYear"></select></div>
 <div class="zrf"><label for="zrCamp">Campaign</label><select id="zrCamp"></select></div>
''')

SCOPE_KEYS = b(r'''
function scopeKeys(o){
 var s=new Set();
 Object.keys(UC).forEach(function(k){var g=UC[k];
  if(o.div&&g.dv!==o.div)return;
  if(o.dist&&!o.dist.has(g.d))return;
  if(o.teh&&!o.teh.has(g.d+'|'+g.t))return;
  if(o.ucs&&!o.ucs.has(k))return;
  s.add(k);});
 return s;
}
''')

UC_LIST = b(r'''
function ucList(){ // UCs of the chosen districts and tehsils (division when no district is picked)
 var out=[];
 Object.keys(UC).forEach(function(k){var g=UC[k];
  if(S.div&&g.dv!==S.div)return;
  if(S.dist.size&&!S.dist.has(g.d))return;
  if(S.teh.size&&!S.teh.has(g.d+'|'+g.t))return;
  out.push({k:k,d:g.d,dv:g.dv,t:g.t,u:g.u});});
 out.sort(function(a,b){return a.d.localeCompare(b.d)||a.u.localeCompare(b.u);});
 return out;
}
''')

READ_DIST = b(r'''
function readDist(){
 var sel=[...$('zrDistP').querySelectorAll('input[type=checkbox]:checked')].map(function(x){return x.value;});
 S.dist=new Set(sel);
 if(!sel.length){S.ucs=new Set();S.teh=new Set();}
 dsBtn();thSync();usSync();draw();
}
''')

US_SYNC = b(r'''
function usSync(){
 var p=$('zrUCP'),b=$('zrUCB');
 if(!p||!b)return;
 b.disabled=!S.dist.size;
 if(!S.dist.size){p.innerHTML='';p.dataset.key='';S.ucs=new Set();usBtn();return;}
 var list=ucList(),codes=new Set(list.map(function(x){return x.k;}));
 if([...S.ucs].some(function(k){return !codes.has(k);}))S.ucs=new Set([...S.ucs].filter(function(k){return codes.has(k);}));
 b.disabled=!S.dist.size;
 var keyv=[...S.dist].join(',')+'|'+[...S.teh].join(',')+'|'+list.length;
 if(p.dataset.key!==keyv){
  p.dataset.key=keyv;p.scrollTop=0;
  p.innerHTML=list.length?'<div class="hmcacts"><button type="button" data-a="all">All '+list.length+'</button><button type="button" data-a="none">Clear</button></div>'
   +'<input placeholder="Search UC…" autocomplete="off" style="width:100%;margin:0 0 6px;padding:6px 8px;font:13px var(--font-sans);border:1px solid var(--color-border);border-radius:8px">'
   +list.map(function(x){return '<label class="hmcopt"><input type="checkbox" value="'+esc(x.k)+'"'+(S.ucs.has(x.k)?' checked':'')+'><span>'+esc(x.u)+(x.t?' · '+esc(x.t):'')+'</span></label>';}).join(''):'';
  var qq=p.querySelector('input:not([type=checkbox])');
  if(qq)qq.oninput=function(e){var s=e.target.value.trim().toLowerCase();
   p.querySelectorAll('.hmcopt').forEach(function(l){l.style.display=l.textContent.toLowerCase().indexOf(s)>=0?'':'none';});};
 }else{
  p.querySelectorAll('input[type=checkbox]').forEach(function(x){x.checked=S.ucs.has(x.value);});
 }
 usBtn();
}
''')

RESET_ALL = b(r'''
function resetAll(){
 S={div:'',dist:new Set(),teh:new Set(),ucs:new Set(),year:'',camp:'',deckCamp:'',vcam:new Set(),grain:'d'};
 $('zrDiv').value='';$('zrYear').value='';$('zrCamp').value='';
 vzClose();fillCamps();fillDeckCamps();deckLabel();
 dsBtn();thSync();usSync();grainBtn();draw();
}
''')


def apply(v, payload):
    v.require(v.text.count('const TEO =') == 0, 'TEO already injected')
    dp.assert_crlf(v)
    v.changes = []

    # ---- GOP design tokens -------------------------------------------------
    edit(v, '--color-primary:#6d28d9;--color-primary-bg:#f3e8ff;',
         '--color-primary:#0f5c3e;--color-primary-bg:#e8f2ec;')
    edit(v, '--color-success:#22c55e;', '--color-success:#1e9e48;')
    edit(v, '--color-success-dark:#16a34a;', '--color-success-dark:#0f5c3e;')
    edit(v, "--font-sans:'Segoe UI',Roboto", "--font-sans:'Public Sans','Segoe UI',Roboto")
    edit(v, "--font-mono:Consolas,'SF Mono',Menlo,monospace;--radius-sm:6px;",
         "--font-mono:Consolas,'SF Mono',Menlo,monospace;"
         "--gop-deep:#01411c;--gop-green:#0f5c3e;--gop-bright:#1e9e48;"
         "--gop-tint:#eaf4ee;--gop-line:rgba(15,92,62,.18);--radius-sm:6px;")
    edit(v,
         '.topbar{border-bottom:2px solid transparent;border-image:linear-gradient(90deg,#4338ca,#0f766e,#0891b2,#6d28d9,#c026d3,#15803d) 1}',
         '.topbar{border-bottom:2px solid transparent;border-image:linear-gradient(90deg,#01411c,#0f5c3e,#1e9e48,#0f5c3e,#01411c,#1e9e48) 1}')
    edit(v,
         '.hdr h1{background:linear-gradient(90deg,#0f766e,#6d28d9,#15803d);-webkit-background-clip:text;background-clip:text;color:transparent}',
         '.hdr h1{background:linear-gradient(90deg,#01411c,#0f5c3e,#1e9e48);-webkit-background-clip:text;background-clip:text;color:transparent}')

    # ---- CSS ---------------------------------------------------------------
    insert_after(v, lambda l: l == '#p-zreg .zrbar .hmcpop{z-index:80}', CSS_BLOCK,
                 'zrbar css')

    # ---- scope bar HTML ----------------------------------------------------
    replace_block(
        v,
        ' <div class="zrf"><label for="zrDiv">Division</label><select id="zrDiv"></select></div>',
        ' <div class="zrf"><label for="zrCamp">Campaign</label><select id="zrCamp"></select></div>',
        SCOPE_BAR, 'scope bar')
    edit_line(v, '<div class="cap" id="zrScope">Scope: All KP</div>',
              '<div class="zrtrail" id="zrScope"><span class="tl base">All KP</span></div>')

    # ---- grain toggle in the map header, bars title id ---------------------
    edit(v, '<span class="cnt" id="zrMCnt"></span>',
         '<span class="cnt" id="zrMCnt"></span>'
         '<span class="gseg" id="zrGrain" role="group" aria-label="Map grain" '
         'title="Draw the map and bars by district or by tehsil">'
         '<button type="button" data-g="d" class="on">District</button>'
         '<button type="button" data-g="t">Tehsil</button></span>')
    edit(v, '<b style="font-size:12px">Districts by zero-dose children recorded</b>',
         '<b style="font-size:12px" id="zrBarsT">Districts by zero-dose children recorded</b>')

    # ---- state + cascade internals ----------------------------------------
    replace_func(v, 'function scopeKeys(o){', '\n'.join(SCOPE_KEYS))
    edit(v,
         "var S={div:'',dist:new Set(),ucs:new Set(),year:'',camp:'',deckCamp:'',vcam:new Set()};",
         "var S={div:'',dist:new Set(),teh:new Set(),ucs:new Set(),year:'',camp:'',"
         "deckCamp:'',vcam:new Set(),grain:'d'};")
    replace_func(v, 'function ucList(){', '\n'.join(UC_LIST))
    insert_before(v, lambda l: l.startswith('function ucName(k)'), TEH_HELPERS, 'tehsil helpers')
    replace_func(v, 'function readDist(){', '\n'.join(READ_DIST))
    replace_func(v, 'function usSync(){', '\n'.join(US_SYNC))
    replace_func(v, 'function resetAll(){', '\n'.join(RESET_ALL))

    # ---- scope text / slug / scope keys -----------------------------------
    edit(v,
         'function visibleKeys(){return scopeKeys({div:S.div,dist:S.dist.size?S.dist:null,ucs:S.ucs.size?S.ucs:null});}',
         'function visibleKeys(){return scopeKeys({div:S.div,dist:S.dist.size?S.dist:null,'
         'teh:S.teh.size?S.teh:null,ucs:S.ucs.size?S.ucs:null});}')
    insert_before(v, lambda l: l.strip() == "if(S.ucs.size===1)p.push(ucName([...S.ucs][0]));",
                  [' if(S.teh.size===1)p.push(tehLab([...S.teh][0]));',
                   " else if(S.teh.size>1)p.push(S.teh.size+' tehsils');"],
                  'scopeText tehsil')
    insert_before(v, lambda l: l.strip().startswith("if(S.ucs.size===1){var g=UC[[...S.ucs][0]];"),
                  [" if(S.teh.size===1)p.push(tehLab([...S.teh][0]).replace(/[^A-Za-z0-9]+/g,'-'));",
                   " else if(S.teh.size>1)p.push(S.teh.size+'tehsils');"],
                  'scopeSlug tehsil')

    # ---- draw(): trail instead of the caption, tehsil in distRows ----------
    edit_line(v, " $('zrScope').textContent='Scope: '+scopeText()+(S.ucs.size?'':'  \\u00b7  '+ucN([...K].length));",
              ' trailDraw(K);')
    edit(v,
         'var ks=scopeKeys({div:S.div,dist:new Set([d]),ucs:S.ucs.size?S.ucs:null})',
         'var ks=scopeKeys({div:S.div,dist:new Set([d]),teh:S.teh.size?S.teh:null,ucs:S.ucs.size?S.ucs:null})')

    # ---- trail + grain helpers, tehsil map, renderTehViz -------------------
    insert_before(v, lambda l: l.startswith('function covBin(o){'), TRAIL_HELPERS, 'trail helpers')
    insert_before(v, lambda l: l == '/* ---------- campaign picker for the map and bars ---------- */',
                  TEH_MAP, 'tehsil map')

    # ---- renderViz: grain branch + bars title -----------------------------
    edit(v, 'function renderViz(DT){\r\n vzSync();',
         "function renderViz(DT){\r\n if(S.grain==='t')return renderTehViz();\r\n vzSync();")
    insert_before(v, lambda l: l == " $('zrMap').innerHTML=zrMapSvg(DT);",
                  [" if($('zrBarsT'))$('zrBarsT').textContent='Districts by zero-dose children recorded';"],
                  'district bars title')

    # ---- init(): wire the new controls ------------------------------------
    edit_line(v, ' dsBuild();usBuild();dsBtn();usSync();',
              ' dsBuild();usBuild();thBuild();dsBtn();thSync();usSync();grainBtn();')
    edit_line(v,
              " $('zrDiv').onchange=function(){S.div=this.value;S.dist=new Set();S.ucs=new Set();refillDistricts();usSync();draw();};",
              " $('zrDiv').onchange=function(){S.div=this.value;S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();thSync();usSync();draw();};")
    insert_after(v, lambda l: l.startswith(" $('zrUCB').onclick=function(e){"),
                 [" $('zrTehB').onclick=function(e){if(this.disabled)return;e.stopPropagation();"
                  "if($('zrTehP').hidden)thOpen();else thClose();};"],
                 'tehsil button')
    insert_after(v, lambda l: l.startswith("  if(!$('zrUCP').hidden&&!e.target.closest('#zrUCP')"),
                 ["  if(!$('zrTehP').hidden&&!e.target.closest('#zrTehP')&&!e.target.closest('#zrTehB'))thClose();"],
                 'tehsil outside close')
    insert_before(v, lambda l: l == " $('zrXlsx').onclick=dlExcel;",
                  [" $('zrScope').addEventListener('click',function(e){var c=e.target.closest('.tl[data-lv]');if(c)clearLv(c.dataset.lv);});",
                   " $('zrGrain').addEventListener('click',function(e){var b=e.target.closest('button[data-g]');if(b)setGrain(b.dataset.g);});"],
                  'trail and grain wiring')

    # ---- TEO payload -------------------------------------------------------
    i, e = dp.payload_span(v.text, 'KPGEO')
    v.require(v.text[e] == ';', 'KPGEO literal is not terminated by ";"')
    v.text = v.text[:e] + ';' + '\r\n' + 'const TEO = ' + payload + v.text[e:]
    v.changes.append('TEO %d chars' % len(payload))

    v.require(v.text.count('const TEO =') == 1, 'TEO injection not unique')
    v.require(v.text.count('id="zrTehB"') == 1, 'tehsil button missing from the HTML')
    v.require(v.text.count('zrTehB') >= 5, 'tehsil button under-wired')
    v.require(v.text.count('function renderTehViz') == 1, 'renderTehViz not defined')
    v.require(v.text.count('return renderTehViz();') == 1, 'renderTehViz not called')
    v.require(v.text.count('function thSync') == 1, 'thSync not unique')
    dp.assert_crlf(v)


def main():
    cfg, vs = dp.load_variants()
    teo = json.load(io.open(srcutil.outp('out', 'kpte.json'), encoding='utf-8'))
    payload = srcutil.dumps(teo)
    for v in vs:
        apply(v, payload)
        srcutil.say('%-42s %+d bytes, %d edits' % (v.rel, v.delta(), len(v.changes)))
    dp.check_identical(cfg, vs)
    srcutil.say('identical group md5: %s' % dp.check_identical(cfg, vs))
    if WRITE:
        dp.write_variants(vs)
        srcutil.say('written')
    else:
        srcutil.say('dry run only (pass --write to save)')


if __name__ == '__main__':
    main()
