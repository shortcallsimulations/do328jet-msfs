"""DO328JET side framing on the flat panel - r4 = r3 + sill lip band (2026-11-02; review copy, NOT deployed).
the author 2026-11-02 (mark-up on the D-CIRJ crop): the light piece under the glareshield end should be there as a slim band (blue outline):
straight lower edge just above the PFD top-left corner, tip at the glareshield end; the wing edge (red) comes out from under the band
just outboard of the PFD.  The band edge was ray-cast from the pano centre onto the current moulding (anchored at the PFD top-left
corner): it runs on the moulding from (|BL| 0.534, v 0.213) to (0.732, 0.170), i.e. v_lip(u) = 0.213 - 0.215 (u - 0.534).
Variants (argv[3]):
  A  r3 as it was (wall eased out to the r2 wing edge, return faces) + the window moulding kept above the lip line -> the band.
  B  side wall / door as now (no warp); the moulding kept above the lip line AND outboard of the author's red line (wing edge on the photo,
     mapped to the panel plane: v 0.21 u 0.573 ... v 0.03 u 0.829) -> band + light side surface down to the red line, the r2 wing shows
     only inboard of it (behind the band and the side framing it still reaches the main panel top).
r3 notes follow.
r3 'wall comes forward to the new wing edge' (2026-11-01).
r2 cut every side piece back to the wing / main panel outline (prism along the panel normal).  Checks on dumps of fit_r2 vs main showed:
  - the stow wall's front is a concave curve that came forward to the OLD (v1.50) wing edge; the r2 wing reaches 2-8 cm further out, so
    the cut took the wall's front off and left an open slot (10-18 cm deep along the panel normal) between the wing edge and the cut wall,
    with see-through slivers at grazing angles;
  - the stow door's inboard edge ran into the wing outline by up to 9 mm, so the cut chopped the door's inboard edge.
r3, run on fit_r1.blend (panel3 r2 + side pieces visible, uncut):
  1. side wall group (CKPT_StowWall / StowDoor / StowDoorClip / AccessCover / AccessCoverScrews, per side) is eased OUTBOARD (along BL
     only) by a smooth field  shift(v, d) = k(v) * f(d):  f = 1 up to d 0.20, smooth fall-off to 0 at d 0.45 (the aft part of the wall
     and its joint to the liner do not move).  k(v) is the least shift that puts every wall vertex at or outboard of the r2 wing edge at
     that height; the wall's front lip (d < DF + 10 mm) is then set 2 mm INBOARD of the wing edge, standing 2-3 mm proud of the wing face,
     so the wall visibly rests on the wing border (no slit, no coplanar faces).  Door + clip + access cover follow the same field, so they
     stay on the wall (the clip moves rigidly).
  2. the r2 cut, now only for CKPT_WinMould and CKPT_Liner_SideFwd_<s>, with the outline offset 0.6 mm outboard so the moulding's
     return faces are not coplanar with the wing's edge face.
  3. CKPT_SideReturn_<s> (M_CkLiner): where neither the wall nor the moulding reaches the wing face (upper part of the edge, where the
     wall starts 6-15 cm aft), a return face along the edge closes the slot, from 4 mm behind the wing face to where the framing starts.
Usage: blender -b <fit_r1.blend> --factory-startup --python fit_r4.py -- <out.blend|-> <report.json> <A|B>
"""
import bpy, bmesh, sys, json, math, hashlib, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP, VAR = argv[0], argv[1], argv[2].upper()
assert VAR in ('A', 'B')
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
P0v = Vector((0.0, 3.167, 2.540)); UUv = Vector((1, 0, 0)); VVv = Vector((0, -s8, c8)); DDv = Vector((0, c8, s8))
P0 = np.array(P0v); UU = np.array(UUv); VV = np.array(VVv); DD = np.array(DDv)
DF, DTOP, VB, VT, VK, UE = 0.1476, 0.1536, -0.0443, 0.2829, 0.2333, 0.5745
U_IN, D0, D1 = 0.38, DF - 0.004, DF + 0.80
D_FLAT, D_ZERO, LIP_D, LIP_IN, CLR, OFF = 0.20, 0.45, DF + 0.010, 0.002, 0.0005, 0.0006
def Wv(u, v, d): return P0v + float(u) * UUv + float(v) * VVv + float(d) * DDv
def Lv(p): q = p - P0v; return (q.dot(UUv), q.dot(VVv), q.dot(DDv))
R = {'warn': [], 'cut': {}, 'warp': {}, 'variant': VAR}
LIP0, LIPS = (0.534, 0.213), -0.215
def v_lip(u): return LIP0[1] + LIPS * (np.asarray(u, float) - LIP0[0])
RED = np.array([(0.573, 0.21), (0.608, 0.18), (0.663, 0.15), (0.713, 0.12), (0.757, 0.09), (0.796, 0.06), (0.829, 0.03)])
def wing_hyp(side):
    o = D.objects['CKPT_PanelWing_%s' % side]; M = o.matrix_world; N = M.inverted().transposed().to_3x3()
    bm = bmesh.new(); bm.from_mesh(o.data)
    front = [f for f in bm.faces if (N @ f.normal).normalized().dot(DDv) > 0.95 and Lv(M @ f.calc_center_median())[2] > DF - 0.003]
    fs = set(front); edges = [e for f in front for e in f.edges if sum(1 for g in e.link_faces if g in fs) == 1]
    pts = set()
    for e in edges:
        for v in e.verts:
            u, vv, d = Lv(M @ v.co); pts.add((round(abs(u), 5), round(vv, 5)))
    bm.free()
    return np.array(sorted([p for p in pts if p[0] > UE + 0.002 and p[1] > VB + 0.002], key=lambda p: -p[1]))
