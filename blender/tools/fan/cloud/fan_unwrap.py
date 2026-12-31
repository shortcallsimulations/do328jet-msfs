# Fan-blade unwrap r1, step 2 (cloud): new island shapes for ENG_Fan_L (metric UV, 1 unit = 1 m) from the dump of the main file.
#   python3 fan_unwrap.py in/fan_uv_dump.npz isl.npz
# Islands:
#   blade 'front' / 'back' side: blade 0 split at a straight topological LE / TE line (ring index), LSCM each; the other 21 blades
#     copy blade 0's UVs loop for loop (rotation about the fan axis, local Y, checked < 0.1 mm); ENG_Fan_R = ENG_Fan_L loop for loop.
#   blade tip cap (LSCM), blade root cap (buried in the hub, LSCM, factor 'hidden')
#   spinner (M_Spinner): 2 halves cut along meridians, LSCM;  hub band (M_Ti side): 4 quarters, LSCM;  hub back disc (M_Ti, faces
#   aft into the core, hidden): planar;  spinner tip (M_Dark) and fastener ring (M_LipFast): planar along the axis.
import sys, numpy as np
from collections import defaultdict
from scipy import sparse
from scipy.sparse.linalg import lsqr
from scipy.spatial import cKDTree
Z = np.load(sys.argv[1]); OUT = sys.argv[2]
co = Z['L_co'].astype(np.float64); lv = Z['L_lv']; ls = Z['L_ls']; lt = Z['L_lt']; mi = Z['L_mi']
NP = len(ls); NLP = len(lv)
for k in ('lv', 'ls', 'lt', 'mi', 'co'): assert np.array_equal(Z['L_' + k], Z['R_' + k]), k
poly_loops = [np.arange(ls[p], ls[p] + lt[p]) for p in range(NP)]
poly_verts = [lv[l] for l in poly_loops]
# loose parts
par = np.arange(len(co))
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for vs in poly_verts:
    r0 = find(vs[0])
    for v in vs[1:]:
        r = find(v)
        if r != r0: par[r] = r0
roots = np.array([find(v[0]) for v in poly_verts]); _, part = np.unique(roots, return_inverse=True)
pc = np.bincount(part)
def pnormal(p):
    v = co[poly_verts[p]]; s = np.zeros(3)
    for k in range(1, len(v) - 1): s += np.cross(v[k] - v[0], v[k + 1] - v[0])
    return s
PN = np.array([pnormal(p) for p in range(NP)]); PA = 0.5 * np.linalg.norm(PN, axis=1); PN = PN / np.maximum(2 * PA, 1e-15)[:, None]
PC = np.array([co[v].mean(0) for v in poly_verts])
theta_v = np.arctan2(co[:, 0], co[:, 2]); r_v = np.hypot(co[:, 0], co[:, 2])

