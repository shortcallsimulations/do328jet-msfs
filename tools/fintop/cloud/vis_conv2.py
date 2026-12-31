# Converged visibility of the gear bays with the gear up (deployed A2 pose T 0; occluders = the full exterior as drawn with the gear up).
# Viewers: random points round each bay that are OUTSIDE the aircraft (>= 20 % of 96 directions escape, and nothing of the aircraft below).  Each ray goes from a
# viewer to a random point on a random bay triangle (uniform per triangle, so every triangle is probed); the first hit, if it is a bay
# triangle, marks it visible.  Passes repeat until a pass adds (almost) nothing new.
import pickle, numpy as np, trimesh, json, collections, sys, time
tris = pickle.load(open('tris_T0.00.pkl', 'rb'))
HIDDEN = {f'MLG_{p}_{s}' for s in 'LR' for p in ('ActuatorCyl', 'ActuatorRod', 'Leg', 'ShockCyl', 'ShockRod', 'SideStrutLower', 'SideStrutUpper', 'WheelIn')} | \
         {'NLG_' + p for p in ('ActuatorCyl', 'ActuatorRod', 'DLReleaseCyl', 'DLReleaseRod', 'DownlockLower', 'DownlockSprings', 'DownlockUpper', 'DragStrutLower',
                               'DragStrutUpper', 'Leg', 'Piston', 'RearDoorRod_L', 'RearDoorRod_R', 'ShearRod_L', 'ShearRod_R', 'SplitLeverInputRod_L', 'SplitLeverInputRod_R',
                               'SplitLever_L', 'SplitLever_R', 'SteerCollar', 'TorqueLinkLower', 'TorqueLinkUpper', 'Wheel_L', 'Wheel_R')}
names = [k for k in tris if not (k.upper().startswith('COLLISION') or k in HIDDEN or k.lower().startswith('gse'))]
T = np.concatenate([tris[k] for k in names]).astype(np.float64); own = np.concatenate([np.full(len(tris[k]), i) for i, k in enumerate(names)])
start = {k: int(np.nonzero(own == i)[0][0]) for i, k in enumerate(names)}
t0 = time.time(); mesh = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False); R = mesh.ray
print('tris', len(T), 'nodes', len(names), flush=True)
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)
def fib(n):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
DIRS = fib(96)
def outside(P):
    n = len(P); O = np.repeat(P, len(DIRS), 0); D = np.tile(DIRS, (n, 1))
    hit = R.intersects_any(O, D)
    esc = (1 - hit.reshape(n, -1).mean(1)) >= 0.20
    down = R.intersects_any(P, np.tile([0.0, -1.0, 0.0], (n, 1)))      # a viewer with aircraft below it is inside (cabin / cockpit / bay)
    return esc & ~down
# vis_conv2 (r3 input): a much larger viewer region (the r2 candidate still leaked along the fairing door seams to viewers beside / across
# the fuselage, 2 - 4 m away): +-4.5 m laterally, 4 m below, 4.5 m fore / aft of each bay
BAYS = {'MLG_L': ('mlg_l_00', [-4.5, -4.5, -5.0], [5.0, 0.6, 4.0]), 'MLG_R': ('mlg_r_00', [-5.0, -4.5, -5.0], [4.5, 0.6, 4.0]),
        'NLG': ('nlg_00', [-4.5, -4.5, 2.5], [4.5, 0.6, 11.5])}
out = {}
for tag, (bay, lo, hi) in BAYS.items():
    lo, hi = np.array(lo), np.array(hi); bt = tris[bay].astype(np.float64); s0 = start[bay]; nb = len(bt)
    P = rng.uniform(lo, hi, (120000, 3)); ok = np.zeros(len(P), bool)
    for i in range(0, len(P), 2000): ok[i:i + 2000] = outside(P[i:i + 2000])
    V = P[ok]; print(tag, 'viewers outside', len(V), 'of', len(P), round(time.time() - t0), flush=True)
    seen = collections.Counter(); hist = []
    for p in range(int(sys.argv[2]) if len(sys.argv) > 2 else 400):
        n = 1_000_000; vi = rng.integers(0, len(V), n); ti = rng.integers(0, nb, n)
        u = rng.random((n, 2)); m = u.sum(1) > 1; u[m] = 1 - u[m]
        tg = bt[ti, 0] + u[:, :1] * (bt[ti, 1] - bt[ti, 0]) + u[:, 1:] * (bt[ti, 2] - bt[ti, 0])
        D = tg - V[vi]; D /= np.linalg.norm(D, axis=1, keepdims=True)
        idx = R.intersects_first(V[vi], D)
        b = idx[(idx >= s0) & (idx < s0 + nb)] - s0
        new = 0
        for f in b:
            if f not in seen: new += 1
            seen[int(f)] += 1
        hist.append(new); print(tag, 'pass', p, 'bay hits', len(b), 'new', new, 'total', len(seen), round(time.time() - t0), flush=True)
        if p >= 7 and sum(hist[-3:]) <= 2: break
    ids = sorted(seen); C = bt[ids].mean(1)
    out[tag] = {'bay': bay, 'bay_tris': nb, 'visible': len(ids), 'passes': hist, 'viewers': int(len(V)), 'ids': ids, 'counts': [seen[i] for i in ids],
                'centroids_gltf': np.round(C, 5).tolist(), 'centroids_blender': np.round(np.stack([C[:, 0], 9.887 - C[:, 2], C[:, 1] + 2.5], 1), 5).tolist()}
json.dump(out, open('vis_conv2.json', 'w'))
print('DONE', {k: v['visible'] for k, v in out.items()})
