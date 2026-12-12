import io,os,shutil,time,hashlib
ROOT=r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P=os.path.join(ROOT,'index.html')
s=io.open(P,encoding='utf-8',newline='').read()
assert '\r\n' in s and s.count('\r\n')==s.count('\n'),'not uniformly CRLF'
s=s.replace('\r\n','\n')
assert '\r' not in s

old="await p.write({fileName:cdFileStem(stem)+'.pptx'});toast('PPTX downloaded');"
new="await p.writeFile({fileName:cdFileStem(stem)+'.pptx'});toast('PPTX downloaded');"
assert s.count(old)==1,('anchor',s.count(old))
s=s.replace(old,new)

bak=os.path.join(ROOT,'_refresh','_bak_index_before_cdpwrite_'+time.strftime('%H%M%S')+'.html')
shutil.copy2(P,bak)
out=s.replace('\n','\r\n')
assert out.count('\r\n')==out.count('\n')
io.open(P,'w',encoding='utf-8',newline='').write(out)
print('ok bytes',len(out),'md5',hashlib.md5(out.encode('utf-8')).hexdigest())
