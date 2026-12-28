/* ================= DETAILED ANALYSIS (pdax) =================
   One scope-aware deep dive for any division, district or custom district set.
   Nothing here re-implements a measure: every figure comes from the build's own
   roll-up primitives (cqDist/cqSum, hrdRows, hmAdvDist, aggE, afpdSum, hrdHRA,
   watchAll). Only count-based measures pool across districts; a percentage-only
   register is rendered one row per district plus the province row, never averaged
   into a total that reads like a count.                                 */
(function(){
'use strict';
var WIN=window;

/* ---------- guards and formatting ---------- */
function el_(i){return document.getElementById(i);}
function H_(s){return esc(String(s==null?'':s));}
function N_(v){return v==null||isNaN(v)?'–':Math.round(v).toLocaleString('en-US');}
function P_(v,dg){return v==null||isNaN(v)?'–':Number(v).toFixed(dg==null?1:dg)+'%';}
function X_(n,d){return (n==null||d==null||!d)?null:n/d*100;}
function S_(a){var t=0,any=false;a.forEach(function(v){if(v!=null&&!isNaN(v)){t+=v;any=true;}});return any?t:null;}
function MEAN(a){var f=a.filter(function(v){return v!=null&&!isNaN(v);});return f.length?f.reduce(function(x,y){return x+y;},0)/f.length:null;}
function kset(keys){var m={};keys.forEach(function(k){m[String(k).toUpperCase()]=1;});return m;}
function has(m,d){return !!m[String(d==null?'':d).toUpperCase()];}
function divNice(v){
  var M=(typeof DIVNICE!=='undefined'&&DIVNICE)?DIVNICE:{};
  if(M[v])return M[v];
  if(v==='DIKHAN')return 'D.I. Khan';
  return String(v||'').charAt(0)+String(v||'').slice(1).toLowerCase();
}
function daStamp(){
  try{
    var e=el_('hUpd'),m=e?/Updated\s+(\d{1,2}-[A-Za-z]{3}-\d{4} \d{2}:\d{2})/.exec(e.textContent||''):null;
    if(m)return m[1]+' PKT';
  }catch(x){}
  return (typeof CQ!=='undefined'&&CQ.asof)?String(CQ.asof):'';
}
function dmy(s){
  if(!s)return '–';
  var m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s).trim());
  if(!m)return String(s);
  var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  return (+m[3])+'-'+MN[+m[2]-1]+'-'+m[1];
}

/* ---------- roster: every division and the districts under it ---------- */
var _RO=null;
function ro(){
  if(_RO)return _RO;
  var D={},V={};
  (typeof ZD!=='undefined'?ZD:[]).forEach(function(r){
    var k=String(r.d||'').trim().toUpperCase();if(!k)return;
    var o=D[k]=D[k]||{d:k,dv:'',ucs:{},tehs:{}};
    if(!o.dv)o.dv=String(r.dv||(typeof D2DV!=='undefined'&&D2DV[k])||'').trim().toUpperCase();
    if(r.c)o.ucs[String(r.c)]=1;
    if(r.t)o.tehs[String(r.t)]=1;
  });
  Object.keys(D).forEach(function(k){
    if(!D[k].dv)return;
    (V[D[k].dv]=V[D[k].dv]||[]).push(k);
  });
  var all=Object.keys(D).sort(function(a,b){return String(DNAME(a)).localeCompare(String(DNAME(b)));});
  Object.keys(V).forEach(function(v){V[v].sort(function(a,b){return String(DNAME(a)).localeCompare(String(DNAME(b)));});});
  var dv=Object.keys(V).sort(function(a,b){return divNice(a).localeCompare(divNice(b));});
  if(!dv.length){dv=['KP'];V={KP:all};}
  _RO={D:D,V:V,dv:dv,all:all};
  return _RO;
}

/* ---------- scope state: its own, never the shared filter bar ---------- */
var DA={div:'',dist:'',sel:[]};
function daKeys(){
  if(DA.sel.length)return DA.sel.slice();
  if(DA.dist)return [DA.dist];
  if(DA.div)return (ro().V[DA.div]||[]).slice();
  return ro().all.slice();
}
function daScopeOf(keys){
  var R=ro(),dvs=[];
  keys.forEach(function(k){var d=R.D[k],v=d?d.dv:'';if(v&&dvs.indexOf(v)<0)dvs.push(v);});
  var ucs=0,tehs=0;
  keys.forEach(function(k){var d=R.D[k];if(d){ucs+=Object.keys(d.ucs).length;tehs+=Object.keys(d.tehs).length;}});
  var lvl,name,div=null;
  if(keys.length>=R.all.length){lvl='province';name='Khyber Pakhtunkhwa (whole province)';}
  else if(keys.length===1){lvl='district';name=DNAME(keys[0])+' district';}
  else{
    var sk=keys.slice().sort().join();
    dvs.forEach(function(v){if(R.V[v]&&R.V[v].slice().sort().join()===sk)div=v;});
    if(div){lvl='division';name=divNice(div)+' division';}
    else{lvl='custom';name=keys.length+' selected districts';}
  }
  if(!div&&lvl!=='province'&&dvs.length===1)div=dvs[0];
  return {keys:keys,level:lvl,name:name,dvs:dvs,div:div,ucs:ucs,tehs:tehs};
}
function daScope(){return daScopeOf(daKeys());}

/* ---------- the six most recent rounds the build carries data for ---------- */
var _RD=null;
function daRounds(){
  if(_RD)return _RD;
  /* CQ.camps is already the build's own newest-first round list; the CQ tab indexes it directly. */
  var have=(CQ.camps||[]).map(function(c,i){return {c:c,ci:i};})
    .filter(function(x){try{return cqDist(x.ci).R.length>0;}catch(e){return false;}});
  _RD=have.slice(0,6).map(function(x){
    return {label:x.c.l,ci:x.ci,v:x.c.v,hist:!!x.c.hist,src:x.c.source||''};
  });
  return _RD;
}
function advIdx(label){
  try{return cmMatch((typeof ADV!=='undefined'&&ADV.c||[]).map(function(c){return c.n;}),label);}catch(e){return -1;}
}
function mpqaRound(label){
  var hit=null;
  (MPQAH.r||[]).forEach(function(x){if(!hit&&cmMatch([x.c],label)===0)hit=x;});
  return hit;
}

/* ---------- 1 · campaign performance ---------- */
function daBandSet(M){
  var pt=0,mx=0,B={};
  CQ_IND.forEach(function(t){
    var b=cqBand(M[t[0]],t[2],t[3],t[4]);
    B[t[0]]=b;if(b){mx+=2;pt+=(b==='g'?2:b==='a'?1:0);}
  });
  var ni=mx/2,sc=ni>=3?pt/mx*100:null;
  return {B:B,ni:ni,sc:sc,cls:sc==null?'n':sc>=75?'g':sc>=50?'a':'r'};
}
function daCampaign(SC){
  var K=kset(SC.keys),out=[];
  daRounds().forEach(function(rd){
    var X=cqDist(rd.ci),R=X.R.filter(function(r){return has(K,r.d);});
    if(!R.length){out.push({label:rd.label,ci:rd.ci,empty:true});return;}
    var S=cqSum(R);
    var M={rd:S.rd,rec:S.rec,fmp:S.fmp,lqp:S.lqp,vp:S.vp,stp:S.stp,srp:S.srp,zc:S.zc};
    var bs=daBandSet(M);
    var F=[];
    R.forEach(function(r){r.F.forEach(function(f){F.push({d:r.d,txt:f[0],sev:f[1]});});});
    var mq=rd.hist?null:mpqaRound(rd.label),MQ=null;
    if(mq){
      var t=[0,0,0,0,0],nd=0;
      SC.keys.forEach(function(d){var a=mq.d&&mq.d[d];if(!a)return;nd++;for(var i=0;i<5;i++)t[i]+=(a[i]||0);});
      MQ={label:mq.c,gen:mq.f,nd:nd,planned:t[0],scored:t[1],pass:t[2],needs:t[3],serious:t[4],
          pct:X_(t[1],t[0]),bands:MPQAH.band,thr:MPQAH.thr,asof:MPQAH.asof};
    }
    out.push({
      label:rd.label,ci:rd.ci,v:rd.v,hist:rd.hist,src:rd.src,nd:R.length,
      sc:bs.sc,cls:bs.cls,ni:bs.ni,B:bs.B,M:M,
      readiness:M.rd,icm:M.rec,fm:M.fmp,lqas:M.lqp,admin:M.vp,stillMissed:M.stp,stillRef:M.srp,zdCov:M.zc,
      /* cqSum pools the ZD register counts; a round with no register columns leaves zc null, and a
         zero-summed zr must not be drawn as a recorded figure of 0. */
      zdRec:(S.zc==null?null:S.zr),
      lq:{n:S.l_n,P:S.l_P,I:S.l_I,F:S.l_F,dn:S.l_dn,tm:S.l_tm,ot:S.l_ot,tt:S.l_tt,
          teamPct:X_((S.l_dn||0)+(S.l_tm||0),S.l_tt)},
      adm:{tg:S.m_tg,vc:S.m_vc,st:S.m_st,na:S.m_sna,rf:S.m_srf,slo:S.m_slo,fromAdmSummary:!!S.admN},
      icm:{rc:S.i_rc,rv:S.i_rv,seen:S.i_seen,fm:S.i_fm,mi:S.i_mi,tdn:S.i_tdn,tm:S.i_tm,na:S.i_na,rf:S.i_rf,
           pca:S.i_pca,unv:S.i_unv,nvfm:S.i_nvfm},
      pre:{dpec:S.p_dpec,must:S.p_must,aic:S.p_aic,trn:S.p_trn,mpv:S.p_mpv,fem:S.p_fem,loc:S.p_loc,
           gov:S.p_gov,adult:S.p_adult,inacc:S.p_inacc},
      flags:F,mpqa:MQ,
      watchD:R.filter(function(r){return r.watch;}).map(function(r){return r.d;}),
      cases:R.filter(function(r){return r.wpv>0;}).map(function(r){return {d:r.d,n:r.wpv};}),
      esPos:R.filter(function(r){return r.esPos;}).map(function(r){return r.d;}),
      rows:R.map(function(r){return {d:r.d,dv:r.dv,sc:r.sc,cls:r.cls,rd:r.rd,rec:r.rec,fmp:r.fmp,lqp:r.lqp,
        vp:r.vp,stp:r.stp,srp:r.srp,zr:r.zr,zc:r.zc,nf:r.F.length};})
    });
  });
  return {rounds:out,ind:CQ_IND,asof:CQ.asof,preUpdate:CQ.pre_update||''};
}

/* ---------- 2 · zero dose over the same rounds ---------- */
function daZero(SC){
  var K=kset(SC.keys),per=[];
  daRounds().forEach(function(rd){
    var ci=advIdx(rd.label);
    if(ci<0){per.push({label:rd.label,missing:true});return;}
    var G=hmAdvDist(ci),r=0,c=0,u=0,nz=0;
    SC.keys.forEach(function(d){var t=G[d];if(!t)return;u+=(t.un||0);r+=(t.rn||0);c+=(t.c||0);nz+=(t.f||0);});
    var o={label:rd.label,ci:ci,nd:u,rec:r,cov:c,pct:X_(c,r),nz:nz,
           src:(ADV.c[ci]&&ADV.c[ci].n)||rd.label,asof:ADV.asof,
           grain:'advance report, '+u+' district row'+(u===1?'':'s')+' summed at UC grain'};
    if(cmMatch([NDZD.label],rd.label)===0){
      var nr=0,ncv=0,nzr=0,nu=0;
      (NDZD.r||[]).forEach(function(a){
        var m=(ADV.u||[])[a[0]];if(!m)return;
        if(!has(K,ADV.ds[m[0]]))return;
        nu++;nr+=a[1]||0;if(a[3]>0){ncv+=a[3];nzr++;}
      });
      o.ndzd={day:NDZD.day,label:NDZD.label,ucRows:nu,rec:nr,cov:ncv,nonZero:nzr,asof:NDZD.asof,read:NDZD.read};
      if(ncv){o.cov=ncv;o.pct=X_(o.cov,o.rec);}
      o.grain='day-'+NDZD.day+' control-room read, '+nu+' UC rows in scope';
    }
    var sm=(ADV.sm||{})[(ADV.c[ci]||{}).n];
    if(sm)o.file={name:sm.f,date:sm.d,rows:sm.n};
    per.push(o);
  });
  var tr=0,tc=0,un=[];
  per.forEach(function(x){if(x.missing)return;tr+=x.rec||0;tc+=x.cov||0;un.push(Math.max(0,(x.rec||0)-(x.cov||0)));});
  var D={nd:0,rec:0,ll:0,rp:0,lp:0};
  (typeof DATA!=='undefined'?DATA:[]).forEach(function(r){
    if(!has(K,r.d))return;D.nd++;D.rec+=r.rep||0;D.ll+=r.ll||0;D.rp+=r.rp||0;D.lp+=r.lp||0;});
  D.pct=X_(D.ll,D.rec);D.pctMay=X_(D.lp,D.rp);
  var V={};
  (typeof VAL!=='undefined'?VAL:[]).forEach(function(r){
    if(!has(K,r.d))return;
    var o=V[r.cp]=V[r.cp]||{cp:r.cp,n:0,vy:0,vn:0,vx:0};
    o.n+=r.n||0;o.vy+=r.vy||0;o.vn+=r.vn||0;o.vx+=r.vx||0;});
  var val=Object.keys(V).map(function(k){var o=V[k];o.pct=X_(o.vy,o.n);return o;}).sort(function(a,b){return b.n-a.n;});
  return {rounds:per,
    total:{rec:tr,cov:tc,pct:X_(tc,tr),worstUncovered:un.length?Math.max.apply(null,un):null},
    digit:D,validation:val,asof:ADV.asof,src:ADV.src};
}

