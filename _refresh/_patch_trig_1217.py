# -*- coding: utf-8 -*-
"""Patch the 17-Dec-2026 control-room trigger read into const TRIG (master index.html).

Only the payload moves here; the answered / not-tracked labelling landed with the 16-Dec round
(_patch_trigui_1216.py), so this step changes counts, the read note, the day-coverage scope note
and the asof date. Every trigger figure on the page is derived from TRIG.t / TRIG.asof / TRIG.day
/ TRIG.scopeNote, so there is no hardcoded count to sweep.
"""
import io
import json
import os
import shutil
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, 'index.html')
GOT = os.path.join(HERE, 'out', 'trig_1217.json')
SNAP = os.path.join(HERE, 'cache', 'trig_2026-12-17_0753.json')
DECODER = json.JSONDecoder()
ANCHOR = 'const TRIG = '
SCOPE = ('Portal Day 1 selection. Follow-up queries for Days 2, 3, 4, 5, 6 and 7 returned no UC '
         'rows; this does not establish zero triggers on those days.')
EXPECT = {'mpqa': [48, 7, 55, 55], 'icm': [322, 107, 374, 355], 'admin': [60, 50, 110, 0]}
OLD = {'mpqa': [48, 7, 55, 55], 'icm': [321, 109, 380, 324], 'admin': [120, 45, 165, 0]}
DISTRICTS = {'mpqa': 17, 'icm': 34, 'admin': 26}


def read_crlf(path):
    with io.open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    crlf = text.count('\r\n')
    if text.count('\r') != crlf or text.count('\n') != crlf:
        raise SystemExit('ERR %s is not uniformly CRLF' % path)
    return text.replace('\r\n', '\n')


def write_crlf(path, text):
    if '\r' in text:
        raise SystemExit('ERR stray CR in %s' % path)
    blob = text.replace('\n', '\r\n')
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(blob)
    return blob


def main():
    got = json.loads(io.open(GOT, encoding='utf-8').read())
    snap = json.loads(io.open(SNAP, encoding='utf-8').read())
    # Rebuild in the published key order; extract_trig emits src/asof/note/t only, and the page
    # also reads day + scopeNote, so those two are added here and nowhere else.
    payload = {'src': got['src'], 'asof': got['asof'], 'day': 1, 'scopeNote': SCOPE,
               'note': got['note'], 't': got['t']}
    assert 'u' not in got, 'the published const carries no u field'
    assert payload['asof'] == snap['asof'] == '2026-12-17'
    assert payload['src'] == snap['src'] and payload['note'] == snap['note']
    assert '07:53 PKT' in payload['note'] and 'Days 2, 3, 4, 5, 6 and 7' in payload['note']
    assert '481 UC rows' in payload['note'] and 'no feedback column' in payload['note']
    assert '167 missed and 563 poorly' in payload['note']
    assert 'Days 2, 3, 4, 5, 6 and 7 returned no UC rows' in payload['scopeNote']
    assert [t['id'] for t in payload['t']] == ['mpqa', 'icm', 'admin']
    for table in payload['t']:
        tid = table['id']
        assert table['camp'] == 'NID Dec-26', table['camp']
        assert table['tot'] == EXPECT[tid], (tid, table['tot'])
        assert len(table['d']) == DISTRICTS[tid], (tid, len(table['d']))
        summed = [sum(v[i] for v in table['d'].values()) for i in range(4)]
        assert summed == table['tot'], (tid, summed)
        for values in table['d'].values():
            a, b, distinct, feedback = values
            assert feedback <= distinct and distinct <= a + b and max(a, b) <= distinct

    text = read_crlf(MASTER)
    before = len(text)
    assert text.count(ANCHOR) == 1, 'const TRIG anchor count != 1'
    start = text.index(ANCHOR) + len(ANCHOR)
    while text[start].isspace():
        start += 1
    old, end = DECODER.raw_decode(text, start)
    assert text[end:end + 1] == ';', 'const TRIG is not terminated by ;'
    assert old['asof'] == '2026-12-16' and old['day'] == 1
    assert '05:13 PKT' in old['note'], 'unexpected previous TRIG note vintage'
    assert 'Days 2, 3, 4 and 5 returned no UC rows' in old['scopeNote']
    assert set(old) == set(payload), (sorted(old), sorted(payload))
    assert {t['id']: t['tot'] for t in old['t']} == OLD
    for a, b in zip(old['t'], payload['t']):
        assert a['cols'] == b['cols'] and a['rule'] == b['rule'] and a['camp'] == b['camp']
        # The district register is unchanged this round: every table keeps the same districts, so
        # a gain or loss here would mean the portal added or dropped an area, not new feedback.
        assert set(a['d']) == set(b['d']), (a['id'], sorted(set(a['d']) ^ set(b['d'])))
    assert old['t'][0]['tot'] == payload['t'][0]['tot'], 'MPQA must be identical, not refreshed'
    assert old['t'][1]['tot'] != payload['t'][1]['tot'] and old['t'][2]['tot'] != payload['t'][2]['tot']

    lit = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    assert json.loads(lit) == payload

    stamp = time.strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(HERE, '_bak_index.html_before_trig_%s.html' % stamp)
    shutil.copyfile(MASTER, bak)

    new = text[:start] + lit + text[end:]
    assert len(new) == before - (end - start) + len(lit)
    assert new.count(ANCHOR) == 1
    write_crlf(MASTER, new)

    check = read_crlf(MASTER)
    assert check == new
    assert os.path.getsize(MASTER) == os.path.getsize(bak) - (end - start) + len(lit)
    s2 = check.index(ANCHOR) + len(ANCHOR)
    while check[s2].isspace():
        s2 += 1
    re_read, e2 = DECODER.raw_decode(check, s2)
    assert re_read == payload and check[e2:e2 + 1] == ';'
    print('OK const TRIG %d -> %d chars, %d districts, backup %s'
          % (end - start, len(lit), sum(len(t['d']) for t in payload['t']), os.path.basename(bak)))
    for tid in ('mpqa', 'icm', 'admin'):
        was, now = OLD[tid], EXPECT[tid]
        print('   %-6s flagged %d -> %d, feedback %d -> %d, split %d/%d -> %d/%d'
              % (tid, was[2], now[2], was[3], now[3], was[0], was[1], now[0], now[1]))
    print('size %d bytes (was %d)' % (os.path.getsize(MASTER), os.path.getsize(bak)))
    print('No publishing performed.')


if __name__ == '__main__':
    main()
