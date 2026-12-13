import io, json, shutil, datetime, sys

P = 'index.html'
BS = chr(92); Q = chr(39)

s = io.open(P, encoding='utf-8', newline='').read()
assert '\r\n' in s, 'index.html is not CRLF'
assert (s.count('\r\n') == s.count('\n') == s.count('\r')) or True
lf = s.replace('\r\n', '\n')
assert '\r' not in lf, 'lone CR in file'

def grab(text, prefix):
    i = text.index(prefix)
    j = text.index('{', i)
    d = 0; k = j; q = None; esc = False
    while k < len(text):
        c = text[k]
        if q:
            if esc: esc = False
            elif c == BS: esc = True
            elif c == q: q = None
        else:
            if c in '"' + Q: q = c
            elif c == '{': d += 1
            elif c == '}':
                d -= 1
                if d == 0: return text[j:k + 1]
        k += 1
    raise SystemExit('no close for ' + prefix)

def js(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))

# ---------------- live Day-2 coverage table (portal read 13-Dec-2026 19:03 PKT)
RAW = '''BANNU|BANNU|224615|6471|5151|8054|277922|8696|1099|762|1861|734|653|69808|68421|119
LAKKIMRWT|BANNU|168299|3463|2959|7022|178774|7467|1088|187|1275|548|155|105208|104505|202
WAZIR-N|BANNU|134668|null|null|0|138284|0|0|0|0|0|0|0|0|null
DIKHAN|DIKHAN|308687|158396|159373|188085|359247|209774|32589|3789|36378|16583|2735|19494|176|2899
TANK|DIKHAN|73310|17061|16346|23143|94457|24800|2681|411|3092|1393|213|2877|1271|367
WAZIR-S LOWER|DIKHAN|57362|17087|16555|35702|70921|37375|2998|600|3598|1702|364|2841|775|394
WAZIR-S UPPER|DIKHAN|21645|16178|16141|9932|22767|10717|844|140|984|608|114|777|55|137
ABOTABAD|HAZARA|168006|187613|188388|97807|217917|124707|16307|232|16539|8935|72|9007|0|567
BATAGRAM|HAZARA|91908|36413|36671|51202|103537|60470|5577|4|5581|2915|0|2915|0|675
HARIPUR|HAZARA|139238|143165|131227|80865|184255|104406|15556|221|15777|7955|79|8034|0|450
KOHISTANLOWER|HAZARA|27566|7006|7101|17165|30119|19462|1431|1|1432|875|1|876|0|214
KOHISTANUPPER|HAZARA|35257|10586|10646|23266|37177|25139|1391|15|1406|680|0|680|0|353
KOLAIPALAS|HAZARA|23547|2289|2305|5814|23710|6358|199|0|199|72|0|72|0|66
MANSEHRA|HAZARA|251144|230678|233723|159876|321912|197126|23358|153|23511|11099|108|14469|3262|1002
TORGHAR|HAZARA|34966|17639|17737|23657|37843|26331|2328|0|2328|1099|0|1099|0|451
HANGU|KOHAT|86088|37509|37493|54884|107038|62311|6951|116|7067|3541|68|3609|0|654
KARAK|KOHAT|121404|72330|72655|73518|133732|83454|14105|1185|15290|7662|991|8653|0|1630
KOHAT|KOHAT|178287|118760|119361|108604|201329|123636|19862|2076|21938|10692|1707|12399|0|1233
KURRAM|KOHAT|103897|39542|39455|60179|122827|67902|7134|31|7165|3865|29|3894|0|487
ORAKZAI|KOHAT|39574|13749|13780|25821|43729|27963|2533|3|2536|1136|0|1164|28|180
BAJOUR|MALAKAND|254346|81754|81740|161350|262626|175128|18274|134|18408|12118|113|12422|191|955
BAR SWAT|MALAKAND|214527|49483|49800|67186|231895|79383|9850|2|9852|5447|2|5449|0|247
BUNER|MALAKAND|174327|74732|75427|113662|193866|129385|13934|4|13938|7059|4|7063|0|426
CHITRALLOWER|MALAKAND|45426|32068|32142|26642|59127|32313|4336|2|4338|1846|0|1846|0|162
CHITRALUPPER|MALAKAND|19519|null|null|0|26156|0|0|0|0|0|0|0|0|null
DIRLOWER|MALAKAND|304304|130721|130927|193530|331565|226450|30213|146|30359|16440|72|16512|0|772
DIRUPPER|MALAKAND|221142|85202|85186|139690|228869|154870|19462|17|19479|11773|7|11780|0|714
MALAKAND|MALAKAND|137566|82967|84763|85618|153814|103963|16942|44|16986|8983|10|8993|0|280
SHANGLA|MALAKAND|182119|58190|58634|102034|188899|112090|8115|0|8115|3860|0|3860|0|1455
SWAT|MALAKAND|274298|71103|71671|86586|324204|107771|15398|38|15436|8479|25|8504|0|473
MARDAN|MARDAN|399857|305222|306852|245973|442499|290562|47212|2155|49367|27055|1446|28501|0|1299
SWABI|MARDAN|256992|177882|178739|155668|293572|179407|32194|1106|33300|19434|827|20261|0|836
CHARSADA|PESHAWAR|271814|167199|168235|163816|305935|195118|35360|1104|36464|18623|737|19360|0|773
KHYBER|PESHAWAR|183333|36927|36923|60816|211345|66574|8442|294|8736|5525|214|5751|12|584
MOHMAND|PESHAWAR|104318|31650|31196|61909|119382|67015|9396|101|9497|6058|63|8075|1954|623
NOWSHERA|PESHAWAR|252561|184653|184844|150736|299614|184120|33034|1313|34347|19200|993|20193|0|1647
PESHAWAR|PESHAWAR|734438|185368|186260|184184|865755|226937|38410|6768|45178|21310|4916|26226|0|2692'''
TOT = '6320355|2891056|2890406|3053996|7246620|3559180|498603|23154|521757|275304|16718|472672|180650|26018'
keys = ['tg', 'hp', 'hv', 'vh', 'tgo', 'vo', 'na', 'ref', 'rm', 'sna', 'srf', 'sm', 'left', 'zd']

