r"""Make the trigger sheet's own cells agree with the sentence written under them.

patch_da12_1230.py matched the scope keys to the register's spelling, so Dikhan division and both
Subaya districts now read their real flags, and it taught the facts object which districts the
snapshot never queued.  Two defects survived that patch, both found by driving the pane afterwards:

  * the gaps sentence pluralised backwards: the province read printed "summed over the 36 district
    in scope that appears on the page".  The branches were swapped.
  * the six scope columns still printed 0 for a scope no district of which appears on the read.
    Selecting Chitral Lower alone - it left the portal page on the 29-Dec re-read - produced six rows
    of "0 / 0 / 0" above a paragraph saying the district appears in none of the six tables.  The
    paragraph was right and the table contradicted it, which is the exact failure the figure rules
    were written against: an unmeasured register must not read as a zero.

The columns are dashes for one condition only: `nOn===0`, no district in scope appears on any table.
A district missing from one table while present in another was queued and simply had nothing to
report, so that zero stays - Dikhan division's still-refusing row is a genuine 0, not a gap.
Applied to the three places the scope figures are re-emitted: the pane table, the workbook "Triggers"
sheet and the deck slide.  The Word report scrapes the rendered pane, so it recovers with the first.
Usage: python _refresh/patch_da12b_1230.py [--dry-run]
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '..', 'index.html')
DASH = u'–'


def norm(s, eol):
    return s.replace('\r\n', '\n').replace('\n', eol)


def rep(v, old, new, label):
    eol = getattr(v, 'eol', '\r\n')
    o, n = norm(old, eol), norm(new, eol)
    v.require(v.count(o) == 1, '%s: anchor found %d times (expected 1)' % (label, v.count(o)))
    v.require(o != n, '%s: replacement is a no-op' % (label))
    v.text = v.text.replace(o, n)
    v.changes.append(label)


GAP_OLD = """    'of triggers. The six scope columns are summed over the '+N_(F.trig.nOn)+' district'+
    (F.trig.nOn===1?'s in scope that appear on the page':' in scope that appears on the page')+'.');
"""
GAP_NEW = """    'of triggers. '+(F.trig.nOn
      ?'The six scope columns are summed over the '+N_(F.trig.nOn)+' district'+
        (F.trig.nOn===1?' in scope that appears on the page':'s in scope that appear on the page')+'.'
      :'No district in scope appears on that read, so none of the six scope columns carries a summed figure.'));
"""

PANE_OLD = """  var rows=T.t.map(function(x){
    return ['<b>'+H_(x.l)+'</b> <small class="da-src">'+H_(x.camp)+'</small>',H_(x.rule),
      cnt(x.scope[0])+' <small class="da-src">'+H_(x.cols[0])+'</small>',
      cnt(x.scope[1])+' <small class="da-src">'+H_(x.cols[1])+'</small>',
      cnt(x.scope[2]),
      x.fb?cnt(x.scope[3]):'<span class="da-dim">no feedback field</span>',
"""
PANE_NEW = """  /* the scope columns count flags raised by councils this read carried.  When no district in scope
     appears on any of the six tables there is nothing to sum, so the cells dash rather than print the
     0 that would read as a round proved clean.  A district absent from one table but present in
     another was queued and had nothing to report - that zero is a figure and stays. */
  var noR=!T.nOn,D='<span class="da-dim">\\u2013</span>';
  var rows=T.t.map(function(x){
    return ['<b>'+H_(x.l)+'</b> <small class="da-src">'+H_(x.camp)+'</small>',H_(x.rule),
      (noR?D:cnt(x.scope[0]))+' <small class="da-src">'+H_(x.cols[0])+'</small>',
      (noR?D:cnt(x.scope[1]))+' <small class="da-src">'+H_(x.cols[1])+'</small>',
      noR?D:cnt(x.scope[2]),
      x.fb?(noR?D:cnt(x.scope[3])):'<span class="da-dim">no feedback field</span>',
"""

BOOK_OLD = """      rows:F.trig.t.map(function(x){return [x.l,x.camp,x.rule,x.cols[0],x.scope[0],x.cols[1],x.scope[1],
        x.scope[2],x.fb?x.scope[3]:'no feedback field',x.tot?x.tot[2]:null];})});
"""
BOOK_NEW = """      /* an empty cell, never a 0, when no district in scope appears on the read */
      rows:F.trig.t.map(function(x){var on=!!F.trig.nOn;
        return [x.l,x.camp,x.rule,x.cols[0],on?x.scope[0]:null,x.cols[1],on?x.scope[1]:null,
          on?x.scope[2]:null,x.fb?(on?x.scope[3]:null):'no feedback field',x.tot?x.tot[2]:null];})});
"""

DECK_OLD = """    (F.trig.t||[]).map(function(x){return [x.l,String(x.rule).slice(0,46),
      String(x.cols[0]).slice(0,24)+' = '+N_(x.scope[0]),String(x.cols[1]).slice(0,24)+' = '+N_(x.scope[1]),
      N_(x.scope[2]),x.fb?N_(x.scope[3]):'no field',"""
DECK_NEW = """    (F.trig.t||[]).map(function(x){var on=!!F.trig.nOn;return [x.l,String(x.rule).slice(0,46),
      String(x.cols[0]).slice(0,24)+' = '+(on?N_(x.scope[0]):'not on this read'),
      String(x.cols[1]).slice(0,24)+' = '+(on?N_(x.scope[1]):'not on this read'),
      on?N_(x.scope[2]):'\\u2013',x.fb?(on?N_(x.scope[3]):'\\u2013'):'no field',"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    v = dashpatch.Variant(MASTER, 'index.html')
    rep(v, GAP_OLD, GAP_NEW, 'gaps register: the summed-over clause agrees with its own number')
    rep(v, PANE_OLD, PANE_NEW, 'section 7: scope columns dash for a scope the read never queued')
    rep(v, BOOK_OLD, BOOK_NEW, 'workbook Triggers sheet: empty cells, not zeros')
    rep(v, DECK_OLD, DECK_NEW, 'deck trigger slide: not on this read')
    dashpatch.assert_crlf(v)

    print('   anchors:', DASH in v.text)
    for c in v.changes:
        print('   +', c)
    print('index.html chars: %.3f -> %.3f M (%+d)' % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    v.require(v.count('var noR=!T.nOn') == 1, 'pane guard written more than once')
    v.require(v.count('!!F.trig.nOn') == 2, 'workbook and deck guards both expected')
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
