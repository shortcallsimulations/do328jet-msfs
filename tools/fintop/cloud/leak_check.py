# Leak check of the v1.99R2 candidate: gear-up pose, occluders = nodes drawn with the gear up (P2 hidden removed), the hidden bay nodes
# (mlg_l_00 / mlg_r_00 / nlg_00) kept as PROBES: a first hit on a probe = a face the sim would not draw but a viewer could see.
import pickle, numpy as np, trimesh, collections, json
tris = pickle.load(open('tris_ftb_T0.00.pkl', 'rb'))
HIDDEN = {f'MLG_{p}_{s}' for s in 'LR' for p in ('ActuatorCyl', 'ActuatorRod', 'Leg', 'ShockCyl', 'ShockRod', 'SideStrutLower', 'SideStrutUpper', 'WheelIn')} | \
         {'NLG_' + p for p in ('ActuatorCyl', 'ActuatorRod', 'DLReleaseCyl', 'DLReleaseRod', 'DownlockLower', 'DownlockSprings', 'DownlockUpper', 'DragStrutLower',
                               'DragStrutUpper', 'Leg', 'Piston', 'RearDoorRod_L', 'RearDoorRod_R', 'ShearRod_L', 'ShearRod_R', 'SplitLeverInputRod_L', 'SplitLeverInputRod_R',
                               'SplitLever_L', 'SplitLever_R', 'SteerCollar', 'TorqueLinkLower', 'TorqueLinkUpper', 'Wheel_L', 'Wheel_R')}
PROBES = {'mlg_l_00', 'mlg_r_00', 'nlg_00'}
rng = np.random.default_rng(12345)
def build(lo, hi):
    V = []; own = []; names = []
    for k, t in tris.items():
        if k.upper().startswith('COLLISION') or k in HIDDEN or k.startswith('gse_'): continue
        c = t.mean(1); m = np.all((c > lo) & (c < hi), 1)
        if m.any(): names.append(k); V.append(t[m]); own.append(np.full(m.sum(), len(names) - 1))
    T = np.concatenate(V); own = np.concatenate(own)
    return trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False), own, names
R = {}
def run(tag, lo, hi, tgt, nr=1500):
    mesh, own, names = build(np.array(lo), np.array(hi)); cnt = collections.Counter(); N = 0; miss = 0
    for tilt in range(0, 88, 4):
        for az in (range(0, 360, 8) if tilt else [0]):
            a, tl = np.radians(az), np.radians(tilt); d = np.array([np.sin(tl) * np.cos(a), np.cos(tl), np.sin(tl) * np.sin(a)])
            t = tgt(nr); idx = mesh.ray.intersects_first(t - d * 1.2, np.tile(d, (nr, 1))); N += nr
            miss += int((idx < 0).sum())
            for fi in idx[idx >= 0]: cnt[names[own[fi]]] += 1
    probe = {k: v for k, v in cnt.items() if k in PROBES}
    R[tag] = {'rays': N, 'probe_hits': probe, 'miss': miss, 'top': dict(cnt.most_common(8))}
    print(tag, N, 'PROBE hits', probe, 'miss', miss, dict(cnt.most_common(6)), flush=True)
for s, sg in (('L', 1), ('R', -1)):
    w = tris['MLG_WheelOut_' + s].reshape(-1, 3); cx, cz = (w[:, 0].min() + w[:, 0].max()) / 2, (w[:, 2].min() + w[:, 2].max()) / 2
    def tgt(n, cx=cx, cz=cz):
        r = 0.40 * np.sqrt(rng.random(n)); th = rng.random(n) * 2 * np.pi
        return np.stack([cx + r * np.cos(th), np.full(n, -1.50), cz + r * np.sin(th)], 1)
    lo, hi = ([-0.2, -2.2, -1.9], [1.9, -0.2, 0.4]) if sg > 0 else ([-1.9, -2.2, -1.9], [0.2, -0.2, 0.4])
    run('MLG_' + s, lo, hi, tgt)
def tgt_n(n): return np.stack([rng.uniform(-0.40, 0.40, n), np.full(n, -1.15), rng.uniform(5.95, 7.95, n)], 1)
run('NLG', [-1.2, -2.0, 5.2], [1.2, 0.2, 8.8], tgt_n)
json.dump(R, open('leak_check_ftb.json', 'w'), indent=1)
