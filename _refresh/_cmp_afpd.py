import io, json, os, re, subprocess, sys

ROOT = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
BS = chr(92)

def blob(text, name):
    m = re.search(r'(?:const|let|var)\s+' + name + r'\s*=', text)
    if not m:
        return None
    i = m.start()
    j = min(k for k in (text.find('{', i), text.find('[', i)) if k >= 0)
    stack = []
    k = j
    inq = None
    while k < len(text):
        c = text[k]
        if inq:
            if c == BS:
                k += 2
                continue
            if c == inq:
                inq = None
        elif c in '"\'':
            inq = c
        elif c in '{[':
            stack.append(c)
        elif c in '}]':
            if not stack:
                return None
            stack.pop()
            if not stack:
                return text[j:k + 1]
        k += 1
    return None

head = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:index.html'],
                      capture_output=True).stdout.decode('utf-8', 'replace')
work = io.open(os.path.join(ROOT, 'index.html'), encoding='utf-8', newline='').read()
work = work.replace('\r\n', '\n')

for name in ('AFPD', 'WMETA', 'WLMETA'):
    a = blob(head, name)
    b = blob(work, name)
    print('=== ' + name + ' ===')
    print('  in HEAD:', 'yes' if a else 'NO', len(a) if a else 0)
    print('  in WORK:', 'yes' if b else 'NO', len(b) if b else 0)
    if a is None or b is None:
        continue
    if a == b:
        print('  identical')
        continue
    try:
        da = json.loads(a)
        db = json.loads(b)
    except Exception as e:
        print('  not plain json, or a list; comparing shape')
        print('  HEAD:', a[:300].encode('ascii', 'replace'))
        print('  WORK:', b[:300].encode('ascii', 'replace'))
        continue
    if not isinstance(da, dict) or not isinstance(db, dict):
        print('  HEAD len %s  WORK len %s' % (len(da), len(db)))
        continue
    keys = sorted(set(da) | set(db))
    for k in keys:
        va, vb = da.get(k, '<absent>'), db.get(k, '<absent>')
        if va != vb:
            if isinstance(va, list) or isinstance(vb, list) or isinstance(va, dict) or isinstance(vb, dict):
                la = json.dumps(va, sort_keys=True)
                lb = json.dumps(vb, sort_keys=True)
                print('  %s: len %s -> %s' % (k, len(la), len(lb)))
                if la == lb:
                    print('    (same)')
                else:
                    print('    HEAD:', la[:300].encode('ascii', 'replace'))
                    print('    WORK:', lb[:300].encode('ascii', 'replace'))
            else:
                print('  %s: %r -> %r' % (k, va, vb))
