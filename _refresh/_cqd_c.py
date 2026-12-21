# -*- coding: utf-8 -*-
"""Stage C - front-page launch sticker: NID Dec-2026 -> NID Jan-2027, with no date stated.

Owner instruction: remove the NID Dec sticker from the front page and replace it with NID Jan 2027,
without mentioning a date, because the January dates are not communicated yet; the round is planned for
the latter half of January 2027. The Dec countdown keeps running on the concluded NID page itself.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import one, run  # noqa: E402

NL = chr(13) + chr(10)
CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_cap')
E = []


NOGUARD = {'nidTick decls', 'nidTick pre-start text', 'nidTick running text', 'nidTick concluded text', 'nidTick paint'}


def ed(label, old, new, cnt=1):
    E.append({'label': label, 'old': old, 'new': new, 'cnt': cnt, 'guard': label not in NOGUARD})


# ---------- hero chip + quick-link button (front page markup) ----------
ed('hNdChip markup',
   '  <span id="hNdChip" style="cursor:pointer" title="NID Dec-2026 countdown ' + chr(8212) + ' click to dismiss. '
   'The countdown and the district map stay available from the NID Dec-2026 button below and on the NID page.">'
   'NID Dec-2026 ' + chr(183) + ' starts 12 Dec ' + chr(183) + ' 8.16M children</span>',
   '  <span id="hNdChip" style="cursor:pointer" title="NID Jan-2027 is planned for the latter half of January 2027; '
   'the official dates are not communicated yet. Click to dismiss this chip ' + chr(8212) + ' the launch bubble opens from the button below.">'
   'NID Jan-2027 ' + chr(183) + ' latter half of January ' + chr(183) + ' dates awaited</span>')

ed('hNdPop button',
   '    <button class="hgo2" id="hNdPop" type="button" title="Countdown to NID Dec-2026 and a map of the 37 districts in scope">'
   '<span class="hi" data-ic="clock"></span>NID Dec-2026 countdown &amp; map</button>',
   '    <button class="hgo2" id="hNdPop" type="button" title="NID Jan-2027 ' + chr(8212) + ' planned for the latter half of January 2027, dates awaited. '
   'Opens the launch bubble, which also carries the concluded NID Dec-2026 plan as reference.">'
   '<span class="hi" data-ic="cal"></span>NID Jan-2027 ' + chr(183) + ' dates awaited</button>')

# ---------- launch bubble markup ----------
ed('bubble markup comment',
   '<!-- ============ NID Dec-2026 launch bubble: countdown + schematic scope map ============ -->',
   '<!-- ============ NID Jan-2027 launch bubble: dates awaited + concluded Dec-2026 scope map ============ -->')

ed('ndTitle markup',
   '<h3 id="ndTitle">NID Dec-2026 ' + chr(8212) + ' campaign countdown</h3>',
   '<h3 id="ndTitle">NID Jan-2027 ' + chr(8212) + ' upcoming round</h3>')

ed('ndCd static',
   '  <div class="sncd" id="ndCd"></div>',
   '  <div class="sncd" id="ndCd"><div class="cd wide"><b>Dates awaited</b><span>NID Jan-2027 is planned for the latter half of '
   'January 2027. The official notification has not been shared, so no countdown is shown.</span></div></div>'
   + NL +
   '  <div class="cap" style="margin:0 0 8px"><b>Reference below:</b> the concluded NID Dec-2026 plan as filed '
   + chr(8212) + ' not January-2027 figures.</div>')

ed('ndGo label', 'Open the NID Dec-2026 page', 'Open the concluded NID Dec-2026 page')

# ---------- nidTick: stop painting the December countdown onto the front page ----------
ed('nidTick decls', ' let h,b,chip;', ' let h,b;')
ed('nidTick pre-start text',
   "  b=d+' day'+(d===1?'':'s')+' to go';chip='starts in '+d+' day'+(d===1?'':'s')+' " + chr(183) + " 8.16M children';",
   "  b=d+' day'+(d===1?'':'s')+' to go';")
ed('nidTick running text',
   "  b='day '+day+' of '+n;chip='Day '+day+' of '+n;",
   "  b='day '+day+' of '+n;")
ed('nidTick concluded text',
   "  b='round concluded';chip='concluded';",
   "  b='round concluded';")
ed('nidTick paint',
   " paint('nidCd','nidDays');paint('ndCd','ndDays');" + NL +
   " const cc=el('hNdChip');if(cc){const t='NID Dec-2026 " + chr(183) + " '+chip;if(cc.textContent!==t)cc.textContent=t;}",
   " paint('nidCd','nidDays');")
ed('nidTick concluded card',
   'NID Dec-2026 ran 12' + chr(8211) + '18 Dec 2026 ' + chr(8212) + ' coverage and validation follow.',
   'NID Dec-2026 ran 12' + chr(8211) + '18 Dec 2026 ' + chr(8212) + ' the close-out coverage, ICM and zero-dose reads are in the campaign tabs.')

# the January bubble has no start date, so the December start-label helper goes with it
ed('nidStartLbl removed', NL.join([
   'function nidStartLbl(){',
   " const d=new Date(nidStartMs()+5*3600e3),M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];",
   " return ND_WC[d.getUTCDay()]+' '+d.getUTCDate()+'-'+M[d.getUTCMonth()]+'-'+d.getUTCFullYear();}"]) + NL,
   '')

# ---------- scope map provenance ----------
ed('ndMap aria-label',
   'districts in the NID Dec-2026 scope',
   'districts in the concluded NID Dec-2026 plan')
ed('ndMap caption',
   'Every district is in scope this round;',
   'Every district ran in NID Dec-2026;')

# ---------- nidPopOpen body ----------
ed('ndTitle JS',
   " el('ndTitle').textContent='NID Dec-2026 " + chr(8212) + " campaign countdown';",
   " el('ndTitle').textContent='NID Jan-2027 " + chr(8212) + " upcoming round';")

ed('ndSub JS', NL.join([
   " el('ndSub').innerHTML=R.length",
   "  ?'Starts <b>'+esc(nidStartLbl())+'</b> at midnight PKT and runs <b>'+ndDays()+' days</b> to 18-Dec " + chr(183) + " <b>'+R.length+' districts</b>, '"
   "+fmt(U)+' union councils and '+fmt(T)+' children are in the plan.'",
   "  :'Starts <b>'+esc(nidStartLbl())+'</b> at midnight PKT " + chr(183) + " the resource micro-plan has not been shared yet, so the scope figures are awaited.';"]),
   " el('ndSub').innerHTML='Planned for the <b>latter half of January 2027</b>. The official dates are not communicated yet, "
   "so this bubble carries no countdown; scope, targets and team counts fill in here once the notification and resource micro-plan are shared.';")

ed('ndKpis first label',
   "  [R.length?fmt(R.length):'" + chr(8211) + "','Districts in scope','whole province " + chr(183) + " all 37 KP districts'],",
   "  [R.length?fmt(R.length):'" + chr(8211) + "','Districts (Dec-2026 plan)',R.length?'whole province " + chr(183) + " all '+R.length+' KP districts':'plan not shared'],")

ed('ndCap JS', NL.join([
   " el('ndCap').textContent=R.length",
   "  ?fmt(F('teh'))+' tehsils and '+fmt(F('aic'))+' AICs also carry plan counts'+(n?' " + chr(183) + " micro-plan of '+n.asof:'')+'.'",
   "  :'';"]),
   NL.join([
   " el('ndCap').textContent=R.length",
   "  ?'Dec-2026 plan: '+fmt(F('teh'))+' tehsils and '+fmt(F('aic'))+' AICs also carry counts'+(n?' " + chr(183) + " micro-plan of '+n.asof:'')+'. The January-2027 micro-plan is not yet shared.'",
   "  :'';"]))

# ---------- the concluded NID Dec-2026 page keeps its own countdown, relabelled ----------
ed('NID page hint',
   '<div class="hint">NID Dec-2026 is the next round: <b>Saturday 12 December 2026</b>, whole KP. '
   '<b>Peshawar and Khyber</b> run the extended age band <b>0&ndash;10 years</b> this round; every other district runs the usual '
   '<b>under-5</b> band. The resource micro-plan is loaded below ' + chr(8212) + ' scope, targets and the team/staff matrix for every district.</div>',
   '<div class="hint">NID Dec-2026 ran <b>Saturday 12 to Friday 18 December 2026</b> across whole KP and has concluded '
   + chr(8212) + ' the close-out coverage, ICM, LQAS and zero-dose readings are in the campaign tabs. <b>Peshawar and Khyber</b> ran the extended '
   'age band <b>0&ndash;10 years</b> this round; every other district ran the usual <b>under-5</b> band. The resource micro-plan is '
   'loaded below as filed ' + chr(8212) + ' scope, targets and the team/staff matrix for every district.</div>')

ed('NID page status card',
   '<div class="card"><div class="kl">Days to start</div><div class="kv" id="nidDays" style="color:#7c3aed">&ndash;</div>'
   '<div class="ks">counted to midnight PKT on 12-Dec-2026</div></div>',
   '<div class="card"><div class="kl">Round status</div><div class="kv" id="nidDays" style="color:#7c3aed">&ndash;</div>'
   '<div class="ks">the round ran 12&ndash;18 Dec 2026</div></div>')

ed('NID countdown heading',
   '<h3 style="margin:0">Launch countdown</h3>',
   '<h3 style="margin:0">Round countdown</h3>')

ed('nidStLbl JS',
   " const L=el('nidStLbl'); if(L)L.textContent=R.length?'starts 12-Dec-2026':'';",
   " const L=el('nidStLbl'); if(L)L.textContent=R.length?'the round ran 12" + chr(8211) + "18 Dec 2026':'';")

GONE = ['NID Dec-2026 countdown', 'campaign countdown', 'NID Dec-2026 is the next round',
        'Days to start', 'nidStartLbl', '8.16M children', "paint('ndCd'", 'all 37 KP districts', 'let h,b,chip', "'+chip;"]
STAY = ['NID Jan-2027 ' + chr(183) + ' latter half of January ' + chr(183) + ' dates awaited',
        'NID Jan-2027 ' + chr(183) + ' dates awaited',
        'NID Jan-2027 ' + chr(8212) + ' upcoming round',
        'Open the concluded NID Dec-2026 page',
        'Reference below:',
        'the round ran 12' + chr(8211) + '18 Dec 2026']


def main(s):
    log = []
    for e in E:
        assert e['old'] in s, '%s: anchor missing' % e['label']
        if e['guard']:
            s = one(s, e['old'], e['new'], e['label'], e['cnt'])
        else:
            assert s.count(e['old']) == e['cnt'], '%s: anchor count' % e['label']
            s = s.replace(e['old'], e['new'])
        log.append('%-24s ok  %+d chars' % (e['label'], len(e['new']) - len(e['old'])))
    for g in GONE:
        assert s.count(g) == 0, 'survivor: %r still present %d times' % (g, s.count(g))
    for k in STAY:
        assert k in s, 'missing: %r' % k
    assert s.count('hNdChip') == 5, 'hNdChip references changed: %d' % s.count('hNdChip')
    tail = [
        'stage C edits: %d' % len(E),
        'hNdChip %d  hNdPop %d  ndCd %d  ndTitle %d' % (
            s.count('hNdChip'), s.count('hNdPop'), s.count('ndCd'), s.count('ndTitle')),
        'NID Jan-2027 mentions: %d' % s.count('NID Jan-2027'),
        'data-ic="cal" occurrences: %d' % s.count('data-ic="cal"'),
        '"dates awaited" occurrences: %d' % s.count('dates awaited'),
        '',
    ] + log
    with open(os.path.join(CAP, 'stagec_report.txt'), 'w', encoding='utf-8', newline='') as fh:
        fh.write(NL.join(tail) + NL)
    return s


if __name__ == '__main__':
    run('c-sticker', main)
