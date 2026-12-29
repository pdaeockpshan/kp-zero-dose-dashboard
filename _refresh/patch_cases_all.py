# -*- coding: utf-8 -*-
"""Give the Surveillance overview a cases-by-district table that covers every year on file.

The owner's report: "Cases by district when click download it only shows cases from 2023 to 2026
and not all". The card header's only download exported const KSOC - the EOC social-characteristics
summary, which is held for 2023-2026 only - so the file a reader got carried four rows, and no
downloadable table on the page spanned the register years the trend chart plots (2010-2018)
together with the case line list (2019 onward).

Seven replacements: a new tWVAll block (district x year, every year in the Years selection,
default all 16), the two card-header buttons rewired to it as CSV + Excel, the social-characteristics
export moved onto the profile block under its own label, and a caption that names which years come
from the register and which from the line list. Nothing here invents a number: the cells are the
same get(y) dictionaries the trend chart, the district chart and the cards already plot.
"""
import hashlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TARGET = os.path.join(REPO, 'index.html')
BAK = os.path.join(HERE, '_bak_index_pre_cases_all.html')
D = '–'          # en dash, as the file already spells year ranges
M = '·'          # middle dot, as the counters already use it
DL = '⬇'         # the download glyph the surveillance card already uses

NEWFN = """function renderWVAll(get,isH,YRS,selSet){
 const tb=el('tWVAll'); if(!tb)return;
 const Y=YRS.filter(y=>selSet.has(y)), nk=s=>String(s).toUpperCase().replace(/[^A-Z0-9]+/g,'');
 const CAN={}; (typeof ZD!=='undefined'&&Array.isArray(ZD)?ZD:[]).forEach(r=>{if(r&&r.d)CAN[nk(r.d)]=r.d;});
 const G={};let cases=0;
 Y.forEach(function(y){const DD=(get(y)||{d:{}}).d;Object.keys(DD).forEach(function(nm){
  const disp=CAN[nk(nm)]||nm,v=DD[nm]||0,o=G[disp]=G[disp]||{d:disp,t:0,sp:{}},k='y'+y;
  o[k]=(o[k]||0)+v;o.t+=v;o.sp[nm]=1;cases+=v;});});
 const rows=Object.keys(G).map(k=>G[k]).filter(o=>o.t>0).sort((a,b)=>b.t-a.t||a.d.localeCompare(b.d));
 rows.forEach(o=>Y.forEach(y=>{const k='y'+y;if(o[k]==null)o[k]=0;}));
 const ysum=y=>rows.reduce((a,o)=>a+o['y'+y],0), span=Y.length?(Y[0]+'–'+Y[Y.length-1]):'';
 const max=Math.max(1,...rows.map(o=>Math.max(...Y.map(y=>o['y'+y]))));
 const cell=y=>x=>{const v=x['y'+y];if(!v)return '<span style="color:#94a3b8">0</span>';
  const al=(18+72*v/max)/100,rg=isH(y);
  return '<span style="background:rgba('+(rg?'71,85,105':'185,28,28')+','+al.toFixed(2)+');color:'+(al>=.68?'#fff':(rg?'#1f2937':'#7f1d1d'))+';display:inline-block;min-width:24px;padding:1px 5px;border-radius:4px;font-weight:600">'+v+'</span>';};
 const tot={cell:{d:'<b>KP total ('+rows.length+' districts)</b>',t:'<b>'+cases+'</b>'}};
 Y.forEach(y=>{tot.cell['y'+y]='<b>'+ysum(y)+'</b>';});
 drawTable('tWVAll',[{k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'}]
  .concat(Y.map(y=>({k:'y'+y,l:String(y),n:1,tt:(isH(y)?'Confirmed WPV1 cases, read from the EOC WPV register district counts':'Confirmed WPV1 cases, counted from the EOC case line list'),f:cell(y)})))
  .concat([{k:'t',l:'Total'+(span?(' '+span):''),n:1,f:x=>'<b>'+x.t+'</b>'}]),rows,'t',-1,
  'No confirmed WPV1 case falls in the years picked.',tot);
 el('wvAllTitle').textContent='Cases by district, all years on file'+(Y.length?(Y.length>=YRS.length?(' ('+Y.length+' years, '+span+')'):(' ('+Y.length+' of '+YRS.length+' years picked, '+span+' on file)')):'');
 el('wvAllCnt').textContent=rows.length+' districts \u00b7 '+(span||'no year picked')+' \u00b7 '+cases+' cases';
 const rsum=y=>{const i=WPVAN&&WPVAN.yrs?WPVAN.yrs.indexOf(y):-1;return i<0?null:WPVAN.rows.reduce((a,r)=>a+((r.c||[])[i]||0),0);};
 const dif=[];Y.forEach(function(y){if(isH(y))return;const r=rsum(y);if(r!=null&&r!==ysum(y))dif.push(y+': register '+r+', line list '+ysum(y));});
 const keep=[];rows.forEach(function(o){Object.keys(o.sp).forEach(function(n){if(!CAN[nk(n)]&&keep.indexOf(n)<0)keep.push(n);});});keep.sort();
 const HY=Y.filter(isH).map(String).join(', '), LY=Y.filter(y=>!isH(y)).map(String).join(', ');
 el('capWVAll').textContent='One row per district, every column is confirmed WPV1 cases by year of onset, and each cell is the figure the trend chart, the district chart and the case cards plot. '
  +(HY.length?(HY.split(', ').length+' years ('+HY+') are EOC register district counts, from '+WPVAN.src+' read '+WPVAN.asof+'. '):'')
  +(LY.length?(LY.split(', ').length+' years ('+LY+') are counted from the EOC WPV case line list read '+WMETA.ref+'. '):'')
  +(dif.length?('Where the two sources disagree for a year shown here ('+dif.join('; ')+') the dashboard plots the case line list, because the register is only used for the years with no line list, so those columns are not the register’s own print; the register-as-printed view is the separate 2010–2018 table below. '):'')
  +(keep.length?('District spellings that are not on the current 37-district list keep the spelling their source uses and are not merged into the areas a district was later split into ('+keep.join(', ')+'). '):'')
  +'2021 has no entry in either source, so no 2021 column prints. The table is all of KP: the division and district filters do not narrow it, matching the charts above. The two Cases by district buttons in the card header download these rows plus the KP total, and every year column in the file names the source it came from.';
 const hd=['District'].concat(Y.map(y=>String(y)+(isH(y)?' (register)':' (case line list)'))).concat(['Total '+span]);
 const out=rows.map(o=>[o.d].concat(Y.map(y=>o['y'+y])).concat([o.t]))
  .concat([['KP total ('+rows.length+' districts)'].concat(Y.map(ysum)).concat([cases])]);
 const stem='WPV1_cases_by_district_all_years_'+(Y.length?Y[0]+'-'+Y[Y.length-1]:'none')+'_KP';
 el('btnNScsv').onclick=()=>{if(!rows.length){toast('No district row to download for the years picked');return;}csvDownload(stem+'.csv',hd,out);};
 el('btnNSxls').onclick=()=>{if(!rows.length){toast('No district row to download for the years picked');return;}xlsxDownload(stem+'.csv',hd,out);};
}
"""


