# Cabin batch B3 (LH overwing Type III exit) r1 candidate build (background Blender on the main, never saved over it):
#   blender -b <main> --python b3_build.py -- <out blend> <log json>
# Photos (S4): the exit's cabin panel is ~0.65-0.70 m wide with squarer corners, the window on its FORWARD part, the EXIT strip and
# pictograms ON the panel aft of the window, handle cover above the window, grip below; the exit-zone wall has the same bay panels as
# the rest of the cabin.  Frozen (ext5_freeze R2) parts are NOT modified: HATCH_TypeIII_L / _Trim / GLASS / cutters stay as they are.
#  1. ADD HATCH_TypeIII_L_InnerPanel (EXT_Doors, child of HATCH_TypeIII_L so it follows the open / remove animation): flat panel flush
#     with the sidewall panels, 0.704 x 0.978, corners r 0.04, holes for the window reveal (trim mouth + 3 mm) and the grip recess
#     (+4 mm); the handle cover (19.5 mm proud) passes through it; 6 mm outer returns, hole returns down to the trim face.
#  2. CAB_ExitTrimL (EXIT strip + pictos, was on the bare lining aft of the hatch) -> on the new panel: EXT_Doors, child of the hatch,
#     moved inboard onto the panel face.  CAB_ExitPlacard_L (above the window) moved inboard onto the panel face.
#  3. CAB_SidewallPanels_L: ADD exit-zone panels (B1 style): bay 10.771-11.659 (window 11.218), strip under the hatch, bay 12.369-13.42
#     (window 12.861); holes = the reveal mouth + 3 mm, hole returns down to the B1 lining patch.  Existing faces untouched.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, geometry
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b1_geom as G, b3_geom as G3
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath}
bpy.context.scene.frame_set(0)
O = bpy.data.objects
def wv(o):
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
pL, bz, hatch, trim, hous = O['CAB_SidewallPanels_L'], O['CAB_WinBezels'], O['HATCH_TypeIII_L'], O['HATCH_TypeIII_L_Trim'], O['HATCH_TypeIII_L_HdlHousing']
for n in ('HATCH_TypeIII_L', 'HATCH_TypeIII_L_Trim'): assert O[n].get('ext5_freeze') == 'R2'
VL = wv(pL)
FB = [list(p.vertices) for p in bz.data.polygons]; VB = wv(bz); comps, _ = G.components(len(VB), FB)
cents = [VB[c].mean(0) for c in comps if len(c) == 672]
ysL = np.array([c[1] for c in cents if c[0] > 0])
# the B1 panel FRONT faces (smooth, slot 0) lie exactly on the B1 wall (ruled along y): use their (z, x) samples directly (a binned
# minimum + polynomial is biased up to ~9 mm where the wall curves in fast near the top)
fv = sorted({v for p in pL.data.polygons if p.use_smooth and p.material_index == 0 for v in p.vertices})
FVw = VL[fv]; FVw = FVw[(FVw[:, 1] < 10.77) | (FVw[:, 1] > 13.42)]
zq = np.round(FVw[:, 2], 5); uz, inv = np.unique(zq, return_inverse=True)
ux = np.array([FVw[inv == i, 0].mean() for i in range(len(uz))]); spread = max(float(np.ptp(FVw[inv == i, 0])) for i in range(len(uz)))
WL = G.Wall(+1, uz, ux); log['wall_samples'] = int(len(uz)); log['wall_same_z_spread_mm'] = round(spread * 1000, 3)
log['wall_z'] = [round(float(uz.min()), 4), round(float(uz.max()), 4)]
off = lambda P: P[:, 0] - WL.f(P[:, 2])                     # + = outboard of the panel surface (LH)

allv, allf, kind = [], [], []
def mk_add():
    V, F, K = [], [], []
    def add(vs, fs, k):
        base = len(V); V.extend([tuple(v) for v in vs]); F.extend([tuple(base + i for i in f) for f in fs]); K.extend([k] * len(fs)); return base
    return V, F, K, add
def returns_depth(add, wall, pts, closed, away, depth):
    pts = list(pts); m = len(pts)
    F3 = np.array([wall.point(y, z) for y, z in pts]); R3 = np.array([F3[i] + depth(*pts[i]) * wall.n_out(pts[i][1]) for i in range(m)])
    vs = np.vstack([F3, R3]); fs = []
    for i in range(m if closed else m - 1):
        j = (i + 1) % m; dy, dz = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
        want = np.array((away * dz, -away * dy)); f = (i, j, m + j, m + i)
        nrm = np.cross(vs[f[1]] - vs[f[0]], vs[f[3]] - vs[f[0]])
        if nrm[1] * want[0] + nrm[2] * want[1] < 0: f = f[::-1]
        fs.append(f)
    add(vs, fs, 'R')
