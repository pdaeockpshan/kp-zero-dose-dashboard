"""EPI month dropdown: list the newest month first.

The select is filled from EMETA.months, an ascending archive, so 2023 sat at the
top and Nov 2026 at the bottom. The control now lists newest -> oldest with the
year-to-date option still on top. Value handling is unchanged (options are keyed
by month string).

Usage: python _refresh/patch_epi_month_order.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

OLD = ")</option>'+(EMETA.months||[]).map(m=>'<option value=\"'+m.mo+'\">'"
NEW = ")</option>'+(EMETA.months||[]).slice().reverse().map(m=>'<option value=\"'+m.mo+'\">'"


def main():
    cfg, vs = dashpatch.load_variants()
    for v in vs:
        n = v.count(OLD)
        v.require(n == 1, 'emSel option list found %d times' % n)
        v.text = v.text.replace(OLD, NEW)
        dashpatch.assert_crlf(v)
        v.changes.append('EPI month options newest-first')
        print('%s: %s' % (v.rel, '; '.join(v.changes)))
    dashpatch.check_identical(cfg, vs)
    dashpatch.write_variants(vs)
    print('OK epi_month_order')


if __name__ == '__main__':
    main()
