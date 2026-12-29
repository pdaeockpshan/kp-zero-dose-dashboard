# -*- coding: utf-8 -*-
"""Build the WPVLL payload (WPV1 case line list, UC grain, 2018-2026) for the Surveillance section.

Source: the EOC "WPV1 Cases linelist since 2018 to 2026.xlsx" the owner downloads from the
surveillance portal. One row per confirmed case: onset date to the day, district, UC, age, sex and
the three dose histories (EPI/OPV, SIA rounds, IPV). It is case grain where the dashboard previously
held WPVH (UC x month, 2019 onward) and WPV (2026 only), so it is installed as its own register
rather than folded into either.

Join rule (documented in SOURCES.md, asserted here):
  district label normalised through the same aliases the register uses, UC name stripped of a leading
  serial ("10. MARMANDI AZIM"), then matched on normalised equality against UCREG for that district;
  failing that, a single normalised-spelling candidate within edit distance 2 is accepted and the row
  is flagged al=1. Two or more candidates, or none, leaves the row uncoded and it is disclosed in
  WLMETA.unmatched rather than guessed into a council.

Nothing person-level is emitted: the workbook's Epid # column is read only to prove one row per case
and never enters the payload.
"""
import argparse
import collections
import datetime
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import srcutil  # noqa: E402

DS = 'wpvll'
COLS = ['Type', 'Year', 'Date of onset', 'Province', 'District', 'UC Name', 'Epid #',
        'Age', 'Gender', 'EPI', 'SIA', 'IPV']
SHEET = 'WPV1 Cases linelist'
# file district spelling -> the label the dashboard's UC register uses
DMAP = {'WAZIRS': 'WAZIR-S Lower', 'WAZIRN': 'WAZIR-N', 'WAZIRSUPPER': 'WAZIR-S Upper'}
ORD = re.compile(r'^\s*\d{1,2}\s*[.\-/]?\s*')   # "10.MARMANDI AZIM" -> "MARMANDI AZIM"
NA = {'N/A', 'NA', 'NIL'}


def nz(s):
    return re.sub(r'[^A-Z0-9]+', '', str(s).upper().strip())


def lev(a, b, cap=2):
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def grab(html, name):
    """Read an embedded const by brace-matching, not by regex over the whole blob."""
    import dashpatch
    i, e = dashpatch.payload_span(html, name)
    return json.loads(html[i:e].replace('<\\/', '</'))


def num(v):
    """-> (int|None, token) with token '' (a plain count), 'N' (source wrote N/A),
    'B' (source wrote "(blank)"), 'P' (source wrote 7+, so the number is a floor).
    The source marks an IPV cell No/Yes rather than 0/1, and sometimes writes the word
    (blank) where the portal cell was empty - both are absent doses, but each keeps its own
    token so the view can say which cells the source left empty versus annotated."""
    s = str(v).strip() if v is not None else ''
    if s in ('', 'None'):
        return None, ''
    if nz(s) in NA:
        return None, 'N'
    if nz(s) == 'BLANK':
        return None, 'B'
    if s == '7+':
        return 7, 'P'
    if nz(s) in ('NO', 'N'):
        return 0, ''
    if nz(s) in ('YES', 'Y'):
        return 1, ''
    m = re.match(r'^(\d+)\s*$', s)
    if m:
        return int(m.group(1)), ''
    raise AssertionError('unparsable dose cell %r' % s)


def onset(v):
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d')
    if isinstance(v, datetime.date):
        return v.strftime('%Y-%m-%d')
    s = str(v).strip()
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', s)
    if m:
        return m.group(0)
    m = re.match(r'^(\d{1,2})[/-](\d{1,2})[/-](\d{4})', s)
    if m:
        d, mo, y = (int(x) for x in m.groups())
        return '%04d-%02d-%02d' % (y, mo, d)
    raise AssertionError('unparsable onset %r' % s)


