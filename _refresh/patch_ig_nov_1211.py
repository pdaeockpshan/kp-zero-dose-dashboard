# Retarget the immunity-gap module from the 3-round MISM register (latest Sept-26)
# to the SNID Nov 2026 UC-wise summary + 10-Dec UC covered export.
# CRLF-safe; every replacement asserts a unique match before anything is written.
import sys

P = 'index.html'
raw = open(P, 'rb').read()
s = raw.decode('utf-8')
assert '\r\n' in s and s.replace('\r\n', '').find('\n') < 0, 'file is not uniformly CRLF'

def rep(tag, old, new):
    global s
    o = old.replace('\n', '\r\n')
    n = new.replace('\n', '\r\n')
    c = s.count(o)
    if c != 1:
        print('MISMATCH %s: %d matches for %r' % (tag, c, old[:90]))
        sys.exit(1)
    s = s.replace(o, n)
    print('ok', tag)

# E1 -- Nov helpers (after gpB, before gapAll)
rep('helpers',
"""const gpB=(v,r,a)=>v==null?null:v>=r?'r':v>=a?'a':'g';
function gapAll(){ if(_GP)return _GP;""",
"""const gpB=(v,r,a)=>v==null?null:v>=r?'r':v>=a?'a':'g';
// ---------- SNID Nov 2026 campaign layer for the immunity gap ----------
const IGNC=()=>(typeof NOVUC!=='undefined'&&NOVUC&&NOVUC.l)?NOVUC.l:'SNID Nov 2026';
let _IGNU=null;
function ignUC(){ if(_IGNU)return _IGNU;
 const K=(typeof NOVUC!=='undefined'&&NOVUC&&NOVUC.k)?NOVUC.k:[], ix=k=>K.indexOf(k), iD=ix('d'),iU=ix('u'),iT=ix('tg'),iA=ix('sna'),iF=ix('srf'),iL=ix('slo');
 const nk=s=>String(s==null?'':s).toUpperCase().replace(/[^A-Z0-9]/g,''), C={}; ZD.forEach(z=>{C[z.d+'|'+nk(z.u)]=z.c;});
 const o={}; ((typeof NOVUC!=='undefined'&&NOVUC&&NOVUC.r)?NOVUC.r:[]).forEach(t=>{const c=C[t[iD]+'|'+nk(t[iU])]; if(!c)return;
  const tg=t[iT]||0, st=(t[iA]||0)+(t[iF]||0)+(t[iL]||0), rf=t[iF]||0; o[c]={cp:IGNC(),tg,st,stp:tg?st/tg*100:null,srf:rf,srp:tg?rf/tg*100:null};});
 _IGNU=o; return o;}
let _IGNZ=null;
function ignZD(){ if(_IGNZ)return _IGNZ; const o={};
 novRows().forEach(r=>{if(r.cN==null||r.c==null)return; const g=o[r.c]=o[r.c]||{r:0,c:0}; g.r+=r.rN||0; g.c+=r.cN;});
 _IGNZ=o; return o;}
function gapAll(){ if(_GP)return _GP;""")

# E2 -- gapAll setup + row mcp
rep('gapall-setup',
""" const MU=misUC(), CURC=(MISM.camps||[])[0]||'', W={}; watchAll().forEach(r=>W[r.c]=r); const WD={}; watchD().forEach(x=>WD[x.d]=x);
 const cK=SCOV?'S':ZD.some(r=>r.cM!=null)?'M':'A';
 _GP=ZD.map(z=>{const c=z.c, e=ee[c], m0=MU[c], m=m0&&m0.cp===CURC?m0:null, w=W[c], o={dv:z.dv,d:z.d,t:z.t,u:z.u,c,B:{},mcp:m0?m0.cp:null};""",
""" const MU=misUC(), W={}; watchAll().forEach(r=>W[r.c]=r); const WD={}; watchD().forEach(x=>WD[x.d]=x);
 const NU=ignUC(), NZ=ignZD();
 _GP=ZD.map(z=>{const c=z.c, e=ee[c], m0=MU[c], n0=NU[c], nz=NZ[c], w=W[c], o={dv:z.dv,d:z.d,t:z.t,u:z.u,c,B:{},mcp:n0?n0.cp:(m0?m0.cp:null)};""")

