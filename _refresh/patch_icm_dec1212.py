# -*- coding: utf-8 -*-
"""Ingest the NID Dec-26 intra-campaign vintage and the 16:12 coverage summary.

Sources (all downloaded 12-Dec-2026):
  19:09-50  icm_2026-12-12_07-09-50.xls        form 11 ICM HH cluster, UC wise
  19:10-19  icm_2026-12-12_07-10-19.xls        form 24 team monitoring
  19:10-41  icm_fixed_2026-12-12_07-10-41.xls  form 12 fixed sites
  19:11-01  icm_supervisor_2026-12-12_07-11-01.xls  form 10 supervisor monitoring
  19:11-19  icm_transit_2026-12-12_07-11-19.xls    transit sites
  16:12     summary_NID DEC 26_2026-12-12_041222.xls district coverage summary

Export filename times are a 12-hour clock without AM/PM: 07:09 is 19:09 PKT.

Emits / patches four payloads:
  CQ      DEC-26-1 camp first, plus adm / icm / meta entries
  ICMDD   UC-wise ICM payload + ICUCM map (NOV + DEC) and the ciUCsrc lookup
  NOCD    "NID Dec 26" tv / fx / sp / tr + own asof
  NDCOV   rebuilt from the district summary (HH children vaccinated 114,787)

and the renderer changes those payloads require (null-safe admin table, HH-target
coverage card, per-UC supervisor caption, per-round monitor date).
"""
import io
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import dashpatch
import srcutil

DL = 'C:/Users/HD/Downloads/'
UC = DL + 'icm_2026-12-12_07-09-50.xls'
TEAM = DL + 'icm_2026-12-12_07-10-19.xls'
FIXED = DL + 'icm_fixed_2026-12-12_07-10-41.xls'
SUP = DL + 'icm_supervisor_2026-12-12_07-11-01.xls'
TRANSIT = DL + 'icm_transit_2026-12-12_07-11-19.xls'
COVD = DL + 'summary_NID DEC 26_2026-12-12_041222.xls'

CAMP = 'DEC-26-1'
LABEL = 'NID Dec 26'
READ = '2026-12-12 16:12 PKT'

# UC export is positional (no header row): 33 columns, verified against the Total row
UC_FIELDS = ['cl', 'hh', 'door', 'nr', 'dw', 'rc', 'rv', 'mi', 'tdn', 'tm', 'na', 'rf',
             'gr', 'gv', 'seen', 'fm', 'nvfm', 'epi', 'unv', 'pca', 'ma']
UC_COL = {'cl': 7, 'hh': 8, 'door': 9, 'nr': 10, 'dw': 11, 'rc': 12, 'rv': 13, 'mi': 15,
          'tdn': 16, 'tm': 17, 'na': 18, 'rf': 19, 'gr': 20, 'gv': 21, 'seen': 23,
          'fm': 24, 'nvfm': 26, 'epi': 27, 'unv': 30, 'pca': 31, 'ma': 32}
UC_TOTAL = {'cl': 3061, 'hh': 21427, 'door': 20513, 'nr': 1043, 'dw': 305, 'rc': 48315,
            'rv': 43037, 'mi': 5284, 'tdn': 81, 'tm': 471, 'na': 4409, 'rf': 323,
            'gr': 2985, 'gv': 2694, 'seen': 39314, 'fm': 38362, 'nvfm': 58, 'epi': 447,
            'unv': 22, 'pca': 171, 'ma': 33}

COV_TOTAL = {'mp': 6320355, 'v': 114787}


def table(path, header=None):
    b = open(path, 'rb').read()
    df = max(pd.read_html(io.BytesIO(b), header=header), key=len)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = list(range(len(df.columns)))
    df.columns = list(range(len(df.columns))) if not all(isinstance(c, int) for c in df.columns) else df.columns
    return df


def num(v):
    try:
        f = float(str(v).replace(',', '').replace('%', ''))
        if f != f or f in (float('inf'), float('-inf')):
            return None
        return f
    except Exception:
        return None


def i(v):
    f = num(v)
    return int(round(f)) if f is not None else 0


def norm(s):
    return ''.join(ch for ch in str(s).upper() if ch.isalnum())


def const(v, name):
    return json.loads(dashpatch.get_payload(v.text, name).replace('<\\/', '</'))