def ccw(L):
    L = np.asarray(L); A = 0.5 * np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1]); return L if A > 0 else L[::-1]
def inside(p, L):
    x, y = p; L = np.asarray(L); x0, y0 = L[:, 0], L[:, 1]; x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-300) + x0); return bool(c.sum() % 2)

# ------------------------------------------------------------------ 1. hatch inner panel
Vt = wv(trim); ot = off(Vt)
WC = np.array([11.962, 2.757])                                            # hatch window centre (CUTW / GLASS)
m = (np.abs(Vt[:, 1] - WC[0]) < 0.21) & (np.abs(Vt[:, 2] - WC[1]) < 0.31)
face = m & (ot > 0.006) & (ot < 0.0115); d_face = float(np.median(ot[face])); log['trim_face_off_mm'] = round(d_face * 1000, 2)
rev = m & (ot > d_face + 0.003)
_, mouth = G3.polar_outline(Vt[rev][:, 1:3], WC, nb=96, smooth_k=3)
win_hole = ccw(G3.offset_loop(mouth, 0.003))
log['window_hole_yz'] = [[round(float(win_hole[:, 0].min()), 4), round(float(win_hole[:, 0].max()), 4)], [round(float(win_hole[:, 1].min()), 4), round(float(win_hole[:, 1].max()), 4)]]
Vh = wv(hous); hb = [Vh[:, 1].min(), Vh[:, 1].max(), Vh[:, 2].min(), Vh[:, 2].max()]
hous_hole = ccw(G3.rrect_all(hb[0] + 0.001, hb[1] - 0.001, hb[2] + 0.001, hb[3] - 0.001, 0.004, step=0.02))
gi = [i for i, mm in enumerate(trim.data.materials) if mm and mm.name == 'M_GripDark'][0]
gv = sorted({v for p in trim.data.polygons if p.material_index == gi for v in p.vertices}); Vg = Vt[gv]
gb = [Vg[:, 1].min(), Vg[:, 1].max(), Vg[:, 2].min(), Vg[:, 2].max()]
grip_hole = ccw(G3.rrect_all(gb[0] - 0.004, gb[1] + 0.004, gb[2] - 0.004, gb[3] + 0.004, 0.008, step=0.015))
log['housing_yz'] = [round(float(x), 4) for x in hb]; log['grip_yz'] = [round(float(x), 4) for x in gb]
pm = [i for i, mm in enumerate(trim.data.materials) if mm and mm.name in ('M_PlacardWhite', 'M_ExitPlacards')]
pv = sorted({v for p in trim.data.polygons if p.material_index in pm for v in p.vertices}); Vp = Vt[pv]
log['trim_placards_yz'] = [round(float(x), 4) for x in (Vp[:, 1].min(), Vp[:, 1].max(), Vp[:, 2].min(), Vp[:, 2].max())]
HY0, HY1, HZ0, HZ1, HR = 11.662, 12.366, 2.203, 3.181, 0.04
Bh = ccw(G3.rrect_all(HY0, HY1, HZ0, HZ1, HR, step=0.03))
holes = [win_hole, grip_hole]          # no hole for the handle cover: it stands 19.5 mm proud and passes through the panel
for H in holes: assert all(inside(p, Bh) for p in H), 'hole outside the panel'
# CDT with interior Steiner points (2.5 cm) so the flat facets follow the curved wall
pts2 = [tuple(p) for p in Bh]; edges = []
def loop_edges(L, base):
    return [(base + i, base + (i + 1) % len(L)) for i in range(len(L))]
edges += loop_edges(Bh, 0)
for H in holes:
    b = len(pts2); pts2 += [tuple(p) for p in H]; edges += loop_edges(H, b)
allloop = np.array(pts2)
for y in np.arange(HY0 + 0.0125, HY1, 0.025):
    for z in np.arange(HZ0 + 0.0125, HZ1, 0.025):
        if not inside((y, z), Bh) or any(inside((y, z), H) for H in holes): continue
        if np.min(np.hypot(allloop[:, 0] - y, allloop[:, 1] - z)) < 0.009: continue
        pts2.append((y, z))
