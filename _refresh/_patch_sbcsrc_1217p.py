"""Register the 17-Dec 22:19 SBC read in _refresh/sources.json, proving no other entry moves.

sources.json is a single hand-maintained registry whose formatting is load-bearing: the file round-trips
byte-for-byte through json.dumps(indent=1), so the edit goes through parsed strings and re-dumps with the
same settings rather than regex over the raw text. Every entry is hashed before and after; exactly one
(manual.sbc) may change.
"""
import hashlib
import json
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'sources.json'

HOWTO_OLD = """then --apply: it runs extract_sbc.validate() on the payload first, then rewrites only the marked SBC \
MODULE PANE and SBC MODULE SCRIPT blocks in the master index.html (idempotent, keeps pure CRLF, never \
touches another payload or the stamp). That one is the section builder, so a later data re-read must NOT \
replay it: it would rebuild the pane and undo patch_sbcdeck_1216.py's deck bridge. A refresh of the same \
workbook swaps only the const SBC={...} literal by brace span, which is what \
patch_leftover_transit_1216d.py did for the 16-Dec 22:50 read and _patch_ctran_sbc_1217.py did for the \
17-Dec 10:57 one - it runs extract_sbc.validate() first, asserts the embedded text equals its own \
json.dumps serialization (so it is not guessing the shape), asserts the 26 tabs it is not installing are \
identical as ordered lists, refuses to write if any consumer line carries a hardcoded figure, dry-runs by \
default and lands through a temp file + os.replace."""

HOWTO_NEW = """then --apply: it runs extract_sbc.validate() on the payload first, guards the intake against losing \
records the master already publishes, and writes. On a FIRST install it inserts the marked SBC MODULE PANE \
and SBC MODULE SCRIPT blocks into index.html; once the section exists it swaps ONLY the const SBC={...} \
literal by brace span (dashpatch.payload_span) and touches no other byte - it also asserts the deck bridge \
(window.SBCAGG, sbcDeckData) is still present before writing, and refuses the swap if it is not. Both \
branches keep pure CRLF, never write another payload or the stamp, and land through a temp file + \
os.replace. The literal-only re-read used to be a one-off script each round \
(patch_leftover_transit_1216d.py for the 16-Dec 22:50 read, _patch_ctran_sbc_1217.py for the 17-Dec 10:57 \
one) and is now built in, because replaying the block route on a re-read rebuilds the pane from \
_refresh/sbc_block.html and silently deletes whatever was hand-built after that template was cut - on \
17-Dec the candidate lost the hub-alarm statement, the bSBC badge/tab-init line and the hhSBC home row. \
guard() reads the published const back out of the master bytes with dashpatch.get_payload and aborts when a \
campaign drops to zero rows or shrinks unless the owner names that campaign on --allow-shrink: a GViz read \
taken while the sheet has a filter applied is a legal shape that passes validate(), so this is the only \
tripwire for it."""

NOTE_NEW = """17-Dec 22:19 read is what the page publishes now: 27 tabs, 3,145 rows, installed by \
python _refresh/patch_sbc.py (dry run first) after --apply. Diffed against the read it replaced \
(2026-12-17T10:57:56, 3,141 rows) on the geography+numbers tuple rather than the ':q' ordinal, because a \
mid-tab insert shifts every later id and fakes a hundred new rows: 26 tabs are identical in both row count \
and every numeric sum, and only 2026-12-nid moved - 149 -> 153 records. Those 4 are genuinely new Security \
barrier rows (KHYBER/Bara/MASTAK, KHYBER/Tirah Maidan with no UC code, KURRAM Central/CHINARAK, KURRAM \
Central/MANATOO), so the tab's mix is Boycott 96 / Security 51 / HR 3 / Other 3 and KP-wide Security goes \
1,995 -> 1,999 while every other reason category holds. Six existing records were restated in place, all on \
status: DIKHAN/Kulachi/MADDI, TANK/MULAZAI, WAZIR-N/DATTA KHEL 3 and WAZIR-S Upper/Sararogha Wacha Khura to \
Resolved, WAZIR-N/MIRAN SHAH 3 to Partially resolved, TANK/SHEIKH UTTAR back to Not resolved. That is why \
the tab now reads 120 not resolved / 8 partially / 25 resolved from 118 / 10 / 21: 4 new rows plus 4 net \
closures. Its numbers moved too - target 394,366 -> 396,183, covered 4,168 on 34 rows -> 5,670 on 39, \
Final Still missed 390,139 -> 390,437, Still after NA & Ref 342,487 -> 341,799, Still NA 59 -> 72, refusal \
0 -> 4, households 109,016 -> 109,370 - and because nothing else changed, every KP-wide delta equals the \
NID tab's: 4,588,481 -> 4,590,298 target, 830,204 -> 831,706 covered, 2,789,532 -> 2,789,830 missed, status \
1,547/342/1,226/26 -> 1,549/340/1,230/26 not resolved / partial / resolved / blank. NID Dec-26 geography: \
14 districts, 37 tehsils, 146 rows carrying a UC code over 145 distinct codes (9 without), 123 distinct UC \
names. The home alarm reads 120 barriers not resolved / 114 with no outcome entered. \
One column was relabelled rather than added: the tab's column U now reads "Still Leftover" where every other \
tab says "Final Still missed". It is the same slot - all 153 cells equal target - covered - Still NA - \
Still Ref - so extract_sbc.py aliases it ("missed": ("Final Still missed", "Still Leftover")) and follows \
the series rather than the wording; --self-test still passes. \
The earlier candidates on the same edit were refused, not installed: the 13:27 and 13:33 captures came \
back at 2,338-2,352 rows and the 14:52 and 19:57 ones at 2,503 over the same 27 tabs, four 2026 tabs \
collapsed to 1-27 rows each (2026-02-nid 186 -> 1, 2026-09-snid 169 -> 2, 2026-05-snid 162 -> 4, \
2026-04-nid 155 -> 27) - a narrowed selection over 638 records, not an owner deletion. guard() stopped \
every one of them and no --allow-shrink was offered or needed; the 22:19 read is the first that came back \
complete. The 21:53 header sweep across all 31 readable tabs (_sbc_hdrsweep_1217t.txt) is what located the \
cause of the confusion, the column U relabel on NID Dec 26, and _sbc_u_probe_1217t.txt is the proof that \
its 153 cells satisfy target - covered - NA - Ref rather than being a new measure. \
The block route was found stale a second time on this round and removed from the re-read path: \
_refresh/sbc_block.html had fallen behind the master again (the 21:40 hub-alarm round was hand-built after \
its last capture), so a --apply through it would have deleted that UI while printing the same clean build \
line. _sbc_recap_1217v.py re-captured it from the master's marker blocks only after proving byte-exact \
idempotence (the file is now 235,413 chars / 235,641 bytes; the copy it replaced 234,669 chars / \
234,895 bytes, kept as _bak_sbc_block_before_recap_20261217_222247.html, and the 15-Dec \
template behind that as _bak_sbc_block_before_1217r.html), and patch_sbc.py's re-read branch now swaps the \
literal alone so no future intake depends on the template being current. Nothing in this round touched REFC \
(const REFC still 2026-12-15T20:08:37, 1,124 rows over 3 campaigns - the refusal-cluster workbook was not \
restated today) or the transit register. """

