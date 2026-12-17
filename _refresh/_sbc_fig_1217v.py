"""Restate the figures the published page will show, derived from the installed const SBC."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashpatch

ROOT = Path(__file__).resolve().parent.parent
text = (ROOT / 'index.html').read_text(encoding='utf-8')
d = json.loads(dashpatch.get_payload(text, 'SBC'))
rows, campaigns = d['rows'], d['campaigns']
cur = campaigns[0]['id']
print('campaigns[0]', cur, campaigns[0]['label'], '| register rows', len(rows), '| campaigns', len(campaigns))


def s(rs, k):
    v = [r.get(k) for r in rs if isinstance(r.get(k), (int, float))]
    return len(v), (sum(v) if v else None)


def st(rs):
    return {
        'n': len(rs),
        'open': sum(1 for r in rs if r.get('status') == 'Not resolved'),
        'partial': sum(1 for r in rs if r.get('status') == 'Partially resolved'),
        'resolved': sum(1 for r in rs if r.get('status') == 'Resolved'),
        'unknown': sum(1 for r in rs if r.get('status') == 'Unknown'),
        'blank_status': sum(1 for r in rs if not r.get('status')),
        'target': s(rs, 'target'), 'covered': s(rs, 'covered'), 'missed': s(rs, 'missed'),
        'na': s(rs, 'na'), 'ref': s(rs, 'ref'), 'postmissed': s(rs, 'postmissed'),
    }


old = json.loads((ROOT / '_refresh' / '_sbc_emb_dump.json').read_text(encoding='utf-8'))
print('%-22s %-34s %s' % ('campaign', 'now', 'previously installed (10:57 read)'))
for c in campaigns[:6]:
    a = st([r for r in rows if r['cp'] == c['id']])
    b = st([r for r in old['rows'] if r['cp'] == c['id']])
    print('%-22s n=%-5d open=%-4d part=%-3d res=%-3d cov=%-12s tgt=%-10s | prev n=%d open=%d part=%d res=%d cov=%s tgt=%s' % (
        c['label'], a['n'], a['open'], a['partial'], a['resolved'], a['covered'], a['target'],
        b['n'], b['open'], b['partial'], b['resolved'], b['covered'], b['target']))
cur_rows = st([r for r in rows if r['cp'] == cur])
print()
print('HOME SBC tile: barrier records', cur_rows['n'], '| alarm bubbles: %d barriers not resolved, %d no outcome entered' % (
    cur_rows['open'], cur_rows['n'] - cur_rows['covered'][0]))
tot = st(rows)
print('REGISTER (all campaigns, not unique children): rows', tot['n'], 'target', tot['target'], 'covered', tot['covered'], 'still-missed', tot['missed'])
print('status mix all:', {k: tot[k] for k in ('open', 'partial', 'resolved', 'unknown', 'blank_status')})
print('why mix:', {})
w = {}
for r in rows:
    w[r.get('why') or 'Unclassified'] = w.get(r.get('why') or 'Unclassified', 0) + 1
print('reasons:', sorted(w.items(), key=lambda x: -x[1]))
print('read stamp:', d['read'], '| src', d['src'][:60])
