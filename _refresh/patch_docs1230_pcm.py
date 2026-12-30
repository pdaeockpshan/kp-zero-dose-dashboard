"""Register the 30-Dec-2026 NID Dec-26 PCM read in sources.json and SOURCES.md.

Two files carry this round's provenance and both are edited by raw string swap on a
unique ASCII anchor, never by a JSON re-dump: `sources.json` mixes indent levels (a
round-trip moves 60 characters at `_portal` and re-escapes 22 literal non-ASCII ones),
and `SOURCES.md` is LF-only while `index.html` is CRLF-only, so a shared writer would
corrupt one of them.

Measured inputs for the text below (all re-proved on this build):
  * Downloads/PCM.xlsx 12,430 B, md5 9784b4858735d2819d41016f44324bd4, 38 UC rows.
  * Downloads/lqas_2026-12-30_10-26-22.xls 167,290 B, md5 f2eef8cd097edad93684e6fd618bc296
    - identical to the 26-Dec lqas_2026-12-26_10-38-18.xls already installed.
  * PCM.r 6,707 -> 6,741 rows; 38 nulls per unmeasured column, all of them di=14.
  * _refresh/out/pcm.json is 14 datasets / 6,703 rows against the page's 15 / 6,741, and
    patch_ms_pcm_pack.py writes that file over const PCM whenever the two differ - so the
    December block has exactly one way of vanishing on its own, recorded as a hazard rather
    than quietly left out of the provenance.

Each pair is applied only when its NEW text is absent, so the script can be re-run after a
partial pass; sources.json is re-parsed before it is written.

Usage: python _refresh/patch_docs1230_pcm.py [--write]
"""
import argparse
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON = os.path.join(BASE, '_refresh', 'sources.json')
MD = os.path.join(BASE, '_refresh', 'SOURCES.md')

