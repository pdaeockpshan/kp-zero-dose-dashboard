# -*- coding: utf-8 -*-
r"""Stage E - make the campaign deck state the vintages its own payloads carry.

Owner instruction: "check the overall data for SNID NOV and NID DEC-2026 in this section as campaigns are
concluded now". Stage A re-based the overview onto the concluded close-out reads, but the deck built from
the same payloads still typed its source dates by hand, and two of them are now wrong: the household
figures come from NOVF (11-Dec close-out, not the 11-Nov portal table) and the ICM cluster forms were
re-downloaded complete on 09-Dec, while the slide said cluster forms were last in 04-Nov - the monitoring
and cluster dates were effectively swapped. Every date below is read out of the payload it describes.

Also: the district-grain rows added in stage D carried their internal join key ('~@BANNU') into the Code
column and the CSV download, so that key is now blanked.

Anchors and replacements are written verbatim with {DOT}/{DIV}/{EMD}/{END}/{LQ}/{RQ}/{ARR}/{BS} tokens,
because the installed source mixes real non-ASCII characters with \uXXXX escape text.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import run  # noqa: E402

NL = chr(13) + chr(10)
TOK = {'{DOT}': chr(183), '{DIV}': chr(247), '{EMD}': chr(8212), '{END}': chr(8211),
       '{LQ}': chr(8220), '{RQ}': chr(8221), '{ARR}': chr(8594), '{BS}': chr(92)}
E = []


def t(x):
    for k, v in TOK.items():
        x = x.replace(k, v)
    for k in TOK:
        assert k not in x, 'stage E: unresolved token %s' % k
    return x


def ed(label, old, new, cnt=1):
    E.append({'label': label, 'old': t(old), 'new': t(new), 'cnt': cnt, 'guard': True})


# ---------- E1: no internal join key in the owner-facing Code column or CSV ----------
ed('agg code blank', 'r.agg=1;', "r.agg=1; r.c='';")

# ---------- E2: read the UC-wise stamp out of NOVUC's own asof prose ----------
ed('c3UcRead helper',
   "function c3IcmMeta(){const I=(typeof ICMDN!=='undefined'&&ICMDN)||null;" + NL +
   " return I&&typeof cqMeta==='function'&&I.camp?cqMeta(I.camp)||null:null;}",
   "function c3IcmMeta(){const I=(typeof ICMDN!=='undefined'&&ICMDN)||null;" + NL +
   " return I&&typeof cqMeta==='function'&&I.camp?cqMeta(I.camp)||null:null;}" + NL +
   "function c3UcRead(){const s=(typeof NOVUC!=='undefined'&&NOVUC.asof)||'';" + NL +
   "  const m=/read\\s+(\\d{1,2}-[A-Za-z]{3}-\\d{4}( \\d{2}:\\d{2})?)/.exec(s); return m?m[1]:'not embedded';}")

# ---------- E3: the deck locals that carry the vintages ----------
ed('deck vintage locals',
   " const IM=(typeof ICMDN!=='undefined'&&ICMDN)||{u:[]}, IMM=c3IcmMeta();",
   " const IM=(typeof ICMDN!=='undefined'&&ICMDN)||{u:[]}, IMM=c3IcmMeta();" + NL +
   "  const NV=(typeof NOVF!=='undefined'&&NOVF)||{}, ICQ=(typeof ICMQ!=='undefined'&&ICMQ)||{}," + NL +
   "       UCRD=c3UcRead(), NRD=new Set(NR.map(r=>r.d||'')).size;")

# ---------- E4: slide 1 footer ----------
ed('deck sources footer',
   "'Built '+DATE+' {DOT} sources: EOC portal coverage summary (11-Nov 16:01), IDIMS forms 24 / 12 / 11 / 10 (11-Nov),"
   " LQAS lot review, PCM series, AFP.REC / AFPLAB.REC, KP EPI-MIS'",
   "'Built '+DATE+' {DOT} sources: EOC portal coverage summary (UC-wise table '+UCRD+', district close-out read '" + NL +
   "    +c3Dk(NV.asof)+'), IDIMS form 11 clusters '+c3Dk(IM.asof)+', team / fixed / supervisor forms '+c3Dk(ICQ.asof)" + NL +
   "    +', LQAS lot review, PCM series, AFP.REC / AFPLAB.REC, KP EPI-MIS'")

# ---------- E5: slide 2 background, every figure from the payload ----------
ed('deck districts kpi', "{l:'Districts',v:'27'}", "{l:'Districts',v:n0(NRD)}")
ed('deck overall target sub', "s:'administrative basis, 996 UCs'",
   "s:'administrative basis, '+n0(T.ucs)+' UCs'")
ed('deck status row',
   "['Status','Coverage read 11-Nov-2026 16:01; monitoring forms last received 11-Nov, cluster forms 04-Nov']",
   "['Status','Coverage: district close-out read '+c3Dk(NV.asof)+' over the '+UCRD+' UC-wise table; '" + NL +
   "     'team / fixed / supervisor forms '+c3Dk(ICQ.asof)+', ICM cluster forms '+c3Dk(IM.asof)]")
ed('deck basis row',
   "['Coverage basis','Household target 4,183,183; administrative target 4,808,167 {EMD} both reported here, never blended']",
   "['Coverage basis','Household target '+n0(T.tgt)+'; administrative target '+n0(OV.tg)" + NL +
   "     +' {EMD} both reported here, never blended']")

# ---------- E6: slide 4 subtitle ----------
ed('deck district slide subtitle',
   "'Household basis: vaccinated {DIV} household target, all 27 districts'",
   "'Household basis: vaccinated {DIV} household target, all '+NRD+' districts'")


def main(s):
    for e in E:
        n = s.count(e['old'])
        assert n == e['cnt'] or n == 0, 'stage E: %s found %d times, expected %d' % (e['label'], n, e['cnt'])
        assert n != 0, 'stage E: %s already applied (anchor missing)' % e['label']
        s = s.replace(e['old'], e['new'])
    print('[e] %d edits applied' % len(E))
    return s


if __name__ == '__main__':
    run('e-deck-vintage', main)
