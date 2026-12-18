# -*- coding: utf-8 -*-
"""Document the 18-Dec deck-attribution round in SOURCES.md, 18-Dec-2026 21:41 PKT.

Owner instruction for this round, verbatim: "kindly check the summary sheets downloaded in
c:/downloads for zero dose reported and covered for NID DEC-2026".

Two things are written here.

1. A sentence in "Verified in the local build" was imprecise. It said "the JSZip write never
   finished". Measured on the same page, JSZip.generateAsync resolves just fine; it is pptxgenjs
   write() that never completes while the tab is hidden, because no requestAnimationFrame callback
   ever fires. The distinction matters to anyone reading the limit back later, so the paragraph now
   states what was measured rather than what was assumed, and records that slide content was
   captured by wrapping addSlide/addText - the route that found the defect in point 2.

2. The new subsection documents _src_1218c.py: five deck sites and one on-screen chart title claimed
   the covered dash came from a source that had not reported, on slides whose own ADV.src says the
   column exists and writes 0 where a district has not filed. It also records, honestly, that two
   typos in the first landing were caught by node --check rather than by any prose assert.

Scope limit, unchanged: the owner named sources to check, not a publish. This touches SOURCES.md only.
"""

import io
import sys

SRC = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\SOURCES.md"

OLD_LIMIT = (
    "The PPTX binary was not re-downloaded this\n"
    "round: the browser page sits hidden, Chrome throttles its timers, and the JSZip write never finished - an\n"
    "environment limit on the same deck path that produced files in earlier rounds, not a changed code path."
)
NEW_LIMIT = (
    "The PPTX binary was not re-downloaded this\n"
    "round. Measured on the same page: `JSZip.generateAsync` resolves, but pptxgenjs `write()` never completes\n"
    "while `document.visibilityState` is `hidden` - no `requestAnimationFrame` callback fires at all - so nothing\n"
    "lands in Downloads. That is an environment limit on the same deck path that produced files in earlier\n"
    "rounds, not a changed code path. Slide *content* was captured instead, by wrapping `PptxGenJS.prototype.addSlide`\n"
    "and each slide's `addText`/`addTable`, which is the route that found the contradiction below."
)

HELD = "### Held, not published"
NEW_SECTION = """### The deck contradicted its own source line, and was patched (18-Dec, after the payload install)

Capturing the deck's text rather than its binary showed the register deck still attributing the covered dash to a
source that had not reported: "covered not yet reported" on the province KPI caption, the province scope line, the
province "Total:" line and the Recorded & Covered chart title, "no covered figure yet" on the How to read Covered
card and the division/district footnote. Several of those sit on the same slide as ADV.src, which says the column
does exist and writes 0 wherever a district has not filed - so the deck argued with itself about the very round this
task was set for.

`_src_1218c.py` (11 anchors, `--apply`, then `--repair` for the two typos it shipped with) fixes the attribution
without installing the withheld column anywhere:

- Summary-sourced rounds (`ADV.sm`) now read "covered not installed as a round figure". A round whose source truly
  has no covered column keeps the old wording, so nothing is overstated in the other direction.
- The Recorded & Covered chart title spans a whole selection, so it names no cause at all: "no covered figure
  installed for this round" / "... in this selection".
- The How to read Covered card for the round NDZD actually holds quotes the filed column through a new
  `zdHold(camp)` -> `decZdSum()` helper, so the figures are read at run time under the page's own geography filter
  instead of being typed into the deck: "files 283 covered on 30 of 1,402 UCs but writes 0 where a district has not
  filed, so it is not installed as a round figure: a dash here is not a measured nil." Nothing on any slide divides
  by it, ranks districts on it, or prints a per-district covered figure. Division and district slides stop lying and
  print nothing more.
- The all-rounds deck's typed "for SNID Nov 2026" became a derived list of the 2026 rounds in scope that carry no
  installed covered figure.

Verified in the reloaded local page: `zdHold('NID Dec 2026')` returns cov 283 / covUc 30 / n 1,402 / covD 2 /
dists 37 and `zdHold('SNID Nov 2026')` returns null. The campaign deck rebuilt to 48 slides in which "covered not
yet reported" and "no covered figure yet" occur zero times, "covered not installed as a round figure" 47 times, and
the derived 283 / 30 / 1,402 sentence once. The all-rounds deck rebuilt to 50 slides with zero stale claims; its own
2026 line takes the covered branch (36,085 recorded, 69.5% covered), so its new fallback is proved present in the
bytes and syntactically live rather than printed. Both moved `<script>` blocks pass `node --check` through the
Qoder Electron binary - that gate, not a prose assert, is what caught a dropped `)` in the card ternary and a
dropped `'` in the province total line, both recorded in the script's `REPAIRS`.

"""

EDITS = [
    ("jszip sentence", OLD_LIMIT, NEW_LIMIT),
    ("deck-attribution subsection", HELD, NEW_SECTION + HELD),
]


def main():
    apply = '--apply' in sys.argv
    s = io.open(SRC, encoding='utf-8', newline='').read()
    assert '\r' not in s, 'SOURCES.md gained a carriage return'
    n0 = len(s)
    assert 'zdHold' not in s, 'this subsection is already installed'
    for label, old, new in EDITS:
        assert s.count(old) == 1, '%s: anchor found %d times' % (label, s.count(old))
    for label, old, new in EDITS:
        s = s.replace(old, new, 1)
    assert s.count('### Held, not published') == 1
    assert s.count('zdHold') == 3 and '\r' not in s
    print('anchors %d/%d in SOURCES.md (%d -> %d chars)' % (len(EDITS), len(EDITS), n0, len(s)))
    if not apply:
        print('dry run - nothing written.  re-run with --apply')
        return 0
    io.open(SRC, 'w', encoding='utf-8', newline='').write(s)
    back = io.open(SRC, encoding='utf-8', newline='').read()
    assert back == s, 'the bytes written are not the bytes proved'
    assert back.count('zdHold') == 3 and '\r' not in back
    print('SOURCES.md documents the deck-attribution round; sources.json needed no new dataset, so it stays put')
    return 0


if __name__ == '__main__':
    sys.exit(main())
