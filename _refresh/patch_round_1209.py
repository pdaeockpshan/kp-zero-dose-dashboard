"""09-Dec-2026 refresh, stage 1: zero-dose recorded+covered at UC grain, digitization,
MPQA/MPQAH, and every prose claim that said the Nov covered figure sat at district
grain / was a dash / was awaited.

Inputs (owner's Downloads):
  summary_SNID Nov 2026_2026-12-09_093156.xls  (district, 27 rows)
  summary_SNID Nov 2026_2026-12-09_093203.xls  (UC, 996 rows)
  ZD_Campaign_Summary_2026-12-09.xlsx / (1).xlsx (9 districts, 421 UCs)
  _refresh/out/mpqa.json, _refresh/out/mpqah.json

Writes index.html only, once, after every assert passes.
"""
import io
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
d = pd.read_html(os.path.join(DL, 'summary_SNID Nov 2026_2026-12-09_093156_files', 'sheet001.htm'))[0]
d = d[d[0].astype(str).str.strip().eq('KP')]
DMAP = {}
for _, r in d.iterrows():
    k = ns(r[2])
    v.require(k not in DMAP, 'district file lists %s twice' % k)
    DMAP[k] = (int(float(r[3])), int(float(r[4])))
v.require(len(DMAP) == 27, 'district file has %d rows, expected 27' % len(DMAP))

# ---------------------------------------------------------------- UC file
u = pd.read_html(os.path.join(DL, 'summary_SNID Nov 2026_2026-12-09_093203_files', 'sheet001.htm'))[0]
u = u[u[0].astype(str).str.strip().eq('KP')]
UMAP = {}
for _, r in u.iterrows():
    k = (ns(r[2]), ns(r[4]))
    v.require(k not in UMAP, 'UC file lists %s / %s twice' % k)
    UMAP[k] = (int(float(r[6])), int(float(r[7])))
v.require(len(UMAP) == 996, 'UC file has %d rows, expected 996' % len(UMAP))
v.require(sum(x[0] for x in UMAP.values()) == 43484, 'UC file reported total is not 43,484')
v.require(sum(x[1] for x in UMAP.values()) == 27839, 'UC file covered total is not 27,839')

# ---------------------------------------------------------------- ZD workbook
zd = pd.read_excel(os.path.join(DL, 'ZD_Campaign_Summary_2026-12-09 (1).xlsx'), header=None)
zd = zd[zd[1].astype(str).str.strip().eq('SNID Nov 2026')]
Z = {c: int(pd.to_numeric(zd[c], errors='coerce').fillna(0).sum()) for c in (8, 11, 13, 15, 16, 18)}
v.require(len(zd) == 421, 'ZD workbook has %d UC rows, expected 421' % len(zd))
v.require(Z[8] == 26478, 'ZD rep %d != 26,478' % Z[8])
v.require(Z[11] == 22644, 'ZD digitized %d != 22,644' % Z[11])
v.require(Z[13] == 1427, 'ZD persistent %d != 1,427' % Z[13])
v.require(Z[15] == 270, 'ZD persistent covered %d != 270' % Z[15])
v.require(Z[16] == 24071, 'ZD digitized+persistent %d != 24,071' % Z[16])
v.require(Z[18] == 10528, 'ZD covered %d != 10,528' % Z[18])
v.require(sum(1 for _, r in zd.iterrows() if float(r[11] or 0) > 0) == 376, 'ZD UCs with entries != 376')

# ---------------------------------------------------------------- payloads in memory
loadp = lambda name: json.loads(dashpatch.get_payload(v.text, name).replace('<\\/', '</'))

zdl = loadp('ZDLIVE')
nov = loadp('NOVZD')
adv = loadp('ADV')
v.require(nov['tot'] == {'rep': 43484, 'cov': 27499, 'n': 27}, 'NOVZD total moved: %r' % nov['tot'])
v.require(adv['c'][42]['n'] == 'SNID Nov 2026' and len(adv['r'][42]) == 996,
          'ADV r[42] is not the 996-UC SNID Nov round')

# NOVZD: rep unchanged per district, cov replaced from the 09-Dec district file
v.require(len(nov['u']) == 27, 'NOVZD has %d rows' % len(nov['u']))
seen = set()
for row in nov['u']:
    k = ns(row[1])
    v.require(k in DMAP, 'NOVZD district %r missing from the 09-Dec file' % row[1])
    rep, cov = DMAP[k]
    v.require(row[2] == rep, 'NOVZD %s reported %d, 09-Dec file says %d' % (row[1], row[2], rep))
    row[3] = cov
    seen.add(k)
v.require(len(seen) == 27, 'NOVZD districts do not all match')
v.require(sum(r[2] for r in nov['u']) == 43484 and sum(r[3] for r in nov['u']) == 27839,
          'NOVZD totals after update are wrong')
nov['src'] = ('Export Summary Coverage (summary_SNID Nov 2026_2026-12-09_093156.xls), '
              'district grain, read 2026-12-09 09:33')
