# DO328JET - TRIAL (not in the pipeline): deeper document alcove (the author 2026-10-12: "Can I see what deeper would look like? Would it
# mess the rest of the geometry up").  The model lining sits ~6 cm inside the skin at the hatch, so the v0.59f alcove is only 24 mm
# deep; the TMJ photo's looks several cm deeper.  Trial = a moulded surround that brings the wall D_MAX inboard round the opening and
# blends back into the lining over D1, plus the alcove walls extended out to it.  Builds into collection TRIAL_AlcoveDeep (render-only
# check objects; nothing existing is changed).  exec() with optional D_MAX, D0, D1, REMOVE=True (delete the trial).
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
D_MAX = float(globals().get('D_MAX', 0.040)); D0 = float(globals().get('D0', 0.004)); D1 = float(globals().get('D1', 0.040))
Z_LO, Z_HI = 2.4065, 2.738                              # console top + 1.5 mm / just under the side-window sill
TC = "TRIAL_AlcoveDeep"
R = {}
def kill_trial():
    c = bpy.data.collections.get(TC)
    if c:
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)
kill_trial()
if globals().get('REMOVE'):
    result = {'removed': True}
else:
    C_T = bpy.data.collections.new(TC); bpy.data.collections['INT_Cockpit'].children.link(C_T)
    door = bpy.data.objects['CKPT_DocDoor_Inner']; Wh = door.matrix_world.copy()
    Xh = Wh.col[0].xyz.normalized(); Yh = Wh.col[1].xyz.normalized(); O = Wh.translation.copy()
    fwv = -Xh; upv = Yh                                                   # a aft, b up (from the hinge)
    alc = bpy.data.objects['CKPT_DocAlcove']; Ma = alc.matrix_world; nv = len(alc.data.vertices)//2
    FR = [Ma @ alc.data.vertices[i].co for i in range(nv)]; BK = [Ma @ alc.data.vertices[nv+i].co for i in range(nv)]
    nin = Vector(((FR[0]-BK[0]).x, (FR[0]-BK[0]).y, 0.0)).normalized()  # level, into the cockpit
    def ab(P): d = P-O; return (d.dot(fwv), d.dot(upv))
    OUT = [ab(p) for p in FR]
    # lining x(y, z): quadratic fit round the region, outside both openings (as build_docdoor2)
    LIN = bpy.data.objects['CKPT_Liner']; LM = LIN.matrix_world; P_ = []
    for v in LIN.data.vertices:
        p = LM @ v.co
        if p.x > 0.85 and 3.36 <= p.y <= 4.00 and 2.30 <= p.z <= 2.75 and not (3.45 <= p.y <= 3.92 and 2.33 <= p.z <= 2.73): P_.append(p)
    A_ = np.array([[1, p.y, p.z, p.y*p.y, p.y*p.z, p.z*p.z] for p in P_]); b_ = np.array([p.x for p in P_])
    LK, *_ = np.linalg.lstsq(A_, b_, rcond=None)
    def lin_x(y, z): return LK[0]+LK[1]*y+LK[2]*z+LK[3]*y*y+LK[4]*y*z+LK[5]*z*z
    def on_lining(a, b, off):
        P = O+fwv*a+upv*b
        for _ in range(4):
            t = (lin_x(P.y, P.z)-P.x)/nin.x; P = P+nin*t
        return P+nin*off
    def seg_d(p, a, b):
        ax, ay = a; bx, by = b; px, py = p; vx, vy = bx-ax, by-ay; L2 = vx*vx+vy*vy or 1e-12
        t = max(0.0, min(1.0, ((px-ax)*vx+(py-ay)*vy)/L2)); return math.hypot(px-ax-t*vx, py-ay-t*vy)
    def dist_out(p): return min(seg_d(p, OUT[k], OUT[(k+1) % len(OUT)]) for k in range(len(OUT)))
    def delta(p):
        d = dist_out(p)
        if d <= D0: return D_MAX
        if d >= D1: return 0.0
        t = (d-D0)/(D1-D0); return D_MAX*(1-(t*t*(3-2*t)))
    def in_poly(pt, poly):
        x, y = pt; c = False
        for k in range(len(poly)):
            (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
            if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
        return c
    a0 = min(p[0] for p in OUT)-D1-0.006; a1 = max(p[0] for p in OUT)+D1+0.006
    def b_at_z(a, z): return (z-O.z-fwv.z*a)/upv.z
    nA = 40; rect = [(a0+(a1-a0)*k/nA, b_at_z(a0+(a1-a0)*k/nA, Z_LO)) for k in range(nA+1)]
    rect += [(a1+(a0-a1)*k/nA, b_at_z(a1+(a0-a1)*k/nA, Z_HI)) for k in range(nA+1)]
    hole = [(x, y) for x, y in OUT]
    grid = [(a0+i*0.006, -0.2+j*0.006) for i in range(int((a1-a0)/0.006)+1) for j in range(110)]
    grid = [g for g in grid if in_poly(g, rect) and not in_poly(g, hole) and dist_out(g) > 0.002
            and min(math.hypot(g[0]-q[0], g[1]-q[1]) for q in rect) > 0.003]
    pts = rect+hole+grid; ed = [(k, (k+1) % len(rect)) for k in range(len(rect))]
    o_ = len(rect); ed += [(o_+k, o_+(k+1) % len(hole)) for k in range(len(hole))]
    res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
    tris = [f for f in res[2] if len(f) == 3 and in_poly(tuple(sum((Vector(vco[i]) for i in f), Vector((0, 0)))/3), rect)
            and not in_poly(tuple(sum((Vector(vco[i]) for i in f), Vector((0, 0)))/3), hole)]
    DL = [delta((a, b)) for a, b in vco]
    tris = [f for f in tris if max(DL[i] for i in f) > 1e-5]                        # only where the wall actually moves (no flat patch)
    P3 = [on_lining(a, b, 0.0010+DL[i]) for i, (a, b) in enumerate(vco)]
    F3 = []
    for f in tris:
        q = [P3[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); F3.append(tuple(f) if nrm.dot(nin) > 0 else tuple(reversed(f)))
    used = sorted({i for f in F3 for i in f}); rm = {i: k for k, i in enumerate(used)}
    me = bpy.data.meshes.new("TRIAL_DocSurround"); me.from_pydata([tuple(P3[i]) for i in used], [], [tuple(rm[i] for i in f) for f in F3]); me.update()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(bpy.data.materials.get('M_CkLiner'))
    sur = bpy.data.objects.new("TRIAL_DocSurround", me); C_T.objects.link(sur)
    # alcove walls extended from the old front ring out to the surround face
    FR2 = [p+nin*(0.0010+D_MAX-0.002) for p in FR]; n_ = len(FR)
    V = [tuple(p) for p in FR2+FR]; F = [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)]
    me2 = bpy.data.meshes.new("TRIAL_DocAlcoveExt"); me2.from_pydata(V, [], F); me2.update()
    bm = bmesh.new(); bm.from_mesh(me2)
    ctr = sum(FR, Vector())/n_
    for f in bm.faces:
        if f.normal.length and (f.calc_center_median()-ctr).dot(f.normal) > 0: f.normal_flip()
    bm.to_mesh(me2); bm.free(); me2.materials.append(bpy.data.materials.get('M_CkLiner'))
    ext = bpy.data.objects.new("TRIAL_DocAlcoveExt", me2); C_T.objects.link(ext)
    # what it touches
    def tree(o):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); m = oe.to_mesh()
        T = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); oe.to_mesh_clear(); return T
    bpy.context.view_layer.update()
    TS = tree(sur); TE = tree(ext); hits = {}
    for n in ('CKPT_ConsKnob_L_Base', 'CKPT_ConsKnob_L', 'CKPT_ConsLt_L', 'CKPT_StowDoor_L', 'CKPT_MicHolder_L', 'CKPT_HandMic_L', 'CKPT_MicCord_L',
              'CKPT_SideConsole_L', 'CKPT_StowageLid_L', 'CKPT_Tiller', 'CKPT_CupHolder_L', 'CKPT_EFBMount_L', 'CKPT_Reveal_SideWin_L', 'CKPT_DocDoor_Cable'):
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        T = tree(o); k = len(TS.overlap(T))+len(TE.overlap(T))
        if k: hits[n] = k
    # how deep each object is buried: max surround offset under its footprint
    def buried(n):
        o = bpy.data.objects.get(n)
        if o is None: return None
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return round(max(delta(ab(p))+0.001 for p in bb)*1000, 1)
    R.update(depth_now_mm=round((FR[0]-BK[0]).length*1000, 1), depth_trial_mm=round(((FR[0]-BK[0]).length+D_MAX)*1000, 1), touches=hits,
             surround_under_mm={n: buried(n) for n in ('CKPT_ConsKnob_L_Base', 'CKPT_ConsLt_L', 'CKPT_StowDoor_L', 'CKPT_MicHolder_L', 'CKPT_CupHolder_L')},
             extent_sta=[round(min(p.y for p in P3), 3), round(max(p.y for p in P3), 3)], tris=len(F3))
    result = R
