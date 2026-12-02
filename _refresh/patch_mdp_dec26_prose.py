#!/usr/bin/env python3
"""Make the mdep day chips, hint and full note campaign-aware (NID Dec-26)."""
import io, re, sys

P = 'index.html'
s = io.open(P, 'r', encoding='utf-8', newline='').read()


def rep(old, new, n=1):
    global s
    old = old.replace('\n', '\r\n')
    new = new.replace('\n', '\r\n')
    got = s.count(old)
    assert got == n, 'anchor count %d != %d: %r' % (got, n, old[:70])
    s = s.replace(old, new)


# A) day-chip subtitles: DEC runs 5 active + 3 catch-up for every district
rep(""" const dd=mdpVal('mdpDist');if(dd)return mdpPhase(dd,d);
 if(d<=3)return 'active \u00b7 all';""",
    """ const dd=mdpVal('mdpDist');if(dd)return mdpPhase(dd,d);
 if(MDC==='DEC-26'){if(d<=5)return 'active \u00b7 all';if(d<=8)return 'catch-up \u00b7 all';return 'extended';}
 if(d<=3)return 'active \u00b7 all';""")

# B) hint: day model sentence
rep("""  +esc(mdpDayLbl().toLowerCase())+'. Every district reports <b>3 active + 2 catch-up = 5</b> days; '
  +'Peshawar and Khyber <b>5 + 2 = 7</b>. Days after that are extended catch-up asked for by a district, '
  +'so the day list stays open to day '+MDP_MAXD+'. '""",
    """  +esc(mdpDayLbl().toLowerCase())+'. '
  +(MDC==='DEC-26'
   ?'Every district reports <b>5 active + 3 catch-up = 8</b> days; days after that are extended catch-up asked for by a district, so the day list stays open to day '+MDP_MAXD+'. '
   :'Every district reports <b>3 active + 2 catch-up = 5</b> days; Peshawar and Khyber <b>5 + 2 = 7</b>. Days after that are extended catch-up asked for by a district, so the day list stays open to day '+MDP_MAXD+'. ')""")

# C) hint: how a return is collected
rep("""  +'Districts submit the <b>online morning form</b> or update their row in the shared district sheet; both are read '""",
    """  +(MDC==='DEC-26'
   ?'Each district updates its own row in the shared district sheet; the sheet is read '
   :'Districts submit the <b>online morning form</b> or update their row in the shared district sheet; both are read ')""")

# D) full note: campaign days
rep(""" 'Campaign days. Every district runs 3 active days + 2 catch-up days = 5. Peshawar and Khyber run 5 active days + 2 catch-up days = 7. A district can ask for extended catch-up; those days follow its last catch-up day and only the districts that asked appear on them.',""",
    """ (MDC==='DEC-26'
  ?'Campaign days. Every district runs 5 active days + 3 catch-up days = 8, matching the eight day tabs (Day-1st to Day-8th) in the shared district sheet; Day-8th is the spare extension tab. A district can ask for extended catch-up; those days follow its last catch-up day and only the districts that asked appear on them.'
  :'Campaign days. Every district runs 3 active days + 2 catch-up days = 5. Peshawar and Khyber run 5 active days + 2 catch-up days = 7. A district can ask for extended catch-up; those days follow its last catch-up day and only the districts that asked appear on them.'),""")

# E) full note: collecting a return
rep(""" 'Collecting a return. Districts fill the online morning form, or edit their own row in the shared district sheet where the connection is poor; both are read when the tab opens and the later time of update wins for each district and day. The form asks for counts only and not for planned teams, so planned teams come from the plan saved in this browser. If a district cannot open the form, download the template for a day and import the returned sheet here.',""",
    """ (MDC==='DEC-26'
  ?'Collecting a return. Each district edits its own row in the shared district sheet, one tab per campaign day; the sheet is read when the tab opens and the later time of update wins for each district and day. Planned teams are not asked on the sheet, so they come from the campaign plan in this browser. If a district cannot reach the sheet, download the template for a day and import the returned sheet here.'
  :'Collecting a return. Districts fill the online morning form, or edit their own row in the shared district sheet where the connection is poor; both are read when the tab opens and the later time of update wins for each district and day. The form asks for counts only and not for planned teams, so planned teams come from the plan saved in this browser. If a district cannot open the form, download the template for a day and import the returned sheet here.'),""")

# F) full note: Blockers sheet line
m = re.search(r" 'Sheet \"Blockers\"[^\r\n]*',", s)
assert m, 'blockers line not found'
old_b = m.group(0)
body = old_b[:-1]  # drop the trailing element comma
new_b = (" (MDC==='DEC-26'\n"
         "  ?'Blocked UCs. This round\u2019s district sheet has no Blockers tab; each day tab records, per district, why teams were short (a fixed reason list) with the counts, and that is what the \u201cLate deployment and blocked UCs\u201d card reads.'\n"
         "  :" + body + "),")
s = s.replace(old_b, new_b, 1)

# G) full note: awaited recompute wording
rep(""" 'Awaited counts and the team deployment % are recomputed on import and on a form read; the sheet values are not trusted.""",
    """ 'Awaited counts and the team deployment % are recomputed on import and on each feed read; the sheet values are not trusted.""")

# H) full note: privacy line
m = re.search(r" 'Privacy\.[^\r\n]*',", s)
assert m, 'privacy line not found'
old_p = m.group(0)
body_p = old_p[:-1]
new_p = (" (MDC==='DEC-26'\n"
         "  ?'Privacy. Column F (last team deployed, team number, AIC names) and the free-text remarks are never collected or stored, and no name, e-mail or phone number is read from an imported sheet. The district sheet is public because this page is public: it carries district counts, geography, times and fixed reason lists only, and none of its columns is free text. Keep names out of the plan this tab holds.'\n"
         "  :" + body_p + "),")
s = s.replace(old_p, new_p, 1)

# I) full note: storage line covers campaigns with and without a form
rep(""" Form answers and sheet rows live in Google, which this page only reads.""",
    """ Sheet rows (and form answers where a campaign has a form) live in Google, which this page only reads.""")

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('PATCHED', P, 'len', len(s), 'crlf', s.count('\r\n'), 'lf', s.count('\n'))
