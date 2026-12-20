# -*- coding: utf-8 -*-
"""Correct two sentences in the installed const TRIG note (20-Dec read).

Both sentences classify registers by whether the portal takes feedback for them, and both get it wrong in
the same direction: TRIGFB={mpqa,icm}, so FOUR of the six registers carry no portal feedback field (admin
coverage is the fourth), and each sentence says "the three".  Left standing, the note reads as if
administrative coverage answered a trigger somewhere, and it hides that admin grew 110 -> 115 while the
other no-feedback registers fell.  Nothing about the figures moves - only which register each figure
belongs to.

Usage:  python _note_1220.py          dry run: prints the before/after and the derived checks
        python _note_1220.py --apply  backs up index.html, then writes
"""
import io
import json
import os
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
HTML = os.path.join(REPO, 'index.html')
ANCHOR = 'const TRIG = '

OLD_A = ('and the whole fall sits in the three registers that carry no portal feedback field: missed children '
         'covered 10 -> 6 UCs, still Not Available 16 -> 4 and still refusing 3 -> 1, while the answered '
         'registers held or grew.')
NEW_A = ('and the whole fall sits in three of the four no-feedback registers: missed children covered 10 -> 6 UCs, '
         'still Not Available 16 -> 4 and still refusing 3 -> 1, while administrative coverage - the fourth - grew '
         '110 -> 115 and the two answered registers held or grew.')
OLD_B = 'The three unfeedbacked registers now read 10.29-24.05% missed children covered'
NEW_B = 'The three band registers now read 10.29-24.05% missed children covered'


def main():
    apply = '--apply' in sys.argv[1:]
    raw = io.open(HTML, encoding='utf-8', newline='').read()
    assert raw.count('\r\n') == raw.count('\n') > 0, 'index.html is not uniformly CRLF'
    lf = raw.replace('\r\n', '\n')
    i = lf.index(ANCHOR)
    obj, end = json.JSONDecoder().raw_decode(lf[i + len(ANCHOR):])
    note = obj['note']
    assert note.count(OLD_A) == 1 and note.count(OLD_B) == 1, 'the note is not the 20-Dec text this patch expects'
    assert lf.count(OLD_A) == 1 and lf.count(OLD_B) == 1, 'a sentence appears outside const TRIG - patch there too, by hand'

    tots = {b['id']: b['tot'] for b in obj['t']}
    assert (tots['mcov'][2], tots['stillna'][2], tots['stillref'][2], tots['admin'][2]) == (6, 4, 1, 115), tots
    assert (tots['mpqa'][2], tots['icm'][2], tots['icm'][3]) == (55, 375, 368), tots
    band = [b for b in obj['t'] if b.get('cut')]
    assert [b['id'] for b in band] == ['mcov', 'stillna', 'stillref'], [b['id'] for b in band]
    assert all('not a portal threshold' in b['cut'] for b in band)
    assert [b['id'] for b in obj['t'] if b['tot'][3]] == ['mpqa', 'icm'], 'the feedback split moved'

    new = note.replace(OLD_A, NEW_A).replace(OLD_B, NEW_B)
    print('note %d -> %d chars' % (len(note), len(new)))
    for sent in new.split('. '):
        if 'no-feedback registers' in sent or 'band registers' in sent:
            print('  >', sent.strip() + '.')
    if not apply:
        print('\nDRY RUN. Nothing written.')
        return
    bak = os.path.join(HERE, '_bak_index_before_notefix_%s.html' % datetime.now().strftime('%Y%m%d_%H%M%S'))
    shutil.copyfile(HTML, bak)
    io.open(HTML, 'w', encoding='utf-8', newline='').write(raw.replace(OLD_A, NEW_A).replace(OLD_B, NEW_B))
    chk = io.open(HTML, encoding='utf-8', newline='').read()
    assert chk.count(OLD_A) == 0 and chk.count(OLD_B) == 0
    assert chk.count('\r\n') == chk.count('\n') > 0
    o2, _ = json.JSONDecoder().raw_decode(chk.replace('\r\n', '\n')[chk.replace('\r\n', '\n').index(ANCHOR) + len(ANCHOR):])
    assert o2['note'] == new and o2['t'] == obj['t'] and o2['asof'] == obj['asof'], 'the const stopped parsing the same way'
    print('\nOK wrote index.html (%d bytes), backup %s' % (os.path.getsize(HTML), os.path.basename(bak)))


if __name__ == '__main__':
    main()
