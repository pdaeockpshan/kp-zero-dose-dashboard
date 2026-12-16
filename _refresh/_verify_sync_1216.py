"""Prove the 16-Dec transit + trigger round reached all four variants, byte for byte.

Sibling of `_verify_sync_1215.py`, kept separate because that file's LIVE/STALE probes describe the
15-Dec evening round and this round supersedes two of them. Same three claims, each measured rather than
assumed: every payload const the round touched extracts to the same length and md5 in all four files, CRLF
stays pure, the strings the trigger labelling patch replaced survive nowhere while the new ones are present,
and `preview.html` / `public/index.html` are byte clones of the master.

    python _refresh/_verify_sync_1216.py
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

NAMES = ["REFC", "UCREG", "CTRAN", "CDLIVE", "TRIG", "ZDLIVE", "ICMDD", "NOCD", "CQ",
         "NDCOV", "SBC"]

# Superseded by the 16-Dec TRIG read and the pendency relabelling. Each of these existed in the
# pre-round file, so their absence is evidence rather than a typo in the probe.
STALE = [
    "Read 15-Dec-2026 (evening, 20:48 PKT)",     # the TRIG note is now the 05:13 read
    "Days 2, 3 and 4 returned no UC rows",       # scopeNote: Days 2, 3, 4 and 5
    "[319,105,378,293]",                         # ICM tot, replaced by 321/109/380/324
    "[122,44,166,0]",                            # admin tot, replaced by 120/45/165/0
    '<span class="tbPill"><i></i>Current</span>',  # pills now read Answered / Open / Not tracked
    "no feedback logged",                        # invented pendency for a trigger with no feedback field
    "read:'2026-12-15'",                         # CTRAN is the 16-Dec sheet read
]

LIVE = [
    "Read 16-Dec-2026 (early morning, 05:13 PKT)",
    "const TRIGFB={mpqa:1,icm:1}",
    "hasFb=!!TRIGFB[t.id]",
    "all MPQA trigger feedbacks filed",
    "the portal keeps no feedback field for this trigger",
    "read:'2026-12-16'",
]

# Wording the relabelling must not have damaged.
KEEP = [
    "sit below the 90% microplan benchmark",
    "pendency by district",           # still correct for ICM, the one table with feedback still arriving
    "Teams Monitored",
]

EXPECT_COUNT = {"const TRIGFB={mpqa:1,icm:1}": 1, "hasFb=!!TRIGFB[t.id]": 2}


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
    stamps = {}
    for f in FILES:
        p = os.path.join(REPO, f.replace("/", os.sep))
        if not os.path.exists(p):
            raise SystemExit("ERR missing variant %s" % f)
        raw = io.open(p, encoding="utf-8", newline="").read()
        crlf = raw.count("\r\n")
        lone_cr = raw.count("\r") - crlf
        lone_lf = raw.count("\n") - crlf
        if lone_cr or lone_lf:
            raise SystemExit("ERR %s is not pure CRLF: lone CR %d lone LF %d" % (f, lone_cr, lone_lf))
        m = re.search(r"Updated \d\d-\w\w\w-\d{4} \d\d:\d\d", raw)
        if not m:
            raise SystemExit("ERR %s has no Updated stamp" % f)
        stamps[f] = m.group(0)
        print("%-40s %11d bytes  %6d CRLF  stamp %s" % (f, os.path.getsize(p), crlf, m.group(0)))
        got = {}
        for name in NAMES:
            blob = find_object(raw, name)
            if blob is None:
                raise SystemExit("ERR %s: const %s not found" % (f, name))
            got[name] = (len(blob), hashlib.md5(blob.encode("utf-8")).hexdigest()[:12])
        for s, n in EXPECT_COUNT.items():
            if raw.count(s) != n:
                raise SystemExit("ERR %s: %r occurs %d times, expected %d" % (f, s, raw.count(s), n))
        digests[f] = got

    if len(set(stamps.values())) != 1:
        raise SystemExit("ERR the four variants are stamped differently: %r" % stamps)
    base = FILES[0]
    for f in FILES[1:]:
        for name in NAMES:
            if digests[f][name] != digests[base][name]:
                raise SystemExit("ERR %s differs from %s on %s: %r vs %r"
                                 % (f, base, name, digests[base][name], digests[f][name]))
    print("OK one stamp (%s) and all %d payload consts identical across the 4 variants"
          % (stamps[base], len(NAMES)))
    for name in NAMES:
        print("   %-8s %9d chars  %s" % ((name,) + digests[base][name]))

    for f in FILES:
        raw = io.open(os.path.join(REPO, f.replace("/", os.sep)), encoding="utf-8", newline="").read()
        for s in STALE:
            if s in raw:
                raise SystemExit("ERR %s still carries the superseded string %r" % (f, s))
        for s in LIVE:
            if raw.count(s) < 1:
                raise SystemExit("ERR %s is missing %r" % (f, s))
        for s in KEEP:
            if s not in raw:
                raise SystemExit("ERR %s lost wording the relabelling had to preserve: %r" % (f, s))
    print("OK superseded trigger/transit strings gone, new ones present, preserved wording intact")

    for f in ["preview.html", "public/index.html"]:
        a = io.open(os.path.join(REPO, "index.html"), "rb").read()
        b = io.open(os.path.join(REPO, f), "rb").read()
        if a != b:
            raise SystemExit("ERR %s is not a byte clone of index.html" % f)
    print("OK preview.html and public/index.html are byte clones of the master")

    # The trigger table arithmetic, re-derived from the embedded const rather than from the patch log.
    raw = io.open(os.path.join(REPO, "index.html"), encoding="utf-8", newline="").read()
    trig = find_object(raw, "TRIG")
    import json
    try:
        payload = json.loads(trig)
    except ValueError:
        raise SystemExit("ERR const TRIG is not JSON-parseable: %r" % trig[:60])
    tot = {t["id"]: t["tot"] for t in payload["t"]}
    assert payload["asof"] == "2026-12-16" and payload["day"] == 1, payload["asof"]
    assert tot == {"mpqa": [48, 7, 55, 55], "icm": [321, 109, 380, 324], "admin": [120, 45, 165, 0]}, tot
    assert sum(len(t["d"]) for t in payload["t"]) == 77, sum(len(t["d"]) for t in payload["t"])
    for t in payload["t"]:
        assert [sum(v[i] for v in t["d"].values()) for i in range(4)] == t["tot"], t["id"]
        for values in t["d"].values():
            a, b, d, fb = values
            assert fb <= d <= a + b and max(a, b) <= d, (t["id"], values)
    print("OK const TRIG 16-Dec: 77 district rows, MPQA 55/55 answered, ICM 56 pending, admin 165 untracked")


if __name__ == "__main__":
    sys.exit(main())
