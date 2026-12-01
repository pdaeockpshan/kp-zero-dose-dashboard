"""Adopt the complete October-2026 UC-wise export into EPIM and EPIUC.

  python _refresh/patch_epi_oct_uc.py --dry-run
  python _refresh/patch_epi_oct_uc.py

Owner instruction 2026-12-01: "I have downloaded october data again uc wise please check and
update and publish". The re-download (51).xls is a complete single-month October export -
37 districts, 1 459 UCs, every district row re-adding exactly to its UC rows - with BCG
101 157 and Penta-1 99 483 against the 100 728 / 98 985 the district-level file gave EPIM and
the 48 269 / 52 469 (53%) mid-month snapshot the old UC file gave EPIUC. Adopting it:

  * replaces the 37 EPIM 2026-10 rows (targets and all 19 doses; ds/dv identity is kept);
  * replaces EPIUC's 2026-10 column for every one of the 1 459 UCs (other months untouched);
  * clears EUCPART for October at runtime (it is computed from EPIM x EPIUC, so equal sums
    stop it being read as a part-report) and rewrites every caption that called October a
    part-report, enabling UC and Tehsil rows in the download card;
  * drops the stale "an October dose is not in this table" caption on the WPV1 case profile,
    whose register has been Jan-Oct since the file-48 refresh.

EPI/EPIYTD (the year-to-date export) and EPIUC's other 33 columns are untouched; the monthly
archive's EMETA already carries October as complete (pt false, last_full Oct 2026). The
November in-progress slice is not touched.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _epicache
import dashpatch
import srcutil

SRC = r'C:\Users\HD\Downloads\Consolidated_Facility_Wise_Vaccination_of_Childern_and_Women (51).xls'
MO = '2026-10'
OLD_OCT_P1 = 98985    # EPIM's district-file October Penta-1
OLD_UC_P1 = 52469     # EPIUC's mid-month October Penta-1
NUCS = 1459
NDIST = 37


def edits():
    E = []
    # --- section hint: the Antigen table's UC switch and the archive caveat ---
    E.append(('hint-uc-switch',
              '2024, and October 2026 whose UC-wise export is only a part-report, stay at district grain.',
              '2024 stays at district grain.'))
    E.append(('hint-archive',
              'October in the monthly archive is still a part-report, so the archive months are not added to it.',
              'October is complete in the monthly archive too, so it now has UC rows as well.'))
    # --- download card: the October sentence and the month list ---
    E.append(('dl-note-months',
              'and Jan\u2013Sep 2026</b>',
              'and Jan\u2013Oct 2026</b>'))
    E.append(('dl-note-oct',
              'October 2026 has no complete UC-wise export yet, so UC and Tehsil rows are switched off for it and it downloads at district grain only. ',
              ''))
    E.append(('dl-cap-newest',
              '<b>Sep 2026</b> is the newest complete UC month',
              '<b>Oct 2026</b> is the newest complete UC month'))
    # --- download hint branches (the part-report sentence is now unreachable, keep it true) ---
    E.append(('exhint-pr',
              'and Jan\u2013Sep 2026 (October UC export is a part-report), plus the 2026 year-to-date total.',
              'and Jan\u2013Oct 2026, plus the 2026 year-to-date total.'))
    E.append(('exhint-ny',
              'and Jan\u2013Sep 2026 (October UC export is a part-report), so the',
              'and Jan\u2013Oct 2026, so the'))
    # --- workbook note ---
    E.append(('wb-oct',
              'Oct 2026 is the newest single month: complete at district grain, but a part-report at UC grain.',
              'Oct 2026 is the newest complete single month, at both district and UC grain.'))
    # --- the static month-note text under the EPI pickers ---
    E.append(('emnote-static',
              '2024 and the October part-report stay at district grain.',
              '2024 stays at district grain.'))
    # --- WPV1 case profile: the register is Jan-Oct, so October doses ARE in the table ---
    E.append(('prof-cap-html',
              ', so an October dose is not in this table.',
              '.'))
    E.append(('prof-cap-pptx',
              ' An October dose is not in this table.',
              ''))
    return E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(SRC):
        raise SystemExit('ABORT: %s is missing' % SRC)
    rec = srcutil.stat_rec(SRC)
    ex = _epicache.read_consolidated(rec)
    if ex['mo'] != MO:
        raise SystemExit('ABORT: %s is the %s export, not %s' % (rec['name'], ex['mo'], MO))
    if len(ex['ed']) != NDIST or len(ex['uc']) != NUCS:
        raise SystemExit('ABORT: export has %d districts / %d UCs (expected %d / %d)'
                         % (len(ex['ed']), len(ex['uc']), NDIST, NUCS))
    keys = sorted(next(iter(ex['ed'].values())))
    per = {}
    for code, u in ex['uc'].items():
        d = per.setdefault(u['d'], {k: 0 for k in keys})
        for k in keys:
            d[k] += u[k]
    mism = [(e, k, per[e][k], ex['ed'][e][k]) for e in per for k in keys if per[e][k] != ex['ed'][e][k]]
    if mism:
        raise SystemExit('ABORT: district rows do not re-add to their UC rows: %s' % (mism[:3],))
    tot = {k: sum(v[k] for v in ex['ed'].values()) for k in keys}
    if tot['p1'] == OLD_UC_P1:
        raise SystemExit('ABORT: export still looks like the mid-month snapshot')

    cfg, vs = dashpatch.load_variants()
    old_stamp = dashpatch.get_stamp(vs[0])
    E = edits()

    for v in vs:
        v.require(dashpatch.get_stamp(v) == old_stamp, 'variants disagree on the visible stamp')
        epim_js = dashpatch.get_payload(v.text, 'EPIM')
        euc_js = dashpatch.get_payload(v.text, 'EPIUC')
        epi_js = dashpatch.get_payload(v.text, 'EPI')
        epim = json.loads(epim_js.replace('<\\/', '</'))
        euc = json.loads(euc_js.replace('<\\/', '</'))
        epi = json.loads(epi_js.replace('<\\/', '</'))
        v.require(srcutil.dumps(epim) == epim_js, 'EPIM payload is not in canonical form - refusing a lossy rewrite')
        v.require(srcutil.dumps(euc) == euc_js, 'EPIUC payload is not in canonical form - refusing a lossy rewrite')

        # --- EPIM: replace the 37 October rows ---
        oct_rows = [x for x in epim if x['mo'] == MO]
        v.require(len(oct_rows) == NDIST, 'EPIM has %d October rows (expected %d)' % (len(oct_rows), NDIST))
        v.require({x['ed'] for x in oct_rows} == set(ex['ed']), 'EPIM October districts differ from the export')
        v.require(sum(x['p1'] for x in oct_rows) == OLD_OCT_P1,
                  'EPIM October Penta-1 is not the expected %d - already patched?' % OLD_OCT_P1)
        v.require(all(x.get('ds') and x.get('dv') for x in oct_rows), 'EPIM October rows lost ds/dv')
        for x in oct_rows:
            new = ex['ed'][x['ed']]
            for k in new:
                x[k] = new[k]
        v.require(sum(x['p1'] for x in oct_rows) == tot['p1'], 'EPIM October did not take the export total')
        epim_oct = {x['ed']: x for x in oct_rows}

        # --- EPIUC: replace the 2026-10 column ---
        v.require(euc['from'] == '2023-01' and euc['to'] == MO, 'EPIUC no longer spans 2023-01 to %s' % MO)
        v.require(len(euc['rows']) == len(epi) == NUCS, 'EPIUC rows %d / EPI rows %d (expected %d)'
                  % (len(euc['rows']), len(epi), NUCS))
        v.require(set(euc['k']) == set(keys), 'EPIUC fields differ from the export')
        mi = [m['mo'] for m in euc['mo']].index(MO)
        v.require(mi == len(euc['mo']) - 1, 'October is not the last EPIUC month')
        ki = {k: i for i, k in enumerate(euc['k'])}
        ec2i = {x['ec']: i for i, x in enumerate(epi)}
        v.require(set(ex['uc']) == set(ec2i), 'export UC codes differ from EPI')
        old_p1 = sum(w[ki['p1']][mi] for w in euc['rows'])
        v.require(old_p1 == OLD_UC_P1, 'EPIUC October Penta-1 is not the expected %d - already patched?' % OLD_UC_P1)
        for code, u in ex['uc'].items():
            e = epi[ec2i[code]]
            v.require(u['d'] == e['ed'] and u['u'].upper() == str(e['en']).upper(),
                      'UC %s identity changed: %s/%s vs %s/%s'
                      % (code, u['d'], u['u'], e['ed'], e['en']))
        before = srcutil.sha1_text(json.dumps(
            [[w[j][i2] for i2 in range(len(euc['mo'])) if i2 != mi] for w in euc['rows'] for j in range(len(euc['k']))]))
        for code, u in ex['uc'].items():
            w = euc['rows'][ec2i[code]]
            for k, j in ki.items():
                w[j][mi] = u[k]
        after = srcutil.sha1_text(json.dumps(
            [[w[j][i2] for i2 in range(len(euc['mo'])) if i2 != mi] for w in euc['rows'] for j in range(len(euc['k']))]))
        v.require(before == after, 'a non-October EPIUC cell changed')
        # every district's UC rows must equal its new EPIM row for October
        agg = {}
        for code, u in ex['uc'].items():
            t = agg.setdefault(u['d'], {k: 0 for k in euc['k']})
            for k in euc['k']:
                t[k] += u[k]
        bad = [(e, k, agg[e][k], epim_oct[e][k]) for e in agg for k in euc['k'] if agg[e][k] != epim_oct[e][k]]
        v.require(not bad, 'new EPIUC October column does not re-add to EPIM: %s' % (bad[:3],))
        euc['got'] = srcutil.mtime_str(rec)

        for name, old, new in E:
            n = v.count(old)
            v.require(n == 1, 'anchor "%s" found %d times (expected 1)' % (name, n))

        dashpatch.swap_payload(v, 'EPIM', srcutil.dumps(epim))
        dashpatch.swap_payload(v, 'EPIUC', srcutil.dumps(euc))
        for name, old, new in E:
            v.text = v.text.replace(old, new)
        v.changes.append('October 2026 completed at UC grain')

    new_stamp = dashpatch.pkt_stamp()
    for v in vs:
        dashpatch.set_stamp(v, new_stamp, old_stamp)
        v.require('Jan 2026 \u2013 Oct 2026' in v.text, 'October labels disappeared - wrong file?')
    dashpatch.commit_variants(vs)
    dashpatch.check_identical(cfg, vs)

    note = (
        'EPI: October 2026 completed at UC grain from the re-downloaded UC-wise export (saved %s). %s carries %d '
        'districts / %d UCs, every district row re-adding to its UC rows: BCG %s, Penta-1 %s, MR-1 %s. EPIM\'s 37 '
        'October rows and EPIUC\'s October column are replaced, so the Antigen coverage table and the download card '
        'now offer October by UC and Tehsil; the part-report captions are gone and the WPV1 profile no longer claims '
        'October doses are excluded. Revisions vs the old files: Mansehra BCG +407 / Penta-1 +470, Dir Lower +22 / +28, '
        'targets by a handful. EPI/EPIYTD (year to date) and the November in-progress slice untouched. Timestamp refresh %s PKT.'
        % (srcutil.mtime_str(rec), rec['name'], NDIST, NUCS, '{:,}'.format(tot['bcg']).replace(',', ' '),
           '{:,}'.format(tot['p1']).replace(',', ' '), '{:,}'.format(tot['mr1']).replace(',', ' '), new_stamp))

    for v in vs:
        print('  %-42s %+9d chars  %s' % (v.rel, v.delta(), '; '.join(v.changes)))
    print('stamp: %s -> %s' % (old_stamp, new_stamp))
    print('note : %s' % note)
    if a.dry_run:
        print('DRY RUN - nothing written')
        return 0

    dashpatch.write_variants(vs)
    dashpatch.append_version(cfg, note)
    master = srcutil.read_text(os.path.join(cfg['repo'], 'index.html'))
    epim_after = json.loads(dashpatch.get_payload(master, 'EPIM').replace('<\\/', '</'))
    euc_after = json.loads(dashpatch.get_payload(master, 'EPIUC').replace('<\\/', '</'))
    st = srcutil.load_state()
    d = st['datasets']
    d['epim'] = {
        'source': rec, 'file_id': 'manual|%s' % rec['name'],
        'payload_sha1': srcutil.sha1_text(srcutil.dumps(epim_after)),
        'chars': len(srcutil.dumps(epim_after)),
        'summary': '%d rows: October 2026 replaced from the complete UC-wise export (%d districts); other months untouched'
                   % (len(epim_after), NDIST),
        'stamp': new_stamp, 'at': dashpatch.pkt_stamp().replace(' ', 'T'),
    }
    d['epiuc'] = {
        'source': rec, 'file_id': 'manual|%s' % rec['name'],
        'payload_sha1': srcutil.sha1_text(srcutil.dumps(euc_after)),
        'chars': len(srcutil.dumps(euc_after)),
        'summary': '%s - %s | %d months x %d UCs x %d fields, October column replaced from the complete UC-wise export (Penta-1 %d)'
                   % (euc_after['from'], euc_after['to'], len(euc_after['mo']), len(euc_after['rows']),
                      len(euc_after['k']), tot['p1']),
        'stamp': new_stamp, 'at': dashpatch.pkt_stamp().replace(' ', 'T'),
    }
    srcutil.save_state(st)
    print('written (no commit, no push)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
