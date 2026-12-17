"""Read-only sweep of the header row on every approved SBC tab: where does each "missed" candidate label appear?

Used before aliasing a relabelled header, so the alias cannot silently become ambiguous (schema() drops a
key with more than one match) on a tab that carries both labels.
"""
from __future__ import annotations

import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from extract_sbc import Gviz, SOURCES, discover_header, header_key, norm  # noqa: E402

out = io.open(os.path.join(HERE, "_sbc_hdrsweep_1217t.txt"), "w", encoding="utf-8")


def emit(*a):
    line = " ".join(str(x) for x in a)
    out.write(line + "\n")
    out.flush()
    print(line, flush=True)


emit("%-26s %-6s %s" % ("tab", "cols", "missed-label inventory"))
problems = []
for tab, cp, label, year, month, activity in SOURCES:
    client = Gviz(time.monotonic() + 120)
    try:
        row, headers = discover_header(client, tab)
    except Exception as exc:
        emit("%-26s FAILED  %s" % (tab, exc))
        problems.append((tab, "probe"))
        continue
    hits = []
    for i, h in enumerate(headers):
        text = norm(h)
        if not text:
            continue
        if "stillleft" in text or "stillmiss" in text or "finalstill" in text or "leftov" in text:
            hits.append("%s=%s" % (chr(65 + i) if i < 26 else "col%d" % (i + 1), str(h).strip()[:40]))
    emit("%-26s %-6d %s" % (tab, len(headers), " | ".join(hits) or "-"))
out.close()
emit("problems: %s" % problems)
