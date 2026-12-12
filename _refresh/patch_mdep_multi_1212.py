import io

P = 'index.html'
CRLF = '\r\n'
with io.open(P, 'r', encoding='utf-8', newline='') as f:
    s = f.read()
assert s.count(CRLF) == s.count('\n'), 'master is not pure CRLF'


def one(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:60], s.count(old))
    s = s.replace(old, new)


# 1. markup: single select -> multi-select button
one('<span class="cnt">District</span><select id="mdpDist" aria-label="District"></select>',
    '<span class="cnt">District</span><button type="button" class="hmcbtn synmsb" id="mdpDistB" aria-label="Districts (multi-select)"><span></span>'
    '<svg width="10" height="7" viewBox="0 0 10 7" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>')

# 2. state
one("let _MDSV=null,_MDSK='',_MDDV=null;",
    "let _MDSV=null,_MDSK='',_MDDV=null;" + CRLF + "let MDPS=new Set(); // district filter, empty = every district in scope")

# 3. mdpBase
one("function mdpBase(){const dv=mdpVal('mdpDiv'),dd=mdpVal('mdpDist');" + CRLF +
    " return mdpScope().filter(o=>(!dv||o.dv===dv)&&(!dd||o.n===dd));}",
    "function mdpBase(){const dv=mdpVal('mdpDiv');" + CRLF +
    " return mdpScope().filter(o=>(!dv||o.dv===dv)&&(!MDPS.size||MDPS.has(o.n)));}")

# 4. mdpLbl
one("function mdpLbl(R){const dv=mdpVal('mdpDiv'),dd=mdpVal('mdpDist');" + CRLF +
    " if(dd)return 'district '+esc(DNAME(dd));",
    "function mdpLbl(R){const dv=mdpVal('mdpDiv');" + CRLF +
    " if(MDPS.size===1)return 'district '+esc(DNAME([...MDPS][0]));" + CRLF +
    " if(MDPS.size>1){const base=mdpScope().filter(o=>!dv||o.dv===dv).length;return MDPS.size+' of '+base+' districts selected';}")

# 5. mdpDayLbl + mdpSheetDraw share the same isolated line
one(" const dd=mdpVal('mdpDist');" + CRLF,
    " const dd=MDPS.size===1?[...MDPS][0]:'';" + CRLF, 2)

# 6. mdpChipSub
one(" const dd=mdpVal('mdpDist');if(dd)return mdpPhase(dd,d);",
    " const dd=MDPS.size===1?[...MDPS][0]:'';if(dd)return mdpPhase(dd,d);" + CRLF +
    " if(MDPS.size>1)return d<=5?'active \\u00b7 selected':d<=8?'catch-up \\u00b7 selected':'extended';")

# 7. map filter flag
one("const filterOn=!!(mdpVal('mdpDiv')||mdpVal('mdpDist'));",
    "const filterOn=!!(mdpVal('mdpDiv')||MDPS.size);")

# 8. owner clear-scope label
one("const dv=mdpVal('mdpDiv'),dd=mdpVal('mdpDist'),scope=dd?(DNAME(dd)||dd):(dv?('division '+dv):'KP');",
    "const dv=mdpVal('mdpDiv'),dd=MDPS.size===1?[...MDPS][0]:'',scope=dd?(DNAME(dd)||dd):(MDPS.size>1?(MDPS.size+' selected districts'):(dv?('division '+dv):'KP'));")

# 9. workbook scope label
one(" const dv=mdpVal('mdpDiv'),dd=mdpVal('mdpDist');" + CRLF +
    " if(dd)return 'district '+DNAME(dd);",
    " const dv=mdpVal('mdpDiv'),dd=MDPS.size===1?[...MDPS][0]:'';" + CRLF +
    " if(dd)return 'district '+DNAME(dd);" + CRLF +
    " if(MDPS.size>1)return MDPS.size+' selected districts';")

