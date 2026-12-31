# DO328JET  -  dorsal fin v3 (v0.68, 2026-10-14; v0.74 geometry v3g).  Pipeline step 15c: run after fix_tail_heaters.py (15b), and again after any
# re-run of build_emp.py (2), build_extdet_tail.py (15), fix_tail_heaters.py (15b) or patch_v122.py (all of them rebuild the v12.4
# dorsal or the old fin boot).  Geometry: tail_dorsal_v3.py; boot data: extdet_geom.FIN_BOOT (z0 = the new corner).
#   1. EMP_DorsalFin re-meshed in place (modifiers / material untouched): photo top line, straight chamfer to the fin-LE corner
#      (v0.70 v3f: STA 19.09 / WL 5.25; v0.68: 19.37 / 5.62), smooth union onto the fin skin 0.18 m behind it.
#   2. CUT_DorsalV3 (box tail_dorsal_v3.FIN_CUT3, collection CUT_Emp) + Boolean 'DorsalV3' (DIFFERENCE, EXACT) on EMP_Fin: the fin
#      skin under the fillet is removed, so the fillet runs into the fin as one skin (no intersection line).
#   3. EMP_DeiceBoot_Fin rebuilt from the cut fin: LOWER FIN from the corner to the split, UPPER FIN to the HT (TMJ Ice & Rain
#      Fig. 13: the lower fin boot starts where the fin LE meets the dorsal; nothing on the dorsal itself).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet_model\scripts"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
XG = {}; exec(open(SCR+r"\extdet_geom.py", encoding="utf-8").read(), XG)
NS = {}; exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), NS); NS['TG'] = NS
exec(open(SCR+r"\emp_mesh.py", encoding="utf-8").read(), NS)
exec(open(SCR+r"\tail_dorsal_v3.py", encoding="utf-8").read(), NS)
PALETTE.update({'M_DeiceBoot': (0.06, 0.06, 0.065, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer; frame0 = scn.frame_current; scn.frame_set(0); vl.update()
C_DET = coll("EXT_Details", scn.collection)
checks = {}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def world_mesh(name):
    o = bpy.data.objects[name]; hv = o.hide_viewport; o.hide_viewport = False; vl.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world)
    o.hide_viewport = hv; return me
def nonmanifold(me):
    bm = bmesh.new(); bm.from_mesh(me); n = sum(1 for e in bm.edges if not e.is_manifold); bm.free(); return n
# ------------------------------------------------------------------ 1. dorsal fin re-mesh (in place)
V, F = NS['dorsal_fin3']()
o = bpy.data.objects["EMP_DorsalFin"]; old = o.data
me = bpy.data.meshes.new("EMP_DorsalFin_v3"); me.from_pydata(V, [], F); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
for m in old.materials: me.materials.append(m)
o.data = me; bpy.data.meshes.remove(old); me.name = "EMP_DorsalFin"
o["detail"] = ("Dorsal fin v3g (v0.74; v3f v0.70 + the joint 'wrinkle' fixed): top line from two Taos side photos (cameras solved on cabin + "
               "tail points, agree 1-2 cm), pointed start at STA 12.05 with the GA plan taper, straight 37.8 deg chamfer "
               "to the fin-LE corner STA %.2f / WL %.2f, smooth union onto the fin skin by STA %.2f (EMP_Fin cut 'DorsalV3'); "
               "junction trough filled, plan flare STA 17.4-18.65 softened (FLARE=%s; GA widths within 6 mm)"
               % (NS['KINK3'][0], NS['KINK3'][1], NS['DF3_YE'], NS.get('FLARE')))
checks['dorsal_verts'] = len(me.vertices); checks['dorsal_nonmanifold'] = nonmanifold(me)
# ------------------------------------------------------------------ 2. fin cut under the fillet
FC = NS['FIN_CUT3']
C_CUT = bpy.data.collections.get("CUT_Emp") or coll("CUT_Emp", bpy.data.collections.get("CUTTERS") or scn.collection)
kill("CUT_DorsalV3")
cme = bpy.data.meshes.new("CUT_DorsalV3"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:                                       # box in world coordinates (identity matrix)
    v.co = Vector((v.co.x*2*FC['x'], FC['y0']+(v.co.y+0.5)*(FC['y1']-FC['y0']), FC['z0']+(v.co.z+0.5)*(FC['z1']-FC['z0'])))
bm.to_mesh(cme); bm.free()
cut = bpy.data.objects.new("CUT_DorsalV3", cme); C_CUT.objects.link(cut)
cut.display_type = 'WIRE'; cut.hide_render = True             # CUTTERS is excluded from the view layer like the other cutters
cut["detail"] = "Removes EMP_Fin under the v3 dorsal fillet: STA %.2f-%.2f, WL %.2f-%.4f (corner), |BL| < %.2f" % (FC['y0'], FC['y1'], FC['z0'], FC['z1'], FC['x'])
fin = bpy.data.objects["EMP_Fin"]
for m in [m for m in fin.modifiers if m.name == "DorsalV3"]: fin.modifiers.remove(m)
md = fin.modifiers.new("DorsalV3", 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
vl.update()
fe = world_mesh("EMP_Fin"); checks['fin_eval_verts'] = len(fe.vertices); checks['fin_eval_nonmanifold'] = nonmanifold(fe)
# ------------------------------------------------------------------ 3. fin LE de-icer boots from the corner
FB = XG['FIN_BOOT']; K0 = NS['FIN_KINK']; K1 = NS['FIN_LE_TOP']; kf = (K1[0]-K0[0])/(K1[1]-K0[1])
mb = MB()
for (za, zb) in ((FB['z0'], FB['z_split']-FB['gap']/2), (FB['z_split']+FB['gap']/2, FB['z1'])):
    planes = [((0, K0[0]+FB['chord'], K0[1]), (0, 1, -kf)),           # chordwise end (both sides): keep STA < LE + chord
              ((0, 0, za), (0, 0, -1)), ((0, 0, zb), (0, 0, 1))]
    Vb, Fb = skin_strip(fe, planes, XG['BOOT_PROUD'], XG['BOOT_BACK']); mb.add(Vb, Fb, 'M_DeiceBoot', smooth=True)
kill("EMP_DeiceBoot_Fin")
ob = mb.build("EMP_DeiceBoot_Fin", C_DET, sharp=50)
ob["detail"] = ("Fin LE de-icer boots LOWER FIN (WL %.2f-%.2f) and UPPER FIN (to %.2f) - TMJ Ice & Rain Fig. 13; v0.68: the band starts "
                "at the dorsal / fin-LE corner (D-BADA, D-BADC, OY-NCP, OY-NCM, UP-D3001 photos), %.2f m aft of the LE each side; "
                "split at mid-length INFERRED (Fig. 13 draws both about equal); 2.2 mm proud"
                % (FB['z0'], FB['z_split'], FB['z1'], FB['chord']))
checks['fin_boot_verts'] = len(ob.data.vertices); checks['fin_boot_z'] = [round(min(v.co.z for v in ob.data.vertices), 3), round(max(v.co.z for v in ob.data.vertices), 3)]
bpy.data.meshes.remove(fe)
# ------------------------------------------------------------------ checks
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def ray(names, org, d):
    best = (None, 1e9, None)
    for n in names:
        oo = bpy.data.objects[n].evaluated_get(dg); mi = oo.matrix_world.inverted()
        ok, loc, nor, idx = oo.ray_cast(mi @ Vector(org), (mi.to_3x3() @ Vector(d)).normalized())
        if ok:
            w = oo.matrix_world @ loc; dist = (w-Vector(org)).length
            if dist < best[1]: best = (n, dist, w)
    return best
top = []
for y in (12.5, 13.5, 15.0, 16.0, 17.0, 18.0, 18.6, 19.0, 19.3):
    n, dist, w = ray(["EMP_DorsalFin", "EMP_Fin", "FUS_Body", "EMP_DeiceBoot_Fin"], (0.002, y, 9.0), (0, 0, -1))
    top.append((y, n, round(w.z, 3) if w else None, round(NS['df_top3'](y), 3)))
checks['top_line'] = top
side = []
for z in (5.40, 5.55, 5.66, 5.80, 6.20, 6.60):
    yle = NS['fin_le'](z)
    n, dist, w = ray(["EMP_DorsalFin", "EMP_Fin", "EMP_DeiceBoot_Fin"], (2.0, yle+0.03, z), (-1, 0, 0))
    side.append((z, n, round(w.x, 4) if w else None))
checks['side_LE_hits'] = side
def bvh_world(n, M=None):
    oo = bpy.data.objects[n].evaluated_get(dg); m = oo.to_mesh(); M = M or oo.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); oo.to_mesh_clear(); return t
bd = bvh_world("EMP_DorsalFin")
rud = bpy.data.objects["EMP_Rudder"]
for a in (-24.0, 0.0, 24.0):
    M = rud.matrix_world @ Matrix.Rotation(math.radians(a), 4, 'Z')
    checks['rudder_%+d_overlap' % a] = len(bd.overlap(bvh_world("EMP_Rudder", M)))
for n in ("BAG_Lining", "BAG_Ceiling", "ANT_ELT", "EMP_HT", "EMP_DeiceBoot_HT"):
    if bpy.data.objects.get(n): checks['overlap_'+n] = len(bd.overlap(bvh_world(n)))
elt = bpy.data.objects["ANT_ELT"]
checks['elt_gap_mm'] = round(min(bd.find_nearest(elt.matrix_world @ v.co)[3] for v in elt.data.vertices)*1000, 1)
scn.frame_set(frame0)
result = checks
