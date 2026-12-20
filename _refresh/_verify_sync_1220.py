# -*- coding: utf-8 -*-
"""Gate the four 20-Dec-2026 22:54 builds before committing the trigger, transit and recorded-zero round.

Owner instruction for the round, verbatim: "Kindly check the open spreadsheets in built-in browsers and NEOC
dashboard for triggers, data coverage updates, Recorded zero dose for which fresh files are downloaded in
c:/downloads, make the changes and publish".

Why this gate is not the 18-Dec one with a new stamp.  Three payloads moved (TRIG, CTRAN, NDZD + ADV) and two
sources were read and deliberately not installed (const SBC, the open NEOC day grid), so the round has to prove
both halves: that the new figures are on every served byte, and that the held ones did not move.  It also has to
prove that nothing re-derived a figure that was already right - CDLIVE/NDCOV stay at the 17-Dec 19:55 day-5 read,
and the two after-install wording patches (_note_1220.py for the trigger note, _rdstamp_1220.py for the read-stamp
range) must have landed without leaving the old sentences behind.

The expectations are imported, not typed: `_doc_1220.py` re-derives every published figure from the raw browser
capture, from out/*.json against `git show HEAD:index.html`, and from the consts on disk, so importing it runs the
round's whole derivation before this file checks a single byte.  The zero-dose surfaces are then proved with
`_ndzd_1220.landed()` - the installer's own assertion set - with its READ constant corrected to the re-ordered
stamp `_rdstamp_1220.py` installed, because the installer recorded the range the way it was first typed.
"""
import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _doc_1220 as DOC  # noqa: E402  importing runs the round's derivation and asserts it against index.html
import _ndzd_1220 as NDZ  # noqa: E402  reused for its zero-dose surface assertions
import _note_1220 as NOTE  # noqa: E402  the two patched sentences, quoted not retyped
import _src_1218c as base  # noqa: E402  block splitter and node locator

FILES = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']
CRLF = '\r\n'
STAMP = '20-Dec-2026 22:54'
OLD_STAMP = '18-Dec-2026 22:58'
# _ndzd_1220 installed the stamp with the two file mtimes the wrong way round; _rdstamp_1220 re-ordered it.
# SITES was assembled at import from the installer's own literal, so its expected strings need the same fix
# before landed() counts them - otherwise the corrected stamp reads as a missing edit.
INSTALLED_READ = NDZ.READ
NDZ.READ = DOC.F_STAMP['want']
NDZ.SITES = [tuple([c.replace(INSTALLED_READ, NDZ.READ) if i == 4 else c
                    for i, c in enumerate(site)]) for site in NDZ.SITES]
INTERNAL_CONSTS = ['VCH', 'AFP', 'WPV']
_HEAD = {}

# (needle, expected count, why it matters)
COUNTS = [
    ('Updated ' + STAMP, 1, 'the hero stamp is the one the Pages poll looks for'),
    ('NF=TB.filter(x=>!TRIGFB[x.id])', 1, "renderTRIG's own no-feedback split, which the note now agrees with"),
    ("TG.filter(t=>t.id!=='admin'&&!TRIGFB[t.id])", 1, 'the deck string ahead of "none with a portal feedback field"'),
    ('const TRIGFB={mpqa:1,icm:1};', 1, 'the feedback gate that makes admin the fourth no-feedback register'),
]
ABSENT = [
    (OLD_STAMP, 'the 18-Dec stamp survived the bump'),
    (NOTE.OLD_A, 'the trigger note still says three registers carry no feedback field'),
    (NOTE.OLD_B, 'the trigger note still calls the band registers unfeedbacked'),
    ('20-Dec-2026 20:55-20:54', 'the read stamp still counts down'),
]


def md5(s):
    return hashlib.md5(s if isinstance(s, bytes) else s.encode('utf-8')).hexdigest()


def read(rel):
    return io.open(os.path.join(REPO, rel.replace('/', os.sep)), encoding='utf-8', newline='').read()


