# -*- coding: utf-8 -*-
"""Verify the generated Hangu Word/deck pack by reading the XML text runs back.

Checks three things a rebuild can silently break: template placeholders that never got filled,
figures that no longer match hangu_facts.json, and non-ASCII that arrived as mojibake.
Writes a UTF-8 report because the Windows console is cp1252 and would itself mangle the middots.
"""
import io
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
STAMP = '29-Dec-2026'
DX = os.path.join(OUT, 'Hangu_detailed_analysis_%s.docx' % STAMP)
PX = os.path.join(OUT, 'Hangu_detailed_analysis_%s.pptx' % STAMP)
F = json.load(io.open(os.path.join(HERE, 'hangu_facts.json'), encoding='utf-8'))

rep = io.open(os.path.join(HERE, '_pack_verify.txt'), 'w', encoding='utf-8')
fails = []


def w(t):
    rep.write(t + '\n')


def runs(path, member_pat):
    txts = []
    with zipfile.ZipFile(path) as z:
        for nm in sorted(z.namelist()):
            if re.match(member_pat, nm):
                xml = z.read(nm).decode('utf-8')
                for m in re.findall(r'<a:t>(.*?)</a:t>|<w:t[^>]*>(.*?)</w:t>', xml, re.S):
                    t = m[0] or m[1]
                    t = (t.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
                          .replace('&quot;', '"').replace('&apos;', "'").replace('&#2;', ' '))
                    txts.append(t)
        n = len([x for x in z.namelist() if re.match(member_pat, x)])
    return txts, n


def unescape_ppt(xml):
    return xml


dtext, dparts = runs(DX, r'word/(document|footer\d*)\.xml')
ptext, pparts = runs(PX, r'ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml')
D = '\n'.join(dtext)
P = '\n'.join(ptext)
w('docx %d bytes, %d text runs, %d xml parts' % (os.path.getsize(DX), len(dtext), dparts))
w('pptx %d bytes, %d text runs, %d xml parts' % (os.path.getsize(PX), len(ptext), pparts))

slides = len(set(re.findall(r'ppt/slides/slide(\d+)\.xml', ' '.join(
    zipfile.ZipFile(PX).namelist()))))
w('slides: %d   notes: %d' % (slides, len(re.findall(r'ppt/notesSlides/notesSlide\d+\.xml',
                                                     ' '.join(zipfile.ZipFile(PX).namelist())))))

# ---------------------------------------------------------------- placeholders / junk
# A bare brace/percent scan hits legitimate payload text (the indicator name
# "Sentinal events{Outbreak of VDPs ...} last 12 months"), so test only for the shapes an
# unfilled placeholder actually leaves behind: "%(dot)f", "%s", "{0}", "{:,.1f}".
BAD_PAT = [r'%\.\d+f', r'%s', r'%d', r'%r', r'%%', r'\{"', r'\[\d', r'\bnan\b', r'\bNone\b', r'\bnull\b',
           r'\{\d+\}', r'\{:[^}]*\}', r'TODO', r'XXX', r'Ã', r'â€', r'ï¿½']
for pat in BAD_PAT:
    for name, blob in (('docx', D), ('pptx', P)):
        m = re.search(pat, blob)
        if m:
            fails.append('%s contains %r (e.g. %r)' % (name, pat, m.group(0)))
            i = m.start()
            w('  context %s %r: ...%s...' % (name, pat,
                                             blob[max(0, i - 90):i + 90].replace('\n', ' | ')))

# ---------------------------------------------------------------- internal accessor names
# The pack is for onward sharing, so a payload const must not appear in its code form
# (SURVW.sm, AFPD.dy[x][y], CAMP[LCP], EMETA.last_full).  Real export names (NEAP, NEPD,
# AFP.REC, a .xlsx filename) are allowed.
ACCESSOR = re.compile(r'[A-Z]{2,7}\.[a-z_]{2,}|[A-Z]{3,}\[[^\]]{0,20}\]|\bnulls\b')
for name, blob in (('docx', D), ('pptx', P)):
    for m in set(x.group(0) for x in ACCESSOR.finditer(blob)):
        fails.append('%s renders an internal accessor/raw value: %r' % (name, m))
        i = blob.find(m)
        w('  context %s %r: ...%s...' % (name, m, blob[max(0, i - 90):i + 90].replace('\n', ' | ')))

# ---------------------------------------------------------------- figures that must appear
M = {r['campaign']: r for r in F['campaign_quality']['rounds']}
ZDC = F['zero_dose']['by_campaign']
YT = F['epi']['blocks']['HANGU|ytd']
AW = F['surveillance']['afp_weekly']
AM = F['surveillance']['afp_master']
ENV = F['surveillance']['environmental']
HRA = F['risk']['hra_rollup']
HRAT = F['risk']['hra_trend']

