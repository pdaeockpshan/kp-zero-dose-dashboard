"""10-Dec-2026 refresh: SNID Nov-26 zero-dose recorded+covered at UC grain, the
district/UC entry-gap trigger tables, and the NID Dec-26 readiness payload.

Inputs (owner's Downloads):
  summary_SNID Nov 2026_2026-12-10_115447.xls  (district, 27 rows)
  summary_SNID Nov 2026_2026-12-10_115807.xls  (UC, 996 rows)
  NEAP (85).xls / NEAP (86).xls  -> _refresh/out/nepd_20261210.json

Writes index.html only, once, after every assert passes.
"""
import json
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DL = 'C:/Users/HD/Downloads'
P = os.path.join(REPO, 'index.html')

ns = lambda s: re.sub(r'\s+', ' ', str(s or '')).strip().upper()

v = dashpatch.Variant(P, 'index.html')
S = v.text
v.require(S.count('\n') == S.count('\r\n'), 'index.html is not pure CRLF')

# ---------------------------------------------------------------- district file
d = pd.read_html(os.path.join(DL, 'summary_SNID Nov 2026_2026-12-10_115447_files', 'sheet001.htm'))[0]
d = d[d[0].astype(str).str.strip().eq('KP')]
DMAP = {}
for _, r in d.iterrows():
    k = ns(r[2])
    v.require(k not in DMAP, 'district file lists %s twice' % k)
    DMAP[k] = (int(float(r[3])), int(float(r[4])))
v.require(len(DMAP) == 27, 'district file has %d rows, expected 27' % len(DMAP))
v.require(sum(x[0] for x in DMAP.values()) == 43484, 'district file reported total is not 43,484')
v.require(sum(x[1] for x in DMAP.values()) == 28624, 'district file covered total is not 28,624')

# ---------------------------------------------------------------- UC file
u = pd.read_html(os.path.join(DL, 'summary_SNID Nov 2026_2026-12-10_115807_files', 'sheet001.htm'))[0]
u = u[u[0].astype(str).str.strip().eq('KP')]
UMAP = {}
for _, r in u.iterrows():
    k = (ns(r[2]), ns(r[4]))
    v.require(k not in UMAP, 'UC file lists %s / %s twice' % k)
    UMAP[k] = (int(float(r[6])), int(float(r[7])))
v.require(len(UMAP) == 996, 'UC file has %d rows, expected 996' % len(UMAP))
v.require(sum(x[0] for x in UMAP.values()) == 43484, 'UC file reported total is not 43,484')
v.require(sum(x[1] for x in UMAP.values()) == 28624, 'UC file covered total is not 28,624')
v.require(all(x[1] is not None for x in UMAP.values()), 'UC file carries a blank covered cell')

# ---------------------------------------------------------------- payloads in memory
loadp = lambda name: json.loads(dashpatch.get_payload(v.text, name).replace('<\\/', '</'))

nov = loadp('NOVZD')
adv = loadp('ADV')
nepd = json.load(open(os.path.join(HERE, 'out', 'nepd_20261210.json'), encoding='utf-8'))

v.require(nov['tot'] == {'rep': 43484, 'cov': 27839, 'n': 27}, 'NOVZD total moved: %r' % nov['tot'])
v.require(adv['c'][42]['n'] == 'SNID Nov 2026' and len(adv['r'][42]) == 996,
          'ADV r[42] is not the 996-UC SNID Nov round')
v.require(nepd['src'] == 'NEAP (85).xls' and nepd['srcu'] == 'NEAP (86).xls'
          and nepd['asof'] == '2026-12-10', 'the extracted NEPD is not the 10-Dec read')

# NOVZD: reported unchanged per district, covered replaced from the 10-Dec district file
v.require(len(nov['u']) == 27, 'NOVZD has %d rows' % len(nov['u']))
seen = set()
for row in nov['u']:
    k = ns(row[1])
    v.require(k in DMAP, 'NOVZD district %r missing from the 10-Dec file' % row[1])
    rep, cov = DMAP[k]
    v.require(row[2] == rep, 'NOVZD %s reported %d, 10-Dec file says %d' % (row[1], row[2], rep))
    row[3] = cov
    seen.add(k)
v.require(len(seen) == 27, 'NOVZD districts do not all match')
v.require(sum(r[2] for r in nov['u']) == 43484 and sum(r[3] for r in nov['u']) == 28624,
          'NOVZD totals after update are wrong')
nov['src'] = ('Export Summary Coverage (summary_SNID Nov 2026_2026-12-10_115447.xls), '
              'district grain, read 2026-12-10 11:54')
