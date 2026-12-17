"""Re-capture _refresh/sbc_block.html from the live master, with a byte-exact proof.

Why: patch_sbc.build() replaces the whole marker-delimited pane + script from this
template. The template was written before the 17-Dec hub-alarm and badge lines were
hand-added to index.html, so an install through it silently deleted 3 lines of live UI.
This rebuilds the template from the published master and proves it: splicing the
*currently embedded* payload back through the old block route must return the master
byte-for-byte (idempotence). Only then is the file written.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashpatch

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / 'index.html'
BLOCK = ROOT / '_refresh' / 'sbc_block.html'

original = MASTER.read_bytes()
s = original.decode('utf-8')
payload = dashpatch.get_payload(s, 'SBC')
assert payload.startswith('{"src"') and s.count(payload) == 1

P0, P1 = '<!-- SBC MODULE PANE -->', '<!-- END SBC MODULE PANE -->\r\n'
S0, S1 = '<!-- SBC MODULE SCRIPT -->', '<!-- END SBC MODULE SCRIPT -->\r\n'


def span(start, end):
    a = s.index(start) + len(start)
    b = s.index(end, a)
    return s[a:b].strip().replace('\r\n', '\n')


pane_body = span(P0, P1)
script_body = span(S0, S1)
assert script_body.startswith('<script>'), script_body[:20]
script_inner = script_body[len('<script>'):].strip()
assert '\n<script>\n' in pane_body + '\n<script>\n' + script_inner

new_block = (pane_body + '\n<script>\n' + script_inner).replace(payload, '__SBC_DATA__') + '\n'
assert new_block.count('__SBC_DATA__') == 1
assert '\r' not in new_block
old_block = BLOCK.read_text(encoding='utf-8')
print('template lines %d -> %d; bytes %d -> %d' % (
    len(old_block.split('\n')), len(new_block.split('\n')), len(old_block), len(new_block)))
lost = [x for x in old_block.split('\n') if x.strip() and x.strip() != '__SBC_DATA__;'
        and x.strip().replace('const SBC=PAYLOAD;', 'const SBC=__SBC_DATA__;') not in new_block]
print('template-only lines (UI the old template had that live master lacks): %d' % len(lost))
for x in lost[:20]:
    print('   -', x[:150])

# Proof: splice the live payload back through build()'s exact block route.
value = json.dumps(json.loads(payload), ensure_ascii=True, separators=(',', ':')).replace('<', '\\u003c')
assert value == payload, 're-serialising the embedded payload is not byte-stable (%d vs %d)' % (len(value), len(payload))
block = new_block.replace('__SBC_DATA__', value)
pane, script = block.split('\n<script>\n')
pane = ('<!-- SBC MODULE PANE -->\r\n' + pane.strip().replace('\n', '\r\n') + '\r\n'
        + '<!-- END SBC MODULE PANE -->\r\n')
script = ('<!-- SBC MODULE SCRIPT -->\r\n' + ('<script>\r\n' + script.strip().replace('\n', '\r\n') + '\r\n')
          + '<!-- END SBC MODULE SCRIPT -->\r\n')
out = s
for start, end, replacement in ((P0, P1, pane), (S0, S1, script)):
    a = out.index(start)
    b = out.index(end, a) + len(end)
    out = out[:a] + replacement + out[b:]
print('idempotence (recaptured template + embedded payload == master):', out.encode('utf-8') == original)
if out.encode('utf-8') != original:
    raise SystemExit('REFUSED: recaptured template does not reproduce the live master')
backup = ROOT / '_refresh' / ('_bak_sbc_block_before_recap_%s.html' % __import__('datetime').datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.write_text(old_block, encoding='utf-8')
BLOCK.write_text(new_block, encoding='utf-8')
print('template refreshed; previous copy at', backup.name)
