# -*- coding: utf-8 -*-
"""Install the 17-Dec-2026 special approved transit (CTRAN) and leftovers (SBC) reads.

Both reads were taken before this module ran and diffed against the embedded payloads by
_refresh/_ctran_cmp_1217.py and _refresh/_sbc_cmp_1217.py. What moved:

  CTRAN  read 2026-12-16 -> 2026-12-17. The approved-teams register is byte-identical (19 district
         lines, 618 teams, 1,236 members), the spot tab keeps 560 rows in the same order with the same
         531 spot identities, and days 1-3 are unchanged. Seven Hangu spots gain day 4 and 5 and
         D.I. Khan Bannu Road gains day 5, so filed children go 92,643 -> 92,949. This is an extension
         of the live round, not a restatement of a closed day.
  SBC    read 2026-12-16T22:50:48+05:00 -> 2026-12-17T10:57:56+05:00. 27 tabs, 3,141 rows, ids
         unchanged. Two NID Dec-26 Mansehra rows (q148 Balakot Khika, q149 Balakot Khuzaira) move
         from Unclassified to Other, which drops unknown_category.why=2 from that tab's audit note.
         Every coverage, status and geography aggregate stays put.

Nothing here types a figure into prose: both surfaces derive their cards, maps, tables and captions at
runtime from the payload, so the only edits are the two literals. The module is dry-run by default.
"""
import io
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.normpath(os.path.join(HERE, "..", "index.html"))
CT_JSON = os.path.normpath(os.path.join(HERE, "out", "ctran_1217.json"))
CT_BLOCK = os.path.normpath(os.path.join(HERE, "out", "ctran_block_1217.js"))
SBC_JSON = os.path.normpath(os.path.join(HERE, "out", "sbc.json"))
SBC_BASE = os.path.normpath(os.path.join(HERE, "out", "sbc_1216base.json"))

OLD_CT_READ = "2026-12-16"
NEW_CT_READ = "2026-12-17"
OLD_SBC_READ = "2026-12-16T22:50:48+05:00"
NEW_SBC_READ = "2026-12-17T10:57:56+05:00"

# --------------------------------------------------------------------- transit payload
ct = json.load(io.open(CT_JSON, encoding="utf-8"))
BLOCK = io.open(CT_BLOCK, encoding="utf-8", newline="").read().replace("\r\n", "\n").rstrip("\n")
assert BLOCK.startswith("const CTRAN={read:'%s'," % NEW_CT_READ) and BLOCK.endswith("};")
assert "\r" not in BLOCK
assert ct["read"] == NEW_CT_READ, ct["read"]
assert "undefined" not in BLOCK and "NaN" not in BLOCK
assert len(ct["reg"]) == 19 and sum(x[1] for x in ct["reg"]) == 618 and sum(x[2] for x in ct["reg"]) == 1236
sp = ct["spots"]
assert len(sp) == 560 and BLOCK.count("\n  [") == len(sp) + (len(ct["reg"]) + 2) // 3
cell = lambda r, k: r[6][k] if k < len(r[6]) else None
dsp = [sum(1 for r in sp if cell(r, k) is not None) for k in range(5)]
dtot = [sum(cell(r, k) or 0 for r in sp) for k in range(5)]
assert dsp == [472, 471, 446, 159, 119], dsp
assert dtot == [37133, 27784, 24745, 2471, 816], dtot
assert max(len(r[6]) for r in sp) == 5, "latest filed day is not 5"
filed = [r for r in sp if r[6]]
assert len(filed) == 473 and sum(r[5] for r in filed) == 549, (len(filed), sum(r[5] for r in filed))
assert sum(v for r in filed for v in r[6] if v) == 92949 == ct["filed"], "filed children mismatch"
assert sum(r[5] for r in sp) == 650 == ct["teams"], "spot-tab teams %d" % sum(r[5] for r in sp)
assert ct["audit"]["districts"] == 19 and len({r[0] for r in sp}) == 19
tot = lambda r: sum((v or 0) for v in r[6])
groups = {}
for r in sp:
    groups.setdefault((r[0], r[2], r[3]), []).append(r)
