# -*- coding: utf-8 -*-
"""Re-stamp const ZDLIVE from the 15-Dec-2026 evening read of the ZD tracker.

Nothing that renders moves: the page only consumes rep, ll and pers, and the tracker still
reports 26,478 reported, 22,651 Nov line-list rows and 1,427 persistent records. What did change
is the vaccinated split (10,858 + 292 became 10,940 + 295), and the src note decomposed the
24,078 digitized total with the QR-scanned components (19,107 + 1,427 = 20,534), which does not
add up. asof stays 2026-12-14 because three rendered strings date the linelist to that read.
"""
import io
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(os.path.dirname(HERE), "index.html")
DECODER = json.JSONDecoder()
ANCHOR = "const ZDLIVE = "
READ = "2026-12-15 21:52 PKT"

SRC = (
    "ZD Tracker dashboard (zd.eoc.gov.pk/dashboard), KP province filter, SNID Nov 2026 view, "
    "re-read %s (register first read 2026-12-14 21:40 PKT): 26,478 reported (IDIMS Form-2B); "
    "24,078 digitized = 22,651 Nov line-list rows + 1,427 persistent SNID Sept records, of which "
    "20,534 are QR-scanned (19,107 newly + 1,427 persistent) and 2,400 reported children are not "
    "digitized; 11,235 vaccinated in NEIR (10,940 newly + 295 persistent), 9,299 not vaccinated; "
    "3,544 refusals; aggregates only, no child rows" % READ)

NEW = {"camp": "SNID Nov 2026", "asof": "2026-12-14", "src": SRC,
       "rep": 26478, "ll": 22651, "cov": 10940, "pers": 1427, "perscov": 295, "nuc": 376}

with io.open(MASTER, encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = raw.count("\r\n")
if raw.count("\r") != crlf or raw.count("\n") != crlf:
    raise SystemExit("ERR index.html is not uniformly CRLF")
text = raw.replace("\r\n", "\n")
assert text.count(ANCHOR) == 1, "const ZDLIVE anchor count != 1"
start = text.index(ANCHOR) + len(ANCHOR)
old, end = DECODER.raw_decode(text, start)
assert text[end:end + 1] == ";", "const ZDLIVE is not terminated by ;"
assert set(old) == set(NEW), (sorted(old), sorted(NEW))
assert (old["rep"], old["ll"], old["pers"], old["nuc"]) == (26478, 22651, 1427, 376), old
assert (old["cov"], old["perscov"]) == (10858, 292), "embedded ZDLIVE is not the 14-Dec read"

# The tracker's own arithmetic, asserted on the new figures rather than quoted from the page.
assert old["ll"] + old["pers"] == NEW["ll"] + NEW["pers"] == 24078, "digitized total moved"
assert old["rep"] - old["ll"] - old["pers"] == 2400, "not-digitized residual moved"
assert NEW["cov"] + NEW["perscov"] == 11235, "vaccinated total %d" % (NEW["cov"] + NEW["perscov"])
assert NEW["ll"] == 19107 + 3544, "linelist = newly QR-scanned + refusals no longer holds"
assert 19107 + 1427 == 20534, "QR subtotal in the note does not add up"
assert "19,107 newly QR-scanned + 1,427 persistent)" not in NEW["src"]

lit = json.dumps(NEW, ensure_ascii=False, separators=(",", ":"))
assert json.loads(lit) == NEW
new = text[:start] + lit + text[end:]
assert new.count(ANCHOR) == 1
assert "11,150 vaccinated" not in new[start - 200:end + len(lit) + 200], "old vaccinated total kept"

bak = os.path.join(HERE, "_bak_index_before_zdlive_" + time.strftime("%Y%m%d_%H%M%S") + ".html")
shutil.copyfile(MASTER, bak)
if "\r" in new:
    raise SystemExit("ERR stray CR before write")
with io.open(MASTER, "w", encoding="utf-8", newline="") as f:
    f.write(new.replace("\n", "\r\n"))

check = io.open(MASTER, encoding="utf-8", newline="").read()
assert check.count("\r\n") == check.count("\n") == len(new.split("\n")) - 1
assert check.replace("\r\n", "\n") == new, "written file != patched text"
s2 = check.replace("\r\n", "\n")
i2 = s2.index(ANCHOR) + len(ANCHOR)
got, _ = DECODER.raw_decode(s2, i2)
assert got == NEW
print("ZDLIVE re-stamped: rep %d, ll %d + pers %d = %d digitized (unchanged), "
      "vaccinated %d -> %d, QR subtotal %d" % (
          NEW["rep"], NEW["ll"], NEW["pers"], NEW["ll"] + NEW["pers"],
          old["cov"] + old["perscov"], NEW["cov"] + NEW["perscov"], 20534))
print("rendered fields unchanged: rep/ll/pers ->", (NEW["rep"], NEW["ll"], NEW["pers"]))
print("size %d bytes (was %d), backup %s" % (os.path.getsize(MASTER), os.path.getsize(bak),
                                             os.path.basename(bak)))
print("No publishing performed.")
