import re, sys, hashlib
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
P = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
raw = open(P, encoding='utf-8', newline='').read()
assert raw.count('\r\n') == raw.count('\n'), 'CRLF mismatch in source'
assert '\r' not in raw.replace('\r\n', ''), 'lone CR in source'
s = raw.replace('\r\n', '\n')
assert 'DESIG12-PATCH' not in s, 'already patched'
print('source bytes', len(raw), 'md5', hashlib.md5(raw.encode('utf-8')).hexdigest())

PIN = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s7-5.2 7-12a7 7 0 1 0-14 0c0 6.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>'
T12 = 'Filter to the 12 designated districts: D.I. Khan, Tank, Wazir-S Lower, Wazir-S Upper, Bannu, Lakki Marwat, Wazir-N, Kurram, Orakzai, Bajaur, Peshawar and Khyber'
def B(idv, title):
    return '<button type="button" class="btn desig12" id="%s" aria-pressed="false" title="%s">%s12 designated districts</button>' % (idv, title, PIN)

FAILS = []
def R(old, new, count=1):
    global s
    c = s.count(old)
    if c != count:
        FAILS.append('count=%d (expected %d): %r' % (c, count, old[:200]))
        return
    s = s.replace(old, new)

# ---------------- special: NEPDV label ternaries inside renderNEP ----------------
assert s.count('(NEPDV?') == 15, 'NEPDV pattern count'
s = s.replace('(NEPDV?', '((NEPDV||NEP12)?')

# ================= 1. CSS =================
R('button.btn.pri{background:var(--color-primary);border-color:var(--color-primary);color:var(--color-text-on-primary)}',
  'button.btn.pri{background:var(--color-primary);border-color:var(--color-primary);color:var(--color-text-on-primary)}\n'
  'button.btn.desig12{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;font-weight:600;border-color:var(--color-primary);color:var(--color-primary)}\n'
  'button.btn.desig12:hover{background:var(--color-primary-bg)}\n'
  'button.btn.desig12.on,button.btn.desig12.on:hover{background:var(--color-primary);border-color:var(--color-primary);color:var(--color-text-on-primary)}')

# ================= 2. topbar button =================
R('  <label>Division<select id="fDiv"></select></label>\n',
  '  <label>Division<select id="fDiv"></select></label>\n  ' + B('fDesig12B', T12) + '\n')

# ================= 3. global helpers =================
R('const uniq=a=>[...new Set(a)].sort();\n// ---------- district multi-select ----------',
  'const uniq=a=>[...new Set(a)].sort();\n'
  '/* DESIG12-PATCH */\n'
  "const DESIG12=['DIKHAN','TANK','WAZIR-S Lower','WAZIR-S Upper','BANNU','LAKKIMRWT','WAZIR-N','KURRAM','ORAKZAI','BAJOUR','PESHAWAR','KHYBER'];\n"
  "const desigNorm=s=>String(s==null?'':s).toUpperCase().replace(/[^A-Z0-9]/g,'');\n"
  "const desigKey=d=>{const n=desigNorm(d);const X={DERAISMAILKHAN:'DIKHAN',BAJAUR:'BAJOUR',LAKKIMARWAT:'LAKKIMRWT',KURRUM:'KURRAM',WAZIRNORTH:'WAZIR-N',NORTHWAZIRISTAN:'WAZIR-N',KURRAMLOWERANDCENTRAL:'KURRAM',KURRAMUPPER:'KURRAM',KURRAMLOWERCENTRALANDUPPER:'KURRAM',SWWAZIRBELT:'WAZIR-S Upper',SWMEHSUDBELT:'WAZIR-S Lower'};return X[n]||d;};\n"
  'const DESIG12N=new Set(DESIG12.map(desigNorm));\n'
  'const isDesig=d=>DESIG12N.has(desigNorm(desigKey(d)));\n'
  "const dsDesigOpts=()=>[...fDist.options].filter(o=>o.value&&!o.hasAttribute('data-syn'));\n"
  'const dsDesigCount=()=>dsDesigOpts().filter(o=>isDesig(o.value)).length;\n'
  'function dsIsDesig(){const n=dsDesigCount();if(!(DSEL&&n&&DSEL.size===n))return false;const av=new Set(dsDesigOpts().map(o=>o.value));for(const d of DSEL){if(!isDesig(d)||!av.has(d))return false;}return true;}\n'
  "const dsDesigLabel=()=>dsDesigCount()===12?'12 designated districts':dsDesigCount()+' designated districts';\n"
  "function desig12Sync(){const b=el('fDesig12B');if(!b)return;const on=dsIsDesig();b.classList.toggle('on',on);b.setAttribute('aria-pressed',on?'true':'false');}\n"
  'function desig12Apply(){const on=dsIsDesig();DVSEL=null;fDiv.value=\'\';DSNIL=false;\n'
  ' if(on){DSEL=null;DSMV=\'\';fDist.value=\'\';fTeh.value=\'\';UCSEL=null;fUC.value=\'\';\n'
  '  DSLOCK=true;try{cascade();}finally{DSLOCK=false;}render();return;}\n'
  ' fDist.value=\'\';fTeh.value=\'\';UCSEL=null;fUC.value=\'\';\n'
  ' DSLOCK=true;try{cascade();}finally{DSLOCK=false;}\n'
  ' const list=dsDesigOpts().filter(o=>isDesig(o.value)).map(o=>o.value);\n'
  ' if(list.length){DSEL=new Set(list);DSMV=dsKey(DSEL);DSLOCK=true;try{cascade();}finally{DSLOCK=false;}}\n'
  ' render();}\n'
  '// ---------- district multi-select ----------')

# ================= 4. dLbl / dsBtn / dsList / cascade =================
R("const dLbl=()=>DSEL?dsCnt()+' districts':(fDist.value?fDist.value+' district':'');",
  "const dLbl=()=>DSEL?(dsIsDesig()?dsDesigLabel():dsCnt()+' districts'):(fDist.value?fDist.value+' district':'');")

R(" t.textContent=DSEL?dsCnt()+' districts':(fDist.value||'All districts');",
  " t.textContent=DSEL?(dsIsDesig()?dsDesigLabel():dsCnt()+' districts'):(fDist.value||'All districts');")

R(" t.title=ti; if(b)b.title=ti;}\nfunction dsList(){",
  " t.title=ti; if(b)b.title=ti; desig12Sync();}\nfunction dsList(){")

R(" p.innerHTML='<div class=\"hmcacts\"><button type=\"button\" data-a=\"all\">All '+opts.length+'</button><button type=\"button\" data-a=\"none\">Clear</button></div>'",
  " p.innerHTML='<div class=\"hmcacts\"><button type=\"button\" data-a=\"all\">All '+opts.length+'</button><button type=\"button\" data-a=\"none\">Clear</button><button type=\"button\" data-desig=\"1\">12 designated</button></div>'")

