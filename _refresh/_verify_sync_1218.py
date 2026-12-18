# -*- coding: utf-8 -*-
"""Prove the 18-Dec transit round reached all four variants, then gate each build.

The round is structural as well as a payload swap - the #cdTranFix slot, its scoped consumer and the
re-keyed CTRAN register were hand-patched into the master - so the claims are:
  1. one PKT stamp across the four, pure CRLF, and preview.html / public/index.html byte-clones of it;
  2. every payload const digests identically in all four files;
  3. the fix slot, the consumer helpers and both disclosure headings exist in all four at their
     expected counts, and the closing sentence still ends on a single terminator;
  4. the register is the 18-Dec read: the fix/rest lines the extractor wrote, 560 spot rows, the
     day arrays index-aligned (no interior compaction), and Karak reading 423 rather than 387;
  5. every inline <script> block of every variant passes node --check.

    python _refresh/_verify_sync_1218.py
"""
import ast
import glob
import hashlib
import io
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILES = ["index.html", "preview.html", "public/index.html",
         "Zero_Dose_Digitization_Dashboard.html"]
NAMES = ["REFC", "UCREG", "CTRAN", "CDLIVE", "TRIG", "ZDLIVE", "ICMDD", "NOCD", "CQ",
         "NDCOV", "SBC", "CDMIND"]

LIVE = [
    ("id=\"cdTranFix\"", 1),
    ("const keep=x=>sp.some", 1),
    ("const dot=x=>/[.\\u2026]$/.test(x)?x:x+'.';", 1),
    ("'<b>Re-keyed against the spot names.</b> '", 1),
    ("'<b>Restated at source.</b> '", 1),
    ("adding to it.'", 1),
    ("adding to it..", 0),
    ("const CTRAN={read:'2026-12-18'", 1),
]
# A 17-Dec marker that must not survive the restatement.
STALE = ["const CTRAN={read:'2026-12-17'"]


def find_object(raw, name):
    i = raw.find("const %s={" % name)
    if i < 0:
        i = raw.find("const %s = " % name)
    if i < 0:
        raise SystemExit("ERR const %s not found" % name)
    j = raw.find("{", i)
    depth = 0
    k = j
    instr = False
    esc = False
    quote = ''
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
    raise SystemExit("ERR %s: unbalanced object" % name)


def rows(blob, name):
    """The CTRAN literal has unquoted keys and JS `null` day cells, so json.loads cannot read it. The
    two arrays are cut out by bracket counting (a long row wraps over several lines, so a line-based
    parse loses its day array) and then read as one Python literal once nulls are renamed."""
    i = blob.find("%s:[" % name)
    if i < 0:
        raise SystemExit("ERR CTRAN has no %s:[ array" % name)
    j = blob.find("[", i)
    depth = 0
    k = j
    instr = False
    esc = False
    quote = ''
    while k < len(blob):
        c = blob[k]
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
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return ast.literal_eval(re.sub(r'\bnull\b', 'None', blob[j:k + 1]))
        k += 1
    raise SystemExit("ERR CTRAN.%s is unbalanced" % name)


