"""The generic zrec route must keep the floor disclosure the published NDZD card carried."""
import io, os, re, sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')
S = io.open(P, encoding='utf-8', newline='').read()
NL = '\r\n' if '\r\n' in S else '\n'

OLD = " zrec(){hmRecMap('');}"
NEW = " zrec(){hmRecMap(' \\u00b7 an unfiled UC writes 0, so every count is a floor');}"


def apply():
    s = S
    if NEW in s:
        sys.exit('ABORT: already patched')
    if s.count(OLD) != 1:
        sys.exit('ABORT: %d matches' % s.count(OLD))
    s = s.replace(OLD, NEW)
    if len(re.findall(r'(?<!\r)\n', s)) != 0:
        sys.exit('ABORT: lone LF introduced')
    if s.count("hmRecMap('')") != 0:
        sys.exit('ABORT: a bare hmRecMap call remains')
    tmp = P + '.tmp_patch'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(tmp, P)
    print('applied, delta %+d chars, len %d' % (len(s) - len(S), len(s)))


def gate():
    s = io.open(P, encoding='utf-8', newline='').read()
    ok = NEW.replace('\n', NL) in s and "hmRecMap('')" not in s
    print('gate', 'PASS' if ok else 'FAIL', 'len', len(s), 'crlf', s.count('\r\n'),
          'loneLf', len(re.findall(r'(?<!\r)\n', s)),
          'floor', s.count('an unfiled UC writes 0'))


if __name__ == '__main__':
    gate() if '--gate' in sys.argv else apply()
