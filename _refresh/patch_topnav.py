"""Replace the 272px left rail with a sticky top navigation bar.

Applies to index.html, the master; _refresh/push_master.py carries it to
preview.html, public/index.html and the internal build. The owner approved the
look on 29-Dec-2026, so what first shipped as a preview.html prototype is now the
shipped navigation.

Mechanism: the 54 existing <button class="tab" data-tab=...> nodes are *moved* at
boot from the rail into dropdown columns built from TNM, so every badge id
(bHC, bZ1...), the setTab wiring at L7808, the kxInit icon injection and the
navHdr .nhv pills keep working unchanged. The rail keeps class "sidenav" (plus
new "navsrc") so the existing print/daprint/rbprint/pdprint rules that hide
.sidenav hide it too; the sheet also carries "sidenav" so
".sidenav .ngrp.K .nhv" resolves inside it.
"""
import hashlib
import os
import re
import shutil
import sys

TARGET = 'index.html'
BACKUP = '_refresh/_bak_index_pre_topnav.html'
ANCHOR = '<div class="layout">'
RAIL = '<nav class="sidenav" aria-label="Dashboard sections">'
RAIL_NEW = '<nav class="sidenav navsrc" aria-label="Dashboard sections">'

CSS = """
<style id="tnStyle">
/* ---------- prototype: sticky top navigation, replaces the 272px left rail ---------- */
#topnav{display:none}
body.tnmode #topnav{display:block;position:sticky;top:0;z-index:22;max-height:none;overflow:visible;
 background:transparent;border:0;border-radius:0;padding:0;box-shadow:none}
.tnbar{display:flex;align-items:center;gap:3px;background:#fff;border:1px solid var(--color-border-light);
 border-radius:14px;padding:5px 6px;box-shadow:0 2px 12px rgba(15,23,42,.07);
 overflow-x:auto;scrollbar-width:none;transition:box-shadow .2s ease}
.tnbar::-webkit-scrollbar{display:none}
body.tnscrolled .tnbar{box-shadow:0 6px 20px rgba(15,23,42,.15)}
.tnb{--mc:#4338ca;position:relative;flex:none;display:inline-flex;align-items:center;gap:7px;
 padding:7px 11px 8px;border:0;background:transparent;border-radius:10px;cursor:pointer;white-space:nowrap;
 font:600 12.8px/1 var(--font-sans);color:var(--color-text-secondary);
 transition:background .18s ease,color .18s ease,transform .18s ease}
.tnb .ti{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:9px;color:var(--mc);
 background:color-mix(in srgb,var(--mc) 11%,#fff);
 transition:transform .3s cubic-bezier(.2,.9,.2,1),background .2s ease,box-shadow .2s ease}
.tnb .ti svg{width:15px;height:15px}
.tnb:hover{color:var(--mc);background:color-mix(in srgb,var(--mc) 7%,#fff);transform:translateY(-1px)}
.tnb:hover .ti{transform:translateY(-2px) rotate(-8deg) scale(1.1);box-shadow:0 5px 12px color-mix(in srgb,var(--mc) 30%,transparent)}
.tnb:focus-visible{outline:2px solid var(--mc);outline-offset:2px}
.tnb.on{color:var(--mc);background:color-mix(in srgb,var(--mc) 13%,#fff)}
.tnb.on .ti{background:var(--mc);color:#fff;animation:tnbeat .55s ease}
.tnb.act{color:var(--mc)}
.tnb.act::after{content:'';position:absolute;left:12px;right:12px;bottom:2px;height:2px;border-radius:2px;background:var(--mc)}
.tnch{flex:none;width:9px;height:9px;margin-left:-2px;opacity:.5;transition:transform .2s ease,opacity .2s ease}
.tnb.on .tnch{transform:rotate(180deg);opacity:1}
.tnspr{flex:none;width:1px;height:22px;margin:0 4px;background:var(--color-border-light)}
.tnsheet.sidenav{display:none;position:absolute;left:6px;right:6px;top:calc(100% - 3px);z-index:23;
 max-height:min(72vh,640px);overflow:auto;background:#fff;border:1px solid var(--color-border-light);
 border-top:0;border-radius:0 0 16px 16px;padding:12px 12px 14px;box-shadow:0 22px 44px rgba(15,23,42,.18)}
body.tnopen .tnsheet.sidenav{display:grid;grid-template-columns:repeat(var(--cols,1),minmax(0,1fr));
 gap:12px;align-items:start;animation:tnin .2s cubic-bezier(.2,.8,.2,1)}
.tnsheet .tncol{display:none}
body.tnopen .tnsheet .tncol.sh{display:flex;animation:tnin .26s cubic-bezier(.2,.8,.2,1) backwards}
.tnsheet.sidenav .ngrp.cl > .tab,.tnsheet.sidenav .ngrp.cl > .nsub{display:flex}
.tnsheet.sidenav .ngrp.cl{gap:4px;padding:6px}
.tnsheet .ngrp{align-self:start}
.tnsheet .ngrp .nhd{cursor:default;border-bottom:1px dashed color-mix(in srgb,var(--gc) 26%,transparent);
 border-radius:0;margin:0 2px 5px;padding:2px 2px 6px}
.tnsheet .ngrp .nhd:hover{background:none}
.tnsheet .ngrp .nhd:focus-visible{outline:none}
.tnsheet .ngrp .nhd .nht{font-size:11px;color:var(--gc);letter-spacing:.06em}
.tnsheet .ngrp .nhd .nhv:empty{display:none}
.tnsheet .nhd .tnmq{display:none;font-weight:600;opacity:.7}
.tnsheet[data-all="1"] .nhd .tnmq{display:inline}
.tnsheet .tab{width:auto;min-width:0;position:relative}
.tnsheet.sidenav .ngrp:not(.cl) > .tab,.tnsheet.sidenav .ngrp.cl > .tab{
 animation:tndrop .3s cubic-bezier(.2,.8,.2,1) backwards;animation-delay:calc(var(--i,0)*26ms)}
.tnsheet .tab .ti{border-radius:7px;transition:transform .3s cubic-bezier(.2,.9,.2,1),background .18s ease,color .18s ease}
.tnsheet .tab:hover{transform:translateX(3px)}
.tnsheet .tab:hover .ti{background:color-mix(in srgb,var(--tc) 16%,#fff);transform:rotate(-10deg) scale(1.14)}
.tnsheet .tab.on .ti{background:var(--tc);color:#fff;box-shadow:0 3px 9px color-mix(in srgb,var(--tc) 34%,transparent)}
.tnsheet .tab.on .ti svg{animation:tntwirl .7s ease}
.tnsheet .nsub{padding-left:2px}
@keyframes tnin{from{opacity:0;transform:translateY(-7px)}to{opacity:1;transform:none}}
@keyframes tndrop{from{opacity:0;transform:translateY(-4px) scale(.985)}to{opacity:1;transform:none}}
@keyframes tnbeat{0%,100%{transform:none}45%{transform:scale(1.22) rotate(-9deg)}}
@keyframes tntwirl{0%,100%{transform:none}40%{transform:translateY(-3px) rotate(12deg) scale(1.16)}}
body.tnmode .layout{grid-template-columns:minmax(0,1fr)}
body.tnmode .navsrc,body.tnmode .navtog{display:none!important}
body.tnmode .content>.topbar{top:var(--tnh,56px)}
@media (max-width:900px){
 .tnsheet.sidenav{left:0;right:0;top:100%;border-radius:0 0 14px 14px;max-height:74vh}
 .tnb{padding:6px 9px 7px;font-size:12.2px;gap:6px}
 .tnb .ti{width:22px;height:22px}
}
@media (prefers-reduced-motion:reduce){
 .tnsheet.sidenav .ngrp:not(.cl) > .tab,.tnsheet.sidenav .ngrp.cl > .tab,
 body.tnopen .tnsheet.sidenav,body.tnopen .tnsheet .tncol.sh,.tnb.on .ti,.tnsheet .tab.on .ti svg{animation:none}
 .tnb,.tnb .ti,.tnsheet .tab,.tnsheet .tab .ti{transition-duration:.01ms}
}
@media print{#topnav{display:none!important}}
</style>
"""

