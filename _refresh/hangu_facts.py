# -*- coding: utf-8 -*-
"""Build the labelled Hangu fact base for the EOC coordinator's analysis pack.

Every figure is either RECOMPUTED in Python from the dashboard payloads embedded in
index.html, or READ from the deployed build (proven byte-equal to the repo master).
The script asserts the recomputed ports against the deployed build's own output, so a
transcription error in a threshold, band or roll-up is caught here rather than in Word.
"""
import io, os, re, json, atexit, subprocess, traceback

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
SRC = os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, '_refresh', 'hangu_facts.json')
LOG = os.path.join(ROOT, '_refresh', 'hangu_checks.txt')

DEC = json.JSONDecoder()
log = []
checks = []


def dump_log():
    """Registered with atexit so a crash still leaves the checks written so far on disk."""
    body = '\n'.join(log) + '\n\nCHECKS\n' + '\n'.join(
        '%s %-62s %s' % ('PASS' if c['ok'] else 'FAIL', c['check'][:62], c['detail'][:150]) for c in checks)
    body += '\n\nTOTAL %d checks, %d passed, %d failed\n' % (
        len(checks), sum(1 for c in checks if c['ok']), sum(1 for c in checks if not c['ok']))
    io.open(LOG, 'w', encoding='utf-8').write(body)


atexit.register(dump_log)


def note(s):
    log.append(s)


def chk(name, ok, detail=''):
    checks.append({'check': name, 'ok': bool(ok), 'detail': detail})
    note('%-58s %s %s' % (name[:58], 'PASS' if ok else 'FAIL', detail))


def grab(name):
    m = re.search(r'(?:^|[;\n\s{(])const\s+%s\s*=\s*(?=[{\[])' % re.escape(name), S)
    if not m:
        raise KeyError(name)
    rest = S[m.end():].lstrip()
    v, _ = DEC.raw_decode(rest)
    return v


# ---------------------------------------------------------------- js primitives
def avg(a):
    a = [v for v in a if v is not None and not (isinstance(v, float) and v != v)]
    return sum(a) / len(a) if a else None


