r"""Detailed-analysis Word report (30-Dec-2026), master only.

Owner ask (30-Dec-2026): *"first i need a word report just like we prepared for district hangu on
29th December-2026 for all other districts or divisions."*

The Hangu pack was a one-off Python build (hangu_facts.py + hangu_pack.py) with Hangu figures and
expected-value asserts written into it, so it cannot be switched to another district - turning it
into a generator would mean re-deriving every assert for 37 districts. The Detailed analysis tab
already carries a scope-general engine: daFacts(keys) takes any district-key array, and daSheet(F)
renders the verified report from it. So the Word export walks the markup this page already renders
and writes it as WordprocessingML. A figure therefore cannot read differently in the .docx than it
does on screen or in the workbook, and prose added to the page later flows into the report with no
second implementation to keep in step.

Look matches the Hangu pack: A4 portrait, 1.5/1.6 cm margins, Calibri, 13 pt numbered headings with
a bottom rule, header rows in #1F3B57 with white text, first body row shaded #F2F5F8, 8 pt italic
notes in #5A6672, and the same aggregates-only privacy line in the page footer.

Two buttons, because "all other districts or divisions" has both readings:
  * Word report       - the scope on screen (single district, division, province or custom set).
  - Word pack (zip)   - every district, every division and the province, one .docx each, in one
                        download, so nobody has to click 45 times.

Usage: python _refresh/patch_da6_1230.py [--dry-run]
"""
import argparse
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


