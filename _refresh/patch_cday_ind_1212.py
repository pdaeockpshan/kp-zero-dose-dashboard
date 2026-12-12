import io, sys
P = 'C:/Users/HD/Documents/kp-zero-dose-dashboard/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r\n' in s and s.count('\r\n') == s.count('\n'), 'not CRLF'


def crlf(t):
    return t.replace('\r\n', '\n').replace('\n', '\r\n')


def rep(old, new, tag):
    global s
    old, new = crlf(old), crlf(new)
    n = s.count(old)
    assert n == 1, (tag, n)
    s = s.replace(old, new)
    print('ok', tag)


# ---------- 1. scope rows: same-day, recorded missed, recall, monitoring ----------
old = """   return {d:n,dv:o.dv,ext:CDEXT.test(n),tg:L.tgo,hht:L.tg,vo:L.vo,hh:L.vh,
    cov:(L.vo!=null&&L.tgo)?L.vo/L.tgo*100:null,
    sm:L.sm,smp:(L.sm!=null&&L.tg)?L.sm/L.tg*100:null,sna:L.sna,srf:L.srf,left:L.left,zd:L.zd,
    mi:I.mi,cl:I.cl,na:I.na,rf:I.rf,seen:I.seen,hhv:I.hh,
    us:cdUcsTyped(n),ucp:ucp[n]||0,
    mpp:mc[1]?mc[2]/mc[1]*100:null,mua:mc[1],mup:mc[2],
    tv:cdPick(nod.tv||{},n)};"""
new = """   const spS=cdPick(nod.sp||{},n)||{};
   return {d:n,dv:o.dv,ext:CDEXT.test(n),tg:L.tgo,hht:L.tg,vo:L.vo,hh:L.vh,hp:L.hp,hv:L.hv,
    cov:(L.vo!=null&&L.tgo)?L.vo/L.tgo*100:null,
    sd:(L.hv!=null&&L.hp)?L.hv/L.hp*100:null,
    rm:(L.rm!=null?L.rm:(L.na||0)+(L.ref||0)),
    sm:L.sm,smp:(L.sm!=null&&L.tg)?L.sm/L.tg*100:null,sna:L.sna,srf:L.srf,left:L.left,zd:L.zd,
    mi:I.mi,cl:I.cl,na:I.na,rf:I.rf,seen:I.seen,hhv:I.hh,rc:I.rc,rv:I.rv,
    us:cdUcsTyped(n),ucp:ucp[n]||0,
    mpp:mc[1]?mc[2]/mc[1]*100:null,mua:mc[1],mup:mc[2],
    tv:cdPick(nod.tv||{},n),fx:cdPick(nod.fx||{},n),tr:cdPick(nod.tr||{},n),
    schk:spS.chk!=null?spS.chk:null,ssup:spS.sup!=null?spS.sup:null};"""
rep(old, new, 'scope rows')

# Nov rows: keep the keys present as nulls so every consumer reads a known shape
old = """  return {d:n,dv:o.dv,ext:false,tg:I.tg,hht:null,vo:I.vac,hh:null,
   cov:I.tg?I.vac/I.tg*100:null,
   sm:(I.sna||0)+(I.srf||0)+(I.left||0),smp:I.tg?((I.sna||0)+(I.srf||0)+(I.left||0))/I.tg*100:null,
   sna:I.sna,srf:I.srf,left:I.left,zd:null,
   mi:null,cl:I.cl,na:I.na,rf:I.rf,seen:I.rv,hhv:null,
   us:I.st,ucp:I.uc,mpp:null,mua:null,mup:null,tv:null};"""
new = """  return {d:n,dv:o.dv,ext:false,tg:I.tg,hht:null,vo:I.vac,hh:null,hp:null,hv:null,
   cov:I.tg?I.vac/I.tg*100:null,sd:null,
   rm:(I.na||0)+(I.rf||0),
   sm:(I.sna||0)+(I.srf||0)+(I.left||0),smp:I.tg?((I.sna||0)+(I.srf||0)+(I.left||0))/I.tg*100:null,
   sna:I.sna,srf:I.srf,left:I.left,zd:null,
   mi:null,cl:I.cl,na:I.na,rf:I.rf,seen:I.rv,hhv:null,rc:I.rc,rv:I.rv,
   us:I.st,ucp:I.uc,mpp:null,mua:null,mup:null,tv:null,fx:null,tr:null,schk:null,ssup:null};"""
rep(old, new, 'nov rows')