/* ---------- 3 · risk: the build's own six-channel focus rows ---------- */
function daRisk(SC){
  var K=kset(SC.keys),ALL=hrdRows(),R=ALL.filter(function(o){return has(K,o.d);});
  var rank={A:0,B:1,C:2,D:3},dist={},worst='D';
  R.forEach(function(o){dist[o.tier]=(dist[o.tier]||0)+1;if(rank[o.tier]<rank[worst])worst=o.tier;});
  var prov={},pa=0;ALL.forEach(function(o){prov[o.tier]=(prov[o.tier]||0)+1;pa++;});
  var cg=null;
  R.forEach(function(o){
    if(!o.cg)return;
    cg=cg||{ucs:0,tg:0,vc:0,st:0,lo:0,rf:0,pri:0,zr:0,zrc:0,zc:0};
    Object.keys(cg).forEach(function(k){cg[k]+=o.cg[k]||0;});
  });
  var ch={};
  HRDCH.forEach(function(c){
    var seen=0,tot=0;
    R.forEach(function(o){var v=o.ch[c[0]];if(v!=null){seen++;tot+=v;}});
    ch[c[0]]=seen?tot:null;
  });
  var one=R.length===1?R[0]:null;
  function lite(o){
    return {d:o.d,dv:o.dv,tier:o.tier,n:o.n,nd:o.nd,ch:o.ch,hp:o.hp,cat:o.cat,
      catLab:(typeof critLab==='function'?critLab(o.d):''),cb:o.cb,
      vp:o.vp,stp:o.stp,lop:o.lop,zpc:o.zpc,zgap:o.zgap,ep:o.ep,rdn:o.rdn,owe:o.owe,ser:o.ser,
      mq:o.mq,sug:o.sug,wd:(o.wd||[]).map(function(s){return s.replace(/<[^>]+>/g,'');}),
      q:o.q?{rec:o.q.rec,lqp:o.q.lqp,cls:o.q.cls,zc:o.q.zc,zr:o.q.zr}:null,
      cg:o.cg?JSON.parse(JSON.stringify(o.cg)):null};
  }
  return {
    channels:HRDCH,channelText:HRDTT,tierDist:dist,provinceTier:prov,provinceN:pa,worst:worst,
    rows:R.map(lite),
    one:one?lite(one):null,
    pooled:one?null:{cg:cg,ch:ch,
      vp:cg?X_(cg.vc,cg.tg):null,stp:cg?X_(cg.st,cg.tg):null,lop:cg?X_(cg.lo,cg.tg):null,
      zpc:cg?X_(cg.zc,cg.zrc):null,zgap:cg?Math.max(0,cg.zr-cg.zc):0},
    monitor_campaign:(CQ.camps[typeof CQI!=='undefined'?CQI:0]||{}).l||'',
    campLabel:(typeof CAMP!=='undefined'&&typeof LCP!=='undefined')?CAMP[LCP]:''
  };
}

/* ---------- 4 · HRA: two compiled rounds, councils, tally against province ---------- */
function daHra(SC){
  if(typeof HRA==='undefined'||!HRA||!(HRA.u||[]).length)return {missing:true};
  var K=kset(SC.keys),BN=HRA.band||['Low','Medium','High','Excluded'];
  function band(rows){
    var t={n:0,lo:0,me:0,hi:0,ex:0,ach:0,pos:0};
    rows.forEach(function(r){
      t.n++;
      if(r[6]===2)t.hi++;else if(r[6]===1)t.me++;else if(r[6]===0)t.lo++;else t.ex++;
      if(r[6]===3)return;
      t.ach+=r[3]||0;t.pos+=r[4]||0;
    });
    t.pct=X_(t.ach,t.pos);t.scored=t.n-t.ex;return t;
  }
  function inScope(U){return U.filter(function(r){return has(K,HRA.d[r[0]]);});}
  function council(r){
    var sc=r[8]||[],fail=[],ns=0;
    sc.forEach(function(v,j){
      if(v===0){if(HRA.k[j])fail.push(HRA.k[j][0]+' · '+HRA.k[j][1]);}
      else if(v==null||v<0)ns++;
    });
    return {d:HRA.d[r[0]],name:r[1],code:String(r[2]),ach:r[3],pos:r[4],pct:r[5],band:r[6],
      bandLab:BN[r[6]]||String(r[6]),failing:fail,notScored:ns};
  }
  var cur=inScope(HRA.u),may=(HRA.may&&HRA.may.u)?inScope(HRA.may.u):[];
  var C=band(cur),May=band(may),ProvAll=band(HRA.u),Prov=band(HRA.u.filter(function(r){return r[6]!==3;}));
  var mayM={};may.forEach(function(r){mayM[String(r[2])]=council(r);});
  var mig=[];
  cur.forEach(function(r){
    var b=council(r),a=mayM[b.code];if(!a)return;
    if(a.band!==b.band)mig.push({name:b.name,d:b.d,from:a.pct,to:b.pct,fromBand:a.bandLab,toBand:b.bandLab});
  });
  mig.sort(function(x,y){return (x.to-x.from)-(y.to-y.from);});
  function zeroCount(rows){
    var t=(HRA.k||[]).map(function(){return 0;});
    rows.forEach(function(r){
      if(r[6]===3)return;
      (r[8]||[]).forEach(function(v,j){if(v===0)t[j]=(t[j]||0)+1;});
    });
    return t;
  }
  var zp=zeroCount(HRA.u);
  var denomC=Math.max(1,C.n-C.ex),denomP=Math.max(1,ProvAll.n-ProvAll.ex);
  /* The build's focus list — the councils whose failing indicators are named — is Medium + High only,
     so the tally counts there, not across all scored councils. */
  var foc=cur.filter(function(r){return r[6]===1||r[6]===2;});
  var zf=zeroCount(foc),denomF=Math.max(1,foc.length);
  var tally=(HRA.k||[]).map(function(k,j){
    var cp=X_(zf[j]||0,denomF),pp=X_(zp[j]||0,denomP);
    return {group:k[0],name:k[1],n:zf[j]||0,pct:cp,provN:zp[j]||0,provPct:pp,
      ratio:(pp?cp/pp:null)};
  }).sort(function(a,b){return b.n-a.n;});
  return {
    councils:C,previous:May,delta:(C.pct!=null&&May.pct!=null)?C.pct-May.pct:null,
    province:{n:ProvAll.n,lo:ProvAll.lo,me:ProvAll.me,hi:ProvAll.hi,ex:ProvAll.ex,pct:ProvAll.pct,scored:Prov.scored},
    provMediumPct:X_(ProvAll.me,denomP),mediumPct:X_(C.me,denomC),
    bandNames:BN,thr:HRA.thr,asof:HRA.asof,prevAsof:HRA.may?HRA.may.asof:'',
    round:HRA.lbl||'',prevRound:(HRA.may&&HRA.may.lbl)||'',
    rows:cur.map(council).sort(function(a,b){return a.pct-b.pct;}),
    focus:foc.map(council).sort(function(a,b){return a.pct-b.pct;}),focusN:foc.length,
    mayRows:may.map(council),migrations:mig,tally:tally,tallyDenom:denomF,indCount:(HRA.k||[]).length,
    missing:false
  };
}

/* ---------- 5 · routine EPI: windows derived from the register itself ---------- */
function epiMonths(){
  var s={};(typeof EPIM!=='undefined'?EPIM:[]).forEach(function(r){if(r.mo)s[r.mo]=1;});
  return Object.keys(s).sort();
}
function shiftY(mo,dy){var p=String(mo).split('-');return (parseInt(p[0],10)+dy)+'-'+p[1];}
function daEpi(SC){
  var R=(typeof EPIM!=='undefined'?EPIM:[]),mo=epiMonths();
  if(!mo.length)return {missing:true};
  var last=mo.slice(-6),prev=last.map(function(x){return shiftY(x,-1);});
  var y=last[5].slice(0,4),ytdC=mo.filter(function(m){return m.slice(0,4)===y&&m<=last[5];});
  var py=String(+y-1),ytdP=mo.filter(function(m){return m.slice(0,4)===py&&m<=shiftY(last[5],-1);});
  var K=kset(SC.keys),dvs={};
  SC.keys.forEach(function(k){var d=ro().D[k];if(d&&d.dv)dvs[d.dv]=1;});
  function rows(months,inScope){
    return R.filter(function(r){
      if(months.indexOf(r.mo)<0)return false;
      if(!r.ds)return false;
      return r.ds.some(function(d){return inScope(d);});
    });
  }
  function A(months,fn){var a=rows(months,fn);return a.length?aggE(a):null;}
  var inK=function(d){return K[d];},inAll=function(){return true;};
  var scope={
    h6:A(last,inK),h5:A(prev,inK),ytd:A(ytdC,inK),ytd25:A(ytdP,inK)
  };
  var div6=null;
  if(SC.level!=='province'){
    var dr=R.filter(function(r){return last.indexOf(r.mo)>=0&&r.ds&&r.ds.some(function(d){var x=ro().D[d];return x&&dvs[x.dv];});});
    div6=dr.length?aggE(dr):null;
  }
  return {
    months:last,monthsPrev:prev,ytdMonths:ytdC.length,ytdPrevMonths:ytdP.length,
    scope:scope,div6:div6,kp6:A(last,inAll),kpYtd:A(ytdC,inAll),
    monthly:ytdC.map(function(m){var a=rows([m],inK);return {mo:m,a:a.length?aggE(a):null};}),
    ag:(typeof EAG!=='undefined'?EAG:[]),
    lastFull:(typeof EMETA!=='undefined'?EMETA.last_full:''),
    asof:(typeof EMETA!=='undefined'&&EMETA.src)||'',
    missing:false
  };
}
function daDrop(SC){
  var E=(typeof EPIDROP!=='undefined')?EPIDROP:null;
  if(!E||!E.rows||!E.g)return {missing:true};
  var K=kset(SC.keys),ds=[];
  E.rows.forEach(function(r){
    if(!r.ds||!r.ds.some(function(d){return K[d];}))return;
    ds.push({ed:r.ed,dv:r.dv,
      vals:E.g.map(function(x){var t=r[x[0]];return t?t[2]:null;}),
      split:E.g.map(function(x){var t=r[x[0]];return t?t.join(' / '):'';})});
  });
  var one=ds.length===1?ds[0]:null;
  return {
    measures:E.g,meta:E.m||{},rows:ds,province:E.kp||{},
    provVals:E.g.map(function(x){var t=(E.kp||{})[x[0]];return t?t[2]:null;}),
    mean:E.g.map(function(x,j){return MEAN(ds.map(function(d){return d.vals[j];}));}),
    isSingle:!!one,missing:false
  };
}