def newest_download():
    dl = os.path.join(os.path.expanduser('~'), 'Downloads')
    hit, mt = None, 0
    for f in os.listdir(dl):
        if f.startswith('WPV1 Cases linelist') and f.lower().endswith('.xlsx'):
            p = os.path.join(dl, f)
            if os.path.getmtime(p) > mt:
                hit, mt = p, os.path.getmtime(p)
    if not hit:
        raise SystemExit('ERR no WPV1 Cases linelist*.xlsx in Downloads - pass --src')
    return hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src')
    ap.add_argument('--repo', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--out', default=os.path.join(srcutil.OUT, 'wpvll_payload.json'))
    a = ap.parse_args()
    src = a.src or newest_download()
    import openpyxl
    wb = openpyxl.load_workbook(src, data_only=True)
    if SHEET not in wb.sheetnames:
        raise SystemExit('ERR sheet %r not in workbook: %s' % (SHEET, wb.sheetnames))
    rows = list(wb[SHEET].iter_rows(values_only=True))
    hdr = [str(h).strip() for h in rows[0]]
    if hdr != COLS:
        raise SystemExit('ERR column set changed: %s' % json.dumps(hdr))
    raw = [dict(zip(hdr, r)) for r in rows[1:] if any(c not in (None, '') for c in r)]
    if not raw:
        raise SystemExit('ERR no data rows')

    # ---- UC register: district -> {normalised UC name: code}, plus the canonical labels
    html = io.open(os.path.join(a.repo, 'index.html'), encoding='utf-8', errors='replace').read()
    UCREG = grab(html, 'UCREG')
    byD, DVC, DCL, DIVOF = collections.defaultdict(dict), {}, {}, {}
    for r in UCREG['r']:
        byD[nz(r[3])][nz(r[5])] = r[0]
        DVC[r[0]] = (r[2], r[3], r[4])          # division, canonical district, tehsil
        DCL[nz(r[3])] = r[3]
        DIVOF[nz(r[3])] = r[2]
    prov = {nz(x['Province']) for x in raw if x['Province'] not in (None, '')}
    if prov - {'KPK', 'KP', 'KHYPBERPAKHTUNKHWA', 'KP/KPK'}:
        print('NOTE province values: %s' % sorted(prov))

    alias, unresolved, recs, sn = {}, [], [], 0
    for x in raw:
        dk = nz(DMAP.get(nz(x['District']), nz(x['District'])))
        if dk not in byD:
            raise SystemExit('ERR district %r is not in the UC register at all' % x['District'])
        uk = nz(ORD.sub('', str(x['UC Name'])))
        code = byD[dk].get(uk)
        al = 0
        if code is None:
            cand = [k for k in byD[dk] if lev(uk, k) <= 2]
            if len(cand) == 1:
                code, al = byD[dk][cand[0]], 1
                alias[(dk, uk)] = (code, cand[0])
            else:
                unresolved.append([DCL[dk], str(x['UC Name']).strip(), len(cand)])

        on = onset(x['Date of onset'])
        ep, epn = num(x['EPI'])
        sa, san = num(x['SIA'])
        ip, ipn = num(x['IPV'])
        ag = x['Age']
        agi = int(re.match(r'^\s*(\d+)', str(ag)).group(1)) if re.match(r'^\s*\d', str(ag)) else None
        if agi is None:
            raise SystemExit('ERR age not numeric: %r (%s)' % (ag, x['Epid #']))
        if not (0 <= agi <= 300):
            raise SystemExit('ERR age out of the months scale: %r' % agi)
        sx = {'M': 'M', 'F': 'F', 'MALE': 'M', 'FEMALE': 'F'}.get(nz(x['Gender']))
        if sx is None:
            raise SystemExit('ERR sex not M/F: %r' % x['Gender'])
        if str(int(x['Year'])) != on[:4]:
            raise SystemExit('ERR Year column %s disagrees with onset %s (%s)'
                             % (x['Year'], on, x['Epid #']))
        if nz(x['Type']) not in ('WPV', 'WPV1'):
            raise SystemExit('ERR unexpected case type %r' % x['Type'])
        for f, v in (('epi', ep), ('sia', sa), ('ipv', ip)):
            if v is not None and not (0 <= v <= 30):
                raise SystemExit('ERR %s out of range: %r' % (f, v))
        un = ORD.sub('', str(x['UC Name'])).strip()
        if not un:
            raise SystemExit('ERR UC name is only a list serial: %r' % x['UC Name'])
        if un != str(x['UC Name']).strip():
            sn += 1
        dv, dd, tt = DVC.get(code, (DIVOF[dk], DCL[dk], None))
        fx = [t + ':' + f for f, t in (('epi', epn), ('sia', san), ('ipv', ipn)) if t]
        # the workbook mixes upper- and title-case UC labels by vintage; the page is uppercase
        r = {'c': code, 'dv': dv, 'd': dd if code else DCL[dk], 't': tt,
             'u': un.upper(), 'on': on, 'y': int(on[:4]),
             'ag': agi, 'sx': sx, 'epi': ep, 'sia': sa, 'ipv': ip}
        if fx:
            r['fx'] = fx
        if al:
            r['al'] = 1
        recs.append(r)

    # ---- one row per case: the Epid # is the workbook's own key, used only to prove uniqueness
    epid = [str(x['Epid #']).strip() for x in raw]
    if len(set(epid)) != len(epid):
        dup = [k for k, v in collections.Counter(epid).items() if v > 1]
        raise SystemExit('ERR duplicate Epid # in the line list: %s' % dup[:6])
    if len(recs) != len(raw):
        raise SystemExit('ERR row count drifted')
    for r in recs:
        assert not (set(r) - {'c', 'dv', 'd', 't', 'u', 'on', 'y', 'ag', 'sx', 'epi', 'sia', 'ipv',
                              'fx', 'al'}), 'unexpected payload field'
        assert 'e' not in r and 'Epid' not in r

    yrs = collections.Counter(r['y'] for r in recs)
    coded = sum(1 for r in recs if r['c'])
    meta = {
        'src': os.path.basename(src),
        'got': datetime.date.fromtimestamp(os.path.getmtime(src)).isoformat(),
        'sheet': SHEET,
        'n': len(recs),
        'asof': max(r['on'] for r in recs),
        'yrs': sorted(yrs),
        'yn': {str(k): yrs[k] for k in sorted(yrs)},
        'coded': coded,
        'alias': sum(1 for r in recs if r.get('al')),
        'aliases': sorted(({'d': DCL[d], 'file': u, 'reg': v[1], 'code': v[0]}
                           for (d, u), v in alias.items()), key=lambda a: (a['d'], a['file'])),
        'unmatched': sorted(({'d': d, 'u': u} for d, u, n in unresolved),
                            key=lambda a: (a['d'], a['u'])),
        'uc': len({r['c'] for r in recs if r['c']}),
        'dist': len({r['d'] for r in recs}),
        'dv': len({r['dv'] for r in recs if r['dv']}),
        'blank': {f: sum(1 for r in recs if r[f] is None and not any(t + ':' + f in (r.get('fx') or [])
                                                                    for t in 'NPB'))
                  for f in ('epi', 'sia', 'ipv')},
        'na': {f: sum(1 for r in recs if ('N:' + f) in (r.get('fx') or []))
               for f in ('epi', 'sia', 'ipv')},
        'srcblank': {f: sum(1 for r in recs if ('B:' + f) in (r.get('fx') or []))
                     for f in ('epi', 'sia', 'ipv')},
        'noTehsil': sum(1 for r in recs if r['t'] is None),
        'serial': sn,
        'sia7p': sum(1 for r in recs if 'P:sia' in (r.get('fx') or [])),
        'epi0': sum(1 for r in recs if r['epi'] == 0),
        'under2': sum(1 for r in recs if r['ag'] < 24),
        'male': sum(1 for r in recs if r['sx'] == 'M'),
        'maxag': max(r['ag'] for r in recs),
        'minag': min(r['ag'] for r in recs),
    }
    if coded == 0:
        raise SystemExit('ERR nothing joined to a UC code - the register labels moved')
    with io.open(a.out, 'w', encoding='utf-8', newline='') as fh:
        json.dump({'WPVLL': recs, 'WLMETA': meta}, fh, ensure_ascii=False, indent=1)
    print('rows %d coded %d aliases %d unmatched %d uc %d districts %d divisions %d'
          % (meta['n'], coded, meta['alias'], len(meta['unmatched']), meta['uc'], meta['dist'],
             meta['dv']))
    print('years %s' % json.dumps(meta['yn']))
    print('onset range %s .. %s   age %d..%d   male %d   EPI-0 %d'
          % (min(r['on'] for r in recs), meta['asof'], meta['minag'], meta['maxag'],
             meta['male'], meta['epi0']))
    print('blank %s  recorded-N/A %s  recorded-(blank) %s  SIA 7+ %d  tehsil missing %d  serial-stripped %d'
          % (meta['blank'], meta['na'], meta['srcblank'], meta['sia7p'], meta['noTehsil'], meta['serial']))
    print('aliases %s' % json.dumps(meta['aliases'], ensure_ascii=False))
    print('unmatched %s' % json.dumps(meta['unmatched'], ensure_ascii=False))
    print('wrote %s' % a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
