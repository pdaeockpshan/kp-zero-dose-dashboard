# -*- coding: utf-8 -*-
"""Record that the temp AFP masters were removed once the payload was installed.

The round's prose said the directory "must not survive the round". It no longer does, and the proof of
that is worth keeping: each .REC member was compared byte for byte against the entry inside the owner's
own zip before removal, so deleting the copies lost nothing that cannot be re-extracted.

Two more corrections ride along. The first draft left the sentence running on ("...holds the copied AFP
masters ... are person-level"), and the staging list in "Not published" has to name the scripts added
after it was written, or the commit list the section promises will not match the files that exist.

Every anchor is written without a backslash so the identical swap works in SOURCES.md (single) and in
_doc_wpvll_md_1229.py (doubled, because it is a Python string literal). Afterwards the builder's SEC
literal must be byte-equal to the installed section again and SOURCES.md must stay LF-only. An edit
whose target is already present is skipped, so the script can be re-run.
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, 'SOURCES.md')
PY = os.path.join(HERE, '_doc_wpvll_md_1229.py')
NL = chr(10)

EDITS = [
    ('249 B) are person-level, so that directory was',
     '249 B); they are person-level, so that directory was', 'temp-masters'),
    ('afp1229` holds the copied AFP', 'afp1229` held the copied AFP', 'temp-verb'),
    (NL.join([
        'the two installers (`_refresh/extract_wpvll.py` builds the payload, `_refresh/patch_afpd_1229.py` and',
        '`_refresh/patch_wpvll_1229.py` + `_refresh/patch_wpvll_yrfix_1229.py` write the master), the gate',
    ]), NL.join([
        'the installer scripts (`_refresh/extract_wpvll.py` builds the payload; `_refresh/patch_afpd_1229.py`,',
        '`_refresh/patch_wpvll_1229.py` and its follow-up `_refresh/patch_wpvll_yrfix_1229.py` write the master),',
        'the gate',
    ]), 'installer-count'),
    (NL.join([
        'evidence (`_refresh/_wpvll_probe_1229.py`, `_refresh/_wpvll_diff_1229.py`, `_refresh/_cmp_afpd.py`,',
        '`_refresh/_doc_wpvll_1229.py`, `_refresh/_doc_wpvll_md_1229.py`, `_refresh/_fix_wpvll_md_bs_1229.py`),',
    ]), NL.join([
        'evidence (`_refresh/_wpvll_probe_1229.py`, `_refresh/_wpvll_diff_1229.py`, `_refresh/_cmp_afpd.py`,',
        '`_refresh/_doc_wpvll_1229.py`, `_refresh/_doc_wpvll_md_1229.py`, `_refresh/_fix_wpvll_md_bs_1229.py`,',
        '`_refresh/_doc_cr12_1229.py`, `_refresh/_cr12_profile_1229.py`, `_refresh/_cr12_cmp_1229.py`,',
        '`_refresh/_doc_afptmp_1229.py`),',
    ]), 'staging-list'),
]


def patch(target, tag):
    raw = io.open(target, 'rb').read()
    if raw.count(b'\r'):
        print('ERR %s carries a CR' % tag)
        return 1
    txt = raw.decode('utf-8')
    size0 = len(raw)
    done = 0
    for old, new, name in EDITS:
        if new in txt:
            print('%s: %s already applied' % (tag, name))
            continue
        n = txt.count(old)
        if n == 0:
            print('%s: %s anchor absent, skipped' % (tag, name))
            continue
        if n != 1:
            print('ERR %s: %s anchor found %d times, expected 1' % (tag, name, n))
            return 1
        txt = txt.replace(old, new, 1)
        if txt.count(new) != 1:
            print('ERR %s: %s replacement did not land once' % (tag, name))
            return 1
        print('%s: %s applied' % (tag, name))
        done += 1
    if '\r' in txt:
        print('ERR %s: output carries a CR' % tag)
        return 1
    if not done:
        print('%s: nothing to write' % tag)
        return 0
    data = txt.encode('utf-8')
    tmp = target + '.tmp_afptmp'
    with io.open(tmp, 'wb') as f:
        f.write(data)
    if io.open(tmp, 'rb').read() != data:
        print('ERR %s: round-trip mismatch, nothing replaced' % tag)
        os.remove(tmp)
        return 1
    for suf in ('', 'b', 'c', 'd', 'e'):
        bak = target + '.bak_afptmp' + suf
        if not os.path.exists(bak):
            break
    os.replace(target, bak)
    os.replace(tmp, target)
    print('%s: %d -> %d bytes (%+d), %d edits, backup %s, LF-only'
          % (tag, size0, len(data), len(data) - size0, done, os.path.basename(bak)))
    return 0


def verify():
    sys.path.insert(0, HERE)
    import _doc_wpvll_md_1229 as mod
    md = io.open(MD, 'r', encoding='utf-8').read()
    if md[md.index(mod.HEAD):] != mod.SEC:
        print('ERR builder SEC no longer equals the installed section')
        print(repr(md[md.index(mod.HEAD):][:0]))
        return 1
    if 'holds the copied AFP' in md:
        print('ERR the stale "holds" verb survived')
        return 1
    print('OK builder SEC == installed section, %d lines' % md.count(NL))
    return 0


def main():
    for target, tag in ((MD, 'SOURCES.md'), (PY, '_doc_wpvll_md_1229.py')):
        rc = patch(target, tag)
        if rc:
            return rc
    return verify()


if __name__ == '__main__':
    sys.exit(main())
