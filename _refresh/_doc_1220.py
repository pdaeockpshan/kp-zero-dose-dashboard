# -*- coding: utf-8 -*-
"""Record the 20-Dec-2026 round in _refresh/sources.json and _refresh/SOURCES.md.

What the round installed, all of it already in the master before this script runs:
const TRIG and const CTRAN re-based by _trigctran_1220.py, const NDZD re-based by _ndzd_1220.py, the TRIG note
corrected by _note_1220.py and the NDZD/ADV read stamp re-ordered by _rdstamp_1220.py.

Why the wording is assembled here instead of typed: every figure below is re-derived from the raw browser
capture, from out/*.json against the block HEAD still carries, and from the consts on disk.  A prose figure
nobody recomputed is a figure nobody checked, and SOURCES.md is what a later round reads as the source of
record.  The script aborts rather than document a claim it cannot reproduce.

Usage:  python _doc_1220.py            dry run: prints the entries and the SOURCES.md section
        python _doc_1220.py --apply    backs both files up, then writes them
"""
import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from datetime import date, datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _note_1220 as NOTE_FIX  # noqa: E402  reused so the two patched sentences are not retyped here
REPO = os.path.dirname(HERE)
SRCJ = os.path.join(HERE, 'sources.json')
SRCM = os.path.join(HERE, 'SOURCES.md')
HTML = os.path.join(REPO, 'index.html')
CAP = r'C:\Users\HD\Documents\Qoder\2026-10-11\b19012ac\_cap\trig_live_1220.tsv'
NEW_TRIG = os.path.join(HERE, 'out', 'trig_1220.json')
OLD_CT = os.path.join(HERE, 'out', 'ctran_1218h.json')
NEW_CT = os.path.join(HERE, 'out', 'ctran_1220.json')
TRIG_ANCHOR = 'const TRIG = '
CT_ANCHOR = 'const CTRAN='
TIDS = ('mpqa', 'icm', 'admin', 'mcov', 'stillna', 'stillref')
TN = {'mpqa': 'MPQA', 'icm': 'ICM', 'admin': 'admin coverage', 'mcov': 'missed children covered',
      'stillna': 'still NA', 'stillref': 'still refusing'}


def fmt(x):
    return '{:,}'.format(x)


def lf(path):
    return io.open(path, encoding='utf-8', newline='').read().replace('\r\n', '\n')


def crlf(path, text):
    assert '\r' not in text
    io.open(path, 'w', encoding='utf-8', newline='').write(text.replace('\n', '\r\n'))


def load_json(path):
    return json.loads(lf(path))


def git_head():
    return subprocess.run(['git', '-C', REPO, 'show', 'HEAD:index.html'], capture_output=True,
                          check=True).stdout.decode('utf-8').replace('\r\n', '\n')


def dig(text, name):
    m = re.search(r'const %s\s*=\s*' % name, text)
    assert m, 'const %s is gone from the master' % name
    return json.JSONDecoder().raw_decode(text[m.end():])[0]


def ctran_block(text):
    i = text.index(CT_ANCHOR)
    e = text.index('\n};\n', text.index('{', i))
    return text[i:e + 3]


def spots_of(blk):
    k = blk.index('spots:')
    return [ast.literal_eval(l.strip().rstrip(',')) for l in blk[k:].split('\n') if l.strip().startswith("['")]


def field(b, key):
    """Read a single-quoted string field out of the CTRAN block without a regex (the fix text is 500 chars)."""
    q = b.index("'", b.index(key) + 4)
    i, out = q + 1, []
    while True:
        c = b[i]
        if c == chr(92):
            out.append(b[i:i + 2])
            i += 2
            continue
        if c == "'":
            break
        out.append(c)
        i += 1
    return ''.join(out)


def num(x):
    x = str(x).strip()
    return float(x) if re.match(r'^-?[0-9.]+$', x) else 0.0


