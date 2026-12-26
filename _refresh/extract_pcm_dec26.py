#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""NID Dec-2026 post-campaign monitoring (PCM) cluster-analytics export -> PCM payload addendum.

Source (owner-exported from the NEOC portal, 26-Dec-2026 10:38):
  Downloads/PCM_Cluster_Analytics (1).xls   HTML-table export, 4 district rows + a Total row

This is the first PCM return for NID Dec 2026: nothing in const PCM (ds, r, tr, lq, cv, ad) and no
row in INDIC.S.pcm carries an s=1 record after Sep-26, so the ingest is additive - it cannot
supersede or hide any figure the Monitoring tab shows today.

Emitted, all four pieces keyed to the campaign index PCM.tc already holds for Dec 26:
  ds  one district-grain dataset entry, appended after the 14 existing entries
  r   four 29-cell district rows (checked / FM / missed / the four missed reasons)
  tr  the campaign-level s=1 row, same shape as the Sep-26 PCM row
  lq  the campaign-level LQAS row, derived from out/lqr.json - never typed here

Not emitted: cv / ad.  This export carries no coverage or administration columns, and the December
UC-grain coverage register is not compiled yet, so the card would be inventing a denominator.

Checks that abort: children checked != FM + missed; missed reasons != missed children; a district
percentage that disagrees with its own counts; the district rows not re-adding to the portal Total
row; a district or division that disagrees with the dashboard's own geography register; a camp name
other than NID DEC 26.

Usage: python _refresh/extract_pcm_dec26.py [--out PATH]
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import srcutil
import extract_dqa as dqa

say = srcutil.say

DL = dqa.DL
SRC = 'PCM_Cluster_Analytics (1).xls'
CAMP = 'NID DEC 26'
LABEL = 'NID Dec 2026'
CISTEP = 91          # PCM.tc index for Dec 26, asserted below against the page itself
DSIDX = 14           # len(PCM.ds) in the page today, asserted below
HDR = ['Camp Name', 'Province', 'Division', 'District', 'Total Children Checked (0-59)',
       'Total Children FM (0-59)', '% of Children FM (0-59)', 'Total Children Not FM (0-59)',
       '% of Children Not FM (0-59)', 'Missed Children Reasons']
RSN = ['Team Did Not Visit', 'Team Missed Child', 'Child Away', 'Refused']


def page_const(page, name):
    """Parse a column-0 single-line `const NAME = <json>;` payload out of index.html."""
    key = '\nconst %s = ' % name
    i = page.find(key)
    if i < 0:
        raise SystemExit('ERR pcmdec: index.html has no `const %s = ` line' % name)
    j = page.find('\n', i + 1)
    lit = page[i + len(key):j].rstrip()
    if not lit.endswith(';'):
        raise SystemExit('ERR pcmdec: const %s is not a one-line payload' % name)
    try:
        return json.loads(lit[:-1])
    except ValueError as e:
        raise SystemExit('ERR pcmdec: const %s is not JSON-parseable: %s' % (name, e))


def division_map(page):
    """Reproduce the page's own D2DV: first non-empty dv wins over ZD, DATA then VAL order."""
    out = {}
    for cname in ('ZD', 'DATA', 'VAL'):
        for r in page_const(page, cname):
            d, dv = r.get('d'), r.get('dv')
            if d and dv and d not in out:
                out[d] = dv
    if not out:
        raise SystemExit('ERR pcmdec: D2DV equivalent came back empty')
    return out


def read_export(path):
    """The four district rows plus the portal's own Total row, as typed numbers."""
    rows = dqa.rows_of(path)
    if len(rows) < 3:
        raise SystemExit('ERR pcmdec: %s has no data rows' % path)
    if rows[0][:10] != HDR:
        raise SystemExit('ERR pcmdec: header changed: %r' % rows[0][:10])
    if [c.strip() for c in rows[1][:4]] != RSN:
        raise SystemExit('ERR pcmdec: missed-reason sub-header changed: %r' % rows[1][:4])
    dist, tot = [], None
    for r in rows[2:]:
        if r[0].strip().lower() == 'total':
            if len(r) != 10:
                raise SystemExit('ERR pcmdec: Total row has %d cells, expected 10' % len(r))
            tot = dict(zip(('chk', 'fm', 'ms', 'nt', 'tv', 'na', 'rf'),
                           [int(float(c)) for c in (r[1], r[2], r[4], r[6], r[7], r[8], r[9])]))
            tot['pf'], tot['pn'] = dqa.num(r[3]), dqa.num(r[5])
            continue
        if len(r) != 13:
            raise SystemExit('ERR pcmdec: district row has %d cells, expected 13' % len(r))
        if r[0].strip().upper() != CAMP:
            raise SystemExit('ERR pcmdec: row %r is not %s' % (r[0], CAMP))
        if r[1].strip().upper() != 'KP':
            raise SystemExit('ERR pcmdec: unexpected province %r' % r[1])
        d = dqa.dname(r[3])
        chk, fm, ms = int(float(r[4])), int(float(r[5])), int(float(r[7]))
        pf, pn = dqa.num(r[6]), dqa.num(r[8])
        rs = [int(float(c)) for c in r[9:13]]
        dist.append({'d': d, 'div': r[2].strip().upper(), 'chk': chk, 'fm': fm, 'ms': ms,
                     'pf': pf, 'pn': pn, 'nt': rs[0], 'tv': rs[1], 'na': rs[2], 'rf': rs[3]})
    if tot is None:
        raise SystemExit('ERR pcmdec: %s carries no Total row' % path)
    if not dist:
        raise SystemExit('ERR pcmdec: %s carries no district rows' % path)
    return dist, tot