PAIRS = [
    # 1. card header: the one download becomes two, and both export the district matrix.
    ('<div class="nsyears" id="nsYears"></div><button class="btn" id="btnNScsv">' + DL +
     ' Download (CSV)</button></div>',
     '<div class="nsyears" id="nsYears"></div><button class="btn" id="btnNScsv" '
     'title="Every district x every year on file, exactly as the charts plot it">' + DL +
     ' Cases by district (CSV)</button><button class="btn" id="btnNSxls" '
     'title="The same district x year table as an Excel workbook">' + DL +
     ' Cases by district (Excel)</button></div>'),

    # 2. the matrix table itself, then the profile table under its own heading + export.
    ('<div class="scroll" style="margin-top:10px"><table id="tKSC"></table></div>',
     '<div class="tblhdr" style="margin-top:16px"><h3 style="margin:0;font-size:15px" '
     'id="wvAllTitle">Cases by district, all years on file</h3>'
     '<span class="cnt" id="wvAllCnt"></span></div>\n'
     '   <div class="scroll" style="margin-top:10px"><table id="tWVAll"></table></div>\n'
     '   <div class="cap" id="capWVAll"></div>\n'
     '   <div class="tblhdr" style="margin-top:16px"><h3 style="margin:0;font-size:15px">'
     'Case profile by year of onset, key social characteristics</h3>'
     '<span class="cnt" id="kscCnt"></span><span style="flex:1"></span>'
     '<button class="btn" id="btnKSCcsv" title="The EOC social-characteristics summary, 2023'
     + D + '2026">' + DL + ' Case profile (CSV)</button></div>\n'
     '   <div class="scroll" style="margin-top:10px"><table id="tKSC"></table></div>'),

    # 3. the card description has to say where each table and each download starts.
    ('The district &times; year matrix below prints the 2010&ndash;2018 register counts as they appear in '
     'the source. The case-profile columns are the EOC "Key Social Characteristics" summary.</div>',
     'The district &times; year matrix below prints every year on file, following the same source split as '
     'the charts. The case-profile columns are the EOC "Key Social Characteristics" summary, and that '
     'summary is held for 2023' + D + '2026 only: so the case-profile table and its own Case profile '
     'button start at 2023, while the cases-by-district table starts at 2010 and the two Cases by '
     'district buttons in this header download it.</div>'),

    # 4. render the matrix on every pass, ahead of the register-as-printed table.
    ('renderWVHist();', 'renderWVAll(get,isH,YRS,selSet);renderWVHist();'),

    # 5. the social-characteristics file keeps its own button, and says what it covers.
    ("el('btnNScsv').onclick=()=>{if(!ksoc.length){toast(",
     "el('kscCnt').textContent=ksoc.length?(ksoc.length+' of '+KSOC.length+' summary years ('+"
     "(ky.length>1?(ky[0]+'" + D + "'+ky[ky.length-1]):String(ky[0]))+')'):('none of the years picked is in the '"
     "+KSOC[0].y+'" + D + "'+KSOC[KSOC.length-1].y+' summary');"
     "el('btnKSCcsv').onclick=()=>{if(!ksoc.length){toast("),

    # 6. the new renderer, inserted ahead of the register renderer it shares its sources with.
    ('function renderWVHist(){', NEWFN + 'function renderWVHist(){'),

    # 7. a readable sheet tab for the Excel twin (xlsxDownload takes the tab name from the stem).
    ("MDP_blocked_ucs:'Blocked UCs'};",
     "MDP_blocked_ucs:'Blocked UCs',WPV1_cases_by_district_all_years:'Cases by district, all years'};"),
]


