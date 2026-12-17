# -*- coding: utf-8 -*-
"""Document the 16-Dec-2026 leftovers + approved-transit-teams evening round.

Two files, four edits.

sources.json:
  * manual.sbc.note   - the 22:50 leftovers read (3,141 rows, NID Dec 26 124 -> 149, Bannu restated).
  * manual.ctran.note - the evening transit read (560 spots, 92,643 filed children, the Nowshera
                        double-listing) and how the page publishes the duplication.
  * manual.sbc.howto / manual.ctran.howto - re-pointed at the patch that actually ran
                        (patch_leftover_transit_1216d.py) instead of the section builder.
  * manual.cday.note  - the row-shape correction I claimed was already made in the 16-Dec write-up and
                        had not been: CDLIVE.r is positional arrays in the literal, keyed objects on
                        the page. Both halves matter to whoever writes the next extractor.

SOURCES.md: one new section for the round.

Every figure here was read back out of the payloads and the built page, not typed from memory:
_refresh/out/sbc.json + _refresh/out/ctran.json (the installed sides),
_refresh/out/ctran_1216b.json (the midday side), and the pre-patch master copy
_refresh/_bak_index_before_leftoverstransit_20261216_231159.html (the 15-Dec SBC side) - the last one
re-parsed by brace span, because a regex cannot read these consts. The caption sentence is quoted from
the rendered page.

sources.json is only written if an indent=1 / ensure_ascii=False round-trip reproduces the current file
byte for byte, and every entry this script does not touch is re-checked for equality afterwards.

Run with --apply to write; without it the edits are measured and reported and nothing is saved.
"""
import collections
import hashlib
import io
import json
import os
import re
import shutil
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "SOURCES.md")
SJ = os.path.join(HERE, "sources.json")
OUT = os.path.join(HERE, "out")
BAK = os.path.join(HERE, "_bak_index_before_leftoverstransit_20261216_231159.html")
STAMP = time.strftime("%Y%m%d_%H%M%S")
NOW_HM = time.strftime("%H:%M")
APPLY = "--apply" in sys.argv
ND, EM = "\u2013", "\u2014"

# ---------------------------------------------------------------- provenance of the figures
sb_new = json.load(io.open(os.path.join(OUT, "sbc.json"), encoding="utf-8"))
ct_new = json.load(io.open(os.path.join(OUT, "ctran.json"), encoding="utf-8"))
ct_old = json.load(io.open(os.path.join(OUT, "ctran_1216b.json"), encoding="utf-8"))
assert sb_new["read"] == "2026-12-16T22:50:48+05:00", sb_new["read"]
assert len(sb_new["rows"]) == 3141 and len(sb_new["campaigns"]) == 27 and len(sb_new["audit"]) == 33
assert ct_new["read"] == ct_old["read"] == "2026-12-16"


def brace_span(text, name):
    m = re.search(r"(?:const|let|var)\s+%s\s*=\s*" % name, text)
    assert m, "no %s declaration" % name
    i = m.end()
    depth = 0
    ins = esc = False
    for j in range(i, len(text)):
        ch = text[j]
        if ins:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                ins = False
            continue
        if ch == '"':
            ins = True
        elif ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
            if depth == 0:
                return i, j + 1
    raise AssertionError("unbalanced %s" % name)


raw = io.open(BAK, encoding="utf-8", newline="").read().replace("\r\n", "\n")
a, b = brace_span(raw, "SBC")
sb_old = json.loads(raw[a:b])
assert sb_old["read"] == "2026-12-15T14:17:35+05:00" and len(sb_old["rows"]) == 3116

agg = lambda rows, f: sum(r[f] or 0 for r in rows)


def sbc_side(p):
    d = [r for r in p["rows"] if r["cp"] == "2026-12-nid"]
    st = collections.Counter(r["status"] for r in d)
    why = collections.Counter(r["why"] for r in d)
    ban = [r for r in d if r["d"] == "BANNU"]
    return dict(rows=len(d), dist=len({r["d"] for r in d if r["d"]}), teh=len({r["t"] for r in d if r["t"]}),
                codes=len({r["c"] for r in d if r["c"]}), names=len({r["u"] for r in d if r["u"]}),
                target=agg(d, "target"), covered=agg(d, "covered"), missed=agg(d, "missed"),
                post=agg(d, "postmissed"), na=agg(d, "na"), hh=agg(d, "hh"), areas=agg(d, "areas"),
                teams=agg(d, "teams"), st=st, why=why,
                ban=len(ban), ban_target=agg(ban, "target"), ban_cov=agg(ban, "covered"),
                kp_target=agg(p["rows"], "target"), kp_cov=agg(p["rows"], "covered"),
                kp_miss=agg(p["rows"], "missed"))


O, N = sbc_side(sb_old), sbc_side(sb_new)
assert (O["rows"], N["rows"]) == (124, 149)
assert (O["target"], N["target"]) == (238441, 394366)
assert (O["ban_target"], N["ban_target"]) == (68663, 214800)
assert N["ban"] == 58 and N["ban_cov"] == 0 and O["ban"] == 54
assert (O["kp_target"], N["kp_target"]) == (4432556, 4588481)
assert (O["dist"], N["dist"]) == (12, 14) and (O["codes"], N["codes"]) == (122, 141)
assert (O["na"], N["na"]) == (0, 59)
assert N["why"] == {"Boycott": 96, "Security": 47, "HR": 3, "Unclassified": 2, "Other": 1}
assert O["st"] == {"Not resolved": 110, "Resolved": 7, "Partially resolved": 7}
assert N["st"] == {"Not resolved": 118, "Resolved": 21, "Partially resolved": 10}
BANNU_SHARE = round(100.0 * N["ban_target"] / N["target"], 1)
assert BANNU_SHARE == 54.5, BANNU_SHARE

# the in-place rewrite of the carried NID Dec-26 records, counted from the two payload sides by id
_o = {r["id"]: r for r in sb_old["rows"] if r["cp"] == "2026-12-nid"}
_n = {r["id"]: r for r in sb_new["rows"] if r["cp"] == "2026-12-nid"}
DROPPED = [k for k in _o if k not in _n]
ADDED = sorted((k for k in _n if k not in _o), key=lambda x: int(x.rsplit(":q", 1)[1]))
assert not DROPPED, "carried NID Dec 26 records disappeared: %s" % DROPPED[:4]
assert (len(ADDED), ADDED[0], ADDED[-1]) == (25, "2026-12-nid:q126", "2026-12-nid:q150"), ADDED[:2]
CARRY = len(_o)
CH = {f: sum(1 for k, r in _o.items() if r[f] != _n[k][f]) for f in ("d", "t", "u", "c", "day", "target",
                                                                    "missed", "covered", "status", "why")}
assert CARRY == 124 and CH["target"] == CARRY and CH["missed"] == CARRY, CH
assert (CH["d"], CH["t"], CH["u"], CH["c"]) == (37, 52, 87, 91), CH
assert CH["day"] == 77 and CH["covered"] == 28 and CH["status"] == 25 and CH["why"] == 13, CH
assert not [k for k in _o if _o[k]["d"] is None or _n[k]["d"] is None], "a district went blank between the reads"
C_LOST = sum(1 for k in _o if _o[k]["c"] is not None and _n[k]["c"] is None)
U_GAIN = sum(1 for k in _o if _o[k]["u"] is None and _n[k]["u"] is not None)
U_LOST = sum(1 for k in _o if _o[k]["u"] is not None and _n[k]["u"] is None)
assert (C_LOST, U_GAIN, U_LOST) == (3, 12, 16), (C_LOST, U_GAIN, U_LOST)
DAY_O = sum(1 for r in _o.values() if r["day"] is not None)
DAY_N = sum(1 for r in _n.values() if r["day"] is not None)
COVROWS_O = sum(1 for r in _o.values() if r["covered"] is not None)
COVROWS_N = sum(1 for r in _n.values() if r["covered"] is not None)
COVNULL_N = N["rows"] - COVROWS_N
COVZERO_N = sum(1 for r in _n.values() if r["covered"] == 0)
assert (DAY_O, DAY_N) == (73, 23) and (COVROWS_O, COVROWS_N) == (14, 34)
assert (COVNULL_N, COVZERO_N) == (115, 4), (COVNULL_N, COVZERO_N)
NAROW_O = sum(1 for r in _o.values() if r["na"] is not None)
NAROW_N = sum(1 for r in _n.values() if r["na"] is not None)
KRNA_O = agg(sb_old["rows"], "na")
KRNA_N = agg(sb_new["rows"], "na")
assert (O["na"], N["na"], NAROW_O, NAROW_N) == (0, 59, 1, 8)
assert (KRNA_O, KRNA_N) == (11600, 11659), (KRNA_O, KRNA_N)
DIST_BY = {d: (sum(1 for r in _o.values() if r["d"] == d), sum(1 for r in _n.values() if r["d"] == d))
           for d in sorted({r["d"] for r in _n.values() if r["d"]})}
