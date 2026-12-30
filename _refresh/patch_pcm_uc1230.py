r"""Re-file the NID Dec 2026 PCM dataset at UC grain from the 30-Dec workbook.

Source (owner-exported from the NEOC portal, 30-Dec-2026 10:32):
  Downloads/PCM.xlsx   sheet PCM, 38 per-UC rows, no Total row

This is NOT a numeric refresh.  The 30-Dec workbook is the same post-campaign read
the 26-Dec `PCM_Cluster_Analytics (1).xls` export carried, opened up from four district
rows to the 38 UC rows behind them, so every published figure has to re-add unchanged:
the ingest is refused unless the 38 UC rows sum back to the four district rows on all
seven measures, and unless they sum to the campaign-level PCM.tr row.  What changes is
what the Monitoring tab can address, not what it reports.

Why the grain matters on the page (measured, not assumed):
  * monCollect() sets `blocked=district&&!!(fTeh.value||fUC.value||UCSEL)`, so while the
    dataset is district-grain a Tehsil or UC pick empties the whole card and prints
    "District-grain monitoring is excluded under Tehsil or UC selections".
  * the picker suffix is `d.grain==='district'?'districts':'UCs'`, the deck label is
    `(district?'district grain':'UC grain')`, and the CSV header has a separate
    district branch - all three currently describe a 4-row file.
  * pcmRows() joins the WPV1 case profile on `String(a[4])!==String(code)`, and a[4] was
    '' in every district row, so Dec-26 PCM could never reach a UC profile.
  * UC codes are also what ucOK()/UCSEL test, and fTeh/fUC list options are built from
    ZD/DATA, so a row's `t` has to carry the register's own tehsil spelling or selecting
    that tehsil drops the row (WAZIR-S Upper is 'Sararogha' in the register, 'SARAROGHA'
    in the portal export).  The register spelling is stored; the export's is only allowed
    as a case difference, proven by normalising both.

Unchanged on purpose: PCM.tc, PCM.tr, PCM.lq, PCM.cv, PCM.ad, LQR, LQM.  No aggregate
moves, the December coverage register is still not compiled so no cv row is invented, and
the 30-Dec LQAS export is byte-identical to the 26-Dec one already installed.

Measured on this build (dry run of this script):
  * 38 UC rows: DIKHAN 16, TANK 3, WAZIR-N 14, WAZIR-S Upper 5.
  * each district's UC rows re-add to the row the page already prints on all seven
    measures (WAZIR-N 638/539/99/51/35/11/2, DIKHAN 973/963/10/0/3/6/1,
    TANK 169/166/3/0/2/0/1, WAZIR-S Upper 197/184/13/3/2/6/2) and the whole file re-adds
    to PCM.tr's Dec-26 s=1 row, 1,977 checked / 1,852 FM / 125 missed.
  * all 38 UC names resolve to a const ZD code with no duplicate and no miss; the division
    agrees with the register on every row.
  * 5 of the 38 rows needed their tehsil label taken from the register rather than the
    export (LADHA/SARAROGHA/SARWEKAI -> Ladha/Sararogha/Sarwekai, all case-only).  WAZIR-S
    Upper is the mixed-case district in the register, so an uppercase label there would
    make a Tehsil pick silently drop the row.
  * PCM.r 6,707 -> 6,741 rows; PCM.ds stays 15 entries.

Usage: python _refresh/patch_pcm_uc1230.py [--write]
"""
import argparse
import collections
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import srcutil
import extract_pcm as pcmmod

say = srcutil.say
BASE = srcutil.repo_root()
IDX = os.path.join(BASE, 'index.html')
DEC_DI = 14          # index of the NID Dec 2026 PCM dataset in PCM.ds
LABEL = 'NID Dec 2026'
NAME = 'NID Dec 2026 \u00b7 PCM \u00b7 after campaign \u00b7 UC detail'
READ = '2026-12-30 \u00b7 38 UCs in 4 districts'
SRC = os.path.join(os.path.expanduser('~'), 'Downloads', 'PCM.xlsx')
MEAS = ('chk', 'fm', 'ms', 'nt', 'tv', 'na', 'rf')
HDR = ['Camp Name', 'Province', 'Division', 'District', 'Tehsil', 'UC',
       'Total Children Checked (0-59)', 'Total Children FM (0-59)',
       'Total Children Not FM (0-59)', 'Missed Children Reasons']
RSN = ['Team Did Not Visit', 'Team Missed Child', 'Child Away', 'Refused']
decoder = json.JSONDecoder()
text = None


def payload(name):
    match = re.search(r'^const ' + name + r'\s*=\s*', text, re.M)
    assert match, name
    obj, end = decoder.raw_decode(text, match.end())
    assert text[end] == ';', name
    return obj, match.start(), end + 1


def replace(name, obj):
    global text
    _, start, end = payload(name)
    body = 'const ' + name + ' = ' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';'
    text = text[:start] + body + text[end:]


def norm(x):
    return re.sub(r'[^A-Z0-9]', '', str(x or '').upper())


