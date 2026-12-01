"""Update the weekly surveillance report (the MSRM-format AFP Surveillance Update deck)
so it carries this week's virologic position: the 9-case WPV1 register and the November
environmental round, which the weekly AFP log does not itself contain.

Master-only: push_master propagates to the other three variants on the owner's publish.

The deck stays a weekly-log document: "data as of 18-Nov-2026" on the cover is the log's
own as-of and does not move. WPV1 and sewage figures are labelled as separate registers
and are never added to the AFP case counts.
"""
import os

import srcutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, 'index.html')

DETECT = ("  {const S=new Set(X.SC.ds),wv=(typeof WPV!=='undefined'&&WPV)?WPV.filter(r=>S.has(r.d)):[],"
          "es=(typeof ESD!=='undefined'&&ESD)?Object.entries(ESD).filter(([d])=>S.has(d)&&ESD[d]['2026']):[],"
          "esS=es.reduce((a,x)=>a+x[1]['2026'][0],0),esP=es.reduce((a,x)=>a+x[1]['2026'][1],0),"
          "ml=v=>{const p=String(v).split('-');return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+p[1]-1]+'-'+p[0].slice(2);},"
          "wl=wv.map(r=>String(r.mo||r.on)).sort().pop();\r\n")

COVER_OLD = ("  s.addText('AFP line list up to '+X.llasof+' \\u00b7 last case '+X.lastepid,"
             "{x:0.8,y:3.42,w:11.7,h:0.5,fontFace:F,fontSize:14,color:'B8CCE4'});\r\n")
COVER_NEW = COVER_OLD + DETECT + (
    "   if(wv.length||esS)s.addText('WPV1 '+n0(wv.length)+' cases in '+n0(new Set(wv.map(r=>r.d)).size)"
    "+' districts, last onset '+(wl?ml(wl):'\\u2013')+' \\u00b7 sewage to '"
    "+((typeof WMETA!=='undefined'&&WMETA.es_asof)||'latest')+': '+n0(esP)+' positive of '+n0(esS)"
    "+' samples'+(esS?' ('+p1(esP/esS*100)+'%)':''),{x:0.8,y:3.8,w:11.7,h:0.35,fontFace:F,fontSize:13,"
    "color:'D6E4F0'});}\r\n")

MASTER_Y_OLD = "y:3.95,w:11.7,h:0.4,fontFace:F,fontSize:13,color:'FBBF24'"
MASTER_Y_NEW = "y:4.18,w:11.7,h:0.4,fontFace:F,fontSize:13,color:'FBBF24'"

KPIS_OLD = "Pending classification',v:n0(X.L.cp[3]),vc:AMB}],4.5);"
KPIS_NEW = "Pending classification',v:n0(X.L.cp[3]),vc:AMB}],4.75);"

MSG_OLD = ("holds '+fmt(X.db.n)+' cases and '+fmt(X.db.zd)+' zero-dose children; the two counts are not "
           "reconciled.':''));\r\n")
MSG_NEW = MSG_OLD + DETECT + (
    " if(wv.length||esS)M.push('Polio detection, a separate register: '+fmt(wv.length)+' WPV1 cases in '"
    "+new Set(wv.map(r=>r.d)).size+' district(s) among the 2026 cases, last onset '"
    "+(wl?ml(wl):'\\u2013')+'; sewage surveillance to '"
    "+((typeof WMETA!=='undefined'&&WMETA.es_asof)||'the latest read')+' found '+fmt(esP)+' positives in '"
    "+fmt(esS)+' samples'+(esS?' ('+p1(esP/esS*100)+'%)':'')+'.');}\r\n")

MONTH_OLD = ("  lch(s,['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],"
             "X.MM.ys.map((y,i)=>({name:String(y),data:X.MM.a[i]})),"
             "{x:0.5,y:1.3,w:12.3,h:5.3,title:'AFP cases by month, 2023\\u20132026'});}\r\n")

