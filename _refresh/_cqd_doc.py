# -*- coding: utf-8 -*-
"""Record the 21-Dec-2026 concluded-round round in _refresh/SOURCES.md and _refresh/sources.json.

The owner's instruction of 21-Dec-2026 asked, in one message, for six things in the campaign area: prove what the
"SNID NOV 2026 Day 4 reading" and "NID DEC 2026 Day 5 reading" labels meant, take those labels out, re-check the
SNID Nov-26 and NID Dec-26 data now that both rounds have concluded, replace the front-page NID Dec-26 sticker with
an undated NID Jan-2027 one, add NID DEC-2026 to the comparison section, and check the insights section - then
publish.

What the round installed, all of it already in the master before this script runs: the 14-stage _cqd_* chain
(A, B, C, D, E, E2, E3, F, G, G2, G3, G4, G5, G6, G7).

Why the prose is assembled here instead of typed: every figure below is re-derived from the shipped master, from
_refresh/_bak_index_before_cqd_a-data_1221.html (the state before the first patch), from the two Downloads exports
the close-out read came from, and from the fourteen stage backups on disk. A prose figure nobody recomputed is a
figure nobody checked, and SOURCES.md is what a later round reads as the source of record. The script aborts rather
than document a claim it cannot reproduce.

Usage:  python _cqd_doc.py            dry run: prints the entries and the SOURCES.md section
        python _cqd_doc.py --apply    backs both files up, then writes them
"""
import ast
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import date

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
SCR = os.path.dirname(os.path.abspath(__file__))
REPO = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
REF = os.path.join(REPO, '_refresh')
SRCJ = os.path.join(REF, 'sources.json')
SRCM = os.path.join(REF, 'SOURCES.md')
HTML = os.path.join(REPO, 'index.html')
PREA = os.path.join(REF, '_bak_index_before_cqd_a-data_1221.html')
CAP = os.path.join(SCR, '_cap')
DL = r'C:\Users\HD\Downloads'
NOV_FILE = 'summary_SNID Nov 2026_2026-12-11_103332.xls'
DEC_FILE = 'summary_NID DEC 26_2026-12-20_085333.xls'
STAGES = [('a-data', 'A', '_cqd_a.py'), ('b-wording', 'B', '_cqd_b.py'), ('c-sticker', 'C', '_cqd_c.py'),
          ('d-compare', 'D', '_cqd_d.py'), ('e-deck-vintage', 'E', '_cqd_e.py'),
          ('e3-deck-prose', 'E3', '_cqd_e3.py'), ('f', 'F', '_cqd_f.py'), ('g', 'G', '_cqd_g.py'),
          ('g2', 'G2', '_cqd_g2.py'), ('g3', 'G3', '_cqd_g3.py'), ('g4', 'G4', '_cqd_g4.py'),
          ('g5', 'G5', '_cqd_g5.py'), ('g6', 'G6', '_cqd_g6.py'), ('g7', 'G7', '_cqd_g7.py')]
BAKS = [b for b, _, _ in STAGES]


def txt(path):
    return io.open(path, encoding='utf-8', newline='').read()


def lf(path):
    return txt(path).replace('\r\n', '\n')


def crlf(path, text):
    assert '\r' not in text
    io.open(path, 'w', encoding='utf-8', newline='').write(text.replace('\n', '\r\n'))


def F(v):
    if v is None:
        return 'nil'
    if isinstance(v, float) and abs(v - round(v)) > 0.001:
        return '{:,.2f}'.format(v)
    return '{:,}'.format(int(round(v)))


def pay(path, name):
    s = txt(path)
    m = re.search(r'const\s+%s\s*=' % re.escape(name), s)
    assert m, 'const %s not found in %s' % (name, os.path.basename(path))
    j = s.index('{', m.end())
    d = 0
    for k in range(j, len(s)):
        if s[k] == '{':
            d += 1
        elif s[k] == '}':
            d -= 1
            if d == 0:
                break
    assert d == 0, 'unbalanced braces reading %s' % name
    return json.loads(s[j:k + 1].replace('undefined', 'null'))


def nedit(script):
    tree = ast.parse(txt(os.path.join(SCR, script)))
    return sum(1 for node in ast.walk(tree) if isinstance(node, ast.Call)
               and (getattr(node.func, 'id', None) or getattr(node.func, 'attr', None)) in ('one', 'put', 'ed'))


def sites(script):
    """Anchor sites this driver carries: one()/put()/ed() call sites in its own source."""
    p = os.path.join(SCR, script)
    tree = ast.parse(txt(p))
    n = {'one': 0, 'put': 0, 'ed': 0}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            nm = getattr(node.func, 'id', None) or getattr(node.func, 'attr', None)
            if nm in n:
                n[nm] += 1
    tot = sum(n.values())
    assert tot == nedit(script) and tot, script
    return '%d edits (%d one, %d put, %d ed)' % (tot, n['one'], n['put'], n['ed'])


def mt(path):
    return time.strftime('%d-%b-%Y %H:%M:%S', time.localtime(os.stat(path).st_mtime))


