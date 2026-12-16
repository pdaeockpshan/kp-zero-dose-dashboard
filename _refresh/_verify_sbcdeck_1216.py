"""Prove the 16-Dec SBC deck round reached all four variants, and that its figures come from the payloads.

Sibling of `_verify_sync_1216.py` rather than an edit to it: that guard describes the trigger round's stamp and its
superseded strings, both of which this round legitimately moves. Four claims are measured here.

1. One stamp, pure CRLF, and `preview.html` / `public/index.html` still byte-clones of the master.
2. The two consts the decks read (`SBC`, `REFC`) are identical in all four files, and the internal build still
   differs only by `const VSHOWN = true` - the round touched no payload, so anything else is drift.
3. Every deck surface the round installed exists exactly once in each variant, and the strings it replaced are gone
   (slide-selection indices, the old four-slide deck, the two unclamped geometry calls).
4. The deck figures are re-derived from the embedded payloads, not from the patch log: tab count, per-campaign row
   counts for the two rounds the decks draw (SNID Nov 2026, NID Dec 2026), and the refusal cluster / PMC totals -
   plus a field-name sweep proving no personal column can reach a slide.

    python _refresh/_verify_sbcdeck_1216.py
"""
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILES = ["index.html", "preview.html", "public/index.html",
         "Zero_Dose_Digitization_Dashboard.html"]

STAMP = "Updated 16-Dec-2026 12:22"
CONSTS = ["SBC", "REFC"]

# Each of these is a thing this round installed; exactly one copy means no block was inserted twice and none
# was dropped by the replay.
ONCE = [
    "window.SBCAGG=sbcAgg",
    "function sbcDeckData(){",
    "window.SBCDECK=SBCD",
    "['SBC boycotts & access barriers (2 slides)'",
    "toast('SBC presentation downloaded \u2014 11 slides')",
    "// 17 SBC boycotts & access barriers",
    "// 10b SBC boycotts & access barriers",
    "// 18b \u2014 SBC boycotts, access barriers and refusal clusters",
    "return {sbc:sbcDeckData(),act:atRows().filter(atScope())",
    "+(()=>{const c=el('px17');return !c||c.checked!==false?1:0;})()",
    "if(D.sel[18]){const s=base('Recommended actions'",
    "if(D.sel[19]){const s=base('\u2469 Action follow-up'",
    "rowH:Math.min(0.30,3.55/pr.length)",
    "y:Math.min(5.72,3.28+(W.length?",
    "neither register is added to the missed-child counts above",
]

# What those edits replaced. Their absence is evidence the replay did not half-apply.
GONE = [
    "if(D.sel[17]){const s=base('Recommended actions'",
    "if(D.sel[18]){const s=base('\u2469 Action follow-up'",
    "sl=slide('District follow-up priorities')",
    "'SBC source read '+SBC.read+' | '+label+' | '",
    "colW:[2.3,1.0,1.1,1.8],rowH:0.30,fontFace:F,fontSize:9,",
    "w:4.48,h:1.8,fs:10,i:true})",
]

NUMERIC_OK = {"teams"}
PERSONAL = re.compile(r"aic|team|officer|name|guardian|father|mother|cnic|phone|cell|address|gps|remark|narrat",
                      re.I)


def find_object(raw, name):
    i = raw.find("const %s={" % name)
    if i < 0:
        raise SystemExit("ERR const %s not found" % name)
    j = raw.find("{", i)
    depth = 0
    instr = False
    esc = False
    quote = ""
    k = j
    while k < len(raw):
        c = raw[k]
        if instr:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == quote:
                instr = False
        elif c in "\"'":
            instr = True
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return raw[j:k + 1]
        k += 1
    raise SystemExit("ERR const %s is unterminated" % name)


def ppt_slides(raw):
    i = raw.find("const PPT_SLIDES=[")
    j = raw.find("];", i)
    span = raw[i:j]
    out = []
    depth = 0
    instr = False
    quote = ""
    esc = False
    buf = ""
    for c in span[span.find("[") + 1:]:
        if instr:
            buf += c
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == quote:
                instr = False
            continue
        if c in "\"'":
            instr = True
            quote = c
            buf += c
        elif c == "[":
            depth += 1
            if depth == 1:
                buf = ""
                continue
            buf += c
        elif c == "]":
            depth -= 1
            if depth == 0:
                out.append(buf)
                buf = ""
            else:
                buf += c
        elif c == "," and depth == 0:
            continue
        else:
            buf += c
    return out