/* ---------- 6 · surveillance ---------- */
function daSurv(SC){
  var K=kset(SC.keys),out={};
  if(typeof SURVW!=='undefined'&&SURVW&&SURVW.sm){
    var sm=SURVW.sm,dvs=sm.d||{};
    var rows=SC.keys.filter(function(d){return dvs[d];}).map(function(d){return {d:d,name:DNAME(d),v:dvs[d]};});
    var w={asof:SURVW.asof,src:SURVW.src,keys:sm.k,labels:sm.lab,rows:rows,kp:(sm.kp||[]).slice()};
    w.mean=w.keys.map(function(x,j){return MEAN(rows.map(function(r){return r.v[j];}));});
    w.gap=rows.length===1?w.keys.map(function(x,j){
      return (rows[0].v[j]!=null&&w.kp[j]!=null)?rows[0].v[j]-w.kp[j]:null;}):[];
    w.better=(w.gap||[]).filter(function(v){return v!=null&&v>0;}).length;
    out.weekly=w;
  }
  if(typeof AFPD!=='undefined'&&AFPD&&AFPD.dy){
    var per=[];
    (AFPD.yrs||[]).forEach(function(y){
      var a=null;try{a=afpdSum(SC.keys,y);}catch(e){return;}
      if(!a)return;
      var kp=(AFPD.y&&AFPD.y[String(y)])?AFPD.y[String(y)].slice(0,5):null;
      per.push({y:y,n:a.n,ad:a.ad,n7:a.n7,i48:a.i48,zd:a.zd,
        adP:X_(a.ad,a.n),n7P:X_(a.n7,a.n),i48P:X_(a.i48,a.n),zdP:X_(a.zd,a.n),
        kpN:kp?kp[0]:null,kpAdP:kp?X_(kp[1],kp[0]):null});
    });
    out.afp={asof:AFPD.asof,onset:AFPD.onset,src:AFPD.src,years:per,keys:AFPD.k};
  }
  if(typeof ESD!=='undefined'&&ESD){
    var ys=(typeof WMETA!=='undefined'&&WMETA.es_years)||['2024','2025','2026'],es=[];
    ys.forEach(function(y){
      var s=0,p=0,ns=0,ks=0,kp=0,kpos=0;
      Object.keys(ESD).forEach(function(d){
        var e=ESD[d]&&ESD[d][y];if(!e)return;
        ks++;kp+=e[0]||0;kpos+=e[1]||0;
        if(has(K,d)){ns++;s+=e[0]||0;p+=e[1]||0;}
      });
      es.push({y:y,sites:s,pos:p,nd:ns,posPct:X_(p,s),kpSites:kp,kpPos:kpos,kpPosPct:X_(kpos,kp)});
    });
    out.es={years:es,ref:(typeof WMETA!=='undefined'?WMETA.es_asof:'')};
  }
  if(typeof WPV!=='undefined'&&WPV){
    var mine=WPV.filter(function(r){return has(K,String(r.d||'').toUpperCase());});
    out.wpv={n:mine.length,wpv1:mine.filter(function(r){return r.ty==='WPV1';}).length,
      zd:mine.filter(function(r){return r.zd;}).length,kpN:WPV.length,
      months:mine.map(function(r){return {mo:r.on,ty:r.ty,d:r.d};})};
  }
  if(typeof WPVAN!=='undefined'&&WPVAN&&WPVAN.rows){
    var rs=WPVAN.rows.filter(function(r){return has(K,String(r.d||'').toUpperCase());});
    var sc=WPVAN.yrs.map(function(x,i){return S_(rs.map(function(r){return r.c?r.c[i]:0;}))||0;});
    var kp=WPVAN.yrs.map(function(x,i){return S_(WPVAN.rows.map(function(r){return r.c?r.c[i]:0;}))||0;});
    out.wpvHist={yrs:WPVAN.yrs,scope:sc,kp:kp,n:S_(sc),kpN:S_(kp),asof:WPVAN.asof,src:WPVAN.src,
      withCases:WPVAN.yrs.filter(function(x,i){return (sc[i]||0)>0;})};
  }
  return out;
}

/* ---------- 7 · control-room triggers ---------- */
function daTrig(SC){
  if(typeof TRIG==='undefined'||!TRIG||!(TRIG.t||[]).length)return {missing:true};
  var K=kset(SC.keys);
  var t=TRIG.t.map(function(x){
    var s=[0,0,0,0],per=[];
    SC.keys.forEach(function(d){
      var a=x.d&&x.d[d];if(!a)return;
      var rr=[a[0]||0,a[1]||0,a[2]||0,a[3]||0];
      for(var i=0;i<4;i++)s[i]+=rr[i];
      if(rr.some(function(v){return v>0;}))per.push({d:d,v:rr});
    });
    return {id:x.id,l:x.l,camp:x.camp,rule:x.rule,cols:x.cols,tot:x.tot,scope:s,per:per,
      any:s.some(function(v){return v>0;})};
  });
  return {asof:TRIG.asof,day:TRIG.day,uc:TRIG.uc,scopeNote:TRIG.scopeNote,src:TRIG.src,t:t,missing:false};
}

/* ---------- 8 · polio watch list ---------- */
function daWatch(SC){
  var K=kset(SC.keys);
  try{
    if(typeof watchAll!=='function')return {missing:true};
    var A=watchAll()||[];
    var D=(typeof watchD==='function'?watchD():[])||[];
    var mine=D.filter(function(r){return has(K,r.d);}).sort(function(a,b){return b.ds-a.ds;});
    var ucs=A.filter(function(r){return has(K,r.d);}).sort(function(a,b){return a.rk-b.rk;});
    function cw(r){return r?{u:r.u||'',t:r.t||'',d:r.d,dv:r.dv,sc:r.sc,rk:r.rk,w:!!r.w,
      why:(r.why||[]).slice(0,6),miss:(r.miss||[]).slice(0,6)}:null;}
    if(!mine.length&&!ucs.length)return {missing:true};
    return {n:A.length,nd:D.length,ref:(typeof WMETA!=='undefined'?WMETA.ref:''),missing:false,
      onList:mine.filter(function(r){return r.w;}).length,
      rows:mine.map(function(r){return {d:r.d,dv:r.dv,ds:r.ds,rk:r.rk,w:!!r.w,n:r.n,nw:r.nw,
        nc:r.nc,ns:r.ns,nun:r.nun,er:r.er,noES:!!r.noES,blind:!!r.blind,top:cw(r.top)};}),
      councils:ucs.slice(0,12).map(cw),
      best:mine.length?{d:mine[0].d,ds:mine[0].ds,rk:mine[0].rk,w:!!mine[0].w}:null,
      topCouncil:cw(ucs[0]),
      meanDs:mine.length>1?MEAN(mine.map(function(r){return r.ds;})):null};
  }catch(e){return {missing:true,err:String((e&&e.message)||e)};}
}

/* ---------- 9 · caveats generated from what this page actually read ---------- */
function daGaps(SC,F){
  var g=[],M=F.meta;
  var ok=F.campaign.rounds.filter(function(r){return !r.empty;});
  var miss=F.campaign.rounds.filter(function(r){return r.empty;}).map(function(r){return r.label;});
  g.push('Campaign quality reads the six most recent rounds this build carries data for: '+
    ok.map(function(r){return r.label;}).join(', ')+'. The roll-up score for a multi-district scope is computed on pooled counts, not on an average of district scores.');
  if(miss.length)g.push('No campaign-quality row for: '+miss.join(', ')+'.');
  if(F.zero.rounds.filter(function(r){return r.missing;}).length)
    g.push('The advance-report register has no matching round for '+F.zero.rounds.filter(function(r){return r.missing;}).map(function(r){return r.label;}).join(', ')+', so zero dose shows a dash there.');
  g.push('Recorded and covered zero dose are summed per round. A child recorded in two rounds is counted twice, so the rounds total — '
    +N_(F.zero.total.rec)+' recorded, '+N_(F.zero.total.cov)+' covered — is a rounds total, not a count of unique children.');
  F.zero.rounds.forEach(function(r){
    if(r.ndzd)g.push(r.label+': recorded and covered come from the day-'+r.ndzd.day+' control-room read taken '+dmy(r.ndzd.asof)+' ('+r.ndzd.read+'). '+
      (r.ndzd.ucRows-r.ndzd.nonZero)+' of '+r.ndzd.ucRows+' UC rows in scope read zero covered, which in this export means no return was filed for that UC, so '+
      N_(r.ndzd.rec)+' recorded is a floor, not a final count.');
  });
  if(!F.zero.digit.nd)g.push('The zero-dose digitization register carries no UC row inside this scope, so entered-of-reported cannot be computed here; it exists only as a province aggregate.');
  if(SC.level!=='district'){
    g.push('The weekly surveillance log (as of '+dmy((F.surv.weekly||{}).asof)+') and the official dropout register publish percentages with no numerator or denominator. They cannot be pooled, so each is shown as one row per district in scope plus the province row. A mean of those rows is printed for orientation only and is not a rate.');
    g.push('Coverage, dose and target counts do pool exactly: every campaign, AFP, HRA and trigger figure above is a sum of district counts with the percentage recomputed from the sums.');
  }
  if(F.surv.afp)g.push('AFP figures are the master database entered to '+dmy(F.surv.afp.asof)+', onset through '+dmy(F.surv.afp.onset)+', summed across '+M.nd+' district row'+(M.nd===1?'':'s')+'. The UC-linked line list on the surveillance tab is an older separately dated snapshot and is not mixed in here.');
  if(F.epi&&!F.epi.missing)g.push('Routine EPI windows are derived from the register, not hardcoded: the six reported months '+F.epi.months[0]+' to '+F.epi.months[5]+' against the same six months a year earlier, plus '+F.epi.ytdMonths+' months year to date. EPI-MIS is complete through '+F.epi.lastFull+', so a campaign month after that has no EPI row yet.');
  if(F.drop&&!F.drop.missing&&F.drop.rows.length)g.push('The official dropout register covers '+String((F.drop.meta||{}).per||'')+' as read '+dmy((F.drop.meta||{}).asof)+' from '+(F.drop.meta||{}).src+'. Negative cells and values above 100 are reproduced exactly as filed; they mark a target-versus-dose mismatch in the source, not a calculation here.');
  if(!F.hra.missing)g.push('HRA is the portal instrument: '+F.hra.indCount+' indicators scored 0-3 against an adaptive denominator per council, and the Excluded band stays out of the marks ratio. This scope has '+N_(F.hra.councils.n)+' councils, '+N_(F.hra.councils.ex)+' of them excluded.');
  if(F.hra&&!F.hra.missing&&F.hra.delta!=null)g.push('The HRA direction between the '+F.hra.prevRound+' and '+F.hra.round+' compilations is '+(F.hra.delta<0?'down':'up')+' '+P_(Math.abs(F.hra.delta))+' with '+F.hra.migrations.length+' council'+(F.hra.migrations.length===1?'':'s')+' changing band. The risk tier above is a level snapshot; this movement is a separate reading, and a brief that carries only the tier will read the district as calmer than it is.');
  g.push('The risk tier reads its monitoring channel against "'+F.risk.monitor_campaign+'", the round selected on the campaign tabs. Changing that selection anywhere in the dashboard changes this one channel; the other five are fixed to their own latest filed source.');
  g.push('Readiness and micro-plan figures are the last filed returns, not a live feed: MPQA read '+dmy(MPQAH.asof)+', trigger snapshot '+dmy((F.trig.asof||''))+'. A round with no filed return shows a dash, never a zero.');
  g.push('Everything on this page is an aggregate at district level or coarser. No child, household, UC-name-of-monitor or identifier of any individual is carried in the payload that renders it.');
  if(SC.level==='custom')g.push('This scope is a custom district selection made on this tab only. It does not change the shared division/district filter bar and no other tab reads it.');
  return g;
}

/* ---------- facts entry point ---------- */
function daFacts(keys){
  keys=(keys&&keys.length?keys:daKeys()).map(function(k){return String(k).toUpperCase();});
  var SC=daScopeOf(keys);
  var M=ro().D;
  var F={meta:{
      name:SC.name,level:SC.level,keys:SC.keys,dvs:SC.dvs,div:SC.div?divNice(SC.div):'',
      nd:SC.keys.length,ucs:SC.ucs,tehs:SC.tehs,stamp:daStamp(),
      cats:SC.keys.map(function(d){return {d:d,crit:critIx(d),lab:(typeof critLab==='function'?critLab(d):'')};}),
      border:(typeof UCC!=='undefined'&&UCC.a)?UCC.a.filter(function(x){return has(kset(SC.keys),x[0]);}).length:0,
      vintages:{campaign:CQ.asof,advance:ADV.asof,mpqa:MPQAH.asof,
        hra:(typeof HRA!=='undefined'?HRA.asof:''),hraPrev:(typeof HRA!=='undefined'&&HRA.may?HRA.may.asof:''),
        surv:(typeof SURVW!=='undefined'?SURVW.asof:''),afp:(typeof AFPD!=='undefined'?AFPD.asof:''),
        trig:(typeof TRIG!=='undefined'?TRIG.asof:''),epi:(typeof EMETA!=='undefined'?EMETA.last_full:''),
        ndzd:(typeof NDZD!=='undefined'?NDZD.asof:''),
        drop:(typeof EPIDROP!=='undefined'&&EPIDROP.m?EPIDROP.m.asof:'')}
    },rounds:daRounds()};
  F.campaign=daCampaign(SC);
  F.zero=daZero(SC);
  F.risk=daRisk(SC);
  F.hra=daHra(SC);
  F.epi=daEpi(SC);
  F.drop=daDrop(SC);
  F.surv=daSurv(SC);
  F.trig=daTrig(SC);
  F.watch=daWatch(SC);
  F.campaign.monitor=F.risk.monitor_campaign;
  F.gaps=daGaps(SC,F);
  return F;
}

