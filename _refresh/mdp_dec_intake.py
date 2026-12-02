"""Build the NID Dec-2026 district intake workbook (8 day tabs, 37 districts on each).

Mirrors the shared Google Sheet the dashboard already reads for this round:
  https://docs.google.com/spreadsheets/d/1-vDJknbHSHYVlyPbtA2FN_lE3dPfWfmEddYVbZz9etc/edit
Division and District are the codes the sheet carries (HAZARA / ABOTABAD), one pre-made
row per district per day, and there is no Blockers tab and no form this round. Header
names are the ones mdpFeedParse accepts; tab names are the ones the feed asks for.
"""
import json
import os

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, 'index.html')
SHEET_URL = ('https://docs.google.com/spreadsheets/d/'
             '1-vDJknbHSHYVlyPbtA2FN_lE3dPfWfmEddYVbZz9etc/edit')
OUTS = [os.path.join(ROOT, '_refresh', 'mdep', 'NID_Dec-2026_district_intake_sheet.xlsx'),
        os.path.join(os.path.expanduser('~'), 'Downloads',
                     'NID_Dec-2026_district_intake_sheet.xlsx')]

CADRES = ['Mobile teams', 'Influencers', 'Fixed teams', 'Transit teams', 'Roaming teams',
          'AIC teams', 'UPEC chairmen', 'DCF teams', 'Security']
REASONS = ['SEC', 'NET', 'BOY', 'STK', 'TRA', 'OTH']
HEAD = (['Timestamp', 'Division', 'District', 'Campaign day', 'UCs planned', 'UCs reported']
        + [h for c in CADRES for h in (c + ' planned', c + ' deployed')]
        + ['Security incidents',
           'Why is deployment late (SEC / NET / BOY / STK / TRA / OTH)'])
TABS = [('Day-1st', 1), ('Day-2nd', 2), ('Day-3rd', 3), ('Day-4th', 4), ('Day-5th', 5),
        ('Day-6th', 6), ('Day-7th', 7), ('Day-8th', 8)]
L = len(HEAD)

HDR_FILL = PatternFill('solid', fgColor='FF5B21B6')
ID_FILL = PatternFill('solid', fgColor='FFEEF0F6')
FILL_FILL = PatternFill('solid', fgColor='FFFFF7CC')
WHITE = Font(color='FFFFFFFF', bold=True, size=10)
SMALL = Font(size=10)


def scope():
    t = open(MASTER, encoding='utf-8', newline='').read()
    k = t.index('const NRMP = ')
    rmp, _ = json.JSONDecoder().raw_decode(t[k + len('const NRMP = '):])
    # the shared sheet writes every code in capitals (WAZIR-S UPPER), so the workbook matches it
    rows = [{'n': r['src'].upper(), 'd': r['d'], 'dv': r['dv'], 'uc': r.get('uc', 0)}
            for r in rmp['rows']]
    return sorted(rows, key=lambda r: (r['dv'], r['n']))


