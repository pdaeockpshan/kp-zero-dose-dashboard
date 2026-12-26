"""Diff the embedded const AFPD against a freshly extracted payload (26-Dec-2026 round).

Usage: python _refresh/_afpd_diff_1226.py <payload.json>
Prints one line per top-level key, then the per-district and per-month deltas for 2026.
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')
S = io.open(P, encoding='utf-8', newline='').read()


def const_json(name):
    i = S.index('const %s' % name)
    j = S.index('{', i)
    return json.JSONDecoder().raw_decode(S, j)[0]


def sig(v):
    if isinstance(v, (int, float, str)) or v is None:
        return repr(v)
    if isinstance(v, list):
        if v and isinstance(v[0], (int, float)):
            return 'list n=%d sum=%s' % (len(v), sum(v))
        return 'list n=%d' % len(v)
    if isinstance(v, dict):
        n = sum(len(x) if isinstance(x, (list, dict)) else 1 for x in v.values())
        return 'dict n=%d cells=%d' % (len(v), n)
    return type(v).__name__


def walk(old, new, path='', out=None):
    out = [] if out is None else out
    if isinstance(old, dict) and isinstance(new, dict):
        for k in sorted(set(old) | set(new)):
            if k not in old:
                out.append('%s.%s NEW only -> %s' % (path, k, sig(new[k])))
            elif k not in new:
                out.append('%s.%s DROPPED old %s' % (path, k, sig(old[k])))
            else:
                walk(old[k], new[k], '%s.%s' % (path, k), out)
    elif isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            out.append('%s list len %d -> %d' % (path, len(old), len(new)))
        for i, (a, b) in enumerate(zip(old, new)):
            if a != b:
                walk(a, b, '%s[%d]' % (path, i), out) if isinstance(a, (dict, list)) else out.append(
                    '%s[%d] %s -> %s' % (path, i, a, b))
    elif old != new:
        out.append('%s %s -> %s' % (path, old if not isinstance(old, (dict, list)) else sig(old),
                                    new if not isinstance(new, (dict, list)) else sig(new)))
    return out


def main():
    src = sys.argv[1]
    old = const_json('AFPD')
    new = json.load(io.open(src, encoding='utf-8'))
    print('embedded chars %d   new chars %d' % (len(json.dumps(old, separators=(',', ':'))),
                                                len(json.dumps(new, separators=(',', ':')))))
    for k in sorted(set(old) | set(new)):
        same = old.get(k) == new.get(k)
        print('%-8s %-8s same=%-5s %s | %s' % (k, type(old.get(k)).__name__, same, sig(old.get(k)), sig(new.get(k))))
    diffs = walk(old, new)
    print('\n--- %d leaf deltas (first 120) ---' % len(diffs))
    for d in diffs[:120]:
        print(d)


main()