assert [d for d, (a, b) in DIST_BY.items() if a == 0 < b] == ["MANSEHRA", "ORAKZAI"], DIST_BY
assert all(b >= a for a, b in DIST_BY.values()), "a district lost records on its own rows"


def ct_side(p):
    sp = p["spots"]
    cell = lambda r, k: r[6][k] if k < len(r[6]) else None
    filed = [r for r in sp if r[6]]
    g = collections.defaultdict(list)
    for r in sp:
        g[(r[0], r[2], r[3])].append(r)
    dup = {k: v for k, v in g.items() if len(v) > 1}
    tot = lambda r: sum(v or 0 for v in r[6])
    small = sum(sum(sorted((tot(r) for r in v), reverse=True)[1:]) for v in dup.values())
    large = sum(sum(sorted((tot(r) for r in v), reverse=True)[:-1]) for v in dup.values())
    children = sum(tot(r) for r in filed)
    return dict(rows=len(sp), ids=len(g), reg=len(p["reg"]), reg_teams=sum(x[1] for x in p["reg"]),
                members=sum(x[2] for x in p["reg"]), filed=len(filed), filed_teams=sum(r[5] for r in filed),
                tab_teams=sum(r[5] for r in sp), children=children, dup=len(dup),
                dup_by=collections.Counter(k[0] for k in dup), small=small, large=large,
                keep_max=children - small, keep_min=children - large,
                days=[(k + 1, sum(1 for r in sp if cell(r, k) is not None), sum(cell(r, k) or 0 for r in sp))
                      for k in range(5)], audit=p["audit"])


C, CN = ct_side(ct_old), ct_side(ct_new)
assert (C["rows"], CN["rows"]) == (534, 560) and C["ids"] == CN["ids"] == 531
assert (C["children"], CN["children"]) == (88061, 92643)
assert CN["small"] == 982 and CN["large"] == 4019
assert CN["keep_max"] == 91661 and CN["keep_min"] == 88624
assert CN["dup_by"] == {"NOWSHERA": 26, "BANNU": 3} and C["dup_by"] == {"BANNU": 3} and C["small"] == 0
assert CN["days"] == [(1, 472, 37133), (2, 471, 27784), (3, 446, 24745), (4, 152, 2317), (5, 111, 664)]
assert C["days"] == [(1, 446, 35398), (2, 444, 26872), (3, 419, 23861), (4, 104, 1895), (5, 6, 35)]
assert ct_old["reg"] == ct_new["reg"], "the register text moved between the two 16-Dec reads"

# the 534 -> 560 breakdown, measured row by row against the midday read
ok = collections.defaultdict(list)
for r in ct_old["spots"]:
    ok[(r[0], r[2], r[3])].append(r)
nk = collections.defaultdict(list)
for r in ct_new["spots"]:
    nk[(r[0], r[2], r[3])].append(r)
verbatim = [r for r in ct_old["spots"] if r[6] in [x[6] for x in nk[(r[0], r[2], r[3])]]]
moved = [r for r in ct_old["spots"] if r not in verbatim]
extended = [r for r in moved if any(len(x[6]) >= len(r[6]) and x[6][:len(r[6])] == r[6] for x in nk[(r[0], r[2], r[3])])]
restated = [r for r in moved if r not in extended]
assert (len(verbatim), len(extended), len(restated)) == (453, 80, 1), (len(verbatim), len(extended), len(restated))
EXT_BY = collections.Counter(r[0] for r in extended)
assert sum(EXT_BY.values()) == 80 and restated[0][3] == "CAT. D HOSPITAL MANKI SHAREEF"
assert restated[0][6] == [108, 73, 48]
assert sorted([tuple(x[6]) for x in nk[(restated[0][0], restated[0][2], restated[0][3])]]) == \
    sorted([(107, 8, 35, 2), (107, 8, 35, 2, 0)])
NEW_IDS = [k for k in nk if k not in ok]
assert not NEW_IDS, "a spot identity appeared that the midday read never had: %r" % (NEW_IDS[:3],)
NWR = [r for r in ct_new["spots"] if r[0] == "NOWSHERA"]
nw_ids = {(r[2], r[3]) for r in NWR}
nw_tot = lambda r: sum(v or 0 for v in r[6])
assert (len(NWR), len(nw_ids), sum(r[5] for r in NWR), sum(nw_tot(r) for r in NWR)) == (52, 26, 60, 5001)
NWL = [x for x in ct_new["reg"] if x[0] == "NOWSHERA"][0]
assert NWL[1] == 30, NWL
BAN_DUP = [k for k, v in nk.items() if len(v) > 1 and k[0] == "BANNU"]
assert len(BAN_DUP) == 3 and all(not r[6] for k in BAN_DUP for r in nk[k]), "the Bannu pairs now file something"

# how the +26 rows arrived. Probe-checked against both payloads: every Nowshera spot identity now sits on two
# tab lines, the other districts kept their row count, and only six Nowshera spots file children on both lines
NW_OLD = [r for r in ct_old["spots"] if r[0] == "NOWSHERA"]
NW_KEYS = [k for k in nk if k[0] == "NOWSHERA"]
assert (len(NW_OLD), len(NWR), len(NW_KEYS)) == (26, 52, 26)
assert {(r[2], r[3]) for r in NW_OLD} == {(r[2], r[3]) for r in NWR}, "a Nowshera spot came or went"
assert all(len(nk[k]) == 2 for k in NW_KEYS) and sum(len(v) for k, v in nk.items() if k[0] == "NOWSHERA") == 52
assert all(len(v) == 1 for k, v in nk.items() if k[0] not in ("NOWSHERA", "BANNU"))
assert sum(1 for r in NW_OLD if any(x[6] == r[6] for x in nk[(r[0], r[2], r[3])])) == 25
NW_BOTH = sorted(k for k in NW_KEYS if sum(1 for r in nk[k] if nw_tot(r)) > 1)
assert [k[2] for k in NW_BOTH] == ["SHEERNY KOTAY STOP", "CAT. D HOSPITAL MANKI SHAREEF", "DHQ HOSPITAL",
                                   "HOSPITAL CHUNGI", "KABAR BAZAR", "TARU JABBA STOP"], NW_BOTH
