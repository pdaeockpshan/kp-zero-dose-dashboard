# -*- coding: utf-8 -*-
"""Add NID DEC 2026 to the Campaign history campaign picker.

The campaign is still filing, so its entry is derived at load time from the
NDCOV day-by-day coverage feed (district grain). Each refresh of NDCOV lands
here without copying figures into the historical campaign database. Only
target and children vaccinated exist yet; every missed-child / same-day /
monitoring field is marked as not reported rather than shown as a zero.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dashpatch
import srcutil

cfg = srcutil.load_sources()

INIT = r"""// NID Dec-26 is still filing: its campaign entry is derived from the day-by-day coverage
// feed (NDCOV) so each refresh of that feed lands here without copying the figures.
(function(){
 if(typeof NDCOV==='undefined'||!NDCOV.d||!NDCOV.d.length)return;
 if(CHD.c.some(function(c){return c.part;}))return;
 var k=function(s){return String(s).toUpperCase().replace(/[^A-Z]/g,'');},ix={};
 CAN.ds.forEach(function(d,i){ix[k(d)]=i;});
 var rows=[],seen={};
 NDCOV.d.forEach(function(r){
  var di=ix[k(r[0])];if(di==null||seen[di])return;seen[di]=1;
  var a=[];for(var j=0;j<33;j++)a.push(0);
  a[0]=di;a[1]=r[3];a[2]=r[4];rows.push(a);});
 if(!rows.length)return;
 rows.sort(function(a,b){return a[0]-b[0];});
 CHD.c.push({y:2026,m:12,n:'NID DEC 2026',t:'NID',v:'bOPV',r:[],part:1,
  filed:NDCOV.d.filter(function(r){return r[4]>0;}).length,districts:NDCOV.d.length,
  asof:NDCOV.asof,read:NDCOV.read});
 CAN.d.push(rows);
})();
"""
INIT = INIT.replace('\n', '\r\n')

COLS = r""" colsD.push(
  {k:'t',l:'Target',n:1,f:x=>fmt(x.t)},
  {k:'cov',l:'Vaccinated',n:1,f:x=>fmt(x.cov)},
  {k:'covp',l:'Coverage %',n:1,f:x=>pf(x.covp)},
  {k:'rec',l:'Recorded missed',n:1,f:nu(x=>fmt(x.recN+x.recR))},
  {k:'recN',l:'Rec NA',n:1,f:nu(x=>fmt(x.recN))},
  {k:'recR',l:'Rec ref',n:1,f:nu(x=>fmt(x.recR))},
  {k:'sdc',l:'Same-day covered',n:1,f:nu(x=>fmt(x.sdc))},
  {k:'sdcp',l:'Same-day %',n:1,f:nu(x=>pf(x.sdcp))},
  {k:'stot',l:'Still missed',n:1,f:nu(x=>fmt(x.stot))},
  {k:'sna',l:'Still NA',n:1,f:nu(x=>fmt(x.sna))},
  {k:'srf',l:'Still ref',n:1,f:nu(x=>fmt(x.srf))},
  {k:'stp',l:'Still % target',n:1,f:nu(x=>pf(x.stp))},
  {k:'rcp',l:'ICM recall %',n:1,f:nu(x=>pf(x.rcp))},
  {k:'miss',l:'ICM found missed',n:1,f:nu(x=>fmt(x.miss))},
  {k:'msp',l:'MS %',n:1,f:nu(x=>pf(x.msp))},
  {k:'lqp',l:'LQAS %',n:1,f:nu(x=>pf(x.lqp))},
  {k:'pcmp',l:'PCM %',n:1,f:nu(x=>pf(x.pcmp))});"""
COLS_OLD = r""" colsD.push(
  {k:'t',l:'Target',n:1,f:x=>fmt(x.t)},
  {k:'cov',l:'Vaccinated',n:1,f:x=>fmt(x.cov)},
  {k:'covp',l:'Coverage %',n:1,f:x=>pf(x.covp)},
  {k:'rec',l:'Recorded missed',n:1,f:x=>fmt(x.recN+x.recR)},
  {k:'recN',l:'Rec NA',n:1,f:x=>fmt(x.recN)},
  {k:'recR',l:'Rec ref',n:1,f:x=>fmt(x.recR)},
  {k:'sdc',l:'Same-day covered',n:1,f:x=>fmt(x.sdc)},
  {k:'sdcp',l:'Same-day %',n:1,f:x=>pf(x.sdcp)},
  {k:'stot',l:'Still missed',n:1,f:x=>fmt(x.stot)},
  {k:'sna',l:'Still NA',n:1,f:x=>fmt(x.sna)},
  {k:'srf',l:'Still ref',n:1,f:x=>fmt(x.srf)},
  {k:'stp',l:'Still % target',n:1,f:x=>pf(x.stp)},
  {k:'rcp',l:'ICM recall %',n:1,f:x=>pf(x.rcp)},
  {k:'miss',l:'ICM found missed',n:1,f:x=>fmt(x.miss)},
  {k:'msp',l:'MS %',n:1,f:x=>pf(x.msp)},
  {k:'lqp',l:'LQAS %',n:1,f:x=>pf(x.lqp)},
  {k:'pcmp',l:'PCM %',n:1,f:x=>pf(x.pcmp)});"""
COLS = COLS.replace('\n', '\r\n')
COLS_OLD = COLS_OLD.replace('\n', '\r\n')

REPL = []


def rep(old, new, label):
    REPL.append((old, new, label))


rep("const chShort=c=>String(c.y).slice(2)+(CHM[c.m]||'')+(c.t==='CR'?' CR':c.t==='OBR'?' OBR':'');\r\n",
    "const chShort=c=>String(c.y).slice(2)+(CHM[c.m]||'')+(c.t==='CR'?' CR':c.t==='OBR'?' OBR':'');\r\n" + INIT,
    'init block')

rep(" if(CHS==null||CHS<0||CHS>=CHD.c.length)CHS=CHD.c.length-1;\r\n",
    " if(CHS==null){CHS=CHD.c.length-1;for(let i=CHD.c.length-1;i>=0;i--){if(!CHD.c[i].part){CHS=i;break;}}}\r\n"
    " if(CHS<0||CHS>=CHD.c.length)CHS=CHD.c.length-1;\r\n",
    'default campaign')

rep("""  +CHD.c.map((c,i)=>({c:c,i:i})).reverse().map(x=>'<label class="hmcopt"><input type="checkbox" value="'+x.i+'"><span>'+esc(x.c.n)+'</span></label>').join('');""",
    """  +CHD.c.map((c,i)=>({c:c,i:i})).reverse().map(x=>'<label class="hmcopt"><input type="checkbox" value="'+x.i+'"><span>'+esc(x.c.n)+(x.c.part?' \\u2014 in progress':'')+'</span></label>').join('');""",
    'picker label')

rep(""" if(multi)nt.unshift(sel.length+' campaigns compiled');\r\n""",
    """ if(multi)nt.unshift(sel.length+' campaigns compiled');\r\n"""
    " if(cps.part&&!multi)nt.unshift('NID DEC 2026 is in progress \\u2014 only the district coverage feed has opened ('+cps.filed+' of '+cps.districts+' districts filed a vaccination figure as of '+cps.read+'); missed-child, same-day and monitoring figures are not reported yet');\r\n"
    " else if(multi&&sel.some(i=>CHD.c[i].part))nt.push('NID DEC 2026 contributes coverage only \\u2014 its missed-child and monitoring feeds have not opened');\r\n",
    'chNote')

rep(" where that feed did not run for the campaign.';",
    " where that feed did not run for the campaign. NID DEC 2026 is listed from its district coverage feed and fills in as the round reports.';",
    'chHint')

rep("""el('chk14').textContent=pf((A.lqP+A.lqF)?A.lqP/(A.lqP+A.lqF)*100:null);el('chk14s').textContent=empty?'':fmt(A.lqP)+' passed \\u00b7 '+fmt(A.lqF)+' failed'+(multi?' \\u00b7 '+have.lq+'/'+sel.length+' camps':'');\r\n""",
    """el('chk14').textContent=pf((A.lqP+A.lqF)?A.lqP/(A.lqP+A.lqF)*100:null);el('chk14s').textContent=empty?'':fmt(A.lqP)+' passed \\u00b7 '+fmt(A.lqF)+' failed'+(multi?' \\u00b7 '+have.lq+'/'+sel.length+' camps':'');\r\n"""
    " const only=!multi&&!!cps.part,nu=f=>only?function(){return '\\u2013';}:f;\r\n"
    " if(only){['chk4','chk5','chk6','chk7','chk8','chk9','chk10','chk11','chk12','chk14'].forEach(function(id){el(id).textContent='\\u2013';});\r\n"
    "  ['chk4s','chk5s','chk6s','chk7s','chk8s','chk9s','chk10s','chk11s','chk12s','chk14s'].forEach(function(id){el(id).textContent='not yet reported \\u2014 coverage feed only';});}\r\n",
    'kpi override')

rep(""" const T=CHD.c.map((c,i)=>{let t=0,cov=0;(CAN.d[i]||[]).forEach(r=>{if(!chVis(r[0]))return;t+=r[1];cov+=r[2];});return{i,p:t?Math.round(cov/t*1000)/10:null,n:c.n};});\r\n""",
    """ const T=CHD.c.map((c,i)=>{let t=0,cov=0;(CAN.d[i]||[]).forEach(r=>{if(!chVis(r[0]))return;t+=r[1];cov+=r[2];});return{i,p:t?Math.round(cov/t*1000)/10:null,n:c.n,part:c.part};});\r\n""",
    'ch1 T part')

rep("""color:selSet[x.i]?'#6d28d9':x.p==null?'#e2e8f0':""",
    """color:selSet[x.i]?'#6d28d9':x.part?'#94a3b8':x.p==null?'#e2e8f0':""",
    'ch1 colour')

rep(""" CKEY('ch1',[['#6d28d9',multi?'In the compiled selection':'The open campaign'],['#15803d','90% and above'],['#d97706','80-90%'],['#b91c1c','under 80%'],['#e2e8f0','no data under the filters','hollow']]);\r\n""",
    """ CKEY('ch1',[['#6d28d9',multi?'In the compiled selection':'The open campaign'],['#15803d','90% and above'],['#d97706','80-90%'],['#b91c1c','under 80%'],['#e2e8f0','no data under the filters','hollow']].concat(CHD.c.some(c=>c.part)?[['#94a3b8','in progress \\u2014 coverage feed only']]:[]));\r\n""",
    'ch1 legend')

rep(""" so their bars sit lower.';\r\n""",
    """ so their bars sit lower.';\r\n"""
    " if(CHD.c.some(c=>c.part))el('capch1').textContent+=' Grey marks NID DEC 2026, still filing \\u2014 its coverage is the day-1 district feed, not a closed round.';\r\n",
    'capch1')

