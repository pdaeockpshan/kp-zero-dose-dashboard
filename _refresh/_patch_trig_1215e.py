# -*- coding: utf-8 -*-
"""Patch the 15-Dec evening control-room trigger read into const TRIG (master index.html).

Only the payload moves: every trigger figure on the page is derived from TRIG.t / TRIG.asof /
TRIG.day / TRIG.scopeNote, so there is no hardcoded prose to sweep.
"""
import io
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, 'index.html')
OUT = os.path.join(HERE, 'out', 'trig.json')
SNAP = os.path.join(HERE, 'cache', 'trig_2026-12-15_2048.json')
DECODER = json.JSONDecoder()
ANCHOR = 'const TRIG = '
EXPECT = {'mpqa': [48, 7, 55, 55], 'icm': [319, 105, 378, 293], 'admin': [122, 44, 166, 0]}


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
    payload = json.loads(io.open(OUT, encoding='utf-8').read())
    snap = json.loads(io.open(SNAP, encoding='utf-8').read())
    assert payload['asof'] == snap['asof'] == '2026-12-15'
    assert payload['day'] == 1 and payload['src'] == snap['src']
    assert payload['note'] == snap['note']
    assert '20:48 PKT' in payload['note'] and 'Days 2, 3 and 4' in payload['note']
    assert 'Days 2, 3 and 4 returned no UC rows' in payload['scopeNote']
    assert [t['id'] for t in payload['t']] == ['mpqa', 'icm', 'admin']
    for table in payload['t']:
        assert table['camp'] == 'NID Dec-26', table['camp']
        assert table['tot'] == EXPECT[table['id']], (table['id'], table['tot'])
        summed = [sum(v[i] for v in table['d'].values()) for i in range(4)]
        assert summed == table['tot'], (table['id'], summed)
        for values in table['d'].values():
            a, b, distinct, feedback = values
            assert feedback <= distinct and distinct <= a + b and max(a, b) <= distinct

    lit = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    assert json.loads(lit) == payload

    text = read_crlf(MASTER)
    before = len(text)
    assert text.count(ANCHOR) == 1, 'const TRIG anchor count != 1'
    start = text.index(ANCHOR) + len(ANCHOR)
    while text[start].isspace():
        start += 1
    old, end = DECODER.raw_decode(text, start)
    assert text[end:end + 1] == ';', 'const TRIG is not terminated by ;'
    assert old['asof'] == '2026-12-15' and old['day'] == 1
    assert '12:41 PKT' in old['note'], 'unexpected previous TRIG note vintage'
    assert set(old) == set(payload), (sorted(old), sorted(payload))
    assert [t['id'] for t in old['t']] == [t['id'] for t in payload['t']]
    for a, b in zip(old['t'], payload['t']):
        assert a['cols'] == b['cols'] and a['rule'] == b['rule'] and a['camp'] == b['camp']
        assert a['tot'] != b['tot'] or a['id'] == 'mpqa', 'only MPQA should be unchanged'
    assert {t['id']: t['tot'] for t in old['t']} == {
        'mpqa': [48, 7, 55, 55], 'icm': [295, 87, 346, 221], 'admin': [234, 27, 261, 0]}

    stamp = time.strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(HERE, '_bak_index.html_before_trig_%s.html' % stamp)
    shutil.copyfile(MASTER, bak)

    new = text[:start] + lit + text[end:]
    assert len(new) == before - (end - start) + len(lit)
    assert new.count(ANCHOR) == 1
    write_crlf(MASTER, new)

    check = read_crlf(MASTER)
    assert check == new and os.path.getsize(MASTER) == os.path.getsize(bak) - (end - start) + len(lit)
    s2 = check.index(ANCHOR) + len(ANCHOR)
    while check[s2].isspace():
        s2 += 1
    got, e2 = DECODER.raw_decode(check, s2)
    assert got == payload and check[e2:e2 + 1] == ';'
    print('OK const TRIG %d -> %d chars, %d districts (mpqa %d, icm %d, admin %d), backup %s'
          % (end - start, len(lit), sum(len(t['d']) for t in payload['t']),
             len(payload['t'][0]['d']), len(payload['t'][1]['d']), len(payload['t'][2]['d']),
             os.path.basename(bak)))
    print('size %d bytes (was %d)' % (os.path.getsize(MASTER), os.path.getsize(bak)))
    print('No publishing performed.')


if __name__ == '__main__':
    main()