def head(rel):
    """git show HEAD:<path>, cached - the held-payload comparison runs this for all four files."""
    if rel not in _HEAD:
        r = subprocess.run(['git', '-C', REPO, 'show', 'HEAD:' + rel], capture_output=True)
        assert r.returncode == 0, 'git show HEAD:%s failed' % rel
        _HEAD[rel] = r.stdout.decode('utf-8')
    return _HEAD[rel]


def check_payloads(f, s):
    """Every moved const, proved on the written bytes against the same derivation the doc round used."""
    tr = DOC.dig(s, 'TRIG')
    tabs = {b['id']: b for b in tr['t']}
    assert tr['asof'] == '2026-12-20' and tr['day'] == 1 and tr['uc'] == DOC.F_TRIG['uc'], (tr['asof'], tr['uc'])
    assert [b['id'] for b in tr['t']] == list(DOC.TIDS), [b['id'] for b in tr['t']]
    assert {k: tabs[k]['tot'] for k in DOC.TIDS} == DOC.F_TRIG['new_tot'], f + ': TRIG.tot'
    # F_TRIG['tabs'] is the master's own dict of table blocks, so the district rows are compared against the
    # capture-derived JSON instead - an independent source for every variant, master included.
    assert {k: tabs[k]['d'] for k in DOC.TIDS} == DOC.F_TRIG['new']['tables'], f + ': TRIG district rows'
    assert tr['note'] == DOC.F_TRIG['note'], f + ': the trigger note is not the derived one'
    assert tr['note'].count(NOTE.NEW_A) == 1 and tr['note'].count(NOTE.NEW_B) == 1, f + ': the patched note'
    assert tr['scopeNote'] == DOC.F_TRIG['scope'], f + ': the Day-1 scope note moved'
    drows = sum(len(tabs[k]['d']) for k in DOC.TIDS)

    # const CTRAN is a JS object literal with unquoted keys, so it is parsed with the doc round's own helpers on
    # a line-feed-normalised copy: the block is compared to the master's byte-for-byte, and the rows inside it
    # against the 20-Dec read the doc round derived from the sheet.
    blk = DOC.ctran_block(s.replace(CRLF, '\n'))
    assert blk == DOC.ctran_block(DOC.lf(DOC.HTML)), f + ': the CTRAN block differs from the master'
    assert DOC.field(blk, 'read:')[:10] == '2026-12-20', f + ': CTRAN.read = ' + DOC.field(blk, 'read:')
    assert DOC.field(blk, 'fix:') == DOC.F_CT['b']['fix'], f + ': the CTRAN fix text moved'
    sp = DOC.spots_of(blk)
    assert sp == DOC.F_CT['b']['spots'], f + ': const CTRAN.spots differ from the 20-Dec read'
    seg = blk[blk.index('reg:') + 4:blk.index('spots:')]
    reg = ast.literal_eval(seg[:seg.rindex(']') + 1])
    assert reg == DOC.F_CT['b']['reg'], f + ': CTRAN.reg differs from the 20-Dec register'
    assert len(sp) == DOC.F_CT['spots'] and len({(r[0], r[2], r[3]) for r in sp}) == DOC.F_CT['ident']
    assert [sum(1 for r in sp if len(r[6]) > d) for d in range(9)] == DOC.F_CT['cnt_new']
    assert [sum(r[6][d] for r in sp if len(r[6]) > d) for d in range(9)] == DOC.F_CT['per_new']
    assert sum(sum(r[6]) for r in sp) == DOC.F_CT['filed'], f + ': the filed team-children total moved'
    assert all(len(r[6]) <= 9 for r in sp), f + ': a spot carries a day 10 cell'

    nz = DOC.dig(s, 'NDZD')
    got = (nz['label'], nz['day'], nz['read'], sum(x[1] for x in nz['r']), sum(x[3] for x in nz['r']),
           sum(1 for x in nz['r'] if x[1]), len(nz['r']))
    want = ('NID Dec 2026', DOC.F_ZD['day'], NDZ.READ, DOC.F_ZD['rec'], DOC.F_ZD['cov'],
            DOC.F_ZD['fil'], DOC.F_ZD['n'])
    assert got == want, '%s:\n  NDZD got  %s\n  NDZD want %s' % (f, json.dumps(got), json.dumps(want))
    adv = DOC.dig(s, 'ADV')
    ci = [n for n, c in enumerate(adv['c']) if c['n'] == 'NID Dec 2026']
    assert len(ci) == 1, f + ': ADV has %d NID Dec 2026 columns' % len(ci)
    assert [x[1] or 0 for x in adv['r'][ci[0]]] == [x[1] for x in nz['r']], f + ': ADV and NDZD disagree'
    assert all(x[2] is None for x in adv['r'][ci[0]]), f + ': the withheld covered column leaked into ADV'

    # The two sources read on 20-Dec and deliberately NOT installed.  Each variant's held const is compared
    # against its own committed bytes, so "held" is proved rather than asserted - and what stands proved is
    # the vintage actually being served by that file.
    for name in ('SBC', 'CDLIVE', 'NDCOV'):
        assert DOC.dig(s, name) == DOC.dig(head(f), name), '%s: const %s moved although the read was held' % (f, name)
    assert DOC.dig(s, 'SBC')['read'] == DOC.F_SBC['ins_read'], f + ': SBC is not serving the 18-Dec vintage'
    assert DOC.F_SBC['new_read'] != DOC.F_SBC['ins_read'], 'the 20-Dec SBC re-read carried no newer stamp'

    for needle, want_n, why in COUNTS:
        got = s.count(needle)
        assert got == want_n, '%s: %r x%d, want %d (%s)' % (f, needle[:52], got, want_n, why)
    for needle, why in ABSENT:
        assert needle not in s, '%s: %s - %r survived' % (f, why, needle[:52])
    # NDZ.landed() re-proves the zero-dose half: every surface, the withheld ADV column, the held day grid,
    # the count of the re-ordered read stamp, and that no superseded 18-Dec figure or file name survives.
    NDZ.landed(s)
    return dict(flags=DOC.F_TRIG['flags'], drows=drows,
                filed=sum(1 for r in sp if any(r[6])),
                days=max(len(r[6]) for r in sp))


