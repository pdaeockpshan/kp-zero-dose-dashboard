# -*- coding: utf-8 -*-
"""Refresh the SNID Nov-2026 digitization view to the 01-Dec-2026 comparison report,
record the 08-Dec linelist totals (new const ZDLIVE) and move the district-grain
covered figure to the 08-Dec portal summary.

DNOV keeps its exact row shape and UC set; every prose surface that pinned the
23-Nov return, 85.1% / 7,168 covered, or the 07-Dec close-out moves with it.
All asserts run before the single write.
"""
import json
import sys

import pandas as pd

sys.path.insert(0, r'C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh')
import dashpatch

P = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
SRC = r'C:\Users\HD\Downloads\Comparison_Report_2026-12-01 (1).xlsx'
LIN = r'C:\Users\HD\Downloads\ZD_Linelist_complete_20261208_095251.xlsx'
LINP = r'C:\Users\HD\Downloads\ZD_Linelist_digitizedpluspersistent_20261208_095617.xlsx'
SUM = r'C:\Users\HD\Downloads\summary_SNID Nov 2026_2026-12-08_093726.xls'

t = open(P, encoding='utf-8', newline='').read()
assert t.count('\n') == t.count('\r\n'), 'CRLF damaged before patch'


def rep(old, new, n=1):
    global t
    c = t.count(old)
    assert c == n, ('count %d != %d for %r' % (c, n, old[:110]))
    t = t.replace(old, new)


def span(name, payload):
    global t
    assert '\n' not in payload and '\r' not in payload
    i, e = dashpatch.payload_span(t, name)
    t = t[:i] + payload + t[e:]


# ---------------- 1. rebuild DNOV from the 01-Dec-2026 UC-wise report ----------------
df = pd.read_excel(SRC, header=2)
df = df[pd.to_numeric(df['Sr No'], errors='coerce').notna()].copy()
assert len(df) == 421, len(df)
assert df['Campaign'].unique().tolist() == ['SNID Nov 2026'], df['Campaign'].unique()
df['code'] = df['UC Code'].map(lambda v: str(int(float(v))))

def iv(v):
    if pd.isna(v):
        return 0
    return int(round(float(v)))

rows = [[r['code'], iv(r['ZD Reported']), iv(r['ZD Linelist']), iv(r['ZD Coverage']),
         iv(r['Still ZD Reported']), iv(r['Duplicate Count'])] for _, r in df.iterrows()]

tot = df[['ZD Reported', 'ZD Linelist', 'ZD Coverage', 'Still ZD Reported', 'Duplicate Count']].sum()
assert [int(round(x)) for x in tot.tolist()] == [26478, 22641, 9248, 1456, 3], tot.tolist()
got = [sum(x[i] for x in rows) for i in (1, 2, 3, 4, 5)]
assert got == [26478, 22641, 9248, 1456, 3], got
assert len(set(x[0] for x in rows)) == 421, 'duplicate UC codes'

DATA = json.loads(dashpatch.get_payload(t, 'DATA').replace('<\\/', '</'))
D = {r['c']: r for r in DATA}
assert set(x[0] for x in rows) == set(D), 'Nov UC set differs from the Sept digitization UC set'
up = lambda s: str(s).strip().upper()
for _, r in df.iterrows():
    g = D[r['code']]
    assert up(g['d']) == up(r['District']) and up(g['t']) == up(r['Tehsil']), (
        r['code'], g['d'], g['t'], r['District'], r['Tehsil'])

