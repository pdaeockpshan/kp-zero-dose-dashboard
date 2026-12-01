"""Refresh the embedded environmental-surveillance payload (ESD) and its metadata (WMETA).

Source: EOC portal > Surveillance > Environmental Surveillance
(https://www.eoc.gov.pk/surveillance/environment), province KP, read 01-Dec-2026.
The 2026 year column now carries the November sampling round: KP 374 samples / 44 positive
(district rows sum to the same), against 340 / 39 for the ten rounds to 31-Oct.

Per district 2026 [total, positive]: the per-site series is 11 per round (Peshawar 6 sites,
Bannu/Lakki Marwat/Wazir-N/Wazir-S Lower 2), so every district gains one round and the
positives that round found (Bannu +1, Peshawar +3, Tank +1; the rest unchanged).
2024 and 2025 are untouched - they already match the portal.

WMETA.ref moves to the read date (it is the "Scored on" reference for the watch list; at
2026-11-03 it predated the newest case onset 07-Nov-2026) and WMETA.es_asof to the last
completed monthly round, 2026-11-30. Every caption prints these fields, so no prose edit.

Idempotent: if the 2026 values already equal the new table the script exits without writing.
CRLF preserved; ESD and WMETA must round-trip through json.dumps byte-identically.

Run from the repo root: python _refresh/patch_es_nov26.py
"""
import io
import json

P = 'index.html'

NEW = {
    'ABOTABAD': [11, 0], 'BAJOUR': [11, 0], 'BANNU': [22, 16], 'BATAGRAM': [11, 0],
    'CHARSADA': [11, 0], 'DIKHAN': [33, 1], 'DIRLOWER': [11, 0], 'HANGU': [11, 0],
    'KARAK': [11, 0], 'KHYBER': [11, 0], 'KOHAT': [11, 1], 'KURRAM': [11, 0],
    'LAKKIMRWT': [22, 3], 'MANSEHRA': [11, 0], 'MARDAN': [11, 0], 'NOWSHERA': [11, 0],
    'PESHAWAR': [66, 15], 'SWABI': [11, 0], 'SWAT': [11, 0], 'TANK': [11, 1],
    'WAZIR-N': [22, 5], 'WAZIR-S Lower': [22, 1], 'WAZIR-S Upper': [11, 1],
}

OLD = {
    'ABOTABAD': [10, 0], 'BAJOUR': [10, 0], 'BANNU': [20, 15], 'BATAGRAM': [10, 0],
    'CHARSADA': [10, 0], 'DIKHAN': [30, 1], 'DIRLOWER': [10, 0], 'HANGU': [10, 0],
    'KARAK': [10, 0], 'KHYBER': [10, 0], 'KOHAT': [10, 1], 'KURRAM': [10, 0],
    'LAKKIMRWT': [20, 3], 'MANSEHRA': [10, 0], 'MARDAN': [10, 0], 'NOWSHERA': [10, 0],
    'PESHAWAR': [60, 12], 'SWABI': [10, 0], 'SWAT': [10, 0], 'TANK': [10, 0],
    'WAZIR-N': [20, 5], 'WAZIR-S Lower': [20, 1], 'WAZIR-S Upper': [10, 1],
}

REF = '2026-12-01'
ES_ASOF = '2026-11-30'


def span(text, name):
    i = text.index('const %s = ' % name) + len('const %s = ' % name)
    obj, end = json.JSONDecoder().raw_decode(text[i:])
    raw = text[i:i + end]
    if json.dumps(obj) != raw:
        raise SystemExit('ABORT: %s does not round-trip through json.dumps' % name)
    return i, end, obj, raw


s = io.open(P, encoding='utf-8', newline='').read()
crlf = s.count('\r\n')
lf = s.count('\n')

i, end, esd, raw_esd = span(s, 'ESD')
if set(esd) != set(NEW) or set(esd) != set(OLD):
    raise SystemExit('ABORT: ESD districts changed: %s' % sorted(set(esd) ^ set(NEW)))
cur = {k: v['2026'] for k, v in esd.items()}
if cur != NEW and cur != OLD:
    raise SystemExit('ABORT: ESD 2026 is neither the old nor the new table')
if cur == NEW:
    print('SKIP: ESD 2026 already refreshed')
else:
    for k, v in NEW.items():
        esd[k]['2026'] = list(v)
    t = sum(v['2026'][0] for v in esd.values())
    p = sum(v['2026'][1] for v in esd.values())
    assert (t, p) == (374, 44), (t, p)
    s = s[:i] + json.dumps(esd) + s[i + end:]

    j, jend, wm, raw_wm = span(s, 'WMETA')
    if (wm['ref'], wm['es_asof']) != ('2026-11-03', '2026-10-31'):
        raise SystemExit('ABORT: WMETA already moved: %r %r' % (wm['ref'], wm['es_asof']))
    wm['ref'] = REF
    wm['es_asof'] = ES_ASOF
    s = s[:j] + json.dumps(wm) + s[j + jend:]

if s.count('\r\n') != crlf or s.count('\n') != lf:
    raise SystemExit('ABORT: line endings changed')

io.open(P, 'w', encoding='utf-8', newline='').write(s)

# re-read and prove the payloads now agree
s2 = io.open(P, encoding='utf-8', newline='').read()
_, _, esd2, _ = span(s2, 'ESD')
_, _, wm2, _ = span(s2, 'WMETA')
assert {k: v['2026'] for k, v in esd2.items()} == NEW
assert (wm2['ref'], wm2['es_asof']) == (REF, ES_ASOF)
print('OK es 2026=%d/%d asof=%s ref=%s' % (
    sum(v['2026'][0] for v in esd2.values()),
    sum(v['2026'][1] for v in esd2.values()), wm2['es_asof'], wm2['ref']))
