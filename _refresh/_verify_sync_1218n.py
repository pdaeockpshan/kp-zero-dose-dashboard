# -*- coding: utf-8 -*-
"""Gate the four 18-Dec-2026 22:58 builds before committing the recorded-zero disclosure.

Owner instructions for the round, verbatim: "check the Bannu 101 zeros issue first", then "publish".

Why this gate exists.  The round changed the master's prose and added one derived helper, so the
sync is a structural one and all four variants now carry new bytes.  The claim being published is a
negative one - 101 of the 1,402 NDZD UC rows read 0 because the return has not arrived, so recorded
50,159 is a floor - and a half-synced round is the exact failure mode: the master discloses it, the
served page still tells a district that a 0 is a measured nil.  So every marker below, the NDZD
premises and the syntax of each moved block are proved on the written files, not on index.html alone.

Also proved: the previous round's covered-attribution wording survives (this patch must not undo it),
the two shipped typos stay repaired, the dead UCREG join stays removed, and the internal build still
carries its own VCH / AFP / WPV payloads and VSHOWN switch.
"""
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
import _src_1218c as base  # noqa: E402

FILES = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']
CRLF = '\r\n'
STAMP = '18-Dec-2026 22:58'
ZD = 'function zdHold(c){if(c!==NDZD.label)return null;const x=decZdSum(),g=decZdGap();'

# (needle, expected count per file, why it matters)
COUNTS = [
    ('function decZdGap()', 1, 'the derived zero-count helper'),
    (ZD, 1, 'zdHold merges the gap helper onto the object the deck already reads'),
    ('decZdGapTxt', 2, 'the definition plus its call site'),
    ('gZero', 9, 'the scalar every disclosure surface branches on'),
    ('which this export also writes for a UC whose return has not arrived', 1,
     'the deck subtitle that replaced the false register claim'),
    ('stands as a floor', 2, 'ADV.src plus the deck notes both label 50,159 a floor'),
    ('an absent return rather than a nil', 2, 'the notes sentence, punctuation repaired'),
    ('writing 0', 2, 'the home tile and the sync strip name the zeros'),
    ('covered not installed as a round figure', 4,
     "the previous round's covered attribution, which this patch must not undo"),
    ("as uncovered in any share.')))", 1, "the Covered card branch's repaired close paren"),
    ("pcol(pct(pt.cov,pt.covRep))+')':(ADV.sm", 1, "the Total line's repaired literal quote"),
]
ABSENT = [
    ('in the register filed', 'the division/district subtitle claims register filing again'),
    ("for SNID Nov 2026.'", 'the all-rounds 2026 line is back to a typed campaign list'),
    ('gTgt:null', 'the unreachable register join is back'),
    ('if(g.gTgt)', 'a deck surface divides by a target the source does not support'),
    ('o.gTgt=', 'the helper recomputes a register target'),
    ('try{const K=UCREG.k', 'block 0 reaches into the UC Register IIFE again'),
    ("as uncovered in any share.')):'No same-round", 'the Covered card branch is a parenthesis short'),
    ("pcol(pct(pt.cov,pt.covRep))+'):(ADV.sm", "the Total line lost its quote again"),
]
INTERNAL_CONSTS = ['VCH', 'AFP', 'WPV']
NDZD_WANT = ('NID Dec 2026', 7, 50159, 283, 30, 1402, 1301, 37, 2, '18-Dec-2026 18:41-18:42 PKT')


def dig(s, name):
    m = re.search(r'const %s\s*=\s*' % name, s)
    assert m, 'const %s is gone' % name
    return json.JSONDecoder().raw_decode(s[m.end():m.end() + 8000000])[0]


def check_prose(f, s):
    for needle, want, why in COUNTS:
        got = s.count(needle)
        assert got == want, '%s: %r x%d, want %d (%s)' % (f, needle[:52], got, want, why)
    for needle, why in ABSENT:
        assert needle not in s, '%s: %s - %r survived' % (f, why, needle[:52])
    assert s.count(STAMP) >= 1, '%s: stamp %s not present' % (f, STAMP)

    nd = dig(s, 'NDZD')
    adv = dig(s, 'ADV')
    rows = nd['r']
    cov = [x for x in rows if x[3]]
    got = (nd['label'], nd['day'], sum(x[1] for x in rows), sum(x[3] for x in cov), len(cov),
           len(rows), sum(1 for x in rows if x[1]), len(set(x[2][:3] for x in rows)),
           len(set(x[2][:3] for x in cov)), nd['read'])
    assert got == NDZD_WANT, '%s:\n  NDZD got  %s\n  NDZD want %s' % (f, json.dumps(got), json.dumps(NDZD_WANT))
    zeros = [x for x in rows if not x[1]]
    assert len(zeros) == 101, '%s: %d zero rows, want 101' % (f, len(zeros))
    zd = {}
    for x in zeros:
        zd[x[2][:3]] = zd.get(x[2][:3], 0) + 1
    assert sum(zd.values()) == 101 and len(zd) == 13, '%s: zeros spread over %d districts' % (f, len(zd))

    # The helper counts districts that carry a zero, not every district in the read.
    assert 'byD[r.d]=(byD[r.d]||0)+1' in s, '%s: gDists no longer self-initialises' % f
    assert 'const all=decZdRows(),z=all.filter(r=>!r.rD)' in s, '%s: the zero filter moved' % f

    assert sorted(adv['sm']) == ['NID Dec 2026', 'SNID Nov 2026'], '%s: ADV.sm = %s' % (f, adv['sm'])
    i = [c['n'] for c in adv['c']].index('NID Dec 2026')
    assert all(x[2] is None for x in adv['r'][i]), '%s: the withheld covered column leaked into ADV' % f
    return (len(zeros), len(zd))


