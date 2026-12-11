# -*- coding: utf-8 -*-
"""Campaign picker: rebuild the checklist only when the roster changes, so ticking keeps scroll."""
P = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
s = open(P, encoding='utf-8', newline='').read()
orig = len(s.encode('utf-8'))

old = (
" let html=multi?'<div class=\"hmcacts\"><button type=\"button\" data-a=\"all\">All campaigns</button><button type=\"button\" data-a=\"none\">Clear</button></div>':'';\r\n"
" let yr='';o.forEach(x=>{if(x[2]&&x[2]!==yr){html+='<div class=\"hmcgrp\">'+esc(x[2])+'</div>';yr=x[2];}\r\n"
"  html+='<label class=\"hmcopt\"><input type=\"checkbox\" value=\"'+esc(x[0])+'\"'+(set.has(x[0])?' checked':'')+'><span>'+esc(x[1])+'</span></label>';});\r\n"
" p.innerHTML=html;\r\n"
" const sync=()=>{const ks=[...p.querySelectorAll('input:checked')].map(i=>i.value);\r\n"
"  HMCamp[HMM]=ks;t.textContent=hmCampLabelText(ks,o);renderHomeMap();};\r\n"
" p.querySelectorAll('input').forEach(i=>i.onchange=sync);\r\n"
" p.querySelectorAll('.hmcacts button').forEach(btn=>btn.onclick=()=>{const all=btn.dataset.a==='all';p.querySelectorAll('input').forEach(i=>i.checked=all);sync();});")
new = (
" const key=HMM+'|'+o.map(x=>x[0]+':'+x[1]).join('|');\r\n"
" if(p._key!==key){p._key=key;\r\n"
"  let html=multi?'<div class=\"hmcacts\"><button type=\"button\" data-a=\"all\">All campaigns</button><button type=\"button\" data-a=\"none\">Clear</button></div>':'';\r\n"
"  let yr='';o.forEach(x=>{if(x[2]&&x[2]!==yr){html+='<div class=\"hmcgrp\">'+esc(x[2])+'</div>';yr=x[2];}\r\n"
"   html+='<label class=\"hmcopt\"><input type=\"checkbox\" value=\"'+esc(x[0])+'\"'+(set.has(x[0])?' checked':'')+'><span>'+esc(x[1])+'</span></label>';});\r\n"
"  p.innerHTML=html;\r\n"
"  const sync=()=>{const ks=[...p.querySelectorAll('input:checked')].map(i=>i.value);\r\n"
"   HMCamp[HMM]=ks;t.textContent=hmCampLabelText(ks,o);renderHomeMap();};\r\n"
"  p.querySelectorAll('input').forEach(i=>i.onchange=sync);\r\n"
"  p.querySelectorAll('.hmcacts button').forEach(btn=>btn.onclick=()=>{const all=btn.dataset.a==='all';p.querySelectorAll('input').forEach(i=>i.checked=all);sync();});\r\n"
" } else {p.querySelectorAll('input').forEach(i=>{i.checked=set.has(i.value);});}")
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)

assert '\n' not in s.replace('\r\n', ''), 'bare LF introduced'
assert s.count('\r\n') > 5000
open(P, 'w', encoding='utf-8', newline='').write(s)
print('written', orig, '->', len(s.encode('utf-8')), 'bytes')
