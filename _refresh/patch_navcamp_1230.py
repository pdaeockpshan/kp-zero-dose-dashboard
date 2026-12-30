r"""
Regroup the Campaign navigation into named group buttons (30-Dec-2026).

The owner asked for the Campaign menu to stop reading as three ad-hoc buckets
("Plan & prepare", "Run & review") and instead carry the phases of a round as
named groups:

  * Approved resource & micro plan  -> every micro plan register (today: NID Dec-26)
  * Pre-campaign                    -> pre-campaign readiness and its siblings
  * Intra-campaign                  -> ops, morning deployment, daily analysis, evening review

Three surfaces carry the campaign navigation in index.html, and all three were
flat or inconsistent before this patch:

  1. const TNM  - the top-nav sheet. tnBuild() turns every cols[] entry into a
     .tncol column, so a group is a column header with the tabs underneath.
  2. nav.navsrc - the source rail (the fallback when tnInit() cannot run).
     It uses .nsub dividers for sub-groups already (PEI Synergy does).
  3. #p-hcamp .hubchips - the campaign overview pane's jump strip, which listed
     9 of 16 destinations and gave no phase at all.

tnBuild() asserts that every rail .tab is mapped exactly once and throws
'missing tab' / 'tab mapped twice' / 'tabs left in rail' otherwise, so the six
groups below cover all 16 campaign tab ids with no duplicates.

The rail buttons are re-emitted verbatim from the parsed originals - only their
order changes and .nsub dividers are inserted - so no badge id or label text can
drift.

hubBadges()/navHdr() write the .nhv value into the FIRST .sidenav .ngrp.hc .nhv.
Splitting .ngrp.hc from 3 columns into 6 keeps that true, but the first column is
now "Overview" instead of "Plan & prepare"; the focus badge belongs there, so the
behaviour is accepted rather than re-plumbed.
"""
import io
import re
import sys

PATH = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"

GROUPS = [
    ("Overview", ["hcamp", "cind"]),
    ("Approved resource & micro plan", ["nid"]),
    ("Pre-campaign", ["cpre", "pcra", "fipv"]),
    ("Intra-campaign", ["cicm", "mdep", "cday", "er"]),
    ("Post-campaign", ["cpost", "c3"]),
    ("Risk & records", ["hrd", "hrat", "mis", "ch"]),
]

OLD_TNM = """ {k:'camp',ic:'flag',lb:'Campaign',c:'#c2410c',cols:[
  {h:'Plan & prepare',g:'hc',ids:['hcamp','cind','cpre','pcra','nid','fipv']},
  {h:'Run & review',g:'hc',ids:['cicm','mdep','cday','er','cpost','c3']},
  {h:'Risk & records',g:'hc',ids:['hrd','hrat','mis','ch']}]},
"""

NEW_TNM = """ {k:'camp',ic:'flag',lb:'Campaign',c:'#c2410c',cols:[
  {h:'Overview',g:'hc',ids:['hcamp','cind']},
  {h:'Approved resource & micro plan',g:'hc',ids:['nid']},
  {h:'Pre-campaign',g:'hc',ids:['cpre','pcra','fipv']},
  {h:'Intra-campaign',g:'hc',ids:['cicm','mdep','cday','er']},
  {h:'Post-campaign',g:'hc',ids:['cpost','c3']},
  {h:'Risk & records',g:'hc',ids:['hrd','hrat','mis','ch']}]},
"""

OLD_CHIPS = ('<div class="hubchips"><button data-hl="cind">Campaign indicators (one plate)</button>'
             '<button data-hl="hrd">High-risk district focus</button><button data-hl="hrat">HRA compilation</button>'
             '<button data-hl="cpre">Pre-campaign</button><button data-hl="cicm">Intra-campaign ops</button>'
             '<button data-hl="mdep">Morning deployment</button><button data-hl="cpost">Post-campaign analysis</button>'
             '<button data-hl="mis">Missed children & refusals</button>'
             '<button data-hl="present">\u25b6 Post-campaign review presentation</button></div>')

CHIPS = [
    ("Overview", [("cind", "Campaign indicators (one plate)")]),
    ("Approved resource & micro plan", [("nid", "NID Dec-26 resource micro-plan")]),
    ("Pre-campaign", [("cpre", "Pre-campaign (as filed)"),
                      ("pcra", "Pre-campaign readiness (all rounds)"),
                      ("fipv", "fIPV Peshawar &amp; Khyber")]),
    ("Intra-campaign", [("cicm", "Intra-campaign ops"),
                        ("mdep", "Morning deployment"),
                        ("cday", "Daily analysis"),
                        ("er", "Evening review")]),
    ("Post-campaign", [("cpost", "Post-campaign analysis"),
                       ("c3", "Comparison &amp; monitoring")]),
    ("Risk & records", [("hrd", "High-risk district focus"),
                        ("hrat", "HRA compilation"),
                        ("mis", "Missed children &amp; refusals"),
                        ("ch", "Campaign history 2017&ndash;26")]),
    ("Presentations", [("present", "\u25b6 Post-campaign review presentation")]),
]