def trigger_facts():
    new = load_json(NEW_TRIG)
    rows = [l.rstrip('\n').rstrip('\r').split('\t') for l in io.open(CAP, encoding='utf-8')]
    data, tot_row = rows[2:474], rows[474]
    assert len(data) == 472 and tot_row[0].strip().lower() == 'total', (len(data), tot_row[0])
    assert all(len(r) >= 30 for r in data[:1] + [tot_row])
    uc = len({r[4].strip() for r in data})
    dists = len({re.sub(r'[^A-Z0-9]+', '', r[1].upper()) for r in data})
    areas = (int(sum(num(r[15]) for r in data)), int(sum(num(r[22]) for r in data)))
    assert areas == (int(tot_row[15]), int(tot_row[22])) == (165, 567), areas
    both = sum(1 for r in data if r[9].strip() and r[16].strip())
    rfr = new['rfr']
    tabs = new['tables']
    assert set(tabs) == set(TIDS), sorted(tabs)

    ins = new['installed']
    html = lf(HTML)
    disk = dig(html, 'TRIG')
    head = dig(git_head(), 'TRIG')
    d_tabs = {b['id']: b for b in disk['t']}
    h_tabs = {b['id']: b for b in head['t']}
    assert disk['asof'] == '2026-12-20' and disk['day'] == 1 and disk['uc'] == 472, disk['asof']
    assert head['asof'] == '2026-12-17' and head['uc'] == 481 == ins['uc'], head['asof']
    assert {k: d_tabs[k]['d'] for k in TIDS} == tabs and ins['tot'] == {k: h_tabs[k]['tot'] for k in TIDS}
    assert new['kp'] == {k: d_tabs[k]['tot'] for k in TIDS} and new['ucRows'] == uc == len({r[4].strip() for r in data})

    d_union = set().union(*[set(d_tabs[k]['d']) for k in TIDS])
    h_union = set().union(*[set(h_tabs[k]['d']) for k in TIDS])
    left_u, entered_u = sorted(h_union - d_union), sorted(d_union - h_union)
    assert (uc, dists, len(d_union), len(h_union)) == (472, 36, 36, 37), (uc, dists)
    assert entered_u == [] and left_u == ['CHITRALLOWER'], (left_u, entered_u)

    moved, left, entered, rowcnt = {}, {}, {}, {}
    for tid in TIDS:
        o, d = h_tabs[tid]['d'], d_tabs[tid]['d']
        moved[tid] = [(k, o[k], d[k]) for k in sorted(set(o) & set(d)) if o[k] != d[k]]
        left[tid], entered[tid] = sorted(set(o) - set(d)), sorted(set(d) - set(o))
        rowcnt[tid] = (len(o), len(d))
        assert d_tabs[tid]['tot'] == new['kp'][tid], tid
        assert entered[tid] == [], (tid, entered[tid])

    old_tot = {k: h_tabs[k]['tot'] for k in TIDS}
    new_tot = {k: d_tabs[k]['tot'] for k in TIDS}
    flags = sum(v[0] + v[1] for v in new_tot.values())
    pairs = sum(v[2] for v in new_tot.values())
    old_pairs = sum(v[2] for v in old_tot.values())
    fb_new = new_tot['icm'][3] - old_tot['icm'][3]
    pend = (old_tot['icm'][2] - old_tot['icm'][3], new_tot['icm'][2] - new_tot['icm'][3])
    assert (flags, pairs, old_pairs, both, fb_new, pend) == (612, 556, 568, 56, 12, (18, 7)), (flags, pairs)
    assert new_tot['mpqa'] == old_tot['mpqa'] and moved['mpqa'] == []
    assert new_tot['admin'][2] - old_tot['admin'][2] == 5, old_tot['admin']
    bands = [b['id'] for b in disk['t'] if b.get('cut')]
    assert bands == ['mcov', 'stillna', 'stillref'], bands
    assert [b['id'] for b in disk['t'] if b['tot'][3]] == ['mpqa', 'icm']
    note = disk['note']
    for frag in ('three of the four no-feedback registers', 'administrative coverage - the fourth - grew 110 -> 115',
                 'The three band registers now read 10.29-24.05%'):
        assert frag in note, frag
    assert 'registers that carry no portal feedback field' not in note and 'three unfeedbacked' not in note
    # Undo the two substitutions from _note_1220.py (imported, not retyped) to recover the note the installer wrote.
    pre = note.replace(NOTE_FIX.NEW_A, NOTE_FIX.OLD_A).replace(NOTE_FIX.NEW_B, NOTE_FIX.OLD_B)
    assert note.count(NOTE_FIX.NEW_A) == 1 and note.count(NOTE_FIX.NEW_B) == 1
    assert pre != note and pre.replace(NOTE_FIX.OLD_A, NOTE_FIX.NEW_A).replace(NOTE_FIX.OLD_B, NOTE_FIX.NEW_B) == note
    assert pre not in html and len(pre) < len(note), 'the pre-fix note survives in the master'
    # The section claims both runtime strings derive the feedback split rather than hard-coding it; check the code.
    for code in ('NF=TB.filter(x=>!TRIGFB[x.id])', "TG.filter(t=>t.id!=='admin'&&!TRIGFB[t.id])"):
        assert html.count(code) == 1, code

    # renderTRIG() builds #trigStatus from TRIG.t and TRIGFB alone, so the sentence is recomputed here rather than
    # typed: same table order, same label trim, same answered/pending branch per feedback register.
    fbk = set(re.findall(r'([A-Za-z]+):1', re.search(r'const TRIGFB=(\{[^}]*\})', html).group(1)))
    order = [b['id'] for b in disk['t']]
    assert set(order) == set(TIDS) and [k for k in order if k in fbk] == ['mpqa', 'icm'], order
    labs = {b['id']: re.sub(r' trigger$', '', b['l']) for b in disk['t']}
    nf = [k for k in order if k not in fbk]
    cur = d_tabs['mpqa']['camp']
    fb_part = ', '.join(
        labs[k] + (' all %d answered' % new_tot[k][2] if new_tot[k][2] == new_tot[k][3]
                   else ' %d feedbacks pending' % (new_tot[k][2] - new_tot[k][3])) for k in order if k in fbk)
    status = ('all %d %s portal triggers carried - %s flags across %s union councils (%s UC-trigger pairs): '
              '%s; %d registers (%s) have no portal feedback field') % (
              len(order), cur, fmt(flags), fmt(uc), fmt(pairs), fb_part, len(nf), ', '.join(labs[k] for k in nf))

    return dict(new=new, uc=uc, dists=dists, old_dists=len(h_union), old_uc=ins['uc'], areas=areas, both=both,
                rfr=rfr, tabs=d_tabs, status=status, tabs_n=len(order), nofb=len(nf), cur=cur,
                old_tot=old_tot, new_tot=new_tot, moved=moved, left=left, entered=entered, rowcnt=rowcnt,
                left_u=left_u, entered_u=entered_u, flags=flags, pairs=pairs, old_pairs=old_pairs, fb_new=fb_new,
                pend=pend, note=note, scope=disk['scopeNote'], old_scope=head['scopeNote'],
                note_len=len(note), old_note_len=len(head['note']), pre_note_len=len(pre),
                fix_delta=len(note) - len(pre))