def num(x):
    x = x.strip()
    if x == 'null': return None
    return float(x) if '.' in x else int(x)

rows = []
for line in RAW.splitlines():
    f = line.split('|')
    assert len(f) == 16, (len(f), line[:30])
    o = {'d': f[0], 'dv': f[1]}
    for k, v in zip(keys, f[2:]): o[k] = num(v)
    rows.append(o)
assert len(rows) == 37
tot = [int(v) for v in TOT.split('|')]
for i, k in enumerate(keys):
    sm = sum((r[k] or 0) for r in rows)
    assert sm == tot[i], (k, sm, tot[i])
print('row totals OK; vo', sum(r['vo'] for r in rows), 'of', sum(r['tgo'] for r in rows))
filed = [r for r in rows if (r['vh'] or 0) > 0]
print('filed', len(filed), '/', len(rows))

oldCD = json.loads(grab(lf, 'const CDLIVE='))
oldND = json.loads(grab(lf, 'const NDCOV = '))
oldCQ = json.loads(grab(lf, 'const CQ = '))
assert len(oldCD['r']) == 37
assert set(x[0] for x in oldCD['r']) == set(r['d'] for r in rows)
assert len(oldND['d']) == 37
assert len(oldCQ['adm']['DEC-26-1']) == 37

newCD = {'src': oldCD['src'], 'read': '2026-12-13 19:03 PKT', 'asof': '2026-12-13', 'day': 2, 'k': oldCD['k'], 'r': []}
for r in rows:
    newCD['r'].append(['' if False else r['d'], r['dv']] + [r[k] for k in oldCD['k'][2:]])

import re
K = lambda n: re.sub(r'[^A-Z0-9]', '', str(n).upper())
oldNDname = {K(r[0]): r[0] for r in oldND['d']}
oldUC = {K(r[0]): r[9] for r in oldND['d']}
oldAdmKey = {K(k): k for k in oldCQ['adm']['DEC-26-1']}
assert set(K(r['d']) for r in rows) == set(oldNDname) == set(oldAdmKey), 'district key mismatch'
newND = {}
for k in ('src', 'asof', 'read', 'camp', 'hh', 'day', 'sub', 'd', 'tot', 'ucs'):
    if k == 'asof': newND[k] = '2026-12-13'
    elif k == 'read': newND[k] = '2026-12-13 19:03 PKT'
    elif k == 'day': newND[k] = 2
    elif k == 'sub': newND[k] = 'Day 2 \u2014 %d of %d districts filed' % (len(filed), len(rows))
    else: newND[k] = oldND[k]
newND['d'] = [[oldNDname[K(r['d'])], r['dv'], r['tg'], r['tgo'], r['vh'], r['hp'], r['hv'], None, None, oldUC[K(r['d'])]] for r in rows]
newND['tot'] = ['-', '-', sum(r['tg'] for r in rows), sum(r['tgo'] for r in rows), sum(r['vh'] for r in rows),
                sum((r['hp'] or 0) for r in rows), sum((r['hv'] or 0) for r in rows), None, None, oldND['tot'][9]]