def lscm(faces, nv_ids):
    """faces: list of arrays of local vertex ids (polygons); nv_ids: array local id -> global vertex index. Returns (n, 2) uv, metric."""
    P = co[nv_ids]; rows = []; T = []
    for f in faces:
        for k in range(1, len(f) - 1): T.append((f[0], f[k], f[k + 1]))
    T = np.array(T); n = len(nv_ids)
    p0, p1, p2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    e1 = p1 - p0; l1 = np.linalg.norm(e1, axis=1); e1 /= l1[:, None]
    nn = np.cross(p1 - p0, p2 - p0); dA = np.linalg.norm(nn, axis=1); nn /= np.maximum(dA, 1e-15)[:, None]
    e2 = np.cross(nn, e1)
    x = np.stack([np.zeros(len(T)), l1, ((p2 - p0) * e1).sum(1)], 1); y = np.stack([np.zeros(len(T)), np.zeros(len(T)), ((p2 - p0) * e2).sum(1)], 1)
    sq = np.sqrt(np.maximum(dA, 1e-15))
    # W_j = ((x_{j+2} - x_{j+1}) + i (y_{j+2} - y_{j+1})) / sqrt(dT)
    Wr = np.stack([(x[:, (j + 2) % 3] - x[:, (j + 1) % 3]) / sq for j in range(3)], 1)
    Wi = np.stack([(y[:, (j + 2) % 3] - y[:, (j + 1) % 3]) / sq for j in range(3)], 1)
    I = np.repeat(np.arange(len(T)), 3); J = T.reshape(-1)
    Mr = sparse.csr_matrix((Wr.reshape(-1), (I, J)), shape=(len(T), n)); Mi = sparse.csr_matrix((Wi.reshape(-1), (I, J)), shape=(len(T), n))
    # pins: the two vertices farthest apart
    d = cKDTree(P); c0 = P.mean(0); a = int(np.argmax(((P - c0) ** 2).sum(1))); b = int(np.argmax(((P - P[a]) ** 2).sum(1)))
    L = np.linalg.norm(P[b] - P[a]); pin = {a: (0.0, 0.0), b: (L, 0.0)}
    free = np.array([i for i in range(n) if i not in pin]); fmap = -np.ones(n, int); fmap[free] = np.arange(len(free))
    A = sparse.bmat([[Mr[:, free], -Mi[:, free]], [Mi[:, free], Mr[:, free]]]).tocsr()
    pu = np.zeros(n); pv = np.zeros(n)
    for i, (u, v) in pin.items(): pu[i] = u; pv[i] = v
    pinned = np.array(list(pin))
    bvec = -np.concatenate([Mr[:, pinned] @ pu[pinned] - Mi[:, pinned] @ pv[pinned], Mi[:, pinned] @ pu[pinned] + Mr[:, pinned] @ pv[pinned]])
    sol = lsqr(A, bvec, atol=1e-12, btol=1e-12, iter_lim=20000)[0]
    U = np.zeros((n, 2)); U[pinned, 0] = pu[pinned]; U[pinned, 1] = pv[pinned]
    U[free, 0] = sol[:len(free)]; U[free, 1] = sol[len(free):]
    # orientation: UV triangles counter-clockwise for outward faces
    ua = (U[T[:, 1], 0] - U[T[:, 0], 0]) * (U[T[:, 2], 1] - U[T[:, 0], 1]) - (U[T[:, 2], 0] - U[T[:, 0], 0]) * (U[T[:, 1], 1] - U[T[:, 0], 1])
    if (ua < 0).sum() > len(ua) / 2: U[:, 0] = -U[:, 0]; ua = -ua
    s = np.sqrt(dA.sum() / max(np.abs(ua).sum(), 1e-15)); U *= s
    # distortion: ratio of UV / 3D triangle area, and the singular-value ratio
    ratio = (np.abs(ua) * s * s) / np.maximum(dA, 1e-15)
    st = dict(tris=len(T), flipped=int((ua < 0).sum()), area_ratio_p5=round(float(np.percentile(ratio, 5)), 3), area_ratio_p95=round(float(np.percentile(ratio, 95)), 3))
    return U, st

ISL = {}            # name -> dict(loops (global loop indices), uv (n_loops, 2) metric, factor key, stats)
def add_island(name, polys, ids_fn, fkey, method='lscm', proj=None):
    """polys: polygon indices; ids_fn(p, v) -> key of the (possibly split) vertex for loop of polygon p at vertex v."""
    keys = {}; faces = []; loops = []
    for p in polys:
        f = []
        for l, v in zip(poly_loops[p], poly_verts[p]):
            k = ids_fn(p, v)
            if k not in keys: keys[k] = len(keys)
            f.append(keys[k]); loops.append((l, keys[k]))
        faces.append(np.array(f))
    gv = np.array([k[0] if isinstance(k, tuple) else k for k in keys])
    if method == 'lscm': U, st = lscm(faces, gv)
    else:
        P = co[gv]; U = np.stack([P[:, 0], -P[:, 2]], 1) if proj == 'y' else None; st = {'planar': proj}
        # orientation check
        A = 0.0
        for f in faces:
            for k in range(1, len(f) - 1):
                A += (U[f[k], 0] - U[f[0], 0]) * (U[f[k + 1], 1] - U[f[0], 1]) - (U[f[k + 1], 0] - U[f[0], 0]) * (U[f[k], 1] - U[f[0], 1])
        if A < 0: U[:, 0] = -U[:, 0]
        st['flipped_total'] = bool(A < 0)
    L = np.array([l for l, _ in loops]); UV = U[[k for _, k in loops]]
    ISL[name] = dict(loops=L, uv=UV, f=fkey, stats=st, polys=np.array(polys), area3d=float(PA[polys].sum()))
    print(name, len(polys), 'faces', st, 'area %.5f m2' % PA[polys].sum(), flush=True)

# ---- blades ----
blades = [k for k in range(len(pc)) if pc[k] == 504]; assert len(blades) == 22, blades
bverts = {}
for b in blades:
    ps = np.nonzero(part == b)[0]; bverts[b] = np.unique(np.concatenate([poly_verts[p] for p in ps]))
