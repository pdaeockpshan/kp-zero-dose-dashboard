# Leftovers (SBC barrier register) + special approved transit teams - 16-Dec-2026 evening round.
#
# Owner's instruction: "chief check the opened site of leftovers and approved transit teams data and
# update dashboard please."  Both are the owner's own shared Google sheets, re-read through the
# anonymous export route (no cookies, no owner session, nothing written to the sheets):
#   leftovers -> "Leftovers due to Boycott or Any other reason - details and Status Sheet"
#                (doc 1d2kRGXlVPB9V25wAR-P_Gb6b8WanP3jIbYPetw5Dbx8). This is the workbook
#                extract_sbc.py already owns, so the round is an SBC re-read, not a new module.
#   transit   -> "10 days SIA Transit" (doc 1hziJ5ecTwapZOKXqiyfolPKVX4gJLlv0fMiNvZcUkmE).
#
# WHAT MOVED, proved against the embedded copies before writing (full sweeps kept in
# _cap/sbc_diff_1216.txt, _cap/sbc_dec_delta_1216.txt, _cap/ctran_diff_1216c.txt,
# _cap/ctran_nowshera_1216.txt):
#   SBC:  read 2026-12-15T14:17:35+05:00 -> 2026-12-16T22:50:48+05:00; 27 tabs -> 27 tabs;
#         3,116 -> 3,141 rows. 26 tabs are unchanged as an ordered list - only "NID Dec 26" moved
#         (124 -> 149 rows). Inside it the district restated Bannu's per-UC targets roughly threefold
#         (68,663 -> 214,800), so the headline growth is a restatement, not the +25 rows. MANSEHRA and
#         ORAKZAI joined the tab (12 -> 14 districts) and Resolved outcomes rose 7 -> 21. The tab's
#         campaign strings now all period-match (unrecognized_campaign 8 -> gone).
#   CTRAN: the approved-teams register is carried across verbatim (19 lines / 618 teams / 1,236
#         members, status still Done 11 + done 8 - no approval moved since the midday read). The spot
#         tab grew 534 -> 560 rows because NOWSHERA re-listed its whole spot block, so the tab now
#         holds two rows for each Nowshera spot: 60 teams listed against the 30 on its district line.
#         Filed children 88,061 -> 92,643; day 5 went 6 spots / 35 children -> 111 / 664; days 1-4 were
#         back-filled (D1 446/35,398 -> 472/37,133, D2 444/26,872 -> 471/27,784, D3 419/23,861 ->
#         446/24,745, D4 104/1,895 -> 152/2,317). One Nowshera row was restated in place, not extended:
#         CAT. D HOSPITAL MANKI SHAR [108,73,48] -> [107,8,35,2].
#         At least 982 of the filed children are the same spot filed twice. The dashboard follows the
#         tab exactly - nothing is re-keyed here - and the caption sentence added below states the
#         duplication in the page instead of hiding it. Only the owner edits their sheet.
import collections
import io
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from extract_sbc import validate as validate_sbc          # the same intake contract as the installer

P = os.path.normpath(os.path.join(HERE, "..", "index.html"))
SBC_JSON = os.path.normpath(os.path.join(HERE, "out", "sbc.json"))
CT_JSON = os.path.normpath(os.path.join(HERE, "out", "ctran.json"))
CT_BLOCK = os.path.normpath(os.path.join(HERE, "out", "ctran_block.js"))

OLD_SBC_READ = "2026-12-15T14:17:35+05:00"
NEW_SBC_READ = "2026-12-16T22:50:48+05:00"

# ------------------------------------------------------------- leftovers payload
sb = json.load(io.open(SBC_JSON, encoding="utf-8"))
validate_sbc(sb)
assert sb["read"] == NEW_SBC_READ, sb["read"]
assert len(sb["campaigns"]) == 27 and len(sb["rows"]) == 3141


def agg(rows, field):
    return sum(r[field] or 0 for r in rows)


