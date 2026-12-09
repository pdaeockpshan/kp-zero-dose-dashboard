import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch as dp
import srcutil

R = r'C:\Users\HD\Documents\kp-zero-dose-dashboard'
P = os.path.join(R, 'index.html')

with open(os.path.join(R, '_refresh', 'out', 'trig.json'), encoding='utf-8') as f:
    trig = json.load(f)

assert trig['asof'] == '2026-12-09', trig['asof']
tabs = trig['t']
assert len(tabs) == 3, len(tabs)

v = dp.Variant(P, 'index.html')
dp.assert_crlf(v)
s = v.text
before = s
assert dp.swap_payload(v, 'TRIG', srcutil.dumps(trig)), 'TRIG payload unchanged'
s = v.text

assert json.loads(dp.get_payload(s, 'TRIG'))['asof'] == '2026-12-09'
assert 'Read 08-Dec-2026' not in s
assert '\r\n' not in s.replace('\r\n', ''), 'stray CR'
srcutil.write_text(P, s)
print('OK patch_trig_1209 %d -> %d chars' % (len(before), len(s)))
