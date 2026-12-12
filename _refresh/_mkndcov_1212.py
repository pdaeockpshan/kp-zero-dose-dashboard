# -*- coding: utf-8 -*-
"""Build the NID Dec-26 day-1 coverage payload (Dec-26-1, KP, district view).

Read from the signed-in EOC Reports page
(https://www.eoc.gov.pk/whoapi/summaryreportedcoverage) at 15:13 PKT on
12-Dec-2026. The page's Export button returns only the KP aggregate row, so the
district rows are scraped from #exportsummarycoverage in the live DOM; the
occupancy-grid header layout gives leaf columns
  1 Division, 2 District, 5 MP total (0-11 + 12-59 months),
  6 houses planned from MP, 7 houses visited, 12 HH vaccinated total,
  13 Overall Target, 14 children vaccinated total, 15 % among target,
  16 HH children vaccinated on campaign days, 18 all children on campaign days.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
READ = '2026-12-12 15:13 PKT'

# [district, division, mp_target, overall_target, vaccinated,
#  houses_planned, houses_visited, hh_campaign_days, all_campaign_days]
D = [
    ["BANNU", "BANNU", 224615, 277922, 0, None, None, 0, 0],
    ["LAKKIMRWT", "BANNU", 168299, 178774, 0, None, None, 0, 0],
    ["WAZIR-N", "BANNU", 134668, 138284, 0, None, None, 0, 0],
    ["DIKHAN", "DIKHAN", 308687, 359247, 0, None, None, 0, 0],
    ["TANK", "DIKHAN", 73310, 94457, 0, None, None, 0, 0],
    ["WAZIR-S LOWER", "DIKHAN", 57362, 70921, 397, 137, 137, 389, 397],
    ["WAZIR-S UPPER", "DIKHAN", 21645, 22767, 0, None, None, 0, 0],
    ["ABOTABAD", "HAZARA", 168006, 217917, 0, None, None, 0, 0],
    ["BATAGRAM", "HAZARA", 91908, 103537, 0, None, None, 0, 0],
    ["HARIPUR", "HAZARA", 139238, 184255, 0, None, None, 0, 0],
    ["KOHISTANLOWER", "HAZARA", 27566, 30119, 0, None, None, 0, 0],
    ["KOHISTANUPPER", "HAZARA", 35257, 37177, 2679, 983, 983, 2581, 2679],
    ["KOLAIPALAS", "HAZARA", 23547, 23710, 0, None, None, 0, 0],
    ["MANSEHRA", "HAZARA", 251144, 321912, 0, None, None, 0, 0],
    ["TORGHAR", "HAZARA", 34966, 37843, 0, None, None, 0, 0],
    ["HANGU", "KOHAT", 86088, 107038, 0, None, None, 0, 0],
    ["KARAK", "KOHAT", 121404, 133732, 0, None, None, 0, 0],
    ["KOHAT", "KOHAT", 178287, 201329, 0, None, None, 0, 0],
    ["KURRAM", "KOHAT", 103897, 122827, 0, None, None, 0, 0],
    ["ORAKZAI", "KOHAT", 39574, 43729, 3244, 1685, 1685, 2970, 3244],
    ["BAJOUR", "MALAKAND", 254346, 262626, 0, None, None, 0, 0],
    ["BAR SWAT", "MALAKAND", 214527, 231895, 0, None, None, 0, 0],
    ["BUNER", "MALAKAND", 174327, 193866, 0, None, None, 0, 0],
    ["CHITRALLOWER", "MALAKAND", 45426, 59127, 0, None, None, 0, 0],
    ["CHITRALUPPER", "MALAKAND", 19519, 26156, 0, None, None, 0, 0],
    ["DIRLOWER", "MALAKAND", 304304, 331565, 0, None, None, 0, 0],
    ["DIRUPPER", "MALAKAND", 221142, 228869, 0, None, None, 0, 0],
    ["MALAKAND", "MALAKAND", 137566, 153814, 0, None, None, 0, 0],
    ["SHANGLA", "MALAKAND", 182119, 188899, 0, None, None, 0, 0],
    ["SWAT", "MALAKAND", 274298, 324204, 0, None, None, 0, 0],
    ["MARDAN", "MARDAN", 399857, 442499, 0, None, None, 0, 0],
    ["SWABI", "MARDAN", 256992, 293572, 0, None, None, 0, 0],
    ["CHARSADA", "PESHAWAR", 271814, 305935, 0, None, None, 0, 0],
    ["KHYBER", "PESHAWAR", 183333, 211345, 0, None, None, 0, 0],
    ["MOHMAND", "PESHAWAR", 104318, 119382, 0, None, None, 0, 0],
    ["NOWSHERA", "PESHAWAR", 252561, 299614, 0, None, None, 0, 0],
    ["PESHAWAR", "PESHAWAR", 734438, 865755, 0, None, None, 0, 0],
]
TOT = ["-", "-", 6320355, 7246620, 6320, 2805, 2805, 5940, 6320]

assert len(D) == 37, len(D)
assert len({r[0] for r in D}) == 37
for i in (2, 3, 4, 5, 6, 7, 8):
    s = sum(r[i] or 0 for r in D)
    assert s == TOT[i], (i, s, TOT[i])
assert sum(1 for r in D if r[4] > 0) == 3

obj = {
    "src": "EOC Reports \u2014 Summary reported coverage (eoc.gov.pk/whoapi/summaryreportedcoverage), campaign DEC-26-1 (NID DEC 26), province KP, district view",
    "asof": "2026-12-12",
    "read": READ,
    "camp": "NID DEC 26",
    "sub": "Day 1 \u2014 as districts file it",
    "d": D,
    "tot": TOT,
}
p = os.path.join(OUT, 'ndcov_1212.json')
with open(p, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
print(p, os.path.getsize(p), 'bytes')
print('OK _mkndcov_1212')
