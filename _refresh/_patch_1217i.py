# -*- coding: utf-8 -*-
"""Add a "Total" basis to the Daily analysis Day picker.

The owner asked for the section to read as total coverage till date as well as day-wise:
"add total days option as well in Daily analysis section so if someone wants to see total
coverage till date... Right now it is day wise and its fine as well".

So CDY.dayBasis gains 0 = every filed day, and every day-scoped surface (KPI strip, district
table, CSV/Excel, maps, insights, WhatsApp summary, deck, A4 brief) follows it through helpers.
Day-wise output is unchanged: with a numeric day selected each new expression reduces to the
figure and the label that were there before.

Arithmetic that drove the design, proved on the installed CDLIVE (17-Dec 2026 13:09, day 5):
  - vo == v1+v2+v3+v4+v5 for all 37 districts, and the top-level hp/hv == hp1..5 / hv1..5 sums,
    so at the total span the cumulative figure IS the filed total the table already shows.
  - cdDayPlan(R,n) caps at each district's full target, so "cumulative / plan through the last
    filed day" is arithmetically equal to coverage.  Nothing is dressed up as a new ratio: the
    day-plan card and pace slide are dropped under Total, and the day-vs-daily column becomes an
    average-day fill (cumulative / (days that district filed x its daily target)) which stays
    distinct for districts that did not run all their days (Bannu filed one day only).

Run with --apply to write; without it, only the report is printed.
"""
import io
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')

HELPERS = r'''const cdActD=r=>CDEXT.test(r.d)?5:3;
function cdDayFiled(){return Math.max(1,Math.min(5,CDLIVE.day||1));}
function cdIsTotal(){return CDY.camp==='DEC-26-1'&&CDY.dayBasis===0;}
function cdDayN(){return cdIsTotal()?cdDayFiled():(CDY.dayBasis>=1?CDY.dayBasis:1);}
function cdSpanTxt(){return cdIsTotal()?('days 1\u2013'+cdDayFiled()):('day '+cdDayN());}
function cdDaysRan(r){let n=0;for(let i=1;i<=5;i++){if((r['v'+i]||0)>0||(r['hp'+i]||0)>0)n++;}return n;}
function cdDayValOf(r){if(!r)return null;return cdIsTotal()?cdDyVal(r,cdDayFiled()):cdDayInc(r,cdDayN());}
function cdDayFillPct(r){
 const v=cdDayValOf(r);if(v==null)return null;
 const dt=(r&&r.tg)?r.tg/cdActD(r):0;if(!dt)return null;
 const n=cdIsTotal()?cdDaysRan(r):1;
 return n?v/(dt*n)*100:null;
}
function cdDayFillDen(R){return R.reduce((a,r)=>a+((r.tg?r.tg/cdActD(r):0)*(cdIsTotal()?cdDaysRan(r):1)),0);}
function cdHhOf(L){
 if(cdIsTotal()){const n=cdDayFiled();let p=0,v=0;for(let i=1;i<=n;i++){p+=(L['hp'+i]||0);v+=(L['hv'+i]||0);}return [p,v];}
 const n=cdDayN();return n<=5?[(L['hp'+n]||0),(L['hv'+n]||0)]:[null,null];
}'''

Q = "'"

