# -*- coding: utf-8 -*-
"""Insert the WPV register 2010-2018 history into the master dashboard.

Adds const WPVAN next to WMETA/WPVH, extends the NEOC surveillance card
(renderNSurv) to cover 2010-2026 (register counts 2010-2018, line list 2019+)
and adds the district x year matrix table tWVHist with a CSV download.
"""
import io
import json
import os
import shutil
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
P = os.path.join(REPO, 'index.html')

with io.open(P, encoding='utf-8', newline='') as f:
    raw = f.read()
crlf = raw.count('\r\n')
assert raw.count('\r') == crlf and raw.count('\n') == crlf, 'index.html is not uniformly CRLF'
s = raw.replace('\r\n', '\n')

reg = json.loads(io.open(os.path.join(HERE, '_wpvan_payload.json'), encoding='utf-8').read())
assert list(reg.keys()) == ['src', 'yrs', 'rows'], list(reg.keys())
yrs = reg['yrs']
assert yrs == [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020,
               2022, 2023, 2024, 2025, 2026], yrs
assert len(reg['rows']) == 31 and len({r['d'] for r in reg['rows']}) == 31
for r in reg['rows']:
    assert list(r.keys()) == ['d', 'c'] and len(r['c']) == len(yrs), r['d']
    assert all(isinstance(v, int) and v >= 0 for v in r['c']), r['d']
tot = [sum(r['c'][i] for r in reg['rows']) for i in range(len(yrs))]
assert tot[:9] == [98, 82, 47, 76, 247, 33, 10, 1, 8], tot[:9]
assert tot[9:16] == [93, 22, 20, 4, 22, 20, 10], tot[9:16]
assert sum(tot) == 793, sum(tot)
print('WPVAN register OK: 2010-18', tot[:9], 'sum', sum(tot[:9]), 'grand', sum(tot))

payload = {'src': reg['src'], 'asof': '2026-12-14', 'yrs': yrs, 'rows': reg['rows']}
lit = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
assert json.loads(lit) == payload

# 1. const WPVAN right after const WMETA ...
m = '\nconst WMETA = '
assert s.count(m) == 1, s.count(m)
i0 = s.index(m) + 1
i1 = s.index('\n', i0)
wm = s[i0:i1]
assert wm.startswith('const WMETA = ') and wm.endswith(';'), wm[:60]
ins = wm + '\n// EOC WPV register, district x year counts since 2010 (no 2021 column, no line list); shown in renderNSurv.\nconst WPVAN = ' + lit + ';'
s = s[:i0] + ins + s[i1:]

# 2. static caption
old_cap = ('   <div class="cap" id="nsCap" style="margin-top:0">Confirmed WPV1 cases in KP by year of onset, and how each year\'s cases spread across districts. '
           'Pick a year to focus the district chart, the case-profile table and the trend highlight. Cases and districts are drawn live from the EOC line list of WPVs; '
           'the case-profile columns are the EOC "Key Social Characteristics" summary.</div>')
new_cap = ('   <div class="cap" id="nsCap" style="margin-top:0">Confirmed WPV1 cases in KP by year of onset, and how each year\'s cases spread across districts. '
           'Pick a year to focus the district chart, the case-profile table and the trend highlight. 2010&ndash;2018 are district counts from the EOC WPV register '
           '(no case line list exists for those years, and the register has no 2021 column); 2019 onward is drawn live from the EOC WPV case line list. '
           'The district &times; year matrix below prints the 2010&ndash;2018 register counts as they appear in the source. '
           'The case-profile columns are the EOC "Key Social Characteristics" summary.</div>')
assert s.count(old_cap) == 1, s.count(old_cap)
s = s.replace(old_cap, new_cap)

# 3. icons on the card download buttons (existing sibling swept too)
for bid in ('btnNScsv', 'btnSTricsv'):
    old = 'id="%s">Download (CSV)</button>' % bid
    new = 'id="%s">\u2b07 Download (CSV)</button>' % bid
    assert s.count(old) == 1, (bid, s.count(old))
    s = s.replace(old, new)