nov['asof'] = '2026-12-09'
nov['tot'] = {'rep': 43484, 'cov': 27839, 'n': 27}
nov['note'] = ('reported unchanged at 43,484 in every district; covered rose from 27,499 '
               '(08-Dec read) to 27,839, three districts moving — HANGU +339, KOHAT +2, '
               'BAJOUR -1')

# ADV: refill r[42] covered from the same UC file
for a in adv['r'][42]:
    ui = a[0]
    k = (ns(adv['ds'][adv['u'][ui][0]]), ns(adv['u'][ui][2]))
    v.require(k in UMAP, 'ADV UC %r missing from the 09-Dec UC file' % (k,))
    rep, cov = UMAP[k]
    a[1] = rep
    a[2] = cov
v.require(sum(a[1] for a in adv['r'][42]) == 43484 and sum(a[2] for a in adv['r'][42]) == 27839,
          'ADV r[42] totals after refill are wrong')
adv['sm']['SNID Nov 2026'] = {'f': 'summary_SNID Nov 2026_2026-12-09_093203.xls',
                              'd': '2026-12-09', 'n': 996}
adv['asof'] = '2026-12-09'
v.require(adv['src'].count('summary_SNID Nov 2026_2026-11-06_084725.xls') == 1,
          'ADV src does not carry the 06-Nov UC filename exactly once')
adv['src'] = adv['src'].replace('summary_SNID Nov 2026_2026-11-06_084725.xls',
                                'summary_SNID Nov 2026_2026-12-09_093203.xls')

zdl_new = {
    'camp': 'SNID Nov 2026',
    'asof': '09-Dec-2026',
    'src': ('IDIMS ZD campaign summary export of 09-Dec-2026 (421 UCs in 9 districts, '
            'generated 09:41); aggregates only, no child rows'),
    'rep': 26478, 'll': 22644, 'cov': 10528, 'pers': 1427, 'perscov': 270, 'nuc': 376,
}
v.require(zdl['rep'] == zdl_new['rep'] and zdl['ll'] == zdl_new['ll'] and zdl['pers'] == zdl_new['pers'],
          'ZDLIVE denominators moved; prose assumptions broken')

# audit copies
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
for name, obj in (('zdlive', zdl_new), ('novzd', nov), ('adv', adv)):
    srcutil.write_text(os.path.join(HERE, 'out', '%s_2026-12-09.json' % name), srcutil.dumps(obj))

# ---------------------------------------------------------------- swap payloads
v.require(dashpatch.swap_payload(v, 'ZDLIVE', srcutil.dumps(zdl_new)), 'ZDLIVE unchanged')
v.require(dashpatch.swap_payload(v, 'NOVZD', srcutil.dumps(nov)), 'NOVZD unchanged')
v.require(dashpatch.swap_payload(v, 'ADV', srcutil.dumps(adv)), 'ADV unchanged')
for name, f in (('MPQA', 'mpqa.json'), ('MPQAH', 'mpqah.json')):
    obj = json.loads(io.open(os.path.join(HERE, 'out', f), encoding='utf-8').read())
    v.require(dashpatch.swap_payload(v, name, srcutil.dumps(obj)), '%s unchanged' % name)

# ---------------------------------------------------------------- prose + code
def R(old, new, n=1):
    c = v.text.count(old)
    v.require(c == n, 'fragment found %d times (want %d): %r' % (c, n, old[:90]))
    v.text = v.text.replace(old, new)

# 1313 / 1316 / 1320 summary header and KPI labels
R('<span class="cnt">NID Apr-26 · SNID May-26 · SNID Sept-26 · SNID Nov-26 recorded · '
  'Nov covered = 08-Dec district close-out · coverage % = covered ÷ reported</span>',
  '<span class="cnt">NID Apr-26 · SNID May-26 · SNID Sept-26 · SNID Nov-26 · recorded and '
  'covered at UC grain (09-Dec summary return) · coverage % = covered ÷ reported</span>')
R('<div class="kl">ZD covered · Sept-26 (last UC-grain)</div>',
  '<div class="kl">ZD covered · Sept-26 (37 districts)</div>')
R('<div class="kl">ZD covered · SNID Nov-26 (district close-out)</div>',
  '<div class="kl">ZD covered · SNID Nov-26 (UC grain)</div>')

# 1375 summary table caption
R('Coverage % is SNID Sept-26, the latest campaign with a province-wide covered figure; '
  'the Nov column is the SNID Nov-26 UC-wise recorded return, whose province-wide covered '
  'figure is awaited (the 9-district IDIMS return carries 9,248 covered).',
  'Coverage % is SNID Sept-26, the latest campaign with a province-wide covered figure; '
  'the Nov column carries the SNID Nov-26 UC-wise recorded return and its own covered figure '
  'from the 09-Dec-2026 summary coverage export (self-reported for the round, not yet '
  'confirmed by a later round; the 9-district IDIMS return separately carries 9,248 covered).')

