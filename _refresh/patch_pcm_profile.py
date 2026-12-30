"""Keep unmeasured PCM cells unmeasured inside the WPV1 case profile.

The NID Dec 2026 post-campaign monitoring export carries only the seven after-campaign
count columns, so its 38 UC rows store null for clusters, households, zero dose, fake
finger marks and the recall pair. The case-profile join (index.html, the PCM.r.forEach
inside build()) read those cells as `a[5]||0`, so a UC in the new list would print
"Clusters 0 / HH 0 / ZD found 0" in the profile table, its Excel sheet and its fact
rows - an unmeasured register shown as a measured zero, which the owner has ruled out.

Why this is not an existing published behaviour changing under us:
  * the district-aggregate datasets (ds 16-127) never reach this join - their a[4] is a
    district name, and the join compares it to a UC code;
  * the other UC-grain datasets (ds 0-13) carry a real number in all 15 joined cells.
    Counted on the live payload: exactly 38 nulls per column, all of them di=14.

What stays computed: FM % and Missed % come from the chk/fm/ms columns the export does
file, so the Dec-26 rows still show 93.7% FM in the profile; Recall % has no numerator
in the export and reads as a dash.

Usage: python _refresh/patch_pcm_profile.py [--write]
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(REPO, 'index.html')

OLD = (
    "  const pm=[];\r\n"
    "  PCM.r.forEach(a=>{\r\n"
    "   if(String(a[4])!==String(code))return;\r\n"
    "   const ds=PCM.ds[a[0]]||{};\r\n"
    "   const o={di:a[0],lab:ds.n||('Round '+a[0]),q:ds.q||'',s:ds.s,"
    "type:(typeof PMSRC!=='undefined'?PMSRC[ds.s]:'')||'',\r\n"
    "    cl:a[5]||0,hh:a[6]||0,chk:a[7]||0,fm:a[8]||0,ms:a[9]||0,"
    "nt:a[10]||0,tv:a[11]||0,na:a[12]||0,\r\n"
    "    rf:a[13]||0,sl:a[14]||0,ot:a[15]||0,zd:a[16]||0,fk:a[17]||0,"
    "rc:a[25]||0,rv:a[26]||0};\r\n"
    "   o.fmp=o.chk?o.fm/o.chk*100:null; o.msp=o.chk?o.ms/o.chk*100:null; "
    "o.rcp=o.rc?o.rv/o.rc*100:null;\r\n"
)
NEW = (
    "  const pm=[];\r\n"
    "  const pmNum=v=>(typeof v==='number'&&Number.isFinite(v)&&v>=0)?v:null;\r\n"
    "  PCM.r.forEach(a=>{\r\n"
    "   if(String(a[4])!==String(code))return;\r\n"
    "   const ds=PCM.ds[a[0]]||{};\r\n"
    "   const o={di:a[0],lab:ds.n||('Round '+a[0]),q:ds.q||'',s:ds.s,"
    "type:(typeof PMSRC!=='undefined'?PMSRC[ds.s]:'')||'',\r\n"
    "    cl:pmNum(a[5]),hh:pmNum(a[6]),chk:pmNum(a[7]),fm:pmNum(a[8]),ms:pmNum(a[9]),"
    "nt:pmNum(a[10]),tv:pmNum(a[11]),na:pmNum(a[12]),\r\n"
    "    rf:pmNum(a[13]),sl:pmNum(a[14]),ot:pmNum(a[15]),zd:pmNum(a[16]),"
    "fk:pmNum(a[17]),rc:pmNum(a[25]),rv:pmNum(a[26])};\r\n"
    "   o.fmp=(o.chk>0&&o.fm!=null)?o.fm/o.chk*100:null; "
    "o.msp=(o.chk>0&&o.ms!=null)?o.ms/o.chk*100:null;\r\n"
    "   o.rcp=(o.rc>0&&o.rv!=null)?o.rv/o.rc*100:null;\r\n"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    with open(PATH, encoding='utf-8', newline='') as f:
        text = f.read()
    if 'pmNum(a[5])' in text:
        print('OK pcmprofile already applied')
        return
    n = text.count(OLD)
    if n != 1:
        raise SystemExit('ERR pcmprofile anchor found %d times, expected 1' % n)
    if text.count('pmNum') != 0:
        raise SystemExit('ERR pcmprofile pmNum already exists somewhere else')
    out = text.replace(OLD, NEW, 1)
    assert out.count('pmNum(') == 15 and out.count(OLD) == 0
    if not a.write:
        print('DRY pcmprofile anchor=1 delta=%+d chars' % (len(out) - len(text)))
        return
    tmp = PATH + '.pcmprofile.tmp'
    with open(tmp, 'wb') as f:
        f.write(out.encode('utf-8'))
    os.replace(tmp, PATH)
    b = open(PATH, 'rb').read()
    print('OK pcmprofile %d bytes LF %d CRLF %d' % (len(b), b.count(b'\n'), b.count(b'\r\n')))


if __name__ == '__main__':
    main()
