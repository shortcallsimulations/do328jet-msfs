# v1.99TR Exterior.xml: the simplified under-cowl parts now fit in ONE static chunk per side, so the exporter no longer writes
# undercowl_l_01 / undercowl_r_01 - their two visibility components are removed (the _00 ones keep the same cowl / oil-door code).
#   python3 xml_tr.py <deployed Exterior.xml> <out>
import sys, re, hashlib
src, dst = sys.argv[1:3]; b = open(src, 'rb').read(); t = b.decode('utf-8')
assert '\r\n' in t
out = t
for side in 'lr':
    pat = re.compile(r'\t\t<Component ID="undercowl_%s_01_Vis" Node="undercowl_%s_01">\r\n(?:.*?\r\n)*?\t\t</Component>\r\n' % (side, side))
    m = list(pat.finditer(out)); assert len(m) == 1, (side, len(m)); blk = m[0].group(0)
    assert blk.count('<Component') == 1 and 'Visibility' in blk
    out = out.replace(blk, '\t\t<!-- v1.99TR (2026-11-29): undercowl_%s_01 no longer exists (simplified under-cowl parts fit in undercowl_%s_00) -->\r\n' % (side, side))
assert 'undercowl_l_01' not in out.replace('undercowl_l_01 no longer', '') and 'undercowl_r_01' not in out.replace('undercowl_r_01 no longer', '')
open(dst, 'wb').write(out.encode('utf-8')); print(hashlib.md5(b).hexdigest()[:8], '->', hashlib.md5(out.encode('utf-8')).hexdigest()[:8], len(t.splitlines()), '->', len(out.splitlines()))
