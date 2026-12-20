# -*- coding: utf-8 -*-
"""Order the 20-Dec recorded-zero read stamp ascending, so the published range matches the files.

`_ndzd_1220.py` installed NDZD.read / ADV.src as '20-Dec-2026 20:55-20:54 PKT'. Both Downloads exports are 10,155
bytes and their local mtimes are 20:54:50 for the UC-grain file (summary_NID DEC 26_2026-12-20_085400.xls) and
20:55:27 for the district-grain cross-check (..._085333.xls), so the read runs 20:54 -> 20:55 and the installed form
counts down. The 18-Dec stamp it replaced reads '18:41-18:42', i.e. ascending, so the descending form also breaks
the convention the page already sets. Nothing divides or compares on this string - it is printed, never parsed -
so the fix is the 5 literal occurrences and nothing else.

Usage:  python _rdstamp_1220.py          dry run
        python _rdstamp_1220.py --apply  backs up index.html, then writes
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
OLD = '20-Dec-2026 20:55-20:54 PKT'
NEW = '20-Dec-2026 20:54-20:55 PKT'
EXPECT = 5


def mtimes():
    dl = os.path.join(os.path.expanduser('~'), 'Downloads')
    out = {}
    for name in ('summary_NID DEC 26_2026-12-20_085400.xls', 'summary_NID DEC 26_2026-12-20_085333.xls'):
        p = os.path.join(dl, name)
        assert os.path.exists(p), 'source export no longer in Downloads: ' + name
        out[name] = os.stat(p).st_size, datetime.fromtimestamp(os.stat(p).st_mtime).strftime('%H:%M:%S')
    return out


def main():
    apply = '--apply' in sys.argv[1:]
    mt = mtimes()
    lo = min(v[1] for v in mt.values())
    hi = max(v[1] for v in mt.values())
    print('Downloads mtimes: ' + ' | '.join('%s %d B %s' % (k.rsplit('_', 1)[1], v[0], v[1]) for k, v in sorted(mt.items())))
    assert (lo, hi) == ('20:54:50', '20:55:27'), (lo, hi)
    assert NEW == '20-Dec-2026 %s-%s PKT' % (lo[:5], hi[:5]), NEW

    raw = io.open(HTML, encoding='utf-8', newline='').read()
    assert raw.count('\r\n') == raw.count('\n') > 0, 'index.html is not uniformly CRLF'
    assert raw.count(OLD) == EXPECT, 'found %d, expected %d' % (raw.count(OLD), EXPECT)
    assert raw.count(NEW) == 0, 'already patched'
    new = raw.replace(OLD, NEW)

    # the two consts that hold it must still parse, must change only in that stamp, and must hold nothing stale
    dec = json.JSONDecoder()
    for label, anchor, key in (('NDZD', 'const NDZD=', 'read'), ('ADV', 'const ADV = ', 'src')):
        old_obj, _ = dec.raw_decode(raw[raw.index(anchor) + len(anchor):])
        obj, _ = dec.raw_decode(new[new.index(anchor) + len(anchor):])
        assert obj[key] == old_obj[key].replace(OLD, NEW), label + ': the stamp is not the only thing that moved'
        assert {k: v for k, v in obj.items() if k != key} == {k: v for k, v in old_obj.items() if k != key}
        assert len(json.dumps(obj)) == len(json.dumps(old_obj)), label + ': payload length changed'
        assert OLD not in json.dumps(obj) and NEW in json.dumps(obj[key]), label
        print('const %-5s %-4s carries the corrected stamp, every other field byte-equal' % (label, key))
    assert new.count(OLD) == 0 and new.count(NEW) == EXPECT
    assert len(new) == len(raw), 'the replacement changed the byte count'
    if not apply:
        print('\nDRY RUN. Nothing written.')
        return
    bak = os.path.join(HERE, '_bak_index_before_rdstamp_%s.html' % datetime.now().strftime('%Y%m%d_%H%M%S'))
    shutil.copyfile(HTML, bak)
    io.open(HTML, 'w', encoding='utf-8', newline='').write(new)
    chk = io.open(HTML, encoding='utf-8', newline='').read()
    assert chk == new and chk.count(NEW) == EXPECT and chk.count(OLD) == 0
    assert chk.count('\r\n') == chk.count('\n') > 0
    print('\nOK wrote index.html (%d bytes), backup %s' % (os.path.getsize(HTML), os.path.basename(bak)))


if __name__ == '__main__':
    main()