def build(cq, ndcov):
    # ---- canonical district names from the coverage payload -----------------
    canon = {norm(r[0]): r[0] for r in ndcov['d']}
    assert len(canon) == 37

    def dname(s):
        k = norm(s)
        if k not in canon:
            raise SystemExit('unknown district %r' % s)
        return canon[k]

    # ---- district coverage summary -----------------------------------------
    cov = table(COVD)
    body = cov[cov.iloc[:, 0].astype(str).str.strip() == 'KP']
    assert len(body) == 37, len(body)
    cv = {}
    for _, r in body.iterrows():
        v = r.tolist()
        d = dname(v[2])
        if d in cv:
            raise SystemExit('duplicate coverage district %s' % d)
        cv[d] = {'dv': str(v[1]).strip(), 'mp': i(v[3]), 'ucs': i(v[4]),
                 'v': i(v[5]), 'na': i(v[22]), 'rf': i(v[23]), 'missed': i(v[25])}
    assert set(cv) == set(canon.values()), sorted(set(cv) ^ set(canon.values()))
    smp = sum(x['mp'] for x in cv.values())
    sv = sum(x['v'] for x in cv.values())
    assert smp == COV_TOTAL['mp'], smp
    assert sv == COV_TOTAL['v'], sv
    filed = sum(1 for x in cv.values() if x['v'] > 0)
    assert filed == 16, filed
    s_na = sum(x['na'] for x in cv.values())
    s_rf = sum(x['rf'] for x in cv.values())
    s_mi = sum(x['missed'] for x in cv.values())
    assert (s_na, s_rf, s_mi) == (8450, 260, 75068), (s_na, s_rf, s_mi)
    cov_tot = cov.iloc[-1].tolist()
    assert str(cov_tot[0]).strip() == 'Total'
    assert i(cov_tot[3]) == smp and i(cov_tot[4]) == 1402
    assert i(cov_tot[5]) == sv

    # ---- UC-wise ICM cluster ------------------------------------------------
    uct = table(UC)
    lab = uct.iloc[:, 0].astype(str).str.strip()
    assert (lab == 'Total').sum() == 1
    assert set(lab.unique()) == {'NID DEC 26', 'Ext. Age - NID Dec 26', 'Total'}, lab.unique()
    ub = uct[lab != 'Total'].copy()
    ub['_nid'] = lab[lab != 'Total'].str.startswith('NID').values
    assert len(ub) == 1558 and int(ub['_nid'].sum()) == 1402
    ext = ub[~ub['_nid']]
    assert set(ext.iloc[:, 3].astype(str).str.strip()) == {'KHYBER', 'PESHAWAR'}, set(ext.iloc[:, 3])

    # every column sum equals the export's own Total row
    tr = uct[lab == 'Total'].iloc[0].tolist()
    for k in UC_FIELDS:
        s = sum(i(x) for x in ub.iloc[:, UC_COL[k]])
        want = i(tr[UC_COL[k]])
        assert s == want == UC_TOTAL[k], (k, s, want, UC_TOTAL[k])

    # per-UC roll-up: the export lists one row per UC for NID plus extra
    # extended-age clusters for Khyber / Peshawar in the same UCs
    per = {}
    for _, r in ub.iterrows():
        v = r.tolist()
        d = dname(v[3])
        code = str(v[6]).strip()
        key = (d, code)
        g = per.get(key)
        if g is None:
            g = per[key] = {'dv': str(v[2]).strip(), 'd': d, 't': str(v[4]).strip(),
                            'uc': str(v[5]).strip(), 'nid': False}
            for k in UC_FIELDS:
                g[k] = 0
        if r['_nid']:
            g['nid'] = True
        for k in UC_FIELDS:
            g[k] += i(v[UC_COL[k]])
    assert len(per) == 1402, len(per)
    nid_ucs = sum(1 for g in per.values() if g['nid'])
    assert nid_ucs == 1402, nid_ucs
    rec_ucs = sum(1 for g in per.values() if g['rc'] > 0)
    assert sum(1 for g in per.values() if g['cl'] > 0) == sum(1 for g in per.values() if g['rc'] > 0)

    # district roll-up for CQ.icm
    dist = {}
    for g in per.values():
        o = dist.setdefault(g['d'], {k: 0 for k in UC_FIELDS})
        o['tuc'] = o.get('tuc', 0) + (1 if g['nid'] else 0)
        o['ruc'] = o.get('ruc', 0) + (1 if g['rc'] > 0 else 0)
        for k in UC_FIELDS:
            o[k] += g[k]
    assert set(dist) == set(canon.values()), sorted(set(dist) ^ set(canon.values()))
    for k in UC_FIELDS:
        s = sum(o[k] for o in dist.values())
        assert s == UC_TOTAL[k], (k, s)
    assert sum(o['tuc'] for o in dist.values()) == 1402
    assert sum(o['ruc'] for o in dist.values()) == rec_ucs

    # ---- team / fixed / transit monitoring ----------------------------------
    def mon(path, col, want_total):
        t = table(path)
        body = t[t.iloc[:, 0].astype(str).str.strip() != 'Total']
        body = body[body.iloc[:, 0].astype(str).str.startswith(('NID', 'Ext'))]
        out = {}
        for _, r in body.iterrows():
            d = dname(r.iloc[2])
            out[d] = out.get(d, 0) + i(r[col])
        assert sum(out.values()) == want_total, (path, sum(out.values()), want_total)
        return out, len(body), len(out)

    tv, tn, tdn = mon(TEAM, 5, 25173)
    fx, fn, fdn = mon(FIXED, 5, 1373)
    trav, trn, trdn = mon(TRANSIT, 5, 861)
    for d in tv:
        assert d in dist, d

    # ---- supervisor monitoring (UC rows) ------------------------------------
    sup = table(SUP)
    hdr = sup.iloc[1].tolist()
    sb = sup[(sup.iloc[:, 0].astype(str).str.startswith(('NID', 'Ext')))]
    assert len(sb) == 840, len(sb)
    cols = list(range(5, 15))
    assert [str(hdr[c]).strip() for c in cols] == [
        '% Vaccine Carrier', '% OPV vials', '% Finger markers', '% Cold Chain maintained',
        '% Microplan Updated', '% Supervisor carrying Vitamin-A', '% Name and ID match',
        '% Checklist Completed', '% Supervisor supported teams',
        '% Quality of the IPC Skills of the supervisor with the teams'], [hdr[c] for c in cols]
    sacc, scnt = {}, {}
    for _, r in sb.iterrows():
        d = dname(r.iloc[2])
        a = sacc.setdefault(d, [[0.0, 0] for _ in cols])
        scnt[d] = scnt.get(d, 0) + 1
        for j, c in enumerate(cols):
            x = num(r.iloc[c])
            if x is not None:
                a[j][0] += x
                a[j][1] += 1
    assert sum(scnt.values()) == 840
    sp = {}
    svals = {}
    for d, a in sacc.items():
        means = [round(v[0] / v[1], 2) if v[1] else None for v in a]
        if all(m is not None for m in means):
            svals[d] = means
            sp[d] = {'chk': means[7], 'sup': means[8]}
    # total row cross-check: the export's Total is a weighted mean, so it must at
    # least sit inside the range of its own UC rows
    stot = sup.iloc[-1].tolist()
    for j, c in enumerate(cols):
        vals = [num(r.iloc[c]) for _, r in sb.iterrows()]
        vals = [x for x in vals if x is not None]
        t = num(stot[c])
        assert min(vals) <= t <= max(vals), (c, min(vals), t, max(vals))

    # ---- payloads -----------------------------------------------------------
    adm = {}
    for d in canon.values():
        c = cv[d]
        adm[d] = {'kidsHH': None, 'housesP': None, 'housesV': None, 'target': c['mp'],
                  'vacc': c['v'], 'cov': round(c['v'] * 100.0 / c['mp'], 2) if c['mp'] else None,
                  'na': c['na'], 'ref': c['rf'], 'missed': c['missed'],
                  'mobile': None, 'waste': None}
    icm = {}
    for d, o in dist.items():
        row = {k: o[k] for k in ('tuc', 'ruc', 'cl', 'hh', 'door', 'nr', 'dw', 'rc', 'rv',
                                 'mi', 'tdn', 'tm', 'na', 'rf', 'gr', 'gv', 'seen', 'fm',
                                 'nvfm', 'unv', 'pca', 'ma')}
        row['op'] = round((o['tdn'] + o['tm']) * 100.0 / o['mi'], 2) if o['mi'] else None
        row['sv'] = svals.get(d)
        icm[d] = row
    meta = {'day': 1, 'start': '2026-12-12', 'asof': '12-Dec-2026', 'read': '2026-12-12',
            'svUc': 1, 'ucIcm': 1, 'admHh': 1,
            'src': {
                'admin': 'EOC Reports summary reported coverage export (campaign DEC-26-1, NID DEC 26), district view, exported 12-Dec-2026 16:12 PKT',
                'icm': 'IDIMS form 11 ICM HH cluster export, UC wise, one row per UC (1,402 UCs, 37 districts) plus 156 extended-age cluster rows for Khyber and Peshawar, downloaded 12-Dec-2026 19:09 PKT',
                'sv': 'IDIMS form 10 supervisor monitoring export, one row per UC (840 rows), downloaded 12-Dec-2026 19:11 PKT',
                'op': 'Computed from the UC-wise cluster export: (team did not visit + team visited but missed the child) / missed children',
                'nm': 'IDIMS ICM exports (team monitoring form 24, fixed sites form 12, supervisor form 10, transit sites), downloaded 12-Dec-2026 19:09-19:11 PKT'}}
    noc = {'tv': tv, 'fx': fx, 'sp': sp, 'tr': trav, 'asof': '12-Dec-2026',
           'src': 'IDIMS intra-campaign exports (team 25,173, fixed 1,373, transit 861 sites, supervisor 840 UC rows), downloaded 12-Dec-2026 19:09-19:11 PKT'}
    newd = []
    for r in ndcov['d']:
        d = r[0]
        c = cv[d]
        # both target slots carry the household (planning) target: it is the only target the
        # export publishes and the portal's own % is against it, so every downstream consumer
        # that divides vaccinated by a target slot lands on the same 1.82%
        newd.append([d, c['dv'], c['mp'], c['mp'], c['v'], None, None, None, None, c['ucs']])
    ndnew = {'src': 'EOC Reports \u2014 Summary reported coverage export (campaign DEC-26-1, NID DEC 26), province KP, district view',
             'asof': '2026-12-12', 'read': READ, 'camp': 'NID DEC 26', 'hh': 1,
             'sub': 'Day 1 \u2014 %d of 37 districts filed' % filed,
             'd': newd, 'tot': ['-', '-', smp, smp, sv, None, None, None, None, i(cov_tot[4])],
             'ucs': i(cov_tot[4])}

    ev = {
        'v': CAMP, 'src': meta['src']['icm'], 'camp': LABEL, 'asof': '2026-12-12',
        'k': ['dv', 'd', 't', 'uc', 'cl', 'hh', 'rc', 'rv', 'mi', 'nt', 'tv', 'na',
              'rf', 'gr', 'gv', 'seen', 'fm', 'nvfm', 'epi', 'mon', 'pca', 'ma'],
        'u': [[g['dv'], g['d'], g['t'], g['uc'], g['cl'], g['hh'], g['rc'], g['rv'], g['mi'],
               g['tdn'], g['tm'], g['na'], g['rf'], g['gr'], g['gv'], g['seen'], g['fm'],
               g['nvfm'], g['epi'], 0, g['pca'], g['ma']] for g in per.values()],
        'tot': dict(UC_TOTAL, mon=0)}

    rep = []
    rep.append('coverage: %d districts, HH target %s, vaccinated %s (%.2f%%), filed %d, still missed %s (NA %s, ref %s)'
               % (len(cv), format(smp, ','), format(sv, ','), sv * 100.0 / smp, filed,
                  format(s_mi, ','), format(s_na, ','), format(s_rf, ',')))
    rep.append('ICM UC: %d UCs, %d with recall children, clusters %s, houses %s, recall %s, missed %s, tdn %d, tm %d'
               % (len(per), rec_ucs, format(UC_TOTAL['cl'], ','), format(UC_TOTAL['hh'], ','),
                  format(UC_TOTAL['rc'], ','), format(UC_TOTAL['mi'], ','), UC_TOTAL['tdn'], UC_TOTAL['tm']))
    rep.append('monitoring: team %s visits / %d districts (%d rows); fixed %s / %d (%d); transit %s / %d (%d); supervisor %d UCs / %d districts'
               % (format(sum(tv.values()), ','), len(tv), tn, format(sum(fx.values()), ','),
                  len(fx), fn, format(sum(trav.values()), ','), len(trav), trdn, len(sb), len(scnt)))
    rep.append('sv districts: %d; sp districts: %d' % (len(svals), len(sp)))
    rep.append('adm cov total %.2f%% (target %s, vacc %s)' %
               (sum(a['vacc'] for a in adm.values()) * 100.0 / sum(a['target'] for a in adm.values()),
                format(sum(a['target'] for a in adm.values()), ','),
                format(sum(a['vacc'] for a in adm.values()), ',')))
    return adm, icm, meta, noc, ndnew, ev, rep


