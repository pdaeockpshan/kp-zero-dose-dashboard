"""Read-only probe of the renamed U column on NID Dec 26: is it the same leftover series as the published "Final Still missed"?

Only aggregate figures are printed (counts, sums, and the handful of rows where the old value and the
current cell disagree), so no free-text or person field is written anywhere.
"""
from __future__ import annotations

import io
import os
import re
import time
from collections import Counter
from decimal import Decimal, InvalidOperation

HERE = os.path.dirname(os.path.abspath(__file__))
import sys  # noqa: E402

sys.path.insert(0, HERE)
from extract_sbc import Gviz, MAX_ROWS, values  # noqa: E402

TAB = "NID Dec 26"
# Projection: 0=_campaign A, 1=d B, 2=t C, 3=u D, 4=c F, 5=target O, 6=status R, 7=covered S, 8=U, 9=na V, 10=ref W, 11=postmissed AK
COLS = ("B", "C", "D", "F", "O", "R", "S", "U", "V", "W", "AK")
NAMES = ("d", "t", "u", "c", "target", "status", "covered", "u_raw", "na", "ref", "postmissed")
out = io.open(os.path.join(HERE, "_sbc_u_probe_1217t.txt"), "w", encoding="utf-8")


def emit(*a):
    line = " ".join(str(x) for x in a)
    out.write(line + "\n")
    out.flush()
    print(line, flush=True)


def num(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    text = str(v).strip()
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.0+)?", text):
        return None
    try:
        return int(Decimal(text.replace(",", "")))
    except (InvalidOperation, ValueError, OverflowError):
        return None


client = Gviz(time.monotonic() + 300)
table = client.request(TAB, "A1:%s%d" % (COLS[-1], MAX_ROWS), COLS, MAX_ROWS + 1)
ids = [c.get("id") for c in table["cols"]]
emit("returned column ids: %s (expected %s)" % (ids, list(COLS)))
by_ordinal = {}
rows = []
for i, item in enumerate(table["rows"][1:], start=2):
    vals = values(item)
    if len(vals) != len(COLS):
        continue
    r = dict(zip(NAMES, vals))
    if not any(r[k] not in (None, "") for k in ("d", "t", "u", "c")):
        continue
    rows.append((i, r))
    by_ordinal[i] = r
emit("data rows with geography: %d" % len(rows))
nums = [(i, num(r["u_raw"])) for i, r in rows]
got = [(i, v) for i, v in nums if v is not None]
emit("U numeric cells: %d of %d | sum %s" % (len(got), len(rows), sum(v for _, v in got)))
emit("U non-numeric cells: %d, value types %s" % (
    sum(1 for _, v in nums if v is None),
    dict(Counter(type(by_ordinal[i]["u_raw"]).__name__ for i, v in nums if v is None))))
emit("U is zero on %d rows" % sum(1 for _, v in got if v == 0))

# Does U behave like a leftover: target - covered - na - ref?
match = other = skipped = 0
for i, r in rows:
    u = num(r["u_raw"])
    t, cv, na, rf = num(r["target"]), num(r["covered"]), num(r["na"]), num(r["ref"])
    if u is None or t is None:
        skipped += 1
        continue
    if cv is None and na is None and rf is None:
        match += u == t
        other += u != t
        continue
    calc = t - (cv or 0) - (na or 0) - (rf or 0)
    match += u == calc
    other += u != calc
emit("U equals (target - covered - NA - Ref) or target when no outcome: %d rows match, %d do not, %d skipped" % (match, other, skipped))
out.close()
