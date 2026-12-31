# DO328JET - RH side wall: raised moulded panel forward of the hand mic (v0.59j, 2026-10-12).
# the author's Spokesman photo of the RH side (review/handmic_v59h2.jpg): between the panel wing and the hand-mic clip the side wall carries a
# raised moulded panel (rounded corners, the forward-top corner swept along the panel wing, a recessed grip at the top) - "yes you can add
# the panel to the right side".  The RH has no inboard furnishing panel / document door (the author: "Theres no document door on the right
# side"), so this one sits on the lining: CKPT_StowDoor_R = a conformal panel PROUD mm in front of a smooth fit of the lining, an edge
# strip back into the lining, a dark grip recess with a lip.  Function INFERRED (crew-mask / stowage door like the LH one), sizes ESTIMATED
# (bounded by the panel wing forward, the glareshield ear above and the hand mic aft).  Airframe part (never registered), final heights.
# Pipeline: _tex1run step 4.56 (after build_handmic 4.5; the lining is the un-earcut one there - the panel stays aft of the wing cut).
import bpy, bmesh, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
T0 = time.time(); TAG = "rhwall_v1"; NAME = "CKPT_StowDoor_R"
PROUD = 0.009
Y0, Y1, Z0, Z1 = 3.245, 3.472, 2.495, 2.676                 # outline box (STA / WL): wing aft edge ~3.19, mic from 3.51, ear bottom ~2.69
R_FT, R_ = 0.048, 0.018                                      # forward-top corner radius (swept with the panel wing) / other corners
GRIP = (3.362, 2.648, 0.030, 0.0065)                         # grip recess centre STA / WL, half width / half height
GRID, OSTEP = 0.012, 0.008
R = {'warn': []}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
kill(NAME); bpy.context.view_layer.update()
C_SW = bpy.data.collections.get('INT_SideWall') or bpy.data.collections['INT_Cockpit']
def M_(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough
    return m
M_LIN = M_("M_CkLiner", (0.66, 0.70, 0.74, 1)); M_DARK = M_("M_GripDark", (0.10, 0.10, 0.11, 1))
dg = bpy.context.evaluated_depsgraph_get()
LIN = bpy.data.objects['CKPT_Liner']; oe = LIN.evaluated_get(dg); me_ = oe.to_mesh()
LT = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in me_.vertices], [tuple(p.vertices) for p in me_.polygons]); oe.to_mesh_clear()
def ray(y, z):                                               # RH lining: from inside the cockpit outboard (-x)
    h = LT.ray_cast(Vector((-0.60, y, z)), Vector((-1, 0, 0)), 0.8); return h[0].x if h[0] is not None else None
# smooth lining over the panel area: degree-3 fit
H = [(y, z, ray(y, z)) for y in np.arange(Y0-0.01, Y1+0.0101, 0.01) for z in np.arange(Z0-0.01, Z1+0.0101, 0.01)]
H = np.array([h for h in H if h[2] is not None])
def basis(y, z):
    y = np.asarray(y, float)-3.36; z = np.asarray(z, float)-2.58
    return np.stack([y**i*z**j for i in range(4) for j in range(4-i)], -1)
LK, *_ = np.linalg.lstsq(basis(H[:, 0], H[:, 1]), H[:, 2], rcond=None)
resid = basis(H[:, 0], H[:, 1]) @ LK-H[:, 2]
def fit_x(y, z): return float(basis(y, z) @ LK)
def face_x(y, z, off=PROUD):
    x = fit_x(y, z)+off; r = ray(y, z)
    return max(x, r+0.003) if r is not None else x           # never closer than 3 mm to the lining
def back_x(y, z):
    r = ray(y, z); return (r if r is not None else fit_x(y, z))-0.003
