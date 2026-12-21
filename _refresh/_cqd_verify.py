# -*- coding: utf-8 -*-
"""Re-derive every figure the 21-Dec-2026 SOURCES.md section claims.

Run before commit: python _refresh/_cqd_verify.py

Each check reads the shipped bytes (the master plus, for the sync checks, all four variants) and, where
the claim is about a change, the stage-A backup that precedes it. Nothing here trusts the patch scripts:
the section's numbers are recomputed from the payloads they now sit in.
"""
import hashlib
import json
import os
import re
import sys

BASE = 'C:/Users/HD/Documents/kp-zero-dose-dashboard/'
sys.path.insert(0, BASE + '_refresh')
import dashpatch  # noqa: E402

OLD = BASE + '_refresh/_bak_index_before_cqd_a-data_1221.html'
VARS = ('index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html')
F = lambda v: format(int(round(v)), ',')  # noqa: E731
fails = []


def ck(label, cond, detail=''):
    print('%-4s %s%s' % ('OK  ' if cond else 'FAIL', label, ('  ::  ' + detail) if detail else ''))
    if not cond:
        fails.append(label)


def pay(path, name):
    return json.loads(dashpatch.get_payload(open(path, 'rb').read().decode('utf-8'), name))


def sums(A, f):
    return sum((v.get(f) or 0) for v in A.values())


