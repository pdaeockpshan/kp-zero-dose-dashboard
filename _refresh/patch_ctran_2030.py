# Special approved transit teams: swap const CTRAN to the 20:30 read of the
# owner's "10 days SIA Transit" sheet (_xfer_transit_1215d.xlsx, anonymous export).
#
# The 19:32 read is already embedded in this working copy, so this patch is a
# payload replacement, not a first inject. What moved between the two reads:
# day 4 grew from 20 spots / 218 children to 30 spots / 546 children (Haripur,
# Dir Lower, Dikhan, Lakkimrwt filed more spots), and one Charsada spot row lost
# its UC cell in the sheet ("Rajjar 1" filed blank). Days 1-3 and the approved-
# teams register are unchanged, so no consumer needed a new day ceiling.
#
# Day columns stay positional: spots[i][6] index 0 = Day-1, interior nulls kept,
# trailing nulls trimmed. Every consumer derives its own day ceiling from the
# payload, so this patch carries no UI change -- payload plus prose assertions only.
import io, json, re, shutil, time

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
B = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_block_2030.js"
J = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\out\ctran_1215d.json"

PAY = json.load(io.open(J, encoding="utf-8"))
BLOCK = io.open(B, encoding="utf-8", newline="").read().replace("\r\n", "\n").rstrip("\n")

# --- payload guards, before anything is written -----------------------------
assert BLOCK.startswith("const CTRAN={read:'"), "block does not start with the payload header"
assert BLOCK.endswith("};"), "block does not end with the payload terminator"
assert "undefined" not in BLOCK and "NaN" not in BLOCK, "non-numeric literal in block"
assert ("read:'%s'" % PAY["read"]) in BLOCK[:40], "block read stamp != json read stamp"
assert BLOCK.count("\n  [") == len(PAY["spots"]) + (len(PAY["reg"]) + 2) // 3, "block row count != payload rows"
assert len(PAY["reg"]) == 19, "register lines %d" % len(PAY["reg"])
assert sum(x[1] for x in PAY["reg"]) == 618, "register teams %d" % sum(x[1] for x in PAY["reg"])
assert len(PAY["spots"]) == 534, "spot rows %d" % len(PAY["spots"])
for r in PAY["spots"]:
    assert re.match(r"^[A-Z0-9\-]+$", r[0]), r
    d = r[6]
    assert not d or d[-1] is not None, "trailing null kept: %r" % (r,)
    assert all(v is None or (isinstance(v, int) and v >= 0) for v in d), r
    assert len(d) <= 10, "day array longer than the register's 10 columns: %r" % (r,)
mx = max((len(r[6]) for r in PAY["spots"]), default=0)
assert mx == 4, "latest filed day is %d, expected 4" % mx
# Re-derive the day tally with the page's own rule (a 0 cell is filed, a null is not)
# and require the extractor's reported tally to match it.
cell = lambda r, k: r[6][k] if k < len(r[6]) else None
dsp = [sum(1 for r in PAY["spots"] if cell(r, k) is not None) for k in range(4)]
dtot = [sum(cell(r, k) or 0 for r in PAY["spots"]) for k in range(4)]
assert [(d["day"], d["spots"], d["children"]) for d in PAY["days"]] == [
    (k + 1, dsp[k], dtot[k]) for k in range(4)], "extractor day tally != page rule %r %r" % (dsp, dtot)
assert (dsp, dtot) == ([430, 426, 403, 30], [34641, 26276, 23334, 546]), "day tally moved: %r %r" % (dsp, dtot)
filed = [r for r in PAY["spots"] if r[6]]
assert len(filed) == 430, "filed spots %d" % len(filed)
assert sum(v for r in filed for v in r[6] if v) == 84797, "filed children mismatch"
assert sum(r[5] for r in filed) == 499, "filed teams %d" % sum(r[5] for r in filed)
assert sum(r[5] for r in PAY["spots"]) == 620, "approved spot teams %d" % sum(r[5] for r in PAY["spots"])
assert PAY["audit"]["zero_cells"] == 8, "zero cells %d" % PAY["audit"]["zero_cells"]
# The four districts that had day-4 cells at 19:32 must still be present.
d4 = sorted({r[0] for r in PAY["spots"] if cell(r, 3) is not None})
assert d4 == ["DIKHAN", "DIRLOWER", "HARIPUR", "LAKKIMRWT"], "day-4 districts moved: %r" % (d4,)

s = io.open(P, encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR found"
assert s.count("\r\n") == s.count("\n")
s = s.replace("\r\n", "\n")

# --- the copy now in the file is the 19:32 read; refuse to patch anything else
head = re.search(r"const CTRAN=\{read:'[^']*',", s)
assert head and head.group(0).startswith("const CTRAN={read:'2026-12-15',"), "embedded CTRAN is not today's read"
assert "[37,22,73,57]" not in s, "the 20:30 read is already embedded - nothing to patch"
assert "[37,22,73,57]" in BLOCK, "day-4 cell missing from the new block"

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
         if ("cdTran" in ln or "Transit_spots" in ln or "approved transit" in ln.lower())
         and not ln.lstrip().startswith("['")]
for bad in ("on day 1", "at day 1", "the Mansehra spots only"):
    for ln in prose:
        if bad in ln:
            raise SystemExit("hardcoded %r still in a transit line: %s" % (bad, ln[:160]))
assert s.count("function cdTranScoped(){") == 1, "scoped reader lost"
assert s.count("cdTranDayCounts") >= 3, "day-count derivation lost"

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
print("OK bytes", len(out.encode("utf-8")), "CRLF", out.count("\r\n"), "backup", bk)
