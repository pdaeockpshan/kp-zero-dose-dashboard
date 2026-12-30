r"""Stop an AFP-master district that the register does not carry from being drawn as a run of zeros.

patch_da10_1230.py restored the section-5 AFP block, and the province sheet is right: 36 districts
summed, labelled 36 of 37, Bar Swat disclosed.  But the guard was incomplete.  Selecting Bar Swat
alone leaves aUse empty, and afpdSum([],y) does not throw - it returns a row of zeros - so the sheet
printed five year rows of "0 AFP cases / 0 zero-dose cases" for a district the master simply has no
record for.  That is the failure the figure rules were written against: an absent register reads as a
dash or as no rows, never as a zero, and a reader would take "0 cases" as a district with no AFP.

Three changes, all downstream of one facts guard:

  * if no district in scope is carried, do not build the year rows at all.  daFigAfp's Y.length<2
    guard then drops the figure, the table body stays empty, and the workbook "AFP master" sheet and
    the deck slide fall back to their no-row branches on their own.
  * the gaps register states the absent-register case in its own sentence rather than as "summed
    across 0 of the 1 district".
  * the pane note and the figure caption agree in number ("it sits" / "they sit", "district" /
    "districts"), which the 36-of-37 province read exposed as "0 of the 1 districts ... those sit".

Verified in the browser on four scopes before and after.  Usage: python _refresh/patch_da11_1230.py [--dry-run]
"""
import argparse
import io
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '..', 'index.html')
FIGS = os.path.join(HERE, 'da_figs.js')


def norm(s, eol):
    return s.replace('\r\n', '\n').replace('\n', eol)


def rep(v, old, new, label):
    eol = getattr(v, 'eol', '\r\n')
    o, n = norm(old, eol), norm(new, eol)
    v.require(v.count(o) == 1, '%s: anchor found %d times (expected 1)' % (label, v.count(o)))
    v.require(o != n, '%s: replacement is a no-op' % label)
    v.text = v.text.replace(o, n)
    v.changes.append(label)


def has(v, s):
    return v.text.count(norm(s, getattr(v, 'eol', '\r\n')))


FACTS_OLD = """    var aUse=AFM.filter(Boolean),aNo=SC.keys.filter(function(d,i){return !AFM[i];});
    var per=[];
    (AFPD.yrs||[]).forEach(function(y){
"""
FACTS_NEW = """    var aUse=AFM.filter(Boolean),aNo=SC.keys.filter(function(d,i){return !AFM[i];});
    /* afpdSum([]) does not throw, it answers with zeros, so a scope the master does not carry at all
       would print five year rows of "0 AFP cases".  An absent register is no rows, never a zero. */
    var per=[];
    if(aUse.length)(AFPD.yrs||[]).forEach(function(y){
"""

GAPS_OLD = """    g.push('AFP figures are the master database entered to '+dmy(AA.asof)+', onset through '+dmy(AA.onset)+
      ', summed across '+(AA.nd===AA.nScope?'all '+N_(AA.nScope):N_(AA.nd)+' of the '+N_(AA.nScope))+
      ' district'+(AA.nScope===1?'':'s')+' in scope'+
      (AN.length?' — the master carries no row for '+AN.join(', ')+', so '+(AN.length===1?'it sits':'they sit')+
       ' outside these figures rather than being counted as zero':'')+
      '. The UC-linked line list on the surveillance tab is an older separately dated snapshot and is not mixed in here.');
"""
GAPS_NEW = """    g.push(AA.nd?
      ('AFP figures are the master database entered to '+dmy(AA.asof)+', onset through '+dmy(AA.onset)+
        ', summed across '+(AA.nd===AA.nScope?'all '+N_(AA.nScope):N_(AA.nd)+' of the '+N_(AA.nScope))+
        ' district'+(AA.nScope===1?'':'s')+' in scope'+
        (AN.length?' — the master carries no row for '+AN.join(', ')+', so '+(AN.length===1?'it sits':'they sit')+
         ' outside these figures rather than being counted as zero':'')+
        '. The UC-linked line list on the surveillance tab is an older separately dated snapshot and is not mixed in here.'):
      ('The AFP master database — entered to '+dmy(AA.asof)+', onset through '+dmy(AA.onset)+
        ' — carries no row for '+(AA.nScope===1?'this district':'any of the '+N_(AA.nScope)+' districts')+
        ' in scope, so this report shows no AFP cases, stool adequacy or zero-dose figures for it. '+
        'The register is absent here, which is not the same as a district reporting zero.'));
"""

