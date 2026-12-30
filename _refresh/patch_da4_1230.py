r"""Detailed-analysis / EPI export round (30-Dec-2026).

Three fixes the owner asked for, all in the master only — no stamp move, no variant sync:

  1. the "Gaps and caveats" sheet in the Detailed analysis workbook printed one long sentence per
     row with no wrap and a 46-char column, so it read as clipped junk. It now wraps.
  2. the EPI antigen-wise coverage downloads lost every on-screen band colour. xlSheet now accepts
     opt-in band / delta / wrap switches and the three coverage callsites switch them on; every
     other download is byte-identical.
  3. the ES table in the Detailed analysis report now jumps to a new year-wise sewage card in
     Surveillance quality, which is the only place the ESD register can be read district by district.

Usage: python _refresh/patch_da4_1230.py [--dry-run]
"""
import argparse
import io
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '..', 'index.html')


def crlf(block):
    return block.replace('\r\n', '\n').replace('\n', '\r\n')


def nl(s):
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def rep(v, old, new, label):
    o, n = nl(old), nl(new)
    v.require(v.count(o) == 1, '%s: anchor found %d times (expected 1)' % (label, v.count(o)))
    v.require(o != n, '%s: replacement is a no-op' % label)
    v.text = v.text.replace(o, n)
    v.changes.append(label)


# ------------------------------------------------------------------ 1. css
CSS = """.da-jwrap{display:flex;align-items:center;gap:7px;flex-wrap:wrap;margin-top:6px}
.da-jump{display:inline-flex;align-items:center;gap:5px;font:600 11px var(--font-sans);color:var(--color-primary);background:#fff;border:1px solid var(--color-border);border-radius:8px;padding:4px 9px;cursor:pointer;text-align:left}
.da-jump:hover{border-color:var(--color-primary);background:#f5f3ff}
.da-jump:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
.da-jump [data-ic]{display:inline-flex;opacity:.75}
.da-jump [data-ic] svg{width:12px;height:12px}
@keyframes dahit{0%,50%{box-shadow:0 0 0 3px rgba(91,33,182,.5)}100%{box-shadow:0 0 0 3px rgba(91,33,182,0)}}
.dahit{animation:dahit 2.8s ease-out;border-radius:12px}
#esYearCard>.tblhdr>div{max-width:62%}
/* the card is only worth the reader's time when a district in scope has a sample to read */
#p-surv:not(.es-on) #esYearCard{display:none}"""

CSS_PRINT = " body.daprint .da-jump{display:none} body.daprint .dahit{animation:none}"

# ------------------------------------------------------------------ 2. xlSheet
XLHEAD = r"""// The on-screen coverage cells are coloured by colE / bandE; the workbook used to drop that
// entirely, so a downloaded table could not be read the way the same table reads on the page.
// Same thresholds, but a pale fill with dark ink — the solid band colour swallows black text.
// A caller opts columns in by header name (or passes band:true for every % column), so no
// download that does not ask for this changes shape at all.
const XLBAND={over:['FFF3EEFF','FF5B21B6'],ok:['FFEAFBF0','FF15803D'],low:['FFFEF4E0','FFB45309'],bad:['FFFDEDED','FFB91C1C']};
function xlBand(p){return (p==null||!isFinite(p))?null:p>110?XLBAND.over:p>=90?XLBAND.ok:p>=80?XLBAND.low:XLBAND.bad;}
function xlCols(sp,key,H){const x=sp[key];
 if(x===true)return H.map(()=>true);
 if(!Array.isArray(x))return H.map(()=>false);
 return H.map(h=>x.some(y=>String(y).trim()===String(h).trim()));}
"""

XLDEC_TAIL = r"""
 const xB=xlCols(sp,'band',H).map((b,j)=>b&&pct[j]);
 const xD=xlCols(sp,'delta',H);
 const xW=xlCols(sp,'wrap',H);"""

XLCELL_OLD = """  r.forEach((v,j)=>{const c=row.getCell(j+1);if(v===null)return;
   if(num[j]){c.value=xlNum(v,pct[j]);c.alignment={horizontal:'right'};
    c.numFmt=pct[j]?'0.0"%"':(dec[j]?'#,##0.0#':'#,##0');}
   else c.value=v;});});"""