cdt = geometry.delaunay_2d_cdt([Vector(p) for p in pts2], edges, [], 1, 1e-7)
CV = np.array([[v.x, v.y] for v in cdt[0]]); tris = []
for f in cdt[2]:
    c = CV[list(f)].mean(0)
    if inside(c, Bh) and not any(inside(c, H) for H in holes): tris.append(tuple(f))
Vh_, Fh_, Kh_, addh = mk_add()
addh(np.array([WL.point(y, z) for y, z in CV]), tris, 'F')
G._returns(addh, WL, [tuple(p) for p in Bh], closed=True)
returns_depth(addh, WL, [tuple(p) for p in win_hole], True, -1, lambda y, z: d_face + 0.0005)
returns_depth(addh, WL, [tuple(p) for p in grip_hole], True, -1, lambda y, z: d_face + 0.0005)
VH, FH, kept = G.merge_verts(np.array(Vh_), Fh_, 1e-7); KH = [Kh_[i] for i in kept]
FH, nfl = G.orient_front(VH, FH, KH, WL)
log['inner_panel'] = dict(verts=len(VH), faces=len(FH), front=KH.count('F'), ret=KH.count('R'), flipped=nfl, tris=len(tris))

def make_mesh(name, V, F, K, mats):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    for mm in mats: me.materials.append(bpy.data.materials[mm])
    sm = [k == 'F' for k in K]; me.polygons.foreach_set('use_smooth', sm)
    ef = {}
    for pi, p in enumerate(me.polygons):
        for ek in p.edge_keys: ef.setdefault(ek, []).append(pi)
    sharp = [False] * len(me.edges)
    for ei, e in enumerate(me.edges):
        fs = ef.get(tuple(sorted(e.vertices)), [])
        if len(fs) == 2 and sm[fs[0]] != sm[fs[1]]: sharp[ei] = True
    att = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE'); att.data.foreach_set('value', sharp)
    me.validate(); me.update(); return me
me = make_mesh('HATCH_TypeIII_L_InnerPanel', VH, FH, KH, ['M_CabSidePanel'])
ip = bpy.data.objects.new('HATCH_TypeIII_L_InnerPanel', me)
for c in hatch.users_collection: c.objects.link(ip)
ip.parent = hatch; ip.matrix_parent_inverse = hatch.matrix_world.inverted()
ip['detail'] = ('Cabin panel of the LH Type III exit (B3 r1 2026-11-20, cabin photos S4): 0.704 x 0.978, corners r 0.04, flush with the '
                'sidewall panels, window reveal on its forward part, EXIT strip + pictos aft of the window, handle cover above, grip below. '
                'Added in front of the frozen HATCH_TypeIII_L_Trim (unchanged); child of the hatch (follows the open / remove animation).  Sizes ESTIMATED')
ip['b3'] = 'cab_b3 r1 2026-11-20'

# ------------------------------------------------------------------ 2. placards onto the panel face
def move_inboard(o, per_vertex):
    V = wv(o); ov = off(V)
    if per_vertex:                                                        # keep the relief: shift by the local (y / z neighbourhood) minimum offset
        sh = np.array([ov[(np.abs(V[:, 2] - z) < 0.012) & (np.abs(V[:, 1] - y) < 0.004)].min() for y, z in zip(V[:, 1], V[:, 2])]) + 0.001
    else: sh = np.full(len(V), ov.min() + 0.0008)
    log['moved_' + o.name] = [round(float(sh.min()) * 1000, 2), round(float(sh.max()) * 1000, 2)]
    Mi = np.array(o.matrix_world.inverted()); Vn = V.copy(); Vn[:, 0] -= sh
    Vloc = Vn @ Mi[:3, :3].T + Mi[:3, 3]; o.data.vertices.foreach_set('co', Vloc.ravel()); o.data.update()
et = O['CAB_ExitTrimL']
for c in list(et.users_collection): c.objects.unlink(et)
for c in hatch.users_collection: c.objects.link(et)
mw = et.matrix_world.copy(); et.parent = hatch; et.matrix_parent_inverse = hatch.matrix_world.inverted(); et.matrix_world = mw
bpy.context.view_layer.update()
move_inboard(et, True); et['b3'] = 'cab_b3 r1: moved from INT_Furnishing onto the exit panel (EXT_Doors, child of HATCH_TypeIII_L)'
move_inboard(O['CAB_ExitPlacard_L'], True); O['CAB_ExitPlacard_L']['b3'] = 'cab_b3 r1: moved inboard onto the exit panel face'

