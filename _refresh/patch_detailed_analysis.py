# -*- coding: utf-8 -*-
"""Install the Detailed-analysis tab (pdax) into the dashboard variants.

Five anchored insertions, every one asserted unique before it is applied, nothing written until
all variants pass.  Run with --gate first; --apply writes; --unapply reverses the same five steps.

  A  nav button after the district-monitor-brief button
  B  pane + <style id="pdaxCss"> before the OVERVIEW: EXPORT DATA pane
  C  tab dispatch entry (pdax -> window._daRender)
  D  TABICO icon key
  E  <script id="pdax-app"> at end of body

E goes last rather than beside PDIS:END because five script blocks parse after that point and the
engine borrows their helpers; end of body is the only position where "everything the page already
defined" provably means everything.
"""
import argparse
import hashlib
import io
import os
import re
import subprocess
import sys

import dashpatch
import srcutil

MARK_PANE = ('<!-- PDAXPANE:START -->', '<!-- PDAXPANE:END -->')
MARK_JS = ('<!-- PDAXJS:START -->', '<!-- PDAXJS:END -->')

NAVL = ('   <button class="tab" data-tab="pdax" id="bPDX"><span class="tl">Detailed analysis</span>'
        '<span class="badge">division \u00b7 district \u00b7 custom</span></button>')
DISPATCH = 'pdax:function(){if(window._daRender)window._daRender();},'
TABICO = "pdax:'search',"
PDIS_CALL = 'pdis:function(){if(window.pdRender)window.pdRender();},'
PANE_ANCHOR = '<!-- ================= OVERVIEW: EXPORT DATA ================= -->'
BODY_ANCHOR = '</body></html>'

PROBES = ('data-tab="pdax" id="bPDX"', DISPATCH, TABICO, MARK_PANE[0], MARK_JS[0])


def crlf(s):
    return s.replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\r\n')


def read_asset(rel):
    with io.open(srcutil.outp(rel), 'r', encoding='utf-8', newline='') as f:
        return crlf(f.read().rstrip('\r\n'))


def one(v, needle, want=1):
    got = v.text.count(needle)
    v.require(got == want, 'anchor %r found %d times (want %d)' % (needle[:48], got, want))


def patch(v, pane, js):
    if 'data-tab="pdax" id="bPDX"' in v.text:
        v.changes.append('nav button already there')
    else:
        one(v, 'id="bPD"')
        i = v.text.index('id="bPD"')
        e = v.text.index('\r\n', i)
        v.text = v.text[:e] + '\r\n' + NAVL + v.text[e:]
        v.changes.append('nav button +')

    if MARK_PANE[0] in v.text:
        v.changes.append('pane chunk already there')
    else:
        one(v, PANE_ANCHOR)
        blk = MARK_PANE[0] + '\r\n' + pane + '\r\n' + MARK_PANE[1]
        v.text = v.text.replace(PANE_ANCHOR, blk + '\r\n\r\n' + PANE_ANCHOR, 1)
        v.changes.append('pane chunk +%d chars' % len(blk))

    if DISPATCH in v.text:
        v.changes.append('dispatch entry already there')
    else:
        one(v, PDIS_CALL)
        v.text = v.text.replace(PDIS_CALL, PDIS_CALL + DISPATCH, 1)
        v.changes.append('dispatch entry +')

    if TABICO in v.text:
        v.changes.append('TABICO entry already there')
    else:
        one(v, 'Object.assign(TABICO,{hrat:')
        v.text = v.text.replace('Object.assign(TABICO,{hrat:',
                                'Object.assign(TABICO,{' + TABICO + 'hrat:', 1)
        v.changes.append('TABICO entry +')

    if MARK_JS[0] in v.text:
        v.changes.append('engine already there')
    else:
        one(v, BODY_ANCHOR)
        blk = MARK_JS[0] + '\r\n<script id="pdax-app">\r\n' + js + '\r\n</script>\r\n' + MARK_JS[1]
        v.text = v.text.replace(BODY_ANCHOR, blk + '\r\n' + BODY_ANCHOR, 1)
        v.changes.append('engine +%d chars' % len(blk))


def cut_block(v, start, stop):
    if start not in v.text:
        return False
    i = v.text.index(start)
    one(v, start)
    one(v, stop)
    j = v.text.index(stop, i) + len(stop)
    while v.text[j:j + 2] == '\r\n':
        j += 2
    v.text = v.text[:i] + v.text[j:]
    v.changes.append('cut %s' % start)
    return True