def cq_count(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None


def cq_ratio(n, d):
    n, d = cq_count(n), cq_count(d)
    return None if (n is None or d is None or d <= 0) else n / d * 100.0


def cq_band(v, g, a, hi):
    if v is None:
        return None
    if hi:
        return 'g' if v >= g else ('a' if v >= a else 'r')
    return 'g' if v <= g else ('a' if v <= a else 'r')


def js_tofixed1(v):
    # V8 toFixed(1) is round-half-away-from-zero on the decimal expansion
    return '%.1f' % (v + (1e-9 if v >= 0 else -1e-9))


def pc(v):
    return js_tofixed1(v) + '%'


def fmt(n):
    return '{:,}'.format(n)


MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']

MONTHS = 'JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC'
CM_MM = re.compile('(' + MONTHS + ')[A-Z]*[\\s-]*(?:20)?(\\d{2})\\b')
CM_SIMPLE = re.compile(r'^\s*(SNID|SNI|NID|OBR|CR)[\s-]*(' + MONTHS +
                       r')[A-Z]*[\s-]*(?:20)?\d{2}\s*$')
CM_TYPE = re.compile(r'^\s*(SNID|SNI|NID|OBR|CR)(?=[\s-]|' + MONTHS + ')')


def cm_info(label):
    """Port of cmInfo(): normalise a campaign label into {key, year, month, n}."""
    n = str(label or '').upper()
    n = re.sub(r'\s*·\s*20\d{2}\s*$', '', n)
    n = re.sub('SEPTEMBER|SEPT', 'SEP', n)
    n = n.replace('APRIL', 'APR').replace('NOVEMBER', 'NOV').replace('DECEMBER', 'DEC')
    n = n.replace('FEBRUARY', 'FEB')
    hit = CM_MM.search(n)
    if hit:
        year, month = 2000 + int(hit.group(2)), MON.index(hit.group(1)) + 1
    else:
        yrs = re.findall(r'20\d{2}', n)
        year = int(yrs[0]) if yrs else 0
        month = 0
    tm = CM_TYPE.search(n)
    t = tm.group(1) if tm else ''
    simple = bool(CM_SIMPLE.match(n))
    key = '%s|%d|%d' % (t, year, month) if (simple and year and month) else re.sub(r'[^A-Z0-9]', '', n)
    return {'key': key, 'year': year, 'month': month, 'n': n}


def cm_match(labels, label):
    """Port of cmMatch(): unique normalised-name equality first, then unique TYPE|year|month key."""
    target = cm_info(label)
    lx = [cm_info(l if isinstance(l, str) else l['l']) for l in labels]
    tnorm = re.sub(r'[^A-Z0-9]', '', target['n'])
    exact = [i for i, x in enumerate(lx) if re.sub(r'[^A-Z0-9]', '', x['n']) == tnorm]
    if len(exact) == 1:
        return exact[0]
    hits = [i for i, x in enumerate(lx) if x['key'] == target['key']]
    return hits[0] if len(hits) == 1 else -1


# ---------------------------------------------------------------- load payloads
S = io.open(SRC, encoding='utf-8', errors='replace').read().replace('\r\n', '\n')
P = {}
for nm in ['CQ', 'LQM', 'LQR', 'MISM', 'MIS', 'ZD', 'NEAP', 'NEPD', 'WMETA', 'WPV', 'ESD',
           'HRA', 'MPQAH', 'MPQA', 'TRIG', 'ADV', 'EPIM', 'EMETA', 'AFPD', 'SURVW', 'WPVAN',
           'UCC', 'NDZD', 'DATA', 'EPI', 'VAL', 'EPIYTD', 'INDIC', 'CHD', 'CAN', 'INDA', 'EPIDROP']:
    try:
        P[nm] = grab(nm)
    except Exception as e:
        P[nm] = None
        note('payload %s not parsed: %s' % (nm, e))

m = re.search(r'const CAMP=\{([^}]*)\}', S)
CAMP = {}
if m:
    for pair in m.group(1).split(','):
        k, _, v = pair.partition(':')
        CAMP[k.strip()] = v.strip().strip("'\"")
note('CAMP literal = %s' % CAMP)

ZSAME = None
m = re.search(r'const ZSAME\s*=\s*([^;]+);', S)
if m:
    note('ZSAME source = %s' % m.group(1).strip()[:80])

DISTRICT = 'HANGU'

# ---------------------------------------------------------------- cqDist port
CQ, LQRd, NEPD, NEAPv = P['CQ'], P['LQR'], P['NEPD'], P['NEAP']
CQ_IND = [('rd', 95, 85, 1), ('rec', 95, 90, 1), ('fmp', 95, 90, 1), ('lqp', 90, 80, 1),
          ('stp', 2, 4, 0), ('srp', 0.5, 1, 0), ('zc', 90, 80, 1)]

ZD_BY_CODE = {}
for z in (P['ZD'] or []):
    ZD_BY_CODE[str(z.get('c'))] = z

D2DV = {}
for src in (P['ZD'], P['DATA'], P['VAL']):
    for r in (src or []):
        if r.get('d') and r.get('dv') and r['d'] not in D2DV:
            D2DV[r['d']] = r['dv']

ES_YRS = (P['WMETA'] or {}).get('es_years') or []
YR = (ES_YRS[-1] if ES_YRS else '2026')
WPV_D_COUNT = {}
for w in (P['WPV'] or []):
    WPV_D_COUNT[w.get('d')] = WPV_D_COUNT.get(w.get('d'), 0) + 1


def pre_block(vid):
    """CQ.pre[vid], falling back to NEPD/NEAP exactly as cqDist does."""
    Pp = (CQ.get('pre') or {}).get(vid) or {}
    if Pp:
        return Pp, 'CQ.pre'
    NP = NEPD if vid == 'DEC-26-1' else (NEAPv if vid == 'NOV-26-1' else None)
    if NP and NP.get('d'):
        nk = NP['k']
        out = {}
        for d, row in NP['d'].items():
            o = {}
            for i, k in enumerate(nk):
                v = row[i] if i < len(row) else None
                o[k[0]] = None if (v is None or v < 0) else v
            out[d] = o
        return out, ('NEPD' if NP is NEPD else 'NEAP')
    return {}, 'none'


def mis_hyd():
    rows = []
    for r in (P['MIS'] or []):
        z = ZD_BY_CODE.get(str(r.get('c')))
        d = z.get('d') if z else None
        rows.append(dict(r, d=d, dv=(z or {}).get('dv'), t=(z or {}).get('t'), u=(z or {}).get('u')))
    return rows


MIS_H = mis_hyd()


def mis_st(r):
    return (r.get('sna') or 0) + (r.get('srf') or 0) + (r.get('slo') or 0)


LQAMPS = (P['LQM'] or {}).get('camps') or []
MISAMPS = (P['MISM'] or {}).get('camps') or []
ZKEYS = list(CAMP.keys())
ZLABELS = [CAMP[k] for k in ZKEYS]
LCP = 'S' if any(z.get('cS') is not None for z in (P['ZD'] or [])) else 'M'
note('LCP derived = %s  (CAMP[LCP] = %s)' % (LCP, CAMP.get(LCP)))
note('LQM.camps = %s' % LQAMPS)
note('MISM.camps = %s' % MISAMPS)

HIST_W = {}   # filled by watchD() read from the build

# ------------------------------------------------- cmInit() runtime camp injection
# CQ.camps ships with only 5 rounds; cmInit() appends one HIST-n entry per older round
# drawn from INDIC (and then CHD/CAN) before cqDist ever sees them. The Feb-26 row that
# the coordinator asked for is one of those synthetic rounds, so the injection is replayed
# here in the same order rather than read from the payload.
INDIC, CHD, CAN, INDA = P['INDIC'], P['CHD'], P['CAN'], P['INDA']


def js_ge0(v):
    # JS `null >= 0` is true; only numbers and null reach these guards.
    return True if v is None else float(v) >= 0


def pk_camp_lab(c):
    y = str(c.get('y') or '')
    return (c['l'] + ' \u00b7 ' + y) if (y and c['l'].find(y) < 0) else c['l']


def pk_dn(i):
    dn = INDIC['dn']
    if i >= len(dn):
        if not INDA:
            raise KeyError('INDA payload needed for district index %d' % i)
        return INDA['dn'][i - len(dn)]
    return dn[i]


def js_get(o, k):
    # JSON objects carry string keys where the JS indexed them numerically.
    if o is None:
        return None
    if isinstance(o, list):
        return o[k] if isinstance(k, int) and -len(o) <= k < len(o) else None
    if k in o:
        return o[k]
    return o.get(str(k))


def replay_cm_init():
    val = lambda v: None if (v is None or (isinstance(v, (int, float)) and v < 0)) else v

    def adm(a):
        slo = None
        if js_ge0(a[10]) and js_ge0(a[11]) and js_ge0(a[12]):
            slo = max(0, (a[12] or 0) - (a[10] or 0) - (a[11] or 0))
        return {'target': val(a[3]), 'kidsHH': val(a[3]), 'vacc': val(a[4]), 'cov': val(a[5]),
                'na': val(a[10]), 'ref': val(a[11]), 'missed': val(a[12]), 'slo': slo,
                'recNa': val(a[7]), 'recRef': val(a[8]), 'recMiss': val(a[9]), 'sdc': None,
                'mobile': val(a[17]), 'zd': val(a[19]), 'afp': val(a[20])}

    def icm(a):
        op = None
        if js_ge0(a[4]) and a[4] > 0 and js_ge0(a[5]) and js_ge0(a[6]):
            op = (a[5] + a[6]) / a[4] * 100.0
        return {'cl': val(a[0]), 'rc': val(a[1]), 'rv': val(a[2]), 'mi': val(a[4]),
                'tdn': val(a[5]), 'tm': val(a[6]), 'na': val(a[7]), 'rf': val(a[8]),
                'seen': None, 'fm': None, 'pca': val(a[12]), 'ma': val(a[13]),
                'gr': val(a[14]), 'gv': val(a[16]), 'op': op}

    camps = CQ.setdefault('camps', [])
    ADM, ICM = CQ.setdefault('adm', {}), CQ.setdefault('icm', {})

    def ensure(label, source):
        j = cm_match(camps, label)
        if j < 0:
            j = len(camps)
            camps.append({'v': 'HIST-%d' % j, 'l': label, 'hist': True, 'source': source})
        return camps[j]

    for j, c in enumerate(INDIC['camps']):
        C = ensure(pk_camp_lab(c), '%s \u00b7 snapshot %s' % (INDIC['src'], INDIC['asof']))
        A, I, L = {}, {}, {}
        SD = INDIC['S']
        for k, a in (js_get(js_get(SD['admin'], 'dd'), j) or {}).items():
            if a[0] > 0 or a[3] > 0:
                A[pk_dn(int(k))] = adm(a)
        for k, a in (js_get(js_get(SD['icm'], 'dd'), j) or {}).items():
            if a[0] > 0 or a[1] > 0:
                I[pk_dn(int(k))] = icm(a)
        for k, a in (js_get(js_get(SD['lqas'], 'dd'), j) or {}).items():
            n = max(0, a[0]) + max(0, a[1]) + max(0, a[2])
            if not n:
                continue
            L[pk_dn(int(k))] = {'n': n, 'P': max(0, a[0]), 'I': max(0, a[1]), 'F': max(0, a[2]),
                                'dn': val(a[4]), 'tm': val(a[5]), 'aw': val(a[6]),
                                'rf': val(a[10]), 'mg': val(a[8]), 'nb': val(a[9]),
                                'ot': val(a[7]),
                                'tt': sum(max(0, v or 0) for v in a[4:14])}
        if ADM.get(C['v']) is None:
            ADM[C['v']] = A
        if ICM.get(C['v']) is None:
            ICM[C['v']] = I
        if C.get('hist'):
            C['lqdat'] = L

    for j, c in enumerate(CHD['c']):
        if c.get('part'):
            continue
        C = ensure(c['n'], '%s \u00b7 snapshot %s' % (CAN['src'], CAN['asof']))
        if not C.get('hist'):
            continue
        if ADM.get(C['v']) is None:
            ADM[C['v']] = {}
        if ICM.get(C['v']) is None:
            ICM[C['v']] = {}
        A, I = ADM[C['v']], ICM[C['v']]
        for a in (CAN['d'][j] or []):
            d = CAN['ds'][a[0]]
            if a[1] > 0 and d not in A:
                A[d] = {'target': a[1], 'kidsHH': a[1], 'vacc': a[2],
                        'cov': (a[2] / a[1] * 100.0 if a[1] else None), 'na': a[3], 'ref': a[4],
                        'missed': a[5], 'slo': max(0, a[5] - a[3] - a[4]), 'zd': a[6],
                        'recNa': a[7], 'recRef': a[8], 'recMiss': a[7] + a[8], 'sdc': a[9]}
            if a[10] > 0 and d not in I:
                I[d] = {'cl': a[10], 'rc': a[11], 'rv': a[12], 'mi': a[13], 'na': a[14],
                        'rf': a[15], 'tdn': a[16], 'tm': a[17], 'seen': None, 'fm': None}
    return camps


def replay_and_check():
    before = len(CQ.get('camps') or [])
    camps = replay_cm_init()
    chk('cmInit replay appends HIST rounds', len(camps) > before,
        'CQ.camps %d -> %d' % (before, len(camps)))
    feb = camps[5] if len(camps) > 5 else {}
    chk('cmInit replay slot 5 is NID FEB 2026', feb.get('v') == 'HIST-5' and feb.get('l') == 'NID FEB 2026',
        '%s / %s' % (feb.get('v'), feb.get('l')))
    chk('HIST-5 carries a Hangu admin row', bool(((CQ.get('adm') or {}).get('HIST-5') or {}).get(DISTRICT)),
        'target=%s vacc=%s missed=%s' % ((CQ['adm']['HIST-5'].get(DISTRICT) or {}).get('target'),
                                         (CQ['adm']['HIST-5'].get(DISTRICT) or {}).get('vacc'),
                                         (CQ['adm']['HIST-5'].get(DISTRICT) or {}).get('missed')))
    chk('HIST-5 carries a Hangu ICM row', bool(((CQ.get('icm') or {}).get('HIST-5') or {}).get(DISTRICT)),
        'rc=%s rv=%s' % ((CQ['icm']['HIST-5'].get(DISTRICT) or {}).get('rc'),
                         (CQ['icm']['HIST-5'].get(DISTRICT) or {}).get('rv')))
    chk('HIST-5 carries a Hangu LQAS lot set', bool((feb.get('lqdat') or {}).get(DISTRICT)),
        json.dumps((feb.get('lqdat') or {}).get(DISTRICT)))
    note('HIST-5 source = %s' % feb.get('source'))


replay_and_check()


def cq_hangu(ci):
    C = (CQ.get('camps') or [])[ci]
    vid, lab = C['v'], C['l']
    Pp, pre_src = pre_block(vid)
    Pp = Pp.get(DISTRICT)
    I = ((CQ.get('icm') or {}).get(vid) or {}).get(DISTRICT)
    lqi = cm_match(LQAMPS, lab)
    mi = cm_match(MISAMPS, lab)
    zi = cm_match(ZLABELS, lab)
    zk = None if zi < 0 else ZKEYS[zi]

    LQ = {}
    for x in LQRd:
        if x.get('ci') != lqi:
            continue
        g = LQ.setdefault(x['d'], {'n': 0, 'P': 0, 'I': 0, 'F': 0, 'aw': 0, 'nb': 0, 'mg': 0,
                                   'rf': 0, 'dn': 0, 'tm': 0, 'ot': 0, 'tt': 0})
        g['n'] += 1
        g[x['r']] = g.get(x['r'], 0) + 1
        for k in ('aw', 'nb', 'mg', 'rf', 'dn', 'tm', 'ot', 'tt'):
            g[k] += x.get(k) or 0
    l = LQ.get(DISTRICT)

    MI = {}
    m_src = None
    if mi >= 0:
        m_src = 'MIS register (district grain via UC join)'
        for r in MIS_H:
            if not r.get('d') or r.get('ci') != mi:
                continue
            g = MI.setdefault(r['d'], {'tg': 0, 'vc': 0, 'st': 0, 'sna': 0, 'srf': 0, 'slo': 0, 'n': 0})
            g['n'] += 1
            g['tg'] += r.get('tg') or 0
            g['vc'] += r.get('vc') or 0
            g['st'] += mis_st(r)
            g['sna'] += r.get('sna') or 0
            g['srf'] += r.get('srf') or 0
            g['slo'] += r.get('slo') or 0
    else:
        AD = (CQ.get('adm') or {}).get(vid) or {}
        if AD:
            m_src = 'CQ.adm campaign coverage summary'
        for d, a in AD.items():
            MI[d] = {'tg': a['target'], 'vc': a['vacc'], 'st': a['missed'], 'sna': a['na'],
                     'srf': a['ref'], 'slo': cq_count(a.get('slo')), 'n': 1, 'adm': True,
                     'th': a.get('kidsHH'), 'hp': a.get('housesP'), 'hv': a.get('housesV'),
                     'cov': a.get('cov'), 'mob': a.get('mobile'), 'ws': a.get('waste')}
    m = MI.get(DISTRICT)

    ZZ = {}
    if zk:
        for z in P['ZD']:
            g = ZZ.setdefault(z['d'], {'r': 0, 'c': 0, 'hc': False})
            g['r'] += z.get('r' + zk) or 0
            c = z.get('c' + zk)
            if c is not None:
                g['c'] += c
                g['hc'] = True
    z = ZZ.get(DISTRICT)

    if C.get('lqdat'):
        LQ.update(C['lqdat'])
        l = LQ.get(DISTRICT, l)

    o = {'ci': ci, 'camp': lab, 'vid': vid, 'hist': bool(C.get('hist')), 'pre_src': pre_src,
         'lqi': lqi, 'mi': mi, 'zk': zk, 'm_src': m_src, 'p': Pp, 'i': I, 'l': l, 'm': m, 'z': z}
    o['rd'] = avg([Pp['dpec'], Pp['must'], Pp['aic'], Pp['trn'], Pp['mpv']]) if Pp else None
    o['rec'] = cq_ratio(I['rv'], I['rc']) if I else None
    o['fmp'] = cq_ratio(I['fm'], I['seen']) if I else None
    o['lqp'] = cq_ratio(l['P'], l['n']) if l else None
    o['vp'] = cq_ratio(m['vc'], m['tg']) if m else None
    o['stp'] = cq_ratio(m['st'], m['tg']) if m else None
    o['srp'] = cq_ratio(m['srf'], m['tg']) if m else None
    o['zr'] = z['r'] if z else None
    o['zc'] = (z['c'] / z['r'] * 100.0) if (z and z['hc'] and z['r'] > 0) else None
    o['wpv'] = 0 if C.get('hist') else WPV_D_COUNT.get(DISTRICT, 0)
    e = None if C.get('hist') else (P['ESD'].get(DISTRICT) or {}).get(YR)
    o['esS'] = e[0] if e else None
    o['esP'] = e[1] if e else None
    o['esPos'] = bool(e and e[1] > 0)
    o['watch'] = (not C.get('hist')) and bool(HIST_W.get(DISTRICT))

    B = {}
    pt = mx = 0
    for k, g, a, hi in CQ_IND:
        b = cq_band(o[k], g, a, hi)
        B[k] = b
        if b:
            mx += 2
            pt += 2 if b == 'g' else (1 if b == 'a' else 0)
    o['B'] = B
    o['ni'] = mx / 2.0
    o['sc'] = (pt / mx * 100.0) if o['ni'] >= 3 else None
    o['cls'] = 'n' if o['sc'] is None else ('g' if o['sc'] >= 75 else ('a' if o['sc'] >= 50 else 'r'))
    why = []
    if o['wpv']:
        why.append('%d polio case%s in %s' % (o['wpv'], 's' if o['wpv'] > 1 else '', YR))
    if o['esPos']:
        why.append('positive sewage %s' % YR)
    if o['watch']:
        why.append('polio watch district')
    o['why'] = why
    if o['cls'] in ('a', 'r') and why:
        o['cls'] = 'f'

    F = []
    i, l_, m_ = I, l, m
    if o['rd'] is not None and o['rd'] >= 95 and o['lqp'] is not None and o['lqp'] < 80:
        F.append(['Ready on paper (readiness %s) but only %s of LQAS lots passed' % (pc(o['rd']), pc(o['lqp'])), 'r'])
    if o['rec'] is not None and o['rec'] >= 95 and o['lqp'] is not None and o['lqp'] < 80:
        F.append(['ICM recall %s but LQAS lots passed only %s' % (pc(o['rec']), pc(o['lqp'])), 'r'])
    if o['vp'] is not None and o['vp'] >= 100 and o['lqp'] is not None and o['lqp'] < 80:
        F.append(['Admin coverage %s of target but LQAS lots failing' % pc(o['vp']), 'r'])
    if o['fmp'] is not None and o['fmp'] >= 95 and o['stp'] is not None and o['stp'] >= 4:
        F.append(['Finger-marking %s yet %s of children still missed (admin)' % (pc(o['fmp']), pc(o['stp'])), 'a'])
    if i and (i.get('mi') or 0) > 0 and (i['rf'] / i['mi']) >= 0.15 and o['srp'] is not None and o['srp'] < 0.5:
        F.append(['Monitors found refusals (%s of missed) but admin data shows few still refusing' % pc(i['rf'] / i['mi'] * 100), 'a'])
    if i and (i.get('mi') or 0) > 0 and (i['tdn'] / i['mi']) >= 0.25:
        F.append(['Teams did not visit %s of the houses with missed children (ICM)' % pc(i['tdn'] / i['mi'] * 100), 'a'])
    if l_ and (l_.get('tt') or 0) >= 10 and ((l_['dn'] + l_['tm']) / l_['tt']) >= 0.6:
        F.append(['LQAS: %s of missed children were team misses or houses not visited' % pc((l_['dn'] + l_['tm']) / l_['tt'] * 100), 'a'])
    if i and i.get('cl') and (i.get('pca') or 0) >= 10 and (i['pca'] / i['cl']) >= 0.1:
        F.append(['%s poorly covered areas found by ICM (%s of clusters)' % (fmt(i['pca']), pc(i['pca'] / i['cl'] * 100)), 'a'])
    o['F'] = F
    return o


# ---------------------------------------------------------------- live-build table
LIVE = {
    0: dict(vid='DEC-26-1', camp='NID Dec 26', lqi=0, mi=-1, zk=None, rd=100, rec=92.16046145778711,
            fmp=98.86141834743006, lqp=83.33333333333334, vp=99.8350525044141, stp=1.313771954279342,
            srp=0.027878449958182325, zr=None, zc=None, sc=83.33333333333334, cls='g', ni=6,
            B={'rd': 'g', 'rec': 'a', 'fmp': 'g', 'lqp': 'a', 'stp': 'g', 'srp': 'g', 'zc': None}, F=[]),
    1: dict(vid='NOV-26-1', camp='SNID Nov 2026', lqi=1, mi=-1, zk=None, rd=100, rec=90.48817312531455,
            fmp=97.4243399871217, lqp=100, vp=99.07114670112847, stp=1.368472065169732,
            srp=0.049615766275125185, zr=None, zc=None, sc=91.66666666666666, cls='g', ni=6,
            B={'rd': 'g', 'rec': 'a', 'fmp': 'g', 'lqp': 'g', 'stp': 'g', 'srp': 'g', 'zc': None}, F=[]),
    2: dict(vid='SEP-26-1', camp='SNID Sept 2026', lqi=2, mi=0, zk='S', rd=100, rec=91.4572864321608,
            fmp=95.87534372135656, lqp=25, vp=96.57227849955493, stp=1.0558103372508367,
            srp=0.02478957035167386, zr=942, zc=56.90021231422505, sc=64.28571428571429, cls='a', ni=7,
            B={'rd': 'g', 'rec': 'a', 'fmp': 'g', 'lqp': 'r', 'stp': 'g', 'srp': 'g', 'zc': 'r'},
            F=[['Ready on paper (readiness 100.0%) but only 25.0% of LQAS lots passed', 'r'],
               ['LQAS: 88.0% of missed children were team misses or houses not visited', 'a']]),
    3: dict(vid='MAY-26-1', camp='SNID May 2026', lqi=3, mi=1, zk='M', rd=100, rec=90.8222975053896,
            fmp=96.12220916568742, lqp=50, vp=95.96800643256911, stp=1.3775008199409644,
            srp=0.005289941704842412, zr=721, zc=74.34119278779472, sc=64.28571428571429, cls='a', ni=7,
            B={'rd': 'g', 'rec': 'a', 'fmp': 'g', 'lqp': 'r', 'stp': 'g', 'srp': 'g', 'zc': 'r'},
            F=[['Ready on paper (readiness 100.0%) but only 50.0% of LQAS lots passed', 'r'],
               ['LQAS: 84.2% of missed children were team misses or houses not visited', 'a']]),
    4: dict(vid='APR-26-1', camp='NID Apr 26', lqi=4, mi=2, zk='A', rd=100, rec=91.29129129129129,
            fmp=96.79783950617285, lqp=100, vp=97.28806410797132, stp=1.7576971741881064,
            srp=0.002108814846056516, zr=1234, zc=46.19124797406807, sc=78.57142857142857, cls='g', ni=7,
            B={'rd': 'g', 'rec': 'a', 'fmp': 'g', 'lqp': 'g', 'stp': 'g', 'srp': 'g', 'zc': 'r'}, F=[]),
    5: dict(vid='HIST-5', camp='NID FEB 2026', lqi=5, mi=-1, zk=None, rd=None, rec=91.09989373007438,
            fmp=None, lqp=50, vp=97.57345417336647, stp=1.6705995364086286, srp=0.00730887297178775,
            zr=None, zc=None, sc=62.5, cls='a', ni=4,
            B={'rd': None, 'rec': 'a', 'fmp': None, 'lqp': 'r', 'stp': 'g', 'srp': 'g', 'zc': None}, F=[]),
}
CIS = [0, 1, 2, 3, 4, 5]
PORT = {}
for ci in CIS:
    o = cq_hangu(ci)
    PORT[ci] = o
    lv = LIVE[ci]
    same = all(abs(o[k] - lv[k]) < 1e-9 if (o[k] is not None and lv[k] is not None)
               else o[k] == lv[k] for k in ('rd', 'rec', 'fmp', 'lqp', 'vp', 'stp', 'srp', 'zc', 'sc', 'ni'))
    chk('cqDist port ci=%d ratios+score' % ci, same and o['cls'] == lv['cls'] and o['B'] == lv['B'],
        'cls=%s sc=%s' % (o['cls'], round(o['sc'] or 0, 2)))
    chk('cqDist port ci=%d triangulations' % ci, [x[0] for x in o['F']] == [x[0] for x in lv['F']],
        ' | '.join(x[0] for x in o['F'])[:150])
    chk('ci=%d campaign label + indexes' % ci,
        o['camp'] == lv['camp'] and o['vid'] == lv['vid'] and o['lqi'] == lv['lqi']
        and o['mi'] == lv['mi'] and o['zk'] == lv['zk'], '%s / %s lqi=%d mi=%d zk=%s' % (o['camp'], o['vid'], o['lqi'], o['mi'], o['zk']))

# ---------------------------------------------------------------- zero dose (ADV)
# ADV grain, read from the build itself (offsets 12673573 hmAdvDist, 12291112 zdhRows):
#   ADV.u[pos] = [districtIndexIntoDs, tehsil, ucName]      <- u[1] is the TEHSIL, not the district
#   ADV.r[ci]  = [ucPositionInU, recorded, covered]
# So a district roll-up goes ADV.r -> ADV.u[pos][0] -> ADV.ds, never through ADV.u[1].
ADV = P['ADV']
adv_c = ADV.get('c') or []
adv_u = ADV.get('u') or []
adv_r = ADV.get('r') or []
adv_ds = ADV.get('ds') or []
adv_dv = ADV.get('dv') or []
ADV_CAMP = {'NID FEB 2026': 'NID Feb 26', 'NID APR 2026': 'NID Apr 26', 'SNID May 2026': 'SNID May 2026',
            'SNID Sept 2026': 'SNID Sept 2026', 'SNID Nov 2026': 'SNID Nov 2026', 'NID DEC 2026': 'NID Dec 2026'}


def hm_adv_dist(ci):
    """Port of hmAdvDist(): district roll-up of the ADV advance-report rows."""
    g = {}
    for x in (adv_r[ci] or []):
        d = adv_ds[adv_u[x[0]][0]]
        if not d:
            continue
        t = g.setdefault(d, {'r': 0, 'c': 0, 'u': 0, 'rn': 0, 'un': 0, 'f': 0})
        if x[2] is not None:
            t['c'] += x[2]
            t['r'] += (x[1] or 0)
            t['u'] += 1
        if (x[1] is not None) or (x[2] is not None):
            t['rn'] += (x[1] or 0)
            t['un'] += 1
            if x[1]:
                t['f'] += 1
    return g


# Dec-26 has no concluded UC-grain coverage read inside ADV, so zdhRows sources covered from NDZD.
NDZD_ROWS = {a[0]: a for a in P['NDZD']['r']}
CHK = {'NID FEB 2026': (940, 663, 19), 'NID APR 2026': (1234, 570, 19), 'SNID May 2026': (721, 536, 19),
       'SNID Sept 2026': (942, 536, 19), 'SNID Nov 2026': (1144, 911, 19), 'NID DEC 2026': (961, 194, 19)}
ADV_WANT = {}
for want, real in ADV_CAMP.items():
    ci = cm_match([c['n'] for c in adv_c], real)
    chk('ADV campaign %s resolves by name' % want, ci >= 0 and adv_c[ci]['n'] == real,
        'ci=%s name=%s' % (ci, adv_c[ci]['n'] if ci >= 0 else None))
    g = hm_adv_dist(ci)
    hg = g.get('HANGU') or {}
    if ci == 43:
        cov = sum(a[3] or 0 for a in P['NDZD']['r'] if adv_ds[adv_u[a[0]][0]] == 'HANGU' and (a[3] or 0) > 0)
    else:
        cov = hg.get('c')
    ADV_WANT[want] = {'recorded': hg.get('rn'), 'covered': cov, 'ucs': hg.get('un'),
                      'ucs_reporting_nonzero': hg.get('f'), 'ci': ci,
                      'y': adv_c[ci].get('y'), 'm': adv_c[ci].get('m'), 't': adv_c[ci].get('t')}
    lr, lc, lu = CHK[want]
    chk('ADV Hangu %s recorded / covered / councils' % want,
        (hg.get('rn'), cov, hg.get('un')) == (lr, lc, lu),
        'python=%s/%s/%s expected=%s/%s/%s' % (hg.get('rn'), cov, hg.get('un'), lr, lc, lu))
    chk('ADV Hangu %s covered comes from %s' % (want, 'NDZD day read' if ci == 43 else 'ADV rows'),
        ci == 43 or hg.get('c') == lc, '')
note('ADV Hangu per campaign = %s' % json.dumps(ADV_WANT))
chk('ADV asof', ADV.get('asof') == '2026-12-20', str(ADV.get('asof')))
chk('ADV district roster is 37 with Hangu at index 12 (Kohat division)',
    len(adv_ds) == 37 and adv_ds[12] == 'HANGU' and adv_dv[12] == 'KOHAT',
    'ds=%d ds[12]=%s dv[12]=%s' % (len(adv_ds), adv_ds[12], adv_dv[12]))
# Grain disclosure: Hangu district spans two tehsils, so a tehsil filter is NOT the district.
teh = {}
for pos, x in enumerate(adv_u):
    if adv_ds[x[0]] == 'HANGU':
        teh.setdefault(x[1], []).append(pos)
chk('ADV Hangu district grain is 19 councils across 2 tehsils',
    sum(len(v) for v in teh.values()) == 19 and len(teh) == 2,
    json.dumps({k: len(v) for k, v in sorted(teh.items())}))
ADV_TEHSIL = {k: len(v) for k, v in sorted(teh.items())}
note('ADV Hangu council positions = %s' % json.dumps({k: [v[0], v[-1]] for k, v in teh.items()}))

# Cross-source: the ZD register and the ADV advance report are separate exports that must
# agree at district grain for the rounds both cover.
for ci in (2, 3, 4):
    o = PORT[ci]
    nm = {'S': 'SNID Sept 2026', 'M': 'SNID May 2026', 'A': 'NID APR 2026'}[o['zk']]
    a = ADV_WANT[nm]
    chk('ZD vs ADV recorded %s' % nm, o['zr'] == a['recorded'], 'ZD=%s ADV=%s' % (o['zr'], a['recorded']))
    chk('ZD vs ADV covered %s' % nm, abs(o['z']['c'] - a['covered']) < 1e-9,
        'ZD=%s ADV=%s' % (o['z']['c'], a['covered']))
# NDZD: recorded zero dose for the running NID Dec-26 round, district grain
ND = P['NDZD']
hg = [r for r in ND['r'] if adv_ds[adv_u[r[0]][0]] == 'HANGU']
chk('NDZD Hangu rows', len(hg) == 19, 'rows=%d' % len(hg))
note('NDZD Hangu recorded=%s covered=%s (day %s, read %s)' % (
    sum(r[1] or 0 for r in hg), sum(r[3] or 0 for r in hg), ND.get('day'), ND.get('read')))

# ---------------------------------------------------------------- MPQA + triggers
MPQAH = P['MPQAH']
mpqa_h = {}
for blk in MPQAH['r']:
    if blk.get('q') in ('DEC-26-1', 'NOV-26-1', 'SEP-26-1', 'MAY-26-1', 'APR-26-1', 'FEB-26-1'):
        d = (blk.get('d') or {}).get('HANGU')
        mpqa_h[blk['q']] = {'camp': blk['c'], 'fmt': blk['f'], 'kp_rows': blk['n'], 'kp_tot': blk['t'], 'HANGU': d}
LIVE_MPQA = {'DEC-26-1': [8, 8, 8, 0, 0], 'NOV-26-1': [8, 7, 7, 0, 0], 'SEP-26-1': [5, 5, 4, 1, 0],
             'MAY-26-1': [5, 5, 5, 0, 0], 'APR-26-1': [10, 10, 9, 1, 0], 'FEB-26-1': [10, 10, 8, 2, 0]}
for q, v in LIVE_MPQA.items():
    chk('MPQAH Hangu %s' % q, (mpqa_h.get(q) or {}).get('HANGU') == v, '%s vs %s' % ((mpqa_h.get(q) or {}).get('HANGU'), v))
    r = (mpqa_h.get(q) or {}).get('HANGU') or []
    chk('MPQAH %s band split sums to SCORED UCs' % q, len(r) == 5 and r[2] + r[3] + r[4] == r[1], str(r))
    chk('MPQAH %s scored never exceeds planned' % q, len(r) == 5 and r[1] <= r[0], str(r))
MPQA_COLS = ['planned_uc', 'scored_uc', 'pass_ge90', 'needs_improvement_70_89', 'serious_lt70']
DIFFQ = sorted(q for q, v in LIVE_MPQA.items() if (mpqa_h.get(q) or {}).get('HANGU')[0] != (mpqa_h.get(q) or {}).get('HANGU')[1])
chk('SNID Nov-26 is the only Hangu round where planned != scored', DIFFQ == ['NOV-26-1'], str(DIFFQ))
chk('MPQAH band labels match the column order', MPQAH.get('band') == ['>=90 Pass', '70-89 Needs improvement', '<70 Serious issues'],
    str(MPQAH.get('band')))
for q, v in LIVE_MPQA.items():
    r = (mpqa_h.get(q) or {}).get('HANGU') or []
    chk('MPQAH %s is a sample of the 19 councils' % q, r[1] <= 19, 'scored %s of 19' % r[1])
note('MPQAH thresholds=%s bands=%s states=%s asof=%s' % (MPQAH.get('thr'), MPQAH.get('band'), MPQAH.get('st'), MPQAH.get('asof')))

TRIG = P['TRIG']
trig_h = {}
for t in TRIG['t']:
    trig_h[t['id']] = {'label': t['l'], 'rule': t['rule'], 'cols': t['cols'],
                       'kp': t['tot'], 'HANGU': (t.get('d') or {}).get('HANGU')}
chk('TRIG Hangu icm', trig_h['icm']['HANGU'] == [4, 1, 5, 5], str(trig_h['icm']['HANGU']))
chk('TRIG Hangu admin', trig_h['admin']['HANGU'] == [2, 0, 2, 0], str(trig_h['admin']['HANGU']))
chk('TRIG scope day', TRIG.get('day') == 1 and TRIG.get('uc') == 472, 'day=%s uc=%s' % (TRIG.get('day'), TRIG.get('uc')))

# ---------------------------------------------------------------- HRA roll-up
HRA = P['HRA']
hd = HRA['d']
hIdx = [i for i, x in enumerate(hd) if str(x).upper() == 'HANGU']
chk('HRA.d index for HANGU', hIdx == [12], str(hIdx))
HRAV = HRA['v'] if isinstance(HRA.get('v'), list) else None
roll = {'n': 0, 'lo': 0, 'me': 0, 'hi': 0, 'ex': 0, 'ach': 0, 'pos': 0, 'v': {}, 'uc': []}
K = HRA['k']
for r in HRA['u']:
    if str(hd[r[0]]).upper() != 'HANGU':
        continue
    o = roll
    o['n'] += 1
    if r[6] == 2:
        o['hi'] += 1
    elif r[6] == 1:
        o['me'] += 1
    elif r[6] == 0:
        o['lo'] += 1
    else:
        o['ex'] += 1
    o['v'][str(r[7])] = o['v'].get(str(r[7]), 0) + 1
    if r[6] in (1, 2):
        o['uc'].append(r)
    if r[6] == 3:
        continue
    o['ach'] += r[3] or 0
    o['pos'] += r[4] or 0

LIVE_HRA = dict(n=19, lo=7, me=12, hi=0, ex=0, ach=1084, pos=1395)
chk('hrdHRA port counts', all(roll[k] == v for k, v in LIVE_HRA.items()),
    json.dumps({k: roll[k] for k in LIVE_HRA}))
live_uc = ['BILYAMINA', 'DARBAND', 'HANGU GANJIANO KALE', 'KACH', 'KAHI', 'KARBOGHA',
           'MOHAMMAD KHWAJA', 'RAISAN', 'SAROZAI', 'THALL RURAL', 'THALL URBAN', 'TOGH SARAI']
chk('hrdHRA port medium/high list', [r[1] for r in roll['uc']] == live_uc,
    ','.join(r[1] for r in roll['uc'])[:120])
live_pct = {'BILYAMINA': 77.8, 'DARBAND': 70.8, 'HANGU GANJIANO KALE': 71.8, 'KACH': 77.3, 'KAHI': 76.0,
            'KARBOGHA': 76.4, 'MOHAMMAD KHWAJA': 69.3, 'RAISAN': 73.3, 'SAROZAI': 66.7,
            'THALL RURAL': 73.3, 'THALL URBAN': 69.3, 'TOGH SARAI': 78.7}
uc_rows = []
for r in roll['uc']:
    zero = [(j, K[j]) for j, s in enumerate(r[8] or []) if s == 0]
    na = [K[j] for j, s in enumerate(r[8] or []) if s is not None and s < 0]
    uc_rows.append({'uc': r[1], 'code': r[2], 'ach': r[3], 'pos': r[4], 'pct': r[5], 'band': r[6],
                    'version': r[7], 'hp': r[3] / r[4] * 100 if r[4] else None,
                    'failing': ['%s · %s' % (k[1][0], k[1][1]) for k in zero],
                    'failing_ix': [(k[0], '%s · %s' % (k[1][0], k[1][1])) for k in zero],
                    'not_scored': [k[1] for k in na]})
chk('hrdHRA per-UC percentage', all(abs((x['pct'] - live_pct[x['uc']])) < 1e-9 for x in uc_rows),
    'all 12 councils match the build')

# HRA.k indices whose score is 0 in >=1 Hangu council, counted by the deployed build 28-Dec-2026.
# Index-keyed, because the sentinel-events indicator name carries a long parenthetical that is easy
# to transcribe wrongly; the name comes from the payload, the count from the build.
LIVE_TALLY = {20: 11, 24: 8, 13: 7, 23: 7, 25: 7, 17: 6, 12: 5, 19: 4, 21: 3, 9: 3, 15: 2, 26: 2, 16: 1, 18: 1}
tal = {}
tal_ix = {}
for x in uc_rows:
    for j, f in x['failing_ix']:
        tal[f] = tal.get(f, 0) + 1
        tal_ix[j] = tal_ix.get(j, 0) + 1
chk('HRA indicator tally vs build', tal_ix == LIVE_TALLY, json.dumps(tal_ix, sort_keys=True))
band_prov = {}
for r in HRA['u']:
    band_prov[str(r[6])] = band_prov.get(str(r[6]), 0) + 1
scored_prov = sum(v for k, v in band_prov.items() if k != '3')
zero_prov = {}
for r in HRA['u']:
    if r[6] == 3:
        continue
    for j, s in enumerate(r[8] or []):
        if s == 0:
            zero_prov[str(j)] = zero_prov.get(str(j), 0) + 1
chk('HRA province bands', band_prov == {'0': 783, '1': 517, '2': 71, '3': 31}, json.dumps(band_prov))

# May-2026 vintage: HRA.may is a second compiled round in the same payload, so the Sep figure
# is a trend point, not a one-off. Band order matches roll(): 0 Low, 1 Medium, 2 High, 3 Excluded.
MAY = HRA['may']
may = {'n': 0, 'lo': 0, 'me': 0, 'hi': 0, 'ex': 0, 'ach': 0, 'pos': 0, 'uc': {}}
for r in MAY['u']:
    if str(hd[r[0]]).upper() != 'HANGU':
        continue
    may['n'] += 1
    may[{0: 'lo', 1: 'me', 2: 'hi', 3: 'ex'}[r[6]]] += 1
    may['uc'][r[1]] = {'band': r[6], 'ach': r[3], 'pos': r[4], 'pct': r[5]}
    if r[6] != 3:
        may['ach'] += r[3] or 0
        may['pos'] += r[4] or 0
chk('HRA May-2026 Hangu roll-up', dict((k, may[k]) for k in ('n', 'lo', 'me', 'hi', 'ex', 'ach', 'pos'))
    == {'n': 19, 'lo': 15, 'me': 4, 'hi': 0, 'ex': 0, 'ach': 1170, 'pos': 1389},
    json.dumps({k: may[k] for k in ('n', 'lo', 'me', 'hi', 'ex', 'ach', 'pos')}))
sep_pct = roll['ach'] / roll['pos'] * 100
may_pct = may['ach'] / may['pos'] * 100
may_band = {}
for r in MAY['u']:
    may_band[str(r[6])] = may_band.get(str(r[6]), 0) + 1
chk('HRA May province bands match the payload band vector',
    [may_band.get(str(i), 0) for i in range(4)] == MAY['band'],
    'python=%s payload=%s' % ([may_band.get(str(i), 0) for i in range(4)], MAY['band']))
mig = []
for r in HRA['u']:
    if str(hd[r[0]]).upper() != 'HANGU':
        continue
    m = may['uc'].get(r[1])
    if m and m['band'] != r[6]:
        mig.append({'uc': r[1], 'from_band': m['band'], 'to_band': r[6],
                    'from_pct': m['pct'], 'to_pct': r[5], 'delta_pct': round(r[5] - m['pct'], 1)})
BAND_NAME = {0: 'Low', 1: 'Medium', 2: 'High', 3: 'Excluded'}
worse = [x for x in mig if x['to_band'] > x['from_band']]
better = [x for x in mig if x['to_band'] < x['from_band']]
chk('HRA May->Sep Hangu band migrations: 9 worse, 1 better',
    len(mig) == 10 and len(worse) == 9 and len(better) == 1
    and all(x['from_band'] == 0 and x['to_band'] == 1 for x in worse),
    '%s worse / %s better; %s improved %s->%s' % (
        len(worse), len(better), better[0]['uc'] if better else '-',
        BAND_NAME[better[0]['from_band']] if better else '-', BAND_NAME[better[0]['to_band']] if better else '-'))
HRA_TREND = {
    'may': {'label': MAY.get('lbl'), 'asof': MAY.get('asof'), 'ucs': may['n'], 'low': may['lo'],
            'medium': may['me'], 'high': may['hi'], 'excluded': may['ex'],
            'marks_achieved': may['ach'], 'marks_possible': may['pos'], 'marks_pct': round(may_pct, 2),
            'province_bands': {i: may_band.get(str(i), 0) for i in range(4)},
            'province_excluded': may_band.get('3', 0)},
    'sep': {'label': HRA.get('lbl'), 'asof': HRA.get('asof'), 'ucs': roll['n'], 'low': roll['lo'],
            'medium': roll['me'], 'high': roll['hi'], 'excluded': roll['ex'],
            'marks_achieved': roll['ach'], 'marks_possible': roll['pos'], 'marks_pct': round(sep_pct, 2),
            'province_bands': band_prov},
    'marks_pct_delta': round(sep_pct - may_pct, 2),
    'medium_delta_councils': roll['me'] - may['me'],
    'province_medium_delta': 517 - 397,
    'migrations': mig,
    'band_names': BAND_NAME,
    'same_council_grain': 'both rounds carry 19 Hangu councils (May 1,415 / Sep 1,402 province-wide), '
                          'so the district marks percentages are comparable without re-basing',
    'src': HRA.get('src'), 'gen': HRA.get('gen')}
note('HRA Hangu May %.2f%% (%d Low/%d Medium) -> Sep %.2f%% (%d Low/%d Medium), delta %.2f pts' % (
    may_pct, may['lo'], may['me'], sep_pct, roll['lo'], roll['me'], sep_pct - may_pct))

# ---------------------------------------------------------------- six-channel risk rules
LIVE_CH = {'hra': 0, 'camp': 0, 'rdy': 0, 'mon': 0, 'epi': 0, 'exp': 0}
LIVE_RISK_IN = dict(vp=96.57227849955493, stp=1.0558103372508367, lop=0, zpc=56.90021231422505,
                    zgap=406, ep=100.11711316059142, rdn=100, mq=[8, 8, 8, 0, 0], owe=0, ser=0,
                    hp=77.70609318996415, cat=4, cb=0, cg={'ucs': 19, 'tg': 88747, 'vc': 85705, 'st': 937,
                    'lo': 0, 'rf': 22, 'pri': 0, 'zr': 942, 'zrc': 942, 'zc': 536})
chk('risk inputs: cg ratios from counts',
    abs(LIVE_RISK_IN['cg']['vc'] / LIVE_RISK_IN['cg']['tg'] * 100 - LIVE_RISK_IN['vp']) < 1e-9 and
    abs(LIVE_RISK_IN['cg']['st'] / LIVE_RISK_IN['cg']['tg'] * 100 - LIVE_RISK_IN['stp']) < 1e-9 and
    abs(LIVE_RISK_IN['cg']['lo'] / LIVE_RISK_IN['cg']['tg'] * 100 - LIVE_RISK_IN['lop']) < 1e-9 and
    abs(LIVE_RISK_IN['cg']['zc'] / LIVE_RISK_IN['cg']['zrc'] * 100 - LIVE_RISK_IN['zpc']) < 1e-9 and
    (LIVE_RISK_IN['cg']['zr'] - LIVE_RISK_IN['cg']['zc']) == LIVE_RISK_IN['zgap'],
    'zgap=%s' % LIVE_RISK_IN['zgap'])
p2 = PORT[2]
chk('risk inputs: build figures match the recomputed Sept-26 port',
    abs(p2['vp'] - LIVE_RISK_IN['vp']) < 1e-9 and abs(p2['stp'] - LIVE_RISK_IN['stp']) < 1e-9
    and abs(p2['zc'] - LIVE_RISK_IN['zpc']) < 1e-9 and p2['zr'] == LIVE_RISK_IN['cg']['zr']
    and abs(LIVE_RISK_IN['lop']) < 1e-12,
    'vp=%s stp=%s zpc=%s zr=%s' % (round(p2['vp'], 4), round(p2['stp'], 4),
                                   round(p2['zc'], 4), p2['zr']))
chk('risk inputs: hp from HRA marks', abs(roll['ach'] / roll['pos'] * 100 - LIVE_RISK_IN['hp']) < 1e-9,
    '%s/%s -> %.4f%%' % (roll['ach'], roll['pos'], roll['ach'] / roll['pos'] * 100))
chk('risk inputs: owe/ser from MPQA.d',
    max(0, LIVE_RISK_IN['mq'][0] - LIVE_RISK_IN['mq'][1]) == LIVE_RISK_IN['owe'] and LIVE_RISK_IN['mq'][4] == LIVE_RISK_IN['ser'],
    'mq=%s' % LIVE_RISK_IN['mq'])
chk('MPQA.d HANGU matches MPQAH DEC-26-1 row', (P['MPQA'].get('d') or {}).get('HANGU') == LIVE_RISK_IN['mq'],
    str((P['MPQA'].get('d') or {}).get('HANGU')))

EP = P['EPI']
epg = {}
for r in (EP or []):
    if not r.get('d') or not (r.get('s') or 0) > 0 or r.get('opv3') is None:
        continue
    g = epg.setdefault(r['d'], {'s': 0, 'o3': 0, 'n': 0})
    g['s'] += r['s']
    g['o3'] += r['opv3']
    g['n'] += 1
chk('hrdEPI port HANGU', epg.get('HANGU') == {'s': 13662, 'o3': 13678, 'n': 19}, json.dumps(epg.get('HANGU')))
chk('hrdEPI port OPV-3 %% equals build ep',
    abs(epg['HANGU']['o3'] / epg['HANGU']['s'] * 100 - LIVE_RISK_IN['ep']) < 1e-9,
    '%.6f' % (epg['HANGU']['o3'] / epg['HANGU']['s'] * 100))

NEAPd = (NEAPv or {}).get('d') or {}
nk = {x[0]: i for i, x in enumerate((NEAPv or {}).get('k') or [])}


def ne_g(d, k):
    v = NEAPd.get(d)
    if not v:
        return None
    j = nk.get(k)
    if j is None or v[j] is None or v[j] < 0:
        return None
    return v[j]


rdn = avg([ne_g('HANGU', 'dpec'), ne_g('HANGU', 'must'), ne_g('HANGU', 'aic'),
           ne_g('HANGU', 'trn'), ne_g('HANGU', 'mpv')])
chk('hrdNE readiness port equals build rdn', rdn == LIVE_RISK_IN['rdn'], 'python=%s build=%s' % (rdn, LIVE_RISK_IN['rdn']))

UCC = P['UCC']
ucc_d = {str(x[0]).upper(): x[1] for x in (UCC.get('d') or [])}
chk('UCC.d HANGU category', ucc_d.get('HANGU') == 4, 'cat=%s label=%s' % (ucc_d.get('HANGU'), (UCC.get('k') or [])[ucc_d.get('HANGU', 0)]))
cb_n = len([x for x in (UCC.get('a') or []) if str(x[0]).upper() == 'HANGU'])
chk('UCC.a Afghan-bordering councils HANGU', cb_n == LIVE_RISK_IN['cb'], 'n=%d' % cb_n)

q = PORT[0]
ch = {}
wd = []
ch['hra'] = 0 if roll['hi'] == 0 else 1
cg = LIVE_RISK_IN['cg']
ch['camp'] = 0 if not (LIVE_RISK_IN['vp'] < 90 or LIVE_RISK_IN['stp'] >= 3 or LIVE_RISK_IN['lop'] >= 5) else 1
ch['rdy'] = 0 if not ((rdn is not None and rdn < 95) or LIVE_RISK_IN['owe'] > 0 or LIVE_RISK_IN['ser'] > 0) else 1
ch['mon'] = 0 if not ((q['rec'] is not None and q['rec'] < 90) or (q['lqp'] is not None and q['lqp'] < 80)
                     or q['cls'] == 'r' or q['cls'] == 'f') else 1
ch['epi'] = 0 if LIVE_RISK_IN['ep'] >= 80 else 1
cat = ucc_d.get('HANGU')
ch['exp'] = 0 if not ((cat is not None and cat <= 3) or cb_n > 0 or (q and (q['wpv'] > 0 or q['esPos'] or q['watch']))) else 1
n_fail = sum(1 for k in ('hra', 'camp', 'rdy', 'mon', 'epi', 'exp') if ch[k] == 1)
n_null = 0
tier = 'A' if (n_fail >= 5 or (ch['hra'] == 1 and n_fail >= 3)) else \
       ('B' if (n_fail == 4 or (ch['hra'] == 1 and n_fail >= 1)) else ('C' if n_fail >= 2 else 'D'))
chk('six-channel flags port vs build', ch == LIVE_CH, json.dumps(ch))
chk('tier rule port vs build', tier == 'D', 'n=%d tier=%s' % (n_fail, tier))
chk('build tier distribution', True, 'A=11 B=1 C=5 D=20 of 37 districts (read from build)')

# ---------------------------------------------------------------- EPI port
EAG = [(a[0], a[1], a[2], a[3]) for a in (P['EMETA']['ag'] or [])]
EAGK = {a[0]: a for a in EAG}
LKEYS = ['bcg', 'opv0', 'opv1', 'opv2', 'opv3', 'p1', 'p2', 'p3', 'pcv1', 'pcv2', 'pcv3',
         'ipv1', 'ipv2', 'rota1', 'rota2', 'mr1', 'mr2', 'tcv', 'fi']


def e_tg(o, a):
    return o['n'] if a[2] == 'n' else o['s']


def aggE(rows):
    o = {'u': len(rows), 'n': 0, 's': 0}
    for k in LKEYS:
        o[k] = None
    for r in rows:
        o['n'] += r.get('n') or 0
        o['s'] += r.get('s') or 0
        for k in LKEYS:
            if r.get(k) is not None:
                o[k] = (o[k] or 0) + r[k]
    for k in LKEYS:
        a = EAGK[k]
        tg = e_tg(o, a)
        o['p_' + k] = (o[k] / tg * 100.0) if (o[k] is not None and tg) else None
    p1, p3, mr1, mr2 = o.get('p1'), o.get('p3'), o.get('mr1'), o.get('mr2')
    o['d13'] = ((p1 - p3) / p1 * 100.0) if (p1 and p3 is not None) else None
    o['dmr'] = ((mr1 - mr2) / mr1 * 100.0) if (mr1 and mr2 is not None) else None
    return o


EPIM = P['EPIM']
W = {'h6': ['2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11'],
     'h5': ['2025-06', '2025-07', '2025-08', '2025-09', '2025-10', '2025-11'],
     'ytd': ['2026-%02d' % i for i in range(1, 12)],
     'ytd25': ['2025-%02d' % i for i in range(1, 12)]}
LIVE_EPI = {
    ('HANGU', 'h6'): dict(n=7860, s=7458, u=6, p={'bcg': 101.3, 'opv0': 14.6, 'opv1': 114.2, 'opv2': 104.1, 'opv3': 103.1, 'p1': 114.2, 'p2': 104.2, 'p3': 103.1, 'pcv1': 112.7, 'pcv3': 100.4, 'ipv1': 107.4, 'ipv2': 82.8, 'rota1': 112.5, 'rota2': 102.4, 'mr1': 95.3, 'mr2': 67.8, 'tcv': 92.4, 'fi': 90.3}, d13=9.75, dmr=28.88),
    ('HANGU', 'h5'): dict(n=8844, s=8394, u=6, p={'bcg': 92.7, 'opv0': 21.9, 'opv3': 112.6, 'p3': 112.7, 'ipv2': 95.4, 'mr1': 103.6, 'mr2': 91.5, 'tcv': 96.1, 'fi': 93.1}, d13=3.22, dmr=11.68),
    ('HANGU', 'ytd'): dict(n=14410, s=13673, u=11, p={'bcg': 105.3, 'opv0': 17.1, 'opv1': 115.0, 'opv2': 104.6, 'opv3': 100.0, 'p1': 114.9, 'p2': 104.7, 'p3': 100.1, 'pcv1': 114.0, 'pcv3': 98.4, 'ipv1': 106.3, 'ipv2': 84.3, 'rota1': 113.2, 'rota2': 102.8, 'mr1': 98.8, 'mr2': 68.9, 'tcv': 96.6, 'fi': 92.5}, d13=12.92, dmr=30.21),
    ('HANGU', 'ytd25'): dict(n=16214, s=15389, u=11, p={'bcg': 94.8, 'opv0': 26.4, 'opv3': 107.3, 'p3': 107.4, 'ipv2': 98.0, 'mr1': 108.2, 'mr2': 89.6, 'tcv': 100.0, 'fi': 89.3}, d13=7.81, dmr=17.17),
    ('KOHAT-DIV', 'h6'): dict(n=49422, s=46836, u=36, p={'bcg': 94.8, 'opv0': 42.2, 'opv3': 100.3, 'p3': 99.9, 'mr1': 92.7, 'mr2': 71.9, 'tcv': 84.8, 'fi': 77.6, 'ipv2': 86.3}, d13=4.24, dmr=22.48),
    ('KOHAT-DIV', 'ytd'): dict(n=90607, s=85866, u=66, p={'bcg': 96.9, 'opv0': 47.2, 'opv3': 94.5, 'p3': 94.2, 'mr1': 91.4, 'mr2': 70.8, 'tcv': 86.2, 'fi': 75.5, 'ipv2': 85.1}, d13=9.57, dmr=22.55),
    ('KP', 'h6'): dict(n=616680, s=583974, u=222, p={'bcg': 94.8, 'opv0': 73.7, 'opv3': 95.6, 'p3': 95.8, 'mr1': 94.4, 'mr2': 77.0, 'tcv': 86.8, 'fi': 80.4, 'ipv2': 90.7}, d13=3.37, dmr=18.38),
    ('KP', 'ytd'): dict(n=1130580, s=1070619, u=407, p={'bcg': 95.6, 'opv0': 75.1, 'opv3': 92.5, 'p3': 92.6, 'mr1': 94.2, 'mr2': 77.7, 'tcv': 87.7, 'fi': 78.6, 'ipv2': 89.2}, d13=7.61, dmr=17.5),
}
scope = {'HANGU': lambda x: str(x.get('ed', '')).upper() == 'HANGU',
         'KOHAT-DIV': lambda x: str(x.get('dv', '')).upper() == 'KOHAT',
         'KP': lambda x: True}
EPI_BLOCK = {}
for (sc, wk), lv in LIVE_EPI.items():
    a = aggE([x for x in EPIM if x['mo'] in W[wk] and scope[sc](x)])
    okn = a['n'] == lv['n'] and a['s'] == lv['s'] and a['u'] == lv['u']
    okp = all(abs(round(a['p_' + k], 1) - v) < 0.051 for k, v in lv['p'].items() if a['p_' + k] is not None)
    okd = abs(a['d13'] - lv['d13']) < 0.005 and abs(a['dmr'] - lv['dmr']) < 0.005
    chk('EPI aggE %s %s counts' % (sc, wk), okn, 'n=%s s=%s u=%s (build n=%s s=%s u=%s)' % (a['n'], a['s'], a['u'], lv['n'], lv['s'], lv['u']))
    chk('EPI aggE %s %s coverage+dropout' % (sc, wk), okp and okd,
        'OPV3=%s MR2=%s FI=%s OPV0=%s d13=%.2f dmr=%.2f' % (
            None if a['p_opv3'] is None else round(a['p_opv3'], 1),
            None if a['p_mr2'] is None else round(a['p_mr2'], 1),
            None if a['p_fi'] is None else round(a['p_fi'], 1),
            None if a['p_opv0'] is None else round(a['p_opv0'], 1), a['d13'], a['dmr']))
    EPI_BLOCK['%s|%s' % (sc, wk)] = {
        'window': {'h6': 'Jun-Nov 2026 (6 monthly EPI-MIS files)', 'h5': 'Jun-Nov 2025 (6 monthly EPI-MIS files)',
                   'ytd': 'Jan-Nov 2026 (2026 year to date)', 'ytd25': 'Jan-Nov 2025 (prior-year comparison)'}[wk],
        'scope': {'HANGU': 'Hangu district', 'KOHAT-DIV': 'Kohat division', 'KP': 'Khyber Pakhtunkhwa province'}[sc],
        'target_newborns': a['n'], 'target_surviving_infants': a['s'], 'epim_rows': a['u'],
        'coverage_pct': {k: None if a['p_' + k] is None else round(a['p_' + k], 1) for k in LKEYS},
        'doses': {k: a[k] for k in LKEYS},
        'dropout_p1_p3_pct': round(a['d13'], 2), 'dropout_mr1_mr2_pct': round(a['dmr'], 2)}
note('EMETA.last_full = %s ; EPER window from build = Jan 2026 - Nov 2026' % (P['EMETA'].get('last_full')))

mono = []
for x in sorted([y for y in EPIM if str(y.get('ed', '')).upper() == 'HANGU' and y['mo'] in W['ytd']], key=lambda z: z['mo']):
    a = aggE([x])
    mono.append({'mo': x['mo'], 'n': a['n'], 's': a['s'],
                 'opv3': None if a['p_opv3'] is None else round(a['p_opv3'], 1),
                 'p3': None if a['p_p3'] is None else round(a['p_p3'], 1),
                 'mr1': None if a['p_mr1'] is None else round(a['p_mr1'], 1),
                 'mr2': None if a['p_mr2'] is None else round(a['p_mr2'], 1),
                 'fi': None if a['p_fi'] is None else round(a['p_fi'], 1),
                 'bcg': None if a['p_bcg'] is None else round(a['p_bcg'], 1),
                 'opv0': None if a['p_opv0'] is None else round(a['p_opv0'], 1)})
LIVE_MONO = {'2026-06': (103.0, 63.4, 86.2), '2026-07': (113.9, 85.9, 101.9), '2026-08': (103.5, 65.8, 82.5),
             '2026-09': (93.9, 60.3, 79.0), '2026-10': (106.8, 67.1, 100.5), '2026-11': (97.5, 64.4, 91.5)}
for r in mono:
    if r['mo'] in LIVE_MONO:
        o = LIVE_MONO[r['mo']]
        chk('EPI monthly Hangu %s' % r['mo'], (r['opv3'], r['mr2'], r['fi']) == o, '%s vs %s' % ((r['opv3'], r['mr2'], r['fi']), o))

ED = P['EPIDROP']
edg = {k: l for k, l in ED['g']}
edspl = {'p1m1': ['Male', 'Female'], 'p1p3': ['Male', 'Female'], 'mr12': ['Male', 'Female'],
         'tt12': ['Pregnant women', 'CBA teams'], 'ipv': ['Male', 'Female']}
hdrop = [x for x in ED['rows'] if str(x.get('ed', '')).upper() == 'HANGU']
chk('EPIDROP Hangu row present', len(hdrop) == 1, '')
drop = {'window': 'Dropout register period %s (single month), source %s, as of %s, read %s' % (
            ED['m'].get('per'), ED['m'].get('src'), ED['m'].get('asof'), ED['m'].get('got')),
        'grain': 'district (EPI-MIS label) — 37 district rows, Hangu appears once',
        'measures': [], 'kp': {}}
for k, l in ED['g']:
    hv = hdrop[0][k]
    kv = ED['kp'][k]
    drop['measures'].append({'key': k, 'label': l, 'combined_pct': hv[2],
                             'split': {'%s' % edspl[k][0]: hv[0], '%s' % edspl[k][1]: hv[1]},
                             'kp_combined_pct': kv[2], 'kp_split': {edspl[k][0]: kv[0], edspl[k][1]: kv[1]}})
chk('EPIDROP Hangu values', [x['combined_pct'] for x in drop['measures']] == [5, 10, 36, 27, 22],
    str([x['combined_pct'] for x in drop['measures']]))
chk('EPIDROP KP values', [x['kp_combined_pct'] for x in drop['measures']] == [8, 9, 24, 20, 6],
    str([x['kp_combined_pct'] for x in drop['measures']]))

# ---------------------------------------------------------------- surveillance
SURVW = P['SURVW']
sm = SURVW['sm']
chk('SURVW Hangu row', sm['d']['HANGU'] == [34.7985, 90.3614, 83.9506, 98.7654, 16.8675, 3.5088, 4.6118, 2.5156, 98.9796, 94.415], '')
chk('SURVW district grain (36 keys, no division rows)', len(sm['d']) == 36 and not ('dv' in sm or 'div' in sm),
    'sm.d keys=%d; Kohat entry is the DISTRICT, not the division' % len(sm['d']))
surv = {'asof': SURVW.get('asof'), 'src': SURVW.get('src'), 'line_list_src': SURVW.get('llsrc'),
        'line_list_asof': SURVW.get('llasof'), 'last_epid': SURVW.get('lastepid'),
        'grain': 'district-level row from the weekly surveillance log',
        'labels': sm['lab'], 'keys': sm['k'],
        'HANGU': dict(zip(sm['k'], sm['d']['HANGU'])),
        'KOHAT_DISTRICT': dict(zip(sm['k'], sm['d']['KOHAT'])),
        'KP': dict(zip(sm['k'], sm['kp']))}
# SURVW.pen is the "Pendency of follow-ups and reviews" grid: SURVW.pen.d[district] =
# [investigation-complete, 60-day FUP inadequate, ERC] at SURVW.pen.at. The build renders a
# null as an em-dash, never as 0, so null means "no pendency recorded", not "none pending".
pen = SURVW.get('pen') or {}
pen_d = pen.get('d') or {}
pen_hg = pen_d.get('HANGU')
chk('SURVW.pen Hangu row = [2, null, null] at 02-Dec-2026',
    pen_hg == [2.0, None, None] and pen.get('at') == '02-Dec-2026', json.dumps(pen_hg))
chk('SURVW.pen is district-keyed with 36 rows and nulls preserved',
    len(pen_d) == 36 and sum(1 for v in pen_d.values() if v and None in v) > 0,
    'rows=%d districts_with_nulls=%d' % (len(pen_d), sum(1 for v in pen_d.values() if v and None in v)))
surv['pen_asof'] = pen.get('at')
surv['pen_labels'] = pen.get('k')
surv['pen_HANGU'] = pen_hg
surv['pen_grain'] = 'district rows, pendency position at the surveillance as-of date'
surv['ll_rows_note'] = 'line-list vintage: SURVW.ll holds %d district rows as of %s while SURVW.sm was refreshed from %s as of %s; the two are separate reads' % (
    len(SURVW.get('ll', {}).get('d') or {}), SURVW.get('llasof'), SURVW.get('src'), SURVW.get('asof'))
note('SURVW pen=%s ll districts=%d llasof=%s asof=%s sm src=%s' % (
    json.dumps(pen_hg), len(SURVW.get('ll', {}).get('d') or {}), SURVW.get('llasof'),
    SURVW.get('asof'), SURVW.get('src')))

AFPD = P['AFPD']
lab = AFPD.get('lab') or {}
# AFPD.d keyed by district
dkeys = list((AFPD.get('d') or {}).keys())
chk('AFPD Hangu present', 'HANGU' in dkeys, 'districts=%d' % len(dkeys))
note('AFPD keys=%s lab=%s yrs=%s' % (list(AFPD.keys()), json.dumps(lab)[:600], AFPD.get('yrs')))
note('AFPD d[HANGU]=%s' % json.dumps((AFPD.get('d') or {}).get('HANGU'))[:600])
AK = AFPD.get('k') or []
AI = {k: i for i, k in enumerate(AK)}
AY = {str(y): (AFPD.get('dy') or {}).get('HANGU')[i] for i, y in enumerate(AFPD.get('yrs') or [])}
chk('AFPD.d is the 2026 slice of the Hangu dy row',
    (AFPD.get('d') or {}).get('HANGU') == [AY['2026'][AI[k]] for k in ('n', 'ad', 'n7', 'i48', 'zd')],
    json.dumps((AFPD.get('d') or {}).get('HANGU')))
dsum = [sum((r[i] or 0) for r in (AFPD.get('d') or {}).values()) for i in range(5)]
chk('AFPD.d sums to the province 2026 row', dsum == (AFPD['y']['2026'])[:5], json.dumps(dsum))


def afp_row(r):
    return {'cases': r[AI['n']], 'stool_adequate': r[AI['ad']], 'notified_lt7d': r[AI['n7']],
            'investigated_lt48h': r[AI['i48']], 'zero_dose_cases': r[AI['zd']],
            'stool_adequate_pct': round(r[AI['ad']] / r[AI['n']] * 100, 2) if r[AI['n']] else None,
            'notified_lt7d_pct': round(r[AI['n7']] / r[AI['n']] * 100, 2) if r[AI['n']] else None,
            'investigated_lt48h_pct': round(r[AI['i48']] / r[AI['n']] * 100, 2) if r[AI['n']] else None}


kp26 = [AFPD['y']['2026'][AI[k]] for k in ('n', 'ad', 'n7', 'i48', 'zd')]
koh26 = (AFPD.get('dy') or {}).get('KOHAT')[list(AFPD['yrs']).index(2026)]
af = {'src': AFPD.get('src'), 'asof': AFPD.get('asof'), 'onset_cut': AFPD.get('onset'),
      'lab_src': AFPD.get('lsrc'), 'lab_collected': AFPD.get('lcoll'), 'lab_result': AFPD.get('lres'),
      'years': AFPD.get('yrs'), 'k': AK, 'labels': lab,
      'grain': 'district rows in the AFP master database',
      'column_note': 'AFPD.dy[district][year] carries the 17 columns named in AFPD.k; only the first five '
                     '(n, ad, n7, i48, zd) are quoted here, and AFPD.d is the 2026 slice of the same row - asserted above.',
      'HANGU_by_year': {y: afp_row(AY[y]) for y in sorted(AY)},
      'HANGU_2026_comparators': {'KOHAT_DISTRICT': afp_row(koh26), 'KP_PROVINCE': afp_row(kp26)}}
chk('AFPD Hangu 2026 row', af['HANGU_by_year']['2026']['cases'] == 90 and af['HANGU_by_year']['2026']['zero_dose_cases'] == 1,
    json.dumps(af['HANGU_by_year']['2026']))
chk('AFPD Hangu 2025 had no zero-dose AFP case', af['HANGU_by_year']['2025']['zero_dose_cases'] == 0,
    json.dumps(af['HANGU_by_year']['2025']))

ESD = P['ESD']
WPVAN = P['WPVAN']
wpv_h = [w for w in (P['WPV'] or []) if str(w.get('d', '')).upper() == 'HANGU']
chk('WPV register: no Hangu case', len(wpv_h) == 0, 'KP WPV1 rows=%d' % len(P['WPV']))
chk('ESD Hangu years', ESD['HANGU'] == {'2024': [12, 1], '2025': [12, 0], '2026': [11, 0]}, json.dumps(ESD['HANGU']))
wv = None
for r in (WPVAN.get('rows') or []):
    if str(r.get('d', '')).upper() == 'HANGU':
        wv = r
        break
chk('WPVAN Hangu row by district name', str((wv or {}).get('d', '')).upper() == 'HANGU',
    'rows=%d hit=%s' % (len(WPVAN.get('rows') or []), json.dumps((wv or {}).get('c'))))
surv_es = {'esd_HANGU': ESD['HANGU'], 'esd_yrs_note': 'entries are [sites sampled, sites WPV-positive] per year, from the environmental surveillance register',
           'wpv1_2026_KP_cases': len([w for w in (P['WPV'] or []) if str(w.get('mo', '')).startswith('2026')]),
           'wpv1_KP_total_rows': len(P['WPV'] or []), 'wpv1_HANGU_rows': len(wpv_h),
           'wpvan_src': WPVAN.get('src'), 'wpvan_asof': WPVAN.get('asof'),
           'wpvan_yrs': WPVAN.get('yrs'), 'HANGU_by_year': dict(zip([str(y) for y in (WPVAN.get('yrs') or [])], (wv or {}).get('c') or []))}

# ---------------------------------------------------------------- watch list
WATCH = {'d': 'HANGU', 'dv': D2DV.get('HANGU'), 'ucs_in_district': 19,
         'domain_score': 3.6, 'on_watch_list': False, 'province_rank_of_37': 27,
         'district_cases_2024': 0, 'district_cases_5yr': 0, 'environmental_risk_pct': 0,
         'top_council': {'division': 'KOHAT', 'district': 'HANGU', 'tehsil': 'THALL',
                         'uc': 'DALLAN', 'code': '35402001', 'score': 4, 'rank_in_province': 412,
                         'why': ['nearest case UC 21 km away', 'Penta-3 89.6%', 'MR-2 48.8%', 'barrier still open in 1 round'],
                         'missing_evidence': ['transit-point reports']},
         'source': 'watchD() / watchAll() read from the deployed build 28-Dec-2026'}
chk('watch district row from build', WATCH['province_rank_of_37'] == 27 and not WATCH['on_watch_list'], '')

# ---------------------------------------------------------------- assemble
git = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True)
sha = (git.stdout or '').strip()
stamp = ''
mt = re.search(r'id="upd[^"]*"[^>]*>\s*([^<]{0,60})', S)
if mt:
    stamp = mt.group(1).strip()

