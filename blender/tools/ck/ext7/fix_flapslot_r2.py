"""DO328JET ext7 r2 (2026-10-29): inboard flap-track SLOT in the wing-root fairing (squawk #3).
the author on r1 (a bar riding with the flap): "Look closer. The track is on the fuselage and doesn't move at all. It's just an opening".
Photo 'fairing flap track' (RH): a dark curved slot with rounded ends in the wing-root fairing side panel, its upper end at the
wing / flap root junction, curving aft and down ~0.17 m, ~35 mm wide (the flap's inboard end runs in it).
Our fairing side wall there = FUS_DorsalQuad at BL 0.95 (20 mm shell, hollow behind), the flap root lower surface meets it at WL ~3.83.
Built: one exact-boolean POCKET per side in FUS_DorsalQuad, 16 mm deep (shell 20 mm -> no hole into the hollow fairing):
  slot centre line = arc about the flap hinge axis (STA 10.901, WL 3.4833 = WING_Flap origin, local X) at r 0.40, from 22 deg (hidden
  behind the flap root) to 53 deg from vertical towards aft (lower end STA 11.22 / WL 3.72), width 36 mm, semicircular ends;
  floor + walls M_FlapSlot (new, near-black, rough 0.7, tex_keep - FUS_DorsalQuad is in the FUSELAGE texture set).
Static (nothing moves).  Frame 0, world space.  r1's WING_FlapTrackRoot_* (bar on the flap) is dropped.
Usage: blender -b <in.blend> --factory-startup --python fix_flapslot.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; sc.frame_set(0)
HY, HZ, RAD, A0, A1, HALFW = 10.901, 3.4833, 0.40, 22.0, 53.0, 0.018
X_OUT, DEPTH = 0.95, 0.016
R = {'mode': MODE}
def outline(n_arc=24, n_cap=10):
    """closed stadium-on-an-arc outline in (y, z): outer arc, end cap, inner arc, start cap"""
    pts = []
    for k in range(n_arc + 1):                      # outer edge (r + w), A0 -> A1
        a = math.radians(A0 + (A1 - A0) * k / n_arc); pts.append((HY + (RAD + HALFW) * math.sin(a), HZ + (RAD + HALFW) * math.cos(a)))
    ae = math.radians(A1); ce = (HY + RAD * math.sin(ae), HZ + RAD * math.cos(ae)); te = (math.cos(ae), -math.sin(ae)); ne = (math.sin(ae), math.cos(ae))
    for k in range(1, n_cap):                       # lower-end cap, half circle from outer to inner
        b = math.pi * k / n_cap; pts.append((ce[0] + HALFW * (ne[0] * math.cos(b) + te[0] * math.sin(b)), ce[1] + HALFW * (ne[1] * math.cos(b) + te[1] * math.sin(b))))
    for k in range(n_arc + 1):                      # inner edge (r - w), A1 -> A0
        a = math.radians(A1 - (A1 - A0) * k / n_arc); pts.append((HY + (RAD - HALFW) * math.sin(a), HZ + (RAD - HALFW) * math.cos(a)))
    a0 = math.radians(A0); c0 = (HY + RAD * math.sin(a0), HZ + RAD * math.cos(a0)); t0 = (-math.cos(a0), math.sin(a0)); n0 = (math.sin(a0), math.cos(a0))
    for k in range(1, n_cap):                       # upper-end cap, inner -> outer
        b = math.pi * k / n_cap; pts.append((c0[0] + HALFW * (-n0[0] * math.cos(b) + t0[0] * math.sin(b)), c0[1] + HALFW * (-n0[1] * math.cos(b) + t0[1] * math.sin(b))))
    return pts
OL = outline()
end_lo = (HY + RAD * math.sin(math.radians(A1)), HZ + RAD * math.cos(math.radians(A1)))
R['slot'] = {'outline_pts': len(OL), 'lower_end_centre_sta_wl': [round(end_lo[0], 3), round(end_lo[1], 3)],
             'sta': [round(min(p[0] for p in OL), 3), round(max(p[0] for p in OL), 3)], 'wl': [round(min(p[1] for p in OL), 3), round(max(p[1] for p in OL), 3)]}
fus = bpy.data.objects['FUS_DorsalQuad']
R['before'] = {'faces': len(fus.data.polygons), 'mats': [s.material.name if s.material else None for s in fus.material_slots]}
if MODE == 'save':
    mt = bpy.data.materials.get('M_FlapSlot')
    if mt is None:
        mt = bpy.data.materials.new('M_FlapSlot'); mt.diffuse_color = (0.015, 0.015, 0.017, 1.0); mt.roughness = 0.7; mt.metallic = 0.0; mt['tex_keep'] = 1
    cm = bpy.data.meshes.new('CUT_FlapSlot'); cb = bmesh.new()
    for sg in (-1, 1):
        x_in = sg * (X_OUT - DEPTH); x_out = sg * (X_OUT + 0.06)       # from 60 mm outside the wall to 16 mm into it
        A = [cb.verts.new((x_out, y, z)) for y, z in OL]; B = [cb.verts.new((x_in, y, z)) for y, z in OL]
        n = len(OL)
        cb.faces.new(A); cb.faces.new(list(reversed(B)))
        for j in range(n):
            jn = (j + 1) % n; cb.faces.new([A[j], A[jn], B[jn], B[j]])
    bmesh.ops.recalc_face_normals(cb, faces=cb.faces[:])
    cb.to_mesh(cm); cb.free(); cm.materials.append(mt)
    cut = bpy.data.objects.new('CUT_FlapSlot', cm); sc.collection.objects.link(cut)
    md = fus.modifiers.new('FLAPSLOT', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    try: md.material_mode = 'TRANSFER'
    except Exception: pass
    for ob in bpy.context.view_layer.objects: ob.select_set(ob == fus)
    bpy.context.view_layer.objects.active = fus
    with bpy.context.temp_override(object=fus, active_object=fus, selected_objects=[fus]):
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cut); bpy.data.meshes.remove(cm)
    mats = [s.material.name if s.material else None for s in fus.material_slots]
    me = fus.data
    if 'M_FlapSlot' in mats:
        si = mats.index('M_FlapSlot')
        for p in me.polygons:
            if p.material_index == si: p.use_smooth = False
    bmx = bmesh.new(); bmx.from_mesh(me); nonman = sum(1 for e in bmx.edges if len(e.link_faces) != 2)
    slot_faces = [f for f in bmx.faces if mats[f.material_index] == 'M_FlapSlot']
    sx = [(fus.matrix_world @ f.calc_center_median()).x for f in slot_faces]
    bmx.free()
    R['after'] = {'faces': len(me.polygons), 'mats': mats, 'slot_faces': len(slot_faces), 'slot_faces_L': sum(1 for x in sx if x > 0),
                  'slot_faces_R': sum(1 for x in sx if x < 0), 'nonmanifold': nonman}
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
