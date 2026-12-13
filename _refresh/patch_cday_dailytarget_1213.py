# Daily analysis: daily target (target / 3 active days, / 5 in Peshawar & Khyber)
# with coverage against it, and align the Day-N card to the same cumulative plan.
import io, shutil, pathlib

P = pathlib.Path(r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html")
BAK = pathlib.Path(r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\_bak_index_before_dailytarget_1213.html")
shutil.copyfile(P, BAK)

s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
nCRLF = s.count("\r\n")
s = s.replace("\r\n", "\n")

def rep(old, new, tag):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("anchor %s: %d" % (tag, c))
    s = s.replace(old, new, 1)

# 1. daily target per district + cumulative plan through day N (capped at the full target)
rep("""function cdDayKpi(tg,vo){
 const D=8,n=CDY.dayBasis;if(!(n>=1)||!(n<=D)||!tg)return '';
 const plan=tg*n/D,pace=plan?vo/plan*100:null,gap=vo-plan,rem=D-n;
 const need=rem>0&&gap<0?Math.ceil(-gap/rem):null;
 return cdKpi('Coverage vs day-'+n+' plan',pace==null?'\\u2013':'<b>'+pace.toFixed(1)+'%</b>',
  cdNum(vo)+' of '+cdNum(Math.round(plan))+' children planned by day '+n+' \\u00b7 '
  +(gap>=0?fmt(Math.round(gap))+' ahead':'<b>'+fmt(Math.round(-gap))+'</b> behind')
  +(need!=null?' \\u00b7 '+fmt(need)+' a day needed over the '+rem+' remaining days':'')
  +(n>(CDLIVE.day||1)?' \\u00b7 the filed figure is day '+(CDLIVE.day||1)+' of the campaign':'')
  +' \\u00b7 daily share '+n+'/'+D+', an even split of the 5-active + 3-catch-up schedule');
}""",
"""const cdActD=r=>CDEXT.test(r.d)?5:3;
function cdDayPlan(R,n){
 return R.reduce((a,r)=>a+(r.tg||0)*Math.min(n,cdActD(r))/cdActD(r),0);
}
function cdDayKpi(R,tg,vo){
 const D=8,n=CDY.dayBasis;if(!(n>=1)||!(n<=D)||!tg)return '';
 const plan=cdDayPlan(R,n),pace=plan?vo/plan*100:null,gap=vo-plan;
 return cdKpi('Coverage vs day-'+n+' plan',pace==null?'\\u2013':'<b>'+pace.toFixed(1)+'%</b>',
  cdNum(vo)+' of '+cdNum(Math.round(plan))+' children planned by day '+n+' \\u00b7 '
  +(gap>=0?fmt(Math.round(gap))+' ahead':'<b>'+fmt(Math.round(-gap))+'</b> behind')
  +(n>(CDLIVE.day||1)?' \\u00b7 the filed figure is day '+(CDLIVE.day||1)+' of the campaign':'')
  +' \\u00b7 each district\\u2019s target over its 3 active days (5 in Peshawar & Khyber), capped at its full target');
}""",
    "day helper")

# 2. daily target totals in the KPI block
rep(" const cov=tg?vo/tg*100:null, notStarted=R.filter(r=>!(r.vo>0)).length;",
""" const cov=tg?vo/tg*100:null, notStarted=R.filter(r=>!(r.vo>0)).length;
 const dailyT=S(r=>r.tg?r.tg/cdActD(r):0), dcov=dailyT?vo/dailyT*100:null;""",
    "daily totals")

# 3. daily-target card beside overall coverage; day card uses the same model
rep(""" +cdKpi('Coverage of overall target',cov==null?'\\u2013':'<b>'+cov.toFixed(2)+'%</b>',cdNum(vo)+' of '+cdNum(tg)+' \\u00b7 the portal\\u2019s own coverage figure')
 +(isDec?cdDayKpi(tg,vo):'')""",
""" +cdKpi('Coverage of overall target',cov==null?'\\u2013':'<b>'+cov.toFixed(2)+'%</b>',cdNum(vo)+' of '+cdNum(tg)+' \\u00b7 the portal\\u2019s own coverage figure')
 +(isDec?cdKpi('Coverage vs daily target',dcov==null?'\\u2013':'<b>'+dcov.toFixed(1)+'%</b>',cdNum(vo)+' filed \\u00b7 daily target '+cdNum(Math.round(dailyT))+' \\u00b7 each district\\u2019s overall target over its 3 active days (5 in Peshawar & Khyber)'):'')
 +(isDec?cdDayKpi(R,tg,vo):'')""",
    "daily card")

# 4. hint: describe the daily target and the cumulative plan
rep("The Day control compares the filed coverage with an even day-N share of the target (N/8 over the 8-day schedule); days after the filed day are plan checkpoints.",
    "The daily-target card divides each district\\u2019s target over its 3 active days (5 in Peshawar and Khyber), and the Day control compares the filed coverage with the plan through day N, each district capped at its full target; days after the filed day are plan checkpoints.",
    "hint")

assert "\r" not in s
s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
out = io.open(P, encoding="utf-8", newline="").read()
print("OK chars", len(out), "CRLF", out.count("\r\n"), "LF", out.count("\n"), "origCRLF", nCRLF)