# ---------- 2. indicator registry ----------
old = """const CDMIND={
 cov:{l:'Coverage of overall target',hi:1,v:r=>r.cov,f:v=>v.toFixed(1)+'%',dec:0},
 smp:{l:'Still missed % of household target',hi:0,v:r=>r.smp,f:v=>v.toFixed(1)+'%',dec:0},
 sm:{l:'Children still missed',hi:0,v:r=>r.sm,f:v=>fmt(v),dec:0},
 mi:{l:'ICM children missed',hi:0,v:r=>r.mi,f:v=>fmt(v),dec:0},
 cl:{l:'ICM household clusters assessed',hi:1,v:r=>r.cl,f:v=>fmt(v),dec:0},
 zd:{l:'Recorded zero-dose children',hi:0,v:r=>r.zd,f:v=>fmt(v),dec:1},
 mpp:{l:'UCs passing the supervisor checklist',hi:1,v:r=>r.mpp,f:v=>v.toFixed(0)+'%',dec:1},
 us:{l:'UCs started vaccination',hi:1,v:r=>r.us,f:v=>fmt(v),dec:0},
 tv:{l:'Team monitoring visits filed',hi:1,v:r=>r.tv,f:v=>fmt(v),dec:1}
};"""
new = """const CDMIND={
 cov:{l:'Coverage of overall target',hi:1,v:r=>r.cov,f:v=>v.toFixed(1)+'%',dec:0},
 sd:{l:'Same-day household coverage',hi:1,v:r=>r.sd,f:v=>v.toFixed(1)+'%',dec:1},
 smp:{l:'Still missed % of household target',hi:0,v:r=>r.smp,f:v=>v.toFixed(1)+'%',dec:0},
 sm:{l:'Children still missed',hi:0,v:r=>r.sm,f:v=>fmt(v),dec:0},
 rec:{l:'Recorded missed children',hi:0,v:r=>r.rm,f:v=>fmt(v),dec:1},
 left:{l:'Leftover children at end of day',hi:0,v:r=>r.left,f:v=>fmt(v),dec:1},
 sna:{l:'Still-missed children not available',hi:0,v:r=>r.sna,f:v=>fmt(v),dec:1},
 srf:{l:'Still-missed refusals',hi:0,v:r=>r.srf,f:v=>fmt(v),dec:1},
 zd:{l:'Recorded zero-dose children',hi:0,v:r=>r.zd,f:v=>fmt(v),dec:1},
 recall:{l:'ICM recall % (90% is the line)',hi:1,v:r=>(r.rc?r.rv/r.rc*100:null),f:v=>v.toFixed(1)+'%',dec:1},
 mi:{l:'ICM children missed',hi:0,v:r=>r.mi,f:v=>fmt(v),dec:0},
 cl:{l:'ICM household clusters assessed',hi:1,v:r=>r.cl,f:v=>fmt(v),dec:0},
 tv:{l:'ICM team monitoring visits',hi:1,v:r=>r.tv,f:v=>fmt(v),dec:1},
 fx:{l:'ICM fixed-site monitoring visits',hi:1,v:r=>r.fx,f:v=>fmt(v),dec:1},
 tr:{l:'ICM transit-point monitoring visits',hi:1,v:r=>r.tr,f:v=>fmt(v),dec:1},
 schk:{l:'Supervisor checklist completed %',hi:1,v:r=>r.schk,f:v=>v.toFixed(1)+'%',dec:1},
 ssup:{l:'Teams receiving supervisor support %',hi:1,v:r=>r.ssup,f:v=>v.toFixed(1)+'%',dec:1},
 mpp:{l:'UCs passing the MPQA checklist',hi:1,v:r=>r.mpp,f:v=>v.toFixed(0)+'%',dec:1},
 us:{l:'UCs started vaccination',hi:1,v:r=>r.us,f:v=>fmt(v),dec:0}
};"""
rep(old, new, 'CDMIND')

