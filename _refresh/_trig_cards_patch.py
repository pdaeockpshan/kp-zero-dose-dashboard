# -*- coding: utf-8 -*-
"""Restyle the home control-room trigger chips into richer cards.

Keeps every hook the rest of the page relies on: .trigrow / .trigbtn / .off /
[data-trig] / inline --tc, and a .ts2 span (the MPQA intensity badge .twpc is
appended into it by renderTrigWarn).
"""
import os, sys

FILES = ['index.html', 'preview.html', os.path.join('public', 'index.html'),
         'Zero_Dose_Digitization_Dashboard.html']

OLD_CSS = '\r\n'.join([
    ".trigrow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-bottom:6px}",
    ".trigbtn{all:unset;box-sizing:border-box;cursor:pointer;position:relative;display:block;padding:11px 15px;border-radius:12px;background:#fff;border:1px solid var(--color-border-light);border-left:5px solid var(--tc);box-shadow:0 1px 4px rgba(0,0,0,.04)}",
    ".trigbtn:hover,.trigbtn:focus-visible{box-shadow:0 6px 16px rgba(0,0,0,.10)}",
    ".trigbtn.off{opacity:.62;cursor:default}.trigbtn.off:hover,.trigbtn.off:focus-visible{box-shadow:0 1px 4px rgba(0,0,0,.04)}",
    ".trigbtn b{display:block;font:800 26px/1.05 var(--font-mono);color:var(--tc);font-variant-numeric:tabular-nums}",
    ".trigbtn .tl2{display:block;font:600 12.5px/1.3 var(--font-sans);color:var(--color-text);margin-top:2px;padding-right:74px}",
    ".trigbtn .ts2{display:block;font:11.5px/1.4 var(--font-sans);color:var(--color-text-muted);margin-top:3px}",
    ".trigbtn .tgo{position:absolute;top:11px;right:12px;font:600 11px var(--font-sans);color:var(--tc)}",
])