def check_unique_blocks(texts):
    """node --check every distinct script block once; a variant differs only inside payload blocks."""
    bs = base.blocks(texts[FILES[0]])
    seen, todo = {}, []
    for f in FILES:
        fb = base.blocks(texts[f])
        assert len(fb) == len(bs), '%s: %d script blocks, master has %d' % (f, len(fb), len(bs))
        for k, b in enumerate(fb):
            h = md5(b)
            if h in seen:
                continue
            seen[h] = (f, k)
            todo.append((f, k, b))
    node = base.node_bin()
    assert node, 'no Qoder Node binary found for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    tmp = os.path.join(HERE, 'tmp')
    if not os.path.isdir(tmp):
        os.mkdir(tmp)
    shared = len(todo)
    for f, k, b in todo:
        p = os.path.join(tmp, '_gate1220_%s_%d.js' % (re.sub(r'\W+', '_', f), k))
        io.open(p, 'w', encoding='utf-8', newline='\n').write(b)
        try:
            r = subprocess.run([node, '--check', p], env=env, capture_output=True, text=True)
            assert r.returncode == 0, '%s: node --check block %d\n%s' % (f, k, (r.stderr or '')[-1200:])
        finally:
            if os.path.exists(p):
                os.remove(p)
    return len(bs), shared


def check_internal_carried():
    """The internal build is master + its own VCH/AFP/WPV + VSHOWN; none of that may move in this round."""
    old, new = head(FILES[3]), read(FILES[3])
    for name in INTERNAL_CONSTS:
        a, b = DOC.dig(old, name), DOC.dig(new, name)
        assert a == b, 'the internal build %s payload drifted in a payload round that never touched it' % name
    assert re.search(r'const VSHOWN = true;', new) and re.search(r'const VSHOWN = false;', read(FILES[0]))
    return {n: len(json.dumps(DOC.dig(new, n), sort_keys=True)) for n in INTERNAL_CONSTS}


