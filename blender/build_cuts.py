# DO328JET  —  openings pass: cockpit glazing, cabin windows, doors and hatches.
# Run AFTER build_fus.py / build_parts.py / build_v2.py.
#   * FUS_Body and FUS_Dorsal get a skin (Solidify, 20 mm) and LIVE boolean cuts from the CUT_* collections
#     (move/resize a cutter in CUTTERS and the hole follows).
#   * Doors, hatches and glass are BAKED from the same skin (so they match the fuselage exactly) and get their
#     origin on the hinge line, ready for MSFS animation.  Re-run this script after any fuselage change.
# Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.
import bpy, math
from mathutils import Vector, Matrix
exec(open(r"C:\dev\do328jet\blender\blender_lib.py", encoding="utf-8").read())

SKIN = 0.020          # fuselage skin thickness for the blockout
SOLVER = 'MANIFOLD'   # fast; switch to 'EXACT' if a cut misbehaves
GAP = 0.005           # door / hatch gap
GLASS_INSET = 0.010   # glass sits 10 mm inside the outer skin
GLASS_T = 0.006
OVERLAP = 0.015       # glass extends under the skin edge

scn = bpy.context.scene
vl = bpy.context.view_layer

# ------------------------------------------------------------------ collections
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]:
        parent.children.link(c)
    return c
def find_lc(name, root=None):
    root = root or vl.layer_collection
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
def clear(c):
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)

C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUT_BODY = coll("CUT_Body", C_CUTTERS)
C_CUT_DORSAL = coll("CUT_Dorsal", C_CUTTERS)
C_CUT_MISC = coll("CUT_PanelsGlass", C_CUTTERS)
for c in (C_CUT_BODY, C_CUT_DORSAL, C_CUT_MISC): clear(c)
C_CUTTERS.hide_render = True
C_DOORS = get_coll("EXT_Doors")
C_GLASS = coll("EXT_Glass", get_coll("EXT"))
clear(C_DOORS); clear(C_GLASS)

M_GLASS = bpy.data.materials.get("M_Glass") or bpy.data.materials.new("M_Glass")
M_GLASS.diffuse_color = (0.03, 0.05, 0.08, 1)
M_GREY = bpy.data.materials.get("M_Blockout")
M_DOOR = bpy.data.materials.get("M_Door") or bpy.data.materials.new("M_Door")
M_DOOR.diffuse_color = (0.76, 0.78, 0.82, 1)
M_CUT = bpy.data.materials.get("M_Cutter") or bpy.data.materials.new("M_Cutter")
M_CUT.diffuse_color = (1.0, 0.25, 0.1, 0.35)

# ------------------------------------------------------------------ 2D outlines (u,v), CCW
def rrect(cu, cv, w, h, r, n=8):
    r = min(r, w/2-1e-4, h/2-1e-4); pts = []
    for (ccx, ccy, a0) in [(cu+w/2-r, cv-h/2+r, -90), (cu+w/2-r, cv+h/2-r, 0), (cu-w/2+r, cv+h/2-r, 90), (cu-w/2+r, cv-h/2+r, 180)]:
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((ccx+r*math.cos(a), ccy+r*math.sin(a)))
    return pts
def oval(cu, cv, w, h, p=2.6, n=40):
    pts = []
    for k in range(n):
        t = 2*math.pi*k/n; c = math.cos(t); s = math.sin(t)
        pts.append((cu+w/2*math.copysign(abs(c)**(2/p), c), cv+h/2*math.copysign(abs(s)**(2/p), s)))
    return pts
def offset(poly, d):
    """offset a CCW convex polygon outward by d"""
    n = len(poly); lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i+1) % n]
        ex, ey = x1-x0, y1-y0; L = math.hypot(ex, ey) or 1e-9
        nx, ny = ey/L, -ex/L
        lines.append(((x0+nx*d, y0+ny*d), (ex, ey)))
    out = []
    for i in range(n):
        (p, e), (q, f) = lines[i-1], lines[i]
        den = e[0]*f[1]-e[1]*f[0]
        if abs(den) < 1e-12: out.append(q); continue
        t = ((q[0]-p[0])*f[1]-(q[1]-p[1])*f[0])/den
        out.append((p[0]+e[0]*t, p[1]+e[1]*t))
    return out