XLCELL_NEW = """  r.forEach((v,j)=>{const c=row.getCell(j+1);if(v===null)return;
   if(num[j]){const nv=xlNum(v,pct[j]);c.value=nv;
    c.alignment=xW[j]?{horizontal:'right',vertical:'top',wrapText:true}:{horizontal:'right'};
    c.numFmt=pct[j]?'0.0"%"':(dec[j]?'#,##0.0#':'#,##0');
    const bd=xB[j]?xlBand(nv):null;
    if(bd){c.fill={type:'pattern',pattern:'solid',fgColor:{argb:bd[0]}};c.font={bold:true,color:{argb:bd[1]}};}
    else if(xD[j]&&nv){c.font={bold:true,color:{argb:nv>0?'FF15803D':(nv<0?'FFB91C1C':'FF475569')}};}}
   else{c.value=v;if(xW[j])c.alignment={vertical:'top',wrapText:true};}});});"""

XLWIDTH_OLD = "  ws.getColumn(j+1).width=Math.max(9,Math.min(46,w));});"

XLWIDTH_NEW = """  // a wrapped column keeps a reading width and lets the sentence flow instead of clipping at 46
  ws.getColumn(j+1).width=xW[j]?Math.max(24,Math.min(sp.wrapWidth||96,w)):Math.max(9,Math.min(46,w));});"""

XLFILTER_OLD = """ ws.autoFilter={from:{row:1,column:1},to:{row:ws.rowCount,column:H.length}};
 return ws;"""

XLFILTER_NEW = """ ws.autoFilter={from:{row:1,column:1},to:{row:ws.rowCount,column:H.length}};
 // the fills mean nothing without the sentence the on-screen legend already gives, so it ships too
 if(sp.band){const lg=ws.addRow(['Colour key: violet = over 110% (check the target), green = 90% and above, amber = 80% to under 90%, red = below 80%. A blank cell means the figure is not published.']);
  lg.height=18;lg.getCell(1).font={italic:true,size:10,color:{argb:'FF64748B'}};}
 return ws;"""

XLDL_OLD = """function xlsxDownload(name,H,rows){
 if(XLQ){XLQ.push({sheet:xlTab(name),H,rows});return;}
 xlWrite(xlStem(name)+'.xlsx',[{sheet:xlTab(name),H,rows}],false)"""

XLDL_NEW = """function xlsxDownload(name,H,rows,opts){
 // one sheet spec, built here, so the queued (workbook) and direct paths cannot drift apart
 const sp=Object.assign({sheet:xlTab(name),H,rows},opts||{});
 if(XLQ){XLQ.push(sp);return;}
 xlWrite(xlStem(name)+'.xlsx',[sp],false)"""

# ------------------------------------------------------------------ 3. gaps sheet
GAPS_OLD = """  S.push({sheet:'Gaps and caveats',H:['#','Note'],rows:F.gaps.map(function(x,i){return [i+1,x];})});
  return S.map(function(s){
    return {sheet:s.sheet,H:s.H.map(function(h){return String(h==null?'':h);}),
      rows:(s.rows||[]).map(function(r){return r.map(function(c){return c==null?'':c;});})};
  });"""

GAPS_NEW = """  // a caveat is a sentence, not a cell: without wrap the reader sees it clipped at the column edge
  S.push({sheet:'Gaps and caveats',H:['#','Note'],wrap:['Note'],wrapWidth:118,
    rows:F.gaps.map(function(x,i){return [i+1,x];})});
  return S.map(function(s){
    var o={sheet:s.sheet,H:s.H.map(function(h){return String(h==null?'':h);}),
      rows:(s.rows||[]).map(function(r){return r.map(function(c){return c==null?'':c;});})};
    // the layout switches have to survive this normaliser, or the workbook never sees them
    if(s.wrap)o.wrap=s.wrap;if(s.wrapWidth)o.wrapWidth=s.wrapWidth;
    if(s.band)o.band=s.band;if(s.delta)o.delta=s.delta;
    return o;
  });"""

# ------------------------------------------------------------------ 4. EPI callsites
ENX_OLD = "xlsxDownload('EPI_Doses_by_'+(EN==='d'?'District':'UC')+'_'+_slug()+'.csv',H,data);"
ENX_NEW = "xlsxDownload('EPI_Doses_by_'+(EN==='d'?'District':'UC')+'_'+_slug()+'.csv',H,data,{band:true});"
EYX_OLD = "xlsxDownload('EPI_Antigen_Coverage_by_Year_'+_slug()+'.csv',H,data);"
EYX_NEW = ("xlsxDownload('EPI_Antigen_Coverage_by_Year_'+_slug()+'.csv',H,data,"
           "{band:true,delta:['Change 2025 to 2026 (pts)']});")
