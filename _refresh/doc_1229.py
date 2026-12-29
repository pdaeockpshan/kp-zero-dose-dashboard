# -*- coding: utf-8 -*-
"""Record the 29-Dec-2026 daytime round in the two documentation files.

Two raw-text edits, no JSON re-dump (re-writing sources.json through json.dump would reformat
every other slot and destroy the hand-kept ordering):

1. manual.trig.note - the closing sentence claimed TRIG.asof "stays 2026-12-17", which the 20-Dec
   install and the 29-Dec restamp both falsified. The sentence is rewritten to name the whole chain
   and the 29-Dec re-read is appended: 0 of 6 tables moved, the same 472 UC codes, restamp only.
2. manual.surv - gains a note, because the Surveillance overview's WPV1 blocks read three consts
   (WPVAN, WPVH, KSOC) that no sources.json slot owned, and the owner's download complaint was
   resolved by a UI/export change rather than a data refresh.

SOURCES.md (LF-only, unlike the CRLF JSON) gets the full round narrative.
"""
import hashlib
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SJ = os.path.join(HERE, 'sources.json')
MD = os.path.join(HERE, 'SOURCES.md')
D = '\u2013'

TRIG_OLD = 'The published cut is still portal Day 1 and TRIG.asof stays 2026-12-17.'
TRIG_NEW = (
    'The published cut is still portal Day 1 on every read, and TRIG.asof moved '
    '2026-12-17 ' + D + ' 2026-12-20 ' + D + ' 2026-12-29; the last step is a restamp only, not a '
    'new capture. 29-Dec-2026 third read, installed by patch_trig_1229.py (backup '
    '_bak_index_pre_trig1229.html, roll-up proof _trig_roll_1229.py, raw capture '
    'out/trig_1229_raw.json): the owner\'s tab was read exactly as they had left it - NID DEC 26 = '
    'DEC-26-1, province KP, dataview 3 UC Wise, campaign_day 1, all seven compliance triggers - and '
    'nothing moved. The six district tables are identical to the 20-Dec install (mpqa 48/7/55/55, '
    'icm 325/106/375/368, admin 57/58/115/0, mcov 3/3/6/0, stillna 2/2/4/0, stillref 0/1/1/0), the '
    'register still holds the same 472 UC codes over 36 districts, and a per-UC comparison against '
    'out/trig_1220.json found no flag, score or percentage field changed - including the 12 MPQA '
    'feedbacks entered between 17-Dec and 20-Dec, which are still the reason pending sits at 7 '
    'rather than 18. So no table was re-injected; only the vintage and the prose naming which read '
    'produced each comparison moved. The portal\'s own total row still prints 165 missed and 567 '
    'poorly covered areas, the same two numbers as 20-Dec, and Days 2-9 of the window were not '
    'queried on either read, which stays an empty query rather than zero triggers.'
)

SURV_LABEL = '   "label": "Surveillance (AFP + district surveillance)",'
SURV_NOTE = (
    'Three of the Surveillance overview\'s WPV1 blocks read consts this slot does not own, and no '
    'extractor writes them: WPVAN is the EOC register district counts from "EOC register, WPV1 cases '
    'from 2010.xlsx" (as-of 2026-12-14, 31 district rows, years 2010' + D + '2020 and 2022' + D
    + '2026 - the register holds no 2021 entry at all, so no 2021 column prints anywhere), WPVH is '
    'the EOC case line list (WMETA.ref 2026-12-23) and KSOC is the EOC "Key Social Characteristics" '
    'summary, which the portal holds for 2023-2026 only. renderNSurv decides per year which '
    'authority a figure uses - const get=y=>H[y]||Y[y], isH=y=>!!H[y] at 19987, where H=wpvHist() '
    'skips y>=2019 - so 2010' + D + '2018 come from the register and 2019 onward from the line list. '
    'The two sources disagree on 2019 (register 93, line list 82) and on 2026 (register 10, line '
    'list 11); the dashboard plots the line list from 2019 and the caption names both figures '
    'instead of hiding the gap. 29-Dec-2026 export correction (owner: "Cases by district when click '
    'download it only shows cases from 2023 to 2026 and not all, also add table download option as '
    'well"): the card header\'s only button exported KSOC, so the file could never be wider than the '
    'summary\'s four years. patch_cases_all.py added tWVAll - district x every year in the Years '
    'selection, all 16 by default, cells read from the same get(y)/isH(y) dictionaries the trend and '
    'district charts plot, so no new figure is computed - moved the social-characteristics export '
    'onto its own Case profile (CSV) button, and gave the header two iconned buttons (Cases by '
    'district CSV and Excel) writing WPV1_cases_by_district_all_years_<first>-<last>_KP.csv/.xlsx '
    'with a "Cases by district, all years" sheet tab. Verified 29-Dec against an independent Python '
    'derivation of the payload: 32 district rows, 783 cases, 16 year columns, register years '
    'summing 98/82/47/76/247/33/10/1/8 and line-list years 82/22/20/4/22/20/11, cell for cell; the '
    '2023' + D + '2026 columns read 4/22/20/11, exactly the KSOC case counts, so the fix widened the '
    'span without moving one figure the profile table already printed. Districts whose source '
    'spelling is not on the current 37-district list keep that spelling and are disclosed in the '
    'caption, never merged into areas they were later split into. The register-as-printed 2010' + D
    + '2018 table and its own download are unchanged.'
)

