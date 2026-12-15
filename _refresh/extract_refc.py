"""Refusal clusters / still-refusal PMCs: build the SBC-section refusal payload.

Source: the owner's "Ref Clusters & PMCs May to Nov 2026.xlsx" (Downloads, read
2026-12-15). Two tabs, one register each:

  Ref Clusters   campaign x UC x team  Reported/Covered Clusters + Children
  Ref PMCs       campaign x UC         Still Ref PMC + Covered

Geography comes from out/ucreg.json (the UC code is the key); the workbook's own
district / tehsil / UC text is only used to report drift, never stored.

PII rule, non-negotiable: the clusters tab carries AIC NAME and TEAM NAME, which are
person names. The parser never touches those two column positions and emits no free text
of its own, so no name can reach the payload, the JSON, the page or an export. Absence
is proved structurally instead of by matching names: the self-test collects every string
cell that reached the two registers and fails unless each one is a campaign id or a
district / tehsil / UC name from the UC administrative register. A person name cannot
pass that test. What is kept from the team layer is a count of source rows folded into
each UC row, never a label.

Blank vs zero is preserved. In the clusters tab every SNID Nov 2026 covered cell is
blank, so a group whose covered cells are all blank emits null, not 0; a group that
mixes blank and filed cells emits the sum of the filed ones and is recorded in the
audit. The PMCs tab is different: Nov 2026 carries a literal 0 in all 343 rows, which
is published as reported and flagged as a divergence between the two registers.

The register is internally inconsistent in one place and the figures still stand. On
the 15-Dec read, 145 SNID Sep 2026 team rows file more covered clusters or children
than they report -- most file 1 covered cluster against 0 reported -- folding to 10 UC
groups. May 2026 and Nov 2026 are clean on both tabs. Nothing is clamped to the
reported base: the excess is counted per campaign, carried in the audit, and the view
flags those rows as an inconsistency for the field team to reconcile.
"""

import argparse
import collections
import io
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_XLSX = Path.home() / "Downloads" / "Ref Clusters & PMCs May to Nov 2026.xlsx"
UCREG = HERE / "out" / "ucreg.json"
OUTPUT = HERE / "out" / "refc.json"
SELFTEST = HERE / "out" / "refc_selftest.json"

FILE_LABEL = "Ref Clusters & PMCs May to Nov 2026.xlsx"
CLUSTER_TAB = "Ref Clusters"
PMC_TAB = "Ref PMCs"
PKT = timezone(timedelta(hours=5), "+05:00")

# Workbook campaign text -> the SBC campaign id the section already uses.
CAMPAIGNS = {
    "SNIDMAY2026": ("2026-05-snid", "SNID May 2026", 2026, 5),
    "SNIDSEP2026": ("2026-09-snid", "SNID Sep 2026", 2026, 9),
    "SNIDNOV2026": ("2026-11-snid", "SNID Nov 2026", 2026, 11),
}

CLUSTER_COLS = {"campaign": 0, "district": 1, "tehsil": 2, "uc": 3, "code": 4,
                "aic": 5, "team": 6, "rep_c": 7, "rep_ch": 8, "cov_c": 9, "cov_ch": 10}
PMC_COLS = {"campaign": 0, "district": 1, "tehsil": 2, "uc": 3, "code": 4,
            "still": 5, "cov": 6}
CLUSTER_HEADER = ["campaign", "district name", "tehsil name", "uc name", "uc code",
                  "aic name", "team name", "reported clusters", "reported children",
                  "covered clusters", "covered children"]
PMC_HEADER = ["campaign name", "district name", "tehsil name", "uc name", "uc code",
              "still ref pmc", "covered"]


def squeeze(value):
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def whole(value):
    text = squeeze(value)
    if not text:
        return None
    if not re.fullmatch(r"[+-]?\d+(\.\d+)?", text):
        return "bad"
    number = float(text)
    if number != int(number) or number < 0:
        return "bad"
    return int(number)