# ------------------------------------------------------------------ 1. the word builder
WORD_JS = r"""/* ================= word report ================= */
/* The .docx is written from the markup this page already renders, so a figure cannot read
   differently in Word than on screen or in the workbook. No second fact engine lives here. */
var DW={ink:'1F3B57',grey:'5A6672',red:'B01E1E',grn:'1E6B34',amb:'8A6300',band:'F2F5F8',line:'C9D4DE'};
var DW_W=10092;                                    /* A4 portrait less 2 x 1.6cm, twentieths of a point */

function dxEsc(v){
  return String(v==null?'':v).replace(/[\x00-\x08\x0B\x0C\x0E-\x1F]/g,'')
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function dxRPr(o){
  var s=Math.round((o.sz||10)*2),x='<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>';
  if(o.b)x+='<w:b/><w:bCs/>';
  if(o.i)x+='<w:i/><w:iCs/>';
  if(o.color)x+='<w:color w:val="'+o.color+'"/>';
  if(o.sp)x+='<w:spacing w:val="'+o.sp+'"/>';
  x+='<w:sz w:val="'+s+'"/><w:szCs w:val="'+s+'"/></w:rPr>';
  return x;
}
function dxRun(t,o){
  t=String(t==null?'':t);if(!t)return '';
  return '<w:r>'+dxRPr(o||{})+'<w:t xml:space="preserve">'+dxEsc(t)+'</w:t></w:r>';
}
function dxP(inner,o){
  o=o||{};var x='<w:pPr>';
  if(o.keep)x+='<w:keepNext/>';
  if(o.rule)x+='<w:pBdr><w:bottom w:val="single" w:sz="8" w:space="2" w:color="'+DW.ink+'"/></w:pBdr>';
  x+='<w:spacing w:before="'+(o.before||0)+'" w:after="'+(o.after==null?100:o.after)+
     '" w:line="'+(o.line||252)+'" w:lineRule="auto"/>';
  if(o.ind)x+='<w:ind w:left="'+o.ind+'"'+(o.hang?' w:hanging="'+o.hang+'"':'')+'/>';
  if(o.align)x+='<w:jc w:val="'+o.align+'"/>';
  if(o.outline!=null)x+='<w:outlineLvl w:val="'+o.outline+'"/>';
  return '<w:p>'+x+'</w:pPr>'+inner+'</w:p>';
}
function dxTbl(head,body,o){
  o=o||{};
  var n=head.length||1,i,w=[];
  for(i=0;i<n;i++)w.push(i===0&&n>2?1.65:1);
  var tot=0;w.forEach(function(v){tot+=v;});
  var pct=w.map(function(v){return Math.round(5000*v/tot);});
  pct[0]+=5000-pct.reduce(function(a,b){return a+b;},0);
  var dxa=pct.map(function(v){return Math.round(DW_W*v/5000);});
  function cellRun(t){return String(t).indexOf('<w:r')>=0?t:dxRun(t,{});}
  function tr(cells,hdr){
    var x='<w:tr><w:trPr><w:cantSplit/>'+(hdr?'<w:tblHeader/>':'')+'</w:trPr>';
    if(cells.length!==n){                            /* the "nothing filed" row spans the table */
      return x+'<w:tc><w:tcPr><w:tcW w:w="5000" w:type="pct"/><w:gridSpan w:val="'+n+'"/></w:tcPr>'+
        dxP(cells.map(cellRun).join(''),{after:20,line:240,align:o.bAlign})+'</w:tc></w:tr>';
    }
    for(var j=0;j<n;j++)
      x+='<w:tc><w:tcPr><w:tcW w:w="'+pct[j]+'" w:type="pct"/>'+
        (hdr&&o.fill?'<w:shd w:val="clear" w:color="auto" w:fill="'+o.fill+'"/>':'')+
        '<w:vAlign w:val="center"/></w:tcPr>'+
        dxP(cellRun(cells[j]),{after:20,line:240,align:hdr?o.hAlign:o.bAlign})+'</w:tc>';
    return x+'</w:tr>';
  }
  var bd=['top','left','bottom','right','insideH','insideV'].map(function(k){
    return '<w:'+k+' w:val="single" w:sz="4" w:space="0" w:color="'+DW.line+'"/>';}).join('');
  var grid='<w:tblGrid>'+dxa.map(function(v){return '<w:gridCol w:w="'+v+'"/>';}).join('')+'</w:tblGrid>';
  return '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>'+bd+'</w:tblBorders>'+
    '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/>'+
    '<w:top w:w="30" w:type="dxa"/><w:bottom w:w="30" w:type="dxa"/></w:tblCellMar></w:tblPr>'+grid+
    tr(head,true)+body.map(function(r){return tr(r,false);}).join('')+'</w:tbl>'+
    dxP('',{after:60,line:240});
}
function dxZip(files){
  var T=(function(){var t=[],i,k,c;for(i=0;i<256;i++){c=i;for(k=0;k<8;k++)c=(c&1)?(0xEDB88320^(c>>>1)):(c>>>1);t[i]=c>>>0;}return t;})();
  function crc(b){var c=0xFFFFFFFF,i;for(i=0;i<b.length;i++)c=T[(c^b[i])&255]^(c>>>8);return (c^0xFFFFFFFF)>>>0;}
  var d=new Date(),
      dt=((d.getFullYear()-1980)<<9)|((d.getMonth()+1)<<5)|d.getDate(),
      tm=(d.getHours()<<10)|(d.getMinutes()<<5)|(d.getSeconds()>>1),
      E=new TextEncoder(),parts=[],cd=[],off=0,total=0;
  files.forEach(function(f){
    var nm=E.encode(f.n),b=f.b,c=crc(b),h=new Uint8Array(30+nm.length),v=new DataView(h.buffer);
    v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint16(6,0x0800,true);
    v.setUint16(8,0,true);v.setUint16(10,tm,true);v.setUint16(12,dt,true);
    v.setUint32(14,c,true);v.setUint32(18,b.length,true);v.setUint32(22,b.length,true);
    v.setUint16(26,nm.length,true);v.setUint16(28,0,true);h.set(nm,30);
    parts.push(h,b);cd.push({n:nm,c:c,s:b.length,o:off});
    off+=h.length+b.length;total+=h.length+b.length;
  });
  var cl=0;
  cd.forEach(function(e){
    var h=new Uint8Array(46+e.n.length),v=new DataView(h.buffer);
    v.setUint32(0,0x02014b50,true);v.setUint16(4,20,true);v.setUint16(6,20,true);
    // APPNOTE 4.3.12-4.3.28: flags@8 method@10 time@12 date@14 crc@16 csize@20 usize@24
    // fnlen@28 ... extattr@38 localHeaderOffset@42, name@46. A shifted write here makes the
    // whole archive unreadable, so these offsets are the one thing to re-check after any edit.
    v.setUint16(8,0x0800,true);v.setUint16(10,0,true);v.setUint16(12,tm,true);v.setUint16(14,dt,true);
    v.setUint32(16,e.c,true);v.setUint32(20,e.s,true);v.setUint32(24,e.s,true);
    v.setUint16(28,e.n.length,true);v.setUint16(30,0,true);v.setUint16(32,0,true);
    v.setUint16(34,0,true);v.setUint16(36,0,true);v.setUint32(38,0,true);v.setUint32(42,e.o,true);
    h.set(e.n,46);parts.push(h);cl+=h.length;total+=h.length;
  });
  var eo=new Uint8Array(22),v=new DataView(eo.buffer);
  v.setUint32(0,0x06054b50,true);v.setUint16(8,cd.length,true);v.setUint16(10,cd.length,true);
  v.setUint32(12,cl,true);v.setUint32(16,off,true);
  parts.push(eo);total+=22;
  var out=new Uint8Array(total),p=0;
  parts.forEach(function(a){out.set(a,p);p+=a.length;});
  return out;
}
function dxSave(bytes,name,mime){
  var a=document.createElement('a'),b=new Blob([bytes],{type:mime});
  a.href=URL.createObjectURL(b);a.download=name;document.body.appendChild(a);a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},1500);
}
var DX_XM='\ufeff'+'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
var DX_CT=DX_XM+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+
  '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'+
  '<Default Extension="xml" ContentType="application/xml"/>'+
  '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'+
  '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'+
  '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'+
  '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'+
  '</Types>';
var DX_RELS=DX_XM+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+
  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'+
  '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'+
  '</Relationships>';
var DX_DRELS=DX_XM+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+
  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'+
  '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'+
  '</Relationships>';
var DX_STYLES=DX_XM+'<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'+
  '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'+
  '<w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:rPrDefault>'+
  '<w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="252" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'+
  '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'+
  '<w:style w:type="paragraph" w:styleId="Footer"><w:name w:val="footer"/><w:basedOn w:val="Normal"/></w:style>'+
  '</w:styles>';
function dxFooter(txt){
  var o={sz:7.5,color:DW.grey};
  return DX_XM+'<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'+
    '<w:p><w:pPr><w:pStyle w:val="Footer"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'+
    dxRun(txt+' · page ',o)+
    '<w:r>'+dxRPr(o)+'<w:fldChar w:fldCharType="begin"/></w:r>'+
    '<w:r>'+dxRPr(o)+'<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'+
    '<w:r>'+dxRPr(o)+'<w:fldChar w:fldCharType="end"/></w:r>'+
    '</w:p></w:ftr>';
}
function daWordXml(root){
  var B=[];
  function band(c){return /bad/.test(c)?DW.red:/mid/.test(c)?DW.amb:/ok/.test(c)?DW.grn:DW.grey;}
  function inline(node,o){
    o=o||{};var out='',k=node.childNodes,i;
    for(i=0;i<k.length;i++){
      var n=k[i];
      if(n.nodeType===3){out+=dxRun(n.nodeValue,o);continue;}
      if(n.nodeType!==1)continue;
      var tg=String(n.tagName||'').toLowerCase(),c=String(n.className||'');
      if(tg==='button'||tg==='input'||tg==='select'||tg==='script'||tg==='style')continue;
      if(tg==='br'){out+='<w:r>'+dxRPr(o)+'<w:br/></w:r>';continue;}
      var e={};for(var q in o)e[q]=o[q];
      if(tg==='b'||tg==='strong')e.b=true;
      else if(tg==='i'||tg==='em')e.i=true;
      else if(tg==='small')e.sz=Math.max(6.5,(e.sz||10)-1.5);
      if(/da-tag/.test(c)){e.b=true;e.color=band(c);}
      else if(/da-dim/.test(c))e.color=DW.grey;
      else if(/da-bad/.test(c))e.color=DW.red;
      else if(/da-mid/.test(c))e.color=DW.amb;
      else if(/da-ok/.test(c))e.color=DW.grn;
      else if(/da-src/.test(c)){e.sz=7.5;e.i=true;e.color=DW.grey;}
      out+=inline(n,e);
    }
    return out;
  }
  function txt(el){return String((el&&el.textContent)||'').replace(/\s+/g,' ').trim();}
  function tblXml(tb){
    var ths=[].slice.call(tb.querySelectorAll('thead th'));
    if(!ths.length)return '';
    var fs=ths.length>=13?7:(/da-sm/.test(String(tb.className||''))?7.8:8.5);
    var head=ths.map(function(h){return dxRun(txt(h),{b:true,sz:fs,color:'FFFFFF'});});
    var body=[].slice.call(tb.querySelectorAll('tbody tr')).map(function(tr){
      return [].slice.call(tr.children).map(function(td){return inline(td,{sz:fs});});
    });
    if(!body.length)body=[[dxRun('Nothing filed for this scope.',{sz:fs,color:DW.grey})]];
    return dxTbl(head,body,{fill:DW.ink,hAlign:'left',bAlign:'left'});
  }
  function kpis(el){
    var cs=[].slice.call(el.children).map(function(x){
      return [txt(x.querySelector('b')),txt(x.querySelector('span'))];});
    if(!cs.length)return;
    B.push(dxTbl(cs.map(function(c){return dxRun(c[0],{b:true,sz:12.5,color:DW.ink});}),
      [cs.map(function(c){return dxRun(c[1],{sz:7.5,color:DW.grey});})],
      {fill:DW.band,hAlign:'center',bAlign:'center'}));
  }
  function sh(el){
    var n=txt(el.querySelector('.da-sn')),h=txt(el.querySelector('h3')),s=txt(el.querySelector('small'));
    B.push(dxP(dxRun((n?n+'.  ':'')+h,{b:true,sz:13,color:DW.ink}),{before:280,after:40,rule:1,keep:1,outline:0}));
    if(s)B.push(dxP(dxRun(s,{sz:8.5,i:true,color:DW.grey}),{after:90,keep:1}));
  }
  function headXml(el){
    var k=txt(el.querySelector('.da-kick'));
    if(k)B.push(dxP(dxRun(k,{b:true,sz:8,color:DW.ink,sp:14}),{after:60}));
    var h=txt(el.querySelector('h2'));
    if(h)B.push(dxP(dxRun(h,{b:true,sz:21,color:DW.ink}),{after:50,line:240}));
    var s=el.querySelector('.da-sub');
    if(s)B.push(dxP(inline(s,{sz:9,color:DW.grey}),{after:80}));
    var cs=[].map.call(el.querySelectorAll('.da-chips span'),function(x){
      var b=x.querySelector('b'),v=b?txt(b):'';
      return dxRun(v+' ',{b:true,sz:9.5,color:DW.ink})+
             dxRun(txt(x).replace(v,'').trim(),{sz:9.5,color:DW.grey});});
    if(cs.length)B.push(dxP(cs.map(function(c){return c;}).join(dxRun('   ·   ',{sz:9,color:DW.grey})),{after:70}));
    var v=el.querySelector('.da-vint');
    if(v)B.push(dxP(inline(v,{sz:8,color:DW.grey}),{after:130,line:248}));
  }
  function blk(el){
    var c=String(el.className||''),tg=String(el.tagName||'').toLowerCase();
    if(tg==='table'){B.push(tblXml(el));return;}
    if(tg==='ul'||tg==='ol'){
      var i=0;
      [].forEach.call(el.children,function(li){
        i++;var lc=String(li.className||''),
          col=/da-bad/.test(lc)?DW.red:/da-mid/.test(lc)?DW.amb:/da-ok/.test(lc)?DW.grn:null;
        B.push(dxP(dxRun(tg==='ol'?i+'. ':'· ',{sz:9,color:DW.grey})+
          inline(li,{sz:9,color:col||DW.ink}),{after:40,ind:340,hang:200,line:248}));
      });
      return;
    }
    if(tg==='h4'){B.push(dxP(dxRun(txt(el),{b:true,sz:10.5,color:DW.ink}),{before:180,after:50,keep:1,outline:1}));return;}
    if(tg==='h3'||tg==='span'&&/da-sn/.test(c))return;
    if(tg==='p'||tg==='h2'){
      if(tg==='h2'){B.push(dxP(dxRun(txt(el),{b:true,sz:20,color:DW.ink}),{after:50,line:240}));return;}
      var o={sz:9.5,after:70};
      if(/da-ok/.test(c))o.color=DW.grn;else if(/da-bad/.test(c))o.color=DW.red;else if(/da-mid/.test(c))o.color=DW.amb;
      B.push(dxP(inline(el,o),o));return;
    }
    if(/da-jwrap/.test(c)){
      var bt=el.querySelector('.da-jump');
      B.push(dxP(dxRun('On the dashboard this table is a live link: '+(bt?txt(bt):'the year-wise detail')+
        '. It opens the Surveillance section, environmental-sewage card, where the same register is listed '+
        'district by district for every year with its own downloads.',{sz:8,i:true,color:DW.grey}),
        {before:30,after:120,line:248}));
      return;
    }
    if(/da-note/.test(c)){B.push(dxP(inline(el,{sz:8,i:true,color:DW.grey}),{before:40,after:140,line:248}));return;}
    if(/da-foot/.test(c)){B.push(dxP(inline(el,{sz:8,i:true,color:DW.grey}),{before:180,after:0,line:248}));return;}
    if(/da-sh/.test(c)){sh(el);return;}
    if(/da-kpis/.test(c)){kpis(el);return;}
    if(/da-head/.test(c)){headXml(el);return;}
    var kids=[].slice.call(el.children||[]);
    if(kids.length){kids.forEach(blk);return;}
    var t2=txt(el);
    if(t2)B.push(dxP(dxRun(t2,{sz:9.5}),{after:70}));
  }
  [].forEach.call(root.children,function(el){blk(el);});
  return B.join('');
}
function daWordRoot(F){
  var d=document.createElement('div');
  d.innerHTML=daSheet(F);
  return d;
}
function daWordBytes(F,title){
  var E=new TextEncoder(),now=new Date().toISOString().slice(0,19)+'Z',
      foot=F.meta.name+' · detailed analysis · dashboard snapshot '+F.meta.stamp+
           ' · aggregates only, no child, household or monitor identifier',
      doc=DX_XM+'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '+
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'+
        daWordXml(daWordRoot(F))+
        '<w:sectPr><w:footerReference w:type="default" r:id="rId2"/>'+
        '<w:pgSz w:w="11906" w:h="16838"/>'+
        '<w:pgMar w:top="850" w:right="907" w:bottom="850" w:left="907" w:header="400" w:footer="400" w:gutter="0"/>'+
        '<w:cols w:space="708"/><w:docGrid w:linePitch="360"/></w:sectPr></w:body></w:document>',
      core=DX_XM+'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '+
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '+
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'+
        '<dc:title>'+dxEsc(title)+'</dc:title><dc:subject>Detailed analysis</dc:subject>'+
        '<dc:creator>EOC-KP</dc:creator><cp:lastModifiedBy>EOC-KP</cp:lastModifiedBy>'+
        '<cp:keywords>polio; EPI; Khyber Pakhtunkhwa; detailed analysis</cp:keywords>'+
        '<dcterms:created xsi:type="dcterms:W3CDTF">'+now+'</dcterms:created>'+
        '<dcterms:modified xsi:type="dcterms:W3CDTF">'+now+'</dcterms:modified></cp:coreProperties>';
  return dxZip([
    {n:'[Content_Types].xml',b:E.encode(DX_CT)},
    {n:'_rels/.rels',b:E.encode(DX_RELS)},
    {n:'docProps/core.xml',b:E.encode(core)},
    {n:'word/document.xml',b:E.encode(doc)},
    {n:'word/_rels/document.xml.rels',b:E.encode(DX_DRELS)},
    {n:'word/styles.xml',b:E.encode(DX_STYLES)},
    {n:'word/footer1.xml',b:E.encode(dxFooter(foot))}
  ]);
}
function daFileName(F,ext){
  return 'detailed_analysis_'+F.meta.level+'_'+scopeSlug(F)+'_through_'+
    String(F.epi.lastFull||'').replace(/\s+/g,'')+'_'+stampDate()+'.'+ext;
}
function daSlug(s){return String(s||'').replace(/[^A-Za-z0-9]+/g,'_').replace(/^_+|_+$/g,'').toUpperCase();}
var DX_MIME='application/vnd.openxmlformats-officedocument.wordprocessingml.document';

WIN.daWord=async function(){
  var b=el_('daWordBtn'),st=el_('daStatus');
  if(b)b.disabled=true;
  if(st)st.textContent='writing word report…';
  try{
    var F=WIN._daLast||daFacts();
    var bytes=daWordBytes(F,F.meta.name+' — detailed analysis');
    dxSave(bytes,daFileName(F,'docx'),DX_MIME);
    if(st)st.textContent='word report downloaded';
    toast('Word report downloaded for '+F.meta.name);
  }catch(e){
    console.error('detailed analysis word',e);
    if(st)st.textContent='word report failed: '+((e&&e.message)||e);
    if(typeof toast==='function')toast('Word report could not be built');
  }finally{if(b)b.disabled=false;}
};
WIN.daWordPack=async function(){
  var b=el_('daWordAll'),st=el_('daStatus');
  if(b)b.disabled=true;
  try{
    var R=ro(),E=new TextEncoder(),list=[],files=[];
    list.push({p:'',n:'00_Khyber_Pakhtunkhwa_province',keys:R.all.slice(),F:null});
    (R.dv||[]).forEach(function(v){
      if(R.V[v]&&R.V[v].length)list.push({p:'divisions/',n:'division_'+daSlug(v),keys:R.V[v].slice(),F:null});});
    R.all.forEach(function(d){list.push({p:'districts/',n:'district_'+daSlug(d),keys:[d],F:null});});
    var t0=[];
    for(var i=0;i<list.length;i++){
      var it=list[i],F=daFacts(it.keys);
      it.F=F;
      files.push({n:it.p+it.n+'.docx',b:daWordBytes(F,F.meta.name+' — detailed analysis')});
      t0.push([it.p+it.n+'.docx',F.meta.level,F.meta.name,F.meta.nd,F.meta.ucs,
        F.campaign.rounds.filter(function(r){return !r.empty;}).length,
        F.risk.one?F.risk.one.tier:F.risk.worst,
        F.watch&&F.watch.rows&&F.watch.rows[0]?F.watch.rows[0].rk:'']);
      if(st)st.textContent='word pack '+(i+1)+' of '+list.length+'…';
      await new Promise(function(rs){setTimeout(rs,0);});
    }
    var idx='file,roll-up level,scope,districts,union councils,rounds read,six-channel tier,watch-list rank\n'+
      t0.map(function(r){return r.map(function(c){
        var v=String(c==null?'':c);
        return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;}).join(',');}).join('\n');
    files.push({n:'index.csv',b:E.encode(idx)});
    var fn='detailed_analysis_word_pack_'+R.all.length+'_districts_'+
      (R.dv||[]).length+'_divisions_'+stampDate()+'.zip';
    dxSave(dxZip(files),fn,'application/zip');
    if(st)st.textContent='word pack downloaded ('+(files.length-1)+' reports)';
    toast('Word pack downloaded: '+list.length+' reports (every district, every division, province)');
  }catch(e){
    console.error('detailed analysis word pack',e);
    if(st)st.textContent='word pack failed: '+((e&&e.message)||e);
    if(typeof toast==='function')toast('Word pack could not be built');
  }finally{if(b)b.disabled=false;}
};

"""

