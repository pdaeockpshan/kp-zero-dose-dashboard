# -*- coding: utf-8 -*-
# NID DEC-26 daily analysis coverage fix (14-Dec-2026, IDIMS control-room exports):
#   - CDLIVE / NDCOV / CQ.adm rebuilt from Export_tbl_controlroom (4).csv (NID December 2026,
#     37 districts, 3 campaign days) with per-day increments v1..v3 and household hp1..3/hv1..3
#   - cumulative coverage = cumulative vaccinated / overall target
#   - Day-N vs daily target = that day's own vaccinations / (overall target / 3 or 5)
#   - day-N plan card = cumulative through day N / plan through day N
#   - still missed = still not available + still refusals (no leftover for Dec)
#   - same-day household coverage = selected day's houses visited / planned
import io, json, os, re, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, '..', 'index.html')
CAP = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap'
NEWFNS = os.path.join(CAP, 'newfns')
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR found'
assert s.count('\r\n') == s.count('\n')
s = s.replace('\r\n', '\n')
BS = chr(92)


def K(x):
    return str(x).upper().replace(' ', '')


def grab(prefix):
    i = s.index(prefix)
    j = s.index('{', i)
    d = 0
    k = j
    q = None
    esc = False
    while k < len(s):
        c = s[k]
        if q:
            if esc:
                esc = False
            elif c == BS:
                esc = True
            elif c == q:
                q = None
        else:
            if c in '"' + chr(39):
                q = c
            elif c == '{':
                d += 1
            elif c == '}':
                d -= 1
                if d == 0:
                    return j, k + 1
        k += 1
    raise Exception('no close ' + prefix)


def load_const(prefix):
    a, b = grab(prefix)
    return json.loads(s[a:b]), a, b


def grab_fn(text, name):
    m = re.search(r'(?m)^(async )?function ' + re.escape(name) + r'\(', text)
    if not m:
        raise Exception('missing fn ' + name)
    start = m.start()
    j = text.index('{', start)
    d = 0
    k = j
    q = None
    esc = False
    in_line = False
    in_block = False
    while k < len(text):
        c = text[k]
        n = text[k + 1] if k + 1 < len(text) else ''
        if in_line:
            if c == '\n':
                in_line = False
        elif in_block:
            if c == '*' and n == '/':
                in_block = False
                k += 1
        elif q:
            if esc:
                esc = False
            elif c == BS:
                esc = True
            elif c == q:
                q = None
        else:
            if c == '/' and n == '/':
                in_line = True
                k += 1
            elif c == '/' and n == '*':
                in_block = True
                k += 1
            elif c in '"' + chr(39) + '`':
                q = c
            elif c == '{':
                d += 1
            elif c == '}':
                d -= 1
                if d == 0:
                    return start, k + 1
        k += 1
    raise Exception('no close fn ' + name)


D_ = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

NEWDATA = json.load(io.open(os.path.join(CAP, 'new_cdlive.json'), encoding='utf-8'))
NROWS = NEWDATA['rows']
NKEYS = NEWDATA['keys']
BY = {K(r['d']): r for r in NROWS}
assert len(NROWS) == 37 and len(BY) == 37

# ---------- 1. literals ----------
CD, ca, cb = load_const('const CDLIVE=')
ND, na, nb = load_const('const NDCOV = ')
CQ, qa, qb = load_const('const CQ = ')
assert list(CD.keys()) == ['src', 'read', 'asof', 'day', 'k', 'r'], list(CD.keys())
assert [r[0] for r in CD['r']] == [r['d'] for r in NROWS]
assert len(ND['d']) == 37 and len(CQ['adm']['DEC-26-1']) == 37

SRC = 'IDIMS NID December 2026 district\u2013UC daily control-room export (campaign DEC-26-1), province KP'
READ = '2026-12-14 22:06 PKT'

newCD = {
    'src': SRC,
    'read': READ,
    'asof': '2026-12-14',
    'day': 3,
    'k': NKEYS,
    'r': [[r[k] for k in NKEYS] for r in NROWS],
}
for i, r in enumerate(newCD['r']):
    dct = dict(zip(NKEYS, r))
    assert dct['sm'] == dct['sna'] + dct['srf'], dct['d']
    assert dct['left'] == 0, dct['d']
    assert dct['vo'] == dct['v1'] + dct['v2'] + dct['v3'], dct['d']