NW_ONE = [k for k in NW_KEYS if k not in NW_BOTH]
assert len(NW_ONE) == 20 and all(sum(1 for r in nk[k] if nw_tot(r)) == 1 for k in NW_ONE)
NW_BLANK = sum(1 for k in NW_ONE for r in nk[k] if not r[6])
assert NW_BLANK == 19, NW_BLANK
NW_TOLL = [k for k in NW_ONE if k[2] == "MOTORWAY TOLL PLAZA"]
assert len(NW_TOLL) == 1 and [r[6] for r in nk[NW_TOLL[0]] if not nw_tot(r)] == [[None, None, None, None, 0]]
assert sum(1 for k in NW_KEYS if nk[k][0][6] == nk[k][1][6]) == 1, "TARU JABBA STOP is no longer a twin copy"
NW_SMALL = sum(sum(sorted((nw_tot(r) for r in nk[k]), reverse=True)[1:]) for k in NW_KEYS)
assert NW_SMALL == CN["small"] == 982
NW_T = lambda sp, k: sum((r[6][k] or 0) for r in sp if k < len(r[6]))
NW_C = lambda sp: sum(nw_tot(r) for r in sp)
REST_OLD = [r for r in ct_old["spots"] if r[0] != "NOWSHERA"]
REST_NEW = [r for r in ct_new["spots"] if r[0] != "NOWSHERA"]
assert (len(REST_OLD), len(REST_NEW)) == (508, 508)
ATTR = [(k + 1, NW_T(ct_new["spots"], k) - NW_T(ct_old["spots"], k), NW_T(NWR, k) - NW_T(NW_OLD, k))
        for k in range(5)]
assert ATTR == [(1, 1735, 1735), (2, 912, 887), (3, 884, 856), (4, 422, 240), (5, 629, 78)], ATTR
NW_GAIN, REST_GAIN = NW_C(NWR) - NW_C(NW_OLD), NW_C(REST_NEW) - NW_C(REST_OLD)
assert (NW_C(NW_OLD), NW_C(NWR)) == (1205, 5001) and (NW_GAIN, REST_GAIN) == (3796, 786)
assert NW_GAIN + REST_GAIN == CN["children"] - C["children"] == 4582
NW_SHARE = round(100.0 * NW_GAIN / (CN["children"] - C["children"]), 1)
assert NW_SHARE == 82.8, NW_SHARE
assert len({r[0] for r in ct_old["spots"]}) == len({r[0] for r in ct_new["spots"]}) == 19
assert len({r[0] for r in REST_NEW}) == 18, len({r[0] for r in REST_NEW})

# the sentence the page actually renders, re-derived here with cdTranCap's own algorithm (group by
# (district, ucCode, spotName) in first-appearance order, count the smaller row of each group, label the
# districts through DNAME) so the registry quotes a derived string rather than one typed from memory
DNAME_MAP = {"DIKHAN": "DI Khan", "LAKKIMRWT": "Lakki Marwat", "KOHISTANUPPER": "Kohistan Upper",
             "KOHISTANLOWER": "Kohistan Lower", "KOLAIPALAS": "Kohistan Palas", "TORGHAR": "Tor Ghar",
             "DIRLOWER": "Dir Lower", "DIRUPPER": "Dir Upper", "ABOTABAD": "Abbottabad", "BAJOUR": "Bajaur",
             "CHITRALUPPER": "Chitral Upper", "CHITRALLOWER": "Chitral Lower", "WAZIR-N": "Wazir-N",
             "WAZIR-S Lower": "Wazir-S Lower", "WAZIR-S Upper": "Wazir-S Upper"}


def dname(d):
    if d in DNAME_MAP:
        return DNAME_MAP[d]
    return " ".join(w[:1] + w[1:].lower()
                    for w in re.sub(r"^WAZIR-S", "Wazir-S", d).split(" "))


_g = collections.OrderedDict()
for r in ct_new["spots"]:
    _g.setdefault((r[0], r[2], r[3]), []).append(r)
_dd, _ex, _ns = collections.OrderedDict(), 0, 0
for k, v in _g.items():
    if len(v) < 2:
        continue
    a = sorted((sum(x or 0 for x in r[6]) for r in v), reverse=True)
    _ex += sum(a[1:])
    _ns += len(a) - 1
    d = v[0][0]
    _dd[d] = _dd.get(d, 0) + len(a) - 1
assert (_ns, _ex, list(_dd)) == (sum(CN["dup_by"].values()), CN["small"], ["BANNU", "NOWSHERA"]), (_ns, _ex, list(_dd))
CAP_SENT = ("%s spot rows repeat a spot already listed on the tab (%s), so at least %s of the children in the "
            "day columns are filed twice. The sheet is followed exactly, so those rows are not merged here."
            % (format(_ns, ","), ", ".join("%s %d" % (dname(k), n) for k, n in _dd.items()), format(_ex, ",")))
assert CAP_SENT.startswith("29 spot rows repeat a spot already listed on the tab (Bannu 3, Nowshera 26), so at least 982 ")

# the four files the verification clicks left in Downloads, listed off the disk so the write-up cannot drift
# from what is actually there (names carry export scope and dates only, never a person)
DL_DIR = os.path.expanduser(os.path.join("~", "Downloads"))
DL_SIZES = {20448, 195, 24178, 11107}
DL_FILES = sorted((os.path.getsize(os.path.join(DL_DIR, nm)), nm) for nm in os.listdir(DL_DIR)
                  if os.path.isfile(os.path.join(DL_DIR, nm)) and nm.startswith("SBC_")
                  and os.path.getsize(os.path.join(DL_DIR, nm)) in DL_SIZES)
assert [sz for sz, _ in DL_FILES] == [195, 11107, 20448, 24178], DL_FILES
DL_TXT = ", ".join("`%s` (%d B)" % (nm, sz) for sz, nm in DL_FILES)


# the install receipt, re-measured off the two files rather than quoted from the patch log, so the write-up
# cannot keep a figure the patched master no longer shows
MASTER = os.path.join(os.path.dirname(HERE), "index.html")


def file_figs(path):
    b = io.open(path, "rb").read()
    t = b.decode("utf-8")
    return dict(bytes=len(b), crlf=t.count("\r\n"), lone=t.count("\r") - t.count("\r\n"),
                sha=hashlib.sha1(b).hexdigest()[:10])


def lit_lf(path, name):
    n = io.open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    s, e = brace_span(n, name)
    return e - s


def lit_raw(path, name):
    t = io.open(path, encoding="utf-8", newline="").read()
    s, e = brace_span(t, name)
    return e - s


OLD_F, NEW_F = file_figs(BAK), file_figs(MASTER)
SBC_LF_OLD, SBC_LF_NEW = lit_lf(BAK, "SBC"), lit_lf(MASTER, "SBC")
CT_LF_OLD, CT_LF_NEW = lit_lf(BAK, "CTRAN"), lit_lf(MASTER, "CTRAN")
CT_RAW_OLD, CT_RAW_NEW = lit_raw(BAK, "CTRAN"), lit_raw(MASTER, "CTRAN")
assert (SBC_LF_OLD, SBC_LF_NEW) == (lit_raw(BAK, "SBC"), lit_raw(MASTER, "SBC")), "SBC spans lines"
assert (NEW_F["bytes"], NEW_F["crlf"], NEW_F["lone"], NEW_F["sha"]) == \
    (29009987, 31348, 0, "5f6b87ab6c"), NEW_F
assert (OLD_F["bytes"], OLD_F["crlf"], OLD_F["sha"]) == (28999290, 31322, "c0fb4a2433"), OLD_F
SPANS = ("the master went %s — **%s B** (%s — **%s** CRLF pairs, %d lone CR, sha1 `%s`); the `SBC` object "
         "literal %s — **%s** chars, a single physical line so the same in either unit, and the `CTRAN` object "
         "literal %s — **%s** chars normalised to LF where the same span reads %s — %s raw because that block "
         "carries %d then %d internal line breaks (a unit difference, not a lost byte)"
         % (format(OLD_F["bytes"], ","), format(NEW_F["bytes"], ","), format(OLD_F["crlf"], ","),
            format(NEW_F["crlf"], ","), NEW_F["lone"], NEW_F["sha"], format(SBC_LF_OLD, ","),
            format(SBC_LF_NEW, ","), format(CT_LF_OLD, ","), format(CT_LF_NEW, ","),
            format(CT_RAW_OLD, ","), format(CT_RAW_NEW, ","), CT_RAW_OLD - CT_LF_OLD, CT_RAW_NEW - CT_LF_NEW))



