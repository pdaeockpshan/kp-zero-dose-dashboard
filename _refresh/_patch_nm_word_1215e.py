# -*- coding: utf-8 -*-
"""Rename three figures in the 15-Dec evening monitoring notes to the portal's own column headings.

The 21:15-21:16 read wrote "team monitoring 3,286 forms", "fixed sites 4,410" and "transit sites
2,461". Those three numbers are the totals of the portal columns "# Teams Monitored",
"# Fixed Sites Monitored" and "# Sites Visited" - none of them counts forms, and only the last
counts visits. The phrase is written twice, into NOCD.camps['NID Dec 26'].src and
CQ.meta['DEC-26-1'].src.nm, both from one template in _patch_icm_1215e.py, so both move together.
No figure, key or rendered string changes; both consts are re-parsed after the swap.
"""
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(os.path.dirname(HERE), "index.html")
DECODER = json.JSONDecoder()

SWAPS = [
    ("team monitoring 3,286 forms in 36 districts", "teams monitored 3,286 in 36 districts"),
    ("fixed sites 4,410 in 37 districts", "fixed sites monitored 4,410 in 37 districts"),
    ("transit sites 2,461 in 35 districts", "transit sites visited 2,461 in 35 districts"),
]
HOSTS = ("NOCD", "CQ")


def parse(text, name):
    anchor = "const %s = " % name
    assert text.count(anchor) == 1, anchor + " anchor count != 1"
    at = text.index(anchor) + len(anchor)
    payload, end = DECODER.raw_decode(text, at)
    assert text[end:end + 1] == ";", anchor + " is not terminated by ;"
    return payload


with open(MASTER, encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = raw.count("\r\n")
if raw.count("\r") != crlf or raw.count("\n") != crlf:
    raise SystemExit("ERR index.html is not uniformly CRLF")
text = raw.replace("\r\n", "\n")
old_nocd = json.dumps(parse(text, "NOCD"), ensure_ascii=False)
old_cq = json.dumps(parse(text, "CQ"), ensure_ascii=False)
before = len(text)

for old, new in SWAPS:
    n = text.count(old)
    if n != 2:
        raise SystemExit("ERR %r occurs %d times, expected 2 (NOCD + CQ)" % (old, n))
    if new in text:
        raise SystemExit("ERR already applied: %r" % new)
    text = text.replace(old, new)

assert len(text) == before + 2 * sum(len(n) - len(o) for o, n in SWAPS)
for name, old_blob in (("NOCD", old_nocd), ("CQ", old_cq)):
    blob = json.dumps(parse(text, name), ensure_ascii=False)
    back = blob
    for old, new in SWAPS:
        assert old not in blob and new in blob, (name, old)
        if back.count(new) != 1:
            raise SystemExit("ERR %s: %r occurs %d times" % (name, new, back.count(new)))
        back = back.replace(new, old)
    assert back == old_blob, name + ": something beyond the three phrases moved"
    assert sorted(json.loads(blob)) == sorted(json.loads(old_blob))

bak = os.path.join(HERE, "_bak_index_before_nmwords_" + time.strftime("%Y%m%d_%H%M%S") + ".html")
shutil.copyfile(MASTER, bak)
if "\r" in text:
    raise SystemExit("ERR stray CR before write")
with open(MASTER, "w", encoding="utf-8", newline="") as f:
    f.write(text.replace("\n", "\r\n"))

check = open(MASTER, encoding="utf-8", newline="").read()
assert check.replace("\r\n", "\n") == text, "written file != patched text"
assert check.count("\r\n") == check.count("\n") == len(text.split("\n")) - 1
assert sorted(parse(check.replace("\r\n", "\n"), "NOCD")["camps"]["NID Dec 26"]) == ["asof", "fx", "sp", "src", "tr", "tv"]
assert parse(check.replace("\r\n", "\n"), "CQ")["meta"]["DEC-26-1"]["src"]["nm"].startswith(
    "EOC portal ICM monitoring tables, read 15-Dec-2026 21:15")

print("NOCD + CQ notes now read: %s" % "; ".join(n for _, n in SWAPS))
print("size %d bytes (was %d), backup %s" % (os.path.getsize(MASTER), os.path.getsize(bak),
                                             os.path.basename(bak)))
print("No publishing performed.")
