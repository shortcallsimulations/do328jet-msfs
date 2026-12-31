# DO328JET - LH cockpit side wall, max-detail pass r1 (2026-10-21) to the author's photo (= TMJ Furnishing p25 view).
# Camera solved on the side-console box + tiller + yoke (photosolve/sw cam2b, rms 14 px); the exterior side-glass edge lands on the
# photo's window line.  Wall items measured on the photo unrolled onto the wall (heights referenced to the console top 2.453).
#   CKPT_SidePanel_L    rebuilt: top ledge follows the window surround (was flat 2.742), new alcove + cup-pocket openings
#   CKPT_DocAlcove      rebuilt: taller arch (apex 2.79, was 2.712), wider forward reveal (3.495, was 3.536); floor / back ring /
#                       round door unchanged (door hinge 2.52)  -> CKPT_DocAlcoveFill retired (hidden)
#   CKPT_CupHolder_L    rebuilt: rounded wall pocket 3.875-4.105 x 2.49-2.735 + tray (pen cup aft, cup ring fwd)
#   CKPT_SideCBPanel_L  rebuilt: raised bezel 4.128-4.382 x 2.40-2.735, navy face, 6 strips x 8 breakers, legends
#   CKPT_StowDoor_L     rebuilt: 3.215-3.485 x 2.60-2.745, slanted forward edge, top pull recess, bottom tab
#   CKPT_ConsLtHood_L   NEW: moulded light hood under the dimmer knob; CKPT_ConsLt_L(+_Lit) turned to shine down from its underside
#   CKPT_ConsKnob_L(+_Base, _Click)  moved to (3.815, 2.756)
#   CKPT_StowUnit_L     squashed onto the photo: z about the floor x0.81 (top 2.478 -> 2.395), inboard face 0.87 -> 0.905
#   CKPT_ConsoleGrille_L NEW louvred grille 3.758-3.857 x 2.10-2.30 (3 columns x 18 slats); old grille faces cut from ConsoleTrim_L
#   M_TIL_Body          tiller colour -> slate blue (photo)
# MODES  review (background, saves a COPY):  blender -b <main> --python swd_build.py -- review <out_dir>
#        apply  (live UI, after the author's OK):  g = {'MODE': 'apply', 'REVIEW': <review json>}; exec(open(p).read(), g)
import bpy, bmesh, math, json, os, sys, time, hashlib, shutil, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
TOOLS = r"C:\dev\do328jet\blender\tools\ck\swd"
MAIN = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_swd.blend"
TAG = 'swd_r1'                                    # (property name kept for r2..r6)
GR = json.load(open(os.path.join(TOOLS, 'swd_grid.json')))
GX = np.array(GR['X']); GXF = np.array(GR['XF']); GY0, GZ0, GH = GR['Y0'], GR['Z0'], GR['H']; SZT = np.array(GR['SZ']); SY0, SH = GR['SY0'], GR['SH']
R = {'tag': TAG, 'warn': [], 'parts': {}}
D = bpy.data

# ---------------------------------------------------------------- surfaces
def _bil(G, y, z):
    fy = (y - GY0) / GH; fz = (z - GZ0) / GH
    i = min(max(int(math.floor(fy)), 0), G.shape[0] - 2); j = min(max(int(math.floor(fz)), 0), G.shape[1] - 2)
    ty = min(max(fy - i, 0.0), 1.0); tz = min(max(fz - j, 0.0), 1.0)
    return float(G[i, j] * (1 - ty) * (1 - tz) + G[i + 1, j] * ty * (1 - tz) + G[i, j + 1] * (1 - ty) * tz + G[i + 1, j + 1] * ty * tz)
