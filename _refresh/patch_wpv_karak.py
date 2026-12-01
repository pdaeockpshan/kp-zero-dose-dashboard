"""Add the 8th confirmed WPV1 case of 2026 - Karak, S.G.Khel (KP/51/26/118) - to the EOC WPV register.

Source: EOC urgent case summary for the child (downloaded 01-Dec-2026) and the owner's
01-Dec-2026 message; the AFP record itself is in the 23-Nov line list as a pending entry
(UCODE 35103004, onset 2026-11-08, routine doses 0, SIA doses 6, FLANG 7 = Pashto).
The EOC summary also fixes age 14 months, sex F, notification 09-Nov, investigation 10-Nov.

Case: District KARAK (Kohat division), Tehsil TAKHT-E-NASRATI, UC S.G.KHEL, UCODE 35103004,
female, 14 months, onset 08-Nov-2026, routine OPV 0 -> zero-dose. Map point [150.8, 404.6]
pulled from UCPT (same projection that reproduces Mastak [155.9, 303.4]).

Scope decisions:
  * AFPD is NOT touched. The AFP master aggregates are a snapshot cut at 04-Nov-2026; a case
    with an 08-Nov onset is not in it, so injecting it would misrepresent the master and cascade
    into n / dy / mm. AFPD stays at 7 confirmed; the EOC WPV register (WPV/WPVH/KSOC/AMETA) is
    the lead source and moves to 8. The dashboard already frames the two sources separately.
  * The Khyber case reported in the same message is NOT added: no UC, onset, age, sex or dose
    record exists in any export or in the message, so it cannot be placed without fabrication.
  * The critical-analysis deck (renderC3Deck) had one hardcoded count sentence ("Seven WPV1
    cases ... Khyber 3, Bannu 3 and Wazir-N 1; the latest onset is 28-Oct-2026"). It is now
    derived from the register (WPVL / WD / AMETA.wlast) and its second table is retitled to the
    AFP master so its 7 stays attributed to the master.
  * No person-level identifier (name / father / phone) is written anywhere. The internal build
    already carries EPIDs for its seven cases, so its WPV payload gets the same treatment; the
    public build carries no EPID (as before).

Per file:
  index.html                       WPV, WPVH, KSOC, AMETA and the C3 deck sentence.
  Zero_Dose_Digitization_Dashboard  WPV only, with ep + exact onset. WPVH/KSOC/AMETA/markup in
                                    the internal build come from the master on push_master.py,
                                    which is why only the payload is patched here (the
                                    regeneration proof stays valid).

Run from the repo root: python _refresh/patch_wpv_karak.py
"""
import json
import os

PUB = 'index.html'
INT = 'Zero_Dose_Digitization_Dashboard.html'

PUB_WPV = ('{"dv": "KOHAT", "d": "KARAK", "t": "TAKHT-E-NASRATI", "u": "S.G.KHEL", '
           '"c": "35103004", "mo": "2026-11", "on": "2026-11", "m": "exact", '
           '"pt": [150.8, 404.6], "ag": 14, "sx": "F", "ty": "WPV1", "zd": true}, ')
INT_WPV = ('{"dv": "KOHAT", "d": "KARAK", "t": "TAKHT-E-NASRATI", "u": "S.G.KHEL", '
           '"c": "35103004", "mo": "2026-11", "on": "2026-11-08", "m": "exact", '
           '"pt": [150.8, 404.6], "ag": 14, "sx": "F", "ty": "WPV1", "zd": true, '
           '"ep": "KP/51/26/118"}, ')
WPVH_ROW = ('{"dv": "KOHAT", "d": "KARAK", "t": "TAKHT-E-NASRATI", "u": "S.G.KHEL", '
            '"c": "35103004", "on": "2026-11"}, ')


def sub(text, old, new, count=1):
    n = text.count(old)
    assert n == count, 'expected %d got %d for %r' % (count, n, old[:80])
    return text.replace(old, new, count)


def load(rel):
    return open(rel, encoding='utf-8', newline='').read()


def write(rel, s):
    assert s.count('\n') == s.count('\r\n'), '%s lost CRLF' % rel
    tmp = rel + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(tmp, rel)