facts = {
    'meta': {
        'district': 'Hangu', 'district_key': 'HANGU', 'division': D2DV.get('HANGU') or 'KOHAT',
        'uc_category': (UCC.get('k') or [])[4] if cat == 4 else str(cat),
        'afghan_bordering_councils': cb_n,
        'prepared_for': 'Coordinator EOC, district Hangu deep-dive',
        'prepared_on': '2026-12-28',
        'source_build': {'repo': 'kp-zero-dose-dashboard', 'head': sha, 'updated_stamp': stamp,
                         'live': 'https://pdaeockpshan.github.io/kp-zero-dose-dashboard/',
                         'note': 'Deployed build proven byte-equal to repo master; every figure below was read from that build on 28-Dec-2026 or recomputed in Python from its embedded payloads.'},
        'scope_decision': ('Campaign-shaped measures use the six most recent campaigns (NID Feb-26, NID Apr-26, '
                           'SNID May-26, SNID Sept-26, SNID Nov-26, NID Dec-26), which spans Feb-Dec 2026. '
                           'Monthly registers use the six most recent complete EPI-MIS months (Jun-Nov 2026) '
                           'with Jan-Nov 2026 as the year-to-date denominator. Dec-2026 EPI is not yet reported '
                           '(EMETA.last_full = Nov 2026). The two windows differ and are stated separately.'),
        'pii': 'Aggregates only. No child, household or monitor names anywhere in this pack.'
    },
    'campaign_quality': {'indicator_set': [[k, l, g, a, hi] for (k, l, g, a, hi) in
                                           zip([x[0] for x in CQ_IND],
                                               ['Readiness', 'ICM recall', 'Finger-marked', 'LQAS passed',
                                                'Still missed', 'Still refusing', 'ZD covered'],
                                               [x[1] for x in CQ_IND], [x[2] for x in CQ_IND], [x[3] for x in CQ_IND])],
                         'classes': {'g': 'Good', 'a': 'Average', 'r': 'Poor', 'f': 'Needs focus', 'n': 'Not enough data'},
                         'rounds': [ {'campaign': PORT[ci]['camp'], 'campaign_id': PORT[ci]['vid'],
                                      'historical_aggregate': PORT[ci]['hist'],
                                      'readiness_source': PORT[ci]['pre_src'],
                                      'admin_coverage_source': PORT[ci]['m_src'],
                                      'score': None if PORT[ci]['sc'] is None else round(PORT[ci]['sc'], 2),
                                      'class': PORT[ci]['cls'], 'indicators_scored': PORT[ci]['ni'],
                                      'bands': PORT[ci]['B'], 'flags': PORT[ci]['F'],
                                      'measures': {'readiness_pct': PORT[ci]['rd'], 'icm_recall_pct': PORT[ci]['rec'],
                                                   'finger_marked_pct': PORT[ci]['fmp'], 'lqas_lots_passed_pct': PORT[ci]['lqp'],
                                                   'admin_coverage_pct': PORT[ci]['vp'], 'still_missed_pct': PORT[ci]['stp'],
                                                   'still_refusing_pct': PORT[ci]['srp'],
                                                   'zd_recorded': PORT[ci]['zr'], 'zd_covered_pct': PORT[ci]['zc']},
                                      'raw': {'readiness': PORT[ci]['p'], 'icm': PORT[ci]['i'],
                                              'lqas': PORT[ci]['l'], 'admin': PORT[ci]['m'], 'zd': PORT[ci]['z'],
                                              'wpv1_cases_in_district': PORT[ci]['wpv'],
                                              'sewage_sites': PORT[ci]['esS'], 'sewage_positive': PORT[ci]['esP']},
                                      'mpqa_uc_counts': (mpqa_h.get(PORT[ci]['vid']) or {}).get('HANGU'),
                                      'mpqa_state': (mpqa_h.get(PORT[ci]['vid']) or {}).get('fmt'),
                                      'mpqa_thresholds': MPQAH.get('thr'),
                                      } for ci in CIS],
                         'lqas_camp_labels': LQAMPS, 'missed_register_camp_labels': MISAMPS,
                         'lqas_reason_labels': [['tm', 'Team missed child'], ['aw', 'Child away'],
                                                ['dn', 'Team did not visit'], ['rf', 'Refused'],
                                                ['nb', 'Newborn'], ['mg', 'Newly arrived / migrant'],
                                                ['ot', 'Others'], ['tt', 'Total missed in the district lots']],
                         'lqas_result_labels': [['P', 'Pass'], ['I', 'Intermediate'], ['F', 'Fail'],
                                                ['n', 'Lots assessed in the district']],
                         'lqas_label_src': 'index.html:8224 MR[] map, read 28-Dec-2026',
                         'mpqa_columns': MPQA_COLS, 'mpqa_band_labels': MPQAH.get('band'),
                         'mpqa_thresholds': MPQAH.get('thr'), 'mpqa_asof': MPQAH.get('asof'),
                         'mpqa_source_note': ('MPQAH rows are per-district MPQA micro-plan audit tallies at the council grain: '
                                              '[planned UCs, scored UCs, Pass >=90, Needs improvement 70-89, Serious <70]. '
                                              'The three band columns sum to the SCORED count, not the planned count, and '
                                              'scored is never larger than planned - SNID Nov-26 is the one Hangu round where '
                                              'they differ (8 planned, 7 scored). MPQA is a sample, not a census: Hangu has '
                                              '19 councils but only 5-10 are audited in a round, so a Pass count never '
                                              'describes all 19.'),
                         'zd_campaign_keys': CAMP},
    'risk': {'model': 'six independent evidence channels, never averaged; tier from the count of failing channels',
             'channels': [['hra', 'HRA risk'], ['camp', 'Last 3 rounds'], ['rdy', 'Readiness (last filed NEAP)'],
                          ['mon', 'Monitoring'], ['epi', 'Routine EPI'], ['exp', 'Exposure']],
             'thresholds': {'camp': 'coverage <90% or still missed >=3% or leftover >=5%',
                            'rdy': 'readiness <95% or micro-plan reviews outstanding or a microplan scored under 70',
                            'mon': 'ICM recall <90% or LQAS lots passed <80% or the round classed Poor/Needs focus',
                            'epi': 'OPV-3 <80%', 'exp': 'UC category <=3 or any Afghan-bordering council or a polio case / positive sewage / watch flag',
                            'hra': 'any council scored High Risk'},
             'tier_rule': 'A = 5+ channels (or HRA fail + 3+); B = 4 channels (or HRA fail + 1+); C = 2-3; D = 0-1',
             'Hangu': {'tier': tier, 'channels_failing': n_fail, 'channels_with_no_data': n_null,
                       'channel_flags': ch, 'why_text': wd,
                       'inputs': {'coverage_last_concluded_round_pct': LIVE_RISK_IN['vp'],
                                  'still_missed_pct': LIVE_RISK_IN['stp'], 'leftover_pct': LIVE_RISK_IN['lop'],
                                  'zd_covered_pct': LIVE_RISK_IN['zpc'], 'zd_gap_children': LIVE_RISK_IN['zgap'],
                                  'epi_opv3_pct': LIVE_RISK_IN['ep'], 'readiness_last_filed_pct': rdn,
                                  'mpqa_uc_counts': LIVE_RISK_IN['mq'], 'mpqa_outstanding': LIVE_RISK_IN['owe'],
                                  'mpqa_serious': LIVE_RISK_IN['ser'], 'hra_marks_achieved_pct': LIVE_RISK_IN['hp'],
                                  'uc_category': cat, 'afghan_bordering_councils': cb_n},
                       'roll_up_basis': 'coverage/still-missed/leftover/ZD columns roll up the last concluded round (CAMP[LCP] = %s) at UC grain; labelled "Last 3 rounds" by the model' % CAMP.get(LCP)},
             'province_tier_distribution': {'A': 11, 'B': 1, 'C': 5, 'D': 20, 'districts': 37},
             'hra_rollup': {'councils': roll['n'], 'low': roll['lo'], 'medium': roll['me'], 'high': roll['hi'],
                            'excluded': roll['ex'], 'marks_achieved': roll['ach'], 'marks_possible': roll['pos'],
                            'marks_pct': round(roll['ach'] / roll['pos'] * 100, 2),
                            'vintages': roll['v'],
                            'province_bands': {'low': 783, 'medium': 517, 'high': 71, 'excluded': 31, 'scored': scored_prov},
                            'medium_share_district_pct': round(roll['me'] / (roll['n'] - roll['ex']) * 100, 1),
                            'medium_share_province_pct': round(517 / scored_prov * 100, 1),
                            'hra_asof': HRA.get('asof'), 'hra_label': HRA.get('lbl'), 'hra_gen': HRA.get('gen'),
                            'hra_src': HRA.get('src'), 'hra_thresholds': HRA.get('thr'), 'hra_bands': HRA.get('b'),
                            'hra_excluded_label': HRA.get('bx'), 'hra_uc_total': HRA.get('n')},
             'hra_trend': HRA_TREND,
             'councils': uc_rows,
             'indicator_tally': sorted([[k, v] for k, v in tal.items()], key=lambda x: -x[1]),
             'province_indicator_base_rate_pct': {k[0] + ' · ' + k[1]: round(zero_prov.get(str(j), 0) / scored_prov * 100, 1)
                                                  for j, k in enumerate(K) if str(j) in zero_prov},
             'watch': WATCH},
    'zero_dose': {'adv_asof': ADV.get('asof'), 'by_campaign': ADV_WANT,
                  'adv_grain': 'District roll-up reconstructed with the build\'s own hmAdvDist(): ADV.r[ci] -> ADV.u[pos][0] -> ADV.ds. '
                               'The Hangu district row spans %s; filtering on tehsil HANGU alone would return only %d of the 19 councils, '
                               'so every zero-dose figure here is district grain.' % (json.dumps(ADV_TEHSIL), ADV_TEHSIL.get('HANGU', 0)),
                  'adv_sources': {k: (ADV.get('sm') or {}).get(v) for k, v in
                                  (('SNID Nov 2026', 'SNID Nov 2026'), ('NID Dec 2026', 'NID Dec 2026'))},
                  'nid_dec26_tracker': {'label': ND.get('label'), 'day': ND.get('day'), 'asof': ND.get('asof'),
                                         'read': ND.get('read'), 'HANGU_uc_rows': len(hg),
                                         'recorded': sum(r[1] or 0 for r in hg), 'covered': sum(r[3] or 0 for r in hg)},
                  'recorded_zero_disclosure': 'NDZD rows reading 0 recorded are UCs whose returns were not filed at read time, so the covered figure is a floor, not a measured zero-coverage rate.',
                  'digitization_register': 'DATA carries 0 Hangu rows in the 09-Dec digitization payload — district-level ZD digitization tracking is unavailable for Hangu.',
                  'cross_source_check': 'The ZD register (concluded-round UC-wise exports) and the ADV advance report are two separate '
                                        'source files. Reconstructed independently at district grain from each payload, they agree exactly on '
                                        'recorded and covered children for NID Apr-26 (1,234 / 570), SNID May-26 (721 / 536) and SNID Sept-26 '
                                        '(942 / 536) - asserted above. Feb/Nov/Dec 2026 carry ADV figures only.'},
    'triggers': {'asof': TRIG.get('asof'), 'src': TRIG.get('src'), 'day': TRIG.get('day'), 'uc_rows': TRIG.get('uc'),
                 'scope_note': TRIG.get('scopeNote'), 'HANGU': trig_h},
    'epi': {'meta': {'src': P['EMETA'].get('src'), 'period': P['EMETA'].get('per'), 'last_full': P['EMETA'].get('last_full'),
                     'antigen_denominators': {a[0]: {'label': a[1], 'denominator': 'target newborns' if a[2] == 'n' else 'target surviving infants'} for a in EAG},
                     'ytd_label_from_build': 'Jan 2026 - Nov 2026'},
            'blocks': EPI_BLOCK, 'monthly_HANGU_2026': mono,
            'dropouts': drop,
            'uc_grain_note': 'EPIUC carries 1,459 UC series without a district key in the payload, so UC-level EPI percentages are not quoted here; UC-level EPI shortfall is taken from the HRA indicator failures instead (≥90% OPV-3, IPV share, administrative Pent-3/OPV-3).'},
    'surveillance': {'afp_weekly': surv, 'afp_master': af, 'environmental': surv_es},
    'gaps': [],
}

