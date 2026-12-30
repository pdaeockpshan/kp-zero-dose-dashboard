r"""Detailed-analysis follow-up (30-Dec-2026), master only.

Two defects left by the 29-Dec round, both found by driving the patched page in a browser:

  A. The "Download workbook" button never produced an .xlsx. daSheets() already ships its own
     "Read me" sheet, and xlWrite(..., true) calls xlMeta() which adds a second one, so ExcelJS
     rejected the write with "Worksheet name already exists: Read me" and the catch branch fired
     the CSV fallback — 21 loose files, including the unformatted Gaps sheet the owner complained
     about. The DA workbook is not a PTP workbook, so it must not ask for xlMeta's Read me.

  B. The ES jump switched to Surveillance and tagged the card but never landed on it. setTab()
     ends with its own animated scroll to the top of the pane, which cancels the smooth
     scrollIntoView issued from daJumpES (and a smooth scroll does not run at all in a background
     tab). Land instantly, measured against the live sticky nav, then re-land once setTab settles.

Usage: python _refresh/patch_da5_1230.py [--dry-run]
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '..', 'index.html')


def nl(s):
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def rep(v, old, new, label):
    o, n = nl(old), nl(new)
    v.require(v.count(o) == 1, '%s: anchor found %d times (expected 1)' % (label, v.count(o)))
    v.require(o != n, '%s: replacement is a no-op' % label)
    v.text = v.text.replace(o, n)
    v.changes.append(label)


# ------------------------------------------------------------------------- A. duplicate Read me
BOOK_OLD = """    xlWrite(fn,sh,true).then(function(){
      if(st)st.textContent='workbook downloaded';
      toast('Workbook downloaded ('+sh.length+' sheets, '+F.meta.name+')');
    }).catch(function(){
"""

BOOK_NEW = """    // daSheets already carries its own Read me; xlMeta would add a second one and ExcelJS
    // rejects the duplicate name, so asking for it silently killed the whole workbook.
    xlWrite(fn,sh,false).then(function(){
      if(st)st.textContent='workbook downloaded';
      toast('Workbook downloaded ('+sh.length+' sheets, '+F.meta.name+')');
    }).catch(function(e){
      console.error('detailed analysis workbook',e&&e.message);
"""

# ------------------------------------------------------------------------- B. jump never lands
JUMP_OLD = """ setTab('surv');
 setTimeout(()=>{const c=el('esYearCard');if(!c)return;
  try{c.scrollIntoView({behavior:'smooth',block:'start'});}catch(e){c.scrollIntoView();}
  c.classList.remove('dahit');void c.offsetWidth;c.classList.add('dahit');
  setTimeout(()=>c.classList.remove('dahit'),3200);},70);
}"""

JUMP_NEW = """ setTab('surv');
 // setTab ends with its own animated scroll to the top of the pane, which cancels a smooth
 // scroll issued from here — so land instantly, measured against the live sticky nav, and
 // re-land once that animation has settled.
 const land=()=>{const c=el('esYearCard');if(!c||c.offsetParent===null)return;
  const nv=document.querySelector('.topnav'),nb=nv?nv.getBoundingClientRect().bottom:0;
  window.scrollTo({top:Math.max(0,window.scrollY+c.getBoundingClientRect().top-(nb>0?nb:0)-14)});};
 setTimeout(()=>{const c=el('esYearCard');if(!c||c.offsetParent===null)return;
  land();
  c.classList.remove('dahit');void c.offsetWidth;c.classList.add('dahit');
  setTimeout(()=>c.classList.remove('dahit'),3200);},70);
 setTimeout(land,520);
}"""


def build(dry):
    v = dashpatch.Variant(MASTER, 'index.html')

    rep(v, BOOK_OLD, BOOK_NEW, 'da: no second Read me, keep the rejection reason')
    rep(v, JUMP_OLD, JUMP_NEW, 'surv: jump lands instantly and re-lands')

    dashpatch.assert_crlf(v)
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    v = build(a.dry_run)
    for c in v.changes:
        print('   +', c)
    print('chars: %.3f -> %.3f M (%+d)'
          % (len(v.orig) / 1e6, len(v.text) / 1e6, v.delta()))
    print('CRLF pairs:', v.text.count('\r\n'), 'LF:', v.text.count('\n'))
    print('stamp untouched:', 'Updated 29-Dec-2026 23:31' in v.text)
    if a.dry_run:
        print('DRY RUN - nothing written')
        return
    dashpatch.write_variants([v])
    print('WROTE', v.path)


if __name__ == '__main__':
    main()