# E3 -- campaign layer from Nov UC row
rep('gapall-st',
"""  if(m&&m.tg){o.st=m.st; o.stp=m.stp; o.rf=m.srf; o.rfp=m.srp; o.tg=m.tg; o.cp=m.cp; o.B.st=gpB(o.stp,4,2); o.B.rf=gpB(o.rfp,1,0.5);}""",
"""  if(n0&&n0.tg){o.st=n0.st; o.stp=n0.stp; o.rf=n0.srf; o.rfp=n0.srp; o.tg=n0.tg; o.cp=n0.cp; o.B.st=gpB(o.stp,4,2); o.B.rf=gpB(o.rfp,1,0.5);}""")

# E4 -- ZD covered layer from Nov UC covered export
rep('gapall-zu',
"""  const zr=z['r'+cK], zc=z['c'+cK]; if(zc!=null){o.zr=zr||0; o.zc=zc; o.zu=Math.max(0,(zr||0)-zc); o.zup=zr?o.zu/zr*100:null; o.B.zu=zr>=5?gpB(o.zup,20,10):null;}""",
"""  if(nz){const zr=nz.r||0, zc=nz.c; o.zr=zr; o.zc=zc; o.zu=Math.max(0,zr-zc); o.zup=zr?o.zu/zr*100:null; o.B.zu=zr>=5?gpB(o.zup,20,10):null;}""")

# E5 -- stats: old vs Nov label + covered-UC count
rep('stats-old',
""" S.zrT=zr; S.zun=zr?Math.max(0,zr-zc):null; S.zunp=zr?S.zun/zr*100:null; S.old=U.filter(r=>r.mcp&&r.mcp!==((MISM.camps||[])[0]||'')).length;""",
""" S.zrT=zr; S.zun=zr?Math.max(0,zr-zc):null; S.zunp=zr?S.zun/zr*100:null; S.old=U.filter(r=>r.mcp&&r.mcp!==IGNC()).length;
 S.campN=U.filter(r=>r.st!=null||r.zc!=null).length;""")

# E6 -- district rows: count campaign-covered UCs
rep('stats-g',
""" const G={}; U.forEach(r=>{const g=G[r.d]=G[r.d]||{k:r.d,st:0,zu:0,rf:0,P1:0,P2:0,P3:0,n:0}; g.n++; g.st+=r.st||0; g.zu+=r.zu||0; g.rf+=r.rf||0; if(r.tier in g)g[r.tier]++;});""",
""" const G={}; U.forEach(r=>{const g=G[r.d]=G[r.d]||{k:r.d,st:0,zu:0,rf:0,P1:0,P2:0,P3:0,n:0,camp:0}; g.n++; g.st+=r.st||0; g.zu+=r.zu||0; g.rf+=r.rf||0; if(r.st!=null||r.zc!=null)g.camp++; if(r.tier in g)g[r.tier]++;});""")

# E7 -- renderGap header
rep('gap-header',
"""function renderGap(){ const S=gapStats(matchG,gpInE()), mc=(MISM.camps||[])[0]||'', cK=SCOV?'S':ZD.some(r=>r.cM!=null)?'M':'A';""",
"""function renderGap(){ const S=gapStats(matchG,gpInE()), mc=IGNC(), NZ=novAgg(novRows().filter(matchG));""")

