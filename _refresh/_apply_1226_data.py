import json
import os
import re
import sys
from pathlib import Path

import srcutil

say = srcutil.say
BASE = Path(__file__).resolve().parent.parent
IDX = BASE / 'index.html'
OUT = BASE / '_refresh' / 'out'
decoder = json.JSONDecoder()

raw = IDX.read_bytes()
text = raw.decode('utf-8').replace('\r\n', '\n')


def payload(name):
    match = re.search(r'^const ' + name + r'\s*=\s*', text, re.M)
    assert match, name
    obj, end = decoder.raw_decode(text, match.end())
    assert text[end] == ';', name
    return obj, match.start(), end + 1


def replace(name, obj):
    global text
    _, start, end = payload(name)
    body = 'const ' + name + ' = ' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';'
    text = text[:start] + body + text[end:]


def loaded(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


# LQR rows are objects; ci indexes LQM.camps with 0 = newest round.
LQ_SIG = ('c', 'dv', 'd', 't', 'u', 'r', 'aw', 'nb', 'mg', 'rf', 'dn', 'tm', 'ot', 'tt')

old_lqr, _, _ = payload('LQR')
old_lqm, _, _ = payload('LQM')
pcm, _, _ = payload('PCM')
dec = loaded(OUT / 'pcm_dec26.json')
new_lqr = loaded(OUT / 'lqr.json')
new_lqm = loaded(OUT / 'lqm.json')


def sig(rows, shift):
    return sorted(tuple(str(r[k]) for k in LQ_SIG) + (str(r['ci'] + shift),) for r in rows)


assert len(old_lqr) == 920 and len(new_lqr) == 1024, (len(old_lqr), len(new_lqr))
assert old_lqm['camps'][0] == 'SNID Nov 2026', old_lqm['camps']
assert new_lqm['camps'] == ['NID DEC 26'] + old_lqm['camps'], new_lqm['camps']
# The 26-Dec file must re-label the older rounds, never restate them.
assert sig(old_lqr, 1) == sig([r for r in new_lqr if r['ci'] > 0], 0), 'older LQAS rounds changed'
say('OK lq1226 920 prior lots reproduce cell-for-cell at ci+1 in the 1,024-row file')

nov = [r for r in new_lqr if r['ci'] == 1]
prev = [r for r in pcm['lq'] if r[0] == 90]
assert len(prev) == 1 and len(nov) == prev[0][1], (len(nov), prev)
recount = [sum(1 for r in nov if r['r'] == k) for k in ('P', 'I', 'F')]
assert recount == prev[0][2:5], (recount, prev[0])
assert [sum(r[k] for r in nov) for k in ('tt', 'dn', 'tm', 'aw', 'nb', 'mg', 'ot', 'rf')] == \
    [prev[0][5], prev[0][6], prev[0][7], prev[0][8], prev[0][9], prev[0][10], prev[0][11], prev[0][12]]
say('OK lq1226 SNID Nov 2026 (80 lots) still re-adds to PCM.lq ci 90 after the re-index')

ci, di = dec['ci'], dec['di']
lots = [r for r in new_lqr if r['ci'] == 0]
assert len(lots) == dec['lqas']['lots'], len(lots)
assert {r['r'] for r in lots} <= {'P', 'I', 'F'}
assert [sum(1 for r in lots if r['r'] == k) for k in ('P', 'I', 'F')] == \
    [dec['lqas']['res'][k] for k in ('P', 'I', 'F')]
assert {r['d'] for r in lots} and len({r['d'] for r in lots}) == dec['lqas']['districts']
assert sum(r['tt'] for r in lots) == dec['lqas']['rsn']['tt']
lq = dec['lq']
assert lq[0] == ci and lq[1] == len(lots) and lq[5] == sum(r['tt'] for r in lots)
say('OK lq1226 NID DEC 26: %d lots, %d districts, %d missed children' % (len(lots), len({r['d'] for r in lots}), sum(r['tt'] for r in lots)))

assert pcm['tc'][ci] == 'Dec 26', pcm['tc'][ci]
assert len(pcm['ds']) == di, len(pcm['ds'])
assert max(r[0] for r in pcm['r']) < di
assert not [r for r in pcm['tr'] if r[0] == ci and r[1] == 1]
assert not [r for r in pcm['lq'] if r[0] == ci] and all(r[0] < ci for r in pcm['lq'])
for row in dec['r']:
    assert row[0] == di and len(row) == 29, row[:2]
tot = dec['total']
add = [sum(r[i] for r in dec['r']) for i in range(7, 14)]
assert add == [tot['chk'], tot['fm'], tot['ms'], tot['nt'], tot['tv'], tot['na'], tot['rf']], (add, tot)
assert add[1] + add[2] == add[0] and add[3] + add[4] + add[5] + add[6] == add[2]
assert dec['tr'][0] == ci and dec['tr'][1] == 1 and dec['tr'][3:6] == [tot['chk'], tot['fm'], tot['ms']]
assert dec['ds']['s'] == 1 and dec['ds']['u'] == len(dec['r']) == len(dec['districts']) == 4
assert dec['ds']['grain'] == 'district' and 'dec' not in dec['ds']
# Every Dec-26 PCM district must already exist in the page's own campaign register.
cq, _, _ = payload('CQ')
assert set(dec['districts']) <= set(cq['icm']['DEC-26-1']), sorted(set(dec['districts']) - set(cq['icm']['DEC-26-1']))
say('OK pcm1226 %d districts re-add to %d checked / %d FM / %d missed at tc ci %d' % (
    len(dec['r']), tot['chk'], tot['fm'], tot['ms'], ci))

pcm['ds'] = pcm['ds'] + [dec['ds']]
pcm['r'] = pcm['r'] + dec['r']
pcm['tr'] = pcm['tr'] + [dec['tr']]
pcm['lq'] = pcm['lq'] + [lq]
replace('LQR', new_lqr)
replace('LQM', new_lqm)
replace('PCM', pcm)

lines = text.split('\n')


def fix_line(needle, builder):
    hits = [i for i, line in enumerate(lines) if needle in line]
    assert len(hits) == 1, (needle, hits)
    lines[hits[0]] = builder(lines[hits[0]])
    return hits[0]


def nov_index(line):
    # ci 0 is no longer SNID Nov 2026 now that the NID DEC 26 lots are on the page.
    # The host statement is `if(cond)cap+='...';`, so the added const declarations
    # need the body braced - a bare lexical declaration is not valid as an if body.
    assert "LQR.filter(x=>x.ci===0)" in line and 'SNID Nov 2026</b> LQAS is joined' in line
    assert line.count('cap+=') == 1 and line.rstrip().endswith("';")
    return line.replace(
        "cap+=' <b>SNID Nov 2026</b> LQAS is joined",
        "const nli=cmMatch(LQM.camps||[],'SNID Nov 2026'),NL=nli<0?[]:LQR.filter(x=>x.ci===nli);"
        "cap+=' <b>SNID Nov 2026</b> LQAS is joined").replace(
        "fmt(LQR.filter(x=>x.ci===0).length)", "fmt(NL.length)").replace(
        "Array.from(new Set(LQR.filter(x=>x.ci===0).map(x=>x.d))).length",
        "new Set(NL.map(x=>x.d)).size").replace(")const nli=", "){const nli=") + '}'


fix_line('SNID Nov 2026</b> LQAS is joined', nov_index)
fix_line("['PCM and ICM recall series'", lambda line: line.replace(
    "'EOC portal PCM workbook, sheet PCM (PCM - SNID Nov 2026.xlsx)','16-Nov-2026'",
    "'EOC portal PCM workbook, sheet PCM: SNID Nov 2026 export, plus the NID Dec 2026 cluster-analytics export (district grain, 4 of 37 districts)','16-Nov-2026 \u00b7 26-Dec-2026'"))
text = '\n'.join(lines)

result = text.replace('\n', '\r\n').encode('utf-8')
assert result.count(b'\n') == result.count(b'\r\n')
scratch = IDX.with_suffix('.1226.tmp')
scratch.write_bytes(result)
os.replace(scratch, IDX)
say('Installed LQR/LQM/PCM; bytes: %d -> %d' % (len(raw), len(result)))