# ---------- 3. workbook district sheet ----------
old = """function cdDistSheet(R){
 const H=['District','Division','Age band','Overall target','Vaccinated','Coverage %','Still missed','Still missed % of HH target','Still NA','Still refusals','Leftover','Recorded ZD','ICM children missed','ICM clusters','Supervisor UCs assessed','Supervisor UCs passed','Team visits','UCs started','UCs in register'];
 const rows=R.map(r=>[DNAME(r.d),r.dv,r.ext?'0-10 extended':'under-5',r.tg,r.vo,r.cov==null?'':Math.round(r.cov*100)/100,r.sm,r.smp==null?'':Math.round(r.smp*100)/100,r.sna,r.srf,r.left,r.zd,r.mi,r.cl,r.mua,r.mup,r.tv,r.us,r.ucp]);
 return {H:H,rows:rows};
}"""
new = """function cdDistSheet(R){
 const r1=v=>v==null?'':Math.round(v*100)/100;
 const H=['District','Division','Age band','Overall target','Vaccinated','Coverage %','Same-day HH coverage %','Still missed','Still missed % of HH target','Recorded missed','Still NA','Still refusals','Leftover','Recorded ZD','ICM children missed','ICM clusters','ICM recall %','Supervisor UCs assessed','Supervisor UCs passed','Team visits','Fixed-site visits','Transit visits','Supervisor checklist %','Teams supported %','UCs started','UCs in register'];
 const rows=R.map(r=>[DNAME(r.d),r.dv,r.ext?'0-10 extended':'under-5',r.tg,r.vo,r1(r.cov),r1(r.sd),r.sm,r1(r.smp),r.rm,r.sna,r.srf,r.left,r.zd,r.mi,r.cl,r1(r.rc?r.rv/r.rc*100:null),r.mua,r.mup,r.tv,r.fx,r.tr,r.schk,r.ssup,r.us,r.ucp]);
 return {H:H,rows:rows};
}"""
rep(old, new, 'dist sheet')

# ---------- 4. insights: same-day, ICM recall, monitoring ----------
anchor = """ const cl=S('cl'),mi=S('mi'),seen=S('seen');"""
add = """ if(isDec){
  const hp=S('hp'),hv=S('hv');
  if(hp){
   const low=R.filter(r=>r.sd!=null).sort((a,b)=>a.sd-b.sd).slice(0,3);
   out.push({h:'Same-day household coverage',
    t:'teams reached '+fmt(hv)+' of the '+fmt(hp)+' houses planned today ('+(hv/hp*100).toFixed(1)+'%)'
     +(low.length?'; the lowest are '+low.map(r=>DNAME(r.d)+' '+r.sd.toFixed(1)+'%').join(', '):'')
     +'. A low district here is a routing or team-availability problem, not an acceptance one.'});
  }
 }
 const rec=R.filter(r=>r.rc).map(r=>({d:r.d,v:r.rv/r.rc*100})).sort((a,b)=>a.v-b.v);
 if(rec.length){
  const rc=S('rc'),rv=S('rv'),n90=rec.filter(x=>x.v<90).length;
  out.push({h:'ICM recall',
   t:'recalled children who had been vaccinated: '+(rc?(rv/rc*100).toFixed(1):'\\u2013')+'% across '+fmt(rc)+' recalled. '
    +n90+' of '+rec.length+' districts sit below the 90% line'
    +(rec[0]?', the lowest '+DNAME(rec[0].d)+' at '+rec[0].v.toFixed(1)+'%.':'.')});
 }
 if(isDec&&(S('tv')||S('fx')||S('tr')||S('schk'))){
  const none=R.filter(r=>r.tv!=null&&!r.tv).length;
  out.push({h:'ICM monitoring',
   t:fmt(S('tv'))+' team visits, '+fmt(S('fx'))+' fixed-site checks and '+fmt(S('tr'))+' transit-point checks are filed'
    +(S('schk')?'; supervisors average '+((R.reduce((a,r)=>a+(r.schk||0),0))/Math.max(1,R.filter(r=>r.schk!=null).length)).toFixed(1)+'% checklist completion':'')
    +(none?'; '+none+' district'+(none===1?'':'s')+' still carry no team visit.':'.')});
 }
 const cl=S('cl'),mi=S('mi'),seen=S('seen');"""
rep(anchor, add, 'insights insert')

# ---------- 5. map caption: name the sources per column ----------
old = """  +'Values and decimals are as the table reports them; Peshawar and Khyber carry their own 0\\u201310 denominators, so read their cells apart rather than adding them into an under-5 total. '"""
new = """  +'Coverage, same-day household coverage (houses visited \\u00f7 houses planned today) and the missed split are the EOC coverage read; ICM clusters, children missed and recall are IDIMS form 11; team, fixed-site and transit visits and the supervisor shares are the NEOC intra-campaign exports of 12-Dec-2026 19:09\\u201319:11; the MPQA column is the campaign checklist. '
  +'Values and decimals are as the table reports them; Peshawar and Khyber carry their own 0\\u201310 denominators, so read their cells apart rather than adding them into an under-5 total. '"""
rep(old, new, 'map caption')

