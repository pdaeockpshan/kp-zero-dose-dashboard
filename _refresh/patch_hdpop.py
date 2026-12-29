"""Move the header scope prose behind a click popover.

Applies to index.html, the master; _refresh/push_master.py carries it to preview.html,
public/index.html and the internal build. The owner asked on 29-Dec-2026: "make pop over from
the description under KP polio and Synergy dashboard ... It is currently covering lot of space."

Mechanism: the ~1,000-character <div class="sub"> provenance line keeps its bytes untouched inside
a .hds wrapper and only gains display:none, so the refresh patches that rewrite those sentences
still find their anchors. One pill button in the header hands that node to the existing
ntOpen/ntClose note popover (the machinery _refresh patched in for long .hint/.note/.cap blocks),
which is why outside-click, Escape, resize and scroll already close it and the print rules that
hide .hdr hide the trigger with it. ntOpen gains an optional width argument so this panel can be
wider than the 560px default without forking the function. The panel styles key off .hds, never
off a class on #ntpop: ntOpen reuses that one element for every note in the app and never clears
state, so a panel-level marker would leak the chip styling onto the next section note opened.
"""
import hashlib
import os
import re
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_hdpop.html'
SUB_OLD = '<div class="sub">'
SUB_NEW = ('<button type="button" class="ntbtn hdbtn" id="hdBtn" aria-haspopup="dialog" aria-expanded="false">'
           '<span class="bi" aria-hidden="true"></span>Scope &amp; sources'
           '<span class="hchev" aria-hidden="true"></span></button>\n'
           '<div class="sub" id="hdesub"><div class="hds">')
SUBEND_OLD = '</div></header>'
SUBEND_NEW = '</div></div></header>'
CSS_AT = '<style id="tnStyle">'
JS_AT = '</body></html>'
NT_OLD = ['function ntOpen(btn,src){',
          'const w=Math.min(560,window.innerWidth-20)']
NT_NEW = ['function ntOpen(btn,src,px){',
          'const w=Math.min(px||560,window.innerWidth-20)']

CSS = """<style id="hdStyle">
/* The header line under the h1 is provenance, not a headline: campaign vintages, which return
   each digitization figure comes from, validation counts, the EPI-MIS window. About a thousand
   characters of it sat inline and pushed the first section down, so it now opens on click.
   Nothing is re-worded - #hdesub keeps the prose byte-identical and only stops displaying it,
   which also keeps every _refresh prose patch anchored on those sentences working unchanged. */
#hdesub{display:none}
.hdbtn{all:unset;box-sizing:border-box;display:inline-flex;align-items:center;gap:7px;cursor:pointer;
 margin:2px 0 0;padding:6px 13px;border-radius:var(--radius-pill);background:var(--color-primary-bg);
 border:1px solid var(--gop-line);color:var(--color-primary);font:600 12.5px/1 var(--font-sans);
 transition:background .16s ease,box-shadow .16s ease,transform .16s ease,color .16s ease}
.hdbtn:hover{background:#fff;box-shadow:0 4px 12px rgba(15,92,62,.16);transform:translateY(-1px)}
.hdbtn:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
.hdbtn.on{background:var(--color-primary);border-color:var(--color-primary);color:#fff}
.hdbtn .bi,.hdbtn .hchev{display:inline-grid;place-items:center;width:15px;height:15px}
.hdbtn .bi svg,.hdbtn .hchev svg{width:15px;height:15px}
.hdbtn .hchev{width:12px;opacity:.6;transition:transform .18s ease,opacity .18s ease}
.hdbtn.on .hchev{transform:rotate(180deg);opacity:1}
#ntpop .hds{font-size:12.5px;line-height:1.7;color:var(--color-text)}
#ntpop .hds b{display:inline-block;margin:0 1px;padding:1px 8px;border-radius:var(--radius-pill);
 background:var(--color-primary-bg);color:var(--color-primary);font-size:11.5px;white-space:nowrap}
@media print{#ntpop{display:none!important}}
</style>
"""