HTML = """
<nav id="topnav" class="sidenav topnav" aria-label="Dashboard sections">
 <div class="tnbar" id="tnBar"></div>
 <div class="tnsheet sidenav" id="tnSheet"></div>
</nav>
"""

JS = """
<script id="tnScript">
/* ---------- prototype: top navigation, columns built from the existing rail tabs ---------- */
var TNM=[
 {k:'home',ic:'home',lb:'Home',c:'#4338ca',cols:[
  {h:'At a glance',g:'go',ids:['home','summary','export','present']}]},
 {k:'dec',ic:'target',lb:'Decision support',c:'#2f7d6d',cols:[
  {h:'Briefs & decks',g:'hr',ids:['rbrief','pdis','pdax']}]},
 {k:'camp',ic:'flag',lb:'Campaign',c:'#c2410c',cols:[
  {h:'Plan & prepare',g:'hc',ids:['hcamp','cind','cpre','pcra','nid','fipv']},
  {h:'Run & review',g:'hc',ids:['cicm','mdep','cday','er','cpost','c3']},
  {h:'Risk & records',g:'hc',ids:['hrd','hrat','mis','ch']}]},
 {k:'surv',ic:'shield',lb:'Surveillance',c:'#b91c1c',cols:[
  {h:'AFP, quality & risk',g:'hs',ids:['hsurv','afp','surv','watch']}]},
 {k:'epi',ic:'syringe',lb:'EPI',c:'#1d4ed8',cols:[
  {h:'Routine immunisation',g:'he',ids:['hepi','eov','efu','erv']},
  {h:'Transit points',g:'hp',ids:['ptp']}]},
 {k:'sbc',ic:'users',lb:'SBC',c:'#5b4284',cols:[
  {h:'Behaviour change',st:'--gc:#5b4284',ids:['sbc']}]},
 {k:'reg',ic:'table',lb:'Register',c:'#2b4a6f',cols:[
  {h:'UC administration',st:'--gc:#2b4a6f',ids:['ucreg']}]},
 {k:'syn',ic:'layers',lb:'PEI Synergy',c:'#0f766e',cols:[
  {h:'Three questions',g:'hg',ids:['gap','why','closed']},
  {h:'Reported & covered',g:'hz',ids:['hzd','zov','zcmp','zperf','adv','zreg','zins']},
  {h:'Digitized & validated',g:'hz',ids:['overview','compare','followup','notes','vsum','vfu']}]},
 {k:'cross',ic:'chart',lb:'Cross-cutting',c:'#475569',cols:[
  {h:'Combined views',g:'hx',ids:['hx','risk','crit','act']}]},
 {k:'all',ic:'list',lb:'All sections',c:'#0f172a',cols:[],all:1}
];
var TNSICO={nid:'cal'};
var tnCur=null;
function tnIco(k){
 try{return (typeof ICO!=='undefined'&&typeof SVGI!=='undefined'&&ICO[k])?'<span class="ti">'+SVGI(ICO[k])+'</span>':'<span class="ti"></span>';}
 catch(e){return '<span class="ti"></span>';}
}
function tnBuild(){
 var rail=document.querySelector('.navsrc'); if(!rail) throw new Error('rail not found');
 var bar=document.getElementById('tnBar'), sheet=document.getElementById('tnSheet');
 var CHEV='<svg class="tnch" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
 var built=0;
 TNM.forEach(function(m){
  (m.cols||[]).forEach(function(c){
   var d=document.createElement('div');
   d.className='tncol ngrp'+(c.g?' '+c.g:'');
   if(c.st) d.setAttribute('style',c.st);
   d.dataset.tn=m.k; d.dataset.menu=m.lb;
   d.innerHTML='<div class="nhd"><span class="nht"><span class="tnmq">'+m.lb+' \\u00b7 </span>'+c.h+'</span><span class="nhv"></span></div>';
   c.ids.forEach(function(id,i){
    var b=rail.querySelector('.tab[data-tab="'+id+'"]');
    if(!b) throw new Error('missing tab '+id);
    if(b.dataset.moved) throw new Error('tab mapped twice '+id);
    b.dataset.moved='1'; b.style.setProperty('--i',String(i));
    if(!b.querySelector('.ti')){try{var kk=(typeof TABICO!=='undefined')?TABICO[id]:'';
     if(kk) b.insertAdjacentHTML('afterbegin',tnIco(kk));}catch(e){}}
    d.appendChild(b);
   });
   sheet.appendChild(d); built++;
  });
  var t=document.createElement('button');
  t.type='button'; t.className='tnb'+(m.all?' tnball':''); t.dataset.tn=m.k;
  t.style.setProperty('--mc',m.c); t.setAttribute('aria-expanded','false');
  t.innerHTML=tnIco(m.ic)+'<span>'+m.lb+'</span>'+(m.all?'':CHEV);
  if(m.all) bar.appendChild(document.createElement('span')).className='tnspr';
  bar.appendChild(t);
 });
 var left=rail.querySelectorAll('.tab');
 if(left.length) throw new Error('tabs left in rail: '+[].map.call(left,function(b){return b.dataset.tab}).join(','));
 return built;
}
function tnClose(){
 var s=document.getElementById('tnSheet');
 document.body.classList.remove('tnopen');
 [].forEach.call(document.querySelectorAll('.tnb'),function(b){
  b.classList.remove('on'); b.setAttribute('aria-expanded','false')});
 if(s){[].forEach.call(s.querySelectorAll('.tncol.sh'),function(c){c.classList.remove('sh')});
  s.removeAttribute('data-show'); s.removeAttribute('data-all')}
 tnCur=null;
}
function tnShow(k){
 var s=document.getElementById('tnSheet'), nav=document.getElementById('topnav');
 if(!s||!nav) return;
 if(tnCur===k){tnClose();return;}
 tnClose();
 var cols=[].filter.call(s.querySelectorAll('.tncol'),function(c){return k==='all'?true:c.dataset.tn===k});
 if(!cols.length) return;
 var n=1;
 if(k==='all') n=4; else if(k==='camp'||k==='syn') n=3; else if(k==='epi') n=2;
 cols.forEach(function(c,i){c.classList.add('sh');c.style.setProperty('--i',String(i))});
 s.style.setProperty('--cols',String(n));
 s.setAttribute('data-show',k);
 if(k==='all') s.setAttribute('data-all','1');
 document.body.classList.add('tnopen'); tnCur=k;
 tnPills();
 var tr=document.querySelector('.tnb[data-tn="'+k+'"]'); if(!tr) return;
 tr.classList.add('on'); tr.setAttribute('aria-expanded','true');
 var wr=nav.getBoundingClientRect(), rr=tr.getBoundingClientRect();
 var W=n===1?420:n===2?780:n===3?1120:1400;
 if(wr.width>W+24){
  s.style.right='auto'; s.style.width=W+'px';
  s.style.left=Math.round(Math.max(0,Math.min(rr.left-wr.left,wr.width-W-12)))+'px';
 } else{s.style.left='6px'; s.style.right='6px'; s.style.width=''}
}
function tnMark(t){
 [].forEach.call(document.querySelectorAll('.tnb'),function(b){b.classList.remove('act')});
 if(!t) return;
 var owner=document.querySelector('.tncol .tab[data-tab="'+t+'"]');
 if(!owner||!owner.closest) return;
 var c=owner.closest('.tncol'); if(!c) return;
 var b=document.querySelector('.tnb[data-tn="'+c.dataset.tn+'"]');
 if(b) b.classList.add('act');
}
function tnPills(){
 try{if(typeof navHdr==='function')navHdr()}catch(e){}
 try{if(typeof hubBadges==='function')hubBadges()}catch(e){}
}
function tnInit(){
 if(document.body.classList.contains('tnmode')) return 0;
 try{if(typeof TABICO!=='undefined')Object.keys(TNSICO).forEach(function(k){if(!TABICO[k])TABICO[k]=TNSICO[k]})}catch(e){}
 var built=tnBuild();
 document.body.classList.add('tnmode');
 tnPills();
 var bar=document.getElementById('tnBar'), s=document.getElementById('tnSheet'), nav=document.getElementById('topnav');
 try{document.documentElement.style.setProperty('--tnh',(nav.offsetHeight+2)+'px')}catch(e){}
 [].forEach.call(bar.querySelectorAll('.tnb'),function(b){
  b.onclick=function(ev){ev.stopPropagation();tnShow(b.dataset.tn)};
 });
 s.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.tab'))tnClose()});
 document.addEventListener('click',function(e){if(!(e.target.closest&&e.target.closest('#topnav')))tnClose()});
 if(window.matchMedia&&window.matchMedia('(hover:hover) and (min-width:901px)').matches){
  var hov=null;
  [].forEach.call(bar.querySelectorAll('.tnb'),function(b){
   b.onmouseenter=function(){clearTimeout(hov);hov=setTimeout(function(){tnShow(b.dataset.tn)},140)};
  });
  nav.onmouseleave=function(){clearTimeout(hov);hov=setTimeout(tnClose,240)};
 }
 document.addEventListener('keydown',function(e){
  if(e.key==='Escape'&&tnCur){tnClose();return}
  if((e.key==='ArrowRight'||e.key==='ArrowLeft')&&tnCur){
   var a=[].slice.call(bar.querySelectorAll('.tnb'));
   var i=a.indexOf(document.activeElement); if(i<0) return;
   a[(i+(e.key==='ArrowRight'?1:a.length-1))%a.length].focus(); e.preventDefault();
  }
 });
 var last=false;
 window.addEventListener('scroll',function(){
  var on=window.scrollY>10;
  if(on!==last){last=on;document.body.classList.toggle('tnscrolled',on)}
 },{passive:true});
 window.addEventListener('resize',function(){
  try{document.documentElement.style.setProperty('--tnh',(nav.offsetHeight+2)+'px')}catch(e){}
  if(tnCur) tnClose();
 },{passive:true});
 if(typeof setTab==='function'){var _st=setTab; setTab=function(t){_st(t); tnMark(t)}}
 try{if(typeof TAB!=='undefined') tnMark(TAB)}catch(e){}
 return built;
}
try{tnInit()}catch(e){console.warn('topnav prototype disabled:',e)}
</script>
"""