NEW_CHIPS = ('<div class="hubchips">'
             + ''.join('<span class="hcg">%s</span>%s' % (g, ''.join(
                 '<button data-hl="%s">%s</button>' % (t, lb) for t, lb in items))
                 for g, items in CHIPS)
             + '</div>')

OLD_CSS = ('.hubchips button:hover,.hubchips button:focus-visible{'
           'background:color-mix(in srgb,var(--tc) 10%,#fff)}')
NEW_CSS = OLD_CSS + """
.hubchips .hcg{align-self:center;font:700 9.5px var(--font-mono);letter-spacing:.06em;
 text-transform:uppercase;color:var(--tc,#c2410c);opacity:.72;padding:0 2px 0 8px;
 border-left:1px dashed color-mix(in srgb,var(--tc,#c2410c) 38%,#e5e7eb)}
.hubchips .hcg:first-child{border-left:0;padding-left:0}"""

OLD_ICO = ",cind:'sliders',mdep:'sun',cday:'sliders',"
NEW_ICO = (",cind:'sliders',hcamp:'flag',cpre:'clock',pcra:'check',cicm:'play',"
           "cpost:'trend',hrd:'alert',hrat:'shield',mdep:'sun',cday:'sliders',")

RAIL_START = '<div class="ngrp hc"><div class="nhd">Campaigns</div>'


def swap(s, old, new, label, count=1):
    n = s.count(old)
    assert n == count, "anchor %s found %d times (want %d)" % (label, n, count)
    return s.replace(old, new, count)


def rebuild_rail(s):
    """Re-order the campaign rail buttons per GROUPS, keeping each button markup intact."""
    a = s.index(RAIL_START)
    b = s.index("\n  </div>", a)
    block = s[a:b + len("\n  </div>")]
    buttons = dict()
    for m in re.finditer(r'<button class="tab" data-tab="([a-z0-9]+)">.*?</button>', block):
        buttons[m.group(1)] = m.group(0)
    want = [t for _, ids in GROUPS for t in ids]
    assert len(want) == len(set(want)), "duplicate tab id in GROUPS"
    missing = [t for t in want if t not in buttons]
    assert not missing, "rail has no button for %s" % missing
    extra = [t for t in buttons if t not in want]
    assert not extra, "rail campaign tab %s is not mapped into the new groups" % extra
    out = [RAIL_START]
    for gname, ids in GROUPS:
        out.append('\n   <div class="nsub">%s</div>' % gname.replace("&", "&amp;"))
        for t in ids:
            out.append("\n   " + buttons[t])
    out.append("\n  </div>")
    return s[:a] + "".join(out) + s[b + len("\n  </div>"):], len(want)


def main():
    raw = io.open(PATH, "r", encoding="utf-8", newline="").read()
    assert raw.count("\r\n") == raw.count("\n"), "file has lone LF before patching"
    s = raw.replace("\r\n", "\n")

    s = swap(s, OLD_TNM, NEW_TNM, "TNM camp columns")
    s, ntabs = rebuild_rail(s)
    s = swap(s, OLD_CHIPS, NEW_CHIPS, "p-hcamp hub chips")
    s = swap(s, OLD_CSS, NEW_CSS, "hubchips CSS")
    s = swap(s, OLD_ICO, NEW_ICO, "TABICO campaign icons")

    # the sheet must still cover every campaign tab exactly once
    blk = s[s.index("{k:'camp',ic:'flag'"):s.index("{k:'surv',ic:'shield'")]
    ids = re.findall(r"ids:\[([^\]]*)\]", blk)
    flat = [x.strip().strip("'") for grp in ids for x in grp.split(",")]
    assert len(flat) == ntabs == 16, "camp menu maps %s ids, rail has %s" % (len(flat), ntabs)
    assert len(set(flat)) == 16, "camp menu maps a tab twice"
    assert s.count('class="hcg"') == len(CHIPS), "hub chip captions missing"
    for t in flat:
        assert t in s, "tab id %s vanished" % t

    out = s.replace("\n", "\r\n")
    io.open(PATH, "w", encoding="utf-8", newline="").write(out)
    print("campaign groups: %d columns, %d tabs mapped, %d hub chips groups"
          % (len(GROUPS), ntabs, len(CHIPS)))
    print("chars %d -> %d, CR %d" % (len(raw), len(out), out.count("\r")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
