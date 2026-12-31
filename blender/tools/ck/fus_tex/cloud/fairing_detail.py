# FUSELAGE fairing / panel detail as HEIGHT maps (2026-10-23), same conventions as the skin maps (skin_r2: 16-bit, 0.5 = flat, joints
# darker x0.45, rivets lighter x0.30, Gaussian profiles) so they go into Painter exactly like the approved rivets (SignedAddition, 0.006).
# Source: the BAKE_Panels detail meshes on the FUSELAGE set (bake_detail.npz, world, frame 0):
#   M_SeamBake      seam strips (MLG-fairing joints, top-fairing joints, tail-cone joints)  -> joints: distance to the strip, sigma 0.9 mm
#   M_PanelBake     access / rad-alt plates: only their edge walls                              -> joints: distance to the walls, sigma 1.4 mm
#   M_FastenerBake  fastener heads (clusters of triangles)                                      -> fasteners: Gaussian at each head, sigma 1.3 mm
# A normal bake of the same meshes came out flat at 8K (2.6 mm/px: groove under the skin copy, rims sub-pixel), hence the raster.
# Texels: outward-facing triangles of FUS_Fuselage / FUS_BellyQuad / FUS_DorsalQuad within 1 cm of a detail (3D position from the UV raster).
import sys, json, time, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
NPZ, DET, OUTD = sys.argv[1:4]; N = 8192
SIG_SEAM, SIG_WALL, SIG_FAST = 0.0009, 0.0014, 0.0013
d = np.load(NPZ); P = d['P']; UV = d['UV']; PART = d['PART']; names = list(d['names'])
dd = np.load(DET); T = dd['T'].astype(np.float64); M = dd['M']; mats = [str(x) for x in dd['mats']]
mS, mF, mP = mats.index('M_SeamBake'), mats.index('M_FastenerBake'), mats.index('M_PanelBake')
t0 = time.time(); rng = np.random.default_rng(1)
def samples(Tr, per=0.3e-6):
    area = 0.5 * np.linalg.norm(np.cross(Tr[:, 1] - Tr[:, 0], Tr[:, 2] - Tr[:, 0]), axis=1)
    ns = np.clip(np.ceil(area / per).astype(int), 1, 20000); idx = np.repeat(np.arange(len(Tr)), ns)
    u = rng.random(len(idx)); v = rng.random(len(idx)); f = u + v > 1; u[f] = 1 - u[f]; v[f] = 1 - v[f]
    return np.concatenate([Tr.reshape(-1, 3), Tr[idx, 0] + (Tr[idx, 1] - Tr[idx, 0]) * u[:, None] + (Tr[idx, 2] - Tr[idx, 0]) * v[:, None]])
# ---- low skin normals near the details (for the plate walls)
parts = [names.index(n) for n in ('FUS_Fuselage', 'FUS_BellyQuad', 'FUS_DorsalQuad')]
K = dd['K']; sel = np.where(np.isin(PART, parts))[0]; Pb = P[sel]; keep = np.zeros(len(sel), bool)
for k in np.unique(K):
    Tk = T[K == k].reshape(-1, 3); lo = Tk.min(0) - 0.01; hi = Tk.max(0) + 0.01
    keep |= ((Pb.max(1) >= lo) & (Pb.min(1) <= hi)).all(1)