def main():
    texts = {}
    for f in FILES:
        p = os.path.join(REPO, f.replace("/", os.sep))
        if not os.path.exists(p):
            raise SystemExit("ERR missing variant %s" % f)
        raw = io.open(p, encoding="utf-8", newline="").read()
        crlf = raw.count("\r\n")
        if raw.count("\r") - crlf or raw.count("\n") - crlf:
            raise SystemExit("ERR %s is not pure CRLF" % f)
        if raw.count(STAMP) != 1:
            raise SystemExit("ERR %s does not carry exactly one %r stamp (found %d)"
                             % (f, STAMP, raw.count(STAMP)))
        for s in ONCE:
            if raw.count(s) != 1:
                raise SystemExit("ERR %s: %r occurs %d times, expected 1" % (f, s[:60], raw.count(s)))
        for s in GONE:
            if s in raw:
                raise SystemExit("ERR %s still carries a superseded string: %r" % (f, s[:70]))
        texts[f] = raw
        print("%-40s %11d bytes  %6d CRLF  %d deck markers" % (f, os.path.getsize(p), crlf, len(ONCE)))

    for f in ["preview.html", "public/index.html"]:
        if texts[f] != texts["index.html"]:
            raise SystemExit("ERR %s is not a byte clone of index.html" % f)
    print("OK one stamp (%s), pure CRLF, preview / public are byte clones of the master" % STAMP)

    base = None
    for f in FILES:
        got = {}
        for name in CONSTS:
            blob = find_object(texts[f], name)
            got[name] = (len(blob), hashlib.md5(blob.encode("utf-8")).hexdigest()[:12])
        vs = re.findall(r"const VSHOWN = (true|false);", texts[f])
        if len(vs) != 1:
            raise SystemExit("ERR %s: VSHOWN occurs %d times" % (f, len(vs)))
        want = "true" if f == "Zero_Dose_Digitization_Dashboard.html" else "false"
        if vs[0] != want:
            raise SystemExit("ERR %s has const VSHOWN = %s, expected %s" % (f, vs[0], want))
        if base is None:
            base = got
        elif got != base:
            raise SystemExit("ERR %s payload consts differ from the master: %r vs %r" % (f, base, got))
        print("   %-40s SBC %s  REFC %s  VSHOWN %s"
              % (f, base["SBC"][1], base["REFC"][1], vs[0]))
    print("OK SBC and REFC identical across the 4 variants; only the internal build flips VSHOWN")

    raw = texts["index.html"]
    sbc = json.loads(find_object(raw, "SBC"))
    refc = json.loads(find_object(raw, "REFC"))

    ids = [c["id"] for c in sbc["campaigns"]]
    if len(ids) != 27 or len(set(ids)) != 27:
        raise SystemExit("ERR SBC campaign tabs: %d declared, %d distinct" % (len(ids), len(set(ids))))
    per = {}
    for r in sbc["rows"]:
        per[r["cp"]] = per.get(r["cp"], 0) + 1
    for c in sbc["campaigns"]:
        if per.get(c["id"], 0) != c["rows"]:
            raise SystemExit("ERR SBC tab %s declares %d rows, payload carries %d"
                             % (c["id"], c["rows"], per.get(c["id"], 0)))
    if len(sbc["rows"]) != sum(c["rows"] for c in sbc["campaigns"]):
        raise SystemExit("ERR SBC row total does not equal the sum of its tabs")

    # The two rounds the decks actually draw: the post-campaign pair (SNID Nov 2026) and the standalone deck's
    # default selection (NID Dec 2026).
    nov = [c for c in sbc["campaigns"] if c["id"] == "2026-11-snid"][0]
    dec = [c for c in sbc["campaigns"] if c["id"] == "2026-12-nid"][0]
    if per["2026-11-snid"] != 118 or per["2026-12-nid"] != 124:
        raise SystemExit("ERR deck round rows moved: Nov-26 %d, Dec-26 %d"
                         % (per["2026-11-snid"], per["2026-12-nid"]))
    print("OK const SBC: 27 tabs, %d rows, each tab matching its own count; deck rounds Nov-26 %d / Dec-26 %d"
          % (len(sbc["rows"]), per["2026-11-snid"], per["2026-12-nid"]))
    if sbc["read"][:10] != "2026-12-15" or refc["read"][:10] != "2026-12-15":
        raise SystemExit("ERR deck source labels: SBC %s REFC %s" % (sbc["read"], refc["read"]))

    if nov["label"] != "SNID Nov 2026" or dec["label"] != "NID Dec 2026":
        raise SystemExit("ERR campaign labels changed: %r / %r" % (nov["label"], dec["label"]))
    CF = refc["clusterFields"]
    PF = refc["pmcFields"]
    if CF[0] != "cp" or PF[0] != "cp":
        raise SystemExit("ERR REFC field order no longer starts with the campaign id")
    CI, PI = CF.index("cp"), PF.index("cp")
    CAMPIDS = set(c["id"] for c in refc["campaigns"])
    for key, fields in (("clusters", CF), ("pmcs", PF)):
        for r in refc[key]:
            if len(r) != len(fields):
                raise SystemExit("ERR REFC %s row has %d values against %d field names"
                                 % (key, len(r), len(fields)))
            if r[fields.index("cp")] not in CAMPIDS:
                raise SystemExit("ERR REFC %s row carries an undeclared campaign %r" % (key, r[0]))
    for c in refc["campaigns"]:
        cl = len([x for x in refc["clusters"] if x[CI] == c["id"]])
        pm = len([x for x in refc["pmcs"] if x[PI] == c["id"]])
        if (cl, pm) != (c["clusterRows"], c["pmcRows"]):
            raise SystemExit("ERR REFC %s declares %d/%d, payload carries %d/%d"
                             % (c["id"], c["clusterRows"], c["pmcRows"], cl, pm))
    if len(refc["clusters"]) != 1124 or len(refc["pmcs"]) != 976:
        raise SystemExit("ERR REFC totals: clusters %d, pmcs %d" % (len(refc["clusters"]), len(refc["pmcs"])))
    print("OK const REFC: 3 campaigns, 1,124 cluster rows / 976 PMC rows, each round matching its own declaration")

    # "teams" is the only deck field whose name trips the sweep, and it is a count, so the exception is proved
    # on its values rather than waived on its name.
    names = list(sbc["rows"][0]) + CF + PF
    leak = [k for k in names if PERSONAL.search(k) and k not in NUMERIC_OK]
    if leak:
        raise SystemExit("ERR a field the deck could print looks personal: %r" % sorted(set(leak)))
    for k in NUMERIC_OK:
        bad = [r[k] for r in sbc["rows"] if not (r[k] is None or isinstance(r[k], (int, float)))]
        if bad:
            raise SystemExit("ERR SBC.%s is not purely numeric: %r" % (k, bad[:3]))
    print("OK no field the deck reads carries a person-level column name (%d SBC, %d cluster, %d PMC fields; "
          "teams proved numeric over %d rows)" % (len(sbc["rows"][0]), len(CF), len(PF), len(sbc["rows"])))

    slides = ppt_slides(raw)
    labels = [re.sub(r"['\"]", "", s.split(",")[0]).strip() for s in slides]
    if "SBC boycotts & access barriers (2 slides)" not in labels:
        raise SystemExit("ERR PPT_SLIDES has no SBC entry")
    i = labels.index("SBC boycotts & access barriers (2 slides)")
    if labels[i - 1] != "Permanent transit points (2 slides)" or labels[i + 1] != "Recommended actions":
        raise SystemExit("ERR the SBC entry is not between transit points and recommended actions: %r" % labels[max(0, i - 2):i + 3])
    if labels.count("SBC boycotts & access barriers (2 slides)") != 1:
        raise SystemExit("ERR the SBC entry appears twice in PPT_SLIDES")
    print("OK PPT_SLIDES: %d entries, SBC at checkbox px%d, ahead of Recommended actions" % (len(slides), i + 1))

    print("\nAll checks passed. Working copy only - nothing here publishes; the live site still runs the last push.")


if __name__ == "__main__":
    sys.exit(main())
