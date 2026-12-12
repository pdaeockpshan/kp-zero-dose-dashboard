import io,os,shutil,time,hashlib
ROOT=r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P=os.path.join(ROOT,'index.html')
s=io.open(P,encoding='utf-8',newline='').read()
assert '\r\n' in s and s.count('\r\n')==s.count('\n'),'not uniformly CRLF'
s=s.replace('\r\n','\n')
assert '\r' not in s

old=""" const hrows=tb.tHead?[].slice.call(tb.tHead.rows):[];
 const H=hrows.length?hrows[0].map((_,i)=>hrows.map(r=>{const c=r.cells[i];return c?(c.textContent||'').replace(/\\s+/g,' ').trim():'';}).filter(Boolean).join(' ')):[];"""
new=""" const hrows=tb.tHead?[].slice.call(tb.tHead.rows):[];
 let nh=0;hrows.forEach(r=>{if(r.cells.length>nh)nh=r.cells.length;});
 const H=hrows.length?Array.from({length:nh},(_,i)=>hrows.map(r=>{const c=r.cells[i];return c?(c.textContent||'').replace(/\\s+/g,' ').trim():'';}).filter(Boolean).join(' ')):[];"""
assert s.count(old)==1,('anchor',s.count(old))
s=s.replace(old,new)

bak=os.path.join(ROOT,'_refresh','_bak_index_before_cdreadtable_'+time.strftime('%H%M%S')+'.html')
shutil.copy2(P,bak)
out=s.replace('\n','\r\n')
assert out.count('\r\n')==out.count('\n')
io.open(P,'w',encoding='utf-8',newline='').write(out)
print('ok bytes',len(out),'md5',hashlib.md5(out.encode('utf-8')).hexdigest())
