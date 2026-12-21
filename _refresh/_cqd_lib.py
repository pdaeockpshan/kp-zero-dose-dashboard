# -*- coding: utf-8 -*-
"""Shared guards for the 21-Dec-2026 concluded-round patch chain (_cqd_*).

Each stage reads the master index.html, resolves its anchors and refuses to write unless every
anchor is found the expected number of times and still carries the figures it names.
Run a stage with --apply to write; without it the stage only reports.
"""
import json
import os
import sys

REPO = 'C:/Users/HD/Documents/kp-zero-dose-dashboard'
INDEX = REPO + '/index.html'
SCRATCH = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(SCRATCH, '_cap')
sys.path.insert(0, REPO + '/_refresh')
import dashpatch  # noqa: E402

CRLF = '\r\n'
DASH = '\u2013'
MD = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)  # noqa: E731


def read():
    raw = open(INDEX, 'rb').read().decode('utf-8')
    pure_crlf(raw)
    return raw


def pure_crlf(text):
    assert CRLF in text
    rest = text.replace(CRLF, '')
    assert '\r' not in rest and '\n' not in rest, 'not pure CRLF'


def span_of(s, a, b, must, label, cnt=1):
    assert s.count(a) == cnt, '%s: start marker found %d times, expected %d' % (label, s.count(a), cnt)
    if b is None:
        return a
    i = s.index(a)
    j = s.index(b, i)
    out = s[i:j + len(b)]
    assert out.count(a) == 1 and out.count(b) == 1, '%s: the span is not the sentence it names' % label
    for m in must:
        assert m in out, '%s: the installed span no longer carries %r' % (label, m)
    return out


def one(s, old, new, label, cnt=1):
    n = s.count(old)
    assert n == cnt, '%s: anchor found %d times, expected %d' % (label, n, cnt)
    if new:
        assert new not in s, label + ': the replacement already exists'
    return s.replace(old, new)


def put(s, name, payload):
    i, e = dashpatch.payload_span(s, name)
    text = MD(payload)
    assert '\n' not in text and '\r' not in text
    return s[:i] + text + s[e:]


def get(s, name):
    return json.loads(dashpatch.get_payload(s, name))


def run(stage, fn):
    do = '--apply' in sys.argv
    raw = read()
    out = fn(raw)
    pure_crlf(out)
    print('[%s] bytes %d -> %d (%+d)' % (stage, len(raw), len(out), len(out) - len(raw)))
    if not do:
        print('[%s] dry run, nothing written' % stage)
        return
    bak = os.path.join(REPO, '_refresh', '_bak_index_before_cqd_%s_1221.html' % stage)
    if not os.path.exists(bak):
        open(bak, 'wb').write(raw.encode('utf-8'))
        print('[%s] backup %s' % (stage, os.path.basename(bak)))
    open(INDEX, 'wb').write(out.encode('utf-8'))
    print('[%s] APPLIED' % stage)