dec = [c for c in sb["campaigns"] if c["id"] == "2026-12-nid"][0]
decrows = [r for r in sb["rows"] if r["cp"] == "2026-12-nid"]
assert dec["rows"] == len(decrows) == 149, (dec["rows"], len(decrows))
assert agg(decrows, "target") == 394366, agg(decrows, "target")
assert agg(decrows, "covered") == 4168 and agg(decrows, "missed") == 390139
assert agg(decrows, "postmissed") == 342487 and agg(decrows, "na") == 59
assert agg(decrows, "hh") == 109016 and agg(decrows, "areas") == 330 and agg(decrows, "teams") == 1066
assert len({r["d"] for r in decrows if r["d"]}) == 14
ban = [r for r in decrows if r["d"] == "BANNU"]
assert len(ban) == 58 and agg(ban, "target") == 214800, (len(ban), agg(ban, "target"))
assert agg(sb["rows"], "target") == 4588481 and agg(sb["rows"], "covered") == 830204
assert agg(sb["rows"], "missed") == 2789532
status = {}
for r in decrows:
    status[r["status"]] = status.get(r["status"], 0) + 1
assert status == {"Not resolved": 118, "Partially resolved": 10, "Resolved": 21}, status
aud = [a for a in sb["audit"] if isinstance(a, dict) and a.get("tab") == "NID Dec 26"][0]
assert "campaign_period_match=149" in aud["note"] and "unrecognized_campaign" not in aud["note"], aud["note"]
assert len(sb["audit"]) == 33

