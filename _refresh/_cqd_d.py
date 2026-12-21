# -*- coding: utf-8 -*-
r"""Stage D - put NID DEC-2026 into the comparison section as a real round.

Owner instruction: "Kindly also check the comparison section and add NID DEC-2026 campaign in it".

Diagnosis: the picker already listed NID Dec-2026, but only through the campaign-history row set that the
runtime push adds with an empty UC list, so the round reached the pane through the IDIMS advance slot
alone - zero-dose reported, no target, no vaccinated. It read as an empty coverage column. No concluded
UC-grain coverage export exists for that round (the 20-Dec close-out is district grain, the 17-Dec
control-room file is daily), so the round now enters at district grain from NDCOV, names its own target
basis, and is kept out of the UC focus ranking, the tehsil filter and the UC filter. The default picker
stays M26/S26/N26, so nothing changes until the owner selects the round.

Every caption written here derives its figures from the payloads it names; nothing is typed.

Anchors and replacements are written verbatim with {DOT}/{DIV}/{EMD}/{END}/{BS} tokens, because the
installed source mixes real non-ASCII characters with \uXXXX escape text, and splicing Python strings
around them silently deletes the JavaScript '+' operators.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import run  # noqa: E402

NL = chr(13) + chr(10)
TOK = {'{DOT}': chr(183), '{DIV}': chr(247), '{EMD}': chr(8212), '{END}': chr(8211),
       '{LQ}': chr(8220), '{RQ}': chr(8221), '{ARR}': chr(8594), '{BS}': chr(92)}
E = []
NOGUARD = set()


def t(x):
    for k, v in TOK.items():
        x = x.replace(k, v)
    for k in TOK:
        assert k not in x, 'stage D: unresolved token %s' % k
    return x


def ed(label, old, new, cnt=1):
    E.append({'label': label, 'old': t(old), 'new': t(new), 'cnt': cnt, 'guard': label not in NOGUARD})


# ---------- D1: one place that says what each round's target actually is ----------
ed('C3BAS',
   "zb:['t-mod','ZDs rising']};" + NL + 'let _C3U=null;',
   "zb:['t-mod','ZDs rising']};" + NL +
   "const C3BAS={hh:'household target (EOC summary coverage report)',"
   "adm:'administrative target (EOC UC-wise summary)',"
   "hhd:'household planning target (EOC close-out read, district totals)',"
   "mp:'micro-plan target (campaign-history workbook)'};" + NL +
   'let _C3U=null;')

# ---------- D2: the round itself, and the basis tag on every hard-coded round ----------
ed('c3Cal D26 + N26',
   " add({id:'N26',l:'SNID Nov-26',sh:'SNID Nov-26',y:2026,m:11,t:'SNID',src:'nov',adv:42});",
   " add({id:'D26',l:'NID Dec-26 {BS}u00b7 district totals',sh:'NID Dec-26',y:2026,m:12,t:'NID',"
   "src:'dec',bas:'hhd',adv:null,ncv:'covered column filed by a few UCs only and written 0 everywhere else'});" + NL +
   " add({id:'N26',l:'SNID Nov-26',sh:'SNID Nov-26',y:2026,m:11,t:'SNID',src:'nov',bas:'adm',adv:42});")

for mk, mo, src, adv, bas, nm in [('S26', 9, 'mis', 41, 'hh', 'SNID Sept-26'),
                                  ('M26', 5, 'mis', 40, 'hh', 'SNID May-26'),
                                  ('A26', 4, 'mis', 39, 'hh', 'NID Apr-26')]:
    ed('c3Cal ' + mk,
       " add({id:'%s',l:'%s',sh:'%s',y:2026,m:%d,t:'%s',src:'%s',mk:'%s',adv:%d});"
       % (mk, nm, nm, mo, ('NID' if mk == 'A26' else 'SNID'), src, mk[0], adv),
       " add({id:'%s',l:'%s',sh:'%s',y:2026,m:%d,t:'%s',src:'%s',bas:'%s',mk:'%s',adv:%d});"
       % (mk, nm, nm, mo, ('NID' if mk == 'A26' else 'SNID'), src, bas, mk[0], adv))

# ---------- D3: the runtime campaign-history push must not list the same round twice ----------
ed('c3Cal chd skip',
   '  if(!c.m)continue; if(c.y===2026&&(c.m===4||c.m===5))continue;',
   "  if(!c.m)continue; if(c.y===2026&&((c.m===4||c.m===5)||(c.m===12&&c.t==='NID')))continue;")

ed('c3Cal chd bas',
   "  add({id:'H'+i,l:String(c.n).replace(/{BS}s+/g,' '),sh:sh,y:c.y,m:c.m,t:c.t,src:'chd',ci:i,adv:ai});",
   "  add({id:'H'+i,l:String(c.n).replace(/{BS}s+/g,' '),sh:sh,y:c.y,m:c.m,t:c.t,"
   "src:'chd',bas:'mp',ci:i,adv:ai});")

# ---------- D4: a district total is not a UC, so it answers the filters differently ----------
ed('c3In agg',
   'function c3In(r){ if(r.t)return matchG(r);' + NL +
   ' if(!dvOK(r.dv)||!dOK(r.d))return false; if(!ucOK(r.c))return false;',
   'function c3In(r){ if(r.t)return matchG(r);' + NL +
   ' if(r.agg){ if(fTeh.value||UCSEL||fUC.value)return false;' + NL +
   '  if(!dvOK(r.dv)||!dOK(r.d))return false;' + NL +
   '  const qy=q.value.trim().toLowerCase(); if(!qy)return true;' + NL +
   "  return (r.u+' '+r.d).toLowerCase().indexOf(qy)>=0; }" + NL +
   ' if(!dvOK(r.dv)||!dOK(r.d))return false; if(!ucOK(r.c))return false;')

# ---------- D5: the district-grain rows, from the concluded close-out read ----------
NOVPUT = ("    put(String(o.c),{dv:o.dv,d:o.d,t:o.t,u:o.u},{tg:o.tg||0,vc:o.vac||0,"
          "st:(o.sna||0)+(o.srf||0)+(o.slo||0),rf:o.srf||0,lo:o.slo||0,na:o.sna||0}); });")
ed('c3View dec branch',
   NOVPUT + NL + '  }else{',
   NOVPUT + NL +
   "  }else if(E.src==='dec'){" + NL +
   '   /* No concluded UC-grain coverage export exists for this round, so it can only enter at district grain. */' + NL +
   "   const AU=(typeof ADV!=='undefined'&&ADV.u)||[],AD=(typeof ADV!=='undefined'&&ADV.ds)||[],zx={};" + NL +
   "   const dk=x=>String(x==null?'':x).toUpperCase().replace(/[^A-Z0-9]/g,'');" + NL +
   "   (((typeof NDZD!=='undefined'&&NDZD.r)||[])).forEach(a=>{ const un=AU[a[0]]; if(!un)return;" + NL +
   "    const k='~@'+dk(AD[un[0]]),o=zx[k]||{rep:0}; o.rep+=a[1]||0; zx[k]=o; });" + NL +
   '   (((typeof NDCOV!==' + "'undefined'" + '&&NDCOV.d)||[])).forEach(a=>{ if(!a[0])return;' + NL +
   "    const k='~@'+dk(a[0]),z=zx[k],r=base(k,{dv:a[1]||'',d:a[0],t:'',u:a[0]+' (district total)'});" + NL +
   '    r.agg=1;' + NL +
   '    r.x[i]={tg:a[2]||0,vc:a[4]||0,st:null,rf:null,lo:null,na:null,' + NL +
   '     rep:z?z.rep:null,cov:null,ucs:a[9]||0}; });' + NL +
   '  }else{')

# ---------- D6: the latest-round slot and the focus cut stay on the UC-grain rows ----------
ed('iN excludes dec',
   ' const iN=ord[ord.length-1],rows=Object.values(R),cut=Math.ceil(rows.length*0.10);',
   " const ordC=ord.filter(i=>sel[i]&&sel[i].src!=='dec');" + NL +
   ' const iN=(ordC.length?ordC[ordC.length-1]:ord[ord.length-1]),rows=Object.values(R);')

ed('focus cut on UC rows',
   ' const sr=rows.slice().sort((a,b)=>((b.w-a.w)||(((b.x[iN]||{}).st||0)-((a.x[iN]||{}).st||0))'
   '||(((b.x[iN]||{}).rep||0)-((a.x[iN]||{}).rep||0))));',
   ' const ucR=rows.filter(r=>!r.agg),cut=Math.ceil(ucR.length*0.10);' + NL +
   ' const sr=ucR.slice().sort((a,b)=>((b.w-a.w)||(((b.x[iN]||{}).st||0)-((a.x[iN]||{}).st||0))'
   '||(((b.x[iN]||{}).rep||0)-((a.x[iN]||{}).rep||0))));')

ed('agg skips flags',
   '  const L=r.x[iN]||{},f=[];',
   '  if(r.agg){ r.f=[]; r.w=0; return; }' + NL +
   '  const L=r.x[iN]||{},f=[];')

# ---------- D7: only rows that really carry a missed / refusing figure feed those sums ----------
ed('S init',
   ' const S=sel.map(()=>({n:0,tg:0,vc:0,st:0,rf:0,lo:0,na:0,rep:0,cov:0,cn:0,rn:0,zn:0}));' + NL +
   ' R0.forEach(r=>sel.forEach((E,i)=>{ const x=r.x[i]; if(!x)return; const s=S[i]; s.n++;' + NL +
   '  if(x.tg!=null){s.tg+=x.tg;s.vc+=x.vc||0;s.st+=x.st||0;s.rf+=x.rf||0;s.lo+=x.lo||0;s.na+=x.na||0;}',
   ' const S=sel.map(()=>({n:0,tg:0,vc:0,st:0,rf:0,lo:0,na:0,rep:0,cov:0,cn:0,rn:0,zn:0,stn:0,rfn:0,ucn:0}));' + NL +
   ' R0.forEach(r=>sel.forEach((E,i)=>{ const x=r.x[i]; if(!x)return; const s=S[i]; s.n++; s.ucn+=x.ucs||0;' + NL +
   '  if(x.tg!=null){s.tg+=x.tg;s.vc+=x.vc||0;s.lo+=x.lo||0;s.na+=x.na||0;}' + NL +
   '  if(x.st!=null){s.st+=x.st;s.stn++;} if(x.rf!=null){s.rf+=x.rf;s.rfn++;}')

# ---------- D8: the header count says what is in view, at which grain ----------
ed('c3Note',
   " const SRC={}; sel.forEach(E=>{SRC[E.src==='chd'?'chd':'eoc']=1;});" + NL +
   ' const mix=SRC.chd&&SRC.eoc;' + NL +
   " el('c3Note').textContent=fmt(R0.length)+' UCs {DOT} '+new Set(R0.map(r=>r.d)).size"
   "+' district'+(new Set(R0.map(r=>r.d)).size===1?'':'s')+' {DOT} '+(SRC.chd&&!SRC.eoc"
   "?'campaign-history workbook':'EOC summary report'+(SRC.chd?' + campaign-history workbook':''));",
   " const SRC={}; sel.forEach(E=>{ if(E.src==='dec'){SRC.dec=1;return;} SRC[E.src==='chd'?'chd':'eoc']=1; });" + NL +
   ' const mix=SRC.chd&&SRC.eoc;' + NL +
   " const iD=sel.findIndex(E=>E.src==='dec'),AG=R0.filter(r=>r.agg).length,NUCR=R0.length-AG;" + NL +
   " el('c3Note').textContent=fmt(NUCR)+' UCs'+(AG?' + '+fmt(AG)+' district totals':'')"
   "+' {DOT} '+new Set(R0.map(r=>r.d)).size+' district'+(new Set(R0.map(r=>r.d)).size===1?'':'s')"
   "+' {DOT} '+[SRC.eoc?'EOC summary report':null,SRC.chd?'campaign-history workbook':null,"
   "SRC.dec?'EOC district-total close-out read':null].filter(Boolean).join(' + ');")

# ---------- D9: the basis sentence is generated from the picker, not asserted about 2026 ----------
ed('c3Hint basis',
   " +(SRC.eoc&&SRC.chd?'Coverage is vaccinated {DIV} target: the 2026 rounds come from the EOC summary "
   "coverage report (household target), earlier rounds from the campaign-history workbook (micro-plan target), "
   "so a mixed selection compares percentages drawn from two target bases. ':"
   "SRC.chd?'Coverage is vaccinated {DIV} target from the campaign-history workbook, whose target is the "
   "micro-plan.':'Coverage is vaccinated {DIV} target from the EOC summary coverage report. ')",
   " +(function(){const fi=SIT_FI.filter(x=>R0.some(r=>r.agg&&r.d===x));" + NL +
   "  return 'Coverage is vaccinated {DIV} target, each round on its own basis: '" + NL +
   "   +sel.map(E=>E.sh+' = '+(C3BAS[E.bas]||C3BAS.mp)).join('; ')+'. '" + NL +
   "   +(new Set(sel.map(E=>E.bas||'mp')).size>1?'A mixed selection compares percentages drawn from "
   "different target bases, so the movement across the three is not a like-for-like change. ':'')" + NL +
   "   +(iD>=0?sel[iD].sh+' reaches this pane as district totals only ('+fmt(S[iD].n)+' districts behind '" +
   "+fmt(S[iD].ucn)+' UCs, EOC close-out read '+(typeof NDCOV!=='undefined'?NDCOV.read:'not embedded')" +
   "+'), because no concluded UC-grain coverage export exists for that round. ':'')" + NL +
   "   +(fi.length?'Its '+fi.join(' and ')+' rows run the extended-age 0{END}10 modality, so the "
   "vaccinated count is not children under five alone. ':'');})()")

ed('c3Hint tehsil',
   " +(fTeh.value&&SRC.chd?' <b>Tehsil filter:</b> campaign-history rounds carry no tehsil split, "
   "so those rows ignore the tehsil filter.':'');",
   " +(fTeh.value&&SRC.chd?' <b>Tehsil filter:</b> campaign-history rounds carry no tehsil split, "
   "so those rows ignore the tehsil filter.':'')" + NL +
   " +(fTeh.value&&iD>=0?' <b>Tehsil filter with '+sel[iD].sh+':</b> that round is filed at district grain "
   "only, so its district-total rows are hidden rather than split across a tehsil.':'');")

ed('c3Hint ranking',
   "the ranking is province-wide, so filters only change what is shown.'",
   "the ranking is province-wide, so filters only change what is shown. "
   "District-total rows take no focus points and are never inside that top 10%.'")

# ---------- D10: a round with no missed column shows nothing, not zero ----------
ed('c3k2',
   " el('c3k2').textContent=fN(S[iN].st);" + NL +
   " el('c3k2s').textContent=(S[iN].tg?pc(S[iN].st/S[iN].tg*100)+' of target {DOT} ':'')"
   "+fmt(S[iN].rf)+' still refusing {DOT} '+sel[iN].sh;",
   " el('c3k2').textContent=S[iN].stn?fN(S[iN].st):'{BS}u2013';" + NL +
   " el('c3k2s').textContent=S[iN].stn?((S[iN].tg?pc(S[iN].st/S[iN].tg*100)+' of target {DOT} ':'')" +
   "+fmt(S[iN].rf)+' still refusing {DOT} '+sel[iN].sh):sel[iN].sh+'" +
   " reports no still-missed or still-refusing column at district grain';")

# ---------- D11: each round says its own reason for a blank covered cell ----------
ed('noCvT + c3k4s',
   " const noCov=sel.filter((E,i)=>S[i].zn>0&&!S[i].cn).map(E=>E.sh);" + NL +
   " el('c3k4s').textContent='covered {DIV} reported in each campaign{BS}'s own advance report'" +
   "+(noCov.length?' {DOT} '+noCov.join(', ')+': covered not compiled yet':'');",
   " const noCov=sel.filter((E,i)=>S[i].zn>0&&!S[i].cn).map(E=>E.sh);" + NL +
   " const noCvT=sel.filter((E,i)=>S[i].zn>0&&!S[i].cn).map(E=>E.sh+': '+(E.ncv||'covered not compiled yet'));" + NL +
   " el('c3k4s').textContent='covered {DIV} reported in each campaign{BS}'s own advance report'" +
   "+(noCvT.length?' {DOT} '+noCvT.join(' {DOT} '):'');")

ed('c3g2 subtitle',
   "subtitle:{text:'Bars = children {DOT} line = covered %'+(noCov.length?' {DOT} '+noCov.join(', ')"
   "+' covered not compiled':'')},",
   "subtitle:{text:'Bars = children {DOT} line = covered %'+(noCvT.length?' {DOT} '+noCvT.join(' {DOT} '):'')},")

# ---------- D12: the denominators that counted district totals as UCs ----------
ed('c3k5s',
   " el('c3k5s').textContent='top 10% of KP UCs by focus score {DOT} of '+fmt(R0.length)+' UCs shown';",
   " el('c3k5s').textContent='top 10% of KP UCs by focus score {DOT} of '+fmt(NUCR)+' UCs shown'" +
   "+(AG?' (district-total rows excluded)':'');")

ed('cntC3',
   " el('cntC3').textContent=R0.length+' UCs';",
   " el('cntC3').textContent=(AG?fmt(NUCR)+' UCs + '+fmt(AG)+' district totals':R0.length+' UCs');")

ed('c3Tot u cell',
   " const c3Tot={cell:{u:esc(fmt(R0.length)+' UCs'),c:'',d:esc('Total {BS}u2014 '+pptScope()),t:'',cr:''}};",
   " const c3Tot={cell:{u:esc(AG?fmt(NUCR)+' UCs + '+fmt(AG)+' district totals':fmt(R0.length)+' UCs')," +
   "c:'',d:esc('Total {BS}u2014 '+pptScope()),t:'',cr:''}};")

ed('c3Tot st cell',
   " c3Tot.cell['st'+iN]=S[iN].st==null?'{BS}u2013':fN(S[iN].st);",
   " c3Tot.cell['st'+iN]=S[iN].stn?fN(S[iN].st):'{BS}u2013';")

ed('c3Tot rf cell',
   " c3Tot.cell['rf'+iN]=S[iN].rf==null?'{BS}u2013':fN(S[iN].rf);",
   " c3Tot.cell['rf'+iN]=S[iN].rfn?fN(S[iN].rf):'{BS}u2013';")

# ---------- D13: the long table footnote named a fixed set of sources; it now follows the picker ----------
ed('c3c5 basis',
   "target (EOC summary report for the 2026 rounds; campaign-history workbook, micro-plan target, "
   "for earlier rounds). ZD cov %",
   "target, each round on its own basis ('+sel.map(E=>E.sh+' = '+(C3BAS[E.bas]||C3BAS.mp)).join('; ')+'). ZD cov %")

ed('c3c5 district totals',
   "never averaged; the focus cell counts the priority UCs shown.';",
   "never averaged; the focus cell counts the priority UCs shown. District-total rows, when a round is "
   "selected at that grain, are summed the same way but take no focus points and are never split by "
   "tehsil or UC; a blank covered cell carries its own reason in the caption above.';")

# ---------- D14: the deck reads its own provenance instead of typing it ----------
ed('c3Dk helper',
   'function c3DeckDate(){const d=new Date(),M=[\'Jan\',\'Feb\',\'Mar\',\'Apr\',\'May\',\'Jun\',' +
   "\'Jul\',\'Aug\',\'Sep\',\'Oct\',\'Nov\',\'Dec\'];" + NL +
   " return d.getDate()+'-'+M[d.getMonth()]+'-'+d.getFullYear();}",
   'function c3DeckDate(){const d=new Date(),M=[\'Jan\',\'Feb\',\'Mar\',\'Apr\',\'May\',\'Jun\',' +
   "\'Jul\',\'Aug\',\'Sep\',\'Oct\',\'Nov\',\'Dec\'];" + NL +
   " return d.getDate()+'-'+M[d.getMonth()]+'-'+d.getFullYear();}" + NL +
   "function c3Dk(s){const x=String(s==null?'':s),p=x.split('-');" + NL +
   " if(p.length!==3||!/{BS}d{4}-{BS}d{1,2}-{BS}d{1,2}$/.test(x))return x;" + NL +
   " const M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];" +
   " return (+p[2])+'-'+M[+p[1]-1]+'-'+p[0];}" + NL +
   "function c3IcmMeta(){const I=(typeof ICMDN!=='undefined'&&ICMDN)||null;" + NL +
   " return I&&typeof cqMeta==='function'&&I.camp?cqMeta(I.camp)||null:null;}")

ed('deck locals',
   ' const ID=c3Icm(), IT=ID.tot||{};',
   ' const ID=c3Icm(), IT=ID.tot||{};' + NL +
   ' const IM=(typeof ICMDN!==\'undefined\'&&ICMDN)||{u:[]}, IMM=c3IcmMeta();')

ed('deck slide 1 icm line',
   "  s.addText('HH coverage = household target; overall coverage = administrative target. "
   "ICM recall as of 09-Dec-2026, after the round closed (complete round, all 996 UCs reporting).',",
   "  s.addText('HH coverage = household target; overall coverage = administrative target. "
   "ICM recall as of '+(c3Dk(IM.asof)||'{BS}u2013')" +
   "+(IMM&&IMM.closed?', after the round closed on '+c3Dk(IMM.closed):'')+" +
   "' ('+n0((IM.u||[]).length)+' district-UC rows reported).',")

# ---------- D15: the deck's comparison table must say which target each row stands on ----------
ed('deck CMP',
   ' const CMP=SEL.map((E,i)=>{let tg=0,vc=0,n=0;ROW.forEach(r=>{const x=r.x[i];if(!x)return;' +
   'if(x.tg){tg+=x.tg;vc+=x.vc||0;n++;}});' + NL +
   '  return {l:E.l,sh:E.sh,y:E.y,m:E.m,t:E.t,src:E.src,tg,vc,n,pct:tg?vc/tg*100:null};})',
   ' const CMP=SEL.map((E,i)=>{let tg=0,vc=0,n=0,uc=0;ROW.forEach(r=>{const x=r.x[i];if(!x)return;' +
   'if(x.tg){tg+=x.tg;vc+=x.vc||0;if(!r.agg)n++;}uc+=x.ucs||0;});' + NL +
   "  return {l:E.l,sh:E.sh,y:E.y,m:E.m,t:E.t,src:E.src,bas:E.bas||'mp',tg,vc,n,uc," +
   'pct:tg?vc/tg*100:null};})')

ed('deck slide 3 kpi',
   "   {l:'Latest coverage',v:p1(last.pct),s:last.l},{l:'Nov HH coverage',v:p1(T.pct),"
   "s:'household target 4,183,183'}," + NL +
   "   {l:'Nov overall',v:p1(OV.pct),s:'administrative target 4,808,167'}],1.35);",
   "   {l:'Latest coverage',v:p1(last.pct),s:last.l},{l:'Nov HH coverage',v:p1(T.pct),"
   "s:'household target '+n0(T.tgt)}," + NL +
   "   {l:'Nov overall',v:p1(OV.pct),s:'administrative target '+n0(OV.tg)}],1.35);")

ed('deck slide 3 title',
   " {const s=base('Coverage {EMD} Nov 2026 final and the two prior rounds',"
   "'Each round on its own reported target; household and administrative bases are not mixed');",
   " {const s=base('Coverage {EMD} '+CMP.map(c=>c.sh||c.l).join(' {DOT} '),"
   "'Each round on its own reported target; the basis is named per row, so bases are never averaged');")

ed('deck slide 3 table',
   "   CMP.map(c=>[c.l,'administrative',n0(c.tg),n0(c.vc),{t:p1(c.pct),c:rag(c.pct),b:true},n0(c.n||null)]),",
   "   CMP.map(c=>[c.l,({hh:'household',adm:'administrative',hhd:'household, districts',mp:'micro-plan'})" +
   "[c.bas]||'administrative',n0(c.tg),n0(c.vc),{t:p1(c.pct),c:rag(c.pct),b:true},n0(c.uc||c.n||null)]),")

ed('deck slide 3 note',
   "  note(s,'Nov 2026 final: 4,071,582 vaccinated against a household target of 4,183,183 (97.33%) "
   "and 4,696,957 against the administrative target of 4,808,167 ('+p1(OV.pct)+'). '+" + NL +
   "   'Earlier rounds in this table use the administrative target only; their household target is not "
   "published in the same series.',",
   "  note(s,'Nov 2026 final: '+n0(T.vac)+' vaccinated against a household target of '+n0(T.tgt)+" +
   "' ('+p1(T.pct)+') and '+n0(OV.vc)+' against the administrative target of '+n0(OV.tg)+' ('" +
   "+p1(OV.pct)+'). '+" + NL +
   "   'Target basis per row: '+CMP.map(c=>(c.sh||c.l)+' = '+(C3BAS[c.bas]||C3BAS.mp)).join(' {DOT} ')+'. '+" + NL +
   "   +(function(){const d=CMP.filter(c=>c.src==='dec');return d.length?('The district-total row set is "
   "summed from '+(typeof NDCOV!=='undefined'?NDCOV.d.length:0)+' EOC close-out district rows read '" +
   "+(typeof NDCOV!=='undefined'?NDCOV.read:'not embedded')+', because no concluded UC-grain coverage "
   "export exists for that round; every other row is summed from UC rows. '):'';})(),")

# ---------- D16: the ICM deck note contradicted slide 1; derive it from the registered close date ------
ed('deck icm note',
   "   'District figures are as of '+(ID.asof||'2026-11-04')+'; the cluster forms were read while the round "
   "was still running, so recall is a mid-round reading.',{x:0.5,y:6.35,w:12.3,fs:10});}",
   "   'District figures are as of '+(c3Dk(ID.asof)||'{BS}u2013')+'; '+(IMM&&IMM.closed?" + NL +
   "    'the round closed '+c3Dk(IMM.closed)+' and the complete-round form 11 cluster export was read '" +
   "+c3Dk(IM.asof)+', so recall is a post-close reading':" + NL +
   "    'the round close date is not registered, so the cluster forms are read as filed')+'" +
   "',{x:0.5,y:6.35,w:12.3,fs:10});}")

# ---------- D17: the overview caption asserted a decomposition the Dec export does not carry ----------
ed('AR carries slo',
   'na:a.na,ref:a.ref,missed:a.missed,mobile:a.mobile,waste:a.waste};}).sort((a,b)=>(b.cov||0)-(a.cov||0));',
   'na:a.na,ref:a.ref,missed:a.missed,slo:a.slo,mobile:a.mobile,waste:a.waste};}).sort((a,b)=>(b.cov||0)-(a.cov||0));')

ed('capAdmO still missed',
   "Still missed is the export{BS}u2019s own total (still NA, still refusing and still left over). "
   "Coverage is shown unbanded",
   "'+(function(){const tM=AR.reduce((a,x)=>a+(x.missed||0),0),sM=AR.reduce((a,x)=>a+(x.na||0)+(x.ref||0)" +
   "+(x.slo||0),0);return Math.abs(tM-sM)<=2?('Still missed is the export{BS}u2019s own total "
   "(still NA, still refusing and still left over).'):('Still NA, still refusing and still missed are three "
   "separate columns of the same read that do not add up to one another: in this scope they sum to '+fmt(sM)+', "
   "against '+fmt(tM)+' still missed, so each is reported as filed rather than as a component of the other.');" +
   "})()+' Coverage is shown unbanded")


def main(s):
    for e in E:
        n = s.count(e['old'])
        assert n == e['cnt'], '%s: anchor found %d times, expected %d' % (e['label'], n, e['cnt'])
        if e['guard']:
            assert e['new'] not in s, e['label'] + ': the replacement already exists'
        s = s.replace(e['old'], e['new'])
    print('[d] %d edits applied' % len(E))
    return s


if __name__ == '__main__':
    run('d-compare', main)
