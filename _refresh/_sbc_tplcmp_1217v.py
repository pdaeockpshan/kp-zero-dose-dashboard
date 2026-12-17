"""Compare the stale _refresh/sbc_block.html template against the live master blocks.

patch_sbc.build() replaces the whole marker-delimited pane + script, so any hand-built
UI added to index.html after the template was written silently disappears. This dumps
the symmetric difference of the two block bodies (payload line normalised away).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
master = (ROOT / 'index.html').read_text(encoding='utf-8')
block = (ROOT / '_refresh' / 'sbc_block.html').read_text(encoding='utf-8')

# Rebuild what the template would inject, exactly as build() does.
tpl = block.replace('__SBC_DATA__', 'PAYLOAD')
pane_t, script_t = tpl.split('\n<script>\n')
pane_t = pane_t.strip()
script_t = script_t.strip()

def live(mark_start, mark_end):
    a = master.index(mark_start) + len(mark_start)
    b = master.index(mark_end, a)
    return master[a:b].strip().replace('\r\n', '\n')

pane_l = live('<!-- SBC MODULE PANE -->', '<!-- END SBC MODULE PANE -->')
script_l = live('<!-- SBC MODULE SCRIPT -->', '<!-- END SBC MODULE SCRIPT -->')

norm = lambda t: [re.sub(r'^(const SBC=)\{.*\};$', r'\1<payload>;', x).strip() for x in t.split('\n')]
for name, t, l in (('pane', norm(pane_t), norm(pane_l)), ('script', norm(script_t), norm(script_l))):
    import difflib
    d = [x for x in difflib.unified_diff(t, l, 'template', 'live', lineterm='', n=1)
         if not x.startswith(('---', '+++'))]
    print('=== %s: %d diff lines (template vs live master)' % (name, len(d)))
    for x in d[:60]:
        print('   ', x[:160])
    print('    template lines %d, live lines %d' % (len(t), len(l)))
