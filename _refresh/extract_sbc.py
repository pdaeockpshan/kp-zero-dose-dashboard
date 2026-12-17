"""Anonymous, allowlisted SBC intake; source projection ordinals are not physical Sheet rows."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

SOURCE = "https://docs.google.com/spreadsheets/d/1d2kRGXlVPB9V25wAR-P_Gb6b8WanP3jIbYPetw5Dbx8/edit?gid=0#gid=0"
ENDPOINT = "https://docs.google.com/spreadsheets/d/1d2kRGXlVPB9V25wAR-P_Gb6b8WanP3jIbYPetw5Dbx8/gviz/tq"
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "out" / "sbc.json"
MAX_ROWS = 10000
MAX_BYTES = 12 * 1024 * 1024
SCAN_SECONDS = 330
PKT = timezone(timedelta(hours=5), name="PKT")

# Exact approved source tabs, canonical labels and periods; never derived from row text.
# Empty activity means the tab specifies a period but not a campaign modality.
SOURCES = (
    ("NID Dec 26", "2026-12-nid", "NID Dec 2026", 2026, 12, "nid"),
    ("SNID Nov 26", "2026-11-snid", "SNID Nov 2026", 2026, 11, "snid"),
    ("SNID Sep 26", "2026-09-snid", "SNID Sep 2026", 2026, 9, "snid"),
    ("Aug 2026", "2026-08-campaign", "Aug 2026", 2026, 8, ""),
    ("July 2026", "2026-07-campaign", "July 2026", 2026, 7, ""),
    ("SNID May 2026", "2026-05-snid", "SNID May 2026", 2026, 5, "snid"),
    ("NID April 26", "2026-04-nid", "NID Apr 2026", 2026, 4, "nid"),
    ("NID FEB 26", "2026-02-nid", "NID Feb 2026", 2026, 2, "nid"),
    ("NID Dec 2025", "2025-12-nid", "NID Dec 2025", 2025, 12, "nid"),
    ("NID Oct 2025", "2025-10-nid", "NID Oct 2025", 2025, 10, "nid"),
    ("SNID Sep 25", "2025-09-snid", "SNID Sep 2025", 2025, 9, "snid"),
    ("Bordering UC July 2025", "2025-07-bordering", "Bordering UC Jul 2025", 2025, 7, ""),
    ("NID MAY 25", "2025-05-nid", "NID May 2025", 2025, 5, "nid"),
    ("NID April 2025", "2025-04-nid", "NID Apr 2025", 2025, 4, "nid"),
    ("NID Feb 2025", "2025-02-nid", "NID Feb 2025", 2025, 2, "nid"),
    ("SNID DEC 24", "2024-12-snid", "SNID Dec 2024", 2024, 12, "snid"),
    ("NID Oct 2024", "2024-10-nid", "NID Oct 2024", 2024, 10, "nid"),
    ("SNID July 24", "2024-07-snid", "SNID Jul 2024", 2024, 7, "snid"),
    ("SNID June 24", "2024-06-snid", "SNID Jun 2024", 2024, 6, "snid"),
    (" SNID APRIL 24", "2024-04-snid", "SNID Apr 2024", 2024, 4, "snid"),
    ("OBR Nov 2023", "2023-11-obr", "Nov 2023 (source: OBR)", 2023, 11, "obr"),
    ("RUR Aug 2023", "2023-08-rur", "RUR Aug 2023", 2023, 8, "rur"),
    ("fIPV/ CR/ OBR Aug 2023", "2023-08-fipv-cr-obr", "fIPV/CR/OBR Aug 2023", 2023, 8, "fipvcr obr"),
    ("RUR July 2023", "2023-07-rur", "RUR Jul 2023", 2023, 7, "rur"),
    ("OBR June 2023", "2023-06-obr", "OBR Jun 2023", 2023, 6, "obr"),
    ("fIPV/ SNID May 23", "2023-05-fipv-snid", "fIPV/SNID May 2023", 2023, 5, "fipvsnid"),
    ("SNID Mar 23", "2023-03-snid", "SNID Mar 2023", 2023, 3, "snid"),
    ("SNID Feb 23", "2023-02-snid", "SNID Feb 2023", 2023, 2, "snid"),
    ("NIDS Jan 2023", "2023-01-nid", "NID Jan 2023", 2023, 1, "nid"),
    ("SNIDs Nov 2022", "2022-11-snid", "SNID Nov 2022", 2022, 11, "snid"),
    ("fIPV/ OPV Oct 2022", "2022-10-fipv-opv", "fIPV/OPV Oct 2022", 2022, 10, "fipvopv"),
)


def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def header_key(value):
    # Preserve age-direction operators: >5 must never match the <5 allowlist.
    return re.sub(r"[^a-z0-9<>]", "", str(value or "").casefold())


# Exact normalized header matches only. Deliberately absent: Demand Boycott
# (potential subtype/free text), Final still (ambiguous), date, helper/unnamed
# columns, names, Area Name, reason details, actions, influencers and remarks.
# "Still Leftover" is the NID Dec 26 relabel of column U (17-Dec): the same slot
# as "Final Still missed" elsewhere, and its 153 cells each equal
# target - covered - Still NA - Still Ref, so the alias follows the series, not the wording.
HEADER_LABELS = {
    "_campaign": ("Campaign", "Activity"),
    "d": ("District",),
    "t": ("Tehsil",),
    "u": ("UC", "Union Council", "Union Council (Write exact spelling of Union Councils and district given in IDIMS/ NEOC Dashboard)"),
    "c": ("UC IDIMS Code",),
    "why": ("Reason for left-over (Boycott, Security, HR, Other)",),
    "status": ("Status", "Status (Resolved/ Not Resolved)"),
    "target": ("<5 Target", "# of < 5 Years Children missed", "< 5 Years Children missed"),
    "covered": ("Coverage", "In Case of Coverage (# of Children Vaccinated)", "In Case of Coverage (Children Vaccinated)"),
    "missed": ("Final Still missed", "Still Leftover"),
    "hh": ("# of Households",),
    "areas": ("Number of areas (Write the number of areas involved)",),
    "teams": ("Number of Teams (Write the number of teams involved)",),
    "day": ("Campaign Day",),
    "na": ("Still NA",),
    "ref": ("Still Ref",),
    "postmissed": ("Still after NA & Ref",),
    "boycottID": ("Boycott ID",),
}
HEADER_LOOKUP = {header_key(label): key for key, labels in HEADER_LABELS.items() for label in labels}
ROW_KEYS = ("id", "row", "cp", "d", "t", "u", "c", "why", "status", "target", "covered", "missed", "hh", "areas", "teams", "day", "na", "ref", "postmissed", "boycottID")
NUMERIC_KEYS = ("target", "covered", "missed", "hh", "areas", "teams", "day", "na", "ref", "postmissed")
WHY = {"boycott": "Boycott", "security": "Security", "hr": "HR", "other": "Other"}
STATUS = {"resolved": "Resolved", "partiallyresolved": "Partially resolved", "partialresolved": "Partially resolved", "notresolved": "Not resolved", "unresolved": "Not resolved"}
MONTHS = {name: i for i, names in enumerate(((), ("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"), ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"), ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"), ("dec", "december"))) for name in names}
MONTH_PATTERN = "|".join(sorted(MONTHS, key=len, reverse=True))
PERIOD_PATTERN = re.compile(r"(?P<month>" + MONTH_PATTERN + r")[\s./_-]*(?P<year>20\d{2}|\d{2})(?!\d)", re.I)
TOTAL_LABELS = {"total", "grandtotal", "subtotal", "districtwise total", "province total"}
TOTAL_LABELS = {norm(s) for s in TOTAL_LABELS}


class IntakeError(Exception):
    """Only fixed, non-PII error codes may be passed to this exception."""


class AnonymousRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlparse(newurl)
        if url.scheme != "https" or url.hostname != "docs.google.com":
            raise IntakeError("anonymous_access_unavailable")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Gviz:
    def __init__(self, deadline):
        self.deadline = deadline
        # No cookies, netrc, Authorization, credential-bearing proxy or browser.
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), AnonymousRedirect())

    def request(self, tab, range_, columns, limit=None):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise IntakeError("pending_scan_budget")
        query = "select " + ",".join(columns)
        if limit is not None:
            query += " limit " + str(limit)
        params = {"sheet": tab, "range": range_, "headers": "0", "tqx": "out:json", "tq": query}
        url = ENDPOINT + "?" + urllib.parse.urlencode(params)
        try:
            request = urllib.request.Request(url, headers={"Accept": "application/json"})
            with self.opener.open(request, timeout=min(45, remaining)) as response:
                data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise IntakeError("response_size_limit")
            text = data.decode("utf-8")
            match = re.fullmatch(r"\s*(?:/\*.*?\*/\s*)?google\.visualization\.Query\.setResponse\((.*)\);?\s*", text, re.S)
            if not match:
                raise IntakeError("invalid_anonymous_response")
            obj = json.loads(match.group(1))
        except IntakeError:
            raise
        except (TimeoutError, urllib.error.URLError, OSError):
            raise IntakeError("anonymous_request_failed") from None
        except (UnicodeError, ValueError):
            raise IntakeError("invalid_anonymous_response") from None
        if obj.get("status") != "ok" or not isinstance(obj.get("table"), dict):
            raise IntakeError("source_query_unavailable")
        table = obj["table"]
        if not isinstance(table.get("cols"), list) or not isinstance(table.get("rows"), list):
            raise IntakeError("invalid_table_shape")
        return table


def column(index):
    result = ""
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        result = chr(65 + rem) + result
    return result


def values(row):
    cells = row.get("c")
    if not isinstance(cells, list):
        raise IntakeError("invalid_table_shape")
    # GViz can supply a formatted value even when v is null. It is still subject
    # to the same field allowlist and parsers; formatted narratives never escape.
    return [(cell.get("v") if cell.get("v") is not None else cell.get("f")) if cell else None for cell in cells]


def header_probe(vals):
    first = [norm(v) for v in vals[:3]]
    return len(first) == 3 and first[0] in {"campaign", "activity", "district"} and "district" in first and "tehsil" in first


def discover_header(client, tab):
    for row in (1, 6, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12):
        try:
            small = client.request(tab, f"A{row}:C{row}", ("A", "B", "C"))
        except IntakeError as exc:
            # Empty single-row ranges can be a GViz query error rather than an
            # empty table. Continue the bounded probe, never widen the range.
            if str(exc) == "source_query_unavailable":
                continue
            raise
        if len(small["rows"]) != 1:
            continue
        probe = values(small["rows"][0])
        if not header_probe(probe):
            continue
        # The only select-* request in this program: ONE verified header row.
        full = client.request(tab, f"A{row}:ZZ{row}", ("*",))
        if len(full["rows"]) != 1:
            raise IntakeError("header_changed_or_ambiguous")
        headers = values(full["rows"][0])
        if [norm(v) for v in headers[:3]] != [norm(v) for v in probe[:3]]:
            raise IntakeError("header_changed_or_ambiguous")
        if [c.get("id") for c in full["cols"]] != [column(i) for i in range(len(full["cols"]))]:
            raise IntakeError("header_column_identity_unverified")
        return row, headers
    raise IntakeError("header_not_verified_within_rows_1_to_12")


def schema(headers):
    candidates = defaultdict(list)
    for i, label in enumerate(headers):
        key = HEADER_LOOKUP.get(header_key(label))
        if key:
            candidates[key].append(i)
    ambiguous = sorted(k for k, indices in candidates.items() if len(indices) != 1)
    mapping = {k: indices[0] for k, indices in candidates.items() if len(indices) == 1}
    if not {"_campaign", "d", "t", "u", "target", "covered", "status"}.issubset(mapping):
        raise IntakeError("required_schema_missing_or_ambiguous")
    return mapping, ambiguous


def blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def integer(value, counts, field):
    if blank(value):
        return None
    if isinstance(value, bool):
        counts["invalid_numeric." + field] += 1
        return None
    text = str(value).strip()
    # Accept plain nonnegative integers, exact .0 values, and proper thousands
    # grouping. Never extract a number from narrative, a date, range or percent.
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.0+)?", text):
        counts["invalid_numeric." + field] += 1
        return None
    try:
        number = Decimal(text.replace(",", ""))
        if number > 9007199254740991:
            raise InvalidOperation
        return int(number)
    except (InvalidOperation, ValueError, OverflowError):
        counts["invalid_numeric." + field] += 1
        return None


def category(value, choices, fallback, counts, field):
    if blank(value):
        counts["blank_category." + field] += 1
        return fallback
    result = choices.get(norm(value))
    if result is None:
        counts["unknown_category." + field] += 1
    return result or fallback


def boycott_id(value, counts):
    if blank(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = integer(value, counts, "boycottID")
        text = str(number) if number is not None else ""
    else:
        text = str(value).strip()
    # Pure alphabetic values could be names: require a digit as well as strict
    # ASCII alphanumerics. No spaces, separators, email, phone formatting or text.
    if re.fullmatch(r"[A-Za-z0-9]{1,32}", text) and re.search(r"[0-9]", text):
        return text
    counts["invalid_boycottID"] += 1
    return None


DISTRICT_ALIASES = {
    "abbottabad": "ABOTABAD", "bajaur": "BAJOUR", "battagram": "BATAGRAM",
    "charsadda": "CHARSADA", "dikhan": "DIKHAN", "deraismailkhan": "DIKHAN",
    "lowerchitral": "CHITRALLOWER", "upperchitral": "CHITRALUPPER",
    "lowerdir": "DIRLOWER", "upperdir": "DIRUPPER", "lowerkohistan": "KOHISTANLOWER",
    "upperkohistan": "KOHISTANUPPER", "kolaipalaskohistan": "KOLAIPALAS",
    "lakkimarwat": "LAKKIMRWT", "northwaziristan": "WAZIR-N",
    "southwaziristanlower": "WAZIR-S Lower", "lowersouthwaziristan": "WAZIR-S Lower",
    "southwaziristanupper": "WAZIR-S Upper", "uppersouthwaziristan": "WAZIR-S Upper",
    "southwaziristan": "South Waziristan (historical)",
}


class Geography:
    def __init__(self, register):
        self.districts = {}
        self.names = {key: defaultdict(lambda: defaultdict(set)) for key in ("t", "u")}
        for item in register:
            district = item.get("d")
            if not isinstance(district, str) or not district:
                continue
            self.districts[norm(district)] = district
            for field in ("t", "u"):
                value = item.get(field)
                if isinstance(value, str) and value.strip():
                    self.names[field][district][norm(value)].add(value.strip())
        for alias, district in DISTRICT_ALIASES.items():
            if district in self.districts.values() or district == "South Waziristan (historical)":
                self.districts[alias] = district
        if not self.names["u"]:
            raise IntakeError("local_geography_allowlist_unavailable")

    def get(self, value, field, district, counts):
        if blank(value):
            return None
        if field == "d":
            result = self.districts.get(norm(value))
        else:
            districts = ("WAZIR-S Lower", "WAZIR-S Upper") if district == "South Waziristan (historical)" else (district,)
            candidates = set()
            for name in districts:
                candidates.update(self.names[field].get(name, {}).get(norm(value), ()))
            result = next(iter(candidates)) if len(candidates) == 1 else None
        if result is None:
            counts["unmatched_geography." + field] += 1
        return result


def load_geography():
    # Read-only, local trusted gazetteer. No source text is promoted to the
    # geographic allowlist. No imports from other refresh scripts (side effects).
    try:
        text = (ROOT.parent / "index.html").read_text(encoding="utf-8")
        match = re.search(r"\b(?:const|let|var)\s+EPI\s*=\s*", text)
        if not match:
            raise ValueError
        register, _ = json.JSONDecoder().raw_decode(text[match.end():])
        if not isinstance(register, list):
            raise ValueError
        return Geography(register)
    except (OSError, ValueError, TypeError):
        raise IntakeError("local_geography_allowlist_unavailable") from None


def check_campaign(value, source, counts):
    if blank(value):
        counts["blank_campaign"] += 1
        return
    text = norm(value)
    matches = list(PERIOD_PATTERN.finditer(text))
    if len(matches) == 1:
        match = matches[0]
        year = int(match.group("year"))
        year = year + 2000 if year < 100 else year
        month = MONTHS[match.group("month")]
        activity = text[:match.start()]
    else:
        # Some canonical activity labels put a day range between month/year,
        # or put the year first. Accept only ONE explicit month and 4-digit year;
        # never choose between conflicting periods or infer a missing year.
        original = str(value).lower()
        months = re.findall(r"(?<![a-z])(" + MONTH_PATTERN + r")(?![a-z])", original)
        years = re.findall(r"(?<!\d)(20\d{2})(?!\d)", original)
        if len(months) == len(years) == 1:
            month, year = MONTHS[months[0]], int(years[0])
            activity = norm(re.sub(r"(?<![a-z])(?:" + MONTH_PATTERN + r")(?![a-z])", "", original))
            activity = re.sub(r"\d", "", activity)
            counts["campaign_nonstandard_period_format"] += 1
        else:
            if source[5] and text == norm(source[5]):
                counts["campaign_activity_only_match"] += 1
                counts["campaign_period_unspecified"] += 1
            else:
                counts["unrecognized_campaign"] += 1
            return
    period_matches = (year, month) == (source[3], source[4])
    if period_matches:
        counts["campaign_period_match"] += 1
    else:
        counts["campaign_period_discrepancy"] += 1
    activity = {"nids": "nid", "snids": "snid"}.get(activity, activity)
    if source[5] and activity != norm(source[5]):
        counts["campaign_activity_discrepancy"] += 1


def collect_source(source, geography, deadline):
    tab, cp, label, year, month, activity = source
    counts = Counter()
    try:
        client = Gviz(deadline)
        header_row, headers = discover_header(client, tab)
        mapping, ambiguous = schema(headers)
        ordered = sorted(mapping, key=mapping.get)
        cols = [column(mapping[key]) for key in ordered]
        # Open-ended row span avoids silently truncating sparse historical tabs;
        # the server-side SELECT and LIMIT still bound fields and returned rows.
        table = client.request(tab, f"A{header_row}:{cols[-1]}", cols, MAX_ROWS + 1)
        if len(table["rows"]) > MAX_ROWS:
            raise IntakeError("source_row_limit_not_imported")
        if [c.get("id") for c in table["cols"]] != cols:
            raise IntakeError("selected_columns_not_verified")
        if not table["rows"]:
            raise IntakeError("projection_header_missing")
        first = dict(zip(ordered, values(table["rows"][0])))
        # String header fields survive GViz numeric type inference. This also
        # validates that the range and selected-column order were respected.
        for key in ("_campaign", "d", "t", "u"):
            if norm(first.get(key)) != norm(headers[mapping[key]]):
                raise IntakeError("projection_header_changed_or_missing")
        records = []
        for ordinal, item in enumerate(table["rows"][1:], start=2):
            vals = values(item)
            if len(vals) != len(ordered):
                raise IntakeError("projection_row_width_changed")
            raw = dict(zip(ordered, vals))
            if all(blank(raw.get(key)) for key in ("d", "t", "u")):
                counts["rows_without_geography_skipped"] += 1
                continue
            if norm(raw.get("d")) in TOTAL_LABELS or any(norm(raw.get(key)) in TOTAL_LABELS for key in ("t", "u")):
                counts["aggregate_rows_skipped"] += 1
                continue
            if norm(raw.get("d")) == "district" and norm(raw.get("t")) == "tehsil":
                counts["repeated_headers_skipped"] += 1
                continue
            check_campaign(raw.get("_campaign"), source, counts)
            record = {key: None for key in ROW_KEYS}
            record.update(id=f"{cp}:q{ordinal}", row=ordinal, cp=cp)
            record["d"] = geography.get(raw.get("d"), "d", None, counts)
            for key in ("t", "u"):
                record[key] = geography.get(raw.get(key), key, record["d"], counts)
            code = integer(raw.get("c"), counts, "c")
            if code is not None and not 10000000 <= code <= 99999999:
                counts["invalid_uc_code"] += 1
                code = None
            record["c"] = code
            record["why"] = category(raw.get("why"), WHY, "Unclassified", counts, "why")
            record["status"] = category(raw.get("status"), STATUS, "Unknown", counts, "status")
            for key in NUMERIC_KEYS:
                record[key] = integer(raw.get(key), counts, key)
            record["boycottID"] = boycott_id(raw.get("boycottID"), counts)
            if record["target"] is not None and record["covered"] is not None and record["covered"] > record["target"]:
                counts["covered_exceeds_reported_target"] += 1
            records.append(record)
        # An exact activity-only value (e.g. RUR) can corroborate a dated tab;
        # its period still comes exclusively from approved tab metadata. Reject
        # missing evidence or majority contradictions (possible tab fallback).
        if not records:
            raise IntakeError("no_records_with_geography")
        corroborated = counts["campaign_period_match"] + counts["campaign_activity_only_match"]
        if not corroborated or counts["campaign_period_discrepancy"] > counts["campaign_period_match"]:
            raise IntakeError("source_period_not_verified")
        signatures = Counter(tuple(r[k] for k in ROW_KEYS if k not in {"id", "row"}) for r in records)
        counts["duplicate_safe_signature_groups"] = sum(v > 1 for v in signatures.values())
        counts["duplicate_safe_signature_extra_rows"] = sum(v - 1 for v in signatures.values() if v > 1)
        notes = [f"verified_header_row={header_row}", "schema_map=" + ",".join(f"{key}:{column(mapping[key])}" for key in ordered)]
        notes.extend("ambiguous_header_omitted=" + key for key in ambiguous)
        if "c" not in mapping:
            notes.append("UC code not fetched: no unique exact allowlisted header.")
        if "why" not in mapping:
            notes.append("Legacy boycott subtype not fetched; reason category is Unclassified.")
        if "missed" not in mapping:
            notes.append("No unambiguous reported final-missed field; missed remains null.")
        if "postmissed" not in mapping:
            notes.append("No reported post-NA/refusal-missed field; postmissed remains null.")
        if norm(headers[mapping["target"]]) != norm("<5 Target"):
            notes.append("target is the source initial under-5 children missed, not a whole-campaign target.")
        if tab == "OBR Nov 2023":
            notes.append("Source tab says OBR; row activity may say NID. November 2023 retained; activity ambiguity unresolved.")
        if not activity:
            notes.append("Campaign modality not inferred from period-only source metadata.")
        if counts["campaign_activity_only_match"]:
            notes.append("Activity-only row labels do not specify a period; the approved dated tab supplies year/month.")
        notes.extend(f"{key}={value}" for key, value in sorted(counts.items()))
        campaign = {"id": cp, "label": label, "year": year, "month": month, "tab": tab, "url": SOURCE, "rows": len(records), "notes": notes, "fields": [k for k in ROW_KEYS if k in {"id", "row", "cp"} or k in mapping]}
        audit = {"tab": tab, "status": "included", "note": "; ".join(notes)}
        return campaign, records, audit
    except IntakeError as exc:
        note = str(exc)
        if counts:
            note += "; " + "; ".join(f"{key}={value}" for key, value in sorted(counts.items()))
        return None, [], {"tab": tab, "status": "unavailable", "note": note}


NOTES = [
    "Rows are barrier/incident records, not unique children or unique people; repeated UC records are retained.",
    "Do not add children or campaign counts across campaigns as unique people; no cross-campaign child total is provided.",
    "Unknown outcomes and blank numbers remain unknown/null, never assumed resolved or zero; GViz can null minority-type cells.",
    "missed is reported Final Still missed; postmissed is reported Still after NA & Ref. Neither is derived from missing coverage.",
    "Security and HR barriers are not automatically SBC failures.",
    "Only exact allowlisted header columns are selected server-side after a bounded safe A:C header probe; names, areas/addresses, narratives, boycott subtypes and dates are never selected.",
    "Geographic values are allowlisted against the existing local EPI register; unmatched district/tehsil/UC values are null, not copied as arbitrary text.",
    "row is the one-based unfiltered GViz projection ordinal including its header; id is campaign ID plus :q plus row. These are not physical Sheet row numbers: GViz can omit hidden/filtered/empty source rows.",
    "Duplicate signatures compare only sanitized safe fields; matching signatures are audited, never proof of duplicate source records and never removed.",
    "Campaign periods and labels come from approved exact source tabs, not row campaign text. Discrepancies are counted without retaining the raw campaign strings.",
    "Archive coverage is limited to accessible verified canonical tabs, not a complete workbook census; excluded copy/backup/pivot/AllData helper tabs are not scanned.",
    "Boycott IDs are source identifiers, not globally unique person IDs; only strict ASCII alphanumerics containing a digit are retained.",
]


def validate(payload):
    if set(payload) != {"src", "read", "campaigns", "rows", "audit", "notes"} or payload["src"] != SOURCE:
        raise IntakeError("payload_validation_failed")
    if payload['notes'] != NOTES or datetime.fromisoformat(payload['read']).utcoffset() != timedelta(hours=5):
        raise IntakeError('payload_validation_failed')
    geography = load_geography()
    fixed_notes = {
        'UC code not fetched: no unique exact allowlisted header.',
        'Legacy boycott subtype not fetched; reason category is Unclassified.',
        'No unambiguous reported final-missed field; missed remains null.',
        'No reported post-NA/refusal-missed field; postmissed remains null.',
        'target is the source initial under-5 children missed, not a whole-campaign target.',
        'Source tab says OBR; row activity may say NID. November 2023 retained; activity ambiguity unresolved.',
        'Campaign modality not inferred from period-only source metadata.',
        'Activity-only row labels do not specify a period; the approved dated tab supplies year/month.',
        'ambiguous_source_period_pending_confirmation', 'known_partial_helper_not_full_archive', 'not requested',
        'anonymous_access_unavailable', 'pending_scan_budget', 'response_size_limit', 'invalid_anonymous_response',
        'anonymous_request_failed', 'source_query_unavailable', 'invalid_table_shape', 'header_changed_or_ambiguous',
        'header_column_identity_unverified', 'header_not_verified_within_rows_1_to_12', 'required_schema_missing_or_ambiguous',
        'source_row_limit_not_imported', 'selected_columns_not_verified', 'projection_header_missing',
        'projection_header_changed_or_missing', 'projection_row_width_changed', 'no_records_with_geography', 'source_period_not_verified',
    }
    counters = {
        'invalid_boycottID', 'invalid_uc_code', 'blank_campaign', 'campaign_nonstandard_period_format',
        'campaign_activity_only_match', 'campaign_period_unspecified', 'unrecognized_campaign', 'campaign_period_match',
        'campaign_period_discrepancy', 'campaign_activity_discrepancy', 'rows_without_geography_skipped',
        'aggregate_rows_skipped', 'repeated_headers_skipped', 'covered_exceeds_reported_target',
        'duplicate_safe_signature_groups', 'duplicate_safe_signature_extra_rows',
        *('invalid_numeric.' + k for k in NUMERIC_KEYS + ('c', 'boycottID')),
        *('unmatched_geography.' + k for k in ('d', 't', 'u')),
        *('blank_category.' + k for k in ('why', 'status')),
        *('unknown_category.' + k for k in ('why', 'status')),
    }

    def approved_note(note):
        if note in fixed_notes:
            return True
        if re.fullmatch(r'verified_header_row=\d{1,2}', note):
            return True
        if note.startswith('schema_map='):
            return all(part.count(':') == 1 and re.fullmatch(r'[A-Z]{1,3}', part.split(':')[-1]) and part.split(':')[0] in HEADER_LABELS for part in note[11:].split(','))
        if note.startswith('ambiguous_header_omitted='):
            return note.split('=', 1)[1] in HEADER_LABELS
        key, sep, value = note.partition('=')
        return bool(sep and key in counters and value.isascii() and value.isdigit())

    campaigns = {c["id"]: c for c in payload["campaigns"]}
    if not campaigns or len(campaigns) != len(payload["campaigns"]):
        raise IntakeError("no_valid_campaigns_or_duplicate_campaign_id")
    approved = {s[1]: s for s in SOURCES}
    ids = set()
    totals = Counter()
    for c in campaigns.values():
        if set(c) != {'id', 'label', 'year', 'month', 'tab', 'url', 'rows', 'notes', 'fields'} or not all(approved_note(n) for n in c['notes']):
            raise IntakeError('payload_validation_failed')
        source = approved[c["id"]]
        if (c["tab"], c["label"], c["year"], c["month"]) != (source[0], source[2], source[3], source[4]) or c["url"] != SOURCE:
            raise IntakeError("payload_validation_failed")
        if not set(c["fields"]).issubset(ROW_KEYS):
            raise IntakeError("payload_validation_failed")
    for row in payload["rows"]:
        if set(row) != set(ROW_KEYS) or row["cp"] not in campaigns or row["id"] in ids:
            raise IntakeError("payload_validation_failed")
        if type(row["row"]) is not int or row["row"] < 2 or row["id"] != f"{row['cp']}:q{row['row']}":
            raise IntakeError("payload_validation_failed")
        ids.add(row["id"])
        totals[row["cp"]] += 1
        for key in ('d', 't', 'u'):
            if row[key] is not None:
                known = row[key] in geography.districts.values() if key == 'd' else geography.get(row[key], key, row['d'], Counter()) == row[key]
                if not known:
                    raise IntakeError('payload_validation_failed')
        for key in NUMERIC_KEYS + ("c",):
            if row[key] is not None and (type(row[key]) is not int or row[key] < 0):
                raise IntakeError("payload_validation_failed")
        if row["c"] is not None and not 10000000 <= row["c"] <= 99999999:
            raise IntakeError("payload_validation_failed")
        if row["why"] not in {*WHY.values(), "Unclassified"} or row["status"] not in {*STATUS.values(), "Unknown"}:
            raise IntakeError("payload_validation_failed")
        if row["boycottID"] is not None and (not re.fullmatch(r"[A-Za-z0-9]{1,32}", row["boycottID"]) or not re.search(r"[0-9]", row["boycottID"])):
            raise IntakeError("payload_validation_failed")
    if any(totals[c["id"]] != c["rows"] for c in campaigns.values()):
        raise IntakeError("payload_validation_failed")
    allowed_tabs = {s[0] for s in SOURCES} | {"Border UC's", 'All Data'}
    for a in payload['audit']:
        if set(a) != {'tab', 'status', 'note'} or a['tab'] not in allowed_tabs or a['status'] not in {'included', 'unavailable', 'excluded'}:
            raise IntakeError('payload_validation_failed')
        if a['status'] == 'included':
            match = next((c for c in campaigns.values() if c['tab'] == a['tab']), None)
            if not match or a['note'] != '; '.join(match['notes']):
                raise IntakeError('payload_validation_failed')
        elif not all(approved_note(n) for n in a['note'].split('; ')):
            raise IntakeError('payload_validation_failed')


def atomic_output(payload):
    validate(payload)
    encoded = (json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    # Nothing is written until every input has either validated or been audited
    # as unavailable. The only temporary file contains the sanitized payload.
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=OUTPUT.parent, prefix=".sbc-", suffix=".tmp", delete=False) as handle:
            name = handle.name
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, OUTPUT)
        name = None
    finally:
        if name is not None:
            Path(name).unlink(missing_ok=True)
    return len(encoded)


def self_test():
    counts = Counter()
    assert integer(None, counts, "target") is None
    assert integer("", counts, "target") is None
    assert integer("0", counts, "target") == 0
    assert integer("1,234.0", counts, "target") == 1234
    for bad in (True, -1, 2.5, "3 children", "1/2/2026", "N/A", "1,2", "NaN", "1e3"):
        assert integer(bad, counts, "target") is None
    assert category("Not Resolved", STATUS, "Unknown", counts, "status") == "Not resolved"
    assert category("unlisted narrative", STATUS, "Unknown", counts, "status") == "Unknown"
    assert category("Boycott", WHY, "Unclassified", counts, "why") == "Boycott"
    assert boycott_id("AB123", counts) == "AB123"
    for bad in ("Alphabetic", "AB-123", "a@b.test", "ID 23", "", -1):
        assert boycott_id(bad, counts) is None
    headers = ["District", "Tehsil", "Union Council", "Area Name", "Campaign Day", "Campaign", "Demand Boycott", "Reason(s) in detail", "# of < 5 Years Children missed", "Action Taken", "Any Support Requitred from PEOC", "Status (Resolved/ Not Resolved)", "In Case of Coverage (# of Children Vaccinated)"]
    mapping, ambiguous = schema(headers)
    assert column(mapping["d"]) == "A" and column(mapping["target"]) == "I"
    assert not {3, 6, 7, 9, 10}.intersection(mapping.values())
    assert "c" not in mapping and "why" not in mapping and not ambiguous
    headers += ["Boycott ID", "Boycott ID", "", "Final still"]
    mapping, ambiguous = schema(headers)
    assert "boycottID" not in mapping and ambiguous == ["boycottID"]
    assert "missed" not in mapping
    geo = Geography([{"d": "PESHAWAR", "t": "CITY", "u": "UC1"}])
    assert geo.get("Peshawar", "d", None, counts) == "PESHAWAR"
    assert geo.get("arbitrary text", "u", "PESHAWAR", counts) is None
    assert geo.get("UC1", "u", "PESHAWAR", counts) == "UC1"
    checks = Counter()
    check_campaign("SNID NOV27", SOURCES[1], checks)
    check_campaign("SNID November2026", SOURCES[1], checks)
    assert checks["campaign_period_discrepancy"] == checks["campaign_period_match"] == 1
    assert header_probe(["District", "Tehsil", "Union Council"])
    assert not header_probe(["A record", "District", "Tehsil"])
    assert values({"c": [None, {"v": None}, {"v": 0, "f": "0"}]}) == [None, None, 0]
    assert header_key(">5 Target") not in HEADER_LOOKUP
    assert header_key("<5 Target") in HEADER_LOOKUP
    checks = Counter()
    check_campaign("RUR", next(s for s in SOURCES if s[0] == "RUR July 2023"), checks)
    check_campaign("fIPV/CR/OBR Aug, 2023", next(s for s in SOURCES if s[0] == "fIPV/ CR/ OBR Aug 2023"), checks)
    assert checks["campaign_activity_only_match"] == checks["campaign_period_match"] == 1
    assert len({s[1] for s in SOURCES}) == len(SOURCES)
    assert len({s[0] for s in SOURCES}) == len(SOURCES)
    print("OK self-test: exact schemas, forbidden-column exclusion, parsing, enums, geography, periods and IDs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run offline privacy/parser checks; no requests or writes")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    start = time.monotonic()
    geography = load_geography()
    deadline = start + SCAN_SECONDS
    with ThreadPoolExecutor(max_workers=3) as executor:
        results = list(executor.map(lambda source: collect_source(source, geography, deadline), SOURCES))
    payload = {"src": SOURCE, "read": datetime.now(PKT).isoformat(timespec="seconds"), "campaigns": [], "rows": [], "audit": [], "notes": NOTES}
    for campaign, rows, audit in results:
        if campaign:
            payload["campaigns"].append(campaign)
            payload["rows"].extend(rows)
        payload["audit"].append(audit)
    payload["audit"].extend([
        {"tab": "Border UC's", "status": "excluded", "note": "ambiguous_source_period_pending_confirmation; not requested"},
        {"tab": "All Data", "status": "excluded", "note": "known_partial_helper_not_full_archive; not requested"},
    ])
    size = atomic_output(payload)
    summary = {"campaigns": len(payload["campaigns"]), "records": len(payload["rows"]), "audit_status": dict(Counter(a["status"] for a in payload["audit"])), "reason_categories": dict(Counter(r["why"] for r in payload["rows"])), "outcome_categories": dict(Counter(r["status"] for r in payload["rows"])), "bytes": size, "seconds": round(time.monotonic() - start, 1), "output": str(OUTPUT)}
    print(json.dumps(summary, ensure_ascii=True))
    for campaign in payload["campaigns"]:
        print(json.dumps({"tab": campaign["tab"], "rows": campaign["rows"], "notes": campaign["notes"]}, ensure_ascii=True))
    for audit in payload["audit"]:
        if audit["status"] != "included":
            print(json.dumps(audit, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except IntakeError as exc:
        raise SystemExit("SBC intake aborted; existing output preserved: " + str(exc)) from None
    except Exception:
        # Never print exceptions/tracebacks that could contain a source value.
        raise SystemExit("SBC intake aborted; existing output preserved: unexpected_validation_failure") from None