def campaign_of(raw, counts):
    key = re.sub(r"[^A-Z0-9]", "", squeeze(raw).upper())
    hit = CAMPAIGNS.get(key)
    if not hit:
        counts["unrecognized_campaign"] += 1
        raise SystemExit("ERR refc unrecognized campaign %r" % squeeze(raw)[:60])
    return hit


def load_geography():
    if not UCREG.exists():
        raise SystemExit("ERR refc needs %s (run extract_ucreg.py)" % UCREG)
    reg = json.loads(UCREG.read_text(encoding="utf-8"))
    keys = reg["k"]
    for field in ("code", "d", "t", "u"):
        if field not in keys:
            raise SystemExit("ERR refc ucreg has no %r column" % field)
    geo = {}
    for row in reg["r"]:
        code = squeeze(row[keys.index("code")])
        if not code:
            continue
        geo[code] = {
            "code": int(code) if re.fullmatch(r"\d+", code) else code,
            "d": squeeze(row[keys.index("d")]).upper(),
            "t": squeeze(row[keys.index("t")]),
            "u": squeeze(row[keys.index("u")]),
        }
    if len(geo) < 1000:
        raise SystemExit("ERR refc ucreg resolved only %d codes" % len(geo))
    return geo


def check_header(sheet, wanted, tab):
    got = [squeeze(c).lower() for c in next(sheet.iter_rows(values_only=True))]
    got = [c for c in got if c]
    if got != wanted:
        raise SystemExit("ERR refc %s header changed\n  want %s\n  got  %s" % (tab, wanted, got))


def name_drift(stored, label, counts):
    """Report, never store: the workbook's own text against the register's."""
    a = re.sub(r"[^A-Z0-9]", "", squeeze(label).upper())
    b = re.sub(r"[^A-Z0-9]", "", squeeze(stored).upper())
    if not a:
        counts["blank_label_" + stored] = counts.get("blank_label_" + stored, 0) + 1
    elif a != b:
        counts["drift_" + stored] = counts.get("drift_" + stored, 0) + 1


def read_clusters(sheet, geo, counts):
    groups = {}
    for row in list(sheet.iter_rows(values_only=True))[1:]:
        vals = list(row) + [None] * (len(CLUSTER_COLS) - len(row))
        code = squeeze(vals[CLUSTER_COLS["code"]])
        campaign = squeeze(vals[CLUSTER_COLS["campaign"]])
        if not code and not campaign:
            counts["rows_without_geography_skipped"] += 1
            continue
        if not code:
            counts["rows_without_uc_code_skipped"] += 1
            continue
        cp_id, _label, _year, _month = campaign_of(campaign, counts)
        hit = geo.get(code)
        if not hit:
            counts["uc_code_not_in_register"] += 1
            continue
        # Column positions 5 and 6 hold person names and are never indexed here.
        measures = {}
        for field in ("rep_c", "rep_ch", "cov_c", "cov_ch"):
            value = whole(vals[CLUSTER_COLS[field]])
            if value == "bad":
                counts["invalid_" + field] += 1
                value = None
            measures[field] = value
        if measures["rep_c"] is None and measures["rep_ch"] is None:
            counts["rows_without_reported_figure"] += 1
        name_drift(hit["u"], vals[CLUSTER_COLS["uc"]], counts)
        name_drift(hit["t"], vals[CLUSTER_COLS["tehsil"]], counts)
        name_drift(hit["d"], vals[CLUSTER_COLS["district"]], counts)
        if (measures["cov_c"] or 0) > (measures["rep_c"] or 0):
            counts["team_rows_clusters_covered_gt_reported_" + cp_id] += 1
        if (measures["cov_ch"] or 0) > (measures["rep_ch"] or 0):
            counts["team_rows_children_covered_gt_reported_" + cp_id] += 1
        g = groups.setdefault((cp_id, code), {
            "cp": cp_id, "code": hit["code"], "d": hit["d"], "t": hit["t"], "u": hit["u"],
            "rep_c": 0, "rep_ch": 0, "rows": 0,
            "cov_c": [0, 0, 0], "cov_ch": [0, 0, 0],  # sum, filed, blank
        })
        g["rows"] += 1
        for field in ("rep_c", "rep_ch"):
            g[field] += measures[field] or 0
        for field in ("cov_c", "cov_ch"):
            slot = g[field]
            if measures[field] is None:
                slot[2] += 1
            else:
                slot[0] += measures[field]
                slot[1] += 1
    out = []
    for key in sorted(groups, key=lambda k: (k[0], str(groups[k]["d"]), str(groups[k]["u"]), k[1])):
        g = groups[key]
        row = [g["cp"], g["code"], g["d"], g["t"], g["u"], g["rep_c"], g["rep_ch"], None, None, g["rows"]]
        for i, field in enumerate(("cov_c", "cov_ch")):
            total, filed, blank = g[field]
            if filed:
                row[7 + i] = total
                if blank:
                    counts["groups_with_partial_coverage_filed"] += 1
            elif not blank:
                counts["groups_with_no_rows"] += 1
        if g["rows"] < 1:
            raise SystemExit("ERR refc group %s has no source rows" % (key,))
        out.append(row)
    counts["cluster_rows_in"] = sum(g["rows"] for g in groups.values())
    return out