EXPECT = [
    ('tier D', ['D tier', 'tier D'], 'either'),
    ('Dec-26 score', ['83.3', '83.33'], 'either'),
    ('Sept LQAS', ['25.0', '25%'], 'either'),
    ('HRA Sep marks pct', ['77.7', '77.71'], 'either'),
    ('HRA delta', ['6.53'], 'both'),
    ('Dec-26 recorded', ['961'], 'both'),
    ('Dec-26 covered', ['194'], 'both'),
    ('Nov-26 recorded', ['1,144', '1144'], 'either'),
    ('Nov-26 covered', ['911'], 'both'),
    ('MR-2 YTD', ['68.9'], 'both'),
    ('MR-2 six-month', ['67.8'], 'both'),
    ('OPV-0 YTD', ['17.1'], 'both'),
    ('NP-AFP Hangu', ['34.80', '34.7985'], 'either'),
    ('stool adequacy weekly', ['90.36'], 'both'),
    ('AFP 2026 cases', ['90'], 'both'),
    ('zero-dose AFP 2026', ['1'], 'both'),
    ('ES 2026 sites', ['11'], 'both'),
    ('WPV1 province', ['11'], 'both'),
    ('council count 19', ['19'], 'both'),
    ('MPQA Nov planned/scored', ['8', '7'], 'both'),
    ('ICM trigger open', ['4', '1'], 'both'),
    ('Sept ZD covered pct', ['56.9'], 'both'),
    ('Penta-1 to MR-1 dropout', ['5.00', '5%'], 'either'),
    ('MR-1 to MR-2 dropout', ['36'], 'both'),
    ('IPV dropout', ['22'], 'both'),
    ('watch rank 27', ['27'], 'both'),
    ('DALLAN', ['DALLAN'], 'both'),
    ('BILYAMINA', ['BILYAMINA'], 'both'),
    ('16 gaps present', ['The pre-campaign table carries no row'], 'both'),
]
for label, needles, where in EXPECT:
    hitd = any(n in D for n in needles)
    hitp = any(n in P for n in needles)
    ok = (hitd and hitp) if where == 'both' else (hitd or hitp)
    if not ok:
        fails.append('missing %s (needles %s; docx=%s pptx=%s)' % (label, needles, hitd, hitp))
    w('%-26s docx=%-5s pptx=%-5s  %s' % (label, hitd, hitp, 'ok' if ok else 'FAIL'))

# ---------------------------------------------------------------- derived claims re-checked
recomputed = [
    ('Dec-26 ZD covered pct', ZDC['NID DEC 2026']['covered'] / ZDC['NID DEC 2026']['recorded'] * 100, '20.2'),
    ('Nov-26 ZD covered pct', ZDC['SNID Nov 2026']['covered'] / ZDC['SNID Nov 2026']['recorded'] * 100, '79.6'),
    ('Apr-26 uncovered', ZDC['NID DEC 2026']['recorded'] - ZDC['NID DEC 2026']['covered'], '767'),
    ('medium share district', HRA['medium'] / HRA['councils'] * 100, '63.2'),
    ('HRA low share', HRA['low'] / HRA['councils'] * 100, '36.8'),
    ('still-missed Sept', M['SNID Sept 2026']['measures']['still_missed_pct'], '1.06'),
    ('worst round is Sept/May 64.29', M['SNID Sept 2026']['score'], '64.29'),
]
for label, val, shown in recomputed:
    good = abs(val - float(shown)) < 0.06
    present = shown in D or shown in P
    w('%-28s computed=%.2f shown=%s present=%s  %s' % (label, val, shown, present,
                                                       'ok' if good and present else 'FAIL'))
    if not (good and present):
        fails.append('derived %s: computed %.4f, shown %s present=%s' % (label, val, shown, present))

# ---------------------------------------------------------------- no PII-shaped strings
with zipfile.ZipFile(DX) as z:
    names = z.namelist()
for tag, blob in (('docx', D), ('pptx', P)):
    for bad in ['father of', 'child name', 'Amin Ullah', 'IDIMS ID']:
        if bad.lower() in blob.lower():
            fails.append('%s leaks a person-level phrase: %s' % (tag, bad))
    # "monitor name" is only allowed inside the pack's own PII disclosure sentence.
    for m in re.finditer(r'monitor names?', blob, re.I):
        if 'no child, household or' not in blob[max(0, m.start() - 120):m.start()].lower():
            fails.append('%s has a monitor-name phrase outside the disclosure line: %s'
                         % (tag, blob[max(0, m.start() - 60):m.start() + 40].replace('\n', ' | ')))

w('')
w('docx chars %d, pptx chars %d' % (len(D), len(P)))
w('RESULT: %s' % ('PASS - %d checks' % (len(EXPECT) + len(recomputed)) if not fails
                  else 'FAIL x%d' % len(fails)))
for f in fails:
    w('  ! ' + f)
rep.close()
print('RESULT: %s' % ('PASS' if not fails else 'FAIL %d' % len(fails)))
sys.exit(1 if fails else 0)
