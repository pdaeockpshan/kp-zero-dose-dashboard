r"""Stop two South Waziristan districts from being reported as trigger-free.

patch_da10_1230.py fixed the AFP master's district keys; this is the identical defect in the
control-room trigger register, and it is worse, because the AFP one only emptied a block while this
one states something false.  daTrig builds the scope column with `x.d[d]`, where `d` is the upper-case
detailed-analysis key, but TRIG keys districts on the portal's own spelling - "WAZIR-S Lower",
"WAZIR-S Upper", "WAZIR-N".  "WAZIR-N" happens to survive; the two Subaya districts never match, so
their rows drop out of every one of the six tables and nothing downstream notices.

Measured from the TRIG const embedded in this build (37 districts, Dikhan division = DIKHAN +
WAZIR-S Lower + WAZIR-S Upper):

  table      scope column prints     register carries
  mpqa        3 flags on 3 UCs       11 flags on 11 UCs
  icm        35 flags on 32 UCs      106 flags on 86 UCs
  admin       0                      33 flags on 33 UCs
  mcov        0                      1 flag on 1 UC
  stillna     0                      2 flags on 2 UCs

so the Dikhan division report understates five of its six trigger registers, and selecting Waziristan
(Lower) or (Upper) alone puts "No trigger of any type fires inside this scope on this snapshot" on a
sheet the reader hands a DC - against registers holding 11 MPQA flags and 43 ICM flags for the lower
district, and 28 ICM plus 23 admin plus 2 still-NA for the upper one.  North Waziristan reads correctly
only because its key is already upper case.

Three changes, all at the facts layer so the pane, the Word section, the workbook "Triggers" sheet,
the deck slide and the figure recover from one edit:

  * match the scope keys to the register on the upper-case form, exactly as the AFP master is matched;
  * carry on the facts object which districts in scope appear in no table at all, and say so in the
    gaps register and under the trigger table - Chitral Lower left the portal page entirely on the
    29-Dec re-read, and a total summed over 36 districts must not wear a 37-district label;
  * the no-flags line can no longer claim a clean round.  The portal lists only councils that met a
    rule, so a district absent from all six tables is either genuinely clear or was never queued, and
    the payload cannot tell them apart.  It now reads as nothing flagged on the day queried.

Verified in the browser on Dikhan division, both Subaya districts, the province and Chitral Lower.
Usage: python _refresh/patch_da12_1230.py [--dry-run]
"""
import argparse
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
    v.require(o != n, '%s: replacement is a no-op' % (label))
    v.text = v.text.replace(o, n)
    v.changes.append(label)


def has(v, s):
    return v.text.count(norm(s, getattr(v, 'eol', '\r\n')))


LOOK_OLD = """  var K=kset(SC.keys);
  var t=TRIG.t.map(function(x){
    var s=[0,0,0,0],per=[];
    SC.keys.forEach(function(d){
      var a=x.d&&x.d[d];if(!a)return;
"""
LOOK_NEW = """  var K=kset(SC.keys);
  /* the portal keys districts on its own spelling ("WAZIR-S Lower") and the scope keys are upper
     case, so an exact lookup dropped both Subaya districts out of every table and reported them as
     trigger-free - match on the upper-case form, as the AFP master is matched.  ON records which
     districts the snapshot carries a flagged council for, so a district that never appears on the
     page is disclosed rather than counted as clear. */
  var ON={};
  var t=TRIG.t.map(function(x){
    var XD={};Object.keys(x.d||{}).forEach(function(k){
      var u=String(k).toUpperCase();XD[u]=x.d[k];ON[u]=1;});
    var s=[0,0,0,0],per=[];
    SC.keys.forEach(function(d){
      var a=XD[String(d).toUpperCase()];if(!a)return;
"""

RET_OLD = """  return {asof:TRIG.asof,day:TRIG.day,uc:TRIG.uc,scopeNote:TRIG.scopeNote,src:TRIG.src,t:t,
    fbIds:t.filter(function(x){return x.fb;}).map(function(x){return x.id;}),missing:false};
"""
RET_NEW = """  var off=SC.keys.filter(function(d){return !ON[String(d).toUpperCase()];});
  return {asof:TRIG.asof,day:TRIG.day,uc:TRIG.uc,scopeNote:TRIG.scopeNote,src:TRIG.src,t:t,
    fbIds:t.filter(function(x){return x.fb;}).map(function(x){return x.id;}),
    nOn:SC.keys.length-off.length,nScope:SC.keys.length,off:off,missing:false};
"""

