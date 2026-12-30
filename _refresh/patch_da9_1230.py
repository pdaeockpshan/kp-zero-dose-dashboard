r"""Detailed-analysis figures: maps and charts on the sheet, in the print, in the Word report.

The owner reads the 30-Dec Word reports and asked for maps and charts in them.  The sheet was all
tables and KPI pills: every number was there but no shape was, so a division reader had to build
the comparison in their head.

Route, and why it is cheap to keep honest:
  * daSheet(F) already returns HTML, daWordRoot() parses that same HTML and daWordXml() walks it,
    so a figure drawn as one inline <svg> reaches the pane, the A4 print and the .docx from the same
    F the tables read.  There is no second fact engine, so a chart cannot disagree with the row
    beside it (the same argument that kept the Word report from being a separate builder).
  * sect() is the single place a section heading is written, so it takes two hooks - daFigHead(n)
    before the body, daFigTail(n) after it - and the nine figure builders live in a registry keyed
    by section number.  No section builder needed editing, and no new numbered badge was invented:
    .da-sn renders as a filled pill, so figures could not be introduced as "section 9".
  * Word cannot hold an inline svg in a hand-written document part, so each figure is rasterised
    offscreen to PNG and embedded as an image part (da_word_figs.js).  A figure that will not
    rasterise prints its caption plus the reason instead of disappearing.

Two data defects the figures forced me to look at, fixed in the same round:
  * TRIG arrays are [band 1 flags, band 2 flags, distinct UCs, UCs with feedback] (proved by
    pendTrig and by the payload's own cols names).  The sheet, the workbook and the deck all
    labelled them Open / Answered / Raised / Closed, which is a different story: "Raised" is the
    distinct-UC tally and "Closed" is a feedback count, neither of which is a state of a trigger.
    All three now name each table's own two bands and say "UCs flagged" / "Feedback filed".
  * Only MPQA and ICM carry a portal feedback field (TRIGFB).  Every other table showed 0 there,
    which reads as "nobody filed feedback"; it now reads "no feedback field".
  * daCampaign had no province comparator, so the round chart had nothing to sit beside.  It is the
    same daBandSet arithmetic summed over every district in the build - never an average of the
    district scores - and it is only used as a comparator column.

Figures added: scope map shaded by the six-channel tier (section 2, over the boundary geometry
KPGEO, district grain and no finer), campaign score by round against the province, tier composition
and HRA band composition, recorded vs covered zero dose by round, core antigen coverage, AFP case
quality and environmental sewage by year, and a triggers figure that draws flags and distinct UCs as
two separate bars so the double count is visible rather than implied.

Usage: python _refresh/patch_da9_1230.py [--dry-run]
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


def nl(s):
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def rep(v, old, new, label):
    o, n = nl(old), nl(new)
    v.require(v.count(o) == 1, '%s: anchor found %d times (expected 1)' % (label, v.count(o)))
    v.require(o != n, '%s: replacement is a no-op' % label)
    v.text = v.text.replace(o, n)
    v.changes.append(label)


def rd(name):
    return io.open(os.path.join(HERE, name), 'r', encoding='utf-8').read().rstrip('\r\n') + '\n'


SECT_OLD = """/* ================= render ================= */
function sect(n,t,sub,body){
  return '<div class="da-sec"><div class="da-sh"><span class="da-sn">'+n+'</span><h3>'+H_(t)+
    (sub?'<small>'+H_(sub)+'</small>':'')+'</div></div>'+(body||'')+'</div>';
}"""

SECT_NEW = """/* ================= render ================= */
/* sect() is the only place a section heading is written, so it is also the only place a figure can
   be hung: daFigHead goes above the body, daFigTail below it, both read DA_F - the same facts
   object the body's tables are being built from.  A section with no entry in the registry gets
   nothing, so adding a figure never leaves an empty numbered block behind. */
