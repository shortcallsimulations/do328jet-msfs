# DO328JET  -  tail pass 2 (2026-10-07).  Pipeline step 15b: run after build_extdet_tail.py (step 15) - it replaces that step's
# EMP_DeiceBoot_HT and re-meshes EMP_DorsalFin in place (modifiers / material untouched).
#   1. EMP_DorsalFin: the fillet now ends AT the fin kink (tail_geom v12.4) and everything above WL 4.45 inside the fin's chord is
#      pulled under the fin skin (emp_mesh v12.4) - the fin LE boot shows from the kink up (the author's sim shot; D-CDAX photo).
#   2. EMP_DeiceBoot_HT: upper + lower strips welded into one band per section (no groove along the LE), and the OUTER section now
#      follows the tip curve round the corner to the elevator-horn gap.  v1 ended at |BL| 3.30 with a chordwise limit taken from
#      the STRAIGHT LE line, so the band thinned out to nothing where the tip curve starts and the tips read white (the author:
#      'elevator horns (need boots)').  IMG_7439 (VH-PPJ from below): the dark band wraps the tip corner up to the horn gap.
#   3. Horn anti-icing heater mats (TMJ Ice & Rain 4 / Fig. 16: electrical heating elements 35HH/1, 35HH/2 on the elevator horns,
#      55HH on the rudder horn; FCOM: 'an electrical heater mat ... for each elevator horn and the rudder horn'): dark mats over
#      each horn's front face and 20 mm onto its skins, parented to the moving surface.  Extent ESTIMATED (D-CDAX: dark strip at
#      the rudder-horn gap; IMG_7439: dark lip on the elevator horn's front edge).
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
XG = {}; exec(open(SCR+r"\extdet_geom.py", encoding="utf-8").read(), XG)
NS = {}; exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), NS); NS['TG'] = NS
exec(open(SCR+r"\emp_mesh.py", encoding="utf-8").read(), NS)
TGd = NS
PALETTE.update({'M_DeiceBoot': (0.06, 0.06, 0.065, 1), 'M_HornHeater': (0.05, 0.05, 0.055, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0); vl.update()
C_DET = coll("EXT_Details", scn.collection)
checks = {}; made = []
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def world_mesh(name):
    o = bpy.data.objects[name]; hv = o.hide_viewport; o.hide_viewport = False; vl.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world)
    o.hide_viewport = hv; return me
def finish(ob, detail, parent=None):
    ob["detail"] = detail
    if parent is not None:
        P = bpy.data.objects[parent]; ob.parent = P; ob.matrix_parent_inverse = P.matrix_world.inverted()
    made.append(ob.name); return ob
# ------------------------------------------------------------------ 1. dorsal fin re-mesh (in place)
V, F = NS['dorsal_fin']()
o = bpy.data.objects["EMP_DorsalFin"]; old = o.data
me = bpy.data.meshes.new("EMP_DorsalFin_new"); me.from_pydata(V, [], F); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
for m in old.materials: me.materials.append(m)
o.data = me; bpy.data.meshes.remove(old); me.name = "EMP_DorsalFin"
checks['dorsal_verts'] = len(me.vertices)
# ------------------------------------------------------------------ welded skin strips
def cut_pieces(src_me, plane_sets):
    """faces of src_me inside each convex plane set (keep the side AGAINST each normal), all pieces welded into one bmesh"""
    VS = []; FS = []
    for planes in plane_sets:
        b = bmesh.new(); b.from_mesh(src_me)
        for co, no in planes:
            b.verts.ensure_lookup_table()
            bmesh.ops.bisect_plane(b, geom=b.verts[:]+b.edges[:]+b.faces[:], plane_co=Vector(co), plane_no=Vector(no),
                                   clear_outer=True, clear_inner=False, dist=1e-6)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        idx = {v: i for i, v in enumerate(b.verts)}; off = len(VS)
        VS += [v.co.copy() for v in b.verts]; FS += [tuple(off+idx[v] for v in f.verts) for f in b.faces]; b.free()
    b = bmesh.new(); BVs = [b.verts.new(v) for v in VS]
    for f in FS:
        try: b.faces.new([BVs[i] for i in f])
        except ValueError: pass
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=3e-5)
    return b
def thicken(b, proud, back, feather=0.4):
    b.normal_update(); vs = list(b.verts); idx = {v: i for i, v in enumerate(vs)}; n = len(vs)
    edge_v = set()
    for e in b.edges:
        if e.is_boundary: edge_v.add(e.verts[0]); edge_v.add(e.verts[1])
    V = [tuple(v.co+v.normal*proud*(feather if v in edge_v else 1.0)) for v in vs]+[tuple(v.co-v.normal*back) for v in vs]
    F = []
    for f in b.faces:
        ids = [idx[v] for v in f.verts]; F.append(tuple(ids)); F.append(tuple(n+i for i in reversed(ids)))
    for e in b.edges:
        if e.is_boundary:
            a, c = idx[e.verts[0]], idx[e.verts[1]]; f = e.link_faces[0]; fv = list(f.verts)
            ia = fv.index(e.verts[0]); ib = fv.index(e.verts[1])
            F.append((c, a, n+a, n+c) if (ia+1) % len(fv) == ib else (a, c, n+c, n+a))
    return V, F
