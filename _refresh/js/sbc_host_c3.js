 // 18b — SBC boycotts, access barriers and refusal clusters
 {const SBPL='5B4284',SBRT='SNID Nov 2026';
  const SBCD=(typeof window.SBCAGG==='function')?(function(){try{return window.SBCAGG({match:SBRT,scope:SCOPE});}catch(e){return null;}})():null;
  const sbCut=(t,n)=>{t=String(t==null?'':t);return t.length>n?t.slice(0,n-1)+'…':t;};
  const sbRag2=v=>v==null?null:(v>=50?['FEE2E2','991B1B']:(v>=35?['FFEDD5','9A3412']:['DCFCE7','166534']));
  if(!SBCD){
   const s=base('SBC boycotts & access barriers — not available','The SBC bridge did not return a register for '+SBRT);
   note(s,'No SBC figures are shown because the embedded boycott and access-barrier register could not be read for this round. Nothing has been carried over from another campaign.',{x:0.5,y:1.5,w:12.3,h:0.9,fs:11});
  }else if(!SBCD.found){
   const s=base('SBC boycotts & access barriers — no tab for '+SBRT,'The imported workbook carries '+SBCD.campaignCount+' campaign tabs; none of them is this round');
   bullets(s,['This deck reports no barrier or refusal figures for '+SBRT+' rather than substituting another campaign.',
    'Imported refusal-register rounds: '+(SBCD.refCamps||[]).map(x=>x.label+' ('+n0(x.clusterRows)+' cluster rows, '+n0(x.pmcRows)+' PMC rows)').join('; ')+'.',
    'A round missing from that list was not reported to the workbook; it is not evidence that no boycott took place.'],
    {x:0.5,y:1.45,w:12.3,h:2.6,fs:12});
   note(s,SBCD.notes&&SBCD.notes.length?SBCD.notes[0]:'',{x:0.5,y:4.6,w:12.3,h:1.2,fs:10});
  }else{
   const SS=SBCD.stats,SD=(SBCD.districts||[]).slice().sort((a,b)=>(b.n-b.resolved)-(a.n-a.resolved)),SR=SBCD.rstats;
   const s=base('SBC boycotts & access barriers — '+SBCD.campaign.label,'Barrier register read '+SBCD.readLbl+' PKT · '+SBCD.scopeText+' · one row is one report, not one child');
   kpis(s,[{l:'Barrier records',v:n0(SS.n),s:n0(SS.d)+' reporting districts · '+n0(SS.uc)+' coded UCs',c:SBPL},
    {l:'Not resolved',v:n0(SS.open),vc:RED,s:n0(SS.partial)+' partially resolved · '+n0(SS.unknown)+' status unknown',c:RED},
    {l:'Unresolved share',v:p1(SS.n?(SS.n-SS.resolved)/SS.n*100:null),s:'resolved status does not confirm vaccination'},
    {l:'Still missed (known)',v:n0(SS.missed.v),s:SS.missed.n+'/'+SS.n+' rows filed a figure',c:AMB},
    {l:'Reported vaccinated',v:n0(SS.covered.v),s:SS.covered.n+'/'+SS.n+' rows filed · blanks are unknown',c:GRN}],1.35);
   const sbL=[],sbV=[];
   (SBCD.bar||[]).forEach((l,i)=>{const v=(SBCD.reasons||[])[i]||0;if(v>0){sbL.push(l);sbV.push(v);}});
   bars(s,sbL,sbV,{x:0.5,y:2.95,w:6.2,h:3.32,cols:[SBPL],fmt:'#,##0',title:'Barrier records by reason',name:'Records'});
   table(s,['District','Records','Unresolved','% unresolved','Still missed'],
    SD.slice(0,9).map(x=>{const u=x.n-x.resolved,pu=x.n?u/x.n*100:null,g=sbRag2(pu);
     return [sbCut(x.dn,17),n0(x.n),n0(u),{t:p1(pu),c:g},{t:n0(x.missed.v),b:true}];}),
    {x:7.0,y:2.95,w:5.83,colW:[1.95,0.85,1.05,1.03,0.95],rh:0.3,fs:9.5,col:SBPL});
   note(s,'Children are never deduplicated across rows, tabs or campaigns, so '+n0(SS.n)+' records are not '+n0(SS.n)+' children. This is a boycott and access-barrier log, not an SBC impact measurement, and it is never added to the missed-child or zero-dose counts in this deck. '+SBCD.quality,
    {x:0.5,y:6.42,w:12.3,h:0.55,fs:9});
   const s2=base(SR.cN>0?'Refusal clusters and still-refusal PMCs — '+SBCD.refusal.label:'The heaviest union councils in the barrier register',
    SR.cN>0?('second source · refusal workbook read '+SBCD.rreadLbl+' PKT · each register keeps its own denominator'):('no refusal tab for '+SBCD.campaign.label+' · imported rounds: '+SBCD.refCamps.map(x=>x.label).join(', ')));
   if(SR.cN>0){
    kpis(s2,[{l:'Cluster rows',v:n0(SR.cN),s:n0(SR.cD)+' districts · '+n0(SR.cSrc.v)+' team reports folded in',c:SBPL},
     {l:'Clusters reported',v:n0(SR.repC.v),s:SR.repC.n+'/'+SR.cN+' rows filed a figure'},
     {l:'Clusters covered',v:n0(SR.covC.v),s:SR.covC.n+'/'+SR.cN+' rows · '+(SR.covC.n&&SR.repC.v?p1(SR.covC.v/SR.repC.v*100)+' of reported':'none of these rows files one'),c:AMB},
     {l:'PMCs still refusal',v:n0(SR.still.v),s:n0(SR.pN)+' coded-UC rows in '+n0(SR.pD)+' districts',c:RED},
     {l:'PMCs covered later',v:n0(SR.pcov.v),s:SR.pcov.n+'/'+SR.pN+' rows · '+(SR.pcov.n&&SR.still.v?p1(SR.pcov.v/SR.still.v*100)+' of still-refusal':'none of these rows files one'),c:GRN}],1.35);
    table(s2,['District','Rows','Reported','Covered','PMCs still refusal','PMCs covered'],
     (SBCD.rdistricts||[]).slice(0,9).map(x=>[sbCut(x.dn,16),n0(x.cN),n0(x.repC.v),n0(x.covC.v),{t:n0(x.still.v),c:['FEE2E2','991B1B']},n0(x.pcov.v)]),
     {x:0.5,y:2.95,w:6.2,colW:[1.6,0.62,0.88,0.85,1.25,1.0],rh:0.3,fs:9,col:SBPL});
    table(s2,['District','Union council','Clusters rep.','Clusters cov.','Children rep.','Children cov.'],
     (SBCD.clusters||[]).map(x=>[sbCut(x.dn,14),sbCut(x.u,15),n0(x.repC),{t:n0(x.covC)+(x.flag?' ▲':''),c:x.flag?['FEE2E2','991B1B']:null},n0(x.repCh),n0(x.covCh)]),
     {x:7.0,y:2.95,w:5.83,colW:[1.15,1.45,0.85,0.85,0.82,0.71],rh:0.3,fs:9,col:SBPL});
    note(s2,(SBCD.warn&&SBCD.warn.length?SBCD.warn[0]+' ':'')
     +(SR.excC?n0(SR.excC)+' cluster row'+(SR.excC===1?'':'s')+' file more covered clusters than they report (▲, shown as filed, never capped). ':'')
     +'A cluster row folds every team-level report filed for that union council, so rows are neither unique clusters nor children. Clusters and PMCs are counted on the refusal workbook\u2019s own denominators and are never added to the barrier records or the campaign return.',
     {x:0.5,y:6.42,w:12.3,h:0.55,fs:9});
   }else{
    table(s2,['District','Tehsil','Union council','UC code','Barrier','Resolution',SBCD.targetLabel,'Vaccinated','Still missed','Households'],
     (SBCD.register||[]).slice(0,10).map(r=>[sbCut(r.dn,14),sbCut(r.t,12),sbCut(r.u,16),sbCut(r.c,9),sbCut(r.why,10),sbCut(r.st,12),n0(r.tg),n0(r.cov),{t:n0(r.miss),c:['FEE2E2','991B1B']},n0(r.hh)]),
     {x:0.5,y:1.45,w:12.3,colW:[1.45,1.15,1.6,0.9,1.05,1.2,1.05,1.0,1.0,0.9],rh:0.32,fs:8.6,col:SBPL});
    note(s2,'The 10 heaviest rows in the barrier register for '+SBCD.campaign.label+', sorted by the register\u2019s own still-missed column. Names, CNICs, phone numbers and addresses are dropped at import, so a row traces only to its union council. '+SBCD.quality,
     {x:0.5,y:5.6,w:12.3,h:0.9,fs:9.5});}}
  window.SBCDECK=SBCD;}

