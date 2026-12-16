function sbcDeckData(){
 if(typeof window.SBCAGG!=='function')return null;
 const dl=(typeof DSEL!=='undefined'&&DSEL&&DSEL.length)?[].slice.call(DSEL):((typeof fDist!=='undefined'&&fDist&&fDist.value)?[fDist.value]:[]);
 const dv=(typeof DVSEL!=='undefined'&&DVSEL&&DVSEL.length)?[].slice.call(DVSEL):((typeof fDiv!=='undefined'&&fDiv&&fDiv.value)?[fDiv.value]:[]);
 const nar=((typeof fTeh!=='undefined'&&fTeh&&fTeh.value)||(typeof q!=='undefined'&&q&&String(q.value||'').trim()))?' · the SBC register is read at district level, so tehsil, UC and search filters are not applied here':'';
 try{const o=window.SBCAGG({match:(typeof CAMP!=='undefined'&&typeof LCP!=='undefined')?CAMP[LCP]:'',districts:dl,divisions:dv,scope:pptScope()});
  if(o)o.narrow=nar;return o;}catch(e){return null;}
}