NOTE_ANCHORS = [
    ("Embedded read 2026-12-17T10:57:56+05:00 - 3,141 rows over 33 audit entries and 12 standing notes, "
     "against 3,116 in the 15-Dec 14:17 read. Only one tab moved: 26 tabs are byte-identical",
     "The 10:57 read then carried 3,141 rows over 33 audit entries and 12 standing notes, against 3,116 in "
     "the 15-Dec 14:17 read. Only one tab moved at that point: 26 tabs are identical"),
    ("The 17-Dec read is what sits in the file now: the same 3,141 rows and the same 27 tabs, with only "
     "two rows moved - 2026-12-nid:q148 and :q149, both MANSEHRA / Balakot, re-coded by the owner from "
     "Unclassified to Other.",
     "Within that 3,141-row state two records were also restated in place, and both are still in the "
     "payload today: 2026-12-nid:q148 and :q149, both MANSEHRA / Balakot, re-coded by the owner from "
     "Unclassified to Other."),
    ("_resync_sbcblock_1217r.py regenerated the template from the marker blocks in the master (234,144 "
     "chars, stale copy kept as _bak_sbc_block_before_1217r.html) and proves the route lossless by "
     "idempotence: build() on the published payload returns index.html byte-for-byte, so the next data "
     "re-read changes only const SBC.",
     "_resync_sbcblock_1217r.py regenerated the template from the marker blocks in the master (234,144 "
     "chars, stale copy kept as _bak_sbc_block_before_1217r.html) and proved the route lossless by "
     "idempotence at that moment - which is the whole lesson: a template is only current until the next "
     "hand-built view, so the re-read path no longer uses it."),
]


def main():
    def digest(group, k, v):
        blob = json.dumps([group, k, v], sort_keys=True).encode('utf-8')
        return '%s.%s' % (group, k), hashlib.sha256(blob).hexdigest()[:12]

    def entries(obj):
        return [digest(g, k, v) for g in obj if isinstance(obj[g], dict) for k, v in obj[g].items()]

    raw = SRC.read_text(encoding='utf-8')
    data = json.loads(raw)
    before = dict(entries(data))

    sbc = data['manual']['sbc']
    assert HOWTO_OLD in sbc['howto'], 'howto anchor not found'
    sbc['howto'] = sbc['howto'].replace(HOWTO_OLD, HOWTO_NEW, 1)
    for old, new in NOTE_ANCHORS:
        assert sbc['note'].count(old) == 1, ('note anchor', old[:70], sbc['note'].count(old))
        sbc['note'] = sbc['note'].replace(old, new, 1)
    assert sbc['note'].startswith('17-Dec 19:57 GViz re-read held'), 'note lead changed shape'
    sbc['note'] = NOTE_NEW + sbc['note']

    after = dict(entries(data))
    assert set(after) == set(before), 'entry names changed'
    moved = sorted(k for k in before if before[k] != after[k])
    assert moved == ['manual.sbc'], 'entries changed: %s' % moved
    assert len(before) == len(after) == 58, (len(before), len(after))

    out = json.dumps(data, indent=1, ensure_ascii=False)
    tail = '\n' if raw.endswith('\n') else ''
    assert json.loads(out + tail) == data
    SRC.write_text(out + tail, encoding='utf-8', newline='')
    assert SRC.read_text(encoding='utf-8') == out + tail, 'sources.json did not round-trip'
    print('entries hashed: %d, changed: %s' % (len(before), moved))
    print('howto %d -> %d chars, note %d -> %d chars' % (
        len(json.loads(raw)['manual']['sbc']['howto']), len(sbc['howto']),
        len(json.loads(raw)['manual']['sbc']['note']), len(sbc['note'])))
    print('Wrote %s (%d B)' % (SRC, SRC.stat().st_size))


if __name__ == '__main__':
    main()
