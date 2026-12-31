# DO328JET - TRIAL (not in the pipeline): LH side-wall furnishing panel brought inboard (the author 2026-10-12: "I'd like to see the more
# accurate version").  The TMJ p25 photo shows a flat wall round the document alcove with a deep straight reveal, i.e. the furnishing panel
# above the side console stands further inboard than the model's generic lining.  Trial = one smooth panel DZ_IN inboard of the lining from
# the stowage unit's aft end (Y_A) forward to the alcove, tapering back onto the lining between Y_T and Y_F (the nose narrows there and
# the glareshield ear sits above), from the console top / trough floor up to a ledge under the side-window sill; the alcove opening
# through it (walls extended).  The items on the wall are shown as deformed copies (x -= DZ(y)) with the originals hidden from render -
# nothing existing is edited.  exec() with optional DZ_IN; REMOVE=True deletes the trial and un-hides the originals.
# v2: face = degree-4 fit of the lining (smooth, also across the hole - v1 used ray hits + a cubic fallback: jagged alcove rim),
#     forward taper instead of running onto the strongly curved forward lining (v1 clashed with the GS ear), copies instead of moves.
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
DZ_IN = float(globals().get('DZ_IN', 0.040))
Y_F, Y_T, Y_A, Y_STEP = 3.300, 3.470, 4.450, 3.900            # forward end (on the lining) / full depth from / aft end / console step
Z_TOP, Z_B1, Z_B2 = 2.735, 2.4065, 2.280                      # ledge under the sill / console top + 1.5 mm / trough floor
Z_TOPF = 2.680                                                # top of the forward end (under the GS ear: v1 touched it at STA 3.40-3.48)
TC = "TRIAL_LHPanel"
ITEMS = ['CKPT_ConsKnob_L_Base', 'CKPT_ConsKnob_L', 'CKPT_ConsLt_L', 'CKPT_ConsLt_L_Lit', 'CKPT_CupHolder_L', 'CKPT_SideCBPanel_L',
         'CKPT_StowDoor_L']
HIDE = ['CKPT_MicHolder_L', 'CKPT_HandMic_L', 'CKPT_MicCord_L']      # no room for the hanger once the wall comes in (GS ear above, alcove aft)
R = {}
def dz(y):
    if y <= Y_F: return 0.0
    if y >= Y_T: return DZ_IN
    t = (y-Y_F)/(Y_T-Y_F); return DZ_IN*t*t*(3-2*t)
def kill_trial():
    c = bpy.data.collections.get(TC); un = []
    if c:
        for n in json.loads(c.get('hidden', '[]')):
            o = bpy.data.objects.get(n)
            if o: o.hide_render = False; o.hide_set(False); un.append(n)
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)
    return un
if globals().get('REMOVE'):
    result = {'removed': True, 'unhidden': kill_trial()}