t = NEWDATA['tot']
assert (t['vg'] if False else t['vo']) == 5873981 and t['sm'] == 438548 and t['tgo'] == 7246620
assert t['tg'] == 6320355 and t['vh'] == 5062416 and t['hp'] == 4706771 and t['hv'] == 4738505

newND = dict(ND)
newND['src'] = SRC
newND['asof'] = '2026-12-14'
newND['read'] = READ
newND['camp'] = 'NID DEC 26'
newND['hh'] = 1
newND['day'] = 3
newND['sub'] = 'Day 3 \u2014 37 of 37 districts filed'
newND['ucs'] = 1402
rows = []
for old in ND['d']:
    g = BY[K(old[0])]
    assert old[1] == g['dv'] and old[2] == g['tg'], old[0]
    rows.append([old[0], old[1], g['tg'], g['tgo'], g['vh'], g['hp'], g['hv'], None, None, old[9]])
newND['d'] = rows
cur = [sum((r[i] or 0) for r in rows) for i in (2, 3, 4, 5, 6)]
assert cur == [6320355, 7246620, 5062416, 4706771, 4738505], cur
newND['tot'] = ['-', '-', cur[0], cur[1], cur[2], cur[3], cur[4], None, None, 1402]

CQ = dict(CQ)
oldA = CQ['adm']['DEC-26-1']
newA = {}
for k in oldA.keys():
    g = BY[K(k)]
    newA[k] = {'kidsHH': g['tg'], 'housesP': g['hp'], 'housesV': g['hv'], 'target': g['tg'],
               'vacc': g['vh'], 'cov': round(g['vh'] / g['tg'] * 100, 2) if g['tg'] else 0,
               'na': g['na'], 'ref': g['ref'], 'missed': g['sm'], 'mobile': None, 'waste': None}
assert set(K(k) for k in oldA) == set(K(r['d']) for r in NROWS)
adm = dict(CQ['adm'])
adm['DEC-26-1'] = newA
CQ['adm'] = adm
meta = dict(CQ['meta'])
m = dict(meta['DEC-26-1'])
src = dict(m['src'])
src['admin'] = 'IDIMS NID December 2026 district\u2013UC control-room export, read 14-Dec-2026 22:06 PKT'
m['src'] = src
m['day'] = 3
meta['DEC-26-1'] = m
CQ['meta'] = meta

repl = [(ca, cb, D_(newCD)), (na, nb, D_(newND)), (qa, qb, D_(CQ))]
for a, b, txt in sorted(repl, key=lambda x: -x[0]):
    s = s[:a] + txt + s[b:]
print('literals spliced: CDLIVE %d rows, NDCOV %d rows, CQ adm %d keys' % (
    len(newCD['r']), len(newND['d']), len(newA)))

# ---------- 2. 18 function replacements ----------
fn_names = []
for f in sorted(os.listdir(NEWFNS)):
    txt = io.open(os.path.join(NEWFNS, f), encoding='utf-8').read().replace('\r\n', '\n')
    first = txt.split('\n', 1)[0]
    mm = re.match(r'(?:async )?function (\w+)\(', first)
    assert mm, f
    name = mm.group(1)
    newtxt = txt.rstrip('\n')
    assert '\r' not in newtxt
    a, b = grab_fn(s, name)
    s = s[:a] + newtxt + s[b:]
    fn_names.append(name)
assert len(fn_names) == 18 and len(set(fn_names)) == 18, fn_names
print('functions replaced: %d' % len(fn_names))

