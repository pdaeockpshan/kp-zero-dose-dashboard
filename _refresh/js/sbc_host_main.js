 // 17 SBC boycotts & access barriers
 if(D.sel[17]){const SBPL='5B4284',SBCD=D.sbc;
  if(SBCD&&SBCD.found){
   const S=SBCD.stats,DS=SBCD.districts,RC=SBCD.rstats;
   const sbCut=(t,n)=>{t=String(t==null?'':t);return t.length>n?t.slice(0,n-1)+'…':t;};
   const sbRag=v=>v==null?null:(v>=50?['FDECEC','8C3A3A']:(v>=35?['FCF3E1','8A6414']:['E6F2EE','1F5F50']));
   const sbTbl=(s,head,rows,o)=>{if(!rows.length){note(s,'No rows in this selection.',{x:o.x,y:o.y,w:o.w});return;}
    const fs=o.fs||9.5;
    const hdr=head.map((h,j)=>({text:h,options:{bold:true,color:'FFFFFF',fill:{color:o.col||SBPL},fontSize:fs,align:j?'center':'left',valign:'middle'}}));
    const bd=rows.map((r,i)=>r.map((c,j)=>{const cc=(c&&typeof c==='object')?c:{t:c};
     return {text:String(cc.t==null||cc.t===''?'–':cc.t),options:{fontSize:fs,bold:cc.b!=null?!!cc.b:!j,color:cc.c?cc.c[1]:TXT,
      fill:{color:cc.c?cc.c[0]:(i%2?'FFFFFF':'F9FAFB')},align:j?'center':'left',valign:'middle'}};}));
    s.addTable([hdr,...bd],{x:o.x,y:o.y,w:o.w,colW:o.colW,fontFace:F,rowH:[o.hh||0.32].concat(rows.map(()=>o.rh||0.28)),
     border:{type:'solid',pt:0.5,color:'E5E7EB'},autoPage:false,margin:0.03});};
   const s=base('SBC boycotts & access barriers',SBPL,SBCD.campaign.label+' · owner-shared barrier register read '+SBCD.readLbl+' PKT · '+SBCD.scopeText+(SBCD.narrow||''));
   kpis(s,[{l:'Barrier records',v:n0(S.n),s:n0(S.d)+' reporting districts · '+n0(S.uc)+' coded UCs'},
    {l:'Not resolved',v:n0(S.open),vc:RED,s:n0(S.partial)+' partially resolved · '+n0(S.unknown)+' status unknown'},
    {l:'Resolved',v:n0(S.resolved),vc:GRN,s:'status alone does not confirm vaccination'},
    {l:'Still missed (known)',v:n0(S.missed.v),s:S.missed.n+'/'+S.n+' records filed a figure'},
    {l:'Reported vaccinated',v:n0(S.covered.v),s:S.covered.n+'/'+S.n+' records filed · blanks are unknown'}],SBPL,1.38);
   bars(s,SBCD.bar,SBCD.reasons,SBPL,{x:0.5,y:2.92,w:6.2,h:3.32,title:'Barrier records by reason · '+SBCD.campaign.label,fmt:'#,##0',name:'Records'});
   const TU=DS.slice().sort((a,b)=>(b.n-b.resolved)-(a.n-a.resolved));
   s.addText('Districts with the most unresolved records',{x:7.1,y:2.92,w:5.73,h:0.3,fontFace:F,fontSize:12,bold:true,color:TXT});
   sbTbl(s,['District','Records','Unresolved','% unresolved','Still missed'],
    TU.slice(0,10).map(x=>{const u=x.n-x.resolved;const pu=x.n?u/x.n*100:null;const g=sbRag(pu);
     return [sbCut(x.dn,20),n0(x.n),n0(u),{t:p1(pu),c:g},n0(x.missed.v)];}),
    {x:7.1,y:3.28,w:5.73,colW:[2.03,0.86,0.98,1.0,0.86]});
   note(s,'One row is one barrier report in the register, not one child: the same union council can file several times, and children are never deduplicated across rows or campaigns. This is a boycott and access-barrier log, not a measurement of SBC quality — it does not show whether communication worked. Blank cells are unknown, never zero, and these records are not added to the campaign missed-child or zero-dose counts.',
    {x:0.5,y:6.42,w:12.3,h:0.52,fs:9.5,i:true});
   const s2=base(SBCD.rstats.cN>0?'Refusal clusters and still-refusal PMCs':'Union councils carrying the most barrier records',SBPL,
    SBCD.rstats.cN>0?('second source · '+SBCD.refusal.label+' · refusal workbook read '+SBCD.rreadLbl+' PKT')
     :('no refusal workbook tab for '+SBCD.campaign.label+' · imported refusal rounds: '+((SBCD.refCamps||[]).length?SBCD.refCamps.map(x=>x.label).join(', '):'none in view')));
   if(SBCD.rstats.cN>0){
    kpis(s2,[{l:'Refusal cluster rows',v:n0(RC.cN),s:n0(RC.cD)+' districts · '+n0(RC.cSrc.v)+' team reports folded in'},
     {l:'Clusters reported',v:n0(RC.repC.v),s:RC.repC.n+'/'+RC.cN+' rows filed a figure'},
     {l:'Clusters covered',v:n0(RC.covC.v),s:RC.covC.n+'/'+RC.cN+' rows filed · '+(RC.covC.n&&RC.repC.v?(RC.covC.v/RC.repC.v*100).toFixed(1)+'% of reported':'none of these rows files one')},
     {l:'PMCs still refusal',v:n0(RC.still.v),vc:RED,s:n0(RC.pN)+' coded-UC rows in '+n0(RC.pD)+' districts'},
     {l:'PMCs covered later',v:n0(RC.pcov.v),vc:GRN,s:RC.pcov.n+'/'+RC.pN+' rows filed · '+(RC.pcov.n&&RC.still.v?(RC.pcov.v/RC.still.v*100).toFixed(1)+'% of still-refusal':'none of these rows files one')}],SBPL,1.38);
    s2.addText('District roll-up — the refusal registers',{x:0.5,y:2.92,w:6.2,h:0.3,fontFace:F,fontSize:12,bold:true,color:TXT});
    sbTbl(s2,['District','Rows','Reported','Covered','PMCs still'],
     SBCD.rdistricts.slice(0,9).map(x=>[sbCut(x.dn,18),n0(x.cN),n0(x.repC.v),n0(x.covC.v),{t:n0(x.still.v),c:['FDECEC','8C3A3A']}]),
     {x:0.5,y:3.28,w:6.2,colW:[2.5,0.8,1.0,0.95,0.95]});
    s2.addText('Heaviest cluster rows — union councils',{x:7.1,y:2.92,w:5.73,h:0.3,fontFace:F,fontSize:12,bold:true,color:TXT});
    sbTbl(s2,['District','UC','Clusters rep.','Covered','Children rep.'],
     SBCD.clusters.map(x=>[sbCut(x.dn,15),sbCut(x.u,15),n0(x.repC),{t:n0(x.covC)+(x.flag?' ▲':''),c:x.flag?['FDECEC','8C3A3A']:null},n0(x.repCh)]),
     {x:7.1,y:3.28,w:5.73,colW:[1.55,1.35,0.98,0.85,1.0]});
    note(s2,(SBCD.warn&&SBCD.warn.length?SBCD.warn[0]+' ':'')
     +(RC.excC?(n0(RC.excC))+' cluster row'+(RC.excC===1?'':'s')+' file more covered clusters than they report (▲, shown as filed, never capped). ':'')
     +'A cluster row folds every team-level report for that union council, so rows are not unique clusters and clusters are not children. These counts come from a different workbook with their own denominators and are never added to the barrier records.',
     {x:0.5,y:6.42,w:12.3,h:0.52,fs:9.5,i:true});
   }else{
    kpis(s2,[{l:'Barrier records',v:n0(S.n),s:SBCD.campaign.label+' · '+SBCD.scopeText},
     {l:'Coded UCs',v:n0(S.uc),s:n0(S.uncoded)+' records without a valid UC code'},
     {l:'Unresolved',v:n0(S.n-S.resolved),vc:RED,s:((S.n?(S.n-S.resolved)/S.n*100:null)||0).toFixed(1)+'% of records in view'},
     {l:'Resolved without outcome',v:n0(SBCD.outcome.resNoOut),s:'read resolved, no vaccination figure filed'},
     {l:'Outcome fields blank',v:n0(S.n-S.covered.n),s:(S.n-S.missed.n)+' also have no still-missed count'}],SBPL,1.38);
    s2.addText('Union councils carrying the most still-missed children (register rows)',{x:0.5,y:2.92,w:12.3,h:0.3,fontFace:F,fontSize:12,bold:true,color:TXT});
    sbTbl(s2,['District','Tehsil','UC code','Barrier','Resolution',SBCD.targetLabel,'Vaccinated','Still missed','Households','Campaign day'],
     SBCD.register.slice(0,10).map(r=>[sbCut(r.dn,14),sbCut(r.t,11),sbCut(r.u,15),sbCut(r.why,9),sbCut(r.st,11),n0(r.tg),n0(r.cov),n0(r.miss),n0(r.hh),sbCut(r.day,9)]),
     {x:0.5,y:3.28,w:12.3,colW:[1.5,1.15,1.6,0.95,1.15,1.0,1.0,1.0,1.1,0.85],fs:8.6,rh:0.28});
    note(s2,'Heaviest rows taken from the register as filed. Names, CNICs, phone numbers and addresses are excluded at import, so a row can be traced only to its union council. '+SBCD.quality,
     {x:0.5,y:6.42,w:12.3,h:0.52,fs:9,i:true});}
  }else{
   const s=base('SBC boycotts & access barriers',SBPL,'No barrier register row matches '+D.scope);
   note(s,'The embedded SBC workbook carries '+((SBCD&&SBCD.campaignCount)||0)+' imported campaign tabs. None matches the campaign in view on this deck, so the slide reports no figures rather than carrying an earlier round forward. The barrier register and the refusal cluster registers are separate sources and are never combined with the campaign missed-child counts.',
    {x:0.5,y:1.5,w:12.3,h:0.9,fs:11,i:true});}
 }
