# -*- coding: utf-8 -*-
"""Measure the CTRAN const two ways (verify-sync object span vs patch block regex) per file."""
import io
import re
import sys

BS = chr(92)


def find_object(raw, name):
    i = raw.find("const %s={" % name)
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
            elif c == BS:
                esc = True
            elif c == quote:
                instr = False
        elif c == '"' or c == "'":
            instr = True
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return raw[i:k + 1]
        k += 1
    return None


FILES = sys.argv[1:]
for f in FILES:
    s = io.open(f, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    o = find_object(s, "CTRAN")
    m = re.search(r"const CTRAN=\{read:'[^']*',.*?\n\};", s, re.S)
    stamp = re.search(r"const CTRAN=\{read:'(.*?)'", s).group(1)
    print("%-56s obj %6d  block %6d  read %s  size %d"
          % (f[-54:], len(o), len(m.group(0)), stamp, len(s.encode("utf-8"))))