R(" p.onclick=e=>{const b=e.target.closest('button[data-a],button[data-crit]'); if(!b)return;\n"
  "  const boxes=[...p.querySelectorAll('input[type=checkbox]')];\n",
  " p.onclick=e=>{const b=e.target.closest('button[data-a],button[data-crit],button[data-desig]'); if(!b)return;\n"
  "  const boxes=[...p.querySelectorAll('input[type=checkbox]')];\n"
  "  if(b.dataset.desig){DSNIL=false;boxes.forEach(x=>x.checked=isDesig(x.value));dsApply(false);dsClose();return;}\n")

R(" if(DSEL){const o=document.createElement('option'); o.value=DSMV; o.setAttribute('data-syn','1'); o.textContent=dsCnt()+' districts selected'; fDist.appendChild(o); fDist.value=DSMV;}",
  " if(DSEL){const o=document.createElement('option'); o.value=DSMV; o.setAttribute('data-syn','1'); o.textContent=(dsIsDesig()?dsDesigLabel():dsCnt()+' districts selected'); fDist.appendChild(o); fDist.value=DSMV;}")

R("el('fDistB').onclick=e=>{e.stopPropagation(); if(el('fDistP').hidden)dsOpen(); else dsClose();};",
  "el('fDistB').onclick=e=>{e.stopPropagation(); if(el('fDistP').hidden)dsOpen(); else dsClose();};\nel('fDesig12B').onclick=()=>desig12Apply();")

# ================= 5. SYN-PATCH hzBar =================
R("bar.innerHTML='<span class=\"hzbl\">Scope</span><button type=\"button\" class=\"hmcbtn synmsb hzbd\" style=\"min-width:150px\"><span></span>'+CARET+'</button><button type=\"button\" class=\"hmcbtn synmsb hzbs\" style=\"min-width:150px\"><span></span>'+CARET+'</button><button type=\"button\" class=\"btn hzbr\">'+X+'Reset page filters</button><span class=\"hzbn\"></span>';",
  "bar.innerHTML='<span class=\"hzbl\">Scope</span><button type=\"button\" class=\"hmcbtn synmsb hzbd\" style=\"min-width:150px\"><span></span>'+CARET+'</button><button type=\"button\" class=\"hmcbtn synmsb hzbs\" style=\"min-width:150px\"><span></span>'+CARET+'</button><button type=\"button\" class=\"btn desig12 hzbd12\" aria-pressed=\"false\">" + PIN + "12 designated districts</button><button type=\"button\" class=\"btn hzbr\">'+X+'Reset page filters</button><span class=\"hzbn\"></span>';")

R("  bar.querySelector('.hzbr').onclick=()=>{DVSEL=null;fDiv.value='';DSEL=null;DSMV='';fDist.value='';fTeh.value='';UCSEL=null;fUC.value='';SYNCP.hz=null;",
  "  bar.querySelector('.hzbd12').onclick=()=>{desig12Apply();};\n  bar.querySelector('.hzbr').onclick=()=>{DVSEL=null;fDiv.value='';DSEL=null;DSMV='';fDist.value='';fTeh.value='';UCSEL=null;fUC.value='';SYNCP.hz=null;")

R(" bs.querySelector('span').textContent=DSEL?dsCnt()+' district'+(dsCnt()===1?'':'s')+' selected':(fDist.value?'District: '+fDist.value:'District: all');",
  " bs.querySelector('span').textContent=DSEL?(dsIsDesig()?dsDesigLabel():dsCnt()+' district'+(dsCnt()===1?'':'s')+' selected'):(fDist.value?'District: '+fDist.value:'District: all');")

R(" bar.querySelector('.hzbn').textContent=geoOn()?'The overview line and the tables follow these picks.':'Pick a division or district to narrow this page.';",
  " bar.querySelector('.hzbn').textContent=geoOn()?'The overview line and the tables follow these picks.':'Pick a division or district to narrow this page.';\n"
  " const d12b=bar.querySelector('.hzbd12');if(d12b){d12b.classList.toggle('on',dsIsDesig());d12b.setAttribute('aria-pressed',dsIsDesig()?'true':'false');}")

# ================= 6. zreg =================
R(' <div class="zrf"><label for="zrDiv"><i class="zrstep">1</i>Division</label><select id="zrDiv"></select></div>\n',
  ' <div class="zrf"><label for="zrDiv"><i class="zrstep">1</i>Division</label><select id="zrDiv"></select></div>\n'
  ' <div class="zrf"><label>Preset</label>' + B('zrDesigB', T12) + '</div>\n')

R("var S={div:'',dist:new Set(),teh:new Set(),ucs:new Set(),year:'',camp:'',deckCamp:'',vcam:new Set(),grain:'d'};",
  "var S={div:'',desig:false,dist:new Set(),teh:new Set(),ucs:new Set(),year:'',camp:'',deckCamp:'',vcam:new Set(),grain:'d'};")

R(" S={div:'',dist:new Set(),teh:new Set(),ucs:new Set(),year:'',camp:'',deckCamp:'',vcam:new Set(),grain:'d'};",
  " S={div:'',desig:false,dist:new Set(),teh:new Set(),ucs:new Set(),year:'',camp:'',deckCamp:'',vcam:new Set(),grain:'d'};")

R("function districtList(){return DISTS.filter(function(d){return !S.div||DIST[d]===S.div;});}",
  "function districtList(){return DISTS.filter(function(d){return !S.div||DIST[d]===S.div;});}\n"
  "function zrDesigSync(){var b=$('zrDesigB');if(b){b.classList.toggle('on',!!S.desig);b.setAttribute('aria-pressed',S.desig?'true':'false');}}\n"
  "function zrDesigToggle(){\n"
  " if(S.desig){S.desig=false;S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();thSync();usSync();dsBtn();draw();return;}\n"
  " S.div='';if($('zrDiv'))$('zrDiv').value='';S.desig=true;\n"
  " S.dist=new Set(DISTS.filter(isDesig));S.teh=new Set();S.ucs=new Set();\n"
  " refillDistricts();thSync();usSync();dsBtn();draw();}")

R(" t.textContent=!n?'All districts':n===1?dn([...S.dist][0]):n+' districts';\n"
  " b.title=n?('Selected: '+[...S.dist].map(dn).join(', ')):'Filter by district \\u2014 pick one or many';\n}",
  " t.textContent=S.desig?'12 designated districts':!n?'All districts':n===1?dn([...S.dist][0]):n+' districts';\n"
  " b.title=n?('Selected: '+[...S.dist].map(dn).join(', ')):'Filter by district \\u2014 pick one or many';\n"
  " zrDesigSync();\n}")

R(" S.dist=new Set(sel);\n if(!sel.length){S.ucs=new Set();S.teh=new Set();}",
  " S.dist=new Set(sel);S.desig=false;\n if(!sel.length){S.ucs=new Set();S.teh=new Set();}")

