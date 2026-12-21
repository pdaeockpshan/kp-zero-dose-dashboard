# -*- coding: utf-8 -*-
"""Stage G4 (21-Dec-2026): plural agreement for a one-UC selection.

Filtering to Peshawar renders "1 of those UCs write 0" and "1 of the 103 UCs in this selection file 0".
Both verbs now follow DX.zero."""
import _cqd_lib as L

A_OLD = "+(DX.zero?fmt(DX.zero)+' of those UCs write 0, so the figure"
A_NEW = "+(DX.zero?fmt(DX.zero)+' of those UCs '+(DX.zero===1?'writes':'write')+' 0, so the figure"
B_OLD = "+' of the '+fmt(DX.n)+' UCs in this selection file 0. Round-wide the same read carries '"
B_NEW = "+' of the '+fmt(DX.n)+' UCs in this selection '+(DX.zero===1?'files':'file')+' 0. Round-wide the same read carries '"


def patch(s):
    s = L.one(s, A_OLD, A_NEW, 'G4a bullet verb')
    s = L.one(s, B_OLD, B_NEW, 'G4b action verb')
    return s


if __name__ == '__main__':
    L.run('g4', patch)