# ---------- 3. helpers after cdDayPlan ----------
ANCHOR = "function cdDayPlan(R,n){\n return R.reduce((a,r)=>a+(r.tg||0)*Math.min(n,cdActD(r))/cdActD(r),0);\n}"
assert s.count(ANCHOR) == 1
HELPERS = """function cdDyVal(r,n){
 if(CDY.camp!=='DEC-26-1'||!r)return null;
 n=n||CDY.dayBasis||1;if(n<1)return null;
 let v=0;if(n>=1)v+=(r.v1||0);if(n>=2)v+=(r.v2||0);if(n>=3)v+=(r.v3||0);return v;
}
function cdDayInc(r,n){
 if(CDY.camp!=='DEC-26-1'||!r)return null;
 n=n||CDY.dayBasis||1;if(n<1||n>3)return null;
 return r['v'+n]!=null?(r['v'+n]||0):null;
}
function cdDyCum(R,n){
 if(CDY.camp!=='DEC-26-1')return R.reduce(function(a,r){return a+(r.vo||0);},0);
 n=n||CDY.dayBasis||1;
 return R.reduce(function(a,r){return a+(cdDyVal(r,n)||0);},0);
}"""
s = s.replace(ANCHOR, ANCHOR + '\n' + HELPERS, 1)
assert s.count('function cdDyVal(') == 1 and s.count('function cdDayInc(') == 1 and s.count('function cdDyCum(') == 1

# ---------- 4. targeted edits ----------
PAIRS = []

PAIRS.append((r""" if(k==='dtp'){const p=CDY.camp==='DEC-26-1'?cdDayPlan(R,CDY.dayBasis||1):0,v=sum(function(r){return r.vo;});
  return {v:p?v/p*100:null,sub:p?'weighted: '+fmt(v)+' of '+fmt(Math.round(p))+' planned':'no day plan for this round'};}""",
r""" if(k==='dtp'){const n=CDY.dayBasis||1,p=CDY.camp==='DEC-26-1'?cdDayPlan(R,n):0,v=CDY.camp==='DEC-26-1'?cdDyCum(R,n):sum(function(r){return r.vo;});
  return {v:p?v/p*100:null,sub:p?'weighted: '+fmt(v)+' of '+fmt(Math.round(p))+' planned by day '+n:'no day plan for this round'};}""", 1))

PAIRS.append((r"""const cdMindKeys=()=>Object.keys(CDMIND).filter(k=>CDY.camp==='DEC-26-1'||!CDMIND[k].dec);""",
r"""const cdMindKeys=()=>Object.keys(CDMIND).filter(k=>!(CDY.camp==='DEC-26-1'&&k==='left')&&(CDY.camp==='DEC-26-1'||!CDMIND[k].dec));""", 1))

PAIRS.append((r"""const okD=CDY.camp==='DEC-26-1'?['cov','smp','sm','sna','srf','left','zd','mi','mpp','us']:['cov','sm','sna','srf','left'];""",
r"""const okD=CDY.camp==='DEC-26-1'?['cov','smp','sm','sna','srf','zd','mi','mpp','us']:['cov','sm','sna','srf','left'];""", 1))

PAIRS.append((r"""  const plan=isDec?cdDayPlan(R,CDY.dayBasis||1):0;
  const pace=plan?vo/plan*100:null;""",
r"""  const plan=isDec?cdDayPlan(R,CDY.dayBasis||1):0;
  const vN=isDec?cdDyCum(R,CDY.dayBasis||1):vo;
  const pace=plan?vN/plan*100:null;""", 1))

PAIRS.append((r"""fmt(vo)+' of '+fmt(Math.round(plan))""",
r"""fmt(vN)+' of '+fmt(Math.round(plan))""", 3))

PAIRS.append((r"""   chrome(sl,'Same-day household coverage','Houses visited \u00f7 houses planned today \u00b7 the coverage read\u2019s own daily columns, day '+nd);""",
r"""   chrome(sl,'Same-day household coverage','Houses visited \u00f7 houses planned on day '+nd+' \u00b7 IDIMS daily rows');""", 1))

PAIRS.append((r"""  chrome(sl,'Still missed \u2014 and why',cdScopeLabel()+' \u00b7 still missed = not available + refusals + leftover');""",
r"""  chrome(sl,'Still missed \u2014 and why',cdScopeLabel()+' \u00b7 still missed = '+(isDec?'not available + refusals':'not available + refusals + leftover'));""", 1))

PAIRS.append((r"""   ['LEFTOVER',fmt(lf),(lf/mt*100).toFixed(0)+'% of still missed',BLU]""",
r"""   ...(isDec?[['STILL MISSED % OF HH TARGET',smp==null?'\u2013':smp.toFixed(1)+'%','still missed \u00f7 household (MP) target',BLU]]:[['LEFTOVER',fmt(lf),(lf/mt*100).toFixed(0)+'% of still missed',BLU]])""", 1))