# 4. historical matrix block inside the card, after capKSC
old_ksc = '   <div class="cap" id="capKSC"></div>\n'
new_ksc = (old_ksc +
           '   <div class="tblhdr" style="margin-top:16px"><h3 style="margin:0;font-size:15px">WPV1 cases by district and year, 2010&ndash;2018</h3>'
           '<span class="cnt" id="wvHistCnt"></span><span style="flex:1"></span>'
           '<button class="btn" id="btnWVHcsv">\u2b07 Download (CSV)</button></div>\n'
           '   <div class="scroll" style="margin-top:10px"><table id="tWVHist"></table></div>\n'
           '   <div class="cap" id="capWVHist"></div>\n')
assert s.count(old_ksc) == 1, s.count(old_ksc)
s = s.replace(old_ksc, new_ksc)

# 5. historical year-chip badge colour
old_css = '.nsy b{font-size:11px;background:#fee2e2;color:#b91c1c;border-radius:8px;padding:0 6px}\n'
assert s.count(old_css) == 1, s.count(old_css)
s = s.replace(old_css, old_css + '.nsy.hist b{background:#e5e7eb;color:#374151}\n')

# 6. replace the renderNSurv block (keep wpvByYear intact for nsAreaYears)
a_mark = 'let NSY=null; const NSPAL='
b_mark = ("el('btnNScsv').onclick=()=>cqCSV('Polio_cases_key_social_characteristics',"
          "['Year','Infected districts','WPV cases','Male','Female','Age <2 yr','Zero routine dose','Refusal','Pashto speaking'],"
          "KSOC.map(x=>[x.y,x.dist,x.cases,x.m,x.f,x.lt2,x.zrd,x.ref,x.pas]));}")
assert s.count(a_mark) == 1, s.count(a_mark)
assert s.count(b_mark) == 1, s.count(b_mark)
a = s.index(a_mark)
b = s.index(b_mark, a) + len(b_mark)
old_block = s[a:b]
assert old_block.count('function renderNSurv(){') == 1
assert old_block.count('function wpvByYear(){') == 1