R(" p.push(S.div?divLabel(S.div)+' division':'All KP');\n"
  " if(S.dist.size===1)p.push(dn([...S.dist][0])+' district');\n"
  " else if(S.dist.size>1)p.push(S.dist.size+' districts');",
  " if(S.desig)p.push('12 designated districts');\n"
  " else{\n"
  " p.push(S.div?divLabel(S.div)+' division':'All KP');\n"
  " if(S.dist.size===1)p.push(dn([...S.dist][0])+' district');\n"
  " else if(S.dist.size>1)p.push(S.dist.size+' districts');\n"
  " }")

R(" if(lv==='div'){S.div='';$('zrDiv').value='';S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();}\n"
  " else if(lv==='dist'){S.dist=new Set();S.teh=new Set();S.ucs=new Set();}",
  " if(lv==='div'){S.div='';S.desig=false;$('zrDiv').value='';S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();}\n"
  " else if(lv==='dist'){S.desig=false;S.dist=new Set();S.teh=new Set();S.ucs=new Set();}")

R("function distScopeTxt(){var l=distList();if(l.length>3)return l.length+' districts';var n=l.map(dn);",
  "function distScopeTxt(){if(S.desig)return '12 designated districts';var l=distList();if(l.length>3)return l.length+' districts';var n=l.map(dn);")

R("function distSlug(){var l=distList();return l.length<=3?l.map(dn).join('_'):l.length+'districts';}",
  "function distSlug(){if(S.desig)return '12_designated_districts';var l=distList();return l.length<=3?l.map(dn).join('_'):l.length+'districts';}")

R(" $('zrDiv').onchange=function(){S.div=this.value;S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();thSync();usSync();draw();};",
  " $('zrDiv').onchange=function(){S.desig=false;S.div=this.value;S.dist=new Set();S.teh=new Set();S.ucs=new Set();refillDistricts();thSync();usSync();draw();};")

R(" $('zrReset').onclick=resetAll;",
  " $('zrReset').onclick=resetAll;\n $('zrDesigB').onclick=zrDesigToggle;")

# ================= 7. cind =================
R('<label class="cinf">Division<select id="cinDiv" aria-label="Division"></select></label>',
  B('cinDesigB', T12) + '<label class="cinf">Division<select id="cinDiv" aria-label="Division"></select></label>')

R("const CINS={one:0,msel:null,lvl:'d',div:'',dist:'',ucs:[]};",
  "const CINS={one:0,msel:null,lvl:'d',div:'',dist:'',ucs:[],desig:false};")

R(" dd.value=CINS.dist||'';\n cinUSync();\n}",
  " dd.value=CINS.dist||'';\n"
  " const d12b=el('cinDesigB');if(d12b){d12b.classList.toggle('on',!!CINS.desig);d12b.setAttribute('aria-pressed',CINS.desig?'true':'false');}\n"
  " if(CINS.desig){dv.value='';dd.value='';}\n"
  " dv.disabled=!!CINS.desig;dd.disabled=!!CINS.desig;\n"
  " cinUSync();\n}")

R(" if(CINS.div)p.push(sitDv(CINS.div)+' division');\n if(CINS.dist)p.push(CINS.dist+(CINS.div?'':' district'));",
  " if(CINS.desig)p.push('12 designated districts');\n else{\n if(CINS.div)p.push(sitDv(CINS.div)+' division');\n if(CINS.dist)p.push(CINS.dist+(CINS.div?'':' district'));\n }")

R("const inScope=r=>(!CINS.div||cinDivOf(r.d)===CINS.div)&&(!CINS.dist||r.d===CINS.dist)&&(!CINS.ucs.length||CINS.ucs.indexOf(r.c)>=0);",
  "const inScope=r=>(!CINS.desig||isDesig(r.d))&&(!CINS.div||cinDivOf(r.d)===CINS.div)&&(!CINS.dist||r.d===CINS.dist)&&(!CINS.ucs.length||CINS.ucs.indexOf(r.c)>=0);")

R(" if(cinDv)cinDv.onchange=()=>{CINS.div=cinDv.value;CINS.dist='';CINS.ucs=[];cinDraw();};\n"
  " if(cinDs)cinDs.onchange=()=>{CINS.dist=cinDs.value;CINS.ucs=[];cinDraw();};\n"
  " const cinRs=el('cinRst');\n"
  " if(cinRs)cinRs.onclick=()=>{CINS.one=0;CINS.msel=null;CINS.lvl='d';CINS.div='';CINS.dist='';CINS.ucs=[];cinDraw();};",
  " if(cinDv)cinDv.onchange=()=>{CINS.desig=false;CINS.div=cinDv.value;CINS.dist='';CINS.ucs=[];cinDraw();};\n"
  " if(cinDs)cinDs.onchange=()=>{CINS.desig=false;CINS.dist=cinDs.value;CINS.ucs=[];cinDraw();};\n"
  " const cinD12=el('cinDesigB');\n"
  " if(cinD12)cinD12.onclick=()=>{CINS.desig=!CINS.desig;CINS.div='';CINS.dist='';CINS.ucs=[];cinDraw();};\n"
  " const cinRs=el('cinRst');\n"
  " if(cinRs)cinRs.onclick=()=>{CINS.one=0;CINS.msel=null;CINS.lvl='d';CINS.desig=false;CINS.div='';CINS.dist='';CINS.ucs=[];cinDraw();};")

# ================= 8. cday =================
R(' <span id="cdDayWrap"><span class="lbl">Day</span><select id="cdDay" aria-label="Campaign day whose share of the target to compare with"></select></span>\n',
  ' <span id="cdDayWrap"><span class="lbl">Day</span><select id="cdDay" aria-label="Campaign day whose share of the target to compare with"></select></span>\n'
  ' ' + B('cdDesigB', T12) + '\n')

R("const CDY={camp:'DEC-26-1',div:new Set(),dist:new Set(),teh:new Set(),uc:new Set(),mod:'all',rkD:'cov',rkU:'mi',dayBasis:(CDLIVE.day||1)};",
  "const CDY={camp:'DEC-26-1',desig:false,div:new Set(),dist:new Set(),teh:new Set(),uc:new Set(),mod:'all',rkD:'cov',rkU:'mi',dayBasis:(CDLIVE.day||1)};")

R("function cdInD(o){\n if(CDY.div.size&&!CDY.div.has(o.dv))return false;",
  "function cdInD(o){\n if(CDY.desig&&!isDesig(o.d))return false;\n if(CDY.div.size&&!CDY.div.has(o.dv))return false;")

R(" bits.push(base+(base===1?' district':' districts'));",
  " bits.push(CDY.desig?'12 designated districts':base+(base===1?' district':' districts'));")

R(" if(bd)lab(bd,CDY.dist.size?CDY.dist.size+' of '+cdDistBase().length:'All districts');",
  " if(bd)lab(bd,CDY.desig?'12 designated districts':CDY.dist.size?CDY.dist.size+' of '+cdDistBase().length:'All districts');")

