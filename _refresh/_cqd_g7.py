# -*- coding: utf-8 -*-
"""Stage G7: the NID Dec-26 readiness surfaces still call a closed round "live".

The JS hints (nepdHint, decHint) already branch on the start date and read "which has already
run", but the static card headings, the campaigns hub chip, the all-rounds bar button, the
campaign-indicator source option, the readiness map caption and two SITREP deck subtitles
hard-code "live". Each replacement states the same fact without lengthening the string enough
to re-wrap a deck line.
"""
import _cqd_lib as L

DASH = '\u2014'
ARROW = '\u2192'


def patch(s):
    s = L.one(s, '>Pre-campaign readiness (live)</button>',
              '>Pre-campaign readiness (as filed)</button>', 'hub chip')
    s = L.one(s, 'This page carries the live <b>NID Dec-26</b> round as districts file it:',
              'This page carries the <b>NID Dec-26</b> round as districts filed it before the campaign ran:', 'cpre hub head')
    s = L.one(s, 'the live campaign-day coverage districts file to EOC Reports',
              'the campaign-day coverage districts filed to EOC Reports', 'cpre hub coverage')
    s = L.one(s, 'readiness &mdash; live NEAP grid', 'readiness &mdash; NEAP grid as filed', 'NEPD card head')
    s = L.one(s, 'calendar vs the live NEAP grid', 'calendar vs the NEAP grid as filed', 'DACT card head')
    s = L.one(s, 'each readiness column ' + DASH + ' live NID Dec-26 grid',
              'each readiness column ' + DASH + ' final NID Dec-26 grid', 'DECCHART card head')
    s = L.one(s, 'Readiness by district ' + DASH + ' live NID Dec-26 grid',
              'Readiness by district ' + DASH + ' final NID Dec-26 grid', 'DECMAP card head')
    s = L.one(s, 'title="Open the live NID Dec-26 pre-campaign tab">' + 'Live NID Dec-26 ' + ARROW,
              'title="Open the NID Dec-26 pre-campaign grid as filed">' + 'NID Dec-26 as filed ' + ARROW, 'PRA live button')
    s = L.one(s, 'pre-campaign activities (live round)',
              'pre-campaign activities (round ran 12\u201318 Dec)', 'CIN source option')
    s = L.one(s, 'own update on the live NID Dec-26 grid:',
              'own update on the final NID Dec-26 grid:', 'Dec map caption')
    s = L.one(s, "'Live NID Dec-26 grid as at '", "'Final NID Dec-26 grid as at '", 'SITREP slide 1 kicker')
    s = L.one(s, 'chips are the live NEAP count out of', 'chips are the as-filed NEAP count out of', 'SITREP calendar slide')
    s = L.one(s, '// ---------- NID Dec-26 scope: scheduled round, micro-plan still awaited ----------',
              '// ---------- NID Dec-26 scope: the concluded 12\u201318 Dec round, plan as filed ----------', 'scope comment')
    return s


if __name__ == '__main__':
    L.run('g7', patch)