# ------------------------------------------------------------------- sources.json texts
SBC_NOTE = (
    "Boycotts and access barriers per campaign tab, 2022-2026: 27 verified tabs, one row per barrier record "
    "(id = campaign ID + ':q' + ordinal, which each row also carries verbatim in its row field; it runs "
    "contiguously from 2 per tab under the header row, so it is a projection ordinal over the rows the extractor "
    "kept rather than a pointer that survives a later edit). Embedded read "
    "2026-12-16T22:50:48+05:00 - 3,141 rows over 33 audit entries and 12 standing notes, against 3,116 in the "
    "15-Dec 14:17 read. Only one tab moved: 26 tabs are byte-identical as ordered lists on the sanitized key "
    "tuple (the installer asserts exactly that), and 'NID Dec 26' went 124 -> 149 records. That single tab is "
    "the whole province delta - initial under-5 target 238,441 -> 394,366, covered 1,109 -> 4,168, Final Still "
    "missed 237,332 -> 390,139, Still after NA & Ref 206,832 -> 342,487, households 107,137 -> 109,016, areas "
    "314 -> 330, teams 1,027 -> 1,066, and the tab's NA column 0 -> 59 children (1 -> 8 rows, KP-wide NA "
    "11,600 -> 11,659) - so KP-wide "
    "(4,432,556 -> 4,588,481 target, 827,145 -> 830,204 covered, 2,636,725 -> 2,789,532 missed) rose because "
    "the district restated a baseline, not because 25 new barriers appeared. Inside that tab BANNU restated its "
    "per-UC targets roughly threefold on 54 -> 58 records (68,663 -> 214,800, covered still 0), which is 54.5% "
    "of the tab's target from one district, and MANSEHRA plus ORAKZAI joined it: 12 -> 14 districts, 27 -> 36 "
    "tehsils, 122 -> 141 distinct UC codes (99 -> 120 distinct UC names). Ids held as the join key across the "
    "two reads - 0 dropped, 25 added at q126-q150, carried order preserved - but the tab rewrote the 124 "
    "records it already had: all 124 changed target, 37 switched from one named district to another, 52 from one "
    "tehsil to another, 88 from one set UC code to another and 3 lost theirs, none between blank and named. So "
    "the new districts are re-parenting as much as new filing, and NID Dec 26 per-district figures are not "
    "comparable row-for-row between the two reads - only the record count and the tab total are. The day column "
    "thinned while the money columns grew: 73 -> 23 rows carry a parseable day. Resolution improved unevenly - "
    "Not resolved 110 -> 118, Partially 7 -> 10, Resolved 7 -> 21 - and the barrier mix is Boycott 96 / Security "
    "47 / HR 3 / Unclassified 2 / Other 1, with the last two categories new rows counted by the tab's own audit "
    "as unknown_category.why=2 rather than guessed into an existing code. That audit note is the disclosure "
    "channel: campaign_period_match 116 -> 149 with unrecognized_campaign=8 gone, invalid_boycottID 107 -> 122, "
    "invalid_numeric.day=116 (day cells holding non-numeric text, nulled rather than parsed out of the narrative) "
    "and unknown_category.why=2 added, rows_without_geography_skipped 1,022 -> 1,005, "
    "unmatched_geography.u 23 -> 28, duplicate_safe_signature groups 0. Only columns on the exact normalized "
    "header allowlist survive; names, CNIC, phone numbers, addresses, Area Name, Demand Boycott, reason "
    "narratives, actions, influencers, remarks, dates and helper columns are never selected, and validate() "
    "rejects an off-allowlist key, an off-enum barrier or status, an off-register geography value, or a note not "
    "on the fixed list. District, tehsil and UC text is revalidated against the local EPI register; unmatched "
    "values stay null and the page labels them 'not matched / recorded' rather than inventing a parent. Blank "
    "numbers stay null, never zero - in NID Dec-26, 115 of 149 records carry no coverage figure and read as a "
    "dash, while the 4 keyed zeros still read 0 and 34 rows read a number. 'missed' is the source's own Final Still missed and 'postmissed' its "
    "Still after NA & Ref; neither is derived. Resolution is the barrier's status, not a vaccination outcome, and "
    "Security/HR barriers are not treated as SBC failures. The target column is the source's initial under-5 "
    "figure, so the KPI, register header and exports switch between 'Under-5 target' and 'Initial under-5 "
    "missed' per tab. Excluded or unavailable by name: 'Border UC's' (ambiguous source period, not requested), "
    "'All Data' (a partial helper copy, not the archive), 'fIPV/ CR/ OBR Aug 2023' (period not verified), and "
    "'OBR June 2023', 'fIPV/ SNID May 23', 'SNID Mar 23' (no header found in the first 12 rows). The audit block "
    "keeps per-tab counts (invalid boycott IDs, dropped day values, rows skipped for no geography, unmatched "
    "geography, campaign/period disagreements) so the page can state its own data quality.")

CTR_NOTE = (
    "16-Dec-2026 evening read, installed 23:11 by patch_leftover_transit_1216d.py in place of the same date's "
    "14:54 midday copy - both carry read '2026-12-16', because the sheet stamps a date and not a time, so the "
    "patch proves which copy is embedded by asserting the newest day arrays rather than the read string. The "
    "approved-teams register is byte-identical at 19 lines / 618 teams / 1,236 members, status still Done 11 + "
    "done 8, so this refresh moved filings, not approvals. The spot tab went 534 -> 560 rows without gaining one "
    "spot identity - 531 distinct (district, UC code, spot name) identities in both reads - because NOWSHERA's "
    "block is now listed twice: each of its 26 spot identities carries two tab lines (26 -> 52 rows) and its "
    "team sum doubled 30 -> 60 against the 30 still on its own district line, while the other 18 districts kept "
    "their 508 rows. Row by row, 453 of the 534 carried rows arrived with the same day array, 80 only extended "
    "it (MANSEHRA 20, MARDAN 19, DIKHAN 19, MALAKAND 13, ABOTABAD 7, LAKKIMRWT 1, KHYBER 1) and 1 was restated "
    "in place: NOWSHERA / MANKI SHAREEF / 33202029 / CAT. D HOSPITAL MANKI SHAREEF [108,73,48] -> [107,8,35,2], "
    "so day-2 lost 65 children, and that spot's second line reads [107,8,35,2,0]. Most of the second block is "
    "new filing rather than a second count - 20 identities file on only one of their two lines, 19 of them "
    "because the carried line holds an empty day array and MOTORWAY TOLL PLAZA's holds only a day-5 zero. 6 "
    "file on both lines (SHEERNY KOTAY STOP, CAT. D HOSPITAL MANKI SHAREEF, DHQ HOSPITAL, HOSPITAL CHUNGI, KABAR "
    "BAZAR and TARU JABBA STOP, the last listed twice with the identical array [100,80,52,1,6]) and the smaller "
    "half of those six is the 982 children that cannot both be true - collapsing each repeated identity to one "
    "row would read 91,661 keeping the larger block or 88,624 keeping the other. By district, Nowshera went "
    "1,205 -> 5,001 "
    "filed children (+3,796) while the other 508 rows went 86,856 -> 87,642 (+786), so the re-listed district "
    "supplies 82.8% of the province's +4,582; day by day it is the whole of day 1 (35,398 -> 37,133, +1,735 all "
    "Nowshera), 887 of day 2's +912, 856 of day 3's +884, 240 of day 4's +422 and only 78 of day 5's +629. Days "
    "1-5: 446/35,398 -> 472/37,133, 444/26,872 -> 471/27,784, 419/23,861 -> 446/24,745, 104/1,895 -> 152/2,317, "
    "6/35 -> 111/664; filed rows 447 -> 473 (all 26 added Nowshera lines file something), filed teams 519 -> "
    "549, tab teams 620 -> 650, filed children 88,061 -> 92,643 (168.7 per team). "
    "Audit: total_blank_rows 3 -> 28 carrying 987 -> 4,547 children, filed-zero cells 14 -> 41, district_fixed "
    "steady at 2, total_gap_rows 0 / total_gap 0 (the sheet's own total still never contradicts its day "
    "columns). The page publishes the as-read 92,643 because the dashboard follows the tab exactly and nothing "
    "is re-keyed or merged in the payload, and cdTranCap now derives the disclosure sentence at runtime from the "
    "same (district, UC code, spot name) key the patch asserts - today it renders '{cap}' - so the sentence "
    "shrinks and then disappears on its own once the owner de-duplicates the tab. The 3 BANNU pairs predate this "
    "read (they were already duplicated on 15-Dec and 16-Dec midday) and file nothing, so they add 0 children to "
    "that figure. Day columns stay positional (index 0 = Day-1, interior nulls kept, trailing trimmed) and every "
    "consumer derives its own day ceiling, so day 5 opening up needed no UI change - which is why no transit "
    "string on the page was edited for this read either. 'Copy of District wise details' is the sheet's stale "
    "duplicate and is never read. Transit children stay out of the district coverage totals. Only the owner "
    "edits the sheet.").replace("{cap}", CAP_SENT)