PCM_OLD = (
    "It is not in `PKX.pcm` either: that card is UC-grain, so the December round carries "
    "no PCM pack row."
)
PCM_NEW = (
    "NID Dec 2026 was re-filed at UC grain on 30-Dec-2026 from `PCM.xlsx` (sheet `PCM`, "
    "exported 10:32, 12 430 B, md5 `9784b4858735d2819d41016f44324bd4`): 38 per-UC rows in "
    "the same 4 districts (DIKHAN 16, WAZIR-N 14, TANK 3, WAZIR-S Upper 5), no Total row, "
    "each row asserted to read `NID DEC 26` / `KP`. That is the same post-campaign read the "
    "26-Dec workbook carried, opened up to the rows behind its four district lines, so "
    "`python _refresh/patch_pcm_uc1230.py` treats it as a grain upgrade and refuses to write "
    "unless the 38 rows re-add to the four district rows on all seven measures and to the "
    "Dec-26 `PCM.tr` after-campaign row (1 977 checked / 1 852 finger-marked / 125 missed). "
    "The `ds` entry loses `grain:'district'` and reads `2026-12-30 - 38 UCs in 4 districts`; "
    "`PCM.tc`, `tr`, `lq`, `cv` and `ad` are untouched. Five rows carry the EPI register's own "
    "tehsil spelling instead of the export's (LADHA/SARAROGHA/SARWEKAI -> Ladha/Sararogha/"
    "Sarwekai, case-only) because `fTeh`/`ucOK()` match the register, and an uppercase label "
    "would make a Tehsil pick silently drop the row. Only the seven after-campaign count "
    "columns are filed, so the other 15 joined cells are stored `null` and read as a dash: "
    "clusters, households, zero dose found, fake finger marks, the spot-check pairs and the "
    "recall pair. `FM %` and `Missed %` stay computed from the columns the export does file. "
    "`PKX.pcm` still carries no December row: the pack's PCM card draws the cluster/household/"
    "spot-check columns this export does not file, so a row there would print a near-empty "
    "table rather than a finer version of the same read."
)
# Measured, not assumed: _refresh/out/pcm.json is 14 datasets / 6,703 rows while const PCM is
# 15 / 6,741, and the only page-only dataset is ds[14].  patch_ms_pcm_pack.py writes the
# extractor file over the const whenever the two differ, so a future run of it is the one way
# this block disappears without anyone touching it.
PACK_OLD = (
    "`PKX.pcm` still carries no December row: the pack's PCM card draws the cluster/household/"
    "spot-check columns this export does not file, so a row there would print a near-empty "
    "table rather than a finer version of the same read."
)
PACK_NEW = PACK_OLD + (
    " **Out-of-band, and it has to stay that way.** The file matches none of this entry's "
    "patterns (`PCM - *.xlsx` and `PCM *.xlsx` both need something after `PCM`), so "
    "`refresh.py run --only pcm` never sees it and `_refresh/out/pcm.json` still holds 14 "
    "datasets / 6 703 rows against the page's 15 / 6 741 - ds[14] is the only page-only entry. "
    "`patch_ms_pcm_pack.py` swaps `const PCM` from that file wholesale whenever the two differ, "
    "so the next run of it drops the December block unless the extractor is given the workbook "
    "or the block is re-installed behind it. `patch_pcm_uc1230.py` cannot undo it either: it "
    "asserts the district-grain entry it replaced, so it is a one-shot, not a reinstaller."
)
LQ_OLD = (
    "so the plate Total shows 89/13/2 over 104 lots, 85.6 % pass, NT 21, TVBMC 75, NA 55, "
    "REF 9 and LQAS Total Missed 160 without a pack row behind it."
)
LQ_NEW = (
    "so the plate Total shows 89/13/2 over 104 lots, 85.6 % pass, NT 21, TVBMC 75, NA 55, "
    "REF 9 and LQAS Total Missed 160 without a pack row behind it. Re-checked on 30-Dec-2026: "
    "the round's re-download `lqas_2026-12-30_10-26-22.xls` (167 290 B) is byte-identical to "
    "the `lqas_2026-12-26_10-38-18.xls` already installed (both md5 "
    "`f2eef8cd097edad93684e6fd618bc296`), and no district summary newer than "
    "`lqas_2026-12-26_10-38-25.xls` exists on disk, so `extract_lqas.py` was not re-run, "
    "`LQR`/`LQM` were not touched and every published LQAS figure stands unchanged."
)

GAP_OLD = (
    "- UC-grain NID Dec-2026 coverage is not compiled, so the round cannot enter `NOVUC`-style "
    "UC views; the DQA card shows only the sampled UCs; and the PCM read covers 4 of 37 districts. "
    "A December UC-grain export would let `PKX.pcm`, `PKX.lqas` and the plate carry the round the "
    "way November does."
)
GAP_NEW = (
    "- UC-grain NID Dec-2026 coverage is not compiled, so the round cannot enter `NOVUC`-style "
    "UC views; the DQA card shows only the sampled UCs. The PCM read is UC-grain since 30-Dec-2026 "
    "(38 UCs) but still covers 4 of 37 districts, and it files only the seven after-campaign count "
    "columns, so `PKX.pcm`, `PKX.lqas` and the plate still carry November rather than December - "
    "a December export with the cluster/household/spot-check columns would close that."
)

NS_OLD = (
    "`preview.html` and `public/index.html` are still 29,946,081 B and the internal build "
    "30,116,053 B — all three are\n"
    "the 29-Dec compliance build. The master is 30,023,032 B. Nothing was committed, "
    "`push_master.py` was not run, and no\n"
    "Pages deploy was touched, because the owner has not typed the publish words for this round."
)
NS_NEW = (
    "This section was written while the round sat master-only: the owner had not yet typed the "
    "publish words. It shipped on 30-Dec-2026 in the push that carried the NID Dec-26 PCM "
    "UC-grain read (*The 30-Dec PCM round* below), which is the round those words arrived for. "
    "So the detailed-analysis work and the PCM ingest went out together on one master file, and "
    "that was said to the owner before the push rather than after it."
)

