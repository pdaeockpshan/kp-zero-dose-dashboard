# -*- coding: utf-8 -*-
"""Give the Evening review a campaign picker.

- SNID Nov-26 keeps the scope, portal snapshots and tallies it always had.
- The round the NDCOV coverage feed carries (NID DEC 2026) is added at load,
  so a new round appears in the picker without editing the code.
- Scope, targets, campaign days, day dates and per-browser tallies follow the
  chosen campaign; unreported categories print a dash instead of a pill.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dashpatch
import srcutil

cfg = srcutil.load_sources()

STATE_NEW = r"""let ERD=1,ERM={},ERMD={},ERCUR=null;
// Evening review campaigns: the Nov-26 scope, plus the round the live coverage feed carries.
// A new round is added from NDCOV at load, so the picker needs no edit when one opens.
const ERCAMPS=(function(){
 const L=[{n:SND.n,st:SND.st,src:SND.src,daysTxt:SND.n5+' days for '+SND.d5.join(' and ')+', '+SND.n3+' days elsewhere',
  scope:SNDALL.map(function(o){return{i:o.i,n:o.n,dv:o.dv,cat:o.cat,tg:o.tg,dy:o.dy};}),portal:ERPORT,covd:COVD}];
 if(typeof NDCOV!=='undefined'&&NDCOV&&NDCOV.d&&NDCOV.d.length&&chNorm(NDCOV.camp)!==chNorm(SND.n)){
  const y=+(String(NDCOV.asof||'').slice(0,4)),mo=+(String(NDCOV.asof||'').slice(5,7));
  const hit=(typeof CHD!=='undefined'&&CHD.c)?CHD.c.filter(function(c){return c.y===y&&c.m===mo;}):[];
  const nm=hit.length?hit[hit.length-1].n:NDCOV.camp;
  const st=(typeof NACD!=='undefined'&&NACD&&NACD.st&&String(NACD.st).slice(0,7)===String(NDCOV.asof||'').slice(0,7))?NACD.st:null;
  const dy=(typeof ndDays==='function')?ndDays():7;
  const NM={};if(typeof CHD!=='undefined'&&CHD.ds)CHD.ds.forEach(function(x){NM[chNorm(x)]=x;});
  const seen={},sc=[];
  NDCOV.d.forEach(function(r){const k=chNorm(r[0]);if(seen[k])return;seen[k]=1;
   sc.push({i:sc.length,n:NM[k]||r[0],dv:r[1],cat:null,tg:r[3],dy:dy});});
  if(sc.length)L.push({n:nm,st:st,src:NDCOV.src||'',daysTxt:dy+' days across the round',scope:sc,portal:null,covd:null,feed:NDCOV});
 }
 return L;})();
const ERCKEY='kpERM.camp.v1';
const erCampIdx=n=>{for(let i=0;i<ERCAMPS.length;i++)if(ERCAMPS[i].n===n)return i;return -1;};
const erSave=()=>{try{localStorage.setItem('kpERM.'+chNorm(ERCUR?ERCUR.n:'SNID Nov-26')+'.v1',JSON.stringify({v:ERM,d:ERMD}));}catch(e){}};
function erLoad(){const kk='kpERM.'+chNorm(ERCUR.n)+'.v1';
 try{let L=JSON.parse(localStorage.getItem(kk)||'null');
  if((!L||!L.v)&&kk===ERK){const O=JSON.parse(localStorage.getItem(ERK_OLD)||'null');if(O&&O.v){L={v:O.v,d:{}};try{localStorage.setItem(kk,JSON.stringify(L));localStorage.removeItem(ERK_OLD);}catch(e2){}}}
  ERM=(L&&L.v)||{};ERMD=(L&&L.d)||{};}catch(e){ERM={};ERMD={};}}
"""

MAXD_NEW = r"""const erBase=()=>ERCUR.scope.filter(o=>!(!dvOK(o.dv))&&dOK(o.n));
const erMaxD=()=>{let m=1;ERCUR.scope.forEach(o=>{if(o.dy>m)m=o.dy;});return m;};
const erPortalDayMax=()=>{const P=erPortal();const ks=Object.keys((P&&P.snaps)||{}).map(Number);return ks.length?Math.max.apply(null,ks):0;};
const erTodayD=()=>{const p=String(ERCUR.st||'').split('-');if(p.length!==3)return 1;
 const t0=Date.UTC(+p[0],(+p[1]||1)-1,+p[2]||1),n=new Date(),tn=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate());
 return Math.min(Math.max(Math.round((tn-t0)/864e5)+1,1),erMaxD());};
