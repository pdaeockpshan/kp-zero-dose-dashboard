# -*- coding: utf-8 -*-
"""Front-page map: ADV campaign history + multi-indicator compare.

Edits only index.html (master, CRLF). push_master.py afterwards proves
preview/public are byte-identical and rebuilds the internal variant.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
s = open(P, encoding='utf-8', newline='').read()
N = '\r\n'


def sub(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, (label, n)
    s = s.replace(old, new, 1)


# ---------------------------------------------------------------- A: JS core
start = s.index('function hmData(m){')
end = s.index('function hmGo(d){', start)
assert 'hmCampOpts' in s[start:end] and s[start:end].count('function ') >= 5

NEW_CORE = '''const _hmAdvG={};
function hmAdvDist(ci){if(_hmAdvG[ci])return _hmAdvG[ci];const g={},rows=ADV.r[ci]||[];
 rows.forEach(x=>{if(x[2]==null)return;const d=ADV.ds[ADV.u[x[0]][0]];const t=g[d]||(g[d]={r:0,c:0,u:0});t.c+=x[2]||0;t.r+=x[1]||0;t.u++;});
 _hmAdvG[ci]=g;return g;}
function hmCampName(k){if(/^c[0-9]+$/.test(k)){const c=ADV.c[+k.slice(1)];return c?c.n:k;}return CAMP[k]||k;}
function hmData(m){
 const o={}, sel=Array.isArray(HMCamp[m])?HMCamp[m]:[];
 if(m==='cov'){const ci=sel.filter(k=>/^c[0-9]+$/.test(k)).map(k=>+k.slice(1));if(!ci.length)return o;
  const G={};ci.forEach(i=>Object.entries(hmAdvDist(i)).forEach(([d,t])=>{const g=G[d]||(G[d]={r:0,c:0,u:0});g.c+=t.c;g.r+=t.r;g.u+=t.u;}));
  const nm=ci.length===1?ADV.c[ci[0]].n:ci.length+' campaigns combined';
  Object.entries(G).forEach(([d,g])=>{o[d]={p:g.r?g.c/g.r*100:null,s:`${fmt(g.c)} covered of ${fmt(g.r)} reported \\u00b7 ${nm}`};});}
 else if(m==='dig'){const ks=sel.filter(k=>k==='S'||k==='M');const G={};
  DATA.forEach(r=>{const g=G[r.d]=G[r.d]||{r:0,l:0,u:0};ks.forEach(k=>{if(k==='S'){g.r+=r.rep||0;g.l+=r.ll||0;}else{g.r+=r.rp||0;g.l+=r.lp||0;}});g.u++;});
  Object.entries(G).forEach(([k,g])=>{o[k]={p:g.r?g.l/g.r*100:null,s:`${fmt(g.l)} entered of ${fmt(g.r)} reported \\u00b7 ${g.u} UCs${ks.length>1?' \\u00b7 combined':''}`};});}
 else if(m==='vac'){const set=new Set(sel);const rows=set.size?VAL.filter(r=>set.has(r.cp)):VAL;
  groupV(rows,'d').forEach(x=>{o[x.k]={p:x.p,s:`${fmt(x.vy)} of ${fmt(x.n)} validated children vaccinated \\u00b7 ${fmt(x.vn)} not`};});}
 else {const a=EAGK[HMA]||EAG[0]; if(a)groupE(EPI,'d').forEach(x=>{o[x.k]={p:x['p_'+a.k],s:`${fmt(x[a.k])} doses of ${fmt(eTg(x,a))} ${a.t==='n'?'newborns':'surviving infants'} \\u00b7 ${EPER}`};});}
 return o;
}
function hmCampOpts(){if(HMM==='cov'){const o=[];for(let i=ADV.c.length-1;i>=0;i--){if(!Object.keys(hmAdvDist(i)).length)continue;const c=ADV.c[i];o.push(['c'+i,c.n,String(c.y)]);}return o;}if(HMM==='dig'){const o=[['S',CAMP.S]];if(DATA.some(r=>r.rp!=null))o.push(['M',CAMP.M]);return o;}if(HMM==='vac'){return VCAMP.map(c=>[c.l,c.l]);}return null;}
function hmCampDefault(m){const o=hmCampOpts();if(!o||!o.length)return null;const cur=HMCamp[m];
 if(Array.isArray(cur)&&cur.length&&cur.every(k=>o.some(x=>x[0]===k)))return cur.slice();
 if(m==='cov')return [o[0][0]];if(m==='dig')return ['S'];if(m==='vac')return o.map(x=>x[0]);return [o[0][0]];}
function hmCampLabelText(k,o){if(!Array.isArray(k)||!k.length)return '\\u2013';const m=HMM;
 if(o&&o.length>1&&k.length===o.length)return 'Combined (all '+o.length+')';
 const names=k.map(hmCampName);
 if(names.length>2)return names.length+' campaigns combined';return names.join(' + ');}
function hmCampLabel(){const k=HMCamp[HMM];if(!Array.isArray(k)||!k.length)return '';const o=hmCampOpts()||[];
 if(o.length>1&&k.length===o.length)return 'Combined (all campaigns)';
 const names=k.map(hmCampName);return names.join(' + ');}
function renderHMC(){const w=el('hMCw'),b=el('hMC'),p=el('hMCp'),t=el('hMCt');if(!w||!b||!p||!t)return;
 const o=hmCampOpts();if(!o||!o.length){w.classList.remove('on');return;}
 const cur=hmCampDefault(HMM);HMCamp[HMM]=cur;const set=new Set(cur),multi=o.length>1;
 t.textContent=hmCampLabelText(cur,o);
 let html=multi?'<div class="hmcacts"><button type="button" data-a="all">All (combined)</button><button type="button" data-a="none">Clear</button></div>':'';
 let yr='';o.forEach(x=>{if(x[2]&&x[2]!==yr){html+='<div class="hmcgrp">'+esc(x[2])+'</div>';yr=x[2];}
  html+='<label class="hmcopt"><input type="checkbox" value="'+esc(x[0])+'"'+(set.has(x[0])?' checked':'')+'><span>'+esc(x[1])+'</span></label>';});
 p.innerHTML=html;
 const sync=()=>{let ks=[...p.querySelectorAll('input:checked')].map(i=>i.value);
  if(!ks.length){ks=o.map(x=>x[0]);p.querySelectorAll('input').forEach(i=>i.checked=true);}
  HMCamp[HMM]=ks;t.textContent=hmCampLabelText(ks,o);renderHomeMap();};
 p.querySelectorAll('input').forEach(i=>i.onchange=sync);
 p.querySelectorAll('.hmcacts button').forEach(btn=>btn.onclick=()=>{const all=btn.dataset.a==='all';p.querySelectorAll('input').forEach(i=>i.checked=all);sync();});
 if(!b._wired){b._wired=true;
  b.onclick=e=>{e.stopPropagation();const open=p.hidden;p.hidden=!open;b.setAttribute('aria-expanded',String(!open));};
  p.addEventListener('click',e=>e.stopPropagation());
  document.addEventListener('click',e=>{if(!w.contains(e.target)){p.hidden=true;b.setAttribute('aria-expanded','false');}});}
 w.classList.add('on');}
'''
# the triple-quoted string carries \\u00b7 so the JS gets a literal \u00b7 escape
NEW_CORE = NEW_CORE.replace('\\u00b7', '\\u00b7')
s = s[:start] + NEW_CORE.replace('\n', N) + s[end:]

# ------------------------------------------------- B: compare control markup
old_btn = '</label><button class="hmbtn" id="hMDl"'
new_btn = ('</label><div class="hmcwrap"><button type="button" class="hmcbtn" id="hmCmp" '
           'aria-haspopup="true" aria-expanded="false" title="Tick two or more indicators to see them side by side">'
           '<span id="hmCmpT">Compare</span><svg width="10" height="7" viewBox="0 0 10 7" aria-hidden="true">'
           '<path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
           '</svg></button><div class="hmcpop" id="hmCmpP" hidden></div></div><button class="hmbtn" id="hMDl"')
sub(old_btn, new_btn, 'compare button')

# ------------------------------------------------------ C: hmbody id + grid
sub('<div class="hmbody">', '<div class="hmbody" id="hmBody">', 'hmbody id')

old_tail = '</ol>\r\n   </div>\r\n  </div>\r\n </div>'
new_tail = '</ol>\r\n   </div>\r\n  </div>\r\n  <div class="hmgrid" id="hmGrid" hidden></div>\r\n </div>'
sub(old_tail, new_tail, 'grid container')

# ------------------------------------------------------------- D: map CSS
old_css = '.hmbody{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(240px,1fr);gap:18px;align-items:start}'
new_css = old_css + (N +
 '.hmgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px}' + N +
 '.hmgrid[hidden]{display:none}' + N +
 '.hmcell{border:1px solid var(--color-border-light);border-radius:12px;padding:12px 12px 8px;background:#fff}' + N +
 '.hmchd{font:700 12.5px var(--font-sans);color:#0f172a;line-height:1.3}' + N +
 '.hmchd small{display:block;font-weight:500;font-size:11px;color:var(--color-text-secondary);margin-top:2px}' + N +
 '.hmcell .hmcs svg{width:100%;height:auto;max-height:400px;display:block;margin-top:4px}' + N +
 '.hmcell .hmcs path{stroke:#fff;stroke-width:.9;stroke-linejoin:round}' + N +
 '.hmcell .hmleg{margin:6px 0 0}' + N +
 '.hmcs svg.nolbl .hlbl{display:none}' + N +
 '#hmCmp.hmcbtn{min-width:0}')
sub(old_css, new_css, 'grid css')

old_lbl = '#hMap .hlbl{pointer-events:none;'
new_lbl = '#hMap .hlbl,.hmcell .hlbl{pointer-events:none;'
sub(old_lbl, new_lbl, 'label css scope')

# ------------------------------------------------- E: hmSelInit reset compare
old_sel = "s.onchange=()=>{const v=s.value; if(v.startsWith('epi:'))"
new_sel = "s.onchange=()=>{const v=s.value; HMCmp=[]; if(el('hmCmpT'))el('hmCmpT').textContent='Compare'; if(v.startsWith('epi:'))"
sub(old_sel, new_sel, 'hmSelInit reset')

# -------------------------------------------- F: compare + grid + wrapper
start = s.index('{const _rhm=renderHomeMap; renderHomeMap=function(){')
end = s.index('function cvWrap(', start)

NEW_WRAP = '''let HMCmp=[], _hmOne=null;
function hmApplyKey(k){if(k.indexOf('epi:')===0){HMM='epi';HMA=k.slice(4);}else if(k.indexOf('afp:')===0){HMM='afp';if(el('hMF'))el('hMF').value=k.slice(4);}else HMM=k;}
function hmCmpLabel(){const b=el('hmCmpT');if(b)b.textContent=HMCmp.length>1?HMCmp.length+' indicators':'Compare';}
function hmCmpInit(){const w=el('hmCmp'),p=el('hmCmpP');if(!w||!p)return;
 if(!p._built){p._built=true;
  p.innerHTML='<div class="hmcacts"><button type="button" data-a="none">Clear</button></div>'+HMOPT().map(([g,o])=>'<div class="hmcgrp">'+esc(g)+'</div>'+o.map(([v,l])=>'<label class="hmcopt"><input type="checkbox" value="'+esc(v)+'"><span>'+esc(l)+'</span></label>').join('')).join('');
  p.querySelectorAll('input').forEach(i=>i.onchange=()=>{let ks=[...p.querySelectorAll('input:checked')].map(x=>x.value);
   if(ks.length>6){i.checked=false;ks=[...p.querySelectorAll('input:checked')].map(x=>x.value);toast('Compare up to 6 indicators at once');}
   HMCmp=ks;hmCmpLabel();renderHomeMap();});
  p.querySelector('.hmcacts button').onclick=()=>{p.querySelectorAll('input').forEach(i=>i.checked=false);HMCmp=[];hmCmpLabel();renderHomeMap();};
  p.addEventListener('click',e=>e.stopPropagation());
  w.addEventListener('click',e=>{e.stopPropagation();const open=p.hidden;p.hidden=!open;w.setAttribute('aria-expanded',String(!open));});
  document.addEventListener('click',()=>{if(!p.hidden){p.hidden=true;w.setAttribute('aria-expanded','false');}});}
 p.querySelectorAll('input').forEach(i=>i.checked=HMCmp.indexOf(i.value)>=0);
 hmCmpLabel();}
function hmGridRender(){const grid=el('hmGrid'),body=el('hmBody');if(!grid||!body)return;
 const keys=HMCmp.slice(0,6);if(keys.length<2){grid.hidden=true;grid.innerHTML='';body.style.display='';return;}
 const keep={m:HMM,a:HMA,f:(el('hMF')||{}).value||'n'};
 grid.hidden=false;grid.innerHTML='';body.style.display='none';
 keys.forEach(k=>{hmApplyKey(k);if(_hmOne)_hmOne();hmSelSync();hmLabels();
  const cell=document.createElement('div'),hd=document.createElement('div'),cs=document.createElement('div'),lg=document.createElement('div');
  cell.className='hmcell';hd.className='hmchd';cs.className='hmcs';lg.className='hmleg';
  hd.innerHTML=el('hMTtl').innerHTML;lg.innerHTML=el('hMLeg').innerHTML;
  const svg=el('hMap').cloneNode(true);svg.removeAttribute('id');svg.querySelectorAll('[id]').forEach(n=>n.removeAttribute('id'));svg.classList.remove('hov');svg.querySelectorAll('.hl').forEach(n=>n.classList.remove('hl'));
  cs.appendChild(svg);cell.appendChild(hd);cell.appendChild(cs);cell.appendChild(lg);grid.appendChild(cell);});
 HMM=keep.m;HMA=keep.a;if(el('hMF'))el('hMF').value=keep.f;
 if(_hmOne)_hmOne();hmSelSync();hmLabels();}
{const _rhm=renderHomeMap;
 _hmOne=()=>{if(HMNEW[HMM]){const g0=el('hMap').querySelector('#hMk');if(g0)g0.remove();try{el('hMAw').classList.remove('on');el('hMFw').classList.remove('on');}catch(e){}HMNEW[HMM]();}else _rhm();};
 renderHomeMap=function(){if(!el('hMap'))return;hmSelInit();renderHMC();hmCmpInit();
  if(HMCmp.length>1){hmGridRender();return;}
  const g=el('hmGrid');if(g){g.hidden=true;g.innerHTML='';}
  const bd=el('hmBody');if(bd)bd.style.display='';
  _hmOne();hmSelSync();hmLabels();};}
'''
s = s[:start] + NEW_WRAP.replace('\n', N) + s[end:]

# ---------------------------------------------------- G: section hint text
old_hint = 'hover for values \u00b7 click a district to open its details \u00b7 download the map as an image for slides'
new_hint = 'use Compare for side-by-side maps \u00b7 hover for values \u00b7 click a district to open its details \u00b7 download the map as an image for slides'
sub(old_hint, new_hint, 'section hint')

# ------------------------------------------------------------ integrity
assert '\n' not in s.replace('\r\n', '')
assert s.count('\r\n') > 5000
open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched', P, len(s), 'bytes (was', os.path.getsize(P), ')')
print('OK patch_hm_history_1211')
