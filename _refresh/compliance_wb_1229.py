# -*- coding: utf-8 -*-
"""Write the Outreach + RCA compliance workbook the owner asked for, from the published payloads.

Reads ESUP (supervisory checklists) and ERCA (RCA reports) out of index.html so the file can
only ever carry the figures the live site shows. Aggregates only - no person-level field exists
in either payload. Writes to Downloads and prints the totals it wrote, so the workbook can be
checked against the site without opening Excel.

Usage: python _refresh/compliance_wb_1229.py [--out PATH]
"""
import argparse
import io
import json
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dashpatch  # noqa: E402

DL = r'C:\Users\HD\Downloads'
MON = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
AGlab = [('bcg', 'BCG'), ('opv0', 'OPV-0'), ('p1', 'Penta-1'), ('p3', 'Penta-3'),
         ('pcv3', 'PCV-3'), ('ipv1', 'IPV-1'), ('ipv2', 'IPV-2'), ('rota2', 'Rota-2'),
         ('mr1', 'MR-1'), ('mr2', 'MR-2')]

HDR_FILL = PatternFill('solid', fgColor='123C5A')
HDR_FONT = Font(color='FFFFFF', bold=True, size=10)
TOT_FILL = PatternFill('solid', fgColor='DCE9F5')
THIN = Side(style='thin', color='B9C6D4')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def mlab(mo):
    return '%s %s' % (MON[int(mo[5:7]) - 1], mo[:4]) if mo else ''


def head(ws, cols, widths):
    ws.append([c for c in cols])
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.fill, c.font, c.border = HDR_FILL, HDR_FONT, BORDER
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.freeze_panes = 'A2'
    ws.row_dimensions[1].height = 30


def total_row(ws, cells):
    ws.append(cells)
    r = ws.max_row
    for c in ws[r]:
        c.fill, c.font, c.border = TOT_FILL, Font(bold=True, size=10), BORDER


def pct(n, d):
    return round(n / d * 100, 1) if d else None


def section(ws, title, sub=''):
    ws.append([title])
    c = ws.cell(ws.max_row, 1)
    c.font = Font(bold=True, size=12, color='123C5A')
    if sub:
        ws.append([sub])
        ws.cell(ws.max_row, 1).font = Font(italic=True, size=9, color='4A5568')