def read_workbook(path):
    """The 38 per-UC rows, as typed numbers, with the export's own geography labels."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raw = pcmmod.read_xlsx_rows(path)
    rows = [[('' if c is None else str(c).strip()) for c in r] for r in raw]
    if len(rows) < 3:
        raise SystemExit('ERR pcmuc: %s has no data rows' % path)
    if rows[0][:10] != HDR:
        raise SystemExit('ERR pcmuc: header changed: %r' % rows[0][:10])
    if rows[1][9:13] != RSN:
        raise SystemExit('ERR pcmuc: missed-reason sub-header changed: %r' % rows[1][9:13])
    out = []
    for i, r in enumerate(rows[2:], 3):
        if not any(r[:13]):
            continue
        if r[0].upper() != 'NID DEC 26':
            raise SystemExit('ERR pcmuc: sheet row %d is %r, not NID DEC 26' % (i, r[0]))
        if r[1].upper() != 'KP':
            raise SystemExit('ERR pcmuc: unexpected province %r on row %d' % (r[1], i))
        n = lambda j: pcmmod.num(r[j])
        out.append({'xl': i, 'dv': r[2].upper(), 'd': pcmmod.RENAME.get(r[3].upper(), r[3].strip()),
                    't': r[4].strip(), 'u': r[5].strip(),
                    'chk': n(6), 'fm': n(7), 'ms': n(8),
                    'nt': n(9), 'tv': n(10), 'na': n(11), 'rf': n(12)})
    if not out:
        raise SystemExit('ERR pcmuc: %s carries no UC rows' % path)
    return out


def check_rows(ucs, published):
    """Per-row arithmetic, then the district re-add against what the page already prints."""
    for r in ucs:
        if r['fm'] + r['ms'] != r['chk']:
            raise SystemExit('ERR pcmuc: %s/%s FM %d + missed %d != checked %d'
                             % (r['d'], r['u'], r['fm'], r['ms'], r['chk']))
        if r['nt'] + r['tv'] + r['na'] + r['rf'] != r['ms']:
            raise SystemExit('ERR pcmuc: %s/%s reasons %d/%d/%d/%d != missed %d'
                             % (r['d'], r['u'], r['nt'], r['tv'], r['na'], r['rf'], r['ms']))
    got = collections.defaultdict(lambda: {k: 0 for k in MEAS})
    for r in ucs:
        for k in MEAS:
            got[r['d']][k] += r[k]
    if set(got) != set(published):
        raise SystemExit('ERR pcmuc: districts %s vs published %s' % (sorted(got), sorted(published)))
    for d, pub in published.items():
        for k in MEAS:
            if got[d][k] != pub[k]:
                raise SystemExit('ERR pcmuc: %s UC rows give %s %d where the page prints %d'
                                 % (d, k, got[d][k], pub[k]))
        say('OK pcmuc %s re-adds to the published row: %s' % (
            d, ' '.join('%s=%d' % (k, got[d][k]) for k in MEAS)))
    return got


def geo_maps():
    """UC code -> (district, register tehsil) and the name join, both from const ZD."""
    zds, _, _ = payload('ZD')
    byc, bydu = {}, {}
    for r in zds:
        if r.get('c') and r.get('d') and r.get('u'):
            byc[str(r['c'])] = r
            bydu[(r['d'], norm(r['u']))] = r
    if len(byc) < 1000:
        raise SystemExit('ERR pcmuc: const ZD resolved only %d UC codes' % len(byc))
    return byc, bydu


def join_geo(ucs, byc, bydu):
    """Attach the register's UC code and tehsil spelling; abort on any row that cannot join."""
    reSpell = 0
    seen = {}
    recased = set()
    for r in ucs:
        z = bydu.get((r['d'], norm(r['u'])))
        if z is None:
            raise SystemExit('ERR pcmuc: %s / %s is not a UC the dashboard register carries'
                             % (r['d'], r['u']))
        if norm(z.get('t')) != norm(r['t']):
            raise SystemExit('ERR pcmuc: %s is under %s in the export and %s in the register'
                             % (r['u'], r['t'], z.get('t')))
        if z['t'] != r['t']:
            reSpell += 1
            recased.add((r['t'], z['t']))
        code = str(z['c'])
        if code in seen:
            raise SystemExit('ERR pcmuc: UC code %s used by %s and %s' % (code, seen[code], r['u']))
        seen[code] = r['u']
        r['c'] = code
        r['rt'] = z['t']
        if norm(z.get('dv')) != norm(r['dv']):
            raise SystemExit('ERR pcmuc: %s division prints %s, the register says %s'
                             % (r['d'], r['dv'], z.get('dv')))
    return reSpell, recased


