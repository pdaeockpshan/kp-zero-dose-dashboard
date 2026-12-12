import io,os,shutil,time,hashlib
ROOT=r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P=os.path.join(ROOT,'index.html')
s=io.open(P,encoding='utf-8',newline='').read()
assert '\r\n' in s and s.count('\r\n')==s.count('\n'),'not uniformly CRLF'
s=s.replace('\r\n','\n')
assert '\r' not in s

a1='async function cdChartImg(id){'
n1='async function cdChartImgEl(id){'
assert s.count(a1)==1,('a1',s.count(a1))
s=s.replace(a1,n1)

a2='const im=await cdChartImg(pair[0]);if(!im)continue;'
n2='const im=await cdChartImgEl(pair[0]);if(!im)continue;'
assert s.count(a2)==1,('a2',s.count(a2))
s=s.replace(a2,n2)

bak=os.path.join(ROOT,'_refresh','_bak_index_before_cdchartimg_'+time.strftime('%H%M%S')+'.html')
shutil.copy2(P,bak)
out=s.replace('\n','\r\n')
assert out.count('\r\n')==out.count('\n')
io.open(P,'w',encoding='utf-8',newline='').write(out)
print('ok bytes',len(out),'md5',hashlib.md5(out.encode('utf-8')).hexdigest())