nov['asof'] = '2026-12-10'
nov['tot'] = {'rep': 43484, 'cov': 28624, 'n': 27}
nov['note'] = ('reported unchanged at 43,484 in every district; covered rose from 27,839 '
               '(09-Dec read) to 28,624, three districts moving — HANGU +54, CHARSADA +320, '
               'NOWSHERA +411')

# ADV: refill r[42] from the same UC file
for a in adv['r'][42]:
    ui = a[0]
    k = (ns(adv['ds'][adv['u'][ui][0]]), ns(adv['u'][ui][2]))
    v.require(k in UMAP, 'ADV UC %r missing from the 10-Dec UC file' % (k,))
    rep, cov = UMAP[k]
    a[1] = rep
    a[2] = cov
v.require(sum(a[1] for a in adv['r'][42]) == 43484 and sum(a[2] for a in adv['r'][42]) == 28624,
          'ADV r[42] totals after refill are wrong')
adv['sm']['SNID Nov 2026'] = {'f': 'summary_SNID Nov 2026_2026-12-10_115807.xls',
                              'd': '2026-12-10', 'n': 996}
adv['asof'] = '2026-12-10'
v.require(adv['src'].count('summary_SNID Nov 2026_2026-12-09_093203.xls') == 1,
          'ADV src does not carry the 09-Dec UC filename exactly once')
adv['src'] = adv['src'].replace('summary_SNID Nov 2026_2026-12-09_093203.xls',
                                'summary_SNID Nov 2026_2026-12-10_115807.xls')

# audit copies
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
for name, obj in (('novzd', nov), ('adv', adv)):
    srcutil.write_text(os.path.join(HERE, 'out', '%s_2026-12-10.json' % name), srcutil.dumps(obj))

# ---------------------------------------------------------------- swap payloads
v.require(dashpatch.swap_payload(v, 'NOVZD', srcutil.dumps(nov)), 'NOVZD unchanged')
v.require(dashpatch.swap_payload(v, 'ADV', srcutil.dumps(adv)), 'ADV unchanged')
v.require(dashpatch.swap_payload(v, 'NEPD', srcutil.dumps(nepd)), 'NEPD unchanged')

# ---------------------------------------------------------------- prose + code
def R(old, new, n=1):
    c = v.text.count(old)
    v.require(c == n, 'fragment found %d times (want %d): %r' % (c, n, old[:90]))
    v.text = v.text.replace(old, new)

# every date that names the Nov-26 summary coverage export moves to 10-Dec; the
# digitization / ICM / MPQA / TRIG dates stay on their own reads and are not matched
SWEEP = [
    ('09-Dec-2026 UC-wise summary coverage export', '10-Dec-2026 UC-wise summary coverage export', 6),
    ('UC-wise summary coverage export of 09-Dec-2026', 'UC-wise summary coverage export of 10-Dec-2026', 6),
    ('09-Dec-2026 summary coverage export', '10-Dec-2026 summary coverage export', 16),
    ('09-Dec summary return', '10-Dec summary return', 1),
    ('09-Dec-2026 UC-wise return', '10-Dec-2026 UC-wise return', 1),
    ('UC-wise return of 09-Dec-2026', 'UC-wise return of 10-Dec-2026', 2),
    ('09-Dec UC-wise return', '10-Dec UC-wise return', 1),
    ('09-Dec-2026 return', '10-Dec-2026 return', 1),
    ('09-Dec UC return', '10-Dec UC return', 4),
    ('09-Dec return', '10-Dec return', 3),
]
for a, b, n in SWEEP:
    c = v.text.count(a)
    v.require(c == n, 'date phrase %r found %d times (want %d)' % (a, c, n))
    v.text = v.text.replace(a, b)

# the sources table lists the payload itself rather than a prose sentence
R("['Nov zero-dose covered','UC-wise summary coverage export, SNID Nov 2026','09-Dec-2026','UC'],",
  "['Nov zero-dose covered','UC-wise summary coverage export, SNID Nov 2026','10-Dec-2026','UC'],")

# ---------------------------------------------------------------- entry-gap tables (HTML)
HTML_ANCHOR = ('</div>\r\n</section>\r\n\r\n'
               '<!-- ================= PEI SYNERGY: ZERO-DOSE REGISTER ================= -->')
