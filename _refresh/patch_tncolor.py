"""Colour and pointer feedback for the top-navigation icon tiles.

Applies to index.html, the master; _refresh/push_master.py carries it to preview.html,
public/index.html and the internal build. The owner approved the top bar on 29-Dec-2026 and
asked for this the same day: "Menu style is excellent but i want these icons to be little
colorful and interactive as well".

Mechanism: nothing here picks a colour. Each menu button carries --mc (from TNM) and each
dropdown tab carries --tc (from the rail group class), so these rules only change how the
tile paints and how it answers the pointer - a tinted gradient instead of a flat 11% wash,
an expanding ring and a sheen sweep on hover, a press that sets the tile down, and a heavier
gradient for the open/active state. A menu added to TNM later inherits all of it. Inserted
after the tnStyle block so equal-specificity redeclarations win on document order.
"""
import hashlib
import os
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_tncolor.html'
ANCHOR = '@media print{#topnav{display:none!important}}'

CSS = """<style id="tnColor">
/* ---------- top-nav tiles: tinted depth, ring + sheen on hover, weight on press ---------- */
.tnb .ti,.tnsheet .tab .ti{position:relative;isolation:isolate}
.tnb .ti{
 background:linear-gradient(150deg,color-mix(in srgb,var(--mc) 32%,#fff),color-mix(in srgb,var(--mc) 8%,#fff) 72%);
 color:color-mix(in srgb,var(--mc) 88%,#0b1220);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.8),inset 0 0 0 1px color-mix(in srgb,var(--mc) 22%,transparent),
  0 2px 6px color-mix(in srgb,var(--mc) 16%,transparent)}
.tnb .ti svg{filter:drop-shadow(0 1px 1px color-mix(in srgb,var(--mc) 30%,transparent))}
.tnb .ti::after{content:'';position:absolute;inset:-4px;border-radius:12px;pointer-events:none;opacity:0;
 border:1.5px solid color-mix(in srgb,var(--mc) 45%,transparent);transform:scale(.72);
 transition:opacity .2s ease,transform .3s cubic-bezier(.2,.9,.2,1)}
.tnb .ti::before{content:'';position:absolute;inset:0;border-radius:inherit;pointer-events:none;opacity:0;
 background:linear-gradient(115deg,transparent 32%,rgba(255,255,255,.62) 47%,transparent 62%);
 transform:translateX(-115%)}
.tnb:hover .ti{transform:translateY(-2px) rotate(-10deg) scale(1.14);
 background:linear-gradient(150deg,color-mix(in srgb,var(--mc) 92%,#fff),var(--mc) 52%,color-mix(in srgb,var(--mc) 76%,#000));
 color:#fff;box-shadow:0 8px 18px color-mix(in srgb,var(--mc) 42%,transparent),inset 0 1px 0 rgba(255,255,255,.45)}
.tnb:hover .ti svg{filter:none}
.tnb:hover .ti::after{opacity:1;transform:scale(1)}
.tnb:hover .ti::before{animation:tnglint .6s ease .04s}
.tnb:active .ti{transform:translateY(0) scale(.92);transition-duration:.07s}
.tnb.on .ti,.tnb.act .ti{background:linear-gradient(150deg,color-mix(in srgb,var(--mc) 74%,#fff),var(--mc) 48%,color-mix(in srgb,var(--mc) 82%,#000));
 color:#fff;box-shadow:0 5px 13px color-mix(in srgb,var(--mc) 38%,transparent),inset 0 1px 0 rgba(255,255,255,.4)}
.tnb.on .ti::after,.tnb.act .ti::after{opacity:.9;transform:scale(1);border-color:color-mix(in srgb,var(--mc) 55%,transparent)}
.tnsheet .tab .ti{
 background:linear-gradient(150deg,color-mix(in srgb,var(--tc) 26%,#fff),color-mix(in srgb,var(--tc) 6%,#fff) 74%);
 box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--tc) 20%,transparent)}
.tnsheet .tab:hover .ti{transform:rotate(-12deg) scale(1.18);
 background:linear-gradient(150deg,color-mix(in srgb,var(--tc) 90%,#fff),var(--tc) 55%,color-mix(in srgb,var(--tc) 78%,#000));
 color:#fff;box-shadow:0 6px 14px color-mix(in srgb,var(--tc) 38%,transparent)}
.tnsheet .tab:active .ti{transform:scale(.9);transition-duration:.07s}
.tnsheet .tab.on .ti{background:linear-gradient(150deg,color-mix(in srgb,var(--tc) 70%,#fff),var(--tc) 50%,color-mix(in srgb,var(--tc) 84%,#000));
 color:#fff;box-shadow:0 4px 11px color-mix(in srgb,var(--tc) 36%,transparent),inset 0 1px 0 rgba(255,255,255,.38)}
@keyframes tnglint{0%{transform:translateX(-115%);opacity:0}20%{opacity:.95}100%{transform:translateX(115%);opacity:0}}
@media (prefers-reduced-motion:reduce){
 .tnb .ti::before{display:none}
 .tnb:active .ti,.tnsheet .tab:active .ti{transition-duration:.01ms}}
</style>
"""


def build(txt):
    if 'id="tnColor"' in txt:
        raise SystemExit('already patched')
    if txt.count(ANCHOR) != 1:
        raise SystemExit('anchor %r count=%d (want 1)' % (ANCHOR[:34], txt.count(ANCHOR)))
    crlf = '\r\n' in txt
    payload = CSS.replace('\n', '\r\n') if crlf else CSS
    nl = '\r\n' if crlf else '\n'
    i = txt.index(ANCHOR)
    j = txt.index('</style>', i) + len('</style>')
    txt = txt[:j] + nl + payload + txt[j:]
    if txt.count('id="tnColor"') != 1:
        raise SystemExit('style block not installed once')
    return txt


def main():
    raw = open(TARGET, 'rb').read()
    before = hashlib.md5(raw).hexdigest()
    txt = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    assert b'id="tnColor"' in payload and b'tnglint' in payload
    if txt.count('\n') != txt.count('\r\n'):
        raise SystemExit('mixed line endings introduced')
    tmp = TARGET + '.tnTmp'
    with open(tmp, 'wb') as fh:
        fh.write(payload)
    if hashlib.md5(open(tmp, 'rb').read()).hexdigest() != hashlib.md5(payload).hexdigest():
        raise SystemExit('temp write mismatch - original left untouched')
    print('size %d -> %d delta %+d' % (len(raw), len(payload), len(payload) - len(raw)))
    if '--apply' in sys.argv:
        shutil.copyfile(TARGET, BACKUP)
        os.replace(tmp, TARGET)
        print('APPLIED md5 %s -> %s' % (before[:10], hashlib.md5(payload).hexdigest()[:10]))
    else:
        os.remove(tmp)
        print('DRY-RUN only')


if __name__ == '__main__':
    main()
