# verify the device build: built-file dump (ck_objs_v146) vs the approved preview dump (d_v146_final), and vs v1.45 for untouched objects
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from scipy.spatial import cKDTree
def load(p): return np.load(p), json.load(open(p + '.json'))
ZB, MB = load('/mnt/user-data/uploads/do328jet/_stage/v146/ck_objs_v146.npz'); ZP, MP = load('/tmp/claude-0/sq147/d_v146_final.npz'); Z5, M5 = load('/mnt/user-data/uploads/do328jet/_stage/v145/ck_objs_v145.npz')
def T(Z, n): return Z[n + '__T'].astype(np.float64).reshape(-1, 3, 3)
def area(t): return 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
rep = {'only_built': sorted(set(MB) - set(MP)), 'only_preview': sorted(set(MP) - set(MB)), 'objects': {}}
CH = ['CKPT_DocDoor_Frame', 'CKPT_DocDoor_Inner', 'CKPT_GSEnd5_Face_L', 'CKPT_GSEnd5_Face_R', 'CKPT_Liner', 'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R',
      'CKPT_SidePanel_L', 'CKPT_StowWall_L', 'CKPT_StowWall_R', 'CKPT_WinMould', 'CKPT_WingLower_L', 'CKPT_WingLower_R', 'CKPT_AirflowSide_L', 'CKPT_AirflowSide_R', 'CKPT_DocRecess']
for n in CH:
    tb, tp = T(ZB, n), T(ZP, n); ab, ap = area(tb), area(tp)
    d1, _ = cKDTree(tp.reshape(-1, 3)).query(tb.reshape(-1, 3)); d2, _ = cKDTree(tb.reshape(-1, 3)).query(tp.reshape(-1, 3))
    mb = [MB[n]['mats'][k] for k in ZB[n + '__mi']]; mp = [MP[n]['mats'][k] for k in ZP[n + '__mi']]
    def mat_area(ms, a):
        out = {}
        for m, x in zip(ms, a): out[m] = out.get(m, 0) + x
        return {k: round(v * 1e4, 1) for k, v in out.items()}
    rep['objects'][n] = {'tris': [len(tb), len(tp)], 'area_cm2': [round(ab.sum() * 1e4, 1), round(ap.sum() * 1e4, 1)], 'max_vert_dev_mm': [round(d1.max() * 1e3, 3), round(d2.max() * 1e3, 3)],
                         'mat_area': [mat_area(mb, ab), mat_area(mp, ap)] if n.startswith('CKPT_WingLower') or n.startswith('CKPT_StowWall') else None}
# untouched objects identical to v1.45?
diff_other = []
for n in sorted(set(MB) & set(M5)):
    if n in CH or n + '__T' not in ZB.files or n + '__T' not in Z5.files: continue
    a, b = ZB[n + '__T'], Z5[n + '__T']
    if a.shape != b.shape or np.abs(a.astype(np.float64) - b.astype(np.float64)).max() > 1e-6: diff_other.append(n)
rep['untouched_but_different'] = diff_other
print(json.dumps(rep, indent=1))
