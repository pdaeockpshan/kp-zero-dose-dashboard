# -*- coding: utf-8 -*-
"""Derive the SNID Nov-26 / Sept-26 validation delta from the three 15-Dec-2026 form-200 exports.

The register files every row by PerviousActivityName - the round actually validated - which is the
rule _val_nov_ingest.py was published under, so the Nov-26 block is the union of the Nov-labelled
records from all three exports (446 in-round from the Nov campaign's own forms, 1,567 post-round by
NID Dec-26 teams, 247 post-round by the Dec-26 extended-age track; the record-id sets are disjoint).
Sept-26 and KP Special Aug-Sep 2026-3 only receive the records no earlier export carried, because
their published blocks were already harvested from the 01/12/17-Oct, 18-Nov and 07-Dec exports.
The 49 rows filed against the still-live NID Dec-26 round are held back until it closes.

No name, card number, address, CNIC or contact column is read: epi_card_number is reduced to a
present/absent flag, and the duplicate test is record-id repetition only, which is narrower than the
name-level screen the 07-Dec read used - that gap is disclosed rather than papered over.
"""
import collections
import csv
import io
import json
import os
import sys
import zipfile

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DL = r'C:\Users\HD\Downloads'
sys.path.insert(0, HERE)
import dashpatch as dp  # noqa: E402
from _val_nov_ingest import build, merge, NOV, SEP, SUM_KEYS  # noqa: E402

REC = 'pk_app_zero_dose_validation_children_campaign_id'
ASOF = 'SNID Nov 2026'
CUR = ('NID December 2026', 'Ext. Age - NID Dec 2026')
KEEP = ('province_name', 'district_name', 'tehsil_name', 'uc_name', 'uc_id', 'unique_id',
        'ActivityName', 'PerviousActivityName', REC, 'date_created', 'vaccinated',
        'rpt_cov_epi_tech', 'permanent_reg_entry', 'verified_through', 'age', 'gender',
        'designation_title', 'covered_zd_permanent_register', 'epi_card_number', 'no_of_child')
SOURCES = (('file1 in-round', 'report_2026-12-15_23-08-55.zip', 'SNID November 2026'),
           ('file2 post-round', 'report_2026-12-15_23-09-10.zip', 'NID December 2026'),
           ('file3 ext-age', 'report_2026-12-15_23-09-18.zip', 'Ext. Age - NID Dec 2026'))
PRIOR = ('Zero_Dose_Coverage_Validation-200_combined_2026-10-01_15-08-41.csv',
         'Zero_Dose_Coverage_Validation-200_combined_2026-10-12_13-24-00.csv',
         'Zero_Dose_Coverage_Validation-200_combined_2026-10-17_18-36-37.csv',
         'Zero_Dose_Coverage_Validation-200_combined_2026-10-17_18-39-48.csv',
         'Zero_Dose_Coverage_Validation-200_combined_2026-11-18_11-24-35.csv',
         'Zero_Dose_Coverage_Validation-200_combined_2026-12-07_13-39-35.csv')
CAMP_MAP = {'SNID November 2026': NOV, 'SNID Sep 2026': SEP,
            'KP Special Aug-Sep 2026-3': 'KP Special Aug-Sep 2026-3'}


def yn(v):
    s = str(v).strip().lower()
    return 'Yes' if s in ('yes', 'y', '1', 'true') else 'No' if s in ('no', 'n', '0', 'false') else ''


def rows_from(fh, label):
    rd = csv.reader(fh)
    header = [c.strip().lstrip('﻿') for c in next(rd)]
    ix = {c: i for i, c in enumerate(header)}
    miss = [c for c in KEEP if c not in ix]
    assert not miss, (label, miss)
    out = []
    for r in rd:
        if not any(x.strip() for x in r):
            continue
        if r[ix['province_name']].strip().upper() not in ('KP', 'KHYBER PAKHTUNKHWA'):
            continue
        if not r[ix['ActivityName']].strip() or not r[ix['uc_id']].strip():
            continue
        d = {c: r[ix[c]].strip() for c in KEEP}
        d['src'] = label
        out.append(d)
    return out


