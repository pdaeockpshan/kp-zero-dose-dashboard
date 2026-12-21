# -*- coding: utf-8 -*-
"""Stage G3 (21-Dec-2026): make the Nov->Dec shared-UC comparison reconcile.

The bullet printed "414 UCs rising and 497 falling" on "972 UCs shared" - 61 UCs were neither, so the
split did not add up to the denominator it named.  Add the unchanged count, and drop UCs whose Nov
return is not a number from the comparison set first: rD > null coerces to rD > 0, which would have
scored an unreported Nov UC as a rise.
"""
import _cqd_lib as L

SET_OLD = "const DM=DX.rows.filter(r=>NVM[r.c]!=null), dSep=S_(DM,r=>NVM[r.c].rN), dDec=S_(DM,r=>r.rD), dUp=DM.filter(r=>r.rD>NVM[r.c].rN).length, dDn=DM.filter(r=>r.rD<NVM[r.c].rN).length;"
SET_NEW = "const DM=DX.rows.filter(r=>NVM[r.c]!=null&&NVM[r.c].rN!=null), dSep=S_(DM,r=>NVM[r.c].rN), dDec=S_(DM,r=>r.rD), dUp=DM.filter(r=>r.rD>NVM[r.c].rN).length, dDn=DM.filter(r=>r.rD<NVM[r.c].rN).length, dEq=DM.filter(r=>r.rD===NVM[r.c].rN).length;"

TXT_OLD = "' On the '+fmt(DM.length)+' UCs shared with SNID Nov-26, recorded zero dose went from '+fmt(dSep)+' to '+fmt(dDec)+' ('+sgn(dDec-dSep,0)+', '+sgn(dSep?(dDec/dSep-1)*100:null,1)+'%), with '+fmt(dUp)+' UCs rising and '+fmt(dDn)+' falling."
TXT_NEW = "' On the '+fmt(DM.length)+' UCs that filed a recorded count in both SNID Nov-26 and this read, recorded zero dose went from '+fmt(dSep)+' to '+fmt(dDec)+' ('+sgn(dDec-dSep,0)+', '+sgn(dSep?(dDec/dSep-1)*100:null,1)+'%), with '+fmt(dUp)+' UCs rising, '+fmt(dDn)+' falling and '+fmt(dEq)+' unchanged."


def patch(s):
    s = L.one(s, SET_OLD, SET_NEW, 'G3a comparable set and unchanged count')
    s = L.one(s, TXT_OLD, TXT_NEW, 'G3b shared-uc label')
    return s


if __name__ == '__main__':
    L.run('g3', patch)
