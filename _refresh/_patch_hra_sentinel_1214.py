# CRLF-safe patch: HRA sentinel (12 designated districts) labels, export filenames,
# scoped filled-sheet / blank-template exports, and the Present-tab bDiv default.
import ast, os, sys

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html')
raw = open(P, encoding='utf-8', newline='').read()
assert raw.count('\r\n') == raw.count('\n'), 'not pure CRLF'
assert raw.count('\r') == raw.count('\r\n'), 'lone CR present'
src = raw.replace('\r\n', '\n')

FAILS = []
APPLIED = []

def R(old, new, count=1):
    n = src.count(old)
    if n != count:
        FAILS.append((n, count, old[:100]))
        return
    APPLIED.append(old.split('\n')[0][:90])
    globals()['src'] = src.replace(old, new, count)

# 1. Sentinel display label + filename token helpers (non-colliding names)
R(
"const dsDesigLabel=()=>dsDesigCount()===12?'12 designated districts':dsDesigCount()+' designated districts';",
"const dsDesigLabel=()=>dsDesigCount()===12?'12 designated districts':dsDesigCount()+' designated districts';\n"
"/* DESIG12-EXPORT-PATCH */\n"
"const desigDisp=v=>v==='__DESIG12__'?dsDesigLabel():String(v==null?'':v);\n"
"const desigFile=v=>v==='__DESIG12__'?'12_designated_districts':String(v==null?'':v).replace(/[^A-Za-z0-9]+/g,'_').replace(/^_+|_+$/g,'');"
)

# 2. HRA scope helpers + scoped title/filename stem
R(
"const hrtTitle=()=>'HRA UC Level '+hrtSlug();",
"const hrtScopeSel=()=>{const dv=el('hrtDiv')?el('hrtDiv').value:'',dd=el('hrtDist')?el('hrtDist').value:'';return {dv:dv,dd:dd};};\n"
"const hrtScopeLbl=()=>{const S=hrtScopeSel();return S.dd?desigDisp(S.dd):(S.dv?S.dv+' division':'');};\n"
"const hrtTitle=()=>{const S=hrtScopeSel();return 'HRA UC Level '+hrtSlug()+(S.dv?'_'+desigFile(S.dv):'')+(S.dd?'_'+desigFile(S.dd):'');};"
)

# 3. HRA coverage note (published workbook path): sentinel label
R(
"   +(dv||dd?' Scope: <b>'+esc(dd||dv)+'</b>.':'')};}",
"   +(dv||dd?' Scope: <b>'+esc(dd?desigDisp(dd):dv)+'</b>.':'')};}"
)

# 4. HRA coverage note (register path): sentinel label
R(
"   +(dv||dd?' Scope: <b>'+esc(dd||dv)+'</b>.':'')",
"   +(dv||dd?' Scope: <b>'+esc(dd?desigDisp(dd):dv)+'</b>.':'')"
)

# 5. HRA coverage CSV filename
R(
" csvDownload('HRA_coverage_'+(C.dv?C.dv+'_':'')+(C.dd?C.dd+'_':'')+hrtSlug()+'.csv',H,rows);}",
" csvDownload('HRA_coverage_'+(C.dv?desigFile(C.dv)+'_':'')+(C.dd?desigFile(C.dd)+'_':'')+hrtSlug()+'.csv',H,rows);}"
)

# 6. HRA at a glance hint lead
R(
" const lead=(X.scope?'<b>'+esc(X.sdv||'All divisions')+(X.sdd?' / '+esc(X.sdd):'')\n"
"  +' selected:</b> ':'')+'<b>'+fmt(X.n)+' councils in '+fmt(X.nd)+' district'",
" const lead=(X.scope?'<b>'+esc(X.sdd&&X.sdv?X.sdv+' / '+desigDisp(X.sdd):X.sdd?desigDisp(X.sdd):(X.sdv||'All divisions'))+' selected:</b> ':'')+'<b>'+fmt(X.n)+' councils in '+fmt(X.nd)+' district'"
)

# 7. District map subtitle + image base filename
R(
"   +' \\u00b7 '+(X.sdd?X.sdd:X.sdv?X.sdv+' division':'KP, all '+X.nd+' districts with a reading'),\n"
"  base:('HRA_district_map_'+(mk==='mean'?'score':'highrisk')+'_'+(X.sdd||X.sdv||'KP')+'_'",
"   +' \\u00b7 '+(X.sdd?desigDisp(X.sdd):X.sdv?X.sdv+' division':'KP, all '+X.nd+' districts with a reading'),\n"
"  base:('HRA_district_map_'+(mk==='mean'?'score':'highrisk')+'_'+(X.sdd?desigFile(X.sdd):X.sdv?desigFile(X.sdv):'KP')+'_'"
)

