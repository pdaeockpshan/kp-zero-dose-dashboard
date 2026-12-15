"""Patch the UC administrative register module (pane + script + home hub) into index.html.

Usage: python _refresh/patch_ucreg.py [--apply]
Dry run by default: it prints the candidate size and hash, and only writes with --apply.

The block file (_refresh/ucreg_block.html) is authored with LF and holds one `__UCREG_DATA__`
placeholder; the payload (_refresh/out/ucreg.json, built by extract_ucreg.py) is injected as an
inline literal so the page needs no network fetch. Every edit is an exact single-occurrence
anchor, so a drifted master aborts the build instead of half-patching the file. The master is
pure CRLF, so both halves of the block are converted before they go in.
"""
import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from extract_ucreg import validate, FIELDS

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / 'index.html'
BLOCK = ROOT / '_refresh' / 'ucreg_block.html'
PAYLOAD = ROOT / '_refresh' / 'out' / 'ucreg.json'

NAV_ANCHOR = '  <div class="ngrp hs"><div class="nhd">Surveillance</div>'
HUB_ANCHOR = '  <div class="hhub" role="button" tabindex="0" data-go="hsurv"'
PANE_ANCHOR = '<section class="pane" id="p-why">'
PROSE_OLD = ('Explore five programme areas · each source has its own reporting footprint '
             '· red bubbles count districts that need attention')
PROSE_NEW = ('Explore six programme areas · each register keeps its own reporting footprint '
             '· red bubbles count districts that need attention')


def build(original):
    s = original.decode('utf-8')
    assert s.count('\r\n') == s.count('\n') == s.count('\r'), 'Input must be pure CRLF'
    data = json.loads(PAYLOAD.read_text(encoding='utf-8'))
    validate(data)
    assert data['k'] == FIELDS and data['n'] == len(data['r'])
    assert len({row[0] for row in data['r']}) == data['n'], 'UC codes must be unique'
    assert data['audit'].get('invalid.code') == 0, 'intake reported unusable UC codes'
    block = BLOCK.read_text(encoding='utf-8')
    assert block.count('__UCREG_DATA__') == 1
    value = json.dumps(data, ensure_ascii=True, separators=(',', ':')).replace('<', '\\u003c')
    block = block.replace('__UCREG_DATA__', value)
    pane, script = block.split('\n<script>\n')
    pane = pane.strip() + '\n'
    script = '<script>\n' + script.strip() + '\n'
    # markers stay LF here: the next line converts the whole block, and a literal CRLF written
    # before it would become CR + CRLF and break the pure-CRLF assert below
    pane = '<!-- UCREG MODULE PANE -->\n' + pane + '<!-- END UCREG MODULE PANE -->\n'
    script = ('<!-- UCREG MODULE SCRIPT -->\n' + script
              + '<!-- END UCREG MODULE SCRIPT -->\n')
    pane, script = [x.replace('\n', '\r\n') for x in (pane, script)]

    def one(old, new):
        nonlocal s
        assert s.count(old) == 1, ('anchor', old[:90], s.count(old))
        s = s.replace(old, new, 1)

    if 'window.SBC=SBC;' not in s:
        # the SBC payload is const inside that module's IIFE, so a bare-name join from here would
        # throw; the module already publishes renderSBC on window, so the rows go out the same way
        one('window.renderSBC=renderSBC;', 'window.renderSBC=renderSBC;\r\nwindow.SBC=SBC;')

    if '<!-- UCREG MODULE PANE -->' in s:
        for start, end, replacement in [
            ('<!-- UCREG MODULE PANE -->', '<!-- END UCREG MODULE PANE -->\r\n', pane),
            ('<!-- UCREG MODULE SCRIPT -->', '<!-- END UCREG MODULE SCRIPT -->\r\n', script),
        ]:
            assert s.count(start) == 1, ('marker', start)
            a = s.index(start)
            b = s.index(end, a) + len(end)
            s = s[:a] + replacement + s[b:]
    else:
        nav = ('  <div class="ngrp" style="--tc:#2b4a6f"><div class="nhd">Register</div>\r\n'
               '   <button class="tab" data-tab="ucreg"><span class="tl">UC administrative '
               'register</span><span class="badge" id="bUCREG">New</span></button>\r\n'
               '  </div>\r\n')
        one(NAV_ANCHOR, nav + NAV_ANCHOR)
        one("'mdep','er','cday','sbc','act'", "'mdep','er','cday','sbc','ucreg','act'")
        one("cday:'sliders',sbc:'users',zreg:'table'",
            "cday:'sliders',sbc:'users',ucreg:'table',zreg:'table'")
        one("sbc:function(){if(window.renderSBC)window.renderSBC();},act:renderAct,",
            "sbc:function(){if(window.renderSBC)window.renderSBC();},"
            "ucreg:function(){if(window.renderUCREG)window.renderUCREG();},act:renderAct,")
        one(" document.body.classList.toggle('sbc-mode',t==='sbc');",
            " document.body.classList.toggle('sbc-mode',t==='sbc');\r\n"
            " document.body.classList.toggle('ucreg-mode',t==='ucreg');")
        one(PANE_ANCHOR, pane + PANE_ANCHOR)
        one('</body>', script + '</body>')
        one(PROSE_OLD, PROSE_NEW)
        one('<div class="hhubs sbc-hubs">', '<div class="hhubs ur-hubs">')
        hub = ('  <div class="hhub" role="button" tabindex="0" data-go="ucreg" '
               'style="--hc:#2b4a6f"><span class="hht"><span class="hi" data-ic="table"></span>'
               'Register</span><span class="hhs">UC administrative register: divisions, districts '
               'and tehsils, tier and risk classification, COMNet, camp, corridor and border '
               'presence, and which UCs each reporting section actually covers</span>'
               '<span class="hhv" id="hhUCREG"></span><span class="hgo3">Open Register →</span>'
               '</div>\r\n')
        one(HUB_ANCHOR, hub + HUB_ANCHOR)

    assert s.count('\r\n') == s.count('\n') == s.count('\r'), 'Output must be pure CRLF'
    assert '__UCREG_DATA__' not in s
    assert s.count('id="p-ucreg"') == 1
    assert s.count('data-tab="ucreg"') == s.count('data-go="ucreg"') == 1
    assert s.count('const UCREG=') == 1
    assert s.count('window.renderUCREG=renderUCREG') == 1
    assert s.count('window.SBC=SBC;') == 1, 'the SBC payload must stay visible to the register join'
    return s.encode('utf-8'), data['n'], data['asof']


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    original = MASTER.read_bytes()
    candidate, uc_count, asof = build(original)
    print('Candidate:', len(original), '->', len(candidate), 'bytes;', uc_count, 'UCs; as of', asof)
    print('SHA256:', hashlib.sha256(candidate).hexdigest())
    if args.apply:
        assert MASTER.read_bytes() == original, 'Master changed during build'
        backup = ROOT / '_refresh' / ('_bak_index_before_ucreg_'
                                      + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.html')
        backup.write_bytes(original)
        temp = MASTER.with_name('index.ucreg-candidate.tmp')
        assert not temp.exists(), 'Unexpected candidate file; inspect before proceeding'
        temp.write_bytes(candidate)
        assert MASTER.read_bytes() == original, 'Master changed before replace'
        os.replace(temp, MASTER)
        assert MASTER.read_bytes() == candidate
        print('Applied to local master only. Variants, publish stamp and remote are unchanged.')
    else:
        print('Dry run only. Pass --apply to update the local master.')