# 1623 advance-report hint
R('SNID Nov 2026 has no advance report yet: its recorded figure comes from that round’s own '
  'UC-wise summary coverage export of 06-Nov-2026, and its covered figure is the 08-Dec-2026 '
  'district close-out — a district grain, shown in the district summary below and never '
  'divided by the UC return.',
  'SNID Nov 2026 has no advance report yet: its recorded and covered figures both come from '
  'that round’s own UC-wise summary coverage export of 09-Dec-2026, at UC grain, '
  'self-reported for the round and not yet confirmed by a later round.')

# renderZIns
R("// SNID Nov-26: the closed round's own UC-wise return at UC grain; the 08-Dec district "
  "close-out carries its covered figure, kept separate.",
  "// SNID Nov-26: the closed round's own UC-wise return, recorded and covered at UC grain "
  "from the 09-Dec-2026 summary coverage export (self-reported).")
R("+'.</b> '+(nvZ?('The 08-Dec-2026 district close-out reports '+fmt(nvZ.cov)+' covered of '"
  "+fmt(nvZ.rep)+' recorded ('+pc(nvZ.p)+') across '+fmt(nvZ.dists)+' districts — a district "
  "grain, so it is not divided by this UC return; '):'Its covered figure is the 08-Dec-2026 "
  "district close-out, hidden while a tehsil, UC or search filter is on; ')+'Sept stays the "
  "last round measured at UC grain.'+nvCmp+nvTop);}",
  "+'.</b> '+(nvZ&&nvZ.cov!=null?('Its covered return is in: '+fmt(nvZ.cov)+' of '+fmt(nvZ.rep)+"
  "' recorded ('+pc(nvZ.p)+') across '+fmt(nvZ.dists)+' districts, from the 09-Dec-2026 "
  "UC-wise summary coverage export — self-reported for the round, not yet confirmed by a "
  "later round; '):'Its covered figure is not available for this selection; ')+nvCmp+nvTop);}")
R('<b>SNID Nov-26 did not cover this selection.</b> The round ran in 27 districts, so these '
  'trends stop at SNID Sept; its covered figure is the 08-Dec-2026 district close-out and is '
  'not read at UC grain.',
  '<b>SNID Nov-26 did not cover this selection.</b> The round ran in 27 districts, so these '
  'trends stop at SNID Sept; its recorded and covered figures are read at UC grain from the '
  '09-Dec-2026 summary coverage export.')

# ZV was never declared; ZVD is the district map that now carries covered
R(' const NVD={}; NRW.forEach(x=>{const k=nkD(x.d);NVD[k]=(NVD[k]||0)+(x.rN||0);});',
  ' const NVD={}; NRW.forEach(x=>{const k=nkD(x.d);NVD[k]=(NVD[k]||0)+(x.rN||0);});\r\n'
  "  const ZVD=(typeof novzdD==='function')?novzdD():null;")
R("(L.key==='d'&&ZV&&ZV[nkD", "(L.key==='d'&&ZVD&&ZVD[nkD")
R('ZV[nkD(x.k)]', 'ZVD[nkD(x.k)]', 4)
R(', 08-Dec close-out)', ', 09-Dec return)')
R("' · Nov covered figure not in the close-out'", "' · Nov covered figure not in the return'")

# capZP
R("' <b>Nov reported</b> is the round’s own UC-wise return, read 06-Nov-2026'+(nfT!=null&&nfFull?"
  "', while the 08-Dec district close-out reads '+fmt(nfC)+' covered of '+fmt(nfT)+' recorded "
  "('+pc(nfP)+') across 27 districts':'')+'. That covered figure is a district grain and is "
  "never divided by the UC return; its validation return of 07-Dec-2026 is in; its "
  "digitization return of 01-Dec-2026 is in for the 9 comparison-report districts.'",
  "' <b>Nov reported and covered</b> come from the round’s own UC-wise summary coverage export "
  "of 09-Dec-2026'+(nfT!=null&&nfFull?(' — '+fmt(nfC)+' covered of '+fmt(nfT)+' recorded "
  "('+pc(nfP)+') across 27 districts'):'')+', self-reported for the round and not yet "
  "confirmed by a later round; its validation return of 07-Dec-2026 is in; its digitization "
  "return of 01-Dec-2026 is in for the 9 comparison-report districts.'")

# summary KPI sub-lines
R("el('s1bs').textContent=`of ${fmt(z['rc'+LCP])} reported in ${CAMP[LCP]} UCs with coverage "
  "data · Sept-26 is the last UC-grain measured round, its own covered export not yet "
  "confirmed by a later round`;",
  "el('s1bs').textContent=`of ${fmt(z['rc'+LCP])} reported in ${CAMP[LCP]} UCs with coverage "
  "data · SNID Nov-26 covered is ${nvz&&nvz.cov!=null?pc(nvz.p)+' at UC grain (09-Dec-2026 "
  "return)':'awaited'}`;")
