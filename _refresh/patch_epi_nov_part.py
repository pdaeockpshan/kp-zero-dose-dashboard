"""Add November 2026 to the EPI section as a flagged in-progress month.

  python _refresh/patch_epi_nov_part.py --dry-run
  python _refresh/patch_epi_nov_part.py

Owner instruction 2026-12-01: "add it as a flagged partial month anyway". The 01-Dec-2026
portal exports carry 70 BCG / 72 Penta-1 doses province-wide, filed by Abbottabad (24/28)
and Orakzai (46/44) only; extract_epim_nov_part.py emits exactly those two districts. This
patch appends them to const EPIM, appends an EMETA month entry with `prog:true` and the
reporting counts, and threads `prog` through every EPI surface so the month is visible but
never reads as coverage:

  * picker option "Nov 2026 · in progress (2 of 37 districts)", amber banner under the
    month picker in all three panes, emnote/eNote text;
  * coverage tiles show doses-so-far instead of a %; dropout KPI cards show '-' because a
    dropout rate needs a complete month; district/in-view captions say volumes, not coverage;
  * neither the Antigen coverage table nor the All UCs table offers UC rows for it, the
    numbers table explains why, and the download card lists it switched off;
  * the field-monitoring pane shows '-' in the RCA/visit cards (no visits recorded), says
    so in its note, and the KP map does not treat the partial EPIM rows as month coverage.

EPIYTD/EPER, EPIUC, the year table and the download workbook are untouched: November is not
part of the Jan-Oct year-to-date total. Do NOT run `refresh.py run` for epm/epim before the
month compiles - the normal extract would rebuild 2026-11 as 37 districts with 35 zeros.

The month entry is `{"mo":"2026-11","l":"Nov 2026","pt":true,"rp":null,"prog":true,
"rep":2,"nd":37}`; extract_emeta keeps existing month entries and only clears `pt` when a
month's own export lands, so the prog keys must be removed by hand (or by deleting the
entry) when the compiled month replaces this slice.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import epi_ag
import srcutil

HERE = srcutil.HERE
OUT_ROWS = os.path.join(HERE, 'out', 'epim_nov_part.json')
OUT_META = os.path.join(HERE, 'out', 'epim_nov_part.meta.json')

D = '\u2013'
MO = '2026-11'
CQBAR = ('<div class="cqbar"><b>EPI month</b><select class="emsel" aria-label="EPI month"></select>'
         '<span class="cnt emnote"></span></div>')
BANNER = ('<div class="emprog" style="display:none;background:#fffbeb;border-left:3px solid #d97706;'
          'padding:8px 10px;margin:6px 0 0;border-radius:4px;font-size:12px;line-height:1.5;'
          'color:#92400e"></div>')


def prog_js(mo='EM'):
    return "progInfo(%s)" % mo


def edits():
    E = []
    # --- static prose: Antigen coverage hint and download-card note ---
    E.append(('hint-prog',
              'October in the monthly archive is still a part-report, so the archive months are not added to it. <span id="eNote"></span>',
              'October in the monthly archive is still a part-report, so the archive months are not added to it. '
              '<b>November 2026 has started arriving from 2 of 37 districts</b> and sits in the month picker as an '
              'in-progress month: it is doses recorded so far, not coverage, and it is not part of the year-to-date '
              'total above. <span id="eNote"></span>'))
    E.append(('dl-note-prog',
              'October 2026 has no complete UC-wise export yet, so UC and Tehsil rows are switched off for it and it downloads at district grain only.</div>',
              'October 2026 has no complete UC-wise export yet, so UC and Tehsil rows are switched off for it and it '
              'downloads at district grain only. November 2026 is still in progress (only 2 of 37 districts had filed '
              'when its export was taken), so it is listed but not downloadable until the month is compiled.</div>'))
    # --- picker option and the note + banner under it ---
    E.append(('emsel-opt',
              "(m.pt?' · part-report':'')",
              "(m.prog?' · in progress ('+m.rep+' of '+m.nd+' districts)':m.pt?' · part-report':'')"))
    E.append(('emsel-note',
              " document.querySelectorAll('.emnote').forEach(n=>n.textContent=EM?'Month view uses district-level EPI-MIS monthly data (division and district filters apply). The Antigen coverage table switches to one row per UC when the UC-wise export for that month is complete; 2024 and the October part-report stay at district grain. The All UCs table stays year-to-date.':'Monthly charts use district-level EPI-MIS data; UC doses exist for Jan–Dec 2023, Jan–Dec 2025 and Jan–Oct 2026, plus the 2026 year to date.');}",
              " document.querySelectorAll('.emnote').forEach(n=>{const pm=EM?((EMETA.months||[]).find(m=>m.mo===EM)||{}):{};n.textContent=EM?(pm.prog?'Month view: '+pm.l+' is in progress — only '+pm.rep+' of '+pm.nd+' districts had filed doses when this export was taken, so these are doses recorded so far, not coverage. The month is not part of the year-to-date total. The All UCs table stays year-to-date; UC rows appear once the month is compiled.':'Month view uses district-level EPI-MIS monthly data (division and district filters apply). The Antigen coverage table switches to one row per UC when the UC-wise export for that month is complete; 2024 and the October part-report stay at district grain. The All UCs table stays year-to-date.'):'Monthly charts use district-level EPI-MIS data; UC doses exist for Jan–Dec 2023, Jan–Dec 2025 and Jan–Oct 2026, plus the 2026 year to date.';});\r\n"
              " document.querySelectorAll('.emprog').forEach(b=>{const pm=EM?((EMETA.months||[]).find(m=>m.mo===EM)||{}):{};b.style.display=pm.prog?'':'none';b.innerHTML=pm.prog?'<b>'+esc(pm.l)+' is in progress.</b> Doses have arrived from '+pm.rep+' of '+pm.nd+' districts; the rest of the province has not filed yet, so the figures below are what those districts recorded so far — not month coverage. November is not included in the year-to-date total above and will be replaced when the month is compiled.':'';});}"))
    # --- prog helpers next to emLab ---
    E.append(('helpers',
              "const emDist=ed=>{const r=EPIM.find(x=>x.ed===ed); return ((r||{}).ds||[])[0]||'';};",
              "const emDist=ed=>{const r=EPIM.find(x=>x.ed===ed); return ((r||{}).ds||[])[0]||'';};\r\n"
              "const isProg=mo=>{const m=(EMETA.months||[]).find(x=>x.mo===mo);return !!(m&&m.prog);};\r\n"
              "const progInfo=mo=>{const m=(EMETA.months||[]).find(x=>x.mo===mo)||{};return m.prog?m:{};};"))
    # --- coverage tiles: doses, not a % ---
    E.append(('tiles-init',
              " el('eAG').innerHTML=EAG.map(a=>{const p=o['p_'+a.k], v=p==null?0:Math.max(0,Math.min(100,p)), col=kxCol('ri',p);",
              " el('eAG').innerHTML=EAG.map(a=>{const p=o['p_'+a.k], v=p==null?0:Math.max(0,Math.min(100,p)), col=kxCol('ri',p), pg=!!(EM&&isProg(EM));"))
    E.append(('tiles-tip',
              "  const tip=`${a.l}: ${pc(p)} · ${nf(o[a.k])} doses of ${fmt(eTg(o,a))} ${a.t==='n'?'newborns':'surviving infants'} · target 90%`+(p==null?' (this export does not report the dose)':p>110?' (over 110%: check the target)':p>=90?' (target met)':` (${(90-p).toFixed(1)} pts to go)`)",
              "  const tip=`${pg?'In progress — doses recorded so far, not coverage · ':''}${a.l}: ${pc(p)} · ${nf(o[a.k])} doses of ${fmt(eTg(o,a))} ${a.t==='n'?'newborns':'surviving infants'} · target 90%`+(p==null?' (this export does not report the dose)':pg?' (coverage pending)':p>110?' (over 110%: check the target)':p>=90?' (target met)':` (${(90-p).toFixed(1)} pts to go)`)"))
    E.append(('tiles-ap',
              '<span class="ap" style="color:${col}">${pc(p)}</span><span class="as">${nf(o[a.k])} doses</span>',
              '<span class="ap" style="color:${col}">${pg?nf(o[a.k])+\' doses\':pc(p)}</span><span class="as">${pg?\'coverage pending\':nf(o[a.k])+\' doses\'}</span>'))
    # --- ce1 antigen chart caption ---
    E.append(('ce1-sub',
              "subtitle:{text:`${EM?emLab(EM):EPER} · dashed line = 90% target · click a bar to select it`}",
              "subtitle:{text:`${EM?emLab(EM)+(isProg(EM)?' (in progress — doses vs a full-month target)':''):EPER} · dashed line = 90% target · click a bar to select it`}"))
    E.append(('cape1',
              "el('cape1').textContent=below.length?`${below.length} of ${EAG.length} antigens are below the 90% target: ${below.map(x=>x.l+' '+pc(o['p_'+x.k])).join(', ')}.`:'All antigens are at or above the 90% target.';",
              "el('cape1').textContent=(below.length?`${below.length} of ${EAG.length} antigens are below the 90% target: ${below.map(x=>x.l+' '+pc(o['p_'+x.k])).join(', ')}.`:'All antigens are at or above the 90% target.')+(EM&&isProg(EM)?' '+emLab(EM)+' is in progress, so these percentages are recorded doses against a full-month target — not coverage.':'');"))
    # --- eNote ---
    E.append(('eNote-open',
              "el('eNote').innerHTML=EM?('Showing <b>'+esc(emLab(EM))+'</b> only — district-level EPI-MIS monthly data.",
              "el('eNote').innerHTML=EM?(isProg(EM)?('Showing <b>'+esc(emLab(EM))+'</b> — in progress: only '+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed when this export was taken, so the figures below are doses recorded so far, not coverage. The All UCs table and the Priority UCs page remain year-to-date; November joins the year-to-date total once the month is compiled.'):('Showing <b>'+esc(emLab(EM))+'</b> only — district-level EPI-MIS monthly data."))
    E.append(('eNote-close',
              "the coverage table switches to UC rows when that month has a complete UC-wise export.'):(fTeh.value||q.value.trim())?",
              "the coverage table switches to UC rows when that month has a complete UC-wise export.')):(fTeh.value||q.value.trim())?"))
    # --- e1s and the dropout cards ---
    E.append(('e1s',
              "${EM?esc(emLab(EM)):EPER}`;",
              "${EM?esc(emLab(EM))+(isProg(EM)?' (in progress)':''):EPER}`;"))
    E.append(('e23',
              " el('e2').textContent=pc(o.d13); el('e2').style.color=o.d13==null?'':o.d13>10?C.crit:o.d13>5?C.low:C.high; el('e2s').textContent=o.p1?`${fmt(Math.max(o.p1-o.p3,0))} Penta-1 doses with no Penta-3 recorded`:'';\r\n"
              " el('e3').textContent=pc(o.dmr); el('e3').style.color=o.dmr==null?'':o.dmr>20?C.crit:o.dmr>10?C.low:C.high; el('e3s').textContent=o.mr1?`${fmt(Math.max(o.mr1-o.mr2,0))} MR-1 doses with no MR-2 recorded`:'';",
              " const PGI=EM?progInfo(EM):{};\r\n"
              " if(PGI.prog){el('e2').textContent='–';el('e2').style.color='';el('e2s').textContent='Dropout needs a complete month — '+emLab(EM)+' is in progress';el('e3').textContent='–';el('e3').style.color='';el('e3s').textContent='Dropout needs a complete month — '+emLab(EM)+' is in progress';}\r\n"
              " else{el('e2').textContent=pc(o.d13); el('e2').style.color=o.d13==null?'':o.d13>10?C.crit:o.d13>5?C.low:C.high; el('e2s').textContent=o.p1?`${fmt(Math.max(o.p1-o.p3,0))} Penta-1 doses with no Penta-3 recorded`:''; el('e3').textContent=pc(o.dmr); el('e3').style.color=o.dmr==null?'':o.dmr>20?C.crit:o.dmr>10?C.low:C.high; el('e3s').textContent=o.mr1?`${fmt(Math.max(o.mr1-o.mr2,0))} MR-1 doses with no MR-2 recorded`:'';}"))
    E.append(('e4l',
              "el('e4l').textContent=`${EM?'Districts':'UCs'} below 80% · ${a.l}`;",
              "el('e4l').textContent=`${EM?'Districts':'UCs'} below 80% · ${a.l}${EM&&isProg(EM)?' (doses so far)':''}`;"))
    # --- district table caption ---
    E.append(('eGcnt',
              "  if(eGcnt)eGcnt.textContent=fmt(G.length)+' '+L.pl+' in view';",
              "  if(eGcnt)eGcnt.textContent=fmt(G.length)+' '+L.pl+' in view'+(EM&&isProg(EM)?' of '+progInfo(EM).nd+' — in progress':'');"))
    E.append(('eGcap',
              "  if(eGcap)eGcap.textContent=EM?'Coverage % = doses given ÷ target for '+emLab(EM)+' (district-level EPI-MIS monthly data).",
              "  if(eGcap)eGcap.textContent=EM?isProg(EM)?'Doses recorded so far in the '+fmt(G.length)+' of '+progInfo(EM).nd+' districts that had filed for '+emLab(EM)+' when the export was taken. The month is still in progress, so these are volumes, not coverage — the tiles and % columns will be rebuilt once the month is compiled.':'Coverage % = doses given ÷ target for '+emLab(EM)+' (district-level EPI-MIS monthly data)."))
    # --- UC pills and All UCs table message ---
    E.append(('pills',
              ":eMi<0?'No UC-wise export exists for '+emLab(EM)+' — 2024 was published district-level only'",
              ":isProg(EM)?'November 2026 is in progress — UC coverage appears once the month is compiled':eMi<0?'No UC-wise export exists for '+emLab(EM)+' — 2024 was published district-level only'"))
    E.append(('tEU-msg',
              ' if(EM){const mi=eucMi(EM),pr=eucPart(EM);',
              ' if(EM){const mi=eucMi(EM),pr=eucPart(EM),pi=EM?progInfo(EM):{};'))
    E.append(('tEU-body',
              "  el('tEU').innerHTML='<tr><td class=\"empty\">'+(mi>=0&&!pr?'This table stays year to date — the <b>Antigen coverage</b> table above has '+esc(emLab(EM))+' at UC grain.'",
              "  el('tEU').innerHTML='<tr><td class=\"empty\">'+(pi.prog?'No UC coverage for '+esc(emLab(EM))+' — the month is in progress and only '+pi.rep+' of '+pi.nd+' districts had filed when its export was taken, so its UC rows are a slice of an unfiled month. Set <b>EPI month</b> to Year to date for UC coverage.':mi>=0&&!pr?'This table stays year to date — the <b>Antigen coverage</b> table above has '+esc(emLab(EM))+' at UC grain.'"))
    # --- monthly trend (ce3) and heatmap (ce7) ---
    E.append(('ce3-sub',
              "'+(EMETA.partial?` · ${EMETA.partial} archived as a part-report`:'')},",
              "'+(EMETA.partial?` · ${EMETA.partial} archived as a part-report`:'')+(mon.some(x=>x.prog)?' · the in-progress month is grey and dotted':'')},"))
    E.append(('ce3-cats',
              "  xAxis:{categories:mon.map(m=>m.l.replace(' 20',' ’')+(m.pt?' (partial)':''))},",
              "  xAxis:{categories:mon.map(m=>m.l.replace(' 20',' ’')+(m.prog?' (in progress)':m.pt?' (partial)':''))},"))
    E.append(('ce3-tip',
              "${m.pt?' (partial: about '+(m.rp||'?')+'% of a normal month reported so far)':''}",
              "${m.prog?' (in progress: '+m.rep+' of '+m.nd+' districts had filed when the export was taken)':m.pt?' (partial: about '+(m.rp||'?')+'% of a normal month reported so far)':''}"))
    E.append(('cape3',
              " el('cape3').textContent=fm.length?`${a.l} coverage ranged from ${pc(Math.min(...fm.map(m=>m.p)))} to ${pc(Math.max(...fm.map(m=>m.p)))} per month. `+(EMETA.partial?`${EMETA.partial} in this archive is only a part-report (about ${EMETA.partial_pct}% of a normal month when the single-month exports were taken), so its low bar is not a real drop - the year-to-date figures above already include a full ${EMETA.partial}.`:''):'No monthly data for this selection.';",
              " const pgn=mon.find(m=>m.prog);\r\n"
              " el('cape3').textContent=fm.length?`${a.l} coverage ranged from ${pc(Math.min(...fm.map(m=>m.p)))} to ${pc(Math.max(...fm.map(m=>m.p)))} per month. `+(EMETA.partial?`${EMETA.partial} in this archive is only a part-report (about ${EMETA.partial_pct}% of a normal month when the single-month exports were taken), so its low bar is not a real drop - the year-to-date figures above already include a full ${EMETA.partial}.`:'')+(pgn?` ${pgn.l} is in progress (only ${pgn.rep} of ${pgn.nd} districts had filed), so its grey bar is doses recorded so far, not a coverage figure.`:''):'No monthly data for this selection.';"))
    E.append(('ce7-sub',
              "'Coverage % of the monthly target · click a cell to open that district · * = partial month'",
              "'Coverage % of the monthly target · click a cell to open that district · * = part-report or in-progress month'"))
    E.append(('ce7-tip',
              "+(MS[pt.x].pt?' · partial month':'')",
              "+(MS[pt.x].prog?' · in progress month':MS[pt.x].pt?' · partial month':'')"))
    # --- numbers table (renderEN) ---
    E.append(('en-null',
              "  el('tEN').innerHTML='<tr><td class=\"empty\">No UC-level numbers for '+esc(emLab(EM))+' — UC rows exist for the 2023, 2025 and 2026 monthly exports; the 2024 exports are district-level, so that year has no UC grain. Switch to <b>District</b>, pick a 2023, 2025 or 2026 month, or set <b>EPI month</b> to Year to date.</td></tr>';",
              "  const pgi=EM?progInfo(EM):{};\r\n"
              "  el('tEN').innerHTML='<tr><td class=\"empty\">'+(pgi.prog?'No UC-level numbers for '+esc(emLab(EM))+' — the month is in progress and only '+pgi.rep+' of '+pgi.nd+' districts had filed when its export was taken, so UC doses exist for a handful of councils only. Switch to <b>District</b> for the doses recorded so far, or set <b>EPI month</b> to Year to date for UC numbers.':'No UC-level numbers for '+esc(emLab(EM))+' — UC rows exist for the 2023, 2025 and 2026 monthly exports; the 2024 exports are district-level, so that year has no UC grain. Switch to <b>District</b>, pick a 2023, 2025 or 2026 month, or set <b>EPI month</b> to Year to date.')+'</td></tr>';"))
    E.append(('en-cnt',
              " el('cntEN').textContent=fmt(rows.length)+(EN==='d'?' districts':' UCs')+' · '+(EM?emLab(EM):EPER);",
              " el('cntEN').textContent=fmt(rows.length)+(EN==='d'?' districts':' UCs')+' · '+(EM?emLab(EM)+(isProg(EM)?' (in progress)':''):EPER);"))
    E.append(('en-cap',
              "the UC-wise single-month exports added up to district')))+'.';",
              "the UC-wise single-month exports added up to district')))+'.'+(EM&&isProg(EM)?' Only '+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed when this export was taken, so these are doses recorded so far, not a full month.':'');"))
    # --- field monitoring ---
    E.append(('rvNote',
              " el('rvNote').innerHTML=(EM?'Showing <b>'+esc(emLab(EM))+'</b> only. ':'')+'Covers <b>'+esc(rR)+'</b>'+(ERCA.from?'; no RCA or checklist exports exist before '+esc(ERCA.from)+'.':'.');",
              " const RVP=EM?progInfo(EM):{};\r\n"
              " el('rvNote').innerHTML=RVP.prog?esc(emLab(EM))+' is in progress — only '+RVP.rep+' of '+RVP.nd+' districts had filed doses when its export was taken. RCA visits are not reported for it yet (the RCA export runs to '+esc(ERCA.to||'')+'); supervisory checklists are current to '+esc(ESUP.asof||'')+'. RCA covers <b>'+esc(rR)+'</b>'+(ERCA.from?'; no RCA or checklist exports exist before '+esc(ERCA.from)+'.':'.'):(EM?'Showing <b>'+esc(emLab(EM))+'</b> only. ':'')+'Covers <b>'+esc(rR)+'</b>'+(ERCA.from?'; no RCA or checklist exports exist before '+esc(ERCA.from)+'.':'.');"))
    E.append(('rvKPI',
              " el('rv9s').textContent=ogS?`${fmt(ogK('Govt'))} of ${fmt(ogS)} visits · WHO-POLIO/PEI ${pc(ogK('WHO-POLIO/PEI')/ogS*100)} · WHO-EPI ${pc(ogK('WHO-EPI')/ogS*100)} · other partners ${pc((ogS-ogK('Govt')-ogK('WHO-POLIO/PEI')-ogK('WHO-EPI'))/ogS*100)}`:'';",
              " el('rv9s').textContent=ogS?`${fmt(ogK('Govt'))} of ${fmt(ogS)} visits · WHO-POLIO/PEI ${pc(ogK('WHO-POLIO/PEI')/ogS*100)} · WHO-EPI ${pc(ogK('WHO-EPI')/ogS*100)} · other partners ${pc((ogS-ogK('Govt')-ogK('WHO-POLIO/PEI')-ogK('WHO-EPI'))/ogS*100)}`:'';\r\n"
              " if(EM&&isProg(EM)){const pi=progInfo(EM);['rv1','rv2','rv3','rv4','rv9'].forEach(id=>{el(id).textContent='–';});['rv2s','rv3s','rv4s','rv9s'].forEach(id=>{el(id).textContent='';});el('rv1s').textContent='No RCA visits for '+pi.l+' yet — the RCA export runs to '+(ERCA.to||'')+'; supervisory visits below are current to '+(ESUP.asof||'')+'.';}"))
    E.append(('kmAgg',
              "  if(EM) EPIM.forEach(r=>{if(r.mo!==EM||!matchEM(r))return;const g=get(r),t=g.rp;t[0]+=r.p3||0;t[1]+=r.s||0;});\r\n"
              "  else EPI.forEach(r=>{if(!dOK(r.d)||!dvOK(r.dv))return;",
              "  if(EM&&!isProg(EM)) EPIM.forEach(r=>{if(r.mo!==EM||!matchEM(r))return;const g=get(r),t=g.rp;t[0]+=r.p3||0;t[1]+=r.s||0;});\r\n"
              "  if(!EM) EPI.forEach(r=>{if(!dOK(r.d)||!dvOK(r.dv))return;"))
    E.append(('km-note',
              "  el('kmNote').textContent=rk.length+' of '+KPGEO.polys+' districts'+(EM?' in '+emLab(EM):'')+' · hover a district for its figures, click to open it';",
              "  el('kmNote').textContent=EM&&isProg(EM)?emLab(EM)+' is in progress — no month coverage or RCA data to map yet':rk.length+' of '+KPGEO.polys+' districts'+(EM?' in '+emLab(EM):'')+' · hover a district for its figures, click to open it';"))
    E.append(('capkpm',
              "   (EM?'Reported and RCA-confirmed are both '+emLab(EM)+(rk.length?'.':', but RCA ran no field assessments that month - the monitoring window is '+(ERCA.from||'')+' - '+(ERCA.to||'')+'.'):",
              "   (EM?(isProg(EM)?emLab(EM)+' is in progress ('+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed), so there is no month coverage to compare against; RCA ran no field assessments for it either. The monitoring window is '+(ERCA.from||'')+' - '+(ERCA.to||'')+'.':'Reported and RCA-confirmed are both '+emLab(EM)+(rk.length?'.':', but RCA ran no field assessments that month - the monitoring window is '+(ERCA.from||'')+' - '+(ERCA.to||'')+'.')):"))
    # --- download card ---
    E.append(('exAvail-uc',
              "  const ps=exYearMonths(EXY).map(m=>({mo:m.mo,yr:m.mo.slice(0,4),lab:emLab(m.mo),type:'Month',mn:exMonName(m.mo),off:!exUCMonthOK(m.mo)}));",
              "  const ps=exYearMonths(EXY).map(m=>({mo:m.mo,yr:m.mo.slice(0,4),lab:emLab(m.mo),type:'Month',mn:exMonName(m.mo),prog:!!m.prog,rep:m.rep,nd:m.nd,off:!!m.prog||!exUCMonthOK(m.mo)}));"))
    E.append(('exAvail-d',
              " const ps=exYearMonths(EXY).map(m=>({mo:m.mo,yr:m.mo.slice(0,4),lab:emLab(m.mo),type:'Month',mn:exMonName(m.mo),off:false}));",
              " const ps=exYearMonths(EXY).map(m=>({mo:m.mo,yr:m.mo.slice(0,4),lab:emLab(m.mo),type:'Month',mn:exMonName(m.mo),prog:!!m.prog,rep:m.rep,nd:m.nd,off:!!m.prog}));"))
    E.append(('exbox-init',
              " box.innerHTML=av.map(p=>{const k=p.mo||'YTD',pt=!!eucPart(p.mo);",
              " box.innerHTML=av.map(p=>{const k=p.mo||'YTD',pt=!!eucPart(p.mo),pg=!!p.prog;"))
    E.append(('exbox-row',
              "  return '<label title=\"'+(p.off?(pt?'No complete UC rows for '+p.lab+' — its UC-wise export is a mid-month part-report':'UC month-wise rows are not published for '+p.lab):'')+'\" style=\"display:flex;align-items:center;gap:6px;cursor:'+(p.off?'not-allowed':'pointer')+(p.off?';opacity:.45;':'')+'\"><input type=\"checkbox\" value=\"'+esc(k)+'\"'+(p.off?' disabled':'')+(EXPER.has(k)&&!p.off?' checked':'')+'>'+esc(p.mn)+(pt?' · part-report':'')+'</label>';}).join('');",
              "  return '<label title=\"'+(p.off?(pg?p.lab+' is in progress — only '+p.rep+' of '+p.nd+' districts had filed when its export was taken, so there is no coverage or UC month to download':pt?'No complete UC rows for '+p.lab+' — its UC-wise export is a mid-month part-report':'UC month-wise rows are not published for '+p.lab):'')+'\" style=\"display:flex;align-items:center;gap:6px;cursor:'+(p.off?'not-allowed':'pointer')+(p.off?';opacity:.45;':'')+'\"><input type=\"checkbox\" value=\"'+esc(k)+'\"'+(p.off?' disabled':'')+(EXPER.has(k)&&!p.off?' checked':'')+'>'+esc(p.mn)+(pg?' · in progress':pt?' · part-report':'')+'</label>';}).join('');"))
    E.append(('exhint',
              " if(hint){const pr=av.filter(p=>p.off&&eucPart(p.mo));\r\n"
              "  hint.style.display=offN?'':'none';\r\n"
              "  hint.textContent=!offN?'':pr.length?'No complete UC rows for '+pr.map(p=>p.lab).join(', ')+' — that UC-wise export is a mid-month part-report (about '+pr.map(p=>eucPart(p.mo)).join('%, ')+'% of the district total), so its UC rates would read as a false drop. District rows stay available for it; UC months run Jan–Dec 2023, Jan–Dec 2025 and Jan–Sep 2026 (October UC export is a part-report), plus the 2026 year-to-date total.':'UC rows are published month by month for Jan–Dec 2023, Jan–Dec 2025 and Jan–Sep 2026 (October UC export is a part-report), so the '+EXY+' months above are switched off. Change Year to 2023, 2025 or 2026 for month-by-month UC rows, or tick \"Jan–Oct 2026 (year to date)\" for the 2026 UC total.';}",
              " if(hint){const pr=av.filter(p=>p.off&&eucPart(p.mo)),pg=av.filter(p=>p.off&&p.prog),ny=exUCG()&&!exYearMonths(EXY).some(m=>exUCMonthOK(m.mo)),s=[];\r\n"
              "  if(pg.length)s.push(pg.map(p=>p.mn).join(', ')+' is in progress (only '+pg.map(p=>p.rep+' of '+p.nd).join(', ')+' districts had filed when its export was taken), so it is not coverage and is not downloadable until the month is compiled.');\r\n"
              "  if(pr.length)s.push('No complete UC rows for '+pr.map(p=>p.lab).join(', ')+' — that UC-wise export is a mid-month part-report (about '+pr.map(p=>eucPart(p.mo)).join('%, ')+'% of the district total), so its UC rates would read as a false drop. District rows stay available for it; UC months run Jan–Dec 2023, Jan–Dec 2025 and Jan–Sep 2026 (October UC export is a part-report), plus the 2026 year-to-date total.');\r\n"
              "  else if(ny)s.push('UC rows are published month by month for Jan–Dec 2023, Jan–Dec 2025 and Jan–Sep 2026 (October UC export is a part-report), so the '+EXY+' months above are switched off. Change Year to 2023, 2025 or 2026 for month-by-month UC rows, or tick \"Jan–Oct 2026 (year to date)\" for the 2026 UC total.');\r\n"
              "  hint.style.display=s.length?'':'none';hint.textContent=s.join(' ');}"))
    E.append(('wb-nov',
              "  add('Oct 2026','Oct 2026 is the newest single month: complete at district grain, but a part-report at UC grain. The year-to-date row is the complete Jan – Oct 2026 total from the UC-wise year-to-date export — do not add the two together.');",
              "  add('Oct 2026','Oct 2026 is the newest single month: complete at district grain, but a part-report at UC grain. The year-to-date row is the complete Jan – Oct 2026 total from the UC-wise year-to-date export — do not add the two together.');\r\n"
              "  add('Nov 2026','Nov 2026 is in progress — only 2 of 37 districts had filed when its export was taken, so it is not offered here; it joins the workbook once the month is compiled.');"))
    return E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    with open(OUT_META, encoding='utf-8') as f:
        meta = json.load(f)
    rows = json.loads(srcutil.read_text(OUT_ROWS))
    if len(rows) != 2 or any(r['mo'] != MO for r in rows):
        raise SystemExit('ABORT: %s is not the two-row Nov 2026 slice' % OUT_ROWS)

    cfg, vs = dashpatch.load_variants()
    old_stamp = dashpatch.get_stamp(vs[0])
    E = edits()

    for v in vs:
        v.require(dashpatch.get_stamp(v) == old_stamp, 'variants disagree on the visible stamp')
        epim_js = dashpatch.get_payload(v.text, 'EPIM')
        emeta_js = dashpatch.get_payload(v.text, 'EMETA')
        epim = json.loads(epim_js.replace('<\\/', '</'))
        emeta = json.loads(emeta_js.replace('<\\/', '</'))
        v.require(srcutil.dumps(epim) == epim_js, 'EPIM payload is not in canonical form - refusing a lossy rewrite')
        v.require(srcutil.dumps(emeta) == emeta_js, 'EMETA payload is not in canonical form - refusing a lossy rewrite')
        v.require(not any(r['mo'] == MO for r in epim), 'EPIM already carries Nov 2026 - patch already applied?')
        v.require(not any(m['mo'] == MO for m in emeta['months']), 'EMETA already carries Nov 2026 - patch already applied?')
        v.require(emeta['months'][-1]['mo'] == '2026-10', 'EMETA months no longer end at Oct 2026')
        for name, old, new in E:
            n = v.count(old)
            v.require(n == 1, 'anchor "%s" found %d times (expected 1)' % (name, n))

        epim.extend(rows)
        epim.sort(key=lambda r: (r['mo'], r['ed']))
        emeta['months'].append(meta['entry'])
        emeta['months'].sort(key=lambda m: m['mo'])
        emeta['src'] = emeta['src'] + ' + Nov 2026 in progress (%d of %d districts, %s)' % (
            meta['rep'], meta['nd'], meta['got'])
        dashpatch.swap_payload(v, 'EPIM', srcutil.dumps(epim))
        dashpatch.swap_payload(v, 'EMETA', srcutil.dumps(emeta))
        for name, old, new in E:
            v.text = v.text.replace(old, new)
        # the banner the .emprog filler targets sits under each of the three EPI month bars
        n = v.count(CQBAR)
        v.require(n == 3, 'EPI month cqbar found %d times (expected 3)' % n)
        v.text = v.text.replace(CQBAR, CQBAR + '\r\n' + BANNER)
        v.changes.append('Nov 2026 flagged in progress')

    new_stamp = dashpatch.pkt_stamp()
    for v in vs:
        dashpatch.set_stamp(v, new_stamp, old_stamp)
        v.require('Jan 2026 \u2013 Oct 2026' in v.text, 'October labels disappeared - wrong file?')
    dashpatch.commit_variants(vs)
    dashpatch.check_identical(cfg, vs)

    nEPIM = len(json.loads(dashpatch.get_payload(vs[0].text, 'EPIM').replace('<\\/', '</')))
    note = (
        'EPI: November 2026 added to the month picker as a flagged in-progress month per the owner\'s 01-Dec-2026 '
        'instruction. Only two districts had filed when the portal exports were taken (saved %s): %s. const EPIM now '
        'carries those 2 rows (of 37 districts) and EMETA.months a "Nov 2026" entry with prog/rep/nd; the picker labels '
        'it "in progress (2 of 37 districts)", an amber banner and every EPI caption mark it as doses recorded so far, '
        'not coverage, the coverage tiles show doses rather than %% and the dropout cards a dash. It is not in the '
        'Jan-Oct year-to-date total, has no UC rows, is switched off in the download card and workbook, and the '
        'field-monitoring pane reports no RCA/visits for it. EPIM rows %d; EPIYTD, EPIUC and EPI untouched. Do not run '
        'refresh for epm/epim until November compiles. Timestamp refresh %s PKT.'
        % (meta['got'], ', '.join('%s BCG %d / Penta-1 %d' % (r['ed'], r['bcg'], r['p1']) for r in rows),
           nEPIM, new_stamp))

    for v in vs:
        print('  %-42s %+9d chars  %s' % (v.rel, v.delta(), '; '.join(v.changes)))
    print('stamp: %s -> %s' % (old_stamp, new_stamp))
    print('note : %s' % note)
    if a.dry_run:
        print('DRY RUN - nothing written')
        return 0

    dashpatch.write_variants(vs)
    dashpatch.append_version(cfg, note)
    st = srcutil.load_state()
    drec = srcutil.stat_rec(os.path.join(r'C:\Users\HD\Downloads', meta['sources']['district']['name']))
    st['datasets']['epi_nov_part'] = {
        'source': drec,
        'file_id': 'manual|%s' % drec['name'],
        'payload_sha1': srcutil.sha1_text(srcutil.dumps(rows)),
        'chars': len(srcutil.dumps(rows)),
        'summary': 'manual in-progress slice: Nov 2026, %d of %d districts (BCG %d, Penta-1 %d)'
                   % (meta['rep'], meta['nd'], meta['totals']['bcg'], meta['totals']['p1']),
        'stamp': new_stamp,
        'at': dashpatch.pkt_stamp().replace(' ', 'T'),
    }
    srcutil.save_state(st)
    print('written (no commit, no push)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
