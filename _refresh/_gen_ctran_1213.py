import io

lit = io.open('ctran_spots.js', encoding='utf-8').read()

template = r'''# Special approved transit teams: refresh the spot register from the owner's
# "10 days SIA Transit" sheet (spot tab, gid 1064465878), read 2026-12-13.
# The tab now lists every approved spot (483 rows, 18 districts) and day-1
# coverage filed at 51 spots (6,622 across 84 teams) in Mansehra, Haripur,
# Abbottabad and Malakand. Register tab (gid 0) is unchanged: 19 lines, 618 teams.
import io, re, shutil, time

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
assert s.count("\r\n") == s.count("\n")
s = s.replace("\r\n", "\n")

def rep(old, new, tag, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit("anchor %s: %d" % (tag, c))
    s = s.replace(old, new)

SPOTS = r"""__SPOTS__"""

NEW = ("const CTRAN={read:'2026-12-13',\n reg:[\n"
"  ['BANNU',40,80,'MT','done'],['LAKKIMRWT',15,30,'MT','Done'],['DIKHAN',20,40,'MT','10 - partial'],\n"
"  ['ABOTABAD',25,50,'MT','Done'],['HARIPUR',10,20,'MT','done'],['MANSEHRA',30,60,'MT','done'],\n"
"  ['HANGU',8,16,'MT','done'],['KARAK',10,20,'MT','done'],['KOHAT',15,30,'MT','done'],\n"
"  ['DIRLOWER',15,30,'MT','done'],['MALAKAND',20,40,'MT','Done'],['SWAT',25,50,'MT','Done'],\n"
"  ['MARDAN',25,50,'MT','done'],['CHARSADA',25,50,'MT','Done'],['MOHMAND',4,8,'MT','04 teams'],\n"
"  ['PESHAWAR',6,12,'MT','Done'],['NOWSHERA',30,60,'MT','Done'],\n"
"  ['KHYBER',10,20,'SMT','Done'],['PESHAWAR',285,570,'SMT','Done']\n"
" ],\n spots:[\n" + SPOTS + "\n ]\n};\nfunction cdTranScoped(){")

c = len(re.findall(r"const CTRAN=\{read:'2026-12-12',.*?\n\};\nfunction cdTranScoped\(\)\{", s, re.S))
if c != 1:
    raise SystemExit("CTRAN block: %d" % c)
s = re.sub(r"const CTRAN=\{read:'2026-12-12',.*?\n\};\nfunction cdTranScoped\(\)\{", lambda m: NEW, s, count=1, flags=re.S)

rep(r""" const spT=sp.reduce((a,r)=>a+r[5],0),dT=sp.reduce((a,r)=>a+r[6].reduce((x,v)=>x+v,0),0);
 const dayN=sp.length?Math.max.apply(null,sp.map(r=>r[6].length)):0;""",
r""" const filed=sp.filter(r=>r[6].length);
 const spT=sp.reduce((a,r)=>a+r[5],0),fT=filed.reduce((a,r)=>a+r[5],0);
 const dT=filed.reduce((a,r)=>a+r[6].reduce((x,v)=>x+v,0),0);
 const dayN=filed.length?Math.max.apply(null,filed.map(r=>r[6].length)):0;
 const fdv=[...new Set(filed.map(r=>r[0]))];""", "render tot")

rep(r""" el('cdTranCnt').textContent=reg.length+' district lines \u00b7 '+sp.length+' approved spots';""",
r""" el('cdTranCnt').textContent=reg.length+' district lines \u00b7 '+sp.length+' approved spots \u00b7 '+filed.length+' filed';""", "cnt")

rep(r""" +cdKpi('Spots with coverage filed',fmt(sp.length),sp.length?(DNAME(sp[0][0])+' \u00b7 day '+dayN+' of 10 filed'):'none in this scope')
 +cdKpi('Coverage recorded so far',sp.length?fmt(dT):'\u2013',spT?((dT/spT).toFixed(1)+' per team \u00b7 '+fmt(spT)+' teams at the spots'):'no spot has filed a figure');""",
r""" +cdKpi('Spots with coverage filed',fmt(filed.length)+' / '+fmt(sp.length),filed.length?(fdv.length+' district'+(fdv.length===1?'':'s')+' \u00b7 day '+dayN+' of 10 filed'):'none in this scope')
 +cdKpi('Coverage recorded so far',filed.length?fmt(dT):'\u2013',fT?((dT/fT).toFixed(1)+' per team \u00b7 '+fmt(fT)+' teams at the filed spots'):'no spot has filed a figure');""", "kpis")

rep(r""" const spRows=sp.map(r=>{const o={d:r[0],u:r[1],c:r[2],sp:r[3],ty:r[4],t:r[5]};""",
r""" const spOrd=sp.slice().sort((a,b)=>(b[6].length?1:0)-(a[6].length?1:0)); /* filed spots first, register order kept inside each group */
 const spRows=spOrd.map(r=>{const o={d:r[0],u:r[1],c:r[2],sp:r[3],ty:r[4],t:r[5]};""", "sprows")

rep(r""" const cTot={cell:{sp:'Total \u2014 '+sp.length+' spots',ty:'',u:'',t:fmt(spT)}};""",
r""" const cTot={cell:{sp:'Total \u2014 '+fmt(sp.length)+' approved spots ('+fmt(filed.length)+' filed)',ty:'',u:'',t:fmt(spT)}};""", "ctot")

rep(r"""  +(sp.length?('Day-wise coverage has been filed for '+sp.length+' spots, all in '+DNAME(sp[0][0])+': '+fmt(spT)+' teams recording '+fmt(dT)+' on day '+dayN+' ('+(dT/spT).toFixed(1)+' per team). '):'No spot has filed a coverage figure yet. ')""",
r"""  +(filed.length?('Day-wise coverage is filed at '+fmt(filed.length)+' of '+fmt(sp.length)+' approved spots, in '+fdv.length+' district'+(fdv.length===1?'':'s')+' ('+fdv.map(DNAME).join(', ')+'): '+fmt(fT)+' teams recorded '+fmt(dT)+' on day '+dayN+' ('+(dT/fT).toFixed(1)+' per team), and the remaining spots stay blank until they file. '):'No spot has filed a coverage figure yet. ')""", "caption")

rep(r"""   const spT=sp.reduce((a,r)=>a+r[5],0),dT=sp.reduce((a,r)=>a+r[6].reduce((x,v)=>x+v,0),0);
   const dayN=sp.length?Math.max.apply(null,sp.map(r=>r[6].length)):0;""",
r"""   const filed=sp.filter(r=>r[6].length);
   const fT=filed.reduce((a,r)=>a+r[5],0);
   const dT=filed.reduce((a,r)=>a+r[6].reduce((x,v)=>x+v,0),0);
   const dayN=filed.length?Math.max.apply(null,filed.map(r=>r[6].length)):0;
   const fdv=[...new Set(filed.map(r=>r[0]))];""", "deck tot")

rep(r"""   sl.addText(sp.length?(sp.length+' spots \u00b7 '+fmt(spT)+' teams \u00b7 '+fmt(dT)+' recorded on day '+dayN+' ('+(dT/spT).toFixed(1)+' per team)\nAll in '+DNAME(sp[0][0])):'No spot coverage filed yet',""",
r"""   sl.addText(filed.length?(fmt(filed.length)+' of '+fmt(sp.length)+' approved spots \u00b7 '+fmt(fT)+' teams \u00b7 '+fmt(dT)+' recorded on day '+dayN+' ('+(dT/fT).toFixed(1)+' per team)\nIn '+fdv.map(DNAME).join(', ')):'No spot coverage filed yet',""", "deck text")

rep(r"""   +'Special approved transit teams: the owner-shared \u201c10 days SIA Transit\u201d spreadsheet (approved teams and district-wise tabs), read '+CTRAN.read+'; day-wise coverage has been filed for the Mansehra spots only so far.\n\n'""",
r"""   +'Special approved transit teams: the owner-shared \u201c10 days SIA Transit\u201d spreadsheet (approved teams and district-wise tabs), read '+CTRAN.read+'; at day 1, '+fmt(CTRAN.spots.filter(r=>r[6].length).length)+' of '+fmt(CTRAN.spots.length)+' approved spots had filed a coverage figure.\n\n'""", "deck source")

rep(r"""  cdXlHead(wts,'Day-wise coverage at the approved transit spots',tr.spots.length+' spots in scope \u00b7 a blank day is one the register has not filed yet');""",
r"""  cdXlHead(wts,'Day-wise coverage at the approved transit spots',tr.spots.length+' approved spots in scope \u00b7 '+tr.spots.filter(r=>r[6].length).length+' with a day filed \u00b7 a blank day is one the register has not filed yet');""", "xls head")

bk = P.replace("index.html", "_refresh/_bak_index_before_ctran_" + time.strftime("%H%M%S") + ".html")
shutil.copy2(P, bk)

assert "\r" not in s
s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
out = io.open(P, encoding="utf-8", newline="").read()
assert out.count("\r\n") == out.count("\n")
print("OK bytes", len(out.encode("utf-8")), "CRLF", out.count("\r\n"), "backup", bk)
'''

src = template.replace('__SPOTS__', lit)
io.open(r'C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\patch_ctran_spots_1213.py', 'w', encoding='utf-8').write(src)
print('written', len(src))
