# -*- coding: utf-8 -*-
"""Patch the 16-Dec-2026 control-room trigger read into const TRIG (master index.html).

Only the payload moves here; the answered / not-tracked labelling is a separate guarded
patch (_patch_trigui_1216.py), so each step can be checked and rolled back on its own.
Every trigger figure on the page is derived from TRIG.t / TRIG.asof / TRIG.day /
TRIG.scopeNote, so there is no hardcoded count to sweep.
"""
import io
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MASTER = os.path.join(REPO, 'index.html')
OUT = os.path.join(HERE, 'out', 'trig_1216.json')
SNAP = os.path.join(HERE, 'cache', 'trig_2026-12-16_0513.json')
DECODER = json.JSONDecoder()
ANCHOR = 'const TRIG = '
SCOPE = ('Portal Day 1 selection. Follow-up queries for Days 2, 3, 4 and 5 returned no UC '
         'rows; this does not establish zero triggers on those days.')
EXPECT = {'mpqa': [48, 7, 55, 55], 'icm': [321, 109, 380, 324], 'admin': [120, 45, 165, 0]}
OLD = {'mpqa': [48, 7, 55, 55], 'icm': [319, 105, 378, 293], 'admin': [122, 44, 166, 0]}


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
    got = json.loads(io.open(OUT, encoding='utf-8').read())
    snap = json.loads(io.open(SNAP, encoding='utf-8').read())
    # Rebuild in the published key order; extract_trig emits src/asof/note/t only, and the
    # page also reads day + scopeNote, so those two are added here and nowhere else.
    payload = {'src': got['src'], 'asof': got['asof'], 'day': 1, 'scopeNote': SCOPE,
               'note': got['note'], 't': got['t']}
    assert 'u' not in got, 'the published const carries no u field'
    assert payload['asof'] == snap['asof'] == '2026-12-16'
    assert payload['src'] == snap['src'] and payload['note'] == snap['note']
    assert '05:13 PKT' in payload['note'] and 'Days 2, 3, 4 and 5' in payload['note']
    assert '511 UC rows' in payload['note'] and 'no feedback column' in payload['note']
    assert 'Days 2, 3, 4 and 5 returned no UC rows' in payload['scopeNote']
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
    assert '20:48 PKT' in old['note'], 'unexpected previous TRIG note vintage'
    assert 'Days 2, 3 and 4 returned no UC rows' in old['scopeNote']
    assert set(old) == set(payload), (sorted(old), sorted(payload))
    assert {t['id']: t['tot'] for t in old['t']} == OLD
    for a, b in zip(old['t'], payload['t']):
        assert a['cols'] == b['cols'] and a['rule'] == b['rule'] and a['camp'] == b['camp']
        assert a['tot'] != b['tot'] or a['id'] == 'mpqa', 'only MPQA should be unchanged'
    # The admin table gains Shangla and nothing else: a district appearing or vanishing is a
    # register change, not a feedback change, so it is asserted rather than absorbed.
    oa, na = old['t'][2]['d'], payload['t'][2]['d']
    assert len(oa) == 25 and len(na) == 26, (len(oa), len(na))
    assert set(na) - set(oa) == {'SHANGLA'}, sorted(set(na) - set(oa))
    assert not set(oa) - set(na)
    assert na['SHANGLA'][2] == 1, na['SHANGLA']
    for tid in ('mpqa', 'icm'):
        ob, nb = old['t'][0 if tid == 'mpqa' else 1]['d'], payload['t'][0 if tid == 'mpqa' else 1]['d']
        assert set(ob) == set(nb), (tid, sorted(set(ob) ^ set(nb)))
    assert sum(len(t['d']) for t in old['t']) == 76 and sum(len(t['d']) for t in payload['t']) == 77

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
    moved = {t['id']: [t['tot'][2], t['tot'][3]] for t in payload['t']}
    was = {t['id']: [t['tot'][2], t['tot'][3]] for t in old['t']}
    print('OK const TRIG %d -> %d chars, %d districts, backup %s'
          % (end - start, len(lit), sum(len(t['d']) for t in payload['t']), os.path.basename(bak)))
    for tid in ('mpqa', 'icm', 'admin'):
        print('   %-6s flagged %d -> %d, feedback %d -> %d'
              % (tid, was[tid][0], moved[tid][0], was[tid][1], moved[tid][1]))
    print('size %d bytes (was %d)' % (os.path.getsize(MASTER), os.path.getsize(bak)))
    print('No publishing performed.')


if __name__ == '__main__':
    main()
