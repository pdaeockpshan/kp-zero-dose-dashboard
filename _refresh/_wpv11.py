import json
import os
import re
import tempfile
from pathlib import Path

import dashpatch

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / 'index.html'
INTERNAL = ROOT / 'Zero_Dose_Digitization_Dashboard.html'
SOURCE = ROOT / '_refresh' / 'SOURCES.md'


def read(path):
    return path.read_bytes().decode('utf-8')


def replace(text, old, new, count=1):
    assert text.count(old) == count, (old[:100], text.count(old), count)
    return text.replace(old, new)


def payload(text, name):
    start, end = dashpatch.payload_span(text, name)
    return json.loads(text[start:end])


def put(text, name, value):
    start, end = dashpatch.payload_span(text, name)
    return text[:start] + json.dumps(value, ensure_ascii=False) + text[end:]


def atomic(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = temp.name
        temp.write(text.encode('utf-8'))
    os.replace(name, path)


original = read(MASTER)
internal = read(INTERNAL)
preview = read(ROOT / 'preview.html')
assert original == preview == read(ROOT / 'public' / 'index.html')
assert original.count('\n') == original.count('\r\n')
assert internal.count('\n') == internal.count('\r\n')

geo = payload(original, 'UCREG')['r']
row = next(r for r in geo if r[0] == '33305049')
assert row[2:6] == ['MALAKAND', 'BAJOUR', 'SALARZAI', 'TALI']
point = payload(original, 'UCPT')['33305049']
case = dict(dv=row[2], d=row[3], t=row[4], u=row[5], c=row[0],
            mo='2026-12', on='2026-12', m='exact', pt=point,
            ag=18, sx='F', ty='WPV1', zd=False, ri=3, ipv=0, sia=7,
            dose_note='SIA doses under verification')
wpv = payload(original, 'WPV')
assert len(wpv) == 10 and not any(r['c'] == case['c'] for r in wpv)
text = replace(original, 'const WPV = [', 'const WPV = [' + json.dumps(case) + ', ')
history = {k: case[k] for k in ['dv', 'd', 't', 'u', 'c', 'on']}
assert len(payload(text, 'WPVH')) == 180
text = replace(text, 'const WPVH = [', 'const WPVH = [' + json.dumps(history) + ', ')
meta = payload(text, 'AMETA')
meta.update(wlast='Dec-26', wasof='2026-12-23', pak=13)
text = put(text, 'AMETA', meta)
watch = payload(text, 'WMETA')
assert watch['n'] == 177 and watch['unmatched'] == 3
watch.update(ref='2026-12-23', n=178)
text = put(text, 'WMETA', watch)

cap = ('<div class="cap">Sources: EOC WPV and cVDPV line lists read 07-Dec-2026, '
       'supplemented by the owner-supplied Bajour technical summary read 23-Dec-2026. '
       'WPV onsets through Dec-2026; 11 confirmed KP cases in 5 districts. '
       'The new case is at Tali UC, Salarzai, Bajour: female, 18 months, RI 3, IPV 0 '
       'and SIA 7 (under verification), carried as not zero-dose. The summary reports '
       '13 WPV1 cases across Pakistan in 2026; this is a national total, not the KP count. '
       'Genetic cluster A3A: 99.89% similarity to the Kunar/Dangam, Afghanistan case cited '
       'in the summary; no travel history reported. "Zero-dose" = the same child is on '
       'the ZD AFP list. The Bannu/Dirma Khel case has RI 3, IPV 2 and SIA 7 on record. '
       'The Khyber case with onset 16-Oct-2026 has no OPV-dose entry on the export, '
       'so it remains not zero-dose until doses are confirmed.</div>')
oldcap = next(l for l in text.splitlines() if l.startswith('<div class="cap">From the EOC portal WPV and cVDPV line lists,'))
text = replace(text, oldcap, cap)
oldhub = ('<b>WPV register to 13-Nov-2026 (portal read 07-Dec-2026):</b> the latest case is Bannu '
          '(Dirma Khel, onset 13-Nov-2026; RI 3, IPV 2 and SIA 7 doses, not zero-dose);')
newhub = ('<b>WPV register through Dec-2026 (EOC line lists plus Bajour technical summary read '
          '23-Dec-2026):</b> 11 confirmed KP cases across 5 districts. The latest case is Bajour '
          '(Tali UC, Salarzai, onset Dec-2026; female, 18 months; RI 3, IPV 0, SIA 7 under '
          'verification, not zero-dose);')
text = replace(text, oldhub, newhub)
text = replace(text, 'EOC register, onsets to 13-Nov-2026, read 07-Dec-2026',
               'EOC register plus Bajour technical summary, onsets through Dec-2026, read 23-Dec-2026', 2)
text = replace(text, 'plus the EOC WPV register (onsets to 13-Nov-2026, read 07-Dec-2026) for confirmed polio.',
               'plus the EOC WPV register and Bajour technical summary (onsets through Dec-2026, read 23-Dec-2026) for confirmed polio.')
text = replace(text, 'WPV register to 13-Nov-2026 (portal 07-Dec-2026)',
               'WPV register through Dec-2026 (EOC line lists plus Bajour technical summary read 23-Dec-2026)')
text = replace(text, 'cases · portal line list ', 'cases · register updated ')
text = replace(text, 'EOC line list${(AMETA.wasof||AMETA.asof)', 'EOC register + technical summary${(AMETA.wasof||AMETA.asof)')
text = replace(text, 'confirmed cases: EOC line list', 'confirmed cases: EOC register + technical summary', 2)
text = replace(text, 'Sources: EOC line list of WPV cases since ', 'Sources: EOC WPV case line list plus Bajour technical summary, history since ')

text = replace(text, '{y:2026,dist:4,cases:10,m:4,f:6,lt2:7,zrd:0,ref:0,pas:10}',
               '{y:2026,dist:5,cases:11,m:4,f:7,lt2:8,zrd:0,ref:0,pas:10}')
text = replace(text, '// Case-profile source: EOC portal Statistics page (KP,KPTD), "Key Social Characteristics, Polio Cases" table, read 2026-12-07.',
               '// Source: EOC social characteristics, 07-Dec-2026; Bajour age, sex and RI history, 23-Dec-2026.')
ksc = ('The 2026 age, sex, case and district totals include the Bajour technical summary read '
       '23-Dec-2026. Refusal and Pashto-speaking counts cover the 10 earlier cases only: neither '
       'history is reported for the new case, and Pushtoon ethnicity is not treated as a language record.')
oldksc = next(l for l in text.splitlines() if "el('capKSC').textContent=" in l)
text = replace(text, oldksc, oldksc[:-2] + ' ' + ksc + "';")
text = replace(text, "{k:'ref',l:'Refusal',n:1},{k:'pas',l:'Pashto speaking',n:1}",
               "{k:'ref',l:'Refusal',n:1,f:x=>fmt(x.ref)+(x.y===2026?'*':'')},{k:'pas',l:'Pashto speaking',n:1,f:x=>fmt(x.pas)+(x.y===2026?'*':'')}")
text = replace(text, "'Refusal','Pashto speaking'],ksoc.map", "'Refusal (known history)','Pashto speaking (known history)','History assessed'],ksoc.map")
text = replace(text, 'x.zrd,x.ref,x.pas]));};', 'x.zrd,x.ref,x.pas,x.y===2026?10:x.cases]));};')
text = replace(text, "td(x.ref,i,7),td(x.pas,i,8)", "td(String(x.ref)+(x.y===2026?'*':''),i,7),td(String(x.pas)+(x.y===2026?'*':''),i,8)")
text = replace(text, '${k.ref} refusal · ${k.pas} Pashto speaking.', '${k.ref} recorded refusal · ${k.pas} recorded Pashto speaking (10 of 11 histories assessed).')
text = replace(text, '(KP & KPTD, read 7 Dec 2026).',
               '(KP & KPTD, read 7 Dec 2026), supplemented by Bajour technical summary, 23 Dec 2026. *2026 refusal and language: 10 of 11 histories assessed.')
text = replace(text, 'WPV / WPVH — EOC WPV register.',
               'WPV / WPVH — EOC WPV register plus Bajour technical summary read 23-Dec-2026.')
text = replace(text, "'. <b>Province:</b> '+F(O.wpvKP26.length)+' WPV1 case(s) in 2026 across KP'+",
               "'. <b>Province:</b> '+F(O.wpvKP26.length)+' WPV1 case(s) in 2026 across KP (EOC register plus Bajour technical summary read 23-Dec-2026)'+")

private = dict(case, on='2026-12-05', ep='KP-33-26-162')
assert len(payload(internal, 'WPV')) == 10
updated_internal = replace(internal, 'const WPV = [', 'const WPV = [' + json.dumps(private) + ', ')

oldsrc = read(SOURCE)
newsrc = oldsrc
lines = oldsrc.splitlines()
source_line = next(l for l in lines if l.startswith('| `wpv` |'))
source_line_new = source_line.replace('`AFPD.y`/`dy`/`mm` confirmed columns', 'confirmed-register metadata')
source_line_new = source_line_new.replace('and the `AFPD` confirmed columns (`y[year].c1/cw`, `dy[d]`, `mm[d]` month cut) must be moved with `WPV` in the same round or the year trend, district table and home card disagree.',
                                         'and confirmed-register metadata move together. AFP master (`AFPD`) and line-list classification keep their own source cutoffs; never top them up from the WPV register.')
note = (' **23-Dec-2026 owner technical summary:** Bajour / Salarzai / Tali, UC `33305049`, '
        'map point `[188.7, 207.5]`; female, 18 months, onset Dec-2026 (internal 05-Dec-2026), '
        'RI 3 / IPV 0 / SIA 7 under verification, not zero-dose. Source: owner attachment '
        '`13. Technical  Summary of Polio case (KP-33-26-162).docx`, not a fresh portal export. '
        '11 KP cases across 5 districts; 181 historical rows, 178 matched after 3 unmatched. '
        'National total 13 is labelled Pakistan-wide. Genetic cluster A3A, 99.89% similarity '
        'to the Kunar/Dangam Afghanistan case cited in the summary; no travel history reported. '
        '`KSOC` age/sex/case/district totals include the new case; refusal and spoken language '
        'are unreported for it, so their known counts cover only 10 of 11 cases. '
        '`WMETA.ref` advances to 23-Dec-2026, ES stays through 30-Nov; `WPVAN` remains the '
        '14-Dec source snapshot. The internal build receives only its private `WPV` row now; '
        'common markup/history await explicit variant-sync approval. ')
source_line_new = source_line_new[:-1] + note + '|'
newsrc = replace(newsrc, source_line, source_line_new)

for name in ['AFP', 'VCH', 'AFPD', 'AFPUC', 'SURVW', 'ESD', 'WPVAN', 'ZD', 'EPI', 'CTRAN', 'CDLIVE', 'NDZD']:
    assert dashpatch.get_payload(original, name) == dashpatch.get_payload(text, name), name
    assert dashpatch.get_payload(internal, name) == dashpatch.get_payload(updated_internal, name), name
assert payload(text, 'WPV')[1:] == wpv
assert payload(text, 'WPVH')[1:] == payload(original, 'WPVH')
assert len(payload(text, 'WPV')) == 11
assert len({r['d'] for r in payload(text, 'WPV')}) == 5
assert 'KP-33-26-162' not in text and '2026-12-05' not in json.dumps(payload(text, 'WPV'))
assert text.count('\n') == text.count('\r\n')
assert updated_internal.count('\n') == updated_internal.count('\r\n')
assert '13-Nov-2026, read 07-Dec-2026' not in text
for path, content in [(MASTER, text), (INTERNAL, updated_internal), (SOURCE, newsrc)]:
    atomic(path, content)
    print('Updated', path.name, len(content.encode('utf-8')), 'bytes')
print('WPV: 11 cases / 5 districts; WPVH: 181; WMETA: 178 matched; held payloads unchanged')