# E8 -- hint wording + no-rows note
rep('gap-hint',
"""Follows the division / district / tehsil filter and search.${S.old?` <b>${S.old} UCs have no ${esc(mc)} row in the coverage summary</b> (their latest row is an earlier round), so they carry no campaign layer here; adding those older figures would lift the missed and refusal totals by counts that belong to a different campaign.`:''}`;""",
"""Follows the division / district / tehsil filter and search.${S.old?` <b>${S.old} UCs have no ${esc(mc)} UC-wise summary row</b> (their latest row is an earlier round), so they carry no campaign layer here; adding those older figures would lift the missed and refusal totals by counts that belong to a different campaign.`:''}${S.campN?'':` <b>No ${esc(mc)} campaign rows in this selection</b>, so the campaign and covered layers are blank; the routine layers still follow the filters.`}`;""")

# E9 -- gp1 KPI + sub
rep('gp1',
""" el('gp1').textContent=fmt(S.st); el('gp1s').textContent=`${pc(S.stp)} of target \u00b7 ${esc(mc)} \u00b7 ${S.h50||'\u2013'} UCs hold half`;""",
""" el('gp1').textContent=S.campN?fmt(S.st):'\u2013'; el('gp1s').textContent=S.campN?`${pc(S.stp)} of the UC target \u00b7 ${esc(mc)} \u00b7 ${S.h50||'\u2013'} UCs hold half`:`no ${esc(mc)} campaign rows in this selection`;""")

# E10 -- gp2 KPI + sub
rep('gp2',
""" el('gp2').textContent=fmt(S.zun); el('gp2s').textContent=`${pc(S.zunp)} of the ${fmt(S.zrT)} zero-dose children the same UCs reported in ${esc(CAMP[cK])} were not covered`;""",
""" el('gp2').textContent=S.zun==null?'\u2013':fmt(S.zun); el('gp2s').textContent=S.zun==null?'no zero-dose covered return for these UCs':`${pc(S.zunp)} of the ${fmt(S.zrT)} zero-dose children the same UCs reported in ${esc(mc)} were not covered`;""")

# E11 -- gp5 KPI + sub
rep('gp5',
""" el('gp5').textContent=fmt(S.rf); el('gp5s').textContent=`${S.rfp==null?'\u2013':S.rfp.toFixed(2)+'%'} of target still refusing after catch-up`;""",
""" el('gp5').textContent=S.campN?fmt(S.rf):'\u2013'; el('gp5s').textContent=S.campN?`${S.rfp==null?'\u2013':S.rfp.toFixed(2)+'%'} of the UC target still refusing after catch-up`:'no campaign rows to read refusals from';""")

# E12 -- capgp1
rep('capgp1',
""" el('capgp1').textContent=G.length?`${G[0].k} has the most children still missed (${fmt(G[0].st)}). Routine layers are target/dose estimates (${GP_EPI_PERIOD} EPI-MIS); campaign layers are ${mc}. UC AFP risk uses the ${AMETA.asof} snapshot.`:'';""",
""" const g0=S.campN&&G.length?`${G[0].k} has the most children still missed (${fmt(G[0].st)}). `:'';
 el('capgp1').textContent=G.length?g0+`Routine layers are target/dose estimates (${GP_EPI_PERIOD} EPI-MIS); campaign layers are ${mc}, the UC-wise summary read 11-Nov-2026 (${fmt(S.campN)} UCs in this selection). UC AFP risk uses the ${AMETA.asof} snapshot.`:'';""")

# E13 -- capGP sources
rep('capGP',
""" el('capGP').textContent=`Sources: campaign coverage summary (${mc}: still away + still refusing + left over after catch-up), EOC zero dose reported vs covered (${CAMP[cK]}), KP EPI-MIS ${esc(EPIYTD.got||'')}; UCs matched to polio UC codes. ${fmt(S.eov)} EPI-MIS UCs report Penta-1 over 110% of target, so their routine gap is probably understated. Counts are estimates of children, not a list of named children.`;""",
""" el('capGP').textContent=`Sources: campaign coverage summary (${mc}: still away + still refusing + left over after catch-up), EOC zero dose reported vs covered (${mc}, 10-Dec-2026 UC covered export${NZ&&NZ.cov!=null?'; '+fmt(NZ.cov)+' of '+fmt(NZ.rc)+' recorded':''}), KP EPI-MIS ${esc(EPIYTD.got||'')}; UCs matched to polio UC codes. ${fmt(S.eov)} EPI-MIS UCs report Penta-1 over 110% of target, so their routine gap is probably understated. Counts are estimates of children, not a list of named children.`;""")