dup = {k: v for k, v in groups.items() if len(v) > 1}
assert len(dup) == 29 and all(len(v) == 2 for v in dup.values()), len(dup)
overlap = sum(sum(sorted((tot(r) for r in v), reverse=True)[1:]) for v in dup.values())
assert overlap == 982, "double-filed children %d" % overlap

base = json.load(io.open(os.path.join(HERE, "out", "ctran.json"), encoding="utf-8"))
assert base["read"] == OLD_CT_READ and len(base["spots"]) == 560
assert [r[:6] for r in base["spots"]] == [r[:6] for r in sp], "the spot tab reordered or renamed a row"
assert sum(tot(r) for r in base["spots"]) == 92643
changed = [i for i in range(560) if base["spots"][i][6] != sp[i][6]]
assert len(changed) == 8, changed
for i in changed:
    o, n = base["spots"][i][6], sp[i][6]
    assert n[:len(o)] == o, "day %d restated instead of extended: %r -> %r" % (i, o, n)
    assert len(n) > len(o) and all(v is not None for v in n[len(o):]), n
print("transit payload OK: 8 rows extended, filed 92643 -> 92949")

# --------------------------------------------------------------------- leftovers payload
sb = json.load(io.open(SBC_JSON, encoding="utf-8"))
base_sb = json.load(io.open(SBC_BASE, encoding="utf-8"))
sys.path.insert(0, HERE)
from extract_sbc import validate as validate_sbc  # noqa: E402  the same intake contract as the installer

validate_sbc(sb)
assert sb["read"] == NEW_SBC_READ, sb["read"]
assert len(sb["campaigns"]) == 27 and len(sb["rows"]) == 3141
assert len(sb["audit"]) == 33 and sb["src"] == base_sb["src"]
agg = lambda rows, f: sum(r[f] or 0 for r in rows)
dec = [c for c in sb["campaigns"] if c["id"] == "2026-12-nid"][0]
decrows = [r for r in sb["rows"] if r["cp"] == "2026-12-nid"]
assert dec["rows"] == len(decrows) == 149
assert agg(decrows, "target") == 394366 and agg(decrows, "covered") == 4168
assert agg(decrows, "missed") == 390139 and agg(decrows, "postmissed") == 342487
assert agg(decrows, "na") == 59 and agg(decrows, "hh") == 109016
assert agg(decrows, "areas") == 330 and agg(decrows, "teams") == 1066
assert len({r["d"] for r in decrows if r["d"]}) == 14
status = {}
for r in decrows:
    status[r["status"]] = status.get(r["status"], 0) + 1
assert status == {"Not resolved": 118, "Partially resolved": 10, "Resolved": 21}, status
assert agg(sb["rows"], "target") == 4588481 and agg(sb["rows"], "covered") == 830204
assert agg(sb["rows"], "missed") == 2789532
why = lambda rows: {r["id"]: r["why"] for r in rows}
bw = why(json.load(io.open(SBC_BASE, encoding="utf-8"))["rows"])
nw = why(sb["rows"])
assert sorted(bw) == sorted(nw) and len(nw) == 3141
assert sorted(k for k in nw if bw[k] != nw[k]) == ["2026-12-nid:q148", "2026-12-nid:q149"], \
    [k for k in nw if bw[k] != nw[k]]