rep("""return{i,n:chShort(c),p:t?Math.round(cov/t*1000)/10:null,sp:rec?Math.round(sdc/rec*1000)/10:null,rp:chk?Math.round(ver/chk*1000)/10:null,mp:t?Math.round(st/t*1000)/10:null};});""",
    """return{i,n:chShort(c),p:t?Math.round(cov/t*1000)/10:null,sp:rec?Math.round(sdc/rec*1000)/10:null,rp:chk?Math.round(ver/chk*1000)/10:null,mp:c.part?null:(t?Math.round(st/t*1000)/10:null)};});""",
    'ch2 mp')

rep(COLS_OLD, COLS, 'district columns')

rep("""  msp:pf(A.msC?A.msV/A.msC*100:null),lqp:pf((A.lqP+A.lqF)?A.lqP/(A.lqP+A.lqF)*100:null),pcmp:pf(A.pcmK?A.pcmF/A.pcmK*100:null)}};\r\n""",
    """  msp:pf(A.msC?A.msV/A.msC*100:null),lqp:pf((A.lqP+A.lqF)?A.lqP/(A.lqP+A.lqF)*100:null),pcmp:pf(A.pcmK?A.pcmF/A.pcmK*100:null)}};\r\n"""
    " if(only){['rec','recN','recR','sdc','sdcp','stot','sna','srf','stp','rcp','miss','msp','lqp','pcmp'].forEach(function(k){chDTot.cell[k]='\\u2013';});}\r\n",
    'district totals')

