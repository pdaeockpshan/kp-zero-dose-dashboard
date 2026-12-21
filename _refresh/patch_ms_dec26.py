"""Add the NID Dec 2026 market-survey round to the campaign data pack (PKX.ms).

The round's portal market-survey export (MS Result NID Dec 2026.xlsx, downloaded 21-Dec-2026)
is UC wise: one row per UC, all 1,402 UCs of the round across 37 districts (BAR SWAT is the
28-UC district held in INDA).  `PKX.ms` is the only place the pack UI reads a portal market
survey from, so the district view, the UC detail, the scoped Total line and the CSV download
all work without further code.

Columns are INDIC.S.ms.k exactly.  The export has no child-asleep column and its four "other
reason" columns (all 0 this round) sit outside the compiled series, so those cells are -1 and
print the dashboard's dash; the entry note names every such column.

The SNID Nov 2026 entry already in PKX.ms stays.  No Dec PCM workbook exists yet, so PKX.pcm
and const PCM are untouched.

The UC universe is proved against the NID Dec 2026 zero-dose summary (const NDZD): the same
1,402 UC codes.  Rows whose UC name repeats inside a district are placed by the export's own
Tehsil name (INDIC.ucs carries 346 duplicate district+code groups).

Usage: python _refresh/patch_ms_dec26.py [--write]
"""
import collections
import datetime
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(os.path.dirname(HERE), 'index.html')
MS_PATH = os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'), 'Downloads',
                       'MS Result NID Dec 2026.xlsx')
READ = '21-Dec-2026'
CAMP = 'NID Dec 2026'
SRC = 'NID DEC 26'


def load_const(t, name):
    for key in ('const %s = ' % name, 'const %s=' % name):
        start = t.find(key)
        if start >= 0:
            start += len(key)
            return json.loads(t[start:t.index(';\r\n', start)])
    raise SystemExit('ERR cannot find const %s' % name)


def swap_const(t, name, obj):
    start = t.index('const %s = ' % name)
    end = t.index(';\r\n', start) + 1
    body = json.dumps(obj, separators=(',', ':'), ensure_ascii=False)
    if ';\r\n' in body:
        raise SystemExit('ERR payload for %s would break the line anchor' % name)
    return t[:start] + 'const %s = %s;' % (name, body) + t[end:]


def nk(x):
    return re.sub(r'[^A-Z0-9]', '', str(x).upper())


def pct(p, n, dp=1):
    return round(100.0 * p / n, dp) if n else 0.0


def resolver(indic, inda):
    off = len(indic['ucs'])
    ndn = len(indic['dn'])
    nteh = len(indic['teh'])
    byd = collections.defaultdict(list)
    for i, u in enumerate(indic['ucs']):
        byd[u[1]].append(i)
    if inda:
        for k, u in enumerate(inda['ucs']):
            byd[u[1]].append(off + k)

    def urow(ix):
        return indic['ucs'][ix] if ix < off else inda['ucs'][ix - off]

    def tname(ix):
        t = urow(ix)[2]
        return indic['teh'][t] if t < nteh else (inda['teh'][t - nteh] if inda else '')

    def dname(di):
        return indic['dn'][di] if di < ndn else inda['dn'][di - ndn]

    def locate(di, u, t, code):
        pool = byd.get(di) or []
        cand = [ix for ix in pool if nk(urow(ix)[0]) == nk(u)]
        if len(cand) == 1:
            return cand[0], 'name'
        if len(cand) > 1:
            same = [ix for ix in cand if nk(tname(ix)) == nk(t)]
            if len(same) == 1:
                return same[0], 'tehsil'
            samec = [ix for ix in same if str(urow(ix)[3]) == str(code)]
            if len(samec) == 1:
                return samec[0], 'tehsil+code'
            raise SystemExit('ERR UC %s/%s/%s (%s) matches %d register rows'
                             % (dname(di), u, t, code, len(cand)))
        c2 = [ix for ix in pool if str(urow(ix)[3]) == str(code)]
        if len(c2) == 1:
            return c2[0], 'code'
        if len(c2) > 1:
            same = [ix for ix in c2 if nk(tname(ix)) == nk(t)]
            if len(same) == 1:
                return same[0], 'code+tehsil'
        raise SystemExit('ERR UC %s/%s/%s (%s) does not resolve to one register row'
                         % (dname(di), u, t, code))
    return locate