MD_TEXT = """

## The 29-Dec daytime round: the cases-by-district download spans every year on file, the triggers did not move, and three UI rounds ship

Four separate owner requests travelled together and are published together. Two are data questions
(the trigger register, the surveillance download), three are presentation (header scope prose,
top-nav icon colour, the photograph strip). Nothing here re-types a figure: the new table reads the
same dictionaries the charts already plot, and the trigger pass changed no table at all.

### The report, and what the button was actually doing

*"Chief check surveillance section, surveillance overview , Cases by district when click download it
only shows cases from 2023 to 2026 and not all, also add table download option as well and correct it
and publish the changes"*

The complaint is precise and so is its cause. The Surveillance overview card header had **one**
download, `btnNScsv`, and it exported `const KSOC` - the EOC "Key Social Characteristics" summary -
which the portal holds for **2023-2026 only**, four rows. So the file was correct for what it was
exporting and wrong for what its label promised: no downloadable table on that card spanned the
years the trend chart plots. The register-as-printed 2010-2018 table below it had its own button, so
the honest summary is that the page could give you 2010-2018 or 2023-2026 in a file, and nothing
gave you 2010 onward.

### The all-years matrix, built out of the charts' own numbers

`renderWVAll(get,isH,YRS,selSet)` was installed immediately before `renderWVHist()` (the renderer it
shares its two sources with) and is called on every pass from the same statement that runs the
register table. One row per district, one column per year in the Years picker, all 16 years on file
by default, and the cells are read from `get(y)` - literally `const get=y=>H[y]||Y[y], isH=y=>!!H[y]`
at [index.html:19987](file:///C:/Users/HD/Documents/kp-zero-dose-dashboard/index.html#L19987), the
same authority the trend chart, the district chart and the cards use. Register years (2010-2018) are
tinted grey, line-list years red, and every column header carries its own `tt` title naming which
source produced it, so the exported file says the same thing the screen does. A pinned `tfoot` gives
the KP total, labelled with its roll-up level.

The header keeps two buttons now, both iconned, and the social-characteristics export moved onto the
profile block under its own label:

- **Cases by district (CSV)** and **Cases by district (Excel)** - `tWVAll`, the all-years matrix.
- **Case profile (CSV)** - `KSOC`, on its own table, with a counter that states how many of the
  summary's four years the current selection includes.

`csvDownload`/`xlsxDownload` needed no change; the Excel twin only needed an `XLTAB` entry so its
sheet tab reads "Cases by district, all years" instead of a filename stem.

### What this did *not* touch, and why

The deck slide was left alone deliberately. `nsSlide` builds its chart from `const ys=yrs.slice(-4)`
under the heading "Cases by district, last 4 years" - four years is what that heading says it is, so
"not all" does not apply to it. Same reasoning for the register-as-printed table and its download,
which stay 2010-2018 and were proved unchanged.

### Verified against the payload, not against itself

The rendered table was compared with an independent Python derivation from the embedded consts:
**32 district rows, 783 cases, 16 year columns** (2010-2026 with no 2021), per-year sums
**98/82/47/76/247/33/10/1/8** for the nine register years and **82/22/20/4/22/20/11** for the seven
line-list years, i.e. 602 + 181 = 783 - matched cell for cell. The four profile years in the new
table read **4/22/20/11**, identical to `KSOC`'s own case counts, which is the proof that the fix
widened the span without moving any figure the old export already printed.

The captions surfaced the source conflicts on their own rather than being written around them:
**2019** register 93 against line list 82, **2026** register 10 against line list 11, both named in
`capWVAll` (1,325 chars) with the register-as-printed view pointed at the table below. Five district
spellings in the sources are not on the current 37-district list; they keep their source spelling and
are listed in the caption instead of being merged into the areas they were later split into.

Exports were proved by stubbing `csvDownload`/`xlsxDownload` (no files written) on the live DOM:
`WPV1_cases_by_district_all_years_2010-2026_KP.csv` - **18 columns, 33 rows** (32 districts + total) -
and its `.xlsx` twin; `Polio_cases_key_social_characteristics_2023-2026_All_districts.csv` - 4 rows;
`WPV1_cases_by_district_2010_2018_9yrs_All_districts.csv` - 31 rows, byte-identical behaviour to
before. A 3-year pick (first 2014, last 2026) exported **5 columns / 20 rows, 280 cases** and named
the span it was given, which is the check that the picker drives both the table and the filename.
`kscCnt` renders "4 of 4 summary years (2023-2026)". The bug found on the first pass and fixed the
same day: `renderWVAll` contained a leaked Python variable name (`+M+`), which threw at runtime, left
`wvAllCnt` and `capWVAll` empty and never wired the two header handlers - `node --check` passed it,
because the syntax was legal. `repair_cases_all.py` replaced that one line, and the same fix is now
in `patch_cases_all.py` so a re-run from the backup reaches the same bytes.

### Trigger re-read: nothing moved, so nothing was re-injected

*"chief also check triggers section from NEOC dashboard opened in built-in browser and update if
anything is updated"* - the answer is that the register had not moved since the 20-Dec install. The
owner's signed-in tab was read in the filter state they left it (NID DEC 26 = DEC-26-1, province KP,
dataview 3 UC Wise, campaign_day 1, all seven triggers), rolled up by `_trig_roll_1229.py` and
compared per UC against `out/trig_1220.json`. All six tables identical - mpqa 48/7/55/55, icm
325/106/375/368, admin 57/58/115/0, mcov 3/3/6/0, stillna 2/2/4/0, stillref 0/1/1/0 - the same 472 UC
codes over 36 districts, no flag/score/percentage field changed, and the portal's own total row
printing the same 165 missed / 567 poorly covered areas. `patch_trig_1229.py` therefore moved only
`"asof":"2026-12-20"` -> `"2026-12-29"` and the prose that names which read produced each comparison;
`day` stays 1 and no register was rewritten. The portal tab was read from the DOM only and left where
the owner had it.

### Three presentation rounds that had been sitting master-only

All three were verified on 29-Dec and never propagated, because the owner's publish words had not
arrived; they ride this publish. Each is documented from its own patch script:

- **Header scope prose behind a popover** (`patch_hdpop.py`, marker `id="hdStyle"`). The ~1,000-char
  `.sub` provenance line keeps its bytes untouched inside a `.hds` wrapper and only gains
  `display:none`, so the refresh patches that rewrite those sentences still find their anchors. One
  pill button hands the node to the existing `ntOpen`/`ntClose` note machinery, which is why
  outside-click, Escape, resize and scroll already close it and the print rules hide the trigger with
  the header. `ntOpen` gained an optional width argument instead of a forked function, and the panel
  styles key off `.hds` **never** off a class on `#ntpop`: that one element serves every note in the
  app and keeps its classes, so a panel-level marker would leak chip styling onto the next note
  opened.
- **Colourful, interactive top-nav icons** (`patch_tncolor.py` + `patch_tnact.py`, marker
  `id="tnColor"`). Nothing here picks a colour - each menu button already carries `--mc` from `TNM`
  and each tab `--tc` from its rail group class; the rules only change how a tile paints and answers
  the pointer (tinted gradient, expanding ring, sheen sweep on hover, a press that sets the tile
  down, heavier gradient when open). A menu added to `TNM` later inherits all of it. The repair was
  necessary: `patch_tncolor.py` copied `tnStyle`'s `.tnb.on` convention, but at runtime the bar
  carries `tnb act` on the current module and `tnb tnall` on the All chip, so the strongest colour
  state applied to nothing. Both selectors now exist (`.tnb.on .ti` x4, `.tnb.act .ti` x2) because
  `.on` is genuinely the class the in-module sheet tabs use.
- **Photographs behind a "Pictorial view" button** (`patch_gallery.py` + `patch_galico.py` +
  `patch_galesc.py` + `patch_galclose.py`, markers `id="galStyle"`, `id="galScript"`, `id="hpGal"`,
  `id="hpGalBtn"`). The nine `<figure>` blocks stay exactly where they are - the patch only wraps the
  existing `.hphotos` in a hidden dialog and puts the trigger where the strip sat, so no base64
  payload (100-300 KB each) is read, re-encoded or re-emitted. The figures keep their class, so the
  existing click-to-enlarge binding and the `#hpLb` lightbox (z-index 70, above the dialog's 64) work
  unchanged. The photograph count in the button label is read from the DOM, never typed, and the one
  main picture the owner asked to keep is the hero's own `--hbg` background, untouched. Three follow-
  ups the first pass needed: the camera icon path had been anchored into `TABICO` (tab -> icon name)
  instead of `ICO` (icon name -> svg path), so `SVGI(ICO[TABICO[tab]])` found nothing; the Escape
  guard had to move to the capture phase, because the lightbox's own document listener is registered
  earlier and fired first, so one keypress dismissed both layers; and closing the dialog while a
  photograph was enlarged left the full-screen picture floating over the front page, so `close()` now
  clears `#hpLb.hidden` too.

### Gates

`_refresh/_gate_1229.py index.html` on the working master: **29,319,563 bytes, md5 `6228cefb59`,
33,908 lines all CRLF (lone LF 0), 14 inline script blocks, node --check failures 0**, every marker
count as intended (`base64,` 10, `galopen` 0), and `const TRIG` re-read from the file as
`asof 2026-12-29`, `uc 472`, `day 1`, six tables with totals matching the 20-Dec install. Patch
chain for the master this round: `282ed59c82` -> `b5d275ebe6` (`patch_cases_all.py`) ->
`6228cefb59` (`repair_cases_all.py`). `take_screenshot` refused on this machine's hidden browser tab,
so every claim above is a DOM assertion and carries **no visual or rendering claim**.
"""


