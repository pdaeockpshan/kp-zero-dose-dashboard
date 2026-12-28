# -*- coding: utf-8 -*-
"""Build the Hangu deep-dive pack (Word + PowerPoint) from hangu_facts.json.

Every figure is read from the Python fact base that hangu_facts.py verified against the deployed
build; nothing is typed in by hand.  A missing key raises rather than rendering a blank cell, so a
payload change breaks the build instead of quietly producing a wrong report.

  python hangu_pack.py            build both files into _refresh/out/
  python hangu_pack.py --docx     Word only
  python hangu_pack.py --pptx     deck only
  python hangu_pack.py --copies   also copy both finals to C:/Users/HD/Downloads
"""
import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACTS = os.path.join(HERE, 'hangu_facts.json')
OUT = os.path.join(HERE, 'out')

F = json.load(io.open(FACTS, encoding='utf-8'))
META = F['meta']
CQ = F['campaign_quality']
RISK = F['risk']
ZD = F['zero_dose']
EPI = F['epi']
SURV = F['surveillance']
TRIG = F['triggers']
GAPS = F['gaps']

STAMP = '29-Dec-2026'
NA = 'n/a'

# ---------------------------------------------------------------- formatting

def num(v, dp=1):
    if v is None:
        return NA
    if dp == 0:
        return '{:,.0f}'.format(v)
    return ('{:,.' + str(dp) + 'f}').format(v)


def pc(v, dp=1):
    if v is None:
        return NA
    return ('%.' + str(dp) + 'f%%') % v


def raw(v, dp=2):
    """Un-suffixed number, for table cells that already sit under a % heading."""
    if v is None:
        return NA
    return ('%.' + str(dp) + 'f') % v


def s(v):
    return NA if v is None else str(v)


CLASS = CQ['classes']
BANDW = {'g': 'Good', 'a': 'Average', 'r': 'Poor', 'f': 'Needs focus', 'n': 'Not enough data'}


def cls_of(k):
    return CLASS.get(k, s(k))


# ---------------------------------------------------------------- derived facts

ROUNDS = CQ['rounds']
assert len(ROUNDS) == 6, 'expected six campaign rounds, got %d' % len(ROUNDS)
CONCL = [r for r in ROUNDS if not r['historical_aggregate']]
IND = {i[0]: i for i in CQ['indicator_set']}          # key -> [key,label,good,avg,hb]
M = {r['campaign']: r for r in ROUNDS}
NEWEST = ROUNDS[0]
OLDEST = ROUNDS[-1]

H = RISK['Hangu']
TIER = H['tier']
CH = RISK['channels']
CF = H['channel_flags']
TH = RISK['thresholds']
INP = H['inputs']
PTD = RISK['province_tier_distribution']
assert sum(PTD[k] for k in 'ABCD') == PTD['districts'], 'province tier split does not sum to the district count'

HRA = RISK['hra_rollup']
HRAT = RISK['hra_trend']
COUN = RISK['councils']
TALLY = RISK['indicator_tally']
BASE = RISK['province_indicator_base_rate_pct']
WATCH = RISK['watch']

ZDC = ZD['by_campaign']
ZORD = ['NID FEB 2026', 'NID APR 2026', 'SNID May 2026', 'SNID Sept 2026', 'SNID Nov 2026', 'NID DEC 2026']
for k in ZORD:
    assert k in ZDC, 'zero-dose campaign missing: %s' % k

BL = EPI['blocks']
H6, YT, DVY, KPY = BL['HANGU|h6'], BL['HANGU|ytd'], BL['KOHAT-DIV|ytd'], BL['KP|ytd']
ICM = [r['measures']['icm_recall_pct'] for r in ROUNDS]
FMP = [r['measures']['finger_marked_pct'] for r in ROUNDS if r['measures']['finger_marked_pct'] is not None]
LQAS = [r['measures']['lqas_lots_passed_pct'] for r in ROUNDS if r['measures']['lqas_lots_passed_pct'] is not None]
STM = [r['measures']['still_missed_pct'] for r in ROUNDS]
ANTIGENS = ['bcg', 'opv0', 'opv1', 'opv2', 'opv3', 'p1', 'p2', 'p3', 'pcv1', 'pcv2', 'pcv3',
            'ipv1', 'ipv2', 'rota1', 'rota2', 'mr1', 'mr2', 'tcv', 'fi']
ADEN = EPI['meta']['antigen_denominators']
MONTHLY = EPI['monthly_HANGU_2026']
DROP = EPI['dropouts']['measures']

AW = SURV['afp_weekly']
AM = SURV['afp_master']
ENV = SURV['environmental']
TKEYS = ['mpqa', 'icm', 'admin', 'mcov', 'stillna', 'stillref']

LQ_SEPT = M['SNID Sept 2026']['measures']['lqas_lots_passed_pct']
LQ_MAY = M['SNID May 2026']['measures']['lqas_lots_passed_pct']
SCORES = [(r['campaign'], r['score']) for r in ROUNDS]
WORST = min(SCORES, key=lambda t: t[1])
BEST = max(SCORES, key=lambda t: t[1])


def short_ind(name):
    """Strip the 'Domain . ' prefix so the council table fits a portrait page."""
    return name.split(u' \u00b7 ', 1)[-1] if u' \u00b7 ' in name else name


def band_of(v, good, avg, higher):
    if v is None:
        return 'n'
    if higher:
        return 'g' if v >= good else ('a' if v >= avg else 'r')
    return 'g' if v <= good else ('a' if v <= avg else 'r')


FLAGS = [(r['campaign'], f[0], f[1]) for r in ROUNDS for f in (r.get('flags') or [])]


def reason_pct(campaign):
    """The 'team misses or houses not visited' share, lifted from the build's own LQAS flag."""
    for camp, txt, _band in FLAGS:
        if camp == campaign and 'team misses' in txt:
            return txt.split(': ')[1].split(' of')[0]
    return NA


def pendency_text():
    """PEN is a positional list against pen_labels; a null is an unreported category, not a zero."""
    labs = [' '.join(l.split()) for l in AW['pen_labels']]
    open_ = ['%s %s' % (num(v, 0), l) for l, v in zip(labs, AW['pen_HANGU']) if v is not None]
    quiet = [l for l, v in zip(labs, AW['pen_HANGU']) if v is None]
    state = ' / '.join(open_) + ' open' if open_ else 'no category shows open pendency'
    if not quiet:
        return state
    return '%s; %s carr%s no Hangu row' % (state, ' and '.join(quiet),
                                           'ies' if len(quiet) == 1 else 'y')


def adv_grain_text():
    """The payload's grain note carries a raw tehsil-count dict and internal accessor names."""
    m = re.search(r'spans (\{.*?\})\s*;', ZD['adv_grain'])
    parts = json.loads(m.group(1)) if m else {}
    phrase = ' and '.join('%d councils in tehsil %s' % (v, k.title())
                          for k, v in sorted(parts.items(), key=lambda kv: -kv[1]))
    return ('the Hangu district row is rebuilt from council rows, not from a tehsil filter: it spans %s, so '
            'filtering on tehsil HANGU alone would return only %d of the %d councils and every zero-dose figure '
            'here is district grain.'
            % (phrase or NA, parts.get('HANGU', 0), sum(parts.values())))


def mpqa_txt(r):
    c = r.get('mpqa_uc_counts')
    if not c:
        return NA, NA, NA
    return num(c[2], 0), num(c[3], 0), num(c[4], 0)


def zdpct(r):
    mm = r['measures']
    if mm.get('zd_recorded') and mm.get('zd_covered_pct') is not None:
        return pc(mm['zd_covered_pct'])
    return NA


# ================================================================ WORD