R(" if(bu)lab(bu,CDY.uc.size?CDY.uc.size+' selected':'All UCs');",
  " if(bu)lab(bu,CDY.uc.size?CDY.uc.size+' selected':'All UCs');\n"
  " const b12=el('cdDesigB');if(b12){b12.classList.toggle('on',!!CDY.desig);b12.setAttribute('aria-pressed',CDY.desig?'true':'false');}")

R("  const S=s.length===items.length?new Set():new Set(s);\n  if(isV){",
  "  const S=s.length===items.length?new Set():new Set(s);\n  CDY.desig=false;\n  if(isV){")

R("CDY.div.clear();CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();if(CDY.camp!=='DEC-26-1')CDY.mod='all';",
  "CDY.desig=false;CDY.div.clear();CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();if(CDY.camp!=='DEC-26-1')CDY.mod='all';")

R(" on('cdDivB','onclick',()=>cdPickDialog('v'));",
  " on('cdDivB','onclick',()=>cdPickDialog('v'));\n"
  " on('cdDesigB','onclick',()=>{CDY.desig=!CDY.desig;if(CDY.desig){CDY.div.clear();CDY.dist=new Set(cdDistBase().filter(o=>isDesig(o.d)).map(o=>o.d));}else CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();cdFillDiv();cdPaintBtns();renderCDay();});")

R("CDY.div.clear();CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();CDY.mod='all';CDY.dayBasis=(CDLIVE.day||1);",
  "CDY.desig=false;CDY.div.clear();CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();CDY.mod='all';CDY.dayBasis=(CDLIVE.day||1);")

# ================= 9. mdep =================
R('<span class="erdaybar" id="mdpDays"></span><span class="cnt">Division</span>',
  '<span class="erdaybar" id="mdpDays"></span>' + B('mdpDesigB', T12) + '<span class="cnt">Division</span>')

R("let MDPS=new Set(); // district filter, empty = every district in scope",
  "let MDPS=new Set(); // district filter, empty = every district in scope\n"
  "function mdpDesigOn(){if(!MDPS.size)return false;const all=mdpScope().filter(o=>isDesig(o.n)).map(o=>o.n);if(!all.length||MDPS.size!==all.length)return false;return all.every(n=>MDPS.has(n));}\n"
  "function mdpDesigSync(){const b=el('mdpDesigB');if(b){const on=mdpDesigOn();b.classList.toggle('on',on);b.setAttribute('aria-pressed',on?'true':'false');}}")

R("function mdpLbl(R){const dv=mdpVal('mdpDiv');\n if(MDPS.size===1)return 'district '+esc(DNAME([...MDPS][0]));",
  "function mdpLbl(R){const dv=mdpVal('mdpDiv');\n if(mdpDesigOn())return '12 designated districts';\n if(MDPS.size===1)return 'district '+esc(DNAME([...MDPS][0]));")

R(" b.firstChild.textContent=!MDPS.size?('All districts ('+base.length+')'):MDPS.size===1?DNAME([...MDPS][0]):MDPS.size+' of '+base.length+' districts';\n"
  " b.title=!MDPS.size?'Filter by district \\u2014 pick one or many':('Selected: '+[...MDPS].map(n=>DNAME(n)).join('; '));",
  " b.firstChild.textContent=mdpDesigOn()?'12 designated districts':!MDPS.size?('All districts ('+base.length+')'):MDPS.size===1?DNAME([...MDPS][0]):MDPS.size+' of '+base.length+' districts';\n"
  " b.title=!MDPS.size?'Filter by district \\u2014 pick one or many':('Selected: '+[...MDPS].map(n=>DNAME(n)).join('; '));\n"
  " mdpDesigSync();")

R(" on('mdpDiv','onchange',()=>{mdpFillScope();renderMDEP();renderMDPBar();});",
  " on('mdpDiv','onchange',()=>{if(mdpDesigOn())MDPS=new Set();mdpFillScope();renderMDEP();renderMDPBar();});\n"
  " on('mdpDesigB','onclick',()=>{if(mdpDesigOn()){MDPS=new Set();}else{el('mdpDiv').value='';MDPS=new Set(mdpScope().filter(o=>isDesig(o.n)).map(o=>o.n));}mdpFillScope();renderMDEP();renderMDPBar();});")

# ================= 10. eov EPI download =================
R("let EXY=2026,EXG='d',EXDIV='',EXDIST='',EXPER=new Set(['YTD']);",
  "let EXY=2026,EXG='d',EXDIV='',EXDIST='',EXDESIG=false,EXPER=new Set(['YTD']);")

R("const exDivOK=r=>!EXDIV||r.dv===EXDIV;\nconst exDistOK=r=>!EXDIST||r.ed===EXDIST;",
  "const exDivOK=r=>EXDESIG?isDesig(r.ed):(!EXDIV||r.dv===EXDIV);\nconst exDistOK=r=>EXDESIG?true:(!EXDIST||r.ed===EXDIST);")

R("const exScope=()=>EXDIST||EXDIV||'All_districts';",
  "const exScope=()=>EXDESIG?'12_designated_districts':(EXDIST||EXDIV||'All_districts');")

R('<div class="nbar" style="margin:6px 0"><button class="btn" id="exAll">All months</button>',
  '<div class="nbar" style="margin:6px 0">' + B('exDesigB', T12) + '<button class="btn" id="exAll">All months</button>')

R(" ds.value=EXDIV;\n const dl=exDistricts();",
  " ds.value=EXDIV;ds.disabled=!!EXDESIG;\n const dl=exDistricts();")

R(" dd.value=EXDIST;\n const av=exAvail(),box=el('exMonthBox');",
  " dd.value=EXDIST;dd.disabled=!!EXDESIG;\n const av=exAvail(),box=el('exMonthBox');")

R(" hint.style.display=s.length?'':'none';hint.textContent=s.join(' ');}\n exCount();",
  " hint.style.display=s.length?'':'none';hint.textContent=s.join(' ');}\n"
  " const b12=el('exDesigB');if(b12){b12.classList.toggle('on',!!EXDESIG);b12.setAttribute('aria-pressed',EXDESIG?'true':'false');}\n"
  " exCount();")

R(" el('cntEX').textContent=n?n+' period'+(n===1?'':'s')+' · '+EXG_L[EXG]+' rows'+(EXDIV?' · '+exDvL(EXDIV):'')+(EXDIST?' · '+EXDIST:''):'Pick at least one month';",
  " el('cntEX').textContent=n?n+' period'+(n===1?'':'s')+' · '+EXG_L[EXG]+' rows'+(EXDESIG?' · 12 designated districts':(EXDIV?' · '+exDvL(EXDIV):'')+(EXDIST?' · '+EXDIST:'')):'Pick at least one month';")

