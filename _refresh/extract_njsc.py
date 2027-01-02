"""NID Jan-2027 campaign scope -> const NJSC.

`KP SCOPE NID JAN-27.xlsx` carries two sheets:

  'District '  pivot: Sum of Target by district (30 districts + Grand Total)
  'UC WISE'    one row per union council (1,214 rows): Province, Division, District,
               Block, Tehsil, UC, Ucode, Target, Scope

Asserted here so a wrong or partial workbook cannot be embedded:
  - every UC row is KP and 'Full District' scope; targets are positive integers
  - Ucodes are unique; one division per district
  - the pivot agrees with the UC-wise sheet per district and in the grand total
  - district spellings are renamed to the dashboard register (SOPS zr.d):
    'WAZIR-S LOWER' -> 'WAZIR-S Lower', 'WAZIR-S UPPER' -> 'WAZIR-S Upper'
  - every district must sit in the register; the register districts the workbook
    leaves out travel as `out` (not in this round's scope)

Block labels are filed with case variants ('designated' / 'RRU unit'); they are
normalised ('Designated' / 'RRU Unit') for display and the workbook names ride in
`src` per district.

Usage: python _refresh/extract_njsc.py [--out PATH]
Prints: OK njsc <json chars> <summary> | ERR njsc <reason>
"""
import argparse
import datetime
import os
import sys
import unicodedata

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import srcutil

DS = 'njsc'
PKT = datetime.timezone(datetime.timedelta(hours=5), 'PKT')
RENAME = {'WAZIR-S LOWER': 'WAZIR-S Lower', 'WAZIR-S UPPER': 'WAZIR-S Upper'}
BLOCK = {'designated': 'Designated', 'RRU unit': 'RRU Unit'}
CAMP = 'NID Jan-2027'


def sops_register(cfg):
    """District keys of the SOPS zero-reporting register (SOPS.zr.d)."""
    s = srcutil.read_text(os.path.join(cfg['repo'], 'index.html'))
    i = s.find('const SOPS = ')
    if i < 0:
        raise RuntimeError('SOPS const not found in index.html')
    k = s.find('{', i)
    depth, end = 0, None
    for p in range(k, len(s)):
        c = s[p]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                end = p + 1
                break
    if not end:
        raise RuntimeError('SOPS const is not closed')
    import json
    obj = json.loads(s[k:end].replace('<\\/', '</'))
    return list(obj['zr']['d'].keys())


def norm(v):
    s = unicodedata.normalize('NFKD', str(v or '')).upper()
    return ''.join(c for c in s if c.isalnum())


def sheet(wb, want):
    for n in wb.sheetnames:
        if n.strip().lower() == want:
            return wb[n]
    raise RuntimeError('sheet %r not found in %s' % (want, wb.sheetnames))