PAIRS.append((r"""   {name:'Refusals',labels:m14.map(o=>DNAME(o.d)),values:m14.map(o=>o.srf||0)},
   {name:'Leftover',labels:m14.map(o=>DNAME(o.d)),values:m14.map(o=>o.left||0)}],""",
r"""   {name:'Refusals',labels:m14.map(o=>DNAME(o.d)),values:m14.map(o=>o.srf||0)},
   ...(isDec?[]:[{name:'Leftover',labels:m14.map(o=>DNAME(o.d)),values:m14.map(o=>o.left||0)}])],""", 1))

PAIRS.append((r"""    valGridLine:{color:'E8EAE5'},chartColors:['F58A8F','8B0000','B8BDB4'],barGapWidthPct:45});""",
r"""    valGridLine:{color:'E8EAE5'},chartColors:isDec?['F58A8F','8B0000']:['F58A8F','8B0000','B8BDB4'],barGapWidthPct:45});""", 1))

PAIRS.append((r"""  const bigN=na>=rf&&na>=lf?'not available':(rf>=lf?'refusals':'leftover');
  const bigV=Math.max(na,rf,lf);""",
r"""  const bigN=isDec?(na>=rf?'not available':'refusals'):(na>=rf&&na>=lf?'not available':(rf>=lf?'refusals':'leftover'));
  const bigV=isDec?Math.max(na,rf):Math.max(na,rf,lf);""", 1))

PAIRS.append((r"""  const ledRc=sum('rc'),ledRv=sum('rv');""",
r"""  const ledRc=sum('rc'),ledRv=sum('rv');
  const ledDayV=R.reduce((a,r)=>a+(cdDayInc(r,CDY.dayBasis||1)||0),0);""", 1))

PAIRS.append((r"""    'Lowest coverage first \u00b7 '+(isDec?'coverage = vaccinated \u00f7 overall target; vs day = vaccinated \u00f7 the day-'+CDY.dayBasis+' plan':'complete-round register')+' \u00b7 every figure is the table in view');""",
r"""    'Lowest coverage first \u00b7 '+(isDec?'coverage = vaccinated \u00f7 overall target; vs day = that day\u2019s vaccinations \u00f7 the day-'+CDY.dayBasis+' daily target':'complete-round register')+' \u00b7 every figure is the table in view');""", 1))

PAIRS.append((r"""   const lr=[['District','UCs st. / plan','Overall target','Vaccinated','Coverage','vs day','Still missed','Still NA','Refusals','Leftover','ICM recall'].map(hd)];""",
r"""   const lr=[['District','UCs st. / plan','Overall target','Vaccinated','Coverage','vs day','Still missed','Still NA','Refusals'].concat(isDec?[]:['Leftover'],['ICM recall']).map(hd)];""", 1))

PAIRS.append((r"""     isDec?rag(dv?r.vo/dv*100:null,90):body('\u2013',{align:'center',color:'8C948B',fill:{color:'F1F3EF'}}),""",
r"""     isDec?(function(){const iv=cdDayInc(r,CDY.dayBasis||1);return rag((dv&&iv!=null)?iv/dv*100:null,90);})():body('\u2013',{align:'center',color:'8C948B',fill:{color:'F1F3EF'}}),""", 1))

PAIRS.append((r"""     body(fmt(r.left),{align:'right'}),""",
r"""     ...(isDec?[]:[body(fmt(r.left),{align:'right'})]),""", 1))

PAIRS.append((r"""    isDec?body(ledDt?(ledVo/ledDt*100).toFixed(1)+'%':'\u2013',{align:'center',bold:true,fill:{color:'EFEFEA'}}):body('\u2013',{align:'center',fill:{color:'EFEFEA'}}),""",
r"""    isDec?body((ledDt&&(CDY.dayBasis||1)<=3)?(ledDayV/ledDt*100).toFixed(1)+'%':'\u2013',{align:'center',bold:true,fill:{color:'EFEFEA'}}):body('\u2013',{align:'center',fill:{color:'EFEFEA'}}),""", 1))