R("   const lab=EXDIST?'District total · '+EXDIST:EXDIV?'Division total · '+exDvL(EXDIV):'Province total';\n"
  "   rows.push([p.lab,p.type,lab+src,EXDIV?exDvL(EXDIV):'All divisions',EXDIST||'','','','',r.n,r.s,...N(r)]);",
  "   const lab=EXDESIG?'12 designated districts total':EXDIST?'District total · '+EXDIST:EXDIV?'Division total · '+exDvL(EXDIV):'Province total';\n"
  "   rows.push([p.lab,p.type,lab+src,EXDESIG?'12 designated districts':(EXDIV?exDvL(EXDIV):'All divisions'),EXDESIG?'':(EXDIST||''),'','','',r.n,r.s,...N(r)]);")

R("  add('Division / district filter',(EXDIV?exDvL(EXDIV):'All divisions')+(EXDIST?' · '+EXDIST:''));",
  "  add('Division / district filter',EXDESIG?'12 designated districts':(EXDIV?exDvL(EXDIV):'All divisions')+(EXDIST?' · '+EXDIST:''));")

R("el('exDiv').onchange=()=>{EXDIV=el('exDiv').value;EXDIST='';renderEX();};\nel('exDist').onchange=()=>{EXDIST=el('exDist').value;renderEX();};",
  "el('exDiv').onchange=()=>{EXDESIG=false;EXDIV=el('exDiv').value;EXDIST='';renderEX();};\n"
  "el('exDist').onchange=()=>{EXDESIG=false;EXDIST=el('exDist').value;renderEX();};\n"
  "el('exDesigB').onclick=()=>{EXDESIG=!EXDESIG;EXDIV='';EXDIST='';renderEX();};")

# ================= 11. cpre (NID Dec-26 briefing) =================
R('<b>Division</b><select id="fDECdv" aria-label="Division"></select>',
  '<b>Division</b><select id="fDECdv" aria-label="Division"></select>' + B('btnDEC12', T12))

R("let DECV='',PRAC='nov';",
  "let DECV='',DECDESIG=false,PRAC='nov';")

R(" const S=DECV?R.filter(r=>r.dv===DECV):R;",
  " const S=DECDESIG?R.filter(r=>isDesig(r.d)):(DECV?R.filter(r=>r.dv===DECV):R);")

R("  dv:DECV,scope:DECV?decDvT(DECV)+' division':'Khyber Pakhtunkhwa (all districts)',",
  "  dv:DECV,scope:DECDESIG?'12 designated districts':(DECV?decDvT(DECV)+' division':'Khyber Pakhtunkhwa (all districts)'),")

R("   sel.dataset.built='1'; sel.onchange=()=>{DECV=sel.value;renderDEC();};",
  "   sel.dataset.built='1'; sel.onchange=()=>{DECV=sel.value;DECDESIG=false;renderDEC();};")

R("  sel.value=DECV;\n"
  "  sel.title=DECV?'Briefing scoped to '+X.scope+' — '+X.n+' of '+X.nAll+' districts':'Briefing covers every division — all '+X.nAll+' districts';",
  "  sel.value=DECV;sel.disabled=!!DECDESIG;\n"
  "  const b12=el('btnDEC12');if(b12){b12.classList.toggle('on',!!DECDESIG);b12.setAttribute('aria-pressed',DECDESIG?'true':'false');b12.onclick=()=>{DECDESIG=!DECDESIG;if(DECDESIG)DECV='';renderDEC();};}\n"
  "  sel.title=DECDESIG?'Briefing scoped to 12 designated districts':(DECV?'Briefing scoped to '+X.scope+' — '+X.n+' of '+X.nAll+' districts':'Briefing covers every division — all '+X.nAll+' districts');")

R("'Data updated by districts'+(DECV?' · '+X.scope:'')",
  "'Data updated by districts'+((DECV||DECDESIG)?' · '+X.scope:'')")

R("(DECV?X.scope+' · ':'')+'as of '",
  "((DECV||DECDESIG)?X.scope+' · ':'')+'as of '")

R("' pre-campaign status'+(DECV?' — '+X.scope:'')",
  "' pre-campaign status'+((DECV||DECDESIG)?' — '+X.scope:'')")

# ================= 12. pcra (SNID Nov-26 briefing) =================
R('<b>Division</b><select id="fNEPDV" aria-label="Division"></select>',
  '<b>Division</b><select id="fNEPDV" aria-label="Division"></select>' + B('btnNEP12', T12))

R("let NEPDV='';",
  "let NEPDV='',NEP12=false;")

R(" const R=nepRows(),N=NEAP,n=R.length;",
  " const R0=nepRows(),N=NEAP,R=NEP12?R0.filter(r=>isDesig(r.d)):R0,n=R.length;")

R(" const dvN=NEPDV?dvT(NEPDV):'', dvL=NEPDV?dvN+' division':'';",
  " const dvN=NEP12?'12 designated districts':(NEPDV?dvT(NEPDV):''), dvL=NEP12?'12 designated districts':(NEPDV?dvN+' division':'');")

R("R.filter(r=>dvOf(r.d)===x).length",
  "R0.filter(r=>dvOf(r.d)===x).length")

R("   dvs.dataset.built='1'; dvs.onchange=()=>{NEPDV=dvs.value; renderNEP();};",
  "   dvs.dataset.built='1'; dvs.onchange=()=>{NEPDV=dvs.value; NEP12=false; renderNEP();};")

R("  if(NEPDV&&DVS.indexOf(NEPDV)<0)NEPDV='';\n"
  "  dvs.value=NEPDV;\n"
  "  dvs.title=NEPDV?'Briefing scoped to '+dvL+' \\u2014 '+nA+' of '+n+' NEAP districts':'Briefing covers every division \\u2014 all '+n+' NEAP districts';",
  "  if(NEPDV&&DVS.indexOf(NEPDV)<0)NEPDV='';\n"
  "  dvs.value=NEPDV;dvs.disabled=!!NEP12;\n"
  "  const b12=el('btnNEP12');if(b12){b12.classList.toggle('on',!!NEP12);b12.setAttribute('aria-pressed',NEP12?'true':'false');b12.onclick=()=>{NEP12=!NEP12;if(NEP12)NEPDV='';renderNEP();};}\n"
  "  dvs.title=NEP12?'Briefing scoped to 12 designated districts':(NEPDV?'Briefing scoped to '+dvL+' \\u2014 '+nA+' of '+n+' NEAP districts':'Briefing covers every division \\u2014 all '+n+' NEAP districts');")

R(" const UR=NEAP.u?((NEPDV||NEP12)?NEAP.u.r.filter(a=>dvOf(a[0])===NEPDV):NEAP.u.r):[];",
  " const UR=NEAP.u?(NEP12?NEAP.u.r.filter(a=>isDesig(a[0])):(NEPDV?NEAP.u.r.filter(a=>dvOf(a[0])===NEPDV):NEAP.u.r)):[];")

R("mqD=Object.keys(MQ.d).filter(d=>!NEPDV||dvOf(d)===NEPDV).sort()",
  "mqD=Object.keys(MQ.d).filter(d=>(!NEPDV||dvOf(d)===NEPDV)&&(!NEP12||isDesig(d))).sort()")