def patch_sources():
    raw = io.open(SJ, encoding='utf-8', newline='').read()
    if '29-Dec-2026 third read' in raw:
        print('sources.json already documented')
        return False
    assert raw.count('\n') == raw.count('\r\n'), 'sources.json is not pure CRLF'
    assert raw.count(TRIG_OLD) == 1, 'trig closing sentence anchor not unique'
    assert raw.count(SURV_LABEL) == 1, 'surv label anchor not unique'
    txt = raw.replace(TRIG_OLD, TRIG_NEW)
    ins = '   "note": %s,\r\n' % json.dumps(SURV_NOTE, ensure_ascii=False)
    assert '\n' not in json.dumps(SURV_NOTE, ensure_ascii=False)
    txt = txt.replace(SURV_LABEL + '\r\n', SURV_LABEL + '\r\n' + ins, 1)
    d = json.loads(txt)
    assert d['manual']['trig']['note'].endswith('rather than zero triggers.')
    assert 'tWVAll' in d['manual']['surv']['note']
    assert 'patch_cases_all.py' in d['manual']['surv']['note']
    assert len(d['manual']) == len(json.loads(raw)['manual']), 'a manual slot appeared'
    for k, v in d['manual'].items():
        assert isinstance(v, dict) and v.get('label'), k
    tmp = SJ + '.tmp_doc'
    io.open(tmp, 'w', encoding='utf-8', newline='').write(txt)
    back = io.open(tmp, encoding='utf-8', newline='').read()
    assert hashlib.md5(back.encode('utf-8')).hexdigest() == hashlib.md5(txt.encode('utf-8')).hexdigest()
    os.replace(tmp, SJ)
    print('sources.json  note keys now: trig %d surv %d  bytes %d'
          % (len(json.loads(back)['manual']['trig']['note']),
             len(json.loads(back)['manual']['surv']['note']), os.path.getsize(SJ)))
    return True


def patch_md():
    raw = io.open(MD, encoding='utf-8', newline='').read()
    if 'the cases-by-district export, the trigger re-read' in raw:
        print('SOURCES.md already documented')
        return False
    assert '\r' not in raw, 'SOURCES.md carries CR bytes'
    tmp = MD + '.tmp_doc'
    io.open(tmp, 'w', encoding='utf-8', newline='').write(
        raw.rstrip('\n') + '\n\n' + MD_TEXT.strip() + '\n')
    back = io.open(tmp, encoding='utf-8', newline='').read()
    assert back.startswith(raw.rstrip('\n'))
    os.replace(tmp, MD)
    print('SOURCES.md lines %d -> %d' % (raw.count('\n'), back.count('\n')))
    return True


def main():
    a = patch_sources()
    b = patch_md()
    print('DOC %s' % ('written' if (a or b) else 'no change'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
