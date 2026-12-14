# -*- coding: utf-8 -*-
"""Add day-wise filing compliance for the special approved transit teams.

Dashboard (Daily analysis > Special approved transit teams):
  - district x day filing table (approved spots that carry a figure)
  - "spots not yet filed" list for the day chosen in the card's Day selector,
    with point names + CSV, so districts can be reminded by point
Deck (Daily analysis PPTX):
  - a compliance slide next to the existing transit slide
Working-copy patch only; nothing is committed or pushed here.
"""
import re
import sys

P = 'index.html'
s = open(P, 'r', encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR in source'
assert s.count('\r\n') == s.count('\n'), 'not uniformly CRLF'


def once(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, '%s anchor count %d' % (label, n)
    new = re.sub(r'(?<!\r)\n', '\r\n', new)
    s = s.replace(old, new, 1)


# 1. card markup: compliance blocks before the card-level caption
once(
 ' <div class="scroll" style="max-height:380px"><table id="tCDayT2"></table></div>\r\n'
 ' <div class="cap" id="cdTranCap"></div>',
 ' <div class="scroll" style="max-height:380px"><table id="tCDayT2"></table></div>\r\n'
 ' <div class="tblhdr" style="margin-top:10px"><h4 style="margin:0">Day-wise compliance — approved spots that filed</h4><span class="cnt" id="cdTranCompCnt"></span><span style="flex:1"></span><button class="btn" id="cdTranCompCsv" title="CSV of district-day filing">⬇ Compliance CSV</button></div>\r\n'
 ' <div class="scroll" style="max-height:360px"><table id="tCDayTComp"></table></div>\r\n'
 ' <div class="cap" id="cdTranCompCap"></div>\r\n'
 ' <div class="tblhdr" style="margin-top:10px"><h4 style="margin:0" id="cdTranMissH">Spots not yet filed</h4><span class="cnt" id="cdTranMissCnt"></span><span style="flex:1"></span><button class="btn" id="cdTranMissCsv" title="CSV of spots missing that day">⬇ Missing CSV</button></div>\r\n'
 ' <div class="scroll" style="max-height:320px"><table id="tCDayTMiss"></table></div>\r\n'
 ' <div class="cap" id="cdTranMissCap"></div>\r\n'
 ' <div class="cap" id="cdTranCap"></div>',
 'card markup')

# 2. cdRenderTran keeps the compliance block in step with the scope
once(
 ' cdTranMapRender(T);\r\n}\r\n/* ---------- transit spot coverage map',
 ' cdTranMapRender(T);\r\n cdTranCompRender(T);\r\n}\r\n/* ---------- transit spot coverage map',
 'cdRenderTran tail')

# 3. the map's day selector also drives the missing-spot list
once(
 "  sel.onchange=function(){CDTD=+sel.value||1;cdTranMapRender(cdTranScoped());};",
 "  sel.onchange=function(){CDTD=+sel.value||1;var T2=cdTranScoped();cdTranMapRender(T2);cdTranCompRender(T2);};",
 'day selector')

# 4. compliance renderer, after cdTranDayCounts
once(
 'function cdTranDayCounts(sp){\r\n'
 ' const A=[];for(let d=1;d<=10;d++)A.push(sp.filter(function(r){return r[6][d-1]!=null;}).length);return A;\r\n'
 '}\r\n',
 'function cdTranDayCounts(sp){\r\n'
 ' const A=[];for(let d=1;d<=10;d++)A.push(sp.filter(function(r){return r[6][d-1]!=null;}).length);return A;\r\n'
 '}\r\n'
 'function cdTranCompCell(f,ap){\n'
 " if(!ap)return '–';\n"
 ' const p=f/ap, al=(0.08+0.5*p).toFixed(2);\n'
 " return '<span title=\"'+f+' of '+ap+' approved spots ('+Math.round(p*100)+'%)\" style=\"background:rgba(13,125,76,'+al+');color:'+(p>=.6?'#fff':'#134e36')+';display:inline-block;min-width:34px;padding:1px 6px;border-radius:4px;font-weight:600\">'+f+' <small style=\"font-weight:500\">'+Math.round(p*100)+'%</small></span>';\n"
 '}\n'
 'function cdTranCompRender(T){\n'
 " const tb=el('tCDayTComp');if(!tb||!T)return;\n"
 ' const sp=T.spots||[];\n'
 " const mt=el('tCDayTMiss'),mh=el('cdTranMissH'),mc=el('cdTranMissCnt'),mp=el('cdTranMissCap');\n"
 ' if(!sp.length){\n'
 "  tb.innerHTML='';if(mt)mt.innerHTML='';\n"
 "  el('cdTranCompCnt').textContent='';\n"
 "  el('cdTranCompCap').textContent='No approved transit spot matches this scope.';\n"
 "  if(mh)mh.textContent='Spots not yet filed';if(mc)mc.textContent='';if(mp)mp.textContent='';\n"
 '  return;\n'
 ' }\n'
 ' const dayC=cdTranDayCounts(sp);\n'
 ' let dN=0;dayC.forEach(function(n,d){if(n)dN=d+1;});if(!dN)dN=1;\n'
 ' const D={};sp.forEach(function(r){\n'
 '  const o=D[r[0]]=D[r[0]]||{ap:0,fl:[]};o.ap++;\n'
 '  for(let i=0;i<10;i++)if(r[6][i]!=null)o.fl[i]=(o.fl[i]||0)+1;\n'
 ' });\n'
 ' const rows=Object.keys(D).map(function(d){\n'
 '  const o={d:d,ap:D[d].ap};\n'
 '  for(let i=1;i<=dN;i++)o["d"+i]=D[d].fl[i-1]||0;\n'
 '  o.s1=o.ap?o.d1/o.ap:0;\n'
 '  return o;\n'
 ' });\n'
 " const cols=[{k:'d',l:'District',f:r=>'<b>'+esc(DNAME(r.d))+'</b>'},\n"
 "  {k:'ap',l:'Approved spots',n:1},\n"
 "  {k:'s1',l:'Day 1',n:1,f:r=>cdTranCompCell(r.d1,r.ap)}];\n"
 ' for(let i=2;i<=dN;i++)cols.push({k:"d"+i,l:"Day "+i,n:1,f:r=>cdTranCompCell(r["d"+i],r.ap)});\n'
 " const tot={cell:{d:'<b>Total — '+rows.length+' district'+(rows.length===1?'':'s')+'</b>',ap:'<b>'+fmt(sp.length)+'</b>',s1:cdTranCompCell(dayC[0],sp.length)}};\n"
 ' for(let i=2;i<=dN;i++)tot.cell["d"+i]=cdTranCompCell(dayC[i-1],sp.length);\n'
 " drawTable('tCDayTComp',cols,rows,'s1',1,'No approved spot matches this scope',tot);\n"
 ' const filedAny=sp.filter(function(r){return r[6].length;}).length;\n'
 " el('cdTranCompCnt').textContent=filedAny+' of '+sp.length+' spots have filed at least one day';\n"
 " el('cdTranCompCap').textContent='Filing compliance counts the approved spots in scope that carry a figure for that day, not the children they recorded. A blank cell is the register’s blank, not a zero, and a spot that skips a day can file on a later one; the columns stop at Day '+dN+', the latest day with any figure in this scope. The Day selector above drives the missing-spot list below. Register read '+CTRAN.read+' with district filters as set.';\n"
 " const cb=el('cdTranCompCsv');\n"
 ' if(cb)cb.onclick=function(){\n'
 "  const H=['District','Approved spots'],F=[];\n"
 "  for(let i=1;i<=dN;i++){H.push('Day '+i+' filed');F.push('Day '+i+' %');}\n"
 '  cqCSV("Transit_compliance_by_district_day",H.concat(F),rows.map(function(r){\n'
 '   const a=[DNAME(r.d),r.ap],b=[];\n'
 '   for(let i=1;i<=dN;i++){a.push(r["d"+i]||0);b.push(r.ap?Math.round((r["d"+i]||0)/r.ap*1000)/10:"");}\n'
 '   return a.concat(b);\n'
 '  }));\n'
 ' };\n'
 ' const day=CDTD;\n'
 ' const never=sp.filter(function(r){return !r[6].length;}).length;\n'
 ' const miss=sp.filter(function(r){return r[6][day-1]==null;}).map(function(r){return {d:r[0],u:r[1],sp:r[3],ty:r[4],t:r[5],fd:r[6].length};});\n'
 ' miss.sort(function(a,b){return a.d.localeCompare(b.d)||a.sp.localeCompare(b.sp);});\n'
 " if(mh)mh.textContent='Spots not yet filed — Day '+day;\n"
 " if(mc)mc.textContent=miss.length+' of '+sp.length+' approved spots have no Day-'+day+' figure'+(never?' · '+never+' have never filed':'');\n"
 " drawTable('tCDayTMiss',[\n"
 "  {k:'d',l:'District',f:r=>'<b>'+esc(DNAME(r.d))+'</b>'},\n"
 "  {k:'u',l:'UC',f:r=>esc(r.u)},\n"
 "  {k:'sp',l:'Point (approved spot)',f:r=>esc(r.sp)},\n"
 "  {k:'ty',l:'Type',f:r=>esc(r.ty)},\n"
 "  {k:'t',l:'Teams',n:1,f:r=>fmt(r.t)},\n"
 "  {k:'fd',l:'Days filed so far',n:1,f:r=>r.fd?fmt(r.fd):'<span style=\"color:#b91c1c;font-weight:600\">never</span>'}\n"
 " ],miss,'d',1,'Every approved spot in this scope has a figure for Day '+day);\n"
 " if(mp)mp.textContent='These are the approved spots with no figure for Day '+day+', listed with their point names so a district reminder can name them. A spot that skipped an earlier day stays here until it files. Blank means no figure filed for that day — it is not a zero record. Source: the owner-shared “10 days SIA Transit” register, read '+CTRAN.read+' with district filters as set.';\n"
 " const mb=el('cdTranMissCsv');\n"
 ' if(mb)mb.onclick=function(){\n'
 "  cqCSV('Transit_spots_not_filed_Day_'+day,['District','UC','Approved spot','Type','Teams','Days filed so far'],miss.map(function(r){return [DNAME(r.d),r.u,r.sp,r.ty,r.t,r.fd];}));\n"
 ' };\n'
 '}\n',
 'compliance renderer')

# 5. deck: compliance slide before the appendix ledger
once(
 '  // 11b appendix - district ledger, lowest coverage first',
 '  // 11b transit compliance (Dec only)\n'
 '  if(isDec){\n'
 '   const spC=cdTranScoped().spots;\n'
 '   if(spC.length){\n'
 '    const dayC=[];for(let d=1;d<=10;d++)dayC.push(spC.filter(function(r){return r[6][d-1]!=null;}).length);\n'
 '    let dN=0;dayC.forEach(function(n,d){if(n)dN=d+1;});if(!dN)dN=1;\n'
 '    const never=spC.filter(function(r){return !r[6].length;}).length;\n'
 '    const byD={};\n'
 '    spC.forEach(function(r){const o=byD[r[0]]=byD[r[0]]||{ap:0,fl:[0,0,0,0,0,0,0,0,0,0],nv:0};o.ap++;if(!r[6].length)o.nv++;for(let i=0;i<10;i++)if(r[6][i]!=null)o.fl[i]++;});\n'
 '    const rowsD=Object.keys(byD).map(function(d){return {d:d,ap:byD[d].ap,fl:byD[d].fl,nv:byD[d].nv};}).sort(function(a,b){return (a.fl[0]/a.ap)-(b.fl[0]/b.ap)||b.ap-a.ap;});\n'
 '    const top=rowsD.slice(0,14),restD=rowsD.length-top.length;\n'
 '    const pc1=dayC[0]/spC.length*100, pcN=dayC[dN-1]/spC.length*100;\n'
 '    sl=p.addSlide();sl.background={color:WHITE};\n'
 "    chrome(sl,'Transit compliance — day-wise filing','Approved spots that filed a figure, not the children they recorded \u00b7 owner-shared \u201c10 days SIA Transit\u201d register \u00b7 read '+CTRAN.read);\n"
 '    row4(sl,[\n'
 "     ['DAY-1 FILING',pc1.toFixed(1)+'%',fmt(dayC[0])+' of '+fmt(spC.length)+' approved spots',pc1>=80?GRN:pc1>=50?AMB:RED],\n"
 "     ['DAY-'+dN+' FILING',pcN.toFixed(1)+'%',fmt(dayC[dN-1])+' of '+fmt(spC.length)+' approved spots',pcN>=80?GRN:pcN>=50?AMB:RED],\n"
 "     ['NEVER FILED',fmt(never),never+' of '+fmt(spC.length)+' spots have no figure on any day',never?RED:GRN],\n"
 "     ['SPOTS IN SCOPE',fmt(spC.length),rowsD.length+' district'+(rowsD.length===1?'':'s'),BLU]\n"
 '    ]);\n'
 "    sec(sl,'District filing, worst Day-1 first',2.20);\n"
 "    const showN=dN>1;\n"
 "    const head=['District','Spots','Day 1'].concat(showN?['Day '+dN]:[]).concat(['Never filed']);\n"
 '    const tr=[head.map(hd)];\n'
 '    top.forEach(function(r){\n'
 '     const c1=r.fl[0]/r.ap*100, cN=r.fl[dN-1]/r.ap*100;\n'
 '     const row=[body(DNAME(r.d),{bold:true}),body(r.ap,{align:"center"}),\n'
 '      body(fmt(r.fl[0])+" ("+c1.toFixed(0)+"%)",{align:"center",color:c1?INK:RED,bold:!c1})];\n'
 '     if(showN)row.push(body(fmt(r.fl[dN-1])+" ("+cN.toFixed(0)+"%)",{align:"center"}));\n'
 '     row.push(body(String(r.nv),{align:"center",color:r.nv?RED:INK,bold:!!r.nv}));\n'
 '     tr.push(row);\n'
 '    });\n'
 '    sl.addTable(tr,{x:0.35,y:2.56,colW:showN?[3.3,1.2,2.0,2.0,1.6]:[3.3,1.2,2.4,1.8],rowH:0.232,fontFace:F,fontSize:8.6,\n'
 "     border:{type:'solid',pt:0.5,color:LINE},valign:'middle'});\n"
 "    if(restD)sl.addText('And '+restD+' more district'+(restD===1?'':'s')+' with better Day-1 filing, in the dashboard table.',\n"
 '     {x:0.35,y:2.56+(top.length+1)*0.232+0.06,w:11,h:0.26,fontFace:F,fontSize:8.4,color:GREY});\n'
 "    hl(sl,fmt(dayC[dN-1])+' of '+fmt(spC.length)+' approved spots have no Day-'+dN+' figure and '+fmt(never)+' have never filed; the Daily-analysis card lists the point names per district and exports them for reminders.');\n"
 '   }\n'
 '  }\n\n'
 '  // 11b appendix - district ledger, lowest coverage first',
 'deck slide')

assert '\r' not in s.replace('\r\n', '')
assert s.count('\r\n') == s.count('\n')
open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched OK, chars', len(s))
