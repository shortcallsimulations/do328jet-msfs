# audit: candidate (real export) bay split vs the intended visible set - which REST triangles were meant to be visible?
import pickle, json, numpy as np, collections, sys
from scipy.spatial import cKDTree
cand = pickle.load(open(sys.argv[1], 'rb')); orig = pickle.load(open('tris_T0.00.pkl', 'rb'))
SETS = sys.argv[2:]; S = [json.load(open(f)) for f in SETS]
for tag, bay, vis in (('MLG_L', 'mlg_l_00', 'mlg_l_vis_00'), ('MLG_R', 'mlg_r_00', 'mlg_r_vis_00'), ('NLG', 'nlg_00', 'nlg_vis_00')):
    bt = orig[bay].astype(np.float64)
    key = np.round(bt.reshape(-1, 3) / 1e-5).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    v2f = collections.defaultdict(list)
    for f, vs in enumerate(vid):
        for v in vs: v2f[v].append(f)
    cur = set().union(*[set(s[tag]['ids']) for s in S])
    for _ in range(2):
        vs = {v for f in cur for v in vid[f]}; cur |= {f for v in vs for f in v2f[v]}
    want = np.zeros(len(bt), bool); want[sorted(cur)] = True
    oc = bt.mean(1); tree = cKDTree(oc)
    rest = cand[bay].astype(np.float64).mean(1); vv = cand[vis].astype(np.float64).mean(1)
    dr, ir = tree.query(rest); dv, iv = tree.query(vv)
    print(tag, 'rest', len(rest), 'vis', len(vv), 'orig', len(bt), '| rest matched >1mm', int((dr > 1e-3).sum()), 'vis matched >1mm', int((dv > 1e-3).sum()),
          '| REST tris meant visible:', int(want[ir[dr < 1e-3]].sum()), '| vis tris not wanted:', int((~want[iv[dv < 1e-3]]).sum()))