PCM_ROW_OLD = "never typed. **Not in `PKX.pcm`** - see the `ms` row. |"
PCM_ROW_NEW = (
    "never typed. **Not in `PKX.pcm`** - see the `ms` row. "
    "**NID Dec-2026 re-filed at UC grain (read 30-Dec-2026):** `Downloads/PCM.xlsx` "
    "(sheet `PCM`, exported 10:32, md5 `9784b4858735d2819d41016f44324bd4`) carries the same "
    "post-campaign read as 38 per-UC rows in those same 4 districts - DIKHAN 16, WAZIR-N 14, "
    "TANK 3, WAZIR-S Upper 5 - with no Total row, installed by "
    "`python _refresh/patch_pcm_uc1230.py --write`. It is a **grain upgrade, not a numeric "
    "refresh**: the script refuses to write unless the 38 rows re-add to the four district rows "
    "on all seven measures and to `PCM.tr`'s Dec-26 after-campaign row, so 1 977 / 1 852 / 125 "
    "and the 93.68 % stand exactly where the 26-Dec read left them. The `ds` entry drops "
    "`grain:'district'` and reads `2026-12-30 · 38 UCs in 4 districts`, which is what unlocks the "
    "Tehsil and UC filters on the Monitoring tab (`monCollect()` no longer sets `blocked`), the "
    "picker's `UCs` suffix, the deck's `UC grain` label, the UC branch of the CSV header, and - "
    "newly - the WPV1 case profile, whose join keys on `a[4]` and saw `''` in every district row. "
    "`PCM.r` goes 6,707 → 6,741 rows, `PCM.ds` stays 15 entries, and `tc` / `tr` / `lq` / `cv` / "
    "`ad` are untouched. **Still not in `PKX.pcm`**, and for a new reason: the export files only "
    "the seven after-campaign count columns, so the pack's cluster / household / spot-check "
    "measures are absent and their 15 joined cells are stored `null` (dash, never 0). See "
    "*The 30-Dec PCM round* below. |"
)

LQ_ROW_OLD = (
    "both read `LQM.camps` / `PCM.lq`, so the new round appears at its head with its own read date. |"
)
LQ_ROW_NEW = (
    "both read `LQM.camps` / `PCM.lq`, so the new round appears at its head with its own read date. "
    "**30-Dec-2026 re-download moved nothing:** `lqas_2026-12-30_10-26-22.xls` (167 290 B) is "
    "byte-identical to the installed `lqas_2026-12-26_10-38-18.xls` (both md5 "
    "`f2eef8cd097edad93684e6fd618bc296`) and no district summary newer than "
    "`lqas_2026-12-26_10-38-25.xls` is on disk, so `LQR` / `LQM` were left alone and the published "
    "LQAS figures stand. |"
)

PACK_SEC = """### The one way this block disappears by itself

The December read lives **only** in `index.html`, not in the PCM extractor's output. Measured on
this build: `_refresh/out/pcm.json` carries 14 datasets / 6 703 rows; the page carries 15 / 6 741,
and `ds[14]` - the 38 UC rows - is the only entry the extractor file does not have. That is expected,
because the source file names decide it: `PCM.xlsx` matches neither `PCM - *.xlsx` nor `PCM *.xlsx`
(both require something after `PCM`), and `PCM_Cluster_Analytics (1).xls` matches none of them, so
`refresh.py run --only pcm` never sees either December export.

The hazard is `patch_ms_pcm_pack.py`. It loads `out/pcm.json` and, at index time, does
`if old_pcm != pay: swap_const(t, 'PCM', pay)` - a wholesale write, not a merge. So the next time
anyone runs it for a future PCM round, `const PCM` silently returns to 14 datasets, the December
card loses all 38 rows, and nothing in that script complains, because the December block is not
part of its world. `patch_pcm_uc1230.py` is not the reinstaller either: it asserts the
district-grain entry it replaced (`grain:'district'`, `u == 4`, four tail rows), so it is a
one-shot and now refuses to run.

Recorded here rather than fixed here: the round the owner asked for is the ingest, not a refactor of
the pack patcher. The options, in the order that keeps the assertions honest, are to teach
`extract_pcm.py` the December layout so `out/pcm.json` carries the block, or to re-apply a
December-install step after every `patch_ms_pcm_pack.py` run.

"""
# Tail of the defect subsection, so the hazard note lands between the fix and the verification.
SEC_TAIL = ("latent defect the new rows would have been the first to reach, not a published "
            "figure being rewritten.\n")
