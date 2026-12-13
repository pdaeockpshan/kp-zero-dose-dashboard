# Daily analysis: Day control — compare filed coverage with the day-N plan share
# (N/8 of the overall target) beside the overall-target coverage card.
import io, sys, shutil, pathlib

P = pathlib.Path(r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html")
BAK = pathlib.Path(r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\_bak_index_before_daybasis_1213.html")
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

# 1. toolbar: Day select right after the Campaign picker
rep(' <span class="lbl">Campaign</span><select id="cdCamp" aria-label="Campaign"></select>',
    ' <span class="lbl">Campaign</span><select id="cdCamp" aria-label="Campaign"></select>\n'
    ' <span id="cdDayWrap"><span class="lbl">Day</span><select id="cdDay" aria-label="Campaign day whose share of the target to compare with"></select></span>',
    "toolbar")

# 2. state: default Day 1
rep("const CDY={camp:'DEC-26-1',div:'',dist:new Set(),teh:new Set(),uc:new Set(),mod:'all',rkD:'cov',rkU:'mi'};",
    "const CDY={camp:'DEC-26-1',div:'',dist:new Set(),teh:new Set(),uc:new Set(),mod:'all',rkD:'cov',rkU:'mi',dayBasis:1};",
    "CDY")

# 3. fill the Day select (Dec only; Nov is a complete round)
rep(""" s.value=CDY.camp;
}
function cdPaintBtns(){""",
""" s.value=CDY.camp;
}
function cdFillDay(){
 const s=el('cdDay'),w=el('cdDayWrap');if(!s)return;
 const isDec=CDY.camp==='DEC-26-1';
 if(w)w.style.display=isDec?'':'none';
 if(!isDec){CDY.dayBasis=0;s.innerHTML='';return;}
 const D=8;
 if(!(CDY.dayBasis>=1&&CDY.dayBasis<=D))CDY.dayBasis=1;
 s.innerHTML=[...Array(D)].map((_,i)=>{const d=i+1;
  return '<option value="'+d+'">Day '+d+(d===(CDLIVE.day||1)?' \\u2014 filed':'')+'</option>';}).join('');
 s.value=String(CDY.dayBasis);
}
function cdPaintBtns(){""",
    "cdFillDay")

# 4. day-plan KPI helper
rep("function cdRenderKpis(R){",
"""function cdDayKpi(tg,vo){
 const D=8,n=CDY.dayBasis;if(!(n>=1)||!(n<=D)||!tg)return '';
 const plan=tg*n/D,pace=plan?vo/plan*100:null,gap=vo-plan,rem=D-n;
 const need=rem>0&&gap<0?Math.ceil(-gap/rem):null;
 return cdKpi('Coverage vs day-'+n+' plan',pace==null?'\\u2013':'<b>'+pace.toFixed(1)+'%</b>',
  cdNum(vo)+' of '+cdNum(Math.round(plan))+' children planned by day '+n+' \\u00b7 '
  +(gap>=0?fmt(Math.round(gap))+' ahead':'<b>'+fmt(Math.round(-gap))+'</b> behind')
  +(need!=null?' \\u00b7 '+fmt(need)+' a day needed over the '+rem+' remaining days':'')
  +(n>(CDLIVE.day||1)?' \\u00b7 the filed figure is day '+(CDLIVE.day||1)+' of the campaign':'')
  +' \\u00b7 daily share '+n+'/'+D+', an even split of the 5-active + 3-catch-up schedule');
}
function cdRenderKpis(R){""",
    "cdDayKpi")

# 5. second coverage card, beside the overall-target one
rep(""" +cdKpi('Coverage of overall target',cov==null?'\\u2013':'<b>'+cov.toFixed(2)+'%</b>',cdNum(vo)+' of '+cdNum(tg)+' \\u00b7 the portal\\u2019s own coverage figure')""",
""" +cdKpi('Coverage of overall target',cov==null?'\\u2013':'<b>'+cov.toFixed(2)+'%</b>',cdNum(vo)+' of '+cdNum(tg)+' \\u00b7 the portal\\u2019s own coverage figure')
 +(isDec?cdDayKpi(tg,vo):'')""",
    "kpi card")

# 6. bind the select
rep(""" on('cdDiv','onchange',()=>{CDY.div=el('cdDiv').value;CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();cdPaintBtns();renderCDay();});""",
""" on('cdDiv','onchange',()=>{CDY.div=el('cdDiv').value;CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();cdPaintBtns();renderCDay();});
 on('cdDay','onchange',()=>{CDY.dayBasis=+el('cdDay').value||1;renderCDay();});""",
    "bind day")

# 7. campaign switch: hide for Nov, restore Day 1 when returning to Dec
rep("on('cdCamp','onchange',()=>{CDY.camp=el('cdCamp').value;CDY.div='';CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();if(CDY.camp!=='DEC-26-1')CDY.mod='all';cdFillDiv();cdFillRank();cdPaintBtns();renderCDay();});",
    "on('cdCamp','onchange',()=>{CDY.camp=el('cdCamp').value;CDY.div='';CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();if(CDY.camp!=='DEC-26-1')CDY.mod='all';else if(!(CDY.dayBasis>=1))CDY.dayBasis=1;cdFillDay();cdFillDiv();cdFillRank();cdPaintBtns();renderCDay();});",
    "camp switch")

# 8. reset restores the default day basis
rep("on('cdReset','onclick',()=>{CDY.div='';CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();CDY.mod='all';CDY.rkD='cov';",
    "on('cdReset','onclick',()=>{CDY.div='';CDY.dist.clear();CDY.teh.clear();CDY.uc.clear();CDY.mod='all';CDY.dayBasis=1;CDY.rkD='cov';",
    "reset")

# 9. keep the select in sync on every render and on bind
rep("""  cdFillCamp();cdFillDiv();cdFillRank();cdPaintBtns();
  const R=cdScoped()""",
"""  cdFillCamp();cdFillDay();cdFillDiv();cdFillRank();cdPaintBtns();
  const R=cdScoped()""",
    "render fill")

rep(""" cdFillCamp();cdFillDiv();cdFillRank();cdPaintBtns();
 {const sp=el('cdMapB')""",
""" cdFillCamp();cdFillDay();cdFillDiv();cdFillRank();cdPaintBtns();
 {const sp=el('cdMapB')""",
    "bind fill")

# 10. hint: say what the Day control compares against
rep("their denominators are never mixed into one total.'",
    "their denominators are never mixed into one total. The Day control compares the filed coverage with an even day-N share of the target (N/8 over the 8-day schedule); days after the filed day are plan checkpoints.'",
    "hint")

assert "\r" not in s
s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
out = io.open(P, encoding="utf-8", newline="").read()
print("OK chars", len(out), "CRLF", out.count("\r\n"), "LF", out.count("\n"), "origCRLF", nCRLF)
