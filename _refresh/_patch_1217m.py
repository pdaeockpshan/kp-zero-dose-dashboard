# -*- coding: utf-8 -*-
"""Give the UC Register front-page chip the house three-pill form.

Owner instruction 17-Dec-2026: "fix the chip size on #hhUCREG".

Measured on the live page after _patch_1217l: every other hub tile chip is 78 px tall (92 px for
Surveillance, whose labels wrap once) because renderHomeHubs and the SBC chip emit
`<span><b>value</b>label</span>` into `.hhv`, which is `grid-template-columns:repeat(3,minmax(0,1fr))`.
This module wrote one bare string, so the text landed in an anonymous grid item in column 1 (~75 px of
a 238 px track) and the tile measured 108 px -- the only tall tile in the row.

Same figures, same sources, restructured into three pills. Nothing is typed: the counts stay
`rows.length`, `count(rows,r=>r.tier===1)` and `count(rows,r=>r.bord!=null)` evaluated at module boot,
so a restated UCREG payload moves the tile on its own. Labels keep the register's own grain ("UCs").

`$`, `E=esc` and `N` are module-local aliases declared at index.html:31126 inside this IIFE (the same
line exists in the SBC IIFE at 30649), so they are in scope here.

Run with --apply to write; without it, only the report is printed.
"""
import os
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')

DOT = '·'

OLD = ("const home=$('hhUCREG');if(home)home.textContent=fmt(rows.length)+' UCs " + DOT + " '+"
       "fmt(count(rows,r=>r.tier===1))+' tier 1 " + DOT + " '+"
       "fmt(count(rows,r=>r.bord!=null))+' Afghan-bordering';")

NEW = ("const home=$('hhUCREG');if(home)home.innerHTML=[[N(rows.length),E('UCs in the register')],"
       "[N(count(rows,r=>r.tier===1)),E('tier 1 UCs')],"
       "[N(count(rows,r=>r.bord!=null)),E('Afghan-bordering UCs')]]"
       ".map(([v,l])=>'<span><b>'+v+'</b>'+l+'</span>').join('');")

KEEP = [
    ('id="hhUCREG"', 1),
    ('id="hhSBC"', 1),
    ('data-go="ucreg"', 1),
    ('data-go="sbc"', 1),
    ('>UC Register</span>', 1),
    ('<div class="nhd">Register</div>', 1),
    ("E('Afghan-bordering UCs')", 1),
    ("E('UCs in the register')", 1),
    ("badge=$('bUCREG');if(badge)badge.textContent=", 1),
    ("const home=$('hhSBC');if(home)home.innerHTML=", 1),
    ("const $=id=>document.getElementById(id), E=esc", 2),
    ("'<span><b>'+v+'</b>'+l+'</span>'", 2),
]
GONE = ["if(home)home.textContent=fmt(rows.length)",
        "' tier 1 " + DOT + " '",
        "fmt(count(rows,r=>r.bord!=null))+' Afghan-bordering'"]


def pure_crlf(s):
    assert '\n' not in s.replace('\r\n', ''), 'master gained a bare LF'
    return s


def main():
    apply = '--apply' in sys.argv
    with open(INDEX, 'rb') as f:
        raw = f.read()
    assert b'\r\n' in raw, 'master is not CRLF'
    s = raw.decode('utf-8')
    size0 = len(s)
    original = s
    pure_crlf(s)

    old = OLD.replace('\n', '\r\n')
    new = NEW.replace('\n', '\r\n')
    c = s.count(old)
    assert c == 1, 'needle occurs %d times, expected 1' % c
    assert s.count(new) == 0, 'replacement already present'
    s = s.replace(old, new, 1)
    print('ok  ucreg chip  %+d chars' % (len(new) - len(old)))

    pure_crlf(s)
    for needle, want in KEEP:
        got = s.count(needle)
        assert got == want, 'guard %r occurs %d times, expected %d' % (needle, got, want)
    for needle in GONE:
        got = s.count(needle)
        assert got == 0, 'stale %r survives (%d)' % (needle, got)
    assert s.count("$('hhUCREG')") == 1, 'the tile is now written from two places'

    if not apply:
        print('DRY RUN - %+d chars, file unchanged (%d -> %d)' % (len(s) - size0, size0, len(s)))
        assert s != original
        return
    bak = os.path.join(HERE, '_bak_index_before_ucregpill_1217m.html')
    shutil.copyfile(INDEX, bak)
    with open(bak, 'rb') as f:
        assert f.read() == raw, 'backup does not match the file it came from'
    with open(INDEX, 'wb') as f:
        f.write(s.encode('utf-8'))
    print('APPLIED wrote %+d chars (backup %s)' % (len(s) - size0, os.path.basename(bak)))


if __name__ == '__main__':
    main()
