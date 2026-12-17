# -*- coding: utf-8 -*-
"""Print the embedded CDLIVE column keys + one sample district row for the 17-Dec coverage diff."""
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "index.html")
TEXT = io.open(SRC, encoding="utf-8").read()


def literal(name):
    m = re.search(r"(?:const|var|let)\s+" + name + r"\s*=\s*\{", TEXT)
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


CD = literal("CDLIVE")
print("top keys:", list(CD.keys()))
for f in ("read", "asof", "day", "camp", "campaign", "src", "source", "portal", "note"):
    if f in CD:
        v = CD[f]
        print("%s = %s" % (f, v if not isinstance(v, (dict, list)) else json.dumps(v)[:400]))
K = CD["k"]
print("k: %s len=%d" % (type(K).__name__, len(K)))
if isinstance(K, dict):
    for i, (kk, vv) in enumerate(K.items()):
        print("  [%02d] %r -> %r" % (i, kk, vv))
else:
    for i, kk in enumerate(K):
        print("  [%02d] %r" % (i, kk))
R = CD["r"]
print("r len=%d type of first=%s" % (len(R), type(R[0]).__name__))
print(json.dumps(R[0], ensure_ascii=False)[:1500])
if len(R) > 1:
    print(json.dumps(R[1], ensure_ascii=False)[:600])