def notes_sheet(es, rc, wb):
    ws = wb.create_sheet('Read me')
    ws.column_dimensions['A'].width = 34
    ws.column_dimensions['B'].width = 118
    rows = [
        ('EPI compliance sheets - Outreach / fixed-site supervision and RCA', ''),
        ('Prepared', '29-Dec-2026, from the same payloads the live dashboard serves'),
        ('Data as of', '%s (both sources)' % es['asof']),
        ('Outreach / supervisory source', es['src']),
        ('RCA source', rc['src']),
        ('RCA period in the data', '%s - %s (%d months)' % (rc['from'], rc['to'], len(rc['mos']))),
        ('', ''),
        ('SHEETS', ''),
        ('Outreach district x month', 'One row per district-month from the supervisory checklists: visits by modality '
                                       'and, for each compliance indicator, how many visits were assessed, how many passed and the rate.'),
        ('Outreach KP by month', 'The same 16 indicators rolled to KP-wide per month - the compliance trend line.'),
        ('Outreach organisation x month', 'Visits by visiting organisation (Govt / WHO / UNICEF / NGO) and modality, per month.'),
        ('Outreach designation x month', 'Visits by the designation of the monitoring staff, per month.'),
        ('RCA district x month', 'One row per district-month: RCA visits, children checked, hard-to-reach split and the '
                                 'confirmed count and rate for each of 10 antigens.'),
        ('RCA organisation x month', 'RCA visits and children by organisation, per month.'),
        ('RCA district total', 'Whole-period roll-up of the district-month sheet, one row per district.'),
        ('RCA UC total', 'Whole-period roll-up per UC as the export spells it, with the first and last month that UC appears.'),
        ('RCA UC x month', 'The same at UC-month grain - the finest cut available in these exports.'),
        ('', ''),
        ('COLUMN DEFINITIONS', ''),
        ('Fixed / Outreach / Mobile visits', 'The modality recorded on the supervisory checklist. Mobile is a separate '
                                            'field only inside the organisation and designation cuts; district rows carry '
                                            'fixed and outreach.'),
        ('Indicator n / yes / %', 'n = checklists in that district-month that scored the item, yes = scored compliant, '
                                  '% = yes / n. A blank means the item was not scored there - never a 0%. '
                                  '"Vaccine stockout observed (bad)" is the one inverted column: its % is the share of '
                                  'assessed visits where a stockout WAS seen, so a lower figure is better.'),
        ('RCA visits / Children checked', 'Children reached by the vaccination teams and the children whose cards were checked.'),
        ('HTR visits / HTR children', 'The part of that done in hard-to-reach areas.'),
        ('Antigen count / %', 'Children checked whose card confirms that dose, and the share of children checked. '
                              'Rates are of children checked, not of the target population.'),
        ('Total row label', 'Every total states the grain it was summed at (districts / UCs / UC-months).'),
        ('', ''),
        ('LIMITS IN THIS DATA - read before quoting a figure', ''),
        ('Mobile modality', 'Filed only for Nov-2026 (63 visits, 23 districts) and Dec-2026 (90 visits, 21 districts); '
                            '153 in all. Every earlier month records fixed and outreach only, so a blank mobile column is '
                            'an absent field, not zero mobile activity.'),
        ('Month-less records', '21 RCA visits and 155 children sit in 3 district cells that carry no month, so the district-grain '
                               'total (120,152 visits / 1,111,628 children) is above the UC and UC-month grains (120,131 / 1,111,473). '
                               'Both are correct at their own grain - label which one you quote.'),
        ('IPV-1', 'Recorded on 6 of the 819 district-months; its rate is not province evidence.'),
        ('Blanks', 'HepB-BD blank in 51 district-months, OPV-0 in 2, Rota-2 in 1. No RCA or supervisory export exists before '
                   'Aug-2024, and no RCA export before Feb-2025.'),
        ('UC names', '1,375 of 1,408 UC spellings vary across months; 446 month x name cells are a split of one unit. The UC sheets '
                     'carry the name as the export wrote it, so the same unit can appear under two spellings.'),
        ('Kurram', 'The two export districts share one site key, so Kurram Upper and Kurram Lower and Central are separated on '
                   'the export name, not the key.'),
        ('Dec-2026', 'Still filling at the read date - month-end figures will rise.'),
        ('No personal data', 'Monitor names, CNIC/USERNAMES and vaccinator names were used only as opaque keys to count distinct '
                             'records. Nothing person-level is written into this workbook.'),
    ]
    for a, b in rows:
        ws.append([a, b])
        ws.cell(ws.max_row, 1).alignment = Alignment(vertical='top')
        ws.cell(ws.max_row, 2).alignment = Alignment(vertical='top', wrap_text=True)
        if a in ('SHEETS', 'COLUMN DEFINITIONS', 'LIMITS IN THIS DATA - read before quoting a figure'):
            ws.cell(ws.max_row, 1).font = Font(bold=True, size=11, color='123C5A')
        if b == '' and a and a != 'Prepared':
            ws.cell(ws.max_row, 1).font = Font(bold=True, size=11, color='123C5A')
    ws['A1'].font = Font(bold=True, size=14, color='123C5A')


def outreach_district(es, wb):
    ws = wb.create_sheet('Outreach district x month')
    ind = es['ind']
    cols = ['Month', 'District', 'Division', 'Export site keys', 'Fixed visits', 'Outreach visits', 'Mobile visits', 'Total visits']
    widths = [10, 20, 12, 22, 11, 13, 11, 11]
    for k in ind:
        cols += ['%s n' % es['indlab'][k], '%s yes' % es['indlab'][k], '%s %%' % es['indlab'][k]]
        widths += [9, 9, 8]
    head(ws, cols, widths)
    rows = sorted(es['rows'], key=lambda r: (r['mo'], r['ed']))
    tot = dict(f=0, o=0, m=0)
    itot = {k: [0, 0] for k in ind}
    for r in rows:
        mob = sum(v[2] for v in r['ag'].values())
        rec = [mlab(r['mo']), r['ed'], r['dv'], '; '.join(r['ds']), r['f'], r['o'], mob, r['f'] + r['o'] + mob]
        tot['f'] += r['f']
        tot['o'] += r['o']
        tot['m'] += mob
        for k in ind:
            y, n = (r['i'].get(k) or [0, 0])
            itot[k][0] += y
            itot[k][1] += n
            rec += [n or None, y or None, pct(y, n)]
        ws.append(rec)
    tr = ['TOTAL - %d district-months, %s - %s' % (len(rows), mlab(rows[0]['mo']), mlab(rows[-1]['mo'])),
          '%d districts' % len({r['ed'] for r in rows}), '', '', tot['f'], tot['o'], tot['m'], tot['f'] + tot['o'] + tot['m']]
    for k in ind:
        y, n = itot[k]
        tr += [n, y, pct(y, n)]
    total_row(ws, tr)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for c in row:
            c.border = BORDER
    return tot, itot


