# -*- coding: utf-8 -*-
"""Repair the doubled backslashes in the 29-Dec SOURCES.md section and in its builder.

SOURCES.md states Windows paths with a single backslash (44 lines already do). The 29-Dec
section arrived with two, because _doc_wpvll_md_1229.py wrote its SEC literal with four.
Both files are corrected here: the markdown is a targeted swap on the two exact path strings,
and the builder is swapped on the same strings one level up so a replay cannot reintroduce it.

Backslashes come from chr(92) rather than source literals: a heredoc or a Python string layer
can silently halve them, and the whole point of this script is to count them exactly.
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, 'SOURCES.md')
PY = os.path.join(HERE, '_doc_wpvll_md_1229.py')
B = chr(92)
HEAD = '## The 29-Dec evening round: a WPV1 case line list at council grain, and the AFP masters that moved with it'


def path(n):
    """The two offending absolute paths rendered with n backslashes per separator."""
    root = 'C:' + B * n + 'Users' + B * n + 'HD'
    return root + B * n + 'Downloads', root + B * n + 'AppData' + B * n + 'Local' + B * n + 'Temp' + B * n + 'afp1229'


def patch(target, frm, to, expect, tag):
    raw = io.open(target, 'rb').read()
    if raw.count(b'\r'):
        print('ERR %s carries a CR' % tag)
        return 1
    txt = raw.decode('utf-8')
    n = 0
    for src, want in zip(frm, expect):
        got = txt.count(src)
        if got != want:
            print('ERR %s: expected %d copy/copies of a path, found %d' % (tag, want, got))
            return 1
        n += got
    out = txt
    for src, dst in zip(frm, to):
        out = out.replace(src, dst)
    for src in frm:
        if src in out:
            print('ERR %s: a doubled path survived the swap' % tag)
            return 1
    if '\r' in out:
        print('ERR %s: output carries a CR' % tag)
        return 1
    data = out.encode('utf-8')
    tmp = target + '.tmp_bsfix1229'
    with io.open(tmp, 'wb') as f:
        f.write(data)
    if io.open(tmp, 'rb').read() != data:
        print('ERR %s: round-trip mismatch, nothing replaced' % tag)
        os.remove(tmp)
        return 1
    for suf in ('', 'b', 'c', 'd'):
        bak = target + '.bak_bsfix1229' + suf
        if not os.path.exists(bak):
            break
    os.replace(target, bak)
    os.replace(tmp, target)
    print('%s: %d -> %d bytes (%+d), %d path copies normalised, backup %s'
          % (tag, len(raw), len(data), len(data) - len(raw), n, os.path.basename(bak)))
    return 0


def verify():
    """The builder's own SEC must now equal what the markdown carries."""
    sys.path.insert(0, HERE)
    import _doc_wpvll_md_1229 as mod
    md = io.open(MD, 'r', encoding='utf-8').read()
    i = md.index(HEAD)
    sec = md[i:]
    if sec != mod.SEC:
        a, b = sec, mod.SEC
        k = 0
        while k < min(len(a), len(b)) and a[k] == b[k]:
            k += 1
        print('ERR builder SEC and installed section differ at char %d: md %r vs py %r'
              % (k, a[k:k + 40].encode('ascii', 'replace'), b[k:k + 40].encode('ascii', 'replace')))
        return 1
    if md.count(HEAD) != 1:
        print('ERR heading present %d times' % md.count(HEAD))
        return 1
    rest = md[i:]
    if (B * 2) in rest.replace('C:' + B * 2, ''):
        print('ERR the new section still holds a doubled backslash outside the two paths')
        return 1
    print('OK builder SEC == installed section (%d chars), heading once, no doubled path left' % len(sec))
    return 0


def main():
    dl2, tp2 = path(2)
    dl4, tp4 = path(4)
    rc = patch(MD, [dl2, tp2], [path(1)[0], path(1)[1]], [2, 1], 'SOURCES.md')
    if rc:
        return rc
    rc = patch(PY, [dl4, tp4], [dl2, tp2], [2, 1], '_doc_wpvll_md_1229.py')
    if rc:
        return rc
    return verify()


if __name__ == '__main__':
    sys.exit(main())