DNOV = {
    'camp': 'SNID Nov 2026',
    'asof': '01-Dec-2026',
    'src': 'IDIMS comparison report, UC level (Comparison_Report_2026-12-01 (1).xlsx)',
    'k': ['c', 'rep', 'll', 'cov', 'sr', 'dup'],
    'r': rows,
}
span('DNOV', json.dumps(DNOV, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
print('DNOV rebuilt: %d rows, %d/%d/%d/%d/%d' % (len(rows), *got))

# ---------------- 2. ZDLIVE — 08-Dec linelist totals (non-PII columns only) ----------
cols = ['Campaign', 'District', 'Tehsil', 'UC', 'Vaccination Status', 'ZD Type']
c = pd.read_excel(LIN, sheet_name='Linelist', usecols=cols)
p = pd.read_excel(LINP, sheet_name='Linelist', usecols=cols)
vacc = lambda d: int((d['Vaccination Status'].astype(str).str.strip() == 'Vaccinated').sum())
ll, cov = len(c), vacc(c)
pers = int((p['ZD Type'].astype(str).str.strip() == 'Persistent ZD Child').sum())
perscov = int(((p['ZD Type'].astype(str).str.strip() == 'Persistent ZD Child') &
               (p['Vaccination Status'].astype(str).str.strip() == 'Vaccinated')).sum())
nuc = c.groupby(['District', 'Tehsil', 'UC']).ngroups
assert len(c) == 22644 and len(p) == 24071, (len(c), len(p))
assert ll == 22644 and cov == 10082 and pers == 1427 and perscov == 253, (ll, cov, pers, perscov)
assert ll + pers == 24071 and cov + perscov == 10335, (ll + pers, cov + perscov)
assert nuc == 376, nuc
ZDLIVE = {
    'camp': 'SNID Nov 2026',
    'asof': '08-Dec-2026',
    'src': 'IDIMS ZD linelist exports of 08-Dec-2026 (complete 09:52, with persistent 09:56); aggregates only, no child rows',
    'rep': 26478, 'll': ll, 'cov': cov, 'pers': pers, 'perscov': perscov, 'nuc': nuc,
}
k = t.index('const DNOV = ')
le = t.index('\r\n', k)
zline = 'const ZDLIVE = ' + json.dumps(ZDLIVE, ensure_ascii=False, separators=(',', ':')) + ';'
t = t[:le] + '\r\n' + zline + t[le:]
print('ZDLIVE inserted: %d entered, %d vaccinated, %d persistent (%d vaccinated), %d UCs'
      % (ll, cov, pers, perscov, nuc))

# ---------------- 3. NOVZD — 08-Dec portal coverage summary -------------------------
old = json.loads(dashpatch.get_payload(t, 'NOVZD'))
oldmap = {r[1].upper(): (r[0], r[1], r[2], r[3]) for r in old['u']}
s = pd.read_html(SUM)[0]
s.columns = range(s.shape[1])
newmap = {}
for i in range(len(s) - 1):
    newmap[str(s.iat[i, 2]).strip().upper()] = (
        str(s.iat[i, 1]).strip(), str(s.iat[i, 2]).strip(),
        iv(s.iat[i, 27]), iv(s.iat[i, 28]))
assert len(oldmap) == 27 and len(newmap) == 27, (len(oldmap), len(newmap))
assert set(oldmap) == set(newmap), (set(oldmap) ^ set(newmap))
rowsN = []
for key in newmap:
    div, dist, rp, cv = newmap[key]
    odiv, odist, orep, ocov = oldmap[key]
    assert up(div) == up(odiv), (dist, div, odiv)
    assert rp == orep, ('reported moved for %s: %d -> %d' % (dist, orep, rp))
    rowsN.append([odiv, odist, rp, cv])
tot_rep = sum(r[2] for r in rowsN)
tot_cov = sum(r[3] for r in rowsN)
assert (tot_rep, tot_cov) == (43484, 27499), (tot_rep, tot_cov)
assert sum(1 for r in rowsN if oldmap[r[1].upper()][3] != r[3]) == 19
NOVZD = {
    'src': 'Export Summary Coverage (summary_SNID Nov 2026_2026-12-08_093726.xls), district grain, read 2026-12-08 09:37',
    'camp': 'SNID Nov 2026',
    'asof': '2026-12-08',
    'k': ['div', 'd', 'rep', 'cov'],
    'u': rowsN,
    'tot': {'rep': tot_rep, 'cov': tot_cov, 'n': len(rowsN)},
    'note': 'reported unchanged at 43,484 in every district; covered rose from 24,977 (07-Dec workbook) to 27,499, 19 districts moving, largest DIKHAN +552 and Torghar 0 to 563; LAKKIMRWT unchanged at 2,867/2,120',
}
span('NOVZD', json.dumps(NOVZD, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
print('NOVZD rebuilt: rep %d cov %d over %d districts (19 moved)' % (tot_rep, tot_cov, len(rowsN)))

# ---------------- 4. prose: dates and figures ---------------------------------------
rep('23-Nov-2026', '01-Dec-2026', 18)
rep('85.1% entered, 7,168 covered', '85.5% entered, 9,248 covered', 2)
rep('carries 7,168 covered', 'carries 9,248 covered', 1)
rep('07-Dec-2026 district close-out', '08-Dec-2026 district close-out', 13)
rep('07-Dec close-out', '08-Dec close-out', 6)
rep('07-Dec district close-out', '08-Dec district close-out', 28)

# ---------------- 5. persistent-cohort reconciliation -------------------------------
rep('The cards and charts below this panel stay on SNID Sept-26, the last round with a complete digitization return.',
    'The live ZD tracker also counts the persistent zero-dose children carried from SNID Sept 2026, so its digitized total runs above this report\u2019s. The cards and charts below this panel stay on SNID Sept-26, the last round with a complete digitization return.')

anchor = '<div class="hf"><b>${fmt(S_(RS,gapOf))}</b>children still to be entered \u00b7 ${RS.length} UCs, 9 districts</div>'
rep(anchor, anchor + '<div class="hf"><b>+${fmt(ZDLIVE.pers)}</b>persistent ZD children from SNID Sept 2026 in the live tracker \u00b7 ${fmt(ZDLIVE.ll+ZDLIVE.pers)} digitized and ${fmt(ZDLIVE.cov+ZDLIVE.perscov)} vaccinated in the 08-Dec linelist</div>')

rep("   ['Zero-dose validation','SNID Nov 2026 validation export, combined form 200','07-Dec-2026','UC'],",
    "   ['Zero-dose linelist (live)','IDIMS ZD linelist exports, complete + persistent (08-Dec-2026); aggregates only','08-Dec-2026','child \u2192 district'],\r\n"
    "   ['Zero-dose validation','SNID Nov 2026 validation export, combined form 200','07-Dec-2026','UC'],")

for bad in ('23-Nov-2026', '85.1% entered', '7,168 covered', '07-Dec close-out', '07-Dec district close-out', '07-Dec-2026 district close-out'):
    assert bad not in t, ('leftover: %r' % bad)

assert t.count('\n') == t.count('\r\n'), 'CRLF damaged after patch'
open(P, 'w', encoding='utf-8', newline='').write(t)
print('patched %d chars' % len(t))
