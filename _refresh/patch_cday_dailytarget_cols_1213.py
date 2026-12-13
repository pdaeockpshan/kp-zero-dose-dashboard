"""Daily target and vs-daily coverage on the Daily analysis grid, exports, brief and deck.

Owner, 13-Dec-2026: the Daily analysis section still read as overall (cumulative)
target and coverage only. The KPI cards carry the daily target, but the district
table, its Excel/CSV sheet, the coordinator brief and the deck plate did not.

Each district's daily target = its overall target over its active campaign days
(3 normally, 5 in Peshawar and Khyber, the same convention as the Evening review).
Applied to the NID Dec-26 round only, matching the daily-target KPI cards.
"""
import os
import shutil

P = 'index.html'
BAK = '_refresh/_bak_index_before_dailytarget_cols_1213.html'

s = open(P, 'rb').read().decode('utf-8')
if '\r\n' not in s or s.count('\r') != s.count('\r\n'):
    raise SystemExit('ABORT: index.html has mixed or LF-only line endings')
t = s.replace('\r\n', '\n')


def rep(old, new, label):
    global t
    n = t.count(old)
    if n != 1:
        raise SystemExit('ABORT %s: anchor count %d' % (label, n))
    t = t.replace(old, new, 1)


# 1. district table: daily target after overall target, vs-daily after coverage
rep(r"""  {k:'tg',l:'Overall target',n:1,f:r=>cdNum(r.tg),tt:'Overall target as the portal reports it'},
  {k:'vo',l:'Vaccinated',n:1,f:r=>cdNum(r.vo)},
  {k:'cov',l:'Coverage',n:1,f:r=>r.cov==null?'\u2013':'<b>'+r.cov.toFixed(2)+'%</b>',sv:r=>r.cov,tt:'Vaccinated \u00f7 overall target \u00b7 the portal\u2019s own coverage cell'},""",
    r"""  {k:'tg',l:'Overall target',n:1,f:r=>cdNum(r.tg),tt:'Overall target as the portal reports it'},
  ...(isDec?[{k:'dt',l:'Daily target',n:1,f:r=>cdNum(Math.round((r.tg||0)/cdActD(r))),sv:r=>r.tg?r.tg/cdActD(r):null,tt:'Overall target \u00f7 the district\u2019s active campaign days: 3 normally, 5 in Peshawar and Khyber'}]:[]),
  {k:'vo',l:'Vaccinated',n:1,f:r=>cdNum(r.vo)},
  {k:'cov',l:'Coverage',n:1,f:r=>r.cov==null?'\u2013':'<b>'+r.cov.toFixed(2)+'%</b>',sv:r=>r.cov,tt:'Vaccinated \u00f7 overall target \u00b7 the portal\u2019s own coverage cell'},
  ...(isDec?[{k:'dcov',l:'vs daily target',n:1,f:r=>{const d=r.tg?r.tg/cdActD(r):0;return d?(r.vo/d*100).toFixed(1)+'%':'\u2013';},sv:r=>r.tg?(r.vo/(r.tg/cdActD(r))*100):null,tt:'Vaccinated \u00f7 the daily target \u00b7 the filed children against one day\u2019s plan'}]:[]),""",
    'district cols')

# 2. scope daily-target total
rep(""" const sT=sum('tg'),sV=sum('vo');""",
    """ const sT=sum('tg'),sV=sum('vo');
 const sDt=isDec?R.reduce((a,r)=>a+(r.tg?r.tg/cdActD(r):0),0):0;""",
    'scope daily total')

# 3. total row cells
rep(""" if(isDec)tot.cell.zd=cdNum(sum('zd'));""",
    """ if(isDec){tot.cell.dt=cdNum(Math.round(sDt));tot.cell.dcov=sDt?'<b>'+(sV/sDt*100).toFixed(1)+'%</b>':'\u2013';}
 if(isDec)tot.cell.zd=cdNum(sum('zd'));""",
    'total row daily cells')

# 4. district table caption
rep(""" (day 1; filing continues through the day). ICM missed and clusters""",
    """ (day 1; filing continues through the day). Daily target = each district\u2019s overall target over its 3 active campaign days (5 in Peshawar and Khyber), and vs daily target sets the filed children against it. ICM missed and clusters""",
    'district caption')