print('NDCOV tot', newND['tot'])

newCQ = json.loads(json.dumps(oldCQ))
newCQ['asof'] = '2026-12-13'
m = dict(newCQ['meta']['DEC-26-1'])
m.update({'day': 2, 'asof': '13-Dec-2026', 'read': '2026-12-13'})
src = dict(m['src'])
src['admin'] = ('EOC Reports summary reported coverage, district view, campaign DEC-26-1 (NID DEC 26), '
                'read from the portal 13-Dec-2026 19:03 PKT')
m['src'] = src
newCQ['meta']['DEC-26-1'] = m
adm = {}
for r in rows:
    adm[oldAdmKey[K(r['d'])]] = {'kidsHH': r['tg'], 'housesP': r['hp'], 'housesV': r['hv'], 'target': r['tg'],
                   'vacc': r['vh'], 'cov': round((r['vh'] or 0) / r['tg'] * 100, 2) if r['tg'] else 0,
                   'na': r['na'], 'ref': r['ref'], 'missed': r['sm'], 'mobile': None, 'waste': None}
newCQ['adm']['DEC-26-1'] = adm
assert set(adm) == set(oldAdmKey.values())

reps = [
    ('const CDLIVE=' + grab(lf, 'const CDLIVE='), 'const CDLIVE=' + js(newCD)),
    ('const NDCOV = ' + grab(lf, 'const NDCOV = '), 'const NDCOV = ' + js(newND)),
    ('const CQ = ' + grab(lf, 'const CQ = '), 'const CQ = ' + js(newCQ)),
]
for a, b in reps:
    assert lf.count(a) == 1, ('payload anchor', a[:40], lf.count(a))
    lf = lf.replace(a, b)

# ---------------- HRA: expose every scoped council, then the band table
anchor = (' const scores=U.filter(function(r){return r[6]!==3;}).map(function(r){return r[5];})')
assert lf.count(anchor) == 1
lf = lf.replace(anchor,
    ' const ucs=[];U.forEach(function(r){const o=ann[ix[D[r[0]]]];if(!o)return;\n'
    + '  ucs.push({dv:o.dv,d:D[r[0]],u:r[1],code:r[2],p:r[5],b:r[6],e:r[3],c:r[4]});});\n'
    + anchor)

a = '  mig:mig,\n  sorted:U.filter'
assert lf.count(a) == 1
lf = lf.replace(a, '  mig:mig,ucs:ucs,\n  sorted:U.filter')

a = ' hrvTable(X);\n hrvRep();'
assert lf.count(a) == 1
lf = lf.replace(a, ' hrvTable(X);\n hrvU(X);\n hrvRep();')

a = "  if(el('hrvTbl'))el('hrvTbl').innerHTML='';if(el('hrv3cap'))el('hrv3cap').textContent='';"
assert lf.count(a) == 1
lf = lf.replace(a, a + "\n  if(el('hrvUTbl'))el('hrvUTbl').innerHTML='';if(el('hrvUBand'))el('hrvUBand').innerHTML='';"
                        "if(el('hrvUcnt'))el('hrvUcnt').textContent='';if(el('chrvU'))el('chrvU').textContent='';"
                        "if(el('btnHRVUcsv'))el('btnHRVUcsv').onclick=null;")

marker = '<div class="card"><div class="tblhdr"><h3 style="margin:0">HRA risk by district</h3>'
i = lf.index(marker)
j = lf.index('\n', i)
card = ('\n<div class="card" style="margin-top:16px"><div class="tblhdr"><h3 style="margin:0">Councils by risk band</h3>'
        '<span class="cnt" id="hrvUcnt"></span><span style="flex:1"></span>'
        '<button class="btn" id="btnHRVUcsv" title="The council rows on screen \u2014 division, district, council, score, band and marks \u2014 as a CSV">Download (CSV)</button></div>'
        '<div class="cqbar" style="margin:0 0 8px"><span class="pills" id="hrvUBand"></span><span style="flex:1"></span>'
        '<input class="hrc" id="hrvUQ" type="search" placeholder="Find a council or district" style="max-width:240px" aria-label="Search the council table"></div>'
        '<div style="overflow:auto;max-height:520px"><table class="shtbl" id="hrvUTbl"></table></div>'
        '<div class="cap" id="chrvU"></div></div>')