assert "{cap}" not in CTR_NOTE
for frag in ("26 -> 52 rows", "1,205 -> 5,001", "86,856 -> 87,642", "+1,735 all Nowshera",
             "82.8% of the province's +4,582", "the smaller half of those six is the 982"):
    assert frag in CTR_NOTE, frag

SBC_HOWTO_OLD = "(idempotent, keeps pure CRLF, never touches another payload or the stamp)."
SBC_HOWTO_NEW = (
    "(idempotent, keeps pure CRLF, never touches another payload or the stamp). That one is the section "
    "builder, so a later data re-read must NOT replay it: it would rebuild the pane and undo "
    "patch_sbcdeck_1216.py's deck bridge. A refresh of the same workbook swaps only the const SBC={...} "
    "literal by brace span, which is what patch_leftover_transit_1216d.py did for the 16-Dec 22:50 read - it "
    "runs extract_sbc.validate() first, asserts the embedded text equals its own json.dumps serialization (so it "
    "is not guessing the shape), asserts the 26 tabs it is not installing are identical as ordered lists, "
    "refuses to write if any consumer line carries a hardcoded figure, dry-runs by default and lands through a "
    "temp file + os.replace.")

CTR_HOWTO_OLD = ("patch_ctran_1216.py for the 16-Dec 05:01 one and patch_ctran_1216b.py for the 16-Dec midday "
                 "one: when two reads share a date, the patch asserts the newest day array it is installing, "
                 "not just the read date:")
CTR_HOWTO_NEW = ("patch_ctran_1216.py for the 16-Dec 05:01 one and patch_ctran_1216b.py for the 16-Dec midday "
                 "one and patch_leftover_transit_1216d.py for the 16-Dec 23:11 evening one (a combined round: it "
                 "re-installs const SBC from out/sbc.json and const CTRAN from out/ctran_block.js in one guarded "
                 "pass): when two reads share a date, the patch asserts the newest day array it is installing, "
                 "not just the read date, and it asserts the emitted block's row count equals len(payload.spots) "
                 "so a truncated emit cannot land:")

CDAY_OLD = ("37 district rows over 28 columns "
            "(d,dv,tg,hp,hv,vh,tgo,vo,na,ref,rm,sna,srf,sm,left,zd,v1-v4,hp1-4,hv1-4), totalling target "
            "6,320,355")
CDAY_NEW = ("37 district rows over 28 columns "
            "(d,dv,tg,hp,hv,vh,tgo,vo,na,ref,rm,sna,srf,sm,left,zd,v1-v4,hp1-4,hv1-4). Two-stage row shape, and "
            "both halves matter: in the embedded literal CDLIVE.r is positional arrays indexed against "
            "CDLIVE.k, and the statement immediately after the const rewrites them into keyed objects "
            "(CDLIVE.r=CDLIVE.r.map(a=>{const o={};CDLIVE.k.forEach((x,i)=>o[x]=a[i]);return o;})), so a payload "
            "tool reads and writes arrays while a page consumer reads r.d / r.tg - the 16-Dec write-up called "
            "the rows 'keyed objects, not positional arrays', which is only half true and is corrected by this "
            "registry edit (16-Dec " + NOW_HM + ") rather than when first claimed. Totalling target 6,320,355")

