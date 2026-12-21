# -*- coding: utf-8 -*-
"""Undo this round's hand-made stamp bump so push_master.py can stamp the way every prior round did.

push_master refuses to sync while the four files carry different "Updated" stamps, and it is the tool
that owns the stamp bump and the version.txt line (state.json's last_push proves the 20-Dec round ran
that way). The hand bump therefore has to come out, and SOURCES.md/sources.json go back to the backups
_cqd_doc.py made for itself so the section can be re-rendered against the bytes that actually ship.

Nothing is written until every equality is proved. Run: python _cqd_restore.py [--apply]
"""
import hashlib
import io
import json
import os
import subprocess
import sys

REPO = 'C:/Users/HD/Documents/kp-zero-dose-dashboard/'
REF = REPO + '_refresh'
MASTER = REPO + 'index.html'
PRE_STAMP = REF + '/_bak_index_before_cqd_doc_stamp_1221.html'
KEEP_AS = REF + '/_bak_index_cqd_handstamp_1641_1221.html'
SRCJ = REF + '/sources.json'
SRCM = REF + '/SOURCES.md'
BJ = REF + '/_bak_sources_before_cqd_doc_1221.json'
BM = REF + '/_bak_SOURCES_before_cqd_doc_1221.md'
NEW_STAMP = 'Updated 21-Dec-2026 16:41'
OLD_STAMP = 'Updated 20-Dec-2026 22:54'
VERSIONS = ['version.txt', 'public/version.txt']
TOUCHED = (('manual', 'cq'), ('manual', 'cday'), ('auto', 'novf'), ('auto', 'nepd'))


def lf(p):
    return io.open(p, encoding='utf-8', newline='').read()


def crlf(p, text):
    io.open(p, 'w', encoding='utf-8', newline='').write(text)


def git_show(rel):
    out = subprocess.run(['git', 'show', 'HEAD:' + rel], cwd=REPO,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert out.returncode == 0, out.stderr.decode('utf-8', 'replace')
    return out.stdout.decode('utf-8').replace('\r\n', '\n')


def main():
    apply = '--apply' in sys.argv

    master = lf(MASTER)
    pre = lf(PRE_STAMP)
    assert master.count(NEW_STAMP) == 1, 'the new stamp is not unique in the master'
    assert master.count(OLD_STAMP) == 0, 'the old stamp survived the hand bump'
    reverted = master.replace(NEW_STAMP, OLD_STAMP)
    assert reverted == pre, ('the stamped master is not the pre-stamp backup plus the stamp: '
                             '%d vs %d chars, first diff at %d' % (
                                 len(reverted), len(pre),
                                 next((i for i in range(min(len(reverted), len(pre)))
                                       if reverted[i] != pre[i]), -1)))
    print('master: %d chars md5 %s -> reverting the stamp reproduces the backup byte for byte (md5 %s)'
          % (len(master), hashlib.md5(master.encode('utf-8')).hexdigest()[:10],
             hashlib.md5(pre.encode('utf-8')).hexdigest()[:10]))

    vout = {}
    for rel in VERSIONS:
        p = REPO + rel
        cur = io.open(p, encoding='utf-8', newline='').read()
        assert '\r\n' in cur, '%s is not CRLF' % rel
        assert cur.count('\n') == cur.count('\r\n'), '%s has mixed line endings' % rel
        head = git_show(rel)
        cur_n = cur.replace('\r\n', '\n')
        assert cur_n.startswith(head), '%s is not HEAD plus an appended note' % rel
        added = cur_n[len(head):]
        assert added.count('\n') <= 1 and added.strip(), '%s appended %r' % (rel, added[:80])
        cut = len(cur) - len(added.replace('\n', '\r\n'))
        assert cur[:cut].replace('\r\n', '\n') == head, '%s cut does not land on the HEAD text' % rel
        vout[rel] = (cur[:cut], added.strip()[:70])
        print('%s: %d -> %d chars, removing one appended line: %s...' % (rel, len(cur), cut, added.strip()[:70]))

    srcj, bj = lf(SRCJ), lf(BJ)
    dj, db = json.loads(srcj), json.loads(bj)
    assert set(dj) == set(db), 'top-level keys moved'
    for grp in ('manual', 'auto'):
        assert set(dj[grp]) == set(db[grp]), '%s entry keys moved' % grp
    for grp, key in TOUCHED:
        b, c = db[grp][key], dj[grp][key]
        assert b['note'] in c['note'] or c['note'].startswith(b['note'][:40]), (
            '%s.%s note was rewritten, not grown from the backup' % (grp, key))
    for grp in ('manual', 'auto'):
        for key, entry in db[grp].items():
            if (grp, key) in TOUCHED:
                continue
            assert json.dumps(dj[grp][key], ensure_ascii=False, sort_keys=True) \
                == json.dumps(entry, ensure_ascii=False, sort_keys=True), 'untouched %s.%s changed' % (grp, key)
    assert srcj.count('\r\n') == srcj.count('\n'), 'sources.json is not pure CRLF'
    print('sources.json: %d chars back to %d chars; %d touched notes restored, all other entries equal the backup'
          % (len(srcj), len(bj), len(TOUCHED)))

    srcm, bm = lf(SRCM), lf(BM)
    assert srcm.startswith(bm.rstrip('\n')), 'SOURCES.md no longer begins with its backup'
    assert len(srcm) > len(bm), 'no section was appended to SOURCES.md'
    head_line = '## The 21-Dec round:'
    assert srcm.count(head_line) == 1 and bm.count(head_line) == 0, 'the 21-Dec section is not the only addition'
    print('SOURCES.md: %d -> %d chars, section of %d chars removed'
          % (len(srcm), len(bm), len(srcm) - len(bm)))

    if not apply:
        print('\nDRY RUN. Nothing written.')
        return

    crlf(KEEP_AS, master)
    assert lf(KEEP_AS) == master, 'the hand-stamped master was not kept verbatim'
    crlf(MASTER, reverted)
    assert lf(MASTER) == pre and hashlib.md5(lf(MASTER).encode('utf-8')).hexdigest() == \
        hashlib.md5(pre.encode('utf-8')).hexdigest(), 'the reverted master is not the pre-stamp bytes'
    for rel in VERSIONS:
        text, _ = vout[rel]
        crlf(REPO + rel, text)
        assert lf(REPO + rel) == text, '%s did not restore byte for byte' % rel
        assert lf(REPO + rel).replace('\r\n', '\n') == git_show(rel), '%s is not at HEAD again' % rel
    crlf(SRCJ, bj)
    assert lf(SRCJ) == bj, 'sources.json did not restore'
    crlf(SRCM, bm)
    assert lf(SRCM) == bm, 'SOURCES.md did not restore'

    print('\nOK reverted: master stamp %s, %s and %s back at HEAD, sources.json and SOURCES.md back at their backups'
          % (OLD_STAMP.replace('Updated ', ''), VERSIONS[0], VERSIONS[1]))
    print('   the hand-stamped master is kept at %s' % os.path.basename(KEEP_AS))


if __name__ == '__main__':
    main()
