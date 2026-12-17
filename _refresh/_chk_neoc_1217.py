# -*- coding: utf-8 -*-
"""PII-safe structural inspection of the 16-Dec NEOC json exports in Downloads.

Only column NAMES are printed for record-like payloads. Values are shown only for keys in
SAFE_KEYS (dates, vintages, counts, campaign ids) so team/enumerator names cannot reach the log.
"""
import io
import json
import os
import re

DL = r"C:\Users\HD\Downloads"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(REPO, "index.html"), encoding="utf-8").read()
NAMES = ["neoc_1216_cov_dist.json", "neoc_1216_cov_dist_map.json", "neoc_1216_cov_uc.json",
         "neoc_1216p18_cov_dist.json", "neoc_1216p18_cov_uc.json", "neoc_1216_team.json",
         "neoc_1216_team_allcamp.json", "neoc_1216_team_final.json", "neoc_1216_fixed.json",
         "neoc_1216_sv.json", "neoc_1216_transit.json"]
SAFE_KEYS = {"read", "asof", "day", "days", "camp", "campaign", "campaignid", "compaignid", "src",
             "source", "note", "count", "total", "rows", "n", "label", "stamp", "captured",
             "province", "division", "district", "d", "dv", "updated", "generated", "kind", "type"}


def keys_only(o, depth=0):
    if depth > 2:
        return
    if isinstance(o, dict):
        for key in sorted(o.keys()):
            val = o[key]
            if isinstance(val, (dict, list)):
                print("%s%s: %s[%d]" % ("  " * depth, key, type(val).__name__, len(val)))
                keys_only(val, depth + 1)
            elif key.lower() in SAFE_KEYS:
                print("%s%s = %r" % ("  " * depth, key, val))
            else:
                print("%s%s: %s" % ("  " * depth, key, type(val).__name__))
    elif isinstance(o, list) and o:
        if isinstance(o[0], dict):
            print("%s[%d] record keys: %s" % ("  " * depth, len(o), sorted(o[0].keys())))
            for sub in sorted(o[0].keys()):
                if isinstance(o[0][sub], (dict, list)):
                    print("%s  .%s: %s[%d]" % ("  " * depth, sub, type(o[0][sub]).__name__,
                                               len(o[0][sub])))
        elif isinstance(o[0], list):
            print("%s[%d] row width %d" % ("  " * depth, len(o), len(o[0])))
        else:
            print("%s[%d] scalars" % ("  " * depth, len(o)))


for n in NAMES:
    p = os.path.join(DL, n)
    if not os.path.exists(p):
        print("== %s MISSING" % n)
        continue
    print("\n======== %s  bytes=%d  mtime=%s ========" % (
        n, os.path.getsize(p), __import__("time").strftime("%Y-%m-%d %H:%M",
                                                            __import__("time").localtime(
                                                                os.path.getmtime(p)))))
    try:
        obj = json.load(io.open(p, encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print("  not json: %s %s" % (type(exc).__name__, exc))
        continue
    keys_only(obj)
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        # count numeric fields without printing any string value
        num = [k for k, v in obj[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
        print("  numeric columns (%d): %s" % (len(num), num))
    # does a distinctive non-personal marker from this file already appear in index.html?
    markers = []
    blob = json.dumps(obj, ensure_ascii=False)
    for m in re.finditer(r'"(read|asof|src|note)"\s*:\s*"([^"]{6,60})"', blob):
        markers.append((m.group(1), m.group(2)))
    for k, v in markers[:4]:
        print("  index.html holds %s=%r -> %s" % (k, v, v in TEXT))
