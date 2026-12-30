r"""Detailed-analysis Word export, follow-up (30-Dec-2026), master only.

patch_da6_1230.py put the Word builder in the page and it works — a province download and a
Hangu download both opened as valid .docx (17 tables, 775 rows, all 8 numbered sections, the
privacy footer with its page field). Driving it in the browser showed up three defects:

  A. sect() builds <h3>TITLE<small>sub</small></h3>, and the walker took txt(h3) whole, so every
     Word heading read "1.  Campaign performance, the last six roundscounts pooled across…".
     Take only the h3's own text nodes; the sub already gets its own italic line.

  B. daFileName used scopeSlug(), which for the province prints three district names plus
     "plus34". The roll-up level belongs in the name, not the district list: province -> KP,
     division -> the division, district/custom -> the existing slug.

  C. The hand-written zip stored every part uncompressed. document.xml for the province is
     2.3 MB of WordprocessingML, and daRPr repeated rFonts + a sz pair on all 7,104 runs.
     Fixed twice over: a run now only pays for what differs from docDefaults (Calibri 10 pt),
     and dxZip deflates with CompressionStream('deflate-raw') when the browser has it, falling
     back to store when not. The all-areas pack would otherwise be a ~20 MB download.

Usage: python _refresh/patch_da7_1230.py [--dry-run]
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


def rep_between(v, start, end, new, label):
    """Replace [start .. end) - used where the old text is too long to retype without drift."""
    v.require(v.count(start) == 1, '%s: open marker found %d times' % (label, v.count(start)))
    v.require(v.count(end) == 1, '%s: close marker found %d times' % (label, v.count(end)))
    i = v.text.index(start)
    j = v.text.index(end, i)
    v.require(j > i, '%s: close marker precedes open marker' % label)
    v.require('function ' in v.text[i:j] or '{' in v.text[i:j], '%s: empty region' % label)
    v.text = v.text[:i] + nl(new) + v.text[j:]
    v.changes.append(label)


# ---------------------------------------------------------------------------- A. heading text
SH_OLD = """  function sh(el){
    var n=txt(el.querySelector('.da-sn')),h=txt(el.querySelector('h3')),s=txt(el.querySelector('small'));
"""

SH_NEW = """  function sh(el){
    // sect() nests the sub-line inside the h3, so txt(h3) would glue it onto the heading and
    // repeat it on the line below; read only the heading's own text nodes.
    var n=txt(el.querySelector('.da-sn')),h3=el.querySelector('h3'),s=txt(el.querySelector('small'));
    var h=h3?[].filter.call(h3.childNodes,function(x){return x.nodeType===3;})
              .map(function(x){return x.nodeValue;}).join('').replace(/\\s+/g,' ').trim():'';
"""

# ---------------------------------------------------------------------------- B. file name
NAME_OLD = """function daFileName(F,ext){
  return 'detailed_analysis_'+F.meta.level+'_'+scopeSlug(F)+'_through_'+
    String(F.epi.lastFull||'').replace(/\\s+/g,'')+'_'+stampDate()+'.'+ext;
}"""

NAME_NEW = """function daFileName(F,ext){
  // the roll-up level belongs in the name: province is KP, a division is the division, and only
  // a district or a ticked custom set needs the district slug.
  var sl=F.meta.level==='province'?'KP':
    (F.meta.level==='division'?daSlug(F.meta.div||((F.meta.dvs||[])[0]||'')):scopeSlug(F));
  return 'detailed_analysis_'+F.meta.level+'_'+sl+'_through_'+
    String(F.epi.lastFull||'').replace(/\\s+/g,'')+'_'+stampDate()+'.'+ext;
}"""

# --------------------------------------------------------------------------- C1. lean run props
RPR_NEW = """function dxRPr(o){
  // styles.xml docDefaults is Calibri at 10 pt, so a run only pays for what differs from it -
  // repeating rFonts and sz on every run doubled document.xml.
  var s=Math.round((o.sz||10)*2),x='';
  if(o.b)x+='<w:b/><w:bCs/>';
  if(o.i)x+='<w:i/><w:iCs/>';
  if(o.color)x+='<w:color w:val="'+o.color+'"/>';
  if(o.sp)x+='<w:spacing w:val="'+o.sp+'"/>';
  if(s!==20)x+='<w:sz w:val="'+s+'"/><w:szCs w:val="'+s+'"/>';
  return x?'<w:rPr>'+x+'</w:rPr>':'';
}
"""

# --------------------------------------------------------------------------- C2. deflated zip
ZIP_NEW = """function dxCmp(b){
  // deflate-raw is what a zip method 8 payload is; where the browser has no CompressionStream
  // the caller keeps the stored bytes and method 0, which is still a legal archive.
  if(typeof CompressionStream!=='function'||!b.length)return Promise.resolve(null);
  try{
    var cs=new CompressionStream('deflate-raw'),w=cs.writable.getWriter();
    w.write(b);w.close();
    return new Response(cs.readable).arrayBuffer().then(function(ab){
      var z=new Uint8Array(ab);return z.length<b.length?z:null;},function(){return null;});
  }catch(e){return Promise.resolve(null);}
}
function dxZip(files){
  return Promise.all(files.map(function(f){return dxCmp(f.b);}))
    .then(function(zs){return _dxZip(files,zs);});
}
function _dxZip(files,zs){
  var T=(function(){var t=[],i,k,c;for(i=0;i<256;i++){c=i;for(k=0;k<8;k++)c=(c&1)?(0xEDB88320^(c>>>1)):(c>>>1);t[i]=c>>>0;}return t;})();
  function crc(b){var c=0xFFFFFFFF,i;for(i=0;i<b.length;i++)c=T[(c^b[i])&255]^(c>>>8);return (c^0xFFFFFFFF)>>>0;}
  var d=new Date(),
      dt=((d.getFullYear()-1980)<<9)|((d.getMonth()+1)<<5)|d.getDate(),
      tm=(d.getHours()<<10)|(d.getMinutes()<<5)|(d.getSeconds()>>1),
      E=new TextEncoder(),parts=[],cd=[],off=0,total=0;
  files.forEach(function(f,ix){
    var nm=E.encode(f.n),z=zs[ix],b=z||f.b,m=z?8:0,c=crc(f.b);   // crc is over the raw bytes
    var h=new Uint8Array(30+nm.length),v=new DataView(h.buffer);
    v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint16(6,0x0800,true);
    v.setUint16(8,m,true);v.setUint16(10,tm,true);v.setUint16(12,dt,true);
    v.setUint32(14,c,true);v.setUint32(18,b.length,true);v.setUint32(22,f.b.length,true);
    v.setUint16(26,nm.length,true);v.setUint16(28,0,true);h.set(nm,30);
    parts.push(h,b);cd.push({n:nm,c:c,m:m,s:b.length,u:f.b.length,o:off});
    off+=h.length+b.length;total+=h.length+b.length;
  });
  var cl=0;
  cd.forEach(function(e){
    var h=new Uint8Array(46+e.n.length),v=new DataView(h.buffer);
    v.setUint32(0,0x02014b50,true);v.setUint16(4,20,true);v.setUint16(6,20,true);
    // APPNOTE 4.3.12-4.3.28: flags@8 method@10 time@12 date@14 crc@16 csize@20 usize@24
    // fnlen@28 ... extattr@38 localHeaderOffset@42, name@46. A shifted write here makes the
    // whole archive unreadable, so these offsets are the one thing to re-check after any edit.
    v.setUint16(8,0x0800,true);v.setUint16(10,e.m,true);v.setUint16(12,tm,true);v.setUint16(14,dt,true);
    v.setUint32(16,e.c,true);v.setUint32(20,e.s,true);v.setUint32(24,e.u,true);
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
"""

# --------------------------------------------------------------------------- C3. await the bytes
AW_OLD = """    var bytes=daWordBytes(F,F.meta.name+' — detailed analysis');
    dxSave(bytes,daFileName(F,'docx'),DX_MIME);"""
AW_NEW = """    var bytes=await daWordBytes(F,F.meta.name+' — detailed analysis');
    dxSave(bytes,daFileName(F,'docx'),DX_MIME);"""

PK_OLD = """      files.push({n:it.p+it.n+'.docx',b:daWordBytes(F,F.meta.name+' — detailed analysis')});"""
PK_NEW = """      files.push({n:it.p+it.n+'.docx',b:await daWordBytes(F,F.meta.name+' — detailed analysis')});"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    v = dashpatch.Variant(MASTER, 'index.html')

    rep(v, SH_OLD, SH_NEW, 'pdax word: heading keeps its own text, sub-line stays below')
    rep(v, NAME_OLD, NAME_NEW, 'pdax word: province/division file names carry the roll-up level')

    v.require('function dxCmp(' not in v.text, 'pdax word: dxZip already deflates')
    rep_between(v, 'function dxZip(files){', 'function dxSave(bytes,name,mime){',
                ZIP_NEW, 'pdax word: deflate the parts, keep a store fallback')
    rep_between(v, 'function dxRPr(o){', 'function dxRun(t,o){',
                RPR_NEW, 'pdax word: run properties only say what differs from docDefaults')

    rep(v, AW_OLD, AW_NEW, 'pdax word: await the report bytes')
    rep(v, PK_OLD, PK_NEW, 'pdax word pack: await each report before zipping')
    rep(v, "    dxSave(dxZip(files),fn,'application/zip');",
           "    dxSave(await dxZip(files),fn,'application/zip');",
           'pdax word pack: await the archive')

    dashpatch.assert_crlf(v)

    for c in v.changes:
        print('   +', c)
    print('chars: %.3f -> %.3f M (%+d)'
          % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    print('daZip still single:', v.text.count('function dxZip(') == 1,
          '| _dxZip', v.text.count('function _dxZip('))
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