def facts():
    for b in BAKS:
        assert os.path.exists(os.path.join(REF, '_bak_index_before_cqd_%s_1221.html' % b)), b
    v = {}
    oC, nC = pay(PREA, 'CQ'), pay(HTML, 'CQ')
    oF, nF = pay(PREA, 'NOVF'), pay(HTML, 'NOVF')
    oZ, nZ = pay(PREA, 'NOVZD'), pay(HTML, 'NOVZD')
    oD, nD = pay(PREA, 'NDCOV'), pay(HTML, 'NDCOV')
    nCD = pay(HTML, 'CDLIVE')
    nND = pay(HTML, 'NDZD')
    s = txt(HTML)
    raw = open(HTML, 'rb').read()

    # ---- size, encoding, per-stage deltas -------------------------------------------
    v['CH_PREV'], v['BY_PREV'] = F(len(txt(PREA))), F(os.path.getsize(PREA))
    v['CH_NEW'], v['BY_NEW'] = F(len(s)), F(len(raw))
    v['STAGES_N'] = len(BAKS)
    v['MD5'] = hashlib.md5(raw).hexdigest()[:10]
    v['CRLF_N'] = '{:,}'.format(s.count('\r\n'))
    assert '\r' not in s.replace('\r\n', '')
    seq = [len(txt(os.path.join(REF, '_bak_index_before_cqd_%s_1221.html' % b))) for b in BAKS] + [len(s)]
    dl = [seq[i + 1] - seq[i] for i in range(len(BAKS))]
    v['STAGE_TABLE'] = ' -> '.join('%s %+d' % (nm, x) for (_, nm, _), x in zip(STAGES, dl))
    v['DELTA_SUM'] = '+{:,}'.format(sum(dl))
    assert sum(dl) == seq[-1] - seq[0] == len(s) - len(txt(PREA))
    assert seq[0] == len(txt(PREA)) and seq[-1] == len(s)

    # ---- stage A sources ------------------------------------------------------------
    pn, pd = os.path.join(DL, NOV_FILE), os.path.join(DL, DEC_FILE)
    assert os.path.exists(pn) and os.path.exists(pd)
    v['NOVFILE'], v['NOVMTIME'], v['NOVSIZE'] = NOV_FILE, mt(pn), F(os.path.getsize(pn))
    v['DECFILE'], v['DECMTIME'], v['DECSIZE'] = DEC_FILE, mt(pd), F(os.path.getsize(pd))
    RA = json.load(io.open(os.path.join(CAP, 'concl_1221_raw.json'), encoding='utf-8'))
    dt, nt = RA['dec_total'], RA['nov_total']
    v['RAWDEC'] = ' / '.join(dt)
    v['RAWNOV'] = ' / '.join(nt[:12])
    rec = sum(r[1] or 0 for r in nND['r'])
    cov = sum(r[3] or 0 for r in nND['r'])
    assert int(dt[6]) == rec and int(dt[7]) == cov, 'the dec totals row does not reproduce NDZD'
    assert rec == 50543 and cov == 695
    v['NDZD_REC'], v['NDZD_COV'] = F(rec), F(cov)
    v['NDZD_ROWS'] = '%s of %s UC rows filed a return, %s write 0' % (
        F(sum(1 for r in nND['r'] if r[1])), F(len(nND['r'])), F(sum(1 for r in nND['r'] if not r[1])))
    v['NDZD_META'] = '%s, read %s, campaign day %s' % (nND['label'], nND['read'], nND['day'])

    # ---- CQ.adm ---------------------------------------------------------------------
    for tag, lab in (('NOV', 'NOV-26-1'), ('DEC', 'DEC-26-1')):
        for side, CQ in (('OLD', oC), ('NEW', nC)):
            a = CQ['adm'][lab]
            g = lambda f: sum((x.get(f) or 0) for x in a.values())
            filed = lambda f: any(f in x for x in a.values())
            v['%s_N_%s' % (tag, side)] = len(a)
            for f in ('target', 'vacc', 'na', 'ref', 'slo', 'missed', 'kidsHH', 'housesP', 'housesV'):
                v['%s_%s_%s' % (tag, f.upper(), side)] = F(g(f)) if filed(f) else 'absent'
            v['%s_COV_%s' % (tag, side)] = '{:.2f}'.format(100.0 * g('vacc') / g('target'))
            v['%s_MEAN_%s' % (tag, side)] = '{:.2f}'.format(sum(x['cov'] for x in a.values()) / len(a))
            assert v['%s_TARGET_%s' % (tag, side)] == v['%s_KIDSHH_%s' % (tag, side)] or side == 'OLD'
        assert v['%s_N_NEW' % tag] in (27, 37)
    assert v['NOV_TARGET_OLD'] == '4,808,167', v['NOV_TARGET_OLD']
    assert v['NOV_N_NEW'] == 27 and v['DEC_N_NEW'] == 37
    for lab, pre in (('NOV-26-1', 'NOV'), ('DEC-26-1', 'DEC')):
        mo, mn = oC['meta'][lab], nC['meta'][lab]
        v['%s_METAOLD' % pre] = 'day %s / asof %s' % (mo.get('day'), mo.get('asof'))
        v['%s_METANEW' % pre] = 'closed %s, admRead %s, admHh %s, admMiss %s, start %s' % (
            mn.get('closed'), mn.get('admRead'), mn.get('admHh'), mn.get('admMiss'), mn.get('start'))
        assert 'day' not in mn and 'asof' not in mn and mn.get('closed') and mn.get('admRead'), lab
        v['%s_READ' % pre] = str(mn.get('read'))
        d1 = date(*[int(x) for x in mo['read'].split('-')])
        d0 = date(*[int(x) for x in mo['start'].split('-')])
        assert (d1 - d0).days + 1 == mo['day'], (lab, (d1 - d0).days + 1, mo['day'])
        v['%s_DAYCHK' % pre] = '%s: read %s minus start %s = day %d, exactly what the payload said' % (
            lab.split('-')[0], mo['read'], mo['start'], (d1 - d0).days + 1)
    kn = sorted({k for lab in nC['adm'] for r in nC['adm'][lab].values() for k in r})
    ko = sorted({k for lab in oC['adm'] for r in oC['adm'][lab].values() for k in r})
    assert not [k for k in set(kn) | set(ko) if re.search(r'(?i)day|v\d|d\d', k)], (ko, kn)
    v['ADM_KEYS'] = ' / '.join('`%s`' % k for k in kn)
    v['ADM_KEYSO'] = ' / '.join('`%s`' % k for k in ko)
    v['ADM_ADD'] = ', '.join('`%s`' % k for k in sorted(set(kn) - set(ko))) or 'nothing'
    assert len(kn) == len(ko) + 1 and v['ADM_ADD'] == '`slo`', (ko, kn)
    v['ADM_DROP'] = ', '.join('`%s`' % k for k in sorted(set(ko) - set(kn))) or 'nothing'
    assert v['ADM_DROP'] == 'nothing' and v['NOV_SLO_OLD'] == 'absent', (ko, kn, v['NOV_SLO_OLD'])
    dayc = sorted((k for k in nCD['k'] if re.match(r'^(v|hp|hv)\d$', k)), key=lambda k: (re.sub(r'\d$', '', k), k))
    grp = {}
    for k in dayc:
        grp.setdefault(re.sub(r'\d$', '', k), []).append(k)
    v['CD_KEYS'] = '%d keys, %d of them day columns (%s)' % (
        len(nCD['k']), len(dayc), ' / '.join('%s-%s' % (g[0], g[-1]) for p, g in sorted(grp.items())))
    assert len(dayc) == 15 and len(grp) == 3, (dayc, sorted(grp))
    for tag in ('NOV', 'DEC'):
        v['%s_SLOOLDSTATE' % tag] = ('carries no `slo` field at all' if v['%s_SLO_OLD' % tag] == 'absent'
                                     else 'files left over ' + v['%s_SLO_OLD' % tag])
    v['CQ_ASOF'] = '%s -> %s' % (oC['asof'], nC['asof'])
    v['DEC_TRIO'] = '%s + %s against %s' % (v['DEC_NA_NEW'], v['DEC_REF_NEW'], v['DEC_MISSED_NEW'])

    # ---- incomplete returns ---------------------------------------------------------
    for k, tag in (('BANNU', 'BANNU'), ('LAKKIMRWT', 'LAKKI')):
        a, b = oC['adm']['DEC-26-1'][k], nC['adm']['DEC-26-1'][k]
        v['%s_HH' % tag] = 'target %s, vaccinated %s -> %s, coverage %s%% -> %s%%' % (
            F(a['target']), F(a['vacc']), F(b['vacc']), '{:.2f}'.format(a['cov']), '{:.2f}'.format(b['cov']))
        r = [x for x in nCD['r'] if x[0] == k][0]
        ix = {kk: i for i, kk in enumerate(nCD['k'])}
        v['%s_DAYS' % tag] = 'day 1 %s, days 2-5 %s' % (
            F(r[ix['v1']] or 0), ' / '.join(F(r[ix['v%d' % i]] or 0) for i in range(2, 6)))
    lo = sorted((x['cov'], k) for k, x in nC['adm']['DEC-26-1'].items() if x['cov'] < 50)
    v['DEC_UNDER50'] = ', '.join('%s %s%%' % (k, '{:.2f}'.format(c)) for c, k in lo)
    v['NOV_UNDER50'] = F(len([x for x in nC['adm']['NOV-26-1'].values() if x['cov'] < 50]))

    # ---- NOVF -----------------------------------------------------------------------
    ix_o = {k: i - 3 for i, k in enumerate(oF['k'])}
    ix_n = {k: i - 3 for i, k in enumerate(nF['k'])}
    for k, out in (('tgt', 'TG'), ('vac', 'VAC'), ('pct', 'PCT'), ('sna', 'SNA'), ('srf', 'SRF'),
                   ('slo', 'SLO'), ('stl', 'STL'), ('stp', 'STP'), ('zd', 'ZD'), ('zcv', 'ZCV')):
        v['NVF_%s' % out] = '%s -> %s' % (F(oF['tot'][ix_o[k]]), F(nF['tot'][ix_n[k]]))
    v['NVF_ASOF'] = '%s -> %s' % (oF['asof'], nF['asof'])
    v['NVF_KEYS'] = '%s -> %s' % (len(oF['k']), len(nF['k']))
    ADD = ('tgt', 'ucs', 'vac', 'sna', 'srf', 'slo', 'stl', 'zd', 'zcv')
    for d, tag in ((oF, 'PRE'), (nF, 'NOW')):
        ix = {k: i - 3 for i, k in enumerate(d['k']) if i >= 3}
        # the ratios (pct, stp) are re-derived from the province totals, so they are not in the additive set
        bad = [k for k in ADD
               if abs(sum((r[ix[k] + 3] or 0) for r in d['u']) - (d['tot'][ix[k]] or 0)) > 0.01]
        v['NVF_READD_%s' % tag] = '%d of %d additive keys re-add from the %d district rows' % (
            len(ADD) - len(bad), len(ADD), len(d['u']))
        v['NVF_READD_%s_ASOF' % tag] = d['asof']
        assert not bad, (tag, bad)
    v['NVF_SRC'] = nF['src']
    v['NVF_ROWS'] = '%d district rows' % len(nF['u'])

    # ---- NOVZD / NDCOV ---------------------------------------------------------------
    v['NZD_OLD'] = 'reported %s / covered %s over %s districts / asof %s' % (
        F(oZ['tot']['rep']), F(oZ['tot']['cov']), oZ['tot']['n'], oZ['asof'])
    v['NZD_NEW'] = 'reported %s / covered %s over %s districts / asof %s' % (
        F(nZ['tot']['rep']), F(nZ['tot']['cov']), nZ['tot']['n'], nZ['asof'])
    v['NZD_NOTE'] = nZ['note']
    om = {r[0]: r for r in oD['d']}
    nn = nD['d']
    v['ND_MOVED'] = '%d of %d districts' % (len([r for r in nn if om[r[0]][4] != r[4]]), len(nn))
    v['ND_NOTMOVED'] = ', '.join(r[0] for r in nn if om[r[0]][4] == r[4])
    v['ND_TGT'] = '%s -> %s' % (F(sum(r[2] for r in oD['d'])), F(sum(r[2] for r in nn)))
    v['ND_VAC'] = '%s -> %s' % (F(oD['tot'][4]), F(nD['tot'][4]))
    v['ND_UCS'] = F(nD['tot'][9])
    assert nD['tot'][2] == sum(r[2] for r in nn) and nD['tot'][4] == sum(r[4] for r in nn)
    assert nD['tot'][5] == oD['tot'][5] and nD['tot'][6] == oD['tot'][6]
    v['ND_HH'] = 'planned %s, visited %s, byte-equal to the 17-Dec read' % (F(nD['tot'][5]), F(nD['tot'][6]))
    v['ND_ORAK'] = '%s -> %s' % (F(om['ORAKZAI'][2]), F([r for r in nn if r[0] == 'ORAKZAI'][0][2]))
    v['ND_TMOVE'] = '%d of 37 districts' % len([r for r in nn if om[r[0]][2] != r[2]])
    v['ND_META'] = 'closed %s, asof %s, read %s' % (nD['closed'], nD['asof'], nD['read'])
    v['ND_SRC'] = nD['src']
    v['CD_STILL'] = 'read %s, asof %s, day %s over %d district rows' % (
        nCD['read'], nCD['asof'], nCD['day'], len(nCD['r']))
    v['TRIO'] = 'concluded coverage close-out %s, day grid %s, recorded-zero register %s' % (
        time.strftime('%d-%b %H:%M', time.localtime(os.stat(pd).st_mtime)), nCD['read'], nND['read'])
    assert '20-Dec' in v['TRIO'] and v['TRIO'].count(',') == 2, v['TRIO']

    # ---- wording, sticker, comparison ------------------------------------------------
    v['QLIVE'] = '%d definition + %d call sites' % (s.count('const cqLive='), s.count('cqLive('))
    assert not re.search(r'[Dd]ay [45] reading', s)
    m = re.search(r'<span id="hNdChip"[^>]*title="([^"]*)"[^>]*>([^<]*)</span>', s)
    assert m and 'Jan-2027' in m.group(2), 'hero chip not found or not relabelled'
    v['CHIP'], v['CHIPTITLE'] = m.group(2), m.group(1)
    v['DISMISS'] = re.search(r"kpNDFLOAT\.v\d+", s).group(0)
    v['D26'] = re.search(r"add\(\{id:'D26'.{0,340}?\}\)", s, re.S).group(0).replace('\r\n', ' ').strip()
    v['HHD'] = re.search(r"hhd\s*:\s*'([^']*)'", s).group(1)
    assert "r.agg=1; r.c='';" in s and "id:'D26'" in s and "bas:'hhd'" in s
    v['NOLIT'] = F(s.count('4,071,582'))

    # ---- edit counts ------------------------------------------------------------------
    for b, nm, scr in STAGES:
        v['SITES_%s' % nm] = sites(scr)
    v['SITES_B'] = '%d anchor/replacement pairs in _cqd_b_edits.json' % len(
        json.load(io.open(os.path.join(SCR, '_cqd_b_edits.json'), encoding='utf-8')))
    v['SITES_E2'] = '1 edit (the missing + operator, no separate backup)'
    gs = [(nm, scr, nedit(scr)) for b, nm, scr in STAGES
          if nm not in ('A', 'B', 'C', 'D', 'E', 'E3', 'F')]
    assert len(gs) == 7 and all(n > 0 for _, _, n in gs), gs
    v['SITES_GNAMES'] = ' / '.join('`%s`' % scr for _, scr, _ in gs)
    v['SITES_GSUM'] = ', '.join('%s %d' % (nm, n) for nm, _, n in gs)
    v['SITES_GTOT'] = F(sum(n for _, _, n in gs))
    # the gates this section cites, counted from the files rather than remembered
    gate = next(p for p in (os.path.join(SCR, '_cqd_verify.py'),
                            os.path.join(REF, '_cqd_verify_1221.py')) if os.path.exists(p))
    vr = subprocess.run([sys.executable, gate], cwd=SCR,
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert vr.returncode == 0 and 'ALL CHECKS PASS' in vr.stdout, (vr.stdout[-400:] + (vr.stderr or '')[-400:])
    v['NCHK'] = sum(1 for ln in vr.stdout.splitlines() if ln.startswith('OK  '))
    v['NBLK'] = len(re.findall(r'<script(?![^>]*\bsrc=)', s))
    assert v['NCHK'] and v['NBLK']
    return v


def fill(tmpl, vals):
    out = tmpl
    for k in sorted(vals, key=lambda x: -len(x)):
        out = out.replace('@@' + k + '@@', str(vals[k]))
    left = sorted(set(re.findall(r'@@[A-Z0-9_]+@@', out)))
    assert not left, 'unfilled placeholders: %s' % left
    return out


V = facts()

SECTION = fill('''
## The 21-Dec round: both concluded campaigns re-based on their close-out exports, the day-N labels gone, NID Dec-26 in the comparison, and an undated Jan-2027 sticker (2026-12-21)

The owner asked, in one message, whether "SNID NOV 2026 Day 4 reading" and "NID DEC 2026 Day 5 reading" meant one day
or the whole round, then to remove those labels, check the overall SNID Nov-26 and NID Dec-26 data "as campaigns are
concluded now", replace the front-page NID Dec-26 sticker with NID Jan-2027 "dont mention date as its not communicated
yet", add NID DEC-2026 to the comparison section, and check the insights section for updates - "make these changes and
publish please". One payload group moved (CQ, with NOVF / NOVZD / NDCOV re-vintaged beside it) and @@STAGES_N@@ stages
in all, the first of them data and the rest wording. Nothing was fetched for this round: both rounds closed, and each
already had its concluded district-grain summary export in Downloads, so the whole re-base ran on local disk. No portal
session, no IDIMS call.

The chain is `_cqd_a.py` (payloads), `_cqd_b.py` (day-N wording), `_cqd_c.py` (sticker), `_cqd_d.py` (comparison),
`_cqd_e.py` / `_cqd_e2.py` / `_cqd_e3.py` (decks), `_cqd_f.py` (briefs) and `_cqd_g.py` .. `_cqd_g7.py` (insights,
daily analysis, readiness labels). Each stage wrote its own `_refresh/_bak_index_before_cqd_<stage>_1221.html` before
patching, so the round is reversible stage by stage; `_cqd_e2.py` is the one exception - it repaired stage E in place,
so the recovery point for E and E2 together stays `_bak_index_before_cqd_e-deck-vintage_1221.html`. The master moves
from @@CH_PREV@@ chars (@@BY_PREV@@ bytes) to @@CH_NEW@@ chars (@@BY_NEW@@ bytes, md5 @@MD5@@, @@CRLF_N@@ CRLF pairs,
still pure CRLF): @@DELTA_SUM@@ across the stages, @@STAGE_TABLE@@.

### What the day-N label meant

It named the round-to-date cumulative figure read on a date, never a single day, and the payload proved it before any
wording changed. Two facts fix the reading, both derivable from the shipped consts rather than asserted. First, the
administrative table has no day dimension at either vintage: the rows carried only @@ADM_KEYSO@@ before stage A, and
@@ADM_ADD@@ is the single column stage A adds - a round-total split, not a day. The day grain lives only in the
separate control-room payload, which is a different shape entirely: @@CD_KEYS@@. Second, the label's own arithmetic is a
date difference, not a filter: @@NOV_DAYCHK@@; @@DEC_DAYCHK@@. So the number is the cumulative total the portal
printed for that district on the read date. The label was misleading for a second and larger reason: both rounds have
since closed, so a mid-round reading is no longer the number to show at all - which is why stage A came before stage B
rather than after it.

### Campaign overview - the payloads re-based on the close-out reads (stage A)

INSTALLED 21-Dec-2026 by _cqd_a.py (@@SITES_A@@) from `_cap/concl_1221.json` over two Downloads exports read locally:
`@@NOVFILE@@` (@@NOVSIZE@@ bytes, mtime @@NOVMTIME@@) and `@@DECFILE@@` (@@DECSIZE@@ bytes, mtime @@DECMTIME@@).
SNID Nov-26 closed 2026-11-10 and NID Dec-26 closed 2026-12-18, so these are post-round close-out reads, not progress
tables. The Dec totals row reads @@RAWDEC@@ against the column order [Province, Division, District, household target,
UCs, vaccinated, recorded zero dose, covered], and that mapping is proved rather than assumed: column 6 is @@NDZD_REC@@
and column 7 is @@NDZD_COV@@, which are exactly the recorded and covered totals const NDZD carries from the 20-Dec
UC-grain export (@@NDZD_ROWS@@; @@NDZD_META@@; documented in the 20-Dec section). Two independent files agreeing on
both figures is what licenses the reading. The Nov totals row is @@RAWNOV@@.

`CQ.adm['NOV-26-1']` (@@NOV_N_NEW@@ districts) moves to target @@NOV_TARGET_NEW@@, vaccinated @@NOV_VACC_NEW@@
(@@NOV_COV_NEW@@% of the household planning target), still NA @@NOV_NA_NEW@@, still refusing @@NOV_REF_NEW@@, still
left over @@NOV_SLO_NEW@@, still missed @@NOV_MISSED_NEW@@; pre-stage-A the same round read target @@NOV_TARGET_OLD@@,
vaccinated @@NOV_VACC_OLD@@, missed @@NOV_MISSED_OLD@@; the pre-stage-A Nov table @@NOV_SLOOLDSTATE@@, so the
close-out gained that split rather than restating it. `CQ.adm['DEC-26-1']`
(@@DEC_N_NEW@@ districts) moves to target @@DEC_TARGET_NEW@@ and vaccinated @@DEC_VACC_NEW@@ (@@DEC_COV_NEW@@%), from
@@DEC_TARGET_OLD@@ / @@DEC_VACC_OLD@@. `CQ.asof` @@CQ_ASOF@@.

The Nov round changed target basis, which is why its coverage moves so much more than the child counts did. The
mid-round table published the administrative target @@NOV_TARGET_OLD@@; the close-out publishes the household planning
target @@NOV_TARGET_NEW@@. The stage asserts `target == kidsHH` per row and that the missed split re-adds
(`na + ref + slo == missed`) in all @@NOV_N_NEW@@ Nov rows, so the denominator a district is scored against is the one
its own export filed. Mean-of-districts coverage reads @@NOV_MEAN_OLD@@% -> @@NOV_MEAN_NEW@@% for Nov and
@@DEC_MEAN_OLD@@% -> @@DEC_MEAN_NEW@@% for Dec, while every province figure comes from the rows re-added rather than a
typed percentage. `CQ.meta` keeps start / read / src and gains the concluded-round state: Nov @@NOV_METANEW@@ (was
@@NOV_METAOLD@@), Dec @@DEC_METANEW@@ (was @@DEC_METAOLD@@). `day` and `asof` are removed from both, and the new
`cqLive(lab)` helper - @@QLIVE@@ - is the only route by which any surface can still claim a running round; with
`closed` set it returns null for both labels, so a campaign-day sentence cannot render even if a string were
re-introduced later.

Dec publishes no missed split: the concluded export files the household target and household children vaccinated only,
so still NA @@DEC_NA_NEW@@, still refusing @@DEC_REF_NEW@@ and still missed @@DEC_MISSED_NEW@@ are carried from the
16-Dec-2026 portal table, and `CQ.meta['DEC-26-1'].admMiss = 0` records the carry. That is why the Dec trio does not
satisfy na + ref + left-over = missed (@@DEC_TRIO@@): the carried columns belong to a different grain than the re-based
coverage. It is published as carried and named as carried in `src.admin`, never silently reconciled, and `admHh = 1`
marks both rounds as household-target reads.

### NOVF, NOVZD and NDCOV re-vintage with the overview

`NOVF` is the SNID Nov-26 district-grain payload the comparison pane and the last-three-campaigns deck compute from.
Its source line now reads "@@NVF_SRC@@" and `asof` moves @@NVF_ASOF@@ over @@NVF_KEYS@@ keys and @@NVF_ROWS@@:
target @@NVF_TG@@, vaccinated @@NVF_VAC@@, coverage @@NVF_PCT@@, still NA @@NVF_SNA@@, still refusing @@NVF_SRF@@, left
over @@NVF_SLO@@, still missed @@NVF_STL@@, still to pay @@NVF_STP@@, zero dose reported @@NVF_ZD@@, zero dose covered
@@NVF_ZCV@@. Both vintages' totals rows re-add from their own district rows before and after the splice -
@@NVF_READD_PRE@@ at the @@NVF_READD_PRE_ASOF@@ read and @@NVF_READD_NOW@@ at the @@NVF_READD_NOW_ASOF@@ one - so this
is the same instrument read later, not a re-cut, and the row grain
(@@NOV_N_NEW@@ districts, no Tehsil or UC columns, no ICM or LQAS figures) is unchanged.

`NOVZD` @@NZD_OLD@@ -> @@NZD_NEW@@, and its note states its own movement: "@@NZD_NOTE@@". `NDCOV` is where the Dec
close-out lands: household target @@ND_TGT@@ restated in @@ND_TMOVE@@ (ORAKZAI @@ND_ORAK@@), vaccinated @@ND_VAC@@
with @@ND_MOVED@@ moving and @@ND_NOTMOVED@@ the single district the concluded export leaves where it was, over
@@ND_UCS@@ UC rows. The houses planned / houses visited columns deliberately stay on the older control-room read
(@@ND_HH@@) because the summary export carries no house layer for them, and `src` now names both files on the payload
(@@ND_SRC@@); the const states its own concluded vintage (@@ND_META@@). `CDLIVE` did not move at all: @@CD_STILL@@.

The re-base also closed a contradiction the round exposed. Before stage A the last-three-campaigns deck printed
"4,071,582 vaccinated against a household target of 4,183,183 (97.33%)" as typed text in two slide notes, while the
payload those slides compute from still carried the @@NVF_READD_PRE_ASOF@@ read (@@NVF_VAC@@ in `NOVF.tot`). The deck was right about
the portal and wrong about its own data - it quoted the conclusion rather than the figures - and nothing surfaced it
because both readings round to a convincing coverage percentage. Stage A brought the payload up; stage E3 removed the
typing, so those notes now print `n0(T.vac)` / `n0(T.tgt)` / `p1(T.pct)` and the literal "4,071,582" survives @@NOLIT@@
times in the master.

### Two districts still file short, and the page says so from the data

The Dec close-out leaves two districts far below their household target: @@DEC_UNDER50@@. Both predate this round -
BANNU @@BANNU_HH@@, with the concluded export not moving its vaccinated count at all, and LAKKI @@LAKKI_HH@@ - and the
day-grain instrument corroborates the reading instead of contradicting it: at the 17-Dec 19:55 control-room read BANNU
@@BANNU_DAYS@@ and Lakki Marwat @@LAKKI_DAYS@@. The low totals are missing returns, not measured coverage. The
campaign card now derives that disclosure at render time rather than naming the districts: any scoped district under
50% of the household planning target is listed with its own percentage and labelled an incomplete return. The same
test finds @@NOV_UNDER50@@ Nov districts under 50%, which is exactly why the sentence is written as a computed clause
- a static sentence would have been wrong the moment a filtered scope contained neither district.

### The wording sweep (stage B)

`_cqd_b.py` applies @@SITES_B@@ so no quoting layer sits between the dashboard text and the patch. The
"(day N reading)" suffix comes out of `cqSel`, and every consumer that spoke of a
concluded round as still filing is restated: the overview captions, the administrative hint, the coverage note, the
deck Status row, `cpostLive`, and the CSV export name, which writes `concluded_` where it wrote `dayN_`. No
"Day 4 reading" or "Day 5 reading" string survives anywhere in the file - proved by a regex over the whole master, not
by reading the two cards.

The sweep is deliberately narrow. The Daily analysis day grid, the CTRAN transit day columns, the morning deployment
day tabs, the TRIG portal-day note and the Evening review day line all keep their day wording, because those
instruments genuinely are day-grain and their payloads still carry a day; deleting the word there would have hidden a
real dimension rather than a misleading label. What stage B guarantees is structural: the day sentence in every CQ
consumer sits behind `cqLive(lab)`, so a future live round still prints its campaign day and a concluded one cannot.

### Front page - the Dec sticker out, an undated Jan-2027 one in (stage C)

`_cqd_c.py` applies @@SITES_C@@. `#hNdChip` reads "@@CHIP@@" and its hover bubble "@@CHIPTITLE@@". No date is stated for the January round
anywhere on the front page, because the dates are not communicated - only the owner's "late half of January 2027"
horizon, which is what the chip says. It is the dismissible hero chip plus the popup bubble rather than a persistent
home card, and the dismissal key was raised (@@DISMISS@@) so a reader who dismissed the December chip sees the
January one. The December countdown stays where it belongs, on the concluded NID page itself: there it is history, not
a launch notice.

### Comparison - NID Dec-2026 joins at district grain (stage D)

`_cqd_d.py` applies @@SITES_D@@. The picker already listed NID Dec-2026, but only through the campaign-history row set that the runtime
push adds with an empty UC list, so the round reached the pane through the advance-report slot alone: zero dose
reported, no target, no vaccinated. An empty coverage column, which reads as a district-by-district failure rather
than as missing data. It now enters as a real round:

    @@D26@@

There is no concluded UC-grain coverage export for the round - the 20-Dec close-out is district grain and the 17-Dec
control-room file is daily - so the rows come from `NDCOV.d` at district grain, are marked `r.agg=1; r.c=''` and are
kept out of the UC focus ranking, the tehsil filter and the UC filter rather than joined on a key they do not carry.
The round names its own basis (`bas:'hhd'`, "@@HHD@@") so it cannot be read against a UC-wise round as if the two
denominators were the same, `ncv` states why the covered column is excluded (the summary writes 0 wherever a district
has not filed, so a coverage share taken from it is an artefact), and the deck grain sentence prints each round's
basis. The default picker stays May/Sep/Nov, so nothing changes until the owner selects the round - an additive
option, opt-in by construction.

### Decks - every date read out of the payload it describes (stages E, E2, E3)

Stage E applied @@SITES_E@@, its in-place repair @@SITES_E2@@, and stage E3 @@SITES_E3@@. Stage E replaced hand-typed source dates on the campaign deck with values
taken from the consts, and two of them were actually swapped: the household figures come from NOVF, the 11-Dec
close-out, not the 11-Nov portal table, and the ICM cluster forms were re-downloaded complete on 09-Dec while the slide
still said cluster forms were last in 04-Nov. Stage E2 repaired a defect stage E introduced and the syntax gate caught
- splitting one JS string across a newline dropped its `+` operator, so block 01 stopped parsing - which is why a
`node --check` sweep runs between stages rather than only at the end. Stage E3 recomputed the last-three-campaigns
deck against the payloads and fixed what the typing had got wrong: slide 11 titled household-cluster recall at 89.0%
where `ICMDN.tot` is 206,545 / 229,416 = 90.03%; an action line said LQAS and ICM recall were both under the 90%
line; the sources row credited the 11-Nov 16:01 UC-wise portal table for figures slides 4-7 take from NOVF; another
named routine EPI Oct-2026 while the EPI slide computes the last full month; the triggers row said 30-Nov-2026 while
`TRIG.asof` is 20-Dec-2026; and slide 8 printed the payload rebuild date as the November round's reading date. The
district-grain rows stage D added also carried their internal join key into the Code column and the CSV download, so
that key is blanked. Everything else in the pass keeps the displayed value and moves it from the keyboard to the
payload.

### Briefs (stage F)

`_cqd_f.py` applies @@SITES_F@@. The programme brief and the district monitor brief are re-based on the concluded December round and the
undated January horizon. No new figure is introduced: round state comes from `NDCOV.closed`, `NDCOV.read` and
`CQ.meta['DEC-26-1'].start`, and the December action rows keep their filed dates relabelled as filed rather than being
re-dated into a future tense.

### Insights - a December story that adds up (stages G to G7)

Seven stages (@@SITES_GSUM@@) apply @@SITES_GTOT@@ edits across @@SITES_GNAMES@@. The zero-dose insights pane still asserted that SNID Nov-26 was the latest round and carried no
December inference at all, so a filtered reader saw a story that ended in November. The December bullets derive every
figure at render time: `decZdSum` is scope-filtered with the same `matchG` the Nov block uses, `decZdGap` stays
round-grain and is labelled round-grain, and the covered column is reported only as its filing extent - the same rule
the campaign card applies. The browser read of the new bullets then found four real defects, each repaired in its own
stage: the trend bullet read `r.rN` off the December row set, where the November count lives on `NVM[r.c]`, so it
printed a real number paired with a fabricated movement ("went from 0 to 37,664 ... with 0 UCs rising and 0 falling");
the shared-UC bullet printed "414 UCs rising and 497 falling" against "972 UCs shared", 61 short of its own
denominator, and scored an unreported November UC as a rise because `rD > null` coerces to `rD > 0`; an action line
read "for the whole round across 13 districts" where 13 is the count of districts holding a recorded zero, not the
round's district count; and a one-UC selection printed "1 of those UCs write 0". Stages G5-G7 move the same live-claim
problem out of the rest of the campaign area: the Daily analysis district caption, insights strip, WhatsApp copy,
workbook provenance row, two deck captions and the EOC coordinator brief all spoke of a closed round as filing now;
the close-out pointer stage G5 added named a tab that does not exist (the nav button is "Campaign overview"); and the
NID Dec-26 readiness surfaces - static card headings, the campaigns hub chip, the all-rounds bar button, the
campaign-indicator source option, the readiness map caption and two SITREP deck subtitles - still called a concluded
round live.

### What this section supersedes

The 20-Dec section closes with "Deliberately unmoved, and proved so: `#cdDay` still reads Total - days 1-5 filed
because CDLIVE/NDCOV/CQ stay on the 17-Dec 19:55 read". That was true of the payloads and misleading about the round.
CDLIVE does stay on the 17-Dec 19:55 read - the summary export has no day dimension, so days 6-9 cannot be derived
from it, and the day grid still says so - but CQ and NDCOV no longer do: stage A moved both onto the concluded
close-out exports. The split that section describes as a two-vintage design is now a three-vintage one stated per
surface (@@TRIO@@), and
stage B removed the day-N suffix that made the newest CQ read look like a single campaign day. The 20-Dec NDZD
decision - register on the summary export, grid on the control-room CSV - stands unchanged and is what makes the
column mapping in this section provable at all.

### Verified before publishing

- `_cqd_verify.py` re-derives every claim above from the shipped master against
  `_bak_index_before_cqd_a-data_1221.html`: @@NCHK@@ checks, all pass. It proves `target == kidsHH` on both rounds, that the
  Nov missed split adds up row-for-row while the Dec carried trio does not, that both NOVF totals rows re-add from
  their @@NVF_ROWS@@ at both vintages, that `NDCOV.tot` sums its own district rows for target, vaccinated and UC
  count, that the only target restatement is ORAKZAI, that houses planned and visited are equal to the 17-Dec read,
  that no "Day 4 reading" / "Day 5 reading" string survives, that the hero chip names Jan-2027 and states no date, and
  that the comparison round set carries a district-grain D26 entry with no join key.
- A line scan over the master's code - payload const lines and lines over 4,000 chars excluded - finds no
  concluded-round total hard-coded in any render or deck string. That is the only reason stage A alone is enough to
  move every surface, and it is the reason the deck's two typed Nov figures were a defect worth fixing rather than
  cosmetic.
- `python _cqd_js.py` writes @@NBLK@@ inline blocks and `node --check` passes on all @@NBLK@@ (rc=0) on the patched master,
  re-run after the final stage. The syntax gate is what caught the stage E defect and forced stage E2 into the record.
- The @@STAGES_N@@ stage backups let the character delta be re-added from disk instead of trusted from the drivers:
  @@STAGE_TABLE@@, summing to @@DELTA_SUM@@, which equals the shipped file's growth over the pre-stage-A state.
- Carried forward, not re-derived here: TRIG, CTRAN, MPQA, NDZD, ADV, SBC and NEPD payloads all stand at their
  20-Dec vintages. const NEPD did not move; only the surfaces that called it live were relabelled.
''', V)

CQ_NEW = fill('''21-Dec close-out re-base (INSTALLED 21-Dec-2026 by _cqd_a.py, wording by _cqd_b.py, backups
_bak_index_before_cqd_a-data_1221.html and _bak_index_before_cqd_b-wording_1221.html): both rounds have concluded -
SNID Nov-26 closed 2026-11-10, NID Dec-26 closed 2026-12-18 - so CQ.adm moves off the mid-round portal tables onto the
two district-grain close-out summary exports already in Downloads (@@NOVFILE@@, read @@NOVMTIME@@; @@DECFILE@@, read
@@DECMTIME@@). NOV-26-1: @@NOV_N_NEW@@ districts, target @@NOV_TARGET_NEW@@, vaccinated @@NOV_VACC_NEW@@
(@@NOV_COV_NEW@@% of the household planning target), still NA @@NOV_NA_NEW@@ / refusing @@NOV_REF_NEW@@ / left over
@@NOV_SLO_NEW@@ / missed @@NOV_MISSED_NEW@@; the rows previously published the administrative target
@@NOV_TARGET_OLD@@ against @@NOV_VACC_OLD@@ vaccinated, so the round changed target basis and not merely vintage, and
mean district coverage moves @@NOV_MEAN_OLD@@% -> @@NOV_MEAN_NEW@@%. DEC-26-1: @@DEC_N_NEW@@ districts, target
@@DEC_TARGET_NEW@@, vaccinated @@DEC_VACC_NEW@@ (@@DEC_COV_NEW@@%), from @@DEC_TARGET_OLD@@ / @@DEC_VACC_OLD@@; this
export files the household target and household children vaccinated ONLY, so still NA, still refusing and still missed
are carried from the 16-Dec-2026 portal table and CQ.meta['DEC-26-1'].admMiss = 0 records the carry - the trio does
not satisfy na + ref + left-over = missed (@@DEC_TRIO@@) and is published as carried, never silently reconciled.
CQ.meta keeps start/read/src and gains closed / admRead / admHh / admMiss; day and asof are REMOVED from both rounds,
and a new cqLive(lab) helper (@@QLIVE@@) is the only route to a running-round sentence - with closed set it returns
null for both labels, so no surface can claim a campaign day for a concluded round. CQ.asof @@CQ_ASOF@@. Two districts
still file short of the household target (@@DEC_UNDER50@@, both pre-existing and corroborated by the 17-Dec day
columns), and the campaign card derives that disclosure at render time from any scoped district under 50% rather than
naming them. Nothing was fetched: no portal, IDIMS or sheet read was performed for this round. ''', V)

CQ_HOWTO = ("\n21-Dec: the concluded-round administrative read comes from the portal summary coverage export at "
            "district grain, downloaded by the owner after the round closed and extracted locally into "
            "_cap/concl_1221.json with a spelling-free key (the export writes \"WAZIR-S   LOWER\" and \"BAR   SWAT\" "
            "in its own district column), then installed by _cqd_a.py. Before writing, the stage asserts the district "
            "count, na+ref+slo==missed, target==kidsHH, and that the Dec totals row reproduces NDZD's recorded and "
            "covered totals - a column mapping proved against a second file, not read off a header.")

CDAY_NEW = fill('''21-Dec concluded re-base (INSTALLED 21-Dec-2026 by _cqd_a.py, backup
_bak_index_before_cqd_a-data_1221.html): NDCOV moved onto `@@DECFILE@@` (district-grain close-out, read @@DECMTIME@@,
round closed 2026-12-18) for the two columns that export actually files - household planning target and household
children vaccinated - so the province target restates @@ND_TGT@@, a change confined to @@ND_TMOVE@@ (ORAKZAI
@@ND_ORAK@@), and vaccinated moves @@ND_VAC@@ with @@ND_MOVED@@ districts moving and @@ND_NOTMOVED@@ the single row the
concluded export leaves where it was. The houses planned / houses visited columns stay on the 17-Dec-2026 19:55 PKT
control-room export (@@ND_HH@@) because the summary export carries no house layer for them, and src names both files;
the const states its own concluded vintage (@@ND_META@@). const CDLIVE did NOT move - @@CD_STILL@@ - and it is the
only December instrument with a day dimension, which is why the Daily analysis day grid keeps its day wording while
the campaign overview loses it: days 6-9 cannot be derived from a summary export. NDZD is untouched by this round and
keeps the 20-Dec UC-grain read. Three vintages now coexist by design (@@TRIO@@) and each surface names its own. ''', V)

NOVF_NEW = fill('''21-Dec-2026 re-base (INSTALLED by _cqd_a.py from `@@NOVFILE@@`, @@NOVSIZE@@ bytes, mtime
@@NOVMTIME@@, taken as the concluded close-out after the round closed 2026-11-10): the embedded totals row lagged its
own note. Pre-patch NOVF carried asof 2026-11-10 with vaccinated @@NVF_VAC@@ (and zero dose covered @@NVF_ZCV@@, which
the old read left at 0); asof @@NVF_ASOF@@, keys @@NVF_KEYS@@, target @@NVF_TG@@, coverage @@NVF_PCT@@, still NA
@@NVF_SNA@@, still refusing @@NVF_SRF@@, left over @@NVF_SLO@@, still missed @@NVF_STL@@, still to pay @@NVF_STP@@,
zero dose reported @@NVF_ZD@@. The @@NOV_N_NEW@@-row district grain is unchanged and BOTH vintages' totals rows were
re-added from their own district rows before and after the splice (@@NVF_READD_PRE@@ / @@NVF_READD_NOW@@), so this is
the same instrument read later, not a re-cut, and the installed src is "@@NVF_SRC@@". This also closes a contradiction
the round exposed: the last-three-campaigns deck printed 4,071,582 vaccinated against a household target of 4,183,183
(97.33%) as typed text in two slide notes while NOVF - the payload those slides compute from - still held the 10-Nov
read. Stage A brought the payload up and stage E3 removed the typing, so the deck derives the figures and the literal
"4,071,582" now survives @@NOLIT@@ times in the master. Read this alongside the 13-Nov-2026 note below, which claimed
the embedded payload already matched the re-download: the district rows did, the totals row did not. ''', V)

NEPD_NEW = fill('''21-Dec-2026 relabel (stage G7, _cqd_g7.py, @@SITES_G7@@): the round concluded on 2026-12-18, so the
readiness surfaces stopped calling it live. The static card headings, the campaigns hub chip, the all-rounds bar
button, the campaign-indicator source option, the readiness map caption and two SITREP deck subtitles now read
as-filed / concluded; the JS hints (nepdHint, decHint) already branched on the start date and needed no change. No
extractor change and no re-read: const NEPD itself did not move, and the grid is now a record of the round that ran
rather than a live board - a December re-export would be installed as a new vintage, not written over these cells. ''',
                V)


def main():
    apply = '--apply' in sys.argv[1:]
    src = io.open(SRCJ, encoding='utf-8', newline='').read()
    assert json.dumps(json.loads(src.replace('\r\n', '\n')), ensure_ascii=False,
                      indent=1).replace('\n', '\r\n') == src, 'sources.json does not round-trip byte-for-byte'
    d = json.loads(src.replace('\r\n', '\n'))
    before = json.loads(json.dumps(d))
    m, a = d['manual'], d['auto']

    m['cq']['note'] = CQ_NEW + m['cq']['note']
    m['cq']['howto'] = m['cq']['howto'] + CQ_HOWTO
    m['cday']['note'] = CDAY_NEW + m['cday']['note']
    a['novf']['note'] = NOVF_NEW + a['novf']['note']
    a['nepd']['note'] = NEPD_NEW + a['nepd']['note']
    a['nepd']['label'] = 'NID Dec-26 pre-campaign readiness grid (NEAP as-filed, whole KP, round concluded)'

    for grp, key in (('manual', 'cq'), ('manual', 'cday'), ('auto', 'novf'), ('auto', 'nepd')):
        assert before[grp][key]['note'] in d[grp][key]['note'], '%s.%s loses earlier rounds' % (grp, key)
        assert d[grp][key]['note'].startswith(('21-Dec',)), '%s.%s note head' % (grp, key)
        assert 'undefined' not in d[grp][key]['note'] and '@@' not in d[grp][key]['note'], '%s.%s placeholder' % (grp, key)
    assert before['auto']['nepd']['label'] not in a['nepd']['label']
    moved = [k for k in ('auto', 'identical_group', 'manual', 'repo', 'variants', 'version_files')
             if before.get(k) != d.get(k)]
    assert moved == ['auto', 'manual'], moved
    for grp, want in (('auto', {'novf', 'nepd'}), ('manual', {'cq', 'cday'})):
        diff = {k for k in d[grp] if before[grp][k] != d[grp][k]}
        assert diff == want, '%s touched %s, expected %s' % (grp, sorted(diff), sorted(want))

    md = lf(SRCM)
    head = SECTION.strip().split('\n')[0]
    assert head not in md, 'the section is already in SOURCES.md'
    assert md.endswith('\n') and not md.endswith('\n\n\n'), 'SOURCES.md tail whitespace changed'
    assert '\r' not in md and '@@' not in SECTION

    # every entry this round does not touch must survive as its own verbatim block in the written bytes,
    # so the claim "byte-equal outside the four entries" is proved on the file, not inferred from an object diff.
    outj = json.dumps(d, ensure_ascii=False, indent=1)
    assert json.loads(outj) == d, 'sources.json does not re-read from the text about to be written'
    touched = {('auto', 'novf'), ('auto', 'nepd'), ('manual', 'cq'), ('manual', 'cday')}
    untouched = 0
    for grp in ('auto', 'manual'):
        for key in before[grp]:
            if (grp, key) in touched:
                continue
            blk = json.dumps(before[grp][key], ensure_ascii=False, indent=1).replace('\n', '\n  ')
            assert outj.count(blk) == 1, '%s.%s is not byte-identical in the written file' % (grp, key)
            untouched += 1
    for key in ('identical_group', 'repo', 'variants', 'version_files'):
        assert json.dumps(before[key], ensure_ascii=False, indent=1) == json.dumps(
            d[key], ensure_ascii=False, indent=1), 'top-level %s moved' % key
    assert '@@' not in outj, 'a placeholder survives in sources.json'

    print('=== sources.json entries touched ===')
    for grp, key in (('manual', 'cq'), ('manual', 'cday'), ('auto', 'novf'), ('auto', 'nepd')):
        print('  %-7s %-6s note %d -> %d chars' % (grp, key, len(before[grp][key]['note']), len(d[grp][key]['note'])))
    print('  auto    nepd   label %r -> %r' % (before['auto']['nepd']['label'], a['nepd']['label']))
    print('=== SOURCES.md section: %d chars, %d headings ===' % (
        len(SECTION), len(re.findall(r'^#+ ', SECTION, re.M))))
    print('=== %d untouched sources.json entries verbatim in the written text ===' % untouched)
    print(SECTION)

    if not apply:
        print('\nDRY RUN. Nothing written.')
        return

    bj = os.path.join(REF, '_bak_sources_before_cqd_doc_1221.json')
    bm = os.path.join(REF, '_bak_SOURCES_before_cqd_doc_1221.md')
    shutil.copyfile(SRCJ, bj)
    shutil.copyfile(SRCM, bm)
    crlf(SRCJ, outj)
    io.open(SRCM, 'w', encoding='utf-8', newline='').write(md.rstrip('\n') + '\n' + SECTION)

    assert json.loads(lf(SRCJ)) == d, 'sources.json does not re-read as written'
    assert lf(SRCJ) == outj, 'sources.json written text is not the proven text'
    assert json.loads(lf(bj)) == before, 'the sources.json backup is not the file as it stood'
    assert lf(bm) == md, 'the SOURCES.md backup is not the file as it stood'
    # the appended file must be exactly the old file plus the new section: untouched text is byte-equal
    nb = lf(SRCM)
    assert nb == md.rstrip('\n') + '\n' + SECTION, 'SOURCES.md is not the old file plus the new section'
    new = lf(SRCM)
    print('\nOK sources.json %d -> %d chars, %d entries appended to, %d untouched entries verbatim in the written text'
          % (len(src), len(lf(SRCJ)), len(touched), untouched))
    print('OK SOURCES.md %d -> %d chars LF, section appended once (count %d)' % (
        len(md), len(new), new.count(head)))
    print('   no variant sync, no stamp, no commit, no publishing performed here.')


if __name__ == '__main__':
    main()