PANE_OLD = """      '<p class="da-ok">No trigger of any type fires inside this scope on this snapshot.</p>'));
"""
PANE_NEW = """      (T.nOn?'<p class="da-ok">No council in this scope carries a flag on this snapshot.</p>'
        :'<p class="da-rl">No council in this scope appears on any of the six tables read '+dmy(T.asof)+
          ', so this sheet lists no triggers for it. A portal row is a council that met a rule, so a district '+
          'the snapshot never queued is an absent register — it is not a round proved clean.</p>')+
      ((T.off||[]).length?'<p class="da-rl">The register carries a flagged council for '+N_(T.nOn)+' of the '+
        N_(T.nScope)+' district'+(T.nScope===1?'':'s')+' in scope; '+
        H_((T.off||[]).map(function(d){return DNAME(d);}).join(', '))+
        ((T.off||[]).length===1?' appears':' appear')+' in none of the six tables on this read, so '+(
          (T.off||[]).length===1?'it sits':'they sit')+' outside these counts rather than reading as clear.</p>':'')));
"""

GAPS_OLD = """  g.push('Readiness and micro-plan figures are the last filed returns, not a live feed: MPQA read '+dmy(MPQAH.asof)+', trigger snapshot '+dmy((F.trig.asof||''))+'. A round with no filed return shows a dash, never a zero.');
"""
GAPS_NEW = """  g.push('Readiness and micro-plan figures are the last filed returns, not a live feed: MPQA read '+dmy(MPQAH.asof)+', trigger snapshot '+dmy((F.trig.asof||''))+'. A round with no filed return shows a dash, never a zero.');
  if(F.trig&&!F.trig.missing&&(F.trig.off||[]).length)g.push('Control-room triggers: the '+dmy(F.trig.asof)+
    ' read carries a flagged council for '+N_(F.trig.nOn)+' of the '+N_(F.trig.nScope)+' district'+
    (F.trig.nScope===1?'':'s')+' in scope — '+
    (F.trig.off||[]).map(function(d){return DNAME(d);}).join(', ')+
    ((F.trig.off||[]).length===1?' appears':' appear')+' in none of the six tables. The portal lists only councils '+
    'that met a rule, so an absent district is a register this snapshot never queued, not a district proved free '+
    'of triggers. The six scope columns are summed over the '+N_(F.trig.nOn)+' district'+
    (F.trig.nOn===1?'s in scope that appear on the page':' in scope that appears on the page')+'.');
"""

CAP_OLD = """      ' Read '+dmy(T.asof)+', day '+N_(T.day)+', '+N_(T.uc)+' UC rows on the register; province-wide the same '+
"""
CAP_NEW = """      ' Read '+dmy(T.asof)+', day '+N_(T.day)+', '+N_(T.uc)+' UC rows on the register; '+
      ((T.off||[]).length?'no council in scope appears on any of the six tables for '+
        (T.off||[]).map(function(d){return DNAME(d);}).join(', ')+', which is a register this read never queued '+
        'rather than a district proved free of triggers; ':'')+
      'province-wide the same '+
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    v = dashpatch.Variant(MASTER, 'index.html')
    rep(v, LOOK_OLD, LOOK_NEW, 'daTrig: scope keys matched to the trigger register spelling')
    rep(v, RET_OLD, RET_NEW, 'daTrig: facts carry the districts the snapshot never queued')
    rep(v, PANE_OLD, PANE_NEW, 'section 7: no-flags reads as an absent register, never a clean round')
    rep(v, GAPS_OLD, GAPS_NEW, 'gaps register: the trigger grain names the districts summed')
    rep(v, CAP_OLD, CAP_NEW, 'embedded daFigTrig: caption states the off-register districts')

    dashpatch.assert_crlf(v)

    f = dashpatch.Variant(FIGS, 'da_figs.js')
    f.eol = '\n'
    f.require(f.text.count('\r\n') == 0, 'da_figs.js is no longer LF-only')
    rep(f, CAP_OLD, CAP_NEW, 'daFigTrig: caption states the off-register districts')

    for c in v.changes:
        print('   +', c)
    for c in f.changes:
        print('   +', c, '(da_figs.js)')
    print('index.html chars: %.3f -> %.3f M (%+d)' % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    print('da_figs.js chars: %d -> %d (%+d)' % (len(f.orig), len(f.text), f.delta()))

    # the two caption copies must not drift: da_figs.js is the authored source, index.html carries an
    # embedded twin that push_master.py propagates into the internal build
    v.require(has(v, CAP_NEW), 'index.html: embedded caption not written')
    f.require(has(f, CAP_NEW), 'da_figs.js: caption not written')
    i1 = v.text.index(norm('function daFigTrig(F){', '\r\n'))
    i2 = f.text.index('function daFigTrig(F){')
    e1 = v.text.index(norm('var DA_TOP=', '\r\n'))
    e2 = f.text.index('var DA_TOP=')
    tail = lambda s: s[s.index('\n'):].replace('\r\n', '\n')
    v.require(tail(v.text[i1:e1]) == tail(f.text[i2:e2]), 'the two daFigTrig copies no longer agree')

    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    dashpatch.write_variants([f])
    print('WROTE', v.path)
    print('WROTE', f.path)


if __name__ == '__main__':
    main()
