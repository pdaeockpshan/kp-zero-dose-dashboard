import io,os,sys,shutil,hashlib
ROOT=r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P=os.path.join(ROOT,'index.html')
s=io.open(P,encoding='utf-8',newline='').read()
assert '\r\n' in s and s.count('\r\n')==s.count('\n'), 'not uniformly CRLF'
raw=s
s=s.replace('\r\n','\n')
assert '\r' not in s
print('bytes',len(raw),'chars',len(s))

dl=io.open(os.path.join(ROOT,'_refresh','_new_cddl.txt'),encoding='utf-8',newline='').read().replace('\r\n','\n')
br=io.open(os.path.join(ROOT,'_refresh','_new_cdbrief.txt'),encoding='utf-8',newline='').read().replace('\r\n','\n')
ins=io.open(os.path.join(ROOT,'_refresh','_new_cdins.txt'),encoding='utf-8',newline='').read().replace('\r\n','\n')
assert 'chTitle(' not in dl.replace('cdChTitle(','')
assert '\r' not in dl and '\r' not in br and '\r' not in ins

a1='const CDTBL={tCDayD'
a2='function cdDlBars(){'
c1s=['function cdInsShare(R){','function cdInsights(R){']
c1=next((x for x in c1s if s.count(x)==1),None)
assert c1, ('insights anchor', [s.count(x) for x in c1s])
c2='/* ---------- district map, multi-indicator ---------- */'
b1s=['/* ---------- two-page A4 brief for the EOC coordinator ---------- */','/* ---------- one-page A4 brief ---------- */']
b2='function renderCDay(){'
b1=next((x for x in b1s if s.count(x)==1),None)
assert b1, ('brief anchor', [s.count(x) for x in b1s])
for a in (a1,a2,c1,c2,b1,b2):
    n=s.count(a)
    assert n==1, (a,n)
i1=s.index(a1); i2=s.index(a2); i3=s.index(c1); i4=s.index(c2); j1=s.index(b1); j2=s.index(b2)
assert i1<i2<i3<i4<j1<j2, 'regions out of order'
before={b:s.count(b) for b in ('chTitle(ch)','readTable(','dlBlob(','wrapTxt(','numify(','CDKPG(')}
print('stale counts before',before)

s=s[:i1]+dl+'\n'+s[i2:i3]+ins+'\n'+s[i4:j1]+br+'\n'+s[j2:]

checks={
 'function cdDlBars(){':1,
 'function cdChTitle(':1,
 'function cdReadTable(':1,
 'function cdInsShare(':1,
 'function cdInsCopy(':1,
 'function cdInsights(':1,
 'function cdBFacts(':1,
 'function cdBDecs(':1,
 'function cdBriefPage1(':1,
 'function cdBriefPage2(':1,
 'function cdBSigTable(':1,
 'function cdBStillBar(':1,
 'function cdBDivs(':1,
}
for k,n in checks.items():
    assert s.count(k)==n,(k,s.count(k))
for bad in ('chTitle(ch)','readTable(','dlBlob(','wrapTxt(','numify(','CDKPG('):
    assert s.count(bad)<=before.get(bad,0), 'new stale reference: '+bad
    assert bad not in dl+br+ins, 'new block still calls '+bad
assert 'el(\'cdInsCopy\')' in ins and 'cdInsCopy(R)' in ins

import time
bak=os.path.join(ROOT,'_refresh','_bak_index_before_cdaydl_'+time.strftime('%H%M%S')+'.html')
shutil.copy2(P,bak)
out=s.replace('\n','\r\n')
assert out.count('\r\n')==out.count('\n')
io.open(P,'w',encoding='utf-8',newline='').write(out)
print('ok bytes',len(out),'md5',hashlib.md5(out.encode('utf-8')).hexdigest())
