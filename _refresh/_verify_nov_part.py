"""Post-patch verification for the Nov-2026 in-progress slice (read-only)."""
import io
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

ROOT = srcutil.load_sources()['repo']
VS = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']


def payload(text, name):
    return dashpatch.get_payload(text, name)


def main():
    ok = True
    texts = {}
    for rel in VS:
        p = os.path.join(ROOT, rel.replace('/', os.sep))
        t = srcutil.read_text(p)
        texts[rel] = t
        n, crlf = t.count('\n'), t.count('\r\n')
        print('%-40s LF %d CRLF %d %s' % (rel, n, crlf, 'OK' if n == crlf else 'MIXED!'))
        ok = ok and n == crlf

    import hashlib
    md = {r: hashlib.md5(texts[r].encode('utf-8')).hexdigest() for r in VS[:3]}
    print('public group md5:', set(md.values()), 'OK' if len(set(md.values())) == 1 else 'DIVERGED!')
    ok = ok and len(set(md.values())) == 1

    t = texts['index.html']
    epim = json.loads(payload(t, 'EPIM').replace('<!\\/', '</'))
    emeta = json.loads(payload(t, 'EMETA').replace('<!\\/', '</'))
    print('EPIM rows:', len(epim), '| months:', len({r['mo'] for r in epim}))
    nov = [r for r in epim if r['mo'] == '2026-11']
    print('EPIM Nov rows:', [(r['ed'], r['bcg'], r['p1']) for r in nov])
    ok = ok and len(epim) == 1704 and len(nov) == 2
    ok = ok and [r['ed'] for r in nov] == ['Abbottabad', 'Orakzai']
    ok = ok and all(set(r) == set(epim[0]) for r in nov), 'row key mismatch'

    print('EMETA months:', len(emeta['months']), '| from/to:', emeta['from'], emeta['to'])
    last = emeta['months'][-1]
    print('EMETA last entry:', last)
    ok = ok and len(emeta['months']) == 47 and last['mo'] == '2026-11'
    ok = ok and last.get('prog') is True and last.get('pt') is True
    ok = ok and last.get('rep') == 2 and last.get('nd') == 37
    ok = ok and 'partial' not in emeta and 'partial_pct' not in emeta
    ok = ok and emeta['last_full'] == 'Oct 2026'
    print('EMETA src:', emeta['src'])

    # EPI / EPIYTD / EPIUC must be byte-identical to HEAD
    for name in ('EPI', 'EPIYTD', 'EPIUC'):
        cur = payload(t, name)
        head = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:index.html'],
                              capture_output=True)
        head_html = head.stdout.decode('utf-8')
        old = payload(head_html, name)
        same = cur == old
        print('%-8s %s  chars %d' % (name, 'UNCHANGED' if same else 'CHANGED!', len(cur)))
        ok = ok and same

    # November must not appear in EPIYTD or EPIUC
    ytd = payload(t, 'EPIYTD')
    uc = payload(t, 'EPIUC')
    print('EPIYTD has 2026-11:', '"2026-11"' in ytd)
    print('EPIUC  has 2026-11:', '"2026-11"' in uc)
    ok = ok and '"2026-11"' not in ytd and '"2026-11"' not in uc

    # prog helpers + banner count
    for needle in ("const isProg=", "const progInfo=", 'class="emprog"'):
        print('%-18s x%d' % (needle, t.count(needle)))
    ok = ok and t.count('class="emprog"') == 3

    print('RESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