def offset_poly(H, off):
    """offset the edge polyline outboard (normal (-dv, du) of the apex->bottom direction) by off"""
    t = np.gradient(H, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); return H + off * n
def get_world(o):
    n = len(o.data.vertices); co = np.empty(n * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return co @ M[:3, :3].T + M[:3, 3], M
def set_world(o, X, M):
    Mi = np.linalg.inv(M); co = X @ Mi[:3, :3].T + Mi[:3, 3]; o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
def uvd(X): q = X - P0; return q @ UU, q @ VV, q @ DD
def fall(d):
    x = np.clip((d - D_FLAT) / (D_ZERO - D_FLAT), 0, 1); return 1 - (3 * x * x - 2 * x ** 3)
HYP = {s: wing_hyp(s) for s in ('L', 'R')}
for s in HYP: R.setdefault('outline', {})[s] = {'n': len(HYP[s]), 'apex': HYP[s][0].tolist(), 'outer_bottom': HYP[s][-1].tolist()}
# ---------------- 1. side wall group: ease outboard to the new wing edge -----------------------------------------------------------
for side, sg in ((('L', 1.0), ('R', -1.0)) if VAR == 'A' else ()):
    H = HYP[side]; hv, hu = H[::-1, 1], H[::-1, 0]
    def edge(v): return np.interp(v, hv, hu)
    wall = D.objects.get('CKPT_StowWall_%s' % side)
    if wall is None: R['warn'].append('missing wall ' + side); continue
    group = [D.objects.get(n % side) for n in ('CKPT_StowWall_%s', 'CKPT_StowDoor_%s', 'CKPT_StowDoorClip_%s', 'CKPT_AccessCover_%s', 'CKPT_AccessCoverScrews_%s')]
    group = [o for o in group if o is not None]
    for o in group:
        if o.data.users > 1: o.data = o.data.copy()
    Xw, Mw = get_world(wall); u, v, d = uvd(Xw); au = sg * u
    # least k(v): every wall vertex (aft of the lip, within the falloff) at or outboard of the edge
    VG = np.arange(VB - 0.045, 0.215, 0.004); kk = np.zeros(len(VG))
    sel = (d > LIP_D) & (d < D_ZERO) & (fall(d) > 0.05)
    need = np.where(sel, (edge(v) + CLR - au) / np.maximum(fall(d), 1e-3), 0)
    for i, v0 in enumerate(VG):
        m = sel & (np.abs(v - v0) < 0.003)
        if m.any(): kk[i] = max(0.0, need[m].max())
    k1 = np.maximum.reduce([np.r_[kk[1:], 0], kk, np.r_[0, kk[:-1]]])            # running max (3), then 2x [1 2 1] smoothing
    for _ in range(2): k1 = np.convolve(np.r_[k1[0], k1, k1[-1]], [0.25, 0.5, 0.25], 'valid')
    k1 *= np.clip((VG - (VB - 0.042)) / 0.03, 0, 1)                                 # taper out below the wing bottom
    def shift(vq, dq): return np.interp(vq, VG, k1) * fall(dq)
    rep = {'k_max': round(float(k1.max()), 4), 'k_at_v': {str(round(float(a), 3)): round(float(b), 4) for a, b in zip(VG[::5], k1[::5])}}
    for o in group:
        X, M = get_world(o); uo, vo, do = uvd(X)
        if o.name.startswith('CKPT_StowDoorClip'):
            c = X.mean(0); _, vc, dc = uvd(c[None]); sh = np.full(len(X), float(shift(vc, dc)[0]))
        else: sh = shift(vo, do)
        X2 = X + (sg * sh)[:, None] * UU[None]
        if o is wall:
            u2, v2, d2 = uvd(X2); au2 = sg * u2
            lip = d2 < LIP_D; tgt = edge(v2) - LIP_IN
            fix_lip = lip & (v2 > VB - 0.012) & (v2 < 0.22)
            X2[fix_lip] += (sg * (tgt[fix_lip] - au2[fix_lip]))[:, None] * UU[None]     # lip: 2 mm inboard of the edge, on the wing border
            u3, v3, d3 = uvd(X2); au3 = sg * u3
            push = (~lip) & (d3 < D1) & (v3 > VB - 0.012) & (au3 < edge(v3) + CLR) & (d3 > LIP_D)
            X2[push] += (sg * (edge(v3[push]) + CLR - au3[push]))[:, None] * UU[None]
            rep['lip_verts'] = int(fix_lip.sum()); rep['pushed_after_field'] = int(push.sum())
            rep['lip_d_range'] = [round(float(d2[fix_lip].min()), 4), round(float(d2[fix_lip].max()), 4)] if fix_lip.any() else None
        set_world(o, X2, M)
        rep[o.name] = {'max_shift_mm': round(float(np.abs(X2 - X).max()) * 1000, 1), 'moved': int((np.abs(X2 - X).max(1) > 1e-6).sum()), 'verts': len(X)}
    # clearance after: wall (aft of the lip) / door / cover vs edge
    for o in group:
        X, M = get_world(o); uo, vo, do = uvd(X); m = (do > LIP_D) & (do < D1) & (vo > VB - 0.012)
        if m.any(): rep[o.name]['min_clear_mm'] = round(float((sg * uo[m] - edge(vo[m])).min()) * 1000, 1)
    # door / cover still on the wall
    Xw2, _ = get_world(wall)
    t = BVHTree.FromPolygons([Vector(p) for p in Xw2], [list(p.vertices) for p in wall.data.polygons])
    for o in group[1:]:
        X, _ = get_world(o); dd = [t.find_nearest(Vector(p))[3] for p in X[::max(1, len(X) // 400)]]
        rep[o.name]['gap_to_wall_mm'] = [round(min(dd) * 1000, 1), round(float(np.median(dd)) * 1000, 1), round(max(dd) * 1000, 1)]
    R['warp'][side] = rep
vl.update()
# ---------------- 2. cut: window moulding + forward liner only ---------------------------------------------------------------------
def prism(side, sg):
    edge = offset_poly(HYP[side], OFF) if VAR == 'A' else RED
    # where the lip line meets the edge polyline (edge runs top -> bottom, u increasing)
    g = edge[:, 1] - v_lip(edge[:, 0]); k = int(np.nonzero(g < 0)[0][0])
    if k == 0: raise RuntimeError('lip line above the edge top')
    t = g[k - 1] / (g[k - 1] - g[k]); X = edge[k - 1] + t * (edge[k] - edge[k - 1])
    R.setdefault('lip_meets_edge', {})[side] = [round(float(X[0]), 4), round(float(X[1]), 4)]
    top = [(u, float(v_lip(u))) for u in np.linspace(U_IN, X[0], 12)]
    low = [tuple(p) for p in edge[k:]]
    bot = [(edge[-1][0] + 0.012, VB - 0.012)] if VAR == 'A' else [(0.95, VB - 0.012)]
    poly = top + low + bot + [(U_IN, VB - 0.012)]
    bm = bmesh.new()
    if sg < 0: poly = poly[::-1]
    lo = [bm.verts.new(Wv(sg * u, v, D0)) for u, v in poly]; hi = [bm.verts.new(Wv(sg * u, v, D1)) for u, v in poly]
    bm.faces.new(lo[::-1]); bm.faces.new(hi); n = len(poly)
    for i in range(n): bm.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('SF_CUT_%s' % side); bm.to_mesh(me); bm.free()
    ob = D.objects.new(me.name, me); sc.collection.objects.link(ob); ob.hide_render = True; return ob
CUT = {s: prism(s, sg) for s, sg in (('L', 1.0), ('R', -1.0))}
TARGETS = ['CKPT_WinMould', 'CKPT_Liner_SideFwd_L', 'CKPT_Liner_SideFwd_R'] if VAR == 'A' else ['CKPT_WinMould']
for tn in TARGETS:
    o = D.objects.get(tn)
    if o is None: R['warn'].append('missing ' + tn); continue
    if o.data.users > 1: o.data = o.data.copy()
    f0 = len(o.data.polygons); t0 = time.time()
    for s in (['L', 'R'] if tn == 'CKPT_WinMould' else [tn[-1]]):
        md = o.modifiers.new('SF_cut_' + s, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = CUT[s]
        try: md.use_hole_tolerant = True
        except Exception: pass
        try: md.use_self = False
        except Exception: pass
        bpy.context.view_layer.objects.active = o
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=md.name)
    R['cut'][tn] = {'faces_before': f0, 'faces_after': len(o.data.polygons), 's': round(time.time() - t0, 1)}
for s in ('L', 'R'): me = CUT[s].data; D.objects.remove(CUT[s]); D.meshes.remove(me)
vl.update()
dg = bpy.context.evaluated_depsgraph_get()
def obj_tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
# ---------------- 3. return face where the framing does not reach the wing face (upper part of the edge) ---------------------------
# along the (0.6 mm offset) wing edge, every 4 mm: walk aft from the wing face; the first depth where a framing surface lies on / crosses
# the edge line is where the framing starts.  If that is more than 12 mm aft of the wing face, a return face (M_CkLiner) closes the slot
# from 4 mm behind the wing face to that depth.
mat = D.materials.get('M_CkLiner'); R['ret'] = {}
for side, sg in ((('L', 1.0), ('R', -1.0)) if VAR == 'A' else ()):
    Hh = offset_poly(HYP[side], OFF); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Hh, axis=0), axis=1))]
    trees = [obj_tree(D.objects[n]) for n in ('CKPT_WinMould', 'CKPT_StowWall_%s' % side, 'CKPT_StowDoor_%s' % side) if n in D.objects]
    S = np.arange(0.0, sl[-1] + 1e-9, 0.004); DT = np.arange(DF + 0.004, DF + 0.40, 0.004); z1 = np.full(len(S), np.nan)
    for i, s_ in enumerate(S):
        u_ = float(np.interp(s_, sl, Hh[:, 0])); v_ = float(np.interp(s_, sl, Hh[:, 1]))
        for dt in DT:
            p = Wv(sg * u_, v_, dt)
            if any((t.find_nearest(p, 0.0015)[0] is not None) for t in trees): z1[i] = dt; break
    VS = np.interp(S, sl, Hh[:, 1])
    US = np.interp(S, sl, Hh[:, 0])
    need = ~np.isnan(z1) & (z1 > DF + 0.012) & (VS > 0.03) & (VS < v_lip(US) - 0.002)   # not on the lower wing (side console) / not under the band
    runs = []; i = 0
    while i < len(S):
        if need[i]:
            j = i
            while j + 1 < len(S) and need[j + 1]: j += 1
            runs.append((max(0, i - 1), min(len(S) - 1, j + 1))); i = j + 1
        else: i += 1
    if not runs: R['ret'][side] = {'runs': []}; continue
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); info = []
    for a, b in runs:
        lo, hi = [], []
        for i in range(a, b + 1):
            u_ = float(np.interp(S[i], sl, Hh[:, 0])); v_ = float(np.interp(S[i], sl, Hh[:, 1]))
            top = z1[i] if not np.isnan(z1[i]) else DF + 0.004
            lo.append(bm.verts.new(Wv(sg * u_, v_, D0))); hi.append(bm.verts.new(Wv(sg * u_, v_, max(top, DF + 0.004) + 0.0005)))
        for k in range(len(lo) - 1): bm.faces.new([lo[k], lo[k + 1], hi[k + 1], hi[k]])
        info.append({'s': [round(float(S[a]), 3), round(float(S[b]), 3)], 'v': [round(float(np.interp(S[b], sl, Hh[:, 1])), 3), round(float(np.interp(S[a], sl, Hh[:, 1])), 3)],
                     'depth_max': round(float(np.nanmax(z1[a:b + 1])), 3)})
    bm.normal_update()
    # face the cockpit: inboard of the edge
    t_ = np.gradient(Hh, axis=0)[len(Hh) // 2]; t_ /= np.linalg.norm(t_); n_out = sg * (-t_[1]) * UUv + t_[0] * VVv
    for f in bm.faces:
        if f.normal.dot(n_out) > 0: f.normal_flip()
    for f in bm.faces:
        for lp in f.loops:
            uu, vv_, dd_ = Lv(lp.vert.co); lp[uvl].uv = (vv_ * 2.0, dd_ * 2.0)
    me = D.meshes.new('CKPT_SideReturn_%s' % side); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    ob = D.objects.new(me.name, me); ref = D.objects.get('CKPT_StowWall_%s' % side)
    for c in (ref.users_collection if ref else [sc.collection]): c.objects.link(ob)
    if ref and ref.parent: ob.parent = ref.parent; ob.matrix_parent_inverse = ref.parent.matrix_world.inverted()
    R['ret'][side] = {'runs': info, 'faces': len(me.polygons), 'area_m2': round(sum(p.area for p in me.polygons), 5),
                      'collections': [c.name for c in ob.users_collection], 'parent': ref.parent.name if ref and ref.parent else None}
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ---------------- report: penetration of the side pieces into the panel / wings ----------------------------------------------------
TP = {k: obj_tree(D.objects[k]) for k in ('CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R')}
pen = {}
for tn in TARGETS + ['%s_%s' % (n, s) for n in ('CKPT_StowWall', 'CKPT_StowDoor', 'CKPT_StowDoorClip', 'CKPT_AccessCover', 'CKPT_AccessCoverScrews', 'CKPT_SideReturn') for s in 'LR']:
    o = D.objects.get(tn)
    if o is None: continue
    t = obj_tree(o)
    for k, tp in TP.items():
        c = len(t.overlap(tp))
        if c: pen.setdefault(tn, {})[k] = c
R['penetration_after'] = pen
if OUT != '-':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R)[:3000])