else:
    kill_trial()
    C_T = bpy.data.collections.new(TC); bpy.data.collections['INT_Cockpit'].children.link(C_T)
    dg = bpy.context.evaluated_depsgraph_get()
    def world_tree(names):
        V = []; F = []
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None or o.type != 'MESH': continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
            V += [oe.matrix_world @ v.co for v in me.vertices]; F += [tuple(i+off for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
        return BVHTree.FromPolygons(V, F)
    LT = world_tree(['CKPT_Liner', 'CKPT_DocAlcoveFill'])
    def ray(y, z):
        h = LT.ray_cast(Vector((0.60, y, z)), Vector((1, 0, 0)), 0.8); return h[0].x if h[0] is not None else None
    # smooth lining surface: degree-4 fit to ray hits over the panel area, outside the alcove
    H = [(y, z, ray(y, z)) for y in np.arange(Y_F, Y_A+0.011, 0.02) for z in np.arange(Z_B2, Z_TOP+0.011, 0.02)
         if not (3.49 <= y <= 3.78 and 2.43 <= z <= 2.71)]
    H = np.array([h for h in H if h[2] is not None])
    def basis(y, z):
        y = np.asarray(y, float)-3.8; z = np.asarray(z, float)-2.5
        return np.stack([y**i*z**j for i in range(5) for j in range(5-i)], -1)
    LK, *_ = np.linalg.lstsq(basis(H[:, 0], H[:, 1]), H[:, 2], rcond=None)
    resid = basis(H[:, 0], H[:, 1]) @ LK-H[:, 2]
    def fit_x(y, z): return float(basis(y, z) @ LK)
    def face_x(y, z):
        x = fit_x(y, z)-dz(y); r = ray(y, z)
        return min(x, r-0.002) if r is not None else x                    # never behind the lining
    def face(y, z): return Vector((face_x(y, z), y, z))
    def back(y, z):
        r = ray(y, z); return Vector(((r if r is not None else fit_x(y, z))+0.003, y, z))
    alc = bpy.data.objects['CKPT_DocAlcove']; Ma = alc.matrix_world; nv = len(alc.data.vertices)//2
    FR = [Ma @ alc.data.vertices[i].co for i in range(nv)]
    HOLE = [(p.y, p.z) for p in FR]
    OUTL = [(Y_F, Z_B1), (Y_STEP, Z_B1), (Y_STEP, Z_B2), (Y_A, Z_B2), (Y_A, Z_TOP), (3.525, Z_TOP), (3.500, Z_TOPF+0.012), (Y_F, Z_TOPF-0.02)]
    def resample(poly, step):
        out = []
        for k in range(len(poly)):
            a, b = Vector(poly[k]), Vector(poly[(k+1) % len(poly)]); n = max(1, int((b-a).length/step))
            out += [tuple(a+(b-a)*(i/n)) for i in range(n)]
        return out
    OUT = resample(OUTL, 0.010)
    def in_poly(pt, poly):
        x, y = pt; c = False
        for k in range(len(poly)):
            (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
            if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
        return c
    grid = [(Y_F+i*0.010, Z_B2+j*0.010) for i in range(int((Y_A-Y_F)/0.010)+1) for j in range(int((Z_TOP-Z_B2)/0.010)+1)]
    grid = [g for g in grid if in_poly(g, OUTL) and not in_poly(g, HOLE) and min(math.hypot(g[0]-q[0], g[1]-q[1]) for q in OUT+HOLE) > 0.004]
    pts = OUT+HOLE+grid; ed = [(k, (k+1) % len(OUT)) for k in range(len(OUT))]
    o_ = len(OUT); ed += [(o_+k, o_+(k+1) % len(HOLE)) for k in range(len(HOLE))]
    res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
    def cen(f): return tuple(sum((Vector(vco[i]) for i in f), Vector((0, 0)))/3)
    tris = [f for f in res[2] if len(f) == 3 and in_poly(cen(f), OUTL) and not in_poly(cen(f), HOLE)]
    V = [face(y, z) for y, z in vco]; F = []
    for f in tris:
        q = [V[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); F.append(tuple(f) if nrm.x < 0 else tuple(reversed(f)))
    n_face = len(F)
    # returns (ledge, ends, bottom) along the outline: face edge -> lining (skipped where the face is already on the lining)
    o0 = len(V); n_ = len(OUT)
    V += [face(y, z) for y, z in OUT]+[back(y, z) for y, z in OUT]
    for k in range(n_):
        a, b = o0+k, o0+(k+1) % n_
        if (V[a+n_]-V[a]).x > 0.0035 or (V[b+n_]-V[b]).x > 0.0035: F.append((a, b, b+n_, a+n_))
    # alcove walls extended from the lining ring out to the panel face
    o1 = len(V); n2 = len(FR)
    V += [Vector((face_x(p.y, p.z)-0.0005, p.y, p.z)) for p in FR]+[p+Vector((0.002, 0, 0)) for p in FR]
    for k in range(n2): F.append((o1+k, o1+(k+1) % n2, o1+n2+(k+1) % n2, o1+n2+k))
    me = bpy.data.meshes.new("TRIAL_LHPanel"); me.from_pydata([tuple(p) for p in V], [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.faces.ensure_lookup_table()
    if sum(1 for f in bm.faces[:n_face] if f.normal.x > 0) > n_face//2:          # the face must look into the cockpit (-x)
        for f in bm.faces: f.normal_flip()
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(bpy.data.materials.get('M_CkLiner'))
    pan = bpy.data.objects.new("TRIAL_LHPanel", me); C_T.objects.link(pan)
    me.set_sharp_from_angle(angle=math.radians(40))
    # the wall items: deformed world-space copies, originals hidden from render
    hidden = []; copies = []
    for n in ITEMS:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH' or o.hide_render: continue
        m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        m2.transform(o.matrix_world)
        for v in m2.vertices: v.co.x -= dz(v.co.y)
        m2.update(); c = bpy.data.objects.new("TRIAL_"+n, m2); C_T.objects.link(c); copies.append(c.name)
        o.hide_render = True; o.hide_set(True); hidden.append(n)
    for n in HIDE:
        o = bpy.data.objects.get(n)
        if o is not None and not o.hide_render: o.hide_render = True; o.hide_set(True); hidden.append(n)
    C_T['hidden'] = json.dumps(hidden)
    bpy.context.view_layer.update()
    # clashes of the panel with everything round it
    def tree(o):
        oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = oe.to_mesh()
        T = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); oe.to_mesh_clear(); return T
    TP = tree(pan); hits = {}
    for n in ['CKPT_SideConsole_L', 'CKPT_StowageLid_L', 'CKPT_Tiller', 'CKPT_TillerPlacard', 'CKPT_StowUnit_L', 'CKPT_EFBMount_L',
              'CKPT_Reveal_SideWin_L', 'CKPT_Seal_SideWin_L', 'CKPT_WingLower_L', 'CKPT_ConsoleFwd_L', 'CKPT_PanelWing_L', 'CKPT_GSEar_L',
              'CKPT_DocBackWall', 'CKPT_DocDoor_Inner', 'CKPT_DocDoor_Cable', 'CKPT_Seat_L', 'CKPT_SeatArm_L_Out', 'CKPT_ConsoleTrim_L']+['TRIAL_'+n for n in ITEMS]:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        k = len(TP.overlap(tree(o)))
        if k: hits[n] = k
    pairs = {}
    for a in ('TRIAL_CKPT_StowDoor_L', 'TRIAL_CKPT_ConsKnob_L_Base'):
        for b in ('TRIAL_CKPT_StowDoor_L', 'CKPT_DocAlcove', 'CKPT_EFBMount_L', 'TRIAL_CKPT_ConsLt_L', 'CKPT_SideConsole_L', 'CKPT_GSEar_L'):
            oa, ob = bpy.data.objects.get(a), bpy.data.objects.get(b)
            if oa and ob and a != b:
                k = len(tree(oa).overlap(tree(ob)))
                if k: pairs[a+'|'+b] = k
    xs = [V[i].x for i in range(len(vco))]
    depth = [round((face_x(p.y, p.z)-p.x)*-1000+(FR[0]-Ma @ alc.data.vertices[nv].co).length*1000, 1) for p in FR[:1]]
    R.update(dz_in_mm=DZ_IN*1000, tris=len(tris), fit_resid_mm=[round(float(np.abs(resid).max())*1000, 1), round(float(np.sqrt((resid**2).mean()))*1000, 1)],
             hidden=hidden, copies=copies, panel_touches=hits, item_touches=pairs, face_x_range=[round(min(xs), 3), round(max(xs), 3)],
             alcove_depth_mm=depth)
    result = R
