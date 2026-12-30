r"""Detailed-analysis Word export, second follow-up (30-Dec-2026), master only.

patch_da7_1230.py moved the roll-up level into daFileName because the province download was
called detailed_analysis_province_ABOTABAD_BAJOUR_BANNU_plus34_…docx.  Grepping the call sites
afterwards showed daFileName has exactly one caller - the Word button.  The workbook and the deck
each rebuild the same string inline over scopeSlug(), so on a division or a custom scope the three
files that describe one view arrive under two different names, and the province pair still carries
three district names plus "plus34" where the reader needs the word KP.

Fix: both call sites call daFileName(F,ext).  Nothing else about the name changes - level, the
"NIDNov2026"-style through- clause and the stamp date all come from the same functions, so the
extension is the only argument.

Usage: python _refresh/patch_da8_1230.py [--dry-run]
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '..', 'index.html')


def nl(s):
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def rep(v, old, new, label):
    o, n = nl(old), nl(new)
    v.require(v.count(o) == 1, '%s: anchor found %d times (expected 1)' % (label, v.count(o)))
    v.require(o != n, '%s: replacement is a no-op' % label)
    v.text = v.text.replace(o, n)
    v.changes.append(label)


OLD = ("    var fn='detailed_analysis_'+F.meta.level+'_'+scopeSlug(F)+'_through_'"
       "+F.epi.lastFull.replace(/\\s+/g,'')+'_'+stampDate()+'.%s';")
NEW = "    var fn=daFileName(F,'%s');"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    v = dashpatch.Variant(MASTER, 'index.html')

    v.require('function daFileName(F,ext){' in v.text, 'pdax names: daFileName missing')
    for ext in ('xlsx', 'pptx'):
        rep(v, OLD % ext, NEW % ext,
            'pdax names: the %s export takes the Word file-name rule' % ext)

    dashpatch.assert_crlf(v)

    for c in v.changes:
        print('   +', c)
    print('chars: %.3f -> %.3f M (%+d)'
          % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    print('inline names left:', v.text.count("'detailed_analysis_'+F.meta.level"))
    print('daFileName callers:', v.text.count('=daFileName(F,') + v.text.count(',daFileName(F,'))
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
