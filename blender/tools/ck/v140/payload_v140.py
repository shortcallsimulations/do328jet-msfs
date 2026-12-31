# v1.40 payload (2026-10-27): ceiling r1 (hatch panel, dome light) + overhead side trim r2d + reading light r14 (lining reshaped round
#   the lamp and back to the wall, 2LA455453-style lamp) + visor rail r2 (one smooth rail where the pano shows it; visor group moved onto it).
#   the author: "Go ahead and build" (2026-10-27, on the r14 sheet).
import sys, os, json, hashlib, numpy as np
os.environ['RL_SRC'] = '/tmp/claude-0/v140/ck_v140base.npz'; os.environ['H_LIP'] = '0.035'
sys.path[:0] = ['/home/claude/do328/rl', '/home/claude/do328/rail', '/home/claude/do328/ceil', '/home/claude/do328/pano2']
import rl14
M, B = rl14.M, rl14.B
TAG = 'v1.40 (2026-10-27): '
def r7(a): return np.round(np.asarray(a, float), 7).tolist()
def bm_json(Mm, mats, mi=0):
    return {'verts': r7(Mm.V), 'faces': [list(map(int, f)) for f in Mm.F], 'fmat': [mi] * len(Mm.F), 'mats': mats}
def merge(parts, mats):
    V, F, FM = [], [], []
    for j, k in parts:
        off = len(V); V += j['verts']; F += [[i + off for i in f] for f in j['faces']]; FM += [k] * len(j['faces'])
    return {'verts': V, 'faces': F, 'fmat': FM, 'mats': mats}
def mirror(j):
    o = dict(j); o['verts'] = [[-x, y, z] for x, y, z in j['verts']]; o['faces'] = [f[::-1] for f in j['faces']]; return o
P = {'tag': TAG}
# ---------------------------------------------------------------- 1 lining patch (reading light r14)
REP = json.load(open('/home/claude/do328/rl/v140b_report.json'))
L = np.load('/tmp/claude-0/r13/v140b_liner.npz'); Vp, Fp, sel = L['V'], L['F'], L['sel']
D = np.load('/mnt/user-data/uploads/do328jet/_stage/v140/liner_lt.npz'); co = D['co'].astype(float); tri = D['tri']
BOX = (-1.40, 1.40, 2.20, 5.40, 1.60, 3.80)
inb = (co[:, 0] > BOX[0]) & (co[:, 0] < BOX[1]) & (co[:, 1] > BOX[2]) & (co[:, 1] < BOX[3]) & (co[:, 2] > BOX[4]) & (co[:, 2] < BOX[5])
dmap = np.where(inb[tri].any(1))[0]
TB = M._TL                                                     # base dump liner (= main v1.39)
assert len(dmap) == len(TB) and np.abs(co[tri[dmap]] - TB).max() < 1e-6
lt = dmap[sel]
P['liner'] = {'del_lt': lt.tolist(), 'del_xyz': r7(TB[sel].reshape(-1, 9)), 'V': r7(Vp), 'F': Fp.tolist(), 'weld_tol': 3e-6,
              'note': 'reading light r14: lining re-meshed round the lamps (lip + panel bulge back to the wall + pocket), smooth base'}
# ---------------------------------------------------------------- 2 lamp objects
PC, PR, aim = np.array(REP['PC']), REP['PR'], np.array(REP['aim'])
Mk, Mt, Ml, Mg, Mc, lensc, a2 = rl14.barrel(PC, PR, aim)
n0 = B.liner_n(PC[0], PC[1]); Md = M.dome(PC, PR, n0)
u = np.cross(aim, [0, 1.0, 0]); u /= np.linalg.norm(u); v = np.cross(aim, u)
O = PC + aim * (PR - 0.004)
RL = np.c_[u, v, aim]; Mx = np.diag([-1.0, 1, 1]); RR = np.c_[-Mx @ u, Mx @ v, Mx @ aim]; OR = Mx @ O
knobW = merge([(bm_json(Mk, None), 0), (bm_json(Mt, None), 1)], ['M_PM_SpotBlack', 'M_OH_KnobLine'])
body = merge([(bm_json(Md, None), 0), (bm_json(Mg, None), 1)], ['M_CkLiner', 'M_GS_FloodLens'])
lit = merge([(bm_json(Ml, None), 0)], ['M_OH_LitW']); clk = merge([(bm_json(Mc, None), 0)], ['M_OH_Click'])
P['readlt'] = {}
for sd in 'LR':
    W = knobW if sd == 'L' else mirror(knobW); Rm, Om = (RL, O) if sd == 'L' else (RR, OR)
    loc = ((np.array(W['verts']) - Om) @ Rm).tolist()
    mw = np.eye(4); mw[:3, :3] = Rm; mw[:3, 3] = Om
    P['readlt'][sd] = {
        'CKPT_ReadLt_%s' % sd: dict(body if sd == 'L' else mirror(body), sharp_deg=80.0),
        'CKPT_ReadLt_%s_Knob' % sd: dict(W, verts=r7(loc), matrix_world=mw.tolist(), sharp_deg=50.0),
        'CKPT_ReadLt_%s_Lit' % sd: dict(lit if sd == 'L' else mirror(lit), sharp_deg=80.0),
        'CKPT_ReadLt_%s_Click' % sd: dict(clk if sd == 'L' else mirror(clk), sharp_deg=80.0)}
