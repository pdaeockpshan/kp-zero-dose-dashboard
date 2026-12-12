# Special approved transit teams (owner-shared "10 days SIA Transit" workbook)
# Adds a separate Daily analysis entity: register + day-wise spot coverage, workbook sheets, deck slide.
import io, sys, shutil, pathlib

P = pathlib.Path(r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html")
BAK = pathlib.Path(r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\_bak_index_before_transit.html")
shutil.copyfile(P, BAK)

s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
nCRLF = s.count("\r\n")
s = s.replace("\r\n", "\n")

def rep(old, new, tag):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("anchor %s: %d" % (tag, c))
    s = s.replace(old, new, 1)

HTML_CARD = '''<div class="cap" id="cdUcap"></div>
</div>
<div class="card" id="cdTranCard">
 <div class="tblhdr"><h3 style="margin:0">Special approved transit teams</h3><span class="cnt" id="cdTranCnt"></span><span style="flex:1"></span><span class="cnt" id="cdTranSrc"></span></div>
 <div class="kpis" id="cdTranKpis"></div>
 <div class="tblhdr" style="margin-top:6px"><h4 style="margin:0">Approved teams by district line</h4></div>
 <div class="scroll" style="max-height:340px"><table id="tCDayT1"></table></div>
 <div class="tblhdr" style="margin-top:10px"><h4 style="margin:0">Day-wise coverage at the approved spots</h4></div>
 <div class="scroll" style="max-height:380px"><table id="tCDayT2"></table></div>
 <div class="cap" id="cdTranCap"></div>
</div>
</section>'''
rep('<div class="cap" id="cdUcap"></div>\n</div>\n</section>', HTML_CARD, "card html")

JS = r'''/* ---------- special approved transit teams (owner-shared 10-day SIA register) ---------- */
const CTRAN={read:'2026-12-12',
 reg:[
  ['BANNU',40,80,'MT','done'],['LAKKIMRWT',15,30,'MT','Done'],['DIKHAN',20,40,'MT','10 - partial'],
  ['ABOTABAD',25,50,'MT','Done'],['HARIPUR',10,20,'MT','done'],['MANSEHRA',30,60,'MT','done'],
  ['HANGU',8,16,'MT','done'],['KARAK',10,20,'MT','done'],['KOHAT',15,30,'MT','done'],
  ['DIRLOWER',15,30,'MT','done'],['MALAKAND',20,40,'MT','Done'],['SWAT',25,50,'MT','Done'],
  ['MARDAN',25,50,'MT','done'],['CHARSADA',25,50,'MT','Done'],['MOHMAND',4,8,'MT','04 teams'],
  ['PESHAWAR',6,12,'MT','Done'],['NOWSHERA',30,60,'MT','Done'],
  ['KHYBER',10,20,'SMT','Done'],['PESHAWAR',285,570,'SMT','Done']
 ],
 spots:[
  ['MANSEHRA','Hamsherian','31402015','Pano Interchange','Interchange',1,[77]],
  ['MANSEHRA','CITY NO 1','31402009','Lorey Adda','Adda',5,[560]],
  ['MANSEHRA','Data','31402013','Datta Toll Plaza','Toll Plaza',2,[81]],
  ['MANSEHRA','Labarkot','31402022','Forest Check Post','Check Post',1,[115]],
  ['MANSEHRA','Nikka Pani','31405003','Nikka Pani Adda','Adda',1,[20]],
  ['MANSEHRA','Shinkiari','31404012','Shinkiari Adda','Adda',2,[294]],
  ['MANSEHRA','Garhi Habib Ullah','31401003','Barar Kot chowki','Police Check Post',1,[210]],
  ['MANSEHRA','CITY NO 3','31402011','Wagon Adda Abbotabad Road','Adda',1,[58]],
  ['MANSEHRA','Garlot','31401004','Forest Check Post','Check Post',1,[164]],
  ['MANSEHRA','Uggi','31403012','Uggi Adda','Adda',2,[75]],
  ['MANSEHRA','Darband','31405002','Darband Adda','Adda',1,[25]],
  ['MANSEHRA','CITY NO 3','31402011','DHQ','Hospital',4,[451]],
  ['MANSEHRA','Lassan Nawab','31402023','Lassan Nawab Adda','Adda',1,[80]],
  ['MANSEHRA','Battal','31404002','Battal Toll Plaza','Toll Plaza',1,[95]],
  ['MANSEHRA','Atthar Shisha','31402001','Bakriyal Chowk','Chowk',1,[78]],
  ['MANSEHRA','Balakot','31401001','Balakot Adda','Adda',1,[73]],
  ['MANSEHRA','Bandi Shungli','31403001','Shungli Bazar','Market',1,[29]],
  ['MANSEHRA','City 2','31402010','Chakia Road','Adda',1,[51]],
  ['MANSEHRA','Dilbori','31403006','Dilbori Check Post','Check Post',1,[51]],
  ['MANSEHRA','City No 4','31402012','Khawari Adda','Adda',1,[24]]
 ]
};
function cdTranScoped(){
 const DV={};CDLIVE.r.forEach(x=>{DV[x[0]]=x[1];});
 const ok=o=>(!CDY.div||DV[o[0]]===CDY.div)&&(!CDY.dist.size||CDY.dist.has(o[0]))
  &&(CDY.camp!=='DEC-26-1'||CDY.mod==='all'||(CDY.mod==='ext'?CDEXT.test(o[0]):!CDEXT.test(o[0])));
 return {reg:CTRAN.reg.filter(ok),spots:CTRAN.spots.filter(ok)};
}
function cdRenderTran(){
 const card=el('cdTranCard');if(!card)return;
 const isDec=CDY.camp==='DEC-26-1';
 card.style.display=isDec?'':'none';
 if(!isDec)return;
 const T=cdTranScoped(),reg=T.reg,sp=T.spots;
 const isDone=r=>/^\s*done\s*$/i.test(r[4]);
 const done=reg.filter(isDone),rest=reg.filter(r=>!isDone(r));
 const bT=b=>reg.filter(r=>r[3]===b).reduce((a,r)=>a+r[1],0),bM=b=>reg.filter(r=>r[3]===b).reduce((a,r)=>a+r[2],0);
 const tT=reg.reduce((a,r)=>a+r[1],0),tM=reg.reduce((a,r)=>a+r[2],0);
 const spT=sp.reduce((a,r)=>a+r[5],0),dT=sp.reduce((a,r)=>a+r[6].reduce((x,v)=>x+v,0),0);
 const dayN=sp.length?Math.max.apply(null,sp.map(r=>r[6].length)):0;
 el('cdTranCnt').textContent=reg.length+' district lines \u00b7 '+sp.length+' approved spots';
 el('cdTranSrc').textContent='register read '+CTRAN.read;
 el('cdTranKpis').innerHTML=
  cdKpi('Approved transit teams',fmt(tT),fmt(bT('MT'))+' on the 6-extra-day MT schedule \u00b7 '+fmt(bT('SMT'))+' on the 3-extra-day SMT/CBV schedule')
 +cdKpi('Team members',fmt(tM),'as listed against the '+reg.length+' district lines')
 +cdKpi('Lines marked done',fmt(done.length)+' / '+reg.length,rest.length?rest.map(r=>DNAME(r[0])+' \u201c'+r[4]+'\u201d').join(' \u00b7 '):'every line marked done')
 +cdKpi('Spots with coverage filed',fmt(sp.length),sp.length?(DNAME(sp[0][0])+' \u00b7 day '+dayN+' of 10 filed'):'none in this scope')
 +cdKpi('Coverage recorded so far',sp.length?fmt(dT):'\u2013',spT?((dT/spT).toFixed(1)+' per team \u00b7 '+fmt(spT)+' teams at the spots'):'no spot has filed a figure');
 const regRows=reg.map(r=>({d:r[0],b:r[3],t:r[1],m:r[2],s:r[4]}));
 drawTable('tCDayT1',[
  {k:'d',l:'District',f:r=>'<b>'+esc(DNAME(r.d))+'</b>'},
  {k:'b',l:'Schedule',f:r=>r.b==='MT'?'6 extra days \u00b7 MT areas':'3 extra days \u00b7 SMT/CBV areas'},
  {k:'t',l:'Teams',n:1,f:r=>fmt(r.t)},
  {k:'m',l:'Members',n:1,f:r=>fmt(r.m)},
  {k:'s',l:'Status (register cell)',f:r=>esc(r.s)}
 ],regRows,'t',-1,'No transit line matches this scope',
  {cell:{d:'Total \u2014 '+regRows.length+' district lines',b:'',t:fmt(tT),m:fmt(tM),s:''}});
 const spRows=sp.map(r=>{const o={d:r[0],u:r[1],c:r[2],sp:r[3],ty:r[4],t:r[5]};
  for(let i=0;i<10;i++)o['d'+(i+1)]=r[6][i]!=null?r[6][i]:null;
  o.tot=r[6].reduce((a,v)=>a+v,0);return o;});
 const cols=[{k:'sp',l:'Approved spot',f:r=>'<b>'+esc(r.sp)+'</b>'},
  {k:'ty',l:'Type',f:r=>esc(r.ty)},
  {k:'u',l:'UC',f:r=>esc(r.u)+' <span class="cnt">'+esc(r.c)+'</span>'},
  {k:'t',l:'Teams',n:1,f:r=>fmt(r.t)}];
 for(let i=1;i<=10;i++)cols.push({k:'d'+i,l:'Day '+i,n:1,f:r=>r['d'+i]==null?'\u2013':fmt(r['d'+i])});
 cols.push({k:'tot',l:'Total',n:1,f:r=>'<b>'+fmt(r.tot)+'</b>'});
 const cTot={cell:{sp:'Total \u2014 '+sp.length+' spots',ty:'',u:'',t:fmt(spT)}};
 for(let i=1;i<=10;i++)cTot.cell['d'+i]=sp.some(r=>r[6][i-1]!=null)?fmt(sp.reduce((a,r)=>a+(r[6][i-1]||0),0)):'';
 cTot.cell.tot=sp.length?fmt(dT):'';
 drawTable('tCDayT2',cols,spRows,'tot',-1,'No approved spot matches this scope',cTot);
 el('cdTranCap').innerHTML='<b>What this is.</b> The register approves '+fmt(tT)+' transit teams ('+fmt(tM)+' members) for the 10-day SIA: '
  +fmt(bT('MT'))+' teams on the 6-extra-day MT schedule in '+reg.filter(r=>r[3]==='MT').length+' districts, and '+fmt(bT('SMT'))+' on the 3-extra-day SMT/CBV schedule in '+reg.filter(r=>r[3]==='SMT').map(r=>DNAME(r[0])).join(' and ')+'. '
  +(sp.length?('Day-wise coverage has been filed for '+sp.length+' spots, all in '+DNAME(sp[0][0])+': '+fmt(spT)+' teams recording '+fmt(dT)+' on day '+dayN+' ('+(dT/spT).toFixed(1)+' per team). '):'No spot has filed a coverage figure yet. ')
  +'The status column is the register\u2019s own cell, shown as written'+(rest.length?' \u2014 '+rest.map(r=>DNAME(r[0])+', \u201c'+r[4]+'\u201d').join('; ')+'.':'.')
  +' These are the register\u2019s spot figures, not the portal\u2019s district coverage, so they are kept out of the table above and never added into it. Source: the owner-shared \u201c10 days SIA Transit\u201d spreadsheet, both tabs, read '+CTRAN.read+'.';
}
'''
rep('function cdRenderKpis(R){', JS + 'function cdRenderKpis(R){', "render js")

rep('cdRenderKpis(R);cdRenderD(R);cdRenderU(R);cdCharts(R);cdInsights(R);cdMap(R);',
    'cdRenderKpis(R);cdRenderD(R);cdRenderU(R);cdCharts(R);cdInsights(R);cdMap(R);cdRenderTran();', "render call")

WB = r'''  const tr=cdTranScoped(),wt=wb.addWorksheet('Transit teams');
  cdXlHead(wt,'Special approved transit teams \u2014 register','Owner-shared \u201c10 days SIA Transit\u201d spreadsheet, both tabs, read '+CTRAN.read+'. '+tr.reg.length+' district lines in scope.');
  cdXlTbl(wt,['District','Schedule','Teams','Members','Status'],tr.reg.map(r=>[DNAME(r[0]),r[3]==='MT'?'6 extra days \u2014 MT areas':'3 extra days \u2014 SMT/CBV areas',r[1],r[2],r[4]]));
  const wts=wb.addWorksheet('Transit spot coverage');
  cdXlHead(wts,'Day-wise coverage at the approved transit spots',tr.spots.length+' spots in scope \u00b7 a blank day is one the register has not filed yet');
  {const H2=['District','UC','UC code','Spot','Type','Teams'];
   for(let i=1;i<=10;i++)H2.push('Day '+i);
   H2.push('Total');
   cdXlTbl(wts,H2,tr.spots.map(r=>{const row=[DNAME(r[0]),r[1],r[2],r[3],r[4],r[5]];
    for(let i=0;i<10;i++)row.push(r[6][i]!=null?r[6][i]:'');
    row.push(r[6].reduce((a,v)=>a+v,0));return row;}));}
'''
rep("""  const u=cdUcSheet(),wu=wb.addWorksheet('UC table');
  cdXlHead(wu,cdCampOf().l+' \\u2014 UC table',u.rows.length+' UCs in view \\u00b7 '+(isDec?'ICM cluster findings at UC grain':'complete-round admin UC rows'));
  cdXlTbl(wu,u.H,u.rows);
""", """  const u=cdUcSheet(),wu=wb.addWorksheet('UC table');
  cdXlHead(wu,cdCampOf().l+' \\u2014 UC table',u.rows.length+' UCs in view \\u00b7 '+(isDec?'ICM cluster findings at UC grain':'complete-round admin UC rows'));
  cdXlTbl(wu,u.H,u.rows);
""" + WB, "workbook")

DECK = r'''  // 7 special approved transit teams
  {
   const T=cdTranScoped(),reg=T.reg,sp=T.spots;
   const isD=r=>/^\s*done\s*$/i.test(r[4]);
   const doneN=reg.filter(isD).length,rest=reg.filter(r=>!isD(r));
   const bT=b=>reg.filter(r=>r[3]===b).reduce((a,r)=>a+r[1],0),bM=b=>reg.filter(r=>r[3]===b).reduce((a,r)=>a+r[2],0);
   const spT=sp.reduce((a,r)=>a+r[5],0),dT=sp.reduce((a,r)=>a+r[6].reduce((x,v)=>x+v,0),0);
   const dayN=sp.length?Math.max.apply(null,sp.map(r=>r[6].length)):0;
   sl=p.addSlide();sl.background={color:'FFFFFF'};
   head(sl,'Special approved transit teams','Owner-shared \u201c10 days SIA Transit\u201d register \u00b7 read '+CTRAN.read+' \u00b7 '+cdScopeLabel());
   sl.addTable([['Schedule','Teams','Members'],['6 extra days \u2014 MT areas',fmt(bT('MT')),fmt(bM('MT'))],['3 extra days \u2014 SMT/CBV areas',fmt(bT('SMT')),fmt(bM('SMT'))],['Total approved',fmt(bT('MT')+bT('SMT')),fmt(bM('MT')+bM('SMT'))]],
    {x:0.6,y:1.4,w:5.9,fontFace:F,fontSize:12,color:DARK,border:{type:'solid',color:'E2E8F0',pt:0.5},rowH:0.44,fill:{color:'FFFFFF'},align:'left'});
   sl.addText('Day-wise coverage at the approved spots',{x:0.6,y:3.55,w:5.9,h:0.32,fontFace:F,fontSize:12,bold:true,color:TEAL});
   sl.addText(sp.length?(sp.length+' spots \u00b7 '+fmt(spT)+' teams \u00b7 '+fmt(dT)+' recorded on day '+dayN+' ('+(dT/spT).toFixed(1)+' per team)\nAll in '+DNAME(sp[0][0])):'No spot coverage filed yet',
    {x:0.6,y:3.9,w:5.9,h:1.1,fontFace:F,fontSize:11.5,color:DARK,valign:'top'});
   sl.addText('The register',{x:6.9,y:1.4,w:5.85,h:0.32,fontFace:F,fontSize:12,bold:true,color:TEAL});
   sl.addText(reg.length+' district lines: '+doneN+' marked done, '+rest.length+' not ('+rest.map(r=>DNAME(r[0])+', \u201c'+r[4]+'\u201d').join('; ')+').',
    {x:6.9,y:1.75,w:5.85,h:1.2,fontFace:F,fontSize:11.5,color:DARK,valign:'top'});
   sl.addText('Coverage is filed spot by spot against the approved list and accumulates to a 10-day total. These are the register\u2019s own spot figures and are kept out of the district coverage table.',
    {x:6.9,y:2.95,w:5.85,h:1.6,fontFace:F,fontSize:11.5,color:DARK,valign:'top'});
  }
  // 8 sources
'''
rep('  // 7 sources\n', DECK, "deck slide")

rep("+'Still missed = still not available + still refusals + leftover. Coverage = vaccinated \\u00f7 overall target.\\n\\n'",
    "+'Special approved transit teams: the owner-shared \\u201c10 days SIA Transit\\u201d spreadsheet (approved teams and district-wise tabs), read '+CTRAN.read+'; day-wise coverage has been filed for the Mansehra spots only so far.\\n\\n'\n   +'Still missed = still not available + still refusals + leftover. Coverage = vaccinated \\u00f7 overall target.\\n\\n'",
    "deck sources")

rep("L.push('ICM household-cluster findings: IDIMS form 11. MPQA checklist: the campaign checklist. Team, fixed-site, transit and supervisor monitoring: NEOC intra-campaign exports of 12-Dec-2026 19:09\\u201319:11 PKT. UCs started: district morning sheet, read by this dashboard.');",
    "L.push('ICM household-cluster findings: IDIMS form 11. MPQA checklist: the campaign checklist. Team, fixed-site, transit and supervisor monitoring: NEOC intra-campaign exports of 12-Dec-2026 19:09\\u201319:11 PKT. UCs started: district morning sheet, read by this dashboard.');\n L.push('Special approved transit teams: the owner-shared \\u201c10 days SIA Transit\\u201d spreadsheet, approved-teams and district-wise tabs, read '+CTRAN.read+'. Teams and members are the approved register; day-wise figures are spot coverage filed against those approved spots and are not part of the district or division tables.');",
    "readme")

assert "\r" not in s
s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
out = io.open(P, encoding="utf-8", newline="").read()
print("OK chars", len(out), "CRLF", out.count("\r\n"), "LF", out.count("\n"), "origCRLF", nCRLF)