def LX(y, z): return _bil(GX, y, z)                # the lining as it is (hole-filled): backs, pockets
def LXF(y, z): return _bil(GXF, y, z)              # smooth fit of the lining (r3): the panel face follows this
def sstep(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
Y_F, Y_T, Y_A, Y_STEP = 3.300, 3.470, 4.452, 3.901
DZ_IN = 0.040
def DZ(y): return DZ_IN * sstep((y - Y_F) / (Y_T - Y_F))
def FX(y, z):
    s_ = sstep((y - Y_F) / (Y_T - Y_F)); r = LX(y, z) - 0.001
    return min(s_ * (LXF(y, z) - DZ_IN) + (1 - s_) * r, r)
def NRM(y, z):                                     # into the cockpit (-x for LH)
    e = 0.004; gy = (FX(y + e, z) - FX(y - e, z)) / (2 * e); gz = (FX(y, z + e) - FX(y, z - e)) / (2 * e)
    return Vector((-1.0, gy, gz)).normalized()
def P(y, z, h=0.0):
    return Vector((FX(y, z), y, z)) + NRM(y, z) * h
def SZ(y):
    f = (y - SY0) / SH; i = min(max(int(math.floor(f)), 0), len(SZT) - 2); t = min(max(f - i, 0.0), 1.0)
    return float(SZT[i] * (1 - t) + SZT[i + 1] * t)
GL_FB, GL_AB = (3.5277, 2.8745), (4.3600, 2.7768)     # exterior side-glass bottom edge (glazing_v10 SW_CORNERS)
def GLZ(y):
    y = min(max(y, GL_FB[0]), GL_AB[0]); return GL_FB[1] + (GL_AB[1] - GL_FB[1]) * (y - GL_FB[0]) / (GL_AB[0] - GL_FB[0])
def ZT(y):                                         # r2: panel top ledge 12 mm under the glass edge (photo: the wall runs up to the window,
    if y <= 3.56: return 2.785                     # the surround's lip / flange hide behind it); forward: under the A-post foot (2.786)
    zs = GLZ(y) - 0.012
    if y < 3.62:
        t = sstep((y - 3.56) / 0.06); return 2.785 * (1 - t) + zs * t
    return zs
# stowage unit squash (photo): z about the floor, x about the wall-side back
SU_Z0, SU_KZ, SU_XB, SU_KX = 2.038, 0.81, 1.104, 0.85
Z_B1 = 2.395                                       # buried 58 mm in the console (as before)
Z_B2 = SU_Z0 + (2.276 - SU_Z0) * SU_KZ             # 2 mm into the (lowered) trough floor

# ---------------------------------------------------------------- 2D outlines (y, z)
def resample(poly, step, closed=True):
    out = []; n = len(poly)
    for k in range(n if closed else n - 1):
        a, b = Vector(poly[k]), Vector(poly[(k + 1) % n]); m = max(1, int(math.ceil((b - a).length / step)))
        out += [tuple(a + (b - a) * (i / m)) for i in range(m)]
    if not closed: out.append(tuple(poly[-1]))
    return out
def rrect(y0, y1, z0, z1, rt, rb, seg=6):
    """rounded rectangle, CCW in (y, z): top corners radius rt, bottom rb"""
    pts = []
    for (cy, cz, r, a0) in ((y1 - rb, z0 + rb, rb, -90), (y1 - rt, z1 - rt, rt, 0), (y0 + rt, z1 - rt, rt, 90), (y0 + rb, z0 + rb, rb, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg); pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts
def poly_round(corners, r, seg=5):
    """polygon with every corner rounded (radius r)"""
    out = []; n = len(corners)
    for k in range(n):
        p0, p1, p2 = Vector(corners[k - 1]), Vector(corners[k]), Vector(corners[(k + 1) % n])
        a = (p0 - p1).normalized(); b = (p2 - p1).normalized(); ang = math.acos(max(-1, min(1, a.dot(b))))
        d = r / math.tan(ang / 2); s = p1 + a * d; e = p1 + b * d
        c = p1 + (a + b).normalized() * (r / math.sin(ang / 2))
        a0 = math.atan2(s.y - c.y, s.x - c.x); a1 = math.atan2(e.y - c.y, e.x - c.x)
        da = a1 - a0
        while da > math.pi: da -= 2 * math.pi
        while da < -math.pi: da += 2 * math.pi
        for i in range(seg + 1):
            t = a0 + da * i / seg; out.append((c.x + r * math.cos(t), c.y + r * math.sin(t)))
    return out
def area2(poly): return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly)))
def ccw(poly): return poly if area2(poly) > 0 else poly[::-1]
def in_poly(pt, poly):
    x, y = pt; c = False
    for k in range(len(poly)):
        (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
# alcove opening at the panel face: floor (unchanged 2.467) F0 -> A0, aft side, arch (apex 2.79), slanted forward reveal
ALC_FLOOR = 2.467
def alcove_outline():
    pts = [(3.495 + (3.752 - 3.495) * i / 32, ALC_FLOOR) for i in range(32)]                       # floor fwd -> aft
    pts += [(3.752, ALC_FLOOR + (2.725 - ALC_FLOOR) * i / 29) for i in range(29)]                 # aft side up
    cy, cz, a, b = 3.661, 2.725, 0.091, 0.108                                                     # r2: apex 2.833 (photo)
    pts += [(cy + a * math.cos(math.radians(180.0 * k / 36)), cz + b * math.sin(math.radians(180.0 * k / 36))) for k in range(36)]
    f0, f1 = (3.570, 2.725), (3.495, ALC_FLOOR)
    pts += [(f0[0] + (f1[0] - f0[0]) * i / 30, f0[1] + (f1[1] - f0[1]) * i / 30) for i in range(30)]
    return pts                                     # 127 points, starts at the fwd-bottom corner, floor first
ALC = alcove_outline(); N_ALC_FLOOR = 32
CUP_Y0, CUP_Y1, CUP_Z0, CUP_Z1 = 3.886, 4.105, 2.505, 2.785          # r2: photo heights
CUP = rrect(CUP_Y0, CUP_Y1, CUP_Z0, CUP_Z1, 0.058, 0.022, 8)
REC = rrect(3.846, 3.882, 2.730, 2.786, 0.004, 0.004, 3)          # r6: 4 mm recess aft of the light fin (TMJ p25)
DOOR = poly_round([(3.485, 2.620), (3.485, 2.775), (3.220, 2.775), (3.330, 2.620)], 0.018, 5)
CB_OUT = rrect(4.128, 4.382, 2.395, 2.755, 0.014, 0.014, 4)
CB_IN = rrect(4.150, 4.360, 2.443, 2.725, 0.006, 0.006, 3)

# ---------------------------------------------------------------- mesh helpers
# Every builder collects V (Vectors), F (index tuples), M (material slot per face) and W (wanted normal per face: Vector, or None =
# keep the winding as built).  build_mesh orients the faces by W, then cleans up.
def coll_of(name, default='INT_SideWall'):
    o = D.objects.get(name)
    if o and o.users_collection: return o.users_collection[0]
    return D.collections.get(default) or D.collections['INT_Cockpit']
class MB:
    def __init__(self): self.V, self.F, self.M, self.W = [], [], [], []
    def v(self, p): self.V.append(Vector(p)); return len(self.V) - 1
    def f(self, idx, mi=0, want=None): self.F.append(tuple(idx)); self.M.append(mi); self.W.append(want)
    def quad(self, pts, mi=0, want=None):
        o = len(self.V); self.V += [Vector(p) for p in pts]; self.f(range(o, o + len(pts)), mi, want); return o
def build_mesh(name, mb, mats, smooth=True, sharp=40, uvnames=('UVMap',)):
    F = []
    for f, w in zip(mb.F, mb.W):
        if w is None: F.append(f); continue
        q = [mb.V[i] for i in f]; n = Vector()
        for k in range(len(q)): n += q[k].cross(q[(k + 1) % len(q)])            # Newell normal
        F.append(f if n.dot(w) >= 0 else tuple(reversed(f)))
    me = D.meshes.new(name); me.from_pydata([tuple(v) for v in mb.V], [], F); me.update()
    if len(me.polygons) == len(mb.M): me.polygons.foreach_set('material_index', list(mb.M))
    else: R['warn'].append('%s: polygon count %d != %d (material indices not set)' % (name, len(me.polygons), len(mb.M)))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(D.materials.get(m))
    for p in me.polygons: p.use_smooth = smooth
    if smooth: me.set_sharp_from_angle(angle=math.radians(sharp))
    for un in uvnames:                             # simple box projection (metres)
        uv = me.uv_layers.new(name=un)
        for p in me.polygons:
            n = p.normal; ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = ((co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y))
    me.update(); return me
def surf_patch(outer, holes, h_fn, grid=0.012):
    """CDT of a (y,z) region (outer + holes) mapped onto the face at height h_fn(y,z); returns V, tris, ring index lists, vco"""
    rings = [outer] + holes
    pts = []; edges = []; ring_idx = []
    for rg in rings:
        o = len(pts); pts += rg; ring_idx.append(list(range(o, o + len(rg))))
        edges += [(o + k, o + (k + 1) % len(rg)) for k in range(len(rg))]
    ys = [p[0] for p in outer]; zs = [p[1] for p in outer]
    B = np.array([p for rg in rings for p in rg])
    for i in range(int((max(ys) - min(ys)) / grid) + 1):
        for j in range(int((max(zs) - min(zs)) / grid) + 1):
            g = (min(ys) + (i + 0.5) * grid, min(zs) + (j + 0.5) * grid)
            if not in_poly(g, outer) or any(in_poly(g, hh) for hh in holes): continue
            if (((B - np.array(g)) ** 2).sum(1)).min() < (0.45 * grid) ** 2: continue
            pts.append(g)
    res = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-8)
    vco = [(v.x, v.y) for v in res[0]]; IM = {}
    for oi, origs in enumerate(res[3]):
        for ii in origs: IM[ii] = oi
    tris = []
    for f in res[2]:
        if len(f) != 3: continue
        c = (sum(vco[i][0] for i in f) / 3, sum(vco[i][1] for i in f) / 3)
        if in_poly(c, outer) and not any(in_poly(c, hh) for hh in holes): tris.append(tuple(f))
    V = [P(y, z, h_fn(y, z)) for (y, z) in vco]
    return V, tris, [[IM[i] for i in ri] for ri in ring_idx], vco
