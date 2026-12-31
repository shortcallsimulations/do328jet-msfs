# Seam hunt: dense camera sweep round each bay on the EMULATED split (tris_emu pkl: <bay>_VIS + rest <bay>); every pixel whose first hit is a
# REST face = a hidden face that would be seen -> its original bay triangle id.  Output: json {tag: {'bay', 'ids'}} (original glTF ids).
#   python3 seam_hunt.py <emu pkl> <out json> <sets used for the emu split ...>
import pickle, numpy as np, trimesh, json, sys, collections
EMU, OUTJ = sys.argv[1], sys.argv[2]; SETS = sys.argv[3:]; K = 2
tris = pickle.load(open(EMU, 'rb')); orig = pickle.load(open('tris_T0.00.pkl', 'rb')); S = [json.load(open(f)) for f in SETS]
P2 = {f'MLG_{p}_{s}' for s in 'LR' for p in ('ActuatorCyl', 'ActuatorRod', 'Leg', 'ShockCyl', 'ShockRod', 'SideStrutLower', 'SideStrutUpper', 'WheelIn')} | \
     {'NLG_' + p for p in ('ActuatorCyl', 'ActuatorRod', 'DLReleaseCyl', 'DLReleaseRod', 'DownlockLower', 'DownlockSprings', 'DownlockUpper', 'DragStrutLower',
                           'DragStrutUpper', 'Leg', 'Piston', 'RearDoorRod_L', 'RearDoorRod_R', 'ShearRod_L', 'ShearRod_R', 'SplitLeverInputRod_L', 'SplitLeverInputRod_R',
                           'SplitLever_L', 'SplitLever_R', 'SteerCollar', 'TorqueLinkLower', 'TorqueLinkUpper', 'Wheel_L', 'Wheel_R')}
names = [k for k in tris if not (k.upper().startswith('COLLISION') or k in P2 or k.lower().startswith('gse'))]
T = np.concatenate([tris[k] for k in names]).astype(np.float64); own = np.concatenate([np.full(len(tris[k]), i) for i, k in enumerate(names)])
st = {k: int(np.nonzero(own == i)[0][0]) for i, k in enumerate(names)}
R = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False).ray
rng = np.random.default_rng(int(1e6 * (len(SETS) + 0.5)) % 99991 + 4242)
# rest index -> original id (same rule as emu_split.py)
RESTMAP = {}
for tag in ('MLG_L', 'MLG_R', 'NLG'):
    bay = S[0][tag]['bay']; bt = orig[bay]
    key = np.round(bt.reshape(-1, 3).astype(np.float64) / 1e-5).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    v2f = collections.defaultdict(list)
    for f, vs in enumerate(vid):
        for v in vs: v2f[v].append(f)
    cur = set().union(*[set(s[tag]['ids']) for s in S])
    for _ in range(K):
        vs = {v for f in cur for v in vid[f]}; cur |= {f for v in vs for f in v2f[v]}
    m = np.zeros(len(bt), bool); m[sorted(cur)] = True; RESTMAP[tag] = (bay, np.nonzero(~m)[0])
    assert len(tris[bay]) == (~m).sum()
NPX = 600; FOV = 40
def fib(n):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
DIRS = fib(96)
def outside(p):                                     # as vis_conv: >= 20 % of 96 directions escape, nothing of the aircraft below
    hit = R.intersects_any(np.tile(p, (len(DIRS), 1)), DIRS)
    return (1 - hit.mean()) >= 0.20 and not R.intersects_any(p[None], np.array([[0.0, -1.0, 0.0]]))[0]
SKIP = collections.Counter()
def cam(eye, tgt):
    f = tgt - eye; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]) if abs(f[1]) > 0.99 else np.array([0, 1.0, 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    t = np.tan(np.radians(FOV) / 2); ys, xs = np.mgrid[0:NPX, 0:NPX]; jx, jy = rng.random(2)
    sx = (xs + jx) / NPX * 2 - 1; sy = 1 - (ys + jy) / NPX * 2
    D = f + sx[..., None] * t * r + sy[..., None] * t * u; D = D.reshape(-1, 3); D /= np.linalg.norm(D, axis=1)[:, None]
    return np.tile(eye, (len(D), 1)), D
w = orig['MLG_WheelOut_L'].reshape(-1, 3); cL = np.array([(w[:, 0].min() + w[:, 0].max()) / 2, -1.25, (w[:, 2].min() + w[:, 2].max()) / 2])
CEN = {'MLG_L': cL, 'MLG_R': cL * np.array([-1, 1, 1]), 'NLG': np.array([0.0, -1.0, 6.95])}
out = {}
for tag in ('MLG_L', 'MLG_R', 'NLG'):
    bay, rmap = RESTMAP[tag]; s0 = st[bay]; n0 = len(tris[bay]); found = collections.Counter(); nv = 0
    for tilt in (30, 48, 60, 69, 75, 80, 84, 88):
        for az in range(0, 360, 15):
            for dist in (1.8, 3.0, 5.0):
                a, tl = np.radians(az + rng.uniform(-5, 5)), np.radians(tilt + rng.uniform(-2, 2)); d = np.array([np.sin(tl) * np.cos(a), np.cos(tl), np.sin(tl) * np.sin(a)])
                tgt = CEN[tag] + rng.uniform(-0.25, 0.25, 3) * np.array([1, 0.3, 1])
                if not outside(tgt - d * dist): SKIP[tag] += 1; continue          # camera inside the aircraft
                O, D = cam(tgt - d * dist, tgt)
                idx = R.intersects_first(O, D); h = idx[(idx >= s0) & (idx < s0 + n0)] - s0
                for f in rmap[h]: found[int(f)] += 1
                nv += 1
    out[tag] = {'bay': bay, 'ids': sorted(found), 'counts': [found[i] for i in sorted(found)], 'views': nv, 'skipped_inside': SKIP[tag]}
    print(tag, 'skipped (inside)', SKIP[tag], 'views', nv, 'hidden faces seen', len(found), 'pixels', sum(found.values()), flush=True)
json.dump(out, open(OUTJ, 'w'))