v.require(v.text.count(HTML_ANCHOR) == 1, 'p-adv section tail anchor not found exactly once')
CARDS = (
    '<div class="card">\r\n'
    '<div class="tblhdr"><h3 style="margin:0">Entry trigger \u2014 district-wise (SNID Nov-26)</h3>'
    '<span style="display:flex;gap:8px;align-items:center"><span class="cnt" id="cntNDD"></span>'
    '<button class="btn" id="ndDCSV"><span data-ic="download"></span>CSV</button>'
    '<button class="btn" id="ndXL"><span data-ic="download"></span>Excel</button></span></div>\r\n'
    '<div class="scroll"><table id="tNDD"></table></div>\r\n'
    '<div class="cap" id="capNDD"></div>\r\n'
    '</div>\r\n'
    '<div class="card">\r\n'
    '<div class="tblhdr"><h3 style="margin:0">Entry trigger \u2014 UC-wise (SNID Nov-26)</h3>'
    '<span style="display:flex;gap:8px;align-items:center"><span class="cnt" id="cntNDU"></span>'
    '<button class="btn" id="ndUCSV"><span data-ic="download"></span>CSV</button></span></div>\r\n'
    '<div class="scroll" style="max-height:460px"><table id="tNDU"></table></div>\r\n'
    '<div class="cap" id="capNDU"></div>\r\n'
    '</div>\r\n'
)
v.text = v.text.replace(HTML_ANCHOR, CARDS + HTML_ANCHOR)

# ---------------------------------------------------------------- entry-gap tables (JS)
JS_ANCHOR = ("el('adDCSV').onclick=()=>csvDownload('advance-districts-'+scope+'.csv',DH,Drows());\r\n"
             " ['adXL','adCSVc','adCSV','adDCSV'].forEach(id=>{const b=el(id);const i=b&&b.querySelector('[data-ic]');if(i&&!i.innerHTML)i.innerHTML=SVGI(ICO.download);});")