function sect(n,t,sub,body){
  return '<div class="da-sec"><div class="da-sh"><span class="da-sn">'+n+'</span><h3>'+H_(t)+
    (sub?'<small>'+H_(sub)+'</small>':'')+'</div></div>'+daFigHead(n)+(body||'')+daFigTail(n)+'</div>';
}"""

CAMP_OLD = """  return {rounds:out,ind:CQ_IND,asof:CQ.asof,preUpdate:CQ.pre_update||''};"""
CAMP_NEW = """  /* The province comparator for the round chart: daBandSet over every district row the round
     carries, which is the same arithmetic the scope column uses, summed one level up.  It is a
     comparator only - the two are never averaged. */
  var PV=daRounds().map(function(rd2){
    var X=cqDist(rd2.ci),R=X.R;
    if(!R.length)return {label:rd2.label,sc:null,cls:'n',nd:0};
    var S=cqSum(R),bs=daBandSet({rd:S.rd,rec:S.rec,fmp:S.fmp,lqp:S.lqp,vp:S.vp,stp:S.stp,
                                 srp:S.srp,zc:S.zc});
    return {label:rd2.label,sc:bs.sc,cls:bs.cls,nd:R.length};
  });
  return {rounds:out,ind:CQ_IND,asof:CQ.asof,preUpdate:CQ.pre_update||'',prov:PV};"""

TRIG_ROW_OLD = """    return {id:x.id,l:x.l,camp:x.camp,rule:x.rule,cols:x.cols,tot:x.tot,scope:s,per:per,
      any:s.some(function(v){return v>0;})};"""
TRIG_ROW_NEW = """    /* TRIGFB is the build's own statement of which registers the portal keeps feedback on: scope
       [3] on any other table is an absent measure, not a zero, so it must not be drawn or read as
       "nobody filed".  cols names this table's own two severity bands. */
    return {id:x.id,l:x.l,camp:x.camp,rule:x.rule,cols:x.cols,tot:x.tot,scope:s,per:per,
      fb:(typeof TRIGFB!=='undefined'&&TRIGFB[x.id])?1:0,
      any:s.some(function(v){return v>0;})};"""

TRIG_RET_OLD = """  return {asof:TRIG.asof,day:TRIG.day,uc:TRIG.uc,scopeNote:TRIG.scopeNote,src:TRIG.src,t:t,missing:false};"""
TRIG_RET_NEW = """  return {asof:TRIG.asof,day:TRIG.day,uc:TRIG.uc,scopeNote:TRIG.scopeNote,src:TRIG.src,t:t,
    fbIds:t.filter(function(x){return x.fb;}).map(function(x){return x.id;}),missing:false};"""

SHEET_A_OLD = """function daSheet(F){
  return daHead(F)+daSecCampaign(F)"""
SHEET_A_NEW = """function daSheet(F){
  /* the whole sheet is built synchronously, so sect() can read its facts from one module var;
     WIN.daWordPack builds 46 sheets in sequence and each one sets this before it renders */
  DA_F=F;
  var out=daHead(F)+daSecCampaign(F)"""

SHEET_B_OLD = """identifier appears in this page.</div>';
}"""
SHEET_B_NEW = """identifier appears in this page.</div>';
  DA_F=null;
  return out;
}"""

PANE_OLD = """  var H=['Trigger','Rule','Open','Answered','Raised','Closed','Province raised'];
  var rows=T.t.map(function(x){
    return ['<b>'+H_(x.l)+'</b> <small class="da-src">'+H_(x.camp)+'</small>',H_(x.rule),
      cnt(x.scope[0]),cnt(x.scope[1]),cnt(x.scope[2]),cnt(x.scope[3]),x.tot?cnt(x.tot[2]):'<span class="da-dim">–</span>'];});"""
PANE_NEW = """  var H=['Trigger','Rule','Flags, first band','Flags, second band','UCs flagged','Feedback filed','Province UCs'];
  var rows=T.t.map(function(x){
    return ['<b>'+H_(x.l)+'</b> <small class="da-src">'+H_(x.camp)+'</small>',H_(x.rule),
      cnt(x.scope[0])+' <small class="da-src">'+H_(x.cols[0])+'</small>',
      cnt(x.scope[1])+' <small class="da-src">'+H_(x.cols[1])+'</small>',
      cnt(x.scope[2]),
      x.fb?cnt(x.scope[3]):'<span class="da-dim">no feedback field</span>',
      x.tot?cnt(x.tot[2]):'<span class="da-dim">–</span>'];});"""

PANE_SIT_OLD = """      return '<li><b>'+H_(x.l)+'</b> — '+x.per.map(function(p){return H_(DNAME(p.d))+': '+N_(p.v[0])+' open, '+N_(p.v[1])+' answered';}).join('; ')+'</li>';}).join('')+'</ul></div>':
      '<p class="da-ok">No trigger of any type is open inside this scope on this snapshot.</p>'));"""
PANE_SIT_NEW = """      return '<li><b>'+H_(x.l)+'</b> — '+x.per.map(function(p){return H_(DNAME(p.d))+': '+N_(p.v[0])+' '+H_(x.cols[0])+
        ', '+N_(p.v[1])+' '+H_(x.cols[1])+(x.fb?', '+N_(p.v[3])+' of '+N_(p.v[2])+' UCs with feedback':'');}).join('; ')+'</li>';}).join('')+'</ul></div>':
      '<p class="da-ok">No trigger of any type fires inside this scope on this snapshot.</p>'));"""

BOOK_OLD = """    S.push({sheet:'Triggers',H:['Trigger','Campaign','Rule','Scope open','Scope answered','Scope raised','Scope closed','Province raised'],
      rows:F.trig.t.map(function(x){return [x.l,x.camp,x.rule,x.scope[0],x.scope[1],x.scope[2],x.scope[3],x.tot?x.tot[2]:null];})});"""
BOOK_NEW = """    S.push({sheet:'Triggers',wrap:['Rule'],wrapWidth:44,
      H:['Trigger','Campaign','Rule','Band 1 name','Band 1 flags','Band 2 name','Band 2 flags',
         'UCs flagged in scope','Feedback filed in scope','Province UCs flagged'],
      rows:F.trig.t.map(function(x){return [x.l,x.camp,x.rule,x.cols[0],x.scope[0],x.cols[1],x.scope[1],
        x.scope[2],x.fb?x.scope[3]:'no feedback field',x.tot?x.tot[2]:null];})});"""

DECK_OLD = """  tbl(s,M,1.84,12.09,[2.70,2.30,1.30,1.44,1.30,1.30,1.75],
    ['Trigger','Rule','Open','Answered','Raised','Closed','Province raised'],
    (F.trig.t||[]).map(function(x){return [x.l,String(x.rule).slice(0,46),N_(x.scope[0]),N_(x.scope[1]),N_(x.scope[2]),N_(x.scope[3]),x.tot?N_(x.tot[2]):'–'];}),8.6);"""
DECK_NEW = """  tbl(s,M,1.84,12.09,[2.28,2.10,2.10,2.10,1.15,1.10,1.26],
    ['Trigger','Rule','First band','Second band','UCs flagged','Feedback','Province UCs'],
    (F.trig.t||[]).map(function(x){return [x.l,String(x.rule).slice(0,46),
      String(x.cols[0]).slice(0,24)+' = '+N_(x.scope[0]),String(x.cols[1]).slice(0,24)+' = '+N_(x.scope[1]),
      N_(x.scope[2]),x.fb?N_(x.scope[3]):'no field',x.tot?N_(x.tot[2]):'–'];}),8.6);"""

WXML_OLD = """function daWordXml(root){
  var B=[];"""
WXML_NEW = """function daWordXml(root,figs){
  var B=[];figs=figs||[];"""

WXML_FIG_OLD = """  function blk(el){
    var c=String(el.className||''),tg=String(el.tagName||'').toLowerCase();"""
WXML_FIG_NEW = """  function figXml(el){
    /* the figure is already a rasterised part by the time we get here (daWordFigs ran first and
       tagged its box); a box that failed still owes the reader its caption and the reason */
    var k=el.getAttribute('data-dxfi'),f=k==null?null:figs[+k],
        cap=el.querySelector('.da-cap'),cp=cap?txt(cap):'';
    if(!f||!f.ok){
      B.push(dxP(dxRun('Figure not embedded'+(f&&f.why?': '+f.why:'')+(cp?' — '+cp:''),
        {sz:8,i:true,color:DW.grey}),{before:90,after:130,line:248}));
      return;
    }
    B.push(dxP(dxImg(f,+k),{before:170,after:20,keep:1,align:'center'}));
    if(cp)B.push(dxP(dxRun(cp,{sz:8,i:true,color:DW.grey}),{before:20,after:150,line:248}));
  }
  function blk(el){
    var c=String(el.className||''),tg=String(el.tagName||'').toLowerCase();"""

WXML_BR_OLD = """    if(/da-kpis/.test(c)){kpis(el);return;}"""
WXML_BR_NEW = """    if(/da-fig/.test(c)){figXml(el);return;}
    if(/da-kpis/.test(c)){kpis(el);return;}"""

RELS_OLD = """var DX_DRELS=DX_XM+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+
  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'+
  '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'+
  '</Relationships>';"""
RELS_NEW = """/* dxDrels() (da_word_figs.js) replaced this constant: the document rels now carry one image
   relationship per embedded figure, so they cannot be a literal any more. */"""

BYTES_OLD = """function daWordBytes(F,title){
  var E=new TextEncoder(),now=new Date().toISOString().slice(0,19)+'Z',"""
BYTES_NEW = """function daWordBytes(F,title){
  /* build the sheet once, rasterise its figures, then write the document around them */
  var root=daWordRoot(F);
  return daWordFigs(root).then(function(figs){return daWordDoc(F,title,root,figs);});
}
function daWordDoc(F,title,root,figs){
  var E=new TextEncoder(),
      pics=(figs||[]).filter(function(f){return f.ok;}),
      ct=DX_CT.replace('</Types>',
        (pics.length?'<Default Extension="png" ContentType="image/png"/>':'')+'</Types>'),
      now=new Date().toISOString().slice(0,19)+'Z',"""

BYTES_XML_OLD = """        daWordXml(daWordRoot(F))+"""
BYTES_XML_NEW = """        daWordXml(root,figs)+"""

BYTES_FILES_OLD = """  return dxZip([
    {n:'[Content_Types].xml',b:E.encode(DX_CT)},
    {n:'_rels/.rels',b:E.encode(DX_RELS)},
    {n:'docProps/core.xml',b:E.encode(core)},
    {n:'word/document.xml',b:E.encode(doc)},
    {n:'word/_rels/document.xml.rels',b:E.encode(DX_DRELS)},
    {n:'word/styles.xml',b:E.encode(DX_STYLES)},
    {n:'word/footer1.xml',b:E.encode(dxFooter(foot))}
  ]);
}"""
BYTES_FILES_NEW = """  var files=[
    {n:'[Content_Types].xml',b:E.encode(ct)},
    {n:'_rels/.rels',b:E.encode(DX_RELS)},
    {n:'docProps/core.xml',b:E.encode(core)},
    {n:'word/document.xml',b:E.encode(doc)},
    {n:'word/_rels/document.xml.rels',b:E.encode(dxDrels(figs||[]))},
    {n:'word/styles.xml',b:E.encode(DX_STYLES)},
    {n:'word/footer1.xml',b:E.encode(dxFooter(foot))}];
  pics.forEach(function(f){files.push({n:'word/media/'+f.name,b:f.b});});
  return dxZip(files);
}"""

CSS_ANCHOR = ".da-two{display:grid;grid-template-columns:1fr 1fr;gap:10px}"
PRINT_ANCHOR = "body.daprint .da-tbl{font-size:10px}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    figs = rd('da_figs.js')
    wfigs = rd('da_word_figs.js')
    css = rd('da_fig_css.txt')

    v = dashpatch.Variant(MASTER, 'index.html')

    v.require('function daSheet(F){' in v.text, 'pdax: the detailed-analysis module is missing')
    v.require('var DX_FSS=2' not in v.text, 'pdax figures: already patched')

    # 1 · stylesheet: figure plate, caption, print sizing
    rep(v, CSS_ANCHOR, CSS_ANCHOR + '\n' + css.rstrip('\n'),
        'css: .da-fig plate, inline svg sizing and .da-cap')
    rep(v, PRINT_ANCHOR, PRINT_ANCHOR + '\n body.daprint .da-fig{margin:7px 0 0;padding:5px 6px 4px}'
        ' body.daprint .da-cap{font-size:8.6px}',
        'css: the A4 print keeps a figure off a page break and shrinks its caption')

    # 2 · the figures themselves, then the two hooks that hang them
    rep(v, SECT_OLD, nl(figs).rstrip('\n') + '\n\n' + nl(SECT_NEW),
        'render: nine inline-svg figure builders + sect() head/tail hooks')
    rep(v, SHEET_A_OLD, SHEET_A_NEW, 'daSheet: publish the facts object sect() reads figures from')
    rep(v, SHEET_B_OLD, SHEET_B_NEW, 'daSheet: return the built sheet and clear DA_F')

    # 3 · facts the figures need that the tables did not
    rep(v, CAMP_OLD, CAMP_NEW, 'daCampaign: province comparator per round for the score chart')
    rep(v, TRIG_ROW_OLD, TRIG_ROW_NEW, 'daTrig: which registers carry a portal feedback field')
    rep(v, TRIG_RET_OLD, TRIG_RET_NEW, 'daTrig: fbIds for the caption')

    # 4 · the four trigger labels that named a band a state
    rep(v, PANE_OLD, PANE_NEW, 'sheet: the trigger table names each band instead of Open/Answered')
    rep(v, PANE_SIT_OLD, PANE_SIT_NEW, 'sheet: the where-they-sit line, same relabel')
    rep(v, BOOK_OLD, BOOK_NEW, 'workbook: the Triggers sheet, same relabel, bands named in cells')
    rep(v, DECK_OLD, DECK_NEW, 'deck: the trigger slide, same relabel')

    # 5 · Word: rasterise, embed, and never drop a caption when a figure fails
    rep(v, RELS_OLD, RELS_NEW, 'word: document rels move from a constant into dxDrels()')
    rep(v, WXML_OLD, WXML_NEW, 'word: daWordXml takes the rasterised figure list')
    rep(v, WXML_FIG_OLD, WXML_FIG_NEW, 'word: figXml() writes a figure paragraph')
    rep(v, WXML_BR_OLD, WXML_BR_NEW, 'word: the blk dispatcher takes .da-fig')
    rep(v, BYTES_OLD, BYTES_NEW, 'word: daWordBytes chains root -> figures -> document')
    rep(v, BYTES_XML_OLD, BYTES_XML_NEW, 'word: the document part reuses the built root')
    rep(v, BYTES_FILES_OLD, BYTES_FILES_NEW, 'word: media parts join the package')
    rep(v, 'function daWordXml(root,figs){',
        wfigs.rstrip('\n') + '\n\nfunction daWordXml(root,figs){',
        'word: dxRaster/daWordFigs/dxImg/dxDrels before their first caller')

    dashpatch.assert_crlf(v)

    for c in v.changes:
        print('   +', c)
    print('chars: %.3f -> %.3f M (%+d)'
          % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'bare LF:',
          v.text.count('\n') - v.text.count('\r\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    print('figure builders:', v.text.count('function daFig'))
    print('sect hooks:', v.text.count("+daFigHead(n)+(body||'')"))
    print('DX_DRELS left:', v.text.count('DX_DRELS'))
    print('Open/Answered left:', v.text.count("'Open','Answered'"))
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