# E14 -- home header
rep('home-header',
""" const S=gapStats(()=>true,()=>true), mc=(MISM.camps||[])[0]||'', cK=SCOV?'S':ZD.some(r=>r.cM!=null)?'M':'A';""",
""" const S=gapStats(()=>true,()=>true), mc=IGNC();""")

# E15 -- home hQ1f: campaign label, exclusion wording, stale sentence
rep('home-camp', 'reported but not covered in ${esc(CAMP[cK])}', 'reported but not covered in ${esc(mc)}')
rep('home-old', '${S.old?` \u00b7 ${S.old} UCs on earlier rounds excluded`:\'\'}', '${S.old?` \u00b7 ${S.old} UCs outside this round excluded`:\'\'}')
rep('home-stale', 'LQAS and the SNID Nov-26 validation return of 07-Dec-2026 are in; the UC-grain covered return has not followed.', 'LQAS and the SNID Nov-26 validation return of 07-Dec-2026 are in; the UC-grain covered figure is the 10-Dec-2026 summary coverage export.')

# E16 -- home cs: append Nov still missed
rep('home-cs',
""" const MS=misStats(()=>true,'d'), cs=MS.camps.map(c=>({l:c.l,p:c.tg?c.st/c.tg*100:null})).filter(c=>c.p!=null).reverse();""",
""" const MS=misStats(()=>true,'d'), cs=MS.camps.map(c=>({l:c.l,p:c.tg?c.st/c.tg*100:null})).filter(c=>c.p!=null).reverse();
 if(S.campN)cs.push({l:mc,p:S.stp});""")

# E17 -- home ZD covered series: append Nov
rep('home-zdline',
"""  `<span>Zero-dose children covered, per campaign</span><span>${CPS.map(k=>`${esc(CAMP[k])} <b>${pc(z['p'+k])}</b>`).join(' \u2192 ')}</span>`+""",
"""  `<span>Zero-dose children covered, per campaign</span><span>${CPS.map(k=>`${esc(CAMP[k])} <b>${pc(z['p'+k])}</b>`).concat([`${esc(mc)} <b>${pc(novAgg(novRows().filter(matchG)).p)}</b>`]).join(' \u2192 ')}</span>`+""")

# E18 -- home closed headline
rep('home-ho3b',
""" const old=el('hQ3b').innerHTML; el('hQ3b').innerHTML=`<b>${pc(S.pc)}</b><span>of evaluable UCs had closed the gap by ${esc((MISM.camps||[])[0]||'the last validated round')} (${fmt(C.cl)} of ${fmt(S.wd)}) \u00b7 ${fmt(C.nd)} with incomplete evidence \u00b7 ${fmt(C.ro)} reopened; SNID Nov-26 is not yet in this check, and its covered return is read at UC grain from the 10-Dec-2026 summary coverage export</span>`;""",
""" const old=el('hQ3b').innerHTML; el('hQ3b').innerHTML=`<b>${pc(S.pc)}</b><span>of evaluable UCs had closed the gap by ${esc(IGNC())} (${fmt(C.cl)} of ${fmt(S.wd)}) \u00b7 ${fmt(C.nd)} with incomplete evidence \u00b7 ${fmt(C.ro)} reopened; the newest check uses ${esc(IGNC())} UC-wise still-missed and covered returns</span>`;""")

# E19 -- home map title
rep('home-mapttl',
"""   title:`Susceptible children: campaign layers<small>Still missed after ${esc((MISM.camps||[])[0]||'')} + zero-dose children not yet covered (count; may overlap)</small>`,""",
"""   title:`Susceptible children: campaign layers<small>Still missed after ${esc(IGNC())} + zero-dose children not yet covered in the same round (count; may overlap)</small>`,""")