NEW_CSS = '\r\n'.join([
    ".trigrow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-bottom:6px}",
    ".trigbtn{all:unset;box-sizing:border-box;cursor:pointer;position:relative;display:flex;flex-direction:column;gap:8px;padding:15px 16px 12px;border-radius:16px;background:#fff;background:linear-gradient(180deg,#fff 0%,color-mix(in srgb,var(--tc) 7%,#fff) 100%);border:1px solid #e6eaf0;border:1px solid color-mix(in srgb,var(--tc) 26%,#e6eaf0);box-shadow:0 2px 6px rgba(15,23,42,.06),0 1px 2px rgba(15,23,42,.05);overflow:hidden;transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}",
    ".trigbtn::before{content:'';position:absolute;top:0;bottom:0;left:0;width:5px;background:linear-gradient(180deg,var(--tc),color-mix(in srgb,var(--tc) 45%,#fff))}",
    ".trigbtn::after{content:'';position:absolute;top:-52px;right:-52px;width:150px;height:150px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--tc) 18%,transparent) 0%,transparent 70%);pointer-events:none}",
    ".trigbtn:hover,.trigbtn:focus-visible{transform:translateY(-2px);border-color:color-mix(in srgb,var(--tc) 48%,#e6eaf0);box-shadow:0 12px 26px rgba(15,23,42,.12),0 2px 6px rgba(15,23,42,.06)}",
    ".trigbtn:focus-visible{outline:2px solid var(--tc);outline-offset:2px}",
    ".trigbtn.off{background:#fbfcfd;background:linear-gradient(180deg,#fbfcfd,#f5f7f9);border:1.5px dashed #cbd5e1;box-shadow:none;cursor:default}",
    ".trigbtn.off::before{background:#cbd5e1}.trigbtn.off::after{display:none}",
    ".trigbtn.off:hover,.trigbtn.off:focus-visible{transform:none;border-color:#cbd5e1;box-shadow:none}",
    ".tbHead{display:flex;align-items:center;gap:10px;position:relative;z-index:1}",
    ".tbIc{flex:0 0 auto;width:36px;height:36px;border-radius:11px;display:flex;align-items:center;justify-content:center;color:var(--tc);background:color-mix(in srgb,var(--tc) 12%,#fff);border:1px solid #eef1f5;border:1px solid color-mix(in srgb,var(--tc) 24%,#fff)}",
    ".tbIc svg{width:19px;height:19px;display:block}",
    ".trigbtn.off .tbIc{color:#94a3b8;background:#eef2f6;border-color:#e2e8f0}",
    ".tbTtl{display:flex;align-items:center;gap:7px;flex:1;min-width:0}",
    ".tbName{font:700 13px/1.25 var(--font-sans);color:var(--color-text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}",
    ".tbPill{flex:0 0 auto;display:inline-flex;align-items:center;gap:5px;padding:3px 8px;border-radius:999px;font:800 9.5px/1.2 var(--font-sans);letter-spacing:.6px;text-transform:uppercase;color:var(--tc);background:color-mix(in srgb,var(--tc) 10%,#fff);border:1px solid color-mix(in srgb,var(--tc) 28%,#fff)}",
    ".tbPill i{width:6px;height:6px;border-radius:50%;background:currentColor;animation:tbPulse 1.9s ease-in-out infinite}",
    ".tbPill.old{color:#64748b;background:#eef2f6;border-color:#dde3ea}.tbPill.old i{display:none}",
    "@keyframes tbPulse{0%,100%{opacity:1}50%{opacity:.3}}",
    ".tbNumRow{display:flex;align-items:baseline;gap:7px;position:relative;z-index:1}",
    ".tbNum{font:800 34px/1 var(--font-mono);color:var(--tc);font-variant-numeric:tabular-nums;letter-spacing:-.5px}",
    ".tbUnit{font:600 10.5px/1 var(--font-sans);color:var(--color-text-muted);text-transform:uppercase;letter-spacing:.5px}",
    ".trigbtn.off .tbNum{color:#94a3b8}",
    ".tbBar{display:flex;height:7px;border-radius:999px;background:#edf1f5;overflow:hidden;position:relative;z-index:1}",
    ".tbBar i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,color-mix(in srgb,var(--tc) 65%,#fff),var(--tc))}",
    ".trigbtn .ts2{display:block;font:11.5px/1.35 var(--font-sans);color:var(--color-text-muted);position:relative;z-index:1}",
    ".tbFoot{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:auto;padding-top:9px;border-top:1px dashed #e6ebf1;font:600 11px/1.3 var(--font-sans);color:var(--color-text-muted);position:relative;z-index:1}",
    ".tbFoot b{color:var(--color-text);font-weight:700}",
    ".tbGo{flex:0 0 auto;display:inline-flex;align-items:center;gap:4px;color:var(--tc);font-weight:800;transition:transform .18s ease}",
    ".tbGo svg{width:12px;height:12px;display:block}",
    ".trigbtn:hover .tbGo,.trigbtn:focus-visible .tbGo{transform:translateX(3px)}",
    ".trigbtn.off .tbGo{display:none}",
    "@media (max-width:900px){.trigrow{grid-template-columns:1fr}}",
    "@media (prefers-reduced-motion:reduce){.trigbtn,.tbGo{transition:none}.tbPill i{animation:none}}",
])

OLD_CO = " const CO={mpqa:'#be123c',icm:'#b45309',admin:'#0f766e'};\r\n"
NEW_CO = OLD_CO + (
    " const IC={mpqa:'<svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M3 11v2a1 1 0 0 0 1 1h2l4 3V7L6 10H4a1 1 0 0 0-1 1Z\"/><path d=\"M14 8.5a5 5 0 0 1 0 7\"/><path d=\"M17 5.5a9 9 0 0 1 0 13\"/></svg>',"
    "icm:'<svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"6\" y=\"4\" width=\"12\" height=\"17\" rx=\"2\"/><path d=\"M9 4V3h6v1M9 10h6M9 14h6M9 18h3\"/></svg>',"
    "admin:'<svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8\"/><circle cx=\"12\" cy=\"12\" r=\"4\"/><circle cx=\"12\" cy=\"12\" r=\"1\"/></svg>',"
    "lock:'<svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"5\" y=\"10\" width=\"14\" height=\"10\" rx=\"2\"/><path d=\"M8 10V7a4 4 0 0 1 8 0v3\"/></svg>'};\r\n"
    " const GO='<svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M5 12h13M13 6l6 6-6 6\"/></svg>';\r\n"
)