def transit_facts():
    a, b = load_json(OLD_CT), load_json(NEW_CT)
    old_blk, head_blk = ctran_block(lf(HTML)), ctran_block(git_head())
    sp_old, sp_new = spots_of(head_blk), spots_of(old_blk)
    assert sp_old == a['spots'] and sp_new == b['spots'], 'HEAD is not ctran_1218h, or disk is not ctran_1220'
    assert len(b['reg']) == 19 and len(b['spots']) == 560 == len(sp_new), (len(b['reg']), len(sp_new))

    per_old = [sum(r[6][j] for r in sp_old if len(r[6]) > j) for j in range(9)]
    per_new = [sum(r[6][j] for r in sp_new if len(r[6]) > j) for j in range(9)]
    cnt_old = [sum(1 for r in sp_old if len(r[6]) > j) for j in range(9)]
    cnt_new = [sum(1 for r in sp_new if len(r[6]) > j) for j in range(9)]
    assert per_new == [d['children'] for d in b['days']] and cnt_new == [d['spots'] for d in b['days']]
    assert per_old[:7] == [d['children'] for d in a['days']] and cnt_old[:7] == [d['spots'] for d in a['days']]

    restated = sum(1 for x, y in zip(sp_old, sp_new) for j, v in enumerate(x[6]) if y[6][j] != v)
    grown = sum(max(0, len(y[6]) - len(x[6])) for x, y in zip(sp_old, sp_new))
    key = lambda r: (r[0], r[2], r[3])
    labels = [(i, sp_old[i], sp_new[i]) for i in range(len(sp_old)) if sp_old[i][:6] != sp_new[i][:6]]
    ident_old, ident_new = {key(r) for r in sp_old}, {key(r) for r in sp_new}
    dup = [k for k, v in Counter(key(r) for r in sp_new).items() if v > 1]
    dup_rows = sum(v for v in Counter(key(r) for r in sp_new).values() if v > 1)
    assert restated == 0, 'a carried day cell moved: %d' % restated
    assert len(sp_old) == len(sp_new) == 560 and len(ident_old) == len(ident_new) == 531
    assert len(dup) == 29 and dup_rows == 58, (len(dup), dup_rows)
    assert sum(r[5] for r in sp_old) == sum(r[5] for r in sp_new) == 650
    assert a['reg'] == b['reg'] and field(head_blk, 'fix:') == field(old_blk, 'fix:') == b['fix']
    assert len(b['fix']) == 500 and field(head_blk, 'rest:') == field(old_blk, 'rest:') == b['rest'] == ''
    assert sum(r[1] for r in b['reg']) == 618 and sum(r[2] for r in b['reg']) == 1236
    assert {r[4].lower() for r in b['reg']} == {'done'} and len({r[0] for r in b['reg']}) == 18
    assert {r[0] for r in b['reg']} <= {r[0] for r in b['spots']}
    ao, bo = a['audit'], b['audit']
    assert ao['repair_runs'] == bo['repair_runs'] == [[114, 120, 2]], bo['repair_runs']
    assert bo['repair_rows'] == 7 and bo['repair_restored'] == 2 and bo['repair_dropped'] == bo['repair_delta'] == 316
    assert not bo['repair_restated'] and not bo['repair_untested']
    assert bo['total_gap_rows'] == bo['total_gap'] == bo['zero_team_rows'] == 0
    assert sum(sum(r[6]) for r in sp_old) == a['filed'] and sum(sum(r[6]) for r in sp_new) == b['filed'] == 97989
    assert [i for i, (x, y) in enumerate(zip(sp_old, sp_new)) if x[:6] != y[:6]] == [176, 178]
    default_day = max(j + 1 for j in range(9) if cnt_new[j])
    assert default_day == len(b['days']) == 9 and all(r[6][9: ] == [] for r in sp_new)
    return dict(a=a, b=b, per_old=per_old, per_new=per_new, cnt_old=cnt_old, cnt_new=cnt_new, grown=grown,
                default_day=default_day,
                restated=restated, labels=labels, dup=len(dup), dup_rows=dup_rows, ident=len(ident_new),
                out=sorted(ident_old - ident_new), inn=sorted(ident_new - ident_old),
                filed=b['filed'], old_filed=a['filed'], teams=b['teams'], spots=len(sp_new))


def zero_facts():
    text = lf(HTML)
    nd, head = dig(text, 'NDZD'), dig(git_head(), 'NDZD')
    d, h = {r[0]: r for r in nd['r']}, {r[0]: r for r in head['r']}
    assert set(d) == set(h) and len(nd['r']) == len(head['r']) == 1402
    rows = nd['r']
    zeros = [r for r in rows if not r[1]]
    ozeros = [r for r in head['r'] if not r[1]]
    assert {r[0] for r in zeros} == {r[0] for r in ozeros} and len(zeros) == len(ozeros) == 101
    zd = sorted({r[2][:3] for r in zeros})
    assert len(zd) == 13, zd
    assert sum(1 for r in ozeros if h[r[0]][1]) == 0, 'a zero row recorded on the previous read'
    cov = [r for r in rows if r[3]]
    ocov = [r for r in head['r'] if r[3]]
    up = [(r[0], h[r[0]][1], r[1]) for r in rows if r[1] > h[r[0]][1]]
    down = [(r[0], h[r[0]][1], r[1]) for r in rows if r[1] < h[r[0]][1]]
    moved = [r[0] for r in rows if r[1] != h[r[0]][1]]
    cmove = [(r[0], h[r[0]][3], r[3]) for r in rows if r[3] != h[r[0]][3]]
    assert len(moved) == len(up) + len(down) == 82 and len(down) == 1 and len(cmove) == 36
    assert sum(x[2] - x[1] for x in down) < 0

    # Labels come from ADV.u, the shared ordinal register: u[i] = [district index into ds, tehsil, UC name].
    adv = dig(text, 'ADV')
    ci = [c['n'] for c in adv['c']].index('NID Dec 2026')
    assert ci == 43 and len(adv['r'][ci]) == 1402, ci
    assert all(x[2] is None for x in adv['r'][ci]), 'ADV published a covered figure for NID Dec 2026'
    assert [x[1] for x in adv['r'][ci]] == [r[1] for r in rows], 'ADV column and NDZD disagree'
    assert adv['asof'] == '2026-12-20', adv['asof']
    sm = adv['sm']['NID Dec 2026']
    assert sm['d'] == '2026-12-20' and sm['n'] == 1402, sm

    def label(o):
        u = adv['u'][o]
        return '%s / %s / %s' % (adv['ds'][u[0]], u[1], u[2])

    nacd = dig(text, 'NACD')
    st = date(*[int(x) for x in nacd['st'].split('-')])
    assert (date(2026, 12, 20) - st).days + 1 == nd['day'] == 9, nd['day']
    assert nd['read'].startswith('20-Dec-2026') and head['read'].startswith('18-Dec-2026')
    assert head['day'] == (date(2026, 12, 18) - st).days + 1 == 7
    return dict(nd=nd, head=head, n=len(rows), dz=len({r[2][:3] for r in rows}), rec=sum(r[1] for r in rows),
                fil=sum(1 for r in rows if r[1]), cov=sum(r[3] for r in cov), covUc=len(cov),
                cov_pct=('%.1f' % (100.0 * len(cov) / sum(1 for r in rows if r[1]))),
                covD=len({r[2][:3] for r in cov}), zero=len(zeros), zd=zd, up=len(up), down=len(down),
                moved=len(moved), cmove=len(cmove), cov_delta=sum(x[2] - x[1] for x in cmove),
                oldRec=sum(r[1] for r in head['r']), oldCov=sum(r[3] for r in ocov), oldCovUc=len(ocov),
                oldCovD=len({r[2][:3] for r in ocov}),
                down_rows=['%s (%s) %s -> %s' % (d[k][2], label(k), a, b) for k, a, b in down],
                src=sm['f'], old_day=head['day'], old_read=head['read'], read=nd['read'],
                day=nd['day'], st=nacd['st'], en=nacd['en'], camp=nacd['camp'])


