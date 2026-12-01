"""Apply the Jan-Oct 2026 UC-wise year-to-date EPI export (file 48) to all four variants.

  python _refresh/patch_epi_ytd_oct.py --dry-run
  python _refresh/patch_epi_ytd_oct.py

Swaps const EPI and const EPIYTD from out/epi_ytd_oct.json / .meta.json, moves every
year-to-date label from Sep to Oct, stamps once and appends one version note. EPIM, EMETA
and EPIUC are untouched - the November run already brought the district-month archive to a
complete October, and the UC-wise October month row stays a part-report at 53%.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

HERE = srcutil.HERE
OUT_EPI = os.path.join(HERE, 'out', 'epi_ytd_oct.json')
OUT_META = os.path.join(HERE, 'out', 'epi_ytd_oct.meta.json')

D = '\u2013'   # en dash used by the page between months


def edits():
    E = []
    # header, section counters, UC table caption
    E.append(('hdr', '(UC year-to-date to Sep 2026)', '(UC year-to-date to Oct 2026)'))
    E.append(('s4h', 'id="s4h">Jan 2026 ' + D + ' Sep 2026', 'id="s4h">Jan 2026 ' + D + ' Oct 2026'))
    E.append(('uc-cap', 'fully immunized (Jan 2026 ' + D + ' Sep 2026)',
              'fully immunized (Jan 2026 ' + D + ' Oct 2026)'))
    # source hint
    E.append(('hint-period', '<b>Jan 2026 ' + D + ' Sep 2026</b> (year to date, export saved',
              '<b>Jan 2026 ' + D + ' Oct 2026</b> (year to date, export saved'))
    E.append(('hint-exact',
              '<b>Sep 2026 is now a complete single-month export</b>, not the part-report the archive used to hold: the Jan'
              + D + 'Sep months add up exactly to the year-to-date figures above.',
              '<b>The year-to-date figures above are the complete Jan' + D + 'Oct 2026 total</b> from the newest UC-wise '
              'export; October in the monthly archive is still a part-report, so the archive months are not added to it.'))
    # static fallback and the runtime fallback's YTD branch
    E.append(('egtcap-static', 'id="eGTCap">Coverage % = doses given \u00f7 target for Jan 2026 ' + D + ' Sep 2026 (newborns',
              'id="eGTCap">Coverage % = doses given \u00f7 target for Jan 2026 ' + D + ' Oct 2026 (newborns'))
    E.append(('egtcap-js', ":'Coverage % = doses given \u00f7 target for Jan 2026 " + D + " Sep 2026 (newborns",
              ":'Coverage % = doses given \u00f7 target for Jan 2026 " + D + " Oct 2026 (newborns"))
    # download-card prose
    E.append(('dl-note', 'the Jan' + D + 'Sep 2026 year-to-date total is always on offer as its own row',
              'the Jan' + D + 'Oct 2026 year-to-date total is always on offer as its own row'))
    E.append(('dl-cap',
              '<b>Sep 2026</b> is the complete single-month export and <b>Year to date</b> is the Jan' + D + 'Sep 2026 total',
              '<b>Sep 2026</b> is the newest complete UC month and <b>Year to date</b> is the Jan' + D + 'Oct 2026 total'))
    # numbers table caption
    E.append(('en-cap', 'Jan' + D + 'Dec 2025 and Jan' + D + 'Sep 2026 (UC-wise monthly exports)',
              'Jan' + D + 'Dec 2025 and Jan' + D + 'Oct 2026 (UC-wise monthly exports)'))
    # antigen coverage by year (column y26 reads EPI, so it is now Jan-Oct)
    E.append(('ey-tt', "tt:'Jan " + D + " Sep 2026'", "tt:'Jan " + D + " Oct 2026'"))
    E.append(('ey-dl', 'from 2025 to Jan' + D + 'Sep 2026, in percentage points',
              'from 2025 to Jan' + D + 'Oct 2026, in percentage points'))
    E.append(('ey-cap', '2026 is the Jan ' + D + ' Sep year to date from the UC-wise export',
              '2026 is the Jan ' + D + ' Oct year to date from the UC-wise export'))
    # period list builder
    E.append(('ex-comment', '2026 exists only as one Jan-Sep UC total', '2026 exists only as one Jan-Oct UC total'))
    E.append(('ex-lab-uc',
              "lab:'Jan" + D + "Sep 2026',type:'Year to date',mn:'Jan" + D + "Sep 2026 (year to date)'",
              "lab:'Jan" + D + "Oct 2026',type:'Year to date',mn:'Jan" + D + "Oct 2026 (year to date)'"))
    E.append(('ex-lab-d', "if(EXY===2026)ps.push({mo:'',yr:'2026',lab:'Jan" + D + "Sep 2026'",
              "if(EXY===2026)ps.push({mo:'',yr:'2026',lab:'Jan" + D + "Oct 2026'"))
    # month-list hint: October's UC export is a part-report, so the complete months still end at Sep
    E.append(('hint-months-1', 'UC months run Jan' + D + 'Dec 2023, Jan' + D + 'Dec 2025 and Jan' + D + 'Sep 2026, plus the 2026 year-to-date total.',
              'UC months run Jan' + D + 'Dec 2023, Jan' + D + 'Dec 2025 and Jan' + D + 'Sep 2026 (October UC export is a part-report), plus the 2026 year-to-date total.'))
    E.append(('hint-months-2', 'UC rows are published month by month for Jan' + D + 'Dec 2023, Jan' + D + 'Dec 2025 and Jan' + D + 'Sep 2026, so the ',
              'UC rows are published month by month for Jan' + D + 'Dec 2023, Jan' + D + 'Dec 2025 and Jan' + D + 'Sep 2026 (October UC export is a part-report), so the '))
    E.append(('hint-tick', 'tick "Jan' + D + 'Sep 2026 (year to date)" for the 2026 UC total',
              'tick "Jan' + D + 'Oct 2026 (year to date)" for the 2026 UC total'))
    # workbook notes
    E.append(('wb-src', 'UC-wise year-to-date export (Jan ' + D + ' Sep).', 'UC-wise year-to-date export (Jan ' + D + ' Oct).'))
    E.append(('wb-oct-1', 'Oct 2026 is the newest complete single-month export.',
              'Oct 2026 is the newest single month: complete at district grain, but a part-report at UC grain.'))
    E.append(('wb-oct-2', 'The year-to-date row is still the Jan ' + D + ' Sep 2026 total (no Jan ' + D + ' Oct year-to-date export has been downloaded)',
              'The year-to-date row is the complete Jan ' + D + ' Oct 2026 total from the UC-wise year-to-date export'))
    # emnote under the month picker
    E.append(('emnote', 'Jan' + D + 'Dec 2025 and Jan' + D + 'Sep 2026, plus the 2026 year to date.',
              'Jan' + D + 'Dec 2025 and Jan' + D + 'Oct 2026, plus the 2026 year to date.'))
    # brief/deck strings
    E.append(('rb-src', 'EPI-MIS Jan' + D + 'Sep 2026', 'EPI-MIS Jan' + D + 'Oct 2026'))
    E.append(('deck-title', "Jan" + D + "Sep 2026','Routine EPI is not carrying the load'",
              "Jan" + D + "Oct 2026','Routine EPI is not carrying the load'"))
    E.append(('deck-target', 'Target for Jan' + D + 'Sep 2026: ', 'Target for Jan' + D + 'Oct 2026: '))
    E.append(('deck-scope', '2026 only. January' + D + 'September for routine EPI',
              '2026 only. January' + D + 'October for routine EPI'))
    E.append(('brief-window', 'on the same Jan' + D + 'Sep window.', 'on the same Jan' + D + 'Oct window.'))
    E.append(('brief-h', 'Routine EPI, Jan' + D + 'Sep 2026', 'Routine EPI, Jan' + D + 'Oct 2026'))
    E.append(('pd-title', "Jan" + D + "Sep 2026','Routine coverage carries the December round'",
              "Jan" + D + "Oct 2026','Routine coverage carries the December round'"))
    return E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    rows_js = srcutil.read_text(OUT_EPI).strip()
    with open(OUT_META, encoding='utf-8') as f:
        meta = json.load(f)
    meta_js = srcutil.dumps(meta)
    E = edits()

    cfg, vs = dashpatch.load_variants()
    old_stamp = dashpatch.get_stamp(vs[0])
    for v in vs:
        v.require(dashpatch.get_stamp(v) == old_stamp, 'variants disagree on the visible stamp')
        v.require('Jan 2026 - Sep 2026' in dashpatch.get_payload(v.text, 'EPIYTD'),
                  'EPIYTD is not the Sept period - this patch expects that vintage')
        for name, old, new in E:
            n = v.count(old)
            v.require(n == 1, 'anchor "%s" found %d times (expected 1)' % (name, n))
        dashpatch.swap_payload(v, 'EPI', rows_js)
        dashpatch.swap_payload(v, 'EPIYTD', meta_js)
        for name, old, new in E:
            v.text = v.text.replace(old, new)
        v.changes.append('YTD labels Sep -> Oct')

    new_stamp = dashpatch.pkt_stamp()
    for v in vs:
        dashpatch.set_stamp(v, new_stamp, old_stamp)
        v.require('Jan' + D + 'Sep 2026' in v.text, 'whole-file path lost the en dash - encoding problem')
    dashpatch.commit_variants(vs)
    dashpatch.check_identical(cfg, vs)

    rows = json.loads(rows_js)
    tot = lambda k: sum((r.get(k) or 0) for r in rows)
    note = (
        'EPI routine coverage moved from Jan' + D + 'Sep to Jan' + D + 'Oct 2026 from the UC-wise EPI-MIS year-to-date '
        'export %s (saved %s): %s UCs in %s districts, %s matched to the polio UC list, %d district-less all-zero rows '
        'excluded. Totals: BCG %s, Penta-1 %s, Penta-3 %s, MR-1 %s, MR-2 %s. The UC year-to-date row is complete for '
        'October; October in the monthly archive is still a part-report (about 53%% of the district total), so UC and '
        'Tehsil rows stay switched off for it and it downloads at district grain, while the district-month file already '
        'carries a complete October (100,728 BCG). The UC year-to-date and the district-month archive differ by 22 BCG / '
        '28 Penta-1 doses (~0.002%%), so the caption no longer claims the months add up exactly. Labels moved from Sep to '
        'Oct across the header, EPI section, year table, download card, workbook notes and the brief/deck strings; EPIM, '
        'EMETA and EPIUC are untouched. Timestamp refresh %s PKT.'
        % (meta['src'], meta['got'], format(meta['ucs'], ','), meta['dists'], format(meta['matched'], ','),
           meta['excluded'], format(tot('bcg'), ','), format(tot('p1'), ','), format(tot('p3'), ','),
           format(tot('mr1'), ','), format(tot('mr2'), ','), new_stamp))

    for v in vs:
        print('  %-42s %+9d chars  %s' % (v.rel, v.delta(), '; '.join(v.changes)))
    print('stamp: %s -> %s' % (old_stamp, new_stamp))
    print('note : %s' % note)
    if a.dry_run:
        print('DRY RUN - nothing written')
        return 0
    dashpatch.write_variants(vs)
    dashpatch.append_version(cfg, note)
    st = srcutil.load_state()
    rec = srcutil.stat_rec(OUT_EPI)
    st['datasets']['epi'] = {
        'source': rec,
        'file_id': 'manual|%s' % rec['name'],
        'payload_sha1': srcutil.sha1_text(rows_js),
        'chars': len(rows_js),
        'summary': 'manual inject: %s, %s' % (meta['per'], meta['src']),
        'stamp': new_stamp,
        'at': dashpatch.pkt_stamp().replace(' ', 'T'),
    }
    srcutil.save_state(st)
    print('written (no commit, no push)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
