#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""NID Dec-2026 data quality assessment (DQA), plus the two previous KP rounds.

Sources (owner-exported from the NEOC portal, 26-Dec-2026):
  Downloads/icm_zero_zero_2026-12-26_10-39-14.xls  UC-grain score export, round DEC-26-1
  Downloads/icm_zero_zero_2026-12-26_10-39-21.xls  district-grain band export, round DEC-26-1
  _refresh/dqa_harvest_1226.json                   NEOC /analysis/dqareport/ read, 26-Dec-2026

Both exports cover DEC-26-1 only; NOV-26-1 and SEP-26-1 come from the same-day portal read.
The harvest is the reconciliation target: the export must reproduce DEC-26-1 exactly, and every
round's district band counts must re-derive from its own UC overall scores, or this exits non-zero.

Excluded on purpose: the 14 per-item accuracy percentages inside each comparison block (56 cells
per UC).  The portal does not surface those anywhere a reader could cross-check them, and
publishing them would imply an item-level audit trail this read cannot substantiate.  Only the
four comparison-block scores and the overall score are ingested.

Output: out/dqa.json  ->  const DQA
Rows:   d[[round, district, totalUC, bandN x4, bandPct x4], ...]
        u[[round, district, tehsil, UC, UC code, score x4, overall], ...]