def ccw(poly):
    a = sum(poly[i][0]*poly[(i+1) % len(poly)][1]-poly[(i+1) % len(poly)][0]*poly[i][1] for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]

# ------------------------------------------------------------------ prisms
def prism_geo(poly, axis, a0, a1):
    """closed prism; poly in the plane normal to axis: 'x' -> (STA,WL); 'y' -> (BL,WL); 'z' -> (BL,STA)"""
    poly = ccw(poly); n = len(poly)
    def P(u, v, a):
        return {'x': (a, u, v), 'y': (u, a, v), 'z': (u, v, a)}[axis]
    verts = [P(u, v, a0) for (u, v) in poly]+[P(u, v, a1) for (u, v) in poly]
    faces = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]
    for i in range(n):
        j = (i+1) % n; faces.append((i, n+i, n+j, j))
    return verts, faces
def cutter(name, geos, colls):
    V = []; F = []
    for (v, f) in geos:
        o = len(V); V += v; F += [tuple(i+o for i in fc) for fc in f]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    for c in colls: c.objects.link(ob)
    ob.display_type = 'WIRE'; ob.hide_render = True
    me.materials.append(M_CUT)
    return ob
def _basis(n):
    n = Vector(n).normalized()
    e1 = n.cross(Vector((0, 0, 1)))
    if e1.length < 1e-6: e1 = n.cross(Vector((0, 1, 0)))
    e1.normalize(); e2 = n.cross(e1)
    return n, e1, e2
def plane_offset(pts3, n, d):
    """offset a convex planar 3D polygon outward by d, in its own plane"""
    n, e1, e2 = _basis(n); o = Vector(pts3[0])
    uv = ccw([((Vector(p)-o).dot(e1), (Vector(p)-o).dot(e2)) for p in pts3])
    return [tuple(o+e1*u+e2*v) for (u, v) in offset(uv, d)]
def nprism_geo(pts3, n, d_in, d_out):
    """prism extruded along the plane normal n (walls square to the glass, like a real frame)"""
    n = Vector(n).normalized(); P = [Vector(p) for p in pts3]; N = len(P)
    verts = [tuple(p-n*d_in) for p in P]+[tuple(p+n*d_out) for p in P]
    faces = [tuple(range(N)), tuple(range(2*N-1, N-1, -1))]
    for i in range(N):
        j = (i+1) % N; faces.append((i, N+i, N+j, j))
    return verts, faces
def prism(name, poly, axis, a0, a1, colls):
    return cutter(name, [prism_geo(poly, axis, a0, a1)], colls)

SIDE = {'L': (0.30, 1.70), 'R': (-1.70, -0.30)}