R("  ((NEPDV||NEP12)?dvN:'Province')+'-wide start of team training",
  "  (NEP12?'All 12 designated districts':(NEPDV?dvN:'Province'))+'-wide start of team training")

# ================= 13. hrat =================
R(" dd.innerHTML='<option value=\"\">All districts</option>'+Object.keys(B).sort()\n"
  "  .map(x=>'<option value=\"'+esc(x)+'\">'+esc(x)+'</option>').join('');\n"
  " dd.value=B[k1]?k1:'';",
  " dd.innerHTML='<option value=\"\">All districts</option><option value=\"__DESIG12__\">12 designated districts</option>'+Object.keys(B).sort()\n"
  "  .map(x=>'<option value=\"'+esc(x)+'\">'+esc(x)+'</option>').join('');\n"
  " dd.value=(k1==='__DESIG12__'||B[k1])?k1:'';")

R(" const bd=el('btnHRTDEL');if(bd)bd.disabled=!(_hraOwn&&(dv.value||dd.value));",
  " const bd=el('btnHRTDEL');if(bd)bd.disabled=!(_hraOwn&&((dv.value||dd.value)&&dd.value!=='__DESIG12__'));")

R("const dv=el('hrtDiv').value,dd=el('hrtDist').value,out=[];\n hrtRows.forEach((r,i)=>{if(dv&&String(r.A||'')!==dv)return;if(dd&&String(r.B||'')!==dd)return;",
  "const dv=el('hrtDiv').value,dd=el('hrtDist').value,out=[];\n hrtRows.forEach((r,i)=>{if(dv&&String(r.A||'')!==dv)return;if(dd&&(dd==='__DESIG12__'?!isDesig(r.B):String(r.B||'')!==dd))return;")

R("  if(!k||seen[k]||!inD(d)||(dv&&String(v||'')!==dv)||(dd&&String(d||'')!==dd))return;",
  "  if(!k||seen[k]||!inD(d)||(dv&&String(v||'')!==dv)||(dd&&(dd==='__DESIG12__'?!isDesig(d):String(d||'')!==dd)))return;")

R("if(sdd&&HRTN(DNAME(o.d))!==sdd&&HRTN(o.d)!==sdd&&hrvDk(DNAME(o.d))!==hrvDk(sdd))return false;",
  "if(dd==='__DESIG12__'){if(!isDesig(o.d)&&!isDesig(DNAME(o.d)))return false;}else if(sdd&&HRTN(DNAME(o.d))!==sdd&&HRTN(o.d)!==sdd&&hrvDk(DNAME(o.d))!==hrvDk(sdd))return false;",
  count=2)

R(" const inS=function(o){return (!SC.dv||hvS(o.dv,SC.dv))\n"
  "  &&(!SC.dd||hvS(o.c,SC.dd)||hvS(DNAME(o.c),SC.dd));};",
  " const inS=function(o){return (!SC.dv||hvS(o.dv,SC.dv))\n"
  "  &&(SC.dd==='__DESIG12__'?(isDesig(o.c)||isDesig(DNAME(o.c))):(!SC.dd||hvS(o.c,SC.dd)||hvS(DNAME(o.c),SC.dd)));};")

R("  el('hrtDiv').onchange=()=>{hrtPage=0;hrtScope();hrtPaint(hrtVals());hrtCov();hrvRender();};\n"
  "  el('hrtDist').onchange=()=>{hrtPage=0;hrtPaint(hrtVals());hrtCov();hrvRender();};",
  "  el('hrtDiv').onchange=()=>{if(el('hrtDist').value==='__DESIG12__')el('hrtDist').value='';hrtPage=0;hrtScope();hrtPaint(hrtVals());hrtCov();hrvRender();};\n"
  "  el('hrtDist').onchange=()=>{if(el('hrtDist').value==='__DESIG12__'&&el('hrtDiv').value){el('hrtDiv').value='';hrtScope();}hrtPage=0;hrtPaint(hrtVals());hrtCov();hrvRender();};")

R("  label:dd?dd:(dv+' division')};}",
  "  label:dd?(dd==='__DESIG12__'?'12 designated districts':dd):(dv+' division')};}")

R("   x.disabled=!(on&&dv&&dd&&(dv.value||dd.value));",
  "   x.disabled=!(on&&dv&&dd&&((dv.value||dd.value)&&dd.value!=='__DESIG12__'));")

# ================= 14. wpv profile =================
R('  <div><label for="wpvUc">Union council</label><select id="wpvUc" aria-label="Union council"></select></div>\n',
  '  <div><label for="wpvUc">Union council</label><select id="wpvUc" aria-label="Union council"></select></div>\n'
  '  ' + B('wpvDesigB', 'List only the 12 designated districts in the district picker') + '\n')

R(" const DORD=['PESHAWAR','MARDAN','HAZARA','MALAKAND','KOHAT','BANNU','DIKHAN'];",
  " const DORD=['PESHAWAR','MARDAN','HAZARA','MALAKAND','KOHAT','BANNU','DIKHAN'];\n"
  " var DESIG=false;\n"
  " function dvOfD(d){const g=geo();for(const k in g.D){if(g.D[k].indexOf(d)>=0)return k;}return '';}\n"
  " function desigDists(){const g=geo(),out=[];Object.keys(g.D).forEach(k=>g.D[k].forEach(d=>{if(isDesig(d)&&out.indexOf(d)<0)out.push(d);}));return out.sort();}\n"
  " function desigBtnSync(){const b=el('wpvDesigB');if(b){b.classList.toggle('on',DESIG);b.setAttribute('aria-pressed',DESIG?'true':'false');}}")

R("  setUCs('wpvUc',[],'Select a tehsil','');\n"
  "  if(el('wpvDiv'))el('wpvDiv').onchange=()=>cascade(1);",
  "  setUCs('wpvUc',[],'Select a tehsil','');\n"
  "  DESIG=false;if(el('wpvDiv'))el('wpvDiv').disabled=false;desigBtnSync();\n"
  "  if(el('wpvDesigB'))el('wpvDesigB').onclick=()=>{DESIG=!DESIG;if(DESIG)el('wpvDiv').value='';el('wpvDiv').disabled=DESIG;desigBtnSync();cascade(1);};\n"
  "  if(el('wpvDiv'))el('wpvDiv').onchange=()=>{DESIG=false;el('wpvDiv').disabled=false;desigBtnSync();cascade(1);};")

