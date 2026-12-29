# -*- coding: utf-8 -*-
"""Cross-check the rendered RCA-vs-supervisory district table against the payloads.

The gate proves the page is well formed; this proves the numbers on screen are the numbers in
ERCA.rows / ESUP.rows. The DOM dump below was read out of the served page after clearing the
table's own division/district picks and ticking all 28 months, so both sides describe the
whole-period, KP-wide roll-up at one row per district.
"""
import io
import json
import re
import sys

PATH = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
DASH = u'\u2013'

DOM = ("PESHAWAR;15,319;144,738;9,228;5,984;47|DIKHAN;8,203;72,572;3,617;3,939;2|"
       "KHYBER;7,575;68,060;1,717;3,966;1|NOWSHERA;6,484;61,540;3,297;2,376;6|"
       "BANNU;5,906;56,668;2,876;2,440;7|CHARSADA;5,363;49,721;2,267;1,889;1|"
       "LAKKIMRWT;4,843;46,772;2,160;2,484;3|TANK;4,704;44,835;2,724;2,752;4|"
       "MANSEHRA;4,179;39,531;3,142;1,113;2|BAJOUR;3,984;38,898;3,737;1,092;1|"
       "MARDAN;3,850;36,243;2,846;1,164;1|SWAT;3,677;34,017;2,473;1,115;1|"
       "KOHAT;3,656;30,308;1,897;1,040;7|HARIPUR;3,418;30,905;1,892;1,012;3|"
       "SWABI;3,252;30,145;1,845;917;1|MOHMAND;3,054;26,754;2,462;1,280;29|"
       "DIRUPPER;2,902;27,402;1,341;1,099;2|DIRLOWER;2,615;23,090;2,103;704;-"
       "|MALAKAND;2,591;23,906;1,583;865;1|ORAKZAI;2,537;23,514;1,626;1,191;3|"
       "ABOTABAD;2,459;21,890;1,623;584;4|SHANGLA;2,031;19,244;1,142;591;-|"
       "HANGU;2,019;16,104;1,143;897;3|KARAK;1,739;16,610;1,623;772;6|"
       "WAZIR-S Lower;1,731;16,401;1,089;1,158;2|KOHISTANUPPER;1,413;12,642;628;441;3|"
       "BUNER;1,274;11,828;1,367;339;-|KOHISTANLOWER;1,266;12,267;669;483;1|"
       "KURRAM (Kurram Lower and Central);1,130;10,168;425;606;1|"
       "BATAGRAM;1,083;9,145;676;165;1|WAZIR-S Upper;1,068;10,352;1,152;891;-|"
       "CHITRALUPPER;990;9,429;837;273;-|CHITRALLOWER;978;8,748;494;371;2|"
       "WAZIR-N;959;8,756;1,201;1,046;2|TORGHAR;790;7,558;272;135;-|"
       "KOLAIPALAS;621;5,977;203;145;-|KURRAM (Kurram Upper);489;4,890;804;624;6")

fails = []


def ck(cond, msg):
    print(('  ok   ' if cond else '  FAIL ') + msg)
    if not cond:
        fails.append(msg)


def const_json(t, name):
    m = re.search(r'const %s\s*=\s*' % name, t)
    if not m:
        raise SystemExit('const %s not found' % name)
    s = m.end()
    d = q = 0
    esc = False
    end = -1
    for j in range(s, len(t)):
        c = t[j]
        if q:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == q:
                q = 0
            continue
        if c in '"\'':
            q = c
        elif c in '{[':
            d += 1
        elif c in '}]':
            d -= 1
            if d == 0:
                end = j + 1
                break
    if end < 0:
        raise SystemExit('unbalanced %s' % name)
    return json.loads(t[s:end])


def num(x):
    x = x.strip().replace(',', '')
    if x in ('', DASH, '-'):
        return 0
    return int(x)


with io.open(PATH, 'r', encoding='utf-8', newline='') as fh:
    t = fh.read()

ERCA = const_json(t, 'ERCA')
ESUP = const_json(t, 'ESUP')
EPIM = const_json(t, 'EPIM')


