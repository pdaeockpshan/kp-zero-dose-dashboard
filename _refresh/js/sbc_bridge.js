const SBAR=['Boycott','Security','HR','Other','Unclassified'];
const SST=['Not resolved','Partially resolved','Resolved','Unknown'];
const SBARC=['6B558D','B96542','B28B27','548893','94A3B8'];
const SSTC=['B85656','C6962F','3B8876','94A3B8'];
const SBMON=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
const SBDN=d=>{const L=(typeof LBLP==='object'&&LBLP)?LBLP[d]:null;return L&&L[3]&&L[3].length?L[3].join(' '):String(d==null||d===''?'—':d);};
function sbcDts(s){const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(s||''));if(!m)return String(s||'—');
 return m[3]+'-'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+m[2]-1]+'-'+m[1];}
function sbcMatch(q){const s=norm(q==null?'':String(q));if(!s)return null;
 const ex=campaigns.filter(c=>norm(c.label)===s||norm(c.tab||'')===s||norm(c.id)===s)[0];if(ex)return ex.id;
 let mm=-1;SBMON.forEach((m,i)=>{if(mm<0&&s.indexOf(m)>=0)mm=i;});
 let y=(s.match(/20\d\d/)||[])[0];if(!y){const g=s.match(/\d\d/g)||[];if(g.length)y='20'+g[g.length-1];}
 if(y&&mm>=0){const c=campaigns.filter(c=>String(c.year)===y&&c.month===mm+1)[0];if(c)return c.id;}
 return null;}
