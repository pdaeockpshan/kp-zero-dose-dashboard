// Offline harness for the weekly MSRM surveillance deck. Renders against the real payloads.
const fs = require('fs'), path = require('path'), vm = require('vm');
const SRC = path.join(__dirname, '..', 'index.html');
const H = fs.readFileSync(SRC, 'utf8');
const lines = H.split('\r\n');

function lineWith(prefix) {
  const i = lines.findIndex(l => l.indexOf(prefix) === 0);
  if (i < 0) throw new Error('missing line ' + prefix);
  return lines[i];
}
function between(a, b) {
  const i = H.indexOf(a), j = H.indexOf(b, i);
  if (i < 0 || j < 0) throw new Error('missing span ' + a + ' .. ' + b);
  return H.slice(i, j);
}

const slides = [], problems = [];
class Shape { constructor(o) { Object.assign(this, o); } }
class Table { constructor(rows, o) { this.rows = rows; this.o = o; }
  get nrows() { return this.rows.length; } get ncols() { return this.rows[0].length; } }
class Chart { constructor(type, data, o) { this.type = type; this.data = data; this.o = o; } }
class Slide {
  constructor(n) { this.n = n; this.items = []; this.bg = null; this.charts = []; this.tables = []; this.texts = []; }
  set background(v) { this.bg = v.color; }
  addShape(t, o) { this.items.push(['shape', o]); }
  addText(t, o) {
    this.items.push(['text', o]);
    const flat = Array.isArray(t) ? t.map(x => x.text).join(' ') : String(t);
    this.texts.push({ t: flat, o });
  }
  addTable(rows, o) { this.items.push(['table', o]); this.tables.push(new Table(rows, o)); }
  addChart(type, data, o) { this.items.push(['chart', o]); this.charts.push(new Chart(type, data, o)); }
}
class FakePPTX {
  constructor() { this.ShapeType = { rect: 'rect', line: 'line' }; this.ChartType = { bar: 'bar', line: 'line' }; }
  addSlide() { const s = new Slide(slides.length + 1); slides.push(s); return s; }
}

const ctx = {
  console,
  fmt: n => Number(n).toLocaleString('en-US'),
  el: () => null,
  msrmSel: () => { },
  MSRMV: process.env.SCOPE || '',
  D2DV: {},
  document: { getElementById: () => null },
  setTimeout, Date, Math, Object, Array, JSON, String, Number, Promise, Set, Error
};
ctx.FakePPTX = FakePPTX;
ctx.window = ctx;
vm.createContext(ctx);

const data = [
  lineWith('const WPV = '),
  lineWith('const AMETA = '),
  lineWith('const AFPD = '),
  lineWith('const SURVW = '),
  lineWith('const ESD = '),
  lineWith('const WMETA = '),
  lineWith('const DNAME='),
  lineWith("const SVWK="),
  between('function svwSum(', '\r\nfunction svwMon('),
  between('function svwMon(', '\r\nlet WPVMSC=')
].join('\r\n');
vm.runInContext(data, ctx, { filename: 'payloads' });
vm.runInContext(between('function msrmCollect(', '\r\nasync function runMSRM('), ctx, { filename: 'msrm' });

let X, pptx;
try {
  X = vm.runInContext('var X=msrmCollect(); X', ctx);
  pptx = vm.runInContext('renderMSRM(FakePPTX, X)', ctx);
} catch (e) { console.log('RENDER_FAIL', e && e.stack); process.exit(1); }

console.log('slides', slides.length, '| collect asof', X.asof, 'llasof', X.llasof, 'sc', X.SC.key, 'ds', X.SC.ds.length);
slides.forEach(s => {
  const t = s.texts.find(x => x.o && x.o.fontSize === 24);
  const tag = s.n === 1 ? '[cover]' : (t ? t.t : '(no title)');
  console.log(String(s.n).padStart(2), tag, '| texts', s.texts.length, 'tables', s.tables.length, 'charts', s.charts.length);
});

slides.forEach(s => s.tables.forEach((tb, i) => {
  const o = tb.o, rh = o.rowH || [0.3];
  const h = Array.isArray(rh) ? rh.reduce((a, b) => a + b, 0) : o.rowH * tb.nrows;
  const bottom = (o.y || 0) + h;
  if (bottom > 6.95) problems.push('S' + s.n + ' table' + i + ' bottom ' + bottom.toFixed(2));
  tb.rows.forEach((r, ri) => { if (r.length !== tb.ncols) problems.push('S' + s.n + ' table' + i + ' row' + ri + ' cols ' + r.length + '/' + tb.ncols); });
  if (o.colW && Math.abs(o.colW.reduce((a, b) => a + b, 0) - o.w) > 0.02) problems.push('S' + s.n + ' table' + i + ' colW ' + o.colW.reduce((a, b) => a + b, 0) + ' vs w ' + o.w);
}));
slides.forEach(s => s.texts.forEach(t => {
  const o = t.o || {};
  if ((o.x || 0) + (o.w || 0) > 13.45) problems.push('S' + s.n + ' text overflows right: ' + t.t.slice(0, 40));
  if ((o.y || 0) + (o.h || 0) > 7.42) problems.push('S' + s.n + ' text below footer: ' + t.t.slice(0, 40));
  if (o.fontSize && o.h && !o.valign && o.h * 72 < o.fontSize * 1.05) problems.push('S' + s.n + ' textbox too short for ' + o.fontSize + 'pt: ' + t.t.slice(0, 40));
}));

console.log('\nCOVER');
slides[0].texts.forEach(t => console.log('  ', t.t));
console.log('\nMSGS');
vm.runInContext('msrmMsgs(msrmCollect())', ctx).forEach((m, i) => console.log('  ' + (i + 1) + '.', m));
const det = slides.find(s => s.texts.some(t => t.t.indexOf('Polio detection') === 0));
if (det) {
  console.log('\nSLIDE', det.n, 'KPI strip');
  det.texts.filter(t => t.o && t.o.fontSize === 9 && t.o.bold).forEach(t => console.log('  ', t.t));
  det.texts.filter(t => t.o && (t.o.fontSize === 22 || t.o.fontSize === 18)).forEach(t => console.log('   v', t.t));
  det.tables.forEach((tb, i) => {
    console.log('  table' + i, JSON.stringify(tb.rows.map(r => r.map(c => c.text))));
    console.log('   geom y', tb.o.y, 'w', tb.o.w, 'cols', tb.o.colW, 'rows', tb.rows.length);
  });
  det.texts.filter(t => t.o && t.o.italic).forEach(t => console.log('  note:', t.t));
}
const act = slides.find(s => s.texts.some(t => t.t === 'Recommended actions'));
console.log('\nACTIONS');
if (act) act.texts.filter(t => t.o && t.o.fontSize >= 14 && t.t.length > 20).forEach(t => console.log('  -', t.t.slice(0, 200)));
console.log('problems', problems.length);
problems.forEach(p => console.log('  !', p));