bang = {b: np.arctan2(co[bverts[b], 0].mean(), co[bverts[b], 2].mean()) for b in blades}
b0 = min(blades, key=lambda b: abs(bang[b]))
ps0 = np.nonzero(part == b0)[0]; v0 = bverts[b0]
# stations (14 radii) and ring order
rr = np.round(r_v[v0], 4); stations = np.unique(rr); assert len(stations) == 14, stations
st_of = {int(v): int(np.searchsorted(stations, rr[i])) for i, v in enumerate(v0)}
cap_any = [p for p in ps0 if len({st_of[int(v)] for v in poly_verts[p]}) == 1]
adj = defaultdict(set); lon = defaultdict(set)      # ring edges / spanwise edges, from the band faces only
for p in ps0:
    if p in cap_any: continue
    vs = poly_verts[p]
    for a, b in zip(vs, np.roll(vs, -1)):
        a, b = int(a), int(b)
        if st_of[a] == st_of[b]: adj[a].add(b); adj[b].add(a)
        else: lon[a].add(b); lon[b].add(a)
assert all(len(adj[int(v)]) == 2 for v in v0), 'ring valence'
ring = {}
s0 = [int(v) for v in v0 if st_of[int(v)] == 0]; order = [s0[0], min(adj[s0[0]])]
while len(order) < 40:
    nx = [w for w in adj[order[-1]] if w != order[-2]][0]
    if nx == order[0]: break
    order.append(nx)
assert len(order) == 36, len(order)
for i, v in enumerate(order): ring[v] = i
for s in range(1, 14):
    for v in [v for v in v0 if st_of[int(v)] == s - 1]:
        w = [w for w in lon[int(v)] if st_of[w] == s]; assert len(w) == 1, (s, v, w); ring[w[0]] = ring[int(v)]
# LE / TE ring indices: farthest pair at mid-span
mid = [v for v in v0 if st_of[int(v)] == 7]; P = co[mid]; D2 = ((P[:, None] - P[None]) ** 2).sum(-1); a, b = np.unravel_index(np.argmax(D2), D2.shape)
iA, iB = sorted((ring[int(mid[a])], ring[int(mid[b])]))
def side_of(p):
    vs = poly_verts[p]; ri = [ring[int(v)] for v in vs]
    inA = all(iA <= q <= iB for q in ri)
    return 'A' if inA else 'B'
cap_root = [p for p in ps0 if all(st_of[int(v)] == 0 for v in poly_verts[p])]
cap_tip = [p for p in ps0 if all(st_of[int(v)] == 13 for v in poly_verts[p])]
band = [p for p in ps0 if p not in cap_root and p not in cap_tip]
sideA = [p for p in band if side_of(p) == 'A']; sideB = [p for p in band if side_of(p) == 'B']
print('blade0', b0, 'LE/TE ring idx', iA, iB, 'sides', len(sideA), len(sideB), 'caps', len(cap_root), len(cap_tip))
nyA = (PN[sideA, 1] * PA[sideA]).sum() / PA[sideA].sum(); nyB = (PN[sideB, 1] * PA[sideB]).sum() / PA[sideB].sum()
front, back = (sideA, sideB) if nyA < nyB else (sideB, sideA)
print('mean n_y front %.3f back %.3f' % (min(nyA, nyB), max(nyA, nyB)))
vid = lambda p, v: int(v)
add_island('blade_front', front, vid, 'blade')
add_island('blade_back', back, vid, 'blade')
add_island('blade_tip', cap_tip, vid, 'blade')
add_island('blade_root', cap_root, vid, 'hidden')
# copy map: blade k loop -> blade 0 loop
b0_face = {frozenset(int(v) for v in poly_verts[p]): p for p in ps0}
tree0 = cKDTree(co[v0]); COPY = {}; maxd = 0.0
for b in blades:
    if b == b0: continue
    dth = bang[b] - bang[b0]; P = co[bverts[b]]
    # rotate about the fan axis (local Y; x = r sin th, z = r cos th): th -> th - dth
    Q = np.stack([np.hypot(P[:, 0], P[:, 2]) * np.sin(np.arctan2(P[:, 0], P[:, 2]) - dth), P[:, 1], np.hypot(P[:, 0], P[:, 2]) * np.cos(np.arctan2(P[:, 0], P[:, 2]) - dth)], 1)
    d, j = tree0.query(Q); maxd = max(maxd, d.max()); vm = {int(v): int(v0[jj]) for v, jj in zip(bverts[b], j)}
    for p in np.nonzero(part == b)[0]:
        q = b0_face[frozenset(vm[int(v)] for v in poly_verts[p])]
        lq = {int(v): l for l, v in zip(poly_loops[q], poly_verts[q])}
        for l, v in zip(poly_loops[p], poly_verts[p]): COPY[int(l)] = int(lq[vm[int(v)]])