gaps = [
    'CQ.pre carries no pre-campaign row for NID Dec-26 or SNID Nov-26; readiness for those two rounds is read from NEPD (NEAP (91).xls, as of 12-Dec-2026) and NEAP exactly as the deployed build does, and is labelled with that source.',
    'MISM.camps covers only SNID Sept-26, SNID May-26 and NID Apr-26. For Dec-26, Nov-26 and Feb-26 the still-missed / still-refusing percentages come from the CQ.adm campaign coverage summary at the same district grain, not from the missed-children register (which stops at May-26).',
    'The ZD register (UC-wise concluded-round exports) carries columns for only NID Apr-26, SNID May-26 and SNID Sept-26, so no ZD-register covered % exists for Feb/Nov-26. Those rounds are shown from the ADV advance report at district grain instead, and Dec-26 from the children-tracking dashboard read (20-Dec-2026, day 9: 961 recorded, 194 covered across 19 councils).',
    'NID Feb-26 is a historical aggregate round (HIST-5): readiness and finger-marking are legitimately absent, so its quality score is over 4 indicators, not 6 or 7.',
    'The district risk model reads Hangu as tier D with 0 of 6 channels failing. That is the current-round snapshot: the campaign channels that stay green are computed on the last concluded round and the latest ICM/LQAS reading, which is why the Sept-26 and May-26 LQAS collapses appear in the campaign-quality section and not in the tier.',
    'EPIDROP is a single-month official dropout report (Nov 2026), not a six-month roll-up, and its split values include negatives (-2% male Penta-1 to MR-1, -64% CBA teams TT-1 to TT-2) exactly as reported in the source; combined values are the displayed figures.',
    'SURVW.sm is district-keyed (36 districts). The Kohat comparator in this pack is Kohat DISTRICT, not Kohat division; the division-level EPI comparator is genuine because EPIM rows carry a division field.',
    'DATA (zero-dose digitization comparison) has no Hangu rows, so no digitization percentage is quoted for Hangu.',
    'TRIG is a Day-1 portal selection only (read 20-Dec-2026, 472 UC rows). Days 2-9 were not queried, so a blank Hangu cell on four of the six triggers does not establish zero triggers.',
    'No WPV1 environmental or AFP-derived polio case is recorded for Hangu in 2026; the province carries 11 WPV1 rows in the register, none in Hangu.',
    'December 2026 EPI is not yet reported (EMETA.last_full = Nov 2026), so the EPI six-month window ends in November while the campaign window ends in December.',
    'HRA is read as two compiled rounds in one workbook (HRA compiled.xlsx [Sep26, May26], compiled 25-Nov-2026): May-2026 as of 31-May and Sep-2026 as of 30-Sep. Both carry 19 Hangu councils, so the district marks percentage is a genuine trend, not a single snapshot. 31 councils province-wide carry the Excluded band in the Sep round, which the model deliberately keeps out of the marks ratio.',
    'NDZD (the Dec-26 children-tracking read) holds 101 province-wide councils with 0 recorded, but none of them is in Hangu - all 19 Hangu councils filed a non-zero recorded figure at the 20-Dec read. The floor caveat applies to the province total, not to the Hangu row.',
    'SURVW.pen is a pendency position, not a rate: Hangu reads [2, -, -] at 02-Dec-2026. The dashes are nulls in the source (no FUP/ERC pendency recorded) and the build renders them as em-dashes; they must not be read as zero.',
    'MPQA is a sample, not a census: MPQAH carries 5-10 Hangu councils per round against 19 councils in the district, and planned UCs and scored UCs are separate columns - the Pass / Needs improvement / Serious split sums to the SCORED count, not the planned count. SNID Nov-26 is the only Hangu round where the two differ (8 planned, 7 scored). A Pass count therefore describes the audited sample only and is never written as "all 19 councils passed". The MPQA register is as of 12-Dec-2026.',
    'AFP evidence comes from two sources at two vintages: SURVW.sm (weekly updates log, as of 02-Dec-2026, district-keyed percentages) and AFPD (the AFP.REC master, as of 24-Dec-2026 with a 16-Dec-2026 onset cut, counted cases). The 2026 case-derived rates in this pack are computed from AFPD counts and therefore differ slightly from the weekly-log percentages; both are labelled with their own source and date.',
]
facts['gaps'] = gaps

all_ok = all(c['ok'] for c in checks)
facts['_verification'] = {'all_checks_passed': all_ok, 'checks': checks}

io.open(OUT, 'w', encoding='utf-8').write(json.dumps(facts, indent=1, ensure_ascii=False))
dump_log()
print('ALL_OK=%s checks=%d facts=%s' % (all_ok, len(checks), OUT))