def sbc_facts():
    """Prove the 20-Dec leftovers re-read against the installed const, so 'nothing moved' is a check, not a memory."""
    ins = dig(lf(HTML), 'SBC')
    new = load_json(os.path.join(HERE, 'out', 'sbc.json'))
    assert set(new) == set(ins) == {'audit', 'campaigns', 'notes', 'read', 'rows', 'src'}, sorted(new)
    same = [k for k in ('campaigns', 'rows', 'notes', 'audit', 'src')
            if json.dumps(ins[k], sort_keys=True, ensure_ascii=False) == json.dumps(new[k], sort_keys=True,
                                                                                     ensure_ascii=False)]
    assert same == ['campaigns', 'rows', 'notes', 'audit', 'src'], [k for k in same]
    assert new['read'] == '2026-12-20T21:07:47+05:00' and ins['read'] == '2026-12-18T18:18:18+05:00', ins['read']
    assert len(new['campaigns']) == len(ins['campaigns']) == 27 and len(new['rows']) == len(ins['rows']) == 3145
    return dict(tabs=len(ins['campaigns']), rows=len(ins['rows']), notes_n=len(ins['notes']),
                audit_n=len(ins['audit']), moved=[k for k in set(new) if new[k] != ins[k]],
                ins_read=ins['read'], new_read=new['read'])


def stamp_facts():
    """Re-derive the 20-Dec read stamp from the two Downloads mtimes, so the ordering fix is checked, not asserted."""
    dl = os.path.join(os.path.expanduser('~'), 'Downloads')
    files = {'uc': 'summary_NID DEC 26_2026-12-20_085400.xls', 'dist': 'summary_NID DEC 26_2026-12-20_085333.xls'}
    tm = {}
    for k, name in files.items():
        p = os.path.join(dl, name)
        assert os.path.exists(p), 'source export no longer in Downloads: ' + name
        tm[k] = datetime.fromtimestamp(os.stat(p).st_mtime).strftime('%H:%M:%S')
        assert os.stat(p).st_size == 10155, (name, os.stat(p).st_size)
    lo, hi = min(tm.values()), max(tm.values())
    want = '20-Dec-2026 %s-%s PKT' % (lo[:5], hi[:5])
    html = lf(HTML)
    nd = dig(html, 'NDZD')
    adv = dig(html, 'ADV')
    old_nd = dig(git_head(), 'NDZD')
    assert nd['read'] == want, (nd['read'], want)
    assert adv['src'].count(want) == 1, 'const ADV.src lost the stamp'
    assert html.count(want) >= 2, html.count(want)
    prev = old_nd['read']
    assert prev == '18-Dec-2026 18:41-18:42 PKT', prev
    a, b = prev.split(' ')[1].split('-')
    assert a < b, 'the 18-Dec precedent is not ascending either: ' + prev
    # the installer's own literal, so the defect is quoted from source rather than remembered
    inst = re.search(r"^READ = '([^']+)'", lf(os.path.join(HERE, '_ndzd_1220.py')), re.M)
    assert inst, 'READ is not a module literal in _ndzd_1220.py'
    rev = '20-Dec-2026 %s-%s PKT' % (hi[:5], lo[:5])
    assert inst.group(1) == rev, (inst.group(1), rev)
    assert rev not in html, 'the reversed stamp is still installed'
    return dict(want=want, rng=want.split()[1], rev=rev.split()[1], lo=lo, hi=hi, n=html.count(want),
                prev=prev, prev_asc='%s < %s' % (a, b), bytes=os.path.getsize(HTML))


F_STAMP = stamp_facts()
F_SBC = sbc_facts()
F_TRIG, F_CT, F_ZD = trigger_facts(), transit_facts(), zero_facts()
def tots(t, src):
    return ', '.join('%s %s' % (TN[k], '[' + '/'.join(str(x) for x in src[k]) + ']') for k in TIDS)


