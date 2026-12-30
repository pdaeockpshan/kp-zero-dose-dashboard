r"""Restore section 5's AFP block, which has been silently empty in every detailed-analysis report.

The figures round (patch_da9_1230.py) added an AFP chart to section 5 and it did not appear on the
province sheet.  Tracing it: daSurv builds the per-year AFP rows by calling afpdSum(SC.keys, y) inside
a try/catch that skips the year on a throw - and afpdSum indexes AFPD.dy by the master's own spelling
("WAZIR-S Lower", "WAZIR-S Upper", no "BAR SWAT" at all), while the detailed-analysis scope keys are
upper case.  Three of the 37 districts therefore threw, which killed every year, which left
F.surv.afp.years = [] and made the whole block - the pane table, the workbook "AFP master" sheet, the
deck surveillance slide and the new figure - render nothing.  Proven in the browser, not inferred:
afpdSum(["WAZIR-S LOWER"],2026) throws "Cannot read properties of undefined (reading '4')" because
AFPD.dy["WAZIR-S LOWER"] is undefined, while AFPD.dy["WAZIR-S Lower"] has all five year rows.

Fix at the facts layer so all four consumers recover from one change:

  * match the scope keys to the master's spelling on the upper-case form, so WAZIR-S Lower/Upper are
    counted;
  * keep BAR SWAT out of the sum - the master genuinely has no row for it, and inventing one would be
    worse than a smaller denominator;
  * carry nd / nScope / absent on the facts object and say so in the gaps register and under the pane
    table, because a total that sums 36 districts must not wear a 37-district label.

A district the register does not carry is disclosed, never drawn as zero - the same rule the figures
follow for empty rounds and feedback-less trigger tables.

Usage: python _refresh/patch_da10_1230.py [--dry-run]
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
    """anchors are authored LF in this file; land them on whatever the target file uses"""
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


FACTS_OLD = """  if(typeof AFPD!=='undefined'&&AFPD&&AFPD.dy){
    var per=[];
    (AFPD.yrs||[]).forEach(function(y){
      var a=null;try{a=afpdSum(SC.keys,y);}catch(e){return;}
"""
FACTS_NEW = """  if(typeof AFPD!=='undefined'&&AFPD&&AFPD.dy){
    /* the master keys districts by its own spelling ("WAZIR-S Lower") and the scope keys are upper
       case, so an unmatched district throws inside afpdSum and the catch above drops the whole year -
       match on the upper-case form, sum only what the master carries, and report the rest as absent */
    var AFU={};Object.keys(AFPD.dy).forEach(function(k){AFU[String(k).toUpperCase()]=k;});
    var AFM=SC.keys.map(function(d){return AFU[String(d).toUpperCase()]||null;});
    var aUse=AFM.filter(Boolean),aNo=SC.keys.filter(function(d,i){return !AFM[i];});
    var per=[];
    (AFPD.yrs||[]).forEach(function(y){
      var a=null;try{a=afpdSum(aUse,y);}catch(e){return;}
"""

RET_OLD = "    out.afp={asof:AFPD.asof,onset:AFPD.onset,src:AFPD.src,years:per,keys:AFPD.k};\n"
RET_NEW = ("    out.afp={asof:AFPD.asof,onset:AFPD.onset,src:AFPD.src,years:per,keys:AFPD.k,\n"
           "      nd:aUse.length,nScope:SC.keys.length,absent:aNo};\n")

GAPS_OLD = ("  if(F.surv.afp)g.push('AFP figures are the master database entered to '+dmy(F.surv.afp.asof)+', onset through '"
            "+dmy(F.surv.afp.onset)+', summed across '+M.nd+' district row'+(M.nd===1?'':'s')+'. The UC-linked line list "
            "on the surveillance tab is an older separately dated snapshot and is not mixed in here.');\n")
GAPS_NEW = """  if(F.surv.afp){
    var AA=F.surv.afp,AN=(AA.absent||[]).map(function(d){return DNAME(d);});
    g.push('AFP figures are the master database entered to '+dmy(AA.asof)+', onset through '+dmy(AA.onset)+
      ', summed across '+(AA.nd===AA.nScope?'all '+N_(AA.nScope):N_(AA.nd)+' of the '+N_(AA.nScope))+
      ' district'+(AA.nScope===1?'':'s')+' in scope'+
      (AN.length?' — the master carries no row for '+AN.join(', ')+', so '+(AN.length===1?'it sits':'they sit')+
       ' outside these figures rather than being counted as zero':'')+
      '. The UC-linked line list on the surveillance tab is an older separately dated snapshot and is not mixed in here.');
  }
"""

PANE_OLD = ("      '<div class=\"da-blk\"><h4>AFP master database, '+H_(F.meta.name)+'</h4>'+table(aH,aRows,'da-sm')+'</div>'+\n")
PANE_NEW = ("      '<div class=\"da-blk\"><h4>AFP master database, '+H_(F.meta.name)+'</h4>'+table(aH,aRows,'da-sm')+\n"
            "        ((A.absent||[]).length?'<p class=\"da-rl\">Summed across '+N_(A.nd)+' of the '+N_(A.nScope)+\n"
            "          ' districts in scope; the master has no row for '+H_((A.absent||[]).map(function(d){return DNAME(d);}).join(', '))+\n"
            "          ', so those sit outside these figures rather than reading as zero.</p>':'')+\n"
            "        (!aRows.length?'<p class=\"da-rl\">No AFP master year row reached this scope.</p>':'')+'</div>'+\n")

CAP_OLD = ("      N_(Y.reduce(function(a,y){return a+(y.zd||0);},0))+' of them in a zero-dose child. The year-wise district '+\n"
           "      'detail sits on the Surveillance tab.'});\n")
CAP_NEW = ("      N_(Y.reduce(function(a,y){return a+(y.zd||0);},0))+' of them in a zero-dose child. Summed across '+\n"
           "      (A.nd===A.nScope||A.nd==null?'the '+N_(A.nScope||0)+' district'+((A.nScope||0)===1?'':'s')+' in scope':\n"
           "       N_(A.nd)+' of the '+N_(A.nScope)+' districts in scope, the master carrying no row for '+\n"
           "       (A.absent||[]).map(function(d){return DNAME(d);}).join(', '))+\n"
           "      '. The year-wise district detail sits on the Surveillance tab.'});\n")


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
    rep(v, FACTS_OLD, FACTS_NEW, 'daSurv: scope keys matched to the AFP master spelling')
    rep(v, RET_OLD, RET_NEW, 'daSurv: AFP facts carry the grain they were summed at')
    rep(v, GAPS_OLD, GAPS_NEW, 'gaps register: the AFP line states the districts actually summed')
    rep(v, PANE_OLD, PANE_NEW, 'section 5: the AFP table repeats the grain under itself')
    # the figure module lives in da_figs.js AND as the embedded copy push_master carries into the
    # build, so the caption edit has to land in both or the two sources drift apart
    rep(v, CAP_OLD, CAP_NEW, 'embedded daFigAfp: caption states the district grain of the sum')

    dashpatch.assert_crlf(v)
    v.require('var A=(F.surv||{}).afp||{}' in v.text, 'index.html: embedded A is not the afp object')
    v.require(has(v, CAP_NEW) == 1, 'index.html: embedded caption not written')

    f = Plain(FIGS, 'da_figs.js')
    rep(f, CAP_OLD, CAP_NEW, 'daFigAfp: caption states the district grain of the sum')
    f.require('var A=(F.surv||{}).afp||{}' in f.text, 'daFigAfp: A is not the afp object')
    f.require(f.count(CAP_NEW) == 1, 'da_figs.js: caption not written')
    # both copies of the module must end up byte-identical for this function
    i1 = v.text.index('function daFigAfp(F){')
    i2 = f.text.index('function daFigAfp(F){')
    e1 = v.text.index('function daFigEs(F){', i1)
    e2 = f.text.index('function daFigEs(F){', i2)
    tail = lambda s: s[s.index('\n'):].replace('\r\n', '\n')
    v.require(tail(v.text[i1:e1]) == tail(f.text[i2:e2]),
              'the two daFigAfp copies no longer agree')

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
