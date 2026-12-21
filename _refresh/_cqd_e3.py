# -*- coding: utf-8 -*-
r"""Stage E3 - the last-three-campaigns deck states what its own payloads say.

Owner instruction: "check the overall data for SNID NOV and NID DEC-2026 in this section as campaigns are
concluded now". Stages D/E added NID Dec-26 to the comparison and re-based the deck's dates. This stage
fixes what recomputation against the embedded payloads proved wrong, and removes the hand-typed figures
that would silently go stale on the next refresh:

  DEFECT  slide 11 titles household-cluster recall at 89.0%; ICMDN.tot is 206,545 / 229,416 = 90.03%.
  DEFECT  action 7 says LQAS and ICM recall are "both under the 90% line"; recall is at 90.03%.
  DEFECT  sources row "Nov coverage, missed chain" credits the 11-Nov 16:01 UC-wise portal table, but every
          figure on slides 4-7 comes from NOVF, the 11-Dec district-grain concluded close-out read.
  DEFECT  sources row "Routine EPI" says Oct-2026 while slide 16 computes Nov-2026 (EMETA.last_full).
  DEFECT  sources row "Triggers" says 30-Nov-2026; TRIG.asof is 20-Dec-2026, and slide 18 prints the raw ISO.
  FIX     slide 8's "Reading date" KPI printed NOCD.asof (the 16-Dec payload rebuild) over November-round
          figures; the round's own export read (NOCD.camps["SNID Nov 2026"].asof) is 11-Nov-2026.

Everything else below keeps the displayed value and takes it from the payload instead of the keyboard.
Anchors use {DOT}/{DIV}/{EMD}/{END}/{ARR}/{LQ}/{RQ} tokens because the installed source mixes real
non-ASCII characters with escape text; this deck block uses the real characters.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import run  # noqa: E402

NL = chr(13) + chr(10)
TOK = {'{DOT}': chr(183), '{DIV}': chr(247), '{EMD}': chr(8212), '{END}': chr(8211),
       '{LQ}': chr(8220), '{RQ}': chr(8221), '{ARR}': chr(8594)}
E = []


def t(x):
    for k, v in TOK.items():
        x = x.replace(k, v)
    for k in TOK:
        assert k not in x, 'stage E3: unresolved token %s' % k
    return x


def ed(label, old, new):
    E.append({'label': label, 'old': t(old), 'new': t(new)})


# ---------- 1. two percent helpers the deck lacks (2 dp, integer) ----------
ed('deck pv2/pi helpers',
   "const p1=v=>v==null?'{END}':(Math.round(v*10)/10).toFixed(1)+'%', n0=v=>v==null?'{END}':fmt(Math.round(v));",
   "const p1=v=>v==null?'{END}':(Math.round(v*10)/10).toFixed(1)+'%', n0=v=>v==null?'{END}':fmt(Math.round(v))," + NL +
   "  pv2=v=>v==null?'{END}':(Math.round(v*100)/100).toFixed(2)+'%', pi=v=>v==null?'{END}':Math.round(v)+'%';")

# ---------- 2. vintage locals the sources table and slide 16 share ----------
ed('deck extra vintage locals',
   "       UCRD=c3UcRead(), NRD=new Set(NR.map(r=>r.d||'')).size;",
   "       UCRD=c3UcRead(), NRD=new Set(NR.map(r=>r.d||'')).size," + NL +
   "       NZD=(typeof NOVZD!=='undefined'&&NOVZD)||{}, DN=(typeof DNOV!=='undefined'&&DNOV)||{};")

# ---------- 3. the EPI month is one choice, not three ----------
ed('deck EPI month local',
   " const EA=(typeof EPIM!=='undefined'&&typeof aggE==='function')?aggE(EPIM.filter(r=>r.mo==='2026-11')):{};",
   " const EMM=((typeof EMETA!=='undefined'&&EMETA.months)||[]).filter(m=>m&&!m.pt)," + NL +
   "      EML=EMM.length?EMM[EMM.length-1]:null, EMO=EML?EML.mo:null;" + NL +
   " const EPR=(typeof EPIM!=='undefined'?EPIM:[]).filter(r=>r.mo===EMO);" + NL +
   " const EA=(typeof aggE==='function'&&EPR.length)?(aggE(EPR)||{}):{};")
for lab, old, new in [
    ('epi slide title', "'Routine EPI {EMD} antigen coverage, Nov 2026'",
     "'Routine EPI {EMD} antigen coverage, '+(EML?EML.l:'{END}')"),
    ('epi kpi sub', "s:'all antigens, Nov 2026'", "s:'all antigens, '+(EML?EML.l:'{END}')"),
    ('epi bars title', "title:'Coverage % by antigen {EMD} Nov 2026'",
     "title:'Coverage % by antigen {EMD} '+(EML?EML.l:'{END}')")]:
    ed(lab, old, new)

# ---------- 4. cover and slide 4 ----------
ed('cover scope line',
   "s.addText('Khyber Pakhtunkhwa {DOT} 27 districts {DOT} 996 UCs',",
   "s.addText('Khyber Pakhtunkhwa {DOT} '+n0(NRD)+' districts {DOT} '+n0(T.ucs)+' UCs',")
ed('province coverage note',
   "'Province: 4,071,582 of 4,183,183 (97.33%), 162,874 still missed.'",
   "'Province: '+n0(T.vac)+' of '+n0(T.tgt)+' ('+pv2(T.pct)+'), '+n0(T.stl)+' still missed.'")

# ---------- 5. the missed-children chain ----------
ed('slide5 recorded title',
   "base('Recorded missed children {EMD} 674,839 (Nov 2026)'",
   "base('Recorded missed children {EMD} '+n0(rec)+' (Nov 2026)'")
ed('slide6 covered title',
   "base('Covered missed children {EMD} 580,425 recovered (86.0%)'",
   "base('Covered missed children {EMD} '+n0(covd)+' recovered ('+p1(rec?covd/rec*100:null)+')'")
ed('slide6 recovered bullet',
   "'86.0% of recorded misses were recovered {EMD} the remaining 94,414 are still missed and added",
   "p1(rec?covd/rec*100:null)+' of recorded misses were recovered {EMD} the remaining '+n0(rec-covd)+' are still missed and added")
ed('slide7 still-missed title',
   "base('Still missed children {EMD} 162,874 (3.89% of target)'",
   "base('Still missed children {EMD} '+n0(stillTot)+' ('+pv2(T.stp)+' of target)'")
ed('slide7 mix bullet',
   "'Still missed = 72,897 \"not available\" + 21,517 refusals not recovered, plus 68,460 left over from earlier rounds.'",
   "'Still missed = '+n0(T.sna)+' \"not available\" + '+n0(T.srf)+' refusals not recovered, plus '+n0(T.slo)+' left over from earlier rounds.'")
ed('slide7 trace bullet',
   "'This is the number to trace UC by UC: 3.89% of the household target,",
   "'This is the number to trace UC by UC: '+pv2(T.stp)+' of the household target,")

# ---------- 6. ICM team monitoring ----------
ed('slide8 title',
   "base('ICM team monitoring {EMD} 80,412 team checks','23 checklist indicators from IDIMS team-monitoring form, November round')",
   "base('ICM team monitoring {EMD} '+n0(NC&&NC.n?NC.n.tv:null)+' team checks',(NC&&NC.ti||[]).length+' checklist indicators from IDIMS team-monitoring form, November round')")
ed('slide8 team lookups',
   "const ti=(NC&&NC.ti)||[], low=ti.filter(a=>a[1]<90), w1=ti.slice(0,12), w2=ti.slice(12);",
   "const ti=(NC&&NC.ti)||[], low=ti.filter(a=>a[1]<90), w1=ti.slice(0,12), w2=ti.slice(12);" + NL +
   "  const tgv=n=>{const x=ti.filter(a=>a[0]===n)[0];return x?Math.round(x[1]):null;}," + NL +
   "   tmin=(function(){const q=ti.filter(a=>['Vitamin-A','Female','CC lid & seal','CC no water'].indexOf(a[0])<0).map(a=>a[1]);" + NL +
   "     return q.length?Math.round(Math.min.apply(null,q)):null;})();")
ed('slide8 reading date kpi',
   "{l:'Reading date',v:NS.slice(8,10)+'-'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+NS.slice(5,7)-1]+'-'+NS.slice(0,4),s:'IDIMS exports'}",
   "{l:'Reading date',v:(NC&&NC.asof)?NC.asof:c3Dk(NS),s:'IDIMS exports'}")
ed('slide8 note',
   "'Vitamin-A at 3% is a recording gap, not true coverage {EMD} the same near-zero appears on the fixed-site and carrier forms. Everything else at or above 96% except female team members (76%), carrier lid and seal (88%) and water in the carrier (88%).'",
   "'Vitamin-A at '+pi(tgv('Vitamin-A'))+' is a recording gap, not true coverage {EMD} the same near-zero appears on the fixed-site and carrier forms. Everything else at or above '+pi(tmin)+' except female team members ('+pi(tgv('Female'))+'), carrier lid and seal ('+pi(tgv('CC lid & seal'))+') and water in the carrier ('+pi(tgv('CC no water'))+').'")

# ---------- 7. ICM fixed sites ----------
ed('slide9 title',
   "base('ICM fixed-site monitoring {EMD} 3,969 sites','16 indicators from the fixed-site checklist, November round')",
   "base('ICM fixed-site monitoring {EMD} '+n0(NC&&NC.n?NC.n.fx:null)+' sites',(NC&&NC.fi||[]).length+' indicators from the fixed-site checklist, November round')")
ed('slide9 fixed lookups',
   "const fi=(NC&&NC.fi)||[], low=fi.filter(a=>a[1]<90);",
   "const fi=(NC&&NC.fi)||[], low=fi.filter(a=>a[1]<90);" + NL +
   "  const fgv=n=>{const x=fi.filter(a=>a[0]===n)[0];return x?Math.round(x[1]):null;}," + NL +
   "   fwn=fi.filter(a=>a[0]!=='Vitamin-A').sort((a,b)=>a[1]-b[1])[0]||null," + NL +
   "   fst=fi.filter(a=>/Stock/.test(a[0])).map(a=>a[1]).sort((a,b)=>a-b);" + NL +
   "  const fsk=fst.length?(fst.length>1&&fst[0]!==fst[fst.length-1]?fst[0]+'{END}'+fst[fst.length-1]:fst[0])+'%':'{END}';")
ed('slide9 lowest gap kpi',
   "{l:'Lowest true gap',v:'84%',s:'stock leftover register'}",
   "{l:'Lowest true gap',v:fwn?pi(fwn[1]):'{END}',s:fwn?String(fwn[0]).toLowerCase():'no fixed-site records'}")
ed('slide9 checks bullet',
   "'Fixed sites are EPI centres and outreach points; 3,969 checks is the largest fixed-site sample in the round.'",
   "'Fixed sites are EPI centres and outreach points; '+n0(NC&&NC.n?NC.n.fx:null)+' checks is the largest fixed-site sample in the round.'")
ed('slide9 stock bullet',
   "'Cold chain, VVM, labels and recapping are at 100%; the gaps sit in stock records (84{END}85%) and vaccination given at the site (85%).'",
   "'Cold chain, VVM, labels and recapping are at 100%; the gaps sit in stock records ('+fsk+') and vaccination given at the site ('+pi(fgv('RI given'))+').'")
ed('slide9 epi-centre bullet',
   "'Only 88% of checked fixed sites are inside an EPI centre {EMD} the rest are ad-hoc points that are harder to supervise and resupply.'",
   "'Only '+pi(fgv('Fixed site in EPI centre'))+' of checked fixed sites are inside an EPI centre {EMD} the rest are ad-hoc points that are harder to supervise and resupply.'")

# ---------- 8. supervisor + transit ----------
ed('slide10 transit lookups',
   "const si=(NC&&NC.si)||[], sc=(NC&&NC.sc)||[], tx=(NC&&NC.tx)||[];",
   "const si=(NC&&NC.si)||[], sc=(NC&&NC.sc)||[], tx=(NC&&NC.tx)||[];" + NL +
   "  const xgv=n=>{const x=tx.filter(a=>a[0]===n)[0];return x?Math.round(x[1]):null;};")
ed('slide10 transit note',
   "'Transit teams carry less equipment than fixed teams: only 19% have a carrier for each team member, 41% a marker each and 21% a tally sheet each. Posters (59%), team ID badges (74%) and security support (33% present, 16% helping) are the other weak points.'",
   "'Transit teams carry less equipment than fixed teams: only '+pi(xgv('Each team vaccine carrier'))+' have a carrier for each team member, '+pi(xgv('Each team marker'))+' a marker each and '+pi(xgv('Each team tally sheet'))+' a tally sheet each. Posters ('+pi(xgv('Posters/banners'))+'), team ID badges ('+pi(xgv('Team ID badges'))+') and security support ('+pi(xgv('Security present'))+' present, '+pi(xgv('Security helping'))+' helping) are the other weak points.'")

# ---------- 9. DEFECT: household-cluster recall title ----------
ed('slide11 recall title',
   "base('ICM household-cluster monitoring {EMD} recall 89.0%'",
   "base('ICM household-cluster monitoring {EMD} recall '+p1(IT.rc?IT.rv/IT.rc*100:null)")

# ---------- 10. surveillance ----------
ed('slide15 onset kpi',
   "s:'onset 01-Jan to 28-Oct'",
   "s:'onset 01-Jan to '+((typeof AFPD!=='undefined'&&AFPD.onset)?c3Dk(APFD.onset):'not embedded')")
ed('slide15 benchmark bullet',
   "'Only investigation within 48 hours ('+p1(i48P)+') clears the 90% benchmark; stool adequacy '+p1(adP)+' and notification within 7 days '+p1(n7P)+' both sit below it.'",
   "(function(){const A=[['investigation within 48 hours',i48P],['stool adequacy',adP],['notification within 7 days',n7P]]," + NL +
   "    ok=A.filter(x=>x[1]!=null&&x[1]>=90),no=A.filter(x=>!(x[1]!=null&&x[1]>=90));" + NL +
   "   return (ok.length?(ok.length===1?'Only ':'')+ok.map(x=>x[0]+' ('+p1(x[1])+')').join(' and ')+(ok.length===1?' clears':' clear')+' the 90% benchmark'" + NL +
   "     :'No timeliness measure reaches the 90% benchmark')" + NL +
   "     +(no.length?'; '+no.map(x=>x[0]+' '+p1(x[1])).join(' and ')+' '+(no.length===1?'sits':'sit')+' below it':'')+'.';})()")
ed('slide15 zero-dose bullet',
   "'Ninety-one AFP cases were zero-dose {EMD} the surveillance system keeps finding",
   "n0(AF.zd)+' AFP cases were zero-dose {EMD} the surveillance system keeps finding")

# ---------- 11. zero dose ----------
ed('slide17 zd bullet',
   "'43,484 children were recorded with no OPV dose in the November round {EMD} 1.04% of the household target.'",
   "n0(T.zd)+' children were recorded with no OPV dose in the November round {EMD} '+pv2(T.tgt?T.zd/T.tgt*100:null)+' of the household target.'")
ed('slide17 digreturn clause',
   "'; separately, the IDIMS comparison return of 01-Dec-2026 covers '",
   "'; separately, the IDIMS comparison return of '+(DN.asof||'{END}')+' covers '")
ed('slide17 afp clause',
   "'Zero-dose children found by AFP surveillance (91 cases in 2026) are the same population;",
   "'Zero-dose children found by AFP surveillance ('+n0(AF.zd)+' cases in 2026) are the same population;")

# ---------- 12. triggers ----------
ed('slide18 trigger date',
   "'Control-room trigger feedback as of '+TRIG.asof+', each table on its own round'",
   "'Control-room trigger feedback as of '+c3Dk(TRIG.asof)+', each table on its own round'")

# ---------- 13. actions ----------
ed('action7 locals',
   "const dd=c3Icm().rows.filter(r=>r.rc>0).sort((a,b)=>(a.rv/a.rc)-(b.rv/b.rc)).slice(0,4).map(r=>r.d);",
   "const dd=c3Icm().rows.filter(r=>r.rc>0).sort((a,b)=>(a.rv/a.rc)-(b.rv/b.rc)).slice(0,4).map(r=>r.d);" + NL +
   "  const _lq=(LQ[0]||{}).pct,_rc=IT.rc?IT.rv/IT.rc*100:null," + NL +
   "   _und=[['LQAS',_lq],['ICM recall',_rc]].filter(x=>x[1]!=null&&x[1]<90).map(x=>x[0])," + NL +
   "   _met=[['LQAS',_lq],['ICM recall',_rc]].filter(x=>x[1]!=null&&x[1]>=90).map(x=>x[0]);")
ed('action1 claim',
   "'1. Re-visit the lowest-recall districts first: '+dd.join(', ')+' sit under 88% on household-cluster recall.'",
   "'1. Re-visit the lowest-recall districts first: '+dd.join(', ')+' are the four weakest household-cluster recall rates in the round.'")
ed('action4 leftover',
   "'4. Trace the 68,460 leftover children UC by UC;",
   "'4. Trace the '+n0(T.slo)+' leftover children UC by UC;")
ed('action7 floor',
   "'7. Keep the quality floor visible: LQAS '+p1((c3Lqas()[0]||{}).pct)+' of lots passed in the latest round and ICM recall '+p1(IT.rc?IT.rv/IT.rc*100:null)+' {EMD} both under the 90% line before the next round.'",
   "'7. Keep the quality floor visible: LQAS '+p1(_lq)+' of lots passed in the latest round and ICM recall '+p1(_rc)" + NL +
   "   +' {EMD} '+(_und.length?_und.join(' and ')+' under the 90% line':'both at or above the 90% line')" + NL +
   "   +(_met.length&&_und.length?', '+_met.join(' and ')+' at or above it':'')+' before the next round.'")


# ---------- 14. sources table ----------
SRC = [
    ('src nov coverage row',
     "['Nov coverage, missed chain','EOC portal Summary report, UC-wise, SNID Nov 2026','11-Nov-2026 16:01','UC {ARR} province'],",
     "['Nov coverage, missed chain','EOC portal summary coverage export, SNID Nov 2026, district-grain concluded close-out',c3Dk(NV.asof),'District {ARR} province'],"),
    ('src nov zero-dose row',
     "['Nov zero-dose covered','UC-wise summary coverage export, SNID Nov 2026','10-Dec-2026','UC'],",
     "['Nov zero-dose covered','EOC portal Summary Coverage export, SNID Nov 2026, district grain',c3Dk(NZD.asof)||'{END}','District'],"),
    ('src icm forms row',
     "'IDIMS forms 24, 12, 10 {EMD} NEOC aggregate exports','11-Nov-2026','District'],",
     "'IDIMS forms 24, 12, 10 {EMD} NEOC aggregate exports',(NC&&NC.asof)||'{END}','District'],"),
    ('src cluster row',
     "['ICM household clusters','IDIMS form 11, in-scope UCs','09-Dec-2026 03:39','UC {ARR} province'],",
     "['ICM household clusters','IDIMS form 11, in-scope UCs',c3Dk(IM.asof)||'{END}','UC {ARR} province'],"),
    ('src surveillance row',
     "['Surveillance','AFP.REC and AFPLAB.REC master database','04-Nov-2026','District / case'],",
     "['Surveillance','AFP.REC and AFPLAB.REC master database',((typeof AFPD!=='undefined'&&AFPD.asof)||'{END}'),'District / case'],"),
    ('src epi row',
     "['Routine EPI','EPI-MIS monthly exports','Oct-2026','District'],",
     "['Routine EPI','EPI-MIS monthly exports',EML?String(EML.l).replace(' ','-'):'{END}','District'],"),
    ('src digitization row',
     "['Zero-dose digitization','IDIMS comparison report, UC level (01-Dec-2026)','01-Dec-2026','UC {ARR} 9 districts'],",
     "['Zero-dose digitization','IDIMS comparison report, UC level ('+(DN.asof||'{END}')+')',DN.asof||'{END}','UC {ARR} '+n0(novDigAgg().dists)+' districts'],"),
    ('src live tracker row',
     "['Zero-dose linelist (live)','ZD Tracker dashboard, KP, SNID Nov 2026 view (26,478 reported; 24,078 digitized); aggregates only','14-Dec-2026','child {ARR} district'],",
     "['Zero-dose linelist (live)','ZD Tracker dashboard, KP, '+ZDLIVE.camp+' view ('+n0(ZDLIVE.rep)+' reported; '+n0((ZDLIVE.ll||0)+(ZDLIVE.pers||0))+' digitized); aggregates only',c3Dk(ZDLIVE.asof),'child {ARR} district'],"),
    ('src triggers row',
     "['Triggers','EOC Control Room Trigger Feedback','30-Nov-2026','UC']",
     "['Triggers','EOC Control Room Trigger Feedback',c3Dk(TRIG.asof),'UC']"),
]
for lab, o, n in SRC:
    ed(lab, o, n)


def main(s):
    bad = [(e['label'], s.count(e['old'])) for e in E if s.count(e['old']) != 1]
    if bad:
        raise SystemExit('stage E3 anchor problems: ' + ', '.join('%s=%d' % b for b in bad))
    for e in E:
        assert e['new'] not in s, 'stage E3: %s already applied' % e['label']
        s = s.replace(e['old'], e['new'])
    print('[e3] %d edits applied' % len(E))
    return s


if __name__ == '__main__':
    run('e3-deck-prose', main)