def check_registers(s, name, first_checks, wpvh_len):
    dec = json.JSONDecoder()
    for lit in ('WPV', 'WPVH'):
        key = 'const %s = ' % lit
        i = s.index(key)
        st = i + len(key)
        arr, end = dec.raw_decode(s, st)
        assert json.dumps(arr, ensure_ascii=False) == s[st:end], '%s %s not byte-exact' % (name, lit)
        if lit == 'WPV':
            assert len(arr) == 8, '%s WPV should hold 8 cases, got %d' % (name, len(arr))
            for k, v in first_checks.items():
                assert arr[0][k] == v, '%s WPV[0][%r] = %r' % (name, k, arr[0][k])
        else:
            assert len(arr) == wpvh_len, '%s WPVH expected %d rows, got %d' % (
                name, wpvh_len, len(arr))


def add_pub(s):
    if '"c": "35103004", "mo": "2026-11"' in s:
        return s
    s = sub(s, 'const WPV = [', 'const WPV = [' + PUB_WPV)
    s = sub(s, 'const WPVH = [', 'const WPVH = [' + WPVH_ROW)
    s = sub(s, '{y:2026,dist:3,cases:7,m:3,f:4,lt2:5,zrd:0,ref:0,pas:7}',
            '{y:2026,dist:4,cases:8,m:3,f:5,lt2:6,zrd:1,ref:0,pas:8}')
    s = sub(s, '"wlast": "16-Oct-26", "wasof": "2026-11-06"',
            '"wlast": "08-Nov-26", "wasof": "2026-12-01"')
    # critical-analysis deck: derive the case count instead of typing it
    s = sub(s, "base('Surveillance \u2014 seven WPV1 cases in 2026'",
            "base('Surveillance \u2014 '+WPVL.length+' WPV1 cases in 2026'")
    s = sub(s, "{l:'WPV1',v:n0(AF.c1),s:'confirmed polio cases',c:RED}",
            "{l:'WPV1',v:n0(WPVL.length),s:'confirmed \u00b7 EOC register',c:RED}")
    s = sub(s, "['All KP',{t:String(AF.c1),b:true}]",
            "['All KP',{t:String(WPVL.length),b:true}]")
    s = sub(s, "table(s,['Surveillance indicator','2026'],[",
            "table(s,['AFP master indicator','2026'],[")
    s = sub(s,
            "  bullets(s,['Seven WPV1 cases with onset in 2026: Khyber 3, Bannu 3 and Wazir-N 1; "
            "the latest onset is 28-Oct-2026.',",
            "  const sp=wp.map(a=>DNAME(a[0])+' '+a[1]), spl=sp.length>1?"
            "sp.slice(0,-1).join(', ')+' and '+sp[sp.length-1]:(sp[0]||'none');\r\n"
            "  bullets(s,[WPVL.length+' WPV1 cases with onset in 2026: '+spl+"
            "'; the latest onset is '+((typeof AMETA!=='undefined'&&AMETA.wlast)||'')+'.',")
    return s


def add_int(s):
    if '"c": "35103004", "mo": "2026-11"' in s:
        return s
    return sub(s, 'const WPV = [', 'const WPV = [' + INT_WPV)


# ---------------------------------------------------------------- public master
s = load(PUB)
before = len(s)
s = add_pub(s)
check_registers(s, PUB, {'u': 'S.G.KHEL', 'd': 'KARAK', 'c': '35103004', 'zd': True, 'ag': 14},
               178)
assert "'Surveillance \u2014 seven" not in s and 'Seven WPV1 cases with onset' not in s
assert '{y:2026,dist:4,cases:8,m:3,f:5,lt2:6,zrd:1,ref:0,pas:8}' in s
assert '"wlast": "08-Nov-26", "wasof": "2026-12-01"' in s
write(PUB, s)
print('patched %s: %d -> %d bytes (%+d)' % (PUB, before, len(s), len(s) - before))

# ---------------------------------------------------------------- internal build
# WPVH/KSOC/AMETA/markup arrive from the master on push_master.py, so only the payload
# (which push_master preserves verbatim) is patched here.
s = load(INT)
before = len(s)
s = add_int(s)
check_registers(s, INT, {'u': 'S.G.KHEL', 'c': '35103004', 'zd': True, 'ep': 'KP/51/26/118',
                         'on': '2026-11-08'}, 177)
write(INT, s)
print('patched %s: %d -> %d bytes (%+d)' % (INT, before, len(s), len(s) - before))