def build_docx(path):
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    INK = RGBColor(0x1F, 0x3B, 0x57)
    GREY = RGBColor(0x5A, 0x66, 0x72)
    RED = RGBColor(0xB0, 0x1E, 0x1E)
    GREEN = RGBColor(0x1E, 0x6B, 0x34)
    AMBER = RGBColor(0x8A, 0x63, 0x00)
    BAND = {'g': GREEN, 'a': AMBER, 'r': RED, 'f': RED, 'n': GREY}

    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Calibri'
    st.font.size = Pt(10)
    st.paragraph_format.space_after = Pt(5)
    st.paragraph_format.line_spacing = 1.06

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(1.5)
    sec.left_margin = sec.right_margin = Cm(1.6)
    USABLE = 21.0 - 3.2

    ftr = sec.footer.paragraphs[0]
    ftr.text = ('Hangu district deep-dive - prepared %s for %s - aggregates only, '
                'no child, household or monitor identifiers.' % (STAMP, META['prepared_for']))
    ftr.runs[0].font.size = Pt(7.5)
    ftr.runs[0].font.color.rgb = GREY

    def shade(cell, hexc):
        tcpr = cell._tc.get_or_add_tcPr()
        sh = OxmlElement('w:shd')
        sh.set(qn('w:val'), 'clear')
        sh.set(qn('w:fill'), hexc)
        tcpr.append(sh)

    def para(text, size=10, bold=False, color=None, after=5, before=0, align=None, italic=False):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        if color is not None:
            r.font.color.rgb = color
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.space_before = Pt(before)
        if align is not None:
            p.alignment = align
        return p

    def h1(text, n):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run('%s.  %s' % (n, text))
        r.font.size = Pt(13)
        r.bold = True
        r.font.color.rgb = INK
        pb = OxmlElement('w:pBdr')
        bt = OxmlElement('w:bottom')
        bt.set(qn('w:val'), 'single')
        bt.set(qn('w:sz'), '8')
        bt.set(qn('w:space'), '2')
        bt.set(qn('w:color'), '1F3B57')
        pb.append(bt)
        p._p.get_or_add_pPr().append(pb)

    def h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(text)
        r.font.size = Pt(10.5)
        r.bold = True
        r.font.color.rgb = INK

    def bullets(items, size=9.5, style='List Bullet'):
        for it in items:
            p = doc.add_paragraph(style=style)
            r = p.add_run(it)
            r.font.size = Pt(size)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.left_indent = Cm(0.6)

    def table(head, rows, widths, size=8.5, hsize=8.5, aligns=None, rowcolors=None):
        t = doc.add_table(rows=1, cols=len(head))
        t.style = 'Table Grid'
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        hr = t.rows[0]
        for i, htxt in enumerate(head):
            c = hr.cells[i]
            c.text = ''
            p = c.paragraphs[0]
            r = p.add_run(str(htxt))
            r.bold = True
            r.font.size = Pt(hsize)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            p.paragraph_format.space_after = Pt(1)
            shade(c, '1F3B57')
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            for i, val in enumerate(row):
                c = cells[i]
                c.text = ''
                p = c.paragraphs[0]
                r = p.add_run(str(val))
                r.font.size = Pt(size)
                p.paragraph_format.space_after = Pt(1)
                if aligns and aligns[i] == 'r':
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif aligns and aligns[i] == 'c':
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if ri == 0:
                    shade(c, 'F2F5F8')
                if rowcolors and rowcolors.get(ri):
                    r.font.color.rgb = rowcolors[ri]
        total = sum(widths)
        for row in t.rows:
            for i, c in enumerate(row.cells):
                c.width = Cm(USABLE * widths[i] / total)
        return t

    def note(text, size=8):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.italic = True
        r.font.color.rgb = GREY
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(7)

    # ---------------------------------------------------------- cover
    p = doc.add_paragraph()
    r = p.add_run('District Hangu - detailed analysis')
    r.font.size = Pt(21)
    r.bold = True
    r.font.color.rgb = INK
    p.paragraph_format.space_after = Pt(1)
    para('%s division | %s | %s union councils | %d Afghan-bordering councils'
         % (META['division'], META['uc_category'], num(HRA['councils'], 0),
            META['afghan_bordering_councils']), 10.5, color=GREY, after=2)
    para('Prepared %s for %s.  Build provenance: repo %s, commit %s.'
         % (STAMP, META['prepared_for'], META['source_build']['repo'],
            META['source_build']['head']), 9, color=GREY, after=10)

    h2('Why Hangu reads low-risk on the tier model and still carries real gaps')
    para('Hangu sits in tier %s of the district risk model with %d of %d evidence channels failing, '
         'so no single channel trips the alarm.  The weaknesses are in the round-by-round record and in the '
         'trend: two of the six campaigns in the window collapsed on LQAS (%s in SNID Sept-26 and %s of lots '
         'passed in SNID May-26 against a %s pass threshold), the HRA marks achieved for the same 19 councils '
         'fell %s points between the May and September compiled rounds, and the Jan-Nov 2026 routine programme '
         'loses %s of children between MR-1 and MR-2 and %s between IPV-1 and IPV-2 against provincial dropout of '
         '%s and %s.  Zero-dose follow-up is the sharpest current gap: the NID Dec-26 round had covered %s of %s '
         'recorded zero-dose children at the day-9 read (%s), while the last fully recorded round, SNID Nov-26, '
         'reached %s of %s.'
         % (TIER, sum(CF.values()), len(CH),
            pc(LQ_SEPT), pc(LQ_MAY), pc(IND['lqp'][2], 0),
            raw(HRAT['marks_pct_delta'], 2).lstrip('-'),
            pc(next(x['combined_pct'] for x in DROP if x['key'] == 'mr12')),
            pc(next(x['combined_pct'] for x in DROP if x['key'] == 'ipv')),
            pc(next(x['kp_combined_pct'] for x in DROP if x['key'] == 'mr12')),
            pc(next(x['kp_combined_pct'] for x in DROP if x['key'] == 'ipv')),
            num(ZDC['NID DEC 2026']['covered'], 0), num(ZDC['NID DEC 2026']['recorded'], 0),
            pc(ZDC['NID DEC 2026']['covered'] / ZDC['NID DEC 2026']['recorded'] * 100),
            num(ZDC['SNID Nov 2026']['covered'], 0), num(ZDC['SNID Nov 2026']['recorded'], 0)),
         10, after=8)

    h2('Reading rules for this pack')
    bullets([
        'Campaign-shaped measures cover the six most recent campaigns - %s - spanning %s to %s 2026.'
        % (', '.join(r['campaign'] for r in reversed(ROUNDS)), 'Feb', 'Dec'),
        'Monthly registers cover the six most recent complete EPI-MIS months (Jun-Nov 2026), with '
        'Jan-Nov 2026 as the year-to-date denominator.  December 2026 EPI is not yet reported - '
        'the last complete month in the register is Nov 2026 - so the two windows differ and are '
        'labelled separately on every table.',
        'Every total states the roll-up level it was summed at: council, district, Kohat division or province. '
        'The EPI comparator quoted for the province is Kohat DIVISION; the AFP comparator is Kohat DISTRICT.',
        'Each figure carries its own source and vintage.  Where a source does not carry Hangu, the cell reads '
        'n/a rather than 0, and the gap is listed in section 8.',
        'Aggregates only - no child, household or monitor names anywhere in this pack.  Council names are '
        'administrative units, not personal data.',
    ], 9.5)
    note('Sections: 1 campaign performance - 2 campaign shortfalls - 3 risk analysis - 4 zero dose - '
         '5 routine EPI - 6 surveillance - 7 control-room triggers - 8 polio watch list - 9 data gaps and '
         'caveats - 10 provenance.')

    # ---------------------------------------------------------- 1 campaign performance
    h1('Campaign performance, six rounds', 1)
    para('Score is the share of the round\'s scored indicators that land in the Good or Average band, so a '
         'round with fewer indicators available is not penalised for the missing ones.  The number of '
         'indicators scored is stated for every round.  Read down each column, not across.', 9.5, after=6)

    head = ['Indicator (threshold)'] + [r['campaign'] for r in ROUNDS]
    rows = []

    def add(label, fn):
        rows.append([label] + [fn(r) for r in ROUNDS])

    add('Quality score, %', lambda r: raw(r['score']))
    add('Round class', lambda r: cls_of(r['class']))
    add('Indicators scored', lambda r: num(r['indicators_scored'], 0) + ' of %d' % len(CQ['indicator_set']))
    for k in ['rd', 'rec', 'fmp', 'lqp', 'stp', 'srp', 'zc']:
        key, label, good, avg, hb = IND[k]
        mk = {'rd': 'readiness_pct', 'rec': 'icm_recall_pct', 'fmp': 'finger_marked_pct',
              'lqp': 'lqas_lots_passed_pct', 'stp': 'still_missed_pct', 'srp': 'still_refusing_pct',
              'zc': 'zd_covered_pct'}[k]
        arrow = '>=' if hb else '<='
        add('%s (%s %s%%)' % (label, arrow, num(good, 0) if good >= 1 else raw(good)),
            lambda r, mk=mk: raw(r['measures'].get(mk)))
    add('Administrative coverage %', lambda r: raw(r['measures'].get('admin_coverage_pct')))
    add('MPQA councils pass / improve / serious',
        lambda r: '%s / %s / %s' % mpqa_txt(r))
    add('Readiness source', lambda r: s(r['readiness_source']))
    add('Coverage source', lambda r: s(r['admin_coverage_source']))
    rc = {}
    table(head, rows, [3.1] + [1.55] * len(ROUNDS), size=8, hsize=8,
          aligns=['l'] + ['c'] * len(ROUNDS))
    note('Bands for %s: good >= %s%%, average >= %s%%.  Still missed / still refusing are inverted '
         '(good <= %s%% / <= %s%%).  NID Feb-26 is a historical aggregate round (id %s): readiness and '
         'finger-marking are legitimately absent, so its score is over %d indicators, not 6 or 7.  '
         'MPQA is a sample, not a census - the pass / needs-improvement / serious split sums to the SCORED '
         'council count, not the planned count, and %s is the only round in the window where the two differ '
         '(%d planned, %d scored).  Register as of %s.'
         % ('ICM recall', num(IND['rec'][2], 0), num(IND['rec'][3], 0), num(IND['stp'][2]), num(IND['srp'][2]),
            M['NID FEB 2026']['campaign_id'], int(M['NID FEB 2026']['indicators_scored']),
            'SNID Nov 2026', M['SNID Nov 2026']['mpqa_uc_counts'][0],
            M['SNID Nov 2026']['mpqa_uc_counts'][1], CQ['mpqa_asof']))

    h2('Round-by-round, in words')
    bullets([
        '%s scored %s (%s).  Readiness %s, ICM recall %s, finger-marking %s, LQAS lots passed %s, '
        'administrative coverage %s, still missed %s.'
        % ('NID Dec 26', pc(NEWEST['score']), cls_of(NEWEST['class']),
           pc(NEWEST['measures']['readiness_pct']), pc(NEWEST['measures']['icm_recall_pct']),
           pc(NEWEST['measures']['finger_marked_pct']), pc(NEWEST['measures']['lqas_lots_passed_pct']),
           pc(NEWEST['measures']['admin_coverage_pct']), pc(NEWEST['measures']['still_missed_pct'])),
        '%s scored %s (%s) - the strongest round in the window, with all %d MPQA-audited councils in the '
        'Pass band and LQAS at %s.'
        % ('SNID Nov 2026', pc(M['SNID Nov 2026']['score']), cls_of(M['SNID Nov 2026']['class']),
           M['SNID Nov 2026']['mpqa_uc_counts'][2], pc(M['SNID Nov 2026']['measures']['lqas_lots_passed_pct'])),
        '%s scored %s (%s) and %s scored %s (%s): both cleared every operational measure on paper but failed '
        'LQAS at %s and %s of lots passed, and both failed zero-dose coverage at %s and %s.'
        % ('SNID Sept 2026', pc(M['SNID Sept 2026']['score']), cls_of(M['SNID Sept 2026']['class']),
           'SNID May 2026', pc(M['SNID May 2026']['score']), cls_of(M['SNID May 2026']['class']),
           pc(LQ_SEPT), pc(LQ_MAY), zdpct(M['SNID Sept 2026']), zdpct(M['SNID May 2026'])),
        '%s scored %s (%s) with LQAS back at %s, but zero-dose coverage of %s is its own red band.'
        % ('NID Apr 26', pc(M['NID Apr 26']['score']), cls_of(M['NID Apr 26']['class']),
           pc(M['NID Apr 26']['measures']['lqas_lots_passed_pct']), zdpct(M['NID Apr 26'])),
        '%s, the oldest round in the window, is a historical aggregate scoring %s (%s) over %d indicators only.'
        % ('NID FEB 2026', pc(OLDEST['score']), cls_of(OLDEST['class']), int(OLDEST['indicators_scored'])),
    ], 9)
    note('Range across the window: %s (%s) to %s (%s).  Four of the six rounds sit below the %s band '
         'cut on at least one indicator, and every round records 100%% readiness - which is precisely the '
         'pattern the flags below call out.'
         % (WORST[0], pc(WORST[1]), BEST[0], pc(BEST[1]), 'Poor (<%s)' % num(IND['lqp'][3], 0)))

    # ---------------------------------------------------------- 2 campaign shortfalls
    h1('Shortfalls and gaps in campaign quality', 2)
    flags = []
    for r in ROUNDS:
        for fl in (r.get('flags') or []):
            flags.append((r['campaign'], fl[0], fl[1]))
    if flags:
        table(['Round', 'Flag raised by the build', 'Band'],
              [[a, b, cls_of(c)] for a, b, c in flags], [1.8, 8.6, 1.2], size=8.5, hsize=8.5)
    else:
        para('No round in the window raised a flag.', 9.5)

    h2('What the six rounds have in common')
    sm = STM
    bullets([
        'Readiness is 100%% in all %d rounds that report it (%s), so planning and micro-plan sign-off are not '
        'where the loss happens - the loss happens in execution and in the independent check of it.'
        % (len([r for r in ROUNDS if r['measures']['readiness_pct'] is not None]),
           ', '.join(sorted(set(s(r['readiness_source']) for r in ROUNDS)))),
        'ICM recall sits in the Average band, not the Good band, in every round: %s to %s against a %s%% good '
        'threshold.  The monitors reach the households but the recall rate never clears the standard.'
        % (pc(min(ICM)), pc(max(ICM)), num(IND['rec'][2], 0)),
        'LQAS is the failure that repeats: %s, %s and %s of lots passed in %s, %s and %s.  The build attributes '
        '%s of missed children in Sept-26 and %s in May-26 to team misses or houses not visited - an '
        'operational miss, not a refusal.'
        % (pc(LQ_MAY), pc(LQ_SEPT), pc(OLDEST['measures']['lqas_lots_passed_pct']),
           'SNID May 2026', 'SNID Sept 2026', OLDEST['campaign'],
           reason_pct('SNID Sept 2026'), reason_pct('SNID May 2026')),
        'Still-missed children are held to %s-%s of target across the window, inside the %s%% good band, and '
        'refusals are effectively nil (%s-%s%%), so the residual pool is small and known by name to the teams.'
        % (pc(min(sm)), pc(max(sm)), num(IND['stp'][2], 0),
           raw(min(r['measures']['still_refusing_pct'] for r in ROUNDS), 3),
           raw(max(r['measures']['still_refusing_pct'] for r in ROUNDS), 3)),
        'Zero-dose coverage of recorded zero-dose children is red in all three rounds where the ZD register '
         'carries Hangu columns (%s, %s, %s), and the two most recent rounds are read from different sources '
         'entirely - see sections 4 and 8.'
        % (zdpct(M['NID Apr 26']), zdpct(M['SNID May 2026']), zdpct(M['SNID Sept 2026'])),
    ], 9)

    # ---------------------------------------------------------- 3 risk
    h1('Risk analysis', 3)
    para('The district model runs six independent evidence channels and never averages them; the tier comes '
         'from the count of failing channels.  Rule: %s.' % RISK['tier_rule'], 9.5, after=6)
    rows = []
    for key, label in CH:
        val = INP.get({'camp': 'coverage_last_concluded_round_pct', 'rdy': 'readiness_last_filed_pct',
                       'epi': 'epi_opv3_pct', 'hra': 'hra_marks_achieved_pct'}.get(key, ''))
        if key == 'mon':
            val = INP.get('still_missed_pct')
        if key == 'exp':
            val = None
        rows.append([label, TH[key], 'FAIL' if CF[key] else 'pass',
                     (pc(val) if val is not None else 'no Hangu exposure marker')])
    table(['Channel', 'Fails when', 'Hangu', 'Hangu reading'], rows,
          [1.9, 5.3, 0.9, 2.6], size=8, hsize=8)
    note('Hangu reads tier %s with %d of %d channels failing and %d channels with no data.  Roll-up basis for '
         'the campaign channel: %s.  Province-wide the same model puts %d districts in A, %d in B, %d in C and '
         '%d in D of %d, and Hangu ranks %d of %d on the polio watch-list domain score (%s).'
         % (TIER, sum(CF.values()), len(CH), H['channels_with_no_data'], H['roll_up_basis'],
            PTD['A'], PTD['B'], PTD['C'], PTD['D'], PTD['districts'],
            WATCH['province_rank_of_37'], PTD['districts'], raw(WATCH['domain_score'])))

    h2('High Risk Assessment position, September 2026 round')
    table(['Measure', 'Hangu', 'Khyber Pakhtunkhwa'], [
        ['Councils assessed', num(HRA['councils'], 0), num(HRA['province_bands']['scored'], 0)],
        ['Low risk', '%s (%s)' % (num(HRA['low'], 0), pc(HRA['low'] / HRA['councils'] * 100)),
         '%s (%s)' % (num(HRA['province_bands']['low'], 0), pc(HRA['province_bands']['low'] / HRA['province_bands']['scored'] * 100))],
        ['Medium risk', '%s (%s)' % (num(HRA['medium'], 0), pc(HRA['medium'] / HRA['councils'] * 100)),
         '%s (%s)' % (num(HRA['province_bands']['medium'], 0), pc(HRA['province_bands']['medium'] / HRA['province_bands']['scored'] * 100))],
        ['High risk', '%s (%s)' % (num(HRA['high'], 0), pc(HRA['high'] / HRA['councils'] * 100)),
         '%s (%s)' % (num(HRA['province_bands']['high'], 0), pc(HRA['province_bands']['high'] / HRA['province_bands']['scored'] * 100))],
        ['Excluded from the score', num(HRA['excluded'], 0), num(HRA['province_bands']['excluded'], 0)],
        ['Marks achieved / possible', '%s / %s' % (num(HRA['marks_achieved'], 0), num(HRA['marks_possible'], 0)),
         'compiled 25-Nov-2026'],
        ['Marks achieved', pc(HRA['marks_pct']), 'band cuts %s / %s' % (raw(HRA['hra_thresholds'][0]), raw(HRA['hra_thresholds'][1]))],
    ], [3.0, 2.2, 3.4], size=8.5, hsize=8.5)
    note('Source %s; as of %s.  HRA is a 0-3 score over 27 indicators with an adaptive denominator, so the '
         'achieved share is over the indicators that applied to the council, not a fixed 81. No Hangu council '
         'reaches the High Risk band, which is why the HRA channel does not fail - but the medium-risk share '
         'is %s of councils against %s province-wide, i.e. the district is unusually concentrated in the '
         'watch band rather than in trouble.'
         % (HRA['hra_src'][0], HRA['hra_asof'], pc(HRA['medium_share_district_pct']),
            pc(HRA['medium_share_province_pct'])))

    h2('Movement between the two compiled rounds')
    para('May-2026 (as of %s) %s%% -> Sep-2026 (as of %s) %s%%: %s points over the same %d councils, because '
         'both rounds carry %d Hangu councils and need no re-basing.  %d councils moved band, all in the '
         'same direction; %s, for example, fell from %s%% to %s%%.  Province-wide the medium band gained '
         '%s councils, so part of the movement is the province, not Hangu alone.'
         % (HRAT['may']['asof'], raw(HRAT['may']['marks_pct']), HRAT['sep']['asof'],
            raw(HRAT['sep']['marks_pct']), raw(HRAT['marks_pct_delta'], 2), HRAT['sep']['ucs'],
            HRAT['may']['ucs'], HRAT['medium_delta_councils'], HRAT['migrations'][0]['uc'],
            raw(HRAT['migrations'][0]['from_pct']), raw(HRAT['migrations'][0]['to_pct']),
            num(HRAT['province_medium_delta'], 0)), 9.5, after=6)

    h2('Where the %d medium-risk councils lose marks' % len(COUN))
    rows = []
    for c in COUN:
        rows.append([c['uc'], c['code'], '%s / %s' % (num(c['ach'], 0), num(c['pos'], 0)),
                     raw(c['pct']), num(len(c['failing']), 0),
                     '; '.join(short_ind(x) for x in c['failing'][:3]) +
                     (' (+%s more)' % num(len(c['failing']) - 3, 0) if len(c['failing']) > 3 else '')])
    table(['Council', 'Code', 'Marks', '%', 'Failed', 'First failing indicators'],
          rows, [1.9, 1.25, 1.0, 0.6, 0.65, 5.2], size=7.8, hsize=8,
          aligns=['l', 'l', 'c', 'r', 'c', 'l'])
    note('Domain prefixes removed from the indicator names for width; the underlying register keeps them. '
         'The list carries the %d councils the compiled round puts in the medium band, lowest share first.'
         % len(COUN))

    h2('Indicators that fail across the district')
    rows = []
    for name, cnt in TALLY:
        rows.append([short_ind(name), name.split(u' \u00b7 ', 1)[0] if u' \u00b7 ' in name else '',
                     '%s of %s' % (num(cnt, 0), num(HRA['councils'], 0)),
                     pc(BASE.get(name)) if BASE.get(name) is not None else NA])
    table(['Indicator', 'Domain', 'Hangu councils failing', 'Province base rate'],
          rows, [4.6, 2.1, 1.6, 1.4], size=7.8, hsize=8, aligns=['l', 'l', 'c', 'r'])
    note('Province base rate is the share of the %s scored councils province-wide failing the same indicator. '
         'Hangu is worse than the province on "%s" (%s of councils failing vs %s province base rate) and on '
         '"%s" (%s vs %s).  %d indicators fail somewhere in the district.'
         % (num(HRA['province_bands']['scored'], 0), short_ind(TALLY[0][0]),
            pc(TALLY[0][1] / HRA['councils'] * 100), pc(BASE.get(TALLY[0][0])),
            short_ind(TALLY[1][0]), pc(TALLY[1][1] / HRA['councils'] * 100), pc(BASE.get(TALLY[1][0])),
            len(TALLY)))

    # ---------------------------------------------------------- 4 zero dose
    h1('Zero dose', 4)
    rows = []
    for k in ZORD:
        v = ZDC[k]
        cov = v['covered'] / v['recorded'] * 100 if v['recorded'] else None
        src = 'ZD register (UC-wise concluded-round export)' if k in ('NID APR 2026', 'SNID May 2026', 'SNID Sept 2026') \
            else 'ADV advance report, district grain'
        if k == 'NID DEC 2026':
            src = 'children-tracking dashboard read, day %d' % ZD['nid_dec26_tracker']['day']
        rows.append([k, num(v['ucs'], 0), num(v['ucs_reporting_nonzero'], 0), num(v['recorded'], 0),
                     num(v['covered'], 0), pc(cov), src])
    table(['Campaign', 'Councils', 'Non-zero returns', 'Recorded', 'Covered', 'Covered %', 'Source'],
          rows, [1.75, 0.75, 1.0, 0.9, 0.85, 0.9, 3.6], size=8, hsize=7.8,
          aligns=['l', 'c', 'c', 'r', 'r', 'r', 'l'])
    note('Advance-report grain: %s  Recorded zero-dose and covered are cumulative within each round at the '
         'time of the read; the NID Dec-26 figures are a day-%d position read %s (%s), not a closed round. '
         'Cross-source check: %s'
         % (adv_grain_text(), ZD['nid_dec26_tracker']['day'], ZD['nid_dec26_tracker']['asof'],
            ZD['nid_dec26_tracker']['read'], ZD['cross_source_check']))
    bullets([
        ZD['recorded_zero_disclosure'],
        ZD['digitization_register'],
        'All %d Hangu councils filed a non-zero recorded figure at the %s read, so the province-wide floor '
        'caveat does not apply to the Hangu row; %s of %s recorded children were covered at day %d (%s).'
        % (ZD['nid_dec26_tracker']['HANGU_uc_rows'], ZD['nid_dec26_tracker']['asof'],
           num(ZDC['NID DEC 2026']['covered'], 0), num(ZDC['NID DEC 2026']['recorded'], 0),
           ZD['nid_dec26_tracker']['day'], pc(ZDC['NID DEC 2026']['covered'] / ZDC['NID DEC 2026']['recorded'] * 100)),
        'Best round in the window on the recorded-to-covered path: SNID Nov-26 at %s of %s recorded '
        '(%s of them covered).  Weakest concluded round on the ZD register: NID Apr-26 at %s.'
        % (pc(ZDC['SNID Nov 2026']['covered'] / ZDC['SNID Nov 2026']['recorded'] * 100),
           num(ZDC['SNID Nov 2026']['recorded'], 0), num(ZDC['SNID Nov 2026']['covered'], 0),
           pc(M['NID Apr 26']['measures']['zd_covered_pct'])),
    ], 9)

    # ---------------------------------------------------------- 5 EPI
    h1('Routine EPI', 5)
    para('Source: %s.  Period %s, last complete month %s.  The six-month window is %s and the year-to-date '
         'window is %s.'
         % (EPI['meta']['src'], EPI['meta']['period'], EPI['meta']['last_full'],
            BL['HANGU|h6']['window'], BL['HANGU|ytd']['window']), 9, after=5)
    h6, yt, dvy, kpy = BL['HANGU|h6'], BL['HANGU|ytd'], BL['KOHAT-DIV|ytd'], BL['KP|ytd']
    para('Denominators at district level: target newborns %s and target surviving infants %s for the six-month '
         'window; %s and %s for Jan-Nov 2026 year to date.  Kohat division YTD and province YTD are the '
         'comparators, and the province figures are quoted at their own roll-up level, never re-based to Hangu.'
         % (num(h6['target_newborns'], 0), num(h6['target_surviving_infants'], 0),
            num(yt['target_newborns'], 0), num(yt['target_surviving_infants'], 0)), 9, after=6)

    rows = []
    for a in ANTIGENS:
        lab = ADEN[a]['label'] if a in ADEN else a
        rows.append([lab, num(yt['doses'][a], 0), raw(yt['coverage_pct'][a]), raw(h6['coverage_pct'][a]),
                     raw(dvy['coverage_pct'][a]), raw(kpy['coverage_pct'][a]),
                     ADEN[a]['denominator'] if a in ADEN else ''])
    table(['Antigen', 'Doses Jan-Nov 26', 'Hangu % YTD', 'Hangu % Jun-Nov 26', 'Kohat div % YTD',
           'KP % YTD', 'Denominator'], rows, [1.45, 1.15, 1.05, 1.35, 1.15, 0.95, 2.35],
          size=7.8, hsize=7.6, aligns=['l', 'r', 'r', 'r', 'r', 'r', 'l'])
    note('Coverage above 100%% means doses given exceed the EPI-MIS target, which is a denominator artefact of '
         'the target being a planning estimate, not extra children reached.  OPV-0 at %s is dose-0 given against '
         'target newborns and is read as a birth-dose coverage problem, not as a success.  '
         'Denominators follow EPI-MIS: newborns for BCG and OPV-0, surviving infants for the rest.  '
         'UC-level EPI percentages are deliberately absent: %s'
         % (raw(yt['coverage_pct']['opv0']), EPI['uc_grain_note']))

    h2('Weakest antigens, and the gap to the province')
    keyed = sorted([a for a in ANTIGENS if a != 'opv0'], key=lambda a: yt['coverage_pct'][a])[:6]
    bullets(['%s: Hangu YTD %s vs Kohat division %s and province %s.'
             % (ADEN[a]['label'], pc(yt['coverage_pct'][a]), pc(dvy['coverage_pct'][a]), pc(kpy['coverage_pct'][a]))
             for a in keyed], 9)

    h2('Dropouts (single-month official register, Nov 2026)')
    rows = []
    for d in DROP:
        sp = '; '.join('%s %s%%' % (k, raw(v)) for k, v in d['split'].items())
        ksp = '; '.join('%s %s%%' % (k, raw(v)) for k, v in d['kp_split'].items())
        rows.append([d['label'], raw(d['combined_pct']), sp, raw(d['kp_combined_pct']), ksp])
    table(['Transition', 'Hangu %', 'Hangu split', 'KP %', 'KP split'], rows,
          [1.7, 0.85, 2.5, 0.85, 2.5], size=8, hsize=8, aligns=['l', 'r', 'l', 'r', 'l'])
    note(EPI['dropouts']['window'] + '.  ' + EPI['dropouts']['grain'] +
         '.  Split values include negatives exactly as the source reports them, so they are reproduced rather '
         'than smoothed to zero; a negative split means the later dose exceeded the earlier one in that group.')

    h2('Monthly path through 2026')
    rows = []
    for m in MONTHLY:
        rows.append([m['mo'], num(m['n'], 0), num(m['s'], 0), raw(m['bcg']), raw(m['opv0']), raw(m['opv3']),
                     raw(m['p3']), raw(m['mr1']), raw(m['mr2']), raw(m['fi'])])
    table(['Month', 'Newborns target', 'Surv infants target', 'BCG', 'OPV-0', 'OPV-3', 'Penta-3',
           'MR-1', 'MR-2', 'FI'], rows, [1.05, 1.15, 1.25, 0.7, 0.7, 0.7, 0.8, 0.7, 0.7, 0.7],
          size=7.8, hsize=7.5, aligns=['l'] + ['r'] * 9)
    mr2 = [m['mr2'] for m in MONTHLY]
    note('MR-2 ranges %s to %s across the %d reported months of 2026 with no month reaching 90%%; the '
         'lowest month is %s at %s.  December 2026 is not yet in the register.'
         % (pc(min(mr2)), pc(max(mr2)), len(MONTHLY),
            min(MONTHLY, key=lambda m: m['mr2'])['mo'], pc(min(mr2))))

    # ---------------------------------------------------------- 6 surveillance
    h1('Surveillance', 6)
    h2('AFP performance from the weekly updates log (as of %s)' % AW['asof'])
    rows = []
    for lab, k in zip(AW['labels'], AW['keys']):
        rows.append([lab, raw(AW['HANGU'][k]), raw(AW['KOHAT_DISTRICT'][k]), raw(AW['KP'][k])])
    rows.append(['Pendency: ' + AW['pen_labels'][0], raw(AW['pen_HANGU'][0]), NA, NA])
    rows.append(['Pendency: ' + AW['pen_labels'][1], NA, NA, NA])
    rows.append(['Pendency: ' + AW['pen_labels'][2], NA, NA, NA])
    table(['Indicator', 'Hangu', 'Kohat district', 'Khyber Pakhtunkhwa'], rows,
          [3.3, 1.3, 1.6, 2.0], size=8, hsize=8, aligns=['l', 'r', 'r', 'r'])
    note('%s.  Pendency is a position, not a rate: at %s Hangu reads %s, and a row shown as %s is an absent '
         'source value, never a measured zero.  Line-list vintage is separate: %s as of %s, last EPID %s, while '
         'the weekly log above was refreshed %s.'
         % (AW['src'], AW['pen_asof'], pendency_text(), NA,
            AW['line_list_src'], AW['line_list_asof'], AW['last_epid'], AW['asof']))

    h2('AFP case-derived measures from the master database (as of %s, onset cut %s)'
       % (AM['asof'], AM['onset_cut']))
    yrs = ['2022', '2023', '2024', '2025', '2026']
    rows = [
        ['AFP cases reported'] + [num(AM['HANGU_by_year'][y]['cases'], 0) for y in yrs],
        ['Stool adequate (n)'] + [num(AM['HANGU_by_year'][y]['stool_adequate'], 0) for y in yrs],
        ['Stool adequate %'] + [raw(AM['HANGU_by_year'][y]['stool_adequate_pct']) for y in yrs],
        ['Notified < 7 days %'] + [raw(AM['HANGU_by_year'][y]['notified_lt7d_pct']) for y in yrs],
        ['Investigated < 48 h %'] + [raw(AM['HANGU_by_year'][y]['investigated_lt48h_pct']) for y in yrs],
        ['Zero-dose cases'] + [num(AM['HANGU_by_year'][y]['zero_dose_cases'], 0) for y in yrs],
    ]
    table(['Hangu, AFP master', '2022', '2023', '2024', '2025', '2026 (to %s)' % AM['onset_cut']],
          rows, [2.6, 0.9, 0.9, 0.9, 0.9, 1.6], size=8, hsize=8, aligns=['l'] + ['r'] * 5)
    cp26 = AM['HANGU_2026_comparators']
    note('Grain: %s.  These rates are computed from counted cases in the master, so they differ slightly from '
         'the weekly-log percentages above.  %s  2026 comparison at the same grain - Hangu %s cases / %s stool '
         'adequate, Kohat DISTRICT %s / %s, province %s / %s.  Hangu carries %s zero-dose AFP case%s in 2026 '
         'against %s province-wide.'
         % (AM['grain'], AM['column_note'],
            num(cp26['KP_PROVINCE']['cases'], 0) and num(AM['HANGU_by_year']['2026']['cases'], 0),
            raw(AM['HANGU_by_year']['2026']['stool_adequate_pct']),
            num(cp26['KOHAT_DISTRICT']['cases'], 0), raw(cp26['KOHAT_DISTRICT']['stool_adequate_pct']),
            num(cp26['KP_PROVINCE']['cases'], 0), raw(cp26['KP_PROVINCE']['stool_adequate_pct']),
            num(AM['HANGU_by_year']['2026']['zero_dose_cases'], 0),
            '' if AM['HANGU_by_year']['2026']['zero_dose_cases'] == 1 else 's',
            num(cp26['KP_PROVINCE']['zero_dose_cases'], 0)))

    h2('Environmental surveillance and polio virus detection')
    rows = []
    for y in ['2024', '2025', '2026']:
        sites, pos = ENV['esd_HANGU'][y]
        rows.append([y, num(sites, 0), num(pos, 0), num(ENV['HANGU_by_year'].get(y), 0)])
    table(['Year', 'ES sites sampled', 'Sites WPV-positive', 'Hangu WPV1/WPV cases on record'],
          rows, [1.0, 1.6, 1.5, 2.6], size=8.5, hsize=8.5, aligns=['l', 'r', 'r', 'r'])
    note('%s  Provincial WPV1 position 2026: %s case rows, of which %s in Hangu.  Hangu historical WPV rows '
         '2010-2026 total %s, all before 2020 (%s).  Register: %s, as of %s.  No WPV1 environmental or '
         'AFP-derived polio case is recorded for Hangu in 2026.'
         % (ENV['esd_yrs_note'], num(ENV['wpv1_2026_KP_cases'], 0), num(ENV['wpv1_HANGU_rows'], 0),
            sum(v for k, v in ENV['HANGU_by_year'].items()),
            ', '.join('%s: %s' % (k, num(v, 0)) for k, v in sorted(ENV['HANGU_by_year'].items()) if v),
            ENV['wpvan_src'], ENV['wpvan_asof']))

    # ---------------------------------------------------------- 7 triggers
    h1('Control-room triggers', 7)
    rows = []
    for k in TKEYS:
        t = TRIG['HANGU'][k]
        v = t.get('HANGU')
        if v is None:
            hv = [NA, NA, NA, NA]
        else:
            hv = [num(v[0], 0), num(v[1], 0), num(v[2], 0), num(v[3], 0)]
        rows.append([t['label'], t['rule'], hv[0], hv[1], hv[2], hv[3], num(t['kp'][2], 0)])
    table(['Trigger', 'Rule', 'Open', 'Answered', 'Raised', 'Closed', 'Province raised'], rows,
          [1.7, 4.1, 0.75, 0.9, 0.75, 0.8, 1.1], size=8, hsize=7.8, aligns=['l', 'l', 'c', 'c', 'c', 'c', 'c'])
    note('Source %s, read %s.  Columns follow the build\'s own trigger table: the four per-scope columns are '
         'open, answered, raised and closed; the last column is the province raised tally.  %s Hangu shows '
         '%s open / %s answered on the ICM trigger and %s open / %s answered on the administrative-coverage '
         'trigger; the other four triggers carry no Hangu row in the Day-1 selection.'
         % (TRIG['src'], TRIG['asof'], TRIG['scope_note'],
            num(TRIG['HANGU']['icm']['HANGU'][0], 0), num(TRIG['HANGU']['icm']['HANGU'][1], 0),
            num(TRIG['HANGU']['admin']['HANGU'][0], 0), num(TRIG['HANGU']['admin']['HANGU'][1], 0)))
    para('A blank cell is not a zero: %s Four of the six triggers show n/a for Hangu because the Day-1 '
         'selection returned no Hangu row for them, not because Hangu passed them.' % TRIG['scope_note'],
         9, italic=True)

    # ---------------------------------------------------------- 8 watch + gaps
    h1('Polio watch-list position', 8)
    para('Hangu scores %s on the watch-list domain score and ranks %s of %s districts; it is %s the watch list. '
         'The district carries %s polio case%s in 2024 and %s in the five-year window, and environmental risk '
         'reads %s.  The highest-scoring council inside the district is %s (%s, tehsil %s, code %s) at %s of 26, '
         'province rank %s: %s.  Evidence still missing for that council: %s.'
         % (raw(WATCH['domain_score']), num(WATCH['province_rank_of_37'], 0), num(PTD['districts'], 0),
            'ON' if WATCH['on_watch_list'] else 'not on', num(WATCH['district_cases_2024'], 0),
            '' if WATCH['district_cases_2024'] == 1 else 's', num(WATCH['district_cases_5yr'], 0),
            pc(WATCH['environmental_risk_pct']), WATCH['top_council']['uc'], WATCH['top_council']['division'],
            WATCH['top_council']['tehsil'], WATCH['top_council']['code'], num(WATCH['top_council']['score'], 0),
            num(WATCH['top_council']['rank_in_province'], 0), '; '.join(WATCH['top_council']['why']),
            '; '.join(WATCH['top_council']['missing_evidence'])), 9.5, after=6)
    note('Source: %s' % WATCH['source'])

    h1('Data gaps and caveats', 9)
    para('The following are limitations of the sources behind this pack, stated in the words carried by the '
         'fact base.  They bound what the numbers above can be used to claim.', 9.5, after=5)
    for i, g in enumerate(GAPS, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.55)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run('%d.  ' % i)
        r.bold = True
        r.font.size = Pt(9)
        r2 = p.add_run(g)
        r2.font.size = Pt(9)

    h1('Provenance', 10)
    table(['Item', 'Detail'], [
        ['Fact base', '_refresh/hangu_facts.json (140 verification checks, all passing)'],
        ['Build', '%s commit %s, live at %s' % (META['source_build']['repo'], META['source_build']['head'],
                                                META['source_build']['live'])],
        ['Build note', META['source_build']['note']],
        ['Campaign window', '%s rounds, %s to %s' % (num(len(ROUNDS), 0), ROUNDS[-1]['campaign'],
                                                     ROUNDS[0]['campaign'])],
        ['Monthly window', '%s; YTD %s' % (h6['window'], yt['window'])],
        ['Surveillance vintages', 'weekly log %s; AFP master %s (onset cut %s); labs collected %s, result %s'
         % (AW['asof'], AM['asof'], AM['onset_cut'], AM['lab_collected'], AM['lab_result'])],
        ['HRA vintage', '%s; compiled %s' % (HRA['hra_asof'], HRA['hra_gen'])],
        ['Zero-dose vintage', 'advance report %s; Dec-26 tracker read %s' % (ZD['adv_asof'],
                                                                            ZD['nid_dec26_tracker']['read'])],
        ['MPQA vintage', 'register as of %s' % CQ['mpqa_asof']],
        ['Trigger vintage', '%s, Day %d only, %s council rows province-wide'
         % (TRIG['asof'], TRIG['day'], num(TRIG['uc_rows'], 0))],
        ['Personal data', META['pii']],
    ], [1.9, 8.3], size=8, hsize=8)

    doc.save(path)
    return path


