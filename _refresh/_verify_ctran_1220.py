# -*- coding: utf-8 -*-
"""Read-only proof of the 20-Dec transit const exactly as it now stands on disk.

The installer asserts the splice arithmetic; this asserts the published meaning, and it does it by
evaluating the const in node rather than by regexing a 50k JS literal - a hand-rolled pattern is
exactly the kind of check that passes while the object it reads is malformed. The same run is the
syntax gate for the block: if the literal does not parse, node exits non-zero.

Checks: the register grain (19 district lines, 560 spot rows), the day grain (9 columns, none longer),
the filed total (97,989) and its per-day split, the teams total (650), and that the Karak disclosure
string the 18-Dec read carried survived the splice at its full length.
"""
import io
import json
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(os.path.dirname(HERE), 'index.html')
CTJ = os.path.join(HERE, 'out', 'ctran_1220.json')
EVAL = os.path.join(HERE, '_x_ctran_eval.js')

FOOT = """
const sum = a => a.reduce((x, y) => x + y, 0);
const lens = [...new Set(CTRAN.spots.map(r => r[6].length))].sort((a, b) => a - b);
const nd = Math.max(...CTRAN.spots.map(r => r[6].length));
require('fs').writeFileSync(process.argv[1] + '.dump.json', JSON.stringify(CTRAN));
console.log(JSON.stringify({
  keys: Object.keys(CTRAN), read: CTRAN.read,
  fixType: typeof CTRAN.fix, fixN: CTRAN.fix.length, fixTxt: String(CTRAN.fix).slice(0, 90),
  restType: typeof CTRAN.rest, restN: CTRAN.rest.length, restTxt: String(CTRAN.rest).slice(0, 90),
  reg: CTRAN.reg.length, spots: CTRAN.spots.length,
  neverFiled: CTRAN.spots.filter(r => !r[6].length).length,
  filed: sum(CTRAN.spots.map(r => sum(r[6]))), teams: sum(CTRAN.spots.map(r => r[5])),
  daycols: nd, lens,
  perday: Array.from({length: nd}, (_, i) => sum(CTRAN.spots.map(r => r[6][i] || 0))),
  districts: new Set(CTRAN.spots.map(r => r[0])).size
}));
"""

ct = json.loads(io.open(CTJ, encoding='utf-8').read())
with io.open(MASTER, encoding='utf-8', newline='') as f:
    raw = f.read()
assert raw.count('\r\n') == raw.count('\r') == raw.count('\n'), 'the master is not uniformly CRLF'
text = raw.replace('\r\n', '\n')
assert text.count('const CTRAN=') == 1
c = text.index('const CTRAN=')
end = text.index('\n};\n', c)
blk = text[c:end + 3]
assert blk.endswith('};') and text[end + 4:end + 4 + len('function cdTranScoped(){')] == 'function cdTranScoped(){'
io.open(EVAL, 'w', encoding='utf-8').write(blk + '\n' + FOOT)

NODE = shutil.which('node') or r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\0.4.8\Qoder.exe'
env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
r = subprocess.run([NODE, EVAL], capture_output=True, text=True, encoding='utf-8',
                   errors='replace', env=env)
if r.returncode:
    print('NODE FAILED\n', r.stdout[-1500:], r.stderr[-2500:])
    sys.exit(1)
got = json.loads(r.stdout.strip().splitlines()[-1])

for k in ('keys', 'read', 'fixType', 'fixN', 'restType', 'restN', 'reg', 'spots', 'neverFiled',
          'filed', 'teams', 'daycols', 'lens', 'perday', 'districts'):
    print('%-8s %s' % (k, got[k]))
print('fix text ', got['fixTxt'])
print('rest text', repr(got['restTxt']))

assert got['read'] == '2026-12-20' == ct['read']
assert got['reg'] == 19 == len(ct['reg']) and got['spots'] == 560 == len(ct['spots'])
assert got['filed'] == 97989 == ct['filed'] == sum(x['children'] for x in ct['days'])
assert got['teams'] == 650 == ct['teams']
assert got['daycols'] == 9 == len(ct['days']), got['lens']
assert all(0 <= n <= 9 for n in got['lens']), got['lens']
assert got['perday'] == [x['children'] for x in ct['days']], got['perday']
assert got['fixTxt'].startswith('KARAK') and got['fixN'] >= 100, 'the Karak disclosure string did not survive'
assert got['restN'] == 0, repr(got['restTxt'])

disk = json.load(io.open(EVAL + '.dump.json', encoding='utf-8'))
assert disk['reg'] == ct['reg'], 'the installed district lines are not the read district lines'
assert disk['spots'] == ct['spots'], 'the installed spot rows are not the read spot rows'
assert disk['fix'] == ct['fix'] and disk['rest'] == ct['rest']
print('rows   %d/%d spot rows identical to the read, row for row' % (len(disk['spots']), len(ct['spots'])))
print('\nOK node evaluates the installed transit const as the 20-Dec read: 19 lines / 560 spots / '
      '9 day columns / 97,989 filed / 650 teams.')
