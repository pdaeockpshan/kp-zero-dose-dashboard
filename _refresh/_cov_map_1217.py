# -*- coding: utf-8 -*-
"""Prove the column mapping between the portal summary-reported-coverage 139-column district read
(C:/Users/HD/Downloads/neoc_1216_cov_dist_map.json, portal stamp "Last Update: Dec 16, 2026 06:28 pm")
and the embedded CDLIVE day-4 grid, by value-matching every district.

A CDLIVE key is only claimed when exactly one portal column agrees with it on all 37 districts.
Nothing is written; this is the coverage part of the 17-Dec freshness check.
"""
import io
import json
import os
import re

DL = r"C:\Users\HD\Downloads"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(REPO, "index.html"), encoding="utf-8").read()


def literal(name):
    m = re.search(r"(?:const|var|let)\s+" + name + r"\s*=\s*\{", TEXT)
    j = m.end() - 1
    depth, ins, esc, k = 0, None, False, j
    while k < len(TEXT):
        c = TEXT[k]
        if ins:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == ins:
                ins = None
        elif c in "\"'":
            ins = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return json.loads(TEXT[j:k + 1])
        k += 1
    raise SystemExit("unbalanced " + name)


def num(s):
    if isinstance(s, (int, float)):
        return float(s)
    s = str(s).strip().replace(",", "").replace("%", "")
    if s in ("", "-", "--", "null", "None"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


cap = json.load(io.open(os.path.join(DL, "neoc_1216_cov_dist_map.json"), encoding="utf-8"))
paths, rows = cap["paths"], cap["rows"]
CD = literal("CDLIVE")
keys, emb = CD["k"], CD["r"]
print("capture stamp %s  rows %d x %d   embedded %d rows x %d keys  (read %s, day %s)"
      % (cap["stamp"], len(rows), len(rows[0]), len(emb), len(keys), CD["read"], CD["day"]))

bydist = {}
for r in rows:
    d = str(r[2]).strip()
    if d and d != "District":
        bydist.setdefault(d, r)
print("capture districts %d, embedded districts %d" % (len(bydist), len(emb)))
missing = sorted({e[0] for e in emb} - set(bydist))
extra = sorted(set(bydist) - {e[0] for e in emb})
print("embedded-only:", missing, " capture-only:", extra)

common = [e for e in emb if e[0] in bydist]
print("matched districts:", len(common))

idx = {k: i for i, k in enumerate(keys)}
report = []
for key in keys[2:]:                      # skip d / dv (geography)
    i = idx[key]
    vals = {e[0]: e[i] for e in common}
    scored = []
    for c in range(3, len(paths)):
        agree, cmpv, delta = 0, 0, []
        for d, v in vals.items():
            pv = num(bydist[d][c])
            if pv is None:
                continue
            cmpv += 1
            if abs(pv - float(v)) <= 0.51:
                agree += 1
            else:
                delta.append((d, float(v), pv))
        if cmpv:
            scored.append((agree, cmpv, c, paths[c].split(" > ")[0][:40], delta))
    scored.sort(key=lambda s: (-s[0], s[1]))
    best = scored[0] if scored else None
    full = [s for s in scored if s[0] == s[1] == len(common)]
    tag = "UNIQUE" if len(full) == 1 else ("AMBIG" if full else "MOVED" if best and best[0] >= 30 else "NO")
    report.append((key, tag, full, best, len(common)))
    print("%-5s %-6s best=%d/%d col%s | exact-all cols: %s" % (
        key, tag, best[0], best[1], best[2], [s[2] for s in full][:8]))
    if tag == "MOVED":
        print("       %s  diffs: %s" % (best[3][:38],
              ["%s %g>%+g" % (d, e1, e2 - e1) for d, e1, e2 in best[4][:6]]))
    elif tag == "UNIQUE":
        print("       %s (all %d districts agree)" % (full[0][3][:60], full[0][1]))