# ------------------------------------------------------------------- SOURCES.md section
SEC = """
## Leftovers and approved transit teams re-read (16-Dec-2026, 22:50{sep}23:11)

Owner instruction: *"chief check the opened site of leftovers and approved transit teams data and update
dashboard please."* Both sources were already open in the built-in browser and were read the way they are always
read - the owner's own shared Google sheets through the anonymous GViz / export route, no cookies, no owner
session, nothing written back to either sheet. The leftovers workbook is the one `extract_sbc.py` already owns
(*"Leftovers due to Boycott or Any other reason - details and Status Sheet"*), so this is an SBC re-read rather
than a new module; the transit register is *"10 days SIA Transit"* behind `CTRAN`. One patch carried both:
`_refresh/patch_leftover_transit_1216d.py`, dry first, then `--apply` at 23:11 behind
`_refresh/_bak_index_before_leftoverstransit_20261216_231159.html`.

### The leftovers register moved on one tab, and that tab moved by restating a district

`SBC.read` 2026-12-15T14:17:35+05:00 {arrow} **2026-12-16T22:50:48+05:00**; 27 tabs, **3,141 rows** (was 3,116),
33 audit entries, 12 standing notes. Twenty-six tabs are unchanged *as ordered lists* - the installer compares
every non-Dec row on the sanitized key tuple and aborts if one moved - so the whole delta is
**NID Dec 26, 124 {arrow} 149 records**.

| NID Dec 26 | 15-Dec read | 16-Dec read |
| --- | --- | --- |
| barrier records | 124 | **149** |
| districts / tehsils / distinct UC codes | 12 / 27 / 122 | **14 / 36 / 141** |
| initial under-5 target | 238,441 | **394,366** |
| covered / Final Still missed / after NA & Ref | 1,109 / 237,332 / 206,832 | **4,168 / 390,139 / 342,487** |
| NA children / rows holding one | 0 on 1 row | **59 on 8 rows** |
| households / areas / teams | 107,137 / 314 / 1,027 | **109,016 / 330 / 1,066** |
| status | 110 not resolved / 7 partial / 7 resolved | **118 / 10 / 21** |

**The headline growth is a restatement, not 25 new barriers.** Bannu's per-UC targets went 68,663 {arrow}
**214,800** on 54 {arrow} 58 records with covered still 0 - 54.5 % of the tab's target from one district - while
MANSEHRA and ORAKZAI joined the tab for the first time. Province-wide `SBC` therefore moves 4,432,556 {arrow}
**4,588,481** target, 827,145 {arrow} **830,204** covered, 2,636,725 {arrow} **2,789,532** Final Still missed, and
a reader who compares this round with the 15-Dec one without knowing that is what happened will mistake a
baseline edit for 25 fresh boycotts. The page's own framing stays what it has always been: these are **barrier
records, not unique children**, no cross-campaign child total is offered, and `missed` / `postmissed` are the
source's own columns, never derived.

**The 25 added rows are the small part {sep} the tab also rewrote the 124 records it already carried.** Ids held
as the join key (0 dropped, 25 added at `q126`{sep}`q150`, order of the carried set preserved), but all 124
carried rows changed their `target`, and geography moved with them: 37 switched from one named district to
another, 52 from one tehsil to another, 88 from one set UC code to another with 3 losing theirs, and on the UC
*name* column 12 rows gained a register match while 16 lost one {sep} the mirror of `unmatched_geography.u`
23 {arrow} 28. No district went between blank and named, so this is re-parenting inside the register rather than
new matching. That is also how
MANSEHRA and ORAKZAI appear: the district sets went 12 {arrow} 14 while BAJOUR 1{arrow}2, KHYBER 1{arrow}3,
KURRAM 1{arrow}6, MOHMAND 8{arrow}11 and TANK 7{arrow}11 absorbed rows. Consequence for anyone trending this
tab: **per-district figures on NID Dec 26 are not comparable row-for-row between the two reads** {sep} only the
record count and the tab total are {sep} so the 15-Dec district table should not be charted against this one
without that caveat. The `day` column went the other way from the coverage columns: 73 {arrow} 23 rows carry a
parseable day, and the tab's new `invalid_numeric.day=116` entry is the extractor's own count of day cells that
held non-numeric text and were nulled rather than guessed (blank cells are not counted there). `covered` filled
in the opposite direction, 14 {arrow} 34 rows.

The tab's audit note carries the data-quality side rather than the page inventing it:
`campaign_period_match` 116 {arrow} **149** with `unrecognized_campaign`=8 gone, `invalid_boycottID`
107 {arrow} **122**, `invalid_numeric.day=116` and `unknown_category.why=2` newly present,
`rows_without_geography_skipped` 1,022 {arrow} **1,005**, `unmatched_geography.u` 23 {arrow} **28**, duplicate
signatures 0. The barrier mix on the tab is Boycott 96 / Security 47 / HR 3 / Unclassified 2 / Other 1, and those
last two rows are exactly what `unknown_category.why=2` is counting.

### The transit register: same approvals, one district listed twice, and a day 5 that opened up

`CTRAN.read` stays `2026-12-16` {sep} the sheet stamps a date, not a time {sep} so the installer proves which copy
is embedded by asserting the day-5 arrays (`[131,99,71,20,1]`, `[42,31,25,5,0]`, `[23,21,17,9,0]`,
`[107,8,35,2]`, `[157,125,103,78,8]`) absent from the file before the swap and present exactly once after, and by
carrying the identical row `[100,80,52,1,6]` (TARU JABBA STOP) twice, as the tab does.

| transit measure | midday read | evening read |
| --- | --- | --- |
| approved register | 19 lines / 618 teams / 1,236 members | **byte-identical** |
| spot rows / spot identities | 534 / 531 | **560 / 531** |
| filed rows / filed teams / children | 447 / 519 / 88,061 | **473 / 549 / 92,643** |
| tab team sum vs district lines | 620 vs 618 | **650 vs 618** |
| day 1 | 446 / 35,398 | **472 / 37,133** |
| day 2 | 444 / 26,872 | **471 / 27,784** |
| day 3 | 419 / 23,861 | **446 / 24,745** |
| day 4 | 104 / 1,895 | **152 / 2,317** |
| day 5 | 6 / 35 | **111 / 664** |
| blank-total rows / their children | 3 / 987 | **28 / 4,547** |
| filed-zero cells | 14 | **41** |

Row by row against the midday read: **453** of the 534 carried rows arrived with the same day array, **80**
extended it (MANSEHRA 20, MARDAN 19, DIKHAN 19, MALAKAND 13, ABOTABAD 7, LAKKIMRWT 1, KHYBER 1) and **1** was
restated rather than extended {sep} NOWSHERA / MANKI SHAREEF / 33202029 / *CAT. D HOSPITAL MANKI SHAREEF*,
`[108, 73, 48]` {arrow} `[107, 8, 35, 2]`, so day 2 lost 65 children in place and that spot's second line reads
`[107, 8, 35, 2, 0]`. No spot identity is new, and no other district gained a line: the other 18 districts kept
their **508** rows, so all **+26** are Nowshera listing each of its 26 spots on a second tab line.

**Which part of the growth is first-time filing and which is a second count.** Nowshera went
**1,205 {arrow} 5,001** filed children while those other 508 rows went **86,856 {arrow} 87,642**, so the
re-listed district supplies **82.8 %** of the province's **+4,582**. Per day, and how much of each rise is
Nowshera's:

| day | KP children | change | Nowshera part |
| --- | --- | --- | --- |
| 1 | 35,398 {arrow} 37,133 | **+1,735** | **+1,735**, all of it |
| 2 | 26,872 {arrow} 27,784 | +912 | +887 |
| 3 | 23,861 {arrow} 24,745 | +884 | +856 |
| 4 | 1,895 {arrow} 2,317 | +422 | +240 |
| 5 | 35 {arrow} 664 | +629 | +78 |

20 of the 26 spots file on only one of their two lines {sep} 19 because the carried line holds an empty day
array, and MOTORWAY TOLL PLAZA's holds nothing but a day-5 zero {sep} so their children are first-time figures
rather than a second count. Six file on both lines (*SHEERNY KOTAY STOP, CAT. D HOSPITAL MANKI SHAREEF,
DHQ HOSPITAL, HOSPITAL CHUNGI, KABAR BAZAR, TARU JABBA STOP*, the last listed twice with the identical array
`[100,80,52,1,6]`), and the smaller half of those six is the 982 that cannot both be true.

**The duplication is published, not hidden.** At least **982** of the 92,643 filed children are the same spot
filed twice {sep} the smaller half of the six Nowshera pairs that file on both lines. Collapsing each repeated
identity to a single row would
read **91,661** keeping the larger block or **88,624** keeping the other; the page shows the as-read 92,643
because the dashboard follows the sheet exactly, and `cdTranCap` now derives its disclosure sentence at runtime
from the same (district, UC code, spot name) key the patch asserts. What it renders today, verbatim:

> "{cap}"

Because that sentence is derived, it shrinks and then vanishes on its own the moment the owner de-duplicates the
tab {sep} it is not a hardcoded accusation sitting in the page. The three BANNU pairs predate this read (they were
already duplicated on the 15-Dec and 16-Dec midday reads) and file nothing, so they contribute 0 children to the
figure while still being named in the row count, and the pre-existing teams clause still reports the
650-vs-618 gap with its "(Nowshera 60 against 30)" detail.

### Registry corrections applied in this write-up

Two things `manual.*` stated wrongly were fixed here rather than carried forward, both found by re-deriving the
figures from the payloads instead of from the previous note.

**`CDLIVE` rows are arrays in the literal and objects on the page.** My 16-Dec write-up said the `CDLIVE`
row-shape note was *"now fixed in the registry"*. It was not {sep} no
registry edit was made that round {sep} so the correction is applied here and the false claim is on the record.
In the embedded literal `CDLIVE.r` is a list of **positional arrays** indexed against `CDLIVE.k`
(`d,dv,tg,...,hv4`), and the statement immediately after the const turns them into keyed objects:

```js
CDLIVE.r=CDLIVE.r.map(a=>{const o={};CDLIVE.k.forEach((x,i)=>o[x]=a[i]);return o;});
```

Both halves of the earlier contradiction were real observations of different stages: `_patch_1215h.py` and every
payload comparison read arrays, while `cdRegRows()`, `cdTranScoped()` and the rest of the page read
`r.d` / `r.tg`. `manual.cday.note` now states the two-stage shape, which is what the next extractor needs before
it touches that const. The figures in the 16-Dec write-up were correct either way.

**`SBC` row ids use `:q`, not `:r`.** `manual.sbc.note` described them as *"campaign ID + ':r' + GViz projection
ordinal"*. Both the installed payload and the pre-patch backup were re-parsed for this write-up: 3,141 and 3,116
rows respectively, and every id in both ends `:q{ordinal}` with the ordinal equal to the row's own `row` field,
running contiguously from 2 (header on row 1) inside each campaign tab. The note now says that, and adds the part
that matters for a future refresh: the ordinal is over the rows the extractor kept, so it is not a pointer that
survives a later edit of the tab. No id changed between the two reads beyond the 25 added NID Dec-26 records.

### What was checked, and what this round deliberately did not do

Nothing in the transit or SBC prose was edited, because every figure on both surfaces is derived from the two
consts at runtime; the installer's consumer sweep instead *rejects* hardcoded values on any line that reads
`CTRAN`, `cdTran*` or `SBC.` (`88,061`, `92,643`, `473 spots`, `560 approved spots`, `day 4 of 10`, and the
rest). `extract_sbc.validate()` runs before anything is written, and the emitted `CTRAN` block's row count is
asserted against `len(payload.spots)`, so a truncated emit cannot land. {spans}. All 10 inline script blocks
pass `node --check` on the bundled Electron binary {sep} checked per block, because this single-file app repeats
top-level helper names across `<script>` tags.

Driven in the built-in browser on the local master, zero console messages. Transit panel: 19/19 lines marked
done, "473 / 560 … 17 districts · day 5 of 10 filed", 92,643 at 168.7 per team, the Day-1{sep}Day-10 picker with
days 6{sep}10 reading "none filed", the map caption at "111 of 560 spots filed · Day 5 … recording 664 with 149
approved teams at them", the compliance card at 473 of 560, and the table's pinned total row
560 spots / 650 teams / 37,133 / 27,784 / 24,745 / 2,317 / 664 / 92,643. SBC tab: scope line
"NID Dec 2026 · All reporting areas · 149 records in this view", KPIs 149 records over 14 districts and 141
distinct coded UCs, 118 not resolved / 10 partial, 21 resolved, 390,139 still missed, 4,168 covered in 34 of 149
records, 394,366 target; the district table shows 14 rows plus its scoped total, the priority register 149 rows,
the repeat-UC table 387 rows, and Bannu 58 records / 214,800. The refusal view still blanks honestly, because the
workbook has no NID Dec 2026 refusal tab {sep} that empty state is correct, not a regression. The home hub and
badge re-derive ("NID Dec 2026 · 149 barrier records", New) and the one-page brief and `collectDeckData().sbc`
both carry the new read (`readLbl` 16-Dec-2026). **Not claimed:** no screenshot review
(`NATIVE_BROWSER_VIEWPORT_UNAVAILABLE` while the surface is hidden, so this is DOM verification), and no deck was
regenerated this round {sep} `sbcDeck` downloads a file, so that stays the owner's call.

**Nothing was published.** `push_master.py` owns the stamp, the four-variant sync and the commit, and the owner
has not given publish words for this round, so `preview.html` and `public/index.html` are still unmodified
against `586f139` (28,999,290 B on disk each, sha1 `c0fb4a2433`; git reports them clean because the blobs are the
same content with the 31,322 CR bytes normalised away), and the internal build still carries the pre-round
payloads for the same reason.
The master header therefore still prints "Updated 16-Dec-2026 20:27" under payloads that postdate it: that is the
state `push_master.py` resolves, and running it is a publishing decision rather than a formatting one, so it
stays unrun until asked. One side effect for the owner's awareness: clicking the SBC export buttons during
verification wrote four files into `Downloads`, each named for the scope it exported rather than a temp name -
{dl} - and each stamping the read date of its own register, so the two refusal files still carry
`read-2026-12-15` while the register pair carries `2026-12-16`. They were parsed
to confirm the exports carry the new read, not deleted {sep} that is the owner's directory and only the owner
deletes.

"""