def main():
    txt = {}
    for v in VARS:
        b = open(BASE + v, 'rb').read()
        s = b.decode('utf-8')
        txt[v] = s
        print('%-42s %10d bytes %10d chars %s  pure-CRLF=%s'
              % (v, len(b), len(s), hashlib.md5(b).hexdigest()[:10], '\r' not in s.replace('\r\n', '')))
    s = txt['index.html']
    print()

    # ---------- 1. what stage A moved, proved against the pre-stage-A backup ----------
    oCQ, nCQ = pay(OLD, 'CQ'), pay(BASE + 'index.html', 'CQ')
    for lab, cnt, want in (('NOV-26-1', 27, 97.33), ('DEC-26-1', 37, 93.28)):
        O, N = oCQ['adm'][lab], nCQ['adm'][lab]
        cov = sums(N, 'vacc') / sums(N, 'target') * 100
        print('\n%s  %d districts -> %d' % (lab, len(O), len(N)))
        for f in ('target', 'kidsHH', 'vacc', 'na', 'ref', 'slo', 'missed', 'housesP', 'housesV'):
            print('   %-8s %12s -> %12s' % (f, F(sums(O, f)), F(sums(N, f))))
        ck('%s target is the household planning target' % lab, sums(N, 'target') == sums(N, 'kidsHH'),
           '%s == kidsHH' % F(sums(N, 'target')))
        ck('%s per-district coverage recomputed from its own row' % lab,
           all(abs(v['cov'] - round(v['vacc'] / v['target'] * 100, 2)) <= 0.02 for v in N.values()))
        ck('%s province coverage %.2f%%' % (lab, cov), abs(cov - want) < 0.005,
           '%s of %s; mean of the %d district rows %.2f%% (was %.2f%%)'
           % (F(sums(N, 'vacc')), F(sums(N, 'target')), cnt,
              sums(N, 'cov') / cnt, sums(O, 'cov') / cnt))
        ck('%s district names carried across' % lab, set(O) == set(N))
        m = nCQ['meta'][lab]
        ck('%s meta states closure and the close-out read' % lab,
           m.get('closed') and m.get('admRead') and 'day' not in m and 'asof' not in m,
           'closed %s / admRead %s / day+asof removed / admHh %s / admMiss %s'
           % (m['closed'], m['admRead'], m.get('admHh'), m.get('admMiss')))
    ck('NOV missed splits add up in every row',
       all(v['na'] + v['ref'] + v['slo'] == v['missed'] for v in nCQ['adm']['NOV-26-1'].values()),
       'na %s + ref %s + left-over %s = missed %s'
       % tuple(F(sums(nCQ['adm']['NOV-26-1'], f)) for f in ('na', 'ref', 'slo', 'missed')))
    ck('NOV moved off the administrative target',
       sums(oCQ['adm']['NOV-26-1'], 'target') == 4808167 and sums(nCQ['adm']['NOV-26-1'], 'target') == 4183183,
       '4,808,167 -> 4,183,183; vacc %s -> %s'
       % (F(sums(oCQ['adm']['NOV-26-1'], 'vacc')), F(sums(nCQ['adm']['NOV-26-1'], 'vacc'))))
    D = nCQ['adm']['DEC-26-1']
    ck('DEC publishes no still-left-over split', all(v['slo'] == 0 for v in D.values())
       and nCQ['meta']['DEC-26-1']['admMiss'] == 0, 'slo 0 in all 37 rows and meta.admMiss=0')
    ck('DEC carried trio does not satisfy na+ref+left-over = missed',
       sums(D, 'na') + sums(D, 'ref') != sums(D, 'missed'),
       '%s vs %s - na/ref/missed carried from the 16-Dec portal table, disclosed not reconciled'
       % (F(sums(D, 'na') + sums(D, 'ref')), F(sums(D, 'missed'))))
    ck('CQ.asof', oCQ['asof'] == '2026-12-16' and nCQ['asof'] == '2026-12-21',
       '%s -> %s' % (oCQ['asof'], nCQ['asof']))

    oNVF, nNVF = pay(OLD, 'NOVF'), pay(BASE + 'index.html', 'NOVF')
    for tag, N in (('pre-A', oNVF), ('now', nNVF)):
        ix = dict((k, i - 3) for i, k in enumerate(N['k']) if i >= 3)
        bad = [f for f in ('tgt', 'ucs', 'vac', 'sna', 'srf', 'slo', 'stl', 'zd', 'zcv')
               if abs(sum((r[ix[f] + 3] or 0) for r in N['u']) - (N['tot'][ix[f]] or 0)) > 0.01]
        ck('NOVF %s totals row re-adds from the 27 district rows' % tag, not bad, str(bad))
    ck('NOVF re-based on the 11-Dec close-out',
       oNVF['tot'][2] == 4069297 and nNVF['tot'][2] == 4071582 and nNVF['asof'] == '2026-12-11',
       'vacc 4,069,297 -> 4,071,582, pct %s -> %s, asof %s -> %s'
       % (oNVF['tot'][3], nNVF['tot'][3], oNVF['asof'], nNVF['asof']))
    ck('NOVF zero dose reported 43,497 -> 43,484 and covered 0 -> 28,717',
       (oNVF['tot'][21], oNVF['tot'][22], nNVF['tot'][21], nNVF['tot'][22]) == (43497, 0, 43484, 28717))
    nz = pay(BASE + 'index.html', 'NOVZD')
    ck('NOVZD reported holds, covered moved for one district',
       nz['tot'] == {'rep': 43484, 'cov': 28717, 'n': 27} and 'DIRUPPER +93' in nz['note']
       and '28,624' in nz['note'], nz['note'][:150])

    oND, nND = pay(OLD, 'NDCOV'), pay(BASE + 'index.html', 'NDCOV')
    om = dict((r[0], r) for r in oND['d'])
    tgt = [r[0] for r in nND['d'] if om[r[0]][2] != r[2]]
    vac = [r[0] for r in nND['d'] if om[r[0]][4] != r[4]]
    ck('NDCOV restated the household target in one district only', tgt == ['ORAKZAI'],
       '39,574 -> %s; province target %s -> %s'
       % (nND['d'][[r[0] for r in nND['d']].index('ORAKZAI')][2], F(sum(r[2] for r in oND['d'])),
          F(sum(r[2] for r in nND['d']))))
    ck('NDCOV re-based vaccinated in 36 of 37 districts', len(vac) == 36 and 'BANNU' not in vac,
       'BANNU is the one row the concluded export leaves where it was')
    ck('NDCOV totals row sums its own district rows',
       nND['tot'][2] == sum(r[2] for r in nND['d']) == 6320085
       and nND['tot'][4] == sum(r[4] for r in nND['d']) == 5895194
       and nND['tot'][9] == sum(r[9] for r in nND['d']) == 1402,
       'target %s / vaccinated %s / UCs %s' % (F(nND['tot'][2]), F(nND['tot'][4]), nND['tot'][9]))
    ck('NDCOV keeps houses planned and visited on the 17-Dec control-room read',
       nND['tot'][5] == oND['tot'][5] == 5083167 and nND['tot'][6] == oND['tot'][6] == 5068772)
    ck('NDCOV states its own concluded vintage',
       nND['closed'] == '2026-12-18' and nND['asof'] == '2026-12-20' and '20-Dec-2026' in nND['read'],
       '%s / %s / %s' % (nND['closed'], nND['asof'], nND['read']))

    # ---------- 2. the concluded rounds no longer speak as if mid-round ----------
    ck('no "Day 4 reading" / "Day 5 reading" string survives', not re.search(r'[Dd]ay [45] reading', s))
    ck('cqLive is the only route to a campaign-day sentence for CQ',
       s.count('const cqLive=') == 1 and s.count('cqLive(') == 3,
       '1 definition + 3 guarded call sites (hc4s so-far, cpost live read, wsof wording)')
    ck('the day grid keeps its own live wording', 'CDLIVE.day' in s,
       'Daily analysis still reads day 1-5 because CDLIVE is the day-grain export')

    # ---------- 3. the front-page sticker ----------
    m = re.search(r'<span id="hNdChip"[^>]*title="([^"]*)"[^>]*>([^<]*)</span>', s)
    ck('the hero chip names Jan-2027 and states no date',
       bool(m) and 'Jan-2027' in m.group(2) and not re.search(r'\b\d{1,2}\s*(Jan|January)', m.group(2)),
       (m.group(2) if m else 'chip not found'))
    ck('the bubble repeats "dates awaited"', bool(m) and 'not communicated yet' in m.group(1))
    ck('no NID Dec-26 launch countdown on the hero', 'Countdown to NID Dec-2026' not in s
       or 'concluded' in s[s.index('Countdown to NID Dec-2026'):s.index('Countdown to NID Dec-2026') + 400],
       '%d nidTick call sites' % s.count('nidTick('))

    # ---------- 4. NID Dec-26 in the comparison ----------
    ck('the comparison round set carries a NID Dec-26 entry', "id:'D26'" in s and "bas:'hhd'" in s)
    ck('the round names its own target basis',
       "hhd:'household planning target (EOC close-out read, district totals)'" in s)
    ck('its rows are district totals and carry no join key',
       "r.agg=1; r.c='';" in s, 'the UC focus ranking, the tehsil filter and the UC filter skip agg rows')
    ck('the deck says which grain it summed',
       "The district-total row set is summed from '+(typeof NDCOV!=='undefined'?NDCOV.d.length:0)" in s)

    # ---------- 5. no typed figure survived in the code ----------
    code = [x for x in s.replace('\r\n', '\n').split('\n')
            if len(x) < 4000
            and not re.match(r'\s*(?:const|let|var)\s+(?:CQ|NDCOV|NOVF|NOVZD|NDZD|CDLIVE|CHD|CAMP)\s*=', x)]
    hits = [x.strip()[:120] for x in code
            if re.search(r'5,?895,?194|6,?320,?085|93\.28|4,?071,?582|97\.33|43,?484|28,?717', x)]
    ck('no concluded-round total is hard-coded in a render or deck string', not hits, str(hits[:3]))

    print('\n%s  (%d checks failed)'
          % ('ALL CHECKS PASS' if not fails else 'FAILURES: ' + ', '.join(fails), len(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
