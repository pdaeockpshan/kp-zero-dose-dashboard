# -*- coding: utf-8 -*-
"""Rebuild _refresh/sbc_block.html from the master, then prove patch_sbc.py is lossless.

Found while adding the filtered-read guard: sbc_block.html is dated 15-Dec 14:32 and carries 35,741
chars, while the installed SBC script block is 1,160,404.  The template is missing 19 functions the
live module has - rbars, rdistricts, refusal, rfootRows, rgeo, rkpis, rrows, rscale, rscoped, rsheets,
rstats, rstem, rwarn, sbcAgg, sbcDts, sbcFlags, sbcMatch, tLblOf - i.e. the refusal-cluster / PMC
views patched in on 16-Dec.  patch_sbc.py replaces both marker-delimited blocks wholesale, so running
it --apply on the stale template would have deleted that UI along with 199,005 bytes, while reporting
a clean "27 campaigns, 3141 records" build.

This regenerates the template from the bytes that actually render, and the proof is idempotence:
build(master) must return the master unchanged, byte for byte.  Nothing here writes index.html.
"""
import io
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, 'index.html')
BLOCK = os.path.join(HERE, 'sbc_block.html')
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import dashpatch  # noqa: E402

PANE, PEND = '<!-- SBC MODULE PANE -->', '<!-- END SBC MODULE PANE -->\r\n'
SHEAD, SEND = '<!-- SBC MODULE SCRIPT -->', '<!-- END SBC MODULE SCRIPT -->\r\n'


def cut(s, start, end):
    a = s.index(start)
    b = s.index(end, a) + len(end)
    return s[a:b]


def main():
    s = io.open(MASTER, encoding='utf-8', newline='').read()
    assert s.count(PANE) == s.count(PEND) == s.count(SHEAD) == s.count(SEND) == 1
    # take exactly what build() puts back: the marker-delimited inner text, no more, no less
    pane = cut(s, PANE, PEND)[len(PANE):-len(PEND)].replace('\r\n', '\n').strip()
    script = cut(s, SHEAD, SEND)[len(SHEAD):-len(SEND)].replace('\r\n', '\n').strip()
    assert script.startswith('<script>\n') and script.endswith('</script>'), script[:40] + ' / ' + script[-40:]

    i, e = dashpatch.payload_span(script, 'SBC')
    literal = script[i:e]
    data = json.loads(literal)
    canon = json.dumps(data, ensure_ascii=True, separators=(',', ':')).replace('<', '\\u003c')
    assert canon == literal, ('the embedded const is not the form build() emits: %d vs %d chars'
                              % (len(literal), len(canon)))
    script = script[:i] + '__SBC_DATA__' + script[e:]
    assert script.count('__SBC_DATA__') == 1 and pane.count('__SBC_DATA__') == 0

    old = io.open(BLOCK, encoding='utf-8', newline='').read()
    print('template was %d chars, mtime %s' % (len(old), time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(BLOCK)))))
    # build() re-emits the opening <script> tag around the split point, so the template carries the body only
    assert script.startswith('<script>\n')
    new = pane + '\n<script>\n' + script[len('<script>\n'):] + '\n'
    bak = os.path.join(HERE, '_bak_sbc_block_before_1217r.html')
    if os.path.exists(bak):
        kept = io.open(bak, encoding='utf-8', newline='').read()
        note = 'backup already holds the stale template' if kept != old else 'backup matches the template on disk'
        assert len(kept) < len(new), 'backup is not the pre-resync template'
    else:
        shutil.copyfile(BLOCK, bak)
        note = 'backed up the stale template'
    io.open(BLOCK, 'w', encoding='utf-8', newline='').write(new)
    print('template now %d chars (%+d), payload replaced by __SBC_DATA__ at one site'
          % (len(new), len(new) - len(old)))

    import patch_sbc
    patch_sbc.PAYLOAD = Path(os.path.join(HERE, 'out', 'sbc.json'))
    raw = io.open(MASTER, 'rb').read()
    cand, nc, nr = patch_sbc.build(raw, ())
    assert cand == raw, ('regenerated template is not lossless: %d -> %d bytes' % (len(raw), len(cand)))
    print('IDEMPOTENT: build() on the published payload returns index.html byte-for-byte (%d bytes, '
          '%d campaigns, %d records) - no shrink, so the route no longer reverts 16-Dec UI'
          % (len(cand), nc, nr))
    assert io.open(MASTER, 'rb').read() == raw, 'build() touched the master'
    print('master untouched at %d bytes; %s (%s)' % (len(raw), note, os.path.basename(bak)))


if __name__ == '__main__':
    main()
