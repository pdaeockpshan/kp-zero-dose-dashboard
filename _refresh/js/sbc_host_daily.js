  // 10b SBC boycotts & access barriers
  const SBCD=(typeof window.SBCAGG==='function')?(function(){try{return window.SBCAGG({match:cdCampOf().l,districts:Array.from(new Set(R.map(r=>r.d))),scope:cdScopeLabel()});}catch(e){return null;}})():null;
  if(SBCD){
   const SBPL='5B4284',SBD=(SBCD.stats)||{},SBDS=(SBCD.districts||[]).slice().sort((a,b)=>(b.n-b.resolved)-(a.n-a.resolved)),SBRC=SBCD.rstats||{};
   const sbCell=(t,o)=>body(t,Object.assign({align:'center'},o||{}));
   const sbRag=v=>v==null?sbCell('\u2013',{fill:{color:'F1F3EF'},color:'8C948B'})
    :(v>=50?sbCell(v.toFixed(1)+'%',{fill:{color:REDT},color:RED,bold:true})
     :(v>=35?sbCell(v.toFixed(1)+'%',{fill:{color:AMBT},color:'9A6A00',bold:true})
      :sbCell(v.toFixed(1)+'%',{fill:{color:GRNT},color:GRN,bold:true})));
   const sbN=v=>v==null?'\u2013':fmt(v);
   sl=p.addSlide();sl.background={color:WHITE};
   chrome(sl,'Boycotts & access barriers \u2014 '+(SBCD.found?SBCD.campaign.label:cdCampOf().l),
    (SBCD.found?SBCD.scopeText+' \u00b7 owner-shared SBC register read '+SBCD.readLbl+' PKT':'no imported SBC tab for this round')
    +(SBCD.narrow||''));
   if(!SBCD.found){
    sl.addText('The SBC workbook is imported for '+(SBCD.campaignCount||0)+' campaign tabs and none of them is '+cdCampOf().l+', so this slide carries no figures rather than borrowing another round. Imported refusal registers cover '+((SBCD.refCamps||[]).length?(SBCD.refCamps||[]).map(x=>x.label).join(', '):'none of the rounds in view')+'.',
     {x:0.35,y:1.30,w:12.63,h:1.1,fontFace:F,fontSize:11,color:'3B4339',valign:'top'});
    hl(sl,'SBC boycotts and access barriers are recorded in a separate register; the dashboard reads it as filed and never infers a barrier where the column is blank.');
   }else{
    row4(sl,[
     ['BARRIER RECORDS',sbN(SBD.n),sbN(SBD.d)+' reporting districts \u00b7 '+sbN(SBD.uc)+' coded UCs',SBPL],
     ['NOT RESOLVED',sbN(SBD.open),sbN(SBD.partial)+' partially resolved \u00b7 '+sbN(SBD.unknown)+' status unknown',RED],
     ['STILL MISSED (KNOWN)',sbN(SBD.missed?SBD.missed.v:null),(SBD.missed?SBD.missed.n:0)+'/'+sbN(SBD.n)+' rows filed a figure',AMB],
     ['REPORTED VACCINATED',sbN(SBD.covered?SBD.covered.v:null),(SBD.covered?SBD.covered.n:0)+'/'+sbN(SBD.n)+' rows filed \u00b7 blanks are unknown',GRN]]);
    sec(sl,'Barrier reasons as filed, and the districts carrying the unresolved load',2.30);
    const sbL=[],sbV=[];
    (SBCD.bar||[]).forEach((l,i)=>{const v=(SBCD.reasons||[])[i]||0;if(v>0){sbL.push(l);sbV.push(v);}});
    if(sbL.length)sl.addChart(p.ChartType.bar,[{name:'Records',labels:sbL,values:sbV}],
     {x:0.35,y:2.62,w:5.9,h:2.6,barDir:'bar',showLegend:false,showValue:true,dataLabelPosition:'outEnd',
      dataLabelFontSize:8.5,dataLabelColor:INK,dataLabelFormatCode:'#,##0',catAxisLabelFontSize:9,catAxisLabelColor:INK,
      catAxisOrientation:'maxMin',valAxisLabelFontSize:8,valAxisLabelColor:GREY,valGridLine:{color:'E8EAE5'},
      chartColors:[SBPL],valAxisMinVal:0,barGapWidthPct:42});
    else sl.addText('No barrier records filed for this round.',{x:0.35,y:3.4,w:5.9,h:0.4,fontFace:F,fontSize:10,color:GREY});
    const sbH=[['District','Records','Unresolved','% unresolved','Still missed'].map(hd)];
    SBDS.slice(0,8).forEach(x=>{const u=x.n-x.resolved,pu=x.n?u/x.n*100:null;
     sbH.push([body(short(x.dn||x.d,20),{bold:true}),sbCell(x.n),sbCell(u),sbRag(pu),sbCell(x.missed?x.missed.v:null)]);});
    sl.addTable(sbH,{x:6.45,y:2.62,colW:[2.15,0.95,1.15,1.25,1.05],rowH:0.30,fontFace:F,fontSize:8.8,
     border:{type:'solid',pt:0.5,color:LINE},valign:'middle'});
    sl.addText('One row is one barrier report, not one child: the same union council can file several times and children are never deduplicated. Blank means unknown, never zero. The register is a boycott and access-barrier log, not a measure of communication quality, and it is never added to the campaign missed-child counts.',
     {x:0.35,y:5.42,w:12.63,h:0.72,fontFace:F,fontSize:8.4,color:'3B4339',valign:'top',lineSpacingMultiple:1.05});
    const sbW=Math.max.apply(null,SBDS.map(x=>x.n-x.resolved).concat([0]));
    hl(sl,(SBDS.length?SBDS[0].dn+' carries the most unresolved barrier reports ('+sbN(sbW)+' of '+sbN(SBDS[0].n)+' records in view)':sbN(SBD.n)+' barrier reports filed')
     +(SBRC&&SBRC.cN?' \u00b7 the refusal registers for this round add '+sbN(SBRC.cN)+' cluster rows and '+sbN(SBRC.still?SBRC.still.v:null)+' coded UCs still at refusal, counted on their own denominator':'')
     +'. Resolved status alone does not confirm vaccination.');
   }
  }

