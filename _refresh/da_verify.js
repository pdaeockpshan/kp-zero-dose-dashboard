/* Proves the browser facts engine reproduces _refresh/hangu_facts.json figure for figure.
   Loaded as a main-world <script> from the running page; writes results to #daVerify[data-r]. */
(function(){
function run(){
  var F=window._daFacts(['HANGU']);
  var bad=[],ok=0;
  function chk(label,got,exp,tol){
    var a=got,b=exp;
    if(typeof a==='number'&&typeof b==='number'){
      if(Math.abs(a-b)<=(tol==null?1e-9:tol)){ok++;return;}
    } else if(a===b){ok++;return;}
    else if(a==null&&b==null){ok++;return;}
    bad.push(label+' | got '+JSON.stringify(a)+' want '+JSON.stringify(b));
  }
  function g(o,p){var a=p.split('.'),v=o;for(var i=0;i<a.length;i++){if(v==null)return undefined;v=v[a[i]];}return v;}
  function num(x){return (typeof x==='number')?Math.round(x*100)/100:x;}
  fetch('/_refresh/hangu_facts.json').then(function(r){return r.json();}).then(function(J){

    /* ---- meta ---- */
    chk('meta.district_key',F.meta.keys[0],J.meta.district_key);
    chk('meta.division',String(F.meta.div||'').toUpperCase(),J.meta.division);
    chk('meta.border',F.meta.border,J.meta.afghan_bordering_councils);
    chk('meta.uc_category',(F.meta.cats||[]).map(function(c){return c.lab;}).join('/'),J.meta.uc_category);
    chk('meta.ucs',F.meta.ucs,J.risk.watch.ucs_in_district);

    /* ---- campaign rounds, matched on campaign id ---- */
    chk('rounds.count',F.campaign.rounds.length,J.campaign_quality.rounds.length);
    J.campaign_quality.rounds.forEach(function(rr){
      var f=null;F.campaign.rounds.forEach(function(x){if(x.v===rr.campaign_id)f=x;});
      if(!f){bad.push('round '+rr.campaign_id+' missing');return;}
      var P='round['+rr.campaign_id+']';
      chk(P+'.label',f.label,rr.campaign);
      chk(P+'.score',num(f.sc),rr.score,0.005);
      chk(P+'.class',f.cls,rr['class']);
      chk(P+'.indicators',num(f.ni),rr.indicators_scored,1e-9);
      var m=rr.measures,M=f.M;
      chk(P+'.rd',M.rd,m.readiness_pct,1e-9);
      chk(P+'.rec',M.rec,m.icm_recall_pct,1e-9);
      chk(P+'.fmp',M.fmp,m.finger_marked_pct,1e-9);
      chk(P+'.lqp',M.lqp,m.lqas_lots_passed_pct,1e-9);
      chk(P+'.vp',M.vp,m.admin_coverage_pct,1e-9);
      chk(P+'.stp',M.stp,m.still_missed_pct,1e-9);
      chk(P+'.srp',M.srp,m.still_refusing_pct,1e-9);
      chk(P+'.zr',f.zdRec,m.zd_recorded,1e-9);
      chk(P+'.zc',M.zc,m.zd_covered_pct,1e-9);
      var mine=(f.flags||[]).map(function(x){return x.txt+'|'+x.sev;});
      var want=(rr.flags||[]).map(function(x){return x[0]+'|'+x[1];});
      chk(P+'.flags',mine.join(' ;; '),want.join(' ;; '));
      if(rr.mpqa_uc_counts){
        chk(P+'.mpqa',[f.mpqa.planned,f.mpqa.scored,f.mpqa['pass'],f.mpqa.needs,f.mpqa.serious].join(),rr.mpqa_uc_counts.join());
      } else {
        chk(P+'.mpqa.absent',f.mpqa?JSON.stringify(f.mpqa):null,null);
      }
      var raw=rr.raw||{};
      if(raw.lqas)['n','P','I','F','dn','tm'].forEach(function(k){
        if(raw.lqas[k]!=null)chk(P+'.lqas.'+k,f.lq?f.lq[k]:null,raw.lqas[k],1e-9);});
      if(raw.adm)['tg','vc','st','sna','srf','slo'].forEach(function(k){
        if(raw.adm[k]!=null)chk(P+'.adm.'+k,f.adm?f.adm[{tg:'tg',vc:'vc',st:'st',sna:'na',srf:'rf',slo:'slo'}[k]]:null,raw.adm[k],1e-9);});
    });

    /* ---- zero dose ---- */
    chk('z.asof',F.zero.asof,J.zero_dose.adv_asof);
    var zByCi={};F.zero.rounds.forEach(function(x){zByCi[String(x.ci)]=x;});
    Object.keys(J.zero_dose.by_campaign).forEach(function(k){
      var rr=J.zero_dose.by_campaign[k],f=zByCi[String(rr.ci)];
      if(!f){bad.push('zero round missing: '+k);return;}
      chk('z.'+k+'.rec',f.rec,rr.recorded);
      chk('z.'+k+'.cov',f.cov,rr.covered);
      chk('z.'+k+'.ucs',f.nd,rr.ucs);
      chk('z.'+k+'.nz',f.nz,rr.ucs_reporting_nonzero);
    });
    var ndz=null;F.zero.rounds.forEach(function(x){if(x.ndzd)ndz=x.ndzd;});
    chk('z.ndzd.rows',ndz?ndz.ucRows:null,J.zero_dose.nid_dec26_tracker.HANGU_uc_rows);
    chk('z.ndzd.day',ndz?ndz.day:null,J.zero_dose.nid_dec26_tracker.day);
    chk('z.digit.rows',F.zero.digit.nd,0);

    /* ---- risk ---- */
    var RH=J.risk.Hangu,one=F.risk.one;
    chk('risk.tier',one.tier,RH.tier);
    chk('risk.failing',one.n,RH.channels_failing);
    chk('risk.nodata',one.nd,RH.channels_with_no_data);
    Object.keys(RH.channel_flags).forEach(function(k){chk('risk.ch.'+k,one.ch[k],RH.channel_flags[k]);});
    var I=RH.inputs;
    chk('risk.vp',one.vp,I.coverage_last_concluded_round_pct,1e-9);
    chk('risk.stp',one.stp,I.still_missed_pct,1e-9);
    chk('risk.lop',one.lop,I.leftover_pct,1e-9);
    chk('risk.zpc',one.zpc,I.zd_covered_pct,1e-9);
    chk('risk.zgap',one.zgap,I.zd_gap_children);
    chk('risk.ep',one.ep,I.epi_opv3_pct,1e-9);
    chk('risk.rdn',one.rdn,I.readiness_last_filed_pct,1e-9);
    chk('risk.mq',(one.mq||[]).join(),(I.mpqa_uc_counts||[]).join());
    chk('risk.owe',one.owe,I.mpqa_outstanding);
    chk('risk.ser',one.ser,I.mpqa_serious);
    chk('risk.hp',one.hp,I.hra_marks_achieved_pct,1e-9);
    chk('risk.cat',one.cat,I.uc_category);
    chk('risk.cb',one.cb,I.afghan_bordering_councils);
    var PT=J.risk.province_tier_distribution;
    ['A','B','C','D'].forEach(function(t){chk('risk.provTier.'+t,F.risk.provinceTier[t],PT[t]);});
    chk('risk.provN',F.risk.provinceN,PT.districts);

    /* ---- HRA roll-up + trend ---- */
    var HR=J.risk.hra_rollup,C=F.hra.councils;
    chk('hra.n',C.n,HR.councils);chk('hra.lo',C.lo,HR.low);chk('hra.me',C.me,HR.medium);
    chk('hra.hi',C.hi,HR.high);chk('hra.ex',C.ex,HR.excluded);
    chk('hra.ach',C.ach,HR.marks_achieved);chk('hra.pos',C.pos,HR.marks_possible);
    chk('hra.pct',num(C.pct),HR.marks_pct,0.005);
    chk('hra.medPct',num(F.hra.mediumPct),HR.medium_share_district_pct,0.05);
    chk('hra.provMedPct',num(F.hra.provMediumPct),HR.medium_share_province_pct,0.05);
    chk('hra.asof',F.hra.asof,HR.hra_asof);
    chk('hra.thr',[num(F.hra.thr[0]),num(F.hra.thr[1])].join(),HR.hra_thresholds.join());
    var PB=HR.province_bands,P=F.hra.province;
    chk('hra.prov.lo',P.lo,PB.low);chk('hra.prov.me',P.me,PB.medium);
    chk('hra.prov.hi',P.hi,PB.high);chk('hra.prov.ex',P.ex,PB.excluded);
    chk('hra.prov.scored',P.scored,PB.scored);
    var TM=J.risk.hra_trend.may,prev=F.hra.previous;
    chk('hra.may.n',prev.n,TM.ucs);chk('hra.may.lo',prev.lo,TM.low);chk('hra.may.me',prev.me,TM.medium);
    chk('hra.may.ach',prev.ach,TM.marks_achieved);chk('hra.may.pos',prev.pos,TM.marks_possible);
    chk('hra.may.pct',num(prev.pct),TM.marks_pct,0.005);
    chk('hra.delta',num(F.hra.delta),J.risk.hra_trend.marks_pct_delta,0.005);
    chk('hra.medDelta',prev.me?Math.abs(C.me-prev.me):null,J.risk.hra_trend.medium_delta_councils);
    chk('hra.migrations',F.hra.migrations.length,J.risk.hra_trend.migrations.length);
    chk('hra.councilRows',F.hra.rows.length,J.risk.councils.length+7);
    var refMed=J.risk.councils.map(function(x){return x.uc+'|'+x.ach+'/'+x.pos+'|'+num(x.pct);}).sort().join(';');
    var myMed=F.hra.rows.filter(function(x){return x.band===1;}).map(function(x){return x.name+'|'+x.ach+'/'+x.pos+'|'+num(x.pct);}).sort().join(';');
    chk('hra.mediumCouncils',myMed,refMed);
    var tally={};(J.risk.indicator_tally||[]).forEach(function(t){tally[t[0]]=t[1];});
    var refT={};Object.keys(tally).forEach(function(k){refT[k.split(' · ')[1]]=tally[k];});
    var mineTT={};F.hra.tally.forEach(function(t){if(t.n)mineTT[t.name]=t.n;});
    Object.keys(refT).forEach(function(k){chk('hra.tally.'+k.slice(0,44),mineTT[k],refT[k]);});

    /* ---- watch list ---- */
    var W=J.risk.watch,w0=F.watch.rows&&F.watch.rows[0];
    if(w0){chk('watch.ds',num(w0.ds),W.domain_score,0.005);
      chk('watch.rk',w0.rk,W.province_rank_of_37);chk('watch.on',!!w0.w,W.on_watch_list);
      chk('watch.ucs',w0.n,W.ucs_in_district);}
    var tc=F.watch.rows&&F.watch.rows[0]?F.watch.rows[0].top:F.watch.topCouncil;
    chk('watch.topCouncil',tc?tc.u:'',W.top_council?W.top_council.uc:'');
    chk('watch.topScore',tc?tc.sc:null,W.top_council?W.top_council.score:null);
    chk('watch.topRank',tc?tc.rk:null,W.top_council?W.top_council.rank_in_province:null);
    chk('watch.topWhy',(tc?tc.why:[]).join(' ;; '),W.top_council?(W.top_council.why||[]).join(' ;; '):'');
    chk('watch.topMiss',(tc?tc.miss:[]).join(' ;; '),W.top_council?(W.top_council.missing_evidence||[]).join(' ;; '):'');

    /* ---- triggers ---- */
    chk('trig.asof',F.trig.asof,J.triggers.asof);
    chk('trig.day',F.trig.day,J.triggers.day);
    chk('trig.uc',F.trig.uc,J.triggers.uc_rows);
    F.trig.t.forEach(function(x){
      var rr=g(J,'triggers.HANGU.'+x.id);
      if(!rr){bad.push('trigger row missing: '+x.id);return;}
      chk('trig.'+x.id+'.kp',(x.tot||[]).join(),(rr.kp||[]).join());
      chk('trig.'+x.id+'.lab',x.l,rr.label);
      if(rr.HANGU)chk('trig.'+x.id+'.h',x.scope.join(),rr.HANGU.join());
      else chk('trig.'+x.id+'.any',x.any,false);
    });

    /* ---- EPI ---- */
    var AG=['bcg','opv0','opv1','opv2','opv3','p1','p2','p3','pcv1','pcv2','pcv3','ipv1','ipv2','rota1','rota2','mr1','mr2','tcv','fi'];
    var BL={'HANGU|h6':'scope.h6','HANGU|h5':'scope.h5','HANGU|ytd':'scope.ytd','HANGU|ytd25':'scope.ytd25',
            'KOHAT-DIV|h6':'div6','KP|h6':'kp6','KP|ytd':'kpYtd'};
    Object.keys(BL).forEach(function(kk){
      var rb=J.epi.blocks[kk],fb=g(F.epi,BL[kk]);
      if(!rb||!fb){bad.push('epi block missing: '+kk);return;}
      chk('epi.'+kk+'.n',fb.n,rb.target_newborns);
      chk('epi.'+kk+'.s',fb.s,rb.target_surviving_infants);
      AG.forEach(function(a){
        if(rb.coverage_pct[a]!=null)chk('epi.'+kk+'.'+a,num(fb['p_'+a]),rb.coverage_pct[a],0.051);
        if(rb.doses[a]!=null)chk('epi.'+kk+'.dose.'+a,fb[a],rb.doses[a]);
      });
    });
    var m0=J.epi.monthly_HANGU_2026,mine0=F.epi.monthly;
    chk('epi.monthly.n',mine0.length,m0.length);
    m0.forEach(function(x,i){var y=mine0.filter(function(q){return q.mo===x.mo;})[0];
      if(!y){bad.push('epi.monthly missing '+x.mo);return;}
      chk('epi.mo.'+x.mo+'.n',y.a?y.a.n:null,x.n);chk('epi.mo.'+x.mo+'.s',y.a?y.a.s:null,x.s);
      chk('epi.mo.'+x.mo+'.opv0',num(y.a?y.a.p_opv0:null),x.opv0,0.051);
      chk('epi.mo.'+x.mo+'.mr2',num(y.a?y.a.p_mr2:null),x.mr2,0.051);
      chk('epi.mo.'+x.mo+'.fi',num(y.a?y.a.p_fi:null),x.fi,0.051);});
    (J.epi.dropouts.measures||[]).forEach(function(mm){
      var f0=F.drop.rows[0],i=null;
      F.drop.measures.forEach(function(x,j){if(x[0]===mm.key)i=j;});
      if(!f0||i===null){bad.push('dropout missing '+mm.key);return;}
      chk('drop.'+mm.key,((f0.vals[i]===null)?null:f0.vals[i]),mm.combined_pct);
      var kp=F.drop.province[mm.key];
      chk('drop.'+mm.key+'.kp',kp?kp[2]:null,mm.kp_combined_pct);
      Object.keys(mm.split).forEach(function(sx,jj){
        if(kp&&mm.kp_split&&mm.kp_split[sx]!=null)chk('drop.kp.'+mm.key+'.'+jj,kp[jj],mm.kp_split[sx]);});
    });

    /* ---- surveillance ---- */
    var WK=J.surveillance.afp_weekly,w=F.surv.weekly,keys=w.keys,r0=w.rows[0];
    chk('surv.weekly.asof',w.asof,WK.asof);
    chk('surv.weekly.labels',w.labels.join('|'),WK.labels.join('|'));
    keys.forEach(function(kk,j){chk('surv.'+kk,r0.v[j],WK.HANGU[kk],1e-9);
      chk('surv.kp.'+kk,w.kp[j],WK.KP[kk],1e-9);});
    var nb=0;keys.forEach(function(kk){var h=WK.HANGU[kk],p=WK.KP[kk];if(h!=null&&p!=null&&h>p)nb++;});
    chk('surv.better',w.better,nb);
    var AM=J.surveillance.afp_master;
    chk('surv.afp.asof',F.surv.afp.asof,AM.asof);
    chk('surv.afp.onset',F.surv.afp.onset,AM.onset_cut);
    F.surv.afp.years.forEach(function(y){
      var ry=AM.HANGU_by_year[String(y.y)];if(!ry){bad.push('afp year missing '+y.y);return;}
      chk('afp.'+y.y+'.n',y.n,ry.cases);chk('afp.'+y.y+'.ad',y.ad,ry.stool_adequate);
      chk('afp.'+y.y+'.n7',y.n7,ry.notified_lt7d);chk('afp.'+y.y+'.i48',y.i48,ry.investigated_lt48h);
      chk('afp.'+y.y+'.zd',y.zd,ry.zero_dose_cases);
      chk('afp.'+y.y+'.adP',num(y.adP),ry.stool_adequate_pct,0.005);
      chk('afp.'+y.y+'.n7P',num(y.n7P),ry.notified_lt7d_pct,0.005);
      chk('afp.'+y.y+'.i48P',num(y.i48P),ry.investigated_lt48h_pct,0.005);
    });
    var cmp=AM.HANGU_2026_comparators,y26=F.surv.afp.years.filter(function(x){return String(x.y)==='2026';})[0];
    chk('afp.2026.kpN',y26.kpN,cmp.KP_PROVINCE.cases);
    chk('afp.2026.kpAdP',num(y26.kpAdP),cmp.KP_PROVINCE.stool_adequate_pct,0.005);
    var ES=J.surveillance.environmental,e=F.surv.es.years;
    e.forEach(function(x){var rx=ES.esd_HANGU[String(x.y)];if(!rx){bad.push('es year missing '+x.y);return;}
      chk('es.'+x.y+'.sites',x.sites,rx[0]);chk('es.'+x.y+'.pos',x.pos,rx[1]);});
    chk('wpv1.kpCases',F.surv.wpv.kpN,ES.wpv1_KP_total_rows);
    chk('wpv1.hanguRows',F.surv.wpv.n,ES.wpv1_HANGU_rows);
    var WA=ES.HANGU_by_year;
    F.surv.wpvHist.yrs.forEach(function(yy,i){chk('wpvan.'+yy,F.surv.wpvHist.scope[i],WA[String(yy)]);});
    chk('wpvan.withCases',F.surv.wpvHist.withCases.join(),Object.keys(WA).filter(function(k){return WA[k]>0;}).sort().join());

    /* ---- gaps ---- */
    chk('gaps.present',F.gaps.length>0,true);

    var out='PASS '+ok+'  FAIL '+bad.length+(bad.length?'\n'+bad.slice(0,60).join('\n'):'');
    var d=document.getElementById('daVerify');
    if(!d){d=document.createElement('div');d.id='daVerify';d.style.display='none';document.body.appendChild(d);}
    d.setAttribute('data-r',out);d.setAttribute('data-n',String(bad.length));
  }).catch(function(e){
    var d=document.getElementById('daVerify');
    if(!d){d=document.createElement('div');d.id='daVerify';d.style.display='none';document.body.appendChild(d);}
    d.setAttribute('data-r','THROW '+e.message+' || '+String(e.stack).slice(0,700));
  });
}
try{run();}catch(e){
  var d=document.getElementById('daVerify');
  if(!d){d=document.createElement('div');d.id='daVerify';d.style.display='none';document.body.appendChild(d);}
  d.setAttribute('data-r','RUNTHROW '+e.message+' || '+String(e.stack).slice(0,700));
}
})();
