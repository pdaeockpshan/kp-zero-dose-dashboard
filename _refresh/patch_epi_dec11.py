"""Apply the 11-Dec-2026 EPI refresh to all four dashboard variants.

Sources (all downloaded 11-Dec-2026 15:40-15:43):
  (52) Consolidated_Facility_Wise_Vaccination...  Nov-2026 single-month UC export
       -> EPIM: the two Nov rows become 37 district rows summing the UC doses
          (96,072 BCG / 89,629 Penta-1 over 102,780 newborns); EMETA Nov keeps
          prog (EPI-MIS has not compiled the month yet) but rep becomes 37/37.
  (7)  Dropouts_Report                              -> EPIDROP (Nov 2026)
  (37) RCA_Report                                   -> ERCA   (through Nov 2026)
  (66/67/68) Supervisory_Checklist_Report fixed / outreach / mobile
       -> ESUP with a third visit stream ('m'); UI extended to show it.

The Nov month stays out of the year-to-date total and the UC download: EPI/EPIYTD
and EPIUC are not touched.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

OUT = srcutil.OUT
KEYS = ['n', 's', 'bcg', 'opv0', 'opv1', 'opv2', 'opv3', 'p1', 'p2', 'p3',
        'pcv1', 'pcv2', 'pcv3', 'ipv1', 'ipv2', 'rota1', 'rota2', 'mr1', 'mr2', 'tcv', 'fi']
NOV = '2026-11'
EXPECT = {'n': 102780, 's': 97329, 'bcg': 96072, 'p1': 89629}


def rj(path):
    with open(os.path.join(OUT, path), encoding='utf-8') as f:
        return json.load(f)


def old_payload(v, name):
    return json.loads(dashpatch.get_payload(v.text, name).replace(r'<\/', '</'))


def build_epim(v):
    epim = old_payload(v, 'EPIM')
    ucs = rj('epi_ytd_52.json')
    oct_rows = [r for r in epim if r['mo'] == '2026-10']
    tmpl = {r['ed']: r for r in oct_rows}
    order = [r['ed'] for r in oct_rows]
    agg = {}
    for r in ucs:
        g = agg.setdefault(r['ed'], {k: 0 for k in KEYS})
        for k in KEYS:
            g[k] += r.get(k, 0) or 0
    assert set(agg) == set(tmpl), sorted(set(agg) ^ set(tmpl))
    tot = {k: sum(g[k] for g in agg.values()) for k in ('n', 's', 'bcg', 'p1')}
    assert tot == EXPECT, (tot, EXPECT)
    keep = [r for r in epim if r['mo'] != NOV]
    added = []
    for ed in order:
        g = agg[ed]
        row = {'mo': NOV, 'ed': ed, 'ds': tmpl[ed]['ds'], 'dv': tmpl[ed]['dv']}
        for k in KEYS:
            row[k] = g[k]
        added.append(row)
    return keep + added, tot


def build_emeta(v):
    em = old_payload(v, 'EMETA')
    months = em['months']
    assert months[-1]['mo'] == NOV, months[-1]
    months[-1] = {'mo': NOV, 'l': 'Nov 2026', 'pt': True, 'rp': None,
                  'prog': True, 'rep': 37, 'nd': 37}
    old = em['src']
    marker = ' + Nov 2026 in progress ('
    assert marker in old, old
    em['src'] = old[:old.index(marker)] + \
        ' + Nov 2026 in progress (37 of 37 districts filed, 96,072 BCG, 11-Dec-2026 15:40)'
    return em


def build_esup(v):
    es = rj('esup.json')
    assert es['rows'][-1]['mo'] == NOV and es.get('asof') == '2026-12-11', es['asof']
    nov = [r for r in es['rows'] if r['mo'] == NOV]
    assert len(nov) == 37 and sum(r['f'] for r in nov) == 2654 \
        and sum(r['o'] for r in nov) == 2344 and sum(r.get('m', 0) for r in nov) == 63
    return es


# (old, new) — every pair must occur exactly once per variant
TXT = [
    # ---- semantic layer: prog copy must hold when all 37 districts have filed ----
    ("const progInfo=mo=>{const m=(EMETA.months||[]).find(x=>x.mo===mo)||{};return m.prog?m:{};};",
     "const progInfo=mo=>{const m=(EMETA.months||[]).find(x=>x.mo===mo)||{};return m.prog?m:{};};"
     "\r\nconst pgS=m=>m.rep>=m.nd?'all '+m.nd+' districts have filed, but EPI-MIS is still compiling the month and entries are still arriving':'only '+m.rep+' of '+m.nd+' districts had filed doses when this export was taken';"),
    ("(m.prog?' · in progress ('+m.rep+' of '+m.nd+' districts)'",
     "(m.prog?' · in progress ('+(m.rep>=m.nd?'all '+m.nd+' districts filed':m.rep+' of '+m.nd+' districts')+')'"),
    ("' — the month is in progress and only '+pgi.rep+' of '+pgi.nd+' districts had filed when its export was taken, so UC doses exist for a handful of councils only. Switch to <b>District</b>",
     "' — the month is in progress and '+pgS(pgi)+', so UC doses are not final. Switch to <b>District</b>"),
    ("' is in progress — only '+pm.rep+' of '+pm.nd+' districts had filed doses when this export was taken, so these are doses recorded so far, not coverage.",
     "' is in progress — '+pgS(pm)+', so these are doses recorded so far, not coverage."),
    ("b.innerHTML=pm.prog?'<b>'+esc(pm.l)+' is in progress.</b> Doses have arrived from '+pm.rep+' of '+pm.nd+' districts; the rest of the province has not filed yet, so the figures below are what those districts recorded so far — not month coverage.",
     "b.innerHTML=pm.prog?'<b>'+esc(pm.l)+' is in progress.</b> '+(pm.rep>=pm.nd?'Doses have arrived from all '+pm.nd+' districts, but the month is still being compiled and entries are still arriving, so the figures below are what has been recorded so far':'Doses have arrived from '+pm.rep+' of '+pm.nd+' districts; the rest of the province has not filed yet, so the figures below are what those districts recorded so far')+' — not month coverage."),
    ("p.lab+' is in progress — only '+p.rep+' of '+p.nd+' districts had filed when its export was taken, so there is no coverage or UC month to download'",
     "p.lab+' is in progress — '+(p.rep>=p.nd?'all '+p.nd+' districts have filed, but the month is still being compiled, so there is no coverage or UC month to download yet':'only '+p.rep+' of '+p.nd+' districts had filed when its export was taken, so there is no coverage or UC month to download')"),
    ("' is in progress (only '+pg.map(p=>p.rep+' of '+p.nd).join(', ')+' districts had filed when its export was taken), so it is not coverage and is not downloadable until the month is compiled.'",
     "' is in progress ('+pg.map(p=>p.rep>=p.nd?'all '+p.nd+' districts have filed, but the month is still being compiled':p.rep+' of '+p.nd+' districts had filed when its export was taken').join('; ')+'), so it is not coverage and is not downloadable until the month is compiled.'"),
    ("add('Nov 2026','Nov 2026 is in progress — only 2 of 37 districts had filed when its export was taken, so it is not offered here; it joins the workbook once the month is compiled.');",
     "add('Nov 2026','Nov 2026 is in progress — all 37 districts have filed, but EPI-MIS is still compiling the month and entries are still arriving, so it is not offered here; it joins the workbook once the month is compiled.');"),
    ("('Showing <b>'+esc(emLab(EM))+'</b> — in progress: only '+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed when this export was taken, so the figures below are doses recorded so far, not coverage.",
     "('Showing <b>'+esc(emLab(EM))+'</b> — in progress: '+pgS(progInfo(EM))+', so the figures below are doses recorded so far, not coverage."),
    ("'Doses recorded so far in the '+fmt(G.length)+' of '+progInfo(EM).nd+' districts that had filed for '+emLab(EM)+' when the export was taken. The month is still in progress,",
     "'Doses recorded so far in '+fmt(progInfo(EM).rep)+' of '+fmt(progInfo(EM).nd)+' districts for '+emLab(EM)+'. The month is still in progress,"),
    ("' — the month is in progress and only '+pi.rep+' of '+pi.nd+' districts had filed when its export was taken, so its UC rows are a slice of an unfiled month. Set <b>EPI month</b>",
     "' — the month is in progress and '+(pi.rep>=pi.nd?'all '+pi.nd+' districts have filed, but the month is still being compiled':'only '+pi.rep+' of '+pi.nd+' districts had filed when its export was taken')+', so its UC rows come from a month that is not yet final. Set <b>EPI month</b>"),
    ("m.prog?' (in progress: '+m.rep+' of '+m.nd+' districts had filed when the export was taken)'",
     "m.prog?' (in progress: '+(m.rep>=m.nd?'all '+m.nd+' districts filed, month still being compiled':m.rep+' of '+m.nd+' districts had filed when the export was taken')+')'"),
    ("is in progress (only ${pgn.rep} of ${pgn.nd} districts had filed), so its grey bar",
     "is in progress (${pgn.rep>=pgn.nd?'all '+pgn.nd+' districts have filed, month still being compiled':'only '+pgn.rep+' of '+pgn.nd+' districts had filed'}), so its grey bar"),
    ("esc(emLab(EM))+' is in progress — only '+RVP.rep+' of '+RVP.nd+' districts had filed doses when its export was taken.",
     "esc(emLab(EM))+' is in progress — '+(RVP.rep>=RVP.nd?'all '+RVP.nd+' districts have filed, but the month is still being compiled':'only '+RVP.rep+' of '+RVP.nd+' districts had filed doses when its export was taken')+'."),
    ("' is in progress ('+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed), so there is no month coverage to compare against",
     "' is in progress ('+(progInfo(EM).rep>=progInfo(EM).nd?'all '+progInfo(EM).nd+' districts have filed, month still being compiled':progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed')+'), so there is no month coverage to compare against"),
    ("November 2026 is still in progress (only 2 of 37 districts had filed when its export was taken), so it is listed but not downloadable until the month is compiled.",
     "November 2026 is still in progress (all 37 districts have filed, but EPI-MIS is still compiling the month and entries are still arriving), so it is listed but not downloadable until the month is compiled."),
    ("' Only '+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed when this export was taken, so these are doses recorded so far, not a full month.'",
     "' '+(progInfo(EM).rep>=progInfo(EM).nd?'All '+progInfo(EM).nd+' districts have filed, but EPI-MIS is still compiling the month and entries are still arriving':'Only '+progInfo(EM).rep+' of '+progInfo(EM).nd+' districts had filed when this export was taken')+', so these are doses recorded so far, not a full month.'"),

    # ---- November now carries RCA and checklist rows of its own ----
    ("if(EM&&isProg(EM)){const pi=progInfo(EM);",
     "if(EM&&isProg(EM)&&!rSel.length){const pi=progInfo(EM);"),
    ("+'. RCA visits are not reported for it yet (the RCA export runs to '+esc(ERCA.to||'')+'); supervisory checklists are current to '",
     "+(rSel.length?'. RCA visits for '+esc(emLab(EM))+' are included below (the RCA export runs to ':'. RCA visits are not reported for it yet (the RCA export runs to ')+esc(ERCA.to||'')+'); supervisory checklists are current to '"),
    ("el('kmNote').textContent=EM&&isProg(EM)?emLab(EM)+' is in progress — no month coverage or RCA data to map yet':",
     "el('kmNote').textContent=EM&&isProg(EM)?emLab(EM)+' is in progress — no month coverage to map'+(rSel.length?'; the RCA and checklist layers show visits recorded for the month':' or RCA data to map yet'):"),

    # ---- mobile supervisory stream ----
    ("supervisory checklist visits</b> to fixed EPI centres and outreach sessions.",
     "supervisory checklist visits</b> to fixed EPI centres, outreach sessions and mobile teams."),
    ("${fk(S_(ESUP.rows,r=>r.f+r.o))} visits",
     "${fk(S_(ESUP.rows,r=>r.f+r.o+(r.m||0)))} visits"),
    ("function aggSV(rows){const o={f:0,o:0};",
     "function aggSV(rows){const o={f:0,o:0,m:0};"),
    ("rows.forEach(r=>{o.f+=r.f;o.o+=r.o;D.add(r.ed);",
     "rows.forEach(r=>{o.f+=r.f;o.o+=r.o;o.m+=r.m||0;D.add(r.ed);"),
    ("const agg=key=>{const m={},T=[0,0];S.forEach(r=>{const o=r[key]||{};for(const k in o){const v=o[k];if(!v)continue;const t=m[k]=m[k]||[0,0];t[0]+=v[0]||0;t[1]+=v[1]||0;T[0]+=v[0]||0;T[1]+=v[1]||0;}});return {m,T};};",
     "const agg=key=>{const m={},T=[0,0,0];S.forEach(r=>{const o=r[key]||{};for(const k in o){const v=o[k];if(!v)continue;const t=m[k]=m[k]||[0,0,0];t[0]+=v[0]||0;t[1]+=v[1]||0;t[2]+=v[2]||0;T[0]+=v[0]||0;T[1]+=v[1]||0;T[2]+=v[2]||0;}});return {m,T};};"),
    ("const list=T=>Object.keys(T.m).map(k=>({k,f:T.m[k][0],o:T.m[k][1],n:T.m[k][0]+T.m[k][1]})).sort((a,b)=>b.n-a.n);",
     "const list=T=>Object.keys(T.m).map(k=>({k,f:T.m[k][0],o:T.m[k][1],m:T.m[k][2],n:T.m[k][0]+T.m[k][1]+T.m[k][2]})).sort((a,b)=>b.n-a.n);"),
    ("const LA=list(A),LD=list(D),TA=A.T[0]+A.T[1],TD=D.T[0]+D.T[1];",
     "const LA=list(A),LD=list(D),TA=A.T[0]+A.T[1]+A.T[2],TD=D.T[0]+D.T[1]+D.T[2];"),
    ("fmt(x.n)+' visits ('+fmt(x.f)+' fixed, '+fmt(x.o)+' outreach) · '",
     "fmt(x.n)+' visits ('+fmt(x.f)+' fixed, '+fmt(x.o)+' outreach, '+fmt(x.m)+' mobile) · '"),
    ("<i style=\"display:inline-block;height:100%;width:'+(x.o/mx*100).toFixed(1)+'%;background:#0f766e\"></i></span>",
     "<i style=\"display:inline-block;height:100%;width:'+(x.o/mx*100).toFixed(1)+'%;background:#0f766e\"></i><i style=\"display:inline-block;height:100%;width:'+(x.m/mx*100).toFixed(1)+'%;background:#b45309\"></i></span>"),
    ("</span>outreach · share of all visits</div>",
     "</span>outreach<span style=\"display:inline-block;width:10px;height:10px;background:#b45309;border-radius:2px;margin:0 4px 0 10px\"></span>mobile · share of all visits</div>"),
    ("[first,'Fixed-site','Outreach','Total','Share']",
     "[first,'Fixed-site','Outreach','Mobile','Total','Share']"),
    ("['f','o','n'].map(k=>'<td style=\"padding:2px 6px;border-bottom:1px solid #f1f5f9;text-align:right'",
     "['f','o','m','n'].map(k=>'<td style=\"padding:2px 6px;border-bottom:1px solid #f1f5f9;text-align:right'"),
    ("'+fmt(L.reduce((a,x)=>a+x.o,0))+'</td><td style=\"padding:4px 6px;border-top:2px solid #e2e8f0;text-align:right;font-weight:700\">'+fmt(T)+'",
     "'+fmt(L.reduce((a,x)=>a+x.o,0))+'</td><td style=\"padding:4px 6px;border-top:2px solid #e2e8f0;text-align:right;font-weight:700\">'+fmt(L.reduce((a,x)=>a+x.m,0))+'</td><td style=\"padding:4px 6px;border-top:2px solid #e2e8f0;text-align:right;font-weight:700\">'+fmt(T)+'"),
    ("fixed-site and outreach visits summed over the selection.",
     "fixed-site, outreach and mobile visits summed over the selection."),
    ("['Organisation','Fixed-site visits','Outreach visits','Total visits','Share %'],\r\n  LA.map(x=>[x.k,x.f,x.o,x.n,(x.n/TA*100).toFixed(1)]).concat([['Total',LA.reduce((a,x)=>a+x.f,0),LA.reduce((a,x)=>a+x.o,0),TA,'100.0']]));",
     "['Organisation','Fixed-site visits','Outreach visits','Mobile visits','Total visits','Share %'],\r\n  LA.map(x=>[x.k,x.f,x.o,x.m,x.n,(x.n/TA*100).toFixed(1)]).concat([['Total',LA.reduce((a,x)=>a+x.f,0),LA.reduce((a,x)=>a+x.o,0),LA.reduce((a,x)=>a+x.m,0),TA,'100.0']]));"),
    ("['Designation','Fixed-site visits','Outreach visits','Total visits','Share %'],\r\n  LD.map(x=>[x.k,x.f,x.o,x.n,(x.n/TD*100).toFixed(1)]).concat([['Total',LD.reduce((a,x)=>a+x.f,0),LD.reduce((a,x)=>a+x.o,0),TD,'100.0']]));",
     "['Designation','Fixed-site visits','Outreach visits','Mobile visits','Total visits','Share %'],\r\n  LD.map(x=>[x.k,x.f,x.o,x.m,x.n,(x.n/TD*100).toFixed(1)]).concat([['Total',LD.reduce((a,x)=>a+x.f,0),LD.reduce((a,x)=>a+x.o,0),LD.reduce((a,x)=>a+x.m,0),TD,'100.0']]));"),
    ("el('rv5').textContent=fmt(sv.f+sv.o); el('rv5s').textContent=`${fmt(sv.f)} fixed · ${fmt(sv.o)} outreach · ${esc(EM?emLab(EM):sR)}`;",
     "el('rv5').textContent=fmt(sv.f+sv.o+sv.m); el('rv5s').textContent=`${fmt(sv.f)} fixed · ${fmt(sv.o)} outreach${sv.m?' · '+fmt(sv.m)+' mobile':''} · ${esc(EM?emLab(EM):sR)}`;"),
    (".filter(m=>m.a.f+m.a.o);",
     ".filter(m=>m.a.f+m.a.o+(m.a.m||0));"),
    ("const sx=Math.max(...sAgg.map(m=>m.a.f+m.a.o));",
     "const sx=Math.max(...sAgg.map(m=>m.a.f+m.a.o+(m.a.m||0)));"),
    ("sAgg.forEach(m=>{const T=m.a.f+m.a.o;",
     "sAgg.forEach(m=>{const T=m.a.f+m.a.o+(m.a.m||0);"),
    ("title=\"${m.l}: ${fmt(m.a.f)} fixed · ${fmt(m.a.o)} outreach\"",
     "title=\"${m.l}: ${fmt(m.a.f)} fixed · ${fmt(m.a.o)} outreach · ${fmt(m.a.m)} mobile\""),
    ("<i style=\"display:inline-block;height:100%;width:${(m.a.o/sx*100).toFixed(1)}%;background:#0f766e\"></i></span>",
     "<i style=\"display:inline-block;height:100%;width:${(m.a.o/sx*100).toFixed(1)}%;background:#0f766e\"></i><i style=\"display:inline-block;height:100%;width:${((m.a.m||0)/sx*100).toFixed(1)}%;background:#b45309\"></i></span>"),
    ("<span style=\"flex:none;width:140px;font-size:10.5px;text-align:right\">${fmt(T)} <span style=\"color:#64748b\">· ${fmt(m.a.f)}F ${fmt(m.a.o)}O</span></span>",
     "<span style=\"flex:none;width:176px;font-size:10.5px;text-align:right\">${fmt(T)} <span style=\"color:#64748b\">· ${fmt(m.a.f)}F ${fmt(m.a.o)}O ${fmt(m.a.m||0)}M</span></span>"),
    ("</span>outreach session · click a month to select it</div>",
     "</span>outreach session<span style=\"display:inline-block;width:10px;height:10px;background:#b45309;border-radius:2px;margin:0 4px 0 10px\"></span>mobile team · click a month to select it</div>"),
    ("const tf=sAgg.reduce((q,m)=>q+m.a.f,0), to=sAgg.reduce((q,m)=>q+m.a.o,0);",
     "const tf=sAgg.reduce((q,m)=>q+m.a.f,0), to=sAgg.reduce((q,m)=>q+m.a.o,0), tm=sAgg.reduce((q,m)=>q+(m.a.m||0),0);"),
    ("el('capfm3').textContent=`${fmt(tf)} fixed-site visits and ${fmt(to)} outreach visits (${sR}); regular outreach-session checklists start with the 2026 round.`;}",
     "el('capfm3').textContent=`${fmt(tf)} fixed-site, ${fmt(to)} outreach and ${fmt(tm)} mobile-posting visits (${sR}); regular outreach-session checklists start with the 2026 round and mobile-team checklists with November 2026.`;}"),
    ("g.f=(g.f||0)+r.f;g.o=(g.o||0)+r.o;ESUP.ind.forEach",
     "g.f=(g.f||0)+r.f;g.o=(g.o||0)+r.o;g.m=(g.m||0)+(r.m||0);ESUP.ind.forEach"),
    ("{k:'f',l:'Fixed visits',n:1,f:g=>g.f?fmt(g.f):'–'},{k:'o',l:'Outreach visits',n:1,f:g=>g.o?fmt(g.o):'–'},",
     "{k:'f',l:'Fixed visits',n:1,f:g=>g.f?fmt(g.f):'–'},{k:'o',l:'Outreach visits',n:1,f:g=>g.o?fmt(g.o):'–'},{k:'m',l:'Mobile visits',n:1,f:g=>g.m?fmt(g.m):'–'},"),
    ("'Fixed visits','Outreach visits','Site open %'",
     "'Fixed visits','Outreach visits','Mobile visits','Site open %'"),
    ("g.f||0,g.o||0,...['open','sign','chart','upd','plan','zd','sk','disp','aefi','tally','card','qr','so','mob','sbox','ret']",
     "g.f||0,g.o||0,g.m||0,...['open','sign','chart','upd','plan','zd','sk','disp','aefi','tally','card','qr','so','mob','sbox','ret']"),
    ("ed:r.ed,v:0,kk:0,p3:0,bcg:0,f:0,o:0,_op:[0,0],_so:[0,0],rp:[0,0]});",
     "ed:r.ed,v:0,kk:0,p3:0,bcg:0,f:0,o:0,m:0,_op:[0,0],_so:[0,0],rp:[0,0]});"),
    ("Sm.forEach(r=>{const g=get(r);g.f+=r.f;g.o+=r.o;",
     "Sm.forEach(r=>{const g=get(r);g.f+=r.f;g.o+=r.o;g.m+=r.m||0;"),
    ("rcp3:rvP(g.p3,g.kk),rb:rvP(g.bcg,g.kk),sv:g.f+g.o,",
     "rcp3:rvP(g.p3,g.kk),rb:rvP(g.bcg,g.kk),sv:g.f+g.o+g.m,"),
]


def apply(v, name, payload):
    v.require(dashpatch.swap_payload(v, name, payload) or True, name)
    v.changes.append(name)


def main():
    cfg, vs = dashpatch.load_variants()
    epim, tot = build_epim(vs[0])
    em = build_emeta(vs[0])
    es = build_esup(vs[0])
    drop = rj('epi_drop_new7.json')
    rca = rj('rca_new37.json')
    assert drop['m']['to'] == NOV and drop['m']['from'] == NOV, drop['m']
    assert rca['to'] == 'Nov 2026', rca['to']
    payloads = [('EPIM', srcutil.dumps(epim)), ('EMETA', srcutil.dumps(em)),
                ('EPIDROP', srcutil.dumps(drop)), ('ERCA', srcutil.dumps(rca)),
                ('ESUP', srcutil.dumps(es))]
    for v in vs:
        for name, js in payloads:
            dashpatch.swap_payload(v, name, js)
        for old, new in TXT:
            n = v.count(old)
            v.require(n == 1, 'anchor found %d times: %s' % (n, old[:90]))
            v.text = v.text.replace(old, new)
        dashpatch.assert_crlf(v)
        print('%s: %s' % (v.rel, '; '.join(v.changes)))
    dashpatch.check_identical(cfg, vs)
    dashpatch.write_variants(vs)
    print('OK epi_dec11 EPIM nov %d rows (bcg %d p1 %d n %d), ESUP nov %d rows, %d text edits'
          % (len(epim) - len([r for r in epim if r['mo'] == NOV]) + 37, tot['bcg'], tot['p1'],
             tot['n'], len([r for r in es['rows'] if r['mo'] == NOV]), len(TXT)))


if __name__ == '__main__':
    main()
