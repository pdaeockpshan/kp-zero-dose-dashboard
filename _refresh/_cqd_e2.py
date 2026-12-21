# -*- coding: utf-8 -*-
r"""Stage E2 - the status row lost its '+' when the literal became a concatenation.

The stage E replacement split one JS string into two expressions across a newline and forgot the
operator, so block 01 fails to parse. Nothing else in the file changes.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cqd_lib import run  # noqa: E402

NL = chr(13) + chr(10)


def main(s):
    old = NL + "     'team / fixed / supervisor forms '"
    new = NL + "     +'team / fixed / supervisor forms '"
    n = s.count(old)
    assert n == 1, 'stage E2: anchor found %d times' % n
    print('[e2] 1 edit applied')
    return s.replace(old, new)


if __name__ == '__main__':
    run('e2-status-plus', main)
