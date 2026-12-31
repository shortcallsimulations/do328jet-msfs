# r8c 2D swept checks (cloud): arm sweep (about A0) and stairs group + lugs (two-pivot motion) vs the fixed parts and the door leaf,
# at y planes through the arms / lugs / stairs.  Also: floor slot needed vs r7's pocket.
import numpy as np, sys, json
from shapely.geometry import box, LineString, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from geo8 import lmesh, xf, MW
import chk8
from chk8 import fixed, segs, LEAF, leaf_world, STG
from arm5 import poly_xf
from arm7 import fin_open7, HP
from mot8 import rot_about, OPEN
from mot8c import ARM, M8c, A0, SW_ARM
from arm8c import arm_poly, lug_poly, LUGY, YARM
TS = np.arange(0, 100.001, 0.5)
def arm_at(g, t): return poly_xf(ARM(t), g)
def st_at(g, t): return poly_xf(M8c(t) @ np.linalg.inv(OPEN), g)
R = {}
arm = arm_poly(); lug = lug_poly()
# 1. floor: slab box near the door (top 1.707, bottom 1.682), r7 pocket = r7 fin sweep (130 about HP7) + 2 mm
SLAB = box(0.40, 1.675, 0.79, 1.712)
r7f, r7h = fin_open7()
r7sweep = unary_union([poly_xf(rot_about(HP, np.radians(-130.0) * k / 200.0), r7f) for k in range(201)])
r7pocket = r7sweep.intersection(SLAB).buffer(0.002, join_style=2)
asweep = unary_union([arm_at(arm, t) for t in TS])
need = asweep.intersection(SLAB)
extra = need.difference(r7pocket)
R['floor'] = {'need_bounds': np.round(need.bounds, 4).tolist(), 'r7_pocket_bounds': np.round(r7pocket.bounds, 4).tolist(),
              'extra_area_mm2': round(extra.area * 1e6, 1), 'extra_bounds': np.round(extra.bounds, 4).tolist() if not extra.is_empty else None}
stow = arm_at(arm, 0); fz = stow.intersection(box(0.4, 1.60, 0.70, 1.712))
R['stowed_arm_below_1712_inboard_of_0.70'] = np.round(fz.bounds, 4).tolist() if not fz.is_empty else None
R['stowed_arm_bounds'] = np.round(stow.bounds, 4).tolist()
# 2. arm sweep vs fixed parts at the arm planes (contacts within 2 mm)
def poly_hits(geom_at, g, planes, frames, buf=0.002):
    hits = {}
    for y in planes:
        F = fixed(y); tree = STRtree([s for _, s in F])
        for t in frames:
            G = geom_at(g, t).buffer(buf)
            for i in tree.query(G):
                if F[i][1].intersects(G):
                    n = F[i][0]; c = F[i][1].intersection(G).centroid
                    hits.setdefault(n, []).append((float(t), round(y, 4), round(c.x, 3), round(c.y, 3)))
    return {n: {'t': [min(a[0] for a in v), max(a[0] for a in v)], 'n': len(v), 'x': [min(a[2] for a in v), max(a[2] for a in v)], 'z': [min(a[3] for a in v), max(a[3] for a in v)]} for n, v in hits.items()}
ARMP = [y for (y0, y1) in YARM for y in (y0 + 0.0005, (y0 + y1) / 2, y1 - 0.0005)]
R['arm_vs_fixed'] = poly_hits(arm_at, arm, ARMP, TS)
if __name__ == '__main__':
    LUGP = [y for pair in LUGY for (y0, y1) in pair for y in (y0 + 0.0005, y1 - 0.0005)]
    R['lug_vs_fixed'] = poly_hits(st_at, lug, LUGP, TS)
    # 3. arm / lugs vs the door leaf
    def leaf_hits(geom_at, g, planes, frames):
        out = {}
        for y in planes:
            for t in frames:
                f = int(round(t))
                if abs(t - f) > 1e-6: continue
                L = [s for n in LEAF for s in (segs(*leaf_world(n, f), y) if leaf_world(n, f)[0] is not None else [])]
                G = geom_at(g, t)
                for s in L:
                    if s.intersects(G): out.setdefault(y, set()).add(f)
        return {k: sorted(v) for k, v in out.items()}
    FR = list(range(0, 101, 2))
    R['arm_vs_leaf'] = leaf_hits(arm_at, arm, ARMP, FR)
    R['lug_vs_leaf'] = leaf_hits(st_at, lug, LUGP, FR)
    # 4. stairs group (dump meshes, r7 fins / heads / side plates still in) with the r8c motion vs fixed + leaf: patch chk8's motion
    chk8.M8 = lambda f: M8c(f)
    ys = [5.262, 5.30, 5.40, 5.48, 5.56, 5.66, 5.698]
    H = chk8.check(FR, ys)
    R['stairs_group'] = {str(k): {'frames': [min(a for a, _ in v), max(a for a, _ in v)], 'n': len(v), 'ys': sorted({b for _, b in v})} for k, v in H.items()}
    if __name__ == "__main__": print(json.dumps(R, indent=1))
    json.dump(R, open('chk8c.json', 'w'), indent=1)
