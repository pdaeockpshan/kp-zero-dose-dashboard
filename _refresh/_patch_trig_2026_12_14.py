"""Patch const TRIG + the two stale Nov-26 captions into all four HTML variants.

Reads _refresh/out/trig.json, replaces the JS literal after `const TRIG = ` (brace-matched,
quote/escape aware), and rewrites the files CRLF. Backs up every file first.
"""
import io
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FILES = ['index.html', 'preview.html', os.path.join('public', 'index.html'),
         'Zero_Dose_Digitization_Dashboard.html']


def bounds(t, start):
    i = t.index('{', start)
    depth = 0
    q = None
    esc = False
    for j in range(i, len(t)):
        c = t[j]
        if q:
            if esc:
                esc = False
            elif c == chr(92):
                esc = True
            elif c == q:
                q = None
        else:
            if c in '"' + "'":
                q = c
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    return i, j + 1
    raise SystemExit('ERR unclosed literal at %d' % start)


def read_crlf(p):
    with io.open(p, encoding='utf-8', newline='') as f:
        t = f.read()
    crlf = t.count('\r\n')
    if t.count('\r') != crlf or t.count('\n') != crlf:
        raise SystemExit('ERR %s is not uniformly CRLF' % p)
    return t.replace('\r\n', '\n')


def write_crlf(p, t):
    if '\r' in t:
        raise SystemExit('ERR stray CR in %s' % p)
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(t.replace('\n', '\r\n'))


def main():
    with io.open(os.path.join(HERE, 'out', 'trig.json'), encoding='utf-8') as f:
        payload = json.load(f)
    camps = [(x['id'], x['camp'], x['tot']) for x in payload['t']]
    if len(payload['t']) != 3 or any(x[1] != 'NID Dec-26' for x in camps):
        raise SystemExit('ERR unexpected payload camps: %r' % (camps,))
    lit = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    assert json.loads(lit) == payload

    stamp = time.strftime('%Y%m%d_%H%M%S')
    old_lit = None
    for f in FILES:
        p = os.path.join(REPO, f)
        t = read_crlf(p)
        s = t.find('const TRIG = ')
        if s < 0 or t.find('const TRIG = ', s + 1) >= 0:
            raise SystemExit('ERR %s: const TRIG anchor count != 1' % f)
        a, b = bounds(t, s)
        cur = t[a:b]
        if old_lit is None:
            old_lit = cur
        elif cur != old_lit:
            raise SystemExit('ERR %s: TRIG literal differs from the master' % f)
        old = json.loads(cur)
        if old.get('asof') != '2026-12-12':
            raise SystemExit('ERR %s: unexpected old asof %r' % (f, old.get('asof')))

        t2 = t[:a] + lit + t[b:]
        n1 = t2.count('MPQA feedback pending = Nov-26 UCs that met the MPQA trigger with no feedback in the portal.')
        n2 = t2.count("tt:'Nov-26 UCs that met the MPQA trigger with no feedback'")
        if n1 != 1 or n2 != 1:
            raise SystemExit('ERR %s: caption anchors %d/%d' % (f, n1, n2))
        t2 = t2.replace(
            'MPQA feedback pending = Nov-26 UCs that met the MPQA trigger with no feedback in the portal.',
            "MPQA feedback pending = UCs of '+MQ.camp+' that met the MPQA trigger with no feedback in the portal.")
        t2 = t2.replace(
            "tt:'Nov-26 UCs that met the MPQA trigger with no feedback'",
            "tt:'UCs of '+MQ.camp+' that met the MPQA trigger with no feedback'")
        if 'Nov-26 UCs that met the MPQA trigger' in t2:
            raise SystemExit('ERR %s: stale caption survived' % f)

        bak = os.path.join(HERE, '_bak_%s_before_trig_%s.html' % (f.replace(os.sep, '_'), stamp))
        shutil.copyfile(p, bak)
        write_crlf(p, t2)
        print('OK %s old %d new %d backup %s' % (f, len(cur), len(lit), os.path.basename(bak)))
    print('OK camps %r' % (camps,))


if __name__ == '__main__':
    main()