v.require(v.text.count(JS_ANCHOR) == 1, 'renderADV download tail anchor not found exactly once')
JS = (
    "el('adDCSV').onclick=()=>csvDownload('advance-districts-'+scope+'.csv',DH,Drows());\r\n"
    " // ---------- SNID Nov-26 entry trigger: districts / UCs with no coverage entry ----------\r\n"
    " const nci=novCampIdx();\r\n"
    " const nst=r=>r.cov==null?'Reported missing':(r.rep===0&&r.cov===0?'No entry':(r.rep>0&&r.cov===0?'Covered entered as 0':'Entered'));\r\n"
    " const nRows=((nci>=0?adRows(nci):[]).filter(r=>adVis(r)&&(!qq||(r.u+' '+r.t+' '+r.d).toLowerCase().indexOf(qq)>=0))).map(r=>({dv:r.dv,d:r.d,t:r.t,u:r.u,rep:r.rep,cov:r.cov,st:nst(r)}));\r\n"
    " const nGap=nRows.filter(r=>r.st!=='Entered');\r\n"
    " const NDg={};nRows.forEach(r=>{const g=NDg[r.d]||(NDg[r.d]={dv:r.dv,d:r.d,n:0,gap:0,no:0,cz:0,miss:0,ent:0,rep:0,cov:0});g.n++;g.rep+=r.rep;g.cov+=(r.cov||0);if(r.st==='No entry'){g.no++;g.gap++;}else if(r.st==='Covered entered as 0'){g.cz++;g.gap++;}else if(r.st==='Reported missing'){g.miss++;g.gap++;}else g.ent++;});\r\n"
    " const nD=Object.keys(NDg).map(k=>NDg[k]);nD.forEach(x=>{x.p=x.rep?x.cov/x.rep*100:null;});\r\n"
    " const nT=nD.reduce((a,x)=>(a.n+=x.n,a.gap+=x.gap,a.no+=x.no,a.cz+=x.cz,a.miss+=x.miss,a.ent+=x.ent,a.rep+=x.rep,a.cov+=x.cov,a),{n:0,gap:0,no:0,cz:0,miss:0,ent:0,rep:0,cov:0});nT.p=nT.rep?nT.cov/nT.rep*100:null;\r\n"
    " const nred=x=>x?'<b style=\"color:#b91c1c\">'+x+'</b>':'<span style=\"color:#94a3b8\">0</span>';\r\n"
    " const namb=x=>x?'<b style=\"color:#d97706\">'+x+'</b>':'<span style=\"color:#94a3b8\">0</span>';\r\n"
    " drawTable('tNDD',[{k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'},{k:'dv',l:'Division',f:x=>esc(x.dv)},{k:'n',l:'UCs',n:1,f:x=>fmt(x.n)},{k:'gap',l:'Gap UCs',n:1,f:x=>x.gap?'<b>'+x.gap+'</b>':'<span style=\"color:#94a3b8\">0</span>'},{k:'no',l:'No entry',n:1,f:x=>nred(x.no)},{k:'cz',l:'Covered = 0',n:1,f:x=>namb(x.cz)},{k:'ent',l:'Coverage entered',n:1,f:x=>fmt(x.ent)},{k:'p',l:'Covered %',n:1,f:x=>x.p==null?'\\u2013':rgN(x.p,90,80)+'%'},{k:'rep',l:'ZD reported',n:1,f:x=>fmt(x.rep)}],nD,'gap',-1,'No districts in view',{cell:{d:'<b>Total \\u2014 '+fmt(nD.length)+' district'+(nD.length===1?'':'s')+'</b>',dv:'',n:'<b>'+fmt(nT.n)+'</b>',gap:'<b>'+fmt(nT.gap)+'</b>',no:'<b>'+fmt(nT.no)+'</b>',cz:'<b>'+fmt(nT.cz)+'</b>',ent:'<b>'+fmt(nT.ent)+'</b>',p:nT.p==null?'\\u2013':'<b>'+rgN(nT.p,90,80)+'%</b>',rep:'<b>'+fmt(nT.rep)+'</b>'}});\r\n"
    " el('cntNDD').textContent=fmt(nD.length)+' districts \\u00b7 '+fmt(nGap.length)+' gap UCs';\r\n"
    " el('capNDD').textContent='Entry check on the SNID Nov-26 UC-wise summary coverage export read 10-Dec-2026. No entry = 0 children reported and 0 covered; Covered = 0 = children reported but coverage entered as zero; Gap UCs = the two together; Coverage entered = UCs with a covered figure above zero. Covered % = covered \\u00f7 reported inside the district. This card is fixed to SNID Nov-26 and follows the Division / District / Tehsil and search filters, not the campaign picker; the pinned total covers the districts in view. A 0/0 UC can be genuinely clear of zero-dose children, so confirm with the district before treating it as a miss.';\r\n"
    " const nrk=s=>s==='No entry'?0:s==='Reported missing'?1:s==='Covered entered as 0'?2:3;\r\n"
    " const nU=nGap.slice().sort((a,b)=>a.d===b.d?((nrk(a.st)-nrk(b.st))||(a.t<b.t?-1:a.t>b.t?1:0)||(a.u<b.u?-1:1)):(a.d<b.d?-1:1));\r\n"
    " drawTable('tNDU',[{k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'},{k:'t',l:'Tehsil',f:x=>esc(x.t)},{k:'u',l:'UC',f:x=>esc(x.u)},{k:'rep',l:'ZD reported',n:1,f:x=>fmt(x.rep)},{k:'cov',l:'Covered in round',n:1,f:x=>fmt(x.cov==null?0:x.cov)},{k:'st',l:'Status',f:x=>x.st==='Covered entered as 0'?'<b style=\"color:#d97706\">Covered entered as 0</b>':'<b style=\"color:#b91c1c\">'+esc(x.st)+'</b>'}],nU,'d',1,'Every UC in view carries a covered figure',{cell:{d:'<b>Total \\u2014 '+fmt(nU.length)+' UCs</b>',t:'',u:'',rep:'<b>'+fmt(sum_(nU,r=>r.rep))+'</b>',cov:'<b>0</b>',st:''}});\r\n"
    " el('cntNDU').textContent=fmt(nU.length)+' UCs \\u00b7 '+fmt(nD.filter(x=>x.gap>0).length)+' districts';\r\n"
    " el('capNDU').textContent=nU.length?('Every UC in the SNID Nov-26 return whose coverage is still zero, at the current geography scope. No entry = nothing reported and nothing covered; Covered entered as 0 = children reported, coverage recorded as zero; Reported missing would appear if the export left a covered cell blank, but this export fills it with 0. Fix the entries in IDIMS and re-export the summary.'):'No UC in view carries a zero or blank coverage figure.';\r\n"
    " const nscope='kpk'+(gseg?'-'+gseg:'');\r\n"
    " const NDH=['District','Division','UCs in return','Gap UCs','No entry (0 reported, 0 covered)','Covered entered as 0','Coverage entered','Covered %','ZD reported'];\r\n"
    " const NUH=['District','Tehsil','UC','ZD reported','Covered in round','Status'];\r\n"
    " const NDrows=()=>nD.map(x=>[x.d,x.dv,x.n,x.gap,x.no,x.cz,x.ent,x.p==null?'':Math.round(x.p*10)/10,x.rep]);\r\n"
    " const NUrows=()=>nU.map(x=>[x.d,x.t,x.u,x.rep,x.cov==null?0:x.cov,x.st]);\r\n"
    " el('ndDCSV').onclick=()=>csvDownload('zd-entry-gaps-districts-'+nscope+'.csv',NDH,NDrows());\r\n"
    " el('ndUCSV').onclick=()=>csvDownload('zd-entry-gaps-ucs-'+nscope+'.csv',NUH,NUrows());\r\n"
    " el('ndXL').onclick=()=>{const a=NDrows(),b=NUrows();\r\n"
    "  xlWrite('zd-entry-gaps-'+nscope+'.xlsx',[{sheet:'District entries',H:NDH,rows:a},{sheet:'UCs to chase',H:NUH,rows:b}],false)\r\n"
    "   .then(()=>toast('Excel downloaded: '+fmt(a.length)+' district rows and '+fmt(b.length)+' gap UCs'))\r\n"
    "   .catch(()=>{csvRaw('zd-entry-gaps-districts-'+nscope+'.csv',NDH,a);csvRaw('zd-entry-gaps-ucs-'+nscope+'.csv',NUH,b);toast('Excel library did not load, so both tables went out as CSV');});};\r\n"
    " ['adXL','adCSVc','adCSV','adDCSV','ndXL','ndDCSV','ndUCSV'].forEach(id=>{const b=el(id);const i=b&&b.querySelector('[data-ic]');if(i&&!i.innerHTML)i.innerHTML=SVGI(ICO.download);});"
)
v.text = v.text.replace(JS_ANCHOR, JS)