def prose_trig():
    t = F_TRIG
    mv = '; '.join('%s %s -> %s' % (k, '/'.join(str(x) for x in t['old_tot'][k]), '/'.join(str(x) for x in t['new_tot'][k]))
                   for k in TIDS)
    rc = ', '.join('%s %d -> %d district rows' % (TN[k], t['rowcnt'][k][0], t['rowcnt'][k][1]) for k in TIDS
                   if t['rowcnt'][k][0] != t['rowcnt'][k][1])
    lw = '; '.join('%s lost %s' % (TN[k], ' and '.join(t['left'][k])) for k in TIDS if t['left'][k])
    icm_mv = '; '.join('%s %s -> %s' % (k, '/'.join(map(str, o)), '/'.join(map(str, n)))
                       for k, o, n in t['moved']['icm'])
    return (
        f"20-Dec-2026 built-in-browser read of the portal's Control Room Trigger Feedback page, installed by "
        f"_trigctran_1220.py in the same pass as const CTRAN (backup _bak_index_before_trigctran_20261220_220937.html), "
        f"note corrected the same evening by _note_1220.py. Capture _cap/trig_live_1220.tsv, {t['uc']} UC rows over "
        f"{t['dists']} districts, rolled up to six district tables; the installer re-derives every published figure "
        f"from that TSV and aborts if the derivation disagrees with out/trig_1220.json or with what the master already "
        f"carries. Register {t['old_uc']} -> {t['uc']} UC rows and {t['old_dists']} -> {t['dists']} districts: "
        f"Chitral Lower left the page entirely and no district entered any register, proved per table. Table totals "
        f"{mv}. District rows fell only where Chitral Lower and Chitral Upper left: {rc} ({lw}); every other district row "
        f"carried over. ICM {t['new_tot']['icm'][0]} + {t['new_tot']['icm'][1]} flags sit on {t['new_tot']['icm'][2]} "
        f"distinct UCs ({t['both']} met both) of which {t['new_tot']['icm'][3]} carry feedback, so pending "
        f"{t['pend'][0]} -> {t['pend'][1]} after {t['fb_new']} feedbacks entered since 17-Dec. Three ICM district cells "
        f"moved ({icm_mv}) - note Chitral Upper's answered count falls 2 -> 1 because its flagged UC left the register, "
        f"not because an answer was withdrawn. MPQA is row-for-row unchanged ({'/'.join(map(str, t['new_tot']['mpqa']))}, "
        f"{t['rfr']} marked ready for revalidate), which is the standing answer on open MPQA triggers: feedback means "
        f"answered and a trigger stays on the portal register until the control room revalidates it. "
        f"{t['flags']} flags over {t['uc']} UCs = {t['pairs']} UC-trigger pairs (was {t['old_pairs']}): a council appears "
        f"in more than one table. The portal's own total row prints {t['areas'][0]} missed and {t['areas'][1]} poorly "
        f"covered AREAS, never UC counts. Published cut stays portal Day 1: TRIG.asof 2026-12-17 -> 2026-12-20 with day "
        f"1, and the scopeNote states that days 2-9 of the NID DEC 26 window were not queried, which does not establish "
        f"zero triggers on them. Counts are UCs and flags only - no UC code, no child name, no feedback text, no "
        f"credential read or stored.")


def prose_ct():
    t = F_CT
    b, a = t['b'], t['a']
    lb = []
    for i, x, y in t['labels']:
        lb.append(f"row {i + 1} ({x[0]} / {x[2]}): tehsil '{x[1]}' -> '{y[1]}', spot '{x[3]}' -> '{y[3]}', type "
                  f"'{x[4]}' -> '{y[4]}', teams {x[5]} -> {y[5]}, day array {json.dumps(x[6])} -> {json.dumps(y[6])}")
    days = ', '.join(f"day {j + 1} {t['cnt_old'][j]}/{fmt(t['per_old'][j])} -> {t['cnt_new'][j]}/{fmt(t['per_new'][j])}"
                     for j in range(9) if t['per_old'][j] or t['per_new'][j])
    return (
        f"INSTALLED 20-Dec-2026 by _trigctran_1220.py in the same pass as const TRIG, from out/ctran_1220.json over "
        f"the anonymous export?format=xlsx read of the owner's sheet (never written by us). The approved-teams register "
        f"is byte-identical to the installed 18-Dec read - {len(b['reg'])} lines over {len(set(r[0] for r in b['reg']))} "
        f"districts, {sum(r[1] for r in b['reg'])} teams, {sum(r[2] for r in b['reg'])} members, every line still marked "
        f"done - and so are CTRAN.fix ({len(b['fix'])} chars, the Karak sentence) and CTRAN.rest (empty in both vintages), "
        f"so this refresh moved filings, not approvals and not disclosures. The spot tab keeps {len(b['spots'])} rows, "
        f"{t['ident']} distinct (district, UC code, spot name) identities, {b['teams']} tab teams and {t['dup']} identities "
        f"still listed twice ({t['dup_rows']} rows), so cdTranCap derives the same double-filing sentence at runtime "
        f"instead of restating it. Nothing was restated: {t['restated']} of the {len(b['spots'])} rows changed a carried "
        f"day cell, the team column is unchanged row-for-row, so the read only extends arrays - {t['grown']} new "
        f"day cells, day columns {len(a['days'])} -> {len(b['days'])}, filed children {fmt(t['old_filed'])} -> "
        f"{fmt(t['filed'])} (+{fmt(t['filed'] - t['old_filed'])}). Per day (spots/filed children): {days}. The Karak run "
        f"reproduced exactly: audit repair_runs again [[114, 120, lag 2]], {b['audit']['repair_rows']} rows re-keyed, "
        f"{b['audit']['repair_restored']} tail rows returned to what the previous read held, "
        f"{fmt(b['audit']['repair_dropped'])} children dropped with repair_delta {fmt(b['audit']['repair_delta'])}, "
        f"nothing restated and nothing left untested - so the fix window moves -{fmt(b['audit']['repair_dropped'])} while "
        f"the province total still rises. Audit: blank rows {a['audit']['total_blank_rows']} -> "
        f"{b['audit']['total_blank_rows']} carrying {fmt(a['audit']['total_blank_children'])} -> "
        f"{fmt(b['audit']['total_blank_children'])} children, filed-zero cells {a['audit']['zero_cells']} -> "
        f"{b['audit']['zero_cells']}, district_fixed {b['audit']['district_fixed']}, total_gap_rows "
        f"{b['audit']['total_gap_rows']} / total_gap {b['audit']['total_gap']}, zero_team_rows "
        f"{b['audit']['zero_team_rows']}, spot districts {b['audit']['districts']}. Two Abbottabad rows arrived with the "
        f"tab's own spot label rewritten and publish as filed: {'; '.join(lb)}. Both keep their district and UC code and "
        f"their team count, so these are {len(t['out'])} identities leaving and {len(t['inn'])} arriving, which is why the "
        f"distinct count holds at {t['ident']} rather than rising; the geography is the tab renaming a stand, not spots "
        f"added or dropped. Day columns stay positional (index 0 = Day-1, interior nulls kept, trailing trimmed) and every "
        f"consumer derives its own day ceiling, so days 8-9 opening needed no JavaScript edit: cdTranDayCounts scans a "
        f"fixed 1-10 and the picker now offers Day 1-{len(b['days']) + 1} (Day {len(b['days']) + 1} printing "
        f"\"none filed\"), defaulting on its own to Day {t['default_day']} - the last day with filings, which is what the "
        f"map caption shows.")


