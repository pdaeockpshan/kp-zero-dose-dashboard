"""Move the front-page photograph strip behind a "Pictorial view" button.

Applies to index.html, the master; _refresh/push_master.py carries it to preview.html,
public/index.html and the internal build. The owner asked on 29-Dec-2026: "all the pictures
should go under a button called pictorial view instead of showing in on front page, just one
main picture is enough rest there should be a button at the bottom for pictorial view or
gallery and all the pictures should go in it".

Mechanism: the nine <figure> blocks stay exactly where they are in the file - the patch only
wraps the existing <div class="hphotos"> in a hidden dialog and puts a trigger button where the
strip used to sit, so no base64 payload is read, re-encoded or re-emitted (each figure is
100-300 KB of it). The figures keep their class, so the click-to-enlarge wiring at L11411 binds
unchanged and the #hpLb lightbox (z-index 70) still opens above this dialog (64). Escape closes
the lightbox first: the handler checks #hpLb before closing the gallery. The photograph count in
the button label is read from the DOM, never typed. The one main picture the owner wants kept is
the hero's own --hbg background at L316, which this patch does not touch.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_gallery.html'
PHOTOS = '<div class="hphotos">'
CSS_AT = '<style id="hdStyle">'
JS_AT = '</body></html>'
# ICO maps an icon name to its svg path; TABICO maps a tab key to an icon name. The camera path
# belongs in ICO - kxInit and tnIco both end at SVGI(ICO[name]). The 'table' entry is the last one
# in the ICO literal, so its closing path string is the anchor.
CAMERA = ('<rect x="2.5" y="6.5" width="19" height="13.5" rx="3.2"/>'
          '<path d="M8.2 6.5 9.9 4h4.2l1.7 2.5"/><circle cx="12" cy="13.2" r="3.6"/>')
ICO_AT = "M9 10v10\"/>'};"
ICO_NEW = "M9 10v10\"/>',\n photos:'" + CAMERA + "'};"

TRIGGER = ('<button class="galbtn" id="hpGalBtn" type="button" aria-haspopup="dialog" aria-expanded="false" '
           'title="The front page keeps one main photograph; the rest of the field set opens here">'
           '<span class="gi" aria-hidden="true"></span><span class="gt">Pictorial view</span>'
           '<small class="gc" id="hpGalN">field photographs</small>'
           '<span class="ga" aria-hidden="true"></span></button>\n')
DIALOG_OPEN = ('<div class="gal" id="hpGal" role="dialog" aria-modal="true" aria-label="Pictorial view: field photographs" hidden>\n'
               ' <div class="galcard">\n'
               '  <div class="galhd"><span class="gh"><span class="gi" aria-hidden="true"></span>Pictorial view</span>'
               '<span class="gs">Field photographs from the KP rounds - supervision, deployment, registers and transit '
               'checks. Click any photograph to enlarge it.</span>'
               '<button class="galx" id="hpGalX" type="button" aria-label="Close pictorial view">'
               '<span class="gx" aria-hidden="true"></span>Close</button></div>\n'
               '  <div class="galbd">\n')
DIALOG_CLOSE = '  </div>\n </div>\n</div>\n'

CSS = """<style id="galStyle">
/* The nine field photographs used to sit inline at the foot of the home tab and pushed the
   page out by three rows of images. They now live in a dialog opened from one button in the
   same place; the hero keeps its own single photograph (--hbg at .hero), which is the "one
   main picture" the owner asked to leave on the page. */