def build(txt):
    if 'id="topnav"' in txt or 'tnScript' in txt:
        raise SystemExit('already patched')
    if txt.count(ANCHOR) != 1:
        raise SystemExit('anchor <div class="layout"> count=%d (want 1)' % txt.count(ANCHOR))
    if txt.count(RAIL) != 1:
        raise SystemExit('rail anchor count=%d (want 1)' % txt.count(RAIL))

    crlf = '\r\n' in txt

    def eol(s):
        return s.replace('\n', '\r\n') if crlf else s

    joined = txt + JS
    for nm in ['TNM', 'tnCur', 'tnIco', 'tnBuild', 'tnClose', 'tnShow', 'tnMark', 'tnInit']:
        for m in re.finditer(r'\b(?:var|function|let|const)\s+' + nm + r'\b', joined):
            ln = joined.count('\n', 0, m.start()) + 1
            print('  NOTE name ref %s at line %d' % (nm, ln))

    tabs = re.findall(r'class="tab[^"]*" data-tab="([A-Za-z0-9]+)"', txt)
    mapped = []
    for g in re.findall(r"ids:\[([^\]]*)\]", JS):
        mapped += re.findall(r"'([A-Za-z0-9]+)'", g)
    missing = [t for t in tabs if t not in mapped]
    extra = [t for t in mapped if t not in tabs]
    dupes = sorted({x for x in mapped if mapped.count(x) > 1})
    if missing or extra or dupes:
        raise SystemExit('tab map mismatch missing=%s extra=%s dupes=%s (tabs=%d mapped=%d)'
                         % (missing, extra, dupes, len(tabs), len(mapped)))

    i = txt.index(ANCHOR)
    txt = txt[:i] + eol(CSS + HTML) + txt[i:]
    txt = txt.replace(RAIL, RAIL_NEW, 1)
    j = txt.rindex('</body>')
    txt = txt[:j] + eol(JS) + txt[j:]
    return txt, tabs, mapped


