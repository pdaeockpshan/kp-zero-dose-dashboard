# -*- coding: utf-8 -*-
"""Point manual.cday's scan fields at the two instruments the entry now spans.

_src_1218.py re-vintaged the prose for the 18-Dec-2026 NID Dec-26 read, but two mechanical fields still
described only one instrument: `patterns` watched `Export_tbl_controlroom*.csv` alone and `portal` named the
control-room export first with NDZD trailing.  Since _ndzd_1218.py, NDZD is cut from the portal UC-wise summary
sheet (`summary_NID DEC 26_*.xls`) while CDLIVE/NDCOV stay on the control-room CSV, so `refresh.py status`
printed a newest-file line for cday that could not see the register's own source - the next round would have had
to remember to look for it by hand.

Safe because a manual entry's patterns drive display only: refresh.py status:146 calls source_line() for the
"newest :" line, while payload_would_change() / extract() run only on the auto rows.  Nothing here changes a
payload, and the owner's words for this round named sources to check, not a publish, so push_master.py, git and
Pages stay out of scope.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sources.json')

OLD_PORTAL = (u"IDIMS > NID December 2026 district\u2013UC daily control-room export (CSV) for CDLIVE / NDCOV; "
              u"EOC portal summary-reported-coverage UC-wise view for NDZD - both read as exports or read-only DOM, "
              u"never fetched with the owner's session by an external tool")
NEW_PORTAL = (u"two instruments, one entry: IDIMS > NID December 2026 district\u2013UC daily control-room export "
              u"(CSV) feeds CDLIVE / NDCOV, and the EOC portal summary-reported-coverage export at UC grain "
              u"(summary_NID DEC 26_<date>_<time>.xls, read 18-Dec-2026 for NDZD and ADV.r[43]) feeds the "
              u"register - both read as exports or read-only DOM, never fetched with the owner's session by an "
              u"external tool")

OLD_PAT = json.dumps([u"Export_tbl_controlroom*.csv"], ensure_ascii=False)[1:-1]
NEW_PAT = (json.dumps([u"Export_tbl_controlroom*.csv", u"summary_NID DEC 26*.xls"], ensure_ascii=False)
           [1:-1])


def one(s, old, new, label):
    n = s.count(old)
    assert n == 1, '%s: anchor found %d times, expected 1' % (label, n)
    assert new not in s, label + ': already installed'
    return s.replace(old, new)


def main():
    apply = '--apply' in sys.argv
    s = io.open(SRC, encoding='utf-8', newline='').read()
    assert s.count('\r\n') == s.count('\n'), 'sources.json stopped being pure CRLF'
    d0 = json.loads(s)
    assert u'summary_NID DEC 26*.xls' not in s and u'summary_NID DEC 26_<date>_<time>.xls' not in s, \
        'already installed'
    assert '50,159' in s, 'run _src_1218.py first - this patch only makes sense on the re-vintaged file'

    # the pattern anchor is the cday array only; prove no other entry shares it before a bare replace
    holders = [('%s.%s' % (sec, k)) for sec in ('auto', 'manual') for k, v in d0[sec].items()
               if isinstance(v.get('patterns'), list) and v['patterns'] == [u'Export_tbl_controlroom*.csv']]
    assert holders == ['manual.cday'], 'the CSV-only pattern list is not unique: %s' % holders

    s = one(s, OLD_PORTAL, NEW_PORTAL, 'manual.cday.portal')
    s = one(s, OLD_PAT, NEW_PAT, 'manual.cday.patterns')

    d = json.loads(s)
    cd = d['manual']['cday']
    assert cd['patterns'] == [u'Export_tbl_controlroom*.csv', u'summary_NID DEC 26*.xls'], cd['patterns']
    assert cd['const'] == ['CDLIVE', 'NDCOV', 'NDZD'] and 'summary_NID DEC 26' in cd['portal']
    assert d['auto']['adv']['patterns'] == ['advance_reports_*.xls*', 'summary_*.xls*'], 'auto.adv patterns drifted'

    # only the two intended fields moved, in cday and nowhere else
    for sec in ('auto', 'manual'):
        for k in d0[sec]:
            for f in d0[sec][k]:
                if (sec, k, f) in {('manual', 'cday', 'portal'), ('manual', 'cday', 'patterns')}:
                    continue
                assert d0[sec][k][f] == d[sec][k][f], 'untouched field moved: %s.%s.%s' % (sec, k, f)

    print('anchors 2/2; %d -> %d chars' % (len(io.open(SRC, encoding='utf-8', newline='').read()), len(s)))
    if not apply:
        print('dry run - nothing written.  re-run with --apply')
        return 0
    io.open(SRC, 'w', encoding='utf-8', newline='').write(s)
    again = io.open(SRC, encoding='utf-8', newline='').read()
    assert again == s and json.loads(again) and again.count('\r\n') == again.count('\n')
    print('manual.cday now scans both instruments')
    print('held locally: no push_master.py, no commit, no push')
    return 0


if __name__ == '__main__':
    sys.exit(main())
