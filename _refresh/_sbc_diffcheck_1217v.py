"""Prove patch_sbc.build() only touches the SBC payload, never hand-built UI.

Compares the candidate bytes against the live master line by line and reports
every changed line, plus whether the known hand-built anchors survive.
"""
import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import patch_sbc

ROOT = Path(__file__).resolve().parent.parent
master = (ROOT / 'index.html').read_bytes()
candidate, campaigns, rows = patch_sbc.build(master)

old = master.decode('utf-8').split('\r\n')
new = candidate.decode('utf-8').split('\r\n')
print('lines', len(old), '->', len(new))
print('bytes', len(master), '->', len(candidate))

changed = []
for i, line in enumerate(difflib.unified_diff(old, new, lineterm='', n=0), 0):
    if line.startswith(('---', '+++')) or line.startswith('@@'):
        continue
    if line.startswith(('+', '-')):
        kind = line[0]
        body = line[1:]
        changed.append((kind, len(body), body[:120]))

print('changed lines:', len(changed))
for kind, ln, body in changed:
    print('  %s len=%d %s' % (kind, ln, body if ln < 200 else body[:100] + ' ...[payload]'))

# Every changed line must sit inside the SBC marker blocks.
text = candidate.decode('utf-8')
for marker in ('<!-- SBC MODULE PANE -->', '<!-- END SBC MODULE PANE -->',
               '<!-- SBC MODULE SCRIPT -->', '<!-- END SBC MODULE SCRIPT -->'):
    print(marker, text.count(marker))

p_start = text.index('<!-- SBC MODULE PANE -->')
p_end = text.index('<!-- END SBC MODULE PANE -->')
s_start = text.index('<!-- SBC MODULE SCRIPT -->')
s_end = text.index('<!-- END SBC MODULE SCRIPT -->')
print('pane span', p_start, p_end, 'script span', s_start, s_end)

# Hand-built anchors that must survive byte-for-byte in the candidate.
anchors = [
    "const hsSbc=stats(rows.filter(r=>r.cp===campaigns[0].id))",
    "hhSBCa",
    "id=\"hhSBC\"",
    "data-go=\"sbc\"",
    "SBC.read",
    "function renderSBC",
    "window.renderSBC",
    "drawTable",
    "exportSBC",
]
for a in anchors:
    print('anchor %-52s master=%d candidate=%d' % (a, master.decode('utf-8').count(a), text.count(a)))

import dashpatch
emb_new = json.loads(dashpatch.get_payload(text, 'SBC'))
print('candidate read', emb_new['read'], 'rows', len(emb_new['rows']), 'campaigns', len(emb_new['campaigns']))
print('self-test validate on candidate payload: ', end='')
patch_sbc.validate(emb_new)
print('OK')
