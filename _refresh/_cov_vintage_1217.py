# -*- coding: utf-8 -*-
"""Coverage-vintage audit for the 17-Dec check.

(a) what the 16-Dec 06:28 pm portal capture says for the labelled coverage columns,
(b) what the master states as the coverage vintage on screen,
(c) the embedded TRIG / NOCD / CQ vintage strings.
"""
import io
import json
import os
import re

DL = r"C:\Users\HD\Downloads"
REPO = r"C:\Users\HD\Documents\kp-zero-dose-dashboard"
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


cap = json.load(io.open(os.path.join(DL, "neoc_1216p18_cov_dist.json"), encoding="utf-8"))
paths, rows = cap["paths"], cap["rows"]
CD0 = literal("CDLIVE")
KNOWN = {r[0] for r in CD0["r"]}
dists, other = [], []
for r in rows:
    if len(r) < 139:
        other.append((len(r), tuple(r[:3])))
        continue
    if str(r[2]).strip() in KNOWN:
        dists.append(r)
    else:
        other.append((len(r), tuple(r[:3])))
print("capture %s  full-width district rows %d (embedded %d) other %d" % (
    cap["stamp"], len(dists), len(KNOWN), len(other)))
print("non-district rows:", other[:8])
WANT = [4, 5, 6, 7, 11, 12, 16, 27, 31, 33, 110, 116]
tot = {}
for c in WANT:
    s = 0
    for r in dists:
        v = str(r[c]).replace(",", "").replace("%", "").strip()
        try:
            s += float(v)
        except ValueError:
            pass
    tot[c] = s
    print("  col%-4d %-62s sum over %d districts = %s" % (c, paths[c][:62], len(dists), int(s)))

CD = literal("CDLIVE")
keys = CD["k"]
ii = {k: i for i, k in enumerate(keys)}
print("\nembedded CDLIVE (%s, day %s): sum vo=%d sum na=%d sum ref=%d sum rm=%d sum zd=%d" % (
    CD["read"], CD["day"], sum(r[ii["vo"]] for r in CD["r"]), sum(r[ii["na"]] for r in CD["r"]),
    sum(r[ii["ref"]] for r in CD["r"]), sum(r[ii["rm"]] for r in CD["r"]),
    sum(r[ii["zd"]] for r in CD["r"])))
ND = literal("NDCOV")
print("NDCOV read=%s asof=%s day=%s keys=%s" % (ND.get("read"), ND.get("asof"), ND.get("day"),
                                                list(ND.keys())))
print("NDCOV tot:", json.dumps(ND.get("tot"))[:300])
TR = literal("TRIG")
print("\nTRIG keys=%s asof=%s day=%s read=%s" % (list(TR.keys()), TR.get("asof"), TR.get("day"),
                                                TR.get("read")))
for kk in ("src", "note", "camp", "campaign", "t", "d"):
    if kk in TR:
        v = TR[kk]
        print("  TRIG.%s = %s" % (kk, json.dumps(v)[:260] if isinstance(v, (dict, list)) else v))
NC = literal("NOCD")
print("\nNOCD keys=%s asof=%s src=%s" % (list(NC.keys())[:12], NC.get("asof"), str(NC.get("src"))[:220]))
CQ = literal("CQ")
print("CQ keys=%s asof=%s src=%s" % (list(CQ.keys())[:12], CQ.get("asof"), str(CQ.get("src"))[:200]))

print("\n--- on-screen coverage vintage strings ---")
pat = re.compile(r"[^<>\n]{0,120}(?:CDLIVE\.read|NDZD\.read|CDLIVE\.day|Day 4|15-Dec-2026 23:04)[^<>\n]{0,120}")
seen = set()
for m in pat.finditer(TEXT):
    s = re.sub(r"\s+", " ", m.group(0)).strip()
    if s and s not in seen:
        seen.add(s)
        print(" *", s[:200])
    if len(seen) > 14:
        break