def crlf(s):
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def rep(v, old, new, tag):
    n = v.text.count(old)
    v.require(n == 1, '%s: expected 1 occurrence, found %d' % (tag, n))
    v.text = v.text.replace(old, new, 1)
    v.changes.append(tag)


CAP_SVO = """  const SM=cqMeta(lab);
  el('capSVO').textContent=((SM&&SM.svUc)?'Source: IDIMS ICM \\u203a Supervisor Monitoring export, one row per UC':'Source: EOC portal, ICM \\u203a Supervisor Monitoring, district wise')+(SM?' \\u2014 campaign day '+SM.day+', read '+SM.asof:'')+'. Each column is the percentage '+((SM&&SM.svUc)?'the export':'the portal')+' reports for that checklist item'+((SM&&SM.svUc)?'; each district is the unweighted mean of its UC rows':'')+'. The bold bottom line is the unweighted mean of the '+SV.length+' districts in view, because '+((SM&&SM.svUc)?'the export publishes UC rows without the number of checklists behind them, so the district is a reading of its UCs':'the portal publishes these shares without the number of checklists behind them \\u2014 it is a reading of the districts, not a checklist-weighted rate')+'.';"""

TADMO = """ const AD=cqAdm(lab)||{}, AM1=cqMeta(lab)||{}, HHADM=!!AM1.admHh;
 const AR=R.filter(r=>AD[r.d]).map(r=>{const a=AD[r.d];return {d:r.d,dv:r.dv,kidsHH:a.kidsHH,housesP:a.housesP,housesV:a.housesV,target:a.target,vacc:a.vacc,cov:a.cov,na:a.na,ref:a.ref,missed:a.missed,mobile:a.mobile,waste:a.waste};}).sort((a,b)=>(b.cov||0)-(a.cov||0));
 if(el('cardAdmO'))el('cardAdmO').style.display=AR.length?'':'none';
 if(AR.length){
  const has=K=>AR.some(x=>x[K]!=null&&x[K]!=='');
  const HKC=has('kidsHH'), HHP=has('housesP'), HHV=has('housesV'), HMB=has('mobile'), HWS=has('waste');
  const atSum={}; ['kidsHH','housesP','housesV','target','vacc','na','ref','missed','mobile'].forEach(k=>atSum[k]=AR.reduce((a,x)=>a+(x[k]||0),0));
  const atTot={cell:{d:esc('Total \\u2014 '+pptScope())}};
  ['kidsHH','housesP','housesV','target','vacc','na','ref','missed','mobile'].forEach(k=>{atTot.cell[k]=fmt(atSum[k]);});
  atTot.cell.cov=atSum.target?ciR1(atSum.vacc/atSum.target*100)+'%':'\\u2013'; atTot.cell.waste='\\u2013';
  const cols=[{k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'}];
  if(HKC)cols.push({k:'kidsHH',l:'Target children (HH)',n:1,f:x=>x.kidsHH==null?'\\u2013':fmt(x.kidsHH)});
  if(HHP)cols.push({k:'housesP',l:'Houses planned',n:1,f:x=>x.housesP==null?'\\u2013':fmt(x.housesP)});
  if(HHV)cols.push({k:'housesV',l:'Houses visited',n:1,f:x=>x.housesV==null?'\\u2013':fmt(x.housesV)});
  cols.push({k:'target',l:HHADM?'HH target (planning)':'Overall target',n:1,f:x=>x.target==null?'\\u2013':fmt(x.target)});
  cols.push({k:'vacc',l:HHADM?'Household children vaccinated':'Vaccinated',n:1,f:x=>x.vacc==null?'\\u2013':fmt(x.vacc)},
   {k:'cov',l:'Coverage %',n:1,f:x=>x.cov==null?'\\u2013':ciR1(x.cov)+'%'},
   {k:'na',l:'Still NA',n:1,f:x=>x.na==null?'\\u2013':fmt(x.na)},{k:'ref',l:'Still refusing',n:1,f:x=>x.ref==null?'\\u2013':fmt(x.ref)},{k:'missed',l:'Still missed',n:1,f:x=>x.missed==null?'\\u2013':fmt(x.missed)});
  if(HMB)cols.push({k:'mobile',l:'Mobile children',n:1,f:x=>x.mobile==null?'\\u2013':fmt(x.mobile)});
  if(HWS)cols.push({k:'waste',l:'Wastage %',n:1,f:x=>x.waste==null?'\\u2013':ciR1(x.waste)});
  drawTable('tAdmO',cols,AR,'cov',-1,null,atTot);
  el('cntAdmO').textContent=AR.length+' districts \\u00b7 admin coverage';
  const AM=cqMeta(lab);
  el('capAdmO').textContent=HHADM?('Source: EOC Reports, summary reported coverage export for '+lab+' (province KP, district view)'+(AM?' \\u2014 campaign day '+AM.day+', read '+AM.asof:'')+'. Household target (planning) and household children vaccinated are the export\\u2019s own columns, so coverage is the portal\\u2019s percent among the household target. Still missed is the export\\u2019s own total (still NA, still refusing and still left over). Coverage is shown unbanded because it is a campaign-day reading, not a final result.'):('Source: EOC portal, Campaign Coverage district summary for '+lab+(AM?' \\u2014 campaign day '+AM.day+', read '+AM.asof:'')+'. Target children (HH) is the household-reach target and overall target is the portal target behind the coverage %; still missed is the portal total (still NA, still refusing and not reached). Coverage is shown unbanded because it is a campaign-day reading, not a final result.');
  el('btnAdmOcsv').onclick=()=>{
   const hd=['District','Division'];
   if(HKC)hd.push('Target children (HH)'); if(HHP)hd.push('Houses planned'); if(HHV)hd.push('Houses visited');
   hd.push(HHADM?'HH target (planning)':'Overall target',HHADM?'Household children vaccinated':'Vaccinated','Coverage %','Still NA','Still refusing','Still missed');
   if(HMB)hd.push('Mobile children'); if(HWS)hd.push('Wastage %');
   cqCSV('Admin_coverage_'+lab,hd,AR.map(x=>{const a=[x.d,x.dv];
    if(HKC)a.push(x.kidsHH); if(HHP)a.push(x.housesP); if(HHV)a.push(x.housesV);
    a.push(x.target,x.vacc,rnd(x.cov),x.na,x.ref,x.missed);
    if(HMB)a.push(x.mobile); if(HWS)a.push(rnd(x.waste)); return a;}));};"""

