async function deck(){const b=$('sbcDeck');b.disabled=true;
 try{
  await loadPptx();
  const A=window.SBCAGG({live:true});
  if(!A||A.found===false){toast('The SBC register has no imported tab for this selection.');return;}
  const S=A.stats,DS=A.districts,RC=A.rstats,CL=A.clusters,PM=A.pmcs,RD=A.rdistricts,CAM=A.campaign;
  const p=new window.PptxGenJS();p.layout='LAYOUT_WIDE';
  p.title='SBC boycotts & access barriers — '+CAM.label;
  p.author='KP Polio and Synergy Dashboard';p.company='KP Polio and Synergy Dashboard';
  p.subject='Boycott and access-barrier register, refusal clusters and still-refusal PMCs';
  const PLUM='5B4284',DK='3B2A57',PL2='6B558D',PL4='B9A2D0',INK='2B2740',GRY='6E6880',LINE='E7E3EF',BG='FAF9FC',ZEB='F5F2F9',
   RED='B85656',AMB='C6962F',GRN='3B8876',BLU='548893',MUT='9AA3AF',F='Segoe UI';
  const RT=['FDECEC','8C3A3A'],AT=['FCF3E1','8A6414'],GT=['E6F2EE','1F5F50'];
  const file=stem()+'.pptx';let pg=0;
  const fx=v=>v==null||v===''||isNaN(+v)?'—':fmt(Math.round(+v));
  const pc=(a,bb)=>(!bb||a==null)?'—':(a/bb*100).toFixed(1)+'%';
  const clip=(t,n)=>{t=String(t==null?'':t);return t.length>n?t.slice(0,n-1)+'…':t;};
  const hdSlide=(t,sbT)=>{const s=p.addSlide();s.background={color:BG};
   s.addShape(p.ShapeType.rect,{x:0,y:0,w:13.333,h:0.14,fill:{color:PLUM},line:{color:PLUM}});
   s.addText(String(t),{x:0.5,y:0.28,w:12.3,h:0.52,fontFace:F,fontSize:23,bold:true,color:PLUM});
   s.addText(String(sbT==null?'':sbT),{x:0.5,y:0.84,w:12.3,h:0.3,fontFace:F,fontSize:10.5,color:GRY,fit:'shrink'});
   s.addShape(p.ShapeType.line,{x:0.5,y:6.95,w:12.33,h:0,line:{color:'E5E0EE',width:0.75}});
   s.addText('SBC follow-up pack · '+CAM.label+' · page '+(++pg),{x:0.5,y:6.99,w:9.5,h:0.26,fontFace:F,fontSize:8.5,color:GRY});
   s.addText(String(pg),{x:12.2,y:6.99,w:0.63,h:0.26,fontFace:F,fontSize:8.5,color:GRY,align:'right'});
   return s;};
  const card=(s,x,y,w,h,l,v,li,c)=>{
   s.addShape(p.ShapeType.rect,{x:x,y:y,w:w,h:h,fill:{color:'FFFFFF'},line:{color:LINE,width:0.75}});
   s.addShape(p.ShapeType.rect,{x:x,y:y,w:w,h:0.08,fill:{color:c||PLUM},line:{color:c||PLUM}});
   s.addText(String(l).toUpperCase(),{x:x+0.15,y:y+0.16,w:w-0.3,h:0.26,fontFace:F,fontSize:8.2,bold:true,color:GRY,fit:'shrink'});
   s.addText(String(v),{x:x+0.15,y:y+0.44,w:w-0.3,h:0.52,fontFace:F,fontSize:25,bold:true,color:c||PLUM});
   if(li)s.addText(String(li),{x:x+0.15,y:y+0.99,w:w-0.3,h:h-1.08,fontFace:F,fontSize:8,color:GRY,valign:'top',fit:'shrink'});};
  const note=(s,t,o)=>s.addText(String(t),{x:o.x,y:o.y,w:o.w,h:o.h||0.5,fontFace:F,fontSize:o.fs||9,color:o.c||GRY,italic:!!o.i,valign:'top',lineSpacingMultiple:1.06,fit:'shrink'});
  const sect=(s,t,y)=>{s.addText(String(t),{x:0.5,y:y,w:9.8,h:0.3,fontFace:F,fontSize:12,bold:true,color:DK});
   s.addShape(p.ShapeType.line,{x:0.5,y:y+0.33,w:12.33,h:0,line:{color:PL4,width:0.75}});};
  const hd=(s,t,x,y,w)=>s.addText(String(t),{x:x,y:y,w:w||6,h:0.3,fontFace:F,fontSize:10.5,bold:true,color:DK});
  const bl=(s,a,o)=>s.addText(a.map(t=>({text:String(t),options:{bullet:{indent:14},breakLine:true}})),
   {x:o.x,y:o.y,w:o.w,h:o.h,fontFace:F,fontSize:o.fs||10.5,color:o.c||INK,valign:'top',paraSpaceAfter:o.gap==null?6:o.gap,lineSpacingMultiple:1.04,fit:'shrink'});
  const tb=(s,head,rows,o)=>{const colW=o.colW,W=o.w||12.33,rg=o.rag||[];
   if(!rows.length){note(s,o.empty||'No rows in this selection.',{x:o.x,y:o.y+0.3,w:W});return o.y;}
   const h1=head.map((h,j)=>({text:String(h),options:{bold:true,color:'FFFFFF',fill:{color:o.col||PLUM},fontSize:o.fs||8.6,align:(!o.left&&j)?'center':'left',valign:'middle'}}));
   const rr=rows.map((rw,i)=>rw.map((cc,j)=>{const cell=(cc&&typeof cc==='object'&&!Array.isArray(cc))?cc:{t:cc};
    let fg=cell.f||(i%2?'FFFFFF':ZEB),ik=cell.c==null?INK:cell.c;
    if(rg.indexOf(j)>=0&&cell.r!=null){const v=+cell.r;const bd=v>=50?RT:(v>=35?AT:GT);fg=bd[0];ik=bd[1];}
    return {text:String(cell.t==null||cell.t===''?'—':cell.t),
     options:{fontSize:o.fs||8.6,bold:cell.b!=null?!!cell.b:(j===0),color:ik,fill:{color:fg},
      align:(!o.left&&j)?'center':'left',valign:'middle'}};}));
   const rh=o.rh||0.285,hh=o.hh||0.32;
   s.addTable([h1].concat(rr),{x:o.x,y:o.y,w:W,colW:colW,fontFace:F,rowH:[hh].concat(rr.map(()=>rh)),
    border:{type:'solid',pt:0.5,color:LINE},autoPage:false,margin:0.03});
   return o.y+hh+rr.length*rh;};
  const trow=(s,cells,o)=>{const colW=o.colW;
   const h1=o.head.map((h,j)=>({text:String(h),options:{bold:true,color:'FFFFFF',fill:{color:o.col||DK},fontSize:o.fs||8.2,align:j?'center':'left',valign:'middle'}}));
   const b1=cells.map((cc,j)=>({text:String(cc==null?'—':cc),options:{bold:true,fontSize:o.fs||8.6,color:'FFFFFF',
    fill:{color:o.col||DK},align:j?'center':'left',valign:'middle'}}));
   s.addTable([h1,b1],{x:o.x,y:o.y,w:o.w||12.33,colW:colW,fontFace:F,rowH:[0.28,0.34],
    border:{type:'solid',pt:0.5,color:LINE},autoPage:false,margin:0.03});};
  const ch=(s,labels,values,o)=>{const pairs=[];
   labels.forEach((l,i)=>{if((+values[i]||0)>0)pairs.push({l:String(l),v:+values[i]||0});});
   if(!pairs.length){note(s,'Nothing filed in this selection.',{x:o.x,y:o.y+0.6,w:o.w});return;}
   s.addChart(p.ChartType.bar,[{name:o.name||'Records',labels:pairs.map(x=>x.l),values:pairs.map(x=>x.v)}],
    Object.assign({x:o.x,y:o.y,w:o.w,h:o.h,barDir:'bar',chartColors:o.cols||[PLUM],showTitle:false,showLegend:false,showValue:true,
     dataLabelFontSize:8.5,dataLabelColor:INK,dataLabelFormatCode:o.fmt||'#,##0',dataLabelPosition:'outEnd',
     catAxisLabelFontSize:8.5,catAxisLabelFontFace:F,catAxisLabelColor:INK,catAxisOrientation:'maxMin',catAxisLabelWrap:true,
     valAxisLabelFontSize:7.5,valAxisLabelColor:GRY,catAxisLineShow:true,valAxisLineShow:false,
     valGridLine:{color:'EFEAF5',size:0.5},catGridLine:{style:'none'},barGapWidthPct:o.gap==null?42:o.gap,valAxisMinVal:0},
     o.max==null?{}:{valAxisMaxVal:o.max}));};
  const UN=DS.map(x=>x.unres||0),MX=Math.max(1,UN.reduce((a,v)=>Math.max(a,v),0));
  const BR=[Math.max(1,Math.round(MX*0.6)),Math.max(1,Math.round(MX*0.3)),Math.max(1,Math.round(MX*0.12))];
  const band=v=>!v?0:(v>BR[0]?3:(v>BR[1]?2:(v>BR[2]?1:0)));
  const RB=['EFE9F5','D3C2E4','A987C4','6E4E93'];
  const TU=DS.slice().sort((a,b)=>(b.unres||0)-(a.unres||0));
  const BCNT=[0,0,0,0,0];DS.forEach(x=>BCNT[band(x.unres)]++);
  const FILLS={};Object.keys(LBLP||{}).forEach(k=>{FILLS[k]='#eef2f7';});
  DS.forEach(x=>{if(LBLP&&LBLP[x.d]){FILLS[x.d]='#'+RB[band(x.unres)];}});
  const unres=S.n-S.resolved,rOK=RC.cN>0;
  const topW=A.reasonLabels[A.reasons.indexOf(Math.max.apply(null,A.reasons))]||'—';
  const LBL=['0 – '+BR[2],(BR[2]+1)+' – '+BR[1],(BR[1]+1)+' – '+BR[0],(BR[0]+1)+' and above'];
  // 1 cover
  {const s=p.addSlide();pg++;
   s.addShape(p.ShapeType.rect,{x:0,y:0,w:13.333,h:7.5,fill:{color:PLUM},line:{color:PLUM}});
   s.addShape(p.ShapeType.rect,{x:0,y:0,w:0.13,h:7.5,fill:{color:'FFD98E'},line:{color:'FFD98E'}});
   s.addShape(p.ShapeType.rect,{x:6.9,y:0,w:6.433,h:7.5,fill:{color:DK},line:{color:DK}});
   s.addText('KP POLIO ERADICATION · EOC DATA & REPORTING',{x:0.85,y:1.15,w:5.7,h:0.3,fontFace:F,fontSize:10.5,bold:true,color:'D9C7EE'});
   s.addText('Boycotts & access barriers',{x:0.85,y:1.62,w:5.85,h:1.5,fontFace:F,fontSize:40,bold:true,color:'FFFFFF',lineSpacingMultiple:0.95});
   s.addText('SBC follow-up pack — '+CAM.label,{x:0.85,y:3.16,w:5.8,h:0.42,fontFace:F,fontSize:17,color:'F1EAF9'});
   s.addShape(p.ShapeType.line,{x:0.85,y:3.78,w:5.2,h:0,line:{color:'8E72AE',width:1.25}});
   s.addText([{text:'Scope  ',options:{bold:true,color:'CBB7E4'}},{text:A.scopeText,options:{color:'FFFFFF',breakLine:true}},
    {text:'Register read  ',options:{bold:true,color:'CBB7E4'}},{text:A.readLbl+' PKT · '+A.campaignCount+' campaign tabs, '+A.yearRange,options:{color:'FFFFFF',breakLine:true}},
    {text:'Refusal registers  ',options:{bold:true,color:'CBB7E4'}},{text:(rOK?(A.refusal.label+' · '+fx(RC.cN)+' cluster rows and '+fx(RC.pN)+' still-refusal PMC rows, read '+A.rreadLbl):('no '+CAM.label+' tab — the registers cover '+((A.refCamps||[]).length?A.refCamps.map(c=>c.label).join(', '):'no other round'))),options:{color:'FFFFFF'}}],
    {x:0.85,y:4.02,w:5.6,h:1.7,fontFace:F,fontSize:11.5,valign:'top',paraSpaceAfter:9,lineSpacingMultiple:1.06});
   s.addText('Each record is a barrier report filed by a team — not a child, and not a measure of SBC impact.',
    {x:0.85,y:6.2,w:5.6,h:0.72,fontFace:F,fontSize:10,italic:true,color:'CBB7E4',valign:'top'});
   [[fx(S.n),'barrier records in view',fx(S.d)+' reporting districts · '+fx(S.uc)+' coded UCs'],
    [fx(S.open),'not resolved',fx(S.partial)+' partially resolved · '+fx(S.unknown)+' status unknown'],
    [fx(S.missed.v),'still missed — known sum',S.missed.n+'/'+S.n+' records filed a figure']].forEach((k,i)=>{
    const y=1.45+i*1.62;
    s.addShape(p.ShapeType.rect,{x:7.5,y:y,w:5.1,h:1.34,fill:{color:'4A3770'},line:{color:'6B558D',width:0.75}});
    s.addShape(p.ShapeType.rect,{x:7.5,y:y,w:0.07,h:1.34,fill:{color:'FFD98E'},line:{color:'FFD98E'}});
    s.addText(String(k[0]),{x:7.75,y:y+0.13,w:4.7,h:0.6,fontFace:F,fontSize:28,bold:true,color:'FFFFFF'});
    s.addText(String(k[1]).toUpperCase(),{x:7.75,y:y+0.72,w:4.7,h:0.28,fontFace:F,fontSize:9.5,bold:true,color:'E4D7F3'});
    s.addText(String(k[2]),{x:7.75,y:y+1.0,w:4.7,h:0.28,fontFace:F,fontSize:8.5,color:'B9A2D0',fit:'shrink'});});
   s.addText('Aggregates and geographic records only — no names, CNICs, phone numbers, addresses or narrative fields.',
    {x:7.5,y:6.4,w:5.2,h:0.6,fontFace:F,fontSize:8.5,color:'B9A2D0',valign:'top'});}
  // 2 headline
  {const s=hdSlide(CAM.label+' — what the register says',A.scopeText+' · register read '+A.readLbl+' · '+fx(S.d)+' reporting districts, '+fx(S.uc)+' coded UCs');
   card(s,0.5,1.30,3.99,1.5,'Barrier records in view',fx(S.n),DS.length+' reporting districts carry a record');
   card(s,4.66,1.30,3.99,1.5,'Not resolved',fx(S.open),pc(S.open,S.n)+' of records in view',RED);
   card(s,8.83,1.30,3.99,1.5,'Partially resolved',fx(S.partial),pc(S.partial,S.n)+' of records · follow-up was incomplete',AMB);
   card(s,0.5,2.92,3.99,1.5,'Resolved',fx(S.resolved),pc(S.resolved,S.n)+' of records · status alone does not confirm vaccination',GRN);
   card(s,4.66,2.92,3.99,1.5,'Still missed — known sum',fx(S.missed.v),S.missed.n+'/'+S.n+' records filed a final still-missed figure');
   card(s,8.83,2.92,3.99,1.5,'Vaccinated — reported sum',fx(S.covered.v),S.covered.n+'/'+S.n+' records filed an outcome',BLU);
   sect(s,'How to read this slide',4.62);
   bl(s,[A.quality,
    'A record is one barrier report, so '+fx(S.n)+' records are not '+fx(S.n)+' children — the same UC can appear again in a later report, and repeats are kept because each was filed separately.',
    'A blank number means the field was not filed, not zero: '+(S.n-S.covered.n)+' records carry no vaccinated figure and '+(S.n-S.missed.n)+' no still-missed figure.',
    'Resolution is the status of the barrier. '+A.outcome.resNoOut+' records marked Resolved have no vaccination outcome recorded.',
    'The refusal clusters later in this pack come from a second register with their own denominators; the two sets are never added together.'],
    {x:0.5,y:5.05,w:12.33,h:1.8,fs:10.5});}
  // 3 barrier mix
  {const s=hdSlide('What stopped the teams','Barrier type recorded on each report · '+CAM.label+' · '+A.scopeText);
   [[fx(S.n),'Records in view',DS.length+' reporting districts',PLUM],
    [topW,'Most-recorded barrier',fx(Math.max.apply(null,A.reasons))+' records',PL2],
    [fx(unres),'Unresolved records',fx(S.open)+' not resolved · '+fx(S.partial)+' partial',RED],
    [fx(S.missed.v),'Still missed (known)',S.missed.n+'/'+S.n+' records filed',AMB],
    [fx(A.blankWhy),'No barrier type',A.blankWhy?'left blank in the source':'every record carries a type',A.blankWhy?MUT:GRN]].forEach((k,i)=>
    card(s,0.5+i*2.4825,1.28,2.4,1.42,k[1],k[0],k[2],k[3]));
   hd(s,'Barrier mix — records by type',0.5,2.95,5.7);
   ch(s,A.reasonLabels,A.reasons,{x:0.5,y:3.32,w:5.45,h:2.75,cols:A.colors.bar,name:'Records'});
   hd(s,'Districts by barrier type — '+Math.min(8,DS.length)+' of '+DS.length+', most still-missed first',6.35,2.95,6.48);
   tb(s,['District','Boycott','Security','HR','Other','Unclass.','Records'],
    DS.slice(0,8).map(x=>[x.dn].concat(x.whyN.map(v=>v)).concat([{t:fx(x.n),b:true}])),
    {x:6.35,y:3.32,w:6.48,colW:[2.03,0.82,0.82,0.66,0.72,0.79,0.64],fs:8.4,rh:0.32,hh:0.42,
     empty:'No district rows in this selection.'});
   note(s,'Bars are barrier reports, not children, and one report can cover a household group. Security and HR barriers route to operations rather than communication counselling, and are not automatically SBC failures. Blank barrier fields stay blank: '+(A.blankWhy?(A.blankWhy+' record'+(A.blankWhy===1?'':'s')+' in view carry no type recorded.'):'every record in view carries a barrier type'),
    {x:0.5,y:6.28,w:12.33,h:0.62,fs:8.8});}
  // 4 resolution vs outcome
  {const s=hdSlide('Resolved is not vaccinated','Resolution status read against the vaccination figures filed on the same record · '+A.scopeText);
   [[fx(S.resolved),'Status = Resolved',pc(S.resolved,S.n)+' of records',GRN],
    [fx(A.outcome.resNoOut),'Resolved, outcome blank','no vaccination figure filed',RED],
    [fx(A.outcome.both),'Both outcome fields','vaccinated and still missed filed',BLU],
    [fx(A.outcome.neither),'Neither outcome field','nothing filed on either column',MUT]].forEach((k,i)=>
    card(s,0.5+i*3.11,1.28,2.97,1.42,k[1],k[0],k[2],k[3]));
   hd(s,'Resolution states — records',0.5,2.95,5.7);
   ch(s,A.statuses,A.statusesN,{x:0.5,y:3.32,w:5.45,h:2.95,cols:A.colors.st,name:'Records'});
   hd(s,'Records by resolution state',6.35,2.95,6.48);
   tb(s,['Resolution','Records','Share of view'],
    [['Not resolved',fx(S.open),pc(S.open,S.n)],['Partially resolved',fx(S.partial),pc(S.partial,S.n)],
     ['Resolved',fx(S.resolved),pc(S.resolved,S.n)],['Unknown',fx(S.unknown),pc(S.unknown,S.n)]],
    {x:6.35,y:3.28,w:6.48,colW:[2.6,1.94,1.94],fs:8.6,rh:0.29,hh:0.32});
   hd(s,'What the outcome columns hold',6.35,4.88,6.48);
   tb(s,['Outcome columns','Records','Share of view'],
    [['Vaccinated figure filed',fx(A.outcome.cov),pc(A.outcome.cov,S.n)],
     ['Still-missed figure filed',fx(A.outcome.miss),pc(A.outcome.miss,S.n)],
     ['Both filed',fx(A.outcome.both),pc(A.outcome.both,S.n)],
     ['Neither filed',fx(A.outcome.neither),pc(A.outcome.neither,S.n)]],
    {x:6.35,y:5.21,w:6.48,colW:[2.6,1.94,1.94],fs:8.6,rh:0.29,hh:0.32});
   note(s,'A record can read Resolved and still carry no vaccination figure: '+A.outcome.resNoOut+' in this view. '+(A.outcome.neither?(A.outcome.neither+' records carry neither outcome column, so those children are unknown, not zero.'):'Every record files at least one of the two outcome columns.')+' Resolution and vaccination are read as two separate questions, never inferred from one another.',
    {x:0.5,y:6.3,w:5.45,h:0.62,fs:8.6});}
  // 5 map
  {const s=hdSlide('Where the unresolved records sit','District shading counts barrier reports whose status is not Resolved · '+CAM.label);
   let drew=false;
   try{const url=await mapPng({fills:FILLS,noLegend:true,labels:true});
    s.addImage({data:url.replace(/^data:/,''),x:0.5,y:1.25,h:5.65,w:5.65*((Math.round(1290*418/588)+60)/1350)});drew=true;}
   catch(e){note(s,'The district map could not be drawn in this browser; the table on the right carries the same figures.',{x:0.5,y:3,w:5.6,fs:11});}
   s.addText('Unresolved records per district',{x:6.6,y:1.3,w:6.2,h:0.28,fontFace:F,fontSize:11,bold:true,color:DK});
   LBL.forEach((L,i)=>{const y=1.66+i*0.27;
    s.addShape(p.ShapeType.rect,{x:6.6,y:y,w:0.26,h:0.22,fill:{color:'#'+RB[i]},line:{color:'C9C2D6',width:0.5}});
    s.addText(L+'  ('+BCNT[i+1]+' district'+(BCNT[i+1]===1?'':'s')+')',{x:6.95,y:y-0.03,w:5.85,h:0.28,fontFace:F,fontSize:9,color:INK,valign:'middle'});});
   s.addShape(p.ShapeType.rect,{x:6.6,y:2.74,w:0.26,h:0.22,fill:{color:'eef2f7'},line:{color:'C9C2D6',width:0.5}});
   s.addText('No barrier record in this selection  ('+BCNT[0]+' district'+(BCNT[0]===1?'':'s')+')',{x:6.95,y:2.71,w:5.85,h:0.28,fontFace:F,fontSize:9,color:INK,valign:'middle'});
   hd(s,'Heaviest unresolved load',6.6,3.16,6.2);
   tb(s,['District','Unresolved','Not resolved','% not resolved','Still missed'],
    TU.slice(0,7).map(x=>[x.dn,fx(x.unres),fx(x.open),pc(x.open,x.n),fx(x.missed.v)]),
    {x:6.6,y:3.5,w:6.23,colW:[2.15,1.06,1.06,1.0,0.96],fs:8.2,rh:0.29,hh:0.42,rag:[3]});
   note(s,'Shading counts reports, not children; one district can file several reports on the same UC. Bands are cut from the maximum in this view ('+fx(MX)+' unresolved records'+(TU[0]?(' in '+TU[0].dn):'')+'). '
    +(A.unmapped.length
      ?(A.unmapped.join(', ')+(A.unmapped.length===1?' has':' have')+' records but no shape on the KP district layer, so '+(A.unmapped.length===1?'it is':'they are')+' counted in the totals and never shaded. ')
      :(S.unmatchedD
        ?('Only '+S.unmatchedD+' record'+(S.unmatchedD===1?'':'s')+' in view carry an unmatched district label. ')
        :'Every reporting district has a shape. '))
    +'Colour is read on the % not resolved column: '+pc(unres,S.n)+' of records in view are unresolved.',
    {x:6.6,y:6.05,w:6.23,h:0.85,fs:8.2});}
  // 6 district follow-up
  {const s=hdSlide('District follow-up list','Ordered by children still missed as reported, then by unresolved records · '+CAM.label);
   const yEnd=tb(s,['District','Records','Coded UCs','Unresolved','Unresolved share','Still missed','Vaccinated'],
    DS.slice(0,12).map(x=>[{t:x.dn},fx(x.n),fx(x.uc),fx(x.unres),{t:pc(x.unres,x.n),r:x.n?x.unres/x.n*100:null},fx(x.missed.v),fx(x.covered.v)]),
    {x:0.5,y:1.3,w:12.33,colW:[3.5,1.25,1.35,1.45,1.75,1.5,1.53],fs:9,rh:0.33,hh:0.34,rag:[4]});
   trow(s,['Selected view total — '+clip(A.scopeText,40),fx(S.n),fx(S.uc),fx(unres),pc(unres,S.n),fx(S.missed.v),fx(S.covered.v)],
    {head:['Scope','Records','Coded UCs','Unresolved','Unresolved share','Still missed','Vaccinated'],
     x:0.5,y:(yEnd||5.9)+0.12,w:12.33,colW:[3.5,1.25,1.35,1.45,1.75,1.5,1.53],fs:8.4});
   note(s,'The total row is the roll-up of the '+DS.length+' reporting districts inside this selection, not the province. Still missed and Vaccinated sum only what districts filed: '+S.missed.n+' of '+S.n+' records carry a still-missed figure and '+S.covered.n+' a vaccination figure, so a blank is unknown rather than zero. Unresolved share = reports not marked Resolved, over the district\'s own records.',
    {x:0.5,y:6.4,w:12.33,h:0.5,fs:8.6});}
  // 7 register extract
  {const s=hdSlide('Register extract — heaviest records','Top '+A.register.length+' of '+fx(S.n)+' records by children still missed, then still missed after NA and refusal · '+CAM.label);
   tb(s,['District','Tehsil','UC','UC code','Barrier','Resolution',A.targetLabel,'Vacc.','Missed','After N/R'],
    A.register.map(r=>[r.dn,clip(r.t,16),clip(r.u,22),r.c||'—',r.why,r.st,fx(r.tg),fx(r.cov),fx(r.miss),fx(r.pm)]),
    {x:0.5,y:1.3,w:12.33,colW:[1.35,1.2,1.85,0.95,0.95,1.2,0.85,0.95,0.95,1.08],fs:7.8,rh:0.355,hh:0.36,left:true,
     empty:'No records in this selection.'});
   note(s,'Columns are copied from the register exactly as filed. "After N/R" is the reported still-missed count after children not available and refusals were taken out. '
    +A.targetLabel+' is the target column as reported on this tab. No name, CNIC, phone number, address or narrative field is extracted, so a row identifies a union council, never a child. '
    +(S.uncoded?('Those '+S.uncoded+' record'+(S.uncoded===1?'':'s')+' in view '+(S.uncoded===1?'has':'have')+' no valid UC code and cannot be traced to a UC.'):'Every record in view carries a UC code.'),
    {x:0.5,y:6.05,w:12.33,h:0.85,fs:8.4});}
  // 8 refusal registers
  {const s=hdSlide('Refusal clusters and still-refusal PMCs',rOK?('Second source: '+A.refusal.label+' · '+fx(RC.cN)+' cluster rows and '+fx(RC.pN)+' PMC rows · read '+A.rreadLbl+' PKT')
    :('No refusal tab for '+CAM.label+' · the imported registers cover '+((A.refCamps||[]).length?A.refCamps.map(c=>c.label).join(', '):'no round at all')));
   if(!rOK){
    bl(s,A.warn.length?A.warn:['The refusal workbook has no tab for '+CAM.label+'.'],{x:0.5,y:1.4,w:12.33,h:1.5,fs:11.5});
    note(s,'The refusal registers hold '+A.refCamps.map(c=>c.label+' ('+fx(c.clusterRows)+' cluster rows, '+fx(c.pmcRows)+' PMC rows)').join('; ')+'.'
     +(A.warn.length?' Each register is a separate workbook: cluster rows count team reports, PMC rows count union councils, and neither is added to the barrier record counts on the earlier pages.':' A campaign missing from that list was not reported to this workbook; it is not evidence that no refusal took place.'),
     {x:0.5,y:3.35,w:12.33,h:0.8,fs:9.5});
    hd(s,'Boycott records from the barrier register — same campaign',0.5,4.4,8);
    tb(s,['District','Boycott records','Unresolved','Still missed'],
     DS.slice(0,6).map(x=>[x.dn,fx(x.whyN[0]),fx(x.unres),fx(x.missed.v)]),
     {x:0.5,y:4.74,w:12.33,colW:[4.33,2.7,2.6,2.7],fs:9,rh:0.3,hh:0.32});
   }else{
    [[fx(RC.cN),'Refusal cluster rows',fx(RC.cD)+' districts · '+fx(RC.cSrc.v)+' team reports folded in'],
     [fx(RC.repC.v),'Clusters reported',RC.repC.n+'/'+RC.cN+' rows filed a figure'],
     [fx(RC.covC.v),'Clusters covered',RC.covC.n+'/'+RC.cN+' rows filed · '+(RC.covC.n?pc(RC.covC.v,RC.repC.v)+' of reported':'none of these rows files one')],
     [fx(RC.repCh.v),'Children in clusters',fx(RC.covCh.v)+' covered · '+pc(RC.covCh.v,RC.repCh.v)+' of reported'],
     [fx(RC.still.v),'PMCs still refusal',fx(RC.pN)+' coded-UC rows in '+fx(RC.pD)+' districts'],
     [fx(RC.pcov.v),'PMCs covered',RC.pcov.n+'/'+RC.pN+' rows filed · '+(RC.pcov.n?pc(RC.pcov.v,RC.still.v)+' of still-refusal':'none of these rows files one')]].forEach((k,i)=>
     card(s,0.5+i*2.08,1.28,1.93,1.42,k[1],k[0],k[2],i===4?RED:(i===5?GRN:PLUM)));
    hd(s,'District roll-up — '+Math.min(7,RD.length)+' of '+RD.length+', most still-refusal PMCs first',0.5,2.9,6.03);
    tb(s,['District','Rows','Clusters reported','Clusters covered','PMCs still refusal','PMCs covered'],
     RD.slice(0,7).map(x=>[x.dn,fx(x.cN),fx(x.repC.v),fx(x.covC.v),fx(x.still.v),fx(x.pcov.v)]),
     {x:0.5,y:3.24,w:6.03,colW:[1.45,0.7,1.02,1.02,1.06,0.78],fs:7.6,rh:0.3,hh:0.48});
    hd(s,'Heaviest cluster rows — top '+CL.length,6.35,2.9,6.48);
    tb(s,['District','Tehsil','UC code','Clusters rep.','Clusters cov.','Children rep.','Children cov.'],
     CL.map(x=>[x.dn,clip(x.t,14),x.c,fx(x.repC),x.covC==null?'—':(x.flag?fx(x.covC)+' ▲':fx(x.covC)),fx(x.repCh),fx(x.covCh)]),
     {x:6.35,y:3.24,w:6.48,colW:[1.2,1.02,0.86,0.86,0.9,0.82,0.82],fs:7.6,rh:0.3,hh:0.48,left:true});
    note(s,(A.warn.length?A.warn[0]+' ':'')
     +(RC.excC?RC.excC+' cluster row'+(RC.excC===1?'':'s')+' file more covered clusters than they report; those rows carry ▲ and are published as filed, never capped, because the register is the record. ':'')
     +(PM.length?('Heaviest still-refusal PMCs: '+PM.slice(0,4).map(x=>x.dn+' '+fx(x.still)+' ('+fx(x.cov)+' covered)').join(', ')+'.'):'')
     +' A cluster row folds every team-level report filed for that UC, so rows are not unique clusters and not children; both registers keep their own denominators and are never added to the barrier record count above.',
     {x:0.5,y:5.9,w:12.33,h:0.95,fs:8.4});}
   }
  // 9 campaign history
  {const s=hdSlide('Campaign history — records, not children',
    (A.years.length?('Barrier reports across '+A.years.map(y=>y.y).join(', ')):'No campaign tabs')+' · '+A.campaignCount+' tabs imported · '+A.scopeText);
   hd(s,'Newest '+Math.min(12,A.hist.length)+' imported tabs',0.5,1.28,6.6);
   tb(s,['Campaign tab','Districts','Records','Coded UCs','Unresolved','Still missed'],
    A.hist.slice(0,12).map(h=>[clip(h.label,24),fx(h.d),fx(h.n),fx(h.uc),fx(h.open+h.partial),fx(h.missed.v)]),
    {x:0.5,y:1.62,w:6.6,colW:[2.05,0.85,0.8,0.75,1.0,1.15],fs:8.2,rh:0.32,hh:0.34,left:true});
   hd(s,'Barrier reports by year',7.35,1.28,5.45);
   ch(s,A.years.map(y=>y.y),A.years.map(y=>y.n),{x:7.35,y:1.62,w:5.45,h:2.05,cols:[PL2],name:'Records'});
   hd(s,'Unresolved reports by year',7.35,3.85,5.45);
   ch(s,A.years.map(y=>y.y),A.years.map(y=>y.unres),{x:7.35,y:4.19,w:5.45,h:2.05,cols:[RED],name:'Unresolved'});
   note(s,(A.notes&&A.notes[0]?A.notes[0]+' ':'')
    +'Year totals add reports, so a UC that filed in two campaigns counts twice: '+fx(A.years.reduce((a,y)=>a+y.n,0))+' reports in view ('
    +A.years.map(y=>y.y+' '+fx(y.n)).join(', ')+'). Reporting depth changes between tabs — a thinner tab can mean fewer areas reported rather than fewer barriers — so compare shares, not totals, when reading a trend.',
    {x:0.5,y:5.9,w:6.6,h:1.0,fs:8.2});}
  // 10 sources, definitions, next steps
  {const s=hdSlide('Sources, definitions and next steps','Read these with the slide they support · '+A.scopeText);
   hd(s,'Where these figures come from',0.5,1.26,6.35);
   bl(s,['Barrier register: the owner-shared SBC workbook, tab "'+CAM.tab+'" — '+fx(CAM.rows)+' imported rows, read '+A.readLbl+' PKT. This deck is a snapshot of that import, not a live connection.',
    'Refusal registers: the owner-shared refusal cluster and PMC workbook — two tabs (refusal clusters by campaign × UC × team, still-refusal PMCs by campaign × UC), read '+A.rreadLbl+' PKT'
     +(A.refusal&&A.refusal.id?(' · '+fx(A.refusal.clusterRows)+' cluster rows and '+fx(A.refusal.pmcRows)+' PMC rows for '+A.refusal.label):('; no tab for '+CAM.label))+' · '+fx(A.rstats.cSrc.v)+' and '+fx(A.rstats.pSrc.v)+' team-level reports folded into those rows.',
    'Fields kept: campaign, district, tehsil, UC, UC code, barrier, resolution, target, vaccinated, still missed, households, areas, teams, campaign day, still NA, still refusal, boycott ID. Names, CNICs, phone numbers, addresses and narrative columns are never extracted; the AIC and team name columns of the refusal tabs are dropped in favour of a report count.',
    'Grain: one row = one barrier report in the register, or one campaign × coded UC in the refusal registers. Children are never deduplicated across rows, tabs or campaigns.'],
    {x:0.5,y:1.6,w:6.35,h:3.1,fs:8.8});
   hd(s,'Definitions used on every slide',0.5,4.86,6.35);
   bl(s,['Unresolved = records not marked Resolved (not resolved + partially resolved + status unknown). Still missed = the register\'s own final still-missed column, summed only where filed.',
    'This register is a boycott and access-barrier log. It is not an SBC impact measurement: nothing here scores communication quality or proves why a child was missed.'],
    {x:0.5,y:5.2,w:6.35,h:1.6,fs:8.8});
   hd(s,'Next steps the figures support',6.95,1.26,5.88);
   bl(s,[TU.length?('1. Work the unresolved load first: '+TU.slice(0,3).map(x=>x.dn+' ('+fx(x.unres)+' unresolved of '+fx(x.n)+')').join(', ')+' carry the most in this view.'):'',
    A.outcome.resNoOut?('2. Close the outcome gap on resolved records: '+A.outcome.resNoOut+' read Resolved with no vaccination figure. Verify those children independently before the next round.'):'',
    (S.n-S.covered.n)>0?('3. Backfill what was never filed: '+(S.n-S.covered.n)+' records have no vaccination outcome and '+(S.n-S.missed.n)+' no still-missed count.'):'',
    (S.uncoded||S.unmatchedD)?('4. Fix what cannot be assigned: '+S.uncoded+' record'+(S.uncoded===1?'':'s')+' without a valid UC code'+(S.unmatchedD?(' and '+S.unmatchedD+' with an unmatched district label'):'')+'.'):'',
    rOK&&RC.excC?('5. Reconcile the refusal register with the campaign return: '+RC.excC+' cluster rows file more covered clusters than they report.'):'',
    '6. Route security and HR barriers to operations: '+fx(A.reasons[1]+A.reasons[2])+' records in view are of that kind, and communication follow-up alone will not close them.']
    .filter(Boolean),{x:6.95,y:1.6,w:5.88,h:4.35,fs:9.2,gap:8});
   note(s,(A.flags&&A.flags.covered_exceeds_reported_target?('The import audit flags '+A.flags.covered_exceeds_reported_target+' record'+(A.flags.covered_exceeds_reported_target===1?'':'s')+' on this tab where the vaccinated column exceeds the reported target; the figures are shown as filed, never capped. '):'')
    +'December-2026 targets are under-5 everywhere except Peshawar and Khyber, which run the extended 0–10 band; the register keeps its own target column and this deck does not switch it to the campaign denominator.',
    {x:6.95,y:6.05,w:5.88,h:0.85,fs:8.2});}
  // 11 thank you
  {const s=p.addSlide();pg++;
   s.addShape(p.ShapeType.rect,{x:0,y:0,w:13.333,h:7.5,fill:{color:DK},line:{color:DK}});
   s.addShape(p.ShapeType.rect,{x:0,y:0,w:0.13,h:7.5,fill:{color:'FFD98E'},line:{color:'FFD98E'}});
   s.addShape(p.ShapeType.rect,{x:0,y:5.55,w:13.333,h:1.95,fill:{color:PLUM},line:{color:PLUM}});
   s.addText('Thank you',{x:0.85,y:2.0,w:11.6,h:1.2,fontFace:F,fontSize:48,bold:true,color:'FFFFFF'});
   s.addText('Boycotts & access barriers — '+CAM.label+' · '+A.scopeText,{x:0.85,y:3.32,w:11.6,h:0.42,fontFace:F,fontSize:16,color:'E4D7F3'});
   s.addShape(p.ShapeType.line,{x:0.85,y:3.98,w:6.2,h:0,line:{color:'8E72AE',width:1.25}});
   s.addText('Barrier register read '+A.readLbl+' PKT · refusal registers read '+A.rreadLbl+' PKT · '+A.campaignCount+' campaign tabs, '+A.yearRange,
    {x:0.85,y:4.16,w:11.6,h:0.34,fontFace:F,fontSize:11,color:'CBB7E4'});
   s.addText('Figures are reproduced as filed in the owner-shared registers. Resolution and vaccination are read separately, and no child, household, team or official is named anywhere in this pack.',
    {x:0.85,y:5.9,w:7.4,h:1.0,fontFace:F,fontSize:10.5,color:'E4D7F3',valign:'top',lineSpacingMultiple:1.12});
   s.addText('KP Polio & Synergy Dashboard\nEOC Khyber Pakhtunkhwa',{x:8.6,y:6.05,w:4.1,h:0.9,fontFace:F,fontSize:11,bold:true,color:'FFFFFF',align:'right',valign:'top',lineSpacingMultiple:1.2});}
  await p.writeFile({fileName:file});
  toast('SBC presentation downloaded — 11 slides');
 }catch(e){console.error('SBC deck',e);toast('Could not create the SBC presentation. Please try again.');}
 finally{b.disabled=false;}}