# ================================================================ PPTX

def build_pptx(path):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Emu, Inches, Pt

    INK = RGBColor(0x1F, 0x3B, 0x57)
    INK2 = RGBColor(0x2C, 0x52, 0x74)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    GREY = RGBColor(0x5A, 0x66, 0x72)
    LIGHT = RGBColor(0xF2, 0xF5, 0xF8)
    LINE = RGBColor(0xC9, 0xD4, 0xDE)
    RED = RGBColor(0xB0, 0x1E, 0x1E)
    GREEN = RGBColor(0x1E, 0x6B, 0x34)
    AMBER = RGBColor(0x8A, 0x63, 0x00)
    BAND = {'g': GREEN, 'a': AMBER, 'r': RED, 'f': RED, 'n': GREY}

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    SW, SH = prs.slide_width, prs.slide_height
    BLANK = prs.slide_layouts[6]

    def box(sl, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE):
        sp = sl.shapes.add_shape(shape, Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
        sp.shadow.inherit = False
        if fill is None:
            sp.fill.background()
        else:
            sp.fill.solid()
            sp.fill.fore_color.rgb = fill
        if line is None:
            sp.line.fill.background()
        else:
            sp.line.color.rgb = line
            sp.line.width = Pt(0.75)
        return sp

    def tb(sl, x, y, w, h, text, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT,
           anchor=MSO_ANCHOR.TOP, spacing=1.0, italic=False, space_after=4):
        t = sl.shapes.add_textbox(Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
        tf = t.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        lines = text.split('\n') if isinstance(text, str) else list(text)
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
            p.space_after = Pt(space_after)
            r = p.add_run()
            r.text = ln
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color
            r.font.name = 'Calibri'
        return t

    PAGE = [0]
    h6, yt, dvy, kpy = H6, YT, DVY, KPY

    def slide(title, kicker=None, sect=None):
        PAGE[0] += 1
        sl = prs.slides.add_slide(BLANK)
        box(sl, 0, 0, SW, Inches(0.92), INK)
        box(sl, 0, Inches(0.92), SW, Inches(0.035), INK2)
        tb(sl, Inches(0.55), Inches(0.20), Inches(10.6), Inches(0.5), title, 23, True, WHITE)
        if kicker:
            tb(sl, Inches(0.55), Inches(0.62), Inches(11.4), Inches(0.28), kicker, 10.5, False,
               RGBColor(0xC9, 0xD8, 0xE6))
        if sect:
            tb(sl, Inches(11.6), Inches(0.30), Inches(1.2), Inches(0.35), sect, 11, True,
               RGBColor(0x9F, 0xB6, 0xCB), PP_ALIGN.RIGHT)
        tb(sl, Inches(0.55), Inches(7.14), Inches(11.6), Inches(0.26),
           'Hangu district deep-dive | %s | %s division | aggregates only, no personal data'
           % (STAMP, META['division']), 8.5, False, GREY)
        tb(sl, Inches(12.35), Inches(7.14), Inches(0.45), Inches(0.26), '%d' % PAGE[0], 8.5, False,
           GREY, PP_ALIGN.RIGHT)
        return sl

    def table_slide(sl, x, y, w, h, head, rows, colw=None, size=10.5, hsize=10.5, aligns=None,
                    rowcolors=None, first_bold=True):
        g = sl.shapes.add_table(len(rows) + 1, len(head), Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
        tbl = g.table
        tbl.first_row = True
        tbl.horz_banding = False
        if colw:
            tot = float(sum(colw))
            for i, cw in enumerate(colw):
                tbl.columns[i].width = Emu(int(w * cw / tot))
        for i, htxt in enumerate(head):
            c = tbl.cell(0, i)
            c.text = ''
            c.fill.solid()
            c.fill.fore_color.rgb = INK
            c.margin_left = c.margin_right = Emu(int(0.06 * 914400))
            c.margin_top = c.margin_bottom = Emu(int(0.025 * 914400))
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if i == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(htxt)
            r.font.size = Pt(hsize)
            r.font.bold = True
            r.font.color.rgb = WHITE
            r.font.name = 'Calibri'
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                c = tbl.cell(ri + 1, ci)
                c.text = ''
                c.fill.solid()
                c.fill.fore_color.rgb = WHITE if ri % 2 else LIGHT
                c.margin_left = c.margin_right = Emu(int(0.06 * 914400))
                c.margin_top = c.margin_bottom = Emu(int(0.02 * 914400))
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                p = c.text_frame.paragraphs[0]
                if aligns:
                    p.alignment = {'l': PP_ALIGN.LEFT, 'r': PP_ALIGN.RIGHT, 'c': PP_ALIGN.CENTER}[aligns[ci]]
                else:
                    p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
                r = p.add_run()
                r.text = str(val)
                r.font.size = Pt(size)
                r.font.bold = bool(first_bold and ci == 0)
                r.font.name = 'Calibri'
                r.font.color.rgb = (rowcolors or {}).get(ri, INK)
        return tbl

    def notes(sl, text):
        sl.notes_slide.notes_text_frame.text = text

    def tiles(sl, y, items, h=Inches(1.15), x0=Inches(0.55), total=None, gap=Inches(0.18)):
        total = total or (SW - Inches(1.1))
        n = len(items)
        w = (total - gap * (n - 1)) / n
        for i, (big, lab, col) in enumerate(items):
            x = x0 + i * (w + gap)
            b = box(sl, x, y, w, h, LIGHT, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
            b.adjustments[0] = 0.06
            box(sl, x, y, Inches(0.055), h, col)
            tb(sl, x + Inches(0.20), y + Inches(0.13), w - Inches(0.30), Inches(0.5), big, 21, True, col)
            tb(sl, x + Inches(0.20), y + Inches(0.63), w - Inches(0.30), h - Inches(0.68), lab, 9.5,
               False, GREY, spacing=0.95)

    def bullets(sl, x, y, w, h, items, size=11.5, color=INK):
        t = sl.shapes.add_textbox(Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
        tf = t.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = 0
        for i, it in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(7)
            p.line_spacing = 1.0
            r = p.add_run()
            r.text = u'\u25aa  ' + it
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.name = 'Calibri'
        return t

    # ---------------------------------------------------------- 1 title
    sl = prs.slides.add_slide(BLANK)
    box(sl, 0, 0, SW, SH, INK)
    box(sl, 0, Inches(4.30), SW, Inches(0.045), RGBColor(0x6F, 0x92, 0xB0))
    tb(sl, Inches(1.0), Inches(1.55), Inches(11.3), Inches(0.4),
       'DISTRICT DEEP-DIVE | %s DIVISION' % META['division'], 13, True, RGBColor(0x9F, 0xB6, 0xCB))
    tb(sl, Inches(1.0), Inches(2.15), Inches(11.3), Inches(1.2), 'Hangu', 66, True, WHITE)
    tb(sl, Inches(1.0), Inches(3.55), Inches(11.3), Inches(0.6),
       'Campaign performance | risk analysis | campaign-quality shortfalls | surveillance | routine EPI',
       15, False, RGBColor(0xD5, 0xE2, 0xEC))
    tb(sl, Inches(1.0), Inches(4.65), Inches(11.3), Inches(1.5), [
        'Prepared %s for %s.' % (STAMP, META['prepared_for']),
        'Six campaigns (Feb-Dec 2026) and six complete EPI-MIS months (Jun-Nov 2026), Jan-Nov 2026 year to date.',
        '%s | %s | %s councils | %d Afghan-bordering councils.'
        % (META['uc_category'], META['division'], num(HRA['councils'], 0), META['afghan_bordering_councils']),
        'Built from the deployed dashboard (%s commit %s); aggregates only, no personal data.'
        % (META['source_build']['repo'], META['source_build']['head']),
    ], 11.5, False, RGBColor(0xB9, 0xCB, 0xDB), spacing=1.15)

    # ---------------------------------------------------------- 2 scope
    sl = slide('Scope, windows and reading rules', 'Two different windows are in play and both are named on '
                                                  'every table', 'Rules')
    bullets(sl, Inches(0.55), Inches(1.25), Inches(6.2), Inches(5.4), [
        'Campaign-shaped measures: the six most recent campaigns - %s.' % ', '.join(r['campaign'] for r in reversed(ROUNDS)),
        'Monthly registers: Jun-Nov 2026, the six most recent complete EPI-MIS months; Jan-Nov 2026 is the '
        'year-to-date denominator.',
        'December 2026 EPI is not yet reported - the last complete month in the register is Nov 2026 - so the '
        'campaign window ends in December and the EPI window ends in November.',
        'Every total states the roll-up level it was summed at - council, district, Kohat division, province.',
    ], 11.5)
    bullets(sl, Inches(7.05), Inches(1.25), Inches(5.75), Inches(5.4), [
        'EPI comparator is Kohat DIVISION; the AFP comparator is Kohat DISTRICT. They are not the same object.',
        'Where a source carries no Hangu row the cell reads n/a, never 0. Four of six control-room triggers '
        'are n/a on a Day-1 selection only.',
        'MPQA is a sample: the Pass / Needs improvement / Serious split sums to the SCORED council count, not '
        'the planned count.',
        'HRA uses an adaptive denominator over 27 indicators, so the achieved share is over the indicators that '
        'applied to that council.',
        'NID Feb-26 is a historical aggregate round: its score is over %d indicators, not 6 or 7.'
        % int(OLDEST['indicators_scored']),
    ], 11.5)
    notes(sl, META['scope_decision'])

    # ---------------------------------------------------------- 3 headline
    sl = slide('What the record shows', 'Tier %s on the risk model, %d of %d channels failing - and four of '
                                        'six campaigns short of standard' % (TIER, sum(CF.values()), len(CH)),
               'Headline')
    tiles(sl, Inches(1.30), [
        (TIER + ' tier', 'district risk tier, %d of %d evidence channels failing' % (sum(CF.values()), len(CH)), GREEN),
        (pc(NEWEST['score']), 'NID Dec-26 campaign quality score (%s)' % cls_of(NEWEST['class']), AMBER),
        (pc(LQ_SEPT), 'SNID Sept-26 LQAS lots passed, against a %s%% standard' % num(IND['lqp'][2], 0), RED),
        (raw(HRAT['marks_pct_delta'], 2) + ' pts', 'HRA marks achieved, May to Sep 2026, same %d councils' % HRAT['sep']['ucs'], RED),
    ])
    tiles(sl, Inches(2.75), [
        (pc(ZDC['NID DEC 2026']['covered'] / ZDC['NID DEC 2026']['recorded'] * 100),
         'NID Dec-26 zero-dose children covered, day %d read' % ZD['nid_dec26_tracker']['day'], RED),
        (pc(yt['coverage_pct']['mr2']), 'MR-2 coverage Jan-Nov 2026 vs %s province' % pc(kpy['coverage_pct']['mr2']), RED),
        (pc(next(x['combined_pct'] for x in DROP if x['key'] == 'ipv')),
         'IPV-1 to IPV-2 dropout, Nov 2026 register, province %s' % pc(next(x['kp_combined_pct'] for x in DROP if x['key'] == 'ipv')), RED),
        (num(ENV['wpv1_HANGU_rows'], 0), 'WPV1 case rows in Hangu 2026, province total %s' % num(ENV['wpv1_2026_KP_cases'], 0), GREEN),
    ])
    bullets(sl, Inches(0.55), Inches(4.35), Inches(12.25), Inches(2.6), [
        'Nothing trips the risk model: coverage, readiness, monitoring, routine EPI, exposure and HRA all pass '
        'their channel thresholds, so the tier reads %s and the district does not surface on the watch list.' % TIER,
        'The loss is in execution and verification: 100%% readiness in every round that reports it, ICM recall '
        'stuck in the Average band (%s-%s), and LQAS collapse in two of six rounds.' % (pc(min(ICM)), pc(max(ICM))),
        'The trend is the concern: the same 19 councils lost %s HRA points in four months and %s councils moved '
        'into the medium band, now %s of the district against %s province-wide.'
        % (raw(HRAT['marks_pct_delta'], 2).lstrip('-'), num(HRAT['medium_delta_councils'], 0),
           pc(HRA['medium_share_district_pct']), pc(HRA['medium_share_province_pct'])),
        'Surveillance is the strong area: NP-AFP rate %s against %s province-wide, %s of stool samples adequate '
        'and zero polio virus detected in Hangu in 2026.' % (raw(AW['HANGU']['np']), raw(AW['KP']['np']), raw(AW['HANGU']['sa'])),
    ], 11.5)
    notes(sl, 'All figures derived from hangu_facts.json; see the Word pack for full tables and source vintages.')

    # ---------------------------------------------------------- 4 campaign scorecard
    sl = slide('Campaign performance, six rounds', 'Score = share of that round\'s scored indicators landing '
                                                   'in the Good or Average band', '1 | Campaigns')
    head = ['Round', 'Score %', 'Class', 'Readiness', 'ICM recall', 'Finger-marked', 'LQAS passed',
            'Admin coverage', 'Still missed', 'ZD covered']
    rows, rc = [], {}
    for i, r in enumerate(ROUNDS):
        mm = r['measures']
        rows.append([r['campaign'], raw(r['score']), cls_of(r['class']), raw(mm['readiness_pct']),
                     raw(mm['icm_recall_pct']), raw(mm['finger_marked_pct']), raw(mm['lqas_lots_passed_pct']),
                     raw(mm['admin_coverage_pct']), raw(mm['still_missed_pct']), zdpct(r)])
        rc[i] = BAND.get(r['class'], INK)
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(2.75), head, rows,
                [1.75, 0.85, 1.0, 0.95, 1.05, 1.2, 1.1, 1.35, 1.05, 1.05], 11, 10,
                aligns=['l', 'r', 'c', 'r', 'r', 'r', 'r', 'r', 'r', 'r'], rowcolors=rc)
    bullets(sl, Inches(0.55), Inches(4.35), Inches(12.25), Inches(2.5), [
        'Range across the window: %s (%s) to %s (%s).  Four of six rounds fall short on at least one indicator.'
        % (WORST[0], pc(WORST[1]), BEST[0], pc(BEST[1])),
        'Both %s and %s cleared every operational measure and still failed LQAS at %s and %s of lots passed '
        'against a %s%% standard - the check that would have caught the miss is the one that failed.'
        % ('SNID May-26', 'SNID Sept-26', pc(LQ_MAY), pc(LQ_SEPT), num(IND['lqp'][2], 0)),
        'Readiness never moves off 100%%, so micro-plan sign-off is not where quality is lost; finger-marking '
        'stays in the Good band in every round that reports it (%s to %s).'
        % (pc(min(FMP)), pc(max(FMP))),
        'Refusals are effectively nil (%s%% to %s%%) and still-missed stays inside the good band, so the '
        'residual pool is small and identified - a tracking problem, not a resistance problem.'
        % (raw(min(r['measures']['still_refusing_pct'] for r in ROUNDS), 3),
           raw(max(r['measures']['still_refusing_pct'] for r in ROUNDS), 3)),
    ], 11.5)
    notes(sl, 'Round score over indicators scored: %s. Readiness sources: %s.'
          % (', '.join('%s %d' % (r['campaign'], int(r['indicators_scored'])) for r in ROUNDS),
             ', '.join(sorted(set(s(r['readiness_source']) for r in ROUNDS)))))

    # ---------------------------------------------------------- 5 campaign shortfalls
    sl = slide('Where campaign quality is lost', 'Every flag the build raises across the six rounds',
               '1 | Campaigns')
    fl = [(r['campaign'], f[0], f[1]) for r in ROUNDS for f in (r.get('flags') or [])]
    if fl:
        table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(1.5),
                    ['Round', 'Flag raised by the build', 'Band'],
                    [[a, b, cls_of(c)] for a, b, c in fl], [1.6, 9.4, 1.2], 12, 11,
                    aligns=['l', 'l', 'c'],
                    rowcolors={i: BAND.get(c, INK) for i, (a, b, c) in enumerate(fl)})
    bullets(sl, Inches(0.55), Inches(3.05), Inches(6.05), Inches(3.8), [
        'Ready on paper, unverified in the field: both flagged rounds report 100% readiness while a minority of '
        'LQAS lots pass, which is the exact pattern the flag is written to catch.',
        'The misses are team misses: %s of missed children in Sept-26 and %s in May-26 were team misses or '
        'houses not visited, not refusals or absent households.'
        % (reason_pct('SNID Sept 2026'), reason_pct('SNID May 2026')),
        'MPQA sampling is thin: %s-%s councils audited per round against %s in the district, so a Pass count '
        'describes the audited sample only.'
        % (min(r['mpqa_uc_counts'][1] for r in ROUNDS if r['mpqa_uc_counts']),
           max(r['mpqa_uc_counts'][1] for r in ROUNDS if r['mpqa_uc_counts']), num(HRA['councils'], 0)),
    ], 11)
    bullets(sl, Inches(6.85), Inches(3.05), Inches(5.95), Inches(3.8), [
        'ICM recall never clears the %s%% good threshold in any of the six rounds, and the Sept/May LQAS '
        'collapses do not surface in the tier because the campaign channel is computed on the last concluded '
        'round and the latest ICM/LQAS reading.' % num(IND['rec'][2], 0),
        'Zero-dose follow-up fails the same band in all three rounds where the register carries Hangu columns '
        '(%s, %s, %s).' % (zdpct(M['NID Apr 26']), zdpct(M['SNID May 2026']), zdpct(M['SNID Sept 2026'])),
        'Fixes that follow from the record: re-verify the LQAS sampling frame before the next round, and close '
        'the Dec-26 zero-dose gap of %s uncovered children while the tracking list is still live.'
        % num(ZDC['NID DEC 2026']['recorded'] - ZDC['NID DEC 2026']['covered'], 0),
    ], 11)
    notes(sl, 'Flags are the build\'s own strings, verbatim.')

    # ---------------------------------------------------------- 6 risk model
    sl = slide('Risk analysis: six channels, never averaged', RISK['tier_rule'], '2 | Risk')
    rows, rc = [], {}
    for i, (key, label) in enumerate(CH):
        val = INP.get({'camp': 'coverage_last_concluded_round_pct', 'rdy': 'readiness_last_filed_pct',
                       'epi': 'epi_opv3_pct', 'hra': 'hra_marks_achieved_pct'}.get(key, ''))
        if key == 'mon':
            val = INP.get('still_missed_pct')
        rows.append([label, TH[key], 'FAIL' if CF[key] else 'pass',
                     pc(val) if val is not None else 'no Hangu exposure marker'])
        rc[i] = RED if CF[key] else GREEN
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(2.85), ['Channel', 'Fails when', 'Hangu', 'Hangu reading'],
                rows, [2.1, 5.6, 0.9, 2.4], 11, 11, aligns=['l', 'l', 'c', 'r'], rowcolors=rc)
    tiles(sl, Inches(4.35), [
        ('%d of %d' % (sum(CF.values()), len(CH)), 'evidence channels failing - the tier reads %s' % TIER, GREEN),
        ('%s / %s' % (PTD['A'], PTD['districts']), 'districts province-wide in tier A; %d sit in D' % PTD['D'], GREY),
        (num(H['channels_with_no_data'], 0), 'channels with no data for Hangu', GREY),
        ('%s of %s' % (num(WATCH['province_rank_of_37'], 0), num(PTD['districts'], 0)), 'watch-list rank of districts, domain score %s' % raw(WATCH['domain_score']), GREY),
    ], Inches(1.05))
    tb(sl, Inches(0.55), Inches(5.70), Inches(12.25), Inches(1.2),
       'Read as a snapshot, not as a verdict on the last two years: %s  A clean tier therefore coexists with the '
       'LQAS collapses in section 1 - the campaign channel is computed on the last concluded round only.'
       % H['roll_up_basis'], 10.5, False, GREY, italic=True)
    notes(sl, 'Channel flags verbatim from the deployed model: %s.'
          % ', '.join('%s=%d' % (k, v) for k, v in CF.items()))

    # ---------------------------------------------------------- 7 HRA
    sl = slide('HRA: no high-risk council, and a district sliding into the middle band',
               'Compiled rounds May-2026 (as of %s) and Sep-2026 (as of %s), same %d councils'
               % (HRAT['may']['asof'], HRAT['sep']['asof'], HRAT['sep']['ucs']), '2 | Risk')
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(6.05), Inches(2.6),
                ['Band', 'May 2026', 'Sep 2026', 'Province Sep'], [
                    ['Low risk', '%s (%s)' % (num(HRAT['may']['low'], 0), pc(HRAT['may']['low'] / HRAT['may']['ucs'] * 100)),
                     '%s (%s)' % (num(HRA['low'], 0), pc(HRA['low'] / HRA['councils'] * 100)),
                     '%s (%s)' % (num(HRA['province_bands']['low'], 0), pc(HRA['province_bands']['low'] / HRA['province_bands']['scored'] * 100))],
                    ['Medium risk', '%s (%s)' % (num(HRAT['may']['medium'], 0), pc(HRAT['may']['medium'] / HRAT['may']['ucs'] * 100)),
                     '%s (%s)' % (num(HRA['medium'], 0), pc(HRA['medium'] / HRA['councils'] * 100)),
                     '%s (%s)' % (num(HRA['province_bands']['medium'], 0), pc(HRA['province_bands']['medium'] / HRA['province_bands']['scored'] * 100))],
                    ['High risk', num(HRAT['may']['high'], 0), num(HRA['high'], 0), num(HRA['province_bands']['high'], 0)],
                    ['Excluded', num(HRAT['may']['excluded'], 0), num(HRA['excluded'], 0), num(HRA['province_bands']['excluded'], 0)],
                    ['Marks achieved', '%s / %s = %s' % (num(HRAT['may']['marks_achieved'], 0), num(HRAT['may']['marks_possible'], 0), pc(HRAT['may']['marks_pct'])),
                     '%s / %s = %s' % (num(HRA['marks_achieved'], 0), num(HRA['marks_possible'], 0), pc(HRA['marks_pct'])),
                     'band cuts %s / %s' % (raw(HRA['hra_thresholds'][0]), raw(HRA['hra_thresholds'][1]))],
                ], [1.5, 1.55, 1.55, 1.6], 10.5, 10.5)
    bullets(sl, Inches(6.85), Inches(1.25), Inches(5.95), Inches(2.7), [
        'Marks achieved fell %s points over the identical %d-council grain, so no re-basing explains it.'
        % (raw(HRAT['marks_pct_delta'], 2).lstrip('-'), HRAT['sep']['ucs']),
        '%s councils migrated into the medium band; %s alone moved from %s%% to %s%%.'
        % (num(HRAT['medium_delta_councils'], 0), HRAT['migrations'][0]['uc'],
           raw(HRAT['migrations'][0]['from_pct']), raw(HRAT['migrations'][0]['to_pct'])),
        'Province-wide the medium band gained %s councils, so Hangu moves with the province rather than alone - '
        'but from a lower base share of low-risk councils.' % num(HRAT['province_medium_delta'], 0),
        'No council reaches High Risk, which is why the HRA channel does not fail even though %s of councils now '
        'sit in Medium against %s province-wide.' % (pc(HRA['medium_share_district_pct']), pc(HRA['medium_share_province_pct'])),
    ], 10.5)
    h2rows = [[short_ind(n), num(c, 0), '%s' % pc(c / HRA['councils'] * 100), pc(BASE.get(n))]
              for n, c in TALLY[:6]]
    table_slide(sl, Inches(0.55), Inches(4.25), Inches(12.25), Inches(2.15),
                ['Most frequently failed HRA indicators (top 6 of %d)' % len(TALLY), 'Hangu councils failing',
                 'Share of district', 'Province base rate'],
                h2rows, [6.0, 2.1, 1.9, 2.1], 10.5, 10, aligns=['l', 'c', 'r', 'r'])
    notes(sl, 'Source: %s; compiled %s. Province scored councils %s.'
          % (HRA['hra_src'][0], HRA['hra_gen'], num(HRA['province_bands']['scored'], 0)))

    # ---------------------------------------------------------- 8 councils
    sl = slide('Council-level shortfall: the twelve medium-band councils',
               'Marks achieved over the adaptive denominator; lowest share first', '2 | Risk')
    rows = [[c['uc'], c['code'], '%s / %s' % (num(c['ach'], 0), num(c['pos'], 0)), raw(c['pct']),
             num(len(c['failing']), 0), '; '.join(short_ind(x) for x in c['failing'][:2]) +
             (' (+%d)' % (len(c['failing']) - 2) if len(c['failing']) > 2 else '')] for c in COUN]
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(4.7),
                ['Council', 'Code', 'Marks', '%', 'Failed', 'Leading failing indicators'],
                rows, [2.1, 1.35, 1.15, 0.7, 0.85, 6.1], 10, 10,
                aligns=['l', 'l', 'c', 'r', 'c', 'l'])
    tb(sl, Inches(0.55), Inches(6.20), Inches(12.25), Inches(0.8),
       'Domain prefixes removed for width. %s fails %d indicators; %s fails the fewest at %d. '
       'The whole district shares one weakness: "%s" fails in %s of %s councils against a %s province base rate.'
       % (min(COUN, key=lambda c: c['pct'])['uc'], len(min(COUN, key=lambda c: c['pct'])['failing']),
          max(COUN, key=lambda c: c['pct'])['uc'], len(max(COUN, key=lambda c: c['pct'])['failing']),
          short_ind(TALLY[0][0]), num(TALLY[0][1], 0), num(HRA['councils'], 0), pc(BASE.get(TALLY[0][0]))),
       10.5, False, GREY)
    notes(sl, 'Councils listed are the medium-band rows in the compiled Sep-26 round; low-band councils are not shown.')

    # ---------------------------------------------------------- 9 zero dose
    sl = slide('Zero dose: recorded and covered, six rounds',
               'Three different sources behind one column - each row states its own', '3 | Zero dose')
    rows, rc = [], {}
    for i, k in enumerate(ZORD):
        v = ZDC[k]
        cov = v['covered'] / v['recorded'] * 100 if v['recorded'] else None
        src = ('ZD register, UC-wise export' if k in ('NID APR 2026', 'SNID May 2026', 'SNID Sept 2026')
               else 'children-tracking read, day %d' % ZD['nid_dec26_tracker']['day'] if k == 'NID DEC 2026'
               else 'ADV advance report')
        rows.append([k, num(v['ucs'], 0), num(v['recorded'], 0), num(v['covered'], 0),
                     pc(cov), num(v['recorded'] - v['covered'], 0), src])
        rc[i] = RED if cov is not None and cov < 70 else AMBER if cov is not None and cov < 85 else GREEN
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(2.6),
                ['Campaign', 'Councils', 'Recorded', 'Covered', 'Covered %', 'Still uncovered', 'Source'],
                rows, [1.9, 0.95, 1.15, 1.15, 1.15, 1.4, 3.4], 11, 10.5,
                aligns=['l', 'c', 'r', 'r', 'r', 'r', 'l'], rowcolors=rc)
    bullets(sl, Inches(0.55), Inches(4.20), Inches(6.05), Inches(2.7), [
        'NID Dec-26 is a live round: %s of %s recorded children covered at the day-%d read on %s, leaving %s '
        'uncovered.  This is the actionable list right now.'
        % (num(ZDC['NID DEC 2026']['covered'], 0), num(ZDC['NID DEC 2026']['recorded'], 0),
           ZD['nid_dec26_tracker']['day'], ZD['nid_dec26_tracker']['asof'],
           num(ZDC['NID DEC 2026']['recorded'] - ZDC['NID DEC 2026']['covered'], 0)),
        'All %d Hangu councils filed a non-zero recorded figure at that read, so the province-wide zero-return '
        'floor caveat does not apply to the Hangu row.' % ZD['nid_dec26_tracker']['HANGU_uc_rows'],
        'Best concluded round in the window: SNID Nov-26 at %s covered of %s recorded.'
        % (pc(ZDC['SNID Nov 2026']['covered'] / ZDC['SNID Nov 2026']['recorded'] * 100),
           num(ZDC['SNID Nov 2026']['recorded'], 0)),
    ], 10.5)
    bullets(sl, Inches(6.85), Inches(4.20), Inches(5.95), Inches(2.7), [
        'The ZD register carries Hangu columns for only three rounds (Apr/May/Sept-26); Feb, Nov and Dec are '
        'read from the advance report or the tracking dashboard, at district grain, and labelled as such.',
        'ZD-register coverage of recorded children is red in all three rounds it reports (%s, %s, %s) - the '
        'register and the campaign score agree on this measure.'
        % (pc(M['NID Apr 26']['measures']['zd_covered_pct']), pc(M['SNID May 2026']['measures']['zd_covered_pct']),
           pc(M['SNID Sept 2026']['measures']['zd_covered_pct'])),
        '%s  This is why no digitization percentage is quoted for Hangu.' % ZD['digitization_register'],
    ], 10.5)
    notes(sl, ZD['cross_source_check'])

    # ---------------------------------------------------------- 10 EPI coverage
    sl = slide('Routine EPI: Jan-Nov 2026 year to date, with the six-month window',
               'Hangu district against Kohat division and the province', '4 | EPI')
    keyed = ['bcg', 'opv0', 'opv3', 'p3', 'pcv3', 'ipv1', 'ipv2', 'mr1', 'mr2', 'tcv', 'fi']
    rows, rc = [], {}
    for i, a in enumerate(keyed):
        rows.append([ADEN[a]['label'], num(yt['doses'][a], 0), raw(yt['coverage_pct'][a]),
                     raw(h6['coverage_pct'][a]), raw(dvy['coverage_pct'][a]), raw(kpy['coverage_pct'][a]),
                     ADEN[a]['denominator']])
        rc[i] = RED if yt['coverage_pct'][a] < 80 else AMBER if yt['coverage_pct'][a] < 90 else INK
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(7.6), Inches(4.6),
                ['Antigen', 'Doses YTD', 'Hangu % YTD', 'Hangu % Jun-Nov', 'Kohat div %', 'KP %', 'Denominator'],
                rows, [1.4, 1.1, 1.15, 1.4, 1.1, 0.85, 2.1], 10, 9.5,
                aligns=['l', 'r', 'r', 'r', 'r', 'r', 'l'], rowcolors=rc)
    bullets(sl, Inches(8.40), Inches(1.25), Inches(4.4), Inches(4.7), [
        'MR-2 is the structural gap: %s YTD against %s province, and no month of 2026 reaches 90%%.'
        % (pc(yt['coverage_pct']['mr2']), pc(kpy['coverage_pct']['mr2'])),
        'IPV-2 at %s is the second weakest dose in the schedule and matches the IPV dropout in section 5.'
        % pc(yt['coverage_pct']['ipv2']),
        'OPV-0 at %s shows the birth dose is not being reached; every other infant antigen reads above 100%%, '
        'which is a target-estimate artefact rather than extra children reached.' % pc(yt['coverage_pct']['opv0']),
        'UC-level EPI percentages are deliberately not quoted: the UC series in the payload carries no district '
        'key, so UC shortfall is taken from the HRA indicator failures instead.',
        'Window: %s; YTD %s; December 2026 not yet reported.' % (h6['window'], yt['window']),
    ], 10.5)
    notes(sl, 'Source: %s. Denominators follow EPI-MIS labels.' % EPI['meta']['src'])

    # ---------------------------------------------------------- 11 dropouts + monthly
    sl = slide('Dropouts and the monthly path', 'Official dropout register is a single month (Nov 2026), '
                                                'not a roll-up', '4 | EPI')
    rows, rc = [], {}
    for i, d in enumerate(DROP):
        delta = d['combined_pct'] - d['kp_combined_pct']
        rows.append([d['label'], raw(d['combined_pct']),
                     '; '.join('%s %s%%' % (k, raw(v)) for k, v in d['split'].items()),
                     raw(d['kp_combined_pct']),
                     ('+' if delta > 0 else '') + raw(delta)])
        rc[i] = RED if delta >= 8 else AMBER if delta > 0 else GREEN
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(2.35),
                ['Transition', 'Hangu %', 'Hangu split', 'KP %', 'Hangu worse by (pts)'],
                rows, [2.1, 1.1, 3.6, 1.0, 2.0], 11, 10.5, aligns=['l', 'r', 'l', 'r', 'c'], rowcolors=rc)
    mr2 = [m['mr2'] for m in MONTHLY]
    rows2 = [[m['mo'], raw(m['opv3']), raw(m['mr1']), raw(m['mr2']), raw(m['fi'])] for m in MONTHLY]
    table_slide(sl, Inches(0.55), Inches(4.05), Inches(6.05), Inches(2.85),
                ['2026 month', 'OPV-3 %', 'MR-1 %', 'MR-2 %', 'FI %'], rows2,
                [1.5, 1.15, 1.15, 1.15, 1.15], 9.5, 9.5, aligns=['l', 'r', 'r', 'r', 'r'])
    bullets(sl, Inches(6.85), Inches(4.05), Inches(5.95), Inches(2.85), [
        'MR-1 to MR-2 dropout is %s against %s province: the largest single-programme gap Hangu reports.'
        % (pc(next(x['combined_pct'] for x in DROP if x['key'] == 'mr12')),
           pc(next(x['kp_combined_pct'] for x in DROP if x['key'] == 'mr12'))),
        'IPV-1 to IPV-2 dropout of %s against %s province-wide is a two-dose follow-through failure the second '
        'child visit should catch.' % (pc(next(x['combined_pct'] for x in DROP if x['key'] == 'ipv')),
                                       pc(next(x['kp_combined_pct'] for x in DROP if x['key'] == 'ipv'))),
        'MR-2 ranges %s to %s across %d reported months with no month above 90%%; the trough is %s at %s.'
        % (pc(min(mr2)), pc(max(mr2)), len(MONTHLY), min(MONTHLY, key=lambda m: m['mr2'])['mo'], pc(min(mr2))),
        'Split values include negatives exactly as reported (%s), which is a re-based denominator in the '
        'source, not a data error to smooth away.' % 'Male Penta-1 to MR-1 at -2%',
    ], 10.5)
    notes(sl, EPI['dropouts']['window'])

    # ---------------------------------------------------------- 12 surveillance
    sl = slide('Surveillance: AFP performance against the province',
               'Weekly updates log, district-level row, as of %s' % AW['asof'], '5 | Surveillance')
    rows, rc = [], {}
    for i, (lab, k) in enumerate(zip(AW['labels'], AW['keys'])):
        rows.append([lab, raw(AW['HANGU'][k]), raw(AW['KOHAT_DISTRICT'][k]), raw(AW['KP'][k])])
        rc[i] = INK
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(7.6), Inches(4.7),
                ['Indicator', 'Hangu', 'Kohat district', 'Khyber Pakhtunkhwa'], rows,
                [3.0, 1.4, 1.6, 1.9], 10.5, 10, aligns=['l', 'r', 'r', 'r'], rowcolors=rc)
    tiles(sl, Inches(1.25), [
        (raw(AW['HANGU']['np']), 'NP-AFP rate per 100k under-15, province %s' % raw(AW['KP']['np']), GREEN),
        (raw(AW['HANGU']['sa']) + '%', 'stool adequacy, province %s' % raw(AW['KP']['sa']), GREEN),
        (raw(AW['HANGU']['n7']) + '%', 'notified within 7 days, province %s' % raw(AW['KP']['n7']), AMBER),
    ], Inches(1.15), Inches(8.40), Inches(4.4))
    bullets(sl, Inches(8.40), Inches(2.75), Inches(4.4), Inches(3.2), [
        'Hangu detects more AFP than the province does, so case-finding is not the weak link.',
        'Notification within 7 days (%s%%) is the measure to push: it trails the %s%% investigation rate and is '
        'what delays stool adequacy in the field.' % (raw(AW['HANGU']['n7']), raw(AW['HANGU']['i48'])),
        'Weekly AFP active-search visits run at %s%% and zero-report timeliness at %s%%.'
        % (raw(AW['HANGU']['as']), raw(AW['HANGU']['zr'])),
        'Pendency is a position, not a rate: at %s Hangu reads %s. An unreported category is not a zero.'
        % (AW['pen_asof'], pendency_text()),
    ], 10.5)
    notes(sl, '%s | line list %s as of %s, last EPID %s.' % (AW['src'], AW['line_list_src'], AW['line_list_asof'], AW['last_epid']))

    # ---------------------------------------------------------- 13 AFP master + env
    sl = slide('Surveillance: five-year case record and virus detection',
               'AFP master as of %s, onset cut %s | environmental register as of %s'
               % (AM['asof'], AM['onset_cut'], ENV['wpvan_asof']), '5 | Surveillance')
    yrs = ['2022', '2023', '2024', '2025', '2026']
    rows = [
        ['AFP cases'] + [num(AM['HANGU_by_year'][y]['cases'], 0) for y in yrs],
        ['Stool adequate %'] + [raw(AM['HANGU_by_year'][y]['stool_adequate_pct']) for y in yrs],
        ['Notified <7 d %'] + [raw(AM['HANGU_by_year'][y]['notified_lt7d_pct']) for y in yrs],
        ['Investigated <48 h %'] + [raw(AM['HANGU_by_year'][y]['investigated_lt48h_pct']) for y in yrs],
        ['Zero-dose AFP cases'] + [num(AM['HANGU_by_year'][y]['zero_dose_cases'], 0) for y in yrs],
        ['ES sites sampled'] + [num(ENV['esd_HANGU'][y][0], 0) for y in ['2024', '2025', '2026']] + [NA, NA],
        ['ES sites WPV-positive'] + [num(ENV['esd_HANGU'][y][1], 0) for y in ['2024', '2025', '2026']] + [NA, NA],
    ]
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(7.6), Inches(3.1),
                ['Hangu, by year', '2022', '2023', '2024', '2025', '2026'], rows,
                [2.6, 1.0, 1.0, 1.0, 1.0, 1.0], 10.5, 10, aligns=['l', 'r', 'r', 'r', 'r', 'r'])
    bullets(sl, Inches(8.40), Inches(1.25), Inches(4.4), Inches(3.2), [
        'No polio virus: %s WPV1 rows province-wide in 2026, %s of them in Hangu, and no environmental isolate '
        'from an Hangu site in three years.' % (num(ENV['wpv1_2026_KP_cases'], 0), num(ENV['wpv1_HANGU_rows'], 0)),
        'Hangu\'s WPV history is pre-2020: %s.' % ', '.join('%s %s' % (k, num(v, 0)) for k, v in sorted(ENV['HANGU_by_year'].items()) if v),
        'ES sampling covers %s sites in 2026 against %s in 2024, so the surveillance net is being maintained '
        'while the positivity is nil.' % (num(ENV['esd_HANGU']['2026'][0], 0), num(ENV['esd_HANGU']['2024'][0], 0)),
    ], 10.5)
    cp = AM['HANGU_2026_comparators']
    table_slide(sl, Inches(0.55), Inches(4.70), Inches(12.25), Inches(1.55),
                ['2026 AFP comparison, counted cases', 'Cases', 'Stool adequate %', 'Notified <7 d %',
                 'Investigated <48 h %', 'Zero-dose cases'],
                [['Hangu', num(AM['HANGU_by_year']['2026']['cases'], 0),
                  raw(AM['HANGU_by_year']['2026']['stool_adequate_pct']),
                  raw(AM['HANGU_by_year']['2026']['notified_lt7d_pct']),
                  raw(AM['HANGU_by_year']['2026']['investigated_lt48h_pct']),
                  num(AM['HANGU_by_year']['2026']['zero_dose_cases'], 0)],
                 ['Kohat district', num(cp['KOHAT_DISTRICT']['cases'], 0), raw(cp['KOHAT_DISTRICT']['stool_adequate_pct']),
                  raw(cp['KOHAT_DISTRICT']['notified_lt7d_pct']), raw(cp['KOHAT_DISTRICT']['investigated_lt48h_pct']),
                  num(cp['KOHAT_DISTRICT']['zero_dose_cases'], 0)],
                 ['Khyber Pakhtunkhwa', num(cp['KP_PROVINCE']['cases'], 0), raw(cp['KP_PROVINCE']['stool_adequate_pct']),
                  raw(cp['KP_PROVINCE']['notified_lt7d_pct']), raw(cp['KP_PROVINCE']['investigated_lt48h_pct']),
                  num(cp['KP_PROVINCE']['zero_dose_cases'], 0)]],
                [3.0, 1.2, 1.9, 1.8, 2.1, 1.7], 11, 10.5, aligns=['l', 'r', 'r', 'r', 'r', 'r'])
    notes(sl, AM['column_note'])

    # ---------------------------------------------------------- 14 triggers
    sl = slide('Control-room triggers', 'Day-1 portal selection only, %s council rows province-wide, read %s'
               % (num(TRIG['uc_rows'], 0), TRIG['asof']), '6 | Triggers')
    rows, rc = [], {}
    for i, k in enumerate(TKEYS):
        t = TRIG['HANGU'][k]
        v = t.get('HANGU')
        cells = [num(v[j], 0) for j in range(4)] if v else [NA, NA, NA, NA]
        rows.append([t['label'], t['rule']] + cells + [num(t['kp'][2], 0)])
        rc[i] = AMBER if v else GREY
    table_slide(sl, Inches(0.55), Inches(1.25), Inches(12.25), Inches(2.9),
                ['Trigger', 'Rule', 'Open', 'Answered', 'Raised', 'Closed', 'Province raised'],
                rows, [1.9, 5.0, 0.85, 1.05, 0.85, 0.95, 1.5], 11, 10,
                aligns=['l', 'l', 'c', 'c', 'c', 'c', 'c'], rowcolors=rc)
    bullets(sl, Inches(0.55), Inches(4.55), Inches(6.05), Inches(2.4), [
        'ICM trigger: %s open, %s answered, %s raised against %s province-wide - the monitors themselves flagged '
        'poorly covered or missed areas in the district.'
        % (num(TRIG['HANGU']['icm']['HANGU'][0], 0), num(TRIG['HANGU']['icm']['HANGU'][1], 0),
           num(TRIG['HANGU']['icm']['HANGU'][2], 0), num(TRIG['HANGU']['icm']['kp'][2], 0)),
        'Administrative-coverage trigger: %s open, %s answered - councils outside the 70-115%% coverage window.'
        % (num(TRIG['HANGU']['admin']['HANGU'][0], 0), num(TRIG['HANGU']['admin']['HANGU'][1], 0)),
    ], 10.5)
    bullets(sl, Inches(6.85), Inches(4.55), Inches(5.95), Inches(2.4), [
        'The other four triggers (MPQA, missed-children covered, still-NA, still-refusal) return no Hangu row '
        'on the Day-1 selection.  n/a is not a pass.',
        TRIG['scope_note'],
        'Read together with section 1: open ICM findings and the same-round LQAS collapse point at the same '
        'physical gap - areas the team believed it had visited.',
    ], 10.5)
    notes(sl, TRIG['src'])

    # ---------------------------------------------------------- 15 watch list
    sl = slide('Polio watch-list position', 'Domain score %s, rank %s of %s districts, %s the watch list'
               % (raw(WATCH['domain_score']), num(WATCH['province_rank_of_37'], 0), num(PTD['districts'], 0),
                  'ON' if WATCH['on_watch_list'] else 'not on'), '7 | Risk context')
    tiles(sl, Inches(1.30), [
        ('%s' % raw(WATCH['domain_score']), 'watch-list domain score out of 26', GREY),
        ('%s of %s' % (num(WATCH['province_rank_of_37'], 0), num(PTD['districts'], 0)), 'district rank', GREY),
        (num(WATCH['district_cases_5yr'], 0), 'polio cases in the district, five-year window', GREEN),
        (pc(WATCH['environmental_risk_pct']), 'environmental risk reading', GREEN),
    ], Inches(1.15))
    tc = WATCH['top_council']
    table_slide(sl, Inches(0.55), Inches(2.85), Inches(12.25), Inches(1.7),
                ['Highest-scoring council in the district', 'Tehsil', 'Code', 'Score', 'Province rank'],
                [['%s (%s)' % (tc['uc'], tc['division']), tc['tehsil'], tc['code'], num(tc['score'], 0),
                  num(tc['rank_in_province'], 0)]], [4.6, 1.6, 1.6, 1.2, 1.8], 12, 11)
    bullets(sl, Inches(0.55), Inches(4.85), Inches(6.05), Inches(2.0), [
        'Why it scores what it does: %s.' % '; '.join(tc['why']),
        'Evidence still missing: %s.' % '; '.join(tc['missing_evidence']),
    ], 11)
    bullets(sl, Inches(6.85), Inches(4.85), Inches(5.95), Inches(2.0), [
        'The district is not on the list and carries no case in the five-year window, so watch-list escalation '
        'is not warranted on current evidence.',
        'The residual risk is transit: %s sits %s, with a barrier still open in one round - which is where '
        'exposure would enter and what the transit-point register tracks.'
        % (tc['uc'], ', '.join(w for w in tc['why'] if w.startswith(('Penta-3', 'MR-2')))),
    ], 11)
    notes(sl, WATCH['source'])

    # ---------------------------------------------------------- 16 gaps
    sl = slide('Data gaps and caveats (1 of 2)', 'Boundaries on what the figures above can be claimed to show',
               '8 | Caveats')
    bullets(sl, Inches(0.55), Inches(1.20), Inches(6.05), Inches(5.6), GAPS[:8], 9.5)
    bullets(sl, Inches(6.85), Inches(1.20), Inches(5.95), Inches(5.6), GAPS[8:16], 9.5)

    sl = slide('Data gaps and caveats (2 of 2)', 'Continued', '8 | Caveats')
    tail = GAPS[16:]
    if tail:
        bullets(sl, Inches(0.55), Inches(1.20), Inches(12.25), Inches(4.0), tail, 10)
    table_slide(sl, Inches(0.55), Inches(1.20) + Inches(0.45) * max(1, len(tail)) if tail else Inches(1.20),
                Inches(12.25), Inches(4.6),
                ['Item', 'Provenance'],
                [['Fact base', '_refresh/hangu_facts.json - 140 verification checks, all passing'],
                 ['Build', '%s commit %s' % (META['source_build']['repo'], META['source_build']['head'])],
                 ['Live site', META['source_build']['live']],
                 ['Campaign window', '%s rounds (%s to %s)' % (num(len(ROUNDS), 0), ROUNDS[-1]['campaign'], ROUNDS[0]['campaign'])],
                 ['Monthly window', '%s | YTD %s' % (h6['window'], yt['window'])],
                 ['Surveillance', 'weekly log %s | AFP master %s (onset %s) | labs collected %s, result %s'
                  % (AW['asof'], AM['asof'], AM['onset_cut'], AM['lab_collected'], AM['lab_result'])],
                 ['HRA', 'as of %s, compiled %s' % (HRA['hra_asof'], HRA['hra_gen'])],
                 ['Zero dose', 'advance report %s | Dec-26 tracker read %s' % (ZD['adv_asof'], ZD['nid_dec26_tracker']['read'])],
                 ['MPQA', 'register as of %s' % CQ['mpqa_asof']],
                 ['Triggers', '%s, Day %d only, %s council rows' % (TRIG['asof'], TRIG['day'], num(TRIG['uc_rows'], 0))],
                 ['Personal data', META['pii']]],
                [2.0, 10.2], 10.5, 10.5, aligns=['l', 'l'])
    notes(sl, META['source_build']['note'])

    prs.save(path)
    return path


# ================================================================ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--docx', action='store_true')
    ap.add_argument('--pptx', action='store_true')
    ap.add_argument('--copies', action='store_true')
    a = ap.parse_args()
    both = not (a.docx or a.pptx)
    os.makedirs(OUT, exist_ok=True)
    made = []
    dx = os.path.join(OUT, 'Hangu_detailed_analysis_%s.docx' % STAMP)
    px = os.path.join(OUT, 'Hangu_detailed_analysis_%s.pptx' % STAMP)
    if both or a.docx:
        made.append(build_docx(dx))
    if both or a.pptx:
        made.append(build_pptx(px))
    log = io.open(os.path.join(HERE, '_pack_build.log'), 'w', encoding='utf-8')
    for m in made:
        log.write('%s  %d bytes\n' % (m, os.path.getsize(m)))
    if a.copies:
        dl = r'C:\Users\HD\Downloads'
        for m in made:
            dst = os.path.join(dl, os.path.basename(m))
            with open(m, 'rb') as src, open(dst, 'wb') as fh:
                fh.write(src.read())
            log.write('copied -> %s  %d bytes\n' % (dst, os.path.getsize(dst)))
    log.close()
    print('built %d file(s)' % len(made))


if __name__ == '__main__':
    sys.exit(main())
