# Special approved transit teams: swap const CTRAN to the 16-Dec read of the owner's
# "10 days SIA Transit" sheet (_xfer_transit_1216.xlsx, anonymous export?format=xlsx
# route - no cookies, no owner session, the sheet is never written).
#
# The 15-Dec 20:30 read is already embedded, so this is a payload replacement. What moved
# between the two reads, verified against out/ctran_1215d.json before writing:
#   * the approved-teams register is byte-identical (19 lines / 618 teams / 1,236 members);
#   * the spot tab still carries 534 rows - none added, none removed;
#   * 30 rows changed, each only by gaining a Day-4 cell, so days 1-3 stand untouched;
#   * Day-4 grew 30 spots / 546 children -> 60 spots / 1,163 and its district set widened
#     from 4 (DIKHAN, DIRLOWER, HARIPUR, LAKKIMRWT) to 7 (+ ABOTABAD, KHYBER, MALAKAND);
#   * filed children 84,797 -> 85,414 (+617, exactly the Day-4 delta); filed spots stay 430.
# Day columns stay positional (index 0 = Day-1), interior nulls kept, trailing trimmed; the
# latest filed day is still 4, so no consumer needs a new day ceiling and no UI text changes:
# every transit string on the page is derived at runtime (cdTranCnt, cdTranSrc, cdTranDayCounts).
import io, json, re, shutil, time

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
B = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_block_1216.js"
J = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_1216.json"
OLD = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_1215d.json"

PAY = json.load(io.open(J, encoding="utf-8"))
PREV = json.load(io.open(OLD, encoding="utf-8"))
BLOCK = io.open(B, encoding="utf-8", newline="").read().replace("\r\n", "\n").rstrip("\n")

# --- payload guards, before anything is written -----------------------------
assert BLOCK.startswith("const CTRAN={read:'"), "block does not start with the payload header"
assert BLOCK.endswith("};"), "block does not end with the payload terminator"
assert "undefined" not in BLOCK and "NaN" not in BLOCK, "non-numeric literal in block"
assert ("read:'%s'" % PAY["read"]) in BLOCK[:40], "block read stamp != json read stamp"
assert PAY["read"] == "2026-12-16", "read stamp %s" % PAY["read"]
assert BLOCK.count("\n  [") == len(PAY["spots"]) + (len(PAY["reg"]) + 2) // 3, "block row count != payload rows"

# The register is unchanged from the embedded read - this refresh moves filings, not approvals.
assert PAY["reg"] == PREV["reg"], "approved-teams register moved"
assert len(PAY["reg"]) == 19, "register lines %d" % len(PAY["reg"])
assert sum(x[1] for x in PAY["reg"]) == 618, "register teams %d" % sum(x[1] for x in PAY["reg"])
assert sum(x[2] for x in PAY["reg"]) == 1236, "register members %d" % sum(x[2] for x in PAY["reg"])
assert len(PAY["spots"]) == 534, "spot rows %d" % len(PAY["spots"])
for r in PAY["spots"]:
    assert re.match(r"^[A-Z0-9\-]+$", r[0]), r
    d = r[6]
    assert not d or d[-1] is not None, "trailing null kept: %r" % (r,)
    assert all(v is None or (isinstance(v, int) and v >= 0) for v in d), r
    assert len(d) <= 10, "day array longer than the register's 10 columns: %r" % (r,)
mx = max((len(r[6]) for r in PAY["spots"]), default=0)
assert mx == 4, "latest filed day is %d, expected 4" % mx
# The page's own rule: a 0 cell is a filed zero, a null is unfiled.
cell = lambda r, k: r[6][k] if k < len(r[6]) else None

# Same 534 spot identities in the same sheet order, and every moved row only gained a
# Day-4 cell. The tab carries one repeated identity (BANNU / BHARAT / 36106001 / "CFC Center"
# appears twice, unfilled on both reads), so rows are compared positionally, not by key.
key = lambda r: (r[0], r[1], r[2], r[3])
assert [key(r) for r in PREV["spots"]] == [key(r) for r in PAY["spots"]], \
    "spot rows added, removed or reordered between the reads"
moved = [i for i in range(len(PAY["spots"])) if PAY["spots"][i] != PREV["spots"][i]]
assert len(moved) == 30, "moved rows %d" % len(moved)
for i in moved:
    a, b = PREV["spots"][i][6], PAY["spots"][i][6]
    assert len(b) == len(a) + 1 == 4 and b[:len(a)] == a and b[3] is not None, \
        "row %d changed beyond a new Day-4 cell: %r %r %r" % (i, key(PAY["spots"][i]), a, b)
for i in range(len(PAY["spots"])):
    if i not in set(moved):
        assert PAY["spots"][i][5] == PREV["spots"][i][5], "team count moved on row %d" % i
# The 20:30 read already carried day-4 filings from DIKHAN, DIRLOWER, HARIPUR and
# LAKKIMRWT; this refresh adds the first day-4 rows for ABOTABAD, KHYBER and MALAKAND.
assert sorted({PAY["spots"][i][0] for i in moved}) == ["ABOTABAD", "KHYBER", "MALAKAND"], \
    "new filers: %r" % sorted({PAY["spots"][i][0] for i in moved})
assert sorted({r[0] for r in PAY["spots"] if cell(r, 3) is not None}) == \
    ["ABOTABAD", "DIKHAN", "DIRLOWER", "HARIPUR", "KHYBER", "LAKKIMRWT", "MALAKAND"], \
    "day-4 districts: %r" % sorted({r[0] for r in PAY["spots"] if cell(r, 3) is not None})