def node_bin():
    for pat in [r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\*\Qoder.exe']:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[0]
    raise SystemExit("ERR no Qoder.exe found for node --check")


def main():
    NODE = node_bin()
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    digests = {}
    stamps = {}
    master = None
    for f in FILES:
        p = os.path.join(REPO, f.replace("/", os.sep))
        if not os.path.exists(p):
            raise SystemExit("ERR missing variant %s" % f)
        raw = io.open(p, encoding='utf-8', newline='').read()
        if f == 'index.html':
            master = raw
        crlf = raw.count("\r\n")
        lone_cr = raw.count("\r") - crlf
        lone_lf = raw.count("\n") - crlf
        if lone_cr or lone_lf:
            raise SystemExit("ERR %s is not pure CRLF: lone CR %d lone LF %d" % (f, lone_cr, lone_lf))
        m = re.search(r"Updated \d\d-\w\w\w-\d{4} \d\d:\d\d", raw)
        if not m:
            raise SystemExit("ERR %s has no Updated stamp" % f)
        stamps[f] = m.group(0)
        for s, n in LIVE:
            got = raw.count(s)
            if got != n:
                raise SystemExit("ERR %s: %r occurs %d times, expected %d" % (f, s, got, n))
        for s in STALE:
            if s in raw:
                raise SystemExit("ERR %s still carries the held 17-Dec register %r" % (f, s))
        got = {}
        for name in NAMES:
            blob = find_object(raw, name)
            got[name] = (len(blob), hashlib.md5(blob.encode('utf-8')).hexdigest()[:12])
        blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', raw, re.S)
        bad = 0
        for i, b in enumerate(blocks, 1):
            q = os.path.join(HERE, 'out', '_vb_%s_%d.js' % (re.sub(r'\W+', '_', f), i))
            io.open(q, 'w', encoding='utf-8', newline='\n').write(b)
            r = subprocess.run([NODE, '--check', q], env=env, capture_output=True, text=True)
            if r.returncode:
                bad += 1
                print('  BLOCK %d FAILED in %s\n%s' % (i, f, (r.stderr or '')[:900]))
            os.remove(q)
        if bad:
            raise SystemExit("ERR %s has %d syntactically bad inline blocks" % (f, bad))
        print("%-42s %11d bytes %6d CRLF %2d blocks ok  stamp %s"
              % (f, os.path.getsize(p), crlf, len(blocks), m.group(0)))
        digests[f] = got

    if len(set(stamps.values())) != 1:
        raise SystemExit("ERR the four variants are stamped differently: %r" % stamps)
    base = FILES[0]
    for f in FILES[1:]:
        for name in NAMES:
            if digests[f][name] != digests[base][name]:
                raise SystemExit("ERR %s differs from %s on %s: %r vs %r"
                                 % (f, base, name, digests[base][name], digests[f][name]))
    print("OK one stamp (%s), fix slot + consumer in all 4, %d payload consts identical"
          % (stamps[base], len(NAMES)))
    for name in NAMES:
        print("   %-8s %10d chars  %s" % ((name,) + digests[base][name]))

    for f in ["preview.html", "public/index.html"]:
        b = io.open(os.path.join(REPO, f), 'rb').read()
        if io.open(os.path.join(REPO, 'index.html'), 'rb').read() != b:
            raise SystemExit("ERR %s is not a byte clone of index.html" % f)
    print("OK preview.html and public/index.html are byte clones of the master")

    blob = find_object(master, 'CTRAN')
    reg = [r for r in rows(blob, 'reg') if isinstance(r[0], str)]
    spots = [r for r in rows(blob, 'spots') if isinstance(r[0], str)]
    if len(spots) != 560:
        raise SystemExit("ERR CTRAN.spots has %d rows, not the 560 the register was installed with"
                         % len(spots))
    teams = sum(int(r[1]) for r in reg)
    filed = [r for r in spots if any(v is not None for v in r[6])]
    kids = sum(v for r in spots for v in r[6] if v is not None)
    ident = {(r[0], r[2], r[3].strip()) for r in spots}
    days = max(len(r[6]) for r in spots)
    per_day = [[0, 0] for _ in range(days)]
    for r in spots:
        for i, v in enumerate(r[6]):
            if v is None:
                continue
            per_day[i][0] += 1
            per_day[i][1] += v
    for r in spots:
        arr = r[6]
        for i in range(len(arr) - 1):
            if arr[i] is None and arr[i + 1] is not None:
                raise SystemExit("ERR row %s %s has a trailing-then-filed gap at index %d - the day "
                                 "columns must stay index-aligned, never compacted" % (r[0], r[3], i))
        if arr and arr[-1] is None:
            raise SystemExit("ERR row %s %s keeps a trailing null day" % (r[0], r[3]))
    kark = sum(v for r in spots if r[0] == 'KARAK' for v in r[6] if v is not None)
    if kark != 423:
        raise SystemExit("ERR KARAK files %d children, expected 423 after the re-key (387 was the "
                         "pre-repair figure)" % kark)
    print("OK CTRAN %s: %d reg lines / %d teams, %d spot rows / %d identities, %d filed rows, "
          "%d children, %d filed days, KARAK %d"
          % (re.search(r"read:'([\d-]+)'", blob).group(1), len(reg), teams, len(spots),
             len(ident), len(filed), kids, days, kark))
    print("   per day filed/kids: " + "  ".join("d%d %d/%d" % ((i + 1,) + tuple(v))
                                                for i, v in enumerate(per_day)))
    for key in ('fix', 'rest'):
        line = re.search(r"\b%s:'([^']*)'" % key, blob)
        if not line:
            raise SystemExit("ERR CTRAN has no %s line" % key)
        parts = [x for x in line.group(1).split(' | ') if x.strip()]
        print("   %s: %d disclosure line%s - %s"
              % (key, len(parts), '' if len(parts) == 1 else 's',
                 ' || '.join(x[:78] for x in parts)))
    print("SYNC GATE OK")


if __name__ == '__main__':
    sys.exit(main())