def read_pmcs(sheet, geo, counts):
    seen = {}
    out = []
    for row in list(sheet.iter_rows(values_only=True))[1:]:
        vals = list(row) + [None] * (len(PMC_COLS) - len(row))
        code = squeeze(vals[PMC_COLS["code"]])
        campaign = squeeze(vals[PMC_COLS["campaign"]])
        if not code and not campaign:
            counts["pmc_rows_without_geography_skipped"] += 1
            continue
        if not code:
            counts["pmc_rows_without_uc_code_skipped"] += 1
            continue
        cp_id, _label, _year, _month = campaign_of(campaign, counts)
        hit = geo.get(code)
        if not hit:
            counts["pmc_uc_code_not_in_register"] += 1
            continue
        still = whole(vals[PMC_COLS["still"]])
        cov = whole(vals[PMC_COLS["cov"]])
        if still == "bad":
            counts["invalid_pmc_still"] += 1
            still = None
        if cov == "bad":
            counts["invalid_pmc_covered"] += 1
            cov = None
        if still is None:
            counts["pmc_rows_without_still_figure"] += 1
        name_drift(hit["u"], vals[PMC_COLS["uc"]], counts)
        name_drift(hit["t"], vals[PMC_COLS["tehsil"]], counts)
        name_drift(hit["d"], vals[PMC_COLS["district"]], counts)
        key = (cp_id, code)
        if key in seen:
            counts["pmc_duplicate_groups"] += 1
            prev = seen[key]
            prev[5] = (prev[5] or 0) + (still or 0)
            prev[6] = None if (prev[6] is None and cov is None) else (prev[6] or 0) + (cov or 0)
            prev[7] += 1
            continue
        rec = [cp_id, hit["code"], hit["d"], hit["t"], hit["u"], still, cov, 1]
        seen[key] = rec
        out.append(rec)
    counts["pmc_rows_in"] = sum(r[7] for r in out)
    return sorted(out, key=lambda r: (r[0], r[2], r[4], str(r[1])))