# 5. Excel/CSV district sheet
rep("""function cdDistSheet(R){
 const r1=v=>v==null?'':Math.round(v*100)/100;
 const H=['District','Division','Age band','Overall target','Vaccinated','Coverage %','Same-day HH coverage %','Still missed','Still missed % of HH target','Recorded missed','Still NA','Still refusals','Leftover','Recorded ZD','ICM children missed','ICM clusters','ICM recall %','Supervisor UCs assessed','Supervisor UCs passed','Team visits','Fixed-site visits','Transit visits','Supervisor checklist %','Teams supported %','UCs started','UCs in register'];
 const rows=R.map(r=>[DNAME(r.d),r.dv,r.ext?'0-10 extended':'under-5',r.tg,r.vo,r1(r.cov),r1(r.sd),r.sm,r1(r.smp),r.rm,r.sna,r.srf,r.left,r.zd,r.mi,r.cl,r1(r.rc?r.rv/r.rc*100:null),r.mua,r.mup,r.tv,r.fx,r.tr,r.schk,r.ssup,r.us,r.ucp]);
 return {H:H,rows:rows};
}""",
    """function cdDistSheet(R){
 const r1=v=>v==null?'':Math.round(v*100)/100;
 const isDec=CDY.camp==='DEC-26-1';
 const H=['District','Division','Age band','Overall target'].concat(isDec?['Daily target']:[],['Vaccinated','Coverage %'],isDec?['Coverage vs daily target %']:[],['Same-day HH coverage %','Still missed','Still missed % of HH target','Recorded missed','Still NA','Still refusals','Leftover','Recorded ZD','ICM children missed','ICM clusters','ICM recall %','Supervisor UCs assessed','Supervisor UCs passed','Team visits','Fixed-site visits','Transit visits','Supervisor checklist %','Teams supported %','UCs started','UCs in register']);
 const rows=R.map(r=>{const dt=r.tg?r.tg/cdActD(r):null;
  return [DNAME(r.d),r.dv,r.ext?'0-10 extended':'under-5',r.tg].concat(isDec?[r1(dt)]:[],[r.vo,r1(r.cov)],isDec?[r1(dt?r.vo/dt*100:null)]:[],[r1(r.sd),r.sm,r1(r.smp),r.rm,r.sna,r.srf,r.left,r.zd,r.mi,r.cl,r1(r.rc?r.rv/r.rc*100:null),r.mua,r.mup,r.tv,r.fx,r.tr,r.schk,r.ssup,r.us,r.ucp]);});
 return {H:H,rows:rows};
}""",
    'district sheet')

# 6. brief facts carry the daily target
rep(""" F.cov=F.tg?F.vo/F.tg*100:null;F.smp=F.hht?F.sm/F.hht*100:null;""",
    """ F.cov=F.tg?F.vo/F.tg*100:null;F.smp=F.hht?F.sm/F.hht*100:null;
 F.dt=isDec?R.reduce((a,r)=>a+(r.tg?r.tg/cdActD(r):0),0):null;
 F.dcov=F.dt?F.vo/F.dt*100:null;""",
    'brief facts')

# 7. brief tile
rep("""  {k:'Coverage of overall target',v:cdBPct(F.cov,2),s:fmt(F.vo)+' of '+fmt(F.tg)+' children',hi:1},""",
    """  {k:'Coverage of overall target',v:cdBPct(F.cov,2),s:fmt(F.vo)+' of '+fmt(F.tg)+' children',hi:1},
  ...(isDec?[{k:'Coverage vs daily target',v:cdBPct(F.dcov,1),s:'daily target '+fmt(Math.round(F.dt))+' children'}]:[]),""",
    'brief tile')

# 8. brief narrative
rep(""" leaving '+fmt(F.sm)+' still missed. '
  +'Against the household (MP) target'""",
    """ leaving '+fmt(F.sm)+' still missed. '
  +(isDec?'Against the daily target of '+fmt(Math.round(F.dt))+' children \\u2014 each district\\u2019s overall target over its 3 active campaign days, 5 in Peshawar and Khyber \\u2014 the filed figure is '+cdBPct(F.dcov,1)+'. ':'')
  +'Against the household (MP) target'""",
    'brief narrative')

# 9. deck daily target constant
rep("""  const tg=S('tg'),vo=S('vo'),sm=S('sm');
  const cov=tg?vo/tg*100:null;""",
    """  const tg=S('tg'),vo=S('vo'),sm=S('sm');
  const cov=tg?vo/tg*100:null;
  const dt=isDec?R.reduce((a,r)=>a+(r.tg?r.tg/cdActD(r):0),0):0;""",
    'deck constant')

# 10. deck plate coverage cell
rep("""   ['Coverage',cov==null?'\\u2013':cov.toFixed(2)+'%',fmt(vo)+' of '+fmt(tg)],""",
    """   ['Coverage',cov==null?'\\u2013':cov.toFixed(2)+'%',fmt(vo)+' of '+fmt(tg)+(dt?' \\u00b7 '+((vo/dt)*100).toFixed(1)+'% of daily '+fmt(Math.round(dt)):'')],""",
    'deck plate')

# 11. deck sources line
rep("""   +'Still missed = still not available + still refusals + leftover. Coverage = vaccinated \\u00f7 overall target.\\n\\n'""",
    """   +'Still missed = still not available + still refusals + leftover. Coverage = vaccinated \\u00f7 overall target; the daily target divides each district\\u2019s target over its 3 active campaign days (5 in Peshawar and Khyber), and the plate also shows the filed children against it.\\n\\n'""",
    'deck sources')

# 12. hint sentence
rep("""each district capped at its full target; days after the filed day are plan checkpoints.'""",
    """each district capped at its full target; days after the filed day are plan checkpoints. The district table carries the same daily target and vs-daily figure on every row.'""",
    'hint')

out = t.replace('\n', '\r\n')
if out.count('\r') != out.count('\r\n') or out.count('\n') != out.count('\r\n'):
    raise SystemExit('ABORT: rebuilt text is not clean CRLF')
shutil.copyfile(P, BAK)
open(P, 'wb').write(out.encode('utf-8'))
print('patched %s -> %d chars, crlf %d' % (P, len(out), out.count('\r\n')))
print('backup %s' % BAK)