def check_rows(dist, tot, d2dv, cq_districts):
    """Every internal arithmetic claim in the export, plus the join to the page's geography."""
    for r in dist:
        if r['fm'] + r['ms'] != r['chk']:
            raise SystemExit('ERR pcmdec: %s FM %d + missed %d != checked %d'
                             % (r['d'], r['fm'], r['ms'], r['chk']))
        if r['nt'] + r['tv'] + r['na'] + r['rf'] != r['ms']:
            raise SystemExit('ERR pcmdec: %s missed reasons %d/%d/%d/%d != missed %d'
                             % (r['d'], r['nt'], r['tv'], r['na'], r['rf'], r['ms']))
        for got, want in ((r['pf'], round(r['fm'] / r['chk'] * 100, 2)),
                          (r['pn'], round(r['ms'] / r['chk'] * 100, 2))):
            if abs(got - want) > 0.011:
                raise SystemExit('ERR pcmdec: %s prints %.2f%% where its own counts give %.2f%%'
                                 % (r['d'], got, want))
        if r['d'] not in cq_districts:
            raise SystemExit('ERR pcmdec: %s is not a district the dashboard knows' % r['d'])
        if d2dv.get(r['d']) != r['div']:
            raise SystemExit('ERR pcmdec: %s division prints %s, the dashboard register says %s'
                             % (r['d'], r['div'], d2dv.get(r['d'])))
    keys = ('chk', 'fm', 'ms', 'nt', 'tv', 'na', 'rf')
    sums = {k: sum(r[k] for r in dist) for k in keys}
    for k in keys:
        if sums[k] != tot[k]:
            raise SystemExit('ERR pcmdec: district rows give %s %d where the portal Total row prints %d'
                             % (k, sums[k], tot[k]))
    for k, want in (('pf', round(tot['fm'] / tot['chk'] * 100, 2)),
                    ('pn', round(tot['ms'] / tot['chk'] * 100, 2))):
        if abs(tot[k] - want) > 0.011:
            raise SystemExit('ERR pcmdec: Total row prints %.2f%% for %s, its own counts give %.2f%%'
                             % (tot[k], k, want))
    return sums


def lq_row(lqr, ci, tc_ix):
    """Derive the PCM.lq campaign row from the reconciled LQAS lots - no typed figures."""
    rows = [r for r in lqr if r['ci'] == ci]
    if not rows:
        raise SystemExit('ERR pcmdec: out/lqr.json has no ci=%d lots' % ci)
    res = {k: sum(r.get(k, 0) for r in rows) for k in ('aw', 'nb', 'mg', 'rf', 'dn', 'tm', 'ot', 'tt')}
    n = {k: sum(1 for r in rows if r['r'] == k) for k in ('P', 'I', 'F')}
    if n['P'] + n['I'] + n['F'] != len(rows):
        raise SystemExit('ERR pcmdec: LQAS results %r != %d lots' % (n, len(rows)))
    if res['aw'] + res['nb'] + res['mg'] + res['rf'] + res['dn'] + res['tm'] + res['ot'] != res['tt']:
        raise SystemExit('ERR pcmdec: LQAS reasons do not re-add to the total missed %d' % res['tt'])
    row = [tc_ix, len(rows), n['P'], n['I'], n['F'], res['tt'], res['dn'], res['tm'], res['aw'],
           0, res['mg'], res['nb'], res['rf'], 0, 0, 0, res['ot']]
    return row, {'lots': len(rows), 'districts': len({r['d'] for r in rows}), 'res': n, 'rsn': res}


def check_page(page):
    """The page must still be in the state this additive ingest assumes."""
    pcm = page_const(page, 'PCM')
    tc = pcm['tc']
    if tc[CISTEP] != 'Dec 26':
        raise SystemExit('ERR pcmdec: PCM.tc[%d] is %r, not the Dec 26 column' % (CISTEP, tc[CISTEP]))
    if tc[CISTEP - 1] != 'Nov 26':
        raise SystemExit('ERR pcmdec: the campaign column moved (tc[%d]=%r)' % (CISTEP - 1, tc[CISTEP - 1]))
    if len(pcm['ds']) != DSIDX:
        raise SystemExit('ERR pcmdec: PCM.ds has %d entries, this addendum was written for index %d'
                         % (len(pcm['ds']), DSIDX))
    if any(d.get('s') == 1 and str(d.get('q', '')).upper().replace(' ', '') in ('NIDDEC2026', 'NIDDEC26')
           for d in pcm['ds']):
        raise SystemExit('ERR pcmdec: an NID Dec 2026 PCM dataset already exists - re-read before adding')
    if any(t[0] == CISTEP and t[1] == 1 for t in pcm['tr']):
        raise SystemExit('ERR pcmdec: PCM.tr already carries an s=1 row for Dec 26')
    if any(t[0] == CISTEP for t in pcm['lq']):
        raise SystemExit('ERR pcmdec: PCM.lq already carries a Dec 26 row')
    if max(r[0] for r in pcm['r']) != DSIDX - 1:
        raise SystemExit('ERR pcmdec: PCM.r references a dataset index beyond %d' % (DSIDX - 1))
    cq = page_const(page, 'CQ')
    return pcm, set(cq['icm']['DEC-26-1'].keys())