# ---------- 6. deck map slides: true aspect, up to four per sheet, several sheets ----------
old = """  // 3 map
  const maps=await cdMapImgs();
  if(maps.length){
   sl=p.addSlide();sl.background={color:'FFFFFF'};
   head(sl,maps.length===1?'Where the selected indicator stands':maps.length+' indicators, one map each',cdScopeLabel()+' \\u00b7 darker is worse');
   if(maps.length===1){
    const im=maps[0],ih=5.2,iw=ih*im.w/im.h;
    sl.addImage({data:im.url,x:(13.333-iw)/2,y:1.3,w:iw,h:ih});
    sl.addText(im.t,{x:0.6,y:6.6,w:12.1,h:0.35,fontFace:F,fontSize:11,bold:true,color:DARK});
   }else{
    const n=Math.min(maps.length,4),cols=n<=2?n:2,rows=n<=2?1:2,cw=6.1,chh=2.55;
    maps.slice(0,4).forEach((im,i)=>{
     const cx=0.5+(i%cols)*(cw+0.25),cy=1.3+Math.floor(i/cols)*(chh+0.35);
     let ih=chh-0.3,iw=ih*im.w/im.h;if(iw>cw-0.3){iw=cw-0.3;ih=iw*im.h/im.w;}
     sl.addImage({data:im.url,x:cx+(cw-iw)/2,y:cy,w:iw,h:ih});
     sl.addText(im.t,{x:cx,y:cy+chh-0.28,w:cw-0.2,h:0.3,fontFace:F,fontSize:9.5,bold:true,color:DARK,align:'center'});
    });
   }
  }"""
new = """  // 3 map
  const maps=await cdMapImgs();
  if(maps.length){
   const per=4,tot=Math.ceil(maps.length/per);
   for(let s3=0;s3<maps.length;s3+=per){
    const chunk=maps.slice(s3,s3+per),n=chunk.length;
    sl=p.addSlide();sl.background={color:'FFFFFF'};
    head(sl,maps.length===1?'Where the selected indicator stands':maps.length+' indicators, one map each',
     cdScopeLabel()+' \\u00b7 darker is worse'+(tot>1?' \\u00b7 sheet '+(Math.floor(s3/per)+1)+' of '+tot:''));
    const TOP=1.24,AVAIL=6.32-TOP,CAP=0.34,cw=12.45/n;
    chunk.forEach((im,i)=>{
     const cx=0.44+i*cw;
     let ih=AVAIL-CAP,iw=ih*im.w/im.h;
     if(iw>cw-0.1){iw=cw-0.1;ih=iw*im.h/im.w;}
     sl.addImage({data:im.url,x:cx+(cw-iw)/2,y:TOP,w:iw,h:ih});
     sl.addText(im.t,{x:cx+0.02,y:TOP+ih+0.04,w:cw-0.06,h:CAP-0.04,fontFace:F,fontSize:n>2?8.5:10,bold:true,color:DARK,align:'center',valign:'top'});
    });
   }
  }"""
rep(old, new, 'deck map slides')

# ---------- 7. sources wording ----------
old = """   +'ICM household clusters: IDIMS form 11; supervisor checklist: MPQA; team monitoring: NEOC exports of 12-Dec-2026 19:09\\u201319:11 PKT; UCs started: the district morning sheet.\\n\\n'"""
new = """   +'Same-day household coverage = houses visited \\u00f7 houses planned today, the coverage read\\u2019s own daily columns.\\n\\n'
   +'ICM clusters and recall: IDIMS form 11; MPQA checklist: the campaign checklist; team, fixed-site, transit and supervisor monitoring: NEOC intra-campaign exports of 12-Dec-2026 19:09\\u201319:11 PKT; UCs started: the district morning sheet.\\n\\n'"""
rep(old, new, 'deck sources')

old = """ L.push('ICM household-cluster findings: IDIMS form 11. Supervisor checklist: MPQA. Team monitoring: NEOC exports of 12-Dec-2026 19:09\\u201319:11 PKT. UCs started: district morning sheet, read by this dashboard.');"""
new = """ L.push('Same-day household coverage = houses visited \\u00f7 houses planned today, the coverage read\\u2019s own daily columns.');
 L.push('ICM household-cluster findings: IDIMS form 11. MPQA checklist: the campaign checklist. Team, fixed-site, transit and supervisor monitoring: NEOC intra-campaign exports of 12-Dec-2026 19:09\\u201319:11 PKT. UCs started: district morning sheet, read by this dashboard.');"""
rep(old, new, 'readme sources')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('written', len(s))