# ------------------------------------------------------------------ specs
WIN_W, WIN_H, WIN_WL = 0.25, 0.40, 2.757
# v12.2 (2026-10-05): window centreline WL 2.82 (GA side view, drawn 2.60-3.00) -> 2.757 = top of carpet WL 1760 + 997
# (Dornier typical fuselage cross-section, CabinFuse: window centreline tick; the window gap in the section spans 0.79-1.19
# above the carpet).  Approved by the author.  Type III hatches move with it and grow to the D-BADC photo size (window bottom ->
# hatch bottom 0.354, hatch top -> window top 0.228 => ~0.97 tall, centre 0.063 below the window centre; width ~0.56):
# larger than the TCDS CLEAR opening 0.916 x 0.508, sill 0.45 above the carpet (Type III step-up <= 0.508).
# v8 (2026-10-05): every cabin window sits centred between a frame pair (SRM 51-00-00 Fig. 4 sheets 2/3, LH side measured
# to +-3 cm: 6.583 7.409 8.193 8.971 9.777 10.354 11.222 | 12.862 13.999 14.725).  The RH side keeps the photo pattern
# (five at ~0.79, then 0.53 and 0.90 gaps) snapped to the same frame bays; RH 8/9 in bays 28/29 and 30/31.
WIN_L = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.861, 13.982, 14.729]   # bays 15/16 17/18 19/20 21/22 23/24 24/25 26/27 30/31 33/34 35A/36
WIN_R = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.040, 12.861]           # same bays; RH 8 = 28/29
exec(open(r"C:\dev\do328jet\blender\cockpit_geom.py", encoding="utf-8").read())
# cockpit glazing (v10) from cockpit_geom.py: WS (front-view corners) on the flat windshield plane (ws_pt, normal WS_N);
# SW (STA, WL outline) on the CURVED skin (skin_pt) - the side windows are curved glass (TMJ Windows 3.1.2)
DOORS = [
    # name, side, outline (STA,WL) as rrect(cSTA, cWL, w, h, r), hinge (see MOTION), window centre or None
    dict(name="DOOR_Main_L",     side='L', rr=(5.480, 2.590, 0.760, 1.720, 0.10), hinge='bottom', win=None),
    dict(name="HATCH_TypeIII_L", side='L', rr=(11.962, WIN_WL-0.063, 0.560, 0.970, 0.09), hinge='centre', win=(11.962, WIN_WL)),   # STA: SRM sheet 3; size v12.2
    dict(name="DOOR_Baggage_L",  side='L', rr=(15.800, 2.675, 0.940, 1.590, 0.12), hinge='parallel', win=None),
    dict(name="HATCH_TypeIII_R", side='R', rr=(5.450, WIN_WL-0.063, 0.560, 0.970, 0.09), hinge='centre', win=(5.450, WIN_WL)),
    dict(name="DOOR_Service_R",  side='R', rr=(14.105, 2.515, 0.640, 1.410, 0.10), hinge='parallel', win=None),     # SRM sheet 3 (dashed, STA 13.83-14.39)
]
ROOF_HATCH = (0.0, 4.575, 0.522, 0.494, 0.05)     # (cBL, cSTA, w(BL), h(STA), r) — TCDS 0.494 x 0.522; v0.65d: STA 4.520 (FCOM top view) -> 4.575
                                                   # (AMSA photos solved on the glazing, tools/hatchpos; TMJ Doors 'between FR10 and FR11'; move_roofhatch.py)

# ------------------------------------------------------------------ cutters
body = bpy.data.objects["FUS_Body"]; dors = bpy.data.objects["FUS_Dorsal"]
cut = {}
GL_GEOS = []; GC_GEOS = []
for i, s in enumerate(WIN_L):
    prism(f"CUT_Win_L{i+1:02d}", oval(s, WIN_WL, WIN_W, WIN_H), 'x', *SIDE['L'], [C_CUT_BODY])
    GL_GEOS.append(prism_geo(offset(ccw(oval(s, WIN_WL, WIN_W, WIN_H)), OVERLAP), 'x', *SIDE['L']))
for i, s in enumerate(WIN_R):
    prism(f"CUT_Win_R{i+1:02d}", oval(s, WIN_WL, WIN_W, WIN_H), 'x', *SIDE['R'], [C_CUT_BODY])
    GL_GEOS.append(prism_geo(offset(ccw(oval(s, WIN_WL, WIN_W, WIN_H)), OVERLAP), 'x', *SIDE['R']))
