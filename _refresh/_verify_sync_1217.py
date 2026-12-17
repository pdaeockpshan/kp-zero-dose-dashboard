# -*- coding: utf-8 -*-
"""Prove the Total-basis Daily analysis round reached all four variants, then gate each build.

The round is structural (picker, helpers, labels, export filenames), so the claims are:
  1. one PKT stamp across the four, pure CRLF, and preview.html / public/index.html byte-clones of the master;
  2. every payload const this round depends on digests identically in all four files;
  3. the new basis helpers and the Total option exist in all four at their expected counts;
  4. the day-wise default survived (CDY.dayBasis still opens on the latest filed day, not on Total);
  5. the doubled "PKT PKT" literal is gone from the round-brief head;
  6. every inline <script> block of every variant passes node --check.

    python _refresh/_verify_sync_1217.py
"""
import glob
import hashlib
import io
import json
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

# New in this round. Counts are what the patch series wrote, not what looks plausible.
LIVE = [
    ("function cdDayFiled(){", 1),
    ("function cdIsTotal(){", 1),
    ("function cdSpanTxt(){", 1),
    ("function cdBasisTok(){", 1),
    ("const cdMindKeys=()=>", 1),
    ("'<option value=\"0\">Total \\u2014 days 1-'", 1),
    ("('days1-'+cdDayFiled()+'-total')", 1),
]
# The default must stay day-wise: Total is opt-in for the reader who wants coverage to date.
DEFAULT = "dayBasis:(CDLIVE.day||1)};"
STALE = ["CDLIVE.read+' PKT"]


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
        if raw.count(DEFAULT) != 1:
            raise SystemExit("ERR %s lost the day-wise default %r" % (f, DEFAULT))
        for s in STALE:
            if s in raw:
                raise SystemExit("ERR %s still carries the doubled stamp literal %r" % (f, s))
        got = {}
        for name in NAMES:
            blob = find_object(raw, name)
            if blob is None:
                raise SystemExit("ERR %s: const %s not found" % (f, name))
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
        print("%-40s %11d bytes %5d CRLF %2d blocks ok  stamp %s"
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
    print("OK one stamp (%s), helpers + day-wise default in all 4, %d payload consts identical"
          % (stamps[base], len(NAMES)))
    for name in NAMES:
        print("   %-8s %10d chars  %s" % ((name,) + digests[base][name]))

    for f in ["preview.html", "public/index.html"]:
        b = io.open(os.path.join(REPO, f), 'rb').read()
        if io.open(os.path.join(REPO, 'index.html'), 'rb').read() != b:
            raise SystemExit("ERR %s is not a byte clone of index.html" % f)
    print("OK preview.html and public/index.html are byte clones of the master")

    # The basis is derived from the live read, so restate both from the payload rather than the log.
    # These consts are mixed: CDLIVE/TRIG are JSON (quoted keys), CTRAN is a JS literal (bare keys).
    def scalar(name, key, quoted=True):
        blob = find_object(master, name)
        m = re.search(r'"?%s"?\s*:\s*([\'"][^\r\n]*?[\'"]|[^,}\r\n]+)' % re.escape(key), blob)
        if not m:
            raise SystemExit("ERR %s has no %s" % (name, key))
        v = m.group(1).strip()
        return v.strip('\'"') if quoted else int(v)

    facts = ('CDLIVE read %s day %d | CTRAN read %s | TRIG asof %s day %d uc %d'
             % (scalar('CDLIVE', 'read'), scalar('CDLIVE', 'day', False),
                scalar('CTRAN', 'read'), scalar('TRIG', 'asof'),
                scalar('TRIG', 'day', False), scalar('TRIG', 'uc', False)))
    print("OK " + facts)
    assert scalar('CDLIVE', 'read').startswith('2026-12-17'), 'coverage read is not the 17-Dec one'
    assert scalar('CTRAN', 'read') == '2026-12-17', 'transit register is not the 17-Dec read'
    assert scalar('TRIG', 'asof') == '2026-12-17', 'triggers are not the 17-Dec read'
    mind = find_object(master, 'CDMIND')
    assert "(cdIsTotal()&&k==='dtp')" in master, 'the Total basis no longer drops the day-grain indicator'
    assert re.search(r'\bdtp:\{', mind), 'the day-grain DTP indicator vanished from CDMIND'
    print("OK const CDMIND %d chars, day-grain dtp present and dropped only under Total" % len(mind))
    print("SYNC GATE OK")


if __name__ == '__main__':
    sys.exit(main())