def add_patch(mb, outer, holes, h_fn, mi=0, grid=0.012):
    V, T, rings, vco = surf_patch(outer, holes, h_fn, grid); o = len(mb.V); mb.V += V
    for t in T:
        c = sum((V[i] for i in t), Vector()) / 3; mb.f([o + i for i in t], mi, NRM(c.y, c.z))
    return [[o + i for i in r] for r in rings], vco, o
def loft(mb, ra, rb, mi=0, want_fn=None, closed=True):
    n = len(ra)
    for k in range(n if closed else n - 1):
        a, b, c, d = ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]
        cc = (mb.V[a] + mb.V[b] + mb.V[c] + mb.V[d]) / 4
        mb.f((a, b, c, d), mi, want_fn(cc) if want_fn else None)
def add_cyl(mb, c, ax, r, h, mi, seg=16, cap=True, inner=None, mi_in=None):
    """cylinder from c along ax (length h), radius r (windings outward by construction); optional bore radius inner (tube)"""
    ax = ax.normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u); o = len(mb.V)
    for k in range(seg):
        a = 2 * math.pi * k / seg; d = u * math.cos(a) + w * math.sin(a); mb.V += [c + d * r, c + d * r + ax * h]
    for k in range(seg):
        k2 = (k + 1) % seg; mb.f((o + 2 * k, o + 2 * k2, o + 2 * k2 + 1, o + 2 * k + 1), mi)
    if inner is None and cap: mb.f([o + 2 * k + 1 for k in range(seg)], mi)
    elif inner is not None:
        oi = len(mb.V)
        for k in range(seg):
            a = 2 * math.pi * k / seg; d = u * math.cos(a) + w * math.sin(a); mb.V += [c + d * inner, c + d * inner + ax * h]
        for k in range(seg):
            k2 = (k + 1) % seg
            mb.f((oi + 2 * k + 1, oi + 2 * k2 + 1, oi + 2 * k2, oi + 2 * k), mi_in if mi_in is not None else mi)
            mb.f((o + 2 * k + 1, o + 2 * k2 + 1, oi + 2 * k2 + 1, oi + 2 * k + 1), mi)
    return o
def box_on_face(mb, y0, y1, z0, z1, h0, h1, mi):
    """small block standing on the face: (y,z) rectangle from height h0 to h1; outward windings"""
    lo = [P(y0, z0, h0), P(y1, z0, h0), P(y1, z1, h0), P(y0, z1, h0)]; hi = [P(y0, z0, h1), P(y1, z0, h1), P(y1, z1, h1), P(y0, z1, h1)]
    o = len(mb.V); mb.V += lo + hi; c = sum(lo + hi, Vector()) / 8
    for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [mb.V[o + i] for i in f]; cc = sum(q, Vector()) / 4; mb.f([o + i for i in f], mi, cc - c)
def swap_mesh(oname, me_new):
    o = D.objects[oname]; old = o.data; Mi = o.matrix_world.inverted()
    for v in me_new.vertices: v.co = Mi @ v.co              # world -> object space
    me_new.update(); nm = old.name
    old.name = nm + '_pre_swd'; old.use_fake_user = True; o.data = me_new; me_new.name = nm; o[TAG] = True; return o
def new_obj(name, me, coll):
    o = D.objects.get(name)
    if o: D.objects.remove(o, do_unlink=True)
    o = D.objects.new(name, me); coll.objects.link(o); o[TAG] = True; me.name = name; return o

# ---------------------------------------------------------------- 1 side panel
def build_panel():
    mb = MB()
    top = [(y, ZT(y)) for y in np.arange(Y_A, Y_F - 1e-9, -0.010)]
    outer = ccw(resample([(Y_F, Z_B1), (Y_STEP, Z_B1), (Y_STEP, Z_B2), (Y_A, Z_B2)] + top, 0.010))
    rings, vco, o = add_patch(mb, outer, [ccw(ALC), ccw(CUP), ccw(REC)], lambda y, z: 0.0)
    n_face = len(mb.F)
    ro = rings[0]; nb = len(ro); strips = 0
    cy, cz = sum(p[0] for p in outer) / nb, sum(p[1] for p in outer) / nb
    for k in range(nb):
        a, b = ro[k], ro[(k + 1) % nb]; ya, za = mb.V[a].y, mb.V[a].z; yb, zb = mb.V[b].y, mb.V[b].z
        if DZ(ya) < 0.0035 and DZ(yb) < 0.0035: continue
        t = Vector((0, yb - ya, zb - za)).normalized(); out = Vector((0, t.z, -t.y))   # outward of the CCW outline
        top = abs(za - ZT(ya)) < 1e-4 and abs(zb - ZT(yb)) < 1e-4 and max(ya, yb) < Y_A - 1e-4
        if top and min(ya, yb) >= Y_T:
            da = max(0.010, min(0.028, LX(ya, za) - mb.V[a].x - 0.003)); db = max(0.010, min(0.028, LX(yb, zb) - mb.V[b].x - 0.003))
            ia = mb.v((mb.V[a].x + da, ya, za)); ib = mb.v((mb.V[b].x + db, yb, zb))
            ja = mb.v((mb.V[a].x + da, ya, za - 0.025)); jb = mb.v((mb.V[b].x + db, yb, zb - 0.025))
            mb.f((a, b, ib, ia), 0, Vector((0, 0, 1))); mb.f((ia, ib, jb, ja), 0, Vector((1, 0, 0))); strips += 1; continue
        ia = mb.v((LX(ya, za) + 0.003, ya, za)); ib = mb.v((LX(yb, zb) + 0.003, yb, zb))
        mb.f((a, b, ib, ia), 0, out); strips += 1
    # recess walls + back (4 mm)
    rr = rings[3]; ry, rz = sum(mb.V[i].y for i in rr) / len(rr), sum(mb.V[i].z for i in rr) / len(rr)
    rb = [mb.v(P(mb.V[i].y, mb.V[i].z, -0.004)) for i in rr]
    loft(mb, rr, rb, 0, lambda c: Vector((0, ry - c.y, rz - c.z)))
    rc = mb.v(P(ry, rz, -0.004))
    for k in range(len(rb)): mb.f((rb[k], rb[(k + 1) % len(rb)], rc), 0, NRM(ry, rz))
    me = build_mesh('SWD_SidePanel_L', mb, ['M_CkLiner'])
    R['parts']['panel'] = {'tris': len(me.polygons), 'face_tris': n_face, 'strips': strips,
                           'top': {str(y): round(ZT(y), 3) for y in (3.40, 3.60, 3.66, 3.80, 4.00, 4.30, 4.45)}}
    return me, rings, mb.V

