# Special approved transit teams: swap const CTRAN to the 16-Dec midday read of the owner's
# "10 days SIA Transit" sheet (_xfer_transit_1216b.xlsx, anonymous export?format=xlsx route -
# no cookies, no owner session, the sheet is never written).
#
# Both reads are stamped 2026-12-16, so the day-5 arrays are what prove which copy is embedded.
# What moved, verified against out/ctran_1216.json before writing:
#   * the approved-teams register is identical (19 lines / 618 teams / 1,236 members);
#   * the spot tab still carries 534 rows in the same (district, spot) order;
#   * Day-5 opened: 6 spots / 35 children in Lakki Marwat and Nowshera, one of them a filed zero
#     on a spot whose days 1-4 stay blank (a leading null, which the page renders as unfiled);
#   * days 1-4 were back-filled: D1 430/34,641 -> 446/35,398, D2 426/26,276 -> 444/26,872,
#     D3 403/23,334 -> 419/23,861, D4 60/1,163 -> 104/1,895;
#   * filed spots 430 -> 447, filed children 85,414 -> 88,061 (+2,647), filed teams 499 -> 519;
#   * four DIKHAN rows were restated by the district, not just extended, and three rows gained the
#     UC name/code the earlier read left blank (that is why district_fixed fell 26 -> 2).
#     The restatement rotates each row's figures onto the next-listed spot (wrap-around at row 155)
#     and edits two more cells, so the district's four figures now pair with different spot names.
#     The dashboard follows the tab exactly - nothing here is re-keyed by hand.
# Day columns stay positional (index 0 = Day-1), interior nulls kept, trailing trimmed. The page
# derives the day ceiling, the per-team figure and every transit string at runtime (dayN in
# cdRenderTran, cdTranDayCounts, cdTranCompRender), so day 5 needs no consumer change.
import io, json, re, shutil, time

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
B = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_block_1216b.js"
J = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_1216b.json"
OLD = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_1216.json"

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

assert PAY["reg"] == PREV["reg"], "approved-teams register moved"
assert len(PAY["reg"]) == 19 and sum(x[1] for x in PAY["reg"]) == 618 and sum(x[2] for x in PAY["reg"]) == 1236
assert len(PAY["spots"]) == 534, "spot rows %d" % len(PAY["spots"])
assert [(r[0], r[3]) for r in PAY["spots"]] == [(r[0], r[3]) for r in PREV["spots"]], \
    "spot rows added, removed or reordered between the reads"
for r in PAY["spots"]:
    assert re.match(r"^[A-Z0-9\-]+$", r[0]), r
    d = r[6]
    assert not d or d[-1] is not None, "trailing null kept: %r" % (r,)
    assert all(v is None or (isinstance(v, int) and v >= 0) for v in d), r
    assert len(d) <= 10, "day array longer than the register's 10 columns: %r" % (r,)
mx = max((len(r[6]) for r in PAY["spots"]), default=0)
assert mx == 5, "latest filed day is %d, expected 5" % mx

cell = lambda r, k: r[6][k] if k < len(r[6]) else None
dsp = [sum(1 for r in PAY["spots"] if cell(r, k) is not None) for k in range(5)]
dtot = [sum(cell(r, k) or 0 for r in PAY["spots"]) for k in range(5)]
assert [(d["day"], d["spots"], d["children"]) for d in PAY["days"]] == [
    (k + 1, dsp[k], dtot[k]) for k in range(5)], "extractor day tally != page rule %r %r" % (dsp, dtot)
assert (dsp, dtot) == ([446, 444, 419, 104, 6], [35398, 26872, 23861, 1895, 35]), "day tally moved: %r %r" % (dsp, dtot)
assert sorted({r[0] for r in PAY["spots"] if cell(r, 4) is not None}) == ["LAKKIMRWT", "NOWSHERA"], "day-5 districts"
assert sorted({r[0] for r in PAY["spots"] if cell(r, 3) is not None}) == [
    "ABOTABAD", "DIKHAN", "DIRLOWER", "HARIPUR", "KHYBER", "KOHAT", "LAKKIMRWT", "MALAKAND", "MARDAN", "NOWSHERA"]
assert sum(1 for r in PAY["spots"] if cell(r, 4) == 0) == 1, "day-5 filed-zero cells"
assert sum(1 for r in PREV["spots"] if cell(r, 4) is not None) == 0, "previous read already carried day 5"
filed = [r for r in PAY["spots"] if r[6]]
assert len(filed) == 447 and sum(r[5] for r in filed) == 519, "filed spots/teams %d %d" % (len(filed), sum(r[5] for r in filed))
assert sum(v for r in filed for v in r[6] if v) == 88061 == PAY["filed"], "filed children mismatch"
assert sum(v for r in PREV["spots"] if r[6] for v in r[6] if v) == 85414, "previous filed children mismatch"
assert 88061 - 85414 == 2647, "filed delta is not the read delta"
assert sum(r[5] for r in PAY["spots"]) == 620 == PAY["teams"], "approved spot teams %d" % sum(r[5] for r in PAY["spots"])
au = PAY["audit"]
assert au["district_fixed"] == 2 and au["districts"] == 19, "district resolution moved: %r" % au
assert PREV["audit"]["district_fixed"] == 26, "previous numeric-district count was not 26"
assert au["total_gap_rows"] == 0 and au["total_gap"] == 0, "sheet total contradicts the day columns"
assert (au["total_blank_rows"], au["total_blank_children"]) == (3, 987), "blank-total rows moved: %r" % au
assert au["zero_cells"] == 14 and au["zero_team_rows"] == 0, "filed-zero cells / empty-team rows: %r" % au