# ------------------------------------------------------------------ 3. exit-zone sidewall panels (appended to CAB_SidewallPanels_L)
lin = [i for i, mm in enumerate(pL.data.materials) if mm and mm.name == 'M_CabLiner'][0]
pf = [p for p in pL.data.polygons if p.material_index == lin]
Vs_, Fs_, Ks_, adds = mk_add()
for yc, y0, y1 in ((11.218, 10.771, 11.659), (12.861, 12.369, 13.420)):
    fs = [list(p.vertices) for p in pf if abs(VL[list(p.vertices)][:, 1].mean() - yc) < 0.3]
    ec = {}
    for f in fs:
        for i in range(len(f)): e = tuple(sorted((f[i], f[(i + 1) % len(f)]))); ec[e] = ec.get(e, 0) + 1
    bnd = [e for e, c in ec.items() if c == 1]; nb = {}
    for u, v in bnd: nb.setdefault(u, []).append(v); nb.setdefault(v, []).append(u)
    loops = []; seen = set()
    for s in nb:
        if s in seen: continue
        L = [s]; seen.add(s); prev = None; cur = s
        while True:
            nx = [w for w in nb[cur] if w != prev and w not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; L.append(cur); seen.add(cur)
        loops.append(L)
    area = lambda L: abs(0.5 * np.sum(VL[L, 1] * np.roll(VL[L, 2], -1) - np.roll(VL[L, 1], -1) * VL[L, 2]))
    inner = min(loops, key=area); P3 = VL[inner]
    hole = ccw(G3.offset_loop(P3[:, 1:3], -0.005))                        # patch hole = mouth + 8 mm -> mouth + 3 mm
    zo = np.argsort(P3[:, 2]); xz = (P3[zo, 2], P3[zo, 0])
    dep = lambda y, z, xz=xz: max(0.003, float(np.interp(z, *xz)) - float(WL.f(z)))
    c = hole.mean(0); hf = G.polar_fn(hole, c)
    B = G.rounded_rect(y0, y1, 2.06, 3.184, True, True)
    vs, fs2, (h0, hn), (b0, bn) = G.ring_mesh(B, hf, c, 5)
    adds(np.array([WL.point(y, z) for y, z in vs]), fs2, 'F')
    returns_depth(adds, WL, [tuple(vs[h0 + i]) for i in range(hn)], True, -1, dep)
    G._returns(adds, WL, [tuple(vs[b0 + i]) for i in range(bn)], closed=True)
    log['exit_bay_%.3f' % yc] = dict(loops=len(loops), hole_pts=len(hole), depth_mm=[round(dep(0, z) * 1000, 1) for z in (2.5, 2.75, 3.0)])
gv2, gf2 = G.grid_rect(11.659, 12.369, 2.06, 2.200)
adds(np.array([WL.point(y, z) for y, z in gv2]), gf2, 'F')
G._returns(adds, WL, [(11.659, 2.06), (12.369, 2.06), (12.369, 2.200), (11.659, 2.200)], closed=True)
VS, FS, kept = G.merge_verts(np.array(Vs_), Fs_, 1e-7); KS = [Ks_[i] for i in kept]
FS, nfl2 = G.orient_front(VS, FS, KS, WL)
Mi = np.array(pL.matrix_world.inverted()); VSl = VS @ Mi[:3, :3].T + Mi[:3, 3]
bm = bmesh.new(); bm.from_mesh(pL.data); n0f = len(bm.faces)
nv = [bm.verts.new(tuple(v)) for v in VSl]; bm.verts.ensure_lookup_table(); newf = []
for f, k in zip(FS, KS):
    try: fc = bm.faces.new([nv[i] for i in f])
    except ValueError: continue
    fc.material_index = 0; fc.smooth = (k == 'F'); newf.append(fc)
nsh = 0                                                                   # BMesh maps the sharp_edge attribute to BMEdge.smooth
for fc in newf:
    for e in fc.edges:
        lf = e.link_faces
        if len(lf) == 2 and lf[0].smooth != lf[1].smooth: e.smooth = False; nsh += 1
bm.to_mesh(pL.data); bm.free(); pL.data.validate(); pL.data.update()
pL['b3'] = 'cab_b3 r1 2026-11-20: exit-zone bay panels added (10.771-11.659, strip under the exit, 12.369-13.420)'
log['sidewall_L'] = dict(faces_before=n0f, faces_added=len(newf), front=KS.count('F'), ret=KS.count('R'), flipped=nfl2, sharp_new=nsh, sharp_total=int(sum(1 for e in pL.data.edges if e.use_edge_sharp)))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT
json.dump(log, open(LOG, 'w'), indent=1, default=str)
print('B3_BUILD_DONE')