def prose_zd():
    z = F_ZD
    dw = '; '.join(z['down_rows'])
    return (
        f"20-Dec-2026 campaign-day-{z['day']} read, installed by _ndzd_1220.py (backup "
        f"_bak_index_before_ndzd1220.html) from {z['src']}: {fmt(z['rec'])} recorded across {fmt(z['fil'])} of "
        f"{fmt(z['n'])} UC rows in {z['dz']} districts. NID Dec-26 runs {z['st']} -> {z['en']} (NACD), so 20-Dec is "
        f"campaign day {(date(2026, 12, 20) - date(*[int(x) for x in z['st'].split('-')])).days + 1}, two days past the "
        f"window; read stamp {z['read']}. Recorded rose {fmt(z['oldRec'])} -> {fmt(z['rec'])} "
        f"(+{fmt(z['rec'] - z['oldRec'])}) over the day-{z['old_day']} read of {z['old_read'].split(' ')[0]}: "
        f"{z['moved']} UC rows moved, {z['up']} up and {z['down']} down ({dw}). The covered column widened from "
        f"{fmt(z['oldCov'])} children on {z['oldCovUc']} UCs in {z['oldCovD']} districts to {fmt(z['cov'])} on "
        f"{z['covUc']} UCs in {z['covD']} districts ({z['cmove']} rows moved, +{fmt(z['cov_delta'])}) - that is "
        f"{z['covUc']} of the {fmt(z['fil'])} UCs with a return, {z['cov_pct']}% of them, so it is never a share and "
        f"never divided against recorded. The "
        f"{z['zero']} rows that write 0 are the same {z['zero']} UC codes the 18-Dec read carried, spread over "
        f"{len(z['zd'])} district codes ({' / '.join(z['zd'])}), and none of them recorded non-zero on that read "
        f"either, so the 18-Dec finding stands unchanged and is not re-derived here: a 0 in NDZD is an absent return, "
        f"not a measured nil, which makes {fmt(z['rec'])} a floor. const ADV's {z['camp']} column (index 43 of 44) is "
        f"re-based on the same rows cell-for-cell and its covered slot stays None for all {z['n']} entries, so no "
        f"surface divides by it; ADV.asof and ADV.sm both point at this {z['src']}. CDLIVE's 48,653 at the 17-Dec "
        f"19:55 day-5 read stays a separate, older instrument - the summary export has no day dimension, so days 6-9 "
        f"cannot be derived from it - and the two figures carry their own vintage wherever both appear.")


HOWTO_TRIG = (" 20-Dec: _trigctran_1220.py installs TRIG and CTRAN in one two-span pass and re-derives the roll-up from "
              "the raw browser capture (_cap/trig_live_1220.tsv) before it touches index.html, so the numbers are proved "
              "twice - against out/trig_1220.json and against the capture - and the installer asserts the previous "
              "published totals it replaces, the district-row count per table, which districts left each register, and "
              "that none entered. _note_1220.py is the pattern for a wording defect found after install: it asserts each "
              "sentence appears exactly once, that the band tables are still the three with a cut, and that the const "
              "reparses identically apart from the note.")
HOWTO_ZD = (" 20-Dec: the read stamp is a display string, so it is proved against the source files rather than against "
            "the previous note - stamp_facts() in this script recomputes the range from the two exports' st_mtime in "
            "Downloads and _rdstamp_1220.py re-checks it before writing, then asserts the affected const is otherwise "
            "field-for-field byte-equal. A stamp is a claim about when the read happened, and the files are its only "
            "witness.")
HOWTO_CT = (" 20-Dec: the same pass installs the transit read, and _verify_ctran_1220.py is the gate that evaluates the "
            "const in the same runtime the page will use (that run doubles as node --check for its script block) instead "
            "of trusting a regex over the payload. _ctrancmp_1220.py is the append-only proof: disk against git show "
            "HEAD:index.html on reg/fix/rest plus a cell-by-cell day-array diff, so a silently restated historical "
            "figure cannot pass.")

