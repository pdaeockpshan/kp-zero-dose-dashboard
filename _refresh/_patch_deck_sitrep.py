import time
p = 'index.html'
s = open(p, 'r', encoding='utf-8', newline='').read()
assert s.count('\r\n') == s.count('\n')
bak = '_refresh/_bak_index_before_sitrepfmt_%s.html' % time.strftime('%H%M%S')
open(bak, 'w', encoding='utf-8', newline='').write(s)
s = s.replace('\r\n', '\n')

status = r'''
  // 2b campaign status - filed, not started, behind
  const noFil=R.filter(r=>!(r.vo>0));
  const uRow=R.filter(r=>r.us!=null);
  const uAll=uRow.reduce((a,r)=>a+(r.us||0),0),uPlan=uRow.reduce((a,r)=>a+(r.ucp||0),0);
  const uBehind=R.filter(r=>r.us!=null&&r.ucp&&r.us<r.ucp*0.9)
   .sort((a,b)=>(a.us/a.ucp)-(b.us/b.ucp));
  const stEx=R.filter(r=>!(r.vo>0)||r.cov==null||(r.us!=null&&r.ucp&&r.us<r.ucp))
   .sort((a,b)=>(a.cov==null?-1:a.cov)-(b.cov==null?-1:b.cov));
  sl=p.addSlide();sl.background={color:WHITE};
  chrome(sl,'Campaign status \u2014 filed, not started, behind',
   cdScopeLabel()+' \u00b7 day '+nd+' \u00b7 UCs started is the district morning sheet; coverage is the EOC read');
  row4(sl,[
   ['DISTRICTS WITH A FILED FIGURE',String(R.length-noFil.length)+' of '+R.length,
    noFil.length?noFil.length+' with no child filed yet':'every district in view has filed',noFil.length?AMB:GRN],
   ['NO CHILD FILED',String(noFil.length),
    noFil.length?short(noFil.map(r=>DNAME(r.d)).join(', '),60):'none in this view',noFil.length?RED:GRN],
   ['UCs STARTED',uPlan?fmt(uAll)+' of '+fmt(uPlan):(uRow.length?fmt(uAll):'\u2013'),
    uPlan?(uAll/uPlan*100).toFixed(1)+'% of the UC register':(uRow.length?'planned count not typed in the morning sheet':'morning sheet not typed yet'),
    uPlan&&uAll<uPlan*0.9?RED:INK],
   ['DISTRICTS SHORT ON UCs',String(uBehind.length),
    uBehind.length?short(uBehind.slice(0,2).map(r=>DNAME(r.d)+' '+r.us+'/'+r.ucp).join(', '),60):'no district more than 10% short of its UCs',
    uBehind.length?AMB:GRN]
  ]);
  sec(sl,stEx.length?'Districts that need a deployment call':'Every district in view has a filed figure and its planned UCs',2.30);
  if(stEx.length){
   const stRows=[['District','UCs started / plan','Coverage','Vaccinated','Still missed','Read'].map(hd)];
   stEx.slice(0,12).forEach(function(r){
    stRows.push([body(DNAME(r.d)+(r.ext?' (0\u201310)':''),{bold:true}),
     body(r.us==null?'not typed':r.us+(r.ucp?' / '+r.ucp:''),{align:'center',
      color:r.us==null?'8C948B':(r.ucp&&r.us<r.ucp*0.9?RED:INK),bold:r.ucp&&r.us<r.ucp*0.9}),
     rag(r.cov,80),body(fmt(r.vo),{align:'right'}),body(fmt(r.sm),{align:'right'}),
     body(r.cov==null?'no filing':'day '+nd,{align:'center',color:GREY})]);
   });
   sl.addTable(stRows,{x:0.35,y:2.62,colW:[3.0,2.2,1.7,1.8,1.8,2.13],rowH:0.30,
    fontFace:F,fontSize:8.8,border:{type:'solid',pt:0.5,color:LINE},valign:'middle'});
  }else{
   sl.addText('No district in this scope is unfiled or short on started UCs. Keep the morning-sheet cadence through the next day.',
    {x:0.35,y:2.62,w:12.4,h:0.5,fontFace:F,fontSize:11,color:'3B4339'});
  }
  hl(sl,(noFil.length
   ?fmt(noFil.length)+' district'+(noFil.length===1?' has':'s have')+' no child filed yet ('+short(noFil.map(r=>DNAME(r.d)).join(', '),70)+'). '
   :'Every district in view has filed a figure. ')
   +(uBehind.length
    ?fmt(uBehind.length)+' district'+(uBehind.length===1?' is':'s are')+' more than 10% short of their planned UCs; '
      +short(uBehind.slice(0,3).map(r=>DNAME(r.d)+' '+r.us+'/'+r.ucp).join(', '),80)+'. Confirm the gap is deployment, not entry, before the evening read.'
    :'Started UCs are at or near the register everywhere that typed them.'));
'''