/* ================= render ================= */
function sect(n,t,sub,body){
  return '<div class="da-sec"><div class="da-sh"><span class="da-sn">'+n+'</span><h3>'+H_(t)+
    (sub?'<small>'+H_(sub)+'</small>':'')+'</div></div>'+(body||'')+'</div>';
}
function table(H,rows,cls){
  var empty=!rows||!rows.length;
  return '<div class="da-tbwrap"><table class="da-tbl '+(cls||'')+'"><thead><tr>'+
    H.map(function(h){return '<th>'+h+'</th>';}).join('')+'</tr></thead><tbody>'+
    (empty?'<tr><td colspan="'+H.length+'" class="da-none">Nothing filed for this scope.</td></tr>'
      :rows.map(function(r){return '<tr>'+r.map(function(c){return '<td>'+c+'</td>';}).join('')+'</tr>';}).join(''))+
    '</tbody></table></div>';
}
var CLSC={g:'ok',a:'mid',r:'bad',f:'bad',n:'na'};
function clsTag(c){
  var L=(typeof CLS!=='undefined'&&CLS[c])?CLS[c][0]:String(c||'');
  return '<span class="da-tag '+(CLSC[c]||'na')+'">'+H_(L)+'</span>';
}
function tierTag(t){
  var m={A:'crit',B:'bad',C:'mid',D:'ok'};
  return '<span class="da-tag '+(m[t]||'na')+'">'+H_(t)+'</span>';
}
function num(v,dg){
  if(v==null||isNaN(v))return '<span class="da-dim">–</span>';
  return P_(v,dg==null?1:dg);
}
function cnt(v){
  if(v==null||isNaN(v))return '<span class="da-dim">–</span>';
  return N_(v);
}