function sbcFlags(c){const o={};((c&&c.notes)||[]).forEach(n=>{const m=/^([a-z_][a-z0-9_.]*)=(\d+)$/i.exec(String(n));if(m)o[m[1]]=+m[2];});return o;}
const sbcNum=(r,k)=>r[k]==null?-1:+r[k];
function tLblOf(camp){return ((camp&&camp.notes)||[]).some(n=>String(n).indexOf('target is the source initial')===0)?'Initial under-5 missed':'Under-5 target';}
function sbcAgg(o){o=o||{};const live=!!o.live;
 const refCamps=REFC.campaigns.map(c=>({id:c.id,label:c.label,clusterRows:c.clusterRows,pmcRows:c.pmcRows}));
 const out={found:false,query:String(o.campaign||o.match||''),refCamps:refCamps,bar:SBAR.slice(),statuses:SST.slice(),
  colors:{bar:SBARC.slice(),st:SSTC.slice()},read:SBC.read,readLbl:sbcDts(SBC.read),rread:REFC.read,rreadLbl:sbcDts(REFC.read),
  rsrc:REFC.src,campaignCount:campaigns.length,notes:(SBC.notes||[]).slice(),unmapped:[],
  yearRange:(function(){const ys=campaigns.map(c=>String(c.year)).sort();return ys.length?(ys.length===1?ys[0]:(ys[0]+'–'+ys[ys.length-1])):'—';})()};
 const cid=live?state.cp:(o.campaign||sbcMatch(o.match));
 const camp=campaigns.filter(c=>c.id===cid)[0];if(!camp)return out;
 let rs,cs,ps,scT,gok=null;
 if(live){rs=scoped();cs=rscoped('c');ps=rscoped('p');scT=scope(true)||'All reporting areas';}
 else{
  const DS=new Set((o.districts||[]).map(rDist)),DV=new Set((o.divisions||[]).map(v=>norm(String(v))));
  const hasD=DS.size>0,hasV=DV.size>0;
  gok=r=>(!hasD||DS.has(r._d))&&(!hasV||DV.has(norm(String(r._dv))));
  rs=rows.filter(r=>r.cp===camp.id&&gok(r));
  cs=refcC.filter(r=>r.cp===camp.id&&gok(r));
  ps=refcP.filter(r=>r.cp===camp.id&&gok(r));
  scT=o.scope||'Khyber Pakhtunkhwa (all districts)';}
 const s=stats(rs),ds=districts(rs);
 ds.forEach(x=>{const a=rs.filter(r=>r._d===x.d);x.dn=SBDN(x.d);x.unres=x.n-x.resolved;x.openP=x.n?x.open/x.n*100:0;
  x.whyN=SBAR.map(l=>a.filter(r=>r.why===l).length);});
 const rc=rstats(cs,ps),rd=rdistricts(cs,ps);
 rd.forEach(x=>x.dn=SBDN(x.d));
 const meta=REFC.campaigns.filter(c=>c.id===camp.id)[0]||null;
 const rmeta=meta||{label:camp.label,notes:[]};
 const oc={both:rs.filter(r=>r.covered!=null&&r.missed!=null).length,cov:rs.filter(r=>r.covered!=null).length,
  miss:rs.filter(r=>r.missed!=null).length,neither:rs.filter(r=>r.covered==null&&r.missed==null).length,
  resNoOut:rs.filter(r=>r.status==='Resolved'&&r.covered==null).length,
  openWithOut:rs.filter(r=>r.status==='Not resolved'&&r.covered!=null).length};
 const reg=rs.slice().sort((a,b)=>(sbcNum(b,'missed')-sbcNum(a,'missed'))||(sbcNum(b,'postmissed')-sbcNum(a,'postmissed'))
  ||(sbcNum(b,'na')-sbcNum(a,'na'))||String(a._d).localeCompare(String(b._d))).slice(0,12)
  .map(r=>({dn:SBDN(r._d),t:r.t||'—',u:r.u||'—',c:r.c||'—',why:r.why||'—',st:r.status||'—',miss:r.missed,cov:r.covered,
   tg:r.target,na:r.na,ref:r.ref,pm:r.postmissed,day:r.day,hh:r.hh}));
 const cls=cs.slice().sort((a,b)=>(sbcNum(b,'repC')-sbcNum(a,'repC'))||(sbcNum(b,'repCh')-sbcNum(a,'repCh'))||String(a.c).localeCompare(String(b.c))).slice(0,8)
  .map(r=>({dn:SBDN(r._d),t:r._t||'—',u:r._u||'—',c:r.c,repC:r.repC,covC:r.covC,repCh:r.repCh,covCh:r.covCh,src:r.src,
   flag:r.covC!=null&&r.repC!=null&&r.covC>r.repC}));
 const pms=ps.slice().sort((a,b)=>(sbcNum(b,'still')-sbcNum(a,'still'))||(sbcNum(b,'cov')-sbcNum(a,'cov'))||String(a.c).localeCompare(String(b.c))).slice(0,8)
  .map(r=>({dn:SBDN(r._d),t:r._t||'—',u:r._u||'—',c:r.c,still:r.still,cov:r.cov,src:r.src}));
 const hrows=live?scoped(true):rows.filter(gok);
 const hcamp=live?campaigns.filter(c=>!state.year||String(c.year)===String(state.year)):campaigns;
 const hset=new Set(hcamp.map(c=>c.id));
 const hist=hcamp.map(c=>Object.assign({label:c.label,id:c.id,order:c.year*12+c.month},stats(hrows.filter(r=>r.cp===c.id))))
  .sort((a,b)=>b.order-a.order||String(a.id).localeCompare(String(b.id)));
 const yb={};
 hrows.filter(r=>hset.has(r.cp)).forEach(r=>{const y=String(r.cp).slice(0,4);
  const a=yb[y]||(yb[y]={y:y,n:0,open:0,partial:0,resolved:0,ds:new Set(),cps:new Set()});
  a.n++;a.cps.add(r.cp);if(r._d)a.ds.add(r._d);
  if(r.status==='Not resolved')a.open++;else if(r.status==='Partially resolved')a.partial++;else if(r.status==='Resolved')a.resolved++;});
 const years=Object.keys(yb).map(k=>{const a=yb[k];
  return {y:a.y,n:a.n,open:a.open,partial:a.partial,unres:a.open+a.partial,resolved:a.resolved,d:a.ds.size,camps:a.cps.size};})
  .sort((a,b)=>String(a.y).localeCompare(String(b.y)));
 const unmapped=ds.filter(x=>!(typeof LBLP==='object'&&LBLP&&LBLP[x.d])).map(x=>x.dn||x.d);
 return Object.assign(out,{found:true,
  campaign:{id:camp.id,label:camp.label,tab:camp.tab||String(camp.label),year:camp.year,month:camp.month,rows:camp.rows},
  refusal:meta?{id:meta.id,label:meta.label,clusterRows:meta.clusterRows,pmcRows:meta.pmcRows,notes:(meta.notes||[]).slice()}
   :{id:null,label:camp.label,clusterRows:0,pmcRows:0,notes:[]},
  scopeText:scT,stats:s,districts:ds,reasons:SBAR.map(l=>rs.filter(r=>r.why===l).length),reasonLabels:SBAR.slice(),
  statusesN:SST.map(l=>rs.filter(r=>r.status===l).length),
  blankWhy:rs.filter(r=>!r.why).length,blankStatus:rs.filter(r=>!r.status).length,
  outcome:oc,register:reg,rstats:rc,rdistricts:rd,clusters:cls,pmcs:pms,warn:rwarn(rmeta,rc),
  hist:hist,years:years,targetLabel:tLblOf(camp),quality:quality(s),flags:sbcFlags(camp),live:live,unmapped:unmapped});}
window.SBCAGG=sbcAgg;window.SBCMATCH=sbcMatch;window.SBCDN=SBDN;window.SBCBAR=SBAR;window.SBCST=SST;
window.SBCCOL={bar:SBARC.slice(),st:SSTC.slice()};window.SBCDTS=sbcDts;