def check_blocks(f, text):
    bs = base.blocks(text)
    moved = [k for k, b in enumerate(bs) if 'decZdGap' in b or 'zdHold' in b]
    assert moved, '%s: no script block carries the patch' % f
    node = base.node_bin()
    assert node, 'no Qoder Node binary found for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    tmp = os.path.join(HERE, 'tmp')
    if not os.path.isdir(tmp):
        os.mkdir(tmp)
    for k in moved:
        p = os.path.join(tmp, '_gate1218n_%s_%d.js' % (re.sub(r'\W+', '_', f), k))
        io.open(p, 'w', encoding='utf-8', newline='\n').write(bs[k])
        try:
            r = subprocess.run([node, '--check', p], env=env, capture_output=True, text=True)
            assert r.returncode == 0, '%s: node --check block %d\n%s' % (f, k, (r.stderr or '')[:1200])
        finally:
            os.remove(p)
    return [len(bs[k]) for k in moved]


def head(path):
    r = subprocess.run(['git', '-C', REPO, 'show', 'HEAD:' + path], capture_output=True)
    assert r.returncode == 0, 'git show HEAD:%s failed' % path
    return r.stdout.decode('utf-8')


def check_internal_carried():
    """The internal build is master + its own VCH/AFP/WPV + VSHOWN; none of that may move here."""
    old = head(FILES[3])
    new = io.open(os.path.join(REPO, FILES[3]), encoding='utf-8', newline='').read()
    for name in INTERNAL_CONSTS:
        a = re.search(r'const %s\s*=\s*' % name, old)
        b = re.search(r'const %s\s*=\s*' % name, new)
        assert a and b, 'const %s missing from one of the two internal builds' % name
        ta = json.JSONDecoder().raw_decode(old[a.end():a.end() + 40000000])[0]
        tb = json.JSONDecoder().raw_decode(new[b.end():b.end() + 40000000])[0]
        assert ta == tb, 'the internal build %s payload drifted in a prose-only round' % name
    assert new.count('VSHOWN') >= old.count('VSHOWN'), 'the internal VSHOWN switch changed'
    return {n: len(json.dumps(dig(new, n), sort_keys=True)) for n in INTERNAL_CONSTS}


def main():
    md5, sizes = {}, {}
    for f in FILES:
        raw = io.open(os.path.join(REPO, f.replace('/', os.sep)), encoding='utf-8', newline='').read()
        assert CRLF in raw and raw.replace(CRLF, '').count('\n') == 0, '%s: bare LF present' % f
        b = raw.encode('utf-8')
        md5[f], sizes[f] = hashlib.md5(b).hexdigest(), (len(raw), len(b))
        z, zd = check_prose(f, raw)
        blocks = check_blocks(f, raw)
        print('OK %-40s %11d chars %11d bytes  50,159 on 1,402 rows, %d zeros over %d districts, '
              '283 covered withheld  blocks %s' % (f, len(raw), len(b), z, zd, blocks))
    trio = [md5[f] for f in FILES[:3]]
    assert len(set(trio)) == 1, 'the three clones differ: %s' % trio
    assert md5[FILES[3]] != md5[FILES[0]], 'the internal build is a byte clone - VSHOWN/payloads lost'
    carried = check_internal_carried()
    print('clones identical:', trio[0][:12])
    print('internal payloads carried from HEAD:', json.dumps(carried, sort_keys=True))
    v = io.open(os.path.join(REPO, 'version.txt'), encoding='utf-8', newline='').read()
    assert STAMP in v, 'version.txt does not carry the new stamp'
    pv = io.open(os.path.join(REPO, 'public', 'version.txt'), encoding='utf-8', newline='').read()
    assert STAMP in pv, 'public/version.txt does not carry the new stamp'
    line = [x for x in v.split(CRLF) if STAMP in x]
    assert line and '..' not in line[0], 'version note carries a doubled full stop: %r' % (line[:1],)
    print('version note:', line[0][:150].encode('ascii', 'replace').decode())
    print('GATE PASSED - 4 variants at %s, NID Dec 2026 recorded 50,159 disclosed as a floor '
          '(101 rows writing 0, 283 covered withheld)' % STAMP)
    return 0


if __name__ == '__main__':
    sys.exit(main())