def build(clusters, pmcs, counts, started):
    campaigns = []
    for key in sorted(CAMPAIGNS, key=lambda k: CAMPAIGNS[k][0]):
        cp_id, label, year, month = CAMPAIGNS[key]
        cs = [r for r in clusters if r[0] == cp_id]
        ps = [r for r in pmcs if r[0] == cp_id]
        notes = []
        exc_c = sum(1 for r in cs if r[7] is not None and r[7] > r[5])
        exc_h = sum(1 for r in cs if r[8] is not None and r[8] > r[6])
        if exc_c or exc_h:
            notes.append("covered_exceeds_reported")
        if not any(r[7] is not None for r in cs):
            notes.append("covered_clusters_not_filed")
        if not any(r[8] is not None for r in cs):
            notes.append("covered_children_not_filed")
        if ps and all(r[6] == 0 for r in ps) and any(r[6] is not None for r in ps):
            notes.append("pmc_covered_all_literal_zero")
        campaigns.append({
            "id": cp_id, "label": label, "year": year, "month": month,
            "clusterRows": len(cs), "sourceRows": sum(r[9] for r in cs),
            "pmcRows": len(ps), "pmcSourceRows": sum(r[7] for r in ps),
            "districts": len({r[2] for r in cs}), "pmcDistricts": len({r[2] for r in ps}),
            "ucCodes": len({r[1] for r in cs}), "pmcUcCodes": len({r[1] for r in ps}),
            "excessClusterGroups": exc_c, "excessChildGroups": exc_h,
            "notes": notes,
        })
    return {
        "src": FILE_LABEL,
        "read": datetime.now(PKT).replace(microsecond=0).isoformat(),
        "campaigns": campaigns,
        "clusters": clusters,
        "pmcs": pmcs,
        "clusterFields": ["cp", "c", "d", "t", "u", "repC", "repCh", "covC", "covCh", "srcRows"],
        "pmcFields": ["cp", "c", "d", "t", "u", "still", "cov", "srcRows"],
        "audit": [{"item": k, "value": v} for k, v in sorted(counts.items())],
        "notes": [
            "Person-level fields are excluded: the source tab lists an AIC name and a team name per row and neither is stored, exported or rendered anywhere. Only the count of team-level source rows folded into each UC row is kept.",
            "Rows are campaign x coded UC. A UC row sums every team-level report filed against that UC in that campaign, so rows cannot be read as unique children.",
            "Blank is not zero. Where a campaign has no covered figure filed at all, covered is null and the view shows a dash; only the still-refusal PMC register carries a literal zero for SNID Nov 2026.",
            "Geography (district, tehsil, UC name) is taken from the UC administrative register by UC code, not from the workbook text; drift between the two is reported in the audit and never published as a location.",
            "Coverage can exceed the reported base. In SNID Sep 2026 the register files more covered clusters or children than reported clusters or children on some UC rows, including rows reporting zero clusters. Those figures are published exactly as filed and the affected rows are flagged in the view, not clamped to 100%.",
        ],
        "elapsed": round((datetime.now(PKT) - started).total_seconds(), 1),
    }


def validate(payload):
    allowed = {"src", "read", "campaigns", "clusters", "pmcs", "clusterFields",
               "pmcFields", "audit", "notes", "elapsed"}
    if set(payload) != allowed:
        raise SystemExit("ERR refc payload keys changed: %s" % sorted(payload))
    ids = {c["id"] for c in payload["campaigns"]}
    for row in payload["clusters"]:
        if len(row) != 10 or row[0] not in ids:
            raise SystemExit("ERR refc cluster row shape %r" % (row[:2],))
        if not isinstance(row[1], int) or not row[2] or not row[4]:
            raise SystemExit("ERR refc cluster geography %r" % (row[:5],))
        for i in (5, 6, 9):
            if not isinstance(row[i], int) or row[i] < 0:
                raise SystemExit("ERR refc cluster measure %r in %r" % (row[i], row[:2]))
        for i in (7, 8):
            if row[i] is not None and (not isinstance(row[i], int) or row[i] < 0):
                raise SystemExit("ERR refc covered cell %r in %r" % (row[i], row[:2]))
        # covered > reported is not rejected: it is the register's own figure and is
        # published as filed, counted per campaign in build() and flagged in the view.
    for row in payload["pmcs"]:
        if len(row) != 8 or row[0] not in ids:
            raise SystemExit("ERR refc pmc row shape %r" % (row[:2],))
        if row[5] is not None and row[5] < 0:
            raise SystemExit("ERR refc negative pmc in %r" % (row[:2],))
        if row[6] is not None and row[5] is not None and row[6] > row[5]:
            raise SystemExit("ERR refc covered pmc exceeds still-refusal in %r" % (row[:2],))
    if len({(r[0], r[1]) for r in payload["clusters"]}) != len(payload["clusters"]):
        raise SystemExit("ERR refc cluster grain is not unique per campaign x UC")
    if len({(r[0], r[1]) for r in payload["pmcs"]}) != len(payload["pmcs"]):
        raise SystemExit("ERR refc pmc grain is not unique per campaign x UC")
    codes = {r[1] for r in payload["clusters"]} | {r[1] for r in payload["pmcs"]}
    if not codes:
        raise SystemExit("ERR refc no rows parsed")
    return codes