sameday = r'''
  // 3b same-day household coverage (Dec only)
  if(isDec){
   const sdRows=R.filter(r=>r.sd!=null).map(r=>({r:r,v:r.sd})).sort((a,b)=>a.v-b.v);
   const sdhp=sum('hp'),sdhv=sum('hv'),sdK=sdhp?sdhv/sdhp*100:null;
   const sdLow=sdRows[0],sdBest=sdRows[sdRows.length-1];
   sl=p.addSlide();sl.background={color:WHITE};
   chrome(sl,'Same-day household coverage','Houses visited \u00f7 houses planned today \u00b7 the coverage read\u2019s own daily columns, day '+nd);
   row4(sl,[
    ['SAME-DAY HOUSEHOLD %',sdK==null?'\u2013':sdK.toFixed(1)+'%',fmt(sdhv)+' of '+fmt(sdhp)+' houses planned',sdK==null?AMB:(sdK<80?RED:sdK<90?AMB:GRN)],
    ['DISTRICTS AT/ABOVE 90%',sdRows.filter(o=>o.v>=90).length+' of '+sdRows.length,'working line 90%',GRN],
    ['BELOW 70%',String(sdRows.filter(o=>o.v<70).length),'of '+sdRows.length+' with a figure',sdRows.filter(o=>o.v<70).length?RED:GRN],
    ['LOWEST',sdLow?DNAME(sdLow.r.d):'\u2013',sdLow?sdLow.v.toFixed(1)+'% visited today':'\u2013',RED]
   ]);
   sec(sl,'The 16 lowest districts on same-day household coverage',2.30);
   if(sdRows.length)sl.addChart(p.ChartType.bar,[{name:'Same-day HH %',
    labels:sdRows.slice(0,16).map(o=>DNAME(o.r.d)),values:sdRows.slice(0,16).map(o=>Math.round(o.v*10)/10)}],
    chartOpt(2.72,3.35,RED,100));
   hl(sl,sdRows.length
    ?(sdRows.filter(o=>o.v<80).length+' of '+sdRows.length+' districts with a daily column visited under 80% of today\u2019s planned houses; '
      +(sdLow?DNAME(sdLow.r.d)+' is lowest at '+sdLow.v.toFixed(1)+'%':'no figure')+'. '
      +(sdBest&&sdBest.v>=95?DNAME(sdBest.r.d)+' leads at '+sdBest.v.toFixed(1)+'%. ':'')
      +'A low same-day % with high overall coverage means the houses are counted but not all planned visits are filed today.')
    :'No district in view carries the daily house columns yet.');
  }
'''

