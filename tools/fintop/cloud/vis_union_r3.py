# v1.99R2 bay split r3 input: union of every visibility sample, grown by 2 triangle rings (shared vertices) in the deployed glTF bay meshes
#   vis_conv.json   (seed 2026, viewers in a near box, rays aimed at every bay triangle, 400 passes to convergence)
#   vis_valid_seen.json (seed 999, 150 passes)       vis_conv2.json (seed 77, viewers +-4.5 m round each bay, 300 passes)
#   seam*.json      (seam_hunt.py: 504 jittered 600-px camera views per bay on the emulated split; every pixel that first hits a hidden face)
# -> /home/claude/do328/fintop/bay_vis_r3.json (Blender centroids for bay_split.py, run with rings 0); r5 (env BAYVIS_OUT): + 'tris_blender' =
#    each triangle's 3 vertices (bay_split r5 matches faces by their vertices: the centroid -> nearest-face match of r3 / r4 sent ~1.3 % of the
#    visible triangles of non-planar faces to the hidden part)
#   python3 vis_union_r3.py <set json ...>
import pickle, numpy as np, json, collections, sys
SETS = sys.argv[1:]; K = 2
tris = pickle.load(open('tris_T0.00.pkl', 'rb')); S = [json.load(open(f)) for f in SETS]
out = {'_sources': SETS}
for tag in ('MLG_L', 'MLG_R', 'NLG'):
    bay = S[0][tag]['bay']; bt = tris[bay].astype(np.float64)
    key = np.round(bt.reshape(-1, 3) / 1e-5).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    v2f = collections.defaultdict(list)
    for f, vs in enumerate(vid):
        for v in vs: v2f[v].append(f)
    cur = set().union(*[set(s[tag]['ids']) for s in S]); n0 = len(cur)
    for _ in range(K):
        vs = {v for f in cur for v in vid[f]}; cur |= {f for v in vs for f in v2f[v]}
    ids = sorted(cur); C = bt[ids].mean(1); TV = bt[ids]                         # r5: + the triangles' vertices (exact matching in bay_split)
    TB = np.stack([TV[..., 0], 9.887 - TV[..., 2], TV[..., 1] + 2.5], -1)
    out[tag] = {'bay': bay, 'bay_tris': len(bt), 'seen_union': n0, 'rings': K, 'vis_tris': len(ids), 'hidden_tris': len(bt) - len(ids),
                'centroids_blender': np.round(np.stack([C[:, 0], 9.887 - C[:, 2], C[:, 1] + 2.5], 1), 5).tolist(),
                'tris_blender': np.round(TB, 6).tolist()}
    print(tag, {k: v for k, v in out[tag].items() if k != 'centroids_blender'})
json.dump(out, open(__import__('os').environ.get('BAYVIS_OUT', '/home/claude/do328/fintop/bay_vis_r3.json'), 'w'))
print('hidden total', sum(v['hidden_tris'] for k, v in out.items() if not k.startswith('_')))