EXB_OLD = "blocks.forEach(b=>xlSheet(wb,{sheet:b.p.lab,H,rows:b.rows}));"
EXB_NEW = "blocks.forEach(b=>xlSheet(wb,{sheet:b.p.lab,H,rows:b.rows,band:true}));"

# ------------------------------------------------------------------ 5. ES year card
CARD = """<div class="card" id="esYearCard">
<div class="tblhdr"><h3 style="margin:0">Sewage samples and polio positives by year &mdash; district detail</h3><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><span class="cnt" id="cntESY"></span><button class="btn" id="btnESY"><span data-ic="download"></span> Download (CSV)</button><button class="btn" id="btnESYX"><span data-ic="table"></span> Formatted table (Excel)</button></div></div>
<div class="scroll"><table id="tESY"></table></div>
<div class="cap" id="esYHint"></div>
</div>
"""

ESY = r"""// ---------- sewage samples and positives by year (ESY) ----------
// The surveillance quality table carries only "Sewage site: Yes / No", so the year-by-year record in
// the ESD register has no home on the page — the detailed-analysis report shows it for one scope and
// a reader has nowhere to go to compare districts. This card reads the same payload, no new source.
// ESD is district x year -> [samples, positives]. A district it does not list has no record here,
// which is not the same claim as a year with no virus, so the Site column stays and a missing cell is
// a dash, never a zero.
const ESYDV={DIKHAN:'D.I. Khan',PESHAWAR:'Peshawar',BANNU:'Bannu',HAZARA:'Hazara',KOHAT:'Kohat',MALAKAND:'Malakand',MARDAN:'Mardan'};
const esyDv=x=>!x?'':(ESYDV[x]||x.charAt(0)+x.slice(1).toLowerCase());
// set by the detailed-analysis jump so the caption can say which district the reader arrived for
let ESYHL='';
function esyRows(R){
 const Y=(WMETA.es_years||[]).slice();
 const rows=R.map(r=>{const m=ESD[r.d]||{},o={d:r.d,dv:r.dv||(D2DV[r.d]||''),site:!!r.es,rec:Object.keys(m).length>0,ns:0,tp:0};
  Y.forEach(y=>{const v=m[y],n=v?(+v[0]||0):0,p=v?(+v[1]||0):0;
   o['s'+y]=v?n:null;o['p'+y]=v?p:null;o['q'+y]=n?p/n*100:null;
   o.ns+=n;o.tp+=p;});
  o.tq=o.ns?o.tp/o.ns*100:null;return o;});
 return {Y:Y,rows:rows};
}
function renderESY(){
 if(!el('tESY'))return;
 const SC=afpdScope(),R=svPerRows().R.filter(r=>SC.ds.includes(r.d)),G=esyRows(R),Y=G.Y,rows=G.rows;
 const C=[{k:'dv',l:'Division',f:r=>esc(esyDv(r.dv))},
  {k:'d',l:'District',f:r=>'<b>'+esc(DNAME(r.d))+'</b>'+(r.d===ESYHL?' <span class="tag">from report</span>':'')},
  {k:'site',l:'Sewage site',f:r=>r.site?'Yes':'No'}];
 Y.forEach(y=>{
  C.push({k:'s'+y,l:y+' samples',n:1,tt:'Environmental sewage samples tested in '+y,f:r=>r['s'+y]==null?'–':fmt(r['s'+y])});
  C.push({k:'p'+y,l:y+' positive',n:1,tt:'Samples in '+y+' with poliovirus isolated',f:r=>r['p'+y]==null?'–':fmt(r['p'+y])});
  C.push({k:'q'+y,l:y+' positive %',n:1,f:r=>r['q'+y]==null?'–':pc(r['q'+y])});});
 C.push({k:'tp',l:'All-year positives',n:1,f:r=>r.rec?fmt(r.tp):'–'});
 C.push({k:'tq',l:'All-year positive %',n:1,f:r=>r.tq==null?'–':pc(r.tq)});
 const tot={dv:'Total',d:'· '+rows.length+' districts in this scope',site:fmt(rows.filter(r=>r.site).length)+' with a site'};
 Y.forEach(y=>{const a=rows.reduce((s,r)=>s+(r['s'+y]||0),0),b=rows.reduce((s,r)=>s+(r['p'+y]||0),0);
  tot['s'+y]=fmt(a);tot['p'+y]=fmt(b);tot['q'+y]=a?pc(b/a*100):'–';});
 const ns=rows.reduce((s,r)=>s+r.ns,0),tp=rows.reduce((s,r)=>s+r.tp,0);
 tot.tp=fmt(tp);tot.tq=ns?pc(tp/ns*100):'–';
 drawTable('tESY',C,rows,'tp',-1,'No district in this scope has a sewage record in '+Y.join(' / ')+'.',
  {cell:tot});
 const withRec=rows.filter(r=>Y.some(y=>r['s'+y]!=null)).length;
 // a scope whose districts carry no sewage round gets no empty card
 const pz=el('p-surv');if(pz)pz.classList.toggle('es-on',withRec>0);
 el('cntESY').textContent=withRec+' of '+rows.length+' districts with a sample · '+Y[0]+'–'+Y[Y.length-1];
 el('esYHint').innerHTML='<b>'+esc(SC.name)+' · '+Y.length+' years ('+Y[0]+'–'+Y[Y.length-1]+')</b> — samples tested and '
  +'polio-positive samples from the environmental sewage register, read through '+esc(WMETA.es_asof)+'. '
  +'Every district in the Division / District selection is listed; a dash means the register publishes no round '
  +'for that district and year, which is <b>not</b> a zero, and a district with no sewage site contributes nothing. '
  +'The Total row is the roll-up of the districts shown here, not the province figure.'
  +(ESYHL?' <b>Opened from the Detailed analysis report for '+esc(DNAME(ESYHL))+'.</b>':'');
 const EH=['Register','Register read','Division','District','Sewage site']
  .concat(Y.flatMap(y=>[y+' samples',y+' positive',y+' positive %']))
  .concat(['All-year samples','All-year positives','All-year positive %']);
 const EY=r=>['Environmental sewage samples and polio-positive results',WMETA.es_asof,esyDv(r.dv),DNAME(r.d),r.site?'Yes':'No']
  .concat(Y.flatMap(y=>[r['s'+y]==null?'':r['s'+y],r['p'+y]==null?'':r['p'+y],r['q'+y]==null?'':+r['q'+y].toFixed(1)]))
  .concat([r.ns,r.tp,r.tq==null?'':+r.tq.toFixed(1)]);
 const stem='Surveillance_sewage_by_year_'+SC.short+'_'+(Y[0]||'')+'_'+(Y[Y.length-1]||'');
 el('btnESY').onclick=()=>csvRaw(stem+'.csv',EH,rows.map(EY));
 // no band: a positive rate is not a coverage rate, and the coverage thresholds would print 5% red
 el('btnESYX').onclick=()=>xlsxDownload(stem+'.xlsx',EH,rows.map(EY));
 [['btnESY','download'],['btnESYX','table']].forEach(p=>{const b=el(p[0]);if(!b)return;
  const i=b.querySelector('[data-ic]');
  if(i&&!i.innerHTML&&typeof SVGI!=='undefined'&&typeof ICO!=='undefined')i.innerHTML=SVGI(ICO[p[1]]||ICO.download);});
}
// The detailed-analysis ES table is one scope's own cut. This hands the reader to the card above,
// scoped to match: a single-district report also sets the top-bar district, a wider report leaves the
// current selection alone rather than quietly narrowing the whole page.
function daJumpES(d){
 ESYHL=d||'';
 try{if(d&&fDist&&fDist.value!==d){fDist.value=d;if(fTeh)fTeh.value='';cascade();}}catch(e){}
 setTab('surv');
 setTimeout(()=>{const c=el('esYearCard');if(!c)return;
  try{c.scrollIntoView({behavior:'smooth',block:'start'});}catch(e){c.scrollIntoView();}
  c.classList.remove('dahit');void c.offsetWidth;c.classList.add('dahit');
  setTimeout(()=>c.classList.remove('dahit'),3200);},70);
}
"""