function daHead(F){
  var M=F.meta,V=M.vintages;
  var sg=function(n){return Number(n)===1;};
  var nR=F.campaign.rounds.filter(function(r){return !r.empty;}).length;
  var chips=[[(sg(M.nd)?'District':'Districts'),N_(M.nd)],[(sg(M.ucs)?'Union council':'Union councils'),N_(M.ucs)],
    [(sg(nR)?'Round read':'Rounds read'),String(nR)],
    ['Snapshot',H_(M.stamp)]];
  var src=[['campaign',V.campaign],['advance reports',V.advance],['MPQA',dmy(V.mpqa)],['HRA',dmy(V.hra)],
    ['weekly surveillance',dmy(V.surv)],['AFP master',dmy(V.afp)],['triggers',dmy(V.trig)],
    ['EPI-MIS through',V.epi]];
  return '<div class="da-head"><div class="da-kick">EPI Khyber Pakhtunkhwa · EOC-KP · detailed analysis</div>'+
    '<h2>'+H_(M.name)+'</h2>'+
    '<div class="da-sub">'+H_((M.dvs||[]).map(divNice).join(' / '))+
      (M.div?' division':'')+
      ' · '+H_(M.level)+' roll-up · '+N_(M.ucs)+' union councils · aggregate figures only, down to union-council grain</div>'+
    '<div class="da-chips">'+chips.map(function(c){return '<span><b>'+c[1]+'</b>'+H_(c[0])+'</span>';}).join('')+'</div>'+
    '<div class="da-vint">'+src.map(function(c){return '<i>'+H_(c[0])+'</i> '+H_(c[1]||'–');}).join(' · ')+'</div></div>';
}
function daSecCampaign(F){
  var R=F.campaign.rounds.filter(function(r){return !r.empty;});
  if(!R.length)return sect(1,'Campaign performance','no round in this build carries a row for this scope','');
  var H=['Round','Score','Class','Readiness','ICM recall','Finger-marked','LQAS lots passed','Admin coverage','Still missed','Still refusing','ZD covered','Districts'];
  var rows=R.map(function(r){
    return ['<b>'+H_(r.label)+'</b>'+(r.hist?'<small class="da-src">archive</small>':''),
      num(r.sc),clsTag(r.cls),num(r.readiness),num(r.icm),num(r.fm),num(r.lqas),num(r.admin),
      num(r.stillMissed,2),num(r.stillRef,2),num(r.zdCov),cnt(r.nd)];
  });
  var flags=[];
  R.forEach(function(r){(r.flags||[]).forEach(function(f){
    flags.push('<li class="'+(f.sev==='r'?'da-bad':'da-mid')+'"><b>'+H_(r.label)+
      (r.flags.length>1||F.meta.nd>1?' · '+H_(DNAME(f.d)):'')+'</b> '+H_(f.txt)+'</li>');});});
  var under=R.filter(function(r){return r.M.lqp!=null&&r.M.lqp<80;}).length;
  var zq=F.zero.rounds.filter(function(r){return !r.missing&&r.rec!=null&&r.cov!=null;});
  var worst=zq.length?zq.slice().sort(function(a,b){return (b.rec-b.cov)-(a.rec-a.cov);})[0]:null;
  return sect(1,'Campaign performance, the last six rounds',
    'counts pooled across the districts in scope, percentages recomputed from the pooled counts · readiness read '+
    H_(String(F.campaign.preUpdate||'').replace(/^\s*last\s+update:?\s*/i,''))+' · MPQA read '+dmy(MPQAH.asof),
    '<div class="da-kpis">'+
      '<div><b>'+num(R[0].sc)+'</b><span>'+H_(R[0].label)+' composite score</span></div>'+
      '<div><b>'+num(R[0].readiness)+'</b><span>readiness in that same round</span></div>'+
      '<div><b>'+(under?N_(under)+' of '+N_(R.length):'none')+'</b><span>rounds under the 80% LQAS-passed floor</span></div>'+
      '<div><b>'+(worst?N_(worst.rec-worst.cov):'–')+'</b><span>recorded zero-dose children left uncovered in the widest round</span></div>'+
    '</div>'+
    table(H,rows,'da-heat')+
    '<div class="da-two">'+
      '<div class="da-blk"><h4>Where the sources disagree</h4><ul class="da-ul">'+
        (flags.length?flags.join(''):'<li class="da-ok">No source disagreement was raised in any of these rounds for this scope.</li>')+'</ul></div>'+
      '<div class="da-blk"><h4>What each round actually found</h4>'+
        R.map(function(r){
          return '<p class="da-rl"><b>'+H_(r.label)+'</b> — LQAS '+cnt(r.lq.P)+' of '+cnt(r.lq.n)+' lots passed'+
            (r.lq.tt?'; '+cnt(r.lq.dn+r.lq.tm)+' of '+cnt(r.lq.tt)+' missed children were a team miss or a house not visited':'')+
            '; admin '+cnt(r.adm.vc)+' vaccinated of '+cnt(r.adm.tg)+' target, '+cnt(r.adm.st)+' still missed'+
            (r.adm.fromAdmSummary?' <small>(from the coverage summary; the missed-children register stops at May-26)</small>':'')+
            '; zero dose '+cnt(r.zdRec)+' recorded.</p>';}).join('')+
      '</div>'+
    '</div>');
}
function daSecRisk(F){
  var R=F.risk,one=R.one,Hr=F.hra;
  var H=['District','Tier','Channels firing','No data','HRA marks','Coverage','Still missed','ZD covered','ZD gap','OPV-3','Readiness','MPQA serious','Category','Bordering UCs'];
  var rows=R.rows.map(function(o){
    return ['<b>'+H_(DNAME(o.d))+'</b>',tierTag(o.tier),N_(o.n)+' / 6',N_(o.nd),num(o.hp),num(o.vp),
      num(o.stp,2),num(o.zpc),cnt(o.zgap),num(o.ep),num(o.rdn),cnt(o.ser),
      H_(o.catLab||'—'),cnt(o.cb)];
  });
  var why=[];
  R.rows.forEach(function(o){
    (o.wd||[]).forEach(function(s){
      why.push('<li'+(R.rows.length>1?'':'')+'><b>'+H_(DNAME(o.d))+'</b> '+H_(s)+'</li>');});
  });
  var th=(Hr.tally||[]).filter(function(x){return x.n>0;}).slice(0,10);
  var trows=th.map(function(x){
    return [H_(x.group+' · '+x.name),N_(x.n),num(x.pct),num(x.provPct),
      x.ratio==null?'<span class="da-dim">–</span>':(x.ratio>=1.8?'<b class="da-bad">'+x.ratio.toFixed(1)+'×</b>':x.ratio.toFixed(1)+'×')];});
  var pl=one||{tier:R.worst,n:R.rows.reduce(function(a,o){return a+o.n;},0)};
  var gap=R.pooled?R.pooled.zgap:(one?one.zgap:0);
  return sect(2,'Risk analysis',
    'six independent channels read beside each other and never averaged into one score · monitoring channel against '+H_(R.monitor_campaign),
    '<div class="da-kpis">'+
      '<div><b>'+H_(one?one.tier:R.worst)+'</b><span>'+(one?'six-channel tier':'worst tier in scope')+'</span></div>'+
      '<div><b>'+N_(pl.n)+' / 6</b><span>'+(one?'channels firing':'channel hits across '+R.rows.length+' districts')+'</span></div>'+
      '<div><b>'+(Hr.missing?'–':num(Hr.councils.pct))+'</b><span>HRA marks achieved of possible</span></div>'+
      '<div><b>'+cnt(gap)+'</b><span>recorded zero-dose children still uncovered</span></div>'+
    '</div>'+
    table(H,rows)+
    '<div class="da-note">Tier rule: A = five or more channels, or the HRA channel firing with three or more. B = four channels, or HRA firing with one or more. C = two or more channels. D = routine oversight. Province-wide this build places '+
      N_(R.provinceTier.A||0)+((R.provinceTier.A||0)===1?' district in A, ':' districts in A, ')+N_(R.provinceTier.B||0)+' in B, '+N_(R.provinceTier.C||0)+' in C and '+N_(R.provinceTier.D||0)+' in D of '+N_(R.provinceN)+'.</div>'+
    '<div class="da-two">'+
      '<div class="da-blk"><h4>Why each channel fired</h4><ul class="da-ul">'+
        (why.length?why.join(''):'<li class="da-ok">No channel fired: on every one of the six registers this scope sits inside the routine-oversight band. That is a reading of level, not of trend — see the HRA movement beside it.</li>')+
      '</ul></div>'+
      (Hr.missing?'':'<div class="da-blk"><h4>HRA between the two compiled rounds</h4>'+
        '<p class="da-rl">'+N_(Hr.councils.n)+' councils scored in the '+H_(Hr.round)+' compilation — '+N_(Hr.councils.lo)+' Low, '+N_(Hr.councils.me)+' Medium, '+N_(Hr.councils.hi)+' High, '+N_(Hr.councils.ex)+' excluded. '+
        'Marks '+num(Hr.councils.pct)+' against '+num(Hr.previous.pct)+' in '+H_(Hr.prevRound)+
        (Hr.delta!=null?' — a movement of '+P_(Math.abs(Hr.delta))+' '+(Hr.delta<0?'downward':'upward'):'')+
        '. Province sits at '+num(Hr.province.pct)+' with a Medium share of '+P_(Hr.provMediumPct)+' against '+P_(Hr.mediumPct)+' here.</p>'+
        (Hr.migrations.length?'<p class="da-rl"><b>'+N_(Hr.migrations.length)+' councils changed band:</b> '+
          H_(Hr.migrations.slice(0,12).map(function(m){return m.name+' '+(m.from==null?'–':m.from.toFixed(1))+'→'+(m.to==null?'–':m.to.toFixed(1));}).join(', '))+
          (Hr.migrations.length>12?' …':'')+'</p>':'')+
      '</div>')+
    '</div>'+
    (trows.length?'<div class="da-blk"><h4>Which HRA indicators fail here, against the province base rate</h4>'+
      table(['HRA indicator failing in scope councils','Councils','Share of scored councils','Province share','Against province'],trows,'da-sm')+'</div>':'')+
    (Hr.missing?'':'<div class="da-blk"><h4>Councils scored Medium or worse</h4>'+
      table(['Union council','Tehsil / district','Marks %','Band','Indicators at zero'],
        Hr.rows.filter(function(c){return c.band===1||c.band===2;}).map(function(c){
          return ['<b>'+H_(c.name)+'</b> <small>'+H_(c.code)+'</small>',H_(DNAME(c.d)),num(c.pct),clsTag(c.band===2?'r':'a'),
            N_(c.failing.length)+(c.notScored?' <small class="da-src">'+N_(c.notScored)+' not scored</small>':'')];}),'da-sm')+'</div>'));
}
function daSecZero(F){
  var Z=F.zero,R=Z.rounds.filter(function(r){return !r.missing;});
  var H=['Round','Recorded','Covered','Covered %','Uncovered','UCs with a figure','Reading grain'];
  var rows=R.map(function(r){
    return ['<b>'+H_(r.label)+'</b>'+(r.file?' <small class="da-src">'+H_(r.file.name)+'</small>':''),
      cnt(r.rec),cnt(r.cov),num(r.pct),
      (r.rec!=null&&r.cov!=null)?'<b>'+N_(r.rec-r.cov)+'</b>':'<span class="da-dim">–</span>',
      cnt(r.nz),H_(r.grain)];
  });
  return sect(3,'Zero dose, the same six rounds',
    'advance reports as of '+dmy(Z.asof)+' · '+H_(String(Z.src||'').slice(0,120)),
    table(H,rows)+
    '<div class="da-kpis">'+
      '<div><b>'+N_(Z.total.rec)+'</b><span>recorded across '+R.length+' rounds — a rounds total, not unique children</span></div>'+
      '<div><b>'+num(Z.total.pct)+'</b><span>of those recorded children covered</span></div>'+
      '<div><b>'+cnt(Z.total.worstUncovered)+'</b><span>uncovered in the single widest round</span></div>'+
      '<div><b>'+N_(Z.digit.nd)+'</b><span>UC rows in the digitization register</span></div>'+
    '</div>'+
    (Z.digit.nd?table(['Digitization','Reported','Entered','Entered %'],
      [['SNID Sept-26 comparison report',cnt(Z.digit.rec),cnt(Z.digit.ll),num(Z.digit.pct)],
       ['SNID May-26 comparison report',cnt(Z.digit.rp),cnt(Z.digit.lp),num(Z.digit.pct)]],'da-sm')
      :'<p class="da-none">The digitization register carries no UC row inside this scope, so entered-of-reported stays a dash rather than being drawn as 0%.</p>')+
    (Z.validation.length?'<div class="da-blk"><h4>Field validation of children the round reported as covered</h4>'+
      table(['Round','Children checked','Confirmed vaccinated','Found not vaccinated','Confirmed %'],
        Z.validation.map(function(x){return [H_(x.cp),cnt(x.n),cnt(x.vy),cnt(x.vn),num(x.pct)];}),'da-sm')+
      '<div class="da-note">A validation row confirms or refutes the round it audits; it does not restate that round\'s own self-reported coverage.</div></div>':''));
}
function daSecEpi(F){
  var E=F.epi;
  if(E.missing)return sect(4,'Routine EPI','the monthly register carries no row for this scope','');
  var s=E.scope;
  function line(lab,note,a){
    return [lab+(note?' <small>'+H_(note)+'</small>':''),cnt(a&&a.n),cnt(a&&a.s),
      num(a&&a.p_opv0),num(a&&a.p_p3),num(a&&a.p_mr1),num(a&&a.p_mr2),num(a&&a.p_fi),
      num(a&&a.d13,2),num(a&&a.dmr,2)];
  }
  var H=['Window / comparator','Newborns','Infants','OPV-0','Penta-3','MR-1','MR-2','Fully immunized','P1→P3 dropout','MR1→MR2 dropout'];
  var rows=[
    line(H_(F.meta.name),E.months[0]+' → '+E.months[5],s.h6),
    line('the same six months a year earlier',E.monthsPrev[0]+' → '+E.monthsPrev[5],s.h5),
    line('year to date '+String(E.ytdMonths)+' months','',s.ytd),
    line('year to date a year earlier, '+String(E.ytdPrevMonths)+' months','',s.ytd25)
  ];
  if(E.div6)rows.push(line((F.meta.dvs||[]).map(divNice).join(' / ')+' division','same six months',E.div6));
  rows.push(line('Khyber Pakhtunkhwa','same six months',E.kp6));
  var D=F.drop||{};
  var dH=['Dropout register, '+H_((D.meta||{}).per||'')].concat((D.measures||[]).map(function(x){return H_(x[1]);}));
  var dRows=(D.rows||[]).map(function(r){
    return [H_(r.ed)].concat(r.vals.map(function(v){return v==null?'<span class="da-dim">–</span>':(v+'%');}));});
  dRows.push(['<b>Khyber Pakhtunkhwa</b>'].concat((D.provVals||[]).map(function(v){return v==null?'–':(v+'%');})));
  return sect(4,'Routine EPI',
    'EPI-MIS monthly register, complete through '+H_(E.lastFull)+' · doses summed, coverage recomputed on the summed targets',
    table(H,rows,'da-sm')+
    '<div class="da-note">Two windows, deliberately different: campaign quality above is six <i>rounds</i> ('+
      (F.campaign.rounds.filter(function(r){return !r.empty;}).slice(-1)[0]||{}).label+' through '+
      (F.campaign.rounds.filter(function(r){return !r.empty;})[0]||{}).label+
      '), routine EPI here is six <i>months</i> plus year to date. They are not the same span and no figure on this page mixes them.</div>'+
    (!D.missing&&dRows.length>1?'<div class="da-blk"><h4>Official dropout register, as filed</h4>'+table(dH,dRows,'da-sm')+
      '<div class="da-note">'+(D.isSingle?'The district row is reproduced exactly as the portal filed it; negatives and values above 100 stay, because they mark a target-versus-dose mismatch in the source.':'Percentage-only register: one row per district in scope, never summed. The province row is the portal\'s own KP figure.')+'</div></div>':''));
}
function daSecSurv(F){
  var S=F.surv,W=S.weekly;
  if(!W||!W.keys)return sect(5,'Surveillance','no weekly log row for this scope','');
  var many=W.rows.length>1;
  var H=['Weekly indicator'].concat(W.rows.map(function(r){return H_(r.name);}))
    .concat(many?['Unweighted mean']:[]).concat(['Khyber Pakhtunkhwa']);
  var rows=W.keys.map(function(k,j){
    var a=[H_(W.labels[j])].concat(W.rows.map(function(r){return num(r.v[j],2);}));
    if(many)a.push(num(W.mean[j],2));
    a.push(num(W.kp[j],2));return a;});
  var A=S.afp||{},AY=A.years||[];
  var aH=['Year','AFP cases','Adequate stools','Notified &lt;7 d','Investigated &lt;48 h','Zero-dose cases','Zero-dose %','Province cases','Province stool %'];
  var aRows=AY.map(function(y){
    return [H_(y.y),cnt(y.n),num(y.adP,2),num(y.n7P,2),num(y.i48P,2),cnt(y.zd),num(y.zdP,2),cnt(y.kpN),num(y.kpAdP,2)];});
  var ES=S.es||{},HI=S.wpvHist||{},W1=S.wpv||{};
  return sect(5,'Surveillance',
    'weekly log as of '+dmy(W.asof)+' · AFP master entered to '+dmy(A.asof)+', onset through '+dmy(A.onset),
    (many?'':'<div class="da-kpis"><div><b>'+N_(W.better)+' of '+N_(W.keys.length)+'</b><span>weekly indicators above the provincial figure</span></div>'+
      '<div><b>'+num(A.years.length?X_(AY[AY.length-1].ad,AY[AY.length-1].n):null)+'</b><span>stool adequacy in '+H_(String(AY.length?AY[AY.length-1].y:''))+'</span></div>'+
      '<div><b>'+cnt(W1.n)+'</b><span>confirmed polio cases in this scope, '+N_(W1.kpN)+' province-wide</span></div></div>')+
    table(H,rows,'da-sm')+
    (many?'<div class="da-note">This scope spans '+N_(W.rows.length)+' districts. The weekly log publishes percentages with no numerator or denominator, so the mean column is an unweighted mean of the district rows shown — it is not a rate. Only the province column is the portal\'s own figure.</div>':
      '<div class="da-note">Every cell is the district\'s own row from the weekly log; the province column is unchanged.</div>')+
    '<div class="da-two">'+
      '<div class="da-blk"><h4>AFP master database, '+H_(F.meta.name)+'</h4>'+table(aH,aRows,'da-sm')+'</div>'+
      '<div class="da-blk"><h4>Environmental sewage</h4>'+
        table(['Year','Samples tested','Polio positive','Positive %','Province samples','Province positive %'],
          (ES.years||[]).map(function(e){return [H_(e.y),cnt(e.sites),cnt(e.pos),num(e.posPct),cnt(e.kpSites),num(e.kpPosPct)];}),'da-sm')+
        (HI.yrs?'<p class="da-rl">Historic verified WPV in this scope: '+N_(HI.n)+' case'+(HI.n===1?'':'s')+(HI.withCases.length?' ('+H_(HI.withCases.join(', '))+')':'')+
          ' against '+N_(HI.kpN)+' province-wide since '+H_(HI.yrs[0])+'. Register read '+dmy(HI.asof)+'.</p>':'')+
        (W1.kpN?'<p class="da-rl">Current register: '+N_(W1.n)+' case'+(W1.n===1?'':'s')+' in scope of '+N_(W1.kpN)+' province-wide'+
          (W1.wpv1?', '+N_(W1.wpv1)+' WPV1':'')+(W1.zd?', '+N_(W1.zd)+' in a zero-dose child':'')+'.</p>':'')+
      '</div>'+
    '</div>');
}
function daSecTrig(F){
  var T=F.trig;
  if(T.missing)return '';
  var H=['Trigger','Rule','Open','Answered','Raised','Closed','Province raised'];
  var rows=T.t.map(function(x){
    return ['<b>'+H_(x.l)+'</b> <small class="da-src">'+H_(x.camp)+'</small>',H_(x.rule),
      cnt(x.scope[0]),cnt(x.scope[1]),cnt(x.scope[2]),cnt(x.scope[3]),x.tot?cnt(x.tot[2]):'<span class="da-dim">–</span>'];});
  var live=T.t.filter(function(x){return x.any;});
  return sect(6,'Control-room triggers',
    'snapshot '+dmy(T.asof)+', day '+N_(T.day)+', '+N_(T.uc)+' UC rows read · '+H_(String(T.scopeNote||'').slice(0,130)),
    table(H,rows,'da-sm')+
    (live.length?'<div class="da-blk"><h4>Where they sit</h4><ul class="da-ul">'+live.map(function(x){
      return '<li><b>'+H_(x.l)+'</b> — '+x.per.map(function(p){return H_(DNAME(p.d))+': '+N_(p.v[0])+' open, '+N_(p.v[1])+' answered';}).join('; ')+'</li>';}).join('')+'</ul></div>':
      '<p class="da-ok">No trigger of any type is open inside this scope on this snapshot.</p>'));
}
function daSecWatch(F){
  var W=F.watch;
  if(W.missing)return '';
  var H=['District','Watch score','Province rank','On the watch list','UCs ranked','Weakest council'];
  var rows=W.rows.map(function(r){
    return ['<b>'+H_(DNAME(r.d))+'</b>',(r.ds==null?'<span class="da-dim">–</span>':r.ds.toFixed(1)),
      N_(r.rk)+' / '+N_(W.n),r.w?'<span class="da-tag bad">yes</span>':'<span class="da-tag ok">no</span>',
      cnt(r.nw),r.top&&r.top.u?H_(r.top.u):'<span class="da-dim">–</span>'];});
  return sect(7,'Polio risk watch list',
    'four evidence domains, ranked across all '+N_(W.n)+' districts, reference date '+dmy(W.ref),
    table(H,rows,'da-sm'));
}
function daSecGaps(F){
  return sect(8,'Shortfalls and caveats register',
    'what the figures above do not prove, generated from the sources this page actually read',
    '<ol class="da-gaps">'+F.gaps.map(function(x){return '<li>'+H_(x)+'</li>';}).join('')+'</ol>');
}
function daSheet(F){
  return daHead(F)+daSecCampaign(F)+daSecRisk(F)+daSecZero(F)+daSecEpi(F)+daSecSurv(F)+daSecTrig(F)+daSecWatch(F)+daSecGaps(F)+
    '<div class="da-foot">Detailed analysis · '+H_(F.meta.name)+' · regenerated from the live dashboard at snapshot '+H_(F.meta.stamp)+
    '. The finest grain shown is the union council, an administrative unit; no child, household or monitor identifier appears in this page.</div>';
}
function daRender(){
  var box=el_('daSheet');if(!box)return;
  var st=el_('daStatus');if(st)st.textContent='building…';
  try{
    var F=daFacts();WIN._daLast=F;
    box.innerHTML=daSheet(F);
    var n=F.campaign.rounds.filter(function(r){return !r.empty;}).length;
    if(st)st.textContent=N_(F.meta.nd)+' district'+(F.meta.nd===1?'':'s')+' · '+n+' round'+(n===1?'':'s');
  }catch(e){
    console.error(e);
    box.innerHTML='<p class="da-bad">Detailed analysis could not be built: '+H_(e&&e.message)+'</p>';
    if(st)st.textContent='failed';
  }
}

