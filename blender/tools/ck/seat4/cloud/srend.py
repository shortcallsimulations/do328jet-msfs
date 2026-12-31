# srend.py <dump> <tag> <views> [hide_regex]  seat renders (flat colours), seats visible
import sys, re, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq146']
import rend_l2 as RL
dump, tag, views = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
HIDE = sys.argv[4] if len(sys.argv) > 4 else r'.*(EFB|INT_EnvOccluder|Rack_|CAB_Pax|FUS_)'
def V(eye, tgt, fov, w=1400, h=1100, up=(0, 0, 1)):
    e = np.array(eye, float); t = np.array(tgt, float); d = t - e; d /= np.linalg.norm(d)
    u = np.array(up, float); u = u - (u @ d) * d; u /= np.linalg.norm(u)
    eye_g = RL.gb(e); return dict(eye=eye_g, at=[eye_g[i] + RL.gd(d)[i] for i in range(3)], up=RL.gd(u), fov=fov, w=w, h=h, near=0.01, far=50, bg=[0.62, 0.68, 0.72])
# captain seat centre ~ (0.47, 4.05, 2.45); F/O mirrored (x -> -x)
SC = np.array([0.47, 4.05, 2.50])
VIEWS = {
    'cFront': V(SC + [-0.05, -0.95, 0.25], SC + [0, 0, -0.05], 50),          # from forward (panel side), looking aft at the captain seat
    'cInb':   V(SC + [-0.85, -0.45, 0.30], SC + [0, 0, -0.05], 45),          # from the pedestal / F/O side
    'cAft':   V(SC + [-0.35, 0.95, 0.45], SC + [0, 0, -0.05], 45),           # from the cockpit door
    'cOut':   V(SC + [0.20, -0.70, 0.75], SC + [0, 0.05, -0.15], 55),        # high, from the outboard-forward corner (looking down)
    'cSide':  V(SC + [-1.10, 0.0, 0.05], SC + [0, 0, -0.05], 38),            # side elevation from inboard
    'pair':   V([0.0, 3.20, 2.85], [0.0, 4.10, 2.35], 60),                   # both seats from the panel
    'door':   V([-0.05, 5.15, 2.75], [0.0, 3.90, 2.40], 55),                 # from the cockpit doorway
    'obs':    V([-0.30, 4.30, 2.70], [0.29, 4.72, 2.45], 50),                # observer seat (LH side of the entrance)
    'iFront': V(SC + [-0.10, -1.70, 0.40], SC + [0, 0.05, 0.02], 36),          # isolated seat views
    'iQ':     V(SC + [-1.25, -1.25, 0.60], SC + [0, 0.05, 0.02], 36),
    'iSide':  V(SC + [-1.80, 0.06, 0.10], SC + [0, 0.06, 0.02], 34),
    'iBack':  V(SC + [-0.75, 1.55, 0.75], SC + [0, 0.05, 0.02], 36),
    'iTop':   V(SC + [0.0, 0.30, 1.75], SC + [0, 0.05, -0.05], 38, up=(0, -1, 0)),
    'iQo':    V(SC + [1.10, -1.25, 0.45], SC + [0, 0.05, 0.02], 36),
    'dFront': V(SC + [-0.20, -0.75, -0.05], SC + [0, -0.12, -0.33], 34),          # details
    'dInb':   V(SC + [-0.70, -0.10, -0.05], SC + [-0.17, 0.05, -0.30], 36),
    'dTop':   V(SC + [-0.35, 0.95, 0.80], SC + [0, 0.32, 0.45], 30),
    'dArm':   V(SC + [-0.55, -0.45, 0.25], SC + [-0.262, 0.08, -0.08], 34),
    'dBuck':  V(SC + [-0.05, -0.30, 0.55], SC + [0.05, -0.05, -0.22], 34),
    'pilot':  V([0.466, 4.15, 3.107], [0.466, 3.20, 2.80], 70),
    'sTop':   V(SC + [-0.45, 0.80, 0.75], SC + [0, 0.36, 0.46], 22),
    'sTop2':  V(SC + [-0.70, 0.20, 0.55], SC + [0, 0.36, 0.46], 20),
    'oStow':  V([-0.10, 4.45, 2.45], [0.29, 4.72, 2.10], 50),
    'oStow2': V([0.05, 4.95, 2.30], [0.30, 4.72, 2.10], 50),
}
P, m, mats, N = RL.build(dump, HIDE, r'CKPT_WinMould|CKPT_Liner|CKPT_Lining|CKPT_SeatFleece')
def s(c): return [c[0] ** (1 / 2.2), c[1] ** (1 / 2.2), c[2] ** (1 / 2.2), 1.0]
COLS = json.load(open('/home/claude/do328/seat2/matcol.json')) if __import__('os').path.exists('/home/claude/do328/seat2/matcol.json') else {}
for mm in mats:
    if 'CkLiner' in mm['name']: mm['c'] = [0.80, 0.84, 0.88, 1.0]
    if mm['name'] in COLS: mm['c'] = s(COLS[mm['name']][:3])
    if mm['name'].startswith('M_OH_Lit') or 'Lit' in mm['name']: mm['hide'] = True
jobs = [(VIEWS[k], ['ck'], '/tmp/claude-0/seat2/%s_%s.png' % (tag, k)) for k in views]
__import__('os').makedirs('/tmp/claude-0/seat2', exist_ok=True)
RL.render({'ck': (P, m, mats, N)}, jobs, tmp='/tmp/claude-0/seat2/gl_' + tag)
