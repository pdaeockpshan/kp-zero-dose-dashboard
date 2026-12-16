# -*- coding: utf-8 -*-
"""Patch the trigger UI labelling in the master index.html (16-Dec-2026 round).

Owner report: every MPQA trigger has been answered by the concerned districts, yet the
dashboard still reads as "55 triggers". The published const TRIG already carries
feedback == flagged (48/7/55/55), so the data is right and the labelling is wrong:

  * the home chip pill says "Current" for a fully answered trigger;
  * the admin chip claims "no feedback logged - 165 pending" although the portal keeps
    no feedback field for that trigger at all;
  * pendTrig prints a Pending column, a "pending" subtitle and a "pendency" CSV for both;
  * ptfAsks calls the 55 flagged UCs "assigned UCs" (assigned is the MPQA sample, a
    different number) and closes with "close the remaining 0 in 0 districts";
  * the home caption still says the ICM and admin triggers "are awaited", which the
    16-Dec read disproved - all three tables print on NID Dec-26.

Only strings and the pill/bar CSS change. Every figure stays derived from TRIG.
No publishing performed.
"""
import io
import os
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, 'index.html')

# (label, old, new) - each old must appear exactly once.
EDITS = [
    ('css-pill-states',
     ".tbPill.old{color:#64748b;background:#eef2f6;border-color:#dde3ea}.tbPill.old i{display:none}",
     ".tbPill.old{color:#64748b;background:#eef2f6;border-color:#dde3ea}.tbPill.old i{display:none}\n"
     ".tbPill.done{color:#047857;background:#ecfdf5;border-color:#a7f3d0}.tbPill.done i{animation:none}\n"
     ".tbPill.na{color:#64748b;background:#eef2f6;border-color:#dde3ea}.tbPill.na i{display:none}"),
    ('css-bar-flat',
     ".tbBar i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,color-mix(in srgb,var(--tc) 65%,#fff),var(--tc))}",
     ".tbBar i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,color-mix(in srgb,var(--tc) 65%,#fff),var(--tc))}\n"
     ".tbBar.flat i{background:repeating-linear-gradient(135deg,#dbe2ea 0 5px,#f1f4f8 5px 10px)}"),
    ('trigfb-register',
     "const PENDTABS=[['mpqa','MPQA trigger'],['icm','ICM trigger'],['admin','Admin coverage'],['neap','NEAP readiness']];",
     "const PENDTABS=[['mpqa','MPQA trigger'],['icm','ICM trigger'],['admin','Admin coverage'],['neap','NEAP readiness']];\n"
     "// Which trigger tables carry a feedback field in the portal at all. The admin coverage\n"
     "// trigger has none, so its pendency is not measurable - only its flagged register is.\n"
     "const TRIGFB={mpqa:1,icm:1};"),
    ('pend-flags',
     "const T=t.tot,pend=T[2]-T[3],rows=[];",
     "const T=t.tot,pend=T[2]-T[3],hasFb=!!TRIGFB[t.id],rows=[];"),
    ('pend-sub',
     "const sub='<b>'+fmt(T[2])+'</b> UCs met the trigger: '+esc(t.cols[0])+' <b>'+fmt(T[0])+'</b>, '+esc(t.cols[1])+' <b>'+fmt(T[1])+'</b> · <b>'+fmt(T[3])+'</b> '+(T[3]?'with trigger feedback':'trigger feedback logged')+' · <b>'+fmt(pend)+'</b> pending · '+esc(t.camp)+', portal read '+ad+(TRIG.day?' · portal Day '+TRIG.day+' selection':'');",
     "const sub='<b>'+fmt(T[2])+'</b> UCs met the trigger: '+esc(t.cols[0])+' <b>'+fmt(T[0])+'</b>, '+esc(t.cols[1])+' <b>'+fmt(T[1])+'</b> · '+(hasFb?'<b>'+fmt(T[3])+'</b> with trigger feedback · '+(pend>0?'<b>'+fmt(pend)+'</b> pending':'<b>all feedback filed</b>'):'the portal keeps no feedback field for this trigger')+' · '+esc(t.camp)+', portal read '+ad+(TRIG.day?' · portal Day '+TRIG.day+' selection':'');"),
    ('pend-cap',
     "+(t.id==='mpqa'?' The two flag columns are the same counts as the MPQA card on the Pre-campaign readiness tab.':'');",
     "+(t.id==='mpqa'?' The two flag columns are the same counts as the MPQA card on the Pre-campaign readiness tab.':'')+(hasFb?(pend?'':' Every flagged UC carries trigger feedback in the portal on this read, so nothing is pending on this trigger.'):' The portal keeps no feedback field for this trigger, so no pendency can be reported - the table is the flagged register only.');"),
    ('pend-title',
     "return {title:t.l+' — pendency by district',sub:sub,cap:cap,",
     "return {title:t.l+' — '+(hasFb?(pend?'pendency by district':'feedback by district'):'flagged UCs by district'),sub:sub,cap:cap,"),
    ('pend-col-f',
     "{k:'f',l:'Feedback',n:1,tt:'Trigger feedback entered in the portal for those UCs'},",
     "...(hasFb?[{k:'f',l:'Feedback',n:1,tt:'Trigger feedback entered in the portal for those UCs'}]:[]),"),
    ('pend-col-p',
     "{k:'p',l:'Pending',n:1,tt:'Flagged UCs with no trigger feedback yet',f:x=>pendZero(x.p,true)}],",
     "...(hasFb?[{k:'p',l:'Pending',n:1,tt:'Flagged UCs with no trigger feedback yet',f:x=>pendZero(x.p,true)}]:[])],"),
    ('pend-csv-head',
     "csv:['EOC '+t.l+' pendency '+t.camp+(TRIG.day?' portal Day '+TRIG.day:''),['District',t.cols[0],t.cols[1],'Flagged UCs','Feedback','Pending feedback'],",
     "csv:['EOC '+t.l+' '+(hasFb?(pend?'pendency':'feedback'):'flagged UCs')+' '+t.camp+(TRIG.day?' portal Day '+TRIG.day:''),['District',t.cols[0],t.cols[1],'Flagged UCs'].concat(hasFb?['Feedback','Pending feedback']:[]),"),
    ('pend-csv-rows',
     "rows.map(r=>[r.d,r.a,r.b,r.t,r.f,r.p]).concat([['KP total',T[0],T[1],T[2],T[3],pend]])]};",
     "rows.map(r=>[r.d,r.a,r.b,r.t].concat(hasFb?[r.f,r.p]:[])).concat([['KP total',T[0],T[1],T[2]].concat(hasFb?[T[3],pend]:[])])]};"),
    ('neap-sub',
     "MPQA reports not filed · <b>'+fmt(PN)+'</b> MPQA trigger feedbacks pending · NEAP of ",
     "MPQA reports not filed · '+(PN?'<b>'+fmt(PN)+'</b> MPQA trigger feedbacks pending':'all MPQA trigger feedbacks filed')+' · NEAP of "),
    ('chip-flags',
     "const T=t.tot,pend=T[2]-T[3],nD=Object.keys(t.d).filter(d=>t.d[d][2]>0).length;",
     "const T=t.tot,pend=T[2]-T[3],hasFb=!!TRIGFB[t.id],nD=Object.keys(t.d).filter(d=>t.d[d][2]>0).length;"),
    ('chip-pill',
     '<span class="tbPill"><i></i>Current</span>',
     '<span class="tbPill\'+(hasFb?(pend?\'\':\' done\'):\' na\')+\'"><i></i>\'+(hasFb?(pend?\'Open\':\'Answered\'):\'Not tracked\')+\'</span>'),
    ('chip-bar',
     "<span class=\"tbBar\" role=\"img\" title=\"'+fmt(T[3])+' of '+fmt(T[2])+' flagged UCs have feedback · '+pc+'%\" aria-label=\"'+fmt(T[3])+' of '+fmt(T[2])+' flagged UCs have feedback\"><i style=\"width:'+pc+'%\"></i></span>",
     "<span class=\"tbBar'+(hasFb?'':' flat')+'\" role=\"img\" title=\"'+(hasFb?fmt(T[3])+' of '+fmt(T[2])+' flagged UCs have feedback · '+pc+'%':'The portal keeps no feedback field for this trigger')+'\" aria-label=\"'+(hasFb?fmt(T[3])+' of '+fmt(T[2])+' flagged UCs have feedback':'No portal feedback field for this trigger')+'\"><i style=\"width:'+(hasFb?pc:100)+'%\"></i></span>"),
    ('chip-foot',
     "'+(T[3]?fmt(T[3])+' feedbacked · <b>'+fmt(pend)+'</b> pending':'no feedback logged · <b>'+fmt(pend)+'</b> pending')+'",
     "'+(hasFb?(pend>0?fmt(T[3])+' feedbacked · <b>'+fmt(pend)+'</b> pending':'<b>'+fmt(T[3])+' of '+fmt(T[2])+'</b> feedbacked · nothing pending'):'flagged UCs only · no portal feedback field')+'"),
    ('ptfasks-mpqa',
     "A.push('MPQA: '+fmt(tot)+' assigned UCs sit below the 90% microplan benchmark ('+fmt(tg.tot[0])+' need improvement, '+fmt(tg.tot[1])+' serious) in '+Object.keys(tg.d||{}).length+' districts. Feedback is filed for '+fmt(fb)+'; close the remaining '+fmt(Math.max(0,tot-fb))+' in '+out.length+' districts before the round opens.');",
     "A.push('MPQA: '+fmt(tot)+' UCs sit below the 90% microplan benchmark ('+fmt(tg.tot[0])+' need improvement, '+fmt(tg.tot[1])+' serious) in '+Object.keys(tg.d||{}).length+' districts. '+(tot-fb<=0?'Trigger feedback is filed for all '+fmt(fb)+', so nothing is pending on this trigger.':fmt(fb)+' have trigger feedback; close the remaining '+fmt(Math.max(0,tot-fb))+' in '+out.length+' districts before the round opens.'));"),
    ('home-caption',
     "Click a trigger for the district table · MPQA is the NID Dec-26 round; ICM and admin post-campaign triggers for NID Dec-26 are awaited · feedback as entered so far · portal read",
     "Click a trigger for the district table · all three NID Dec-26 triggers are live: MPQA feedback is fully filed, ICM feedback is still arriving, and the admin coverage trigger has no portal feedback field · portal read"),
]