def outreach_month(es, wb):
    ws = wb.create_sheet('Outreach KP by month')
    ind = es['ind']
    per = {}
    for r in es['rows']:
        d = per.setdefault(r['mo'], dict(f=0, o=0, m=0, i={k: [0, 0] for k in ind}, ed=set()))
        d['f'] += r['f']
        d['o'] += r['o']
        d['m'] += sum(v[2] for v in r['ag'].values())
        d['ed'].add(r['ed'])
        for k, q in r['i'].items():
            d['i'][k][0] += q[0]
            d['i'][k][1] += q[1]
    cols = ['Month', 'Districts reporting', 'Fixed', 'Outreach', 'Mobile', 'Total visits'] + \
           ['%s %%' % es['indlab'][k] for k in ind] + ['%s assessed' % es['indlab'][k] for k in ind]
    head(ws, cols, [10, 12, 9, 10, 9, 12] + [11] * len(ind) + [11] * len(ind))
    gt = dict(f=0, o=0, m=0, i={k: [0, 0] for k in ind})
    for mo in sorted(per):
        d = per[mo]
        for k in ('f', 'o', 'm'):
            gt[k] += d[k]
        row = [mlab(mo), len(d['ed']), d['f'], d['o'], d['m'], d['f'] + d['o'] + d['m']]
        row += [pct(d['i'][k][0], d['i'][k][1]) for k in ind]
        row += [d['i'][k][1] or None for k in ind]
        for k in ind:
            gt['i'][k][0] += d['i'][k][0]
            gt['i'][k][1] += d['i'][k][1]
        ws.append(row)
    tr = ['TOTAL - %d months, whole period' % len(per), len({r['ed'] for r in es['rows']}),
          gt['f'], gt['o'], gt['m'], gt['f'] + gt['o'] + gt['m']]
    tr += [pct(gt['i'][k][0], gt['i'][k][1]) for k in ind]
    tr += [gt['i'][k][1] for k in ind]
    total_row(ws, tr)


def outreach_org(es, wb, key, title, first):
    ws = wb.create_sheet(title)
    per = {}
    for r in es['rows']:
        for name, tri in r[key].items():
            d = per.setdefault((r['mo'], name), [0, 0, 0, set()])
            for i in range(3):
                d[i] += tri[i]
            d[3].add(r['ed'])
    head(ws, ['Month', first, 'Fixed', 'Outreach', 'Mobile', 'Total visits', 'Districts'], [10, 34, 9, 10, 9, 12, 10])
    tot = [0, 0, 0]
    for mo, name in sorted(per, key=lambda x: (x[0], -sum(per[x][:3]))):
        f, o, m, eds = per[(mo, name)]
        tot[0] += f
        tot[1] += o
        tot[2] += m
        ws.append([mlab(mo), name, f, o, m, f + o + m, len(eds)])
    total_row(ws, ['TOTAL - %d month x %s rows' % (len(per), first.lower()), '', tot[0], tot[1], tot[2], sum(tot), ''])
    return tot