# 8. District roll-up CSV filename
R(
" csvDownload('HRA_district_rollup_'+(X.sdv?X.sdv+'_':'')+(X.sdd?X.sdd+'_':'')\n"
"  +((X.pub||X.rnd)?X.asof:X.per.slug)+'.csv',H,rows);}",
" csvDownload('HRA_district_rollup_'+(X.sdv?desigFile(X.sdv)+'_':'')+(X.sdd?desigFile(X.sdd)+'_':'')\n"
"  +((X.pub||X.rnd)?X.asof:X.per.slug)+'.csv',H,rows);}"
)

# 9. UC bands CSV filename
R(
"  csvDownload('HRA_UC_bands_'+(b==='all'?'all':lab(+b).replace(/\\s+/g,''))+'_'\n"
"   +(X.sdv?X.sdv+'_':'')+(X.sdd?X.sdd+'_':'')+((X.pub||X.rnd)?X.asof:X.per.slug)+'.csv',hd,rr);};",
"  csvDownload('HRA_UC_bands_'+(b==='all'?'all':lab(+b).replace(/\\s+/g,''))+'_'\n"
"   +(X.sdv?desigFile(X.sdv)+'_':'')+(X.sdd?desigFile(X.sdd)+'_':'')+((X.pub||X.rnd)?X.asof:X.per.slug)+'.csv',hd,rr);};"
)

# 10. Findings helpers + scope token in report/deck filename
R(
"let _HRVRT='',_HRVRD=null;\n"
"function hrvRepSave(){",
"let _HRVRT='',_HRVRD=null;\n"
"const hrvRepFn=ext=>{const D=_HRVRD||{};return 'HRA_findings_'+(D.dv?desigFile(D.dv)+'_':'')+(D.dd?desigFile(D.dd)+'_':'')+(D.slug||hrtSlug())+ext;};\n"
"function hrvRepSave(){"
)
R(
" a.href=u;a.download='HRA_findings_'+((_HRVRD&&_HRVRD.slug)||hrtSlug())+'.txt';",
" a.href=u;a.download=hrvRepFn('.txt');"
)
R(
"  await saveDeck(pptx,'HRA_findings_'+((_HRVRD&&_HRVRD.slug)||hrtSlug())+'.pptx');",
"  await saveDeck(pptx,hrvRepFn('.pptx'));"
)

# 11. Findings report scope line (sentinel display)
R(
" const scope=(D.dv||D.dd?[(D.dv||'All divisions'),(D.dd||'All districts')].join(' / ')\n"
"  :'All divisions and districts')+' \\u00b7 '+D.per",
" const scope=(D.dv||D.dd?(D.dd==='__DESIG12__'&&!D.dv?desigDisp(D.dd):[(D.dv||'All divisions'),(D.dd?desigDisp(D.dd):'All districts')].join(' / '))\n"
"  :'All divisions and districts')+' \\u00b7 '+D.per"
)

# 12. Present tab: sentinel option last, bDiv default + stale-sentinel reset
R(
"el('bDiv').innerHTML='<option value=\"__DESIG12__\">12 designated districts</option>'+brDivs.map(x=>`<option value=\"${esc(x)}\">${esc(x)}</option>`).join('');\n"
"el('bDist').innerHTML=brDists.map(x=>`<option value=\"${esc(x)}\">${esc(x)} (${esc(D2DV[x])})</option>`).join('');\n"
"function syncBriefSelects(){\n"
" if(dsIsDesig())el('bDiv').value='__DESIG12__'; else if(fDiv.value&&brDivs.includes(fDiv.value))el('bDiv').value=fDiv.value; else if(fDist.value&&D2DV[fDist.value])el('bDiv').value=D2DV[fDist.value];\n"
" if(fDist.value&&D2DV[fDist.value])el('bDist').value=fDist.value;\n"
"}",
"el('bDiv').innerHTML=brDivs.map(x=>`<option value=\"${esc(x)}\">${esc(x)}</option>`).join('')+'<option value=\"__DESIG12__\">12 designated districts</option>';\n"
"el('bDist').innerHTML=brDists.map(x=>`<option value=\"${esc(x)}\">${esc(x)} (${esc(D2DV[x])})</option>`).join('');\n"
"let brDesigPick=false;\n"
"function syncBriefSelects(){\n"
" if(dsIsDesig()){el('bDiv').value='__DESIG12__';brDesigPick=false;}\n"
" else if(fDiv.value&&brDivs.includes(fDiv.value)){el('bDiv').value=fDiv.value;brDesigPick=false;}\n"
" else if(fDist.value&&D2DV[fDist.value]){el('bDiv').value=D2DV[fDist.value];brDesigPick=false;}\n"
" else if(el('bDiv').value==='__DESIG12__'&&!brDesigPick)el('bDiv').value=brDivs[0]||'';\n"
" if(fDist.value&&D2DV[fDist.value])el('bDist').value=fDist.value;\n"
"}\n"
"if(el('bDiv'))el('bDiv').onchange=()=>{brDesigPick=el('bDiv').value==='__DESIG12__';};"
)