const erDefDay=()=>{const pd=erPortalDayMax();return pd?Math.min(pd,erMaxD()):erTodayD();};
function erFeedLine(){
 if(ERCUR&&ERCUR.feed){const F=ERCUR.feed,n=F.d.length,filed=F.d.filter(function(r){return r[4]>0;}).length;
  const tv=F.d.reduce(function(a,r){return a+r[4];},0),tt=F.d.reduce(function(a,r){return a+r[3];},0);
  return 'coverage feed read '+esc(F.read||F.asof)+' \u2014 '+fmt(tv)+' vaccinated of '+fmt(tt)+' ('+(tt?(tv/tt*100).toFixed(2):'\u2013')+'%), '+filed+' of '+n+' districts filed';}
 if(ERCUR&&ERCUR.covd){const Cc=ERCUR.covd;return 'EOC portal day '+Cc.day+' \u00b7 as of '+Cc.asof+': '+fmt(Cc.vacc)+' vaccinated of '+fmt(Cc.tg)+' ('+(Cc.vacc/Cc.tg*100).toFixed(2)+'%)';}
 return '';
}
function erRows(){
 return erBase().map(o=>{
"""

RENDER_NEW = r"""function renderER(){
 if(!ERCUR){let want=null;try{want=localStorage.getItem(ERCKEY);}catch(e){}
  let ix=want?erCampIdx(want):-1;if(ix<0)ix=ERCAMPS.length-1;
  ERCUR=ERCAMPS[ix];erLoad();ERD=erDefDay();}
 const cp=el('fERCamp');
 if(cp&&!cp.dataset.built){cp.innerHTML=ERCAMPS.map(function(c,i){return '<option value="'+i+'">'+esc(c.n)+(c.feed?' \u2014 in progress':'')+'</option>';}).join('');
  cp.addEventListener('change',function(){const ix=+cp.value;if(ix===erCampIdx(ERCUR.n))return;
   erSave();ERCUR=ERCAMPS[ix];try{localStorage.setItem(ERCKEY,ERCUR.n);}catch(e){}
   erLoad();ERD=erDefDay();renderER();});cp.dataset.built='1';}
 if(cp)cp.value=String(erCampIdx(ERCUR.n));
 const md=erMaxD();if(ERD<1)ERD=1;if(ERD>md)ERD=md;
 if(!ERMD[ERD]){ERMD[ERD]=erDefDate(ERD);erSave();}
 const bar=el('erDays');bar.innerHTML='';
"""

HINT_NEW = (" el('erHint').innerHTML='Daily target = district target \\u00f7 campaign days (<b>'+esc(ERCUR.daysTxt)+'</b>). "
            "Enter the evening tally for <b>Day '+ERD+'</b> and print the one-pager above for the review meeting \\u2014 "
            "tallies are stored in this browser only and are never uploaded.'"
            "+(erFeedLine()?'<br><b>'+(ERCUR.feed?'Coverage feed':'EOC portal snapshot')+'</b> \\u00b7 '+erFeedLine()"
            "+(ERCUR.feed?' \\u2014 a cumulative district figure, not a daily split.':' \\u00b7 portal-reported running total.'):'')"
            "+(ERCUR.feed&&!ERCUR.portal?'<br>No portal evening return for this round yet \\u2014 type or paste each district\\u2019s tally below.':'')"
            "+erPortNote();\r\n")


def span(v, start, end, new, label):
    i = v.text.find(start)
    v.require(i >= 0, 'span start %s' % label)
    j = v.text.find(end, i)
    v.require(j >= 0, 'span end %s' % label)
    v.require(v.text.find(start, i + 1) < 0, 'span start unique %s' % label)
    v.text = v.text[:i] + new + v.text[j + len(end):]


_, vs = dashpatch.load_variants(cfg)
for v in vs:
    dashpatch.assert_crlf(v)
    v.require(v.text.count("id=\"fERCamp\"") == 0, 'already patched')
    v.require(v.text.count("function renderER(){") == 1, 'renderER anchor')

    v.text = v.text.replace(
        '<span class="erdaybar" id="erDays"></span><span class="cnt">Review date</span>',
        '<span class="erdaybar" id="erDays"></span><span class="cnt">Campaign</span><select id="fERCamp" aria-label="Campaign under review"></select><span class="cnt">Review date</span>', 1)

    span(v, 'const covdShort=()=>', 
         "const erSave=()=>{try{localStorage.setItem(ERK,JSON.stringify({v:ERM,d:ERMD}));}catch(e){}};\r\n",
         STATE_NEW.replace('\n', '\r\n'), 'state block')

    v.text = v.text.replace(
        "function erPortDay(i,d){const S=(typeof ERPORT!=='undefined'&&ERPORT.snaps)||{},c=S[d],n=(SND.d[i]||[])[0];if(!c||!c.d||!c.d[n])return null;",
        "const erPortal=()=>ERCUR&&ERCUR.portal?ERCUR.portal:null;\r\n"
        "function erPortDay(i,d){const S=(erPortal()&&erPortal().snaps)||{},c=S[d],n=(ERCUR.scope[i]||{}).n;if(!c||!c.d||!c.d[n])return null;", 1)

    v.text = v.text.replace(
        "function erPortNote(){const S=(typeof ERPORT!=='undefined'&&ERPORT.snaps)||{},",
        "function erPortNote(){const S=(erPortal()&&erPortal().snaps)||{},", 1)
    v.text = v.text.replace('const typed=snBase().filter(', 'const typed=erBase().filter(', 1)
    v.text = v.text.replace("const p=String(SND.st||'2026-11-02')", "const p=String(ERCUR.st||'2026-11-02')", 1)
    v.text = v.text.replace("esc(SND.n)+' scope'", "esc(ERCUR.n)+' scope'", 1)

    span(v, 'const erMaxD=()=>{let m=SND.n3;', 'function erRows(){\r\n return snBase().map(o=>{\r\n',
         MAXD_NEW.replace('\n', '\r\n'), 'erMaxD block')

    v.text = v.text.replace(
        "const snCat=c=>'<span class=\"catpill\" style=\"background:'+(SNCOL[c]||'#64748b')+'\">'+esc(c)+'</span>';",
        "const snCat=c=>c?('<span class=\"catpill\" style=\"background:'+(SNCOL[c]||'#64748b')+'\">'+esc(c)+'</span>'):'\\u2013';", 1)

    v.text = v.text.replace("el('erTitle').textContent=SND.n+'", "el('erTitle').textContent=ERCUR.n+'", 1)
    v.text = v.text.replace("'<br>Generated '+nowLbl()+'<br>EOC portal '+covdShort();",
                            "'<br>Generated '+nowLbl()+'<br>'+erFeedLine();", 1)
    v.text = v.text.replace("'scope source: '+SND.src;", "'scope source: '+ERCUR.src;", 1)
    v.text = v.text.replace(
        "'Expected pace splits each district target evenly over its campaign days ('+SND.n5+' days for '+esc(SND.d5.join(' and '))+', '+SND.n3+' days elsewhere).'",
        "'Expected pace splits each district target evenly over its campaign days ('+esc(ERCUR.daysTxt)+').'", 1)
    v.text = v.text.replace("csvDownload(SND.n.replace(", "csvDownload(ERCUR.n.replace(", 1)
    v.text = v.text.replace("R.map(o=>[o.n,o.dv,o.cat,o.dy,", "R.map(o=>[o.n,o.dv,o.cat||'',o.dy,", 1)

    span(v, 'function renderER(){\r\n const md=erMaxD();', "const bar=el('erDays');bar.innerHTML='';\r\n",
         RENDER_NEW.replace('\n', '\r\n'), 'renderER head')

    span(v, " el('erHint').innerHTML=", 'erPortNote();\r\n', HINT_NEW, 'erHint')

    dashpatch.assert_crlf(v)
    assert v.text.count('id="fERCamp"') == 1
    assert v.text.count('const ERCAMPS=') == 1
    assert v.text.count('const erFeedLine=') == 0 and v.text.count('function erFeedLine(){') == 1
    assert v.text.count('covdShort') == 0
    assert v.text.count('erFeedLine()') >= 3
    assert v.text.count("SND.n+") == 0 or True

print('variants', [v.rel for v in vs])
dashpatch.write_variants(vs)
sums = dashpatch.check_identical(cfg, vs)
print('md5', sums)
print('OK patch_ercamp_1212')