SLIDE = (
    " // 5b virologic detection\r\n"
    " {const s=base('Polio detection \\u2014 WPV1 and the environment',"
    "'EOC case line list and environmental surveillance \\u00b7 '+X.SC.name);\r\n"
    "  const S=new Set(X.SC.ds),wv=(typeof WPV!=='undefined'&&WPV)?WPV.filter(r=>S.has(r.d)):[],"
    "es=(typeof ESD!=='undefined'&&ESD)?Object.entries(ESD).filter(([d])=>S.has(d)&&ESD[d]['2026']):[];\r\n"
    "  const M3=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],mf=k=>{const p=k.split('-');return M3[+p[1]-1]+'-'+p[0].slice(2);},dn=k=>(typeof DNAME==='function'?DNAME(k):k);\r\n"
    "  const wd={}; wv.forEach(r=>{const k=String(r.mo||r.on).slice(0,7);(wd[r.d]=wd[r.d]||[]).push(k);});\r\n"
    "  const wc=Object.keys(wd).map(d=>({d,n:wd[d].length,on:Array.from(new Set(wd[d])).sort().map(mf).join(', ')})).sort((a,b)=>b.n-a.n);\r\n"
    "  const esS=es.reduce((a,x)=>a+x[1]['2026'][0],0),esP=es.reduce((a,x)=>a+x[1]['2026'][1],0),"
    "wl=wv.map(r=>String(r.mo||r.on)).sort().pop();\r\n"
    "  const esR=es.map(x=>({d:x[0],s:x[1]['2026'][0],p:x[1]['2026'][1]})).filter(r=>r.p>0)"
    ".sort((a,b)=>b.p-a.p||b.s-a.s);\r\n"
    "  kpis(s,[{l:'WPV1 cases 2026',v:n0(wv.length),s:'confirmed, EOC register',c:RED},"
    "{l:'Infected districts',v:n0(wc.length),s:'in this scope',c:RED},"
    "{l:'Last onset',v:wl?mf(wl):'\\u2013',s:wv.length?'latest case in this scope':'no case in this scope',fs:18},"
    "{l:'Sewage samples 2026',v:n0(esS),s:'environmental sites in scope'},"
    "{l:'Sewage positives',v:n0(esP),s:esS?p1(esP/esS*100)+'% of samples':'no sample in scope',c:AMB}],1.3);\r\n"
    "  table(s,['District','WPV1 cases','Onset month(s)'],wc.map(r=>[{t:dn(r.d),b:true},n0(r.n),r.on]),"
    "{x:0.5,y:2.8,w:6.0,colW:[2.7,1.2,2.1],fs:9,rh:0.26,left:true,empty:'No WPV1 case in this scope.'});\r\n"
    "  table(s,['District','Samples','Positive','%'],esR.slice(0,9).map(r=>[{t:dn(r.d),b:true},n0(r.s),n0(r.p),"
    "p1(r.s?r.p/r.s*100:0)+'%']),{x:6.75,y:2.8,w:6.05,colW:[2.8,1.1,1.05,1.1],fs:9,rh:0.26,left:true,"
    "empty:'No positive sewage sample in this scope.'});\r\n"
    "  note(s,'WPV1 counts are the EOC case line list by month of onset (the public build carries no exact date "
    "or EPID); the sewage series is the EOC environmental line list read to '+((typeof WMETA!=='undefined'&&WMETA.es_asof)"
    "||'the latest read')+'. Both are separate registers from the weekly AFP log and are never added to its case counts.',"
    "{x:0.5,y:5.62,w:12.3,h:0.9,fs:10,i:true});}\r\n")

ACT_OLD = "  if(!A.length)A.push('Indicators are within benchmarks"
ACT_NEW = (
    "  {const S=new Set(X.SC.ds),wv=(typeof WPV!=='undefined'&&WPV)?WPV.filter(r=>S.has(r.d)):[],"
    "es=(typeof ESD!=='undefined'&&ESD)?Object.entries(ESD).filter(([d])=>S.has(d)&&ESD[d]['2026']):[],"
    "esS=es.reduce((a,x)=>a+x[1]['2026'][0],0),esP=es.reduce((a,x)=>a+x[1]['2026'][1],0);\r\n"
    "   if(wv.length&&esP)A.push(n0(wv.length)+' WPV1 cases and '+n0(esP)+' positive sewage samples in '+n0(esS)"
    "+' samples this year \\u2014 map the positive sites against the case districts and keep the sampling schedule running.');}\r\n"
    + ACT_OLD)

