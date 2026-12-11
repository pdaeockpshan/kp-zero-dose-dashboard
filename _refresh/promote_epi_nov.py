"""Promote Nov 2026 from an in-progress month to a complete published month.

The owner confirmed November is complete and the 11-Dec UC-wise export backs it:
every district filed, the UC rows re-add to the EPIM district totals exactly
(96,072 BCG / 89,629 Penta-1 over 102,780 newborns), and no UC row is missing.

Payloads (all four variants):
  EPIYTD  per Jan-Nov 2026; src names both exports.
  EMETA   Nov loses prog/pt/rep/nd; per/to/last_full/src move to Nov.
  EPI     Nov doses AND targets added to every UC row (the register was a
          10-month Jan-Oct total, so an 11-month total needs the Nov target too).
  EPIUC   2026-11 appended to the month list and every key's series.
  EPIM    untouched - its Nov district rows were already exact.

Text: every 2026 period label moves to Nov, the November-in-progress prose is
removed, the export workbook sources/caveats are rewritten, and the routine-EPI
deck slide switches its newest complete month from Oct to Nov.

Usage: python _refresh/promote_epi_nov.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

OUT = srcutil.OUT
KEYS = ['n', 's', 'bcg', 'opv0', 'opv1', 'opv2', 'opv3', 'p1', 'p2', 'p3',
        'pcv1', 'pcv2', 'pcv3', 'ipv1', 'ipv2', 'rota1', 'rota2', 'mr1', 'mr2', 'tcv', 'fi']
NOV = '2026-11'
GOT = '11-Dec-2026 15:40'


def rj(path):
    with open(os.path.join(OUT, path), encoding='utf-8') as f:
        return json.load(f)


def payload(v, name):
    return json.loads(dashpatch.get_payload(v.text, name).replace(r'<\/', '</'))


def build_epi(v, nov):
    epi = payload(v, 'EPI')
    assert len(epi) == len(nov) == 1459, (len(epi), len(nov))
    for i, (r, n) in enumerate(zip(epi, nov)):
        assert r['ec'] == n['ec'], (i, r['ec'], n['ec'])
        assert set(r) >= set(KEYS), sorted(set(KEYS) - set(r))
        for k in KEYS:
            r[k] = (r.get(k) or 0) + (n.get(k) or 0)
    tot = {k: sum(r[k] for r in epi) for k in ('n', 's', 'bcg', 'p1')}
    return epi, tot


def build_epiuc(v, nov):
    eu = payload(v, 'EPIUC')
    assert len(eu['rows']) == 1459 and len(eu['mo']) == 34, (len(eu['rows']), len(eu['mo']))
    assert eu['mo'][-1]['mo'] == '2026-10', eu['mo'][-1]
    assert set(eu['k']) == set(KEYS), sorted(set(eu['k']) ^ set(KEYS))
    epi = payload(v, 'EPI')
    for i, (r, n) in enumerate(zip(epi, nov)):
        assert r['ec'] == n['ec'], (i, r['ec'], n['ec'])
    eu['mo'].append({'mo': NOV, 'l': 'Nov 2026'})
    for i, w in enumerate(eu['rows']):
        assert all(len(s) == 34 for s in w), i
        for j, k in enumerate(eu['k']):
            w[j].append(nov[i][k])
    eu['per'] = 'Jan 2023 - Nov 2026'
    eu['to'] = NOV
    eu['src'] = 'EPI-MIS UC-wise monthly exports 2023-01 to 2026-11 (35 files)'
    eu['got'] = GOT
    return eu


def build_emeta(v):
    em = payload(v, 'EMETA')
    assert em['months'][-1]['mo'] == NOV and em['months'][-1].get('prog')
    em['months'][-1] = {'mo': NOV, 'l': 'Nov 2026', 'pt': False, 'rp': None}
    em['per'] = 'Jan 2023 – Nov 2026'
    em['to'] = NOV
    em['last_full'] = 'Nov 2026'
    em['src'] = ('epi_months_2023-01_2026-11 (47 monthly exports: 34 UC-wise, '
                 '13 district-level)')
    return em


def build_epiytd(v):
    yt = payload(v, 'EPIYTD')
    assert yt['to'] == '2026-10', yt
    yt['per'] = 'Jan 2026 - Nov 2026'
    yt['to'] = NOV
    yt['asof'] = '2026-12-11'
    yt['got'] = GOT
    yt['src'] = ('Consolidated_Facility_Wise_Vaccination_of_Childern_and_Women (48).xls '
                 '(Jan-Oct, 25-Nov-2026) + (52).xls (Nov, 11-Dec-2026)')
    return yt


# (old, new, expected occurrences) - applied in order, after the payload swaps
TXT = [
    # 1817 - the hint that still described November as 2-of-37 in progress
    ("<b>The year-to-date figures above are the complete Jan–Oct 2026 total</b> from the newest "
     "UC-wise export; October is complete in the monthly archive too, so it now has UC rows as "
     "well. <b>November 2026 has started arriving from 2 of 37 districts</b> and sits in the month "
     "picker as an in-progress month: it is doses recorded so far, not coverage, and it is not part "
     "of the year-to-date total above.",
     "<b>The year-to-date figures above are the complete Jan–Nov 2026 total</b> — the UC-wise "
     "year-to-date export for January–October with November added from its monthly export; "
     "November is complete at UC grain in the monthly archive too.", 1),
    ("(year to date, export saved <span id=\"eSrc\"></span>)",
     "(year to date, exports saved <span id=\"eSrc\"></span>)", 1),

    # 1876 - newest complete UC month
    ("<b>Oct 2026</b> is the newest complete UC month",
     "<b>Nov 2026</b> is the newest complete UC month", 1),

    # 6126 / 6128 - the UC register is no longer one YTD export
    ("'+(EM?'single-month':'year-to-date')+' export.'+(pr?'",
     "'+(EM?'single-month export.':'year-to-date export with November added from its monthly "
     "export.')+(pr?'", 1),
    ("!EM?'the UC-wise year-to-date export':",
     "!EM?'the UC-wise year-to-date export with November added from its monthly export':", 1),

    # 6295 - workbook source note
    ("add('Sources','2023, 2025 and 2026 months: UC-wise single-month EPI-MIS exports · 2024 months: "
     "district-level EPI-MIS monthly exports · 2026 year to date: UC-wise year-to-date export "
     "(Jan – Oct).');",
     "add('Sources','2023, 2025 and 2026 months: UC-wise single-month EPI-MIS exports · 2024 months: "
     "district-level EPI-MIS monthly exports · 2026 year to date: UC-wise year-to-date export "
     "(Jan – Oct, saved 25-Nov-2026) with the November monthly export added (Jan – Nov).');", 1),

    # 6297 / 6298 - newest complete month note replaces the in-progress note
    ("add('Oct 2026','Oct 2026 is the newest complete single month, at both district and UC grain. "
     "The year-to-date row is the complete Jan – Oct 2026 total from the UC-wise year-to-date "
     "export — do not add the two together.');",
     "add('Nov 2026','Nov 2026 is the newest complete single month, at both district and UC grain. "
     "The year-to-date row is the Jan – Nov 2026 total — the UC-wise year-to-date export with "
     "November added — do not add the two together.');", 1),
    ("  add('Nov 2026','Nov 2026 is in progress — all 37 districts have filed, but EPI-MIS is still "
     "compiling the month and entries are still arriving, so it is not offered here; it joins the "
     "workbook once the month is compiled.');\r\n", '', 1),

    # 6386 / 6503 - generic month wording instead of naming November
    ("remain year-to-date; November joins the year-to-date total once the month is compiled.",
     "remain year-to-date; the month joins the year-to-date total once it is compiled.", 1),
    ("isProg(EM)?'November 2026 is in progress — UC coverage appears once the month is compiled'",
     "isProg(EM)?emLab(EM)+' is in progress — UC coverage appears once the month is compiled'", 1),

    # 6609 - archive example month (Oct now exists at UC grain)
    ("(e.g. Oct 2026)", "(e.g. Dec 2026)", 1),

    # 8602 / 8839 / 8841 / 8846 - routine EPI deck slide: newest complete month
    ("r.mo==='2026-10'", "r.mo==='2026-11'", 1),
    ("'Routine EPI — antigen coverage, Oct 2026','Monthly contact coverage",
     "'Routine EPI — antigen coverage, Nov 2026','Monthly contact coverage", 1),
    ("s:'all antigens, Oct 2026'", "s:'all antigens, Nov 2026'", 1),
    ("title:'Coverage % by antigen — Oct 2026'",
     "title:'Coverage % by antigen — Nov 2026'", 1),

    # 23985 - brief method scope
    ("January–October for routine EPI", "January–November for routine EPI", 1),
    # 24595 - one-pager note
    ("on the same Jan–Oct window", "on the same Jan–Nov window", 1),

    # every remaining 2026 period label
    ("Jan 2026 – Oct 2026", "Jan 2026 – Nov 2026", 6),
    ("Jan–Oct 2026", "Jan–Nov 2026", 17),
    ("Jan – Oct 2026", "Jan – Nov 2026", 1),
    ("Jan – Oct year to date", "Jan – Nov year to date", 1),
]


def main():
    cfg, vs = dashpatch.load_variants()
    nov = rj('epi_ytd_52.json')
    tot = {k: sum((r.get(k) or 0) for r in nov) for k in ('n', 's', 'bcg', 'p1')}
    assert tot == {'n': 102780, 's': 97329, 'bcg': 96072, 'p1': 89629}, tot

    epi, etot = build_epi(vs[0], nov)
    assert etot == {'n': 1130522, 's': 1070617, 'bcg': 1080981, 'p1': 1072745}, etot
    payloads = [('EPI', srcutil.dumps(epi)),
                ('EPIUC', srcutil.dumps(build_epiuc(vs[0], nov))),
                ('EMETA', srcutil.dumps(build_emeta(vs[0]))),
                ('EPIYTD', srcutil.dumps(build_epiytd(vs[0])))]

    for v in vs:
        for name, js in payloads:
            dashpatch.swap_payload(v, name, js)
        for old, new, want in TXT:
            n = v.count(old)
            v.require(n == want, 'anchor found %d times (want %d): %s' % (n, want, old[:90]))
            v.text = v.text.replace(old, new)
        dashpatch.assert_crlf(v)
        print('%s: %s' % (v.rel, '; '.join(v.changes)))
    dashpatch.check_identical(cfg, vs)
    dashpatch.write_variants(vs)
    print('OK promote_epi_nov EPI n %d s %d bcg %d p1 %d; EPIUC 35 months; %d text edits'
          % (etot['n'], etot['s'], etot['bcg'], etot['p1'], len(TXT)))


if __name__ == '__main__':
    main()