def build(page_path):
    page = srcutil.read_text(page_path)
    pcm, cq_districts = check_page(page)
    dist, tot = read_export(os.path.join(DL, SRC))
    sums = check_rows(dist, tot, division_map(page), cq_districts)
    pf = tot['pf']
    lqr = json.loads(srcutil.read_text(srcutil.outp('out', 'lqr.json')))
    lq, lqd = lq_row(lqr, 0, CISTEP)
    rows = [[DSIDX, x['d'], '', x['d'], '', None, None, x['chk'], x['fm'], x['ms'],
             x['nt'], x['tv'], x['na'], x['rf']] + [None] * 15 for x in dist]
    for r in rows:
        if len(r) != 29:
            raise SystemExit('ERR pcmdec: unified row is %d cells, PCM expects 29' % len(r))
    chk, fm, ms = sums['chk'], sums['fm'], sums['ms']
    ds = {'n': '%s · PCM · after campaign · district aggregates' % LABEL, 'q': LABEL, 's': 1,
          'u': len(rows), 'zd': 0, 'fk': 0, 'vb': 0, 'dm': 0, 'pa': 0, 'grain': 'district',
          'read': '2026-12-26 · %d of %d districts' % (len(rows), len(cq_districts))}
    tr = [CISTEP, 1, 0, chk, fm, ms, 0, 0, LABEL, 0, 0]
    if abs(fm / chk * 100 - pf) > 0.011:
        raise SystemExit('ERR pcmdec: %.2f%% recomputed disagrees with the portal Total %.2f%%' % (fm / chk * 100, pf))
    return {
        'camp': CAMP, 'label': LABEL, 'src': SRC, 'read': '2026-12-26',
        'ci': CISTEP, 'di': DSIDX, 'ds': ds, 'r': rows, 'tr': tr, 'lq': lq,
        'districts': [x['d'] for x in dist], 'divisions': {x['d']: x['div'] for x in dist},
        'total': {'chk': chk, 'fm': fm, 'ms': ms, 'fmp': pf,
                  'nt': sums['nt'], 'tv': sums['tv'], 'na': sums['na'], 'rf': sums['rf']},
        'lqas': lqd,
        'disclosure': [
            'The December PCM return covers 4 districts (%s) in the Bannu and Dikhan divisions, not '
            'all 37 districts in NID Dec-2026 scope. Province figures stay province-wide; this is a '
            'sample of where teams went, not a KP coverage number.' % ', '.join(x['d'] for x in dist),
            'Counts are children aged 0-59 months checked during the post-campaign visit: %s checked, '
            '%s finger-marked (%.2f%%), %s not marked. Cluster and household counts are not in this '
            'export, so those columns stay blank rather than 0.'
            % ('{:,}'.format(chk), '{:,}'.format(fm), fm / chk * 100, '{:,}'.format(ms)),
            'No coverage (cv) or administration (ad) row is added for Dec 26: the export carries no '
            'target or doses-given columns and the December UC-grain coverage register is not compiled.',
            'The LQAS row is derived from the 26-Dec LQAS lots (%d lots, %d districts), not typed.'
            % (lqd['lots'], lqd['districts']),
            'The dataset is district-grain, so the Monitoring tab disables Tehsil and UC filters while '
            'it is selected; that is the source grain, not a missing breakdown.',
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', default=os.path.join(srcutil.repo_root(), 'index.html'))
    ap.add_argument('--out')
    a = ap.parse_args()
    out = build(a.page)
    dest = a.out or srcutil.outp('out', 'pcm_dec26.json')
    srcutil.write_text(dest, srcutil.dumps(out))
    t = out['total']
    say('OK pcmdec %s: %d districts, %d checked / %d FM (%.2f%%) / %d missed, reasons %d/%d/%d/%d'
        % (out['camp'], len(out['r']), t['chk'], t['fm'], t['fmp'], t['ms'],
           t['nt'], t['tv'], t['na'], t['rf']))
    say('OK pcmdec lqas ci=%d: %d lots, %d districts, P%d I%d F%d, missed %d'
        % (out['ci'], out['lqas']['lots'], out['lqas']['districts'], out['lqas']['res']['P'],
           out['lqas']['res']['I'], out['lqas']['res']['F'], out['lqas']['rsn']['tt']))
    say('wrote %s (%d chars)' % (dest, len(srcutil.dumps(out))))


if __name__ == '__main__':
    main()
