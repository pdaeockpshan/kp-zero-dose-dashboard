# -*- coding: utf-8 -*-
"""Stage G5 (21-Dec-2026): the Campaigns > Daily analysis module still speaks of NID Dec-26 as a
round that is filing right now. The round is closed (NDCOV.closed) and its concluded coverage sits on
the NDCOV.read close-out export, while the day grid itself is the CDLIVE read and is no longer
refreshed. Every figure here is derived from those payloads; no date is typed.

Sites: the district-table caption, the insights strip and its WhatsApp copy, the workbook provenance
row, two deck captions, the EOC coordinator brief (header, narrative, footer) and the pane hint.
The 'Not yet filed' insight header and the 'Day N' nav badge are the same live claim in short form."""
import _cqd_lib as L

J = lambda ls: '\r\n'.join(ls)  # noqa: E731

HELPERS = J([
    "function cdDecClosedDay(){const C=(typeof NDCOV!=='undefined'&&NDCOV)||null;"
    "return C&&C.closed?c3Dk(C.closed):'close date not embedded';}",
    "function cdDecCloseRead(){const C=(typeof NDCOV!=='undefined'&&NDCOV)||null;"
    "return C&&C.read?C.read:'close-out read not embedded';}",
])

CDAYFILED = "function cdDayFiled(){return Math.max(1,Math.min(5,CDLIVE.day||1));}"


def patch(s):
    # ---------- the two derived close-state helpers ----------
    s = L.one(s, CDAYFILED, HELPERS + '\r\n' + CDAYFILED, 'close-state helpers')

    # ---------- district table caption ----------
    s = L.one(
        s,
        "read '+CDLIVE.read+' (day '+CDLIVE.day+' of the campaign, cumulative; filing continues through the day). Daily target",
        "read '+CDLIVE.read+' (day '+CDLIVE.day+' of the campaign, cumulative; the round closed '"
        "+cdDecClosedDay()+' on the '+cdDecCloseRead()+' close-out read, so this grid is frozen at that capture). Daily target",
        'district caption',
    )

    # ---------- insights strip ----------
    s = L.one(s, "if(quiet.length)out.push({h:'Not yet filed',",
              "if(quiet.length)out.push({h:'Filed no figure',", 'quiet header')

    # ---------- WhatsApp share copy ----------
    s = L.one(
        s,
        "L.push((F.isDec?(F.tot?('Days 1\\u2013'+cdDayFiled()+' total, filing continues'):('Day '+(CDLIVE.day||1)+', filing continues')):'Completed round')+' \\u00b7 read '+CDLIVE.read);",
        "L.push((F.isDec?(F.tot?('Days 1\\u2013'+cdDayFiled()+' total, round closed '+cdDecClosedDay())"
        ":('Day '+(CDLIVE.day||1)+', round closed '+cdDecClosedDay())):'Completed round')+' \\u00b7 grid read '+CDLIVE.read);",
        'share header',
    )
    s = L.one(
        s,
        "  +(F.isDec?'Filing continues, so these figures move during the day.':'Round complete.')+'_');",
        "  +(F.isDec?('The round closed '+cdDecClosedDay()+' and its close-out coverage was read '+cdDecCloseRead()"
        "+', so these day figures no longer move \\u2014 the concluded round figures sit on Campaigns \\u2192 Overview.')"
        ":'Round complete.')+'_');",
        'share footer',
    )

    # ---------- workbook provenance row ----------
    s = L.one(
        s,
        "' \\u2014 filing continues through the day.':'EOC Reports Campaign Coverage, district view, complete round.'",
        "' \\u2014 the round closed '+cdDecClosedDay()+', so this day grid is frozen at that read.'"
        ":'EOC Reports Campaign Coverage, district view, complete round.'",
        'workbook provenance',
    )

    # ---------- daily SITREP deck cover line ----------
    s = L.one(
        s,
        "sl.addText(isDec?'Coverage read '+CDLIVE.read+'; filing continues through the day.':'Complete round; the admin table is closed.',",
        "sl.addText(isDec?('Coverage read '+CDLIVE.read+'; round closed '+cdDecClosedDay()+'.')"
        ":'Complete round; the admin table is closed.',",
        'deck cover line',
    )

    # ---------- deck sources slide ----------
    s = L.one(
        s,
        "export, read '+CDLIVE.read+'; filing continues through the day.'",
        "export, read '+CDLIVE.read+'; the round closed '+cdDecClosedDay()+', so this grid is frozen at that read.'",
        'deck sources line',
    )
    s = L.one(s, 'every day-scoped figure is the days filed so far added up.',
              'every day-scoped figure is the days that district filed, added up.', 'deck total basis')

    # ---------- EOC coordinator brief ----------
    s = L.one(
        s,
        "(isDec?'Read '+CDLIVE.read+' \\u00b7 filing continues through the day':'Complete round \\u00b7 read '+CDLIVE.read)",
        "(isDec?('Read '+CDLIVE.read+' \\u00b7 round closed '+cdDecClosedDay()):('Complete round \\u00b7 read '+CDLIVE.read))",
        'brief header',
    )
    s = L.one(
        s,
        "+(isDec?'Coverage is read at '+CDLIVE.read+' and filing continues, so every figure here will move before the round closes.':"
        "'The round is complete, so these figures are final for the campaign.');",
        "+(isDec?('Coverage is read at '+CDLIVE.read+'; the round closed '+cdDecClosedDay()+', so these figures no longer move.'):"
        "'The round is complete, so these figures are final for the campaign.');",
        'brief narrative',
    )
    s = L.one(
        s,
        "read '+CDLIVE.read+'; filing continues through the day. ICM clusters: IDIMS form 11.",
        "read '+CDLIVE.read+'; the round closed '+cdDecClosedDay()+'. ICM clusters: IDIMS form 11.",
        'brief footer',
    )

    # ---------- pane hint ----------
    s = L.one(s, "+' filed, campaign at day '+(CDLIVE.day||1)", "+' filed, grid through day '+(CDLIVE.day||1)", 'hint span phrase')
    s = L.one(
        s,
        "+'</b> \\u2014 filing continues through the day; recorded zero dose",
        "+'</b> \\u2014 the round closed '+cdDecClosedDay()+', so this grid is frozen at the read above; recorded zero dose",
        'hint live claim',
    )

    # ---------- nav badge: the grid spans days 1-N, it is no longer "today" ----------
    s = L.one(s, "el('bCD').textContent='Day '+(CDLIVE.day||1);",
              "el('bCD').textContent='Days 1\\u2013'+cdDayFiled();", 'nav badge')
    s = L.one(s, '<span class="badge" id="bCD">Day 5</span>',
              '<span class="badge" id="bCD">Days 1' + chr(8211) + '5</span>', 'static badge')
    return s


if __name__ == '__main__':
    L.run('g5', patch)
