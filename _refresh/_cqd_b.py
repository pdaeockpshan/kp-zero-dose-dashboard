# -*- coding: utf-8 -*-
"""Stage B (21-Dec-2026): restate the concluded-round wording in the campaign sections.

Why: the campaign overview labelled two rounds "SNID NOV 2026 Day 4 reading" and "NID DEC 2026 Day 5
reading", which reads as if a single day were covered. #602 proved both reads are cumulative
round-to-date, and both rounds have concluded (stage A re-based the figures onto the close-out
exports). So the day-N keys come out of the payload, and every consumer that claimed "campaign day N
/ as of / so far / under way / still filing / mid-round" for a concluded round is restated.

The anchor/replacement pairs live in _cqd_b_edits.json so no quoting layer sits between the dashboard
text and this script. In that JSON a real em dash is written as the character itself; the literal
backslash-u text inside the dashboard's own JS strings is written as \\u2014.

Guards:
  * CQ.meta keeps its provenance keys (read, closed, admRead, icmRead, src) and loses only day/asof.
  * The new cqLive(lab) helper replaces cqMeta(lab) only where a branch means "this round is still
    running", so a future live round still prints its campaign day. cpostLive and the deck Status row
    keep that live path on purpose - a closed round simply cannot reach it.
  * The NID Dec-26 caption is rebuilt from NDCOV.src/NDCOV.sub, which stage A already re-based on the
    20-Dec close-out read, instead of restating an HH059+NA+refusals derivation that no longer
    describes where the column came from.
Run with --apply to write; without it the stage only reports.
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import CRLF, CAP, get, one, put, run  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
EDITS = json.load(open(os.path.join(HERE, '_cqd_b_edits.json'), encoding='utf-8'))
HELPER = "const cqAdm=lab=>{const C=cqCamp(lab); return C?((CQ.adm||{})[C.v]||null):null;};"
LIVE = "const cqLive=lab=>{const M=cqMeta(lab); return M&&!M.closed?M:null;};"


def payloads(s):
    cq = get(s, 'CQ')
    meta = cq['meta']
    assert sorted(meta) == ['DEC-26-1', 'NOV-26-1'], sorted(meta)
    for v, want in (('NOV-26-1', 4), ('DEC-26-1', 5)):
        m = meta[v]
        assert m['day'] == want, (v, m['day'])
        assert m.get('closed') and m.get('read') and m.get('admRead') and m.get('start'), v
        del m['day']
        del m['asof']
    s = put(s, 'CQ', cq)

    nd = get(s, 'NDCOV')
    assert nd['day'] == 5 and 'closed' not in nd, nd.get('day')
    assert nd['hh'] == 1 and len(nd['d']) == 37, (nd['hh'], len(nd['d']))
    assert sum(1 for r in nd['d'] if not r[4]) == 0, 'a district row carries no vaccinated figure'
    assert (nd['src'] or '').startswith('EOC portal summary coverage export'), (nd['src'] or '')[:44]
    assert 'Concluded round' in (nd['sub'] or ''), (nd['sub'] or '')[:44]
    del nd['day']
    # the close date is read from the campaign meta, never typed in here
    nd['closed'] = get(s, 'CQ')['meta']['DEC-26-1']['closed']
    assert nd['closed'] == '2026-12-18', nd['closed']
    return put(s, 'NDCOV', nd)


def sweep(s, rep):
    """List every .day/.asof read that survives on the campaign-section variables."""
    pat = re.compile(r"\b(?:C|MT|MR|AM|SM|MM|M|cps|nd)\.(?:day|asof)\b|CQ\.meta\[[^\]]+\]\.(?:day|asof)")
    for i, t in enumerate(s.split(CRLF), 1):
        if pat.search(t):
            rep.write(u'SURVIVOR %6d| %s\n' % (i, t if len(t) < 230 else t[:230] + u' ...'))


def main(s):
    s = payloads(s)
    s = one(s, HELPER, HELPER + CRLF + LIVE, 'cqLive helper')

    rep = io.StringIO()
    rep.write(u'#### stage B edits, in order\n')
    for e in EDITS:
        n = s.count(e['old'])
        assert n == e['cnt'], '%s: anchor found %d times, expected %d' % (e['label'], n, e['cnt'])
        # the new-not-present guard keeps a stage from double-applying, but it is meaningless for a
        # replacement that is a plain subset of the anchor it replaces (the count assert carries it)
        if e.get('newguard', True):
            assert e['new'] not in s, e['label'] + ': the replacement already exists'
        s = s.replace(e['old'], e['new'])
        rep.write(u'%-32s %d ok\n' % (e['label'], n))

    cq = get(s, 'CQ')
    nd = get(s, 'NDCOV')
    for v in ('NOV-26-1', 'DEC-26-1'):
        assert 'day' not in cq['meta'][v] and 'asof' not in cq['meta'][v], v
        assert cq['meta'][v]['closed'] and cq['meta'][v]['read'], v
    assert 'day' not in nd and nd['closed'] == '2026-12-18', nd.get('closed')
    rep.write(u'\n#### payload after\nCQ.meta=%s\nNDCOV closed=%r read=%r rows=%d\n'
              % (json.dumps({k: sorted(v) for k, v in cq['meta'].items()}), nd['closed'], nd['read'], len(nd['d'])))
    rep.write(u'\n#### surviving .day/.asof reads (expected: cpostLive + deck live fallback only)\n')
    sweep(s, rep)
    open(os.path.join(CAP, 'stageb_report.txt'), 'wb').write(rep.getvalue().encode('utf-8'))
    print('[b-wording] %d edits applied, report written' % len(EDITS))
    return s


run('b-wording', main)