# E20 -- closeAll campaign list (prepend Nov)
rep('close-camps',
""" const camps=(MISM.camps||[]).map((l,k)=>({k,l,key:CQK(l)}));
 camps.forEach(c=>{c.li=(LQM.camps||[]).findIndex(l=>CQK(l)===c.key); c.zk=Object.keys(CAMP).find(k=>CQK(CAMP[k])===c.key)||null;});""",
""" const camps=[{k:IGNC(),l:IGNC(),nov:true}].concat((MISM.camps||[]).map(l=>({k:l,l})));
 camps.forEach(c=>{c.li=(LQM.camps||[]).findIndex(l=>CQK(l)===CQK(c.k)); c.zk=c.nov?null:(Object.keys(CAMP).find(k=>CQK(CAMP[k])===CQK(c.k))||null);});""")

# E21 -- closeAll Nov maps
rep('close-nu',
""" const MU=misUC(), GP={}; gapAll().forEach(g=>GP[g.c]=g);""",
""" const MU=misUC(), NU=ignUC(), NZ=ignZD(), GP={}; gapAll().forEach(g=>GP[g.c]=g);""")

# E22 -- closeAll per-campaign signals
rep('close-r',
"""  const R=camps.map(cp=>{const h=m&&m.hist?m.hist[cp.k]:null, o={l:cp.l};
   o.stp=h&&h.tg?h.st/h.tg*100:null; o.lq=cp.li>=0&&LQ[c]&&LQ[c][cp.li]?LQ[c][cp.li]:null;
   const r=cp.zk?z['r'+cp.zk]:null, cc=cp.zk?z['c'+cp.zk]:null; o.zc=r>=5&&cc!=null?cc/r*100:null;""",
"""  const R=camps.map(cp=>{const o={l:cp.l};
   if(cp.nov){const n0=NU[c], nz=NZ[c]; o.stp=n0&&n0.tg?n0.stp:null; o.lq=cp.li>=0&&LQ[c]&&LQ[c][cp.li]!=null?LQ[c][cp.li]:null; o.zc=nz&&nz.r>=5?nz.c/nz.r*100:null;}
   else{const h=m&&m.hist?m.hist[cp.k]:null; o.stp=h&&h.tg?h.st/h.tg*100:null; o.lq=cp.li>=0&&LQ[c]&&LQ[c][cp.li]!=null?LQ[c][cp.li]:null; const r=cp.zk?z['r'+cp.zk]:null, cc=cp.zk?z['c'+cp.zk]:null; o.zc=r>=5&&cc!=null?cc/r*100:null;}""")

# E23 -- closeStats per-campaign list
rep('closestats-camps',
""" const wd=U.filter(r=>r.st!=='nd').length, camps=(MISM.camps||[]).slice().reverse();""",
""" const wd=U.filter(r=>r.st!=='nd').length, camps=[IGNC()].concat(MISM.camps||[]).slice().reverse();""")

# E24 -- igChain retarget
rep('igchain',
"""function igChain(inS,inE){const z=agg(ZD.filter(inS)), cK=SCOV?'S':ZD.some(r=>r.cM!=null)?'M':'A', D=DATA.filter(inS), dr=sum_(D,r=>r.rep), dl=sum_(D,r=>r.ll), v=aggV(VAL.filter(inS)), e=aggE(EPI.filter(inE));
 return [['Zero-dose children reported, and covered',z['p'+cK],`${fmt(z['c'+cK]||0)} of ${fmt(z['rc'+cK]||0)} reported in ${CAMP[cK]}`,'#0f766e'],
  ['Recorded in IDIMS (linelist)',dr?dl/dr*100:null,`${fmt(dl)} of ${fmt(dr)} \u00b7 ${CAMP.S} \u00b7 ${new Set(D.map(r=>r.d)).size} districts`,'#6d28d9'],
  ['Validated as vaccinated',v.p,`${fmt(v.vy)} of ${fmt(v.n)} children checked`,'#15803d'],""",
"""function igChain(inS,inE){const nv=novAgg(novRows().filter(inS)), nd=novDigAgg(novDigRows().filter(inS)), v=aggV(VAL.filter(r=>inS(r)&&r.cp===IGNC())), e=aggE(EPI.filter(inE));
 return [['Zero-dose children reported, and covered',nv.p,`${fmt(nv.cov||0)} of ${fmt(nv.rc)} recorded in ${IGNC()}`,'#0f766e'],
  ['Recorded in IDIMS (linelist)',nd.rep?nd.ll/nd.rep*100:null,`${fmt(nd.ll)} of ${fmt(nd.rep)} \u00b7 ${IGNC()} \u00b7 ${nd.dists} districts`,'#6d28d9'],
  ['Validated as vaccinated',v.p,`${fmt(v.vy)} of ${fmt(v.n)} children checked in ${IGNC()}`,'#15803d'],""")

