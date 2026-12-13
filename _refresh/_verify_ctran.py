import io, re, json, collections, difflib

H = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
B = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\_bak_index_before_ctran_20261213_193634.html'

def find_block(s, start):
    d = 0; q = None; i = start
    while i < len(s):
        c = s[i]
        if q:
            if c == chr(92): i += 2; continue
            if c == q: q = None
        else:
            if c in ('"', "'"): q = c
            elif c == '{': d += 1
            elif c == '}':
                d -= 1
                if d == 0: return i
        i += 1
    return -1

def js2json(x):
    out = []; i = 0; n = len(x); bs = chr(92)
    while i < n:
        c = x[i]
        if c in ('"', "'"):
            qq = c; i += 1; buf = []
            while i < n:
                ch = x[i]
                if ch == bs:
                    nx = x[i+1] if i+1 < n else ''
                    if nx == "'": buf.append("'")
                    elif nx == '"': buf.append(bs + '"')
                    else: buf.append(ch); buf.append(nx)
                    i += 2; continue
                if ch == qq: i += 1; break
                if ch == '"': buf.append(bs + '"')
                else: buf.append(ch)
                i += 1
            out.append('"' + ''.join(buf) + '"')
        else:
            out.append(c); i += 1
    return ''.join(out)

raw = io.open(H, 'r', encoding='utf-8', newline='').read()
rawO = io.open(B, 'r', encoding='utf-8', newline='').read()
print('CRLF parity:', raw.count('\r\n') == raw.count('\n') == raw.count('\r'))
s = raw.replace('\r\n', '\n'); o = rawO.replace('\r\n', '\n')

a = s.find("const CTRAN={")
st = s.find('{', a); e = find_block(s, st)
ob = o.find("const CTRAN={")
ost = o.find('{', ob); oe = find_block(o, ost)
print('prefix identical (up to CTRAN):', s[:st] == o[:ost], len(s[:st]))
print('block lines old/new:', o[ost:oe+1].count('\n') + 1, s[st:e+1].count('\n') + 1)

CT = json.loads(js2json(re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', s[st:e+1])))
p = CT['spots']
filed = [x for x in p if x[6]]
print('payload: read', CT['read'], 'reg', len(CT['reg']), sum(x[1] for x in CT['reg']), sum(x[2] for x in CT['reg']))
print('payload: spots', len(p), 'teams', sum(x[5] for x in p), 'filed', len(filed),
      'fT', sum(x[5] for x in filed), 'recorded', sum(sum(x[6]) for x in filed))
print('payload: day1', sum(1 for x in p if x[6]), sum(x[6][0] for x in p if x[6]),
      '| day2', sum(1 for x in p if len(x[6]) > 1), sum(x[6][1] for x in p if len(x[6]) > 1))

print('\nafter-block diff lines:')
diff = list(difflib.unified_diff(o[oe+1:].split('\n'), s[e+1:].split('\n'), lineterm='', n=0))
print('diff entries:', len(diff))
for line in diff[:30]:
    print(line[:220])
print('\ncaption note present:', 'The spot tab sums to' in s)