SECTION = f"""
## The 20-Dec round: the trigger register falls to {F_TRIG['uc']} UCs, transit days 8-9 open, and the recorded-zero read lands on campaign day {F_ZD['day']} (20-Dec-2026)

Three payloads moved and two sources were read but deliberately not installed. The owner asked to check the open
spreadsheets in the built-in browsers and the NEOC dashboard for triggers and data-coverage updates, plus the
recorded zero dose whose fresh files were downloaded in c:/downloads, make the changes and publish. TRIG and CTRAN
were re-based in one pass (`_refresh/_trigctran_1220.py`), NDZD and the matching ADV column earlier the same evening
(`_refresh/_ndzd_1220.py`), two payload wordings were corrected after install (`_refresh/_note_1220.py` for the TRIG
note, `_refresh/_rdstamp_1220.py` for the read-stamp range), and no
JavaScript was edited: every trigger chip, popover, home strip, deck note, transit day cell and zero-dose disclosure
derives its figures from the payloads at render time. The SBC leftovers tabs and the open NEOC coverage page were
re-read and both stood still, as recorded below.

### Trigger - the portal's register shrank, and the fall is honest

{prose_trig()}

### Transit - filing progress, plus two rows the tab renamed

{prose_ct()}

### Recorded zero dose - campaign day 9, two days past the window

{prose_zd()}

### Why the note was patched after it was installed

The 20-Dec TRIG note read "the whole fall sits in the three registers that carry no portal feedback field" and
"The three unfeedbacked registers now read 10.29-24.05%". Both say three where the payload has four: TRIGFB is
mpqa and icm, so admin coverage is the fourth register with no portal feedback field, and it grew
{F_TRIG['old_tot']['admin'][2]} -> {F_TRIG['new_tot']['admin'][2]} while the other three fell. Read the second way,
the note hides a register that moved the other direction and mislabels admin as if it published our own severity
cuts. `_note_1220.py` changes only those two sentences: the
installer's note was {F_TRIG['pre_note_len']} chars, the corrected one {F_TRIG['note_len']} (+{F_TRIG['fix_delta']});
the round as a whole replaced HEAD's {F_TRIG['old_note_len']}-char note of the 17-Dec read. The patch script asserts
the counts it now quotes, and this doc re-derives the pre-fix note by undoing its two substitutions, so the change
is proved to be wording only - the six tables, the scopeNote and every rendered figure stayed untouched. The runtime
strings were already correct: `renderTRIG` builds its own split (`NF=TB.filter(x=>!TRIGFB[x.id])`, which is why the
chip strip prints "4 registers") and the deck string lists `TG.filter(t=>t.id!=='admin'&&!TRIGFB[t.id])` ahead of
"none with a portal feedback field" - so the defect existed only in the payload note, where nothing recomputes.

### The read stamp ran backwards, and was re-ordered

`_ndzd_1220.py` installed the recorded-zero read stamp as "{F_STAMP['rev']} PKT" - descending. Both Downloads
exports are 10,155 bytes and their local mtimes are {F_STAMP['lo']} for the UC-grain file
(summary_NID DEC 26_2026-12-20_085400.xls) and {F_STAMP['hi']} for the district-grain cross-check
(..._085333.xls), so the read runs {F_STAMP['rng'].split('-')[0]} -> {F_STAMP['rng'].split('-')[1]}; the stamp it
replaced on HEAD, "{F_STAMP['prev']}", is ascending ({F_STAMP['prev_asc']}), which is the convention the page already
sets. `_rdstamp_1220.py` re-orders the {F_STAMP['n']} literal occurrences (const NDZD.read, const ADV.src and three
display strings) to "{F_STAMP['want']}" and asserts each const is otherwise field-for-field byte-equal, the byte count
is unchanged, and the master stays uniformly CRLF. Nothing parses this string - it is printed, never compared - so the
fix is presentation only, and it landed before the round went out rather than after.

### Verified before publishing

- `_trigctran_1220.py` proves the splice structurally: the master stays uniformly CRLF, the three untouched
  segments (before TRIG, between the two consts, after CTRAN) compare byte-equal, the emitted block carries
  exactly {F_CT['spots']} spot lines, and the per-day children recompute to
  {json.dumps(F_CT['per_new'])}.
- All ten inline `<script>` blocks pass `node --check` on the patched master, re-run after `_note_1220.py` and again
  after `_rdstamp_1220.py`, which holds the file at {fmt(F_STAMP['bytes'])} bytes because both replacements are
  character-length neutral.
- `_refresh/_verify_ctran_1220.py` evaluates the installed const in the bundled node runtime and compares the dump
  row-for-row against `out/ctran_1220.json`, including the {F_CT['teams']}-team spot tab and the 500-character
  Karak `fix` string.
- `_refresh/_ctrancmp_1220.py` diffs disk against `git show HEAD:index.html`: `reg`, `fix` and `rest` identical,
  `read` 2026-12-18 -> 2026-12-20, {F_CT['restated']} carried day cells restated, {F_CT['grown']} new day cells,
  {len(F_CT['labels'])} spot labels rewritten by the tab.
- Browser, patched master loaded as a `file://` page: `#trigAsof` reads "20-Dec-2026 . portal Day 1 selection" and
  `#trigStatus` renders "{F_TRIG['status']}" - recomputed here from `TRIG.t` plus `TRIGFB` with the renderer's own
  table order, label trim and answered/pending branch, not retyped from the page. All {F_TRIG['tabs_n']} `.trigbtn`
  chips rendered and enabled. Each popover was opened and its district rows hashed against
  `TRIG.t[*].d` on the page: mpqa {F_TRIG['rowcnt']['mpqa'][1]} rows, icm {F_TRIG['rowcnt']['icm'][1]},
  admin {F_TRIG['rowcnt']['admin'][1]}, mcov {F_TRIG['rowcnt']['mcov'][1]}, stillna
  {F_TRIG['rowcnt']['stillna'][1]}, stillref {F_TRIG['rowcnt']['stillref'][1]} - equal canonical string length and
  char-code sum, zero row diffs, and each footer total equal to the payload `tot`.
- Transit card: `#cdTranSrc` "register read 2026-12-20", `#cdTranCnt` {len(F_CT['b']['reg'])} district lines /
  {F_CT['spots']} approved spots / {F_CT['cnt_new'][0]} filed, `#cdTranKpis`
  {sum(r[1] for r in F_CT['b']['reg'])} teams / {sum(r[2] for r in F_CT['b']['reg'])} members /
  {len(F_CT['b']['reg'])} of {len(F_CT['b']['reg'])} lines done / {F_CT['cnt_new'][0]} of {F_CT['spots']} spots filed
  / {fmt(F_CT['filed'])} recorded, the day picker offering Day 1-{len(F_CT['b']['days']) + 1}, `#cdTranMapCnt`
  "{F_CT['cnt_new'][8]} of {F_CT['spots']} spots filed . Day 9", `#tCDayT1` {len(F_CT['b']['reg']) + 2} rows and
  `#tCDayT2` {F_CT['spots'] + 2} rows, `#cdTranMissCnt` {F_CT['spots'] - F_CT['cnt_new'][8]} of {F_CT['spots']}
  without a Day-9 figure.
- Deliberately unmoved, and proved so: `#cdDay` still reads "Total - days 1-5 filed" because CDLIVE/NDCOV/CQ stay on
  the 17-Dec 19:55 read; the SBC leftovers tabs re-read on 20-Dec compare equal, field-group by field-group, to const
  SBC as installed from the {F_SBC['ins_read']} read ({F_SBC['tabs']} tabs, {fmt(F_SBC['rows'])} rows,
  {F_SBC['notes_n']} notes, {F_SBC['audit_n']} audit lines and the source URL all equal, only the read stamp
  differing), so const SBC did not move - `sbc_facts()` in this script *is* that comparison, so documenting the round
  re-runs the proof. A line scan over the master's code - payload const lines and
  lines over 4,000 chars excluded - finds no hard-coded 17-Dec trigger figure or 18-Dec transit figure left in any
  render or deck string.
"""