for sgn, sd in ((1, 'L'), (-1, 'R')):
    # cockpit glazing: outlines live on the flat facets, cutters extruded along the facet normal
    # windshield: flat pane, cutter along the plane normal
    pts = [(sgn*p[0], p[1], p[2]) for p in [ws_pt(u, v) for (u, v) in WS]]; nrm = (sgn*WS_N[0], WS_N[1], WS_N[2])
    cutter(f"CUT_Windshield_{sd}", [nprism_geo(pts, nrm, 0.10, 0.10)], [C_CUT_BODY])
    GC_GEOS.append(nprism_geo(plane_offset(pts, nrm, OVERLAP), nrm, 0.10, 0.10))
    # side window (v10): CURVED glass on the skin - outline (STA, WL) projected onto the skin, cut along its mean normal
    sk = [skin_pt(u, v) for (u, v) in SW_C]
    nm_ = (Vector(sk[2])-Vector(sk[0])).cross(Vector(sk[3])-Vector(sk[1])).normalized()
    if nm_.x < 0: nm_ = -nm_
    nrm = (sgn*nm_.x, nm_.y, nm_.z)
    pts = [(sgn*p[0], p[1], p[2]) for p in [skin_pt(u, v) for (u, v) in SW]]
    cutter(f"CUT_SideWin_{sd}", [nprism_geo(pts, nrm, 0.10, 0.10)], [C_CUT_BODY])
    gpts = [(sgn*p[0], p[1], p[2]) for p in [skin_pt(u, v) for (u, v) in offset(ccw(list(SW)), OVERLAP)]]
    GC_GEOS.append(nprism_geo(gpts, nrm, 0.10, 0.10))
for d in DOORS:
    cs, cw, w, h, r = d['rr']
    prism("CUT_"+d['name'], rrect(cs, cw, w+2*GAP, h+2*GAP, r+GAP), 'x', *SIDE[d['side']], [C_CUT_BODY])
    cut["P_"+d['name']] = prism("CUTP_"+d['name'], rrect(cs, cw, w, h, r), 'x', *SIDE[d['side']], [C_CUT_MISC])
    if d['win']:
        cut["W_"+d['name']] = prism("CUTW_"+d['name'], oval(d['win'][0], d['win'][1], WIN_W, WIN_H), 'x', *SIDE[d['side']], [C_CUT_MISC])
        cut["G_"+d['name']] = prism("CUTG_"+d['name'], offset(ccw(oval(d['win'][0], d['win'][1], WIN_W, WIN_H)), OVERLAP), 'x', *SIDE[d['side']], [C_CUT_MISC])
cut["G_Cabin"] = cutter("CUTG_Cabin", GL_GEOS, [C_CUT_MISC])
cut["G_Cockpit"] = cutter("CUTG_Cockpit", GC_GEOS, [C_CUT_MISC])
cx, cy, hw, hl, hr = ROOF_HATCH
prism("CUT_HATCH_Roof", rrect(cx, cy, hw+2*GAP, hl+2*GAP, hr+GAP), 'z', 3.62, 4.40, [C_CUT_BODY, C_CUT_DORSAL])
cut["P_HATCH_Roof"] = prism("CUTP_HATCH_Roof", rrect(cx, cy, hw, hl, hr), 'z', 3.62, 4.40, [C_CUT_MISC])

lc = find_lc("CUTTERS")
if lc: lc.hide_viewport = True

# ------------------------------------------------------------------ live skin + cuts on the fuselage
def add_skin(ob):
    for m in list(ob.modifiers):
        if m.name in ("Skin", "Cuts"): ob.modifiers.remove(m)
    so = ob.modifiers.new("Skin", 'SOLIDIFY'); so.thickness = SKIN; so.offset = -1.0
    so.use_even_offset = True; so.use_quality_normals = True; so.use_rim = True
    return so
