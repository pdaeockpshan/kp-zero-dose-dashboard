"""Clamp the two deck-geometry overlaps found by measuring the real PPTX boxes.

c3 (post-campaign review): note() boxes ran past the 6.98 rule into the 7.02 footer.
daily (Campaigns -> Daily analysis): chrome title ran under the EOC chip, the
subtitle box ran onto the KPI tile labels, and the highlight band/text ran onto the
7.13 footer and page number.

Every replacement is single-line (the master is CRLF) and changes box extents only;
valign keeps all ink where it was.
"""
import io
import sys

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"

EDITS = [
    # 1. c3 note(): never let a note box reach the rule (6.98) or footer (7.02)
    (" const note=(s,t,o)=>s.addText(t,{x:o.x,y:o.y,w:o.w,h:o.h||0.6,fontFace:F,fontSize:o.fs||10.5,color:o.c||GRY,italic:o.i!==false,valign:'top'});",
     " const note=(s,t,o)=>{const y=o.y,h=Math.min(o.h||0.6,Math.max(0.18,6.94-y));s.addText(t,{x:o.x,y:y,w:o.w,h:h,fontFace:F,fontSize:o.fs||10.5,color:o.c||GRY,italic:o.i!==false,valign:'top'});};"),
    # 2. daily chrome(): title box stops short of the EOC chip at x=10.3
    ("   sl.addText(short(t,62),{x:0.35,y:0.10,w:11.6,h:0.66,fontFace:F,fontSize:22,bold:true,color:GOLD,valign:'middle'});",
     "   sl.addText(short(t,54),{x:0.35,y:0.10,w:9.75,h:0.66,fontFace:F,fontSize:22,bold:true,color:GOLD,valign:'middle'});"),
    # 3. daily chrome(): one-line subtitle box, ends above the tile labels at y+0.09
    ("   if(sub)sl.addText(short(sub,150),{x:0.35,y:0.95,w:12.63,h:0.30,fontFace:F,fontSize:10,color:GREY});",
     "   if(sub)sl.addText(short(sub,150),{x:0.35,y:0.94,w:12.63,h:0.19,fontFace:F,fontSize:10,color:GREY});"),
    # 4. daily hl(): band and text clear the 7.13 footer / page number
    ("   sl.addShape(p.ShapeType.rect,{x:0.35,y:6.30,w:12.63,h:0.95,fill:{color:SOFT},line:{color:SOFT}});",
     "   sl.addShape(p.ShapeType.rect,{x:0.35,y:6.30,w:12.63,h:0.78,fill:{color:SOFT},line:{color:SOFT}});"),
    ("   sl.addShape(p.ShapeType.rect,{x:0.35,y:6.30,w:0.06,h:0.95,fill:{color:GOLD},line:{color:GOLD}});",
     "   sl.addShape(p.ShapeType.rect,{x:0.35,y:6.30,w:0.06,h:0.78,fill:{color:GOLD},line:{color:GOLD}});"),
    ("    {x:0.52,y:6.36,w:12.35,h:0.83,fontFace:F,fontSize:9.5,valign:'middle',lineSpacingMultiple:1.05});",
     "    {x:0.52,y:6.36,w:12.35,h:0.66,fontFace:F,fontSize:9.5,valign:'middle',lineSpacingMultiple:1.05});"),
]


def main():
    s = io.open(P, encoding="utf-8", newline="").read()
    before = len(s)
    for old, new in EDITS:
        n = s.count(old)
        if n != 1:
            print("FAIL expected 1 occurrence, found %d for: %s" % (n, old[:80]))
            sys.exit(1)
        if "\r\n" in s and ("\r" in old or "\n" in old):
            print("FAIL multi-line edit on a CRLF file")
            sys.exit(1)
        s = s.replace(old, new, 1)
    crlf = s.count("\r\n")
    io.open(P, "w", encoding="utf-8", newline="").write(s)
    print("ok bytes %d -> %d crlf=%d" % (before, len(s), crlf))
    for probe in ("Math.max(0.18,6.94-y)", "short(t,54)", "h:0.78", "y:0.94,w:12.63,h:0.19"):
        print("  %-26s %d" % (probe, s.count(probe)))


if __name__ == "__main__":
    main()
