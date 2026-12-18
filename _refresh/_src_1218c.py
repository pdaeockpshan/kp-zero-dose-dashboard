# -*- coding: utf-8 -*-
"""Fix the campaign deck's covered-dash attribution, 18-Dec-2026.

Owner instruction for this round, verbatim: "kindly check the summary sheets downloaded in
c:/downloads for zero dose reported and covered for NID DEC-2026".

Why this patch exists. The 18-Dec read installed NID Dec 2026 recorded 50,159 into NDZD and
ADV.r[43], and the covered column of 283 was deliberately withheld from the round figure because
the export writes 0 wherever a district has not filed. ADV.src and decZdNote say exactly that.
But the register deck says the opposite: the province KPI caption, the province scope line, the
province "Total:" line, the "How to read" Covered card and the division/district footnote all
attribute the covered dash to the source not having reported yet ("covered not yet reported" /
"no covered figure yet"), and the on-screen Recorded & Covered chart title claims it unconditionally.
One slide carries both the dash sentence and "the export writes 0 wherever a district has not
filed it", so the deck contradicts itself out loud. This round is about reported AND covered, so
the surfaces have to agree.

What changes. Summary-sourced rounds (ADV.sm) get "covered not installed as a round figure",
which is true whether the column is missing or filed-then-withheld; rounds whose source simply has
no covered column keep the old "covered not yet reported", so nothing is overstated the other way.
The chart title spans a whole selection, so it drops the cause and states only "no covered figure
installed". The How to read Covered card for the campaign NDZD actually holds names the filed column
with figures derived at run time from decZdSum() under the page scope - never typed, so a narrower
scope or a later read cannot leave a stale number behind, and it only speaks when that scope still
carries a filing UC. The all-rounds deck's typed "for SNID Nov 2026" becomes a derived list of the
2026 rounds in scope that carry no installed covered figure.

What does NOT change, on purpose. No covered share, not-covered count, district ranking or
per-district covered number is produced from the 283 anywhere: a district showing 0 has not filed,
it has not measured nil. Division and district slides therefore only stop lying; they do not print
the withheld column.

Scope limit, unchanged from the round: the owner named sources to check, not a publish. This script
touches index.html (the master) only. No push_master.py, no sync to the other three variants, no
commit, no push, no Pages.
"""

import glob
import io
import json
import os
import re
import subprocess
import sys

SRC = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
TMP = r"C:\Users\HD\.qoder\tmp"

# index.html writes the separators as JS escapes, so the anchors carry a literal backslash-u.
DASH = u'  \\u00b7  '
RSQUO = u'\\u2019'
EMDASH = u'\\u2014'

CARD_OLD = (u":'This round" + RSQUO + u"s export carries recorded children but no covered figure yet, "
            u"so the covered column is a dash and those children are not counted as uncovered in any share.')")
CARD_NEW = (u":(zd&&zd.covUc?("
            u"'This round" + RSQUO + "s export files '+fN(zd.cov)+' covered on '+zd.covUc+' of "
            u"'+fN(zd.n)+' UCs but writes 0 where a district has not filed, so it is not installed "
            u"as a round figure: a dash here is not a measured nil.'):(ADV.sm&&ADV.sm[camp]?"
            u"'This round" + RSQUO + "s export is a summary coverage export whose covered column is not "
            u"installed as a round figure, so the covered column is a dash and those children are not "
            u"counted as uncovered in any share.':'This round" + RSQUO + "s export carries recorded children "
            u"but no covered figure yet, so the covered column is a dash and those children are not counted "
            u"as uncovered in any share.')))")

WITHHELD = u'covered not installed as a round figure'