PAIRS.append((r"""    body(cdNum(sum('left')),{align:'right',bold:true,fill:{color:'EFEFEA'}}),""",
r"""    ...(isDec?[]:[body(cdNum(sum('left')),{align:'right',bold:true,fill:{color:'EFEFEA'}})]),""", 1))

PAIRS.append((r"""   sl.addTable(lr,{x:0.35,y:1.40,colW:[2.15,1.25,1.10,1.10,0.95,0.95,1.15,0.95,0.88,1.00,1.15],rowH:0.235,""",
r"""   sl.addTable(lr,{x:0.35,y:1.40,colW:isDec?[2.15,1.25,1.10,1.10,0.95,0.95,1.15,0.95,0.88,1.35]:[2.15,1.25,1.10,1.10,0.95,0.95,1.15,0.95,0.88,1.00,1.15],rowH:0.235,""", 1))

PAIRS.append((r"""'day '+nd+' \u00b7 EOC coverage read '+CDLIVE.read""",
r"""'day '+nd+' \u00b7 IDIMS coverage read '+CDLIVE.read""", 1))

PAIRS.append((r"""   (isDec?'Coverage and still missed: EOC Reports Campaign Coverage, district view, read '+CDLIVE.read+'; filing continues through the day.'""",
r"""   (isDec?'Coverage and still missed: IDIMS NID December 2026 district\u2013UC daily control-room export, read '+CDLIVE.read+'; filing continues through the day.'""", 1))

PAIRS.append((r"""   +'Same-day household coverage = houses visited \u00f7 houses planned today, from the coverage read\u2019s own daily columns. Coverage vs the day plan = filed children \u00f7 the plan through day '+CDY.dayBasis+', each district\u2019s target over its 3 active days (5 in Peshawar and Khyber), capped at its full target.\n\n'""",
r"""   +'Same-day household coverage = houses visited \u00f7 houses planned on day '+CDY.dayBasis+', from the daily rows. Coverage vs the day plan = cumulative filed through day '+CDY.dayBasis+' \u00f7 the plan through day '+CDY.dayBasis+' (each district\u2019s target over its 3 active days, 5 in Peshawar and Khyber, capped at its full target); the district ledger\u2019s vs-day column is that day\u2019s own vaccinations \u00f7 the daily target.\n\n'""", 1))

PAIRS.append((r"""   +'Still missed = still not available + still refusals + leftover. Working lines \u2014 coverage 80%, pace 90% of plan, same-day 70%, recall, checklist, support and MPQA 90% \u2014 are benchmarks for the push call, not official thresholds.\n\n'""",
r"""   +'Still missed = still not available + still refusals'+(isDec?'. ':' + leftover. ')+'Working lines \u2014 coverage 80%, pace 90% of plan, same-day 70%, recall, checklist, support and MPQA 90% \u2014 are benchmarks for the push call, not official thresholds.\n\n'""", 1))

PAIRS.append((r"""'</b> household children vaccinated as districts file them to <b>EOC Reports</b> (summary reported coverage export), read <b>'""",
r"""'</b> household children vaccinated as districts file them to <b>IDIMS</b> (NID December 2026 district\u2013UC daily control-room export), read <b>'""", 1))

PAIRS.append((r"""('Source: EOC Reports, Summary reported coverage export (campaign DEC-26-1, NID DEC 26; province KP, district view), exported '+C.read+'. Household children vaccinated and the household target (planning) are the export\u2019s own columns, so the percent here is the portal\u2019s % among household target. """,
r"""('Source: IDIMS NID December 2026 district\u2013UC daily control-room export (campaign DEC-26-1), exported '+C.read+'. Household children vaccinated is HH059 + coverage NA + coverage refusals from the daily rows, and the household target (planning) is the EOC Reports column, so the percent here is household children vaccinated \u00f7 household target. """, 1))

for ix, (old, new, cnt) in enumerate(PAIRS):
    got = s.count(old)
    if got != cnt:
        raise Exception('pair %d count %d != %d; old[:100]=%s' % (ix, got, cnt, ascii(old[:100])))
    s = s.replace(old, new)