# 10. replace mdpFillScope wholesale and add mdpDistBtn
i = s.index("function mdpFillScope(){")
j = s.index("function mdpChipSub", i)
new_scope = CRLF.join([
    "function mdpFillScope(){",
    " const dv=el('mdpDiv'),fd=el('mdpFDist');if(!dv)return;",
    " const cur=dv.value,S=mdpScope();",
    " const dvs=[...new Set(S.map(o=>o.dv))].sort();",
    " dv.innerHTML='<option value=\"\">All divisions</option>'+dvs.map(x=>'<option value=\"'+esc(x)+'\">'+esc(x)+'</option>').join('');",
    " dv.value=dvs.indexOf(cur)>=0?cur:'';",
    " const allow=new Set(S.filter(o=>!dv.value||o.dv===dv.value).map(o=>o.n));",
    " MDPS=new Set([...MDPS].filter(n=>allow.has(n)));",
    " mdpDistBtn();",
    " if(fd){",
    "  const keep=fd.value,g={};S.forEach(o=>{(g[o.dv]=g[o.dv]||[]).push(o.n);});",
    "  fd.innerHTML=Object.keys(g).sort().map(k=>'<optgroup label=\"'+esc(k)+'\">'",
    "   +g[k].map(n=>'<option value=\"'+esc(n)+'\">'+esc(DNAME(n))+'</option>').join('')+'</optgroup>').join('');",
    "  fd.value=S.some(o=>o.n===keep)?keep:(S[0]?S[0].n:'');",
    " }",
    "}",
    "function mdpDistBtn(){",
    " const b=el('mdpDistB');if(!b)return;",
    " const dv=mdpVal('mdpDiv'),base=mdpScope().filter(o=>!dv||o.dv===dv);",
    " b.firstChild.textContent=!MDPS.size?('All districts ('+base.length+')'):MDPS.size===1?DNAME([...MDPS][0]):MDPS.size+' of '+base.length+' districts';",
    " b.title=!MDPS.size?'Filter by district \\u2014 pick one or many':('Selected: '+[...MDPS].map(n=>DNAME(n)).join('; '));",
    "}",
    ""])
s = s[:i] + new_scope + s[j:]

# 11. bind the button instead of the old select
one(" on('mdpDist','onchange',()=>{renderMDEP();renderMDPBar();});",
    " {const bd=el('mdpDistB');if(bd)bd.onclick=e=>{e.stopPropagation();" + CRLF +
    "  const dv=mdpVal('mdpDiv'),items=mdpScope().filter(o=>!dv||o.dv===dv).map(o=>({v:o.n,l:DNAME(o.n),g:o.dv}));" + CRLF +
    "  if(!items.length){toast('No district sits under this division');return;}" + CRLF +
    "  const all=new Set(items.map(x=>x.v));" + CRLF +
    "  window.msOpen(bd,{title:'Districts',items,sel:MDPS.size?MDPS:all,onApply:s=>{" + CRLF +
    "   MDPS=s.length===items.length?new Set():new Set(s);" + CRLF +
    "   mdpDistBtn();renderMDEP();renderMDPBar();" + CRLF +
    "  }});};}")

# 12. scope slug for the two board downloads
one("function mdpPlain(R){",
    "function mdpScopeSlug(){" + CRLF +
    " const dv=mdpVal('mdpDiv');" + CRLF +
    " const ds=!MDPS.size?'All_districts':MDPS.size===1?String(DNAME([...MDPS][0])).replace(/[^A-Za-z0-9]+/g,'_'):MDPS.size+'_districts';" + CRLF +
    " return (dv?dv.replace(/[^A-Za-z0-9]+/g,'_')+'_':'')+ds;" + CRLF +
    "}" + CRLF +
    "function mdpPlain(R){")
one("'_morning_deployment_'+(MDD?('day'+MDD):'all')+'.csv'",
    "'_morning_deployment_'+mdpScopeSlug()+'_'+(MDD?('day'+MDD):'all')+'.csv'")
one("'_morning_deployment_'+(MDD?'day'+MDD:'all')+'.xlsx'",
    "'_morning_deployment_'+mdpScopeSlug()+'_'+(MDD?'day'+MDD:'all')+'.xlsx'")

assert "mdpVal('mdpDist')" not in s, 'single-district reads remain'
assert "el('mdpDist')" not in s, 'old select element still read'
assert s.count(CRLF) == s.count('\n'), 'CRLF broken'
with io.open(P, 'w', encoding='utf-8', newline='') as f:
    f.write(s)
print('patched', len(s), 'chars', s.count(CRLF), 'crlf')
