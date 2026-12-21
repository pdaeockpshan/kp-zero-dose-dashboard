# -*- coding: utf-8 -*-
"""Stage G2 (21-Dec-2026): repair two defects the browser read of the new December bullets showed.

1. dSep read r.rN off DX.rows.  Those are December rows ({d,dv,t,u,c,rD,cD}); the Nov count lives on
   NVM[r.c], the same way the Nov block reads ZC[x.c].rS at index.html:4390.  Left as-is the bullet
   printed "went from 0 to 37,664 (+37664, -%), with 0 UCs rising and 0 falling" - a real number
   paired with a fabricated movement, so both the delta and the up/fall counts have to come off NVM.

2. The action read "for the whole round across 13 districts", which makes 13 look like the round's
   district count when it is only the count of districts holding a recorded zero (decZdGap at
   index.html:20472).  Relabelled, and split into its own sentence so an unfiltered selection no
   longer prints the same 101/1,402 twice.
"""
import _cqd_lib as L

MOV_OLD = "const DM=DX.rows.filter(r=>NVM[r.c]!=null), dSep=S_(DM,r=>r.rN), dDec=S_(DM,r=>r.rD), dUp=DM.filter(r=>r.rD>r.rN).length, dDn=DM.filter(r=>r.rD<r.rN).length;"
MOV_NEW = "const DM=DX.rows.filter(r=>NVM[r.c]!=null), dSep=S_(DM,r=>NVM[r.c].rN), dDec=S_(DM,r=>r.rD), dUp=DM.filter(r=>r.rD>NVM[r.c].rN).length, dDn=DM.filter(r=>r.rD<NVM[r.c].rN).length;"

ACT_OLD = "Rc.push('<b>Get a recorded return out of the UCs writing 0.</b> '+fmt(DX.zero)+' of the '+fmt(DX.n)+' UCs in this selection file 0, against '+fmt(DG.gZero)+' of '+fmt(DG.gRows)+' UC rows for the whole round across '+fmt(DG.gDists)+' districts ('+esc(DG.gTop)+')'"
ACT_NEW = "Rc.push('<b>Get a recorded return out of the UCs writing 0.</b> '+fmt(DX.zero)+' of the '+fmt(DX.n)+' UCs in this selection file 0. Round-wide the same read carries '+fmt(DG.gZero)+' zeros in '+fmt(DG.gRows)+' UC rows, spread over '+fmt(DG.gDists)+' districts that hold a zero ('+esc(DG.gTop)+' with the most)'"


def patch(s):
    s = L.one(s, MOV_OLD, MOV_NEW, 'G2a november-december movement off NVM')
    s = L.one(s, ACT_OLD, ACT_NEW, 'G2b round-grain district label')
    return s


if __name__ == '__main__':
    L.run('g2', patch)