R("  if(level<=1)setOpts('wpvDist',dv?(g.D[dv]||[]):[],dv?'— select district —':'Select a division','');\n"
  "  if(level<=2){const v2=el('wpvDiv').value,d2=el('wpvDist').value;setOpts('wpvTeh',d2?(g.T[v2+'|'+d2]||[]):[],d2?'— select tehsil —':'Select a district','');}\n"
  "  if(level<=3){const v3=el('wpvDiv').value,d3=el('wpvDist').value,t3=el('wpvTeh').value;setUCs('wpvUc',t3?(g.U[v3+'|'+d3+'|'+t3]||[]):[],t3?'— select UC —':'Select a tehsil','');}",
  "  if(level<=1)setOpts('wpvDist',DESIG?desigDists():(dv?(g.D[dv]||[]):[]),DESIG?'— select designated district —':(dv?'— select district —':'Select a division'),'');\n"
  "  if(level<=2){const v2=el('wpvDiv').value||(DESIG?dvOfD(el('wpvDist').value):''),d2=el('wpvDist').value;setOpts('wpvTeh',d2?(g.T[v2+'|'+d2]||[]):[],d2?'— select tehsil —':'Select a district','');}\n"
  "  if(level<=3){const v3=el('wpvDiv').value||(DESIG?dvOfD(el('wpvDist').value):''),d3=el('wpvDist').value,t3=el('wpvTeh').value;setUCs('wpvUc',t3?(g.U[v3+'|'+d3+'|'+t3]||[]):[],t3?'— select UC —':'Select a tehsil','');}")

R("  const g=geo(),dv=el('wpvDiv').value,d=el('wpvDist').value,t=el('wpvTeh').value;\n  const uc=(g.U[dv+'|'+d+'|'+t]||[]).filter(x=>x.c===code)[0];",
  "  const g=geo(),dv=el('wpvDiv').value||(DESIG?dvOfD(el('wpvDist').value):''),d=el('wpvDist').value,t=el('wpvTeh').value;\n  const uc=(g.U[dv+'|'+d+'|'+t]||[]).filter(x=>x.c===code)[0];")

# ================= 15. pdis =================
R('  <div><label for="pdDiv">Division</label><select id="pdDiv"></select></div>\n'
  '  <div><label for="pdDist">District</label><select id="pdDist"></select></div>\n',
  '  <div><label for="pdDiv">Division</label><select id="pdDiv"></select></div>\n'
  '  <div><label for="pdDist">District</label><select id="pdDist"></select></div>\n'
  '  ' + B('pdDesigB', 'List only the 12 designated districts in the district picker') + '\n')

R("/* ---------- UI ---------- */\nfunction fillDivisions(){",
  "/* ---------- UI ---------- */\nvar DESIG=false;\nfunction pdDesigSync(){var b=document.getElementById('pdDesigB');if(b){b.classList.toggle('on',DESIG);b.setAttribute('aria-pressed',DESIG?'true':'false');}}\nfunction fillDivisions(){")

R("  dv.innerHTML=opts.join('');\n  dv.value='PESHAWAR';\n  fillDistricts();",
  "  dv.innerHTML=opts.join('');\n  dv.value=DESIG?'':'PESHAWAR';\n  dv.disabled=DESIG;pdDesigSync();\n  fillDistricts();")

R("  var map=window._PDMAP||{}, div=dv?dv.value:'', names=Object.keys(div&&map[div]?map[div]:mapReduce(map));\n  names.sort();",
  "  var map=window._PDMAP||{}, div=dv?dv.value:'', names=Object.keys(div&&map[div]?map[div]:mapReduce(map));\n  if(DESIG)names=names.filter(isDesig);\n  names.sort();")

R("  if(dv) dv.onchange=fillDistricts;\n  if(dd) dd.onchange=render;",
  "  if(dv) dv.onchange=function(){DESIG=false;dv.disabled=false;pdDesigSync();fillDistricts();};\n  if(dd) dd.onchange=render;\n  var d12b=document.getElementById('pdDesigB'); if(d12b) d12b.onclick=function(){DESIG=!DESIG;if(dv){dv.value=DESIG?'':'PESHAWAR';dv.disabled=DESIG;}pdDesigSync();fillDistricts();};")

# ================= 16. present briefs / PCR / IGB =================
R("el('bDiv').innerHTML=brDivs.map(x=>`<option value=\"${esc(x)}\">${esc(x)}</option>`).join('');",
  "el('bDiv').innerHTML='<option value=\"__DESIG12__\">12 designated districts</option>'+brDivs.map(x=>`<option value=\"${esc(x)}\">${esc(x)}</option>`).join('');")

R("function syncBriefSelects(){\n if(fDiv.value&&brDivs.includes(fDiv.value))el('bDiv').value=fDiv.value; else if(fDist.value&&D2DV[fDist.value])el('bDiv').value=D2DV[fDist.value];",
  "function syncBriefSelects(){\n if(dsIsDesig())el('bDiv').value='__DESIG12__'; else if(fDiv.value&&brDivs.includes(fDiv.value))el('bDiv').value=fDiv.value; else if(fDist.value&&D2DV[fDist.value])el('bDiv').value=D2DV[fDist.value];")

R(" const inS=r=>level==='kp'||(level==='dv'?r.dv===val:r.d===val), inD=d=>level==='kp'||(level==='dv'?D2DV[d]===val:d===val);",
  " const inS=r=>level==='kp'||(level==='dv'?(val==='__DESIG12__'?isDesig(r.d):r.dv===val):r.d===val), inD=d=>level==='kp'||(level==='dv'?(val==='__DESIG12__'?isDesig(d):D2DV[d]===val):d===val);")

R(" const inS=r=>level==='kp'||(level==='dv'?r.dv===val:r.d===val);",
  " const inS=r=>level==='kp'||(level==='dv'?(val==='__DESIG12__'?isDesig(r.d):r.dv===val):r.d===val);",
  count=5)

R(" const scope=level==='kp'?'Khyber Pakhtunkhwa':level==='dv'?(val+' division'):(val+' district'+(D2DV[val]?', '+D2DV[val]+' division':''));",
  " const scope=level==='kp'?'Khyber Pakhtunkhwa':level==='dv'?(val==='__DESIG12__'?'12 designated districts':val+' division'):(val+' district'+(D2DV[val]?', '+D2DV[val]+' division':''));")

R(" const kind=B.level==='kp'?'EOC Brief':B.level==='dv'?'Division Brief':'District Brief';",
  " const kind=B.level==='kp'?'EOC Brief':B.level==='dv'?(B.val==='__DESIG12__'?'Designated Districts Brief':'Division Brief'):'District Brief';")

R("  const ttl='Zero Dose: '+(B.level==='kp'?'Khyber Pakhtunkhwa':B.val+(B.level==='dv'?' division':' district'));",
  "  const ttl='Zero Dose: '+(B.level==='kp'?'Khyber Pakhtunkhwa':B.val==='__DESIG12__'?'12 designated districts':B.val+(B.level==='dv'?' division':' district'));")

R("B.level==='kp'?'Decisions requested from EOC':B.level==='dv'?'Actions for the division team':'Actions for the district team'",
  "B.level==='kp'?'Decisions requested from EOC':B.level==='dv'?(B.val==='__DESIG12__'?'Actions for the 12 designated districts team':'Actions for the division team'):'Actions for the district team'")

