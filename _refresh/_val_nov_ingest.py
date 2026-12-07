"""Ingest the 07-Dec-2026 form-200 export as SNID Nov-26 validation.

Mirrors _pipeline/zd_refresh.py build_val_section derivations. The export's own
ActivityName is 'NID December 2026' (the round the validators were filling);
the campaign actually validated is PerviousActivityName, so rows are filed by
that column: 'SNID November 2026' -> 'SNID Nov 2026' and the 12 late
'SNID Sep 2026' rows merge into the Sept campaign.

Public VCH never carries child/father names, card numbers or monitor names.
"""
import collections
import io
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp  # noqa: E402

CSV = r'C:\Users\HD\Downloads\Zero_Dose_Coverage_Validation-200_combined_2026-12-07_13-39-35.csv'
NOV = 'SNID Nov 2026'
SEP = 'SNID Sep 2026'
CAMP_MAP = {'SNID November 2026': NOV, 'SNID Sep 2026': SEP}


def clean_label(s):
    return str(s).strip()


def yn(v):
    s = str(v).strip().lower()
    return 'Yes' if s in ('yes', 'y', '1', 'true') else 'No' if s in ('no', 'n', '0', 'false') else ''


def load():
    raw = pd.read_csv(CSV, low_memory=False)
    raw.columns = [str(c).strip() for c in raw.columns]
    if 'province_name' in raw.columns:
        pv = raw['province_name'].astype(str).str.strip().str.upper()
        if pv.isin(['KP', 'KHYBER PAKHTUNKHWA']).any():
            raw = raw[pv.isin(['KP', 'KHYBER PAKHTUNKHWA'])].copy()
    raw = raw[raw['ActivityName'].notna() & raw['uc_id'].notna()].copy()
    raw['cp'] = raw['PerviousActivityName'].astype(str).str.strip().map(CAMP_MAP)
    assert raw['cp'].notna().all(), 'unmapped PerviousActivityName: ' + str(raw.loc[raw['cp'].isna(), 'PerviousActivityName'].unique())

    df = raw.copy()
    df['c'] = df['uc_id'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    df['dt'] = pd.to_datetime(df['date_created'], format='%d-%b-%Y %H:%M:%S', errors='coerce') \
        .fillna(pd.to_datetime(df['date_created'], errors='coerce'))
    df['vac'] = df['vaccinated'].map(yn)
    df['epi'] = df['rpt_cov_epi_tech'].map(yn)
    df['reg'] = df['permanent_reg_entry'].map(yn)
    df['vt'] = pd.to_numeric(df['verified_through'], errors='coerce')
    df['age_n'] = pd.to_numeric(df['age'], errors='coerce')
    cardv = df['epi_card_number'].astype(str).str.strip()
    df['card'] = df['epi_card_number'].notna() & ~cardv.isin(['', '0', 'nan', 'None', '-'])
    df['regc'] = pd.to_numeric(df['covered_zd_permanent_register'], errors='coerce')
    nm = df['child_name'].astype(str).str.strip().str.lower().str.replace(r'\s+', ' ', regex=True)
    fn = df['father_name'].astype(str).str.strip().str.lower().str.replace(r'\s+', ' ', regex=True)
    df['_k'] = df['c'] + '|' + df['cp'] + '|' + nm + '|' + fn
    ok = df['child_name'].notna()
    df['dup'] = (ok & df['_k'].duplicated(keep=False))
    cid = df['pk_app_zero_dose_validation_children_campaign_id']
    df['dup'] = df['dup'] | (cid.notna() & cid.duplicated(keep=False))
    df['a5'] = (df['age_n'] >= 5) | df['age_n'].isna()
    return df


def build(df, zd, vuc):
    ident = {str(r['c']): (r['dv'], r['d'], r['t'], r['u']) for r in zd}
    byname = {}
    for r in zd:
        byname.setdefault((str(r['t']).strip().upper(), str(r['u']).strip().upper()), (r['dv'], r['d'], r['t'], r['u']))
    dmap = {}
    for r in zd:
        dmap.setdefault(str(r['d']).upper(), (r['dv'], r['d']))
    unmapped = set()
    UCI = {}
    for c, g in df.groupby('c'):
        x = g.iloc[0]
        nk = (str(x['tehsil_name']).strip().upper(), str(x['uc_name']).strip().upper())
        if c in ident:
            UCI[c] = list(ident[c])
        elif nk in byname:
            UCI[c] = list(byname[nk])
        elif c in vuc:
            UCI[c] = list(vuc[c])
        else:
            dv, d = dmap.get(str(x['district_name']).strip().upper(), ('Unmapped', clean_label(x['district_name'])))
            UCI[c] = [dv, d, clean_label(x['tehsil_name']), clean_label(x['uc_name'])]
            unmapped.add(c)

    fm = df.groupby('unique_id').agg(c=('c', 'first'), cp=('cp', 'first'), n=('c', 'size'), regc=('regc', 'first'))
    fm['ov'] = fm['regc'].notna() & (fm['n'] > fm['regc'])
    fr = fm.groupby(['c', 'cp']).agg(f=('n', 'size'), rg=('regc', 'max'), ov=('ov', 'sum'))

    VAL = []
    for (c, cp), g in df.groupby(['c', 'cp']):
        dv, d, t, u = UCI[c]
        f = fr.loc[(c, cp)]
        nv = g.vac == 'No'
        VAL.append({'dv': dv, 'd': d, 't': t, 'u': u, 'c': c, 'cp': cp, 'f': int(f['f']), 'n': int(len(g)),
                    'vy': int((g.vac == 'Yes').sum()), 'vn': int((g.vac == 'No').sum()), 'vx': int((g.vac == '').sum()),
                    'ey': int((g.epi == 'Yes').sum()), 'en': int((g.epi == 'No').sum()),
                    'ry': int((g.reg == 'Yes').sum()), 'rn': int((g.reg == 'No').sum()),
                    'm1': int((g.vt == 1).sum()), 'm2': int((g.vt == 2).sum()), 'm3': int((g.vt == 3).sum()),
                    'cd': int(g.card.sum()), 'a5': int(g.a5.sum()), 'du': int(g.dup.sum()),
                    'rg': None if pd.isna(f['rg']) else int(f['rg']), 'ov': int(f['ov']),
                    'x1': int((nv & (g.vt == 1)).sum()), 'x2': int((nv & (g.vt == 2)).sum()), 'x3': int((nv & (g.vt == 3)).sum()),
                    'zr': None, 'zc': None})

    fl = pd.DataFrame({'NV': df.vac == 'No', 'NX': df.vac == '', 'NE': df.epi != 'Yes', 'NR': df.reg == 'No',
                       'DU': df.dup, 'AG': df.a5})
    anyf = fl.any(axis=1)
    VCH = []
    for i in df.index[anyf]:
        r = df.loc[i]
        VCH.append({'c': r['c'], 'cp': r['cp'], 'fl': ','.join(k for k in fl.columns if fl.at[i, k]),
                    'ag': None if pd.isna(r['age_n']) else int(r['age_n']),
                    'g': str(r['gender']).strip().upper()[:1] if pd.notna(r['gender']) else '',
                    'v': r['vac'], 'e': r['epi'], 'r': r['reg'],
                    'vt': None if pd.isna(r['vt']) else int(r['vt']),
                    'cd': '', 'mo': '', 'ds': clean_label(r['designation_title']),
                    'dt': r['dt'].strftime('%Y-%m-%d') if pd.notna(r['dt']) else ''})
    return VAL, VCH, UCI, unmapped


SUM_KEYS = ('n', 'vy', 'vn', 'vx', 'ey', 'en', 'ry', 'rn', 'm1', 'm2', 'm3', 'cd', 'a5', 'du', 'ov', 'f')


def merge(existing, new, camp_date):
    out = [dict(r) for r in existing]
    idx = {(r['c'], r['cp']): r for r in out}
    added = 0
    for r in new:
        k = (r['c'], r['cp'])
        if k in idx:
            e = idx[k]
            for f in SUM_KEYS:
                e[f] = (e.get(f) or 0) + (r.get(f) or 0)
            if r.get('rg') is not None:
                e['rg'] = r['rg'] if e.get('rg') is None else max(e['rg'], r['rg'])
        else:
            out.append(dict(r))
            idx[k] = out[-1]
            added += 1
    return out, added


def main(write):
    df = load()
    cfg, vs = dp.load_variants()
    src = io.open(os.path.join(cfg['repo'], 'index.html'), encoding='utf-8', newline='').read()
    VAL = json.loads(dp.get_payload(src, 'VAL'))
    VCH = json.loads(dp.get_payload(src, 'VCH'))
    VUC = json.loads(dp.get_payload(src, 'VUC'))
    VCAMP = json.loads(dp.get_payload(src, 'VCAMP'))
    ZD = json.loads(dp.get_payload(src, 'ZD'))

    new_val, new_vch, uci, unmapped = build(df, ZD, VUC)
    print('unmapped UCs', len(unmapped))
    by = collections.Counter(r['cp'] for r in new_val)
    print('new VAL rows', by)
    for cp in (NOV, SEP):
        rows = [r for r in new_val if r['cp'] == cp]
        print(cp, 'rows', len(rows), 'children', sum(r['n'] for r in rows),
              'vacc', sum(r['vy'] for r in rows), 'forms', sum(r['f'] for r in rows),
              'ucs', len({r['c'] for r in rows}), 'dists', len({r['d'] for r in rows}))

    VAL2, added = merge(VAL, new_val, None)
    VCH2 = list(VCH) + new_vch
    VUC2 = dict(VUC)
    for c, row in uci.items():
        VUC2.setdefault(c, row)

    # VCAMP: update existing entries and append Nov in chronological order
    dt = df.dropna(subset=['dt'])
    vcamp = [dict(x) for x in VCAMP]
    for x in vcamp:
        rows = [r for r in new_val if r['cp'] == x['l']]
        if not rows:
            continue
        x['n'] = sum(r['n'] for r in VAL2 if r['cp'] == x['l'])
        x['u'] = len({r['c'] for r in VAL2 if r['cp'] == x['l']})
        g = dt[dt['cp'] == x['l']]
        if len(g):
            x['to'] = g['dt'].max().strftime('%d-%b-%Y')
    novrows = dt[dt['cp'] == NOV]
    vcamp.append({'l': NOV, 'z': None, 'n': int(sum(r['n'] for r in new_val if r['cp'] == NOV)),
                  'u': len({r['c'] for r in new_val if r['cp'] == NOV}),
                  'fr': novrows['dt'].min().strftime('%d-%b'), 'to': novrows['dt'].max().strftime('%d-%b-%Y')})
    print('VCAMP tail', vcamp[-2:])

    ser = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
    assert not any('nm' in r or 'fn' in r for r in VCH2), 'names in VCH'
    assert not any(r['cd'] or r['mo'] for r in VCH2), 'cd/mo in VCH'
    print('VAL rows %d -> %d (+%d), VCH %d -> %d, VUC %d -> %d' % (len(VAL), len(VAL2), added, len(VCH), len(VCH2), len(VUC), len(VUC2)))

    for v in vs:
        dp.swap_payload(v, 'VAL', ser(VAL2))
        dp.swap_payload(v, 'VCH', ser(VCH2))
        dp.swap_payload(v, 'VUC', ser(VUC2))
        dp.swap_payload(v, 'VCAMP', ser(vcamp))
        dp.assert_crlf(v)
    if not write:
        print('dry run - nothing written')
        return
    dp.check_identical(cfg, vs)
    dp.write_variants(vs)
    print('written')


if __name__ == '__main__':
    main('--write' in sys.argv)
