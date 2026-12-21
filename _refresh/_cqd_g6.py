# -*- coding: utf-8 -*-
"""Stage G6 (21-Dec-2026): the close-out pointer added in G5 names a tab that does not exist.
The nav button reads "Campaign overview" (data-tab="hcamp"), so the WhatsApp copy must say that."""
import _cqd_lib as L


def patch(s):
    return L.one(
        s,
        "', so these day figures no longer move \\u2014 the concluded round figures sit on Campaigns \\u2192 Overview.'",
        "', so these day figures no longer move \\u2014 the concluded round figures sit on Campaigns \\u2192 Campaign overview.'",
        'close-out pointer',
    )


if __name__ == '__main__':
    L.run('g6', patch)
