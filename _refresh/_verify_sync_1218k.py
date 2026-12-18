# -*- coding: utf-8 -*-
"""Gate the four 18-Dec-2026 21:47 builds before committing.

Owner instruction for the round, verbatim: "kindly check the summary sheets downloaded in
c:/downloads for zero dose reported and covered for NID DEC-2026", followed on 18-Dec by
"publish all the changes".

Why this gate exists. The round changed the master's *markup/JS prose*, not a payload, so it went
through push_master.py and all four variants now carry new bytes. The prose is the product here:
six surfaces had to stop attributing the NID Dec 2026 covered dash to "the source has not reported"
when ADV.src on the same slide says the column exists and writes 0 where a district has not filed.
A sync that lands the fix in the master but not in the served variant is exactly the failure this
script is for, so the marker counts, the payload premises and the syntax of the moved blocks are
proved on the written files, not on index.html alone.

What is proved, per file: pure CRLF, the new stamp, the withheld-column wording present the agreed
number of times and the two shipped typos (an unbalanced ')' and an unterminated literal) absent,
the NDZD/ADV premises that the patch was written against, node --check on every script block that
carries the patch, the three clones byte-identical, and the internal build still holding its own
VCH / AFP / WPV payloads and VSHOWN switch unchanged against HEAD.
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
import _src_1218c as patch  # noqa: E402

FILES = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']
CRLF = '\r\n'
STAMP = '18-Dec-2026 21:47'
WITHHELD = patch.WITHHELD

# (needle, expected count, why it matters)  counts are per file, whole document.
COUNTS = [
    (WITHHELD, 4, 'the summary-round attribution (KPI caption, scope line, Total line, footnote)'),
    (u'covered not yet reported', 2, 'the cause kept as fallback for rounds with no covered column'),
    (u'no covered figure yet', 2, 'the division/district fallback kept for non-summary rounds'),
    (u'no covered figure installed', 3, 'selection-level neutrality (chart title x2, all-rounds 2026 line)'),
    (u'zd&&zd.covUc', 1, 'the Covered card gate that stops a filtered scope printing a stale figure'),
    (u'function zdHold(c){return c===NDZD.label?decZdSum():null;}', 1, 'the run-time derivation helper'),
    (u'var zd=zdHold(camp);', 1, 'the bind the Covered card reads'),
    (u"as uncovered in any share.')))", 1, "the card branch's repaired close paren"),
    (u"pcol(pct(pt.cov,pt.covRep))+')':(ADV.sm", 1, "the Total line's repaired literal quote"),
]
# The two imbalances that shipped before the repair, plus the typed label this round made derived.
ABSENT = [
    (u"as uncovered in any share.')):'No same-round", 'the Covered card branch is a parenthesis short'),
    (u"pcol(pct(pt.cov,pt.covRep))+'):(ADV.sm", "the Total line closes +' covered (' without its quote"),
    (u"for SNID Nov 2026.'", 'the all-rounds 2026 line is back to a typed campaign list'),
]
INTERNAL_CONSTS = ['VCH', 'AFP', 'WPV']


def dig(s, name):
    m = re.search(r'const %s\s*=\s*' % name, s)
    assert m, 'const %s is gone' % name
    return json.JSONDecoder().raw_decode(s[m.end():m.end() + 8000000])[0]


def check_prose(f, s):
    for needle, want, why in COUNTS:
        got = s.count(needle)
        assert got == want, '%s: %r x%d, want %d (%s)' % (f, needle[:48], got, want, why)
    for needle, why in ABSENT:
        assert needle not in s, '%s: %s - %r survived' % (f, why, needle[:48])
    assert s.count(STAMP) >= 1, '%s: stamp %s not present' % (f, STAMP)
    nd = dig(s, 'NDZD')
    adv = dig(s, 'ADV')
    rows = nd['r']
    cov = [x for x in rows if x[3]]
    # NDZD rows are [seq, recorded, ucCode, covered]; the district is the UC code's first three digits,
    # which reproduces the 37-district / 2-covered-district counts proved on the live page this round.
    got = (nd['label'], nd['day'], sum(x[1] for x in rows), sum(x[3] for x in cov), len(cov),
           len(rows), sum(1 for x in rows if x[1]), len(set(x[2][:3] for x in rows)),
           len(set(x[2][:3] for x in cov)), nd['read'])
    want = ('NID Dec 2026', 7, 50159, 283, 30, 1402, 1301, 37, 2, '18-Dec-2026 18:41-18:42 PKT')
    assert got == want, '%s:\n  NDZD got  %s\n  NDZD want %s' % (f, json.dumps(got), json.dumps(want))
    assert sorted(adv['sm']) == ['NID Dec 2026', 'SNID Nov 2026'], '%s: ADV.sm = %s' % (f, adv['sm'])
    i = [c['n'] for c in adv['c']].index('NID Dec 2026')
    assert all(x[2] is None for x in adv['r'][i]), '%s: the withheld covered column leaked into ADV' % f
    return want


def check_blocks(f, text):
    bs = patch.blocks(text)
    moved = [k for k, b in enumerate(bs) if 'zdHold' in b or WITHHELD in b]
    assert moved, '%s: no script block carries the patch' % f
    node = patch.node_bin()
    assert node, 'no Qoder Node binary found for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    tmp = os.path.join(HERE, 'tmp')
    if not os.path.isdir(tmp):
        os.mkdir(tmp)
    for k in moved:
        p = os.path.join(tmp, '_gate1218k_%s_%d.js' % (re.sub(r'\W+', '_', f), k))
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
    """The internal build is master + its own VCH/AFP/WPV + VSHOWN; none of that may move this round."""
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
        w = check_prose(f, raw)
        blocks = check_blocks(f, raw)
        print('OK %-40s %11d chars %11d bytes  NDZD %s recorded on %d rows, %d filing, '
              '%d covered on %d UCs / %d districts  blocks %s' % (
                  f, len(raw), len(b), format(w[2], ','), w[5], w[6], w[3], w[4], w[8], blocks))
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
    print('version.txt head:', v.split(CRLF)[0][:120])
    print('GATE PASSED - 4 variants at %s, NID Dec 2026 recorded 50,159 on 1,402 rows with 283 covered withheld'
          % STAMP)
    return 0


if __name__ == '__main__':
    sys.exit(main())
