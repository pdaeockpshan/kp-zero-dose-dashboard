import hashlib, sys

P = r"C:\Users\HD\Documents\kp-zero-dose-dashboard\index.html"
s = open(P, "r", encoding="utf-8", newline="").read()
assert "\r" not in s.replace("\r\n", ""), "lone CR"
assert s.count("\r\n") == s.count("\n"), "mixed newlines"

old = "y:2.56+(top.length+1)*0.232+0.06,w:11,h:0.26,fontFace:F,fontSize:8.4,color:GREY"
new = "y:2.56+(top.length+1)*0.232+0.02,w:11,h:0.22,fontFace:F,fontSize:8.0,color:GREY"
assert s.count(old) == 1, "anchor count %d" % s.count(old)
s2 = s.replace(old, new)

assert s2.count("\r\n") == s2.count("\n")
assert "\r" not in s2.replace("\r\n", "")

tmp = P + ".tmp"
open(tmp, "w", encoding="utf-8", newline="").write(s2)
import os
os.replace(tmp, P)
print("patched", len(s), "->", len(s2), "md5", hashlib.md5(s2.encode("utf-8")).hexdigest())