/* ================= workbook ================= */
function daSheets(F){
  var rd=function(k,v){return [k,v==null?'':v];};
  var S=[];
  S.push({sheet:'Read me',H:['Field','Value'],rows:[
    rd('Scope',F.meta.name),rd('Roll-up level',F.meta.level),rd('Districts',F.meta.nd),
    rd('Union councils',F.meta.ucs),rd('Divisions',(F.meta.dvs||[]).map(divNice).join(' / ')),
    rd('Dashboard snapshot',F.meta.stamp),
    rd('Campaign source vintage',F.meta.vintages.campaign),
    rd('Advance-report vintage',F.meta.vintages.advance),
    rd('MPQA vintage',F.meta.vintages.mpqa),
    rd('HRA vintage',F.meta.vintages.hra+' (previous round '+F.meta.vintages.hraPrev+')'),
    rd('Weekly surveillance vintage',F.meta.vintages.surv),
    rd('AFP master vintage',F.meta.vintages.afp),
    rd('Trigger snapshot',F.meta.vintages.trig),
    rd('EPI-MIS complete through',F.meta.vintages.epi),
    rd('Dropout register vintage',F.meta.vintages.drop),
    rd('Roll-up rule','Count-based measures are summed across districts and the percentage recomputed from the sums. Percentage-only registers are listed one row per district with the province row; a mean of those rows is printed only when labelled as an unweighted mean.'),
    rd('Privacy','No child, household or monitor identifier is included.')]
  });
  S.push({sheet:'Campaign rounds',H:['Round','Districts','Score','Class','Readiness %','ICM recall %','Finger-marked %','LQAS lots passed %','Admin coverage %','Still missed %','Still refusing %','ZD covered %','ZD recorded','LQAS lots','LQAS passed','LQAS missed or not visited','LQAS total','Admin target','Admin vaccinated','Admin still missed','MPQA planned','MPQA scored','MPQA pass','MPQA needs improvement','MPQA serious'],
    rows:F.campaign.rounds.filter(function(r){return !r.empty;}).map(function(r){
      return [r.label,r.nd,r.sc,r.cls,r.readiness,r.icm,r.fm,r.lqas,r.admin,r.stillMissed,r.stillRef,r.zdCov,r.zdRec,
        r.lq.n,r.lq.P,(r.lq.dn==null&&r.lq.tm==null)?null:((r.lq.dn||0)+(r.lq.tm||0)),r.lq.tt,
        r.adm.tg,r.adm.vc,r.adm.st,
        r.mpqa?r.mpqa.planned:null,r.mpqa?r.mpqa.scored:null,r.mpqa?r.mpqa.pass:null,
        r.mpqa?r.mpqa.needs:null,r.mpqa?r.mpqa.serious:null];})});
  S.push({sheet:'Round flags',H:['Round','District','Flag','Severity'],
    rows:F.campaign.rounds.filter(function(r){return !r.empty;}).reduce(function(a,r){
      (r.flags||[]).forEach(function(f){a.push([r.label,DNAME(f.d),f.txt,f.sev]);});return a;},[])});
  S.push({sheet:'District per round',H:['Round','District','Division','Score','Class','Readiness %','ICM recall %','Finger-marked %','LQAS lots passed %','Admin coverage %','Still missed %','ZD recorded','ZD covered %','Flags'],
    rows:F.campaign.rounds.filter(function(r){return !r.empty;}).reduce(function(a,r){
      r.rows.forEach(function(x){a.push([r.label,DNAME(x.d),x.dv,x.sc,x.cls,x.rd,x.rec,x.fmp,x.lqp,x.vp,x.stp,x.zr,x.zc,x.nf]);});return a;},[])});
  S.push({sheet:'Zero dose',H:['Round','Districts','Recorded','Covered','Covered %','Uncovered','UC rows with a figure','Reading grain','Source file','Source date'],
    rows:F.zero.rounds.filter(function(r){return !r.missing;}).map(function(r){
      return [r.label,r.nd,r.rec,r.cov,r.pct,(r.rec!=null&&r.cov!=null)?r.rec-r.cov:null,r.nz||r.nd,r.grain,
        r.file?r.file.name:(r.ndzd?'control-room day-'+r.ndzd.day+' read':''),
        r.file?r.file.date:(r.ndzd?r.ndzd.asof:'')];})});
  S.push({sheet:'Validation',H:['Round','Children checked','Confirmed vaccinated','Found not vaccinated','Confirmed %'],
    rows:(F.zero.validation||[]).map(function(x){return [x.cp,x.n,x.vy,x.vn,x.pct];})});
  S.push({sheet:'Risk channels',H:['District','Division','Tier','Channels firing','Channels with no data','HRA marks %','Coverage %','Still missed %','Left not reached %','ZD covered %','ZD gap','OPV-3 %','Readiness %','MPQA outstanding','MPQA serious','District category','Bordering UCs','Reasons'],
    rows:F.risk.rows.map(function(o){
      return [DNAME(o.d),o.dv,o.tier,o.n,o.nd,o.hp,o.vp,o.stp,o.lop,o.zpc,o.zgap,o.ep,o.rdn,
        o.owe,o.ser,o.catLab,o.cb,o.wd.join(' | ')];})});
  if(!F.hra.missing){
    S.push({sheet:'HRA councils',H:['District','Union council','UC code','Achieved','Possible','Marks %','Band','Band previous round','Movement','Indicators at zero','Not scored'],
      rows:F.hra.rows.map(function(c){
        var pm=null;F.hra.mayRows.forEach(function(m){if(m.code===c.code)pm=m;});
        return [DNAME(c.d),c.name,c.code,c.ach,c.pos,c.pct,c.bandLab,pm?pm.bandLab:'',
          pm?(c.pct-pm.pct):null,c.failing.length,c.notScored];})});
    S.push({sheet:'HRA indicator tally',H:['Group','Indicator','Scope councils failing','Scope share %','Province failing','Province share %','Ratio to province'],
      rows:F.hra.tally.map(function(x){return [x.group,x.name,x.n,x.pct,x.provN,x.provPct,x.ratio];})});
    S.push({sheet:'HRA band movement',H:['Union council','District','Marks previous','Marks now','Band previous','Band now'],
      rows:F.hra.migrations.map(function(m){return [m.name,DNAME(m.d),m.from,m.to,m.fromBand,m.toBand];})});
  }
  if(!F.epi.missing){
    var Ew=[];
    function ew(l,m,a){if(a)Ew.push([l,m,a.n,a.s,a.p_opv0,a.p_opv3,a.p_p3,a.p_mr1,a.p_mr2,a.p_fi,a.d13,a.dmr]);}
    ew(F.meta.name,F.epi.months.join(' '),F.epi.scope.h6);
    ew(F.meta.name+' same months last year',F.epi.monthsPrev.join(' '),F.epi.scope.h5);
    ew(F.meta.name+' year to date',F.epi.ytdMonths+' months',F.epi.scope.ytd);
    ew(F.meta.name+' year to date last year',F.epi.ytdPrevMonths+' months',F.epi.scope.ytd25);
    ew((F.meta.dvs||[]).map(divNice).join(' / ')+' division',F.epi.months.join(' '),F.epi.div6);
    ew('Khyber Pakhtunkhwa',F.epi.months.join(' '),F.epi.kp6);
    S.push({sheet:'EPI windows',H:['Window','Months','Newborns target','Infants target','OPV-0 %','OPV-3 %','Penta-3 %','MR-1 %','MR-2 %','Fully immunized %','P1-P3 dropout','MR1-MR2 dropout'],rows:Ew});
    S.push({sheet:'EPI antigens',H:['Window'].concat(F.epi.ag.map(function(a){return a.l+' %';}))
        .concat(F.epi.ag.map(function(a){return a.l+' doses';})),
      rows:[['Six months '+F.epi.months[0]+'–'+F.epi.months[5]].concat(F.epi.ag.map(function(a){return F.epi.scope.h6?F.epi.scope.h6['p_'+a.k]:null;}))
        .concat(F.epi.ag.map(function(a){return F.epi.scope.h6?F.epi.scope.h6[a.k]:null;}))]
        .concat([['Province same months'].concat(F.epi.ag.map(function(a){return F.epi.kp6?F.epi.kp6['p_'+a.k]:null;}))
        .concat(F.epi.ag.map(function(a){return F.epi.kp6?F.epi.kp6[a.k]:null;}))])});
    S.push({sheet:'EPI monthly',H:['Month','Newborns','Infants','OPV-0 %','Penta-1','Penta-3 %','MR-1 %','MR-2 %','Fully immunized %','P1-P3 dropout','MR1-MR2 dropout'],
      rows:(F.epi.monthly||[]).map(function(x){var a=x.a||{};
        return [x.mo,a.n,a.s,a.p_opv0,a.p1,a.p_p3,a.p_mr1,a.p_mr2,a.p_fi,a.d13,a.dmr];})});
  }
  if(!F.drop.missing){
    var dRows=(F.drop.rows||[]).map(function(r){
      return [r.ed].concat(r.vals).concat(r.split);});
    if(dRows.length>1)dRows.push(['Unweighted mean of '+dRows.length+' district rows']
      .concat(F.drop.mean).concat(F.drop.mean.map(function(v){return v==null?'':Number(v).toFixed(1);})));
    dRows.push(['Khyber Pakhtunkhwa'].concat(F.drop.provVals).concat(
      F.drop.measures.map(function(x){var t=F.drop.province[x[0]];return t?t.join(' / '):'';})));
    S.push({sheet:'Dropout register',H:['District'].concat(F.drop.measures.map(function(x){return x[1]+' (total)';}))
        .concat(F.drop.measures.map(function(x){return x[1]+' (split as filed)';})),rows:dRows});
  }
  if(F.surv.weekly)
    S.push({sheet:'Weekly surveillance',H:['Indicator'].concat(F.surv.weekly.rows.map(function(r){return DNAME(r.d);}))
        .concat(F.surv.weekly.rows.length>1?['Unweighted mean of district rows']:[]).concat(['Khyber Pakhtunkhwa']),
      rows:F.surv.weekly.keys.map(function(k,j){
        var a=[F.surv.weekly.labels[j]].concat(F.surv.weekly.rows.map(function(r){return r.v[j];}));
        if(F.surv.weekly.rows.length>1)a.push(F.surv.weekly.mean[j]);
        a.push(F.surv.weekly.kp[j]);return a;})});
  if(F.surv.afp)
    S.push({sheet:'AFP master',H:['Year','Cases','Adequate stools','Notified under 7 days','Investigated under 48 h','Zero-dose cases','Stool adequacy %','Notified %','Investigated %','Zero-dose %','Province cases','Province stool %'],
      rows:(F.surv.afp.years||[]).map(function(y){
        return [y.y,y.n,y.ad,y.n7,y.i48,y.zd,y.adP,y.n7P,y.i48P,y.zdP,y.kpN,y.kpAdP];})});
  if(F.surv.es)
    S.push({sheet:'Environmental',H:['Year','Scope samples','Scope positives','Scope positive %','Province samples','Province positives','Province positive %'],
      rows:(F.surv.es.years||[]).map(function(e){return [e.y,e.sites,e.pos,e.posPct,e.kpSites,e.kpPos,e.kpPosPct];})});
  if(F.surv.wpvHist)
    S.push({sheet:'WPV history',H:['Year','Cases in scope','Province cases'],
      rows:F.surv.wpvHist.yrs.map(function(y,i){return [y,F.surv.wpvHist.scope[i],F.surv.wpvHist.kp[i]];})});
  if(!F.trig.missing)
    S.push({sheet:'Triggers',H:['Trigger','Campaign','Rule','Scope open','Scope answered','Scope raised','Scope closed','Province raised'],
      rows:F.trig.t.map(function(x){return [x.l,x.camp,x.rule,x.scope[0],x.scope[1],x.scope[2],x.scope[3],x.tot?x.tot[2]:null];})});
  if(!F.watch.missing)
    S.push({sheet:'Watch list',H:['District','Watch score','Province rank','On the watch list','UCs ranked','Weakest council'],
      rows:F.watch.rows.map(function(r){return [DNAME(r.d),r.ds,r.rk,r.w?'yes':'no',r.nw,r.top?r.top.u:''];})});
  S.push({sheet:'Gaps and caveats',H:['#','Note'],rows:F.gaps.map(function(x,i){return [i+1,x];})});
  return S.map(function(s){
    return {sheet:s.sheet,H:s.H.map(function(h){return String(h==null?'':h);}),
      rows:(s.rows||[]).map(function(r){return r.map(function(c){return c==null?'':c;});})};
  });
}