rep(""" drawTable('tCHD',colsD,Ds,'stot',-1,null,chDTot);\r\n""",
    """ drawTable('tCHD',colsD,Ds,only?'cov':'stot',-1,null,chDTot);\r\n""",
    'district default sort')

rep("""so the Camps cell stays blank because campaigns are not additive across districts.';\r\n""",
    """so the Camps cell stays blank because campaigns are not additive across districts.';\r\n"""
    """ if(only)el('capchD').textContent+=' NID DEC 2026 is still reporting: only target and children vaccinated come from its coverage feed, so the missed-child and monitoring columns stay blank.';\r\n""",
    'capchD')
rep(""" el('cntCH').textContent=U.length+' UCs'+(multi?' \\u00b7 '+sel.length+' campaigns':'');\r\n""",
    """ el('cntCH').textContent=only?'district grain only \\u2014 the UC split is not reported yet':U.length+' UCs'+(multi?' \\u00b7 '+sel.length+' campaigns':'');\r\n""",
    'cntCH')

rep(""" el('chCSV').onclick=()=>csvDownload(base+'.csv',\r\n""",
    """ if(only)el('capch3').textContent+=' NID DEC 2026 has no UC rows yet \\u2014 the UC-wise campaign export has not landed, so this table is empty; the district table above carries the coverage feed.';\r\n"""
    """ el('chCSV').onclick=()=>csvDownload(base+'.csv',\r\n""",
    'capch3')