def dindex(indic, inda, name):
    hit = [i for i, x in enumerate(indic['dn']) if nk(x) == nk(name)]
    if not hit and inda:
        hit = [len(indic['dn']) + j for j, x in enumerate(inda['dn']) if nk(x) == nk(name)]
    if len(hit) != 1:
        raise SystemExit('ERR district %r is not one entry of the UC register' % name)
    return hit[0]


def rollup(rows, ncols, pj, num, den):
    """District rows: counts summed, the % column recomputed from its own counts.

    A column the export does not report (-1 in every UC row) stays -1 at district level,
    so a dash never turns into a zero on the way up.
    """
    g = collections.defaultdict(lambda: [0] * ncols)
    seen = collections.defaultdict(lambda: [0] * ncols)
    for di, vals in rows:
        a, s = g[di], seen[di]
        for j in range(ncols):
            if j == pj or vals[j] == -1:
                continue
            a[j] += vals[j]
            s[j] += 1
    for di, a in g.items():
        for j in range(ncols):
            if j != pj and not seen[di][j]:
                a[j] = -1
        a[pj] = pct(a[num], a[den])
    return dict((str(di), a) for di, a in sorted(g.items()))


def read_ms(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb['Sheet0'] if 'Sheet0' in wb.sheetnames else wb[wb.sheetnames[0]]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    head = [str(x).strip() if x is not None else '' for x in rows[0]][:7]
    if head[2:7] != ['District', 'Tehsil', 'UC', 'UC Code', '# of Market survey received']:
        raise SystemExit('ERR %s header is not the profiled market-survey layout: %s'
                         % (os.path.basename(path), head[2:7]))
    out = []
    for r in rows[2:]:
        if not r[0] or not r[2] or not str(r[2]).strip():
            continue  # the trailing 'Total' row
        n = lambda i: int(r[i]) if isinstance(r[i], (int, float)) else 0
        out.append({'d': str(r[2]).strip(), 't': str(r[3]).strip(), 'u': str(r[4]).strip(),
                    'c': str(r[5]).strip() if r[5] is not None else '', 'camp': str(r[0]).strip(),
                    'n': n(6), 'chk': n(7), 'ver': n(8), 'ms': n(10),
                    'nt': n(11), 'ntc': n(12), 'na': n(13), 'rf': n(14), 'ot': n(15),
                    'o1': n(16), 'o2': n(17), 'o3': n(18), 'o4': n(19)})
    return out


def main():
    write = '--write' in sys.argv
    t = open(PATH, encoding='utf-8', newline='').read()
    if t.count('\r\n') != t.count('\n'):
        raise SystemExit('ERR index.html line endings are not uniformly CRLF')
    indic = load_const(t, 'INDIC')
    inda = load_const(t, 'INDA')
    pkx = load_const(t, 'PKX')
    ndzd = load_const(t, 'NDZD')
    locate = resolver(indic, inda)

    ms = read_ms(MS_PATH)
    camps = sorted({x['camp'] for x in ms})
    if camps != [SRC]:
        raise SystemExit('ERR the market-survey workbook carries campaigns %s' % camps)

    ms_uu, ms_rows, seen, hows = [], [], set(), collections.Counter()
    for x in ms:
        di = dindex(indic, inda, x['d'])
        ix, how = locate(di, x['u'], x['t'], x['c'])
        if ix in seen:
            raise SystemExit('ERR two market-survey rows land on one UC: %s %s' % (x['d'], x['u']))
        seen.add(ix)
        hows[how] += 1
        vals = [x['n'], x['chk'], x['ver'], pct(x['ver'], x['chk']),
                x['ms'], x['nt'], x['ntc'], x['na'], x['rf'], -1, -1]
        ms_rows.append((di, vals))
        ms_uu.append([ix, vals])
    ms_uu.sort(key=lambda r: r[0])
    ms_dd = rollup(ms_rows, len(indic['S']['ms']['k']), 3, 2, 1)
    ms_tot = lambda k: sum(x[k] for x in ms)

    # -------- guards against the profiled workbook --------
    if (len(ms), len(ms_dd), ms_tot('n'), ms_tot('chk'), ms_tot('ver'), ms_tot('ms')) != \
            (1402, 37, 106, 6805, 6430, 375):
        raise SystemExit('ERR market-survey grain or totals moved from the profiled workbook')
    if sum(1 for x in ms if x['n']) != 91 or sum(1 for v in ms_dd.values() if v[1]) != 32:
        raise SystemExit('ERR reporting UCs / districts moved from the profiled workbook')
    if any(sum(x[k] for k in ('nt', 'ntc', 'na', 'rf', 'ot')) != x['ms'] for x in ms):
        raise SystemExit('ERR a market-survey row no longer adds its reason buckets to the missed total')
    if any(x['o1'] + x['o2'] + x['o3'] + x['o4'] for x in ms):
        raise SystemExit('ERR the four "other reason" columns are no longer all zero')
    if len(seen) != len(ms) or len(ms_uu) != len(ms):
        raise SystemExit('ERR UC register resolution collided')
    codes = {str(x['c']) for x in ms}
    nd_codes = {str(r[2]) for r in ndzd['r']}
    if len(codes) != 1402 or codes != nd_codes:
        raise SystemExit('ERR market-survey UC codes do not match the NDZD NID Dec 2026 universe')

    ms_note = ('added from the NID DEC 26 portal market-survey export, UC wise, read %s '
               '(MS Result NID Dec 2026.xlsx, %s); one row per UC covering all %s UCs of the '
               'round (%s UCs with at least one market survey); district rows sum the UC rows '
               'and their percentages are recomputed from those counts; the export\'s four named '
               'reasons leave its "Other" bucket (%s children) inside the missed total; it has no '
               'child-asleep column and its four "other reason" columns (finger mark washed away, '
               'vaccinated but no finger mark applied, family refused finger marking, any other - '
               'all 0 this round) are outside the compiled series, so asleep and VBNFM print "-".'
               % (READ, SRC, len(ms), sum(1 for x in ms if x['n']), sum(x['ot'] for x in ms)))
    entry = {'camp': {'l': CAMP, 'y': CAMP[-4:], 'ip': 1}, 'dd': ms_dd, 'uu': ms_uu, 'ud': 1,
             'note': ms_note}
    pkx['ms'] = [entry] + [x for x in pkx.get('ms', []) if nk(x['camp']['l']) != nk(CAMP)]

    t2 = swap_const(t, 'PKX', pkx)
    if load_const(t2, 'PKX') != pkx:
        raise SystemExit('ERR const PKX round trip failed')
    if t2.count('\r\n') != t2.count('\n'):
        raise SystemExit('ERR line endings')

    print('uc resolved: %s' % ', '.join('%s=%d' % kv for kv in sorted(hows.items())))
    print('ms : %d UC rows, %d districts (%d reporting), %d surveys, %d checked, %d verified '
          '(%.1f%%), %d missed = %d NT house + %d NT child + %d away + %d refused + %d other'
          % (len(ms_uu), len(ms_dd), sum(1 for v in ms_dd.values() if v[1]), ms_tot('n'),
             ms_tot('chk'), ms_tot('ver'), pct(ms_tot('ver'), ms_tot('chk')), ms_tot('ms'),
             ms_tot('nt'), ms_tot('ntc'), ms_tot('na'), ms_tot('rf'), ms_tot('ot')))
    print('PKX.ms entries: %s' % ' | '.join(x['camp']['l'] for x in pkx['ms']))
    print('index.html bytes %d -> %d' % (len(t.encode('utf-8')), len(t2.encode('utf-8'))))
    if not write:
        print('DRY RUN - nothing written')
        return

    bk = os.path.join(HERE, '_bak_index_before_ms_dec26_%s.html'
                      % datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    shutil.copy2(PATH, bk)
    tmp = os.path.join(HERE, '_tmp_index_ms_dec26.html')
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(t2)
    os.replace(tmp, PATH)
    chk = open(PATH, encoding='utf-8', newline='').read()
    if chk != t2 or load_const(chk, 'PKX') != pkx:
        raise SystemExit('ERR written master failed read-back')
    print('backup %s' % bk)
    print('WROTE %s' % PATH)
    print('No publishing performed.')


if __name__ == '__main__':
    main()