# E25 -- renderClosed campaign list
rep('renderclosed-mc',
"""function renderClosed(){ const S=closeStats(matchG), C=S.C, wd=S.wd||1, inE=gpInE(), mc=(MISM.camps||[]).slice().reverse();""",
"""function renderClosed(){ const S=closeStats(matchG), C=S.C, wd=S.wd||1, inE=gpInE(), mc=[IGNC()].concat(MISM.camps||[]).slice().reverse();""")

# E26 -- renderClosed still-missed series: append Nov
rep('renderclosed-stc',
""" const MS=misStats(matchG,'d'), stc=MS.camps.slice().reverse().map(c=>c.tg?c.st/c.tg*100:null);""",
""" const MS=misStats(matchG,'d'), stc=MS.camps.slice().reverse().map(c=>c.tg?c.st/c.tg*100:null), NG=gapStats(matchG,inE); if(NG.campN)stc.push(NG.stp);""")

# E27 -- renderClosed ZD covered map: add Nov
rep('renderclosed-zc',
""" const zz=agg(ZD.filter(matchG)), zc={[CQK(CAMP.A)]:zz.pA,[CQK(CAMP.M)]:zz.pM,[CQK(CAMP.S)]:zz.pS};""",
""" const zz=agg(ZD.filter(matchG)), zc={[CQK(CAMP.A)]:zz.pA,[CQK(CAMP.M)]:zz.pM,[CQK(CAMP.S)]:zz.pS,[CQK(IGNC())]:novAgg(novRows().filter(matchG)).p};""")

# E28 -- capIG prose
rep('capIG',
""" el('capIG').textContent=`Penta-3 uses the same EPI-MIS snapshot in every campaign (${GP_EPI_PERIOD}), not campaign-specific routine measurements. A UC below 90% cannot close; missing Penta-3, a target under 20 or coverage over 110% is incomplete evidence, not a pass. `+(SCOV?'Zero-dose coverage now includes '+CAMP.S+' (the covered count from that campaign\\'s own UC-wise zero-dose covered export, measured against its recorded counts; 323 UCs report more covered than recorded, 286 of them above 110%, and are held as Verify).':CAMP.S+' zero-dose coverage is not reported yet, so the latest campaign is judged without it.')+` "Closed" is a programme measure, not measured immunity.`;""",
""" const NVOV=novRows().filter(matchG).filter(r=>r.cN!=null&&r.rN&&r.cN>r.rN), NV110=NVOV.filter(r=>r.cN>r.rN*1.1).length;
 el('capIG').textContent=`Penta-3 uses the same EPI-MIS snapshot in every campaign (${GP_EPI_PERIOD}), not campaign-specific routine measurements. A UC below 90% cannot close; missing Penta-3, a target under 20 or coverage over 110% is incomplete evidence, not a pass. Zero-dose coverage now includes ${IGNC()} (the covered count from that round's own UC-wise covered export, measured against its recorded counts; ${fmt(NVOV.length)} UCs report more covered than recorded, ${NV110} of them above 110%, and are flagged for verification). "Closed" is a programme measure, not measured immunity.`;""")