R("el('s1fs').textContent=nvz?((nvz.cov!=null)?('of '+fmt(nvz.rep)+' recorded · '+pc(nvz.p)+"
  "' · '+nvz.dists+' districts, 08-Dec close-out'):'no covered figure in the close-out'):"
  "'district close-out hidden while a tehsil, UC or search filter is on';",
  "el('s1fs').textContent=nvz?((nvz.cov!=null)?('of '+fmt(nvz.rep)+' recorded · '+pc(nvz.p)+"
  "' · '+nvz.dists+' districts, 09-Dec UC return'):'no covered figure in the return'):"
  "'covered return hidden while a tehsil, UC or search filter is on';")

# chart 1: the Nov covered bar is back, at UC grain
R('// chart 1: reported, covered, validated by campaign (SNID Nov-26 recorded at UC grain; '
  'its covered figure is a 08-Dec district close-out, kept off this axis)',
  '// chart 1: reported, covered, validated by campaign (SNID Nov-26 recorded and covered at '
  'UC grain from the 09-Dec-2026 summary coverage export)')
R("+(nvz&&nvz.cov!=null?' · Nov-26 covered '+fmt(nvz.cov)+' of '+fmt(nvz.rep)+' "
  "('+pc(nvz.p)+') is the '+nvz.dists+'-district close-out, kept off this UC-grain axis':"
  "' · Nov-26 covered figure awaited')",
  "+(nvz&&nvz.cov!=null?' · Nov-26 covered '+fmt(nvz.cov)+' of '+fmt(nvz.rep)+' "
  "('+pc(nvz.p)+'), UC grain, 09-Dec return':' · Nov-26 covered figure awaited')")
R("{name:'ZD covered',color:'#5eead4',data:CPS.map(cp=>z['nc'+cp]?z['c'+cp]:null)"
  ".concat(nv1.rep?[null]:[])",
  "{name:'ZD covered',color:'#5eead4',data:CPS.map(cp=>z['nc'+cp]?z['c'+cp]:null)"
  ".concat(nv1.rep?[nvz&&nvz.cov!=null?nvz.cov:null]:[])")
R("'SNID Nov-26 recorded '+fmt(nv1.rep)+' zero-dose children in '+fmt(nv1.n)+' UCs; '+(nvz&&"
  "nvz.cov!=null?('the 08-Dec-2026 district close-out reports '+fmt(nvz.cov)+' covered of '"
  "+fmt(nvz.rep)+' recorded ('+pc(nvz.p)+') across '+fmt(nvz.dists)+' districts, a district "
  "grain so the covered bar stays off this chart; '):'its covered figure is the post-campaign "
  "return awaited; ')",
  "'SNID Nov-26 recorded '+fmt(nv1.rep)+' zero-dose children in '+fmt(nv1.n)+' UCs; '+(nvz&&"
  "nvz.cov!=null?('its own return reports '+fmt(nvz.cov)+' covered of '+fmt(nvz.rep)+' "
  "recorded ('+pc(nvz.p)+') across '+fmt(nvz.dists)+' districts at UC grain, self-reported for "
  "the round; '):'its covered figure is awaited; ')")
R("+(nvZ?`The 08-Dec-2026 district close-out reports ${fmt(nvZ.cov)} covered of ${fmt(nvZ.rep)} "
  "recorded (${pc(nvZ.p)}) across ${fmt(nvZ.dists)} districts — a district grain, never divided "
  "by the UC return.`:`Its covered figure is the 08-Dec district close-out, hidden while a "
  "tehsil, UC or search filter is on.`));",
  "+(nvZ&&nvZ.cov!=null?`Its covered return is in: ${fmt(nvZ.cov)} of ${fmt(nvZ.rep)} recorded "
  "(${pc(nvZ.p)}) across ${fmt(nvZ.dists)} districts at UC grain — self-reported for the round, "
  "not yet confirmed by a later round.`:`Its covered figure has not loaded for this "
  "selection.`));")

# home questions
R("the zero-dose covered figure is the 08-Dec district close-out'+(NZd?(' ('+fmt(NZd.cov)+' of '"
  "+fmt(NZd.rep)+' recorded, '+pc(NZd.p)+', '+NZd.dists+' districts) at district grain'):"
  "' and is not read at UC grain')+', and the SNID Nov-26 validation return of 07-Dec-2026 is "
  "in':'LQAS and the SNID Nov-26 validation return of 07-Dec-2026 are in; coverage is the "
  "08-Dec district close-out at district grain';",
  "the zero-dose covered figure is its own UC-wise return'+(NZd?(' ('+fmt(NZd.cov)+' of '"
  "+fmt(NZd.rep)+' recorded, '+pc(NZd.p)+', '+NZd.dists+' districts, 09-Dec return, "
  "self-reported)'):'')+', and the SNID Nov-26 validation return of 07-Dec-2026 is in':'LQAS "
  "and the SNID Nov-26 validation return of 07-Dec-2026 are in; recorded and covered come "
  "from the 09-Dec-2026 UC-wise summary coverage export, self-reported';")