# ------------------------------------------------------------------ 2. the two buttons
PANE_OLD = '''<button type="button" class="btn" id="daDeckBtn"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3h20"/><path d="M21 3v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3"/><path d="m7 21 5-5 5 5"/></svg>Presentation deck</button>
'''

PANE_NEW = '''<button type="button" class="btn" id="daDeckBtn"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3h20"/><path d="M21 3v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3"/><path d="m7 21 5-5 5 5"/></svg>Presentation deck</button>
<button type="button" class="btn" id="daWordBtn" title="Download this scope as an editable Word report, section for section, in the layout the Hangu pack used"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/></svg>Word report</button>
<button type="button" class="btn" id="daWordAll" title="One Word report for every district, every division and the province, zipped into a single download"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="4" width="20" height="5" rx="1"/><path d="M4 9v9a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9"/><path d="M10 13h4"/></svg>Word pack · all areas</button>
'''

# ------------------------------------------------------------------ 3. wiring
BOOT_OLD = """  var db=el_('daDeckBtn');if(db)db.onclick=WIN.daDeck;
"""

BOOT_NEW = """  var db=el_('daDeckBtn');if(db)db.onclick=WIN.daDeck;
  var wb=el_('daWordBtn');if(wb)wb.onclick=WIN.daWord;
  var wa=el_('daWordAll');if(wa)wa.onclick=WIN.daWordPack;
"""

ANCHOR_OLD = "/* ================= wiring ================= */"


def build(dry):
    v = dashpatch.Variant(MASTER, 'index.html')

    rep(v, ANCHOR_OLD, WORD_JS + ANCHOR_OLD, 'pdax: word builder (docx writer + scope walker)')
    rep(v, PANE_OLD, PANE_NEW, 'pdax pane: Word report and Word pack buttons')
    rep(v, BOOT_OLD, BOOT_NEW, 'pdax boot: wire the two word buttons')

    dashpatch.assert_crlf(v)
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    v = build(a.dry_run)
    for c in v.changes:
        print('   +', c)
    print('chars: %.3f -> %.3f M (%+d)'
          % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