# Two typos landed on the first pass, both caught by node --check on the moved block rather than by
# any prose assert: the Covered card branch dropped the ')' that closed "rr.adv>=0?(" (the nested
# ternary consumed it), and the province total line closed the +' covered (' literal with a ) but no
# quote.  Both fixes are applied to the installed bytes here rather than re-running the patch, so the
# payload round of this round stays untouched.
REPAIRS = [
    ("card close paren",
     u"as uncovered in any share.')):'No same-round coverage figure exists",
     u"as uncovered in any share.'))):'No same-round coverage figure exists"),
    ("total line quote",
     u"pcol(pct(pt.cov,pt.covRep))+'):(ADV.sm&&ADV.sm[camp]?'" + WITHHELD,
     u"pcol(pct(pt.cov,pt.covRep))+')':(ADV.sm&&ADV.sm[camp]?'" + WITHHELD),
]

# (label, old, new)
EDITS = [
    ("province KPI caption",
     u"?(pt.covUc?'covered in the same round':'covered not yet reported'):'covered in the same round'",
     u"?(pt.covUc?'covered in the same round':(ADV.sm&&ADV.sm[camp]?'" + WITHHELD +
     u"':'covered not yet reported')):'covered in the same round'"),

    ("province scope line",
     u"(ADV.sm&&ADV.sm[camp]?'covered not yet reported" + DASH + "':",
     u"(ADV.sm&&ADV.sm[camp]?'" + WITHHELD + DASH + "':"),

    ("province total line",
     u"(pt.covUc?fN(pt.cov)+' covered ('+pcol(pct(pt.cov,pt.covRep))+')':'covered not yet reported')",
     u"(pt.covUc?fN(pt.cov)+' covered ('+pcol(pct(pt.cov,pt.covRep))+')':(ADV.sm&&ADV.sm[camp]?'" +
     WITHHELD + u"':'covered not yet reported'))"),

    ("how to read, Covered card", CARD_OLD, CARD_NEW),

    ("division and district footnote",
     u":'no covered figure yet')+' in '+camp+'.'",
     u":(ADV.sm&&ADV.sm[camp]?'" + WITHHELD + u"':'no covered figure yet'))+' in '+camp+'.'"),

    ("all-rounds total line",
     u":'but no covered figure yet for the newest round in this total.'",
     u":'but no round-level covered figure is installed for the newest round in this total.'"),

    ("all-rounds 2026 line",
     u":'covered not yet reported for SNID Nov 2026.'",
     u":'no covered figure installed for '+(nc26.length?nc26.join(' / '):'the 2026 rounds here')+'.'"),

    ("Recorded and Covered chart title",
     u")+' " + EMDASH + u" covered not yet reported'}",
     u")+(multi?' " + EMDASH + u" no covered figure installed in this selection':' " + EMDASH +
     u" no covered figure installed for this round')}"),

    ("the helper, beside decZdNote",
     u"function novCampIdx(){",
     u"/* The deck builder lives in a later script block than the register, and the round it prints "
     u"decides whether the withheld covered column may be named at all, so the register publishes "
     u"itself as a scope-filtered function instead of the deck reaching for NDZD by hand. */\n"
     u"function zdHold(c){return c===NDZD.label?decZdSum():null;}\n"
     u"function novCampIdx(){"),

    ("bind the register once per deck",
     u"  'The zero-dose validation register carries no rows for this round, so validated is a dash.';",
     u"  'The zero-dose validation register carries no rows for this round, so validated is a dash.';\n"
     u"  var zd=zdHold(camp);"),

    ("derive the 2026 no-covered list",
     u"var nAdv=rows.filter(function(r){return r.adv>=0;}).length;\n  var lines=[];",
     u"var nAdv=rows.filter(function(r){return r.adv>=0;}).length;\n"
     u"  var nc26=rows.filter(function(r){return r.y===2026&&r.adv>=0&&!r.covUc;})"
     u".map(function(r){return r.n;});\n"
     u"  var lines=[];"),
]


def crlf(text):
    return text.replace('\n', '\r\n')


def one(s, old, new, label):
    n = s.count(old)
    assert n == 1, '%s: anchor found %d times, expected 1' % (label, n)
    return s.replace(old, new)


