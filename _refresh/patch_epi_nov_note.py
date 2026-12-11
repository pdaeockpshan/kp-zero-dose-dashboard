import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp
import srcutil

CFG, VS = dp.load_variants()

OLD = "November 2026 is still in progress (all 37 districts have filed, but EPI-MIS is still compiling the month and entries are still arriving), so it is listed but not downloadable until the month is compiled."
NEW = "November 2026 is complete — all 37 districts filed and the month is compiled at UC grain, so every 2026 month through November is downloadable."

OLD_C = "// 2026 exists only as one Jan-Oct UC total, so it stays in the list"
NEW_C = "// 2026 exists only as one UC year-to-date total, so it stays in the list"

for v in VS:
    assert v.count(OLD) == 1, (v.rel, v.count(OLD))
    assert v.count(OLD_C) == 1, (v.rel, v.count(OLD_C))
    v.text = v.text.replace(OLD, NEW).replace(OLD_C, NEW_C)

dp.check_identical(CFG, VS)
dp.write_variants(VS)
print("OK epi_nov_note")