def main():
    raw = io.open(TARGET, encoding='utf-8', newline='').read()
    if 'tWVAll' in raw:
        print('already patched')
        return 0
    if raw.count('\n') != raw.count('\r\n') or raw.count('\r') != raw.count('\r\n'):
        raise SystemExit('ERR index.html is not pure CRLF')
    before = hashlib.md5(raw.encode('utf-8')).hexdigest()[:10]
    # anchor against LF text so the inserted blocks can be written normally, then restore CRLF.
    txt = raw.replace('\r\n', '\n')
    for old, new in PAIRS:
        n = txt.count(old)
        if n != 1:
            raise SystemExit('ERR anchor %d times: %r' % (n, old[:90]))
        if '\r' in new:
            raise SystemExit('ERR carriage return inside an insertion')
    for old, new in PAIRS:
        txt = txt.replace(old, new, 1)
    for i in ('tWVAll', 'wvAllTitle', 'wvAllCnt', 'capWVAll', 'kscCnt', 'btnKSCcsv', 'btnNSxls'):
        if txt.count('id="%s"' % i) != 1 or txt.count("'%s'" % i) < 1:
            raise SystemExit('ERR new id not wired exactly once: %s (markup %d, js %d)'
                             % (i, txt.count('id="%s"' % i), txt.count("'%s'" % i)))
    if txt.count('btnNScsv') != 2:
        raise SystemExit('ERR btnNScsv should appear once in markup and once in renderWVAll, got %d'
                         % txt.count('btnNScsv'))
    if txt.count('function renderWVAll(') != 1 or txt.count('renderWVAll(get,isH,YRS,selSet);') != 1:
        raise SystemExit('ERR renderWVAll defined / called count drifted')
    if txt.count('function renderWVHist(){') != 1:
        raise SystemExit('ERR renderWVHist definition drifted')
    txt = txt.replace('\n', '\r\n')
    if txt.count('\n') != txt.count('\r\n') or txt.count('\r') != txt.count('\r\n'):
        raise SystemExit('ERR newline shape drifted after the CRLF rewrite')
    tmp = TARGET + '.tmp_cases'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as fh:
        fh.write(txt)
    chk = io.open(tmp, encoding='utf-8', newline='').read()
    if hashlib.md5(chk.encode('utf-8')).hexdigest()[:10] != hashlib.md5(txt.encode('utf-8')).hexdigest()[:10]:
        raise SystemExit('ERR temp file does not round-trip')
    os.replace(tmp, TARGET)
    if os.path.exists(BAK):
        os.remove(BAK)
    io.open(BAK, 'w', encoding='utf-8', newline='').write(raw)
    old_len = len(raw.encode('utf-8'))
    print('size %d -> %d delta %+d' % (old_len, os.path.getsize(TARGET), os.path.getsize(TARGET) - old_len))
    print('APPLIED %s -> %s   backup %s' % (before,
          hashlib.md5(io.open(TARGET, encoding='utf-8', newline='').read().encode('utf-8')).hexdigest()[:10],
          os.path.basename(BAK)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