def add_cuts(ob, c):
    b = ob.modifiers.new("Cuts", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = SOLVER
    b.operand_type = 'COLLECTION'; b.collection = c
    return b
add_skin(body); add_cuts(body, C_CUT_BODY)
add_skin(dors); add_cuts(dors, C_CUT_DORSAL)

# ------------------------------------------------------------------ baked panels / glass
def bake(src, name, coll, steps, origin=(0, 0, 0), mat=None):
    tmp = bpy.data.objects.new("__tmp_"+name, src.data); scn.collection.objects.link(tmp)
    mm = tmp.modifiers.new("Mirror", 'MIRROR'); mm.use_axis[0] = True; mm.use_clip = True; mm.use_mirror_merge = True; mm.merge_threshold = 0.0005
    for fn in steps: fn(tmp)
    vl.update()
    ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    bpy.data.objects.remove(tmp, do_unlink=True)
    me.name = name
    me.transform(Matrix.Translation(-Vector(origin)))
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob.location = origin
    if mat:
        me.materials.clear(); me.materials.append(mat)
    return ob
def skin(t):
    so = t.modifiers.new("Skin", 'SOLIDIFY'); so.thickness = SKIN; so.offset = -1.0; so.use_even_offset = True; so.use_rim = True
def glass_shell(t):
    dp = t.modifiers.new("Inset", 'DISPLACE'); dp.mid_level = 0.0; dp.strength = -GLASS_INSET; dp.direction = 'NORMAL'
    so = t.modifiers.new("Glass", 'SOLIDIFY'); so.thickness = GLASS_T; so.offset = -1.0; so.use_even_offset = True; so.use_rim = True
def isect(obj):
    def f(t):
        b = t.modifiers.new("Isect", 'BOOLEAN'); b.operation = 'INTERSECT'; b.solver = SOLVER; b.operand_type = 'OBJECT'; b.object = obj
    return f
def diff(obj):
    def f(t):
        b = t.modifiers.new("Diff", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = SOLVER; b.operand_type = 'OBJECT'; b.object = obj
    return f
# How each door/hatch opens (FCOM Doors ch.) - stored on the object as a custom property for the animation pass.
MOTION = {
    'bottom':   "Hinged at the sill; drops outward and down under its own weight with a gas spring; integral airstair.",
    'centre':   "Plug-type emergency hatch: pulled inward and removed; origin at the hatch centre.",
    'parallel': "Plug door on parallel arms: lifts out of the frame, then swings outward and AFT staying parallel "
                "to the fuselage, locking open against the skin aft of the opening. Animate as translation only (no rotation); origin at the door centre.",
}
def hinge_point(d):
    cs, cw, w, h, r = d['rr']; sx = 1 if d['side'] == 'L' else -1
    xw = lambda z: sx*math.sqrt(max(1.44-(z-2.5)**2, 0.0))
    if d['hinge'] == 'bottom': return (xw(cw-h/2), cs, cw-h/2)
    if d['hinge'] == 'fwd':    return (xw(cw), cs-w/2, cw)
    return (xw(cw), cs, cw)

made = []
for d in DOORS:
    steps = [skin, isect(cut["P_"+d['name']])]
    if d['win']: steps.append(diff(cut["W_"+d['name']]))
    o = bake(body, d['name'], C_DOORS, steps, origin=hinge_point(d), mat=M_DOOR); made.append(o.name)
    o["open_motion"] = MOTION[d['hinge']]
    if d['win']:
        g = bake(body, "GLASS_"+d['name'].split('_', 1)[1], C_GLASS, [glass_shell, isect(cut["G_"+d['name']])], origin=hinge_point(d), mat=M_GLASS)
        g.parent = o; g.matrix_parent_inverse = o.matrix_world.inverted(); made.append(g.name)
o = bake(dors, "HATCH_Roof", C_DOORS, [skin, isect(cut["P_HATCH_Roof"])], origin=(cx, cy, 3.75), mat=M_DOOR); made.append(o.name)
o = bake(body, "GLASS_Cockpit", C_GLASS, [glass_shell, isect(cut["G_Cockpit"])], mat=M_GLASS); made.append(o.name)
o = bake(body, "GLASS_Cabin", C_GLASS, [glass_shell, isect(cut["G_Cabin"])], mat=M_GLASS); made.append(o.name)
bpy.ops.wm.save_mainfile()
result = {"made": made, "cutters_body": len(C_CUT_BODY.objects),
          "door_faces": {n: len(bpy.data.objects[n].data.polygons) for n in made}}
