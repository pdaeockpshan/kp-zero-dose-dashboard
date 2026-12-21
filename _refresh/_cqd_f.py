# -*- coding: utf-8 -*-
"""Stage F (21-Dec-2026): re-base the programme brief and district monitor brief wording on the
concluded NID Dec-26 round and the undated NID Jan-2027 horizon.

No new figures are introduced. Every round state named here is already carried in the payloads:
NDCOV.closed = 2026-12-18, NDCOV.read = the 20-Dec close-out vintage, CQ.meta['DEC-26-1'].start.
The December action rows keep their filed dates and are relabelled as such rather than re-dated."""
import _cqd_lib as L

PANE_TITLE_O = "'<h1>The 2026 campaign year, and what December has to fix</h1>'"
DERIVED = r"'+ (typeof NDCOV!=='undefined'&&NDCOV.read?NDCOV.read:'not embedded') +'"


def patch(s):
    # ---------- A4 live pane (rbSheet) ----------
    assert s.count(PANE_TITLE_O) == 1, 'pane title'
    s = s.replace(PANE_TITLE_O, "'<h1>The 2026 campaign year, and what the January round has to fix</h1>'")

    s = L.one(
        s,
        'SNID Nov-26 has concluded and NID Dec-26 starts on 12 December, so the decisions are timed to that round.',
        'SNID Nov-26 and NID Dec-26 have both concluded, the December close-out being read from the '
        + DERIVED
        + ' portal export, and the next round, NID Jan-2027, has no date communicated yet, so the actions below are carried into it.',
        'pane intro',
    )

    s = L.one(
        s,
        'Decision horizon</b><span>NID Dec-26, starting 12 December 2026</span>',
        '<b>Decision horizon</b><span>NID Jan-2027, dates awaited</span>',
        'pane horizon',
    )

    s = L.one(
        s,
        "<p class=\"rb-note\">'+h(deliveryNote(D))+'</p></div>'+",
        "<p class=\"rb-note\">'+h(deliveryNote(D))+' NID Dec-26 has since concluded, on the "
        + DERIVED
        + " read, but this campaign-year track stops at SNID Nov-26; the December figures are carried in the Campaigns overview and the Comparison section.</p></div>'+",
        'pane section 1 note',
    )

    s = L.one(
        s,
        '<div class="rb-h">4 · Decisions before 12 December</div><table class="rb-tbl"><thead><tr><th>Action</th><th>Owner</th><th>By when</th>',
        '<div class="rb-h">4 · The December action set, carried into the January round</div>'
        '<table class="rb-tbl"><thead><tr><th>Action</th><th>Owner</th><th>Date as filed</th>',
        'pane section 4',
    )

    s = L.one(
        s,
        "<tbody>'+dec+'</tbody></table></div>'+",
        "<tbody>'+dec+'</tbody></table>"
        '<p class="rb-note">Every date in the third column fell inside the NID Dec-26 round, which has concluded. '
        'The dashboard does not re-verify whether an action was met, so each one stays open until it is checked '
        "against the NID Jan-2027 return.</p></div>'+",
        'pane section 4 note',
    )

    # ---------- 15-slide deck (rbDeck) ----------
    s = L.one(
        s,
        "s.addText('The 2026 campaign year, and what December has to fix',{",
        "s.addText('The 2026 campaign year, and what the January round has to fix',{",
        'deck cover title',
    )
    s = L.one(
        s,
        "'Decision horizon: NID Dec-26, starting 12 December 2026'",
        "'Decision horizon: NID Jan-2027, dates awaited'",
        'deck cover horizon',
    )
    s = L.one(
        s,
        "base('For decision  ·  NID Dec-26','Executive summary: three findings, three decisions',true)",
        "base('For decision  ·  NID Jan-2027','Executive summary: three findings, three decisions',true)",
        'deck slide 2 kicker',
    )
    s = L.one(s, "'DECISIONS BEFORE 12 DECEMBER'", "'ACTIONS CARRIED INTO JANUARY'", 'deck slide 2 column head')
    s = L.one(s, 'These should take the first supervisor visits of NID Dec-26.',
             'These should take the first supervisor visits of NID Jan-2027.', 'deck priority-1 line')
    s = L.one(s, 'so a weak round stalls the tracker into December.',
             'so a weak round stalls the tracker into the January round.', 'deck closure line')
    s = L.one(
        s,
        "base('Data quality  ·  before the December round','Four gates stand between Dec-26 and a trusted total',true)",
        "base('Data quality  ·  carried into the January round','Four gates stand between the Dec-26 return and a trusted total',true)",
        'deck slide 12 kicker',
    )
    s = L.one(
        s,
        "{text:'BY WHEN',options:{bold:true,color:C.pri,fontSize:8.5}}",
        "{text:'DATE AS FILED',options:{bold:true,color:C.pri,fontSize:8.5}}",
        'deck slide 14 header',
    )
    s = L.one(
        s,
        "s.addTable(rows,{x:0.67,y:1.55,w:11.95,colW:[4.6,3.1,1.35,2.9],rowH:0.62,fontFace:FF,valign:'middle',"
        "border:{type:'solid',color:C.line,pt:0.5},fill:{color:C.panel},margin:0.06});",
        "s.addTable(rows,{x:0.67,y:1.55,w:11.95,colW:[4.6,3.1,1.35,2.9],rowH:0.62,fontFace:FF,valign:'middle',"
        "border:{type:'solid',color:C.line,pt:0.5},fill:{color:C.panel},margin:0.06});\r\n"
        "  s.addText('Every date in the DATE AS FILED column fell inside the NID Dec-26 round, which has concluded. "
        "The dashboard does not re-verify whether an action was met, so each one stays open until it is checked "
        "against the NID Jan-2027 return.',{x:0.67,y:6.05,w:11.95,h:0.5,fontSize:9.5,color:C.mut,fontFace:FF,valign:'top'});",
        'deck slide 14 note',
    )

    # both footers
    s = L.one(s, 'next review after NID Dec-26', 'next review after NID Jan-2027', 'brief footers', cnt=2)

    # ---------- district monitor brief ----------
    s = L.one(
        s,
        "'<div class=\"rb-sec\"><div class=\"rb-h\">5 · Decisions before NID Dec-26</div>'+actionsHtml(D)+'</div>'+",
        "'<div class=\"rb-sec\"><div class=\"rb-h\">5 · Pre-round actions set before NID Dec-26</div>'+actionsHtml(D)+'"
        "<p class=\"pd-note\">These actions and their dates were filed against the NID Dec-26 round, which concluded "
        "on 18 December 2026. NID Jan-2027 has no date communicated and no NEAP grid loaded, so nothing here is "
        "re-based on it.</p></div>'+",
        'monitor section 5',
    )
    s = L.one(s, 'NID Dec-26 starts 12 Dec 2026', 'NID Dec-26 concluded 18 Dec 2026', 'monitor footer')
    s = L.one(
        s,
        "then the actions that belong to the district and to the technical team.'",
        "then the actions that belong to the district and to the technical team. The action dates were set before the "
        "NID Dec-26 round, which concluded on 18 December 2026; NID Jan-2027 has no date communicated yet.'",
        'monitor deck cover line',
    )
    s = L.one(
        s,
        "{text:'BY WHEN',options:{bold:true,color:C.pri,fontSize:8.2}}",
        "{text:'DATE AS FILED',options:{bold:true,color:C.pri,fontSize:8.2}}",
        'monitor deck slide 7 header',
    )
    s = L.one(
        s,
        "The provincial monitor will hold these measures against the district\u2019s own returns after the round.",
        "The provincial monitor holds these measures against the district\u2019s own returns for the concluded NID Dec-26 round.",
        'monitor deck slide 7 body',
    )
    return s


if __name__ == '__main__':
    L.run('f', patch)