def build(write):
    global text
    raw = open(IDX, 'rb').read()
    text = raw.decode('utf-8').replace('\r\n', '\n')
    pcm, _, _ = payload('PCM')
    ds, rows = pcm['ds'], pcm['r']
    assert len(ds) == 15, len(ds)
    old = ds[DEC_DI]
    assert old['q'] == LABEL and old['s'] == 1 and old['grain'] == 'district', old
    assert old['u'] == 4, old
    dec = [r for r in rows if r[0] == DEC_DI]
    assert len(dec) == 4 and rows[-4:] == dec, 'the Dec-26 rows are not the tail of PCM.r'
    assert all(len(r) == 29 for r in dec), [len(r) for r in dec]
    published = {r[1]: dict(zip(MEAS, r[7:14])) for r in dec}
    assert sum(r[7] for r in dec) == 1977 and sum(r[8] for r in dec) == 1852, published

    tr = [t for t in pcm['tr'] if t[0] == pcm['tc'].index('Dec 26') and t[1] == 1]
    assert len(tr) == 1 and tr[0][3:6] == [1977, 1852, 125], tr
    assert len(pcm['lq']) and pcm['lq'][-1][0] == pcm['tc'].index('Dec 26'), pcm['lq'][-1][:2]
    say('OK pcmuc page state: ds[%d] is the %s district-grain read, %d rows, tr %s'
        % (DEC_DI, LABEL, len(dec), tr[0][3:6]))

    ucs = read_workbook(SRC)
    assert len(ucs) == 38, len(ucs)
    byc, bydu = geo_maps()
    reSpell, recased = join_geo(ucs, byc, bydu)
    got = check_rows(ucs, published)
    for k in MEAS:
        assert sum(got[d][k] for d in got) == sum(r[7 + MEAS.index(k)] for r in dec), k
    say('OK pcmuc 38 UCs re-add to 1,977 checked / 1,852 FM / 125 missed on all seven measures')
    say('OK pcmuc 38/38 UC codes joined to const ZD; %d tehsil labels carrycased to the register'
        % reSpell)
    dup = [c for c, n in collections.Counter((r['d'], norm(r['u'])) for r in ucs).items() if n > 1]
    assert not dup, dup

    new = [[DEC_DI, r['d'], r['rt'], r['u'], r['c'], None, None,
            r['chk'], r['fm'], r['ms'], r['nt'], r['tv'], r['na'], r['rf']] + [None] * 15
           for r in ucs]
    assert all(len(r) == 29 for r in new), [len(r) for r in new]
    assert sum(r[7] for r in new) == 1977 and sum(r[8] for r in new) == 1852
    ds[DEC_DI] = {'n': NAME, 'q': LABEL, 's': 1, 'u': len(new),
                  'zd': 0, 'fk': 0, 'vb': 0, 'dm': 0, 'pa': 0, 'read': READ}
    pcm['r'] = rows[:-4] + new
    replace('PCM', pcm)
    chk, _, _ = payload('PCM')
    assert len(chk['r']) == len(rows) - 4 + 38, len(chk['r'])
    assert chk['tr'] == pcm['tr'] and chk['lq'] == pcm['lq'] and chk['tc'] == pcm['tc']
    assert chk['ds'][:DEC_DI] == ds[:DEC_DI]
    say('OK pcmuc PCM.r: %d -> %d rows, tr/lq/tc/cv/ad untouched' % (len(rows), len(chk['r'])))

    lines = text.split('\n')

    def fix_line(needle, builder):
        hits = [i for i, line in enumerate(lines) if needle in line]
        assert len(hits) == 1, (needle, hits)
        lines[hits[0]] = builder(lines[hits[0]])
        return hits[0]

    fix_line("'PCM and ICM recall series'", lambda line: line.replace(
        'plus the NID Dec 2026 cluster-analytics export (district grain, 4 of 37 districts)',
        'plus the NID Dec 2026 post-campaign monitoring export (38 UCs in 4 of 37 districts)')
        .replace("'16-Nov-2026 \u00b7 26-Dec-2026'", "'16-Nov-2026 \u00b7 30-Dec-2026'")
        .replace("'16-Nov-2026 \u00b7 30-Dec-2026','UC / district']",
                 "'16-Nov-2026 \u00b7 30-Dec-2026','UC']"))
    text = '\n'.join(lines)
    say('OK pcmuc source register line re-labelled to the 30-Dec UC-grain read')

    if not write:
        say('dry run: nothing written.  New rows: %d UCs, %s'
            % (len(new), ', '.join('%s %d' % (d, sum(1 for r in ucs if r['d'] == d))
                                   for d in sorted(got))))
        for a, b in sorted(recased):
            say('   tehsil label %s -> register spelling %s' % (a, b))
        for r in sorted(ucs, key=lambda x: (x['d'], x['rt'], x['u']))[:6]:
            say('   %-16s %-14s %-22s %-10s chk=%-4d fm=%-4d ms=%-3d %d/%d/%d/%d'
                % (r['d'], r['rt'], r['u'], r['c'], r['chk'], r['fm'], r['ms'],
                   r['nt'], r['tv'], r['na'], r['rf']))
        return
    result = text.replace('\n', '\r\n').encode('utf-8')
    assert result.count(b'\n') == result.count(b'\r\n')
    scratch = IDX + '.pcmuc.tmp'
    open(scratch, 'wb').write(result)
    os.replace(scratch, IDX)
    say('Installed UC-grain PCM; bytes: %d -> %d' % (len(raw), len(result)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    build(a.write)


if __name__ == '__main__':
    main()