R("el('hQ1b').innerHTML=(NVopen&&NVrep)", "el('hQ1b').innerHTML=(NVrep)")
R('and its covered figure is the 08-Dec district close-out${NVs?',
  'and its covered figure is its own 09-Dec-2026 UC-wise return${NVs?')
R('LQAS and validation in; covered awaited',
  'LQAS and validation in; covered in the 09-Dec UC return')
R(' · SNID Nov-26 is not yet in this check; its zero-dose covered return is awaited',
  '; SNID Nov-26 is not yet in this check, and its covered return is read at UC grain from the '
  '09-Dec-2026 summary coverage export')

# zero-dose hub strip
R("nz?('of '+fmt(nz.rep)+' recorded · '+pc(nz.p)+' · '+nz.dists+' districts, 08-Dec close-out'):"
  "'post-campaign UC-grain return awaited'",
  "nz?('of '+fmt(nz.rep)+' recorded · '+pc(nz.p)+' · '+nz.dists+' districts, 09-Dec UC return'):"
  "'post-campaign return awaited'")
R("'recorded − covered in the district close-out':'follows the coverage return'",
  "'recorded − covered in the UC return':'follows the coverage return'")
R('SNID Nov-26 recorded zero dose is the round’s own UC-wise return, at UC grain. Its covered '
  'figure is the 08-Dec-2026 district close-out, kept apart from that return; its IDIMS '
  'digitization return of 01-Dec-2026 is in for the 9 comparison-report districts; LQAS and '
  'the SNID Nov-26 validation return of 07-Dec-2026 are in; SNID Sept-26 remains the last '
  'round measured at UC grain for covered figures.',
  'SNID Nov-26 recorded and covered zero dose are the round’s own UC-wise return at UC grain, '
  'from the 09-Dec-2026 summary coverage export (self-reported for the round, not yet '
  'confirmed by a later round); its IDIMS digitization return of 01-Dec-2026 is in for the 9 '
  'comparison-report districts; LQAS and the SNID Nov-26 validation return of 07-Dec-2026 '
  'are in.')

# kpi card + audit deck prose
R("covered of ${fmt(nz.rep)} recorded · ${esc(novLabel())} · ${nz.dists} districts, "
  "08-Dec close-out", "covered of ${fmt(nz.rep)} recorded · ${esc(novLabel())} · "
  "${nz.dists} districts, 09-Dec UC return")
R("'the 08-Dec district close-out reports '+n0(D.nZcov)+' covered of '+n0(D.nZrep)+' recorded "
  "('+p1(D.nZcovPct)+') across '+n0(D.nZdist)+' districts, a district grain; '",
  "'its own UC-wise return reports '+n0(D.nZcov)+' covered of '+n0(D.nZrep)+' recorded "
  "('+p1(D.nZcovPct)+') across '+n0(D.nZdist)+' districts at UC grain, self-reported; '")
R("', and the 08-Dec district close-out reports '+p1(D.nZcovPct)+' covered ('+n0(D.nZcov)+' of '"
  "+n0(D.nZrep)+' recorded)'",
  "', and its own UC-wise return reports '+p1(D.nZcovPct)+' covered ('+n0(D.nZcov)+' of '"
  "+n0(D.nZrep)+' recorded)'")
R("'. Sept-26, the last round measured at UC grain, covered '+p1(D.covPct)+' of '+n0(D.rep)+"
  "' reported.'", "'. Sept-26 covered '+p1(D.covPct)+' of '+n0(D.rep)+' reported.'")
R("'; zero-dose covered '+p1(D.nZcovPct)+' of '+n0(D.nZrep)+' recorded at district grain'",
  "'; zero-dose covered '+p1(D.nZcovPct)+' of '+n0(D.nZrep)+' recorded at UC grain'")
R("D.nZcov!=null?('of '+n0(D.nZrep)+' recorded · district close-out')",
  "D.nZcov!=null?('of '+n0(D.nZrep)+' recorded · UC return')")
R("', '+p1(D.nZcovPct)+' covered in the district close-out ('+n0(D.nZcov)+' of '+n0(D.nZrep)+"
  "' recorded)'", "', '+p1(D.nZcovPct)+' covered in its own UC return ('+n0(D.nZcov)+' of "
  "+n0(D.nZrep)+' recorded)'")
R("'SNID Nov-26 has no UC-grain covered figure: it is read on the '+n0(D.nTg)+' UC target, its "
  "LQAS and still-missed returns'+(D.nZcov!=null?(', and the 08-Dec district close-out "
  "('+p1(D.nZcovPct)+' of '+n0(D.nZrep)+' recorded) at district grain'):'')",
  "'SNID Nov-26 recorded and covered figures are its own UC-wise return, read on the '+n0(D.nTg)+"
  "' UC target alongside its LQAS and still-missed returns'+(D.nZcov!=null?(', with "
  "+p1(D.nZcovPct)+' of '+n0(D.nZrep)+' recorded covered at UC grain, self-reported for the "
  "round'):'')")