NDCOV_FN = """function renderNDCOV(){
 const C=(typeof NDCOV!=='undefined'&&NDCOV)||null;
 if(!el('cardNDCOV'))return;
 if(!C||!(C.d||[]).length){el('cntNDCOV').textContent='no coverage snapshot loaded';el('ndcovHint').textContent='';el('tNDCOV').innerHTML='';el('capNDCOV').textContent='';return;}
 const R=C.d.map(a=>({d:a[0],dv:a[1],mp:a[2],tg:a[3],v:a[4],hp:a[5],hv:a[6],hh:a[7],ac:a[8],uc:a[9]}));
 const HH=!!C.hh;
 const n=R.length, filed=R.filter(r=>r.v>0).length;
 const tv=R.reduce((a,r)=>a+r.v,0), tt=R.reduce((a,r)=>a+r.tg,0), tm=R.reduce((a,r)=>a+r.mp,0);
 const thp=R.reduce((a,r)=>a+(r.hp||0),0), thv=R.reduce((a,r)=>a+(r.hv||0),0), thd=R.reduce((a,r)=>a+(r.hh||0),0), tha=R.reduce((a,r)=>a+(r.ac||0),0);
 const hasP=R.some(r=>r.hp!=null), hasV=R.some(r=>r.hv!=null), hasC=R.some(r=>r.hh!=null||r.ac!=null);
 const den=HH?tm:tt, pct=den?tv/den*100:null;
 el('ndcovHint').innerHTML=HH?('<b>'+esc(C.camp||'NID Dec-26')+'</b> household children vaccinated as districts file them to <b>EOC Reports</b> (summary reported coverage export), read <b>'+esc(C.read||C.asof)+'</b> \\u2014 <b>'+filed+' of '+n+'</b> districts carry a figure so far. A day-1 point-in-time snapshot, not a closed round.'):('<b>'+esc(C.camp||'NID Dec-26')+'</b> coverage as districts file it to <b>EOC Reports</b> (summary reported coverage), read <b>'+esc(C.read||C.asof)+'</b> \\u2014 <b>'+filed+' of '+n+'</b> districts carry a vaccination figure so far. A day-1 point-in-time snapshot, not a closed round.');
 el('ndc1').innerHTML='<b>'+fmt(tv)+'</b>';
 el('ndc1s').textContent=HH?'household children vaccinated across the province':'children vaccinated across the province';
 el('ndc2').innerHTML=pct==null?'\\u2013':'<b>'+pct.toFixed(2)+'%</b>';
 el('ndc2s').textContent=(HH?'of the household target (':'of the report\\u2019s overall target (')+fmt(den)+')';
 if(el('ndc1l'))el('ndc1l').textContent=HH?'Household children vaccinated':'Children vaccinated';
 if(el('ndc2l'))el('ndc2l').textContent=HH?'% of household target':'% of overall target';
 el('ndc3').innerHTML='<b>'+filed+'</b> / '+n;
 el('ndc3s').textContent='districts with a figure filed';
 if(el('ndc4l'))el('ndc4l').textContent=(HH&&C.ucs)?'UCs in the district file':'Houses visited';
 el('ndc4').innerHTML='<b>'+fmt((HH&&C.ucs)?C.ucs:thv)+'</b>';
 el('ndc4s').textContent=(HH&&C.ucs)?('UCs the export maps for this round \\u00b7 household target '+fmt(tm)):('houses visited of '+fmt(thp)+' planned in the MP');
 const zero='<span class="cnt">0</span>';
 const pcol=x=>{const dd=HH?x.mp:x.tg;return dd?x.v/dd*100:-1;};
 const cols=[
  {k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'},
  {k:'dv',l:'Division'},
  {k:'mp',l:HH?'HH target (planning)':'MP target',n:1,f:x=>fmt(x.mp)}
 ];
 if(!HH)cols.push({k:'tg',l:'Overall target',n:1,f:x=>fmt(x.tg)});
 cols.push({k:'v',l:HH?'Household children vaccinated':'Vaccinated',n:1,f:x=>x.v?fmt(x.v):zero});
 cols.push({k:'p',l:HH?'% of HH target':'% of overall',n:1,f:x=>pcol(x)<0?'\\u2013':pcol(x).toFixed(2)+'%',sv:pcol});
 if(hasP)cols.push({k:'hp',l:'Houses planned',n:1,f:x=>x.hp==null?'\\u2013':fmt(x.hp)});
 if(hasV)cols.push({k:'hv',l:'Houses visited',n:1,f:x=>x.hv==null?'\\u2013':fmt(x.hv)});
 if(hasC)cols.push({k:'hh',l:'Vaccinated on HH campaign days',n:1,f:x=>x.hh?fmt(x.hh):zero},{k:'ac',l:'Vaccinated on campaign days (all)',n:1,f:x=>x.ac?fmt(x.ac):zero});
 if(HH&&C.ucs)cols.push({k:'uc',l:'UCs',n:1,f:x=>x.uc==null?'\\u2013':fmt(x.uc)});
 const tot={cell:{d:esc('Total \\u2014 '+n+' districts'),dv:'',mp:fmt(tm),tg:fmt(tt),v:fmt(tv),p:pct==null?'\\u2013':pct.toFixed(2)+'%'}};
 if(hasP)tot.cell.hp=fmt(thp);
 if(hasV)tot.cell.hv=fmt(thv);
 if(hasC){tot.cell.hh=fmt(thd);tot.cell.ac=fmt(tha);}
 if(HH&&C.ucs)tot.cell.uc=fmt(C.ucs);
 drawTable('tNDCOV',cols,R,'v',-1,null,tot);
 el('cntNDCOV').textContent=n+' districts \\u00b7 day 1 \\u00b7 read '+esc(C.read||C.asof);
 el('capNDCOV').textContent=HH?('Source: EOC Reports, Summary reported coverage export (campaign DEC-26-1, NID DEC 26; province KP, district view), exported '+C.read+'. Household children vaccinated and the household target (planning) are the export\\u2019s own columns, so the percent here is the portal\\u2019s % among household target. '+filed+' of '+n+' districts carry a figure: '+fmt(tv)+' household children of '+fmt(tm)+' ('+(pct==null?'\\u2013':pct.toFixed(2)+'%')+'). A zero means the district\\u2019s row has filed nothing yet, not measured zero coverage. Peshawar and Khyber run the extended 0\\u201310 year age band this round; every other district runs the usual under-5 band.'):('Source: EOC Reports, Summary reported coverage (campaign DEC-26-1, NID DEC 26; province KP, district view), read '+C.read+'. The report\\u2019s Export endpoint returns only the KP aggregate row, so these rows were scraped from the portal\\u2019s district view. '+filed+' of '+n+' districts carry a vaccination figure: '+fmt(tv)+' children of the report\\u2019s '+fmt(tt)+' overall target ('+(pct==null?'\\u2013':pct.toFixed(2)+'%')+'). Overall Target is the report\\u2019s own column; its MP target column is still the 0\\u201311 and 12\\u201359 month bands, and neither is the NID tab\\u2019s administrative plan target. A zero means the district\\u2019s row still prints zero in the portal \\u2014 on day 1 that is a district that has not filed yet, not measured zero coverage. Peshawar and Khyber run the extended 0\\u201310 year age band this round; every other district runs the usual under-5 band.');
 el('btnNDCOVcsv').onclick=()=>{
  const hd=['District','Division',HH?'HH target (planning)':'MP target'];
  if(!HH)hd.push('Overall target');
  hd.push(HH?'Household children vaccinated':'Children vaccinated',HH?'% of HH target':'% of overall target');
  if(hasP)hd.push('Houses planned (MP)'); if(hasV)hd.push('Houses visited'); if(hasC)hd.push('Vaccinated on HH campaign days','Vaccinated on campaign days (all)'); if(HH&&C.ucs)hd.push('UCs');
  const rows=R.map(r=>{const a=[r.d,r.dv,r.mp]; if(!HH)a.push(r.tg); a.push(r.v,pcol(r)<0?'':Math.round(pcol(r)*100)/100); if(hasP)a.push(r.hp==null?'':r.hp); if(hasV)a.push(r.hv==null?'':r.hv); if(hasC)a.push(r.hh,r.ac); if(HH&&C.ucs)a.push(r.uc==null?'':r.uc); return a;});
  cqCSV('NID_Dec-26_day1_coverage_district',hd,rows,'_KP');};
}"""


