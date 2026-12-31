"""DO328JET sw5 r4 (2026-11-11; r3 + old wall / moulding / forward liner cut by the wing outline (no slivers proud of the wing), band rails smoothed over the wing-edge corner, rounded outboard band end): forward side wall refit to the photo-traced wing edge + sill band.  REVIEW COPY ONLY (never main).
Run on main (panel3 r4 + coaming r6, side framing hidden).  What it does, per side (L sg=+1 / R sg=-1), in the panel frame
(u along x, v up the panel, d aft from the panel origin; wing face at d = DF):
 0. shows the hidden side framing again (stow wall / door / clip / access cover / forward liner / window moulding); PanelFill and
    GSEnd8_PanelPatch stay hidden (patches for the old wing).
 1. CKPT_SideWallFwd_<s> (M_CkLiner): new forward wall surface from the wing's outer edge (tucked 1.5 mm inside the edge, 3 mm
    behind the wing face, so the seam is the wing edge itself) aft to the existing stow wall (lower part) / the moulding cove (top),
    v 0.04 .. 0.2035 (where the band lip meets the wing edge).  Sections: bottom row = the old wall surface, top row = the moulding
    surface (sampled), between them cubic sections leaving the edge straight aft (low) turning to the cove slant (top), C1 into the
    old wall at the join J(v); last 6 mm tucked 1.5 mm behind the old surface.
 2. the old stow wall / moulding / forward liner are cut away in front of the join (prism in v,d), so nothing sits proud of the wing
    and nothing doubles the new surface.  The door, clip and access cover are untouched.
 3. CKPT_SillBand_<s> (M_CkLiner): slim light lip, straight lower edge v = 0.213 - 0.215 (|u| - 0.534) (r4 pano trace, checked on
    the blue photo), from the PFD top-left corner to the glareshield-end tip (|u| 0.725); 12 mm tall, 2.5 mm proud of the surface.
usage: blender -b <main.blend> --factory-startup --python sw5_build_r1.py -- <out.blend|-> <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = argv[0], argv[1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
t00 = time.time()
c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
P0 = Vector((0.0, 3.167, 2.540)); UU = Vector((1, 0, 0)); VV = Vector((0, -s8, c8)); DD = Vector((0, c8, s8))
DF = 0.1476
V_B, V_TOP = 0.065, 0.2035
CAM = {"C": [-0.039122, 4.550682, 3.166414], "R": [[-0.99972325, -0.02322183, -0.00376302], [-0.00295838, 0.28279268, -0.95917649], [0.02333799, -0.95889991, -0.28278312]], "f": 1340, "cx": 1288.0, "cy": 858.5}
# band lower edge in the D-CPWF centre photo (2576 px): LH y = 952.7 - 0.2556 (x - 490), RH y = 911.7 + 0.317 (x - 1903.3)
PH_LINES = {'L': (484.0, 712.0, 952.7, -0.2556, 490.0), 'R': (1872.0, 2118.0, 911.7, 0.317, 1903.3)}
BAND_H2, BAND_T2 = 0.010, 0.003
TUCK_IN, TUCK_BACK = 0.0015, 0.003
BAND_U0, BAND_U1, BAND_H, BAND_T = 0.548, 0.725, 0.012, 0.0025
NS, VSTEP = 28, 0.004
def Wv(u, v, d): return P0 + float(u) * UU + float(v) * VV + float(d) * DD
def Lv(p): q = p - P0; return (q.dot(UU), q.dot(VV), q.dot(DD))
def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def lip_v(au): return 0.213 - 0.215 * (au - 0.534)
def dJ_of(v): return 0.24 + 0.08 * ss((v - 0.08) / 0.10)
R = {'warn': [], 'sides': {}}
# ---- 0. show the side framing ------------------------------------------------------------------------------------------------
SHOW = ['CKPT_StowWall_%s', 'CKPT_StowDoor_%s', 'CKPT_StowDoorClip_%s', 'CKPT_AccessCover_%s', 'CKPT_AccessCoverScrews_%s', 'CKPT_Liner_SideFwd_%s']
shown = []
for s in 'LR':
    for n in SHOW:
        o = D.objects.get(n % s)
        if o is None: R['warn'].append('missing ' + n % s); continue
        o.hide_render = False; o.hide_viewport = False
        if 'panel3_hidden' in o.keys(): del o['panel3_hidden']
        shown.append(o.name)
o = D.objects['CKPT_WinMould']; o.hide_render = False; o.hide_viewport = False
if 'panel3_hidden' in o.keys(): del o['panel3_hidden']
shown.append(o.name); R['shown'] = shown
vl.update()
def tree_of(names):
    dg = bpy.context.evaluated_depsgraph_get(); V = []; F = []
    for n in names:
        o = D.objects.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in me.vertices]; F += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
def ray_u(tree, sg, v, d, u0, umax=1.20):
    hit = tree.ray_cast(Wv(sg * u0, v, d), sg * UU, umax - u0)
    return None if hit[0] is None else abs(Lv(hit[0])[0])
def wing_outline(side):
    o = D.objects['CKPT_PanelWing_%s' % side]; M = o.matrix_world; N = M.inverted().transposed().to_3x3()
    bm = bmesh.new(); bm.from_mesh(o.data)
    front = [f for f in bm.faces if (N @ f.normal).normalized().dot(DD) > 0.95 and Lv(M @ f.calc_center_median())[2] > DF - 0.003]
    fs = set(front); edges = [e for f in front for e in f.edges if sum(1 for g in e.link_faces if g in fs) == 1]
    pts = set()
    for e in edges:
        for vv in e.verts:
            u, v, d = Lv(M @ vv.co); pts.add((round(abs(u), 5), round(v, 5)))
    bm.free()
    P = np.array(sorted([p for p in pts if p[0] > 0.5612 and p[1] > -0.0425], key=lambda p: p[1]))
    return P
def resample(poly, n):
    poly = np.asarray(poly, float); seg = np.linalg.norm(np.diff(poly, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]
    if s[-1] <= 1e-9: return np.repeat(poly[:1], n, 0)
    t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, poly[:, 0]), np.interp(t, s, poly[:, 1])], 1)
def bez(p0, p1, p2, p3, n=80):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
mat = D.materials.get('M_CkLiner')
def new_obj(name, bm, ref):
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    ob = D.objects.new(name, me)
    for c in (ref.users_collection if ref else [sc.collection]): c.objects.link(ob)
    return ob
def cut_prism(target, sg, poly_vd, u_lo, u_hi, tag):
    """boolean-difference target with the prism {(v,d) in poly_vd} x {sg*u in [u_lo,u_hi]}"""
    bm = bmesh.new(); n = len(poly_vd)
    a = [bm.verts.new(Wv(sg * u_lo, v, d)) for v, d in poly_vd]; b = [bm.verts.new(Wv(sg * u_hi, v, d)) for v, d in poly_vd]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new([a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('SW5_CUT_' + tag); bm.to_mesh(me); bm.free(); cut = D.objects.new(me.name, me); sc.collection.objects.link(cut)
    if target.data.users > 1: target.data = target.data.copy()
    f0 = len(target.data.polygons)
    md = target.modifiers.new('SW5_cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    try: md.use_hole_tolerant = True
    except Exception: pass
    with bpy.context.temp_override(object=target, active_object=target): bpy.ops.object.modifier_apply(modifier=md.name)
    D.objects.remove(cut); D.meshes.remove(me)
    return {'faces_before': f0, 'faces_after': len(target.data.polygons)}
VS = np.round(np.arange(V_B, V_TOP + 1e-9, VSTEP), 5)
if VS[-1] < V_TOP - 1e-6: VS = np.r_[VS, V_TOP]
for side, sg in (('L', 1.0), ('R', -1.0)):
    rep = {}
    H = wing_outline(side); e_of = lambda v: float(np.interp(v, H[:, 1], H[:, 0]))
    rep['outline'] = {'n': len(H), 'v': [float(H[0, 1]), float(H[-1, 1])], 'u_at': {str(v): round(e_of(v), 4) for v in (0.0, 0.05, 0.10, 0.15, 0.20)}}
    wall = D.objects['CKPT_StowWall_%s' % side]; mould = D.objects['CKPT_WinMould']
    T_wall = tree_of([wall.name]); T_mould = tree_of([mould.name]); T_wm = tree_of([wall.name, mould.name])
    # ---- 1. sections ----
    SEC = []; JJ = []; info = []
    # top row: moulding surface at V_TOP (visible envelope, rays outboard at fixed d)
    def sampled(tree, v, d1, u_start):
        pts = []
        for d in np.linspace(DF - 0.001, d1, 40):
            u = ray_u(tree, sg, v, d, u_start)
            if u is not None: pts.append((u, d))
        return np.array(pts)
    eT = e_of(V_TOP); dT = dJ_of(V_TOP)
    top = sampled(T_mould, V_TOP, dT, eT - 0.002)
    eB = e_of(V_B); dB = dJ_of(V_B)
    bot = sampled(T_wall, V_B, dB, eB - 0.006)
    rep['top_samples'] = len(top); rep['bot_samples'] = len(bot)
    if len(top) < 10 or len(bot) < 10: R['warn'].append('%s: few samples top %d bot %d' % (side, len(top), len(bot)))
    t_cove = np.array([0.90, 0.43]); t_cove /= np.linalg.norm(t_cove)
    raw = []
    for v in VS:
        e = e_of(v); dJ = dJ_of(v)
        tr = T_wall if v <= 0.184 else T_wm
        uJ = ray_u(tr, sg, v, dJ, e + 0.004, 0.80)
        if uJ is None: uJ = ray_u(T_wm, sg, v, dJ, e + 0.004, 0.80)
        up_ = ray_u(tr, sg, v, dJ + 0.012, e + 0.004, 0.82); dn_ = ray_u(tr, sg, v, dJ - 0.012, e + 0.004, 0.80)
        sl = (up_ - dn_) / 0.024 if (up_ is not None and dn_ is not None) else np.nan
        raw.append((v, np.nan if uJ is None else uJ, sl))
    RA = np.array(raw); okm = ~np.isnan(RA[:, 1])
    def robust_fit(x, y, deg):
        m = ~np.isnan(y); c = np.polyfit(x[m], y[m], deg)
        for _ in range(3):
            r = y - np.polyval(c, x); m = ~np.isnan(y) & (np.abs(np.nan_to_num(r, nan=9)) < max(0.006, 2.5 * np.nanstd(r[m])))
            c = np.polyfit(x[m], y[m], deg)
        return c, int((~m & ~np.isnan(y)).sum())
    cJ, rejJ = robust_fit(RA[:, 0], RA[:, 1], 3); cS, rejS = robust_fit(RA[:, 0], RA[:, 2], 2)
    rep['J_fit'] = {'rejected_uJ': rejJ, 'rejected_slope': rejS, 'raw_uJ_max_dev_mm': round(float(np.nanmax(np.abs(RA[:, 1] - np.polyval(cJ, RA[:, 0])))) * 1000, 1)}
    for v in VS:
        e = e_of(v); dJ = dJ_of(v)
        uJ = float(np.polyval(cJ, v)); sl = float(np.polyval(cS, v))
        tJ = np.array([sl, 1.0]); tJ /= np.linalg.norm(tJ)
        Pc = np.array([e - TUCK_IN, DF - TUCK_BACK]); J = np.array([uJ, dJ]); L = np.linalg.norm(J - Pc)
        w = ss((v - 0.12) / 0.07)
        t0 = (1 - w) * np.array([0.0, 1.0]) + w * t_cove; t0 /= np.linalg.norm(t0)
        cur = bez(Pc, Pc + 0.45 * L * t0, J - 0.45 * L * tJ, J)
        cur = resample(cur, NS)
        wt = ss((v - 0.183) / (V_TOP - 0.183)); wb = 1 - ss((v - V_B) / 0.03)
        if wt > 0:
            tt = resample(np.vstack([Pc, top[top[:, 1] > Pc[1] + 0.002], J]), NS); cur = (1 - wt) * cur + wt * tt
        if wb > 0:
            bb = resample(np.vstack([Pc, bot[bot[:, 1] > Pc[1] + 0.002], J]), NS); cur = (1 - wb) * cur + wb * bb
        # never inside the wing outline in front of the wing face
        m = (cur[:, 1] > DF - 0.001) & (cur[:, 0] < e - TUCK_IN); cur[m, 0] = e - TUCK_IN
        # tuck: 6 mm past J along tJ, 1.5 mm behind the old surface (outboard)
        nrm = np.array([tJ[1], -tJ[0]])                     # outboard-forward of the surface
        tail = J + 0.006 * tJ + 0.0015 * nrm
        cur = np.vstack([cur, tail])
        SEC.append((v, cur)); JJ.append((v, dJ, uJ)); info.append({'v': round(float(v), 3), 'e': round(e, 4), 'J': [round(uJ, 4), round(dJ, 4)], 'w': round(w, 2)})
    rep['rows'] = len(SEC); rep['sections'] = info[::5]
    bm = bmesh.new(); grid = []
    for v, cur in SEC: grid.append([bm.verts.new(Wv(sg * u, v, d)) for u, d in cur])
    for i in range(len(grid) - 1):
        for j in range(len(grid[i]) - 1):
            q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            bm.faces.new(q if sg > 0 else q[::-1])
    bm.normal_update()
    # face the cabin: normal should point inboard / aft
    cen = Wv(0.0, 0.10, 0.9)
    flip = sum(1 for f in bm.faces if f.normal.dot(cen - f.calc_center_median()) < 0) > len(bm.faces) / 2
    if flip:
        for f in bm.faces: f.normal_flip()
    patch = new_obj('CKPT_SideWallFwd_%s' % side, bm, wall)
    patch['detail_sw5'] = 'sw5 r4 2026-11-11: forward side wall from the photo-traced wing edge to the stow wall / cove (review copy)'
    rep['patch'] = {'faces': len(patch.data.polygons), 'flipped': flip}
    # ---- 2. cuts in front of the join ----
    poly = [(V_B, -0.25)] + [(float(v), float(dJ_of(v))) for v in np.linspace(V_B, V_TOP, 30)] + [(V_TOP, -0.25)]
    rep['cut_wall'] = cut_prism(wall, sg, poly, 0.45, 1.15, 'W' + side)
    poly_m = [(V_B, -0.25)] + [(float(v), float(dJ_of(v))) for v in np.linspace(V_B, V_TOP, 30)] + [(V_TOP, -0.25)]
    rep['cut_mould'] = cut_prism(mould, sg, poly_m, 0.50, 0.80, 'M' + side)
    # outline prism: nothing of the old pieces in front of the wing face inside the (0.6 mm offset) wing outline
    Ho = [(float(a) + 0.0006, float(b)) for a, b in H] + [(0.5584, float(H[-1, 1]) + 0.006), (0.5584, -0.0450), (float(H[0, 0]) + 0.0006, -0.0450)]
    def cut_outline(target, tag):
        bm = bmesh.new(); n = len(Ho)
        a = [bm.verts.new(Wv(sg * u, v, DF - 0.0015)) for u, v in Ho]; b = [bm.verts.new(Wv(sg * u, v, DF + 0.80)) for u, v in Ho]
        bm.faces.new(a); bm.faces.new(b[::-1])
        for i in range(n): bm.faces.new([a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = D.meshes.new('SW5_OCUT_' + tag); bm.to_mesh(me); bm.free(); cut = D.objects.new(me.name, me); sc.collection.objects.link(cut)
        f0 = len(target.data.polygons)
        md = target.modifiers.new('SW5_ocut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
        try: md.use_hole_tolerant = True
        except Exception: pass
        with bpy.context.temp_override(object=target, active_object=target): bpy.ops.object.modifier_apply(modifier=md.name)
        D.objects.remove(cut); D.meshes.remove(me)
        return {'faces_before': f0, 'faces_after': len(target.data.polygons)}
    rep['ocut'] = {}
    for tn in ('CKPT_StowWall_%s' % side, 'CKPT_WinMould', 'CKPT_Liner_SideFwd_%s' % side):
        t_ = D.objects.get(tn)
        if t_ is not None: rep['ocut'][tn] = cut_outline(t_, tn[-6:] + side)
    vl.update()
    # ---- checks ----
    me = patch.data; Pw = np.array([patch.matrix_world @ v.co for v in me.vertices])
    q = Pw - np.array(P0); uu, vv, dd = q @ np.array(UU), q @ np.array(VV), q @ np.array(DD)
    ins = np.array([abs(a) < e_of(b) - 0.002 for a, b in zip(uu, vv)]) & (dd > DF + 0.0005)
    rep['patch_inside_proud'] = int(ins.sum())
    dg = bpy.context.evaluated_depsgraph_get(); TP = tree_of(['CKPT_StowDoor_%s' % side])
    rep['patch_vs_door_overlap'] = len(tree_of([patch.name]).overlap(TP))
    R['sides'][side] = rep
vl.update()
# ---- 3. sill band from the photo (both sides averaged, mirrored) + fill over the wing tip ----
Cc = Vector(CAM['C']); Rm = np.array(CAM['R'])
def cam_dir(x, y):
    dc = np.array([(x - CAM['cx']) / CAM['f'], (y - CAM['cy']) / CAM['f'], 1.0]); dw = Rm.T @ dc; dw /= np.linalg.norm(dw); return Vector(dw)
TV = {s_: tree_of(['CKPT_SideWallFwd_%s' % s_, 'CKPT_PanelWing_%s' % s_, 'CKPT_Panel', 'CKPT_WinMould', 'CKPT_StowWall_%s' % s_]) for s_ in 'LR'}
pts = {}
for s_, (x0, x1, y0, k, xr) in PH_LINES.items():
    P = []
    for x in np.linspace(x0, x1, 40):
        y = y0 + k * (x - xr); hit = TV[s_].ray_cast(Cc, cam_dir(x, y), 3.0)
        if hit[0] is not None: u, v, d = Lv(hit[0]); P.append((abs(u), v, d))
    pts[s_] = np.array(P)
allp = np.vstack([pts['L'], pts['R']])
cf = np.polyfit(allp[:, 0], allp[:, 1], 2)
vb = lambda au: float(np.polyval(cf, au))
res = allp[:, 1] - np.polyval(cf, allp[:, 0])
u_in = max(0.552, max(pts['L'][:, 0].min(), pts['R'][:, 0].min()) if len(pts['L']) and len(pts['R']) else 0.552)
u_out = 0.5 * (pts['L'][:, 0].max() + pts['R'][:, 0].max())
R['band_fit'] = {'coef': [float(x) for x in cf], 'rms_mm': round(float(np.sqrt((res ** 2).mean()) * 1000), 2), 'u_range': [round(u_in, 4), round(u_out, 4)],
                 'L_u': [round(float(pts['L'][:, 0].min()), 4), round(float(pts['L'][:, 0].max()), 4)], 'R_u': [round(float(pts['R'][:, 0].min()), 4), round(float(pts['R'][:, 0].max()), 4)],
                 'LR_v_diff_mm_at': {str(a): round((float(np.interp(a, *pts['L'][np.argsort(pts['L'][:, 0])][:, :2].T)) - float(np.interp(a, *pts['R'][np.argsort(pts['R'][:, 0])][:, :2].T))) * 1000, 1) for a in (0.60, 0.65, 0.70)},
                 'v_at': {str(a): round(vb(a), 4) for a in (0.55, 0.60, 0.65, 0.70, 0.75)}, 'r4_lip_at': {str(a): round(lip_v(a), 4) for a in (0.55, 0.60, 0.65, 0.70, 0.75)}}
for side, sg in (('L', 1.0), ('R', -1.0)):
    rep = R['sides'][side]; wall = D.objects['CKPT_StowWall_%s' % side]
    H = wing_outline(side); e_of = lambda v: float(np.interp(v, H[:, 1], H[:, 0]))
    T_vis = TV[side]
    def surf(au, v):
        hit = T_vis.ray_cast(Wv(sg * au, v, 0.60), -DD, 0.60)
        if hit[0] is None: return None, None
        n = hit[1].copy()
        if n.dot(DD) < 0: n = -n
        return hit[0], n
    US = np.linspace(u_in, u_out, 72); lo = []; hi = []; KR = 6
    def rail(vals):
        P_, N_ = [], []
        for au, vv_ in vals:
            p, n = surf(au, vv_)
            if p is None: return None
            P_.append(np.array(p)); N_.append(np.array(n))
        P_ = np.array(P_); N_ = np.array(N_)
        q = P_ - np.array(P0); dd_ = q @ np.array(DD)
        k = np.array([1, 2, 3, 2, 1], float); k /= k.sum()
        ds = np.convolve(np.r_[dd_[:2], dd_, dd_[-2:]], k, 'valid'); dn = np.maximum(dd_, ds)
        P_ = P_ + (dn - dd_)[:, None] * np.array(DD)[None]
        return [(Vector(p), Vector(n)) for p, n in zip(P_, N_)]
    lo_v, hi_v = [], []
    for i, au in enumerate(US):
        v0 = vb(au); vm = v0 + BAND_H2 / 2
        t = (i - (len(US) - KR)) / KR if i >= len(US) - KR else -1.0
        c = math.sqrt(max(0.0, 1 - t * t)) if t >= 0 else 1.0
        c = max(c, 0.15)
        lo_v.append((au, vm - c * BAND_H2 / 2)); hi_v.append((au, vm + c * BAND_H2 / 2))
    lo = rail(lo_v); hi = rail(hi_v)
    if lo is None or hi is None: R['warn'].append('%s band rail miss' % side); lo, hi = [], []
    bm = bmesh.new(); A = []; B = []; C = []; Dd = []
    for (p0, n0), (p1, n1) in zip(lo, hi):
        A.append(bm.verts.new(p0 - 0.0005 * n0)); B.append(bm.verts.new(p0 + BAND_T2 * n0)); C.append(bm.verts.new(p1 + BAND_T2 * n1)); Dd.append(bm.verts.new(p1 - 0.0005 * n1))
    for i in range(len(A) - 1):
        for q in ([A[i], A[i + 1], B[i + 1], B[i]], [B[i], B[i + 1], C[i + 1], C[i]], [C[i], C[i + 1], Dd[i + 1], Dd[i]]):
            bm.faces.new(q if sg > 0 else q[::-1])
    for k in (0, len(A) - 1): bm.faces.new([A[k], B[k], C[k], Dd[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    band = new_obj('CKPT_SillBand_%s' % side, bm, wall)
    band['detail_sw5'] = 'sw5 r4 2026-11-11: sill band lip under the glareshield end; lower edge from the D-CPWF centre photo (camera solved on the DU bezels + pedestal, rms 6.9 px), L/R averaged (review copy)'
    rep['band'] = {'faces': len(band.data.polygons), 'stations': len(lo)}
    # fill over the wing tip above the band (light cove comes down to the band in the photos)
    ux = None
    for au in np.linspace(0.553, 0.70, 400):
        if au >= e_of(vb(au) + 0.006): ux = au; break
    poly = [(0.553, vb(0.553) + 0.006)] + [(au, vb(au) + 0.006) for au in np.linspace(0.553, ux, 12)[1:]]
    vtop_o = float(H[-1, 1])
    for v in np.linspace(vb(ux) + 0.006, vtop_o, 10)[1:]: poly.append((e_of(v) + 0.001, v))
    poly += [(0.559, 0.2135), (0.553, 0.2135)]
    bm = bmesh.new(); vs = [bm.verts.new(Wv(sg * au, v, DF + 0.0006)) for au, v in poly]
    f = bm.faces.new(vs if sg > 0 else vs[::-1]); bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(DD) < 0: f.normal_flip()
    fill = new_obj('CKPT_BandFill_%s' % side, bm, wall)
    fill['detail_sw5'] = 'sw5 r2: light fill on the wing tip between the sill band and the cove (review copy)'
    rep['fill'] = {'faces': len(fill.data.polygons), 'ux': round(float(ux), 4), 'v_cross': round(vb(ux), 4)}
vl.update()
if OUT != '-':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
R['secs'] = round(time.time() - t00, 1)
json.dump(R, open(REP, 'w'), indent=1); print('SW5_BUILD', json.dumps(R)[:2500])
