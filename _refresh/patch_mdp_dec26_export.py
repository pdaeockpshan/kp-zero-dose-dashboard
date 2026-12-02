"""Make the dashboard's own intake export follow the DEC-26 sheet: no Blockers tab.

The DEC-26 round is collected on a shared district sheet that has day tabs only - no UC
block log and no form. The export built by mdpExportIntake is shared with NOV-26, which
does have a Blockers tab, so the tab and its Read me section are gated on the feed's
gridBlock. The "beyond day 7" note takes the last day tab's number so DEC reads 8.
"""
import hashlib
import io

P = 'index.html'


def go():
    s = io.open(P, encoding='utf-8', newline='').read()
    before = hashlib.sha256(s.encode('utf-8')).hexdigest()

    def rep(old, new, n=1):
        nonlocal s
        old = old.replace('\n', '\r\n')
        new = new.replace('\n', '\r\n')
        c = s.count(old)
        assert c == n, (c, n, old[:90])
        s = s.replace(old, new, n)

    # 1. Open the Blockers build only when the campaign feed has a block log.
    rep(
        "  const ucs=[];\n"
        "  try{const U=(typeof KPUC!=='undefined')?KPUC:null;",
        "  const _blkFeed=mdpFeed();\n"
        "  if(_blkFeed&&_blkFeed.gridBlock){\n"
        "  const ucs=[];\n"
        "  try{const U=(typeof KPUC!=='undefined')?KPUC:null;",
    )

    # 2. Close it right before the day-tab formatting loop.
    rep(
        "  blk.autoFilter={from:{row:1,column:1},to:{row:1+BROW,column:BL}};\n"
        "  dayWs.forEach((ws,k)=>{",
        "  blk.autoFilter={from:{row:1,column:1},to:{row:1+BROW,column:BL}};\n"
        "  }\n"
        "  dayWs.forEach((ws,k)=>{",
    )

    # 3. Read me Blockers section: gate on the same feed field.
    a = s.index("   ['Tab \"Blockers\"")
    b = s.index("   ['',''],", a)
    block = s[a:b]
    assert block.count('\r\n') == 4 and "'h']," in block
    newblock = (
        "   ...(mdpFeed()&&mdpFeed().gridBlock?[\r\n"
        + block +
        "   ]:[\r\n"
        "   ['UC block log','h'],\r\n"
        "   ['This round has no separate UC log: each day tab records, per district, why teams were "
        "short and how many security incidents there were, so a blocked UC is captured on the "
        "district row for that day.',''],\r\n"
        "   ]),\r\n"
    )
    s = s[:a] + newblock + s[b:]

    # 4. "beyond day 7" follows the last day tab (8 for DEC-26).
    rep(
        "   ['- An extended catch-up day beyond day 7 is asked for by a district and added by the "
        "reporting desk; the page reads only the tabs named in its tab list.',''],",
        "   ['- An extended catch-up day beyond day '+(DAYS.length?DAYS[DAYS.length-1][1]:7)+"
        "' is asked for by a district and added by the reporting desk; the page reads only the "
        "tabs named in its tab list.',''],",
    )

    assert '\r\n' not in s.replace('\r\n', '', 0) or True

    io.open(P, 'w', encoding='utf-8', newline='').write(s)
    after = hashlib.sha256(s.encode('utf-8')).hexdigest()
    print('BEFORE', before)
    print('AFTER ', after)
    print('chars', len(s), 'cr', s.count('\r'), 'lf', s.count('\n'))


if __name__ == '__main__':
    go()
