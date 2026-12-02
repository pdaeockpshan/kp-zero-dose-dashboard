"""Campaign-aware day model in the mdep labels that the prose patch missed.

For DEC-26 every district runs 5 active + 3 catch-up = 8 days; NOV-26 keeps 3+2 and the
Peshawar/Khyber 5+2. These strings were still hard-wired to the Nov shape: the form
counter's "+ 2 catch-up", the pace-chart caption, the template header phase, the empty
scope toast, and the template day dropdown (which also needs rebuilding on a switch).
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
        assert c == n, (c, n, old[:100])
        s = s.replace(old, new, n)

    # A. form counter: catch-up days come from base - active, not a fixed 2
    rep(
        "' active + 2 catch-up'",
        "' active '+(base-mdpActD(n))+' catch-up'",
    )

    # B. pace-chart caption
    dot = '\u00b7'
    rep(
        " el('capmdp3').innerHTML='Days 1-3 are the active round for every district and days 4-5 its catch-up; '\n"
        "  +'Peshawar and Khyber run 5 active days and catch up on days 6-7. A day after that is extended '\n"
        "  +'catch-up asked for by the district, so only the districts that asked appear. A day with no report shows a gap in the line.';",
        " el('capmdp3').innerHTML=(MDC==='DEC-26'\n"
        "  ?'Days 1-5 are the active round for every district and days 6-8 its catch-up, so every district has all eight days. '\n"
        "  :'Days 1-3 are the active round for every district and days 4-5 its catch-up; Peshawar and Khyber run 5 active days and catch up on days 6-7. ')\n"
        "  +'A day after that is extended catch-up asked for by the district, so only the districts that asked appear. A day with no report shows a gap in the line.';",
    )

    # C. template header phase
    rep(
        "  const ph=d<=3?'active campaign day " + dot + " every district'\n"
        "   :d<=5?'day '+d+' " + dot + " every district (Peshawar and Khyber are still active)'\n"
        "   :d<=7?'catch-up day " + dot + " Peshawar and Khyber':'extended catch-up " + dot + " only the districts that asked for it';",
        "  const ph=MDC==='DEC-26'\n"
        "   ?(d<=5?'active campaign day " + dot + " every district'\n"
        "    :d<=8?'catch-up day " + dot + " every district':'extended catch-up " + dot + " only the districts that asked for it')\n"
        "   :(d<=3?'active campaign day " + dot + " every district'\n"
        "    :d<=5?'day '+d+' " + dot + " every district (Peshawar and Khyber are still active)'\n"
        "    :d<=7?'catch-up day " + dot + " Peshawar and Khyber':'extended catch-up " + dot + " only the districts that asked for it');",
    )

    # D. empty-scope toast: DEC's extended days start after 8, NOV's after 7
    rep(
        "+(d>7?' \u2014 an extended catch-up day needs the district to ask for it first':''));",
        "+(d>(MDC==='DEC-26'?8:7)?' \u2014 an extended catch-up day needs the district to ask for it first':''));",
    )

    # E. template day dropdown: campaign-aware labels, rebuilt on switch
    rep(
        " const td=el('mdpTplDay');\n"
        " if(td&&!td.options.length){\n"
        "  td.innerHTML=[...Array(MDP_MAXD)].map((_,i)=>{const d=i+1;\n"
        "   return '<option value=\"'+d+'\">Day '+d+(d<=5?'':'" + " " + dot + " " + "'+(d<=7?'Peshawar and Khyber':'extended'))+'</option>';}).join('');\n"
        "  td.value=String(MDD||1);}",
        " mdpTplDayFill();",
    )

    rep(
        "function mdpBind(){",
        "function mdpTplDayFill(){\n"
        " const td=el('mdpTplDay');if(!td)return;\n"
        " td.innerHTML=[...Array(MDP_MAXD)].map((_,i)=>{const d=i+1;\n"
        "  const l=d<=5?'':(MDC==='DEC-26'?(d<=8?' " + dot + " catch-up':' " + dot + " extended')\n"
        "   :(d<=7?' " + dot + " Peshawar and Khyber':' " + dot + " extended'));\n"
        "  return '<option value=\"'+d+'\">Day '+d+l+'</option>';}).join('');\n"
        " td.value=String(MDD||1);\n"
        "}\n"
        "function mdpBind(){",
    )

    rep(" MDD=0;", " MDD=0;mdpTplDayFill();")

    io.open(P, 'w', encoding='utf-8', newline='').write(s)
    after = hashlib.sha256(s.encode('utf-8')).hexdigest()
    print('BEFORE', before)
    print('AFTER ', after)
    print('chars', len(s), 'cr', s.count('\r'), 'lf', s.count('\n'))


if __name__ == '__main__':
    go()