# 53 rows moved. 48 only extend their day array; 4 DIKHAN rows were restated in place by the
# district (a re-key, not a new filing) and must be listed exactly, because they are the reason
# the day-2 total is lower than the raw backfill would suggest.
moved = [i for i in range(len(PAY["spots"])) if PAY["spots"][i] != PREV["spots"][i]]
assert len(moved) == 53, "moved rows %d" % len(moved)
grew = [i for i in moved if len(PAY["spots"][i][6]) > len(PREV["spots"][i][6])
        and PAY["spots"][i][6][:len(PREV["spots"][i][6])] == PREV["spots"][i][6]]
restated = [i for i in moved if i not in set(grew) and PAY["spots"][i][6] != PREV["spots"][i][6]]
meta = [i for i in moved if PAY["spots"][i][6] == PREV["spots"][i][6]]
assert (len(grew), len(restated), len(meta)) == (48, 4, 1), "moved-row split %d %d %d" % (len(grew), len(restated), len(meta))
assert restated == [152, 153, 154, 155] and {PAY["spots"][i][0] for i in restated} == {"DIKHAN"}
assert [PREV["spots"][i][6] for i in restated] == [[54, 37, 21, 9], [49, 33, 19, 12], [128, 103, 27, 8], [21, 15, 12, 4]]
assert [PAY["spots"][i][6] for i in restated] == [[19, 15, 12, 4], [54, 37, 21, 9], [49, 33, 19, 12], [128, 59, 27, 8]]
# Row i takes row i-1's figures (152 takes 155's), so the four arrays rotate rather than change shape,
# with two cells edited beyond the rotation: day-1 21 -> 19 and day-2 103 -> 59. Net 552 -> 506.
assert sum(sum(v for v in r if v) for r in [PREV["spots"][i][6] for i in restated]) == 552
assert sum(sum(v for v in r if v) for r in [PAY["spots"][i][6] for i in restated]) == 506
assert sum(cell(PAY["spots"][i], 1) or 0 for i in restated) - sum(cell(PREV["spots"][i], 1) or 0 for i in restated) == -44
# Three spot identities gained the UC name/code the earlier read left blank; nothing else non-day moved.
fixed = [i for i in moved if PAY["spots"][i][:6] != PREV["spots"][i][:6]]
assert len(fixed) == 3 and all(PAY["spots"][i][1] or PAY["spots"][i][2] for i in fixed), fixed
for i in moved:
    if i not in set(grew):
        continue
    assert PAY["spots"][i][5] == PREV["spots"][i][5], "team count moved on row %d" % i

s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
assert s.count("\r\n") == s.count("\n")
s = s.replace("\r\n", "\n")

# --- refuse to patch anything but the 05:01 read ----------------------------
head = re.search(r"const CTRAN=\{read:'[^']*',", s)
assert head and head.group(0).startswith("const CTRAN={read:'2026-12-16',"), "embedded CTRAN is not the 16-Dec read"
for sig in ("[155,55,114,5,7]", "[64,52,33,18,10]", "[100,80,52,1,6]", "[19,15,10,0,9]", "[75,32,48,0,3]",
            "[null,null,null,null,0]"):
    assert sig not in s, "the midday read is already embedded (%s) - nothing to patch" % sig
    assert sig in BLOCK, "day-5 cell %s missing from the new block" % sig
for sig in ("[89,88,71,38]", "[631,520,371,58]", "[295,241,205,134]"):
    assert s.count(sig) == 1, "embedded day-4 probe %s not seen once in the file" % sig
    assert BLOCK.count(sig) == 1, "day-4 probe %s lost from the new block" % sig

# --- swap the payload -------------------------------------------------------
pat = re.compile(r"const CTRAN=\{read:'[^']*',.*?\n\};\n(?=function cdTranScoped\(\)\{)", re.S)
hits = list(pat.finditer(s))
if len(hits) != 1:
    raise SystemExit("CTRAN block anchors: %d" % len(hits))
old_block = hits[0].group(0).rstrip("\n")
s = s[:hits[0].start()] + BLOCK + "\n" + s[hits[0].end():]
print("REPLACED ctran block %d chars -> %d chars" % (len(old_block), len(BLOCK)))

# --- prose must not hardcode a day count, a spot count or a filed figure -----
bad = ("85,414", "88,061", "430 spots", "60 spots", "1,163", "on day 1", "at day 1", "across days 1-4",
       "across days 1\u20134", "day 4 of 10")
for ln in s.split("\n"):
    if ("cdTran" in ln or "approved transit" in ln.lower() or "CTRAN" in ln) and not ln.lstrip().startswith("['"):
        for w in bad:
            if w in ln:
                raise SystemExit("hardcoded %r still in a transit line: %s" % (w, ln[:160]))
assert s.count("function cdTranScoped(){") == 1, "scoped reader lost"
assert s.count("cdTranDayCounts") >= 3, "day-count derivation lost"
assert "'register read '+CTRAN.read" in s, "source stamp line lost"
assert s.count("for(let i=0;i<10;i++)o['d'+(i+1)]") == 1, "spot grid lost its 10-day span"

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
assert out.count("[155,55,114,5,7]") == 1, "written day-5 cell count wrong"
assert "[89,88,71,38]" not in out or out.count("[89,88,71,38]") == 1, "day-4 probe duplicated"
print("OK bytes", len(out.encode("utf-8")), "CRLF", out.count("\r\n"), "backup", bk)