JS = """<script id="hdScript">
/* One trigger, one panel. hdBtn calls the same ntOpen the long section notes use, so the
   popover keeps the shared close paths (outside click, Escape, resize, scroll) and the shared
   look instead of growing a second implementation. The icons come from ICO/SVGI, the same
   stroke set the navigation and buttons use. */
(function(){
 var btn=document.getElementById('hdBtn'), src=document.getElementById('hdesub');
 if(!btn||!src||typeof ntOpen!=='function')return;
 try{
  var bi=btn.querySelector('.bi');
  if(bi&&typeof SVGI==='function'&&typeof ICO!=='undefined'&&ICO.book)bi.innerHTML=SVGI(ICO.book);
  var cv=btn.querySelector('.hchev');
  if(cv&&typeof SVGI==='function')cv.innerHTML=SVGI('<path d="m6 9 6 6 6-6"/>');
 }catch(e){}
 btn.onclick=function(){
  if(btn.classList.contains('on')){ntClose();return;}
  ntClose();
  ntOpen(btn,src,640);
 };
})();
</script>
"""


def build(txt):
    if 'id="hdStyle"' in txt or 'id="hdBtn"' in txt:
        raise SystemExit('already patched')
    for nm, want in [(SUB_OLD, 1), (SUBEND_OLD, 1), (CSS_AT, 1), (JS_AT, 1),
                     ('id="hdesub"', 0), ('id="hdBtn"', 0)]:
        got = txt.count(nm)
        if got != want:
            raise SystemExit('anchor %r count=%d (want %d)' % (nm[:32], got, want))
    for nm in NT_OLD:
        if txt.count(nm) != 1:
            raise SystemExit('ntOpen anchor %r count=%d (want 1)' % (nm[:40], txt.count(nm)))

    crlf = '\r\n' in txt

    def eol(s):
        return s.replace('\n', '\r\n') if crlf else s

    head = txt.index(SUB_OLD)
    tail = txt.index('</div></header>', head)
    prose = txt[head + len(SUB_OLD):tail]

    for nm in ['hdBtn', 'hdesub', 'hdStyle', 'hdScript', 'hdbtn', 'hds', 'hchev']:
        print('  NOTE existing refs to %s: %d' % (nm, len(re.findall(r'\b' + re.escape(nm) + r'\b', txt))))

    old_block = SUB_OLD + prose + SUBEND_OLD
    if txt.count(old_block) != 1:
        raise SystemExit('header block not uniquely located')
    txt = txt.replace(old_block, eol(SUB_NEW) + prose + SUBEND_NEW, 1)
    i = txt.index(CSS_AT)
    txt = txt[:i] + eol(CSS) + txt[i:]
    j = txt.index(JS_AT)
    txt = txt[:j] + eol(JS) + txt[j:]
    for old, new in zip(NT_OLD, NT_NEW):
        txt = txt.replace(old, new, 1)

    mk = '<div class="sub" id="hdesub"><div class="hds">'
    if txt.count(mk) != 1 or txt.count('<div class="sub">') != 0:
        raise SystemExit('wrapper not installed')
    k = txt.index(mk) + len(mk)
    if txt[k:txt.index('</div></div></header>', k)] != prose:
        raise SystemExit('scope prose changed - the patch must be byte-lossless')
    if 'function ntOpen(btn,src,px){' not in txt or 'px||560' not in txt:
        raise SystemExit('ntOpen width argument not installed')
    return txt, prose


def main():
    raw = open(TARGET, 'rb').read()
    md5_before = hashlib.md5(raw).hexdigest()
    txt, prose = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    assert b'id="hdStyle"' in payload and b'id="hdScript"' in payload and b'id="hdBtn"' in payload
    assert b'function ntOpen(btn,src,px){' in payload
    if b'hdpop' in payload:
        raise SystemExit('hdpop marker present - it would leak onto section notes via the shared #ntpop')
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    crlf = payload.count(b'\r\n')
    tmp = TARGET + '.hdTmp'
    with open(tmp, 'wb') as fh:
        fh.write(payload)
    chk = open(tmp, 'rb').read()
    if hashlib.md5(chk).hexdigest() != hashlib.md5(payload).hexdigest():
        raise SystemExit('temp write mismatch - original left untouched')
    print('prose=%d chars CRLF=%d size %d -> %d delta %+d'
          % (len(prose), crlf, len(raw), len(payload), len(payload) - len(raw)))
    if '--apply' in sys.argv:
        shutil.copyfile(TARGET, BACKUP)
        os.replace(tmp, TARGET)
        print('APPLIED md5 %s -> %s' % (md5_before[:10], hashlib.md5(payload).hexdigest()[:10]))
    else:
        os.remove(tmp)
        print('DRY-RUN only')


if __name__ == '__main__':
    main()
