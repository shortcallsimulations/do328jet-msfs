# Per-part acceptance for the simplified gear-bay mesh: the edge collapser's error is a quadric bound, not a surface distance, so every
# connected part (clamp, pipe, bracket ...) of the original is checked both ways (200k + 200k surface samples) and parts deviating more than
# TOL keep their original triangles.   python3 mlgd_accept.py <orig.npz> <simp.npz> <out.npz> [tol_m]
import sys, json, numpy as np, trimesh, collections
A_, B_, OUT = sys.argv[1:4]; TOL = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0003
A = np.load(A_); B = np.load(B_)
TA = A['lv'][A['lt']]; mA = trimesh.Trimesh(A['co'], TA, process=False)
cc = trimesh.graph.connected_component_labels(mA.face_adjacency, node_count=len(TA))
# source part of each simplified triangle: the part of the nearest original face to its centroid
mB = trimesh.Trimesh(B['verts'], B['tris'], process=False)
_, _, fsrc = trimesh.proximity.closest_point(mA, mB.triangles_center); partB = cc[fsrc]
pA, fA = trimesh.sample.sample_surface(mA, 200000, seed=3); _, dBA, _ = trimesh.proximity.closest_point(mB, pA)
pB, fB = trimesh.sample.sample_surface(mB, 200000, seed=4); _, dAB, _ = trimesh.proximity.closest_point(mA, pB)
dev = collections.defaultdict(float)
for p, d in zip(cc[fA], dBA): dev[p] = max(dev[p], d)
for p, d in zip(partB[fB], dAB): dev[p] = max(dev[p], d)
bad = {p for p, d in dev.items() if d > TOL}
keepB = ~np.isin(partB, list(bad)); restoreA = np.isin(cc, list(bad))
# merge: simplified triangles of good parts + original triangles of bad parts (original vertices appended)
nv = len(B['verts']); V = np.concatenate([B['verts'], A['co']]); F = np.concatenate([B['tris'][keepB], TA[restoreA] + nv])
CN = np.concatenate([B['cn'][keepB], A['cn'][A['lt'][restoreA]]]); UV = np.concatenate([B['uv'][keepB], A['uv'][A['lt'][restoreA]]])
MAT = np.concatenate([B['mat'][keepB], A['mi'][A['tp'][restoreA]]])
used = np.unique(F); remap = -np.ones(len(V), np.int64); remap[used] = np.arange(len(used)); V = V[used]; F = remap[F]
np.savez_compressed(OUT, verts=V, tris=F, cn=CN, uv=UV, mat=MAT)
mC = trimesh.Trimesh(V, F, process=False)
pC, _ = trimesh.sample.sample_surface(mC, 200000, seed=5); _, d1, _ = trimesh.proximity.closest_point(mA, pC)
_, d2, _ = trimesh.proximity.closest_point(mC, pA)
R = dict(tol_mm=TOL * 1000, parts=int(cc.max() + 1), parts_restored=len(bad), tris_orig=len(TA), tris_simp=int(len(B['tris'])), tris_out=int(len(F)),
         hausdorff_mm=[round(float(d1.max()) * 1000, 3), round(float(d2.max()) * 1000, 3)], p999_mm=[round(float(np.quantile(d1, .999)) * 1000, 3), round(float(np.quantile(d2, .999)) * 1000, 3)],
         verts_out=len(V), mats_out={int(m): int((MAT == m).sum()) for m in np.unique(MAT)})
json.dump(R, open(OUT + '.json', 'w'), indent=1); print(json.dumps(R))