def rca_district(rc, wb):
    ws = wb.create_sheet('RCA district x month')
    cols = ['Month', 'District', 'Division', 'Export site keys', 'RCA visits', 'Children checked',
            'HTR visits', 'HTR children']
    for _, lab in AGlab:
        cols += ['%s confirmed' % lab, '%s %%' % lab]
    head(ws, cols, [10, 20, 12, 22, 11, 13, 11, 12] + [12, 8] * len(AGlab))
    tot = dict(v=0, k=0, hv=0, hk=0)
    at = {k: 0 for k, _ in AGlab}
    for r in sorted(rc['rows'], key=lambda r: (r['mo'], r['ed'])):
        rec = [mlab(r['mo']), r['ed'], r['dv'], '; '.join(r['ds']), r['v'], r['k'], r.get('hv') or 0, r.get('hk') or 0]
        tot['v'] += r['v']
        tot['k'] += r['k']
        tot['hv'] += r.get('hv') or 0
        tot['hk'] += r.get('hk') or 0
        for k, _ in AGlab:
            n = r.get(k) or 0
            at[k] += n
            rec += [n, pct(n, r['k'])]
        ws.append(rec)
    tr = ['TOTAL - %d district-months, %s - %s' % (len(rc['rows']), mlab(rc['mos'][0]), mlab(rc['mos'][-1])),
          '%d districts' % len({r['ed'] for r in rc['rows']}), '', '', tot['v'], tot['k'], tot['hv'], tot['hk']]
    for k, _ in AGlab:
        tr += [at[k], pct(at[k], tot['k'])]
    total_row(ws, tr)
    return tot, at


def rca_org(rc, wb):
    ws = wb.create_sheet('RCA organisation x month')
    per = {}
    for r in rc['rows']:
        for name, pair in (r.get('og') or {}).items():
            d = per.setdefault((r['mo'], name), [0, 0, set()])
            d[0] += pair[0]
            d[1] += pair[1]
            d[2].add(r['ed'])
    head(ws, ['Month', 'Organisation', 'RCA visits', 'Children checked', 'Districts'], [10, 34, 11, 14, 10])
    tv = tk = 0
    for mo, name in sorted(per, key=lambda x: (x[0], -per[x][0])):
        v, k, eds = per[(mo, name)]
        tv += v
        tk += k
        ws.append([mlab(mo), name, v, k, len(eds)])
    total_row(ws, ['TOTAL - %d month x organisation rows' % len(per), '', tv, tk, ''])
    return tv, tk


def rca_district_total(rc, wb):
    ws = wb.create_sheet('RCA district total')
    per = {}
    for r in rc['rows']:
        d = per.setdefault(r['ed'], dict(dv=r['dv'], v=0, k=0, hv=0, hk=0, mos=set(), **{k: 0 for k, _ in AGlab}))
        d['v'] += r['v']
        d['k'] += r['k']
        d['hv'] += r.get('hv') or 0
        d['hk'] += r.get('hk') or 0
        d['mos'].add(r['mo'])
        for k, _ in AGlab:
            d[k] += r.get(k) or 0
    head(ws, ['District', 'Division', 'Months reported', 'RCA visits', 'Children checked', 'HTR visits', 'HTR children'] +
         [lab for _, lab in AGlab] + ['%s %% of checked' % lab for _, lab in AGlab],
         [20, 12, 12, 11, 13, 11, 12] + [12] * len(AGlab) + [12] * len(AGlab))
    t = dict(v=0, k=0, hv=0, hk=0, a={k: 0 for k, _ in AGlab})
    for ed in sorted(per):
        d = per[ed]
        row = [ed, d['dv'], len(d['mos']), d['v'], d['k'], d['hv'], d['hk']]
        row += [d[k] for k, _ in AGlab]
        row += [pct(d[k], d['k']) for k, _ in AGlab]
        t['v'] += d['v']
        t['k'] += d['k']
        t['hv'] += d['hv']
        t['hk'] += d['hk']
        for k, _ in AGlab:
            t['a'][k] += d[k]
        ws.append(row)
    total_row(ws, ['TOTAL - %d districts, whole period' % len(per), '', '%d months' % len(rc['mos']),
                   t['v'], t['k'], t['hv'], t['hk']] +
              [t['a'][k] for k, _ in AGlab] + [pct(t['a'][k], t['k']) for k, _ in AGlab])
    return t