# ---------------------------------------------------------------- 2 alcove: new face ring -> old lining ring -> old back ring
def ring_param(pts, nfloor_out=24, nrest_out=104):
    """closed ring (Vectors, polygon order) -> resampled ring starting at the fwd-bottom corner, floor first (fwd -> aft)"""
    zmin = min(p.z for p in pts); n = len(pts)
    fl = [i for i, p in enumerate(pts) if p.z < zmin + 0.006]
    i_f = min(fl, key=lambda i: pts[i].y); i_a = max(fl, key=lambda i: pts[i].y)
    def walk(i0, i1, step):
        out = [i0]; i = i0
        while i != i1: i = (i + step) % n; out.append(i)
        return out
    w1 = walk(i_f, i_a, 1); w2 = walk(i_f, i_a, -1)
    floor, step = (w1, 1) if max(abs(pts[i].z - zmin) for i in w1) < 0.012 else (w2, -1)
    rest = walk(i_a, i_f, step)
    def rs(idx, m):
        q = [pts[i] for i in idx]; L = [0.0]
        for k in range(1, len(q)): L.append(L[-1] + (q[k] - q[k - 1]).length)
        out = []
        for t in np.linspace(0, L[-1], m + 1)[:-1]:
            k = min(max(1, int(np.searchsorted(L, t, side='right'))), len(q) - 1)
            u = (t - L[k - 1]) / max(L[k] - L[k - 1], 1e-12); out.append(q[k - 1].lerp(q[k], u))
        return out
    return rs(floor, nfloor_out) + rs(rest, nrest_out)
def old_alcove_rings():
    alc = D.objects['CKPT_DocAlcove']; me = alc.data; Ma = alc.matrix_world; nv = len(me.vertices) // 2
    A = [Ma @ me.vertices[i].co for i in range(nv)]; B = [Ma @ me.vertices[nv + i].co for i in range(nv)]
    fr, bk = (A, B) if sum(p.x for p in A) < sum(p.x for p in B) else (B, A)
    def order(r):
        c = sum(r, Vector()) / len(r); return sorted(r, key=lambda p: math.atan2(p.z - c.z, p.y - c.y))
    return order(fr), order(bk)
def ring_by_angle(pts, nang=160, c=None):
    """closed ring (Vectors in polygon order) -> nang points where rays from its (y,z) centre at fixed angles cut it (x interpolated)"""
    if c is None:
        ys = [p.y for p in pts]; zs = [p.z for p in pts]; c = ((min(ys) + max(ys)) / 2, min(zs) + 0.45 * (max(zs) - min(zs)))
    out = []; n = len(pts)
    for k in range(nang):
        th = -math.pi / 2 + 2 * math.pi * k / nang; d = (math.cos(th), math.sin(th)); best = None
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            ey, ez = q.y - p.y, q.z - p.z; den = d[0] * (-ez) - d[1] * (-ey)
            if abs(den) < 1e-14: continue
            ry, rz = p.y - c[0], p.z - c[1]
            t = (ry * (-ez) - rz * (-ey)) / den; u = (d[0] * rz - d[1] * ry) / den
            if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best[0]): best = (t, p.lerp(q, u))
        out.append(best[1] if best else out[-1].copy())
    return out
OLD_FR2D = []
def cut_liner_alcove():
    o = D.objects['CKPT_Liner']; me = o.data; Mw = o.matrix_world; new = me.copy()
    bm = bmesh.new(); bm.from_mesh(new); kill = []
    for f in bm.faces:
        c = Mw @ f.calc_center_median()
        if 0.85 < c.x < 1.03 and 3.45 < c.y < 3.80 and in_poly((c.y, c.z), ALC) and not in_poly((c.y, c.z), OLD_FR2D): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(new); bm.free()
    nm = me.name; me.name = nm + '_pre_swd'; me.use_fake_user = True; o.data = new; new.name = nm; o[TAG] = True
    R['parts']['liner_cut'] = len(kill)
def build_alcove(face_pts):
    mb = MB(); fr0, bk0 = old_alcove_rings(); OLD_FR2D[:] = [(p.y, p.z) for p in fr0]
    rf, rl, rb = ring_by_angle(face_pts), ring_by_angle(fr0), ring_by_angle(bk0)
    n = len(rf); o = len(mb.V); mb.V += rf + rl + rb
    ia, ib, ic = list(range(o, o + n)), list(range(o + n, o + 2 * n)), list(range(o + 2 * n, o + 3 * n))
    def want(cc):                                  # walls look at the alcove's axis (floor faces up)
        a = Vector((cc.x, 3.655, 2.60)); return a - cc
    loft(mb, ia, ib, 0, want); loft(mb, ib, ic, 0, want)
    me = build_mesh('SWD_DocAlcove', mb, ['M_CkLiner'], sharp=50)
    R['parts']['alcove'] = {'ring': n, 'face_y': [round(min(p.y for p in rf), 3), round(max(p.y for p in rf), 3)],
                            'face_z': [round(min(p.z for p in rf), 3), round(max(p.z for p in rf), 3)],
                            'lining_z': [round(min(p.z for p in rl), 3), round(max(p.z for p in rl), 3)],
                            'back_y': [round(min(p.y for p in rb), 3), round(max(p.y for p in rb), 3)],
                            'back_z': [round(min(p.z for p in rb), 3), round(max(p.z for p in rb), 3)]}
    return me

