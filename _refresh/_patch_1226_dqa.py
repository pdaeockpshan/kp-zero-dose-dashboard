import json
import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
IDX = BASE / 'index.html'
OUT = BASE / '_refresh' / 'out'
sys.path.insert(0, str(BASE / '_refresh'))
from srcutil import say

raw = IDX.read_bytes()
text = raw.decode('utf-8').replace('\r\n', '\n')
was = len(text)
decoder = json.JSONDecoder()

def payload(name):
    match = re.search(r'^const ' + name + r'\s*=\s*', text, re.M)
    assert match, name
    obj, end = decoder.raw_decode(text, match.end())
    assert text[end] == ';'
    return obj, match.start(), end + 1

def once(needle, repl, label):
    global text
    assert text.count(needle) == 1, (label, text.count(needle))
    text = text.replace(needle, repl)

dqa = json.loads((OUT / 'dqa.json').read_text(encoding='utf-8'))
assert len(dqa['rounds']) == 3 and len(dqa['u']) == 56 and len(dqa['d']) == 25
assert dqa['asof'] == '2026-12-26' and set(dqa['read']) == {r[1] for r in dqa['rounds']}
assert all(len(r) == 10 for r in dqa['u']) and all(len(r) == 11 for r in dqa['d'])
assert not re.search(r'^const DQA\s*=', text, re.M), 'DQA already installed'

# 1. payload const, directly after the PCM const it joins the pane with
_, pstart, pend = payload('PCM')
assert text[pend - 1] == ';' and text[pend] == '\n'
text = text[:pend + 1] + 'const DQA = ' + json.dumps(dqa, ensure_ascii=False, separators=(',', ':')) + ';\n' + text[pend + 1:]
assert text.count('\nconst DQA = ') == 1

# 2. markup: last card of the monitoring pane, before the div that closes #c3B
markup = (OUT / 'dqa_markup.html').read_text(encoding='utf-8').strip('\n') + '\n'
assert markup.count('id="') == 21 and '\r' not in markup
anchor = '<div class="cap" id="pcmc5"></div>\n</div>\n</div>\n</section>'
once(anchor, '<div class="cap" id="pcmc5"></div>\n</div>\n' + markup + '</div>\n</section>', 'markup')

# 3. renderer: appended to renderPCM so the shared Division/District/Tehsil/UC scope drives it
block = (OUT / 'dqa_block.js').read_text(encoding='utf-8').rstrip('\n') + '\n'
assert block.startswith('// ---------- Reported-form data quality') and block.count('function renderDQA(') == 1
hook = '\n  dqaSel();renderDQA();\n}\n' + block + '// ---------- Critical monitoring analysis deck (Monitoring analysis tab) ----------'
once('\n}\n// ---------- Critical monitoring analysis deck (Monitoring analysis tab) ----------', hook, 'renderer')

# 4. source register row, after the PCM series row it is read alongside
pcm_row = [l for l in text.split('\n') if l.strip().startswith("['PCM and ICM recall series'")]
assert len(pcm_row) == 1
xls = [s for s in dqa['src'] if s.endswith('.xls')]
harvest = [s for s in dqa['src'] if not s.endswith('.xls')]
row = ("   ['Reported-form DQA','NEOC postcampaign DQA: NID Dec 2026 portal score exports ("
       + ', '.join(xls) + '), plus NOV-26-1 and SEP-26-1 read from the dqareport page ('
       + harvest[0] + ')' + ",'26-Dec-2026','UC / district'],\n")
once(pcm_row[0] + '\n', pcm_row[0] + '\n' + row, 'source row')

# 5. every new element id resolves exactly once, and the const round-trips
for nid in re.findall(r'id="([^"]+)"', markup):
    assert text.count('id="' + nid + '"') == 1, nid
for needle in ['const DQA = ', 'function renderDQA(', 'function dqaSel(', 'dqaSel();renderDQA();', "['Reported-form DQA'", '// ---------- Reported-form data quality']:
    assert text.count(needle) == 1, needle
back, _, _ = payload('DQA')
assert back == dqa, 'DQA payload does not round-trip'
dstart = payload('DQA')[1]
assert dstart > pstart, 'DQA const placed before PCM'
assert text.count('const DQA = ') == 1

result = text.replace('\n', '\r\n').encode('utf-8')
assert len(result) > len(raw), (len(raw), len(result))
assert result.count(b'\n') == result.count(b'\r\n')
scratch = IDX.with_suffix('.dqa.tmp')
scratch.write_bytes(result)
os.replace(scratch, IDX)
say('Installed DQA const, markup, renderer and source row; chars ' + format(was, ',') + ' -> ' + format(len(text), ','))
