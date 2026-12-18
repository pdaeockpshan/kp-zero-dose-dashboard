# -*- coding: utf-8 -*-
"""Re-point the installed transit header at the 1218f restatement text.

The 18-Dec read was installed by _patch_ctran_1218e.py from out/ctran_block_1218e.js.  The extractor
then learned to pluralise its restatement key ("WAZIR-N (1 rows: 532)" -> "(1 row: 532)"), and that is
the only difference between the 1218e and 1218f captures: the register, the 560 spot rows, every day
column, the fix line and all figures are byte-identical.  So this swaps one string inside the header
rather than re-installing the block, and it proves the two payloads differ in no other field first.

STATUS: applied 18-Dec-2026 10:29 PKT against the backup _bak_index_before_ctran1218f.html.  The published
rest line now reads "WAZIR-N (1 row: 532)" beside "NOWSHERA (2 rows: 91, 92)", and the browser confirms the
#cdTranFix slot draws both without a doubled terminator and hides a district's line in a scope that does not
include it.  Same state as _patch_ctran_1218e.py: master only, nothing synced or pushed.

Run with --apply to write; without it the report is printed and nothing is saved.
"""
import io
import json
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(os.path.dirname(HERE), 'index.html')
CRLF = '\r\n'
OLD = os.path.join(HERE, 'out', 'ctran_1218e.json')
NEW = os.path.join(HERE, 'out', 'ctran_1218f.json')
HEAD = re.compile(r"(const CTRAN=\{read:'2026-12-18',fix:'[^']*',rest:')([^']*)(')")


def pure_crlf(text):
    assert CRLF in text
    rest = text.replace(CRLF, '')
    assert '\r' not in rest and '\n' not in rest, 'Not pure CRLF'


def main():
    apply = '--apply' in sys.argv
    o = json.load(io.open(OLD, encoding='utf-8'))
    n = json.load(io.open(NEW, encoding='utf-8'))
    assert o['rest'] != n['rest'], 'the restatement text did not change'
    for k in ('read', 'src', 'reg', 'spots', 'days', 'filed', 'teams', 'fix', 'fixes'):
        assert o[k] == n[k], 'the %s payload moved - this is a data change, use the install patch' % k
    ao, an = dict(o['audit']), dict(n['audit'])
    ao.pop('repair_restated'), an.pop('repair_restated')
    assert ao == an, 'the repair audit moved: %r / %r' % (ao, an)
    assert n['rest'].count(' | ') == 1 and '(1 row: ' in n['rest'] and '(2 rows: ' in n['rest'], n['rest']

    s = io.open(INDEX, encoding='utf-8', newline='').read()
    pure_crlf(s)
    hits = list(HEAD.finditer(s))
    assert len(hits) == 1, 'transit header anchors: %d' % len(hits)
    assert hits[0].group(2) == o['rest'], 'the installed restatement line is not the 1218e text'
    assert s.count("rest:'%s'" % o['rest']) == 1, 'the old line appears more than once'
    new = s[:hits[0].start(2)] + n['rest'] + s[hits[0].end(2):]
    delta = len(new) - len(s)
    print('restatement key re-worded: %d -> %d chars (%+d bytes)' % (len(o['rest']), len(n['rest']), delta))
    print('  old: %s' % o['rest'][-90:])
    print('  new: %s' % n['rest'][-90:])
    assert new.count("rest:'%s'" % n['rest']) == 1 and "rest:'%s'" % o['rest'] not in new
    assert new.count('const CTRAN={read:%r,' % n['read']) == 1, 'transit header duplicated'
    pure_crlf(new)
    if not apply:
        print('DRY RUN, nothing written')
        return
    bak = os.path.join(HERE, '_bak_index_before_ctran1218f.html')
    assert not os.path.exists(bak), 'backup exists, refusing to overwrite: ' + bak
    shutil.copyfile(INDEX, bak)
    io.open(INDEX, 'w', encoding='utf-8', newline='').write(new)
    check = io.open(INDEX, encoding='utf-8', newline='').read()
    assert check == new, 'write-back differs'
    assert list(HEAD.finditer(check))[0].group(2) == n['rest'], 'restatement line not on disk'
    pure_crlf(check)
    print('wrote %s (backup %s)' % (INDEX, os.path.basename(bak)))


if __name__ == '__main__':
    main()