def self_test(wb, geo, payload):
    # Every string that reached the registers must be a campaign id or register
    # geography. This is the proof that the two person-name columns stayed out.
    ids = {c["id"] for c in payload["campaigns"]}
    allowed = set(ids) | {""}
    for hit in geo.values():
        allowed.update([hit["d"], hit["t"], hit["u"]])
    cells = set()
    codes = set()
    for row in payload["clusters"]:
        cells.update([row[0], row[2], row[3], row[4]])
        codes.add(row[1])
    for row in payload["pmcs"]:
        cells.update([row[0], row[2], row[3], row[4]])
        codes.add(row[1])
    stray = sorted(c for c in cells if c not in allowed)
    if stray:
        raise SystemExit("ERR refc self-test: %d string cells are not campaign ids or register geography"
                         % len(stray))
    geo_codes = {hit["code"] for hit in geo.values()}
    if not codes <= geo_codes:
        raise SystemExit("ERR refc self-test: %d UC codes not in the register" % len(codes - geo_codes))
    # Header words must not appear inside the register rows themselves.
    registers = json.dumps([payload["clusters"], payload["pmcs"]], ensure_ascii=False)
    for kw in ("aic", "team name"):
        if kw in registers.lower():
            raise SystemExit("ERR refc self-test: %r reached the register rows" % kw)
    nulls = [r for r in payload["clusters"] if r[7] is None]
    filed = [r for r in payload["clusters"] if r[7] is not None]
    if not nulls or not filed:
        raise SystemExit("ERR refc self-test expects both a filed and an unfilled campaign")
    nov = [c for c in payload["campaigns"] if c["id"] == "2026-11-snid"][0]
    if "covered_clusters_not_filed" not in nov["notes"]:
        raise SystemExit("ERR refc self-test: Nov-26 covered absence not recorded")
    pmc_nov = [r for r in payload["pmcs"] if r[0] == "2026-11-snid"]
    if not pmc_nov or not all(r[6] == 0 for r in pmc_nov):
        raise SystemExit("ERR refc self-test: Nov-26 pmc literal zeros changed shape")
    if any(r[5] is None for r in payload["pmcs"]):
        raise SystemExit("ERR refc self-test: pmc still-refusal figure lost")
    # The covered-above-reported divergence must be counted, not clamped away.
    audit = {a["item"]: a["value"] for a in payload["audit"]}
    for c in payload["campaigns"]:
        cp_id = c["id"]
        groups = [r for r in payload["clusters"] if r[0] == cp_id]
        ec = sum(1 for r in groups if r[7] is not None and r[7] > r[5])
        eh = sum(1 for r in groups if r[8] is not None and r[8] > r[6])
        if (ec, eh) != (c["excessClusterGroups"], c["excessChildGroups"]):
            raise SystemExit("ERR refc self-test: %s excess groups miscounted" % cp_id)
        if (ec or eh) and "covered_exceeds_reported" not in c["notes"]:
            raise SystemExit("ERR refc self-test: %s excess not noted" % cp_id)
        rowc = audit.get("team_rows_clusters_covered_gt_reported_" + cp_id, 0)
        rowh = audit.get("team_rows_children_covered_gt_reported_" + cp_id, 0)
        if (rowc or rowh) and not (ec or eh):
            raise SystemExit("ERR refc self-test: %s row excess lost in aggregation" % cp_id)
    sep = [c for c in payload["campaigns"] if c["id"] == "2026-09-snid"][0]
    if sep["excessClusterGroups"] < 1:
        raise SystemExit("ERR refc self-test: Sep-26 divergence vanished")
    if audit.get("team_rows_clusters_covered_gt_reported_2026-09-snid", 0) < 1:
        raise SystemExit("ERR refc self-test: Sep-26 row-level excess not counted")
    if any(audit.get("team_rows_%s_covered_gt_reported_" % f + cp_id, 0)
           for cp_id in ("2026-05-snid", "2026-11-snid") for f in ("clusters", "children")):
        raise SystemExit("ERR refc self-test: May/Nov-26 were internally consistent on 15-Dec")
    totals = {c["id"]: (c["clusterRows"], c["sourceRows"], c["pmcRows"], c["pmcSourceRows"])
              for c in payload["campaigns"]}
    if sum(v[0] for v in totals.values()) != 1124 or sum(v[1] for v in totals.values()) != 12672:
        raise SystemExit("ERR refc self-test: cluster grain/row totals moved: %s" % totals)
    if sum(v[2] for v in totals.values()) != 976 or sum(v[3] for v in totals.values()) != 976:
        raise SystemExit("ERR refc self-test: pmc grain/row totals moved: %s" % totals)
    codes = validate(payload)
    print("SELFTEST refc ok | %d cluster rows | %d pmc rows | %d codes | %d distinct register strings"
          % (len(payload["clusters"]), len(payload["pmcs"]), len(codes), len(cells)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--xlsx", default=str(DEFAULT_XLSX))
    ap.add_argument("--out", default=str(OUTPUT))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    import openpyxl
    started = datetime.now(PKT)
    path = Path(args.xlsx)
    if not path.exists():
        raise SystemExit("ERR refc source not found: %s" % path)
    wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    for tab in (CLUSTER_TAB, PMC_TAB):
        if tab not in wb.sheetnames:
            raise SystemExit("ERR refc tab %s missing from %s (tabs: %s)" % (tab, path.name, wb.sheetnames))
    check_header(wb[CLUSTER_TAB], CLUSTER_HEADER, CLUSTER_TAB)
    check_header(wb[PMC_TAB], PMC_HEADER, PMC_TAB)

    geo = load_geography()
    counts = collections.Counter()
    clusters = read_clusters(wb[CLUSTER_TAB], geo, counts)
    pmcs = read_pmcs(wb[PMC_TAB], geo, counts)
    payload = build(clusters, pmcs, counts, started)
    codes = validate(payload)

    encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False) + "\n"
    target = Path(args.out if not args.self_test else SELFTEST)
    if args.self_test:
        # Prove the registers are clean before anything is written to disk.
        self_test(wb, geo, payload)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(encoded, encoding="utf-8", newline="\n")

    print("OK refc %d bytes | %d campaign x UC cluster rows from %d source rows | %d pmc rows from %d source rows | %d UC codes | %d districts"
          % (len(encoded), len(clusters), counts["cluster_rows_in"], len(pmcs),
             counts["pmc_rows_in"], len(codes),
             len({r[2] for r in clusters})))
    for c in payload["campaigns"]:
        print("   %-12s clusters %4d rows / %5d source | covered filed %s | cov>rep groups c=%d ch=%d | pmcs %3d rows / %4d source"
              % (c["id"], c["clusterRows"], c["sourceRows"],
                 "no" if "covered_clusters_not_filed" in c["notes"] else "yes",
                 c["excessClusterGroups"], c["excessChildGroups"],
                 c["pmcRows"], c["pmcSourceRows"]))
    drift = {k: v for k, v in counts.items() if k.startswith("drift_") or k.startswith("blank_label_")}
    print("   geography drift vs register:", json.dumps(drift, sort_keys=True) or "none")
    print("   parse notes:", json.dumps({k: v for k, v in counts.items() if not k.startswith("drift_")
                                        and not k.startswith("blank_label_") and not k.endswith("_in")},
                                       sort_keys=True))
    print("   wrote", target)


if __name__ == "__main__":
    main()
