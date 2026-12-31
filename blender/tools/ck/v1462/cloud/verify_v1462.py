# verify the device build: ck_objs_v1462 vs the approved preview (d_v1462_E = rev C at rest pose), untouched objects vs ck_objs_v1461
import sys, json, numpy as np
from scipy.spatial import cKDTree
def load(p): return np.load(p), json.load(open(p + '.json'))
ZB, MB = load('/mnt/user-data/uploads/do328jet/_stage/v1462/ck_objs_v1462.npz'); ZP, MP = load('/tmp/claude-0/sim146/d_v1462_E.npz')
Z1, M1 = load('/mnt/user-data/uploads/do328jet/_stage/v1461/ck_objs_v1461.npz')
def T(Z, n): return Z[n + '__T'].astype(np.float64).reshape(-1, 3, 3)
def area(t): return 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
CH = ['OH_PEDFLOOD_Panel', 'OH_PEDFLOOD_Face', 'OH_PEDFLOOD_PED_FLOOD_DIM', 'OH_PEDFLOOD_PED_FLOOD_DIM_Click', 'OH_PEDFLOOD_PED_FLOOD_LAMP',
      'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens', 'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit', 'OH_Console']
rep = {'only_built_vs_1461': sorted(set(MB) - set(M1)), 'only_1461': sorted(set(M1) - set(MB)), 'objects': {}}
for n in CH:
    if n not in MB: rep['objects'][n] = 'MISSING in build'; continue
    tb, tp = T(ZB, n), T(ZP, n); ab, ap = area(tb), area(tp)
    d1, _ = cKDTree(tp.reshape(-1, 3)).query(tb.reshape(-1, 3)); d2, _ = cKDTree(tb.reshape(-1, 3)).query(tp.reshape(-1, 3))
    mb = sorted(set(MB[n]['mats'][k] for k in ZB[n + '__mi'])); mp = sorted(set(MP[n]['mats'][k] for k in ZP[n + '__mi']))
    rep['objects'][n] = {'tris': [len(tb), len(tp)], 'area_cm2': [round(ab.sum() * 1e4, 3), round(ap.sum() * 1e4, 3)],
                         'max_vert_dev_mm': [round(d1.max() * 1e3, 4), round(d2.max() * 1e3, 4)], 'mats_same': mb == mp, 'colls': MB[n].get('colls')}
diff_other = []
for n in sorted(set(MB) & set(M1)):
    if n in CH or n + '__T' not in ZB.files or n + '__T' not in Z1.files: continue
    a, b = ZB[n + '__T'], Z1[n + '__T']
    if a.shape != b.shape or np.abs(a.astype(np.float64) - b.astype(np.float64)).max() > 1e-6: diff_other.append(n)
rep['untouched_but_different'] = diff_other
print(json.dumps(rep, indent=1))