def main():
    raw = open(TARGET, 'rb').read()
    md5_before = hashlib.md5(raw).hexdigest()
    txt, tabs, mapped = build(raw.decode('utf-8'))
    payload = txt.encode('utf-8')
    assert b'<div class="layout">' in payload and b'id="topnav"' in payload
    assert b'class="sidenav navsrc"' in payload and b'class="sidenav" aria-label' not in payload
    assert len(re.findall(r'class="tab[^"]*" data-tab="', txt)) == len(tabs)
    crlf = payload.count(b'\r\n')
    tmp = TARGET + '.tnTmp'
    with open(tmp, 'wb') as fh:
        fh.write(payload)
    chk = open(tmp, 'rb').read()
    if hashlib.md5(chk).hexdigest() != hashlib.md5(payload).hexdigest():
        raise SystemExit('temp write mismatch - original left untouched')
    print('tabs=%d mapped=%d cols=%d CRLF=%d size %d -> %d delta %+d'
          % (len(tabs), len(mapped), JS.count("{h:'"), crlf, len(raw), len(payload),
             len(payload) - len(raw)))
    if '--apply' in sys.argv:
        shutil.copyfile(TARGET, BACKUP)
        os.replace(tmp, TARGET)
        print('APPLIED md5 %s -> %s' % (md5_before[:10], hashlib.md5(payload).hexdigest()[:10]))
    else:
        os.remove(tmp)
        print('DRY-RUN only')


if __name__ == '__main__':
    main()
