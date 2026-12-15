# -*- coding: utf-8 -*-
"""Correct the read stamp inside const TRIG's note (master index.html).

The evening trigger read was captured to _trig_rollup_1215e.json at 20:48 and snapshotted at
20:55, but the note generator was handed '21:05', so the page published a read time later than
the capture - it made the cut look fresher than it is. Nothing else moved: the guard below
re-derives the whole payload from out/trig.json and refuses unless the ONLY difference from the
embedded literal is that stamp.
"""
import io
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, "index.html")
DECODER = json.JSONDecoder()
ANCHOR = "const TRIG = "
OLD_STAMP = "Read 15-Dec-2026 (evening, 21:05 PKT)"
NEW_STAMP = "Read 15-Dec-2026 (evening, 20:48 PKT)"


def read_crlf(path):
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    crlf = text.count("\r\n")
    if text.count("\r") != crlf or text.count("\n") != crlf:
        raise SystemExit("ERR %s is not uniformly CRLF" % path)
    return text.replace("\r\n", "\n")


def write_crlf(path, text):
    if "\r" in text:
        raise SystemExit("ERR stray CR in %s" % path)
    blob = text.replace("\n", "\r\n")
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(blob)
    return blob


payload = json.loads(io.open(os.path.join(HERE, "out", "trig.json"), encoding="utf-8").read())
snap = json.loads(io.open(os.path.join(HERE, "cache", "trig_2026-12-15_2048.json"),
                          encoding="utf-8").read())
assert NEW_STAMP in payload["note"], "out/trig.json does not carry the corrected stamp"
assert payload["note"] == snap["note"], "payload note != cache note"
assert payload["asof"] == "2026-12-15" and payload["day"] == 1
assert [t["id"] for t in payload["t"]] == ["mpqa", "icm", "admin"]
assert {t["id"]: t["tot"] for t in payload["t"]} == {
    "mpqa": [48, 7, 55, 55], "icm": [319, 105, 378, 293], "admin": [122, 44, 166, 0]}

text = read_crlf(MASTER)
assert text.count(ANCHOR) == 1, "const TRIG anchor count != 1"
start = text.index(ANCHOR) + len(ANCHOR)
while text[start].isspace():
    start += 1
old, end = DECODER.raw_decode(text, start)
assert text[end:end + 1] == ";", "const TRIG is not terminated by ;"
assert OLD_STAMP in old["note"], "embedded TRIG is not the 21:05 first-cut - nothing to correct"
assert text.count(OLD_STAMP) == 1, "the 21:05 stamp appears outside the TRIG note"

stripped = json.loads(json.dumps(old, ensure_ascii=False))
stripped["note"] = stripped["note"].replace(OLD_STAMP, NEW_STAMP)
assert stripped == payload, "beyond the stamp the payload moved - use _patch_trig_1215e.py"

lit = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
assert json.loads(lit) == payload
new = text[:start] + lit + text[end:]
assert new.count(ANCHOR) == 1 and new.count(OLD_STAMP) == 0 and new.count(NEW_STAMP) == 1
assert len(new) == len(text) - (end - start) + len(lit)

bak = os.path.join(HERE, "_bak_index.html_before_trigstamp_" +
                   time.strftime("%Y%m%d_%H%M%S") + ".html")
shutil.copyfile(MASTER, bak)
write_crlf(MASTER, new)

check = read_crlf(MASTER)
assert check == new, "written file != patched text"
s2 = check.index(ANCHOR) + len(ANCHOR)
while check[s2].isspace():
    s2 += 1
got, _ = DECODER.raw_decode(check, s2)
assert got == payload, "embedded TRIG does not round-trip to the payload"
print("OK stamp corrected %s -> %s" % (OLD_STAMP[-12:-1], NEW_STAMP[-12:-1]))
print("tables unchanged:", {t["id"]: t["tot"] for t in got["t"]})
print("size %d bytes (was %d), backup %s" % (os.path.getsize(MASTER), os.path.getsize(bak),
                                             os.path.basename(bak)))
print("No publishing performed.")