OLD_OFF = '\r\n'.join([
    "  if(CUR&&t.camp!==CUR)",
    "   return '<button class=\"trigbtn off\" type=\"button\" data-trig=\"'+t.id+'\" disabled style=\"--tc:#94a3b8\" title=\"'+esc(t.l)+' — '+esc(t.camp)+', the previous campaign; left blank this round\">'+",
    "    '<span class=\"tgo\">Previous campaign</span><b>–</b>'+",
    "    '<span class=\"tl2\">'+esc(t.l)+' · flagged UCs</span>'+",
    "    '<span class=\"ts2\">'+esc(t.camp)+' · not shown this round</span></button>';",
])
NEW_OFF = '\r\n'.join([
    "  if(CUR&&t.camp!==CUR)",
    "   return '<button class=\"trigbtn off\" type=\"button\" data-trig=\"'+t.id+'\" disabled style=\"--tc:#94a3b8\" title=\"'+esc(t.l)+' — '+esc(t.camp)+', the previous campaign; left blank this round\">'+",
    "    '<span class=\"tbHead\"><span class=\"tbIc\">'+IC.lock+'</span><span class=\"tbTtl\"><span class=\"tbName\">'+esc(t.l)+'</span><span class=\"tbPill old\">Previous</span></span></span>'+",
    "    '<span class=\"tbNumRow\"><span class=\"tbNum\">–</span><span class=\"tbUnit\">flagged UCs</span></span>'+",
    "    '<span class=\"ts2\">'+esc(t.camp)+' · left blank this round</span>'+",
    "    '<span class=\"tbFoot\"><span>Previous campaign · not shown</span></span></button>';",
])

OLD_ON = '\r\n'.join([
    "  return '<button class=\"trigbtn\" type=\"button\" data-trig=\"'+t.id+'\" style=\"--tc:'+(CO[t.id]||'#0f172a')+'\" title=\"'+esc(t.rule)+' — district-wise\">'+",
    "   '<span class=\"tgo\">District table →</span><b>'+fmt(T[2])+'</b>'+",
    "   '<span class=\"tl2\">'+esc(t.l)+' · flagged UCs</span>'+",
    "   '<span class=\"ts2\">'+esc(t.camp)+' · '+(T[3]?fmt(T[3])+' feedbacked · '+fmt(pend)+' pending':'no feedback logged · '+fmt(pend)+' pending')+' · '+nD+' districts</span></button>';",
])
NEW_ON = '\r\n'.join([
    "  const pc=T[2]?Math.round(T[3]/T[2]*100):0;",
    "  return '<button class=\"trigbtn\" type=\"button\" data-trig=\"'+t.id+'\" style=\"--tc:'+(CO[t.id]||'#0f172a')+'\" title=\"'+esc(t.rule)+' — district-wise\">'+",
    "   '<span class=\"tbHead\"><span class=\"tbIc\">'+(IC[t.id]||IC.admin)+'</span><span class=\"tbTtl\"><span class=\"tbName\">'+esc(t.l)+'</span><span class=\"tbPill\"><i></i>Current</span></span></span>'+",
    "   '<span class=\"tbNumRow\"><span class=\"tbNum\">'+fmt(T[2])+'</span><span class=\"tbUnit\">flagged UCs</span></span>'+",
    "   '<span class=\"tbBar\" role=\"img\" title=\"'+fmt(T[3])+' of '+fmt(T[2])+' flagged UCs have feedback · '+pc+'%\" aria-label=\"'+fmt(T[3])+' of '+fmt(T[2])+' flagged UCs have feedback\"><i style=\"width:'+pc+'%\"></i></span>'+",
    "   '<span class=\"ts2\">'+esc(t.camp)+' · '+nD+' districts</span>'+",
    "   '<span class=\"tbFoot\"><span>'+(T[3]?fmt(T[3])+' feedbacked · <b>'+fmt(pend)+'</b> pending':'no feedback logged · <b>'+fmt(pend)+'</b> pending')+'</span><span class=\"tbGo\">District table '+GO+'</span></span></button>';",
])

for rel in FILES:
    p = os.path.join(os.getcwd(), rel)
    with open(p, encoding='utf-8', newline='') as f:
        t = f.read()
    n0 = t.count(OLD_CSS)
    n1 = t.count(OLD_CO)
    n2 = t.count(OLD_OFF)
    n3 = t.count(OLD_ON)
    print(rel, 'matches css/co/off/on =', n0, n1, n2, n3)
    if (n0, n1, n2, n3) != (1, 1, 1, 1):
        sys.exit('abort: %s does not have the expected single matches' % rel)
    t = t.replace(OLD_CSS, NEW_CSS).replace(OLD_CO, NEW_CO)
    t = t.replace(OLD_OFF, NEW_OFF).replace(OLD_ON, NEW_ON)
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(t)
    print('  written', len(t))
print('done')
