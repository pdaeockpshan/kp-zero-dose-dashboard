# The map's "Zero dose recorded" indicator was welded to NDZD, i.e. to NID Dec 2026, so choosing a
# campaign left it behind. Reads the register for the selected round(s) instead and drops the round
# name from the option. zrec's own default stays the newest round (NID Dec 2026), whose ADV recorded
# figures are already proven identical to the NDZD card: 50,543 from 1,301 of 1,402 UC returns, all 37
# districts. The covered-empty fallback keeps its caveat string byte-for-byte.
import io, os, re, sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')
S = io.open(P, encoding='utf-8', newline='').read()
NL = '\r\n' if '\r\n' in S else '\n'

C1_OLD = "['zrec','Zero dose recorded: '+NDZD.label]]],"
C1_NEW = "['zrec','Zero dose recorded']]],"

C2_OLD = "function hmCovSel(){const s=Array.isArray(HMCamp.cov)?HMCamp.cov:[];"
C2_NEW = "function hmCovSel(){const s=Array.isArray(HMCamp[HMM])?HMCamp[HMM]:[];"

C3_OLD = "function hmCampOpts(){if(HMM==='cov'){const o=[];"
C3_NEW = "function hmCampOpts(){if(HMM==='cov'||HMM==='zrec'){const o=[];"

C4_OLD = "function hmCovRec(){const G={},ids=hmCovSel(),N=ids.map(i=>hmCampName('c'+i));"
C4_NEW = "function hmRecMap(cav){const G={},ids=hmCovSel(),N=ids.map(i=>hmCampName('c'+i));"

C5_OLD = " const sm=ids.length===1?(ADV.sm[N[0]]||{}):{}, nm=esc(N.join(' + '));"
C5_NEW = (" const sm=ids.length===1?(ADV.sm[N[0]]||{}):{},\n"
          "  nm=esc(N.length?N.join(' + '):'no campaign selected'),\n"
          "  vin=sm.d?' \\u00b7 export '+esc(sm.d):' \\u00b7 register as of '+esc(ADV.asof);")

C6_OLD = ("  title:`Zero dose recorded \\u00b7 ${nm}<small>${fmt(T)} children from ${fmt(F)} of ${fmt(U)} "
          "UC returns${sm.d?' \\u00b7 export '+esc(sm.d):''} \\u00b7 no covered figures are filed for this round yet, "
          "so the map counts recorded children \\u00b7 an unfiled UC writes 0, so every count is a floor</small>`,")
C6_NEW = "  title:`Zero dose recorded \\u00b7 ${nm}<small>${fmt(T)} children from ${fmt(F)} of ${fmt(U)} UC returns${vin}${cav}</small>`,"

C7_OLD = ("\n  list:K.filter(d=>G[d].r).sort((a,b)=>G[b].r-G[a].r).map(d=>[d,fmt(G[d].r),bk(G[d])])});}\n"
          "{const _rhm=renderHomeMap;")
C7_NEW = ("\n  list:K.filter(d=>G[d].r).sort((a,b)=>G[b].r-G[a].r).map(d=>[d,fmt(G[d].r),bk(G[d])])});}\n"
          "function hmCovRec(){hmRecMap(' \\u00b7 no covered figures are filed for this round yet, so the map "
          "counts recorded children \\u00b7 an unfiled UC writes 0, so every count is a floor');}\n"
          "{const _rhm=renderHomeMap;")

# The old zrec method carries real en-dashes and middle dots, so it is taken from the file by anchor
# rather than retyped, then replaced whole.
Z_ANCHOR = " zrec(){const G={},R=decZdRows();"
Z_NEW = " zrec(){hmRecMap('');}\n};"


def zrec_block(s):
    i = s.index(Z_ANCHOR)
    j = s.index(NL + '};', i)
    blk = s[i:j + len(NL) + 2]
    assert blk.endswith(NL + '};') and blk.count('decZdRows()') == 1 and blk.count('hmGen(') == 1 and len(blk.splitlines()) == 9, 'zrec block shape changed'
    return i, blk


def apply():
    if 'function hmRecMap(' in S:
        sys.exit('ABORT: already patched')
    s = S
    for label, old, new in EDITS:
        old = NL.join(old.replace('\r\n', '\n').split('\n'))
        new = NL.join(new.replace('\r\n', '\n').split('\n'))
        if s.count(old) != 1:
            sys.exit('ABORT %s: %d matches' % (label, s.count(old)))
        s = s.replace(old, new)
        print('applied:', label)
    zi, zblk = zrec_block(s)
    assert s.count(zblk) == 1, 'zrec block not unique'
    znew = NL.join(Z_NEW.split('\n'))
    s = s[:zi] + znew + s[zi + len(zblk):]
    print('applied: C8 zrec reads the selected campaigns')
    if "Zero dose recorded: '" in s:
        sys.exit('ABORT: a round-pinned zrec label survives')
    if len(re.findall(r'function hmRecMap\(', s)) != 1 or len(re.findall(r'function hmCovRec\(', s)) != 1:
        sys.exit('ABORT: builder/wrapper declarations wrong')
    if s.count('decZdRows()') < 4:
        sys.exit('ABORT: decZdRows lost its other consumers')
    if 'NDZD.label' not in s:
        sys.exit('ABORT: NDZD.label reference lost entirely')
    if len(re.findall(r'(?<!\r)\n', s)) != 0:
        sys.exit('ABORT: lone LF introduced')
    tmp = P + '.tmp_patch'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(tmp, P)
    print('written, delta %+d chars' % (len(s) - len(S)))


EDITS = [('C1 generic indicator label', C1_OLD, C1_NEW),
         ('C2 selection read for the live indicator', C2_OLD, C2_NEW),
         ('C3 campaign list offered for zrec', C3_OLD, C3_NEW),
         ('C4 shared recorded-map builder', C4_OLD, C4_NEW),
         ('C5 vintage and selected-label', C5_OLD, C5_NEW),
         ('C6 caveat slot in the subtitle', C6_OLD, C6_NEW),
         ('C7 covered-empty fallback keeps its caveat', C7_OLD, C7_NEW)]


def gate():
    s = io.open(P, encoding='utf-8', newline='').read()
    norm = lambda t: NL.join(t.replace('\r\n', '\n').split('\n'))
    miss = [lb for lb, _, nw in EDITS if norm(nw) not in s]
    if norm(Z_NEW) not in s:
        miss.append('C8')
    print('gate', 'FAIL ' + str(miss) if miss else 'PASS', 'len', len(s),
          'crlf', s.count('\r\n'), 'loneLf', len(re.findall(r'(?<!\r)\n', s)),
          'decZdRows', s.count('decZdRows()'), 'pinnedLabel', s.count("Zero dose recorded: '"),
          'hmRecMap', s.count('hmRecMap('), 'hmCovRec', s.count('hmCovRec('))


if __name__ == '__main__':
    if '--gate' in sys.argv:
        gate()
    else:
        apply()