JS = r'''let NSY=null; const NSPAL=['#b91c1c','#dc2626','#ef4444','#f87171','#fca5a5','#fecaca'];
function wpvByYear(){const Y={};WPVH.forEach(x=>{const y=+String(x.on).slice(0,4);const e=Y[y]=Y[y]||{n:0,d:{}};e.n++;e.d[x.d]=(e.d[x.d]||0)+1;});return Y;}
function wpvHist(){const H={};if(typeof WPVAN==='undefined'||!WPVAN||!WPVAN.rows)return H;WPVAN.rows.forEach(r=>{WPVAN.yrs.forEach((y,i)=>{const v=(r.c||[])[i]||0;if(y>=2019||!v)return;const e=H[y]=H[y]||{n:0,d:{}};e.n+=v;e.d[r.d]=(e.d[r.d]||0)+v;});});return H;}
function nsDistOpt(d){try{const k=String(d).toUpperCase().replace(/\s+/g,'');const o=[...fDist.options].find(o=>o.value&&!o.hasAttribute('data-syn')&&String(o.value).toUpperCase().replace(/\s+/g,'')===k);return o?o.value:null;}catch(e){return null;}}
function renderNSurv(){
 if(!el('cNsTrend'))return;
 const Y=wpvByYear(), H=wpvHist(), YRS=[...new Set(Object.keys(H).map(Number).concat(Object.keys(Y).map(Number)))].sort();
 if(!YRS.length)return;
 if(NSY==null||YRS.indexOf(NSY)<0)NSY=YRS[YRS.length-1];
 const get=y=>H[y]||Y[y], isH=y=>!!H[y];
 const cases=YRS.map(y=>get(y).n), dists=YRS.map(y=>Object.keys(get(y).d).length), tot=cases.reduce((a,b)=>a+b,0);
 el('nsYears').innerHTML=YRS.map(y=>`<button type="button" class="nsy${y===NSY?' on':''}${isH(y)?' hist':''}" data-y="${y}">${y}<b>${get(y).n}</b></button>`).join('');
 el('nsYears').querySelectorAll('button').forEach(b=>b.onclick=()=>{NSY=+b.dataset.y;renderNSurv();});
 el('nsurvCnt').textContent=`${NSY} focused \u00b7 ${tot} cases ${YRS[0]}\u2013${YRS[YRS.length-1]}`;
 HC('cNsTrend',{chart:{height:280},title:{text:'WPV1 cases by year of onset (KP)'},subtitle:{text:'Bars = cases (grey 2010\u201318 register; red 2019+ line list) \u00b7 line = infected districts \u00b7 click a bar to focus that year'},
  xAxis:{categories:YRS.map(String)},
  yAxis:[{title:{text:'Cases'},allowDecimals:false},{title:{text:'Districts'},opposite:true,allowDecimals:false,min:0,gridLineWidth:0}],
  tooltip:{shared:true},
  plotOptions:{column:{borderRadius:3,cursor:'pointer',point:{events:{click:function(){NSY=YRS[this.index];renderNSurv();}}}}},
  series:[{type:'column',name:'WPV1 cases',data:YRS.map((y,i)=>({y:cases[i],color:y===NSY?(isH(y)?'#374151':'#7f1d1d'):(isH(y)?'#d1d5db':'#f0a3a3')})),dataLabels:{...dl,format:'{y}'}},
   {type:'line',name:'Infected districts',yAxis:1,color:'#4338ca',marker:{radius:4},data:dists}]});
 const F=get(NSY), fN=Object.keys(F.d).length;
 el('capNsTrend').textContent=`${NSY}: ${F.n} confirmed WPV1 case${F.n===1?'':'s'} across ${fN} district${fN===1?'':'s'} \u2014 ${isH(NSY)?'EOC WPV register district counts (no case line list for these years)':'EOC WPV case line list'}.`;
 const dd=Object.entries(F.d).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
 HC('cNsDist',{chart:{type:'bar',height:Math.max(200,dd.length*34+90)},title:{text:NSY+' cases by district'},subtitle:{text:dd.length?(isH(NSY)?'EOC WPV register \u00b7 click a bar to open that district\u2019s AFP & polio page':'Click a bar to open that district\'s AFP & polio page'):'No confirmed case in '+NSY},
  xAxis:{categories:dd.map(x=>x[0]),labels:{style:{fontSize:'11px'}}},
  yAxis:{title:{text:'Cases'},allowDecimals:false,min:0},
  legend:{enabled:false},
  tooltip:{headerFormat:'<b>{point.key}</b><br>',pointFormat:'{point.y} case{point.y:s}'},
  plotOptions:{bar:{borderRadius:3,cursor:'pointer',point:{events:{click:function(){const d=dd[this.index][0],it=nsDistOpt(d);if(!it){if(typeof toast==='function')toast(d+' is not a current district filter');return;}setTab('afp');fDiv.value='';fDist.value=it;fTeh.value='';q.value='';cascade();if(fDist.value!==it)fDist.value='';render();}}}},
  series:{dataLabels:{enabled:true,format:'{y}',style:{textOutline:'none',fontWeight:'600',color:'#334155'}}}},
 series:[{name:'Cases',data:dd.map((x,i)=>({name:x[0],y:x[1],color:NSPAL[i%NSPAL.length]}))}]});
 el('capNsDist').textContent=dd.length?`Districts with a confirmed WPV1 case in ${NSY}${isH(NSY)?' (EOC WPV register)':''}.`:`No confirmed WPV1 case was recorded in KP in ${NSY}.`;
 drawTable('tKSC',[
  {k:'y',l:'Year',f:x=>`<b${x.y===NSY?' style="color:#b91c1c"':''}>${x.y}</b>`},
  {k:'dist',l:'Infected districts',n:1},{k:'cases',l:'WPV cases',n:1,f:x=>`<b>${x.cases}</b>`},
  {k:'m',l:'Male',n:1},{k:'f',l:'Female',n:1},{k:'lt2',l:'Age &lt;2 yr',n:1},
  {k:'zrd',l:'Zero routine dose',n:1},{k:'ref',l:'Refusal',n:1},{k:'pas',l:'Pashto speaking',n:1}
 ],KSOC.slice().sort((a,b)=>b.y-a.y),'y',-1);
 el('capKSC').textContent='Key social characteristics of confirmed cases (EOC portal, KP & KPTD). "Zero routine dose" = the child had received no routine vaccine; "Refusal" = the household had refused polio vaccine before the case. Both are read from the AFP case record: a blank dose field is not counted as zero-dose, so a 0 does not by itself mean every child had routine doses.';
 el('btnNScsv').onclick=()=>cqCSV('Polio_cases_key_social_characteristics',['Year','Infected districts','WPV cases','Male','Female','Age <2 yr','Zero routine dose','Refusal','Pashto speaking'],KSOC.map(x=>[x.y,x.dist,x.cases,x.m,x.f,x.lt2,x.zrd,x.ref,x.pas]));
 renderWVHist();
}
function renderWVHist(){
 const tb=el('tWVHist'); if(!tb||typeof WPVAN==='undefined'||!WPVAN||!WPVAN.rows)return;
 const HY=WPVAN.yrs.filter(y=>y<2019), yi=y=>WPVAN.yrs.indexOf(y);
 const rows=WPVAN.rows.map(r=>{const o={d:r.d,raw:r.d};let tt=0;HY.forEach(y=>{const v=(r.c||[])[yi(y)]||0;o['y'+y]=v;tt+=v;});o.t=tt;return o;});
 const grand=rows.reduce((a,o)=>a+o.t,0);
 const max=Math.max(1,...rows.reduce((a,o)=>a.concat(HY.map(y=>o['y'+y])),[]));
 const cell=y=>x=>{const v=x['y'+y];if(!v)return '<span style="color:#94a3b8">0</span>';const al=(18+72*v/max)/100;return '<span style="background:rgba(185,28,28,'+al.toFixed(2)+');color:'+(al>=.68?'#fff':'#7f1d1d')+';display:inline-block;min-width:24px;padding:1px 5px;border-radius:4px;font-weight:600">'+v+'</span>';};
 const cols=[{k:'d',l:'District',f:x=>'<b>'+esc(x.raw)+'</b>'}].concat(HY.map(y=>({k:'y'+y,l:String(y),n:1,f:cell(y)}))).concat([{k:'t',l:'Total',n:1,f:x=>'<b>'+x.t+'</b>'}]);
 const tot={cell:{d:'<b>Total</b>',t:'<b>'+grand+'</b>'}};
 HY.forEach(y=>{tot.cell['y'+y]='<b>'+rows.reduce((a,o)=>a+o['y'+y],0)+'</b>';});
 drawTable('tWVHist',cols,rows,'t',-1,null,tot);
 el('wvHistCnt').textContent=rows.length+' districts \u00b7 '+HY[0]+'\u2013'+HY[HY.length-1]+' \u00b7 '+grand+' cases';
 const Y=wpvByYear(), rsum=y=>WPVAN.rows.reduce((a,r)=>a+((r.c||[])[yi(y)]||0),0);
 const dy=WPVAN.yrs.filter(y=>y>=2019&&rsum(y)!==((Y[y]||{n:0}).n));
 const agree=WPVAN.yrs.filter(y=>y>=2019&&dy.indexOf(y)<0);
 const yrList=ys=>{const out=[];let a=null,p=null;ys.forEach(y=>{if(p!==null&&y===p+1){p=y;return;}if(a!==null)out.push(a===p?String(a):a+'\u2013'+p);a=p=y;});if(a!==null)out.push(a===p?String(a):a+'\u2013'+p);return out.join(', ');};
 let cap='District counts for '+HY[0]+'\u2013'+HY[HY.length-1]+' exactly as printed in the EOC register ('+WPVAN.src+'). District names follow the register: undivided Kohistan, Wazir-S and the Frontier Regions (FR) predate the current district list, so bars for those names do not filter the current district pages. The register has no case line list for these years.';
 if(WPVAN.yrs.indexOf(2021)<0&&!Y[2021])cap+=' Neither the register nor the case line list has a 2021 entry, so 2021 is not plotted.';
 if(dy.length){
  const reg19={},ln19=(Y[2019]||{n:0,d:{}}).d;
  WPVAN.rows.forEach(r=>{const v=(r.c||[])[yi(2019)]||0;if(v)reg19[r.d]=v;});
  const difD=Object.keys({...reg19,...ln19}).filter(k=>(reg19[k]||0)!==(ln19[k]||0)).sort();
  cap+=' From 2019 onward the dashboard plots the EOC case line list'+(agree.length?' (it agrees with the register year totals for '+yrList(agree)+')':'')+'; the register prints '+rsum(2019)+' cases for 2019 against '+(Y[2019]?Y[2019].n:0)+' in the line list'+(difD.length?' ('+difD.join(', ')+' differ)':'')+', so the 2019 column is taken from the line list.';
 }
 el('capWVHist').textContent=cap;
 el('btnWVHcsv').onclick=()=>cqCSV('WPV1_cases_by_district_2010_2018',['District'].concat(HY.map(String)).concat(['Total']),rows.map(o=>[o.raw].concat(HY.map(y=>o['y'+y])).concat([o.t])));
}'''
s = s[:a] + JS + s[b:]