rep(""" sel.forEach(ci=>{ const c=CHD.c[ci];\r\n  (CAN.d[ci]||[]).forEach(r=>{ if(!chVis(r[0])||r[1]<1000)return;\r\n""",
    """ sel.forEach(ci=>{ const c=CHD.c[ci]; if(c.part)return;\r\n  (CAN.d[ci]||[]).forEach(r=>{ if(!chVis(r[0])||r[1]<1000)return;\r\n""",
    'league guard')

rep(""" sel.forEach(ci=>{ const c=CHD.c[ci];\r\n  CHD.c[ci].r.forEach(r=>{ const un=CHD.u[r[0]]; if(!chVis(un[1])||r[1]<1000)return;\r\n""",
    """ sel.forEach(ci=>{ const c=CHD.c[ci]; if(c.part)return;\r\n  CHD.c[ci].r.forEach(r=>{ const un=CHD.u[r[0]]; if(!chVis(un[1])||r[1]<1000)return;\r\n""",
    'uc league guard')

rep(""",'abv',-1,null,LG.length?{cell:{""",
    """,'abv',-1,only?'NID DEC 2026 has not reported still-missed children yet':null,LG.length?{cell:{""",
    'league empty text')

rep(""" el('cntCHL').textContent=LG.filter(x=>x.abv).length+' districts ever above 5% \\u00b7 '+sel.length+(sel.length===1?' campaign':' campaigns');\r\n""",
    """ el('cntCHL').textContent=only?'NID DEC 2026 \\u2014 still-missed not reported':LG.filter(x=>x.abv).length+' districts ever above 5% \\u00b7 '+sel.length+(sel.length===1?' campaign':' campaigns');\r\n""",
    'cntCHL')

rep("""and the worst cell carries the single worst district-round in view.';\r\n""",
    """and the worst cell carries the single worst district-round in view.';\r\n"""
    """ if(only)el('capchL').textContent+=' NID DEC 2026 has no still-missed feed yet, so no district enters the league.';\r\n""",
    'capchL')

rep("""and the worst cell carries the single worst UC-round in view.';\r\n""",
    """and the worst cell carries the single worst UC-round in view.';\r\n"""
    """ if(only)el('capchLU').textContent+=' NID DEC 2026 has no still-missed UC rounds yet.';\r\n""",
    'capchLU')

rep(""" el('cntCHLU').textContent=LU.length+' UCs above 5% in 2+ campaigns';\r\n""",
    """ el('cntCHLU').textContent=only?'NID DEC 2026 \\u2014 no still-missed UC rounds yet':LU.length+' UCs above 5% in 2+ campaigns';\r\n""",
    'cntCHLU')

rep("""  if(!cm.m||!t)continue;""",
    """  if(!cm.m||!t||cm.part)continue;""",
    'monthly chart')

rep(""" for(let ci3=0;ci3<CHD.c.length;ci3++){let na=0,rf=0;""",
    """ for(let ci3=0;ci3<CHD.c.length;ci3++){if(CHD.c[ci3].part)continue;let na=0,rf=0;""",
    'missed-mix chart')

_, vs = dashpatch.load_variants(cfg)
for v in vs:
    dashpatch.assert_crlf(v)
    v.require(v.text.count("const only=!multi&&!!cps.part;") == 0, 'already patched')
    for old, new, label in REPL:
        v.require(v.text.count(old) == 1, 'anchor %s (count %d)' % (label, v.text.count(old)))
        v.text = v.text.replace(old, new, 1)
    dashpatch.assert_crlf(v)
    assert v.text.count("CHD.c.push({y:2026,m:12,n:'NID DEC 2026'") == 1
    assert v.text.count("const only=!multi&&!!cps.part") == 1
    assert v.text.count("NID DEC 2026") >= 8
    assert v.text.count("x.c.part?' \\u2014 in progress'") == 1

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_chdec_1212')