assert [bw[k] for k in ("2026-12-nid:q148", "2026-12-nid:q149")] == ["Unclassified"] * 2
assert [nw[k] for k in ("2026-12-nid:q148", "2026-12-nid:q149")] == ["Other"] * 2
aud = [a for a in sb["audit"] if isinstance(a, dict) and a.get("tab") == "NID Dec 26"][0]
assert "unknown_category" not in aud["note"] and "campaign_period_match=149" in aud["note"], aud["note"]
SBC_NEW = json.dumps(sb, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
assert "\n" not in SBC_NEW and "\r" not in SBC_NEW and "</scr" not in SBC_NEW.lower()
print("leftovers payload OK: 3141 rows, only q148/q149 category moved")


# --------------------------------------------------------------------- master, CRLF-safe
def json_span(text, name):
    m = re.search(r"(?:const|let|var)\s+%s\s*=\s*" % name, text)
    assert m, "no %s declaration" % name
    assert text.count(m.group(0)) == 1, "%s declared more than once" % name
    i = m.end()
    assert text[i] == "{", "%s literal is not an object" % name
    depth = 0
    in_str = esc = False
    for j in range(i, len(text)):
        ch = text[j]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
            if depth == 0:
                return i, j + 1
    raise AssertionError("unbalanced %s" % name)


s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
assert s.count("\r\n") == s.count("\n")
orig_lines = s.count("\r\n")
s = s.replace("\r\n", "\n")

# --- SBC: prove the embedded span is exactly the installer's serialization before replacing it.
i0, j0 = json_span(s, "SBC")
old_sb = json.loads(s[i0:j0])
assert old_sb["read"] == OLD_SBC_READ, "embedded leftovers read is not 16-Dec: %s" % old_sb["read"]
assert json.dumps(old_sb, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c") == s[i0:j0], \
    "embedded SBC is not the installer's serialization - refusing to guess the shape"
assert len(old_sb["rows"]) == 3141 and len(old_sb["campaigns"]) == 27
ow = why(old_sb["rows"])
assert sorted(k for k in nw if ow.get(k) != nw[k]) == ["2026-12-nid:q148", "2026-12-nid:q149"]
assert old_sb["src"] == sb["src"] and len(old_sb["audit"]) == len(sb["audit"]) == 33
assert s.count(OLD_SBC_READ) == 1, "the 16-Dec leftovers read is not embedded exactly once"
assert s.count(NEW_SBC_READ) == 0, "the 17-Dec leftovers read is already embedded"
s = s[:i0] + SBC_NEW + s[j0:]
print("REPLACED sbc literal %d chars -> %d chars" % (j0 - i0, len(SBC_NEW)))

# --- CTRAN: block-only swap, register text must be identical, every new cell must be pre-absent.
assert s.count("const CTRAN={read:'%s'," % NEW_CT_READ) == 0, "the 17-Dec transit read is already embedded"
pat = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\n(?=function cdTranScoped\(\)\{)", re.S)
hits = list(pat.finditer(s))
assert len(hits) == 1, "CTRAN block anchors: %d" % len(hits)
old_block = hits[0].group(0).rstrip("\n")
assert old_block.startswith("const CTRAN={read:'%s'," % OLD_CT_READ), "embedded transit is not the 16-Dec read"
rg = re.compile(r"reg:\[(.*?)\n \]", re.S)
assert rg.search(old_block).group(1) == rg.search(BLOCK).group(1), "approved-teams register text moved"
ol = [l for l in old_block.split("\n") if l.startswith("  [")]
nl = [l for l in BLOCK.split("\n") if l.startswith("  [")]
assert len(ol) == len(nl) == 567
dl = [i for i in range(567) if ol[i] != nl[i]]
assert dl == [7, 8, 9, 10, 11, 12, 13, 154], dl
for i in dl:
    assert s.count(ol[i]) == 1, "old transit row line %d is not unique in the file" % i
    assert s.count(nl[i]) == 0, "new transit row line %d is already in the file" % i
assert old_block.count("[100,80,52,1,6]") == 2, "TARU JABBA is no longer the exact whole-row duplicate"
assert len(old_block.split("\n")) == len(BLOCK.split("\n")), "the two transit blocks differ in line count"
s = s[:hits[0].start()] + BLOCK + "\n" + s[hits[0].end():]
print("REPLACED ctran block %d chars -> %d chars, %d row lines" % (len(old_block), len(BLOCK), len(dl)))

# --- consumers stay derived; nothing may hardcode a transit or leftovers figure.
assert s.count("function cdTranScoped(){") == 1, "scoped reader lost"
assert s.count("cdTranDayCounts") >= 3, "day-count derivation lost"
assert "'register read '+CTRAN.read" in s, "source stamp line lost"
assert s.count("for(let i=0;i<10;i++)o['d'+(i+1)]") == 1, "spot grid lost its 10-day span"
assert s.count('id="p-sbc"') == s.count('data-tab="sbc"') == 1, "SBC pane anchor lost"
assert len(re.findall(r"SBC\.read", s)) >= 6, "SBC source-stamp consumers lost"
assert "SBCD.readLbl" in s, "SBC deck bridge lost"
assert s.count("const REFC=") == 1, "REFC const damaged"
assert s.count("cdTranCap") >= 2, "transit caption builder lost"
for ln in s.split("\n"):
    if not ("cdTran" in ln or "CTRAN" in ln or "approved transit" in ln.lower() or "SBC." in ln):
        continue
    if ln.lstrip().startswith("['"):
        continue
    for w in ("92,643", "92949", "92,949", "560 approved spots", "618 teams", "uncategorized_children",
              "across days 1-5", "across days 1\u20135"):
        assert w not in ln, "hardcoded %r left in a derived line: %s" % (w, ln[:160])
print("consumer sweep OK")


def verify(t, label):
    flat = t.replace("\r\n", "\n")
    assert t.count("\r\n") == t.count("\n"), label + ": CRLF purity broken"
    assert "\r" not in t.replace("\r\n", ""), label + ": lone CR"
    assert t.count("const SBC={") == t.count("const CTRAN={read:'") == 1, label + ": duplicate payload header"
    assert t.count("};\r\nfunction cdTranScoped(){") == 1, label + ": block terminator / scope fn seam lost"
    assert t.count(NEW_SBC_READ) == 1 and OLD_SBC_READ not in t, label + ": leftovers read wrong"
    assert t.count("const CTRAN={read:'%s'," % NEW_CT_READ) == 1, label + ": transit read wrong"
    assert t.count("[100,80,52,1,6]") == 2, label + ": the exact duplicate row was not carried across"
    for i in dl:
        assert flat.count(nl[i]) == 1, "%s: transit row line %d not written exactly once" % (label, i)
    a1, b1 = json_span(flat, "SBC")
    written = json.loads(flat[a1:b1])
    assert written["read"] == NEW_SBC_READ, label + ": written SBC payload unreadable"
    assert len(written["rows"]) == 3141 and why(written["rows"])["2026-12-nid:q148"] == "Other"
    assert json.dumps(written, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c") == flat[a1:b1], \
        label + ": written SBC is not re-serializable to the same bytes"
    assert t.count("\r\n") == orig_lines, "%s: line count moved %d vs %d" % (label, t.count("\r\n"), orig_lines)


assert "\r" not in s
orig = open(P, "rb").read()
cand = s.replace("\n", "\r\n")
verify(cand, "candidate")
cbytes = cand.encode("utf-8")
print("DRY RUN candidate bytes %d (master %d), lines %d (unchanged)" % (len(cbytes), len(orig), orig_lines))
if "--apply" not in sys.argv:
    raise SystemExit("not applied - pass --apply")

bk = os.path.join(HERE, "_bak_index_before_ctransbc_1217_" + time.strftime("%Y%m%d_%H%M%S") + ".html")
shutil.copy2(P, bk)
assert open(P, "rb").read() == orig, "master changed during build"
tmp = P.replace("index.html", "index.ctransbc-candidate.tmp")
assert not os.path.exists(tmp), "a candidate temp file is already there - inspect before writing"
with io.open(tmp, "wb") as fh:
    fh.write(cbytes)
os.replace(tmp, P)
out = io.open(P, encoding="utf-8", newline="").read()
verify(out, "written")
assert out.encode("utf-8") == cbytes, "written bytes != candidate"
print("OK bytes", len(out.encode("utf-8")), "CRLF", out.count("\r\n"), "backup", bk)