sel = sel[keep]
Q = P[sel].astype(np.float64); qn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); qn /= np.maximum(np.linalg.norm(qn, axis=1), 1e-15)[:, None]
ltree = cKDTree(Q.mean(1))
tn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); tn /= np.maximum(np.linalg.norm(tn, axis=1), 1e-15)[:, None]
_, li = ltree.query(T.mean(1)); wall = np.abs((tn * qn[li]).sum(1)) < 0.5
S_seam = samples(T[M == mS]); S_wall = samples(T[(M == mP) & wall])
# ---- fastener heads: clusters of fastener triangles (3 mm linkage on centroids)
Fc = T[M == mF].mean(1); pairs = cKDTree(Fc).query_pairs(0.003, output_type='ndarray')
g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(Fc), len(Fc)))
nc, lab = connected_components(g, directed=False)
heads = np.array([Fc[lab == k].mean(0) for k in range(nc)])
print('seam samples', len(S_seam), 'wall samples', len(S_wall), 'plate wall tris', int(((M == mP) & wall).sum()), 'fastener heads', nc, '%.1f s' % (time.time() - t0))
t_seam = cKDTree(S_seam); t_wall = cKDTree(S_wall); t_head = cKDTree(heads)
J = np.zeros((N, N), np.float32); R = np.zeros((N, N), np.float32); COV = np.zeros((N, N), bool)
# outward = the triangle normal agrees with the nearest detail-free skin direction: use the skin's own orientation (outermost), i.e.
# triangles whose normal points away from the fuselage axis region: n . (centroid - axis point) > 0 with axis at (0, y, z_c(y)) ~ (0, y, 2.5)
cen = Q.mean(1); ax = np.stack([cen[:, 0], np.zeros(len(cen)), cen[:, 2] - 2.55], 1); outward = (qn * ax).sum(1) > 0
def raster(idx):
    Tu = UV[idx].astype(np.float64); Qq = P[idx].astype(np.float64)
    tx = Tu[:, :, 0] * N - 0.5; ty = (1.0 - Tu[:, :, 1]) * N - 0.5
    x0 = np.clip(np.floor(tx.min(1)), 0, N - 1).astype(np.int64); x1 = np.clip(np.ceil(tx.max(1)), 0, N - 1).astype(np.int64)
    y0 = np.clip(np.floor(ty.min(1)), 0, N - 1).astype(np.int64); y1 = np.clip(np.ceil(ty.max(1)), 0, N - 1).astype(np.int64)
    nx = x1 - x0 + 1; ny = y1 - y0 + 1; cnt = nx * ny
    order = np.argsort(cnt); start = 0; LIM = 3_000_000
    while start < len(order):
        c = np.cumsum(cnt[order[start:]]); end = start + max(1, int(np.searchsorted(c, LIM)))
        s = order[start:end]; start = end
        cs = cnt[s]; tri = np.repeat(np.arange(len(s)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
        ix = x0[s][tri] + off % nx[s][tri]; iy = y0[s][tri] + off // nx[s][tri]
        ax_, ay = tx[s, 0][tri], ty[s, 0][tri]; bx, by = tx[s, 1][tri], ty[s, 1][tri]; cx, cy = tx[s, 2][tri], ty[s, 2][tri]
        den = (by - cy) * (ax_ - cx) + (cx - bx) * (ay - cy); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax_ - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
        e = -1e-4; ins = (w0 >= e) & (w1 >= e) & (w2 >= e)
        if not ins.any(): continue
        tt = tri[ins]; Qs = Qq[s][tt]
        X = Qs[:, 0] * w0[ins, None] + Qs[:, 1] * w1[ins, None] + Qs[:, 2] * w2[ins, None]
        yy = iy[ins]; xx = ix[ins]
        ds, _ = t_seam.query(X, distance_upper_bound=0.006); dw, _ = t_wall.query(X, distance_upper_bound=0.008); dh, _ = t_head.query(X, distance_upper_bound=0.008)
        j = np.maximum(np.exp(-0.5 * (np.minimum(ds, 1) / SIG_SEAM) ** 2), np.exp(-0.5 * (np.minimum(dw, 1) / SIG_WALL) ** 2))
        r = np.exp(-0.5 * (np.minimum(dh, 1) / SIG_FAST) ** 2)
        J[yy, xx] = np.maximum(J[yy, xx], j); R[yy, xx] = np.maximum(R[yy, xx], r); COV[yy, xx] = True
raster(sel[outward]); print('raster %.1f s' % (time.time() - t0), 'J>0.1', int((J > 0.1).sum()), 'R>0.1', int((R > 0.1).sum()))
from scipy.ndimage import distance_transform_edt
dist, (diy, dix) = distance_transform_edt(~COV, return_indices=True); far = dist > 8
J = J[diy, dix]; R = R[diy, dix]; J[far] = 0; R[far] = 0
def save16(A, name, sign, amp):
    v = np.clip(0.5 + sign * amp * A, 0, 1); Image.fromarray((v * 65535).astype(np.uint16)).save(OUTD + '/' + name)
save16(J, 'FUSELAGE_fairing_joints_h16.png', -1, 0.45); save16(R, 'FUSELAGE_fairing_fasteners_h16.png', 1, 0.30)
pv = np.clip(0.5 - 0.45 * J + 0.3 * R, 0, 1); Image.fromarray((pv * 255).astype(np.uint8)).resize((2048, 2048), Image.BILINEAR).save(OUTD + '/_preview_2k.png')
json.dump({'fastener_heads': int(nc), 'seam_samples': int(len(S_seam)), 'wall_samples': int(len(S_wall)), 'J_texels_gt0.1': int((J > 0.1).sum()),
           'R_texels_gt0.1': int((R > 0.1).sum()), 'sigmas_m': [SIG_SEAM, SIG_WALL, SIG_FAST]}, open(OUTD + '/fairing_info.json', 'w'), indent=1)
print('done %.1f s' % (time.time() - t0))
