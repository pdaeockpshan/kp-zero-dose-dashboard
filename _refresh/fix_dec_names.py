import json
import sys

sys.path.insert(0, r'C:/Users/HD/Documents/kp-zero-dose-dashboard/_refresh')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import dashpatch
import srcutil

FIX = {'WAZIR-S LOWER': 'WAZIR-S Lower', 'WAZIR-S UPPER': 'WAZIR-S Upper'}


def load(v, name):
    return json.loads(dashpatch.get_payload(v.text, name).replace('<\\/', '</'))


cfg, vs = dashpatch.load_variants()
for v in vs:
    cq = load(v, 'CQ')
    for grp in ('adm', 'icm'):
        sub = cq[grp]['DEC-26-1']
        for old, new in FIX.items():
            if old in sub:
                sub[new] = sub.pop(old)
    dashpatch.swap_payload(v, 'CQ', srcutil.dumps(cq))

    noc = load(v, 'NOCD')
    dec = noc['camps']['NID Dec 26']
    for key in ('tv', 'fx', 'sp', 'tr'):
        d = dec.get(key) or {}
        for old, new in FIX.items():
            if old in d:
                d[new] = d.pop(old)
    dashpatch.swap_payload(v, 'NOCD', srcutil.dumps(noc))

    ev = load(v, 'ICMDD')
    for row in ev['u']:
        if row[1] in FIX:
            row[1] = FIX[row[1]]
    dashpatch.swap_payload(v, 'ICMDD', srcutil.dumps(ev))

    nd = load(v, 'NDCOV')
    for row in nd['d']:
        if row[0] in FIX:
            row[0] = FIX[row[0]]
    dashpatch.swap_payload(v, 'NDCOV', srcutil.dumps(nd))

    old = 'const GI=RRI.slice().sort((a,b)=>a.rec-b.rec);'
    new = 'const GI=RRI.filter(r=>r.rec!=null).sort((a,b)=>a.rec-b.rec);'
    v.require(v.text.count(old) == 1, 'GI line: %d' % v.text.count(old))
    v.text = v.text.replace(old, new, 1)
    v.changes.append('chart null-rec guard')

dashpatch.write_variants(vs)
for v in vs:
    print(v.rel, 'delta', v.delta(), v.changes)
print('OK fix_dec_names')