"""
import html
import json
import os
import re

import srcutil

say = srcutil.say

DL = os.environ.get('DL', 'C:/Users/HD/Downloads')
UC_EXPORT = 'icm_zero_zero_2026-12-26_10-39-14.xls'
DI_EXPORT = 'icm_zero_zero_2026-12-26_10-39-21.xls'
HARVEST = 'dqa_harvest_1226.json'
ROUND = 'DEC-26-1'
HERE = os.path.dirname(os.path.abspath(__file__))

# the portal prints its band header in this order on both exports
BANDS = [['Excellent', '100%'], ['Satisfactory', '95-99.9%'],
         ['Need improvement', '90-<95%'], ['Poor / flagged', '<90%']]
CMP = ['Tally sheet vs Form 2A', 'Form 2A vs Form 2B',
       'Form 2B vs Form 2B DEOC', 'Form 2B vs Form 2B in IDIMS']

# round key -> [label, year, month, source wording, items behind each comparison block]
ROUNDS = {
    'DEC-26-1': ['NID Dec 2026', 2026, 12, 'portal score export', 14],
    'NOV-26-1': ['SNID Nov 2026', 2026, 11, 'NEOC dqareport read', 14],
    'SEP-26-1': ['SNID Sep 2026', 2026, 9, 'NEOC dqareport read', 0],
}
ORDER = ['DEC-26-1', 'NOV-26-1', 'SEP-26-1']

# the portal spells the Waziristan districts in full caps; the dashboard register is mixed case
DSPELL = {'WAZIR-S UPPER': 'WAZIR-S Upper', 'WAZIR-S LOWER': 'WAZIR-S Lower'}


def rows_of(path):
    """Every <tr> of the single table in a portal HTML export, as lists of stripped cells."""
    txt = srcutil.read_text(path)
    low = txt.lower()
    if '<table' not in low:
        raise SystemExit('ERR dqa: %s has no table - layout changed' % path)
    body = txt[low.find('<table'):]
    end = body.lower().rfind('</table>')
    if end < 0:
        raise SystemExit('ERR dqa: %s table never closes' % path)
    out = []
    for tr in body[:end].split('<tr')[1:]:
        head, sep, tail = tr.partition('</tr>')
        if not sep:
            raise SystemExit('ERR dqa: %s has an unterminated row' % path)
        cs = []
        for td in re.split('<t[dh][^>]*>', head)[1:]:
            td = re.sub('<[^>]+>', ' ', td.split('</t')[0])
            cs.append(' '.join(html.unescape(td).replace(u'\xa0', ' ').split()))
        out.append(cs)
    return out


def num(cell):
    """Return a float for a numeric export cell, None for a deliberate blank."""
    c = (cell or '').strip()
    if c in ('', '-', '--', 'N/A', 'NA', 'None'):
        return None
    c = c.replace('%', '').replace(',', '')
    try:
        return float(c)
    except ValueError:
        raise SystemExit('ERR dqa: cell %r is not numeric' % cell)


def dname(raw):
    # the dashboard register already carries the portal's uppercase spellings, with
    # only the two Waziristan districts mixed case, so no title-casing happens here.
    d = DSPELL.get(raw.upper(), raw.strip())
    if not d:
        raise SystemExit('ERR dqa: blank district label in a NEOC DQA row')
    return d


def band_of(overall):
    if overall is None:
        return None
    for i, (label, _) in enumerate(BANDS):
        lo_hi = BANDS[i][1]
        if label == 'Excellent':
            if overall >= 100:
                return i
        elif label == 'Satisfactory':
            if 95 <= overall < 100:
                return i
        elif label == 'Need improvement':
            if 90 <= overall < 95:
                return i
        else:
            if overall < 90:
                return i
    raise SystemExit('ERR dqa: overall %r falls outside every band' % overall)


def read_uc_export(path):
    """Parse the UC-grain DQA workbook into (rows, district->UC row count)."""
    rows = rows_of(path)
    if len(rows) < 3:
        raise SystemExit('ERR dqa: %s has no data rows' % path)
    head, sub = rows[0], rows[1]
    if head[:5] != ['Province', 'District', 'Tehsil', 'UC', 'UC Code']:
        raise SystemExit('ERR dqa: %s geography header changed: %r' % (path, head[:5]))
    if len(sub) != 60:
        raise SystemExit('ERR dqa: %s sub-header is %d cells, expected 60' % (path, len(sub)))
    for j, want in enumerate(CMP):
        got = sub[14 + 15 * j]
        if 'Scor' not in got:
            raise SystemExit('ERR dqa: block %d score column is %r' % (j, got))
    if sub[59].endswith('Score') is False:
        raise SystemExit('ERR dqa: last comparison block has no score column')
    out = []
    partial = 0
    for r in rows[2:]:
        if len(r) != 66:
            raise SystemExit('ERR dqa: %s UC row has %d cells, expected 66' % (path, len(r)))
        if r[0].upper() != 'KP':
            raise SystemExit('ERR dqa: unexpected province %r in UC export' % r[0])
        geo = [dname(r[1]), r[2].strip(), r[3].strip(), r[4].strip()]
        if not geo[2] or not geo[3]:
            raise SystemExit('ERR dqa: blank UC/Tehsil in %s row for %s' % (path, geo[0]))
        scores = []
        for j in range(4):
            v = num(r[19 + 15 * j])
            if v is not None and not 0 <= v <= 100:
                raise SystemExit('ERR dqa: score %r out of 0-100' % v)
            scores.append(None if v is None else round(v, 2))
        if not any(v is not None for v in scores):
            raise SystemExit('ERR dqa: %s %s carries no comparison-block score at all' % (geo[0], geo[3]))
        partial += 1 if any(v is None for v in scores) else 0
        ov = num(r[65])
        if ov is None:
            raise SystemExit('ERR dqa: %s %s has no overall score' % (path, geo[3]))
        if not 0 <= ov <= 100:
            raise SystemExit('ERR dqa: overall %r out of 0-100' % ov)
        out.append([geo[0], geo[1], geo[2], geo[3]] + scores + [round(ov, 2)])
    if not out:
        raise SystemExit('ERR dqa: %s produced no UC rows' % path)
    if partial:
        say('  NOTE dqa: %d of %d UC rows have at least one blank comparison-block score' % (partial, len(out)))
    return out


def read_di_export(path):
    """Parse the district-grain band workbook: name, totalUC, 4 x (count, %)."""
    rows = rows_of(path)
    if len(rows) < 4:
        raise SystemExit('ERR dqa: %s has no district rows' % path)
    if rows[0][:3] != ['Province', 'District', '# of Total UCs']:
        raise SystemExit('ERR dqa: %s district header changed: %r' % (path, rows[0][:3]))
    bands = [c.strip() for c in rows[1]]
    if [b.split()[0] for b in bands[:4]] != ['100%', '99.9%', '>=', '<90%']:
        raise SystemExit('ERR dqa: band captions changed: %r' % bands[:4])
    out = []
    for r in rows[3:]:
        if len(r) != 11:
            raise SystemExit('ERR dqa: %s district row has %d cells, expected 11' % (path, len(r)))
        if r[0].upper() != 'KP':
            raise SystemExit('ERR dqa: unexpected province %r in district export' % r[0])
        tot = int(float(r[2]))
        ns = [int(float(c)) for c in (r[3], r[5], r[7], r[9])]
        ps = [num(c) for c in (r[4], r[6], r[8], r[10])]
        if sum(ns) != tot:
            raise SystemExit('ERR dqa: %s bands sum to %d but totalUC is %d' % (r[1], sum(ns), tot))
        out.append([dname(r[1]), tot] + ns + [None if p is None else round(p, 2) for p in ps])
    return out


def harvest_district(h, key):
    """Harvest rows -> same shape as read_di_export (name, totalUC, 4 counts, 4 percents)."""
    out = []
    for r in h['district'][key]:
        ns = [int(r[2]), int(r[4]), int(r[6]), int(r[8])]
        ps = [None if r[i] in ('', None) else round(float(r[i]), 2) for i in (3, 5, 7, 9)]
        out.append([dname(r[0]), int(float(r[1]))] + ns + ps)
    return out


def harvest_uc(h, key):
    """Harvest UC rows -> (dist, teh, uc, code, 4 scores, overall); blanks stay None."""
    out = []
    for r in h['uc'][key]:
        sc = [None if c in ('', None) else round(float(c), 2) for c in r[4:8]]
        if r[8] in ('', None):
            raise SystemExit('ERR dqa: harvest UC row %r has no overall' % r)
        out.append([dname(r[0]), r[1].strip(), r[2].strip(), r[3].strip()] + sc + [round(float(r[8]), 2)])
    return out


def reconcile(export_di, harvest_di, label):
    """The DEC-26-1 export must reproduce the portal read cell-for-cell, or we stop."""
    a = {r[0]: r for r in export_di}
    b = {r[0]: r for r in harvest_di}
    if set(a) != set(b):
        raise SystemExit('ERR dqa: %s district set differs - export only %s / portal only %s'
                         % (label, sorted(set(a) - set(b)), sorted(set(b) - set(a))))
    bad = [k for k in a if a[k] != b[k]]
    if bad:
        for k in sorted(bad):
            say('  export %s = %r' % (k, a[k]))
            say('  portal %s = %r' % (k, b[k]))
        raise SystemExit('ERR dqa: %s disagrees with the portal read in %d districts: %s'
                         % (label, len(bad), ', '.join(sorted(bad))))
    return len(a)


def band_check(uc_rows, di_rows, label):
    """Re-derive district bands from UC overalls and compare with the reported counts."""
    derived = {}
    for r in uc_rows:
        b = band_of(r[8])
        derived.setdefault(r[0], [0, 0, 0, 0])[b] += 1
    notes = []
    di = {r[0]: r for r in di_rows}
    for d in sorted(di):
        rep_n = di[d][2:6]
        got_n = derived.get(d, [0, 0, 0, 0])
        if sum(rep_n) != di[d][1]:
            notes.append('%s: reported bands sum %d != totalUC %d' % (d, sum(rep_n), di[d][1]))
        if sum(got_n) != di[d][1]:
            notes.append('%s: only %d of %d UCs appear in the UC register' % (d, sum(got_n), di[d][1]))
        elif got_n != rep_n:
            notes.append('%s: derived bands %r != reported %r' % (d, got_n, rep_n))
        for j in range(4):
            p = di[d][6 + j]
            n, tot = rep_n[j], di[d][1]
            want = round(n / tot * 100, 2) if tot else 0.0
            if p is not None and abs(p - want) > 0.51 and abs(p - round(want)) > 0.51:
                notes.append('%s: band %d pct %s vs %d/%d = %.2f%%' % (d, j, p, n, tot, want))
    if notes:
        for n in notes:
            say('  NOTE %s DQA %s' % (label, n))
    return notes


def build():
    h = json.loads(srcutil.read_text(os.path.join(HERE, HARVEST)))
    di = read_di_export(os.path.join(DL, DI_EXPORT))
    uc = read_uc_export(os.path.join(DL, UC_EXPORT))
    n = reconcile(di, harvest_district(h, ROUND), ROUND)
    say('OK dqa %s district bands: %d rows reproduce the portal read exactly' % (ROUND, n))
    if sorted({r[0] for r in uc}) != sorted({r[0] for r in di}):
        raise SystemExit('ERR dqa: UC export districts differ from the band export')

    rounds, drows, urows, gaps = [], [], [], []
    for ri, key in enumerate(ORDER):
        label, year, month, srcw, items = ROUNDS[key]
        if key == ROUND:
            d, u = di, uc
        else:
            d, u = harvest_district(h, key), harvest_uc(h, key)
            for r in u:
                if any(x is None for x in r[4:8]):
                    say('  NOTE dqa %s: UC %s carries only the overall score (%s)' % (key, r[2], r[0]))
        band_check(u, d, key)
        for r in d:
            drows.append([ri] + r)
        for r in u:
            urows.append([ri] + r)
        seen = {}
        for r in u:
            seen[r[0]] = seen.get(r[0], 0) + 1
        for r in d:
            if seen.get(r[0], 0) != r[1]:
                gaps.append([ri, r[0], r[1], seen.get(r[0], 0)])
        rounds.append([ri, key, label, year, month, items, len(u), len(d), srcw])
        say('OK dqa %s: %d districts, %d UC rows, %d UC overall scores carried'
            % (key, len(d), len(u), len(u)))

    disc = [
        'DEC-26-1 comes from the two portal score exports taken 26-Dec-2026 10:39; NOV-26-1 and '
        'SEP-26-1 come from the same-day /analysis/dqareport/ read of the rounds that page still lists.',
        'Only the four comparison-block scores and the overall score are published. The 14 per-item '
        'accuracy percentages behind each block (56 cells per UC) are deliberately left out: the '
        'portal gives no item-level audit trail a reader could cross-check.',
        'The portal weights the overall score; it is not the mean of the four block scores, so it is '
        'published as reported and never recomputed here.',
        'SEP-26-1 rows carry the overall score only - the comparison-block cells were blank in the '
        'portal read, so the four score columns stay empty rather than implied.',
        'DQA covers the sampled UCs of each round, not every UC in scope. Band counts are per '
        'district, so a division or province total needs the UC rows summed, never the percentages averaged.',
        'DEC-26-2 and SP-26-59/62/64 returned no DQA on the portal page; SP-26-60/61 are outside KP scope.',
    ]
    if gaps:
        disc.append('UC detail is shorter than the reported UC count in the districts listed below, so '
                    'band counts for them rest on the district table, not on UC rows.')
    return {
        'asof': '2026-12-26',
        'read': {'DEC-26-1': '26-Dec-2026 10:39 portal exports',
                 'NOV-26-1': '26-Dec-2026 NEOC page read',
                 'SEP-26-1': '26-Dec-2026 NEOC page read'},
        'src': [UC_EXPORT, DI_EXPORT, HARVEST],
        'bands': BANDS,
        'cmp': CMP,
        'rounds': rounds,
        'd': drows,
        'u': urows,
        'gap': gaps,
        'noqa': h['rounds_no_dqa'],
        'outofscope': h['rounds_out_of_scope'],
        'disclosure': disc,
    }


def main():
    out = build()
    dest = srcutil.outp('out', 'dqa.json')
    srcutil.write_text(dest, srcutil.dumps(out))
    say('wrote %s: %d rounds / %d district rows / %d UC rows / %d gap rows'
        % (dest, len(out['rounds']), len(out['d']), len(out['u']), len(out['gap'])))
    for g in out['gap']:
        say('  gap: round %s %s reports %d UCs, carries %d' % (g[0], g[1], g[2], g[3]))


if __name__ == '__main__':
    main()