# ------------------------------------------------------------------ 2. HT boots
kill("EMP_DeiceBoot_HT")
HB = XG['HT_BOOT']; L0 = TGd['HT_LE0']; L1 = TGd['HT_LE1']; kl = (L1[0]-L0[0])/(L1[1]-L0[1])
zc0 = TGd['HT_Z_LE']; zc1 = TGd['HT_Z_TE']; s_ = (zc1-zc0)/(TGd['HT_TE0'][0]-L0[0])
SPLIT = {'upper': ((0, L0[0], zc0), (0, s_, -1)), 'lower': ((0, L0[0], zc0), (0, -s_, 1))}
def chord_at(surf, b):
    c0, c1 = HB[surf]; return c0+(c1-c0)*(b-HB['b0'])/(HB['b1']-HB['b0'])
B_CURVE = 2.95                                         # straight-LE part ends here; the rest follows the LE curve
STA_END = 21.580                                       # band ends 1-2 cm ahead of the elevator-horn gap (HORN_X 21.598)
TIP = TGd['_HT_TIPC']
def bz(t): return TGd['bez3'](*TIP, t)
def bzd(t):
    p0, p1, p2, p3 = TIP; m = 1-t
    return (3*m*m*(p1[0]-p0[0])+6*m*t*(p2[0]-p1[0])+3*t*t*(p3[0]-p2[0]), 3*m*m*(p1[1]-p0[1])+6*m*t*(p2[1]-p1[1])+3*t*t*(p3[1]-p2[1]))
lo_, hi_ = 0.0, 1.0
for _ in range(50):
    mid = 0.5*(lo_+hi_)
    if bz(mid)[0] < STA_END: lo_ = mid
    else: hi_ = mid
T_END = lo_; checks['ht_tip_t_end'] = round(T_END, 4); checks['ht_tip_end_bl'] = round(bz(T_END)[1], 4)
ht_me = world_mesh("EMP_HT"); mbB = MB(); seg = 0
for sg in (1, -1):
    def XY(sta, b): return Vector((sg*b, sta, 0.0))
    ctr = XY(21.8, 1.7)
    # polyline along the LE: straight-line point at B_CURVE, then the tip Bezier (its t=0 is the end of the straight LE)
    pts = [(L0[0]+kl*B_CURVE, B_CURVE)]+[bz(T_END*k/14) for k in range(15)]
    tans = [(kl, 1.0)]+[bzd(T_END*k/14) for k in range(15)]
    R = [XY(*p) for p in pts]
    T = [Vector((sg*d[1], d[0], 0.0)).normalized() for d in tans]
    Nn = []
    for p, t in zip(R, T):
        n = Vector((-t.y, t.x, 0.0))
        if n.dot(ctr-p) < 0: n = -n
        Nn.append(n)
    for (ba, bb_, outer) in ((HB['b0'], HB['b_split']-HB['gap']/2, False), (HB['b_split']+HB['gap']/2, B_CURVE, True)):
        sets = []
        for surf in ('upper', 'lower'):
            c0, c1 = HB[surf]; kc = (c1-c0)/(HB['b1']-HB['b0']); kk = kl+kc; c_at0 = c0-kc*HB['b0']
            P = [((0, L0[0]+c_at0, 0), (-sg*kk, 1, 0)), ((sg*ba, 0, 0), (-sg, 0, 0)), SPLIT[surf]]
            P.append((tuple(R[0]), tuple(T[0])) if outer else ((sg*bb_, 0, 0), (sg, 0, 0)))
            sets.append(P)
        if outer:                                     # sectors along the LE curve, perpendicular to it
            for surf in ('upper', 'lower'):
                c = chord_at(surf, B_CURVE)
                for j in range(len(R)-1):
                    if (R[j+1]-R[j]).length < 1e-5: continue
                    nm = (Nn[j]+Nn[j+1]).normalized(); M = (R[j]+R[j+1])*0.5
                    sets.append([(tuple(R[j]), tuple(-T[j])), (tuple(R[j+1]), tuple(T[j+1])), (tuple(M+nm*c), tuple(nm)), SPLIT[surf]])
        b = cut_pieces(ht_me, sets)
        if b.faces:
            Vb, Fb = thicken(b, XG['BOOT_PROUD'], XG['BOOT_BACK']); mbB.add(Vb, Fb, 'M_DeiceBoot', smooth=True); seg += 1
        b.free()