def unpatch(v):
    cut_block(v, MARK_JS[0], MARK_JS[1])
    cut_block(v, MARK_PANE[0], MARK_PANE[1])
    if 'data-tab="pdax" id="bPDX"' in v.text:
        i = v.text.index('data-tab="pdax" id="bPDX"')
        v.text = v.text[:v.text.rindex('\r\n', 0, i)] + v.text[v.text.index('\r\n', i):]
        v.changes.append('nav button -')
    for needle, label in ((DISPATCH, 'dispatch'), (TABICO, 'TABICO')):
        if needle in v.text:
            v.text = v.text.replace(needle, '', 1)
            v.changes.append('%s -' % label)


def gate(rel, text):
    """Pull the inserted engine back out of the patched file and syntax-check it."""
    tag = '<script id="pdax-app">'
    if tag not in text:
        print('  %s: no engine to gate' % rel)
        return
    i = text.index(tag) + len(tag) + 2
    j = text.index('\r\n</script>', i)
    tmp = srcutil.outp('_pdax_gate.js')
    with io.open(tmp, 'wb') as f:
        f.write(text[i:j].encode('utf-8'))
    node = os.environ.get('QODER_NODE')
    if not node:
        print('  %s: extracted %d chars to _pdax_gate.js (QODER_NODE unset, not checked)' % (rel, j - i))
        return
    r = subprocess.call([node, '--check', tmp],
                        env=dict(os.environ, ELECTRON_RUN_AS_NODE='1'))
    print('  %s: node --check %s (%d chars)' % (rel, 'PASS' if r == 0 else 'FAIL', j - i))
    if r:
        raise SystemExit('engine does not parse')


def check_assets(pane, js):
    for needle in ('id="p-pdax"', 'id="daSheet"', 'id="daSel"', 'id="daDiv"', 'id="daDist"',
                   'id="daPrint"', 'id="daBook"', 'id="daDeckBtn"', 'id="daStatus"',
                   'body.daprint', '@page{size:A4'):
        if needle not in pane:
            raise SystemExit('pane asset missing %s' % needle)
    for needle in ('WIN._daRender=', 'WIN._daFacts=', 'WIN.daBook=', 'WIN.daDeck=', 'WIN._daBoot='):
        if needle not in js:
            raise SystemExit('engine asset missing seam %s' % needle)
    if re.search(r'</script', js, re.I) or re.search(r'</script', pane, re.I):
        raise SystemExit('an asset contains a closing script tag')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--unapply', action='store_true')
    ap.add_argument('--gate', action='store_true')
    a = ap.parse_args()

    pane = read_asset('da_pane.html')
    js = read_asset('_da_block.js')
    if a.unapply:
        check_assets(pane, js)
    else:
        check_assets(pane, js)

    cfg, vs = dashpatch.load_variants()
    for v in vs:
        (unpatch(v) if a.unapply else patch(v, pane, js))
        print('%-42s %s %+d B' % (v.rel, 'reverse' if a.unapply else 'stage', v.delta()))
        for c in v.changes:
            print('      - ' + c)
        if a.gate and not a.unapply:
            gate(v.rel, v.text)

    for v in vs:
        dashpatch.assert_crlf(v)
        lone = v.text.count('\n') - v.text.count('\r\n')
        v.require(lone == 0, '%d lone LF' % lone)
    dashpatch.check_identical(cfg, vs)

    if not (a.apply or a.unapply):
        print('\nDRY RUN: all asserts passed, nothing written')
        return
    before = {v.rel: hashlib.md5(io.open(v.path, 'rb').read()).hexdigest()[:8] for v in vs}
    dashpatch.write_variants(vs)
    for v in vs:
        raw = io.open(v.path, 'rb').read().decode('utf-8')
        if raw != v.text:
            raise SystemExit('%s: bytes on disk do not match the staged text' % v.rel)
        want = 0 if a.unapply else 1
        for pat in PROBES:
            n = raw.count(pat)
            if n != want:
                raise SystemExit('%s: %r appears %d times on disk after write (want %d)'
                                 % (v.rel, pat[:40], n, want))
    print('written: %s' % ', '.join('%s %s->%s' % (v.rel, before[v.rel][:8], v.md5()[:8])
                                   for v in vs if v.md5() != before[v.rel]))


if __name__ == '__main__':
    sys.exit(main())