# ---------------------------------------------------------------- 3 cup holder: pocket + tray
def build_cup():
    mb = MB(); ring = ccw(CUP); n = len(ring)
    cy, cz = sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n
    fr = [mb.v(P(y, z)) for (y, z) in ring]; bk = [mb.v((LX(y, z) - 0.003, y, z)) for (y, z) in ring]
    loft(mb, fr, bk, 0, lambda c: Vector((0, cy - c.y, cz - c.z)))                           # pocket walls (into the pocket)
    ic = mb.v((LX(cy, cz) - 0.003, cy, cz))
    for k in range(n): mb.f((bk[k], bk[(k + 1) % n], ic), 0, Vector((-1, 0, 0)))             # pocket back
    # tray in the pocket bottom: pocket back -> 45 mm in front of the face; rim WL 2.585
    zb, zt = CUP_Z0 + 0.0005, CUP_Z0 + 0.095; y0, y1 = CUP_Y0 + 0.006, CUP_Y1 - 0.006
    xb = max(LX(y, zb) for y in (y0, y1)) - 0.004; xfb = min(FX(y, zb) for y in (y0, y1)) - 0.028    # pen box front 28 mm proud
    rc = 0.034; cupc = (xb - 0.046, y0 + rc + 0.010)                                                # cup ring bulges ~2 cm further
    box = poly_round([(xb, cupc[1]), (xfb, cupc[1]), (xfb, y1), (xb, y1)], 0.010, 3)
    circ = [(cupc[0] + (rc + 0.009) * math.cos(2 * math.pi * k / 40), cupc[1] + (rc + 0.009) * math.sin(2 * math.pi * k / 40)) for k in range(40)]
    back = [(xb, y0 + 0.004), (xb, y1)]
    def hull(P2):
        P2 = sorted(set(P2)); lo_, up_ = [], []
        for p in P2:
            while len(lo_) >= 2 and (lo_[-1][0] - lo_[-2][0]) * (p[1] - lo_[-2][1]) - (lo_[-1][1] - lo_[-2][1]) * (p[0] - lo_[-2][0]) <= 0: lo_.pop()
            lo_.append(p)
        for p in reversed(P2):
            while len(up_) >= 2 and (up_[-1][0] - up_[-2][0]) * (p[1] - up_[-2][1]) - (up_[-1][1] - up_[-2][1]) * (p[0] - up_[-2][0]) <= 0: up_.pop()
            up_.append(p)
        return lo_[:-1] + up_[:-1]
    plan = ccw(hull([(round(a, 6), round(b, 6)) for (a, b) in box + circ + back]))
    xf = min(p[0] for p in plan)
    tc = Vector(((xf + xb) / 2, (y0 + y1) / 2, (zb + zt) / 2))
    lo = [mb.v((x, y, zb)) for (x, y) in plan]; hi = [mb.v((x, y, zt)) for (x, y) in plan]
    loft(mb, lo, hi, 0, lambda c: Vector((c.x - tc.x, c.y - tc.y, 0)))                       # tray walls
    mb.f(lo, 0, Vector((0, 0, -1)))                                                            # tray bottom
    hole = ccw([(cupc[0] + rc * math.cos(2 * math.pi * k / 24), cupc[1] + rc * math.sin(2 * math.pi * k / 24)) for k in range(24)])
    pen = ccw([(xfb + 0.008, cupc[1] + rc + 0.022), (xb - 0.008, cupc[1] + rc + 0.022), (xb - 0.008, y1 - 0.009), (xfb + 0.008, y1 - 0.009)])
    pts = plan + hole + pen; ed = []; off = 0
    for rg in (plan, hole, pen): ed += [(off + k, off + (k + 1) % len(rg)) for k in range(len(rg))]; off += len(rg)
    res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-9); vco = [(v.x, v.y) for v in res[0]]
    ot = len(mb.V); mb.V += [Vector((x, y, zt)) for (x, y) in vco]
    for f in res[2]:
        if len(f) != 3: continue
        c = (sum(vco[i][0] for i in f) / 3, sum(vco[i][1] for i in f) / 3)
        if in_poly(c, plan) and not in_poly(c, hole) and not in_poly(c, pen): mb.f([ot + i for i in f], 0, Vector((0, 0, 1)))
    # cup bore (dark, bottom 13 mm above the tray bottom) and pen well (dark, 20 mm)
    for (rg, zbot) in ((hole, zb + 0.013), (pen, zb + 0.020)):
        a = [mb.v((x, y, zt)) for (x, y) in rg]; b = [mb.v((x, y, zbot)) for (x, y) in rg]
        gc = Vector((sum(p[0] for p in rg) / len(rg), sum(p[1] for p in rg) / len(rg), 0))
        loft(mb, a, b, 1, lambda c, gc=gc: Vector((gc.x - c.x, gc.y - c.y, 0))); mb.f(b, 1, Vector((0, 0, 1)))
    add_cyl(mb, Vector((cupc[0], cupc[1], zt)), Vector((0, 0, 1)), rc + 0.004, 0.003, 0, seg=24, inner=rc, mi_in=1)   # cup rim
    for yy in (0.25, 0.5, 0.75):                                                               # pen-cup drain holes on the front
        y = pen[0][1] + (pen[2][1] - pen[0][1]) * yy
        add_cyl(mb, Vector((xfb - 0.0002, y, (zb + zt) / 2)), Vector((-1, 0, 0)), 0.0035, 0.0006, 1, seg=10)
    me = build_mesh('SWD_CupHolder_L', mb, ['M_CkLiner', 'M_GripDark'], sharp=35)
    R['parts']['cup'] = {'tris': len(me.polygons), 'tray_front_x': round(xf, 4), 'pocket_depth_mm': round((LX(cy, cz) - 0.003 - FX(cy, cz)) * 1000, 1)}
    return me

# ---------------------------------------------------------------- 4 CB panel
def build_cb():
    mb = MB(); HB, HF = 0.014, 0.009
    out_, in_ = ccw(CB_OUT), ccw(CB_IN)
    c3 = P(4.255, 2.5675)
    rings, vco, o = add_patch(mb, out_, [in_], lambda y, z: HB, mi=0, grid=0.02)            # bezel front
    ro = [mb.v(P(y, z, 0.0)) for (y, z) in out_]
    loft(mb, rings[0], ro, 0, lambda c: (c - c3) - NRM(c.y, c.z) * (c - c3).dot(NRM(c.y, c.z)))   # outer wall: outward
    ri = [mb.v(P(y, z, HF)) for (y, z) in in_]
    loft(mb, rings[1], ri, 0, lambda c: (c3 - c) - NRM(c.y, c.z) * (c3 - c).dot(NRM(c.y, c.z)))   # inner wall: towards the opening
    add_patch(mb, ccw(rrect(4.148, 4.362, 2.441, 2.727, 0.006, 0.006, 3)), [], lambda y, z: HF, mi=1, grid=0.02)   # navy face
    z0, z1, ns = 2.447, 2.722, 6; pz = (z1 - z0) / ns; ys = [4.172 + j * 0.0237 for j in range(8)]
    def flat(y0, y1, za, zb):
        mb.quad([P(y0, za, HF + 0.0004), P(y1, za, HF + 0.0004), P(y1, zb, HF + 0.0004), P(y0, zb, HF + 0.0004)], 2, NRM(y0, za))
    for s in range(ns):
        zb_ = z0 + s * pz
        flat(4.158, 4.352, zb_ + 0.0010, zb_ + 0.0022); flat(4.350, 4.352, zb_ + 0.0010, zb_ + 0.016)
        for y in ys:
            flat(y - 0.0075, y + 0.0075, zb_ + pz - 0.0110, zb_ + pz - 0.0085); flat(y - 0.0045, y + 0.0045, zb_ + pz - 0.0150, zb_ + pz - 0.0132)
            c = P(y, zb_ + 0.0150, HF); nn = NRM(y, zb_ + 0.0150)
            add_cyl(mb, c, nn, 0.0056, 0.0025, 3, seg=6); add_cyl(mb, c + nn * 0.0025, nn, 0.0040, 0.0085, 4, seg=12)
    me = build_mesh('SWD_SideCBPanel_L', mb, ['M_CkLiner', 'M_CkPanel', 'M_OH_KnobLine', 'M_CBCollar', 'M_CBHead'], sharp=35)
    R['parts']['cb'] = {'tris': len(me.polygons), 'breakers': ns * len(ys)}
    return me

# ---------------------------------------------------------------- 5 stow door
def inset(poly, d):
    out = []; n = len(poly)
    for k in range(n):
        a, b, c = Vector(poly[k - 1]), Vector(poly[k]), Vector(poly[(k + 1) % n])
        t1 = (b - a).normalized(); t2 = (c - b).normalized(); n1 = Vector((-t1.y, t1.x)); n2 = Vector((-t2.y, t2.x))
        nn = (n1 + n2).normalized(); out.append(tuple(b + nn * d / max(0.3, nn.dot(n1))))
    return out