SEC_HEAD = '## The 30-Dec PCM round: the same December read at UC grain'

SECTION = """

## The 30-Dec PCM round: the same December read at UC grain, and an LQAS re-download that moved nothing (2026-12-30)

The owner's ask was open-ended - *"check PCM and LQAS files downloaded in C:/downloads for NID
DEC-2026 kindly incorporate it and publish changes"*. Two files arrived on 30-Dec-2026:
`PCM.xlsx` (12 430 B, mtime 10:32) and `lqas_2026-12-30_10-26-22.xls` (167 290 B, mtime 10:29).
They went in differently, and the difference is the whole round.

### LQAS: identical bytes, so nothing to incorporate

`certutil -hashfile` puts both 30-Dec LQAS reads and the 26-Dec one already installed on the same
digest - `f2eef8cd097edad93684e6fd618bc296` at 167 290 B - and the round's district partner on disk
is still `lqas_2026-12-26_10-38-25.xls`. `extract_lqas.py` was therefore not re-run: the payload
cannot be refreshed from a file the page already holds, and re-running it would only add a second
read date over the same 104 lots. **The published LQAS figures stand unchanged** (89 pass /
13 intermediate / 2 fail, 160 missed children, 85.6 % pass), and that was said plainly rather than
letting a PCM-only diff imply the whole post-campaign block had moved.

### PCM: a grain upgrade, checked as one

`PCM.xlsx` is not fresher data. It is the same post-campaign monitoring read the 26-Dec
`PCM_Cluster_Analytics (1).xls` carried, exported at the level underneath: 38 UC rows instead of
4 district rows plus the workbook's own Total. Because "nothing moved numerically" is a claim the
build has to prove rather than a hope, `patch_pcm_uc1230.py` reads the page's own payload out of
`index.html` (`json.JSONDecoder().raw_decode`, never a regex) and aborts unless:

- all 38 rows carry `NID DEC 26` in `Camp Name` and `KP` in `Province`;
- every row satisfies both identities - `fm + ms == chk` and `nt + tv + na + rf == ms`;
- each district's UC rows re-add to the row the page already prints on all seven measures
  (WAZIR-N 638/539/99/51/35/11/2, DIKHAN 973/963/10/0/3/6/1, TANK 169/166/3/0/2/0/1,
  WAZIR-S Upper 197/184/13/3/2/6/2), and the whole file re-adds to `PCM.tr`'s Dec-26
  after-campaign row - **1 977 checked / 1 852 finger-marked / 125 missed, 93.7 % FM**;
- all 38 UC names resolve to a `const ZD` code with no duplicate and no miss, the division agrees
  with the register on every row, and the export's tehsil matches the register's.

Only then does it rewrite `PCM.ds[14]` - dropping `grain:'district'`, reading
`2026-12-30 · 38 UCs in 4 districts` - and swap the 4 tail rows for 38 UC rows
(`PCM.r` 6,707 → 6,741, `PCM.ds` still 15 entries). `tc`, `tr`, `lq`, `cv` and `ad` stay byte-for-byte.

### What the finer grain actually unlocks on the page

The grain flag is load-bearing, not cosmetic, and each surface was read before writing:

- `monCollect()` sets `blocked = district && !!(fTeh.value || fUC.value || UCSEL)`, so a district-grain
  December dataset **empty the whole card** under any Tehsil or UC pick. At UC grain the filters work.
- the picker suffix, the deck label and the CSV header all branch on
  `d.grain === 'district'` - three places that described a 4-row file and now describe a 38-row one.
- the WPV1 case profile joins PCM on `String(a[4]) !== String(code)`, and `a[4]` was `''` in every
  district row, so December could never reach a UC's profile.
- **the tehsil spelling is a silent filter.** `fTeh`/`ucOK()` test against the register, so the rows
  carry the register's own label. 5 of 38 rows needed it (LADHA/SARAROGHA/SARWEKAI →
  Ladha/Sararogha/Sarwekai) - all case-only, proved by normalising both sides - because the register
  keeps `WAZIR-S Upper` in mixed case while the portal export shouts.

### The defect this exposed before publishing: an unmeasured column drawn as 0

The Dec-26 export files seven of the 22 measure columns. The other 15 are stored `null`, which is how
`F()` and `PC()` are built to render them - a dash. But the WPV1 case-profile join read them as
`cl:a[5]||0`, so the first rows in the payload that are UC-grain **and** blank were December's: the
profile table, its Excel sheet and its fact rows would have published `Clusters 0 / HH 0 / ZD found 0`.

That is the owner's standing rule - an absent register reads as a dash or as no rows, never as a zero -
so the fix shipped with the data rather than after it. `patch_pcm_profile.py` replaces the 15 `||0`
coercions with a `pmNum` helper and recomputes the ratios only where the numerator exists:
`fmp`/`msp` still come from `chk`/`fm`/`ms` the export does file, `rcp` returns null with no
numerator. Proven before it was called a fix: of the 14 UC-grain datasets already in `PCM.r`, exactly
0 rows carry a null in any of the 15 joined cells; all 38 nulls per column are `di=14`. So this is a
latent defect the new rows would have been the first to reach, not a published figure being rewritten.

### Verified on the patched master

Browser probes on the reloaded `file:///…/index.html`, one re-rendering action per call:

- Monitoring tab (`c3Sub('b')` first - `fPCM` lives in the hidden `#c3B` pane, and driving it while it
  is display:none is why an earlier round saw `PMS:-1` with 0 options): the picker lists
  `NID Dec 2026 · PCM · after campaign · UC detail` at 38 UCs with **no** duplicate district-grain
  December entry; a Tehsil and then a UC pick return rows instead of the "District-grain monitoring is
  excluded" notice; the ranking table carries the UC code, the register's tehsil spelling and the UC
  criteria; the Total row is labelled at its own roll-up level; the CSV header comes from the UC branch
  with the unmeasured columns **blank, not 0**; the deck reports `UC grain` and `district:false`.
- Campaign-level figures unchanged, as they must be: `S` = 1 977 / 1 852 / 125 / 54 / 42 / 23 / 6,
  FM 93.7 %, trend points `Dec 26 → 93.7` (fm1) and `Dec 26 → 91` (rec_tr).
- WPV1 case profile, WAZIR-S Upper / Sararogha / Bangi Wala (code 36603008): the post-campaign table
  prints dashes for Clusters, Households, Recall % and Zero-dose found with `48` checked, `83.3 %` FM
  and `16.7 %` missed at that UC. `csvDownload` and `xlWrite` were stubbed to capture the payloads
  without writing files - the Monitoring rows are `""`/`null`, never `0` - and the deck builder ran to
  12 slides with an empty console.
- Gate: `index.html 30,028,362 bytes md5 7c40bb58ac LF 35,565 CRLF 35,565 / blocks 14 failures 0 /
  TRIG asof 2026-12-29 uc 472 tables 6 totals match / GATE PASS`.

### Carried by the same push

The detailed-analysis round (*The 30-Dec detailed-analysis round* above) was already sitting in this
same `index.html` when the PCM ingest was written, so one master file means one push: the owner's
"publish changes" clears both. That was stated to the owner before the push, not discovered in the
diff afterwards, and the detailed-analysis section's *Not synced, not published* note was rewritten to
record where it actually landed.

### Still open after this round

- December PCM is UC-grain but only for 38 UCs in 4 of 37 districts, and it files seven measure
  columns. The cluster / household / spot-check / recall measures stay dashes, so `PKX.pcm`,
  `PKX.lqas` and the Campaign indicators plate still show November as the December-comparable round.
- UC-grain NID Dec-2026 coverage is still not compiled, so the round cannot enter `NOVUC`-style UC
  views and the DQA card stays limited to the sampled UCs.
- Two pre-existing wording slips found while verifying and deliberately left alone: `pcmNote` prints
  "1 districts" / "1 UCs" for a single-value scope, and the profile deck's bullet calls `O.pm[0]`
  "Latest" although `pm` is pushed in `PCM.r` order. Both are labels, not figures; they move on request.
"""