PAIRS = [
    ('helpers', r'const cdActD=r=>CDEXT.test(r.d)?5:3;', HELPERS),

    # ---------- rows: household figures follow the selected basis ----------
    ('cdScoped hh', r'''   const dN=CDY.dayBasis||1;
   const hpD=dN<=5?(L['hp'+dN]||0):null, hvD=dN<=5?(L['hv'+dN]||0):null;''',
     r'''   const hh=cdHhOf(L),hpD=hh[0],hvD=hh[1];'''),

    # ---------- the picker itself ----------
    ('cdFillDay', r''' const D=8;
 if(!(CDY.dayBasis>=1&&CDY.dayBasis<=D))CDY.dayBasis=1;
 s.innerHTML=[...Array(D)].map((_,i)=>{const d=i+1;''',
     r''' const D=8,fd=cdDayFiled();
 if(!(CDY.dayBasis===0||(CDY.dayBasis>=1&&CDY.dayBasis<=D)))CDY.dayBasis=1;
 s.innerHTML='<option value="0">Total \u2014 days 1-'+fd+' filed</option>'
  +[...Array(D)].map((_,i)=>{const d=i+1;'''),

    # ---------- KPI strip ----------
    ('kpis basis', r''' const dayN=CDY.dayBasis||1;
 const dailyT=S(r=>r.tg?r.tg/cdActD(r):0);
 const dayOK=dayN>=1&&dayN<=5;
 const dayV=dayOK?S(r=>cdDayInc(r,dayN)):null;
 const dcov=(dailyT&&dayOK)?dayV/dailyT*100:null;''',
     r''' const dayN=cdDayN();
 const dailyT=S(r=>r.tg?r.tg/cdActD(r):0);
 const dayOK=!cdIsTotal()&&dayN>=1&&dayN<=5;
 const dayV=dayOK?S(r=>cdDayInc(r,dayN)):null;
 const dcov=(dailyT&&dayOK)?dayV/dailyT*100:null;
 const hhP=S(r=>r.hp),hhV=S(r=>r.hv),hhK=hhP?hhV/hhP*100:null;'''),

    ('kpis day card', r''' +(isDec?cdKpi('Day-'+dayN+' filed vs daily target',dcov==null?'\u2013':'<b>'+dcov.toFixed(1)+'%</b>',(dayOK?cdNum(dayV)+' filed on day '+dayN+' \u00b7 ':'day '+dayN+' not filed yet \u00b7 ')+'daily target '+cdNum(Math.round(dailyT))+' \u00b7 each district\u2019s overall target over its 3 active days (5 in Peshawar & Khyber)'):'')''',
     r''' +(isDec?(cdIsTotal()
   ?cdKpi('Households visited \u2014 days 1\u2013'+cdDayFiled(),hhK==null?'\u2013':'<b>'+hhK.toFixed(1)+'%</b>',cdNum(hhV)+' of '+cdNum(hhP)+' houses planned, every filed day added up \u00b7 at this span the plan for the days run is each district\u2019s full target, so the day-plan card would repeat the coverage card and is not drawn')
   :cdKpi('Day-'+dayN+' filed vs daily target',dcov==null?'\u2013':'<b>'+dcov.toFixed(1)+'%</b>',(dayOK?cdNum(dayV)+' filed on day '+dayN+' \u00b7 ':'day '+dayN+' not filed yet \u00b7 ')+'daily target '+cdNum(Math.round(dailyT))+' \u00b7 each district\u2019s overall target over its 3 active days (5 in Peshawar & Khyber)')):'')'''),

    # ---------- district table ----------
    ('renderD basis', r'''function cdRenderD(R){
 const m=CDRKD[CDY.rkD];
 const isDec=CDY.camp==='DEC-26-1';
 const dayN=CDY.dayBasis||1;''',
     r'''function cdRenderD(R){
 const m=CDRKD[CDY.rkD];
 const isDec=CDY.camp==='DEC-26-1';
 const dayN=cdDayN();'''),

    ('dcov column', r'''  ...(isDec?[{k:'dcov',l:'Day-'+dayN+' vs daily',n:1,f:r=>{const d=r.tg?r.tg/cdActD(r):0,v=cdDayInc(r,dayN);return (d&&v!=null)?(v/d*100).toFixed(1)+'%':'\u2013';},sv:r=>{const d=r.tg?r.tg/cdActD(r):0,v=cdDayInc(r,dayN);return (d&&v!=null)?v/d*100:null;},tt:'Vaccinated on the selected day \u00f7 the daily target \u00b7 that day\u2019s own figure, not cumulative'}]:[]),''',
     r'''  ...(isDec?[{k:'dcov',l:cdIsTotal()?'Avg day vs daily':('Day-'+dayN+' vs daily'),n:1,f:r=>{const v=cdDayFillPct(r);return v==null?'\u2013':v.toFixed(1)+'%';},sv:r=>cdDayFillPct(r),tt:cdIsTotal()?'Cumulative filed \u00f7 (the days this district filed \u00d7 its daily target) \u00b7 the average fill of one campaign day, not a single day\u2019s figure':'Vaccinated on the selected day \u00f7 the daily target \u00b7 that day\u2019s own figure, not cumulative'}]:[]),'''),

    ('dtot row', r''' if(isDec){tot.cell.dt=cdNum(Math.round(sDt));const dayV=R.reduce((a,r)=>a+(cdDayInc(r,dayN)||0),0);tot.cell.dcov=(sDt&&dayN<=5)?'<b>'+(dayV/sDt*100).toFixed(1)+'%</b>':'\u2013';}''',
     r''' if(isDec){tot.cell.dt=cdNum(Math.round(sDt));const dayV=R.reduce((a,r)=>a+(cdDayValOf(r)||0),0),sDn=cdDayFillDen(R);tot.cell.dcov=(sDn&&(cdIsTotal()||dayN<=5))?'<b>'+(dayV/sDn*100).toFixed(1)+'%</b>':'\u2013';}'''),

    ('dcap column note', r'''; the Day-'+dayN+' vs daily column sets that day\u2019s own vaccinations against it.''',
     r'''; '+(cdIsTotal()?'Avg day vs daily sets the cumulative figure against one daily target for every day that district filed':'the Day-'+dayN+' vs daily column sets that day\u2019s own vaccinations against it')+'.'''),

    # ---------- defaults inside the day helpers ----------
    ('cdDyVal default', r''' n=n||CDY.dayBasis||1;if(n<1)return null;''', r''' n=n||cdDayN();if(n<1)return null;'''),
    ('cdDayInc default', r''' n=n||CDY.dayBasis||1;if(n<1||n>5)return null;''', r''' n=n||cdDayN();if(n<1||n>5)return null;'''),
    ('cdDyCum default', r''' n=n||CDY.dayBasis||1;
 return R.reduce(function(a,r){return a+(cdDyVal(r,n)||0);},0);''',
     r''' n=n||cdDayN();
 return R.reduce(function(a,r){return a+(cdDyVal(r,n)||0);},0);'''),

    # ---------- district CSV / Excel sheet ----------
    ('sheet basis', r'''function cdDistSheet(R){
 const r1=v=>v==null?'':Math.round(v*100)/100;
 const isDec=CDY.camp==='DEC-26-1',dayN=CDY.dayBasis||1;''',
     r'''function cdDistSheet(R){
 const r1=v=>v==null?'':Math.round(v*100)/100;
 const isDec=CDY.camp==='DEC-26-1',dayN=cdDayN(),tot=cdIsTotal(),spanN=cdDayFiled();'''),
    ('sheet header', r'''isDec?['Day-'+dayN+' vaccinated','Day-'+dayN+' vs daily target %']:[],['Same-day HH coverage %',''',
     r'''isDec?[tot?('Total vaccinated, days 1\u2013'+spanN):('Day-'+dayN+' vaccinated'),tot?'Average day vs daily target %':('Day-'+dayN+' vs daily target %')]:[],[tot?('Household coverage, days 1\u2013'+spanN+' %'):'Same-day HH coverage %','''),
    ('sheet rows', r''' const rows=R.map(r=>{const dt=r.tg?r.tg/cdActD(r):null;const iv=isDec?cdDayInc(r,dayN):null;''',
     r''' const rows=R.map(r=>{const dt=r.tg?r.tg/cdActD(r):null;const iv=isDec?cdDayValOf(r):null;'''),
    ('sheet row pct', r'''.concat(isDec?[r1(dt)]:[],[r.vo,r1(r.cov)],isDec?[iv==null?'':iv,r1(dt&&iv!=null?iv/dt*100:null)]:[],[r1(r.sd),''',
     r'''.concat(isDec?[r1(dt)]:[],[r.vo,r1(r.cov)],isDec?[iv==null?'':iv,r1(cdDayFillPct(r))]:[],[r1(r.sd),'''),

    # ---------- insights ----------
    ('insight hh', r'''   out.push({h:'Same-day household coverage',
    t:'teams reached '+fmt(hv)+' of the '+fmt(hp)+' houses planned on day '+(CDY.dayBasis||1)+' ('+(hv/hp*100).toFixed(1)+'%)'''+Q,
     r'''   out.push({h:cdIsTotal()?('Household coverage, days 1\u2013'+cdDayFiled()):'Same-day household coverage',
    t:'teams reached '+fmt(hv)+' of the '+fmt(hp)+' houses planned '+(cdIsTotal()?('across days 1\u2013'+cdDayFiled()):('on day '+cdDayN()))+' ('+(hv/hp*100).toFixed(1)+'%)'''+Q),

    # ---------- indicators, maps, lines ----------
    ('mind sd label', r''' sd:{l:'Same-day household coverage',hi:1,v:r=>r.sd,f:v=>v.toFixed(1)+'%',dec:1},''',
     r''' sd:{get l(){return cdIsTotal()?('Household coverage, days 1\u2013'+cdDayFiled()):'Same-day household coverage';},hi:1,v:r=>r.sd,f:v=>v.toFixed(1)+'%',dec:1},'''),
    ('mind keys', r'''const cdMindKeys=()=>Object.keys(CDMIND).filter(k=>!(CDY.camp==='DEC-26-1'&&k==='left')&&(CDY.camp==='DEC-26-1'||!CDMIND[k].dec));''',
     r'''const cdMindKeys=()=>Object.keys(CDMIND).filter(k=>!(CDY.camp==='DEC-26-1'&&k==='left')&&!(cdIsTotal()&&k==='dtp')&&(CDY.camp==='DEC-26-1'||!CDMIND[k].dec));'''),
    ('map caption', r'''Coverage, same-day household coverage (houses visited \u00f7 houses planned on the selected day) and the still-missed split are '''+Q,
     r'''Coverage, '+(cdIsTotal()?'household coverage (houses visited \u00f7 houses planned across every filed day)':'same-day household coverage (houses visited \u00f7 houses planned on the selected day)')+' and the still-missed split are '''+Q),
    ('line lbl', r'''const CDLINE_LBL={cov:'80% coverage line',dtp:'90% of the day plan',sd:'70% same-day line',''',
     r'''const CDLINE_LBL={cov:'80% coverage line',dtp:'90% of the day plan',get sd(){return cdIsTotal()?('70% line, days 1\u2013'+cdDayFiled()):'70% same-day line';},'''),
    ('line short', r'''const CDLINE_SHORT={cov:'Coverage',dtp:'vs day plan',sd:'Same-day',recall:'Recall',''',
     r'''const CDLINE_SHORT={cov:'Coverage',dtp:'vs day plan',get sd(){return cdIsTotal()?'HH, all days':'Same-day';},recall:'Recall','''),
    ('cdPace n', r''' const n=CDY.dayBasis||1,v=cdDyVal(r,n),q=cdDayPlan([r],n);''', r''' const n=cdDayN(),v=cdDyVal(r,n),q=cdDayPlan([r],n);'''),
    ('indAgg dtp', r''' if(k==='dtp'){const n=CDY.dayBasis||1,''', r''' if(k==='dtp'){const n=cdDayN(),'''),

    # ---------- workbook read-me ----------
    ('readme hh', r''' L.push('Same-day household coverage = houses visited \u00f7 houses planned on the selected day, from the export\u2019s daily rows.');''',
     r''' L.push(cdIsTotal()?('Household coverage = houses visited \u00f7 houses planned across days 1\u2013'+cdDayFiled()+', from the export\u2019s daily rows.'):'Same-day household coverage = houses visited \u00f7 houses planned on the selected day, from the export\u2019s daily rows.');'''),
    ('readme cols', r'''the Day-N plan card is cumulative filed through day N \u00f7 plan through day N.'
  :'Still missed = still not available''',
     r'''the Day-N plan card is cumulative filed through day N \u00f7 plan through day N.'+(cdIsTotal()?' With Total selected the day columns carry every filed day together: the cumulative figure, the average fill of one campaign day, and household coverage across days 1\u2013'+cdDayFiled()+'. At that span the plan is each district\u2019s full target, so pace and coverage are one number.':'')
  :'Still missed = still not available'''),

    # ---------- deck ----------
    ('deck basis', r'''  const plan=isDec?cdDayPlan(R,CDY.dayBasis||1):0;
  const vN=isDec?cdDyCum(R,CDY.dayBasis||1):vo;
  const pace=plan?vN/plan*100:null;''',
     r'''  const plan=isDec?cdDayPlan(R,cdDayN()):0;
  const vN=isDec?cdDyCum(R,cdDayN()):vo;
  const pace=plan?vN/plan*100:null;
  const hhP=isDec?sum('hp'):0,hhV=isDec?sum('hv'):0,hhK=hhP?hhV/hhP*100:null;'''),

    ('deck cover box', r'''  sl.addText(isDec?('FILED VS THE DAY-'+CDY.dayBasis+' PLAN'):'STILL MISSED',''',
     r'''  sl.addText(isDec?(cdIsTotal()?'HOUSEHOLDS VISITED':('FILED VS THE DAY-'+cdDayN()+' PLAN')):'STILL MISSED','''),
    ('deck cover val', r'''  sl.addText(isDec?(pace==null?'\u2013':pace.toFixed(1)+'%'):fmt(sm),
   {x:9.70,y:3.60,w:2.75,h:0.55,fontFace:F,fontSize:24,bold:true,color:WHITE});
  sl.addText(isDec?(fmt(vN)+' of '+fmt(Math.round(plan))+' planned by day '+CDY.dayBasis):(fmt(sm)+' children still missed'),''',
     r'''  sl.addText(isDec?(cdIsTotal()?(hhK==null?'\u2013':hhK.toFixed(1)+'%'):(pace==null?'\u2013':pace.toFixed(1)+'%')):fmt(sm),
   {x:9.70,y:3.60,w:2.75,h:0.55,fontFace:F,fontSize:24,bold:true,color:WHITE});
  sl.addText(isDec?(cdIsTotal()?(fmt(hhV)+' of '+fmt(hhP)+' houses planned, days 1\u2013'+cdDayFiled()):(fmt(vN)+' of '+fmt(Math.round(plan))+' planned by day '+cdDayN())):(fmt(sm)+' children still missed'),'''),

    ('deck exec tile', r'''   [isDec?('FILED VS DAY-'+CDY.dayBasis+' PLAN'):'DISTRICTS IN VIEW',
    isDec?(pace==null?'\u2013':pace.toFixed(1)+'%'):String(R.length),
    isDec?fmt(vN)+' of '+fmt(Math.round(plan))+' planned':('of '+cdDistBase().length+' in the register'),
    isDec?(pace==null?AMB:(pace<90?RED:pace<100?AMB:GRN)):INK],''',
     r'''   [isDec?(cdIsTotal()?'HOUSEHOLDS VISITED':('FILED VS DAY-'+cdDayN()+' PLAN')):'DISTRICTS IN VIEW',
    isDec?(cdIsTotal()?(hhK==null?'\u2013':hhK.toFixed(1)+'%'):(pace==null?'\u2013':pace.toFixed(1)+'%')):String(R.length),
    isDec?(cdIsTotal()?(fmt(hhV)+' of '+fmt(hhP)+' houses'):(fmt(vN)+' of '+fmt(Math.round(plan))+' planned')):('of '+cdDistBase().length+' in the register'),
    isDec?(cdIsTotal()?(hhK==null?AMB:(hhK<80?RED:hhK<90?AMB:GRN)):(pace==null?AMB:(pace<90?RED:pace<100?AMB:GRN))):INK],'''),

    ('deck exec hl', r'''    +(isDec&&pace!=null?' and '+pace.toFixed(1)+'% of the day-'+CDY.dayBasis+' plan':'')+'.'));''',
     r'''    +(isDec&&cdIsTotal()?(hhK!=null?(' and houses were reached in '+hhK.toFixed(1)+'% of the visits planned across days 1\u2013'+cdDayFiled()):'')
      :(isDec&&pace!=null?(' and '+pace.toFixed(1)+'% of the day-'+cdDayN()+' plan'):''))+'.'));'''),

    ('deck 3 slide hl', r'''   +(isDec?'Coverage is filed against the full-round target; pace against the day plan is the next slide.'
    :'The round closed at ''',
     r'''   +(isDec?(cdIsTotal()?'Coverage is filed against the full-round target; at the total span the plan through every filed day is that same target, so no separate pace slide is built.'
     :'Coverage is filed against the full-round target; pace against the day plan is the next slide.')
    :'The round closed at '''),

    ('deck hh slide head', r'''   chrome(sl,'Same-day household coverage','Houses visited \u00f7 houses planned on day '+nd+' \u00b7 IDIMS daily rows');''',
     r'''   chrome(sl,cdIsTotal()?('Household coverage, days 1\u2013'+cdDayFiled()):'Same-day household coverage','Houses visited \u00f7 houses planned on '+cdSpanTxt()+' \u00b7 IDIMS daily rows');'''),
    ('deck hh tile', r'''    ['SAME-DAY HOUSEHOLD %',''', r'''    [cdIsTotal()?'HOUSEHOLDS VISITED':'SAME-DAY HOUSEHOLD %','''),
    ('deck hh lowest', r"""sdLow?sdLow.v.toFixed(1)+'% visited today':'\u2013',RED]""",
     r"""sdLow?sdLow.v.toFixed(1)+'% '+(cdIsTotal()?'of planned visits':'visited today'):'\u2013',RED]"""),
    ('deck hh sec', r"""   sec(sl,'The 16 lowest districts on same-day household coverage',2.30);""",
     r"""   sec(sl,'The 16 lowest districts on '+(cdIsTotal()?('household coverage, days 1\u2013'+cdDayFiled()):'same-day household coverage'),2.30);"""),
    ('deck hh chart', r"""   if(sdRows.length)sl.addChart(p.ChartType.bar,[{name:'Same-day HH %',""",
     r"""   if(sdRows.length)sl.addChart(p.ChartType.bar,[{name:cdIsTotal()?'HH % (all days)':'Same-day HH %',"""),
    ('deck hh hl', r"""    ?(sdRows.filter(o=>o.v<80).length+' of '+sdRows.length+' districts with a daily column visited under 80% of today\u2019s planned houses; '""",
     r"""    ?(sdRows.filter(o=>o.v<80).length+' of '+sdRows.length+' districts with a daily column visited under 80% of '+(cdIsTotal()?('the houses planned across days 1\u2013'+cdDayFiled()):'today\u2019s planned houses')+'; '"""),
    ('deck hh hl2', r"""      +'A low same-day % with high overall coverage means the houses are counted but not all planned visits are filed today.')""",
     r"""      +(cdIsTotal()?'A low cumulative household % with high overall coverage means the houses are counted but not every planned visit is filed.'
        :'A low same-day % with high overall coverage means the houses are counted but not all planned visits are filed today.'))"""),

    ('deck pace guard', r'''  // 4 pace against the plan (Dec) or division roll-up (Nov)
  if(isDec){
   const paceRows=''',
     r'''  // 4 pace against the plan (Dec, single day) or division roll-up (Nov)
  if(isDec){
   if(!cdIsTotal()){
   const paceRows='''),
    ('deck pace end', r'''    :('Every district with a plan is at or above 90% of the day-'+CDY.dayBasis+' plan. Hold capacity where it is.'));
  }else{''',
     r'''    :('Every district with a plan is at or above 90% of the day-'+CDY.dayBasis+' plan. Hold capacity where it is.'));
   }
  }else{'''),

    # ---------- deck appendix ledger ----------
    ('led den', r'''  const ledDt=isDec?R.reduce((a,r)=>a+(r.tg?r.tg/cdActD(r):0),0):0;''', r'''  const ledDt=isDec?cdDayFillDen(R):0;'''),
    ('led dayv', r'''  const ledDayV=R.reduce((a,r)=>a+(cdDayInc(r,CDY.dayBasis||1)||0),0);''',
     r'''  const ledDayV=R.reduce((a,r)=>a+(cdDayValOf(r)||0),0);'''),
    ('led cap', r'''    'Lowest coverage first \u00b7 '+(isDec?'coverage = vaccinated \u00f7 overall target; vs day = that day\u2019s vaccinations \u00f7 the day-'+CDY.dayBasis+' daily target':'complete-round register')''',
     r'''    'Lowest coverage first \u00b7 '+(isDec?(cdIsTotal()?'coverage = vaccinated \u00f7 overall target; avg day = cumulative filed \u00f7 (the days that district filed \u00d7 its daily target)':'coverage = vaccinated \u00f7 overall target; vs day = that day\u2019s vaccinations \u00f7 the day-'+CDY.dayBasis+' daily target'):'complete-round register')'''),
    ('led head', r'''Vaccinated','Coverage','vs day','Still missed''', r"""Vaccinated','Coverage',(cdIsTotal()?'avg day':'vs day'),'Still missed"""),
    ('led cell', r'''     isDec?(function(){const iv=cdDayInc(r,CDY.dayBasis||1);return rag((dv&&iv!=null)?iv/dv*100:null,90);})():body('\u2013',{align:'center',color:'8C948B',fill:{color:'F1F3EF'}}),''',
     r'''     isDec?rag(cdDayFillPct(r),90):body('\u2013',{align:'center',color:'8C948B',fill:{color:'F1F3EF'}}),'''),
    ('led total', r'''    isDec?body((ledDt&&(CDY.dayBasis||1)<=5)?(ledDayV/ledDt*100).toFixed(1)+'%':'\u2013',''',
     r'''    isDec?body((ledDt&&(cdIsTotal()||CDY.dayBasis<=5))?(ledDayV/ledDt*100).toFixed(1)+'%':'\u2013','''),

    ('deck sources', r'''   +'Same-day household coverage = houses visited \u00f7 houses planned on day '+CDY.dayBasis+', from the daily rows. Coverage vs the day plan = cumulative filed through day '+CDY.dayBasis+' \u00f7 the plan through day '+CDY.dayBasis+' (each district\u2019s target over its 3 active days, 5 in Peshawar and Khyber, capped at its full target); the district ledger\u2019s vs-day column is that day\u2019s own vaccinations \u00f7 the daily target.\n\n'''+Q,
     r'''   +(isDec
     ?(cdIsTotal()
       ?('This deck is built on the Total basis: every day-scoped figure is the days filed so far added up. Household coverage = houses visited \u00f7 houses planned across days 1\u2013'+cdDayFiled()+', from the daily rows. At that span the plan for the days run is each district\u2019s full target (over its 3 active days, 5 in Peshawar and Khyber), so pace against plan is the same number as coverage and no pace slide is built; the district ledger\u2019s avg-day column is the cumulative figure \u00f7 (the days that district filed \u00d7 its daily target).')
       :('Same-day household coverage = houses visited \u00f7 houses planned on day '+CDY.dayBasis+', from the daily rows. Coverage vs the day plan = cumulative filed through day '+CDY.dayBasis+' \u00f7 the plan through day '+CDY.dayBasis+' (each district\u2019s target over its 3 active days, 5 in Peshawar and Khyber, capped at its full target); the district ledger\u2019s vs-day column is that day\u2019s own vaccinations \u00f7 the daily target.'))
     :'The completed round has no day columns, so every coverage figure in this deck is the round total.')+'\n\n'''+Q),
    ('deck lines', r'''+(isDec?'. ':' + leftover. ')+'Working lines \u2014 coverage 80%, pace 90% of plan, same-day 70%, recall, checklist, support and MPQA 90% \u2014 are benchmarks for the push call, not official thresholds.\n\n'''+Q,
     r'''+(isDec?'. ':' + leftover. ')+(cdIsTotal()?'Working lines \u2014 coverage 80%, household 70%, recall, checklist, support and MPQA 90% \u2014 are benchmarks for the push call, not official thresholds.'
    :'Working lines \u2014 coverage 80%, pace 90% of plan, same-day 70%, recall, checklist, support and MPQA 90% \u2014 are benchmarks for the push call, not official thresholds.')+'\n\n'''+Q),

    # ---------- A4 brief ----------
    ('brief basis', r'''function cdBFacts(R){
 const isDec=CDY.camp==='DEC-26-1',dayN=CDY.dayBasis||1;''', r'''function cdBFacts(R){
 const isDec=CDY.camp==='DEC-26-1',dayN=cdDayN();'''),
    ('brief dayv', r''' F.dayV=isDec?R.reduce((a,r)=>a+(cdDayInc(r,dayN)||0),0):null;''',
     r''' F.dayV=isDec?R.reduce((a,r)=>a+(cdDayValOf(r)||0),0):null;
 F.tot=isDec?cdIsTotal():false;'''),
    ('brief dcov', r''' F.dcov=(isDec&&F.dt&&dayN<=5)?F.dayV/F.dt*100:null;''',
     r''' F.dDen=isDec?cdDayFillDen(R):null;
 F.dcov=(isDec&&F.dDen&&(cdIsTotal()||dayN<=5))?F.dayV/F.dDen*100:null;'''),
    ('brief tile', r'''  ...(isDec?[{k:'Day-'+F.dayN+' filed vs daily target',v:cdBPct(F.dcov,1),s:(F.dayN<=5''',
     r'''  ...(isDec?[{k:(F.tot?'Avg day vs daily target':('Day-'+F.dayN+' filed vs daily target')),v:cdBPct(F.dcov,1),s:(F.tot?('days 1\u2013'+cdDayFiled()+' filed '+fmt(F.dayV)+' \u00b7 daily target '+fmt(Math.round(F.dt))):(F.dayN<=5'''),
    ('brief tile tail', r'''('day '+F.dayN+' not filed yet \u00b7 daily target '+fmt(Math.round(F.dt))))}]:[]),''',
     r'''('day '+F.dayN+' not filed yet \u00b7 daily target '+fmt(Math.round(F.dt)))))}]:[]),'''),
    ('brief narr', r'''  +(isDec&&F.dcov!=null?'On day '+F.dayN+', '+fmt(F.dayV)+' children were vaccinated against a daily target of '+fmt(Math.round(F.dt))+' \u2014 each district\u2019s overall target over its 3 active campaign days, 5 in Peshawar and Khyber \u2014 '+cdBPct(F.dcov,1)+'. ':'')''',
     r'''  +(isDec&&F.dcov!=null?(F.tot?('Across days 1\u2013'+cdDayFiled()+' the campaign filed '+fmt(F.dayV)+' children, an average of '+cdBPct(F.dcov,1)+' of a daily target \u2014 each district\u2019s overall target over its 3 active campaign days, 5 in Peshawar and Khyber. ')
     :('On day '+F.dayN+', '+fmt(F.dayV)+' children were vaccinated against a daily target of '+fmt(Math.round(F.dt))+' \u2014 each district\u2019s overall target over its 3 active campaign days, 5 in Peshawar and Khyber \u2014 '+cdBPct(F.dcov,1)+'. ')):'')'''),
    ('brief signal', r''' if(isDec)out.push({s:'Same-day household coverage',v:cdBPct(F.sd,1),l:'\u2013',r:'Houses reached on day '+(F.dayN||CDLIVE.day||1)+' \u00f7 houses planned that day ('+fmt(F.hv)+' of '+fmt(F.hp)+').'});''',
     r''' if(isDec)out.push({s:(F.tot?('Household coverage, days 1\u2013'+cdDayFiled()):'Same-day household coverage'),v:cdBPct(F.sd,1),l:'\u2013',
  r:(F.tot?('Houses reached \u00f7 houses planned across days 1\u2013'+cdDayFiled()+' ('+fmt(F.hv)+' of '+fmt(F.hp)+').'):('Houses reached on day '+(F.dayN||CDLIVE.day||1)+' \u00f7 houses planned that day ('+fmt(F.hv)+' of '+fmt(F.hp)+').'))});'''),

    # ---------- caption + wiring ----------
    ('hint head', r"""  el('cdHint').innerHTML='<b>'+esc(cdScopeLabel())+'</b> \u00b7 '+(isDec?'day '+(CDLIVE.day||1):'complete round')+'. '""",
     r"""  el('cdHint').innerHTML='<b>'+esc(cdScopeLabel())+'</b> \u00b7 '+(isDec?(cdIsTotal()?('total \u2014 days 1\u2013'+cdDayFiled()+' filed, campaign at day '+(CDLIVE.day||1)):('day '+(CDLIVE.day||1))):'complete round')+'. '"""),
    ('hint body', r"""capped at its full target). Same-day household coverage = houses visited \u00f7 houses planned on the selected day, from the export\u2019s daily rows. ICM household-cluster findings:""",
     r"""capped at its full target).' + (cdIsTotal()?' <b>Total</b> adds every filed day together instead: coverage is the cumulative figure \u00f7 the overall target, the Avg day vs daily column is that total \u00f7 (the days the district filed \u00d7 its daily target), and household coverage is days 1\u2013'+cdDayFiled()+' added up. At that span the plan for the days run IS each district\u2019s full target, so the day-plan card and the pace indicator would only repeat the coverage figure and are left out.':' Same-day household coverage = houses visited \u00f7 houses planned on the selected day, from the export\u2019s daily rows.') + ' ICM household-cluster findings:"""),
    ('day handler', r""" on('cdDay','onchange',()=>{CDY.dayBasis=+el('cdDay').value||1;renderCDay();});""",
     r""" on('cdDay','onchange',()=>{const v=el('cdDay').value;CDY.dayBasis=(v==='0'?0:(+v||1));renderCDay();});"""),
    # Every download has to name the basis it was built on: a Total workbook and a day-5 workbook
    # otherwise land in Downloads under one filename. The transit map carries its own day already.
    ('file stem', r"""function cdFileStem(what){
 return cdCampOf().l.replace(/\s+/g,'_')+'_daily_analysis_'+what+'_'+cdScSlug()+'_'+CDLIVE.asof;
}""", r"""function cdBasisTok(){
 return CDY.camp!=='DEC-26-1'?'complete-round':(cdIsTotal()?('days1-'+cdDayFiled()+'-total'):('day'+CDY.dayBasis));
}
function cdFileStem(what){
 const tag=/^transit_map/.test(what)?'':'_'+cdBasisTok();
 return cdCampOf().l.replace(/\s+/g,'_')+'_daily_analysis_'+what+tag+'_'+cdScSlug()+'_'+CDLIVE.asof;
}"""),
]