R("' The 08-Dec district close-out reports '+N(nzd.cov)+' covered of '+N(nzd.rep)+' recorded "
  "('+P1(nzd.p)+').'", "' Its own UC-wise return reports '+N(nzd.cov)+' covered of '+N(nzd.rep)+"
  "' recorded ('+P1(nzd.p)+').'")
R("' The 08-Dec district close-out reports '+N(nzd.cov)+' covered of '+N(nzd.rep)+' zero-dose "
  "children recorded ('+P1(nzd.p)+').'",
  "' Its own UC-wise return reports '+N(nzd.cov)+' covered of '+N(nzd.rep)+' zero-dose "
  "children recorded ('+P1(nzd.p)+').'")

# the 15-slide audit deck
R("'The 08-Dec district close-out reports '+(NZ?(n0(NZ.cov)+' covered of '+n0(NZ.rep)+' "
  "recorded ('+p1(NZ.p)+') across '+NZ.dists+' districts'):'no covered figure')+', a district "
  "grain; separately,", "'Its own UC-wise return reports '+(NZ?(n0(NZ.cov)+' covered of "
  "+n0(NZ.rep)+' recorded ('+p1(NZ.p)+') across '+NZ.dists+' districts at UC grain, "
  "self-reported'):'no covered figure')+'; separately,")
R("z?('the 08-Dec district close-out shows '+n0(z.cov)+' covered, '):''",
  "z?('its own UC-wise return shows '+n0(z.cov)+' covered, '):''")
R("['Nov zero-dose covered','ZERO DOSE - SNID Nov 2026.xlsx, district close-out','07-Dec-2026',"
  "'District'],", "['Nov zero-dose covered','UC-wise summary coverage export, SNID Nov 2026',"
  "'09-Dec-2026','UC'],")
R("['Zero-dose linelist (live)','IDIMS ZD linelist exports, complete + persistent (08-Dec-2026); "
  "aggregates only','08-Dec-2026','child → district'],",
  "['Zero-dose linelist (live)','IDIMS ZD campaign summary export, 421 UCs in 9 districts "
  "(09-Dec-2026); aggregates only','09-Dec-2026','child → district'],")

# zero-dose register tooltips
R("covered \\u00f7 recorded, over the rounds that report a covered figure; SNID Nov 2026 sits in "
  "the recorded column but not in this share; its covered figure is the 08-Dec district "
  "close-out, a separate grain",
  "covered \\u00f7 recorded, over the rounds that report a covered figure; SNID Nov 2026 "
  "reports covered at UC grain from the 09-Dec-2026 summary coverage export, self-reported for "
  "the round", 2)
R("['Recorded / covered','IDIMS advance reports 2022 to SNID Sept 2026 (export '+ADV.asof+'), "
  "plus SNID Nov 2026 from its own UC-wise summary coverage export of 06-Nov-2026. Covered "
  "means vaccinated during the same round; it is a dash for SNID Nov 2026 at UC grain until a "
  "round follows; the 08-Dec district close-out carries its covered figure separately, and the "
  "covered share uses only the rounds that report covered.']",
  "['Recorded / covered','IDIMS advance reports 2022 to SNID Sept 2026 (export '+ADV.asof+'), "
  "plus SNID Nov 2026 from its own UC-wise summary coverage export of 09-Dec-2026, recorded and "
  "covered at UC grain (self-reported for the round, not yet confirmed by a later round). "
  "Covered means vaccinated during the same round, and the covered share uses only the rounds "
  "that report covered.']")
R("SNID Nov 2026 has no advance report yet: its recorded count is that round\\u2019s own UC-wise "
  "summary coverage export of 06-Nov-2026, and covered stays a dash at UC grain until a round "
  "follows; its covered figure is the 08-Dec district close-out, a separate grain, so its "
  "children are not counted as uncovered in any UC share.",
  "SNID Nov 2026 has no advance report yet: its recorded and covered counts come from that "
  "round\\u2019s own UC-wise summary coverage export of 09-Dec-2026, at UC grain, self-reported for "
  "the round and not yet confirmed by a later round.")
R("'Recorded only: the UC-wise summary coverage export for '+camp+' of '+ADV.sm[camp].d+'; its "
  "UC covered column is a dash until a round follows, while the 08-Dec-2026 district close-out "
  "carries its covered figure at district grain.'",
  "'Recorded and covered: the UC-wise summary coverage export for '+camp+' of "
  "'+ADV.sm[camp].d+', self-reported for the round and not yet confirmed by a later round.'")