SEC = (SEC.replace("{sep}", ND).replace("{arrow}", EM).replace("{cap}", CAP_SENT)
       .replace("{dl}", DL_TXT).replace("{spans}", SPANS))
assert SEC.startswith("\n## Leftovers and approved transit teams re-read"), SEC[:60]
for ph in ("{sep}", "{arrow}", "{cap}", "{dl}", "{spans}"):
    assert ph not in SEC, "unfilled placeholder %s in the section" % ph

# every churn figure the two texts type must reproduce what the payloads say
FIGS = (
    ("%d dropped, %d added at q126-q150" % (len(DROPPED), len(ADDED)), "ids stability"),
    ("all %d changed target, %d switched from one named district to another, %d from one tehsil to another, "
     "%d from one set UC code to another and %d lost theirs"
     % (CH["target"], CH["d"], CH["t"], CH["c"] - C_LOST, C_LOST), "note churn"),
    ("all %d carried rows changed their `target`, and geography moved with them: %d switched from one named "
     "district to another, %d from one tehsil to another, %d from one set UC code to another with %d losing "
     "theirs" % (CARRY, CH["d"], CH["t"], CH["c"] - C_LOST, C_LOST), "section churn"),
    ("%d rows gained a register match while %d lost one" % (U_GAIN, U_LOST), "uc name churn"),
    ("%d -> %d rows carry a parseable day" % (DAY_O, DAY_N), "note day column"),
    ("%d {a} %d rows carry a parseable day" % (DAY_O, DAY_N), "section day column"),
    ("%d of 149 records carry no coverage figure" % COVNULL_N, "null coverage"),
    ("the %d keyed zeros still read 0 and %d rows read a number" % (COVZERO_N, COVROWS_N), "zero coverage"),
    ("NA column %d -> %d children (%d -> %d rows, KP-wide NA %s -> %s)"
     % (O["na"], N["na"], NAROW_O, NAROW_N, format(KRNA_O, ","), format(KRNA_N, ",")), "na cells"),
    ("| NA children / rows holding one | %d on %d row | **%d on %d rows** |"
     % (O["na"], NAROW_O, N["na"], NAROW_N), "section na row"),
    ("MANSEHRA and ORAKZAI appear: the district sets went %d {a} %d while BAJOUR %d{a}2, KHYBER %d{a}3, "
     "KURRAM %d{a}6, MOHMAND %d{a}11 and TANK %d{a}11"
     % (O["dist"], N["dist"], DIST_BY["BAJOUR"][0], DIST_BY["KHYBER"][0], DIST_BY["KURRAM"][0],
        DIST_BY["MOHMAND"][0], DIST_BY["TANK"][0]), "district re-parenting"),
    ("Nowshera went **%s {a} %s**" % (format(NW_C(NW_OLD), ","), format(NW_C(NWR), ",")), "nowshera children"),
    ("508 rows went **%s {a} %s**" % (format(NW_C(REST_OLD), ","), format(NW_C(REST_NEW), ",")),
     "other districts children"),
    ("supplies **%s %%** of the province's **+%s**" % (NW_SHARE, format(CN["children"] - C["children"], ",")),
     "re-listing share"),
    ("the other %d districts kept their **%d** rows, so all **+%d**"
     % (len({r[0] for r in ct_new["spots"]}) - 1, len(REST_NEW), CN["rows"] - C["rows"]), "row gain owner"),
    ("| 1 | %s {a} %s | **+%s** | **+%s**, all of it |"
     % (format(C["days"][0][2], ","), format(CN["days"][0][2], ","), format(ATTR[0][1], ","),
        format(ATTR[0][2], ",")), "day-1 attribution"),
    ("%d of the %d spots file on only one of their two lines" % (len(NW_ONE), len(NW_KEYS)), "single-filers"),
    ("%d because the carried line holds an empty day array" % NW_BLANK, "blank carried rows"),
    ("half of those six is the %s children that cannot both be true" % format(NW_SMALL, ","), "smaller halves"),
    ("file on both lines (%s" % ", ".join(k[2] for k in NW_BOTH[:5]), "both-filing names"),
    ("+1,735 all Nowshera", "day-1 whole"),
    ("%s of day 2's +%s, %s of day 3's +%s, %s of day 4's +%s and only %s of day 5's +%s"
     % (ATTR[1][2], ATTR[1][1], ATTR[2][2], ATTR[2][1], ATTR[3][2], ATTR[3][1], ATTR[4][2], ATTR[4][1]),
     "per-day attribution"),
    ("Nowshera went %s -> %s filed children (+%s) while the other %d rows went %s -> %s (+%s)"
     % (format(NW_C(NW_OLD), ","), format(NW_C(NWR), ","), format(NW_GAIN, ","), len(REST_NEW),
        format(NW_C(REST_OLD), ","), format(NW_C(REST_NEW), ","), format(REST_GAIN, ",")), "note district split"),
)
for frag, label in FIGS:
    frag = " ".join(frag.replace("{a}", EM).split())
    flat = " ".join((SBC_NOTE + " " + CTR_NOTE + " " + SEC).split())
    assert frag in flat, "derived figure drifted in the %s text: %r" % (label, frag)

