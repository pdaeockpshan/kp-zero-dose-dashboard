import io, sys

IDX = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html'
BLK = r'C:\Users\HD\Documents\kp-zero-dose-dashboard\_refresh\cday_block.html'

KICK = "if(!el('cdKpis'))return;\n"
KICK_NEW = ("if(!el('cdKpis'))return;\n"
            " if(typeof mdpFeedMaybe==='function'){try{mdpFeedMaybe();}catch(e){}}\n")

US_OLD = ":'not filed at UC grain for this round')"
US_NEW = (":((typeof MDLIVE!=='undefined'&&MDLIVE&&Object.keys(MDLIVE.raw||{}).length)"
          "?'the district morning sheet is read but no district has typed its UCs-started count yet'"
          ":'waiting on the district morning sheet; it is read automatically, or open Morning deployment to read it now'))")

CAP_OLD = ("  +(CDY.mod==='all'&&isDec?' <b>Peshawar and Khyber carry their own 0\\u201310 denominators</b> \\u2014 read their rows separately; never add them into an under-5 total.':'');\n"
           "}\n")
CAP_NEW = ("  +(CDY.mod==='all'&&isDec?' <b>Peshawar and Khyber carry their own 0\\u201310 denominators</b> \\u2014 read their rows separately; never add them into an under-5 total.':'')\n"
           "  +(isDec?cdFeedSent():'');\n"
           "}\n"
           "function cdFeedSent(){const t=(typeof MDLIVE!=='undefined'&&MDLIVE&&MDLIVE.at)?new Date(MDLIVE.at):null;\n"
           " return t?' UCs started is the district morning sheet, read '+mdpPad(t.getHours())+':'+mdpPad(t.getMinutes())+' PKT.':'';}\n")

FEED_OLD = (" try{renderMDEP();renderMDPBar();}catch(e){console.error('mdep feed render',e);}\n")
FEED_NEW = (FEED_OLD +
            " if(typeof TAB!=='undefined'&&TAB==='cday'&&typeof renderCDay==='function'){try{renderCDay();}catch(e){console.error('cday feed render',e);}}\n")

def patch(path, is_master):
    with io.open(path, 'r', encoding='utf-8', newline='') as f:
        s = f.read()
    crlf = s.count('\r\n')
    lf = s.count('\n')
    assert crlf == lf, (path, crlf, lf)
    s = s.replace('\r\n', '\n')
    box = [s]

    def one(old, new, tag):
        n = box[0].count(old)
        assert n == 1, (path, tag, n)
        box[0] = box[0].replace(old, new, 1)

    one(KICK, KICK_NEW, 'kick')
    one(US_OLD, US_NEW, 'us-sub')
    one(CAP_OLD, CAP_NEW, 'cap')
    if is_master:
        one(FEED_OLD, FEED_NEW, 'feed-hook')

    assert s.count('\r\n') == 0
    out = box[0].replace('\n', '\r\n')
    assert out.count('\r\n') == out.count('\n'), (path, out.count('\r\n'), out.count('\n'))
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(out)
    print('patched', path, len(out), 'chars', out.count('\r\n'), 'crlf')

patch(IDX, True)

# The block source is LF-only; keep it that way.
with io.open(BLK, 'r', encoding='utf-8', newline='') as f:
    b = f.read()
assert '\r' not in b
box = [b]
def bone(old, new, tag):
    n = box[0].count(old)
    assert n == 1, (BLK, tag, n)
    box[0] = box[0].replace(old, new, 1)
bone(KICK, KICK_NEW, 'kick')
bone(US_OLD, US_NEW, 'us-sub')
bone(CAP_OLD, CAP_NEW, 'cap')
with io.open(BLK, 'w', encoding='utf-8', newline='') as f:
    f.write(box[0])
print('patched', BLK, len(box[0]), 'chars')