o = mbB.build("EMP_DeiceBoot_HT", C_DET, sharp=50)
finish(o, "HT LE de-icer boots, inner + outer section each side (TMJ Ice & Rain Fig. 13), |BL| %.2f-%.2f split at %.2f (INFERRED); "
          "lower %.2f -> %.2f m aft of the LE, upper %.2f -> %.2f (INFERRED); v2 (2026-10-07): upper+lower welded, the outer section "
          "follows the tip curve round the corner to STA %.3f, just ahead of the elevator-horn gap (IMG_7439)"
          % (HB['b0'], HB['b1'], HB['b_split'], HB['lower'][0], HB['lower'][1], HB['upper'][0], HB['upper'][1], STA_END))
checks['ht_boot_sections'] = seg; checks['ht_boot_verts'] = len(o.data.vertices); bpy.data.meshes.remove(ht_me)
# ------------------------------------------------------------------ 3. horn heater mats
HP, HBK = 0.0012, 0.002
for sd, sg in (('L', 1), ('R', -1)):
    kill("EMP_HornHeater_Elev_"+sd)
    src = world_mesh("EMP_Elevator_"+sd)
    b = cut_pieces(src, [[((sg*(TGd['ELEV_B1']+0.006), 0, 0), (-sg, 0, 0)), ((0, TGd['HORN_X']+0.020, 0), (0, 1, 0))]])
    if b.faces:
        Vh, Fh = thicken(b, HP, HBK); ob = MB().add(Vh, Fh, 'M_HornHeater', smooth=True).build("EMP_HornHeater_Elev_"+sd, C_DET, sharp=50)
        finish(ob, "Elevator-horn anti-icing heater mat (%s): electrical heating element 35HH/%d (TMJ Ice & Rain Fig. 16), over the horn's "
                   "front face and 20 mm onto its skins - extent ESTIMATED; moves with the elevator" % (sd, 2 if sg > 0 else 1),
               parent="EMP_Elevator_"+sd)
        checks['heater_elev_'+sd] = len(ob.data.vertices)
    b.free(); bpy.data.meshes.remove(src)
kill("EMP_HornHeater_Rudder")
src = world_mesh("EMP_Rudder"); h0, h1 = TGd['HORN0'], TGd['HORN1']
d = Vector((0, h1[0]-h0[0], h1[1]-h0[1])).normalized(); nrm = Vector((0, -d.z, d.y))
if nrm.y < 0: nrm = -nrm
b = cut_pieces(src, [[((0, 0, TGd['RUD_UP_BOT']+0.004), (0, 0, -1)), (tuple(Vector((0, h0[0], h0[1]))+nrm*0.020), tuple(nrm))]])
if b.faces:
    Vh, Fh = thicken(b, HP, HBK); ob = MB().add(Vh, Fh, 'M_HornHeater', smooth=True).build("EMP_HornHeater_Rudder", C_DET, sharp=50)
    finish(ob, "Rudder-horn anti-icing heater mat: electrical heating element 55HH (TMJ Ice & Rain Fig. 16; heated with the LH HORNS "
               "button), over the horn's front face above the HT and 20 mm onto its skins - extent ESTIMATED (D-CDAX: dark strip in "
               "the horn gap); moves with the rudder", parent="EMP_Rudder")
    checks['heater_rudder'] = len(ob.data.vertices)
b.free(); bpy.data.meshes.remove(src)
# ------------------------------------------------------------------ checks
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def bvh(n):
    ob = bpy.data.objects[n]; oe = ob.evaluated_get(dg); m = oe.to_mesh(); M = ob.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); oe.to_mesh_clear(); return t
# fin boot visible from the side just above the kink?  (first hit from outside at BL +-0.6)
vis = {}
for z in (4.47, 4.50, 4.55, 4.62, 4.70):
    le = TGd['fin_le'](z)
    for sg in (1, -1):
        r = scn.ray_cast(dg, Vector((sg*0.8, le+0.04, z)), Vector((-sg, 0, 0)), distance=1.0)
        vis["%.2f_%s" % (z, 'L' if sg > 0 else 'R')] = r[4].name if r[0] else None
checks['fin_boot_first_hit'] = vis
ov = {}
for a_, b_ in (("EMP_DeiceBoot_HT", "EMP_Elevator_L"), ("EMP_DeiceBoot_HT", "EMP_Elevator_R"), ("EMP_HornHeater_Elev_L", "EMP_HT"),
               ("EMP_HornHeater_Elev_R", "EMP_HT"), ("EMP_HornHeater_Rudder", "EMP_Fin"), ("EMP_HornHeater_Rudder", "EMP_HT"),
               ("EMP_DorsalFin", "EMP_DeiceBoot_Fin")):
    if bpy.data.objects.get(a_) and bpy.data.objects.get(b_): ov[a_+'|'+b_] = len(bvh(a_).overlap(bvh(b_)))
checks['overlaps'] = ov
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
