"""Register the detailed-analysis module in _refresh/sources.json.

The module carries no payload const: every figure is derived at click time from
consts the dashboard already publishes, so `const`, `roots` and `patterns` are
empty the same way the `neoc` entry makes them empty.  It still needs a register
row, because without one the next reader finds six patch scripts, a pane
template, a Word/ZIP writer and an offline harness that nothing points to.

Written as a raw string insert, not a json.dump: the file's entries are not all
key-sorted, so a re-dump would silently reformat rows this round never touched.
"""
import io
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sources.json')
BAK = os.path.join(HERE, '_bak_sources_pre_pdax.json')

HOWTO = (
    "No extractor and no intake file: the whole module reads nothing outside the "
    "page. Install on an unpatched master with `python _refresh/patch_detailed_analysis.py` "
    "(dry run by default, --apply once it prints a clean diff) - it inserts the pane "
    "`<section id=\"p-pdax\">` from _refresh/da_pane.html and the script block "
    "`<script id=\"pdax-app\">` up to the `<!-- PDAXJS:END -->` marker, then later rounds are "
    "per-edit guarded patches that each assert one anchor and refuse a no-op: "
    "patch_da4_1230.py wraps the Gaps sheet, gives the antigen-band CSV/Excel export its fills, "
    "adds the year-wise sewage card to Surveillance quality and puts `#daESJump` on the ES table "
    "(the Word report writes the same jump as a real hyperlink); "
    "patch_da5_1230.py makes the workbook actually write (`xlWrite(fn,sh,false)`, because a second "
    "*Read me* sheet made ExcelJS throw and silently fall back to 21 loose CSVs) and lands the ES "
    "jump, since setTab()'s own animated scroll cancelled a smooth scrollIntoView; "
    "patch_da6_1230.py adds the Word report and the all-scopes pack; "
    "patch_da7_1230.py fixes three defects a browser pass found in it - headings that had swallowed "
    "their own <small> sub-line, a file name that named districts on a province roll-up, and a zip "
    "that stored every part; "
    "patch_da8_1230.py routes the workbook and deck names through `daFileName` too so all three "
    "files describing one scope agree.  "
    "Facts come from `daFacts(keys)`; `daSheet(F)` renders the pane the owner reads, "
    "`daSheets(F)` the 21-sheet workbook, `daDeck(PptxGenJS,F)` the deck, and "
    "`daWordRoot/daWordXml/daWordBytes` the report.  "
    "`daWordRoot(F)` sets innerHTML to the `daSheet(F)` markup on a detached div and walks the "
    "resulting nodes, so the report serialises what the pane already rendered rather than "
    "re-deriving numbers, because a second fact engine is exactly how a register and a report "
    "part company.  The .docx is hand-built: WordprocessingML plus `dxCmp`/`dxZip` writing a ZIP "
    "with CompressionStream('deflate-raw') entries (method 8) and a store (method 0) fallback - "
    "CRC over the raw bytes, APPNOTE central-directory offsets.  "
    "Buttons `daPrint` / `daBook` / `daDeckBtn` / `daWordBtn` / `daWordAll` / `daESJump` on the "
    "`#daDiv` and `#daDist` selects, progress in `#daStatus`.  "
    "`daWordAll` from province scope writes the 45 reports (1 province + 7 divisions + 37 "
    "districts) plus index.csv into one zip.  "
    "Check the Word writer offline with `node _refresh/_da6_zip_test.js` (Qoder's Electron binary "
    "with ELECTRON_RUN_AS_NODE=1): it re-reads the live block between the "
    "`/* ================= word report ================= */` and `/* ================= wiring ================= */` "
    "markers, stubs the page, and writes a sample .docx, a .zip and a store-only .docx.  "
    "Verify a landed report by unzipping it and reading `word/document.xml` - `node --check` proves "
    "the script parses, never that the archive is readable, and browser-use cannot see Downloads."
)

