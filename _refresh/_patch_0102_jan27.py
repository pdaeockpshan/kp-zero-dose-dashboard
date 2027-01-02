import io, json, os, sys, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P = os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, '_refresh', 'out')

def rd(p):
    return open(p, 'r', newline='', encoding='utf-8').read()

def lf2crlf(t):
    t = t.replace('\r\n', '\n')
    assert '\r' not in t, 'stray CR in fragment'
    return t.replace('\n', '\r\n')

s0 = rd(P)
s = s0
log = []

def sub1(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, '%s: count=%d' % (label, n)
    s = s.replace(old, new)
    log.append(label)

# ---------- (a) payloads NJSC + NJTL ----------
njsc = json.loads(rd(os.path.join(OUT, 'njsc.json')))
njtl = json.loads(rd(os.path.join(OUT, 'njtl.json')))
assert njsc['tot'] == {'d': 30, 'teh': 132, 'uc': 1214, 'tg': 6121228}, njsc['tot']
assert sum(r['teh'] for r in njsc['rows']) == 132
assert sum(r['uc'] for r in njsc['rows']) == 1214
assert sum(r['tg'] for r in njsc['rows']) == 6121228
assert len(njsc['u']) == 1214 and sum(u[6] for u in njsc['u']) == 6121228
assert njsc['camp'] == 'NID Jan-2027' and njsc['asof'] == '2027-01-02' and njsc['scope'] == 'Full District'
assert njsc['out'] == ['BATAGRAM', 'BUNER', 'CHITRALLOWER', 'CHITRALUPPER', 'MANSEHRA', 'SHANGLA']
assert len(njsc['rows']) == 30 and len(set(r['d'] for r in njsc['rows'])) == 30
assert njtl['camp'] == 'NID Jan-2027' and njtl['vac'] == 'bOPV'
assert (njtl['st'], njtl['en'], njtl['from'], njtl['to']) == ('2027-01-25', '2027-01-31', '2027-01-06', '2027-02-08')
assert len(njtl['a']) == 28
js_sc = json.dumps(njsc, ensure_ascii=False, separators=(',', ':'))
js_tl = json.dumps(njtl, ensure_ascii=False, separators=(',', ':'))
for nm, t in (('NJSC', js_sc), ('NJTL', js_tl)):
    assert '</' not in t and '\u2028' not in t and '\u2029' not in t and '\r' not in t and '\n' not in t, nm
sub1('\r\nconst AFP = [',
     '\r\nconst NJSC = ' + js_sc + ';\r\nconst NJTL = ' + js_tl + ';\r\nconst AFP = [',
     'payloads NJSC+NJTL')

# BAR SWAT row in the Dec resource plan (for the derived note)
i = s0.index('const NRMP = ')
e = s0.index('\r\n', i)
nrmp = json.loads(s0[i + len('const NRMP = '):e].rstrip().rstrip(';'))
bs = [r for r in nrmp['rows'] if str(r.get('src') or r.get('d') or '') == 'BAR SWAT']
print('BAR SWAT row:', bs)
assert len(bs) == 1 and bs[0]['teh'] == 3 and bs[0]['uc'] == 28, bs

# ---------- (b) CTRAN block ----------
ct = rd(os.path.join(OUT, 'ctran_block_0102.js'))
ctb = lf2crlf(ct)
assert ctb.startswith("const CTRAN={read:'2027-01-02'")
assert ctb.endswith('};')
i = s.index('const CTRAN={')
e = s.index('\r\n};', i) + 4
old = s[i:e]
assert old.startswith("const CTRAN={read:'2026-12-23'"), old[:40]
assert old.endswith('\r\n};')
s = s[:i] + ctb + s[e:]
log.append('CTRAN block swapped (%d -> %d chars)' % (len(old), len(ctb)))

# ---------- (c) bubble JS block ----------
m1 = '// ---------- NID Dec-26 scope: the concluded 12\u201318 Dec round, plan as filed ----------'
j = s.index(m1)
k = s.index('function renderNID(){', j)
oldblk = s[j:k]
assert oldblk.count('const ND_POS=') == 1 and oldblk.count('\r\nconst ndRows=') == 1
keepA = oldblk[oldblk.index('const ND_POS='):oldblk.index('\r\nconst ndRows=')]
keepB = oldblk[oldblk.index('const ndDays='):oldblk.index('function ndMap(){')]
head = lf2crlf(rd(os.path.join(OUT, 'nj_bubble_head_0102.js')).rstrip('\n'))
tail = lf2crlf(rd(os.path.join(OUT, 'nj_bubble_tail_0102.js')).rstrip('\n'))
newblk = ('// ---------- NID Jan-2027 scope: filed district scope (NJSC) + activities timeline (NJTL) ----------\r\n'
          + keepA + '\r\n' + head + '\r\n' + keepB + tail + '\r\n')
s = s[:j] + newblk + s[k:]
log.append('bubble JS block replaced (%d -> %d chars)' % (len(oldblk), len(newblk)))

# ---------- (d) renderNJSC + renderNJTL before the fIPV marker ----------
m4 = '// ---------- fIPV Peshawar & Khyber ----------'
rend = lf2crlf(rd(os.path.join(OUT, 'nj_render_0102.js')).rstrip('\n'))
assert s.count(m4) == 1
s = s.replace(m4, rend + '\r\n\r\n' + m4, 1)
log.append('renderNJSC + renderNJTL inserted')

# ---------- (e) cards at the top of #cpreNew ----------
anchor = '<div id="cpreNew">\r\n'
assert s.count(anchor) == 1
cards = lf2crlf(rd(os.path.join(OUT, 'nj_cards_0102.html')).rstrip('\n')) + '\r\n'
s = s.replace(anchor, anchor + cards, 1)
log.append('scope + timeline cards inserted')

# ---------- (f) renderCPre hook + campaign option label ----------
old_isn = "if(isN){ el('fCPCnote').textContent=((NEPD&&NEPD.camp)||'NID Dec-26')+' NEAP grid'+(NEPD&&NEPD.asof?' \u00b7 as of '+NEPD.asof:'')+' \u00b7 countdown calendar '+(typeof NACD!=='undefined'&&NACD?NACD.from+' to '+NACD.en:''); const ob=el('btnPRAopen'); if(ob)ob.onclick=()=>setTab('pcra'); renderNEPD(); renderNDCOV(); renderDEC(); return; }"
new_isn = "if(isN){ el('fCPCnote').textContent=((NEPD&&NEPD.camp)||'NID Dec-26')+' NEAP grid'+(NEPD&&NEPD.asof?' \u00b7 as of '+NEPD.asof:'')+' \u00b7 countdown calendar '+(typeof NACD!=='undefined'&&NACD?NACD.from+' to '+NACD.en:'')+' \u00b7 NID Jan-2027 scope as of '+((typeof NJSC!=='undefined'&&NJSC&&NJSC.asof)||'')+' \u00b7 timeline '+((typeof NJTL!=='undefined'&&NJTL)?NJTL.from+' to '+NJTL.to:''); const ob=el('btnPRAopen'); if(ob)ob.onclick=()=>setTab('pcra'); renderNJSC(); renderNJTL(); renderNEPD(); renderNDCOV(); renderDEC(); return; }"
sub1(old_isn, new_isn, 'renderCPre isN branch')

sub1("' \u00b7 pre-campaign activities (round ran 12\u201318 Dec)</option>'",
     "' round as filed \u00b7 NID Jan-2027 scope & timeline</option>'",
     'cpreCamp option label')

# ---------- (g) static prose ----------
sub1('NID Jan-2027 follows, with no date communicated yet.</li>',
     'NID Jan-2027 follows, planned for 25\u201331 January 2027 per the EOC activities timeline.</li>',
     'static 2188')
sub1('and the next round, NID Jan-2027, has no date communicated yet, so the actions below are carried into it.',
     'and the next round, NID Jan-2027, is planned for 25\u201331 January 2027 per the EOC activities timeline, so the actions below are carried into it.',
     'static 26197')
sub1('<b>Decision horizon</b><span>NID Jan-2027, dates awaited</span>',
     '<b>Decision horizon</b><span>NID Jan-2027, 25\u201331 January 2027 (planned)</span>',
     'static 26198')
sub1("'Decision horizon: NID Jan-2027, dates awaited'",
     "'Decision horizon: NID Jan-2027, 25\u201331 January 2027 (planned)'",
     'static 26270')
sub1('NID Jan-2027 has no date communicated and no NEAP grid loaded, so nothing here is re-based on it.</p></div>',
     'NID Jan-2027 is planned for 25\u201331 January 2027 per the EOC activities timeline; its NEAP readiness grid is not yet filed, so nothing here is re-based on it.</p></div>',
     'static 27121')
sub1("NID Jan-2027 has no date communicated yet.',{x:M,",
     "NID Jan-2027 is planned for 25\u201331 January 2027 per the EOC activities timeline; its NEAP readiness grid is not yet filed.',{x:M,",
     'static 27166')

# hero chip + bubble button
sub1('title="NID Jan-2027 is planned for the second half of January 2027; the official dates are not communicated yet. Click to dismiss this chip \u2014 the launch bubble opens from the button below.">NID Jan-2027 \u00b7 second half of January \u00b7 dates awaited</span>',
     'title="NID Jan-2027 is planned for 25\u201331 January 2027 (bOPV) per the EOC activities timeline. Click to dismiss this chip \u2014 the launch bubble opens from the button below.">NID Jan-2027 \u00b7 25\u201331 Jan 2027 \u00b7 countdown loading</span>',
     'hero chip')
sub1('title="NID Jan-2027 \u2014 planned for the second half of January 2027, dates awaited. Opens the launch bubble, which also carries the concluded NID Dec-2026 plan as reference."><span class="hi" data-ic="cal"></span>NID Jan-2027 \u00b7 dates awaited</button>',
     'title="NID Jan-2027 \u2014 planned for 25\u201331 January 2027 (bOPV) per the EOC activities timeline. Opens the launch bubble with the filed district scope, target and countdown."><span class="hi" data-ic="cal"></span>NID Jan-2027 \u00b7 25\u201331 Jan 2027</button>',
     'hero hNdPop')

# bubble markup
sub1('<!-- ============ NID Jan-2027 launch bubble: dates awaited + concluded Dec-2026 scope map ============ -->',
     '<!-- ============ NID Jan-2027 launch bubble: countdown, filed district scope map and target ============ -->',
     'bubble comment')
sub1('<div class="sncd" id="ndCd"><div class="cd wide"><b>Dates awaited</b><span>NID Jan-2027 is planned for the second half of January 2027. The official notification has not been shared, so no countdown is shown.</span></div></div>',
     '<div class="sncd" id="ndCd"><div class="cd wide"><b>Countdown</b><span>Loading the NID Jan-2027 countdown from the EOC activities timeline.</span></div></div>',
     'bubble ndCd')
sub1('<div class="cap" style="margin:0 0 8px"><b>Reference below:</b> the concluded NID Dec-2026 plan as filed \u2014 not January-2027 figures.</div>',
     '<div class="cap" style="margin:0 0 8px"><b>Scope below:</b> the NID Jan-2027 district scope as filed in KP SCOPE NID JAN-27.xlsx \u2014 30 districts, whole-district scope. The resource micro-plan with team counts is not yet shared.</div>',
     'bubble cap')
sub1('id="ndGo" type="button">Open the concluded NID Dec-2026 page</button>',
     'id="ndGo" type="button">Open the NID Jan-2027 scope &amp; timeline</button>',
     'bubble ndGo')

# pre-campaign hub description
sub1('This page carries the <b>NID Dec-26</b> round as districts filed it before the campaign ran:',
     'This page opens with the <b>NID Jan-2027</b> round as filed: the district scope (30 districts, 1,214 UCs, 132 tehsils, 6,121,228 children) and the EOC activities timeline (campaign planned 25\u201331 Jan 2027, bOPV). Below it sits the <b>NID Dec-26</b> round as districts filed it before the campaign ran:',
     'pre-campaign hub paragraph')

# ---------- integrity ----------
assert s.count('\n') == s.count('\r\n'), 'lone LF found'
assert '\r' in s and s.count('\r') == s.count('\r\n')
assert s != s0

# backup + atomic write
bak = os.path.join(OUT, '_index_before_0102.html')
if not os.path.exists(bak):
    open(bak, 'w', newline='', encoding='utf-8').write(s0)
tmp = P + '.tmp0102'
open(tmp, 'w', newline='', encoding='utf-8').write(s)
os.replace(tmp, P)

for x in log:
    print('OK', x)
print('length %d -> %d' % (len(s0), len(s)))
print('crlf lines', s.count('\r\n'))
print('md5', hashlib.md5(s.encode('utf-8')).hexdigest())
