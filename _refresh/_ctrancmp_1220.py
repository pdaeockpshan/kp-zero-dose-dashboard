# -*- coding: utf-8 -*-
"""Read-only: what actually moved between the installed 18-Dec CTRAN and the 20-Dec block.

Proves the three claims the SOURCES.md entry has to make: the approved-teams register did not move,
the Karak fix sentence survived byte-for-byte, and rest stayed empty (so no disclosure was lost).
"""
import ast
import io
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def block(s):
    i = s.index('const CTRAN=')
    e = s.index('\n};\n', s.index('{', i))
    return s[i:e + 3]


def reg(b):
    k = b.index('[', b.index('reg:'))
    t = b[k:b.index('spots:', k)]
    return [ast.literal_eval(l.strip().rstrip(',')) for l in t.split('\n') if l.strip().startswith("['")]


def field(b, key):
    q = b.index("'", b.index(key) + 4)
    i, out = q + 1, []
    while True:
        c = b[i]
        if c == chr(92):
            out.append(b[i:i + 2])
            i += 2
            continue
        if c == "'":
            break
        out.append(c)
        i += 1
    return ''.join(out)


old = block(subprocess.run(['git', '-C', REPO, 'show', 'HEAD:index.html'],
                           capture_output=True).stdout.decode('utf-8').replace('\r\n', '\n'))
new = block(io.open(os.path.join(REPO, 'index.html'), encoding='utf-8', newline='').read().replace('\r\n', '\n'))
ro, rn = reg(old), reg(new)
print('reg rows %d / %d  identical %s' % (len(ro), len(rn), ro == rn))
for a, b in zip(ro, rn):
    if a != b:
        print('  OLD', a)
        print('  NEW', b)
print('reg teams', sum(x[2] if len(x) > 2 and isinstance(x[2], int) else 0 for x in ro),
      '->', sum(x[2] if len(x) > 2 and isinstance(x[2], int) else 0 for x in rn))
print('reg sample', str(ro[0])[:200])
for key in ('fix:', 'rest:'):
    a, b = field(old, key), field(new, key)
    print('%-6s old %d chars, new %d chars, identical %s' % (key.rstrip(':'), len(a), len(b), a == b))
    if a != b:
        for i in range(min(len(a), len(b))):
            if a[i] != b[i]:
                print('   first diff at %d' % i)
                print('   OLD %r' % a[max(0, i - 70):i + 70])
                print('   NEW %r' % b[max(0, i - 70):i + 70])
                break
print('read', field(old, 'read:'), '->', field(new, 'read:'))
