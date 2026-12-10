import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp
import srcutil

R = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P = os.path.join(R, 'index.html')

with open(os.path.join(R, '_refresh', 'out', 'trig.json'), encoding='utf-8') as f:
    trig = json.load(f)

assert trig['asof'] == '2026-12-10', trig['asof']
assert trig['u'] == 55, trig['u']
tabs = trig['t']
assert len(tabs) == 3 and [t['id'] for t in tabs] == ['mpqa', 'icm', 'admin']
assert [t['tot'][2] for t in tabs] == [55, 395, 120], [t['tot'] for t in tabs]

v = dp.Variant(P, 'index.html')
dp.assert_crlf(v)
old = json.loads(dp.get_payload(v.text, 'TRIG'))
assert old['asof'] == '2026-12-09', old['asof']

before = v.text
assert dp.swap_payload(v, 'TRIG', srcutil.dumps(trig)), 'TRIG payload unchanged'
s = v.text

new = json.loads(dp.get_payload(s, 'TRIG'))
assert new['asof'] == '2026-12-10' and new['u'] == 55
assert 'Read 09-Dec-2026' not in s and 'Read 10-Dec-2026' in s
assert '\r\n' not in s.replace('\r\n', ''), 'stray CR'
dp.assert_crlf(v)
srcutil.write_text(P, s)
print('OK patch_trig_1210 %d -> %d chars' % (len(before), len(s)))