ledger = r'''
  // 11b appendix - district ledger, lowest coverage first
  const led=R.slice().sort(function(a,b){
   return (a.cov==null?999:a.cov)-(b.cov==null?999:b.cov)||(b.sm||0)-(a.sm||0);
  });
  const ledPer=19,ledPgN=Math.ceil(led.length/ledPer)||1;
  const ledTU=sum('us'),ledTUp=sum('ucp'),ledTg=sum('tg'),ledVo=sum('vo');
  const ledDt=isDec?R.reduce((a,r)=>a+(r.tg?r.tg/cdActD(r):0),0):0;
  const ledRc=sum('rc'),ledRv=sum('rv');
  for(let lp=0;lp<ledPgN;lp++){
   const part=led.slice(lp*ledPer,(lp+1)*ledPer);
   const lo2=part[0],loV=(lo2&&lo2.cov!=null)?lo2.cov:null;
   sl=p.addSlide();sl.background={color:WHITE};
   chrome(sl,'Appendix \u2014 district ledger'+(ledPgN>1?' ('+(lp+1)+' of '+ledPgN+')':''),
    'Lowest coverage first \u00b7 '+(isDec?'coverage = vaccinated \u00f7 overall target; vs day = vaccinated \u00f7 the day-'+CDY.dayBasis+' plan':'complete-round register')+' \u00b7 every figure is the table in view');
   const lr=[['District','UCs st. / plan','Overall target','Vaccinated','Coverage','vs day','Still missed','Still NA','Refusals','Leftover','ICM recall'].map(hd)];
   part.forEach(function(r){
    const dv=isDec&&r.tg?r.tg/cdActD(r):0;
    lr.push([body(DNAME(r.d)+(r.ext?' \u00b7 0\u201310':''),{bold:true}),
     body(r.us==null?(r.ucp?fmt(r.ucp):'\u2013'):fmt(r.us)+(r.ucp?' / '+fmt(r.ucp):''),{align:'center'}),
     body(fmt(r.tg),{align:'right'}),body(fmt(r.vo),{align:'right'}),
     rag(r.cov,80),
     isDec?rag(dv?r.vo/dv*100:null,90):body('\u2013',{align:'center',color:'8C948B',fill:{color:'F1F3EF'}}),
     body(fmt(r.sm),{align:'right'}),
     body(fmt(r.sna),{align:'right',color:r.sna?(r.sna/Math.max(r.sm||1,1)>0.9?RED:INK):INK}),
     body(fmt(r.srf),{align:'right'}),
     body(fmt(r.left),{align:'right'}),
     isDec?rag(r.rc?r.rv/r.rc*100:null,90):body('\u2013',{align:'center',color:'8C948B',fill:{color:'F1F3EF'}})]);
   });
   lr.push([body('Total \u2014 '+R.length+(R.length===1?' district':' districts')+' in view',{bold:true,fill:{color:'EFEFEA'}}),
    body((ledTU?fmt(ledTU):'\u2013')+(ledTUp?' / '+fmt(ledTUp):''),{align:'center',bold:true,fill:{color:'EFEFEA'}}),
    body(fmt(ledTg),{align:'right',bold:true,fill:{color:'EFEFEA'}}),
    body(fmt(ledVo),{align:'right',bold:true,fill:{color:'EFEFEA'}}),
    body(ledTg?(ledVo/ledTg*100).toFixed(2)+'%':'\u2013',{align:'center',bold:true,fill:{color:'EFEFEA'},color:ledTg&&ledVo/ledTg<0.8?RED:INK}),
    isDec?body(ledDt?(ledVo/ledDt*100).toFixed(1)+'%':'\u2013',{align:'center',bold:true,fill:{color:'EFEFEA'}}):body('\u2013',{align:'center',fill:{color:'EFEFEA'}}),
    body(cdNum(sum('sm')),{align:'right',bold:true,fill:{color:'EFEFEA'}}),
    body(cdNum(sum('sna')),{align:'right',bold:true,fill:{color:'EFEFEA'}}),
    body(cdNum(sum('srf')),{align:'right',bold:true,fill:{color:'EFEFEA'}}),
    body(cdNum(sum('left')),{align:'right',bold:true,fill:{color:'EFEFEA'}}),
    isDec?body(ledRc?(ledRv/ledRc*100).toFixed(1)+'%':'\u2013',{align:'center',bold:true,fill:{color:'EFEFEA'}}):body('\u2013',{align:'center',fill:{color:'EFEFEA'}})]);
   sl.addTable(lr,{x:0.35,y:1.40,colW:[2.25,1.32,1.18,1.18,1.05,0.98,1.20,1.02,0.90,1.02,1.53],rowH:0.235,
    fontFace:F,fontSize:7.7,border:{type:'solid',pt:0.5,color:LINE},valign:'middle'});
   hl(sl,lp===0
    ?('This page opens with the weakest coverage in view'+(loV!=null?': '+DNAME(lo2.d)+' at '+loV.toFixed(2)+'%':'')+'. '
      +R.filter(r=>r.cov!=null&&r.cov<80).length+' of '+R.filter(r=>r.cov!=null).length+' districts with a figure sit below the 80% working line; the same rows carry the still-missed and refusal counts the push call works from.')
    :('The total row is the roll-up of the '+R.length+' district'+(R.length===1?'':'s')+' in view, not the province. '
      +'Peshawar and Khyber carry their own 0\u201310 denominators where the extended band is on \u2014 read their rows separately.'));
  }
'''

anchor1 = '  // 3 coverage\n'
anchor2 = '  // 4 pace against the plan (Dec) or division roll-up (Nov)\n'
anchor3 = '  // 12 sources and method\n'
for a in (anchor1, anchor2, anchor3):
    assert s.count(a) == 1, (a, s.count(a))

s = s.replace(anchor1, status.lstrip('\n') + '\n' + anchor1)
s = s.replace(anchor2, sameday.lstrip('\n') + '\n' + anchor2)
s = s.replace(anchor3, ledger.lstrip('\n') + '\n' + anchor3)

open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n'))
print('patched ok; backup', bak)
