# debug: does posing the wing_flex NLA strips move the joints / followers / skinned wing after a glTF import?
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT = a[0], a[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene; R = {}
arm = bpy.data.objects.get('WFX_Skin'); fol = bpy.data.objects.get('WFX_F_WING_Aileron_L'); wing = bpy.data.objects.get('wing_00')
def strips(o): return [(t.name, round(t.strips[0].frame_start, 2), round(t.strips[0].frame_end, 2), t.strips[0].action.name if t.strips[0].action else None,
                        t.mute, t.strips[0].mute, getattr(t.strips[0], 'extrapolation', None), getattr(getattr(t.strips[0], 'action_slot', None), 'name_display', None)) for t in o.animation_data.nla_tracks] if o and o.animation_data else None
R['arm_strips'] = strips(arm); R['fol_strips'] = strips(fol)
R['arm_ad'] = {'action': arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None,
               'use_nla': arm.animation_data.use_nla if arm.animation_data else None} if arm else None
def tip():
    dg = bpy.context.evaluated_depsgraph_get(); we = wing.evaluated_get(dg); me = we.to_mesh()
    best = max(range(len(me.vertices)), key=lambda i: me.vertices[i].co.x); v = we.matrix_world @ me.vertices[best].co; we.to_mesh_clear(); return [round(c, 4) for c in v]
def state(tag):
    pb = arm.pose.bones.get('WFX_L_12') if arm else None
    R[tag] = {'frame': sc.frame_current, 'bone_L12_mat': [round(x, 4) for x in (arm.matrix_world @ pb.matrix).translation] if pb else None,
              'bone_L12_rot': [round(x, 4) for x in pb.matrix.to_quaternion()] if pb else None,
              'fol_loc': [round(x, 4) for x in fol.matrix_world.translation] if fol else None, 'tip': tip() if wing else None}
for f in (0, 50, 100):
    sc.frame_set(f); state('frame_%d' % f)
# move strips
BASE = 400
for o in bpy.data.objects:
    if not o.animation_data: continue
    for t in o.animation_data.nla_tracks:
        if not t.strips: continue
        s = t.strips[0]; loc = 87.5 if t.name.startswith('wing_flex') else 0.0
        st = BASE - loc + s.action_frame_start
        try:
            s.frame_start_ui = st
        except Exception as ex: R.setdefault('err', []).append(str(ex))
sc.frame_set(BASE); state('moved_87.5')
R['arm_strips_after'] = strips(arm)
json.dump(R, open(OUT, 'w'), indent=1, default=str)