# Re-derive the day tally with the page's own rule (a 0 cell is filed, a null is not).
cell = lambda r, k: r[6][k] if k < len(r[6]) else None
dsp = [sum(1 for r in PAY["spots"] if cell(r, k) is not None) for k in range(4)]
dtot = [sum(cell(r, k) or 0 for r in PAY["spots"]) for k in range(4)]
assert [(d["day"], d["spots"], d["children"]) for d in PAY["days"]] == [
    (k + 1, dsp[k], dtot[k]) for k in range(4)], "extractor day tally != page rule %r %r" % (dsp, dtot)
assert (dsp, dtot) == ([430, 426, 403, 60], [34641, 26276, 23334, 1163]), "day tally moved: %r %r" % (dsp, dtot)
assert sum(1 for r in PAY["spots"] if cell(r, 3) == 0) == 4, "day-4 filed-zero cells %d" % sum(1 for r in PAY["spots"] if cell(r, 3) == 0)
assert sum(1 for r in PREV["spots"] if cell(r, 3) == 0) == 1, "previous day-4 filed-zero cells"
filed = [r for r in PAY["spots"] if r[6]]
assert len(filed) == 430, "filed spots %d" % len(filed)
assert sum(v for r in filed for v in r[6] if v) == 85414, "filed children mismatch"
assert sum(v for r in PREV["spots"] if r[6] for v in r[6] if v) == 84797, "previous filed children mismatch"
assert 85414 - 84797 == 617, "filed delta is not the day-4 delta"
assert sum(r[5] for r in filed) == 499, "filed teams %d" % sum(r[5] for r in filed)
assert sum(r[5] for r in PAY["spots"]) == 620, "approved spot teams %d" % sum(r[5] for r in PAY["spots"])
au = PAY["audit"]
assert au["district_fixed"] == 26 and au["districts"] == 19, "district resolution moved: %r" % au
assert au["total_gap_rows"] == 0 and au["total_gap"] == 0, "sheet total contradicts the day columns"
assert (au["total_blank_rows"], au["total_blank_children"]) == (3, 987), "blank-total rows moved: %r" % au
assert au["zero_cells"] == 11, "filed-zero cells %d" % au["zero_cells"]
assert au["zero_team_rows"] == 0, "spot row with no approved team"

s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
assert s.count("\r\n") == s.count("\n")
s = s.replace("\r\n", "\n")

# --- the copy now in the file is the 20:30 read; refuse to patch anything else
head = re.search(r"const CTRAN=\{read:'[^']*',", s)
assert head and head.group(0).startswith("const CTRAN={read:'2026-12-15',"), "embedded CTRAN is not the 15-Dec read"
for sig in ("[89,88,71,38]", "[631,520,371,58]", "[295,241,205,134]"):
    assert sig not in s, "the 16-Dec read is already embedded (%s) - nothing to patch" % sig
    assert sig in BLOCK, "day-4 cell %s missing from the new block" % sig
# The embedded copy must still show these three spots frozen at day 3.
for sig in ("[89,88,71]", "[631,520,371]", "[295,241,205]"):
    assert s.count(sig) == 1 and BLOCK.count(sig) == 0, "embedded vintage is not the day-3 freeze: %s" % sig

# --- swap the payload -------------------------------------------------------
pat = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\n(?=function cdTranScoped\(\)\{)", re.S)
hits = list(pat.finditer(s))
if len(hits) != 1:
    raise SystemExit("CTRAN block anchors: %d" % len(hits))
old_block = hits[0].group(0).rstrip("\n")
s = s[:hits[0].start()] + BLOCK + "\n" + s[hits[0].end():]
print("REPLACED ctran block %d chars -> %d chars" % (len(old_block), len(BLOCK)))

# --- prose must not hardcode a day count or a filed-spot figure -------------
prose = [ln for ln in s.split("\n")
         if ("cdTran" in ln or "approved transit" in ln.lower())
         and not ln.lstrip().startswith("['")]
for bad in ("on day 1", "at day 1", "the Mansehra spots only", "30 spots", "546 children"):
    for ln in prose:
        if bad in ln:
            raise SystemExit("hardcoded %r still in a transit line: %s" % (bad, ln[:160]))
assert s.count("function cdTranScoped(){") == 1, "scoped reader lost"
assert s.count("cdTranDayCounts") >= 3, "day-count derivation lost"
assert "'register read '+CTRAN.read" in s, "source stamp line lost"

bk = P.replace("index.html", "_refresh/_bak_index_before_ctran_" + time.strftime("%H%M%S") + ".html")
shutil.copy2(P, bk)

assert "\r" not in s
s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
out = io.open(P, encoding="utf-8", newline="").read()
assert out.count("\r\n") == out.count("\n"), "CRLF purity broken"
assert out.count("const CTRAN={read:'") == 1, "duplicate CTRAN header after write"
assert out.count("};\r\nfunction cdTranScoped(){") == 1, "block terminator / scope fn seam lost"
h = out.index("const CTRAN={read:'")
assert out[h:h + len(BLOCK.replace("\n", "\r\n"))] == BLOCK.replace("\n", "\r\n"), "written block != emitted block"
assert ("read:'%s'" % PAY["read"]) in out[h:h + 40], "new read stamp not at block head"
assert out.count("[89,88,71,38]") == 1, "written day-4 cell count wrong"
print("OK bytes", len(out.encode("utf-8")), "CRLF", out.count("\r\n"), "backup", bk)