ESY_CALL_OLD = " renderSurvW();renderSurDB();"
ESY_CALL_NEW = " renderESY();renderSurvW();renderSurDB();"

JUMP_OLD = """        table(['Year','Samples tested','Polio positive','Positive %','Province samples','Province positive %'],
          (ES.years||[]).map(function(e){return [H_(e.y),cnt(e.sites),cnt(e.pos),num(e.posPct),cnt(e.kpSites),num(e.kpPosPct)];}),'da-sm')+"""

JUMP_NEW = """        table(['Year','Samples tested','Polio positive','Positive %','Province samples','Province positive %'],
          (ES.years||[]).map(function(e){return [H_(e.y),cnt(e.sites),cnt(e.pos),num(e.posPct),cnt(e.kpSites),num(e.kpPosPct)];}),'da-sm')+
        '<div class="da-jwrap"><button type="button" class="da-jump" id="daESJump" title="Open Surveillance quality, where the same register is listed district by district for every year, with CSV and Excel downloads."><span data-ic="layers"></span>Year-wise detail for all districts — Surveillance</button></div>'+"""

WIRE_OLD = """    box.innerHTML=daSheet(F);"""

WIRE_NEW = """    box.innerHTML=daSheet(F);
    daWire(F);"""

WIRE_FN = """// the ES table in this report shows one scope; the button next to it is wired after every render
// because the sheet is rebuilt from scratch each time the scope changes.
function daWire(F){
  var b=el_('daESJump');if(!b)return;
  var k=(F&&F.meta&&F.meta.keys)||[];
  b.onclick=function(){if(typeof daJumpES==='function')daJumpES(k.length===1?k[0]:'');};
  var i=b.querySelector('[data-ic]');
  if(i&&!i.innerHTML&&typeof SVGI!=='undefined'&&typeof ICO!=='undefined')i.innerHTML=SVGI(ICO.layers||ICO.download);
}
"""