def register(js):
    """The premise of this patch, read out of the finished bytes rather than assumed."""
    dec = json.JSONDecoder()
    m = re.search(r'const NDZD\s*=\s*', js)
    assert m, 'NDZD is gone from the master'
    nd, _ = dec.raw_decode(js[m.end():m.end() + 8000000])
    cov = [x for x in nd['r'] if x[3]]
    assert nd['label'] == 'NID Dec 2026' and nd['day'] == 7, (nd['label'], nd['day'])
    assert (sum(x[1] for x in nd['r']), sum(x[3] for x in cov), len(cov), len(nd['r'])) == (50159, 283, 30, 1402)
    m = re.search(r'const ADV\s*=\s*', js)
    adv, _ = dec.raw_decode(js[m.end():m.end() + 8000000])
    assert sorted(adv['sm']) == ['NID Dec 2026', 'SNID Nov 2026'], sorted(adv['sm'])
    assert all(x[2] is None for x in adv['r'][43]), 'ADV.r[43] covered is no longer null'
    camp = [c['n'] for c in adv['c']]
    assert camp.index('NID Dec 2026') == 43, camp.index('NID Dec 2026')
    return nd


def blocks(s):
    return [m.group(1) for m in re.finditer(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', s, re.S)]


def node_bin():
    for pat in (r'C:\Users\HD\.qoder-versions\*\Qoder.exe',
                r'C:\Users\HD\AppData\Local\.qoder-versions\*\Qoder.exe',
                r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\*\Qoder.exe'):
        for cand in sorted(glob.glob(pat)):
            if os.path.exists(cand):
                return cand
    return None


def syntax_gate(text):
    node = node_bin()
    assert node, 'no Qoder Node binary found for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    bs = blocks(text)
    moved = [k for k, b in enumerate(bs) if 'zdHold' in b or 'nc26' in b or WITHHELD in b]
    assert moved, 'no script block carries the patch'
    for k in moved:
        p = os.path.join(TMP, '_deck_1218c_%d.js' % k)
        io.open(p, 'w', encoding='utf-8', newline='\n').write(bs[k])
        r = subprocess.run([node, '--check', p], env=env, capture_output=True, text=True)
        if r.returncode:
            print('node --check FAILED block %d\n%s' % (k, (r.stderr or '')[:1200]))
            return 1
        print('node --check block %d OK (%d chars)' % (k, len(bs[k])))
        os.remove(p)
    return 0


def proof(s):
    """Every claim this patch made about the finished bytes, re-checked on whatever is on disk."""
    assert s.count(u'covered not yet reported') == 2, s.count(u'covered not yet reported')
    assert s.count(u'no covered figure yet') == 2, s.count(u'no covered figure yet')
    assert u"for SNID Nov 2026.'" not in s, 'the typed 2026 campaign label survived'
    assert s.count(WITHHELD) == 4, s.count(WITHHELD)
    assert s.count(u'no covered figure installed') == 3, s.count(u'no covered figure installed')
    assert s.count(u'zd&&zd.covUc') == 1 and s.count(u'var zd=zdHold(camp);') == 1
    register(s)


def main():
    if '--repair' in sys.argv:
        s = io.open(SRC, encoding='utf-8', newline='').read()
        assert s.count('\r\n') == s.count('\n'), 'index.html stopped being pure CRLF'
        n0 = len(s)
        for label, bug, fix in REPAIRS:
            if bug in s:
                s = one(s, bug, fix, label)
                print('repaired: %s' % label)
        for label, bug, fix in REPAIRS:
            assert s.count(bug) == 0 and s.count(fix) == 1, 'repair left %s unresolved' % label
        io.open(SRC, 'w', encoding='utf-8', newline='').write(s)
        back = io.open(SRC, encoding='utf-8', newline='').read()
        assert back == s, 'the bytes written are not the bytes proved'
        assert back.count('\r\n') == back.count('\n'), 'CRLF discipline broken'
        print('repairs written (%d -> %d chars)' % (n0, len(back)))
        rc = syntax_gate(back)
        proof(back)
        print('deck attribution gate %s' % ('OK' if rc == 0 else 'FAILED'))
        return rc

    if '--gate' in sys.argv:
        s = io.open(SRC, encoding='utf-8', newline='').read()
        assert s.count('\r\n') == s.count('\n'), 'index.html stopped being pure CRLF'
        proof(s)
        print('installed state proved at %d chars' % len(s))
        rc = syntax_gate(s)
        print('deck attribution gate %s' % ('OK' if rc == 0 else 'FAILED'))
        return rc

    apply = '--apply' in sys.argv
    s = io.open(SRC, encoding='utf-8', newline='').read()
    assert s.count('\r\n') == s.count('\n'), 'index.html stopped being pure CRLF'
    n0 = len(s)
    assert 'zdHold' not in s and 'nc26' not in s, 'this patch is already installed'
    register(s)

    stale0 = s.count(u'covered not yet reported')
    dash0 = s.count(u'no covered figure yet')
    pre = {label: s.count(crlf(old) if '\n' in old else old) for label, old, new in EDITS}
    bad = {k: v for k, v in pre.items() if v != 1}
    assert not bad, 'anchor pre-check: %s' % bad

    for label, old, new in EDITS:
        s = one(s, crlf(old) if '\n' in old else old, crlf(new) if '\n' in new else new, label)

    # two sites name the withholding cause, two keep the old claim as a fallback for rounds whose
    # source has no covered column at all, so the stale count falls by exactly the three that go away.
    assert s.count(u'covered not yet reported') == stale0 - 3, \
        'expected 3 fewer stale claims, got %d -> %d' % (stale0, s.count(u'covered not yet reported'))
    assert s.count(u'no covered figure yet') == dash0 - 1, \
        'expected 1 fewer stale claim, got %d -> %d' % (dash0, s.count(u'no covered figure yet'))
    assert u"for SNID Nov 2026.'" not in s, 'the typed 2026 campaign label survived'
    assert s.count(WITHHELD) == 4, s.count(WITHHELD)
    assert s.count(u'no covered figure installed') == 3, s.count(u'no covered figure installed')
    assert s.count(u"zd&&zd.covUc") == 1 and s.count(u"var zd=zdHold(camp);") == 1

    print('anchors %d/%d in index.html (%d -> %d chars); stale claims %d -> %d, %d -> %d'
          % (len(EDITS), len(EDITS), n0, len(s), stale0, s.count(u'covered not yet reported'),
             dash0, s.count(u'no covered figure yet')))
    if not apply:
        print('dry run - nothing written.  re-run with --apply')
        return 0

    io.open(SRC, 'w', encoding='utf-8', newline='').write(s)
    back = io.open(SRC, encoding='utf-8', newline='').read()
    assert back == s, 'the bytes written are not the bytes proved'
    assert back.count('\r\n') == back.count('\n'), 'CRLF discipline broken'
    register(back)

    node = node_bin()
    assert node, 'no Qoder Node binary found for the syntax gate'
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    bs = blocks(back)
    moved = [k for k, b in enumerate(bs) if 'zdHold' in b or 'nc26' in b or WITHHELD in b]
    assert moved, 'no script block carries the patch'
    for k in moved:
        p = os.path.join(TMP, '_deck_1218c_%d.js' % k)
        io.open(p, 'w', encoding='utf-8', newline='\n').write(bs[k])
        r = subprocess.run([node, '--check', p], env=env, capture_output=True, text=True)
        if r.returncode:
            print('node --check FAILED block %d\n%s' % (k, (r.stderr or '')[:1200]))
            return 1
        print('node --check block %d OK (%d chars)' % (k, len(bs[k])))
        os.remove(p)
    print('index.html deck attribution patched and byte-verified')
    print('held locally: no push_master.py, no sync to the other three variants, no commit, no push')
    return 0


if __name__ == '__main__':
    sys.exit(main())