# 7. cross-reference on the AFP stacked chart caption
old_x = "Source: EOC WPV case line list (month of onset).';"
new_x = "Source: EOC WPV case line list (month of onset). The 2010\\u20132018 register counts are in the Surveillance hub\\u2019s Polio cases card.';"
assert s.count(old_x) == 1, s.count(old_x)
s = s.replace(old_x, new_x)

# 8. round-trip verify before writing
assert s.count('const WPVAN = ') == 1
assert s.count('id="tWVHist"') == 1 and s.count('id="btnWVHcsv"') == 1
assert s.count('function renderWVHist()') == 1 and s.count('function wpvHist()') == 1
assert 'WPVH' in s and s.count('function wpvByYear(){') == 1
assert s.count('renderWVHist();') == 1
assert s.count('\u2b07 Download (CSV)</button>') >= 3
# retrieve the spliced literal and prove it parses back identically
k0 = s.index('const WPVAN = ') + len('const WPVAN = ')
depth = 0
q = None
esc = False
end = None
for j in range(k0, len(s)):
    c = s[j]
    if q:
        if esc:
            esc = False
        elif c == '\\':
            esc = True
        elif c == q:
            q = None
    else:
        if c in '"\'':
            q = c
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                end = j + 1
                break
assert end and s[end] == ';', 'WPVAN literal not closed as expected'
chk = json.loads(s[k0:end])
assert chk == payload, 'WPVAN round-trip mismatch'

stamp = time.strftime('%Y%m%d_%H%M%S')
bak = os.path.join(HERE, '_bak_index_before_wpvan_%s.html' % stamp)
shutil.copyfile(P, bak)
assert '\r' not in s
with io.open(P, 'w', encoding='utf-8', newline='') as f:
    f.write(s.replace('\n', '\r\n'))
print('OK patch written %s (was %d chars, now %d)' % (P, len(raw), len(s)))
print('OK backup', os.path.basename(bak))
print('OK WPVAN literal chars', len(lit), 'register rows', len(reg['rows']), 'years', yrs)