/* ================= deck ================= */
var DC={bg:'0A1620',panel:'101F2B',card:'16293A',line:'27465A',ink:'E8EEF2',mut:'9FB3BF',dim:'6F8795',
        pri:'2FB6A8',sec:'E8A33D',red:'D9604F',grn:'5FC08A'};
var DFF='Segoe UI';
function daDeck(pptx,F){
  var p=new pptx();
  p.defineLayout({name:'DA',width:13.333,height:7.5});p.layout='DA';
  p.author='EOC-KP';p.company='EPI Khyber Pakhtunkhwa';p.title=F.meta.name+' — detailed analysis';
  var M=0.62,CW=13.333-2*M,page=0;
  function card(s,x,y,w,h){s.addShape(p.ShapeType.roundRect,{x:x,y:y,w:w,h:h,rectRadius:0.04,fill:{color:DC.card},line:{color:DC.line,width:0.75}});}
  function base(kick,t,sub){
    var s=p.addSlide();s.background={color:DC.bg};page++;
    s.addText(String(kick).toUpperCase(),{x:M,y:0.40,w:CW,h:0.24,fontSize:8,bold:true,color:DC.pri,charSpacing:1.3,fontFace:DFF});
    s.addText(t,{x:M,y:0.66,w:CW,h:0.58,fontSize:24,bold:true,color:DC.ink,fontFace:DFF,valign:'top',fit:'shrink'});
    var y=1.26;if(sub){s.addText(sub,{x:M,y:1.22,w:CW,h:0.34,fontSize:9.6,color:DC.mut,fontFace:DFF,fit:'shrink'});y=1.60;}
    s.addShape(p.ShapeType.line,{x:M,y:y,w:CW,h:0,line:{color:DC.line,width:1}});
    s.addShape(p.ShapeType.line,{x:M,y:7.00,w:CW,h:0,line:{color:DC.line,width:0.75}});
    s.addText(F.meta.name+' · '+F.meta.level+' roll-up · snapshot '+F.meta.stamp,{x:M,y:7.08,w:10.6,h:0.24,fontSize:7.2,color:DC.dim,fontFace:DFF});
    s.addText('page '+page,{x:12.0,y:7.08,w:0.72,h:0.24,fontSize:7.2,color:DC.dim,fontFace:DFF,align:'right'});
    return s;
  }
  function kpi(s,x,y,w,h,val,lab,col){
    card(s,x,y,w,h);
    s.addText(String(val),{x:x+0.18,y:y+0.10,w:w-0.36,h:h*0.46,fontSize:20,bold:true,color:col||DC.pri,fontFace:DFF,valign:'top',fit:'shrink'});
    s.addText(lab,{x:x+0.18,y:y+h*0.52,w:w-0.36,h:h*0.44,fontSize:8,color:DC.mut,fontFace:DFF,valign:'top',fit:'shrink'});
  }
  function tbl(s,x,y,w,colW,head,body,fs){
    var hdr=head.map(function(t){return {text:String(t),options:{bold:true,color:DC.pri,fill:{color:DC.panel},fontSize:fs||8.4}};});
    var rows=[hdr].concat(body.map(function(r){
      return r.map(function(c){return {text:(c==null||c==='–')?'–':String(c),options:{color:DC.ink,fontSize:fs||8.4}};});}));
    s.addTable(rows,{x:x,y:y,w:w,colW:colW,fontFace:DFF,border:{type:'solid',color:DC.line,pt:0.5},
      valign:'middle',margin:0.05,rowH:0.26});
  }
  function P2(v){return (v==null||isNaN(v))?'–':Number(v).toFixed(1)+'%';}
  var okR=F.campaign.rounds.filter(function(r){return !r.empty;});
  var chrono=okR.slice().sort(function(a,b){return cmOrder(a.label,b.label);});
  var last=okR[0];

  /* 1 cover */
  var s=p.addSlide();s.background={color:DC.bg};page++;
  s.addShape(p.ShapeType.rect,{x:0,y:0,w:0.10,h:7.5,fill:{color:DC.pri},line:{width:0}});
  s.addText('EPI KHYBER PAKHTUNKHWA  ·  EOC-KP  ·  DETAILED ANALYSIS',{x:M,y:0.70,w:CW,h:0.26,fontSize:8.5,bold:true,color:DC.pri,charSpacing:1.4,fontFace:DFF});
  s.addText(F.meta.name,{x:M,y:1.06,w:11.4,h:1.04,fontSize:36,bold:true,color:DC.ink,fontFace:DFF,valign:'top',fit:'shrink'});
  s.addText('Performance, risk and campaign-quality gaps across '+F.meta.nd+' district'+(F.meta.nd===1?'':'s')+
    ' for the last '+okR.length+' campaigns ('+chrono.map(function(r){return r.label;}).join(', ')+'), read beside '+
    F.epi.months[0]+'–'+F.epi.months[5]+' routine EPI and the current surveillance registers.',
    {x:M,y:2.16,w:11.0,h:0.90,fontSize:11.4,color:DC.mut,fontFace:DFF,lineSpacingMultiple:1.3});
  var zr=F.zero.rounds.filter(function(r){return !r.missing;});
  kpi(s,M,3.30,2.74,1.06,last?Number(last.sc).toFixed(1)+'%':'–','composite score, '+last.label,
    CLS[last.cls][0]==='Good'?DC.grn:(CLS[last.cls][0]==='Average'?DC.sec:DC.red));
  kpi(s,M+2.92,3.30,2.74,1.06,last&&last.lqas!=null?P2(last.lqas):'–','LQAS lots passed in that round',DC.red);
  kpi(s,M+5.84,3.30,2.74,1.06,F.risk.one?F.risk.one.tier:F.risk.worst,'six-channel risk tier',DC.sec);
  kpi(s,M+8.76,3.30,2.76,1.06,N_(F.zero.total.rec),'zero-dose children recorded across the rounds');
  s.addText('Aggregates only · '+(F.meta.dvs||[]).map(divNice).join(' / ')+' · dashboard snapshot '+F.meta.stamp,
    {x:M,y:6.28,w:CW,h:0.28,fontSize:9,color:DC.dim,fontFace:DFF});

  /* 2 campaign performance */
  s=base('section 1','Campaign performance, '+okR.length+' rounds',
    'counts pooled across the districts in scope; every percentage recomputed from the pooled counts');
  tbl(s,M,1.84,12.09,[2.10,0.86,1.24,1.06,1.10,1.22,1.20,1.16,1.15,1.00],
    ['Round','Score','Class','Readiness','ICM recall','LQAS passed','Admin coverage','Still missed','ZD covered','Districts'],
    okR.map(function(r){return [r.label,P2(r.sc),CLS[r.cls][0],P2(r.readiness),P2(r.icm),P2(r.lqas),
      P2(r.admin),(r.stillMissed==null?'–':Number(r.stillMissed).toFixed(2)+'%'),P2(r.zdCov),String(r.nd)];}),9);
  var fl=[];okR.forEach(function(r){(r.flags||[]).forEach(function(f){fl.push([r.label,F.meta.nd>1?DNAME(f.d):'',f.txt]);});});
  s.addText('Where the sources disagree',{x:M,y:4.20,w:CW,h:0.26,fontSize:11.5,bold:true,color:DC.ink,fontFace:DFF});
  s.addText(fl.length?fl.slice(0,8).map(function(f){return '· '+f[0]+(f[1]?' — '+f[1]:'')+': '+f[2];}).join('\n')
      :'· No source disagreement was raised in any of these rounds for this scope.',
    {x:M,y:4.50,w:CW,h:2.10,fontSize:9.6,color:fl.length?DC.sec:DC.grn,fontFace:DFF,lineSpacingMultiple:1.24,valign:'top',fit:'shrink'});

  /* 3 risk */
  s=base('section 2','Risk analysis',
    'six independent channels read beside each other, never averaged into one score · monitoring channel against '+F.risk.monitor_campaign);
  var one=F.risk.one;
  F.risk.channels.forEach(function(c,i){
    var x=M+(i%3)*4.06,y=1.84+Math.floor(i/3)*1.10;
    card(s,x,y,3.88,0.96);
    var fire=one?one.ch[c[0]]:F.risk.pooled.ch[c[0]];
    var lab=one?(fire===1?'FIRING':'clear'):(fire==null?'no data':String(fire)+' of '+F.risk.rows.length+' districts');
    s.addText(c[1],{x:x+0.16,y:y+0.10,w:3.56,h:0.26,fontSize:9.4,bold:true,color:DC.pri,fontFace:DFF,fit:'shrink'});
    s.addText(lab,{x:x+0.16,y:y+0.38,w:3.56,h:0.48,fontSize:15,bold:true,
      color:(fire===1||(typeof fire==='number'&&fire>0))?DC.red:DC.grn,fontFace:DFF,fit:'shrink'});
  });
  s.addText('Tier '+(one?one.tier:F.risk.worst)+' on level, '+(F.hra.delta!=null?(F.hra.delta<0?'moving the wrong way on trend':'moving the right way on trend'):'no prior round to compare')+' — read the two together',
    {x:M,y:4.20,w:CW,h:0.30,fontSize:12.6,bold:true,color:DC.ink,fontFace:DFF,fit:'shrink'});
  var why=(one&&one.wd.length)?one.wd:F.risk.rows.reduce(function(a,o){return a.concat((o.wd||[]).map(function(w){return DNAME(o.d)+': '+w;}));},[]);
  s.addText(why.length?why.map(function(w){return '· '+w;}).join('\n')
      :'· No channel fired. On all six registers this scope sits inside the routine-oversight band, which is a statement about level, not trend.',
    {x:M,y:4.56,w:CW,h:1.14,fontSize:9.2,color:DC.mut,fontFace:DFF,lineSpacingMultiple:1.2,valign:'top',fit:'shrink'});
  var th=F.hra.tally.filter(function(x){return x.n>0;}).slice(0,6);
  if(th.length)tbl(s,M,5.80,12.09,[5.10,1.30,1.55,1.60,2.54],
    ['HRA indicator failing in scope councils','Councils','Scope share','Province share','Against province'],
    th.map(function(x){return [x.name,x.n,P2(x.pct),P2(x.provPct),x.ratio?x.ratio.toFixed(1)+'×':'–'];}),8.4);

  /* 4 zero dose */
  s=base('section 3','Zero dose across the same rounds','advance reports as of '+dmy(F.zero.asof)+'; recorded and covered summed per round');
  tbl(s,M,1.84,12.09,[2.30,1.40,1.40,1.40,1.50,4.09],
    ['Round','Recorded','Covered','Covered %','Uncovered','Reading grain'],
    okR.map(function(r){
      var z=zr.filter(function(x){return x.label===r.label;})[0]||{};
      return [r.label,N_(z.rec),N_(z.cov),z.pct==null?'–':P2(z.pct),
        (z.rec!=null&&z.cov!=null)?N_(z.rec-z.cov):'–',String(z.grain||'').slice(0,64)];}),9);
  s.addText('The rounds total — '+N_(F.zero.total.rec)+' recorded, '+N_(F.zero.total.cov)+' covered, '+P2(F.zero.total.pct)+
    ' — counts a child once per round, so it is a rounds total, not a count of unique children. The widest single round left '+
    N_(F.zero.total.worstUncovered)+' recorded zero-dose children uncovered.',
    {x:M,y:4.14,w:CW,h:0.82,fontSize:10.4,color:DC.sec,fontFace:DFF,lineSpacingMultiple:1.24,valign:'top',fit:'shrink'});
  if(F.zero.validation.length)tbl(s,M,5.10,12.09,[2.50,1.80,2.20,2.10,1.50,1.99],
    ['Validation round','Children checked','Confirmed vaccinated','Found not vaccinated','Confirmed %','Reading'],
    F.zero.validation.slice(0,4).map(function(v){return [v.cp,N_(v.n),N_(v.vy),N_(v.vn),P2(v.pct),'field check of the round it audits'];}),8.6);

  /* 5 EPI */
  s=base('section 4','Routine EPI, '+F.epi.months[0]+' – '+F.epi.months[5],
    'EPI-MIS complete through '+F.epi.lastFull+' · doses summed, coverage recomputed on the summed targets');
  var A6=F.epi.scope.h6,A5=F.epi.scope.h5;
  [['OPV-0','opv0'],['Penta-3','p3'],['MR-1','mr1'],['MR-2','mr2'],['Fully immunized','fi']].forEach(function(a,i){
    var x=M+i*2.46,v=A6?A6['p_'+a[1]]:null,pv=A5?A5['p_'+a[1]]:null;
    card(s,x,1.84,2.32,1.12);
    s.addText(a[0],{x:x+0.14,y:1.92,w:2.04,h:0.24,fontSize:8.8,color:DC.mut,fontFace:DFF});
    s.addText(P2(v),{x:x+0.14,y:2.18,w:2.04,h:0.42,fontSize:19,bold:true,
      color:(v!=null&&pv!=null&&v<pv)?DC.red:DC.pri,fontFace:DFF,fit:'shrink'});
    s.addText('same months last year '+(pv==null?'–':P2(pv)),{x:x+0.14,y:2.62,w:2.04,h:0.30,fontSize:8,color:DC.dim,fontFace:DFF,fit:'shrink'});
  });
  tbl(s,M,3.20,12.09,[3.10,1.44,1.44,1.44,1.60,1.56,1.51],
    ['Comparator','OPV-0','Penta-3','MR-2','Fully imp.','P1→P3 dropout','MR1→MR2 dropout'],
    [[F.meta.name,P2(A6&&A6.p_opv0),P2(A6&&A6.p_p3),P2(A6&&A6.p_mr2),P2(A6&&A6.p_fi),P2(A6&&A6.d13),P2(A6&&A6.dmr)],
     [(F.meta.dvs||[]).map(divNice).join(' / ')+' division',P2(F.epi.div6&&F.epi.div6.p_opv0),P2(F.epi.div6&&F.epi.div6.p_p3),P2(F.epi.div6&&F.epi.div6.p_mr2),P2(F.epi.div6&&F.epi.div6.p_fi),P2(F.epi.div6&&F.epi.div6.d13),P2(F.epi.div6&&F.epi.div6.dmr)],
     ['Khyber Pakhtunkhwa',P2(F.epi.kp6&&F.epi.kp6.p_opv0),P2(F.epi.kp6&&F.epi.kp6.p_p3),P2(F.epi.kp6&&F.epi.kp6.p_mr2),P2(F.epi.kp6&&F.epi.kp6.p_fi),P2(F.epi.kp6&&F.epi.kp6.d13),P2(F.epi.kp6&&F.epi.kp6.dmr)]],9);
  if(!F.drop.missing)
    tbl(s,M,4.36,12.09,[3.29].concat(F.drop.measures.map(function(){return 1.76;})),
      ['Official dropout register, '+((F.drop.meta||{}).per||'')].concat(F.drop.measures.map(function(x){return x[1];})),
      (F.drop.rows||[]).slice(0,4).map(function(r){return [r.ed].concat(r.vals.map(function(v){return v==null?'–':v+'%';}))})
        .concat([['Khyber Pakhtunkhwa'].concat(F.drop.provVals.map(function(v){return v==null?'–':v+'%';}))]),8.4);
  s.addText('Two windows, deliberately different: campaign quality is six rounds, routine EPI is six months plus year to date. No figure in this deck mixes them.',
    {x:M,y:6.42,w:CW,h:0.40,fontSize:9.2,color:DC.mut,fontFace:DFF,fit:'shrink'});

  /* 6 surveillance */
  s=base('section 5','Surveillance',
    'weekly log as of '+dmy(F.surv.weekly.asof)+' · AFP master entered to '+dmy((F.surv.afp||{}).asof)+', onset through '+dmy((F.surv.afp||{}).onset));
  var W=F.surv.weekly,many=W.rows.length>1;
  tbl(s,M,1.84,12.09,[4.20].concat(W.rows.slice(0,4).map(function(){return 1.44;}))
      .concat(many?[1.72]:[]).concat([many?2.60:3.00]),
    ['Weekly indicator'].concat(W.rows.slice(0,4).map(function(r){return DNAME(r.d);}))
      .concat(many?['Unweighted mean']:[]).concat(['Khyber Pakhtunkhwa']),
    W.keys.map(function(k,j){
      var a=[W.labels[j]].concat(W.rows.slice(0,4).map(function(r){return P2(r.v[j]);}));
      if(many)a.push(P2(W.mean[j]));
      a.push(P2(W.kp[j]));return a;}),8.6);
  var AY=(F.surv.afp&&F.surv.afp.years)||[];
  tbl(s,M,1.84+W.keys.length*0.30+0.46,12.09,[1.20,1.44,1.86,1.86,1.94,1.60,2.19],
    ['Year','AFP cases','Adequate stools','Notified under 7 days','Investigated under 48 h','Zero-dose cases','Zero-dose % of cases'],
    AY.map(function(y){return [y.y,N_(y.n),P2(y.adP),P2(y.n7P),P2(y.i48P),N_(y.zd),P2(y.zdP)];}),8.6);

  /* 7 triggers + caveats */
  s=base('section 6','Triggers open now, and what these figures do not prove',
    'control-room snapshot '+dmy(F.trig.asof)+', day '+F.trig.day);
  tbl(s,M,1.84,12.09,[2.70,2.30,1.30,1.44,1.30,1.30,1.75],
    ['Trigger','Rule','Open','Answered','Raised','Closed','Province raised'],
    (F.trig.t||[]).map(function(x){return [x.l,String(x.rule).slice(0,46),N_(x.scope[0]),N_(x.scope[1]),N_(x.scope[2]),N_(x.scope[3]),x.tot?N_(x.tot[2]):'–'];}),8.6);
  s.addText('Caveats carried with every figure on this page',{x:M,y:4.10,w:CW,h:0.26,fontSize:11.5,bold:true,color:DC.ink,fontFace:DFF});
  s.addText(F.gaps.slice(0,9).map(function(x){return '· '+x;}).join('\n'),
    {x:M,y:4.42,w:CW,h:2.26,fontSize:8.2,color:DC.mut,fontFace:DFF,lineSpacingMultiple:1.14,valign:'top',fit:'shrink'});
  return p;
}

