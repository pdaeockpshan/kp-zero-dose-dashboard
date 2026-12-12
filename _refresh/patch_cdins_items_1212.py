import io,os,shutil,time,hashlib
ROOT=r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P=os.path.join(ROOT,'index.html')
s=io.open(P,encoding='utf-8',newline='').read()
assert '\r\n' in s and s.count('\r\n')==s.count('\n'),'not uniformly CRLF'
s=s.replace('\r\n','\n')
assert '\r' not in s

old=""" const cov=R.filter(r=>r.cov!=null).sort((a,b)=>a.cov-b.cov);
 if(cov.length>=2){
  const low=cov.slice(0,3);
  out.push({h:'Lowest coverage',
   t:low.map(r=>DNAME(r.d)+' '+r.cov.toFixed(1)+'%').join(', ')+', at the bottom of the '+cov.length+'-district view. '
    +(tg?'The scope as a whole sits at '+(vo/tg*100).toFixed(2)+'% of the overall target.':'')});
 }"""
new=""" const cov=R.filter(r=>r.cov!=null);
 const quiet=isDec?cov.filter(r=>r.hp==null&&!r.vo):[];
 const filed=cov.filter(r=>quiet.indexOf(r)<0).sort((a,b)=>a.cov-b.cov);
 if(filed.length>=2){
  const low=filed.slice(0,3);
  out.push({h:'Lowest coverage',
   t:low.map(r=>DNAME(r.d)+' '+r.cov.toFixed(1)+'%').join(', ')+', at the bottom of the '+filed.length+'-district view with a coverage figure. '
    +(tg?'The scope as a whole sits at '+(vo/tg*100).toFixed(2)+'% of the overall target.':'')});
 }
 if(quiet.length)out.push({h:'Not yet filed',
  t:quiet.length+' district'+(quiet.length===1?' has':'s have')+' filed neither a coverage nor a household figure at day '+(CDLIVE.day||1)+' ('+quiet.map(r=>DNAME(r.d)).join(', ')+'), so their 0% is missing data, not a coverage reading.'});"""
assert s.count(old)==1,('anchor',s.count(old))
s=s.replace(old,new)

bak=os.path.join(ROOT,'_refresh','_bak_index_before_cdinitems_'+time.strftime('%H%M%S')+'.html')
shutil.copy2(P,bak)
out=s.replace('\n','\r\n')
assert out.count('\r\n')==out.count('\n')
io.open(P,'w',encoding='utf-8',newline='').write(out)
print('ok bytes',len(out),'md5',hashlib.md5(out.encode('utf-8')).hexdigest())
