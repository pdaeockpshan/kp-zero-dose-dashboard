"""Prove the evening round reached all four variants, byte for byte.

push_master.py writes the working copy only, so this is the check that the sync was
real: every payload const the evening touched must extract to the same length and the
same md5 in all four files, the CRLF line endings must stay pure (no doubled CR from a
whole-file rewrite), and the stale strings the evening corrected must be gone.

    python _refresh/_verify_sync_1215.py
"""
import hashlib
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILES = ["index.html", "preview.html", "public/index.html",
         "Zero_Dose_Digitization_Dashboard.html"]

# Spaced anchors are plain consts; the module-scoped ones are written unquoted/unspaced.
NAMES = ["REFC", "UCREG", "CTRAN", "CDLIVE", "TRIG", "ZDLIVE", "ICMDD", "NOCD", "CQ",
         "NDCOV", "SBC"]

STALE = [
    "team monitoring 3,286",       # replaced by the teams-monitored column heading
    "transit sites 2,461",         # replaced by transit sites visited
    "21:05",                       # the trigger read is stamped by file mtime, 20:48
]

LIVE = [
    "Read 15-Dec-2026 (evening, 20:48 PKT)",
    "20,534 are QR-scanned",
    "teams monitored 3,286",
    "transit sites visited 2,461",
]


def find_object(raw, name):
    i = raw.find("const %s={" % name)
    if i < 0:
        i = raw.find("const %s = " % name)
    if i < 0:
        return None
    j = raw.find("{", i)
    depth = 0
    k = j
    instr = False
    esc = False
    quote = ""
    while k < len(raw):
        c = raw[k]
        if instr:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == quote:
                instr = False
        elif c in "\"'":
            instr = True
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return raw[j:k + 1]
        k += 1
    raise SystemExit("ERR %s: unbalanced object for %s" % (name, "unterminated"))


def main():
    digests = {}
    for f in FILES:
        p = os.path.join(REPO, f.replace("/", os.sep))
        if not os.path.exists(p):
            raise SystemExit("ERR missing variant %s" % f)
        raw = io.open(p, encoding="utf-8", newline="").read()
        crlf = raw.count("\r\n")
        lone_cr = raw.count("\r") - crlf
        lone_lf = raw.count("\n") - crlf
        if lone_cr or lone_lf:
            raise SystemExit("ERR %s is not pure CRLF: lone CR %d lone LF %d"
                             % (f, lone_cr, lone_lf))
        m = re.search(r"Updated \d\d-\w\w\w-\d{4} \d\d:\d\d", raw)
        if not m:
            raise SystemExit("ERR %s has no Updated stamp" % f)
        print("%-40s %11d bytes  %6d CRLF  stamp %s" % (f, os.path.getsize(p), crlf, m.group(0)))
        got = {}
        for name in NAMES:
            blob = find_object(raw, name)
            if blob is None:
                raise SystemExit("ERR %s: const %s not found" % (f, name))
            got[name] = (len(blob), hashlib.md5(blob.encode("utf-8")).hexdigest()[:12])
        digests[f] = got

    base = FILES[0]
    for f in FILES[1:]:
        for name in NAMES:
            if digests[f][name] != digests[base][name]:
                raise SystemExit("ERR %s differs from %s on %s: %r vs %r"
                                 % (f, base, name, digests[base][name], digests[f][name]))
    print("OK all %d payload consts identical across the 4 variants" % len(NAMES))
    for name in NAMES:
        print("   %-8s %9d chars  %s" % ((name,) + digests[base][name]))

    for f in FILES:
        raw = io.open(os.path.join(REPO, f.replace("/", os.sep)), encoding="utf-8", newline="").read()
        for s in STALE:
            if s in raw:
                raise SystemExit("ERR %s still carries the corrected string %r" % (f, s))
        for s in LIVE:
            if raw.count(s) < 1:
                raise SystemExit("ERR %s is missing %r" % (f, s))
    print("OK stale strings gone and corrected strings present in all 4 variants")

    # The internal build keeps its own VCH/AFP/WPV payloads, so only equality of the
    # consts above is claimed; the public pages must be byte-identical to the master.
    for f in ["preview.html", "public/index.html"]:
        a = io.open(os.path.join(REPO, "index.html"), "rb").read()
        b = io.open(os.path.join(REPO, f), "rb").read()
        if a != b:
            raise SystemExit("ERR %s is not a byte clone of index.html" % f)
    print("OK preview.html and public/index.html are byte clones of the master")


if __name__ == "__main__":
    sys.exit(main())