# E29 -- commentary line about Nov household return stays; no change.

# E30 -- igbCollect label
rep('igb-mc', "mc:(MISM.camps||[])[0]||'',", "mc:IGNC(),")

# E31 -- deck slide 2 WHERE
rep('deck-where',
"""  const cols=[['WHERE','BE123C',p1(G.stp).replace('\u2013','\u2013')+' still missed',[`${n0(G.st)} children still missed after ${B.mc}`,`${fmt(G.T.P1.length)} Priority 1 UCs (big gap + polio risk), ${fmt(G.T.P2.length)} Priority 2`,`${n0(G.zu)} zero-dose children not yet covered`,`${n0(G.nr)} estimated Penta-1 gap \u00b7 ${n0(G.dd)} estimated Penta-1\u20133 dose gap`]],""",
"""  const cols=[['WHERE','BE123C',(G.campN?p1(G.stp):'\u2013')+' still missed',[G.campN?`${n0(G.st)} children still missed after ${B.mc} (${p1(G.stp)} of the UC target)`:`No ${B.mc} campaign rows in this area`,G.campN?`${n0(G.zu)} zero-dose children not yet covered`:'No zero-dose covered return in this area',`${fmt(G.T.P1.length)} Priority 1 UCs (big gap + polio risk), ${fmt(G.T.P2.length)} Priority 2`,`${n0(G.nr)} estimated Penta-1 gap \u00b7 ${n0(G.dd)} estimated Penta-1\u20133 dose gap`]],""")

# E32 -- deck slide 3 KPI guards
rep('deck-kpis',
"""  K.kpis(s,[{l:'Still missed',v:n0(G.st),s:p1(G.stp)+' of target \u00b7 '+B.mc,c:BR},{l:'ZD not covered',v:n0(G.zu),s:'reported, not covered in that campaign',c:'0F766E'},{l:'Penta-1 gap estimate',v:n0(G.nr),s:GP_EPI_PERIOD,c:'1D4ED8'},{l:'Penta-1\u20133 dose gap',v:n0(G.dd),s:'dose difference, not linked children',c:'1D4ED8'},{l:'Still refusing',v:n0(G.rf),s:'after catch-up',c:RED}],1.35);""",
"""  K.kpis(s,[{l:'Still missed',v:G.campN?n0(G.st):'\u2013',s:G.campN?p1(G.stp)+' of the UC target \u00b7 '+B.mc:'no campaign rows',c:BR},{l:'ZD not covered',v:G.campN?n0(G.zu):'\u2013',s:G.campN?'reported, not covered in '+B.mc:'no covered return',c:'0F766E'},{l:'Penta-1 gap estimate',v:n0(G.nr),s:GP_EPI_PERIOD,c:'1D4ED8'},{l:'Penta-1\u20133 dose gap',v:n0(G.dd),s:'dose difference, not linked children',c:'1D4ED8'},{l:'Still refusing',v:G.campN?n0(G.rf):'\u2013',s:'after catch-up',c:RED}],1.35);""")

# E33 -- deck slide 3 district table only campaign districts
rep('deck-d',
"""  const D=G.G.slice().sort((a,b)=>(b.st+b.zu)-(a.st+a.zu)).slice(0,10);""",
"""  const D=G.G.filter(g=>g.camp).sort((a,b)=>(b.st+b.zu)-(a.st+a.zu)).slice(0,10);""")