# What must not survive the patch, and what must appear.
GONE = ['no feedback logged · <b>', "' — pendency by district'",
        '<span class="tbPill"><i></i>Current</span>', "assigned UCs sit below"]
NEW_NEEDS = ["const TRIGFB={mpqa:1,icm:1};", "hasFb=!!TRIGFB[t.id]", ".tbPill.done{", ".tbPill.na{",
             ".tbBar.flat i{", "Answered", "Not tracked", "nothing pending", "all feedback filed"]


def read_crlf(path):
    with io.open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    crlf = text.count('\r\n')
    if text.count('\r') != crlf or text.count('\n') != crlf:
        raise SystemExit('ERR %s is not uniformly CRLF' % path)
    return text.replace('\r\n', '\n')


def write_crlf(path, text):
    if '\r' in text:
        raise SystemExit('ERR stray CR in %s' % path)
    blob = text.replace('\n', '\r\n')
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(blob)
    return blob


def main():
    text = read_crlf(MASTER)
    before = len(text)
    assert 'const TRIGFB' not in text, 'TRIGFB already present - patch is not idempotent'
    for name in ('TRIGFB', 'hasFb'):
        assert text.count(name) == 0, '%s collides with an existing name' % name

    sizes = []
    for label, old, new in EDITS:
        n = text.count(old)
        if n != 1:
            raise SystemExit('ERR anchor %s found %d times: %.90s' % (label, n, old))
        text = text.replace(old, new, 1)
        sizes.append((label, len(old), len(new)))
        assert text.count(new) >= 1, 'replacement %s not applied' % label

    for bad in GONE:
        assert bad not in text, 'unreplaced: %r' % bad
    for need in NEW_NEEDS:
        assert need in text, 'missing after patch: %r' % need
    assert text.count('hasFb=!!TRIGFB[t.id]') == 2, text.count('hasFb=!!TRIGFB[t.id]')
    assert text.count('TRIGFB') == 3, text.count('TRIGFB')
    assert text.count('.tbPill.done') == 2 and text.count('.tbPill.na') == 2
    assert text.count('tbBar flat') == 0 and text.count("tbBar'+(hasFb?'':' flat')") == 1

    stamp = time_stamp()
    bak = os.path.join(HERE, '_bak_index.html_before_trigui_%s.html' % stamp)
    shutil.copyfile(MASTER, bak)
    write_crlf(MASTER, text)

    check = read_crlf(MASTER)
    assert check == text
    grown = sum(n - o for _, o, n in sizes)
    blob = text.replace('\n', '\r\n').encode('utf-8')
    assert os.path.getsize(MASTER) == len(blob), 'file size != encoded payload'
    for label, o, n in sizes:
        print('  %-16s %+d chars' % (label, n - o))
    print('OK trigger labelling %d -> %d chars (+%d), backup %s'
          % (before, len(text), grown, os.path.basename(bak)))
    print('size %d bytes (was %d)' % (os.path.getsize(MASTER), os.path.getsize(bak)))
    print('No publishing performed.')


def time_stamp():
    import time
    return time.strftime('%Y%m%d_%H%M%S')


if __name__ == '__main__':
    main()