def frame(rows, camp):
    df = pd.DataFrame(rows)
    df['fresh'] = df.get('fresh').fillna(False).astype(bool) if 'fresh' in df else False
    df = df[df['PerviousActivityName'].isin(camp)].copy()
    df['cp'] = df['PerviousActivityName'].map(CAMP_MAP)
    assert df['cp'].notna().all(), sorted(set(df['PerviousActivityName']) - set(CAMP_MAP))
    df['c'] = df['uc_id'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    df['dt'] = pd.to_datetime(df['date_created'], format='%d-%b-%Y %H:%M:%S', errors='coerce')
    assert df['dt'].notna().all(), 'unparsed date_created'
    df['vac'] = df['vaccinated'].map(yn)
    df['epi'] = df['rpt_cov_epi_tech'].map(yn)
    df['reg'] = df['permanent_reg_entry'].map(yn)
    df['vt'] = pd.to_numeric(df['verified_through'], errors='coerce')
    df['age_n'] = pd.to_numeric(df['age'], errors='coerce')
    cardv = df['epi_card_number'].astype(str).str.strip()
    df['card'] = df['epi_card_number'].notna() & ~cardv.isin(['', '0', 'nan', 'None', '-'])
    df['regc'] = pd.to_numeric(df['covered_zd_permanent_register'], errors='coerce')
    cid = df[REC]
    df['dup'] = cid.notna() & cid.duplicated(keep=False)
    df['a5'] = (df['age_n'] >= 5) | df['age_n'].isna()
    return df


def main():
    prior = set()
    for f in PRIOR:
        with io.open(os.path.join(DL, f), encoding='utf-8-sig', newline='') as fh:
            for r in rows_from(fh, 'prior'):
                if r[REC]:
                    prior.add(r[REC])
    print('prior record ids %d' % len(prior))

    allrows, frames = [], {}
    for label, z, act in SOURCES:
        with zipfile.ZipFile(os.path.join(DL, z)) as zf:
            inner = [n for n in zf.namelist() if n.lower().endswith('.csv')]
            assert len(inner) == 1, inner
            with zf.open(inner[0]) as raw:
                rows = rows_from(io.TextIOWrapper(raw, encoding='utf-8-sig', newline=''), label)
        print('%-18s ActivityName %s -> usable %d' % (label, act, len(rows)))
        seen = collections.Counter()
        for r in rows:
            seen[r['PerviousActivityName']] += 1
            if not r[REC] or r[REC] not in prior:
                r['fresh'] = True
        print('   by round validated %s' % dict(seen))
        print('   records not in any earlier export %d'
              % sum(1 for r in rows if r['PerviousActivityName'] != '' and r.get('fresh')))
        allrows += rows
        frames[label] = rows

    df = frame(allrows, set(CAMP_MAP))
    held = collections.Counter(r['PerviousActivityName'] for r in allrows
                               if r['PerviousActivityName'] in CUR)
    # The Nov campaign's own teams also filed 446 Nov-26 self-validations. The published Nov block
    # has always been the post-round return (the 07-Dec read came from the same Dec-26 activity), so
    # the in-round rows are counted here for disclosure but kept out of the block.
    inround = df[(df['cp'] == NOV) & (df['src'] == 'file1 in-round')]
    df = df.drop(inround.index)
    nov_all = df[df['cp'] == NOV]
    fresh = df[df['fresh']]
    print('\nunion rows %d | Nov published %d | in-round held out %d | current round held %s'
          % (len(df), len(nov_all), len(inround), dict(held)))
    print('   in-round cut: children %d | UCs %d | forms %d | districts %d | vaccinated %d | not %d | %s .. %s'
          % (len(inround), len({r for r in inround.c}), len({r for r in inround.unique_id}),
             len({r for r in inround.district_name}), (inround.vac == 'Yes').sum(),
             (inround.vac == 'No').sum(),
             inround.dt.min().strftime('%d-%b-%Y'), inround.dt.max().strftime('%d-%b-%Y')))
    print('   post-round by source %s' % dict(collections.Counter(nov_all.src)))
    print('fresh (never exported before) %d by round %s'
          % (len(fresh), dict(collections.Counter(fresh['cp']))))

    cfg, _ = dp.load_variants()
    src = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read()
    ZD = json.loads(dp.get_payload(src, 'ZD'))
    VUC = json.loads(dp.get_payload(src, 'VUC'))

    VAL, VCH, uci, unmapped = build(df, ZD, VUC)
    freshdf = df[df['fresh']].copy()
    dV, dC, dU, _ = build(freshdf, ZD, VUC)
    print('full VAL rows %d | fresh-only VAL rows %d | unmapped UCs %d'
          % (len(VAL), len(dV), len(unmapped)))

    def rpt(tag, rows, sub):
        for cp in sorted({r['cp'] for r in rows}):
            g = [r for r in rows if r['cp'] == cp]
            d = sub[sub['cp'] == cp]['dt']
            print('   %-5s %-26s UC rows %4d children %6d forms %6d vy %6d vn %5d a5 %4d rg %6d ov %4d du %3d | %s .. %s'
                  % (tag, cp, len(g), sum(r['n'] for r in g), sum(r['f'] for r in g),
                     sum(r['vy'] for r in g), sum(r['vn'] for r in g), sum(r['a5'] for r in g),
                     sum(r['rg'] or 0 for r in g), sum(r['ov'] for r in g),
                     sum(r['du'] for r in g),
                     d.min().strftime('%d-%b-%Y'), d.max().strftime('%d-%b-%Y')))
    rpt('full', VAL, df)
    rpt('fresh', dV, freshdf)
    print('   VCH full %d by round %s' % (len(VCH), dict(collections.Counter(r['cp'] for r in VCH))))
    print('   VCH fresh %d by round %s' % (len(dC), dict(collections.Counter(r['cp'] for r in dC))))
    print('   VCH flags full %s' % dict(collections.Counter(f for r in VCH for f in r['fl'].split(','))))
    print('   VCH flags fresh %s' % dict(collections.Counter(f for r in dC for f in r['fl'].split(','))))

    out = {'VAL': VAL, 'VCH': VCH, 'DVAL': dV, 'DVCH': dC,
           'UCI': {k: v for k, v in uci.items()},
           'held': dict(held), 'unmapped': sorted(unmapped),
           'inround': {'n': len(inround), 'u': len({r for r in inround.c}),
                       'f': len({r for r in inround.unique_id}),
                       'd': len({r for r in inround.district_name}),
                       'vy': int((inround.vac == 'Yes').sum()),
                       'fr': inround.dt.min().strftime('%d-%b-%Y'),
                       'to': inround.dt.max().strftime('%d-%b-%Y')},
           'nov_span': [nov_all.dt.min().strftime('%d-%b-%Y'),
                        nov_all.dt.max().strftime('%d-%b-%Y')]}
    # Entry-date spans per round, over the records rather than over VCH (which only carries the
    # flagged rows), so VCAMP's "to" and the register's entry bound describe the whole read.
    def spans(sub):
        return {cp: [g.dt.min().strftime('%d-%b-%Y'), g.dt.max().strftime('%d-%b-%Y')]
                for cp, g in sub.groupby('cp')}
    out['span_all'] = spans(df)
    out['span_fresh'] = spans(freshdf)
    with io.open(os.path.join(HERE, '_val_dec15.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(out, fh, ensure_ascii=False)
    print('\nwrote _val_dec15.json')


if __name__ == '__main__':
    main()