PANE_OLD = """        ((A.absent||[]).length?'<p class="da-rl">Summed across '+N_(A.nd)+' of the '+N_(A.nScope)+
          ' districts in scope; the master has no row for '+H_((A.absent||[]).map(function(d){return DNAME(d);}).join(', '))+
          ', so those sit outside these figures rather than reading as zero.</p>':'')+
        (!aRows.length?'<p class="da-rl">No AFP master year row reached this scope.</p>':'')+'</div>'+
"""
PANE_NEW = """        ((A.nd&&(A.absent||[]).length)?'<p class="da-rl">Summed across '+N_(A.nd)+' of the '+N_(A.nScope)+
          ' district'+(A.nScope===1?'':'s')+' in scope; the master has no row for '+
          H_((A.absent||[]).map(function(d){return DNAME(d);}).join(', '))+
          ', so '+(A.absent.length===1?'it sits':'they sit')+' outside these figures rather than reading as zero.</p>':'')+
        (!aRows.length?'<p class="da-rl">The AFP master carries no row for '+
          (A.nScope===1?'this district':'any district in this scope')+', so no year is listed — '+
          'an absent register is not a zero.</p>':'')+'</div>'+
"""

CAP_OLD = """       N_(A.nd)+' of the '+N_(A.nScope)+' districts in scope, the master carrying no row for '+
"""
CAP_NEW = """       N_(A.nd)+' of the '+N_(A.nScope)+' district'+(A.nScope===1?'':'s')+' in scope, the master carrying no row for '+
"""


class Plain(object):
    """Variant-shaped shim for the LF-only source file."""

    eol = '\n'

    def __init__(self, path, rel):
        self.path = path
        self.rel = rel
        self.orig = io.open(path, 'r', encoding='utf-8', newline='').read()
        self.text = self.orig
        self.changes = []
        assert '\r\n' not in self.orig, '%s: expected an LF-only file' % rel

    def require(self, cond, msg):
        if not cond:
            raise AssertionError('%s: %s' % (self.rel, msg))

    def count(self, needle):
        return self.text.count(needle)

    def delta(self):
        return len(self.text) - len(self.orig)

    def write(self):
        io.open(self.path, 'w', encoding='utf-8', newline='').write(self.text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    v = dashpatch.Variant(MASTER, 'index.html')
    rep(v, FACTS_OLD, FACTS_NEW, 'daSurv: an uncarried scope builds no year rows, not rows of zeros')
    rep(v, GAPS_OLD, GAPS_NEW, 'gaps register: the absent-register case gets its own sentence')
    rep(v, PANE_OLD, PANE_NEW, 'section 5: the AFP notes agree in number')
    rep(v, CAP_OLD, CAP_NEW, 'embedded daFigAfp: caption agrees in number')

    dashpatch.assert_crlf(v)
    v.require(has(v, FACTS_NEW) == 1 and has(v, GAPS_NEW) == 1 and has(v, PANE_NEW) == 1, 'index.html: an edit did not land')

    f = Plain(FIGS, 'da_figs.js')
    rep(f, CAP_OLD, CAP_NEW, 'daFigAfp: caption agrees in number')
    f.require(has(f, CAP_NEW) == 1, 'da_figs.js: caption edit did not land')
    i1, i2 = v.text.index('function daFigAfp(F){'), f.text.index('function daFigAfp(F){')
    e1 = v.text.index('function daFigEs(F){', i1)
    e2 = f.text.index('function daFigEs(F){', i2)
    tail = lambda s: s[s.index('\n'):].replace('\r\n', '\n')
    v.require(tail(v.text[i1:e1]) == tail(f.text[i2:e2]), 'the two daFigAfp copies no longer agree')

    for c in v.changes:
        print('   +', c)
    for c in f.changes:
        print('   +', c, '(source copy)')
    print('index.html chars: %.3f -> %.3f M (%+d)' % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    print('da_figs.js chars: %d -> %d (%+d)' % (len(f.orig), len(f.text), f.delta()))
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    f.write()
    print('WROTE', v.path)
    print('WROTE', f.path)


if __name__ == '__main__':
    main()
