# Gear-up underside check renders (cloud ray caster, embree): each view twice - every node the sim draws with the gear up (P2-hidden gear
# parts out) incl. the hidden bay nodes, and the same WITHOUT the hidden bay nodes (what the candidate draws).  Pixels that differ = a
# hidden face would have been visible there (a leak): counted where the all-drawn render's first hit is a hidden-node face.  Writes per-view PNGs (left: candidate, right: difference in magenta) + json.
#   python3 render_under.py <tris pkl> <out dir> <hidden nodes comma> [px=700]
import pickle, numpy as np, trimesh, json, sys, os
from PIL import Image
PK, OUT, HID = sys.argv[1], sys.argv[2], sys.argv[3].split(','); NPX = int(sys.argv[4]) if len(sys.argv) > 4 else 700
os.makedirs(OUT, exist_ok=True)
tris = pickle.load(open(PK, 'rb'))
exec(open('vis_conv.py').read().split('names = [')[0].split('tris = pickle')[0])           # imports
P2 = {f'MLG_{p}_{s}' for s in 'LR' for p in ('ActuatorCyl', 'ActuatorRod', 'Leg', 'ShockCyl', 'ShockRod', 'SideStrutLower', 'SideStrutUpper', 'WheelIn')} | \
     {'NLG_' + p for p in ('ActuatorCyl', 'ActuatorRod', 'DLReleaseCyl', 'DLReleaseRod', 'DownlockLower', 'DownlockSprings', 'DownlockUpper', 'DragStrutLower',
                           'DragStrutUpper', 'Leg', 'Piston', 'RearDoorRod_L', 'RearDoorRod_R', 'ShearRod_L', 'ShearRod_R', 'SplitLeverInputRod_L', 'SplitLeverInputRod_R',
                           'SplitLever_L', 'SplitLever_R', 'SteerCollar', 'TorqueLinkLower', 'TorqueLinkUpper', 'Wheel_L', 'Wheel_R')}
def build(skip):
    names = [k for k in tris if not (k.upper().startswith('COLLISION') or k in P2 or k.lower().startswith('gse') or k in skip)]
    T = np.concatenate([tris[k] for k in names]).astype(np.float64); own = np.concatenate([np.full(len(tris[k]), i) for i, k in enumerate(names)])
    m = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False)
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1)[:, None], 1e-15)
    return m.ray, own, names, fn
A = build(set()); B = build(set(HID))
L = np.array([0.3, -0.8, 0.5]); L /= np.linalg.norm(L)
def shade(R, own, names, fn, O, D):
    idx = R.intersects_first(O, D); img = np.zeros((len(O), 3)); img[:] = (0.55, 0.62, 0.72); hit = idx >= 0
    n = fn[idx[hit]]; n = np.where(((n * D[hit]).sum(1) > 0)[:, None], -n, n); lam = 0.25 + 0.75 * np.abs(n @ L)
    nm = np.array(names)[own[idx[hit]]]
    base = np.full((hit.sum(), 3), 0.8); bay = np.char.find(nm.astype(str), '_00') >= 0
    base[np.char.startswith(nm.astype(str), 'mlg') | np.char.startswith(nm.astype(str), 'nlg')] = (0.85, 0.85, 0.80)
    base[np.char.startswith(nm.astype(str), 'MLG_Wheel') | np.char.startswith(nm.astype(str), 'NLG_Wheel')] = (0.15, 0.15, 0.15)
    img[hit] = base * lam[:, None]; return img, idx, own
def cam(eye, tgt, fov=40):
    f = tgt - eye; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]) if abs(f[1]) > 0.99 else np.array([0, 1.0, 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    t = np.tan(np.radians(fov) / 2); ys, xs = np.mgrid[0:NPX, 0:NPX]; sx = (xs + 0.5) / NPX * 2 - 1; sy = 1 - (ys + 0.5) / NPX * 2
    D = f + sx[..., None] * t * r + sy[..., None] * t * u; D = D.reshape(-1, 3); D /= np.linalg.norm(D, axis=1)[:, None]
    return np.tile(eye, (len(D), 1)), D
w = tris['MLG_WheelOut_L'].reshape(-1, 3); cL = np.array([(w[:, 0].min() + w[:, 0].max()) / 2, -1.25, (w[:, 2].min() + w[:, 2].max()) / 2])
cR = cL * np.array([-1, 1, 1]); cN = np.array([0.0, -1.0, 6.95])
VIEWS = {}
for tag, c in (('MLG_L', cL), ('MLG_R', cR), ('NLG', cN)):
    VL = [(0, 0, 1.6), (35, 0, 1.6), (35, 90, 1.6), (35, 180, 1.6), (35, 270, 1.6), (60, 45, 1.8), (60, 225, 1.8), (75, 0, 2.2), (75, 180, 2.2)]
    if len(sys.argv) > 5 and sys.argv[5] == 'wide':                # r3 stress views: grazing, farther, all round
        VL = [(t, a, d) for t in (50, 70, 80, 85) for a in range(0, 360, 45) for d in (2.5, 4.5)]
    for k, (tilt, az, dist) in enumerate(VL):
        a, tl = np.radians(az), np.radians(tilt); d = np.array([np.sin(tl) * np.cos(a), np.cos(tl), np.sin(tl) * np.sin(a)])   # camera below, looking up
        VIEWS['%s_%d' % (tag, k)] = (c - d * dist, c)
rep = {}
for vn, (eye, tgt) in VIEWS.items():
    O, D = cam(eye, tgt)
    ia, idxa, owna = shade(*A, O, D); ib, _, _ = shade(*B, O, D)
    # leak = the first hit WITH every node drawn is a face of a hidden node (an image diff alone also flags coincident-edge ties between
    # two BVH builds - not leaks)
    hidn = np.array([nm in HID for nm in A[2]]); diff = np.zeros(len(idxa), bool); hh = idxa >= 0; diff[hh] = hidn[owna[idxa[hh]]]
    rep[vn] = int(diff.sum())
    im = (ib.reshape(NPX, NPX, 3) * 255).clip(0, 255).astype(np.uint8); dm = im.copy(); dm[diff.reshape(NPX, NPX)] = (255, 0, 255)
    Image.fromarray(np.concatenate([im, dm], 1)).save(os.path.join(OUT, vn + '.png'))
    print(vn, 'diff px', rep[vn], flush=True)
json.dump(rep, open(os.path.join(OUT, 'render_under.json'), 'w'), indent=1); print('total diff px', sum(rep.values()))
