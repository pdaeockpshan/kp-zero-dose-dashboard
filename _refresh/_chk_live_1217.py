# -*- coding: utf-8 -*-
"""Structural dump of the five portal-read consts in the master, for the 17-Dec freshness check."""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "index.html")
TEXT = io.open(SRC, encoding="utf-8").read()


def literal(name):
    m = __import__("re").search(r"(?:const|var|let)\s+" + name + r"\s*=\s*\{", TEXT)
    if not m:
        raise SystemExit("no declaration for " + name)
    j = m.end() - 1
    depth = 0
    ins = None
    esc = False
    k = j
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


def shape(o, prefix="", depth=0):
    if depth > 2:
        return
    if isinstance(o, dict):
        for key, val in o.items():
            if isinstance(val, (dict, list)):
                n = len(val)
                print("%s%s%s: %s %d" % ("  " * depth, prefix, key, type(val).__name__, n))
                shape(val, prefix, depth + 1)
            else:
                s = str(val)
                print("%s%s%s = %s" % ("  " * depth, prefix, key, s if len(s) < 90 else s[:90] + "..."))
        if all(not isinstance(v, (dict, list)) for v in o.values()):
            return
    elif isinstance(o, list) and o:
        if all(not isinstance(v, (dict, list)) for v in o):
            print("%s%s scalar list %d: %s" % ("  " * depth, prefix, len(o), o[:40]))
            return
        print("%s[%d] first:" % ("  " * depth, len(o)))
        shape(o[0], prefix, depth + 1)


for name in sys.argv[1:] or ["CDLIVE", "NDCOV", "CQ", "NOCD", "TRIG"]:
    try:
        obj = literal(name)
    except Exception as exc:  # noqa: BLE001
        print("== %s -> %s: %s" % (name, type(exc).__name__, exc))
        continue
    print("======== %s ========" % name)
    shape(obj)