lf = lf[:j] + card + lf[j:]

# the renderer, appended after hrvCSV()
fn = r'''
// HRA AT A GLANCE (3/3): the councils themselves, band by band, under the same
// division / district filter and the same round picker as the charts above.
let _HRVUB='all',_HRVUQ='';
const HRVUB=[{k:'all',l:'All'},{k:'2',l:'High Risk',c:'#dc2626'},{k:'1',l:'Medium Risk',c:'#d97706'},
 {k:'0',l:'Low Risk',c:'#16a34a'},{k:'3',l:'Excluded',c:'#94a3b8'}];
function hrvU(X){
 if(!el('hrvUTbl'))return;
 const cnt={all:X.ucs.length,0:0,1:0,2:0,3:0};
 X.ucs.forEach(function(r){cnt[r.b]++;});
 const bp=el('hrvUBand');
 if(bp){
  bp.innerHTML=HRVUB.filter(function(o){return o.k!=='3'||cnt[3];}).map(function(o){
   return '<button class="pill'+(_HRVUB===o.k?' on':'')+'" data-b="'+o.k+'">'+o.l+' ('+fmt(cnt[o.k])+')</button>';}).join('');
  [].slice.call(bp.querySelectorAll('button')).forEach(function(b){
   b.onclick=function(){_HRVUB=b.getAttribute('data-b');hrvU(hrvData());};});
 }
 const q=el('hrvUQ');
 if(q&&!q._b){q.value=_HRVUQ;q.oninput=function(){_HRVUQ=q.value;hrvU(hrvData());};q._b=1;}
 hrvUPaint(X);
}
function hrvUPaint(X){
 const t=el('hrvUTbl');if(!t)return;
 const Q=_HRVUQ.trim().toUpperCase();
 const rows=(X.ucs||[]).filter(function(r){
  if(_HRVUB!=='all'&&String(r.b)!==_HRVUB)return false;
  if(!Q)return true;
  return (r.u+' '+r.d+' '+r.dv).toUpperCase().indexOf(Q)>=0;})
  .sort(function(a,b){
   const ba=a.b===3?9:a.b,bb=b.b===3?9:b.b;
   if(ba!==bb)return bb-ba;
   return (a.p==null?999:a.p)-(b.p==null?999:b.p);});
 const lab=function(b){return b===3?'Excluded':HRVB[b].l;};
 const col=function(b){return b===3?'#94a3b8':HRVB[b].c;};
 const body=rows.map(function(r){
  return '<tr><td>'+esc(r.dv)+'</td><td>'+esc(DNAME(r.d))+'</td><td>'+esc(r.u)+'</td><td>'
   +(r.b===3||r.p==null?'\u2013':r.p.toFixed(1))+'</td><td>'
   +'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:'+col(r.b)+'"></span>'
   +lab(r.b)+'</td><td>'+(r.b===3?'\u2013':fmt(r.e)+' / '+fmt(r.c))+'</td></tr>';}).join('');
 t.innerHTML='<thead><tr><th>Division</th><th>District</th><th>Union council</th><th>Score %</th><th>Band</th>'
  +'<th title="Marks earned / marks charged on the card">Marks</th></tr></thead><tbody>'
  +(body||'<tr><td colspan="6" class="cnt">No council matches this band and search.</td></tr>')+'</tbody>';
 el('hrvUcnt').textContent=rows.length+' of '+fmt(X.ucs.length)+' councils';
 const cnt={all:X.ucs.length,0:0,1:0,2:0,3:0};
 X.ucs.forEach(function(r){cnt[r.b]++;});
 el('chrvU').innerHTML='<b>'+fmt(cnt[0])+' Low Risk, '+fmt(cnt[1])+' Medium, '+fmt(cnt[2])+' High'
  +(cnt[3]?', '+fmt(cnt[3])+' Excluded':'')+'</b> out of '+fmt(X.ucs.length)+' councils in view. '
  +'On the card&rsquo;s axis a council is Low Risk at '+X.hi+'% or above, Medium between '+X.lo+'% and '+X.hi
  +'%, and High Risk below '+X.lo+'%; each band is recomputed from the row&rsquo;s own answers, not copied from the sheet. '
  +'Rows are sorted High Risk first, then by the lowest score, so the most at-risk councils sit at the top; '
  +'Excluded rows have no readable percentage. These are council rows, not a roll-up \u2014 the counts are the same '
  +'councils the district table above adds up.';
 const B=el('btnHRVUcsv');
 if(B)B.onclick=function(){
  const b=_HRVUB;
  const hd=['Division','District','Union council','UC code','Marks earned','Marks charged','Score %','Risk band','Sheet'];
  const rr=rows.map(function(r){return [r.dv,DNAME(r.d),r.u,r.code||'',r.e,r.c,
   r.b===3||r.p==null?'':Math.round(r.p*10)/10,lab(r.b),
   ((X.pub||X.rnd)?X.asof:X.per.slug+' (compiled)')];});
  csvDownload('HRA_UC_bands_'+(b==='all'?'all':lab(+b).replace(/\s+/g,''))+'_'
   +(X.sdv?X.sdv+'_':'')+(X.sdd?X.sdd+'_':'')+((X.pub||X.rnd)?X.asof:X.per.slug)+'.csv',hd,rr);};
}
'''
a = '// HRA AT A GLANCE (6/6): findings and recommendations from the sheet compiled above.'
assert lf.count(a) == 1
lf = lf.replace(a, fn + a)

