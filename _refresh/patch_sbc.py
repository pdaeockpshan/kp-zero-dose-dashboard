import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from extract_sbc import validate

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / 'index.html'
BLOCK = ROOT / '_refresh' / 'sbc_block.html'
PAYLOAD = ROOT / '_refresh' / 'out' / 'sbc.json'


def build(original):
    s = original.decode('utf-8')
    assert s.count('\r\n') == s.count('\n') == s.count('\r'), 'Input must be pure CRLF'
    data = json.loads(PAYLOAD.read_text(encoding='utf-8'))
    validate(data)
    assert data['campaigns'] and data['rows']
    cps = {c['id'] for c in data['campaigns']}
    assert len(cps) == len(data['campaigns'])
    assert all(r['cp'] in cps for r in data['rows'])
    block = BLOCK.read_text(encoding='utf-8')
    assert block.count('__SBC_DATA__') == 1
    value = json.dumps(data, ensure_ascii=True, separators=(',', ':')).replace('<', '\\u003c')
    block = block.replace('__SBC_DATA__', value)
    pane, script = block.split('\n<script>\n')
    pane = pane.strip() + '\n'
    script = '<script>\n' + script.strip() + '\n'
    pane = '<!-- SBC MODULE PANE -->\n' + pane + '<!-- END SBC MODULE PANE -->\n'
    script = '<!-- SBC MODULE SCRIPT -->\n' + script + '<!-- END SBC MODULE SCRIPT -->\n'
    pane, script = [x.replace('\n', '\r\n') for x in (pane, script)]

    def one(old, new):
        nonlocal s
        assert s.count(old) == 1, ('anchor', old[:90], s.count(old))
        s = s.replace(old, new, 1)

    if '<!-- SBC MODULE PANE -->' in s:
        for start, end, replacement in [
            ('<!-- SBC MODULE PANE -->', '<!-- END SBC MODULE PANE -->\r\n', pane),
            ('<!-- SBC MODULE SCRIPT -->', '<!-- END SBC MODULE SCRIPT -->\r\n', script),
        ]:
            a = s.index(start)
            b = s.index(end, a) + len(end)
            s = s[:a] + replacement + s[b:]
    else:
        nav = '  <div class="ngrp hs"><div class="nhd">Surveillance</div>'
        one(nav, '  <div class="ngrp" style="--tc:#5b4284"><div class="nhd">SBC</div>\r\n'
                 '   <button class="tab" data-tab="sbc"><span class="tl">Social &amp; Behavioral Change</span><span class="badge" id="bSBC">New</span></button>\r\n'
                 '  </div>\r\n' + nav)
        one("'mdep','er','cday','act'", "'mdep','er','cday','sbc','act'")
        one("cday:'sliders',zreg:'table'", "cday:'sliders',sbc:'users',zreg:'table'")
        one("cday:function(){if(window.renderCDay)window.renderCDay();},act:renderAct,",
            "cday:function(){if(window.renderCDay)window.renderCDay();},sbc:function(){if(window.renderSBC)window.renderSBC();},act:renderAct,")
        one(" document.body.classList.toggle('home',t==='home');",
            " document.body.classList.toggle('home',t==='home');\r\n document.body.classList.toggle('sbc-mode',t==='sbc');")
        one('<section class="pane" id="p-why">', pane + '<section class="pane" id="p-why">')
        one('</body>', script + '</body>')
        one('Four areas, each with its own pages and a cross-check of the data sources · numbers are for all of KP · red bubbles count districts that need attention',
            'Explore five programme areas · each source has its own reporting footprint · red bubbles count districts that need attention')
        one('<div class="hhubs">', '<div class="hhubs sbc-hubs">')
        anchor = '  <div class="hhub" role="button" tabindex="0" data-go="hsurv"'
        hub = '  <div class="hhub" role="button" tabindex="0" data-go="sbc" style="--hc:#5b4284"><span class="hht"><span class="hi" data-ic="users"></span>SBC</span><span class="hhs">Social and Behavioral Change: boycotts, access barriers, district and UC priorities, resolution status and reported vaccination outcomes</span><span class="hhv" id="hhSBC"></span><span class="hgo3">Open SBC →</span></div>\r\n'
        one(anchor, hub + anchor)
    assert s.count('id="p-sbc"') == s.count('data-tab="sbc"') == 1
    assert s.count('\r\n') == s.count('\n') == s.count('\r'), 'Output must be pure CRLF'
    assert '__SBC_DATA__' not in s
    return s.encode('utf-8'), len(data['campaigns']), len(data['rows'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    original = MASTER.read_bytes()
    candidate, campaign_count, row_count = build(original)
    print('Candidate:', len(original), '->', len(candidate), 'bytes;', campaign_count, 'campaigns;', row_count, 'records')
    print('SHA256:', hashlib.sha256(candidate).hexdigest())
    if args.apply:
        assert MASTER.read_bytes() == original, 'Master changed during build'
        backup = ROOT / '_refresh' / ('_bak_index_before_sbc_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.html')
        backup.write_bytes(original)
        temp = MASTER.with_name('index.sbc-candidate.tmp')
        assert not temp.exists(), 'Unexpected candidate file; inspect before proceeding'
        temp.write_bytes(candidate)
        assert MASTER.read_bytes() == original, 'Master changed before replace'
        os.replace(temp, MASTER)
        assert MASTER.read_bytes() == candidate
        print('Applied to local master only. Variants, publish stamp and remote are unchanged.')
    else:
        print('Dry run only. Pass --apply to update the local master.')