def apply(text, pairs, label):
    # Idempotent per pair: a replacement whose NEW text is already in the file is skipped, so the
    # script can be re-run after a partial pass (this round was written in two sittings).
    for old, new in pairs:
        if new in text:
            print('skip %s: already applied - %s' % (label, new[:56].replace('\n', ' ')))
            continue
        n = text.count(old)
        if n != 1:
            raise SystemExit('ERR %s: anchor found %d times, expected 1: %r' % (label, n, old[:70]))
        text = text.replace(old, new, 1)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    jraw = open(JSON, 'rb').read()
    jtxt = jraw.decode('utf-8')
    jtxt = apply(jtxt, [(PCM_OLD, PCM_NEW), (PACK_OLD, PACK_NEW), (LQ_OLD, LQ_NEW)], 'sources.json')

    mraw = open(MD, 'rb').read()
    mtxt = mraw.decode('utf-8')
    # Guarded by the heading, not by the block: two of the pairs above edit text *inside* this
    # section, so any whole-block test stops matching as soon as one of them lands, and the next
    # run would append a second copy of the round.
    assert SECTION.count(SEC_HEAD) == 1, 'the section marker must address exactly one heading'
    had_section = SEC_HEAD in mtxt
    mtxt = apply(mtxt, [(PCM_ROW_OLD, PCM_ROW_NEW), (LQ_ROW_OLD, LQ_ROW_NEW),
                        (GAP_OLD, GAP_NEW), (NS_OLD, NS_NEW),
                        (SEC_TAIL, SEC_TAIL + PACK_SEC)], 'SOURCES.md')
    if not had_section:
        mtxt = mtxt.rstrip('\n') + '\n' + SECTION
    assert mtxt.count(SEC_HEAD) == 1, 'SOURCES.md must end this round with exactly one section'

    json.loads(jtxt)

    print('DRY sources.json %d -> %d bytes' % (len(jraw), len(jtxt.encode('utf-8'))))
    print('DRY SOURCES.md %d -> %d bytes' % (len(mraw), len(mtxt.encode('utf-8'))))
    if not a.write:
        return
    for path, txt, crlf in ((JSON, jtxt, True), (MD, mtxt, False)):
        body = txt.replace('\r\n', '\n')
        if crlf:
            body = body.replace('\n', '\r\n')
        else:
            assert '\r' not in body, path
        data = body.encode('utf-8')
        tmp = path + '.pcm1230.tmp'
        with open(tmp, 'wb') as f:
            f.write(data)
        os.replace(tmp, path)
        b = open(path, 'rb').read()
        print('OK %s %d bytes CRLF %d lone-LF %d'
              % (os.path.basename(path), len(b), b.count(b'\r\n'), b.count(b'\n') - b.count(b'\r\n')))


if __name__ == '__main__':
    main()