/* ================= wiring ================= */
function fillDiv(){
  var s=el_('daDiv');if(!s)return;
  var R=ro();
  s.innerHTML='<option value="">All of Khyber Pakhtunkhwa ('+R.all.length+' districts)</option>'+
    R.dv.map(function(v){return '<option value="'+H_(v)+'">'+H_(divNice(v))+' division ('+R.V[v].length+')</option>';}).join('');
  s.value=DA.div||'';
}
function fillDist(){
  var s=el_('daDist');if(!s)return;
  var R=ro(),list=DA.div?(R.V[DA.div]||[]):R.all;
  if(list.indexOf(DA.dist)<0)DA.dist='';
  s.innerHTML='<option value="">'+(DA.div?'All districts in '+divNice(DA.div):'Pick a division first')+'</option>'+
    list.map(function(d){return '<option value="'+H_(d)+'">'+H_(DNAME(d))+'</option>';}).join('');
  s.value=DA.dist||'';
}
function fillSel(){
  var box=el_('daSel');if(!box)return;
  var foot=box.querySelector('.daselfoot');
  var R=ro(),list=DA.div?(R.V[DA.div]||[]):R.all,set={};
  DA.sel.forEach(function(d){set[d]=1;});
  box.innerHTML=list.map(function(d){
    return '<label class="daopt"><input type="checkbox" value="'+H_(d)+'"'+(set[d]?' checked':'')+
      '><span>'+H_(DNAME(d))+'</span></label>';}).join('');
  if(foot)box.appendChild(foot);
  var st=el_('daSelN');if(st)st.textContent=DA.sel.length?DA.sel.length+' district'+(DA.sel.length===1?'':'s')+' in the custom set':'custom set clear';
  box.querySelectorAll('input').forEach(function(i){
    i.onchange=function(){
      var v=i.value,j=DA.sel.indexOf(v);
      if(i.checked&&j<0)DA.sel.push(v);else if(!i.checked&&j>=0)DA.sel.splice(j,1);
      if(DA.sel.length)DA.dist='';
      fillSel();syncSelBtn();daRender();
    };});
}
function syncSelBtn(){
  var b=el_('daSelB');if(!b)return;
  b.setAttribute('aria-pressed',DA.sel.length?'true':'false');
  var n=b.querySelector('.dan');if(n)n.textContent=DA.sel.length?String(DA.sel.length):'';
}
function scopeSlug(F){
  return F.meta.keys.slice(0,3).map(function(d){return String(d).replace(/[^A-Za-z0-9]/g,'');}).join('_')+
    (F.meta.keys.length>3?('_plus'+(F.meta.keys.length-3)):'');
}
function stampDate(){return new Date().toISOString().slice(0,10);}

WIN.daPrint=function(){
  var st=el_('daStatus');
  document.body.classList.add('daprint');
  var done=function(){document.body.classList.remove('daprint');window.removeEventListener('afterprint',done);};
  window.addEventListener('afterprint',done);
  if(st)st.textContent='sending to print';
  setTimeout(function(){try{window.print();}catch(e){done();}},60);
};
WIN.daBook=function(){
  var st=el_('daStatus');
  try{
    var F=WIN._daLast||daFacts(),sh=daSheets(F);
    var fn='detailed_analysis_'+F.meta.level+'_'+scopeSlug(F)+'_through_'+F.epi.lastFull.replace(/\s+/g,'')+'_'+stampDate()+'.xlsx';
    if(st)st.textContent='building '+sh.length+' sheets…';
    xlWrite(fn,sh,true).then(function(){
      if(st)st.textContent='workbook downloaded';
      toast('Workbook downloaded ('+sh.length+' sheets, '+F.meta.name+')');
    }).catch(function(){
      sh.forEach(function(sp){csvRaw(sp.sheet.replace(/[^\w -]/g,'')+'.csv',sp.H,sp.rows);});
      if(st)st.textContent='sheets sent as CSV';
      toast('Excel library did not load, so each sheet went out as its own CSV');
    });
  }catch(e){console.error(e);if(st)st.textContent='workbook failed: '+e.message;}
};
WIN.daDeck=async function(){
  var b=el_('daDeckBtn'),st=el_('daStatus');
  if(b)b.disabled=true;if(st)st.textContent='building deck…';
  try{
    var F=WIN._daLast||daFacts();
    await loadPptx();
    var p=daDeck(window.PptxGenJS,F);
    var fn='detailed_analysis_'+F.meta.level+'_'+scopeSlug(F)+'_through_'+F.epi.lastFull.replace(/\s+/g,'')+'_'+stampDate()+'.pptx';
    await saveDeck(p,fn);
    if(st)st.textContent='deck downloaded';
    toast('Deck ready: '+p.slides.length+' slides for '+F.meta.name);
  }catch(e){
    console.error(e);if(st)st.textContent='deck failed: '+((e&&e.message)||e);
    if(typeof toast==='function')toast('Deck could not be built');
  }finally{if(b)b.disabled=false;}
};

WIN._daFacts=daFacts;WIN._daRender=daRender;WIN._daSheets=daSheets;WIN._daDeck=daDeck;
WIN._daScope=daScope;WIN._daState=DA;
WIN._daRoster=function(){var R=ro();return {dv:R.dv,V:R.V,all:R.all};};

function daBoot(){
  if(typeof TABS!=='undefined'&&TABS.indexOf('pdax')<0)TABS.push('pdax');
  var nav=document.querySelector('.tab[data-tab="pdax"]');if(nav)nav.onclick=function(){setTab('pdax');};
  var sD=el_('daDiv'),sS=el_('daDist');
  if(sD)sD.onchange=function(){DA.div=sD.value;DA.dist='';DA.sel=[];fillDist();fillSel();syncSelBtn();daRender();};
  if(sS)sS.onchange=function(){DA.dist=sS.value;if(DA.dist)DA.sel=[];fillSel();syncSelBtn();daRender();};
  var sb=el_('daSelB');if(sb)sb.onclick=function(){
    var box=el_('daSel');if(!box)return;
    box.classList.toggle('on');
    sb.setAttribute('aria-expanded',box.classList.contains('on')?'true':'false');
  };
  var sa=el_('daSelAll');if(sa)sa.onclick=function(){
    var R=ro();DA.sel=(DA.div?(R.V[DA.div]||[]):R.all).slice();DA.dist='';
    fillDist();fillSel();syncSelBtn();daRender();};
  var sc=el_('daSelClr');if(sc)sc.onclick=function(){DA.sel=[];fillSel();syncSelBtn();daRender();};
  var pb=el_('daPrint');if(pb)pb.onclick=WIN.daPrint;
  var xb=el_('daBook');if(xb)xb.onclick=WIN.daBook;
  var db=el_('daDeckBtn');if(db)db.onclick=WIN.daDeck;
  fillDiv();fillDist();fillSel();syncSelBtn();
}
WIN._daBoot=daBoot;
if(typeof document!=='undefined')daBoot();
})();