def read_me(ws, districts):
    ws.column_dimensions['A'].width = 116
    names = ', '.join(n for n, _ in TABS)
    lines = [
        ('Morning team deployment - NID Dec-2026 district intake sheet', 'title'),
        ('NID Dec-2026 - %d districts - %d day tabs - one pre-made row per district per day it runs'
         % (len(districts), len(TABS)), 'sub'),
        ('Live shared copy: %s' % SHEET_URL, 'sub'),
        ('', ''),
        ('How to file', 'h'),
        ('1. Open the tab for the campaign day (%s) and find your district in the District column.'
         % names, ''),
        ('2. Type the time of this update in the Timestamp column as 24-hour HH:MM (for example 08:15).', ''),
        ('3. Type UCs planned, UCs reported, and the planned / deployed number for each team type.', ''),
        ('4. Add security incidents if any, and the reason code if teams are short.', ''),
        ('5. That is all - do not add rows, columns or tabs, and do not rename a day tab. The page '
         'reads the day tabs by itself.', ''),
        ('', ''),
        ('Rules', 'h'),
        ('- Counts only. Never type a name, a phone number or a remark: this sheet is public because the '
         'dashboard is public.', ''),
        ('- Planned may stay blank; the plan on file is used then. A typed 0 is kept as 0.', ''),
        ('- Reason codes: SEC security, NET network, BOY boycott / access refusal, STK strike / road '
         'closure, TRA transport, OTH other. Combine with commas if more than one applies.', ''),
        ('- Filing again: just edit your row and update the time. For the same district and day the later '
         'time wins, so there is no need to delete anything.', ''),
        ('- A half-filled row never reaches the dashboard: a row counts only once a reported or deployed '
         'count, an incident or a reason is typed on it.', ''),
        ('', ''),
        ('Offline', 'h'),
        ('The Sheets app keeps edits made without a connection and syncs them when the phone is back '
         'online. This workbook is the same layout, so a row filed here can be copied into the shared '
         'sheet unchanged - the shared sheet is the one the dashboard reads.', ''),
        ('', ''),
        ('Day blocks', 'h'),
        ('- Days 1-5 (Day-1st to Day-5th): active days, every district. Days 6-8 (Day-6th to Day-8th): '
         'catch-up, still every district - this round runs 5 active + 3 catch-up = 8 days for the whole '
         'province.', ''),
        ('- Day-8th is a spare extension tab; a district files there only if the desk asks it to.', ''),
        ('- An extended catch-up day beyond day 8 is asked for by a district and added by the reporting '
         'desk; the page reads only the tabs named in its tab list.', ''),
        ('', ''),
        ('Reading', 'h'),
        ('The dashboard reads each day tab of the shared sheet as CSV every time the Morning deployment '
         'tab opens (at most every two minutes while it stays open). Nothing here is written by the '
         'dashboard.', ''),
        ('', ''),
        ('Share and protection (owner, once)', 'h'),
        ('1. File > Share > General access: "Anyone with the link" - Viewer is enough for the dashboard to '
         'read it; Editor is what districts need to type.', ''),
        ('2. Select the header row and the Division / District / Campaign day columns, then Data > Protect '
         'ranges, so a district cannot rename its row or shift a column.', ''),
        ('3. Keep the day tabs named %s - the dashboard asks for those names.' % names, ''),
    ]
    for i, (txt, kind) in enumerate(lines, start=1):
        c = ws.cell(row=i, column=1, value=txt)
        c.alignment = Alignment(vertical='top', wrap_text=True)
        if kind == 'title':
            c.font = Font(bold=True, size=14)
        elif kind == 'sub':
            c.font = Font(size=10, italic=True, color='FF555555')
        elif kind == 'h':
            c.font = Font(bold=True, size=11, color='FF5B21B6')


