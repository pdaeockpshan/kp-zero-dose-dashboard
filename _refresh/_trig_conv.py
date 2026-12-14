# -*- coding: utf-8 -*-
"""Convert the live UC-wise trigger table (_trig_now.json) into the TRIG cache snapshot
and into _refresh/out/trig.json via extract_trig.build()."""
import json, io, os, sys, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _epicache

def load(p):
    d = json.loads(io.open(p, encoding='utf-8').read())
    if isinstance(d, str):
        d = json.loads(d)
    return d

def K(x):
    return str(x).upper().replace(' ', '')

zd = _epicache.embedded_const(REPO, 'ZD', array=True)
CAN = {K(r['d']): r['d'] for r in zd if r.get('d')}

def canon(name):
    k = K(name)
    if k not in CAN:
        raise SystemExit('ERR unknown district %r' % name)
    return CAN[k]

raw = load(os.path.join(HERE, '_trig_now.json'))
rows = raw['rows']
data = rows[2:-1]
tot = rows[-1]

def s(v):
    return str(v).strip()

mpqa = collections.defaultdict(lambda: [0, 0, 0, 0])
icm = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
admin = collections.defaultdict(lambda: [0, 0, 0, 0])
seven = set()
for r in data:
    d = canon(r[1])
    # MPQA
    res5 = s(r[5])
    if res5:
        assert res5 in ('Need Improvement', 'Serious Issues'), res5
        mpqa[d][0 if res5 == 'Need Improvement' else 1] += 1
        mpqa[d][2] += 1
        if s(r[6]) == 'Yes':
            mpqa[d][3] += 1
    # ICM missed (cols 9..15) and poorly covered (cols 16..22)
    p = bool(s(r[16]))
    m = bool(s(r[9]))
    if p or m:
        if p: icm[d][0] += 1
        if m: icm[d][1] += 1
        if p and m: icm[d][4] += 1
        icm[d][2] += 1
        if s(r[17]) == 'Yes' or s(r[10]) == 'Yes':
            icm[d][3] += 1
    # admin coverage trigger (col23), split on coverage col24
    if s(r[23]) == 'Yes':
        c = float(s(r[24]))
        if c < 70: admin[d][0] += 1
        elif c > 115: admin[d][1] += 1
        else: raise SystemExit('ERR admin yes in band %r %s %s' % (c, d, s(r[3])))
        admin[d][2] += 1
    # union of the seven compliance triggers on the portal
    if (res5 or m or p or s(r[23]) == 'Yes' or s(r[25]) == 'Yes'
            or s(r[27]) == 'Yes' or s(r[29]) == 'Yes'):
        seven.add(s(r[4]))

for d, v in icm.items():
    assert v[0] + v[1] - v[4] == v[2], (d, v)
    assert v[3] <= v[2], (d, v)
for d, v in admin.items():
    assert v[0] + v[1] == v[2], (d, v)
for d, v in mpqa.items():
    assert v[0] + v[1] == v[2], (d, v)
    assert v[3] <= v[2], (d, v)

# portal total row area counts reconcile the UC rows
assert sum(int(float(s(r[15]) or 0)) for r in data) == int(float(s(tot[15])))
assert sum(int(float(s(r[22]) or 0)) for r in data) == int(float(s(tot[22])))

mpqa_rows = [[d, v[0], v[1], v[2], v[3]] for d, v in sorted(mpqa.items())]
icm_rows = [[d, v[0], v[1], v[2], v[3], v[4]] for d, v in sorted(icm.items())]
admin_rows = [[d, v[0], v[1], v[2], v[3]] for d, v in sorted(admin.items())]

t_mpqa = ['Total'] + [sum(v[i] for v in mpqa.values()) for i in range(4)]
t_icm = ['Total'] + [sum(v[i] for v in icm.values()) for i in range(4)]
t_admin = ['Total'] + [sum(v[i] for v in admin.values()) for i in range(4)]

ni, ser = t_mpqa[1], t_mpqa[2]
m_tot, m_fb = t_mpqa[3], t_mpqa[4]
p_cnt, mi_cnt, i_tot, i_fb = t_icm[1], t_icm[2], t_icm[3], t_icm[4]
i_both = sum(v[4] for v in icm.values())
a_lo, a_hi, a_tot, a_fb = t_admin[1], t_admin[2], t_admin[3], t_admin[4]
assert i_fb <= i_tot and a_fb == 0
# ready for revalidate among MPQA-flagged UCs
rdy = sum(1 for r in data if s(r[5]) and s(r[7]) == 'Yes')
assert rdy == 5, rdy

note = ("Read 14-Dec-2026 (evening, 21:30 PKT) from the portal's Control Room Trigger Feedback page, province KP, "
        "UC-wise view (dataview 3), rolled up to districts. The page is on the NID DEC 26 campaign "
        "with campaign_day 1 selected (the selector was not driven in this read-only session). "
        "All three tables print on NID DEC 26: the MPQA table flags %d UCs in %d districts "
        "(%d need improvement, %d serious), all %d carry trigger feedback and %d are ready for revalidate. "
        "The ICM trigger flags %d UCs for a poorly covered area and %d for a missed area, %d met both, "
        "so %d distinct UCs and %d with feedback. Administrative coverage flags %s UCs below 70%% "
        "and %s above 115%% (%s), and the portal records no feedback for this trigger. "
        "The portal's own total row prints %s missed and %s poorly covered areas - area counts, "
        "never UC counts; the UC tallies above come from the UC-wise rows."
        % (m_tot, len(mpqa), ni, ser, m_fb, rdy, p_cnt, mi_cnt, i_both, i_tot, i_fb,
           '{:,}'.format(a_lo), a_hi, '{:,}'.format(a_tot), s(tot[15]), s(tot[22])))

snap = {
    'src': 'EOC portal - Control Room Trigger Feedback (https://www.eoc.gov.pk/trigger/feedback/)',
    'asof': '2026-12-14',
    'note': note,
    'tables': {
        'mpqa': {'camp': 'NID Dec-26', 'rule': 'UC microplan score below 90%',
                 'cols': ['Need improvement', 'Serious issues'], 'rows': mpqa_rows, 'tot': t_mpqa},
        'icm': {'camp': 'NID Dec-26', 'rule': 'Poorly covered or missed area flagged by the monitors',
                'cols': ['Poorly covered area', 'Missed area'], 'rows': icm_rows, 'tot': t_icm},
        'admin': {'camp': 'NID Dec-26', 'rule': 'UC coverage below 70% or above 115%',
                  'cols': ['Coverage < 70%', 'Coverage > 115%'], 'rows': admin_rows, 'tot': t_admin},
    },
}
sp = os.path.join(HERE, 'cache', 'trig_2026-12-14_2130.json')
with io.open(sp, 'w', encoding='utf-8', newline='') as f:
    f.write(json.dumps(snap, ensure_ascii=False, separators=(',', ':')))
print('snapshot', sp)
print('mpqa', t_mpqa, 'districts', len(mpqa))
print('icm', t_icm, 'both', i_both, 'districts', len(icm))
print('admin', t_admin, 'districts', len(admin))
print('rows', len(data), 'active UCs', len(seven), 'rdy revalidate', rdy)
print('NOTE:', note)

import extract_trig
tabs = extract_trig.build(snap)
chk = extract_trig.cross_check_mpqa(tabs)
print('extract_trig build OK:', chk)