def check_docs():
    """The round's own record must match the bytes being published, not a plan written before them."""
    md = read('_refresh/SOURCES.md').replace(CRLF, '\n')
    assert md.count(DOC.SECTION.strip()) == 1, 'the 20-Dec section is not in SOURCES.md exactly once'
    d = json.loads(read('_refresh/sources.json').replace(CRLF, '\n'))
    m = d['manual']
    assert m['trig']['note'].startswith(DOC.prose_trig()), 'sources.json trig note is not the derived prose'
    assert m['ctran']['note'].startswith(DOC.prose_ct()), 'sources.json ctran note is not the derived prose'
    assert m['cday']['note'].startswith(DOC.prose_zd()), 'sources.json cday note is not the derived prose'
    assert DOC.F_STAMP['want'] in m['cday']['note'], 'the documented stamp is not the installed one'
    # SOURCES.md is the only place the reversed range may appear: it is quoted there as the defect that was fixed.
    assert DOC.F_STAMP['rev'] in md and DOC.F_STAMP['want'] in md, 'the read-stamp correction is not documented'
    assert DOC.F_STAMP['rev'] not in read('_refresh/sources.json'), 'sources.json records the stamp as installed'
    return len(DOC.SECTION), md.count('## The 20-Dec round')


def main():
    texts, sizes, md5s, rep = {}, {}, {}, {}
    for f in FILES:
        raw = read(f)
        assert CRLF in raw and raw.replace(CRLF, '').count('\n') == 0, '%s: bare LF present' % f
        b = raw.encode('utf-8')
        texts[f], md5s[f], sizes[f] = raw, md5(b), (len(raw), len(b))
        rep[f] = check_payloads(f, raw)
        print('OK %-40s %11d chars %11d bytes  %d district trigger rows, %d filed spots, day ceiling %d'
              % (f, len(raw), len(b), rep[f]['drows'], rep[f]['filed'], rep[f]['days']))
    trio = [md5s[f] for f in FILES[:3]]
    assert len(set(trio)) == 1, 'the three clones differ: %s' % trio
    assert md5s[FILES[3]] != md5s[FILES[0]], 'the internal build is a byte clone - VSHOWN/payloads lost'
    blocks, checked = check_unique_blocks(texts)
    carried = check_internal_carried()
    nsec, nhead = check_docs()
    for rel in ('version.txt', os.path.join('public', 'version.txt')):
        v = read(rel)
        assert STAMP in v, '%s does not carry the new stamp' % rel
        line = [x for x in v.split(CRLF) if STAMP in x]
        assert line and '..' not in line[0], '%s note carries a doubled full stop: %r' % (rel, line[:1])
        assert line[0].endswith('PKT'), '%s note lost its Timestamp refresh clause' % rel
        print('OK %-40s %d lines, last: %s' % (rel, len(v.split(CRLF)) - 1,
                                               line[0][:96].encode('ascii', 'replace').decode()))
    print('clones identical:', trio[0][:12])
    print('internal payloads carried from HEAD:', json.dumps(carried, sort_keys=True))
    print('script blocks %d, distinct blocks syntax-checked %d' % (blocks, checked))
    print('SOURCES.md section %d chars, 20-Dec headings %d' % (nsec, nhead))
    print('GATE PASSED - 4 variants at %s: TRIG %d UC rows / %d flags over %d district rows in %d tables, '
          'CTRAN %d spots of %d filed through day %d (%s children), NDZD %s recorded on %s of %s UC rows with '
          '%s covered withheld as a floor; SBC and the 17-Dec 19:55 day grid held unchanged'
          % (STAMP, DOC.F_TRIG['uc'], DOC.F_TRIG['flags'], rep[FILES[0]]['drows'], DOC.F_TRIG['tabs_n'],
             rep[FILES[0]]['filed'], DOC.F_CT['spots'], rep[FILES[0]]['days'], DOC.fmt(DOC.F_CT['filed']),
             DOC.fmt(DOC.F_ZD['rec']), DOC.fmt(DOC.F_ZD['fil']), DOC.fmt(DOC.F_ZD['n']),
             DOC.fmt(DOC.F_ZD['cov'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