# 13. HRA tab filter handlers: refresh the note (file name) as well as coverage
R(
"  el('hrtDiv').onchange=()=>{if(el('hrtDist').value==='__DESIG12__')el('hrtDist').value='';hrtPage=0;hrtScope();hrtPaint(hrtVals());hrtCov();hrvRender();};\n"
"  el('hrtDist').onchange=()=>{if(el('hrtDist').value==='__DESIG12__'&&el('hrtDiv').value){el('hrtDiv').value='';hrtScope();}hrtPage=0;hrtPaint(hrtVals());hrtCov();hrvRender();};",
"  el('hrtDiv').onchange=()=>{if(el('hrtDist').value==='__DESIG12__')el('hrtDist').value='';hrtPage=0;hrtScope();hrtPaint(hrtVals());hrtNote();hrvRender();};\n"
"  el('hrtDist').onchange=()=>{if(el('hrtDist').value==='__DESIG12__'&&el('hrtDiv').value){el('hrtDiv').value='';hrtScope();}hrtPage=0;hrtPaint(hrtVals());hrtNote();hrvRender();};"
)

# 14. Filled sheet + blank template exports respect the local filter (incl. sentinel)
R(
"  el('btnHRTBlank').onclick=()=>hrtExport(hrtRoster(false),true);\n"
"  el('btnHRX').onclick=()=>hrtExport(hrtRows,false);",
"  el('btnHRTBlank').onclick=()=>hrtExport(hrtRoster(!!(el('hrtDiv').value||el('hrtDist').value)),true);\n"
"  el('btnHRX').onclick=()=>{const idx=hrtView();hrtExport(idx.map(i=>hrtRows[i]),false);};"
)

# 15. Read-me scope row in the exported workbook
R(
"  add('Compiled after',HRT_P().join(' \\u00b7 '));\n"
"  add('Councils on this sheet',rows.length+(blank?' \\u00b7 blank: only columns A-D are prefilled':''));",
"  add('Compiled after',HRT_P().join(' \\u00b7 '));\n"
"  add('Scope',hrtScopeLbl()||(dsIsDesig()?dsDesigLabel():(fDist.value||DSEL)?dLbl():(fDiv.value?fDiv.value+' division':(DVSEL?[...DVSEL].join(' + ')+' divisions':'')))||'All divisions and districts');\n"
"  add('Councils on this sheet',rows.length+(blank?' \\u00b7 blank: only columns A-D are prefilled':''));"
)

# 16. Tooltips: the two workbooks follow the division / district filter
R(
"id=\"btnHRTBlank\" title=\"The card with the UC roster prefilled in columns A-D and every score cell empty, one worksheet plus a Read-me\">",
"id=\"btnHRTBlank\" title=\"The card for the division / district filter: the UC roster prefilled in columns A-D and every score cell empty, one worksheet plus a Read-me\">"
)
R(
"id=\"btnHRX\" title=\"Every council on this sheet, with all 39 computed columns written as live Excel formulas\">",
"id=\"btnHRX\" title=\"Every council in the division / district filter on this sheet, with all 39 computed columns written as live Excel formulas\">"
)

# 17. Pager and KPI copy: downloads now carry the rows in view
R(
" el('hrtPageNote').textContent=slice.length+' of '+idx.length+' rows on screen \\u00b7 the download '\n"
"  +'always carries all '+hrtRows.length+' rows on the sheet.';}",
" el('hrtPageNote').textContent=slice.length+' of '+idx.length+' rows on screen \\u00b7 the download '\n"
"  +'carries all '+idx.length+' row'+(idx.length===1?'':'s')+' in view.';}"
)
R(
" el('hk1s').textContent=idx.length===hrtRows.length?'every row on this sheet'\n"
"  :fmt(idx.length)+' of '+fmt(hrtRows.length)+' \\u00b7 all '+fmt(hrtRows.length)+' download';",
" el('hk1s').textContent=idx.length===hrtRows.length?'every row on this sheet'\n"
"  :fmt(idx.length)+' of '+fmt(hrtRows.length)+' \\u00b7 '+fmt(idx.length)+' download';"
)

# 18. Card copy: the sheet (not the download) holds every division
R(
"'sheet alone, so one period compiles every division and the download carries them all. Duplicate '",
"'sheet alone, so one period compiles every division and the sheet holds them all. Duplicate '"
)

if FAILS:
    for n, want, old in FAILS:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        print('FAIL count=%d want=%d :: %r' % (n, want, old))
    sys.exit(1)

out = src.replace('\n', '\r\n')
assert '\r\r' not in out, 'double CR'
assert out.count('\r\n') == out.count('\n'), 'newline mismatch after patch'
assert out.count('\r') == out.count('\r\n'), 'lone CR after patch'
assert len(out) > len(raw), 'file shrank'

tmp = P + '.tmp_patch'
with open(tmp, 'w', encoding='utf-8', newline='') as f:
    f.write(out)
os.replace(tmp, P)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
print('OK applied', len(APPLIED), 'replacements; size %d -> %d (+%d)' % (len(raw), len(out), len(out) - len(raw)))