NOTE = (
    "Proven on the running page, not by string match, on 30-Dec-2026: single reports at 8 scopes and "
    "the full 46-entry pack from province scope, each landed report checked by unzipping it and reading "
    "`word/document.xml`, the styles, the footer `PAGE` field and the tables back with python-docx.  "
    "The pack's own index was checked against the archive it describes (45 rows, levels 1/7/37, the "
    "province's 1,417 UCs exactly the sum of its districts, the 7 division "
    "district-counts summing to 37).  Aggregates-only is asserted on the real download: 588 "
    "runs of 8+ consecutive digits, every one a UC code from the geo register, plus cnic / "
    "phone / guardian / gps / passport all absent.  "
    "Measured reason the pack is 732,117 B rather than the ~20 MB a stored build projects: the province "
    "report alone went from 2,326,986 B stored to 47,815 B deflated, its document.xml from 1,880,505 "
    "chars to 45,165 packed bytes, Hangu 36,337 -> 15,164, Kohat division 21,457; both archive shapes "
    "return `None` from `zipfile.testzip()`.  "
    "Known limits written down for the owner: the report reuses the page's short caveats instead of "
    "the Hangu pack's longer per-section narrative (929/15/152 paragraphs-tables-rows over 10 numbered "
    "sections versus 665/17/93 over 8 numbered H1 plus 11 H2, with 12 scope-derived caveats); a Word "
    "cross-reference target has no place to land in a flat report, so the ES "
    "line prints the destination in parentheses; and no Word or LibreOffice render was inspected - "
    "page appearance stays the owner's eye.  The Antigen coverage colours are static per-cell fills, "
    "not Excel conditionalFormatting rules (0 rule blocks, 5 solid fills), so editing a cell "
    "does not re-band it; the gaps workbook needs `xlWrite(fn,sh,false)` because `daSheets()` and "
    "`xlMeta()` each add a *Read me* sheet, which made ExcelJS reject the write and silently fall "
    "back to 21 loose CSVs.  "
    "Landed on index.html only - not synced to preview.html, public/index.html or "
    "Zero_Dose_Digitization_Dashboard.html and not published; that needs the owner's typed words. "
    "Register before/after: master 29,911,731 B at HEAD (LF-normalised blob) versus 29,979,823 B on "
    "disk, md5 3277a7f3efdf5cc66be73bcd26940a1c, CRLF pairs == LF count, stamp still 29-Dec-2026 23:31."
)

LABEL = ("Detailed-analysis report module - Word / workbook / deck / print exports at province, "
         "division and district scope (derived, no payload of its own)")

PORTAL = "None - reads only payloads the dashboard already publishes"

ANCHOR = '\n  "refc": {\n'
NEW = ('\n  "pdax": {\n'
       '   "const": [],\n'
       '   "howto": %s,\n'
       '   "label": %s,\n'
       '   "note": %s,\n'
       '   "patterns": [],\n'
       '   "portal": %s,\n'
       '   "roots": []\n'
       '  },\n') % (
    json.dumps(HOWTO, ensure_ascii=False),
    json.dumps(LABEL, ensure_ascii=False),
    json.dumps(NOTE, ensure_ascii=False),
    json.dumps(PORTAL, ensure_ascii=False),
)

APPLY = '--apply' in sys.argv


def main():
    disk = open(SRC, 'rb').read()
    CRLF = chr(13) + chr(10)
    assert disk.count(CRLF.encode()) == disk.count(bytes([10])) > 0, 'sources.json is not pure CRLF'
    raw = disk.decode('utf-8').replace(CRLF, chr(10))
    assert '\r' not in raw, 'a carriage return survived the CRLF translation'
    assert '"pdax"' not in raw, 'pdax already registered'
    assert raw.count(ANCHOR) == 1, 'the refc anchor is not unique'
    before, _, after = raw.partition(ANCHOR)
    assert '"neoc"' in before, 'pdax would not land after neoc'
    assert after.lstrip().startswith('"const"'), 'the refc body does not follow the anchor'

    cand = before + NEW.rstrip('\n') + ANCHOR + after
    D = json.loads(cand)
    man = D['manual']
    assert 'pdax' in man, 'pdax missing after parse'
    assert list(man) == sorted(man), 'manual keys left unsorted: %s' % list(man)
    for k in ('const', 'roots', 'patterns'):
        assert man['pdax'][k] == [], 'pdax %s must stay empty' % k
    for other in ('neoc', 'refc', 'sbc'):
        assert man[other] == json.loads(raw)['manual'][other], 'pdax changed the %s row' % other
    assert cand.startswith(before), 'the head of the file moved'
    assert cand.endswith(after), 'the tail of the file moved'
    assert len(cand) - len(raw) == len(NEW) - 1, 'unexpected growth'

    out = cand.replace(chr(10), CRLF).encode('utf-8')
    print('manual rows  %d -> %d' % (len(json.loads(raw)['manual']), len(man)))
    print('disk bytes   %d -> %d (+%d)' % (len(disk), len(out), len(out) - len(disk)))
    assert len(out) == len(cand.encode('utf-8')) + cand.count(chr(10)), 'the CRLF re-pairing is wrong'
    grew = len(out) - len(disk)
    assert grew == len(cand.encode('utf-8')) - len(raw.encode('utf-8')) + \
        cand.count(chr(10)) - raw.count(chr(10)), 'the CRLF growth does not match the inserted row'
    print('row chars    %d   non-ascii in row: %r' % (
        len(cand) - len(raw), sorted(set(c for c in NEW if ord(c) > 127))))
    print('howto chars  %d   note chars %d' % (len(HOWTO), len(NOTE)))
    if not APPLY:
        print('dry run - nothing written')
        return
    shutil.copyfile(SRC, BAK)
    assert open(BAK, 'rb').read() == disk, 'the backup differs from the original bytes'
    tmp = SRC + '.tmp1230'
    with io.open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(cand.replace(chr(10), CRLF))
    os.replace(tmp, SRC)
    assert open(SRC, 'rb').read() == out, 're-read differs from the candidate bytes'
    assert json.loads(out.decode('utf-8'))['manual']['pdax']['label'] == LABEL
    print('WROTE %s' % SRC)
    print('BACKUP %s' % BAK)


if __name__ == '__main__':
    main()
