# -*- coding: utf-8 -*-
"""Register the 26-Dec-2026 round in _refresh/sources.json.

Three edits: `auto.pcm.note` gains the NID Dec-2026 PCM read (a district-grain HTML-table export the
extractor's patterns never match, so the one-shot route is the only way in), `manual.lqas.howto` is
re-based from the 12-Nov pair onto the 26-Dec pair (and says plainly that the December plate band is a
live roll-up, not a pack row), and `manual.dqa` is added for the new const DQA card.

sources.json is NOT a canonical json.dumps round-trip on disk (six manual entries carry unsorted
fields), so a re-dump would rewrite the whole file. This script edits the raw text instead: every old
string literal is located by its own JSON encoding, asserted unique, replaced in place, and the new
manual entry is inserted with the file's existing CRLF endings and indent width. It refuses to write
unless the parsed result differs from the parsed input in exactly these three places.

Usage: python _refresh/_add_sources_1226.py [--apply]
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, 'sources.json')

APPLY = '--apply' in sys.argv
raw = io.open(P, encoding='utf-8', newline='').read()
assert raw.count('\r\n') == raw.count('\n'), 'sources.json mixes lone LF with CRLF'
lines = raw.split('\r\n')
IND = None
for l in lines:
    if l.startswith(' ') and l.rstrip().endswith('{') and l.strip() == '"manual": {':
        IND = len(l) - len(l.lstrip(' '))
        break
assert IND == 1, 'unexpected indent for the manual block: %r' % IND
NL = '\r\n'

D = json.loads(raw)
before = json.dumps(D, sort_keys=True, ensure_ascii=False)
known_roots = {r for g in ('auto', 'manual') for e in D[g].values()
               if isinstance(e, dict) for r in (e.get('roots') or [])}
assert 'dqa' not in D['manual'], 'manual.dqa already registered'

# ---------------------------------------------------------------- auto.pcm.note
PCM_ADD = (
    " NID Dec 2026 (read 26-Dec-2026) arrives as `PCM_Cluster_Analytics (1).xls` (exported 10:38, an "
    "HTML table saved as .xls), which the patterns above never match, so it is not a `refresh.py run "
    "--only pcm` pickup: `python _refresh/extract_pcm_dec26.py` then `python _refresh/_apply_1226_data.py` "
    "is the route. It is **district-grain only** - 4 district rows (Waziristan North, Dikhani, Tank, "
    "Waziristan South Upper) plus the workbook's own Total, 1 977 children checked, 1 852 finger-marked "
    "(93.68 %), 125 not marked (54 team did not visit, 42 team visited but missed the child, 23 child "
    "away, 6 refused) - and the `ds` entry says so with `grain:'district'`. No `cv` coverage chain and no "
    "`ad` ADV join is attached to it, because the export holds neither. It is not in `PKX.pcm` either: "
    "that card is UC-grain, so the December round carries no PCM pack row."
)
old_pcm = D['auto']['pcm']['note']
new_pcm = old_pcm + PCM_ADD

# ------------------------------------------------------------- manual.lqas.howto
LQ_OLD = ("Current sources (12-Nov-2026): lqas_2026-11-12_03-03-54.xls (UC, 80 lots) and "
          "lqas_2026-11-12_03-04-02.xls (district, 16 districts), reconciled exactly - 67 pass, "
          "9 intermediate, 4 fail, 157 missed children.")
LQ_NEW = ("Current sources (26-Dec-2026): lqas_2026-12-26_10-38-18.xls (UC, 104 lots) and "
          "lqas_2026-12-26_10-38-25.xls (district, 20 districts), reconciled exactly - 89 pass, "
          "13 intermediate, 2 fail, 160 missed children (21 team did not visit, 75 team visited but "
          "missed the child, 55 child away, 9 refused). They enter through "
          "`python _refresh/extract_lqas.py` then `python _refresh/_apply_1226_data.py`, which also "
          "prepends 'NID DEC 26' to LQM.camps and proves the re-index is lossless: the 920 published "
          "rows must re-appear at ci-1 field for field, and the Nov-26 lots must still re-add to the "
          "PCM.lq row already published for them (80 lots, 67/9/4, 157 missed) - or nothing is written. "
          "Previous sources (12-Nov-2026): lqas_2026-11-12_03-03-54.xls (UC, 80 lots) and "
          "lqas_2026-11-12_03-04-02.xls (district, 16 districts).")
LQ_TAIL = (" NID Dec 2026 is NOT in PKX.lqas: that card is a district-grain pack table and the December "
           "export's pack rows were not rebuilt this round (`patch_lqas_views.py` and `patch_cin_lqtm.py` "
           "were not re-run). The plate reaches the same figures live instead - `cmInit()` rolls the round's "
           "own `LQR` rows up at its `ci` (`decLq`, keyed on INDIC.dn) and merges them through `cinMerge`, "
           "so the plate Total shows 89/13/2 over 104 lots, 85.6 % pass, NT 21, TVBMC 75, NA 55, REF 9 and "
           "LQAS Total Missed 160 without a pack row behind it.")
old_lq = D['manual']['lqas']['howto']
assert old_lq.count(LQ_OLD) == 1, 'lqas current-sources sentence not found verbatim'
new_lq = old_lq.replace(LQ_OLD, LQ_NEW) + LQ_TAIL

# ------------------------------------------------------------------ manual.dqa
DQA = {
    'const': 'DQA',
    'extractor': 'extract_dqa.py',
    'howto': (
        "It is a single const, so `refresh.py run` cannot drive it; `refresh.py inject --const DQA --from "
        "_refresh/out/dqa.json` is the only generic step and this round the card markup had to land with the "
        "payload, so the write went through `python _refresh/_patch_1226_dqa.py` (dry run by default, "
        "--apply writes, CRLF, temp + os.replace, and it aborts if a `const DQA` line already exists). Two "
        "intake grains for the current round: `icm_zero_zero_2026-12-26_10-39-14.xls` (UC-grain score export, "
        "round DEC-26-1) and `icm_zero_zero_2026-12-26_10-39-21.xls` (district-grain band export, same round), "
        "both HTML tables saved as .xls and parsed from <tr>/<td> with html.unescape. NOV-26-1 and SEP-26-1 are "
        "not in those files - they are the 26-Dec read of the dqareport page the owner had open, cached in "
        "_refresh/dqa_harvest_1226.json. Run `python _refresh/extract_dqa.py` (writes out/dqa.json), which "
        "reconciles rather than merges: DEC-26-1's district band counts must reproduce the harvest exactly, and "
        "each round's district bands must re-derive from its own UC overall scores, or the extractor exits "
        "non-zero. Payload = asof/read/src/bands/cmp/rounds/gap/noqa/outofscope/disclosure + d[round, district, "
        "totalUC, bandN x4, bandPct x4] + u[round, district, tehsil, UC, code, score x4, overall]; this read is "
        "3 rounds, 56 UC rows and 25 district rows. Bands are the portal's own cuts (Excellent 100 %, "
        "Satisfactory 95-99.9, Need improvement 90-<95, Poor/flagged <90) and the overall score is the portal's "
        "weighted figure, NOT the mean of the four comparison blocks. A dash means the portal returned nothing "
        "and is never written as 0; `noqa` and `outofscope` carry the rounds the page lists without a scored "
        "table and the rounds outside KP scope, so the card states them instead of rendering an empty round. "
        "Excluded on purpose: the 14 per-item accuracy percentages inside each comparison block (56 cells per "
        "UC) - nothing a reader could cross-check them against is surfaced, so publishing them would imply an "
        "item-level audit trail this read cannot substantiate. No sub-UC field, assessor name or child record "
        "is ingested. The card sits on the Post-campaign tab at sub-view 'b' (var C3SUB) beside the PCM cards "
        "and is called from the end of renderPCM() (dqaSel(); renderDQA();). It is a sampled-UC reading, not a "
        "province-wide one: DEC-26-1 scores 24 UCs, NOV-26-1 20 and SEP-26-1 12, and the deck source rows carry "
        "that caveat next to the figures."
    ),
    'label': 'Reported-form data quality assessment (tally sheet vs Form 2A, 2A vs 2B, 2B vs DEOC, 2B vs IDIMS)',
    'patterns': ['icm_zero_zero_*.xls', 'dqa_harvest_*.json'],
    'portal': 'EOC/NEOC dashboard > analysis > dqareport (https://www.eoc.gov.pk/analysis/dqareport/), read from '
              'the tab the owner already has open - no login is performed and no request is made with the '
              'owner\'s cookies',
    'roots': ['C:\\Users\\HD\\Downloads',
              'C:\\Users\\HD\\Documents\\kp-zero-dose-dashboard\\_refresh'],
}
for r in DQA['roots']:
    assert r in known_roots, 'new root path %s' % r

# ------------------------------------------------------------------ text edits
def swap(old_text, new_text, tag):
    global raw
    o = json.dumps(old_text, ensure_ascii=False)
    n = json.dumps(new_text, ensure_ascii=False)
    assert raw.count(o) == 1, '%s literal not unique (%d)' % (tag, raw.count(o))
    raw = raw.replace(o, n)

swap(old_pcm, new_pcm, 'auto.pcm.note')
swap(old_lq, new_lq, 'manual.lqas.howto')

anchor = ' ' * (IND + 1) + '"epi": {'
assert raw.count(anchor) == 1, 'manual.epi anchor not unique'
inner = json.dumps(DQA, ensure_ascii=False, indent=1).split('\n')
assert inner[0] == '{' and inner[-1] == '}', 'unexpected dumps shape'
entry = [' ' * (IND + 1) + '"dqa": {'] + [' ' * (IND + 2) + l for l in inner[1:-1]] \
        + [' ' * (IND + 1) + '},']
block = NL.join(entry)
assert entry[0] == '  "dqa": {' and entry[-1] == '  },', entry[0]
raw = raw.replace(anchor, block + NL + anchor)

# ------------------------------------------------------------------- re-check
N = json.loads(raw)
assert list(N['manual']) == sorted(N['manual']), 'manual keys no longer sorted'
assert list(N['auto']) == sorted(N['auto']), 'auto keys no longer sorted'
probe = json.loads(json.dumps(N, ensure_ascii=False))
probe['manual'].pop('dqa')
probe['auto']['pcm']['note'] = old_pcm
probe['manual']['lqas']['howto'] = old_lq
assert json.dumps(probe, sort_keys=True, ensure_ascii=False) == before, 'unintended edit in sources.json'
assert len(raw.split('\r\n')) == len(lines) + len(block.split('\r\n'))
assert raw.count('\r\n') == raw.count('\n'), 'line endings drifted'

print('sources.json %d -> %d chars, %d -> %d lines, manual %d -> %d entries'
      % (len(io.open(P, encoding='utf-8', newline='').read()), len(raw), len(lines),
         len(raw.split('\r\n')), len(D['manual']), len(N['manual'])))
print('pcm.note   %d -> %d chars' % (len(old_pcm), len(new_pcm)))
print('lqas.howto %d -> %d chars' % (len(old_lq), len(new_lq)))
print('dqa.howto  %d chars, const %s, extractor %s' % (len(DQA['howto']), DQA['const'], DQA['extractor']))

if not APPLY:
    print('DRY RUN - nothing written. Re-run with --apply.')
    raise SystemExit(0)
tmp = P + '.tmp1226'
with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
    f.write(raw)
os.replace(tmp, P)
print('WROTE %s' % P)
