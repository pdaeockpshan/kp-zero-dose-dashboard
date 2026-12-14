import re, os, sys

P = 'index.html'
s = open(P, encoding='utf-8', newline='').read()
assert '\r\n' in s
assert re.search(r'\r(?!\n)', s) is None, 'lone CR in source'

def once(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, '%s: found %d' % (label, n)
    s = s.replace(old, new, 1)

# 1. state: a set of years next to the single focus year
once(
"let NSY=null; const NSPAL=['#b91c1c','#dc2626','#ef4444','#f87171','#fca5a5','#fecaca'];\r\n",
"let NSY=null,NSYSEL=null; const NSPAL=['#b91c1c','#dc2626','#ef4444','#f87171','#fca5a5','#fecaca'];\r\n"
"function nsSel(yrs){\r\n"
" let s=NSYSEL?[...NSYSEL].filter(function(y){return yrs.indexOf(y)>=0;}):[];\r\n"
" if(!s.length)s=yrs.slice();\r\n"
" s.sort(function(a,b){return a-b;});NSYSEL=new Set(s);NSY=s[s.length-1];return s;\r\n"
"}\r\n",
'state')

# 2. CSS: compact button inside the year row
once('.nsyears{display:flex;gap:6px;flex-wrap:wrap}',
     '.nsyears{display:flex;gap:6px;flex-wrap:wrap}\r\n.nsyears .hmcbtn{min-width:170px}',
     'css')

# 3. card prose
once('Pick a year to focus the district chart, the case-profile table and the trend highlight.',
     'Pick one or more years in the Years menu (the district chart goes side by side for up to four) and the case-profile table, the trend highlight and the register matrix below follow the same selection.',
     'nsCap')

# 4. matrix heading id
once('<h3 style="margin:0;font-size:15px">WPV1 cases by district and year, 2010&ndash;2018</h3>',
     '<h3 style="margin:0;font-size:15px" id="wvHistTitle">WPV1 cases by district and year, 2010&ndash;2018</h3>',
     'matrix heading')

# 5. replace both WPV renderers
a = s.index('function renderNSurv(){')
b = s.index('function renderWVHist(){')
c = s.index('// ---------- Zero dose hub ----------')
assert a < b < c
NEW_SURV = r'''function renderNSurv(){
 if(!el('cNsTrend'))return;
 const Y=wpvByYear(), H=wpvHist(), YRS=[...new Set(Object.keys(H).map(Number).concat(Object.keys(Y).map(Number)))].sort();
 if(!YRS.length)return;
 const get=y=>H[y]||Y[y], isH=y=>!!H[y];
 const sel=nsSel(YRS), selSet=new Set(sel), lastSel=sel[sel.length-1];
 const cases=YRS.map(y=>get(y).n), dists=YRS.map(y=>Object.keys(get(y).d).length), tot=cases.reduce((a,b)=>a+b,0);
 const ybox=el('nsYears');
 if(ybox){
  ybox.innerHTML='<button type="button" class="hmcbtn synmsb" id="nsYearsB" aria-haspopup="true" aria-expanded="false" title="WPV1 years \u2014 pick one or many"><span></span><svg width="10" height="7" viewBox="0 0 10 7" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>';
  const b=el('nsYearsB');
  if(b){
   b.firstChild.textContent=sel.length>=YRS.length?'All years':sel.length===1?('Year '+sel[0]):(sel.length+' years');
   b.title='Showing '+sel.join(', ');
   b.onclick=function(e){e.stopPropagation();
    const items=YRS.map(function(y){return {v:String(y),l:y+' \u00b7 '+get(y).n+' case'+(get(y).n===1?'':'s'),g:isH(y)?'Register 2010\u20132018':'Case line list 2019 onward'};});
    msOpen(b,{title:'WPV1 years to show',items:items,sel:NSYSEL,onApply:function(s2){
     const pick=s2.map(Number).filter(function(y){return YRS.indexOf(y)>=0;});
     NSYSEL=pick.length?new Set(pick):new Set(YRS);
     if(!pick.length)toast('No year picked \u2014 showing all years');
     renderNSurv();
    }});
   };
  }
 }
 el('nsurvCnt').textContent=(sel.length===1?sel[0]+' focused':(sel.length>=YRS.length?'all years':sel.length+' years selected'))+' \u00b7 '+tot+' cases '+YRS[0]+'\u2013'+YRS[YRS.length-1];
 HC('cNsTrend',{chart:{height:280},title:{text:'WPV1 cases by year of onset (KP)'},subtitle:{text:'Bars = cases (grey 2010\u201318 register; red 2019+ line list) \u00b7 line = infected districts \u00b7 click a bar to add or remove that year'},
  xAxis:{categories:YRS.map(String)},
  yAxis:[{title:{text:'Cases'},allowDecimals:false},{title:{text:'Districts'},opposite:true,allowDecimals:false,min:0,gridLineWidth:0}],
  tooltip:{shared:true},
  plotOptions:{column:{borderRadius:3,cursor:'pointer',point:{events:{click:function(){const y=YRS[this.index],st=new Set(NSYSEL||YRS);if(st.has(y)){if(st.size>1)st.delete(y);}else st.add(y);NSYSEL=st;renderNSurv();}}}}},
  series:[{type:'column',name:'WPV1 cases',data:YRS.map((y,i)=>({y:cases[i],color:selSet.has(y)?(isH(y)?'#374151':'#7f1d1d'):(isH(y)?'#d1d5db':'#f0a3a3')})),dataLabels:{...dl,format:'{y}'}},
   {type:'line',name:'Infected districts',yAxis:1,color:'#4338ca',marker:{radius:4},data:dists}]});
 el('capNsTrend').textContent=sel.length===1
  ?`${sel[0]}: ${get(sel[0]).n} confirmed WPV1 case${get(sel[0]).n===1?'':'s'} across ${Object.keys(get(sel[0]).d).length} district${Object.keys(get(sel[0]).d).length===1?'':'s'} \u2014 ${isH(sel[0])?'EOC WPV register district counts (no case line list for these years)':'EOC WPV case line list'}.`
  :sel.map(function(y){const G=get(y),gn=Object.keys(G.d).length;return y+': '+G.n+' case'+(G.n===1?'':'s')+' in '+gn+' district'+(gn===1?'':'s')+(isH(y)?' (register)':' (line list)');}).join(' \u00b7 ')+'. Click a bar in the trend to add or remove that year.';
 const go=function(d){const it=nsDistOpt(d);if(!it){if(typeof toast==='function')toast(d+' is not a current district filter');return;}setTab('afp');fDiv.value='';fDist.value=it;fTeh.value='';q.value='';cascade();if(fDist.value!==it)fDist.value='';render();};
 if(sel.length>1&&sel.length<=4){
  const U={};sel.forEach(function(y){Object.keys(get(y).d).forEach(function(d){U[d]=1;});});
  const cats=Object.keys(U).sort(function(a,b){const ta=sel.reduce(function(s2,y){return s2+((get(y).d[a])||0);},0),tb=sel.reduce(function(s2,y){return s2+((get(y).d[b])||0);},0);return tb-ta||a.localeCompare(b);});
  HC('cNsDist',{chart:{type:'bar',height:Math.max(220,cats.length*30+120)},title:{text:sel.join(' & ')+' cases by district'},
   subtitle:{text:sel.map(function(y){return y+(isH(y)?' register':' line list');}).join(' \u00b7 ')+' \u00b7 click a bar to open that district'},
   xAxis:{categories:cats,labels:{style:{fontSize:'11px'}}},yAxis:{title:{text:'Cases'},allowDecimals:false,min:0},
   legend:{enabled:true},tooltip:{shared:true},
   plotOptions:{bar:{borderRadius:3,cursor:'pointer',point:{events:{click:function(){go(cats[this.index]);}}}}},
   series:sel.map(function(y,i){return {name:String(y),color:NSPAL[i%NSPAL.length],data:cats.map(function(d){return (get(y).d[d])||0;}),dataLabels:{enabled:true,formatter:function(){return this.y?this.y:'';},style:{textOutline:'none',fontWeight:'600',color:'#334155'}}};})});
  el('capNsDist').textContent='Districts with a confirmed WPV1 case in the years picked ('+sel.map(function(y){return y+(isH(y)?' register':' line list');}).join('; ')+'). Bars are grouped by year; click any bar to open that district\u2019s AFP & polio page.';
 }else{
  const F=get(lastSel), fN=Object.keys(F.d).length;
  const dd=Object.entries(F.d).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
  HC('cNsDist',{chart:{type:'bar',height:Math.max(200,dd.length*34+90)},title:{text:lastSel+' cases by district'},subtitle:{text:dd.length?(isH(lastSel)?'EOC WPV register \u00b7 click a bar to open that district\u2019s AFP & polio page':'Click a bar to open that district\'s AFP & polio page'):'No confirmed case in '+lastSel},
   xAxis:{categories:dd.map(x=>x[0]),labels:{style:{fontSize:'11px'}}},
   yAxis:{title:{text:'Cases'},allowDecimals:false,min:0},
   legend:{enabled:false},
   tooltip:{headerFormat:'<b>{point.key}</b><br>',pointFormat:'{point.y} case{point.y:s}'},
   plotOptions:{bar:{borderRadius:3,cursor:'pointer',point:{events:{click:function(){go(dd[this.index][0]);}}}}},
   series:{dataLabels:{enabled:true,format:'{y}',style:{textOutline:'none',fontWeight:'600',color:'#334155'}}},
   series:[{name:'Cases',data:dd.map((x,i)=>({name:x[0],y:x[1],color:NSPAL[i%NSPAL.length]}))}]});
  el('capNsDist').textContent=dd.length?`Districts with a confirmed WPV1 case in ${lastSel}${isH(lastSel)?' (EOC WPV register)':''}.`+(sel.length>4?' '+sel.length+' years are picked, so this chart shows the latest ('+lastSel+'); narrow the Years menu to four years or fewer for side-by-side bars.':''):`No confirmed WPV1 case was recorded in KP in ${lastSel}.`;
 }
 const ksoc=KSOC.filter(x=>selSet.has(x.y)).sort((a,b)=>b.y-a.y);
 drawTable('tKSC',[
  {k:'y',l:'Year',f:x=>`<b${x.y===NSY?' style="color:#b91c1c"':''}>${x.y}</b>`},
  {k:'dist',l:'Infected districts',n:1},{k:'cases',l:'WPV cases',n:1,f:x=>`<b>${x.cases}</b>`},
  {k:'m',l:'Male',n:1},{k:'f',l:'Female',n:1},{k:'lt2',l:'Age &lt;2 yr',n:1},
  {k:'zrd',l:'Zero routine dose',n:1},{k:'ref',l:'Refusal',n:1},{k:'pas',l:'Pashto speaking',n:1}
 ],ksoc,'y',-1,'The EOC social-characteristics summary covers 2023\u20132026, and none of the years picked is in it. Add 2023\u20132026 in the Years menu.');
 el('capKSC').textContent='Key social characteristics of confirmed cases (EOC portal, KP & KPTD). "Zero routine dose" = the child had received no routine vaccine; "Refusal" = the household had refused polio vaccine before the case. Both are read from the AFP case record: a blank dose field is not counted as zero-dose, so a 0 does not by itself mean every child had routine doses.';
 const ky=ksoc.map(x=>x.y).sort(function(a,b){return a-b;});
 el('btnNScsv').onclick=()=>{if(!ksoc.length){toast('No year picked is in the social-characteristics summary');return;}
  cqCSV('Polio_cases_key_social_characteristics'+(ky.length?'_'+ky[0]+'-'+ky[ky.length-1]:''),['Year','Infected districts','WPV cases','Male','Female','Age <2 yr','Zero routine dose','Refusal','Pashto speaking'],ksoc.map(x=>[x.y,x.dist,x.cases,x.m,x.f,x.lt2,x.zrd,x.ref,x.pas]));};
 renderWVHist();
}
'''
NEW_WV = r'''function renderWVHist(){
 const tb=el('tWVHist'); if(!tb||typeof WPVAN==='undefined'||!WPVAN||!WPVAN.rows)return;
 const ALL=WPVAN.yrs.filter(y=>y<2019), yi=y=>WPVAN.yrs.indexOf(y);
 const yrList=ys=>{const out=[];let a=null,p=null;ys.forEach(y=>{if(p!==null&&y===p+1){p=y;return;}if(a!==null)out.push(a===p?String(a):a+'\u2013'+p);a=p=y;});if(a!==null)out.push(a===p?String(a):a+'\u2013'+p);return out.join(', ');};
 const picked=new Set((NSYSEL?[...NSYSEL]:[]).filter(y=>ALL.indexOf(y)>=0));
 const HY=ALL.filter(y=>picked.has(y));
 const title=el('wvHistTitle');
 if(title)title.textContent='WPV1 cases by district and year, '+(HY.length===ALL.length?(ALL[0]+'\u2013'+ALL[ALL.length-1]):yrList(HY));
 const wrap=tb.closest('.scroll');if(wrap)wrap.style.display=HY.length?'':'none';
 if(!HY.length){
  tb.innerHTML='';
  el('wvHistCnt').textContent='no 2010\u20132018 year picked';
  el('capWVHist').textContent='The Years menu is showing only case-line-list years (2019 onward), so the 2010\u20132018 register table is hidden. Pick at least one year from 2010\u20132018 to print its register columns.';
  el('btnWVHcsv').onclick=()=>toast('Pick a register year (2010\u20132018) to download this table');
  return;
 }
 const rows=WPVAN.rows.map(r=>{const o={d:r.d,raw:r.d};let tt=0;HY.forEach(y=>{const v=(r.c||[])[yi(y)]||0;o['y'+y]=v;tt+=v;});o.t=tt;return o;});
 const grand=rows.reduce((a,o)=>a+o.t,0);
 const max=Math.max(1,...rows.reduce((a,o)=>a.concat(HY.map(y=>o['y'+y])),[]));
 const cell=y=>x=>{const v=x['y'+y];if(!v)return '<span style="color:#94a3b8">0</span>';const al=(18+72*v/max)/100;return '<span style="background:rgba(185,28,28,'+al.toFixed(2)+');color:'+(al>=.68?'#fff':'#7f1d1d')+';display:inline-block;min-width:24px;padding:1px 5px;border-radius:4px;font-weight:600">'+v+'</span>';};
 const cols=[{k:'d',l:'District',f:x=>'<b>'+esc(x.raw)+'</b>'}].concat(HY.map(y=>({k:'y'+y,l:String(y),n:1,f:cell(y)}))).concat([{k:'t',l:'Total',n:1,f:x=>'<b>'+x.t+'</b>'}]);
 const tot={cell:{d:'<b>Total</b>',t:'<b>'+grand+'</b>'}};
 HY.forEach(y=>{tot.cell['y'+y]='<b>'+rows.reduce((a,o)=>a+o['y'+y],0)+'</b>';});
 drawTable('tWVHist',cols,rows,'t',-1,null,tot);
 el('wvHistCnt').textContent=rows.length+' districts \u00b7 '+yrList(HY)+' \u00b7 '+grand+' cases';
 const Y=wpvByYear(), rsum=y=>WPVAN.rows.reduce((a,r)=>a+((r.c||[])[yi(y)]||0),0);
 const dy=WPVAN.yrs.filter(y=>y>=2019&&rsum(y)!==((Y[y]||{n:0}).n));
 const agree=WPVAN.yrs.filter(y=>y>=2019&&dy.indexOf(y)<0);
 let cap='District counts for the '+HY.length+' register year'+(HY.length===1?'':'s')+' picked in the Years menu ('+yrList(HY)+'), exactly as printed in the EOC register ('+WPVAN.src+'). District names follow the register: undivided Kohistan, Wazir-S and the Frontier Regions (FR) predate the current district list, so bars for those names do not filter the current district pages. The register has no case line list for these years.';
 if(WPVAN.yrs.indexOf(2021)<0&&!Y[2021])cap+=' Neither the register nor the case line list has a 2021 entry, so 2021 is not plotted.';
 if(dy.length){
  const reg19={},ln19=(Y[2019]||{n:0,d:{}}).d;
  WPVAN.rows.forEach(r=>{const v=(r.c||[])[yi(2019)]||0;if(v)reg19[r.d]=v;});
  const difD=Object.keys({...reg19,...ln19}).filter(k=>(reg19[k]||0)!==(ln19[k]||0)).sort();
  cap+=' From 2019 onward the dashboard plots the EOC case line list'+(agree.length?' (it agrees with the register year totals for '+yrList(agree)+')':'')+'; the register prints '+rsum(2019)+' cases for 2019 against '+(Y[2019]?Y[2019].n:0)+' in the line list'+(difD.length?' ('+difD.join(', ')+' differ)':'')+', so the 2019 column is taken from the line list.';
 }
 el('capWVHist').textContent=cap;
 el('btnWVHcsv').onclick=()=>cqCSV('WPV1_cases_by_district_'+HY[0]+'_'+HY[HY.length-1]+'_'+HY.length+'yrs',['District'].concat(HY.map(String)).concat(['Total']),rows.map(o=>[o.raw].concat(HY.map(y=>o['y'+y])).concat([o.t])));
}
'''
s = s[:a] + NEW_SURV.replace('\n', '\r\n') + NEW_WV.replace('\n', '\r\n') + s[c:]

# 6. assertions
assert 'function nsSel(' in s
assert 'NSYSEL' in s
assert 'id="wvHistTitle"' in s
assert re.search(r'\r(?!\n)', s) is None, 'lone CR after patch'
assert s.count('\r\n') == s.count('\n'), 'CRLF mismatch'
assert s.count('function renderNSurv(){') == 1 and s.count('function renderWVHist(){') == 1
assert 'class="nsy' not in s.split('function renderNSurv(){')[1].split('function renderWVHist(){')[0]

open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched', P, 'size', len(s))
