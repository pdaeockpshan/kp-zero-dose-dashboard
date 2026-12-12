import io, json, sys

P = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
BLK = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\cday_block.html'
ROWS = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\_cdlive_rows.json'

s = io.open(P, encoding='utf-8', newline='').read()
n0 = len(s)
assert s.count('\r\n') == s.count('\n'), 'input not pure CRLF'
assert s.count('__CDDAY__') == 0

rows = json.load(io.open(ROWS, encoding='utf-8'))
block = io.open(BLK, encoding='utf-8', newline='').read()
assert block.count('__ROWS__') == 1
block = block.replace('__ROWS__', json.dumps(rows['r'], separators=(',', ':')))
block = block.replace('\r\n', '\n')

m = '\n<script>\n'
assert block.count(m) == 1
head, body = block.split(m)
assert head.rstrip().endswith('</section>')
assert body.rstrip().endswith('</script>')
pane = head.strip('\n') + '\n'
script = '<script>\n' + body.strip('\n') + '\n'
pane = pane.replace('\n', '\r\n')
script = script.replace('\n', '\r\n')


def one(old, new, label):
    global s
    assert s.count(old) == 1, (label, s.count(old))
    s = s.replace(old, new, 1)
    print('ok', label)


# 1 nav button, between Morning deployment and Evening review
nav = ('<button class="tab" data-tab="er"><span class="tl">Evening review</span>'
       '<span class="badge" id="bER">Day 1</span></button>')
assert s.count(nav) == 1 and s.count('data-tab="er"') == 1
one(nav, '<button class="tab" data-tab="cday"><span class="tl">Daily analysis</span>'
         '<span class="badge" id="bCD">Day 1</span></button>\r\n   ' + nav, 'nav')

# 2 TABS
one("'mdep','er','act'", "'mdep','er','cday','act'", 'TABS')

# 3 TABICO
one("mdep:'sun',zreg:'table'", "mdep:'sun',cday:'sliders',zreg:'table'", 'TABICO')

# 4 render dispatch
one('mdep:renderMDEP,er:renderER,act:renderAct,',
    'mdep:renderMDEP,er:renderER,cday:function(){if(window.renderCDay)window.renderCDay();},act:renderAct,',
    'render map')

# 5 pane straight after the Evening review pane
anchor = '</section>\r\n<!-- ================= SNID NOV-26: MORNING TEAM DEPLOYMENT ================= -->'
assert s.count(anchor) == 1
one(anchor, '</section>\r\n' + pane +
    '<!-- ================= SNID NOV-26: MORNING TEAM DEPLOYMENT ================= -->', 'pane')

# 6 module script before </body>
k = s.rfind('</body>')
assert k > 0 and s.count('</body>') == 1
s = s[:k] + script + s[k:]
print('ok script')

# 7 modality badge on the 16:12 coverage card's district column
one("  {k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'},\r\n  {k:'dv',l:'Division'},",
    "  {k:'d',l:'District',f:x=>'<b>'+esc(x.d)+'</b>'+(/^(PESHAWAR|KHYBER)$/.test(x.d)?'<span class=\"extb\">0\\u201310 ext</span>':'')},\r\n  {k:'dv',l:'Division'},",
    'NDCOV badge')

assert s.count('\r\n') == s.count('\n'), 'output has lone LF'
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('bytes', n0, '->', len(s), 'delta', len(s) - n0)