# ------------------------------------------------------------------- apply to sources.json
before = io.open(SJ, encoding="utf-8", newline="").read()
if "\r" in before:
    raise SystemExit("ERR sources.json is not LF-only")
data = json.loads(before)
assert json.dumps(data, indent=1, ensure_ascii=False) == before, "formatter style would not round-trip"
untouched = {g: {k: json.loads(json.dumps(v)) for k, v in data[g].items()} for g in ("auto", "manual")}
keys_before = {g: sorted(data[g]) for g in ("auto", "manual")}

m = data["manual"]
assert m["sbc"]["note"].startswith("Boycotts and access barriers per campaign tab"), m["sbc"]["note"][:44]
assert "3,116 rows" in m["sbc"]["note"], "sbc note is not the 15-Dec one"
assert m["ctran"]["note"].startswith("16-Dec-2026 midday read"), m["ctran"]["note"][:32]
assert "85,414 -> 88,061" in m["ctran"]["note"], "ctran note is not the midday one"
assert SBC_HOWTO_OLD in m["sbc"]["howto"], "sbc howto anchor lost"
assert CTR_HOWTO_OLD in m["ctran"]["howto"], "ctran howto anchor lost"
assert CDAY_OLD in m["cday"]["note"], "cday row-shape anchor lost"
assert m["cday"]["note"].count("6,320,355") == 1
assert ND in m["cday"]["note"], "expected the en dash in the cday note"

m["sbc"]["note"] = SBC_NOTE
m["ctran"]["note"] = CTR_NOTE
m["sbc"]["howto"] = m["sbc"]["howto"].replace(SBC_HOWTO_OLD, SBC_HOWTO_NEW)
m["ctran"]["howto"] = m["ctran"]["howto"].replace(CTR_HOWTO_OLD, CTR_HOWTO_NEW)
m["cday"]["note"] = m["cday"]["note"].replace(CDAY_OLD, CDAY_NEW)
assert m["sbc"]["howto"].count("patch_leftover_transit_1216d.py") == 1
assert m["ctran"]["howto"].count("patch_leftover_transit_1216d.py") == 1
assert m["cday"]["note"].count("positional arrays") == 2, "cday row-shape note lost a half"
assert m["cday"]["note"].count("'keyed objects, not positional arrays'") == 1, "the corrected claim is not quoted"
assert "only half true" in m["cday"]["note"], "the cday note no longer flags its own correction"

out = json.dumps(data, indent=1, ensure_ascii=False)
assert "\r" not in out and json.loads(out) == data
assert sorted(json.loads(out)["manual"]) == keys_before["manual"], "manual keys moved"
assert sorted(json.loads(out)["auto"]) == keys_before["auto"], "auto keys moved"
back = json.loads(out)
for g in ("auto", "manual"):
    for k, v in back[g].items():
        if (g, k) in (("manual", "sbc"), ("manual", "ctran"), ("manual", "cday")):
            continue
        assert v == untouched[g][k], "unrelated entry %s.%s changed" % (g, k)

for need in ("3,141 rows", "2026-12-16T22:50:48+05:00", "214,800", "394,366", "141",
             "92,643", "560", "982", "91,661", "88,624", "CAT. D HOSPITAL MANKI SHAREEF",
             "positional arrays", "CDLIVE.r=CDLIVE.r.map", CAP_SENT[:40],
             "campaign ID + ':q' + ordinal", "not comparable row-for-row", "NA column 0 -> 59 children",
             "block is now listed twice", "supplies 82.8% of the province's +4,582",
             "+1,735 all Nowshera", "MOTORWAY TOLL PLAZA's holds only a day-5 zero"):
    assert need in out, "figure missing from the registry: %s" % need
for gone in ("3,116 rows, one row per barrier", "85,414 -> 88,061", "the spot tab still carries 534 rows",
             "campaign ID + ':r' + GViz projection ordinal", "carry no vaccination entry",
             "re-listed its whole spot block", "52 rows for its 26 spots",
             "the re-listed twin adds a filed 0 on day 5", "the smaller row of each Nowshera pair",
             "the smaller of each Nowshera pair"):
    assert gone not in out, "superseded claim survived: %s" % gone
assert "534 -> 560 rows" in back["manual"]["ctran"]["note"]
assert json.dumps(back["manual"]["ctran"]["note"], ensure_ascii=True).count("\\u003c") == 0

md_raw = io.open(MD, encoding="utf-8", newline="").read()
if "\r" in md_raw:
    raise SystemExit("ERR SOURCES.md is not LF-only")
assert "## Leftovers and approved transit teams re-read" not in md_raw, "section already appended"
TAIL = md_raw.rstrip("\n").rsplit("\n", 1)[1]
assert TAIL.endswith("never on tehsil."), "SOURCES.md tail moved: %r" % TAIL[-70:]
HEADS = md_raw.count("\n## ")
LINES = len(md_raw.split("\n"))
BYTES = len(md_raw.encode("utf-8"))

if APPLY:
    shutil.copyfile(SJ, os.path.join(HERE, "_bak_sources_before_ltran_%s.json" % STAMP))
    shutil.copyfile(MD, os.path.join(HERE, "_bak_sources_before_ltran_%s.md" % STAMP))
    io.open(SJ, "w", encoding="utf-8", newline="").write(out)
    io.open(MD, "w", encoding="utf-8", newline="").write(md_raw + SEC)
    chk = io.open(SJ, encoding="utf-8", newline="").read()
    assert chk == out and json.loads(chk) == data
    mdc = io.open(MD, encoding="utf-8", newline="").read()
    assert mdc == md_raw + SEC and "\r" not in mdc
    assert mdc.count("\n## ") == HEADS + 1 and len(mdc.split("\n")) == LINES + SEC.count("\n")
    assert hashlib.sha1(mdc.encode("utf-8")).hexdigest()[:10] != hashlib.sha1(md_raw.encode("utf-8")).hexdigest()[:10]
    print("sources.json  %d -> %d chars (sha1 %s -> %s)"
          % (len(before), len(out), hashlib.sha1(before.encode("utf-8")).hexdigest()[:10],
             hashlib.sha1(out.encode("utf-8")).hexdigest()[:10]))
    print("SOURCES.md    %d -> %d bytes, %d -> %d lines, %d -> %d '## ' sections"
          % (BYTES, len(mdc.encode("utf-8")), LINES, len(mdc.split("\n")), HEADS, mdc.count("\n## ")))
    print("backups _bak_sources_before_ltran_%s.{json,md}" % STAMP)
else:
    print("DRY sources.json  %d -> %d chars, 3 entries edited (sbc, ctran, cday), %d untouched entries re-checked"
          % (len(before), len(out), len(back["auto"]) + len(back["manual"]) - 3))
    print("DRY SOURCES.md    +%d bytes, +%d lines, +%d '## ' section"
          % (len(SEC.encode("utf-8")), SEC.count("\n"), SEC.count("\n## ")))
    print("DRY caption quoted verbatim in the section: %s; figures in the note: %s"
          % (CAP_SENT in SEC, ("29 spot rows repeat" in out and "at least 982 of the children" in out)))
    print("DRY nothing written - pass --apply")
print("No stamp, no sync, no commit: push_master.py owns those and needs the owner's publish words.")