# outline: rounded box, larger radius on the forward-top corner
def rrect(y0, y1, z0, z1, radii, n=10):
    rf_b, ra_b, ra_t, rf_t = radii                             # fwd-bottom, aft-bottom, aft-top, fwd-top
    P = []
    for (cy, cz, r, a0) in ((y0+rf_b, z0+rf_b, rf_b, 180), (y1-ra_b, z0+ra_b, ra_b, 270), (y1-ra_t, z1-ra_t, ra_t, 0), (y0+rf_t, z1-rf_t, rf_t, 90)):
        for k in range(n+1):
            a = math.radians(a0+90*k/n); P.append((cy+r*math.cos(a), cz+r*math.sin(a)))
    return P
def resample(poly, step):
    out = []
    for k in range(len(poly)):
        a, b = Vector(poly[k]), Vector(poly[(k+1) % len(poly)]); n = max(1, int((b-a).length/step))
        out += [tuple(a+(b-a)*(i/n)) for i in range(n)]
    return out
def in_poly(pt, poly):
    x, y = pt; c = False
    for k in range(len(poly)):
        (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c
def patch(outline, xfun, grid, normal_in=True):
    """conformal patch over a 2D (y, z) outline: CDT of outline + interior grid, x from xfun; faces looking into the cockpit (+x)"""
    OUT = resample(outline, OSTEP)
    g_ = [(y, z) for y in np.arange(min(p[0] for p in OUT), max(p[0] for p in OUT), grid) for z in np.arange(min(p[1] for p in OUT), max(p[1] for p in OUT), grid)]
    g_ = [g for g in g_ if in_poly(g, OUT) and min(math.hypot(g[0]-q[0], g[1]-q[1]) for q in OUT) > grid*0.4]
    pts = OUT+g_; ed = [(k, (k+1) % len(OUT)) for k in range(len(OUT))]
    res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
    IM = {}
    for oi, origs in enumerate(res[3]):
        for ii in origs: IM[ii] = oi
    V = [Vector((xfun(y, z), y, z)) for y, z in vco]; F = []
    for f in res[2]:
        if len(f) != 3 or not in_poly(tuple(sum((Vector(vco[i]) for i in f), Vector((0, 0)))/3), OUT): continue
        q = [V[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); F.append(tuple(f) if (nrm.x > 0) == normal_in else tuple(reversed(f)))
    return V, F, [IM[k] for k in range(len(OUT))], OUT
bm = bmesh.new(); mats = []
def add(V, F, mi):
    vs = [bm.verts.new(tuple(p)) for p in V]
    for f in F:
        try: bm.faces.new([vs[i] for i in f]).material_index = mi
        except ValueError: pass
    return vs
# face
OUTL = rrect(Y0, Y1, Z0, Z1, (R_, R_, R_, R_FT))
V, F, ring, OUT = patch(OUTL, face_x, GRID)
vs = add(V, F, 0)
# edge strip: face outline -> outline offset 3 mm outward, 3 mm into the lining
n_ = len(ring); back = []
for k in range(n_):
    a, b, c = Vector(OUT[k-1]), Vector(OUT[k]), Vector(OUT[(k+1) % n_])
    t = (c-a).normalized(); nout = Vector((t.y, -t.x))                          # outline is CCW in (y, z): right-hand normal points out
    q = b+nout*0.003; back.append(bm.verts.new((back_x(q.x, q.y), q.x, q.y)))
SIDES = []                                                                       # (face, (y, z) centre it must look away from)
PC = Vector(((Y0+Y1)/2, (Z0+Z1)/2))
for k in range(n_):
    f_ = [vs[ring[k]], vs[ring[(k+1) % n_]], back[(k+1) % n_], back[k]]
    try:
        f = bm.faces.new(f_); f.material_index = 0; SIDES.append((f, PC))
    except ValueError: pass
# grip: dark recess patch 0.4 mm in front of the face + a 2 mm lip above it
gy, gz, gw, gh = GRIP
Vg, Fg, _, _ = patch(rrect(gy-gw, gy+gw, gz-gh, gz+gh, (0.005,)*4, 6), lambda y, z: face_x(y, z, PROUD+0.0004), 0.004)
add(Vg, Fg, 1)
Vl, Fl, rl, OL = patch(rrect(gy-gw, gy+gw, gz+gh+0.0005, gz+gh+0.0045, (0.0018,)*4, 4), lambda y, z: face_x(y, z, PROUD+0.0020), 0.003)
vl = add(Vl, Fl, 0)
for k in range(len(rl)):                                                         # lip front face -> face
    y_, z_ = OL[k]; y2, z2 = OL[(k+1) % len(rl)]
    a = bm.verts.new((face_x(y_, z_)-0.0003, y_, z_)); b = bm.verts.new((face_x(y2, z2)-0.0003, y2, z2))
    try:
        f = bm.faces.new([vl[rl[k]], vl[rl[(k+1) % len(rl)]], b, a]); f.material_index = 0; SIDES.append((f, Vector((gy, gz+gh+0.0025))))
    except ValueError: pass
bm.normal_update()
for f, c in SIDES:                                                              # edge strips / lip sides look away from their centre
    m = f.calc_center_median()
    if Vector((f.normal.y, f.normal.z)).dot(Vector((m.y, m.z))-c) < 0: f.normal_flip()
sides = {f for f, c in SIDES}
for f in bm.faces:                                                              # face / grip / lip tops look into the cockpit (+x)
    if f not in sides and f.normal.x < 0: f.normal_flip()
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
me.materials.append(M_LIN); me.materials.append(M_DARK)
for p in me.polygons: p.use_smooth = True
ob = bpy.data.objects.new(NAME, me); C_SW.objects.link(ob)
me.set_sharp_from_angle(angle=math.radians(40))
ob['tag'] = TAG
ob['detail'] = ("RH raised stowage panel forward of the hand mic (v0.59j, Spokesman photo: raised moulded panel between the panel wing and the "
                "mic clip, rounded corners, forward-top corner swept along the wing, recessed grip at the top): STA %.3f-%.3f, WL %.3f-%.3f, %.0f mm "
                "proud of the lining - function INFERRED (stowage door like the LH one), sizes ESTIMATED" % (Y0, Y1, Z0, Z1, PROUD*1000))
bpy.context.view_layer.update()
# checks
def tree(o):
    oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = oe.to_mesh()
    T = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); oe.to_mesh_clear(); return T
TP = tree(ob); X = {}
for n in ('CKPT_HandMic_R', 'CKPT_MicHolder_R', 'CKPT_MicCord_R', 'CKPT_GSEar_R', 'CKPT_PanelWing_R', 'CKPT_WingLower_R', 'CKPT_ConsoleFwd_R',
          'CKPT_SideConsole_R', 'CKPT_ConsLt_R', 'CKPT_EFBMount_R', 'CKPT_Reveal_SideWin_R', 'CKPT_Yoke_R'):
    o = bpy.data.objects.get(n)
    if o is not None and o.type == 'MESH':
        k = len(TP.overlap(tree(o)))
        if k: X[n] = k
# lining poking through the face: rays from the cockpit that hit the lining before the panel inside the outline
poke = 0; tot = 0
for y in np.arange(Y0+0.01, Y1-0.009, 0.01):
    for z in np.arange(Z0+0.01, Z1-0.009, 0.01):
        if not in_poly((y, z), OUT): continue
        tot += 1; o_ = Vector((-0.6, y, z)); hp = TP.ray_cast(o_, Vector((-1, 0, 0)), 0.8)[0]; hl = LT.ray_cast(o_, Vector((-1, 0, 0)), 0.8)[0]
        if hl is not None and (hp is None or hl.x > hp.x): poke += 1
R.update(name=NAME, tris=len(me.polygons), fit_resid_mm=[round(float(np.abs(resid).max())*1000, 1), round(float(np.sqrt((resid**2).mean()))*1000, 1)],
         overlaps=X, lining_in_front=[poke, tot], t=round(time.time()-T0, 1))
RHWALL = R
result = R