def build(dry):
    v = dashpatch.Variant(MASTER, 'index.html')

    rep(v, '.da-gaps li{margin:3px 0}', '.da-gaps li{margin:3px 0}\n' + CSS, 'css: da-jump rules')
    rep(v, ' body.daprint .da-sec,body.daprint .da-blk{break-inside:avoid}',
        ' body.daprint .da-sec,body.daprint .da-blk{break-inside:avoid}' + CSS_PRINT,
        'css: print neutralisation')

    rep(v, 'function xlSheet(wb,sp){', XLHEAD + 'function xlSheet(wb,sp){', 'xl: band palette + column switches')
    rep(v, ' const dec=H.map((h,j)=>num[j]&&data.some(r=>r[j]!==null&&xlNum(r[j],pct[j])%1!==0));',
        ' const dec=H.map((h,j)=>num[j]&&data.some(r=>r[j]!==null&&xlNum(r[j],pct[j])%1!==0));' + XLDEC_TAIL,
        'xl: opt-in columns')
    rep(v, XLCELL_OLD, XLCELL_NEW, 'xl: cell fill / ink / wrap')
    rep(v, XLWIDTH_OLD, XLWIDTH_NEW, 'xl: wrapped column width')
    rep(v, XLFILTER_OLD, XLFILTER_NEW, 'xl: colour key row')
    rep(v, XLDL_OLD, XLDL_NEW, 'xl: xlsxDownload opts')

    rep(v, GAPS_OLD, GAPS_NEW, 'da: gaps sheet wrap + normaliser passthrough')

    rep(v, ENX_OLD, ENX_NEW, 'epi: dose numbers band')
    rep(v, EYX_OLD, EYX_NEW, 'epi: antigen coverage band + delta')
    rep(v, EXB_OLD, EXB_NEW, 'epi: custom workbook band')

    i = v.text.find('id="cntSVW"')
    v.require(i > 0, 'weekly-log card not found')
    j = v.text.rfind('<div class="card">', 0, i)
    v.require(j > 0, 'weekly-log card opening tag not found')
    v.require(v.count(nl(CARD)) == 0, 'es year card already present')
    v.text = v.text[:j] + nl(CARD) + v.text[j:]
    v.changes.append('surv: es year card markup')

    rep(v, '// ---------- AFP surveillance weekly log + line list (SURVW) + MSRM deck ----------',
        crlf(ESY) + '\r\n// ---------- AFP surveillance weekly log + line list (SURVW) + MSRM deck ----------',
        'surv: es year renderer + jump')
    rep(v, ESY_CALL_OLD, ESY_CALL_NEW, 'surv: render hook')
    rep(v, JUMP_OLD, JUMP_NEW, 'da: es jump button')
    rep(v, WIRE_OLD, WIRE_NEW, 'da: wire after render')
    rep(v, 'function daRender(){', WIRE_FN + 'function daRender(){', 'da: daWire')

    dashpatch.assert_crlf(v)
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    v = build(a.dry_run)
    for c in v.changes:
        print('   +', c)
    print('anchor count: %.3f -> %.3f chars (%+d)'
          % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    if a.dry_run:
        print('DRY RUN — nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
