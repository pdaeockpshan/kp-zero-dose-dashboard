"""Diff the 17-Dec 22:19 SBC read against the read it replaced, so SOURCES.md states facts not vibes.

The installer refuses a per-campaign shrink, but that is not the same as knowing what moved. Identity is
the geography tuple plus the numbers, never the ':q{n}' id: a mid-tab insert shifts every later ordinal.
"""
import json
from collections import Counter
from pathlib import Path
import dashpatch

ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / '_refresh' / '_bak_index_before_sbc_20261217_222318_342546.html'
NEW = ROOT / '_refresh' / 'out' / 'sbc.json'
NUM = ('target', 'covered', 'missed', 'postmissed', 'na', 'ref', 'hh', 'areas', 'teams', 'day', 'boycottID')


def old():
    return json.loads(dashpatch.get_payload(OLD.read_text(encoding='utf-8').replace('\r\n', '\n'), 'SBC'))


def key(row):
    return (row['cp'], row.get('d'), row.get('t'), row.get('u'), row.get('c'), row.get('why'), row.get('status'))


def main():
    a, b = old(), json.loads(NEW.read_text(encoding='utf-8'))
    print('read stamps: %s -> %s' % (a['read'], b['read']))
    print('rows %d -> %d, campaigns %d -> %d' % (len(a['rows']), len(b['rows']), len(a['campaigns']), len(b['campaigns'])))
    ca, cb = Counter(r['cp'] for r in a['rows']), Counter(r['cp'] for r in b['rows'])
    tabs = [c['id'] for c in b['campaigns']]
    moved = [(k, ca.get(k, 0), cb.get(k, 0)) for k in tabs if ca.get(k, 0) != cb.get(k, 0)]
    print('tabs with a count change: %s' % (moved or 'none'))
    print('tabs dropped or added: %s' % (sorted(set(ca) ^ set(cb)) or 'none'))
    for cp, _, _ in moved:
        ka = Counter(key(r) for r in a['rows'] if r['cp'] == cp)
        kb = Counter(key(r) for r in b['rows'] if r['cp'] == cp)
        print('  %s: +%d key(s) new, -%d gone' % (cp, sum((kb - ka).values()), sum((ka - kb).values())))
        for k in sorted((kb - ka).keys()):
            print('    new   %s' % (k,))
        for k in sorted((ka - kb).keys()):
            print('    gone  %s' % (k,))
    same = 0
    changed = Counter()
    for cp, _, _ in moved:
        brows = {(r.get('d'), r.get('t'), r.get('u'), r.get('c')): r for r in b['rows'] if r['cp'] == cp}
        for r in a['rows']:
            if r['cp'] != cp:
                continue
            m = brows.get((r.get('d'), r.get('t'), r.get('u'), r.get('c')))
            if not m:
                continue
            same += 1
            for f in NUM:
                if r.get(f) != m.get(f):
                    changed[f] += 1
            if r.get('why') != m.get('why'):
                changed['why'] += 1
            if r.get('status') != m.get('status'):
                changed['status'] += 1
    print('rows matched on geography in the moved tabs: %d, field changes %s' % (same, dict(changed) or 'none'))
    for label, rows in (('old', a['rows']), ('new', b['rows'])):
        st, wy = Counter((r.get('status') or '-') for r in rows), Counter((r.get('why') or '-') for r in rows)
        tot = {f: sum(r[f] for r in rows if isinstance(r.get(f), (int, float))) for f in ('target', 'covered', 'missed')}
        print('%s: status %s | why %s | %s' % (label, dict(st), dict(wy), tot))


if __name__ == '__main__':
    main()