# E34 -- deck slide 3 table empty message
rep('deck-dempty',
"""  K.table(s,['District','Still missed','ZD not covered','Never Penta-1','No Penta-3','Refusing','Priority 1 UCs','Priority 2 UCs'],D.map(g=>[{t:g.k,b:true},fmt(g.st),fmt(g.zu),fmt(g.nr||0),fmt(g.dd||0),fmt(g.rf),{t:g.P1,b:true,c:g.P1?['FEE2E2','991B1B']:null},g.P2]),{x:0.5,y:2.9,w:12.3,colW:[2.4,1.4,1.5,1.5,1.4,1.3,1.4,1.4],rh:0.33,fs:10});""",
"""  K.table(s,['District','Still missed','ZD not covered','Never Penta-1','No Penta-3','Refusing','Priority 1 UCs','Priority 2 UCs'],D.map(g=>[{t:g.k,b:true},fmt(g.st),fmt(g.zu),fmt(g.nr||0),fmt(g.dd||0),fmt(g.rf),{t:g.P1,b:true,c:g.P1?['FEE2E2','991B1B']:null},g.P2]),{x:0.5,y:2.9,w:12.3,colW:[2.4,1.4,1.5,1.5,1.4,1.3,1.4,1.4],rh:0.33,fs:10,empty:'No SNID Nov 2026 campaign rows in this area.'});""")

# E35 -- deck slide 8 table height + note position (4 campaigns now)
rep('deck-t8',
"""  K.table(s,['Campaign','UCs meeting the rule','UCs assessed'],CS.per.map(x=>[{t:x.l,b:true},{t:p1(x.p),b:true},fmt(x.n)]),{x:0.5,y:1.35,w:5.6,colW:[2.2,1.9,1.5],rh:0.36,fs:10});
  K.note(s,'Each campaign covers different UCs (SNIDs are partial), so compare with care.',{x:0.5,y:2.95,w:5.6,h:0.3,fs:9});""",
"""  K.table(s,['Campaign','UCs meeting the rule','UCs assessed'],CS.per.map(x=>[{t:x.l,b:true},{t:p1(x.p),b:true},fmt(x.n)]),{x:0.5,y:1.35,w:5.6,colW:[2.2,1.9,1.5],rh:0.3,fs:10});
  K.note(s,'Each campaign covers different UCs (SNIDs are partial), so compare with care.',{x:0.5,y:3.0,w:5.6,h:0.3,fs:9});""")

# E36 -- deck slide 8 still-missed bullet: UC target, not the day-4 admin read
rep('deck-b8',
"""  const X=B.X; K.bullets(s,[`Still missed after catch-up (latest): ${p1(X.stp)} of target`,`LQAS lots passed: ${p1(X.lqp)}`,`ICM recall coverage: ${p1(X.rec)}`],{x:0.5,y:3.4,w:5.6,h:2,fs:12});""",
"""  const X=B.X; K.bullets(s,[`Still missed after ${B.mc}: ${G.campN?p1(G.stp):'\u2013'} of the UC target`,`LQAS lots passed: ${p1(X.lqp)}`,`ICM recall coverage: ${p1(X.rec)}`],{x:0.5,y:3.4,w:5.6,h:2,fs:12});""")

# E37 -- deck slide 11 limits
rep('deck-limits',
"""   `Limits: target/dose estimates, not linked children. Routine snapshot (${GP_EPI_PERIOD}) is reused across campaigns, not historical routine measurements. UC AFP risk: ${AMETA.asof} snapshot. Only 3 campaigns; SNIDs are partial. September ZD follow-up is unreported. "Closed" is a programme measure, not measured immunity.`],{x:0.5,y:1.35,w:12.3,h:5.5,fs:13});}""",
"""   `Limits: target/dose estimates, not linked children. Routine snapshot (${GP_EPI_PERIOD}) is reused across campaigns, not historical routine measurements. UC AFP risk: ${AMETA.asof} snapshot. Four campaigns; SNIDs are partial. Nov: still missed is the 11-Nov UC summary, covered the 10-Dec export; linelist ${novDigAgg().n} UCs/${novDigAgg().dists} districts, validation ${novValAgg()?novValAgg().u+' UCs/'+novValAgg().dists+' districts':'none'}. "Closed" is a programme measure, not measured immunity.`],{x:0.5,y:1.35,w:12.3,h:5.5,fs:13});}""")

open(P + '.bak', 'wb').write(raw)
open(P, 'wb').write(s.encode('utf-8'))
print('WROTE', len(s), 'chars')