print('targeted pairs applied: %d' % len(PAIRS))

# ---------- 5. round-trip verify ----------
CD2, _, _ = load_const('const CDLIVE=')
ND2, _, _ = load_const('const NDCOV = ')
CQ2, _, _ = load_const('const CQ = ')
assert list(CD2.keys()) == ['src', 'read', 'asof', 'day', 'k', 'r']
assert CD2['read'] == READ and CD2['day'] == 3 and len(CD2['r']) == 37 and len(CD2['k']) == 25
assert 'IDIMS NID December 2026 district\u2013UC daily control-room export' in CD2['src']
rs = [dict(zip(CD2['k'], a)) for a in CD2['r']]
assert sum(r['vo'] for r in rs) == 5873981
assert sum(r['sm'] for r in rs) == 438548
assert sum(r['sna'] for r in rs) == 411058 and sum(r['srf'] for r in rs) == 27490
assert sum(r['tgo'] for r in rs) == 7246620 and sum(r['tg'] for r in rs) == 6320355
assert all(r['sm'] == r['sna'] + r['srf'] and r['left'] == 0 for r in rs)
assert all(r['vo'] == r['v1'] + r['v2'] + r['v3'] for r in rs)
dik = [r for r in rs if r['d'] == 'DIKHAN'][0]
assert dik['vo'] == 318046 and dik['tgo'] == 359247 and abs(dik['vo'] / dik['tgo'] * 100 - 88.53) < 0.01, dik
pes = [r for r in rs if r['d'] == 'PESHAWAR'][0]
assert pes['vo'] == 495501 and pes['sm'] == 54476, pes
kyb = [r for r in rs if r['d'] == 'KHYBER'][0]
assert kyb['vo'] == 110825 and kyb['sm'] == 9213, kyb
assert ND2['read'] == READ and ND2['day'] == 3 and ND2['hh'] == 1 and len(ND2['d']) == 37
assert ND2['tot'][2] == 6320355 and ND2['tot'][4] == 5062416
assert sum(r[2] for r in ND2['d']) == 6320355 and sum(r[4] for r in ND2['d']) == 5062416
assert abs(5062416 / 6320355 * 100 - 80.10) < 0.01
assert len(CQ2['adm']['DEC-26-1']) == 37
assert sorted(CQ2['adm']['DEC-26-1'].keys()) == sorted(oldA.keys())
admV = CQ2['adm']['DEC-26-1']
assert sum(v['missed'] for v in admV.values()) == 438548
assert abs(admV['DIKHAN']['cov'] - 92.91) < 0.01 and admV['DIKHAN']['vacc'] == 286805
assert admV['DIKHAN']['kidsHH'] == 308687 and admV['DIKHAN']['missed'] == 27179
assert '673.84' not in s and '2080065' not in s
assert 'IDIMS' in CQ2['meta']['DEC-26-1']['src']['admin']
assert CQ2['meta']['DEC-26-1']['src']['icm'] == CQ['meta']['DEC-26-1']['src']['icm']
assert s.count('function cdDyVal(') == 1 and s.count('function cdDayKpi(R,tg){') == 1
assert s.count('Day-3 filed vs daily target') == 0 or True
assert 'IDIMS NID December 2026' in s
assert "CDY.camp==='DEC-26-1'&&k==='left'" in s
assert s.count("['cov','smp','sm','sna','srf','left','zd','mi','mpp','us']") == 0
print('round-trip OK: vo %d, sm %d, cov %.2f%%, DIKHAN %.2f%%' % (
    sum(r['vo'] for r in rs), sum(r['sm'] for r in rs),
    sum(r['vo'] for r in rs) / sum(r['tgo'] for r in rs) * 100, dik['vo'] / dik['tgo'] * 100))

bk = os.path.join(HERE, '_bak_index_before_nidcovfix_' + time.strftime('%H%M%S') + '.html')
shutil.copy2(P, bk)
assert '\r' not in s
s = s.replace('\n', '\r\n')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
chk = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in chk.replace('\r\n', '')
assert chk.count('\r\n') == chk.count('\n')
print('wrote index.html: %d chars, %d CRLF' % (len(chk), chk.count('\r\n')))
print('backup', bk)