def main():
    apply = '--apply' in sys.argv[1:]
    d = load_json(SRCJ)
    before = json.loads(json.dumps(d))
    m = d['manual']
    m['trig']['note'] = prose_trig() + ' ' + m['trig']['note']
    m['ctran']['note'] = prose_ct() + ' ' + m['ctran']['note']
    m['cday']['note'] = prose_zd() + ' ' + m['cday']['note']
    m['trig']['howto'] += HOWTO_TRIG
    m['ctran']['howto'] += HOWTO_CT
    m['cday']['howto'] += HOWTO_ZD
    m['sbc']['note'] = (
        f"20-Dec re-read (out/sbc.json, read stamp {F_SBC['new_read']}): the register is identical to what the master "
        f"already carries from the {F_SBC['ins_read']} read - same {F_SBC['tabs']} tabs, same {fmt(F_SBC['rows'])} "
        f"rows, same {F_SBC['notes_n']} notes, same {F_SBC['audit_n']} audit lines and the same source URL, compared "
        f"as canonical JSON field-group by field-group; the only top-level key that differs is "
        f"'{'/'.join(F_SBC['moved'])}'. Nothing was installed and const SBC did not change. "
    ) + m['sbc']['note']
    for k in ('trig', 'ctran', 'cday', 'sbc'):
        assert m[k]['note'].strip() and m[k]['note'] != before['manual'][k]['note'], k
        assert before['manual'][k]['note'] in m[k]['note'], '%s note does not preserve the earlier rounds' % k
        assert before['manual'][k]['howto'] in m[k]['howto'], k
    for k in ('trig', 'ctran', 'cday'):
        assert m[k]['note'].startswith(('20-Dec-2026', 'INSTALLED 20-Dec-2026')), k
    moved = [k for k in ('auto', 'identical_group', 'manual', 'repo', 'variants', 'version_files') if before.get(k) != d.get(k)]
    assert moved == ['manual'], moved
    diff = [k for k in d['manual'] if before['manual'][k] != d['manual'][k]]
    assert set(diff) == {'trig', 'ctran', 'cday', 'sbc'}, diff

    md = lf(SRCM)
    assert SECTION.strip() not in md, 'the section is already in SOURCES.md'
    assert md.endswith('\n') and not md.endswith('\n\n\n'), 'SOURCES.md tail whitespace changed'

    print('=== sources.json manual entries touched ===')
    for k in diff:
        print('  %-6s note %d -> %d chars, howto %d -> %d' % (
            k, len(before['manual'][k].get('note', '')), len(m[k].get('note', '')),
            len(before['manual'][k].get('howto', '')), len(m[k].get('howto', ''))))
    print('=== SOURCES.md section, %d chars, %d headings ===' % (
        len(SECTION), len(re.findall(r'^#+ ', SECTION, re.M))))
    print(SECTION)

    if not apply:
        print('\nDRY RUN. Nothing written.')
        return
    shutil.copyfile(SRCJ, os.path.join(HERE, '_bak_sources_before_1220doc.json'))
    shutil.copyfile(SRCM, os.path.join(HERE, '_bak_SOURCES_before_1220doc.md'))
    crlf(SRCJ, json.dumps(d, ensure_ascii=False, indent=1))
    io.open(SRCM, 'w', encoding='utf-8', newline='').write(md.rstrip('\n') + '\n' + SECTION)
    chk = load_json(SRCJ)
    assert chk == d, 'sources.json does not re-read as written'
    assert lf(SRCM).endswith(SECTION.rstrip('\n') + '\n'), 'SOURCES.md tail does not end on the new section'
    assert lf(SRCM).count('## The 20-Dec round:') == 1
    print('\nOK sources.json %d bytes CRLF, SOURCES.md %d chars LF' % (os.path.getsize(SRCJ), len(lf(SRCM))))
    print('   no variant sync, no stamp, no commit, no publishing performed here.')


if __name__ == '__main__':
    main()