def read_scope(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    wp = sheet(wb, 'district')
    wu = sheet(wb, 'uc wise')

    piv, grand = {}, None
    for r in wp.iter_rows(values_only=True):
        lab = str(r[0]).strip() if r and r[0] is not None else ''
        if not lab or lab in ('Row Labels', 'Sum of Target'):
            continue
        if lab.lower() == 'grand total':
            grand = r[2] if r[2] is not None else r[1]
            continue
        lab = RENAME.get(lab, lab)
        v = r[1] if r[1] is not None else r[2]
        if isinstance(v, (int, float)) and lab:
            piv[lab] = int(v)
    if grand is None or not piv:
        raise RuntimeError('district pivot not readable')

    rows = list(wu.iter_rows(values_only=True))
    hdr = [str(h or '').strip() for h in rows[0]]
    need = ['Province', 'Division', 'District', 'Block', 'Tehsil', 'UC', 'Ucode', 'Target', 'Scope']
    for x in need:
        if x not in hdr:
            raise RuntimeError('UC WISE missing column %r' % x)
    data = []
    for r in rows[1:]:
        if r is None or all(c is None or str(c).strip() == '' for c in r):
            continue
        data.append(dict(zip(hdr, r)))
    if not data:
        raise RuntimeError('UC WISE has no rows')

    u, tehs, seen = [], {}, set()
    tg_sum, ucs, codes, raws = {}, {}, set(), {}
    prox = {}
    for d in data:
        if str(d['Province']).strip() != 'KP':
            raise RuntimeError('non-KP province %r' % d['Province'])
        if str(d['Scope']).strip() != 'Full District':
            raise RuntimeError('scope %r is not Full District' % d['Scope'])
        raw = str(d['District']).strip()
        dn = RENAME.get(raw, raw)
        raws.setdefault(dn, raw)
        dv = str(d['Division']).strip().upper()
        if dn in prox and prox[dn] != dv:
            raise RuntimeError('%s sits in two divisions (%s, %s)' % (dn, prox[dn], dv))
        prox[dn] = dv
        tg = d['Target']
        cd = d['Ucode']
        if not isinstance(tg, int) or tg <= 0:
            raise RuntimeError('%s UC %r target %r' % (dn, d['UC'], tg))
        if not isinstance(cd, int):
            raise RuntimeError('%s UC %r ucode %r' % (dn, d['UC'], cd))
        if cd in seen:
            raise RuntimeError('duplicate Ucode %d' % cd)
        seen.add(cd)
        blk = str(d['Block']).strip()
        blk = BLOCK.get(blk, blk)
        teh = str(d['Tehsil']).strip()
        uc = str(d['UC']).strip()
        if not uc or not teh:
            raise RuntimeError('%s has a blank UC or Tehsil' % dn)
        u.append([dn, dv, teh, blk, uc, str(cd), tg])
        tehs.setdefault(dn, set()).add(teh)
        ucs[dn] = ucs.get(dn, 0) + 1
        tg_sum[dn] = tg_sum.get(dn, 0) + tg
        codes.add(raw)

    if set(piv) != set(tg_sum):
        raise RuntimeError('pivot districts != UC-wise districts: %s'
                           % sorted(set(piv) ^ set(tg_sum)))
    for dn in piv:
        if piv[dn] != tg_sum[dn]:
            raise RuntimeError('%s pivot %d != UC sum %d' % (dn, piv[dn], tg_sum[dn]))
    total = sum(tg_sum.values())
    if int(grand) != total:
        raise RuntimeError('pivot grand total %r != UC sum %d' % (grand, total))

    rows_out = []
    for dn in sorted(prox):
        rows_out.append({'d': dn, 'dv': prox[dn], 'src': raws[dn],
                         'teh': len(tehs[dn]), 'uc': ucs[dn], 'tg': piv[dn]})
    return rows_out, u, total


def build(cfg):
    e = cfg['auto'][DS]
    files = srcutil.discover(e)
    if not files:
        raise SystemExit('ERR %s no scope workbook under %s' % (DS, e.get('roots')))
    rec = files[0]
    rows, u, total = read_scope(rec['path'])
    reg = sops_register(cfg)
    regmap = {norm(k): k for k in reg}
    unknown = [r['d'] for r in rows if norm(r['d']) not in regmap]
    if unknown:
        raise SystemExit('ERR %s districts not in the SOPS register: %s' % (DS, unknown))
    out_set = [regmap[norm(r['d'])] for r in rows]
    absent = [k for k in reg if k not in out_set]
    asof = datetime.datetime.fromtimestamp(rec['mtime'], PKT).strftime('%Y-%m-%d')
    dvs = sorted({r['dv'] for r in rows})
    out = {'camp': CAMP, 'asof': asof, 'src': rec['name'], 'scope': 'Full District',
           'dv': dvs, 'out': absent,
           'k': [['uc', 'Union councils'], ['teh', 'Tehsils'], ['tg', 'Children targeted']],
           'tot': {'d': len(rows), 'teh': sum(r['teh'] for r in rows),
                   'uc': sum(r['uc'] for r in rows), 'tg': total},
           'rows': rows, 'u': u}
    return out, '%d districts, %d UCs, %d tehsils, target %s, not in scope: %s (%s)' % (
        out['tot']['d'], out['tot']['uc'], out['tot']['teh'], '{:,}'.format(total),
        ', '.join(absent) or 'none', rec['name'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source')
    ap.add_argument('--out')
    a = ap.parse_args()
    cfg = srcutil.load_sources()
    if a.source:
        cfg['auto'][DS] = dict(cfg['auto'].get(DS) or {},
                               roots=[os.path.dirname(os.path.abspath(a.source))],
                               patterns=[os.path.basename(a.source)], exclude=[])
    try:
        out, summary = build(cfg)
    except RuntimeError as ex:
        raise SystemExit('ERR %s %s' % (DS, ex))
    js = srcutil.dumps(out)
    dest = a.out or os.path.join(srcutil.OUT, DS + '.json')
    srcutil.write_text(dest, js)
    print('OK %s %d %s' % (DS, len(js), summary))


if __name__ == '__main__':
    main()
