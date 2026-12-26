# NID Dec-2026 is missing from the District map Campaign picker: hmAdvDist skipped every row
# without a covered figure, and that round files recorded only. Admits it, keeps the default on a
# covered round, and draws a recorded-count choropleth when a selection has no covered data.
import io, os, re, sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')
S = io.open(P, encoding='utf-8', newline='').read()
NL = '\r\n' if '\r\n' in S else '\n'

HELPERS = """function hmCovSel(){const s=Array.isArray(HMCamp.cov)?HMCamp.cov:[];return s.filter(k=>/^c[0-9]+$/.test(k)).map(k=>+k.slice(1));}
function hmCovCn(){let n=0;hmCovSel().forEach(i=>Object.values(hmAdvDist(i)).forEach(t=>n+=(t.u||0)));return n;}
function hmCovRec(){const G={},ids=hmCovSel(),N=ids.map(i=>hmCampName('c'+i));
 ids.forEach(i=>Object.entries(hmAdvDist(i)).forEach(([d,t])=>{const x=G[d]||(G[d]={r:0,u:0});x.r+=t.rn||0;x.u+=t.un||0;}));
 const K=Object.keys(G), T=K.reduce((n,d)=>n+G[d].r,0), U=K.reduce((n,d)=>n+G[d].u,0);
 const sm=ids.length===1?(ADV.sm[N[0]]||{}):{}, nm=esc(N.join(' + '));
 const bk=x=>!x||!x.r?'n':x.r>=2000?'x':x.r>=1000?'h':x.r>=500?'m':'l';
 hmGen({go:'hzd',cols:{x:'#7f1d1d',h:'#dc2626',m:'#f87171',l:'#fecaca',n:'#d1d5db'},val:d=>G[d],band:bk,
  tip:(d,x)=>x&&x.r?`<span class="v" style="color:#fca5a5">${fmt(x.r)} recorded</span><br>${pc(x.r/T*100)} of the """ + "round" + """ total \\u00b7 ${fmt(x.u)} UC returns`:'No UC returns in this read',
  title:`Zero dose recorded \\u00b7 ${nm}<small>${fmt(T)} children from ${fmt(U)} UC returns${sm.d?' \\u00b7 export '+esc(sm.d):''} \\u00b7 no covered figures are filed for this round yet, so the map counts recorded children, not vaccination</small>`,
  legend:[['x','2,000 or more recorded'],['h','1,000\\u20131,999'],['m','500\\u2013999'],['l','Under 500'],['n','No UC returns']],listTitle:'Most recorded zero dose',
  list:K.filter(d=>G[d].r).sort((a,b)=>G[b].r-G[a].r).map(d=>[d,fmt(G[d].r),bk(G[d])])});}
"""

E1_OLD = " rows.forEach(x=>{if(x[2]==null)return;const d=ADV.ds[ADV.u[x[0]][0]];const t=g[d]||(g[d]={r:0,c:0,u:0});t.c+=x[2]||0;t.r+=x[1]||0;t.u++;});"
E1_NEW = " rows.forEach(x=>{const d=ADV.ds[ADV.u[x[0]][0]];if(!d)return;const t=g[d]||(g[d]={r:0,c:0,u:0,rn:0,un:0});if(x[2]!=null){t.c+=x[2];t.r+=x[1]||0;t.u++;}if(x[1]!=null||x[2]!=null){t.rn+=x[1]||0;t.un++;}});"

E2_OLD = "if(HMM==='cov'){const o=[];for(let i=ADV.c.length-1;i>=0;i--){const g=hmAdvDist(i),ks=Object.keys(g);if(!ks.length)continue;let rp=0;ks.forEach(k=>rp+=g[k].r);if(!rp)continue;"
E2_NEW = "if(HMM==='cov'){const o=[];for(let i=ADV.c.length-1;i>=0;i--){const g=hmAdvDist(i),ks=Object.keys(g);if(!ks.length)continue;let rp=0;ks.forEach(k=>rp+=(g[k].rn!=null?g[k].rn:g[k].r));if(!rp)continue;"

E3_OLD = " if(m==='cov')return [o[0][0]];"
E3_NEW = (" if(m==='cov'){const cv=o.filter(x=>Object.values(hmAdvDist(+x[0].slice(1))).some(t=>t.u>0));\n"
          "  return [(cv[0]||o[0])[0]];}")

E4_OLD = '{const _rhm=renderHomeMap;'
E4_NEW = HELPERS.rstrip('\n').replace('\n', NL) + NL + '{const _rhm=renderHomeMap;'

E5_OLD = " _hmOne=()=>{if(HMNEW[HMM]){"
E5_NEW = (" _hmOne=()=>{if(HMM==='cov'&&!hmCovCn()){const k0=el('hMap').querySelector('#hMk');if(k0)k0.remove();"
          "try{el('hMAw').classList.remove('on');el('hMFw').classList.remove('on');}catch(e){}hmCovRec();return;}"
          "if(HMNEW[HMM]){")