print('blade copy: max vertex error %.2e m, loops copied %d' % (maxd, len(COPY)))
assert maxd < 1e-4
# ---- hub (part with M_Spinner / M_Ti), spinner tip (M_Dark), fastener ring (M_LipFast) ----
hub = int(np.argmax(pc)); ph = np.nonzero(part == hub)[0]
th_s = 0.5 * (bang[b0] + bang[[b for b in blades if b != b0][0]])     # a seam meridian between two blades (not under a root)
def seam_ids(cuts):
    cuts = np.array(sorted(c % (2 * np.pi) for c in cuts))
    def sector(a): return int(np.searchsorted(cuts, a % (2 * np.pi), side='right')) % len(cuts)
    def fn(p, v):
        if r_v[v] < 1e-6: return int(v)
        a = (theta_v[v]) % (2 * np.pi); on = np.min(np.abs(((a - cuts) + np.pi) % (2 * np.pi) - np.pi)) < 1e-4
        if not on: return int(v)
        pa = np.arctan2(PC[p, 0], PC[p, 2]) % (2 * np.pi)
        return (int(v), sector(pa))
    return fn, sector
# snap the seam to the nearest vertex meridian of the hub
hv = np.unique(np.concatenate([poly_verts[p] for p in ph])); hth = np.unique(np.round(theta_v[hv][r_v[hv] > 1e-4] % (2 * np.pi), 6))
th0 = hth[np.argmin(np.abs(((hth - th_s) + np.pi) % (2 * np.pi) - np.pi))]
spin = [p for p in ph if mi[p] == 0]; ti = [p for p in ph if mi[p] == 1]
disc = [p for p in ti if abs(PN[p, 1]) > 0.95]; tband = [p for p in ti if abs(PN[p, 1]) <= 0.95]
print('hub: spinner %d, Ti band %d, back disc %d; seam th0 %.4f deg' % (len(spin), len(tband), len(disc), np.degrees(th0)))
def snap(a): return hth[np.argmin(np.abs(((hth - a) + np.pi) % (2 * np.pi) - np.pi))]
import os
SPIN = os.environ.get('SPIN', 'q4')      # h2: 2 halves; q4: 4 quarters; d4: tip dome (planar) + 4 quarters of the rest
if SPIN == 'h2':
    cuts2 = [th0, snap(th0 + np.pi)]; fn2, sec2 = seam_ids(cuts2)
    for k in range(2): add_island('spinner_%d' % k, [p for p in spin if sec2(np.arctan2(PC[p, 0], PC[p, 2])) == k], fn2, 'hub')
else:
    cutsS = [snap(th0 + k * np.pi / 2) for k in range(4)]; fnS, secS = seam_ids(cutsS)
    dome = []
    if SPIN == 'd4':
        RD = float(os.environ.get('RDOME', '0.06'))
        dome = [p for p in spin if max(r_v[v] for v in poly_verts[p]) <= RD + 1e-6]
        add_island('spinner_dome', dome, vid, 'hub', method='planar', proj='y')
    rest = [p for p in spin if p not in set(dome)]
    for k in range(4): add_island('spinner_%d' % k, [p for p in rest if secS(np.arctan2(PC[p, 0], PC[p, 2])) == k], fnS, 'hub')
cuts4 = [snap(th0 + k * np.pi / 2) for k in range(4)]; fn4, sec4 = seam_ids(cuts4)
for k in range(4):
    pp = [p for p in tband if sec4(np.arctan2(PC[p, 0], PC[p, 2])) == k]
    add_island('hub_band_%d' % k, pp, fn4, 'hub')
add_island('hub_disc', disc, vid, 'hidden', method='planar', proj='y')
for k in range(len(pc)):
    if pc[k] in (100, 128):
        pp = list(np.nonzero(part == k)[0]); nm = 'spinner_tip' if pc[k] == 100 else 'tip_ring'
        # r1b: front faces (n_y < 0, seen from the inlet) and back faces (against the spinner / inside the cap) as two planar islands,
        # each oriented on its own (r1 projected both together: the front faces came out mirrored)
        add_island(nm + '_f', [p for p in pp if PN[p, 1] < 0], vid, 'hub', method='planar', proj='y')
        add_island(nm + '_b', [p for p in pp if PN[p, 1] >= 0], vid, 'hidden', method='planar', proj='y')
# every loop of ENG_Fan_L must be in exactly one island or in COPY
cover = np.zeros(NLP, int)
for v in ISL.values(): cover[v['loops']] += 1
cover[list(COPY)] += 1
print('loops covered: once %d, other %d' % ((cover == 1).sum(), (cover != 1).sum()))
assert (cover == 1).all()
names = list(ISL)
np.savez(OUT, names=np.array(names), copy_src=np.array(list(COPY)), copy_dst=np.array([COPY[k] for k in COPY]),
         **{'L_' + n: ISL[n]['loops'] for n in names}, **{'U_' + n: ISL[n]['uv'] for n in names},
         **{'P_' + n: ISL[n]['polys'] for n in names}, F=np.array([ISL[n]['f'] for n in names]), A3=np.array([ISL[n]['area3d'] for n in names]))
print('saved', OUT)
