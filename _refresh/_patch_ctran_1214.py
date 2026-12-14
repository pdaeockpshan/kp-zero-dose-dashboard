import io, re, shutil, time

P = 'index.html'
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r' not in s.replace('\r\n', ''), 'lone CR before patch'

old_read = "const CTRAN={read:'2026-12-13'"
assert s.count(old_read) == 1
s = s.replace(old_read, "const CTRAN={read:'2026-12-14'")

upd = [
    ('KEICH', '36002012', 25),
    ('DERA CITY-II', '36002003', 15),
    ('CITY-III', '36002008', 37),
    ('LACHRA', '36002015', 33),
    ('MURYALI', '36002021', 103),
    ('RATTA KULACHI', '36002017', 15),
    ('DERA CITY-IV', '36002005', 39),
    ('MAHRA', '36006003', 50),
    ('KIRIKHESOR', '36007003', 16),
    ('KOTJAI', '36007005', 33),
    ('LAAR', '36007002', 18),
    ('PAHARPUR', '36007007', 20),
]
added = 0
for uc, code, d2 in upd:
    anchor = "['DIKHAN','%s','%s'," % (uc, code)
    assert s.count(anchor) == 1, anchor
    a = s.index(anchor)
    b = s.index('\n', a)
    line = s[a:b]
    m = re.search(r',1,\[(\d+)\]\]', line)
    assert m, line
    new = line[:m.start()] + ',1,[%s,%d]]' % (m.group(1), d2) + line[m.end():]
    s = s[:a] + new + s[b:]
    added += d2
assert added == 404, added

old_d = '12-Dec-2026 19:09' + chr(92) + 'u2013' + '19:11'
assert s.count(old_d) == 4, s.count(old_d)
s = s.replace(old_d, '14-Dec-2026 08:00' + chr(92) + 'u2013' + '08:30')

assert '\r' not in s.replace('\r\n', '')
bk = P.replace('index.html', '_refresh/_bak_index_before_ctran_' + time.strftime('%H%M%S') + '.html')
shutil.copy2(P, bk)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('wrote', len(s), 'chars; +404 across 12 DIKHAN spots; 4 monitoring vintages bumped')
print('backup', bk)