def pure_crlf(s):
    assert '\n' not in s.replace('\r\n', ''), 'master gained a bare LF'
    return s


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    size0 = len(s)

    for name, old, new in PAIRS:
        # index.html is pure CRLF, so a multi-line needle or block carries its own newlines.
        old = old.replace('\n', '\r\n')
        new = new.replace('\n', '\r\n')
        c = s.count(old)
        assert c == 1, 'needle %s occurs %d times, expected 1' % (name, c)
        s = s.replace(old, new, 1)
        print('ok  %-18s %+d chars' % (name, len(new) - len(old)))

    pure_crlf(s)
    assert s.count('function cdIsTotal()') == 1
    assert s.count('function cdDayFiled()') == 1
    assert s.count('function cdDayN()') == 1
    assert s.count('function cdBasisTok()') == 1 and s.count("+'_daily_analysis_'+what+tag+") == 1
    assert s.count('function cdDayFillPct') == 1 and s.count('function cdHhOf') == 1
    assert r'Total \u2014 days 1-' in s, 'the picker never offers Total'
    # the day-wise path must still read exactly as before for a numeric day
    assert s.count("n=n||cdDayN();") == 3
    assert len(re.findall(r'CDY\.dayBasis', s)) <= 39 + 6, 'dayBasis spread past the helpers'

    if not apply:
        print('DRY RUN - %+d chars, file unchanged (%d -> %d)' % (len(s) - size0, size0, len(s)))
        assert s != original
        return
    bak = os.path.join(HERE, '_bak_index_before_total1217i.html')
    shutil.copyfile(INDEX, bak)
    assert io.open(bak, encoding='utf-8', newline='').read() == original, 'backup drifted'
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    print('APPLIED  wrote %+d chars (backup %s)' % (len(s) - size0, os.path.basename(bak)))


if __name__ == '__main__':
    main()