R("'UC-wise summary coverage export for this round ('+ADV.sm[camp].d+'): the recorded count at "
  "UC grain, because that export\\u2019s covered column is the next-round figure and no round "
  "has followed; the 08-Dec-2026 district close-out carries its covered figure at district "
  "grain.'",
  "'UC-wise summary coverage export for this round ('+ADV.sm[camp].d+'): recorded and covered "
  "at UC grain, self-reported for the round and not yet confirmed by a later round.'")

# campaign-picker notes and the side-by-side panel
R('with SNID Nov-26 recorded only at UC grain and its covered figure from the 08-Dec district '
  'close-out.', 'with SNID Nov-26 recorded and covered at UC grain from the 09-Dec-2026 summary '
  'coverage export.')
R('its UC-grain covered figure is the post-campaign return still awaited, while the 08-Dec '
  'district close-out carries a district-grain covered figure;',
  'its UC-grain covered figure is in from the 09-Dec-2026 summary coverage export;')
R("'SNID Nov-26 carries its own recorded zero-dose return only: the province-wide UC-grain "
  "covered figure is still awaited and the 08-Dec district close-out carries a district-grain "
  "covered figure, the digitization return of 01-Dec-2026 is in for the 9 comparison-report "
  "districts, and the SNID Nov-26 validation return of 07-Dec-2026 is in. '",
  "'SNID Nov-26 carries its own recorded and covered zero-dose return at UC grain (09-Dec-2026 "
  "summary coverage export), the digitization return of 01-Dec-2026 is in for the 9 "
  "comparison-report districts, and the SNID Nov-26 validation return of 07-Dec-2026 is in. '")
R("'SNID Nov-26 carries recorded zero dose, LQAS and a 9-district digitization return: its "
  "covered figure is the 08-Dec district close-out at district grain, with the UC-grain return "
  "still awaited; its SNID Nov-26 validation return of 07-Dec-2026 is in. '",
  "'SNID Nov-26 carries recorded zero dose, LQAS and a 9-district digitization return: its "
  "covered figure is in at UC grain from the 09-Dec-2026 summary coverage export; its SNID "
  "Nov-26 validation return of 07-Dec-2026 is in. '")

# renderADV: the round is now an ordinary covered round
R(" const nvz=(novOnly&&!qq&&typeof novzdAgg==='function')?novzdAgg():null;",
  " const nvz=null; // SNID Nov-26 carries its own UC-grain recorded and covered rows now")
R("SNID Nov 2026 is recorded at UC grain: its count comes from that round\\u2019s own UC-wise "
  "summary coverage export of 06-Nov-2026 and it carries no UC-grain covered figure; its "
  "covered figure is the 08-Dec-2026 district close-out, shown in the district summary above.",
  "SNID Nov 2026 is read at UC grain from that round\\u2019s own UC-wise summary coverage export of "
  "09-Dec-2026, recorded and covered alike — self-reported for the round, not yet confirmed by "
  "a later round.")
R("// SNID Nov-26 post-campaign returns: dig on since the 01-Dec-2026 IDIMS return, validation "
  "in from the 07-Dec-2026 combined export; the 08-Dec district close-out carries its covered "
  "figure",
  "// SNID Nov-26 post-campaign returns: dig on since the 01-Dec-2026 IDIMS return, validation "
  "in from the 07-Dec-2026 combined export; recorded and covered from the 09-Dec-2026 UC-wise "
  "summary coverage export")
R("(nvz?' \\u00b7 Nov-26 pair from the 08-Dec district close-out':'')",
  "(nvz?' \\u00b7 Nov-26 pair at UC grain':'')")
R("(nvz?' (08-Dec close-out)':'')", "(nvz?' (UC grain)':'')")
R("(nvz?' · 08-Dec close-out':'')", "(nvz?' · UC grain':'')")
R("District summary read from the 08-Dec-2026 district close-out: ZD reported and covered are "
  "the district-grain figures, Covered % = covered ÷ recorded inside the close-out, and the "
  "pinned total covers",
  "District summary read from the 09-Dec-2026 UC-wise summary coverage export: ZD reported and "
  "covered are the UC-grain figures, Covered % = covered ÷ recorded inside that return, and the "
  "pinned total covers")
R("(nvz?' \\u00b7 Nov-26 covered: 08-Dec district close-out':'')",
  "(nvz?' \\u00b7 Nov-26 covered: UC return':'')")
R("(nvz?(' For SNID Nov 26, both bars come from the 08-Dec-2026 district close-out "
  "('+fmt(nvz.cov)+' covered of '+fmt(nvz.rep)+' recorded), not from the UC-wise return.'):'')",
  "(nvz?(' For SNID Nov 26, both bars come from the 09-Dec-2026 UC-wise summary coverage "
  "export ('+fmt(nvz.cov)+' covered of '+fmt(nvz.rep)+' recorded).'):'')")
