import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp
import srcutil

P = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
v = dp.Variant(P, 'index.html')
dp.assert_crlf(v)
s = v.text
n = 0

def R(old, new, cnt=1):
    global s, n
    assert s.count(old) == cnt, (old[:70], s.count(old), cnt)
    s = s.replace(old, new)
    n += 1

R("so coverage, gaps and ratings follow SNID Sept-26 as the latest campaign.",
  "so coverage, gaps and ratings follow SNID Sept-26 as the latest campaign on this page (SNID Nov-26's own covered return is read at UC grain on the zero-dose overview and the Recorded &amp; Covered pages).")

R("Nothing here is reconciled or confirmed by the following round (SNID Nov-26 has not run).",
  "Nothing here is reconciled or confirmed by a later round; these are the rounds' own self-reported returns.")

R("its zero-dose covered figure is the post-campaign return still awaited, and its validation return of 07-Dec-2026 is in",
  "its zero-dose recorded and covered figures are in at UC grain from the 09-Dec-2026 summary coverage export (self-reported, not yet confirmed by a later round), and its validation return of 07-Dec-2026 is in")

R("Coverage % is SNID Sept-26, the latest campaign with a province-wide covered figure;",
  "Coverage % is SNID Nov-26, the latest campaign with a province-wide covered figure;")

R("SNID Nov-26 is in on its own reported zero-dose return; its covered figure is a post-campaign return and is still awaited.",
  "SNID Nov-26 is in on its own recorded and covered zero-dose figures \u2014 both at UC grain from the 09-Dec-2026 summary coverage export, self-reported for the round.")

R("its province-wide covered figure is a post-campaign return still awaited,",
  "its province-wide recorded and covered figures are in at UC grain from the 09-Dec-2026 summary coverage export,")

R(" Nov is therefore compared on reported ZDs only, and Sept remains the last measured coverage.", "")

R("SNID Nov-26 recorded zero dose is in; its digitization return",
  "SNID Nov-26 recorded and covered zero dose are in; its digitization return")

R("its province-wide covered figure is a post-campaign return awaited, LQAS is in",
  "its province-wide recorded and covered figures are at UC grain from the 09-Dec-2026 summary coverage export, LQAS is in")

R("how many were covered during the same round, straight from the IDIMS advance reports.",
  "how many were covered during the same round \u2014 from the IDIMS advance reports for the earlier rounds, and for SNID Nov 2026 from its own 09-Dec-2026 UC-wise summary coverage export.")

R('var CAV=(function(){var v=(typeof novValAgg===\'function\')?novValAgg():null;return "Caveat: SNID Nov-26 has no covered figure yet \u2014 it is read on its UC target, LQAS and still-missed returns; its validation return of 07-Dec-2026 is in ("+(v?(Math.round(v.p*10)/10).toFixed(1)+\'% of \'+fmt(v.n)+\' checked children confirmed vaccinated\':\'no records\')+"). Sept-26 coverage is the round\'s own self-reported export, not yet confirmed.";})();',
  'var CAV=(function(){var v=(typeof novValAgg===\'function\')?novValAgg():null;var z=(typeof novzdAgg===\'function\')?novzdAgg():null;return "Caveat: SNID Nov-26 recorded and covered figures are its own UC-wise return of 09-Dec-2026"+(z&&z.cov!=null?(\' (\'+fmt(z.cov)+\' covered of \'+fmt(z.rep)+\' recorded, self-reported, not yet confirmed by a later round)\'):\' (self-reported, not yet confirmed by a later round)\')+"; its validation return of 07-Dec-2026 is in ("+(v?(Math.round(v.p*10)/10).toFixed(1)+\'% of \'+fmt(v.n)+\' checked children confirmed vaccinated\':\'no records\')+"). Sept-26 coverage is the round\'s own self-reported export, not yet confirmed.";})();')

R('var CAV=\'Caveat: SNID Nov-26 has no covered figure yet \u2014 its coverage is read on the UC target, with LQAS and still-missed returns; its validation return of 07-Dec-2026 is in (\'+P1(NVA?NVA.p:null)+\' of \'+N(NVA?NVA.n:null)+\' checked children confirmed vaccinated). Sept-26 coverage is the round\\\'s own self-reported export, not confirmed.\';',
  'var CAV=\'Caveat: SNID Nov-26 recorded and covered figures are its own UC-wise return of 09-Dec-2026 \u2014 read at UC grain, self-reported and not yet confirmed by a later round; its validation return of 07-Dec-2026 is in (\'+P1(NVA?NVA.p:null)+\' of \'+N(NVA?NVA.n:null)+\' checked children confirmed vaccinated). Sept-26 coverage is the round\\\'s own self-reported export, not confirmed.\';')

R("'The December round is the first chance to establish a covered figure that a later round can confirm.'",
  "'The next round that files its own covered return is what would confirm it.'")

R("Sept-26, the last measured round, covered ", "Sept-26 covered ", 2)

R("el('bS').innerHTML=tn('z','Covered',zl.p==null?'\u2013':zl.p.toFixed(1)+'%')",
  "const nzB=(typeof novzdAgg==='function')?novzdAgg():null;const cvB=(nzB&&nzB.p!=null)?nzB.p:zl.p;el('bS').innerHTML=tn('z','Covered',cvB==null?'\u2013':cvB.toFixed(1)+'%')")

R("bs('bHZ',pc(z['p'+cK]));", "const nzHZ=(typeof novzdAgg==='function')?novzdAgg():null;bs('bHZ',nzHZ&&nzHZ.p!=null?pc(nzHZ.p):pc(z['p'+cK]));", 2)

R("hz:pc(z['p'+cK]),", "hz:(nzHZ&&nzHZ.p!=null)?pc(nzHZ.p):pc(z['p'+cK]),", 2)

assert '\r\n' not in s.replace('\r\n', ''), 'stray CR'
srcutil.write_text(P, s)
print('OK patch_round_1209_prose %d replacements, %d chars' % (n, len(s)))