SBC_NEW = json.dumps(sb, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
assert "\n" not in SBC_NEW and "\r" not in SBC_NEW and "</scr" not in SBC_NEW.lower()
assert len(SBC_NEW) == 939786, len(SBC_NEW)

# ------------------------------------------------------------- transit payload
ct = json.load(io.open(CT_JSON, encoding="utf-8"))
BLOCK = io.open(CT_BLOCK, encoding="utf-8", newline="").read().replace("\r\n", "\n").rstrip("\n")
assert BLOCK.startswith("const CTRAN={read:'") and BLOCK.endswith("};")
assert ("read:'%s'" % ct["read"]) in BLOCK[:40] and ct["read"] == "2026-12-16"
assert "undefined" not in BLOCK and "NaN" not in BLOCK
assert len(ct["reg"]) == 19 and sum(x[1] for x in ct["reg"]) == 618 and sum(x[2] for x in ct["reg"]) == 1236
assert sorted(x[4].lower() for x in ct["reg"]) == sorted(["done"] * 19)
assert sorted(x[4] for x in ct["reg"]) == sorted(["Done"] * 11 + ["done"] * 8)
sp = ct["spots"]
assert len(sp) == 560, len(sp)
assert BLOCK.count("\n  [") == len(sp) + (len(ct["reg"]) + 2) // 3, "block row count != payload rows"
cell = lambda r, k: r[6][k] if k < len(r[6]) else None
for r in sp:
    assert re.match(r"^[A-Z0-9\-]+$", r[0]), r
    assert not r[6] or r[6][-1] is not None, "trailing null kept: %r" % (r,)
    assert all(v is None or (isinstance(v, int) and v >= 0) for v in r[6]), r
    assert len(r[6]) <= 10, "day array longer than the register's 10 columns: %r" % (r,)
dsp = [sum(1 for r in sp if cell(r, k) is not None) for k in range(5)]
dtot = [sum(cell(r, k) or 0 for r in sp) for k in range(5)]
assert [(d["day"], d["spots"], d["children"]) for d in ct["days"]] == [
    (k + 1, dsp[k], dtot[k]) for k in range(5)], "extractor day tally != page rule %r %r" % (dsp, dtot)
assert (dsp, dtot) == ([472, 471, 446, 152, 111], [37133, 27784, 24745, 2317, 664]), "day tally moved: %r %r" % (dsp, dtot)
assert max(len(r[6]) for r in sp) == 5, "latest filed day is not 5"
filed = [r for r in sp if r[6]]
assert len(filed) == 473 and sum(r[5] for r in filed) == 549, (len(filed), sum(r[5] for r in filed))
assert sum(v for r in filed for v in r[6] if v) == 92643 == ct["filed"], "filed children mismatch"
assert sum(r[5] for r in sp) == 650 == ct["teams"], "spot-tab teams %d" % sum(r[5] for r in sp)
assert ct["audit"]["districts"] == 19 and len({r[0] for r in sp}) == 19
tot = lambda r: sum((v or 0) for v in r[6])
groups = {}
for r in sp:
    groups.setdefault((r[0], r[2], r[3]), []).append(r)      # district + UC code + spot name
dup = {k: v for k, v in groups.items() if len(v) > 1}
assert collections.Counter(k[0] for k in dup) == {"BANNU": 3, "NOWSHERA": 26}, collections.Counter(k[0] for k in dup)
assert all(len(v) == 2 for v in dup.values()), "a spot is listed more than twice"
assert all(not r[6] for k, v in dup.items() if k[0] == "BANNU" for r in v), "the Bannu pairs are no longer unfiled"
overlap = sum(sum(sorted((tot(r) for r in v), reverse=True)[1:]) for v in dup.values())
assert overlap == 982, "double-filed children %d" % overlap
# The three Bannu pairs (same UC and spot name, tehsil written two ways) are already in the embedded
# read and carry no figures, so every double-counted child here is Nowshera's, added by this read.
PREV = json.load(io.open(os.path.join(HERE, "out", "ctran_1216b.json"), encoding="utf-8"))
pg = {}
for r in PREV["spots"]:
    pg.setdefault((r[0], r[2], r[3]), []).append(r)
pdup = {k: v for k, v in pg.items() if len(v) > 1}
assert collections.Counter(k[0] for k in pdup) == {"BANNU": 3}, collections.Counter(k[0] for k in pdup)
assert sum(sum(sorted((tot(r) for r in v), reverse=True)[1:]) for v in pdup.values()) == 0
nw = [r for r in sp if r[0] == "NOWSHERA"]
assert len(nw) == 52 and sum(r[5] for r in nw) == 60, (len(nw), sum(r[5] for r in nw))
assert sum(tot(r) for r in nw) == 5001

# ------------------------------------------------------------- master, CRLF-safe
s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
assert s.count("\r\n") == s.count("\n")
orig_lines = s.count("\r\n")
s = s.replace("\r\n", "\n")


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


i0, j0 = json_span(s, "SBC")
old_sb = json.loads(s[i0:j0])
assert old_sb["read"] == OLD_SBC_READ, "embedded leftovers read is not 15-Dec: %s" % old_sb["read"]
assert len(old_sb["rows"]) == 3116 and len(old_sb["campaigns"]) == 27
assert json.dumps(old_sb, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c") == s[i0:j0], \
    "embedded SBC is not the installer's serialization - refusing to guess the shape"
assert [(c["id"], c["rows"]) for c in old_sb["campaigns"] if c["id"] != "2026-12-nid"] == \
       [(c["id"], c["rows"]) for c in sb["campaigns"] if c["id"] != "2026-12-nid"], "a tab other than NID Dec 26 moved"
KEYS = ("d", "t", "u", "c", "why", "status", "target", "covered", "missed", "na", "ref", "postmissed",
        "hh", "areas", "teams", "day")
assert [tuple(r.get(k) for k in KEYS) for r in old_sb["rows"] if r["cp"] != "2026-12-nid"] == \
       [tuple(r.get(k) for k in KEYS) for r in sb["rows"] if r["cp"] != "2026-12-nid"], "non-Dec-26 rows changed"
assert old_sb["notes"] == sb["notes"] and len(old_sb["audit"]) == len(sb["audit"]) == 33
assert old_sb["src"] == sb["src"]
assert s.count(OLD_SBC_READ) == 1 and NEW_SBC_READ not in s, "the 16-Dec leftovers read is already embedded"
s = s[:i0] + SBC_NEW + s[j0:]
print("REPLACED sbc literal %d chars -> %d chars" % (j0 - i0, len(SBC_NEW)))

head = re.search(r"const CTRAN=\{read:'[^']*',", s)
assert head and head.group(0).startswith("const CTRAN={read:'2026-12-16',"), "embedded transit is not the 16-Dec read"
for sig in ("[155,55,114,5,7]", "[75,32,48,0,3]", "[100,80,52,1,6]"):
    assert s.count(sig) == 1, "day-5 probe %s seen %d times in the file" % (sig, s.count(sig))
    assert BLOCK.count(sig) >= 1, "day-5 probe %s lost from the new block" % sig
assert BLOCK.count("[100,80,52,1,6]") == 2, "TARU JABBA is no longer the exact whole-row duplicate"
for sig in ("[131,99,71,20,1]", "[42,31,25,5,0]", "[23,21,17,9,0]", "[107,8,35,2]", "[157,125,103,78,8]"):
    assert sig not in s, "the evening transit read is already embedded (%s)" % sig
    assert BLOCK.count(sig) == 1, "evening cell %s missing from the new block" % sig
assert s.count("[108,73,48]") == 1, "MANKI SHAR restatement base is not unique"
pat = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\n(?=function cdTranScoped\(\)\{)", re.S)
hits = list(pat.finditer(s))
assert len(hits) == 1, "CTRAN block anchors: %d" % len(hits)
old_block = hits[0].group(0).rstrip("\n")
rg = re.compile(r"reg:\[(.*?)\n \]", re.S)
assert rg.search(old_block).group(1) == rg.search(BLOCK).group(1), "approved-teams register text moved"
s = s[:hits[0].start()] + BLOCK + "\n" + s[hits[0].end():]
print("REPLACED ctran block %d chars -> %d chars" % (len(old_block), len(BLOCK)))

# ------------------------------------------------------------- caption: say the duplication out loud
# Derived at runtime from sp, not typed: it counts the repeated rows, the districts they sit in and the
# children double-counted, so a later read that fixes the tab retires the sentence with no patch here.
DUP = ("+(function(){const g={};sp.forEach(function(r){const k=r[0]+'\\u0001'+r[2]+'\\u0001'+r[3];"
       "(g[k]=g[k]||[]).push(r);});"
       "const dk=Object.keys(g).filter(function(k){return g[k].length>1;});if(!dk.length)return '';"
       "const tt=function(r){return r[6].reduce(function(a,v){return a+(v||0);},0);};let ex=0,ns=0,dd={};"
       "dk.forEach(function(k){const a=g[k].map(tt).sort(function(x,y){return y-x;});"
       "ex+=a.slice(1).reduce(function(x,y){return x+y;},0);ns+=a.length-1;"
       "dd[g[k][0][0]]=(dd[g[k][0][0]]||0)+a.length-1;});"
       "return ' '+fmt(ns)+' spot rows repeat'+(ns===1?'s':'')+' a spot already listed on the tab ('"
       "+Object.keys(dd).map(function(d){return DNAME(d)+' '+fmt(dd[d]);}).join(', ')+'), so at least '+fmt(ex)"
       "+' of the children in the day columns are filed twice. The sheet is followed exactly, so those rows are not merged here. ';})()")
anchor = "+(spT!==tT?('The spot tab sums to '+fmt(spT)+' teams across its '+fmt(sp.length)+' spots against '+fmt(tT)+' on the district lines'"
assert s.count(anchor) == 1, "transit teams-mismatch anchor seen %d times" % s.count(anchor)
end = s.index("\n", s.index(anchor))
assert DUP not in s, "duplicate-spot sentence already present"
s = s[:end] + " " + DUP + s[end:]
print("INSERTED duplicate-spot sentence in cdTranCap")

# ------------------------------------------------------------- consumers stay derived, nothing hardcoded
assert s.count("function cdTranScoped(){") == 1, "scoped reader lost"
assert s.count("cdTranDayCounts") >= 3, "day-count derivation lost"
assert "'register read '+CTRAN.read" in s, "source stamp line lost"
assert s.count("for(let i=0;i<10;i++)o['d'+(i+1)]") == 1, "spot grid lost its 10-day span"
assert s.count('id="p-sbc"') == s.count('data-tab="sbc"') == 1, "SBC pane anchor lost"
assert len(re.findall(r"SBC\.read", s)) >= 6, "SBC source-stamp consumers lost"
assert "SBCD.readLbl" in s, "SBC deck bridge lost"
assert s.count("const REFC=") == 1, "REFC const damaged"
assert s.count("88,061") == s.count("85,414 spots") == 0, "midday transit figure left in prose"
for ln in s.split("\n"):
    if not ("cdTran" in ln or "CTRAN" in ln or "approved transit" in ln.lower() or "SBC." in ln):
        continue
    if ln.lstrip().startswith("['"):
        continue
    for w in ("88,061", "92,643", "430 spots", "473 spots", "560 approved spots", "on day 1",
              "across days 1-4", "across days 1\u20134", "day 4 of 10"):
        assert w not in ln, "hardcoded %r left in a derived line: %s" % (w, ln[:160])
print("consumer sweep OK")

# ------------------------------------------------------------- write
assert "\r" not in s
orig = open(P, "rb").read()
cand = s.replace("\n", "\r\n")
assert "\r" not in cand.replace("\r\n", ""), "lone CR in candidate"
delta = len(BLOCK.split("\n")) - len(old_block.split("\n"))


def verify(t, label):
    flat = t.replace("\r\n", "\n")
    assert t.count("\r\n") == t.count("\n"), label + ": CRLF purity broken"
    assert t.count("const SBC={") == t.count("const CTRAN={read:'") == 1, label + ": duplicate payload header"
    assert t.count("};\r\nfunction cdTranScoped(){") == 1, label + ": block terminator / scope fn seam lost"
    assert t.count(NEW_SBC_READ) == 1 and OLD_SBC_READ not in t, label + ": leftovers read wrong"
    assert t.count("[155,55,114,5,7]") == 1 and t.count("[131,99,71,20,1]") == 1, label + ": day cells wrong"
    assert t.count("[100,80,52,1,6]") == 2, label + ": the exact duplicate row was not carried across"
    a1, b1 = json_span(flat, "SBC")
    assert json.loads(flat[a1:b1])["read"] == NEW_SBC_READ, label + ": written SBC payload unreadable"
    assert DUP in flat, label + ": duplicate-spot sentence lost"
    assert t.count("\r\n") == orig_lines + delta, "%s: line count moved %d vs %d" % (label, t.count("\r\n"), orig_lines + delta)


verify(cand, "candidate")
cbytes = cand.encode("utf-8")
print("DRY RUN candidate bytes %d (master %d), lines %d -> %d" % (len(cbytes), len(orig), orig_lines, orig_lines + delta))
if "--apply" not in sys.argv:
    raise SystemExit("not applied - pass --apply")

bk = os.path.join(HERE, "_bak_index_before_leftoverstransit_" + time.strftime("%Y%m%d_%H%M%S") + ".html")
shutil.copy2(P, bk)
assert open(P, "rb").read() == orig, "master changed during build"
tmp = P.replace("index.html", "index.leftoverstransit-candidate.tmp")
assert not os.path.exists(tmp), "a candidate temp file is already there - inspect before writing"
with io.open(tmp, "wb") as fh:
    fh.write(cbytes)
os.replace(tmp, P)
out = io.open(P, encoding="utf-8", newline="").read()
verify(out, "written")
assert out.encode("utf-8") == cbytes, "written bytes != candidate"
print("OK bytes", len(out.encode("utf-8")), "CRLF", out.count("\r\n"), "backup", bk)