def apply_all(cfg, vs, adm, icm, meta, noc, ndnew, ev):
    icmdd = srcutil.dumps(ev)
    for v in vs:
        # ---- payloads -------------------------------------------------------
        cq = const(v, 'CQ')
        camps = [c for c in cq['camps'] if c.get('v') != CAMP]
        camps.insert(0, {'v': CAMP, 'l': LABEL})
        cq['camps'] = camps
        cq.setdefault('adm', {})[CAMP] = adm
        cq.setdefault('icm', {})[CAMP] = icm
        cq.setdefault('meta', {})[CAMP] = meta
        cq['asof'] = '2026-12-12'
        dashpatch.swap_payload(v, 'CQ', srcutil.dumps(cq))

        dashpatch.swap_payload(v, 'NDCOV', srcutil.dumps(ndnew))

        nd = const(v, 'NOCD')
        if 'SNID Nov 2026' in nd['camps'] and not nd['camps']['SNID Nov 2026'].get('asof'):
            nd['camps']['SNID Nov 2026']['asof'] = '11-Nov-2026'
        camps2 = {'NID Dec 26': noc}
        for k, o in nd['camps'].items():
            if k != 'NID Dec 26':
                camps2[k] = o
        nd['camps'] = camps2
        nd['asof'] = '2026-12-12'
        dashpatch.swap_payload(v, 'NOCD', srcutil.dumps(nd))

        # ---- ICMDD const + ICUCM map after the ICMDN literal ----------------
        i, e = dashpatch.payload_span(v.text, 'ICMDN')
        if 'const ICMDD = ' in v.text:
            j, k = dashpatch.payload_span(v.text, 'ICMDD')
            v.text = v.text[:j] + icmdd + v.text[k:]
            v.changes.append('ICMDD payload replaced')
        else:
            v.text = v.text[:e + 1] + crlf(
                '\nconst ICMDD = %s;\nconst ICUCM = {"NOV-26-1":ICMDN,"DEC-26-1":ICMDD};' % icmdd
            ) + v.text[e + 1:]
            v.changes.append('ICMDD + ICUCM inserted')
        v.require(v.text.count('const ICUCM = ') == 1, 'ICUCM map not unique')

        # ---- UC-wise source selects by round --------------------------------
        old_src = ("function ciUCsrc(){try{if(typeof ICMDN!=='undefined'&&ICMDN&&typeof cqScopeR==='function')"
                   "{const C=(CQ.camps||[])[CQI];if(C&&C.v===ICMDN.v){if(!ICMDN._u){const k=ICMDN.k;"
                   "ICMDN._u=ICMDN.u.map(a=>{const o={};k.forEach((x,i)=>o[x]=a[i]);return o;});}"
                   "return {D:ICMDN,U:ICMDN._u};}}}catch(e){}return {D:ICMD,U:ICMU};}")
        new_src = ("function ciUCsrc(){try{if(typeof ICUCM!=='undefined'&&typeof cqScopeR==='function')"
                   "{const C=(CQ.camps||[])[CQI],D=C&&ICUCM[C.v];if(D){if(!D._u){const k=D.k;"
                   "D._u=D.u.map(a=>{const o={};k.forEach((x,i)=>o[x]=a[i]);return o;});}"
                   "return {D:D,U:D._u};}}}catch(e){}return {D:ICMD,U:ICMU};}")
        rep(v, old_src, new_src, 'ciUCsrc -> ICUCM')

        # ---- per-round monitor read date ------------------------------------
        rep(v, "(NOCD.asof||", "(NC.asof||NOCD.asof||", 'capOVO per-round asof')

        # ---- source lines / captions ----------------------------------------
        rep(v,
            "'Source: EOC portal, ICM \u203a Intra Campaign Monitoring (Cluster), district wise \u2014 the operational-issue % is",
            "(MM&&MM.ucIcm?'Source: IDIMS ICM HH cluster export, UC wise, rolled up to district':'Source: EOC portal, ICM \u203a Intra Campaign Monitoring (Cluster), district wise')+' \u2014 the operational-issue % is",
            'capCIO source by round')
        i = v.text.find("  const SM=cqMeta(lab)")
        v.require(i > 0, 'capSVO statement missing')
        j = v.text.find("checklist-weighted rate')+'.';", i)
        v.require(j > 0, 'capSVO tail missing')
        j += len("checklist-weighted rate')+'.';")
        v.require(v.text[i:j].count('capSVO') == 1, 'capSVO span wrong')
        v.text = v.text[:i] + crlf(CAP_SVO) + v.text[j:]
        v.changes.append('capSVO per-UC wording')

        # ---- admin table: null-safe, household labels ------------------------
        i = v.text.find(' const AD=cqAdm(lab)||{};')
        v.require(i > 0, 'tAdmO block missing')
        jo = v.text.find('AR.map(x=>[x.d,x.dv,x.kidsHH', i)
        v.require(jo > 0, 'tAdmO csv missing')
        j = v.text.find('rnd(x.waste)]));', jo) + len('rnd(x.waste)]));')
        v.text = v.text[:i] + crlf(TADMO) + v.text[j:]
        v.changes.append('tAdmO null-safe household columns')

        # ---- coverage card ---------------------------------------------------
        i = v.text.find('function renderNDCOV(){')
        v.require(i > 0, 'renderNDCOV missing')
        j = v.text.find('\r\n}\r\n// ---------- NID Dec-26 readiness', i)
        v.require(j > 0, 'renderNDCOV end missing')
        v.text = v.text[:i] + crlf(NDCOV_FN) + v.text[j + 3:]
        v.changes.append('renderNDCOV household basis')

        for lab, new in (
            ('<div class="kl">Children vaccinated</div>', '<div class="kl" id="ndc1l">Children vaccinated</div>'),
            ('<div class="kl">% of overall target</div>', '<div class="kl" id="ndc2l">% of overall target</div>'),
            ('<div class="kl">Districts filed</div>', '<div class="kl" id="ndc3l">Districts filed</div>'),
            ('<div class="kl">Houses visited</div>', '<div class="kl" id="ndc4l">Houses visited</div>'),
        ):
            rep(v, lab, new, 'kpi label id')

        # ---- campaign history graft -----------------------------------------
        rep(v, "' Grey marks NID DEC 2026, still filing \\u2014 its coverage is the day-1 district feed, not a closed round.'",
            "' Grey marks NID DEC 2026, still filing \\u2014 its coverage is the day-1 household feed (household children vaccinated over the household target), not a closed round.'",
            'chart grey caption')

        v.require(v.count('function renderNDCOV(){') == 1, 'renderNDCOV duplicated')
        v.require('const ICMDD = ' in v.text and v.text.count('const ICMDD = ') == 1, 'ICMDD duplicated')


def main(dry=False):
    cfg, vs = dashpatch.load_variants()
    v0 = vs[0]
    cq = const(v0, 'CQ')
    ndcov = const(v0, 'NDCOV')
    adm, icm, meta, noc, ndnew, ev, rep = build(cq, ndcov)
    for line in rep:
        print(line)
    if dry:
        out = {'adm': adm, 'icm': icm, 'meta': meta, 'noc': noc, 'ndcov': ndnew, 'icmdd': ev}
        p = os.path.join(HERE, 'out', 'dec1212_payload.json')
        if not os.path.isdir(os.path.dirname(p)):
            os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print('WROTE', p)
        return
    apply_all(cfg, vs, adm, icm, meta, noc, ndnew, ev)
    for v in vs:
        print(v.rel, 'delta', v.delta(), v.changes)
    dashpatch.write_variants(vs)
    print('OK patch_icm_dec1212')


if __name__ == '__main__':
    main('--dry' in sys.argv)
