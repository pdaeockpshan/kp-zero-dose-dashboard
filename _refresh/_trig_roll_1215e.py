# -*- coding: utf-8 -*-
"""Turn the 15-Dec evening district roll-up (_trig_rollup_1215e.json) into a TRIG cache snapshot.

The evening read was taken as a per-district roll-up in the page (511 UC-wise rows collapsed by
district), not as a raw row dump, so the area sums are validated against the portal's own total row
instead of against re-parsed rows.

The clock in the note and the cache filename is the minute the roll-up was captured to disk
(_trig_rollup_1215e.json), not the minute this script ran - the payload stamps a portal read, so it
has to name the read.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _epicache  # noqa: E402

SRC = os.path.join(HERE, '_trig_rollup_1215e.json')
CACHE = os.path.join(HERE, 'cache', 'trig_2026-12-15_2048.json')
OUT = os.path.join(HERE, 'out', 'trig.json')
ASOF = '2026-12-15'
DAY = 1

raw = json.loads(io.open(SRC, encoding='utf-8').read())
D = raw['D']
tot = raw['tot']
cols = raw['cols']

zd = _epicache.embedded_const(REPO, 'ZD', array=True)
CAN = {str(r['d']).upper().replace(' ', ''): r['d'] for r in zd if r.get('d')}


def canon(name):
    key = str(name).upper().replace(' ', '')
    if key not in CAN:
        raise SystemExit('ERR unknown district %r' % name)
    return CAN[key]


def num(text):
    text = str(text).strip().replace(',', '')
    return 0 if not text or text == '-' else float(text)


def icount(row, i):
    return int(num(row[i]))


def put(table, name, values):
    key = canon(name)
    assert key not in table, 'district %r collapses onto %r' % (name, key)
    table[key] = values


# --- the portal's own total row must agree with the roll-up's area sums ---------------
assert icount(tot, cols['missedAreas']) == raw['sumAm'], 'missed area total drifted'
assert icount(tot, cols['poorlyAreas']) == raw['sumAp'], 'poorly covered area total drifted'
assert sum(v['am'] for v in D.values()) == raw['sumAm'], 'district missed areas != total row'
assert sum(v['ap'] for v in D.values()) == raw['sumAp'], 'district poorly areas != total row'
assert len(D) == 37, len(D)
assert sum(v['uc'] for v in D.values()) == raw['ucAny'] == raw['n'], 'any-trigger UC count'

# --- MPQA ---------------------------------------------------------------------------
mpqa = {}
for d, v in D.items():
    a, b, t, fb = v['mpqa']
    assert a + b == t and fb <= t and a >= 0 and b >= 0, (d, v['mpqa'])
    if t:
        put(mpqa, d, [a, b, t, fb])
m_ni = sum(v[0] for v in mpqa.values())
m_ser = sum(v[1] for v in mpqa.values())
m_tot = sum(v[2] for v in mpqa.values())
m_fb = sum(v[3] for v in mpqa.values())
assert m_ni + m_ser == m_tot and m_fb <= m_tot
mpqa_rows = [[d, v[0], v[1], v[2], v[3]] for d, v in sorted(mpqa.items())]

# --- ICM ----------------------------------------------------------------------------
icm = {}
for d, v in D.items():
    p, m, t, fb, both = v['icm']
    assert p + m - both == t and fb <= t and both <= min(p, m), (d, v['icm'])
    if t:
        put(icm, d, [p, m, t, fb, both])
i_p = sum(v[0] for v in icm.values())
i_m = sum(v[1] for v in icm.values())
i_tot = sum(v[2] for v in icm.values())
i_fb = sum(v[3] for v in icm.values())
i_both = sum(v[4] for v in icm.values())
assert i_p + i_m - i_both == i_tot and i_fb <= i_tot
icm_rows = [[d, v[0], v[1], v[2], v[3], v[4]] for d, v in sorted(icm.items())]

# --- administrative coverage --------------------------------------------------------
admin = {}
for d, v in D.items():
    lo, hi, t, fb = v['admin']
    assert lo + hi == t and fb <= t, (d, v['admin'])
    if t:
        put(admin, d, [lo, hi, t, fb])
a_lo = sum(v[0] for v in admin.values())
a_hi = sum(v[1] for v in admin.values())
a_tot = sum(v[2] for v in admin.values())
a_fb = sum(v[3] for v in admin.values())
assert a_lo + a_hi == a_tot and a_fb == 0
admin_rows = [[d, v[0], v[1], v[2], v[3]] for d, v in sorted(admin.items())]

rdy = raw['rdy']
assert 0 <= rdy <= m_tot
days_t = sorted(int(k) for k, n in raw['daysTried'].items() if int(k) != DAY and n == 0)
assert days_t, 'no empty days were probed'
head = ', '.join(str(x) for x in days_t[:-1])
day_txt = ('Days %s and %d' % (head, days_t[-1])) if len(days_t) > 1 else 'Day %d' % days_t[0]
fb_txt = ('all %d carry trigger feedback' % m_tot) if m_fb == m_tot else ('%d of %d carry trigger feedback' % (m_fb, m_tot))

note = (
    "Read %(date)s (evening, %(clock)s PKT) from the portal's Control Room Trigger Feedback page, "
    "province KP, UC-wise view (dataview 3) on the %(camp)s campaign, rolled up to districts from "
    "%(rows)d UC rows. The page was opened on campaign_day %(day)d and that is the cut below; the day "
    "selector was then driven through %(tried)s and each returned no UC rows, so no later-day trigger "
    "table can be published. All three tables print on %(camp)s: the MPQA table flags %(mt)d UCs in "
    "%(md)d districts (%(ni)d need improvement, %(se)d serious), %(fb)s, and %(rdy)d are ready for "
    "revalidate. The ICM trigger flags %(ip)d UCs for a poorly covered area and %(im)d for a missed "
    "area, %(ib)d met both, so %(it)d distinct UCs and %(ifb)d with feedback. Administrative coverage "
    "flags %(al)s UCs below 70%% and %(ah)d above 115%% (%(at)d), and the portal records no feedback "
    "for this trigger. The portal's own total row prints %(am)s missed and %(ap)s poorly covered areas "
    "- area counts, never UC counts; the UC tallies above come from the UC-wise rows."
    % dict(date='15-Dec-2026', clock='20:48', camp=raw['campTxt'], rows=raw['n'], day=DAY,
           tried=day_txt, mt=m_tot, md=len(mpqa), ni=m_ni, se=m_ser, fb=fb_txt, rdy=rdy,
           ip=i_p, im=i_m, ib=i_both, it=i_tot, ifb=i_fb, al=a_lo, ah=a_hi, at=a_tot,
           am=raw['sumAm'], ap=raw['sumAp']))

scope = ("Portal Day %d selection. Follow-up queries for %s returned no UC rows; "
         "this does not establish zero triggers on those days." % (DAY, day_txt))

snap = {
    'src': 'EOC portal - Control Room Trigger Feedback (https://www.eoc.gov.pk/trigger/feedback/)',
    'asof': ASOF,
    'note': note,
    'tables': {
        'mpqa': {'camp': 'NID Dec-26', 'rule': 'UC microplan score below 90%',
                 'cols': ['Need improvement', 'Serious issues'], 'rows': mpqa_rows,
                 'tot': ['Total', m_ni, m_ser, m_tot, m_fb]},
        'icm': {'camp': 'NID Dec-26', 'rule': 'Poorly covered or missed area flagged by the monitors',
                'cols': ['Poorly covered area', 'Missed area'], 'rows': icm_rows,
                'tot': ['Total', i_p, i_m, i_tot, i_fb]},
        'admin': {'camp': 'NID Dec-26', 'rule': 'UC coverage below 70% or above 115%',
                  'cols': ['Coverage < 70%', 'Coverage > 115%'], 'rows': admin_rows,
                  'tot': ['Total', a_lo, a_hi, a_tot, a_fb]},
    },
}
snap_txt = json.dumps(snap, ensure_ascii=False, separators=(',', ':'))
io.open(CACHE, 'w', encoding='utf-8', newline='').write(snap_txt)
print('snapshot', CACHE)
print('mpqa', snap['tables']['mpqa']['tot'], 'districts', len(mpqa))
print('icm', snap['tables']['icm']['tot'], 'both', i_both, 'districts', len(icm))
print('admin', snap['tables']['admin']['tot'], 'districts', len(admin))
print('scope', scope)

import extract_trig  # noqa: E402

tabs = extract_trig.build(snap)
chk = extract_trig.cross_check_mpqa(tabs)
print('extract_trig build OK:', chk)

old = _epicache.embedded_const(REPO, 'TRIG')
payload = {
    'src': snap['src'],
    'asof': snap['asof'],
    'day': DAY,
    'scopeNote': scope,
    'note': snap['note'],
    't': tabs,
}
assert set(payload) == set(old), (sorted(payload), sorted(old))
out_txt = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
io.open(OUT, 'w', encoding='utf-8', newline='').write(out_txt)
print('wrote out/trig.json', [(t['id'], t['tot']) for t in tabs])
print('moved vs midday read:',
      {n['id']: (o['tot'], n['tot']) for o, n in zip(old['t'], tabs) if o['tot'] != n['tot']})
