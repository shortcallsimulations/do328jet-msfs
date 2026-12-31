# DO328JET v1.11 - why does DOOR_HydA_L render open in the viewer pose? Import, pose as _v111_items_view (gear 0), report the door's
# world rotation vs the glTF static / key 0 and its NLA tracks + strips + action slots.
#   usage: blender -b --factory-startup --python _v111_posedbg.py -- <gltf> <out.json>
import bpy, sys, re, json
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT = a[0], a[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene
TRACKS = [(o, t, t.strips[0]) for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks if len(t.strips)]
CTRL = re.compile(r'^(rudder|elevator|aileron_[lr]|elev_trim_tab|wing_flex_[lr])$')
BASE = 400.0
R = {'fps': sc.render.fps}
def snap(tag):
    out = {}
    for nm in ('DOOR_HydA_L', 'DOOR_HydB_R', 'DOOR_Refuel', 'DOOR_LPAir'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        q = o.matrix_world.to_quaternion(); ad = o.animation_data
        out[nm] = {'q_world': [round(v, 4) for v in q], 'parent': o.parent.name if o.parent else None, 'parent_type': o.parent_type, 'parent_bone': o.parent_bone,
                   'action': ad.action.name if ad and ad.action else None,
                   'tracks': [(t.name, t.mute, [(s.name, s.frame_start, s.frame_end, s.action_frame_start, s.action_frame_end, s.mute, s.extrapolation, s.blend_type,
                                                 s.action.name if s.action else None) for s in t.strips]) for t in ad.nla_tracks] if ad else None}
    R[tag] = out
snap('as_imported')
for o, t, s in TRACKS:
    loc = 50.0 if CTRL.match(t.name) else 0.0
    t.mute = False; s.mute = False; s.frame_start_ui = BASE - loc
sc.frame_set(int(BASE)); bpy.context.view_layer.update()
snap('posed_0')
json.dump(R, open(OUT, 'w'), indent=1, default=str); print('DBG_DONE')
