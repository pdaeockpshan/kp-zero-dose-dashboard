"""Build the flagged in-progress NOVEMBER 2026 EPIM slice (2 district rows).

The owner asked on 2026-12-01 for November to appear in the EPI month picker even though
the month has only just started: the portal's November exports carry 70 BCG and 72
Penta-1 doses province-wide, filed by only two districts (Abbottabad 24/28, Orakzai
46/44). That is not a month of coverage, so this module emits ONLY the two districts that
filed - the other 35 stay out of EPIM rather than entering as zeros - and the patch module
marks the month `prog` so every EPI surface labels it in progress and keeps it out of the
year-to-date total, the download card and the UC tables.

Reads the two portal exports saved 2026-12-01 (district-level and all_ucs, both
`<h5>2026-11 - 2026-11</h5>`), cross-checks every one of the 19 dose columns district
vs UC, and aborts if the month has moved on (totals changed) - at that point the normal
extract_epim/extract_emeta route should replace this snapshot instead.

  python _refresh/extract_epim_nov_part.py
  python _refresh/extract_epim_nov_part.py --district PATH --uc PATH
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _epicache
import epi_ag
import srcutil

MO = '2026-11'
AREA = 'Consolidated_Facility_Wise_Vaccination_of_Childern_and_Women'
DEFAULT_DIR = r'C:\Users\HD\Downloads'
EXPECT_TOTALS = {'bcg': 70, 'p1': 72, 'n': 102773, 's': 97328}
EXPECT_REP = {'Abbottabad': {'bcg': 24, 'p1': 28}, 'Orakzai': {'bcg': 46, 'p1': 44}}


def find_exports(d):
    """(district_file, uc_file) from the newest 2026-11 pair under `d`."""
    cands = []
    for fn in os.listdir(d):
        if not fn.startswith(AREA) or not fn.endswith('.xls'):
            continue
        p = os.path.join(d, fn)
        st = os.stat(p)
        cands.append((st.st_mtime, p, fn))
    cands.sort(reverse=True)
    district, uc = None, None
    for _, p, fn in cands:
        rec = {'path': p, 'name': fn, 'mtime': os.stat(p).st_mtime, 'size': os.stat(p).st_size}
        r = _epicache.read_consolidated(rec)
        if r is None or r['mo'] != MO:
            continue
        if r['uc'] and uc is None:
            uc = (rec, r)
        elif not r['uc'] and district is None:
            district = (rec, r)
        if district and uc:
            break
    if not district or not uc:
        raise SystemExit('ABORT: no 2026-11 pair (district + UC-wise) under %s' % d)
    return district, uc


def embedded_epim(repo):
    return _epicache.embedded_const(repo, 'EPIM', array=True)


def build(district, uc, repo):
    drec, d = district
    urec, u = uc
    if d['mo'] != u['mo'] or d['mo'] != MO:
        raise SystemExit('ABORT: period mismatch %s vs %s' % (d['mo'], u['mo']))

    epim = embedded_epim(repo)
    oct_rows = [r for r in epim if r['mo'] == '2026-10']
    ref = {r['ed']: r for r in oct_rows}
    if len(ref) != 37:
        raise SystemExit('ABORT: EPIM 2026-10 has %d districts, expected 37' % len(ref))
    if set(d['ed']) != set(ref) or set(u['ed']) != set(ref):
        raise SystemExit('ABORT: district names differ from the October template: %s'
                         % sorted((set(d['ed']) ^ set(ref)) | (set(u['ed']) ^ set(ref))))

    diffs = [(ed, k, d['ed'][ed].get(k), u['ed'][ed].get(k))
             for ed in d['ed'] for k in epi_ag.KEYS
             if d['ed'][ed].get(k, 0) != u['ed'][ed].get(k, 0)]
    if diffs:
        raise SystemExit('ABORT: district and UC exports disagree on doses: %s' % diffs[:5])

    tot = {k: sum(v.get(k, 0) for v in d['ed'].values()) for k in ('bcg', 'p1')}
    tot['n'] = sum(v['n'] for v in d['ed'].values())
    tot['s'] = sum(v['s'] for v in d['ed'].values())
    if tot != EXPECT_TOTALS:
        raise SystemExit('ABORT: totals are %s, expected %s - the month has moved on, '
                         'use extract_epim/extract_emeta instead' % (tot, EXPECT_TOTALS))

    rep = {ed: v for ed, v in d['ed'].items() if any(v.get(k, 0) for k in epi_ag.KEYS)}
    got = {ed: {'bcg': v.get('bcg', 0), 'p1': v.get('p1', 0)} for ed, v in rep.items()}
    if got != EXPECT_REP:
        raise SystemExit('ABORT: reporting districts are %s, expected %s' % (got, EXPECT_REP))

    rows = []
    for ed in sorted(rep):
        v, r0 = rep[ed], ref[ed]
        row = {'mo': MO, 'ed': ed, 'ds': r0['ds'], 'dv': r0['dv'], 'n': v['n'], 's': v['s']}
        for k in epi_ag.KEYS:
            row[k] = v.get(k, 0)
        rows.append(row)

    meta = {
        'mo': MO,
        'entry': {'mo': MO, 'l': 'Nov 2026', 'pt': True, 'rp': None,
                  'prog': True, 'rep': len(rows), 'nd': len(ref)},
        'totals': tot, 'rep': len(rows), 'nd': len(ref),
        'sources': {'district': {k: drec[k] for k in ('name', 'mtime', 'size')},
                    'uc': {k: urec[k] for k in ('name', 'mtime', 'size')}},
        'got': srcutil.mtime_str(drec),
        'uc_rows': len(u['uc']), 'rows': len(rows),
    }
    return rows, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--district')
    ap.add_argument('--uc')
    ap.add_argument('--dir', default=DEFAULT_DIR)
    a = ap.parse_args()

    if a.district and a.uc:
        pair = []
        for p in (a.district, a.uc):
            st = os.stat(p)
            rec = {'path': p, 'name': os.path.basename(p), 'mtime': st.st_mtime, 'size': st.st_size}
            pair.append((rec, _epicache.read_consolidated(rec)))
        if pair[0][1]['uc'] or not pair[1][1]['uc']:
            raise SystemExit('ABORT: --district must be the district-level file and --uc the all_ucs one')
    else:
        pair = find_exports(a.dir)

    rows, meta = build(pair[0], pair[1], srcutil.load_sources()['repo'])
    srcutil.write_text(os.path.join(srcutil.OUT, 'epim_nov_part.json'), srcutil.dumps(rows))
    with open(os.path.join(srcutil.OUT, 'epim_nov_part.meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('OK epim_nov_part %d rows: %s | totals %s | %d of %d districts'
          % (len(rows), ', '.join('%s bcg %d p1 %d' % (r['ed'], r['bcg'], r['p1']) for r in rows),
             meta['totals'], meta['rep'], meta['nd']))


if __name__ == '__main__':
    main()