R("text:nvz?'Zero-dose children covered ÷ recorded in the 08-Dec district close-out · click a "
  "district to filter the dashboard to it'",
  "text:nvz?'Zero-dose children covered ÷ recorded in the 09-Dec UC-wise return · click a "
  "district to filter the dashboard to it'")

# ---------------------------------------------------------------- line surgeries
lines = v.text.split('\r\n')

# drop the bespoke Nov KPI block (dead once nvz is null)
hits = [i for i, l in enumerate(lines) if l.lstrip().startswith("if(nvz){el('adk1')")]
v.require(len(hits) == 1, 'bespoke Nov KPI block found %d times' % len(hits))
i = hits[0]
v.require(all(t in lines[i + 1 + k] for k, t in enumerate(('adk2', 'adk3', 'adk4', 'adk5'))),
          'bespoke Nov KPI block does not span the expected five lines')
v.require("districts in the close-out';}" in lines[i + 4], 'bespoke block tail changed')
del lines[i:i + 5]

# zrCap: record the round as recorded AND covered at UC grain
hits = [i for i, l in enumerate(lines) if l.lstrip().startswith("$('zrCap').textContent=")]
v.require(len(hits) == 1, 'zrCap found %d times' % len(hits))
lines[hits[0]] = (" $('zrCap').textContent='Recorded and covered come from the IDIMS advance "
                  "reports (2022 to SNID Sept 2026) plus, for SNID Nov 2026, that round\\u2019s "
                  "own UC-wise summary coverage export of 09-Dec-2026. Covered means vaccinated "
                  "during that same round; SNID Nov 2026 now reports it at UC grain, "
                  "self-reported for the round and not yet confirmed by a later round, and the "
                  "covered share is taken over the rounds that report covered. Digitized is the "
                  "Sept-26 linelist-vs-IDIMS exercise and exists only for the nine districts it "
                  "covered, so every other round shows a dash; the SNID Nov-26 return of "
                  "01-Dec-2026 covers the same nine districts and is shown on the Digitization "
                  "tab. Validated is the zero-dose validation register, which carries five of "
                  "the advance-report rounds plus three special activities that have no advance "
                  "report. The four columns have different denominators; a dash means the source "
                  "does not cover the round, not a zero.';")

v.text = '\r\n'.join(lines)

# ---------------------------------------------------------------- date sweep
# Every remaining 08-Dec is the old ZD close-out / live-linelist date. Payload lines are
# replaced wholesale (NOVZD keeps its own note about the 08-Dec read, deliberately).
SKIP = ('const ZDLIVE', 'const NOVZD', 'const ADV ', 'const TRIG', 'const MPQA')
lines = v.text.split('\r\n')
for i, l in enumerate(lines):
    if l.startswith(SKIP):
        continue
    lines[i] = l.replace('08-Dec', '09-Dec')
v.text = '\r\n'.join(lines)

# ---------------------------------------------------------------- asserts
rem = [l for l in v.text.split('\r\n') if '08-Dec' in l and not l.lstrip().startswith('const TRIG')]
v.require(len(rem) == 1, '08-Dec outside TRIG occurs %d times, expected only the NOVZD note'
          % len(rem))
i, e = dashpatch.payload_span(v.text, 'NOVZD')
v.require('08-Dec' in v.text[i:e], 'the remaining 08-Dec is not inside the NOVZD note')
v.require(v.text.count('06-Nov-2026') == 2, '06-Nov-2026 occurs %d times, expected the two '
          'CIN/SYN payloads only' % v.text.count('06-Nov-2026'))
left = []
for n in ('42,653 children reported', 'district close-out', 'district grain, so it is not divided',
          'kept off this UC-grain axis', 'last round measured at UC grain', 'covered awaited'):
    if n in v.text:
        j = v.text.find(n)
        left.append((n, v.text[max(0, j - 120):j + 160]))
v.require(not left, 'stale claims still present: %r' % left)
v.require(v.text.count('9,248') >= 3, 'the DNOV 9,248 figures were lost')
i, e = dashpatch.payload_span(v.text, 'NOVZD')
v.require('"cov":27839' in v.text[i:e], 'NOVZD covered total missing from the payload')
i, e = dashpatch.payload_span(v.text, 'ZDLIVE')
v.require('"cov":10528' in v.text[i:e], 'ZDLIVE covered total missing from the payload')
v.require('ZV&&' not in v.text and 'ZV[nkD' not in v.text, 'bulk ZV reference survived')
v.require(v.text.count('const ZVD=') == 1, 'ZVD declaration missing')
v.require('NVopen&&NVrep' not in v.text, 'NVopen gate survived')
v.require('const nvz=null;' in v.text, 'ADV nvz override missing')
v.require(v.text.count("if(nvz){el('adk1')") == 0, 'bespoke Nov KPI block survived')

srcutil.write_text(P, v.text)
print('OK patch_round_1209 %d -> %d chars, %d edits' % (len(v.orig), len(v.text), len(v.changes)))
for c in v.changes:
    print('  ', c)
