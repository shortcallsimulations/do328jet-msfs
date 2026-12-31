# spano.py <dump> <tag> <faces> [N]  render the cockpit dump from the D-CIRJ cockpit pano pose (cube faces, 90 deg) for seat comparison
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq146', '/home/claude/do328/pano']
import rend_l2 as RL
from rend_pano import cam
dump, tag, faces = sys.argv[1], sys.argv[2], sys.argv[3].split(','); N = int(sys.argv[4]) if len(sys.argv) > 4 else 1792
p = json.load(open('/home/claude/do328/pano2/pose_af2.json'))['p']
P, m, mats, Nn = RL.build(dump, r'.*(EFB|INT_EnvOccluder|CAB_Pax)', r'CKPT_WinMould|CKPT_Liner|CKPT_Lining|CKPT_SeatFleece')
COLS = json.load(open('/home/claude/do328/seat2/matcol.json'))
def s(c): return [c[0] ** (1 / 2.2), c[1] ** (1 / 2.2), c[2] ** (1 / 2.2), 1.0]
for mm in mats:
    if mm['name'] in COLS: mm['c'] = s(COLS[mm['name']][:3])
    if 'CkLiner' in mm['name']: mm['c'] = [0.80, 0.84, 0.88, 1.0]
    if 'Lit' in mm['name']: mm['hide'] = True
RL.render({'ck': (P, m, mats, Nn)}, [(cam(p, f, N), ['ck'], '/tmp/claude-0/seat2/p_%s_%s.png' % (tag, f)) for f in faces], tmp='/tmp/claude-0/seat2/glp_' + tag)
