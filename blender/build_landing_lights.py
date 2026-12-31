# DO328JET  -  LANDING LIGHTS v2.2 (2026-10-07; v2.1 lamp pushed back inside the skin; v2.2 2026-10-13 lamp centred behind the cover, well inside the skin - see below).  Pipeline step 16b: after build_extdet_fus.py (step 16) and build_bays.py (17);
# re-run after either (build_bays re-adds Bays/BaysClean at the end of the fairing's stack - this script puts LandLights back
# between them).
#   v1 (build_extdet_fus.py) laid an oval lens 1.5-5 mm over the UNCUT fairing; in the sim the semi-transparent lens and the skin
#   0.5-1.7 mm behind it flickered (the author, 'landing light.png').  v2: the cover outline is CUT out of FUS_BellyFairing (Boolean
#   'LandLights', cutter faces M_Cutter removed by BaysClean), a clear glass cover (LIGHT_LandingCover_*) fills the hole flush with
#   the skin, and a dark well (LIGHT_LandingWell_*) holds the PAR-46 sealed-beam lamp (LIGHT_LandingLamp_*).
# Sources: TMJ Lights Fig. 29 + text (landing lights in the MLG fairings' front, 450 W PAR-46, aimed 8 deg down / 2.5 deg outward);
#   cover outline from the D-BADA side camera (STA 8.52-9.02 / WL 1.51-1.67, extdet_geom LAND_LIGHTS); lamp from the head-on
#   telephoto 'front front front.jpg' (glare centre BL +-1.10 / WL 1.54 +-0.02).  Lamp WL 1.555 (inside that tolerance) so the
#   lamp face sits in the cover; well depth and lamp body ESTIMATED.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
XG = {}; exec(open(SCR+r"\extdet_geom.py", encoding="utf-8").read(), XG)
PALETTE.update({'M_LandingLens': (0.90, 0.93, 0.96, 0.12), 'M_LightWell': (0.14, 0.14, 0.15, 1), 'M_LampFace': (0.92, 0.92, 0.89, 1),
                'M_LampChrome': (0.86, 0.87, 0.89, 1), 'M_LampBody': (0.22, 0.22, 0.23, 1), 'M_Cutter': (1.0, 0.25, 0.1, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
C_DET = coll("EXT_Details", scn.collection); C_CUT = coll("CUT_LandLights", coll("CUTTERS", scn.collection))
fair = bpy.data.objects["FUS_BellyFairing"]
for m in [m for m in fair.modifiers if m.name == "LandLights"]: fair.modifiers.remove(m)
for n in ("LIGHT_Landing_L", "LIGHT_Landing_R", "LIGHT_LandingCover_L", "LIGHT_LandingCover_R", "LIGHT_LandingLamp_L", "LIGHT_LandingLamp_R",
          "LIGHT_LandingWell_L", "LIGHT_LandingWell_R", "CUT_LandLight_L", "CUT_LandLight_R"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
vl.update()
SK = Skin(["FUS_BellyFairing"], base_only=True)
LL = XG['LAND_LIGHTS']; LAMP = dict(bl=1.10, wl=1.555, r=0.073, behind=0.028, depth=0.135, down=8.0, out=2.5); R_LAMP = LAMP['r']
# v2.2 (the author, route test 2026-10-13: 'it looks as if the light isn't modeled to fit in the lenses properly' + circled screenshot): seen along
# the beam, the hole in the fairing (cover outline, side view) is centred ~60 mm inboard of and ~60 mm above the photo's glare point, so a
# lamp at BL 1.10 / WL 1.555 sat at the hole's aft-outboard edge, only 13 mm of it inside the outline; and the v2 well, pushed out radially
# to the lamp rim + 12 mm, stood up to 59 mm OUT of the fairing flank aft of the cover (the dark half-disc over the lamp).  Now the lamp axis
# goes through the centre of the largest circle that fits in the hole as seen along the beam (r 87 mm for the 75 mm rim), the lamp sits
# as far forward as the 6 mm skin margin allows, and the well runs from the hole edge straight in to a ring 10 mm round the lamp rim (a
# chord of the convex flank, so it stays inside the skin), then back to the back plate.  The glare-point BL / WL stay in LAMP for the record.
LAMP_CENTRE = 'hole'                                                  # 'hole' (v2.2) or 'photo' (v2.1: bl / wl above)
def inscribed(poly, n=60):
    """centre (a, b) and radius of the largest circle inside a closed 2-D outline (grid search, then two refinements)"""
    def dseg(p, a, b):
        ax, ay = b[0]-a[0], b[1]-a[1]; t = max(0.0, min(1.0, ((p[0]-a[0])*ax+(p[1]-a[1])*ay)/(ax*ax+ay*ay)))
        return math.hypot(p[0]-a[0]-t*ax, p[1]-a[1]-t*ay)
    m = len(poly); E = [(poly[i], poly[(i+1) % m]) for i in range(m)]
    def score(p): return min(dseg(p, a, b) for a, b in E) if inside2d(p, poly) else -1.0
    x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly); y0, y1 = min(p[1] for p in poly), max(p[1] for p in poly)
    best = (-1.0, None)
    for _r in range(3):
        for i in range(n+1):
            for j in range(n+1):
                p = (x0+(x1-x0)*i/n, y0+(y1-y0)*j/n); s_ = score(p)
                if s_ > best[0]: best = (s_, p)
        cx, cy = best[1]; hx, hy = (x1-x0)/n*2, (y1-y0)/n*2; x0, x1, y0, y1 = cx-hx, cx+hx, cy-hy, cy+hy
    return best[1], best[0]
made = []; checks = {}
# v2.1 (v0.21 bug report, the author: 'landing light bulbs are sticking out from lenses'): the lamp was set a fixed 28 mm behind the skin
# point on its axis, but the fairing flank is strongly inclined to the beam - the outboard part of the 146 mm rim came through the
# cover.  Now the lamp is pushed back along its axis until every rim / dome sample point is >= 6 mm inside the skin (signed distance
# to the evaluated fairing, outward face normals).
_dg = bpy.context.evaluated_depsgraph_get(); _fe = fair.evaluated_get(_dg); _fm = _fe.to_mesh()
FBV = BVHTree.FromPolygons([_fe.matrix_world @ v.co for v in _fm.vertices], [tuple(p_.vertices) for p_ in _fm.polygons]); _fe.to_mesh_clear()
def outside(p):
    h = FBV.find_nearest(p)
    return (p-h[0]).dot(h[1]) if h[0] is not None else -1.0
def inside2d(p, poly):
    x, y = p; c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): c = not c
    return c
for sd, sg in (('L', 1), ('R', -1)):
    vw = 'L' if sg > 0 else 'R'; c2 = (LL['y'], LL['z'])
    B = resample(shape_pts(dict(kind='ellipse', c=c2, w=LL['L'], h=LL['H']), 96), 0.006); m = len(B)
    # ---- cutter: the cover outline as a prism across the fairing flank (faces M_Cutter -> deleted by BaysClean)
    V = [(sg*0.80, a, b) for (a, b) in B]+[(sg*1.70, a, b) for (a, b) in B]
    F = [(k, (k+1) % m, m+(k+1) % m, m+k) for k in range(m)]+[tuple(reversed(range(m))), tuple(range(m, 2*m))]
    oc = MB().add(V, F, 'M_Cutter', smooth=False).build("CUT_LandLight_"+sd, C_CUT, sharp=0); oc.display_type = 'WIRE'; oc.hide_render = True
    # ---- lamp axis / position
    dn, ou = math.radians(LAMP['down']), math.radians(LAMP['out'])
    D = Vector((sg*math.sin(ou)*math.cos(dn), -math.cos(ou)*math.cos(dn), -math.sin(dn))).normalized()   # beam direction
    a_, b_, c_ = _frame_from(-D)                                      # a_ = into the well
    H = [SK.proj(vw, a, b) for (a, b) in B]
    Q = [h[0] for h in H]                                            # hole outline on the (uncut) skin
    Qc = sum(Q, Vector())/m; poly = [((q-Qc).dot(b_), (q-Qc).dot(c_)) for q in Q]
    if LAMP_CENTRE == 'hole':                                         # v2.2: centred in the hole as seen along the beam
        (cb, cc), r_in = inscribed(poly)
        Pf = Qc+b_*cb+c_*cc; behind = 0.0
        checks['hole_inscribed_r_mm_'+sd] = round(r_in*1000, 1)
    else:                                                             # v2.1: the photo's glare point, projected from ahead
        hf = SK.proj('F', sg*LAMP['bl'], LAMP['wl'])
        Pf = hf[0]; behind = LAMP['behind']
        checks['lamp_hit_in_cover_'+sd] = inside2d((Pf.y, Pf.z), B)
    pc = ((Pf-Qc).dot(b_), (Pf-Qc).dot(c_))
    checks['lamp_in_hole_mm_'+sd] = round(min(math.hypot(pc[0]-x_, pc[1]-y_) for x_, y_ in poly)*1000, 1)
    for _it in range(200):                                            # v2.1: back along the axis until the whole lamp is inside
        F0 = Pf-D*behind
        smp = [F0+a_*x+r*(math.cos(2*math.pi*k/36)*b_+math.sin(2*math.pi*k/36)*c_) for k in range(36)
               for (x, r) in ((-0.007, 0.0008), (-0.005, 0.04), (0.0, R_LAMP), (0.004, R_LAMP+0.002), (0.010, R_LAMP+0.016))]
        worst = max(outside(p) for p in smp)
        if worst < -0.006: break
        behind += 0.003
    checks['lamp_behind_mm_'+sd] = round(behind*1000, 1); checks['lamp_worst_mm_'+sd] = round(worst*1000, 1)
    W = lambda x, ph, r: F0+a_*x+r*(math.cos(ph)*b_+math.sin(ph)*c_)
    # ---- lamp: front lens dome, chrome rim, body tapering to the base (PAR-46: 146 mm dia)
    mbL = MB(); R = LAMP['r']
    v, f = revolve([(-0.007, 0.0008), (-0.0065, 0.02), (-0.005, 0.04), (-0.0025, 0.058), (0.0, R-0.004)], n=48, cap0=False, to_world=W)
    mbL.add(v, f, 'M_LampFace', smooth=True)
    v, f = revolve([(0.0, R-0.004), (-0.001, R+0.001), (0.004, R+0.002), (0.014, R+0.001)], n=48, to_world=W); mbL.add(v, f, 'M_LampChrome', smooth=True)
    v, f = revolve([(0.014, R+0.001), (0.050, R-0.006), (0.085, 0.050), (0.100, 0.030), (0.112, 0.016), (0.118, 0.0)], n=48, to_world=W)
    mbL.add(v, f, 'M_LampBody', smooth=True)
    for k in range(3):                                               # mounting tabs on the rim
        ph = 2*math.pi*k/3+0.5; p = W(0.010, ph, R+0.010)
        v, f = rbox(p, (0.006, 0.010, 0.004), (a_, math.cos(ph)*b_+math.sin(ph)*c_, (math.cos(ph)*b_+math.sin(ph)*c_).cross(a_)), r=0.002, seg=1)
        mbL.add(v, f, 'M_LampBody', smooth=False)
    ol = mbL.build("LIGHT_LandingLamp_"+sd, C_DET, origin=tuple(F0), sharp=50)
    ol["detail"] = ("Landing light lamp: 450 W PAR-46 sealed beam (146 mm), aimed %.0f deg down / %.1f deg outward (TMJ Lights Fig. 29); "
                    "face centre BL %.3f / WL %.3f / STA %.3f, centred behind the cover as seen along the beam (v2.2; the head-on photo's "
                    "glare point BL %.2f / WL %.3f put it at the hole edge); body ESTIMATED.  MSFS: emissive face + light at the origin"
                    % (LAMP['down'], LAMP['out'], F0.x, F0.z, F0.y, sg*LAMP['bl'], LAMP['wl']))
    ol["beam_dir"] = list(D); made.append(ol.name)
    # ---- well: from the hole edge back along the axis to a back plate; pushed clear of the lamp rim
    rw = R+0.010; Bp = F0+a_*max(LAMP['depth'], 0.130)
    U = []; Wb = []
    for q in Q:                                                       # v2.2: hole edge -> ring 10 mm round the rim, 6 mm behind the face
        rel = q-F0; rad = rel-a_*rel.dot(a_); rad = rad.normalized() if rad.length > 1e-6 else b_
        U.append(F0+a_*0.006+rad*rw); Wb.append(Bp+rad*rw)
    Vw = [tuple(p) for p in Q+U+Wb]; Fw = []
    for k in range(m):
        k2 = (k+1) % m
        Fw.append((k, k2, m+k2, m+k)); Fw.append((m+k, m+k2, 2*m+k2, 2*m+k))
    tri = tessellate_polygon([[Vector((p.dot(b_), p.dot(c_), 0)) for p in Wb]])
    Fw += [(2*m+t[0], 2*m+t[1], 2*m+t[2]) for t in tri]
    ow = MB().add(Vw, Fw, 'M_LightWell', smooth=False).build("LIGHT_LandingWell_"+sd, C_DET, recalc=False, sharp=40)
    # faces toward the axis / the front (inside of the well)
    bm = bmesh.new(); bm.from_mesh(ow.data); bm.faces.ensure_lookup_table()
    for f_ in bm.faces:
        cen = f_.calc_center_median(); rel = cen-F0; tow = -(rel-a_*rel.dot(a_)) if f_.index < 2*m else -a_
        if f_.normal.dot(tow) < 0: f_.normal_flip()
    bm.to_mesh(ow.data); bm.free()
    ow["detail"] = ("Landing light well behind the clear cover (dark): funnel from the hole edge to a ring 10 mm round the lamp rim, "
                    "cylinder back to the plate %.3f m behind the lamp face - ESTIMATED" % LAMP['depth'])
    made.append(ow.name)
    # ---- clear cover: flush shell filling the hole (CDT mesh, 3 mm thick), outer face 0.3 mm proud of the skin line
    pts = list(B); E = [(i, (i+1) % m) for i in range(m)]
    A0 = (min(p[0] for p in B), min(p[1] for p in B)); A1 = (max(p[0] for p in B), max(p[1] for p in B)); g = 0.010
    ga = A0[0]+g/2
    while ga < A1[0]:
        gb = A0[1]+g/2
        while gb < A1[1]:
            if inside2d((ga, gb), B) and min((ga-p[0])**2+(gb-p[1])**2 for p in B) > (0.5*g)**2: pts.append((ga, gb))
            gb += g
        ga += g
    vo, eo, fo, ov, oe, of_ = delaunay_2d_cdt([Vector(p) for p in pts], E, [], 0, 1e-9)
    o2 = {}
    for oi, lst in enumerate(ov):
        for k in lst: o2[k] = oi
    HH = [SK.proj_s(vw, p.x, p.y) for p in vo]
    nv = len(vo); Vc = [tuple(P+N*0.0003) for (P, N) in HH]+[tuple(P-N*0.003) for (P, N) in HH]; Fc = []
    for f_ in fo:
        cc = (sum(vo[i].x for i in f_)/3, sum(vo[i].y for i in f_)/3)
        if not inside2d(cc, B): continue
        Nf = sum((HH[i][1] for i in f_), Vector())
        p0, p1, p2 = (Vector(Vc[i]) for i in f_)
        ff = tuple(f_) if (p1-p0).cross(p2-p0).dot(Nf) >= 0 else tuple(reversed(f_))
        Fc.append(ff); Fc.append(tuple(nv+i for i in reversed(ff)))
    bo = [o2[i] for i in range(m)]; Cc = sum((Vector(Vc[i]) for i in bo), Vector())/m
    for k in range(m):
        k2 = (k+1) % m; ff = (bo[k], nv+bo[k], nv+bo[k2], bo[k2])
        p0, p1, p2 = (Vector(Vc[i]) for i in ff[:3]); mid = (Vector(Vc[bo[k]])+Vector(Vc[bo[k2]]))*0.5
        Fc.append(ff if (p1-p0).cross(p2-p0).dot(mid-Cc) >= 0 else tuple(reversed(ff)))
    oc2 = MB().add(Vc, Fc, 'M_LandingLens', smooth=True).build("LIGHT_LandingCover_"+sd, C_DET, recalc=False, sharp=60)
    oc2["detail"] = ("Landing light clear cover, flush in the MLG fairing's forward flank: STA %.2f-%.2f / WL %.2f-%.2f in the side view "
                     "(D-BADA camera), TMJ Lights Fig. 29; 3 mm glass" % (LL['y']-LL['L']/2, LL['y']+LL['L']/2, LL['z']-LL['H']/2, LL['z']+LL['H']/2))
    oc2["beam_down_deg"] = LAMP['down']; oc2["beam_out_deg"] = LAMP['out']; made.append(oc2.name)
    checks['lamp_face_'+sd] = [round(v_, 3) for v_ in F0]
# ---- boolean on the fairing, before BaysClean (which deletes the M_Cutter walls)
b = fair.modifiers.new("LandLights", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.operand_type = 'COLLECTION'
b.collection = C_CUT; b.use_hole_tolerant = True; b.material_mode = 'TRANSFER'
want = ['MLGBay', 'Bays', 'LandLights', 'BaysClean', 'CabinClear']
for i, n in enumerate([w for w in want if w in fair.modifiers]): fair.modifiers.move(fair.modifiers.find(n), i)
vl.update()
checks['fair_stack'] = [m_.name for m_ in fair.modifiers]
# ---- checks: hole open (first hit from ahead of the lamp = cover, then lamp face), clashes
dg = bpy.context.evaluated_depsgraph_get()
for sd, sg in (('L', 1), ('R', -1)):
    lamp = bpy.data.objects["LIGHT_LandingLamp_"+sd]; F0 = lamp.matrix_world.translation; D = Vector(lamp["beam_dir"])
    seq = []; p = F0+D*0.6
    for k in range(4):
        r = scn.ray_cast(dg, p, -D, distance=1.0)
        if not r[0]: break
        seq.append(r[4].name); p = r[1]-D*1e-4
    checks['ray_'+sd] = seq
def bvh(n):
    ob = bpy.data.objects[n]; oe = ob.evaluated_get(dg); me = oe.to_mesh(); M = ob.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
T = {n: bvh(n) for n in ("FUS_Body", "FUS_BellyFairing")}
for n in [o.name for o in bpy.data.objects if o.name.startswith("MLG_") and o.type == 'MESH']: T[n] = bvh(n)
ov = {}
for sd in ('L', 'R'):
    for part in ("LIGHT_LandingLamp_", "LIGHT_LandingWell_", "LIGHT_LandingCover_"):
        tp = bvh(part+sd)
        for n, t in T.items():
            k = len(tp.overlap(t))
            if k: ov[part+sd+'|'+n] = k
checks['overlaps'] = ov
if globals().get('SAVE', False): bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