def em_dist(ed):
    for r in EPIM:
        if r.get('ed') == ed:
            ds = r.get('ds') or []
            return ds[0] if ds else ''
    return ''


agg = {}


def grp(ed):
    if ed not in agg:
        agg[ed] = {'dv': '', 'v': 0, 'k': 0, 'f': 0, 'o': 0, 'm': 0}
    return agg[ed]


for r in ERCA['rows']:
    g = grp(r['ed'])
    g['dv'] = g['dv'] or r.get('dv', '')
    g['v'] += r.get('v', 0) or 0
    g['k'] += r.get('k', 0) or 0
for r in ESUP['rows']:
    g = grp(r['ed'])
    g['dv'] = g['dv'] or r.get('dv', '')
    g['f'] += r.get('f', 0) or 0
    g['o'] += r.get('o', 0) or 0
    g['m'] += r.get('m', 0) or 0

keys = {}
for ed in agg:
    keys.setdefault(em_dist(ed) or ed, set()).add(ed)


def label(ed):
    k = em_dist(ed) or ed
    return '%s (%s)' % (k, ed) if len(keys[k]) > 1 else k


exp = {ed: label(ed) for ed in agg if any(agg[ed][n] for n in 'vkomf')}
live = {g: dict(v=0) for g in ()}
dom = {}
for line in DOM.split('|'):
    p = line.split(';')
    dom[p[0]] = dict(v=num(p[1]), k=num(p[2]), f=num(p[3]), o=num(p[4]), m=num(p[5]))

print('payload rows grouped by export district: %d, of which non-empty: %d; on screen: %d'
      % (len(agg), len(exp), len(dom)))
ck(len(dom) == len(exp), 'row count matches the payload groups')
ck(len(set(exp.values())) == len(exp), 'every on-screen label is unique')

bylab = {}
for ed, lab in exp.items():
    g = agg[ed]
    bylab[lab] = dict(v=g['v'], k=g['k'], f=g['f'], o=g['o'], m=g['m'])

miss = [x for x in dom if x not in bylab]
extra = [x for x in bylab if x not in dom]
ck(not miss, 'no unexpected label on screen: %s' % (miss,))
ck(not extra, 'no payload district missing from screen: %s' % (extra,))

bad = []
for lab in sorted(bylab):
    if lab not in dom:
        continue
    for n in 'vkfom':
        if bylab[lab][n] != dom[lab][n]:
            bad.append('%s %s payload=%d screen=%d' % (lab, n, bylab[lab][n], dom[lab][n]))
ck(not bad, 'every cell matches its payload sum' if not bad else 'cell mismatches: %s' % (bad,))

tv = sum(x['v'] for x in bylab.values())
tk = sum(x['k'] for x in bylab.values())
tf = sum(x['f'] for x in bylab.values())
to = sum(x['o'] for x in bylab.values())
tm = sum(x['m'] for x in bylab.values())
print('table totals: RCA visits %d, children checked %d, fixed %d, outreach %d, mobile %d'
      % (tv, tk, tf, to, tm))
rv = sum(r.get('v', 0) or 0 for r in ERCA['rows'])
rk = sum(r.get('k', 0) or 0 for r in ERCA['rows'])
ck(tv == rv and tk == rk, 'the RCA columns re-sum to the payload (%d/%d)' % (rv, rk))
ck(tf == sum(r.get('f', 0) or 0 for r in ESUP['rows'])
   and to == sum(r.get('o', 0) or 0 for r in ESUP['rows'])
   and tm == sum(r.get('m', 0) or 0 for r in ESUP['rows']),
   'the visit-type columns re-sum to ESUP')
ck(tv == sum(x['v'] for x in dom.values()) and tk == sum(x['k'] for x in dom.values()),
   'the screen totals match the payload totals')

print('divisions seen in the payload rows: %d' % len(set(agg[e]['dv'] for e in agg)))
print('')
print('XCHECK PASSED' if not fails else 'XCHECK FAILED: %d' % len(fails))
sys.exit(1 if fails else 0)