.galbtn{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:12px;width:100%;cursor:pointer;
 margin-top:24px;padding:13px 17px;border-radius:16px;border:1px solid var(--gop-line);
 background:linear-gradient(135deg,#fff,var(--color-primary-bg));color:var(--color-primary);
 font:700 13.5px/1.25 var(--font-sans);
 transition:transform .16s ease,box-shadow .16s ease,border-color .16s ease,background .16s ease}
.galbtn:hover{transform:translateY(-2px);border-color:var(--color-primary);box-shadow:0 10px 24px rgba(15,92,62,.17)}
.galbtn:active{transform:translateY(0) scale(.995);transition-duration:.07s}
.galbtn:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
.galbtn .gi{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:11px;color:#fff;
 background:linear-gradient(150deg,color-mix(in srgb,var(--color-primary) 72%,#fff),var(--color-primary) 52%,color-mix(in srgb,var(--color-primary) 82%,#000));
 box-shadow:0 4px 10px color-mix(in srgb,var(--color-primary) 34%,transparent),inset 0 1px 0 rgba(255,255,255,.4);
 transition:transform .28s cubic-bezier(.2,.9,.2,1)}
.galbtn .gi svg{width:18px;height:18px}
.galbtn:hover .gi{transform:rotate(-8deg) scale(1.09)}
.galbtn .gc{margin-left:auto;font-weight:600;font-size:12px;color:var(--color-text-secondary)}
.galbtn .ga{display:inline-grid;place-items:center;width:14px;height:14px;opacity:.6;
 transition:transform .2s ease,opacity .2s ease}
.galbtn .ga svg{width:14px;height:14px}
.galbtn.on{background:var(--color-primary);border-color:var(--color-primary);color:#fff}
.galbtn.on .gc{color:rgba(255,255,255,.82)}
.galbtn.on .gi{background:rgba(255,255,255,.2);box-shadow:none}
.galbtn.on .ga{transform:rotate(180deg);opacity:1}
.gal{position:fixed;inset:0;z-index:64;display:flex;align-items:center;justify-content:center;padding:22px;
 background:rgba(8,30,50,.72);animation:galin .18s ease}
.gal[hidden]{display:none}
@keyframes galin{from{opacity:0}to{opacity:1}}
.galcard{width:min(1180px,96vw);max-height:88vh;display:flex;flex-direction:column;overflow:hidden;
 background:#fff;border-radius:18px;box-shadow:0 26px 70px rgba(2,12,27,.45);animation:galup .24s cubic-bezier(.2,.8,.2,1)}
@keyframes galup{from{opacity:0;transform:translateY(14px) scale(.985)}to{opacity:1;transform:none}}
.galhd{display:flex;align-items:center;gap:14px;padding:13px 16px;border-bottom:1px solid var(--color-border-light);
 background:linear-gradient(180deg,#f6faf8,#fff)}
.galhd .gh{display:inline-flex;align-items:center;gap:8px;font:800 15px/1 var(--font-sans);color:var(--color-primary)}
.galhd .gh svg{width:17px;height:17px}
.galhd .gs{flex:1 1 auto;font-size:12.5px;line-height:1.5;color:var(--color-text-secondary)}
.galx{all:unset;box-sizing:border-box;display:inline-flex;align-items:center;gap:6px;cursor:pointer;flex:none;
 padding:7px 14px;border-radius:var(--radius-pill);border:1px solid var(--color-border-light);background:#fff;
 font:700 12.5px/1 var(--font-sans);color:var(--color-text-secondary);
 transition:background .16s ease,color .16s ease,transform .16s ease}
.galx svg{width:13px;height:13px}
.galx:hover{background:var(--color-primary);border-color:var(--color-primary);color:#fff;transform:translateY(-1px)}
.galx:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
.galbd{overflow:auto;padding:14px 16px 18px;background:#fff}
#hpGal .hphotos{margin-top:0;grid-template-columns:repeat(auto-fill,minmax(232px,1fr));gap:14px}
#hpGal .hphotos figure{aspect-ratio:4/3;box-shadow:0 6px 16px rgba(8,30,50,.14)}
#hpGal .hphotos figcaption{font-size:12.5px;padding:24px 12px 10px}
/* Scroll lock, self-releasing: the strip stays inside <section class="pane on" id="p-home">,
   so a body class set by JS would strand overflow:hidden if the tab changed while the dialog was
   open - the page cannot scroll and nothing on screen explains why. Keying the lock off the
   active pane plus the hidden attribute makes the browser drop it the moment either changes. */
body:has(.pane.on #hpGal:not([hidden])){overflow:hidden}
@media (max-width:700px){
 .gal{padding:10px}
 .galcard{max-height:94vh}
 .galhd{flex-wrap:wrap;gap:9px}
 .galhd .gs{flex:1 1 100%;order:3}
 #hpGal .hphotos{grid-template-columns:1fr;grid-auto-flow:row;grid-auto-columns:auto;overflow:visible;
  overscroll-behavior-x:auto;scroll-snap-type:none;-webkit-overflow-scrolling:touch}}
@media print{#hpGal,.galbtn{display:none!important}}
</style>
"""

JS = """<script id="galScript">
(function(){
 var btn=document.getElementById('hpGalBtn'), gal=document.getElementById('hpGal'), x=document.getElementById('hpGalX');
 if(!btn||!gal||!x)return;
 try{
  if(typeof SVGI==='function'&&typeof ICO!=='undefined'){
   var cam=ICO.photos;
   [btn.querySelector('.gi'),gal.querySelector('.gh .gi')].forEach(function(s){if(s&&cam)s.innerHTML=SVGI(cam);});
   var cx=gal.querySelector('.gx');if(cx)cx.innerHTML=SVGI('<path d="M18 6 6 18"/><path d="m6 6 12 12"/>');
   var ga=btn.querySelector('.ga');if(ga)ga.innerHTML=SVGI('<path d="m6 9 6 6 6-6"/>');
  }
 }catch(e){}
 var n=document.getElementById('hpGalN'), figs=gal.querySelectorAll('.hphotos figure');
 if(n)n.textContent=figs.length+' field photographs';
 function open(){gal.hidden=false;btn.classList.add('on');
  btn.setAttribute('aria-expanded','true');x.focus();}
 function close(){gal.hidden=true;btn.classList.remove('on');
  btn.setAttribute('aria-expanded','false');var lb=document.getElementById('hpLb');if(lb)lb.hidden=true;btn.focus();}
 btn.onclick=function(){if(gal.hidden)open();else close();};
 x.onclick=close;
 gal.addEventListener('mousedown',function(e){if(e.target===gal)close();});
 document.addEventListener('keydown',function(e){
  if(e.key!=='Escape'||gal.hidden)return;
  var lb=document.getElementById('hpLb');
  if(lb&&!lb.hidden)return;
  close();},{capture:true});
})();
</script>
"""


def build(txt):
    if 'id="galStyle"' in txt or 'id="hpGal"' in txt:
        raise SystemExit('already patched')
    for nm, want in [(PHOTOS, 1), (CSS_AT, 1), (JS_AT, 1), (ICO_AT, 1),
                     ('id="hpGal"', 0), ('id="hpGalBtn"', 0)]:
        got = txt.count(nm)
        if got != want:
            raise SystemExit('anchor %r count=%d (want %d)' % (nm[:34], got, want))
    crlf = '\r\n' in txt

    def eol(s):
        return s.replace('\n', '\r\n') if crlf else s

    head = txt.index(PHOTOS)
    close = txt.index('</div>', head) + len('</div>')
    strip = txt[head:close]
    figs = strip.count('</figure>')
    if txt.count(PHOTOS) != 1 or '</figure>' not in strip:
        raise SystemExit('photograph strip not located')
    if strip.count('<figure>') != figs:
        raise SystemExit('unbalanced <figure>/</figure> in the strip read')
    print('  strip: %d figures, %d chars, %d base64 payloads'
          % (figs, len(strip), strip.count('base64,')))
    if figs < 1 or strip.count('base64,') != figs:
        raise SystemExit('strip read looks wrong - refusing to move it')

    for nm in ['hpGal', 'galbtn', 'galcard', 'galbd', 'galhd', 'galStyle', 'galScript',
               'photos', 'hphotos', 'hpLb', 'figcaption']:
        print('  NOTE existing refs to %s: %d' % (nm, txt.count(nm)))

    txt = txt[:head] + eol(TRIGGER + DIALOG_OPEN) + strip + eol(DIALOG_CLOSE) + txt[close:]
    i = txt.index(CSS_AT)
    txt = txt[:i] + eol(CSS) + txt[i:]
    j = txt.index(JS_AT)
    txt = txt[:j] + eol(JS) + txt[j:]
    txt = txt.replace(ICO_AT, eol(ICO_NEW), 1)

    if txt.count('<div class="hphotos">') != 1:
        raise SystemExit('strip moved twice or not at all')
    if txt.count('id="hpGal"') != 1 or txt.count('id="hpGalBtn"') != 1:
        raise SystemExit('gallery markup not installed once')
    k = txt.index('<div class="hphotos">')
    if txt[k:k + len(strip)] != strip:
        raise SystemExit('photograph bytes changed - the patch must not touch base64')
    if "photos:'<rect" not in txt or txt.count("zreg:'table'") != 1:
        raise SystemExit('ICO.photos not installed')
    return txt, strip


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt, strip = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    for nm in [b'id="galStyle"', b'id="galScript"', b'id="hpGalBtn"', b'id="hpGal"', b'ICO.photos']:
        assert nm in payload, nm
    if b'base64,' in strip.encode('utf-8'):
        assert payload.count(b'base64,') == raw.count(b'base64,')
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.galTmp'
    with open(tmp, 'wb') as fh:
        fh.write(payload)
    if hashlib.md5(open(tmp, 'rb').read()).hexdigest() != hashlib.md5(payload).hexdigest():
        raise SystemExit('temp write mismatch - original left untouched')
    print('size %d -> %d delta %+d  base64 refs %d -> %d'
          % (len(raw), len(payload), len(payload) - len(raw), raw.count(b'base64,'), payload.count(b'base64,')))
    if '--apply' in sys.argv:
        shutil.copyfile(TARGET, BACKUP)
        os.replace(tmp, TARGET)
        print('APPLIED md5 %s -> %s' % (before[:10], hashlib.md5(payload).hexdigest()[:10]))
    else:
        os.remove(tmp)
        print('DRY-RUN only')


if __name__ == '__main__':
    main()