P['readlt_light'] = REP['light']; P['readlt_aim'] = REP['aim']
# ---------------------------------------------------------------- 3 visor rail r2 + visor group shift
RJ = {j['name']: j for j in json.load(open('/home/claude/do328/rail/rail2_payload_raw.json'))['add']}
P['rail'] = {n: dict(verts=r7(j['verts']), faces=j['faces'], fmat=j.get('fmat') or [0] * len(j['faces']), mats=j['mats'], sharp_deg=45.0) for n, j in RJ.items()}
Dv = np.array(json.load(open('/home/claude/do328/rail/visor_shift.json'))['delta'])
P['visor'] = {'L': r7(Dv), 'R': r7(Dv * [-1, 1, 1])}
# ---------------------------------------------------------------- 4 overhead side trim r2d
FJ = {j['name']: j for j in json.load(open('/home/claude/do328/fair/fair4_payload_raw.json'))['add']}
P['trim'] = {n: dict(verts=r7(j['verts']), faces=j['faces'], fmat=j.get('fmat') or [0] * len(j['faces']), mats=j['mats'], sharp_deg=j.get('sharp_deg', 50.0)) for n, j in FJ.items()}
# ---------------------------------------------------------------- 5 ceiling r1: hatch panel + dome light
CJ = json.load(open('/home/claude/do328/ceil/ceil1_payload_raw.json'))
import ceil2
from matplotlib.path import Path
Th = ceil2.T('CKPT_HatchLining'); Pc = Path(ceil2.COV); Vh = Th.reshape(-1, 3)
ins = (Pc.contains_points(Vh[:, :2], radius=0.0012) | Pc.contains_points(Vh[:, :2], radius=-0.0012)).reshape(-1, 3).all(1)
grp = np.where(ins & (Th[:, :, 2] >= 3.6499).all(1))[0]
assert len(grp) == CJ['hatch']['n_cover_tris']
P['hatch'] = {'cover_polys': grp.tolist(), 'cover_xyz': r7(Th[grp].reshape(-1, 9)), 'dz': CJ['hatch']['dz_cover'], 'n_polys': int(len(Th)),
              'add': dict(CJ['hatch']['add'], verts=r7(CJ['hatch']['add']['verts'])), 'weld_tol': 3e-5}
dd = CJ['dome']
P['dome'] = {'CKPT_DomeLt': dict(verts=r7(dd['diffuser']['verts']), faces=dd['diffuser']['faces'], fmat=dd['diffuser'].get('fmat') or [0] * len(dd['diffuser']['faces']), mats=dd['diffuser']['mats'], sharp_deg=30.0),
             'CKPT_DomeLt_Lit': dict(verts=r7(dd['lit']['verts']), faces=dd['lit']['faces'], fmat=dd['lit'].get('fmat') or [0] * len(dd['lit']['faces']), mats=dd['lit']['mats'], sharp_deg=30.0),
             'light': dd['light']}
# ---------------------------------------------------------------- closed meshes outward (BM.orient(eye) flips closed tubes inside-out)
def vol(j):
    V = np.array(j['verts']); F = j['faces']; s_ = 0.0
    for f in F:
        for q in range(1, len(f) - 1): s_ += np.dot(V[f[0]], np.cross(V[f[q]], V[f[q + 1]]))
    return s_ / 6
FLIP = {}
for n, j in list(P['rail'].items()) + [(k, v) for sd in P['readlt'].values() for k, v in sd.items() if k.endswith('_Click')]:
    v0 = vol(j)
    if v0 < 0: j['faces'] = [f[::-1] for f in j['faces']]
    FLIP[n] = [v0, vol(j)]
P['orient_fix'] = FLIP
s = json.dumps(P); open('/home/claude/do328/v140/v140_payload.json', 'w').write(s)
print('orient', {k: [round(a, 7) for a in v] for k, v in FLIP.items()}); print('payload', hashlib.md5(s.encode()).hexdigest()[:8], len(s), 'liner del', len(lt), 'patch V/F', len(Vp), len(Fp), 'cover', len(grp), 'aim', np.round(aim, 4), 'O', np.round(O, 4))
