"""Wire NID Dec-2026 into the Morning deployment tab as the current round.

- DEC-26 becomes the default campaign with the NRMP micro-plan as its register (37 units, 1,402 UCs).
- The shared district sheet the desk built is attached as the DEC-26 live feed (8 day tabs, no form,
  no Blockers tab); SNID Nov-26 keeps its own form + sheet feed.
- Plans are seeded from the RMP for the form, live sheet rows and the single-day template.
- Live rows are only read for the campaign that owns the feed (fixes a cross-campaign leak).
- Prose, links and the intake workbook Read me follow the selected campaign.

Reads/writes index.html with newline='' so the CRLF working tree is preserved byte-for-byte except
for the intended replacements. Every anchor must occur exactly once.
"""
import io
import sys

MASTER = 'index.html'


def main():
    t = io.open(MASTER, 'r', encoding='utf-8', newline='').read()

    def crlf(s):
        return s.replace('\r\n', '\n').replace('\n', '\r\n')

    def rep(old, new, n=1, tag=''):
        nonlocal t
        o = crlf(old)
        c = t.count(o)
        if c != n:
            raise SystemExit('ANCHOR %s: expected %d, found %d :: %r' % (tag, n, c, old[:80]))
        t = t.replace(o, crlf(new))

    # A. campaign list + default
    rep("const MDP_CAMPS=[{k:'NOV-26',l:SND.n,st:SND.st,src:SND.src,cur:1}]",
        "const MDP_CAMPS=[{k:'DEC-26',l:NRMP.cam,st:NRMP.start,src:NRMP.src,cur:1},\n"
        " {k:'NOV-26',l:SND.n,st:SND.st,src:SND.src}]", tag='camps-head')
    rep(".concat(((typeof CQ!=='undefined'&&CQ&&CQ.camps)||[]).filter(c=>c.l!==SND.n)",
        ".concat(((typeof CQ!=='undefined'&&CQ&&CQ.camps)||[]).filter(c=>c.l!==SND.n&&c.l!==NRMP.cam)",
        tag='camps-filter')
    rep("let MDC='NOV-26',MDR={},MDD=0;", "let MDC='DEC-26',MDR={},MDD=0;", tag='default-camp')

    # B. initial campaign load
    rep("mdpLoadCamp('NOV-26');", "mdpLoadCamp('DEC-26');", tag='loadcamp')

    # C. day structure: DEC runs 5 active + 3 catch-up for every district (8 tabs, as the sheet)
    rep("const mdpActD=n=>/^(PESHAWAR|KHYBER)$/.test(n)?5:3;\n"
        "const mdpBaseD=n=>mdpActD(n)+2;             // 3+2 for most districts, 5+2 for Peshawar & Khyber",
        "const mdpActD=n=>MDC==='DEC-26'?5:(/^(PESHAWAR|KHYBER)$/.test(n)?5:3);\n"
        "const mdpBaseD=n=>MDC==='DEC-26'?8:(mdpActD(n)+2); // Dec 5+3 for all; Nov 3+2 / 5+2", tag='daymodel')

    # D. register plan helpers (no MDP_TYPES dependency so it is safe at first touch)
    rep("let _MDSV=null,_MDSK='',_MDDV=null;",
        "let _MDSV=null,_MDSK='',_MDDV=null;\n"
        "const mdpDecPlan=r=>{const p=[0,0,0,0,0,0,0,0,0];\n"
        " p[0]=+r.mt||0;p[2]=+r.mtf||0;p[3]=+r.mtt||0;p[5]=+r.aic||0;p[7]=+r.dcf||0;return p;};\n"
        "function mdpRegPlan(n){\n"
        " if(!(_MDSK===MDC&&_MDSV))return null;\n"
        " const o=_MDSV.find(x=>x.n===n);return o&&o.plan?o.plan.slice():null;\n"
        "}", tag='planhelpers')

    # E. DEC register branch
    rep("  let v=[];\n"
        "  if(MDC==='NOV-26')v=SNDALL.map(o=>({n:o.n,dv:o.dv,cat:o.cat,uc:o.uc}));\n"
        "  else{",
        "  let v=[];\n"
        "  if(MDC==='DEC-26')v=((typeof NRMP!=='undefined'&&NRMP&&NRMP.rows)||[])\n"
        "   .map(r=>({n:r.src,dv:r.dv,cat:'',uc:+r.uc||0,plan:mdpDecPlan(r)}));\n"
        "  else if(MDC==='NOV-26')v=SNDALL.map(o=>({n:o.n,dv:o.dv,cat:o.cat,uc:o.uc}));\n"
        "  else{", tag='scope-dec')

    # F. live sheet row: fall back to the register plan for planned counts
    rep("const base=(st&&Array.isArray(st.p)&&st.p.length===9)?st.p.slice():(mdpStoredPlan(s.n)||null);",
        "const base=(st&&Array.isArray(st.p)&&st.p.length===9)?st.p.slice():(mdpStoredPlan(s.n)||mdpRegPlan(s.n)||null);",
        tag='sheetrow')

    # G. form prefill
    rep("const lp=r?r.p:mdpLastPlan(n);",
        "const lp=r?r.p:(mdpLastPlan(n)||mdpRegPlan(n));", tag='formsync')

    # H. single-day template
    rep("const sv=mdpGet(d,o.n),lp=(sv&&sv.p)||mdpLastPlan(o.n)||[];",
        "const sv=mdpGet(d,o.n),lp=(sv&&sv.p)||mdpLastPlan(o.n)||mdpRegPlan(o.n)||[];", tag='exporttpl')

    # I. hint: DEC is the current round, not a past campaign
    rep("+(MDC!=='NOV-26'?'This is a past campaign: its register is the district list that campaign\\u2019s own '",
        "+(MDC==='DEC-26'?'This is the NID Dec-2026 round: its register is the campaign micro-plan - 37 reporting "
        "units (36 districts plus Bar Swat) - and each district\\u2019s planned UCs and field teams come from it. ':'')"
        "+(MDC!=='NOV-26'&&MDC!=='DEC-26'?'This is a past campaign: its register is the district list that campaign\\u2019s own '",
        tag='hint')

    # J. live rows are only honour the owning campaign
    rep("const mdpGet=(d,n)=>{const s=MDLIVE.raw[n+'|'+d];return s?mdpSheetRow(s):(MDR[mdpKey(d,n)]||null);};",
        "const mdpLive=(d,n)=>{const f=mdpFeed();return (f&&MDC===f.camp)?MDLIVE.raw[n+'|'+d]:null;};\n"
        "const mdpGet=(d,n)=>{const s=mdpLive(d,n);return s?mdpSheetRow(s):(MDR[mdpKey(d,n)]||null);};", tag='leak')

    # K. delete uses the same owner-campaign guard
    rep("const key=mdpKey(d,n),sh=MDLIVE.raw[key],st=MDR[key];",
        "const key=mdpKey(d,n),sh=mdpLive(d,n),st=MDR[key];", tag='delone')

    # L. feeds registry + accessor (rename NOV, add DEC)
    rep("const MDP_FEED={\n camp:'NOV-26',", "const MDP_FEED_NOV={\n camp:'NOV-26',", tag='feed-rename')
    rep(" cache:'kpMDP.live.NOV-26'\n};\nconst mdpFeedSrcs=",
        " cache:'kpMDP.live.NOV-26'\n};\n"
        "// NID Dec-2026 files through the shared district sheet the desk built: eight day tabs, all 37\n"
        "// districts on every day, no Google Form and no Blockers tab. Day 8 is a spare extension tab,\n"
        "// so its absence is named rather than raised as a failed read.\n"
        "const MDP_FEED_DEC={\n"
        " camp:'DEC-26',\n"
        " id:'',tab:'',\n"
        " gridId:'1-vDJknbHSHYVlyPbtA2FN_lE3dPfWfmEddYVbZz9etc',\n"
        " gridTabs:[['Day-1st',1],['Day-2nd',2],['Day-3rd',3],['Day-4th',4],['Day-5th',5],\n"
        "  ['Day-6th',6],['Day-7th',7],['Day-8th',8,1]],\n"
        " gridBlock:'',\n"
        " form:'',\n"
        " sheet:'https://docs.google.com/spreadsheets/d/1-vDJknbHSHYVlyPbtA2FN_lE3dPfWfmEddYVbZz9etc/edit',\n"
        " cache:'kpMDP.live.DEC-26'\n"
        "};\n"
        "const mdpFeed=()=>MDC==='DEC-26'?MDP_FEED_DEC:(MDC==='NOV-26'?MDP_FEED_NOV:null);\n"
        "const mdpFeedSrcs=", tag='feed-add')

    # M. feed sources honour an optional form and the current campaign
    rep("const mdpFeedSrcs=()=>{\n"
        " const s=[{k:'form',id:MDP_FEED.id,tab:MDP_FEED.tab,l:'form'}];\n"
        " if(MDP_FEED.gridId)(MDP_FEED.gridTabs||[]).forEach(t=>s.push({k:'grid',id:MDP_FEED.gridId,\n"
        "  tab:t[0],day:t[1],l:t[0],opt:t[2]||0}));\n"
        " return s;};",
        "const mdpFeedSrcs=()=>{\n"
        " const f=mdpFeed(),s=[];\n"
        " if(!f)return s;\n"
        " if(f.id)s.push({k:'form',id:f.id,tab:f.tab,l:'form'});\n"
        " if(f.gridId)(f.gridTabs||[]).forEach(t=>s.push({k:'grid',id:f.gridId,\n"
        "  tab:t[0],day:t[1],l:t[0],opt:t[2]||0}));\n"
        " return s;};", tag='feedsrcs')

    # N. blocker card: no Blockers tab for this round
    rep(" if(MDC!==MDP_FEED.camp)return none('The blocker log is collected for '+MDP_FEED.camp+' only: the district sheet carries one Blockers tab for the current round. Switch the campaign to '+MDP_FEED.camp+' to see it.');",
        " const _f=mdpFeed();\n"
        " if(!_f||!_f.gridBlock)return none('No UC-level block log is collected for this round: its district sheet has no Blockers tab. The day tabs still record why teams fell short.');",
        tag='blk-guard')
    rep("esc(MDP_FEED.gridBlock)", "esc(_f.gridBlock)", tag='blk-gridblock')

    # O. restore/clear per campaign
    rep("function mdpFeedRestore(){\n try{const d=JSON.parse(localStorage.getItem(MDP_FEED.cache)||'null');",
        "function mdpFeedClear(){\n"
        " MDLIVE.camp='';MDLIVE.raw={};MDLIVE.at=0;MDLIVE.n=0;MDLIVE.miss=0;MDLIVE.sup=0;MDLIVE.unk=0;\n"
        " MDLIVE.offd=0;MDLIVE.src='';MDLIVE.warn='';MDLIVE.err='';MDLIVE.gmiss=[];\n"
        " MDLIVE.blk=[];MDLIVE.blkAt=0;MDLIVE.blkSrc='';MDLIVE.blkErr='';MDLIVE.blkJunk=0;\n"
        "}\n"
        "function mdpFeedRestore(){\n"
        " const _f=mdpFeed();mdpFeedClear();\n"
        " if(!_f)return;\n"
        " MDLIVE.camp=MDC;\n"
        " try{const d=JSON.parse(localStorage.getItem(_f.cache)||'null');", tag='restore-head')
    rep(" try{const b=JSON.parse(localStorage.getItem(MDP_FEED.cache+'.blk')||'null');",
        " try{const b=JSON.parse(localStorage.getItem(_f.cache+'.blk')||'null');", tag='restore-blk')

    # P. loader
    rep(" if(MDLIVE.busy||MDC!==MDP_FEED.camp)return;",
        " const f=mdpFeed();\n if(MDLIVE.busy||!f)return;", tag='load-guard')
    rep("localStorage.setItem(MDP_FEED.cache,JSON.stringify({at:MDLIVE.at,raw:all,n:MDLIVE.n,",
        "localStorage.setItem(f.cache,JSON.stringify({at:MDLIVE.at,raw:all,n:MDLIVE.n,", tag='load-cache')
    rep(" if(MDP_FEED.gridId&&MDP_FEED.gridBlock){\n"
        "  try{\n"
        "   const r=await fetch(mdpFeedUrl({id:MDP_FEED.gridId,tab:MDP_FEED.gridBlock}),{cache:'no-store'});",
        " if(f.gridId&&f.gridBlock){\n"
        "  try{\n"
        "   const r=await fetch(mdpFeedUrl({id:f.gridId,tab:f.gridBlock}),{cache:'no-store'});", tag='blk-fetch')
    rep("    try{localStorage.removeItem(MDP_FEED.cache+'.blk');}catch(e){}",
        "    try{localStorage.removeItem(f.cache+'.blk');}catch(e){}", tag='blk-rm')
    rep("    throw new Error('the '+MDP_FEED.gridBlock+' tab is missing, renamed or has no UC column');",
        "    throw new Error('the '+f.gridBlock+' tab is missing, renamed or has no UC column');", tag='blk-err')
    rep("   try{localStorage.setItem(MDP_FEED.cache+'.blk',JSON.stringify({at:MDLIVE.blkAt,rows:o.rows,src:'sheet',junk:MDLIVE.blkJunk}));}catch(e){}",
        "   try{localStorage.setItem(f.cache+'.blk',JSON.stringify({at:MDLIVE.blkAt,rows:o.rows,src:'sheet',junk:MDLIVE.blkJunk}));}catch(e){}",
        tag='blk-set')

    # Q. refresh loop swaps the feed when the campaign changes
    rep("function mdpFeedMaybe(){\n"
        " if(MDC!==MDP_FEED.camp||MDLIVE.busy)return;\n"
        " const now=Date.now();",
        "function mdpFeedMaybe(){\n"
        " const f=mdpFeed();\n"
        " if(!f){if(MDLIVE.camp)mdpFeedClear();return;}\n"
        " if(MDLIVE.camp!==MDC)mdpFeedRestore();\n"
        " if(MDLIVE.busy)return;\n"
        " const now=Date.now();", tag='maybe')

    # R. feed chip guard + default title
    rep(" const cls=c=>{b.className='btn mdpfeed '+c;};\n if(MDC!==MDP_FEED.camp){",
        " const cls=c=>{b.className='btn mdpfeed '+c;};\n const _f=mdpFeed();\n if(!_f){", tag='chip-guard')
    rep("  b.title='Only the current campaign has the online district form';return;}",
        "  b.title='This campaign has no live district feed; its reports are the ones stored in this browser';return;}",
        tag='chip-title')

    # S. links update per render + copy handler + boot init
    rep("function mdpFeedChip(){",
        "function mdpFeedLinks(){\n"
        " const f=mdpFeed(),fa=el('mdpFormA'),cb=el('btnMDPcopy'),sa=el('mdpSheetA'),gc=el('mdpGridCap');\n"
        " if(fa)fa.style.display=(f&&f.form)?'':'none';\n"
        " if(cb)cb.style.display=(f&&f.form)?'':'none';\n"
        " if(sa){const on=!!(f&&(f.gridId||f.sheet));sa.style.display=on?'':'none';\n"
        "  if(on)sa.href=f.gridId?'https://docs.google.com/spreadsheets/d/'+f.gridId+'/edit':f.sheet;\n"
        "  sa.textContent=f&&f.gridId?'District sheet':'Response sheet';}\n"
        " if(gc){const on=!!(f&&f.gridId);gc.style.display=on?'':'none';\n"
        "  if(on)gc.innerHTML='<b>District sheet:</b> every district-day row is already in the sheet, so a district only types its time of update and its counts. It works offline in the Sheets app, and for this round a district reports in the sheet.';}\n"
        "}\n"
        "function mdpFeedChip(){", tag='links-fn')
    rep("mdpFillCamp();mdpFillScope();mdpDaysPaint();mdpOwnUI();mdpFeedMaybe();mdpFeedChip();",
        "mdpFillCamp();mdpFillScope();mdpDaysPaint();mdpOwnUI();mdpFeedMaybe();mdpFeedLinks();mdpFeedChip();",
        tag='renderbar')
    rep("  const t=MDP_FEED.form,ok=()=>toast(",
        "  const _pf=mdpFeed(),t=_pf&&_pf.form?_pf.form:'';if(!t){toast('This round files in the shared district sheet - use Open sheet');return;}const ok=()=>toast(",
        tag='copy-handler')
    rep(" ['mdpFormA','mdpSheetA'].forEach((id,i)=>{const a=el(id);if(a)a.href=i?(MDP_FEED.gridId?'https://docs.google.com/spreadsheets/d/'+MDP_FEED.gridId+'/edit':MDP_FEED.sheet):MDP_FEED.form;});\n"
        " const ga=el('mdpSheetA');\n"
        " if(ga)ga.textContent=MDP_FEED.gridId?'District sheet':'Response sheet';\n"
        " const gc=el('mdpGridCap');\n"
        " if(gc){gc.style.display=MDP_FEED.gridId?'':'none';\n"
        "  if(MDP_FEED.gridId)\n"
        "  gc.innerHTML='<b>District sheet:</b> every district-day row is already in the sheet, so a district only types its time of update and its counts. It can file there instead of the form, it works offline in the Sheets app, and whichever of the two arrives later wins.';}",
        " mdpFeedLinks();", tag='anchor-init')

    # V. intake export tabs follow the current feed
    rep("const DAYS=MDP_FEED.gridTabs||[],dayWs=[];",
        "const DAYS=(mdpFeed()&&mdpFeed().gridTabs)||[],dayWs=[];", tag='export-days')

    # T. Read me: day blocks and form rule are campaign-aware
    rep("['- The same numbers can also be sent through the online form; whichever arrives later wins.','']",
        "(mdpFeed()&&mdpFeed().form?['- The same numbers can also be sent through the online form; whichever arrives later wins.','']:['- For this round a district reports in its own row of the shared sheet; there is no separate form.',''])",
        tag='rme-form')
    rep("['- Days 1-5: one tab per day, every district. Days 6-7 carry only PESHAWAR and KHYBER - they are the two districts that run 5 active days plus 2 catch-up days, so no other district has a row there.','']",
        "(MDC==='DEC-26'?['- Days 1-8: one tab per day, and every district has a row on every tab - the whole province runs the same window. Day 8 is a spare extension tab; a district files there only if the desk asks it to.','']:['- Days 1-5: one tab per day, every district. Days 6-7 carry only PESHAWAR and KHYBER - they are the two districts that run 5 active days plus 2 catch-up days, so no other district has a row there.',''])",
        tag='rme-days')

    # safety: no stray single-campaign references left
    left = t.count('MDP_FEED.')
    if left:
        print('WARNING: %d residual "MDP_FEED." reference(s) remain' % left)

    io.open(MASTER, 'w', encoding='utf-8', newline='').write(t)
    print('PATCHED', MASTER, 'len', len(t), 'crlf', t.count('\r\n'), 'lf', t.count('\n'))
    print('residual MDP_FEED. refs:', left)


if __name__ == '__main__':
    main()