EDITS = [('E1 hmAdvDist keeps recorded-only rows', E1_OLD, E1_NEW),
         ('E2 hmCampOpts admits recorded-only rounds', E2_OLD, E2_NEW),
         ('E3 campaign default stays on a covered round', E3_OLD, E3_NEW),
         ('E4 recorded-count map helpers', E4_OLD, E4_NEW),
         ('E5 dispatch on a covered-empty selection', E5_OLD, E5_NEW)]


def apply():
    if 'function hmCovRec()' in S:
        sys.exit('ABORT: already patched')
    s = S
    for label, old, new in EDITS:
        new = NL.join(new.replace('\r\n', '\n').split('\n'))
        if s.count(old) != 1:
            sys.exit('ABORT %s: %d matches' % (label, s.count(old)))
        s = s.replace(old, new)
        print('applied:', label)
    for n in ('hmCovSel', 'hmCovCn', 'hmCovRec'):
        c = len(re.findall(r'function %s\(' % n, s))
        if c != 1:
            sys.exit('ABORT: helper %s declared %d times' % (n, c))
    if len(re.findall(r'(?<!\r)\n', s)) != 0:
        sys.exit('ABORT: lone LF introduced')
    tmp = P + '.tmp_patch'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(tmp, P)
    print('written, delta %+d chars' % (len(s) - len(S)))


def gate():
    s = io.open(P, encoding='utf-8', newline='').read()
    norm = lambda t: NL.join(t.replace('\r\n', '\n').split('\n'))
    # E1 and E4 are superseded by the R1-R5 repairs, so only the untouched anchors plus every repair is asserted.
    miss = [lb for lb, _, nw in EDITS[1:3] + [EDITS[4]] + REPAIRS if norm(nw) not in s]
    if 'function hmCovRec()' not in s:
        miss.append('helpers')
    print('gate', 'FAIL ' + str(miss) if miss else 'PASS', 'len', len(s),
          'crlf', s.count('\r\n'), 'loneLf', len(re.findall(r'(?<!\r)\n', s)))


R1_OLD = "const t=g[d]||(g[d]={r:0,c:0,u:0,rn:0,un:0});if(x[2]!=null){t.c+=x[2];t.r+=x[1]||0;t.u++;}if(x[1]!=null||x[2]!=null){t.rn+=x[1]||0;t.un++;}"
R1_NEW = "const t=g[d]||(g[d]={r:0,c:0,u:0,rn:0,un:0,f:0});if(x[2]!=null){t.c+=x[2];t.r+=x[1]||0;t.u++;}if(x[1]!=null||x[2]!=null){t.rn+=x[1]||0;t.un++;if(x[1])t.f++;}"

R2_OLD = "const x=G[d]||(G[d]={r:0,u:0});x.r+=t.rn||0;x.u+=t.un||0;"
R2_NEW = "const x=G[d]||(G[d]={r:0,u:0,f:0});x.r+=t.rn||0;x.u+=t.un||0;x.f+=t.f||0;"

R3_OLD = " const K=Object.keys(G), T=K.reduce((n,d)=>n+G[d].r,0), U=K.reduce((n,d)=>n+G[d].u,0);"
R3_NEW = " const K=Object.keys(G), T=K.reduce((n,d)=>n+G[d].r,0), U=K.reduce((n,d)=>n+G[d].u,0), F=K.reduce((n,d)=>n+G[d].f,0);"

R4_OLD = "${fmt(x.u)} UC returns`:'No UC returns in this read'"
R4_NEW = "${fmt(x.f)} of ${fmt(x.u)} UCs filed`:'No UC returns in this read'"

R5_OLD = "${fmt(T)} children from ${fmt(U)} UC returns${sm.d?' \\u00b7 export '+esc(sm.d):''} \\u00b7 no covered figures are filed for this round yet, so the map counts recorded children, not vaccination"
R5_NEW = "${fmt(T)} children from ${fmt(F)} of ${fmt(U)} UC returns${sm.d?' \\u00b7 export '+esc(sm.d):''} \\u00b7 no covered figures are filed for this round yet, so the map counts recorded children \\u00b7 an unfiled UC writes 0, so every count is a floor"

REPAIRS = [('R1 filed-UC counter', R1_OLD, R1_NEW),
           ('R2 district filed sum', R2_OLD, R2_NEW),
           ('R3 KP filed total', R3_OLD, R3_NEW),
           ('R4 tooltip filed of total', R4_OLD, R4_NEW),
           ('R5 subtitle floor disclosure', R5_OLD, R5_NEW)]


def repair():
    s = S
    for label, old, new in REPAIRS:
        if new in s and old not in s:
            print('already repaired:', label)
            continue
        if s.count(old) != 1:
            sys.exit('ABORT %s: %d matches' % (label, s.count(old)))
        s = s.replace(old, new)
        print('repaired:', label)
    tmp = P + '.tmp_patch'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(tmp, P)
    print('written, delta %+d chars' % (len(s) - len(S)))


if __name__ == '__main__':
    if '--gate' in sys.argv:
        gate()
    elif '--repair' in sys.argv:
        repair()
    else:
        apply()
