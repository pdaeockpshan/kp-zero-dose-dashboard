# -*- coding: utf-8 -*-
"""Name the refusal registers on the SBC front-page tile and disambiguate the Register tile.

Owner ask: "on front page register card should go inside SBC card. Register card should be renamed as
refusal clusters".  Moving the tile was declined with reasons - the tile is the UC administrative
register (1,439 UCs) that Campaigns, Triggers, the risk score and Daily analysis all join against, while
the refusal clusters/PMCs (REFC) are 1,124 + 976 *campaign-UC rows* from a second source covering three
SNID rounds; folding one into the other would bury a denominator under a subset.  The approved fall-back
is items 1 + 2 of the alternatives offered:

1. rename the tile label "Register" -> "UC Register" (the side nav already reads
   "UC administrative register"; this tile is the only bare one), and
2. name refusal clusters and PMCs on the SBC tile - in the subtitle, and as tile figures derived from
   REFC at runtime so no count is typed into prose.

Item 2 also fixes a rendering defect measured on the live page: `#hhSBC` was given plain textContent
inside a `.hhv` element whose CSS is `grid-template-columns:repeat(3,1fr)`, so the text landed as an
anonymous item in column 1 (75 px wide) and wrapped to 5 lines, unlike the four sibling tiles built by
renderHomeHubs' `v3()` helper as `<span><b>value</b>label</span>` pills.  The chip is now written in that
same pill style.  `#hhUCREG` keeps its textContent form - untouched, and reported as the remaining
odd-one-out rather than quietly restyled here.

Grain follows the section's own wording ("cluster rows", "still-refusal PMC rows" - see $('sbcScope')
and the KPI cards), not bare "clusters"/"PMCs", because a REFC row is one UC in one campaign.
N()=fmt with thousands separators and E()=esc are both declared in this same IIFE, above the chip.

Run with --apply to write; without it, only the report is printed.
"""
import os
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')

DOT = '·'   # the separator the sibling tile labels already use
ARROW = '→'

OLD_CHIP = ("const home=$('hhSBC');if(home)home.textContent=campaigns[0].label+' " + DOT + " '+rows"
            ".filter(r=>r.cp===campaigns[0].id).length+' barrier records';")
NEW_CHIP = ("const home=$('hhSBC');if(home)home.innerHTML=[[N(rows.filter(r=>r.cp===campaigns[0].id)"
            ".length),E(campaigns[0].label+' barrier records')],[N(REFC.clusters.length),"
            "E('refusal cluster rows " + DOT + " '+REFC.campaigns.length+' rounds')],[N(REFC.pmcs.length),"
            "E('still-refusal PMC rows')]].map(([v,l])=>'<span><b>'+v+'</b>'+l+'</span>').join('');")

# (label, old, new)
EDITS = [
    ('tile title',
     'data-ic="table"></span>Register</span>',
     'data-ic="table"></span>UC Register</span>'),
    ('tile button',
     'Open Register ' + ARROW,
     'Open UC Register ' + ARROW),
    ('SBC subtitle',
     'Social and Behavioral Change: boycotts, access barriers, district and UC priorities',
     'Social and Behavioral Change: boycotts, access barriers, refusal clusters and PMCs, '
     'district and UC priorities'),
    ('SBC tile chip', OLD_CHIP, NEW_CHIP),
]

# Strings that must still be present afterwards, with their expected counts.
KEEP = [
    ('data-go="ucreg"', 1),
    ('data-go="sbc"', 1),
    ('<div class="nhd">Register</div>', 1),      # the nav group heading stays generic
    ('>UC administrative register<', 2),
    ('id="hhSBC"', 1),
    ('id="hhUCREG"', 1),
    ('resolution status and reported vaccination outcomes', 1),
    ('which UCs each reporting section actually covers', 2),   # tile subtitle + section heading
    ("const REFC=", 1),
    ('E=esc, N=v=>v==null', 2),        # one alias block per module IIFE, SBC is one of them
    ('badge=$(\'bSBC\');if(badge)badge.textContent=', 1),
]
GONE = ['>Register</span>',
        "if(home)home.textContent=campaigns[0].label+'",
        'Open Register ' + ARROW]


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

    for label, old, new in EDITS:
        c = s.count(old)
        assert c == 1, '%s: needle occurs %d times, expected 1' % (label, c)
        assert s.count(new) == 0, '%s: replacement already present' % label
        s = s.replace(old, new, 1)
        print('ok  %-14s %+d chars' % (label, len(new) - len(old)))

    pure_crlf(s)
    for keep, want in KEEP:
        got = s.count(keep)
        assert got == want, 'guard %r occurs %d times, expected %d' % (keep, got, want)
    for gone in GONE:
        assert s.count(gone) == 0, 'superseded string survives: %r' % gone
    assert s.count('refusal clusters and PMCs') == 1
    assert s.count('REFC.clusters.length') == 1
    assert s.count('REFC.pmcs.length') == 1

    if not apply:
        print('DRY RUN - %+d chars, file unchanged (%d -> %d)' % (len(s) - size0, size0, len(s)))
        assert s != original
        return
    bak = os.path.join(HERE, '_bak_index_before_hubs1217l.html')
    shutil.copyfile(INDEX, bak)
    with open(bak, 'rb') as f:
        assert f.read() == raw, 'backup does not match the file it came from'
    with open(INDEX, 'wb') as f:
        f.write(s.encode('utf-8'))
    print('APPLIED wrote %+d chars (backup %s)' % (len(s) - size0, os.path.basename(bak)))


if __name__ == '__main__':
    main()