def build():
    districts = scope()
    wb = Workbook()
    first = wb.active
    first.title = TABS[0][0]
    day_sheets = [first] + [wb.create_sheet(name) for name, _ in TABS[1:]]
    lists = wb.create_sheet('Lists')
    rme = wb.create_sheet('Read me')

    notes = {
        1: 'Time of this update, 24-hour HH:MM (08:15). A row with no reported or deployed count is '
           'ignored; the time orders a district that files twice.',
        2: 'Pre-filled. Do not change.',
        3: 'Pre-filled. Do not change.',
        4: 'Pre-filled campaign day. Do not change.',
        L: 'SEC / NET / BOY / STK / TRA / OTH, comma-separated when more than one applies.',
    }
    for (name, day), ws in zip(TABS, day_sheets):
        last = len(districts) + 1
        for j, h in enumerate(HEAD, start=1):
            c = ws.cell(row=1, column=j, value=h)
            c.fill = HDR_FILL
            c.font = WHITE
            c.alignment = Alignment(vertical='center', wrap_text=True, horizontal='center')
        for j, txt in notes.items():
            ws.cell(row=1, column=j).comment = Comment(txt, 'Reporting desk', width=260, height=90)

        r = 2
        for o in districts:
            for j, v in enumerate(['', o['dv'], o['n'], day], start=1):
                c = ws.cell(row=r, column=j, value=v)
                c.font = SMALL
                c.fill = FILL_FILL if j == 1 else ID_FILL
                if j == 1:
                    c.number_format = '@'
                c.alignment = Alignment(vertical='center')
            r += 1

        ws.freeze_panes = 'A2'
        ws.auto_filter.ref = 'A1:%s%d' % (get_column_letter(L), last)
        widths = {1: 11, 2: 14, 3: 15, 4: 9, 5: 8, 6: 8}
        for j in range(1, L + 1):
            ws.column_dimensions[get_column_letter(j)].width = widths.get(j, 12)
        ws.row_dimensions[1].height = 42

        def dv_list(col, first_row, last_row, target, title, prompt):
            d = DataValidation(type='list',
                               formula1='Lists!$%s$%d:$%s$%d' % (col, first_row, col, last_row),
                               allow_blank=True, showDropDown=False)
            d.error = 'Pick a value from the list.'
            d.errorTitle = title
            d.errorStyle = 'stop'
            d.showErrorMessage = True
            d.prompt = prompt
            d.promptTitle = title
            d.showInputMessage = True
            ws.add_data_validation(d)
            d.add(target)

        dv_list('A', 2, len(districts) + 1, 'B2:B%d' % last, 'Division', 'Pre-filled.')
        dv_list('B', 2, len(districts) + 1, 'C2:C%d' % last, 'District', 'Pre-filled.')
        dv_list('D', 2, 13, 'D2:D%d' % last, 'Campaign day', 'Pre-filled.')

        num = DataValidation(type='whole', operator='between', formula1='0', formula2='100000',
                             allow_blank=True, showErrorMessage=True, errorTitle='Count',
                             error='Enter a whole number, 0 or more.',
                             prompt='Teams planned / deployed, UCs, incidents. Planned may stay blank.',
                             promptTitle='Count', showInputMessage=True)
        ws.add_data_validation(num)
        num.add('E2:Y%d' % last)

        rsn = DataValidation(type='list', formula1='"SEC,NET,BOY,STK,TRA,OTH"', allow_blank=True,
                             showErrorMessage=True, errorStyle='warning',
                             errorTitle='Reason', error='Codes are SEC, NET, BOY, STK, TRA, OTH.',
                             prompt='SEC security / NET network / BOY boycott / STK strike / TRA '
                                    'transport / OTH other',
                             promptTitle='Reason', showInputMessage=True)
        ws.add_data_validation(rsn)
        rsn.add('Z2:Z%d' % last)

    lists['A1'] = 'Division'
    for i, dv in enumerate(sorted({o['dv'] for o in districts}), start=2):
        lists.cell(row=i, column=1, value=dv)
    lists['B1'] = 'District'
    for i, n in enumerate(sorted({o['n'] for o in districts}), start=2):
        lists.cell(row=i, column=2, value=n)
    lists['D1'] = 'Campaign day'
    for i in range(1, 13):
        lists.cell(row=i + 1, column=4, value=i)
    lists['F1'] = 'Reason'
    for i, code in enumerate(REASONS, start=2):
        lists.cell(row=i, column=6, value=code)
    lists.sheet_state = 'hidden'

    read_me(rme, districts)
    for out in OUTS:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        wb.save(out)
        print('WROTE %s (%d bytes)' % (out, os.path.getsize(out)))
    print('  %d day tabs, %d columns, %d districts per tab (%d district-days)'
          % (len(TABS), L, len(districts), len(TABS) * len(districts)))
    print('  tabs: %s' % ' | '.join(n for n, _ in TABS))
    print('  division codes: %s' % ', '.join(sorted({o['dv'] for o in districts})))
    print('  uc plan sum: %d' % sum(o['uc'] for o in districts))


if __name__ == '__main__':
    build()