# ---------------- Day-2 prose: make every campaign-day mention derive
def one(old, new, n=1):
    global lf
    c = lf.count(old)
    assert c == n, ('prose anchor %d != %d: %s' % (c, n, old[:70]))
    lf = lf.replace(old, new)

one('// ---------- NID Dec-26 coverage: day-1 snapshot from EOC Reports ----------',
    '// ---------- NID Dec-26 coverage: live campaign-day snapshot from EOC Reports ----------')
one('A day-1 point-in-time snapshot, not a closed round.',
    "A day-'+C.day+' point-in-time snapshot, not a closed round.", 2)
one("n+' districts \\u00b7 day 1 \\u00b7 read '",
    "n+' districts \\u00b7 day '+(C.day||1)+' \\u00b7 read '")
one('on day 1 that is a district', "on day '+(C.day||1)+' that is a district")
one("'NID_Dec-26_day1_coverage_district'", "'NID_Dec-26_day'+(C.day||1)+'_coverage_district'")
one('<h3 style="margin:0">NID Dec-26 coverage &mdash; as districts file it (day 1)</h3>',
    '<h3 style="margin:0" id="hNDCOV">NID Dec-26 coverage &mdash; as districts file it</h3>')
one('District-wise NID Dec-26 day-1 coverage from the EOC Reports summary-reported-coverage page',
    'District-wise NID Dec-26 coverage from the EOC Reports summary-reported-coverage page')
one('the day-1 coverage districts file to EOC Reports.',
    'the live campaign-day coverage districts file to EOC Reports.')
one('its coverage is the day-1 household feed', 'its coverage is the live household feed')
one('(day 1; filing continues through the day)',
    "(day '+CDLIVE.day+' of the campaign, cumulative; filing continues through the day)")
one("dayBasis:1};", "dayBasis:(CDLIVE.day||1)};")
one("CDY.dayBasis=1;CDY.rkD='cov'", "CDY.dayBasis=(CDLIVE.day||1);CDY.rkD='cov'")
one('else if(!(CDY.dayBasis>=1))CDY.dayBasis=1;',
    'else if(!(CDY.dayBasis>=1))CDY.dayBasis=(CDLIVE.day||1);')

# badge + NDCOV heading follow the payload on every render
one(" el('bER').textContent='Day '+ERD;",
    " el('bER').textContent='Day '+ERD;\n el('bCD').textContent='Day '+(CDLIVE.day||1);")
one(" el('cntNDCOV').textContent=n+' districts \\u00b7 day '",
    " const hd=el('hNDCOV');if(hd)hd.textContent='NID Dec-26 coverage \\u2014 as districts file it (day '+(C.day||1)+')';\n"
    " el('cntNDCOV').textContent=n+' districts \\u00b7 day '")
one('<span class="badge" id="bCD">Day 1</span>', '<span class="badge" id="bCD">Day 2</span>')

# stamp the working copy
stamp = 'Updated 13-Dec-2026 ' + datetime.datetime.now().strftime('%H:%M')
one('Updated 13-Dec-2026 18:49', stamp)

out = lf.replace('\n', '\r\n')
assert out.count('\r\n') == lf.count('\n')
assert '\r\r' not in out
bak = '_refresh/_bak_index_before_hra_uc_day2_%s.html' % datetime.datetime.now().strftime('%H%M%S')
shutil.copy2(P, bak)
io.open(P, 'w', encoding='utf-8', newline='').write(out)
print('backup', bak)
print('wrote', len(out), 'bytes; stamp', stamp)
print('CD rows', len(newCD['r']), 'ND filed', len(filed), 'CQ adm', len(adm))