R(" btn.disabled=true; st.textContent='Preparing '+(level==='kp'?'EOC brief':val+' brief')+'…';\n"
  " try{await loadPptx(); const pptx=renderBrief(window.PptxGenJS,collectBrief(level,val));\n"
  "  const fn=('ZD_'+(level==='kp'?'EOC_Brief_KP':(level==='dv'?'Division_Brief_':'District_Brief_')+val)).replace(/[^A-Za-z0-9]+/g,'_')+'_'+new Date().toISOString().slice(0,10)+'.pptx';",
  " btn.disabled=true; st.textContent='Preparing '+(level==='kp'?'EOC brief':(val==='__DESIG12__'?'12 designated districts brief':val+' brief'))+'…';\n"
  " try{await loadPptx(); const pptx=renderBrief(window.PptxGenJS,collectBrief(level,val));\n"
  "  const fn=('ZD_'+(level==='kp'?'EOC_Brief_KP':(val==='__DESIG12__'?'Designated_12_Districts_Brief':(level==='dv'?'Division_Brief_':'District_Brief_')+val))).replace(/[^A-Za-z0-9]+/g,'_')+'_'+new Date().toISOString().slice(0,10)+'.pptx';")

R("inS=dk?(d=>d===dk):scope==='KP'?()=>true:(d=>D2DV[d]===scope),",
  "inS=dk?(d=>d===dk):scope==='KP'?()=>true:scope==='__DESIG12__'?(d=>isDesig(d)):(d=>D2DV[d]===scope),")

R("scopeL:dk?DNAME(dk)+' district':scope==='KP'?'Khyber Pakhtunkhwa':scope+' division',lab",
  "scopeL:dk?DNAME(dk)+' district':scope==='KP'?'Khyber Pakhtunkhwa':scope==='__DESIG12__'?'12 designated districts':scope+' division',lab")

R("'Post_Campaign_Review_'+X.lab+'_'+(scope==='KP'?'KP':scope.replace(/^D:/,''))",
  "'Post_Campaign_Review_'+X.lab+'_'+(scope==='KP'?'KP':scope==='__DESIG12__'?'12_Designated_Districts':scope.replace(/^D:/,''))")

R("inS=dk?(r=>r.d===dk):scope==='KP'?()=>true:(r=>r.dv===scope), inD=dk?(d=>d===dk):scope==='KP'?()=>true:(d=>D2DV[d]===scope);",
  "inS=dk?(r=>r.d===dk):scope==='KP'?()=>true:scope==='__DESIG12__'?(r=>isDesig(r.d)):(r=>r.dv===scope), inD=dk?(d=>d===dk):scope==='KP'?()=>true:scope==='__DESIG12__'?(d=>isDesig(d)):(d=>D2DV[d]===scope);")

R("scopeL:dk?DNAME(dk)+' district':scope==='KP'?'Khyber Pakhtunkhwa':scope+' division',inS,inD",
  "scopeL:dk?DNAME(dk)+' district':scope==='KP'?'Khyber Pakhtunkhwa':scope==='__DESIG12__'?'12 designated districts':scope+' division',inS,inD")

R("'Immunity_Gap_Brief_'+(scope==='KP'?'KP':scope.replace(/^D:/,''))",
  "'Immunity_Gap_Brief_'+(scope==='KP'?'KP':scope==='__DESIG12__'?'12_Designated_Districts':scope.replace(/^D:/,''))")

R("'<option value=\"KP\">All KP</option>'+[...new Set(Object.values(D2DV))].sort()",
  "'<option value=\"KP\">All KP</option><option value=\"__DESIG12__\">12 designated districts</option>'+[...new Set(Object.values(D2DV))].sort()",
  count=2)

R(" if(c&&document.activeElement!==c)c.value=String(CQI); if(s&&document.activeElement!==s){if(fDist.value)s.value='D:'+fDist.value; else if(fDiv.value)s.value=fDiv.value;};}}",
  " if(c&&document.activeElement!==c)c.value=String(CQI); if(s&&document.activeElement!==s){if(dsIsDesig())s.value='__DESIG12__'; else if(fDist.value&&D2DV[fDist.value])s.value='D:'+fDist.value; else if(fDiv.value)s.value=fDiv.value;};}}")

R("el('btnIGB').onclick=()=>runIGB(s.value,el('btnIGB'));}};}",
  "el('btnIGB').onclick=()=>runIGB(s.value,el('btnIGB'));} if(s&&dsIsDesig())s.value='__DESIG12__';};}")


R(" var h=['<span class=\"tl'+(S.div?'':' on')+'\" data-lv=\"div\" title=\"Clear the whole geography filter\">All KP</span>'];\n",
  " if(S.div)h.push('<span class=\"tsep\">›</span><span class=\"tl on\" data-lv=\"div\" title=\"Clear the division and everything under it\">'+esc(divLabel(S.div))+'</span>');\n"
  " if(S.dist.size)h.push('<span class=\"tsep\">›</span><span class=\"tl on\" data-lv=\"dist\" title=\"Clear the district filter\">'+(S.dist.size===1?esc(dn([...S.dist][0])):S.dist.size+' districts')+'</span>');",
  " var h=['<span class=\"tl'+((S.div||S.desig)?'':' on')+'\" data-lv=\"div\" title=\"Clear the whole geography filter\">All KP</span>'];\n"
  " if(S.desig)h.push('<span class=\"tsep\">›</span><span class=\"tl on\" data-lv=\"div\" title=\"Clear the designated-districts filter\">12 designated districts</span>');\n"
  " if(S.div)h.push('<span class=\"tsep\">›</span><span class=\"tl on\" data-lv=\"div\" title=\"Clear the division and everything under it\">'+esc(divLabel(S.div))+'</span>');\n"
  " if(S.dist.size&&!S.desig)h.push('<span class=\"tsep\">›</span><span class=\"tl on\" data-lv=\"dist\" title=\"Clear the district filter\">'+(S.dist.size===1?esc(dn([...S.dist][0])):S.dist.size+' districts')+'</span>');")

# cpre map: dim districts outside the designated set
R("  if(X.dv&&r.dv!==X.dv)out.push('outside the selected division');",
  "  if((X.dv&&r.dv!==X.dv)||(DECDESIG&&!isDesig(r.d)))out.push('outside the selected scope');")
R(" svg+=KPGEO.d.map(p=>{const r=by[p.c], st=(X.dv&&r&&r.dv!==X.dv)?'n':(r?r.stg:'n');",
  " svg+=KPGEO.d.map(p=>{const r=by[p.c], st=(r&&((X.dv&&r.dv!==X.dv)||(DECDESIG&&!isDesig(r.d))))?'n':(r?r.stg:'n');")
# ================= write =================
if FAILS:
    print('ANCHOR FAILS: %d' % len(FAILS))
    for f in FAILS:
        print(' -', f)
    sys.exit(1)
out = s.replace('\n', '\r\n')
assert '\r\r' not in out
assert out.count('\r\n') == out.count('\n')
open(P, 'w', encoding='utf-8', newline='').write(out)
print('patched bytes', len(out.encode('utf-8')), 'md5', hashlib.md5(out.encode('utf-8')).hexdigest())
