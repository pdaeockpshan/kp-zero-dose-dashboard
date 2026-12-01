"""Bring the WPV provenance captions in line with the Karak case (8th confirmed WPV1 of 2026).

The register (WPV/WPVH/KSOC/AMETA) now runs to an 08-Nov-2026 onset, but the static
provenance strings still say "WPV line list to 06-Nov-2026", and two narrative captions
name the third Khyber case (Mastak, 16-Oct) as the newest addition. The Karak case
(S.G.Khel, onset 08-Nov-2026) was EOC-confirmed 01-Dec-2026 - it is beyond the 06-Nov
line-list cut - so:
  * append "(EOC-confirmed to 01-Dec-2026)" to every "WPV line list to 06-Nov-2026" string
  * rewrite the hsurv hub caption to lead with the register and name both latest cases
  * rewrite the AFP register caption to cite the Karak EOC confirmation

Idempotent: the global append is skipped once the suffix is present, and each narrative
rewrite is skipped once its replacement text is already in the file. CRLF preserved.

Run from the repo root: python _refresh/patch_wpv_karak_captions.py
"""
import os

P = 'index.html'
s = open(P, encoding='utf-8', newline='').read()
before = len(s)

PLAIN = 'WPV line list to 06-Nov-2026'
SUFFIXED = 'WPV line list to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026)'


def sub_or_skip(text, old, new, marker):
    """Replace old->new once, unless marker (a distinct slice of new) is already present."""
    if marker in text:
        return text
    assert text.count(old) == 1, 'expected 1 got %d for %r' % (text.count(old), old[:70])
    return text.replace(old, new, 1)


# 1. Global append: every "WPV line list to 06-Nov-2026" gains the EOC-confirmed date.
#    One pass over the original text, so the inserted suffix is never re-matched.
assert s.count(PLAIN) == 6, 'expected 6 WPV line-list provenance strings, got %d' % s.count(PLAIN)
if '(EOC-confirmed to 01-Dec-2026)' not in s:
    s = s.replace(PLAIN, SUFFIXED)
assert s.count(SUFFIXED) == 6, 'expected 6 suffixed strings, got %d' % s.count(SUFFIXED)

# 2. AFP register caption (Confirmed polio cases table).
OLD_AFP = ('<div class="cap">From the EOC portal line lists of WPV and cVDPV cases, '
           'WPV line list to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026). "Zero-dose" = '
           'the same child (EPID) is on the ZD AFP list. The third Khyber case '
           '(onset 16-Oct-2026) has no OPV-dose entry on that export, so it is carried '
           'as not zero-dose until the doses are confirmed.</div>')
NEW_AFP = ('<div class="cap">From the EOC portal WPV and cVDPV line lists: WPV line list '
           'to 06-Nov-2026 (EOC-confirmed to 01-Dec-2026), plus the Karak case (onset '
           '08-Nov-2026). "Zero-dose" = the same child (EPID) is on the ZD AFP list. '
           'The third Khyber case (onset 16-Oct-2026) has no OPV-dose entry on that '
           'export, so it is carried as not zero-dose until the doses are confirmed.</div>')
s = sub_or_skip(s, OLD_AFP, NEW_AFP, 'plus the Karak case (onset 08-Nov-2026)')

# 3. Surveillance hub caption - lead with the register, name the two latest cases.
OLD_HUB = ('<p class="cap" style="margin:4px 0 0;color:#047857"><b>WPV line list to '
           '06-Nov-2026 (EOC-confirmed to 01-Dec-2026):</b> the third Khyber case (Mastak '
           'UC, Bara, onset 16-Oct-2026) is now on the EOC line list and is counted in '
           'the cards, the onset trend and the district chart below.</p>')
NEW_HUB = ('<p class="cap" style="margin:4px 0 0;color:#047857"><b>WPV register to '
           '08-Nov-2026 (EOC-confirmed to 01-Dec-2026):</b> the latest case is Karak '
           '(S.G.Khel, Takht-e-Nasrati, onset 08-Nov-2026, zero-dose); the third Khyber '
           'case (Mastak UC, Bara, onset 16-Oct-2026) is also on the line list. Both are '
           'counted in the cards, the onset trend and the district chart below.</p>')
s = sub_or_skip(s, OLD_HUB, NEW_HUB, 'the latest case is Karak ')

assert s.count('\n') == s.count('\r\n'), 'line endings are not uniformly CRLF'

tmp = P + '.tmp'
with open(tmp, 'w', encoding='utf-8', newline='') as f:
    f.write(s)
os.replace(tmp, P)
print('patched %s: %d -> %d bytes (+%d)' % (P, before, len(s), len(s) - before))