PEND_OLD = ("  table(s,['District','Investigation (Complete)','FUP (Inadequate)','ERC'],X.pen.map(r=>[{t:r.d,b:true},"
            "{t:n0(r.p[0])},{t:n0(r.p[1])},{t:r.p[2]==null?'\\u2013':n0(r.p[2])}]),"
            "{x:0.5,y:1.4,w:8.6,colW:[3.0,2.0,1.9,1.7],fs:10,left:true,"
            "empty:'No pendency recorded in this scope \\u2014 keep the weekly follow-up going.'});\r\n"
            "  note(s,'As reported in the District Wise Pendency sheet of the weekly log. FUP = 60-day follow-up of "
            "inadequate-stool cases; ERC = expert review committee.',{x:0.5,y:5.6,w:11,h:0.6,fs:10,i:true});}\r\n")
PEND_NEW = ("  const pr=X.pen.map(r=>[{t:(typeof DNAME==='function'?DNAME(r.d):r.d),b:true},"
            "{t:n0(r.p[0])},{t:n0(r.p[1])},{t:r.p[2]==null?'\\u2013':n0(r.p[2])}]),hN=Math.ceil(pr.length/2),"
            "PO={fs:9,rh:0.26,left:true,empty:'No pendency recorded in this scope \\u2014 keep the weekly follow-up going.'};\r\n"
            "  table(s,['District','Investigation (Complete)','FUP (Inadequate)','ERC'],pr.slice(0,hN),"
            "Object.assign({x:0.5,y:1.4,w:6.0,colW:[2.4,1.3,1.25,1.05]},PO));\r\n"
            "  if(pr.length>hN)table(s,['District','Investigation (Complete)','FUP (Inadequate)','ERC'],pr.slice(hN),"
            "Object.assign({x:6.75,y:1.4,w:6.05,colW:[2.4,1.3,1.3,1.05]},PO));\r\n"
            "  note(s,'As reported in the District Wise Pendency sheet of the weekly log. FUP = 60-day follow-up of "
            "inadequate-stool cases; ERC = expert review committee.',{x:0.5,y:6.55,w:12.3,h:0.4,fs:9,i:true});}\r\n")

CARD_OLD = ("The monthly surveillance review deck in the MSRM house style: indicators 2022\u20132026, "
            "month-wise detection, OPV dose history of AFP cases, investigation pathway 2025 vs 2026, "
            "zero-dose AFP by district, pendency and actions. About 11 slides. Official weekly-log history "
            "and line-list analysis are retained; newer master figures are separately highlighted.")
CARD_NEW = ("The monthly surveillance review deck in the MSRM house style: indicators 2022\u20132026, "
            "month-wise detection, polio detection (WPV1 cases from the EOC case line list and environmental "
            "positives from the sewage line list), OPV dose history of AFP cases, investigation pathway 2025 vs "
            "2026, zero-dose AFP by district, pendency and actions. About 12 slides. Official weekly-log history "
            "and line-list analysis are retained; newer master figures are separately highlighted.")


def rep(t, old, new, tag):
    n = t.count(old)
    if n != 1:
        raise SystemExit('ABORT %s: anchor found %d times' % (tag, n))
    return t.replace(old, new)


def main():
    t = srcutil.read_text(MASTER)
    before = len(t)
    t = rep(t, COVER_OLD, COVER_NEW, 'cover')
    t = rep(t, MASTER_Y_OLD, MASTER_Y_NEW, 'cover-master-y')
    t = rep(t, KPIS_OLD, KPIS_NEW, 'cover-kpis-y')
    t = rep(t, MSG_OLD, MSG_NEW, 'msgs')
    t = rep(t, MONTH_OLD, MONTH_OLD + SLIDE, 'detection-slide')
    t = rep(t, PEND_OLD, PEND_NEW, 'pendency-two-col')
    t = rep(t, ACT_OLD, ACT_NEW, 'actions')
    t = rep(t, CARD_OLD, CARD_NEW, 'card')
    srcutil.write_text(MASTER, t)
    print('OK weekly-surv %+d chars (%d -> %d)' % (len(t) - before, before, len(t)))


if __name__ == '__main__':
    main()