def build_door():
    mb = MB(); out_ = ccw(DOOR); in_ = inset(out_, 0.003)
    cy, cz = sum(p[0] for p in out_) / len(out_), sum(p[1] for p in out_) / len(out_); cd = P(cy, cz)
    def radial(c, sgn=1):
        d = (c - cd); n = NRM(c.y, c.z); return (d - n * d.dot(n)) * sgn
    rings, vco, o = add_patch(mb, in_, [], lambda y, z: 0.004)                                 # door face
    r1 = [mb.v(P(y, z, 0.0006)) for (y, z) in in_]; loft(mb, rings[0], r1, 1, radial)          # door edge (dark)
    r2 = [mb.v(P(y, z, 0.0006)) for (y, z) in out_]; loft(mb, r1, r2, 1, lambda c: NRM(c.y, c.z))   # groove floor (dark)
    mb.quad([P(3.322, 2.741, 0.0043), P(3.398, 2.741, 0.0043), P(3.398, 2.763, 0.0043), P(3.322, 2.763, 0.0043)], 1, NRM(3.36, 2.75))
    box_on_face(mb, 3.320, 3.400, 2.763, 2.768, 0.004, 0.009, 0)                               # pull lip
    box_on_face(mb, 3.360, 3.450, 2.606, 2.620, 0.0, 0.012, 0)                                 # bottom tab
    me = build_mesh('SWD_StowDoor_L', mb, ['M_CkLiner', 'M_GripDark'], sharp=40)
    R['parts']['door'] = {'tris': len(me.polygons)}
    return me

# ---------------------------------------------------------------- 6 light hood
# r6 (the author: "the light hood should be the reverse of what you modeled"; TMJ p25 close-up + the tan top-down photo where it glows):
# the console light 7LR is a translucent wedge FIN under the dimmer knob plate - deepest at the top (flush with the knob base), its two
# faces meeting in a ridge that runs down into the wall.  CKPT_ConsLt_L = the fin (lens faces M_GS_FloodLens, top cap M_CkLtHousing),
# CKPT_ConsLt_L_Lit = the same faces 0.3 mm proud (M_OH_LitW, keyed by L:DO328_LTS_CONS_L).  No separate hood object.
FIN_YC, FIN_ZT, FIN_ZB, FIN_W, FIN_H = 3.826, 2.786, 2.700, 0.034, 0.030
def fin_pt(s_, u, extra=0.0):
    """s_ 0 = top .. 1 = bottom tip; u -1 (fwd) .. 1 (aft) across"""
    z = FIN_ZT + (FIN_ZB - FIN_ZT) * s_
    w = 0.5 * FIN_W * (1 - s_) ** 0.9; h = FIN_H * (1 - s_) ** 1.1
    y = FIN_YC + 0.003 * s_ + u * w
    return P(y, z, h * (1 - abs(u) ** 1.3) + extra)
def build_fin(extra=0.0, lit=False):
    mb = MB(); nu, nv = 16, 18; grid = []
    for j in range(nv + 1):
        s_ = j / nv; grid.append([mb.v(fin_pt(min(s_, 0.995), -1 + 2 * i / nu, extra)) for i in range(nu + 1)])
    for j in range(nv):
        for i in range(nu):
            c = mb.V[grid[j][i]]; mb.f((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]), 0 if lit else 1, NRM(c.y, c.z) + Vector((0, 0, -0.6)))
    tip = mb.v(fin_pt(1.0, 0.0, extra))
    for i in range(nu): mb.f((grid[nv][i], grid[nv][i + 1], tip), 0 if lit else 1, NRM(FIN_YC, FIN_ZB) + Vector((0, 0, -0.6)))
    if not lit:                                     # top cap under the knob plate
        row = grid[0]; back = [mb.v(P(mb.V[k].y, FIN_ZT, -0.002)) for k in row]
        for i in range(nu): mb.f((row[i], row[i + 1], back[i + 1], back[i]), 0, Vector((0, 0, 1)))
    me = build_mesh('SWD_ConsLt_L' + ('_Lit' if lit else ''), mb, ['M_OH_LitW'] if lit else ['M_CkLtHousing', 'M_GS_FloodLens'], sharp=70)
    R['parts']['fin' + ('_lit' if lit else '')] = {'tris': len(me.polygons), 'y': [round(FIN_YC - FIN_W / 2, 3), round(FIN_YC + FIN_W / 2, 3)], 'z': [FIN_ZB, FIN_ZT], 'depth_top': FIN_H}
    return me

