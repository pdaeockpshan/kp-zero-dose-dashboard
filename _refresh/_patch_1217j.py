# -*- coding: utf-8 -*-
"""Follow-up to _patch_1217i: the strings that still said "day 5" while showing the Total span.

The Total basis was landed in 1217i on every figure and label a reader compares (KPI cards, table
columns, indicator names, map caption, hint, deck slides, brief tiles).  What was left behind were
the provenance/caption lines that hard-code the campaign day instead of the selected span, so with
Total picked the WhatsApp summary head still read "Day 5, filing continues", the workbook subtitle
"day 5", the deck cover "day 5" and the brief "at day 5" - a cumulative figure wearing a day label,
which is exactly the mislabel class the owner rejects.

Day-wise output is unchanged: every replacement reduces to the old text when cdIsTotal() is false,
so the same needle produces the same string for a numeric day.

Run with --apply to write; without it, only the report is printed.
"""
import io
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INDEX = os.path.join(REPO, 'index.html')

PAIRS = [
    # ---------- download dialog: state the basis next to the read vintage ----------
    ('dl basis row',
     r"""  ['Coverage read',CDLIVE.read+' \u00b7 day '+(CDLIVE.day||1)],""",
     r"""  ['Coverage read',CDLIVE.read+' \u00b7 day '+(CDLIVE.day||1)],
  ['Figures shown',CDY.camp!=='DEC-26-1'?'complete-round register, not a day read':(cdIsTotal()?('total \u2014 days 1\u2013'+cdDayFiled()+' filed, added together'):('day-'+CDY.dayBasis+' columns beside the cumulative coverage'))],"""),

    # ---------- insights panel ----------
    ('ins quiet',
     r"""' filed neither a coverage nor a household figure at day '+(CDLIVE.day||1)+' (""",
     r"""' filed neither a coverage nor a household figure '+(cdIsTotal()?('across days 1\u2013'+cdDayFiled()):('at day '+(CDLIVE.day||1)))+' ("""),

    # ---------- WhatsApp / share text ----------
    ('share span',
     r""" L.push((F.isDec?'Day '+(CDLIVE.day||1)+', filing continues':'Completed round')""",
     r""" L.push((F.isDec?(F.tot?('Days 1\u2013'+cdDayFiled()+' total, filing continues'):('Day '+(CDLIVE.day||1)+', filing continues')):'Completed round')"""),

    # ---------- workbook subtitle ----------
    ('xl span',
     r"""(isDec?'day '+(CDLIVE.day||1)+' \u00b7 read '+CDLIVE.read:'complete round')""",
     r"""(isDec?(cdIsTotal()?('total across days 1\u2013'+cdDayFiled()+' \u00b7 read '+CDLIVE.read):('day '+(CDLIVE.day||1)+' \u00b7 read '+CDLIVE.read)):'complete round')"""),

    # ---------- deck: one span token for the cover and the coverage slide ----------
    ('deck span',
     r"""  const nd=CDLIVE.day||1,stamp=cdStamp();""",
     r"""  const nd=CDLIVE.day||1,stamp=cdStamp(),spanT=cdIsTotal()?('days 1\u2013'+cdDayFiled()+' filed'):('day '+nd);"""),
    ('cover span',
     r"""  sl.addText('Daily situation report \u2014 '+(isDec?'day '+nd:'complete round'),""",
     r"""  sl.addText('Daily situation report \u2014 '+(isDec?spanT:'complete round'),"""),
    ('covslide span',
     r"""(isDec?'day '+nd+' \u00b7 IDIMS coverage read '+CDLIVE.read:'complete round')""",
     r"""(isDec?spanT+' \u00b7 IDIMS coverage read '+CDLIVE.read:'complete round')"""),

    # ---------- A4 brief decisions ----------
    ('bdec low',
     r"""'The scope stands at '+cdBPct(F.cov,2)+' at day '+(CDLIVE.day||1)+'; across the '""",
     r"""'The scope stands at '+cdBPct(F.cov,2)+' '+(F.tot?('after days 1\u2013'+cdDayFiled()):('at day '+(CDLIVE.day||1)))+'; across the '"""),
    ('bdec quiet',
     r"""' show 0% because neither a coverage nor a household figure was filed at day '+(CDLIVE.day||1)+' \u2014 not because""",
     r"""' show 0% because neither a coverage nor a household figure was filed '+(F.tot?('across days 1\u2013'+cdDayFiled()):('at day '+(CDLIVE.day||1)))+' \u2014 not because"""),

    # ---------- A4 brief page 1 ----------
    ('brief daytxt',
     r""" const dayTxt=isDec?'day '+(CDLIVE.day||1):'the completed round';""",
     r""" const dayTxt=isDec?(F.tot?('days 1\u2013'+cdDayFiled()):('day '+(CDLIVE.day||1))):'the completed round';"""),
    ('brief sect',
     r""" y=cdBSect(x,y,'Where the round stands','at '+ (isDec?'day '+(CDLIVE.day||1):'completion'));""",
     r""" y=cdBSect(x,y,'Where the round stands',isDec?(F.tot?('cumulative, days 1\u2013'+cdDayFiled()):('at day '+(CDLIVE.day||1))):'at completion');"""),
]


def pure_crlf(s):
    assert '\n' not in s.replace('\r\n', ''), 'master gained a bare LF'
    return s


def main():
    apply = '--apply' in sys.argv
    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    original = s
    size0 = len(s)
    n0 = len(re.findall(r'cdIsTotal[(][)]', s))

    for name, old, new in PAIRS:
        old = old.replace('\n', '\r\n')
        new = new.replace('\n', '\r\n')
        c = s.count(old)
        assert c == 1, 'needle %s occurs %d times, expected 1' % (name, c)
        s = s.replace(old, new, 1)
        print('ok  %-16s %+d chars' % (name, len(new) - len(old)))

    pure_crlf(s)
    # the span token must be defined before both deck uses
    assert s.count('spanT=cdIsTotal()') == 1
    assert s.count('isDec?spanT:') == 1 and s.count('isDec?spanT+\'') == 1
    assert s.count("'Figures shown'") == 1
    # no day-hard-coded caption may survive inside a total-aware branch
    assert s.count(r"F.tot?('Days 1\u2013'") == 1 and s.count(r"F.tot?('after days 1\u2013'") == 1
    assert s.count(r"dayTxt=isDec?(F.tot?") == 1
    # exactly four new cdIsTotal() sites; the others ride on F.tot, which is the same test
    n1 = len(re.findall(r'cdIsTotal\(\)', s))
    assert n1 == n0 + 4, 'cdIsTotal sites moved %d -> %d, expected +4' % (n0, n1)

    if not apply:
        print('DRY RUN - %+d chars, file unchanged (%d -> %d)' % (len(s) - size0, size0, len(s)))
        assert s != original
        return
    bak = os.path.join(HERE, '_bak_index_before_total1217j.html')
    shutil.copyfile(INDEX, bak)
    assert io.open(bak, encoding='utf-8', newline='').read() == original, 'backup drifted'
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(s)
    print('APPLIED  wrote %+d chars (backup %s)' % (len(s) - size0, os.path.basename(bak)))


if __name__ == '__main__':
    main()