# ---------------------------------------------------------------- asserts
v.require(v.text.count('id="tNDD"') == 1 and v.text.count('id="tNDU"') == 1,
          'entry-trigger tables not inserted exactly once')
v.require(v.text.count("drawTable('tNDD'") == 1 and v.text.count("drawTable('tNDU'") == 1,
          'entry-trigger draws not inserted exactly once')
v.require(v.text.count('ndUCSV') >= 3, 'ndUCSV wiring incomplete')
for a, b, n in SWEEP:
    v.require(v.text.count(a) == 0, 'stale date phrase survived: %r' % a)
i, e = dashpatch.payload_span(v.text, 'NOVZD')
v.require('"cov":28624' in v.text[i:e], 'NOVZD covered total missing from the payload')
v.require('27,839 (09-Dec read) to 28,624' in v.text[i:e], 'NOVZD note not updated')
i, e = dashpatch.payload_span(v.text, 'ADV')
v.require('summary_SNID Nov 2026_2026-12-10_115807.xls' in v.text[i:e], 'ADV src not updated')
i, e = dashpatch.payload_span(v.text, 'NEPD')
v.require('"src":"NEAP (85).xls"' in v.text[i:e] and '"asof":"2026-12-10"' in v.text[i:e],
          'NEPD payload is not the 10-Dec read')
i, e = dashpatch.payload_span(v.text, 'ZDLIVE')
v.require('"asof":"09-Dec-2026"' in v.text[i:e], 'ZDLIVE date moved but no new digitization export exists')
for name in ('TRIG', 'MPQA', 'MPQAH'):
    i, e = dashpatch.payload_span(v.text, name)
    v.require('"asof":"2026-12-09"' in v.text[i:e], '%s asof moved unexpectedly' % name)
v.require(v.text.count("['ICM household clusters','IDIMS form 11, in-scope UCs','09-Dec-2026 03:39','UC \u2192 province'],") == 1,
          'ICM source row moved')

left = []
for l in v.text.split('\r\n'):
    if '09-Dec' in l:
        j = l.find('09-Dec')
        left.append(l)
v.require(len(left) == 18, '09-Dec survives on %d lines, expected 18' % len(left))
for line in left:
    v.require(any(k in line for k in ('linelist', 'digitized', 'persistent', 'ZD campaign summary',
                                      'form 11', 'ICM', 'MPQA', 'TRIG', 'hUpd', 'NOV-26-1',
                                      '09-Dec read')),
              'unclassified 09-Dec survives: %r' % line[max(0, line.find('09-Dec') - 60):line.find('09-Dec') + 60])

srcutil.write_text(P, v.text)
print('OK patch_round_1210 %d -> %d chars, %d edits' % (len(v.orig), len(v.text), len(v.changes)))
for c in v.changes:
    print('  ', c)