def rca_uc_total(rc, wb):
    ws = wb.create_sheet('RCA UC total')
    head(ws, ['District', 'UC (as the export spells it)', 'RCA visits', 'Children checked',
              'BCG confirmed', 'BCG %', 'Penta-3 confirmed', 'Penta-3 %', 'MR-1 confirmed', 'MR-1 %',
              'First month', 'Last month'],
         [20, 30, 11, 13, 13, 9, 14, 10, 13, 9, 11, 11])
    tv = tk = 0
    a = dict(b=0, p=0, m=0)
    for ed, uc, v, k, bcg, p3, mr1, fm, lm in rc['u']:
        tv += v
        tk += k
        a['b'] += bcg
        a['p'] += p3
        a['m'] += mr1
        ws.append([ed, uc, v, k, bcg, pct(bcg, k), p3, pct(p3, k), mr1, pct(mr1, k), mlab(fm), mlab(lm)])
    total_row(ws, ['TOTAL - %d UCs, whole period' % len(rc['u']), '', tv, tk, a['b'], pct(a['b'], tk),
                   a['p'], pct(a['p'], tk), a['m'], pct(a['m'], tk), mlab(rc['mos'][0]), mlab(rc['mos'][-1])])
    return tv, tk


def rca_uc_month(rc, wb):
    ws = wb.create_sheet('RCA UC x month')
    head(ws, ['Month', 'District', 'UC (as the export spells it)', 'RCA visits', 'Children checked',
              'BCG confirmed', 'Penta-3 confirmed', 'MR-1 confirmed'],
         [10, 20, 30, 11, 13, 13, 15, 13])
    mos, u = rc['mos'], rc['u']
    tv = tk = 0
    zero_v = 0
    for mi, ui, v, k, bcg, p3, mr1 in rc['um']:
        tv += v
        tk += k
        if not k:
            zero_v += 1
        ws.append([mlab(mos[mi]), u[ui][0], u[ui][1], v, k, bcg, p3, mr1])
    total_row(ws, ['TOTAL - %d UC-months, %s - %s' % (len(rc['um']), mlab(mos[0]), mlab(mos[-1])), '', '',
                   tv, tk, '', '', ''])
    return tv, tk, zero_v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(DL, 'EPI_Outreach_RCA_compliance_29-Dec-2026.xlsx'))
    a = ap.parse_args()
    s = io.open(os.path.join(REPO, 'index.html'), 'rb').read().decode('utf-8')
    es = json.loads(dashpatch.get_payload(s, 'ESUP').replace('<' + chr(92) + '/', '</'))
    rc = json.loads(dashpatch.get_payload(s, 'ERCA').replace('<' + chr(92) + '/', '</'))
    wb = Workbook()
    wb.remove(wb.active)
    notes_sheet(es, rc, wb)
    outreach_district(es, wb)
    outreach_month(es, wb)
    o_ag = outreach_org(es, wb, 'ag', 'Outreach organisation x month', 'Organisation')
    o_dg = outreach_org(es, wb, 'dg', 'Outreach designation x month', 'Designation')
    r_tot, r_ant = rca_district(rc, wb)
    r_org = rca_org(rc, wb)
    r_dt = rca_district_total(rc, wb)
    r_uc = rca_uc_total(rc, wb)
    r_ucm = rca_uc_month(rc, wb)
    for ws in wb.worksheets:
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.border = BORDER
    wb.save(a.out)
    print('wrote', a.out, format(os.path.getsize(a.out), ','), 'bytes')
    print('sheets:', wb.sheetnames)
    print('ESUP visits   fixed %s outreach %s mobile %s total %s' % (
        format(o_ag[0], ','), format(o_ag[1], ','), format(o_ag[2], ','), format(sum(o_ag), ',')))
    print('designation   fixed %s outreach %s mobile %s' % tuple(format(x, ',') for x in o_dg))
    print('ERCA district  visits %s children %s htr %s/%s  antigens %s' % (
        format(r_tot['v'], ','), format(r_tot['k'], ','), format(r_tot['hv'], ','), format(r_tot['hk'], ','),
        ' '.join('%s=%s' % (k, format(v, ',')) for k, v in r_ant.items())))
    print('ERCA org cut   visits %s children %s' % (format(r_org[0], ','), format(r_org[1], ',')))
    print('ERCA district-total sheet  visits %s children %s' % (
        format(r_dt['v'], ','), format(r_dt['k'], ',')))
    print('ERCA UC sheet  visits %s children %s' % (format(r_uc[0], ','), format(r_uc[1], ',')))
    print('ERCA UC-month  visits %s children %s  rows with 0 children %d' % (
        format(r_ucm[0], ','), format(r_ucm[1], ','), r_ucm[2]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
