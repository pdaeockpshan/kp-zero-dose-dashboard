# -*- coding: utf-8 -*-
"""Clear must clear the map campaign picker; >1 selected campaign = one map per campaign."""
import os
P = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
s = open(P, encoding='utf-8', newline='').read()
orig_bytes = len(s.encode('utf-8'))

def sub(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, (label, n)
    s = s.replace(old, new)
    print('ok', label)

# 1) Keep an intentional empty selection (Clear) and default validation to the newest round.
sub(" if(Array.isArray(cur)&&cur.length&&cur.every(k=>o.some(x=>x[0]===k)))return cur.slice();",
    " if(Array.isArray(cur)&&cur.every(k=>o.some(x=>x[0]===k)))return cur.slice();",
    'default keeps empty selection')
sub("if(m==='cov')return [o[0][0]];if(m==='dig')return ['S'];if(m==='vac')return o.map(x=>x[0]);return [o[0][0]];}",
    "if(m==='cov')return [o[0][0]];if(m==='dig')return ['S'];if(m==='vac')return [o[o.length-1][0]];return [o[0][0]];}",
    'vac default = newest campaign')

# 2) Chip text vs map title: chip counts selections, map title stays honest about combining.
old_lbl = (
"function hmCampLabelText(k,o){if(!Array.isArray(k)||!k.length)return '\\u2013';const m=HMM;\r\n"
" if(o&&o.length>1&&k.length===o.length)return 'Combined (all '+o.length+')';\r\n"
" const names=k.map(hmCampName);\r\n"
" if(names.length>2)return names.length+' campaigns combined';return names.join(' + ');}\r\n"
"function hmCampLabel(){const k=HMCamp[HMM];if(!Array.isArray(k)||!k.length)return '';const o=hmCampOpts()||[];\r\n"
" if(o.length>1&&k.length===o.length)return 'Combined (all campaigns)';\r\n"
" const names=k.map(hmCampName);return names.join(' + ');}")
new_lbl = (
"function hmCampLabelText(k,o){if(!Array.isArray(k)||!k.length)return 'None selected';const m=HMM;\r\n"
" if(o&&o.length>1&&k.length===o.length)return 'All campaigns';\r\n"
" const names=k.map(hmCampName);\r\n"
" if(names.length>2)return names.length+' campaigns';return names.join(' + ');}\r\n"
"function hmCampLabel(){const k=HMCamp[HMM];if(!Array.isArray(k)||!k.length)return '';const o=hmCampOpts()||[];\r\n"
" if(o.length>1&&k.length===o.length)return 'All campaigns (combined)';\r\n"
" const names=k.map(hmCampName);return names.length>2?names.length+' campaigns (combined)':names.join(' + ');}")
sub(old_lbl, new_lbl, 'label text semantics')

# 3) All button label and true Clear (no auto re-select).
sub('<button type="button" data-a="all">All (combined)</button>',
    '<button type="button" data-a="all">All campaigns</button>',
    'all button label')
old_sync = (
" const sync=()=>{let ks=[...p.querySelectorAll('input:checked')].map(i=>i.value);\r\n"
"  if(!ks.length){ks=o.map(x=>x[0]);p.querySelectorAll('input').forEach(i=>i.checked=true);}\r\n"
"  HMCamp[HMM]=ks;t.textContent=hmCampLabelText(ks,o);renderHomeMap();};")
new_sync = (
" const sync=()=>{const ks=[...p.querySelectorAll('input:checked')].map(i=>i.value);\r\n"
"  HMCamp[HMM]=ks;t.textContent=hmCampLabelText(ks,o);renderHomeMap();};")
sub(old_sync, new_sync, 'clear stays clear')

# 4) Empty selections report no data instead of falling back to everything.
sub("else if(m==='dig'){const ks=sel.filter(k=>k==='S'||k==='M');const G={};",
    "else if(m==='dig'){const ks=sel.filter(k=>k==='S'||k==='M');if(!ks.length)return o;const G={};",
    'dig empty guard')
sub("else if(m==='vac'){const set=new Set(sel);const rows=set.size?VAL.filter(r=>set.has(r.cp)):VAL;",
    "else if(m==='vac'){const set=new Set(sel);if(!set.size)return o;const rows=VAL.filter(r=>set.has(r.cp));",
    'vac empty guard')

# 5) One map per selected campaign, same card grid as the indicator compare.
new_fn = (
"function hmCampGrid(){const o=hmCampOpts(),ks=HMCamp[HMM];return !!(o&&o.length>1&&Array.isArray(ks)&&ks.length>1&&HMCmp.length<2);}\r\n"
"function hmCampGridRender(){const grid=el('hmGrid'),body=el('hmBody');if(!grid||!body)return;\r\n"
" const keys=HMCamp[HMM].slice();\r\n"
" const keep={m:HMM,a:HMA,f:(el('hMF')||{}).value||'n'};\r\n"
" grid.hidden=false;grid.innerHTML='';body.style.display='none';\r\n"
" keys.forEach(k=>{HMCamp[HMM]=[k];if(_hmOne)_hmOne();hmSelSync();hmLabels();\r\n"
"  const cell=document.createElement('div'),hd=document.createElement('div'),cs=document.createElement('div'),lg=document.createElement('div');\r\n"
"  cell.className='hmcell';hd.className='hmchd';cs.className='hmcs';lg.className='hmleg';\r\n"
"  hd.innerHTML=el('hMTtl').innerHTML;lg.innerHTML=el('hMLeg').innerHTML;\r\n"
"  const svg=el('hMap').cloneNode(true);svg.removeAttribute('id');svg.querySelectorAll('[id]').forEach(n=>n.removeAttribute('id'));svg.classList.remove('hov');svg.querySelectorAll('.hl').forEach(n=>n.classList.remove('hl'));\r\n"
"  cs.appendChild(svg);cell.appendChild(hd);cell.appendChild(cs);cell.appendChild(lg);grid.appendChild(cell);});\r\n"
" HMM=keep.m;HMA=keep.a;if(el('hMF'))el('hMF').value=keep.f;HMCamp[HMM]=keys;\r\n"
" renderHMC();if(_hmOne)_hmOne();hmSelSync();hmLabels();}\r\n"
"{const _rhm=renderHomeMap;")
sub("{const _rhm=renderHomeMap;", new_fn, 'campaign grid functions')

# 6) Route the home render through the campaign grid.
sub("  if(HMCmp.length>1){hmGridRender();return;}",
    "  if(HMCmp.length>1){hmGridRender();return;}\r\n  if(hmCampGrid()){hmCampGridRender();return;}",
    'wrapper routes campaign grid')

assert '\n' not in s.replace('\r\n', ''), 'bare LF introduced'
assert s.count('\r\n') > 5000, s.count('\r\n')
open(P, 'w', encoding='utf-8', newline='').write(s)
print('written', orig_bytes, '->', len(s.encode('utf-8')), 'bytes')