# ---------------------------------------------------------------- 7 grille on the console's inboard face
G_Y0, G_Y1, G_Z0, G_Z1, G_X = 3.758, 3.857, 2.100, 2.300, 0.775
def build_grille():
    mb = MB(); x0 = G_X - 0.0004; xf = G_X - 0.0018; fw = 0.006
    mb.quad([(x0, G_Y0 + fw, G_Z0 + fw), (x0, G_Y1 - fw, G_Z0 + fw), (x0, G_Y1 - fw, G_Z1 - fw), (x0, G_Y0 + fw, G_Z1 - fw)], 1, Vector((-1, 0, 0)))
    def bar(y0, y1, z0, z1):
        c = Vector(((x0 + xf) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        for pts in (((xf, y0, z0), (xf, y1, z0), (xf, y1, z1), (xf, y0, z1)), ((x0, y0, z0), (xf, y0, z0), (xf, y0, z1), (x0, y0, z1)),
                    ((xf, y1, z0), (x0, y1, z0), (x0, y1, z1), (xf, y1, z1)), ((x0, y0, z1), (xf, y0, z1), (xf, y1, z1), (x0, y1, z1)),
                    ((xf, y0, z0), (x0, y0, z0), (x0, y1, z0), (xf, y1, z0))):
            cc = sum((Vector(p) for p in pts), Vector()) / 4; mb.quad(pts, 0, cc - c)
    bar(G_Y0, G_Y1, G_Z0, G_Z0 + fw); bar(G_Y0, G_Y1, G_Z1 - fw, G_Z1); bar(G_Y0, G_Y0 + fw, G_Z0 + fw, G_Z1 - fw); bar(G_Y1 - fw, G_Y1, G_Z0 + fw, G_Z1 - fw)
    w = G_Y1 - G_Y0 - 2 * fw; cw = (w - 2 * 0.004) / 3
    cols = [(G_Y0 + fw + k * (cw + 0.004), G_Y0 + fw + k * (cw + 0.004) + cw) for k in range(3)]
    for k in (1, 2): bar(cols[k][0] - 0.004, cols[k][0], G_Z0 + fw, G_Z1 - fw)
    ns = 18; pz = (G_Z1 - G_Z0 - 2 * fw) / ns
    for (ya, yb) in cols:
        for s in range(ns):
            z = G_Z0 + fw + (s + 0.25) * pz
            mb.quad([(x0, ya, z), (x0, yb, z), (xf + 0.0002, yb, z + 0.55 * pz), (xf + 0.0002, ya, z + 0.55 * pz)], 0, Vector((-1, 0, -1)))
            mb.quad([(xf + 0.0002, ya, z + 0.55 * pz), (xf + 0.0002, yb, z + 0.55 * pz), (x0, yb, z + 0.62 * pz), (x0, ya, z + 0.62 * pz)], 0, Vector((-0.3, 0, 1)))
    me = build_mesh('SWD_ConsoleGrille_L', mb, ['M_CkLiner', 'M_GripDark'], smooth=False)
    R['parts']['grille'] = {'tris': len(me.polygons)}
    return me
def cut_old_grille():
    o = D.objects['CKPT_ConsoleTrim_L']; me = o.data; new = me.copy(); Mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(new)
    kill = [f for f in bm.faces if (lambda c: 3.785 < c.y < 3.875 and 2.095 < c.z < 2.345 and c.x < 0.7768)(Mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(new); bm.free()
    nm = me.name; me.name = nm + '_pre_swd'; me.use_fake_user = True; o.data = new; new.name = nm; o[TAG] = True
    R['parts']['trim_cut'] = len(kill)

# ---------------------------------------------------------------- 7b tiller (photo: squat drum in a dark ring, thick swan neck, drooping
# grip, screw at the tip).  Built in the tiller's own frame (local +X = grip direction, Z up, origin on the console top) -> world.
def catmull(P, n=200):
    P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n // (len(P) - 3)):
            t = k / (n // (len(P) - 3)); t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2]); return out
def lerp_tab(u, U, Vv):
    for i in range(len(U) - 1):
        if u <= U[i + 1]:
            t = (u - U[i]) / (U[i + 1] - U[i]); t = t * t * (3 - 2 * t); return Vv[i] + (Vv[i + 1] - Vv[i]) * t
    return Vv[-1]
def build_tiller():
    """r6 (the author: 'tiller had a better shape before ... the screw at the end is actually a button'): keep the v5 mesh; add the low
    round drum it stands on (TMJ p25 + the tan UHQ photo) round its flared foot; rebuild CKPT_Tiller_Knob as the pedal-steering
    disconnect push button on the grip's nose (placard: PUSH KNOB TO DISCONNECT PEDAL STEERING)."""
    o = D.objects['CKPT_Tiller']; Mw = o.matrix_world.copy(); me0 = o.data
    loc = [v.co.copy() for v in me0.vertices]                                   # local, Z up, origin on the console top
    foot = [math.hypot(v.x, v.y) for v in loc if 0.001 < v.z < 0.020]
    rd = max(0.031, (max(foot) if foot else 0.028) + 0.0015)
    mb = MB(); seg = 48
    prof = [(rd, -0.002), (rd, 0.0130), (rd - 0.0006, 0.0160), (rd - 0.0022, 0.0182), (rd - 0.0045, 0.0192), (rd - 0.0070, 0.0195)]
    rings = [[mb.v(Mw @ Vector((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))) for k in range(seg)] for (r, z) in prof]
    ax = Mw @ Vector((0, 0, 0)); up = (Mw.to_3x3() @ Vector((0, 0, 1))).normalized()
    for i in range(len(rings) - 1):
        loft(mb, rings[i], rings[i + 1], 2, lambda c: (c - ax) - up * (c - ax).dot(up) + up * 0.3)
    ct = mb.v(Mw @ Vector((0, 0, 0.0195)))
    for k in range(seg): mb.f((rings[-1][k], rings[-1][(k + 1) % seg], ct), 2, up)
    drum = build_mesh('SWD_TillerDrum', mb, ['M_TIL_Gap', 'M_TIL_Black', 'M_TIL_Body'], sharp=60)
    # join: old tiller (copy, world) + drum
    new = me0.copy(); new.transform(Mw); bm = bmesh.new(); bm.from_mesh(new); bm.from_mesh(drum); bm.to_mesh(new); bm.free()
    D.meshes.remove(drum)
    R['parts']['tiller'] = {'kept': 'v5 mesh', 'drum_r_mm': round(rd * 1000, 1), 'tris': len(new.polygons)}
    return new
def build_button():
    kn = D.objects['CKPT_Tiller_Knob']; Mk = kn.matrix_world.copy(); kb0, kb1 = world_bbox(kn); c = (kb0 + kb1) / 2
    a = (Mk.to_3x3() @ Vector((0, 0, 1))).normalized()                            # out of the grip's nose
    tl = D.objects['CKPT_Tiller']; Mt = tl.matrix_world; V = [Mt @ v.co for v in tl.data.vertices]
    near = [(v - c).dot(a) for v in V if ((v - c) - a * (v - c).dot(a)).length < 0.02 and (v - c).dot(a) > -0.04]
    tn = max(near) if near else 0.0                                               # nose end along the axis
    rad = [((v - c) - a * (v - c).dot(a)).length for v in V if tn - 0.007 < (v - c).dot(a) < tn - 0.002]
    rn = max(rad) if rad else 0.008
    rb = max(0.0050, 0.72 * rn); mb = MB()
    e = c + a * (tn - 0.004)
    add_cyl(mb, e, a, rb + 0.0011, 0.0045, 1, seg=28, cap=True)                    # bezel ring (pin metal), 0.5 mm proud of the nose
    o2 = len(mb.V)
    prof = [(rb, 0.0), (rb, 0.0062), (rb * 0.93, 0.0074), (rb * 0.75, 0.0082), (rb * 0.45, 0.0087), (0.0, 0.0089)]
    u = a.orthogonal().normalized(); w = a.cross(u); seg = 28
    rings = [[mb.v(e + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r + a * h) for k in range(seg)] for (r, h) in prof]
    for i in range(len(rings) - 1):
        loft(mb, rings[i], rings[i + 1], 0, lambda cc: (cc - e) - a * (cc - e).dot(a) + a * 0.5)
    me = build_mesh('SWD_Tiller_Knob', mb, ['M_TIL_Black', 'M_TIL_Pin'], sharp=50)
    R['parts']['button'] = {'r_mm': round(rb * 1000, 1), 'nose_r_mm': round(rn * 1000, 1), 'proud_mm': round((tn - 0.004 + 0.0089 - tn) * 1000, 1)}
    return me

# ---------------------------------------------------------------- 8 moves (knob set, console light), stow unit squash, tiller colour
def fcurves_of(o):
    ad = o.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    try: return list(act.fcurves)
    except AttributeError: pass
    out = []
    for layer in getattr(act, 'layers', []):
        for st in layer.strips:
            try:
                cb = st.channelbag(ad.action_slot)
                if cb: out += list(cb.fcurves)
            except Exception: pass
    return out
def move_objs(names, M4):
    for n in names:
        o = D.objects.get(n)
        if o is None: R['warn'].append('missing ' + n); continue
        if o.parent and o.parent.name in names: continue          # children follow their parent
        loc0 = o.location.copy(); rot0 = o.rotation_euler.copy()
        o.matrix_world = M4 @ o.matrix_world; o[TAG] = True
        dl = o.location - loc0; dr = Vector(o.rotation_euler) - Vector(rot0)
        for fc in fcurves_of(o):                    # keyed location / rotation keep the move
            if fc.data_path == 'location': dv = dl[fc.array_index]
            elif fc.data_path == 'rotation_euler': dv = dr[fc.array_index]
            else: continue
            if abs(dv) < 1e-9: continue
            for kp in fc.keyframe_points:
                kp.co.y += dv; kp.handle_left.y += dv; kp.handle_right.y += dv
            fc.update(); R.setdefault('anim_shifted', []).append('%s %s[%d] %+.4f' % (n, fc.data_path, fc.array_index, dv))
def world_bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))), Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
def do_moves():
    # knob set: base centre -> (3.815, 2.756) on the hood's flat boss (4 mm)
    b0, b1 = world_bbox(D.objects['CKPT_ConsKnob_L_Base']); c0 = (b0 + b1) / 2
    old_face = LXF(c0.y, c0.z) - DZ_IN - 0.001
    tgt = Vector((FX(3.826, 2.806), 3.826, 2.806))
    d = Vector((tgt.x - old_face + (c0.x - c0.x), tgt.y - c0.y, tgt.z - c0.z)); d.x = (tgt.x - old_face)
    move_objs(['CKPT_ConsKnob_L', 'CKPT_ConsKnob_L_Base', 'CKPT_ConsKnob_L_Click'], Matrix.Translation(d))
    R['parts']['knob_move'] = [round(v, 4) for v in d]
def squash_unit():
    o = D.objects['CKPT_StowUnit_L']; me = o.data
    new = me.copy(); Mw = o.matrix_world; Mi = Mw.inverted()
    for v in new.vertices:
        p = Mw @ v.co
        if p.x < SU_XB: p.x = SU_XB - (SU_XB - p.x) * SU_KX
        p.z = SU_Z0 + (p.z - SU_Z0) * SU_KZ
        v.co = Mi @ p
    new.update(); me.name = me.name + '_pre_swd'; me.use_fake_user = True; o.data = new; new.name = me.name.replace('_pre_swd', ''); o[TAG] = True
    b0, b1 = world_bbox(o); R['parts']['unit'] = {'bbox': [[round(v, 3) for v in b0], [round(v, 3) for v in b1]]}
def recolour():
    m = D.materials.get('M_TIL_Body'); y = D.materials.get('M_CkYoke')
    if m and y:
        R['parts']['tiller_colour'] = {'from': [round(v, 3) for v in m.diffuse_color], 'to': [round(v, 3) for v in y.diffuse_color]}
        m['swd_prev_diffuse'] = list(m.diffuse_color); m.diffuse_color = tuple(y.diffuse_color)

# ---------------------------------------------------------------- run
def run_all():
    T0 = time.time()
    if any(o.get(TAG) for o in D.objects): raise RuntimeError('already applied (%s on an object)' % TAG)
    pme, rings, PV = build_panel()
    ame = build_alcove([PV[i] for i in rings[1]])               # rings[1] = the alcove hole ring (ALC order)
    cme = build_cup()
    cbme = build_cb(); dme = build_door(); fme = build_fin(); fle = build_fin(0.0003, lit=True); gme = build_grille()
    tme = build_tiller(); bme = build_button()
    swap_mesh('CKPT_SidePanel_L', pme); swap_mesh('CKPT_DocAlcove', ame); swap_mesh('CKPT_CupHolder_L', cme)
    swap_mesh('CKPT_SideCBPanel_L', cbme); swap_mesh('CKPT_StowDoor_L', dme); swap_mesh('CKPT_Tiller', tme); swap_mesh('CKPT_Tiller_Knob', bme)
    swap_mesh('CKPT_ConsLt_L', fme); swap_mesh('CKPT_ConsLt_L_Lit', fle)
    new_obj('CKPT_ConsoleGrille_L', gme, coll_of('CKPT_ConsoleTrim_L', 'INT_Cockpit'))
    f = D.objects.get('CKPT_DocAlcoveFill')
    if f: f.hide_render = True; f.hide_set(True); f['swd_retired'] = True
    cut_old_grille(); cut_liner_alcove(); do_moves(); squash_unit(); recolour()
    # clearance report: nearest distance from a few neighbours to the new parts (BVH)
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    def tree(names):
        V, F = [], []
        for n in names:
            o = D.objects.get(n)
            if o is None: continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
            V += [oe.matrix_world @ v.co for v in me.vertices]; F += [tuple(i + off for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
        return BVHTree.FromPolygons(V, F), V
    new_t, _ = tree(['CKPT_SidePanel_L', 'CKPT_StowDoor_L', 'CKPT_CupHolder_L', 'CKPT_SideCBPanel_L', 'CKPT_DocAlcove'])
    clr = {}
    for n in ('CKPT_MicHolder_L', 'CKPT_HandMic_L', 'CKPT_MicCord_L', 'CKPT_WFAPost_L', 'CKPT_WFSideWin_L', 'CKPT_DocDoor_Inner', 'CKPT_ConsKnob_L_Base', 'CKPT_ConsLt_L', 'CKPT_StowUnit_L', 'CKPT_Tiller', 'CKPT_Tiller_Knob', 'CKPT_SideConsole_L'):
        t, V = tree([n])
        if not V: continue
        ov = t.overlap(new_t); dmin = 9.0
        for v in V[::max(1, len(V) // 400)]:
            h = new_t.find_nearest(v)
            if h[0] is not None: dmin = min(dmin, h[3])
        clr[n] = {'overlap_pairs': len(ov), 'min_mm': round(dmin * 1000, 1)}
    R['clearance'] = clr; R['sec'] = round(time.time() - T0, 1)

MODE = globals().get('MODE') or (sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else None)
if MODE == 'review':
    OUTD = sys.argv[sys.argv.index('--') + 2]; os.makedirs(OUTD, exist_ok=True)
    try:
        bpy.context.scene.frame_set(0); run_all(); R['ok'] = True
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'DO328JET_review_swd.blend'), copy=True)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    json.dump(R, open(os.path.join(OUTD, 'swd_review.json'), 'w'), indent=1); print('SWD_REVIEW_DONE', R.get('ok'), R.get('err', '')[-300:])
elif MODE == 'apply':
    REVIEW = globals()['REVIEW']; OUT = os.path.join(os.path.dirname(REVIEW), 'swd_apply_result.json'); BASE = globals().get('BASE', '')
    def _md5(p):
        h = hashlib.md5()
        with open(p, 'rb') as f:
            for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
        return h.hexdigest()
    def _run():
        try:
            if os.path.normcase(D.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file')
            if D.is_dirty: raise RuntimeError('main file has unsaved changes')
            if BASE and not _md5(MAIN).startswith(BASE): raise RuntimeError('main file md5 drift')
            if os.path.exists(BK): raise RuntimeError('backup exists: ' + BK)
            shutil.copy2(MAIN, BK); bpy.context.scene.frame_set(0); run_all()
            rev = json.load(open(REVIEW))
            if rev['parts'].get('panel', {}).get('tris') != R['parts'].get('panel', {}).get('tris'): R['warn'].append('panel tris differ from the review')
            bpy.ops.wm.save_mainfile(); R['md5_after'] = _md5(MAIN); R['ok'] = True
        except Exception:
            R['err'] = traceback.format_exc()[-4000:]
        json.dump(R, open(OUT, 'w'), indent=1); return None
    bpy.app.timers.register(_run, first_interval=0.2)
